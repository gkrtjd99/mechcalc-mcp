"""Public quantity facade over ``core.units`` that adds contract validation (port of ``units.js``)."""

from __future__ import annotations

from typing import Any

from .. import _js
from .core.units import (
    DEFAULT_DISPLAY_UNIT_PROFILE_ID,
    DEFAULT_INPUT_UNIT_PROFILE_ID,
    UNIT_SYSTEM_SCHEMA_VERSION,
    canonical_unit_by_kind,
    conversion_evidence,
    convert_value,
    default_display_unit_by_kind,
    display_unit_for_kind,
    format_number,
    from_canonical,
    get_unit_profile,
    list_unit_profiles,
    list_units_for_kind,
    normalize_unit_token,
    to_canonical,
    unit_definition,
    unit_profiles,
)
from .core.units import canonical_quantity as _legacy_canonical_quantity
from .core.units import convert_quantity as _legacy_convert_quantity
from .core.units import format_quantity as _legacy_format_quantity
from .core.units import quantity as _legacy_quantity
from .core.units import with_display_profile as _legacy_with_display_profile
from .value_contract import (
    assert_quantity_value,
    is_valid_quantity_value,
    require_record,
    sanitize_metadata,
)

__all__ = [
    "DEFAULT_DISPLAY_UNIT_PROFILE_ID",
    "DEFAULT_INPUT_UNIT_PROFILE_ID",
    "UNIT_SYSTEM_SCHEMA_VERSION",
    "assert_compatible_quantity",
    "canonical_quantity",
    "canonical_unit_by_kind",
    "conversion_evidence",
    "convert_quantity",
    "convert_value",
    "default_display_unit_by_kind",
    "display_unit_for_kind",
    "format_number",
    "format_quantity",
    "from_canonical",
    "get_unit_profile",
    "is_quantity",
    "list_unit_profiles",
    "list_units_for_kind",
    "normalize_unit_token",
    "quantity",
    "quantity_value",
    "to_canonical",
    "unit_definition",
    "unit_profiles",
    "with_display_profile",
]

_QUANTITY_OPTION_KEYS = ("displayUnit", "displayProfileId")
_CANONICAL_QUANTITY_OPTION_KEYS = (*_QUANTITY_OPTION_KEYS, "pressureReference")
_QUANTITY_RESERVED_KEYS = (
    "type",
    "kind",
    "value",
    "unit",
    "submittedUnitToken",
    "normalizedInputUnit",
    "pressureReference",
)
_PRESSURE_REFERENCES = ("gauge", "absolute", "differential", None)


def _spread(value: Any) -> dict[str, Any]:
    """``{...value}`` for the values a caller can pass."""
    if isinstance(value, dict):
        return dict(value)
    if isinstance(value, (str, list)):
        return {str(index): item for index, item in enumerate(value)}
    return {}


def _validate_quantity_options(
    kind: Any,
    options: Any,
    allowed_keys: tuple[str, ...],
    validation_options: dict[str, Any] | None = None,
) -> Any:
    canonical = bool((validation_options or {}).get("canonical", False))
    require_record(options, "quantity options")
    for key in _js.object_keys(options):
        if key not in allowed_keys:
            raise _js.JsTypeError(f"unsupported quantity option: {key}")
    if "displayUnit" in options:
        normalize_unit_token(kind, options["displayUnit"])
    if "displayProfileId" in options:
        get_unit_profile(options["displayProfileId"])
    if canonical and "pressureReference" in options:
        if not (isinstance(kind, str) and kind == "pressure"):
            raise _js.JsTypeError("pressureReference is only valid for pressure quantities.")
        reference = options["pressureReference"]
        if not any(
            reference is None
            if allowed is None
            else isinstance(reference, str) and reference == allowed
            for allowed in _PRESSURE_REFERENCES
        ):
            raise _js.JsTypeError(f"unsupported pressure reference: {_js.to_str(reference)}")
        selected_display_unit = options.get("displayUnit")
        if selected_display_unit is None:
            profile_id = options.get("displayProfileId")
            selected_display_unit = display_unit_for_kind(
                kind, DEFAULT_DISPLAY_UNIT_PROFILE_ID if profile_id is None else profile_id
            )
        display_resolution = normalize_unit_token(kind, selected_display_unit)
        if reference != display_resolution["pressureReference"]:
            raise _js.JsTypeError(
                "pressureReference must match the explicitly selected display unit."
            )
    return options


