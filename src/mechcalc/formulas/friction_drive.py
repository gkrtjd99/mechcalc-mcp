"""Clutches, brakes, flywheels and plain bearings."""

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

PRESSURE_MODELS = ["uniform-wear", "uniform-pressure"]


def _choice_with_default(values: list[str], default: str) -> dict[str, Any]:
    return choice(values, required=False, default={"kind": "literal", "value": default})


def _friction(inputs: dict[str, Any], name: str = "frictionCoefficient") -> float:
    f = read(inputs, name, "ratio")
    if f >= 1:
        raise num.InputRangeError(f"{name} must be above 0 and below 1 (dry linings 0.2-0.5).")
    return f


def _diameters(inputs: dict[str, Any]) -> tuple[float, float]:
    outer = read(inputs, "outerDiameter", "length")
    inner = read(inputs, "innerDiameter", "length")
    if inner >= outer:
        raise num.InputRangeError("innerDiameter must be smaller than outerDiameter.")
    return outer, inner


def _optional_positive(inputs: dict[str, Any], name: str, kind: str) -> float | None:
    if inputs.get(name) is None:
        return None
    return read(inputs, name, kind)


def _clutch_pressure(
    inputs: dict[str, Any], outer: float, inner: float, model: str
) -> tuple[float, float | None]:
    """(peak pressure pa, axial force or None): maximumPressure, or the axial (actuating) force
    axialForce turned back into the peak pressure by the same pressure model."""
    has_pressure = inputs.get("maximumPressure") is not None
    has_force = inputs.get("axialForce") is not None
    if has_pressure and has_force:
        raise num.InputRangeError("Give maximumPressure or axialForce, not both.")
    if has_pressure:
        return read(inputs, "maximumPressure", "stress"), None
    if not has_force:
        raise num.InputRangeError(
            "Give maximumPressure (the lining's peak pressure) or axialForce (the clamping force)."
        )
    force = read(inputs, "axialForce", "force")
    if model == "uniform-wear":
        return 2 * force / (math.pi * inner * (outer - inner)), force
    return 4 * force / (math.pi * (outer**2 - inner**2)), force


AXIAL_FORCE_ASSUMPTION = (
    "axialForce, the axial (actuating, clamping) force, may be given instead of maximumPressure: "
    "the peak pressure it gives under the chosen pressure model is returned as "
    "maximumPressureUsed (compare it with the lining's allowable pressure), and the torque "
    "follows from it. frictionFacesNeeded is then counted at that force."
)


def _pressure_used(
    outputs: dict[str, Any], steps: list[dict[str, Any]], pa: float, given: float | None, model: str
) -> None:
    if given is None:
        return
    outputs["maximumPressureUsed"] = out("stress", pa, "MPa")
    expression = "2F/(π·d·(D − d))" if model == "uniform-wear" else "4F/(π·(D² − d²))"
    steps.insert(0, step(f"maximumPressureUsed ({model})", expression, "stress", pa, "MPa"))


def _required_torque_outputs(
    outputs: dict[str, Any],
    steps: list[dict[str, Any]],
    required: float | None,
    capacity: float,
    per_face: float | None,
    force_per_torque: float,
) -> None:
    if required is None:
        return
    force = required * force_per_torque
    outputs["requiredActuatingForce"] = out("force", force, "N")
    outputs["torqueSafetyFactor"] = out("ratio", capacity / required, "1")
    steps.append(step("requiredActuatingForce", "Treq·F/T", "force", force, "N"))
    steps.append(step("torqueSafetyFactor", "T/Treq", "ratio", capacity / required, "1"))
    if per_face is not None:
        outputs["frictionFacesNeeded"] = out("ratio", required / per_face, "1")
        steps.append(
            step("frictionFacesNeeded", "Treq/(T per face)", "ratio", required / per_face, "1")
        )


# --- clutch.disc-torque-capacity.v1 ------------------------------------------------------


def _disc_clutch(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    outer, inner = _diameters(inputs)
    f = _friction(inputs)
    faces = read_optional(inputs, "frictionFaces", "count", 2.0)
    model = read_choice(inputs, "pressureModel", PRESSURE_MODELS)
    pa, given_force = _clutch_pressure(inputs, outer, inner, model)
    required = _optional_positive(inputs, "requiredTorque", "torque")
    if faces < 1 or faces != int(faces):
        raise num.InputRangeError("frictionFaces must be a whole number of at least 1.")
    if model == "uniform-wear":
        force = math.pi * pa * inner * (outer - inner) / 2
        radius = (outer + inner) / 4
        force_text = "π·pa·d·(D − d)/2"
        radius_text = "(D + d)/4"
    else:
        force = math.pi * pa * (outer**2 - inner**2) / 4
        radius = (outer**3 - inner**3) / (3 * (outer**2 - inner**2))
        force_text = "π·pa·(D² − d²)/4"
        radius_text = "(D³ − d³)/(3·(D² − d²))"
    per_face = f * force * radius
    torque = faces * per_face
    outputs = {
        "torqueCapacity": out("torque", torque, "N·m"),
        "actuatingForce": out("force", force, "N"),
        "frictionRadius": out("length", radius, "mm"),
        "torquePerFace": out("torque", per_face, "N·m"),
    }
    steps = [
        step(f"actuatingForce ({model})", force_text, "force", force, "N"),
        step("frictionRadius", radius_text, "length", radius, "mm"),
        step("torquePerFace", "f·F·Rf", "torque", per_face, "N·m"),
        step("torqueCapacity", "N·f·F·Rf", "torque", torque, "N·m"),
    ]
    _pressure_used(outputs, steps, pa, given_force, model)
    _required_torque_outputs(outputs, steps, required, torque, per_face, force / torque)
    trace = (
        f"T = {faces:g}·{f:g}·{shown('force', force, 'N')}·{shown('length', radius, 'mm')}"
        f" = {shown('torque', torque, 'N·m')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "clutch.disc-torque-capacity.v1",
        "keywords": [
            "클러치",
            "원판클러치",
            "다판클러치",
            "단판클러치",
            "마찰클러치",
            "디스크브레이크",
            "전달토크",
            "균일마모",
            "균일압력",
            "마찰면수",
            "clutch",
            "plate",
            "multi-disc",
            "uniform wear",
            "uniform pressure",
            "friction",
        ],
        "title": "원판(다판) 클러치 전달 토크와 조작력",
        "titleEn": "Disc (plate) clutch torque capacity and actuating force",
        "domain": "클러치·브레이크",
        "summary": "Torque an annular disc or multi-plate clutch (or a full-ring disc brake) can transmit at the lining's maximum pressure, and the axial clamping force that produces it, by the uniform-wear or uniform-pressure model. Given a required torque it also returns the clamping force and number of friction faces needed.",
        "latex": r"\text{wear: }F=\frac{\pi p_a d(D-d)}{2},\ R_f=\frac{D+d}{4};\quad\text{pressure: }F=\frac{\pi p_a(D^2-d^2)}{4},\ R_f=\frac{D^3-d^3}{3(D^2-d^2)};\quad T=N f F R_f",
        "sourceIds": source_ids("clutch.disc-torque-capacity.v1"),
        "assumptions": [
            "Flat annular friction faces with outer diameter D and inner diameter d. Under uniform wear (the default, for run-in linings) the pressure is highest at the inner edge and maximumPressure is that peak; under uniform pressure (new, rigid plates) it is the same everywhere. Uniform wear gives the lower, safer torque.",
            "frictionFaces N is the number of sliding interfaces: 2 for a single plate clamped between flywheel and pressure plate, n1 + n2 − 1 for a pack of n1 driving and n2 driven plates. The clamping force is the same for every face.",
            "Use the dynamic (slipping) friction coefficient of the lining pair, dry or in oil, and the maximum pressure allowed for the lining. Under uniform wear the torque for a given D is greatest near d = 0.577·D.",
            "requiredTorque is optional: when given, the formula returns the clamping force needed for it, the number of faces needed at maximum pressure (round up to the next whole number) and the capacity margin.",
            AXIAL_FORCE_ASSUMPTION,
            "Engagement energy and temperature rise are not included; check them with brake.slip-energy-temperature-rise.v1. Spline friction, spring force loss with wear and torque peaks at engagement are not included.",
        ],
        "contract": contract(),
        "inputs": {
            "outerDiameter": quantity("length", "m"),
            "innerDiameter": quantity("length", "m"),
            "frictionCoefficient": quantity("ratio", "1"),
            "maximumPressure": quantity("stress", "Pa", required=False),
            "axialForce": quantity("force", "N", required=False),
            "frictionFaces": optional_quantity("count", "1", 2),
            "pressureModel": _choice_with_default(PRESSURE_MODELS, "uniform-wear"),
            "requiredTorque": quantity("torque", "N·m", required=False),
        },
        "outputs": {
            "torqueCapacity": quantity("torque", "N·m"),
            "actuatingForce": quantity("force", "N"),
            "frictionRadius": quantity("length", "m"),
            "torquePerFace": quantity("torque", "N·m"),
            "requiredActuatingForce": quantity("force", "N", required=False),
            "frictionFacesNeeded": quantity("ratio", "1", required=False),
            "torqueSafetyFactor": quantity("ratio", "1", required=False),
            "maximumPressureUsed": quantity("stress", "Pa", required=False),
        },
        "calculate": _disc_clutch,
    }
)


