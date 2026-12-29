"""Minimum fastener count for friction-slip and single-shear joints."""

from __future__ import annotations

from fractions import Fraction

from .. import numeric as num
from .helpers import ceil_count, q, qv, register_formula


def _quantity_descriptor(kind, unit):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": None, "required": True, "nullable": False,
        "when": None, "default": None, "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


_contract = {
    "schemaVersion": "fa.calc.graph-port-contract.v1",
    "status": "complete",
    "inputGroups": [],
}


def _ceil_count_of_product_ratio(a, b, c, d):
    """ceil(a b / (c d)) with a ratio within a relative 1e-9 of an integer taken as that integer."""
    if not all(num.is_finite(v) and v > 0 for v in [a, b, c, d]):
        raise num.InputRangeError(
            "The load, factor and resistance inputs must all be finite and greater than 0."
        )
    # Exact rational of the IEEE-754 inputs, so only the snap tolerance decides integer edges.
    ratio = (Fraction(a) * Fraction(b)) / (Fraction(c) * Fraction(d))
    count = ceil_count(ratio)
    if count < 1 or count > num.MAX_SAFE_INTEGER:
        raise num.InputRangeError(
            "The required fastener count is too large to represent as a safe positive integer."
        )
    return float(count)


def _friction_slip(inputs, _context=None):
    load = qv(inputs, "jointLimitShearLoad", "force")
    factor = qv(inputs, "slipSafetyFactor", "ratio")
    friction = qv(inputs, "frictionCoefficient", "ratio")
    preload = qv(inputs, "minimumPreloadPerFastener", "force")
    if factor < 1:
        raise num.InputRangeError("slipSafetyFactor must be at least 1.")
    count = _ceil_count_of_product_ratio(load, factor, friction, preload)
    return {
        "outputs": {"minimumFasteners": q("count", count, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "minimum fastener count for joint slip",
                    "expression": "ceil(FS P_sL / (mu P_p_min))",
                    "value": count,
                    "unit": "1",
                }
            ]
        },
    }


# NASA-STD-5020A w/Change 1, Appendix A.10 Eq.(85), solved for n_f at MS>=0.
# https://www.nasa.gov/wp-content/uploads/2018/01/nasa-std-5020a_w-chg_1_nasa_fastener_standards.pdf
register_formula(
    {
        "id": "joint.friction-slip-minimum-fasteners.v1",
        "title": "단일 접촉면 미끄럼 방지를 위한 최소 볼트 수",
        "titleEn": "Minimum bolt count to prevent slip at a single friction interface",
        "domain": "체결",
        "summary": "The number of bolts for which the friction slip margin, using the minimum preload at a single interface, is at least 0.",
        "latex": r"n_{\min}=\left\lceil\frac{FS\,P_{\mathrm{sL}}}{\mu P_{p,\min}}\right\rceil",
        "sourceIds": ["SRC-NASA-FASTENERS-5020A-01"],
        "assumptions": [
            "A single friction interface; enter the minimum residual preload of fasteners of the same size and nominal preload. The value is the minimum preload for one individual fastener.",
            "The total limit shear load of the joint passes through the centroid of the bolt pattern, and there is no external tensile load or moment due to eccentricity.",
            "FS is a safety factor of at least 1, chosen by the user to suit the failure modes affected by slip. It has not yet been applied to the load.",
            "Select the friction coefficient on a justified basis according to the contact materials, lubrication, surface, contamination and joint conditions. Do not confuse the number of friction interfaces with the number of bolts.",
            "Calculates only this simple criterion for slip. Other limits such as joint separation, plate and bolt failure, fatigue and preload loss, and design approval, are dealt with separately.",
            "The bolt count rounds up the ratio of the inputs converted to canonical units. If the ratio is within a relative error of 1e-9 of an integer, the difference is treated as floating-point rounding error and that integer is used.",
        ],
        "contract": _contract,
        "inputs": {
            "jointLimitShearLoad": _quantity_descriptor("force", "N"),
            "slipSafetyFactor": _quantity_descriptor("ratio", "1"),
            "frictionCoefficient": _quantity_descriptor("ratio", "1"),
            "minimumPreloadPerFastener": _quantity_descriptor("force", "N"),
        },
        "outputs": {"minimumFasteners": _quantity_descriptor("count", "1")},
        "calculate": _friction_slip,
    }
)


def _single_shear(inputs, _context=None):
    load = qv(inputs, "jointLimitShearLoad", "force")
    factor = qv(inputs, "ultimateAndFittingFactor", "ratio")
    strength = qv(inputs, "ultimateShearStrength", "stress")
    area = qv(inputs, "fastenerShearArea", "area")
    if factor < 1:
        raise num.InputRangeError("ultimateAndFittingFactor must be at least 1.")
    count = _ceil_count_of_product_ratio(load, factor, strength, area)
    return {
        "outputs": {"minimumFasteners": q("count", count, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "minimum fastener count for single shear",
                    "expression": "ceil(SF V / (F_su A_s))",
                    "value": count,
                    "unit": "1",
                }
            ]
        },
    }


# NASA-STD-5020A w/Change 1 §4.4.1 Eqs.(12–14); simple single-shear
# equally shared total load derived by solving the nonnegative margin for n.
register_formula(
    {
        "id": "joint.single-shear-minimum-fasteners.v1",
        "title": "균등분담 단일 전단면의 최소 볼트 수",
        "titleEn": "Minimum bolt count in single shear with equal load sharing",
        "domain": "체결",
        "summary": "Calculates the required number of bolts assuming identical bolts share the shear limit load equally.",
        "latex": r"n_{\min}=\left\lceil\frac{SF\,V}{F_{\mathrm{su}} A_s}\right\rceil",
        "sourceIds": ["SRC-NASA-FASTENERS-5020A-01"],
        "assumptions": [
            "Each bolt has one shear plane, and identical bolts must share the total joint load equally. Eccentricity, clearance, joint stiffness or load redistribution can invalidate this assumption.",
            "V is the total limit shear load on the joint before factors are applied, and SF is the product of the applicable ultimate safety factor and the fitting factor, at least 1.",
            "F_su is the allowable ultimate shear strength of the fastener material, not yet divided by the design safety factor to be applied. If a value that already includes a design safety factor is entered, SF must not be applied a second time.",
            "A_s is the actual area of each bolt at the shear plane. If threads lie in the shear plane, use the area at the minor thread diameter; if the smooth shank lies there, use that shank cross-section.",
            "Limited to the single shear failure criterion; bearing, plate rupture, interaction with tension, bending, fatigue and approval of the overall joint design are not assessed.",
            "The bolt count rounds up the ratio of the inputs converted to canonical units. If the ratio is within a relative error of 1e-9 of an integer, the difference is treated as floating-point rounding error and that integer is used.",
        ],
        "contract": _contract,
        "inputs": {
            "jointLimitShearLoad": _quantity_descriptor("force", "N"),
            "ultimateAndFittingFactor": _quantity_descriptor("ratio", "1"),
            "ultimateShearStrength": _quantity_descriptor("stress", "Pa"),
            "fastenerShearArea": _quantity_descriptor("area", "m²"),
        },
        "outputs": {"minimumFasteners": _quantity_descriptor("count", "1")},
        "calculate": _single_shear,
    }
)
