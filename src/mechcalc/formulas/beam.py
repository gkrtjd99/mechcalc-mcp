"""Standard beam cases: reactions, bending moment, deflection and slope of a prismatic beam.

Every case is linear elastic with small deflections and a constant EI along the span. Loads are
magnitudes; results are magnitudes. A uniform load is given as its total ``W = w·L`` or per unit
length ``w``.
"""

# ruff: noqa: E741 - I is the second moment of area, as in every beam table.
from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from .. import numeric as num
from ..registry import register_formula
from .design_common import contract, keywords, out, quantity, read, result, shown, source_ids, step

ASSUMPTIONS = [
    "Prismatic beam with constant EI, linear elastic material and small deflections.",
    "Shear deformation is ignored; it matters for short, deep beams (span under about 10 times the depth).",
    "Results are magnitudes. Self-weight is not included unless you add it to the load.",
]

UNIFORM_LOAD = (
    "Give the load either as totalLoad, the whole distributed load W, or as distributedLoad, the "
    "load per unit length w (for example N/m or kN/m), but not both; W = w·L. maximumShear is "
    "also the largest support reaction."
)

Output = tuple[str, str, str, Callable[[float, float, float, float], float], str]


def _case(
    formula_id: str,
    title: str,
    title_en: str,
    summary: str,
    latex: str,
    load_name: str,
    outputs: list[Output],
    extra_assumptions: list[str],
) -> None:
    distributed = load_name == "totalLoad"

    def calculate(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
        length = read(inputs, "length", "length")
        per_length = distributed and inputs.get("distributedLoad") is not None
        if distributed and per_length == (inputs.get("totalLoad") is not None):
            raise num.InputRangeError("Give exactly one of totalLoad or distributedLoad.")
        values: dict[str, Any] = {}
        steps = []
        if per_length:
            w = read(inputs, "distributedLoad", "linearStiffness", minimum="non-negative")
            load = w * length
            values["totalLoad"] = out("force", load, "N")
            steps.append(step("totalLoad", "W = w·L", "force", load, "N"))
        else:
            load = read(inputs, load_name, "force", minimum="non-negative")
        modulus = read(inputs, "elasticModulus", "stress")
        second_moment = read(inputs, "secondMoment", "secondMoment")
        for name, kind, unit, rule, expression in outputs:
            value = rule(load, length, modulus, second_moment)
            if not num.is_finite(value):
                raise num.InputRangeError(f"{name} came out non-finite; check the inputs.")
            values[name] = out(kind, value, unit)
            steps.append(step(name, expression, kind, value, unit))
        deflection = next(o for o in outputs if o[0] == "maximumDeflection")
        trace = (
            (f"w = {shown('linearStiffness', w, 'N/m')}, " if per_length else "")
            + f"{load_name} = {shown('force', load, 'N')}, L = {shown('length', length, 'mm')}, "
            f"E = {shown('stress', modulus, 'GPa')}, I = {shown('secondMoment', second_moment, 'mm⁴')}"
            f" → δmax = {deflection[4]} = "
            f"{shown('length', values['maximumDeflection']['value'], 'mm')}"
        )
        return result(values, steps, trace)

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
            "assumptions": [*ASSUMPTIONS, *extra_assumptions],
            "contract": contract(),
            "inputs": {
                load_name: quantity("force", "N", required=not distributed),
                **(
                    {"distributedLoad": quantity("linearStiffness", "N/m", required=False)}
                    if distributed
                    else {}
                ),
                "length": quantity("length", "m"),
                "elasticModulus": quantity("stress", "Pa"),
                "secondMoment": quantity("secondMoment", "m⁴"),
            },
            "outputs": {
                **({"totalLoad": quantity("force", "N", required=False)} if distributed else {}),
                **{name: quantity(kind, _canonical(kind)) for name, kind, *_ in outputs},
            },
            "calculate": calculate,
        }
    )


def _canonical(kind: str) -> str:
    return {
        "force": "N",
        "torque": "N·m",
        "length": "m",
        "angle": "rad",
        "linearStiffness": "N/m",
    }[kind]


