"""Power screws, bolted-joint stiffness and preload, keys, pins and welds."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value
from .design_common import (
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
    source_ids,
    step,
    text_output,
)
from .helpers import register_formula

SQRT3 = math.sqrt(3.0)
# Shear yield strength from the distortion-energy theory, Ssy = 0.577·Sy.
SHEAR_YIELD = 0.577
# Fillet weld throat as a fraction of the leg size for a 45° fillet.
THROAT = 0.707


def _copy_of(kind: str, unit: str, source: str) -> dict[str, Any]:
    return quantity(kind, unit, required=False, default={"kind": "copy", "from": source})


def _optional_choice(values: list[str], default: str) -> dict[str, Any]:
    return choice(values, required=False, default={"kind": "literal", "value": default})


# --- screw.power-screw-torque.v1 ---------------------------------------------------------


def _power_screw_torque(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    # Without the load the geometry, efficiency and self-locking (all independent of the
    # load) are the answer; they are worked out per newton of load.
    has_load = inputs.get("axialLoad") is not None
    load = read(inputs, "axialLoad", "force") if has_load else 1.0
    major = read(inputs, "majorDiameter", "length")
    pitch = read(inputs, "pitch", "length")
    starts = read_optional(inputs, "threadStarts", "count", 1.0)
    thread_angle = read_optional(inputs, "threadAngle", "angle", 0.0)
    friction = read(inputs, "threadFriction", "ratio", minimum="non-negative")
    collar_friction = read_optional(inputs, "collarFriction", "ratio", 0.0)
    collar_diameter = read_optional(inputs, "collarMeanDiameter", "length", 0.0)
    if starts < 1 or starts != int(starts):
        raise num.InputRangeError("threadStarts must be a whole number of at least 1.")
    if pitch >= major:
        raise num.InputRangeError("pitch must be smaller than majorDiameter.")
    if not 0 <= thread_angle <= math.radians(60):
        raise num.InputRangeError(
            "threadAngle is the included thread angle (0 for square, 29° for Acme, 30° for "
            "metric trapezoidal); it must lie between 0 and 60°."
        )
    if collar_friction < 0 or collar_diameter < 0:
        raise num.InputRangeError("collarFriction and collarMeanDiameter must be at least 0.")
    mean = major - pitch / 2
    root = major - pitch
    lead = starts * pitch
    lead_angle = math.atan(lead / (math.pi * mean))
    sec = 1 / math.cos(thread_angle / 2)
    raise_den = math.pi * mean - friction * lead * sec
    if raise_den <= 0:
        raise num.InputRangeError(
            "The thread friction is too high for this lead: the screw cannot raise the load "
            "(π·dm − f·l·sec α ≤ 0). Check threadFriction and the lead."
        )
    thread_raise = load * mean / 2 * (lead + math.pi * friction * mean * sec) / raise_den
    lower_den = math.pi * mean + friction * lead * sec
    thread_lower = load * mean / 2 * (math.pi * friction * mean * sec - lead) / lower_den
    collar = load * collar_friction * collar_diameter / 2
    raising = thread_raise + collar
    lowering = thread_lower + collar
    ideal = load * lead / (2 * math.pi)
    efficiency = ideal / raising
    thread_efficiency = ideal / thread_raise
    locking = "yes" if thread_lower > 0 else "no"
    outputs = {
        "meanDiameter": out("length", mean, "mm"),
        "rootDiameter": out("length", root, "mm"),
        "lead": out("length", lead, "mm"),
        "leadAngle": out("angle", lead_angle, "deg"),
    }
    if has_load:
        outputs |= {
            "threadRaisingTorque": out("torque", thread_raise, "N·m"),
            "collarTorque": out("torque", collar, "N·m"),
            "raisingTorque": out("torque", raising, "N·m"),
            "threadLoweringTorque": out("torque", thread_lower, "N·m"),
            "loweringTorque": out("torque", lowering, "N·m"),
        }
    outputs |= {
        "efficiency": out("ratio", efficiency, "1"),
        "threadEfficiency": out("ratio", thread_efficiency, "1"),
        "selfLocking": text_value(locking),
    }
    torque_steps = (
        [
            step(
                "threadRaisingTorque",
                "F·dm/2·(l + π·f·dm·sec α)/(π·dm − f·l·sec α)",
                "torque",
                thread_raise,
                "N·m",
            ),
            step(
                "threadLoweringTorque",
                "F·dm/2·(π·f·dm·sec α − l)/(π·dm + f·l·sec α)",
                "torque",
                thread_lower,
                "N·m",
            ),
            step("collarTorque", "F·fc·dc/2", "torque", collar, "N·m"),
            step("raisingTorque", "T_thread + T_c", "torque", raising, "N·m"),
            step("loweringTorque", "T_thread,L + T_c", "torque", lowering, "N·m"),
        ]
        if has_load
        else []
    )
    steps = [
        step("meanDiameter", "dm = d − p/2", "length", mean, "mm"),
        step("lead", "l = n·p", "length", lead, "mm"),
        *torque_steps,
        step("efficiency", "F·l/(2π·T_R)", "ratio", efficiency, "1"),
    ]
    torques = (
        f"T_R = {shown('torque', thread_raise, 'N·m')} + {shown('torque', collar, 'N·m')} = "
        f"{shown('torque', raising, 'N·m')}; T_L = {shown('torque', lowering, 'N·m')}; "
        if has_load
        else ""
    )
    trace = (
        f"dm = {shown('length', mean, 'mm')}, l = {shown('length', lead, 'mm')}; "
        f"{torques}e = {efficiency:.4g}; self-locking: {locking}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "screw.power-screw-torque.v1",
        "keywords": [
            "나사",
            "운동용",
            "토크",
            "올림",
            "내림",
            "사각나사",
            "애크미",
            "사다리꼴나사",
            "운동용나사",
            "이송나사",
            "잭",
            "리드",
            "리드각",
            "자립",
            "자립조건",
            "칼라",
            "올림토크",
            "내림토크",
            "효율",
            "lead screw",
            "acme",
            "trapezoidal",
            "jack",
            "self-locking",
            "collar",
        ],
        "title": "운동용 나사 올림·내림 토크와 효율",
        "titleEn": "Power screw raising and lowering torque, efficiency and self-locking",
        "domain": "체결",
        "summary": "Torque to raise and to lower an axial load with a square, Acme or trapezoidal power screw, with optional thrust-collar friction, plus the overall and thread-only efficiency and whether the thread is self-locking.",
        "latex": r"T_R=\frac{F d_m}{2}\,\frac{l+\pi f d_m\sec\alpha}{\pi d_m-f l\sec\alpha}+\frac{F f_c d_c}{2},\quad T_L=\frac{F d_m}{2}\,\frac{\pi f d_m\sec\alpha-l}{\pi d_m+f l\sec\alpha}+\frac{F f_c d_c}{2},\quad e=\frac{F l}{2\pi T_R},\quad d_m=d-\frac{p}{2},\ l=n p",
        "sourceIds": source_ids("screw.power-screw-torque.v1"),
        "assumptions": [
            "Sliding-friction power screw (square, Acme or trapezoidal thread); ball screws are covered by the ballscrew.* formulas.",
            "Mean diameter is taken as dm = d − p/2 and root diameter as d − p, which holds for the basic square and Acme profiles whose thread depth is half the pitch.",
            "threadAngle is the included angle 2α: 0 for a square thread (default), 29° for Acme, 30° for ISO metric trapezoidal. Thread friction is raised by sec α on both raising and lowering.",
            "The collar torque F·fc·dc/2 treats the thrust collar as a sliding washer loaded at its mean diameter; leave collarFriction at 0 when the collar runs on a rolling thrust bearing.",
            "selfLocking is judged on the thread alone (lowering thread torque greater than 0, i.e. f·sec α > tan λ); collar friction helps further, but vibration can still let a marginal screw back-drive.",
            "Friction coefficients are steady sliding values; starting friction is higher. Use screw.power-screw-thread-stresses.v1 for the body and thread stresses with the torque found here.",
            "axialLoad is optional: without it the geometry, efficiency, threadEfficiency and selfLocking are given (none of them depends on the load), and the raising, lowering and collar torques, which need the load, are left out.",
        ],
        "contract": contract(),
        "inputs": {
            "axialLoad": quantity("force", "N", required=False),
            "majorDiameter": quantity("length", "m"),
            "pitch": quantity("length", "m"),
            "threadStarts": optional_quantity("count", "1", 1),
            "threadAngle": optional_quantity("angle", "rad", 0),
            "threadFriction": quantity("ratio", "1"),
            "collarFriction": optional_quantity("ratio", "1", 0),
            "collarMeanDiameter": optional_quantity("length", "m", 0),
        },
        "outputs": {
            "meanDiameter": quantity("length", "m"),
            "rootDiameter": quantity("length", "m"),
            "lead": quantity("length", "m"),
            "leadAngle": quantity("angle", "rad"),
            "threadRaisingTorque": quantity("torque", "N·m", required=False),
            "collarTorque": quantity("torque", "N·m", required=False),
            "raisingTorque": quantity("torque", "N·m", required=False),
            "threadLoweringTorque": quantity("torque", "N·m", required=False),
            "loweringTorque": quantity("torque", "N·m", required=False),
            "efficiency": quantity("ratio", "1"),
            "threadEfficiency": quantity("ratio", "1"),
            "selfLocking": text_output(),
        },
        "calculate": _power_screw_torque,
    }
)


# --- screw.power-screw-thread-stresses.v1 ------------------------------------------------


def _power_screw_stresses(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    load = read(inputs, "axialLoad", "force")
    torque = read(inputs, "bodyTorque", "torque", minimum="non-negative")
    major = read(inputs, "majorDiameter", "length")
    pitch = read(inputs, "pitch", "length")
    share = read_optional(inputs, "firstThreadShare", "ratio", 0.38)
    sense = read_choice(inputs, "axialSense", ["compression", "tension"])
    if pitch >= major:
        raise num.InputRangeError("pitch must be smaller than majorDiameter.")
    if not 0 < share <= 1:
        raise num.InputRangeError("firstThreadShare must be greater than 0 and at most 1.")
    root = major - pitch
    mean = major - pitch / 2
    thread_load = share * load
    shear = 16 * torque / (math.pi * root**3)
    axial = (-1 if sense == "compression" else 1) * 4 * load / (math.pi * root**2)
    bearing = 2 * thread_load / (math.pi * mean * pitch)
    bending = 6 * thread_load / (math.pi * root * pitch)
    # Thread-root element: σx = root bending, σy = axial body stress, σz = 0, τyz = torsion.
    von_mises = math.sqrt(((bending - axial) ** 2 + axial**2 + bending**2 + 6 * shear**2) / 2)
    centre = axial / 2
    radius = math.hypot(axial / 2, shear)
    principal = sorted([bending, centre + radius, centre - radius])
    max_shear = (principal[2] - principal[0]) / 2
    outputs = {
        "rootDiameter": out("length", root, "mm"),
        "meanDiameter": out("length", mean, "mm"),
        "bodyShearStress": out("stress", shear, "MPa"),
        "bodyAxialStress": out("stress", axial, "MPa"),
        "threadBearingStress": out("stress", bearing, "MPa"),
        "threadRootBendingStress": out("stress", bending, "MPa"),
        "vonMisesStress": out("stress", von_mises, "MPa"),
        "maximumShearStress": out("stress", max_shear, "MPa"),
    }
    steps = [
        step("bodyShearStress", "16T/(π·dr³)", "stress", shear, "MPa"),
        step("bodyAxialStress", "∓4F/(π·dr²)", "stress", axial, "MPa"),
        step("threadBearingStress", "2(s·F)/(π·dm·p)", "stress", bearing, "MPa"),
        step("threadRootBendingStress", "6(s·F)/(π·dr·p)", "stress", bending, "MPa"),
        step("vonMisesStress", "√{[(σb − σa)² + σa² + σb² + 6τ²]/2}", "stress", von_mises, "MPa"),
        step("maximumShearStress", "(σ1 − σ3)/2", "stress", max_shear, "MPa"),
    ]
    trace = (
        f"dr = {shown('length', root, 'mm')}: τ = {shown('stress', shear, 'MPa')}, "
        f"σa = {shown('stress', axial, 'MPa')}, σB = {shown('stress', bearing, 'MPa')}, "
        f"σb = {shown('stress', bending, 'MPa')}; σ' = {shown('stress', von_mises, 'MPa')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "screw.power-screw-thread-stresses.v1",
        "keywords": [
            "사각나사",
            "운동용나사",
            "이송나사",
            "나사산",
            "굽힘응력",
            "면압",
            "골지름",
            "비틀림",
            "폰미세스",
            "lead screw",
            "thread root",
            "bearing stress",
            "von mises",
        ],
        "title": "운동용 나사 몸체·나사산 응력",
        "titleEn": "Power screw body and thread-root stresses",
        "domain": "체결",
        "summary": "Body torsional shear and axial stress at the root diameter of a power screw, bearing and root-bending stress on the most heavily loaded engaged thread, and the von Mises and maximum shear stress at the thread root.",
        "latex": r"\tau=\frac{16T}{\pi d_r^3},\quad \sigma_a=\mp\frac{4F}{\pi d_r^2},\quad \sigma_B=\frac{2\,sF}{\pi d_m p},\quad \sigma_b=\frac{6\,sF}{\pi d_r p},\quad \sigma'=\sqrt{\tfrac{(\sigma_b-\sigma_a)^2+\sigma_a^2+\sigma_b^2+6\tau^2}{2}}",
        "sourceIds": source_ids("screw.power-screw-thread-stresses.v1"),
        "assumptions": [
            "Square-thread model with thread depth and base width p/2, dr = d − p and dm = d − p/2; it is a reasonable estimate for Acme threads.",
            "Engaged threads do not share the load equally: the first thread carries the share s of the load (default 0.38, from tests), so only one thread is counted, not the whole nut length.",
            "bodyTorque is the torque carried by the screw body between the nut and the point of drive; use the raising torque from screw.power-screw-torque.v1, or the thread torque alone if the collar sits on the far side.",
            "axialSense says whether the body is in compression (a jack, the default) or tension; compression combined with tensile root bending is the more severe case.",
            "Bearing stress is reported as a positive compressive magnitude. Buckling of a long screw in compression is not checked; use column.critical-load.v1 with the root diameter.",
        ],
        "contract": contract(),
        "inputs": {
            "axialLoad": quantity("force", "N"),
            "bodyTorque": quantity("torque", "N·m"),
            "majorDiameter": quantity("length", "m"),
            "pitch": quantity("length", "m"),
            "firstThreadShare": optional_quantity("ratio", "1", 0.38),
            "axialSense": _optional_choice(["compression", "tension"], "compression"),
        },
        "outputs": {
            "rootDiameter": quantity("length", "m"),
            "meanDiameter": quantity("length", "m"),
            "bodyShearStress": quantity("stress", "Pa"),
            "bodyAxialStress": quantity("stress", "Pa"),
            "threadBearingStress": quantity("stress", "Pa"),
            "threadRootBendingStress": quantity("stress", "Pa"),
            "vonMisesStress": quantity("stress", "Pa"),
            "maximumShearStress": quantity("stress", "Pa"),
        },
        "calculate": _power_screw_stresses,
    }
)


# --- joint.metric-thread-stress-area.v1 --------------------------------------------------

PITCH_FACTOR = 3 * SQRT3 / 8  # d2 = d − 0.649519·p (basic pitch diameter)
ROOT_FACTOR = 17 * SQRT3 / 24  # d3 = d − 1.226869·p (external-thread root diameter)
STRESS_FACTOR = 13 * SQRT3 / 24  # (d2 + d3)/2 = d − 0.938194·p


def _thread_stress_area(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    nominal = read(inputs, "nominalDiameter", "length")
    pitch = read(inputs, "pitch", "length")
    load = read_optional(inputs, "axialLoad", "force", 0.0)
    if load < 0:
        raise num.InputRangeError("axialLoad must be at least 0 (a tensile load).")
    if pitch > nominal / 4:
        raise num.InputRangeError(
            "pitch must not exceed a quarter of nominalDiameter for an ISO metric thread."
        )
    pitch_diameter = nominal - PITCH_FACTOR * pitch
    minor = nominal - ROOT_FACTOR * pitch
    stress_diameter = nominal - STRESS_FACTOR * pitch
    area = math.pi / 4 * stress_diameter**2
    minor_area = math.pi / 4 * minor**2
    stress = load / area
    outputs = {
        "pitchDiameter": out("length", pitch_diameter, "mm"),
        "minorDiameter": out("length", minor, "mm"),
        "stressDiameter": out("length", stress_diameter, "mm"),
        "tensileStressArea": out("area", area, "mm²"),
        "minorDiameterArea": out("area", minor_area, "mm²"),
        "tensileStress": out("stress", stress, "MPa"),
    }
    steps = [
        step("pitchDiameter", "d2 = d − 0.649519·p", "length", pitch_diameter, "mm"),
        step("minorDiameter", "d3 = d − 1.226869·p", "length", minor, "mm"),
        step("tensileStressArea", "π/4·((d2 + d3)/2)² = π/4·(d − 0.9382·p)²", "area", area, "mm²"),
        step("minorDiameterArea", "π/4·d3²", "area", minor_area, "mm²"),
        step("tensileStress", "F/As", "stress", stress, "MPa"),
    ]
    trace = (
        f"As = π/4·({shown('length', nominal, 'mm')} − 0.9382·{shown('length', pitch, 'mm')})² = "
        f"{shown('area', area, 'mm²')}; σ = {shown('stress', stress, 'MPa')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "joint.metric-thread-stress-area.v1",
        "keywords": [
            "볼트",
            "나사",
            "유효단면적",
            "응력단면적",
            "인장응력",
            "피치",
            "골지름",
            "유효지름",
            "미터나사",
            "bolt",
            "stress area",
            "tensile area",
            "minor diameter",
            "pitch diameter",
        ],
        "title": "미터나사의 인장 응력 단면적",
        "titleEn": "Tensile stress area of an ISO metric thread",
        "domain": "체결",
        "summary": "Tensile stress area of an ISO metric external thread from its nominal diameter and pitch, with the basic pitch and root diameters, the root-diameter area for shear through the thread, and the tensile stress under an axial load.",
        "latex": r"A_s=\frac{\pi}{4}\left(\frac{d_2+d_3}{2}\right)^2=\frac{\pi}{4}\left(d-0.9382\,p\right)^2,\quad d_2=d-0.6495\,p,\quad d_3=d-1.2269\,p,\quad \sigma=\frac{F}{A_s}",
        "sourceIds": source_ids("joint.metric-thread-stress-area.v1"),
        "assumptions": [
            "ISO metric 60° thread (M series, coarse or fine pitch); the stress area is the area of a rod whose diameter is the mean of the basic pitch diameter and the external-thread root diameter.",
            "Basic dimensions only; tolerance classes and the larger MJ root radius are not included, so the result is the nominal tabulated area.",
            "Use minorDiameterArea when a shear plane passes through the threads and the plain shank area when it passes through the shank.",
            "axialLoad (default 0) is the tensile force in the bolt; feed tensileStressArea into joint.bolt-axial-tensile-allowable-load.v1, joint.bolt-member-stiffness.v1 or joint.preloaded-tension-joint.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "nominalDiameter": quantity("length", "m"),
            "pitch": quantity("length", "m"),
            "axialLoad": optional_quantity("force", "N", 0),
        },
        "outputs": {
            "pitchDiameter": quantity("length", "m"),
            "minorDiameter": quantity("length", "m"),
            "stressDiameter": quantity("length", "m"),
            "tensileStressArea": quantity("area", "m²"),
            "minorDiameterArea": quantity("area", "m²"),
            "tensileStress": quantity("stress", "Pa"),
        },
        "calculate": _thread_stress_area,
    }
)


# --- joint.bolt-member-stiffness.v1 ------------------------------------------------------

TAN30 = math.tan(math.radians(30))


def _bolt_member_stiffness(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    diameter = read(inputs, "nominalDiameter", "length")
    grip = read(inputs, "gripLength", "length")
    threaded = read(inputs, "threadedLengthInGrip", "length", minimum="non-negative")
    area_t = read(inputs, "tensileStressArea", "area")
    bolt_modulus = read(inputs, "boltModulus", "stress")
    member_modulus = read(inputs, "memberModulus", "stress")
    washer = read_optional(inputs, "washerFaceDiameter", "length", 0.0)
    if threaded > grip:
        raise num.InputRangeError("threadedLengthInGrip must not exceed gripLength.")
    area_d = math.pi * diameter**2 / 4
    if area_t >= area_d:
        raise num.InputRangeError(
            "tensileStressArea must be smaller than the nominal-diameter area π·d²/4."
        )
    if washer == 0:
        washer = 1.5 * diameter
    if washer <= diameter:
        raise num.InputRangeError("washerFaceDiameter must be larger than nominalDiameter.")
    shank = grip - threaded
    bolt = area_d * area_t * bolt_modulus / (area_d * threaded + area_t * shank)
    ratio = ((grip * TAN30 + washer - diameter) * (washer + diameter)) / (
        (grip * TAN30 + washer + diameter) * (washer - diameter)
    )
    member = math.pi * member_modulus * diameter * TAN30 / (2 * math.log(ratio))
    constant = bolt / (bolt + member)
    outputs = {
        "washerFaceDiameter": out("length", washer, "mm"),
        "shankLengthInGrip": out("length", shank, "mm"),
        "boltStiffness": out("linearStiffness", bolt, "N/mm"),
        "memberStiffness": out("linearStiffness", member, "N/mm"),
        "jointConstant": out("ratio", constant, "1"),
    }
    steps = [
        step("shankLengthInGrip", "ld = l − lt", "length", shank, "mm"),
        step("boltStiffness", "Ad·At·Eb/(Ad·lt + At·ld)", "linearStiffness", bolt, "N/mm"),
        step(
            "memberStiffness",
            "π·Em·d·tan30°/(2 ln[(l tan30° + dw − d)(dw + d)/((l tan30° + dw + d)(dw − d))])",
            "linearStiffness",
            member,
            "N/mm",
        ),
        step("jointConstant", "C = kb/(kb + km)", "ratio", constant, "1"),
    ]
    trace = (
        f"kb = {shown('linearStiffness', bolt, 'N/mm')}, "
        f"km = {shown('linearStiffness', member, 'N/mm')}, C = {constant:.4g}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "joint.bolt-member-stiffness.v1",
        "keywords": [
            "볼트",
            "체결부",
            "볼트강성",
            "피체결물강성",
            "부재강성",
            "결합상수",
            "내력계수",
            "그립",
            "원뿔대",
            "bolted joint",
            "stiffness",
            "joint constant",
            "frustum",
            "grip",
        ],
        "title": "볼트·피체결물 강성과 결합 상수",
        "titleEn": "Bolt and member stiffness and joint constant",
        "domain": "체결",
        "summary": "Axial stiffness of a partly threaded bolt over its grip, stiffness of clamped members of one material by the 30° frustum model, and the joint constant C, the share of an external tensile load taken by the bolt.",
        "latex": r"k_b=\frac{A_d A_t E_b}{A_d l_t+A_t l_d},\quad k_m=\frac{\pi E_m d\tan30^\circ}{2\ln\dfrac{(l\tan30^\circ+d_w-d)(d_w+d)}{(l\tan30^\circ+d_w+d)(d_w-d)}},\quad C=\frac{k_b}{k_b+k_m}",
        "sourceIds": source_ids("joint.bolt-member-stiffness.v1"),
        "assumptions": [
            "Grip l is everything clamped between the bolt-head and nut faces, washers included; for a cap screw in a tapped hole use the effective grip (h + t2/2 when t2 < d, else h + d/2).",
            "threadedLengthInGrip lt is the threaded length inside the grip; the rest of the grip, ld = l − lt, is plain shank at the nominal diameter. Enter lt = l for a fully threaded screw.",
            "tensileStressArea At is the thread stress area (from joint.metric-thread-stress-area.v1); boltModulus and memberModulus are Young's moduli.",
            "Members are all of one material, modelled as two identical frusta with a 30° half-apex angle spreading from the washer faces to mid-grip. washerFaceDiameter defaults to 1.5·d.",
            "Members of different materials, gaskets and thread-engagement compliance are not modelled; the frustum model can overestimate km when the members are narrow compared with the cone.",
        ],
        "contract": contract(),
        "inputs": {
            "nominalDiameter": quantity("length", "m"),
            "gripLength": quantity("length", "m"),
            "threadedLengthInGrip": quantity("length", "m"),
            "tensileStressArea": quantity("area", "m²"),
            "boltModulus": quantity("stress", "Pa"),
            "memberModulus": quantity("stress", "Pa"),
            "washerFaceDiameter": optional_quantity("length", "m", 0),
        },
        "outputs": {
            "washerFaceDiameter": quantity("length", "m"),
            "shankLengthInGrip": quantity("length", "m"),
            "boltStiffness": quantity("linearStiffness", "N/m"),
            "memberStiffness": quantity("linearStiffness", "N/m"),
            "jointConstant": quantity("ratio", "1"),
        },
        "calculate": _bolt_member_stiffness,
    }
)


# --- joint.preloaded-tension-joint.v1 ----------------------------------------------------


def _resolved_preload(inputs: dict[str, Any], proof_load: float | None) -> tuple[float | None, str]:
    has_force = inputs.get("preload") is not None
    has_fraction = inputs.get("preloadFraction") is not None
    if has_force and has_fraction:
        raise num.InputRangeError("Give at most one of preload or preloadFraction.")
    if has_force:
        return read(inputs, "preload", "force"), "Fi (given)"
    if has_fraction:
        if proof_load is None:
            raise num.InputRangeError(
                "preloadFraction needs tensileStressArea and proofStrength (Fi = fraction·Sp·At); "
                "give both, or give preload in newtons instead."
            )
        fraction = read(inputs, "preloadFraction", "ratio")
        if fraction > 1:
            raise num.InputRangeError(
                "preloadFraction is the preload as a share of the proof load Sp·At and must "
                "be at most 1 (0.75 for reused, 0.90 for permanent connections)."
            )
        return fraction * proof_load, f"Fi = {fraction:g}·Sp·At"
    return None, ""


def _preloaded_tension_joint(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    # The stress area and the proof strength feed only the stress, the proof-load checks and
    # the recommended preloads; with a preload in newtons the bolt load, clamp force and
    # separation need neither.
    has_area = inputs.get("tensileStressArea") is not None
    has_proof = inputs.get("proofStrength") is not None
    area = read(inputs, "tensileStressArea", "area") if has_area else None
    proof = read(inputs, "proofStrength", "stress") if has_proof else None
    proof_load = None if area is None or proof is None else proof * area
    preload, preload_rule = _resolved_preload(inputs, proof_load)
    if preload is None and proof_load is None:
        raise num.InputRangeError(
            "Give tensileStressArea and proofStrength for the proof load and the recommended "
            "preload, or preload (with externalLoad and jointConstant) for the bolt load, the "
            "clamp force and the separation factor."
        )
    has_load = inputs.get("externalLoad") is not None
    load = read(inputs, "externalLoad", "force", minimum="non-negative") if has_load else 0.0
    if has_load and inputs.get("jointConstant") is None:
        raise num.InputRangeError(
            "jointConstant is needed with externalLoad (from joint.bolt-member-stiffness.v1)."
        )
    has_constant = inputs.get("jointConstant") is not None
    constant = read(inputs, "jointConstant", "ratio") if has_constant else 0.0
    if constant >= 1:
        raise num.InputRangeError("jointConstant must lie between 0 and 1.")
    if has_load and preload is None:
        raise num.InputRangeError(
            "preload or preloadFraction is needed with externalLoad; leave externalLoad out "
            "for the proof load and the recommended preload alone."
        )
    if preload is None:
        assert proof is not None and area is not None and proof_load is not None
        outputs = {
            "proofLoad": out("force", proof_load, "kN"),
            "recommendedPreloadReused": out("force", 0.75 * proof_load, "kN"),
            "recommendedPreloadPermanent": out("force", 0.90 * proof_load, "kN"),
        }
        steps = [
            step("proofLoad", "Fp = Sp·At", "force", proof_load, "kN"),
            step("recommendedPreloadReused", "0.75·Fp", "force", 0.75 * proof_load, "kN"),
            step("recommendedPreloadPermanent", "0.90·Fp", "force", 0.90 * proof_load, "kN"),
        ]
        trace = (
            f"Fp = {shown('stress', proof, 'MPa')}×{shown('area', area, 'mm²')} = "
            f"{shown('force', proof_load, 'kN')}; 0.75·Fp = "
            f"{shown('force', 0.75 * proof_load, 'kN')}, 0.90·Fp = "
            f"{shown('force', 0.90 * proof_load, 'kN')}"
        )
        return result(outputs, steps, trace)
    clamp = preload - (1 - constant) * load
    separated = clamp <= 0
    bolt_load = load if separated else constant * load + preload
    clamp = max(clamp, 0.0)
    separation = math.inf if load == 0 else preload / (load * (1 - constant))
    outputs = {
        "boltLoad": out("force", bolt_load, "kN"),
        "memberClampForce": out("force", clamp, "kN"),
    }
    steps = [
        step("boltLoad", "Fb = C·P + Fi (P once separated)", "force", bolt_load, "kN"),
        step("memberClampForce", "Fi − (1 − C)·P", "force", clamp, "kN"),
    ]
    trace = (
        f"Fb = {constant:.4g}·{shown('force', load, 'kN')} + {shown('force', preload, 'kN')} = "
        f"{shown('force', bolt_load, 'kN')}; "
    )
    if area is not None:
        stress = bolt_load / area
        outputs["boltStress"] = out("stress", stress, "MPa")
        steps.append(step("boltStress", "Fb/At", "stress", stress, "MPa"))
        trace += f"σb = {shown('stress', stress, 'MPa')}; "
    load_factor = None
    if proof_load is not None:
        yield_safety = proof_load / bolt_load
        load_factor = math.inf if load == 0 else (proof_load - preload) / (constant * load)
        outputs |= {
            "proofLoad": out("force", proof_load, "kN"),
            "yieldSafetyFactor": out("ratio", yield_safety, "1"),
            "loadFactor": out("ratio", load_factor, "1"),
        }
        steps += [
            step("yieldSafetyFactor", "Sp·At/Fb", "ratio", yield_safety, "1"),
            step("loadFactor", "(Sp·At − Fi)/(C·P)", "ratio", load_factor, "1"),
        ]
    outputs["separationFactor"] = out("ratio", separation, "1")
    steps.append(step("separationFactor", "Fi/(P·(1 − C))", "ratio", separation, "1"))
    if proof_load is not None:
        outputs |= {
            "recommendedPreloadReused": out("force", 0.75 * proof_load, "kN"),
            "recommendedPreloadPermanent": out("force", 0.90 * proof_load, "kN"),
        }
    outputs |= {
        "jointState": text_value("separated" if separated else "clamped"),
        "preloadForce": out("force", preload, "kN"),
    }
    if inputs.get("preloadFraction") is not None:
        steps.insert(0, step("preloadForce", preload_rule, "force", preload, "kN"))
    trace += (
        f"nL = {load_factor:.4g}, n0 = {separation:.4g}"
        if load_factor is not None
        else f"n0 = {separation:.4g}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "joint.preloaded-tension-joint.v1",
        "keywords": [
            "볼트",
            "예압",
            "체결력",
            "축력",
            "외력",
            "분리",
            "벌어짐",
            "하중계수",
            "보증하중",
            "보증응력",
            "안전율",
            "preload",
            "clamp force",
            "separation",
            "proof load",
            "load factor",
        ],
        "title": "예압된 인장 볼트 체결부의 하중과 안전율",
        "titleEn": "Preloaded bolted tension joint: bolt load, separation and load factors",
        "domain": "체결",
        "summary": "Bolt force, remaining clamp force and bolt stress when a preloaded bolted joint carries an external tensile load, with the yield (proof) safety factor, the load factor against proof stress, the load factor against joint separation and the recommended preload.",
        "latex": r"F_b=C P+F_i,\quad F_{\mathrm{clamp}}=F_i-(1-C)P,\quad n_p=\frac{S_p A_t}{C P+F_i},\quad n_L=\frac{S_p A_t-F_i}{C P},\quad n_0=\frac{F_i}{P(1-C)},\quad F_i=\{0.75,\,0.90\}\,S_p A_t",
        "sourceIds": source_ids("joint.preloaded-tension-joint.v1"),
        "assumptions": [
            "Static load per bolt: externalLoad P is the share of the separating force taken by one bolt, and preload Fi is that bolt's preload after tightening.",
            "jointConstant C comes from joint.bolt-member-stiffness.v1 (typically 0.15 to 0.3 for steel members). The linear split holds only while the members stay clamped; once Fi − (1 − C)·P reaches 0 the joint has separated and the bolt carries all of P.",
            "proofStrength Sp is the bolt's minimum proof strength (for example 580 MPa for property class 8.8 up to M16, 600 MPa above M16, 830 MPa for 10.9; see lookup_standard('8.8')); tensileStressArea from joint.metric-thread-stress-area.v1.",
            "The recommended preload is 0.75·Fp for reusable connections and 0.90·Fp for permanent ones, Fp = Sp·At. Use joint.fastener-nominal-effective-torque.v1 for the tightening torque that gives the chosen preload.",
            "Fatigue under a fluctuating load, preload scatter from torque tightening, embedding and thermal loss are not included; take the joint's load factor as the smaller of loadFactor and separationFactor.",
            "Only tensileStressArea and proofStrength are required: with them alone the result is the proof load and the recommended preloads. Give preload Fi, or preloadFraction (Fi as a share of Sp·At, for example 0.75 reused or 0.90 permanent), for the bolt load, stress and safety factors; externalLoad (left out means 0) needs jointConstant as well. With no external load loadFactor and separationFactor are infinite.",
            "With preload given in newtons, tensileStressArea and proofStrength are optional: boltLoad, memberClampForce, separationFactor and jointState need neither. boltStress needs tensileStressArea; proofLoad, yieldSafetyFactor, loadFactor and the recommended preloads need both, and each is left out without them.",
        ],
        "contract": contract(),
        "inputs": {
            "preload": quantity("force", "N", required=False),
            "preloadFraction": quantity("ratio", "1", required=False),
            "externalLoad": quantity("force", "N", required=False),
            "jointConstant": quantity("ratio", "1", required=False),
            "tensileStressArea": quantity("area", "m²", required=False),
            "proofStrength": quantity("stress", "Pa", required=False),
        },
        "outputs": {
            "boltLoad": quantity("force", "N", required=False),
            "memberClampForce": quantity("force", "N", required=False),
            "boltStress": quantity("stress", "Pa", required=False),
            "proofLoad": quantity("force", "N", required=False),
            "yieldSafetyFactor": quantity("ratio", "1", required=False),
            "loadFactor": quantity("ratio", "1", required=False, numericDomain="finiteOrInfinity"),
            "separationFactor": quantity(
                "ratio", "1", required=False, numericDomain="finiteOrInfinity"
            ),
            "recommendedPreloadReused": quantity("force", "N", required=False),
            "recommendedPreloadPermanent": quantity("force", "N", required=False),
            "jointState": {**text_output(), "required": False},
            "preloadForce": quantity("force", "N", required=False),
        },
        "calculate": _preloaded_tension_joint,
    }
)


# --- key.parallel-key-stress.v1 ----------------------------------------------------------


def _parallel_key(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    torque = read(inputs, "torque", "torque")
    shaft = read(inputs, "shaftDiameter", "length")
    width = read(inputs, "keyWidth", "length")
    height = read(inputs, "keyHeight", "length")
    length = read(inputs, "keyLength", "length")
    key_yield = _optional_strength(inputs, "keyYieldStrength")
    bearing_yield = _optional_strength(inputs, "bearingYieldStrength")
    target = read_optional(inputs, "designSafetyFactor", "ratio", 1.0)
    if width >= shaft or height >= shaft:
        raise num.InputRangeError("keyWidth and keyHeight must be smaller than shaftDiameter.")
    if target <= 0:
        raise num.InputRangeError("designSafetyFactor must be greater than 0.")
    contact, contact_rule = _key_contact_height(inputs, height)
    force = 2 * torque / shaft
    shear = force / (width * length)
    bearing = force / (contact * length)
    outputs = {
        "shaftSurfaceForce": out("force", force, "N"),
        "keyShearStress": out("stress", shear, "MPa"),
        "bearingHeight": out("length", contact, "mm"),
        "keyBearingStress": out("stress", bearing, "MPa"),
    }
    steps = [
        step("shaftSurfaceForce", "F = 2T/D", "force", force, "N"),
        step("keyShearStress", "τ = F/(w·l)", "stress", shear, "MPa"),
        step("bearingHeight", contact_rule, "length", contact, "mm"),
        step("keyBearingStress", "σc = F/(l·hc)", "stress", bearing, "MPa"),
    ]
    trace = f"F = {shown('force', force, 'N')}: τ = {shown('stress', shear, 'MPa')}"
    if key_yield is not None:
        shear_strength = SHEAR_YIELD * key_yield
        shear_safety = shear_strength / shear
        shear_length = force * target / (shear_strength * width)
        outputs["shearSafetyFactor"] = out("ratio", shear_safety, "1")
        outputs["minimumLengthShear"] = out("length", shear_length, "mm")
        steps.append(step("shearSafetyFactor", "0.577·Sy/τ", "ratio", shear_safety, "1"))
        steps.append(step("minimumLengthShear", "F·n/(0.577·Sy·w)", "length", shear_length, "mm"))
        trace += f" (n = {shear_safety:.4g})"
    trace += f", σc = {shown('stress', bearing, 'MPa')}"
    if bearing_yield is not None:
        bearing_safety = bearing_yield / bearing
        bearing_length = force * target / (bearing_yield * contact)
        outputs["bearingSafetyFactor"] = out("ratio", bearing_safety, "1")
        outputs["minimumLengthBearing"] = out("length", bearing_length, "mm")
        steps.append(step("bearingSafetyFactor", "Sy,bearing/σc", "ratio", bearing_safety, "1"))
        steps.append(
            step("minimumLengthBearing", "F·n/(Sy,bearing·hc)", "length", bearing_length, "mm")
        )
        trace += f" (n = {bearing_safety:.4g})"
    if key_yield is not None and bearing_yield is not None:
        outputs["governingSafetyFactor"] = out("ratio", min(shear_safety, bearing_safety), "1")
        outputs["minimumKeyLength"] = out("length", max(shear_length, bearing_length), "mm")
    return result(outputs, steps, trace)


def _key_contact_height(inputs: dict[str, Any], height: float) -> tuple[float, str]:
    """Height of the key face that bears on the weaker side: the shaft keyway depth t1 on the
    shaft side and the part above it, h − t1, in the hub (no more than the hub keyway depth t2);
    h/2 when neither depth is given."""
    t1 = read_optional(inputs, "shaftKeywayDepth", "length", None)
    t2 = read_optional(inputs, "hubKeywayDepth", "length", None)
    for name, depth in (("shaftKeywayDepth", t1), ("hubKeywayDepth", t2)):
        if depth is not None and not 0 < depth < height:
            raise num.InputRangeError(f"{name} must be greater than 0 and smaller than keyHeight.")
    if t1 is None and t2 is None:
        return height / 2, "hc = h/2"
    if t1 is None:
        return min(t2, height - t2), "hc = min(t2, h − t2)"
    hub = height - t1 if t2 is None else min(height - t1, t2)
    rule = "hc = min(t1, h − t1)" if t2 is None else "hc = min(t1, h − t1, t2)"
    return min(t1, hub), rule


def _optional_strength(inputs: dict[str, Any], name: str) -> float | None:
    return None if inputs.get(name) is None else read(inputs, name, "stress")


register_formula(
    {
        "id": "key.parallel-key-stress.v1",
        "keywords": [
            "키",
            "평행키",
            "묻힘키",
            "키홈",
            "전단응력",
            "면압",
            "압축응력",
            "키길이",
            "축",
            "허브",
            "key",
            "keyway",
            "square key",
            "crushing",
            "bearing",
        ],
        "title": "평행 키 전단·면압 응력과 필요 길이",
        "titleEn": "Parallel key shear and bearing stress, safety factors and minimum length",
        "domain": "체결",
        "summary": "Shear stress across a parallel (square or rectangular) key and bearing (crushing) stress on its side from the shaft torque, the safety factors against yield, and the key length needed for a chosen design factor.",
        "latex": r"F=\frac{2T}{D},\quad \tau=\frac{F}{w l},\quad \sigma_c=\frac{F}{l\,h_c},\ h_c=\min(t_1,\,h-t_1)\ \text{or}\ h/2,\quad n_s=\frac{0.577 S_y}{\tau},\quad n_c=\frac{S_{y,c}}{\sigma_c},\quad l_{\min}=\max\!\left(\frac{F n}{0.577 S_y w},\ \frac{F n}{S_{y,c} h_c}\right)",
        "sourceIds": source_ids("key.parallel-key-stress.v1"),
        "assumptions": [
            "The whole torque passes through one key, as a force F = 2T/D at the shaft surface spread evenly along the key length; two keys rarely share the torque equally, so do not simply halve it.",
            "Bearing acts on the key face in the shaft keyway (depth t1) or the part above it in the hub (h − t1, no more than the hub keyway depth t2), whichever is smaller; give shaftKeywayDepth (and hubKeywayDepth) from the key standard, as lookup_standard lists them. Without them half the key height h/2 is used, which reads low when the hub side is shallower (DIN 6885 keys). Chamfers on the key are not deducted. bearingYieldStrength defaults to keyYieldStrength; enter the yield strength of a softer hub or shaft when it is the weaker part.",
            "Shear strength is taken as 0.577·Sy (distortion-energy theory). designSafetyFactor (default 1) sets the minimum lengths; choose it for the load, for example 2 to 3 when shock is not known.",
            "Key length should not exceed the hub length, and as a rule not much more than 1.5·D; stress concentration in the shaft keyseat is a shaft check (fatigue.stress-concentration.v1).",
            "Static or steady torque. Woodruff keys, tapered and gib-head keys, and splines are not covered.",
            "The strengths are optional: without keyYieldStrength the shear safety factor and length are left out, without either strength only the stresses are returned, and governingSafetyFactor and minimumKeyLength need both.",
        ],
        "contract": contract(),
        "inputs": {
            "torque": quantity("torque", "N·m"),
            "shaftDiameter": quantity("length", "m"),
            "keyWidth": quantity("length", "m"),
            "keyHeight": quantity("length", "m"),
            "keyLength": quantity("length", "m"),
            "shaftKeywayDepth": quantity("length", "m", required=False),
            "hubKeywayDepth": quantity("length", "m", required=False),
            "keyYieldStrength": quantity("stress", "Pa", required=False),
            "bearingYieldStrength": _copy_of("stress", "Pa", "keyYieldStrength"),
            "designSafetyFactor": optional_quantity("ratio", "1", 1),
        },
        "outputs": {
            "shaftSurfaceForce": quantity("force", "N"),
            "keyShearStress": quantity("stress", "Pa"),
            "bearingHeight": quantity("length", "m"),
            "keyBearingStress": quantity("stress", "Pa"),
            "shearSafetyFactor": quantity("ratio", "1", required=False),
            "bearingSafetyFactor": quantity("ratio", "1", required=False),
            "governingSafetyFactor": quantity("ratio", "1", required=False),
            "minimumLengthShear": quantity("length", "m", required=False),
            "minimumLengthBearing": quantity("length", "m", required=False),
            "minimumKeyLength": quantity("length", "m", required=False),
        },
        "calculate": _parallel_key,
    }
)


# --- key.pin-shear-bearing.v1 ------------------------------------------------------------

SHEAR_PLANES = {"single": 1, "double": 2}


def _pin_shear_bearing(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    load = read(inputs, "load", "force")
    diameter = read(inputs, "pinDiameter", "length")
    planes = SHEAR_PLANES[read_choice(inputs, "shearPlanes", list(SHEAR_PLANES))]
    has_thickness = inputs.get("bearingThickness") is not None
    thickness = read(inputs, "bearingThickness", "length") if has_thickness else None
    # The yield strengths feed only the safety factors; the stresses need neither.
    has_pin_yield = inputs.get("pinYieldStrength") is not None
    pin_yield = read(inputs, "pinYieldStrength", "stress") if has_pin_yield else None
    bearing_yield = (
        read(inputs, "bearingYieldStrength", "stress")
        if has_thickness and inputs.get("bearingYieldStrength") is not None
        else None
    )
    area = planes * math.pi * diameter**2 / 4
    shear = load / area
    shear_safety = None if pin_yield is None else SHEAR_YIELD * pin_yield / shear
    outputs = {
        "shearArea": out("area", area, "mm²"),
        "pinShearStress": out("stress", shear, "MPa"),
    }
    steps = [
        step("shearArea", "m·π·d²/4", "area", area, "mm²"),
        step("pinShearStress", "τ = F/A", "stress", shear, "MPa"),
    ]
    trace = (
        f"τ = {shown('force', load, 'N')}/{shown('area', area, 'mm²')} = "
        f"{shown('stress', shear, 'MPa')}"
    )
    shear_steps = (
        []
        if shear_safety is None
        else [step("shearSafetyFactor", "0.577·Sy,pin/τ", "ratio", shear_safety, "1")]
    )
    if thickness is None:
        if shear_safety is not None:
            outputs["shearSafetyFactor"] = out("ratio", shear_safety, "1")
        steps += shear_steps
        return result(outputs, steps, trace)
    bearing = load / (diameter * thickness)
    outputs["bearingStress"] = out("stress", bearing, "MPa")
    steps.append(step("bearingStress", "σb = F/(d·t)", "stress", bearing, "MPa"))
    steps += shear_steps
    if shear_safety is not None:
        outputs["shearSafetyFactor"] = out("ratio", shear_safety, "1")
    if bearing_yield is not None:
        bearing_safety = bearing_yield / bearing
        outputs["bearingSafetyFactor"] = out("ratio", bearing_safety, "1")
        steps.append(step("bearingSafetyFactor", "Sy,bearing/σb", "ratio", bearing_safety, "1"))
        if shear_safety is not None:
            outputs["governingSafetyFactor"] = out("ratio", min(shear_safety, bearing_safety), "1")
    trace += f"; σb = {shown('stress', bearing, 'MPa')}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "key.pin-shear-bearing.v1",
        "keywords": [
            "핀",
            "평행핀",
            "다웰핀",
            "클레비스",
            "너클",
            "단일전단",
            "이중전단",
            "전단응력",
            "면압",
            "지압",
            "pin",
            "dowel",
            "clevis",
            "double shear",
            "single shear",
            "bearing",
        ],
        "title": "핀의 단일·이중 전단과 면압",
        "titleEn": "Pin in single or double shear, with bearing on the eye or clevis",
        "domain": "체결",
        "summary": "Direct shear stress in a cross pin, clevis pin or bolt in single or double shear, the bearing stress on the projected area of the thinnest loaded part, and the safety factors against yield.",
        "latex": r"\tau=\frac{F}{m\,\pi d^2/4},\quad \sigma_b=\frac{F}{d\,t},\quad n_s=\frac{0.577 S_{y,\mathrm{pin}}}{\tau},\quad n_b=\frac{S_{y,b}}{\sigma_b}",
        "sourceIds": source_ids("key.pin-shear-bearing.v1"),
        "assumptions": [
            "Simple direct shear spread evenly over m pin sections (m = 1 single, m = 2 double shear); pin bending, which matters when the clevis gap is wide, is not included.",
            "bearingThickness t is the total thickness that carries the full load in bearing: for a clevis, the smaller of the eye thickness and the sum of the two fork plates. Bearing is averaged over the projected area d·t.",
            "bearingYieldStrength is the yield strength of the weaker of the pin and the plate in bearing and defaults to pinYieldStrength. Shear strength of the pin is 0.577·Sy.",
            "For a bolt in shear use the shank diameter if the shank is in the shear plane, else the thread root area (joint.metric-thread-stress-area.v1). Edge tear-out is avoided by keeping holes at least 1.5·d from the edge; it is not checked here.",
            "For several pins sharing a load, see joint.single-shear-minimum-fasteners.v1; preloaded friction joints use joint.friction-slip-minimum-fasteners.v1.",
            "bearingThickness is optional: without it only the pin shear stress and shearSafetyFactor are returned, and bearingStress, bearingSafetyFactor and governingSafetyFactor are left out. For several equal bolts sharing a shear load use joint.bolt-group-direct-shear.v1.",
            "pinYieldStrength is optional when only the stresses are wanted: without it shearSafetyFactor and governingSafetyFactor are left out, and bearingSafetyFactor is given only if bearingYieldStrength is.",
        ],
        "contract": contract(),
        "inputs": {
            "load": quantity("force", "N"),
            "pinDiameter": quantity("length", "m"),
            "shearPlanes": choice(list(SHEAR_PLANES)),
            "bearingThickness": quantity("length", "m", required=False),
            "pinYieldStrength": quantity("stress", "Pa", required=False),
            "bearingYieldStrength": _copy_of("stress", "Pa", "pinYieldStrength"),
        },
        "outputs": {
            "shearArea": quantity("area", "m²"),
            "pinShearStress": quantity("stress", "Pa"),
            "bearingStress": quantity("stress", "Pa", required=False),
            "shearSafetyFactor": quantity("ratio", "1", required=False),
            "bearingSafetyFactor": quantity("ratio", "1", required=False),
            "governingSafetyFactor": quantity("ratio", "1", required=False),
        },
        "calculate": _pin_shear_bearing,
    }
)


# --- weld.fillet-direct-shear.v1 ---------------------------------------------------------


def _fillet_direct(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    # Without the load the throat geometry is the answer.
    load = read(inputs, "load", "force") if inputs.get("load") is not None else None
    has_leg = inputs.get("legSize") is not None
    if has_leg == (inputs.get("throatThickness") is not None):
        raise num.InputRangeError("Give exactly one of legSize or throatThickness.")
    length = read(inputs, "weldLength", "length")
    allowable = _optional_strength(inputs, "allowableShearStress")
    if has_leg:
        leg = read(inputs, "legSize", "length")
        throat = THROAT * leg
        throat_rule, area_rule, stress_rule, length_rule = (
            "t = 0.707·h",
            "0.707·h·L",
            "τ = F/(0.707·h·L)",
            "F/(0.707·h·τ_allow)",
        )
        shown_throat = f"0.707·{shown('length', leg, 'mm')}"
    else:
        throat = read(inputs, "throatThickness", "length")
        throat_rule, area_rule, stress_rule, length_rule = (
            "t (given)",
            "t·L",
            "τ = F/(t·L)",
            "F/(t·τ_allow)",
        )
        shown_throat = shown("length", throat, "mm")
    area = throat * length
    outputs = {
        "throatThickness": out("length", throat, "mm"),
        "throatArea": out("area", area, "mm²"),
    }
    steps = [
        step("throatThickness", throat_rule, "length", throat, "mm"),
        step("throatArea", area_rule, "area", area, "mm²"),
    ]
    if load is None:
        trace = f"A = {shown_throat}·{shown('length', length, 'mm')} = {shown('area', area, 'mm²')}"
        return result(outputs, steps, trace)
    stress = load / area
    outputs["throatShearStress"] = out("stress", stress, "MPa")
    steps.append(step("throatShearStress", stress_rule, "stress", stress, "MPa"))
    trace = (
        f"τ = {shown('force', load, 'N')}/({shown_throat}·"
        f"{shown('length', length, 'mm')}) = {shown('stress', stress, 'MPa')}"
    )
    if allowable is not None:
        safety = allowable / stress
        needed = load / (throat * allowable)
        outputs["safetyFactor"] = out("ratio", safety, "1")
        outputs["minimumWeldLength"] = out("length", needed, "mm")
        steps.append(step("safetyFactor", "τ_allow/τ", "ratio", safety, "1"))
        steps.append(step("minimumWeldLength", length_rule, "length", needed, "mm"))
        trace += f"; n = {safety:.4g}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "weld.fillet-direct-shear.v1",
        "keywords": [
            "용접",
            "필릿용접",
            "필렛용접",
            "목두께",
            "각장",
            "전단응력",
            "용접길이",
            "측면필릿",
            "전면필릿",
            "weld",
            "fillet",
            "throat",
            "leg",
            "parallel fillet",
            "transverse fillet",
        ],
        "title": "필릿 용접의 목두께 전단응력",
        "titleEn": "Fillet weld throat shear stress under a direct load",
        "domain": "체결",
        "summary": "Throat thickness, throat area and average shear stress of equal-leg fillet welds carrying a load through their centroid, in parallel or transverse loading, with the safety factor and the weld length needed for an allowable shear stress.",
        "latex": r"t=0.707\,h,\quad \tau=\frac{F}{0.707\,h\,L}=\frac{1.414\,F}{h\,L},\quad n=\frac{\tau_{\mathrm{allow}}}{\tau},\quad L_{\min}=\frac{F}{0.707\,h\,\tau_{\mathrm{allow}}}",
        "sourceIds": source_ids("weld.fillet-direct-shear.v1"),
        "assumptions": [
            "Equal-leg 45° fillet; the load is carried as shear on the minimum throat area. For transverse fillets this ignores the normal stress on the throat, which makes the estimate conservative.",
            "weldLength L is the total effective length of all beads sharing the load, and the load passes through the weld group's centroid; for an eccentric in-plane load use weld.fillet-group-torsion.v1.",
            "allowableShearStress is the permitted shear on the weld throat, for example 0.30·Sut of the electrode under the AISC code, or a yield-based value 0.577·Sy divided by the chosen safety factor.",
            "Start and stop craters, fatigue (stress-concentration factors at the weld toe) and the base-metal check next to the weld are not included.",
            "allowableShearStress is optional; without it only the throat stress is returned, and safetyFactor and minimumWeldLength are left out.",
            "Give exactly one of legSize h or throatThickness t. With legSize the throat is t = 0.707·h for an equal-leg 45° fillet; give throatThickness directly for unequal legs, other angles or a design throat taken from a drawing or code.",
            "load is optional: without it only throatThickness and throatArea are given, and throatShearStress, safetyFactor and minimumWeldLength, which need the load, are left out.",
        ],
        "contract": contract(),
        "inputs": {
            "load": quantity("force", "N", required=False),
            "legSize": quantity("length", "m", required=False),
            "throatThickness": quantity("length", "m", required=False),
            "weldLength": quantity("length", "m"),
            "allowableShearStress": quantity("stress", "Pa", required=False),
        },
        "outputs": {
            "throatThickness": quantity("length", "m"),
            "throatArea": quantity("area", "m²"),
            "throatShearStress": quantity("stress", "Pa", required=False),
            "safetyFactor": quantity("ratio", "1", required=False),
            "minimumWeldLength": quantity("length", "m", required=False),
        },
        "calculate": _fillet_direct,
    }
)


# --- weld.fillet-group-torsion.v1 --------------------------------------------------------

PATTERNS = ["two-parallel", "channel", "box", "circle"]


def _pattern(name: str, b: float, d: float) -> tuple[float, float, float]:
    """(total weld length L with A = 0.707·h·L, x̄ of G from the left line, unit Ju)."""
    if name == "two-parallel":
        return 2 * d, b / 2, d * (3 * b**2 + d**2) / 6
    if name == "channel":
        total = 2 * b + d
        return total, b**2 / total, (8 * b**3 + 6 * b * d**2 + d**3) / 12 - b**4 / total
    if name == "box":
        return 2 * (b + d), b / 2, (b + d) ** 3 / 6
    radius = b / 2
    return 2 * math.pi * radius, radius, 2 * math.pi * radius**3


def _fillet_group_torsion(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    pattern = read_choice(inputs, "weldPattern", PATTERNS)
    # The load case (shearLoad with eccentricity) feeds only the moment and the stresses;
    # without both the group's geometry is the answer.
    has_load = inputs.get("shearLoad") is not None
    if has_load != (inputs.get("eccentricity") is not None):
        missing = "eccentricity" if has_load else "shearLoad"
        raise num.InputRangeError(
            f"The stresses need shearLoad and eccentricity together: give {missing} too, or "
            "leave out both for the weld group's area, centroid and polar moment."
        )
    load = read(inputs, "shearLoad", "force") if has_load else 0.0
    leg = read(inputs, "legSize", "length")
    width = read(inputs, "width", "length")
    eccentricity = (
        read(inputs, "eccentricity", "length", minimum="non-negative") if has_load else 0.0
    )
    side = read_choice(inputs, "loadSide", ["web-side", "open-side"])
    depth = 0.0
    if pattern != "circle":
        if inputs.get("depth") is None:
            raise num.InputRangeError("depth is required for every weldPattern except circle.")
        depth = read(inputs, "depth", "length")
    length, x_bar, unit = _pattern(pattern, width, depth)
    area = THROAT * leg * length
    polar = THROAT * leg * unit
    moment = load * eccentricity
    primary = load / area
    if pattern == "circle":
        secondary = moment * (width / 2) / polar
        combined = primary + secondary
    else:
        # Load V along +y (parallel to the d lines); x is measured from the left line, which
        # is the web of a channel. The load line lies at x̄ − e (web side) or x̄ + e.
        offset = eccentricity if (pattern == "channel" and side == "open-side") else -eccentricity
        rate = load * offset / polar  # M/J with M = V·offset about G
        secondary = 0.0
        combined = 0.0
        for px, py in [(0.0, 0.0), (0.0, depth), (width, 0.0), (width, depth)]:
            rx, ry = px - x_bar, py - depth / 2
            secondary = max(secondary, abs(rate) * math.hypot(rx, ry))
            combined = max(combined, math.hypot(-rate * ry, primary + rate * rx))
    outputs = {
        "throatArea": out("area", area, "mm²"),
        "centroidOffset": out("length", x_bar, "mm"),
        "polarMoment": out("secondMoment", polar, "mm⁴"),
    }
    if not has_load:
        steps = [
            step("throatArea", "A = 0.707·h·L", "area", area, "mm²"),
            step("polarMoment", "J = 0.707·h·Ju", "secondMoment", polar, "mm⁴"),
        ]
        trace = f"A = {shown('area', area, 'mm²')}, J = {shown('secondMoment', polar, 'mm⁴')}"
        return result(outputs, steps, trace)
    outputs |= {
        "torsionalMoment": out("torque", moment, "N·m"),
        "primaryShearStress": out("stress", primary, "MPa"),
        "maximumSecondaryShearStress": out("stress", secondary, "MPa"),
        "maximumShearStress": out("stress", combined, "MPa"),
    }
    steps = [
        step("throatArea", "A = 0.707·h·L", "area", area, "mm²"),
        step("polarMoment", "J = 0.707·h·Ju", "secondMoment", polar, "mm⁴"),
        step("torsionalMoment", "M = V·e", "torque", moment, "N·m"),
        step("primaryShearStress", "τ' = V/A", "stress", primary, "MPa"),
        step("maximumSecondaryShearStress", "τ'' = M·r/J", "stress", secondary, "MPa"),
        step("maximumShearStress", "max |τ' + τ''| over weld ends", "stress", combined, "MPa"),
    ]
    trace = (
        f"A = {shown('area', area, 'mm²')}, J = {shown('secondMoment', polar, 'mm⁴')}, "
        f"M = {shown('torque', moment, 'N·m')}: τ' = {shown('stress', primary, 'MPa')}, "
        f"τmax = {shown('stress', combined, 'MPa')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "weld.fillet-group-torsion.v1",
        "keywords": [
            "용접",
            "필릿용접",
            "용접군",
            "편심하중",
            "비틀림",
            "극단면2차모멘트",
            "1차전단",
            "2차전단",
            "브래킷",
            "weld group",
            "eccentric",
            "torsion",
            "bracket",
            "unit polar moment",
        ],
        "title": "편심 하중을 받는 필릿 용접군의 최대 전단응력",
        "titleEn": "Fillet weld group under an eccentric in-plane load (torsion)",
        "domain": "체결",
        "summary": "Throat area, polar moment and the largest resultant shear stress in a fillet weld group (two parallel lines, channel, box or circle) carrying an in-plane load at an eccentricity, from the primary shear V/A and the secondary shear M·r/J.",
        "latex": r"A=0.707\,h\,L,\quad J=0.707\,h\,J_u,\quad \tau'=\frac{V}{A},\quad \tau''=\frac{M r}{J},\ M=V e,\quad \tau_{\max}=\max\left|\vec{\tau}\,'+\vec{\tau}\,''\right|",
        "sourceIds": source_ids("weld.fillet-group-torsion.v1"),
        "assumptions": [
            "Weld lines of equal leg h treated as lines of unit width, with Ju from the standard table: two-parallel = two lines of length depth a distance width apart; channel = a web of length depth plus two flanges of length width; box = all round a width × depth rectangle; circle = all round a circle whose diameter is width.",
            "The load V acts in the plane of the welds, parallel to the depth lines, at a perpendicular distance eccentricity from the group centroid G. For the channel, loadSide says whether the load line lies beyond the web (web-side, default) or beyond the open flange tips; centroidOffset gives the distance x̄ of G from the web.",
            "Primary shear is uniform; secondary shear grows with the distance from G. The resultant is largest at a weld end or corner, which is where it is evaluated.",
            "Compare maximumShearStress with the allowable weld shear stress (see weld.fillet-direct-shear.v1). Out-of-plane bending of the welds is not covered.",
            "shearLoad and eccentricity are optional together: without them only the group's throatArea, centroidOffset and polarMoment are given, and torsionalMoment and the shear stresses, which need the load, are left out.",
        ],
        "contract": contract(),
        "inputs": {
            "weldPattern": choice(PATTERNS),
            "shearLoad": quantity("force", "N", required=False),
            "legSize": quantity("length", "m"),
            "width": quantity("length", "m"),
            "depth": quantity(
                "length",
                "m",
                required=False,
                when={"in": ["weldPattern", ["two-parallel", "channel", "box"]]},
            ),
            "eccentricity": quantity("length", "m", required=False),
            "loadSide": _optional_choice(["web-side", "open-side"], "web-side"),
        },
        "outputs": {
            "throatArea": quantity("area", "m²"),
            "centroidOffset": quantity("length", "m"),
            "polarMoment": quantity("secondMoment", "m⁴"),
            "torsionalMoment": quantity("torque", "N·m", required=False),
            "primaryShearStress": quantity("stress", "Pa", required=False),
            "maximumSecondaryShearStress": quantity("stress", "Pa", required=False),
            "maximumShearStress": quantity("stress", "Pa", required=False),
        },
        "calculate": _fillet_group_torsion,
    }
)
