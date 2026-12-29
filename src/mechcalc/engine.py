"""Run formulas: check inputs, evaluate one formula or a chain of them, convert units.

Every function returns a plain dict. ``{"status": "ok", ...}`` on success, and on failure
``{"status": "error", "code": ..., "message": ...}`` with one of these codes:

``not_found``      the formula id is not registered
``unavailable``    the formula has no complete input contract, so it cannot be run
``missing_input``  a required input is absent; ``missing`` lists them (nothing is guessed)
``invalid_input``  an input has the wrong shape or type, or the formula rejected the values
``invalid_units``  a unit is unknown, or does not fit the input's quantity
"""

from __future__ import annotations

import difflib
import functools
import hashlib
import math
import re
from typing import Any

from . import numeric as num
from .formulas import index as _formula_pack  # noqa: F401 - registers every formula
from .registry import list_formulas
from .units import (
    AmbiguousUnitError,
    example_units,
    from_canonical,
    kind_label,
    normalize_unit_token,
    pressure_reference_message,
    quantity,
    to_canonical,
    unit_mismatch_message,
)
from .verification import get_formula_verification

ENGINE_NAME = "mechcalc"
ENGINE_VERSION = "0.3.2"
FORMULA_PACK_VERSION = "1.11.0"
ENGINE = {
    "name": ENGINE_NAME,
    "version": ENGINE_VERSION,
    "formulaPackVersion": FORMULA_PACK_VERSION,
}

MAX_INPUTS = 100
MAX_NODES = 32
MAX_CHAIN_JSON = 65_536

SOURCES = (
    "user_message",
    "explicit_assumption",
    "catalog_spec",
    "standard_table",
    "derived_result",
)
"""Where an input value came from. ``standard_table`` is a value read from a standard-part
table (``sourceId`` names the table row). ``formula_default`` is added by the engine itself."""

_TEXT_LIMITS = {"unit": 64, "sourceId": 256, "assumption": 1000, "note": 1000}
_INPUT_TYPES = ("quantity", "number", "text", "boolean", "object", "validationList")
_SCALAR_TYPES = ("number", "text", "boolean")
_PRESSURE_REFERENCES = {"absolute": "Pa(a)", "gauge": "Pa(g)", "differential": "Pa(d)"}
_REFERENCE_SUFFIX = {"absolute": "(a)", "gauge": "(g)", "differential": "(d)"}

CONVERTIBLE_KINDS = (
    "length", "acceleration", "speed", "angle", "angularSpeed", "mass", "density", "force",
    "torque", "pressure", "stress", "power", "energy", "area", "volume", "flow", "inertia",
    "secondMoment", "sectionModulus", "linearStiffness", "torsionalStiffness", "frequency",
    "temperature", "temperatureDifference", "time", "angularAcceleration", "massFlow",
    "molarMass", "dynamicViscosity", "kinematicViscosity", "specificHeat",
    "thermalConductivity", "heatTransferCoefficient", "linearThermalExpansion", "current",
    "voltage", "resistance", "inductance", "torqueConstant", "backEmfConstant",
    "apparentPower", "illuminance", "luminousFlux", "standardVolume", "standardFlow",
)  # fmt: skip
"""Quantities ``convert`` handles. A temperature converts with its offset (20 °C -> 293.15 K);
a temperature difference does not (10 K -> 10 Δ°C)."""


def error(code: str, message: str, **extra: Any) -> dict[str, Any]:
    return {"status": "error", "code": code, "message": message, **extra}


# --- the formula catalog -----------------------------------------------------------------


@functools.cache
def _catalog() -> dict[str, dict[str, Any]]:
    return {formula["id"]: formula for formula in list_formulas()}


def formulas() -> list[dict[str, Any]]:
    """Every registered formula, ordered by id."""
    return list(_catalog().values())


def get_formula(formula_id: Any) -> dict[str, Any] | None:
    return _catalog().get(formula_id) if isinstance(formula_id, str) else None


_ID_VERSION = re.compile(r"\.(v\d+)$")


def formula_version(formula: dict[str, Any] | None) -> str | None:
    """A formula's version: its own ``version`` field, else the ``.vN`` suffix of its id
    ('ballscrew.critical-speed.v2' -> 'v2'). The id carries the version because a formula whose
    equations change is registered under a new id."""
    if not isinstance(formula, dict):
        return None
    if isinstance(formula.get("version"), str) and formula["version"]:
        return formula["version"]
    match = _ID_VERSION.search(str(formula.get("id") or ""))
    return match.group(1) if match else None


def is_runnable(formula: dict[str, Any]) -> bool:
    """Only a formula with a complete input contract can be evaluated."""
    return (formula.get("contract") or {}).get("status") == "complete"


