"""Gears: geometry, forces, bending and contact stress, gear trains, worm and bevel gears."""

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

MPA = 1e6


def _deg(value: float) -> dict[str, Any]:
    return {"type": "quantity", "value": value, "unit": "deg"}


def _teeth(inputs: dict[str, Any], name: str, minimum: int = 1) -> int:
    value = read(inputs, name, "count")
    if value != int(value) or value < minimum:
        raise num.InputRangeError(f"{name} must be a whole number of at least {minimum}.")
    return int(value)


def _pressure_angle(inputs: dict[str, Any], name: str) -> float:
    angle = read_optional(inputs, name, "angle", math.radians(20))
    if not math.radians(10) <= angle <= math.radians(35):
        raise num.InputRangeError(f"{name} must be between 10° and 35° (20° is standard).")
    return angle


def _interference(ra1: float, rb1: float, ra2: float, rb2: float, along: float) -> str:
    """Which flank the mate's tip circle cuts below the base circle, if any (NPTEL Eq. 2.7)."""
    pinion = math.sqrt(ra2**2 - rb2**2) > along * (1 + 1e-12)
    gear = math.sqrt(ra1**2 - rb1**2) > along * (1 + 1e-12)
    if pinion and gear:
        return "at both flanks"
    if pinion:
        return "at pinion flank"
    if gear:
        return "at gear flank"
    return "none"


def _path_of_contact(
    ra1: float, rb1: float, ra2: float, rb2: float, centre: float
) -> tuple[float, float, float]:
    """(working pressure angle, path of contact, a·sin α_w) for an external pair."""
    if centre <= rb1 + rb2:
        raise num.InputRangeError(
            "centreDistance must exceed the sum of the base radii, (db1 + db2)/2."
        )
    if ra1 <= rb1 or ra2 <= rb2:
        raise num.InputRangeError("Each tip diameter must be larger than its base diameter.")
    working = math.acos((rb1 + rb2) / centre)
    along = centre * math.sin(working)
    path = math.sqrt(ra1**2 - rb1**2) + math.sqrt(ra2**2 - rb2**2) - along
    if path <= 0:
        raise num.InputRangeError(
            "The tip circles do not reach the line of action; the gears do not mesh at this "
            "centre distance."
        )
    return working, path, along


# --- gear.spur-geometry.v1 ----------------------------------------------------------------


def _spur(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    m = read(inputs, "module", "length")
    z1 = _teeth(inputs, "pinionTeeth", 6)
    alpha = _pressure_angle(inputs, "pressureAngle")
    if "gearTeeth" not in inputs:
        return _single_spur(m, z1, alpha)
    z2 = _teeth(inputs, "gearTeeth", 6)
    d1, d2 = z1 * m, z2 * m
    ha, hf = m, 1.25 * m
    da1, da2 = d1 + 2 * ha, d2 + 2 * ha
    df1, df2 = d1 - 2 * hf, d2 - 2 * hf
    db1, db2 = d1 * math.cos(alpha), d2 * math.cos(alpha)
    centre = (d1 + d2) / 2
    pitch = math.pi * m
    base_pitch = pitch * math.cos(alpha)
    _, path, along = _path_of_contact(da1 / 2, db1 / 2, da2 / 2, db2 / 2, centre)
    ratio = z2 / z1
    contact = path / base_pitch
    outputs = {
        "pinionPitchDiameter": out("length", d1, "mm"),
        "gearPitchDiameter": out("length", d2, "mm"),
        "addendum": out("length", ha, "mm"),
        "dedendum": out("length", hf, "mm"),
        "wholeDepth": out("length", ha + hf, "mm"),
        "clearance": out("length", hf - ha, "mm"),
        "pinionTipDiameter": out("length", da1, "mm"),
        "gearTipDiameter": out("length", da2, "mm"),
        "pinionRootDiameter": out("length", df1, "mm"),
        "gearRootDiameter": out("length", df2, "mm"),
        "pinionBaseDiameter": out("length", db1, "mm"),
        "gearBaseDiameter": out("length", db2, "mm"),
        "circularPitch": out("length", pitch, "mm"),
        "basePitch": out("length", base_pitch, "mm"),
        "centreDistance": out("length", centre, "mm"),
        "gearRatio": out("ratio", ratio, "1"),
        "contactRatio": out("ratio", contact, "1"),
        "interference": text_value(_interference(da1 / 2, db1 / 2, da2 / 2, db2 / 2, along)),
    }
    steps = [
        step("pinionPitchDiameter", "d₁ = m·z₁", "length", d1, "mm"),
        step("gearPitchDiameter", "d₂ = m·z₂", "length", d2, "mm"),
        step("pinionTipDiameter", "da = d + 2m", "length", da1, "mm"),
        step("pinionRootDiameter", "df = d − 2.5m", "length", df1, "mm"),
        step("pinionBaseDiameter", "db = d·cos α", "length", db1, "mm"),
        step("centreDistance", "a = m(z₁ + z₂)/2", "length", centre, "mm"),
        step("basePitch", "pb = π·m·cos α", "length", base_pitch, "mm"),
        step(
            "contactRatio", "ε = (√(ra1²−rb1²) + √(ra2²−rb2²) − a·sin α)/pb", "ratio", contact, "1"
        ),
    ]
    trace = (
        f"d = {shown('length', m, 'mm')}·{z1}, {z2} = {shown('length', d1, 'mm')}, "
        f"{shown('length', d2, 'mm')}; a = {shown('length', centre, 'mm')}; ε = {contact:.4g}"
    )
    return result(outputs, steps, trace)


def _single_spur(m: float, z1: int, alpha: float) -> dict[str, Any]:
    """One gear on its own: the dimensions that do not depend on the mate."""
    d1 = z1 * m
    ha, hf = m, 1.25 * m
    da1, df1, db1 = d1 + 2 * ha, d1 - 2 * hf, d1 * math.cos(alpha)
    pitch = math.pi * m
    base_pitch = pitch * math.cos(alpha)
    outputs = {
        "pinionPitchDiameter": out("length", d1, "mm"),
        "addendum": out("length", ha, "mm"),
        "dedendum": out("length", hf, "mm"),
        "wholeDepth": out("length", ha + hf, "mm"),
        "clearance": out("length", hf - ha, "mm"),
        "pinionTipDiameter": out("length", da1, "mm"),
        "pinionRootDiameter": out("length", df1, "mm"),
        "pinionBaseDiameter": out("length", db1, "mm"),
        "circularPitch": out("length", pitch, "mm"),
        "basePitch": out("length", base_pitch, "mm"),
    }
    steps = [
        step("pinionPitchDiameter", "d₁ = m·z₁", "length", d1, "mm"),
        step("pinionTipDiameter", "da = d + 2m", "length", da1, "mm"),
        step("pinionRootDiameter", "df = d − 2.5m", "length", df1, "mm"),
        step("pinionBaseDiameter", "db = d·cos α", "length", db1, "mm"),
        step("basePitch", "pb = π·m·cos α", "length", base_pitch, "mm"),
    ]
    trace = f"d = {shown('length', m, 'mm')}·{z1} = {shown('length', d1, 'mm')}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "gear.spur-geometry.v1",
        "keywords": [
            "스퍼기어",
            "평기어",
            "모듈",
            "잇수",
            "피치원",
            "피치원지름",
            "기어",
            "피치원 지름",
            "이끝원",
            "이뿌리원",
            "기초원",
            "중심거리",
            "물림률",
            "치형",
            "spur",
            "gear",
            "module",
            "pitch diameter",
            "centre distance",
            "addendum",
        ],
        "title": "스퍼기어 치수: 피치원 지름·이끝원·중심거리 (모듈·잇수)",
        "titleEn": "Spur gear geometry from module and tooth counts",
        "domain": "기어",
        "summary": "Pitch, tip, root and base diameters, addendum, dedendum, circular and base pitch, standard centre distance, ratio and contact ratio of a standard full-depth external spur gear pair from the module and tooth counts.",
        "latex": r"d=mz,\quad d_a=d+2m,\quad d_f=d-2.5m,\quad d_b=d\cos\alpha,\quad a=\frac{m(z_1+z_2)}{2},\quad p=\pi m,\quad p_b=\pi m\cos\alpha,\quad \varepsilon_\alpha=\frac{\sqrt{r_{a1}^2-r_{b1}^2}+\sqrt{r_{a2}^2-r_{b2}^2}-a\sin\alpha}{p_b}",
        "sourceIds": source_ids("gear.spur-geometry.v1"),
        "assumptions": [
            "Standard full-depth involute teeth without profile shift: addendum 1·m, dedendum 1.25·m, whole depth 2.25·m, clearance 0.25·m (ISO/JIS basic rack). Stub teeth and profile-shifted gears need other values; for those use gear.contact-ratio.v1 with the real tip diameters and centre distance.",
            "External pair at the standard centre distance, so the working pressure angle equals the reference pressure angle (default 20°).",
            "The contact ratio is the transverse ratio from the theoretical tip circles; tip chamfers and tip relief lower it. It must stay above 1; about 1.5 is a common target for quiet, well-shared loading.",
            "interference flags a tip circle that reaches past the mate's line-of-action tangency point (involute interference, typically a pinion with fewer than about 17 teeth at 20°); it does not check undercut by the cutting tool separately.",
            "For a rack and pinion use rack-pinion.drive.v2; for helical gears use gear.helical-geometry.v1.",
            "gearTeeth is optional: without it the pinion is sized on its own, and the pair values (mate diameters, centre distance, ratio, contact ratio, interference) are not given.",
        ],
        "contract": contract(),
        "inputs": {
            "module": quantity("length", "m"),
            "pinionTeeth": quantity("count", "1"),
            "gearTeeth": quantity("count", "1", required=False),
            "pressureAngle": optional_quantity("angle", "rad", _deg(20)),
        },
        "outputs": {
            "pinionPitchDiameter": quantity("length", "m"),
            "gearPitchDiameter": quantity("length", "m", required=False),
            "addendum": quantity("length", "m"),
            "dedendum": quantity("length", "m"),
            "wholeDepth": quantity("length", "m"),
            "clearance": quantity("length", "m"),
            "pinionTipDiameter": quantity("length", "m"),
            "gearTipDiameter": quantity("length", "m", required=False),
            "pinionRootDiameter": quantity("length", "m"),
            "gearRootDiameter": quantity("length", "m", required=False),
            "pinionBaseDiameter": quantity("length", "m"),
            "gearBaseDiameter": quantity("length", "m", required=False),
            "circularPitch": quantity("length", "m"),
            "basePitch": quantity("length", "m"),
            "centreDistance": quantity("length", "m", required=False),
            "gearRatio": quantity("ratio", "1", required=False),
            "contactRatio": quantity("ratio", "1", required=False),
            "interference": {**text_output(), "required": False},
        },
        "calculate": _spur,
    }
)


