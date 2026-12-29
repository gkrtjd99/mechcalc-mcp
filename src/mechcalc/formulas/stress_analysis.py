"""Stress at a point and the static failure check, after Shigley: plane-stress principal
stresses (Mohr's circle), safety factors by the static failure theories, transverse shear in
beams (VQ/Ib) and Hertz contact stresses of spheres and cylinders."""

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
from .helpers import register_formula

DEG = math.pi / 180


def source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _safety() -> dict[str, Any]:
    """A safety factor output: infinite when the stress is zero."""
    return quantity("ratio", "1", required=False, numericDomain="finiteOrInfinity")


def _ratio(strength: float, stress: float) -> float:
    return math.inf if stress <= 0 else strength / stress


def _signed(inputs: dict[str, Any], name: str, kind: str = "stress") -> float:
    return 0.0 if inputs.get(name) is None else read(inputs, name, kind, minimum="any")


def _plane_principal(sx: float, sy: float, txy: float) -> tuple[float, float, float, float]:
    """(σA, σB, R, φp): in-plane principal stresses σA ≥ σB, the circle radius and the angle
    (rad, counterclockwise from x) to the σA direction, in (−90°, 90°]."""
    centre = (sx + sy) / 2
    radius = math.hypot((sx - sy) / 2, txy)
    angle = 0.5 * math.atan2(txy, (sx - sy) / 2) if radius > 0 else 0.0
    if angle <= -math.pi / 2:
        angle += math.pi
    return centre + radius, centre - radius, radius, angle


def _von_mises(s1: float, s2: float, s3: float) -> float:
    return math.sqrt(((s1 - s2) ** 2 + (s2 - s3) ** 2 + (s3 - s1) ** 2) / 2)


def _plane_inputs(inputs: dict[str, Any]) -> tuple[float, float, float]:
    names = ("normalStressX", "normalStressY", "shearStressXY")
    if all(inputs.get(n) is None for n in names):
        raise num.InputRangeError(
            "Give the stresses at the point: normalStressX, normalStressY and shearStressXY "
            "(a component left out is zero)."
        )
    return tuple(_signed(inputs, n) for n in names)  # type: ignore[return-value]


# --- structure.principal-stresses.v1 -----------------------------------------------------