def describe(formula: dict[str, Any]) -> dict[str, Any]:
    """A formula as data: equation, inputs, outputs, assumptions and verification record."""
    verification = get_formula_verification(formula["id"])
    return {
        "formulaId": formula["id"],
        "title": formula.get("title") or formula["id"],
        "domain": formula.get("domain"),
        "summary": formula.get("summary"),
        "latex": formula.get("latex"),
        "inputs": formula.get("inputs") or {},
        "outputs": formula.get("outputs") or {},
        "assumptions": formula.get("assumptions") or [],
        "applicability": verification.get("applicability") or [],
        "limitations": verification.get("limitations") or [],
        "verification": {
            **{
                key: verification[key]
                for key in ("status", "level", "method")
                if key in verification
            },
            "sourceLocators": verification.get("sourceLocators") or [],
            "goldenTests": verification.get("goldenTests") or [],
        },
        "contractStatus": (formula.get("contract") or {}).get("status") or "incomplete",
        "formulaSourceIds": formula.get("sourceIds") or [],
        "engine": dict(ENGINE),
    }


# --- inputs ------------------------------------------------------------------------------


def _text_length(text: str) -> int:
    """Length in UTF-16 code units, so the limits match what JSON clients count."""
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def _blank(text: Any) -> bool:
    return not isinstance(text, str) or text.strip() == ""


def is_input_record(value: Any, *, strict: bool = False) -> bool:
    """``{"value": ..., "unit"?, "source", "sourceId"?, "assumption"?, "note"?}``. A ``note``
    is free text about the value ('bore', 'from the drawing'); it changes nothing in the
    calculation and is kept in the provenance and on the sheet.

    ``strict`` (chain inputs) also refuses extra keys and null text fields. ``formula_default``
    is never accepted from a caller: only the engine records it, for an input left out.
    """
    if not isinstance(value, dict) or "value" not in value:
        return False
    if value.get("source") not in SOURCES:
        return False
    if strict and any(
        key not in ("value", "unit", "source", "sourceId", "assumption", "note") for key in value
    ):
        return False
    for key, limit in _TEXT_LIMITS.items():
        if key not in value or (value[key] is None and not strict):
            continue
        if not isinstance(value[key], str) or _text_length(value[key]) > limit:
            return False
    return True


def _check_value(
    name: str, descriptor: dict[str, Any], value: Any, unit: Any
) -> tuple[str, str] | None:
    """``(code, message)`` when ``value`` does not fit the input descriptor."""
    kind = descriptor.get("type")
    if kind == "quantity":
        if not num.is_finite(value):
            return "invalid_input", f"{name} requires a finite numeric value."
        if not isinstance(unit, str) or unit.strip() == "" or _text_length(unit) > 64:
            kind_name = descriptor.get("kind")
            examples = example_units(kind_name, descriptor.get("pressureReference"))
            message = f"{name} requires an explicit unit ({kind_label(kind_name)})"
            if examples:
                message += f", e.g. {' or '.join(repr(u) for u in examples)}"
            return "invalid_units", message + "."
        return None
    problem = {
        "number": (lambda: not num.is_finite(value), "must be finite"),
        "text": (lambda: not isinstance(value, str) or _text_length(value) > 4096, "must be text"),
        "boolean": (lambda: not isinstance(value, bool), "must be boolean"),
        "object": (lambda: not isinstance(value, dict), "must be an object"),
        "validationList": (lambda: not isinstance(value, list), "must be a list"),
    }.get(kind)
    if problem is None:
        return "invalid_input", f"{name} uses an unsupported input type."
    failed, message = problem
    if failed():
        return "invalid_input", f"{name} {message}."
    allowed = descriptor.get("allowedValues")
    if allowed is not None and not any(_same_choice(value, choice) for choice in allowed):
        listed = ", ".join(num.to_text(choice) for choice in allowed)
        return "invalid_input", f"{name} must be one of: {listed}."
    return None


def _same_choice(value: Any, choice: Any) -> bool:
    if isinstance(value, bool) or isinstance(choice, bool):
        return value is choice
    return value == choice


def _literal_default(descriptor: dict[str, Any]) -> tuple[bool, Any, Any]:
    """``(has_default, value, unit)`` for a literal default. A quantity default may be a bare
    number in the descriptor's unit or a ``{"type": "quantity", "value", "unit"}`` record; a
    pressure default carries the descriptor's reference (``Pa(a)``)."""
    default = descriptor.get("default")
    if not (isinstance(default, dict) and default.get("kind") == "literal" and "value" in default):
        return False, None, None
    value, unit = default["value"], descriptor.get("unit")
    if isinstance(value, dict) and value.get("type") == "quantity":
        value, unit = value.get("value"), value.get("unit") or unit
    reference = descriptor.get("pressureReference")
    if descriptor.get("kind") == "pressure" and reference in _PRESSURE_REFERENCES and unit == "Pa":
        unit = _PRESSURE_REFERENCES[reference]
    return True, value, unit


def _copied_from(descriptor: dict[str, Any]) -> str | None:
    default = descriptor.get("default")
    if isinstance(default, dict) and default.get("kind") == "copy":
        source = default.get("from")
        return source if isinstance(source, str) else None
    return None


