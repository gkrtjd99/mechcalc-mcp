"""The plain input and output formats a language model works with, translated to and from the
engine's input records.

A model writes an input as one string, the way an engineer would write it on paper:

    "10 mm"                         a quantity in any unit of its kind
    "0.9"                           a dimensionless or plain number
    "0.9 (assumed: typical ball screw efficiency)"   a value the model chose itself
    "1.5 mm (standard: ISO 261 coarse pitch, M10)"   a value read from a standard table
    "50 mm (bore)"                  any other bracketed text is a note kept on the sheet
    "fixed-free"                    an option of a choice input
    "=screw.loadTorque"             in a chain: the output of an earlier step

The object form ``{"value", "unit", "assumption"}`` (or ``"standard"``) is accepted as well.
Nothing in this module computes an engineering number; it only parses, names and formats what
the engine returns.
"""

from __future__ import annotations

import functools
import hashlib
import math
import re
from decimal import Decimal
from typing import Any

from . import engine
from .numeric import number_text
from .units import from_canonical, normalize_unit_token, to_canonical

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
    ("temperatureDifference", "°F"): "Δ°F",
    ("temperatureDifference", "degF"): "Δ°F",
}


def normalize_unit(text: str, kind: str | None = None) -> str:
    """ASCII spellings models type ('N*m', 'kg*m^2', 'N/mm2', 'um', 'degC') to the engine's
    ('N·m', 'kg·m²', 'N/mm²', 'µm', '°C'). Unknown units pass through; the engine then names
    the accepted ones."""
    unit = text.strip().replace("μ", "µ")
    if (kind, unit) in _KIND_ALIASES:
        return _KIND_ALIASES[(kind, unit)]
    if unit in _WHOLE_UNIT_ALIASES:
        # '℃' or 'deg C' for a temperature difference is a difference too: Δ°C.
        unit = _WHOLE_UNIT_ALIASES[unit]
        return _KIND_ALIASES.get((kind, unit), unit)
    unit = re.sub(r"\^(-?\d+)", lambda m: m.group(1).translate(_SUPERSCRIPTS), unit)
    unit = re.sub(
        r"(?<=[A-Za-z])([23])(?=$|[/)·*. ])", lambda m: m.group(1).translate(_SUPERSCRIPTS), unit
    )
    unit = re.sub(r"(?<=[A-Za-z²³⁴)°])\s*[*.]\s*(?=[A-Za-z°Δµ(])", "·", unit)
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


# The unit a template suggests for a pressure input, by the reference the input requires.
_PRESSURE_TEMPLATE = {"gauge": "bar(g)", "absolute": "kPa(a)", "differential": "kPa(d)"}
_PRESSURE_SUFFIX = {"gauge": "(g)", "absolute": "(a)", "differential": "(d)"}


def _with_reference(unit: Any, descriptor: dict[str, Any]) -> Any:
    """'Pa' -> 'Pa(a)' for a pressure that must be absolute (gauge, differential alike)."""
    suffix = _PRESSURE_SUFFIX.get(descriptor.get("pressureReference"))
    if descriptor.get("kind") == "pressure" and suffix and isinstance(unit, str):
        return unit if unit.endswith(suffix) else unit + suffix
    return unit


def template(formula_id: str) -> dict[str, str]:
    """A fill-in form for a formula's inputs: replace each '?' with a value."""
    form: dict[str, str] = {}
    for name, d in ((formulas().get(formula_id) or {}).get("inputs") or {}).items():
        kind = d.get("type")
        if kind in ("text", "number") and d.get("allowedValues"):
            text = " | ".join(_default_text(v) for v in d["allowedValues"])
        elif kind == "quantity":
            unit = d.get("unit")
            if d.get("kind") == "pressure" and d.get("pressureReference") in _PRESSURE_TEMPLATE:
                unit = _PRESSURE_TEMPLATE[d["pressureReference"]]
            unit = _PREFERRED.get(d.get("kind"), unit)
            text = "?" if unit in (None, "1") else f"? {unit}"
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
            if isinstance(value, dict) and value.get("type") == "quantity":
                value = {**value, "unit": _with_reference(value.get("unit") or d.get("unit"), d)}
            text = _default_text(value)
            if isinstance(value, int | float) and d.get("unit") not in (None, "1"):
                text += f" {_with_reference(d['unit'], d)}"
            notes.append(f"default {text}")
        elif default is not None:
            notes.append(f"default {default}")
        form[name] = text + (f"  ({'; '.join(notes)})" if notes else "")
    return form


