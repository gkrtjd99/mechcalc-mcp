"""ISO 286 limits and fits: the limit deviations of a hole and a shaft tolerance class, and the
clearance or interference of the fit, for nominal sizes up to 500 mm and grades IT5 to IT11.

The values come from the tables of ISO 286-1:1988 (IS 919-1:1993), which the standard calls
definitive. Its Annex A formulas (Table 9) reproduce most fundamental deviations only after
rounding and with departures, and leave p and s up to 50 mm open ("IT7 + 0 to 5"), so the
tables are used and the formulas serve as a cross-check in the tests."""

from __future__ import annotations

import bisect
import re
from typing import Any

from .. import numeric as num
from ..registry import register_formula
from ..values import text_value
from ..verification_tables import sources
from .design_common import contract, out, quantity, read, result, shown, step, text_output
from .helpers import primitive
from .spring_fit import GRADES, STEPS

# Main size steps up to 500 mm (ISO 286-1 Table 4), taken from the IT-grade formula.
MAIN = STEPS[1 : STEPS.index(500) + 1]  # upper limits: 3, 6, 10, ..., 500
INTERMEDIATE = [3, 6, 10, 18, 30, 50, 65, 80, 100, 120, 140, 160, 180, 200, 225, 250]
INTERMEDIATE += [280, 315, 355, 400, 450, 500]  # used for r and s (Table 2)
GRADE_NUMBERS = [int(name[2:]) for name in GRADES if int(name[2:]) <= 11]  # 5 to 11

# ISO 286-1 Table 1, standard tolerances in µm, one value per main step.
IT: dict[int, list[int]] = {
    4: [3, 4, 4, 5, 6, 7, 8, 10, 12, 14, 16, 18, 20],
    5: [4, 5, 6, 8, 9, 11, 13, 15, 18, 20, 23, 25, 27],
    6: [6, 8, 9, 11, 13, 16, 19, 22, 25, 29, 32, 36, 40],
    7: [10, 12, 15, 18, 21, 25, 30, 35, 40, 46, 52, 57, 63],
    8: [14, 18, 22, 27, 33, 39, 46, 54, 63, 72, 81, 89, 97],
    9: [25, 30, 36, 43, 52, 62, 74, 87, 100, 115, 130, 140, 155],
    10: [40, 48, 58, 70, 84, 100, 120, 140, 160, 185, 210, 230, 250],
    11: [60, 75, 90, 110, 130, 160, 190, 220, 250, 290, 320, 360, 400],
}

# ISO 286-1 Table 2, shaft fundamental deviations in µm (magnitudes). d to g are the upper
# deviation es (negative); k to p are the lower deviation ei (positive). k applies to IT4 to
# IT7; for other grades it is 0.
UPPER = {
    "d": [20, 30, 40, 50, 65, 80, 100, 120, 145, 170, 190, 210, 230],
    "e": [14, 20, 25, 32, 40, 50, 60, 72, 85, 100, 110, 125, 135],
    "f": [6, 10, 13, 16, 20, 25, 30, 36, 43, 50, 56, 62, 68],
    "g": [2, 4, 5, 6, 7, 9, 10, 12, 14, 15, 17, 18, 20],
}
LOWER = {
    "k": [0, 1, 1, 1, 2, 2, 2, 3, 3, 4, 4, 4, 5],
    "m": [2, 4, 6, 7, 8, 9, 11, 13, 15, 17, 20, 21, 23],
    "n": [4, 8, 10, 12, 15, 17, 20, 23, 27, 31, 34, 37, 40],
    "p": [6, 12, 15, 18, 22, 26, 32, 37, 43, 50, 56, 62, 68],
}
# r and s change at the intermediate steps above 50 mm.
LOWER_INTERMEDIATE = {
    "r": [10, 15, 19, 23, 28, 34, 41, 43, 51, 54, 63, 65, 68, 77, 80, 84, 94, 98, 108, 114]
    + [126, 132],
    "s": [14, 19, 23, 28, 35, 43, 53, 59, 71, 79, 92, 100, 108, 122, 130, 140, 158, 170, 190]
    + [208, 232, 252],
}

SHAFTS = ["d", "e", "f", "g", "h", "js", "k", "m", "n", "p", "r", "s"]
HOLES = [letter.upper() for letter in SHAFTS]
_CLASS = re.compile(r"^\s*(js|JS|[A-Za-z])\s*(\d{1,2})\s*$")


def _step_index(edges: list[int], mm: float) -> int:
    """Index of the step 'above lower, up to and including upper' that holds ``mm``."""
    return bisect.bisect_left(edges, mm)