def _condition_holds(when: Any, given: dict[str, Any]) -> bool:
    """Whether a ``when`` condition (``{"equals": [field, value]}`` or ``{"in": [field,
    values]}``) holds for the values given or defaulted so far."""
    if isinstance(when, dict) and isinstance(when.get("equals"), list | tuple):
        field, expected = when["equals"]
        return field in given and _same_choice(given[field], expected)
    if isinstance(when, dict) and isinstance(when.get("in"), list | tuple):
        field, choices = when["in"]
        return field in given and any(_same_choice(given[field], c) for c in choices)
    return False


def _name_tokens(name: str) -> list[str]:
    """'gaugePressure' -> ['gauge', 'pressure']; '_' and '-' separate words too."""
    spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", name)
    return [token for token in re.split(r"[\s_\-.]+", spaced.lower()) if token]


def similar_input_names(formula: dict[str, Any], name: str, limit: int = 3) -> list[str]:
    """Input names of ``formula`` that ``name`` was probably meant to be: close spellings,
    names sharing a camelCase word ('pressure' -> 'gaugePressure'), or one name inside the
    other. Best first."""
    names = [str(candidate) for candidate in formula.get("inputs") or {}]
    wanted = name.lower()
    tokens = set(_name_tokens(name))

    def related(candidate: str) -> bool:
        lower = candidate.lower()
        if len(wanted) >= 3 and (wanted in lower or (len(lower) >= 3 and lower in wanted)):
            return True
        return any(
            mine == theirs or (min(len(mine), len(theirs)) >= 4 and mine[:4] == theirs[:4])
            for mine in tokens
            for theirs in _name_tokens(candidate)
        )

    close = difflib.get_close_matches(name, names, n=limit, cutoff=0.6)
    close += difflib.get_close_matches(wanted, [n.lower() for n in names], n=limit, cutoff=0.6)
    lowered = {n.lower(): n for n in names}
    picked = [lowered.get(n, n) for n in close]
    picked += sorted(
        (n for n in names if related(n)),
        key=lambda n: -difflib.SequenceMatcher(None, wanted, n.lower()).ratio(),
    )
    return list(dict.fromkeys(picked))[:limit]


def required_inputs_missing(formula: dict[str, Any], given: Any) -> list[str]:
    """Inputs ``formula`` always needs that are not among ``given``: required, with no default
    and no condition."""
    return [
        name
        for name, descriptor in (formula.get("inputs") or {}).items()
        if name not in given
        and descriptor.get("required") is not False
        and not descriptor.get("when")
        and not _literal_default(descriptor)[0]
        and not _copied_from(descriptor)
    ]


def unknown_input_message(formula: dict[str, Any], unknown: list[str], given: Any) -> str:
    """'Input 'pressure' is not an input of <id>. Did you mean: gaugePressure? Still missing:
    effectiveArea. Inputs: ...' -- enough to fix the next call without another lookup."""
    listed = ", ".join(f"'{name}'" for name in unknown)
    plural = "Inputs" if len(unknown) > 1 else "Input"
    message = f"{plural} {listed} {'are' if len(unknown) > 1 else 'is'} not in the contract of "
    message += f"{formula.get('id')}."
    hints = []
    for name in unknown:
        close = similar_input_names(formula, name)
        if close:
            hints.append(f"'{name}' -> {' or '.join(close)}")
    if hints:
        message += f" Did you mean: {'; '.join(hints)}?"
    missing = required_inputs_missing(formula, [n for n in given if n not in unknown])
    if missing:
        message += f" Required inputs still missing: {', '.join(missing)}."
    message += f" Valid inputs: {', '.join(formula.get('inputs') or {})}."
    return message