TEMPLATE_HINT = (
    "Fill in each '?'. Any unit of the same kind works ('10 mm', '0.4 in'). Append "
    "'(assumed: why)' to a value you chose rather than one the user gave; other bracketed "
    "text ('50 mm (bore)') is kept as a note. Leave out optional "
    "inputs you do not need. In a chain, '=step.output' takes an earlier step's output."
)


# --- parsing inputs ----------------------------------------------------------------------

NUMBER = re.compile(r"^([-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?)\s*(.*)$")
_THOUSANDS = re.compile(r"^([-+]?\d{1,3}(?:,\d{3})+)(?![\d,])")
# The text inside an annotation: anything but brackets, or one level of nested brackets
# ('(assumed: typical (catalog) value)').
_ANNOTATION_TEXT = r"((?:[^()\[\]]|\([^()\[\]]*\)|\[[^()\[\]]*\])*?)"
_ASSUMED = re.compile(
    r"\s*[(\[]\s*(?:assumed|assumption|assume|가정)\s*[:：]?\s*"
    + _ANNOTATION_TEXT
    + r"\s*[)\]]\s*$",
    re.IGNORECASE,
)
_STANDARD = re.compile(
    r"\s*[(\[]\s*(?:standard|std|규격|표준)\s*[:：]\s*" + _ANNOTATION_TEXT + r"\s*[)\]]\s*$",
    re.IGNORECASE,
)
# A trailing note in brackets: '50 mm (bore)', '0.3 (from catalog)'.
_NOTE = re.compile(r"\s*[(\[]\s*([^()\[\]]*?)\s*[)\]]\s*$")
# Bracketed suffixes that belong to a unit, not a note: pressure references (g), (a), (d),
# standard volumes (std), horsepower (I), (M), section modulus (section).
_UNIT_SUFFIXES = {
    "g", "a", "d", "abs", "gauge", "absolute", "diff", "differential", "std", "n", "normal",
    "i", "m", "mech", "metric", "section",
}  # fmt: skip
STEP_ID = re.compile(r"^[\w-]{1,64}$")
_REFERENCE = re.compile(r"^=\s*([\w-]{1,64})\.([A-Za-z0-9_]{1,128})\s*$")


class InputError(ValueError):
    """An input the model wrote that cannot be read; the message says how to write it."""


def split_number(text: str, what: str) -> tuple[str, str] | None:
    """'1,200.5 mm' -> ('1200.5', 'mm'); None when the text does not start with a number.
    Commas between groups of three digits are thousands separators. A number beyond the
    float range raises InputError."""
    text = text.strip()
    grouped = _THOUSANDS.match(text)
    if grouped:
        text = grouped.group(1).replace(",", "") + text[grouped.end() :]
    match = NUMBER.match(text)
    if not match:
        return None
    if match.group(2).startswith(","):
        raise InputError(
            f"{what}: could not read {text!r}; write numbers with a decimal point and without "
            "thousands separators, e.g. '1200.5 mm'."
        )
    if not math.isfinite(float(match.group(1))):
        raise InputError(f"{what}: {match.group(1)} is outside the supported numeric range.")
    return match.group(1), match.group(2).strip()


def _number(text: str) -> int | float:
    value = float(text)
    return int(value) if value.is_integer() and abs(value) < 2**53 else value


def _choice_key(value: Any) -> str:
    return re.sub(r"[\s_-]+", "-", str(value).strip().lower())


