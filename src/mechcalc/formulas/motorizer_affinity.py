"""Centrifugal load torque from the affinity laws."""

from __future__ import annotations

import math

from .. import numeric as num
from ..registry import register_formula
from .helpers import positive, q, qv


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
        raise num.InputRangeError("부하 토크를 유한한 양수로 표현할 수 없습니다.")
    value = (
        num.pow(2, -1022) * (mantissa * num.pow(2, exponent + 1022))
        if exponent < -1022
        else mantissa * num.pow(2, exponent)
    )
    if not num.is_finite(value) or value == 0:
        raise num.InputRangeError("부하 토크를 유한한 양수로 표현할 수 없습니다.")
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
        "summary": "동적 상사가 성립하는 정상 운전 범위에서 기준점과 목표 속도 크기로 유체 부하 토크의 크기를 추정합니다.",
        "latex": r"T=T_{\mathrm{ref}}\left(\frac{|\omega|}{\omega_{\mathrm{ref}}}\right)^2",
        "sourceIds": ["SRC-DOE-CENTRIFUGAL-AFFINITY-01"],
        "contract": _contract,
        "assumptions": [
            "원심 팬 또는 펌프에서 같은 유체·밀도·임펠러 형상과 기하학적 크기를 사용하고 기준점과 목표점 사이에 정상 동적 상사 법칙이 유효한 근사입니다.",
            "기준 토크는 동일한 부하 축·동일 효율 적용 단계의 유체 부하 토크 크기이며, referenceSpeed는 0보다 큰 그 기준점의 속도 크기입니다.",
            "speedMagnitude는 방향 부호가 없는 속도 크기이며, 출력도 토크 크기입니다. 역회전에서 같은 곡선이 성립하는지와 토크 방향은 판단하지 않습니다.",
            "정양정·고정 마찰·기동 토크가 큰 시스템 전체나 효율 변화에 따른 모터축 토크를 이 식만으로 일반화하지 않습니다.",
            "실제 운전점, 캐비테이션, 장치의 속도·토크·온도 한계와 모터 선정 적합성은 별도 검증해야 합니다.",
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