def prepare_inputs(formula: dict[str, Any], submitted: dict[str, Any]) -> dict[str, Any]:
    """Turn submitted input records into formula values plus a provenance record per input.

    Returns ``{"values", "provenance"}``, ``{"missing": [...]}`` or an error dict. An absent
    input takes the formula's literal default when it has one, recorded as ``formula_default``.
    """
    descriptors = formula.get("inputs") or {}
    unknown = [str(name) for name in submitted if name not in descriptors]
    if unknown:
        return error(
            "invalid_input",
            unknown_input_message(formula, unknown, submitted),
            suggestions={name: similar_input_names(formula, name) for name in unknown},
        )

    values: dict[str, Any] = {}
    provenance: dict[str, Any] = {}
    missing: list[dict[str, Any]] = []
    for name, descriptor in descriptors.items():
        is_quantity = descriptor.get("type") == "quantity"
        entry = submitted.get(name)
        if entry is None:
            has_default, fallback, unit = _literal_default(descriptor)
            if has_default:
                problem = _check_value(name, descriptor, fallback, unit)
                if problem:
                    return error(*problem)
                values[name] = (
                    quantity(descriptor.get("kind"), fallback, unit) if is_quantity else fallback
                )
                provenance[name] = {"source": "formula_default", "value": fallback, "unit": unit}
            elif descriptor.get("required") is not False and not _copied_from(descriptor):
                missing.append({"name": name, "when": descriptor.get("when")})
            continue

        source = entry.get("source")
        if source == "explicit_assumption" and _blank(entry.get("assumption")):
            return error("invalid_input", f"{name} needs an explicit assumption description.")
        if source in ("catalog_spec", "standard_table", "derived_result") and _blank(
            entry.get("sourceId")
        ):
            return error("invalid_input", f"{name} needs sourceId for {source}.")
        problem = _check_value(name, descriptor, entry["value"], entry.get("unit"))
        if problem:
            return error(*problem)
        if is_quantity:
            try:
                values[name] = quantity(descriptor.get("kind"), entry["value"], entry["unit"])
            except Exception:  # noqa: BLE001 - any unit failure is reported as invalid units
                return error(
                    "invalid_units",
                    unit_mismatch_message(
                        name,
                        descriptor.get("kind"),
                        entry["unit"],
                        descriptor.get("pressureReference"),
                        value=entry["value"],
                    ),
                    input=name,
                    unit=entry["unit"],
                    expected=descriptor.get("kind"),
                    examples=example_units(
                        descriptor.get("kind"), descriptor.get("pressureReference")
                    ),
                )
        else:
            values[name] = entry["value"]
        provenance[name] = {
            "source": source,
            "sourceId": entry.get("sourceId"),
            "assumption": entry.get("assumption"),
            "value": entry["value"],
            "unit": entry.get("unit"),
        }
        if entry.get("note"):
            provenance[name]["note"] = entry["note"]
    # Inputs that default to another input's value, and conditional inputs whose condition
    # holds, are settled once every plain input is known.
    given = {
        name: (entry.get("value") if isinstance(entry, dict) else None)
        for name, entry in submitted.items()
    }
    given.update({name: provenance[name]["value"] for name in provenance if name not in given})
    for name, descriptor in descriptors.items():
        if name in values:
            continue
        source = _copied_from(descriptor)
        if source is not None and source in values:
            values[name] = values[source]
            provenance[name] = {
                "source": "formula_default",
                "value": provenance[source]["value"],
                "unit": provenance[source].get("unit"),
                "copiedFrom": source,
            }
        elif descriptor.get("when") and _condition_holds(descriptor["when"], given):
            missing.append({"name": name, "when": descriptor["when"]})
    if missing:
        return {"missing": missing}
    return {"values": values, "provenance": provenance}


# --- one formula -------------------------------------------------------------------------


@functools.cache
def _gauge_to_absolute_formulas() -> tuple[str, ...]:
    """Formulas that turn a gauge pressure into an absolute one with a stated ambient pressure:
    one gauge and one absolute pressure input, an absolute pressure output."""
    found = []
    for formula in _catalog().values():
        inputs = [
            d.get("pressureReference") or ""
            for d in (formula.get("inputs") or {}).values()
            if d.get("kind") == "pressure"
        ]
        outputs = [
            d.get("pressureReference")
            for d in (formula.get("outputs") or {}).values()
            if d.get("kind") == "pressure"
        ]
        if (
            is_runnable(formula)
            and sorted(inputs) == ["absolute", "gauge"]
            and len(formula.get("inputs") or {}) == 2
            and outputs == ["absolute"]
        ):
            found.append(formula["id"])
    return tuple(found)


def ambient_pressure_hint(source: Any = None, target: Any = None) -> str:
    """Where to go when a gauge pressure is wanted as absolute (or back): the formula that adds
    a stated ambient pressure, and the (g)/(a)/(d) unit suffixes."""
    formulas = _gauge_to_absolute_formulas()
    hint = ""
    if formulas:
        hint = (
            f" To get an absolute pressure from a gauge one, calculate {formulas[0]} with the "
            "ambient absolute pressure, e.g. '101.325 kPa(a) (assumed: standard atmosphere)'"
        )
        if source == "absolute" and target == "gauge":
            hint += "; for the reverse, subtract the ambient pressure from the absolute one"
        hint += "."
    return (
        hint + " Write the reference as a unit suffix: '6 bar(g)' gauge, '101.3 kPa(a)' "
        "absolute, '50 kPa(d)' differential."
    )


def _reference_problem(formula: dict[str, Any], values: dict[str, Any]) -> str | None:
    """When a formula refuses its inputs, the first pressure whose reference (gauge, absolute,
    differential) is not the one its input requires, explained; None when all match."""
    for name, descriptor in (formula.get("inputs") or {}).items():
        required = descriptor.get("pressureReference")
        value = values.get(name)
        if (
            descriptor.get("kind") == "pressure"
            and required in _PRESSURE_REFERENCES
            and isinstance(value, dict)
            and value.get("pressureReference") != required
        ):
            given = value.get("pressureReference")
            message = pressure_reference_message(name, required, given)
            if {required, given} == {"gauge", "absolute"}:
                message += ambient_pressure_hint(given, required).split(" Write the")[0]
            return message
    return None


def _all_finite(value: Any, depth: int = 0, *, infinity: bool = False) -> bool:
    """No nan anywhere, and no infinity unless ``infinity`` allows it."""
    if depth > 32:
        return False
    if num.is_number(value):
        return not math.isnan(value) and (infinity or math.isfinite(value))
    if isinstance(value, dict):
        return all(_all_finite(item, depth + 1, infinity=infinity) for item in value.values())
    if isinstance(value, list):
        return all(_all_finite(item, depth + 1, infinity=infinity) for item in value)
    return value is None or isinstance(value, (str, bool))


