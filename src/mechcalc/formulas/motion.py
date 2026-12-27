"""Motion profile formulas (port of ``formulas/motion.js``)."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..registry import register_formula
from ..values import (
    boolean_value,
    number_value,
    text_value,
    validation_list_value,
    validation_result,
)
from .helpers import number, positive, q, qv, text

CONTRACT_SCHEMA_VERSION = "fa.calc.graph-port-contract.v1"
PROFILE_TYPE_VALUES = ["trapezoidal", "triangular"]
VALIDATION_STATUS_VALUES = ["fail", "pass"]

_NO_OPTIONS: dict[str, Any] = {}


def _literal(value: Any) -> dict[str, Any]:
    return {"kind": "literal", "value": value}


def _option(options: dict[str, Any], key: str, fallback: Any) -> Any:
    value = options.get(key)
    return fallback if value is None else value


def _descriptor(type_: str, options: dict[str, Any] = _NO_OPTIONS) -> dict[str, Any]:
    return {
        "type": type_,
        "kind": _option(options, "kind", None),
        "unit": _option(options, "unit", None),
        "pressureReference": None,
        "required": _option(options, "required", True),
        "nullable": False,
        "when": None,
        "default": _option(options, "default", None),
        "allowedValues": _option(options, "allowedValues", None),
        "numericDomain": _option(options, "numericDomain", "finite"),
        "shape": _option(options, "shape", None),
        "items": _option(options, "items", None),
    }


def _quantity_descriptor(
    kind: str, unit: str, options: dict[str, Any] = _NO_OPTIONS
) -> dict[str, Any]:
    return _descriptor("quantity", {**options, "kind": kind, "unit": unit})


def _number_descriptor(options: dict[str, Any] = _NO_OPTIONS) -> dict[str, Any]:
    return _descriptor("number", options)


def _text_descriptor(options: dict[str, Any] = _NO_OPTIONS) -> dict[str, Any]:
    return _descriptor("text", options)


def _boolean_descriptor(options: dict[str, Any] = _NO_OPTIONS) -> dict[str, Any]:
    return _descriptor("boolean", options)


def _object_descriptor(options: dict[str, Any] = _NO_OPTIONS) -> dict[str, Any]:
    return _descriptor("object", options)


def _validation_list_descriptor(items: Any) -> dict[str, Any]:
    return _descriptor("validationList", {"items": items})


AVERAGE_SPEED_VALIDATION_ITEM = _object_descriptor(
    {
        "shape": {
            "kind": "record",
            "properties": {
                "type": _text_descriptor({"allowedValues": ["validation"]}),
                "id": _text_descriptor(),
                "title": _text_descriptor(),
                "status": _text_descriptor({"allowedValues": VALIDATION_STATUS_VALUES}),
                "required": _quantity_descriptor("length", "m"),
                "available": _quantity_descriptor("length", "m"),
                "margin": _number_descriptor({"numericDomain": "finiteOrInfinity"}),
                "message": _text_descriptor(),
                "sourceIds": _object_descriptor(
                    {
                        "shape": {"kind": "array", "minItems": 2, "maxItems": 2},
                        "items": _text_descriptor(
                            {"allowedValues": ["SRC-MOTION-02", "SRC-PNEUMATIC-02"]}
                        ),
                    }
                ),
            },
            "required": [
                "available",
                "id",
                "margin",
                "message",
                "required",
                "sourceIds",
                "status",
                "title",
                "type",
            ],
            "minProperties": 9,
            "maxProperties": 9,
            "additionalProperties": "reject",
        },
    }
)

AVERAGE_SPEED_VALIDATION_LIST = _validation_list_descriptor(AVERAGE_SPEED_VALIDATION_ITEM)

CONTRACT_COMPLETE = {
    "schemaVersion": CONTRACT_SCHEMA_VERSION,
    "status": "complete",
    "inputGroups": [],
}
CONTRACT_REQUIRES_REVIEW = {
    "schemaVersion": CONTRACT_SCHEMA_VERSION,
    "status": "incomplete",
    "reasonCode": "requires-review",
    "inputGroups": [],
}

_s = num.number_text


def _calculate_command_pulse_frequency(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    speed = positive(qv(inputs, "speed", "speed"), "speed", True)
    distance = positive(qv(inputs, "distancePerPulse", "length"), "distancePerPulse")
    frequency = num.div(speed, distance)
    if not num.is_finite(frequency):
        raise num.InputRangeError("주파수는 유한해야 합니다.")
    return {
        "outputs": {"frequency": q("frequency", frequency, "Hz")},
        "calculation": {
            "numericExpression": f"f = {_s(speed)} / {_s(distance)} = {_s(frequency)} pulse/s",
            "steps": [
                {
                    "label": "command pulse frequency",
                    "expression": "f = v / distance_per_pulse",
                    "value": frequency,
                    "unit": "Hz",
                }
            ],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "motion.command-pulse-frequency.v1",
        "title": "명령 펄스 주파수",
        "titleEn": "Command pulse frequency",
        "domain": "모션 프로파일",
        "summary": "선형 이송 속도와 명령 펄스 하나당 이동거리로 명령 펄스 주파수를 계산합니다.",
        "latex": r"f=\frac{v}{\Delta l}",
        "sourceIds": ["SRC-MITSUBISHI-COMMAND-PULSE-01"],
        "assumptions": [
            "속도는 방향이 아닌 0 이상의 크기입니다. 방향 신호는 별도로 제어합니다.",
            "입력 이동거리는 명령 펄스 하나에 대응하며 감속비와 전자 기어를 이미 반영한 양입니다.",
            "계산된 주파수는 이상 명령값이며 드라이브의 실제 주파수 한계나 입력 사양 검증을 포함하지 않습니다.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "speed": _quantity_descriptor("speed", "m/s"),
            "distancePerPulse": _quantity_descriptor("length", "m"),
        },
        "outputs": {"frequency": _quantity_descriptor("frequency", "Hz")},
        "calculate": _calculate_command_pulse_frequency,
    }
)


def _calculate_trapezoidal_profile(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    distance = positive(qv(inputs, "distance", "length"), "distance")
    maximum_speed = positive(qv(inputs, "maximumSpeed", "speed"), "maximumSpeed")
    acceleration = positive(qv(inputs, "acceleration", "acceleration"), "acceleration")
    deceleration = positive(qv(inputs, "deceleration", "acceleration"), "deceleration")

    distance_at_maximum_speed = num.div(num.pow(maximum_speed, 2), 2 * acceleration) + num.div(
        num.pow(maximum_speed, 2), 2 * deceleration
    )
    trapezoidal = distance_at_maximum_speed <= distance
    peak_speed = (
        maximum_speed
        if trapezoidal
        else num.sqrt(
            num.div(2 * distance * acceleration * deceleration, acceleration + deceleration)
        )
    )
    acceleration_time = num.div(peak_speed, acceleration)
    deceleration_time = num.div(peak_speed, deceleration)
    acceleration_distance = num.div(num.pow(peak_speed, 2), 2 * acceleration)
    deceleration_distance = num.div(num.pow(peak_speed, 2), 2 * deceleration)
    constant_distance = num.nan_max(0, distance - acceleration_distance - deceleration_distance)
    constant_time = num.div(constant_distance, peak_speed) if constant_distance > 0 else 0
    total_time = acceleration_time + constant_time + deceleration_time
    profile_type = "trapezoidal" if trapezoidal else "triangular"

    if trapezoidal:
        numeric_expression = (
            f"s_limit = {_s(maximum_speed)}²/(2×{_s(acceleration)}) + {_s(maximum_speed)}²/(2×{_s(deceleration)})"
            f" = {_s(distance_at_maximum_speed)} m ≤ {_s(distance)} m"
        )
    else:
        numeric_expression = (
            f"v_peak = √(2×{_s(distance)}×{_s(acceleration)}×{_s(deceleration)}/({_s(acceleration)}+{_s(deceleration)}))"  # noqa: E501
            f" = {_s(peak_speed)} m/s"
        )
    return {
        "outputs": {
            "profileType": text_value(profile_type, {"source": "derived"}),
            "peakSpeed": q("speed", peak_speed, "mm/s"),
            "accelerationTime": q("time", acceleration_time, "s"),
            "constantTime": q("time", constant_time, "s"),
            "decelerationTime": q("time", deceleration_time, "s"),
            "totalTime": q("time", total_time, "s"),
            "accelerationDistance": q("length", acceleration_distance, "mm"),
            "constantDistance": q("length", constant_distance, "mm"),
            "decelerationDistance": q("length", deceleration_distance, "mm"),
        },
        "calculation": {
            "numericExpression": numeric_expression,
            "steps": [
                {
                    "label": "profile",
                    "expression": "s_limit ≤ distance" if trapezoidal else "s_limit > distance",
                    "value": profile_type,
                },  # noqa: E501
                {
                    "label": "acceleration time",
                    "expression": "t_a = v_peak / a",
                    "value": acceleration_time,
                    "unit": "s",
                },  # noqa: E501
                {
                    "label": "constant time",
                    "expression": "t_c = s_c / v_peak",
                    "value": constant_time,
                    "unit": "s",
                },
                {
                    "label": "deceleration time",
                    "expression": "t_d = v_peak / d",
                    "value": deceleration_time,
                    "unit": "s",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "motion.trapezoidal-profile.v1",
        "title": "정지-정지 사다리꼴·삼각형 운동 프로파일",
        "titleEn": "Rest-to-rest trapezoidal/triangular motion profile",
        "domain": "모션 프로파일",
        "summary": "거리, 제한 속도, 가속도와 감속도로 정지-정지 운동 구간을 계산합니다.",
        "latex": r"s_a=\frac{v_p^2}{2a},\quad s_d=\frac{v_p^2}{2d},\quad s=s_a+s_c+s_d",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-MOTION-02"],
        "assumptions": [
            "시작 속도와 종료 속도는 0입니다.",
            "가속 구간과 감속 구간의 가속도는 일정합니다.",
            "저크 제한은 적용하지 않습니다.",
        ],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "distance": _quantity_descriptor("length", "m"),
            "maximumSpeed": _quantity_descriptor("speed", "m/s"),
            "acceleration": _quantity_descriptor("acceleration", "m/s²"),
            "deceleration": _quantity_descriptor("acceleration", "m/s²"),
        },
        "outputs": {
            "profileType": _text_descriptor({"allowedValues": PROFILE_TYPE_VALUES}),
            "peakSpeed": _quantity_descriptor("speed", "m/s"),
            "accelerationTime": _quantity_descriptor("time", "s"),
            "constantTime": _quantity_descriptor("time", "s"),
            "decelerationTime": _quantity_descriptor("time", "s"),
            "totalTime": _quantity_descriptor("time", "s"),
            "accelerationDistance": _quantity_descriptor("length", "m"),
            "constantDistance": _quantity_descriptor("length", "m"),
            "decelerationDistance": _quantity_descriptor("length", "m"),
        },
        "calculate": _calculate_trapezoidal_profile,
    }
)


def _calculate_signed_vertical_displacement(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    distance = qv(inputs, "distance", "length")
    incline = qv(inputs, "incline", "angle")
    displacement = distance * num.sin(incline)
    return {
        "outputs": {"verticalDisplacement": q("length", displacement, "mm")},
        "calculation": {
            "numericExpression": f"delta_h = {_s(distance)}×sin({_s(incline)}) = {_s(displacement)} m",
            "steps": [
                {
                    "label": "vertical displacement",
                    "expression": "distance × sin(incline)",
                    "value": displacement,
                    "unit": "m",
                }
            ],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "motion.signed-vertical-displacement.v1",
        "title": "직선 이동의 부호 있는 수직 변위",
        "titleEn": "Signed vertical displacement of a linear move",
        "domain": "모션 프로파일",
        "summary": "양의 이동 방향의 경사각으로 이동 전후 높이 차를 계산합니다.",
        "latex": r"\Delta h=s\sin\theta",
        "sourceIds": ["SRC-MOTOR-01"],
        "assumptions": [
            "incline은 양의 이동 방향에 대한 부호 있는 경사각입니다.",
            "+90°는 상승, -90°는 하강, 0°는 수평입니다.",
        ],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "distance": _quantity_descriptor("length", "m"),
            "incline": _quantity_descriptor("angle", "rad"),
        },
        "outputs": {
            "verticalDisplacement": _quantity_descriptor("length", "m"),
        },
        "calculate": _calculate_signed_vertical_displacement,
    }
)


def _calculate_angular_trapezoidal_profile(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    angle = positive(abs(qv(inputs, "angle", "angle")), "angle")
    maximum_speed = positive(
        abs(qv(inputs, "maximumAngularSpeed", "angularSpeed")), "maximumAngularSpeed"
    )
    acceleration = positive(
        abs(qv(inputs, "angularAcceleration", "angularAcceleration")), "angularAcceleration"
    )
    deceleration = positive(
        abs(qv(inputs, "angularDeceleration", "angularAcceleration")), "angularDeceleration"
    )
    angle_at_maximum_speed = num.div(num.pow(maximum_speed, 2), 2 * acceleration) + num.div(
        num.pow(maximum_speed, 2), 2 * deceleration
    )
    trapezoidal = angle_at_maximum_speed <= angle
    peak_speed = (
        maximum_speed
        if trapezoidal
        else num.sqrt(num.div(2 * angle * acceleration * deceleration, acceleration + deceleration))
    )
    acceleration_time = num.div(peak_speed, acceleration)
    deceleration_time = num.div(peak_speed, deceleration)
    constant_angle = num.nan_max(
        0,
        angle
        - num.div(num.pow(peak_speed, 2), 2 * acceleration)
        - num.div(num.pow(peak_speed, 2), 2 * deceleration),
    )
    constant_time = num.div(constant_angle, peak_speed) if constant_angle > 0 else 0
    total_time = acceleration_time + constant_time + deceleration_time
    profile_type = "trapezoidal" if trapezoidal else "triangular"
    if trapezoidal:
        numeric_expression = f"theta_limit = {_s(angle_at_maximum_speed)} rad <= {_s(angle)} rad"
    else:
        numeric_expression = (
            f"omega_peak = sqrt(2×{_s(angle)}×{_s(acceleration)}×{_s(deceleration)}/({_s(acceleration)}+{_s(deceleration)}))"  # noqa: E501
            f" = {_s(peak_speed)} rad/s"
        )
    return {
        "outputs": {
            "profileType": text_value(profile_type, {"source": "derived"}),
            "peakAngularSpeed": q("angularSpeed", peak_speed, "r/min"),
            "accelerationTime": q("time", acceleration_time, "s"),
            "constantTime": q("time", constant_time, "s"),
            "decelerationTime": q("time", deceleration_time, "s"),
            "totalTime": q("time", total_time, "s"),
        },
        "calculation": {
            "numericExpression": numeric_expression,
            "steps": [
                {
                    "label": "profile",
                    "expression": "theta_limit <= angle" if trapezoidal else "theta_limit > angle",
                    "value": profile_type,
                },  # noqa: E501
                {
                    "label": "acceleration time",
                    "expression": "omega_peak/alpha",
                    "value": acceleration_time,
                    "unit": "s",
                },  # noqa: E501
                {
                    "label": "constant time",
                    "expression": "theta_constant/omega_peak",
                    "value": constant_time,
                    "unit": "s",
                },  # noqa: E501
                {
                    "label": "deceleration time",
                    "expression": "omega_peak/delta",
                    "value": deceleration_time,
                    "unit": "s",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "motion.angular-trapezoidal-profile.v1",
        "title": "정지-정지 회전 사다리꼴·삼각형 프로파일",
        "titleEn": "Rest-to-rest rotary trapezoidal/triangular profile",
        "domain": "모션 프로파일",
        "latex": r"\theta_a=\frac{\omega_p^2}{2\alpha},\quad \theta_d=\frac{\omega_p^2}{2\delta}",
        "sourceIds": ["SRC-MOTION-02", "SRC-MOTOR-01", "SRC-BALLSCREW-01"],
        "assumptions": ["시작 속도와 종료 속도는 0입니다.", "가속도와 감속도는 일정합니다."],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "angle": _quantity_descriptor("angle", "rad"),
            "maximumAngularSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "angularAcceleration": _quantity_descriptor("angularAcceleration", "rad/s²"),
            "angularDeceleration": _quantity_descriptor("angularAcceleration", "rad/s²"),
        },
        "outputs": {
            "profileType": _text_descriptor({"allowedValues": PROFILE_TYPE_VALUES}),
            "peakAngularSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "accelerationTime": _quantity_descriptor("time", "s"),
            "constantTime": _quantity_descriptor("time", "s"),
            "decelerationTime": _quantity_descriptor("time", "s"),
            "totalTime": _quantity_descriptor("time", "s"),
        },
        "calculate": _calculate_angular_trapezoidal_profile,
    }
)


def _calculate_linear_average_speed_consistency(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    distance = positive(qv(inputs, "distance", "length"), "distance")
    speed = positive(qv(inputs, "averageSpeed", "speed"), "averageSpeed")
    time = positive(qv(inputs, "targetMoveTime", "time"), "targetMoveTime")
    tolerance = (
        positive(qv(inputs, "tolerance", "ratio"), "tolerance", True)
        if num.truthy(inputs.get("tolerance"))
        else 0.05
    )
    implied = speed * time
    required_average_speed = num.div(distance, time)
    relative_error = num.div(abs(implied - distance), distance)
    status = "pass" if relative_error <= tolerance else "fail"
    validation = validation_result(
        {
            "id": "motion-average-speed-consistency",
            "title": "평균 속도·시간·거리 일관성",
            "status": status,
            "required": q("length", distance, "mm"),
            "available": q("length", implied, "mm"),
            "margin": math.inf if relative_error == 0 else num.div(tolerance, relative_error),
            "message": "평균 속도와 이동시간이 거리와 일치합니다."
            if status == "pass"
            else "평균 속도, 이동시간, 거리 입력이 서로 모순됩니다.",  # noqa: E501
            "sourceIds": ["SRC-MOTION-02", "SRC-PNEUMATIC-02"],
        }
    )
    return {
        "outputs": {
            "impliedDistance": q("length", implied, "mm"),
            "requiredAverageSpeed": q("speed", required_average_speed, "mm/s"),
            "validation": validation_list_value([validation]),
        },
        "validations": [validation],
        "calculation": {
            "numericExpression": (
                f"s_implied = {_s(speed)}×{_s(time)} = {_s(implied)} m; "
                f"v_required={_s(distance)}/{_s(time)}={_s(required_average_speed)} m/s; error={_s(relative_error)}"
            ),
            "steps": [
                {
                    "label": "implied distance",
                    "expression": "average speed × target time",
                    "value": implied,
                    "unit": "m",
                },  # noqa: E501
                {
                    "label": "required average speed",
                    "expression": "distance / target time",
                    "value": required_average_speed,
                    "unit": "m/s",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "motion.linear-average-speed-consistency.v2",
        "title": "평균 속도·시간·거리 일관성 검증",
        "titleEn": "Average speed, time and distance consistency check",
        "domain": "모션 프로파일",
        "summary": "입력 속도를 편도 평균 속도로 정의하고 거리/시간 항등식을 강제합니다.",
        "latex": r"v_{\mathrm{mean}} = \frac{s}{t},\quad s_{\mathrm{implied}}=v_{\mathrm{mean}}t",
        "sourceIds": ["SRC-MOTION-02", "SRC-PNEUMATIC-02", "SRC-MOTOR-01"],
        "assumptions": ["averageSpeed는 최고속도나 종단속도가 아니라 편도 평균 속도입니다."],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "distance": _quantity_descriptor("length", "m"),
            "averageSpeed": _quantity_descriptor("speed", "m/s"),
            "targetMoveTime": _quantity_descriptor("time", "s"),
            "tolerance": _quantity_descriptor(
                "ratio", "1", {"required": False, "default": _literal(0.05)}
            ),
        },
        "outputs": {
            "impliedDistance": _quantity_descriptor("length", "m"),
            "requiredAverageSpeed": _quantity_descriptor("speed", "m/s"),
            "validation": AVERAGE_SPEED_VALIDATION_LIST,
        },
        "calculate": _calculate_linear_average_speed_consistency,
    }
)

DUTY_CYCLE_MODES = {"one-way", "round-trip"}


def _calculate_duty_cycle_plan(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    cycle_mode = text(inputs, "cycleMode", "one-way")
    if cycle_mode not in DUTY_CYCLE_MODES:
        raise num.InputRangeError(f"지원하지 않는 사이클 방식입니다: {cycle_mode}")
    round_trip = cycle_mode == "round-trip"
    ta = positive(qv(inputs, "accelerationTime", "time"), "accelerationTime", True)
    tc = positive(qv(inputs, "constantTime", "time"), "constantTime", True)
    td = positive(qv(inputs, "decelerationTime", "time"), "decelerationTime", True)
    tw = positive(qv(inputs, "dwellTime", "time"), "dwellTime", True)
    requested_dwell_count = num.nan_max(
        0, num.round_half_up(number(inputs, "dwellCount", 2 if round_trip else 1))
    )
    dwell_count = requested_dwell_count if round_trip else num.nan_min(1, requested_dwell_count)
    stroke_distance = abs(qv(inputs, "stroke", "length")) if num.truthy(inputs.get("stroke")) else 0
    directions = 2 if round_trip else 1
    motion_time = directions * (ta + tc + td)
    total_dwell_time = dwell_count * tw
    cycle_time = motion_time + total_dwell_time
    cycle_travel_distance = directions * stroke_distance
    return {
        "outputs": {
            "returnStrokeMode": text_value("reverse-resistance" if round_trip else "none"),
            "roundTrip": boolean_value(round_trip),
            "motionSegmentCount": number_value(directions * 3),
            "totalSegmentCount": number_value(directions * 3 + (1 if dwell_count > 0 else 0)),
            "totalDwellTime": q("time", total_dwell_time, "s"),
            "motionTime": q("time", motion_time, "s"),
            "cycleTime": q("time", cycle_time, "s"),
            "cycleTravelDistance": q("length", cycle_travel_distance, "mm"),
            "cyclesPerMinute": number_value(num.div(60, cycle_time) if cycle_time > 0 else 0),
        },
        "calculation": {
            "numericExpression": (
                f"t_cycle = {_s(directions)}×({_s(ta)}+{_s(tc)}+{_s(td)}) + {_s(dwell_count)}×{_s(tw)}"
                f" = {_s(cycle_time)} s; l_cycle = {_s(directions)}×{_s(stroke_distance * 1000)}"
                f" = {_s(cycle_travel_distance * 1000)} mm"
            ),
            "steps": [
                {
                    "label": "direction count",
                    "expression": "1 (one-way) or 2 (round-trip)",
                    "value": directions,
                    "unit": "1",
                },  # noqa: E501
                {
                    "label": "motion time per cycle",
                    "expression": "k (t_a + t_c + t_d)",
                    "value": motion_time,
                    "unit": "s",
                },  # noqa: E501
                {
                    "label": "total dwell time per cycle",
                    "expression": "n_w t_w",
                    "value": total_dwell_time,
                    "unit": "s",
                },  # noqa: E501
                {
                    "label": "cycle time",
                    "expression": "motion time + dwell time",
                    "value": cycle_time,
                    "unit": "s",
                },
                {
                    "label": "cycle travel distance",
                    "expression": "k l_s",
                    "value": cycle_travel_distance * 1000,
                    "unit": "mm",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "motion.duty-cycle-plan.v1",
        "title": "왕복 사이클 구성 계획",
        "titleEn": "Reciprocating cycle plan",
        "domain": "모션 프로파일",
        "summary": "편도/왕복 운전 방식에서 1 사이클의 구간 수, 정지 시간 합, 사이클 시간과 주행거리를 정하고 복로(역방향) 하중 생성 방식을 결정합니다.",  # noqa: E501
        "latex": r"t_{\mathrm{cycle}}=k(t_a+t_c+t_d)+n_wt_w,\quad \ell_{\mathrm{cycle}}=k\,\ell_s,\quad k=\begin{cases}1&\text{one-way}\\2&\text{round-trip}\end{cases}",  # noqa: E501
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-BALLSCREW-05", "SRC-MOTOR-01"],
        "assumptions": [
            "cycleMode='one-way'는 편도 3구간 + 정지 1구간(기존 동작)이고, 'round-trip'은 왕로 3구간 + 복로 3구간 + 정지 구간입니다.",  # noqa: E501
            "returnStrokeMode 출력은 ballscrew.equivalent-mean-load.v2 의 returnStroke 입력으로 그대로 사용합니다('none' 또는 'reverse-resistance').",  # noqa: E501
            "dwellCount 는 1 사이클 중 정지 횟수입니다. 예시 수평 고속 반송장치 선정예는 양단 정지 2회(각 2.6 s), 수직 반송장치 선정예는 정지 1회(7.6 s)로 사이클 시간이 각각 7.5 s(8왕복/분), 12 s(5왕복/분)가 됩니다.",  # noqa: E501
            "편도 운전에서는 정지 횟수를 1회로 고정합니다.",
            "사이클 주행거리는 수명 계산의 분모(왕복이면 2·ℓs)와 같습니다.",
        ],
        "contract": {
            **CONTRACT_REQUIRES_REVIEW,
        },
        "inputs": {
            "cycleMode": _text_descriptor(
                {
                    "required": False,
                    "default": _literal("one-way"),
                    "allowedValues": ["one-way", "round-trip"],
                }
            ),
            "accelerationTime": _quantity_descriptor("time", "s"),
            "constantTime": _quantity_descriptor("time", "s"),
            "decelerationTime": _quantity_descriptor("time", "s"),
            "dwellTime": _quantity_descriptor("time", "s"),
            "dwellCount": _number_descriptor({"required": False}),
            "stroke": _quantity_descriptor(
                "length", "m", {"required": False, "default": _literal(0)}
            ),
        },
        "outputs": {
            "returnStrokeMode": _text_descriptor({"allowedValues": ["none", "reverse-resistance"]}),
            "roundTrip": _boolean_descriptor(),
            "motionSegmentCount": _number_descriptor(),
            "totalSegmentCount": _number_descriptor(),
            "totalDwellTime": _quantity_descriptor("time", "s"),
            "motionTime": _quantity_descriptor("time", "s"),
            "cycleTime": _quantity_descriptor("time", "s"),
            "cycleTravelDistance": _quantity_descriptor("length", "m"),
            "cyclesPerMinute": _number_descriptor(),
        },
        "calculate": _calculate_duty_cycle_plan,
    }
)
