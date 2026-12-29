"""Shock absorber, conveyor and spring formulas (port of ``formulas/misc.js``)."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import validation_list_value, validation_result
from .design_common import acceleration_from_time, acceleration_step
from .helpers import G0, positive, q, qv, register_formula

CONTRACT_SCHEMA_VERSION = "fa.calc.graph-port-contract.v1"
_s = num.number_text


def literal(value: Any) -> dict[str, Any]:
    return {"kind": "literal", "value": value}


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


def number_descriptor(options: dict[str, Any] | None = None) -> dict[str, Any]:
    return descriptor("number", options)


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


def _contract(base: dict[str, Any]) -> dict[str, Any]:
    return {**base, "inputGroups": list(base["inputGroups"])}


# --- shock.absorption-energy.v1 ----------------------------------------------------------


GRAVITY_SIGN_VALUES = [-1, 0, 1]


def _gravity_sign(raw: Any) -> float:
    # gravitySign may be typed or bare; an absent sign counts as 0.
    inner = raw.get("value") if isinstance(raw, dict) else None
    if inner is None:
        inner = raw
    if inner is None:
        inner = 0
    return num.as_number(inner)


def _absorption_energy(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    mass = positive(qv(inputs, "mass", "mass"), "mass", True)
    speed = positive(abs(qv(inputs, "impactSpeed", "speed")), "impactSpeed")
    force = qv(inputs, "drivingForce", "force")
    stroke = positive(qv(inputs, "absorberStroke", "length"), "absorberStroke")
    gravity_sign = _gravity_sign(inputs.get("gravitySign"))
    if gravity_sign not in GRAVITY_SIGN_VALUES:
        raise num.InputRangeError("gravitySign must be -1, 0 or 1.")
    energy = 0.5 * mass * num.pow(speed, 2) + force * stroke + gravity_sign * mass * G0 * stroke
    if not num.is_finite(gravity_sign) or not num.is_finite(energy) or energy < 0:
        raise num.InputRangeError("The absorbed energy must be finite and at least 0.")
    equivalent_mass = num.div(2 * energy, num.pow(speed, 2))
    return {
        "outputs": {
            "absorbedEnergy": q("energy", energy, "J"),
            "equivalentMass": q("mass", equivalent_mass, "kg"),
        }
    }  # noqa: E501


register_formula(
    {
        "id": "shock.absorption-energy.v1",
        "title": "쇼크 업소버 흡수 에너지",
        "titleEn": "Shock absorber absorbed energy",
        "domain": "충격 흡수",
        "latex": r"E=\frac{1}{2}mv^2+Fs+s_gmgs",
        "sourceIds": ["SRC-SHOCK-01"],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "mass": quantity_descriptor("mass", "kg"),
            "impactSpeed": quantity_descriptor("speed", "m/s"),
            "drivingForce": quantity_descriptor("force", "N"),
            "absorberStroke": quantity_descriptor("length", "m"),
            "gravitySign": number_descriptor(
                {"required": False, "default": literal(0), "allowedValues": GRAVITY_SIGN_VALUES}
            ),
        },
        "outputs": {
            "absorbedEnergy": quantity_descriptor("energy", "J"),
            "equivalentMass": quantity_descriptor("mass", "kg"),
        },
        "calculate": _absorption_energy,
    }
)


# --- conveyor.drive-load.v2 --------------------------------------------------------------


def _drive_load(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    mass = positive(qv(inputs, "totalMass", "mass"), "totalMass", True)
    incline = qv(inputs, "incline", "angle")
    if incline < 0 or incline > math.pi / 2:
        raise num.InputRangeError(
            "incline must be between 0 (horizontal) and 90 (vertical) degrees."
        )
    if inputs.get("frictionCoefficient") is not None:
        friction = positive(qv(inputs, "frictionCoefficient", "ratio"), "frictionCoefficient", True)
    elif abs(num.cos(incline)) > 1e-9:
        raise num.InputRangeError(
            "frictionCoefficient is needed unless the conveyor lifts vertically (incline 90°)."
        )
    else:
        friction = 0.0
    external = (
        positive(qv(inputs, "externalResistance", "force"), "externalResistance", True)
        if inputs.get("externalResistance") is not None
        else 0.0
    )
    # The drive radius and speed are needed only for the torque and the power; the
    # efficiency only with one of them.
    has_radius = inputs.get("driveRadius") is not None
    has_speed = inputs.get("speed") is not None
    radius = positive(qv(inputs, "driveRadius", "length"), "driveRadius") if has_radius else None
    speed = positive(qv(inputs, "speed", "speed"), "speed", True) if has_speed else None
    acceleration, derived = acceleration_from_time(
        inputs, "acceleration", speed, "speed", signed=True, required=False
    )
    if acceleration is None:
        acceleration = 0.0  # neither acceleration nor accelerationTime: constant speed
    efficiency = None
    if inputs.get("efficiency") is not None:
        efficiency = positive(qv(inputs, "efficiency", "ratio"), "efficiency")
        if efficiency > 1:
            raise num.InputRangeError("efficiency must be at most 1.")
    elif has_radius or (has_speed and inputs.get("accelerationTime") is None):
        raise num.InputRangeError(
            "efficiency is needed for loadTorque and loadPower when driveRadius or speed is "
            "given; leave out both for the forces only."
        )
    resisting_force = (
        friction * mass * G0 * num.cos(incline) + mass * G0 * num.sin(incline) + external
    )
    inertial_force = mass * acceleration
    maximum_force = resisting_force + inertial_force
    outputs = {
        "resistingForce": q("force", resisting_force, "N"),
        "inertialForce": q("force", inertial_force, "N"),
        "maximumForce": q("force", maximum_force, "N"),
    }
    derived_steps = []
    if derived:
        outputs = {"acceleration": q("acceleration", acceleration, "m/s²"), **outputs}
        derived_steps.append(acceleration_step("acceleration", acceleration))
    expression = f"F_r = {_s(resisting_force)} N; F_i = {_s(mass)}×{_s(acceleration)} = {_s(inertial_force)} N"
    torque_steps = []
    if radius is not None and efficiency is not None:
        load_torque = resisting_force * radius / efficiency
        outputs["loadTorque"] = q("torque", load_torque, "N·m")
        expression += (
            f"; T_L = {_s(resisting_force)}×{_s(radius)}/{_s(efficiency)} = {_s(load_torque)} N·m"
        )
        torque_steps.append(
            {
                "label": "load torque",
                "expression": "F_r r / eta",
                "value": load_torque,
                "unit": "N·m",
            }
        )
    if speed is not None and efficiency is not None:
        outputs["loadPower"] = q("power", resisting_force * speed / efficiency, "W")
    return {
        "outputs": outputs,
        "calculation": {
            "numericExpression": expression,
            "steps": [
                *derived_steps,
                {
                    "label": "resisting force",
                    "expression": "mu m g cos(theta) + m g sin(theta) + F_ext",
                    "value": resisting_force,
                    "unit": "N",
                },  # noqa: E501
                {
                    "label": "inertial force",
                    "expression": "m a",
                    "value": inertial_force,
                    "unit": "N",
                },
                {
                    "label": "maximum force",
                    "expression": "F_r + F_i",
                    "value": maximum_force,
                    "unit": "N",
                },
                *torque_steps,
            ],
        },
    }


register_formula(
    {
        "id": "conveyor.drive-load.v2",
        "title": "컨베이어 저항력·관성력·구동 토크",
        "titleEn": "Conveyor resisting force, inertial force and drive torque",
        "domain": "컨베이어",
        "summary": "Separates the constant-velocity resisting force from the accelerating inertial force; only the resisting component is included in the servo load torque.",
        "latex": r"F_r=\mu mg\cos\theta+mg\sin\theta+F_{\mathrm{ext}},\quad F_i=ma,\quad T_L=F_rr/\eta",
        "sourceIds": ["SRC-CONVEYOR-01", "SRC-CONVEYOR-02", "SRC-MOTOR-01"],
        "assumptions": [
            "Uses mass and friction coefficient for segments travelling horizontally or uphill in the forward direction. The incline angle is 0–90°, and speed and external resistance are non-negative.",  # noqa: E501
            "The acceleration component is calculated only once, from the servo-referred inertia and the angular acceleration. maximumForce is the instantaneous force at the entered acceleration, not the maximum over the whole cycle.",  # noqa: E501
            "Downhill regeneration, reverse motion, separate rotational inertia of belts and pulleys, and machine-specific friction and efficiency are assessed separately.",
            "driveRadius, speed and efficiency are optional when only the forces are wanted: loadTorque needs driveRadius and efficiency, loadPower needs speed and efficiency, and each is left out without them.",  # noqa: E501
            "Instead of acceleration, give accelerationTime with speed: a = v/t, constant from rest to the conveyor speed, reported as acceleration. Speed used this way does not need efficiency; loadPower is then given only with efficiency.",
            "frictionCoefficient is needed unless the conveyor lifts vertically (incline 90°), where the belt carries no normal load. externalResistance defaults to 0 (no scraper, process or other external force).",
            "Without acceleration or accelerationTime the conveyor runs at constant speed: the acceleration is taken as 0, so inertialForce is 0 and maximumForce equals resistingForce. incline defaults to 0 (a horizontal conveyor).",
        ],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "totalMass": quantity_descriptor("mass", "kg"),
            "acceleration": quantity_descriptor("acceleration", "m/s²", {"required": False}),
            "accelerationTime": quantity_descriptor("time", "s", {"required": False}),
            "frictionCoefficient": quantity_descriptor("ratio", "1", {"required": False}),
            "incline": quantity_descriptor(
                "angle", "rad", {"required": False, "default": literal(0)}
            ),
            "externalResistance": quantity_descriptor(
                "force", "N", {"required": False, "default": literal(0)}
            ),
            "driveRadius": quantity_descriptor("length", "m", {"required": False}),
            "speed": quantity_descriptor("speed", "m/s", {"required": False}),
            "efficiency": quantity_descriptor("ratio", "1", {"required": False}),
        },
        "outputs": {
            "acceleration": quantity_descriptor("acceleration", "m/s²", {"required": False}),
            "resistingForce": quantity_descriptor("force", "N"),
            "inertialForce": quantity_descriptor("force", "N"),
            "maximumForce": quantity_descriptor("force", "N"),
            "loadTorque": quantity_descriptor("torque", "N·m", {"required": False}),
            "loadPower": quantity_descriptor("power", "W", {"required": False}),
        },
        "calculate": _drive_load,
    }
)


# --- conveyor.tension-utilization.v1 -----------------------------------------------------


def _tension_utilization(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    adjusted = positive(qv(inputs, "effectiveForce", "force"), "effectiveForce", True) * positive(
        qv(inputs, "serviceFactor", "ratio"), "serviceFactor"
    )
    allowable = (
        positive(qv(inputs, "nominalAllowableForce", "force"), "nominalAllowableForce", True)
        * positive(qv(inputs, "temperatureFactor", "ratio"), "temperatureFactor")
        * positive(qv(inputs, "speedFactor", "ratio"), "speedFactor")
    )
    if not num.is_finite(adjusted) or not num.is_finite(allowable):
        raise num.InputRangeError("The corrected load and the allowable load must be finite.")
    utilization = num.div(adjusted, allowable)
    validation = validation_result(
        {
            "id": "conveyor-tension-utilization",
            "title": "인장력 사용률",
            "status": "fail" if utilization > 1 else "warning" if utilization > 0.7 else "pass",
            "margin": math.inf if utilization == 0 else num.div(1, utilization),
            "message": (
                "허용 인장력을 초과합니다."
                if utilization > 1
                else "사용률이 70%를 초과합니다. 조건을 상세 검토하십시오."
                if utilization > 0.7
                else "허용 인장력 이내입니다."
            ),
            "sourceIds": ["SRC-CONVEYOR-02"],
        }
    )
    return {
        "outputs": {
            "utilization": q("ratio", utilization, "%"),
            "validation": validation_list_value([validation]),
        },
        "validations": [validation],
    }  # noqa: E501


register_formula(
    {
        "id": "conveyor.tension-utilization.v1",
        "title": "컨베이어 체인·벨트 인장력 사용률",
        "titleEn": "Conveyor chain/belt tension utilization",
        "domain": "컨베이어",
        "latex": r"F_{\mathrm{adj}}=F_{\mathrm{eff}}C_s,\quad F_{\mathrm{adm}}=F_NC_TC_v,\quad U=\frac{F_{\mathrm{adj}}}{F_{\mathrm{adm}}}",
        "sourceIds": ["SRC-CONVEYOR-02"],
        "contract": _contract(CONTRACT_REQUIRES_REVIEW),
        "inputs": {
            "effectiveForce": quantity_descriptor("force", "N"),
            "serviceFactor": quantity_descriptor("ratio", "1"),
            "nominalAllowableForce": quantity_descriptor("force", "N"),
            "temperatureFactor": quantity_descriptor("ratio", "1"),
            "speedFactor": quantity_descriptor("ratio", "1"),
        },
        "outputs": {
            "utilization": quantity_descriptor("ratio", "1", {"numericDomain": "finiteOrInfinity"}),
            "validation": descriptor("validationList"),
        },
        "calculate": _tension_utilization,
    }
)


# --- spring.compression-rate.v1 ----------------------------------------------------------


def _spring_count(inputs: dict[str, Any]) -> float | None:
    """springCount: identical springs side by side (in parallel); None when not given."""
    if inputs.get("springCount") is None:
        return None
    count = positive(qv(inputs, "springCount", "count"), "springCount")
    if count != int(count):
        raise num.InputRangeError("springCount must be a whole number of at least 1.")
    return count


def _compression_rate(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    shear = positive(qv(inputs, "shearModulus", "stress"), "shearModulus")
    wire = positive(qv(inputs, "wireDiameter", "length"), "wireDiameter")
    mean = positive(qv(inputs, "meanCoilDiameter", "length"), "meanCoilDiameter")
    coils = positive(qv(inputs, "activeCoils", "count"), "activeCoils")
    if wire >= mean:
        raise num.InputRangeError("wireDiameter must be smaller than meanCoilDiameter.")
    rate = num.div(shear * num.pow(wire, 4), 8 * num.pow(mean, 3) * coils)
    outputs = {"springRate": q("linearStiffness", rate, "N/mm")}
    count = _spring_count(inputs)
    if count is not None:
        outputs["combinedSpringRate"] = q("linearStiffness", count * rate, "N/mm")
    return {"outputs": outputs}


register_formula(
    {
        "id": "spring.compression-rate.v1",
        "title": "원통 코일 압축 스프링 상수",
        "titleEn": "Cylindrical helical compression spring rate",
        "domain": "스프링",
        "latex": r"k=\frac{Gd^4}{8D^3N_a}",
        "sourceIds": ["SRC-SPRING-01"],
        "assumptions": [
            "springCount is optional, for several identical springs side by side (in parallel) that deflect together: combinedSpringRate = n·k, and springRate stays the rate of one spring."
        ],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "shearModulus": quantity_descriptor("stress", "Pa"),
            "wireDiameter": quantity_descriptor("length", "m"),
            "meanCoilDiameter": quantity_descriptor("length", "m"),
            "activeCoils": quantity_descriptor("count", "1"),
            "springCount": quantity_descriptor("count", "1", {"required": False}),
        },
        "outputs": {
            "springRate": quantity_descriptor("linearStiffness", "N/m"),
            "combinedSpringRate": quantity_descriptor(
                "linearStiffness", "N/m", {"required": False}
            ),
        },
        "calculate": _compression_rate,
    }
)


# --- spring.wahl-stress.v1 ---------------------------------------------------------------


def _wahl_stress(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    force = abs(qv(inputs, "force", "force"))
    count = _spring_count(inputs)
    if count is not None:
        force /= count
    wire = positive(qv(inputs, "wireDiameter", "length"), "wireDiameter")
    mean = positive(qv(inputs, "meanCoilDiameter", "length"), "meanCoilDiameter")
    index = mean / wire
    if index <= 1:
        raise num.InputRangeError("The spring index C must be greater than 1.")
    wahl = num.div(4 * index - 1, 4 * index - 4) + 0.615 / index
    stress = num.div(wahl * 8 * force * mean, math.pi * num.pow(wire, 3))
    outputs = {"shearStress": q("stress", stress, "MPa"), "wahlFactor": q("ratio", wahl, "1")}
    if count is not None:
        outputs["forcePerSpring"] = q("force", force, "N")
    if inputs.get("allowableStress") is None:
        return {"outputs": outputs}
    allowable = positive(qv(inputs, "allowableStress", "stress"), "allowableStress")
    margin = math.inf if stress == 0 else num.div(allowable, stress)
    validation = validation_result(
        {
            "id": "spring-shear-stress",
            "title": "스프링 전단 응력",
            "status": "pass"
            if stress <= allowable * 0.9
            else "warning"
            if stress <= allowable
            else "fail",
            "margin": margin,
            "message": "허용 전단 응력 이내입니다."
            if stress <= allowable
            else "허용 전단 응력을 초과합니다.",
            "sourceIds": ["SRC-SPRING-01"],
        }
    )
    outputs["validation"] = validation_list_value([validation])
    return {"outputs": outputs, "validations": [validation]}


register_formula(
    {
        "id": "spring.wahl-stress.v1",
        "title": "압축 스프링 전단 응력",
        "titleEn": "Compression spring shear stress",
        "domain": "스프링",
        "latex": r"\tau=K_w\frac{8FD}{\pi d^3},\quad K_w=\frac{4C-1}{4C-4}+\frac{0.615}{C}",
        "sourceIds": ["SRC-SPRING-01"],
        "assumptions": [
            "allowableStress is optional: without it the stress and Wahl factor are given and the validation against the allowable stress is left out.",
            "springCount is optional, for several identical springs side by side (in parallel) sharing the load equally: force is the total load, forcePerSpring = F/n and the stress is that of one spring.",
        ],
        "contract": _contract(CONTRACT_REQUIRES_REVIEW),
        "inputs": {
            "force": quantity_descriptor("force", "N"),
            "wireDiameter": quantity_descriptor("length", "m"),
            "meanCoilDiameter": quantity_descriptor("length", "m"),
            "allowableStress": quantity_descriptor("stress", "Pa", {"required": False}),
            "springCount": quantity_descriptor("count", "1", {"required": False}),
        },
        "outputs": {
            "shearStress": quantity_descriptor("stress", "Pa"),
            "wahlFactor": quantity_descriptor("ratio", "1"),
            "forcePerSpring": quantity_descriptor("force", "N", {"required": False}),
            "validation": descriptor("validationList", {"required": False}),
        },
        "calculate": _wahl_stress,
    }
)
