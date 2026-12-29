"""Springs beyond the rate, and interference fits and tolerances: spring-wire strength, static
design, buckling, surge and fatigue of helical compression springs, extension and torsion
springs, press and shrink fits, and ISO 286 standard tolerances."""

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

PSI = 6894.757293168361  # Pa
INF = "finiteOrInfinity"  # outputs that are infinite when nothing loads them


def _index(wire: float, mean: float) -> float:
    if wire >= mean:
        raise num.InputRangeError("wireDiameter must be smaller than meanCoilDiameter.")
    index = mean / wire
    if index <= 1.5:
        raise num.InputRangeError(
            "Spring index C = D/d must be above 1.5 (practical springs use 4 to 12)."
        )
    return index


def _bergstrasser(index: float) -> float:
    return (4 * index + 2) / (4 * index - 3)


def _wahl(index: float) -> float:
    return (4 * index - 1) / (4 * index - 4) + 0.615 / index


def _rate(wire: float, mean: float, shear: float, active: float) -> float:
    return wire**4 * shear / (8 * mean**3 * active)


def _spring_count(inputs: dict[str, Any]) -> float | None:
    """springCount: identical springs side by side sharing the load (None when not given)."""
    if inputs.get("springCount") is None:
        return None
    count = read(inputs, "springCount", "count")
    if count != int(count):
        raise num.InputRangeError("springCount must be a whole number of at least 1.")
    return count


SPRING_COUNT_ASSUMPTION = (
    "springCount is optional, for several identical springs side by side (in parallel) that "
    "share the load equally: the force inputs are the total load, each spring carries 1/n of "
    "it, the stresses are those of one spring, totalForce is the load on all of them and "
    "combinedSpringRate = n·k."
)


# --- spring.wire-strength.v1 ----------------------------------------------------------------

# Shigley Table 10-4, SI columns: (d from mm, d to mm, exponent m, A in MPa·mm^m), and the
# material class used for the allowable-stress fractions.
WIRE: dict[str, tuple[str, list[tuple[float, float, float, float]]]] = {
    "music-wire": ("cold-drawn", [(0.10, 6.5, 0.145, 2211.0)]),
    "oil-tempered": ("hardened-tempered", [(0.5, 12.7, 0.187, 1855.0)]),
    "hard-drawn": ("cold-drawn", [(0.7, 12.7, 0.190, 1783.0)]),
    "chrome-vanadium": ("hardened-tempered", [(0.8, 11.1, 0.168, 2005.0)]),
    "chrome-silicon": ("hardened-tempered", [(1.6, 9.5, 0.108, 1974.0)]),
    "stainless-302": (
        "stainless-nonferrous",
        [(0.3, 2.5, 0.146, 1867.0), (2.5, 5.0, 0.263, 2065.0), (5.0, 10.0, 0.478, 2911.0)],
    ),
    "phosphor-bronze": (
        "stainless-nonferrous",
        [(0.1, 0.6, 0.0, 1000.0), (0.6, 2.0, 0.028, 913.0), (2.0, 7.5, 0.064, 932.0)],
    ),
}
# Per class: compression static allowable (Table 10-6, set not removed), extension body,
# extension hook torsion, extension hook bending (Table 10-7), torsion-spring bending yield
# (Eq. 10-57).
FRACTIONS = {
    "cold-drawn": (0.45, 0.45, 0.40, 0.75, 0.78),
    "hardened-tempered": (0.50, 0.45, 0.40, 0.75, 0.87),
    "stainless-nonferrous": (0.35, 0.35, 0.30, 0.55, 0.61),
}


def _wire_strength(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    wire = read(inputs, "wireDiameter", "length")
    material = read_choice(inputs, "material", list(WIRE))
    group, ranges = WIRE[material]
    mm = wire * 1e3
    match = next((r for r in ranges if r[0] - 1e-9 <= mm <= r[1] + 1e-9), None)
    if match is None:
        raise num.InputRangeError(
            f"wireDiameter for {material} must lie between {ranges[0][0]:g} mm and "
            f"{ranges[-1][1]:g} mm (the range the strength fit covers)."
        )
    _, _, exponent, constant = match
    sut = constant / mm**exponent * 1e6
    comp, body, hook_t, hook_b, bend = FRACTIONS[group]
    outputs = {
        "tensileStrength": out("stress", sut, "MPa"),
        "compressionAllowableShear": out("stress", comp * sut, "MPa"),
        "torsionalUltimateStrength": out("stress", 0.67 * sut, "MPa"),
        "extensionBodyAllowableShear": out("stress", body * sut, "MPa"),
        "extensionHookAllowableShear": out("stress", hook_t * sut, "MPa"),
        "extensionHookAllowableBending": out("stress", hook_b * sut, "MPa"),
        "torsionSpringBendingYield": out("stress", bend * sut, "MPa"),
        "exponent": out("ratio", exponent, "1"),
        "materialClass": text_value(group),
    }
    steps = [
        step(
            "tensileStrength",
            f"A/d^m, A = {constant:g} MPa·mm^m, m = {exponent:g}",
            "stress",
            sut,
            "MPa",
        ),
        step("compressionAllowableShear", f"{comp:g}·Sut", "stress", comp * sut, "MPa"),
        step("torsionalUltimateStrength", "0.67·Sut", "stress", 0.67 * sut, "MPa"),
        step("torsionSpringBendingYield", f"{bend:g}·Sut", "stress", bend * sut, "MPa"),
    ]
    trace = f"Sut = {constant:g}/{mm:.6g}^{exponent:g} = {shown('stress', sut, 'MPa')}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "spring.wire-strength.v1",
        "keywords": [
            "스프링 강선",
            "피아노선",
            "경강선",
            "오일템퍼선",
            "인장강도",
            "허용 전단응력",
            "스프링 재료",
            "spring wire",
            "music wire",
            "piano wire",
            "tensile strength",
            "allowable stress",
            "A228",
            "A227",
            "A229",
            "A232",
            "A401",
        ],
        "title": "스프링 강선 인장강도와 허용응력",
        "titleEn": "Spring wire tensile strength and allowable stresses",
        "domain": "스프링",
        "summary": "Minimum tensile strength of common spring wires from Sut = A/d^m, with the static allowable stresses that compression, extension and torsion spring formulas need as fractions of Sut.",
        "latex": r"S_{ut}=\frac{A}{d^{m}},\quad S_{sy}=f_c S_{ut},\quad S_{su}=0.67S_{ut},\quad S_{y,\mathrm{bend}}=f_b S_{ut}",
        "sourceIds": source_ids("spring.wire-strength.v1"),
        "assumptions": [
            "A and m are the SI constants of Shigley Table 10-4 (d in mm, Sut in MPa); outside the tabulated diameter range the input is refused.",
            "compressionAllowableShear is the static maximum for compression springs with set not removed (45 % of Sut for music and cold-drawn wire, 50 % for hardened and tempered carbon and low-alloy wire, 35 % for stainless and non-ferrous). Use it as torsionalYieldStrength in spring.compression-static-design.v1.",
            "Extension-spring allowables follow Shigley Table 10-7 at the lower end of the body range (45 % for steels, 35 % for stainless and non-ferrous); hook torsion 40 % or 30 %, hook bending 75 % or 55 %.",
            "torsionSpringBendingYield is 0.78, 0.87 or 0.61 of Sut by material class, for spring.torsion-design.v1.",
            "torsionalUltimateStrength 0.67·Sut is the Ssu used in spring.compression-fatigue.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "wireDiameter": quantity("length", "m"),
            "material": choice(list(WIRE)),
        },
        "outputs": {
            "tensileStrength": quantity("stress", "Pa"),
            "compressionAllowableShear": quantity("stress", "Pa"),
            "torsionalUltimateStrength": quantity("stress", "Pa"),
            "extensionBodyAllowableShear": quantity("stress", "Pa"),
            "extensionHookAllowableShear": quantity("stress", "Pa"),
            "extensionHookAllowableBending": quantity("stress", "Pa"),
            "torsionSpringBendingYield": quantity("stress", "Pa"),
            "exponent": quantity("ratio", "1"),
            "materialClass": text_output(),
        },
        "calculate": _wire_strength,
    }
)


# --- spring.compression-static-design.v1 ----------------------------------------------------

END_TYPES = ["plain", "plain-ground", "squared", "squared-ground"]
END_COILS = {"plain": 0, "plain-ground": 1, "squared": 2, "squared-ground": 2}
STRESS_FACTORS = ["bergstrasser", "wahl"]


def _coils(inputs: dict[str, Any]) -> tuple[float | None, float | None, str | None]:
    """(active coils, total coils or None, end type or None): activeCoils directly, or totalCoils
    with endType; with both, activeCoils sets the rate and totalCoils the solid length. With
    neither the active coils are None (the rate cannot be worked out)."""
    total = None if inputs.get("totalCoils") is None else read(inputs, "totalCoils", "count")
    ends = None if inputs.get("endType") is None else read_choice(inputs, "endType", END_TYPES)
    if total is not None and ends is None:
        raise num.InputRangeError("totalCoils needs endType for the end coils and solid length.")
    if inputs.get("activeCoils") is not None:
        return read(inputs, "activeCoils", "count"), total, ends
    if total is None:
        return None, None, None
    active = total - END_COILS[ends]
    if active <= 0:
        raise num.InputRangeError(
            f"totalCoils must exceed the {END_COILS[ends]} end coils of a {ends} spring."
        )
    return active, total, ends