_case(
    "beam.simply-supported-center-load.v1",
    "단순지지보 중앙 집중하중",
    "Simply supported beam, point load at midspan",
    "Reactions, maximum moment, midspan deflection, end slope and midspan stiffness of a simply supported beam with one point load at the centre.",
    r"R=\frac{P}{2},\quad M_{\max}=\frac{PL}{4},\quad \delta_{\max}=\frac{PL^3}{48EI},\quad \theta_{\mathrm{end}}=\frac{PL^2}{16EI},\quad k=\frac{48EI}{L^3}",
    "load",
    [
        ("maximumShear", "force", "N", lambda P, L, E, I: P / 2, "P/2"),
        ("maximumBendingMoment", "torque", "N·m", lambda P, L, E, I: P * L / 4, "P·L/4"),
        (
            "maximumDeflection",
            "length",
            "mm",
            lambda P, L, E, I: P * L**3 / (48 * E * I),
            "P·L³/(48·E·I)",
        ),
        ("endSlope", "angle", "deg", lambda P, L, E, I: P * L**2 / (16 * E * I), "P·L²/(16·E·I)"),
        (
            "stiffnessAtLoad",
            "linearStiffness",
            "N/mm",
            lambda P, L, E, I: 48 * E * I / L**3,
            "48·E·I/L³",
        ),
    ],
    ["Both supports are pinned (free to rotate) and the load acts at exactly L/2."],
)

_case(
    "beam.simply-supported-uniform-load.v1",
    "단순지지보 등분포하중",
    "Simply supported beam, uniform load",
    "Reactions, maximum moment, midspan deflection and end slope of a simply supported beam under a uniform load over the whole span.",
    r"R=\frac{W}{2},\quad M_{\max}=\frac{WL}{8},\quad \delta_{\max}=\frac{5WL^3}{384EI},\quad \theta_{\mathrm{end}}=\frac{WL^2}{24EI},\quad W=wL",
    "totalLoad",
    [
        ("maximumShear", "force", "N", lambda W, L, E, I: W / 2, "W/2"),
        ("maximumBendingMoment", "torque", "N·m", lambda W, L, E, I: W * L / 8, "W·L/8"),
        (
            "maximumDeflection",
            "length",
            "mm",
            lambda W, L, E, I: 5 * W * L**3 / (384 * E * I),
            "5·W·L³/(384·E·I)",
        ),
        ("endSlope", "angle", "deg", lambda W, L, E, I: W * L**2 / (24 * E * I), "W·L²/(24·E·I)"),
    ],
    [UNIFORM_LOAD],
)

_case(
    "beam.cantilever-end-load.v1",
    "외팔보 자유단 집중하중",
    "Cantilever beam, point load at the free end",
    "Fixed-end reaction and moment, free-end deflection and slope, and tip stiffness of a cantilever with a point load at its free end.",
    r"R=P,\quad M_{\max}=PL,\quad \delta_{\max}=\frac{PL^3}{3EI},\quad \theta_{\mathrm{free}}=\frac{PL^2}{2EI},\quad k=\frac{3EI}{L^3}",
    "load",
    [
        ("maximumShear", "force", "N", lambda P, L, E, I: P, "P"),
        ("maximumBendingMoment", "torque", "N·m", lambda P, L, E, I: P * L, "P·L"),
        (
            "maximumDeflection",
            "length",
            "mm",
            lambda P, L, E, I: P * L**3 / (3 * E * I),
            "P·L³/(3·E·I)",
        ),
        ("freeEndSlope", "angle", "deg", lambda P, L, E, I: P * L**2 / (2 * E * I), "P·L²/(2·E·I)"),
        (
            "stiffnessAtLoad",
            "linearStiffness",
            "N/mm",
            lambda P, L, E, I: 3 * E * I / L**3,
            "3·E·I/L³",
        ),
    ],
    [
        "The fixed end allows no rotation or translation; a real base plate or bolted foot is more flexible, so the actual deflection is larger.",
    ],
)

_case(
    "beam.cantilever-uniform-load.v1",
    "외팔보 등분포하중",
    "Cantilever beam, uniform load",
    "Fixed-end reaction and moment, free-end deflection and slope of a cantilever under a uniform load over its whole length.",
    r"R=W,\quad M_{\max}=\frac{WL}{2},\quad \delta_{\max}=\frac{WL^3}{8EI},\quad \theta_{\mathrm{free}}=\frac{WL^2}{6EI},\quad W=wL",
    "totalLoad",
    [
        ("maximumShear", "force", "N", lambda W, L, E, I: W, "W"),
        ("maximumBendingMoment", "torque", "N·m", lambda W, L, E, I: W * L / 2, "W·L/2"),
        (
            "maximumDeflection",
            "length",
            "mm",
            lambda W, L, E, I: W * L**3 / (8 * E * I),
            "W·L³/(8·E·I)",
        ),
        ("freeEndSlope", "angle", "deg", lambda W, L, E, I: W * L**2 / (6 * E * I), "W·L²/(6·E·I)"),
    ],
    [
        UNIFORM_LOAD,
        "The fixed end allows no rotation or translation; a real base is more flexible.",
    ],
)

