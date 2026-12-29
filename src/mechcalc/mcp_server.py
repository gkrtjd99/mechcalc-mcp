"""MCP server for mechcalc: deterministic mechanical design calculations.

The tools are thin adapters over ``mechcalc.engine``. Inputs are written the way an
engineer writes them ("10 mm", "0.9 (assumed: typical)", "=screw.loadTorque"), results come
back as readable lines plus the exact numbers, and the engine's own errors are returned as data
so the model can fix its next call. The engine does all the arithmetic.
"""

from __future__ import annotations

import argparse
import functools
import itertools
import json
import math
import sys
from pathlib import Path
from typing import Annotated, Any, Literal

import pydantic_core
from mcp.server.mcpserver import MCPServer
from mcp_types import CallToolResult, TextContent, ToolAnnotations
from pydantic import BaseModel, Field

from . import adapter, catalog, dimensions, engine, materials, report, sheet, standards, units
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
   an input when the template is not enough. For a standard part ("M10 bolt", "key on a
   30 mm shaft", "08B chain") take its dimensions from lookup_standard instead of choosing
   them; paste the values as given, e.g. "1.5 mm (standard: ISO 261/262 coarse pitch, M10)".
3. calculate for one formula; calculate_chain when one result feeds the next, writing
   "=step.output" for that input.
4. sweep to see how results change over a range of one input and where a limit is crossed;
   solve for the input value that meets a target; sweep_grid over two inputs.
5. lookup_material("S45C") for sourced E, yield strength, density and more: pass its values
   to calculate as they are instead of choosing your own.
6. calculation_report for a calculation sheet the user can keep; verify_calculation
   recomputes a sheet's replay block.
Tell the user which values were assumed, the limitations, and the verification status.
"""

READ_ONLY = ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False)

server = MCPServer(
    name="mechcalc",
    title="Mechanical design calculator",
    instructions=INSTRUCTIONS,
    version=ENGINE_VERSION,
)


def tool(fn):
    """Register ``fn`` as a read-only tool. A result with ``status: "error"`` goes out as an
    MCP tool error (``isError``), so clients do not take it for a result; the error body is
    the same. Called directly, ``fn`` still returns its plain dict."""

    @functools.wraps(fn)
    def call(*args: Any, **kwargs: Any) -> Any:
        result = fn(*args, **kwargs)
        if isinstance(result, dict) and result.get("status") == "error":
            text = pydantic_core.to_json(result, fallback=str).decode()
            return CallToolResult(
                content=[TextContent(type="text", text=text)],
                structured_content=result,
                is_error=True,
            )
        return result

    server.tool(annotations=READ_ONLY)(call)
    return fn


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


# Rarity-weighted share of the query's terms a hit must cover (``catalog.relevance``); strong
# also needs a specific term in what the hit is about. Measured on hand-written in-domain and
# out-of-domain queries in English and Korean, tuned on one half and checked on the other: in
# both halves every in-domain query had a strong hit or a covering chain but a few, and no
# out-of-domain query had a strong hit.
STRONG_MATCH = 0.75
PARTIAL_MATCH = 0.5
# Results searched for a chain that covers the query when no single one does.
CHAIN_POOL = 20
# Hits that list the formulas able to compute the inputs a designer seldom knows ('feeds').
FEED_HITS = 3


def _match_level(coverage: float, anchored: bool = True) -> str:
    """Strong needs the coverage and a specific query term in what the formula is about (see
    ``catalog.relevance``); general words alone ('temperature', 'force') reach partial at most."""
    if coverage >= STRONG_MATCH and anchored:
        return "strong"
    return "partial" if coverage >= PARTIAL_MATCH else "weak"


def _search_note(query: str, formulas: list[dict[str, Any]], general_only: bool) -> str:
    """Why no result is strong, and what to do about it."""
    chain = catalog.covering_chain(formulas, query, STRONG_MATCH)
    if chain:
        steps = chain["steps"]
        links = "; ".join(
            ", ".join(f"{a}.{out} -> {b}.{inp}" for out, inp in pairs)
            for (a, b), pairs in zip(itertools.pairwise(steps), chain["links"], strict=True)
        )
        return (
            "No single formula covers the whole query, but a chain of results does: "
            f"{' then '.join(chain['steps'])} ({links}). Run them in that order with "
            "calculate_chain, or check that the chain answers the question."
        )
    if general_only:
        return (
            "No strong match: the query names only general quantities, and these results "
            "compute them for particular parts. Use one only if its part matches the question; "
            "otherwise the engine may not have this calculation. Naming the part or mechanism "
            "(e.g. 'brake', 'pipe', 'spring') narrows the search."
        )
    return (
        "No strong match: no result covers the whole query, so the engine may not have "
        "this calculation. Check that a result really answers the question before using "
        "it; otherwise try other words (English terms often match better) or read "
        "mechcalc://formulas."
    )


def _strong_first(graded: list[tuple[Any, ...]], query: str) -> list[tuple[Any, ...]]:
    """``(formula, relevance, level)`` items, strong ones first, in search order but with
    those that only take the quantity the query asks for after the others
    (``catalog.quantity_roles``). When the query asks for a quantity of a named part ('shaft
    diameter with a key') and no strong hit gives it, the hits of that part's family that give
    it and are about it go ahead of a strong hit that only takes it (the key check needs the
    shaft diameter), whatever their level; the rest keep their order."""
    roles = catalog.quantity_roles([item[0] for item in graded], query)
    paired = list(zip(graded, roles, strict=True))
    strong = [(item, role) for item, role in paired if item[2] == "strong"]
    answers = [item for item, role in strong if role != "takes"]
    takers = [item for item, role in strong if role == "takes"]
    givers = []
    if takers and not any(role.startswith("gives") for _, role in strong):
        givers = [
            item
            for item, role in paired
            if item[2] != "strong" and role == "gives own" and item[1]["anchored"]
        ]
    rest = [item for item, _ in paired if item[2] != "strong" and item not in givers]
    if not strong:
        # No hit covers the whole query: partial hits that give the quantity it asks for ('볼스크류
        # 축 토크': the torque formulas) go ahead of partial ones about its other words.
        asked = catalog.asked_quantities(query)
        asked = [unit for unit in asked if catalog._unit_kind(unit) != "generic"] or asked
        giving = [
            item
            for item in rest
            if item[2] == "partial"
            and item[1]["anchored"]
            and any(catalog._gives(item[0], unit) for unit in asked)
        ]
        rest = giving + [item for item in rest if item not in giving]
    return answers + givers + takers + rest


def _runnable_hits(query: str, limit: int) -> list[dict[str, Any]]:
    """Best matches that can be evaluated; formulas without a complete contract are left out."""
    hits = catalog.search(query, limit=len(engine.formulas()))
    return [formula for formula, _score in hits if engine.is_runnable(formula)][:limit]


@tool
def search_formulas(
    query: Annotated[
        str, Field(description="What to calculate, e.g. 'ball screw critical speed'.")
    ],
    limit: Annotated[int, Field(ge=1, le=20)] = 5,
) -> dict[str, Any]:
    """Find formulas by keyword (English or Korean). Each hit comes with a fill-in template of
    its inputs; replace each '?' and pass it to calculate. 'match' says how much of the query a
    hit covers (strong, partial, weak); when no hit is strong, 'note' says whether a chain of
    results covers the query or the engine may not have this calculation, so do not force an
    unrelated formula onto the question. 'feeds' names, for an input you may not know (a
    Nusselt number, a stiffness), formulas that compute it: run them first with
    calculate_chain."""
    items = []
    general_only = False
    pool = _runnable_hits(query, CHAIN_POOL)
    # Strong matches among the first CHAIN_POOL results come first, in search order; the rest
    # keep their order. Keyword scoring can rank a formula that shares common words ('pressure',
    # 'pipe') above one that has the whole query ('pressure loss along a pipe'). Hits that give
    # the quantity the query asks for go ahead of strong ones that only take it as an input
    # (_strong_first).
    graded = []
    for formula in pool:
        relevance = catalog.relevance(formula, query)
        graded.append(
            (formula, relevance, _match_level(relevance["coverage"], relevance["anchored"]))
        )
    graded = _strong_first(graded, query)
    strong = any(level == "strong" for _, _, level in graded)
    for rank, (formula, relevance, level) in enumerate(graded[:limit]):
        general_only = relevance["general_only"]
        items.append(
            adapter.compact(
                {
                    "formula_id": formula["id"],
                    "title": adapter.title(formula["id"]),
                    "match": level,
                    "unmatched_terms": relevance["unmatched"] if level != "strong" else None,
                    "summary": formula.get("summary"),
                    "template": adapter.template(formula["id"]),
                    "outputs": list(formula.get("outputs") or {}),
                    "feeds": catalog.feeds(formula, pool, query=query)
                    if rank < FEED_HITS
                    else None,
                    "verification": engine.describe(formula)["verification"].get("status"),
                }
            )
        )
    if not items:
        return {"items": [], "hint": "No match. Try other words, or read mechcalc://formulas."}
    result: dict[str, Any] = {"items": items, "how_to_fill": adapter.TEMPLATE_HINT}
    # A top hit that gives what the query asks for about the part it names answers it, though
    # the query also names things no formula needs (a water tank on the beam, a motor as load).
    if not strong and not catalog.answers_query(graded[0][0], pool, query):
        result["note"] = _search_note(query, pool, general_only)
    return result


@tool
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


@tool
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
        adapter.check_input_names(formula_id, inputs)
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


@tool
def calculate_chain(steps: StepList) -> dict[str, Any]:
    """Evaluate several formulas where results feed later inputs, e.g. screw load torque ->
    gearbox -> motor current. Write a fed input as "=step.output". Units carry through exactly."""
    return _chain(steps)


@tool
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
    format: Annotated[
        Literal["json", "markdown", "csv"],
        Field(description="json (default) for you to read; markdown or csv to hand the user."),
    ] = "json",
    language: Literal["en", "ko"] = "en",
    title: str | None = None,
) -> dict[str, Any] | str:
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
    result = sweeps.run(
        nodes,
        vary,
        start,
        stop,
        points=points,
        scale=scale,
        track=track,
        checks=[c.model_dump() for c in checks] if checks else None,
    )
    if format == "json" or result.get("status") != "ok":
        return adapter.json_safe(result)
    evaluated = engine.evaluate_chain(nodes)
    assumed = [
        {
            "step": item["nodeId"],
            "name": name,
            "value": adapter.input_text(value).rsplit(" [", 1)[0],
            "reason": value.get("assumption"),
        }
        for item in evaluated.get("results") or []
        for name, value in (item["artifact"].get("inputs") or {}).items()
        if value.get("source") == "explicit_assumption"
    ]
    model = sheet.sweep_model(result, start, stop, points, scale, assumed, title, language)
    return sheet.sweep_render(model, format)


class SheetHeader(BaseModel):
    project: str | None = None
    document: str | None = Field(default=None, description="Document number, e.g. 'CALC-Z-001'.")
    revision: str | None = None
    date: str | None = None
    prepared: str | None = None
    checked: str | None = None
    approved: str | None = None


@tool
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


@tool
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


@tool
def calculation_report(
    steps: StepList,
    title: Annotated[
        str | None, Field(description="Sheet title, e.g. 'Z-axis drive sizing'.")
    ] = None,
    format: Annotated[
        Literal["markdown", "html", "csv", "json"],
        Field(
            description="markdown to show in chat; html for a printable sheet (A4, prints to "
            "PDF); csv for a spreadsheet; json for other programs. Same sections in every format."
        ),
    ] = "markdown",
    language: Annotated[
        Literal["en", "ko"], Field(description="Labels and formula text in English or Korean.")
    ] = "en",
    header: Annotated[
        SheetHeader | None,
        Field(description="Title block fields; left empty when not given (sign-off boxes)."),
    ] = None,
) -> str:
    """A calculation sheet for a chain (one step is fine), in a fixed layout: title block, key
    results, input register (each input given, assumed, standard, default or linked), values to
    confirm, review notes, then per formula the LaTeX, inputs, substituted expression, results,
    assumptions, applicability and limitations, numbered references, and a replay block anyone
    can recompute with verify_calculation. Show a markdown sheet to the user as it is; offer
    html/csv/json as a file to save."""
    try:
        nodes = _nodes(steps)
    except adapter.InputError as exc:
        return f"Error: {exc}"
    fields = header.model_dump() if header else None
    result = report.build(nodes, title, fmt=format, lang=language, header=fields)
    if result.get("status") != "ok":
        return adapter.error_text(result)
    return result["text"]


@tool
def verify_calculation(
    replay: Annotated[
        dict[str, Any], Field(description="The JSON replay block of a calculation sheet.")
    ],
) -> dict[str, Any]:
    """Recompute a calculation sheet from its replay block and say whether the inputs and the
    exact outputs still match."""
    return adapter.json_safe(report.verify(replay))


@tool
def lookup_standard(
    table: Annotated[
        str | None,
        Field(
            description="metric-thread, parallel-key, roller-chain, timing-belt, v-belt or "
            "bolt-property-class; "
            "leave out to list the tables."
        ),
    ] = None,
    key: Annotated[
        str | None,
        Field(
            description="Row to return, e.g. 'M10', 'M10x1.25', '30 mm' (shaft diameter, for a "
            "parallel key), '08B', '40' (ANSI chain), 'HTD 5M', 'SPA', '8.8'. Leave out for the whole "
            "table."
        ),
    ] = None,
) -> dict[str, Any]:
    """Standard-part data: ISO metric threads, parallel keys by shaft diameter, roller chains,
    timing belt profiles, V-belt sections and ISO 898-1 bolt property classes. Each row cites its source document and the
    page or table it was read from. Values come back ready for calculate, e.g.
    "1.5 mm (standard: ISO 261/262 coarse pitch, M10)", and are then shown as standard values,
    not assumptions; 'use_with' lists the formula inputs a row fills."""
    return standards.lookup_standard(table, key)


def _converted(value: float) -> str:
    """A converted value to 7 significant digits: a conversion has nothing to round away,
    and 4 digits would show 20 °C as 293.1 K."""
    if not math.isfinite(value):
        return adapter.fmt(value)
    return f"{value:.7g}"


@tool
def convert_unit(
    value: Annotated[str, Field(description="Value with unit, e.g. '10 kgf*cm' or '6 bar(g)'.")],
    to_unit: str,
) -> dict[str, Any]:
    """Convert a value to another unit of the same quantity: '20 °C' to 'K', '1 ksi' to
    'MPa', or a compound unit such as 'N*m*s' to 'kg*m^2/s'. Gauge and absolute pressure are
    kept apart; rpm never becomes Hz. Horsepower: 'hp' (also 'hp(I)') is mechanical/imperial
    horsepower, 745.7 W; 'PS' (also 'hp(M)') is metric horsepower, 735.5 W."""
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
            return adapter.compact(
                {
                    "result": f"{_converted(result['value'])} {result['unit']}",
                    "value": result["value"],
                    "unit": result["unit"],
                    "quantity": kind,
                    "note": " ".join(units.unit_notes(kind, source, target)),
                }
            )
        if result.get("reason") == "ambiguous_unit":
            problems.append(result["message"].split(" Supported")[0])
        elif result.get("reason") == "pressure_reference":
            problems.append(result["message"])
    if problems:
        return {"status": "error", "code": "invalid_units", "message": problems[0]}
    # Not in the unit table as one quantity: read both sides as products of units.
    derived = dimensions.convert(number, source, target)
    if derived["status"] == "ok":
        return {
            "result": f"{_converted(derived['value'])} {target}",
            "value": derived["value"],
            "unit": target,
            "quantity": f"derived ({derived['dimension']})",
        }
    # A mass converted to a force (or back): say how to write the weight.
    for kind in units.kinds_of_unit(target):
        hint = units.weight_hint(kind, source, number)
        if hint:
            return {**derived, "message": f"{derived['message']} {hint}"}
    return derived


@tool
def lookup_material(
    name: Annotated[
        str | None,
        Field(description="Material, e.g. 'S45C', '1045', 'A6061-T6', 'SUS304', 'POM'."),
    ] = None,
    property: Annotated[
        str | None,
        Field(
            description="One property, e.g. 'elasticModulus', 'yieldStrength', 'density', 'specificHeat'."
        ),
    ] = None,
) -> dict[str, Any]:
    """Sourced material properties (E, G, Poisson's ratio, density, yield and tensile strength,
    elongation, hardness, thermal expansion, conductivity and specific heat capacity). Without arguments: the list of
    materials. Each value is input-ready for calculate and says whether it is a typical value
    or a specified minimum, its condition (temper, heat treatment, size) and the page it came
    from. Prefer 'minimum' strengths for safety checks."""
    return materials.lookup(name, property)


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


def _report_command(args: argparse.Namespace) -> int:
    """``mechcalc-mcp report chain.json``: a sheet without a model in the loop."""
    data = json.loads(Path(args.chain).read_text(encoding="utf-8"))
    spec = data if isinstance(data, dict) else {"steps": data}
    try:
        nodes = adapter.build_nodes(spec.get("steps") or [])
    except adapter.InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    built = report.build(
        nodes,
        args.title or spec.get("title"),
        fmt=args.format,
        lang=args.lang,
        header=spec.get("header"),
    )
    if built.get("status") != "ok":
        print(adapter.error_text(built), file=sys.stderr)
        return 1
    if args.output:
        Path(args.output).write_text(built["text"], encoding="utf-8", newline="")
        print(f"wrote {args.output}", file=sys.stderr)
    else:
        sys.stdout.write(built["text"])
    return 0


def _verify_command(args: argparse.Namespace) -> int:
    """``mechcalc-mcp verify sheet.json``: recompute a replay block (or a JSON sheet)."""
    data = json.loads(Path(args.replay).read_text(encoding="utf-8-sig"))
    verdict = report.verify(data.get("replay", data) if isinstance(data, dict) else data)
    print(json.dumps(adapter.json_safe(verdict), ensure_ascii=False, indent=1))
    return 0 if verdict.get("match") else 1


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="mechcalc-mcp", description=__doc__.splitlines()[0])
    parser.add_argument(
        "--http", action="store_true", help="serve streamable HTTP instead of stdio"
    )
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    commands = parser.add_subparsers(dest="command")
    sheet_cmd = commands.add_parser(
        "report", help="write a calculation sheet for a chain JSON file (no model needed)"
    )
    sheet_cmd.add_argument(
        "chain", help="a JSON list of steps, or {title?, header?, steps} with the same steps"
    )
    sheet_cmd.add_argument("--format", choices=sheet.FORMATS, default="markdown")
    sheet_cmd.add_argument("--lang", choices=tuple(sheet.LABELS), default="en")
    sheet_cmd.add_argument("--title")
    sheet_cmd.add_argument("-o", "--output", help="file to write; standard output otherwise")
    verify_cmd = commands.add_parser("verify", help="recompute a replay block or a JSON sheet")
    verify_cmd.add_argument("replay")
    args = parser.parse_args(argv)
    if args.command == "report":
        raise SystemExit(_report_command(args))
    if args.command == "verify":
        raise SystemExit(_verify_command(args))
    if args.http:
        server.run("streamable-http", host=args.host, port=args.port)
    else:
        server.run()


if __name__ == "__main__":
    main()