def _allows_infinity(formula: dict[str, Any]) -> bool:
    return any(
        (d or {}).get("numericDomain") == "finiteOrInfinity"
        for d in (formula.get("outputs") or {}).values()
    )


def _outputs_valid(formula: dict[str, Any], outputs: Any) -> bool:
    """Outputs hold no nan; only outputs declared ``finiteOrInfinity`` may be infinite (for
    example a life at zero speed), and so may the margins inside a validation list."""
    if not isinstance(outputs, dict):
        return _all_finite(outputs)
    declared = formula.get("outputs") or {}
    return all(
        _all_finite(
            value,
            infinity=(declared.get(name) or {}).get("numericDomain") == "finiteOrInfinity"
            or (declared.get(name) or {}).get("type") == "validationList",
        )
        for name, value in outputs.items()
    )


def _shown(value: Any) -> str:
    if isinstance(value, float) and math.isnan(value):
        return "NaN"
    if isinstance(value, float) and math.isinf(value):
        return "∞" if value > 0 else "-∞"
    return num.number_text(value) if num.is_number(value) else str(value)


def _first_bad_number(value: Any, depth: int = 0) -> float | None:
    if depth > 32:
        return None
    if num.is_number(value) and not math.isfinite(value):
        return float(value)
    items = value.values() if isinstance(value, dict) else value if isinstance(value, list) else ()
    for item in items:
        found = _first_bad_number(item, depth + 1)
        if found is not None:
            return found
    return None


def non_finite_message(
    formula: dict[str, Any],
    outputs: Any,
    calculation: Any,
    provenance: dict[str, Any],
) -> tuple[str, dict[str, Any]]:
    """Why a formula's result is not a finite number: which outputs (or calculation steps)
    became infinite or NaN, and the inputs at zero that most often cause it (a division by a
    zero load, speed or length). Returns the message and the structured details."""
    declared = formula.get("outputs") or {}
    bad = {
        name: _first_bad_number(value)
        for name, value in (outputs.items() if isinstance(outputs, dict) else ())
        if not _outputs_valid(formula, {name: value})
    }
    steps = [
        step
        for step in (
            (calculation or {}).get("steps") or [] if isinstance(calculation, dict) else []
        )
        if isinstance(step, dict) and _first_bad_number(step.get("value")) is not None
    ]
    parts = [f"{name} = {_shown(value)}" for name, value in bad.items()]
    if not parts and steps:
        parts = [f"{steps[0].get('label') or 'a step'} = {_shown(_first_bad_number(steps[0]))}"]
    message = "The formula produced a non-finite result"
    message += f": {', '.join(parts)}" if parts else ""
    expressions = [
        f"{step.get('label')}: {step.get('expression')}"
        for step in steps
        if step.get("expression") and step.get("label")
    ][:2]
    if expressions:
        message += f" (from {'; '.join(expressions)})"
    message += "."
    zeros = [
        f"{name} = {_shown(item.get('value'))}"
        + (f" {item['unit']}" if item.get("unit") not in (None, "", "1") else "")
        for name, item in provenance.items()
        if num.is_number(item.get("value")) and item.get("value") == 0
    ]
    if zeros:
        message += (
            f" Inputs at zero: {', '.join(zeros)}; an output that divides by one of them is "
            "unbounded. Check that the zero is meant (a load, speed or length that is really "
            "absent), or leave out an optional input instead of writing 0."
        )
    else:
        message += (
            " No input is zero; look for inputs at a limit of the formula, such as two equal "
            "values whose difference divides, or a ratio of exactly 1."
        )
    unbounded_ratios = [
        n
        for n, v in bad.items()
        if v is not None
        and v > 0
        and math.isinf(v)
        and (declared.get(n) or {}).get("kind") == "ratio"
    ]
    if unbounded_ratios:
        several = len(unbounded_ratios) > 1
        message += (
            f" If {' and '.join(unbounded_ratios)} {'are safety factors or margins' if several else 'is a safety factor or margin'} "
            f"and nothing loads {'them' if several else 'it'}, {'they are' if several else 'it is'} "
            f"unbounded (∞): {'those checks do' if several else 'that check does'} not limit the design."
        )
    details = {"outputs": list(bad) or [s.get("label") for s in steps[:1]], "zeroInputs": zeros}
    return message, details