def _compression_static(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    wire = read(inputs, "wireDiameter", "length")
    mean = read(inputs, "meanCoilDiameter", "length")
    shear = None if inputs.get("shearModulus") is None else read(inputs, "shearModulus", "stress")
    count = _spring_count(inputs)
    factor_name = (
        "bergstrasser"
        if inputs.get("stressFactor") is None
        else read_choice(inputs, "stressFactor", STRESS_FACTORS)
    )
    ssy = (
        None
        if inputs.get("torsionalYieldStrength") is None
        else (read(inputs, "torsionalYieldStrength", "stress"))
    )
    force = read_optional(inputs, "workingForce", "force", 0.0)
    deflection = read_optional(inputs, "deflection", "length", 0.0)
    free = read_optional(inputs, "freeLength", "length", 0.0)
    if force < 0 or free < 0 or deflection < 0:
        raise num.InputRangeError("workingForce, deflection and freeLength must be at least 0.")
    if force > 0 and deflection > 0:
        raise num.InputRangeError("Give either workingForce or deflection, not both.")
    index = _index(wire, mean)
    active, total, ends = _coils(inputs)
    wahl = factor_name == "wahl"
    kb = _wahl(index) if wahl else _bergstrasser(index)
    symbol = "KW" if wahl else "KB"
    unit_stress = kb * 8 * mean / (math.pi * wire**3)  # τ per newton
    rate = None if shear is None or active is None else _rate(wire, mean, shear, active)
    if rate is None and (deflection > 0 or free > 0):
        raise num.InputRangeError(
            "deflection and freeLength need the spring rate: give shearModulus and activeCoils "
            "(or totalCoils with endType)."
        )
    if count is not None:
        force /= count
    if deflection > 0:
        force = rate * deflection
    solid = None
    if total is not None:
        solid = wire * (total + 1) if ends in ("plain", "squared") else wire * total
    working_stress = unit_stress * force
    outputs = {
        "springIndex": out("ratio", index, "1"),
        ("wahlFactor" if wahl else "bergstrasserFactor"): out("ratio", kb, "1"),
        **({} if active is None else {"activeCoils": out("count", active, "1")}),
        **({} if rate is None else {"springRate": out("linearStiffness", rate, "N/mm")}),
        **({} if solid is None else {"solidLength": out("length", solid, "mm")}),
        "workingForceUsed": out("force", force, "N"),
        "workingStress": out("stress", working_stress, "MPa"),
        **({} if rate is None else {"workingDeflection": out("length", force / rate, "mm")}),
    }
    steps = [
        step("springIndex", "D/d", "ratio", index, "1"),
        step("wahlFactor", "(4C − 1)/(4C − 4) + 0.615/C", "ratio", kb, "1")
        if wahl
        else step("bergstrasserFactor", "(4C + 2)/(4C − 3)", "ratio", kb, "1"),
    ]
    if rate is not None:
        steps.append(step("springRate", "d⁴G/(8D³Na)", "linearStiffness", rate, "N/mm"))
    if count is not None:
        outputs["totalForce"] = out("force", count * force, "N")
        if deflection == 0:
            steps.append(step("workingForceUsed", "F/n (one of n springs)", "force", force, "N"))
        if rate is not None:
            outputs["combinedSpringRate"] = out("linearStiffness", count * rate, "N/mm")
            steps.append(step("combinedSpringRate", "n·k", "linearStiffness", count * rate, "N/mm"))
    if solid is not None:
        steps.append(step("solidLength", f"Table 10-1, {ends}", "length", solid, "mm"))
    if deflection > 0:
        steps.append(step("workingForceUsed", "F = k·y", "force", force, "N"))
    steps.append(step("workingStress", f"{symbol}·8FD/(πd³)", "stress", working_stress, "MPa"))
    trace = f"C = {index:.6g}, {symbol} = {kb:.6g}, "
    if rate is not None:
        trace += f"k = {shown('linearStiffness', rate, 'N/mm')}, "
    if solid is not None:
        trace += f"Ls = {shown('length', solid, 'mm')}, "
    trace += f"τ = {shown('stress', working_stress, 'MPa')}"
    if ssy is not None:
        yield_force = ssy / unit_stress
        outputs["yieldForce"] = out("force", yield_force, "N")
        outputs["workingSafetyFactor"] = out(
            "ratio", math.inf if force == 0 else ssy / working_stress, "1"
        )
        steps.append(step("yieldForce", f"πd³Ssy/(8·{symbol}·D)", "force", yield_force, "N"))
        trace += f", Fsy = {shown('force', yield_force, 'N')}"
        if solid is not None and rate is not None:
            solid_safe = solid + yield_force / rate
            outputs["solidSafeFreeLength"] = out("length", solid_safe, "mm")
            if free == 0:
                free = solid_safe
    if free > 0 and solid is None:
        raise num.InputRangeError(
            "freeLength needs totalCoils and endType for the solid length and pitch."
        )
    if free > 0:
        if free <= solid:
            raise num.InputRangeError("freeLength must be longer than the solid length.")
        pitch = {
            "plain": (free - wire) / active,
            "plain-ground": free / (active + 1),
            "squared": (free - 3 * wire) / active,
            "squared-ground": (free - 2 * wire) / active,
        }[ends]
        solid_force = rate * (free - solid)
        solid_stress = unit_stress * solid_force
        outputs["freeLengthUsed"] = out("length", free, "mm")
        outputs["pitch"] = out("length", pitch, "mm")
        outputs["forceAtSolid"] = out("force", solid_force, "N")
        outputs["stressAtSolid"] = out("stress", solid_stress, "MPa")
        outputs["fractionalOverrun"] = out(
            "ratio", math.inf if force == 0 else solid_force / force - 1, "1"
        )
        steps.append(step("forceAtSolid", "k(L0 − Ls)", "force", solid_force, "N"))
        if ssy is not None:
            solid_safety = ssy / solid_stress
            outputs["safetyFactorAtSolid"] = out("ratio", solid_safety, "1")
            steps.append(step("safetyFactorAtSolid", "Ssy/τs", "ratio", solid_safety, "1"))
            trace += f", ns = {solid_safety:.6g}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "spring.compression-static-design.v1",
        "keywords": [
            "압축 스프링",
            "코일 스프링",
            "스프링 지수",
            "밀착 높이",
            "밀착 길이",
            "자유 길이",
            "피치",
            "전단 응력",
            "베르크스트레서",
            "안전율",
            "compression spring",
            "solid height",
            "free length",
            "pitch",
            "bergstrasser",
            "spring index",
            "와알",
            "wahl factor",
            "유효 감김수",
            "active coils",
        ],
        "title": "압축 코일 스프링 정하중 설계 (응력·밀착 길이·안전율)",
        "titleEn": "Helical compression spring static design (stress, solid length, safety)",
        "domain": "스프링",
        "summary": "Static check of a round-wire helical compression spring: Bergsträsser-corrected shear stress, rate, active coils, solid length and pitch for the chosen end type, the load that yields the wire, and the safety factors at the working load and when closed solid.",
        "latex": r"C=\frac{D}{d},\quad K_B=\frac{4C+2}{4C-3},\quad \tau=K_B\frac{8FD}{\pi d^3},\quad k=\frac{d^4G}{8D^3N_a},\quad F_s=k(L_0-L_s),\quad n_s=\frac{S_{sy}}{\tau_s}",
        "sourceIds": source_ids("spring.compression-static-design.v1"),
        "assumptions": [
            "End types follow Shigley Table 10-1: plain (no end coils), plain-ground (1), squared or closed (2), squared-ground (2); solid length d(Nt + 1) for plain and squared ends, d·Nt when ground.",
            "torsionalYieldStrength is the static allowable shear stress, for example compressionAllowableShear from spring.wire-strength.v1.",
            "freeLength defaults to the solid-safe length Ls + Fsy/k, at which closing the spring solid just reaches the allowable stress (safety factor at solid 1).",
            "Recommended: spring index 4 to 12, 3 to 15 active coils, fractional overrun to closure at least 0.15 and safety factor at solid at least 1.2.",
            "torsionalYieldStrength is optional: without it the yield force, solid-safe length and safety factors are left out, and the free-length results need freeLength. deflection may be given instead of workingForce; the force is then k·y.",
            "stressFactor chooses the stress correction: bergstrasser (the default when it is left out) KB = (4C + 2)/(4C − 3), or wahl KW = (4C − 1)/(4C − 4) + 0.615/C; both include direct shear and curvature, and Wahl gives a slightly higher stress. The factor used is returned as bergstrasserFactor or wahlFactor.",
            "Give activeCoils directly, or totalCoils with endType. With activeCoils alone, the solid length and everything that needs it (solidSafeFreeLength, pitch and the results at solid) are left out, and freeLength cannot be used; give totalCoils and endType as well to get them.",
            "shearModulus and the coils are needed only for the rate: without shearModulus, or without activeCoils and totalCoils, the stress, Bergsträsser or Wahl factor and yield force are still given, and springRate, workingDeflection, solidSafeFreeLength (and activeCoils when no coils are given) are left out; deflection and freeLength then cannot be used.",
            SPRING_COUNT_ASSUMPTION,
            "The Bergsträsser factor includes direct shear and curvature. Use spring.compression-rate.v1 for the rate alone, spring.compression-buckling.v1 for buckling, spring.surge-frequency.v1 for surge and spring.compression-fatigue.v1 for fluctuating loads.",
        ],
        "contract": contract(),
        "inputs": {
            "wireDiameter": quantity("length", "m"),
            "meanCoilDiameter": quantity("length", "m"),
            "shearModulus": quantity("stress", "Pa", required=False),
            "totalCoils": quantity("count", "1", required=False),
            "endType": choice(END_TYPES, required=False),
            "activeCoils": quantity("count", "1", required=False),
            "stressFactor": choice(STRESS_FACTORS, required=False),
            "torsionalYieldStrength": quantity("stress", "Pa", required=False),
            "workingForce": optional_quantity("force", "N", 0),
            "deflection": optional_quantity("length", "m", 0),
            "freeLength": optional_quantity("length", "m", 0),
            "springCount": quantity("count", "1", required=False),
        },
        "outputs": {
            "springIndex": quantity("ratio", "1"),
            "bergstrasserFactor": quantity("ratio", "1", required=False),
            "wahlFactor": quantity("ratio", "1", required=False),
            "activeCoils": quantity("count", "1", required=False),
            "springRate": quantity("linearStiffness", "N/m", required=False),
            "solidLength": quantity("length", "m", required=False),
            "yieldForce": quantity("force", "N", required=False),
            "solidSafeFreeLength": quantity("length", "m", required=False),
            "freeLengthUsed": quantity("length", "m", required=False),
            "pitch": quantity("length", "m", required=False),
            "forceAtSolid": quantity("force", "N", required=False),
            "stressAtSolid": quantity("stress", "Pa", required=False),
            "safetyFactorAtSolid": quantity("ratio", "1", required=False),
            "workingForceUsed": quantity("force", "N"),
            "workingStress": quantity("stress", "Pa"),
            "workingDeflection": quantity("length", "m", required=False),
            "workingSafetyFactor": quantity("ratio", "1", numericDomain=INF, required=False),
            "fractionalOverrun": quantity("ratio", "1", numericDomain=INF, required=False),
            "totalForce": quantity("force", "N", required=False),
            "combinedSpringRate": quantity("linearStiffness", "N/m", required=False),
        },
        "calculate": _compression_static,
    }
)


