"""Display-unit projection of canonical results (port of ``engine/unit-preferences.mjs``).

Only quantities with an unambiguous kind can be converted. Canonical outputs and input
provenance remain untouched for graph replay and evidence.
"""

from __future__ import annotations

import math
import re
from typing import Any

from . import _js
from .kernel.index import (
    canonical_unit_by_kind,
    from_canonical,
    get_formula,
    normalize_unit_token,
)

_UNDEFINED = object()

PREFERENCE_KEY = {
    "length": "length",
    "acceleration": "acceleration",
    "speed": "speed",
    "angle": "angle",
    "angularSpeed": "angularVelocity",
    "mass": "mass",
    "density": "density",
    "force": "force",
    "torque": "torque",
}
_REFERENCE_SUFFIX = {"absolute": "(a)", "gauge": "(g)", "differential": "(d)"}
_PRECISION = re.compile(r"[0-5]")
_TRAILING_ZEROS = re.compile(r"\.?0+e")
_MIN_SIGNIFICANT = 3
_MAX_FIXED_DECIMALS = 6
_GAUGE_OR_ABSOLUTE_SUFFIX = re.compile(r"\([ag]\)\Z")


def _utf16_len(text: str) -> int:
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def _get(value: Any, key: str) -> Any:
    """``value?.[key]`` for JSON values: non-objects have no properties."""
    return value.get(key) if isinstance(value, dict) else None


def _property_key(value: Any) -> str | None:
    """The property name JavaScript derives from ``value`` in ``object[value]``."""
    if isinstance(value, str):
        return value
    if value is None:
        return None
    return _js.to_str(value)


def _canonical_unit(kind: Any) -> Any:
    key = _property_key(kind)
    return canonical_unit_by_kind.get(key, _UNDEFINED) if key is not None else _UNDEFINED


def _precision_ok(precision: Any) -> bool:
    # RegExp.prototype.test coerces with String(); undefined/null never match.
    return precision is not None and _PRECISION.fullmatch(_js.to_str(precision)) is not None


def _number_text(value: float, precision: int) -> str:
    if value == 0:
        return "0"
    # At this magnitude an IEEE-754 number has no fractional decimal places;
    # use its shortest round-trip representation instead of discarding digits.
    if abs(value) >= 1e21:
        return _js.num_str(value)
    # The selected decimal places trim noise from ordinary values, but a small result keeps
    # three significant figures: 0.0015625 mm at three decimals would otherwise read
    # 0.002 mm, 28% off the calculated value.
    magnitude = math.floor(math.log10(abs(value)))
    decimals = max(precision, _MIN_SIGNIFICANT - 1 - magnitude)
    if decimals > _MAX_FIXED_DECIMALS:
        mantissa = max(precision, _MIN_SIGNIFICANT - 1)
        return _TRAILING_ZEROS.sub("e", _js.to_exponential(value, mantissa), count=1)
    return _js.intl_format(value, use_grouping=False, maximum_fraction_digits=decimals)


def display_outputs(outputs: Any, preferences: Any) -> dict[str, Any]:
    if not isinstance(outputs, dict) or not isinstance(preferences, dict):
        return {}
    result: dict[str, Any] = {}
    for name in _js.object_keys(outputs):
        quantity = outputs[name]
        if not isinstance(quantity, dict) or quantity.get("type") != "quantity":
            continue
        if not _js.is_finite(quantity.get("value")):
            continue
        kind = quantity.get("kind")
        unit_value = quantity.get("unit", _UNDEFINED)
        canonical = _canonical_unit(kind)
        if not (
            unit_value is canonical or (isinstance(unit_value, str) and unit_value == canonical)
        ):
            continue
        kind_key = _property_key(kind)
        key = PREFERENCE_KEY.get(kind_key, kind_key) if kind_key is not None else None
        setting = preferences.get(key) if key is not None else preferences.get("undefined")
        if (
            not isinstance(setting, dict)
            or not isinstance(setting.get("unit"), str)
            or not _precision_ok(setting.get("precision"))
        ):
            continue
        try:
            resolution = normalize_unit_token(kind, setting["unit"])
            reference = resolution.get("pressureReference")
            stored_reference = quantity.get("pressureReference")
            # A unit change cannot turn gauge pressure into absolute pressure (or infer a
            # missing reference); that requires a separate physical input.
            if kind == "pressure" and _js.truthy(reference) and stored_reference != reference:
                continue
            unit = resolution["unit"]
            value = from_canonical(kind, quantity["value"], unit)
            if not _js.is_finite(value):
                continue
            if kind == "pressure" and not _js.truthy(reference) and _js.truthy(stored_reference):
                suffix = (
                    _REFERENCE_SUFFIX.get(stored_reference, "")
                    if isinstance(stored_reference, str)
                    else ""
                )
                display_unit = f"{unit}{suffix}"
            else:
                display_unit = unit
            precision = int(_js.to_number(setting["precision"]))
            result[name] = {
                "value": value,
                "unit": display_unit,
                "text": _number_text(float(value), precision),
            }
        except Exception:  # noqa: BLE001, S112 - unsupported units stay in the original record
            continue
    return result


