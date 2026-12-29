"""Mass of a rectangular solid and a solid conical frustum."""

from __future__ import annotations

import math

from .. import numeric as num
from .helpers import positive, q, qv, register_formula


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


def _density():
    return _descriptor("density", "kg/m³")


def _length():
    return _descriptor("length", "m")


def _mass():
    return _descriptor("mass", "kg")


def _positive_product(factors):
    """Positive factors kept as normalized powers of two to avoid intermediate over/underflow."""
    mantissa = 1.0
    exponent = 0
    for value in factors:
        if not num.is_finite(value) or value <= 0:
            raise num.InputRangeError("The mass inputs must be finite positive numbers.")
        # log2(MAX_VALUE) can round to 1024 even though the value is finite.
        e = min(1023, math.floor(num.log2(value)))
        mantissa *= value / num.pow(2, e)
        exponent += e
        while mantissa >= 2:
            mantissa /= 2
            exponent += 1
        while mantissa < 1:
            mantissa *= 2
            exponent -= 1
    if exponent > 1023 or exponent < -1075:
        raise num.InputRangeError("The mass is not a finite positive number.")
    # Scale from the minimum normal power when exponent is subnormal; 2^-1075
    # alone would round to zero before the mantissa can be applied.
    result = (
        num.pow(2, -1022) * (mantissa * num.pow(2, exponent + 1022))
        if exponent < -1022
        else mantissa * num.pow(2, exponent)
    )
    if not num.is_finite(result) or result == 0:
        raise num.InputRangeError("The mass is not a finite positive number.")
    return result


def _result(value, expression):
    return {
        "outputs": {"mass": q("mass", value, "kg")},
        "calculation": {
            "steps": [{"label": "mass", "expression": expression, "value": value, "unit": "kg"}]
        },
    }


def _rectangular_solid(inputs, _context=None):
    rho = positive(qv(inputs, "density", "density"), "density")
    a = positive(qv(inputs, "width", "length"), "width")
    b = positive(qv(inputs, "length", "length"), "length")
    c = positive(qv(inputs, "thickness", "length"), "thickness")
    return _result(_positive_product([rho, a, b, c]), "ρ × width × length × thickness")


register_formula(
    {
        "id": "mechanics.rectangular-solid-mass.v1",
        "title": "균일 중실 직육면체의 질량",
        "titleEn": "Mass of a uniform solid rectangular block",
        "domain": "공통 역학",
        "summary": "Calculates the mass of one solid rectangular cuboid from uniform density and three mutually perpendicular edge lengths.",
        "latex": r"m=\rho abc",
        "sourceIds": ["SRC-NASA-VOLUME-01", "SRC-NIST-MASS-DENSITY-01"],
        "contract": _contract,
        "assumptions": [
            "A solid rectangular cuboid of uniform density; holes, cut faces, attachments and dissimilar materials are excluded.",
            "Density and the three mutually perpendicular edge lengths are all greater than 0.",
        ],
        "inputs": {
            "density": _density(),
            "width": _length(),
            "length": _length(),
            "thickness": _length(),
        },
        "outputs": {"mass": _mass()},
        "calculate": _rectangular_solid,
    }
)


def _conical_frustum_mass(inputs, _context=None):
    rho = positive(qv(inputs, "density", "density"), "density")
    h = positive(qv(inputs, "height", "length"), "height")
    r1 = positive(qv(inputs, "endRadius1", "length"), "endRadius1", True)
    r2 = positive(qv(inputs, "endRadius2", "length"), "endRadius2", True)
    R = num.nan_max(r1, r2)
    if R == 0:
        raise num.InputRangeError("A frustum needs at least one end radius greater than 0.")
    t = num.div(num.nan_min(r1, r2), R)
    coefficient = (math.pi / 3) * (1 + t + t * t)
    return _result(_positive_product([rho, h, R, R, coefficient]), "ρπh(R²+Rr+r²)/3")


register_formula(
    {
        "id": "mechanics.solid-conical-frustum-mass.v1",
        "title": "균일 중실 직원뿔대의 질량",
        "titleEn": "Mass of a uniform solid right conical frustum",
        "domain": "공통 역학",
        "summary": "Calculates the mass of one solid right circular frustum from uniform density, height and the radii of both end faces.",
        "latex": r"m=\frac{\rho\pi h}{3}\left(R^2+Rr+r^2\right)",
        "sourceIds": ["SRC-NASA-VOLUME-01", "SRC-NIST-MASS-DENSITY-01"],
        "contract": _contract,
        "assumptions": [
            "A solid right circular frustum of uniform density; the circular end faces are parallel and the axis joining their centres is perpendicular to the end faces.",
            "The density and the axial height between the end faces are greater than 0.",
            "The end-face radii are at least 0 and at least one is greater than 0. If the two radii are equal the shape is a cylinder; if only one is 0 it is a cone.",
            "Hollow shapes, holes and attached parts are excluded; endRadius1/2 are radii, not diameters.",
        ],
        "inputs": {
            "density": _density(),
            "height": _length(),
            "endRadius1": _length(),
            "endRadius2": _length(),
        },
        "outputs": {"mass": _mass()},
        "calculate": _conical_frustum_mass,
    }
)