# --- gear.helical-geometry.v1 -------------------------------------------------------------


def _helical(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    mn = read(inputs, "normalModule", "length")
    beta = read(inputs, "helixAngle", "angle")
    z1 = _teeth(inputs, "pinionTeeth", 6)
    z2 = None if inputs.get("gearTeeth") is None else _teeth(inputs, "gearTeeth", 6)
    alpha_n = _pressure_angle(inputs, "normalPressureAngle")
    if beta > math.radians(45):
        raise num.InputRangeError("helixAngle must be above 0° and at most 45°.")
    mt = mn / math.cos(beta)
    alpha_t = math.atan(math.tan(alpha_n) / math.cos(beta))
    d1 = z1 * mt
    ha, hf = mn, 1.25 * mn
    db1 = d1 * math.cos(alpha_t)
    pt, pn = math.pi * mt, math.pi * mn
    px = pt / math.tan(beta)
    zv1 = z1 / math.cos(beta) ** 3
    outputs = {
        "transverseModule": out("length", mt, "mm"),
        "transversePressureAngle": out("angle", alpha_t, "deg"),
        "pinionPitchDiameter": out("length", d1, "mm"),
        "pinionBaseDiameter": out("length", db1, "mm"),
        "addendum": out("length", ha, "mm"),
        "dedendum": out("length", hf, "mm"),
        "pinionTipDiameter": out("length", d1 + 2 * ha, "mm"),
        "pinionRootDiameter": out("length", d1 - 2 * hf, "mm"),
        "normalPitch": out("length", pn, "mm"),
        "transversePitch": out("length", pt, "mm"),
        "axialPitch": out("length", px, "mm"),
        "pinionVirtualTeeth": out("count", zv1, "1"),
    }
    steps = [
        step("transverseModule", "mt = mn/cos β", "length", mt, "mm"),
        step("transversePressureAngle", "αt = atan(tan αn/cos β)", "angle", alpha_t, "deg"),
        step("pinionPitchDiameter", "d = z·mn/cos β", "length", d1, "mm"),
        step("pinionBaseDiameter", "db = d·cos αt", "length", db1, "mm"),
    ]
    trace = (
        f"mt = {shown('length', mn, 'mm')}/cos {shown('angle', beta, 'deg')} = "
        f"{shown('length', mt, 'mm')}; d₁ = {shown('length', d1, 'mm')}"
    )
    if z2 is not None:
        d2 = z2 * mt
        centre = (d1 + d2) / 2
        outputs |= {
            "gearPitchDiameter": out("length", d2, "mm"),
            "gearBaseDiameter": out("length", d2 * math.cos(alpha_t), "mm"),
            "gearTipDiameter": out("length", d2 + 2 * ha, "mm"),
            "gearRootDiameter": out("length", d2 - 2 * hf, "mm"),
            "centreDistance": out("length", centre, "mm"),
            "gearVirtualTeeth": out("count", z2 / math.cos(beta) ** 3, "1"),
            "gearRatio": out("ratio", z2 / z1, "1"),
        }
        steps.append(step("centreDistance", "a = (z₁ + z₂)·mn/(2 cos β)", "length", centre, "mm"))
        trace += f", a = {shown('length', centre, 'mm')}"
    steps += [
        step("axialPitch", "px = π·mt/tan β", "length", px, "mm"),
        step("pinionVirtualTeeth", "zv = z/cos³β", "count", zv1, "1"),
    ]
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "gear.helical-geometry.v1",
        "keywords": [
            "헬리컬기어",
            "헬리컬",
            "비틀림각",
            "치직각모듈",
            "축직각모듈",
            "치직각압력각",
            "상당평기어",
            "상당잇수",
            "축방향피치",
            "피치원지름",
            "기어",
            "피치원 지름",
            "중심거리",
            "helical",
            "helix angle",
            "normal module",
            "virtual teeth",
            "axial pitch",
        ],
        "title": "헬리컬기어 치수 (치직각 방식)",
        "titleEn": "Helical gear geometry, normal module system",
        "domain": "기어",
        "summary": "Transverse module and pressure angle, pitch, base, tip and root diameters, standard centre distance, normal, transverse and axial pitch, and virtual (equivalent spur) tooth counts of a parallel-axis helical gear pair given in the normal module system.",
        "latex": r"m_t=\frac{m_n}{\cos\beta},\quad \tan\alpha_t=\frac{\tan\alpha_n}{\cos\beta},\quad d=z\,m_t,\quad d_b=d\cos\alpha_t,\quad a=\frac{(z_1+z_2)m_n}{2\cos\beta},\quad p_x=\frac{\pi m_t}{\tan\beta},\quad z_v=\frac{z}{\cos^3\beta}",
        "sourceIds": source_ids("gear.helical-geometry.v1"),
        "assumptions": [
            "Normal module system (the hob is a standard rack in the normal plane): normalModule and normalPressureAngle (default 20°) are the standard values; the transverse values follow from the helix angle.",
            "Full-depth teeth without profile shift: addendum 1·mn and dedendum 1.25·mn, at the standard centre distance. The two gears of a parallel pair have equal helix angles of opposite hand.",
            "The virtual tooth count z/cos³β is the tooth count of the equivalent spur gear used to read the Lewis form factor or AGMA geometry factor for a helical gear.",
            "Axial pitch is used to choose the face width: a face width of at least one axial pitch gives an overlap ratio of 1 or more (NPTEL's worked example uses 1.2 axial pitches).",
            "Tooth forces, including the axial thrust, come from gear.tooth-forces.v1 with the helix angle.",
            "gearTeeth is optional: without it the pinion is sized on its own, and the mate's diameters, the centre distance, the mate's virtual tooth count and the ratio are left out.",
        ],
        "contract": contract(),
        "inputs": {
            "normalModule": quantity("length", "m"),
            "helixAngle": quantity("angle", "rad"),
            "pinionTeeth": quantity("count", "1"),
            "gearTeeth": quantity("count", "1", required=False),
            "normalPressureAngle": optional_quantity("angle", "rad", _deg(20)),
        },
        "outputs": {
            "transverseModule": quantity("length", "m"),
            "transversePressureAngle": quantity("angle", "rad"),
            "pinionPitchDiameter": quantity("length", "m"),
            "gearPitchDiameter": quantity("length", "m", required=False),
            "pinionBaseDiameter": quantity("length", "m"),
            "gearBaseDiameter": quantity("length", "m", required=False),
            "addendum": quantity("length", "m"),
            "dedendum": quantity("length", "m"),
            "pinionTipDiameter": quantity("length", "m"),
            "gearTipDiameter": quantity("length", "m", required=False),
            "pinionRootDiameter": quantity("length", "m"),
            "gearRootDiameter": quantity("length", "m", required=False),
            "centreDistance": quantity("length", "m", required=False),
            "normalPitch": quantity("length", "m"),
            "transversePitch": quantity("length", "m"),
            "axialPitch": quantity("length", "m"),
            "pinionVirtualTeeth": quantity("count", "1"),
            "gearVirtualTeeth": quantity("count", "1", required=False),
            "gearRatio": quantity("ratio", "1", required=False),
        },
        "calculate": _helical,
    }
)


