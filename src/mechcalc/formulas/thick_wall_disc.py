"""Lamé stresses: a thick-walled cylinder under internal and external pressure, the wall
thickness of a thick cylinder for an allowable stress, and a rotating ring or annular disc."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..verification_stress_analysis import RECORDS
from .design_common import (
    choice,
    contract,
    out,
    quantity,
    read,
    read_choice,
    result,
    shown,
    step,
)
from .helpers import pressure_qv, register_formula


def source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _gauge(**options: Any) -> dict[str, Any]:
    return {**quantity("pressure", "Pa", **options), "pressureReference": "gauge"}


def _safety() -> dict[str, Any]:
    return quantity("ratio", "1", required=False, numericDomain="finiteOrInfinity")


def _von_mises(s1: float, s2: float, s3: float) -> float:
    return math.sqrt(((s1 - s2) ** 2 + (s2 - s3) ** 2 + (s3 - s1) ** 2) / 2)


def _outer_diameter(inputs: dict[str, Any], inner: float) -> float:
    has_outer = inputs.get("outerDiameter") is not None
    has_wall = inputs.get("wallThickness") is not None
    if has_outer == has_wall:
        raise num.InputRangeError("Give outerDiameter or wallThickness, one of them.")
    outer = (
        read(inputs, "outerDiameter", "length")
        if has_outer
        else inner + 2 * read(inputs, "wallThickness", "length")
    )
    if outer <= inner:
        raise num.InputRangeError("outerDiameter must be larger than innerDiameter.")
    return outer


def _radius_input(inputs: dict[str, Any], inner_r: float, outer_r: float) -> float | None:
    if inputs.get("evaluationRadius") is None:
        return None
    r = read(inputs, "evaluationRadius", "length")
    if not inner_r * (1 - 1e-12) <= r <= outer_r * (1 + 1e-12):
        raise num.InputRangeError(
            "evaluationRadius must lie in the wall, between the inner and the outer radius "
            "(a radius, not a diameter)."
        )
    return r


# --- pressure.thick-wall-cylinder-stress.v1 ----------------------------------------------


def _thick_wall(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    inner = read(inputs, "innerDiameter", "length")
    outer = _outer_diameter(inputs, inner)
    has_pi = inputs.get("internalPressure") is not None
    has_po = inputs.get("externalPressure") is not None
    if not (has_pi or has_po):
        raise num.InputRangeError("Give internalPressure, externalPressure or both (gauge).")
    p_i = pressure_qv(inputs, "internalPressure", "gauge") if has_pi else 0.0
    p_o = pressure_qv(inputs, "externalPressure", "gauge") if has_po else 0.0
    if p_i < 0 or p_o < 0:
        raise num.InputRangeError("The pressures must be at least 0 (gauge).")
    ends = read_choice(inputs, "endCondition", ["open", "closed"])
    ri, ro = inner / 2, outer / 2
    denominator = ro**2 - ri**2
    a = (p_i * ri**2 - p_o * ro**2) / denominator
    b = ri**2 * ro**2 * (p_i - p_o) / denominator

    def tangential(r: float) -> float:
        return a + b / r**2

    def radial(r: float) -> float:
        return a - b / r**2

    axial = a if ends == "closed" else 0.0
    bore = (tangential(ri), radial(ri), axial)
    rim = (tangential(ro), radial(ro), axial)
    tau_bore = (max(bore) - min(bore)) / 2
    vm_bore, vm_rim = _von_mises(*bore), _von_mises(*rim)
    governing = max(vm_bore, vm_rim)
    outputs: dict[str, Any] = {
        "boreTangentialStress": out("stress", bore[0], "MPa"),
        "boreRadialStress": out("stress", bore[1], "MPa"),
        "outerTangentialStress": out("stress", rim[0], "MPa"),
        "outerRadialStress": out("stress", rim[1], "MPa"),
        "boreMaximumShearStress": out("stress", tau_bore, "MPa"),
        "boreVonMisesStress": out("stress", vm_bore, "MPa"),
        "outerVonMisesStress": out("stress", vm_rim, "MPa"),
        "wallThicknessToInnerRadius": out("ratio", (ro - ri) / ri, "1"),
    }
    steps = [
        step(
            "boreTangentialStress",
            "σt = (pi·ri² − po·ro² + ri²ro²(pi − po)/r²)/(ro² − ri²) at r = ri",
            "stress",
            bore[0],
            "MPa",
        ),
        step("boreRadialStress", "σr = −pi at r = ri", "stress", bore[1], "MPa"),
        step("outerTangentialStress", "σt at r = ro", "stress", rim[0], "MPa"),
        step(
            "boreMaximumShearStress",
            "τmax = (σmax − σmin)/2 of σt, σr, σl at the bore",
            "stress",
            tau_bore,
            "MPa",
        ),
        step("boreVonMisesStress", "σ' of σt, σr, σl at the bore", "stress", vm_bore, "MPa"),
    ]
    if ends == "closed":
        outputs["axialStress"] = out("stress", axial, "MPa")
        steps.append(
            step("axialStress", "σl = (pi·ri² − po·ro²)/(ro² − ri²)", "stress", axial, "MPa")
        )
    trace = (
        f"bore: σt = {shown('stress', bore[0], 'MPa')}, σr = {shown('stress', bore[1], 'MPa')}, "
        f"τmax = {shown('stress', tau_bore, 'MPa')}; rim: σt = {shown('stress', rim[0], 'MPa')}"
    )
    r = _radius_input(inputs, ri, ro)
    if r is not None:
        outputs["tangentialStressAtRadius"] = out("stress", tangential(r), "MPa")
        outputs["radialStressAtRadius"] = out("stress", radial(r), "MPa")
        steps.append(step("tangentialStressAtRadius", "σt(r)", "stress", tangential(r), "MPa"))
        steps.append(step("radialStressAtRadius", "σr(r)", "stress", radial(r), "MPa"))
    if inputs.get("yieldStrength") is not None:
        sy = read(inputs, "yieldStrength", "stress")
        factor = math.inf if governing == 0 else sy / governing
        outputs["yieldSafetyFactor"] = out("ratio", factor, "1")
        steps.append(
            step("yieldSafetyFactor", "n = Sy/σ' (larger of bore and rim)", "ratio", factor, "1")
        )
        trace += f"; n = {factor:.4g}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "pressure.thick-wall-cylinder-stress.v1",
        "keywords": [
            "두꺼운 원통",
            "후육 원통",
            "후육관",
            "라메",
            "라메 공식",
            "원주응력",
            "반경방향 응력",
            "유압 실린더 튜브",
            "고압 배관",
            "외압",
            "내압",
            "thick-walled cylinder",
            "thick wall",
            "lame",
            "lamé",
            "hoop stress",
            "radial stress",
            "hydraulic cylinder",
            "external pressure",
        ],
        "title": "두꺼운 벽 원통의 응력 (라메 공식, 내압·외압)",
        "titleEn": "Thick-walled cylinder stresses under internal and external pressure (Lamé)",
        "domain": "압력용기",
        "summary": "Tangential, radial and (closed ends) longitudinal stresses of a thick-walled cylinder under internal and/or external pressure by the Lamé equations: the values at the bore and the outer surface, at any radius, the largest shear and von Mises stress at the bore and an optional yield safety factor.",
        "latex": r"\sigma_{t,r}=\frac{p_i r_i^2-p_o r_o^2\pm r_i^2 r_o^2 (p_i-p_o)/r^2}{r_o^2-r_i^2},\quad \sigma_l=\frac{p_i r_i^2-p_o r_o^2}{r_o^2-r_i^2}",
        "sourceIds": source_ids("pressure.thick-wall-cylinder-stress.v1"),
        "assumptions": [
            "Give innerDiameter and outerDiameter or wallThickness. internalPressure and externalPressure are gauge pressures; give either or both. Tension is positive.",
            "endCondition 'closed' adds the longitudinal stress of closed ends carrying the pressure force, σl = (pi·ri² − po·ro²)/(ro² − ri²), averaged over the wall; 'open' (a tube with the end force taken elsewhere, as by a tie rod or a piston rod) has σl = 0.",
            "The critical point under internal pressure is the bore, where σt is largest and σr = −pi; boreMaximumShearStress and the von Mises stresses use σt, σr and σl as principal stresses. For internal pressure only τmax = pi·ro²/(ro² − ri²).",
            "evaluationRadius (optional) is a radius in the wall at which σt and σr are also given.",
            "yieldStrength (optional) gives the safety factor Sy/σ' on the larger von Mises stress of the bore and the outer surface (distortion energy).",
            "Valid well away from the ends, ports and other stress raisers; elastic and homogeneous material. For a wall up to a tenth of the radius the thin-wall estimate pressure.thin-wall-stress.v1 is close; this formula holds for any thickness. External-pressure buckling is not checked.",
        ],
        "contract": contract(),
        "inputs": {
            "innerDiameter": quantity("length", "m"),
            "outerDiameter": quantity("length", "m", required=False),
            "wallThickness": quantity("length", "m", required=False),
            "internalPressure": _gauge(required=False),
            "externalPressure": _gauge(required=False),
            "endCondition": choice(
                ["open", "closed"], required=False, default={"kind": "literal", "value": "open"}
            ),
            "evaluationRadius": quantity("length", "m", required=False),
            "yieldStrength": quantity("stress", "Pa", required=False),
        },
        "outputs": {
            "boreTangentialStress": quantity("stress", "Pa"),
            "boreRadialStress": quantity("stress", "Pa"),
            "outerTangentialStress": quantity("stress", "Pa"),
            "outerRadialStress": quantity("stress", "Pa"),
            "axialStress": quantity("stress", "Pa", required=False),
            "boreMaximumShearStress": quantity("stress", "Pa"),
            "boreVonMisesStress": quantity("stress", "Pa"),
            "outerVonMisesStress": quantity("stress", "Pa"),
            "wallThicknessToInnerRadius": quantity("ratio", "1"),
            "tangentialStressAtRadius": quantity("stress", "Pa", required=False),
            "radialStressAtRadius": quantity("stress", "Pa", required=False),
            "yieldSafetyFactor": _safety(),
        },
        "calculate": _thick_wall,
    }
)


# --- pressure.thick-wall-cylinder-thickness.v1 -------------------------------------------

METHODS = ["lame", "clavarino", "birnie"]


def _thickness(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    pressure = pressure_qv(inputs, "internalPressure", "gauge")
    if pressure <= 0:
        raise num.InputRangeError("internalPressure must be above 0 (gauge).")
    inner = read(inputs, "innerDiameter", "length")
    allowable = read(inputs, "allowableStress", "stress")
    method = read_choice(inputs, "method", METHODS)
    if method == "lame":
        if inputs.get("poissonRatio") is not None:
            raise num.InputRangeError(
                "poissonRatio is used only with method 'clavarino' or 'birnie'."
            )
        top, bottom = allowable + pressure, allowable - pressure
        rule = "t = D/2·(√((S + p)/(S − p)) − 1)"
    else:
        if inputs.get("poissonRatio") is None:
            raise num.InputRangeError(
                f"method '{method}' needs poissonRatio (for example 0.3 for steel)."
            )
        mu = read(inputs, "poissonRatio", "ratio", minimum="non-negative")
        if mu >= 0.5:
            raise num.InputRangeError("poissonRatio must be below 0.5.")
        top = allowable + (1 - 2 * mu if method == "clavarino" else 1 - mu) * pressure
        bottom = allowable - (1 + mu) * pressure
        rule = (
            "t = D/2·(√((S + (1 − 2μ)p)/(S − (1 + μ)p)) − 1)"
            if method == "clavarino"
            else "t = D/2·(√((S + (1 − μ)p)/(S − (1 + μ)p)) − 1)"
        )
    if bottom <= 0:
        raise num.InputRangeError(
            "The pressure is too high for this allowable stress: no wall thickness can carry it "
            "by this method (S must exceed p, or (1 + μ)·p for Clavarino and Birnie). Use a "
            "stronger material, a compound (shrink-fitted) cylinder or autofrettage."
        )
    ratio = math.sqrt(top / bottom)
    thickness = inner / 2 * (ratio - 1)
    thin = pressure * inner / (2 * allowable)
    outputs = {
        "wallThickness": out("length", thickness, "mm"),
        "outerDiameter": out("length", inner + 2 * thickness, "mm"),
        "radiusRatio": out("ratio", ratio, "1"),
        "thinWallThickness": out("length", thin, "mm"),
        "thicknessToDiameter": out("ratio", thickness / inner, "1"),
    }
    steps = [
        step("radiusRatio", "Ro/Ri = √(…)", "ratio", ratio, "1"),
        step("wallThickness", rule, "length", thickness, "mm"),
        step("outerDiameter", "Do = D + 2t", "length", inner + 2 * thickness, "mm"),
        step("thinWallThickness", "t = p·D/(2S) (thin wall, comparison)", "length", thin, "mm"),
    ]
    trace = (
        f"{method}: Ro/Ri = {ratio:.5g}, t = {shown('length', thickness, 'mm')} "
        f"(thin wall p·D/2S = {shown('length', thin, 'mm')})"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "pressure.thick-wall-cylinder-thickness.v1",
        "keywords": [
            "두께 계산",
            "필요 두께",
            "벽 두께",
            "후육 원통",
            "두꺼운 원통",
            "라메",
            "클라바리노",
            "버니",
            "유압 실린더 두께",
            "고압 용기",
            "wall thickness",
            "required thickness",
            "thick cylinder",
            "lame",
            "clavarino",
            "birnie",
            "hydraulic cylinder wall",
        ],
        "title": "두꺼운 벽 원통의 필요 두께 (라메·클라바리노·버니)",
        "titleEn": "Wall thickness of a thick cylinder under internal pressure (Lamé, Clavarino, Birnie)",
        "domain": "압력용기",
        "summary": "Wall thickness of a cylinder under internal pressure for an allowable tensile stress: Lamé's equation for brittle materials, Clavarino's for ductile materials with closed ends and Birnie's for ductile materials with open ends, with the outside diameter, the radius ratio and the thin-wall thickness p·D/(2S) for comparison.",
        "latex": r"t=\frac{D}{2}\left(\sqrt{\frac{S+p}{S-p}}-1\right),\quad t=\frac{D}{2}\left(\sqrt{\frac{S+(1-2\mu)p}{S-(1+\mu)p}}-1\right),\quad t=\frac{D}{2}\left(\sqrt{\frac{S+(1-\mu)p}{S-(1+\mu)p}}-1\right)",
        "sourceIds": source_ids("pressure.thick-wall-cylinder-thickness.v1"),
        "assumptions": [
            "method 'lame' is for brittle materials (cast iron, hard steel, cast aluminium), open or closed ends; it makes the bore tangential stress of the Lamé solution equal to S. 'clavarino' is for ductile materials (low-carbon steel, brass, bronze) with closed ends and 'birnie' for ductile materials with open ends; both need poissonRatio (the handbook uses 0.3 for steel, 0.26 for cast iron, 0.34 for aluminium and brass).",
            "innerDiameter is the bore D; internalPressure is the gauge pressure p; allowableStress S is the allowable tensile stress, which already contains the safety margin.",
            "The handbook treats a cylinder as thick when t/D is above 0.1; below that the thin-wall thickness p·D/(2S) (thinWallThickness) is enough.",
            "No thickness exists when the pressure reaches S (Lamé) or S/(1 + μ) (Clavarino, Birnie); the formula then stops with a message.",
            "Corrosion allowance, casting tolerance, ports and code rules (ASME, EN) are not included; check the stresses of the chosen wall with pressure.thick-wall-cylinder-stress.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "internalPressure": _gauge(),
            "innerDiameter": quantity("length", "m"),
            "allowableStress": quantity("stress", "Pa"),
            "method": choice(METHODS),
            "poissonRatio": quantity("ratio", "1", required=False),
        },
        "outputs": {
            "wallThickness": quantity("length", "m"),
            "outerDiameter": quantity("length", "m"),
            "radiusRatio": quantity("ratio", "1"),
            "thinWallThickness": quantity("length", "m"),
            "thicknessToDiameter": quantity("ratio", "1"),
        },
        "calculate": _thickness,
    }
)


# --- flywheel.annular-disc-stress.v1 -----------------------------------------------------


def _disc(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    outer = read(inputs, "outerDiameter", "length")
    inner = (
        0.0
        if inputs.get("innerDiameter") is None
        else read(inputs, "innerDiameter", "length", minimum="non-negative")
    )
    if inner >= outer:
        raise num.InputRangeError("innerDiameter must be smaller than outerDiameter.")
    omega = read(inputs, "rotationalSpeed", "angularSpeed")
    rho = read(inputs, "density", "density")
    nu = read(inputs, "poissonRatio", "ratio", minimum="non-negative")
    if nu >= 0.5:
        raise num.InputRangeError("poissonRatio must be below 0.5.")
    ri, ro = inner / 2, outer / 2
    k = rho * omega**2 * (3 + nu) / 8
    c = (1 + 3 * nu) / (3 + nu)

    def tangential(r: float) -> float:
        hole = 0.0 if ri == 0 else ri**2 * ro**2 / r**2
        return k * (ri**2 + ro**2 + hole - c * r**2)

    def radial(r: float) -> float:
        hole = 0.0 if ri == 0 else ri**2 * ro**2 / r**2
        return k * (ri**2 + ro**2 - hole - r**2)

    peak_t = tangential(ri)
    r_peak = math.sqrt(ri * ro)
    peak_r = radial(r_peak) if ri > 0 else radial(0.0)
    rim_t = tangential(ro)
    outputs: dict[str, Any] = {
        "maximumTangentialStress": out("stress", peak_t, "MPa"),
        "maximumShearStress": out("stress", peak_t / 2, "MPa"),
        "maximumRadialStress": out("stress", peak_r, "MPa"),
        "radiusOfMaximumRadialStress": out("length", r_peak, "mm"),
        "outerTangentialStress": out("stress", rim_t, "MPa"),
        "rimSpeed": out("speed", omega * ro, "m/s"),
    }
    steps = [
        step(
            "maximumTangentialStress",
            "σt = ρω²(3+ν)/8·(ri² + ro² + ri²ro²/r² − (1+3ν)/(3+ν)·r²) at r = ri",
            "stress",
            peak_t,
            "MPa",
        ),
        step("maximumShearStress", "τmax = (σt)max/2", "stress", peak_t / 2, "MPa"),
        step(
            "maximumRadialStress",
            "σr = ρω²(3+ν)/8·(ri² + ro² − ri²ro²/r² − r²) at r = √(ri·ro)",
            "stress",
            peak_r,
            "MPa",
        ),
        step("outerTangentialStress", "σt at r = ro", "stress", rim_t, "MPa"),
    ]
    trace = (
        f"(σt)max = {shown('stress', peak_t, 'MPa')} at the "
        f"{'bore' if ri > 0 else 'centre'}; (σr)max = {shown('stress', peak_r, 'MPa')} at "
        f"r = {shown('length', r_peak, 'mm')}"
    )
    if inputs.get("youngsModulus") is not None:
        growth = ro * rim_t / read(inputs, "youngsModulus", "stress")
        outputs["outerRadiusGrowth"] = out("length", growth, "mm")
        steps.append(step("outerRadiusGrowth", "Δro = ro·σt(ro)/E", "length", growth, "mm"))
    r = _radius_input(inputs, ri, ro)
    if r is not None:
        at_t, at_r = tangential(r), radial(r)
        outputs["tangentialStressAtRadius"] = out("stress", at_t, "MPa")
        outputs["radialStressAtRadius"] = out("stress", at_r, "MPa")
        steps.append(step("tangentialStressAtRadius", "σt(r)", "stress", at_t, "MPa"))
        steps.append(step("radialStressAtRadius", "σr(r)", "stress", at_r, "MPa"))
    if inputs.get("yieldStrength") is not None:
        factor = read(inputs, "yieldStrength", "stress") / peak_t
        outputs["yieldSafetyFactor"] = out("ratio", factor, "1")
        steps.append(step("yieldSafetyFactor", "n = Sy/(σt)max", "ratio", factor, "1"))
        trace += f"; n = {factor:.4g}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "flywheel.annular-disc-stress.v1",
        "keywords": [
            "회전 원판",
            "회전 링",
            "원심응력",
            "원주응력",
            "반경방향 응력",
            "중공 원판",
            "플라이휠 응력",
            "로터",
            "디스크 파열",
            "숫돌",
            "팬 디스크",
            "rotating disc",
            "rotating ring",
            "annular disc",
            "centrifugal stress",
            "flywheel stress",
            "rotor",
            "disk burst",
        ],
        "title": "회전 원판·링의 응력 (중공 원판, 원주·반경 방향)",
        "titleEn": "Stresses in a rotating ring or annular disc",
        "domain": "기계요소",
        "summary": "Tangential and radial stresses of a rotating disc of constant thickness, with or without a central hole: the maximum tangential stress at the bore, the maximum shear stress, the maximum radial stress and where it occurs, the rim stress, the growth of the outer radius and the stresses at any radius.",
        "latex": r"\sigma_t=\rho\omega^2\frac{3+\nu}{8}\left(r_i^2+r_o^2+\frac{r_i^2r_o^2}{r^2}-\frac{1+3\nu}{3+\nu}r^2\right),\quad \sigma_r=\rho\omega^2\frac{3+\nu}{8}\left(r_i^2+r_o^2-\frac{r_i^2r_o^2}{r^2}-r^2\right)",
        "sourceIds": source_ids("flywheel.annular-disc-stress.v1"),
        "assumptions": [
            "Disc or ring of constant axial thickness, thin compared with its diameter (outer radius at least 10 times the thickness), with the stresses constant through the thickness; elastic, uniform temperature.",
            "innerDiameter is the central hole; without it the disc is solid, and the largest stresses are at the centre, σt = σr = ρω²(3 + ν)·ro²/8.",
            "σt and σr are principal and both tensile, so the absolute maximum shear stress is (σt)max/2 at the bore, and the von Mises stress there equals (σt)max; yieldStrength (optional) gives n = Sy/(σt)max.",
            "The radial stress is zero at the bore and the rim and largest at r = √(ri·ro).",
            "youngsModulus (optional) gives the growth of the outer radius ro·σt(ro)/E. evaluationRadius (optional) gives σt and σr at a radius.",
            "Hubs, spokes and rims of another thickness, bolt holes, keyways and the press fit on the shaft are not covered; for a solid disc flywheel sized from its energy see flywheel.disc-dimensions.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "outerDiameter": quantity("length", "m"),
            "innerDiameter": quantity("length", "m", required=False),
            "rotationalSpeed": quantity("angularSpeed", "rad/s"),
            "density": quantity("density", "kg/m³"),
            "poissonRatio": quantity("ratio", "1"),
            "youngsModulus": quantity("stress", "Pa", required=False),
            "evaluationRadius": quantity("length", "m", required=False),
            "yieldStrength": quantity("stress", "Pa", required=False),
        },
        "outputs": {
            "maximumTangentialStress": quantity("stress", "Pa"),
            "maximumShearStress": quantity("stress", "Pa"),
            "maximumRadialStress": quantity("stress", "Pa"),
            "radiusOfMaximumRadialStress": quantity("length", "m"),
            "outerTangentialStress": quantity("stress", "Pa"),
            "rimSpeed": quantity("speed", "m/s"),
            "outerRadiusGrowth": quantity("length", "m", required=False),
            "tangentialStressAtRadius": quantity("stress", "Pa", required=False),
            "radialStressAtRadius": quantity("stress", "Pa", required=False),
            "yieldSafetyFactor": quantity("ratio", "1", required=False),
        },
        "calculate": _disc,
    }
)
