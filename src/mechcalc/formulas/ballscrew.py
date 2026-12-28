"""Ball screw formulas (port of ``formulas/ballscrew.js``)."""

from __future__ import annotations

import math
from functools import cmp_to_key
from typing import Any

from .. import numeric as num
from ..checks import require_at_least, require_at_most
from ..registry import register_formula
from ..units import assert_compatible_quantity, is_quantity
from ..values import (
    number_value,
    object_value,
    text_value,
    validation_list_value,
    validation_result,
)
from .helpers import number, positive, q, qv, text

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
        raise num.InputRangeError("efficiency는 1 이하여야 합니다.")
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
        "summary": "축방향 저항력을 토크로 변환합니다. 전달효율이 가속 하중에도 적용되면 accelerationForce를 별도 입력하여 (F_r+F_a)P/(2πη)를 계산합니다.",  # noqa: E501
        "latex": r"T_L=\frac{(F_r+F_a)P_h}{2\pi\eta}+T_p",
        "sourceIds": ["SRC-BALLSCREW-03", "SRC-MOTOR-01"],
        "assumptions": [
            "resistingForce에는 중력, 마찰, 외력만 포함합니다.",
            "accelerationForce 기본값은 0이므로 기존 저항 토크 계산은 유지됩니다.",
            "accelerationForce를 입력하면 해당 직선 질량의 가속 토크가 이미 포함됩니다. 같은 질량의 Jα를 다시 더하지 않습니다.",  # noqa: E501
            "직선 하중 전달효율은 저항력과 가속력 모두에 적용합니다. 모터축 측 회전 관성 토크는 이 효율 경계 밖에서 별도로 더합니다.",  # noqa: E501
            "효율은 선택한 운전 방향의 값입니다.",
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
        raise num.InputRangeError("수명 계산 구간의 총 이동거리는 0보다 커야 합니다.")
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
        "summary": "[deprecated — ballscrew.equivalent-mean-load.v2 사용] 가속, 정속, 감속 3구간의 이동거리로 하중 절대값을 세제곱 평균합니다. 분모가 입력한 3구간 거리 합으로 고정되어 있어 왕복(6구간) 사이클과 부호가 바뀌는 하중을 전체 사이클 규약대로 처리하지 못합니다.",  # noqa: E501
        "latex": r"F_m=\sqrt[3]{\frac{|F_a|^3s_a+|F_c|^3s_c+|F_d|^3s_d}{s_a+s_c+s_d}}",
        "sourceIds": ["SRC-BALLSCREW-01"],
        "assumptions": [
            "동일한 볼스크류 리드를 사용하므로 이동거리 가중은 회전수 가중과 같습니다.",
            "정지 구간은 회전 수명 가중에서 제외합니다.",
            "DEPRECATED: 이 단순식은 왕복 전체 구간과 하중 방향을 표현하지 않으므로 ballscrew.equivalent-mean-load.v2를 사용하십시오.",  # noqa: E501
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
        raise num.InputTypeError(f"segments[{index}].{key} 값이 없습니다.")
    if is_quantity(raw):
        return assert_compatible_quantity(raw, kind, f"segments[{index}].{key}")
    value = num.as_number(raw)
    if not num.is_finite(value):
        raise num.InputTypeError(f"segments[{index}].{key} 값은 유한한 수여야 합니다.")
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
            raise num.InputTypeError("segments 입력은 배열이어야 합니다.")
        if not provided:
            raise num.InputRangeError("segments 배열은 최소 1개 구간이 필요합니다.")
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
        raise num.InputRangeError(f"지원하지 않는 복로 처리 방식입니다: {return_stroke}")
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
        raise num.InputRangeError("구간 이동거리의 합은 유한해야 합니다.")
    total_distance = (
        segment_distance
        if inputs.get("totalCycleDistance") is None
        else positive(qv(inputs, "totalCycleDistance", "length"), "totalCycleDistance")
    )
    if total_distance <= 0:
        raise num.InputRangeError("수명 계산 구간의 총 이동거리는 0보다 커야 합니다.")
    distance_tolerance = (
        8
        * num.EPSILON
        * num.nan_max(total_distance, segment_distance)
        * num.nan_max(1, len(segments))
    )
    if segment_distance - total_distance > distance_tolerance:
        raise num.InputRangeError(
            "totalCycleDistance는 입력한 구간 이동거리의 합 이상이어야 합니다."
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
        "summary": "사이클 전체 구간을 하중 부호별 두 그룹으로 나누어 각각 세제곱 평균을 구하고, 분모는 항상 사이클 전체 주행거리를 사용합니다. 최종 평균 축하중은 두 그룹 중 큰 값입니다.",  # noqa: E501
        "latex": r"F_{\mathrm{am}1}=\sqrt[3]{\frac{\sum_{F_i>0}F_i^3\ell_i}{\sum_i \ell_i}},\quad F_{\mathrm{am}2}=\sqrt[3]{\frac{\sum_{F_i<0}|F_i|^3\ell_i}{\sum_i \ell_i}},\quad F_{\mathrm{am}}=\max(F_{\mathrm{am}1},F_{\mathrm{am}2})",  # noqa: E501
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-BALLSCREW-05"],
        "assumptions": [
            "동일한 볼스크류 리드를 사용하므로 이동거리 가중은 회전수 가중과 같습니다.",
            "분모는 사이클 전체 주행거리입니다. 왕복 사이클이면 Σℓ = 2·ℓs 가 됩니다.",
            "하중 방향이 바뀌면 너트의 반대쪽 볼 궤도가 하중을 받으므로 부호별로 분리해 평균합니다. 반대 부호 구간은 해당 그룹에서 0으로 처리합니다.",  # noqa: E501
            "각 이동거리는 음수가 될 수 없습니다. 전체 이동거리를 별도로 입력하면 구간 거리의 합 이상이어야 하며, 입력하지 않은 나머지 이동구간의 축하중은 0으로 가정합니다.",  # noqa: E501
            "returnStroke='reverse-resistance'는 복로(역방향) 구간을 F' = 2·F_gravity − F 로 생성합니다. 방향이 바뀌면 마찰·저항·관성력의 부호가 모두 반전되고 중력 성분만 유지되기 때문입니다.",  # noqa: E501
            "segments 배열의 각 항목은 물리량이거나 canonical SI 스칼라(force=N, distance=m)입니다.",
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
        raise num.InputRangeError("loadFactor는 1 이상이어야 합니다.")
    angular_speed = abs(qv(inputs, "angularSpeed", "angularSpeed"))
    life_revolutions = num.pow(num.div(dynamic_load_rating, load_factor * mean_axial_load), 3) * 1e6
    revolutions_per_second = num.div(angular_speed, 2 * math.pi)
    life_seconds = (
        num.div(life_revolutions, revolutions_per_second)
        if revolutions_per_second > 0
        else math.inf
    )
    return {
        "outputs": {
            "lifeRevolutions": q("count", life_revolutions, "1"),
            "lifeHours": q("time", life_seconds, "h"),
        },
    }


register_formula(
    {
        "id": "ballscrew.life.v1",
        "title": "하중계수를 반영한 볼스크류 정격 수명",
        "titleEn": "Ball screw rated life with load factor",
        "domain": "볼스크류",
        "latex": r"L_{10m}=\left(\frac{C_a}{f_w F_m}\right)^3 10^6,\quad L_h=\frac{L_{10m}}{60n}",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-BALLSCREW-05"],
        "assumptions": [
            "지수 3은 볼 접촉(점 접촉) 기준입니다.",
            "angularSpeed는 사이클 평균 회전수 N_m 이어야 합니다. 운전 회전수(N_max)를 넣으면 정지·가감속 시간이 반영되지 않아 수명시간이 과소평가됩니다. N_m 은 ballscrew.mean-rotation-speed.v1 로 계산합니다.",  # noqa: E501
            "loadFactor f_w 는 1 이상이며 운전 속도와 적용 조건에 따라 선택하는 명시적 정책 입력입니다. 1은 운전 하중 보정을 더하지 않습니다.",  # noqa: E501
            "THK에서는 하중계수를 적용한 수명을 수정 정격 수명 L10m이라 부릅니다. f_w=1이면 기본 정격 수명과 일치합니다. 예압 등의 제품별 영향은 별도 검토합니다.",  # noqa: E501
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "dynamicLoadRating": _quantity_descriptor("force", "N"),
            "meanAxialLoad": _quantity_descriptor("force", "N"),
            "loadFactor": _quantity_descriptor("ratio", "1"),
            "angularSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
        },
        "outputs": {
            "lifeRevolutions": _quantity_descriptor("count", "1"),
            "lifeHours": _quantity_descriptor("time", "s", {"numericDomain": "finiteOrInfinity"}),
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
        "summary": "분당 왕복 횟수와 스트로크로 사이클 평균 회전수를 계산합니다. 1왕복은 2·ℓs 만큼 나사축이 회전합니다.",
        "latex": r"N_m=\frac{2 n \ell_s}{P_h}",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-BALLSCREW-05"],
        "assumptions": [
            "1 사이클은 스트로크 왕복 1회입니다.",
            "정지 시간과 가감속 시간은 이미 분당 왕복 횟수에 포함되어 있습니다.",
            "편도 운전에는 계수 2가 맞지 않으므로 이 공식을 사용하지 않습니다.",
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
        "summary": "회전 정격수명을 사이클 평균 회전수로 나누어 수명시간으로 환산합니다.",
        "latex": r"L_h=\frac{L_{10}}{60 N_m}",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-BALLSCREW-05"],
        "assumptions": ["N_m 은 정지 시간을 포함한 사이클 평균 회전수입니다."],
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
        "summary": "회전 정격수명에 리드를 곱해 주행거리 수명으로 환산합니다.",
        "latex": r"L_s = L_{10}\,P_h\times10^{-6}\ [\mathrm{km}]",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-BALLSCREW-05"],
        "assumptions": ["10^-6 은 mm → km 환산 계수입니다. 엔진 내부는 SI(m)로 계산합니다."],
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
        "summary": "예압하중과 리드각으로 정위치 예압 너트의 기준 예압토크를 계산합니다.",
        "latex": r"\tan\beta=\frac{P_h}{\pi D},\quad T_p = k_p\,(\tan\beta)^{-0.5}\,\frac{F_{a0}P_h}{2\pi}",
        "sourceIds": ["SRC-BALLSCREW-03"],
        "assumptions": [
            "D는 볼 중심경입니다(나사축 외경이 아닙니다).",
            "예압토크 계수 k_p는 호출자가 선택한 검증된 정책에서 명시적으로 제공합니다.",
            "결과는 기준토크이며 실제 허용 범위는 제품 자료의 토크 변동율 조건으로 별도 결정합니다.",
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
        "summary": "리드정도 오차, 자세변화(피칭·요잉) 오차, 열변위를 산술 합산해 종합 위치결정정도를 계산합니다.",
        "latex": r"\Delta p = \Delta_{\mathrm{lead}} + \Delta_a + \Delta\ell",
        "sourceIds": ["SRC-BALLSCREW-01"],
        "assumptions": [
            "indicative reference model 선정예는 각 성분을 제곱합평방근(RSS)이 아니라 산술 합으로 더합니다(최악값 기준).",
            "리드정도 오차는 정도등급표의 이동량 오차를 실제 이송 거리로 환산한 값입니다.",
            "통계적 합성이 정당화되는 경우에만 rootSumSquareComparison 값을 참고로 사용할 수 있습니다.",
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


def _support_spans(inputs: dict[str, Any]) -> tuple[float, float, list[dict[str, Any]]]:
    diameter_mm = positive(qv(inputs, "rootDiameter", "length") * 1000, "rootDiameter")
    span_a_mm = positive(qv(inputs, "supportSpanA", "length") * 1000, "supportSpanA")
    support_type = text(inputs, "supportType")
    coefficient = positive(number(inputs, "supportCoefficient"), "supportCoefficient")
    spans = [{"id": "A", "spanMm": span_a_mm}]
    if support_type == "fixed-fixed":
        if not num.truthy(inputs.get("supportSpanB")):
            raise num.InputTypeError("fixed-fixed 지지 방식에는 supportSpanB가 필요합니다.")
        spans.append(
            {
                "id": "B",
                "spanMm": positive(qv(inputs, "supportSpanB", "length") * 1000, "supportSpanB"),
            }
        )
    return diameter_mm, coefficient, spans


def _calculate_critical_speed_envelope(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    diameter_mm, coefficient, spans = _support_spans(inputs)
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
    return {
        "outputs": {
            "criticalSpeed": q("angularSpeed", governing["rpm"] * 2 * math.pi / 60, "r/min"),
            "governingSpan": text_value(governing["id"]),
            "spanResults": object_value(results),
        },
        "calculation": {
            "numericExpression": f"N1=min({listing})={_s(governing['rpm'])} rpm",
            "steps": [
                {
                    "label": f"critical speed at span {item['id']}",
                    "expression": "lambda2 × d1/l^2 × 1e7",
                    "value": item["rpm"],
                    "unit": "r/min",
                }
                for item in results
            ],
        },
    }


register_formula(
    {
        "id": "ballscrew.critical-speed-envelope.v2",
        "title": "볼스크류 위험속도 경간 운전영역",
        "titleEn": "Ball screw critical speed envelope by span",
        "domain": "볼스크류",
        "summary": "위험속도를 경간별로 계산합니다. 고정-고정은 A와 B 중 작은 값을 사용합니다.",
        "latex": r"N_{1,i}=\lambda_2\frac{d_1}{\ell_i^2}\times10^7,\quad N_1=\min_i N_{1,i}",
        "sourceIds": ["SRC-BALLSCREW-02", "SRC-BALLSCREW-07"],
        "assumptions": [
            "d₁과 각 경간은 mm 단위입니다.",
            "지지 계수는 선택한 source pack의 안전 정책을 포함한 명시적 입력입니다.",
            "입력 경간은 설치 형상에서 식별한 실제 장착면 거리입니다.",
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
            "supportCoefficient": _number_descriptor(),
        },
        "outputs": {
            "criticalSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "governingSpan": _text_descriptor({"allowedValues": SPAN_ID_VALUES}),
            "spanResults": _object_descriptor({"shape": _array_shape(CRITICAL_SPAN_ITEM, 1, 2)}),
        },
        "calculate": _calculate_critical_speed_envelope,
    }
)


def _calculate_buckling_load_envelope(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    diameter_mm, coefficient, spans = _support_spans(inputs)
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
    return {
        "outputs": {
            "allowableBucklingLoad": q("force", governing["loadN"], "N"),
            "governingSpan": text_value(governing["id"]),
            "spanResults": object_value(results),
        },
        "calculation": {
            "numericExpression": f"P1=min({listing})={_s(governing['loadN'])} N",
            "steps": [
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
        "summary": "좌굴 허용하중을 경간별로 계산합니다. 고정-고정은 A와 B 중 작은 값을 사용합니다.",
        "latex": r"P_{1,i}=\eta_2\frac{d_1^4}{\ell_i^2}\times10^4,\quad P_1=\min_i P_{1,i}",
        "sourceIds": ["SRC-BALLSCREW-04", "SRC-BALLSCREW-07"],
        "assumptions": [
            "d₁과 각 경간은 mm 단위입니다.",
            "지지 계수는 선택한 source pack의 안전 정책을 포함한 명시적 입력입니다.",
            "압축 하중이 작용하는 설치 경간을 입력합니다.",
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
            "supportCoefficient": _number_descriptor(),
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
        raise num.InputRangeError("safetyRatio는 1 이하여야 합니다.")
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
        "summary": "축약 계수식이 아니라 오일러 좌굴 완전형으로 허용 좌굴하중을 계산합니다. 축약식(η₂·d₁⁴/ℓ²×10⁴)의 검증용 기준식입니다.",  # noqa: E501
        "latex": r"I=\frac{\pi d_1^4}{64},\quad P_{\mathrm{cr}}=\frac{n\pi^2EI}{\ell^2},\quad P_1 = P_{\mathrm{cr}}\,S",
        "sourceIds": ["SRC-BALLSCREW-04", "SRC-STRUCTURE-01"],
        "assumptions": [
            "단면은 나사축 곡경(d₁) 기준 중실 원형으로 봅니다.",
            "n은 호출자가 선택한 지지 조건 정책에서 명시적으로 제공하는 단부 구속 계수입니다.",
            "허용 안전비 S와 탄성계수 E는 호출자가 선택한 검증된 정책에서 명시적으로 제공합니다.",
            "축약식과의 비교는 실행 정책의 계수와 완전형 결과를 함께 기록하는 경우에만 수행합니다.",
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
        raise num.InputRangeError("safetyRatio는 1 이하여야 합니다.")
    area = math.pi * num.pow(diameter, 2) / 4
    second_moment = math.pi * num.pow(diameter, 4) / 64
    natural_angular_speed = num.div(num.pow(mode, 2), num.pow(span, 2)) * num.sqrt(
        num.div(modulus * second_moment, density * area)
    )
    allowable_angular_speed = natural_angular_speed * safety_ratio
    rpm = allowable_angular_speed * 60 / (2 * math.pi)
    diameter_mm = diameter * 1000
    span_mm = span * 1000
    return {
        "outputs": {
            "criticalSpeed": q("angularSpeed", allowable_angular_speed, "r/min"),
            "undampedCriticalSpeed": q("angularSpeed", natural_angular_speed, "r/min"),
            "equivalentSupportCoefficient": number_value(
                num.div(rpm * num.pow(span_mm, 2), diameter_mm * 1e7)
            ),
        },
        "calculation": {
            "numericExpression": f"N1=({_s(mode)}²/{_s(span_mm)}²)×√(E·I/(γ·A))×{_s(safety_ratio)}={_s(rpm)} min^-1",  # noqa: E501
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
            ],
        },
    }


register_formula(
    {
        "id": "ballscrew.critical-speed-full.v1",
        "title": "볼스크류 위험속도 (완전형 Rayleigh식)",
        "titleEn": "Ball screw critical speed (full Rayleigh formula)",
        "domain": "볼스크류",
        "summary": "축약 계수식이 아니라 균일단면 보의 횡진동 고유진동수 완전형으로 허용 회전수를 계산합니다. 축약식(λ₂·d₁/ℓ²×10⁷)의 검증용 기준식입니다.",  # noqa: E501
        "latex": r"N_1=\frac{60\lambda^2}{2\pi\ell^2}\sqrt{\frac{EI}{\gamma A}}\,S",
        "sourceIds": ["SRC-BALLSCREW-02", "SRC-STRUCTURE-01"],
        "assumptions": [
            "λ는 선택한 지지 조건 정책에서 명시적으로 제공하는 진동 모드 상수입니다.",
            "단면은 나사축 곡경(d₁) 기준 중실 원형이며 I/A = d₁²/16 입니다.",
            "S는 선택한 source pack에서 명시적으로 제공하는 안전비입니다.",
            "축약식과의 관계는 실행 시 제공된 모드 상수, 탄성계수, 밀도, 안전비로 유도합니다.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "rootDiameter": _quantity_descriptor("length", "m"),
            "span": _quantity_descriptor("length", "m"),
            "modeCoefficient": _number_descriptor(),
            "elasticModulus": _quantity_descriptor("stress", "Pa"),
            "density": _quantity_descriptor("density", "kg/m³"),
            "safetyRatio": _quantity_descriptor("ratio", "1"),
        },
        "outputs": {
            "criticalSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "undampedCriticalSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "equivalentSupportCoefficient": _number_descriptor(),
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
            "d₁은 mm 단위입니다.",
            "허용하중 계수는 호출자가 선택한 검증된 정책에서 명시적으로 제공합니다.",
            "완전형 재료 응력식과 축약 계수식의 비교는 실행 정책의 계수와 함께 기록하는 경우에만 수행합니다.",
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
        "summary": "제품 사양에 제공된 볼 중심지름으로 DN 제한 회전수를 계산합니다.",
        "latex": r"n_{\mathrm{DN}}=\frac{DN_{\mathrm{lim}}}{D}",
        "sourceIds": ["SRC-BALLSCREW-02"],
        "assumptions": [
            "D는 제품 사양에 제공된 볼 중심 간 지름입니다(호칭 지름이 아닙니다).",
            "DN 한계값은 제품군과 적용 조건에 따라 다르며 dnLimit 입력으로 받습니다. 값의 출처는 선택한 source pack 또는 사실 입력이어야 합니다.",  # noqa: E501
            "예시 source pack은 제품군별 DN 한계 범위를 제공할 수 있으며, 이 값은 해당 pack의 자격과 적용 조건 안에서만 사용합니다.",  # noqa: E501
            "제품군과 적용 조건을 확인하지 않은 채 단일 DN 값을 보편적인 기본값처럼 사용하면 허용 회전수를 과대평가할 수 있습니다.",  # noqa: E501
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
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "lead": _quantity_descriptor("length", "m"),
            "encoderCountsPerRev": _quantity_descriptor("count", "1"),
            "gearRatio": _quantity_descriptor("ratio", "1"),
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
        raise num.InputRangeError(f"지원하지 않는 지지 방식입니다: {support_type}")
    policy_map = _value_or_self(inputs, "supportCoefficients")
    selected_policy = _get(policy_map, support_type)

    def policy_number(input_name: str, policy_key: str) -> Any:
        if inputs.get(input_name) is not None:
            return positive(number(inputs, input_name), input_name)
        value = _get(selected_policy, policy_key)
        if not num.is_finite(value):
            raise num.InputTypeError(
                f"{input_name} 입력이 없고 source-pack 지지 정책에도 값이 없습니다."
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
            "지지 계수는 호출자가 선택한 검증된 정책에서 명시적으로 제공합니다.",
            "지원 조건별 계수와 검토 항목별 overrideSupportType은 호출자의 계산 컨텍스트에서 결정합니다.",
            "overrideSupportType을 비우거나 'inherit'로 지정하면 supportType을 그대로 사용합니다.",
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
