"""Axial force from average stress, and fully restrained thermal stress."""

from __future__ import annotations

from .. import numeric as num
from ..registry import register_formula
from .helpers import positive, q, qv


def _quantity_descriptor(kind, unit):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": None, "required": True,
        "nullable": False, "when": None, "default": None, "allowedValues": None,
        "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


CONTRACT_COMPLETE = {
    "schemaVersion": "fa.calc.graph-port-contract.v1",
    "status": "complete",
    "inputGroups": [],
}


def _axial_force(inputs, _context=None):
    stress = qv(inputs, "averageNormalStress", "stress")
    area = positive(qv(inputs, "crossSectionalArea", "area"), "crossSectionalArea")
    force = stress * area
    if not num.is_finite(force):
        raise num.InputRangeError("계산된 축력은 유한해야 합니다.")
    return {
        "outputs": {"axialForce": q("force", force, "N")},
        "calculation": {
            "numericExpression": f"F = {num.number_text(stress)} Pa × {num.number_text(area)} m² = {num.number_text(force)} N",
            "steps": [{"label": "axial force", "expression": "σ × A", "value": force, "unit": "N"}],
        },
    }


register_formula(
    {
        "id": "structure.axial-force-from-average-stress.v1",
        "title": "단축 평균 법선응력으로부터 축력",
        "titleEn": "Axial force from uniaxial average normal stress",
        "domain": "구조",
        "summary": "단면 평균 법선응력과 단면적으로 단축 하중을 계산합니다.",
        "latex": r"F=\sigma A",
        "sourceIds": ["SRC-DOE-AXIAL-STRESS-01"],
        "assumptions": [
            "평균 법선응력이며 단면은 힘의 방향에 수직입니다. 국부 최대응력이나 굽힘·전단은 계산하지 않습니다.",
            "응력에 사용한 단면적 정의와 입력 단면적이 일치해야 합니다. 응력과 축력은 인장 양수, 압축 음수입니다.",
        ],
        "contract": dict(CONTRACT_COMPLETE),
        "inputs": {
            "averageNormalStress": _quantity_descriptor("stress", "Pa"),
            "crossSectionalArea": _quantity_descriptor("area", "m²"),
        },
        "outputs": {"axialForce": _quantity_descriptor("force", "N")},
        "calculate": _axial_force,
    }
)


def _thermal_stress(inputs, _context=None):
    modulus = positive(qv(inputs, "elasticModulus", "stress"), "elasticModulus")
    alpha = qv(inputs, "expansionCoefficient", "linearThermalExpansion")
    delta = qv(inputs, "temperatureChange", "temperatureDifference")
    stress = modulus * abs(alpha * delta)
    if not num.is_finite(stress):
        raise num.InputRangeError("계산된 열응력은 유한해야 합니다.")
    return {
        "outputs": {"thermalStressMagnitude": q("stress", stress, "MPa")},
        "calculation": {
            "numericExpression": f"|σ| = {num.number_text(modulus)} Pa × |{num.number_text(alpha)} /K × {num.number_text(delta)} K| = {num.number_text(stress)} Pa",
            "steps": [
                {
                    "label": "thermal stress magnitude",
                    "expression": "E × |α ΔT|",
                    "value": stress,
                    "unit": "Pa",
                }
            ],
        },
    }


register_formula(
    {
        "id": "structure.fully-restrained-thermal-stress.v1",
        "title": "완전 구속 막대의 열응력 크기",
        "titleEn": "Thermal stress magnitude in a fully restrained bar",
        "domain": "구조",
        "summary": "균일 온도 변화로 양끝이 완전히 구속된 막대의 단축 열응력 크기를 계산합니다.",
        "latex": r"|\sigma|=E|\alpha\Delta T|",
        "sourceIds": ["SRC-DOE-THERMAL-STRESS-01"],
        "assumptions": [
            "양끝의 축방향 변위가 완전히 구속되고, 온도 변화는 균일하며 재료는 선형 탄성입니다.",
            "선팽창계수는 지정된 온도 변화 범위의 일정한 값입니다. 온도차는 절대온도가 아닙니다.",
            "결과는 열응력의 크기이며 인장·압축 방향과 항복, 국부 구속 및 온도 구배는 별도로 평가해야 합니다.",
        ],
        "contract": dict(CONTRACT_COMPLETE),
        "inputs": {
            "elasticModulus": _quantity_descriptor("stress", "Pa"),
            "expansionCoefficient": _quantity_descriptor("linearThermalExpansion", "1/K"),
            "temperatureChange": _quantity_descriptor("temperatureDifference", "K"),
        },
        "outputs": {"thermalStressMagnitude": _quantity_descriptor("stress", "Pa")},
        "calculate": _thermal_stress,
    }
)
