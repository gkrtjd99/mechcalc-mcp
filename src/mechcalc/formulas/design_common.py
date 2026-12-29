"""Shared pieces for the machine-design formulas: beams, sections, columns, shafts, fatigue."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..units import format_number, from_canonical
from ..verification_design import sources
from .helpers import positive, primitive, q, qv

CONTRACT = {
    "schemaVersion": "fa.calc.graph-port-contract.v1",
    "status": "complete",
    "inputGroups": [],
}


# Search words per formula, Korean and English, beyond those already in its title and summary.
KEYWORDS: dict[str, list[str]] = {
    "beam.simply-supported-center-load.v1": ["보", "처짐", "휨", "단순보", "deflection", "beam"],
    "beam.simply-supported-uniform-load.v1": [
        "보",
        "처짐",
        "휨",
        "단순보",
        "분포하중",
        "자중",
        "deflection",
        "beam",
    ],
    "beam.simply-supported-offset-load.v1": [
        "보",
        "처짐",
        "휨",
        "단순보",
        "편심",
        "deflection",
        "beam",
    ],
    "beam.cantilever-end-load.v1": [
        "외팔보",
        "캔틸레버",
        "처짐",
        "휨",
        "기둥",
        "흔들림",
        "강성",
        "deflection",
        "stiffness",
        "post",
    ],
    "beam.cantilever-uniform-load.v1": [
        "외팔보",
        "캔틸레버",
        "처짐",
        "휨",
        "분포하중",
        "deflection",
    ],
    "beam.fixed-fixed-center-load.v1": ["양단고정", "고정보", "처짐", "휨", "deflection", "beam"],
    "beam.fixed-fixed-uniform-load.v1": [
        "양단고정",
        "고정보",
        "처짐",
        "휨",
        "분포하중",
        "deflection",
        "beam",
    ],
    "beam.fixed-guided-end-load.v1": [
        "문형",
        "포털",
        "프레임",
        "기둥",
        "흔들림",
        "강성",
        "처짐",
        "gantry",
        "portal",
        "frame",
        "sway",
        "stiffness",
    ],
    "section.rectangle.v1": [
        "단면",
        "단면2차모멘트",
        "단면계수",
        "관성모멘트",
        "직사각형",
        "판재",
        "section",
        "inertia",
        "modulus",
    ],
    "section.rectangular-tube.v1": [
        "각관",
        "사각관",
        "각파이프",
        "단면",
        "단면2차모멘트",
        "단면계수",
        "관성모멘트",
        "tube",
        "hss",
        "section",
        "inertia",
    ],
    "section.solid-round.v1": [
        "환봉",
        "원형",
        "단면",
        "단면2차모멘트",
        "극관성모멘트",
        "단면계수",
        "축",
        "round",
        "bar",
        "section",
        "inertia",
    ],
    "section.hollow-round.v1": [
        "파이프",
        "원형관",
        "중공축",
        "단면",
        "단면2차모멘트",
        "극관성모멘트",
        "pipe",
        "tube",
        "section",
        "inertia",
    ],
    "column.euler-critical-load.v1": [
        "좌굴",
        "좌굴하중",
        "하중",
        "기둥",
        "오일러",
        "압축",
        "buckling",
        "column",
        "strut",
    ],
    "column.critical-load.v1": [
        "좌굴",
        "좌굴하중",
        "하중",
        "기둥",
        "존슨",
        "오일러",
        "세장비",
        "압축",
        "buckling",
        "column",
        "slenderness",
    ],
    "shaft.torsional-stress.v1": ["축", "비틀림", "전단응력", "토크", "shaft", "torsion", "shear"],
    "shaft.angle-of-twist.v1": [
        "축",
        "비틀림각",
        "비틀림강성",
        "shaft",
        "twist",
        "torsion",
        "stiffness",
    ],
    "shaft.combined-stress.v1": [
        "축",
        "조합응력",
        "등가응력",
        "폰미세스",
        "굽힘",
        "비틀림",
        "안전율",
        "shaft",
        "von",
        "mises",
        "stress",
    ],
    "shaft.static-minimum-diameter.v1": [
        "축",
        "축지름",
        "축경",
        "최소지름",
        "설계",
        "shaft",
        "diameter",
        "sizing",
    ],
    "shaft.fatigue-minimum-diameter.v1": [
        "축",
        "축지름",
        "축경",
        "피로",
        "회전축",
        "굿맨",
        "shaft",
        "diameter",
        "fatigue",
        "goodman",
    ],
    "fatigue.endurance-limit.v1": [
        "피로",
        "피로한도",
        "내구한도",
        "표면계수",
        "치수계수",
        "신뢰도",
        "fatigue",
        "endurance",
        "marin",
    ],
    "fatigue.stress-concentration.v1": [
        "피로",
        "응력집중",
        "노치",
        "노치민감도",
        "fatigue",
        "notch",
        "concentration",
    ],
    "fatigue.mean-stress-safety.v1": [
        "피로",
        "평균응력",
        "안전율",
        "굿맨",
        "조더버그",
        "거버",
        "fatigue",
        "goodman",
        "soderberg",
        "gerber",
    ],
    "fatigue.sn-cycles-to-failure.v1": [
        "피로",
        "수명",
        "사이클",
        "S-N",
        "SN선도",
        "fatigue",
        "life",
        "cycles",
        "basquin",
    ],
    "fatigue.sn-strength-at-life.v1": [
        "피로",
        "피로강도",
        "수명",
        "S-N",
        "SN선도",
        "fatigue",
        "strength",
        "basquin",
    ],
    "vibration.step-force-response.v1": [
        "진동",
        "흔들림",
        "관성",
        "급가속",
        "충격",
        "동적",
        "vibration",
        "shake",
        "dynamic",
        "inertia",
    ],
    "vibration.residual-after-pulse.v1": [
        "진동",
        "잔류진동",
        "흔들림",
        "관성",
        "가감속",
        "정지",
        "vibration",
        "residual",
        "shake",
        "settling",
    ],
    "brace.diagonal-lateral-stiffness.v1": [
        "브레이스",
        "가새",
        "보강",
        "대각재",
        "흔들림",
        "강성",
        "프레임",
        "brace",
        "bracing",
        "diagonal",
        "stiffness",
        "sway",
    ],
    "vibration.settling-time.v1": [
        "진동",
        "감쇠",
        "안정시간",
        "정정시간",
        "흔들림",
        "vibration",
        "damping",
        "settling",
    ],
}


def keywords(formula_id: str) -> list[str]:
    return list(KEYWORDS[formula_id])


def source_ids(formula_id: str) -> list[str]:
    return sources(formula_id)


def contract() -> dict[str, Any]:
    return {**CONTRACT, "inputGroups": []}


def _descriptor(type_: str, kind: Any = None, unit: Any = None, **options: Any) -> dict[str, Any]:
    return {
        "type": type_,
        "kind": kind,
        "unit": unit,
        "pressureReference": None,
        "required": options.get("required", True),
        "nullable": False,
        "when": options.get("when"),
        "default": options.get("default"),
        "allowedValues": options.get("allowedValues"),
        "numericDomain": options.get("numericDomain", "finite"),
        "shape": None,
        "items": None,
    }


def quantity(kind: str, unit: str, **options: Any) -> dict[str, Any]:
    return _descriptor("quantity", kind, unit, **options)


def optional_quantity(kind: str, unit: str, default: Any, **options: Any) -> dict[str, Any]:
    return _descriptor(
        "quantity",
        kind,
        unit,
        required=False,
        default={"kind": "literal", "value": default},
        **options,
    )


def choice(values: list[str], **options: Any) -> dict[str, Any]:
    return _descriptor("text", allowedValues=list(values), **options)


def text_output() -> dict[str, Any]:
    return _descriptor("text")


def read(inputs: dict[str, Any], name: str, kind: str, *, minimum: str = "positive") -> float:
    """A quantity input in canonical units: ``positive`` (> 0), ``non-negative`` or ``any``."""
    value = qv(inputs, name, kind)
    if minimum == "positive":
        positive(value, name)
    elif minimum == "non-negative":
        positive(value, name, True)
    return value


def read_optional(inputs: dict[str, Any], name: str, kind: str, fallback: float) -> float:
    """An optional quantity; the engine fills declared defaults, so a gap means ``fallback``."""
    return fallback if inputs.get(name) is None else qv(inputs, name, kind)


def read_choice(inputs: dict[str, Any], name: str, allowed: list[str]) -> str:
    value = primitive(inputs, name)
    if value not in allowed:
        raise num.InputRangeError(f"{name} must be one of: {', '.join(allowed)}.")
    return value


def shown(kind: str, value: float, unit: str) -> str:
    """A canonical value written in ``unit`` with six significant digits, for traces."""
    if math.isinf(value):
        return "∞" if value > 0 else "-∞"
    number = from_canonical(kind, value, unit)
    return (
        f"{format_number(number, 6)} {unit}".rstrip() if unit != "1" else format_number(number, 6)
    )


def step(label: str, expression: str, kind: str, value: float, unit: str) -> dict[str, Any]:
    shown_value = value if math.isinf(value) else from_canonical(kind, value, unit)
    return {"label": label, "expression": expression, "value": shown_value, "unit": unit}


def result(
    outputs: dict[str, Any], steps: list[dict[str, Any]], expression: str | None = None
) -> dict[str, Any]:
    for name, value in outputs.items():
        if value.get("type") == "quantity" and not num.is_finite(value.get("value")):
            if not (isinstance(value.get("value"), float) and value["value"] == math.inf):
                raise num.InputRangeError(f"{name} came out non-finite; check the inputs.")
    calculation: dict[str, Any] = {"steps": steps}
    if expression:
        calculation["numericExpression"] = expression
    return {"outputs": outputs, "calculation": calculation}


def out(kind: str, value: float, unit: str) -> dict[str, Any]:
    return q(kind, value, unit)


# --- inputs in the form users have --------------------------------------------------------

STANDARD_GRAVITY = 9.80665  # m/s²


def acceleration_from_time(
    inputs: dict[str, Any],
    name: str,
    top_speed: float | None,
    speed_hint: str,
    *,
    time_name: str = "accelerationTime",
    required: bool = True,
    signed: bool = False,
) -> tuple[float | None, bool]:
    """``(a, derived)``: the acceleration input ``name``, or the top speed reached from rest in
    ``time_name``, a = v/t (``derived`` True). ``top_speed`` is the speed the caller has from
    the inputs (None when there is none); ``speed_hint`` names the inputs that give it.
    ``signed`` accepts a negative acceleration (a deceleration or the reverse direction)."""
    has_acceleration = inputs.get(name) is not None
    has_time = inputs.get(time_name) is not None
    if has_acceleration and has_time:
        raise num.InputRangeError(f"Give {name} or {time_name} with the top speed, not both.")
    if has_acceleration:
        return read(
            inputs, name, "acceleration", minimum="any" if signed else "non-negative"
        ), False
    if has_time:
        if top_speed is None:
            raise num.InputRangeError(
                f"{time_name} needs the top speed to give {name} = v/t: give {speed_hint}."
            )
        return top_speed / read(inputs, time_name, "time"), True
    if required:
        raise num.InputRangeError(
            f"Give {name}, or {time_name} with {speed_hint} (a = v/t from rest)."
        )
    return None, False


def acceleration_step(name: str, value: float) -> dict[str, Any]:
    return step(name, "a = v/t (from rest to the top speed)", "acceleration", value, "m/s²")


def flow_regime(reynolds: float) -> str:
    """Circular-pipe flow regime: laminar below Re 2300, transitional to 4000, turbulent above."""
    if reynolds < 2300:
        return "laminar"
    if reynolds <= 4000:
        return "transitional"
    return "turbulent"


def fluid_density(
    inputs: dict[str, Any],
    density_name: str,
    fallback: float | None,
    *,
    fluid_name: str = "fluid",
    temperature_name: str = "fluidTemperature",
    default_celsius: float = 20.0,
) -> tuple[float, str]:
    """(ρ, rule): ``density_name`` given, else the density of the named fluid (water or air)
    from fluid.water-air-properties.v1 at ``temperature_name`` (default 20 °C), else
    ``fallback``. With neither a density nor a fallback the fluid must be named."""
    from .fluid_properties import KELVIN, TABLES, properties

    if inputs.get(density_name) is not None:
        if inputs.get(fluid_name) is not None:
            raise num.InputRangeError(f"Give {density_name} or {fluid_name}, not both.")
        return read(inputs, density_name, "density"), f"ρ (given {density_name})"
    if inputs.get(fluid_name) is not None:
        fluid = read_choice(inputs, fluid_name, list(TABLES))
        celsius = (
            round(read(inputs, temperature_name, "temperature") - KELVIN, 9)
            if inputs.get(temperature_name) is not None
            else default_celsius
        )
        return properties(fluid, celsius)[0], f"ρ of {fluid} at {celsius:g} °C (property table)"
    if inputs.get(temperature_name) is not None:
        raise num.InputRangeError(f"{temperature_name} goes with {fluid_name} (water or air).")
    if fallback is None:
        raise num.InputRangeError(f"Give {density_name}, or {fluid_name} (water or air).")
    return fallback, f"ρ = {fallback:g} kg/m³ (default)"