def evaluate(formula_id: Any, inputs: Any) -> dict[str, Any]:
    """Evaluate one formula. On success the artifact holds outputs, the substituted
    calculation trace, input provenance, assumptions, limitations and sources."""
    if (
        not isinstance(inputs, dict)
        or len(inputs) > MAX_INPUTS
        or not all(isinstance(name, str) for name in inputs)
        or not all(is_input_record(value) for value in inputs.values())
    ):
        bad = (
            [name for name, value in inputs.items() if not is_input_record(value)][:5]
            if isinstance(inputs, dict) and len(inputs) <= MAX_INPUTS
            else []
        )
        return error(
            "invalid_input",
            "Calculation inputs are invalid."
            + (
                f" Not an input record: {', '.join(map(str, bad))}; give each input as "
                "{'value': ..., 'unit': ..., 'source': ...} (a choice without a unit), with "
                f"source one of {', '.join(sorted(SOURCES))}."
                if bad
                else ""
            ),
        )
    formula = get_formula(formula_id)
    if formula is None:
        return error("not_found", f"No formula {formula_id!r} is registered.")
    if not is_runnable(formula):
        return error(
            "unavailable",
            "This formula does not have a complete input contract and cannot be run.",
        )
    prepared = prepare_inputs(formula, inputs)
    if prepared.get("status") == "error":
        return prepared
    if "missing" in prepared:
        return error(
            "missing_input",
            "Required inputs are missing. No value was inferred.",
            missing=prepared["missing"],
        )
    try:
        evaluation = formula["calculate"](prepared["values"])
        if not isinstance(evaluation, dict):
            raise num.KernelError("The formula returned no result.")
    except Exception as exc:  # noqa: BLE001 - any formula failure is a rejected input
        detail = exc.message if isinstance(exc, num.KernelError) else None
        return error(
            "invalid_input",
            _reference_problem(formula, prepared["values"])
            or (
                f"The formula rejected these values: {detail}"
                if detail
                else "The formula rejected these values or their unit combination."
            ),
            **({"detail": detail} if detail else {}),
        )
    outputs = evaluation.get("outputs") or {}
    calculation = evaluation.get("calculation")
    if not _outputs_valid(formula, outputs) or not _all_finite(
        calculation, infinity=_allows_infinity(formula)
    ):
        message, details = non_finite_message(formula, outputs, calculation, prepared["provenance"])
        return error("invalid_input", message, nonFinite=details)

    verification = get_formula_verification(formula_id)
    artifact: dict[str, Any] = {
        "engine": dict(ENGINE),
        "formulaId": formula_id,
        "formulaTitle": formula.get("title") or formula_id,
    }
    if isinstance(formula.get("titleEn"), str):
        artifact["formulaTitleEn"] = formula["titleEn"]
    artifact["formulaVersion"] = formula_version(formula)
    # A formula with options (a cylinder or a sphere) may give the equations of the case it
    # evaluated, so a sheet does not show expressions that were not used.
    latex = evaluation.get("latex") if isinstance(evaluation.get("latex"), str) else None
    latex = latex or formula.get("latex")
    if isinstance(latex, str):
        artifact["formulaLatex"] = latex
    artifact["verification"] = {
        **{key: verification[key] for key in ("status", "level") if key in verification},
        "limitations": verification.get("limitations") or [],
        "applicability": verification.get("applicability") or [],
        "sourceLocators": verification.get("sourceLocators") or [],
    }
    artifact["inputs"] = prepared["provenance"]
    artifact["outputs"] = outputs
    artifact["calculation"] = calculation
    artifact["assumptions"] = formula.get("assumptions") or []
    artifact["limitations"] = verification.get("limitations") or []
    artifact["formulaSourceIds"] = formula.get("sourceIds") or []
    return {"status": "ok", "artifact": artifact}


# --- chains of formulas ------------------------------------------------------------------


def stable_json(value: Any) -> str:
    """Canonical JSON: sorted keys, no spaces, numbers as ``numeric.number_text`` prints them."""
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(stable_json(item) for item in value) + "]"
    if isinstance(value, dict):
        return (
            "{"
            + ",".join(f"{num.to_json(key)}:{stable_json(value[key])}" for key in sorted(value))
            + "}"
        )
    return num.to_json(value)


def _is_reference(binding: Any) -> bool:
    return (
        isinstance(binding, dict)
        and set(binding) == {"fromNode", "output"}
        and isinstance(binding["fromNode"], str)
        and 1 <= _text_length(binding["fromNode"]) <= 64
        and isinstance(binding["output"], str)
        and 1 <= _text_length(binding["output"]) <= 128
    )


def _is_node(node: Any) -> bool:
    if not isinstance(node, dict) or any(key not in ("id", "formulaId", "inputs") for key in node):
        return False
    node_id, formula_id, inputs = node.get("id"), node.get("formulaId"), node.get("inputs")
    return (
        isinstance(node_id, str)
        and 1 <= _text_length(node_id) <= 64
        and isinstance(formula_id, str)
        and 1 <= _text_length(formula_id) <= 200
        and isinstance(inputs, dict)
        and len(inputs) <= MAX_INPUTS
        and all(
            isinstance(key, str)
            and 1 <= _text_length(key) <= 128
            and (is_input_record(binding, strict=True) or _is_reference(binding))
            for key, binding in inputs.items()
        )
    )