def _parse(text: Any, name: str, letters: list[str], kind: str) -> tuple[str, int]:
    match = _CLASS.match(text) if isinstance(text, str) else None
    if not match:
        raise num.InputRangeError(
            f"{name} must be a tolerance class like {'H7' if kind == 'hole' else 'g6'}."
        )
    letter, grade = match.group(1), int(match.group(2))
    if letter not in letters:
        other = HOLES if kind == "shaft" else SHAFTS
        if letter in other:
            case = "lower-case" if kind == "shaft" else "capital"
            problem = f"{letter!r} is a {'hole' if kind == 'shaft' else 'shaft'} letter"
            problem += f" ({kind} letters are {case})"
        else:
            problem = f"{kind} letter {letter!r} is not covered"
        raise num.InputRangeError(f"{name}: {problem}. Covered: {', '.join(letters)}.")
    if grade not in GRADE_NUMBERS:
        raise num.InputRangeError(f"{name}: grades IT5 to IT11 are covered (got IT{grade}).")
    return letter, grade


def _it(grade: int, main: int) -> int:
    return IT[grade][main]


def _delta(grade: int, main: int) -> int:
    """Δ = ITn − IT(n−1) for the K-to-S hole rule; zero up to 3 mm (Table 3)."""
    return 0 if main == 0 else IT[grade][main] - IT[grade - 1][main]


def _shaft(letter: str, grade: int, main: int, inter: int) -> tuple[float, float, str]:
    """(es, ei, rule) in µm."""
    tol = _it(grade, main)
    if letter in UPPER:
        es = -UPPER[letter][main]
        return es, es - tol, f"es = −{UPPER[letter][main]} µm (fundamental deviation {letter})"
    if letter == "h":
        return 0, -tol, "es = 0"
    if letter == "js":
        return tol / 2, -tol / 2, f"± IT{grade}/2"
    if letter == "k":
        ei = LOWER["k"][main] if 4 <= grade <= 7 else 0
        return ei + tol, ei, f"ei = +{ei} µm (k{grade})"
    if letter in LOWER:
        ei = LOWER[letter][main]
    else:
        ei = LOWER_INTERMEDIATE[letter][inter]
    return ei + tol, ei, f"ei = +{ei} µm (fundamental deviation {letter})"


def _hole(letter: str, grade: int, main: int, inter: int, mm: float) -> tuple[float, float, str]:
    """(ES, EI, rule) in µm, by the hole rules of ISO 286-1 Table 3 and clause A.4.2."""
    tol = _it(grade, main)
    if letter.lower() in UPPER:
        ei = UPPER[letter.lower()][main]
        return ei + tol, ei, f"EI = +{ei} µm (fundamental deviation {letter})"
    if letter == "H":
        return tol, 0, "EI = 0"
    if letter == "JS":
        return tol / 2, -tol / 2, f"± IT{grade}/2"
    delta = _delta(grade, main)
    if letter == "K":
        if grade > 8 and main > 0:
            raise num.InputRangeError(
                "K above IT8 is defined only for sizes up to 3 mm (ISO 286-1 Table 3)."
            )
        k = LOWER["k"][main]
        es = -k + delta if grade <= 8 else 0
        rule = f"ES = −{k} + Δ, Δ = {delta} µm" if grade <= 8 else "ES = 0"
    elif letter == "M":
        m = LOWER["m"][main]
        if grade == 6 and MAIN[main] == 315:
            es, rule = -9, "ES = −9 µm (special case M6, 250 to 315 mm)"
        elif grade <= 8:
            es, rule = -m + delta, f"ES = −{m} + Δ, Δ = {delta} µm"
        else:
            es, rule = -m, f"ES = −{m} µm"
    elif letter == "N":
        n = LOWER["n"][main]
        if grade > 8 and mm <= 1:
            raise num.InputRangeError("N above IT8 is not used for sizes of 1 mm or less.")
        if grade <= 8:
            es, rule = -n + delta, f"ES = −{n} + Δ, Δ = {delta} µm"
        elif main == 0:
            es, rule = -n, f"ES = −{n} µm"
        else:
            es, rule = 0, "ES = 0 (N above IT8, over 3 mm)"
    else:  # P, R, S: Δ up to IT7
        value = LOWER["p"][main] if letter == "P" else LOWER_INTERMEDIATE[letter.lower()][inter]
        if grade <= 7:
            es, rule = -value + delta, f"ES = −{value} + Δ, Δ = {delta} µm"
        else:
            es, rule = -value, f"ES = −{value} µm"
    return es, es - tol, rule


