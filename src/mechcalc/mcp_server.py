"""MCP server for mechcalc: deterministic mechanical design calculations.

The tools are thin adapters over ``mechcalc.engine``. Inputs are written the way an
engineer writes them ("10 mm", "0.9 (assumed: typical)", "=screw.loadTorque"), results come
back as readable lines plus the exact numbers, and the engine's own errors are returned as data
so the model can fix its next call. The engine does all the arithmetic.
"""

from __future__ import annotations

import argparse
from typing import Annotated, Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations
from pydantic import BaseModel, Field

from . import adapter, catalog, engine, report
from . import solve as solver
from . import sweep as sweeps
from .engine import ENGINE_VERSION, FORMULA_PACK_VERSION

INSTRUCTIONS = """\
Deterministic mechanical-design calculations: ball screws, servo/motor sizing, bearings,
linear guides, gearboxes, belts, pneumatics, vacuum, fluids, pressure vessels, structures.
Do not work out engineering numbers yourself; use these tools and quote their results.

1. search_formulas("ball screw critical speed") returns formula ids with a fill-in template.
2. Fill the template: every '?' becomes a value with its unit, e.g. "800 mm". Mark a value you
   chose yourself: "0.9 (assumed: typical ball screw efficiency)". describe_formula explains
   an input when the template is not enough.
3. calculate for one formula; calculate_chain when one result feeds the next, writing
   "=step.output" for that input.
4. sweep to see how results change over a range of one input and where a limit is crossed;
   solve for the input value that meets a target; sweep_grid over two inputs.
5. calculation_report for a calculation sheet the user can keep; verify_calculation
   recomputes a sheet's replay block.
Tell the user which values were assumed, the limitations, and the verification status.
"""

READ_ONLY = ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False)

server = MCPServer(
    name="mechcalc",
    title="Mechanical design calculator",
    instructions=INSTRUCTIONS,
    version="0.2.0",
)

InputValue = str | float | int | bool | dict[str, Any]
INPUTS_DESCRIPTION = (
    'Input name -> value as text: "10 mm", "300 N", "1500 rpm", "0.9", "fixed-free", '
    '"0.9 (assumed: why)". In a chain, "=step.output" uses an earlier result.'
)


class Step(BaseModel):
    id: str = Field(
        description="Short step name of letters, digits, '_' or '-', e.g. 'screw'.",
        max_length=64,
    )
    formula_id: str
    inputs: dict[str, InputValue] = Field(description=INPUTS_DESCRIPTION)


StepList = Annotated[
    list[Step],
    Field(min_length=1, max_length=32, description="Chain steps; order does not matter."),
]


class Check(BaseModel):
    output: str = Field(description="'step.output' to check, e.g. 'cs.criticalSpeed'.")
    at_most: str | None = Field(
        default=None, description="Upper limit: '3000 rpm' or '=step.output'."
    )
    at_least: str | None = Field(default=None, description="Lower limit: '1.5' or '=step.output'.")


class Range(BaseModel):
    start: str = Field(description="Start with unit, e.g. '400 mm'.")
    stop: str = Field(description="End, same unit, e.g. '1200 mm'.")
    points: int = Field(default=11, ge=1, le=sweeps.MAX_GRID_POINTS)


def _nodes(steps: list[Step]) -> list[dict[str, Any]]:
    return adapter.build_nodes([step.model_dump() for step in steps])


def _chain(steps: list[Step]) -> dict[str, Any]:
    try:
        nodes = _nodes(steps)
    except adapter.InputError as exc:
        return adapter.input_error(exc)
    result = engine.evaluate_chain(nodes)
    if result.get("status") != "ok":
        return adapter.error(result)
    return adapter.json_safe(
        {
            "order": [item["nodeId"] for item in result["results"]],
            "steps": {
                item["nodeId"]: adapter.summarize(item["artifact"]) for item in result["results"]
            },
        }
    )


# --- tools -------------------------------------------------------------------------------


