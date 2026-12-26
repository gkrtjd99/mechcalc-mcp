"""Public value facade over ``core.values`` that adds contract validation (port of ``values.js``)."""

from __future__ import annotations

from typing import Any

from .. import _js
from .core.values import STATUS_ORDER
from .core.values import boolean_value as _legacy_boolean_value
from .core.values import candidate_set_value as _legacy_candidate_set_value
from .core.values import extract_validation_items as _legacy_extract_validation_items
from .core.values import format_value as _legacy_format_value
from .core.values import number_value as _legacy_number_value
from .core.values import object_value as _legacy_object_value
from .core.values import status_from_validations as _legacy_status_from_validations
from .core.values import text_value as _legacy_text_value
from .core.values import validation_list_value as _legacy_validation_list_value
from .core.values import validation_result as _legacy_validation_result
from .core.values import worst_status as _legacy_worst_status
from .value_contract import assert_calculation_value, require_record, sanitize_metadata

__all__ = [
    "STATUS_ORDER",
    "boolean_value",
    "candidate_set_value",
    "extract_validation_items",
    "format_value",
    "number_value",
    "object_value",
    "status_from_validations",
    "text_value",
    "validation_list_value",
    "validation_result",
    "worst_status",
]

_MISSING = object()


def _safe_value_metadata(metadata: Any, reserved_keys: list[str]) -> dict[str, Any]:
    return sanitize_metadata(metadata, reserved_keys)


def text_value(value: Any, metadata: Any = None) -> Any:
    return assert_calculation_value(
        _legacy_text_value(value, _safe_value_metadata(metadata, ["type", "value"]))
    )


def number_value(value: Any, metadata: Any = None) -> Any:
    return assert_calculation_value(
        _legacy_number_value(value, _safe_value_metadata(metadata, ["type", "value"]))
    )


def boolean_value(value: Any, metadata: Any = None) -> Any:
    return assert_calculation_value(
        _legacy_boolean_value(value, _safe_value_metadata(metadata, ["type", "value"]))
    )


def object_value(value: Any = _MISSING, metadata: Any = None) -> Any:
    safe_metadata = _safe_value_metadata(metadata, ["type", "value"])
    if value is _MISSING:
        # JavaScript builds ``{type: "object", value: undefined}``; JSON drops the key.
        result = _legacy_object_value(None, safe_metadata)
        del result["value"]
        return assert_calculation_value(result)
    return assert_calculation_value(_legacy_object_value(value, safe_metadata))


def candidate_set_value(candidates: Any, selected_id: Any = None, metadata: Any = None) -> Any:
    safe_metadata = _safe_value_metadata(metadata, ["type", "candidates", "selectedId"])
    return assert_calculation_value(
        _legacy_candidate_set_value(candidates, selected_id, safe_metadata)
    )


_VALIDATION_INPUT_KEYS = frozenset([
    "id", "title", "status", "required", "available", "margin", "message", "sourceIds", "extensions",
])  # fmt: skip


def validation_result(input: Any) -> Any:  # noqa: A002 - JS parameter name
    require_record(input, "validation result")
    for key in _js.object_keys(input):
        if key not in _VALIDATION_INPUT_KEYS:
            raise _js.JsTypeError(f"unsupported validation field: {key}")
    for key in ("id", "title", "message"):
        if key in input and not isinstance(input[key], str):
            raise _js.JsTypeError(f"validation {key} must be a string.")
    if "sourceIds" in input and not isinstance(input["sourceIds"], list):
        raise _js.JsTypeError("validation sourceIds must be an array.")
    fields = {key: item for key, item in input.items() if key != "extensions"}
    result = _legacy_validation_result(fields)
    with_extensions = (
        result if "extensions" not in input else {**result, "extensions": input["extensions"]}
    )
    return assert_calculation_value(with_extensions)


def validation_list_value(items: Any, metadata: Any = None) -> Any:
    safe_metadata = _safe_value_metadata(metadata, ["type", "items"])
    return assert_calculation_value(_legacy_validation_list_value(items, safe_metadata))


def _assert_status(status: Any, name: str = "status") -> None:
    if not isinstance(status, str) or status not in STATUS_ORDER:
        shown = "undefined" if status is _MISSING else _js.to_str(status)
        raise _js.JsRangeError(f"{name} must be a supported validation status: {shown}")


def worst_status(statuses: Any, fallback: Any = "pass") -> Any:
    if fallback is None:
        fallback = "pass"
    if not isinstance(statuses, list):
        raise _js.JsTypeError("statuses must be an array.")
    _assert_status(fallback, "fallback")
    for status in statuses:
        _assert_status(status)
    return _legacy_worst_status(statuses, fallback)


def status_from_validations(validations: Any = None) -> Any:
    if validations is None:
        validations = []
    if not isinstance(validations, list):
        raise _js.JsTypeError("validations must be an array.")
    for validation in validations:
        if not isinstance(validation, (dict, list)):
            raise _js.JsTypeError("validation entries must be objects.")
        _assert_status(
            validation.get("status", _MISSING) if isinstance(validation, dict) else _MISSING
        )
    return _legacy_status_from_validations(validations)


def _is_typed_value(value: Any) -> bool:
    return isinstance(value, dict) and isinstance(value.get("type"), str)


def format_value(value: Any) -> Any:
    if _is_typed_value(value):
        assert_calculation_value(value)
    return _legacy_format_value(value)


def extract_validation_items(value: Any) -> Any:
    if _is_typed_value(value):
        assert_calculation_value(value)
    return _legacy_extract_validation_items(value)
