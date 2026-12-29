"""High-cycle fatigue of steel parts, stress-life method: corrected endurance limit (Marin
factors), fatigue stress concentration, mean-stress criteria and the S–N line between 10³ and
10⁶ cycles."""

from __future__ import annotations

import math
from statistics import NormalDist
from typing import Any

from .. import numeric as num
from ..values import text_value
from .design_common import (
    choice,
    contract,
    keywords,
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

# Surface factor k_a = a · Sut^b with Sut in MPa.
SURFACE = {
    "ground": (1.58, -0.085),
    "machined": (4.51, -0.265),
    "cold-drawn": (4.51, -0.265),
    "hot-rolled": (57.7, -0.718),
    "as-forged": (272.0, -0.995),
}
LOAD_FACTOR = {"bending": 1.0, "axial": 0.85, "torsion": 0.59}
STEEL_NOTE = (
    "For steels. The estimate Se' = 0.5·Sut and the Marin coefficients come from rotating-beam "
    "tests of steel; use measured fatigue data for other metals, castings and welded joints."
)


# --- fatigue.endurance-limit.v1 ----------------------------------------------------------


def _size_factor(load_type: str, diameter: float | None) -> float:
    if load_type == "axial":
        return 1.0
    if diameter is None:
        raise num.InputRangeError("diameter is required for bending and torsion.")
    d = diameter * 1000
    if 2.79 <= d <= 51:
        return (d / 7.62) ** -0.107
    if 51 < d <= 254:
        return 1.51 * d**-0.157
    raise num.InputRangeError("The size factor is defined for diameters from 2.79 mm to 254 mm.")


def _endurance_limit(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    sut = read(inputs, "ultimateStrength", "stress")
    finish = read_choice(inputs, "surfaceFinish", list(SURFACE))
    load_type = read_choice(inputs, "loadType", list(LOAD_FACTOR))
    diameter = None if inputs.get("diameter") is None else read(inputs, "diameter", "length")
    reliability = read_optional(inputs, "reliability", "ratio", 0.5)
    kd = read_optional(inputs, "temperatureFactor", "ratio", 1.0)
    kf = read_optional(inputs, "miscellaneousFactor", "ratio", 1.0)
    if not 0.5 <= reliability < 1:
        raise num.InputRangeError(
            "reliability must be at least 0.5 and below 1 (for example 0.99)."
        )
    if kd <= 0 or kf <= 0:
        raise num.InputRangeError("temperatureFactor and miscellaneousFactor must be positive.")
    base = 0.5 * sut if sut <= 1400 * MPA else 700 * MPA
    a, b = SURFACE[finish]
    ka = a * (sut / MPA) ** b
    kb = _size_factor(load_type, diameter)
    kc = LOAD_FACTOR[load_type]
    z = NormalDist().inv_cdf(reliability)
    ke = 1 - 0.08 * z
    se = ka * kb * kc * kd * ke * kf * base
    outputs = {
        "rotatingBeamEnduranceLimit": out("stress", base, "MPa"),
        "surfaceFactor": out("ratio", ka, "1"),
        "sizeFactor": out("ratio", kb, "1"),
        "loadFactor": out("ratio", kc, "1"),
        "reliabilityFactor": out("ratio", ke, "1"),
        "enduranceLimit": out("stress", se, "MPa"),
    }
    steps = [
        step(
            "rotatingBeamEnduranceLimit",
            "0.5·Sut (Sut ≤ 1400 MPa), else 700 MPa",
            "stress",
            base,
            "MPa",
        ),
        step(f"surfaceFactor ({finish})", f"{a:g}·Sut^({b:g}), Sut in MPa", "ratio", ka, "1"),
        step(
            "sizeFactor",
            "1 (axial)" if load_type == "axial" else "(d/7.62)^−0.107 or 1.51·d^−0.157, d in mm",
            "ratio",
            kb,
            "1",
        ),
        step(f"loadFactor ({load_type})", "1 / 0.85 / 0.59", "ratio", kc, "1"),
        step("reliabilityFactor", f"1 − 0.08·z, z = {z:.4f}", "ratio", ke, "1"),
        step("enduranceLimit", "ka·kb·kc·kd·ke·kf·Se'", "stress", se, "MPa"),
    ]
    trace = (
        f"Se = {ka:.4g}·{kb:.4g}·{kc:g}·{kd:g}·{ke:.4g}·{kf:g}·{shown('stress', base, 'MPa')}"
        f" = {shown('stress', se, 'MPa')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fatigue.endurance-limit.v1",
        "keywords": keywords("fatigue.endurance-limit.v1"),
        "title": "보정 피로한도 (Marin 계수)",
        "titleEn": "Corrected endurance limit (Marin factors)",
        "domain": "피로",
        "summary": "Endurance limit of a steel part estimated from its tensile strength and corrected for surface finish, size, load type, reliability, temperature and other effects.",
        "latex": r"S_e=k_ak_bk_ck_dk_ek_f\,S_e',\quad S_e'=\begin{cases}0.5S_{ut}&S_{ut}\le1400\,\mathrm{MPa}\\700\,\mathrm{MPa}&S_{ut}>1400\,\mathrm{MPa}\end{cases},\quad k_a=aS_{ut}^{\,b},\quad k_b=\left(\frac{d}{7.62}\right)^{-0.107},\quad k_e=1-0.08z_a",
        "sourceIds": source_ids("fatigue.endurance-limit.v1"),
        "assumptions": [
            STEEL_NOTE,
            "surfaceFactor uses a·Sut^b with Sut in MPa: ground 1.58, −0.085; machined or cold-drawn 4.51, −0.265; hot-rolled 57.7, −0.718; as-forged 272, −0.995.",
            "sizeFactor is for a rotating round section: (d/7.62)^−0.107 for 2.79–51 mm and 1.51·d^−0.157 for 51–254 mm. For a non-rotating round use the equivalent diameter 0.370·d; axial loading has no size effect.",
            "loadFactor: bending 1, axial 0.85, torsion 0.59. When torsion is combined with bending through von Mises stress, use loadType bending (kc = 1).",
            "reliabilityFactor = 1 − 0.08·z for the chosen survival probability (0.5 gives 1, 0.9 gives 0.897, 0.99 gives 0.814). temperatureFactor and miscellaneousFactor (corrosion, plating, residual stress) default to 1.",
        ],
        "contract": contract(),
        "inputs": {
            "ultimateStrength": quantity("stress", "Pa"),
            "surfaceFinish": choice(list(SURFACE)),
            "loadType": choice(list(LOAD_FACTOR)),
            "diameter": quantity(
                "length", "m", required=False, when={"in": ["loadType", ["bending", "torsion"]]}
            ),
            "reliability": optional_quantity("ratio", "1", 0.5),
            "temperatureFactor": optional_quantity("ratio", "1", 1),
            "miscellaneousFactor": optional_quantity("ratio", "1", 1),
        },
        "outputs": {
            "rotatingBeamEnduranceLimit": quantity("stress", "Pa"),
            "surfaceFactor": quantity("ratio", "1"),
            "sizeFactor": quantity("ratio", "1"),
            "loadFactor": quantity("ratio", "1"),
            "reliabilityFactor": quantity("ratio", "1"),
            "enduranceLimit": quantity("stress", "Pa"),
        },
        "calculate": _endurance_limit,
    }
)


# --- fatigue.stress-concentration.v1 -----------------------------------------------------


def _stress_concentration(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    kt = read(inputs, "theoreticalFactor", "ratio")
    q = read(inputs, "notchSensitivity", "ratio", minimum="non-negative")
    if kt < 1:
        raise num.InputRangeError("theoreticalFactor Kt must be at least 1.")
    if q > 1:
        raise num.InputRangeError("notchSensitivity q must be between 0 and 1.")
    kf = 1 + q * (kt - 1)
    outputs = {"fatigueFactor": out("ratio", kf, "1")}
    return result(
        outputs,
        [step("fatigueFactor", "1 + q·(Kt − 1)", "ratio", kf, "1")],
        f"Kf = 1 + {q:g}·({kt:g} − 1) = {kf:.6g}",
    )


register_formula(
    {
        "id": "fatigue.stress-concentration.v1",
        "keywords": keywords("fatigue.stress-concentration.v1"),
        "title": "피로 응력집중계수 Kf",
        "titleEn": "Fatigue stress-concentration factor Kf",
        "domain": "피로",
        "summary": "Fatigue stress-concentration factor of a notch from its theoretical (geometric) factor and the material's notch sensitivity.",
        "latex": r"K_f=1+q\,(K_t-1)",
        "sourceIds": source_ids("fatigue.stress-concentration.v1"),
        "assumptions": [
            "Kt comes from a stress-concentration chart for the notch geometry and load type (bending, axial or torsion each have their own Kt and Kf).",
            "q is between 0 (no notch effect) and 1 (full Kt); it rises with tensile strength and notch radius. If q is unknown, q = 1 is conservative.",
        ],
        "contract": contract(),
        "inputs": {
            "theoreticalFactor": quantity("ratio", "1"),
            "notchSensitivity": quantity("ratio", "1"),
        },
        "outputs": {"fatigueFactor": quantity("ratio", "1")},
        "calculate": _stress_concentration,
    }
)


# --- fatigue.mean-stress-safety.v1 -------------------------------------------------------

CRITERIA = ["goodman", "soderberg", "gerber", "asme-elliptic"]


def _mean_stress(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    sa = read(inputs, "alternatingStress", "stress")
    sm = read(inputs, "meanStress", "stress", minimum="any")
    se = read(inputs, "enduranceLimit", "stress")
    sut = (
        None
        if inputs.get("ultimateStrength") is None
        else read(inputs, "ultimateStrength", "stress")
    )
    sy = None if inputs.get("yieldStrength") is None else read(inputs, "yieldStrength", "stress")
    criterion = read_choice(inputs, "criterion", CRITERIA)
    if sy is not None and sut is not None and sy > sut:
        raise num.InputRangeError("yieldStrength cannot exceed ultimateStrength.")
    if sm > 0:
        if criterion in ("goodman", "gerber") and sut is None:
            raise num.InputRangeError(f"The {criterion} criterion needs ultimateStrength (Sut).")
        if criterion in ("soderberg", "asme-elliptic") and sy is None:
            raise num.InputRangeError(f"The {criterion} criterion needs yieldStrength (Sy).")
    if sm <= 0:
        used, expression = "compressive-mean", "Se/σa (mean stress ≤ 0)"
        nf = se / sa
    elif criterion == "goodman":
        used, expression = criterion, "1/(σa/Se + σm/Sut)"
        nf = 1 / (sa / se + sm / sut)
    elif criterion == "soderberg":
        used, expression = criterion, "1/(σa/Se + σm/Sy)"
        nf = 1 / (sa / se + sm / sy)
    elif criterion == "gerber":
        used, expression = criterion, "½(Sut/σm)²(σa/Se)[−1 + √(1 + (2σm·Se/(Sut·σa))²)]"
        nf = (
            0.5
            * (sut / sm) ** 2
            * (sa / se)
            * (-1 + math.sqrt(1 + (2 * sm * se / (sut * sa)) ** 2))
        )
    else:
        used, expression = criterion, "1/√((σa/Se)² + (σm/Sy)²)"
        nf = 1 / math.sqrt((sa / se) ** 2 + (sm / sy) ** 2)
    outputs = {
        "fatigueSafetyFactor": out("ratio", nf, "1"),
        "appliedCriterion": text_value(used),
    }
    steps = [step(f"fatigueSafetyFactor ({used})", expression, "ratio", nf, "1")]
    trace = f"nf = {nf:.6g} ({used})"
    if sy is not None:
        ny = sy / (sa + abs(sm))
        outputs["firstCycleYieldSafetyFactor"] = out("ratio", ny, "1")
        steps.append(step("firstCycleYieldSafetyFactor", "Sy/(σa + |σm|)", "ratio", ny, "1"))
        trace += f", ny = {ny:.6g}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fatigue.mean-stress-safety.v1",
        "keywords": keywords("fatigue.mean-stress-safety.v1"),
        "title": "평균응력 피로 안전율 (Goodman·Soderberg·Gerber·ASME)",
        "titleEn": "Fatigue safety factor with mean stress (Goodman, Soderberg, Gerber, ASME elliptic)",
        "domain": "피로",
        "summary": "Infinite-life fatigue safety factor for a fluctuating stress with a mean component by the chosen criterion, and the first-cycle yield (Langer) safety factor.",
        "latex": r"\text{Goodman: }\frac{\sigma_a}{S_e}+\frac{\sigma_m}{S_{ut}}=\frac{1}{n},\quad \text{Soderberg: }\frac{\sigma_a}{S_e}+\frac{\sigma_m}{S_y}=\frac{1}{n},\quad \text{Gerber: }\frac{n\sigma_a}{S_e}+\left(\frac{n\sigma_m}{S_{ut}}\right)^2=1,\quad \text{ASME: }\left(\frac{n\sigma_a}{S_e}\right)^2+\left(\frac{n\sigma_m}{S_y}\right)^2=1,\quad n_y=\frac{S_y}{\sigma_a+\sigma_m}",
        "sourceIds": source_ids("fatigue.mean-stress-safety.v1"),
        "assumptions": [
            "alternatingStress and meanStress already include the fatigue stress-concentration factor; enduranceLimit is the corrected Se.",
            "A mean stress of zero or less (compressive) is taken as not helping: n = Se/σa, whichever criterion is chosen.",
            "Goodman is the usual design choice; Soderberg is more conservative, Gerber and ASME elliptic follow test data more closely.",
            "Check firstCycleYieldSafetyFactor as well: a part can pass fatigue and still yield on the first cycle.",
            "Goodman and Gerber need ultimateStrength, Soderberg and ASME elliptic need yieldStrength; the other strength is optional. Without yieldStrength the first-cycle yield safety factor is left out.",
        ],
        "contract": contract(),
        "inputs": {
            "alternatingStress": quantity("stress", "Pa"),
            "meanStress": quantity("stress", "Pa"),
            "enduranceLimit": quantity("stress", "Pa"),
            "ultimateStrength": quantity("stress", "Pa", required=False),
            "yieldStrength": quantity("stress", "Pa", required=False),
            "criterion": choice(CRITERIA),
        },
        "outputs": {
            "fatigueSafetyFactor": quantity("ratio", "1"),
            "firstCycleYieldSafetyFactor": quantity("ratio", "1", required=False),
            "appliedCriterion": text_output(),
        },
        "calculate": _mean_stress,
    }
)


# --- S–N line ----------------------------------------------------------------------------


MATERIAL_FAMILIES = ["steel", "aluminium", "copper-alloy", "titanium", "cast-iron", "other"]
NO_ENDURANCE_LIMIT = {"aluminium", "copper-alloy"}


def _require_steel(inputs: dict[str, Any]) -> None:
    family = read_choice(inputs, "materialFamily", MATERIAL_FAMILIES)
    if family == "steel":
        return
    reason = (
        "it has no endurance limit, so the line has no knee at 10⁶ cycles"
        if family in NO_ENDURANCE_LIMIT
        else "its S–N curve does not follow the steel estimate"
    )
    raise num.InputRangeError(
        f"This S–N line (f·Sut at 10³ cycles to Se at 10⁶ cycles) is limited to steels; for "
        f"{family} {reason}. Use measured S–N data for the alloy and temper instead."
    )


def _sn_constants(inputs: dict[str, Any]) -> tuple[float, float, float, float]:
    _require_steel(inputs)
    sut = read(inputs, "ultimateStrength", "stress")
    se = read(inputs, "enduranceLimit", "stress")
    f = read(inputs, "fatigueStrengthFraction", "ratio")
    if f > 1:
        raise num.InputRangeError("fatigueStrengthFraction must be at most 1.")
    if f * sut <= se:
        raise num.InputRangeError("f·Sut must be greater than enduranceLimit for an S–N line.")
    a = (f * sut) ** 2 / se
    b = -math.log10(f * sut / se) / 3
    return sut, se, a, b


SN_ASSUMPTIONS = [
    STEEL_NOTE,
    "The line runs from f·Sut at 10³ cycles to Se at 10⁶ cycles on log–log axes. Below 10³ cycles use low-cycle (strain-life) methods.",
    "fatigueStrengthFraction f is about 0.9 for Sut up to about 490 MPa and falls to about 0.77 at 1400 MPa.",
    "Fully reversed stress (zero mean). For a mean stress, first convert to an equivalent reversed stress.",
    "materialFamily defaults to steel, the only family the line holds for; any other family (aluminium, copper alloy, titanium, cast iron, other) is refused with the reason, because those need measured S–N data.",
]
_STEEL_DEFAULT = choice(
    MATERIAL_FAMILIES, required=False, default={"kind": "literal", "value": "steel"}
)
SN_LATEX = (
    r"S_f=aN^b,\quad a=\frac{(fS_{ut})^2}{S_e},\quad b=-\frac{1}{3}\log_{10}\frac{fS_{ut}}{S_e}"
)


def _cycles(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    _, se, a, b = _sn_constants(inputs)
    stress = read(inputs, "reversedStress", "stress")
    upper = a * 1e3**b
    if stress > upper * (1 + 1e-12):
        raise num.InputRangeError(
            "reversedStress is above the 10³-cycle strength f·Sut; the S–N line does not apply."
        )
    cycles = math.inf if stress <= se else (stress / a) ** (1 / b)
    outputs = {
        "cyclesToFailure": out("count", cycles, "1"),
        "coefficientA": out("stress", a, "MPa"),
        "exponentB": out("ratio", b, "1"),
    }
    steps = [
        step("coefficientA", "(f·Sut)²/Se", "stress", a, "MPa"),
        step("exponentB", "−⅓·log10(f·Sut/Se)", "ratio", b, "1"),
        step("cyclesToFailure", "∞ if σrev ≤ Se, else (σrev/a)^(1/b)", "count", cycles, "1"),
    ]
    trace = f"N = ({shown('stress', stress, 'MPa')}/{shown('stress', a, 'MPa')})^(1/{b:.5g}) = {shown('count', cycles, '1')}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fatigue.sn-cycles-to-failure.v1",
        "keywords": keywords("fatigue.sn-cycles-to-failure.v1"),
        "title": "S–N 선도 파손 사이클 수",
        "titleEn": "Cycles to failure from the S–N line",
        "domain": "피로",
        "summary": "Number of cycles to failure of a steel part at a fully reversed stress amplitude, from the straight log–log S–N line between 10³ and 10⁶ cycles; infinite below the endurance limit.",
        "latex": SN_LATEX + r",\quad N=\left(\frac{\sigma_{\mathrm{rev}}}{a}\right)^{1/b}",
        "sourceIds": source_ids("fatigue.sn-cycles-to-failure.v1"),
        "assumptions": SN_ASSUMPTIONS,
        "contract": contract(),
        "inputs": {
            "ultimateStrength": quantity("stress", "Pa"),
            "enduranceLimit": quantity("stress", "Pa"),
            "fatigueStrengthFraction": quantity("ratio", "1"),
            "reversedStress": quantity("stress", "Pa"),
            "materialFamily": _STEEL_DEFAULT,
        },
        "outputs": {
            "cyclesToFailure": quantity("count", "1", numericDomain="finiteOrInfinity"),
            "coefficientA": quantity("stress", "Pa"),
            "exponentB": quantity("ratio", "1"),
        },
        "calculate": _cycles,
    }
)


