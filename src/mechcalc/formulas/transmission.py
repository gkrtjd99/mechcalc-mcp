"""Gearbox, coupling, belt, rack-pinion and drivetrain checks."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..checks import require_at_most
from ..values import validation_list_value, validation_result
from .design_common import acceleration_from_time, acceleration_step
from .helpers import positive, q, qv, register_formula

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

_n = num.number_text


def _calculate_gearbox_kinematics(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    ratio = positive(qv(inputs, "ratio", "ratio"), "ratio")
    given = [n for n in ("loadAngularSpeed", "loadTorque", "loadInertia") if n in inputs]
    if not given:
        raise num.InputRangeError(
            "Give at least one of loadAngularSpeed, loadTorque or loadInertia."
        )
    outputs: dict[str, Any] = {}
    if "loadAngularSpeed" in inputs:
        speed = qv(inputs, "loadAngularSpeed", "angularSpeed")
        outputs["motorAngularSpeed"] = q("angularSpeed", speed * ratio, "r/min")
    if "loadTorque" in inputs:
        if "efficiency" not in inputs:
            raise num.InputRangeError("loadTorque needs efficiency to be converted.")
        torque = qv(inputs, "loadTorque", "torque")
        efficiency = positive(qv(inputs, "efficiency", "ratio"), "efficiency")
        if efficiency > 1:
            raise num.InputRangeError("efficiency must be at most 1.")
        outputs["motorLoadTorque"] = q("torque", num.div(torque, ratio * efficiency), "N·m")
    if "loadInertia" in inputs:
        inertia = positive(qv(inputs, "loadInertia", "inertia"), "loadInertia", True)
        outputs["reflectedInertia"] = q("inertia", num.div(inertia, num.pow(ratio, 2)), "kg·m²")
    return {"outputs": outputs}


register_formula(
    {
        "id": "gearbox.kinematics.v1",
        "title": "감속기 속도·토크·관성 변환",
        "titleEn": "Gearbox speed, torque and inertia conversion",
        "domain": "감속기",
        "latex": r"\omega_m=i\omega_L,\quad T_m=\frac{T_L}{i\eta},\quad J_{\mathrm{ref}}=\frac{J_L}{i^2}",
        "sourceIds": ["SRC-GEARBOX-01", "SRC-DRIVE-01"],
        "assumptions": [
            "Give any of loadAngularSpeed, loadTorque and loadInertia; only the matching outputs are given. efficiency is needed only with loadTorque.",  # noqa: E501
            "This converts load-side values to the motor side. For output speed and torque from the motor speed and torque, use gearbox.output-from-motor.v1.",  # noqa: E501
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "loadAngularSpeed": quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
            "loadTorque": quantity_descriptor("torque", "N·m", {"required": False}),
            "loadInertia": quantity_descriptor("inertia", "kg·m²", {"required": False}),
            "ratio": quantity_descriptor("ratio", "1"),
            "efficiency": quantity_descriptor("ratio", "1", {"required": False}),
        },
        "outputs": {
            "motorAngularSpeed": quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
            "motorLoadTorque": quantity_descriptor("torque", "N·m", {"required": False}),
            "reflectedInertia": quantity_descriptor("inertia", "kg·m²", {"required": False}),
        },
        "calculate": _calculate_gearbox_kinematics,
    }
)


def _calculate_gearbox_torsional_deflection(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    torque = qv(inputs, "torque", "torque")
    stiffness = positive(
        qv(inputs, "torsionalStiffness", "torsionalStiffness"), "torsionalStiffness"
    )
    return {"outputs": {"angularDeflection": q("angle", num.div(torque, stiffness), "deg")}}


register_formula(
    {
        "id": "gearbox.torsional-deflection.v1",
        "title": "감속기 비틀림 변형",
        "titleEn": "Gearbox torsional deflection",
        "domain": "감속기",
        "latex": r"\theta = \frac{T}{k_t}",
        "sourceIds": ["SRC-GEARBOX-01", "SRC-GEARBOX-03"],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "torque": quantity_descriptor("torque", "N·m"),
            "torsionalStiffness": quantity_descriptor("torsionalStiffness", "N·m/rad"),
        },
        "outputs": {"angularDeflection": quantity_descriptor("angle", "rad")},
        "calculate": _calculate_gearbox_torsional_deflection,
    }
)


def _calculate_coupling_torsional_deflection(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    torque = qv(inputs, "torque", "torque")
    stiffness = positive(
        qv(inputs, "torsionalStiffness", "torsionalStiffness"), "torsionalStiffness"
    )
    return {
        "outputs": {
            "angularDeflection": q("angle", num.div(torque, stiffness), "deg"),
        },
    }


register_formula(
    {
        "id": "coupling.torsional-deflection.v1",
        "title": "커플링 비틀림 변형",
        "titleEn": "Coupling torsional deflection",
        "domain": "커플링",
        "latex": r"\theta_c = \frac{T}{k_c}",
        "sourceIds": ["SRC-COUPLING-01", "SRC-COUPLING-04"],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "torque": quantity_descriptor("torque", "N·m"),
            "torsionalStiffness": quantity_descriptor("torsionalStiffness", "N·m/rad"),
        },
        "outputs": {"angularDeflection": quantity_descriptor("angle", "rad")},
        "calculate": _calculate_coupling_torsional_deflection,
    }
)


def _axis_motion(
    inputs: dict[str, Any], radius: float, rotary_name: str
) -> tuple[dict[str, Any], list[dict[str, Any]], str]:
    """Speed and acceleration outputs of a pulley or pinion axis of pitch radius ``radius``:
    the speed from linearSpeed or the rotary speed ``rotary_name`` (v = ω·r), the acceleration
    given or from accelerationTime (a = v/t); each is left out when nothing gives it."""
    has_linear = inputs.get("linearSpeed") is not None
    has_rotary = inputs.get(rotary_name) is not None
    if has_linear and has_rotary:
        raise num.InputRangeError(f"Give linearSpeed or {rotary_name}, not both.")
    outputs: dict[str, Any] = {}
    steps: list[dict[str, Any]] = []
    trace = ""
    speed = None
    if has_linear:
        speed = qv(inputs, "linearSpeed", "speed")  # signed: the direction of travel
        omega = speed / radius
        outputs[rotary_name] = q("angularSpeed", omega, "r/min")
        steps.append(
            {
                "label": "angular speed",
                "expression": "omega = v / r",
                "value": omega,
                "unit": "rad/s",
            }
        )
    elif has_rotary:
        omega = positive(qv(inputs, rotary_name, "angularSpeed"), rotary_name, True)
        speed = omega * radius
        outputs["linearSpeed"] = q("speed", speed, "mm/s")
        steps.append(
            {"label": "linear speed", "expression": "v = omega r", "value": speed, "unit": "m/s"}
        )
    acceleration, derived = acceleration_from_time(
        inputs,
        "linearAcceleration",
        speed,
        f"linearSpeed or {rotary_name}",
        required=False,
        signed=True,
    )
    if acceleration is not None:
        if derived:
            outputs["linearAcceleration"] = q("acceleration", acceleration, "m/s²")
            steps.append(acceleration_step("linearAcceleration", acceleration))
            trace = f"; a = v/t = {_n(acceleration)} m/s²"
        alpha = acceleration / radius
        name = rotary_name.replace("AngularSpeed", "AngularAcceleration")
        outputs[name] = q("angularAcceleration", alpha, "rad/s²")
        steps.append(
            {
                "label": "angular acceleration",
                "expression": "alpha = a / r",
                "value": alpha,
                "unit": "rad/s²",
            }
        )
    return outputs, steps, trace


_AXIS_MOTION_ASSUMPTION = (
    "linearSpeed and linearAcceleration are optional; the load torque needs neither. Give the "
    "speed as linearSpeed or as the rotational speed of the {part} ({name}, v = ω·r), and the "
    "acceleration as linearAcceleration or as accelerationTime with a speed (a = v/t, constant "
    "from rest to the top speed). Each speed or acceleration output is left out when nothing "
    "gives it."
)


def _calculate_belt_pulley_drive(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    force = qv(inputs, "resistingForce", "force")
    by_teeth = inputs.get("beltPitch") is not None or inputs.get("pulleyTeeth") is not None
    by_diameter = inputs.get("pitchDiameter") is not None
    if by_teeth == by_diameter:
        raise num.InputRangeError("Give beltPitch with pulleyTeeth, or pitchDiameter, not both.")
    if by_teeth:
        if inputs.get("beltPitch") is None or inputs.get("pulleyTeeth") is None:
            raise num.InputRangeError("beltPitch and pulleyTeeth go together.")
        pitch = positive(qv(inputs, "beltPitch", "length"), "beltPitch")
        teeth = positive(qv(inputs, "pulleyTeeth", "count"), "pulleyTeeth")
        if not num.is_integer(teeth):
            raise num.InputRangeError("pulleyTeeth must be a positive integer.")
    else:
        diameter = positive(qv(inputs, "pitchDiameter", "length"), "pitchDiameter")
    efficiency = positive(qv(inputs, "efficiency", "ratio"), "efficiency")
    if efficiency > 1:
        raise num.InputRangeError("efficiency must be at most 1.")
    if by_teeth:
        radius = pitch * teeth / (2 * math.pi)
        radius_trace = f"r = {_n(pitch)}×{_n(teeth)}/(2π) = {_n(radius)} m"
        radius_expression = "r = p z / (2 pi)"
    else:
        radius = diameter / 2
        radius_trace = f"r = {_n(diameter)}/2 = {_n(radius)} m"
        radius_expression = "r = D / 2"
    load_torque = force * radius / efficiency
    motion, motion_steps, motion_trace = _axis_motion(inputs, radius, "pulleyAngularSpeed")
    return {
        "outputs": {
            "pitchRadius": q("length", radius, "mm"),
            "pulleyLoadTorque": q("torque", load_torque, "N·m"),
            **motion,
        },
        "calculation": {
            "numericExpression": (
                f"{radius_trace};"
                f" T_load = {_n(force)}×{_n(radius)}/{_n(efficiency)} = {_n(load_torque)} N·m"
                f"{motion_trace}"
            ),
            "steps": [
                {
                    "label": "pitch radius",
                    "expression": radius_expression,
                    "value": radius,
                    "unit": "m",
                },
                {
                    "label": "load torque",
                    "expression": "T_L = F_r r / eta",
                    "value": load_torque,
                    "unit": "N·m",
                },
                *motion_steps,
            ],
        },
    }


register_formula(
    {
        "id": "belt.pulley-drive.v2",
        "title": "타이밍 벨트축 저항 토크와 운동학",
        "titleEn": "Timing belt axis resisting torque and kinematics",
        "domain": "타이밍 벨트",
        "summary": "Only the resisting force is converted to load torque; the mass acceleration component is left to the reflected inertia calculation.",
        "latex": r"r_p=\frac{pz}{2\pi}=\frac{D}{2},\quad T_L=\frac{F_rr_p}{\eta},\quad \omega=\frac{v}{r_p},\quad \alpha=\frac{a}{r_p}",
        "sourceIds": ["SRC-BELT-01", "SRC-BELT-02", "SRC-MOTOR-01"],
        "assumptions": [
            "Give beltPitch with pulleyTeeth (a toothed pulley, r = p·z/(2π)), or pitchDiameter D, the pitch diameter of a pulley or the diameter of a drum or roller to the belt or rope centre line (r = D/2), but not both.",
            _AXIS_MOTION_ASSUMPTION.format(part="pulley", name="pulleyAngularSpeed"),
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "resistingForce": quantity_descriptor("force", "N"),
            "linearSpeed": quantity_descriptor("speed", "m/s", {"required": False}),
            "pulleyAngularSpeed": quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
            "linearAcceleration": quantity_descriptor("acceleration", "m/s²", {"required": False}),
            "accelerationTime": quantity_descriptor("time", "s", {"required": False}),
            "beltPitch": quantity_descriptor("length", "m", {"required": False}),
            "pulleyTeeth": quantity_descriptor("count", "1", {"required": False}),
            "pitchDiameter": quantity_descriptor("length", "m", {"required": False}),
            "efficiency": quantity_descriptor("ratio", "1"),
        },
        "outputs": {
            "pitchRadius": quantity_descriptor("length", "m"),
            "pulleyLoadTorque": quantity_descriptor("torque", "N·m"),
            "pulleyAngularSpeed": quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
            "linearSpeed": quantity_descriptor("speed", "m/s", {"required": False}),
            "linearAcceleration": quantity_descriptor("acceleration", "m/s²", {"required": False}),
            "pulleyAngularAcceleration": quantity_descriptor(
                "angularAcceleration", "rad/s²", {"required": False}
            ),
        },
        "calculate": _calculate_belt_pulley_drive,
    }
)


def _calculate_belt_tooth_engagement(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    teeth = qv(inputs, "smallPulleyTeeth", "count")
    wrap = qv(inputs, "wrapAngle", "angle")
    minimum = qv(inputs, "minimumEngagedTeeth", "count")
    engaged = teeth * wrap / (2 * math.pi)
    validation = validation_result(
        {
            "id": "belt-engaged-teeth",
            "title": "벨트 맞물림 이 수",
            "status": "pass" if engaged >= minimum else "fail",
            "margin": math.inf if minimum == 0 else num.div(engaged, minimum),
            "message": "최소 맞물림 이 수를 만족합니다."
            if engaged >= minimum
            else "맞물림 이 수가 부족합니다.",
            "sourceIds": ["SRC-BELT-01", "SRC-BELT-02"],
        }
    )
    return {
        "outputs": {
            "engagedTeeth": q("count", engaged, "1"),
            "validation": validation_list_value([validation]),
        },
        "validations": [validation],
    }


register_formula(
    {
        "id": "belt.tooth-engagement.v1",
        "title": "타이밍 벨트 맞물림 치수 기초 검증",
        "titleEn": "Timing belt tooth engagement basic dimensional check",
        "domain": "타이밍 벨트",
        "latex": r"z_e = z_s\frac{\beta}{2\pi}",
        "sourceIds": ["SRC-BELT-01", "SRC-BELT-02"],
        "contract": {**CONTRACT_REQUIRES_REVIEW},
        "inputs": {
            "smallPulleyTeeth": quantity_descriptor("count", "1"),
            "wrapAngle": quantity_descriptor("angle", "rad"),
            "minimumEngagedTeeth": quantity_descriptor("count", "1"),
        },
        "outputs": {
            "engagedTeeth": quantity_descriptor("count", "1"),
            "validation": descriptor("validationList"),
        },
        "calculate": _calculate_belt_tooth_engagement,
    }
)


def _calculate_rack_pinion_drive(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    force = qv(inputs, "resistingForce", "force")
    module = positive(qv(inputs, "module", "length"), "module")
    teeth = positive(qv(inputs, "pinionTeeth", "count"), "pinionTeeth")
    if not num.is_integer(teeth):
        raise num.InputRangeError("pinionTeeth must be a positive integer.")
    efficiency = positive(qv(inputs, "efficiency", "ratio"), "efficiency")
    if efficiency > 1:
        raise num.InputRangeError("efficiency must be at most 1.")
    diameter = module * teeth
    radius = diameter / 2
    load_torque = force * radius / efficiency
    motion, motion_steps, motion_trace = _axis_motion(inputs, radius, "pinionAngularSpeed")
    return {
        "outputs": {
            "pitchDiameter": q("length", diameter, "mm"),
            "pitchRadius": q("length", radius, "mm"),
            "pinionLoadTorque": q("torque", load_torque, "N·m"),
            **motion,
        },
        "calculation": {
            "numericExpression": (
                f"d = {_n(module)}×{_n(teeth)} = {_n(diameter)} m; r = {_n(diameter)}/2 = {_n(radius)} m;"
                f" T_load = {_n(force)}×{_n(radius)}/{_n(efficiency)} = {_n(load_torque)} N·m"
                f"{motion_trace}"
            ),
            "steps": [
                {
                    "label": "pitch diameter",
                    "expression": "d = module × teeth",
                    "value": diameter,
                    "unit": "m",
                },
                {"label": "pitch radius", "expression": "r = d / 2", "value": radius, "unit": "m"},
                {
                    "label": "load torque",
                    "expression": "T_L = F_r r / eta",
                    "value": load_torque,
                    "unit": "N·m",
                },
                *motion_steps,
            ],
        },
    }


register_formula(
    {
        "id": "rack-pinion.drive.v2",
        "title": "랙·피니언축 저항 토크와 운동학",
        "titleEn": "Rack-and-pinion axis resisting torque and kinematics",
        "domain": "랙·피니언",
        "summary": "Calculates pitch diameter and radius from module and number of teeth, and uses the pitch radius for torque, inertia and kinematics.",
        "latex": r"d=mz,\quad r=\frac{d}{2},\quad T_L=\frac{F_rr}{\eta},\quad \omega=\frac{v}{r}",
        "sourceIds": ["SRC-GEAR-01", "SRC-GEAR-02", "SRC-MOTOR-01"],
        "assumptions": [
            _AXIS_MOTION_ASSUMPTION.format(part="pinion", name="pinionAngularSpeed"),
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "resistingForce": quantity_descriptor("force", "N"),
            "linearSpeed": quantity_descriptor("speed", "m/s", {"required": False}),
            "pinionAngularSpeed": quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
            "linearAcceleration": quantity_descriptor("acceleration", "m/s²", {"required": False}),
            "accelerationTime": quantity_descriptor("time", "s", {"required": False}),
            "module": quantity_descriptor("length", "m"),
            "pinionTeeth": quantity_descriptor("count", "1"),
            "efficiency": quantity_descriptor("ratio", "1"),
        },
        "outputs": {
            "pitchDiameter": quantity_descriptor("length", "m"),
            "pitchRadius": quantity_descriptor("length", "m"),
            "pinionLoadTorque": quantity_descriptor("torque", "N·m"),
            "pinionAngularSpeed": quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
            "linearSpeed": quantity_descriptor("speed", "m/s", {"required": False}),
            "linearAcceleration": quantity_descriptor("acceleration", "m/s²", {"required": False}),
            "pinionAngularAcceleration": quantity_descriptor(
                "angularAcceleration", "rad/s²", {"required": False}
            ),
        },
        "calculate": _calculate_rack_pinion_drive,
    }
)


def _calculate_rotary_resisting_torque(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    friction = qv(inputs, "frictionTorque", "torque")
    external = qv(inputs, "externalTorque", "torque")
    load_torque = friction + external
    return {
        "outputs": {"loadTorque": q("torque", load_torque, "N·m")},
        "calculation": {
            "numericExpression": f"T_load = {_n(friction)} + {_n(external)} = {_n(load_torque)} N·m",
            "steps": [
                {
                    "label": "load torque",
                    "expression": "T_L = T_f + T_ext",
                    "value": load_torque,
                    "unit": "N·m",
                }
            ],
        },
    }


register_formula(
    {
        "id": "rotary.resisting-torque.v2",
        "title": "회전축 저항 부하 토크",
        "titleEn": "Rotary axis resisting load torque",
        "domain": "회전축",
        "summary": "Sums friction torque and external torque. Inertial acceleration torque is calculated separately in the servo torque profile.",
        "latex": r"T_L=T_f+T_{\mathrm{ext}}",
        "sourceIds": ["SRC-MOTOR-01", "SRC-DRIVE-01"],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "frictionTorque": quantity_descriptor("torque", "N·m"),
            "externalTorque": quantity_descriptor("torque", "N·m"),
        },
        "outputs": {"loadTorque": quantity_descriptor("torque", "N·m")},
        "calculate": _calculate_rotary_resisting_torque,
    }
)


def _calculate_output_checks(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    torque = qv(inputs, "requiredTorque", "torque")
    speed = qv(inputs, "requiredSpeed", "angularSpeed")
    positive(qv(inputs, "allowableTorque", "torque"), "allowableTorque", True)
    positive(qv(inputs, "allowableSpeed", "angularSpeed"), "allowableSpeed", True)
    torque_magnitude = {**inputs["requiredTorque"], "value": abs(torque)}
    speed_magnitude = {**inputs["requiredSpeed"], "value": abs(speed)}
    validations = [
        require_at_most(
            {
                "id": "transmission-torque",
                "title": "전달 토크",
                "actual": torque_magnitude,
                "limit": inputs.get("allowableTorque"),
            }
        ),
        require_at_most(
            {
                "id": "transmission-speed",
                "title": "전달 회전수",
                "actual": speed_magnitude,
                "limit": inputs.get("allowableSpeed"),
            }
        ),
    ]
    return {
        "outputs": {"validation": validation_list_value(validations)},
        "validations": validations,
    }


register_formula(
    {
        "id": "transmission.output-checks.v1",
        "title": "전달계 토크·속도 검증",
        "titleEn": "Drivetrain torque and speed check",
        "domain": "전달계",
        "latex": r"T_{\mathrm{req}}\le T_{\mathrm{allow}},\quad n_{\mathrm{req}}\le n_{\mathrm{allow}}",
        "sourceIds": ["SRC-GEARBOX-01", "SRC-COUPLING-01"],
        "assumptions": [
            "The signs of the required torque and rotational speed indicate direction, and their magnitudes are compared with the limits. The limits are non-negative values for the shaft concerned."
        ],
        "contract": {**CONTRACT_REQUIRES_REVIEW},
        "inputs": {
            "requiredTorque": quantity_descriptor("torque", "N·m"),
            "allowableTorque": quantity_descriptor("torque", "N·m"),
            "requiredSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "allowableSpeed": quantity_descriptor("angularSpeed", "rad/s"),
        },
        "outputs": {"validation": descriptor("validationList")},
        "calculate": _calculate_output_checks,
    }
)
