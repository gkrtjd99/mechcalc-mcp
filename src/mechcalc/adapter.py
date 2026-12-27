"""The plain input and output formats a language model works with, translated to and from the
engine's input records.

A model writes an input as one string, the way an engineer would write it on paper:

    "10 mm"                         a quantity in any unit of its kind
    "0.9"                           a dimensionless or plain number
    "0.9 (assumed: typical ball screw efficiency)"   a value the model chose itself
    "fixed-free"                    an option of a choice input
    "=screw.loadTorque"             in a chain: the output of an earlier step

The object form ``{"value", "unit", "assumption"}`` is accepted as well. Nothing in this module
computes an engineering number; it only parses, names and formats what the engine returns.
"""

from __future__ import annotations

import functools
import hashlib
import re
from typing import Any

from . import engine
from .numeric import number_text

# --- units -------------------------------------------------------------------------------

_SUPERSCRIPTS = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
_WHOLE_UNIT_ALIASES = {
    "um": "µm",
    "Nm": "N·m",
    "kNm": "kN·m",
    "Nmm": "N·mm",
    "Ncm": "N·cm",
    "degC": "°C",
    "℃": "°C",
    "deg C": "°C",
    "sec": "s",
    "msec": "ms",
    "°": "deg",
    "r/min": "rpm",
    "RPM": "rpm",
}
_KIND_ALIASES = {
    ("acceleration", "g"): "g0",
    ("acceleration", "G"): "g0",
    ("temperature", "C"): "°C",
    ("temperatureDifference", "°C"): "Δ°C",
    ("temperatureDifference", "C"): "Δ°C",
    ("temperatureDifference", "degC"): "Δ°C",
}


def normalize_unit(text: str, kind: str | None = None) -> str:
    """ASCII spellings models type ('N*m', 'kg*m^2', 'N/mm2', 'um', 'degC') to the engine's
    ('N·m', 'kg·m²', 'N/mm²', 'µm', '°C'). Unknown units pass through; the engine then names
    the accepted ones."""
    unit = text.strip().replace("μ", "µ")
    if (kind, unit) in _KIND_ALIASES:
        return _KIND_ALIASES[(kind, unit)]
    if unit in _WHOLE_UNIT_ALIASES:
        return _WHOLE_UNIT_ALIASES[unit]
    unit = re.sub(r"\^(-?\d+)", lambda m: m.group(1).translate(_SUPERSCRIPTS), unit)
    unit = re.sub(
        r"(?<=[A-Za-z])([23])(?=$|[/)·*. ])", lambda m: m.group(1).translate(_SUPERSCRIPTS), unit
    )
    unit = re.sub(r"(?<=[A-Za-z²³)])\s*[*.]\s*(?=[A-Za-z])", "·", unit)
    if "×" not in unit and not unit.startswith("x10"):
        unit = re.sub(r"(?<=[A-Za-z²³])\s+(?=[A-Za-z])", "·", unit)
    unit = re.sub(r"^x10(?=⁻)", "×10", unit)
    unit = _KIND_ALIASES.get((kind, unit), unit)
    return _WHOLE_UNIT_ALIASES.get(unit, unit)


# --- formula contracts -------------------------------------------------------------------


@functools.cache
def formulas() -> dict[str, dict[str, Any]]:
    return {formula["id"]: formula for formula in engine.formulas()}


def title(formula_id: str) -> str:
    formula = formulas().get(formula_id) or {}
    return formula.get("titleEn") or formula.get("title") or formula_id


def input_descriptor(formula_id: str, name: str) -> dict[str, Any]:
    return ((formulas().get(formula_id) or {}).get("inputs") or {}).get(name) or {}


def _condition(when: Any) -> str:
    if isinstance(when, dict) and "equals" in when:
        field, value = when["equals"]
        return f"only when {field} = {value}"
    if isinstance(when, dict) and "in" in when:
        field, values = when["in"]
        return f"only when {field} is one of {', '.join(map(str, values))}"
    return "conditional"


def _default_text(value: Any) -> str:
    if isinstance(value, dict) and value.get("type") == "quantity":
        unit = value.get("unit")
        return _default_text(value.get("value")) + ("" if unit in (None, "1") else f" {unit}")
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return number_text(value)
    return str(value)


def template(formula_id: str) -> dict[str, str]:
    """A fill-in form for a formula's inputs: replace each '?' with a value."""
    form: dict[str, str] = {}
    for name, d in ((formulas().get(formula_id) or {}).get("inputs") or {}).items():
        kind = d.get("type")
        if kind == "quantity":
            unit = d.get("unit")
            unit = _PREFERRED.get(d.get("kind"), unit)
            text = "?" if unit in (None, "1") else f"? {unit}"
        elif kind == "text" and d.get("allowedValues"):
            text = " | ".join(map(str, d["allowedValues"]))
        elif kind == "boolean":
            text = "true | false"
        elif kind == "object":
            text = "{...} see describe_formula"
        else:
            text = "?"
        notes = []
        if d.get("required") is False and not d.get("when"):
            notes.append("optional")
        if d.get("when"):
            notes.append(_condition(d["when"]))
        default = d.get("default")
        if isinstance(default, dict) and default.get("kind") == "copy":
            notes.append(f"defaults to {default.get('from')}")
        elif isinstance(default, dict) and default.get("kind") == "literal":
            value = default.get("value")
            text = _default_text(value)
            if isinstance(value, int | float) and d.get("unit") not in (None, "1"):
                text += f" {d['unit']}"
            notes.append(f"default {text}")
        elif default is not None:
            notes.append(f"default {default}")
        form[name] = text + (f"  ({'; '.join(notes)})" if notes else "")
    return form