def ports_compatible(source: dict[str, Any], target: dict[str, Any]) -> bool:
    """Can an output feed an input? Same type; for quantities the same kind, and for pressure
    the same reference (absolute, gauge or differential)."""
    kind = source.get("type")
    if kind != target.get("type"):
        return False
    if kind == "quantity":
        quantity_kind = source.get("kind")
        if not isinstance(quantity_kind, str) or quantity_kind != target.get("kind"):
            return False
        if quantity_kind == "pressure":
            reference = source.get("pressureReference")
            return reference in _PRESSURE_REFERENCES and reference == target.get(
                "pressureReference"
            )
        return True
    return kind in _SCALAR_TYPES


def derived_input(value: Any, descriptor: dict[str, Any], source_id: str) -> dict[str, Any] | None:
    """The input record a later node receives from an earlier node's output, or None."""
    kind = descriptor.get("type")
    if kind == "quantity":
        if (
            not isinstance(value, dict)
            or ("kind" in value and value["kind"] != descriptor.get("kind"))
            or not num.is_finite(value.get("value"))
            or not isinstance(value.get("unit"), str)
            or _text_length(value["unit"]) > 64
        ):
            return None
        unit = value["unit"]
        if descriptor.get("kind") == "pressure":
            # Engine outputs are canonical Pa. Tag the unit with the output's reference so the
            # next formula reads it as the same absolute/gauge/differential pressure.
            reference = descriptor.get("pressureReference")
            if (
                reference not in _PRESSURE_REFERENCES
                or descriptor.get("unit") != "Pa"
                or value.get("kind") != "pressure"
                or unit != "Pa"
                or value.get("pressureReference") != reference
            ):
                return None
            unit = _PRESSURE_REFERENCES[reference]
        return {
            "value": value["value"],
            "unit": unit,
            "source": "derived_result",
            "sourceId": source_id,
        }
    if kind in _SCALAR_TYPES:
        scalar = (
            value.get("value") if isinstance(value, dict) and value.get("type") == kind else value
        )
        valid = {
            "number": num.is_finite(scalar),
            "text": isinstance(scalar, str),
            "boolean": isinstance(scalar, bool),
        }[kind]
        if valid:
            return {"value": scalar, "source": "derived_result", "sourceId": source_id}
    return None


def prepare_chain(nodes: Any) -> dict[str, Any]:
    """Check a chain and put its nodes in evaluation order.

    ``nodes`` is ``[{"id", "formulaId", "inputs"}]``; an input is either an input record or
    ``{"fromNode": id, "output": name}``. Returns the order, the edges and ``graphId``, a hash
    of the nodes exactly as written (order, unit spellings and all) plus the engine and formula
    versions, so the same request always gets the same id.
    """

    def fail(code: str, message: str, node_id: Any = None) -> dict[str, Any]:
        return error(code, message, **({"nodeId": node_id} if node_id else {}))

    if not isinstance(nodes, list) or not 1 <= len(nodes) <= MAX_NODES:
        return fail(
            "invalid_input", f"A calculation chain must contain between 1 and {MAX_NODES} nodes."
        )
    if not all(_is_node(node) for node in nodes):
        return fail("invalid_input", "Calculation chain bindings are invalid.")
    try:
        size = _text_length(stable_json(nodes))
    except (num.KernelError, TypeError, ValueError, RecursionError):
        return fail("invalid_input", "Calculation chain values must be plain JSON.")
    if size > MAX_CHAIN_JSON:
        return fail("invalid_input", "Calculation chain input is too large.")

    by_id: dict[str, dict[str, Any]] = {}
    for node in nodes:
        if node["id"] in by_id:
            return fail("invalid_input", "Calculation chain node IDs must be unique.", node["id"])
        by_id[node["id"]] = node

    formulas_by_node: dict[str, dict[str, Any]] = {}
    for node in nodes:
        formula = get_formula(node["formulaId"])
        if formula is None:
            return fail("not_found", f"No formula {node['formulaId']!r} is registered.", node["id"])
        if not is_runnable(formula):
            return fail(
                "unavailable",
                "Every chain node must use a formula with a complete input contract.",
                node["id"],
            )
        formulas_by_node[node["id"]] = formula

    dependencies: dict[str, set[str]] = {node["id"]: set() for node in nodes}
    edges: list[dict[str, Any]] = []
    for node in nodes:
        target_inputs = formulas_by_node[node["id"]].get("inputs") or {}
        for input_name, binding in node["inputs"].items():
            if input_name not in target_inputs:
                return fail(
                    "invalid_input",
                    unknown_input_message(
                        formulas_by_node[node["id"]], [input_name], node["inputs"]
                    ),
                    node["id"],
                )
            if not _is_reference(binding):
                continue
            source_node = binding["fromNode"]
            if source_node not in by_id:
                return fail(
                    "invalid_input", f"Input '{input_name}' refers to an unknown node.", node["id"]
                )
            source_output = (formulas_by_node[source_node].get("outputs") or {}).get(
                binding["output"]
            )
            if not source_output:
                return fail(
                    "invalid_input",
                    f"Reference names an unknown output '{binding['output']}'.",
                    node["id"],
                )
            if not ports_compatible(source_output, target_inputs[input_name]):
                return fail(
                    "invalid_units",
                    f"Output '{binding['output']}' is incompatible with input '{input_name}'.",
                    node["id"],
                )
            dependencies[node["id"]].add(source_node)
            edges.append(
                {
                    "fromNode": source_node,
                    "output": binding["output"],
                    "toNode": node["id"],
                    "input": input_name,
                }
            )

    # Kahn's algorithm; ties keep the order the nodes were given in.
    ready = [node["id"] for node in nodes if not dependencies[node["id"]]]
    scheduled = set(ready)
    order: list[dict[str, Any]] = []
    for node_id in ready:
        order.append(by_id[node_id])
        for node in nodes:
            waiting = dependencies[node["id"]]
            if node_id in waiting:
                waiting.discard(node_id)
                if not waiting and node["id"] not in scheduled:
                    scheduled.add(node["id"])
                    ready.append(node["id"])
    if len(order) != len(nodes):
        return fail("invalid_input", "Calculation chain contains a cycle.")

    definitions = [
        {**node, "formulaVersion": formulas_by_node[node["id"]].get("version")} for node in nodes
    ]
    digest = hashlib.sha256(
        stable_json(
            {"schemaVersion": "mechcalc.chain.v1", "engine": ENGINE, "nodes": definitions}
        ).encode()
    ).hexdigest()
    return {
        "status": "ok",
        "order": order,
        "formulas": formulas_by_node,
        "edges": edges,
        "graphId": f"calcgraph_{digest[:32]}",
    }


