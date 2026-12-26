"""MCP server for the mechcalc kernel.

The tools are thin adapters over ``mechcalc.runner.dispatch``: they fill in the input
envelope the kernel expects (value, unit, provenance), drop fields an LLM does not need, and
return the kernel's own errors unchanged so the model can correct its next call. The kernel
does all arithmetic; nothing here computes a number.
"""

from __future__ import annotations

import argparse
import functools
import re
from typing import Annotated, Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp_types import ToolAnnotations
from pydantic import BaseModel, Field

from .kernel.index import ENGINE_VERSION, FORMULA_PACK_VERSION, list_formulas
from .runner import dispatch

INSTRUCTIONS = """\
Deterministic mechanical-design calculations: ball screws, servo/motor sizing, bearings,
linear guides, gearboxes, belts, pneumatics, vacuum, fluids, pressure vessels, structures.

Do not compute engineering numbers yourself. Workflow:
1. search_formulas with what you need (English or Korean), or read mechcalc://formulas.
2. describe_formula when you need the exact inputs, allowed values or limitations.
3. calculate (one formula) or calculate_chain (outputs of one feed inputs of the next).
Give every value its unit. When a value is your assumption rather than something the user
stated, set `assumption` to say so; the result records it, and your answer should too.
Report the result's limitations and the verification status to the user.
"""

READ_ONLY = ToolAnnotations(readOnlyHint=True, idempotentHint=True, openWorldHint=False)

server = MCPServer(
    name="mechcalc",
    title="Mechanical design calculator",
    instructions=INSTRUCTIONS,
    version="0.1.0",
)


class Value(BaseModel):
    """One input value."""

    value: float | int | str | bool | list[Any] | dict[str, Any] = Field(
        description="The number, or the option text for choice inputs (see allowed values)."
    )
    unit: str | None = Field(
        default=None,
        description="Unit as written, e.g. 'mm', 'N', 'rpm', 'kg*m^2', 'MPa(g)'. "
        "Required for physical quantities; may be omitted for dimensionless ones.",
    )
    assumption: str | None = Field(
        default=None,
        description="Set when this value is assumed rather than given by the user: why it was chosen.",
    )


class FromStep(BaseModel):
    """Feed an input from an earlier step's output."""

    from_step: str = Field(description="id of the earlier step")
    output: str = Field(description="output name of that step")


class Step(BaseModel):
    id: str = Field(description="Short id for this step, e.g. 'torque'.", max_length=64)
    formula_id: str
    inputs: dict[str, Value | FromStep]


# --- helpers -----------------------------------------------------------------------------


def _compact(value: Any) -> Any:
    """Drop null, empty and false-y noise fields recursively."""
    if isinstance(value, dict):
        return {
            key: _compact(item)
            for key, item in value.items()
            if item is not None and item != [] and item != {}
        }
    if isinstance(value, list):
        return [_compact(item) for item in value]
    return value


_DESCRIPTOR_NOISE = {"nullable": False, "numericDomain": "finite", "pressureReference": None}


def _descriptor(descriptor: dict[str, Any]) -> dict[str, Any]:
    trimmed = {
        key: item
        for key, item in descriptor.items()
        if not (key in _DESCRIPTOR_NOISE and item == _DESCRIPTOR_NOISE[key])
    }
    if trimmed.get("required") is True:
        trimmed.pop("required")
    return _compact(trimmed)


_SUPERSCRIPTS = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def _unit(text: str) -> str:
    """Accept the ASCII spellings models type ('N*m', 'kg*m^2', 'N/mm2', 'um', 'Nm') for the
    kernel's typographic ones ('N·m', 'kg·m²', 'N/mm²', 'µm'). Unknown units pass through and
    the kernel names the accepted ones."""
    unit = text.strip().replace("μ", "µ")
    unit = re.sub(r"\^(-?\d+)", lambda m: m.group(1).translate(_SUPERSCRIPTS), unit)
    unit = re.sub(
        r"(?<=[A-Za-z])([23])(?=$|[/)·*. ])", lambda m: m.group(1).translate(_SUPERSCRIPTS), unit
    )
    unit = re.sub(r"(?<=[A-Za-z²³)])\s*[*.]\s*(?=[A-Za-z])", "·", unit)
    if "×" not in unit and not unit.startswith("x10"):
        unit = re.sub(r"(?<=[A-Za-z²³])\s+(?=[A-Za-z])", "·", unit)
    unit = re.sub(r"^x10(?=⁻)", "×10", unit)
    return {"um": "µm", "Nm": "N·m", "kNm": "kN·m", "Nmm": "N·mm", "Ncm": "N·cm"}.get(unit, unit)