# --- clutch.cone-torque-capacity.v1 ------------------------------------------------------


def _cone_clutch(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    outer, inner = _diameters(inputs)
    alpha = read(inputs, "coneHalfAngle", "angle")
    f = _friction(inputs)
    model = read_choice(inputs, "pressureModel", PRESSURE_MODELS)
    pa, given_force = _clutch_pressure(inputs, outer, inner, model)
    required = _optional_positive(inputs, "requiredTorque", "torque")
    if alpha >= math.pi / 2:
        raise num.InputRangeError("coneHalfAngle must be above 0° and below 90°.")
    sin_a = math.sin(alpha)
    if model == "uniform-wear":
        force = math.pi * pa * inner * (outer - inner) / 2
        torque = math.pi * f * pa * inner * (outer**2 - inner**2) / (8 * sin_a)
        force_text = "π·pa·d·(D − d)/2"
        torque_text = "π·f·pa·d·(D² − d²)/(8·sin α)"
    else:
        force = math.pi * pa * (outer**2 - inner**2) / 4
        torque = math.pi * f * pa * (outer**3 - inner**3) / (12 * sin_a)
        force_text = "π·pa·(D² − d²)/4"
        torque_text = "π·f·pa·(D³ − d³)/(12·sin α)"
    face = (outer - inner) / (2 * sin_a)
    outputs = {
        "torqueCapacity": out("torque", torque, "N·m"),
        "actuatingForce": out("force", force, "N"),
        "coneFaceWidth": out("length", face, "mm"),
    }
    steps = [
        step(f"actuatingForce ({model})", force_text, "force", force, "N"),
        step("torqueCapacity", torque_text, "torque", torque, "N·m"),
        step("coneFaceWidth", "(D − d)/(2·sin α)", "length", face, "mm"),
    ]
    _pressure_used(outputs, steps, pa, given_force, model)
    _required_torque_outputs(outputs, steps, required, torque, None, force / torque)
    trace = (
        f"T = {shown('torque', torque, 'N·m')} at F = {shown('force', force, 'N')}"
        f", α = {math.degrees(alpha):.4g}°"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "clutch.cone-torque-capacity.v1",
        "keywords": [
            "콘클러치",
            "원추클러치",
            "원뿔클러치",
            "콘브레이크",
            "반꼭지각",
            "전달토크",
            "균일마모",
            "균일압력",
            "cone clutch",
            "cone brake",
            "uniform wear",
            "uniform pressure",
        ],
        "title": "원추(콘) 클러치 전달 토크와 축방향 조작력",
        "titleEn": "Cone clutch torque capacity and axial actuating force",
        "domain": "클러치·브레이크",
        "summary": "Torque a single cone clutch or cone brake can transmit at the lining's maximum pressure, and the axial force that holds it engaged, by the uniform-wear or uniform-pressure model (Shigley).",
        "latex": r"\text{wear: }F=\frac{\pi p_a d}{2}(D-d),\ T=\frac{\pi f p_a d}{8\sin\alpha}(D^2-d^2);\quad\text{pressure: }F=\frac{\pi p_a}{4}(D^2-d^2),\ T=\frac{\pi f p_a}{12\sin\alpha}(D^3-d^3)",
        "sourceIds": source_ids("clutch.cone-torque-capacity.v1"),
        "assumptions": [
            "D and d are the largest and smallest diameters of the conical contact face and α is the half-angle of the cone (between the face and the shaft axis). One conical friction face.",
            "Uniform wear (the default, for run-in linings) puts the peak pressure maximumPressure at the small diameter; uniform pressure (new linings) keeps it constant. Uniform wear gives the lower torque.",
            "actuatingForce is the axial force that keeps the cone engaged at maximumPressure while it carries the torque. Pushing the cone in while it is slipping needs a larger force because friction then also acts along the face; that engagement force is not computed. Small cone angles cut the axial force but make the cone harder to release.",
            "requiredTorque is optional: when given, the formula returns the axial force needed for it and the capacity margin.",
            "axialForce, the axial force that holds the cone engaged, may be given instead of maximumPressure: the peak pressure it gives under the chosen pressure model is returned as maximumPressureUsed (compare it with the lining's allowable pressure), and the torque follows from it.",
            "Engagement energy and temperature rise are not included; check them with brake.slip-energy-temperature-rise.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "outerDiameter": quantity("length", "m"),
            "innerDiameter": quantity("length", "m"),
            "coneHalfAngle": quantity("angle", "rad"),
            "frictionCoefficient": quantity("ratio", "1"),
            "maximumPressure": quantity("stress", "Pa", required=False),
            "axialForce": quantity("force", "N", required=False),
            "pressureModel": _choice_with_default(PRESSURE_MODELS, "uniform-wear"),
            "requiredTorque": quantity("torque", "N·m", required=False),
        },
        "outputs": {
            "torqueCapacity": quantity("torque", "N·m"),
            "actuatingForce": quantity("force", "N"),
            "coneFaceWidth": quantity("length", "m"),
            "requiredActuatingForce": quantity("force", "N", required=False),
            "torqueSafetyFactor": quantity("ratio", "1", required=False),
            "maximumPressureUsed": quantity("stress", "Pa", required=False),
        },
        "calculate": _cone_clutch,
    }
)


# --- brake.band-brake.v1 -----------------------------------------------------------------


def _band_tensions(inputs: dict[str, Any]) -> tuple[float, float, float]:
    torque = read(inputs, "brakingTorque", "torque")
    diameter = read(inputs, "drumDiameter", "length")
    wrap = read(inputs, "wrapAngle", "angle")
    f = _friction(inputs)
    if wrap > 2 * math.pi:
        raise num.InputRangeError("wrapAngle must be above 0° and at most 360° (one turn).")
    ratio = math.exp(f * wrap)
    tight = torque / (diameter / 2 * (1 - 1 / ratio))
    return ratio, tight, tight / ratio


def _band_steps(ratio: float, tight: float, slack: float) -> list[dict[str, Any]]:
    return [
        step("tensionRatio", "e^(f·θ)", "ratio", ratio, "1"),
        step("tightSideTension", "2T/(D·(1 − e^(−f·θ)))", "force", tight, "N"),
        step("slackSideTension", "T1·e^(−f·θ)", "force", slack, "N"),
    ]


