"""Vacuum gripping formulas (port of ``formulas/vacuum.js``)."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..registry import register_formula
from ..values import validation_list_value, validation_result
from .confirmed_scalar import is_explicitly_confirmed
from .helpers import G0, positive, pressure_qv, q, qv

CONTRACT_SCHEMA_VERSION = "fa.calc.graph-port-contract.v1"


def _opt(options: dict[str, Any], key: str, fallback: Any) -> Any:
    value = options.get(key)
    return fallback if value is None else value


def descriptor(type_: str, options: dict[str, Any] | None = None) -> dict[str, Any]:
    options = options or {}
    return {
        "type": type_,
        "kind": _opt(options, "kind", None),
        "unit": _opt(options, "unit", None),
        "pressureReference": _opt(options, "pressureReference", None),
        "required": _opt(options, "required", True),
        "nullable": False,
        "when": None,
        "default": _opt(options, "default", None),
        "allowedValues": _opt(options, "allowedValues", None),
        "numericDomain": _opt(options, "numericDomain", "finite"),
        "shape": _opt(options, "shape", None),
        "items": _opt(options, "items", None),
    }


def quantity_descriptor(
    kind: str, unit: str, options: dict[str, Any] | None = None
) -> dict[str, Any]:
    return descriptor("quantity", {**(options or {}), "kind": kind, "unit": unit})


CONTRACT_COMPLETE = {
    "schemaVersion": CONTRACT_SCHEMA_VERSION,
    "status": "complete",
    "inputGroups": [],
}
CONTRACT_REQUIRES_REVIEW = {
    "schemaVersion": CONTRACT_SCHEMA_VERSION,
    "status": "incomplete",
    "reasonCode": "requires-review",
    "inputGroups": [],
}


def _contract(base: dict[str, Any]) -> dict[str, Any]:
    return {**base, "inputGroups": list(base["inputGroups"])}


# --- vacuum.required-holding-force.v1 ----------------------------------------------------


def _required_holding_force(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    if not is_explicitly_confirmed(inputs.get("horizontalSuctionConfirmed")):
        raise num.InputRangeError("흡착면이 수평이고 중력이 법선 방향임을 확인해야 합니다.")
    mass = positive(qv(inputs, "mass", "mass"), "mass", True)
    normal_acceleration = abs(qv(inputs, "normalAcceleration", "acceleration"))
    tangential_acceleration = abs(qv(inputs, "tangentialAcceleration", "acceleration"))
    friction = positive(qv(inputs, "frictionCoefficient", "ratio"), "frictionCoefficient")
    safety = positive(qv(inputs, "safetyFactor", "ratio"), "safetyFactor")
    if safety < 1:
        raise num.InputRangeError("safetyFactor는 1 이상이어야 합니다.")
    force = mass * (G0 + normal_acceleration + tangential_acceleration / friction) * safety
    return {"outputs": {"requiredHoldingForce": q("force", force, "N")}}


register_formula(
    {
        "id": "vacuum.required-holding-force.v1",
        "title": "진공 흡착 필요 유지력",
        "titleEn": "Required holding force for vacuum gripping",
        "domain": "진공",
        "latex": r"F_{\mathrm{TH}}=m\left(g+\frac{a_t}{\mu}+a_n\right)S",
        "sourceIds": ["SRC-VACUUM-01", "SRC-VACUUM-03"],
        "assumptions": [
            "흡착면은 수평이며 중력은 흡착면의 법선 방향으로 작용합니다. 수직 또는 기울어진 흡착면에는 이 식을 적용하지 않습니다.",
            "가속도 성분은 패드 법선과 전단 방향으로 분리합니다.",
            "마찰계수는 실제 워크와 패드 조합으로 확인합니다.",
        ],  # noqa: E501
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "mass": quantity_descriptor("mass", "kg"),
            "normalAcceleration": quantity_descriptor("acceleration", "m/s²"),
            "tangentialAcceleration": quantity_descriptor("acceleration", "m/s²"),
            "frictionCoefficient": quantity_descriptor("ratio", "1"),
            "safetyFactor": quantity_descriptor("ratio", "1"),
            "horizontalSuctionConfirmed": descriptor("boolean", {"allowedValues": [True]}),
        },
        "outputs": {"requiredHoldingForce": quantity_descriptor("force", "N")},
        "calculate": _required_holding_force,
    }
)


# --- vacuum.required-area.v1 -------------------------------------------------------------


def _required_area(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    force = positive(qv(inputs, "requiredHoldingForce", "force"), "requiredHoldingForce")
    pressure = positive(
        pressure_qv(inputs, "vacuumPressureDifference", "differential"), "vacuumPressureDifference"
    )
    count = positive(qv(inputs, "cupCount", "count"), "cupCount")
    if not num.is_safe_integer(count):
        raise num.InputRangeError("cupCount는 양의 안전한 정수여야 합니다.")
    total_area = force / pressure
    per_cup = total_area / count
    return {
        "outputs": {
            "requiredTotalArea": q("area", total_area, "mm²"),
            "requiredAreaPerCup": q("area", per_cup, "mm²"),
            "idealCupDiameter": q("length", num.sqrt(4 * per_cup / math.pi), "mm"),
        },
    }


register_formula(
    {
        "id": "vacuum.required-area.v1",
        "title": "진공 흡착 필요 유효 면적",
        "titleEn": "Required effective suction area for vacuum gripping",
        "domain": "진공",
        "latex": r"A_{\mathrm{req}}=\frac{F_{\mathrm{req}}}{\Delta p},\quad D=\sqrt{\frac{4A_{\mathrm{req}}}{\pi n}}",
        "sourceIds": ["SRC-VACUUM-01", "SRC-VACUUM-03"],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "requiredHoldingForce": quantity_descriptor("force", "N"),
            "vacuumPressureDifference": quantity_descriptor(
                "pressure", "Pa", {"pressureReference": "differential"}
            ),
            "cupCount": quantity_descriptor("count", "1"),
        },
        "outputs": {
            "requiredTotalArea": quantity_descriptor("area", "m²"),
            "requiredAreaPerCup": quantity_descriptor("area", "m²"),
            "idealCupDiameter": quantity_descriptor("length", "m"),
        },
        "calculate": _required_area,
    }
)


# --- vacuum.evacuation-time.v1 -----------------------------------------------------------


def _evacuation_time(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    volume = positive(qv(inputs, "totalVolume", "volume"), "totalVolume")
    initial = positive(
        pressure_qv(inputs, "initialAbsolutePressure", "absolute"), "initialAbsolutePressure"
    )
    final = positive(
        pressure_qv(inputs, "finalAbsolutePressure", "absolute"), "finalAbsolutePressure"
    )
    flow = positive(qv(inputs, "suctionFlow", "flow"), "suctionFlow")
    correction = positive(qv(inputs, "correctionFactor", "ratio"), "correctionFactor")
    if final >= initial:
        raise num.InputRangeError(
            "finalAbsolutePressure는 initialAbsolutePressure보다 작아야 합니다."
        )
    time = volume * num.log(initial / final) * correction / flow
    required = qv(inputs, "requiredTime", "time")
    margin = math.inf if time == 0 else num.div(required, time)
    validation = validation_result(
        {
            "id": "vacuum-evacuation-time",
            "title": "진공 배기 시간",
            "status": "pass"
            if time <= required * 0.9
            else "warning"
            if time <= required
            else "fail",
            "margin": margin,
            "message": "목표 배기 시간 이내입니다."
            if time <= required
            else "목표 배기 시간을 초과합니다.",
            "sourceIds": ["SRC-VACUUM-02"],
        }
    )
    return {
        "outputs": {
            "evacuationTime": q("time", time, "s"),
            "validation": validation_list_value([validation]),
        },
        "validations": [validation],
    }


register_formula(
    {
        "id": "vacuum.evacuation-time.v1",
        "title": "진공 배기 시간",
        "titleEn": "Vacuum evacuation time",
        "domain": "진공",
        "latex": r"t=\frac{V_G\ln(P_a/P_e)k}{Q}",
        "sourceIds": ["SRC-VACUUM-02"],
        "assumptions": [
            "Pa와 Pe는 절대압입니다. 누설이 없는 등온 근사입니다.",
            "입력 배기속도는 챔버에서의 유효 배기속도이며 전체 압력 구간에서 일정하다고 가정합니다. 배관 컨덕턴스와 압력에 따른 펌프 성능 변화는 별도 검토합니다.",  # noqa: E501
            "펌프의 극한압은 목표압보다 충분히 낮아 무시할 수 있어야 합니다. 탈기, 누설 및 실제 펌프 성능을 확인하지 않으므로 시간 판정은 이 근사에 한정됩니다.",  # noqa: E501
        ],
        "contract": _contract(CONTRACT_REQUIRES_REVIEW),
        "inputs": {
            "totalVolume": quantity_descriptor("volume", "m³"),
            "initialAbsolutePressure": quantity_descriptor(
                "pressure", "Pa", {"pressureReference": "absolute"}
            ),
            "finalAbsolutePressure": quantity_descriptor(
                "pressure", "Pa", {"pressureReference": "absolute"}
            ),
            "suctionFlow": quantity_descriptor("flow", "m³/s"),
            "correctionFactor": quantity_descriptor("ratio", "1"),
            "requiredTime": quantity_descriptor("time", "s"),
        },
        "outputs": {
            "evacuationTime": quantity_descriptor("time", "s"),
            "validation": descriptor("validationList"),
        },
        "calculate": _evacuation_time,
    }
)
