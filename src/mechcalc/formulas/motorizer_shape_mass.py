"""Mass of a rectangular solid and a solid conical frustum."""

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


def _density():
    return _descriptor("density", "kg/m³")


def _length():
    return _descriptor("length", "m")


def _mass():
    return _descriptor("mass", "kg")


def _positive_product(factors):
    """Positive factors kept as normalized powers of two to avoid intermediate over/underflow."""
    mantissa = 1.0
    exponent = 0
    for value in factors:
        if not num.is_finite(value) or value <= 0:
            raise num.InputRangeError("질량 계산 인자는 유한한 양수여야 합니다.")
        # log2(MAX_VALUE) can round to 1024 even though the value is finite.
        e = min(1023, math.floor(num.log2(value)))
        mantissa *= value / num.pow(2, e)
        exponent += e
        while mantissa >= 2:
            mantissa /= 2
            exponent += 1
        while mantissa < 1:
            mantissa *= 2
            exponent -= 1
    if exponent > 1023 or exponent < -1075:
        raise num.InputRangeError("질량 결과를 유한한 양수로 표현할 수 없습니다.")
    # Scale from the minimum normal power when exponent is subnormal; 2^-1075
    # alone would round to zero before the mantissa can be applied.
    result = (
        num.pow(2, -1022) * (mantissa * num.pow(2, exponent + 1022))
        if exponent < -1022
        else mantissa * num.pow(2, exponent)
    )
    if not num.is_finite(result) or result == 0:
        raise num.InputRangeError("질량 결과를 유한한 양수로 표현할 수 없습니다.")
    return result


def _result(value, expression):
    return {
        "outputs": {"mass": q("mass", value, "kg")},
        "calculation": {
            "steps": [{"label": "mass", "expression": expression, "value": value, "unit": "kg"}]
        },
    }


def _rectangular_solid(inputs, _context=None):
    rho = positive(qv(inputs, "density", "density"), "density")
    a = positive(qv(inputs, "width", "length"), "width")
    b = positive(qv(inputs, "length", "length"), "length")
    c = positive(qv(inputs, "thickness", "length"), "thickness")
    return _result(_positive_product([rho, a, b, c]), "ρ × width × length × thickness")


register_formula(
    {
        "id": "mechanics.rectangular-solid-mass.v1",
        "title": "균일 중실 직육면체의 질량",
        "titleEn": "Mass of a uniform solid rectangular block",
        "domain": "공통 역학",
        "summary": "균일 밀도와 서로 수직인 세 모서리 길이로 중실 직육면체 한 개의 질량을 계산합니다.",
        "latex": r"m=\rho abc",
        "sourceIds": ["SRC-NASA-VOLUME-01", "SRC-NIST-MASS-DENSITY-01"],
        "contract": _contract,
        "assumptions": [
            "균일 밀도의 중실 직육면체이며 구멍, 절단면, 부착물과 이종 재료는 제외합니다.",
            "밀도와 서로 수직인 세 모서리 길이는 모두 0보다 큽니다.",
        ],
        "inputs": {
            "density": _density(),
            "width": _length(),
            "length": _length(),
            "thickness": _length(),
        },
        "outputs": {"mass": _mass()},
        "calculate": _rectangular_solid,
    }
)


def _conical_frustum_mass(inputs, _context=None):
    rho = positive(qv(inputs, "density", "density"), "density")
    h = positive(qv(inputs, "height", "length"), "height")
    r1 = positive(qv(inputs, "endRadius1", "length"), "endRadius1", True)
    r2 = positive(qv(inputs, "endRadius2", "length"), "endRadius2", True)
    R = num.nan_max(r1, r2)
    if R == 0:
        raise num.InputRangeError("두 끝면 반지름이 모두 0인 원뿔대는 계산할 수 없습니다.")
    t = num.div(num.nan_min(r1, r2), R)
    coefficient = (math.pi / 3) * (1 + t + t * t)
    return _result(_positive_product([rho, h, R, R, coefficient]), "ρπh(R²+Rr+r²)/3")


register_formula(
    {
        "id": "mechanics.solid-conical-frustum-mass.v1",
        "title": "균일 중실 직원뿔대의 질량",
        "titleEn": "Mass of a uniform solid right conical frustum",
        "domain": "공통 역학",
        "summary": "균일 밀도, 높이와 양 끝면 반지름으로 중실 직원뿔대 한 개의 질량을 계산합니다.",
        "latex": r"m=\frac{\rho\pi h}{3}\left(R^2+Rr+r^2\right)",
        "sourceIds": ["SRC-NASA-VOLUME-01", "SRC-NIST-MASS-DENSITY-01"],
        "contract": _contract,
        "assumptions": [
            "균일 밀도의 중실 직원뿔대로 원형 끝면은 평행하고 두 중심을 잇는 축은 끝면에 수직입니다.",
            "밀도와 끝면 사이 축방향 높이는 0보다 큽니다.",
            "끝면 반지름은 0 이상이고 적어도 하나는 0보다 큽니다. 두 반지름이 같으면 원통, 한쪽만 0이면 원뿔입니다.",
            "속이 빈 형상이나 구멍 및 부착 부품은 제외하며 endRadius1/2는 지름이 아니라 반지름입니다.",
        ],
        "inputs": {
            "density": _density(),
            "height": _length(),
            "endRadius1": _length(),
            "endRadius2": _length(),
        },
        "outputs": {"mass": _mass()},
        "calculate": _conical_frustum_mass,
    }
)
