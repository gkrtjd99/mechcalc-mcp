"""Typed values that formulas return, and how they print."""

from __future__ import annotations

from typing import Any

from . import numeric as num
from .units import format_quantity, is_quantity

STATUS_ORDER = {
    "error": 6,
    "fail": 5,
    "warning": 4,
    "unknown": 3,
    "pass": 2,
    "info": 1,
    "idle": 0,
}


def _meta(metadata: dict[str, Any] | None) -> dict[str, Any]:
    return {} if metadata is None else metadata


def text_value(value: Any, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"type": "text", "value": num.to_text(value), **_meta(metadata)}


def number_value(value: Any, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    if not num.is_finite(value):
        raise num.InputTypeError(f"A finite number is required: {num.to_text(value)}")
    return {"type": "number", "value": float(value), **_meta(metadata)}


def boolean_value(value: Any, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"type": "boolean", "value": num.truthy(value), **_meta(metadata)}


def object_value(value: Any, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"type": "object", "value": value, **_meta(metadata)}


def candidate_set_value(
    candidates: list[Any], selected_id: Any = None, metadata: dict[str, Any] | None = None
) -> dict[str, Any]:
    return {
        "type": "candidateSet",
        "candidates": list(candidates),
        "selectedId": selected_id,
        **_meta(metadata),
    }


def validation_result(params: dict[str, Any]) -> dict[str, Any]:
    status = params.get("status")
    if not (isinstance(status, str) and status in STATUS_ORDER):
        raise num.InputRangeError(f"Unknown check status: {num.to_text(status)}")
    result: dict[str, Any] = {"type": "validation"}
    # An absent ``id``/``title`` is left out of the record.
    if "id" in params:
        result["id"] = params["id"]
    if "title" in params:
        result["title"] = params["title"]
    result["status"] = status
    result["required"] = params.get("required")
    result["available"] = params.get("available")
    result["margin"] = params.get("margin")
    result["message"] = params.get("message", "")
    source_ids = params.get("sourceIds")
    result["sourceIds"] = [] if source_ids is None else list(source_ids)
    return result


def validation_list_value(
    items: list[Any], metadata: dict[str, Any] | None = None
) -> dict[str, Any]:
    return {"type": "validationList", "items": list(items), **_meta(metadata)}


def _order(status: Any) -> int:
    order = STATUS_ORDER.get(status) if isinstance(status, str) else None
    return -1 if order is None else order


def worst_status(statuses: Any, fallback: Any = "pass") -> Any:
    selected = fallback
    for status in statuses:
        if _order(status) > _order(selected):
            selected = status
    return selected


def status_from_validations(validations: list[Any] | None = None) -> Any:
    if not validations:
        return "pass"
    return worst_status(
        [item.get("status") if isinstance(item, dict) else None for item in validations]
    )


def _strict_equal(left: Any, right: Any) -> bool:
    if num.is_number(left) and num.is_number(right):
        return left == right
    if isinstance(left, (dict, list)) or isinstance(right, (dict, list)):
        return left is right
    return type(left) is type(right) and left == right


def format_value(value: Any) -> Any:
    if value is None:
        return "—"
    if is_quantity(value):
        return format_quantity(value)
    kind = value.get("type") if isinstance(value, dict) else None
    if kind == "text":
        return value.get("value")
    if kind == "number":
        return num.format_grouped(num.as_number(value.get("value")), maximum_significant_digits=5)
    if kind == "boolean":
        return "예" if num.truthy(value.get("value")) else "아니오"
    if kind == "validation":
        return f"{num.to_text(value.get('status')).upper()}: {num.to_text(value.get('message'))}"
    if kind == "candidateSet":
        candidates = value.get("candidates") or []
        selected = next(
            (
                candidate
                for candidate in candidates
                if isinstance(candidate, dict)
                and _strict_equal(candidate.get("id"), value.get("selectedId"))
            ),
            None,
        )
        return selected.get("name") if selected else f"{len(candidates)}개 후보"
    if kind == "object":
        inner = value.get("value")
        if isinstance(inner, dict) and num.truthy(inner.get("name")):
            return inner["name"]
        if "value" not in value:
            return None
        return num.to_json(inner)
    if kind == "validationList":
        return f"{len(value.get('items') or [])}개 검증"
    return num.to_text(value)


def extract_validation_items(value: Any) -> list[Any]:
    if not num.truthy(value):
        return []
    kind = value.get("type") if isinstance(value, dict) else None
    if kind == "validation":
        return [value]
    if kind == "validationList":
        return value.get("items")
    return []
