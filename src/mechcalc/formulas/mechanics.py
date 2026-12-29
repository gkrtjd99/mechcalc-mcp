"""Common mechanics formulas (port of ``formulas/mechanics.js``)."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import validation_list_value, validation_result
from .design_common import acceleration_from_time, acceleration_step
from .helpers import G0, number, positive, q, qv, register_formula

VERTICAL_TOLERANCE = 1e-9  # |cos θ| below this is a vertical axis: no normal force, no friction


def _friction_coefficient(inputs: dict[str, Any], normal_share: float) -> float:
    """μ, needed only when the guide carries some weight (cos θ ≠ 0); 0 on a vertical axis."""
    if inputs.get("frictionCoefficient") is not None:
        return positive(qv(inputs, "frictionCoefficient", "ratio"), "frictionCoefficient", True)
    if abs(normal_share) > VERTICAL_TOLERANCE:
        raise num.InputRangeError(
            "frictionCoefficient is needed unless the axis is vertical (incline 90°): give the "
            "guide friction coefficient, for example 0.01 for a rolling linear guide."
        )
    return 0.0


def _top_speed(inputs: dict[str, Any], name: str = "linearSpeed") -> float | None:
    if inputs.get(name) is None:
        return None
    return positive(qv(inputs, name, "speed"), name, True)


CONTRACT_SCHEMA_VERSION = "fa.calc.graph-port-contract.v1"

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


def _validation_list_descriptor(items: Any = None) -> dict[str, Any]:
    return _descriptor("validationList", {"items": items})


# validationResult() emits raw null for required/available when they are omitted.
# The closed v1 descriptor language forbids nullable ports, so this aggregate
# intentionally stays untyped and the formula metadata remains incomplete.
MARGIN_VALIDATION_LIST = _validation_list_descriptor()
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


def _calculate_linear_axis_forces(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    mass = positive(qv(inputs, "mass", "mass"), "mass", True)
    gravity = (
        positive(qv(inputs, "gravity", "acceleration"), "gravity", True)
        if num.truthy(inputs.get("gravity"))
        else G0
    )
    acceleration, derived = acceleration_from_time(
        inputs, "acceleration", _top_speed(inputs), "linearSpeed", required=False
    )
    if acceleration is None:
        acceleration = 0.0  # neither acceleration nor accelerationTime: constant speed
    incline = qv(inputs, "incline", "angle") if inputs.get("incline") is not None else 0.0
    friction_coefficient = _friction_coefficient(inputs, num.cos(incline))
    external_force = (
        qv(inputs, "externalForce", "force") if inputs.get("externalForce") is not None else 0.0
    )
    gravity_sign = number(inputs, "gravitySign", 1)
    friction_sign = number(inputs, "frictionSign", 1)
    acceleration_sign = number(inputs, "accelerationSign", 1)
    external_force_sign = number(inputs, "externalForceSign", 1)
    gravity_force = gravity_sign * mass * gravity * num.sin(incline)
    normal_force = mass * gravity * num.cos(incline)
    friction_force = friction_sign * friction_coefficient * normal_force
    applied_external_force = external_force_sign * external_force
    resisting_force = applied_external_force + gravity_force + friction_force
    inertial_force = acceleration_sign * mass * acceleration
    required_force = resisting_force + inertial_force
    derived_outputs = {"acceleration": q("acceleration", acceleration, "m/s²")} if derived else {}
    derived_steps = [acceleration_step("acceleration", acceleration)] if derived else []
    return {
        "outputs": {
            **derived_outputs,
            "resistingForce": q("force", resisting_force, "N"),
            "inertialForce": q("force", inertial_force, "N"),
            "requiredForce": q("force", required_force, "N"),
            "gravityForce": q("force", gravity_force, "N"),
            "frictionForce": q("force", friction_force, "N"),
            "normalForce": q("force", normal_force, "N"),
        },
        "calculation": {
            "numericExpression": (
                f"F_required = {_s(applied_external_force)} + {_s(gravity_force)} + {_s(friction_force)}"
                f" + {_s(acceleration_sign)}×{_s(mass)}×{_s(acceleration)} = {_s(required_force)} N"
            ),
            "steps": [
                *derived_steps,
                {
                    "label": "normal force",
                    "expression": "N = m g cos(theta)",
                    "value": normal_force,
                    "unit": "N",
                },
                {
                    "label": "gravity force",
                    "expression": "F_g = s_g m g sin(theta)",
                    "value": gravity_force,
                    "unit": "N",
                },  # noqa: E501
                {
                    "label": "friction force",
                    "expression": "F_f = s_f mu N",
                    "value": friction_force,
                    "unit": "N",
                },
                {
                    "label": "external force",
                    "expression": "F_e = s_e F_ext",
                    "value": applied_external_force,
                    "unit": "N",
                },  # noqa: E501
                {
                    "label": "resisting force",
                    "expression": "F_r = F_e + F_g + F_f",
                    "value": resisting_force,
                    "unit": "N",
                },  # noqa: E501
                {
                    "label": "inertial force",
                    "expression": "F_i = m a",
                    "value": inertial_force,
                    "unit": "N",
                },
                {
                    "label": "required force",
                    "expression": "F_req = F_r + F_i",
                    "value": required_force,
                    "unit": "N",
                },
            ],
        },
    }


register_formula(
    {
        "id": "mechanics.linear-axis-forces.v2",
        "title": "직선축 저항력·관성력·필요 힘",
        "titleEn": "Linear axis resisting force, inertial force and required force",
        "domain": "공통 역학",
        "summary": "Calculates the resisting components of gravity, friction and external force separately from the mass acceleration component.",
        "latex": r"F_r=s_eF_{\mathrm{ext}}+s_gmg\sin\theta+s_f\mu mg\cos\theta,\quad F_i=ma,\quad F_{\mathrm{req}}=F_r+F_i",
        "sourceIds": ["SRC-MOTOR-01", "SRC-BALLSCREW-03", "SRC-BALLSCREW-01"],
        "assumptions": [
            "Uses a lumped-mass model.",
            "The friction coefficient is an equivalent Coulomb friction coefficient.",
            "gravitySign and frictionSign are the signs of the resisting forces relative to the positive direction of travel.",
            "externalForceSign is the sign of direction-dependent external forces such as guide resistance. The default of 1 matches the existing behaviour (resistance in the positive direction of travel). For return (reverse) segments, setting it to −1 together with frictionSign satisfies F' = 2·F_gravity − F.",  # noqa: E501
            "The acceleration component is not included directly in the transmission torque; it is calculated only once through the reflected inertia.",
            "Instead of acceleration, give accelerationTime with the top speed linearSpeed: a = v/t, constant from rest to the top speed, reported as acceleration.",
            "frictionCoefficient is needed only when the guide carries part of the weight (incline below 90°); on a vertical axis the normal force is 0, so friction is 0 without it. externalForce defaults to 0 (no process or other external force).",
            "Without acceleration or accelerationTime the axis moves at constant speed: the acceleration is taken as 0, so inertialForce is 0 and requiredForce equals resistingForce. incline defaults to 0 (a horizontal axis).",
        ],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "mass": _quantity_descriptor("mass", "kg"),
            "gravity": _quantity_descriptor(
                "acceleration", "m/s²", {"required": False, "default": _literal(G0)}
            ),
            "acceleration": _quantity_descriptor("acceleration", "m/s²", {"required": False}),
            "accelerationTime": _quantity_descriptor("time", "s", {"required": False}),
            "linearSpeed": _quantity_descriptor("speed", "m/s", {"required": False}),
            "incline": _quantity_descriptor(
                "angle", "rad", {"required": False, "default": _literal(0)}
            ),
            "frictionCoefficient": _quantity_descriptor("ratio", "1", {"required": False}),
            "externalForce": _quantity_descriptor(
                "force", "N", {"required": False, "default": _literal(0)}
            ),
            "gravitySign": _number_descriptor({"required": False, "default": _literal(1)}),
            "frictionSign": _number_descriptor({"required": False, "default": _literal(1)}),
            "accelerationSign": _number_descriptor({"required": False, "default": _literal(1)}),
            "externalForceSign": _number_descriptor({"required": False, "default": _literal(1)}),
        },
        "outputs": {
            "acceleration": _quantity_descriptor("acceleration", "m/s²", {"required": False}),
            "resistingForce": _quantity_descriptor("force", "N"),
            "inertialForce": _quantity_descriptor("force", "N"),
            "requiredForce": _quantity_descriptor("force", "N"),
            "gravityForce": _quantity_descriptor("force", "N"),
            "frictionForce": _quantity_descriptor("force", "N"),
            "normalForce": _quantity_descriptor("force", "N"),
        },
        "calculate": _calculate_linear_axis_forces,
    }
)


def _calculate_symmetric_friction_grip_force(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    tangential_force = qv(inputs, "tangentialForce", "force")
    safety_factor = qv(inputs, "safetyFactor", "ratio")
    friction_coefficient = qv(inputs, "frictionCoefficient", "ratio")
    jaw_count = qv(inputs, "jawCount", "count")

    if tangential_force < 0:
        raise num.InputRangeError("tangentialForce must be at least 0.")
    if safety_factor < 1:
        raise num.InputRangeError("safetyFactor must be at least 1.")
    positive(friction_coefficient, "frictionCoefficient")
    positive(jaw_count, "jawCount")
    if not num.is_integer(jaw_count):
        raise num.InputRangeError("jawCount must be a positive integer.")

    total_normal_gripping_force = num.div(safety_factor * tangential_force, friction_coefficient)
    normal_force_per_jaw = num.div(total_normal_gripping_force, jaw_count)
    if not num.is_finite(total_normal_gripping_force) or not num.is_finite(normal_force_per_jaw):
        raise num.InputRangeError("The calculated gripping force must be finite.")

    return {
        "outputs": {
            "totalNormalGrippingForce": q("force", total_normal_gripping_force, "N"),
            "normalForcePerJaw": q("force", normal_force_per_jaw, "N"),
        },
        "calculation": {
            "numericExpression": (
                f"F_N,total = {_s(safety_factor)} × {_s(tangential_force)} / {_s(friction_coefficient)}"
                f" = {_s(total_normal_gripping_force)} N; F_N,jaw = {_s(total_normal_gripping_force)}"
                f" / {_s(jaw_count)} = {_s(normal_force_per_jaw)} N"
            ),
            "steps": [
                {
                    "label": "total normal gripping force",
                    "expression": "F_N,total = S × F_t / μ",
                    "value": total_normal_gripping_force,
                    "unit": "N",
                },  # noqa: E501
                {
                    "label": "normal force per jaw",
                    "expression": "F_N,jaw = F_N,total / n",
                    "value": normal_force_per_jaw,
                    "unit": "N",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "gripper.symmetric-friction-grip-force.v1",
        "title": "대칭 마찰 파지 요구력",
        "titleEn": "Required grip force for symmetric friction gripping",
        "domain": "그리퍼 역학",
        "summary": "Symmetric friction-only gripper sizing: total normal gripping force and equal per-jaw force from tangential load, safety factor, friction coefficient, and jaw count.",  # noqa: E501
        "latex": r"F_{N,\mathrm{total}}=\frac{S F_t}{\mu},\quad F_{N,\mathrm{jaw}}=\frac{F_{N,\mathrm{total}}}{n}",
        "sourceIds": ["SRC-IPR-GRIP-01", "SRC-SMC-MHS2-GRIP-01"],
        "assumptions": [
            "Supplied tangentialForce is the complete tangential load that the gripper must resist; include applicable gravity, acceleration, and impact loads in that input.",  # noqa: E501
            "The grasp is friction-only; geometric or form-closed retention is not included.",
            "All jaws share the normal gripping force equally and act symmetrically.",
            "frictionCoefficient is supplied for the actual workpiece/contact pair; it is not inferred from material names.",  # noqa: E501
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "tangentialForce": _quantity_descriptor("force", "N"),
            "safetyFactor": _quantity_descriptor("ratio", "1"),
            "frictionCoefficient": _quantity_descriptor("ratio", "1"),
            "jawCount": _quantity_descriptor("count", "1"),
        },
        "outputs": {
            "totalNormalGrippingForce": _quantity_descriptor("force", "N"),
            "normalForcePerJaw": _quantity_descriptor("force", "N"),
        },
        "calculate": _calculate_symmetric_friction_grip_force,
    }
)


def _calculate_maximum_absolute_force(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    values = [
        qv(inputs, "force1", "force"),
        qv(inputs, "force2", "force"),
        qv(inputs, "force3", "force"),
    ]
    maximum = num.nan_max(*[abs(value) for value in values])
    return {
        "outputs": {"maximumForce": q("force", maximum, "N")},
        "calculation": {
            "numericExpression": f"F_max = max(|{_s(values[0])}|, |{_s(values[1])}|, |{_s(values[2])}|) = {_s(maximum)} N",  # noqa: E501
            "steps": [
                {
                    "label": "maximum absolute force",
                    "expression": "max(abs(F1),abs(F2),abs(F3))",
                    "value": maximum,
                    "unit": "N",
                }
            ],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "mechanics.maximum-absolute-force.v1",
        "title": "구간 최대 절대 힘",
        "titleEn": "Maximum absolute force across segments",
        "domain": "공통 역학",
        "latex": r"F_{\mathrm{max}}=\max(|F_1|,|F_2|,|F_3|)",
        "sourceIds": ["SRC-MOTOR-02", "SRC-BALLSCREW-01"],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "force1": _quantity_descriptor("force", "N"),
            "force2": _quantity_descriptor("force", "N"),
            "force3": _quantity_descriptor("force", "N"),
        },
        "outputs": {
            "maximumForce": _quantity_descriptor("force", "N"),
        },
        "calculate": _calculate_maximum_absolute_force,
    }
)


_ACCELERATION_OPTIONAL = (
    "acceleration is optional: give it, or accelerationTime to take a = v/t with speed as the "
    "top speed reached from rest; without either, angularAcceleration is left out."
)


def _calculate_linear_to_rotary(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    speed = qv(inputs, "speed", "speed")
    travel_per_revolution = positive(
        qv(inputs, "travelPerRevolution", "length"), "travelPerRevolution"
    )
    acceleration, derived = acceleration_from_time(
        inputs, "acceleration", abs(speed), "speed", required=False
    )
    outputs = {
        "angularSpeed": q(
            "angularSpeed", num.div(2 * math.pi * speed, travel_per_revolution), "r/min"
        ),
    }
    steps = []
    if derived:
        outputs["acceleration"] = q("acceleration", acceleration, "m/s²")
        steps.append(acceleration_step("acceleration", acceleration))
    if acceleration is not None:
        outputs["angularAcceleration"] = q(
            "angularAcceleration",
            num.div(2 * math.pi * acceleration, travel_per_revolution),
            "rad/s²",
        )
    return {"outputs": outputs, "calculation": {"steps": steps}} if steps else {"outputs": outputs}


register_formula(
    {
        "id": "mechanics.linear-to-rotary.v1",
        "title": "직선 운동의 회전 운동 변환",
        "titleEn": "Linear-to-rotary motion conversion",
        "domain": "공통 역학",
        "summary": "Calculates rotational speed and angular acceleration from the lead or the travel per revolution.",
        "latex": r"\omega = \frac{2\pi v}{p},\quad n = \frac{60v}{p},\quad \alpha = \frac{2\pi a}{p}",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-MOTOR-01"],
        "assumptions": [
            "No slip.",
            "p is the linear travel per revolution.",
            _ACCELERATION_OPTIONAL,
        ],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "speed": _quantity_descriptor("speed", "m/s"),
            "acceleration": _quantity_descriptor("acceleration", "m/s²", {"required": False}),
            "accelerationTime": _quantity_descriptor("time", "s", {"required": False}),
            "travelPerRevolution": _quantity_descriptor("length", "m"),
        },
        "outputs": {
            "angularSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "acceleration": _quantity_descriptor("acceleration", "m/s²", {"required": False}),
            "angularAcceleration": _quantity_descriptor(
                "angularAcceleration", "rad/s²", {"required": False}
            ),
        },
        "calculate": _calculate_linear_to_rotary,
    }
)


def _calculate_linear_kinetic_energy(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    mass = positive(qv(inputs, "mass", "mass"), "mass", True)
    speed = qv(inputs, "speed", "speed")
    return {"outputs": {"energy": q("energy", 0.5 * mass * num.pow(speed, 2), "J")}}


register_formula(
    {
        "id": "mechanics.linear-kinetic-energy.v1",
        "title": "직선 운동 에너지",
        "titleEn": "Linear kinetic energy",
        "domain": "공통 역학",
        "latex": r"E_k = \frac{1}{2}mv^2",
        "sourceIds": ["SRC-SHOCK-01"],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "mass": _quantity_descriptor("mass", "kg"),
            "speed": _quantity_descriptor("speed", "m/s"),
        },
        "outputs": {
            "energy": _quantity_descriptor("energy", "J"),
        },
        "calculate": _calculate_linear_kinetic_energy,
    }
)


def _calculate_rotational_kinetic_energy(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    inertia = positive(qv(inputs, "inertia", "inertia"), "inertia", True)
    angular_speed = qv(inputs, "angularSpeed", "angularSpeed")
    return {"outputs": {"energy": q("energy", 0.5 * inertia * num.pow(angular_speed, 2), "J")}}


register_formula(
    {
        "id": "mechanics.rotational-kinetic-energy.v1",
        "title": "회전 운동 에너지",
        "titleEn": "Rotational kinetic energy",
        "domain": "공통 역학",
        "latex": r"E_k = \frac{1}{2}J\omega^2",
        "sourceIds": ["SRC-SHOCK-01"],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "inertia": _quantity_descriptor("inertia", "kg·m²"),
            "angularSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
        },
        "outputs": {
            "energy": _quantity_descriptor("energy", "J"),
        },
        "calculate": _calculate_rotational_kinetic_energy,
    }
)


def _calculate_linear_power(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    force = qv(inputs, "force", "force")
    speed_value = positive(qv(inputs, "speed", "speed"), "speed", True)
    power = force * speed_value
    return {
        "outputs": {"power": q("power", power, "W")},
        "calculation": {
            "numericExpression": f"P = {_s(force)} × {_s(speed_value)} = {_s(power)} W",
            "steps": [
                {
                    "label": "instantaneous translational power",
                    "expression": "P = F_parallel v",
                    "value": power,
                    "unit": "W",
                }
            ],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "mechanics.linear-power.v1",
        "title": "직선 기계 동력",
        "titleEn": "Linear mechanical power",
        "domain": "공통 역학",
        "summary": "Calculates instantaneous mechanical power from the signed force component and speed at a one-dimensional point of application. A positive value means the force delivers energy in the direction of motion; a negative value means the force absorbs energy.",  # noqa: E501
        "latex": r"P = F_{\parallel}v",
        "sourceIds": ["SRC-OPENSTAX-POWER-01"],
        "assumptions": [
            "force is the signed force component projected onto the axis of motion, and speed is the non-negative speed along the same axis.",
            "Force and velocity are evaluated at the same point of application; this equation calculates only the instantaneous mechanical power at that point.",
        ],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "force": _quantity_descriptor("force", "N"),
            "speed": _quantity_descriptor("speed", "m/s"),
        },
        "outputs": {
            "power": _quantity_descriptor("power", "W"),
        },
        "calculate": _calculate_linear_power,
    }
)


def _calculate_rotational_power(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    given = [name for name in ("power", "torque", "angularSpeed") if inputs.get(name) is not None]
    if len(given) != 2:
        raise num.InputRangeError("Give exactly two of power, torque and angularSpeed.")
    if "power" not in given:
        # The original two-input form: its result stays exactly as before.
        return {
            "outputs": {
                "power": q(
                    "power",
                    qv(inputs, "torque", "torque") * qv(inputs, "angularSpeed", "angularSpeed"),
                    "W",
                )
            }
        }
    power = qv(inputs, "power", "power")
    if "torque" in given:
        torque = qv(inputs, "torque", "torque")
        if torque == 0:
            raise num.InputRangeError("torque must not be 0 to find angularSpeed.")
        name, kind, unit, value, expression = (
            "angularSpeed", "angularSpeed", "rad/s", power / torque, "omega = P / T"
        )  # fmt: skip
        trace = f"omega = {num.number_text(power)} / {num.number_text(torque)}"
    else:
        speed = qv(inputs, "angularSpeed", "angularSpeed")
        if speed == 0:
            raise num.InputRangeError("angularSpeed must not be 0 to find torque.")
        name, kind, unit, value, expression = (
            "torque", "torque", "N·m", power / speed, "T = P / omega"
        )  # fmt: skip
        trace = f"T = {num.number_text(power)} / {num.number_text(speed)}"
    if not num.is_finite(value):
        raise num.InputRangeError(f"{name} came out non-finite; check the inputs.")
    return {
        "outputs": {name: q(kind, value, unit)},
        "calculation": {
            "numericExpression": f"{trace} = {num.number_text(value)} {unit}",
            "steps": [{"label": name, "expression": expression, "value": value, "unit": unit}],
        },
    }


register_formula(
    {
        "id": "mechanics.rotational-power.v1",
        "keywords": [
            "축동력",
            "회전 동력",
            "모터 출력",
            "모터 토크",
            "회전수",
            "shaft power",
            "torque from power",
            "speed from power",
            "kW to torque",
        ],
        "title": "회전 기계 동력",
        "titleEn": "Rotational mechanical power",
        "domain": "공통 역학",
        "summary": "Shaft power from torque and angular speed, P = T·ω, or the torque or the angular speed from the power and the other one.",
        "latex": r"P = T\omega",
        "sourceIds": ["SRC-MOTOR-01", "SRC-GEARBOX-01", "SRC-OPENSTAX-ROTATIONAL-POWER-01"],
        "assumptions": [
            "Give exactly two of power, torque and angularSpeed; the third is returned (power from torque and angularSpeed, torque from power and angularSpeed, angularSpeed from power and torque).",
            "Torque and angular speed act on the same shaft at the same instant; angular speed may be given in rpm, and the power is the mechanical shaft power, not the electrical input of a motor.",
        ],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "torque": _quantity_descriptor("torque", "N·m", {"required": False}),
            "angularSpeed": _quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
            "power": _quantity_descriptor("power", "W", {"required": False}),
        },
        "outputs": {
            "power": _quantity_descriptor("power", "W", {"required": False}),
            "torque": _quantity_descriptor("torque", "N·m", {"required": False}),
            "angularSpeed": _quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
        },
        "calculate": _calculate_rotational_power,
    }
)


def _calculate_reflected_inertia(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    load_inertia = positive(qv(inputs, "loadInertia", "inertia"), "loadInertia", True)
    ratio = positive(qv(inputs, "ratio", "ratio"), "ratio")
    squared_ratio = num.pow(ratio, 2)
    # Keep the established operation for normal squares. Sequential division
    # avoids overflow or precision loss when the square is outside that range.
    reflected_inertia = (
        num.div(load_inertia, squared_ratio)
        if num.is_finite(squared_ratio) and squared_ratio >= 2.2250738585072014e-308
        else num.div(num.div(load_inertia, ratio), ratio)
    )
    if not num.is_finite(reflected_inertia) or (load_inertia > 0 and reflected_inertia == 0):
        raise num.InputRangeError("The reflected inertia is not a finite positive number.")
    return {"outputs": {"reflectedInertia": q("inertia", reflected_inertia, "kg·m²")}}


register_formula(
    {
        "id": "mechanics.reflected-inertia.v1",
        "title": "감속기 환산 관성",
        "titleEn": "Gearbox reflected inertia",
        "domain": "공통 역학",
        "latex": r"J_{\mathrm{ref}} = \frac{J_L}{i^2},\quad i=\frac{\omega_m}{\omega_L}",
        "sourceIds": ["SRC-DRIVE-01", "SRC-GEARBOX-01"],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "loadInertia": _quantity_descriptor("inertia", "kg·m²"),
            "ratio": _quantity_descriptor("ratio", "1"),
        },
        "outputs": {
            "reflectedInertia": _quantity_descriptor("inertia", "kg·m²"),
        },
        "calculate": _calculate_reflected_inertia,
    }
)


def _calculate_solid_cylinder_inertia(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    diameter = positive(qv(inputs, "diameter", "length"), "diameter")
    length = positive(qv(inputs, "length", "length"), "length")
    density = positive(qv(inputs, "density", "density"), "density")
    mass = density * (math.pi * num.pow(diameter, 2) / 4) * length
    inertia = 0.5 * mass * num.pow(diameter / 2, 2)
    return {"outputs": {"mass": q("mass", mass, "kg"), "inertia": q("inertia", inertia, "kg·m²")}}


register_formula(
    {
        "id": "mechanics.solid-cylinder-inertia.v1",
        "title": "중실 원통의 질량과 회전 관성",
        "titleEn": "Mass and rotational inertia of a solid cylinder",
        "domain": "공통 역학",
        "latex": r"m = \rho\frac{\pi d^2}{4}L,\quad J = \frac{1}{2}m\left(\frac{d}{2}\right)^2",
        "sourceIds": ["SRC-MOTOR-01"],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "diameter": _quantity_descriptor("length", "m"),
            "length": _quantity_descriptor("length", "m"),
            "density": _quantity_descriptor("density", "kg/m³"),
        },
        "outputs": {
            "mass": _quantity_descriptor("mass", "kg"),
            "inertia": _quantity_descriptor("inertia", "kg·m²"),
        },
        "calculate": _calculate_solid_cylinder_inertia,
    }
)


def _calculate_margin(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    required = positive(qv(inputs, "required", "ratio"), "required", True)
    available = positive(qv(inputs, "available", "ratio"), "available", True)
    margin = math.inf if required == 0 else num.div(available, required)
    status = "pass" if margin >= 1.1 else "warning" if margin >= 1 else "fail"
    validation = validation_result(
        {
            "id": "margin",
            "title": "여유율",
            "status": status,
            "margin": margin,
            "message": "제공값이 요구값보다 작습니다."
            if status == "fail"
            else "요구값을 만족합니다.",
        }
    )
    return {
        "outputs": {
            "margin": q("ratio", margin, "1"),
            "validation": validation_list_value([validation]),
        },
        "validations": [validation],
    }


register_formula(
    {
        "id": "mechanics.margin.v1",
        "title": "요구값 대비 제공값 여유율",
        "titleEn": "Margin of provided value over required value",
        "domain": "공통 검증",
        "latex": r"M = \frac{A_{\mathrm{available}}}{A_{\mathrm{required}}}",
        "sourceIds": [],
        "assumptions": [
            "Both values are non-negative magnitudes on the same basis. The output is the provided/required ratio, which differs from the usual margin of safety (the ratio minus 1).",
            "Passing at 1.1 or above and warning at 1 or above are policies of this function and do not replace the applicable design standard.",
        ],  # noqa: E501
        "contract": {
            **CONTRACT_REQUIRES_REVIEW,
        },
        "inputs": {
            "required": _quantity_descriptor("ratio", "1"),
            "available": _quantity_descriptor("ratio", "1"),
        },
        "outputs": {
            "margin": _quantity_descriptor("ratio", "1", {"numericDomain": "finiteOrInfinity"}),
            "validation": MARGIN_VALIDATION_LIST,
        },
        "calculate": _calculate_margin,
    }
)


def _calculate_point_mass_rotational_inertia(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    mass = positive(qv(inputs, "mass", "mass"), "mass", True)
    radius = qv(inputs, "radius", "length")
    return {"outputs": {"inertia": q("inertia", mass * num.pow(radius, 2), "kg·m²")}}


register_formula(
    {
        "id": "mechanics.point-mass-rotational-inertia.v1",
        "title": "반경 위치 질량의 회전 관성",
        "titleEn": "Rotational inertia of a mass at a radius",
        "domain": "공통 역학",
        "latex": r"J = mr^2",
        "sourceIds": ["SRC-MOTOR-01"],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "mass": _quantity_descriptor("mass", "kg"),
            "radius": _quantity_descriptor("length", "m"),
        },
        "outputs": {
            "inertia": _quantity_descriptor("inertia", "kg·m²"),
        },
        "calculate": _calculate_point_mass_rotational_inertia,
    }
)


def _calculate_radius_kinematics(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    radius = positive(qv(inputs, "radius", "length"), "radius")
    speed = qv(inputs, "speed", "speed")
    acceleration, derived = acceleration_from_time(
        inputs, "acceleration", abs(speed), "speed", required=False
    )
    outputs = {"angularSpeed": q("angularSpeed", num.div(speed, radius), "r/min")}
    steps = []
    if derived:
        outputs["acceleration"] = q("acceleration", acceleration, "m/s²")
        steps.append(acceleration_step("acceleration", acceleration))
    if acceleration is not None:
        outputs["angularAcceleration"] = q(
            "angularAcceleration", num.div(acceleration, radius), "rad/s²"
        )
    return {"outputs": outputs, "calculation": {"steps": steps}} if steps else {"outputs": outputs}


register_formula(
    {
        "id": "mechanics.radius-kinematics.v1",
        "title": "반경 구동의 회전 속도와 각가속도",
        "titleEn": "Rotational speed and angular acceleration of a radius drive",
        "domain": "공통 역학",
        "latex": r"\omega=\frac{v}{r},\quad \alpha=\frac{a}{r}",
        "sourceIds": ["SRC-MOTOR-01"],
        "assumptions": [_ACCELERATION_OPTIONAL],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "speed": _quantity_descriptor("speed", "m/s"),
            "acceleration": _quantity_descriptor("acceleration", "m/s²", {"required": False}),
            "accelerationTime": _quantity_descriptor("time", "s", {"required": False}),
            "radius": _quantity_descriptor("length", "m"),
        },
        "outputs": {
            "angularSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "acceleration": _quantity_descriptor("acceleration", "m/s²", {"required": False}),
            "angularAcceleration": _quantity_descriptor(
                "angularAcceleration", "rad/s²", {"required": False}
            ),
        },
        "calculate": _calculate_radius_kinematics,
    }
)


def _calculate_hooke_law(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    stiffness = positive(qv(inputs, "stiffness", "linearStiffness"), "stiffness", True)
    return {"outputs": {"force": q("force", stiffness * qv(inputs, "deflection", "length"), "N")}}


register_formula(
    {
        "id": "mechanics.hooke-law.v1",
        "title": "선형 스프링 힘",
        "titleEn": "Linear spring force",
        "domain": "공통 역학",
        "keywords": [
            "hooke",
            "hooke's law",
            "spring force",
            "linear spring",
            "spring load",
            "훅의 법칙",
            "후크 법칙",
            "스프링 힘",
            "스프링 하중",
            "스프링 반력",
        ],  # fmt: skip
        "latex": r"F=kx",
        "sourceIds": ["SRC-SPRING-01"],
        "assumptions": [
            "Returns the external force that holds the deformation in the same positive direction as x within the linear elastic range. The spring restoring force has the opposite sign."
        ],  # noqa: E501
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "stiffness": _quantity_descriptor("linearStiffness", "N/m"),
            "deflection": _quantity_descriptor("length", "m"),
        },
        "outputs": {
            "force": _quantity_descriptor("force", "N"),
        },
        "calculate": _calculate_hooke_law,
    }
)


def _calculate_sum_inertias(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    inertia1 = positive(qv(inputs, "inertia1", "inertia"), "inertia1", True)
    inertia2 = positive(qv(inputs, "inertia2", "inertia"), "inertia2", True)
    total = inertia1 + inertia2
    return {
        "outputs": {"totalInertia": q("inertia", total, "kg·m²")},
        "calculation": {
            "numericExpression": f"J_T = {_s(inertia1)} + {_s(inertia2)} = {_s(total)} kg·m²",
            "steps": [
                {
                    "label": "total inertia",
                    "expression": "J_1 + J_2",
                    "value": total,
                    "unit": "kg·m²",
                }
            ],
        },
    }


register_formula(
    {
        "id": "mechanics.sum-inertias.v1",
        "title": "회전 관성 합산",
        "titleEn": "Sum of rotational inertias",
        "domain": "공통 역학",
        "summary": "Sums inertias referred to the same axis of rotation.",
        "latex": r"J_T=J_1+J_2",
        "sourceIds": ["SRC-MOTOR-01", "SRC-MOTOR-02"],
        "assumptions": ["Both inertias are referred to the same axis of rotation."],
        "contract": {
            **CONTRACT_COMPLETE,
        },
        "inputs": {
            "inertia1": _quantity_descriptor("inertia", "kg·m²"),
            "inertia2": _quantity_descriptor("inertia", "kg·m²"),
        },
        "outputs": {
            "totalInertia": _quantity_descriptor("inertia", "kg·m²"),
        },
        "calculate": _calculate_sum_inertias,
    }
)