def _runnable_hits(query: str, limit: int) -> list[dict[str, Any]]:
    """Best matches that can be evaluated; formulas without a complete contract are left out."""
    hits = catalog.search(query, limit=len(engine.formulas()))
    return [formula for formula, _score in hits if engine.is_runnable(formula)][:limit]


@server.tool(annotations=READ_ONLY)
def search_formulas(
    query: Annotated[
        str, Field(description="What to calculate, e.g. 'ball screw critical speed'.")
    ],
    limit: Annotated[int, Field(ge=1, le=20)] = 5,
) -> dict[str, Any]:
    """Find formulas by keyword (English or Korean). Each hit comes with a fill-in template of
    its inputs; replace each '?' and pass it to calculate."""
    items = [
        adapter.compact(
            {
                "formula_id": formula["id"],
                "title": adapter.title(formula["id"]),
                "summary": formula.get("summary"),
                "template": adapter.template(formula["id"]),
                "outputs": list(formula.get("outputs") or {}),
                "verification": engine.describe(formula)["verification"].get("status"),
            }
        )
        for formula in _runnable_hits(query, limit)
    ]
    if not items:
        return {"items": [], "hint": "No match. Try other words, or read mechcalc://formulas."}
    return {"items": items, "how_to_fill": adapter.TEMPLATE_HINT}


@server.tool(annotations=READ_ONLY)
def describe_formula(formula_id: str) -> dict[str, Any]:
    """Everything about one formula: template, input details (kinds, allowed values,
    conditions), outputs, LaTeX, assumptions, applicability, limitations and sources."""
    if formula_id not in adapter.formulas():
        return {
            "status": "error",
            "code": "unknown_formula",
            "message": f"No formula {formula_id!r}; use search_formulas.",
        }
    formula = engine.describe(engine.get_formula(formula_id))
    noise = {
        "nullable": False,
        "numericDomain": "finite",
        "pressureReference": None,
        "required": True,
    }

    def details(descriptor: dict[str, Any]) -> dict[str, Any]:
        return adapter.compact({k: v for k, v in descriptor.items() if noise.get(k, object()) != v})

    return adapter.compact(
        {
            "formula_id": formula_id,
            "title": adapter.title(formula_id),
            "template": adapter.template(formula_id),
            "how_to_fill": adapter.TEMPLATE_HINT,
            **{
                k: v
                for k, v in formula.items()
                if k not in ("formulaId", "title", "inputs", "outputs", "engine")
            },
            "inputs": {name: details(d) for name, d in formula["inputs"].items()},
            "outputs": {name: details(d) for name, d in formula["outputs"].items()},
        }
    )


@server.tool(annotations=READ_ONLY)
def calculate(
    formula_id: str,
    inputs: Annotated[dict[str, InputValue], Field(description=INPUTS_DESCRIPTION)],
) -> dict[str, Any]:
    """Evaluate one formula. Returns readable results (with SI values), the substituted
    expression, where each input came from, limitations and sources."""
    if formula_id not in adapter.formulas():
        return {
            "status": "error",
            "code": "not_found",
            "message": f"Unknown formula {formula_id!r}; use search_formulas to find its id.",
        }
    try:
        node_inputs = {
            name: adapter.parse_input(formula_id, name, raw, allow_reference=False)
            for name, raw in inputs.items()
        }
    except adapter.InputError as exc:
        return adapter.input_error(exc)
    result = engine.evaluate(formula_id, node_inputs)
    if result.get("status") != "ok":
        return adapter.error(result)
    return adapter.json_safe(adapter.summarize(result["artifact"]))


@server.tool(annotations=READ_ONLY)
def calculate_chain(steps: StepList) -> dict[str, Any]:
    """Evaluate several formulas where results feed later inputs, e.g. screw load torque ->
    gearbox -> motor current. Write a fed input as "=step.output". Units carry through exactly."""
    return _chain(steps)


