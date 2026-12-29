"""Basic stresses: bending stress from a moment, thin-walled vessel membrane stresses and the
theoretical holding force of vacuum suction cups."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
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
)
from .helpers import positive, pressure_qv, qv, register_formula

STANDARD_GRAVITY = 9.80665  # m/s²


def _pressure(reference: str, **options: Any) -> dict[str, Any]:
    return {**quantity("pressure", "Pa", **options), "pressureReference": reference}


def _yield_check(inputs: dict[str, Any], stress: float, outputs: dict[str, Any], steps: list):
    """Yield safety factor Sy/σ when a yield strength is given."""
    if inputs.get("yieldStrength") is None:
        return
    sy = read(inputs, "yieldStrength", "stress")
    factor = math.inf if stress == 0 else sy / stress
    outputs["yieldSafetyFactor"] = out("ratio", factor, "1")
    steps.append(step("yieldSafetyFactor", "n = Sy / σ", "ratio", factor, "1"))


# --- beam.bending-stress.v1 ---------------------------------------------------------------


def _bending_stress(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    moment = abs(read(inputs, "bendingMoment", "torque", minimum="any"))
    modulus = read(inputs, "sectionModulus", "sectionModulus")
    stress = moment / modulus
    outputs = {"bendingStress": out("stress", stress, "MPa")}
    steps = [step("bendingStress", "σ = M / Z", "stress", stress, "MPa")]
    _yield_check(inputs, stress, outputs, steps)
    trace = (
        f"σ = {shown('torque', moment, 'N·m')} / {shown('sectionModulus', modulus, 'mm³')}"
        f" = {shown('stress', stress, 'MPa')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "beam.bending-stress.v1",
        "keywords": [
            "굽힘응력",
            "휨응력",
            "굽힘 응력",
            "보 응력",
            "단면계수",
            "안전율",
            "bending stress",
            "flexure",
            "section modulus",
            "M/Z",
        ],
        "title": "굽힘응력: 굽힘 모멘트와 단면계수 (σ = M/Z)",
        "titleEn": "Bending stress from bending moment and section modulus",
        "domain": "보",
        "summary": "Maximum normal stress at the outer fibre of a beam from the bending moment and the elastic section modulus, with the yield safety factor when a yield strength is given.",
        "latex": r"\sigma=\frac{M}{Z}=\frac{Mc}{I},\quad n=\frac{S_y}{\sigma}",
        "sourceIds": source_ids("beam.bending-stress.v1"),
        "assumptions": [
            "Linear elastic, straight beam in pure bending about a principal axis; the stress is the outer-fibre value M·c/I = M/Z.",
            "Take the bending moment from the beam case (maximumBendingMoment) and the section modulus about the same axis (sectionModulus, or sectionModulusWeak for the weak axis).",
            "Shear stress, axial load, stress concentrations at holes or notches and buckling of thin flanges are not included.",
            "yieldStrength is optional; with it, yieldSafetyFactor = Sy/σ. Choose the required factor for the application separately.",
        ],
        "contract": contract(),
        "inputs": {
            "bendingMoment": quantity("torque", "N·m"),
            "sectionModulus": quantity("sectionModulus", "m³(section)"),
            "yieldStrength": quantity("stress", "Pa", required=False),
        },
        "outputs": {
            "bendingStress": quantity("stress", "Pa"),
            "yieldSafetyFactor": quantity(
                "ratio", "1", required=False, numericDomain="finiteOrInfinity"
            ),
        },
        "calculate": _bending_stress,
    }
)


# --- pressure.thin-wall-stress.v1 ---------------------------------------------------------

THIN_WALL_RATIO = 10  # r/t at or above which the thin-wall result is used without a warning


def _thin_wall(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    pressure = pressure_qv(inputs, "internalPressure", "gauge")
    if pressure <= 0:
        raise num.InputRangeError("internalPressure must be above 0 (gauge).")
    thickness = read(inputs, "wallThickness", "length")
    from_inner = inputs.get("innerDiameter") is not None
    if from_inner == (inputs.get("meanDiameter") is not None):
        raise num.InputRangeError("Give exactly one of meanDiameter or innerDiameter.")
    if from_inner:
        diameter = read(inputs, "innerDiameter", "length") + thickness
    else:
        diameter = read(inputs, "meanDiameter", "length")
    radius = diameter / 2
    if thickness >= radius:
        raise num.InputRangeError("wallThickness must be less than half of meanDiameter.")
    shape = (
        "cylinder"
        if inputs.get("shape") is None
        else read_choice(inputs, "shape", ["cylinder", "sphere"])
    )
    membrane = pressure * radius / (2 * thickness)
    ratio = radius / thickness
    steps = []
    if shape == "cylinder":
        hoop = pressure * radius / thickness
        outputs = {
            "hoopStress": out("stress", hoop, "MPa"),
            "axialStress": out("stress", membrane, "MPa"),
        }
        steps += [
            step("hoopStress", "σθ = p·r / t", "stress", hoop, "MPa"),
            step("axialStress", "σz = p·r / (2t)", "stress", membrane, "MPa"),
        ]
        governing = hoop
    else:
        outputs = {"sphereStress": out("stress", membrane, "MPa")}
        steps.append(step("sphereStress", "σ = p·r / (2t)", "stress", membrane, "MPa"))
        governing = membrane
    outputs["radiusToThickness"] = out("ratio", ratio, "1")
    if from_inner:
        outputs["meanDiameterUsed"] = out("length", diameter, "mm")
        steps.insert(0, step("meanDiameterUsed", "D = Di + t", "length", diameter, "mm"))
    _yield_check(inputs, governing, outputs, steps)
    # Only the expressions of the chosen shape: a sphere's trace must not show the cylinder's
    # hoop term p·r/t, which is twice the sphere stress.
    if shape == "cylinder":
        trace = f"r/t = {ratio:.4g}; p·r/t = {shown('stress', pressure * ratio, 'MPa')}"
    else:
        trace = f"r/t = {ratio:.4g}; σ = p·r/(2t) = {shown('stress', membrane, 'MPa')}"
    if from_inner:
        trace = f"D = Di + t = {shown('length', diameter, 'mm')}; " + trace
    if ratio < THIN_WALL_RATIO:
        trace += " (r/t < 10: thick wall, result is approximate)"
    evaluation = result(outputs, steps, trace)
    evaluation["latex"] = _THIN_WALL_LATEX[shape]
    return evaluation


_THIN_WALL_LATEX = {
    "cylinder": r"\sigma_\theta=\frac{pr}{t}=\frac{pD}{2t},\quad \sigma_z=\frac{pr}{2t}=\frac{pD}{4t}",
    "sphere": r"\sigma=\frac{pr}{2t}=\frac{pD}{4t}",
}
"""The equations of each shape, shown for an evaluation instead of the formula's full LaTeX."""