@functools.cache
def _formulas() -> dict[str, dict[str, Any]]:
    return {formula["id"]: formula for formula in list_formulas()}


def _input_descriptor(formula_id: str, name: str) -> dict[str, Any]:
    formula = _formulas().get(formula_id) or {}
    return (formula.get("inputs") or {}).get(name) or {}


def _kernel_value(formula_id: str, name: str, item: Value) -> dict[str, Any]:
    out: dict[str, Any] = {"value": item.value}
    unit = item.unit
    if unit is None:
        descriptor = _input_descriptor(formula_id, name)
        if descriptor.get("type") == "quantity" and descriptor.get("unit") == "1":
            unit = "1"
    if unit is not None:
        out["unit"] = _unit(unit)
    if item.assumption:
        out["source"] = "explicit_assumption"
        out["assumption"] = item.assumption
    else:
        out["source"] = "user_message"
    return out


def _error(result: dict[str, Any]) -> dict[str, Any]:
    return {key: result[key] for key in ("status", "code", "message") if key in result}


def _artifact(artifact: dict[str, Any]) -> dict[str, Any]:
    verification = artifact.get("verification") or {}
    return _compact(
        {
            "formulaId": artifact.get("formulaId"),
            "title": artifact.get("formulaTitleEn") or artifact.get("formulaTitle"),
            "latex": artifact.get("formulaLatex"),
            "outputs": {
                name: {k: out.get(k) for k in ("value", "unit", "kind")}
                if isinstance(out, dict) and "value" in out
                else out
                for name, out in (artifact.get("outputs") or {}).items()
            },
            "inputsUsed": {
                name: {
                    k: v for k, v in item.items() if k in ("value", "unit", "source", "assumption")
                }
                for name, item in (artifact.get("inputs") or {}).items()
            },
            "calculation": artifact.get("calculation"),
            "assumptions": artifact.get("assumptions"),
            "limitations": artifact.get("limitations"),
            "verification": {
                "status": verification.get("status"),
                "level": verification.get("level"),
                "sources": verification.get("sourceLocators"),
            },
        }
    )


# --- tools -------------------------------------------------------------------------------


@server.tool(annotations=READ_ONLY)
def search_formulas(
    query: Annotated[
        str, Field(description="What to calculate, e.g. 'ball screw critical speed'.")
    ],
    domain: Annotated[
        str | None, Field(description="Optional domain filter, e.g. 'ballscrew'.")
    ] = None,
    limit: Annotated[int, Field(ge=1, le=25)] = 8,
) -> dict[str, Any]:
    """Find formulas by keyword. Returns ids, titles, inputs (name -> unit) and outputs."""
    result = dispatch({"op": "search", "query": query, "domain": domain or "", "limit": limit})
    if result.get("status") != "ok":
        return _error(result)
    items = []
    for item in result["items"]:
        formula = _formulas().get(item["formulaId"], {})
        items.append(
            _compact(
                {
                    "formulaId": item["formulaId"],
                    "title": formula.get("titleEn") or item.get("title"),
                    "summary": item.get("summary"),
                    "inputs": {
                        name: (d.get("unit") or d.get("type"))
                        + ("" if d.get("required", True) else " (optional)")
                        for name, d in (item.get("inputs") or {}).items()
                    },
                    "outputs": list((item.get("outputs") or {}).keys()),
                    "verification": (item.get("verification") or {}).get("status"),
                    "contract": None
                    if item.get("contractStatus") == "complete"
                    else item.get("contractStatus"),
                }
            )
        )
    return {"items": items, "hint": "describe_formula gives allowed values and conditions."}