def _band_brake(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    ratio, tight, slack = _band_tensions(inputs)
    diameter = read(inputs, "drumDiameter", "length")
    pa = _optional_positive(inputs, "allowableLiningPressure", "stress")
    stress = _optional_positive(inputs, "allowableBandStress", "stress")
    if pa is None and stress is not None:
        raise num.InputRangeError(
            "allowableBandStress gives the thickness of the band width, which needs "
            "allowableLiningPressure: give it too."
        )
    outputs = {
        "tightSideTension": out("force", tight, "N"),
        "slackSideTension": out("force", slack, "N"),
        "tensionRatio": out("ratio", ratio, "1"),
    }
    steps = _band_steps(ratio, tight, slack)
    trace = f"T1 = {shown('force', tight, 'N')}, T2 = {shown('force', slack, 'N')}"
    if pa is not None:
        width = 2 * tight / (diameter * pa)
        outputs["minimumBandWidth"] = out("length", width, "mm")
        steps.append(step("minimumBandWidth", "2·T1/(D·pa)", "length", width, "mm"))
        trace += f", b = {shown('length', width, 'mm')}"
        if stress is not None:
            thickness = tight / (width * stress)
            outputs["minimumBandThickness"] = out("length", thickness, "mm")
            steps.append(step("minimumBandThickness", "T1/(b·σa)", "length", thickness, "mm"))
    return result(outputs, steps, trace)


BAND_KEYWORDS = [
    "밴드브레이크",
    "띠브레이크",
    "긴장측",
    "이완측",
    "장력비",
    "감김각",
    "아이텔바인",
    "제동토크",
    "band brake",
    "capstan",
    "euler",
    "eytelwein",
    "tension",
]

register_formula(
    {
        "id": "brake.band-brake.v1",
        "keywords": [*BAND_KEYWORDS, "밴드폭", "밴드두께", "라이닝압력", "band width"],
        "title": "밴드 브레이크 장력·밴드 폭·두께",
        "titleEn": "Band brake tensions, band width and thickness",
        "domain": "클러치·브레이크",
        "summary": "Tight- and slack-side band tensions for a required braking torque from the capstan relation T1/T2 = e^(fθ), the narrowest band that keeps the peak lining pressure within its limit, and, given an allowable stress, the band thickness.",
        "latex": r"\frac{T_1}{T_2}=e^{f\theta},\quad T_b=(T_1-T_2)\frac{D}{2}=T_1\left(1-e^{-f\theta}\right)\frac{D}{2},\quad p_{\max}=\frac{2T_1}{bD},\quad b=\frac{2T_1}{D\,p_a},\quad t=\frac{T_1}{b\,\sigma_a}",
        "sourceIds": source_ids("brake.band-brake.v1"),
        "assumptions": [
            "Flexible band with a continuous lining wrapped through wrapAngle θ on a drum of diameter D; the band's own bending stiffness and centrifugal effects are ignored. The friction coefficient is the slipping value.",
            "The peak lining pressure is at the tight end and equals 2·T1/(b·D); minimumBandWidth is the band width at which that peak equals allowableLiningPressure.",
            "allowableBandStress is optional: when given, minimumBandThickness = T1/(b·σa) for a plain steel band of that width. Rivet or pin holes at the band ends are not deducted.",
            "allowableLiningPressure is optional: without it only the band tensions are given, and minimumBandWidth and minimumBandThickness are left out.",
            "The lever force and self-locking check are in brake.band-lever-force.v1. Heat from a stop is checked with brake.slip-energy-temperature-rise.v1.",
            "Not for band-and-block brakes with separate blocks, whose tension ratio follows a different law.",
        ],
        "contract": contract(),
        "inputs": {
            "brakingTorque": quantity("torque", "N·m"),
            "drumDiameter": quantity("length", "m"),
            "wrapAngle": quantity("angle", "rad"),
            "frictionCoefficient": quantity("ratio", "1"),
            "allowableLiningPressure": quantity("stress", "Pa", required=False),
            "allowableBandStress": quantity("stress", "Pa", required=False),
        },
        "outputs": {
            "tightSideTension": quantity("force", "N"),
            "slackSideTension": quantity("force", "N"),
            "tensionRatio": quantity("ratio", "1"),
            "minimumBandWidth": quantity("length", "m", required=False),
            "minimumBandThickness": quantity("length", "m", required=False),
        },
        "calculate": _band_brake,
    }
)


# --- brake.band-lever-force.v1 -----------------------------------------------------------

ARRANGEMENTS = ["simple-slack-end-on-lever", "simple-tight-end-on-lever", "differential"]


def _band_lever(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    ratio, tight, slack = _band_tensions(inputs)
    # Without the lever length the tensions and the self-locking verdict (the sign of the
    # moment about the fulcrum) are the answer; only the lever force needs it.
    has_lever = inputs.get("leverLength") is not None
    lever = read(inputs, "leverLength", "length") if has_lever else 1.0
    arrangement = read_choice(inputs, "arrangement", ARRANGEMENTS)
    steps = _band_steps(ratio, tight, slack)
    outputs: dict[str, Any] = {
        "tightSideTension": out("force", tight, "N"),
        "slackSideTension": out("force", slack, "N"),
        "tensionRatio": out("ratio", ratio, "1"),
    }
    if arrangement == "simple-slack-end-on-lever":
        a = read(inputs, "slackEndArm", "length")
        force = slack * a / lever
        expression = "T2·a/l"
    elif arrangement == "simple-tight-end-on-lever":
        b = read(inputs, "tightEndArm", "length")
        force = tight * b / lever
        expression = "T1·b/l"
    else:
        a = read(inputs, "slackEndArm", "length")
        b = read(inputs, "tightEndArm", "length")
        force = (slack * a - tight * b) / lever
        expression = "(T2·a − T1·b)/l"
        outputs["armRatio"] = out("ratio", a / b, "1")
        steps.append(step("armRatio", "a/b (self-locking if e^(fθ) ≥ a/b)", "ratio", a / b, "1"))
    locking = force <= 0
    if not has_lever:
        moment = force  # P·l with l = 1: the net moment of the band ends about the fulcrum
        outputs["selfLocking"] = text_value("yes" if locking else "no")
        trace = f"P·l = {expression.removesuffix('/l')} = {shown('torque', moment, 'N·m')}" + (
            " (self-locking: no lever force needed)" if locking else ""
        )
        return result(outputs, steps, trace)
    outputs["leverForce"] = out("force", force, "N")
    outputs["selfLocking"] = text_value("yes" if locking else "no")
    steps.append(step(f"leverForce ({arrangement})", expression, "force", force, "N"))
    trace = f"P = {expression} = {shown('force', force, 'N')}" + (
        " (self-locking: no lever force needed)" if locking else ""
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "brake.band-lever-force.v1",
        "keywords": [
            *BAND_KEYWORDS,
            "차동밴드브레이크",
            "단동밴드브레이크",
            "레버",
            "조작력",
            "자립",
            "자기잠김",
            "differential band brake",
            "lever",
            "self-locking",
        ],
        "title": "밴드 브레이크 레버 조작력과 자립 조건",
        "titleEn": "Band brake lever force and self-locking check",
        "domain": "클러치·브레이크",
        "summary": "Force at the end of the lever of a simple or differential band brake that produces a required braking torque, with the band tensions and whether a differential brake is self-locking (lever force zero or negative).",
        "latex": r"\frac{T_1}{T_2}=e^{f\theta},\quad T_1=\frac{2T_b}{D\left(1-e^{-f\theta}\right)};\quad P=\frac{T_2\,a}{l}\ \text{or}\ \frac{T_1\,b}{l}\ \text{(simple)},\quad P=\frac{T_2\,a-T_1\,b}{l}\ \text{(differential)},\quad \text{self-locking if } e^{f\theta}\ge\frac{a}{b}",
        "sourceIds": source_ids("brake.band-lever-force.v1"),
        "assumptions": [
            "Straight lever of length l from its fulcrum to the hand or actuator force P. Which band end is tight depends on the drum's direction of rotation: the tight end is the one the drum's friction pulls on.",
            "simple-slack-end-on-lever: the tight end is anchored at the fulcrum and the slack end is tied to the lever at arm a, so P = T2·a/l (the lighter arrangement). simple-tight-end-on-lever: the slack end is at the fulcrum and the tight end at arm b, so P = T1·b/l; this is what a simple brake becomes when the drum turns the other way.",
            "differential: the slack end at arm a and the tight end at arm b sit on opposite sides of the fulcrum, so the tight-end pull helps apply the brake and P = (T2·a − T1·b)/l. If P comes out zero or negative the brake is self-locking (selfLocking = yes): useful as a backstop, but it grabs and cannot be released by the lever alone.",
            "Lever and pin friction are ignored. Band width, thickness and lining pressure come from brake.band-brake.v1.",
            "leverLength is optional: without it the band tensions, armRatio and selfLocking are given (none depends on the lever length), and leverForce, which needs it, is left out.",
        ],
        "contract": contract(),
        "inputs": {
            "brakingTorque": quantity("torque", "N·m"),
            "drumDiameter": quantity("length", "m"),
            "wrapAngle": quantity("angle", "rad"),
            "frictionCoefficient": quantity("ratio", "1"),
            "arrangement": choice(ARRANGEMENTS),
            "leverLength": quantity("length", "m", required=False),
            "slackEndArm": quantity(
                "length",
                "m",
                required=False,
                when={"in": ["arrangement", ["simple-slack-end-on-lever", "differential"]]},
            ),
            "tightEndArm": quantity(
                "length",
                "m",
                required=False,
                when={"in": ["arrangement", ["simple-tight-end-on-lever", "differential"]]},
            ),
        },
        "outputs": {
            "tightSideTension": quantity("force", "N"),
            "slackSideTension": quantity("force", "N"),
            "tensionRatio": quantity("ratio", "1"),
            "leverForce": quantity("force", "N", required=False),
            "selfLocking": text_output(),
            "armRatio": quantity("ratio", "1", required=False),
        },
        "calculate": _band_lever,
    }
)


# --- brake.short-shoe.v1 -----------------------------------------------------------------

FRICTION_ACTIONS = ["de-energising", "self-energising"]


def _short_shoe(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    torque = read(inputs, "brakingTorque", "torque")
    diameter = read(inputs, "drumDiameter", "length")
    mu = _friction(inputs)
    contact = _optional_positive(inputs, "contactAngle", "angle")
    width = _optional_positive(inputs, "shoeWidth", "length")
    lever = _optional_positive(inputs, "leverLength", "length")
    x = _optional_positive(inputs, "normalForceArm", "length")
    a = read_optional(inputs, "frictionForceArm", "length", 0.0)
    action = read_choice(inputs, "frictionAction", FRICTION_ACTIONS)
    if (lever is None) != (x is None):
        missing = "normalForceArm" if x is None else "leverLength"
        raise num.InputRangeError(
            f"The lever force needs leverLength and normalForceArm together: give {missing} too."
        )
    if contact is not None and contact > math.pi:
        raise num.InputRangeError("contactAngle must be above 0° and at most 180°.")
    radius = diameter / 2
    friction = torque / radius
    if contact is None:
        mu_eq = mu
        mu_text = "μ (short shoe, no contactAngle)"
    else:
        half = contact / 2
        mu_eq = 4 * mu * math.sin(half) / (2 * half + math.sin(2 * half))
        mu_text = "4μ·sin θ0/(2θ0 + sin 2θ0)"
    normal = friction / mu_eq
    outputs = {
        "equivalentFrictionCoefficient": out("ratio", mu_eq, "1"),
        "frictionForce": out("force", friction, "N"),
        "normalForce": out("force", normal, "N"),
    }
    steps = [
        step("equivalentFrictionCoefficient", mu_text, "ratio", mu_eq, "1"),
        step("frictionForce", "T/R", "force", friction, "N"),
        step("normalForce", "F/μ'", "force", normal, "N"),
    ]
    trace = f"N = {shown('force', normal, 'N')}"
    if lever is not None and x is not None:
        sign = 1 if action == "de-energising" else -1
        force = normal * (x + sign * mu_eq * a) / lever
        locking = force <= 0
        outputs["leverForce"] = out("force", force, "N")
        outputs["selfLocking"] = text_value("yes" if locking else "no")
        op = "+" if sign > 0 else "−"
        steps.append(step(f"leverForce ({action})", f"N·(x {op} μ'·a)/l", "force", force, "N"))
        trace += f", P = {shown('force', force, 'N')}" + (" (self-locking)" if locking else "")
    if contact is not None and width is not None:
        half = contact / 2
        peak = normal / (radius * width * (half + math.sin(2 * half) / 2))
        outputs["peakLiningPressure"] = out("stress", peak, "MPa")
        steps.append(step("peakLiningPressure", "N/(R·b·(θ0 + ½·sin 2θ0))", "stress", peak, "MPa"))
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "brake.short-shoe.v1",
        "keywords": [
            "블록브레이크",
            "슈브레이크",
            "단식블록브레이크",
            "복식블록브레이크",
            "제동토크",
            "레버",
            "조작력",
            "자기작동",
            "자립",
            "자동체결",
            "block brake",
            "shoe brake",
            "self-energizing",
            "self-locking",
            "lever",
        ],
        "title": "블록(슈) 브레이크 레버 조작력·자립 조건",
        "titleEn": "Block (shoe) brake lever force and self-locking check",
        "domain": "클러치·브레이크",
        "summary": "Lever force a single pivoted-lever block brake needs for a required braking torque, with the shoe's normal force, peak lining pressure and whether the brake is self-locking; the friction coefficient is corrected for the shoe's contact angle.",
        "latex": r"\mu'=\frac{4\mu\sin\theta_0}{2\theta_0+\sin2\theta_0},\quad F=\frac{T}{R},\quad N=\frac{F}{\mu'},\quad P=\frac{N\,(x\pm\mu' a)}{l},\quad p_0=\frac{N}{Rb\left(\theta_0+\tfrac12\sin2\theta_0\right)}",
        "sourceIds": source_ids("brake.short-shoe.v1"),
        "assumptions": [
            "A rigid shoe fixed to a straight lever pivoted at a hinge; the shoe presses radially on a drum of diameter D. contactAngle is the whole angle 2θ0 the lining covers; the pressure is taken as p0·cos θ from the shoe centreline, which gives the equivalent friction coefficient μ' (about μ below 60°).",
            "leverLength l is from the hinge to the applied force, normalForceArm x from the hinge to the shoe's line of normal force, frictionForceArm a the offset of the friction force's line from the hinge (0 when the hinge lies on the tangent through the shoe).",
            "frictionAction says whether the drum's friction on the shoe turns the lever away from the drum (de-energising, P = N·(x + μ'a)/l) or towards it (self-energising, P = N·(x − μ'a)/l). A self-energising brake with x ≤ μ'·a is self-locking (selfLocking = yes): it grabs with no lever force and only works as a one-way backstop.",
            "For a double-shoe brake run the formula once per shoe with that shoe's share of the torque (the two shoes see opposite friction actions) and add the results. Long pivoted shoes (contact over about 90°) need the pivoted-shoe analysis, which is not covered here.",
            "peakLiningPressure is the cosine-distribution peak at the shoe centre; compare it with the lining's allowable pressure.",
            "contactAngle, shoeWidth, leverLength and normalForceArm are optional. Without contactAngle the shoe is taken as short, μ' = μ (the corrected value is within about 3 % of μ up to 45° of contact), and peakLiningPressure is left out; without shoeWidth peakLiningPressure is left out; without leverLength and normalForceArm (given together) leverForce and selfLocking are left out and the friction and normal forces are still given.",
        ],
        "contract": contract(),
        "inputs": {
            "brakingTorque": quantity("torque", "N·m"),
            "drumDiameter": quantity("length", "m"),
            "frictionCoefficient": quantity("ratio", "1"),
            "contactAngle": quantity("angle", "rad", required=False),
            "shoeWidth": quantity("length", "m", required=False),
            "leverLength": quantity("length", "m", required=False),
            "normalForceArm": quantity("length", "m", required=False),
            "frictionForceArm": optional_quantity("length", "m", 0),
            "frictionAction": choice(FRICTION_ACTIONS),
        },
        "outputs": {
            "equivalentFrictionCoefficient": quantity("ratio", "1"),
            "frictionForce": quantity("force", "N"),
            "normalForce": quantity("force", "N"),
            "leverForce": quantity("force", "N", required=False),
            "selfLocking": {**text_output(), "required": False},
            "peakLiningPressure": quantity("stress", "Pa", required=False),
        },
        "calculate": _short_shoe,
    }
)


