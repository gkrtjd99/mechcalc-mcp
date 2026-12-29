"""Axial force from average stress, and fully restrained thermal stress."""

from __future__ import annotations

from .. import numeric as num
from .helpers import positive, q, qv, register_formula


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
        raise num.InputRangeError("The calculated axial force must be finite.")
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
        "summary": "Calculates uniaxial load from the cross-sectional mean normal stress and the cross-sectional area.",
        "latex": r"F=\sigma A",
        "sourceIds": ["SRC-DOE-AXIAL-STRESS-01"],
        "assumptions": [
            "Average normal stress, with the section perpendicular to the direction of the force. Local maximum stress, bending and shear are not calculated.",
            "The cross-sectional area definition used for the stress must match the input area. Stress and axial force are positive in tension and negative in compression.",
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
        raise num.InputRangeError("The calculated thermal stress must be finite.")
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
        "summary": "Calculates the magnitude of uniaxial thermal stress in a bar fully restrained at both ends under a uniform temperature change.",
        "latex": r"|\sigma|=E|\alpha\Delta T|",
        "sourceIds": ["SRC-DOE-THERMAL-STRESS-01"],
        "assumptions": [
            "Axial displacement at both ends is fully restrained, the temperature change is uniform and the material is linear elastic.",
            "The linear expansion coefficient is constant over the specified temperature change range. The temperature difference is not an absolute temperature.",
            "The result is the magnitude of thermal stress; the tension/compression direction, yielding, local restraint and temperature gradients must be assessed separately.",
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