def _fit_limits(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    size = read(inputs, "nominalSize", "length")
    mm = round(size * 1e3, 9)
    if mm > 500:
        raise num.InputRangeError("nominalSize must be at most 500 mm.")
    hole, hole_grade = _parse(primitive(inputs, "holeClass"), "holeClass", HOLES, "hole")
    shaft, shaft_grade = _parse(primitive(inputs, "shaftClass"), "shaftClass", SHAFTS, "shaft")
    main, inter = _step_index(MAIN, mm), _step_index(INTERMEDIATE, mm)
    ES, EI, hole_rule = _hole(hole, hole_grade, main, inter, mm)
    es, ei, shaft_rule = _shaft(shaft, shaft_grade, main, inter)
    max_clearance, min_clearance = ES - ei, EI - es
    if min_clearance >= 0:
        fit = "clearance"
    elif max_clearance <= 0:
        fit = "interference"
    else:
        fit = "transition"

    def um(value: float) -> dict[str, Any]:
        return out("length", value * 1e-6, "µm")

    outputs = {
        "holeUpperDeviation": um(ES),
        "holeLowerDeviation": um(EI),
        "shaftUpperDeviation": um(es),
        "shaftLowerDeviation": um(ei),
        "holeTolerance": um(ES - EI),
        "shaftTolerance": um(es - ei),
        "maximumClearance": um(max_clearance),
        "minimumClearance": um(min_clearance),
        "maximumInterference": um(-min_clearance),
        "minimumInterference": um(-max_clearance),
        "fitType": text_value(fit),
    }
    lower = 0 if main == 0 else MAIN[main - 1]
    hole_name, shaft_name = f"{hole}{hole_grade}", f"{shaft}{shaft_grade}"
    steps = [
        step("holeTolerance", f"IT{hole_grade}, {lower} to {MAIN[main]} mm", "length", (ES - EI) * 1e-6, "µm"),
        step("holeUpperDeviation", f"{hole_name}: {hole_rule}", "length", ES * 1e-6, "µm"),
        step("holeLowerDeviation", "EI = ES − IT", "length", EI * 1e-6, "µm"),
        step("shaftTolerance", f"IT{shaft_grade}", "length", (es - ei) * 1e-6, "µm"),
        step("shaftUpperDeviation", f"{shaft_name}: {shaft_rule}", "length", es * 1e-6, "µm"),
        step("shaftLowerDeviation", "ei = es − IT", "length", ei * 1e-6, "µm"),
        step("maximumClearance", "ES − ei", "length", max_clearance * 1e-6, "µm"),
        step("minimumClearance", "EI − es", "length", min_clearance * 1e-6, "µm"),
    ]  # fmt: skip
    trace = (
        f"Ø{shown('length', size, 'mm')} {hole_name}/{shaft_name}: hole {ES:+g}/{EI:+g} µm,"
        f" shaft {es:+g}/{ei:+g} µm, clearance {min_clearance:+g} to {max_clearance:+g} µm"
        f" ({fit} fit)"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fit.iso286-fit-limits.v1",
        "keywords": [
            "끼워맞춤",
            "공차역",
            "기초 편차",
            "치수 허용차",
            "헐거운 끼워맞춤",
            "억지 끼워맞춤",
            "중간 끼워맞춤",
            "틈새",
            "죔새",
            "구멍 기준",
            "축 기준",
            "KS B 0401",
            "ISO 286",
            "fit",
            "limits and fits",
            "fundamental deviation",
            "clearance",
            "interference",
            "H7/g6",
            "H7/p6",
        ],
        "title": "ISO 286 끼워맞춤: 구멍·축 허용차와 틈새·죔새",
        "titleEn": "ISO 286 fit: hole and shaft limit deviations, clearance and interference",
        "domain": "끼워맞춤",
        "summary": "Upper and lower limit deviations of a hole and a shaft tolerance class (such as H7 and g6) from the ISO 286-1 tables, the maximum and minimum clearance or interference of the fit, and whether it is a clearance, transition or interference fit; nominal sizes up to 500 mm, grades IT5 to IT11.",
        "latex": r"ES=EI+IT_h,\quad ei=es-IT_s,\quad C_{\max}=ES-ei,\quad C_{\min}=EI-es,\quad I=-C",
        "sourceIds": sources("fit.iso286-fit-limits.v1"),
        "assumptions": [
            "Standard tolerances and fundamental deviations are the tabulated values of ISO 286-1 (Tables 1 to 3), which the standard declares definitive; the size step runs from above its lower limit up to and including its upper limit.",
            "Holes K, M and N up to IT8 and P, R and S up to IT7 take the Δ = ITn − IT(n−1) correction of ISO 286-1 clause A.4.2, so that, for example, H7/p6 and P7/h6 give the same interference; M6 from 250 to 315 mm uses the special value ES = −9 µm.",
            "JS and js are symmetric, ±IT/2, without rounding odd values; ISO 286-1 allows rounding JS7 to JS11 down to whole micrometres.",
            "A negative clearance is an interference: maximumInterference = −minimumClearance and minimumInterference = −maximumClearance. The fit is a clearance fit when the minimum clearance is zero or more, an interference fit when the maximum clearance is zero or less, and a transition fit otherwise.",
            "Limits apply at 20 °C. Form errors, surface roughness and thermal or elastic changes are not included; for the pressure and holding torque of an interference fit use fit.interference-pressure.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "nominalSize": quantity("length", "m"),
            "holeClass": text_output(),
            "shaftClass": text_output(),
        },
        "outputs": {
            "holeUpperDeviation": quantity("length", "m"),
            "holeLowerDeviation": quantity("length", "m"),
            "shaftUpperDeviation": quantity("length", "m"),
            "shaftLowerDeviation": quantity("length", "m"),
            "holeTolerance": quantity("length", "m"),
            "shaftTolerance": quantity("length", "m"),
            "maximumClearance": quantity("length", "m"),
            "minimumClearance": quantity("length", "m"),
            "maximumInterference": quantity("length", "m"),
            "minimumInterference": quantity("length", "m"),
            "fitType": text_output(),
        },
        "calculate": _fit_limits,
    }
)