def _choice(name: str, value: Any, allowed: list[Any], written: str | None = None) -> Any:
    """The allowed value the model meant: text compared without case, with '_' and ' ' read as
    '-'; a number equal to an allowed value rounded to the digits written ('3.333' for 10/3)."""
    listed = ", ".join(_default_text(v) for v in allowed)
    if isinstance(value, bool) or any(isinstance(v, bool) for v in allowed):
        return value
    if all(isinstance(v, str) for v in allowed):
        matches = [v for v in allowed if _choice_key(v) == _choice_key(value)]
    elif isinstance(value, int | float):
        matches = [v for v in allowed if isinstance(v, int | float) and v == value]
        if not matches and written is not None:
            places = -Decimal(written).normalize().as_tuple().exponent
            matches = [
                v
                for v in allowed
                if isinstance(v, int | float)
                and places > 0
                and Decimal(repr(float(v))).quantize(Decimal(1).scaleb(-places)) == Decimal(written)
            ]
    else:
        matches = []
    if len(matches) != 1:
        raise InputError(f"{name}: {value!r} is not one of the allowed values: {listed}.")
    return matches[0]


def parse_input(formula_id: str, name: str, raw: Any, *, allow_reference: bool) -> dict[str, Any]:
    """One model-written input to the engine's input record (or chain reference)."""
    descriptor = input_descriptor(formula_id, name)
    kind = descriptor.get("type")
    assumption = None
    standard = None
    unit = None

    written = None
    note_text = None
    if isinstance(raw, dict) and ("from_step" in raw or "fromNode" in raw):
        if not allow_reference:
            raise InputError(f"{name}: references to other steps work only in a chain.")
        step = raw.get("from_step") or raw.get("fromNode")
        output = raw.get("output")
        if not isinstance(step, str) or not isinstance(output, str) or not output.strip():
            raise InputError(
                f"{name}: a reference needs the step and its output, e.g. "
                f"{{'from_step': 'screw', 'output': 'loadTorque'}} or '=screw.loadTorque'."
            )
        return {"fromNode": step, "output": output}
    if isinstance(raw, dict) and "value" in raw and kind != "object":
        value = raw["value"]
        unit = raw.get("unit")
        assumption = raw.get("assumption")
        standard = raw.get("standard")
        note_text = raw.get("note") if isinstance(raw.get("note"), str) else None
        if assumption and standard:
            raise InputError(
                f"{name}: a value is either assumed or read from a standard, not both."
            )
        if unit is not None and not isinstance(unit, str):
            raise InputError(f"{name}: unit must be text, e.g. 'mm', got {unit!r}.")
        if unit is not None and not unit.strip():
            unit = None
        if isinstance(value, str) and unit is None:
            parsed = parse_input(
                formula_id,
                name,
                value
                + (f" (assumed: {assumption})" if assumption else "")
                + (f" (standard: {standard})" if standard else ""),
                allow_reference=allow_reference,
            )
            if note_text and note_text.strip():
                joined = "; ".join(t for t in (parsed.get("note"), note_text.strip()) if t)
                parsed["note"] = joined[:1000]
            return parsed
    elif isinstance(raw, str):
        text = raw.strip()
        reference = _REFERENCE.match(text)
        if reference:
            if not allow_reference:
                raise InputError(f"{name}: '=step.output' works only in calculate_chain.")
            return {"fromNode": reference.group(1), "output": reference.group(2)}
        notes: list[str] = []
        for _ in range(4):  # '(assumed: …)', '(standard: …)' and notes, in any order
            assumed = _ASSUMED.search(text)
            from_table = None if assumed else _STANDARD.search(text)
            if assumed and assumption is None:
                assumption = assumed.group(1) or "assumed"
                text = text[: assumed.start()].strip()
            elif from_table and standard is None:
                standard = from_table.group(1)
                if not standard:
                    raise InputError(
                        f"{name}: say which standard, e.g. '1.5 mm (standard: ISO 261, M10)'."
                    )
                text = text[: from_table.start()].strip()
            elif (note := _note(text, descriptor)) is not None:
                notes.insert(0, note[1])
                text = text[: note[0]].strip()
            else:
                break
        if assumption and standard:
            raise InputError(
                f"{name}: a value is either assumed or read from a standard, not both."
            )
        note_text = "; ".join(notes) or None
        if kind == "text":
            value = text
        elif kind == "boolean":
            if text.lower() not in ("true", "false", "yes", "no"):
                raise InputError(f"{name}: write true or false.")
            value = text.lower() in ("true", "yes")
        else:
            parts = split_number(text, name)
            if parts is None:
                expected = template(formula_id).get(name, "<number> <unit>")
                if "," in text:
                    expected += "; write numbers without thousands separators"
                raise InputError(f"{name}: could not read {raw!r}; write it like {expected!r}.")
            written = parts[0]
            value = _number(written)
            unit = parts[1] or None
    else:
        value = raw

    if kind == "number" and unit:
        if unit.strip() != "%" or not isinstance(value, int | float) or isinstance(value, bool):
            raise InputError(f"{name} is a plain number; write it without a unit (got {unit!r}).")
        value = float(Decimal(written if written is not None else repr(value)) / 100)
        written, unit = None, None
    allowed = descriptor.get("allowedValues")
    if kind in ("text", "number") and allowed:
        if kind == "text" and not isinstance(value, str):
            raise InputError(
                f"{name}: write one of: {', '.join(_default_text(v) for v in allowed)}."
            )
        value = _choice(name, value, allowed, written)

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
    elif standard:
        out["source"] = "standard_table"
        out["sourceId"] = str(standard)[:256]
    else:
        out["source"] = "user_message"
    if note_text and str(note_text).strip():
        out["note"] = str(note_text).strip()[:1000]
    return out


