"""Conical knuckle limiting pressure, and allowable bolt tensile load."""

from __future__ import annotations

from .. import numeric as num
from .helpers import pressure_qv, q, qv, register_formula


def _quantity_descriptor(kind, unit, pressure_reference=None):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": pressure_reference, "required": True, "nullable": False,
        "when": None, "default": None, "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


_contract = {
    "schemaVersion": "fa.calc.graph-port-contract.v1",
    "status": "complete",
    "inputGroups": [],
}


def _conical_knuckle(inputs, _context=None):
    cone = pressure_qv(inputs, "coneAllowablePressure", "differential")
    knuckle = pressure_qv(inputs, "knuckleAllowablePressure", "differential")
    if cone < 0 or knuckle < 0:
        raise num.InputRangeError(
            "coneAllowablePressure and knuckleAllowablePressure must be at least 0."
        )
    pressure = num.nan_min(cone, knuckle)
    return {
        "outputs": {
            "twoPartLimitingPressure": q(
                "pressure", pressure, "Pa(d)", {"pressureReference": "differential"}
            )
        },
        "calculation": {
            "steps": [
                {
                    "label": "two-part limiting differential pressure",
                    "expression": "min(P_cone, P_knuckle)",
                    "value": pressure,
                    "unit": "Pa",
                }
            ]
        },
    }


# KTU master's project (2016), PDF p. 53, example using the minimum of
# separate cone and knuckle allowable pressures. This is an arithmetic selection,
# not an ASME pressure-vessel code calculation or design approval.
# https://epubl.ktu.edu/object/elaba:16249312/16249312.pdf
register_formula(
    {
        "id": "pressure.conical-knuckle-limiting-pressure.v1",
        "title": "원뿔 및 너클 두 부위의 제한 압력 선택",
        "titleEn": "Limiting pressure selection for cone and knuckle sections",
        "domain": "유체",
        "summary": "Selects the smaller of the already calculated allowable differential pressures for the cone and the knuckle.",
        "latex": r"P_{\mathrm{two\ parts}}=\min(P_{\mathrm{cone}},P_{\mathrm{knuckle}})",
        "sourceIds": ["SRC-KTU-TORICONICAL-MAWP-01"],
        "assumptions": [
            "Both inputs are differential pressures and must first be converted to the same pressure reference point and specified temperature. This calculation does not verify that the reference point and temperature are the same.",
            "The pressure limit of each part is a separately calculated and verified value. Only the limits of the two entered parts are considered together.",
            "Other parts, corrosion and hydrostatic head, operating conditions and applicable standards are not addressed; this is not the allowable pressure of the whole vessel or a judgement of design compliance.",
        ],
        "contract": _contract,
        "inputs": {
            "coneAllowablePressure": _quantity_descriptor("pressure", "Pa", "differential"),
            "knuckleAllowablePressure": _quantity_descriptor("pressure", "Pa", "differential"),
        },
        "outputs": {
            "twoPartLimitingPressure": _quantity_descriptor("pressure", "Pa", "differential")
        },
        "calculate": _conical_knuckle,
    }
)


def _bolt_tensile(inputs, _context=None):
    strength = qv(inputs, "referenceStrength", "stress")
    factor = qv(inputs, "safetyFactor", "ratio")
    area = qv(inputs, "effectiveTensileArea", "area")
    if strength < 0 or factor < 1 or area <= 0:
        raise num.InputRangeError(
            "Reference strength must be at least 0, safety factor at least 1, and effective area greater than 0."
        )
    stress = num.div(strength, factor)
    if not num.is_finite(stress) or (strength > 0 and stress == 0):
        raise num.InputRangeError("The allowable tensile stress is out of range.")
    load = stress * area
    if not num.is_finite(load) or (stress > 0 and load == 0):
        raise num.InputRangeError("The allowable tensile load is out of range.")
    return {
        "outputs": {
            "allowableTensileStress": q("stress", stress, "Pa"),
            "allowableTensileLoad": q("force", load, "N"),
        },
        "calculation": {
            "steps": [
                {
                    "label": "allowable tensile stress",
                    "expression": "sigma_allow = sigma_ref / SF",
                    "value": stress,
                    "unit": "Pa",
                },
                {
                    "label": "allowable axial tensile load",
                    "expression": "F_allow = sigma_allow As",
                    "value": load,
                    "unit": "N",
                },
            ]
        },
    }


# MISUMI FA 2014 P1-2297/2298, Strength of Bolt, Tensile Load Bolt:
# sigma_allow = sigma_reference / SF, allowable tensile force = sigma_allow As.
# https://uk.misumi-ec.com/pdf/fa/2014/P1_2297-2298_F80_EN.pdf
register_formula(
    {
        "id": "joint.bolt-axial-tensile-allowable-load.v1",
        "title": "볼트의 단순 축 인장 허용하중",
        "titleEn": "Bolt allowable load in simple axial tension",
        "domain": "체결",
        "summary": "Calculates the simple axial tensile allowable load from the selected reference strength, safety factor and effective tensile stress area.",
        "latex": r"\sigma_{\mathrm{allow}}=\frac{\sigma_{\mathrm{ref}}}{SF},\quad F_{\mathrm{allow}}=\sigma_{\mathrm{allow}} A_s",
        "sourceIds": ["SRC-MISUMI-BOLT-TENSILE-01"],
        "assumptions": [
            "The reference strength and safety factor are chosen by the user to suit the material, load type and applicable design standard. This function does not choose or check the type of strength or the validity of the safety factor.",
            "The effective tensile stress area is the actual effective section of the loaded threaded portion and is not automatically replaced by the nominal circular section.",
            "Simple axial tension equation. Preload, fatigue, stress concentration, eccentricity, shear, and failure of materials and joints must be reviewed separately; this result is not a design approval or a guaranteed value.",
            "SF must be at least 1. Whether the chosen value meets the applicable design standard must be checked separately.",
        ],
        "contract": _contract,
        "inputs": {
            "referenceStrength": _quantity_descriptor("stress", "Pa"),
            "safetyFactor": _quantity_descriptor("ratio", "1"),
            "effectiveTensileArea": _quantity_descriptor("area", "m²"),
        },
        "outputs": {
            "allowableTensileStress": _quantity_descriptor("stress", "Pa"),
            "allowableTensileLoad": _quantity_descriptor("force", "N"),
        },
        "calculate": _bolt_tensile,
    }
)
