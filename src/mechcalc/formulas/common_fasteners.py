"""Nominal and effective tightening torque of a fastener."""

from __future__ import annotations

from .. import numeric as num
from .helpers import positive, q, qv, register_formula


def _quantity_descriptor(kind, unit):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": None, "required": True, "nullable": False,
        "when": None, "default": None, "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _effective_torque(inputs, _context=None):
    preload = positive(qv(inputs, "nominalInitialPreload", "force"), "nominalInitialPreload", True)
    factor = positive(qv(inputs, "nutFactor", "ratio"), "nutFactor")
    diameter = positive(qv(inputs, "nominalDiameter", "length"), "nominalDiameter")
    result = factor * preload * diameter
    if not num.is_finite(result):
        raise num.InputRangeError("The calculated effective torque must be finite.")
    return {
        "outputs": {"nominalEffectiveTorque": q("torque", result, "N·m")},
        "calculation": {
            "steps": [
                {
                    "label": "nominal effective torque",
                    "expression": "T_eff = K_nom P_pi,nom D",
                    "value": result,
                    "unit": "N·m",
                }
            ],
        },
    }


# NASA-STD-5020B, Appendix A.2, Eq. (24), algebraically solved for effective torque.
register_formula(
    {
        "id": "joint.fastener-nominal-effective-torque.v1",
        "title": "볼트 공칭 평균 예압의 유효 조임 토크 추정",
        "titleEn": "Estimated effective tightening torque for nominal mean bolt preload",
        "domain": "체결",
        "summary": "Estimates the effective torque corresponding to the nominal mean initial preload from the specified nut factor and nominal diameter.",
        "latex": r"T_{\mathrm{eff}}=K_{\mathrm{nom}}P_{\mathrm{pi,nom}}D",
        "sourceIds": ["SRC-NASA-FASTENER-TORQUE-01"],
        "assumptions": [
            "The input preload is the nominal mean initial preload, not the guaranteed minimum preload.",
            "Knom is the positive nut factor specified for the given fastening condition. In the NASA definition, 1/Knom is the mean of 1/K.",
            "Torque is the effective torque. If a separate running torque exists, it is not assumed to equal the installation torque.",
            "The torque–preload relationship actually has a distribution, and the linear equation is an approximation. The nut factor and scatter must be confirmed by testing.",
            "This calculation does not assess minimum preload assurance, joint adequacy or design approval.",
        ],
        "contract": {
            "schemaVersion": "fa.calc.graph-port-contract.v1",
            "status": "complete",
            "inputGroups": [],
        },
        "inputs": {
            "nominalInitialPreload": _quantity_descriptor("force", "N"),
            "nutFactor": _quantity_descriptor("ratio", "1"),
            "nominalDiameter": _quantity_descriptor("length", "m"),
        },
        "outputs": {"nominalEffectiveTorque": _quantity_descriptor("torque", "N·m")},
        "calculate": _effective_torque,
    }
)