@server.tool(annotations=READ_ONLY)
def sweep(
    steps: StepList,
    vary: Annotated[str, Field(description="Input to vary, as 'step.input', e.g. 'screw.lead'.")],
    start: Annotated[str, Field(description="Start of the range with unit, e.g. '5 mm'.")],
    stop: Annotated[str, Field(description="End of the range, same unit, e.g. '20 mm'.")],
    points: Annotated[int, Field(ge=2, le=sweeps.MAX_POINTS)] = 16,
    scale: Literal["linear", "log"] = "linear",
    track: Annotated[
        list[str] | None,
        Field(
            description="Outputs to tabulate as 'step.output'; default: the outputs of the "
            "step evaluated last."
        ),
    ] = None,
    checks: Annotated[
        list[Check] | None,
        Field(description="Limits to test at every point; boundaries are found by bisection."),
    ] = None,
) -> dict[str, Any]:
    """Recompute a chain (one step is fine) over a range of one input. Returns a table and,
    for each check, whether it holds and where it starts or stops holding, located by
    bisection between grid points (the boundary to 7 significant digits plus the numeric
    bracket [lo, hi] around it), e.g. the largest lead that keeps the screw below its critical
    speed. A bound without a unit is read in the unit the table shows for that output; a
    pressure bound must name its reference, e.g. '6 bar(g)'."""
    try:
        nodes = _nodes(steps)
    except adapter.InputError as exc:
        return adapter.input_error(exc)
    return adapter.json_safe(
        sweeps.run(
            nodes,
            vary,
            start,
            stop,
            points=points,
            scale=scale,
            track=track,
            checks=[c.model_dump() for c in checks] if checks else None,
        )
    )


@server.tool(annotations=READ_ONLY)
def solve(
    steps: StepList,
    vary: Annotated[str, Field(description="Input to solve for, as 'step.input'.")],
    output: Annotated[str, Field(description="Output to match, as 'step.output'.")],
    target: Annotated[
        str, Field(description="Target with unit, e.g. '2 N*m' or '3000 rpm', or '=step.output'.")
    ],
    low: Annotated[str, Field(description="Lower end of the search range, e.g. '400 mm'.")],
    high: Annotated[str, Field(description="Upper end, same unit, e.g. '1200 mm'.")],
    relation: Literal["equals", "at_most", "at_least"] = "equals",
    tolerance: Annotated[
        str | None,
        Field(description="Stop when the root is bracketed this tightly, e.g. '0.01 mm'."),
    ] = None,
    points: Annotated[int, Field(ge=3, le=sweeps.MAX_POINTS)] = solver.DEFAULT_POINTS,
) -> dict[str, Any]:
    """Find the value of one input at which an output equals a target (relation 'equals'),
    or where an at_most / at_least target starts or stops holding, within [low, high], e.g.
    the support span at which the critical speed is 3000 rpm. Scans a grid, then bisects every
    crossing to 7 significant digits (or the tolerance). Returns every root in range with its
    bracket, the output there and 'steps': the chain with the solved value written in, ready
    for calculation_report. Refuses when the output never reaches the target (giving its min
    and max over the range) or when it turns between grid points so that roots may be hidden
    (increase points)."""
    try:
        nodes = _nodes(steps)
    except adapter.InputError as exc:
        return adapter.input_error(exc)
    return adapter.json_safe(
        solver.run(
            nodes,
            [step.model_dump() for step in steps],
            vary,
            output,
            target,
            low,
            high,
            relation=relation,
            tolerance=tolerance,
            points=points,
        )
    )


@server.tool(annotations=READ_ONLY)
def sweep_grid(
    steps: StepList,
    vary_x: Annotated[str, Field(description="Input along the columns, as 'step.input'.")],
    x_range: Range,
    vary_y: Annotated[str, Field(description="Input along the rows, as 'step.input'.")],
    y_range: Range,
    track: Annotated[
        list[str],
        Field(min_length=1, max_length=sweeps.MAX_GRID_TRACK, description="'step.output' list."),
    ],
    checks: Annotated[
        list[Check] | None, Field(description="Limits to test at every grid point.")
    ] = None,
) -> dict[str, Any]:
    """Recompute a chain on a 2-D grid of two inputs (at most 400 points, e.g. 20 x 20).
    Returns the x and y values with their units, one table per tracked output (rows y,
    columns x) and, per check, a pass/fail map (one string per row: ✓ holds, ✗ fails)."""
    try:
        nodes = _nodes(steps)
    except adapter.InputError as exc:
        return adapter.input_error(exc)
    return adapter.json_safe(
        sweeps.run_grid(
            nodes,
            vary_x,
            x_range.model_dump(),
            vary_y,
            y_range.model_dump(),
            track,
            checks=[c.model_dump() for c in checks] if checks else None,
        )
    )


