"""Port of ``engine/calculation-engine/src/formulas/helpers.js``.

``bool``, ``text`` and ``number`` shadow the builtins inside this module on purpose: they keep
the JavaScript export names.
"""

from __future__ import annotations

import builtins
import math
from typing import Any

from ... import _js
from ..core.units import (
    assert_compatible_quantity,
    canonical_quantity,
    canonical_unit_by_kind,
    is_quantity,
)

_UNDEFINED: Any = object()


def _get(inputs: Any, name: Any) -> Any:
    if isinstance(inputs, dict):
        return inputs.get(name) if isinstance(name, str) else None
    if inputs is None:
        raise _js.JsTypeError(f"Cannot read properties of null (reading '{_js.to_str(name)}')")
    return None


def qv(inputs: Any, name: Any, kind: Any) -> float:
    value = _get(inputs, name)
    result = assert_compatible_quantity(value, kind, name)
    if not _js.is_finite(result):
        raise _js.JsTypeError(f"{_js.to_str(name)} 입력은 유한한 물리량이어야 합니다.")
    canonical = canonical_unit_by_kind.get(kind) if isinstance(kind, str) else None
    if value.get("unit") != canonical:
        raise _js.JsTypeError(
            f"{_js.to_str(name)} 입력 단위는 canonical unit {_js.to_str(canonical)}이어야 합니다."
        )
    return float(result)


PRESSURE_REFERENCE_LABELS = {
    "gauge": "게이지 압력",
    "absolute": "절대압",
    "differential": "차압",
}


def _strict_equal(left: Any, right: Any) -> bool:
    if _js.is_number(left) and _js.is_number(right):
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
        actual = "기준이 지정되지 않은 압력" if actual is None else actual
        raise _js.JsTypeError(
            f"{_js.to_str(name)} 입력은 {_js.to_str(expected)}이어야 하지만 {actual}입니다."
        )
    return value


# Arithmetic only: preserve the calling formula's existing validation and defaults.
def absolute_pressure_from_gauge(gauge_pressure: Any, ambient_absolute_pressure: Any) -> float:
    return float(gauge_pressure) + float(ambient_absolute_pressure)


def _primitive(inputs: Any, name: Any, fallback: Any) -> Any:
    """``primitive``; returns ``_UNDEFINED`` where JavaScript yields ``undefined``."""
    value = _get(inputs, name)
    if value is None:
        if fallback is not _UNDEFINED:
            return fallback
        raise _js.JsTypeError(f"{_js.to_str(name)} 입력이 없습니다.")
    if is_quantity(value) or (
        isinstance(value, dict) and value.get("type") in ("number", "text", "boolean")
    ):
        return value["value"] if "value" in value else _UNDEFINED
    return value


def primitive(inputs: Any, name: Any, fallback: Any = _UNDEFINED) -> Any:
    result = _primitive(inputs, name, fallback)
    return None if result is _UNDEFINED else result


def bool(inputs: Any, name: Any, fallback: Any = False) -> builtins.bool:  # noqa: A001
    result = _primitive(inputs, name, fallback)
    return False if result is _UNDEFINED else _js.truthy(result)


def text(inputs: Any, name: Any, fallback: Any = "") -> str:
    result = _primitive(inputs, name, fallback)
    return "undefined" if result is _UNDEFINED else _js.to_str(result)


def number(inputs: Any, name: Any, fallback: Any = _UNDEFINED) -> float:
    result = _primitive(inputs, name, fallback)
    converted = math.nan if result is _UNDEFINED else _js.to_number(result)
    if not math.isfinite(converted):
        raise _js.JsTypeError(f"{_js.to_str(name)} 입력은 유한한 수여야 합니다.")
    return converted


def positive(value: Any, name: Any, allow_zero: Any = False) -> Any:
    compared = value if _js.is_number(value) else _js.to_number(value)
    allow = _js.truthy(allow_zero)
    if compared < 0 if allow else compared <= 0:
        raise _js.JsRangeError(
            f"{_js.to_str(name)} 값은 {'0 이상' if allow else '0보다 커야'} 합니다."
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