# --- spring.compression-buckling.v1 ---------------------------------------------------------

END_SUPPORT = {
    "flat-parallel-plates": 0.5,
    "flat-plate-and-pivot": 0.707,
    "both-pivoted": 1.0,
    "clamped-free": 2.0,
}


def _buckling(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    free = read(inputs, "freeLength", "length")
    mean = read(inputs, "meanCoilDiameter", "length")
    modulus = read(inputs, "elasticModulus", "stress")
    shear = read(inputs, "shearModulus", "stress")
    support = read_choice(inputs, "endSupport", list(END_SUPPORT))
    working = read_optional(inputs, "workingDeflection", "length", 0.0)
    if shear >= modulus:
        raise num.InputRangeError("shearModulus must be smaller than elasticModulus.")
    if working < 0:
        raise num.InputRangeError("workingDeflection must be at least 0.")
    alpha = END_SUPPORT[support]
    slenderness = alpha * free / mean
    c1 = modulus / (2 * (modulus - shear))
    c2 = 2 * math.pi**2 * (modulus - shear) / (2 * shear + modulus)
    limit = math.pi * mean / alpha * math.sqrt(2 * (modulus - shear) / (2 * shear + modulus))
    ratio = c2 / slenderness**2
    critical = math.inf if ratio >= 1 else free * c1 * (1 - math.sqrt(1 - ratio))
    margin = math.inf if working == 0 else critical / working
    outputs = {
        "endConditionConstant": out("ratio", alpha, "1"),
        "effectiveSlenderness": out("ratio", slenderness, "1"),
        "stableFreeLengthLimit": out("length", limit, "mm"),
        "criticalDeflection": out("length", critical, "mm"),
        "deflectionMargin": out("ratio", margin, "1"),
        "absolutelyStable": text_value("yes" if ratio >= 1 else "no"),
    }
    steps = [
        step("effectiveSlenderness", "α·L0/D", "ratio", slenderness, "1"),
        step("stableFreeLengthLimit", "πD/α·√(2(E − G)/(2G + E))", "length", limit, "mm"),
        step("criticalDeflection", "L0·C1'[1 − √(1 − C2'/λ²)]", "length", critical, "mm"),
    ]
    trace = (
        f"λ = {slenderness:.6g}, C1' = {c1:.6g}, C2' = {c2:.6g}, "
        f"L0,max = {shown('length', limit, 'mm')}, ycr = {shown('length', critical, 'mm')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "spring.compression-buckling.v1",
        "keywords": [
            "스프링 좌굴",
            "압축 스프링",
            "임계 처짐",
            "세장비",
            "단말 조건",
            "spring buckling",
            "critical deflection",
            "slenderness",
            "end condition",
            "stability",
        ],
        "title": "압축 코일 스프링 좌굴 (임계 처짐·안정 자유 길이)",
        "titleEn": "Helical compression spring buckling (critical deflection, stable free length)",
        "domain": "스프링",
        "summary": "Buckling check of a helical compression spring: the deflection at which it buckles for the chosen end support, and the free length below which it cannot buckle at all.",
        "latex": r"\lambda_{\mathrm{eff}}=\frac{\alpha L_0}{D},\quad y_{cr}=L_0C_1'\left[1-\sqrt{1-\frac{C_2'}{\lambda_{\mathrm{eff}}^2}}\right],\quad C_1'=\frac{E}{2(E-G)},\quad C_2'=\frac{2\pi^2(E-G)}{2G+E},\quad L_0<\frac{\pi D}{\alpha}\sqrt{\frac{2(E-G)}{2G+E}}",
        "sourceIds": source_ids("spring.compression-buckling.v1"),
        "assumptions": [
            "End support constants from Shigley Table 10-2: flat-parallel-plates 0.5 (squared and ground ends between parallel plates), flat-plate-and-pivot 0.707, both-pivoted 1, clamped-free 2.",
            "When C2'/λ² is 1 or more the spring is absolutely stable and criticalDeflection is infinite; for steel the free-length limit is about 2.63·D/α.",
            "deflectionMargin compares the critical deflection with workingDeflection (default 0, giving infinity); keep it well above 1 or guide the spring on a rod or in a bore.",
        ],
        "contract": contract(),
        "inputs": {
            "freeLength": quantity("length", "m"),
            "meanCoilDiameter": quantity("length", "m"),
            "elasticModulus": quantity("stress", "Pa"),
            "shearModulus": quantity("stress", "Pa"),
            "endSupport": choice(list(END_SUPPORT)),
            "workingDeflection": optional_quantity("length", "m", 0),
        },
        "outputs": {
            "endConditionConstant": quantity("ratio", "1"),
            "effectiveSlenderness": quantity("ratio", "1"),
            "stableFreeLengthLimit": quantity("length", "m"),
            "criticalDeflection": quantity("length", "m", numericDomain=INF),
            "deflectionMargin": quantity("ratio", "1", numericDomain=INF),
            "absolutelyStable": text_output(),
        },
        "calculate": _buckling,
    }
)


# --- spring.surge-frequency.v1 --------------------------------------------------------------

SURGE_ENDS = {"both-ends-on-plates": 0.5, "one-end-free": 0.25}


def _surge(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    wire = read(inputs, "wireDiameter", "length")
    mean = read(inputs, "meanCoilDiameter", "length")
    active = read(inputs, "activeCoils", "count")
    shear = read(inputs, "shearModulus", "stress")
    density = read(inputs, "density", "density")
    ends = read_choice(inputs, "endCondition", list(SURGE_ENDS))
    excitation = read_optional(inputs, "excitationFrequency", "frequency", 0.0)
    if excitation < 0:
        raise num.InputRangeError("excitationFrequency must be at least 0.")
    _index(wire, mean)
    rate = _rate(wire, mean, shear, active)
    mass = math.pi**2 * wire**2 * mean * active * density / 4
    frequency = SURGE_ENDS[ends] * math.sqrt(rate / mass)
    outputs = {
        "springRate": out("linearStiffness", rate, "N/mm"),
        "activeCoilMass": out("mass", mass, "g"),
        "surgeFrequency": out("frequency", frequency, "Hz"),
    }
    # The ratio to the excitation only for an excitation frequency that was given.
    if excitation > 0:
        outputs["frequencyRatio"] = out("ratio", frequency / excitation, "1")
    outputs["maximumExcitationFrequency"] = out("frequency", frequency / 20, "Hz")
    steps = [
        step("springRate", "d⁴G/(8D³Na)", "linearStiffness", rate, "N/mm"),
        step("activeCoilMass", "π²d²D·Na·ρ/4", "mass", mass, "g"),
        step("surgeFrequency", f"{SURGE_ENDS[ends]:g}·√(k/m)", "frequency", frequency, "Hz"),
    ]
    trace = (
        f"k = {shown('linearStiffness', rate, 'N/mm')}, m = {shown('mass', mass, 'g')}, "
        f"f = {shown('frequency', frequency, 'Hz')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "spring.surge-frequency.v1",
        "keywords": [
            "서징",
            "스프링 고유진동수",
            "공진",
            "밸브 스프링",
            "surge",
            "natural frequency",
            "spring resonance",
            "critical frequency",
        ],
        "title": "코일 스프링 서징 고유진동수",
        "titleEn": "Helical spring surge (natural) frequency",
        "domain": "스프링",
        "summary": "Fundamental surge frequency of a helical spring, from its rate and the mass of its active coils, with both ends on flat parallel plates or one end on a plate and the other free.",
        "latex": r"k=\frac{d^4G}{8D^3N_a},\quad m=\frac{\pi^2d^2DN_a\rho}{4},\quad f=\frac{1}{2}\sqrt{\frac{k}{m}}\ \text{(both ends on plates)},\quad f=\frac{1}{4}\sqrt{\frac{k}{m}}\ \text{(one end free)}",
        "sourceIds": source_ids("spring.surge-frequency.v1"),
        "assumptions": [
            "both-ends-on-plates covers a spring held between two flat parallel plates, one of which may drive it (a valve or cam follower spring); one-end-free has one end against a plate that drives it and the other end free.",
            "Only the active coils count as moving mass; end coils, retainers and the moved load are not included.",
            "Keep the surge frequency at least 15 to 20 times the forcing frequency; maximumExcitationFrequency gives f/20 and frequencyRatio compares with excitationFrequency, given only when an excitation frequency is given.",
            "Steel wire density is about 7850 kg/m³.",
        ],
        "contract": contract(),
        "inputs": {
            "wireDiameter": quantity("length", "m"),
            "meanCoilDiameter": quantity("length", "m"),
            "activeCoils": quantity("count", "1"),
            "shearModulus": quantity("stress", "Pa"),
            "density": quantity("density", "kg/m³"),
            "endCondition": choice(list(SURGE_ENDS)),
            "excitationFrequency": quantity("frequency", "Hz", required=False),
        },
        "outputs": {
            "springRate": quantity("linearStiffness", "N/m"),
            "activeCoilMass": quantity("mass", "kg"),
            "surgeFrequency": quantity("frequency", "Hz"),
            "frequencyRatio": quantity("ratio", "1", required=False),
            "maximumExcitationFrequency": quantity("frequency", "Hz"),
        },
        "calculate": _surge,
    }
)


