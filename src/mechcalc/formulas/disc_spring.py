"""Disc (Belleville) spring: force, rate and stresses of one disc by the Almen-László
equations with the handbook's effective outside diameter, stacks in series and parallel, and
the fatigue life of the three DIN 2093 groups."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value
from ..verification_disc_spring import RECORDS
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
    text_output,
)
from .helpers import register_formula

MM = 1e-3
# Handbook Eqs. 20 to 22: log10 N = a − b·(σmax − 0.5·σmin), σ in N/mm²; groups by thickness.
LIFE_CONSTANTS = {1: (10.29085532, 0.00542096), 2: (10.10734911, 0.00537616), 3: (13.23985664, 0.01084192)}  # fmt: skip


def _source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _count(inputs: dict[str, Any], name: str) -> int:
    if inputs.get(name) is None:
        return 1
    value = read(inputs, name, "count")
    if value != int(value):
        raise num.InputRangeError(f"{name} must be a whole number of at least 1.")
    return int(value)


def _one_of(inputs: dict[str, Any], single: str, stack: str, series: int) -> float | None:
    given = [name for name in (single, stack) if inputs.get(name) is not None]
    if len(given) == 2:
        raise num.InputRangeError(f"Give {single} (one disc) or {stack}, not both.")
    if not given:
        return None
    if given == [single]:
        return read(inputs, single, "length", minimum="non-negative")
    return read(inputs, stack, "length", minimum="non-negative") / series


def _group(thickness: float) -> int | None:
    t_mm = thickness / MM
    if t_mm < 1.25:
        return 1
    if t_mm <= 6:
        return 2
    if t_mm <= 16:
        return 3
    return None


def _proportions(delta: float, h_t: float, d_t: float) -> str:
    out_of_range = [
        label
        for label, value, low, high in (
            ("D/d", delta, 1.7, 2.5),
            ("h/t", h_t, 0.4, 1.3),
            ("D/t", d_t, 18, 40),
        )
        if not low - 1e-9 <= value <= high + 1e-9
    ]
    if not out_of_range:
        return "within recommended ratios"
    return "outside recommended " + ", ".join(out_of_range)


def _disc(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    outer = read(inputs, "outerDiameter", "length")
    inner = read(inputs, "innerDiameter", "length")
    thick = read(inputs, "thickness", "length")
    if inner >= outer:
        raise num.InputRangeError("innerDiameter must be smaller than outerDiameter.")
    heights = [n for n in ("freeConeHeight", "freeHeight") if inputs.get(n) is not None]
    if len(heights) != 1:
        raise num.InputRangeError(
            "Give freeConeHeight h (cone height, free height minus thickness) or freeHeight l0, one of them."
        )
    if heights == ["freeConeHeight"]:
        cone = read(inputs, "freeConeHeight", "length")
    else:
        cone = read(inputs, "freeHeight", "length") - thick
        if cone <= 0:
            raise num.InputRangeError("freeHeight must be larger than thickness.")
    modulus = read(inputs, "elasticModulus", "stress")
    poisson = read(inputs, "poissonRatio", "ratio")
    if poisson >= 0.5:
        raise num.InputRangeError("poissonRatio must be above 0 and below 0.5 (0.3 for steel).")
    series = _count(inputs, "discsInSeries")
    parallel = _count(inputs, "discsInParallel")
    basis = (
        "effective"
        if inputs.get("forceDiameter") is None
        else read_choice(inputs, "forceDiameter", ["effective", "nominal"])
    )

    delta = outer / inner
    ln = math.log(delta)
    k1 = ((delta - 1) / delta) ** 2 / (math.pi * ((delta + 1) / (delta - 1) - 2 / ln))
    k2 = 6 * ((delta - 1) / ln - 1) / (math.pi * ln)
    k3 = 3 * (delta - 1) / (math.pi * ln)
    alpha = math.atan(2 * cone / (outer - inner))
    effective = outer - 2 * thick * (math.sin(alpha) + math.cos(alpha) / 6)
    diameter = effective if basis == "effective" else outer

    free = cone + thick  # H, free height of one disc
    if inputs.get("reducedThickness") is not None:
        t_used = read(inputs, "reducedThickness", "length")
        if t_used >= thick:
            raise num.InputRangeError("reducedThickness t′ must be below thickness t.")
        h_used = free - t_used
        a = t_used * (free - 4 * t_used + 3 * thick) * (5 * free - 8 * t_used + 3 * thick)
        b = 32 * t_used**3
        c = -thick * (5 * (free - thick) ** 2 + 32 * thick**2)
        k4 = math.sqrt((-b + math.sqrt(b * b - 4 * a * c)) / (2 * a))
    else:
        t_used, h_used, k4 = thick, cone, 1.0
    scale = 4 * modulus / ((1 - poisson**2) * k1 * diameter**2)

    def force(s: float) -> float:
        return scale * k4**2 * s * (k4**2 * (h_used - s / 2) * (h_used - s) * t_used + t_used**3)

    def stresses(s: float) -> tuple[float, float, float, float]:
        mid = h_used - s / 2
        s0 = -3 / math.pi * scale * t_used * s * k4
        s1 = -scale * k4 * s * (k4 * k2 * mid + k3 * t_used)
        s2 = scale * k4 * s * (k3 * t_used - k2 * k4 * mid)
        s3 = scale * k4 * s * (k4 * (2 * k3 - k2) * mid + k3 * t_used) / delta
        return s0, s1, s2, s3

    flat_force = force(h_used)
    outputs: dict[str, Any] = {
        "diameterRatio": out("ratio", delta, "1"),
        "coneAngle": out("angle", alpha, "deg"),
        "effectiveOuterDiameter": out("length", effective, "mm"),
        "k1": out("ratio", k1, "1"),
        "k2": out("ratio", k2, "1"),
        "k3": out("ratio", k3, "1"),
        "k4": out("ratio", k4, "1"),
        "flatForce": out("force", flat_force, "N"),
        "flatCompressiveStress": out("stress", stresses(h_used)[0], "N/mm²"),
        "freeStackLength": out("length", series * (cone + parallel * thick), "mm"),
        "proportionCheck": text_value(_proportions(delta, cone / thick, outer / thick)),
    }
    steps = [
        step("diameterRatio", "δ = D/d", "ratio", delta, "1"),
        step("coneAngle", "α = atan(2h/(D − d))", "angle", alpha, "deg"),
        step("effectiveOuterDiameter", "Da = D − 2t·(sin α + cos α/6)", "length", effective, "mm"),
        step("k1", "K1 = (1/π)·((δ−1)/δ)²/((δ+1)/(δ−1) − 2/ln δ)", "ratio", k1, "1"),
        step("k2", "K2 = 6·((δ−1)/ln δ − 1)/(π·ln δ)", "ratio", k2, "1"),
        step("k3", "K3 = 3·(δ−1)/(π·ln δ)", "ratio", k3, "1"),
        step("flatForce", f"F at s = h ({basis} diameter)", "force", flat_force, "N"),
        step(
            "freeStackLength",
            "L0 = ns·(h + np·t)",
            "length",
            series * (cone + parallel * thick),
            "mm",
        ),
    ]
    parts = [
        f"δ = {delta:.6g}, Da = {shown('length', effective, 'mm')}, K1 = {k1:.6g}; "
        f"F(flat) = {shown('force', flat_force, 'N')}"
    ]

    s_max = _one_of(inputs, "deflection", "stackDeflection", series)
    s_min = _one_of(inputs, "minimumDeflection", "minimumStackDeflection", series)
    if s_max is None:
        if s_min is not None:
            raise num.InputRangeError("minimumDeflection goes with deflection (the working one).")
        return result(outputs, steps, "; ".join(parts))
    for s in (s_max, s_min):
        if s is not None and s > h_used * (1 + 1e-9):
            raise num.InputRangeError(
                f"The deflection per disc must not exceed the cone height {shown('length', h_used, 'mm')} (flat)."
            )
    f_max = force(s_max)
    rate = (
        scale
        * k4**2
        * (k4**2 * t_used * (h_used**2 - 3 * h_used * s_max + 1.5 * s_max**2) + t_used**3)
    )
    s0, s1, s2, s3 = stresses(s_max)
    outputs |= {
        "deflectionPerDisc": out("length", s_max, "mm"),
        "force": out("force", f_max, "N"),
        "stackForce": out("force", parallel * f_max, "N"),
        "stackDeflection": out("length", series * s_max, "mm"),
        "loadedStackLength": out("length", series * (cone + parallel * thick - s_max), "mm"),
        "springRate": out("linearStiffness", rate, "N/mm"),
        "stackSpringRate": out("linearStiffness", rate * parallel / series, "N/mm"),
        "stressPoint0": out("stress", s0, "N/mm²"),
        "stressPoint1": out("stress", s1, "N/mm²"),
        "stressPoint2": out("stress", s2, "N/mm²"),
        "stressPoint3": out("stress", s3, "N/mm²"),
    }
    steps += [
        step(
            "force", "F = 4E·K4²·s/((1−μ²)·K1·Da²)·[K4²(h − s/2)(h − s)t + t³]", "force", f_max, "N"
        ),
        step("stackForce", "F_total = np·F", "force", parallel * f_max, "N"),
        step("springRate", "dF/ds", "linearStiffness", rate, "N/mm"),
        step("stressPoint0", "σ0 = −(3/π)·4E·t·s·K4/((1−μ²)·K1·Da²)", "stress", s0, "N/mm²"),
        step("stressPoint2", "σ2 = 4E·K4·s·[K3·t − K2·K4·(h − s/2)]/(...)", "stress", s2, "N/mm²"),
        step(
            "stressPoint3",
            "σ3 = 4E·K4·s·[K4(2K3 − K2)(h − s/2) + K3·t]/(...·δ)",
            "stress",
            s3,
            "N/mm²",
        ),
    ]
    parts.append(
        f"s = {shown('length', s_max, 'mm')}: F = {shown('force', f_max, 'N')}, "
        f"σ0 = {shown('stress', s0, 'N/mm²')}, σ2 = {shown('stress', s2, 'N/mm²')}, "
        f"σ3 = {shown('stress', s3, 'N/mm²')}"
    )
    if s_min is not None:
        if s_min > s_max:
            raise num.InputRangeError("minimumDeflection must not exceed deflection.")
        _, _, m2, m3 = stresses(s_min)
        range2, range3 = s2 - 0.5 * m2, s3 - 0.5 * m3
        point = 2 if range2 > range3 else 3
        governing = max(range2, range3)
        outputs |= {
            "minimumForce": out("force", force(s_min), "N"),
            "stressPoint2Minimum": out("stress", m2, "N/mm²"),
            "stressPoint3Minimum": out("stress", m3, "N/mm²"),
            "criticalPoint": out("count", point, "1"),
        }
        steps.append(
            step(
                "fatigueStressRange",
                f"σmax − 0.5·σmin at point {point}",
                "stress",
                governing,
                "N/mm²",
            )
        )
        group = _group(thick)
        if group is not None:
            a, b = LIFE_CONSTANTS[group]
            life = 10 ** (a - b * governing / 1e6)
            outputs["fatigueGroup"] = out("count", group, "1")
            outputs["fatigueLife"] = out("count", life, "1")
            note = (
                "limited life range"
                if 1e4 <= life <= 2e6
                else ("above 2e6 cycles: endurance range" if life > 2e6 else "below 1e4 cycles")
            )
            outputs["fatigueLifeRange"] = text_value(note)
            steps.append(
                step("fatigueLife", f"N = 10^({a} − {b}·(σmax − 0.5σmin))", "count", life, "1")
            )
            parts.append(f"group {group}, N = {life:.4g} cycles at point {point}")
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "spring.disc-spring.v1",
        "keywords": [
            "접시 스프링",
            "접시스프링",
            "디스크 스프링",
            "벨빌 스프링",
            "벨레빌",
            "스프링 와셔",
            "직렬 적층",
            "병렬 적층",
            "스프링 하중",
            "피로 수명",
            "disc spring",
            "disk spring",
            "belleville",
            "belleville washer",
            "conical spring washer",
            "spring stack",
            "series stacking",
            "parallel stacking",
            "DIN 2093",
            "DIN 2092",
        ],
        "title": "접시 스프링 하중·응력·적층·피로 수명",
        "titleEn": "Disc (Belleville) spring force, stresses, stacking and fatigue life",
        "domain": "스프링",
        "summary": "One disc spring by the Almen-László equations with the handbook's effective outside diameter: the force and rate at a deflection, the force when flat, the stresses at the four critical points, and for a stack of discs in series and in parallel the force, deflection and lengths; with a minimum (preload) deflection, the stress range at the critical point and the fatigue life of the disc's DIN 2093 group.",
        "latex": r"F=\frac{4E\,K_4^2\,s}{(1-\mu^2)K_1D_a^2}\left[K_4^2\left(h-\frac{s}{2}\right)(h-s)\,t+t^3\right],\quad D_a=D-2t\left(\sin\alpha+\frac{\cos\alpha}{6}\right)",
        "sourceIds": _source_ids("spring.disc-spring.v1"),
        "assumptions": [
            "outerDiameter D, innerDiameter d, thickness t and the cone height h (freeConeHeight, or freeHeight l0 = h + t) of one disc; elasticModulus and poissonRatio of the material are inputs (spring steel about 206000 N/mm² and 0.3).",
            "forceDiameter 'effective' (default) uses the handbook's Da, the diameter of the loaded contact circle for corner radii r = t/6, which the handbook found closer to measured forces; 'nominal' uses D as DIN 2092 and the catalogs do (their forces are about 6 to 11 % lower). K1 is always taken from D/d.",
            "For discs with contact flats (Group 3 and some of Group 2) give reducedThickness t′; then h′ = l0 − t′ and the factor K4 of Eq. 13 are used. Without it K4 = 1.",
            "deflection is per disc (or stackDeflection for the stack, divided by discsInSeries), at most the cone height. Stacks: discsInSeries ns (deflection adds) and discsInParallel np per set (force adds); friction between discs is ignored. L0 = ns·(h + np·t).",
            "Compressive stresses are negative. The handbook's limits are σ0 ≤ 1600 N/mm² when flat (static), and σ2, σ3 ≤ 1300, 1250, 1200 N/mm² for Groups 1, 2, 3 (dynamic).",
            "With minimumDeflection (the preload, about 15 to 20 % of h is usual) the fatigue life uses the point, 2 or 3, with the larger σmax − 0.5·σmin, and the handbook's fit for the group by thickness (Group 1 t < 1.25 mm, Group 2 up to 6 mm, Group 3 up to 16 mm); the fit covers 10⁴ to 2·10⁶ cycles.",
        ],
        "contract": contract(),
        "inputs": {
            "outerDiameter": quantity("length", "m"),
            "innerDiameter": quantity("length", "m"),
            "thickness": quantity("length", "m"),
            "freeConeHeight": quantity("length", "m", required=False),
            "freeHeight": quantity("length", "m", required=False),
            "elasticModulus": quantity("stress", "Pa"),
            "poissonRatio": quantity("ratio", "1"),
            "deflection": quantity("length", "m", required=False),
            "stackDeflection": quantity("length", "m", required=False),
            "minimumDeflection": quantity("length", "m", required=False),
            "minimumStackDeflection": quantity("length", "m", required=False),
            "discsInSeries": quantity("count", "1", required=False),
            "discsInParallel": quantity("count", "1", required=False),
            "reducedThickness": quantity("length", "m", required=False),
            "forceDiameter": choice(["effective", "nominal"], required=False),
        },
        "outputs": {
            "diameterRatio": quantity("ratio", "1"),
            "coneAngle": quantity("angle", "rad"),
            "effectiveOuterDiameter": quantity("length", "m"),
            "k1": quantity("ratio", "1"),
            "k2": quantity("ratio", "1"),
            "k3": quantity("ratio", "1"),
            "k4": quantity("ratio", "1"),
            "flatForce": quantity("force", "N"),
            "flatCompressiveStress": quantity("stress", "Pa"),
            "freeStackLength": quantity("length", "m"),
            "proportionCheck": text_output(),
            "deflectionPerDisc": quantity("length", "m", required=False),
            "force": quantity("force", "N", required=False),
            "stackForce": quantity("force", "N", required=False),
            "stackDeflection": quantity("length", "m", required=False),
            "loadedStackLength": quantity("length", "m", required=False),
            "springRate": quantity("linearStiffness", "N/m", required=False),
            "stackSpringRate": quantity("linearStiffness", "N/m", required=False),
            "stressPoint0": quantity("stress", "Pa", required=False),
            "stressPoint1": quantity("stress", "Pa", required=False),
            "stressPoint2": quantity("stress", "Pa", required=False),
            "stressPoint3": quantity("stress", "Pa", required=False),
            "minimumForce": quantity("force", "N", required=False),
            "stressPoint2Minimum": quantity("stress", "Pa", required=False),
            "stressPoint3Minimum": quantity("stress", "Pa", required=False),
            "criticalPoint": quantity("count", "1", required=False),
            "fatigueGroup": quantity("count", "1", required=False),
            "fatigueLife": quantity("count", "1", required=False),
            "fatigueLifeRange": {**text_output(), "required": False},
        },
        "calculate": _disc,
    }
)