# --- gear.contact-ratio.v1 ----------------------------------------------------------------


def _contact_ratio(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    da1 = read(inputs, "pinionTipDiameter", "length")
    da2 = read(inputs, "gearTipDiameter", "length")
    db1 = read(inputs, "pinionBaseDiameter", "length")
    db2 = read(inputs, "gearBaseDiameter", "length")
    centre = read(inputs, "centreDistance", "length")
    z1 = _teeth(inputs, "pinionTeeth", 6)
    working, path, along = _path_of_contact(da1 / 2, db1 / 2, da2 / 2, db2 / 2, centre)
    base_pitch = math.pi * db1 / z1
    contact = path / base_pitch
    outputs = {
        "workingPressureAngle": out("angle", working, "deg"),
        "pathOfContact": out("length", path, "mm"),
        "basePitch": out("length", base_pitch, "mm"),
        "contactRatio": out("ratio", contact, "1"),
        "interference": text_value(_interference(da1 / 2, db1 / 2, da2 / 2, db2 / 2, along)),
    }
    steps = [
        step("workingPressureAngle", "αw = acos((rb1 + rb2)/a)", "angle", working, "deg"),
        step("pathOfContact", "√(ra1²−rb1²) + √(ra2²−rb2²) − a·sin αw", "length", path, "mm"),
        step("basePitch", "pb = π·db1/z₁", "length", base_pitch, "mm"),
        step("contactRatio", "ε = g/pb", "ratio", contact, "1"),
    ]
    trace = (
        f"g = {shown('length', path, 'mm')}, pb = {shown('length', base_pitch, 'mm')}, "
        f"ε = {contact:.4g}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "gear.contact-ratio.v1",
        "keywords": [
            "물림률",
            "접촉률",
            "정면물림률",
            "물림길이",
            "작용선",
            "물림압력각",
            "간섭",
            "contact ratio",
            "path of contact",
            "line of action",
            "working pressure angle",
            "interference",
        ],
        "title": "스퍼기어 물림률 (이끝원·기초원·중심거리)",
        "titleEn": "Contact ratio of a spur gear pair from tip and base circles",
        "domain": "기어",
        "summary": "Transverse contact ratio of an external involute spur pair from the actual tip and base diameters and the actual centre distance, with the working pressure angle, the length of the path of contact and an involute interference check. Works for profile-shifted gears and stretched centre distances.",
        "latex": r"\cos\alpha_w=\frac{r_{b1}+r_{b2}}{a},\quad g_\alpha=\sqrt{r_{a1}^2-r_{b1}^2}+\sqrt{r_{a2}^2-r_{b2}^2}-a\sin\alpha_w,\quad p_b=\frac{\pi d_{b1}}{z_1},\quad \varepsilon_\alpha=\frac{g_\alpha}{p_b}",
        "sourceIds": source_ids("gear.contact-ratio.v1"),
        "assumptions": [
            "External spur pair with involute flanks up to the tip circle; for a helical pair, give the transverse base diameters and this returns the transverse contact ratio only (the overlap ratio b·tan β/pt adds to it).",
            "The working pressure angle follows from the actual centre distance; a centre distance larger than standard lowers the contact ratio.",
            "Tip chamfers, tip relief and backlash are not included; they shorten the real path of contact.",
            "interference reports which flank the mate's tip passes below the base-circle tangency point; it is a geometric check, not a cutter undercut check.",
            "For standard full-depth gears at the standard centre distance, gear.spur-geometry.v1 gives the same result directly from module and teeth.",
        ],
        "contract": contract(),
        "inputs": {
            "pinionTipDiameter": quantity("length", "m"),
            "gearTipDiameter": quantity("length", "m"),
            "pinionBaseDiameter": quantity("length", "m"),
            "gearBaseDiameter": quantity("length", "m"),
            "centreDistance": quantity("length", "m"),
            "pinionTeeth": quantity("count", "1"),
        },
        "outputs": {
            "workingPressureAngle": quantity("angle", "rad"),
            "pathOfContact": quantity("length", "m"),
            "basePitch": quantity("length", "m"),
            "contactRatio": quantity("ratio", "1"),
            "interference": text_output(),
        },
        "calculate": _contact_ratio,
    }
)


# --- gear.tooth-forces.v1 -----------------------------------------------------------------


