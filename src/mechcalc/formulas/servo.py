"""Servo torque, current, voltage, regeneration and brake checks."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import number_value, object_value, text_value
from .helpers import G0, positive, q, qv, register_formula, text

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
    # Segment times are needed only for the RMS torque; without them every segment counts
    # for the peak. A time of 0 drops its segment from the peak.
    times = {
        name: positive(qv(inputs, name, "time"), name, True)
        for name in SEGMENT_TIMES
        if inputs.get(name) is not None
    }
    acceleration_inertial_torque = total_inertia * acceleration
    deceleration_inertial_torque = total_inertia * deceleration
    acceleration_torque = load + acceleration_inertial_torque
    constant_torque = load
    deceleration_torque = load - deceleration_inertial_torque
    segments = [
        [acceleration_torque, "accelerationTime"],
        [constant_torque, "constantTime"],
        [deceleration_torque, "decelerationTime"],
        [holding, "dwellTime"],
    ]
    peak_torque = num.nan_max(
        *[abs(torque) for torque, name in segments if times.get(name, math.inf) > 0]
    )
    outputs = {
        "accelerationInertialTorque": q("torque", acceleration_inertial_torque, "N·m"),
        "decelerationInertialTorque": q("torque", deceleration_inertial_torque, "N·m"),
        "accelerationTorque": q("torque", acceleration_torque, "N·m"),
        "constantTorque": q("torque", constant_torque, "N·m"),
        "decelerationTorque": q("torque", deceleration_torque, "N·m"),
        "holdingTorque": q("torque", holding, "N·m"),
        "peakTorque": q("torque", peak_torque, "N·m"),
    }
    expression = (
        f"T_acc = {_n(load)} + ({_n(external_inertia)}+{_n(motor_inertia)})×{_n(acceleration)}"
        f" = {_n(acceleration_torque)} N·m; T_dec = {_n(load)} - ({_n(external_inertia)}"
        f"+{_n(motor_inertia)})×{_n(deceleration)} = {_n(deceleration_torque)} N·m"
    )
    rms_steps = []
    if len(times) == len(SEGMENT_TIMES):
        ta, tc, td, tw = (times[name] for name in SEGMENT_TIMES)
        total_time = positive(ta + tc + td + tw, "total cycle time")
        rms_numerator = (
            num.pow(acceleration_torque, 2) * ta
            + num.pow(constant_torque, 2) * tc
            + num.pow(deceleration_torque, 2) * td
            + num.pow(holding, 2) * tw
        )
        rms_torque = num.sqrt(rms_numerator / total_time)
        outputs["rmsTorque"] = q("torque", rms_torque, "N·m")
        expression += f"; T_rms = √({_n(rms_numerator)}/{_n(total_time)}) = {_n(rms_torque)} N·m"
        rms_steps.append(
            {
                "label": "RMS torque",
                "expression": "sqrt(sum(T_i^2 t_i)/sum(t_i))",
                "value": rms_torque,
                "unit": "N·m",
            }
        )
    elif times:
        missing = ", ".join(name for name in SEGMENT_TIMES if name not in times)
        raise num.InputRangeError(
            f"The RMS torque needs all four segment times (missing: {missing}). Give all four, "
            "or none for the segment and peak torques only."
        )
    return {
        "outputs": outputs,
        "calculation": {
            "numericExpression": expression,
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
                *rms_steps,
            ],
        },
    }


SEGMENT_TIMES = ("accelerationTime", "constantTime", "decelerationTime", "dwellTime")


register_formula(
    {
        "id": "servo.torque-profile.v2",
        "title": "서보 구간별 피크·실효 토크",
        "titleEn": "Servo peak and RMS torque by segment",
        "domain": "서보 모터",
        "summary": "Separates the resisting load torque from the acceleration and deceleration torque of the total inertia and calculates the torque for each segment and the RMS torque.",
        "latex": r"T_a=T_L+J_T\alpha_a,\quad T_c=T_L,\quad T_d=T_L-J_T\alpha_d,\quad T_{\mathrm{rms}}=\sqrt{\frac{T_a^2t_a+T_c^2t_c+T_d^2t_d+T_h^2t_h}{t_a+t_c+t_d+t_h}}",  # noqa: E501
        "sourceIds": ["SRC-MOTOR-01", "SRC-MOTOR-02", "SRC-DRIVE-01"],
        "assumptions": [
            "The torque in each segment is approximated as constant.",
            "loadTorque does not include the inertial acceleration component.",
            "angularAcceleration and angularDeceleration are used as magnitudes; the sign of the input does not set the direction of motion.",
            "externalInertia and motorInertia are at least 0, and the total cycle time must be greater than 0.",
            "Peak torque is calculated only over actual segments with a duration greater than zero.",
            "In final selection, the supplied torque-speed curve and duty limits are verified separately.",
            "The four segment times are optional and needed only for rmsTorque: without them the segment torques and the peak torque over every segment are given and rmsTorque is left out; a partial set is refused.",  # noqa: E501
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
            "accelerationTime": quantity_descriptor("time", "s", {"required": False}),
            "constantTime": quantity_descriptor("time", "s", {"required": False}),
            "decelerationTime": quantity_descriptor("time", "s", {"required": False}),
            "dwellTime": quantity_descriptor("time", "s", {"required": False}),
        },
        "outputs": {
            "accelerationInertialTorque": quantity_descriptor("torque", "N·m"),
            "decelerationInertialTorque": quantity_descriptor("torque", "N·m"),
            "accelerationTorque": quantity_descriptor("torque", "N·m"),
            "constantTorque": quantity_descriptor("torque", "N·m"),
            "decelerationTorque": quantity_descriptor("torque", "N·m"),
            "holdingTorque": quantity_descriptor("torque", "N·m"),
            "peakTorque": quantity_descriptor("torque", "N·m"),
            "rmsTorque": quantity_descriptor("torque", "N·m", {"required": False}),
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
            "Simple equivalent winding model.",
            "For actual voltage verification of AC servos, the supplied drive model takes precedence.",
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
    final = (
        abs(qv(inputs, "finalAngularSpeed", "angularSpeed"))
        if inputs.get("finalAngularSpeed") is not None
        else 0.0
    )
    vertical_displacement = (
        qv(inputs, "verticalDisplacement", "length")
        if inputs.get("verticalDisplacement") is not None
        else 0.0
    )
    if inputs.get("movingMass") is not None:
        mass = positive(qv(inputs, "movingMass", "mass"), "movingMass", True)
    elif vertical_displacement != 0:
        raise num.InputRangeError(
            "movingMass is needed with a non-zero verticalDisplacement (the weight lowered or raised)."
        )
    else:
        mass = 0.0
    # Without the recovery efficiency the mechanical energy released is the answer.
    has_efficiency = inputs.get("recoveryEfficiency") is not None
    efficiency = qv(inputs, "recoveryEfficiency", "ratio") if has_efficiency else 1.0
    if efficiency < 0 or efficiency > 1:
        raise num.InputRangeError("recoveryEfficiency must be between 0 and 1.")
    rotational_energy_released = 0.5 * inertia * (num.pow(initial, 2) - num.pow(final, 2))
    gravitational_energy_released = -mass * G0 * vertical_displacement + 0.0
    mechanical_energy_released = rotational_energy_released + gravitational_energy_released
    regenerative_energy = num.nan_max(0, mechanical_energy_released) * efficiency
    outputs = {
        "rotationalEnergyReleased": q("energy", rotational_energy_released, "J"),
        "gravitationalEnergyReleased": q("energy", gravitational_energy_released, "J"),
        "mechanicalEnergyReleased": q("energy", mechanical_energy_released, "J"),
    }
    if has_efficiency:
        outputs["regenerativeEnergy"] = q("energy", regenerative_energy, "J")
        expression = (
            f"E_regen = max(0, 0.5×{_n(inertia)}×({_n(initial)}²-{_n(final)}²) - {_n(mass)}×{_n(G0)}"
            f"×{_n(vertical_displacement)})×{_n(efficiency)} = {_n(regenerative_energy)} J"
        )
    else:
        expression = (
            f"E_removed = 0.5×{_n(inertia)}×({_n(initial)}²-{_n(final)}²) - {_n(mass)}×{_n(G0)}"
            f"×{_n(vertical_displacement)} = {_n(mechanical_energy_released)} J"
        )
    recoverable_step = (
        [
            {
                "label": "recoverable energy",
                "expression": "max(0,E_removed) eta_r",
                "value": regenerative_energy,
                "unit": "J",
            }
        ]
        if has_efficiency
        else []
    )
    return {
        "outputs": outputs,
        "calculation": {
            "numericExpression": expression,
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
                *recoverable_step,
            ],
        },
    }


register_formula(
    {
        "id": "servo.regeneration-energy.v2",
        "title": "감속·수직 이동 회생 가능 에너지",
        "titleEn": "Recoverable regenerative energy from deceleration and vertical motion",
        "domain": "서보 드라이버",
        "summary": "Sums the decrease in rotational kinetic energy and the signed change in gravitational potential energy.",
        "latex": r"E_{\mathrm{removed}}=\frac12J(\omega_i^2-\omega_f^2)-mg\Delta h,\quad E_{\mathrm{regen}}=\max(0,E_{\mathrm{removed}})\eta_r",
        "sourceIds": ["SRC-DRIVE-01", "SRC-DRIVE-02"],
        "assumptions": [
            "verticalDisplacement is the end height minus the start height.",
            "Descent is negative and ascent is positive.",
            "verticalDisplacement defaults to 0 (a horizontal or rotary axis); movingMass is needed only when it is not 0.",
            "The actual allowable energy of the DC bus, resistor and shared bus is verified separately using the supplied data.",
            "finalAngularSpeed defaults to 0, a deceleration to standstill.",
            "recoveryEfficiency is optional: without it the rotational, gravitational and mechanical energy released are given, and regenerativeEnergy, which needs the efficiency, is left out.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "totalInertia": quantity_descriptor("inertia", "kg·m²"),
            "initialAngularSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "finalAngularSpeed": quantity_descriptor(
                "angularSpeed", "rad/s", {"required": False, "default": literal_default(0)}
            ),
            "movingMass": quantity_descriptor("mass", "kg", {"required": False}),
            "verticalDisplacement": quantity_descriptor(
                "length", "m", {"required": False, "default": literal_default(0)}
            ),
            "recoveryEfficiency": quantity_descriptor("ratio", "1", {"required": False}),
        },
        "outputs": {
            "rotationalEnergyReleased": quantity_descriptor("energy", "J"),
            "gravitationalEnergyReleased": quantity_descriptor("energy", "J"),
            "mechanicalEnergyReleased": quantity_descriptor("energy", "J"),
            "regenerativeEnergy": quantity_descriptor("energy", "J", {"required": False}),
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
        raise num.InputRangeError("efficiency must be at most 1.")
    safety = positive(qv(inputs, "safetyFactor", "ratio"), "safetyFactor")
    if safety < 1:
        raise num.InputRangeError("safetyFactor must be at least 1.")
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
    outputs: dict[str, Any] = {
        "requiredBrakeTorque": q("torque", required_brake_torque, "N·m"),
        "netHoldingForce": q("force", net_holding_force, "N"),
        "holdingMass": q("mass", effective_mass, "kg"),
    }
    if inputs.get("candidateBrakeTorque") is not None:
        # 'Is this brake enough?': its rated torque over the required holding torque.
        rated = positive(qv(inputs, "candidateBrakeTorque", "torque"), "candidateBrakeTorque")
        ratio = math.inf if required_brake_torque == 0 else rated / required_brake_torque
        outputs["candidateTorqueRatio"] = q("ratio", ratio, "1")
        outputs["candidateVerdict"] = text_value(
            "sufficient" if ratio >= 1 - 1e-9 else "insufficient"
        )
    return {
        "outputs": outputs,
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
        "summary": "Calculates the shaft torque required to hold a vertical axis at standstill. If guide resistance is entered, the result takes the same form as the provided (example) holding torque equation Ts=(mg−f)Ph/(2πη).",  # noqa: E501
        "latex": r"T_b = \frac{\max(0,mg|\sin\theta|-f)P_h}{2\pi i\eta}S",
        "sourceIds": ["SRC-MOTOR-05", "SRC-DRIVE-01", "SRC-BALLSCREW-03"],
        "assumptions": [
            "The brake is for holding at standstill. Dynamic braking capability is verified separately.",
            "guideResistance(f) is the guide resistance that can be reliably credited at standstill. The default of 0 is a conservative setting that takes no credit for resistance.",  # noqa: E501
            "The example selection case (vertical conveyor, holding torque Ts=658 N·mm) is calculated with f omitted and S=1. Given the same inputs, the engine produces the same value.",  # noqa: E501
            "If mg·|sinθ| − f is negative, the net holding force is treated as 0 in this model, which credits the stated resistance.",
            "incline(θ) is an optional input with a default of 90° (vertical axis). At the default sinθ=1, so the behaviour is exactly the same as before. On a horizontal axis (0°) the holding torque becomes 0.",  # noqa: E501
            "holdingMass is the mass actually carried at standstill (for example, when the workpiece has been set down and only the table mass remains). If it is 0 or not given, mass is used. The example vertical selection calculates Ts for the 40 kg condition with workpiece mass m2=0.",  # noqa: E501
            "η is the forward efficiency; placing it in the denominator gives a conservative estimate, not a direct calculation of back-driving torque. Actual back-driving requires the manufacturer's reverse efficiency and gear transmission conditions.",  # noqa: E501
            "This equation covers only gravity and the stated guide resistance. External forces, load changes after stopping, shock, the brake's actual mounting shaft, wear and operating conditions, and emergency braking are reviewed separately.",  # noqa: E501
            "gearRatio i (motor speed / drive shaft speed) defaults to 1, a brake on a directly driven shaft.",
            "To check a brake already in mind, give candidateBrakeTorque, its rated static holding torque on the same shaft as requiredBrakeTorque: the ratio T_candidate/T_b and candidateVerdict 'sufficient' when that ratio is at least 1, otherwise 'insufficient', are reported beside the required torque.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "mass": quantity_descriptor("mass", "kg"),
            "travelPerRevolution": quantity_descriptor("length", "m"),
            "gearRatio": quantity_descriptor(
                "ratio", "1", {"required": False, "default": literal_default(1)}
            ),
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
            "candidateBrakeTorque": quantity_descriptor("torque", "N·m", {"required": False}),
        },
        "outputs": {
            "requiredBrakeTorque": quantity_descriptor("torque", "N·m"),
            "netHoldingForce": quantity_descriptor("force", "N"),
            "holdingMass": quantity_descriptor("mass", "kg"),
            "candidateTorqueRatio": quantity_descriptor(
                "ratio", "1", {"required": False, "numericDomain": "finiteOrInfinity"}
            ),
            "candidateVerdict": text_descriptor({"required": False}),
        },
        "calculate": _calculate_brake_holding_torque,
    }
)

CYCLE_MODES = {"one-way", "round-trip"}
CYCLE_MODE_VALUES = ["one-way", "round-trip"]


def _calculate_cycle_rms_torque(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    cycle_mode = text(inputs, "cycleMode", "one-way")
    if cycle_mode not in CYCLE_MODES:
        raise num.InputRangeError(
            f"Unsupported cycleMode: {cycle_mode}; use one-way or round-trip."
        )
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
                f"cycleMode='round-trip' needs the return-stroke torque {name}."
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
        "summary": "Combines three forward-stroke segments, three return-stroke segments and a dwell segment into one cycle and calculates the squared-time-weighted RMS torque and the peak torque. In one-way mode the return-stroke segments are excluded, giving the same four-segment result as the existing servo.torque-profile.v2.",  # noqa: E501
        "latex": r"T_{\mathrm{rms}}=\sqrt{\frac{\sum_i T_i^2 t_i}{\sum_i t_i}},\quad i \in \{\text{3 outbound},\ \text{3 return},\ \text{dwell}\}",  # noqa: E501
        "sourceIds": ["SRC-MOTOR-01", "SRC-MOTOR-02", "SRC-BALLSCREW-01"],
        "assumptions": [
            "The torque in each segment is approximated as constant over that segment.",
            "With cycleMode='round-trip', the calculation uses seven segments (3 outbound + 3 return + 1 dwell), including the three return (descent/return) segments. This matches the segment layout used to derive RMS torque in the example vertical conveyor selection. The return-segment torques are not assumed to be 0, so all of them must be entered in this mode; if one is actually 0, enter 0 explicitly.",  # noqa: E501
            "With cycleMode='one-way', the return segments are excluded and only the three outbound segments plus one dwell segment are used (existing behaviour).",
            "dwellTime is the total dwell time over one full cycle. When there are two stops, as with a stop at each end, enter the value that motion.duty-cycle-plan.v1 sums as dwellTime×dwellCount.",  # noqa: E501
            "holdingTorque is the torque the motor actually produces while stationary and differs from the rated torque of a mechanical brake. If an independent brake holds the load and the motor is de-energised, the motor's holdingTorque is 0.",  # noqa: E501
            "The sign of the return-stroke torque is squared as is, so the result is the same even if the mapping of acceleration and deceleration to the forward- and return-stroke segment labels changes.",
            "The total period must be greater than 0 s, and the peak is calculated only over actual segments with a time greater than zero.",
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
