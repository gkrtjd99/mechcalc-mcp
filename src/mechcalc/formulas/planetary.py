"""Planetary (epicyclic) gear train: speed ratio of the six one-member-held arrangements by
Willis' relation, or the third member speed from two, with assembly checks and output torque."""

from __future__ import annotations

from typing import Any

from .. import numeric as num
from ..values import text_value
from ..verification_planetary import RECORDS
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

MEMBERS = ["sun", "ring", "carrier"]


def _source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _teeth(inputs: dict[str, Any], name: str) -> int:
    value = read(inputs, name, "count")
    if value != int(value) or value < 3:
        raise num.InputRangeError(f"{name} must be a whole number of at least 3.")
    return int(value)


def _train_value(inputs: dict[str, Any]) -> tuple[float, str, list[tuple[str, str]], int, int]:
    """(k, expression, checks, Zs, Zr): k = Zr/Zs or Zr·Zp_sun/(Zs·Zp_ring)."""
    sun = _teeth(inputs, "sunTeeth")
    ring = _teeth(inputs, "ringTeeth")
    if ring <= sun:
        raise num.InputRangeError("ringTeeth (internal gear) must be more than sunTeeth.")
    compound = [
        n for n in ("planetSunMeshTeeth", "planetRingMeshTeeth") if inputs.get(n) is not None
    ]
    checks: list[tuple[str, str]] = []
    if compound:
        if len(compound) != 2 or inputs.get("planetTeeth") is not None:
            raise num.InputRangeError(
                "Compound planets need planetSunMeshTeeth and planetRingMeshTeeth, without planetTeeth."
            )
        p_sun = _teeth(inputs, "planetSunMeshTeeth")
        p_ring = _teeth(inputs, "planetRingMeshTeeth")
        coaxial = sun + p_sun == ring - p_ring
        checks.append(
            (
                "coaxialCheck",
                "coaxial with one module (Zs + Zp1 = Zr − Zp2)"
                if coaxial
                else f"not coaxial with one module: Zs + Zp1 = {sun + p_sun}, Zr − Zp2 = {ring - p_ring}",
            )
        )
        return ring * p_sun / (sun * p_ring), "k = Zr·Zp1/(Zs·Zp2)", checks, sun, ring
    if inputs.get("planetTeeth") is not None:
        planet = _teeth(inputs, "planetTeeth")
        checks.append(
            (
                "coaxialCheck",
                "coaxial (Zr = Zs + 2·Zp)"
                if ring == sun + 2 * planet
                else f"not coaxial: Zr − Zs = {ring - sun}, 2·Zp = {2 * planet}",
            )
        )
    return ring / sun, "k = Zr/Zs", checks, sun, ring


def _relative_speeds(fixed: str, k: float) -> dict[str, float]:
    """Member speeds, up to a common factor, with ``fixed`` held (Willis)."""
    if fixed == "ring":
        return {"sun": 1 + k, "carrier": 1.0, "ring": 0.0}
    if fixed == "sun":
        return {"sun": 0.0, "carrier": 1.0, "ring": (1 + k) / k}
    return {"sun": -k, "carrier": 0.0, "ring": 1.0}