_case(
    "beam.fixed-fixed-center-load.v1",
    "양단고정보 중앙 집중하중",
    "Fixed-fixed beam, point load at midspan",
    "Reactions, end and centre moments, midspan deflection and midspan stiffness of a beam fixed at both ends with one point load at the centre.",
    r"R=\frac{P}{2},\quad M_{\mathrm{end}}=M_{\mathrm{center}}=\frac{PL}{8},\quad \delta_{\max}=\frac{PL^3}{192EI},\quad k=\frac{192EI}{L^3}",
    "load",
    [
        ("maximumShear", "force", "N", lambda P, L, E, I: P / 2, "P/2"),
        ("maximumBendingMoment", "torque", "N·m", lambda P, L, E, I: P * L / 8, "P·L/8"),
        ("centerMoment", "torque", "N·m", lambda P, L, E, I: P * L / 8, "P·L/8"),
        (
            "maximumDeflection",
            "length",
            "mm",
            lambda P, L, E, I: P * L**3 / (192 * E * I),
            "P·L³/(192·E·I)",
        ),
        (
            "stiffnessAtLoad",
            "linearStiffness",
            "N/mm",
            lambda P, L, E, I: 192 * E * I / L**3,
            "192·E·I/L³",
        ),
    ],
    [
        "Both ends are fully fixed against rotation. Bolted or welded ends are rarely that stiff, so treat the result as a lower bound on deflection.",
    ],
)

_case(
    "beam.fixed-fixed-uniform-load.v1",
    "양단고정보 등분포하중",
    "Fixed-fixed beam, uniform load",
    "Reactions, end and centre moments and midspan deflection of a beam fixed at both ends under a uniform load over the whole span.",
    r"R=\frac{W}{2},\quad M_{\mathrm{end}}=\frac{WL}{12},\quad M_{\mathrm{center}}=\frac{WL}{24},\quad \delta_{\max}=\frac{WL^3}{384EI},\quad W=wL",
    "totalLoad",
    [
        ("maximumShear", "force", "N", lambda W, L, E, I: W / 2, "W/2"),
        ("maximumBendingMoment", "torque", "N·m", lambda W, L, E, I: W * L / 12, "W·L/12"),
        ("centerMoment", "torque", "N·m", lambda W, L, E, I: W * L / 24, "W·L/24"),
        (
            "maximumDeflection",
            "length",
            "mm",
            lambda W, L, E, I: W * L**3 / (384 * E * I),
            "W·L³/(384·E·I)",
        ),
    ],
    [
        UNIFORM_LOAD,
        "Both ends are fully fixed against rotation; real end connections are more flexible.",
    ],
)

_case(
    "beam.fixed-guided-end-load.v1",
    "일단고정·타단안내 보 끝단 집중하중",
    "Beam fixed at one end and guided at the other, point load at the guided end",
    "Moments, sway deflection and lateral stiffness of a member fixed at one end whose other end may translate but not rotate, such as a post under a rigid crossbeam.",
    r"R=P,\quad M_{\mathrm{fixed}}=M_{\mathrm{guided}}=\frac{PL}{2},\quad \delta_{\max}=\frac{PL^3}{12EI},\quad k=\frac{12EI}{L^3}",
    "load",
    [
        ("maximumShear", "force", "N", lambda P, L, E, I: P, "P"),
        ("maximumBendingMoment", "torque", "N·m", lambda P, L, E, I: P * L / 2, "P·L/2"),
        (
            "maximumDeflection",
            "length",
            "mm",
            lambda P, L, E, I: P * L**3 / (12 * E * I),
            "P·L³/(12·E·I)",
        ),
        (
            "stiffnessAtLoad",
            "linearStiffness",
            "N/mm",
            lambda P, L, E, I: 12 * E * I / L**3,
            "12·E·I/L³",
        ),
    ],
    [
        "The guided end translates freely but cannot rotate. For a post under a crossbeam this assumes the crossbeam is rigid; a flexible crossbeam gives a value between this case and a free cantilever.",
        "For several identical posts sharing one rigid crossbeam, the lateral stiffness adds: n·12EI/L³.",
    ],
)


