"""ASME 2025 cylindrical and spherical shell pressure terms."""

from __future__ import annotations

from .. import numeric as num
from .confirmed_scalar import confirmation_gate, confirmed_text
from .helpers import q, qv, register_formula


def _quantity_descriptor(kind, unit, pressure_reference=None):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": pressure_reference,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _shape_descriptor():
    return {
        "type": "text", "kind": None, "unit": None, "pressureReference": None,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": ["spherical_shell", "hemispherical_head"],
        "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


_inputs = {
    "allowableStress": _quantity_descriptor("stress", "Pa"),
    "jointOrLigamentEfficiency": _quantity_descriptor("ratio", "1"),
    "insideRadius": _quantity_descriptor("length", "m"),
    "effectiveThickness": _quantity_descriptor("length", "m"),
}
_CONDITIONS = (
    "The shape, material, design temperature and effective thickness are those of the code "
    "clause used, and the clause's other conditions of application hold."
)
_output = {"pressureTerm": _quantity_descriptor("pressure", "Pa", "differential")}
_contract = {
    "schemaVersion": "fa.calc.graph-port-contract.v1",
    "status": "complete",
    "inputGroups": [],
}
_common_assumptions = [
    "This is the pressure term for the relevant part under internal pressure in ASME BPVC VIII-1 2025 edition. It is not an approval for all loads or for the design, inspection or operation of the whole pressure vessel.",
    "Allowable stress is the value for the material and design temperature concerned, and efficiency is the smaller applicable value of the joint efficiency and the ligament efficiency between openings.",
    "The effective thickness is the thickness used for pressure resistance, with applicable allowances such as corrosion and machining accounted for. The radius is the inside radius of the part concerned.",
    "Shear, nozzles and openings, external forces, external pressure, joint details, other geometries and the remaining requirements of the applicable code are reviewed separately. The user must confirm the conditions of application.",
]


def _read_common(args):
    stress = qv(args, "allowableStress", "stress")
    efficiency = qv(args, "jointOrLigamentEfficiency", "ratio")
    radius = qv(args, "insideRadius", "length")
    thickness = qv(args, "effectiveThickness", "length")
    if stress <= 0 or efficiency <= 0 or efficiency > 1 or radius <= 0 or thickness < 0:
        raise num.InputRangeError(
            "Allowable stress and inside radius must be positive, effective thickness must be at least 0, and efficiency must satisfy 0<E≤1."
        )
    ratio = num.div(thickness, radius)
    strength = stress * efficiency
    if (
        not num.is_finite(ratio)
        or (thickness > 0 and ratio == 0)
        or not num.is_finite(strength)
        or strength <= 0
    ):
        raise num.InputRangeError(
            "The thickness ratio or the product of allowable stress and efficiency is not finite."
        )
    return ratio, strength, thickness


def _calculate(args, config):
    ratio, strength, thickness = _read_common(args)
    if config.get("shape"):
        shape = confirmed_text(args.get("componentShape"))
        if shape not in ["spherical_shell", "hemispherical_head"]:
            raise num.InputRangeError(
                "componentShape must be spherical_shell or hemispherical_head."
            )
    denominator = 1 + config["coefficient"] * ratio
    if not num.is_finite(denominator) or denominator <= 0:
        raise num.InputRangeError(
            "The denominator of the pressure term must be finite and greater than 0."
        )
    factor = num.div(config["multiplier"] * ratio, denominator)
    if not num.is_finite(factor) or (thickness > 0 and factor == 0):
        raise num.InputRangeError("The pressure ratio is not finite.")
    # ASME states each thickness condition OR the corresponding pressure limit.
    # factor is the pressure term divided by S*E, so both sides of the
    # pressure condition are compared without overflow in S*E*limit.
    if not (ratio <= config["thicknessLimit"] or factor <= config["pressureLimit"]):
        raise num.InputRangeError("Outside the thickness or pressure limits of this clause.")
    pressure = strength * factor
    if not num.is_finite(pressure) or (factor > 0 and pressure == 0):
        raise num.InputRangeError("The pressure term is not finite.")
    return {
        "outputs": {
            "pressureTerm": q("pressure", pressure, "Pa(d)", {"pressureReference": "differential"})
        },
        "calculation": {
            "steps": [
                {
                    "label": config["stepLabel"],
                    "expression": config["expression"],
                    "value": pressure,
                    "unit": "Pa",
                }
            ]
        },
    }


def _make_calculate(config):
    def calculate(args, _context=None):
        return _calculate(args, config)

    return calculate


for _config in [
    {
        "id": "pressure.asme-2025-cylindrical-hoop-term.v1",
        "title": "ASME 2025 원통 쉘 원주응력 압력항",
        "titleEn": "ASME 2025 cylindrical shell circumferential stress pressure term",
        "latex": r"P_c=\frac{SEt}{R+0.6t}",
        "expression": "P_c = SEt / (R+0.6t)",
        "sourceIds": ["SRC-ASME-2025-UG27-01"],
        "coefficient": 0.6,
        "multiplier": 1,
        "thicknessLimit": 0.5,
        "pressureLimit": 0.385,
        "stepLabel": "UG-27(c)(1) circumferential stress pressure term",
        "shapeAssumption": "Uses the efficiency of the longitudinal joint or opening ligament associated with the circumferential stress of a cylindrical shell.",
    },
    {
        "id": "pressure.asme-2025-cylindrical-longitudinal-term.v1",
        "title": "ASME 2025 원통 쉘 길이응력 압력항",
        "titleEn": "ASME 2025 cylindrical shell longitudinal stress pressure term",
        "latex": r"P_l=\frac{2SEt}{R-0.4t}",
        "expression": "P_l = 2SEt / (R-0.4t)",
        "sourceIds": ["SRC-ASME-2025-UG27-01"],
        "coefficient": -0.4,
        "multiplier": 2,
        "thicknessLimit": 0.5,
        "pressureLimit": 1.25,
        "stepLabel": "UG-27(c)(2) longitudinal stress pressure term",
        "shapeAssumption": "Uses the efficiency of the circumferential joint or opening ligament associated with the longitudinal stress of a cylindrical shell. The circumferential stress term is also evaluated separately.",
    },
    {
        "id": "pressure.asme-2025-spherical-or-hemispherical-term.v1",
        "title": "ASME 2025 구형 쉘·반구형 헤드 압력항",
        "titleEn": "ASME 2025 spherical shell / hemispherical head pressure term",
        "latex": r"P_s=\frac{2SEt}{R+0.2t}",
        "expression": "P_s = 2SEt / (R+0.2t)",
        "sourceIds": ["SRC-ASME-2025-UG27-01", "SRC-ASME-2025-UG32-01"],
        "coefficient": 0.2,
        "multiplier": 2,
        "thicknessLimit": 0.356,
        "pressureLimit": 0.665,
        "shape": True,
        "stepLabel": "UG-27(d) sphere or UG-32(e) hemispherical head pressure term",
        "shapeAssumption": "Only complete spherical shells or hemispherical heads concave to pressure are supported. The radius of a hemispherical head is the inside crown radius.",
    },
]:
    register_formula(
        confirmation_gate(
            {
                "id": _config["id"],
                "title": _config["title"],
                "titleEn": _config["titleEn"],
                "domain": "압력 용기",
                "latex": _config["latex"],
                "summary": "This is the internal pressure-difference calculation term for one part under the ASME 2025 edition.",
                "sourceIds": _config["sourceIds"],
                "contract": _contract,
                "assumptions": [*_common_assumptions, _config["shapeAssumption"]],
                "inputs": {
                    **_inputs,
                    **({"componentShape": _shape_descriptor()} if _config.get("shape") else {}),
                },
                "outputs": _output,
                "calculate": _make_calculate(_config),
            },
            "conditionsConfirmed",
            _CONDITIONS,
        )
    )
