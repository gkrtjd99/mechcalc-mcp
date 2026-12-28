"""Servo torque, current, voltage, regeneration and brake checks."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..registry import register_formula
from ..values import number_value, object_value
from .helpers import G0, positive, q, qv, text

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
        "when": _opt(options, "when", None),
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


def object_descriptor(options: dict[str, Any] | None = None) -> dict[str, Any]:
    return descriptor("object", options)


def literal_default(value: Any) -> dict[str, Any]:
    return {"kind": "literal", "value": value}


def copy_default(from_: str) -> dict[str, Any]:
    return {"kind": "copy", "from": from_}


def record_shape(
    properties: dict[str, Any],
    required: list[str],
    min_properties: int | None = None,
    max_properties: int | None = None,
) -> dict[str, Any]:
    return {
        "kind": "record",
        "properties": properties,
        "required": required,
        "minProperties": len(required) if min_properties is None else min_properties,
        "maxProperties": len(required) if max_properties is None else max_properties,
        "additionalProperties": "reject",
    }


def array_shape(items: Any, min_items: int, max_items: int) -> dict[str, Any]:
    return {"kind": "array", "items": items, "minItems": min_items, "maxItems": max_items}


CONTRACT_COMPLETE = {
    "schemaVersion": CONTRACT_SCHEMA_VERSION,
    "status": "complete",
    "inputGroups": [],
}
TORQUE_SEGMENT_ITEM = object_descriptor(
    {
        "shape": record_shape(
            {
                "label": text_descriptor(),
                "torqueNmm": number_descriptor(),
                "timeS": number_descriptor(),
            },
            ["label", "torqueNmm", "timeS"],
        )
    }
)
TORQUE_SEGMENT_TABLE_SHAPE = array_shape(TORQUE_SEGMENT_ITEM, 4, 7)

_n = num.number_text


def _calculate_torque_profile(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    load = qv(inputs, "loadTorque", "torque")
    holding = (
        qv(inputs, "holdingTorque", "torque") if num.truthy(inputs.get("holdingTorque")) else 0
    )
    external_inertia = positive(qv(inputs, "externalInertia", "inertia"), "externalInertia", True)
    motor_inertia = positive(qv(inputs, "motorInertia", "inertia"), "motorInertia", True)
    total_inertia = external_inertia + motor_inertia
    acceleration = abs(qv(inputs, "angularAcceleration", "angularAcceleration"))
    deceleration = (
        abs(qv(inputs, "angularDeceleration", "angularAcceleration"))
        if num.truthy(inputs.get("angularDeceleration"))
        else acceleration
    )
    ta = positive(qv(inputs, "accelerationTime", "time"), "accelerationTime", True)
    tc = positive(qv(inputs, "constantTime", "time"), "constantTime", True)
    td = positive(qv(inputs, "decelerationTime", "time"), "decelerationTime", True)
    tw = positive(qv(inputs, "dwellTime", "time"), "dwellTime", True)
    acceleration_inertial_torque = total_inertia * acceleration
    deceleration_inertial_torque = total_inertia * deceleration
    acceleration_torque = load + acceleration_inertial_torque
    constant_torque = load
    deceleration_torque = load - deceleration_inertial_torque
    total_time = positive(ta + tc + td + tw, "total cycle time")
    rms_numerator = (
        num.pow(acceleration_torque, 2) * ta
        + num.pow(constant_torque, 2) * tc
        + num.pow(deceleration_torque, 2) * td
        + num.pow(holding, 2) * tw
    )
    rms_torque = num.sqrt(rms_numerator / total_time)
    peak_torque = num.nan_max(
        *[
            abs(torque)
            for torque, duration in [
                [acceleration_torque, ta],
                [constant_torque, tc],
                [deceleration_torque, td],
                [holding, tw],
            ]
            if duration > 0
        ]
    )
    return {
        "outputs": {
            "accelerationInertialTorque": q("torque", acceleration_inertial_torque, "N·m"),
            "decelerationInertialTorque": q("torque", deceleration_inertial_torque, "N·m"),
            "accelerationTorque": q("torque", acceleration_torque, "N·m"),
            "constantTorque": q("torque", constant_torque, "N·m"),
            "decelerationTorque": q("torque", deceleration_torque, "N·m"),
            "holdingTorque": q("torque", holding, "N·m"),
            "peakTorque": q("torque", peak_torque, "N·m"),
            "rmsTorque": q("torque", rms_torque, "N·m"),
        },
        "calculation": {
            "numericExpression": (
                f"T_acc = {_n(load)} + ({_n(external_inertia)}+{_n(motor_inertia)})×{_n(acceleration)}"
                f" = {_n(acceleration_torque)} N·m; T_dec = {_n(load)} - ({_n(external_inertia)}"
                f"+{_n(motor_inertia)})×{_n(deceleration)} = {_n(deceleration_torque)} N·m;"
                f" T_rms = √({_n(rms_numerator)}/{_n(total_time)}) = {_n(rms_torque)} N·m"
            ),
            "steps": [
                {
                    "label": "total inertia",
                    "expression": "J_T = J_external + J_motor",
                    "value": total_inertia,
                    "unit": "kg·m²",
                },  # noqa: E501
                {
                    "label": "acceleration inertial torque",
                    "expression": "T_ia = J_T alpha_a",
                    "value": acceleration_inertial_torque,
                    "unit": "N·m",
                },  # noqa: E501
                {
                    "label": "deceleration inertial torque",
                    "expression": "T_id = J_T alpha_d",
                    "value": deceleration_inertial_torque,
                    "unit": "N·m",
                },  # noqa: E501
                {
                    "label": "acceleration torque",
                    "expression": "T_a = T_L + T_ia",
                    "value": acceleration_torque,
                    "unit": "N·m",
                },  # noqa: E501
                {
                    "label": "constant torque",
                    "expression": "T_c = T_L",
                    "value": constant_torque,
                    "unit": "N·m",
                },
                {
                    "label": "deceleration torque",
                    "expression": "T_d = T_L - T_id",
                    "value": deceleration_torque,
                    "unit": "N·m",
                },  # noqa: E501
                {
                    "label": "RMS torque",
                    "expression": "sqrt(sum(T_i^2 t_i)/sum(t_i))",
                    "value": rms_torque,
                    "unit": "N·m",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "servo.torque-profile.v2",
        "title": "서보 구간별 피크·실효 토크",
        "titleEn": "Servo peak and RMS torque by segment",
        "domain": "서보 모터",
        "summary": "저항 부하 토크와 전체 관성의 가속·감속 토크를 분리해 구간별 토크와 RMS 토크를 계산합니다.",
        "latex": r"T_a=T_L+J_T\alpha_a,\quad T_c=T_L,\quad T_d=T_L-J_T\alpha_d,\quad T_{\mathrm{rms}}=\sqrt{\frac{T_a^2t_a+T_c^2t_c+T_d^2t_d+T_h^2t_h}{t_a+t_c+t_d+t_h}}",  # noqa: E501
        "sourceIds": ["SRC-MOTOR-01", "SRC-MOTOR-02", "SRC-DRIVE-01"],
        "assumptions": [
            "각 구간의 토크는 일정한 값으로 근사합니다.",
            "loadTorque에는 관성 가속 성분이 포함되지 않습니다.",
            "angularAcceleration과 angularDeceleration은 크기로 사용하며 입력 부호는 운동 방향을 지정하지 않습니다.",
            "externalInertia와 motorInertia는 0 이상이며 전체 주기 시간은 0보다 커야 합니다.",
            "피크 토크는 지속 시간이 0보다 큰 실제 구간에서만 계산합니다.",
            "최종 선정에서는 제공된 토크-속도 곡선과 듀티 제한을 별도 검증합니다.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "loadTorque": quantity_descriptor("torque", "N·m"),
            "holdingTorque": quantity_descriptor(
                "torque", "N·m", {"required": False, "default": literal_default(0)}
            ),
            "externalInertia": quantity_descriptor("inertia", "kg·m²"),
            "motorInertia": quantity_descriptor("inertia", "kg·m²"),
            "angularAcceleration": quantity_descriptor("angularAcceleration", "rad/s²"),
            "angularDeceleration": quantity_descriptor(
                "angularAcceleration",
                "rad/s²",
                {
                    "required": False,
                    "default": copy_default("angularAcceleration"),
                },
            ),
            "accelerationTime": quantity_descriptor("time", "s"),
            "constantTime": quantity_descriptor("time", "s"),
            "decelerationTime": quantity_descriptor("time", "s"),
            "dwellTime": quantity_descriptor("time", "s"),
        },
        "outputs": {
            "accelerationInertialTorque": quantity_descriptor("torque", "N·m"),
            "decelerationInertialTorque": quantity_descriptor("torque", "N·m"),
            "accelerationTorque": quantity_descriptor("torque", "N·m"),
            "constantTorque": quantity_descriptor("torque", "N·m"),
            "decelerationTorque": quantity_descriptor("torque", "N·m"),
            "holdingTorque": quantity_descriptor("torque", "N·m"),
            "peakTorque": quantity_descriptor("torque", "N·m"),
            "rmsTorque": quantity_descriptor("torque", "N·m"),
        },
        "calculate": _calculate_torque_profile,
    }
)


def _calculate_current_from_torque(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    torque = qv(inputs, "torque", "torque")
    constant = positive(qv(inputs, "torqueConstant", "torqueConstant"), "torqueConstant")
    return {"outputs": {"current": q("current", num.div(torque, constant), "A")}}


register_formula(
    {
        "id": "servo.current-from-torque.v1",
        "title": "토크 상수 기반 모터 전류",
        "titleEn": "Motor current from torque constant",
        "domain": "서보 드라이버",
        "latex": r"I = \frac{T}{K_t}",
        "sourceIds": ["SRC-MOTOR-03", "SRC-DRIVE-03"],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "torque": quantity_descriptor("torque", "N·m"),
            "torqueConstant": quantity_descriptor("torqueConstant", "N·m/A"),
        },
        "outputs": {"current": quantity_descriptor("current", "A")},
        "calculate": _calculate_current_from_torque,
    }
)


def _calculate_electrical_voltage(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    current = qv(inputs, "current", "current")
    resistance = qv(inputs, "resistance", "resistance")
    inductance = qv(inputs, "inductance", "inductance")
    raw_derivative = inputs.get("currentDerivative")
    derivative = raw_derivative.get("value") if isinstance(raw_derivative, dict) else None
    if derivative is None:
        derivative = raw_derivative
    if derivative is None:
        derivative = 0
    current_derivative = num.as_number(derivative)
    back_emf = qv(inputs, "backEmfConstant", "backEmfConstant")
    speed = qv(inputs, "angularSpeed", "angularSpeed")
    return {
        "outputs": {
            "requiredVoltage": q(
                "voltage",
                current * resistance + inductance * current_derivative + back_emf * speed,
                "V",
            ),
        },
    }


register_formula(
    {
        "id": "servo.electrical-voltage.v1",
        "title": "모터 권선 등가 전압",
        "titleEn": "Motor winding equivalent voltage",
        "domain": "서보 드라이버",
        "latex": r"V = IR + L\frac{dI}{dt} + K_e\omega",
        "sourceIds": ["SRC-MOTOR-03", "SRC-DRIVE-04"],
        "assumptions": [
            "단순 등가 권선 모델입니다.",
            "AC 서보의 실제 전압 검증은 제공된 드라이브 모델을 우선합니다.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "current": quantity_descriptor("current", "A"),
            "resistance": quantity_descriptor("resistance", "Ω"),
            "inductance": quantity_descriptor("inductance", "H"),
            "currentDerivative": number_descriptor(
                {"required": False, "default": literal_default(0)}
            ),
            "backEmfConstant": quantity_descriptor("backEmfConstant", "V·s/rad"),
            "angularSpeed": quantity_descriptor("angularSpeed", "rad/s"),
        },
        "outputs": {"requiredVoltage": quantity_descriptor("voltage", "V")},
        "calculate": _calculate_electrical_voltage,
    }
)


def _calculate_regeneration_energy(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    inertia = positive(qv(inputs, "totalInertia", "inertia"), "totalInertia", True)
    initial = abs(qv(inputs, "initialAngularSpeed", "angularSpeed"))
    final = abs(qv(inputs, "finalAngularSpeed", "angularSpeed"))
    mass = positive(qv(inputs, "movingMass", "mass"), "movingMass", True)
    vertical_displacement = qv(inputs, "verticalDisplacement", "length")
    efficiency = qv(inputs, "recoveryEfficiency", "ratio")
    if efficiency < 0 or efficiency > 1:
        raise num.InputRangeError("recoveryEfficiency는 0 이상 1 이하여야 합니다.")
    rotational_energy_released = 0.5 * inertia * (num.pow(initial, 2) - num.pow(final, 2))
    gravitational_energy_released = -mass * G0 * vertical_displacement
    mechanical_energy_released = rotational_energy_released + gravitational_energy_released
    regenerative_energy = num.nan_max(0, mechanical_energy_released) * efficiency
    return {
        "outputs": {
            "rotationalEnergyReleased": q("energy", rotational_energy_released, "J"),
            "gravitationalEnergyReleased": q("energy", gravitational_energy_released, "J"),
            "mechanicalEnergyReleased": q("energy", mechanical_energy_released, "J"),
            "regenerativeEnergy": q("energy", regenerative_energy, "J"),
        },
        "calculation": {
            "numericExpression": (
                f"E_regen = max(0, 0.5×{_n(inertia)}×({_n(initial)}²-{_n(final)}²) - {_n(mass)}×{_n(G0)}"
                f"×{_n(vertical_displacement)})×{_n(efficiency)} = {_n(regenerative_energy)} J"
            ),
            "steps": [
                {
                    "label": "rotational energy released",
                    "expression": "0.5 J (omega_i^2 - omega_f^2)",
                    "value": rotational_energy_released,
                    "unit": "J",
                },  # noqa: E501
                {
                    "label": "gravitational energy released",
                    "expression": "-m g delta_h",
                    "value": gravitational_energy_released,
                    "unit": "J",
                },  # noqa: E501
                {
                    "label": "mechanical energy released",
                    "expression": "E_rot + E_gravity",
                    "value": mechanical_energy_released,
                    "unit": "J",
                },  # noqa: E501
                {
                    "label": "recoverable energy",
                    "expression": "max(0,E_removed) eta_r",
                    "value": regenerative_energy,
                    "unit": "J",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "servo.regeneration-energy.v2",
        "title": "감속·수직 이동 회생 가능 에너지",
        "titleEn": "Recoverable regenerative energy from deceleration and vertical motion",
        "domain": "서보 드라이버",
        "summary": "회전 운동에너지 감소와 부호가 있는 중력 위치에너지 변화를 합산합니다.",
        "latex": r"E_{\mathrm{removed}}=\frac12J(\omega_i^2-\omega_f^2)-mg\Delta h,\quad E_{\mathrm{regen}}=\max(0,E_{\mathrm{removed}})\eta_r",
        "sourceIds": ["SRC-DRIVE-01", "SRC-DRIVE-02"],
        "assumptions": [
            "verticalDisplacement는 종료 높이에서 시작 높이를 뺀 값입니다.",
            "하강은 음수이고 상승은 양수입니다.",
            "DC 버스, 저항기, 공유 버스의 실제 허용 에너지는 제공된 자료로 별도 검증합니다.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "totalInertia": quantity_descriptor("inertia", "kg·m²"),
            "initialAngularSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "finalAngularSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "movingMass": quantity_descriptor("mass", "kg"),
            "verticalDisplacement": quantity_descriptor("length", "m"),
            "recoveryEfficiency": quantity_descriptor("ratio", "1"),
        },
        "outputs": {
            "rotationalEnergyReleased": quantity_descriptor("energy", "J"),
            "gravitationalEnergyReleased": quantity_descriptor("energy", "J"),
            "mechanicalEnergyReleased": quantity_descriptor("energy", "J"),
            "regenerativeEnergy": quantity_descriptor("energy", "J"),
        },
        "calculate": _calculate_regeneration_energy,
    }
)


def _calculate_brake_holding_torque(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    mass = positive(qv(inputs, "mass", "mass"), "mass", True)
    override_mass = (
        positive(qv(inputs, "holdingMass", "mass"), "holdingMass", True)
        if num.truthy(inputs.get("holdingMass"))
        else 0
    )
    effective_mass = override_mass if override_mass > 0 else mass
    travel = positive(qv(inputs, "travelPerRevolution", "length"), "travelPerRevolution")
    ratio = positive(qv(inputs, "gearRatio", "ratio"), "gearRatio")
    efficiency = positive(qv(inputs, "efficiency", "ratio"), "efficiency")
    if efficiency > 1:
        raise num.InputRangeError("efficiency는 1 이하여야 합니다.")
    safety = positive(qv(inputs, "safetyFactor", "ratio"), "safetyFactor")
    if safety < 1:
        raise num.InputRangeError("safetyFactor는 1 이상이어야 합니다.")
    guide_resistance = (
        positive(qv(inputs, "guideResistance", "force"), "guideResistance", True)
        if num.truthy(inputs.get("guideResistance"))
        else 0
    )
    incline = qv(inputs, "incline", "angle") if num.truthy(inputs.get("incline")) else math.pi / 2
    gravity_force = effective_mass * G0 * abs(num.sin(incline))
    net_holding_force = num.nan_max(0, gravity_force - guide_resistance)
    required_brake_torque = (
        num.div(net_holding_force * travel, 2 * math.pi * ratio * efficiency) * safety
    )
    return {
        "outputs": {
            "requiredBrakeTorque": q("torque", required_brake_torque, "N·m"),
            "netHoldingForce": q("force", net_holding_force, "N"),
            "holdingMass": q("mass", effective_mass, "kg"),
        },
        "calculation": {
            "numericExpression": (
                f"T_b = max(0, {_n(gravity_force)} - {_n(guide_resistance)})×{_n(travel)}"
                f"/(2π×{_n(ratio)}×{_n(efficiency)})×{_n(safety)} = {_n(required_brake_torque)} N·m"
            ),
            "steps": [
                {
                    "label": "holding mass",
                    "expression": "m_hold (override or moving mass)",
                    "value": effective_mass,
                    "unit": "kg",
                },  # noqa: E501
                {
                    "label": "gravity force component",
                    "expression": "m g |sin(theta)|",
                    "value": gravity_force,
                    "unit": "N",
                },  # noqa: E501
                {
                    "label": "net holding force",
                    "expression": "max(0, m g |sin(theta)| - f)",
                    "value": net_holding_force,
                    "unit": "N",
                },  # noqa: E501
                {
                    "label": "required holding torque",
                    "expression": "max(0, m g |sin(theta)| - f) P_h S / (2 pi i eta)",
                    "value": required_brake_torque,
                    "unit": "N·m",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "servo.brake-holding-torque.v1",
        "title": "수직축 브레이크·정지 유지 토크",
        "titleEn": "Vertical axis brake and holding torque",
        "domain": "서보 모터",
        "summary": "수직축을 정지 상태로 유지하는 데 필요한 축 토크를 계산합니다. 안내면 저항을 입력하면 제공된(예시) 정지 유지 토크식 Ts=(mg−f)Ph/(2πη)와 같은 형태가 됩니다.",  # noqa: E501
        "latex": r"T_b = \frac{\max(0,mg|\sin\theta|-f)P_h}{2\pi i\eta}S",
        "sourceIds": ["SRC-MOTOR-05", "SRC-DRIVE-01", "SRC-BALLSCREW-03"],
        "assumptions": [
            "브레이크는 정지 유지용입니다. 동적 제동 능력은 별도 검증합니다.",
            "guideResistance(f)는 정지 상태에서 확실히 인정할 수 있는 안내면 저항입니다. 기본값 0 은 저항 크레딧을 인정하지 않는 보수적 설정입니다.",  # noqa: E501
            "예시 선정예(수직 반송장치, 정지 유지 토크 Ts=658 N·mm)는 f 를 빼고 S=1 로 계산합니다. 같은 입력을 주면 엔진도 동일한 값을 냅니다.",  # noqa: E501
            "mg·|sinθ| − f 가 음수면 명시된 저항을 인정하는 이 모델에서 순 유지력은 0 으로 처리합니다.",
            "incline(θ)은 선택 입력이며 기본값 90°(수직축)입니다. 기본값에서 sinθ=1 이므로 기존 동작과 완전히 같습니다. 수평축(0°)에서는 유지 토크가 0 이 됩니다.",  # noqa: E501
            "holdingMass 는 정지 상태에서 실제로 걸리는 질량입니다(예: 워크를 내려놓아 테이블 질량만 남는 조건). 0 이거나 지정하지 않으면 mass 를 사용합니다. 예시 수직 선정예는 워크 질량 m2=0 인 40 kg 조건으로 Ts 를 계산합니다.",  # noqa: E501
            "η는 정방향 효율이며 분모에 두는 이 값은 역구동 토크를 직접 계산한 값이 아니라 보수적 추정입니다. 실제 역구동에는 제조사의 역효율과 기어 전달 조건이 필요합니다.",  # noqa: E501
            "이 식은 중력과 명시된 안내 저항만 다룹니다. 외력, 정지 후 하중 변화, 충격, 브레이크의 실제 장착 축·마모·동작 조건과 비상 제동은 별도 검토합니다.",  # noqa: E501
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "mass": quantity_descriptor("mass", "kg"),
            "travelPerRevolution": quantity_descriptor("length", "m"),
            "gearRatio": quantity_descriptor("ratio", "1"),
            "efficiency": quantity_descriptor("ratio", "1"),
            "safetyFactor": quantity_descriptor("ratio", "1"),
            "guideResistance": quantity_descriptor(
                "force", "N", {"required": False, "default": literal_default(0)}
            ),
            "incline": quantity_descriptor(
                "angle", "rad", {"required": False, "default": literal_default(math.pi / 2)}
            ),
            "holdingMass": quantity_descriptor(
                "mass", "kg", {"required": False, "default": copy_default("mass")}
            ),
        },
        "outputs": {
            "requiredBrakeTorque": quantity_descriptor("torque", "N·m"),
            "netHoldingForce": quantity_descriptor("force", "N"),
            "holdingMass": quantity_descriptor("mass", "kg"),
        },
        "calculate": _calculate_brake_holding_torque,
    }
)

CYCLE_MODES = {"one-way", "round-trip"}
CYCLE_MODE_VALUES = ["one-way", "round-trip"]


def _calculate_cycle_rms_torque(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    cycle_mode = text(inputs, "cycleMode", "one-way")
    if cycle_mode not in CYCLE_MODES:
        raise num.InputRangeError(f"지원하지 않는 사이클 방식입니다: {cycle_mode}")
    round_trip = cycle_mode == "round-trip"
    ta = positive(qv(inputs, "accelerationTime", "time"), "accelerationTime", True)
    tc = positive(qv(inputs, "constantTime", "time"), "constantTime", True)
    td = positive(qv(inputs, "decelerationTime", "time"), "decelerationTime", True)
    tw = positive(qv(inputs, "dwellTime", "time"), "dwellTime", True)
    holding_torque = (
        qv(inputs, "holdingTorque", "torque") if num.truthy(inputs.get("holdingTorque")) else 0
    )

    def return_torque(name: str) -> float:
        if inputs.get(name) is None:
            raise num.InputTypeError(
                f"cycleMode='round-trip'에는 복로 구간 토크 {name}가 필요합니다."
            )
        return qv(inputs, name, "torque")

    segments = [
        {
            "label": "forward-acceleration",
            "torque": qv(inputs, "forwardAccelerationTorque", "torque"),
            "time": ta,
        },
        {
            "label": "forward-constant",
            "torque": qv(inputs, "forwardConstantTorque", "torque"),
            "time": tc,
        },
        {
            "label": "forward-deceleration",
            "torque": qv(inputs, "forwardDecelerationTorque", "torque"),
            "time": td,
        },
    ]
    if round_trip:
        segments.extend(
            [
                {
                    "label": "return-acceleration",
                    "torque": return_torque("returnAccelerationTorque"),
                    "time": ta,
                },
                {
                    "label": "return-constant",
                    "torque": return_torque("returnConstantTorque"),
                    "time": tc,
                },
                {
                    "label": "return-deceleration",
                    "torque": return_torque("returnDecelerationTorque"),
                    "time": td,
                },
            ]
        )
    segments.append({"label": "dwell", "torque": holding_torque, "time": tw})

    time_sum = 0
    for segment in segments:
        time_sum = time_sum + segment["time"]
    cycle_time = positive(time_sum, "total cycle time")
    motion_time = cycle_time - tw
    numerator = 0
    for segment in segments:
        numerator = numerator + num.pow(segment["torque"], 2) * segment["time"]
    rms_torque = num.sqrt(numerator / cycle_time)
    peak_torque = num.nan_max(
        *[abs(segment["torque"]) for segment in segments if segment["time"] > 0]
    )
    return {
        "outputs": {
            "cycleRmsTorque": q("torque", rms_torque, "N·m"),
            "cyclePeakTorque": q("torque", peak_torque, "N·m"),
            "cycleTime": q("time", cycle_time, "s"),
            "motionTime": q("time", motion_time, "s"),
            "dutyRatio": q("ratio", motion_time / cycle_time if cycle_time > 0 else 0, "1"),
            "segmentCount": number_value(len(segments)),
            "segmentTable": object_value(
                [
                    {
                        "label": segment["label"],
                        "torqueNmm": segment["torque"] * 1000,
                        "timeS": segment["time"],
                    }
                    for segment in segments
                ]
            ),
        },
        "calculation": {
            "numericExpression": (
                f"T_rms = √({_n(numerator)}/{_n(cycle_time)}) = {_n(rms_torque)} N·m"
                f" ({_n(len(segments))} segments, mode={cycle_mode})"
            ),
            "steps": [
                {
                    "label": "cycle time",
                    "expression": "sum(t_i) over the complete cycle",
                    "value": cycle_time,
                    "unit": "s",
                },  # noqa: E501
                {
                    "label": "squared-torque time integral",
                    "expression": "sum(T_i^2 t_i)",
                    "value": numerator,
                    "unit": "N²·m²·s",
                },  # noqa: E501
                {
                    "label": "cycle rms torque",
                    "expression": "sqrt(sum(T_i^2 t_i) / sum(t_i))",
                    "value": rms_torque * 1000,
                    "unit": "N·mm",
                },  # noqa: E501
                {
                    "label": "cycle peak torque",
                    "expression": "max(abs(T_i))",
                    "value": peak_torque * 1000,
                    "unit": "N·mm",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "servo.cycle-rms-torque.v1",
        "title": "왕복 사이클 실효(RMS) 토크",
        "titleEn": "Reciprocating cycle effective (RMS) torque",
        "domain": "서보 모터",
        "summary": "왕로 3구간, 복로 3구간, 정지 구간을 하나의 사이클로 묶어 제곱-시간 가중 실효 토크와 피크 토크를 계산합니다. 편도 모드에서는 복로 구간을 제외해 기존 servo.torque-profile.v2 와 같은 4구간 결과를 냅니다.",  # noqa: E501
        "latex": r"T_{\mathrm{rms}}=\sqrt{\frac{\sum_i T_i^2 t_i}{\sum_i t_i}},\quad i \in \{\text{왕로 3구간},\ \text{복로 3구간},\ \text{정지}\}",  # noqa: E501
        "sourceIds": ["SRC-MOTOR-01", "SRC-MOTOR-02", "SRC-BALLSCREW-01"],
        "assumptions": [
            "각 구간의 토크는 그 구간에서 일정한 값으로 근사합니다.",
            "cycleMode='round-trip' 이면 복로(하강·복귀) 3구간을 포함해 7구간(왕로 3 + 복로 3 + 정지 1)으로 계산합니다. 예시 수직 반송장치 선정예의 실효토크 산출 구간 구성과 같습니다. 복로 3구간 토크는 0으로 가정하지 않으므로 이 모드에서는 모두 입력해야 하며, 실제로 0이면 0을 명시합니다.",  # noqa: E501
            "cycleMode='one-way' 이면 복로 구간을 제외하고 왕로 3구간 + 정지 1구간만 사용합니다(기존 동작).",
            "dwellTime 은 1 사이클 전체의 정지 시간 합입니다. 양단 정지처럼 정지가 2회면 motion.duty-cycle-plan.v1 이 dwellTime×dwellCount 로 합산한 값을 넣습니다.",  # noqa: E501
            "holdingTorque는 정지 중 모터가 실제로 내는 토크이며 기계 브레이크의 정격 토크와 다릅니다. 독립 브레이크가 하중을 유지하고 모터가 무여자되면 모터의 holdingTorque는 0입니다.",  # noqa: E501
            "복로 구간 토크의 부호는 그대로 제곱되므로 왕로·복로 구간 라벨의 가·감속 대응 관계가 바뀌어도 결과는 같습니다.",
            "전체 주기는 0초보다 커야 하며 피크는 시간이 0보다 큰 실제 구간에서만 계산합니다.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "cycleMode": text_descriptor(
                {
                    "required": False,
                    "default": literal_default("one-way"),
                    "allowedValues": CYCLE_MODE_VALUES,
                }
            ),  # noqa: E501
            "forwardAccelerationTorque": quantity_descriptor("torque", "N·m"),
            "forwardConstantTorque": quantity_descriptor("torque", "N·m"),
            "forwardDecelerationTorque": quantity_descriptor("torque", "N·m"),
            "returnAccelerationTorque": quantity_descriptor(
                "torque",
                "N·m",
                {"required": False, "when": {"equals": ["cycleMode", "round-trip"]}},
            ),
            "returnConstantTorque": quantity_descriptor(
                "torque",
                "N·m",
                {"required": False, "when": {"equals": ["cycleMode", "round-trip"]}},
            ),
            "returnDecelerationTorque": quantity_descriptor(
                "torque",
                "N·m",
                {"required": False, "when": {"equals": ["cycleMode", "round-trip"]}},
            ),
            "holdingTorque": quantity_descriptor(
                "torque", "N·m", {"required": False, "default": literal_default(0)}
            ),
            "accelerationTime": quantity_descriptor("time", "s"),
            "constantTime": quantity_descriptor("time", "s"),
            "decelerationTime": quantity_descriptor("time", "s"),
            "dwellTime": quantity_descriptor("time", "s"),
        },
        "outputs": {
            "cycleRmsTorque": quantity_descriptor("torque", "N·m"),
            "cyclePeakTorque": quantity_descriptor("torque", "N·m"),
            "cycleTime": quantity_descriptor("time", "s"),
            "motionTime": quantity_descriptor("time", "s"),
            "dutyRatio": quantity_descriptor("ratio", "1"),
            "segmentCount": number_descriptor(),
            "segmentTable": object_descriptor({"shape": TORQUE_SEGMENT_TABLE_SHAPE}),
        },
        "calculate": _calculate_cycle_rms_torque,
    }
)
