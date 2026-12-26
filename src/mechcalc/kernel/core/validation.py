"""Port of ``engine/calculation-engine/src/core/validation.js``."""

from __future__ import annotations

import math
from typing import Any

from ... import _js
from .units import canonical_quantity, is_quantity, quantity_value
from .values import validation_result


def _ratio_margin(available: float, required: float) -> float:
    if required == 0:
        return math.inf if available >= 0 else -math.inf
    return _js.div(available, required)


def _base(params: dict[str, Any]) -> dict[str, Any]:
    # ``id``/``title`` stay undefined (omitted) when the caller leaves them out.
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
    status = "fail" if margin < 1 else "warning" if margin < warning_margin else "pass"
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
    utilization = math.inf if limit_value == 0 else _js.div(actual_value, limit_value)
    status = "fail" if utilization > 1 else "warning" if utilization > warning_margin else "pass"
    if message is None:
        message = "실제값이 한계값을 초과합니다." if status == "fail" else "한계값 이내입니다."
    return validation_result(
        {
            **_base(params),
            "status": status,
            "required": actual,
            "available": limit,
            "margin": math.inf if utilization == 0 else _js.div(1, utilization),
            "message": message,
            "sourceIds": source_ids,
        }
    )


def require_numeric_at_most(params: dict[str, Any]) -> dict[str, Any]:
    actual = params.get("actual")
    limit = params.get("limit")
    warning_margin = params.get("warningMargin")
    warning_margin = 0.9 if warning_margin is None else warning_margin
    utilization = math.inf if limit == 0 else _js.div(actual, limit)
    status = "fail" if utilization > 1 else "warning" if utilization > warning_margin else "pass"
    return validation_result(
        {
            **_base(params),
            "status": status,
            "required": canonical_quantity("ratio", actual, {"displayUnit": "1"}),
            "available": canonical_quantity("ratio", limit, {"displayUnit": "1"}),
            "margin": math.inf if utilization == 0 else _js.div(1, utilization),
            "message": "계산값이 한계값을 초과합니다."
            if status == "fail"
            else "한계값 이내입니다.",
            "sourceIds": _source_ids(params),
        }
    )


def require_boolean(params: dict[str, Any]) -> dict[str, Any]:
    condition = _js.truthy(params.get("condition"))
    message = params.get("passMessage") if condition else params.get("failMessage")
    result = {
        **_base(params),
        "status": "pass" if condition else "fail",
        "sourceIds": _source_ids(params),
    }
    # An absent pass/fail message is undefined, so validationResult's "" default applies.
    if message is not None:
        result["message"] = message
    return validation_result(result)