def _principal(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    sx, sy, txy = _plane_inputs(inputs)
    sa, sb, radius, phi_p = _plane_principal(sx, sy, txy)
    s1, s2, s3 = sorted((sa, sb, 0.0), reverse=True)
    tau_abs = (s1 - s3) / 2
    phi_s = phi_p + math.pi / 4
    if phi_s > math.pi / 2:
        phi_s -= math.pi
    von_mises = _von_mises(sa, sb, 0.0)
    outputs: dict[str, Any] = {
        "principalStressA": out("stress", sa, "MPa"),
        "principalStressB": out("stress", sb, "MPa"),
        "principalStress1": out("stress", s1, "MPa"),
        "principalStress2": out("stress", s2, "MPa"),
        "principalStress3": out("stress", s3, "MPa"),
        "maximumInPlaneShearStress": out("stress", radius, "MPa"),
        "absoluteMaximumShearStress": out("stress", tau_abs, "MPa"),
        "averageNormalStress": out("stress", (sx + sy) / 2, "MPa"),
        "principalAngle": out("angle", phi_p, "°"),
        "maximumShearAngle": out("angle", phi_s, "°"),
        "vonMisesStress": out("stress", von_mises, "MPa"),
    }
    steps = [
        step(
            "maximumInPlaneShearStress",
            "τ12 = √(((σx − σy)/2)² + τxy²)",
            "stress",
            radius,
            "MPa",
        ),
        step("principalStressA", "σA = (σx + σy)/2 + τ12", "stress", sa, "MPa"),
        step("principalStressB", "σB = (σx + σy)/2 − τ12", "stress", sb, "MPa"),
        step("principalAngle", "φp = ½·atan2(2τxy, σx − σy)", "angle", phi_p, "°"),
        step("maximumShearAngle", "φs = φp + 45°", "angle", phi_s, "°"),
        step(
            "absoluteMaximumShearStress",
            "τmax = (σ1 − σ3)/2 with σ3 = 0 out of plane",
            "stress",
            tau_abs,
            "MPa",
        ),
        step("vonMisesStress", "σ' = √(σA² − σAσB + σB²)", "stress", von_mises, "MPa"),
    ]
    trace = (
        f"σA, σB = {shown('stress', sa, 'MPa')}, {shown('stress', sb, 'MPa')}; "
        f"τ12 = {shown('stress', radius, 'MPa')}; φp = {shown('angle', phi_p, '°')}; "
        f"τmax = {shown('stress', tau_abs, 'MPa')}"
    )
    if inputs.get("rotationAngle") is not None:
        phi = read(inputs, "rotationAngle", "angle", minimum="any")
        c, s = math.cos(2 * phi), math.sin(2 * phi)
        mean, half = (sx + sy) / 2, (sx - sy) / 2
        sxr = mean + half * c + txy * s
        syr = mean - half * c - txy * s
        txyr = -half * s + txy * c
        outputs |= {
            "rotatedNormalStressX": out("stress", sxr, "MPa"),
            "rotatedNormalStressY": out("stress", syr, "MPa"),
            "rotatedShearStress": out("stress", txyr, "MPa"),
        }
        steps += [
            step(
                "rotatedNormalStressX",
                "σx' = (σx+σy)/2 + (σx−σy)/2·cos2φ + τxy·sin2φ",
                "stress",
                sxr,
                "MPa",
            ),
            step(
                "rotatedNormalStressY",
                "σy' = (σx+σy)/2 − (σx−σy)/2·cos2φ − τxy·sin2φ",
                "stress",
                syr,
                "MPa",
            ),
            step(
                "rotatedShearStress",
                "τx'y' = −(σx−σy)/2·sin2φ + τxy·cos2φ",
                "stress",
                txyr,
                "MPa",
            ),
        ]
        trace += f"; at φ = {shown('angle', phi, '°')}: σx' = {shown('stress', sxr, 'MPa')}"
    return result(outputs, steps, trace)


_STRESS_INPUTS = {
    "normalStressX": quantity("stress", "Pa", required=False),
    "normalStressY": quantity("stress", "Pa", required=False),
    "shearStressXY": quantity("stress", "Pa", required=False),
}

register_formula(
    {
        "id": "structure.principal-stresses.v1",
        "keywords": [
            "주응력",
            "최대 전단응력",
            "모어 원",
            "모어원",
            "평면응력",
            "응력 변환",
            "주응력 방향",
            "주응력각",
            "절대 최대 전단응력",
            "principal stress",
            "mohr's circle",
            "mohr circle",
            "plane stress",
            "stress transformation",
            "maximum shear stress",
            "principal angle",
        ],
        "title": "평면응력 주응력·최대 전단응력 (모어 원)",
        "titleEn": "Plane-stress principal stresses and maximum shear stress (Mohr's circle)",
        "domain": "구조",
        "summary": "Principal stresses, their direction, the maximum in-plane and the absolute maximum shear stress, and the von Mises stress of a plane stress state σx, σy, τxy, with the stresses on an element rotated by a given angle.",
        "latex": r"\sigma_{A,B}=\frac{\sigma_x+\sigma_y}{2}\pm\sqrt{\left(\frac{\sigma_x-\sigma_y}{2}\right)^2+\tau_{xy}^2},\quad \tan 2\phi_p=\frac{2\tau_{xy}}{\sigma_x-\sigma_y},\quad \tau_{\max}=\frac{\sigma_1-\sigma_3}{2}",
        "sourceIds": source_ids("structure.principal-stresses.v1"),
        "assumptions": [
            "Plane stress: σz = τxz = τyz = 0. Tension is positive. τxy is positive when it acts in +y on the +x face (counterclockwise on the x face); a shear drawn clockwise on the x face in a Mohr's circle sketch is negative here. A component left out is zero.",
            "principalStressA ≥ principalStressB are the two in-plane principal stresses; principalStress1 ≥ principalStress2 ≥ principalStress3 order them with the zero out-of-plane principal stress.",
            "principalAngle φp is the angle from the x axis to the direction of principalStressA, counterclockwise positive, between −90° and 90°. The faces of the maximum in-plane shear lie at φp ± 45° (maximumShearAngle = φp + 45°, brought into the same range) and carry the average normal stress (σx + σy)/2.",
            "maximumInPlaneShearStress is τ12 = (σA − σB)/2; when σA and σB have the same sign the absolute maximum shear stress (σ1 − σ3)/2 is larger and is the one to use with a failure theory.",
            "rotationAngle (optional) rotates the element counterclockwise by φ and gives σx', σy' and τx'y' on the rotated faces.",
            "The safety factor against yield or fracture is given by structure.static-failure-safety.v1.",
        ],
        "contract": contract(),
        "inputs": {
            **_STRESS_INPUTS,
            "rotationAngle": quantity("angle", "rad", required=False),
        },
        "outputs": {
            "principalStressA": quantity("stress", "Pa"),
            "principalStressB": quantity("stress", "Pa"),
            "principalStress1": quantity("stress", "Pa"),
            "principalStress2": quantity("stress", "Pa"),
            "principalStress3": quantity("stress", "Pa"),
            "maximumInPlaneShearStress": quantity("stress", "Pa"),
            "absoluteMaximumShearStress": quantity("stress", "Pa"),
            "averageNormalStress": quantity("stress", "Pa"),
            "principalAngle": quantity("angle", "rad"),
            "maximumShearAngle": quantity("angle", "rad"),
            "vonMisesStress": quantity("stress", "Pa"),
            "rotatedNormalStressX": quantity("stress", "Pa", required=False),
            "rotatedNormalStressY": quantity("stress", "Pa", required=False),
            "rotatedShearStress": quantity("stress", "Pa", required=False),
        },
        "calculate": _principal,
    }
)


# --- structure.static-failure-safety.v1 --------------------------------------------------

PRINCIPAL_NAMES = ("principalStress1", "principalStress2", "principalStress3")


def _stress_state(inputs: dict[str, Any]) -> tuple[list[float], tuple[float, float] | None, str]:
    """(σ1 ≥ σ2 ≥ σ3, (σA, σB) for plane stress or None, how the state was given)."""
    plane = any(inputs.get(n) is not None for n in _STRESS_INPUTS)
    principal = any(inputs.get(n) is not None for n in PRINCIPAL_NAMES)
    if plane and principal:
        raise num.InputRangeError(
            "Give the stresses as normalStressX, normalStressY, shearStressXY or as "
            "principalStress1, principalStress2, principalStress3, not both."
        )
    if not plane and not principal:
        raise num.InputRangeError(
            "Give the stresses: normalStressX, normalStressY and shearStressXY (plane stress), "
            "or the principal stresses principalStress1 to principalStress3."
        )
    if plane:
        sa, sb, _, _ = _plane_principal(*_plane_inputs(inputs))
        return sorted((sa, sb, 0.0), reverse=True), (sa, sb), "plane"
    values = sorted((_signed(inputs, n) for n in PRINCIPAL_NAMES), reverse=True)
    scale = max(abs(v) for v in values) or 1.0
    zero = next((i for i in (1, 0, 2) if abs(values[i]) <= 1e-12 * scale), None)
    if zero is None:
        return values, None, "principal"
    rest = [v for i, v in enumerate(values) if i != zero]
    return values, (rest[0], rest[1]), "principal"


def _strength(inputs: dict[str, Any], name: str) -> float | None:
    return None if inputs.get(name) is None else read(inputs, name, "stress")


def _modified_mohr(sa: float, sb: float, sut: float, suc: float) -> tuple[float, str]:
    if sb >= 0:
        return _ratio(sut, sa), "n = Sut/σA (σA ≥ σB ≥ 0)"
    if sa <= 0:
        return _ratio(suc, -sb), "n = −Suc/σB (0 ≥ σA ≥ σB)"
    if -sb / sa <= 1:
        return sut / sa, "n = Sut/σA (σA ≥ 0 ≥ σB, |σB/σA| ≤ 1)"
    inverse = (suc - sut) * sa / (suc * sut) - sb / suc
    return 1 / inverse, "1/n = (Suc − Sut)σA/(Suc·Sut) − σB/Suc (|σB/σA| > 1)"


def _failure(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    (s1, s2, s3), plane, _form = _stress_state(inputs)
    sy = _strength(inputs, "yieldStrength")
    syc = _strength(inputs, "compressiveYieldStrength")
    sut = _strength(inputs, "ultimateTensileStrength")
    suc = _strength(inputs, "ultimateCompressiveStrength")
    if syc is not None and sy is None:
        raise num.InputRangeError("compressiveYieldStrength goes with yieldStrength (Syt).")
    if (sut is None) != (suc is None):
        raise num.InputRangeError(
            "The brittle criteria need both ultimateTensileStrength and "
            "ultimateCompressiveStrength (as positive values)."
        )
    if sy is None and sut is None:
        raise num.InputRangeError(
            "Give yieldStrength for a ductile material (and compressiveYieldStrength when it "
            "differs), or ultimateTensileStrength and ultimateCompressiveStrength for a brittle one."
        )
    if sut is not None and plane is None:
        raise num.InputRangeError(
            "The brittle Coulomb-Mohr and modified Mohr criteria of the source are for plane "
            "stress: one principal stress must be zero."
        )
    von_mises = _von_mises(s1, s2, s3)
    tau = (s1 - s3) / 2
    outputs: dict[str, Any] = {
        "principalStress1": out("stress", s1, "MPa"),
        "principalStress2": out("stress", s2, "MPa"),
        "principalStress3": out("stress", s3, "MPa"),
        "vonMisesStress": out("stress", von_mises, "MPa"),
        "maximumShearStress": out("stress", tau, "MPa"),
    }
    steps = [
        step(
            "vonMisesStress",
            "σ' = √(((σ1−σ2)² + (σ2−σ3)² + (σ3−σ1)²)/2)",
            "stress",
            von_mises,
            "MPa",
        ),
        step("maximumShearStress", "τmax = (σ1 − σ3)/2", "stress", tau, "MPa"),
    ]
    parts = [
        f"σ1, σ2, σ3 = {shown('stress', s1, 'MPa')}, {shown('stress', s2, 'MPa')}, "
        f"{shown('stress', s3, 'MPa')}; σ' = {shown('stress', von_mises, 'MPa')}"
    ]
    if sy is not None:
        n_de = _ratio(sy, von_mises)
        n_mss = _ratio(sy, s1 - s3)
        outputs |= {
            "distortionEnergySafetyFactor": out("ratio", n_de, "1"),
            "maximumShearSafetyFactor": out("ratio", n_mss, "1"),
            "shearYieldStrength": out("stress", sy / math.sqrt(3), "MPa"),
        }
        steps += [
            step("distortionEnergySafetyFactor", "n = Sy/σ'", "ratio", n_de, "1"),
            step("maximumShearSafetyFactor", "n = Sy/(σ1 − σ3)", "ratio", n_mss, "1"),
            step(
                "shearYieldStrength", "Ssy = Sy/√3 = 0.577·Sy", "stress", sy / math.sqrt(3), "MPa"
            ),
        ]
        parts.append(f"DE n = {n_de:.4g}, MSS n = {n_mss:.4g}")
        if syc is not None:
            demand = s1 / sy - s3 / syc
            n_cm = math.inf if demand <= 0 else 1 / demand
            ssy_cm = sy * syc / (sy + syc)
            outputs |= {
                "coulombMohrSafetyFactor": out("ratio", n_cm, "1"),
                "coulombMohrShearYieldStrength": out("stress", ssy_cm, "MPa"),
            }
            steps += [
                step("coulombMohrSafetyFactor", "1/n = σ1/Syt − σ3/Syc", "ratio", n_cm, "1"),
                step(
                    "coulombMohrShearYieldStrength",
                    "Ssy = Syt·Syc/(Syt + Syc)",
                    "stress",
                    ssy_cm,
                    "MPa",
                ),
            ]
            parts.append(f"Coulomb-Mohr n = {n_cm:.4g}")
    if sut is not None and suc is not None and plane is not None:
        sa, sb = plane
        demand = max(sa, 0.0) / sut - min(sb, 0.0) / suc
        n_bcm = math.inf if demand <= 0 else 1 / demand
        n_mm, rule = _modified_mohr(sa, sb, sut, suc)
        outputs |= {
            "brittleCoulombMohrSafetyFactor": out("ratio", n_bcm, "1"),
            "modifiedMohrSafetyFactor": out("ratio", n_mm, "1"),
        }
        steps += [
            step(
                "brittleCoulombMohrSafetyFactor",
                "1/n = σA/Sut − σB/Suc (σA ≥ σB, positive parts in tension)",
                "ratio",
                n_bcm,
                "1",
            ),
            step("modifiedMohrSafetyFactor", rule, "ratio", n_mm, "1"),
        ]
        parts.append(f"BCM n = {n_bcm:.4g}, MM n = {n_mm:.4g}")
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "structure.static-failure-safety.v1",
        "keywords": [
            "안전율",
            "정적 파손",
            "파손 이론",
            "폰미세스",
            "등가응력",
            "최대 전단응력설",
            "트레스카",
            "변형에너지설",
            "쿨롱 모어",
            "수정 모어",
            "취성 재료",
            "주철",
            "factor of safety",
            "failure theory",
            "von mises",
            "distortion energy",
            "tresca",
            "maximum shear stress theory",
            "coulomb-mohr",
            "modified mohr",
            "brittle",
            "cast iron",
        ],
        "title": "정적 파손 안전율 (최대전단·폰미세스·쿨롱-모어·수정 모어)",
        "titleEn": "Static failure safety factor: maximum shear, distortion energy, Coulomb-Mohr, modified Mohr",
        "domain": "구조",
        "summary": "Safety factor of a stress state under static load by the maximum-shear-stress and distortion-energy (von Mises) theories for ductile materials, the ductile Coulomb–Mohr theory when the compressive yield strength differs, and the brittle Coulomb–Mohr and modified Mohr theories for brittle materials, from σx, σy, τxy or from the principal stresses.",
        "latex": r"n_{MSS}=\frac{S_y}{\sigma_1-\sigma_3},\quad n_{DE}=\frac{S_y}{\sigma'},\quad \frac{\sigma_1}{S_{yt}}-\frac{\sigma_3}{S_{yc}}=\frac{1}{n},\quad \frac{(S_{uc}-S_{ut})\sigma_A}{S_{uc}S_{ut}}-\frac{\sigma_B}{S_{uc}}=\frac{1}{n}",
        "sourceIds": source_ids("structure.static-failure-safety.v1"),
        "assumptions": [
            "Give the stress state as normalStressX, normalStressY, shearStressXY (plane stress, a component left out is zero) or as principalStress1, principalStress2, principalStress3 in any order (one left out is zero). Tension is positive; the principal stresses are reported ordered σ1 ≥ σ2 ≥ σ3.",
            "Ductile materials (true strain at fracture above about 0.05): give yieldStrength. The distortion-energy factor Sy/σ' is the one the source recommends; the maximum-shear-stress factor Sy/(σ1 − σ3) is more conservative. shearYieldStrength is Ssy = 0.577·Sy.",
            "When the compressive yield strength differs from the tensile one, give compressiveYieldStrength too for the ductile Coulomb–Mohr factor, 1/n = σ1/Syt − σ3/Syc, with Ssy = Syt·Syc/(Syt + Syc).",
            "Brittle materials (cast iron and the like): give ultimateTensileStrength and ultimateCompressiveStrength as positive values. The brittle Coulomb–Mohr factor is conservative; the modified Mohr factor fits test data better. As in the source they are for plane stress only, with σA ≥ σB the two non-zero principal stresses.",
            "The stresses are those at the critical point, with any stress concentration already applied (for brittle materials under static load the source applies it; for ductile materials it usually does not). Fatigue is not covered.",
            "A safety factor is infinite when the criterion's stress is zero or the state cannot fail by it (for example equal triaxial tension under distortion energy).",
        ],
        "contract": contract(),
        "inputs": {
            **_STRESS_INPUTS,
            "principalStress1": quantity("stress", "Pa", required=False),
            "principalStress2": quantity("stress", "Pa", required=False),
            "principalStress3": quantity("stress", "Pa", required=False),
            "yieldStrength": quantity("stress", "Pa", required=False),
            "compressiveYieldStrength": quantity("stress", "Pa", required=False),
            "ultimateTensileStrength": quantity("stress", "Pa", required=False),
            "ultimateCompressiveStrength": quantity("stress", "Pa", required=False),
        },
        "outputs": {
            "principalStress1": quantity("stress", "Pa"),
            "principalStress2": quantity("stress", "Pa"),
            "principalStress3": quantity("stress", "Pa"),
            "vonMisesStress": quantity("stress", "Pa"),
            "maximumShearStress": quantity("stress", "Pa"),
            "distortionEnergySafetyFactor": _safety(),
            "maximumShearSafetyFactor": _safety(),
            "shearYieldStrength": quantity("stress", "Pa", required=False),
            "coulombMohrSafetyFactor": _safety(),
            "coulombMohrShearYieldStrength": quantity("stress", "Pa", required=False),
            "brittleCoulombMohrSafetyFactor": _safety(),
            "modifiedMohrSafetyFactor": _safety(),
        },
        "calculate": _failure,
    }
)