# --- spring.compression-fatigue.v1 ----------------------------------------------------------

ZIMMERLI = {"unpeened": (35e3 * PSI, 55e3 * PSI), "peened": (57.5e3 * PSI, 77.5e3 * PSI)}
SPRING_CRITERIA = ["gerber", "goodman", "sines"]


def _compression_fatigue(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    wire = read(inputs, "wireDiameter", "length")
    mean = read(inputs, "meanCoilDiameter", "length")
    fmax = read(inputs, "maximumForce", "force")
    fmin = read(inputs, "minimumForce", "force", minimum="non-negative")
    # Without Sut the stresses are the answer; the strengths and safety factor need it.
    has_sut = inputs.get("tensileStrength") is not None
    sut = read(inputs, "tensileStrength", "stress") if has_sut else None
    surface = read_choice(inputs, "surface", list(ZIMMERLI))
    criterion = read_choice(inputs, "criterion", SPRING_CRITERIA)
    if fmin > fmax:
        raise num.InputRangeError("minimumForce must not exceed maximumForce.")
    count = _spring_count(inputs)
    if count is not None:
        fmax, fmin = fmax / count, fmin / count
    if wire >= 0.010:
        raise num.InputRangeError("Zimmerli data cover spring wire under 10 mm only.")
    index = _index(wire, mean)
    kb = _bergstrasser(index)
    fa = (fmax - fmin) / 2
    fm = (fmax + fmin) / 2
    unit = kb * 8 * mean / (math.pi * wire**3)
    tau_a = unit * fa
    tau_m = unit * fm
    if sut is None:
        outputs = {
            "bergstrasserFactor": out("ratio", kb, "1"),
            "alternatingStress": out("stress", tau_a, "MPa"),
            "meanStress": out("stress", tau_m, "MPa"),
            "maximumStress": out("stress", unit * fmax, "MPa"),
        }
        if count is not None:
            outputs["maximumForcePerSpring"] = out("force", fmax, "N")
            outputs["minimumForcePerSpring"] = out("force", fmin, "N")
        steps = [
            step("bergstrasserFactor", "(4C + 2)/(4C − 3)", "ratio", kb, "1"),
            step("alternatingStress", "KB·8FaD/(πd³)", "stress", tau_a, "MPa"),
            step("meanStress", "KB·8FmD/(πd³)", "stress", tau_m, "MPa"),
        ]
        trace = f"τa = {shown('stress', tau_a, 'MPa')}, τm = {shown('stress', tau_m, 'MPa')}"
        return result(outputs, steps, trace)
    ssu = 0.67 * sut
    zsa, zsm = ZIMMERLI[surface]
    if zsm >= ssu:
        raise num.InputRangeError("tensileStrength is too low for the Zimmerli data (Ssm ≥ Ssu).")
    r = tau_a / tau_m
    if criterion == "gerber":
        sse = zsa / (1 - (zsm / ssu) ** 2)
        ssa = (
            r**2 * ssu**2 / (2 * sse) * (-1 + math.sqrt(1 + (2 * sse / (r * ssu)) ** 2))
            if r > 0
            else 0.0
        )
    elif criterion == "goodman":
        sse = zsa / (1 - zsm / ssu)
        ssa = r * sse * ssu / (r * ssu + sse)
    else:
        sse = zsa
        ssa = zsa
    nf = math.inf if tau_a == 0 else ssa / tau_a
    outputs = {
        "bergstrasserFactor": out("ratio", kb, "1"),
        "alternatingStress": out("stress", tau_a, "MPa"),
        "meanStress": out("stress", tau_m, "MPa"),
        "torsionalUltimateStrength": out("stress", ssu, "MPa"),
        "enduranceIntercept": out("stress", sse, "MPa"),
        "alternatingStrength": out("stress", ssa, "MPa"),
        "fatigueSafetyFactor": out("ratio", nf, "1"),
        "maximumStress": out("stress", unit * fmax, "MPa"),
    }
    if count is not None:
        outputs["maximumForcePerSpring"] = out("force", fmax, "N")
        outputs["minimumForcePerSpring"] = out("force", fmin, "N")
    steps = [
        step("bergstrasserFactor", "(4C + 2)/(4C − 3)", "ratio", kb, "1"),
        step("alternatingStress", "KB·8FaD/(πd³)", "stress", tau_a, "MPa"),
        step("meanStress", "KB·8FmD/(πd³)", "stress", tau_m, "MPa"),
        step("enduranceIntercept", f"Zimmerli, {criterion}", "stress", sse, "MPa"),
        step("alternatingStrength", f"{criterion} on r = τa/τm", "stress", ssa, "MPa"),
        step("fatigueSafetyFactor", "Ssa/τa", "ratio", nf, "1"),
    ]
    trace = (
        f"τa = {shown('stress', tau_a, 'MPa')}, τm = {shown('stress', tau_m, 'MPa')}, "
        f"Ssa = {shown('stress', ssa, 'MPa')}, nf = {nf:.6g} ({criterion})"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "spring.compression-fatigue.v1",
        "keywords": [
            "스프링 피로",
            "압축 스프링",
            "피로 안전율",
            "짐머리",
            "쇼트피닝",
            "굿맨",
            "거버",
            "spring fatigue",
            "zimmerli",
            "shot peened",
            "goodman",
            "gerber",
            "sines",
        ],
        "title": "압축 코일 스프링 피로 안전율 (Zimmerli)",
        "titleEn": "Helical compression spring fatigue safety factor (Zimmerli data)",
        "domain": "스프링",
        "summary": "Infinite-life fatigue safety factor of a steel helical compression spring cycling between two loads, from Zimmerli's endurance data for unpeened or shot-peened wire with the Gerber, Goodman or Sines criterion.",
        "latex": r"\tau_{a,m}=K_B\frac{8F_{a,m}D}{\pi d^3},\quad S_{su}=0.67S_{ut},\quad \text{Gerber: }S_{se}=\frac{S_{sa}'}{1-(S_{sm}'/S_{su})^2},\ S_{sa}=\frac{r^2S_{su}^2}{2S_{se}}\left[-1+\sqrt{1+\left(\frac{2S_{se}}{rS_{su}}\right)^2}\right],\quad n_f=\frac{S_{sa}}{\tau_a}",
        "sourceIds": source_ids("spring.compression-fatigue.v1"),
        "assumptions": [
            "Zimmerli endurance components: unpeened Ssa' = 35 kpsi (241 MPa) with Ssm' = 55 kpsi (379 MPa); peened 57.5 kpsi (398 MPa) with 77.5 kpsi (534 MPa). They hold for steel spring wire under 10 mm whatever its strength; larger wire is refused.",
            "tensileStrength is the wire's Sut, for example from spring.wire-strength.v1; Ssu = 0.67·Sut.",
            "The load line is radial (r = τa/τm constant). Goodman: Sse = Ssa'/(1 − Ssm'/Ssu), Ssa = r·Sse·Ssu/(r·Ssu + Sse). Sines ignores the mean stress and uses Ssa = Ssa'.",
            "Check the static case and the stress at solid with spring.compression-static-design.v1; maximumStress is the stress at maximumForce.",
            "springCount is optional, for several identical springs side by side (in parallel) that share the load equally: maximumForce and minimumForce are then the total loads, each spring carries 1/n of them (maximumForcePerSpring, minimumForcePerSpring) and the stresses and safety factor are those of one spring.",
            "tensileStrength is optional when only the stresses are wanted: without it the alternating, mean and maximum stresses are given, and torsionalUltimateStrength, enduranceIntercept, alternatingStrength and fatigueSafetyFactor, which need Sut, are left out.",
        ],
        "contract": contract(),
        "inputs": {
            "wireDiameter": quantity("length", "m"),
            "meanCoilDiameter": quantity("length", "m"),
            "maximumForce": quantity("force", "N"),
            "minimumForce": quantity("force", "N"),
            "tensileStrength": quantity("stress", "Pa", required=False),
            "surface": choice(list(ZIMMERLI)),
            "criterion": choice(SPRING_CRITERIA),
            "springCount": quantity("count", "1", required=False),
        },
        "outputs": {
            "bergstrasserFactor": quantity("ratio", "1"),
            "alternatingStress": quantity("stress", "Pa"),
            "meanStress": quantity("stress", "Pa"),
            "torsionalUltimateStrength": quantity("stress", "Pa", required=False),
            "enduranceIntercept": quantity("stress", "Pa", required=False),
            "alternatingStrength": quantity("stress", "Pa", required=False),
            "fatigueSafetyFactor": quantity("ratio", "1", required=False, numericDomain=INF),
            "maximumStress": quantity("stress", "Pa"),
            "maximumForcePerSpring": quantity("force", "N", required=False),
            "minimumForcePerSpring": quantity("force", "N", required=False),
        },
        "calculate": _compression_fatigue,
    }
)