@server.tool(annotations=READ_ONLY)
def calculation_report(
    steps: StepList,
    title: Annotated[
        str | None, Field(description="Sheet title, e.g. 'Z-axis drive sizing'.")
    ] = None,
) -> str:
    """A Markdown calculation sheet for a chain (one step is fine): results, the values that
    were assumed, and per formula the LaTeX, inputs with their source, substituted expression,
    limitations and sources. It ends with a replay block anyone can recompute with
    verify_calculation. Show the sheet to the user as it is."""
    try:
        nodes = _nodes(steps)
    except adapter.InputError as exc:
        return f"Error: {exc}"
    result = report.build(nodes, title)
    if result.get("status") != "ok":
        return adapter.error_text(result)
    return result["markdown"]


@server.tool(annotations=READ_ONLY)
def verify_calculation(
    replay: Annotated[
        dict[str, Any], Field(description="The JSON replay block of a calculation sheet.")
    ],
) -> dict[str, Any]:
    """Recompute a calculation sheet from its replay block and say whether the inputs and the
    exact outputs still match."""
    return adapter.json_safe(report.verify(replay))


@server.tool(annotations=READ_ONLY)
def convert_unit(
    value: Annotated[str, Field(description="Value with unit, e.g. '10 kgf*cm' or '6 bar(g)'.")],
    to_unit: str,
) -> dict[str, Any]:
    """Convert a value to another unit of the same quantity. Gauge and absolute pressure are
    kept apart."""
    try:
        parts = adapter.split_number(value, "value")
    except adapter.InputError as exc:
        return adapter.input_error(exc)
    if not parts or not parts[1]:
        message = "Write the value with its unit, e.g. '10 mm'."
        if "," in value:
            message += " Write numbers without thousands separators."
        return {"status": "error", "code": "invalid_input", "message": message}
    number = float(parts[0])
    source = adapter.normalize_unit(parts[1])
    target = adapter.normalize_unit(to_unit)
    problems = []
    for kind in adapter.CONVERT_KINDS:
        result = engine.convert(kind, number, source, target)
        if result["status"] == "ok":
            return {
                "result": f"{adapter.fmt(result['value'])} {result['unit']}",
                "value": result["value"],
                "unit": result["unit"],
                "quantity": kind,
            }
        if result.get("reason") == "ambiguous_unit":
            problems.append(result["message"].split(" Supported")[0])
        elif result.get("reason") == "pressure_reference":
            problems.append(result["message"])
    converted = adapter.convert("time", number, source, target)
    if converted is not None:
        return {
            "result": f"{adapter.fmt(converted)} {target}",
            "value": converted,
            "unit": target,
            "quantity": "time",
        }
    if problems:
        return {"status": "error", "code": "invalid_units", "message": problems[0]}
    return {
        "status": "error",
        "code": "invalid_units",
        "message": f"Cannot convert {source} to {target}: unknown units or different quantities.",
    }


@server.resource(
    "mechcalc://formulas",
    name="formula-index",
    description="One line per formula: id | title | inputs[unit] -> outputs.",
    mime_type="text/plain",
)
def formula_index() -> str:
    lines = catalog.index_lines()
    header = f"# mechcalc formula pack {FORMULA_PACK_VERSION} (engine {ENGINE_VERSION})\n"
    return header + "# '?' optional input, '*' conditional input\n" + "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(prog="mechcalc-mcp", description=__doc__.splitlines()[0])
    parser.add_argument(
        "--http", action="store_true", help="serve streamable HTTP instead of stdio"
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.http:
        server.run("streamable-http", host=args.host, port=args.port)
    else:
        server.run()


if __name__ == "__main__":
    main()