# --- beam.transverse-shear-stress.v1 -----------------------------------------------------

SECTIONS = ["rectangle", "solid-round", "thin-wall-tube", "i-beam-web", "general"]

_SECTION_INPUTS = {
    "rectangle": ("width", "height"),
    "solid-round": ("diameter",),
    "thin-wall-tube": ("outerDiameter", "wallThickness"),
    "i-beam-web": ("webArea", "webThickness", "webHeight"),
    "general": ("firstMomentOfArea", "secondMoment", "widthAtLevel"),
}


def _transverse_shear(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    shear = abs(read(inputs, "shearForce", "force", minimum="any"))
    section = read_choice(inputs, "section", SECTIONS)
    allowed = set(_SECTION_INPUTS[section])
    stray = [
        n
        for names in _SECTION_INPUTS.values()
        for n in names
        if n not in allowed and inputs.get(n) is not None
    ]
    if stray:
        raise num.InputRangeError(
            f"{', '.join(dict.fromkeys(stray))} is not used with section '{section}'; it needs "
            f"{', '.join(_SECTION_INPUTS[section])}."
        )
    level = inputs.get("distanceFromNeutralAxis")
    if level is not None and section not in ("rectangle", "solid-round"):
        raise num.InputRangeError(
            "distanceFromNeutralAxis is used with section 'rectangle' or 'solid-round'; for "
            "another section give Q and b at that level with section 'general'."
        )
    outputs: dict[str, Any] = {}
    steps: list[dict[str, Any]] = []
    area = None
    half_depth = None
    if section == "rectangle":
        width, height = read(inputs, "width", "length"), read(inputs, "height", "length")
        area, half_depth = width * height, height / 2
        tau, rule, factor = 1.5 * shear / area, "τmax = 3V/(2A)", 1.5
    elif section == "solid-round":
        diameter = read(inputs, "diameter", "length")
        area, half_depth = math.pi * diameter**2 / 4, diameter / 2
        tau, rule, factor = 4 * shear / (3 * area), "τmax = 4V/(3A)", 4 / 3
    elif section == "thin-wall-tube":
        outer = read(inputs, "outerDiameter", "length")
        wall = read(inputs, "wallThickness", "length")
        if 2 * wall >= outer:
            raise num.InputRangeError("wallThickness must be less than half the outerDiameter.")
        area = math.pi / 4 * (outer**2 - (outer - 2 * wall) ** 2)
        tau, rule = 2 * shear / area, "τmax = 2V/A"
    elif section == "i-beam-web":
        if inputs.get("webArea") is not None:
            if inputs.get("webThickness") is not None or inputs.get("webHeight") is not None:
                raise num.InputRangeError("Give webArea or webThickness with webHeight, not both.")
            web = read(inputs, "webArea", "area")
        else:
            if inputs.get("webThickness") is None or inputs.get("webHeight") is None:
                raise num.InputRangeError("Give webArea, or webThickness with webHeight.")
            web = read(inputs, "webThickness", "length") * read(inputs, "webHeight", "length")
        tau, rule = shear / web, "τmax ≈ V/A_web"
        outputs["webArea"] = out("area", web, "mm²")
    else:
        q_first = read(inputs, "firstMomentOfArea", "sectionModulus")
        inertia = read(inputs, "secondMoment", "secondMoment")
        width = read(inputs, "widthAtLevel", "length")
        tau, rule = shear * q_first / (inertia * width), "τ = V·Q/(I·b)"
    key = "shearStress" if section == "general" else "maximumShearStress"
    outputs[key] = out("stress", tau, "MPa")
    steps.append(step(key, rule, "stress", tau, "MPa"))
    trace = f"{rule} = {shown('stress', tau, 'MPa')}"
    if area is not None:
        outputs["crossSectionArea"] = out("area", area, "mm²")
        outputs["averageShearStress"] = out("stress", shear / area, "MPa")
        steps.insert(0, step("crossSectionArea", "A", "area", area, "mm²"))
        steps.append(step("averageShearStress", "τave = V/A", "stress", shear / area, "MPa"))
    if level is not None and half_depth is not None:
        y1 = abs(read(inputs, "distanceFromNeutralAxis", "length", minimum="any"))
        if y1 > half_depth:
            raise num.InputRangeError(
                "distanceFromNeutralAxis must be within the section (at most half its depth)."
            )
        at_level = factor * shear / area * (1 - (y1 / half_depth) ** 2)
        outputs["shearStressAtLevel"] = out("stress", at_level, "MPa")
        steps.append(
            step("shearStressAtLevel", "τ(y) = τmax·(1 − y²/c²)", "stress", at_level, "MPa")
        )
    if inputs.get("yieldStrength") is not None:
        ssy = read(inputs, "yieldStrength", "stress") / math.sqrt(3)
        factor_of_safety = _ratio(ssy, tau)
        outputs["shearYieldStrength"] = out("stress", ssy, "MPa")
        outputs["safetyFactor"] = out("ratio", factor_of_safety, "1")
        steps += [
            step("shearYieldStrength", "Ssy = 0.577·Sy", "stress", ssy, "MPa"),
            step("safetyFactor", "n = Ssy/τ", "ratio", factor_of_safety, "1"),
        ]
        trace += f"; n = {factor_of_safety:.4g}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "beam.transverse-shear-stress.v1",
        "keywords": [
            "전단응력",
            "횡전단응력",
            "보 전단",
            "전단력",
            "중립축",
            "단면 1차 모멘트",
            "VQ/Ib",
            "웨브",
            "짧은 보",
            "핀 전단",
            "transverse shear",
            "beam shear stress",
            "shear flow",
            "first moment of area",
            "neutral axis",
            "web shear",
        ],
        "title": "보의 횡전단응력 (τ = VQ/Ib)",
        "titleEn": "Transverse shear stress in beams (VQ/Ib)",
        "domain": "구조",
        "summary": "Shear stress from a transverse shear force in a beam: the maximum at the neutral axis of a rectangle (3V/2A), solid round (4V/3A), thin-walled round tube (2V/A) or thin-web I beam (V/A_web), or τ = VQ/(Ib) at any level from Q, I and b, with the average V/A and an optional safety factor against shear yield.",
        "latex": r"\tau=\frac{VQ}{Ib},\quad \tau_{\max}=\frac{3V}{2A}\ (\text{rect}),\ \frac{4V}{3A}\ (\text{round}),\ \frac{2V}{A}\ (\text{tube}),\ \frac{V}{A_{web}}\ (\text{I})",
        "sourceIds": source_ids("beam.transverse-shear-stress.v1"),
        "assumptions": [
            "section picks the shape: rectangle (width, height), solid-round (diameter), thin-wall-tube (outerDiameter, wallThickness), i-beam-web (webArea, or webThickness with webHeight) or general (firstMomentOfArea Q of the area beyond the level, secondMoment I of the whole section, widthAtLevel b).",
            "The maxima are at the neutral axis, where the bending stress is zero; at the outer fibres the transverse shear is zero. distanceFromNeutralAxis gives τ at a level of a rectangle or solid round.",
            "The shear stress is taken as uniform across the width; the tube value is for thin walls and the I-beam value V/A_web is the usual thin-web approximation.",
            "Transverse shear matters mainly in short, deep beams and thin webs (span to depth below about 10); combine it with the bending stress at the same point in structure.principal-stresses.v1.",
            "yieldStrength (optional) gives the shear yield strength Ssy = 0.577·Sy (distortion energy) and the safety factor Ssy/τ.",
        ],
        "contract": contract(),
        "inputs": {
            "shearForce": quantity("force", "N"),
            "section": choice(SECTIONS),
            "width": quantity("length", "m", required=False),
            "height": quantity("length", "m", required=False),
            "diameter": quantity("length", "m", required=False),
            "outerDiameter": quantity("length", "m", required=False),
            "wallThickness": quantity("length", "m", required=False),
            "webArea": quantity("area", "m²", required=False),
            "webThickness": quantity("length", "m", required=False),
            "webHeight": quantity("length", "m", required=False),
            "firstMomentOfArea": quantity("sectionModulus", "m³(section)", required=False),
            "secondMoment": quantity("secondMoment", "m⁴", required=False),
            "widthAtLevel": quantity("length", "m", required=False),
            "distanceFromNeutralAxis": quantity("length", "m", required=False),
            "yieldStrength": quantity("stress", "Pa", required=False),
        },
        "outputs": {
            "maximumShearStress": quantity("stress", "Pa", required=False),
            "shearStress": quantity("stress", "Pa", required=False),
            "crossSectionArea": quantity("area", "m²", required=False),
            "averageShearStress": quantity("stress", "Pa", required=False),
            "webArea": quantity("area", "m²", required=False),
            "shearStressAtLevel": quantity("stress", "Pa", required=False),
            "shearYieldStrength": quantity("stress", "Pa", required=False),
            "safetyFactor": _safety(),
        },
        "calculate": _transverse_shear,
    }
)


