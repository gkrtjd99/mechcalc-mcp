"""Pass/fail check values that formulas return."""

from __future__ import annotations

import math
from typing import Any

from . import numeric as num
from .units import canonical_quantity, is_quantity, quantity_value
from .values import validation_result


def _ratio_margin(available: float, required: float) -> float:
    if required == 0:
        return math.inf if available >= 0 else -math.inf
    return num.div(available, required)


def _utilization(actual: float, limit: float) -> float:
    if limit == 0:
        return 0.0 if actual == 0 else math.inf
    return num.div(actual, limit)


def _at_least_status(available: float, required: float, warning_margin: float) -> str:
    """Pass/fail by comparing the values themselves, so zero and negative targets are judged
    correctly; the warning band applies only to a positive target."""
    if not available >= required:
        return "fail"
    if required > 0 and num.div(available, required) < warning_margin:
        return "warning"
    return "pass"


def _at_most_status(actual: float, limit: float, warning_margin: float) -> str:
    if not actual <= limit:
        return "fail"
    if limit > 0 and num.div(actual, limit) > warning_margin:
        return "warning"
    return "pass"


def _base(params: dict[str, Any]) -> dict[str, Any]:
    # ``id``/``title`` are left out when the caller leaves them out.
    return {key: params[key] for key in ("id", "title") if key in params}


def _source_ids(params: dict[str, Any]) -> Any:
    source_ids = params.get("sourceIds")
    return [] if source_ids is None else source_ids


def require_at_least(params: dict[str, Any]) -> dict[str, Any]:
    required = params.get("required")
    available = params.get("available")
    warning_margin = params.get("warningMargin")
    warning_margin = 1.1 if warning_margin is None else warning_margin
    source_ids = _source_ids(params)
    message = params.get("message")
    if not is_quantity(required) or not is_quantity(available):
        return validation_result(
            {
                **_base(params),
                "status": "unknown",
                "message": "요구값 또는 제공값이 없습니다.",
                "sourceIds": source_ids,
            }
        )
    if required["kind"] != available["kind"]:
        return validation_result(
            {
                **_base(params),
                "status": "error",
                "required": required,
                "available": available,
                "message": f"물리량 종류가 다릅니다: {required['kind']} / {available['kind']}",
                "sourceIds": source_ids,
            }
        )
    required_value = quantity_value(required)
    available_value = quantity_value(available)
    margin = _ratio_margin(available_value, required_value)
    status = _at_least_status(available_value, required_value, warning_margin)
    if message is None:
        message = "제공값이 요구값보다 작습니다." if status == "fail" else "요구값을 만족합니다."
    return validation_result(
        {
            **_base(params),
            "status": status,
            "required": required,
            "available": available,
            "margin": margin,
            "message": message,
            "sourceIds": source_ids,
        }
    )


def require_at_most(params: dict[str, Any]) -> dict[str, Any]:
    actual = params.get("actual")
    limit = params.get("limit")
    warning_margin = params.get("warningMargin")
    warning_margin = 0.9 if warning_margin is None else warning_margin
    source_ids = _source_ids(params)
    message = params.get("message")
    if not is_quantity(actual) or not is_quantity(limit):
        return validation_result(
            {
                **_base(params),
                "status": "unknown",
                "message": "실제값 또는 한계값이 없습니다.",
                "sourceIds": source_ids,
            }
        )
    if actual["kind"] != limit["kind"]:
        return validation_result(
            {
                **_base(params),
                "status": "error",
                "required": actual,
                "available": limit,
                "message": f"물리량 종류가 다릅니다: {actual['kind']} / {limit['kind']}",
                "sourceIds": source_ids,
            }
        )
    actual_value = quantity_value(actual)
    limit_value = quantity_value(limit)
    utilization = _utilization(actual_value, limit_value)
    status = _at_most_status(actual_value, limit_value, warning_margin)
    if message is None:
        message = "실제값이 한계값을 초과합니다." if status == "fail" else "한계값 이내입니다."
    return validation_result(
        {
            **_base(params),
            "status": status,
            "required": actual,
            "available": limit,
            "margin": math.inf if utilization == 0 else num.div(1, utilization),
            "message": message,
            "sourceIds": source_ids,
        }
    )


def require_numeric_at_most(params: dict[str, Any]) -> dict[str, Any]:
    actual = params.get("actual")
    limit = params.get("limit")
    warning_margin = params.get("warningMargin")
    warning_margin = 0.9 if warning_margin is None else warning_margin
    utilization = _utilization(actual, limit)
    status = _at_most_status(actual, limit, warning_margin)
    return validation_result(
        {
            **_base(params),
            "status": status,
            "required": canonical_quantity("ratio", actual, {"displayUnit": "1"}),
            "available": canonical_quantity("ratio", limit, {"displayUnit": "1"}),
            "margin": math.inf if utilization == 0 else num.div(1, utilization),
            "message": "계산값이 한계값을 초과합니다."
            if status == "fail"
            else "한계값 이내입니다.",
            "sourceIds": _source_ids(params),
        }
    )


def require_boolean(params: dict[str, Any]) -> dict[str, Any]:
    condition = num.truthy(params.get("condition"))
    message = params.get("passMessage") if condition else params.get("failMessage")
    result = {
        **_base(params),
        "status": "pass" if condition else "fail",
        "sourceIds": _source_ids(params),
    }
    # An absent pass/fail message falls back to validation_result's "" default.
    if message is not None:
        result["message"] = message
    return validation_result(result)