def _validate_constructor_options(
    kind: Any,
    metadata: dict[str, Any],
    explicit_options: Any,
    allowed_keys: tuple[str, ...],
    validation_options: dict[str, Any] | None = None,
) -> Any:
    metadata_options = {key: metadata[key] for key in allowed_keys if key in metadata}
    merged = {**metadata_options, **_spread(explicit_options)}
    return _validate_quantity_options(kind, merged, allowed_keys, validation_options)


def quantity(
    kind: Any,
    value: Any,
    unit: Any = None,
    metadata: Any = None,
    options: Any = None,
) -> dict[str, Any]:
    safe_metadata = sanitize_metadata(metadata, _QUANTITY_RESERVED_KEYS, _QUANTITY_OPTION_KEYS)
    safe_options = _validate_constructor_options(
        kind, safe_metadata, {} if options is None else options, _QUANTITY_OPTION_KEYS
    )
    return assert_quantity_value(
        _legacy_quantity(kind, value, unit, {**safe_metadata, **safe_options})
    )


def canonical_quantity(
    kind: Any,
    canonical_value: Any,
    metadata: Any = None,
    options: Any = None,
) -> dict[str, Any]:
    safe_metadata = sanitize_metadata(metadata, _QUANTITY_RESERVED_KEYS, _QUANTITY_OPTION_KEYS)
    safe_options = _validate_constructor_options(
        kind,
        safe_metadata,
        {} if options is None else options,
        _CANONICAL_QUANTITY_OPTION_KEYS,
        {"canonical": True},
    )
    if not _js.is_finite(canonical_value):
        shown = "undefined" if canonical_value is None else _js.to_str(canonical_value)
        raise _js.JsTypeError(f"계산 결과는 유한한 수여야 합니다: {shown}")
    return assert_quantity_value(
        _legacy_canonical_quantity(kind, canonical_value, {**safe_metadata, **safe_options})
    )


def is_quantity(value: Any) -> bool:
    return is_valid_quantity_value(value)


def quantity_value(value: Any, expected_kind: Any = None) -> Any:
    assert_quantity_value(value)
    if _js.truthy(expected_kind) and value["kind"] != expected_kind:
        raise _js.JsTypeError(
            f"{_js.to_str(expected_kind)} 값이 필요하지만 {value['kind']} 값이 전달되었습니다."
        )
    return value["value"]


def convert_quantity(value: Any, target_unit: Any) -> float:
    assert_quantity_value(value)
    return _legacy_convert_quantity(value, target_unit)


def with_display_profile(value: Any, profile_id: Any = DEFAULT_DISPLAY_UNIT_PROFILE_ID) -> Any:
    if profile_id is None:
        profile_id = DEFAULT_DISPLAY_UNIT_PROFILE_ID
    assert_quantity_value(value)
    get_unit_profile(profile_id)
    return assert_quantity_value(_legacy_with_display_profile(value, profile_id))


def format_quantity(value: Any, target_unit: Any = None) -> str:
    if target_unit is None and isinstance(value, dict):
        target_unit = value.get("displayUnit")
    assert_quantity_value(value)
    return _legacy_format_quantity(value, target_unit)


def assert_compatible_quantity(value: Any, kind: Any, name: Any = "값") -> Any:
    if name is None:
        name = "값"
    assert_quantity_value(value)
    if value["kind"] != kind:
        raise _js.JsTypeError(
            f"{_js.to_str(name)} 입력은 {_js.to_str(kind)}이어야 하지만 {value['kind']}입니다."
        )
    return value["value"]