TEMPLATE_HINT = (
    "Fill in each '?'. Any unit of the same kind works ('10 mm', '0.4 in'). Append "
    "'(assumed: why)' to a value you chose rather than one the user gave. Leave out optional "
    "inputs you do not need. In a chain, '=step.output' takes an earlier step's output."
)


# --- parsing inputs ----------------------------------------------------------------------

NUMBER = re.compile(r"^([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)\s*(.*)$")
_ASSUMED = re.compile(
    r"\s*[(\[]\s*(?:assumed|assumption|assume|가정)\s*[:：]?\s*(.*?)\s*[)\]]\s*$", re.IGNORECASE
)
_REFERENCE = re.compile(r"^=\s*([A-Za-z0-9_-]{1,64})\.([A-Za-z0-9_]{1,128})\s*$")


class InputError(ValueError):
    """An input the model wrote that cannot be read; the message says how to write it."""


def _number(text: str) -> int | float:
    value = float(text)
    return int(value) if value.is_integer() and abs(value) < 2**53 else value


def parse_input(formula_id: str, name: str, raw: Any, *, allow_reference: bool) -> dict[str, Any]:
    """One model-written input to the engine's input record (or chain reference)."""
    descriptor = input_descriptor(formula_id, name)
    kind = descriptor.get("type")
    assumption = None
    unit = None

    if isinstance(raw, dict) and ("from_step" in raw or "fromNode" in raw):
        if not allow_reference:
            raise InputError(f"{name}: references to other steps work only in a chain.")
        return {"fromNode": raw.get("from_step") or raw.get("fromNode"), "output": raw["output"]}
    if isinstance(raw, dict) and "value" in raw and kind != "object":
        value = raw["value"]
        unit = raw.get("unit")
        assumption = raw.get("assumption")
        if isinstance(value, str) and unit is None:
            return parse_input(
                formula_id,
                name,
                value + (f" (assumed: {assumption})" if assumption else ""),
                allow_reference=allow_reference,
            )
    elif isinstance(raw, str):
        text = raw.strip()
        reference = _REFERENCE.match(text)
        if reference:
            if not allow_reference:
                raise InputError(f"{name}: '=step.output' works only in calculate_chain.")
            return {"fromNode": reference.group(1), "output": reference.group(2)}
        assumed = _ASSUMED.search(text)
        if assumed:
            assumption = assumed.group(1) or "assumed"
            text = text[: assumed.start()].strip()
        if kind == "text":
            value = text
        elif kind == "boolean":
            if text.lower() not in ("true", "false", "yes", "no"):
                raise InputError(f"{name}: write true or false.")
            value = text.lower() in ("true", "yes")
        else:
            match = NUMBER.match(text)
            if not match:
                expected = template(formula_id).get(name, "<number> <unit>")
                raise InputError(f"{name}: could not read {raw!r}; write it like {expected!r}.")
            value = _number(match.group(1))
            unit = match.group(2) or None
    else:
        value = raw

    out: dict[str, Any] = {"value": value}
    if kind == "quantity":
        if unit is None and descriptor.get("unit") == "1":
            unit = "1"
        if unit is not None:
            out["unit"] = normalize_unit(unit, descriptor.get("kind"))
    elif unit:
        out["unit"] = normalize_unit(unit, descriptor.get("kind"))
    if assumption:
        out["source"] = "explicit_assumption"
        out["assumption"] = str(assumption)[:1000]
    else:
        out["source"] = "user_message"
    return out


