"""Diagonal bracing: the lateral stiffness a pin-ended diagonal adds to a frame bay, and what
that does to the frame's sway and the brace force."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..registry import register_formula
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
)


def _diagonal(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    area = read(inputs, "braceArea", "area")
    modulus = read(inputs, "elasticModulus", "stress")
    width = read(inputs, "bayWidth", "length")
    height = read(inputs, "bayHeight", "length")
    count = read_optional(inputs, "effectiveBraces", "count", 1.0)
    frame = read_optional(inputs, "frameStiffness", "linearStiffness", 0.0)
    load = abs(read_optional(inputs, "lateralLoad", "force", 0.0))
    if count < 1 or count != int(count):
        raise num.InputRangeError("effectiveBraces must be a whole number of at least 1.")
    if frame < 0:
        raise num.InputRangeError("frameStiffness must be at least 0.")
    length = math.hypot(width, height)
    cosine = width / length
    brace = count * modulus * area / length * cosine**2
    total = brace + frame
    sway = load / total
    brace_force = load * brace / total / (count * cosine)
    outputs = {
        "braceLength": out("length", length, "mm"),
        "braceAngle": out("angle", math.atan2(height, width), "deg"),
        "braceStiffness": out("linearStiffness", brace, "N/mm"),
        "totalStiffness": out("linearStiffness", total, "N/mm"),
        "lateralDeflection": out("length", sway, "mm"),
        "braceAxialForce": out("force", brace_force, "N"),
    }
    steps = [
        step("braceLength", "√(b² + h²)", "length", length, "mm"),
        step("braceStiffness", "n·E·A/Ld·cos²θ, cos θ = b/Ld", "linearStiffness", brace, "N/mm"),
        step("totalStiffness", "k_brace + k_frame", "linearStiffness", total, "N/mm"),
        step("lateralDeflection", "F/k_total", "length", sway, "mm"),
        step("braceAxialForce", "F·(k_brace/k_total)/(n·cos θ)", "force", brace_force, "N"),
    ]
    trace = (
        f"k = {count:g}·{shown('stress', modulus, 'GPa')}·{shown('area', area, 'mm²')}/"
        f"{shown('length', length, 'mm')}·{cosine:.5g}² = {shown('linearStiffness', brace, 'N/mm')}"
        f"; total {shown('linearStiffness', total, 'N/mm')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "brace.diagonal-lateral-stiffness.v1",
        "keywords": keywords("brace.diagonal-lateral-stiffness.v1"),
        "title": "대각 브레이스 보강 횡강성",
        "titleEn": "Lateral stiffness added by a diagonal brace",
        "domain": "구조·진동",
        "summary": "Lateral stiffness a pin-ended diagonal brace adds to a rectangular frame bay, the bay's total stiffness with the existing frame, and the sway and brace force under a lateral load.",
        "latex": r"k_{\mathrm{brace}}=n\frac{EA}{L_d}\cos^2\theta,\quad L_d=\sqrt{b^2+h^2},\quad \cos\theta=\frac{b}{L_d},\quad k=k_{\mathrm{brace}}+k_{\mathrm{frame}},\quad N=\frac{F\,k_{\mathrm{brace}}/k}{n\cos\theta}",
        "sourceIds": source_ids("brace.diagonal-lateral-stiffness.v1"),
        "assumptions": [
            "Pin-ended diagonal in the plane of the sway, from the base of one post to the top of the other; only its axial stretch is counted, and the posts are taken as axially rigid.",
            "effectiveBraces n counts the diagonals that resist the sway in one direction. In X-bracing made of slender rods, flats or cables the compression diagonal buckles, so count only the tension one (n = 1); count both only if the compression diagonal is checked against buckling (column.critical-load.v1).",
            "Bolt slip, gusset and connection flexibility are not included and can lower the real stiffness considerably; welded or pretensioned connections come closest to this value.",
            "frameStiffness is the sway stiffness of the posts without the brace (for example from beam.cantilever-end-load.v1 or beam.fixed-guided-end-load.v1); it defaults to 0. A brace stiffens only the plane it lies in.",
            "lateralLoad defaults to 0; give the axis's inertial force m·a to get the sway and the brace force.",
        ],
        "contract": contract(),
        "inputs": {
            "braceArea": quantity("area", "m²"),
            "elasticModulus": quantity("stress", "Pa"),
            "bayWidth": quantity("length", "m"),
            "bayHeight": quantity("length", "m"),
            "effectiveBraces": optional_quantity("count", "1", 1),
            "frameStiffness": optional_quantity("linearStiffness", "N/m", 0),
            "lateralLoad": optional_quantity("force", "N", 0),
        },
        "outputs": {
            "braceLength": quantity("length", "m"),
            "braceAngle": quantity("angle", "rad"),
            "braceStiffness": quantity("linearStiffness", "N/m"),
            "totalStiffness": quantity("linearStiffness", "N/m"),
            "lateralDeflection": quantity("length", "m"),
            "braceAxialForce": quantity("force", "N"),
        },
        "calculate": _diagonal,
    }
)
