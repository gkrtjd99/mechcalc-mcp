"""Guide friction of a horizontal linear motor axis."""

from __future__ import annotations

from .. import numeric as num
from .helpers import q, qv, register_formula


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
        raise num.InputRangeError(
            "Mass, attraction force and friction coefficient must be at least 0, and gravitational acceleration must be positive."
        )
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
        raise num.InputRangeError("The normal load or friction force is not finite.")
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
        "summary": "Calculates the friction force magnitude by adding the moving mass and the magnetic attraction force of a horizontal guide to the normal load.",
        "latex": r"F_R=\mu\left[(m_L+m_P)g+F_D\right]",
        "sourceIds": ["SRC-SEW-SL2-GUIDE-FRICTION-01"],
        "assumptions": [
            "The guide is horizontal; the motor secondary is fixed and the primary moves along the guide.",
            "The magnetic attraction force is the magnitude pressing the guide in the same direction as the gravitational normal load and is not included in the moving mass.",
            "The input friction coefficient is that of the actual guide. The result is the magnitude of the sliding resistance; the direction of motion is applied separately.",
            "Additional feed resistance, cable drag, external forces and acceleration and deceleration forces are not included. The magnetic attraction force is not counted again as separate friction or normal load.",
            "gravity defaults to the standard 9.80665 m/s².",
        ],
        "contract": {
            "schemaVersion": "fa.calc.graph-port-contract.v1",
            "status": "complete",
            "inputGroups": [],
        },
        "inputs": {
            "loadMass": _quantity_descriptor("mass", "kg"),
            "movingPrimaryMass": _quantity_descriptor("mass", "kg"),
            "gravity": {
                **_quantity_descriptor("acceleration", "m/s²"),
                "required": False,
                "default": {"kind": "literal", "value": 9.80665},
            },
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
