"""Guide friction of a horizontal linear motor axis."""

from __future__ import annotations

from .. import numeric as num
from ..registry import register_formula
from .helpers import q, qv


def _quantity_descriptor(kind, unit):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": None,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _guide_friction(inputs, _context=None):
    load_mass = qv(inputs, "loadMass", "mass")
    primary_mass = qv(inputs, "movingPrimaryMass", "mass")
    gravity = qv(inputs, "gravity", "acceleration")
    magnetic = qv(inputs, "magneticAttractionForce", "force")
    coefficient = qv(inputs, "frictionCoefficient", "ratio")
    if load_mass < 0 or primary_mass < 0 or gravity <= 0 or magnetic < 0 or coefficient < 0:
        raise num.InputRangeError("질량·흡인력·마찰계수는 0 이상이고 중력가속도는 양수여야 합니다.")
    moving_mass = load_mass + primary_mass
    weight = moving_mass * gravity
    normal_force = weight + magnetic
    friction_force = coefficient * normal_force
    if (
        not all(
            num.is_finite(value) for value in [moving_mass, weight, normal_force, friction_force]
        )
        or (moving_mass > 0 and weight == 0)
        or (coefficient > 0 and normal_force > 0 and friction_force == 0)
    ):
        raise num.InputRangeError("법선 하중 또는 마찰력 결과를 유한하게 표현할 수 없습니다.")
    return {
        "outputs": {
            "normalForce": q("force", normal_force, "N"),
            "frictionForce": q("force", friction_force, "N"),
        },
        "calculation": {
            "steps": [
                {
                    "label": "normal load",
                    "expression": "N=(mL+mP)g+FD",
                    "value": normal_force,
                    "unit": "N",
                },
                {
                    "label": "guide friction",
                    "expression": "FR=mu N",
                    "value": friction_force,
                    "unit": "N",
                },
            ]
        },
    }


# SEW-EURODRIVE SL2 Synchronous Linear Motors, 2008, section 3.4.2.
register_formula(
    {
        "id": "mechanics.horizontal-linear-motor-guide-friction.v1",
        "title": "수평 리니어모터 안내면 마찰력",
        "titleEn": "Guide friction force of a horizontal linear motor",
        "domain": "공통 역학",
        "summary": "수평 가이드의 이동 질량과 자기 흡인력을 법선 하중에 합산하여 마찰력의 크기를 계산합니다.",
        "latex": r"F_R=\mu\left[(m_L+m_P)g+F_D\right]",
        "sourceIds": ["SRC-SEW-SL2-GUIDE-FRICTION-01"],
        "assumptions": [
            "가이드는 수평이며 모터 2차측은 고정되고 1차측은 가이드를 따라 이동합니다.",
            "자기 흡인력은 중력 법선 하중과 같은 방향으로 가이드를 누르는 크기이며 이동 질량에는 포함하지 않습니다.",
            "입력 마찰계수는 실제 가이드의 값입니다. 결과는 미끄럼 저항의 크기로, 운동 방향은 따로 적용합니다.",
            "추가 이송 저항, 케이블 항력, 외력 및 가감속력은 포함하지 않습니다. 자기 흡인력을 별도 마찰이나 법선 하중에 중복 반영하지 않습니다.",
        ],
        "contract": {
            "schemaVersion": "fa.calc.graph-port-contract.v1",
            "status": "complete",
            "inputGroups": [],
        },
        "inputs": {
            "loadMass": _quantity_descriptor("mass", "kg"),
            "movingPrimaryMass": _quantity_descriptor("mass", "kg"),
            "gravity": _quantity_descriptor("acceleration", "m/s²"),
            "magneticAttractionForce": _quantity_descriptor("force", "N"),
            "frictionCoefficient": _quantity_descriptor("ratio", "1"),
        },
        "outputs": {
            "normalForce": _quantity_descriptor("force", "N"),
            "frictionForce": _quantity_descriptor("force", "N"),
        },
        "calculate": _guide_friction,
    }
)
