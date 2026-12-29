"""First critical speed of a shaft carrying lumped masses between two bearings: Rayleigh and
Dunkerley estimates from influence coefficients of a uniform shaft or from given deflections."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value
from ..verification_stress_analysis import RECORDS
from .design_common import (
    contract,
    out,
    quantity,
    read,
    result,
    shown,
    step,
    text_output,
)
from .helpers import register_formula

GRAVITY = 9.80665  # m/s², standard gravity
MAX_MASSES = 6
GUIDELINE = 2.0  # first critical speed at least twice the operating speed (Shigley 7–6)


def source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _indexed(inputs: dict[str, Any], prefix: str) -> list[int]:
    return [i for i in range(1, MAX_MASSES + 1) if inputs.get(f"{prefix}{i}") is not None]


def _influence(x: float, a: float, span: float, ei: float) -> float:
    """δ at x from a unit load at a on a simply supported uniform shaft (Eq. 7–24)."""
    b = span - a
    if x <= a:
        return b * x * (span**2 - b**2 - x**2) / (6 * ei * span)
    return a * (span - x) * (2 * span * x - a**2 - x**2) / (6 * ei * span)


def _section(inputs: dict[str, Any]) -> tuple[float, float | None]:
    """(I, A or None) from shaftDiameter or secondMoment (with crossSectionArea)."""
    has_d = inputs.get("shaftDiameter") is not None
    has_i = inputs.get("secondMoment") is not None
    if has_d == has_i:
        raise num.InputRangeError(
            "Give shaftDiameter (solid round shaft) or secondMoment, one of them."
        )
    if has_d:
        if inputs.get("crossSectionArea") is not None:
            raise num.InputRangeError("crossSectionArea goes with secondMoment, not shaftDiameter.")
        d = read(inputs, "shaftDiameter", "length")
        return math.pi * d**4 / 64, math.pi * d**2 / 4
    area = (
        read(inputs, "crossSectionArea", "area")
        if inputs.get("crossSectionArea") is not None
        else None
    )
    return read(inputs, "secondMoment", "secondMoment"), area


def _critical_speed(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    masses = _indexed(inputs, "mass")
    if not masses:
        raise num.InputRangeError("Give at least mass1 (with position1 or staticDeflection1).")
    if masses != list(range(1, len(masses) + 1)):
        raise num.InputRangeError("Number the masses from 1 without gaps (mass1, mass2, …).")
    m = [read(inputs, f"mass{i}", "mass") for i in masses]
    given_y = _indexed(inputs, "staticDeflection")
    given_self = _indexed(inputs, "selfDeflection")
    positions = _indexed(inputs, "position")
    outputs: dict[str, Any] = {}
    steps: list[dict[str, Any]] = []
    parts: list[str] = []
    shaft_speed = None
    if given_y or given_self:
        # Deflections from elsewhere (FEA, a stepped-shaft calculation).
        if positions:
            raise num.InputRangeError(
                "Give the masses with positions (uniform shaft) or with staticDeflection, not both."
            )
        extra = [
            n
            for n in ("span", "youngsModulus", "shaftDiameter", "secondMoment", "shaftDensity")
            if inputs.get(n) is not None
        ]
        if extra:
            raise num.InputRangeError(
                f"{', '.join(extra)} is used only with positions (uniform shaft); with given "
                "deflections leave it out."
            )
        if given_y and given_y != masses:
            raise num.InputRangeError("Give staticDeflection1 … for every mass, one for each.")
        if given_self and given_self != masses:
            raise num.InputRangeError("Give selfDeflection1 … for every mass, one for each.")
        y = (
            [read(inputs, f"staticDeflection{i}", "length", minimum="any") for i in masses]
            if given_y
            else None
        )
        self_y = (
            [read(inputs, f"selfDeflection{i}", "length") for i in masses] if given_self else None
        )
        method = "given deflections"
    else:
        if positions != masses:
            raise num.InputRangeError(
                "Give position1 … (distance from the left bearing) for every mass, or their "
                "staticDeflection1 … instead."
            )
        span = read(inputs, "span", "length")
        e = read(inputs, "youngsModulus", "stress")
        inertia, area = _section(inputs)
        x = [read(inputs, f"position{i}", "length") for i in masses]
        if any(xi >= span for xi in x):
            raise num.InputRangeError(
                "Every position must lie between the bearings (0 < x < span); overhung masses "
                "are not covered."
            )
        ei = e * inertia
        delta = [[_influence(xi, aj, span, ei) for aj in x] for xi in x]
        y = [GRAVITY * sum(mj * d for mj, d in zip(m, row, strict=True)) for row in delta]
        self_y = [GRAVITY * mi * delta[i][i] for i, mi in enumerate(m)]
        for i, yi in enumerate(y, start=1):
            outputs[f"deflectionAtMass{i}"] = out("length", yi, "mm")
            steps.append(
                step(
                    f"deflectionAtMass{i}",
                    f"y{i} = g·Σ mj·δ{i}j, δ{i}{i} = {delta[i - 1][i - 1]:.4g} m/N",
                    "length",
                    yi,
                    "mm",
                )
            )
        if inputs.get("shaftDensity") is not None:
            if area is None:
                raise num.InputRangeError(
                    "shaftDensity needs the cross-section area: give crossSectionArea with "
                    "secondMoment, or shaftDiameter."
                )
            rho = read(inputs, "shaftDensity", "density")
            shaft_speed = (math.pi / span) ** 2 * math.sqrt(ei / (rho * area))
            outputs["shaftCriticalSpeed"] = out("angularSpeed", shaft_speed, "rpm")
            steps.append(
                step(
                    "shaftCriticalSpeed",
                    "ωs = (π/l)²·√(EI/(ρA))",
                    "angularSpeed",
                    shaft_speed,
                    "rpm",
                )
            )
        method = "uniform shaft"
    rayleigh = dunkerley = None
    if y is not None:
        if not any(abs(v) > 0 for v in y):
            raise num.InputRangeError("The deflections are all zero; no critical speed follows.")
        top = sum(mi * yi for mi, yi in zip(m, y, strict=True))
        bottom = sum(mi * yi**2 for mi, yi in zip(m, y, strict=True))
        if top <= 0:
            raise num.InputRangeError(
                "Σ m·y must be positive: give the static deflections under the masses' own "
                "weight, all in the same direction as gravity."
            )
        rayleigh = math.sqrt(GRAVITY * top / bottom)
        outputs["rayleighCriticalSpeed"] = out("angularSpeed", rayleigh, "rpm")
        steps.append(
            step("rayleighCriticalSpeed", "ω = √(g·Σwy/Σwy²)", "angularSpeed", rayleigh, "rpm")
        )
        parts.append(f"Rayleigh {shown('angularSpeed', rayleigh, 'rpm')}")
    if self_y is not None:
        inverse = sum(self_y) / GRAVITY
        if inverse <= 0:
            raise num.InputRangeError("The masses do not deflect the shaft; check the positions.")
        dunkerley = 1 / math.sqrt(inverse)
        outputs["dunkerleyCriticalSpeed"] = out("angularSpeed", dunkerley, "rpm")
        steps.append(
            step(
                "dunkerleyCriticalSpeed",
                "1/ω² = Σ 1/ωii², ωii² = g/(wi·δii)",
                "angularSpeed",
                dunkerley,
                "rpm",
            )
        )
        parts.append(f"Dunkerley {shown('angularSpeed', dunkerley, 'rpm')}")
        if shaft_speed is not None:
            combined = 1 / math.sqrt(inverse + 1 / shaft_speed**2)
            outputs["dunkerleyWithShaftCriticalSpeed"] = out("angularSpeed", combined, "rpm")
            steps.append(
                step(
                    "dunkerleyWithShaftCriticalSpeed",
                    "1/ω² = 1/ωs² + Σ 1/ωii²",
                    "angularSpeed",
                    combined,
                    "rpm",
                )
            )
            parts.append(f"with the shaft {shown('angularSpeed', combined, 'rpm')}")
            dunkerley = combined
    if inputs.get("operatingSpeed") is not None:
        speed = read(inputs, "operatingSpeed", "angularSpeed")
        lowest = dunkerley if dunkerley is not None else rayleigh
        ratio = lowest / speed
        verdict = "sufficient" if ratio >= GUIDELINE * (1 - 1e-12) else "insufficient"
        outputs["criticalToOperatingRatio"] = out("ratio", ratio, "1")
        outputs["speedVerdict"] = text_value(verdict)
        steps.append(
            step(
                "criticalToOperatingRatio",
                "ω1/ω_op ("
                + ("Dunkerley" if dunkerley is not None else "Rayleigh")
                + "), sufficient when ≥ 2",
                "ratio",
                ratio,
                "1",
            )
        )
        parts.append(f"ω1/ω_op = {ratio:.3g}: {verdict}")
    return result(outputs, steps, f"{method}: " + "; ".join(parts))


_MASS_INPUTS: dict[str, Any] = {}
for _i in range(1, MAX_MASSES + 1):
    _MASS_INPUTS[f"mass{_i}"] = quantity("mass", "kg", required=_i == 1)
    _MASS_INPUTS[f"position{_i}"] = quantity("length", "m", required=False)
    _MASS_INPUTS[f"staticDeflection{_i}"] = quantity("length", "m", required=False)
    _MASS_INPUTS[f"selfDeflection{_i}"] = quantity("length", "m", required=False)

register_formula(
    {
        "id": "shaft.lumped-mass-critical-speed.v1",
        "keywords": [
            "위험속도",
            "축 위험속도",
            "임계속도",
            "고유진동수",
            "레일리",
            "던커리",
            "던커레이",
            "집중질량",
            "롤러 위험속도",
            "스핀들",
            "풀리",
            "기어 축",
            "critical speed",
            "whirling",
            "shaft critical speed",
            "rayleigh",
            "dunkerley",
            "lumped mass",
            "influence coefficient",
            "first critical",
        ],
        "title": "집중질량을 단 축의 1차 위험속도 (레일리·던커리)",
        "titleEn": "First critical speed of a shaft with lumped masses (Rayleigh, Dunkerley)",
        "domain": "기계요소",
        "summary": "First critical speed of a shaft between two bearings carrying up to six gears, pulleys or rotors: Rayleigh's estimate (high) and Dunkerley's (low) from the influence coefficients of a uniform simply supported shaft or from deflections given by the user, with the shaft's own critical speed added to Dunkerley and a check against twice the operating speed.",
        "latex": r"\omega_1=\sqrt{\frac{g\sum w_i y_i}{\sum w_i y_i^2}},\quad \frac{1}{\omega_1^2}\approx\frac{1}{\omega_s^2}+\sum\frac{1}{\omega_{ii}^2},\ \omega_{ii}^2=\frac{g}{w_i\delta_{ii}},\quad \omega_s=\left(\frac{\pi}{l}\right)^2\sqrt{\frac{EI}{\rho A}}",
        "sourceIds": source_ids("shaft.lumped-mass-critical-speed.v1"),
        "assumptions": [
            "The shaft is simply supported by two rigid bearings span apart; mass1 … mass6 are the attached masses (for a weight in lbf give the mass in lb).",
            "Uniform shaft: give span, youngsModulus, shaftDiameter (solid) or secondMoment, and position1 … (distance of each mass from the left bearing, inside the span). The deflections under the weights follow from the influence coefficients δij of Eq. (7–24).",
            "Stepped or otherwise non-uniform shaft: give staticDeflection1 … instead, the deflection at each mass with all the weights acting (from a beam calculation or FEA), for Rayleigh's estimate; give selfDeflection1 …, the deflection at each mass under its own weight alone, for Dunkerley's.",
            "Rayleigh's estimate is above the true first critical speed and Dunkerley's below it; the true value lies between. shaftDensity (with a uniform shaft) adds the shaft's own mass to Dunkerley through its critical speed (π/l)²·√(EI/(ρA)); in Rayleigh the shaft's mass is left out unless it is split into lumped masses.",
            "operatingSpeed (optional) gives the ratio of the lower estimate to the operating speed and speedVerdict 'sufficient' when it is at least 2, the margin the source says designers seek.",
            "Overhung masses, bearing and housing flexibility, gyroscopic effects and torsional critical speeds are not covered; for a ball screw use ballscrew.critical-speed-full.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "span": quantity("length", "m", required=False),
            "youngsModulus": quantity("stress", "Pa", required=False),
            "shaftDiameter": quantity("length", "m", required=False),
            "secondMoment": quantity("secondMoment", "m⁴", required=False),
            "crossSectionArea": quantity("area", "m²", required=False),
            "shaftDensity": quantity("density", "kg/m³", required=False),
            **_MASS_INPUTS,
            "operatingSpeed": quantity("angularSpeed", "rad/s", required=False),
        },
        "outputs": {
            "rayleighCriticalSpeed": quantity("angularSpeed", "rad/s", required=False),
            "dunkerleyCriticalSpeed": quantity("angularSpeed", "rad/s", required=False),
            "shaftCriticalSpeed": quantity("angularSpeed", "rad/s", required=False),
            "dunkerleyWithShaftCriticalSpeed": quantity("angularSpeed", "rad/s", required=False),
            **{
                f"deflectionAtMass{i}": quantity("length", "m", required=False)
                for i in range(1, MAX_MASSES + 1)
            },
            "criticalToOperatingRatio": quantity("ratio", "1", required=False),
            "speedVerdict": {**text_output(), "required": False},
        },
        "calculate": _critical_speed,
    }
)
