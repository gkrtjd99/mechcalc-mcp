"""Vacuum gripping formulas (port of ``formulas/vacuum.js``)."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value, validation_list_value, validation_result
from .confirmed_scalar import confirmation_gate
from .helpers import G0, positive, pressure_qv, q, qv, register_formula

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


_HORIZONTAL_SUCTION = (
    "The suction surface is horizontal and gravity acts normal to it (not a vertical or "
    "inclined pad)."
)


def _required_holding_force(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    mass = positive(qv(inputs, "mass", "mass"), "mass", True)
    normal_acceleration = abs(qv(inputs, "normalAcceleration", "acceleration"))
    tangential_acceleration = abs(qv(inputs, "tangentialAcceleration", "acceleration"))
    friction = positive(qv(inputs, "frictionCoefficient", "ratio"), "frictionCoefficient")
    safety = positive(qv(inputs, "safetyFactor", "ratio"), "safetyFactor")
    if safety < 1:
        raise num.InputRangeError("safetyFactor must be at least 1.")
    force = mass * (G0 + normal_acceleration + tangential_acceleration / friction) * safety
    return {"outputs": {"requiredHoldingForce": q("force", force, "N")}}


register_formula(
    confirmation_gate(
        {
            "id": "vacuum.required-holding-force.v1",
            "title": "진공 흡착 필요 유지력",
            "titleEn": "Required holding force for vacuum gripping",
            "domain": "진공",
            "latex": r"F_{\mathrm{TH}}=m\left(g+\frac{a_t}{\mu}+a_n\right)S",
            "sourceIds": ["SRC-VACUUM-01", "SRC-VACUUM-03"],
            "assumptions": [
                "The suction surface is horizontal, and gravity acts normal to the suction surface. Do not apply this equation to vertical or inclined suction surfaces.",
                "Acceleration components are split into the pad-normal and shear directions.",
                "Confirm the friction coefficient with the actual workpiece and pad combination.",
            ],  # noqa: E501
            "contract": _contract(CONTRACT_COMPLETE),
            "inputs": {
                "mass": quantity_descriptor("mass", "kg"),
                "normalAcceleration": quantity_descriptor("acceleration", "m/s²"),
                "tangentialAcceleration": quantity_descriptor("acceleration", "m/s²"),
                "frictionCoefficient": quantity_descriptor("ratio", "1"),
                "safetyFactor": quantity_descriptor("ratio", "1"),
            },
            "outputs": {"requiredHoldingForce": quantity_descriptor("force", "N")},
            "calculate": _required_holding_force,
        },
        "horizontalSuctionConfirmed",
        _HORIZONTAL_SUCTION,
    )
)


# --- vacuum.required-area.v1 -------------------------------------------------------------


def _required_area(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    force = positive(qv(inputs, "requiredHoldingForce", "force"), "requiredHoldingForce")
    pressure = positive(
        pressure_qv(inputs, "vacuumPressureDifference", "differential"), "vacuumPressureDifference"
    )
    count = positive(qv(inputs, "cupCount", "count"), "cupCount")
    if not num.is_safe_integer(count):
        raise num.InputRangeError("cupCount must be a positive safe integer.")
    total_area = force / pressure
    per_cup = total_area / count
    outputs: dict[str, Any] = {
        "requiredTotalArea": q("area", total_area, "mm²"),
        "requiredAreaPerCup": q("area", per_cup, "mm²"),
        "idealCupDiameter": q("length", num.sqrt(4 * per_cup / math.pi), "mm"),
    }
    if inputs.get("candidateCupDiameter") is not None:
        # 'Are these cups enough?': n·π/4·D² of the chosen cup, the force Δp·A it holds and
        # its ratio to the required holding force.
        diameter = positive(qv(inputs, "candidateCupDiameter", "length"), "candidateCupDiameter")
        area = count * math.pi / 4 * diameter**2
        holding = pressure * area
        ratio = holding / force
        outputs["candidateTotalArea"] = q("area", area, "mm²")
        outputs["candidateHoldingForce"] = q("force", holding, "N")
        outputs["candidateForceRatio"] = q("ratio", ratio, "1")
        outputs["candidateVerdict"] = text_value(
            "sufficient" if ratio >= 1 - 1e-9 else "insufficient"
        )
    return {"outputs": outputs}


register_formula(
    {
        "id": "vacuum.required-area.v1",
        "title": "진공 흡착 필요 유효 면적",
        "titleEn": "Required effective suction area for vacuum gripping",
        "domain": "진공",
        "latex": r"A_{\mathrm{req}}=\frac{F_{\mathrm{req}}}{\Delta p},\quad D=\sqrt{\frac{4A_{\mathrm{req}}}{\pi n}}",
        "sourceIds": ["SRC-VACUUM-01", "SRC-VACUUM-03"],
        "assumptions": [
            "To check a cup already in mind, give candidateCupDiameter: the total area of cupCount such cups, n·π/4·D², the holding force Δp·A it gives at the same vacuum, its ratio to requiredHoldingForce and candidateVerdict 'sufficient' when that ratio is at least 1, otherwise 'insufficient', are reported beside the required area. The diameter is taken as the effective suction diameter.",
        ],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "requiredHoldingForce": quantity_descriptor("force", "N"),
            "vacuumPressureDifference": quantity_descriptor(
                "pressure", "Pa", {"pressureReference": "differential"}
            ),
            "cupCount": quantity_descriptor("count", "1"),
            "candidateCupDiameter": quantity_descriptor("length", "m", {"required": False}),
        },
        "outputs": {
            "requiredTotalArea": quantity_descriptor("area", "m²"),
            "requiredAreaPerCup": quantity_descriptor("area", "m²"),
            "idealCupDiameter": quantity_descriptor("length", "m"),
            "candidateTotalArea": quantity_descriptor("area", "m²", {"required": False}),
            "candidateHoldingForce": quantity_descriptor("force", "N", {"required": False}),
            "candidateForceRatio": quantity_descriptor("ratio", "1", {"required": False}),
            "candidateVerdict": descriptor("text", {"required": False}),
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
            "finalAbsolutePressure must be less than initialAbsolutePressure."
        )
    time = volume * num.log(initial / final) * correction / flow
    if inputs.get("requiredTime") is None:
        # No target time: the evacuation time alone, without a check against it.
        return {"outputs": {"evacuationTime": q("time", time, "s")}}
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
            "Pa and Pe are absolute pressures. Isothermal approximation with no leakage.",
            "The input pumping speed is the effective pumping speed at the chamber and is assumed constant over the whole pressure range. Piping conductance and pressure-dependent changes in pump performance are reviewed separately.",  # noqa: E501
            "The pump's ultimate pressure must be sufficiently below the target pressure to be negligible. Degassing, leakage and actual pump performance are not checked, so the time estimate is limited to this approximation.",  # noqa: E501
            "requiredTime is optional: with it the time is checked against the target (validation), without it only evacuationTime is given.",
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
            "requiredTime": quantity_descriptor("time", "s", {"required": False}),
        },
        "outputs": {
            "evacuationTime": quantity_descriptor("time", "s"),
            "validation": {**descriptor("validationList"), "required": False},
        },
        "calculate": _evacuation_time,
    }
)