# --- spring.extension-design.v1 -------------------------------------------------------------


def _extension(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    wire = read(inputs, "wireDiameter", "length")
    mean = read(inputs, "meanCoilDiameter", "length")
    body = read(inputs, "bodyCoils", "count")
    shear = read(inputs, "shearModulus", "stress")
    modulus = read(inputs, "elasticModulus", "stress")
    # Without the loads the rate and lengths are the answer: the initial tension feeds only
    # its stress and the loaded length, the maximum force only the stresses and deflection.
    has_initial = inputs.get("initialTension") is not None
    has_force = inputs.get("maximumForce") is not None
    initial = (
        read(inputs, "initialTension", "force", minimum="non-negative") if has_initial else 0.0
    )
    force = read(inputs, "maximumForce", "force") if has_force else 0.0
    count = _spring_count(inputs)
    if count is not None:
        force /= count
    r1 = None if inputs.get("hookBendRadius") is None else read(inputs, "hookBendRadius", "length")
    r2 = (
        None
        if inputs.get("hookTorsionRadius") is None
        else read(inputs, "hookTorsionRadius", "length")
    )
    sut = (
        None if inputs.get("tensileStrength") is None else read(inputs, "tensileStrength", "stress")
    )
    f_body = read_optional(inputs, "bodyAllowableFraction", "ratio", 0.45)
    f_hook_t = read_optional(inputs, "hookTorsionFraction", "ratio", 0.40)
    f_hook_b = read_optional(inputs, "hookBendingFraction", "ratio", 0.75)
    for name, value in (
        ("bodyAllowableFraction", f_body),
        ("hookTorsionFraction", f_hook_t),
        ("hookBendingFraction", f_hook_b),
    ):
        if not 0 < value <= 1:
            raise num.InputRangeError(f"{name} must be above 0 and at most 1.")
    index = _index(wire, mean)
    c1 = None if r1 is None else 2 * r1 / wire
    c2 = None if r2 is None else 2 * r2 / wire
    if (c1 is not None and c1 <= 1.5) or (c2 is not None and c2 <= 1.5):
        raise num.InputRangeError("Hook radii must exceed 0.75·wireDiameter (2r/d above 1.5).")
    kb = _bergstrasser(index)
    active = body + shear / modulus
    rate = _rate(wire, mean, shear, active)
    free = (2 * index - 1 + body) * wire
    deflection = max(0.0, (force - initial) / rate)
    tau_i = 8 * initial * mean / (math.pi * wire**3)
    centre = 33500 / math.exp(0.105 * index) * PSI
    band = 1000 * (4 - (index - 3) / 6.5) * PSI
    tau_body = kb * 8 * force * mean / (math.pi * wire**3)
    outputs = {
        "springIndex": out("ratio", index, "1"),
        "bergstrasserFactor": out("ratio", kb, "1"),
        "activeCoils": out("count", active, "1"),
        "springRate": out("linearStiffness", rate, "N/mm"),
        "freeLength": out("length", free, "mm"),
        "deflection": out("length", deflection, "mm"),
        "loadedLength": out("length", free + deflection, "mm"),
        "initialStress": out("stress", tau_i, "MPa"),
        "preferredInitialStressMinimum": out("stress", centre - band, "MPa"),
        "preferredInitialStressMaximum": out("stress", centre + band, "MPa"),
        "bodyStress": out("stress", tau_body, "MPa"),
    }
    steps = [
        step("activeCoils", "Nb + G/E", "count", active, "1"),
        step("springRate", "d⁴G/(8D³Na)", "linearStiffness", rate, "N/mm"),
        step("freeLength", "(2C − 1 + Nb)d", "length", free, "mm"),
        step("initialStress", "8FiD/(πd³)", "stress", tau_i, "MPa"),
        step("bodyStress", "KB·8FD/(πd³)", "stress", tau_body, "MPa"),
    ]
    trace = (
        f"k = {shown('linearStiffness', rate, 'N/mm')}, τi = {shown('stress', tau_i, 'MPa')}, "
        f"τ = {shown('stress', tau_body, 'MPa')}"
    )
    if not (has_initial and has_force):
        dropped = set() if has_force else {"bodyStress"}
        dropped |= {"deflection", "loadedLength"}
        if not has_initial:
            dropped.add("initialStress")
        for name in dropped:
            outputs.pop(name)
        steps = [entry for entry in steps if entry["label"] not in dropped]
        trace = f"k = {shown('linearStiffness', rate, 'N/mm')}" + (
            f", τi = {shown('stress', tau_i, 'MPa')}" if has_initial else ""
        )
        trace += f", τ = {shown('stress', tau_body, 'MPa')}" if has_force else ""
    if not has_force:
        if count is not None:
            outputs["combinedSpringRate"] = out("linearStiffness", count * rate, "N/mm")
            steps.append(step("combinedSpringRate", "n·k", "linearStiffness", count * rate, "N/mm"))
        return result(outputs, steps, trace)
    if sut is not None:
        outputs["bodySafetyFactor"] = out("ratio", f_body * sut / tau_body, "1")
    if c1 is not None:
        k_a = (4 * c1**2 - c1 - 1) / (4 * c1 * (c1 - 1))
        sigma_a = force * (k_a * 16 * mean / (math.pi * wire**3) + 4 / (math.pi * wire**2))
        outputs["hookBendingStress"] = out("stress", sigma_a, "MPa")
        if sut is not None:
            outputs["hookBendingSafetyFactor"] = out("ratio", f_hook_b * sut / sigma_a, "1")
        steps.append(
            step("hookBendingStress", "F[(K)A·16D/(πd³) + 4/(πd²)]", "stress", sigma_a, "MPa")
        )
        trace += f", σA = {shown('stress', sigma_a, 'MPa')}"
    if c2 is not None:
        k_b = (4 * c2 - 1) / (4 * c2 - 4)
        tau_b = k_b * 8 * force * mean / (math.pi * wire**3)
        outputs["hookTorsionStress"] = out("stress", tau_b, "MPa")
        if sut is not None:
            outputs["hookTorsionSafetyFactor"] = out("ratio", f_hook_t * sut / tau_b, "1")
        steps.append(step("hookTorsionStress", "(K)B·8FD/(πd³)", "stress", tau_b, "MPa"))
        trace += f", τB = {shown('stress', tau_b, 'MPa')}"
    if count is not None:
        outputs["maximumForcePerSpring"] = out("force", force, "N")
        outputs["combinedSpringRate"] = out("linearStiffness", count * rate, "N/mm")
        steps.append(step("combinedSpringRate", "n·k", "linearStiffness", count * rate, "N/mm"))
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "spring.extension-design.v1",
        "keywords": [
            "인장 스프링",
            "인장 코일 스프링",
            "초기 장력",
            "훅",
            "고리",
            "extension spring",
            "tension spring",
            "initial tension",
            "hook stress",
            "close-wound",
        ],
        "title": "인장 코일 스프링 설계 (초기 장력·훅 응력)",
        "titleEn": "Helical extension spring design (initial tension, hook stresses)",
        "domain": "스프링",
        "summary": "Static check of a close-wound helical extension spring with full-loop hooks: rate, free length inside the hooks, initial-tension stress against the preferred range, body shear stress, and the bending and torsion stresses in the hooks with their safety factors.",
        "latex": r"N_a=N_b+\frac{G}{E},\quad k=\frac{d^4G}{8D^3N_a},\quad F=F_i+ky,\quad \sigma_A=F\left[(K)_A\frac{16D}{\pi d^3}+\frac{4}{\pi d^2}\right],\quad (K)_A=\frac{4C_1^2-C_1-1}{4C_1(C_1-1)},\quad \tau_B=(K)_B\frac{8FD}{\pi d^3},\quad (K)_B=\frac{4C_2-1}{4C_2-4}",
        "sourceIds": source_ids("spring.extension-design.v1"),
        "assumptions": [
            "hookBendRadius r1 is the mean radius of the hook loop (bending at its base, point A); hookTorsionRadius r2 is the bend radius where the hook leaves the body (torsion, point B). C1 = 2r1/d, C2 = 2r2/d.",
            "Free length is measured inside the hooks, L0 = 2(D − d) + (Nb + 1)d; the hooks add G/E to the active coils.",
            "The preferred initial stress range is Shigley's empirical band 33 500/exp(0.105C) ± 1000(4 − (C − 3)/6.5) psi, uncorrected for curvature.",
            "Allowable fractions default to Shigley Table 10-7 for cold-drawn or hardened and tempered steels: body 0.45·Sut, hook torsion 0.40·Sut, hook bending 0.75·Sut; for stainless or non-ferrous wire use 0.35, 0.30 and 0.55 (spring.wire-strength.v1 gives these stresses).",
            "Below the initial tension the spring does not extend, so deflection is 0.",
            "hookBendRadius, hookTorsionRadius and tensileStrength are optional: without a hook radius the stress at that hook (and its safety factor) is left out, and without tensileStrength the safety factors are left out; the rate, lengths and body stress are still given.",
            "springCount is optional, for several identical extension springs side by side (in parallel) that share the load equally: maximumForce is then the total load, each spring carries 1/n of it (maximumForcePerSpring), the stresses, deflection and lengths are those of one spring, and combinedSpringRate = n·k.",
            "initialTension and maximumForce are optional when only the rate and lengths are wanted: without maximumForce the body and hook stresses, their safety factors, deflection, loadedLength and maximumForcePerSpring are left out; without initialTension initialStress, deflection and loadedLength are left out.",
        ],
        "contract": contract(),
        "inputs": {
            "wireDiameter": quantity("length", "m"),
            "meanCoilDiameter": quantity("length", "m"),
            "bodyCoils": quantity("count", "1"),
            "shearModulus": quantity("stress", "Pa"),
            "elasticModulus": quantity("stress", "Pa"),
            "initialTension": quantity("force", "N", required=False),
            "maximumForce": quantity("force", "N", required=False),
            "hookBendRadius": quantity("length", "m", required=False),
            "hookTorsionRadius": quantity("length", "m", required=False),
            "tensileStrength": quantity("stress", "Pa", required=False),
            "springCount": quantity("count", "1", required=False),
            "bodyAllowableFraction": optional_quantity("ratio", "1", 0.45),
            "hookTorsionFraction": optional_quantity("ratio", "1", 0.40),
            "hookBendingFraction": optional_quantity("ratio", "1", 0.75),
        },
        "outputs": {
            "springIndex": quantity("ratio", "1"),
            "bergstrasserFactor": quantity("ratio", "1"),
            "activeCoils": quantity("count", "1"),
            "springRate": quantity("linearStiffness", "N/m"),
            "freeLength": quantity("length", "m"),
            "deflection": quantity("length", "m", required=False),
            "loadedLength": quantity("length", "m", required=False),
            "initialStress": quantity("stress", "Pa", required=False),
            "preferredInitialStressMinimum": quantity("stress", "Pa"),
            "preferredInitialStressMaximum": quantity("stress", "Pa"),
            "bodyStress": quantity("stress", "Pa", required=False),
            "bodySafetyFactor": quantity("ratio", "1", required=False),
            "hookBendingStress": quantity("stress", "Pa", required=False),
            "hookBendingSafetyFactor": quantity("ratio", "1", required=False),
            "hookTorsionStress": quantity("stress", "Pa", required=False),
            "hookTorsionSafetyFactor": quantity("ratio", "1", required=False),
            "maximumForcePerSpring": quantity("force", "N", required=False),
            "combinedSpringRate": quantity("linearStiffness", "N/m", required=False),
        },
        "calculate": _extension,
    }
)


