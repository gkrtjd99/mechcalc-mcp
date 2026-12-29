"""Linear-axis drive sizing in one step: feed speed from rotation (and back), the move-time
profile of a linear axis, the motor torque of a ball screw axis during acceleration, GD² and
moment of inertia, and equal bolts sharing a load in direct shear."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value
from ..verification_motion import source_ids
from .design_common import (
    acceleration_from_time,
    acceleration_step,
    choice,
    contract,
    optional_quantity,
    out,
    quantity,
    read,
    read_choice,
    read_optional,
    result,
    shown,
    step,
    text_output,
)
from .helpers import register_formula

STANDARD_GRAVITY = 9.80665  # m/s²
STEEL_DENSITY = 7850.0  # kg/m³, THK uses 7.85×10⁻⁶ kg/mm³ for screw shafts
SHEAR_YIELD = 0.577  # Ssy = 0.577·Sy, distortion-energy theory
TWO_PI = 2 * math.pi


def _given(inputs: dict[str, Any], *names: str) -> list[str]:
    return [name for name in names if inputs.get(name) is not None]


def _efficiency(inputs: dict[str, Any], name: str) -> float:
    value = read(inputs, name, "ratio")
    if value > 1:
        raise num.InputRangeError(f"{name} must be above 0 and at most 1.")
    return value


def _copy_of(kind: str, unit: str, source: str) -> dict[str, Any]:
    return quantity(kind, unit, required=False, default={"kind": "copy", "from": source})


# --- drive.linear-feed-speed.v1 ----------------------------------------------------------


def _travel(inputs: dict[str, Any]) -> tuple[float, str, str]:
    """Travel per revolution of the drive shaft, its rule and a trace fragment."""
    ways = []
    if inputs.get("lead") is not None:
        ways.append("lead")
    if inputs.get("pitchDiameter") is not None:
        ways.append("pitchDiameter")
    if inputs.get("toothPitch") is not None or inputs.get("teeth") is not None:
        ways.append("toothPitch")
    if len(ways) != 1:
        raise num.InputRangeError(
            "Give exactly one of lead (screw), pitchDiameter (pulley or pinion) or "
            "toothPitch with teeth (timing belt or rack)."
        )
    if ways[0] == "lead":
        lead = read(inputs, "lead", "length")
        return lead, "s_rev = Ph", f"s_rev = {shown('length', lead, 'mm')}"
    if ways[0] == "pitchDiameter":
        diameter = read(inputs, "pitchDiameter", "length")
        travel = math.pi * diameter
        return travel, "s_rev = π·d", f"s_rev = π×{shown('length', diameter, 'mm')}"
    if inputs.get("toothPitch") is None or inputs.get("teeth") is None:
        raise num.InputRangeError("toothPitch and teeth must be given together.")
    pitch = read(inputs, "toothPitch", "length")
    teeth = read(inputs, "teeth", "count")
    if not num.is_integer(teeth):
        raise num.InputRangeError("teeth must be a whole number.")
    return (
        pitch * teeth,
        "s_rev = p·z",
        f"s_rev = {shown('length', pitch, 'mm')}×{teeth:g}",
    )


def _feed_speed(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    travel, rule, trace = _travel(inputs)
    ratio = read_optional(inputs, "reductionRatio", "ratio", 1.0)
    if ratio <= 0:
        raise num.InputRangeError("reductionRatio must be above 0.")
    speeds = _given(inputs, "motorAngularSpeed", "linearSpeed")
    if len(speeds) > 1:
        raise num.InputRangeError("Give at most one of motorAngularSpeed or linearSpeed.")
    steps = [step("travelPerRevolution", rule, "length", travel, "mm")]
    trace += f" = {shown('length', travel, 'mm')}"
    if not speeds:
        outputs = {
            "travelPerRevolution": out("length", travel, "mm"),
            "travelPerMotorRevolution": out("length", travel / ratio, "mm"),
        }
        if ratio != 1:
            steps.append(
                step("travelPerMotorRevolution", "s_rev/i", "length", travel / ratio, "mm")
            )
        return result(outputs, steps, trace)
    if speeds[0] == "motorAngularSpeed":
        motor = read(inputs, "motorAngularSpeed", "angularSpeed", minimum="non-negative")
        shaft = motor / ratio
        speed = shaft / TWO_PI * travel
        steps.append(step("driveShaftSpeed", "n = nM/i", "angularSpeed", shaft, "r/min"))
        steps.append(step("feedSpeed", "v = n·s_rev", "speed", speed, "mm/s"))
        trace += (
            f"; v = {shown('angularSpeed', motor, 'r/min')}/{ratio:g} × s_rev = "
            f"{shown('speed', speed, 'mm/s')}"
        )
    else:
        speed = read(inputs, "linearSpeed", "speed", minimum="non-negative")
        shaft = speed / travel * TWO_PI
        motor = shaft * ratio
        steps.append(step("driveShaftSpeed", "n = v/s_rev", "angularSpeed", shaft, "r/min"))
        steps.append(step("motorSpeed", "nM = n·i", "angularSpeed", motor, "r/min"))
        trace += (
            f"; n = {shown('speed', speed, 'mm/s')}/s_rev = "
            f"{shown('angularSpeed', shaft, 'r/min')}, nM = {shown('angularSpeed', motor, 'r/min')}"
        )
    outputs = {
        "travelPerRevolution": out("length", travel, "mm"),
        "travelPerMotorRevolution": out("length", travel / ratio, "mm"),
        "feedSpeed": out("speed", speed, "mm/s"),
        "driveShaftSpeed": out("angularSpeed", shaft, "r/min"),
        "motorSpeed": out("angularSpeed", motor, "r/min"),
    }
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "drive.linear-feed-speed.v1",
        "keywords": [
            "이송 속도",
            "이송속도",
            "직선 속도",
            "회전수",
            "회전당 이동량",
            "리드",
            "볼스크류 속도",
            "벨트 속도",
            "풀리",
            "피치원 지름",
            "랙",
            "피니언",
            "필요 회전수",
            "feed speed",
            "linear speed",
            "travel per revolution",
            "lead",
            "pulley",
            "rpm",
            "rack and pinion",
            "belt speed",
        ],
        "title": "회전수와 직선 이송 속도 (볼스크류·벨트·랙)",
        "titleEn": "Linear feed speed from rotational speed, and the speed needed for a feed",
        "domain": "모션 프로파일",
        "summary": "Travel per revolution of a ball screw (the lead), a pulley or pinion (π·d) or a timing belt or rack (pitch × teeth), the linear speed from the motor speed through an optional reduction, and the shaft and motor speed needed for a target linear speed.",
        "latex": r"s_{\mathrm{rev}}=P_h=\pi d=p\,z,\quad v=\frac{n_M}{i}\,s_{\mathrm{rev}},\quad n_M=\frac{v\,i}{s_{\mathrm{rev}}}",
        "sourceIds": source_ids("drive.linear-feed-speed.v1"),
        "assumptions": [
            "Give exactly one of lead Ph (ball or lead screw), pitchDiameter d (pulley, sprocket or pinion; d = module × teeth for a spur pinion) or toothPitch p with teeth z (timing belt pulley, or a pinion on a rack with p = π × module).",
            "Give at most one of motorAngularSpeed or linearSpeed; the other is calculated. Without either, only travelPerRevolution and travelPerMotorRevolution are returned. reductionRatio i (motor speed over drive-shaft speed) defaults to 1 for a direct drive.",
            "The drive is rigid and does not slip: belt stretch, lead error and backlash are not included, and the screw's critical speed and the motor's speed limit are not checked.",
        ],
        "contract": contract(),
        "inputs": {
            "lead": quantity("length", "m", required=False),
            "pitchDiameter": quantity("length", "m", required=False),
            "toothPitch": quantity("length", "m", required=False),
            "teeth": quantity("count", "1", required=False),
            "motorAngularSpeed": quantity("angularSpeed", "rad/s", required=False),
            "linearSpeed": quantity("speed", "m/s", required=False),
            "reductionRatio": optional_quantity("ratio", "1", 1),
        },
        "outputs": {
            "travelPerRevolution": quantity("length", "m"),
            "travelPerMotorRevolution": quantity("length", "m"),
            "feedSpeed": quantity("speed", "m/s", required=False),
            "driveShaftSpeed": quantity("angularSpeed", "rad/s", required=False),
            "motorSpeed": quantity("angularSpeed", "rad/s", required=False),
        },
        "calculate": _feed_speed,
    }
)


# --- motion.linear-move-time-profile.v1 --------------------------------------------------


def _profile_from_timing(inputs: dict[str, Any], distance: float, settling: float):
    total = read(inputs, "totalTime", "time")
    if inputs.get("accelerationTime") is None:
        raise num.InputRangeError("accelerationTime is needed with totalTime.")
    t_acc = read(inputs, "accelerationTime", "time")
    t_dec = read_optional(inputs, "decelerationTime", "time", t_acc)
    if t_dec <= 0:
        raise num.InputRangeError("decelerationTime must be above 0.")
    available = total - settling
    ramps = t_acc + t_dec
    tolerance = 8 * num.EPSILON * max(total, ramps + settling)
    if ramps > available + tolerance:
        raise num.InputRangeError(
            "totalTime must be at least settlingTime + accelerationTime + decelerationTime."
        )
    constant = max(0.0, available - ramps)
    peak = distance / (constant + ramps / 2)
    trace = (
        f"v = {shown('length', distance, 'mm')}/({shown('time', available, 's')} − "
        f"({shown('time', t_acc, 's')} + {shown('time', t_dec, 's')})/2) = "
        f"{shown('speed', peak, 'mm/s')}"
    )
    rule = "v = L/(t − ts − (ta + td)/2)"
    return peak, t_acc, t_dec, constant, rule, trace


def _profile_from_limits(inputs: dict[str, Any], distance: float):
    speed = read(inputs, "maximumSpeed", "speed")
    if inputs.get("maximumAcceleration") is None:
        raise num.InputRangeError("maximumAcceleration is needed with maximumSpeed.")
    acc = read(inputs, "maximumAcceleration", "acceleration")
    dec = read_optional(inputs, "maximumDeceleration", "acceleration", acc)
    if dec <= 0:
        raise num.InputRangeError("maximumDeceleration must be above 0.")
    ramp_distance = speed**2 / (2 * acc) + speed**2 / (2 * dec)
    if ramp_distance <= distance:
        peak = speed
        rule = "v = vmax (L ≥ v²/2a + v²/2d)"
    else:
        peak = math.sqrt(2 * distance * acc * dec / (acc + dec))
        rule = "v = √(2L·a·d/(a + d)) (L < v²/2a + v²/2d)"
    t_acc, t_dec = peak / acc, peak / dec
    constant = max(0.0, (distance - peak**2 / (2 * acc) - peak**2 / (2 * dec)) / peak)
    trace = (
        f"s_ramps = {shown('length', ramp_distance, 'mm')} vs L = "
        f"{shown('length', distance, 'mm')}: v = {shown('speed', peak, 'mm/s')}"
    )
    return peak, t_acc, t_dec, constant, rule, trace


def _move_time_profile(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    distance = read(inputs, "distance", "length")
    settling = read_optional(inputs, "settlingTime", "time", 0.0)
    if settling < 0:
        raise num.InputRangeError("settlingTime must be at least 0.")
    modes = _given(inputs, "totalTime", "maximumSpeed")
    if len(modes) != 1:
        raise num.InputRangeError(
            "Give exactly one of totalTime (with accelerationTime) or maximumSpeed (with "
            "maximumAcceleration)."
        )
    if modes[0] == "totalTime":
        extra = _given(inputs, "maximumAcceleration", "maximumDeceleration")
        if extra:
            raise num.InputRangeError(f"{extra[0]} is used only with maximumSpeed.")
        peak, t_acc, t_dec, constant, rule, trace = _profile_from_timing(inputs, distance, settling)
    else:
        extra = _given(inputs, "accelerationTime", "decelerationTime")
        if extra:
            raise num.InputRangeError(f"{extra[0]} is used only with totalTime.")
        peak, t_acc, t_dec, constant, rule, trace = _profile_from_limits(inputs, distance)
    move = t_acc + constant + t_dec
    total = move + settling
    acceleration, deceleration = peak / t_acc, peak / t_dec
    triangular = constant <= 1e-9 * move
    if triangular:
        constant = 0.0
    profile = "triangular" if triangular else "trapezoidal"
    outputs = {
        "profileType": text_value(profile),
        "peakSpeed": out("speed", peak, "mm/s"),
        "acceleration": out("acceleration", acceleration, "m/s²"),
        "deceleration": out("acceleration", deceleration, "m/s²"),
        "accelerationTime": out("time", t_acc, "s"),
        "constantTime": out("time", constant, "s"),
        "decelerationTime": out("time", t_dec, "s"),
        "moveTime": out("time", move, "s"),
        "positioningTime": out("time", total, "s"),
    }
    steps = [
        step("peakSpeed", rule, "speed", peak, "mm/s"),
        step("accelerationTime", "ta = v/a", "time", t_acc, "s"),
        step("constantTime", "tc = (L − v·ta/2 − v·td/2)/v", "time", constant, "s"),
        step("acceleration", "a = v/ta", "acceleration", acceleration, "m/s²"),
        step("deceleration", "d = v/td", "acceleration", deceleration, "m/s²"),
        step("positioningTime", "ta + tc + td + ts", "time", total, "s"),
    ]
    trace += (
        f"; a = {shown('acceleration', acceleration, 'm/s²')}, "
        f"t = {shown('time', total, 's')} ({profile})"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "motion.linear-move-time-profile.v1",
        "keywords": [
            "이동 시간",
            "위치결정 시간",
            "가감속 시간",
            "최고 속도",
            "최대 속도",
            "가속도",
            "사다리꼴",
            "삼각형",
            "속도 선도",
            "최소 이동 시간",
            "직선축",
            "move time",
            "positioning time",
            "acceleration time",
            "peak speed",
            "trapezoidal profile",
            "triangular profile",
            "minimum move time",
        ],
        "title": "직선축 이동 시간에서 최고 속도·가속도 (또는 최소 이동 시간)",
        "titleEn": "Linear axis move profile: peak speed and acceleration from the move time, or the shortest move time",
        "domain": "모션 프로파일",
        "summary": "Rest-to-rest move of a linear axis with constant acceleration: from the distance, the total time and the acceleration (and deceleration) time, the peak speed and the acceleration; or, from the speed and acceleration limits, the shortest move time and whether the profile is trapezoidal or triangular.",
        "latex": r"v_p=\frac{L}{t-t_s-\frac{t_a+t_d}{2}},\quad a=\frac{v_p}{t_a};\qquad t_{\min}=\frac{L}{v}+\frac{v}{2a}+\frac{v}{2d}\ \text{or}\ v_p=\sqrt{\frac{2Lad}{a+d}}",
        "sourceIds": source_ids("motion.linear-move-time-profile.v1"),
        "assumptions": [
            "Starts and ends at rest with constant acceleration and deceleration; jerk limits (S-curves) are not applied. distance is the move length, without direction.",
            "Give exactly one of totalTime (with accelerationTime, and decelerationTime if it differs; it defaults to accelerationTime) or maximumSpeed (with maximumAcceleration, and maximumDeceleration if it differs).",
            "With totalTime the ramps must fit: ta + td ≤ t − ts. When they fill it exactly (ta = td = t/2 with no settling) the profile is triangular and the peak speed is 2L/t.",
            "With the limits, the axis reaches maximumSpeed only if the distance allows it; otherwise the move is triangular and its peak speed stays below the limit.",
            "settlingTime (default 0) is added after the move; positioningTime includes it and moveTime does not. The rotary counterpart is motion.peak-speed-from-angular-timing.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "distance": quantity("length", "m"),
            "totalTime": quantity("time", "s", required=False),
            "accelerationTime": quantity("time", "s", required=False),
            "decelerationTime": _copy_of("time", "s", "accelerationTime"),
            "maximumSpeed": quantity("speed", "m/s", required=False),
            "maximumAcceleration": quantity("acceleration", "m/s²", required=False),
            "maximumDeceleration": _copy_of("acceleration", "m/s²", "maximumAcceleration"),
            "settlingTime": optional_quantity("time", "s", 0),
        },
        "outputs": {
            "profileType": {
                **text_output(),
                "allowedValues": ["trapezoidal", "triangular"],
            },
            "peakSpeed": quantity("speed", "m/s"),
            "acceleration": quantity("acceleration", "m/s²"),
            "deceleration": quantity("acceleration", "m/s²"),
            "accelerationTime": quantity("time", "s"),
            "constantTime": quantity("time", "s"),
            "decelerationTime": quantity("time", "s"),
            "moveTime": quantity("time", "s"),
            "positioningTime": quantity("time", "s"),
        },
        "calculate": _move_time_profile,
    }
)


# --- ballscrew.axis-acceleration-torque.v1 -----------------------------------------------


def _screw_inertia(inputs: dict[str, Any], constant_speed: bool) -> tuple[float | None, str]:
    """Js and its rule; ``None`` when the axis does not accelerate and no screw data is given,
    since the inertia then has no torque to contribute."""
    has_inertia = inputs.get("screwInertia") is not None
    has_size = inputs.get("screwDiameter") is not None or inputs.get("screwLength") is not None
    if constant_speed and not has_inertia and not has_size:
        return None, "Js not needed (a = 0)"
    if has_inertia == has_size:
        raise num.InputRangeError(
            "Give exactly one of screwInertia or screwDiameter with screwLength."
        )
    if has_inertia:
        return read(inputs, "screwInertia", "inertia", minimum="non-negative"), "Js (given)"
    if inputs.get("screwDiameter") is None or inputs.get("screwLength") is None:
        raise num.InputRangeError("screwDiameter and screwLength must be given together.")
    diameter = read(inputs, "screwDiameter", "length")
    length = read(inputs, "screwLength", "length")
    density = read_optional(inputs, "screwDensity", "density", STEEL_DENSITY)
    if density <= 0:
        raise num.InputRangeError("screwDensity must be above 0.")
    return math.pi * density * diameter**4 * length / 32, "Js = π·ρ·D⁴·L/32"


def _ballscrew_acceleration_torque(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    mass = read(inputs, "movingMass", "mass")
    lead = read(inputs, "lead", "length")
    efficiency = _efficiency(inputs, "efficiency")
    speeds = _given(inputs, "linearSpeed", "motorAngularSpeed")
    if len(speeds) > 1:
        raise num.InputRangeError(
            "Give linearSpeed or motorAngularSpeed (with the lead), not both."
        )
    top_speed = motor_speed = None
    if speeds == ["linearSpeed"]:
        top_speed = read(inputs, "linearSpeed", "speed", minimum="non-negative")
        motor_speed = TWO_PI * top_speed / lead
    elif speeds == ["motorAngularSpeed"]:
        motor_speed = read(inputs, "motorAngularSpeed", "angularSpeed", minimum="non-negative")
        top_speed = motor_speed * lead / TWO_PI
    accel, derived = acceleration_from_time(
        inputs,
        "linearAcceleration",
        top_speed,
        "linearSpeed, or motorAngularSpeed with the lead",
        required=False,
    )
    if accel is None:
        accel = 0.0  # neither linearAcceleration nor accelerationTime: constant speed
    frictions = _given(inputs, "frictionCoefficient", "frictionForce")
    if len(frictions) > 1:
        raise num.InputRangeError("Give at most one of frictionCoefficient or frictionForce.")
    if frictions == ["frictionCoefficient"]:
        mu = read(inputs, "frictionCoefficient", "ratio", minimum="non-negative")
        friction = mu * mass * STANDARD_GRAVITY
        friction_rule = "Ff = μ·m·g"
    elif frictions == ["frictionForce"]:
        friction = read(inputs, "frictionForce", "force", minimum="non-negative")
        friction_rule = "Ff (given)"
    else:
        friction, friction_rule = 0.0, "Ff = 0 (not given)"
    external = read_optional(inputs, "externalForce", "force", 0.0)
    preload_torque = read_optional(inputs, "preloadTorque", "torque", 0.0)
    if preload_torque < 0:
        raise num.InputRangeError("preloadTorque must be at least 0.")
    screw_given, screw_rule = _screw_inertia(inputs, accel == 0)
    screw = 0.0 if screw_given is None else screw_given
    coupling = read_optional(inputs, "couplingInertia", "inertia", 0.0)
    motor = read_optional(inputs, "motorInertia", "inertia", 0.0)
    if coupling < 0 or motor < 0:
        raise num.InputRangeError("couplingInertia and motorInertia must be at least 0.")
    axial = friction + external
    alpha = TWO_PI * accel / lead
    load_torque = axial * lead / (TWO_PI * efficiency) + preload_torque
    linear_inertia = mass * (lead / TWO_PI) ** 2
    rotary_inertia = screw + coupling + motor
    linear_torque = linear_inertia * alpha
    rotary_torque = rotary_inertia * alpha
    inertia_torque = linear_torque + rotary_torque
    accel_torque = load_torque + inertia_torque
    decel_torque = load_torque - inertia_torque
    outputs: dict[str, Any] = {}
    speed_steps = []
    if top_speed is not None:
        outputs["linearSpeed"] = out("speed", top_speed, "mm/s")
        outputs["motorAngularSpeed"] = out("angularSpeed", motor_speed, "r/min")
        rule = "v = n·Ph" if speeds == ["motorAngularSpeed"] else "n = v/Ph"
        name, kind, value, unit = (
            ("linearSpeed", "speed", top_speed, "mm/s")
            if speeds == ["motorAngularSpeed"]
            else ("motorAngularSpeed", "angularSpeed", motor_speed, "r/min")
        )
        speed_steps.append(step(name, rule, kind, value, unit))
    if derived:
        outputs["linearAcceleration"] = out("acceleration", accel, "m/s²")
        speed_steps.append(acceleration_step("linearAcceleration", accel))
    outputs |= {
        "angularAcceleration": out("angularAcceleration", alpha, "rad/s²"),
        "frictionForce": out("force", friction, "N"),
        "axialForce": out("force", axial, "N"),
        "loadTorque": out("torque", load_torque, "N·m"),
    }
    if screw_given is not None:
        outputs["screwInertia"] = out("inertia", screw, "kg·cm²")
    outputs["linearMassInertia"] = out("inertia", linear_inertia, "kg·cm²")
    if screw_given is not None:
        outputs["totalInertia"] = out("inertia", linear_inertia + rotary_inertia, "kg·cm²")
    outputs |= {
        "linearInertiaTorque": out("torque", linear_torque, "N·m"),
        "rotaryInertiaTorque": out("torque", rotary_torque, "N·m"),
        "inertiaTorque": out("torque", inertia_torque, "N·m"),
        "accelerationTorque": out("torque", accel_torque, "N·m"),
        "decelerationTorque": out("torque", decel_torque, "N·m"),
    }
    screw_step = (
        []
        if screw_given is None
        else [step("screwInertia", screw_rule, "inertia", screw, "kg·cm²")]
    )
    steps = [
        *speed_steps,
        step("angularAcceleration", "ω′ = 2π·a/Ph", "angularAcceleration", alpha, "rad/s²"),
        step("frictionForce", friction_rule, "force", friction, "N"),
        step("loadTorque", "T1 = (Ff + Fext)·Ph/(2π·η) + Tp", "torque", load_torque, "N·m"),
        *screw_step,
        step("linearMassInertia", "JL = m·(Ph/2π)²", "inertia", linear_inertia, "kg·cm²"),
        step("linearInertiaTorque", "JL·ω′ = m·a·Ph/(2π)", "torque", linear_torque, "N·m"),
        step("rotaryInertiaTorque", "(Js + Jc + Jm)·ω′", "torque", rotary_torque, "N·m"),
        step("accelerationTorque", "Tk = T1 + J·ω′", "torque", accel_torque, "N·m"),
        step("decelerationTorque", "Tg = T1 − J·ω′", "torque", decel_torque, "N·m"),
    ]
    trace = (
        (
            f"a = {shown('speed', top_speed, 'mm/s')}/"
            f"{shown('time', read(inputs, 'accelerationTime', 'time'), 's')} = "
            f"{shown('acceleration', accel, 'm/s²')}; "
            if derived
            else ""
        )
        + f"ω′ = 2π×{shown('acceleration', accel, 'm/s²')}/{shown('length', lead, 'mm')} = "
        f"{shown('angularAcceleration', alpha, 'rad/s²')}; T1 = "
        f"{shown('force', axial, 'N')}×{shown('length', lead, 'mm')}/(2π×{efficiency:g}) = "
        f"{shown('torque', load_torque, 'N·m')}; J = {shown('inertia', linear_inertia, 'kg·cm²')}"
        f" + {shown('inertia', rotary_inertia, 'kg·cm²')}; Tk = "
        f"{shown('torque', accel_torque, 'N·m')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "ballscrew.axis-acceleration-torque.v1",
        "keywords": [
            "볼스크류",
            "가속",
            "관성",
            "스크류 관성",
            "각가속도",
            "감속",
            "모터 선정",
            "ball screw",
            "acceleration",
            "inertia",
            "screw inertia",
            "angular acceleration",
            "motor sizing",
        ],
        "title": "볼스크류축 가속 토크·모터 토크 (부하·관성 토크 한 번에)",
        "titleEn": "Ball screw axis motor torque during acceleration (load and inertia torque in one step)",
        "domain": "볼스크류",
        "summary": "Motor torque of a directly driven ball screw axis while it accelerates: the angular acceleration 2π·a/Ph, the load torque from friction and external force through the screw efficiency, the inertia torque of the moving mass and of the screw, coupling and motor, and their total, plus the torque while decelerating.",
        "latex": r"\dot\omega=\frac{2\pi a}{P_h},\quad T_1=\frac{(\mu mg+F_{\mathrm{ext}})P_h}{2\pi\eta}+T_p,\quad J=m\left(\frac{P_h}{2\pi}\right)^2+J_s+J_c+J_m,\quad J_s=\frac{\pi\rho D^4L}{32},\quad T_k=T_1+J\dot\omega,\quad T_g=T_1-J\dot\omega",
        "sourceIds": source_ids("ballscrew.axis-acceleration-torque.v1"),
        "assumptions": [
            "Screw driven directly or through a rigid coupling (no gear stage); for a reduction, reflect the load to the motor first (servo.inertia-ratio.v1, gearbox.kinematics.v1).",
            "Give at most one of frictionCoefficient μ (guide friction, Ff = μ·m·g) or frictionForce; without either the guide friction is 0. externalForce (default 0) is any other axial force, such as a cutting or pressing force; for a vertical axis put the weight m·g there and leave friction out.",
            "The load torque is divided by the screw efficiency η (0.9 to 0.95 for ball screws), as in the THK and NSK catalogues; the inertia torque of the moving mass is not, so the result matches their equations rather than ballscrew.load-torque.v2 with accelerationForce.",
            "At constant speed (linearAcceleration 0) the screw inertia is not needed: without screwInertia or screwDiameter and screwLength the result is the load torque, with the inertia torques 0 and screwInertia and totalInertia left out. When the axis accelerates, give exactly one of screwInertia Js or screwDiameter with screwLength; the latter treats the shaft as a solid cylinder of its nominal diameter, π·ρ·D⁴·L/32, with screwDensity defaulting to 7850 kg/m³ for steel. couplingInertia and motorInertia default to 0; add the motor rotor inertia to get the motor's own share.",
            "preloadTorque (default 0) is the nut preload torque plus any support-bearing and seal friction, added to the load torque. decelerationTorque is negative when the drive must brake.",
            "Without linearAcceleration or accelerationTime the axis moves at constant speed: the acceleration is taken as 0, so the inertia torques are 0 and accelerationTorque equals loadTorque.",
            "Instead of linearAcceleration, give accelerationTime with the top speed, as linearSpeed or as motorAngularSpeed (rpm of the screw, v = n·Ph); the acceleration is then a = v/t, constant from rest to the top speed, and is reported as linearAcceleration. A speed given alone is converted to the other (n = v/Ph) and reported; it does not change the torques.",
        ],
        "contract": contract(),
        "inputs": {
            "movingMass": quantity("mass", "kg"),
            "lead": quantity("length", "m"),
            "efficiency": quantity("ratio", "1"),
            "linearAcceleration": quantity("acceleration", "m/s²", required=False),
            "accelerationTime": quantity("time", "s", required=False),
            "linearSpeed": quantity("speed", "m/s", required=False),
            "motorAngularSpeed": quantity("angularSpeed", "rad/s", required=False),
            "frictionCoefficient": quantity("ratio", "1", required=False),
            "frictionForce": quantity("force", "N", required=False),
            "externalForce": optional_quantity("force", "N", 0),
            "preloadTorque": optional_quantity("torque", "N·m", 0),
            "screwInertia": quantity("inertia", "kg·m²", required=False),
            "screwDiameter": quantity("length", "m", required=False),
            "screwLength": quantity("length", "m", required=False),
            "screwDensity": optional_quantity("density", "kg/m³", STEEL_DENSITY),
            "couplingInertia": optional_quantity("inertia", "kg·m²", 0),
            "motorInertia": optional_quantity("inertia", "kg·m²", 0),
        },
        "outputs": {
            "linearSpeed": quantity("speed", "m/s", required=False),
            "motorAngularSpeed": quantity("angularSpeed", "rad/s", required=False),
            "linearAcceleration": quantity("acceleration", "m/s²", required=False),
            "angularAcceleration": quantity("angularAcceleration", "rad/s²"),
            "frictionForce": quantity("force", "N"),
            "axialForce": quantity("force", "N"),
            "loadTorque": quantity("torque", "N·m"),
            "screwInertia": quantity("inertia", "kg·m²", required=False),
            "linearMassInertia": quantity("inertia", "kg·m²"),
            "totalInertia": quantity("inertia", "kg·m²", required=False),
            "linearInertiaTorque": quantity("torque", "N·m"),
            "rotaryInertiaTorque": quantity("torque", "N·m"),
            "inertiaTorque": quantity("torque", "N·m"),
            "accelerationTorque": quantity("torque", "N·m"),
            "decelerationTorque": quantity("torque", "N·m"),
        },
        "calculate": _ballscrew_acceleration_torque,
    }
)


# --- mechanics.gd2-inertia.v1 ------------------------------------------------------------


def _gd2_inertia(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    given = _given(inputs, "gd2", "momentOfInertia")
    if len(given) != 1:
        raise num.InputRangeError("Give exactly one of gd2 or momentOfInertia.")
    if given[0] == "gd2":
        gd2 = read(inputs, "gd2", "inertia")
        inertia = gd2 / 4
        steps = [step("momentOfInertia", "J = GD²/4", "inertia", inertia, "kg·m²")]
        trace = f"J = {shown('inertia', gd2, 'kg·m²')}/4 = {shown('inertia', inertia, 'kg·m²')}"
    else:
        inertia = read(inputs, "momentOfInertia", "inertia")
        gd2 = 4 * inertia
        steps = [step("gd2", "GD² = 4·J", "inertia", gd2, "kg·m²")]
        trace = f"GD² = 4×{shown('inertia', inertia, 'kg·m²')} = {shown('inertia', gd2, 'kg·m²')}"
    outputs = {
        "momentOfInertia": out("inertia", inertia, "kg·m²"),
        "gd2": out("inertia", gd2, "kg·m²"),
    }
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "mechanics.gd2-inertia.v1",
        "keywords": [
            "GD2",
            "GD²",
            "플라이휠 효과",
            "관성 모멘트",
            "관성모멘트",
            "환산",
            "모터 카탈로그",
            "감속기 카탈로그",
            "kgf·m²",
            "flywheel effect",
            "moment of inertia",
            "inertia conversion",
            "WR2",
        ],
        "title": "GD²와 관성 모멘트 J 환산 (J = GD²/4)",
        "titleEn": "GD² (flywheel effect) to moment of inertia and back",
        "domain": "공통 역학",
        "summary": "Converts the GD² (flywheel effect) printed in Korean and Japanese motor and reducer catalogues to the moment of inertia J = GD²/4 in kg·m², or a moment of inertia back to GD².",
        "latex": r"J=\frac{GD^2}{4},\quad GD^2=4J",
        "sourceIds": source_ids("mechanics.gd2-inertia.v1"),
        "assumptions": [
            "GD² is the weight times the square of the diameter of gyration in gravitational units (kgf·m²). Its number equals that of mass × diameter² in kg·m², so enter it with the unit kg·m² (for example a catalogue's 0.12 kgf·m² as 0.12 kg·m²); J = GD²/4 then comes out in kg·m².",
            "Give exactly one of gd2 or momentOfInertia. A GD² quoted in N·m² must first be divided by g = 9.80665 m/s².",
            "J here is the mass moment of inertia about the rotation axis, the value servo and reducer formulas use (for example servo.inertia-ratio.v1).",
        ],
        "contract": contract(),
        "inputs": {
            "gd2": quantity("inertia", "kg·m²", required=False),
            "momentOfInertia": quantity("inertia", "kg·m²", required=False),
        },
        "outputs": {
            "momentOfInertia": quantity("inertia", "kg·m²"),
            "gd2": quantity("inertia", "kg·m²"),
        },
        "calculate": _gd2_inertia,
    }
)


# --- joint.bolt-group-direct-shear.v1 ----------------------------------------------------

SHEAR_PLANES = {"single": 1, "double": 2}


def _bolt_group_shear(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    count = read(inputs, "boltCount", "count")
    if not num.is_integer(count):
        raise num.InputRangeError("boltCount must be a whole number of at least 1.")
    load = read(inputs, "shearLoad", "force")
    planes = SHEAR_PLANES[read_choice(inputs, "shearPlanes", list(SHEAR_PLANES))]
    sections = _given(inputs, "shankDiameter", "tensileStressArea", "minorDiameterExternal")
    if len(sections) != 1:
        raise num.InputRangeError(
            "Give exactly one of shankDiameter (plain shank in the shear plane), "
            "tensileStressArea or minorDiameterExternal (threads in the shear plane)."
        )
    if sections[0] == "tensileStressArea":
        area = read(inputs, "tensileStressArea", "area")
        area_rule = "A = As"
    else:
        diameter = read(inputs, sections[0], "length")
        area = math.pi * diameter**2 / 4
        area_rule = "A = π·d²/4" if sections[0] == "shankDiameter" else "A = π·d3²/4"
    strengths = _given(inputs, "yieldStrength", "shearStrength")
    if len(strengths) > 1:
        raise num.InputRangeError("Give at most one of yieldStrength or shearStrength.")
    per_bolt = load / count
    stress = per_bolt / (planes * area)
    outputs = {
        "loadPerBolt": out("force", per_bolt, "kN"),
        "shearAreaPerPlane": out("area", area, "mm²"),
        "shearStress": out("stress", stress, "MPa"),
    }
    steps = [
        step("loadPerBolt", "F1 = V/n", "force", per_bolt, "kN"),
        step("shearAreaPerPlane", area_rule, "area", area, "mm²"),
        step("shearStress", "τ = F1/(m·A)", "stress", stress, "MPa"),
    ]
    trace = (
        f"F1 = {shown('force', load, 'kN')}/{count:g} = {shown('force', per_bolt, 'kN')}; "
        f"τ = F1/({planes}×{shown('area', area, 'mm²')}) = {shown('stress', stress, 'MPa')}"
    )
    if strengths:
        if strengths[0] == "yieldStrength":
            strength = SHEAR_YIELD * read(inputs, "yieldStrength", "stress")
            strength_rule = "Ssy = 0.577·Sy"
        else:
            strength = read(inputs, "shearStrength", "stress")
            strength_rule = "Ssy (given)"
        safety = strength / stress
        outputs["shearStrength"] = out("stress", strength, "MPa")
        outputs["safetyFactor"] = out("ratio", safety, "1")
        steps.append(step("shearStrength", strength_rule, "stress", strength, "MPa"))
        steps.append(step("safetyFactor", "n = Ssy/τ", "ratio", safety, "1"))
        trace += f"; n = {shown('stress', strength, 'MPa')}/τ = {safety:.4g}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "joint.bolt-group-direct-shear.v1",
        "keywords": [
            "볼트",
            "볼트 전단",
            "전단 볼트",
            "볼트 그룹",
            "볼트 개수",
            "볼트당 하중",
            "전단응력",
            "단일전단",
            "이중전단",
            "전단 안전율",
            "bolt shear",
            "bolt group",
            "shear per bolt",
            "single shear",
            "double shear",
            "shear stress",
        ],
        "title": "볼트 그룹의 직접 전단 (볼트당 하중·전단응력·안전율)",
        "titleEn": "Bolt group in direct shear: load per bolt, shear stress and safety factor",
        "domain": "체결",
        "summary": "Equal bolts sharing a shear load through the group's centroid: the load per bolt, the average shear stress over the shank or thread section in single or double shear, and the safety factor against the shear strength 0.577·Sy (or a given shear strength).",
        "latex": r"F_1=\frac{V}{n},\quad \tau=\frac{F_1}{m\,A},\quad S_{sy}=0.577S_y,\quad n_s=\frac{S_{sy}}{\tau}",
        "sourceIds": source_ids("joint.bolt-group-direct-shear.v1"),
        "assumptions": [
            "The load passes through the centroid of n equal bolts and is shared equally; for an eccentric load add the secondary shear, and for a preloaded friction-grip joint use joint.friction-slip-minimum-fasteners.v1.",
            "Give exactly one section: shankDiameter when the plain shank lies in the shear plane, or tensileStressArea or minorDiameterExternal (the root diameter d3) when the threads do; lookup_standard('M10') gives both thread values. shearPlanes is single (default) or double.",
            "Give at most one strength: yieldStrength (for example lookup_standard('8.8') → 640 MPa), taken as Ssy = 0.577·Sy by the distortion-energy theory, or shearStrength directly. Without either only the load and stress are returned.",
            "Bearing on the plates, edge tear-out and bending of long bolts are not checked; see key.pin-shear-bearing.v1 for bearing on the plate thickness.",
        ],
        "contract": contract(),
        "inputs": {
            "boltCount": quantity("count", "1"),
            "shearLoad": quantity("force", "N"),
            "shankDiameter": quantity("length", "m", required=False),
            "tensileStressArea": quantity("area", "m²", required=False),
            "minorDiameterExternal": quantity("length", "m", required=False),
            "shearPlanes": choice(
                list(SHEAR_PLANES), required=False, default={"kind": "literal", "value": "single"}
            ),
            "yieldStrength": quantity("stress", "Pa", required=False),
            "shearStrength": quantity("stress", "Pa", required=False),
        },
        "outputs": {
            "loadPerBolt": quantity("force", "N"),
            "shearAreaPerPlane": quantity("area", "m²"),
            "shearStress": quantity("stress", "Pa"),
            "shearStrength": quantity("stress", "Pa", required=False),
            "safetyFactor": quantity("ratio", "1", required=False),
        },
        "calculate": _bolt_group_shear,
    }
)
