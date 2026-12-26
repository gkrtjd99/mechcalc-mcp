"""Shared value-contract checks (port of ``value-contract.js``)."""

from __future__ import annotations

from typing import Any

from .. import _js
from .schema_validators import SchemaValidationError, is_plain_record, validate_against_schema
from .schemas import calculation_value_schema, quantity_value_schema

VALUE_METADATA_KEYS = [
    "source",
    "evidence",
    "confidence",
    "assumptionId",
    "policyId",
    "observationId",
    "propertyId",
    "itemId",
    "subjectId",
    "condition",
    "catalogVersion",
    "publishedCatalogVersion",
    "sourceReferenceId",
    "formulaId",
    "derivationId",
    "policyVersion",
    "sourcePaths",
    "sourcePackSchema",
    "sourcePackId",
    "sourcePackVersion",
    "sourcePackHash",
    "sourcePackReference",
    "policyPath",
    "policyValue",
    "policyUnit",
    "unitSource",
    "unitSystemVersion",
    "label",
    "curveBased",
    "estimate",
    "extensions",
]


def _is_record(value: Any) -> bool:
    return is_plain_record(value)


def require_record(value: Any, name: Any) -> Any:
    if not _is_record(value):
        raise _js.JsTypeError(f"{_js.to_str(name)} must be a plain object.")
    return value


def sanitize_metadata(
    metadata: Any = None,
    reserved_keys: Any = None,
    extra_allowed_keys: Any = None,
) -> dict[str, Any]:
    metadata = {} if metadata is None else metadata
    require_record(metadata, "metadata")
    reserved = set(reserved_keys or [])
    allowed = {*VALUE_METADATA_KEYS, *(extra_allowed_keys or [])}
    output: dict[str, Any] = {}
    for key in _js.object_keys(metadata):
        if key in reserved:
            raise _js.JsTypeError(f"metadata cannot override contract field: {key}")
        if key not in allowed:
            raise _js.JsTypeError(f"unsupported unnamespaced metadata field: {key}")
        output[key] = metadata[key]
    return output


def _assert_schema(schema: dict[str, Any], value: Any) -> Any:
    result = validate_against_schema(schema, value)
    if not result["valid"]:
        raise SchemaValidationError(schema, result["issues"])
    return value


def assert_calculation_value(value: Any) -> Any:
    return _assert_schema(calculation_value_schema, value)


def assert_quantity_value(value: Any) -> Any:
    return _assert_schema(quantity_value_schema, value)


def is_valid_calculation_value(value: Any) -> bool:
    return validate_against_schema(calculation_value_schema, value)["valid"]


def is_valid_quantity_value(value: Any) -> bool:
    return validate_against_schema(quantity_value_schema, value)["valid"]
