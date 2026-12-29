"""Section properties of common cross-sections: area, second moment, section modulus, radius of
gyration and, for round sections, the polar moment."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from .design_common import contract, keywords, out, quantity, read, result, source_ids, step
from .helpers import register_formula


def _rect_props(b: float, h: float) -> tuple[float, float, float]:
    """Area and second moments about the centroidal axes parallel to b and to h."""
    return b * h, b * h**3 / 12, h * b**3 / 12


def _steps(values: dict[str, tuple[str, float, str, str]]) -> list[dict[str, Any]]:
    return [
        step(name, expr, kind, value, unit) for name, (kind, value, unit, expr) in values.items()
    ]


def _register(
    formula_id: str,
    title: str,
    title_en: str,
    summary: str,
    latex: str,
    assumptions: list[str],
    inputs: dict[str, Any],
    outputs: dict[str, str],
    calculate: Any,
) -> None:
    canonical = {"area": "m²", "secondMoment": "m⁴", "sectionModulus": "m³(section)", "length": "m"}
    register_formula(
        {
            "id": formula_id,
            "keywords": keywords(formula_id),
            "title": title,
            "titleEn": title_en,
            "domain": "구조",
            "summary": summary,
            "latex": latex,
            "sourceIds": source_ids(formula_id),
            "assumptions": assumptions,
            "contract": contract(),
            "inputs": inputs,
            "outputs": {name: quantity(kind, canonical[kind]) for name, kind in outputs.items()},
            "calculate": calculate,
        }
    )


def _finish(values: dict[str, tuple[str, float, str, str]]) -> dict[str, Any]:
    for name, (_, value, _, _) in values.items():
        if not num.is_finite(value) or value <= 0:
            raise num.InputRangeError(f"{name} came out non-positive; check the dimensions.")
    outputs = {name: out(kind, value, unit) for name, (kind, value, unit, _) in values.items()}
    return result(outputs, _steps(values))


RECT_OUTPUTS = {
    "area": "area",
    "secondMoment": "secondMoment",
    "sectionModulus": "sectionModulus",
    "secondMomentWeak": "secondMoment",
    "sectionModulusWeak": "sectionModulus",
    "minimumRadiusOfGyration": "length",
}


# --- section.rectangle.v1 ---------------------------------------------------------------


def _rectangle(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    b = read(inputs, "width", "length")
    h = read(inputs, "height", "length")
    area, strong, weak = _rect_props(b, h)
    return _finish(
        {
            "area": ("area", area, "mm²", "b·h"),
            "secondMoment": ("secondMoment", strong, "mm⁴", "b·h³/12"),
            "sectionModulus": ("sectionModulus", strong / (h / 2), "mm³", "b·h²/6"),
            "secondMomentWeak": ("secondMoment", weak, "mm⁴", "h·b³/12"),
            "sectionModulusWeak": ("sectionModulus", weak / (b / 2), "mm³", "h·b²/6"),
            "minimumRadiusOfGyration": (
                "length",
                math.sqrt(min(strong, weak) / area),
                "mm",
                "√(I_min/A)",
            ),
        }
    )


_register(
    "section.rectangle.v1",
    "직사각형 단면 성질",
    "Solid rectangular section properties",
    "Area, second moments and section moduli about both centroidal axes, and the smallest radius of gyration of a solid rectangle.",
    r"A=bh,\quad I=\frac{bh^3}{12},\quad Z=\frac{bh^2}{6},\quad I_{\mathrm{weak}}=\frac{hb^3}{12},\quad r_{\min}=\sqrt{\frac{I_{\min}}{A}}",
    [
        "height h is the depth in the direction of the bending load; secondMoment and sectionModulus are about the axis parallel to the width b.",
        "Use minimumRadiusOfGyration for column buckling, which happens about the weak axis.",
    ],
    {"width": quantity("length", "m"), "height": quantity("length", "m")},
    RECT_OUTPUTS,
    _rectangle,
)


# --- section.rectangular-tube.v1 --------------------------------------------------------


def _tube(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    b = read(inputs, "outerWidth", "length")
    h = read(inputs, "outerHeight", "length")
    t = read(inputs, "wallThickness", "length")
    if 2 * t >= min(b, h):
        raise num.InputRangeError("wallThickness must be less than half the smaller outer side.")
    outer = _rect_props(b, h)
    inner = _rect_props(b - 2 * t, h - 2 * t)
    area, strong, weak = (o - i for o, i in zip(outer, inner, strict=True))
    return _finish(
        {
            "area": ("area", area, "mm²", "B·H − (B−2t)(H−2t)"),
            "secondMoment": ("secondMoment", strong, "mm⁴", "[B·H³ − (B−2t)(H−2t)³]/12"),
            "sectionModulus": ("sectionModulus", strong / (h / 2), "mm³", "2·I/H"),
            "secondMomentWeak": ("secondMoment", weak, "mm⁴", "[H·B³ − (H−2t)(B−2t)³]/12"),
            "sectionModulusWeak": ("sectionModulus", weak / (b / 2), "mm³", "2·I_weak/B"),
            "minimumRadiusOfGyration": (
                "length",
                math.sqrt(min(strong, weak) / area),
                "mm",
                "√(I_min/A)",
            ),
        }
    )


_register(
    "section.rectangular-tube.v1",
    "각관(사각 중공) 단면 성질",
    "Rectangular or square hollow section properties",
    "Area, second moments and section moduli about both axes, and the smallest radius of gyration of a rectangular or square tube with uniform wall thickness.",
    r"A=BH-(B-2t)(H-2t),\quad I=\frac{BH^3-(B-2t)(H-2t)^3}{12},\quad Z=\frac{2I}{H},\quad r_{\min}=\sqrt{\frac{I_{\min}}{A}}",
    [
        "Sharp corners are assumed. Rolled or extruded tubes have corner radii, which lower I by a few percent; use the catalogue value when you have it.",
        "outerHeight H is the depth in the direction of the bending load; secondMoment is about the axis parallel to outerWidth.",
        "Aluminium extrusion profiles with slots (T-slot frames) are not tubes; take their I from the profile catalogue.",
    ],
    {
        "outerWidth": quantity("length", "m"),
        "outerHeight": quantity("length", "m"),
        "wallThickness": quantity("length", "m"),
    },
    RECT_OUTPUTS,
    _tube,
)


ROUND_OUTPUTS = {
    "area": "area",
    "secondMoment": "secondMoment",
    "sectionModulus": "sectionModulus",
    "polarMoment": "secondMoment",
    "polarSectionModulus": "sectionModulus",
    "radiusOfGyration": "length",
}


def _round(outer: float, inner: float, labels: tuple[str, ...]) -> dict[str, Any]:
    area = math.pi * (outer**2 - inner**2) / 4
    second = math.pi * (outer**4 - inner**4) / 64
    return _finish(
        {
            "area": ("area", area, "mm²", labels[0]),
            "secondMoment": ("secondMoment", second, "mm⁴", labels[1]),
            "sectionModulus": ("sectionModulus", second / (outer / 2), "mm³", labels[2]),
            "polarMoment": ("secondMoment", 2 * second, "mm⁴", labels[3]),
            "polarSectionModulus": ("sectionModulus", 2 * second / (outer / 2), "mm³", labels[4]),
            "radiusOfGyration": ("length", math.sqrt(second / area), "mm", labels[5]),
        }
    )


# --- section.solid-round.v1 -------------------------------------------------------------


def _solid_round(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    d = read(inputs, "diameter", "length")
    return _round(d, 0.0, ("π·d²/4", "π·d⁴/64", "π·d³/32", "π·d⁴/32", "π·d³/16", "d/4"))


_register(
    "section.solid-round.v1",
    "원형 단면 성질",
    "Solid round section properties",
    "Area, second moment, section modulus, polar moment, polar section modulus and radius of gyration of a solid round bar or shaft.",
    r"A=\frac{\pi d^2}{4},\quad I=\frac{\pi d^4}{64},\quad Z=\frac{\pi d^3}{32},\quad J=\frac{\pi d^4}{32},\quad Z_p=\frac{\pi d^3}{16},\quad r=\frac{d}{4}",
    [
        "Use secondMoment and sectionModulus for bending, polarMoment and polarSectionModulus for torsion.",
        "A keyway or flat reduces these values; use the net section at that location.",
    ],
    {"diameter": quantity("length", "m")},
    ROUND_OUTPUTS,
    _solid_round,
)


# --- section.hollow-round.v1 ------------------------------------------------------------


def _hollow_round(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    outer = read(inputs, "outerDiameter", "length")
    inner = read(inputs, "innerDiameter", "length", minimum="non-negative")
    if inner >= outer:
        raise num.InputRangeError("innerDiameter must be smaller than outerDiameter.")
    return _round(
        outer,
        inner,
        (
            "π(D²−d²)/4",
            "π(D⁴−d⁴)/64",
            "π(D⁴−d⁴)/(32·D)",
            "π(D⁴−d⁴)/32",
            "π(D⁴−d⁴)/(16·D)",
            "√(I/A)",
        ),
    )


_register(
    "section.hollow-round.v1",
    "원형 중공(파이프) 단면 성질",
    "Hollow round section properties",
    "Area, second moment, section modulus, polar moment, polar section modulus and radius of gyration of a round tube or hollow shaft.",
    r"A=\frac{\pi(D^2-d^2)}{4},\quad I=\frac{\pi(D^4-d^4)}{64},\quad Z=\frac{2I}{D},\quad J=2I,\quad Z_p=\frac{2J}{D},\quad r=\sqrt{\frac{I}{A}}",
    [
        "Concentric bore with uniform wall; for pipe, use the actual outer diameter and wall, not the nominal size.",
        "innerDiameter 0 gives the solid round section, the same as section.solid-round.v1.",
    ],
    {"outerDiameter": quantity("length", "m"), "innerDiameter": quantity("length", "m")},
    ROUND_OUTPUTS,
    _hollow_round,
)
