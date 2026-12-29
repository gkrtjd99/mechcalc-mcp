"""Bolt tightening torque from the thread and bearing friction coefficients (VDI 2230 form), and
the S–N line of a detail category with the EN 1993-1-9 and IIW curve shapes."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..standards import _THREADS
from ..values import text_value
from ..verification_tightening_fatigue import RECORDS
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


def _source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _given(inputs: dict[str, Any], *names: str) -> list[str]:
    return [name for name in names if inputs.get(name) is not None]


def _optional_choice(values: list[str], default: str) -> dict[str, Any]:
    return choice(values, required=False, default={"kind": "literal", "value": default})


def _copy_of(kind: str, unit: str, source: str) -> dict[str, Any]:
    return quantity(kind, unit, required=False, default={"kind": "copy", "from": source})


def _mm(value: float) -> str:
    return f"{value * 1e3:.6g} mm"


# --- joint.tightening-torque-friction.v1 -------------------------------------------------

PITCH_FACTOR = 3 * math.sqrt(3.0) / 8  # d2 = d − 0.649519·P (ISO basic pitch diameter)
COS_HALF_FLANK = math.cos(math.radians(30))  # 60° metric thread, α/2 = 30°

# Bearing face diameter d_w min in mm. Socket head cap screws: ISO 4762:2004 Table 1 (M3 to
# M12, ISO preview) and the fasteners.eu reproduction of the same table (M14 to M36).
# Hexagon head: ISO 4017:2022 product grade A, Tables 1-2 (to M24), grade B Table 3 (M27-M36).
BEARING_FACE = {
    "socket-head": {
        3: 5.07, 4: 6.53, 5: 8.03, 6: 9.38, 8: 12.33, 10: 15.33, 12: 17.23, 14: 20.17,
        16: 23.17, 20: 28.87, 24: 34.81, 30: 43.61, 36: 52.54,
    },
    "hex-head": {
        3: 4.84, 3.5: 5.34, 4: 6.20, 5: 7.20, 6: 8.88, 7: 9.63, 8: 11.63, 10: 14.63, 12: 16.63,
        14: 19.64, 16: 22.49, 18: 25.34, 20: 28.19, 22: 31.71, 24: 33.61, 27: 38.00,
        30: 42.75, 33: 46.55, 36: 51.11,
    },
}  # fmt: skip
HEAD_TYPES = list(BEARING_FACE)

# Clearance hole d_h in mm, ISO 273 (as IS 1821:1987): (fine, medium, coarse).
CLEARANCE_HOLES = {
    3: (3.2, 3.4, 3.6), 3.5: (3.7, 3.9, 4.2), 4: (4.3, 4.5, 4.8), 5: (5.3, 5.5, 5.8),
    6: (6.4, 6.6, 7), 7: (7.4, 7.6, 8), 8: (8.4, 9, 10), 10: (10.5, 11, 12),
    12: (13, 13.5, 14.5), 14: (15, 15.5, 16.5), 16: (17, 17.5, 18.5), 18: (19, 20, 21),
    20: (21, 22, 24), 22: (23, 24, 26), 24: (25, 26, 28), 27: (28, 30, 32), 30: (31, 33, 35),
    33: (34, 36, 38), 36: (37, 39, 42),
}  # fmt: skip
HOLE_SERIES = ["fine", "medium", "coarse"]
THREAD_TERMS = ["vdi-rounded", "exact"]


def _table_size(diameter: float) -> float | None:
    """The table key (mm) for a nominal diameter in m, or None if it is not a tabulated size."""
    mm = round(diameter * 1e3, 6)
    for size in CLEARANCE_HOLES:
        if math.isclose(mm, size, abs_tol=1e-6):
            return size
    return None


def _pitch(inputs: dict[str, Any], diameter: float) -> tuple[float, str]:
    if inputs.get("pitch") is not None:
        pitch = read(inputs, "pitch", "length")
        if pitch > diameter / 4:
            raise num.InputRangeError("pitch must not exceed a quarter of nominalDiameter.")
        return pitch, "given"
    mm = round(diameter * 1e3, 6)
    for size, (_series, coarse, _fines) in _THREADS.items():
        if math.isclose(mm, size, abs_tol=1e-6):
            return coarse * 1e-3, f"ISO 261/262 coarse pitch, M{size:g}"
    raise num.InputRangeError(
        "nominalDiameter is not an ISO metric coarse size of the table; give pitch as well."
    )


def _bearing_diameter(
    inputs: dict[str, Any], diameter: float
) -> tuple[float, float | None, float | None, str]:
    """(D_Km, d_w or None, D_Ki or None, how D_Km was found)."""
    if inputs.get("effectiveBearingDiameter") is not None:
        if _given(inputs, "bearingOuterDiameter", "holeDiameter"):
            raise num.InputRangeError(
                "Give effectiveBearingDiameter, or bearingOuterDiameter and holeDiameter, not both."
            )
        value = read(inputs, "effectiveBearingDiameter", "length")
        if value <= diameter:
            raise num.InputRangeError(
                "effectiveBearingDiameter must be larger than nominalDiameter."
            )
        return value, None, None, "given"
    size = _table_size(diameter)
    notes = []
    if inputs.get("bearingOuterDiameter") is not None:
        outer = read(inputs, "bearingOuterDiameter", "length")
        notes.append("d_w given")
    else:
        head = read_choice(inputs, "headType", HEAD_TYPES)
        table = BEARING_FACE[head]
        if size is None or size not in table:
            sizes = ", ".join(f"M{s:g}" for s in table)
            raise num.InputRangeError(
                f"No {head} bearing face diameter for this size (tabulated: {sizes}); give "
                "bearingOuterDiameter (d_w) or effectiveBearingDiameter."
            )
        outer = table[size] * 1e-3
        standard = "ISO 4762" if head == "socket-head" else "ISO 4017"
        notes.append(f"d_w min of {standard}, M{size:g}")
    if inputs.get("holeDiameter") is not None:
        hole = read(inputs, "holeDiameter", "length")
        notes.append("D_Ki given")
    else:
        series = read_choice(inputs, "holeSeries", HOLE_SERIES)
        if size is None:
            raise num.InputRangeError(
                "No ISO 273 clearance hole for this size; give holeDiameter (or "
                "effectiveBearingDiameter)."
            )
        hole = CLEARANCE_HOLES[size][HOLE_SERIES.index(series)] * 1e-3
        notes.append(f"D_Ki = ISO 273 {series} clearance hole, M{size:g}")
    if hole < diameter:
        raise num.InputRangeError("holeDiameter must be at least nominalDiameter.")
    if outer <= hole:
        raise num.InputRangeError("bearingOuterDiameter (d_w) must be larger than holeDiameter.")
    return (outer + hole) / 2, outer, hole, "; ".join(notes)


def _tightening_torque(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    load = _given(inputs, "preload", "tighteningTorque")
    if len(load) != 1:
        raise num.InputRangeError("Give preload (for the torque) or tighteningTorque (for the preload), one of them.")  # fmt: skip
    diameter = read(inputs, "nominalDiameter", "length")
    pitch, pitch_note = _pitch(inputs, diameter)
    if inputs.get("pitchDiameter") is not None:
        d2 = read(inputs, "pitchDiameter", "length")
        if not diameter - pitch < d2 < diameter:
            raise num.InputRangeError("pitchDiameter must lie between d − P and d.")
    else:
        d2 = diameter - PITCH_FACTOR * pitch
    mu_g = read(inputs, "threadFriction", "ratio")
    mu_k = read(inputs, "bearingFriction", "ratio", minimum="non-negative")
    if mu_g > 1 or mu_k > 1:
        raise num.InputRangeError("threadFriction and bearingFriction are coefficients, at most 1 (typically 0.08 to 0.24).")  # fmt: skip
    d_km, outer, hole, bearing_note = _bearing_diameter(inputs, diameter)
    terms = read_choice(inputs, "threadTerms", THREAD_TERMS)
    if terms == "exact":
        pitch_term, friction_term = pitch / (2 * math.pi), d2 * mu_g / (2 * COS_HALF_FLANK)
        pitch_expr, friction_expr = "P/(2π)", "d2·μG/(2·cos 30°)"
    else:
        pitch_term, friction_term = 0.16 * pitch, 0.58 * d2 * mu_g
        pitch_expr, friction_expr = "0.16·P", "0.58·d2·μG"
    bearing_term = d_km / 2 * mu_k
    lever = pitch_term + friction_term + bearing_term  # torque per unit preload, m
    if load == ["preload"]:
        preload = read(inputs, "preload", "force")
        torque = preload * lever
    else:
        torque = read(inputs, "tighteningTorque", "torque")
        preload = torque / lever
    nut_factor = lever / diameter
    outputs = {
        "tighteningTorque": out("torque", torque, "N·m"),
        "preload": out("force", preload, "kN"),
        "pitchTorque": out("torque", preload * pitch_term, "N·m"),
        "threadFrictionTorque": out("torque", preload * friction_term, "N·m"),
        "threadTorque": out("torque", preload * (pitch_term + friction_term), "N·m"),
        "bearingFrictionTorque": out("torque", preload * bearing_term, "N·m"),
        "nutFactor": out("ratio", nut_factor, "1"),
        "pitch": out("length", pitch, "mm"),
        "pitchDiameter": out("length", d2, "mm"),
        "effectiveBearingDiameter": out("length", d_km, "mm"),
    }
    if outer is not None:
        outputs["bearingOuterDiameter"] = out("length", outer, "mm")
        outputs["holeDiameter"] = out("length", hole, "mm")
    steps = [
        step("pitch", f"P ({pitch_note})", "length", pitch, "mm"),
        step(
            "pitchDiameter",
            "d2 = d − 0.649519·P" if inputs.get("pitchDiameter") is None else "d2 (given)",
            "length",
            d2,
            "mm",
        ),  # fmt: skip
        step(
            "effectiveBearingDiameter",
            f"D_Km = (d_w + D_Ki)/2 ({bearing_note})",
            "length",
            d_km,
            "mm",
        ),  # fmt: skip
        step("pitchTorque", f"F_M·{pitch_expr}", "torque", preload * pitch_term, "N·m"),
        step(
            "threadFrictionTorque", f"F_M·{friction_expr}", "torque", preload * friction_term, "N·m"
        ),  # fmt: skip
        step("bearingFrictionTorque", "F_M·D_Km/2·μK", "torque", preload * bearing_term, "N·m"),
        step(
            "tighteningTorque",
            f"M_A = F_M·({pitch_expr} + {friction_expr} + D_Km/2·μK)",
            "torque",
            torque,
            "N·m",
        ),  # fmt: skip
        step("nutFactor", "K = M_A/(F_M·d)", "ratio", nut_factor, "1"),
    ]
    if load == ["tighteningTorque"]:
        steps.append(step("preload", "F_M = M_A/(…)", "force", preload, "kN"))
    trace = (
        f"M_A = {shown('force', preload, 'kN')} × ({pitch_expr} + {friction_expr} + D_Km/2·μK) with "
        f"P = {_mm(pitch)}, d2 = {_mm(d2)}, μG = {mu_g:g}, D_Km = {_mm(d_km)}, μK = {mu_k:g}: "
        f"{shown('torque', preload * pitch_term, 'N·m')} + "
        f"{shown('torque', preload * friction_term, 'N·m')} + "
        f"{shown('torque', preload * bearing_term, 'N·m')} = {shown('torque', torque, 'N·m')}; "
        f"K = {nut_factor:.4g}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "joint.tightening-torque-friction.v1",
        "keywords": [
            "조임토크",
            "체결토크",
            "체결 토크",
            "조임 토크",
            "토크",
            "볼트 토크",
            "축력",
            "예압",
            "체결력",
            "마찰계수",
            "나사 마찰",
            "좌면 마찰",
            "너트계수",
            "토크계수",
            "VDI 2230",
            "tightening torque",
            "bolt torque",
            "preload",
            "clamp load",
            "thread friction",
            "underhead friction",
            "nut factor",
            "torque coefficient",
        ],
        "title": "마찰계수로 구하는 볼트 조임 토크와 예압 (VDI 2230, M_A = F_M·(0.16P + 0.58d₂μG + D_Km/2·μK))",
        "titleEn": "Bolt tightening torque and preload from the thread and bearing friction coefficients (VDI 2230)",
        "domain": "체결",
        "summary": "Tightening torque of a metric bolt or screw for a preload, M_A = F_M·(0.16·P + 0.58·d2·μG + D_Km/2·μK), split into the part that stretches the bolt, the thread friction and the head or nut bearing friction, with the equivalent nut factor K = M_A/(F_M·d); or the preload a given torque produces. The pitch and pitch diameter follow from the ISO coarse thread, and the mean bearing diameter D_Km = (d_w + D_Ki)/2 from the ISO 4017 or ISO 4762 head and the ISO 273 clearance hole, unless given.",
        "latex": r"M_A=F_M\left(0.16\,P+0.58\,d_2\,\mu_G+\frac{D_{Km}}{2}\,\mu_K\right),\quad D_{Km}=\frac{d_w+D_{Ki}}{2},\quad K=\frac{M_A}{F_M\,d}",
        "sourceIds": _source_ids("joint.tightening-torque-friction.v1"),
        "assumptions": [
            "Give preload for the tightening torque, or tighteningTorque for the preload it produces; the other is the output.",
            "ISO metric 60° thread. pitch defaults to the ISO 261/262 coarse pitch of nominalDiameter, and pitchDiameter to the basic d2 = d − 0.649519·P.",
            "bearingFriction μK defaults to threadFriction μG, the usual assumption when only one coefficient is known; the coefficients depend on the surface finish, coating and lubrication, so take them from tests or a table for the actual parts.",
            "D_Km = (d_w + D_Ki)/2 is the mean friction diameter of the turned head or nut. Unless effectiveBearingDiameter or the two diameters are given, d_w is the minimum bearing face diameter of a hexagon head screw (ISO 4017, product grade A to M24 and B above) or of a socket head cap screw (ISO 4762), chosen by headType (default hex-head), and D_Ki is the ISO 273 clearance hole of holeSeries (default medium). For a nut, a washer or a chamfered hole give the diameters of the actual bearing face.",
            "threadTerms vdi-rounded (default) uses the rounded VDI 2230 coefficients 0.16·P and 0.58·d2·μG; exact uses P/(2π) and d2·μG/(2·cos 30°), which they round.",
            "The relation is the mean one: the scatter of friction gives a preload scatter at a set torque (tightening factor αA), which is not included, and the bolt stress from preload and thread torque is not checked.",
        ],
        "contract": contract(),
        "inputs": {
            "preload": quantity("force", "N", required=False),
            "tighteningTorque": quantity("torque", "N·m", required=False),
            "nominalDiameter": quantity("length", "m"),
            "pitch": quantity("length", "m", required=False),
            "pitchDiameter": quantity("length", "m", required=False),
            "threadFriction": quantity("ratio", "1"),
            "bearingFriction": _copy_of("ratio", "1", "threadFriction"),
            "effectiveBearingDiameter": quantity("length", "m", required=False),
            "bearingOuterDiameter": quantity("length", "m", required=False),
            "holeDiameter": quantity("length", "m", required=False),
            "headType": _optional_choice(HEAD_TYPES, "hex-head"),
            "holeSeries": _optional_choice(HOLE_SERIES, "medium"),
            "threadTerms": _optional_choice(THREAD_TERMS, "vdi-rounded"),
        },
        "outputs": {
            "tighteningTorque": quantity("torque", "N·m"),
            "preload": quantity("force", "N"),
            "pitchTorque": quantity("torque", "N·m"),
            "threadFrictionTorque": quantity("torque", "N·m"),
            "threadTorque": quantity("torque", "N·m"),
            "bearingFrictionTorque": quantity("torque", "N·m"),
            "nutFactor": quantity("ratio", "1"),
            "pitch": quantity("length", "m"),
            "pitchDiameter": quantity("length", "m"),
            "effectiveBearingDiameter": quantity("length", "m"),
            "bearingOuterDiameter": quantity("length", "m", required=False),
            "holeDiameter": quantity("length", "m", required=False),
        },
        "calculate": _tightening_torque,
    }
)


# --- fatigue.sn-detail-category.v1 ---------------------------------------------------------

CURVES = ["single-slope", "en1993-1-9-direct", "en1993-1-9-shear", "iiw-normal"]
LOADINGS = ["variable-amplitude", "constant-amplitude"]
N_C = 2e6  # reference life of a detail category (EN 1993-1-9, IIW)


def _segments(
    curve: str, loading: str, reference: float, slope: float, n_ref: float
) -> tuple[list[tuple[float, float, float, str]], float | None, float | None]:
    """Segments (life at start, stress range at start, slope, name), the knee stress range and
    the cut-off stress range (None where the curve has none). A slope of inf is a fatigue limit
    or cut-off: no failure below its stress range."""
    if curve == "single-slope":
        return [(n_ref, reference, slope, "single slope")], None, None
    if curve == "en1993-1-9-shear":
        cutoff = reference * (N_C / 1e8) ** (1 / 5)
        return [(N_C, reference, 5.0, "m = 5 to 1e8 (shear)"), (1e8, cutoff, math.inf, "below the cut-off ΔτL")], None, cutoff  # fmt: skip
    if curve == "en1993-1-9-direct":
        knee = reference * (N_C / 5e6) ** (1 / 3)
        first = (N_C, reference, 3.0, "m = 3 to 5e6")
        if loading == "constant-amplitude":
            return [first, (5e6, knee, math.inf, "below the constant amplitude fatigue limit ΔσD")], knee, None  # fmt: skip
        cutoff = knee * (5e6 / 1e8) ** (1 / 5)
        return [first, (5e6, knee, 5.0, "m = 5 from 5e6 to 1e8"), (1e8, cutoff, math.inf, "below the cut-off ΔσL")], knee, cutoff  # fmt: skip
    knee = reference * (N_C / 1e7) ** (1 / 3)
    second = 22.0 if loading == "constant-amplitude" else 5.0
    return [(N_C, reference, 3.0, "m = 3 to 1e7"), (1e7, knee, second, f"m = {second:g} beyond the knee at 1e7")], knee, None  # fmt: skip


def _life(segments: list[tuple[float, float, float, str]], stress: float) -> tuple[float, int]:
    index = 0
    for i, (_n, s, _m, _name) in enumerate(segments):
        if i > 0 and stress <= s:
            index = i
    n0, s0, m, _name = segments[index]
    if math.isinf(m):
        return math.inf, index
    return n0 * (s0 / stress) ** m, index


def _range_at(segments: list[tuple[float, float, float, str]], life: float) -> tuple[float, int]:
    index = 0
    for i, (n, _s, _m, _name) in enumerate(segments):
        if i > 0 and life > n:
            index = i
    n0, s0, m, _name = segments[index]
    if math.isinf(m):
        return s0, index
    return s0 * (n0 / life) ** (1 / m), index


def _sn_detail(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    given = _given(inputs, "stressRange", "targetLife")
    if len(given) != 1:
        raise num.InputRangeError("Give stressRange (for the life) or targetLife (for the allowable stress range), one of them.")  # fmt: skip
    curve = read_choice(inputs, "curve", CURVES)
    loading = read_choice(inputs, "loading", LOADINGS)
    if curve != "single-slope" and _given(inputs, "slope", "referenceCycles"):
        raise num.InputRangeError(
            f"slope and referenceCycles are fixed by the {curve} curve (2·10⁶ cycles); leave them "
            "out, or use curve single-slope."
        )
    slope = 3.0 if inputs.get("slope") is None else read(inputs, "slope", "ratio")
    n_ref = N_C if inputs.get("referenceCycles") is None else read(inputs, "referenceCycles", "count")  # fmt: skip
    factor = 1.0 if inputs.get("resistanceFactor") is None else read(inputs, "resistanceFactor", "ratio")  # fmt: skip
    if factor < 1:
        raise num.InputRangeError("resistanceFactor (γMf) must be at least 1.")
    category = read(inputs, "detailCategory", "stress")
    reference = category / factor
    segments, knee, cutoff = _segments(curve, loading, reference, slope, n_ref)
    outputs: dict[str, Any] = {"referenceStressRange": out("stress", reference, "MPa")}
    steps = [step("referenceStressRange", "Δσ_C/γMf", "stress", reference, "MPa")]
    if knee is not None:
        outputs["kneeStressRange"] = out("stress", knee, "MPa")
        steps.append(step("kneeStressRange", "Δσ at the knee", "stress", knee, "MPa"))
    if cutoff is not None:
        outputs["cutoffStressRange"] = out("stress", cutoff, "MPa")
        steps.append(step("cutoffStressRange", "Δσ_L at 1e8", "stress", cutoff, "MPa"))
    if given == ["stressRange"]:
        stress = read(inputs, "stressRange", "stress")
        life, index = _life(segments, stress)
        outputs["cyclesToFailure"] = out("count", life, "1")
        n0, s0, m, name = segments[index]
        expression = "∞" if math.isinf(m) else f"N = {n0:.6g}·({s0 * 1e-6:.6g}/Δσ)^{m:g}"
        steps.append(step("cyclesToFailure", expression, "count", life, "1"))
        trace = f"Δσ = {shown('stress', stress, 'MPa')}: {name}, N = {life:.6g}"
    else:
        life = read(inputs, "targetLife", "count")
        stress, index = _range_at(segments, life)
        outputs["allowableStressRange"] = out("stress", stress, "MPa")
        n0, s0, m, name = segments[index]
        expression = f"Δσ = {s0 * 1e-6:.6g}" if math.isinf(m) else f"Δσ = {s0 * 1e-6:.6g}·({n0:.6g}/N)^(1/{m:g})"  # fmt: skip
        steps.append(step("allowableStressRange", expression, "stress", stress, "MPa"))
        trace = f"N = {life:.6g}: {name}, Δσ = {shown('stress', stress, 'MPa')}"
    outputs["segment"] = text_value(name)
    if not math.isinf(m):
        outputs["slopeUsed"] = out("ratio", m, "1")
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fatigue.sn-detail-category.v1",
        "keywords": [
            "피로",
            "피로수명",
            "수명",
            "S-N",
            "SN선도",
            "S-N 곡선",
            "응력범위",
            "상세등급",
            "용접 피로",
            "FAT",
            "피로등급",
            "허용 응력범위",
            "Eurocode",
            "EN 1993-1-9",
            "IIW",
            "fatigue",
            "fatigue life",
            "stress range",
            "detail category",
            "weld fatigue",
            "power law",
            "allowable stress range",
        ],
        "title": "상세 등급(FAT)의 S–N 선도로 구하는 피로 수명과 허용 응력범위 (N = N_ref·(Δσ_ref/Δσ)^m)",
        "titleEn": "Fatigue life or allowable stress range from an S–N line of a detail category (EN 1993-1-9, IIW)",
        "domain": "피로",
        "summary": "Fatigue life from a stress range, N = N_ref·(Δσ_ref/Δσ)^m, or the allowable stress range for a target life, on a power-law S–N line through a reference stress range (a detail category FAT or Δσ_C at 2·10⁶ cycles). Besides a single slope (m = 3 by default), the EN 1993-1-9 direct-stress curve (m = 3 to 5·10⁶, m = 5 to 10⁸, cut-off), its shear curve (m = 5 to 10⁸, cut-off) and the IIW curve (knee at 10⁷) can be chosen; the output says which segment applied.",
        "latex": r"N=N_{ref}\left(\frac{\Delta\sigma_{ref}}{\Delta\sigma}\right)^m,\quad \Delta\sigma=\Delta\sigma_{ref}\left(\frac{N_{ref}}{N}\right)^{1/m},\quad \Delta\sigma_D=\left(\tfrac{2}{5}\right)^{1/3}\Delta\sigma_C,\ \Delta\sigma_L=\left(\tfrac{5}{100}\right)^{1/5}\Delta\sigma_D",
        "sourceIds": _source_ids("fatigue.sn-detail-category.v1"),
        "assumptions": [
            "Give stressRange for the life, or targetLife for the allowable stress range; stress ranges are nominal ranges Δσ = σmax − σmin at the detail, already multiplied by any load factor γFf.",
            "detailCategory is the reference stress range at the reference life: Δσ_C (EN 1993-1-9) or FAT (IIW) at 2·10⁶ cycles. resistanceFactor γMf (default 1) divides it.",
            "curve single-slope (default) is one straight log–log line with slope (default 3, as for welded details) through detailCategory at referenceCycles (default 2·10⁶), with no fatigue limit.",
            "curve en1993-1-9-direct: m = 3 up to 5·10⁶ cycles, with ΔσD = 0.737·Δσ_C there. With loading variable-amplitude (default) it goes on at m = 5 to 10⁸ cycles and stops at the cut-off ΔσL = 0.549·ΔσD (no damage below); with constant-amplitude there is no failure below ΔσD.",
            "curve en1993-1-9-shear: m = 5 up to 10⁸ cycles and the cut-off ΔτL = 0.457·Δτ_C below that; detailCategory is then Δτ_C.",
            "curve iiw-normal: m = 3 down to the knee at 10⁷ cycles (0.585·FAT), then m = 22 for constant-amplitude or m = 5 for variable-amplitude loading, as in IIW Table {4.3}-2; no cut-off.",
            "A stress spectrum must be reduced to an equivalent constant range first, or each block's life summed with Palmgren–Miner; lives below about 10⁴ cycles are outside these curves.",
        ],
        "contract": contract(),
        "inputs": {
            "detailCategory": quantity("stress", "Pa"),
            "stressRange": quantity("stress", "Pa", required=False),
            "targetLife": quantity("count", "1", required=False),
            "curve": _optional_choice(CURVES, "single-slope"),
            "loading": _optional_choice(LOADINGS, "variable-amplitude"),
            "slope": quantity("ratio", "1", required=False),
            "referenceCycles": quantity("count", "1", required=False),
            "resistanceFactor": quantity("ratio", "1", required=False),
        },
        "outputs": {
            "cyclesToFailure": quantity(
                "count", "1", required=False, numericDomain="finiteOrInfinity"
            ),  # fmt: skip
            "allowableStressRange": quantity("stress", "Pa", required=False),
            "referenceStressRange": quantity("stress", "Pa"),
            "kneeStressRange": quantity("stress", "Pa", required=False),
            "cutoffStressRange": quantity("stress", "Pa", required=False),
            "segment": text_output(),
            "slopeUsed": quantity("ratio", "1", required=False),
        },
        "calculate": _sn_detail,
    }
)