register_formula(
    {
        "id": "pressure.thin-wall-stress.v1",
        "keywords": [
            "얇은 원통",
            "원주응력",
            "후프응력",
            "축방향 응력",
            "길이방향 응력",
            "압력용기",
            "배관 응력",
            "구형 용기",
            "내압",
            "hoop stress",
            "thin-walled",
            "pressure vessel",
            "pipe",
            "Barlow",
            "pD/2t",
        ],
        "title": "얇은 벽 압력용기 응력: 원통 원주·축방향, 구 (pD/2t)",
        "titleEn": "Thin-walled pressure vessel stresses: cylinder hoop and axial, sphere",
        "domain": "압력용기",
        "summary": "Membrane stresses in a thin-walled closed cylinder (hoop p·r/t, axial p·r/2t) or sphere (p·r/2t) under internal pressure, with the yield safety factor on the larger stress when a yield strength is given.",
        "latex": r"\sigma_\theta=\frac{pr}{t}=\frac{pD}{2t},\quad \sigma_z=\frac{pr}{2t}=\frac{pD}{4t},\quad \sigma_{\mathrm{sphere}}=\frac{pr}{2t}",
        "sourceIds": source_ids("pressure.thin-wall-stress.v1"),
        "assumptions": [
            "Thin wall: the radius is large against the thickness (r/t of 10 or more), so the stress is uniform through the wall and the radial stress is neglected. radiusToThickness is given so this can be checked; below 10 use a thick-wall (Lamé) analysis.",
            "meanDiameter is the diameter to the middle of the wall; using the inside diameter gives a slightly lower stress.",
            "Give exactly one of meanDiameter or innerDiameter; from the inner diameter the mean diameter is Di + t, returned as meanDiameterUsed.",
            "internalPressure is the gauge pressure, the difference across the wall with atmosphere outside. External pressure and buckling are not covered.",
            "The axial stress assumes closed ends carrying the pressure; an open-ended pipe has no pressure axial stress.",
            "This is a membrane estimate, not a code calculation: joint efficiency, corrosion allowance and the ASME or EN design rules are not applied (see pressure.asme-2025-cylindrical-hoop-term.v1).",
        ],
        "contract": contract(),
        "inputs": {
            "internalPressure": _pressure("gauge"),
            "meanDiameter": quantity("length", "m", required=False),
            "innerDiameter": quantity("length", "m", required=False),
            "wallThickness": quantity("length", "m"),
            "shape": choice(
                ["cylinder", "sphere"],
                required=False,
                default={"kind": "literal", "value": "cylinder"},
            ),
            "yieldStrength": quantity("stress", "Pa", required=False),
        },
        "outputs": {
            "hoopStress": quantity("stress", "Pa", required=False),
            "axialStress": quantity("stress", "Pa", required=False),
            "sphereStress": quantity("stress", "Pa", required=False),
            "radiusToThickness": quantity("ratio", "1"),
            "meanDiameterUsed": quantity("length", "m", required=False),
            "yieldSafetyFactor": quantity("ratio", "1", required=False),
        },
        "calculate": _thin_wall,
    }
)