# --- spring.torsion-design.v1 ---------------------------------------------------------------


def _torsion_spring(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    wire = read(inputs, "wireDiameter", "length")
    mean = read(inputs, "meanCoilDiameter", "length")
    body = read(inputs, "bodyTurns", "count")
    modulus = read(inputs, "elasticModulus", "stress")
    # Without the moment the spring's rate (and its yield moment) is the answer.
    has_moment = inputs.get("moment") is not None
    moment = read(inputs, "moment", "torque") if has_moment else 0.0
    sy = (
        None
        if inputs.get("bendingYieldStrength") is None
        else read(inputs, "bendingYieldStrength", "stress")
    )
    l1 = read_optional(inputs, "endLength1", "length", 0.0)
    l2 = read_optional(inputs, "endLength2", "length", 0.0)
    pin = read_optional(inputs, "pinDiameter", "length", 0.0)
    if l1 < 0 or l2 < 0 or pin < 0:
        raise num.InputRangeError("endLength1, endLength2 and pinDiameter must be at least 0.")
    index = _index(wire, mean)
    ki = (4 * index**2 - index - 1) / (4 * index * (index - 1))
    unit = ki * 32 / (math.pi * wire**3)
    stress = unit * moment
    active = body + (l1 + l2) / (3 * math.pi * mean)
    per_turn = wire**4 * modulus / (10.8 * mean * active)
    stiffness = per_turn / (2 * math.pi)
    rotation = moment / stiffness
    body_turns = 10.8 * moment * mean * body / (wire**4 * modulus)
    loaded = body * mean / (body + body_turns)
    inside = loaded - wire
    clearance = inside - pin
    if pin > 0 and pin >= mean - wire:
        raise num.InputRangeError("pinDiameter must be smaller than the unloaded inside diameter.")
    outputs = {
        "springIndex": out("ratio", index, "1"),
        "stressCorrectionFactor": out("ratio", ki, "1"),
        "bendingStress": out("stress", stress, "MPa"),
        **(
            {}
            if sy is None
            else {
                "yieldMoment": out("torque", sy / unit, "N·mm"),
                "safetyFactor": out("ratio", sy / stress, "1"),
            }
        ),
        "activeTurns": out("count", active, "1"),
        "torsionalStiffness": out("torsionalStiffness", stiffness, "N·mm/rad"),
        "torquePerTurn": out("torque", per_turn, "N·mm"),
        "angularDeflection": out("angle", rotation, "deg"),
        "bodyAngularDeflection": out("angle", body_turns * 2 * math.pi, "deg"),
        "loadedMeanDiameter": out("length", loaded, "mm"),
        "loadedInsideDiameter": out("length", inside, "mm"),
        "pinClearance": out("length", clearance, "mm"),
    }
    steps = [
        step("stressCorrectionFactor", "(4C² − C − 1)/(4C(C − 1))", "ratio", ki, "1"),
        step("bendingStress", "Ki·32M/(πd³)", "stress", stress, "MPa"),
        step("activeTurns", "Nb + (l1 + l2)/(3πD)", "count", active, "1"),
        step("torquePerTurn", "d⁴E/(10.8·D·Na)", "torque", per_turn, "N·mm"),
        step("angularDeflection", "M/k", "angle", rotation, "deg"),
        step("loadedMeanDiameter", "Nb·D/(Nb + θc')", "length", loaded, "mm"),
    ]
    if not has_moment:
        for name in _TORSION_LOAD_OUTPUTS:
            outputs.pop(name, None)
        steps = [entry for entry in steps if entry["label"] not in _TORSION_LOAD_OUTPUTS]
        trace = f"Ki = {ki:.6g}, Na = {active:.6g}, k' = {shown('torque', per_turn, 'N·mm')}/turn"
        return result(outputs, steps, trace)
    trace = (
        f"Ki = {ki:.6g}, σ = {shown('stress', stress, 'MPa')}, Na = {active:.6g}, "
        f"k' = {shown('torque', per_turn, 'N·mm')}/turn, θ = {shown('angle', rotation, 'deg')}"
    )
    return result(outputs, steps, trace)


# Torsion-spring outputs that need the applied moment.
_TORSION_LOAD_OUTPUTS = (
    "bendingStress",
    "safetyFactor",
    "angularDeflection",
    "bodyAngularDeflection",
    "loadedMeanDiameter",
    "loadedInsideDiameter",
    "pinClearance",
)


register_formula(
    {
        "id": "spring.torsion-design.v1",
        "keywords": [
            "비틀림 스프링",
            "토션 스프링",
            "비틀림 코일 스프링",
            "각도 강성",
            "굽힘 응력",
            "torsion spring",
            "torsional spring rate",
            "angular deflection",
            "coil diameter",
            "pin clearance",
        ],
        "title": "비틀림 코일 스프링 설계 (굽힘 응력·각 강성)",
        "titleEn": "Helical torsion spring design (bending stress, angular rate)",
        "domain": "스프링",
        "summary": "Static check of a round-wire helical torsion spring: inner-fibre bending stress with the curvature factor Ki, angular rate and rotation including the straight ends, and the smaller coil diameter and pin clearance under load.",
        "latex": r"K_i=\frac{4C^2-C-1}{4C(C-1)},\quad \sigma=K_i\frac{32M}{\pi d^3},\quad N_a=N_b+\frac{l_1+l_2}{3\pi D},\quad k'=\frac{d^4E}{10.8DN_a},\quad \theta_c'=\frac{10.8MDN_b}{d^4E},\quad D'=\frac{N_bD}{N_b+\theta_c'}",
        "sourceIds": source_ids("spring.torsion-design.v1"),
        "assumptions": [
            "The moment winds the coils tighter (the usual way to load a torsion spring), which shrinks the coil diameter; the inner-fibre factor Ki then governs.",
            "The rate uses 10.8 instead of the theoretical 10.2 (= 64/2π) to allow for friction between coils and with the arbor, as Shigley recommends; torsionalStiffness is that per-turn rate divided by 2π.",
            "endLength1 and endLength2 are the straight tangent ends (default 0); they add (l1 + l2)/(3πD) turns.",
            "bendingYieldStrength is the wire's bending yield, for example torsionSpringBendingYield from spring.wire-strength.v1; yieldMoment is the moment at which the stress reaches it. It is optional: without it yieldMoment and safetyFactor are left out and the stress and rates are still given.",
            "pinDiameter (default 0) gives pinClearance = D' − d − Dp; with no pin the clearance equals the loaded inside diameter. Fatigue is not covered.",
            "moment is optional: without it the spring index, Ki, active turns, angular rates and yieldMoment are given, and bendingStress, safetyFactor, the angular deflections, the loaded diameters and pinClearance, which need the moment, are left out.",
        ],
        "contract": contract(),
        "inputs": {
            "wireDiameter": quantity("length", "m"),
            "meanCoilDiameter": quantity("length", "m"),
            "bodyTurns": quantity("count", "1"),
            "elasticModulus": quantity("stress", "Pa"),
            "moment": quantity("torque", "N·m", required=False),
            "bendingYieldStrength": quantity("stress", "Pa", required=False),
            "endLength1": optional_quantity("length", "m", 0),
            "endLength2": optional_quantity("length", "m", 0),
            "pinDiameter": optional_quantity("length", "m", 0),
        },
        "outputs": {
            "springIndex": quantity("ratio", "1"),
            "stressCorrectionFactor": quantity("ratio", "1"),
            "bendingStress": quantity("stress", "Pa", required=False),
            "yieldMoment": quantity("torque", "N·m", required=False),
            "safetyFactor": quantity("ratio", "1", required=False),
            "activeTurns": quantity("count", "1"),
            "torsionalStiffness": quantity("torsionalStiffness", "N·m/rad"),
            "torquePerTurn": quantity("torque", "N·m"),
            "angularDeflection": quantity("angle", "rad", required=False),
            "bodyAngularDeflection": quantity("angle", "rad", required=False),
            "loadedMeanDiameter": quantity("length", "m", required=False),
            "loadedInsideDiameter": quantity("length", "m", required=False),
            "pinClearance": quantity("length", "m", required=False),
        },
        "calculate": _torsion_spring,
    }
)


# --- fit.interference-pressure.v1 -----------------------------------------------------------


def _poisson(inputs: dict[str, Any], name: str) -> float:
    value = read(inputs, name, "ratio", minimum="non-negative")
    if value >= 0.5:
        raise num.InputRangeError(f"{name} must be at least 0 and below 0.5.")
    return value


def _von_mises(tangential: float, radial: float) -> float:
    return math.sqrt(tangential**2 - tangential * radial + radial**2)


def _interference(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    d = read(inputs, "fitDiameter", "length")
    hub_od = read(inputs, "hubOuterDiameter", "length")
    shaft_id = read_optional(inputs, "shaftInnerDiameter", "length", 0.0)
    delta = read(inputs, "diametralInterference", "length")
    e_hub = read(inputs, "hubElasticModulus", "stress")
    nu_hub = _poisson(inputs, "hubPoissonRatio")
    e_shaft = read(inputs, "shaftElasticModulus", "stress")
    nu_shaft = _poisson(inputs, "shaftPoissonRatio")
    # The holding capacities need the fit length and the friction coefficient; the pressure and
    # the stresses need neither.
    given = [n for n in ("fitLength", "frictionCoefficient") if inputs.get(n) is not None]
    if len(given) == 1:
        missing = "frictionCoefficient" if given == ["fitLength"] else "fitLength"
        raise num.InputRangeError(
            f"The holding capacities need fitLength and frictionCoefficient together: give {missing} too."
        )
    capacity = len(given) == 2
    length = read(inputs, "fitLength", "length") if capacity else 0.0
    mu = read(inputs, "frictionCoefficient", "ratio") if capacity else 0.0
    if hub_od <= d:
        raise num.InputRangeError("hubOuterDiameter must be larger than fitDiameter.")
    if not 0 <= shaft_id < d:
        raise num.InputRangeError("shaftInnerDiameter must be at least 0 and below fitDiameter.")
    if delta >= 0.01 * d:
        raise num.InputRangeError("diametralInterference must be below 1 % of fitDiameter.")
    c_o = (hub_od**2 + d**2) / (hub_od**2 - d**2)
    c_i = (d**2 + shaft_id**2) / (d**2 - shaft_id**2)
    k_o = (c_o + nu_hub) / e_hub
    k_i = (c_i - nu_shaft) / e_shaft
    pressure = delta / (d * (k_o + k_i))
    hub_t = pressure * c_o
    shaft_t = -pressure * c_i
    axial = mu * pressure * math.pi * d * length
    torque = axial * d / 2
    outputs = {
        "contactPressure": out("pressure", pressure, "MPa"),
        "hubTangentialStress": out("stress", hub_t, "MPa"),
        "hubRadialStress": out("stress", -pressure, "MPa"),
        "hubVonMisesStress": out("stress", _von_mises(hub_t, -pressure), "MPa"),
        "shaftTangentialStress": out("stress", shaft_t, "MPa"),
        "shaftVonMisesStress": out("stress", _von_mises(shaft_t, -pressure), "MPa"),
        "hubBoreExpansion": out("length", d * pressure * k_o, "µm"),
        "shaftContraction": out("length", d * pressure * k_i, "µm"),
    }
    steps = [
        step("hubConstant Co", "(do² + d²)/(do² − d²)", "ratio", c_o, "1"),
        step("shaftConstant Ci", "(d² + di²)/(d² − di²)", "ratio", c_i, "1"),
        step("contactPressure", "δ/[d((Co + νo)/Eo + (Ci − νi)/Ei)]", "pressure", pressure, "MPa"),
        step("hubTangentialStress", "p·Co", "stress", hub_t, "MPa"),
        step("shaftTangentialStress", "−p·Ci", "stress", shaft_t, "MPa"),
    ]
    trace = (
        f"p = {shown('length', delta, 'µm')}/[{shown('length', d, 'mm')}·(Ko + Ki)] = "
        f"{shown('pressure', pressure, 'MPa')}"
    )
    if capacity:
        outputs["axialForceCapacity"] = out("force", axial, "N")
        outputs["torqueCapacity"] = out("torque", torque, "N·m")
        steps += [
            step("axialForceCapacity", "μ·p·π·d·L", "force", axial, "N"),
            step("torqueCapacity", "μ·p·π·d²·L/2", "torque", torque, "N·m"),
        ]
        trace += f"; T = {shown('torque', torque, 'N·m')}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fit.interference-pressure.v1",
        "keywords": [
            "억지 끼워맞춤",
            "압입",
            "열박음",
            "죔새",
            "접촉 압력",
            "면압",
            "전달 토크",
            "축 보스",
            "허브",
            "라메",
            "press fit",
            "shrink fit",
            "interference fit",
            "contact pressure",
            "hub",
            "lame",
            "holding torque",
        ],
        "title": "억지 끼워맞춤 면압·응력·전달 토크 (라메 두꺼운 원통)",
        "titleEn": "Interference fit contact pressure, stresses and holding torque (Lamé)",
        "domain": "끼워맞춤",
        "summary": "Contact pressure of a press or shrink fit between a hub and a solid or hollow shaft of different materials by Lamé thick-cylinder theory, the bore stresses in hub and shaft, and the axial force and torque that friction at the interface can transmit.",
        "latex": r"p=\frac{\delta}{d\left[\frac{1}{E_o}\left(\frac{d_o^2+d^2}{d_o^2-d^2}+\nu_o\right)+\frac{1}{E_i}\left(\frac{d^2+d_i^2}{d^2-d_i^2}-\nu_i\right)\right]},\quad \sigma_{t,\mathrm{hub}}=p\frac{d_o^2+d^2}{d_o^2-d^2},\quad \sigma_{t,\mathrm{shaft}}=-p\frac{d^2+d_i^2}{d^2-d_i^2},\quad F_a=\mu p\pi dL,\quad T=\frac{\mu p\pi d^2L}{2}",
        "sourceIds": source_ids("fit.interference-pressure.v1"),
        "assumptions": [
            "diametralInterference δ is the difference between shaft and bore diameters (twice the radial interference); use the smallest value of the fit for the holding capacity and the largest for the stresses.",
            "Hub and shaft have the same length and are long enough for plane stress; if the shaft is longer, the pressure and stresses at the hub ends are higher and need a stress-concentration factor.",
            "Stresses are at the interface, where they are largest: hub tangential tension p·Co and radial −p; shaft tangential −p·Ci (equal to −p for a solid shaft). Compare the von Mises stresses with each part's yield strength.",
            "frictionCoefficient has no default: about 0.1 to 0.2 is common for dry steel, lower for oiled pressing. The capacities assume the full contact pressure acts over the whole length.",
            "fitLength and frictionCoefficient are needed only for axialForceCapacity and torqueCapacity; without both, the contact pressure, stresses and diameter changes are given alone.",
            "For the heating or cooling needed to assemble a shrink fit, chain to fit.shrink-assembly-temperature.v1; for ISO tolerance widths, fit.iso286-standard-tolerance.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "fitDiameter": quantity("length", "m"),
            "hubOuterDiameter": quantity("length", "m"),
            "shaftInnerDiameter": optional_quantity("length", "m", 0),
            "diametralInterference": quantity("length", "m"),
            "hubElasticModulus": quantity("stress", "Pa"),
            "hubPoissonRatio": quantity("ratio", "1"),
            "shaftElasticModulus": quantity("stress", "Pa"),
            "shaftPoissonRatio": quantity("ratio", "1"),
            "fitLength": quantity("length", "m", required=False),
            "frictionCoefficient": quantity("ratio", "1", required=False),
        },
        "outputs": {
            "contactPressure": quantity("pressure", "Pa"),
            "hubTangentialStress": quantity("stress", "Pa"),
            "hubRadialStress": quantity("stress", "Pa"),
            "hubVonMisesStress": quantity("stress", "Pa"),
            "shaftTangentialStress": quantity("stress", "Pa"),
            "shaftVonMisesStress": quantity("stress", "Pa"),
            "hubBoreExpansion": quantity("length", "m"),
            "shaftContraction": quantity("length", "m"),
            "axialForceCapacity": quantity("force", "N", required=False),
            "torqueCapacity": quantity("torque", "N·m", required=False),
        },
        "calculate": _interference,
    }
)


