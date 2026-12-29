"""Bolt group under an eccentric in-plane load: primary and secondary shear on each bolt
(Shigley Sec. 8–12), for bolts given by coordinates or by a circular or rectangular pattern."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value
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
    text_output,
)
from .helpers import register_formula

MAX_LISTED = 12  # bolts by coordinates, and bolts whose load is reported one by one
MAX_PATTERN = 64
PATTERNS = ["circle", "rectangular-grid"]
SHEAR_PLANES = {"single": 1, "double": 2}


def source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _whole(inputs: dict[str, Any], name: str, least: int, most: int) -> int:
    value = read(inputs, name, "count")
    if not num.is_safe_integer(value) or not least <= value <= most:
        raise num.InputRangeError(f"{name} must be a whole number from {least} to {most}.")
    return int(value)


def _pattern_bolts(inputs: dict[str, Any], pattern: str) -> list[tuple[float, float]]:
    used = {
        "circle": ("boltCount", "boltCircleDiameter", "patternAngle"),
        "rectangular-grid": ("rowCount", "columnCount", "pitchX", "pitchY"),
    }
    other = used["rectangular-grid" if pattern == "circle" else "circle"]
    stray = [n for n in other if inputs.get(n) is not None]
    if stray:
        raise num.InputRangeError(f"{', '.join(stray)} is not used with pattern '{pattern}'.")
    if pattern == "circle":
        count = _whole(inputs, "boltCount", 2, MAX_PATTERN)
        radius = read(inputs, "boltCircleDiameter", "length") / 2
        start = (
            0.0
            if inputs.get("patternAngle") is None
            else read(inputs, "patternAngle", "angle", minimum="any")
        )
        return [
            (
                radius * math.cos(start + 2 * math.pi * k / count),
                radius * math.sin(start + 2 * math.pi * k / count),
            )
            for k in range(count)
        ]
    rows = _whole(inputs, "rowCount", 1, MAX_PATTERN)
    columns = _whole(inputs, "columnCount", 1, MAX_PATTERN)
    if rows * columns < 2 or rows * columns > MAX_PATTERN:
        raise num.InputRangeError(f"The grid must have 2 to {MAX_PATTERN} bolts.")
    pitch_x = read(inputs, "pitchX", "length") if columns > 1 else 0.0
    pitch_y = read(inputs, "pitchY", "length") if rows > 1 else 0.0
    return [
        ((c - (columns - 1) / 2) * pitch_x, ((rows - 1) / 2 - r) * pitch_y)
        for r in range(rows)
        for c in range(columns)
    ]


def _bolts(inputs: dict[str, Any]) -> tuple[list[tuple[float, float]], str]:
    listed = [
        i
        for i in range(1, MAX_LISTED + 1)
        if inputs.get(f"boltX{i}") is not None or inputs.get(f"boltY{i}") is not None
    ]
    if inputs.get("pattern") is not None:
        if listed:
            raise num.InputRangeError("Give the bolts by coordinates or by pattern, not both.")
        pattern = read_choice(inputs, "pattern", PATTERNS)
        return _pattern_bolts(inputs, pattern), pattern
    if not listed:
        raise num.InputRangeError(
            "Give the bolt positions: boltX1, boltY1, boltX2, boltY2, … (up to 12), or a "
            "pattern ('circle' or 'rectangular-grid')."
        )
    if listed != list(range(1, len(listed) + 1)) or len(listed) < 2:
        raise num.InputRangeError("Number the bolts from 1 without gaps, at least two bolts.")
    missing = [
        name for i in listed for name in (f"boltX{i}", f"boltY{i}") if inputs.get(name) is None
    ]
    if missing:
        raise num.InputRangeError(
            f"Give both coordinates of each bolt: {', '.join(missing)} is missing."
        )
    return [
        (
            read(inputs, f"boltX{i}", "length", minimum="any"),
            read(inputs, f"boltY{i}", "length", minimum="any"),
        )
        for i in listed
    ], "coordinates"


def _eccentric(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    bolts, layout = _bolts(inputs)
    n = len(bolts)
    fx = 0.0 if inputs.get("forceX") is None else read(inputs, "forceX", "force", minimum="any")
    fy = 0.0 if inputs.get("forceY") is None else read(inputs, "forceY", "force", minimum="any")
    has_point = inputs.get("loadPointX") is not None or inputs.get("loadPointY") is not None
    extra = 0.0 if inputs.get("moment") is None else read(inputs, "moment", "torque", minimum="any")
    if fx == 0 and fy == 0 and extra == 0:
        raise num.InputRangeError("Give the load: forceX and/or forceY, and/or a moment.")
    if has_point and fx == 0 and fy == 0:
        raise num.InputRangeError(
            "loadPointX and loadPointY locate a force: give forceX or forceY."
        )
    cx = sum(x for x, _ in bolts) / n
    cy = sum(y for _, y in bolts) / n
    px = (
        cx
        if inputs.get("loadPointX") is None
        else read(inputs, "loadPointX", "length", minimum="any")
    )
    py = (
        cy
        if inputs.get("loadPointY") is None
        else read(inputs, "loadPointY", "length", minimum="any")
    )
    moment = (px - cx) * fy - (py - cy) * fx + extra
    radii_sq = [(x - cx) ** 2 + (y - cy) ** 2 for x, y in bolts]
    polar = sum(radii_sq)
    if polar == 0 and moment != 0:
        raise num.InputRangeError("All bolts are at one point, so the group cannot take a moment.")
    primary = (fx / n, fy / n)
    loads = []
    secondary = []
    for (x, y), r2 in zip(bolts, radii_sq, strict=True):
        k = moment / polar if polar else 0.0
        sx, sy = -k * (y - cy), k * (x - cx)
        secondary.append(math.sqrt(r2) * abs(k))
        loads.append(math.hypot(primary[0] + sx, primary[1] + sy))
    worst = max(range(n), key=lambda i: (round(loads[i], 9), -i))
    f_max = loads[worst]
    outputs: dict[str, Any] = {
        "boltCount": out("count", n, "1"),
        "centroidX": out("length", cx, "mm"),
        "centroidY": out("length", cy, "mm"),
        "momentAboutCentroid": out("torque", moment, "N·m"),
        "sumOfSquaredRadii": out("area", polar, "mm²"),
        "primaryShearPerBolt": out("force", math.hypot(*primary), "N"),
        "maximumSecondaryShear": out("force", max(secondary), "N"),
        "maximumBoltLoad": out("force", f_max, "N"),
        "governingBolt": text_value(f"bolt {worst + 1}"),
    }
    if n <= MAX_LISTED:
        for i, load in enumerate(loads, start=1):
            outputs[f"boltLoad{i}"] = out("force", load, "N")
    steps = [
        step("centroidX", "x̄ = Σx/n", "length", cx, "mm"),
        step("centroidY", "ȳ = Σy/n", "length", cy, "mm"),
        step(
            "momentAboutCentroid",
            "M = (xP − x̄)·Fy − (yP − ȳ)·Fx + M0",
            "torque",
            moment,
            "N·m",
        ),
        step("sumOfSquaredRadii", "Σr²", "area", polar, "mm²"),
        step("primaryShearPerBolt", "F' = F/n", "force", math.hypot(*primary), "N"),
        step("maximumSecondaryShear", "F'' = M·r/Σr² (largest r)", "force", max(secondary), "N"),
        step("maximumBoltLoad", "|F' + F''| on the most loaded bolt", "force", f_max, "N"),
    ]
    trace = (
        f"{n} bolts ({layout}); M = {shown('torque', moment, 'N·m')}, "
        f"F' = {shown('force', math.hypot(*primary), 'N')}, "
        f"F''max = {shown('force', max(secondary), 'N')}; "
        f"bolt {worst + 1} carries {shown('force', f_max, 'N')}"
    )
    has_d = inputs.get("shankDiameter") is not None
    has_area = inputs.get("shearArea") is not None
    if has_d and has_area:
        raise num.InputRangeError("Give shankDiameter or shearArea, not both.")
    planes = SHEAR_PLANES[read_choice(inputs, "shearPlanes", list(SHEAR_PLANES))]
    diameter = read(inputs, "shankDiameter", "length") if has_d else None
    area = (
        math.pi * diameter**2 / 4
        if diameter is not None
        else (read(inputs, "shearArea", "area") if has_area else None)
    )
    tau = None
    if area is not None:
        tau = f_max / (planes * area)
        outputs["shearAreaPerPlane"] = out("area", area, "mm²")
        outputs["shearStress"] = out("stress", tau, "MPa")
        steps.append(step("shearStress", "τ = F/(m·A)", "stress", tau, "MPa"))
        trace += f"; τ = {shown('stress', tau, 'MPa')}"
    if inputs.get("plateThickness") is not None:
        if diameter is None:
            raise num.InputRangeError("The bearing stress needs shankDiameter with plateThickness.")
        bearing = f_max / (read(inputs, "plateThickness", "length") * diameter)
        outputs["bearingStress"] = out("stress", bearing, "MPa")
        steps.append(step("bearingStress", "σb = F/(t·d)", "stress", bearing, "MPa"))
        trace += f"; σb = {shown('stress', bearing, 'MPa')}"
    if inputs.get("yieldStrength") is not None:
        if tau is None:
            raise num.InputRangeError(
                "The safety factor needs the bolt section: give shankDiameter or shearArea."
            )
        ssy = 0.577 * read(inputs, "yieldStrength", "stress")
        factor = math.inf if tau == 0 else ssy / tau
        outputs["shearYieldStrength"] = out("stress", ssy, "MPa")
        outputs["safetyFactor"] = out("ratio", factor, "1")
        steps += [
            step("shearYieldStrength", "Ssy = 0.577·Sy", "stress", ssy, "MPa"),
            step("safetyFactor", "n = Ssy/τ", "ratio", factor, "1"),
        ]
        trace += f"; n = {factor:.4g}"
    return result(outputs, steps, trace)


_BOLT_INPUTS: dict[str, Any] = {}
for _i in range(1, MAX_LISTED + 1):
    _BOLT_INPUTS[f"boltX{_i}"] = quantity("length", "m", required=False)
    _BOLT_INPUTS[f"boltY{_i}"] = quantity("length", "m", required=False)

register_formula(
    {
        "id": "joint.bolt-group-eccentric-shear.v1",
        "keywords": [
            "볼트 그룹",
            "편심 하중",
            "편심 전단",
            "볼트 배치",
            "2차 전단",
            "모멘트 하중",
            "리벳",
            "브래킷 볼트",
            "볼트당 최대 하중",
            "볼트 원",
            "PCD",
            "eccentric load",
            "bolt group",
            "eccentric shear",
            "secondary shear",
            "primary shear",
            "bracket bolts",
            "rivet group",
            "bolt pattern",
        ],
        "title": "편심 하중을 받는 볼트 그룹 (1차·2차 전단, 볼트별 하중)",
        "titleEn": "Bolt group under an eccentric in-plane load: primary and secondary shear on each bolt",
        "domain": "체결",
        "summary": "Load on each bolt of a group carrying an in-plane force off its centroid (a bracket or a cantilevered bar): the centroid, the moment about it, the primary shear F/n, the secondary shear M·r/Σr² and their vector sum on every bolt, the most loaded bolt, and its shear and bearing stress and safety factor. Bolts are given by coordinates (up to 12) or as a circular or rectangular pattern.",
        "latex": r"F'=\frac{F}{n},\quad F''_i=\frac{M\,r_i}{\sum r_j^2},\quad \vec F_i=\vec F'+\vec F''_i,\quad \tau=\frac{F_{\max}}{mA},\quad \sigma_b=\frac{F_{\max}}{t\,d}",
        "sourceIds": source_ids("joint.bolt-group-eccentric-shear.v1"),
        "assumptions": [
            "All bolts have the same diameter, fit tightly (or the preload is taken as lost, so friction is ignored) and the plates are rigid: the plates turn about the bolt-group centroid and each bolt's secondary shear is proportional to its distance from it.",
            "Bolts: boltX1, boltY1, boltX2, boltY2, … in one x-y frame (at least two, up to 12), or pattern 'circle' (boltCount on boltCircleDiameter, the first at patternAngle from +x, default 0°) or 'rectangular-grid' (rowCount × columnCount at pitchX, pitchY), centred on the origin and numbered row by row from the top left.",
            "Load: forceX and forceY are the components of the in-plane force, acting through the point loadPointX, loadPointY (by default the centroid); moment adds a couple, counterclockwise positive. The moment about the centroid is M = (xP − x̄)·Fy − (yP − ȳ)·Fx + M0.",
            "boltLoad1 … give the resultant on each bolt for up to 12 bolts; governingBolt names the most loaded one.",
            "shankDiameter (or shearArea for threads in the shear plane, for example the tensile-stress area from lookup_standard) gives the shear stress F/(m·A) with shearPlanes single (default) or double; plateThickness with shankDiameter gives the bearing stress on the thinnest plate. yieldStrength gives Ssy = 0.577·Sy and the shear safety factor.",
            "Net-section tension, edge tear-out and bending of the plates, bolt tension from out-of-plane loads, and friction-grip (slip-critical) joints are not checked; for a load through the centroid see joint.bolt-group-direct-shear.v1.",
        ],
        "contract": contract(),
        "inputs": {
            **_BOLT_INPUTS,
            "pattern": choice(PATTERNS, required=False),
            "boltCount": quantity("count", "1", required=False),
            "boltCircleDiameter": quantity("length", "m", required=False),
            "patternAngle": quantity("angle", "rad", required=False),
            "rowCount": quantity("count", "1", required=False),
            "columnCount": quantity("count", "1", required=False),
            "pitchX": quantity("length", "m", required=False),
            "pitchY": quantity("length", "m", required=False),
            "forceX": quantity("force", "N", required=False),
            "forceY": quantity("force", "N", required=False),
            "loadPointX": quantity("length", "m", required=False),
            "loadPointY": quantity("length", "m", required=False),
            "moment": quantity("torque", "N·m", required=False),
            "shankDiameter": quantity("length", "m", required=False),
            "shearArea": quantity("area", "m²", required=False),
            "shearPlanes": choice(
                list(SHEAR_PLANES), required=False, default={"kind": "literal", "value": "single"}
            ),
            "plateThickness": quantity("length", "m", required=False),
            "yieldStrength": quantity("stress", "Pa", required=False),
        },
        "outputs": {
            "boltCount": quantity("count", "1"),
            "centroidX": quantity("length", "m"),
            "centroidY": quantity("length", "m"),
            "momentAboutCentroid": quantity("torque", "N·m"),
            "sumOfSquaredRadii": quantity("area", "m²"),
            "primaryShearPerBolt": quantity("force", "N"),
            "maximumSecondaryShear": quantity("force", "N"),
            "maximumBoltLoad": quantity("force", "N"),
            "governingBolt": text_output(),
            **{
                f"boltLoad{i}": quantity("force", "N", required=False)
                for i in range(1, MAX_LISTED + 1)
            },
            "shearAreaPerPlane": quantity("area", "m²", required=False),
            "shearStress": quantity("stress", "Pa", required=False),
            "bearingStress": quantity("stress", "Pa", required=False),
            "shearYieldStrength": quantity("stress", "Pa", required=False),
            "safetyFactor": quantity(
                "ratio", "1", required=False, numericDomain="finiteOrInfinity"
            ),
        },
        "calculate": _eccentric,
    }
)
