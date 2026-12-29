"""Belt and chain drives: V-belts, flat belts, timing belts and roller chains."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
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
)
from .helpers import register_formula

ARRANGEMENTS = ["open", "crossed"]


def _whole(value: float, name: str, minimum: int = 1) -> int:
    if value != int(value) or value < minimum:
        raise num.InputRangeError(f"{name} must be a whole number of at least {minimum}.")
    return int(value)


def _pulleys(inputs: dict[str, Any]) -> tuple[float, float]:
    small = read(inputs, "smallPulleyDiameter", "length")
    large = read(inputs, "largePulleyDiameter", "length")
    if large < small:
        raise num.InputRangeError(
            "largePulleyDiameter must be at least smallPulleyDiameter; swap the two values."
        )
    return small, large


def _open_length(small: float, large: float, centre: float) -> tuple[float, float, float]:
    """Exact open-belt pitch length, and the wrap angles on the small and large pulleys."""
    phi = math.asin((large - small) / (2 * centre))
    wrap_small = math.pi - 2 * phi
    wrap_large = math.pi + 2 * phi
    length = math.sqrt(4 * centre**2 - (large - small) ** 2) + 0.5 * (
        large * wrap_large + small * wrap_small
    )
    return length, wrap_small, wrap_large


# --- belt.drive-geometry.v1 ----------------------------------------------------------------


def _drive_geometry(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    small, large = _pulleys(inputs)
    centre = read(inputs, "centreDistance", "length")
    arrangement = read_choice(inputs, "arrangement", ARRANGEMENTS)
    if centre <= (small + large) / 2:
        raise num.InputRangeError(
            "centreDistance must be greater than the sum of the pulley radii, (D + d)/2."
        )
    if arrangement == "open":
        length, wrap_small, wrap_large = _open_length(small, large, centre)
        span = math.sqrt(4 * centre**2 - (large - small) ** 2) / 2
        approx = 2 * centre + math.pi * (large + small) / 2 + (large - small) ** 2 / (4 * centre)
        wrap_expr = "π ∓ 2·asin((D − d)/2C)"
        length_expr = "√(4C² − (D − d)²) + ½(D·θD + d·θd)"
        approx_expr = "2C + π(D + d)/2 + (D − d)²/(4C)"
    else:
        phi = math.asin((large + small) / (2 * centre))
        wrap_small = wrap_large = math.pi + 2 * phi
        span = math.sqrt(4 * centre**2 - (large + small) ** 2) / 2
        length = 2 * span + 0.5 * (large + small) * wrap_small
        approx = 2 * centre + math.pi * (large + small) / 2 + (large + small) ** 2 / (4 * centre)
        wrap_expr = "π + 2·asin((D + d)/2C)"
        length_expr = "√(4C² − (D + d)²) + ½(D + d)·θ"
        approx_expr = "2C + π(D + d)/2 + (D + d)²/(4C)"
    outputs = {
        "beltPitchLength": out("length", length, "mm"),
        "beltPitchLengthApproximate": out("length", approx, "mm"),
        "smallWrapAngle": out("angle", wrap_small, "deg"),
        "largeWrapAngle": out("angle", wrap_large, "deg"),
        "freeSpanLength": out("length", span, "mm"),
    }
    steps = [
        step("smallWrapAngle", wrap_expr, "angle", wrap_small, "deg"),
        step("largeWrapAngle", wrap_expr, "angle", wrap_large, "deg"),
        step("beltPitchLength", length_expr, "length", length, "mm"),
        step("beltPitchLengthApproximate", approx_expr, "length", approx, "mm"),
        step("freeSpanLength", "one straight span between tangent points", "length", span, "mm"),
    ]
    trace = (
        f"{arrangement}: L = {shown('length', length, 'mm')}, "
        f"θd = {shown('angle', wrap_small, 'deg')}, θD = {shown('angle', wrap_large, 'deg')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "belt.drive-geometry.v1",
        "keywords": [
            "벨트 길이",
            "벨트 피치 길이",
            "감김각",
            "접촉각",
            "축간거리",
            "평행걸기",
            "십자걸기",
            "풀리",
            "belt length",
            "wrap angle",
            "contact angle",
            "open belt",
            "crossed belt",
            "pulley",
        ],
        "title": "벨트 전동 기하: 벨트 길이와 감김각",
        "titleEn": "Belt drive geometry: belt length and wrap angles",
        "domain": "동력 전달",
        "summary": "Pitch length of an open or crossed belt round two pulleys at a given centre distance, the wrap angle on each pulley and the free span length. Works for flat, V and timing belts measured on the pitch line.",
        "latex": r"\theta_{d,D}=\pi\mp2\sin^{-1}\frac{D-d}{2C},\quad L=\sqrt{4C^2-(D-d)^2}+\tfrac12(D\theta_D+d\theta_d),\quad L\approx2C+\frac{\pi(D+d)}{2}+\frac{(D-d)^2}{4C}",
        "sourceIds": source_ids("belt.drive-geometry.v1"),
        "assumptions": [
            "Diameters are pitch diameters (the belt's neutral line): for a V-belt the sheave pitch diameter, for a timing belt p·z/π, for a flat belt the pulley diameter plus the belt thickness if that matters.",
            "beltPitchLength is the exact tangent-line length; beltPitchLengthApproximate is the textbook series form, which is what most handbooks and catalogues print and differs by well under 0.1 % for usual layouts.",
            "A crossed belt has the same wrap angle on both pulleys, larger than π, and reverses the direction of rotation; it is used only with flat or round belts.",
            "Belt sag, idlers and tensioners are not included. Pick the nearest standard belt length and use belt.centre-distance-from-length.v1 to get the centre distance that goes with it.",
            "Check that the small-pulley wrap angle stays above the minimum for the belt type (about 120° for V-belts and chains); the friction capacity falls with it.",
        ],
        "contract": contract(),
        "inputs": {
            "smallPulleyDiameter": quantity("length", "m"),
            "largePulleyDiameter": quantity("length", "m"),
            "centreDistance": quantity("length", "m"),
            "arrangement": choice(
                ARRANGEMENTS, required=False, default={"kind": "literal", "value": "open"}
            ),
        },
        "outputs": {
            "beltPitchLength": quantity("length", "m"),
            "beltPitchLengthApproximate": quantity("length", "m"),
            "smallWrapAngle": quantity("angle", "rad"),
            "largeWrapAngle": quantity("angle", "rad"),
            "freeSpanLength": quantity("length", "m"),
        },
        "calculate": _drive_geometry,
    }
)


# --- belt.centre-distance-from-length.v1 ---------------------------------------------------


def _centre_from_length(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    small, large = _pulleys(inputs)
    length = read(inputs, "beltPitchLength", "length")
    lowest = (small + large) / 2
    shortest, _, _ = _open_length(small, large, lowest)
    if length <= shortest:
        raise num.InputRangeError(
            f"beltPitchLength must be longer than {shortest * 1000:.6g} mm, the length with the "
            "two pulleys touching."
        )
    y = length - math.pi * (large + small) / 2
    root = y**2 - 2 * (large - small) ** 2
    lo, hi = lowest, length / 2
    for _ in range(200):
        mid = (lo + hi) / 2
        if _open_length(small, large, mid)[0] < length:
            lo = mid
        else:
            hi = mid
    centre = (lo + hi) / 2
    _, wrap_small, _ = _open_length(small, large, centre)
    approx = (y + math.sqrt(root)) / 4 if root >= 0 else centre
    outputs = {
        "centreDistance": out("length", centre, "mm"),
        "centreDistanceApproximate": out("length", approx, "mm"),
        "smallWrapAngle": out("angle", wrap_small, "deg"),
    }
    steps = [
        step(
            "centreDistance", "solve √(4C² − (D − d)²) + ½(DθD + dθd) = L", "length", centre, "mm"
        ),
        step(
            "centreDistanceApproximate",
            "¼[Y + √(Y² − 2(D − d)²)], Y = L − π(D + d)/2",
            "length",
            approx,
            "mm",
        ),
        step("smallWrapAngle", "π − 2·asin((D − d)/2C)", "angle", wrap_small, "deg"),
    ]
    trace = f"Y = {shown('length', y, 'mm')}; C = {shown('length', centre, 'mm')}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "belt.centre-distance-from-length.v1",
        "keywords": [
            "축간거리",
            "중심거리",
            "표준 벨트 길이",
            "벨트 선정",
            "타이밍벨트 잇수",
            "center distance",
            "centre distance",
            "standard belt length",
            "belt selection",
        ],
        "title": "표준 벨트 길이에서 축간거리",
        "titleEn": "Centre distance from a chosen belt length",
        "domain": "동력 전달",
        "summary": "Centre distance of an open belt drive that fits a chosen standard belt pitch length on two given pulleys, by the exact tangent-line geometry and by the closed-form handbook approximation, with the resulting small-pulley wrap angle.",
        "latex": r"C\approx\frac14\left[Y+\sqrt{Y^2-2(D-d)^2}\right],\quad Y=L_p-\frac{\pi(D+d)}{2}",
        "sourceIds": source_ids("belt.centre-distance-from-length.v1"),
        "assumptions": [
            "Open drive only. Diameters and length are on the pitch line: for a V-belt add the section's length allowance to the inside length first (for example about 56 mm for a C section); for a timing belt the pitch length is the number of belt teeth times the pitch.",
            "centreDistance solves the exact tangent-line length; centreDistanceApproximate is the closed-form handbook inverse of the series length formula and agrees with it to a fraction of a millimetre in usual layouts.",
            "The nominal centre distance leaves no allowance for installing and tensioning: provide adjustment of roughly 1–2 % of the belt length (more for V-belts), or an idler.",
            "Use belt.drive-geometry.v1 for the forward calculation.",
        ],
        "contract": contract(),
        "inputs": {
            "beltPitchLength": quantity("length", "m"),
            "smallPulleyDiameter": quantity("length", "m"),
            "largePulleyDiameter": quantity("length", "m"),
        },
        "outputs": {
            "centreDistance": quantity("length", "m"),
            "centreDistanceApproximate": quantity("length", "m"),
            "smallWrapAngle": quantity("angle", "rad"),
        },
        "calculate": _centre_from_length,
    }
)


# --- belt.pulley-size-from-speed-ratio.v1 --------------------------------------------------


def _pulley_size(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    n1 = read(inputs, "driverSpeed", "angularSpeed")
    n2 = read(inputs, "drivenSpeed", "angularSpeed")
    given = read_optional(inputs, "driverDiameter", "length", 0.0)
    speed = read_optional(inputs, "designBeltSpeed", "speed", 0.0)
    slip = read_optional(inputs, "beltSlip", "ratio", 0.0)
    thickness = read_optional(inputs, "beltThickness", "length", 0.0)
    chosen = read_optional(inputs, "chosenDrivenDiameter", "length", 0.0)
    if given < 0 or speed < 0 or chosen < 0 or thickness < 0:
        raise num.InputRangeError(
            "driverDiameter, designBeltSpeed, chosenDrivenDiameter and beltThickness must be at "
            "least 0."
        )
    if (given > 0) == (speed > 0):
        raise num.InputRangeError(
            "Give exactly one of driverDiameter or designBeltSpeed (the other left out)."
        )
    if not 0 <= slip < 0.2:
        raise num.InputRangeError("beltSlip must be from 0 to below 0.2 (0.01–0.03 is usual).")
    driver = given if given > 0 else 2 * speed / n1 - thickness
    if driver <= 0:
        raise num.InputRangeError("The driver diameter came out zero or negative; check inputs.")
    ratio = n1 / n2
    driven = (driver + thickness) * (1 - slip) * ratio - thickness
    if driven <= 0:
        raise num.InputRangeError("The driven diameter came out zero or negative; check inputs.")
    belt_speed = n1 * (driver + thickness) / 2
    used = chosen if chosen > 0 else driven
    actual = n1 * (driver + thickness) / (used + thickness) * (1 - slip)
    error = (actual - n2) / n2
    outputs = {
        "speedRatio": out("ratio", ratio, "1"),
        "driverDiameter": out("length", driver, "mm"),
        "requiredDrivenDiameter": out("length", driven, "mm"),
        "beltSpeed": out("speed", belt_speed, "m/s"),
        "actualDrivenSpeed": out("angularSpeed", actual, "rpm"),
        "drivenSpeedError": out("ratio", error, "%"),
    }
    steps = [
        step("speedRatio", "i = n1/n2", "ratio", ratio, "1"),
        step("driverDiameter", "given, or 2v/ω1 − t", "length", driver, "mm"),
        step("requiredDrivenDiameter", "(d1 + t)(1 − s)·i − t", "length", driven, "mm"),
        step("beltSpeed", "ω1·(d1 + t)/2", "speed", belt_speed, "m/s"),
        step("actualDrivenSpeed", "n1·(d1 + t)/(d2 + t)·(1 − s)", "angularSpeed", actual, "rpm"),
        step("drivenSpeedError", "(n2,actual − n2)/n2", "ratio", error, "%"),
    ]
    trace = (
        f"i = {ratio:.6g}; d1 = {shown('length', driver, 'mm')}, "
        f"d2 = {shown('length', driven, 'mm')}, v = {shown('speed', belt_speed, 'm/s')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "belt.pulley-size-from-speed-ratio.v1",
        "keywords": [
            "풀리 선정",
            "풀리 지름",
            "속도비",
            "감속비",
            "벨트 속도",
            "미끄럼",
            "슬립",
            "pulley selection",
            "pulley size",
            "speed ratio",
            "velocity ratio",
            "belt speed",
            "slip",
        ],
        "title": "속도비에서 풀리 지름 선정",
        "titleEn": "Pulley size from speed ratio",
        "domain": "동력 전달",
        "summary": "Driven pulley diameter for a required speed ratio, from a chosen driver diameter or from a target belt speed, allowing for belt slip and thickness; with a chosen standard driven diameter it also gives the actual driven speed and its error.",
        "latex": r"\frac{n_2}{n_1}=\frac{d_1+t}{d_2+t}(1-s),\quad d_2=(d_1+t)(1-s)\frac{n_1}{n_2}-t,\quad v=\frac{\omega_1(d_1+t)}{2}",
        "sourceIds": source_ids("belt.pulley-size-from-speed-ratio.v1"),
        "assumptions": [
            "Give either driverDiameter or designBeltSpeed. Usual belt speeds: flat belts 15–25 m/s, V-belts 20–25 m/s (not above 30 m/s); then round both pulleys to stock sizes and run again with driverDiameter and chosenDrivenDiameter to see the speed error.",
            "beltSlip s is the combined slip and creep, 0 by default; 0.01–0.03 is typical for flat and V-belts. Timing belts and chains do not slip: leave it at 0.",
            "beltThickness t is for flat belts whose diameters are measured on the pulley face; leave it at 0 when the diameters are pitch diameters (V-belt and timing-belt pulleys).",
            "Check the smaller pulley against the minimum diameter for the belt section; use belt.drive-geometry.v1 next for length and wrap angle.",
        ],
        "contract": contract(),
        "inputs": {
            "driverSpeed": quantity("angularSpeed", "rad/s"),
            "drivenSpeed": quantity("angularSpeed", "rad/s"),
            "driverDiameter": optional_quantity("length", "m", 0),
            "designBeltSpeed": optional_quantity("speed", "m/s", 0),
            "beltSlip": optional_quantity("ratio", "1", 0),
            "beltThickness": optional_quantity("length", "m", 0),
            "chosenDrivenDiameter": optional_quantity("length", "m", 0),
        },
        "outputs": {
            "speedRatio": quantity("ratio", "1"),
            "driverDiameter": quantity("length", "m"),
            "requiredDrivenDiameter": quantity("length", "m"),
            "beltSpeed": quantity("speed", "m/s"),
            "actualDrivenSpeed": quantity("angularSpeed", "rad/s"),
            "drivenSpeedError": quantity("ratio", "1"),
        },
        "calculate": _pulley_size,
    }
)


# --- belt tensions: flat and V ---------------------------------------------------------------


def _tensions(inputs: dict[str, Any], v_belt: bool) -> dict[str, Any]:
    power = read(inputs, "transmittedPower", "power")
    speed = read(inputs, "beltSpeed", "speed")
    mu = read(inputs, "frictionCoefficient", "ratio")
    wrap = read(inputs, "wrapAngle", "angle")
    density = read_optional(inputs, "beltDensity", "density", 0.0)
    area = read_optional(inputs, "beltSectionArea", "area", 0.0)
    service = read_optional(inputs, "serviceFactor", "ratio", 1.0)
    count = read_optional(inputs, "beltCount", "count", 1.0) if v_belt else 1.0
    if density < 0 or area < 0:
        raise num.InputRangeError("beltDensity and beltSectionArea must be at least 0.")
    if service < 1:
        raise num.InputRangeError("serviceFactor must be at least 1.")
    if wrap > 2 * math.pi:
        raise num.InputRangeError("wrapAngle must be at most 360°.")
    belts = _whole(count, "beltCount")
    if v_belt:
        groove = read(inputs, "grooveAngle", "angle")
        if groove >= math.pi:
            raise num.InputRangeError("grooveAngle must be below 180° (34°–40° is usual).")
        effective = mu / math.sin(groove / 2)
    else:
        effective = mu
    ratio = math.exp(effective * wrap)
    pull = service * power / speed / belts
    centrifugal = density * area * speed**2
    tight = centrifugal + pull * ratio / (ratio - 1)
    slack = tight - pull
    initial = (tight + slack) / 2 - centrifugal
    a, b = tight - centrifugal, slack - centrifugal
    shaft = belts * math.sqrt(max(a * a + b * b - 2 * a * b * math.cos(wrap), 0.0))
    outputs = {
        "effectiveFrictionCoefficient": out("ratio", effective, "1"),
        "tensionRatio": out("ratio", ratio, "1"),
        "effectiveTension": out("force", pull, "N"),
        "centrifugalTension": out("force", centrifugal, "N"),
        "tightSideTension": out("force", tight, "N"),
        "slackSideTension": out("force", slack, "N"),
        "initialTension": out("force", initial, "N"),
        "shaftLoad": out("force", shaft, "N"),
    }
    steps = [
        step(
            "effectiveFrictionCoefficient",
            "μ/sin(β/2)" if v_belt else "μ",
            "ratio",
            effective,
            "1",
        ),
        step("tensionRatio", "e^(μ'θ)", "ratio", ratio, "1"),
        step("effectiveTension", "Ks·P/(v·n)", "force", pull, "N"),
        step("centrifugalTension", "ρ·A·v²", "force", centrifugal, "N"),
        step("tightSideTension", "Tc + ΔF·e^(μ'θ)/(e^(μ'θ) − 1)", "force", tight, "N"),
        step("slackSideTension", "T1 − ΔF", "force", slack, "N"),
        step("initialTension", "(T1 + T2)/2 − Tc", "force", initial, "N"),
        step(
            "shaftLoad",
            "n·√((T1−Tc)² + (T2−Tc)² − 2(T1−Tc)(T2−Tc)cos θ)",
            "force",
            shaft,
            "N",
        ),
    ]
    trace = (
        f"e^({effective:.6g}·{wrap:.6g}) = {ratio:.6g}; ΔF = {shown('force', pull, 'N')}; "
        f"T1 = {shown('force', tight, 'N')}, T2 = {shown('force', slack, 'N')}"
    )
    return result(outputs, steps, trace)


def _flat_tensions(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    return _tensions(inputs, False)


def _v_tensions(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    return _tensions(inputs, True)


TENSION_INPUTS = {
    "transmittedPower": quantity("power", "W"),
    "beltSpeed": quantity("speed", "m/s"),
    "frictionCoefficient": quantity("ratio", "1"),
    "wrapAngle": quantity("angle", "rad"),
    "beltDensity": optional_quantity("density", "kg/m³", 0),
    "beltSectionArea": optional_quantity("area", "m²", 0),
    "serviceFactor": optional_quantity("ratio", "1", 1),
}
TENSION_OUTPUTS = {
    "effectiveFrictionCoefficient": quantity("ratio", "1"),
    "tensionRatio": quantity("ratio", "1"),
    "effectiveTension": quantity("force", "N"),
    "centrifugalTension": quantity("force", "N"),
    "tightSideTension": quantity("force", "N"),
    "slackSideTension": quantity("force", "N"),
    "initialTension": quantity("force", "N"),
    "shaftLoad": quantity("force", "N"),
}
WRAP_NOTE = "wrapAngle is the governing pulley's: the one with the smaller μ·θ, normally the small pulley (from belt.drive-geometry.v1)."
CENTRIFUGAL_NOTE = "Centrifugal tension Tc = ρ·A·v² is counted only when beltDensity and beltSectionArea are given (both default 0). It adds to both spans but does not load the shafts; above about 10 m/s it matters."

register_formula(
    {
        "id": "belt.flat-belt-tensions.v1",
        "keywords": [
            "평벨트",
            "장력비",
            "긴장측 장력",
            "이완측 장력",
            "초기 장력",
            "원심 장력",
            "유효 장력",
            "축하중",
            "아이텔바인",
            "flat belt",
            "tension ratio",
            "tight side",
            "slack side",
            "initial tension",
            "centrifugal tension",
            "capstan",
            "euler-eytelwein",
        ],
        "title": "평벨트 장력 (오일러-아이텔바인 식, 원심 장력 포함)",
        "titleEn": "Flat belt tensions (Euler–Eytelwein with centrifugal tension)",
        "domain": "동력 전달",
        "summary": "Tight-side, slack-side and initial tension of a flat belt transmitting a given power at the point of slip, from the capstan (Euler–Eytelwein) relation with centrifugal tension, plus the resulting shaft load.",
        "latex": r"\frac{T_1-T_c}{T_2-T_c}=e^{\mu\theta},\quad T_1-T_2=\frac{K_sP}{v},\quad T_c=\rho Av^2,\quad T_i=\frac{T_1+T_2}{2}-T_c",
        "sourceIds": source_ids("belt.flat-belt-tensions.v1"),
        "assumptions": [
            "The tensions are the minimum ones that just carry the power without slipping; an initial tension at or above initialTension is needed, and running with more only raises both spans.",
            WRAP_NOTE,
            "Typical μ: leather on cast iron 0.3–0.4, polyamide or urethane belts 0.5–0.8; use the kinetic value for a belt that may creep.",
            CENTRIFUGAL_NOTE,
            "transmittedPower is the nominal power; serviceFactor Ks (default 1, usually 1.1–1.8 for light to heavy shock) scales it to the design power.",
            "Belt bending stress over the pulleys is not included. Compare tightSideTension with the belt's allowable tension, or size the belt with belt.flat-belt-section-from-stress.v1.",
            "shaftLoad is the vector sum of the two span tensions less Tc, using the same wrap angle; for unequal pulleys it is the load on the governing pulley's shaft.",
        ],
        "contract": contract(),
        "inputs": dict(TENSION_INPUTS),
        "outputs": dict(TENSION_OUTPUTS),
        "calculate": _flat_tensions,
    }
)

register_formula(
    {
        "id": "belt.v-belt-tensions.v1",
        "keywords": [
            "V벨트",
            "브이벨트",
            "쐐기 효과",
            "홈각",
            "상당 마찰계수",
            "장력비",
            "긴장측 장력",
            "이완측 장력",
            "초기 장력",
            "벨트 가닥수",
            "v-belt",
            "vee belt",
            "wedge",
            "groove angle",
            "sheave",
            "tension ratio",
            "number of belts",
        ],
        "title": "V벨트 장력 (쐐기 효과)",
        "titleEn": "V-belt tensions (wedge effect)",
        "domain": "동력 전달",
        "summary": "Tight-side, slack-side and initial tension per belt of a V-belt drive transmitting a given power, from the capstan relation with the groove's wedge effect (effective friction μ/sin(β/2)) and centrifugal tension, plus the shaft load of all belts together.",
        "latex": r"\frac{T_1-T_c}{T_2-T_c}=e^{\mu\theta/\sin(\beta/2)},\quad T_1-T_2=\frac{K_sP}{n\,v},\quad T_c=\rho Av^2,\quad T_i=\frac{T_1+T_2}{2}-T_c",
        "sourceIds": source_ids("belt.v-belt-tensions.v1"),
        "assumptions": [
            "grooveAngle β is the full included angle of the sheave groove (34°–40° for standard sections); the wedge raises the friction to μ/sin(β/2). Gates quotes an effective coefficient of about 0.51 for its belts, which corresponds to μ ≈ 0.18 at 40°.",
            WRAP_NOTE,
            "beltCount n shares the power equally; tensions are per belt and shaftLoad is for all belts. To find the number of belts, run with n = 1 and divide tightSideTension by the allowable tension per belt, rounding up.",
            CENTRIFUGAL_NOTE
            + " For a V-belt give the mass per length as density times section area of one belt.",
            "transmittedPower is the nominal power; serviceFactor Ks (default 1, usually 1.1–1.8) scales it to the design power. Catalogue power ratings per belt, with their wrap and length correction factors, are a separate selection step not covered here.",
            "Flexural tension peaks and belt life are not included.",
        ],
        "contract": contract(),
        "inputs": {
            **TENSION_INPUTS,
            "grooveAngle": quantity("angle", "rad"),
            "beltCount": optional_quantity("count", "1", 1),
        },
        "outputs": dict(TENSION_OUTPUTS),
        "calculate": _v_tensions,
    }
)


# --- belt.flat-belt-section-from-stress.v1 -------------------------------------------------


def _flat_section(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    power = read(inputs, "transmittedPower", "power")
    speed = read(inputs, "beltSpeed", "speed")
    mu = read(inputs, "frictionCoefficient", "ratio")
    wrap = read(inputs, "wrapAngle", "angle")
    stress = read(inputs, "allowableStress", "stress")
    thickness = read(inputs, "beltThickness", "length")
    density = read_optional(inputs, "beltDensity", "density", 0.0)
    service = read_optional(inputs, "serviceFactor", "ratio", 1.0)
    if density < 0:
        raise num.InputRangeError("beltDensity must be at least 0.")
    if service < 1:
        raise num.InputRangeError("serviceFactor must be at least 1.")
    centrifugal = density * speed**2
    if stress <= centrifugal:
        raise num.InputRangeError(
            "allowableStress must exceed the centrifugal stress ρ·v²; lower the belt speed."
        )
    ratio = math.exp(mu * wrap)
    design = service * power
    area = design / (speed * (stress - centrifugal) * (1 - 1 / ratio))
    width = area / thickness
    outputs = {
        "tensionRatio": out("ratio", ratio, "1"),
        "centrifugalStress": out("stress", centrifugal, "MPa"),
        "designPower": out("power", design, "kW"),
        "requiredSectionArea": out("area", area, "mm²"),
        "requiredWidth": out("length", width, "mm"),
        "tightSideTension": out("force", stress * area, "N"),
    }
    steps = [
        step("tensionRatio", "e^(μθ)", "ratio", ratio, "1"),
        step("centrifugalStress", "ρ·v²", "stress", centrifugal, "MPa"),
        step("designPower", "Ks·P", "power", design, "kW"),
        step("requiredSectionArea", "Pd/(v(σ − ρv²)(1 − e^(−μθ)))", "area", area, "mm²"),
        step("requiredWidth", "A/t", "length", width, "mm"),
        step("tightSideTension", "σ·A", "force", stress * area, "N"),
    ]
    trace = (
        f"A = {shown('power', design, 'W')}/({shown('speed', speed, 'm/s')}·"
        f"({shown('stress', stress, 'MPa')} − {shown('stress', centrifugal, 'MPa')})·"
        f"(1 − 1/{ratio:.6g})) = {shown('area', area, 'mm²')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "belt.flat-belt-section-from-stress.v1",
        "keywords": [
            "평벨트",
            "벨트 폭",
            "벨트 단면적",
            "벨트 두께",
            "허용 응력",
            "가죽 벨트",
            "flat belt",
            "belt width",
            "belt section",
            "allowable stress",
            "leather belt",
        ],
        "title": "허용 응력에서 평벨트 단면·폭",
        "titleEn": "Flat belt cross-section and width from allowable stress",
        "domain": "동력 전달",
        "summary": "Belt cross-section area and width a flat belt needs to transmit a design power when its tight side is loaded to the allowable stress, with centrifugal stress and the capstan tension ratio.",
        "latex": r"P_d=K_sP=b\,t\,(\sigma-\rho v^2)\left(1-e^{-\mu\theta}\right)v,\quad b=\frac{A}{t}",
        "sourceIds": source_ids("belt.flat-belt-section-from-stress.v1"),
        "assumptions": [
            "allowableStress is the design tensile stress of the belt, already reduced for speed and for a wrap angle under 180° as the belt maker or handbook directs (leather is commonly taken as about 2 MPa).",
            WRAP_NOTE,
            "beltDensity defaults to 0, which ignores centrifugal stress; leather is about 1000 kg/m³. Above about 10 m/s it should be given.",
            "Pick the next standard width and thickness above the result; then belt.flat-belt-tensions.v1 gives the tensions and shaft load for the chosen belt.",
            "Bending stress over the pulley and joint efficiency are not included; a joined belt is weaker than the solid belt.",
        ],
        "contract": contract(),
        "inputs": {
            "transmittedPower": quantity("power", "W"),
            "beltSpeed": quantity("speed", "m/s"),
            "frictionCoefficient": quantity("ratio", "1"),
            "wrapAngle": quantity("angle", "rad"),
            "allowableStress": quantity("stress", "Pa"),
            "beltThickness": quantity("length", "m"),
            "beltDensity": optional_quantity("density", "kg/m³", 0),
            "serviceFactor": optional_quantity("ratio", "1", 1),
        },
        "outputs": {
            "tensionRatio": quantity("ratio", "1"),
            "centrifugalStress": quantity("stress", "Pa"),
            "designPower": quantity("power", "W"),
            "requiredSectionArea": quantity("area", "m²"),
            "requiredWidth": quantity("length", "m"),
            "tightSideTension": quantity("force", "N"),
        },
        "calculate": _flat_section,
    }
)


# --- belt.timing-belt-geometry.v1 ----------------------------------------------------------


def _timing_geometry(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    pitch = read(inputs, "beltPitch", "length")
    z1 = _whole(read(inputs, "smallPulleyTeeth", "count"), "smallPulleyTeeth", 6)
    d1 = pitch * z1 / math.pi
    outputs = {"smallPitchDiameter": out("length", d1, "mm")}
    steps = [step("smallPitchDiameter", "p·z1/π", "length", d1, "mm")]
    trace = f"d1 = {shown('length', d1, 'mm')}"
    if inputs.get("angularSpeed") is not None:
        speed = abs(read(inputs, "angularSpeed", "angularSpeed", minimum="any")) * d1 / 2
        outputs["beltSpeed"] = out("speed", speed, "m/s")
        steps.append(step("beltSpeed", "v = ω·d1/2", "speed", speed, "m/s"))
        trace += f", v = {shown('speed', speed, 'm/s')}"
    if inputs.get("largePulleyTeeth") is None:
        if inputs.get("centreDistance") is not None:
            raise num.InputRangeError("centreDistance needs largePulleyTeeth.")
        return result(outputs, steps, trace)
    z2 = _whole(read(inputs, "largePulleyTeeth", "count"), "largePulleyTeeth", 6)
    if z2 < z1:
        raise num.InputRangeError("largePulleyTeeth must be at least smallPulleyTeeth.")
    d2 = pitch * z2 / math.pi
    outputs["largePitchDiameter"] = out("length", d2, "mm")
    outputs["speedRatio"] = out("ratio", z2 / z1, "1")
    steps.append(step("largePitchDiameter", "p·z2/π", "length", d2, "mm"))
    trace += f", d2 = {shown('length', d2, 'mm')}"
    if inputs.get("centreDistance") is None:
        return result(outputs, steps, trace)
    centre = read(inputs, "centreDistance", "length")
    if centre <= (d1 + d2) / 2:
        raise num.InputRangeError(
            "centreDistance must be greater than the sum of the pitch radii, (d1 + d2)/2."
        )
    teeth = 2 * centre / pitch + (z1 + z2) / 2 + pitch / (4 * centre) * ((z2 - z1) / math.pi) ** 2
    length, wrap_small, _ = _open_length(d1, d2, centre)
    mesh = z1 * (0.5 - (d2 - d1) / (2 * math.pi * centre))
    outputs.update(
        {
            "beltTeeth": out("count", teeth, "1"),
            "beltPitchLength": out("length", length, "mm"),
            "smallWrapAngle": out("angle", wrap_small, "deg"),
            "teethInMesh": out("count", mesh, "1"),
        }
    )
    steps += [
        step("beltTeeth", "2C/p + (z1 + z2)/2 + (p/4C)((z2 − z1)/π)²", "count", teeth, "1"),
        step("beltPitchLength", "exact tangent-line length at C", "length", length, "mm"),
        step("smallWrapAngle", "π − 2·asin((d2 − d1)/2C)", "angle", wrap_small, "deg"),
        step("teethInMesh", "z1·(0.5 − (d2 − d1)/(2πC))", "count", mesh, "1"),
    ]
    trace += f"; zb = {teeth:.6g}; zm = {mesh:.6g}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "belt.timing-belt-geometry.v1",
        "keywords": [
            "타이밍벨트",
            "동기 벨트",
            "치형 벨트",
            "벨트 잇수",
            "피치원 지름",
            "물림 잇수",
            "맞물림 잇수",
            "풀리 잇수",
            "timing belt",
            "synchronous belt",
            "toothed belt",
            "belt teeth",
            "teeth in mesh",
            "pitch diameter",
            "belt speed",
            "벨트 속도",
            "HTD",
            "GT2",
            "AT5",
            "T5",
        ],
        "title": "타이밍벨트 기하: 피치원 지름·벨트 잇수·물림 잇수",
        "titleEn": "Timing belt geometry: pitch diameters, belt teeth and teeth in mesh",
        "domain": "동력 전달",
        "summary": "Pitch diameters of two timing-belt pulleys from tooth count and pitch, the number of belt teeth needed at a given centre distance, the exact pitch length, and the teeth in mesh on the small pulley (Gates sizing method).",
        "latex": r"d=\frac{p\,z}{\pi},\quad z_b\approx\frac{2C}{p}+\frac{z_1+z_2}{2}+\frac{p}{4C}\left(\frac{z_2-z_1}{\pi}\right)^2,\quad z_m\approx z_1\left(0.5-\frac{d_2-d_1}{2\pi C}\right)",
        "sourceIds": source_ids("belt.timing-belt-geometry.v1"),
        "assumptions": [
            "Belt pitch p as named by the profile (for example 2 mm for GT2, 5 mm for AT5/T5/HTD 5M, 0.5 in for H); pulley tooth counts are whole numbers.",
            "beltTeeth is the preliminary count at the given centre distance: choose a stock whole number of belt teeth near it, then get the matching centre distance from belt.centre-distance-from-length.v1 with pitch length zb·p.",
            "teethInMesh is the real-valued arc count; round down to whole teeth. Gates reduces the belt rating when fewer than 6 teeth are in mesh; belt.tooth-engagement.v1 checks a minimum.",
            "Pulley pitch radius, load torque and axis kinematics for a belt-driven linear axis are in belt.pulley-drive.v2; belt tension, tooth shear and stiffness are not covered here.",
            "largePulleyTeeth and centreDistance are optional: with the small pulley alone only its pitch diameter (and belt speed, if angularSpeed of the small pulley is given) is returned; the belt length and mesh results need both.",
        ],
        "contract": contract(),
        "inputs": {
            "beltPitch": quantity("length", "m"),
            "smallPulleyTeeth": quantity("count", "1"),
            "largePulleyTeeth": quantity("count", "1", required=False),
            "centreDistance": quantity("length", "m", required=False),
            "angularSpeed": quantity("angularSpeed", "rad/s", required=False),
        },
        "outputs": {
            "smallPitchDiameter": quantity("length", "m"),
            "beltSpeed": quantity("speed", "m/s", required=False),
            "largePitchDiameter": quantity("length", "m", required=False),
            "speedRatio": quantity("ratio", "1", required=False),
            "beltTeeth": quantity("count", "1", required=False),
            "beltPitchLength": quantity("length", "m", required=False),
            "smallWrapAngle": quantity("angle", "rad", required=False),
            "teethInMesh": quantity("count", "1", required=False),
        },
        "calculate": _timing_geometry,
    }
)


# --- roller chains ---------------------------------------------------------------------------


def _sprockets(inputs: dict[str, Any]) -> tuple[float, int, int]:
    pitch = read(inputs, "chainPitch", "length")
    t1 = _whole(read(inputs, "smallSprocketTeeth", "count"), "smallSprocketTeeth", 6)
    t2 = _whole(read(inputs, "largeSprocketTeeth", "count"), "largeSprocketTeeth", 6)
    if t2 < t1:
        raise num.InputRangeError("largeSprocketTeeth must be at least smallSprocketTeeth.")
    return pitch, t1, t2


def _pitch_diameter(pitch: float, teeth: int) -> float:
    return pitch / math.sin(math.pi / teeth)


def _chain_geometry(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    pitch = read(inputs, "chainPitch", "length")
    t1 = _whole(read(inputs, "smallSprocketTeeth", "count"), "smallSprocketTeeth", 6)
    n1 = (
        read(inputs, "smallSprocketSpeed", "angularSpeed", minimum="non-negative")
        if inputs.get("smallSprocketSpeed") is not None
        else None
    )
    has_large = "largeSprocketTeeth" in inputs
    if "centreDistance" in inputs and not has_large:
        raise num.InputRangeError("centreDistance needs largeSprocketTeeth for the chain length.")
    d1 = _pitch_diameter(pitch, t1)
    variation = 1 - math.cos(math.pi / t1)
    outputs = {"smallPitchDiameter": out("length", d1, "mm")}
    steps = [step("smallPitchDiameter", "p/sin(180°/T1)", "length", d1, "mm")]
    trace = f"d1 = {shown('length', d1, 'mm')}"
    if has_large:
        _, _, t2 = _sprockets(inputs)
        d2 = _pitch_diameter(pitch, t2)
        outputs["largePitchDiameter"] = out("length", d2, "mm")
        steps.append(step("largePitchDiameter", "p/sin(180°/T2)", "length", d2, "mm"))
        trace += f", d2 = {shown('length', d2, 'mm')}"
        if "centreDistance" in inputs:
            centre = read(inputs, "centreDistance", "length")
            if centre <= (d1 + d2) / 2:
                raise num.InputRangeError(
                    "centreDistance must be greater than the sum of the pitch radii, (d1 + d2)/2."
                )
            links = (
                (t1 + t2) / 2
                + 2 * centre / pitch
                + ((t2 - t1) / (2 * math.pi)) ** 2 * pitch / centre
            )
            even = max(2 * round(links / 2), 2)
            outputs["chainLinks"] = out("count", links, "1")
            outputs["chainLinksEven"] = out("count", even, "1")
            outputs["chainLength"] = out("length", even * pitch, "mm")
            steps += [
                step("chainLinks", "(T1 + T2)/2 + 2x/p + ((T2 − T1)/2π)²·p/x", "count", links, "1"),
                step("chainLinksEven", "nearest even number of links", "count", even, "1"),
                step("chainLength", "K·p", "length", even * pitch, "mm"),
            ]
            trace += f"; K = {links:.6g} → {even}"
            # Both even counts around K, each with the centre distance it gives.
            shorter = 2 * math.floor(links / 2 + 1e-9)
            for label, count in (("Shorter", shorter), ("Longer", shorter + 2)):
                centre_k = _centre_for_links(pitch, t1, t2, count)
                if count < 2 or centre_k is None:
                    continue
                outputs[f"chainLinksEven{label}"] = out("count", count, "1")
                outputs[f"centreDistance{label}"] = out("length", centre_k, "mm")
                steps.append(
                    step(f"centreDistance{label}", f"x for K = {count}", "length", centre_k, "mm")
                )
                trace += f"; K = {count}: x = {shown('length', centre_k, 'mm')}"
        outputs["speedRatio"] = out("ratio", t2 / t1, "1")
        if n1 is not None:
            outputs["largeSprocketSpeed"] = out("angularSpeed", n1 * t1 / t2, "rpm")
    if n1 is not None:
        mean_speed = t1 * pitch * n1 / (2 * math.pi)
        peak_speed = n1 * d1 / 2
        outputs["chainMeanSpeed"] = out("speed", mean_speed, "m/s")
        outputs["pitchLineSpeedMaximum"] = out("speed", peak_speed, "m/s")
        steps += [
            step("chainMeanSpeed", "T1·p·n1", "speed", mean_speed, "m/s"),
            step("pitchLineSpeedMaximum", "π·d1·n1", "speed", peak_speed, "m/s"),
        ]
        trace += f"; v = {shown('speed', mean_speed, 'm/s')}"
    outputs["chordalSpeedVariation"] = out("ratio", variation, "%")
    steps.append(step("chordalSpeedVariation", "1 − cos(180°/T1)", "ratio", variation, "%"))
    return result(outputs, steps, trace)


def _centre_for_links(pitch: float, t1: int, t2: int, links: float) -> float | None:
    """Tight-chain centre distance for ``links`` links, None when they cannot wrap both
    sprockets without overlap."""
    a = links - (t1 + t2) / 2
    root = a * a - 8 * ((t2 - t1) / (2 * math.pi)) ** 2
    if a <= 0 or root < 0:
        return None
    centre = pitch / 4 * (a + math.sqrt(root))
    if centre <= (_pitch_diameter(pitch, t1) + _pitch_diameter(pitch, t2)) / 2:
        return None
    return centre


register_formula(
    {
        "id": "chain.drive-geometry.v1",
        "keywords": [
            "롤러 체인",
            "체인",
            "스프로킷",
            "피치원 지름",
            "링크 수",
            "체인 길이",
            "체인 속도",
            "다각형 효과",
            "속도 변동",
            "roller chain",
            "sprocket",
            "pitch diameter",
            "chain links",
            "chain length",
            "chain speed",
            "polygonal effect",
            "chordal action",
        ],
        "title": "롤러 체인 전동 기하: 스프로킷 피치원·링크 수·체인 속도",
        "titleEn": "Roller chain drive geometry: sprocket pitch diameters, links and chain speed",
        "domain": "동력 전달",
        "summary": "Sprocket pitch diameters from chain pitch and tooth counts, the number of links (and nearest even count) for a centre distance, chain length, speed ratio, mean chain speed and the chordal (polygonal) speed variation on the small sprocket.",
        "latex": r"d=\frac{p}{\sin(180^\circ/T)},\quad K=\frac{T_1+T_2}{2}+\frac{2x}{p}+\left(\frac{T_2-T_1}{2\pi}\right)^2\frac{p}{x},\quad v=T_1\,p\,n_1,\quad \frac{v_{\max}-v_{\min}}{v_{\max}}=1-\cos\frac{180^\circ}{T_1}",
        "sourceIds": source_ids("chain.drive-geometry.v1"),
        "assumptions": [
            "chainPitch is the chain's nominal pitch (for example 12.7 mm for ANSI 40 / ISO 08B, 19.05 mm for 60 / 12B); tooth counts are whole numbers. Use at least 17 teeth on the small sprocket at moderate speed and 21 or more at high speed.",
            "chainLinksEven rounds K to the nearest even number so no offset link is needed; get the exact centre distance for it with chain.centre-distance-from-links.v1, then shorten by about 2–5 mm or allow adjustment for sag.",
            "chainMeanSpeed T1·p·n1 is the average chain speed; pitchLineSpeedMaximum π·d1·n1 is the peak during each tooth engagement. Use the mean speed for the chain pull in chain.working-load-safety.v1.",
            "chordalSpeedVariation is the drop from the peak speed relative to the peak, (vmax − vmin)/vmax, on the small sprocket; about 4 % at 11 teeth and under 1 % above 25 teeth.",
            "smallSprocketSpeed is optional: without it the speeds (chainMeanSpeed, pitchLineSpeedMaximum, largeSprocketSpeed) are left out. A centre distance of 30–50 pitches is usual.",
            "Besides the nearest even count, the even link counts just below and just above K are given (chainLinksEvenShorter, chainLinksEvenLonger) with the tight-chain centre distance each gives, as in chain.centre-distance-from-links.v1, so the centre can be moved to the one that suits; a count that cannot wrap both sprockets is left out.",
            "largeSprocketTeeth and centreDistance are optional: the small sprocket and the chain speeds need neither, the ratio and large sprocket need largeSprocketTeeth, and the links and chain length need both.",
        ],
        "contract": contract(),
        "inputs": {
            "chainPitch": quantity("length", "m"),
            "smallSprocketTeeth": quantity("count", "1"),
            "largeSprocketTeeth": quantity("count", "1", required=False),
            "centreDistance": quantity("length", "m", required=False),
            "smallSprocketSpeed": quantity("angularSpeed", "rad/s", required=False),
        },
        "outputs": {
            "smallPitchDiameter": quantity("length", "m"),
            "largePitchDiameter": quantity("length", "m", required=False),
            "chainLinks": quantity("count", "1", required=False),
            "chainLinksEven": quantity("count", "1", required=False),
            "chainLength": quantity("length", "m", required=False),
            "chainLinksEvenShorter": quantity("count", "1", required=False),
            "centreDistanceShorter": quantity("length", "m", required=False),
            "chainLinksEvenLonger": quantity("count", "1", required=False),
            "centreDistanceLonger": quantity("length", "m", required=False),
            "speedRatio": quantity("ratio", "1", required=False),
            "largeSprocketSpeed": quantity("angularSpeed", "rad/s", required=False),
            "chainMeanSpeed": quantity("speed", "m/s", required=False),
            "pitchLineSpeedMaximum": quantity("speed", "m/s", required=False),
            "chordalSpeedVariation": quantity("ratio", "1"),
        },
        "calculate": _chain_geometry,
    }
)


def _chain_centre(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    pitch, t1, t2 = _sprockets(inputs)
    links = _whole(read(inputs, "chainLinks", "count"), "chainLinks", 2)
    a = links - (t1 + t2) / 2
    root = a * a - 8 * ((t2 - t1) / (2 * math.pi)) ** 2
    if a <= 0 or root < 0:
        raise num.InputRangeError("chainLinks is too few to wrap both sprockets; increase it.")
    centre = pitch / 4 * (a + math.sqrt(root))
    d1, d2 = _pitch_diameter(pitch, t1), _pitch_diameter(pitch, t2)
    if centre <= (d1 + d2) / 2:
        raise num.InputRangeError(
            "chainLinks is too few: the sprockets would overlap at that centre distance."
        )
    wrap = math.pi - 2 * math.asin((d2 - d1) / (2 * centre))
    outputs = {
        "centreDistance": out("length", centre, "mm"),
        "centreDistanceInPitches": out("ratio", centre / pitch, "1"),
        "chainLength": out("length", links * pitch, "mm"),
        "smallWrapAngle": out("angle", wrap, "deg"),
    }
    steps = [
        step(
            "centreDistance",
            "p/4·[(K − (T1+T2)/2) + √((K − (T1+T2)/2)² − 8((T2 − T1)/2π)²)]",
            "length",
            centre,
            "mm",
        ),
        step("centreDistanceInPitches", "x/p", "ratio", centre / pitch, "1"),
        step("chainLength", "K·p", "length", links * pitch, "mm"),
        step("smallWrapAngle", "π − 2·asin((d2 − d1)/2x)", "angle", wrap, "deg"),
    ]
    trace = f"x = {shown('length', centre, 'mm')} for K = {links}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "chain.centre-distance-from-links.v1",
        "keywords": [
            "롤러 체인",
            "체인",
            "축간거리",
            "중심거리",
            "링크 수",
            "짝수 링크",
            "roller chain",
            "center distance",
            "centre distance",
            "number of links",
            "even links",
        ],
        "title": "체인 링크 수에서 축간거리",
        "titleEn": "Chain centre distance from the number of links",
        "domain": "동력 전달",
        "summary": "Theoretical centre distance of a roller chain drive for a chosen whole number of links on two sprockets, with the chain length and the wrap angle on the small sprocket.",
        "latex": r"x=\frac p4\left[K-\frac{T_1+T_2}{2}+\sqrt{\left(K-\frac{T_1+T_2}{2}\right)^2-8\left(\frac{T_2-T_1}{2\pi}\right)^2}\right]",
        "sourceIds": source_ids("chain.centre-distance-from-links.v1"),
        "assumptions": [
            "chainLinks K should be even; an odd count needs an offset (cranked) link, which weakens the chain.",
            "The result is the tight-chain distance. Reduce it by about 2–5 mm for sag, or make the centre adjustable; 30–50 pitches is the usual range.",
            "Keep the small-sprocket wrap angle at 120° or more. Use chain.drive-geometry.v1 for the forward calculation.",
        ],
        "contract": contract(),
        "inputs": {
            "chainPitch": quantity("length", "m"),
            "smallSprocketTeeth": quantity("count", "1"),
            "largeSprocketTeeth": quantity("count", "1"),
            "chainLinks": quantity("count", "1"),
        },
        "outputs": {
            "centreDistance": quantity("length", "m"),
            "centreDistanceInPitches": quantity("ratio", "1"),
            "chainLength": quantity("length", "m"),
            "smallWrapAngle": quantity("angle", "rad"),
        },
        "calculate": _chain_centre,
    }
)


def _chain_load(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    power = read(inputs, "transmittedPower", "power")
    speed = read(inputs, "chainSpeed", "speed")
    # Without the rated load the chain pull is the answer; only the safety factor needs it.
    rated = read(inputs, "ratedLoad", "force") if inputs.get("ratedLoad") is not None else None
    service = read_optional(inputs, "serviceFactor", "ratio", 1.0)
    if service <= 0:
        raise num.InputRangeError("serviceFactor must be greater than 0.")
    pull = power / speed
    design = service * pull
    outputs = {
        "chainPull": out("force", pull, "N"),
        "designChainPull": out("force", design, "N"),
    }
    steps = [
        step("chainPull", "P/v", "force", pull, "N"),
        step("designChainPull", "Ks·P/v", "force", design, "N"),
    ]
    trace = (
        f"W = {shown('power', power, 'kW')}/{shown('speed', speed, 'm/s')} = "
        f"{shown('force', pull, 'N')}"
    )
    if rated is not None:
        factor = rated / design
        outputs["safetyFactor"] = out("ratio", factor, "1")
        steps.append(step("safetyFactor", "W_rated/(Ks·P/v)", "ratio", factor, "1"))
        trace += f"; n = {factor:.6g}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "chain.working-load-safety.v1",
        "keywords": [
            "롤러 체인",
            "체인 장력",
            "체인 하중",
            "파단 하중",
            "안전율",
            "사용 계수",
            "roller chain",
            "chain pull",
            "chain tension",
            "breaking load",
            "working load",
            "safety factor",
            "service factor",
        ],
        "title": "체인 작용 하중과 안전율",
        "titleEn": "Chain working load and safety factor",
        "domain": "동력 전달",
        "summary": "Chain pull from transmitted power and chain speed, scaled by a service factor, and the safety factor against a given rated (breaking or allowable) load of the chain.",
        "latex": r"W=\frac{P}{v},\quad W_d=K_s\frac{P}{v},\quad n=\frac{W_B}{W_d}",
        "sourceIds": source_ids("chain.working-load-safety.v1"),
        "assumptions": [
            "chainSpeed is the mean chain speed T1·p·n1 from chain.drive-geometry.v1.",
            "ratedLoad is the chain's catalogue rating for the whole chain (minimum breaking load, or an allowable working load): for multi-strand chain use the maker's multi-strand value, which is less than the single-strand value times the strand count.",
            "serviceFactor Ks (default 1) covers load shock, lubrication and daily running time; Khurmi gives it as the product of a load, a lubrication and a rating factor (each 0.8–1.5), so about 0.8–3.4 overall.",
            "Khurmi's minimum safety factor against breaking load for bush roller chain rises with sprocket speed and pitch, from about 7 at 50 rpm to 11–20 at 1000–2000 rpm; that table is meant for the factor with serviceFactor 1, as in the source's example. Centrifugal chain tension, wear life and the catalogue power rating per strand are not included.",
            "ratedLoad is optional: without it chainPull and designChainPull are given, and safetyFactor, which needs the rated load, is left out.",
        ],
        "contract": contract(),
        "inputs": {
            "transmittedPower": quantity("power", "W"),
            "chainSpeed": quantity("speed", "m/s"),
            "ratedLoad": quantity("force", "N", required=False),
            "serviceFactor": optional_quantity("ratio", "1", 1),
        },
        "outputs": {
            "chainPull": quantity("force", "N"),
            "designChainPull": quantity("force", "N"),
            "safetyFactor": quantity("ratio", "1", required=False),
        },
        "calculate": _chain_load,
    }
)