def _note(text: str, descriptor: dict[str, Any]) -> tuple[int, str] | None:
    """``(start, note)`` when ``text`` ends in a bracketed free-text note, such as '50 mm
    (bore)' or 'true (checked on the drawing)'; None when there is none or the brackets are
    part of the unit ('6 bar(g)', '1 m³(std)', 'J/(kg·K)'). Free-text inputs keep their text."""
    kind = descriptor.get("type")
    if kind == "text" and not descriptor.get("allowedValues"):
        return None
    match = _NOTE.search(text)
    if not match or not match.group(1):
        return None
    content, before = match.group(1), text[: match.start()]
    if content.lower().replace(" ", "") in _UNIT_SUFFIXES:
        return None
    if kind == "quantity":
        unit = (split_number(before, "value") or ("", before))[1]
        attached = before and not before[-1].isspace() and not text[match.start()].isspace()
        whole = (split_number(text, "value") or ("", ""))[1]
        if (
            attached
            and unit
            and (unit[-1] in "/·*.^-" or _unit_fits(whole, descriptor.get("kind")))
        ):
            return None  # 'J/(kg·K)', 'µm/(m·K)': the brackets close the unit
        if not unit and not attached and _unit_fits(content, descriptor.get("kind")):
            return None  # '50 (mm)': the unit in brackets
    return match.start(), content


def _unit_fits(unit: str, kind: Any) -> bool:
    if not unit or not isinstance(kind, str):
        return False
    try:
        normalize_unit_token(kind, normalize_unit(unit, kind))
    except Exception:  # noqa: BLE001 - any unit the table cannot read does not fit
        return False
    return True


def check_input_names(formula_id: str, inputs: dict[str, Any], step: str | None = None) -> None:
    """Refuse input names the formula does not have, naming the likely intended ones and the
    required inputs still missing, before any value is read."""
    formula = formulas().get(formula_id)
    unknown = [str(name) for name in inputs if formula and name not in formula.get("inputs", {})]
    if unknown:
        message = engine.unknown_input_message(formula, unknown, list(inputs))
        raise InputError(f"{step}: {message}" if step else message)


