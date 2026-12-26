"""Port of ``core/calculation-evidence.js``."""

from __future__ import annotations

from typing import Any

from ... import _js
from ..data.formula_verification import get_formula_verification
from .units import from_canonical, is_quantity

_MISSING = object()


def _finite_text(number: Any) -> str:
    if number is _MISSING:
        return "undefined"
    if not _js.is_finite(number):
        return _js.to_str(number)
    return _js.intl_format(number, maximum_significant_digits=10, use_grouping=False)


def _put(target: dict[str, Any], key: str, value: Any) -> None:
    # A property JavaScript leaves undefined is dropped (JSON omits it).
    if value is not _MISSING:
        target[key] = value


def _get(value: dict[str, Any], key: str) -> Any:
    return value.get(key, _MISSING)


def _or_null(value: dict[str, Any], key: str) -> Any:
    return value.get(key)


def evidence_value(value: Any = _MISSING) -> dict[str, Any]:
    if is_quantity(value):
        display_unit = value.get("displayUnit")
        unit = _get(value, "unit") if display_unit is None else display_unit
        display_value = _get(value, "value")
        # Number(undefined) is NaN, so fromCanonical throws and the canonical value is kept.
        if display_value is not _MISSING:
            try:
                display_value = from_canonical(
                    value["kind"], display_value, None if unit is _MISSING else unit
                )
            except Exception:  # noqa: BLE001 - keep canonical value
                pass
        result: dict[str, Any] = {"type": "quantity", "kind": value["kind"]}
        _put(result, "value", display_value)
        _put(result, "unit", unit)
        _put(result, "canonicalValue", _get(value, "value"))
        _put(result, "canonicalUnit", _get(value, "unit"))
        unit_text = "undefined" if unit is _MISSING else _js.to_str(unit)
        result["text"] = f"{_finite_text(display_value)} {unit_text}"
        result["source"] = _or_null(value, "source")
        result["evidence"] = _or_null(value, "evidence")
        result["confidence"] = _or_null(value, "confidence")
        result["assumptionId"] = _or_null(value, "assumptionId")
        return result
    if isinstance(value, dict) and value.get("type") == "number":
        result = {"type": "number"}
        _put(result, "value", _get(value, "value"))
        result["text"] = _finite_text(_get(value, "value"))
        result["source"] = _or_null(value, "source")
        return result
    if isinstance(value, dict) and value.get("type") == "boolean":
        result = {"type": "boolean"}
        _put(result, "value", _get(value, "value"))
        result["text"] = "true" if _js.truthy(value.get("value")) else "false"
        result["source"] = _or_null(value, "source")
        return result
    if isinstance(value, dict) and value.get("type") == "text":
        result = {"type": "text"}
        _put(result, "value", _get(value, "value"))
        _put(result, "text", _get(value, "value"))
        result["source"] = _or_null(value, "source")
        return result
    if _js.is_number(value):
        return {"type": "number", "value": value, "text": _finite_text(value)}
    if isinstance(value, bool):
        return {"type": "boolean", "value": value, "text": "true" if value else "false"}
    if isinstance(value, str):
        return {"type": "text", "value": value, "text": value}
    # JSON.stringify(undefined) and JSON.stringify(function) are undefined.
    result = {"type": "object"}
    _put(result, "value", value)
    _put(
        result,
        "text",
        _MISSING if value is _MISSING or callable(value) else _js.json_stringify(value),
    )
    return result


def _entries(value: Any) -> list[tuple[str, Any]]:
    """``Object.entries(value ?? {})``."""
    if value is None:
        return []
    if isinstance(value, dict):
        return [(key, value[key]) for key in _js.object_keys(value)]
    if isinstance(value, list):
        return [(_js.num_str(index), item) for index, item in enumerate(value)]
    if isinstance(value, str):
        units = value.encode("utf-16-le")
        return [
            (
                _js.num_str(index),
                units[index * 2 : index * 2 + 2].decode("utf-16-le", errors="surrogatepass"),
            )
            for index in range(len(units) // 2)
        ]
    return []


def _expected(definition: dict[str, Any], group: str, name: str) -> Any:
    declared = definition.get(group)
    if isinstance(declared, dict):
        return declared.get(name)
    return None


def build_calculation_evidence(options: dict[str, Any]) -> dict[str, Any] | None:
    definition = options.get("definition")
    inputs = options.get("inputs")
    outputs = options.get("outputs")
    calculation = options.get("calculation")
    if not _js.truthy(definition):
        return None
    if not isinstance(definition, dict):
        definition = {}
    formula_id = _get(definition, "id")
    verification = get_formula_verification(None if formula_id is _MISSING else formula_id)
    substitutions = [
        {"name": name, "expected": _expected(definition, "inputs", name), **evidence_value(value)}
        for name, value in _entries(inputs)
    ]
    result_values = [
        {"name": name, "expected": _expected(definition, "outputs", name), **evidence_value(value)}
        for name, value in _entries(outputs)
    ]
    calculation = calculation if isinstance(calculation, dict) else {}
    answer_level = calculation.get("answerLevel")
    result: dict[str, Any] = {"schemaVersion": "fa.calc.calculation-evidence.v1"}
    _put(result, "definitionId", _get(definition, "id"))
    _put(result, "title", _get(definition, "title"))
    result["equation"] = definition.get("latex")
    result["substitutions"] = substitutions
    result["numericExpression"] = calculation.get("numericExpression")
    steps = calculation.get("steps")
    result["steps"] = [] if steps is None else steps
    result["results"] = result_values
    notes = calculation.get("notes")
    result["notes"] = [] if notes is None else notes
    if answer_level is None:
        _put(result, "answerLevel", verification.get("level", _MISSING))
    else:
        result["answerLevel"] = answer_level
    result["verification"] = verification
    return result
