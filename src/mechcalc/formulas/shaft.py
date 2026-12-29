"""Round shafts: torsional stress, angle of twist, combined stress, and minimum diameters for
static and fatigue loading (distortion-energy criteria)."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value
from .design_common import (
    contract,
    keywords,
    optional_quantity,
    out,
    quantity,
    read,
    read_optional,
    result,
    shown,
    source_ids,
    step,
    text_output,
)
from .helpers import register_formula


def _candidate_diameter(
    inputs: dict[str, Any], minimum: float, safety: float, criterion: str
) -> tuple[dict[str, Any], list[dict[str, Any]], str] | None:
    """'Is diameter d enough?': the safety factor d gives by the same criterion, which scales
    with d³ (n_d = n·(d/d_min)³), the ratio d/d_min and the verdict. None without one."""
    if inputs.get("candidateDiameter") is None:
        return None
    diameter = read(inputs, "candidateDiameter", "length")
    ratio = diameter / minimum
    safety_at = safety * ratio**3
    verdict = "sufficient" if ratio >= 1 - 1e-9 else "insufficient"
    outputs = {
        "candidateSafetyFactor": out("ratio", safety_at, "1"),
        "candidateDiameterRatio": out("ratio", ratio, "1"),
        "candidateVerdict": text_value(verdict),
    }
    steps = [
        step("candidateDiameterRatio", "d/d_min", "ratio", ratio, "1"),
        step("candidateSafetyFactor", f"n·(d/d_min)³ ({criterion})", "ratio", safety_at, "1"),
    ]
    trace = (
        f"candidate d {shown('length', diameter, 'mm')}: d/d_min = {ratio:.4g}, "
        f"n = {safety_at:.4g} vs {safety:g}: {verdict}"
    )
    return outputs, steps, trace


def _bore(inputs: dict[str, Any], outer: float) -> float:
    inner = read_optional(inputs, "innerDiameter", "length", 0.0)
    if inner < 0 or inner >= outer:
        raise num.InputRangeError("innerDiameter must be at least 0 and smaller than diameter.")
    return inner


# --- shaft.torsional-stress.v1 -----------------------------------------------------------


def _torsional_stress(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    torque = abs(read(inputs, "torque", "torque", minimum="any"))
    outer = read(inputs, "diameter", "length")
    inner = _bore(inputs, outer)
    polar = math.pi * (outer**4 - inner**4) / 32
    stress = torque * (outer / 2) / polar
    outputs = {
        "maximumShearStress": out("stress", stress, "MPa"),
        "polarMoment": out("secondMoment", polar, "mm⁴"),
    }
    steps = [
        step("polarMoment", "π(D⁴−d⁴)/32", "secondMoment", polar, "mm⁴"),
        step("maximumShearStress", "T·(D/2)/J", "stress", stress, "MPa"),
    ]
    trace = f"τ = 16·T·D/(π(D⁴−d⁴)) = {shown('stress', stress, 'MPa')}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "shaft.torsional-stress.v1",
        "keywords": keywords("shaft.torsional-stress.v1"),
        "title": "축 비틀림 전단응력",
        "titleEn": "Shaft torsional shear stress",
        "domain": "기계요소",
        "summary": "Maximum torsional shear stress at the surface of a solid or hollow round shaft under a torque.",
        "latex": r"\tau_{\max}=\frac{T\,(D/2)}{J}=\frac{16TD}{\pi(D^4-d^4)},\quad J=\frac{\pi(D^4-d^4)}{32}",
        "sourceIds": source_ids("shaft.torsional-stress.v1"),
        "assumptions": [
            "Circular section, linear elastic, away from shoulders, keyways and other stress raisers; multiply by the stress-concentration factor there.",
            "innerDiameter is 0 for a solid shaft.",
        ],
        "contract": contract(),
        "inputs": {
            "torque": quantity("torque", "N·m"),
            "diameter": quantity("length", "m"),
            "innerDiameter": optional_quantity("length", "m", 0),
        },
        "outputs": {
            "maximumShearStress": quantity("stress", "Pa"),
            "polarMoment": quantity("secondMoment", "m⁴"),
        },
        "calculate": _torsional_stress,
    }
)


# --- shaft.angle-of-twist.v1 -------------------------------------------------------------


def _angle_of_twist(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    # Without the torque the torsional stiffness is the answer.
    has_torque = inputs.get("torque") is not None
    torque = abs(read(inputs, "torque", "torque", minimum="any")) if has_torque else None
    length = read(inputs, "length", "length")
    shear_modulus = read(inputs, "shearModulus", "stress")
    outer = read(inputs, "diameter", "length")
    inner = _bore(inputs, outer)
    polar = math.pi * (outer**4 - inner**4) / 32
    stiffness = shear_modulus * polar / length
    steps = [
        step("polarMoment", "π(D⁴−d⁴)/32", "secondMoment", polar, "mm⁴"),
        step("torsionalStiffness", "G·J/L", "torsionalStiffness", stiffness, "N·m/rad"),
    ]
    if torque is None:
        outputs = {"torsionalStiffness": out("torsionalStiffness", stiffness, "N·m/rad")}
        trace = f"k = G·J/L = {shown('torsionalStiffness', stiffness, 'N·m/rad')}"
        return result(outputs, steps, trace)
    angle = torque / stiffness
    outputs = {
        "twistAngle": out("angle", angle, "deg"),
        "torsionalStiffness": out("torsionalStiffness", stiffness, "N·m/rad"),
    }
    steps.append(step("twistAngle", "T·L/(G·J)", "angle", angle, "deg"))
    trace = f"θ = T·L/(G·J) = {shown('angle', angle, 'deg')}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "shaft.angle-of-twist.v1",
        "keywords": keywords("shaft.angle-of-twist.v1"),
        "title": "축 비틀림각과 비틀림 강성",
        "titleEn": "Shaft angle of twist and torsional stiffness",
        "domain": "기계요소",
        "summary": "Angle of twist and torsional stiffness of a uniform solid or hollow round shaft between two sections.",
        "latex": r"\theta=\frac{TL}{GJ},\quad k_t=\frac{GJ}{L},\quad J=\frac{\pi(D^4-d^4)}{32}",
        "sourceIds": source_ids("shaft.angle-of-twist.v1"),
        "assumptions": [
            "Uniform round section over the length L and constant torque along it; for stepped shafts add the twist of each step.",
            "shearModulus G is about 79 GPa for steel and 26 GPa for aluminium alloys; innerDiameter is 0 for a solid shaft.",
            "torque is optional: without it only torsionalStiffness, which does not depend on the torque, is given, and twistAngle is left out.",
        ],
        "contract": contract(),
        "inputs": {
            "torque": quantity("torque", "N·m", required=False),
            "length": quantity("length", "m"),
            "shearModulus": quantity("stress", "Pa"),
            "diameter": quantity("length", "m"),
            "innerDiameter": optional_quantity("length", "m", 0),
        },
        "outputs": {
            "twistAngle": quantity("angle", "rad", required=False),
            "torsionalStiffness": quantity("torsionalStiffness", "N·m/rad"),
        },
        "calculate": _angle_of_twist,
    }
)


# --- shaft.combined-stress.v1 ------------------------------------------------------------


def _combined_stress(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    d = read(inputs, "diameter", "length")
    moment = abs(read(inputs, "bendingMoment", "torque", minimum="any"))
    torque = abs(read(inputs, "torque", "torque", minimum="any"))
    axial = read_optional(inputs, "axialForce", "force", 0.0)
    given = inputs.get("yieldStrength") is not None
    yield_strength = read(inputs, "yieldStrength", "stress") if given else 0.0
    bending = 32 * moment / (math.pi * d**3)
    axial_stress = 4 * axial / (math.pi * d**2)
    normal = bending + abs(axial_stress)
    shear = 16 * torque / (math.pi * d**3)
    von_mises = math.sqrt(normal**2 + 3 * shear**2)
    tresca = math.sqrt((normal / 2) ** 2 + shear**2)
    outputs = {
        "bendingStress": out("stress", bending, "MPa"),
        "axialStress": out("stress", axial_stress, "MPa"),
        "shearStress": out("stress", shear, "MPa"),
        "vonMisesStress": out("stress", von_mises, "MPa"),
        "maximumShearStress": out("stress", tresca, "MPa"),
    }
    steps = [
        step("bendingStress", "32·M/(π·d³)", "stress", bending, "MPa"),
        step("axialStress", "4·F/(π·d²)", "stress", axial_stress, "MPa"),
        step("shearStress", "16·T/(π·d³)", "stress", shear, "MPa"),
        step("vonMisesStress", "√((σb+|σa|)² + 3τ²)", "stress", von_mises, "MPa"),
        step("maximumShearStress", "√(((σb+|σa|)/2)² + τ²)", "stress", tresca, "MPa"),
    ]
    trace = (
        f"σ = {shown('stress', normal, 'MPa')}, τ = {shown('stress', shear, 'MPa')} → "
        f"σ' = {shown('stress', von_mises, 'MPa')}"
    )
    if given:
        safety = math.inf if von_mises == 0 else yield_strength / von_mises
        outputs["yieldSafetyFactor"] = out("ratio", safety, "1")
        steps.append(step("yieldSafetyFactor", "Sy/σ'", "ratio", safety, "1"))
        trace += f", n = Sy/σ' = {shown('ratio', safety, '1')}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "shaft.combined-stress.v1",
        "keywords": keywords("shaft.combined-stress.v1"),
        "title": "축 조합응력 (굽힘·비틀림·축력, von Mises)",
        "titleEn": "Shaft combined stress (bending, torsion, axial; von Mises)",
        "domain": "기계요소",
        "summary": "Surface stresses of a solid round shaft under bending, torque and axial force, combined by distortion energy (von Mises) and maximum shear (Tresca), with the static yield safety factor.",
        "latex": r"\sigma=\frac{32M}{\pi d^3}+\frac{4F}{\pi d^2},\quad \tau=\frac{16T}{\pi d^3},\quad \sigma'=\sqrt{\sigma^2+3\tau^2},\quad \tau_{\max}=\sqrt{\left(\frac{\sigma}{2}\right)^2+\tau^2},\quad n=\frac{S_y}{\sigma'}",
        "sourceIds": source_ids("shaft.combined-stress.v1"),
        "assumptions": [
            "Solid round shaft, static loads, stresses at the outer fibre where bending and torsional stress both peak.",
            "The axial stress is added to the bending stress on the side where they have the same sign, which is the conservative side.",
            "No stress concentration is included; apply Kt at shoulders, keyways and grooves.",
            "For fluctuating loads use shaft.fatigue-minimum-diameter.v1 or fatigue.mean-stress-safety.v1 instead.",
            "yieldStrength is optional; without it only the stresses are returned and yieldSafetyFactor is left out.",
        ],
        "contract": contract(),
        "inputs": {
            "diameter": quantity("length", "m"),
            "bendingMoment": quantity("torque", "N·m"),
            "torque": quantity("torque", "N·m"),
            "axialForce": optional_quantity("force", "N", 0),
            "yieldStrength": quantity("stress", "Pa", required=False),
        },
        "outputs": {
            "bendingStress": quantity("stress", "Pa"),
            "axialStress": quantity("stress", "Pa"),
            "shearStress": quantity("stress", "Pa"),
            "vonMisesStress": quantity("stress", "Pa"),
            "maximumShearStress": quantity("stress", "Pa"),
            "yieldSafetyFactor": quantity(
                "ratio", "1", numericDomain="finiteOrInfinity", required=False
            ),
        },
        "calculate": _combined_stress,
    }
)


# --- shaft.static-minimum-diameter.v1 ----------------------------------------------------


def _static_diameter(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    moment = abs(read(inputs, "bendingMoment", "torque", minimum="any"))
    torque = abs(read(inputs, "torque", "torque", minimum="any"))
    yield_strength = read(inputs, "yieldStrength", "stress")
    n = read(inputs, "safetyFactor", "ratio")
    if moment == 0 and torque == 0:
        raise num.InputRangeError("bendingMoment and torque cannot both be zero.")
    distortion = (
        32 * n / (math.pi * yield_strength) * math.sqrt(moment**2 + 0.75 * torque**2)
    ) ** (1 / 3)
    max_shear = (32 * n / (math.pi * yield_strength) * math.sqrt(moment**2 + torque**2)) ** (1 / 3)
    outputs = {
        "minimumDiameter": out("length", distortion, "mm"),
        "minimumDiameterMaxShear": out("length", max_shear, "mm"),
    }
    steps = [
        step("minimumDiameter", "[32n/(π·Sy)·√(M² + ¾T²)]^(1/3)", "length", distortion, "mm"),
        step("minimumDiameterMaxShear", "[32n/(π·Sy)·√(M² + T²)]^(1/3)", "length", max_shear, "mm"),
    ]
    trace = (
        f"d = [32·{n:g}/(π·{shown('stress', yield_strength, 'MPa')})·√(M²+¾T²)]^(1/3) = "
        f"{shown('length', distortion, 'mm')}"
    )
    candidate = _candidate_diameter(inputs, distortion, n, "von Mises")
    if candidate is not None:
        outputs |= candidate[0]
        steps += candidate[1]
        trace += f"; {candidate[2]}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "shaft.static-minimum-diameter.v1",
        "keywords": keywords("shaft.static-minimum-diameter.v1"),
        "title": "정하중 축 최소 지름",
        "titleEn": "Minimum shaft diameter for static loads",
        "domain": "기계요소",
        "summary": "Smallest solid round shaft diameter that keeps a static bending moment and torque below yield with a given safety factor, by distortion energy and, for comparison, maximum shear.",
        "latex": r"d=\left[\frac{32n}{\pi S_y}\sqrt{M^2+\tfrac{3}{4}T^2}\right]^{1/3}\ (\text{von Mises}),\qquad d=\left[\frac{32n}{\pi S_y}\sqrt{M^2+T^2}\right]^{1/3}\ (\text{Tresca})",
        "sourceIds": source_ids("shaft.static-minimum-diameter.v1"),
        "assumptions": [
            "Solid round shaft, static (non-fluctuating) bending and torque, no axial force and no stress concentration.",
            "A rotating shaft under steady bending sees fully reversed bending stress; size it with shaft.fatigue-minimum-diameter.v1.",
            "The Tresca diameter is slightly larger and is given for comparison with codes that use it.",
            "To check a diameter already in mind, give candidateDiameter: the von Mises safety factor that diameter gives, n·(d/d_min)³, the ratio d/d_min and candidateVerdict 'sufficient' when d is at least the minimum diameter, otherwise 'insufficient', are reported beside the minimum diameter.",
        ],
        "contract": contract(),
        "inputs": {
            "bendingMoment": quantity("torque", "N·m"),
            "torque": quantity("torque", "N·m"),
            "yieldStrength": quantity("stress", "Pa"),
            "safetyFactor": quantity("ratio", "1"),
            "candidateDiameter": quantity("length", "m", required=False),
        },
        "outputs": {
            "minimumDiameter": quantity("length", "m"),
            "minimumDiameterMaxShear": quantity("length", "m"),
            "candidateSafetyFactor": quantity("ratio", "1", required=False),
            "candidateDiameterRatio": quantity("ratio", "1", required=False),
            "candidateVerdict": {**text_output(), "required": False},
        },
        "calculate": _static_diameter,
    }
)


# --- shaft.fatigue-minimum-diameter.v1 ---------------------------------------------------


def _fatigue_diameter(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    ma = abs(read(inputs, "alternatingMoment", "torque", minimum="any"))
    mm = abs(read_optional(inputs, "meanMoment", "torque", 0.0))
    ta = abs(read_optional(inputs, "alternatingTorque", "torque", 0.0))
    tm = abs(read(inputs, "meanTorque", "torque", minimum="any"))
    kf = read(inputs, "bendingStressConcentration", "ratio")
    kfs = read(inputs, "torsionStressConcentration", "ratio")
    se = read(inputs, "enduranceLimit", "stress")
    sut = read(inputs, "ultimateStrength", "stress")
    n = read(inputs, "safetyFactor", "ratio")
    if kf < 1 or kfs < 1:
        raise num.InputRangeError("Fatigue stress-concentration factors must be at least 1.")
    if ma == mm == ta == tm == 0:
        raise num.InputRangeError("At least one moment or torque must be non-zero.")
    alternating = math.sqrt(4 * (kf * ma) ** 2 + 3 * (kfs * ta) ** 2)
    mean = math.sqrt(4 * (kf * mm) ** 2 + 3 * (kfs * tm) ** 2)
    diameter = (16 * n / math.pi * (alternating / se + mean / sut)) ** (1 / 3)
    outputs = {"minimumDiameter": out("length", diameter, "mm")}
    steps = [
        step("alternating term", "√(4(Kf·Ma)² + 3(Kfs·Ta)²)", "torque", alternating, "N·m"),
        step("mean term", "√(4(Kf·Mm)² + 3(Kfs·Tm)²)", "torque", mean, "N·m"),
        step("minimumDiameter", "[16n/π·(A/Se + B/Sut)]^(1/3)", "length", diameter, "mm"),
    ]
    trace = (
        f"d = [16·{n:g}/π·({shown('torque', alternating, 'N·m')}/{shown('stress', se, 'MPa')} + "
        f"{shown('torque', mean, 'N·m')}/{shown('stress', sut, 'MPa')})]^(1/3) = "
        f"{shown('length', diameter, 'mm')}"
    )
    candidate = _candidate_diameter(inputs, diameter, n, "DE-Goodman")
    if candidate is not None:
        outputs |= candidate[0]
        steps += candidate[1]
        trace += f"; {candidate[2]}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "shaft.fatigue-minimum-diameter.v1",
        "keywords": keywords("shaft.fatigue-minimum-diameter.v1"),
        "title": "피로하중 축 최소 지름 (DE-Goodman)",
        "titleEn": "Minimum shaft diameter for fatigue (DE-Goodman)",
        "domain": "기계요소",
        "summary": "Smallest solid round shaft diameter for fluctuating bending and torsion by the distortion-energy Goodman criterion, the usual first sizing of a rotating shaft.",
        "latex": r"d=\left\{\frac{16n}{\pi}\left[\frac{\sqrt{4(K_fM_a)^2+3(K_{fs}T_a)^2}}{S_e}+\frac{\sqrt{4(K_fM_m)^2+3(K_{fs}T_m)^2}}{S_{ut}}\right]\right\}^{1/3}",
        "sourceIds": source_ids("shaft.fatigue-minimum-diameter.v1"),
        "assumptions": [
            "A rotating shaft under steady bending and steady torque has alternatingMoment = the bending moment, meanMoment = 0, alternatingTorque = 0 and meanTorque = the torque.",
            "enduranceLimit Se is the fully corrected value (Marin factors applied, kc = 1 because the stresses are combined by von Mises); see fatigue.endurance-limit.v1.",
            "Kf and Kfs depend on the diameter, which is not known yet: start from conservative values, size the shaft, then recheck with the actual notch geometry.",
            "No axial load. Goodman ignores first-cycle yielding; check that separately with fatigue.mean-stress-safety.v1.",
            "To check a diameter already in mind, give candidateDiameter: the DE-Goodman safety factor that diameter gives with the same Kf, Kfs and Se, n·(d/d_min)³, the ratio d/d_min and candidateVerdict 'sufficient' when d is at least the minimum diameter, otherwise 'insufficient', are reported beside the minimum diameter.",
        ],
        "contract": contract(),
        "inputs": {
            "alternatingMoment": quantity("torque", "N·m"),
            "meanMoment": optional_quantity("torque", "N·m", 0),
            "alternatingTorque": optional_quantity("torque", "N·m", 0),
            "meanTorque": quantity("torque", "N·m"),
            "bendingStressConcentration": quantity("ratio", "1"),
            "torsionStressConcentration": quantity("ratio", "1"),
            "enduranceLimit": quantity("stress", "Pa"),
            "ultimateStrength": quantity("stress", "Pa"),
            "safetyFactor": quantity("ratio", "1"),
            "candidateDiameter": quantity("length", "m", required=False),
        },
        "outputs": {
            "minimumDiameter": quantity("length", "m"),
            "candidateSafetyFactor": quantity("ratio", "1", required=False),
            "candidateDiameterRatio": quantity("ratio", "1", required=False),
            "candidateVerdict": {**text_output(), "required": False},
        },
        "calculate": _fatigue_diameter,
    }
)