@server.tool(annotations=READ_ONLY)
def describe_formula(formula_id: str) -> dict[str, Any]:
    """Full contract of one formula: inputs with units, allowed values and conditions,
    outputs, LaTeX, assumptions, applicability, limitations and sources."""
    try:
        result = dispatch({"op": "describe", "formulaId": formula_id})
    except Exception:  # noqa: BLE001 - the kernel raises for an unknown id
        return {
            "status": "error",
            "code": "unknown_formula",
            "message": f"No formula {formula_id!r}; use search_formulas.",
        }
    formula = result["formula"]
    title_en = _formulas().get(formula_id, {}).get("titleEn")
    return _compact(
        {
            **{k: v for k, v in formula.items() if k not in ("inputs", "outputs", "engine")},
            "title": title_en or formula.get("title"),
            "inputs": {name: _descriptor(d) for name, d in formula["inputs"].items()},
            "outputs": {name: _descriptor(d) for name, d in formula["outputs"].items()},
        }
    )


@server.tool(annotations=READ_ONLY)
def calculate(
    formula_id: str,
    inputs: Annotated[
        dict[str, Value],
        Field(
            description="Input name -> {value, unit, assumption?}. Names as in describe_formula."
        ),
    ],
) -> dict[str, Any]:
    """Evaluate one formula. Returns outputs in SI units, the substituted expression and
    steps, which inputs were assumed or defaulted, limitations and sources."""
    request = {
        "op": "evaluate",
        "formulaId": formula_id,
        "inputs": {name: _kernel_value(formula_id, name, item) for name, item in inputs.items()},
    }
    result = dispatch(request)
    if result.get("status") != "ok":
        return _error(result)
    return _artifact(result["artifact"])


@server.tool(annotations=READ_ONLY)
def calculate_chain(
    steps: Annotated[
        list[Step],
        Field(
            min_length=1,
            max_length=32,
            description="Steps in any order; an input may be {from_step, output}.",
        ),
    ],
) -> dict[str, Any]:
    """Evaluate several formulas where outputs of one step feed inputs of another, e.g. load
    torque -> acceleration torque -> required motor torque. Units carry through exactly."""
    by_id = {step.id: step for step in steps}
    nodes = []
    for step in steps:
        node_inputs: dict[str, Any] = {}
        for name, item in step.inputs.items():
            if isinstance(item, FromStep):
                if item.from_step not in by_id:
                    return {
                        "status": "error",
                        "code": "invalid_input",
                        "message": f"Unknown step {item.from_step!r}.",
                    }
                node_inputs[name] = {"fromNode": item.from_step, "output": item.output}
            else:
                node_inputs[name] = _kernel_value(step.formula_id, name, item)
        nodes.append({"id": step.id, "formulaId": step.formula_id, "inputs": node_inputs})
    result = dispatch({"op": "evaluate_graph", "nodes": nodes, "parameters": {}})
    if result.get("status") != "ok":
        return _error(result)
    return {
        "order": [item["nodeId"] for item in result["results"]],
        "steps": {item["nodeId"]: _artifact(item["artifact"]) for item in result["results"]},
    }


@server.tool(annotations=READ_ONLY)
def convert_unit(
    kind: Literal[
        "length",
        "acceleration",
        "speed",
        "angle",
        "angularVelocity",
        "mass",
        "density",
        "force",
        "torque",
        "pressure",
        "stress",
        "power",
        "energy",
        "area",
        "volume",
        "flow",
        "inertia",
    ],
    value: float,
    from_unit: str,
    to_unit: str,
    decimals: Annotated[int, Field(ge=0, le=5)] = 4,
) -> dict[str, Any]:
    """Convert a value between units of one quantity (gauge/absolute pressure kept apart)."""
    result = dispatch(
        {
            "op": "convert_unit",
            "kind": kind,
            "value": value,
            "inputUnit": _unit(from_unit),
            "outputUnit": _unit(to_unit),
            "precision": str(decimals),
        }
    )
    if result.get("status") != "ok":
        return _error(result)
    return _compact({k: result.get(k) for k in ("input", "canonical", "output")})


@server.resource(
    "mechcalc://formulas",
    name="formula-index",
    description="One line per formula: id | title | inputs[unit] -> outputs.",
    mime_type="text/plain",
)
def formula_index() -> str:
    lines = dispatch({"op": "index"})["lines"]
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