def _forces(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    d = read(inputs, "pitchDiameter", "length")
    alpha_n = _pressure_angle(inputs, "normalPressureAngle")
    beta = read_optional(inputs, "helixAngle", "angle", 0.0)
    speed = read_optional(inputs, "angularSpeed", "angularSpeed", 0.0)
    torque = read_optional(inputs, "torque", "torque", 0.0)
    power = read_optional(inputs, "power", "power", 0.0)
    if not 0 <= beta <= math.radians(45):
        raise num.InputRangeError("helixAngle must be between 0° (spur) and 45°.")
    if speed < 0 or torque < 0 or power < 0:
        raise num.InputRangeError("torque, power and angularSpeed must not be negative.")
    if torque > 0 and power > 0:
        raise num.InputRangeError("Give either torque or power with angularSpeed, not both.")
    if torque == 0:
        if power == 0 or speed == 0:
            raise num.InputRangeError("Give torque, or power together with angularSpeed.")
        torque = power / speed
    else:
        power = torque * speed
    alpha_t = math.atan(math.tan(alpha_n) / math.cos(beta))
    ft = 2 * torque / d
    fr = ft * math.tan(alpha_t)
    fa = ft * math.tan(beta)
    fn = ft / (math.cos(alpha_n) * math.cos(beta))
    velocity = speed * d / 2
    outputs = {"torque": out("torque", torque, "N·m")}
    # Power and pitch-line velocity need a speed; without one they are left out, not 0.
    if speed > 0 or power > 0:
        outputs["power"] = out("power", power, "kW")
    if speed > 0:
        outputs["pitchLineVelocity"] = out("speed", velocity, "m/s")
    outputs |= {
        "transversePressureAngle": out("angle", alpha_t, "deg"),
        "tangentialForce": out("force", ft, "N"),
        "radialForce": out("force", fr, "N"),
        "axialForce": out("force", fa, "N"),
        "normalForce": out("force", fn, "N"),
    }
    steps = [
        step("tangentialForce", "Ft = 2T/d", "force", ft, "N"),
        step("transversePressureAngle", "αt = atan(tan αn/cos β)", "angle", alpha_t, "deg"),
        step("radialForce", "Fr = Ft·tan αt", "force", fr, "N"),
        step("axialForce", "Fa = Ft·tan β", "force", fa, "N"),
        step("normalForce", "Fn = Ft/(cos αn·cos β)", "force", fn, "N"),
    ]
    trace = (
        f"Ft = 2·{shown('torque', torque, 'N·m')}/{shown('length', d, 'mm')} = "
        f"{shown('force', ft, 'N')}; Fr = {shown('force', fr, 'N')}, Fa = {shown('force', fa, 'N')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "gear.tooth-forces.v1",
        "keywords": [
            "기어력",
            "치면하중",
            "접선력",
            "반경방향력",
            "반경력",
            "축방향력",
            "스러스트",
            "전달력",
            "피치원속도",
            "스퍼기어",
            "헬리컬기어",
            "gear force",
            "tangential",
            "radial",
            "thrust",
            "axial",
            "pitch line velocity",
        ],
        "title": "스퍼·헬리컬기어 치면 하중 (접선·반경·축방향)",
        "titleEn": "Spur and helical gear tooth forces",
        "domain": "기어",
        "summary": "Tangential, radial, axial and total normal tooth force at the pitch circle of a spur or helical gear from the transmitted torque (or power and speed), with the pitch-line velocity. These are the loads on the shaft and bearings and the input to the Lewis and contact-stress checks.",
        "latex": r"F_t=\frac{2T}{d}=\frac{P}{v},\quad \tan\alpha_t=\frac{\tan\alpha_n}{\cos\beta},\quad F_r=F_t\tan\alpha_t,\quad F_a=F_t\tan\beta,\quad F_n=\frac{F_t}{\cos\alpha_n\cos\beta},\quad v=\frac{\omega d}{2}",
        "sourceIds": source_ids("gear.tooth-forces.v1"),
        "assumptions": [
            "The whole load acts at the pitch point, in the mid-plane of the face; friction and power loss in the mesh are ignored, so both gears carry the same forces with opposite signs.",
            "Spur gear: leave helixAngle at 0, then the axial force is 0 and normalPressureAngle is simply the pressure angle. Helical gear: give the helix angle and the normal pressure angle (default 20°); pitchDiameter is the transverse pitch diameter z·mn/cos β (from gear.helical-geometry.v1).",
            "Give torque, or power together with angularSpeed; with torque and angularSpeed both given the power is also reported. Without a speed the pitch-line velocity and power are left out.",
            "Direction of the axial force depends on the hand of the helix and the sense of rotation; check it on a sketch before choosing which bearing takes the thrust.",
            "For bevel gears use gear.straight-bevel-geometry.v1; for worm gears use gear.worm-geometry-efficiency.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "pitchDiameter": quantity("length", "m"),
            "torque": quantity("torque", "N·m", required=False),
            "power": quantity("power", "W", required=False),
            "angularSpeed": quantity("angularSpeed", "rad/s", required=False),
            "normalPressureAngle": optional_quantity("angle", "rad", _deg(20)),
            "helixAngle": optional_quantity("angle", "rad", 0),
        },
        "outputs": {
            "torque": quantity("torque", "N·m"),
            "power": quantity("power", "W", required=False),
            "pitchLineVelocity": quantity("speed", "m/s", required=False),
            "transversePressureAngle": quantity("angle", "rad"),
            "tangentialForce": quantity("force", "N"),
            "radialForce": quantity("force", "N"),
            "axialForce": quantity("force", "N"),
            "normalForce": quantity("force", "N"),
        },
        "calculate": _forces,
    }
)


# --- gear.lewis-bending-stress.v1 ---------------------------------------------------------

# Shigley (Budynas–Nisbett) Table 14-2: Lewis form factor Y, 20° full-depth teeth.
LEWIS_Y = [
    (12, 0.245),
    (13, 0.261),
    (14, 0.277),
    (15, 0.290),
    (16, 0.296),
    (17, 0.303),
    (18, 0.309),
    (19, 0.314),
    (20, 0.322),
    (21, 0.328),
    (22, 0.331),
    (24, 0.337),
    (26, 0.346),
    (28, 0.353),
    (30, 0.359),
    (34, 0.371),
    (38, 0.384),
    (43, 0.397),
    (50, 0.409),
    (60, 0.422),
    (75, 0.435),
    (100, 0.447),
    (150, 0.460),
    (300, 0.472),
    (400, 0.480),
]

# Shigley Eqs. (14-6a) to (14-6d), V in m/s: (constant, square-root form).
BARTH = {"cast": (3.05, False), "cut": (6.1, False), "hobbed": (3.56, True), "shaved": (5.56, True)}


def _lewis_y(teeth: float) -> float:
    if teeth < 12 or teeth > 400:
        raise num.InputRangeError(
            "teeth must be between 12 and 400 for the Lewis table; otherwise give lewisFormFactor."
        )
    for (z_lo, y_lo), (z_hi, y_hi) in zip(LEWIS_Y, LEWIS_Y[1:], strict=False):
        if z_lo <= teeth <= z_hi:
            return y_lo + (y_hi - y_lo) * (teeth - z_lo) / (z_hi - z_lo)
    return LEWIS_Y[-1][1]


def _lewis(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    # Without the tangential load the tooth's capacity at the allowable stress is the answer.
    has_force = inputs.get("tangentialForce") is not None
    ft = read(inputs, "tangentialForce", "force") if has_force else None
    b = read(inputs, "faceWidth", "length")
    m = read(inputs, "module", "length")
    y_given = read_optional(inputs, "lewisFormFactor", "ratio", 0.0)
    teeth = read_optional(inputs, "teeth", "count", 0.0)
    velocity = read_optional(inputs, "pitchLineVelocity", "speed", 0.0)
    profile = read_choice(inputs, "toothProfile", list(BARTH))
    allowable = read_optional(inputs, "allowableStress", "stress", 0.0)
    if velocity < 0 or allowable < 0 or y_given < 0:
        raise num.InputRangeError(
            "pitchLineVelocity, allowableStress and lewisFormFactor must not be negative."
        )
    if y_given > 0:
        if y_given > 0.6:
            raise num.InputRangeError("lewisFormFactor Y is about 0.2 to 0.5 (Shigley Table 14-2).")
        form = y_given
    elif teeth > 0:
        form = _lewis_y(teeth)
    else:
        raise num.InputRangeError("Give lewisFormFactor, or teeth to read it from Table 14-2.")
    constant, root = BARTH[profile]
    kv = (constant + (math.sqrt(velocity) if root else velocity)) / constant
    if ft is None:
        if allowable <= 0:
            raise num.InputRangeError(
                "Give tangentialForce for the bending stress, or allowableStress for the "
                "allowable tangential force."
            )
        capacity = allowable * b * m * form / kv
        outputs = {
            "lewisFormFactor": out("ratio", form, "1"),
            "velocityFactor": out("ratio", kv, "1"),
            "allowableTangentialForce": out("force", capacity, "N"),
        }
        steps = [
            step("lewisFormFactor", "Y (given or Table 14-2)", "ratio", form, "1"),
            step("velocityFactor", f"Kv, Barth/AGMA {profile} profile", "ratio", kv, "1"),
            step("allowableTangentialForce", "Wt = σ_allow·b·m·Y/Kv", "force", capacity, "N"),
        ]
        trace = (
            f"Wt = {shown('stress', allowable, 'MPa')}·{shown('length', b, 'mm')}·"
            f"{shown('length', m, 'mm')}·{form:.4g}/{kv:.4g} = {shown('force', capacity, 'N')}"
        )
        return result(outputs, steps, trace)
    stress = kv * ft / (b * m * form)
    outputs = {
        "lewisFormFactor": out("ratio", form, "1"),
        "velocityFactor": out("ratio", kv, "1"),
        "bendingStress": out("stress", stress, "MPa"),
    }
    steps = [
        step("lewisFormFactor", "Y (given or Table 14-2)", "ratio", form, "1"),
        step("velocityFactor", f"Kv, Barth/AGMA {profile} profile", "ratio", kv, "1"),
        step("bendingStress", "σ = Kv·Wt/(b·m·Y)", "stress", stress, "MPa"),
    ]
    if allowable > 0:
        outputs["safetyFactor"] = out("ratio", allowable / stress, "1")
        outputs["allowableTangentialForce"] = out("force", allowable * b * m * form / kv, "N")
        steps.append(step("safetyFactor", "n = σ_allow/σ", "ratio", allowable / stress, "1"))
    trace = (
        f"σ = {kv:.4g}·{shown('force', ft, 'N')}/({shown('length', b, 'mm')}·"
        f"{shown('length', m, 'mm')}·{form:.4g}) = {shown('stress', stress, 'MPa')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "gear.lewis-bending-stress.v1",
        "keywords": [
            "루이스",
            "루이스식",
            "치형계수",
            "굽힘응력",
            "이뿌리응력",
            "굽힘강도",
            "속도계수",
            "바스",
            "기어강도",
            "lewis",
            "form factor",
            "bending stress",
            "barth",
            "velocity factor",
            "tooth strength",
        ],
        "title": "기어 이 굽힘 응력 (루이스식·속도계수)",
        "titleEn": "Gear tooth bending stress, Lewis equation with velocity factor",
        "domain": "기어",
        "summary": "Tooth-root bending stress of a spur gear by the Lewis equation with the Barth/AGMA velocity factor, in SI form, and the safety factor and allowable tangential load against a given allowable stress. A preliminary sizing check, not the full AGMA 2001 rating.",
        "latex": r"\sigma=\frac{K_v W_t}{b\,m\,Y},\quad K_v=\frac{3.05+V}{3.05},\ \frac{6.1+V}{6.1},\ \frac{3.56+\sqrt{V}}{3.56},\ \frac{5.56+\sqrt{V}}{5.56}\ (V\ \mathrm{in\ m/s}),\quad n=\frac{\sigma_{\mathrm{allow}}}{\sigma}",
        "sourceIds": source_ids("gear.lewis-bending-stress.v1"),
        "assumptions": [
            "Lewis model: the full tangential load acts at the tip of one tooth, treated as a cantilever; the radial load's compression, load sharing and fillet stress concentration are ignored. Shigley calls this a rough estimate for preliminary sizing only.",
            "Y is the Lewis form factor for 20° full-depth teeth (Shigley Table 14-2). Give lewisFormFactor directly, or give teeth (12 to 400) to interpolate the table linearly. For a helical gear use the virtual tooth count z/cos³β and the normal module, and the face width.",
            "toothProfile picks the velocity factor: cast (cast iron, cast profile), cut (cut or milled, default), hobbed (hobbed or shaped) or shaved (shaved or ground). pitchLineVelocity defaults to 0, giving Kv = 1 (static).",
            "allowableStress is optional, for example yield strength divided by a design factor or a corrected endurance limit (fatigue.endurance-limit.v1). Overload, load-distribution, size, rim and life factors of AGMA 2001 are not included.",
            "Get tangentialForce and pitchLineVelocity from gear.tooth-forces.v1.",
            "tangentialForce is optional when allowableStress is given: without it only the allowable tangential force (with Y and Kv) is given, and bendingStress and safetyFactor, which need the load, are left out.",
        ],
        "contract": contract(),
        "inputs": {
            "tangentialForce": quantity("force", "N", required=False),
            "faceWidth": quantity("length", "m"),
            "module": quantity("length", "m"),
            "lewisFormFactor": optional_quantity("ratio", "1", 0),
            "teeth": optional_quantity("count", "1", 0),
            "pitchLineVelocity": optional_quantity("speed", "m/s", 0),
            "toothProfile": choice(
                list(BARTH), required=False, default={"kind": "literal", "value": "cut"}
            ),
            "allowableStress": optional_quantity("stress", "Pa", 0),
        },
        "outputs": {
            "lewisFormFactor": quantity("ratio", "1"),
            "velocityFactor": quantity("ratio", "1"),
            "bendingStress": quantity("stress", "Pa", required=False),
            "safetyFactor": quantity("ratio", "1", required=False),
            "allowableTangentialForce": quantity("force", "N", required=False),
        },
        "calculate": _lewis,
    }
)