# --- mechanics.hertz-contact-stress.v1 ---------------------------------------------------

SURFACES = ["convex", "flat", "concave"]


def _sphere_stresses(zeta: float, nu: float) -> tuple[float, float, float]:
    """σx = σy and σz on the load axis at depth ζ = z/a, per unit pmax (Eqs. 3–74, 3–75)."""
    term = 0.0 if zeta == 0 else zeta * math.atan(1 / zeta)
    sx = -((1 - term) * (1 + nu) - 1 / (2 * (1 + zeta**2)))
    return sx, sx, -1 / (1 + zeta**2)


def _cylinder_stresses(zeta: float, nu: float) -> tuple[float, float, float]:
    """σx, σy, σz on the load axis at depth ζ = z/b, per unit pmax (Eqs. 3–79 to 3–81)."""
    root = math.sqrt(1 + zeta**2)
    return (
        -2 * nu * (root - zeta),
        -((1 + 2 * zeta**2) / root - 2 * zeta),
        -1 / root,
    )


def _peak_shear(stresses: Any, nu: float) -> tuple[float, float]:
    """(τmax/pmax, depth/a) of the largest principal shear on the axis, by a grid over
    0 ≤ ζ ≤ 3 refined with a golden-section search."""

    def tau(zeta: float) -> float:
        values = stresses(zeta, nu)
        return (max(values) - min(values)) / 2

    grid = [i * 0.001 for i in range(3001)]
    best = max(range(len(grid)), key=lambda i: tau(grid[i]))
    lo, hi = grid[max(best - 1, 0)], grid[min(best + 1, len(grid) - 1)]
    ratio = (math.sqrt(5) - 1) / 2
    for _ in range(60):
        a, b = hi - ratio * (hi - lo), lo + ratio * (hi - lo)
        if tau(a) >= tau(b):
            hi = b
        else:
            lo = a
    zeta = (lo + hi) / 2
    return tau(zeta), zeta