def pressure_reference_mismatch(outputs: Any, preferences: Any) -> bool:
    selected = _get(_get(preferences, "pressure"), "unit")
    if not isinstance(selected, str) or not isinstance(outputs, (dict, list)):
        return False
    try:
        target = normalize_unit_token("pressure", selected).get("pressureReference")
    except Exception:  # noqa: BLE001
        return True
    if target is None:
        return False
    values = outputs.values() if isinstance(outputs, dict) else outputs
    return any(
        _get(quantity, "type") == "quantity"
        and quantity.get("kind") == "pressure"
        and quantity.get("pressureReference") != target
        for quantity in values
    )


def validate_output_units(units: Any) -> bool:
    if not isinstance(units, dict) or len(units) > 64:
        return False
    for key in _js.object_keys(units):
        unit = units[key]
        kind = "angularSpeed" if key == "angularVelocity" else key
        if kind not in canonical_unit_by_kind or not isinstance(unit, str) or not unit:
            return False
        if _utf16_len(unit) > 64:
            return False
        try:
            normalize_unit_token(kind, unit)
        except Exception:  # noqa: BLE001
            return False
    return True


def project_comparison(
    kind: Any,
    before: Any,
    after: Any,
    preferences: Any,
    pressure_reference: Any = None,
) -> dict[str, Any] | None:
    if not _js.is_finite(before) or not _js.is_finite(after):
        return None
    canonical_unit = _canonical_unit(kind)
    if canonical_unit is _UNDEFINED or not _js.truthy(canonical_unit):
        return None

    def quantity(value: float) -> dict[str, Any]:
        return {
            "type": "quantity",
            "kind": kind,
            "value": value,
            "unit": canonical_unit,
            "pressureReference": pressure_reference,
        }

    projected = display_outputs({"before": quantity(before), "after": quantity(after)}, preferences)
    if not projected.get("before") or not projected.get("after"):
        return None
    difference = float(after) - float(before)
    if kind == "temperature":
        unit = "Δ°C" if projected["before"]["unit"] == "°C" else projected["before"]["unit"]
        precision = _get(preferences.get("temperature"), "precision")
        setting: dict[str, Any] = {"unit": unit}
        if precision is not None:
            setting["precision"] = precision
        delta = display_outputs(
            {
                "delta": {
                    "type": "quantity",
                    "kind": "temperatureDifference",
                    "value": difference,
                    "unit": "K",
                }
            },
            {"temperatureDifference": setting},
        ).get("delta")
        if not delta:
            return None
        return {
            **projected,
            "delta": delta,
            "percentComparable": projected["before"]["unit"] == "K",
        }
    if kind == "pressure" and _js.truthy(pressure_reference):
        unit = _GAUGE_OR_ABSOLUTE_SUFFIX.sub(
            "(d)",
            normalize_unit_token("pressure", preferences["pressure"]["unit"])["unit"],
            count=1,
        )
        precision = _get(preferences.get("pressure"), "precision")
        setting = {"unit": unit}
        if precision is not None:
            setting["precision"] = precision
        delta = display_outputs(
            {
                "delta": {
                    "type": "quantity",
                    "kind": kind,
                    "value": difference,
                    "unit": canonical_unit,
                    "pressureReference": "differential",
                }
            },
            {"pressure": setting},
        ).get("delta")
        return {**projected, "delta": delta} if delta else None
    delta = display_outputs({"delta": quantity(difference)}, preferences).get("delta")
    return {**projected, "delta": delta} if delta else None


def display_comparisons(rows: Any, preferences: Any) -> dict[str, Any]:
    if not isinstance(rows, list) or len(rows) > 500:
        return {}
    result: dict[str, Any] = {}
    for index, row in enumerate(rows):
        if _get(row, "type") != "quantity":
            continue
        if not _js.is_finite(row.get("before")) or not _js.is_finite(row.get("after")):
            continue
        try:
            formula = get_formula(row.get("formulaId"))
            output = row.get("output")
            outputs = _get(formula, "outputs")
            descriptor = (
                outputs.get(output)
                if isinstance(outputs, dict) and isinstance(output, str)
                else None
            )
            if _get(descriptor, "type") != "quantity":
                continue
            canonical = _canonical_unit(descriptor.get("kind"))
            row_unit = row.get("unit", _UNDEFINED)
            if not (row_unit is canonical or (isinstance(row_unit, str) and row_unit == canonical)):
                continue
            projected = project_comparison(
                descriptor.get("kind"),
                row["before"],
                row["after"],
                preferences,
                descriptor.get("pressureReference"),
            )
            if projected:
                result[str(index)] = projected
        except Exception:  # noqa: BLE001, S112 - leave unsupported comparisons in their unit
            continue
    return result


__all__ = [
    "display_comparisons",
    "display_outputs",
    "pressure_reference_mismatch",
    "project_comparison",
    "validate_output_units",
]
