"""ASME 2025 hemispherical head thickness term."""

from __future__ import annotations

from .. import numeric as num
from ..registry import register_formula
from .confirmed_scalar import is_explicitly_confirmed
from .helpers import pressure_qv, q, qv


def _quantity_descriptor(kind, unit, pressure_reference=None):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": pressure_reference,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _confirmed_descriptor():
    return {
        "type": "boolean", "kind": None, "unit": None, "pressureReference": None,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": [True], "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _hemispherical_thickness(inputs, _context=None):
    pressure = pressure_qv(inputs, "internalPressureDifference", "differential")
    radius = qv(inputs, "insideCrownRadius", "length")
    stress = qv(inputs, "allowableStress", "stress")
    efficiency = qv(inputs, "jointOrLigamentEfficiency", "ratio")
    if not is_explicitly_confirmed(inputs.get("conditionsConfirmed")):
        raise num.InputRangeError("반구형 헤드와 해당 재료·판본·효율·내압 조건을 확인해야 합니다.")
    if pressure < 0 or radius <= 0 or stress <= 0 or efficiency <= 0 or efficiency > 1:
        raise num.InputRangeError(
            "내부 차압은 0 이상, 반경·허용응력은 양수, 효율은 0<E≤1이어야 합니다."
        )
    strength = stress * efficiency
    if not num.is_finite(strength) or strength <= 0:
        raise num.InputRangeError("허용응력과 효율의 곱을 유한한 양수로 표현할 수 없습니다.")
    normalized_pressure = num.div(pressure, strength)
    if not num.is_finite(normalized_pressure) or (pressure > 0 and normalized_pressure == 0):
        raise num.InputRangeError("압력과 허용응력의 비율을 유한하게 표현할 수 없습니다.")
    denominator = 2 - 0.2 * normalized_pressure
    if not num.is_finite(denominator) or denominator <= 0:
        raise num.InputRangeError("2SE−0.2P 분모는 양수여야 합니다.")
    thickness_ratio = num.div(normalized_pressure, denominator)
    if not num.is_finite(thickness_ratio) or (pressure > 0 and thickness_ratio == 0):
        raise num.InputRangeError("두께와 반경의 비율을 유한하게 표현할 수 없습니다.")
    # The standard uses thickness <= 0.356R OR pressure <= 0.665SE.
    # Nondimensional comparison avoids overflow in 0.665*S*E or 0.356*R.
    if not (thickness_ratio <= 0.356 or normalized_pressure <= 0.665):
        raise num.InputRangeError("UG-32(e)의 두께 또는 압력 적용 범위를 벗어났습니다.")
    thickness = radius * thickness_ratio
    if (
        not num.is_finite(thickness)
        or (pressure > 0 and thickness == 0)
        or not num.is_finite(thickness * 1000)
    ):
        raise num.InputRangeError("두께항을 유한하게 표현할 수 없습니다.")
    return {
        "outputs": {"effectiveThicknessTerm": q("length", thickness, "mm")},
        "calculation": {
            "steps": [
                {
                    "label": "UG-32(e) hemispherical-head pressure thickness term",
                    "expression": "t = P R / (2 S E - 0.2 P)",
                    "value": thickness,
                    "unit": "m",
                }
            ]
        },
    }


# ASME BPVC VIII-1 2025, UG-32(e), hemispherical head, equation (3).
register_formula(
    {
        "id": "pressure.asme-2025-hemispherical-thickness-term.v1",
        "title": "ASME 2025 반구형 헤드 내부압력 유효 두께항",
        "titleEn": "ASME 2025 hemispherical head internal pressure effective thickness term",
        "domain": "압력 용기",
        "summary": "Calculates one term of the effective thickness for internal pressure on a hemispherical head; overall pressure vessel compliance is not assessed.",
        "latex": r"t=\frac{PR}{2SE-0.2P}",
        "sourceIds": ["SRC-ASME-2025-UG32-01"],
        "assumptions": [
            "Calculates only the thickness term due to internal differential pressure for a hemispherical head with pressure on the concave side, per ASME BPVC VIII-1 2025 edition UG-32(e).",
            "R is the inside crown radius of the hemispherical head. Do not apply it to a full sphere, to ellipsoidal or torispherical heads, or to loads in other directions.",
            "Allowable stress corresponds to the design temperature and material, and efficiency is the smaller applicable value for the joint or opening ligament concerned.",
            "The result is the minimum effective thickness term for pressure. Corrosion and wear allowances, manufacturing minimum thickness, other loads, openings, joints, shear and other rules are dealt with separately.",
            "Check the clause-specific applicability for thickness or pressure, the meaning and edition of the input values, and the conditions of the head. This does not imply approval of the design, inspection or operation of the whole vessel.",
        ],
        "contract": {
            "schemaVersion": "fa.calc.graph-port-contract.v1",
            "status": "complete",
            "inputGroups": [],
        },
        "inputs": {
            "internalPressureDifference": _quantity_descriptor("pressure", "Pa", "differential"),
            "insideCrownRadius": _quantity_descriptor("length", "m"),
            "allowableStress": _quantity_descriptor("stress", "Pa"),
            "jointOrLigamentEfficiency": _quantity_descriptor("ratio", "1"),
            "conditionsConfirmed": _confirmed_descriptor(),
        },
        "outputs": {"effectiveThicknessTerm": _quantity_descriptor("length", "m")},
        "calculate": _hemispherical_thickness,
    }
)