# --- fit.shrink-assembly-temperature.v1 -----------------------------------------------------


def _shrink(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    d = read(inputs, "fitDiameter", "length")
    delta = read(inputs, "maximumDiametralInterference", "length", minimum="non-negative")
    alpha_hub = read(inputs, "hubExpansionCoefficient", "linearThermalExpansion")
    if inputs.get("assemblyClearance") is not None and inputs.get("joiningClearanceRatio"):
        raise num.InputRangeError(
            "Give joiningClearanceRatio (clearance per unit diameter) or assemblyClearance "
            "(the clearance itself), not both."
        )
    given_clearance = (
        None
        if inputs.get("assemblyClearance") is None
        else read(inputs, "assemblyClearance", "length", minimum="non-negative")
    )
    ratio = read_optional(inputs, "joiningClearanceRatio", "ratio", 0.001)
    alpha_shaft = read_optional(inputs, "shaftExpansionCoefficient", "linearThermalExpansion", 0.0)
    cooling = read_optional(inputs, "shaftCooling", "temperatureDifference", 0.0)
    ambient = read_optional(inputs, "ambientTemperature", "temperature", 293.15)
    if ratio < 0 or alpha_shaft < 0 or cooling < 0:
        raise num.InputRangeError(
            "joiningClearanceRatio, shaftExpansionCoefficient and shaftCooling must be at least 0."
        )
    if delta >= 0.01 * d:
        raise num.InputRangeError("maximumDiametralInterference must be below 1 % of fitDiameter.")
    clearance = ratio * d if given_clearance is None else given_clearance
    contraction = alpha_shaft * d * cooling
    rise = max(0.0, (delta + clearance - contraction) / (alpha_hub * d))
    outputs = {
        "joiningClearance": out("length", clearance, "µm"),
        "shaftContraction": out("length", contraction, "µm"),
        "requiredBoreGrowth": out("length", alpha_hub * d * rise, "µm"),
        "hubTemperatureRise": out("temperatureDifference", rise, "K"),
        "hubTemperature": out("temperature", ambient + rise, "°C"),
        "shaftTemperature": out("temperature", ambient - cooling, "°C"),
    }
    steps = [
        step(
            "joiningClearance",
            "ratio·d" if given_clearance is None else "s (given assemblyClearance)",
            "length",
            clearance,
            "µm",
        ),
        step("shaftContraction", "αs·d·ΔTs", "length", contraction, "µm"),
        step("hubTemperatureRise", "(δ + s − αs·d·ΔTs)/(αh·d)", "temperatureDifference", rise, "K"),
    ]
    trace = (
        f"ΔT = ({shown('length', delta, 'µm')} + {shown('length', clearance, 'µm')} − "
        f"{shown('length', contraction, 'µm')})/(αh·{shown('length', d, 'mm')}) = "
        f"{shown('temperatureDifference', rise, 'K')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fit.shrink-assembly-temperature.v1",
        "keywords": [
            "열박음",
            "가열 온도",
            "가열 끼움",
            "냉각 끼움",
            "조립 틈새",
            "열팽창",
            "죔새",
            "shrink fit",
            "heating temperature",
            "thermal expansion",
            "joining clearance",
            "cryogenic",
        ],
        "title": "열박음 조립 가열 온도",
        "titleEn": "Shrink-fit assembly heating temperature",
        "domain": "끼워맞춤",
        "summary": "Temperature to which a hub must be heated so that its bore clears the shaft by a joining clearance at the largest interference of the fit, optionally helped by cooling the shaft.",
        "latex": r"\Delta T_h=\frac{\delta_{\max}+s-\alpha_s d\,\Delta T_s}{\alpha_h d},\quad s=c\,d,\quad T_h=T_0+\Delta T_h",
        "sourceIds": source_ids("fit.shrink-assembly-temperature.v1"),
        "assumptions": [
            "maximumDiametralInterference is the tightest interference of the toleranced fit (largest shaft, smallest bore).",
            "joiningClearanceRatio c defaults to 0.001, the joining clearance of 0.001·d that DIN 7190-1 proposes for individual assembly; set 0 for no clearance.",
            "assemblyClearance is the joining clearance s itself, for example 0.05 mm, given instead of joiningClearanceRatio; it is used as it is.",
            "shaftCooling (default 0) is how far the shaft is cooled below ambient, with shaftExpansionCoefficient its expansion coefficient; when the shaft alone shrinks enough, the hub temperature rise is 0.",
            "Linear expansion with constant coefficients (steel about 11 to 13 ppm/K). Keep the hub below its tempering temperature; heat loss while handling calls for a margin.",
            "The pressure and holding torque of the fit come from fit.interference-pressure.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "fitDiameter": quantity("length", "m"),
            "maximumDiametralInterference": quantity("length", "m"),
            "hubExpansionCoefficient": quantity("linearThermalExpansion", "1/K"),
            "joiningClearanceRatio": quantity("ratio", "1", required=False),
            "assemblyClearance": quantity("length", "m", required=False),
            "shaftExpansionCoefficient": optional_quantity("linearThermalExpansion", "1/K", 0),
            "shaftCooling": optional_quantity("temperatureDifference", "K", 0),
            "ambientTemperature": optional_quantity("temperature", "K", 293.15),
        },
        "outputs": {
            "joiningClearance": quantity("length", "m"),
            "shaftContraction": quantity("length", "m"),
            "requiredBoreGrowth": quantity("length", "m"),
            "hubTemperatureRise": quantity("temperatureDifference", "K"),
            "hubTemperature": quantity("temperature", "K"),
            "shaftTemperature": quantity("temperature", "K"),
        },
        "calculate": _shrink,
    }
)


