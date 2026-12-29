"""Motion profile formulas (port of ``formulas/motion.js``)."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import (
    boolean_value,
    number_value,
    text_value,
    validation_list_value,
    validation_result,
)
from .helpers import number, positive, q, qv, register_formula, text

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
        raise num.InputRangeError("The frequency must be finite.")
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
        "summary": "Calculates the command pulse frequency from the linear feed speed and the travel per command pulse.",
        "latex": r"f=\frac{v}{\Delta l}",
        "sourceIds": ["SRC-MITSUBISHI-COMMAND-PULSE-01"],
        "assumptions": [
            "Speed is a non-negative magnitude, not a direction. The direction signal is controlled separately.",
            "The input travel corresponds to one command pulse and already reflects the reduction ratio and electronic gearing.",
            "The calculated frequency is an ideal command value and does not include verification of the drive's actual frequency limits or input specifications.",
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
        "summary": "Calculates a stop-to-stop motion segment from distance, speed limit, acceleration and deceleration.",
        "latex": r"s_a=\frac{v_p^2}{2a},\quad s_d=\frac{v_p^2}{2d},\quad s=s_a+s_c+s_d",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-MOTION-02"],
        "assumptions": [
            "Start and end velocities are zero.",
            "Acceleration in the acceleration and deceleration segments is constant.",
            "Jerk limits are not applied.",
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
        "summary": "Calculates the height difference between before and after travel from the incline angle of the positive direction of travel.",
        "latex": r"\Delta h=s\sin\theta",
        "sourceIds": ["SRC-MOTOR-01"],
        "assumptions": [
            "incline is the signed inclination angle relative to the positive direction of travel.",
            "+90° is rising, -90° is falling, and 0° is horizontal.",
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
        "assumptions": [
            "Start and end velocities are zero.",
            "Acceleration and deceleration are constant.",
        ],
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
        "summary": "The input speed is defined as the one-way average speed, and the distance/time identity is enforced.",
        "latex": r"v_{\mathrm{mean}} = \frac{s}{t},\quad s_{\mathrm{implied}}=v_{\mathrm{mean}}t",
        "sourceIds": ["SRC-MOTION-02", "SRC-PNEUMATIC-02", "SRC-MOTOR-01"],
        "assumptions": [
            "averageSpeed is the one-way average speed, not the maximum or terminal speed."
        ],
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
        raise num.InputRangeError(
            f"Unsupported cycleMode: {cycle_mode}; use one-way or round-trip."
        )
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
        "summary": "For one-way or reciprocating operation, determines the number of segments, total dwell time, cycle time and travel distance per cycle, and how the return (reverse) load is generated.",  # noqa: E501
        "latex": r"t_{\mathrm{cycle}}=k(t_a+t_c+t_d)+n_wt_w,\quad \ell_{\mathrm{cycle}}=k\,\ell_s,\quad k=\begin{cases}1&\text{one-way}\\2&\text{round-trip}\end{cases}",  # noqa: E501
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-BALLSCREW-05", "SRC-MOTOR-01"],
        "assumptions": [
            "cycleMode='one-way' uses three one-way segments plus one dwell segment (existing behaviour); 'round-trip' uses three outbound segments plus three return segments plus the dwell segment.",  # noqa: E501
            "The returnStrokeMode output is used directly as the returnStroke input of ballscrew.equivalent-mean-load.v2 ('none' or 'reverse-resistance').",  # noqa: E501
            "dwellCount is the number of stops per cycle. The example horizontal high-speed conveyor selection has two stops, one at each end (2.6 s each), and the vertical conveyor selection has one stop (7.6 s), giving cycle times of 7.5 s (8 round trips/min) and 12 s (5 round trips/min) respectively.",  # noqa: E501
            "In one-way operation the number of stops is fixed at 1.",
            "The cycle travel distance equals the denominator of the life calculation (2·ℓs for a reciprocating cycle).",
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