def _strength(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    _, _, a, b = _sn_constants(inputs)
    cycles = read(inputs, "cycles", "count")
    if not 1e3 <= cycles <= 1e6:
        raise num.InputRangeError("cycles must be between 10³ and 10⁶ for the S–N line.")
    strength = a * cycles**b
    outputs = {"fatigueStrength": out("stress", strength, "MPa")}
    steps = [
        step("coefficientA", "(f·Sut)²/Se", "stress", a, "MPa"),
        step("exponentB", "−⅓·log10(f·Sut/Se)", "ratio", b, "1"),
        step("fatigueStrength", "a·N^b", "stress", strength, "MPa"),
    ]
    return result(outputs, steps, f"Sf = a·N^b = {shown('stress', strength, 'MPa')}")


register_formula(
    {
        "id": "fatigue.sn-strength-at-life.v1",
        "keywords": keywords("fatigue.sn-strength-at-life.v1"),
        "title": "S–N 선도 수명별 피로강도",
        "titleEn": "Fatigue strength at a given life from the S–N line",
        "domain": "피로",
        "summary": "Fully reversed fatigue strength of a steel part for a required life between 10³ and 10⁶ cycles, from the straight log–log S–N line.",
        "latex": SN_LATEX,
        "sourceIds": source_ids("fatigue.sn-strength-at-life.v1"),
        "assumptions": SN_ASSUMPTIONS,
        "contract": contract(),
        "inputs": {
            "ultimateStrength": quantity("stress", "Pa"),
            "enduranceLimit": quantity("stress", "Pa"),
            "fatigueStrengthFraction": quantity("ratio", "1"),
            "cycles": quantity("count", "1"),
            "materialFamily": _STEEL_DEFAULT,
        },
        "outputs": {"fatigueStrength": quantity("stress", "Pa")},
        "calculate": _strength,
    }
)