# --- brake.slip-energy-temperature-rise.v1 -----------------------------------------------

OPERATIONS = ["brake", "clutch"]


def _slip_energy(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    operation = read_choice(inputs, "operation", OPERATIONS)
    inertia = read(inputs, "inertia", "inertia")
    w1 = read(inputs, "initialSpeed", "angularSpeed", minimum="any")
    mass = _optional_positive(inputs, "heatedMass", "mass")
    heat = read_optional(inputs, "specificHeat", "specificHeat", 500.0)
    torque = _optional_positive(inputs, "slipTorque", "torque")
    if heat <= 0:
        raise num.InputRangeError("specificHeat must be positive (500 J/(kg·K) for steel).")
    if operation == "brake":
        w1 = abs(w1)
        w2 = abs(read_optional(inputs, "finalSpeed", "angularSpeed", 0.0))
        if w2 >= w1:
            raise num.InputRangeError("finalSpeed must be lower than initialSpeed for a brake.")
        energy = inertia * (w1**2 - w2**2) / 2
        expression = "I·(ω1² − ω2²)/2"
        slip_time = None if torque is None else inertia * (w1 - w2) / torque
    else:
        if inputs.get("secondInertia") is None:
            raise num.InputRangeError("secondInertia is required for a clutch.")
        inertia2 = read(inputs, "secondInertia", "inertia")
        w2 = read_optional(inputs, "secondSpeed", "angularSpeed", 0.0)
        if w1 == w2:
            raise num.InputRangeError("initialSpeed and secondSpeed must differ for a clutch.")
        reduced = inertia * inertia2 / (inertia + inertia2)
        energy = reduced * (w1 - w2) ** 2 / 2
        expression = "I1·I2·(ω1 − ω2)²/(2·(I1 + I2))"
        slip_time = None if torque is None else reduced * abs(w1 - w2) / torque
    outputs = {"dissipatedEnergy": out("energy", energy, "J")}
    steps = [step(f"dissipatedEnergy ({operation})", expression, "energy", energy, "J")]
    rise = None if mass is None else energy / (mass * heat)
    if rise is not None:
        outputs["temperatureRise"] = out("temperatureDifference", rise, "K")
        steps.append(step("temperatureRise", "E/(m·c)", "temperatureDifference", rise, "K"))
    if slip_time is not None:
        outputs["slipTime"] = out("time", slip_time, "s")
        outputs["averageSlipPower"] = out("power", energy / slip_time, "W")
        steps.append(
            step("slipTime", "I·Δω/T (I1·I2/(I1 + I2) for a clutch)", "time", slip_time, "s")
        )
        steps.append(step("averageSlipPower", "E/t", "power", energy / slip_time, "W"))
    trace = f"E = {shown('energy', energy, 'J')}"
    if rise is not None:
        trace += f"; ΔT = E/(m·c) = {shown('temperatureDifference', rise, 'K')}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "brake.slip-energy-temperature-rise.v1",
        "keywords": [
            "제동에너지",
            "흡수에너지",
            "마찰열",
            "발열",
            "온도상승",
            "슬립",
            "클러치",
            "브레이크",
            "정지",
            "제동시간",
            "braking energy",
            "heat",
            "temperature rise",
            "slip",
            "clutch",
        ],
        "title": "브레이크·클러치 1회 작동 흡수 에너지와 온도 상승",
        "titleEn": "Energy dissipated and temperature rise in one brake stop or clutch engagement",
        "domain": "클러치·브레이크",
        "summary": "Kinetic energy turned into heat when a brake slows a rotating inertia, or when a clutch brings two inertias to a common speed, and the resulting bulk temperature rise ΔT = E/(m·c) of the parts that soak up the heat; with a slip torque, also the slip time and mean slip power.",
        "latex": r"\text{brake: }E=\frac{I}{2}\left(\omega_1^2-\omega_2^2\right),\quad\text{clutch: }E=\frac{I_1I_2(\omega_1-\omega_2)^2}{2(I_1+I_2)},\quad \Delta T=\frac{E}{m\,c},\quad t=\frac{I_1I_2(\omega_1-\omega_2)}{T(I_1+I_2)}",
        "sourceIds": source_ids("brake.slip-energy-temperature-rise.v1"),
        "assumptions": [
            "brake: one inertia I (everything referred to the brake shaft, e.g. with mechanics.reflected-inertia.v1) slowed from initialSpeed to finalSpeed (default 0). Potential energy of a lowered load is not included; add it separately for hoists.",
            "clutch: inertia I1 at initialSpeed engages inertia I2 at secondSpeed (default 0) until both turn together; drive and load torques during the slip are ignored, so the motor's energy input during slip is not counted.",
            "temperatureRise is a single, adiabatic temperature rise of heatedMass (the drum, disc or plates that absorb the heat) with specificHeat c, default 500 J/(kg·K) for steel and cast iron. Surface flash temperatures are higher; cooling between repeated stops is not included, so for frequent stops compare the mean power with the brake's cooling.",
            "slipTorque is optional: with a constant slip torque the formula also gives the slip time and mean slip power.",
            "heatedMass is optional: without it only the energy (and, with slipTorque, the slip time and power) is given and temperatureRise is left out.",
        ],
        "contract": contract(),
        "inputs": {
            "operation": choice(OPERATIONS),
            "inertia": quantity("inertia", "kg·m²"),
            "initialSpeed": quantity("angularSpeed", "rad/s"),
            "finalSpeed": quantity(
                "angularSpeed",
                "rad/s",
                required=False,
                default={"kind": "literal", "value": 0},
            ),
            "secondInertia": quantity(
                "inertia", "kg·m²", required=False, when={"in": ["operation", ["clutch"]]}
            ),
            "secondSpeed": quantity(
                "angularSpeed",
                "rad/s",
                required=False,
                default={"kind": "literal", "value": 0},
            ),
            "heatedMass": quantity("mass", "kg", required=False),
            "specificHeat": optional_quantity("specificHeat", "J/(kg·K)", 500),
            "slipTorque": quantity("torque", "N·m", required=False),
        },
        "outputs": {
            "dissipatedEnergy": quantity("energy", "J"),
            "temperatureRise": quantity("temperatureDifference", "K", required=False),
            "slipTime": quantity("time", "s", required=False),
            "averageSlipPower": quantity("power", "W", required=False),
        },
        "calculate": _slip_energy,
    }
)


