"""Ball screw formulas (port of ``formulas/ballscrew.js``)."""

from __future__ import annotations

import math
from functools import cmp_to_key
from typing import Any

from .. import numeric as num
from ..checks import require_at_least, require_at_most
from ..units import assert_compatible_quantity, is_quantity
from ..values import (
    number_value,
    object_value,
    text_value,
    validation_list_value,
    validation_result,
)
from .helpers import number, positive, q, qv, register_formula, text

CONTRACT_SCHEMA_VERSION = "fa.calc.graph-port-contract.v1"

_NO_OPTIONS: dict[str, Any] = {}
_MISSING = object()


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
        "pressureReference": _option(options, "pressureReference", None),
        "required": _option(options, "required", True),
        "nullable": False,
        "when": _option(options, "when", None),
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


def _validation_list_descriptor(
    items: Any = None, options: dict[str, Any] = _NO_OPTIONS
) -> dict[str, Any]:
    return _descriptor("validationList", {**options, "items": items})


def _record_shape(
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


def _array_shape(items: Any, min_items: int, max_items: int) -> dict[str, Any]:
    return {"kind": "array", "items": items, "minItems": min_items, "maxItems": max_items}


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
SUPPORT_TYPE_VALUES = ["fixed-free", "supported-supported", "fixed-supported", "fixed-fixed"]
SUPPORT_TYPES = set(SUPPORT_TYPE_VALUES)
SPAN_ID_VALUES = ["A", "B"]
CRITICAL_SPAN_ITEM = _object_descriptor(
    {
        "shape": _record_shape(
            {
                "id": _text_descriptor({"allowedValues": SPAN_ID_VALUES}),
                "spanMm": _number_descriptor(),
                "rpm": _number_descriptor(),
            },
            ["id", "spanMm", "rpm"],
        ),
    }
)
BUCKLING_SPAN_ITEM = _object_descriptor(
    {
        "shape": _record_shape(
            {
                "id": _text_descriptor({"allowedValues": SPAN_ID_VALUES}),
                "spanMm": _number_descriptor(),
                "loadN": _number_descriptor(),
            },
            ["id", "spanMm", "loadN"],
        ),
    }
)
SEGMENT_TABLE_ITEM = _object_descriptor(
    {
        "shape": _record_shape(
            {
                "label": _text_descriptor(),
                "forceN": _number_descriptor(),
                "distanceMm": _number_descriptor(),
            },
            ["label", "forceN", "distanceMm"],
        ),
    }
)

_s = num.number_text


def _get(value: Any, key: str) -> Any:
    """``value[key]`` when ``value`` is an object, else None."""
    return value.get(key) if isinstance(value, dict) else None


def _value_or_self(inputs: dict[str, Any], name: str) -> Any:
    """The ``value`` of a typed input, the input itself if untyped, ``_MISSING`` if absent."""
    if name not in inputs:
        return _MISSING
    raw = inputs[name]
    inner = _get(raw, "value")
    return raw if inner is None else inner


def _as_text(value: Any) -> str:
    return "" if value is _MISSING else num.to_text(value)


def _calculate_load_torque(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    force = qv(inputs, "resistingForce", "force")
    acceleration_force = (
        qv(inputs, "accelerationForce", "force")
        if num.truthy(inputs.get("accelerationForce"))
        else 0
    )
    lead = positive(qv(inputs, "lead", "length"), "lead")
    efficiency = positive(qv(inputs, "efficiency", "ratio"), "efficiency")
    preload_torque = (
        qv(inputs, "preloadTorque", "torque") if num.truthy(inputs.get("preloadTorque")) else 0
    )
    if efficiency > 1:
        raise num.InputRangeError("efficiency must be at most 1.")
    load_torque = (
        num.div((force + acceleration_force) * lead, 2 * math.pi * efficiency) + preload_torque
    )
    if acceleration_force == 0:
        numeric_expression = f"T_load = {_s(force)}×{_s(lead)}/(2π×{_s(efficiency)}) + {_s(preload_torque)} = {_s(load_torque)} N·m"
    else:
        numeric_expression = (
            f"T_load = ({_s(force)}+{_s(acceleration_force)})×{_s(lead)}/(2π×{_s(efficiency)})"
            f" + {_s(preload_torque)} = {_s(load_torque)} N·m"
        )
    steps = [
        {
            "label": "resisting-force torque",
            "expression": "F_r P_h / (2 pi eta)",
            "value": num.div(force * lead, 2 * math.pi * efficiency),
            "unit": "N·m",
        },  # noqa: E501
    ]
    if acceleration_force != 0:
        steps.append(
            {
                "label": "transmitted acceleration torque",
                "expression": "F_a P_h / (2 pi eta)",
                "value": num.div(acceleration_force * lead, 2 * math.pi * efficiency),
                "unit": "N·m",
            }
        )  # noqa: E501
    steps.append(
        {
            "label": "load torque",
            "expression": "T_load = T_resist + T_preload"
            if acceleration_force == 0
            else "T_load = T_resist + T_accel + T_preload",  # noqa: E501
            "value": load_torque,
            "unit": "N·m",
        }
    )
    return {
        "outputs": {"loadTorque": q("torque", load_torque, "N·m")},
        "calculation": {"numericExpression": numeric_expression, "steps": steps},
    }


register_formula(
    {
        "id": "ballscrew.load-torque.v2",
        "title": "볼스크류 저항 부하 토크",
        "titleEn": "Ball screw resisting load torque",
        "domain": "볼스크류",
        "summary": "Converts the axial resisting force into torque. If the transmission efficiency also applies to the acceleration load, enter accelerationForce separately to calculate (F_r+F_a)P/(2πη).",  # noqa: E501
        "latex": r"T_L=\frac{(F_r+F_a)P_h}{2\pi\eta}+T_p",
        "sourceIds": ["SRC-BALLSCREW-03", "SRC-MOTOR-01"],
        "assumptions": [
            "resistingForce includes only gravity, friction and external forces.",
            "accelerationForce defaults to 0, so the existing resisting torque calculation is unchanged.",
            "When accelerationForce is entered, the acceleration torque of that linear mass is already included. Do not add Jα for the same mass again.",  # noqa: E501
            "The linear load transmission efficiency applies to both the resisting and acceleration forces. Rotational inertia torque on the motor shaft side is added separately, outside this efficiency boundary.",  # noqa: E501
            "Efficiency is the value for the selected operating direction.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "resistingForce": _quantity_descriptor("force", "N"),
            "accelerationForce": _quantity_descriptor(
                "force", "N", {"required": False, "default": _literal(0)}
            ),
            "lead": _quantity_descriptor("length", "m"),
            "efficiency": _quantity_descriptor("ratio", "1"),
            "preloadTorque": _quantity_descriptor(
                "torque", "N·m", {"required": False, "default": _literal(0)}
            ),
        },
        "outputs": {"loadTorque": _quantity_descriptor("torque", "N·m")},
        "calculate": _calculate_load_torque,
    }
)


def _calculate_linear_mass_inertia(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    mass = positive(qv(inputs, "mass", "mass"), "mass", True)
    lead = positive(qv(inputs, "lead", "length"), "lead")
    return {"outputs": {"inertia": q("inertia", mass * num.pow(lead / (2 * math.pi), 2), "kg·m²")}}


register_formula(
    {
        "id": "ballscrew.linear-mass-inertia.v1",
        "title": "직선 질량의 볼스크류축 환산 관성",
        "titleEn": "Linear mass inertia reflected to the ball screw shaft",
        "domain": "볼스크류",
        "latex": r"J_L = m\left(\frac{P_h}{2\pi}\right)^2",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-MOTOR-02"],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "mass": _quantity_descriptor("mass", "kg"),
            "lead": _quantity_descriptor("length", "m"),
        },
        "outputs": {"inertia": _quantity_descriptor("inertia", "kg·m²")},
        "calculate": _calculate_linear_mass_inertia,
    }
)


def _calculate_equivalent_mean_load_v1(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    forces = [
        abs(qv(inputs, "accelerationForce", "force")),
        abs(qv(inputs, "constantForce", "force")),
        abs(qv(inputs, "decelerationForce", "force")),
    ]
    distances = [
        num.nan_max(0, qv(inputs, "accelerationDistance", "length")),
        num.nan_max(0, qv(inputs, "constantDistance", "length")),
        num.nan_max(0, qv(inputs, "decelerationDistance", "length")),
    ]
    total_distance = 0.0
    for value in distances:
        total_distance = total_distance + value
    if total_distance <= 0:
        raise num.InputRangeError("The total travel of the life segments must be greater than 0.")
    numerator = 0.0
    for index, force in enumerate(forces):
        numerator = numerator + num.pow(force, 3) * distances[index]
    equivalent = num.cbrt(num.div(numerator, total_distance))
    return {
        "outputs": {"equivalentMeanForce": q("force", equivalent, "N")},
        "calculation": {
            "numericExpression": (
                f"F_mean = cbrt(({_s(forces[0])}³×{_s(distances[0])} + {_s(forces[1])}³×{_s(distances[1])}"
                f" + {_s(forces[2])}³×{_s(distances[2])})/{_s(total_distance)}) = {_s(equivalent)} N"
            ),
            "steps": [
                {
                    "label": "cubic distance-weighted load",
                    "expression": "sum(abs(F_i)^3 s_i)",
                    "value": numerator,
                    "unit": "N³·m",
                },  # noqa: E501
                {
                    "label": "equivalent mean force",
                    "expression": "cuberoot(weighted load / total distance)",
                    "value": equivalent,
                    "unit": "N",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "ballscrew.equivalent-mean-load.v1",
        "title": "볼스크류 등가 평균 축하중 (deprecated)",
        "titleEn": "Ball screw equivalent mean axial load (deprecated)",
        "domain": "볼스크류",
        "summary": "[deprecated — use ballscrew.equivalent-mean-load.v2] Takes the cube mean of absolute load values, weighted by travel distance, over three segments: acceleration, constant speed and deceleration. Because the denominator is fixed to the sum of the three entered segment distances, round-trip (six-segment) cycles and loads that change sign cannot be handled according to the full-cycle convention.",  # noqa: E501
        "latex": r"F_m=\sqrt[3]{\frac{|F_a|^3s_a+|F_c|^3s_c+|F_d|^3s_d}{s_a+s_c+s_d}}",
        "sourceIds": ["SRC-BALLSCREW-01"],
        "assumptions": [
            "Because the same ball screw lead is used, travel-distance weighting is equivalent to rotational-speed weighting.",
            "Dwell segments are excluded from the rotational life weighting.",
            "DEPRECATED: this simplified equation does not represent the full round-trip sequence or the load direction; use ballscrew.equivalent-mean-load.v2 instead.",  # noqa: E501
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "accelerationForce": _quantity_descriptor("force", "N"),
            "constantForce": _quantity_descriptor("force", "N"),
            "decelerationForce": _quantity_descriptor("force", "N"),
            "accelerationDistance": _quantity_descriptor("length", "m"),
            "constantDistance": _quantity_descriptor("length", "m"),
            "decelerationDistance": _quantity_descriptor("length", "m"),
        },
        "outputs": {"equivalentMeanForce": _quantity_descriptor("force", "N")},
        "calculate": _calculate_equivalent_mean_load_v1,
    }
)

MEAN_LOAD_RETURN_MODES = {"none", "reverse-resistance"}


def _segment_scalar(entry: Any, key: str, kind: str, index: int) -> Any:
    raw = _get(entry, key)
    if raw is None:
        raise num.InputTypeError(f"segments[{index}].{key} is missing.")
    if is_quantity(raw):
        return assert_compatible_quantity(raw, kind, f"segments[{index}].{key}")
    value = num.as_number(raw)
    if not num.is_finite(value):
        raise num.InputTypeError(f"segments[{index}].{key} must be a finite number.")
    return value


def _segment_label(entry: Any, index: int) -> Any:
    if entry is None:
        raise num.InputTypeError("Cannot read properties of null (reading 'label')")
    label = _get(entry, "label")
    return f"S{index + 1}" if label is None else label


def _calculate_equivalent_mean_load_v2(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    raw_segments = inputs.get("segments")
    segments_provided = raw_segments is not None
    inner = _get(raw_segments, "value")
    provided = raw_segments if inner is None else inner
    if segments_provided:
        if not isinstance(provided, list):
            raise num.InputTypeError("segments must be an array.")
        if not provided:
            raise num.InputRangeError("segments needs at least one segment.")
        segments = []
        for index, entry in enumerate(provided):
            label = _segment_label(entry, index)
            force = _segment_scalar(entry, "force", "force", index)
            distance = positive(
                _segment_scalar(entry, "distance", "length", index),
                f"segments[{index}].distance",
                True,
            )
            segments.append({"label": label, "force": force, "distance": distance})
    else:
        segments = [
            {
                "label": "acceleration",
                "force": qv(inputs, "accelerationForce", "force"),
                "distance": positive(
                    qv(inputs, "accelerationDistance", "length"), "accelerationDistance", True
                ),
            },  # noqa: E501
            {
                "label": "constant",
                "force": qv(inputs, "constantForce", "force"),
                "distance": positive(
                    qv(inputs, "constantDistance", "length"), "constantDistance", True
                ),
            },  # noqa: E501
            {
                "label": "deceleration",
                "force": qv(inputs, "decelerationForce", "force"),
                "distance": positive(
                    qv(inputs, "decelerationDistance", "length"), "decelerationDistance", True
                ),
            },  # noqa: E501
        ]

    return_stroke = text(inputs, "returnStroke", "none")
    if return_stroke not in MEAN_LOAD_RETURN_MODES:
        raise num.InputRangeError(f"Unsupported returnStroke: {return_stroke}")
    if return_stroke == "reverse-resistance":
        gravity_force = (
            qv(inputs, "gravityForce", "force") if num.truthy(inputs.get("gravityForce")) else 0
        )
        segments = [
            *segments,
            *[
                {
                    "label": f"{num.to_text(segment['label'])}-return",
                    "force": 2 * gravity_force - segment["force"],
                    "distance": segment["distance"],
                }
                for segment in segments
            ],
        ]

    segment_distance = 0.0
    for segment in segments:
        segment_distance = segment_distance + segment["distance"]
    if not num.is_finite(segment_distance):
        raise num.InputRangeError("The sum of segment travel distances must be finite.")
    total_distance = (
        segment_distance
        if inputs.get("totalCycleDistance") is None
        else positive(qv(inputs, "totalCycleDistance", "length"), "totalCycleDistance")
    )
    if total_distance <= 0:
        raise num.InputRangeError("The total travel of the life segments must be greater than 0.")
    distance_tolerance = (
        8
        * num.EPSILON
        * num.nan_max(total_distance, segment_distance)
        * num.nan_max(1, len(segments))
    )
    if segment_distance - total_distance > distance_tolerance:
        raise num.InputRangeError(
            "totalCycleDistance must be at least the sum of the segment travel distances."
        )

    positive_numerator = 0.0
    negative_numerator = 0.0
    for segment in segments:
        if segment["force"] > 0:
            positive_numerator += num.pow(segment["force"], 3) * segment["distance"]
        elif segment["force"] < 0:
            negative_numerator += num.pow(-segment["force"], 3) * segment["distance"]
    positive_mean = num.cbrt(num.div(positive_numerator, total_distance))
    negative_mean = num.cbrt(num.div(negative_numerator, total_distance))
    equivalent = num.nan_max(positive_mean, negative_mean)

    return {
        "outputs": {
            "equivalentMeanForce": q("force", equivalent, "N"),
            "positiveDirectionMeanForce": q("force", positive_mean, "N"),
            "negativeDirectionMeanForce": q("force", negative_mean, "N"),
            "cycleDistance": q("length", total_distance, "mm"),
            "segmentCount": number_value(len(segments)),
            "segmentTable": object_value(
                [
                    {
                        "label": segment["label"],
                        "forceN": segment["force"],
                        "distanceMm": segment["distance"] * 1000,
                    }
                    for segment in segments
                ]
            ),
        },
        "calculation": {
            "numericExpression": (
                f"F_am1=cbrt({_s(positive_numerator)}/{_s(total_distance)})={_s(positive_mean)} N; "
                f"F_am2=cbrt({_s(negative_numerator)}/{_s(total_distance)})={_s(negative_mean)} N; "
                f"F_am={_s(equivalent)} N"
            ),
            "steps": [
                {
                    "label": "cycle travel distance",
                    "expression": "sum(l_i) over the complete cycle",
                    "value": total_distance,
                    "unit": "m",
                },  # noqa: E501
                {
                    "label": "positive-direction weighted load",
                    "expression": "sum(F_i^3 l_i) for F_i > 0",
                    "value": positive_numerator,
                    "unit": "N³·m",
                },  # noqa: E501
                {
                    "label": "negative-direction weighted load",
                    "expression": "sum(|F_i|^3 l_i) for F_i < 0",
                    "value": negative_numerator,
                    "unit": "N³·m",
                },  # noqa: E501
                {
                    "label": "positive-direction mean force",
                    "expression": "cuberoot(positive weighted load / cycle distance)",
                    "value": positive_mean,
                    "unit": "N",
                },  # noqa: E501
                {
                    "label": "negative-direction mean force",
                    "expression": "cuberoot(negative weighted load / cycle distance)",
                    "value": negative_mean,
                    "unit": "N",
                },  # noqa: E501
                {
                    "label": "equivalent mean force",
                    "expression": "max(F_am1, F_am2)",
                    "value": equivalent,
                    "unit": "N",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "ballscrew.equivalent-mean-load.v2",
        "title": "볼스크류 등가 평균 축하중 (사이클 전체·하중 방향별)",
        "titleEn": "Ball screw equivalent mean axial load (full cycle, by load direction)",
        "domain": "볼스크류",
        "summary": "The whole cycle is divided into two groups by load sign and a cubic mean is taken for each; the denominator is always the total cycle travel distance. The final mean axial load is the larger of the two groups.",  # noqa: E501
        "latex": r"F_{\mathrm{am}1}=\sqrt[3]{\frac{\sum_{F_i>0}F_i^3\ell_i}{\sum_i \ell_i}},\quad F_{\mathrm{am}2}=\sqrt[3]{\frac{\sum_{F_i<0}|F_i|^3\ell_i}{\sum_i \ell_i}},\quad F_{\mathrm{am}}=\max(F_{\mathrm{am}1},F_{\mathrm{am}2})",  # noqa: E501
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-BALLSCREW-05"],
        "assumptions": [
            "Because the same ball screw lead is used, travel-distance weighting is equivalent to rotational-speed weighting.",
            "The denominator is the total travel distance of the cycle. For a reciprocating cycle, Σℓ = 2·ℓs.",
            "When the load direction reverses, the opposite ball track of the nut carries the load, so averaging is done separately by sign. Segments of the opposite sign are treated as zero in each group.",  # noqa: E501
            "Each travel distance cannot be negative. If a total travel distance is entered separately, it must be at least the sum of the segment distances, and the axial load over the remaining travel not entered is assumed to be 0.",  # noqa: E501
            "returnStroke='reverse-resistance' generates the return (reverse) segments as F' = 2·F_gravity − F. This is because, when the direction reverses, the signs of friction, resistance and inertial forces all reverse while only the gravity component stays the same.",  # noqa: E501
            "Each item in the segments array is either a physical quantity or a canonical SI scalar (force=N, distance=m).",
        ],
        "contract": {**CONTRACT_REQUIRES_REVIEW},
        "inputs": {
            "segments": _object_descriptor({"required": False}),
            "accelerationForce": _quantity_descriptor("force", "N", {"required": False}),
            "constantForce": _quantity_descriptor("force", "N", {"required": False}),
            "decelerationForce": _quantity_descriptor("force", "N", {"required": False}),
            "accelerationDistance": _quantity_descriptor("length", "m", {"required": False}),
            "constantDistance": _quantity_descriptor("length", "m", {"required": False}),
            "decelerationDistance": _quantity_descriptor("length", "m", {"required": False}),
            "returnStroke": _text_descriptor(
                {
                    "required": False,
                    "default": _literal("none"),
                    "allowedValues": ["none", "reverse-resistance"],
                }
            ),  # noqa: E501
            "gravityForce": _quantity_descriptor(
                "force", "N", {"required": False, "default": _literal(0)}
            ),
            "totalCycleDistance": _quantity_descriptor("length", "m", {"required": False}),
        },
        "outputs": {
            "equivalentMeanForce": _quantity_descriptor("force", "N"),
            "positiveDirectionMeanForce": _quantity_descriptor("force", "N"),
            "negativeDirectionMeanForce": _quantity_descriptor("force", "N"),
            "cycleDistance": _quantity_descriptor("length", "m"),
            "segmentCount": _number_descriptor(),
            "segmentTable": _object_descriptor({"shape": _array_shape(SEGMENT_TABLE_ITEM, 1, 256)}),
        },
        "calculate": _calculate_equivalent_mean_load_v2,
    }
)


def _calculate_life(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    dynamic_load_rating = positive(qv(inputs, "dynamicLoadRating", "force"), "dynamicLoadRating")
    mean_axial_load = positive(abs(qv(inputs, "meanAxialLoad", "force")), "meanAxialLoad")
    load_factor = positive(qv(inputs, "loadFactor", "ratio"), "loadFactor")
    if load_factor < 1:
        raise num.InputRangeError("loadFactor must be at least 1.")
    life_revolutions = num.pow(num.div(dynamic_load_rating, load_factor * mean_axial_load), 3) * 1e6
    outputs = {"lifeRevolutions": q("count", life_revolutions, "1")}
    if inputs.get("lead") is not None:
        lead = positive(qv(inputs, "lead", "length"), "lead")
        outputs["lifeDistance"] = q("length", life_revolutions * lead, "km")
    if inputs.get("angularSpeed") is not None:
        angular_speed = abs(qv(inputs, "angularSpeed", "angularSpeed"))
        revolutions_per_second = num.div(angular_speed, 2 * math.pi)
        life_seconds = (
            num.div(life_revolutions, revolutions_per_second)
            if revolutions_per_second > 0
            else math.inf
        )
        outputs["lifeHours"] = q("time", life_seconds, "h")
    return {"outputs": outputs}


register_formula(
    {
        "id": "ballscrew.life.v1",
        "title": "하중계수를 반영한 볼스크류 정격 수명",
        "titleEn": "Ball screw rated life with load factor",
        "domain": "볼스크류",
        "latex": r"L_{10m}=\left(\frac{C_a}{f_w F_m}\right)^3 10^6,\quad L_h=\frac{L_{10m}}{60n}",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-BALLSCREW-05"],
        "assumptions": [
            "The exponent 3 is for ball contact (point contact).",
            "angularSpeed must be the cycle-average rotational speed N_m. Entering the operating speed (N_max) ignores dwell and acceleration/deceleration time and underestimates the life in hours. Calculate N_m with ballscrew.mean-rotation-speed.v1.",  # noqa: E501
            "loadFactor f_w is at least 1 and is an explicit policy input chosen according to the operating speed and application conditions. A value of 1 adds no correction for operating loads.",  # noqa: E501
            "THK calls the life with the load factor applied the modified rating life L10m. With f_w=1 it equals the basic rating life. Product-specific effects such as preload are reviewed separately.",  # noqa: E501
            "angularSpeed and lead are optional: lifeHours needs angularSpeed and lifeDistance (travel life L10m·Ph) needs lead; without them only the life in revolutions is returned.",  # noqa: E501
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "dynamicLoadRating": _quantity_descriptor("force", "N"),
            "meanAxialLoad": _quantity_descriptor("force", "N"),
            "loadFactor": _quantity_descriptor("ratio", "1"),
            "angularSpeed": _quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
            "lead": _quantity_descriptor("length", "m", {"required": False}),
        },
        "outputs": {
            "lifeRevolutions": _quantity_descriptor("count", "1"),
            "lifeDistance": _quantity_descriptor("length", "m", {"required": False}),
            "lifeHours": _quantity_descriptor(
                "time", "s", {"numericDomain": "finiteOrInfinity", "required": False}
            ),
        },
        "calculate": _calculate_life,
    }
)


def _calculate_mean_rotation_speed(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    cycles_per_second = positive(
        qv(inputs, "reciprocationsPerMinute", "frequency"), "reciprocationsPerMinute"
    )
    stroke = positive(qv(inputs, "strokeLength", "length"), "strokeLength")
    lead = positive(qv(inputs, "lead", "length"), "lead")
    revolutions_per_second = num.div(2 * cycles_per_second * stroke, lead)
    rpm = revolutions_per_second * 60
    return {
        "outputs": {
            "meanAngularSpeed": q("angularSpeed", revolutions_per_second * 2 * math.pi, "r/min"),
            "meanRevolutionsPerMinute": number_value(rpm),
        },
        "calculation": {
            "numericExpression": f"N_m = 2×{_s(cycles_per_second * 60)}×{_s(stroke * 1000)}/{_s(lead * 1000)} = {_s(rpm)} min^-1",  # noqa: E501
            "steps": [
                {
                    "label": "cycle mean rotation speed",
                    "expression": "2 n l_s / P_h",
                    "value": rpm,
                    "unit": "r/min",
                }
            ],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "ballscrew.mean-rotation-speed.v1",
        "title": "볼스크류 사이클 평균 회전수",
        "titleEn": "Ball screw cycle mean rotational speed",
        "domain": "볼스크류",
        "summary": "Calculates the cycle-average rotational speed from the number of round trips per minute and the stroke. One round trip corresponds to screw shaft rotation over a travel of 2·ℓs.",
        "latex": r"N_m=\frac{2 n \ell_s}{P_h}",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-BALLSCREW-05"],
        "assumptions": [
            "One cycle is one stroke round trip.",
            "Dwell time and acceleration and deceleration times are already included in the number of round trips per minute.",
            "This formula is not used for one-way operation because the factor 2 does not apply.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "reciprocationsPerMinute": _quantity_descriptor("frequency", "Hz"),
            "strokeLength": _quantity_descriptor("length", "m"),
            "lead": _quantity_descriptor("length", "m"),
        },
        "outputs": {
            "meanAngularSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "meanRevolutionsPerMinute": _number_descriptor(),
        },
        "calculate": _calculate_mean_rotation_speed,
    }
)


def _calculate_rated_life_hours(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    life_revolutions = positive(qv(inputs, "lifeRevolutions", "count"), "lifeRevolutions")
    mean_angular_speed = abs(qv(inputs, "meanAngularSpeed", "angularSpeed"))
    revolutions_per_second = num.div(mean_angular_speed, 2 * math.pi)
    life_seconds = (
        num.div(life_revolutions, revolutions_per_second)
        if revolutions_per_second > 0
        else math.inf
    )
    return {
        "outputs": {"lifeHours": q("time", life_seconds, "h")},
        "calculation": {
            "numericExpression": f"L_h = {_s(life_revolutions)}/(60×{_s(revolutions_per_second * 60)}) = {_s(life_seconds / 3600)} h",  # noqa: E501
            "steps": [
                {
                    "label": "rated life hours",
                    "expression": "L10 / (60 N_m)",
                    "value": life_seconds / 3600,
                    "unit": "h",
                }
            ],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "ballscrew.rated-life-hours.v1",
        "title": "볼스크류 정격수명 시간 (평균 회전수 기준)",
        "titleEn": "Ball screw rated life in hours (based on mean rotational speed)",
        "domain": "볼스크류",
        "summary": "Converts the rotational rated life to life in hours by dividing by the cycle-average rotational speed.",
        "latex": r"L_h=\frac{L_{10}}{60 N_m}",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-BALLSCREW-05"],
        "assumptions": ["N_m is the cycle-average rotational speed including dwell time."],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "lifeRevolutions": _quantity_descriptor("count", "1"),
            "meanAngularSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
        },
        "outputs": {
            "lifeHours": _quantity_descriptor("time", "s", {"numericDomain": "finiteOrInfinity"})
        },
        "calculate": _calculate_rated_life_hours,
    }
)


def _calculate_travel_life(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    life_revolutions = positive(qv(inputs, "lifeRevolutions", "count"), "lifeRevolutions")
    lead = positive(qv(inputs, "lead", "length"), "lead")
    travel = life_revolutions * lead
    return {
        "outputs": {"travelLife": q("length", travel, "km")},
        "calculation": {
            "numericExpression": f"L_s = {_s(life_revolutions)}×{_s(lead * 1000)}×10^-6 = {_s(travel / 1000)} km",
            "steps": [
                {
                    "label": "travel life",
                    "expression": "L10 × P_h",
                    "value": travel / 1000,
                    "unit": "km",
                }
            ],
        },
    }


register_formula(
    {
        "id": "ballscrew.travel-life.v1",
        "title": "볼스크류 주행수명",
        "titleEn": "Ball screw travel life",
        "domain": "볼스크류",
        "summary": "Converts the rotational rated life to travel-distance life by multiplying by the lead.",
        "latex": r"L_s = L_{10}\,P_h\times10^{-6}\ [\mathrm{km}]",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-BALLSCREW-05"],
        "assumptions": [
            "10^-6 is the mm → km conversion factor. The engine calculates internally in SI (m)."
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "lifeRevolutions": _quantity_descriptor("count", "1"),
            "lead": _quantity_descriptor("length", "m"),
        },
        "outputs": {"travelLife": _quantity_descriptor("length", "m")},
        "calculate": _calculate_travel_life,
    }
)


def _calculate_preload_torque(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    preload_force = positive(qv(inputs, "preloadForce", "force"), "preloadForce")
    lead = positive(qv(inputs, "lead", "length"), "lead")
    ball_center_diameter = positive(
        qv(inputs, "ballCenterDiameter", "length"), "ballCenterDiameter"
    )
    tangent = num.div(lead, math.pi * ball_center_diameter)
    preload_torque_coefficient = positive(
        number(inputs, "preloadTorqueCoefficient"), "preloadTorqueCoefficient"
    )
    preload_torque = num.div(
        preload_torque_coefficient * num.pow(tangent, -0.5) * preload_force * lead, 2 * math.pi
    )
    return {
        "outputs": {
            "preloadTorque": q("torque", preload_torque, "N·m"),
            "leadAngleTangent": number_value(tangent),
        },
        "calculation": {
            "numericExpression": (
                f"tanβ={_s(lead * 1000)}/(π×{_s(ball_center_diameter * 1000)})={_s(tangent)}; "
                f"T_p={_s(preload_torque_coefficient)}×{_s(num.pow(tangent, -0.5))}×{_s(preload_force)}"
                f"×{_s(lead * 1000)}/(2π)={_s(preload_torque * 1000)} N·mm"
            ),
            "steps": [
                {
                    "label": "lead angle tangent",
                    "expression": "P_h / (pi D)",
                    "value": tangent,
                    "unit": "1",
                },
                {
                    "label": "preload reference torque",
                    "expression": "k_p (tan beta)^-0.5 F_a0 P_h / (2 pi)",
                    "value": preload_torque * 1000,
                    "unit": "N·mm",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "ballscrew.preload-torque.v1",
        "title": "볼스크류 예압 기준토크",
        "titleEn": "Ball screw reference preload torque",
        "domain": "볼스크류",
        "summary": "Calculates the reference preload torque of a fixed-position preload nut from the preload and lead angle.",
        "latex": r"\tan\beta=\frac{P_h}{\pi D},\quad T_p = k_p\,(\tan\beta)^{-0.5}\,\frac{F_{a0}P_h}{2\pi}",
        "sourceIds": ["SRC-BALLSCREW-03"],
        "assumptions": [
            "D is the ball centre diameter (not the screw shaft outer diameter).",
            "The preload torque coefficient k_p is supplied explicitly from a verified policy chosen by the caller.",
            "The result is a reference torque; the actual allowable range is determined separately from the torque variation conditions in the product data.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "preloadForce": _quantity_descriptor("force", "N"),
            "lead": _quantity_descriptor("length", "m"),
            "ballCenterDiameter": _quantity_descriptor("length", "m"),
            "preloadTorqueCoefficient": _number_descriptor(),
        },
        "outputs": {
            "preloadTorque": _quantity_descriptor("torque", "N·m"),
            "leadAngleTangent": _number_descriptor(),
        },
        "calculate": _calculate_preload_torque,
    }
)


def _calculate_positioning_accuracy_sum(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    terms = [
        abs(qv(inputs, "leadAccuracyError", "length")),
        abs(qv(inputs, "angularOffsetError", "length"))
        if num.truthy(inputs.get("angularOffsetError"))
        else 0,
        abs(qv(inputs, "thermalDisplacement", "length"))
        if num.truthy(inputs.get("thermalDisplacement"))
        else 0,
        abs(qv(inputs, "additionalError", "length"))
        if num.truthy(inputs.get("additionalError"))
        else 0,
    ]
    total = 0.0
    for value in terms:
        total = total + value
    squares = 0.0
    for value in terms:
        squares = squares + num.pow(value, 2)
    rss = num.sqrt(squares)
    return {
        "outputs": {
            "totalPositioningError": q("length", total, "mm"),
            "rootSumSquareComparison": q("length", rss, "mm"),
        },
        "calculation": {
            "numericExpression": f"Δp = {' + '.join(_s(value * 1000) for value in terms)} = {_s(total * 1000)} mm",
            "steps": [
                {
                    "label": "arithmetic sum (indicative reference convention)",
                    "expression": "sum(delta_i)",
                    "value": total * 1000,
                    "unit": "mm",
                },  # noqa: E501
                {
                    "label": "root-sum-square comparison",
                    "expression": "sqrt(sum(delta_i^2))",
                    "value": rss * 1000,
                    "unit": "mm",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "ballscrew.positioning-accuracy-sum.v1",
        "title": "볼스크류 축 종합 위치결정정도",
        "titleEn": "Ball screw axis total positioning accuracy",
        "domain": "볼스크류",
        "summary": "Calculates overall positioning accuracy by arithmetically summing lead accuracy error, attitude-change (pitching/yawing) error and thermal displacement.",
        "latex": r"\Delta p = \Delta_{\mathrm{lead}} + \Delta_a + \Delta\ell",
        "sourceIds": ["SRC-BALLSCREW-01"],
        "assumptions": [
            "The indicative reference model selection example adds the components arithmetically (worst case), not as a root sum of squares (RSS).",
            "Lead accuracy error is the travel error from the accuracy-grade table converted to the actual feed distance.",
            "The rootSumSquareComparison value may be used for reference only where statistical combination is justified.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "leadAccuracyError": _quantity_descriptor("length", "m"),
            "angularOffsetError": _quantity_descriptor(
                "length", "m", {"required": False, "default": _literal(0)}
            ),
            "thermalDisplacement": _quantity_descriptor(
                "length", "m", {"required": False, "default": _literal(0)}
            ),
            "additionalError": _quantity_descriptor(
                "length", "m", {"required": False, "default": _literal(0)}
            ),
        },
        "outputs": {
            "totalPositioningError": _quantity_descriptor("length", "m"),
            "rootSumSquareComparison": _quantity_descriptor("length", "m"),
        },
        "calculate": _calculate_positioning_accuracy_sum,
    }
)


def _sorted_by(items: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
    """``items.toSorted((l, r) => l[key] - r[key])``; a NaN comparison counts as equal."""
    return sorted(items, key=cmp_to_key(lambda left, right: left[key] - right[key]))


# THK Ball Screw catalogue 514-2E, p. A15-30 eq. (5) (η₂) and p. A15-32 eq. (7) (λ₂). Both
# condensed coefficients already contain the catalogue's safety factor: 0.5 on the Euler
# buckling load and 0.8 on the critical speed. THK prints no supported-supported row for η₂;
# 5.0 is NSK's (catalogue E3162, pp. B43-B44, Table 2.1, m for Simple-Simple, N = 1), matching
# 0.5·π²·E·(π/64)·1/10⁴ ≈ 4.99 for E = 2.06×10⁵ MPa.
CRITICAL_SPEED_COEFFICIENTS = {
    "fixed-free": 3.4,
    "supported-supported": 9.7,
    "fixed-supported": 15.1,
    "fixed-fixed": 21.9,
}
BUCKLING_COEFFICIENTS = {
    "fixed-free": 1.3,
    "supported-supported": 5.0,
    "fixed-supported": 10.0,
    "fixed-fixed": 20.0,
}
_COEFFICIENT_DEFAULT_NOTE = (
    "supportCoefficient may be left out: it is then taken from supportType using the THK "
    "catalogue table ({table}). The table value already includes THK's safety factor of {sf} "
    "(do not apply it again); enter supportCoefficient to use another catalogue's value."
)
CRITICAL_SPEED_COEFFICIENT_NOTE = _COEFFICIENT_DEFAULT_NOTE.format(
    table="λ₂: fixed-free 3.4, supported-supported 9.7, fixed-supported 15.1, fixed-fixed 21.9",
    sf="0.8 on the critical speed",
)
BUCKLING_COEFFICIENT_NOTE = _COEFFICIENT_DEFAULT_NOTE.format(
    table="η₂: fixed-free 1.3, supported-supported 5.0 (NSK; THK lists no such row), "
    "fixed-supported 10, fixed-fixed 20",
    sf="0.5 on the Euler buckling load",
)


def _support_spans(
    inputs: dict[str, Any], table: dict[str, float]
) -> tuple[float, float, list[dict[str, Any]], bool]:
    diameter_mm = positive(qv(inputs, "rootDiameter", "length") * 1000, "rootDiameter")
    span_a_mm = positive(qv(inputs, "supportSpanA", "length") * 1000, "supportSpanA")
    support_type = text(inputs, "supportType")
    from_table = inputs.get("supportCoefficient") is None
    if from_table:
        if support_type not in table:
            raise num.InputRangeError(f"Unsupported support type: {support_type}")
        coefficient = table[support_type]
    else:
        coefficient = positive(number(inputs, "supportCoefficient"), "supportCoefficient")
    spans = [{"id": "A", "spanMm": span_a_mm}]
    if support_type == "fixed-fixed":
        if not num.truthy(inputs.get("supportSpanB")):
            raise num.InputTypeError("The fixed-fixed support type needs supportSpanB.")
        spans.append(
            {
                "id": "B",
                "spanMm": positive(qv(inputs, "supportSpanB", "length") * 1000, "supportSpanB"),
            }
        )
    return diameter_mm, coefficient, spans, from_table


def _table_prefix(symbol: str, inputs: dict[str, Any], value: float, from_table: bool) -> str:
    if not from_table:
        return ""
    return f"{symbol}={_s(value)} ({text(inputs, 'supportType')}, catalogue table); "


def _coefficient_step(label: str, symbol: str, inputs: dict[str, Any], value: float):
    support_type = text(inputs, "supportType")
    return {
        "label": label,
        "expression": f"{symbol} from supportType {support_type} (catalogue table)",
        "value": value,
        "unit": "1",
    }


OPERATING_SPEED_NOTE = (
    "operatingSpeed is optional, to check a screw speed already in mind: candidateSpeedMargin "
    "= criticalSpeed/operatingSpeed (the allowable speed over the operating speed) and "
    "candidateVerdict 'sufficient' when that margin is at least 1, otherwise 'insufficient'. "
    "criticalSpeed already includes the safety factor of the coefficient or safetyRatio, so no "
    "further factor is applied."
)


CANDIDATE_SPEED_OUTPUTS = {
    "candidateSpeedMargin": _quantity_descriptor(
        "ratio", "1", {"required": False, "numericDomain": "finiteOrInfinity"}
    ),
    "candidateVerdict": _text_descriptor({"required": False}),
}


def _operating_speed_check(
    inputs: dict[str, Any], allowable: float, outputs: dict[str, Any], steps: list[dict[str, Any]]
) -> str:
    """'Is this speed OK?': the margin of the allowable speed over operatingSpeed (rad/s)."""
    if inputs.get("operatingSpeed") is None:
        return ""
    speed = abs(qv(inputs, "operatingSpeed", "angularSpeed"))
    margin = math.inf if speed == 0 else allowable / speed
    outputs["candidateSpeedMargin"] = q("ratio", margin, "1")
    outputs["candidateVerdict"] = text_value("sufficient" if margin >= 1 - 1e-9 else "insufficient")
    rpm = speed * 60 / (2 * math.pi)
    steps.append(
        {
            "label": "candidateSpeedMargin",
            "expression": "N_allow / n_operating",
            "value": margin,
            "unit": "1",
        }
    )
    return f"; margin at {_s(rpm)} rpm = {_s(margin)}"


def _calculate_critical_speed_envelope(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    diameter_mm, coefficient, spans, from_table = _support_spans(
        inputs, CRITICAL_SPEED_COEFFICIENTS
    )
    results = [
        {
            "id": span["id"],
            "spanMm": span["spanMm"],
            "rpm": num.div(coefficient * diameter_mm, num.pow(span["spanMm"], 2)) * 1e7,
        }
        for span in spans
    ]
    governing = _sorted_by(results, "rpm")[0]
    listing = ", ".join(f"{item['id']}:{_s(item['rpm'])} rpm" for item in results)
    table_steps = (
        [_coefficient_step("critical speed coefficient", "lambda2", inputs, coefficient)]
        if from_table
        else []
    )
    allowable = governing["rpm"] * 2 * math.pi / 60
    outputs = {
        "criticalSpeed": q("angularSpeed", allowable, "r/min"),
        "governingSpan": text_value(governing["id"]),
        "spanResults": object_value(results),
    }
    steps = table_steps + [
        {
            "label": f"critical speed at span {item['id']}",
            "expression": "lambda2 × d1/l^2 × 1e7",
            "value": item["rpm"],
            "unit": "r/min",
        }
        for item in results
    ]
    check = _operating_speed_check(inputs, allowable, outputs, steps)
    return {
        "outputs": outputs,
        "calculation": {
            "numericExpression": _table_prefix("λ2", inputs, coefficient, from_table)
            + f"N1=min({listing})={_s(governing['rpm'])} rpm"
            + check,
            "steps": steps,
        },
    }


register_formula(
    {
        "id": "ballscrew.critical-speed-envelope.v2",
        "title": "볼스크류 위험속도 경간 운전영역",
        "titleEn": "Ball screw critical speed envelope by span",
        "domain": "볼스크류",
        "summary": "Critical speed is calculated for each span. For fixed-fixed, the smaller of A and B is used.",
        "latex": r"N_{1,i}=\lambda_2\frac{d_1}{\ell_i^2}\times10^7,\quad N_1=\min_i N_{1,i}",
        "sourceIds": ["SRC-BALLSCREW-02", "SRC-BALLSCREW-07"],
        "assumptions": [
            "d₁ and each span are in mm.",
            CRITICAL_SPEED_COEFFICIENT_NOTE,
            "The input span is the actual mounting surface distance identified from the installation geometry.",
            OPERATING_SPEED_NOTE,
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "rootDiameter": _quantity_descriptor("length", "m"),
            "supportSpanA": _quantity_descriptor("length", "m"),
            "supportSpanB": _quantity_descriptor(
                "length",
                "m",
                {
                    "required": False,
                    "when": {"equals": ["supportType", "fixed-fixed"]},
                },
            ),
            "supportType": _text_descriptor({"allowedValues": SUPPORT_TYPE_VALUES}),
            "supportCoefficient": _number_descriptor({"required": False}),
            "operatingSpeed": _quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
        },
        "outputs": {
            "criticalSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "governingSpan": _text_descriptor({"allowedValues": SPAN_ID_VALUES}),
            "spanResults": _object_descriptor({"shape": _array_shape(CRITICAL_SPAN_ITEM, 1, 2)}),
            **CANDIDATE_SPEED_OUTPUTS,
        },
        "calculate": _calculate_critical_speed_envelope,
    }
)


def _calculate_buckling_load_envelope(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    diameter_mm, coefficient, spans, from_table = _support_spans(inputs, BUCKLING_COEFFICIENTS)
    results = [
        {
            "id": span["id"],
            "spanMm": span["spanMm"],
            "loadN": num.div(coefficient * num.pow(diameter_mm, 4), num.pow(span["spanMm"], 2))
            * 1e4,
        }
        for span in spans
    ]
    governing = _sorted_by(results, "loadN")[0]
    listing = ", ".join(f"{item['id']}:{_s(item['loadN'])} N" for item in results)
    table_steps = (
        [_coefficient_step("buckling coefficient", "eta2", inputs, coefficient)]
        if from_table
        else []
    )
    return {
        "outputs": {
            "allowableBucklingLoad": q("force", governing["loadN"], "N"),
            "governingSpan": text_value(governing["id"]),
            "spanResults": object_value(results),
        },
        "calculation": {
            "numericExpression": _table_prefix("η2", inputs, coefficient, from_table)
            + f"P1=min({listing})={_s(governing['loadN'])} N",
            "steps": table_steps
            + [
                {
                    "label": f"buckling load at span {item['id']}",
                    "expression": "eta2 × d1^4/l^2 × 1e4",
                    "value": item["loadN"],
                    "unit": "N",
                }
                for item in results
            ],
        },
    }


register_formula(
    {
        "id": "ballscrew.buckling-load-envelope.v2",
        "title": "볼스크류 좌굴 허용하중 경간 운전영역",
        "titleEn": "Ball screw allowable buckling load envelope by span",
        "domain": "볼스크류",
        "summary": "The allowable buckling load is calculated for each span. For fixed-fixed, the smaller of A and B is used.",
        "latex": r"P_{1,i}=\eta_2\frac{d_1^4}{\ell_i^2}\times10^4,\quad P_1=\min_i P_{1,i}",
        "sourceIds": ["SRC-BALLSCREW-04", "SRC-BALLSCREW-07"],
        "assumptions": [
            "d₁ and each span are in mm.",
            BUCKLING_COEFFICIENT_NOTE,
            "Enter the installation span over which the compressive load acts.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "rootDiameter": _quantity_descriptor("length", "m"),
            "supportSpanA": _quantity_descriptor("length", "m"),
            "supportSpanB": _quantity_descriptor(
                "length",
                "m",
                {
                    "required": False,
                    "when": {"equals": ["supportType", "fixed-fixed"]},
                },
            ),
            "supportType": _text_descriptor({"allowedValues": SUPPORT_TYPE_VALUES}),
            "supportCoefficient": _number_descriptor({"required": False}),
        },
        "outputs": {
            "allowableBucklingLoad": _quantity_descriptor("force", "N"),
            "governingSpan": _text_descriptor({"allowedValues": SPAN_ID_VALUES}),
            "spanResults": _object_descriptor({"shape": _array_shape(BUCKLING_SPAN_ITEM, 1, 2)}),
        },
        "calculate": _calculate_buckling_load_envelope,
    }
)


def _calculate_buckling_load_full(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    diameter = positive(qv(inputs, "rootDiameter", "length"), "rootDiameter")
    span = positive(qv(inputs, "span", "length"), "span")
    fixity = positive(number(inputs, "endFixityFactor"), "endFixityFactor")
    modulus = positive(qv(inputs, "elasticModulus", "stress"), "elasticModulus")
    safety_ratio = positive(qv(inputs, "safetyRatio", "ratio"), "safetyRatio")
    if safety_ratio > 1:
        raise num.InputRangeError("safetyRatio must be at most 1.")
    second_moment = math.pi * num.pow(diameter, 4) / 64
    critical_load = num.div(
        fixity * num.pow(math.pi, 2) * modulus * second_moment, num.pow(span, 2)
    )
    allowable_load = critical_load * safety_ratio
    diameter_mm = diameter * 1000
    span_mm = span * 1000
    return {
        "outputs": {
            "allowableBucklingLoad": q("force", allowable_load, "N"),
            "criticalBucklingLoad": q("force", critical_load, "N"),
            "secondMoment": q("secondMoment", second_moment, "mm⁴"),
            "equivalentSupportCoefficient": number_value(
                num.div(allowable_load * num.pow(span_mm, 2), num.pow(diameter_mm, 4) * 1e4)
            ),
        },
        "calculation": {
            "numericExpression": (
                f"I=π×{_s(diameter_mm)}^4/64={_s(second_moment * 1e12)} mm⁴; "
                f"P={_s(fixity)}×π²×{_s(modulus / 1e6)}×I/{_s(span_mm)}²×{_s(safety_ratio)}={_s(allowable_load)} N"
            ),
            "steps": [
                {
                    "label": "second moment of area",
                    "expression": "pi d1^4 / 64",
                    "value": second_moment * 1e12,
                    "unit": "mm⁴",
                },  # noqa: E501
                {
                    "label": "critical buckling load",
                    "expression": "n pi^2 E I / l^2",
                    "value": critical_load,
                    "unit": "N",
                },  # noqa: E501
                {
                    "label": "allowable buckling load",
                    "expression": "P_cr × S",
                    "value": allowable_load,
                    "unit": "N",
                },
            ],
        },
    }


register_formula(
    {
        "id": "ballscrew.buckling-load-full.v1",
        "title": "볼스크류 좌굴 허용하중 (완전형 오일러식)",
        "titleEn": "Ball screw allowable buckling load (full Euler formula)",
        "domain": "볼스크류",
        "summary": "Calculates the allowable buckling load from the full Euler buckling form rather than the abbreviated coefficient equation. This is the reference equation for verifying the abbreviated equation (η₂·d₁⁴/ℓ²×10⁴).",  # noqa: E501
        "latex": r"I=\frac{\pi d_1^4}{64},\quad P_{\mathrm{cr}}=\frac{n\pi^2EI}{\ell^2},\quad P_1 = P_{\mathrm{cr}}\,S",
        "sourceIds": ["SRC-BALLSCREW-04", "SRC-STRUCTURE-01"],
        "assumptions": [
            "The cross-section is treated as a solid circle based on the screw shaft root diameter (d₁).",
            "n is the end-fixity factor given explicitly by the support-condition policy chosen by the caller.",
            "The allowable safety ratio S and elastic modulus E are supplied explicitly from a verified policy chosen by the caller.",
            "Comparison with the abbreviated equation is performed only when the execution policy's coefficients and the full-form result are recorded together.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "rootDiameter": _quantity_descriptor("length", "m"),
            "span": _quantity_descriptor("length", "m"),
            "endFixityFactor": _number_descriptor(),
            "elasticModulus": _quantity_descriptor("stress", "Pa"),
            "safetyRatio": _quantity_descriptor("ratio", "1"),
        },
        "outputs": {
            "allowableBucklingLoad": _quantity_descriptor("force", "N"),
            "criticalBucklingLoad": _quantity_descriptor("force", "N"),
            "secondMoment": _quantity_descriptor("secondMoment", "m⁴"),
            "equivalentSupportCoefficient": _number_descriptor(),
        },
        "calculate": _calculate_buckling_load_full,
    }
)


def _calculate_critical_speed_full(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    diameter = positive(qv(inputs, "rootDiameter", "length"), "rootDiameter")
    span = positive(qv(inputs, "span", "length"), "span")
    mode = positive(number(inputs, "modeCoefficient"), "modeCoefficient")
    modulus = positive(qv(inputs, "elasticModulus", "stress"), "elasticModulus")
    density = positive(qv(inputs, "density", "density"), "density")
    safety_ratio = positive(qv(inputs, "safetyRatio", "ratio"), "safetyRatio")
    if safety_ratio > 1:
        raise num.InputRangeError("safetyRatio must be at most 1.")
    area = math.pi * num.pow(diameter, 2) / 4
    second_moment = math.pi * num.pow(diameter, 4) / 64
    natural_angular_speed = num.div(num.pow(mode, 2), num.pow(span, 2)) * num.sqrt(
        num.div(modulus * second_moment, density * area)
    )
    allowable_angular_speed = natural_angular_speed * safety_ratio
    rpm = allowable_angular_speed * 60 / (2 * math.pi)
    diameter_mm = diameter * 1000
    span_mm = span * 1000
    outputs = {
        "criticalSpeed": q("angularSpeed", allowable_angular_speed, "r/min"),
        "undampedCriticalSpeed": q("angularSpeed", natural_angular_speed, "r/min"),
        "equivalentSupportCoefficient": number_value(
            num.div(rpm * num.pow(span_mm, 2), diameter_mm * 1e7)
        ),
    }
    check_steps: list[dict[str, Any]] = []
    check = _operating_speed_check(inputs, allowable_angular_speed, outputs, check_steps)
    return {
        "outputs": outputs,
        "calculation": {
            "numericExpression": f"N1=({_s(mode)}²/{_s(span_mm)}²)×√(E·I/(γ·A))×{_s(safety_ratio)}={_s(rpm)} min^-1"  # noqa: E501
            + check,
            "steps": [
                {
                    "label": "section area",
                    "expression": "pi d1^2 / 4",
                    "value": area * 1e6,
                    "unit": "mm²",
                },
                {
                    "label": "second moment of area",
                    "expression": "pi d1^4 / 64",
                    "value": second_moment * 1e12,
                    "unit": "mm⁴",
                },  # noqa: E501
                {
                    "label": "undamped critical speed",
                    "expression": "(lambda^2/l^2) sqrt(E I / (rho A))",
                    "value": natural_angular_speed * 60 / (2 * math.pi),
                    "unit": "r/min",
                },  # noqa: E501
                {
                    "label": "allowable critical speed",
                    "expression": "N_cr × S",
                    "value": rpm,
                    "unit": "r/min",
                },
                *check_steps,
            ],
        },
    }


register_formula(
    {
        "id": "ballscrew.critical-speed-full.v1",
        "title": "볼스크류 위험속도 (완전형 Rayleigh식)",
        "titleEn": "Ball screw critical speed (full Rayleigh formula)",
        "domain": "볼스크류",
        "summary": "Calculates the allowable rotational speed from the full-form natural frequency of lateral vibration of a uniform-section beam rather than the abbreviated coefficient equation. This is the reference equation for verifying the abbreviated equation (λ₂·d₁/ℓ²×10⁷).",  # noqa: E501
        "latex": r"N_1=\frac{60\lambda^2}{2\pi\ell^2}\sqrt{\frac{EI}{\gamma A}}\,S",
        "sourceIds": ["SRC-BALLSCREW-02", "SRC-STRUCTURE-01"],
        "assumptions": [
            "λ is the vibration mode constant given explicitly by the selected support-condition policy.",
            "The cross-section is a solid circle based on the screw shaft root diameter (d₁), and I/A = d₁²/16.",
            "S is the safety ratio given explicitly by the selected source pack.",
            "The relationship with the abbreviated equation is derived from the mode constant, elastic modulus, density and safety ratio supplied at run time.",
            OPERATING_SPEED_NOTE,
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "rootDiameter": _quantity_descriptor("length", "m"),
            "span": _quantity_descriptor("length", "m"),
            "modeCoefficient": _number_descriptor(),
            "elasticModulus": _quantity_descriptor("stress", "Pa"),
            "density": _quantity_descriptor("density", "kg/m³"),
            "safetyRatio": _quantity_descriptor("ratio", "1"),
            "operatingSpeed": _quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
        },
        "outputs": {
            "criticalSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "undampedCriticalSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "equivalentSupportCoefficient": _number_descriptor(),
            **CANDIDATE_SPEED_OUTPUTS,
        },
        "calculate": _calculate_critical_speed_full,
    }
)


def _calculate_material_allowable_load(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    diameter_mm = positive(qv(inputs, "rootDiameter", "length") * 1000, "rootDiameter")
    coefficient = positive(
        number(inputs, "materialAllowableLoadCoefficient"), "materialAllowableLoadCoefficient"
    )
    return {
        "outputs": {"allowableMaterialLoad": q("force", coefficient * num.pow(diameter_mm, 2), "N")}
    }


register_formula(
    {
        "id": "ballscrew.material-allowable-load.v1",
        "title": "볼스크류 재료 허용 축하중",
        "titleEn": "Ball screw material allowable axial load",
        "domain": "볼스크류",
        "latex": r"P_2 = k_m d_1^2",
        "sourceIds": ["SRC-BALLSCREW-04"],
        "assumptions": [
            "d₁ is in mm.",
            "The allowable load factor is supplied explicitly from a verified policy chosen by the caller.",
            "Comparison of the full material stress equation with the abbreviated coefficient equation is performed only when it is recorded together with the execution policy's coefficients.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "rootDiameter": _quantity_descriptor("length", "m"),
            "materialAllowableLoadCoefficient": _number_descriptor(),
        },
        "outputs": {"allowableMaterialLoad": _quantity_descriptor("force", "N")},
        "calculate": _calculate_material_allowable_load,
    }
)


def _calculate_dn_limit(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    ball_center_diameter_mm = positive(
        qv(inputs, "ballCenterDiameter", "length") * 1000, "ballCenterDiameter"
    )
    dn_limit = positive(number(inputs, "dnLimit"), "dnLimit")
    rpm = num.div(dn_limit, ball_center_diameter_mm)
    return {
        "outputs": {"dnLimitedSpeed": q("angularSpeed", rpm * 2 * math.pi / 60, "r/min")},
        "calculation": {
            "numericExpression": f"n_DN={_s(dn_limit)}/{_s(ball_center_diameter_mm)}={_s(rpm)} rpm",
            "steps": [
                {
                    "label": "DN limited speed",
                    "expression": "DN_limit / ball-center diameter",
                    "value": rpm,
                    "unit": "r/min",
                }
            ],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "ballscrew.dn-limit.v2",
        "title": "볼스크류 DN 한계 회전수",
        "titleEn": "Ball screw DN-limited rotational speed",
        "domain": "볼스크류",
        "summary": "Calculates the DN-limited rotational speed from the ball centre diameter given in the product specification.",
        "latex": r"n_{\mathrm{DN}}=\frac{DN_{\mathrm{lim}}}{D}",
        "sourceIds": ["SRC-BALLSCREW-02"],
        "assumptions": [
            "D is the ball centre-to-centre diameter given in the product specification (not the nominal diameter).",
            "The DN limit depends on the product family and application conditions and is taken from the dnLimit input. The value must come from the selected source pack or a factual input.",  # noqa: E501
            "The example source pack may provide DN limit ranges by product family; use these values only within that pack's qualifications and conditions of application.",  # noqa: E501
            "Using a single DN value as a universal default without checking the product family and conditions of application may overestimate the allowable rotational speed.",  # noqa: E501
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "ballCenterDiameter": _quantity_descriptor("length", "m"),
            "dnLimit": _number_descriptor(),
        },
        "outputs": {"dnLimitedSpeed": _quantity_descriptor("angularSpeed", "rad/s")},
        "calculate": _calculate_dn_limit,
    }
)


def _calculate_static_safety(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    rating = positive(qv(inputs, "staticLoadRating", "force"), "staticLoadRating")
    load = positive(abs(qv(inputs, "maximumAxialLoad", "force")), "maximumAxialLoad")
    required = positive(qv(inputs, "requiredSafetyFactor", "ratio"), "requiredSafetyFactor")
    safety = num.div(rating, load)
    validation = validation_result(
        {
            "id": "ballscrew-static-safety",
            "title": "볼스크류 정적 안전율",
            "status": "pass"
            if safety >= required * 1.1
            else "warning"
            if safety >= required
            else "fail",
            "margin": num.div(safety, required),
            "message": "요구 정적 안전율을 만족합니다."
            if safety >= required
            else "정적 안전율이 부족합니다.",
            "sourceIds": ["SRC-BALLSCREW-01"],
        }
    )
    return {
        "outputs": {
            "safetyFactor": q("ratio", safety, "1"),
            "validation": validation_list_value([validation]),
        },
        "validations": [validation],
    }


register_formula(
    {
        "id": "ballscrew.static-safety.v1",
        "title": "볼스크류 정적 안전율",
        "titleEn": "Ball screw static safety factor",
        "domain": "볼스크류",
        "latex": r"f_s = \frac{C_{0a}}{F_{\mathrm{max}}}",
        "sourceIds": ["SRC-BALLSCREW-01"],
        "contract": {**CONTRACT_REQUIRES_REVIEW},
        "inputs": {
            "staticLoadRating": _quantity_descriptor("force", "N"),
            "maximumAxialLoad": _quantity_descriptor("force", "N"),
            "requiredSafetyFactor": _quantity_descriptor("ratio", "1"),
        },
        "outputs": {
            "safetyFactor": _quantity_descriptor("ratio", "1"),
            "validation": _validation_list_descriptor(),
        },
        "calculate": _calculate_static_safety,
    }
)


def _calculate_operating_checks(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    speed_limit = num.nan_min(
        qv(inputs, "criticalSpeed", "angularSpeed"),
        qv(inputs, "dnLimitedSpeed", "angularSpeed"),
        qv(inputs, "catalogMaxSpeed", "angularSpeed"),
    )
    load_limit = num.nan_min(
        qv(inputs, "allowableBucklingLoad", "force"),
        qv(inputs, "allowableMaterialLoad", "force"),
    )
    speed_validation = require_at_most(
        {
            "id": "ballscrew-speed",
            "title": "볼스크류 허용 회전수",
            "actual": q("angularSpeed", abs(qv(inputs, "operatingSpeed", "angularSpeed")), "r/min"),
            "limit": q("angularSpeed", speed_limit, "r/min"),
            "sourceIds": ["SRC-BALLSCREW-02"],
        }
    )
    load_validation = require_at_most(
        {
            "id": "ballscrew-axial-load",
            "title": "볼스크류 허용 축하중",
            "actual": q("force", abs(qv(inputs, "maximumAxialLoad", "force")), "N"),
            "limit": q("force", load_limit, "N"),
            "sourceIds": ["SRC-BALLSCREW-04"],
        }
    )
    life_validation = require_at_least(
        {
            "id": "ballscrew-life",
            "title": "볼스크류 수명",
            "required": inputs.get("requiredLifeHours"),
            "available": inputs.get("lifeHours"),
            "sourceIds": ["SRC-BALLSCREW-01"],
        }
    )
    validations = [speed_validation, load_validation, life_validation]
    return {
        "outputs": {
            "validation": validation_list_value(validations),
            "allowableSpeed": q("angularSpeed", speed_limit, "r/min"),
            "allowableAxialLoad": q("force", load_limit, "N"),
        },
        "validations": validations,
    }


register_formula(
    {
        "id": "ballscrew.operating-checks.v1",
        "title": "볼스크류 속도·좌굴·수명 통합 검증",
        "titleEn": "Ball screw combined speed, buckling and life check",
        "domain": "볼스크류",
        "latex": r"n_{\mathrm{op}}\le\min(n_{\mathrm{cr}},n_{\mathrm{DN}},n_{\mathrm{cat}}),\quad F_{\mathrm{max}}\le\min(P_1,P_2),\quad L_h\ge L_{\mathrm{req}}",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-BALLSCREW-02", "SRC-BALLSCREW-04"],
        "contract": {**CONTRACT_REQUIRES_REVIEW},
        "inputs": {
            "operatingSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "criticalSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "dnLimitedSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "catalogMaxSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "maximumAxialLoad": _quantity_descriptor("force", "N"),
            "allowableBucklingLoad": _quantity_descriptor("force", "N"),
            "allowableMaterialLoad": _quantity_descriptor("force", "N"),
            "lifeHours": _quantity_descriptor("time", "s", {"numericDomain": "finiteOrInfinity"}),
            "requiredLifeHours": _quantity_descriptor("time", "s"),
        },
        "outputs": {
            "validation": _validation_list_descriptor(),
            "allowableSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "allowableAxialLoad": _quantity_descriptor("force", "N"),
        },
        "calculate": _calculate_operating_checks,
    }
)


def _calculate_position_resolution(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    lead = positive(qv(inputs, "lead", "length"), "lead")
    counts = positive(qv(inputs, "encoderCountsPerRev", "count"), "encoderCountsPerRev")
    ratio = positive(qv(inputs, "gearRatio", "ratio"), "gearRatio")
    return {"outputs": {"positionResolution": q("length", num.div(lead, counts * ratio), "µm")}}


register_formula(
    {
        "id": "ballscrew.position-resolution.v1",
        "title": "볼스크류 축 이론 위치 분해능",
        "titleEn": "Ball screw axis theoretical position resolution",
        "domain": "볼스크류",
        "latex": r"\Delta x = \frac{P_h}{N_e i}",
        "sourceIds": ["SRC-MOTOR-02"],
        "assumptions": [
            "gearRatio i (motor speed / screw speed) defaults to 1, a screw driven directly or through a coupling."
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "lead": _quantity_descriptor("length", "m"),
            "encoderCountsPerRev": _quantity_descriptor("count", "1"),
            "gearRatio": _quantity_descriptor(
                "ratio", "1", {"required": False, "default": _literal(1)}
            ),
        },
        "outputs": {"positionResolution": _quantity_descriptor("length", "m")},
        "calculate": _calculate_position_resolution,
    }
)


def _calculate_support_coefficients(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    base_support_type = _as_text(_value_or_self(inputs, "supportType"))
    override = (
        ""
        if inputs.get("overrideSupportType") is None
        else _as_text(_value_or_self(inputs, "overrideSupportType"))
    )
    overridden = override != "" and override != "inherit" and override != base_support_type
    support_type = base_support_type if override in ("", "inherit") else override
    if support_type not in SUPPORT_TYPES:
        raise num.InputRangeError(f"Unsupported support type: {support_type}")
    policy_map = _value_or_self(inputs, "supportCoefficients")
    selected_policy = _get(policy_map, support_type)

    def policy_number(input_name: str, policy_key: str) -> Any:
        if inputs.get(input_name) is not None:
            return positive(number(inputs, input_name), input_name)
        value = _get(selected_policy, policy_key)
        if not num.is_finite(value):
            raise num.InputTypeError(
                f"{input_name} is missing and the source-pack support policy has no value for it."
            )
        return positive(value, input_name)

    critical = policy_number("criticalSpeedCoefficient", "criticalSpeed")
    buckling = policy_number("bucklingCoefficient", "buckling")
    suffix = f"(기준 {base_support_type} 재지정)" if overridden else ""
    return {
        "outputs": {
            "criticalSpeedCoefficient": {"type": "number", "value": critical},
            "bucklingCoefficient": {"type": "number", "value": buckling},
            "effectiveSupportType": text_value(support_type),
            "supportTypeOverridden": {"type": "boolean", "value": overridden},
        },
        "calculation": {
            "numericExpression": f"지지 조건={support_type}{suffix}: λ2={_s(critical)}, η2={_s(buckling)}",
            "steps": [
                {
                    "label": "critical speed coefficient",
                    "expression": "lambda2 ≈ 0.97836 lambda^2",
                    "value": critical,
                    "unit": "1",
                },  # noqa: E501
                {
                    "label": "buckling coefficient",
                    "expression": "eta2 ≈ 4.99 n",
                    "value": buckling,
                    "unit": "1",
                },
            ],
            "notes": ["지지-지지 좌굴 계수는 source-pack의 유도값입니다."]
            if support_type == "supported-supported"
            else [],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "ballscrew.support-coefficients.v1",
        "title": "볼스크류 지지 방식 계수",
        "titleEn": "Ball screw support method coefficients",
        "domain": "볼스크류",
        "latex": r"(\lambda_2,\eta_2)=f(\text{support condition})",
        "sourceIds": ["SRC-BALLSCREW-02", "SRC-BALLSCREW-04"],
        "assumptions": [
            "The support factor is supplied explicitly from a verified policy chosen by the caller.",
            "Coefficients by support condition and overrideSupportType per check item are determined in the caller's calculation context.",
            "If overrideSupportType is left empty or set to 'inherit', supportType is used as is.",
        ],
        "contract": {**CONTRACT_REQUIRES_REVIEW},
        "inputs": {
            "supportType": _text_descriptor({"allowedValues": SUPPORT_TYPE_VALUES}),
            "overrideSupportType": _text_descriptor(
                {
                    "required": False,
                    "default": _literal(""),
                    "allowedValues": ["", "inherit", *SUPPORT_TYPE_VALUES],
                }
            ),
            # Direct coefficients are accepted for formula-level callers. Template
            # callers may instead provide the registered source-pack map explicitly.
            "supportCoefficients": _object_descriptor({"required": False}),
            "criticalSpeedCoefficient": _number_descriptor({"required": False}),
            "bucklingCoefficient": _number_descriptor({"required": False}),
        },
        "outputs": {
            "criticalSpeedCoefficient": _number_descriptor(),
            "bucklingCoefficient": _number_descriptor(),
            "effectiveSupportType": _text_descriptor({"allowedValues": SUPPORT_TYPE_VALUES}),
            "supportTypeOverridden": _boolean_descriptor(),
        },
        "calculate": _calculate_support_coefficients,
    }
)