# --- gear.spur-contact-stress.v1 ----------------------------------------------------------


def _contact(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    ft = read(inputs, "tangentialForce", "force")
    b = read(inputs, "faceWidth", "length")
    d1 = read(inputs, "pinionPitchDiameter", "length")
    d2 = read(inputs, "gearPitchDiameter", "length")
    alpha = _pressure_angle(inputs, "pressureAngle")
    e1 = read(inputs, "pinionElasticModulus", "stress")
    nu1 = read(inputs, "pinionPoissonRatio", "ratio", minimum="non-negative")
    e2 = read_optional(inputs, "gearElasticModulus", "stress", e1)
    nu2 = read_optional(inputs, "gearPoissonRatio", "ratio", nu1)
    kv = read_optional(inputs, "velocityFactor", "ratio", 1.0)
    strength = read_optional(inputs, "surfaceEnduranceStrength", "stress", 0.0)
    if e2 <= 0:
        raise num.InputRangeError("gearElasticModulus must be positive.")
    if not (0 <= nu1 < 0.5 and 0 <= nu2 < 0.5):
        raise num.InputRangeError("Poisson's ratios must be at least 0 and below 0.5.")
    if kv < 1:
        raise num.InputRangeError("velocityFactor must be at least 1.")
    if strength < 0:
        raise num.InputRangeError("surfaceEnduranceStrength must not be negative.")
    cp = math.sqrt(1 / (math.pi * ((1 - nu1**2) / e1 + (1 - nu2**2) / e2)))
    r1 = d1 * math.sin(alpha) / 2
    r2 = d2 * math.sin(alpha) / 2
    sigma = cp * math.sqrt(kv * ft / (b * math.cos(alpha)) * (1 / r1 + 1 / r2))
    outputs = {
        "pinionCurvatureRadius": out("length", r1, "mm"),
        "gearCurvatureRadius": out("length", r2, "mm"),
        "contactStress": out("stress", sigma, "MPa"),
    }
    steps = [
        {
            "label": "elasticCoefficient",
            "expression": "Cp = √(1/(π((1−ν₁²)/E₁ + (1−ν₂²)/E₂)))",
            "value": cp / math.sqrt(MPA),
            "unit": "√MPa",
        },
        step("pinionCurvatureRadius", "r₁ = d₁·sin α/2", "length", r1, "mm"),
        step("gearCurvatureRadius", "r₂ = d₂·sin α/2", "length", r2, "mm"),
        step("contactStress", "σc = Cp·√(Kv·Wt/(b·cos α)·(1/r₁ + 1/r₂))", "stress", sigma, "MPa"),
    ]
    if strength > 0:
        outputs["stressSafetyFactor"] = out("ratio", strength / sigma, "1")
        outputs["loadSafetyFactor"] = out("ratio", (strength / sigma) ** 2, "1")
        steps.append(
            step("loadSafetyFactor", "n = (Sc/σc)²", "ratio", (strength / sigma) ** 2, "1")
        )
    trace = (
        f"Cp = {cp / math.sqrt(MPA):.6g} √MPa; σc = {shown('stress', sigma, 'MPa')} "
        f"(r₁ = {shown('length', r1, 'mm')}, r₂ = {shown('length', r2, 'mm')})"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "gear.spur-contact-stress.v1",
        "keywords": [
            "접촉응력",
            "헤르츠",
            "면압",
            "치면강도",
            "피팅",
            "탄성계수",
            "곡률반경",
            "기어강도",
            "contact stress",
            "hertz",
            "pitting",
            "surface durability",
            "elastic coefficient",
            "Cp",
        ],
        "title": "스퍼기어 치면 접촉 응력 (헤르츠)",
        "titleEn": "Spur gear Hertzian contact stress at the pitch point",
        "domain": "기어",
        "summary": "Hertzian contact (pitting) stress of an external spur gear pair at the pitch point, from the tangential load, face width, pitch diameters, pressure angle and the two materials' elastic constants, with an optional velocity factor and safety factors against a surface endurance strength.",
        "latex": r"C_p=\left[\frac{1}{\pi\left(\frac{1-\nu_1^2}{E_1}+\frac{1-\nu_2^2}{E_2}\right)}\right]^{1/2},\quad r_{1,2}=\frac{d_{1,2}\sin\alpha}{2},\quad \sigma_c=C_p\left[\frac{K_v W_t}{b\cos\alpha}\left(\frac{1}{r_1}+\frac{1}{r_2}\right)\right]^{1/2},\quad n=\left(\frac{S_c}{\sigma_c}\right)^2",
        "sourceIds": source_ids("gear.spur-contact-stress.v1"),
        "assumptions": [
            "Hertz line contact of two cylinders with the involute radii of curvature at the pitch point, where pitting usually starts; the full load is on one tooth pair and sliding is ignored. Shigley Eq. 14-14 form, reported as a positive (compressive) magnitude.",
            "External spur gears only. For a helical pair this simple form is not exact; use it only as a rough indication with the transverse values.",
            "The full AGMA 2001 factor set (overload, size, load-distribution, surface condition, geometry factor I, life and reliability) is not included; velocityFactor (default 1) can carry Kv from gear.lewis-bending-stress.v1.",
            "gearElasticModulus and gearPoissonRatio default to the pinion's values (same material). Steel on steel (E ≈ 207 GPa, ν ≈ 0.3) gives Cp ≈ 190 √MPa.",
            "surfaceEnduranceStrength is optional. Because stress grows with the square root of load, the load-based safety factor is (Sc/σc)² and the stress-based one is Sc/σc; say which one you compare.",
        ],
        "contract": contract(),
        "inputs": {
            "tangentialForce": quantity("force", "N"),
            "faceWidth": quantity("length", "m"),
            "pinionPitchDiameter": quantity("length", "m"),
            "gearPitchDiameter": quantity("length", "m"),
            "pinionElasticModulus": quantity("stress", "Pa"),
            "pinionPoissonRatio": quantity("ratio", "1"),
            "gearElasticModulus": quantity("stress", "Pa", required=False),
            "gearPoissonRatio": quantity("ratio", "1", required=False),
            "pressureAngle": optional_quantity("angle", "rad", _deg(20)),
            "velocityFactor": optional_quantity("ratio", "1", 1),
            "surfaceEnduranceStrength": optional_quantity("stress", "Pa", 0),
        },
        "outputs": {
            "pinionCurvatureRadius": quantity("length", "m"),
            "gearCurvatureRadius": quantity("length", "m"),
            "contactStress": quantity("stress", "Pa"),
            "stressSafetyFactor": quantity("ratio", "1", required=False),
            "loadSafetyFactor": quantity("ratio", "1", required=False),
        },
        "calculate": _contact,
    }
)