def build_nodes(steps: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Model-written steps ``[{id, formula_id, inputs}]`` to engine chain nodes."""
    ids = {step["id"] for step in steps}
    nodes = []
    for step in steps:
        if not STEP_ID.match(str(step["id"])):
            raise InputError(
                f"Step id {step['id']!r} cannot be referenced as '=id.output'; use 1-64 letters, "
                "digits, '_' or '-', e.g. 'screw' or 'z_axis'."
            )
        formula_id = step["formula_id"]
        if formula_id not in formulas():
            raise InputError(f"Unknown formula {formula_id!r}; use search_formulas.")
        check_input_names(formula_id, step["inputs"], str(step["id"]))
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
    if isinstance(value, float) and not math.isfinite(value):
        return "NaN" if value != value else ("∞" if value > 0 else "-∞")
    if value == 0:
        return "0"
    if 1e4 <= abs(value) < 1e7:
        return f"{value:.0f}"
    return f"{value:.4g}"


def _finite(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool) and math.isfinite(value)


def convert(kind: str, value: float, unit: str, target: str) -> float | None:
    if kind == "time" and _finite(value):
        # The engine's convert covers linear kinds without time; units.py has time units.
        try:
            source = normalize_unit_token(kind, unit)["unit"]
            result = from_canonical(kind, to_canonical(kind, value, source), target)
        except Exception:  # noqa: BLE001 - an unknown time unit is simply not converted
            return None
        return result if math.isfinite(result) else None
    if kind not in CONVERT_KINDS:
        return None
    result = engine.convert(kind, value, unit, target)
    return result["value"] if result["status"] == "ok" else None


def _reference_unit(output: dict[str, Any], unit: str) -> str:
    """A pressure output's unit with its reference: 'Pa' -> 'Pa(a)'."""
    return _with_reference(unit, output) if unit else unit


def stored_unit(output: dict[str, Any]) -> str:
    """The unit an output's exact value is in, with a pressure's reference: 'Pa(a)'."""
    return _reference_unit(output, output.get("unit") or "")


def display_unit(output: dict[str, Any]) -> str | None:
    """The unit an engineer reads a quantity output in: the formula's display unit or a
    customary one (rpm, MPa, mm, kPa(a), h for long times); None for non-quantities."""
    if output.get("type") != "quantity":
        return None
    kind = output.get("kind")
    unit = _reference_unit(output, output.get("unit") or "")
    target = output.get("displayUnit")
    target = "rpm" if target == "r/min" else target
    if not target or target == unit or target == output.get("unit"):
        target = _PREFERRED.get(kind)
    if kind == "pressure" and _PRESSURE_SUFFIX.get(output.get("pressureReference")):
        target = _with_reference(target or "kPa", output)
    if kind == "time" and output.get("unit") == "s" and not target:
        value = output.get("value")
        target = "h" if _finite(value) and abs(value) >= 3600 else None
    return target or unit


def in_unit(output: dict[str, Any], target: str) -> float | None:
    """A numeric quantity output in ``target``, converted by the engine's unit tables."""
    value = output.get("value")
    if not _finite(value):
        return None
    unit = _reference_unit(output, output.get("unit") or "")
    if target in (unit, output.get("unit")):
        return value
    return convert(output.get("kind"), value, unit, target)


def display(output: dict[str, Any]) -> tuple[float, str] | None:
    """The value and unit an engineer reads a quantity output in (see ``display_unit``),
    converted by the engine; SI when the conversion is not available."""
    value = output.get("value")
    if output.get("type") != "quantity" or not isinstance(value, (int, float)):
        return None
    unit = _reference_unit(output, output.get("unit") or "")
    if not math.isfinite(value):
        return value, unit
    target = display_unit(output)
    if target and target != unit:
        shown = in_unit(output, target)
        if shown is not None:
            return shown, target
    return value, unit


def validation_lines(output: Any) -> list[str] | None:
    """'FAIL: <title>: <message>' per verdict of a validationList output; None otherwise."""
    if not isinstance(output, dict) or output.get("type") != "validationList":
        return None
    items = output.get("items") if "items" in output else output.get("value")
    lines = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        status = str(item.get("status") or "unknown").upper()
        title = item.get("title") or item.get("id") or "check"
        message = item.get("message")
        lines.append(f"{status}: {title}" + (f": {message}" if message else ""))
    return lines


def _brief(value: Any, depth: int = 0) -> str:
    if isinstance(value, dict):
        return "{" + ", ".join(f"{k}: {_brief(v, depth + 1)}" for k, v in value.items()) + "}"
    if isinstance(value, list | tuple):
        return "[" + ", ".join(_brief(v, depth + 1) for v in value) + "]"
    if isinstance(value, float | int) and not isinstance(value, bool):
        return fmt(value)
    return str(value).lower() if isinstance(value, bool) else str(value)


def object_text(value: Any, limit: int = 600) -> str:
    """An object output, compactly: '[{id: A, spanMm: 800, rpm: 2831}]'."""
    text = _brief(value)
    return text if len(text) <= limit else text[: limit - 1] + "…"


def readable(output: Any) -> str | None:
    """'2831 rpm (296.5 rad/s)' for a quantity output, '∞ (unbounded)' for an infinite one,
    'FAIL: title: message; …' for verdicts, compact text for an object, the value otherwise."""
    lines = validation_lines(output)
    if lines is not None:
        return "; ".join(lines) if lines else "no checks"
    if not isinstance(output, dict) or "value" not in output:
        return None
    value = output["value"]
    if isinstance(value, float) and not math.isfinite(value):
        unit = _reference_unit(output, output.get("unit") or "")
        if value != value:
            return "NaN (not a number)"
        sign = "" if value > 0 else "-"
        return f"{sign}∞" + (f" {unit}" if unit not in ("", "1") else "") + " (unbounded)"
    if output.get("type") == "object" or isinstance(value, dict | list):
        return object_text(value)
    shown = display(output)
    if shown is not None:
        unit = _reference_unit(output, output.get("unit") or "")
        si = f"{fmt(value)} {unit}" if unit not in ("", "1") else fmt(value)
        if shown[1] != unit:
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
    if source == "standard_table":
        return f"standard: {item.get('sourceId')}"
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
        text = str(value).lower() if isinstance(value, bool) else str(value)
    note = f"; note: {item['note']}" if item.get("note") else ""
    return f"{text} [{input_note(item)}{note}]"


def summarize(artifact: dict[str, Any]) -> dict[str, Any]:
    """An engine calculation artifact, trimmed to what a model needs to answer from."""
    verification = artifact.get("verification") or {}
    outputs = artifact.get("outputs") or {}
    inputs = artifact.get("inputs") or {}
    results: dict[str, Any] = {
        name: validation_lines(out) if validation_lines(out) is not None else readable(out)
        for name, out in outputs.items()
    }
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
                name: {"value": json_safe(out.get("value")), "unit": out.get("unit")}
                for name, out in outputs.items()
                if isinstance(out, dict)
                and isinstance(out.get("value"), (int, float))
                and not isinstance(out.get("value"), bool)
            },
        }
    )