# --- flywheel.required-inertia.v1 --------------------------------------------------------


def _flywheel_inertia(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    energy = read(inputs, "energyFluctuation", "energy")
    speed = abs(read(inputs, "meanSpeed", "angularSpeed", minimum="any"))
    cs = read(inputs, "speedFluctuationCoefficient", "ratio")
    if speed == 0:
        raise num.InputRangeError("meanSpeed must not be zero.")
    if cs >= 1:
        raise num.InputRangeError(
            "speedFluctuationCoefficient must be above 0 and below 1 (typically 0.002-0.2)."
        )
    inertia = energy / (cs * speed**2)
    w_max = speed * (1 + cs / 2)
    w_min = speed * (1 - cs / 2)
    stored = inertia * speed**2 / 2
    outputs = {
        "requiredInertia": out("inertia", inertia, "kg·m²"),
        "maximumSpeed": out("angularSpeed", w_max, "r/min"),
        "minimumSpeed": out("angularSpeed", w_min, "r/min"),
        "kineticEnergyAtMeanSpeed": out("energy", stored, "J"),
    }
    steps = [
        step("requiredInertia", "ΔE/(Cs·ω²)", "inertia", inertia, "kg·m²"),
        step("maximumSpeed", "ω·(1 + Cs/2)", "angularSpeed", w_max, "r/min"),
        step("minimumSpeed", "ω·(1 − Cs/2)", "angularSpeed", w_min, "r/min"),
        step("kineticEnergyAtMeanSpeed", "I·ω²/2", "energy", stored, "J"),
    ]
    trace = (
        f"I = {shown('energy', energy, 'J')}/({cs:g}·({speed:.6g} rad/s)²)"
        f" = {shown('inertia', inertia, 'kg·m²')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "flywheel.required-inertia.v1",
        "keywords": [
            "플라이휠",
            "관성모멘트",
            "속도변동률",
            "에너지변동",
            "변동계수",
            "프레스",
            "펀칭",
            "엔진",
            "flywheel",
            "speed fluctuation",
            "energy fluctuation",
            "punch press",
        ],
        "title": "플라이휠 소요 관성모멘트 (속도 변동률)",
        "titleEn": "Flywheel inertia for a given coefficient of speed fluctuation",
        "domain": "동력 전달",
        "summary": "Moment of inertia a flywheel system needs so that a cyclic energy fluctuation ΔE keeps the speed within a chosen coefficient of speed fluctuation Cs about the mean speed, with the resulting maximum and minimum speeds.",
        "latex": r"C_s=\frac{\omega_{\max}-\omega_{\min}}{\omega},\quad \omega=\frac{\omega_{\max}+\omega_{\min}}{2},\quad E_2-E_1=C_s I\omega^2\ \Rightarrow\ I=\frac{\Delta E}{C_s\,\omega^2}",
        "sourceIds": source_ids("flywheel.required-inertia.v1"),
        "assumptions": [
            "energyFluctuation ΔE is the largest swing in kinetic energy over one cycle, i.e. the net area under (load torque − mean torque) against shaft angle between the slowest and fastest points. For a press with energy W taken in a short part of the cycle and a steady drive, ΔE ≈ W minus the energy the drive supplies during that part.",
            "meanSpeed is the average of the maximum and minimum speeds of the flywheel shaft. Cs is chosen by the designer: about 0.01-0.05 for precision machinery and up to 0.2 for crushers and hammers.",
            "requiredInertia is the whole system's inertia on the flywheel shaft; subtract the inertia of the other rotating parts (motor rotor, gears, reflected with mechanics.reflected-inertia.v1) to get the flywheel itself. Size the wheel with flywheel.disc-dimensions.v1.",
            "The drive's torque-speed characteristic (motor slip) is not modelled; the speed swing is assumed small enough that the mean speed stays put.",
        ],
        "contract": contract(),
        "inputs": {
            "energyFluctuation": quantity("energy", "J"),
            "meanSpeed": quantity("angularSpeed", "rad/s"),
            "speedFluctuationCoefficient": quantity("ratio", "1"),
        },
        "outputs": {
            "requiredInertia": quantity("inertia", "kg·m²"),
            "maximumSpeed": quantity("angularSpeed", "rad/s"),
            "minimumSpeed": quantity("angularSpeed", "rad/s"),
            "kineticEnergyAtMeanSpeed": quantity("energy", "J"),
        },
        "calculate": _flywheel_inertia,
    }
)