# --- gear.train-ratio.v1 ------------------------------------------------------------------


def _train(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    stages: list[tuple[int, int]] = [
        (_teeth(inputs, "stage1DriverTeeth"), _teeth(inputs, "stage1DrivenTeeth"))
    ]
    for n in (2, 3):
        driver = read_optional(inputs, f"stage{n}DriverTeeth", "count", 0.0)
        driven = read_optional(inputs, f"stage{n}DrivenTeeth", "count", 0.0)
        if driver == 0 and driven == 0:
            continue
        if len(stages) != n - 1:
            raise num.InputRangeError(f"Fill stage {n - 1} before stage {n}.")
        stages.append(
            (_teeth(inputs, f"stage{n}DriverTeeth"), _teeth(inputs, f"stage{n}DrivenTeeth"))
        )
    speed = read_optional(inputs, "inputSpeed", "angularSpeed", 0.0)
    torque = read_optional(inputs, "inputTorque", "torque", 0.0)
    efficiency = read_optional(inputs, "stageEfficiency", "ratio", 1.0)
    if speed < 0 or torque < 0:
        raise num.InputRangeError("inputSpeed and inputTorque must not be negative.")
    if not 0 < efficiency <= 1:
        raise num.InputRangeError("stageEfficiency must be above 0 and at most 1.")
    ratio = math.prod(driven / driver for driver, driven in stages)
    overall_eff = efficiency ** len(stages)
    sense = "same as input" if len(stages) % 2 == 0 else "opposite to input"
    outputs = {
        "overallRatio": out("ratio", ratio, "1"),
        "stageCount": out("count", len(stages), "1"),
        "overallEfficiency": out("ratio", overall_eff, "1"),
    }
    steps = [
        step(f"stage{i}Ratio", f"i{i} = {driven}/{driver}", "ratio", driven / driver, "1")
        for i, (driver, driven) in enumerate(stages, 1)
    ]
    steps.append(step("overallRatio", "i = Π z_driven/z_driver", "ratio", ratio, "1"))
    # The output speed and torque only for an input speed or torque that was given.
    if inputs.get("inputSpeed") is not None:
        outputs["outputSpeed"] = out("angularSpeed", speed / ratio, "r/min")
        steps.append(step("outputSpeed", "n_out = n_in/i", "angularSpeed", speed / ratio, "r/min"))
    if inputs.get("inputTorque") is not None:
        outputs["outputTorque"] = out("torque", torque * ratio * overall_eff, "N·m")
        steps.append(
            step(
                "outputTorque", "T_out = T_in·i·η^k", "torque", torque * ratio * overall_eff, "N·m"
            )
        )
    outputs["outputRotation"] = text_value(sense)
    trace = " × ".join(f"{driven}/{driver}" for driver, driven in stages) + f" = {ratio:.6g}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "gear.train-ratio.v1",
        "keywords": [
            "기어열",
            "기어트레인",
            "감속비",
            "속도비",
            "다단",
            "복합기어열",
            "2단감속",
            "중간기어",
            "아이들기어",
            "회전방향",
            "gear train",
            "compound",
            "reduction ratio",
            "speed ratio",
            "idler",
        ],
        "title": "기어열 감속비·출력 속도·토크 (잇수)",
        "titleEn": "Gear train ratio, output speed and torque from tooth counts",
        "domain": "기어",
        "summary": "Overall speed ratio of a simple or compound train of up to three external gear meshes from the driver and driven tooth counts, with the output speed, output torque after mesh losses and the output's sense of rotation.",
        "latex": r"i=\prod_{k}\frac{z_{\mathrm{driven},k}}{z_{\mathrm{driver},k}}=\frac{n_{\mathrm{in}}}{n_{\mathrm{out}}},\quad T_{\mathrm{out}}=T_{\mathrm{in}}\,i\,\eta^{k}",
        "sourceIds": source_ids("gear.train-ratio.v1"),
        "assumptions": [
            "Each stage is one external mesh between a driver and a driven gear; in a compound train the driven gear of one stage and the driver of the next share a shaft. Fill stages in order; leave unused stages at 0.",
            "An idler gear does not change the ratio (its teeth cancel), so leave it out of the teeth, but each idler reverses the output rotation again. Internal (ring) gears keep the sense of rotation. Planetary trains are not covered.",
            "stageEfficiency (default 1) is applied once per stage; take it from the gear supplier or a handbook.",
            "inputSpeed and inputTorque are optional; outputSpeed and outputTorque are given only for the one that was given. For reflected inertia and motor-side torque with a known ratio, chain to gearbox.kinematics.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "stage1DriverTeeth": quantity("count", "1"),
            "stage1DrivenTeeth": quantity("count", "1"),
            "stage2DriverTeeth": optional_quantity("count", "1", 0),
            "stage2DrivenTeeth": optional_quantity("count", "1", 0),
            "stage3DriverTeeth": optional_quantity("count", "1", 0),
            "stage3DrivenTeeth": optional_quantity("count", "1", 0),
            "inputSpeed": quantity("angularSpeed", "rad/s", required=False),
            "inputTorque": quantity("torque", "N·m", required=False),
            "stageEfficiency": optional_quantity("ratio", "1", 1),
        },
        "outputs": {
            "overallRatio": quantity("ratio", "1"),
            "stageCount": quantity("count", "1"),
            "overallEfficiency": quantity("ratio", "1"),
            "outputSpeed": quantity("angularSpeed", "rad/s", required=False),
            "outputTorque": quantity("torque", "N·m", required=False),
            "outputRotation": text_output(),
        },
        "calculate": _train,
    }
)


# --- gear.worm-geometry-efficiency.v1 -----------------------------------------------------