def _hertz(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    geometry = read_choice(inputs, "geometry", ["spheres", "cylinders"])
    force = read(inputs, "contactForce", "force")
    d1 = read(inputs, "diameter1", "length")
    surface = (
        read_choice(inputs, "secondSurface", SURFACES)
        if inputs.get("secondSurface") is not None
        else ("convex" if inputs.get("diameter2") is not None else None)
    )
    if surface is None:
        raise num.InputRangeError(
            "Give diameter2 for the second body, or secondSurface 'flat' for a plane."
        )
    if surface == "flat":
        if inputs.get("diameter2") is not None:
            raise num.InputRangeError("diameter2 is not used with secondSurface 'flat'.")
        curvature = 1 / d1
    else:
        if inputs.get("diameter2") is None:
            raise num.InputRangeError(f"secondSurface '{surface}' needs diameter2.")
        d2 = read(inputs, "diameter2", "length")
        if surface == "concave" and d2 <= d1:
            raise num.InputRangeError(
                "A concave seat (secondSurface 'concave') must be larger than body 1: "
                "diameter2 above diameter1."
            )
        curvature = 1 / d1 + (1 / d2 if surface == "convex" else -1 / d2)
    e1, e2 = read(inputs, "youngsModulus1", "stress"), read(inputs, "youngsModulus2", "stress")
    nu1 = read(inputs, "poissonRatio1", "ratio", minimum="non-negative")
    nu2 = read(inputs, "poissonRatio2", "ratio", minimum="non-negative")
    if nu1 >= 0.5 or nu2 >= 0.5:
        raise num.InputRangeError("Poisson's ratios must be below 0.5.")
    compliance = (1 - nu1**2) / e1 + (1 - nu2**2) / e2
    if geometry == "spheres":
        if inputs.get("contactLength") is not None:
            raise num.InputRangeError("contactLength is used only with geometry 'cylinders'.")
        size = (3 * force / 8 * compliance / curvature) ** (1 / 3)
        pressure = 3 * force / (2 * math.pi * size**2)
        size_name, stresses = "contactRadius", _sphere_stresses
        size_rule, pressure_rule = "a = ∛(3F/8·Δ/(1/d1 + 1/d2))", "pmax = 3F/(2πa²)"
    else:
        length = read(inputs, "contactLength", "length")
        size = math.sqrt(2 * force / (math.pi * length) * compliance / curvature)
        pressure = 2 * force / (math.pi * size * length)
        size_name, stresses = "contactHalfWidth", _cylinder_stresses
        size_rule, pressure_rule = "b = √(2F/(πl)·Δ/(1/d1 + 1/d2))", "pmax = 2F/(πbl)"
    outputs: dict[str, Any] = {
        size_name: out("length", size, "mm"),
        "maximumContactPressure": out("stress", pressure, "MPa"),
    }
    steps = [
        step(size_name, size_rule, "length", size, "mm"),
        step("maximumContactPressure", pressure_rule, "stress", pressure, "MPa"),
    ]
    parts = [
        f"{size_name} = {shown('length', size, 'mm')}, pmax = {shown('stress', pressure, 'MPa')}"
    ]
    for index, nu in ((1, nu1), (2, nu2)):
        ratio, zeta = _peak_shear(stresses, nu)
        outputs[f"maximumShearStress{index}"] = out("stress", ratio * pressure, "MPa")
        outputs[f"depthOfMaximumShear{index}"] = out("length", zeta * size, "mm")
        steps += [
            step(
                f"maximumShearStress{index}",
                f"τmax = max over z of (σ1 − σ3)/2 in body {index} (ν = {nu:g}): {ratio:.4f}·pmax",
                "stress",
                ratio * pressure,
                "MPa",
            ),
            step(
                f"depthOfMaximumShear{index}",
                f"z = {zeta:.4f}·{'a' if geometry == 'spheres' else 'b'}",
                "length",
                zeta * size,
                "mm",
            ),
        ]
        parts.append(f"body {index}: τmax = {ratio:.4f}·pmax at {zeta:.4f}·{size_name}")
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "mechanics.hertz-contact-stress.v1",
        "keywords": [
            "헤르츠",
            "접촉응력",
            "접촉 압력",
            "면압",
            "구 접촉",
            "원통 접촉",
            "롤러",
            "캠 팔로워",
            "휠 레일",
            "볼 평판",
            "표면하 전단",
            "경화 깊이",
            "hertz",
            "contact stress",
            "contact pressure",
            "sphere",
            "cylinder",
            "roller",
            "cam follower",
            "wheel rail",
            "subsurface shear",
        ],
        "title": "헤르츠 접촉응력 (구·원통)",
        "titleEn": "Hertz contact stress of spheres and parallel cylinders",
        "domain": "기계요소",
        "summary": "Hertz contact of two spheres or two parallel cylinders (either may be a flat or a concave seat): the contact radius or half-width, the maximum contact pressure, and for each body the largest shear stress below the surface and its depth.",
        "latex": r"a=\sqrt[3]{\frac{3F}{8}\frac{\Delta}{1/d_1+1/d_2}},\ p_{\max}=\frac{3F}{2\pi a^2};\quad b=\sqrt{\frac{2F}{\pi l}\frac{\Delta}{1/d_1+1/d_2}},\ p_{\max}=\frac{2F}{\pi b l};\quad \Delta=\frac{1-\nu_1^2}{E_1}+\frac{1-\nu_2^2}{E_2}",
        "sourceIds": source_ids("mechanics.hertz-contact-stress.v1"),
        "assumptions": [
            "geometry 'spheres' gives a circular contact of radius a (ball on ball, ball on a flat or in a spherical seat); 'cylinders' gives a rectangular contact of half-width b over contactLength l (roller on roller, wheel on rail, roller on a flat or in a bore), with the force spread evenly along l.",
            "secondSurface is convex (default when diameter2 is given), flat (no diameter2) or concave (a seat or bore of diameter2, larger than diameter1).",
            "Give the Young's modulus and Poisson's ratio of each body; lookup_material gives them for common materials.",
            "Elastic, frictionless contact of smooth, homogeneous bodies; the stresses are those on the load axis, where they are largest. Body 1 and body 2 differ only through Poisson's ratio.",
            "maximumShearStress1 and maximumShearStress2 are the largest principal shear stress (σ1 − σ3)/2 below the surface of each body, found by searching the depth; it is about 0.3·pmax at about 0.48a for spheres with ν = 0.3 and 0.30·pmax at 0.786b for cylinders. Surface fatigue (pitting) cracks are thought to start there, so case-hardened depth should reach well below it.",
            "Crossed or crowned bodies with an elliptical contact, edge loading of short rollers and the allowable contact stress of the material are not covered.",
        ],
        "contract": contract(),
        "inputs": {
            "geometry": choice(["spheres", "cylinders"]),
            "contactForce": quantity("force", "N"),
            "diameter1": quantity("length", "m"),
            "diameter2": quantity("length", "m", required=False),
            "secondSurface": choice(SURFACES, required=False),
            "contactLength": quantity("length", "m", required=False),
            "youngsModulus1": quantity("stress", "Pa"),
            "poissonRatio1": quantity("ratio", "1"),
            "youngsModulus2": quantity("stress", "Pa"),
            "poissonRatio2": quantity("ratio", "1"),
        },
        "outputs": {
            "contactRadius": quantity("length", "m", required=False),
            "contactHalfWidth": quantity("length", "m", required=False),
            "maximumContactPressure": quantity("stress", "Pa"),
            "maximumShearStress1": quantity("stress", "Pa"),
            "depthOfMaximumShear1": quantity("length", "m"),
            "maximumShearStress2": quantity("stress", "Pa"),
            "depthOfMaximumShear2": quantity("length", "m"),
        },
        "calculate": _hertz,
    }
)
