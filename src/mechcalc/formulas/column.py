"""Column buckling: Euler's elastic load, and the Euler–Johnson pair that covers short columns."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value
from .design_common import (
    contract,
    keywords,
    out,
    quantity,
    read,
    result,
    shown,
    source_ids,
    step,
    text_output,
)
from .helpers import register_formula

K_NOTE = (
    "effectiveLengthFactor K, theoretical (recommended for design): pinned–pinned 1.0 (1.0), "
    "fixed–free 2.0 (2.1), fixed–pinned 0.7 (0.8), fixed–fixed 0.5 (0.65). Real end fixity is "
    "rarely ideal, so prefer the recommended values."
)


CHECK_NOTE = (
    "appliedLoad is optional, to check a column under a load already in mind: "
    "candidateSafetyFactor = Pcr/P, the safety factor against the critical load, and "
    "candidateVerdict 'sufficient' when it is at least requiredSafetyFactor (default 1, which "
    "only says the load is below the theoretical critical load and leaves no margin), otherwise "
    "'insufficient'."
)
CHECK_INPUTS = {
    "appliedLoad": quantity("force", "N", required=False),
    "requiredSafetyFactor": quantity("ratio", "1", required=False),
}
CHECK_OUTPUTS = {
    "candidateSafetyFactor": quantity(
        "ratio", "1", required=False, numericDomain="finiteOrInfinity"
    ),
    "candidateVerdict": {**text_output(), "required": False},
}


def _load_check(
    inputs: dict[str, Any], critical: float, outputs: dict[str, Any], steps: list[dict[str, Any]]
) -> str:
    """'Is this load OK?': the safety factor Pcr/P of appliedLoad and the verdict."""
    if inputs.get("appliedLoad") is None:
        if inputs.get("requiredSafetyFactor") is not None:
            raise num.InputRangeError("requiredSafetyFactor goes with appliedLoad.")
        return ""
    load = abs(read(inputs, "appliedLoad", "force", minimum="any"))
    required = (
        1.0
        if inputs.get("requiredSafetyFactor") is None
        else read(inputs, "requiredSafetyFactor", "ratio")
    )
    factor = math.inf if load == 0 else critical / load
    outputs["candidateSafetyFactor"] = out("ratio", factor, "1")
    outputs["candidateVerdict"] = text_value(
        "sufficient" if factor >= required * (1 - 1e-9) else "insufficient"
    )
    steps.append(step("candidateSafetyFactor", "Pcr/P", "ratio", factor, "1"))
    return (
        f"; P = {shown('force', load, 'kN')}: n = {shown('ratio', factor, '1')}"
        f" (required {shown('ratio', required, '1')})"
    )


# --- column.euler-critical-load.v1 ------------------------------------------------------


def _euler(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    modulus = read(inputs, "elasticModulus", "stress")
    second_moment = read(inputs, "secondMoment", "secondMoment")
    length = read(inputs, "length", "length")
    k = read(inputs, "effectiveLengthFactor", "ratio")
    effective = k * length
    load = math.pi**2 * modulus * second_moment / effective**2
    outputs = {
        "criticalLoad": out("force", load, "kN"),
        "effectiveLength": out("length", effective, "mm"),
    }
    steps = [
        step("effectiveLength", "K·L", "length", effective, "mm"),
        step("criticalLoad", "π²·E·I/(K·L)²", "force", load, "kN"),
    ]
    trace = (
        f"Pcr = π²·{shown('stress', modulus, 'GPa')}·{shown('secondMoment', second_moment, 'mm⁴')}"
        f"/({shown('length', effective, 'mm')})² = {shown('force', load, 'kN')}"
    )
    trace += _load_check(inputs, load, outputs, steps)
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "column.euler-critical-load.v1",
        "keywords": keywords("column.euler-critical-load.v1"),
        "title": "오일러 좌굴 임계하중",
        "titleEn": "Euler critical buckling load",
        "domain": "구조",
        "summary": "Elastic critical buckling load of a straight, centrally loaded column for a given effective-length factor.",
        "latex": r"P_{\mathrm{cr}}=\frac{\pi^2EI}{(KL)^2}",
        "sourceIds": source_ids("column.euler-critical-load.v1"),
        "assumptions": [
            "Straight, prismatic, centrally loaded column of linear elastic material; I is about the axis it buckles about (normally the weakest).",
            K_NOTE,
            "Valid only for slender columns that buckle before yielding. For short or intermediate columns use column.critical-load.v1, which switches to Johnson's formula.",
            "The result is the theoretical buckling load with no safety factor; crookedness and load eccentricity lower the real capacity.",
            CHECK_NOTE,
        ],
        "contract": contract(),
        "inputs": {
            "elasticModulus": quantity("stress", "Pa"),
            "secondMoment": quantity("secondMoment", "m⁴"),
            "length": quantity("length", "m"),
            "effectiveLengthFactor": quantity("ratio", "1"),
            **CHECK_INPUTS,
        },
        "outputs": {
            "criticalLoad": quantity("force", "N"),
            "effectiveLength": quantity("length", "m"),
            **CHECK_OUTPUTS,
        },
        "calculate": _euler,
    }
)


# --- column.critical-load.v1 ------------------------------------------------------------


def _euler_johnson(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    modulus = read(inputs, "elasticModulus", "stress")
    yield_strength = read(inputs, "yieldStrength", "stress")
    area = read(inputs, "area", "area")
    second_moment = read(inputs, "secondMoment", "secondMoment")
    length = read(inputs, "length", "length")
    k = read(inputs, "effectiveLengthFactor", "ratio")
    radius = math.sqrt(second_moment / area)
    slenderness = k * length / radius
    transition = math.sqrt(2 * math.pi**2 * modulus / yield_strength)
    if slenderness >= transition:
        method = "euler"
        stress = math.pi**2 * modulus / slenderness**2
        expression = "π²·E/(KL/r)²"
    else:
        method = "johnson"
        stress = yield_strength - (yield_strength * slenderness / (2 * math.pi)) ** 2 / modulus
        expression = "Sy − (Sy·(KL/r)/(2π))²/E"
    load = stress * area
    if not num.is_finite(load) or load <= 0:
        raise num.InputRangeError("criticalLoad came out non-positive; check the inputs.")
    outputs = {
        "criticalLoad": out("force", load, "kN"),
        "criticalStress": out("stress", stress, "MPa"),
        "slendernessRatio": out("ratio", slenderness, "1"),
        "transitionSlenderness": out("ratio", transition, "1"),
        "governingMethod": text_value(method),
    }
    steps = [
        step("radiusOfGyration", "√(I/A)", "length", radius, "mm"),
        step("slendernessRatio", "K·L/r", "ratio", slenderness, "1"),
        step("transitionSlenderness", "√(2π²·E/Sy)", "ratio", transition, "1"),
        step(f"criticalStress ({method})", expression, "stress", stress, "MPa"),
        step("criticalLoad", "σcr·A", "force", load, "kN"),
    ]
    trace = (
        f"KL/r = {slenderness:.4g} {'≥' if method == 'euler' else '<'} (KL/r)t = {transition:.4g}"
        f" → {method}: σcr = {shown('stress', stress, 'MPa')}, Pcr = {shown('force', load, 'kN')}"
    )
    trace += _load_check(inputs, load, outputs, steps)
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "column.critical-load.v1",
        "keywords": keywords("column.critical-load.v1"),
        "title": "기둥 좌굴 임계하중 (오일러·존슨 자동 선택)",
        "titleEn": "Column critical load, Euler or Johnson by slenderness",
        "domain": "구조",
        "summary": "Critical buckling load of a centrally loaded column, using Euler's formula for slender columns and Johnson's parabola below the transition slenderness ratio.",
        "latex": r"\frac{KL}{r}\ge\left(\frac{KL}{r}\right)_t=\sqrt{\frac{2\pi^2E}{S_y}}:\ \sigma_{\mathrm{cr}}=\frac{\pi^2E}{(KL/r)^2};\quad \text{else}\ \sigma_{\mathrm{cr}}=S_y-\frac{1}{E}\left(\frac{S_y}{2\pi}\frac{KL}{r}\right)^2;\quad P_{\mathrm{cr}}=\sigma_{\mathrm{cr}}A",
        "sourceIds": source_ids("column.critical-load.v1"),
        "assumptions": [
            "Straight, prismatic, centrally loaded column; I and area describe the same section, and I is about the buckling axis (normally the weakest).",
            K_NOTE,
            "The result is the theoretical critical load with no safety factor; crookedness and load eccentricity lower the real capacity.",
            "Local buckling of thin walls (thin tubes, open sections) is not checked.",
            CHECK_NOTE,
        ],
        "contract": contract(),
        "inputs": {
            "elasticModulus": quantity("stress", "Pa"),
            "yieldStrength": quantity("stress", "Pa"),
            "area": quantity("area", "m²"),
            "secondMoment": quantity("secondMoment", "m⁴"),
            "length": quantity("length", "m"),
            "effectiveLengthFactor": quantity("ratio", "1"),
            **CHECK_INPUTS,
        },
        "outputs": {
            "criticalLoad": quantity("force", "N"),
            "criticalStress": quantity("stress", "Pa"),
            "slendernessRatio": quantity("ratio", "1"),
            "transitionSlenderness": quantity("ratio", "1"),
            "governingMethod": text_output(),
            **CHECK_OUTPUTS,
        },
        "calculate": _euler_johnson,
    }
)
