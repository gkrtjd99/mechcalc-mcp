"""Supplied servo torque curves and duty cycles."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import (
    object_value,
    text_value,
    validation_list_value,
    validation_result,
)
from .helpers import q, qv, register_formula

_MISSING = object()

CONTRACT_SCHEMA_VERSION = "fa.calc.graph-port-contract.v1"


def _opt(options: dict[str, Any], key: str, fallback: Any) -> Any:
    value = options.get(key)
    return fallback if value is None else value


def descriptor(type_: str, options: dict[str, Any] | None = None) -> dict[str, Any]:
    options = options or {}
    return {
        "type": type_,
        "kind": _opt(options, "kind", None),
        "unit": _opt(options, "unit", None),
        "pressureReference": _opt(options, "pressureReference", None),
        "required": _opt(options, "required", True),
        "nullable": False,
        "when": None,
        "default": _opt(options, "default", None),
        "allowedValues": _opt(options, "allowedValues", None),
        "numericDomain": _opt(options, "numericDomain", "finite"),
        "shape": _opt(options, "shape", None),
        "items": _opt(options, "items", None),
    }


def quantity_descriptor(
    kind: str, unit: str, options: dict[str, Any] | None = None
) -> dict[str, Any]:
    return descriptor("quantity", {**(options or {}), "kind": kind, "unit": unit})


def text_descriptor(options: dict[str, Any] | None = None) -> dict[str, Any]:
    return descriptor("text", options)


def number_descriptor(options: dict[str, Any] | None = None) -> dict[str, Any]:
    return descriptor("number", options)


def boolean_descriptor(options: dict[str, Any] | None = None) -> dict[str, Any]:
    return descriptor("boolean", options)


def object_descriptor(options: dict[str, Any] | None = None) -> dict[str, Any]:
    return descriptor("object", options)


def validation_list_descriptor(items: Any = None) -> dict[str, Any]:
    return descriptor("validationList", {"items": items})


def record_shape(
    properties: dict[str, Any],
    required: list[str],
    min_properties: int | None = None,
    max_properties: int | None = None,
    additional_properties: str = "reject",
) -> dict[str, Any]:
    return {
        "kind": "record",
        "properties": properties,
        "required": required,
        "minProperties": len(required) if min_properties is None else min_properties,
        "maxProperties": len(required) if max_properties is None else max_properties,
        "additionalProperties": additional_properties,
    }


def array_shape(items: Any, min_items: int, max_items: int) -> dict[str, Any]:
    return {"kind": "array", "items": items, "minItems": min_items, "maxItems": max_items}


CONTRACT_REQUIRES_REVIEW = {
    "schemaVersion": CONTRACT_SCHEMA_VERSION,
    "status": "incomplete",
    "reasonCode": "requires-review",
    "inputGroups": [],
}
CURVE_POINT_ITEM = object_descriptor(
    {
        "shape": record_shape(
            {
                "speedRpm": number_descriptor(),
                "continuousTorqueNm": number_descriptor(),
                "peakTorqueNm": number_descriptor(),
            },
            ["speedRpm", "continuousTorqueNm", "peakTorqueNm"],
        )
    }
)
CURVE_POINTS_SHAPE = array_shape(CURVE_POINT_ITEM, 2, 256)
SPEED_VALIDATION_ITEM = object_descriptor(
    {
        "shape": record_shape(
            {
                "type": text_descriptor({"allowedValues": ["validation"]}),
                "id": text_descriptor(),
                "title": text_descriptor(),
                "status": text_descriptor({"allowedValues": ["pass", "fail"]}),
                "required": quantity_descriptor("angularSpeed", "rad/s"),
                "available": quantity_descriptor("angularSpeed", "rad/s"),
                "margin": number_descriptor({"numericDomain": "finiteOrInfinity"}),
                "message": text_descriptor(),
                "sourceIds": object_descriptor({"shape": array_shape(text_descriptor(), 0, 256)}),
            },
            [
                "type",
                "id",
                "title",
                "status",
                "required",
                "available",
                "margin",
                "message",
                "sourceIds",
            ],
        )
    }
)
INTERPOLATION_PARTIAL_SHAPE = record_shape(
    {
        "lowerPointIndex": number_descriptor(),
    },
    ["lowerPointIndex"],
    1,
    3,
    "allow",
)
DUTY_SEGMENT_ITEM = object_descriptor(
    {
        "shape": record_shape(
            {
                "id": text_descriptor({"required": False}),
                "durationS": number_descriptor(),
                "speedRpm": number_descriptor(),
                "torqueNm": number_descriptor(),
            },
            ["durationS", "speedRpm", "torqueNm"],
            3,
            4,
        )
    }
)
DUTY_SEGMENTS_SHAPE = array_shape(DUTY_SEGMENT_ITEM, 1, 256)
DUTY_RESULT_ITEM = object_descriptor(
    {
        "shape": record_shape(
            {
                "id": text_descriptor(),
                "durationS": number_descriptor(),
                "speedRpm": number_descriptor(),
                "torqueNm": number_descriptor(),
                "continuousAvailableTorqueNm": number_descriptor(),
                "peakAvailableTorqueNm": number_descriptor(),
                "continuousUtilization": number_descriptor({"numericDomain": "finiteOrInfinity"}),
                "peakUtilization": number_descriptor({"numericDomain": "finiteOrInfinity"}),
                "inCurveRange": boolean_descriptor(),
            },
            [
                "id",
                "durationS",
                "speedRpm",
                "torqueNm",
                "continuousAvailableTorqueNm",
                "peakAvailableTorqueNm",
                "continuousUtilization",
                "peakUtilization",
                "inCurveRange",
            ],
        )
    }
)
DUTY_RESULTS_SHAPE = array_shape(DUTY_RESULT_ITEM, 1, 256)

SOURCE_IDS = ["SRC-MOTOR-02", "SRC-MOTOR-07", "SRC-MOTOR-08"]
EPSILON = 1e-9


def _prop(value: Any, key: str) -> Any:
    """``value[key]``, or ``_MISSING`` when ``value`` is not an object or lacks the key."""
    if isinstance(value, dict) and key in value:
        return value[key]
    return _MISSING


def _number(value: Any) -> float:
    """A number from a JSON value: ``_MISSING`` is NaN and ``None`` is 0."""
    return math.nan if value is _MISSING else num.as_number(value)


def _is_object(value: Any) -> bool:
    """``typeof value === "object"`` for a non-null JSON value."""
    return isinstance(value, (dict, list))


def _raw_object(value: Any, name: str) -> Any:
    raw = (
        value.get("value", _MISSING)
        if isinstance(value, dict) and value.get("type") == "object"
        else value
    )
    if raw is None or raw is _MISSING or not _is_object(raw):
        raise num.InputTypeError(f"{name} must be an object.")
    return raw


def _finite_nonnegative(value: Any, name: str) -> float:
    numeric = _number(value)
    if not num.is_finite(numeric) or numeric < 0:
        raise num.InputRangeError(f"{name} must be a finite number of at least 0.")
    return numeric


def normalize_servo_torque_curve(value: Any = _MISSING) -> list[dict[str, float]]:
    raw = _raw_object(value, "torqueCurve")
    if not isinstance(raw, list) or len(raw) < 2:
        raise num.InputRangeError("torqueCurve needs at least two points.")
    points = []
    for index, point in enumerate(raw):
        if not num.truthy(point) or not _is_object(point):
            raise num.InputTypeError(f"torqueCurve[{index}] must be an object.")
        speed_rpm = _finite_nonnegative(_prop(point, "speedRpm"), f"torqueCurve[{index}].speedRpm")
        continuous_torque_nm = _finite_nonnegative(
            _prop(point, "continuousTorqueNm"),
            f"torqueCurve[{index}].continuousTorqueNm",
        )
        peak_torque_nm = _finite_nonnegative(
            _prop(point, "peakTorqueNm"), f"torqueCurve[{index}].peakTorqueNm"
        )
        if peak_torque_nm + EPSILON < continuous_torque_nm:
            raise num.InputRangeError(
                f"torqueCurve[{index}] has a peak torque below its continuous torque."
            )
        points.append(
            {
                "speedRpm": speed_rpm,
                "continuousTorqueNm": continuous_torque_nm,
                "peakTorqueNm": peak_torque_nm,
            }
        )
    if abs(points[0]["speedRpm"]) > EPSILON:
        raise num.InputRangeError(
            "The first torqueCurve point must be at 0 rpm; low-speed extrapolation is not allowed."
        )
    for index in range(1, len(points)):
        if points[index]["speedRpm"] <= points[index - 1]["speedRpm"]:
            raise num.InputRangeError(
                "torqueCurve speedRpm values must be strictly increasing, with no duplicates."
            )
    return points


def interpolate_servo_torque_curve(
    value: Any = _MISSING, speed_rpm: Any = _MISSING
) -> dict[str, Any]:
    points = normalize_servo_torque_curve(value)
    requested_speed_rpm = abs(_number(speed_rpm))
    if not num.is_finite(requested_speed_rpm):
        raise num.InputTypeError("speedRpm must be a finite number.")
    maximum_speed_rpm = points[-1]["speedRpm"]
    if requested_speed_rpm > maximum_speed_rpm + EPSILON:
        return {
            "inRange": False,
            "speedRpm": requested_speed_rpm,
            "maximumSpeedRpm": maximum_speed_rpm,
            "continuousTorqueNm": 0,
            "peakTorqueNm": 0,
            "lowerPointIndex": len(points) - 1,
            "upperPointIndex": None,
            "interpolationFraction": None,
        }
    if requested_speed_rpm >= maximum_speed_rpm:
        exact_index = len(points) - 1
    else:
        exact_index = next(
            (
                index
                for index, point in enumerate(points)
                if abs(point["speedRpm"] - requested_speed_rpm) <= EPSILON
            ),
            -1,
        )
    if exact_index >= 0:
        point = points[exact_index]
        return {
            "inRange": True,
            "speedRpm": requested_speed_rpm,
            "maximumSpeedRpm": maximum_speed_rpm,
            "continuousTorqueNm": point["continuousTorqueNm"],
            "peakTorqueNm": point["peakTorqueNm"],
            "lowerPointIndex": exact_index,
            "upperPointIndex": exact_index,
            "interpolationFraction": 0,
        }
    upper_point_index = next(
        (index for index, point in enumerate(points) if point["speedRpm"] > requested_speed_rpm), -1
    )
    lower_point_index = max(0, upper_point_index - 1)
    lower = points[lower_point_index]
    upper = points[upper_point_index]
    fraction = num.div(
        requested_speed_rpm - lower["speedRpm"], upper["speedRpm"] - lower["speedRpm"]
    )

    def interpolate(lower_value: float, upper_value: float) -> float:
        return lower_value + (upper_value - lower_value) * fraction

    return {
        "inRange": True,
        "speedRpm": requested_speed_rpm,
        "maximumSpeedRpm": maximum_speed_rpm,
        "continuousTorqueNm": interpolate(lower["continuousTorqueNm"], upper["continuousTorqueNm"]),
        "peakTorqueNm": interpolate(lower["peakTorqueNm"], upper["peakTorqueNm"]),
        "lowerPointIndex": lower_point_index,
        "upperPointIndex": upper_point_index,
        "interpolationFraction": fraction,
    }


def _utilization_validation(options: dict[str, Any]) -> dict[str, Any]:
    utilization = options["utilization"]
    source_ids = options.get("sourceIds")
    if source_ids is None:
        source_ids = SOURCE_IDS
    status = "fail" if utilization > 1 else "warning" if utilization > 0.9 else "pass"
    return validation_result(
        {
            "id": options["id"],
            "title": options["title"],
            "status": status,
            "required": q("ratio", utilization, "1"),
            "available": q("ratio", 1, "1"),
            "margin": math.inf if utilization == 0 else num.div(1, utilization),
            "message": "요구 운전점이 곡선 한계를 초과합니다."
            if utilization > 1
            else "요구 운전점이 곡선 한계 이내입니다.",
            "sourceIds": list(source_ids),
        }
    )


def _calculate_torque_envelope(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    angular_speed = abs(qv(inputs, "operatingSpeed", "angularSpeed"))
    speed_rpm = angular_speed * 60 / (2 * math.pi)
    curve = normalize_servo_torque_curve(inputs.get("torqueCurve", _MISSING))
    result = interpolate_servo_torque_curve(curve, speed_rpm)
    speed_validation = validation_result(
        {
            "id": "servo-curve-speed-domain",
            "title": "서보 토크 곡선 회전수 범위",
            "status": "pass" if result["inRange"] else "fail",
            "required": q("angularSpeed", angular_speed, "r/min"),
            "available": q("angularSpeed", result["maximumSpeedRpm"] * 2 * math.pi / 60, "r/min"),
            "margin": math.inf if speed_rpm == 0 else num.div(result["maximumSpeedRpm"], speed_rpm),
            "message": (
                "요구 회전수가 제공된 제공 곡선 범위 이내입니다."
                if result["inRange"]
                else "요구 회전수가 제공된 제공 곡선 범위를 초과합니다. 토크를 외삽하지 않습니다."
            ),
            "sourceIds": list(SOURCE_IDS),
        }
    )
    return {
        "outputs": {
            "continuousAvailableTorque": q(
                "torque", result["continuousTorqueNm"], "N·m", {"curveBased": True}
            ),
            "peakAvailableTorque": q("torque", result["peakTorqueNm"], "N·m", {"curveBased": True}),
            "continuousAvailablePower": q(
                "power", result["continuousTorqueNm"] * angular_speed, "W", {"curveBased": True}
            ),
            "peakAvailablePower": q(
                "power", result["peakTorqueNm"] * angular_speed, "W", {"curveBased": True}
            ),
            "maximumCurveSpeed": q(
                "angularSpeed", result["maximumSpeedRpm"] * 2 * math.pi / 60, "r/min"
            ),
            "interpolation": object_value(
                {
                    "lowerPointIndex": result["lowerPointIndex"],
                    "upperPointIndex": result["upperPointIndex"],
                    "interpolationFraction": result["interpolationFraction"],
                }
            ),
            "region": text_value(
                "within-published-curve" if result["inRange"] else "over-published-curve"
            ),
            "validation": validation_list_value([speed_validation]),
        },
        "validations": [speed_validation],
    }


register_formula(
    {
        "id": "servo.catalog-torque-envelope.v1",
        "title": "제공 곡선 기반 서보 가용 토크",
        "titleEn": "Servo available torque from supplied torque curves",
        "domain": "서보",
        "summary": "Linearly interpolates source-linked continuous and peak torque curve points. Values outside the curve range are not extrapolated.",
        "latex": r"T(n)=T_i+\frac{n-n_i}{n_{i+1}-n_i}(T_{i+1}-T_i),\quad n_i\le n\le n_{i+1}",
        "sourceIds": SOURCE_IDS,
        "assumptions": [
            "The curve points are supplied data for the same motor, driver, power supply and ambient temperature conditions.",
            "Only linear interpolation between curve points is allowed.",
            "Extrapolation beyond the maximum curve rotational speed is not allowed.",
        ],
        "contract": {**CONTRACT_REQUIRES_REVIEW},
        "inputs": {
            "operatingSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "torqueCurve": object_descriptor({"shape": CURVE_POINTS_SHAPE}),
        },
        "outputs": {
            "continuousAvailableTorque": quantity_descriptor("torque", "N·m"),
            "peakAvailableTorque": quantity_descriptor("torque", "N·m"),
            "continuousAvailablePower": quantity_descriptor("power", "W"),
            "peakAvailablePower": quantity_descriptor("power", "W"),
            "maximumCurveSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "interpolation": object_descriptor({"shape": INTERPOLATION_PARTIAL_SHAPE}),
            "region": text_descriptor(
                {"allowedValues": ["within-published-curve", "over-published-curve"]}
            ),
            "validation": validation_list_descriptor(SPEED_VALIDATION_ITEM),
        },
        "calculate": _calculate_torque_envelope,
    }
)


def _utilization(absolute_torque: float, available_torque: float) -> float:
    if available_torque > 0:
        return absolute_torque / available_torque
    return 0 if absolute_torque == 0 else math.inf


def _calculate_duty_cycle(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    curve = normalize_servo_torque_curve(inputs.get("torqueCurve", _MISSING))
    raw_segments = _raw_object(inputs.get("segments", _MISSING), "segments")
    if not isinstance(raw_segments, list) or len(raw_segments) == 0:
        raise num.InputRangeError("segments needs at least one segment.")
    segments = []
    for index, segment in enumerate(raw_segments):
        if not num.truthy(segment) or not _is_object(segment):
            raise num.InputTypeError(f"segments[{index}] must be an object.")
        duration_s = _finite_nonnegative(
            _prop(segment, "durationS"), f"segments[{index}].durationS"
        )
        speed_rpm = _finite_nonnegative(
            abs(_number(_prop(segment, "speedRpm"))), f"segments[{index}].speedRpm"
        )
        torque_nm = _number(_prop(segment, "torqueNm"))
        if not num.is_finite(torque_nm):
            raise num.InputTypeError(f"segments[{index}].torqueNm must be a finite number.")
        available = interpolate_servo_torque_curve(curve, speed_rpm)
        absolute_torque = abs(torque_nm)
        peak_utilization = _utilization(absolute_torque, available["peakTorqueNm"])
        continuous_utilization = _utilization(absolute_torque, available["continuousTorqueNm"])
        segment_id = _prop(segment, "id")
        segments.append(
            {
                "id": f"segment-{index + 1}"
                if segment_id is None or segment_id is _MISSING
                else num.to_text(segment_id),
                "durationS": duration_s,
                "speedRpm": speed_rpm,
                "torqueNm": torque_nm,
                "continuousAvailableTorqueNm": available["continuousTorqueNm"],
                "peakAvailableTorqueNm": available["peakTorqueNm"],
                "continuousUtilization": continuous_utilization,
                "peakUtilization": peak_utilization,
                "inCurveRange": available["inRange"],
            }
        )
    total_duration = 0
    for segment in segments:
        total_duration = total_duration + segment["durationS"]
    if not total_duration > 0:
        raise num.InputRangeError("The total durationS of segments must be greater than 0.")
    active_segments = [segment for segment in segments if segment["durationS"] > 0]
    torque_sum = 0
    for segment in active_segments:
        torque_sum = torque_sum + num.pow(segment["torqueNm"], 2) * segment["durationS"]
    rms_torque = num.sqrt(torque_sum / total_duration)
    thermal_sum = 0
    for segment in active_segments:
        if not num.is_finite(segment["continuousUtilization"]):
            thermal_sum = math.inf
            continue
        thermal_sum = (
            thermal_sum + num.pow(segment["continuousUtilization"], 2) * segment["durationS"]
        )
    thermal_squared = thermal_sum / total_duration
    thermal_load_ratio = num.sqrt(thermal_squared)
    peak_load_ratio = num.nan_max(*[segment["peakUtilization"] for segment in active_segments])
    maximum_speed_rpm = num.nan_max(*[segment["speedRpm"] for segment in active_segments])
    speed_in_range = all(segment["inCurveRange"] for segment in active_segments)
    last_speed_rpm = curve[-1]["speedRpm"]
    speed_validation = validation_result(
        {
            "id": "servo-duty-speed-domain",
            "title": "운전 주기 곡선 회전수 범위",
            "status": "pass" if speed_in_range else "fail",
            "required": q("angularSpeed", maximum_speed_rpm * 2 * math.pi / 60, "r/min"),
            "available": q("angularSpeed", last_speed_rpm * 2 * math.pi / 60, "r/min"),
            "margin": math.inf
            if maximum_speed_rpm == 0
            else num.div(last_speed_rpm, maximum_speed_rpm),
            "message": (
                "모든 운전 구간이 곡선 범위 이내입니다."
                if speed_in_range
                else "하나 이상의 운전 구간이 곡선 범위를 초과합니다."
            ),
            "sourceIds": list(SOURCE_IDS),
        }
    )
    peak_validation = _utilization_validation(
        {
            "id": "servo-duty-peak-load",
            "title": "운전 주기 피크 토크 부하율",
            "utilization": peak_load_ratio,
        }
    )
    thermal_validation = _utilization_validation(
        {
            "id": "servo-duty-thermal-load",
            "title": "운전 주기 정규화 열부하율",
            "utilization": thermal_load_ratio,
        }
    )
    validations = [speed_validation, peak_validation, thermal_validation]
    return {
        "outputs": {
            "requiredRmsTorque": q("torque", rms_torque, "N·m"),
            "peakLoadRatio": q("ratio", peak_load_ratio, "1"),
            "thermalLoadRatio": q("ratio", thermal_load_ratio, "1"),
            "maximumOperatingSpeed": q(
                "angularSpeed", maximum_speed_rpm * 2 * math.pi / 60, "r/min"
            ),
            "segmentResults": object_value(segments),
            "validation": validation_list_value(validations),
        },
        "validations": validations,
    }


register_formula(
    {
        "id": "servo.catalog-duty-cycle.v1",
        "title": "제공 곡선 기반 서보 운전 주기 검증",
        "titleEn": "Servo duty cycle check from supplied torque curves",
        "domain": "서보",
        "summary": "Interpolates the curve torque at the rotational speed of each operating segment and calculates the peak load ratio and the normalised thermal load ratio.",
        "latex": r"U_{\mathrm{peak}}=\max_i\frac{|T_i|}{T_{\mathrm{peak}}(n_i)},\quad U_{\mathrm{th}}=\sqrt{\frac{\sum_i\left(\frac{T_i}{T_{\mathrm{cont}}(n_i)}\right)^2t_i}{\sum_it_i}}",  # noqa: E501
        "sourceIds": SOURCE_IDS,
        "contract": {**CONTRACT_REQUIRES_REVIEW},
        "assumptions": [
            "The torque and rotational speed of each segment are conservative representative values for that segment.",
            "Segments with zero time are not included in the peak, maximum rotational speed or curve range checks.",
            "The normalised thermal load ratio uses the supplied continuous torque curve as the thermal limit for each segment.",
            "If the supplier provides a separate thermal model or repeated-operation limits, that model takes precedence.",
        ],
        "inputs": {
            "torqueCurve": object_descriptor({"shape": CURVE_POINTS_SHAPE}),
            "segments": object_descriptor({"shape": DUTY_SEGMENTS_SHAPE}),
        },
        "outputs": {
            "requiredRmsTorque": quantity_descriptor("torque", "N·m"),
            "peakLoadRatio": quantity_descriptor("ratio", "1"),
            "thermalLoadRatio": quantity_descriptor("ratio", "1"),
            "maximumOperatingSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "segmentResults": object_descriptor({"shape": DUTY_RESULTS_SHAPE}),
            "validation": validation_list_descriptor(),
        },
        "calculate": _calculate_duty_cycle,
    }
)
