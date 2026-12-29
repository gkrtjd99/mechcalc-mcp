"""Inertia of a solid sphere and a solid conical frustum."""

from __future__ import annotations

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


def _mass():
    return _descriptor("mass", "kg")


def _length():
    return _descriptor("length", "m")


def _inertia():
    return _descriptor("inertia", "kg·m²")


def _moment_result(value, mass_value, expression):
    # Do not silently report zero when a non-zero mass and valid shape produce
    # a mathematically non-zero result smaller than the floating-point range.
    if not num.is_finite(value) or (mass_value > 0 and value == 0):
        raise num.InputRangeError("The inertia is not a finite positive number.")
    return {
        "outputs": {"inertia": q("inertia", value, "kg·m²")},
        "calculation": {
            "steps": [
                {
                    "label": "mass moment of inertia",
                    "expression": expression,
                    "value": value,
                    "unit": "kg·m²",
                }
            ]
        },
    }


def _solid_sphere(inputs, _context=None):
    m = positive(qv(inputs, "mass", "mass"), "mass", True)
    r = positive(qv(inputs, "radius", "length"), "radius")
    # Reordering avoids squaring a huge radius before a small mass can scale it.
    value = (m * (0.4 * r)) * r
    return _moment_result(value, m, "2 m r² / 5")


register_formula(
    {
        "id": "mechanics.solid-sphere-inertia.v1",
        "title": "균일 중실 구의 중심축 질량관성",
        "titleEn": "Mass moment of inertia of a uniform solid sphere about a central axis",
        "domain": "공통 역학",
        "summary": "Calculates the mass moment of inertia about an axis through the centre from the mass and radius of a uniform solid sphere.",
        "latex": r"J=\frac{2}{5}mr^2",
        "sourceIds": ["SRC-OPENSTAX-SOLID-SPHERE-01"],
        "contract": _contract,
        "assumptions": [
            "A solid rigid sphere of uniform density; the inertia is about an axis through its centre.",
            "radius is the radius of the sphere, not its diameter, and is greater than 0. Mass is at least 0.",
            "Hollow spheres, eccentric rotation axes and attached parts are not included.",
        ],
        "inputs": {"mass": _mass(), "radius": _length()},
        "outputs": {"inertia": _inertia()},
        "calculate": _solid_sphere,
    }
)


def _conical_frustum(inputs, _context=None):
    m = positive(qv(inputs, "mass", "mass"), "mass", True)
    r1 = positive(qv(inputs, "endRadius1", "length"), "endRadius1", True)
    r2 = positive(qv(inputs, "endRadius2", "length"), "endRadius2", True)
    R = num.nan_max(r1, r2)
    if R == 0:
        raise num.InputRangeError("A frustum needs at least one end radius greater than 0.")
    t = num.div(num.nan_min(r1, r2), R)
    # (R^5-r^5)/(R^3-r^3) = R²(1+t+t²+t³+t⁴)/(1+t+t²).
    # This has the correct t=1 limit and avoids subtracting near-equal powers.
    t2 = t * t
    factor = 0.3 * (1 + t + t2 + t2 * t + t2 * t2) / (1 + t + t2)
    # Multiplication order avoids unnecessarily overflowing R² before scaling.
    value = (m * (factor * R)) * R
    return _moment_result(value, m, "(3m/10) × R² × (1+t+t²+t³+t⁴)/(1+t+t²); t=min(r1,r2)/R")


register_formula(
    {
        "id": "mechanics.solid-conical-frustum-axial-inertia.v1",
        "title": "균일 중실 직원뿔대의 대칭축 질량관성",
        "titleEn": "Mass moment of inertia of a uniform solid right conical frustum about its axis of symmetry",
        "domain": "공통 역학",
        "summary": "Calculates the mass moment of inertia about the longitudinal axis of symmetry from the mass and end-circle radii of a uniform solid right circular frustum.",
        "latex": r"J=\frac{3m}{10}\frac{R^5-r^5}{R^3-r^3}\quad(R\ne r),\qquad J=\frac{1}{2}mR^2\quad(R=r)",
        "sourceIds": ["SRC-ROCKWELL-CONICAL-FRUSTUM-01"],
        "contract": _contract,
        "assumptions": [
            "A solid right circular frustum of uniform density; the axis of rotation is the longitudinal axis of symmetry joining the centres of the two circular end faces.",
            "endRadius1 and endRadius2 are radii, not diameters; both are at least 0 and at least one is greater than 0. It does not matter which is larger.",
            "If the two radii are equal, the solid cylinder limit is used; if only one is 0, the solid right circular cone limit is used. The degenerate shape with both radii 0 is excluded.",
            "Mass is the non-negative mass of the single part concerned. Hollow shapes, eccentric axes and attached parts are not included.",
        ],
        "inputs": {"mass": _mass(), "endRadius1": _length(), "endRadius2": _length()},
        "outputs": {"inertia": _inertia()},
        "calculate": _conical_frustum,
    }
)
