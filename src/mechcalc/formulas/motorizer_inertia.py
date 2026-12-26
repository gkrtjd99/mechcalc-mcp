"""Inertia of a solid sphere and a solid conical frustum."""

from __future__ import annotations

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


def _mass():
    return _descriptor("mass", "kg")


def _length():
    return _descriptor("length", "m")


def _inertia():
    return _descriptor("inertia", "kg·m²")


def _moment_result(value, mass_value, expression):
    # Do not silently report zero when a non-zero mass and valid shape produce
    # a mathematically non-zero result smaller than the floating-point range.
    if not num.is_finite(value) or (mass_value > 0 and value == 0):
        raise num.InputRangeError("관성 결과를 유한한 양수로 표현할 수 없습니다.")
    return {
        "outputs": {"inertia": q("inertia", value, "kg·m²")},
        "calculation": {
            "steps": [
                {
                    "label": "mass moment of inertia",
                    "expression": expression,
                    "value": value,
                    "unit": "kg·m²",
                }
            ]
        },
    }


def _solid_sphere(inputs, _context=None):
    m = positive(qv(inputs, "mass", "mass"), "mass", True)
    r = positive(qv(inputs, "radius", "length"), "radius")
    # Reordering avoids squaring a huge radius before a small mass can scale it.
    value = (m * (0.4 * r)) * r
    return _moment_result(value, m, "2 m r² / 5")


register_formula(
    {
        "id": "mechanics.solid-sphere-inertia.v1",
        "title": "균일 중실 구의 중심축 질량관성",
        "titleEn": "Mass moment of inertia of a uniform solid sphere about a central axis",
        "domain": "공통 역학",
        "summary": "균일한 중실 구의 질량과 반지름으로 중심을 통과하는 축의 질량관성을 계산합니다.",
        "latex": r"J=\frac{2}{5}mr^2",
        "sourceIds": ["SRC-OPENSTAX-SOLID-SPHERE-01"],
        "contract": _contract,
        "assumptions": [
            "균일한 밀도의 중실 강체 구이며 중심을 지나는 축에 대한 관성입니다.",
            "radius는 지름이 아니라 구의 반지름이고 0보다 큽니다. 질량은 0 이상입니다.",
            "속이 빈 구, 편심 회전축과 부착 부품은 포함하지 않습니다.",
        ],
        "inputs": {"mass": _mass(), "radius": _length()},
        "outputs": {"inertia": _inertia()},
        "calculate": _solid_sphere,
    }
)


def _conical_frustum(inputs, _context=None):
    m = positive(qv(inputs, "mass", "mass"), "mass", True)
    r1 = positive(qv(inputs, "endRadius1", "length"), "endRadius1", True)
    r2 = positive(qv(inputs, "endRadius2", "length"), "endRadius2", True)
    R = num.nan_max(r1, r2)
    if R == 0:
        raise num.InputRangeError("두 끝면 반지름이 모두 0인 원뿔대는 계산할 수 없습니다.")
    t = num.div(num.nan_min(r1, r2), R)
    # (R^5-r^5)/(R^3-r^3) = R²(1+t+t²+t³+t⁴)/(1+t+t²).
    # This has the correct t=1 limit and avoids subtracting near-equal powers.
    t2 = t * t
    factor = 0.3 * (1 + t + t2 + t2 * t + t2 * t2) / (1 + t + t2)
    # Multiplication order avoids unnecessarily overflowing R² before scaling.
    value = (m * (factor * R)) * R
    return _moment_result(value, m, "(3m/10) × R² × (1+t+t²+t³+t⁴)/(1+t+t²); t=min(r1,r2)/R")


register_formula(
    {
        "id": "mechanics.solid-conical-frustum-axial-inertia.v1",
        "title": "균일 중실 직원뿔대의 대칭축 질량관성",
        "titleEn": "Mass moment of inertia of a uniform solid right conical frustum about its axis of symmetry",
        "domain": "공통 역학",
        "summary": "균일한 중실 직원뿔대의 질량과 양 끝 원의 반지름으로 길이방향 대칭축의 질량관성을 계산합니다.",
        "latex": r"J=\frac{3m}{10}\frac{R^5-r^5}{R^3-r^3}\quad(R\ne r),\qquad J=\frac{1}{2}mR^2\quad(R=r)",
        "sourceIds": ["SRC-ROCKWELL-CONICAL-FRUSTUM-01"],
        "contract": _contract,
        "assumptions": [
            "균일 밀도의 중실 직원뿔대이며 회전축은 두 원형 끝면의 중심을 잇는 길이방향 대칭축입니다.",
            "endRadius1과 endRadius2는 지름이 아닌 반지름이며 0 이상이고 둘 중 하나는 0보다 큽니다. 어느 쪽이 더 큰지는 무관합니다.",
            "두 반지름이 같으면 중실 원통, 한쪽만 0이면 중실 직원뿔의 극한을 사용합니다. 두 반지름이 모두 0인 퇴화 형상은 제외합니다.",
            "질량은 0 이상인 해당 부품 하나의 질량입니다. 속이 빈 형상·편심축·부착 부품은 포함하지 않습니다.",
        ],
        "inputs": {"mass": _mass(), "endRadius1": _length(), "endRadius2": _length()},
        "outputs": {"inertia": _inertia()},
        "calculate": _conical_frustum,
    }
)