def _planetary(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    k, k_expr, checks, sun, ring = _train_value(inputs)
    outputs: dict[str, Any] = {"basicRatio": out("ratio", k, "1")}
    steps = [step("basicRatio", k_expr, "ratio", k, "1")]
    parts = [f"k = {k:.6g}"]
    if inputs.get("numberOfPlanets") is not None:
        count = read(inputs, "numberOfPlanets", "count")
        if count != int(count) or count < 1:
            raise num.InputRangeError("numberOfPlanets must be a whole number of at least 1.")
        if inputs.get("planetSunMeshTeeth") is None:
            even = (sun + ring) % int(count) == 0
            checks.append(
                (
                    "spacingCheck",
                    f"equal spacing possible ((Zs + Zr)/{int(count)} = {(sun + ring) / count:g})"
                    if even
                    else f"no equal spacing: (Zs + Zr)/{int(count)} = {(sun + ring) / count:g} is not whole",
                )
            )
    for name, text in checks:
        outputs[name] = text_value(text)
    speeds = [n for n in ("sunSpeed", "ringSpeed", "carrierSpeed") if inputs.get(n) is not None]
    if inputs.get("fixedMember") is not None or inputs.get("inputMember") is not None:
        if speeds:
            raise num.InputRangeError(
                "Give fixedMember with inputMember, or two of sunSpeed, ringSpeed and "
                "carrierSpeed, not both."
            )
        if inputs.get("fixedMember") is None or inputs.get("inputMember") is None:
            raise num.InputRangeError("fixedMember goes with inputMember.")
        fixed = read_choice(inputs, "fixedMember", MEMBERS)
        driver = read_choice(inputs, "inputMember", MEMBERS)
        if fixed == driver:
            raise num.InputRangeError("inputMember must differ from fixedMember.")
        driven = next(m for m in MEMBERS if m not in (fixed, driver))
        rel = _relative_speeds(fixed, k)
        ratio = rel[driver] / rel[driven]
        outputs["outputMember"] = text_value(driven)
        outputs["speedRatio"] = out("ratio", ratio, "1")
        outputs["outputRotation"] = text_value(
            "same as input" if ratio > 0 else "opposite to input"
        )
        steps.append(
            step("speedRatio", f"i = ω_{driver}/ω_{driven}, {fixed} held", "ratio", ratio, "1")
        )
        parts.append(f"{fixed} held, {driver} in, {driven} out: i = {ratio:.6g}")
        if inputs.get("inputSpeed") is not None:
            speed = read(inputs, "inputSpeed", "angularSpeed", minimum="any")
            outputs["outputSpeed"] = out("angularSpeed", speed / ratio, "rpm")
            steps.append(
                step("outputSpeed", "n_out = n_in/i", "angularSpeed", speed / ratio, "rpm")
            )
        if inputs.get("inputTorque") is not None:
            torque = read(inputs, "inputTorque", "torque", minimum="non-negative")
            efficiency = 1.0
            if inputs.get("efficiency") is not None:
                efficiency = read(inputs, "efficiency", "ratio")
                if efficiency > 1:
                    raise num.InputRangeError("efficiency must be above 0 and at most 1.")
            value = torque * abs(ratio) * efficiency
            outputs["outputTorque"] = out("torque", value, "N·m")
            outputs["reactionTorque"] = out(
                "torque", abs(value - torque * (1 if ratio > 0 else -1)), "N·m"
            )
            steps.append(step("outputTorque", "T_out = T_in·|i|·η", "torque", value, "N·m"))
        return result(outputs, steps, "; ".join(parts))
    if len(speeds) != 2:
        raise num.InputRangeError(
            "Give fixedMember and inputMember for a ratio, or two of sunSpeed, ringSpeed and "
            "carrierSpeed for the third."
        )
    for name in ("inputSpeed", "inputTorque", "efficiency"):
        if inputs.get(name) is not None:
            raise num.InputRangeError(f"{name} goes with fixedMember and inputMember.")
    value = {n: read(inputs, n, "angularSpeed", minimum="any") for n in speeds}
    if "sunSpeed" not in value:
        missing, result_speed = "sunSpeed", value["carrierSpeed"] * (1 + k) - k * value["ringSpeed"]
        expr = "ωs = (1 + k)·ωc − k·ωr"
    elif "ringSpeed" not in value:
        missing = "ringSpeed"
        result_speed = (value["carrierSpeed"] * (1 + k) - value["sunSpeed"]) / k
        expr = "ωr = ((1 + k)·ωc − ωs)/k"
    else:
        missing = "carrierSpeed"
        result_speed = (value["sunSpeed"] + k * value["ringSpeed"]) / (1 + k)
        expr = "ωc = (ωs + k·ωr)/(1 + k)"
    outputs[missing] = out("angularSpeed", result_speed, "rpm")
    steps.append(step(missing, expr, "angularSpeed", result_speed, "rpm"))
    parts.append(f"{missing} = {shown('angularSpeed', result_speed, 'rpm')}")
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "gear.planetary-ratio.v1",
        "keywords": [
            "유성기어",
            "유성 기어",
            "유성감속기",
            "유성 감속기",
            "태양기어",
            "선기어",
            "링기어",
            "내접기어",
            "캐리어",
            "유성 캐리어",
            "감속비",
            "변속비",
            "planetary gear",
            "epicyclic",
            "sun gear",
            "ring gear",
            "planet carrier",
            "willis",
            "planetary ratio",
            "reduction ratio",
            "compound planet",
        ],
        "title": "유성 기어 감속비 (윌리스 식)",
        "titleEn": "Planetary gear train speed ratio (Willis equation)",
        "domain": "기어",
        "summary": "Speed ratio of a planetary train of a sun, planets on a carrier and an internal ring from the tooth counts by Willis' relation (ωs − ωc)/(ωr − ωc) = −Zr/Zs: for each arrangement with one member held and one driving (for example ring held, sun in, carrier out: i = 1 + Zr/Zs), with the output speed and torque; or the third member speed from two given speeds. Compound (stepped) planets, the coaxial check and the equal planet spacing check are included.",
        "latex": r"\frac{\omega_s-\omega_c}{\omega_r-\omega_c}=-\frac{Z_r}{Z_s},\quad i_{s\to c}\big|_{r=0}=1+\frac{Z_r}{Z_s}",
        "sourceIds": _source_ids("gear.planetary-ratio.v1"),
        "assumptions": [
            "sunTeeth Zs and ringTeeth Zr (internal gear). For compound planets give planetSunMeshTeeth Zp1 (meshing the sun) and planetRingMeshTeeth Zp2 (meshing the ring): k = Zr·Zp1/(Zs·Zp2). planetTeeth of simple planets is used only for the coaxial check Zr = Zs + 2·Zp; numberOfPlanets n for the equal-spacing check (Zs + Zr)/n whole (simple planets).",
            "fixedMember (sun, ring or carrier) is held and inputMember drives; the third member is the output. speedRatio i = ω_in/ω_out is negative when the output turns the other way (carrier held).",
            "Instead, give two of sunSpeed, ringSpeed and carrierSpeed (signed, one sense of rotation positive) for the third, as in a differential.",
            "outputTorque = inputTorque·|i|·η with the overall efficiency η when given (otherwise no losses); reactionTorque is the torque on the held member.",
        ],
        "contract": contract(),
        "inputs": {
            "sunTeeth": quantity("count", "1"),
            "ringTeeth": quantity("count", "1"),
            "planetTeeth": quantity("count", "1", required=False),
            "planetSunMeshTeeth": quantity("count", "1", required=False),
            "planetRingMeshTeeth": quantity("count", "1", required=False),
            "numberOfPlanets": quantity("count", "1", required=False),
            "fixedMember": choice(MEMBERS, required=False),
            "inputMember": choice(MEMBERS, required=False),
            "inputSpeed": quantity("angularSpeed", "rad/s", required=False),
            "inputTorque": quantity("torque", "N·m", required=False),
            "efficiency": quantity("ratio", "1", required=False),
            "sunSpeed": quantity("angularSpeed", "rad/s", required=False),
            "ringSpeed": quantity("angularSpeed", "rad/s", required=False),
            "carrierSpeed": quantity("angularSpeed", "rad/s", required=False),
        },
        "outputs": {
            "basicRatio": quantity("ratio", "1"),
            "coaxialCheck": {**text_output(), "required": False},
            "spacingCheck": {**text_output(), "required": False},
            "outputMember": {**text_output(), "required": False},
            "speedRatio": quantity("ratio", "1", required=False),
            "outputRotation": {**text_output(), "required": False},
            "outputSpeed": quantity("angularSpeed", "rad/s", required=False),
            "outputTorque": quantity("torque", "N·m", required=False),
            "reactionTorque": quantity("torque", "N·m", required=False),
            "sunSpeed": quantity("angularSpeed", "rad/s", required=False),
            "ringSpeed": quantity("angularSpeed", "rad/s", required=False),
            "carrierSpeed": quantity("angularSpeed", "rad/s", required=False),
        },
        "calculate": _planetary,
    }
)
