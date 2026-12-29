"""Centrifugal load torque from the affinity laws."""

from __future__ import annotations

import math

from .. import numeric as num
from .helpers import positive, q, qv, register_formula


def _descriptor(kind, unit):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": None, "required": True,
        "nullable": False, "when": None, "default": None, "allowedValues": None,
        "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


_contract = {
    "schemaVersion": "fa.calc.graph-port-contract.v1",
    "status": "complete",
    "inputGroups": [],
}


def _scaled_torque(torque, speed, reference_speed):
    """Tref * (speed/refSpeed)^2 in base 2 so an intermediate ratio cannot overflow."""
    mantissa = 1.0
    exponent = 0
    for value, sign in [
        [torque, 1],
        [speed, 1],
        [speed, 1],
        [reference_speed, -1],
        [reference_speed, -1],
    ]:
        e = min(1023, math.floor(num.log2(value)))
        v = value / num.pow(2, e)
        mantissa = mantissa * v if sign == 1 else mantissa / v
        exponent += sign * e
        while mantissa >= 2:
            mantissa /= 2
            exponent += 1
        while mantissa < 1:
            mantissa *= 2
            exponent -= 1
    if exponent > 1023 or exponent < -1075:
        raise num.InputRangeError("The load torque is not a finite positive number.")
    value = (
        num.pow(2, -1022) * (mantissa * num.pow(2, exponent + 1022))
        if exponent < -1022
        else mantissa * num.pow(2, exponent)
    )
    if not num.is_finite(value) or value == 0:
        raise num.InputRangeError("The load torque is not a finite positive number.")
    return value


def _affinity_torque(inputs, _context=None):
    reference_torque = positive(qv(inputs, "referenceTorque", "torque"), "referenceTorque", True)
    reference_speed = positive(qv(inputs, "referenceSpeed", "angularSpeed"), "referenceSpeed")
    speed = positive(qv(inputs, "speedMagnitude", "angularSpeed"), "speedMagnitude", True)
    torque = (
        0.0
        if reference_torque == 0 or speed == 0
        else _scaled_torque(reference_torque, speed, reference_speed)
    )
    return {
        "outputs": {"torqueMagnitude": q("torque", torque, "N·m")},
        "calculation": {
            "steps": [
                {
                    "label": "fluid load torque magnitude",
                    "expression": "Tref × (speed / referenceSpeed)²",
                    "value": torque,
                    "unit": "N·m",
                }
            ]
        },
    }


register_formula(
    {
        "id": "servo.centrifugal-load-torque-affinity.v1",
        "title": "원심 팬·펌프의 동적 상사 부하 토크",
        "titleEn": "Centrifugal fan/pump load torque by dynamic similarity",
        "domain": "서보 모터",
        "summary": "Estimates the magnitude of the fluid load torque from a reference point and the target speed magnitude within the steady operating range where dynamic similarity holds.",
        "latex": r"T=T_{\mathrm{ref}}\left(\frac{|\omega|}{\omega_{\mathrm{ref}}}\right)^2",
        "sourceIds": ["SRC-DOE-CENTRIFUGAL-AFFINITY-01"],
        "contract": _contract,
        "assumptions": [
            "An approximation valid when a centrifugal fan or pump uses the same fluid, density, impeller shape and geometric size, and the normal dynamic similarity laws hold between the reference point and the target point.",
            "The reference torque is the magnitude of the fluid load torque on the same load axis and at the same efficiency-application stage, and referenceSpeed is the speed magnitude at that reference point, greater than 0.",
            "speedMagnitude is the speed magnitude without a direction sign, and the output is also a torque magnitude. Whether the same curve holds in reverse rotation, and the torque direction, are not assessed.",
            "This equation alone is not generalised to whole systems with large static head, fixed friction or starting torque, or to motor shaft torque under changing efficiency.",
            "The actual operating point, cavitation, the machine's speed, torque and temperature limits, and the suitability of the motor selection must be verified separately.",
        ],
        "inputs": {
            "referenceTorque": _descriptor("torque", "N·m"),
            "referenceSpeed": _descriptor("angularSpeed", "rad/s"),
            "speedMagnitude": _descriptor("angularSpeed", "rad/s"),
        },
        "outputs": {"torqueMagnitude": _descriptor("torque", "N·m")},
        "calculate": _affinity_torque,
    }
)