# --- vacuum.suction-cup-holding-force.v1 --------------------------------------------------


def _suction_cup(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    diameter = read(inputs, "cupDiameter", "length")
    pressure = positive(
        pressure_qv(inputs, "vacuumPressureDifference", "differential"), "vacuumPressureDifference"
    )
    count = read_optional(inputs, "cupCount", "count", 1)
    if not num.is_safe_integer(count) or count < 1:
        raise num.InputRangeError("cupCount must be a whole number of at least 1.")
    area = math.pi * diameter**2 / 4
    force = pressure * area * count
    outputs = {
        "effectiveArea": out("area", area, "mm²"),
        "theoreticalHoldingForce": out("force", force, "N"),
    }
    steps = [
        step("effectiveArea", "A = π·d² / 4", "area", area, "mm²"),
        step("theoreticalHoldingForce", "F = Δp·A·n", "force", force, "N"),
    ]
    safety = 1.0
    if inputs.get("safetyFactor") is not None:
        safety = qv(inputs, "safetyFactor", "ratio")
        if safety < 1:
            raise num.InputRangeError("safetyFactor must be at least 1.")
        allowed = force / safety
        outputs["allowableHoldingForce"] = out("force", allowed, "N")
        steps.append(step("allowableHoldingForce", "F / S", "force", allowed, "N"))
    liftable = force / (STANDARD_GRAVITY * safety)
    outputs["liftableMass"] = out("mass", liftable, "kg")
    steps.append(step("liftableMass", "m = F / (g·S)", "mass", liftable, "kg"))
    trace = (
        f"F = {shown('pressure', pressure, 'kPa')} × {shown('area', area, 'mm²')} × {count:g}"
        f" = {shown('force', force, 'N')}; m = F/(9.80665 m/s² × {safety:g})"
        f" = {shown('mass', liftable, 'kg')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "vacuum.suction-cup-holding-force.v1",
        "keywords": [
            "진공 패드",
            "흡착 패드",
            "흡착력",
            "진공 흡착력",
            "석션컵",
            "흡반",
            "suction cup",
            "vacuum pad",
            "holding force",
            "suction force",
            "들 수 있는 질량",
            "흡착 가능 중량",
            "liftable mass",
            "payload",
        ],
        "title": "진공 패드 이론 흡착력 (F = Δp·A)",
        "titleEn": "Theoretical holding force of vacuum suction cups",
        "domain": "진공",
        "summary": "Theoretical holding force of one or more suction cups from the cup diameter and the vacuum (pressure difference to ambient), with the allowable force after a safety factor and the mass the cups can lift, F/(g·S).",
        "latex": r"F=\Delta p\,A\,n,\quad A=\frac{\pi d^2}{4},\quad F_{\mathrm{allow}}=\frac{F}{S},\quad m=\frac{F}{gS}",
        "sourceIds": source_ids("vacuum.suction-cup-holding-force.v1"),
        "assumptions": [
            "vacuumPressureDifference is the difference between ambient and the pressure under the cup, as a positive differential pressure: -60 kPa(g) of vacuum is 60 kPa(d).",
            "cupDiameter gives the effective area π·d²/4; the effective area of a real cup under vacuum differs from its nominal diameter, so use the manufacturer's effective diameter where it is given.",
            "The force is for a pull normal to the surface on a smooth, sealed workpiece. Shear, peeling, porous or rough surfaces and leakage lower it; size the cups for the required holding force from vacuum.required-holding-force.v1.",
            "safetyFactor is optional; Schmalz uses at least 1.5 for smooth, dense workpieces and 2 or more for critical, porous, rough or oiled ones.",
            "liftableMass = F/(g·S) is the mass the cups can hold in a static vertical lift with the pull normal to the cups, g = 9.80665 m/s²; without safetyFactor it is the theoretical F/g with no margin. Acceleration of the move and a horizontal (shear) pull need vacuum.required-holding-force.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "cupDiameter": quantity("length", "m"),
            "vacuumPressureDifference": _pressure("differential"),
            "cupCount": optional_quantity("count", "1", 1),
            "safetyFactor": quantity("ratio", "1", required=False),
        },
        "outputs": {
            "effectiveArea": quantity("area", "m²"),
            "theoreticalHoldingForce": quantity("force", "N"),
            "allowableHoldingForce": quantity("force", "N", required=False),
            "liftableMass": quantity("mass", "kg"),
        },
        "calculate": _suction_cup,
    }
)
