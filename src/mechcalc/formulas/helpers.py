"""Input readers shared by the formula modules.

``bool``, ``text`` and ``number`` shadow the builtins inside this module on purpose: formulas
call them as ``helpers.number(inputs, "lead")``.
"""

from __future__ import annotations

import builtins
import math
import re
from typing import Any

from .. import numeric as num
from ..registry import register_formula as _register
from ..units import (
    assert_compatible_quantity,
    canonical_quantity,
    canonical_unit_by_kind,
    is_quantity,
)

_MISSING: Any = object()


def _get(inputs: Any, name: Any) -> Any:
    if isinstance(inputs, dict):
        return inputs.get(name) if isinstance(name, str) else None
    if inputs is None:
        raise num.InputTypeError(f"Cannot read properties of null (reading '{num.to_text(name)}')")
    return None


def qv(inputs: Any, name: Any, kind: Any) -> float:
    value = _get(inputs, name)
    result = assert_compatible_quantity(value, kind, name)
    if not num.is_finite(result):
        raise num.InputTypeError(f"{num.to_text(name)} must be a finite quantity.")
    canonical = canonical_unit_by_kind.get(kind) if isinstance(kind, str) else None
    if value.get("unit") != canonical:
        raise num.InputTypeError(
            f"{num.to_text(name)} must be in the canonical unit {num.to_text(canonical)}."
        )
    return float(result)


PRESSURE_REFERENCE_LABELS = {
    "gauge": "gauge pressure",
    "absolute": "absolute pressure",
    "differential": "differential pressure",
}


def _strict_equal(left: Any, right: Any) -> bool:
    if num.is_number(left) and num.is_number(right):
        return left == right
    if isinstance(left, (dict, list)) or isinstance(right, (dict, list)):
        return left is right
    return type(left) is type(right) and left == right


def _label(reference: Any) -> Any:
    return PRESSURE_REFERENCE_LABELS.get(reference) if isinstance(reference, str) else None


def pressure_qv(inputs: Any, name: Any, expected_reference: Any) -> float:
    value = qv(inputs, name, "pressure")
    actual_reference = _get(inputs, name).get("pressureReference")
    if not _strict_equal(actual_reference, expected_reference):
        expected = _label(expected_reference)
        expected = expected_reference if expected is None else expected
        actual = _label(actual_reference)
        actual = "a pressure with no reference" if actual is None else actual
        raise num.InputTypeError(
            f"{num.to_text(name)} must be {num.to_text(expected)}, but got {actual}."
        )
    return value


# Arithmetic only: preserve the calling formula's existing validation and defaults.
def absolute_pressure_from_gauge(gauge_pressure: Any, ambient_absolute_pressure: Any) -> float:
    return float(gauge_pressure) + float(ambient_absolute_pressure)


def _primitive(inputs: Any, name: Any, fallback: Any) -> Any:
    """Like ``primitive``, but ``_MISSING`` when a typed value has no ``value``."""
    value = _get(inputs, name)
    if value is None:
        if fallback is not _MISSING:
            return fallback
        raise num.InputTypeError(f"{num.to_text(name)} is missing.")
    if is_quantity(value) or (
        isinstance(value, dict) and value.get("type") in ("number", "text", "boolean")
    ):
        return value["value"] if "value" in value else _MISSING
    return value


def primitive(inputs: Any, name: Any, fallback: Any = _MISSING) -> Any:
    result = _primitive(inputs, name, fallback)
    return None if result is _MISSING else result


def bool(inputs: Any, name: Any, fallback: Any = False) -> builtins.bool:  # noqa: A001
    result = _primitive(inputs, name, fallback)
    return False if result is _MISSING else num.truthy(result)


def text(inputs: Any, name: Any, fallback: Any = "") -> str:
    result = _primitive(inputs, name, fallback)
    return "" if result is _MISSING else num.to_text(result)


def number(inputs: Any, name: Any, fallback: Any = _MISSING) -> float:
    result = _primitive(inputs, name, fallback)
    converted = math.nan if result is _MISSING else num.as_number(result)
    if not math.isfinite(converted):
        raise num.InputTypeError(f"{num.to_text(name)} must be a finite number.")
    return converted


def positive(value: Any, name: Any, allow_zero: Any = False) -> Any:
    compared = value if num.is_number(value) else num.as_number(value)
    allow = num.truthy(allow_zero)
    if compared < 0 if allow else compared <= 0:
        raise num.InputRangeError(
            f"{num.to_text(name)} must be {'at least 0' if allow else 'greater than 0'}."
        )
    return value


def q(
    kind: Any,
    canonical_value: Any,
    display_unit: Any = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return canonical_quantity(
        kind,
        canonical_value,
        {"displayUnit": display_unit, "source": "derived", **(metadata or {})},
    )


G0 = 9.80665


COUNT_SNAP_TOLERANCE = 1e-9


def ceil_count(ratio: Any) -> int:
    """Smallest whole count covering ``ratio``.

    A ratio within a relative ``COUNT_SNAP_TOLERANCE`` of a positive integer is taken as that
    integer, so floating-point error in decimal inputs (300/(0.3·100) = 10.000000000000002)
    does not add one more item; any other ratio is rounded up.
    """
    nearest = builtins.round(ratio)
    if nearest >= 1 and builtins.abs(ratio - nearest) <= COUNT_SNAP_TOLERANCE * nearest:
        return int(nearest)
    return int(math.ceil(ratio))


# --- calculation text ---------------------------------------------------------------------

TRACE_DIGITS = 6
# A decimal number standing on its own (not part of a word such as "v2" or "S45C").
_TRACE_NUMBER = re.compile(
    r"(?<![A-Za-z0-9_.])(\d+\.\d+(?:[eE][+-]?\d+)?|\d+[eE][+-]?\d+)(?![A-Za-z0-9_.])"
)


def _short_number(match: re.Match[str]) -> str:
    text_ = match.group(0)
    mantissa = text_.lower().split("e")[0].replace(".", "").lstrip("0")
    if len(mantissa.rstrip("0")) <= TRACE_DIGITS:
        return text_
    return num.number_text(float(f"{float(text_):.{TRACE_DIGITS}g}"))


def tidy_numbers(expression: Any) -> Any:
    """``expression`` with every number of more than six significant digits written to six,
    so float noise (0.000023399999999999996) reads 0.0000234. Text only: values are untouched."""
    if not isinstance(expression, str):
        return expression
    return _TRACE_NUMBER.sub(_short_number, expression)


def _tidy_calculation(result_: Any) -> Any:
    calculation = result_.get("calculation") if isinstance(result_, dict) else None
    if isinstance(calculation, dict):
        if "numericExpression" in calculation:
            calculation["numericExpression"] = tidy_numbers(calculation["numericExpression"])
        for part in calculation.get("steps") or []:
            if isinstance(part, dict) and "expression" in part:
                part["expression"] = tidy_numbers(part["expression"])
    return result_


def register_formula(definition: dict[str, Any]) -> dict[str, Any]:
    """Register a formula whose calculation text prints numbers to six significant digits."""
    calculate = definition.get("calculate")
    if callable(calculate):

        def tidy_calculate(*args: Any, **kwargs: Any) -> Any:
            return _tidy_calculation(calculate(*args, **kwargs))

        definition["calculate"] = tidy_calculate
    return _register(definition)