# --- beam.simply-supported-offset-load.v1 ------------------------------------------------


def _offset_load(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    load = read(inputs, "load", "force", minimum="non-negative")
    length = read(inputs, "length", "length")
    a = read(inputs, "loadPosition", "length")
    modulus = read(inputs, "elasticModulus", "stress")
    second_moment = read(inputs, "secondMoment", "secondMoment")
    if a >= length:
        raise num.InputRangeError("loadPosition must lie between the supports (0 < a < L).")
    b = length - a
    ei = modulus * second_moment
    left, right = load * b / length, load * a / length
    moment = load * a * b / length
    at_load = load * a**2 * b**2 / (3 * ei * length)
    # The largest deflection lies in the longer segment; measure it from that segment's support.
    long, short = (a, b) if a >= b else (b, a)
    reach = math.sqrt(long * (long + 2 * short) / 3)
    peak = load * long * short * (long + 2 * short) * math.sqrt(3 * long * (long + 2 * short))
    peak /= 27 * ei * length
    where = reach if a >= b else length - reach
    outputs = {
        "leftReaction": out("force", left, "N"),
        "rightReaction": out("force", right, "N"),
        "maximumShear": out("force", max(left, right), "N"),
        "maximumBendingMoment": out("torque", moment, "N·m"),
        "deflectionAtLoad": out("length", at_load, "mm"),
        "maximumDeflection": out("length", peak, "mm"),
        "maximumDeflectionPosition": out("length", where, "mm"),
    }
    steps = [
        step("leftReaction", "P·b/L", "force", left, "N"),
        step("rightReaction", "P·a/L", "force", right, "N"),
        step("maximumBendingMoment", "P·a·b/L", "torque", moment, "N·m"),
        step("deflectionAtLoad", "P·a²·b²/(3·E·I·L)", "length", at_load, "mm"),
        step(
            "maximumDeflection",
            "P·a·b·(a+2b)·√(3a(a+2b))/(27·E·I·L), a = longer segment",
            "length",
            peak,
            "mm",
        ),
        step(
            "maximumDeflectionPosition", "√(a(a+2b)/3) from the far support", "length", where, "mm"
        ),
    ]
    trace = (
        f"P = {shown('force', load, 'N')}, a = {shown('length', a, 'mm')}, "
        f"b = {shown('length', b, 'mm')} → Mmax = P·a·b/L = {shown('torque', moment, 'N·m')}, "
        f"δmax = {shown('length', peak, 'mm')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "beam.simply-supported-offset-load.v1",
        "keywords": keywords("beam.simply-supported-offset-load.v1"),
        "title": "단순지지보 임의 위치 집중하중",
        "titleEn": "Simply supported beam, point load at any position",
        "domain": "구조",
        "summary": "Reactions, maximum moment, deflection under the load and the largest deflection with its position for a simply supported beam with one point load anywhere along the span.",
        "latex": r"R_1=\frac{Pb}{L},\ R_2=\frac{Pa}{L},\ M_{\max}=\frac{Pab}{L},\ \delta_P=\frac{Pa^2b^2}{3EIL},\ \delta_{\max}=\frac{Pab(a+2b)\sqrt{3a(a+2b)}}{27EIL}\ (a\ge b),\ x=\sqrt{\frac{a(a+2b)}{3}}",
        "sourceIds": source_ids("beam.simply-supported-offset-load.v1"),
        "assumptions": [
            *ASSUMPTIONS,
            "loadPosition a is measured from the left support and b = L − a. The maximum-deflection formula is written for a ≥ b; when a < b the beam is mirrored, and the reported position is always measured from the left support.",
        ],
        "contract": contract(),
        "inputs": {
            "load": quantity("force", "N"),
            "length": quantity("length", "m"),
            "loadPosition": quantity("length", "m"),
            "elasticModulus": quantity("stress", "Pa"),
            "secondMoment": quantity("secondMoment", "m⁴"),
        },
        "outputs": {
            "leftReaction": quantity("force", "N"),
            "rightReaction": quantity("force", "N"),
            "maximumShear": quantity("force", "N"),
            "maximumBendingMoment": quantity("torque", "N·m"),
            "deflectionAtLoad": quantity("length", "m"),
            "maximumDeflection": quantity("length", "m"),
            "maximumDeflectionPosition": quantity("length", "m"),
        },
        "calculate": _offset_load,
    }
)