def build_nodes(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Model-written steps ``[{id, formula_id, inputs}]`` to engine chain nodes."""
    ids = {step["id"] for step in steps}
    nodes = []
    for step in steps:
        formula_id = step["formula_id"]
        if formula_id not in formulas():
            raise InputError(f"Unknown formula {formula_id!r}; use search_formulas.")
        inputs = {}
        for name, raw in step["inputs"].items():
            parsed = parse_input(formula_id, name, raw, allow_reference=True)
            if "fromNode" in parsed and parsed["fromNode"] not in ids:
                raise InputError(f"{step['id']}.{name}: no step named {parsed['fromNode']!r}.")
            inputs[name] = parsed
        nodes.append({"id": step["id"], "formulaId": formula_id, "inputs": inputs})
    return nodes


# --- results -----------------------------------------------------------------------------

CONVERT_KINDS = engine.CONVERTIBLE_KINDS
# Units engineers read more easily than SI, per kind.
_PREFERRED = {"angularSpeed": "rpm", "stress": "MPa", "length": "mm", "flow": "L/min"}


def fmt(value: float) -> str:
    """Four significant digits for reading; the exact value is always returned alongside."""
    if value == 0:
        return "0"
    if 1e4 <= abs(value) < 1e7:
        return f"{value:.0f}"
    return f"{value:.4g}"


def convert(kind: str, value: float, unit: str, target: str) -> float | None:
    if kind not in CONVERT_KINDS:
        return None
    result = engine.convert(kind, value, unit, target)
    return result["value"] if result["status"] == "ok" else None


def display(output: dict[str, Any]) -> tuple[float, str] | None:
    """The value and unit an engineer reads a quantity output in: the formula's display unit
    or a customary one (rpm, MPa, mm), converted by the engine; SI when neither applies."""
    value = output.get("value")
    if output.get("type") != "quantity" or not isinstance(value, (int, float)):
        return None
    unit = output.get("unit") or ""
    target = output.get("displayUnit")
    target = "rpm" if target == "r/min" else target
    if not target or target == unit:
        target = _PREFERRED.get(output.get("kind"))
    if target and target != unit:
        shown = convert(output.get("kind"), value, unit, target)
        if shown is not None:
            return shown, target
    return value, unit


def readable(output: Any) -> str | None:
    """'2831 rpm (296.5 rad/s)' for a quantity output; the value as text otherwise."""
    if not isinstance(output, dict) or "value" not in output:
        return None
    value = output["value"]
    shown = display(output)
    if shown is not None:
        si = (
            f"{fmt(value)} {output.get('unit')}"
            if output.get("unit") not in (None, "1")
            else fmt(value)
        )
        if shown[1] != output.get("unit"):
            return f"{fmt(shown[0])} {shown[1]} ({si})"
        return si
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return fmt(value)
    if isinstance(value, (str, bool)):
        return str(value)
    return None


def input_note(item: dict[str, Any]) -> str:
    source = item.get("source")
    if source == "explicit_assumption":
        return f"assumed: {item.get('assumption')}"
    if source == "formula_default":
        return "formula default"
    if source == "derived_result":
        return f"from {str(item.get('sourceId') or '').removeprefix('graph:')}"
    return "given"


def input_text(item: dict[str, Any]) -> str:
    value = item.get("value")
    unit = item.get("unit")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        text = fmt(value) + (f" {unit}" if unit and unit != "1" else "")
    else:
        text = str(value)
    return f"{text} [{input_note(item)}]"


def summarize(artifact: dict[str, Any]) -> dict[str, Any]:
    """An engine calculation artifact, trimmed to what a model needs to answer from."""
    verification = artifact.get("verification") or {}
    outputs = artifact.get("outputs") or {}
    inputs = artifact.get("inputs") or {}
    results = {name: readable(out) for name, out in outputs.items()}
    return compact(
        {
            "formula": f"{artifact.get('formulaTitleEn') or artifact.get('formulaTitle')} "
            f"({artifact.get('formulaId')})",
            "results": {k: v for k, v in results.items() if v is not None},
            "inputs": {name: input_text(item) for name, item in inputs.items()},
            "expression": (artifact.get("calculation") or {}).get("numericExpression"),
            "assumptions": artifact.get("assumptions"),
            "limitations": artifact.get("limitations"),
            "verification": f"{verification.get('status')} ({verification.get('level')})",
            "sources": [
                f"{s.get('sourceId')}: {s.get('locator')}"
                for s in verification.get("sourceLocators") or []
            ],
            "exact": {
                name: {k: out.get(k) for k in ("value", "unit")}
                for name, out in outputs.items()
                if isinstance(out, dict)
                and isinstance(out.get("value"), (int, float))
                and not isinstance(out.get("value"), bool)
            },
        }
    )


def compact(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: compact(v) for k, v in value.items() if v not in (None, [], {}, "")}
    if isinstance(value, list):
        return [compact(v) for v in value]
    return value


def error(result: dict[str, Any]) -> dict[str, Any]:
    keys = ("status", "code", "message", "detail", "nodeId", "missing")
    return {key: result[key] for key in keys if key in result}


def input_error(exc: InputError) -> dict[str, Any]:
    return {"status": "error", "code": "invalid_input", "message": str(exc)}


# --- identity ----------------------------------------------------------------------------


def fingerprint(results: list[dict[str, Any]]) -> str:
    """sha256 over the exact outputs of every step, in the engine's canonical JSON."""
    exact = [
        {
            "step": item["nodeId"],
            "outputs": {
                name: {"value": out.get("value"), "unit": out.get("unit")}
                for name, out in (item["artifact"].get("outputs") or {}).items()
                if isinstance(out, dict)
            },
        }
        for item in results
    ]
    return "sha256:" + hashlib.sha256(engine.stable_json(exact).encode("utf-8")).hexdigest()