# --- flywheel.disc-dimensions.v1 ---------------------------------------------------------


def _flywheel_disc(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    inertia = read(inputs, "requiredInertia", "inertia")
    outer = read(inputs, "outerDiameter", "length")
    inner = read_optional(inputs, "innerDiameter", "length", 0.0)
    rho = read_optional(inputs, "density", "density", 7850.0)
    nu = read_optional(inputs, "poissonsRatio", "ratio", 0.3)
    # Without the speed the disc's size is the answer (and, with an allowable stress, the
    # speed at which it is reached); the stresses at speed need it.
    has_speed = inputs.get("maximumSpeed") is not None
    speed = abs(read(inputs, "maximumSpeed", "angularSpeed", minimum="any")) if has_speed else 1.0
    allowable = _optional_positive(inputs, "allowableStress", "stress")
    if not 0 <= inner < outer:
        raise num.InputRangeError(
            "innerDiameter must be at least 0 (solid disc) and smaller than outerDiameter."
        )
    if rho <= 0:
        raise num.InputRangeError("density must be positive.")
    if not 0 <= nu < 0.5:
        raise num.InputRangeError("poissonsRatio must be at least 0 and below 0.5.")
    if speed == 0:
        raise num.InputRangeError("maximumSpeed must not be zero.")
    ro, ri = outer / 2, inner / 2
    thickness = 2 * inertia / (math.pi * rho * (ro**4 - ri**4))
    mass = math.pi * rho * (ro**2 - ri**2) * thickness
    rim_speed = speed * ro
    if ri > 0:
        stress = rho * speed**2 / 4 * ((3 + nu) * ro**2 + (1 - nu) * ri**2)
        stress_text = "ρω²/4·((3 + ν)·ro² + (1 − ν)·ri²) at the bore"
    else:
        stress = rho * speed**2 * (3 + nu) * ro**2 / 8
        stress_text = "ρω²·(3 + ν)·ro²/8 at the centre"
    if not has_speed:
        # stress is σt,max at ω = 1 rad/s, so σa is reached at ω = √(σa/stress).
        outputs = {
            "thickness": out("length", thickness, "mm"),
            "mass": out("mass", mass, "kg"),
            "outerRadiusToThickness": out("ratio", ro / thickness, "1"),
        }
        steps = [
            step("thickness", "2I/(πρ·(ro⁴ − ri⁴))", "length", thickness, "mm"),
            step("mass", "πρ·(ro² − ri²)·t", "mass", mass, "kg"),
        ]
        if allowable is not None:
            limit_speed = math.sqrt(allowable / stress)
            outputs["speedAtAllowableStress"] = out("angularSpeed", limit_speed, "r/min")
            steps.append(
                step(
                    "speedAtAllowableStress",
                    "ω at σt,max = σa",
                    "angularSpeed",
                    limit_speed,
                    "r/min",
                )
            )
        trace = f"t = {shown('length', thickness, 'mm')}, m = {shown('mass', mass, 'kg')}"
        return result(outputs, steps, trace)
    outputs = {
        "thickness": out("length", thickness, "mm"),
        "mass": out("mass", mass, "kg"),
        "rimSpeed": out("speed", rim_speed, "m/s"),
        "maximumTangentialStress": out("stress", stress, "MPa"),
        "outerRadiusToThickness": out("ratio", ro / thickness, "1"),
    }
    steps = [
        step("thickness", "2I/(πρ·(ro⁴ − ri⁴))", "length", thickness, "mm"),
        step("mass", "πρ·(ro² − ri²)·t", "mass", mass, "kg"),
        step("rimSpeed", "ω·ro", "speed", rim_speed, "m/s"),
        step("maximumTangentialStress", stress_text, "stress", stress, "MPa"),
    ]
    if allowable is not None:
        factor = allowable / stress
        limit_speed = speed * math.sqrt(factor)
        outputs["stressSafetyFactor"] = out("ratio", factor, "1")
        outputs["speedAtAllowableStress"] = out("angularSpeed", limit_speed, "r/min")
        steps.append(step("stressSafetyFactor", "σa/σt,max", "ratio", factor, "1"))
        steps.append(
            step("speedAtAllowableStress", "ω·√(σa/σt,max)", "angularSpeed", limit_speed, "r/min")
        )
    trace = (
        f"t = {shown('length', thickness, 'mm')}, m = {shown('mass', mass, 'kg')}"
        f", σt,max = {shown('stress', stress, 'MPa')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "flywheel.disc-dimensions.v1",
        "keywords": [
            "플라이휠",
            "원판",
            "두께",
            "회전원판",
            "원심응력",
            "원주응력",
            "후프응력",
            "림속도",
            "파열",
            "flywheel",
            "rotating disc",
            "hoop stress",
            "rim speed",
            "burst",
        ],
        "title": "원판 플라이휠 두께·질량·회전 응력",
        "titleEn": "Disc flywheel thickness, mass and rotational stress",
        "domain": "동력 전달",
        "summary": "Thickness and mass of a flat solid or annular disc flywheel of given diameters that supplies a required inertia, its rim speed, and the peak tangential stress from spinning at the maximum speed; with an allowable stress, the safety factor and the speed at which that stress is reached.",
        "latex": r"I=\frac{\pi\rho t}{2}\left(r_o^4-r_i^4\right),\quad m=\pi\rho t\left(r_o^2-r_i^2\right),\quad \sigma_{t,\max}=\begin{cases}\frac{\rho\omega^2}{4}\left[(3+\nu)r_o^2+(1-\nu)r_i^2\right]&r_i>0\\[2pt]\frac{(3+\nu)\rho\omega^2r_o^2}{8}&r_i=0\end{cases}",
        "sourceIds": source_ids("flywheel.disc-dimensions.v1"),
        "assumptions": [
            "Flat disc of uniform thickness t with a central bore of innerDiameter (0 for a solid disc); the hub, web, spokes and shaft are not counted. density defaults to 7850 kg/m³ (steel) and poissonsRatio to 0.3.",
            "The stresses are the elastic plane-stress solution for a freely spinning uniform disc: the tangential stress peaks at the bore of an annular disc and at the centre of a solid one. Even a small bore roughly doubles the peak, and a thin rim (ri → ro) tends to ρ·v². The solution is strictly for thin discs (ro of at least about 10·t); check outerRadiusToThickness.",
            "Bolt holes, keyways, shrink-fit pressure on the bore and casting defects are not included and must be covered by the allowable stress; for cast iron use a low allowable stress.",
            "requiredInertia usually comes from flywheel.required-inertia.v1.",
            "maximumSpeed is optional: without it thickness, mass and outerRadiusToThickness are given, with speedAtAllowableStress if allowableStress is given, and rimSpeed, maximumTangentialStress and stressSafetyFactor, which need the speed, are left out.",
        ],
        "contract": contract(),
        "inputs": {
            "requiredInertia": quantity("inertia", "kg·m²"),
            "outerDiameter": quantity("length", "m"),
            "innerDiameter": optional_quantity("length", "m", 0),
            "density": optional_quantity("density", "kg/m³", 7850),
            "poissonsRatio": optional_quantity("ratio", "1", 0.3),
            "maximumSpeed": quantity("angularSpeed", "rad/s", required=False),
            "allowableStress": quantity("stress", "Pa", required=False),
        },
        "outputs": {
            "thickness": quantity("length", "m"),
            "mass": quantity("mass", "kg"),
            "rimSpeed": quantity("speed", "m/s", required=False),
            "maximumTangentialStress": quantity("stress", "Pa", required=False),
            "outerRadiusToThickness": quantity("ratio", "1"),
            "stressSafetyFactor": quantity("ratio", "1", required=False),
            "speedAtAllowableStress": quantity("angularSpeed", "rad/s", required=False),
        },
        "calculate": _flywheel_disc,
    }
)