def _worm(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    has_diameter = inputs.get("wormPitchDiameter") is not None
    if has_diameter == (inputs.get("leadAngle") is not None):
        raise num.InputRangeError("Give exactly one of wormPitchDiameter or leadAngle.")
    mx = read(inputs, "axialModule", "length") if inputs.get("axialModule") is not None else None
    z1 = _teeth(inputs, "wormStarts", 1) if inputs.get("wormStarts") is not None else None
    z2 = _teeth(inputs, "wheelTeeth", 10) if inputs.get("wheelTeeth") is not None else None
    angle = _pressure_angle(inputs, "pressureAngle")
    plane = read_choice(inputs, "pressureAnglePlane", ["normal", "axial"])
    # The friction coefficient feeds only the efficiency and the self-locking verdict; the
    # geometry and the sliding velocity (to read μ from a chart) need none.
    has_mu = inputs.get("frictionCoefficient") is not None
    mu = read(inputs, "frictionCoefficient", "ratio", minimum="non-negative") if has_mu else 0.0
    speed = read_optional(inputs, "wormSpeed", "angularSpeed", 0.0)
    if mu >= 0.5:
        raise num.InputRangeError("frictionCoefficient must be at least 0 and below 0.5.")
    if speed < 0:
        raise num.InputRangeError("wormSpeed must not be negative.")
    axial_pitch = None if mx is None else math.pi * mx
    lead = None if axial_pitch is None or z1 is None else axial_pitch * z1
    if has_diameter:
        if lead is None:
            raise num.InputRangeError(
                "axialModule and wormStarts are needed with wormPitchDiameter to find the lead "
                "angle; or give leadAngle instead."
            )
        d1 = read(inputs, "wormPitchDiameter", "length")
        gamma = math.atan(lead / (math.pi * d1))
    else:
        gamma = read(inputs, "leadAngle", "angle")
        if gamma >= math.pi / 2:
            raise num.InputRangeError("leadAngle must be above 0° and below 90°.")
        d1 = None if lead is None else lead / (math.pi * math.tan(gamma))
    alpha_n = math.atan(math.tan(angle) * math.cos(gamma)) if plane == "axial" else angle
    eff = (math.cos(alpha_n) - mu * math.tan(gamma)) / (math.cos(alpha_n) + mu / math.tan(gamma))
    limit = math.cos(alpha_n) * math.tan(gamma)
    locking = "yes" if mu >= limit else "no"
    outputs: dict[str, Any] = {}
    steps = []
    if z2 is not None and mx is not None:
        d2 = z2 * mx
        outputs["wheelPitchDiameter"] = out("length", d2, "mm")
        if d1 is not None:
            centre = (d1 + d2) / 2
            outputs["centreDistance"] = out("length", centre, "mm")
    if axial_pitch is not None:
        outputs["axialPitch"] = out("length", axial_pitch, "mm")
    if lead is not None:
        outputs["lead"] = out("length", lead, "mm")
        steps.append(step("lead", "L = π·mx·z₁", "length", lead, "mm"))
    if not has_diameter and d1 is not None:
        outputs["wormPitchDiameter"] = out("length", d1, "mm")
        steps.append(step("wormPitchDiameter", "d₁ = L/(π·tan γ)", "length", d1, "mm"))
    outputs["leadAngle"] = out("angle", gamma, "deg")
    steps.append(
        step(
            "leadAngle",
            "γ = atan(L/(π·d₁))" if has_diameter else "γ (given)",
            "angle",
            gamma,
            "deg",
        )
    )
    if "centreDistance" in outputs:
        steps.append(step("centreDistance", "a = (d₁ + z₂·mx)/2", "length", centre, "mm"))
    outputs["normalPressureAngle"] = out("angle", alpha_n, "deg")
    if z1 is not None and z2 is not None:
        outputs["gearRatio"] = out("ratio", z2 / z1, "1")
    if has_mu:
        outputs["efficiency"] = out("ratio", eff, "1")
    outputs["selfLockingFrictionLimit"] = out("ratio", limit, "1")
    if has_mu:
        outputs["selfLocking"] = text_value(locking)
    steps.append(
        step("normalPressureAngle", "αn = atan(tan αx·cos γ) if axial", "angle", alpha_n, "deg")
    )
    if has_mu:
        steps.append(
            step("efficiency", "η = (cos αn − μ tan γ)/(cos αn + μ cot γ)", "ratio", eff, "1")
        )
    steps.append(step("selfLockingFrictionLimit", "μ ≥ cos αn·tan γ", "ratio", limit, "1"))
    has_speed = inputs.get("wormSpeed") is not None
    if d1 is not None and has_speed:
        sliding = speed * d1 / 2 / math.cos(gamma)
        outputs["slidingVelocity"] = out("speed", sliding, "m/s")
        steps.append(step("slidingVelocity", "Vs = ω₁·d₁/(2 cos γ)", "speed", sliding, "m/s"))
    if z1 is not None and z2 is not None and has_speed:
        outputs["wheelSpeed"] = out("angularSpeed", speed * z1 / z2, "r/min")
    tail = (
        f"; η = {eff:.4g}; self-locking: {locking}"
        if has_mu
        else f"; self-locking if μ ≥ {limit:.4g}"
    )
    if has_diameter:
        trace = (
            f"γ = atan({shown('length', lead, 'mm')}/(π·{shown('length', d1, 'mm')})) = "
            f"{shown('angle', gamma, 'deg')}{tail}"
        )
    else:
        trace = f"γ = {shown('angle', gamma, 'deg')}{tail}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "gear.worm-geometry-efficiency.v1",
        "keywords": [
            "웜기어",
            "웜",
            "웜휠",
            "리드",
            "리드각",
            "진입각",
            "줄수",
            "효율",
            "자립",
            "셀프로킹",
            "역구동",
            "미끄럼속도",
            "worm",
            "worm wheel",
            "lead angle",
            "self-locking",
            "efficiency",
            "back-driving",
        ],
        "title": "웜기어 치수·효율·자립 조건",
        "titleEn": "Worm gear geometry, efficiency and self-locking",
        "domain": "기어",
        "summary": "Wheel pitch diameter, centre distance, axial pitch, lead, lead angle, ratio and sliding velocity of a cylindrical worm pair in the axial module system, with the mesh efficiency when the worm drives and the self-locking (no back-driving) check from the friction coefficient.",
        "latex": r"p_x=\pi m_x,\quad L=z_1p_x,\quad \tan\gamma=\frac{L}{\pi d_1},\quad d_2=z_2m_x,\quad a=\frac{d_1+d_2}{2},\quad \eta=\frac{\cos\alpha_n-\mu\tan\gamma}{\cos\alpha_n+\mu\cot\gamma},\quad \mathrm{self\text{-}locking\ if}\ \mu\ge\cos\alpha_n\tan\gamma",
        "sourceIds": source_ids("gear.worm-geometry-efficiency.v1"),
        "assumptions": [
            "Cylindrical worm with a 90° shaft angle, axial module system: the worm's axial pitch equals the wheel's circular pitch, and the wheel helix angle equals the worm lead angle. The worm pitch diameter is a free choice, not set by the starts.",
            "pressureAngle (default 20°) is the normal pressure angle; set pressureAnglePlane to axial if the given angle is in the axial plane, and it is converted with tan αn = tan αx·cos γ.",
            "Efficiency is that of the mesh only with the worm driving; bearing, seal and churning losses lower the overall value. The friction coefficient depends on the sliding velocity and materials (about 0.024 at 7.8 m/s for a case-hardened steel worm on a phosphor-bronze wheel in NPTEL's worked example); read it from a friction chart at slidingVelocity.",
            "Self-locking means the wheel cannot drive the worm under static friction. Vibration or a lower running friction can still let a nominally self-locking drive creep, so do not rely on it alone as a brake for hoisting or safety loads.",
            "wormSpeed is optional; with it the sliding velocity and the wheel speed are reported, without it they are left out. Wheel strength and thermal rating are not checked.",
            "Give exactly one of wormPitchDiameter or leadAngle. With wormPitchDiameter, axialModule and wormStarts are needed to find the lead angle. With leadAngle, efficiency and self-locking need only it and frictionCoefficient; axialModule and wormStarts add the lead and the worm pitch diameter d₁ = L/(π·tan γ), and wheelTeeth adds the wheel diameter, ratio, centre distance and wheel speed.",
            "frictionCoefficient is optional: without it the geometry, selfLockingFrictionLimit and slidingVelocity are given (to read μ from a chart), and efficiency and selfLocking, which need μ, are left out.",
        ],
        "contract": contract(),
        "inputs": {
            "axialModule": quantity("length", "m", required=False),
            "wormStarts": quantity("count", "1", required=False),
            "wheelTeeth": quantity("count", "1", required=False),
            "wormPitchDiameter": quantity("length", "m", required=False),
            "leadAngle": quantity("angle", "rad", required=False),
            "frictionCoefficient": quantity("ratio", "1", required=False),
            "pressureAngle": optional_quantity("angle", "rad", _deg(20)),
            "pressureAnglePlane": choice(
                ["normal", "axial"], required=False, default={"kind": "literal", "value": "normal"}
            ),
            "wormSpeed": quantity("angularSpeed", "rad/s", required=False),
        },
        "outputs": {
            "wheelPitchDiameter": quantity("length", "m", required=False),
            "centreDistance": quantity("length", "m", required=False),
            "axialPitch": quantity("length", "m", required=False),
            "lead": quantity("length", "m", required=False),
            "wormPitchDiameter": quantity("length", "m", required=False),
            "leadAngle": quantity("angle", "rad"),
            "normalPressureAngle": quantity("angle", "rad"),
            "gearRatio": quantity("ratio", "1", required=False),
            "efficiency": quantity("ratio", "1", required=False),
            "selfLockingFrictionLimit": quantity("ratio", "1"),
            "selfLocking": {**text_output(), "required": False},
            "slidingVelocity": quantity("speed", "m/s", required=False),
            "wheelSpeed": quantity("angularSpeed", "rad/s", required=False),
        },
        "calculate": _worm,
    }
)