def json_safe(value: Any) -> Any:
    """``value`` with every non-finite number written as text ('Infinity', '-Infinity', 'NaN'),
    so no tool result carries a number JSON cannot represent."""
    if isinstance(value, float) and not math.isfinite(value):
        return number_text(value)
    if isinstance(value, dict):
        return {k: json_safe(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [json_safe(v) for v in value]
    return value


def compact(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: compact(v) for k, v in value.items() if v not in (None, [], {}, "")}
    if isinstance(value, list):
        return [compact(v) for v in value]
    return value


def error(result: dict[str, Any]) -> dict[str, Any]:
    keys = (
        "status", "code", "message", "detail", "nodeId", "missing", "suggestions", "input",
        "unit", "expected", "examples", "nonFinite",
    )  # fmt: skip
    return json_safe({key: result[key] for key in keys if key in result})


def error_text(result: dict[str, Any]) -> str:
    """An engine error as one line: code, message, detail, step and missing inputs."""
    err = error(result)
    text = f"Error ({err.get('code', 'error')}): {err.get('message', '')}"
    if err.get("detail"):
        text += f" {err['detail']}"
    if err.get("nodeId"):
        text += f" (step {err['nodeId']})"
    missing = [
        m.get("name") + (f" ({_condition(m['when'])})" if m.get("when") else "")
        for m in err.get("missing") or []
        if isinstance(m, dict) and isinstance(m.get("name"), str)
    ]
    if missing:
        text += f" Missing: {', '.join(missing)}."
    return text


def input_error(exc: InputError) -> dict[str, Any]:
    return {"status": "error", "code": "invalid_input", "message": str(exc)}


# --- identity ----------------------------------------------------------------------------


def fingerprint(results: list[dict[str, Any]]) -> str:
    """sha256 over the exact outputs of every step, in the engine's canonical JSON. An
    infinite value enters as the text 'Infinity', so it is not confused with null; finite
    values hash exactly as before."""
    exact = [
        {
            "step": item["nodeId"],
            "outputs": {
                name: {"value": json_safe(out.get("value")), "unit": out.get("unit")}
                for name, out in (item["artifact"].get("outputs") or {}).items()
                if isinstance(out, dict)
            },
        }
        for item in results
    ]
    return "sha256:" + hashlib.sha256(engine.stable_json(exact).encode("utf-8")).hexdigest()