# --- plain-bearing.petroff-friction.v1 ---------------------------------------------------


def _petroff(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    diameter = read(inputs, "journalDiameter", "length")
    length = read(inputs, "bearingLength", "length")
    clearance = read(inputs, "radialClearance", "length")
    viscosity = read(inputs, "dynamicViscosity", "dynamicViscosity")
    omega = abs(read(inputs, "rotationalSpeed", "angularSpeed", minimum="any"))
    load = read(inputs, "radialLoad", "force")
    r = diameter / 2
    if clearance >= r / 10:
        raise num.InputRangeError(
            "radialClearance must be well below the journal radius (c/r is usually about 0.001)."
        )
    if omega == 0:
        raise num.InputRangeError("rotationalSpeed must not be zero.")
    n = omega / (2 * math.pi)
    torque = 4 * math.pi**2 * r**3 * length * viscosity * n / clearance
    unit_load = load / (2 * r * length)
    friction = torque / (load * r)
    sommerfeld = (r / clearance) ** 2 * viscosity * n / unit_load
    power = torque * omega
    outputs = {
        "frictionTorque": out("torque", torque, "N·m"),
        "powerLoss": out("power", power, "W"),
        "frictionCoefficient": out("ratio", friction, "1"),
        "unitLoad": out("stress", unit_load, "MPa"),
        "sommerfeldNumber": out("ratio", sommerfeld, "1"),
        "clearanceRatio": out("ratio", r / clearance, "1"),
    }
    steps = [
        step("frictionTorque", "4π²·r³·l·μ·N/c, N in rev/s", "torque", torque, "N·m"),
        step("powerLoss", "T·ω", "power", power, "W"),
        step("unitLoad", "W/(2r·l)", "stress", unit_load, "MPa"),
        step("frictionCoefficient", "2π²·(μN/P)·(r/c)", "ratio", friction, "1"),
        step("sommerfeldNumber", "(r/c)²·μN/P", "ratio", sommerfeld, "1"),
    ]
    trace = (
        f"T = {shown('torque', torque, 'N·m')}, f = {friction:.4g}, S = {sommerfeld:.4g}"
        f", loss {shown('power', power, 'W')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "plain-bearing.petroff-friction.v1",
        "keywords": [
            "미끄럼베어링",
            "저널베어링",
            "평베어링",
            "페트로프",
            "좀머펠트",
            "마찰토크",
            "마찰손실",
            "점도",
            "윤활",
            "틈새",
            "journal bearing",
            "sleeve bearing",
            "petroff",
            "sommerfeld",
            "viscosity",
            "hydrodynamic",
        ],
        "title": "저널 베어링 Petroff 마찰 토크와 좀머펠트 수",
        "titleEn": "Journal bearing Petroff friction torque and Sommerfeld number",
        "domain": "베어링",
        "summary": "Viscous friction torque, power loss and friction coefficient of a full, lightly loaded journal bearing by Petroff's equation, with the unit load on projected area and the Sommerfeld number used to enter Raimondi-Boyd charts.",
        "latex": r"T=\frac{4\pi^2r^3l\mu N}{c},\quad P=\frac{W}{2rl},\quad f=2\pi^2\frac{\mu N}{P}\frac{r}{c},\quad S=\left(\frac{r}{c}\right)^2\frac{\mu N}{P},\quad P_{\mathrm{loss}}=T\omega",
        "sourceIds": source_ids("plain-bearing.petroff-friction.v1"),
        "assumptions": [
            "Petroff's model: a 360° bearing with the journal centred in the bore, a full oil film of constant viscosity and laminar shear across the radial clearance c. N is the speed in revolutions per second.",
            "It holds only for light loads and high speeds, where the journal runs nearly concentric; at higher loads the eccentric film raises the friction, and the minimum film thickness, temperature rise and flow must come from the Raimondi-Boyd charts entered with the Sommerfeld number S.",
            "Use the oil's viscosity at the expected mean film temperature; viscosity falls steeply with temperature. End leakage, oil grooves and turbulence are not included.",
            "For dry or boundary-lubricated bushings, check pressure and sliding speed with plain-bearing.pv-check.v1 instead.",
        ],
        "contract": contract(),
        "inputs": {
            "journalDiameter": quantity("length", "m"),
            "bearingLength": quantity("length", "m"),
            "radialClearance": quantity("length", "m"),
            "dynamicViscosity": quantity("dynamicViscosity", "Pa·s"),
            "rotationalSpeed": quantity("angularSpeed", "rad/s"),
            "radialLoad": quantity("force", "N"),
        },
        "outputs": {
            "frictionTorque": quantity("torque", "N·m"),
            "powerLoss": quantity("power", "W"),
            "frictionCoefficient": quantity("ratio", "1"),
            "unitLoad": quantity("stress", "Pa"),
            "sommerfeldNumber": quantity("ratio", "1"),
            "clearanceRatio": quantity("ratio", "1"),
        },
        "calculate": _petroff,
    }
)