# --- gear.straight-bevel-geometry.v1 ------------------------------------------------------


def _bevel(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    m = read(inputs, "module", "length")
    z1 = _teeth(inputs, "pinionTeeth", 6)
    z2 = _teeth(inputs, "gearTeeth", 6)
    shaft = read_optional(inputs, "shaftAngle", "angle", math.pi / 2)
    alpha = _pressure_angle(inputs, "pressureAngle")
    b = read_optional(inputs, "faceWidth", "length", 0.0)
    torque = read_optional(inputs, "pinionTorque", "torque", 0.0)
    if not math.radians(10) <= shaft <= math.radians(170):
        raise num.InputRangeError("shaftAngle must be between 10° and 170° (90° is usual).")
    if b < 0 or torque < 0:
        raise num.InputRangeError("faceWidth and pinionTorque must not be negative.")
    if torque > 0 and b == 0:
        raise num.InputRangeError("faceWidth is needed to place the tooth forces at mid-face.")
    d1, d2 = z1 * m, z2 * m
    delta2 = math.atan2(math.sin(shaft), z1 / z2 + math.cos(shaft))
    delta1 = shaft - delta2
    cone = d2 / (2 * math.sin(delta2))
    if b >= cone:
        raise num.InputRangeError("faceWidth must be smaller than the cone distance.")
    zv1, zv2 = z1 / math.cos(delta1), z2 / math.cos(delta2)
    d1m = d1 - b * math.sin(delta1)
    ft = 2 * torque / d1m
    radial = ft * math.tan(alpha)
    outputs = {
        "pinionPitchDiameter": out("length", d1, "mm"),
        "gearPitchDiameter": out("length", d2, "mm"),
        "pinionPitchConeAngle": out("angle", delta1, "deg"),
        "gearPitchConeAngle": out("angle", delta2, "deg"),
        "coneDistance": out("length", cone, "mm"),
        "maximumFaceWidth": out("length", min(cone / 3, 10 * m), "mm"),
        "pinionVirtualTeeth": out("count", zv1, "1"),
        "gearVirtualTeeth": out("count", zv2, "1"),
        "gearRatio": out("ratio", z2 / z1, "1"),
        "pinionMeanDiameter": out("length", d1m, "mm"),
        "tangentialForce": out("force", ft, "N"),
        "pinionRadialForce": out("force", radial * math.cos(delta1), "N"),
        "pinionAxialForce": out("force", radial * math.sin(delta1), "N"),
        "gearRadialForce": out("force", radial * math.cos(delta2), "N"),
        "gearAxialForce": out("force", radial * math.sin(delta2), "N"),
    }
    steps = [
        step("gearPitchConeAngle", "δ₂ = atan(sin Σ/(z₁/z₂ + cos Σ))", "angle", delta2, "deg"),
        step("pinionPitchConeAngle", "δ₁ = Σ − δ₂", "angle", delta1, "deg"),
        step("coneDistance", "R = d₂/(2 sin δ₂)", "length", cone, "mm"),
        step("pinionVirtualTeeth", "zv = z/cos δ", "count", zv1, "1"),
        step("pinionMeanDiameter", "dm1 = d₁ − b·sin δ₁", "length", d1m, "mm"),
        step("tangentialForce", "Ft = 2T₁/dm1", "force", ft, "N"),
        step("pinionAxialForce", "Fa1 = Ft·tan α·sin δ₁", "force", radial * math.sin(delta1), "N"),
    ]
    trace = (
        f"δ₁ = {shown('angle', delta1, 'deg')}, δ₂ = {shown('angle', delta2, 'deg')}, "
        f"R = {shown('length', cone, 'mm')}; Ft = {shown('force', ft, 'N')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "gear.straight-bevel-geometry.v1",
        "keywords": [
            "베벨기어",
            "직선베벨",
            "우산기어",
            "피치원추각",
            "원추거리",
            "상당잇수",
            "치폭",
            "마이터기어",
            "축각",
            "bevel",
            "straight bevel",
            "pitch cone angle",
            "cone distance",
            "miter",
            "bevel gear force",
        ],
        "title": "직선 베벨기어 피치 원추각·원추거리·치면 하중",
        "titleEn": "Straight bevel gear cone angles, cone distance and tooth forces",
        "domain": "기어",
        "summary": "Pitch diameters, pitch cone angles, cone distance, virtual tooth counts and recommended maximum face width of a straight bevel gear pair at any shaft angle (default 90°), and, given the pinion torque and face width, the tangential, radial and axial tooth forces at mid-face on pinion and gear.",
        "latex": r"d=mz,\quad \tan\delta_2=\frac{\sin\Sigma}{z_1/z_2+\cos\Sigma},\quad \delta_1=\Sigma-\delta_2,\quad R=\frac{d_2}{2\sin\delta_2},\quad z_v=\frac{z}{\cos\delta},\quad d_{m1}=d_1-b\sin\delta_1,\quad F_t=\frac{2T_1}{d_{m1}},\quad F_{r}=F_t\tan\alpha\cos\delta,\quad F_{a}=F_t\tan\alpha\sin\delta",
        "sourceIds": source_ids("gear.straight-bevel-geometry.v1"),
        "assumptions": [
            "Straight bevel gears with intersecting shafts; module and pitch diameters are at the outer (heel) end. With a 90° shaft angle tan δ₁ = z₁/z₂ and tan δ₂ = z₂/z₁.",
            "Face width should not exceed the smaller of R/3 and 10·m (maximumFaceWidth). Addendum and dedendum of bevel gears are unequal (Gleason system) and are not computed here.",
            "Tooth forces act at the mean (mid-face) diameter and are uniform along the face; mesh friction is ignored. For a 90° pair the pinion's axial force equals the gear's radial force and vice versa.",
            "pinionTorque is optional (default 0, forces 0); when given, faceWidth is needed. Spiral bevel and hypoid gears need other force formulas.",
            "The virtual tooth count z/cos δ is used to read the Lewis form factor for a bevel gear (gear.lewis-bending-stress.v1).",
        ],
        "contract": contract(),
        "inputs": {
            "module": quantity("length", "m"),
            "pinionTeeth": quantity("count", "1"),
            "gearTeeth": quantity("count", "1"),
            "shaftAngle": optional_quantity("angle", "rad", _deg(90)),
            "pressureAngle": optional_quantity("angle", "rad", _deg(20)),
            "faceWidth": optional_quantity("length", "m", 0),
            "pinionTorque": optional_quantity("torque", "N·m", 0),
        },
        "outputs": {
            "pinionPitchDiameter": quantity("length", "m"),
            "gearPitchDiameter": quantity("length", "m"),
            "pinionPitchConeAngle": quantity("angle", "rad"),
            "gearPitchConeAngle": quantity("angle", "rad"),
            "coneDistance": quantity("length", "m"),
            "maximumFaceWidth": quantity("length", "m"),
            "pinionVirtualTeeth": quantity("count", "1"),
            "gearVirtualTeeth": quantity("count", "1"),
            "gearRatio": quantity("ratio", "1"),
            "pinionMeanDiameter": quantity("length", "m"),
            "tangentialForce": quantity("force", "N"),
            "pinionRadialForce": quantity("force", "N"),
            "pinionAxialForce": quantity("force", "N"),
            "gearRadialForce": quantity("force", "N"),
            "gearAxialForce": quantity("force", "N"),
        },
        "calculate": _bevel,
    }
)