# --- fit.iso286-standard-tolerance.v1 -------------------------------------------------------

STEPS = [0, 3, 6, 10, 18, 30, 50, 80, 120, 180, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600]
STEPS += [2000, 2500, 3150]
GRADES = {
    "IT5": 7,
    "IT6": 10,
    "IT7": 16,
    "IT8": 25,
    "IT9": 40,
    "IT10": 64,
    "IT11": 100,
    "IT12": 160,
    "IT13": 250,
    "IT14": 400,
    "IT15": 640,
    "IT16": 1000,
    "IT17": 1600,
    "IT18": 2500,
}


def _iso286(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    size = read(inputs, "nominalSize", "length")
    grade = read_choice(inputs, "grade", list(GRADES))
    mm = round(size * 1e3, 9)
    if mm > 3150:
        raise num.InputRangeError("nominalSize must be at most 3150 mm.")
    if mm <= 1 and GRADES[grade] >= 400:
        raise num.InputRangeError("IT14 to IT18 are not used for sizes of 1 mm or less.")
    upper_index = next(i for i, edge in enumerate(STEPS) if edge >= mm and i > 0)
    lower, upper = STEPS[upper_index - 1], STEPS[upper_index]
    mean = math.sqrt(1 * 3) if lower == 0 else math.sqrt(lower * upper)
    if upper <= 500:
        factor = 0.45 * mean ** (1 / 3) + 0.001 * mean
        expression = "0.45·∛D + 0.001·D"
    else:
        factor = 0.004 * mean + 2.1
        expression = "0.004·D + 2.1"
    tolerance = GRADES[grade] * factor
    outputs = {
        "sizeStepFrom": out("length", lower * 1e-3, "mm"),
        "sizeStepTo": out("length", upper * 1e-3, "mm"),
        "geometricMeanDiameter": out("length", mean * 1e-3, "mm"),
        "toleranceFactor": out("length", factor * 1e-6, "µm"),
        "gradeMultiplier": out("ratio", GRADES[grade], "1"),
        "standardTolerance": out("length", tolerance * 1e-6, "µm"),
    }
    steps = [
        step(
            "geometricMeanDiameter",
            f"√({lower}·{upper})" if lower else "√(1·3)",
            "length",
            mean * 1e-3,
            "mm",
        ),
        step("toleranceFactor", expression, "length", factor * 1e-6, "µm"),
        step("standardTolerance", f"{GRADES[grade]}·i", "length", tolerance * 1e-6, "µm"),
    ]
    trace = (
        f"D = {mean:.6g} mm, i = {factor:.6g} µm, {grade} = {GRADES[grade]}·i = {tolerance:.6g} µm"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fit.iso286-standard-tolerance.v1",
        "keywords": [
            "IT 등급",
            "기본 공차",
            "치수 공차",
            "공차 등급",
            "공차 단위",
            "끼워맞춤 공차",
            "KS B 0401",
            "ISO 286",
            "IT grade",
            "standard tolerance",
            "tolerance unit",
            "limits and fits",
        ],
        "title": "ISO 286 기본 공차 (IT 등급 계산식)",
        "titleEn": "ISO 286 standard tolerance (IT grade formula)",
        "domain": "끼워맞춤",
        "summary": "Width of the ISO 286 standard tolerance for a nominal size and grade IT5 to IT18, from the standard tolerance factor at the geometric mean of the size step; unrounded, so the standard's table values remain definitive.",
        "latex": r"i=0.45\sqrt[3]{D}+0.001D\ (D\le 500\,\mathrm{mm}),\quad I=0.004D+2.1\ (500<D\le 3150\,\mathrm{mm}),\quad D=\sqrt{D_1D_2},\quad \mathrm{IT}=k\,i,\ k=7,10,16,25,40,64,100,\ldots",
        "sourceIds": source_ids("fit.iso286-standard-tolerance.v1"),
        "assumptions": [
            "The size steps are the main steps of ISO 286-1 Table 4 (above the lower limit, up to and including the upper); the first step, up to 3 mm, uses D = √(1·3) = 1.732 mm.",
            "Multipliers: IT5 7, IT6 10, IT7 16, IT8 25, IT9 40, IT10 64, IT11 100, IT12 160, IT13 250, IT14 400, IT15 640, IT16 1000, IT17 1600, IT18 2500, for both size ranges.",
            "The result is not rounded. ISO 286-1 Table 1 rounds these values (and departs from them for a few small sizes, such as IT6 from 3 to 6 mm), so use the table for drawings; this formula serves sizes or grades between table entries and checks.",
            "IT01 to IT4 (no single formula up to 500 mm) and the fundamental deviations that place the tolerance zone are not covered. IT14 to IT18 are not used for sizes of 1 mm or less and are refused.",
        ],
        "contract": contract(),
        "inputs": {
            "nominalSize": quantity("length", "m"),
            "grade": choice(list(GRADES)),
        },
        "outputs": {
            "sizeStepFrom": quantity("length", "m"),
            "sizeStepTo": quantity("length", "m"),
            "geometricMeanDiameter": quantity("length", "m"),
            "toleranceFactor": quantity("length", "m"),
            "gradeMultiplier": quantity("ratio", "1"),
            "standardTolerance": quantity("length", "m"),
        },
        "calculate": _iso286,
    }
)