# --- plain-bearing.pv-check.v1 -----------------------------------------------------------

MOTIONS = ["rotation", "oscillation", "reciprocation"]
MPA_M_PER_S = 1e6  # one MPa·m/s in Pa·m/s


def _pv_check(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    motion = read_choice(inputs, "motion", MOTIONS)
    load = read(inputs, "radialLoad", "force")
    diameter = read(inputs, "boreDiameter", "length")
    length = read(inputs, "bearingLength", "length")
    if motion == "rotation":
        omega = abs(read(inputs, "rotationalSpeed", "angularSpeed", minimum="any"))
        speed = omega * diameter / 2
        speed_text = "π·d·n = ω·d/2"
    elif motion == "oscillation":
        angle = read(inputs, "oscillationAngle", "angle")
        rate = read(inputs, "cycleFrequency", "frequency")
        speed = diameter / 2 * angle * rate
        speed_text = "π·d·(θ/360°)·c"
    else:
        stroke = read(inputs, "strokePerCycle", "length")
        rate = read(inputs, "cycleFrequency", "frequency")
        speed = stroke * rate
        speed_text = "c·S"
    if speed <= 0:
        raise num.InputRangeError("The sliding speed must be above zero.")
    pressure = load / (diameter * length)
    pv = pressure * speed / MPA_M_PER_S
    outputs = {
        "contactPressure": out("stress", pressure, "MPa"),
        "slidingSpeed": out("speed", speed, "m/s"),
        "pvValueMPaMetrePerSecond": out("ratio", pv, "1"),
    }
    steps = [
        step("contactPressure", "W/(d·L)", "stress", pressure, "MPa"),
        step(f"slidingSpeed ({motion})", speed_text, "speed", speed, "m/s"),
        step("pvValueMPaMetrePerSecond", "P·V in MPa·m/s", "ratio", pv, "1"),
    ]
    limits = [
        ("allowablePressure", "stress", pressure, "pressureUtilisation"),
        ("allowableSpeed", "speed", speed, "speedUtilisation"),
        ("allowablePVMPaMetrePerSecond", "ratio", pv, "pvUtilisation"),
    ]
    for name, kind, actual, label in limits:
        limit = _optional_positive(inputs, name, kind)
        if limit is not None:
            outputs[label] = out("ratio", actual / limit, "1")
            steps.append(step(label, f"actual/{name}", "ratio", actual / limit, "1"))
    trace = (
        f"P = {shown('stress', pressure, 'MPa')}, V = {shown('speed', speed, 'm/s')}"
        f", PV = {pv:.4g} MPa·m/s"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "plain-bearing.pv-check.v1",
        "keywords": [
            "미끄럼베어링",
            "부시",
            "부싱",
            "오일리스",
            "무급유",
            "면압",
            "미끄럼속도",
            "PV값",
            "허용PV",
            "요동",
            "왕복",
            "bushing",
            "bush",
            "oilless",
            "self-lubricating",
            "PV",
            "surface pressure",
        ],
        "title": "미끄럼 베어링(부시) 면압·미끄럼 속도·PV값 검토",
        "titleEn": "Plain bearing (bushing) pressure, sliding speed and PV check",
        "domain": "베어링",
        "summary": "Contact pressure on projected area, sliding speed and PV value of a radial plain bushing in rotation, oscillation or reciprocation, compared with the bearing material's allowable P, V and PV (Oiles method).",
        "latex": r"P=\frac{W}{d\,L},\quad V=\begin{cases}\pi d n&\text{rotation}\\ \pi d\,\frac{\theta}{360^\circ}\,c&\text{oscillation}\\ c\,S&\text{reciprocation}\end{cases},\quad PV=P\cdot V\le (PV)_{\mathrm{allow}}",
        "sourceIds": source_ids("plain-bearing.pv-check.v1"),
        "assumptions": [
            "Contact pressure is the radial load W divided by the projected area d·L (bore diameter times length); the real pressure peaks higher, and edge loading from shaft deflection or misalignment is not included.",
            "rotation uses the shaft speed; oscillation uses oscillationAngle θ swept in one cycle and cycleFrequency c; reciprocation (a shaft sliding axially through the bush) uses strokePerCycle S, the sliding distance in one cycle (2× the one-way stroke for an out-and-back cycle), and cycleFrequency.",
            "PV is reported as a plain number in MPa·m/s (N/mm²·m/s), the unit bearing catalogues use; give allowablePVMPaMetrePerSecond in the same unit. Utilisations of 1 or more mean the limit is exceeded. P, V and PV must each stay within the material's limits.",
            "Allowable values depend on the material, lubrication, mating shaft, temperature and duty cycle; take them from the bearing maker. For an oil-film journal bearing use plain-bearing.petroff-friction.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "motion": choice(MOTIONS),
            "radialLoad": quantity("force", "N"),
            "boreDiameter": quantity("length", "m"),
            "bearingLength": quantity("length", "m"),
            "rotationalSpeed": quantity(
                "angularSpeed", "rad/s", required=False, when={"in": ["motion", ["rotation"]]}
            ),
            "oscillationAngle": quantity(
                "angle", "rad", required=False, when={"in": ["motion", ["oscillation"]]}
            ),
            "cycleFrequency": quantity(
                "frequency",
                "Hz",
                required=False,
                when={"in": ["motion", ["oscillation", "reciprocation"]]},
            ),
            "strokePerCycle": quantity(
                "length", "m", required=False, when={"in": ["motion", ["reciprocation"]]}
            ),
            "allowablePressure": quantity("stress", "Pa", required=False),
            "allowableSpeed": quantity("speed", "m/s", required=False),
            "allowablePVMPaMetrePerSecond": quantity("ratio", "1", required=False),
        },
        "outputs": {
            "contactPressure": quantity("stress", "Pa"),
            "slidingSpeed": quantity("speed", "m/s"),
            "pvValueMPaMetrePerSecond": quantity("ratio", "1"),
            "pressureUtilisation": quantity("ratio", "1", required=False),
            "speedUtilisation": quantity("ratio", "1", required=False),
            "pvUtilisation": quantity("ratio", "1", required=False),
        },
        "calculate": _pv_check,
    }
)