def evaluate_chain(nodes: Any) -> dict[str, Any]:
    """Evaluate a chain node by node. A fed input carries the exact SI value of the output,
    recorded as ``derived_result`` with ``sourceId`` ``graph:<node id>``."""
    prepared = prepare_chain(nodes)
    if prepared["status"] != "ok":
        return prepared
    artifacts: dict[str, dict[str, Any]] = {}
    results: list[dict[str, Any]] = []
    for node in prepared["order"]:
        inputs: dict[str, Any] = {}
        for name, binding in node["inputs"].items():
            if not _is_reference(binding):
                inputs[name] = dict(binding)
                continue
            source = binding["fromNode"]
            descriptor = prepared["formulas"][source]["outputs"][binding["output"]]
            fed = derived_input(
                artifacts[source]["outputs"].get(binding["output"]), descriptor, f"graph:{source}"
            )
            if fed is None:
                return error(
                    "invalid_units",
                    "A chain reference did not produce a finite compatible value.",
                    nodeId=node["id"],
                )
            inputs[name] = fed
        result = evaluate(node["formulaId"], inputs)
        if result["status"] != "ok":
            return {**result, "nodeId": node["id"]}
        artifacts[node["id"]] = result["artifact"]
        results.append({"nodeId": node["id"], "artifact": result["artifact"]})
    return {
        "status": "ok",
        "results": results,
        "graphId": prepared["graphId"],
        "edges": prepared["edges"],
    }


# --- unit conversion ---------------------------------------------------------------------


def convert(kind: str, value: Any, from_unit: Any, to_unit: Any) -> dict[str, Any]:
    """Convert a value of a linear quantity between units.

    A pressure keeps its reference: gauge is never relabelled absolute. Units per revolution
    (``mm/rev``) are refused, because a lead is not a plain length.
    """
    if kind not in CONVERTIBLE_KINDS or not num.is_finite(value):
        return error("invalid_input", "The quantity or value is invalid.")
    if not isinstance(from_unit, str) or not isinstance(to_unit, str):
        return error("invalid_input", "Units must be text.")
    try:
        source = normalize_unit_token(kind, from_unit)
        target = normalize_unit_token(kind, to_unit)
    except num.KernelError as exc:
        from .units import list_units_for_kind

        supported = f"Supported {kind} units: {', '.join(list_units_for_kind(kind))}."
        if isinstance(exc, AmbiguousUnitError):
            return error("invalid_units", f"{exc.message} {supported}", reason="ambiguous_unit")
        return error("invalid_units", supported)
    if source.get("semanticDenominator") or target.get("semanticDenominator"):
        return error("invalid_units", "Units per revolution require a separate physical quantity.")
    canonical = to_canonical(kind, value, source["unit"])
    if not math.isfinite(canonical):
        return error("invalid_input", "The input is outside the supported numeric range.")
    stored_reference = source.get("pressureReference")
    reference = target.get("pressureReference")
    if kind == "pressure" and reference and stored_reference != reference:
        return error(
            "invalid_units",
            "The pressure reference differs (absolute, gauge or differential); "
            "converting between them needs the ambient pressure."
            + ambient_pressure_hint(stored_reference, reference),
            reason="pressure_reference",
        )
    result = from_canonical(kind, canonical, target["unit"])
    if not math.isfinite(result):
        return error("invalid_input", "The result is outside the supported numeric range.")
    unit = target["unit"]
    if kind == "pressure" and not reference and stored_reference:
        unit += _REFERENCE_SUFFIX.get(stored_reference, "")
    return {"status": "ok", "value": result, "unit": unit}
