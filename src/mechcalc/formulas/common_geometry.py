"""Cone and cylinder volumes, and inertia of hollow cylinders, plates and rods."""

from __future__ import annotations

import math

from .. import numeric as num
from ..registry import register_formula
from .helpers import positive, q, qv


def _descriptor(kind, unit):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": None, "required": True,
        "nullable": False, "when": None, "default": None, "allowedValues": None,
        "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _length():
    return _descriptor("length", "m")


def _volume():
    return _descriptor("volume", "m³")


def _mass():
    return _descriptor("mass", "kg")


def _inertia():
    return _descriptor("inertia", "kg·m²")


_contract = {
    "schemaVersion": "fa.calc.graph-port-contract.v1",
    "status": "complete",
    "inputGroups": [],
}


def _nonnegative(inputs, name, kind):
    return positive(qv(inputs, name, kind), name, True)


def _finite(value):
    if not num.is_finite(value):
        raise num.InputRangeError("계산 결과는 유한해야 합니다.")
    return value


def _radii(inputs):
    inner = _nonnegative(inputs, "innerRadius", "length")
    outer = _nonnegative(inputs, "outerRadius", "length")
    if outer < inner:
        raise num.InputRangeError("outerRadius는 innerRadius 이상이어야 합니다.")
    return inner, outer


def _volumes(inner_volume, material_volume, formula):
    _finite(inner_volume)
    _finite(material_volume)
    return {
        "outputs": {
            "innerVolume": q("volume", inner_volume, "m³"),
            "materialVolume": q("volume", material_volume, "m³"),
        },
        "calculation": {
            "steps": [
                {
                    "label": "inner volume",
                    "expression": formula[0],
                    "value": inner_volume,
                    "unit": "m³",
                },
                {
                    "label": "shell material volume",
                    "expression": formula[1],
                    "value": material_volume,
                    "unit": "m³",
                },
            ]
        },
    }


def _moment(value, expression):
    _finite(value)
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


def _cone_volume(inputs, _context=None):
    r = _nonnegative(inputs, "radius", "length")
    h = _nonnegative(inputs, "height", "length")
    value = _finite(math.pi * r * r * h / 3)
    return {
        "outputs": {"volume": q("volume", value, "m³")},
        "calculation": {
            "steps": [
                {"label": "cone volume", "expression": "πr²h / 3", "value": value, "unit": "m³"},
            ]
        },
    }


register_formula(
    {
        "id": "geometry.right-circular-cone-volume.v1",
        "title": "직원뿔 체적",
        "titleEn": "Right circular cone volume",
        "domain": "기하",
        "summary": "Calculates volume from the radius and height of a single right circular cone.",
        "latex": r"V=\pi r^2h/3",
        "sourceIds": ["SRC-NASA-VOLUME-01"],
        "contract": _contract,
        "assumptions": [
            "Radius and height are non-negative lengths converted to the same base unit.",
            "A right circular cone with one circular base and an apex above its centre.",
        ],
        "inputs": {"radius": _length(), "height": _length()},
        "outputs": {"volume": _volume()},
        "calculate": _cone_volume,
    }
)


def _concentric_cylinder(inputs, _context=None):
    r, R = _radii(inputs)
    L = _nonnegative(inputs, "length", "length")
    return _volumes(
        math.pi * r * r * L, math.pi * L * (R - r) * (R + r), ["π rᵢ² L", "π L (rₒ² − rᵢ²)"]
    )


register_formula(
    {
        "id": "geometry.concentric-cylinder-volumes.v1",
        "title": "동심 원통 내용적과 재료 체적",
        "titleEn": "Concentric cylinder inner volume and material volume",
        "domain": "기하",
        "summary": "Calculates the internal volume and the cylindrical shell volume for concentric cylinders of equal length.",
        "latex": r"V_i=\pi r_i^2L,\quad V_m=\pi L(r_o^2-r_i^2)",
        "sourceIds": ["SRC-NASA-VOLUME-01"],
        "contract": _contract,
        "assumptions": [
            "The inner and outer cylinders are concentric and have a common length.",
            "End plates, heads, welds and nozzles are not included.",
        ],
        "inputs": {"innerRadius": _length(), "outerRadius": _length(), "length": _length()},
        "outputs": {"innerVolume": _volume(), "materialVolume": _volume()},
        "calculate": _concentric_cylinder,
    }
)


def _make_concentric_shell(factor):
    digit = "4" if factor == 4 / 3 else "2"

    def calculate(inputs, _context=None):
        r, R = _radii(inputs)
        # Difference of cubes avoids cancellation for thin shells.
        return _volumes(
            factor * math.pi * r * r * r,
            factor * math.pi * (R - r) * (R * R + R * r + r * r),
            [f"{digit}πrᵢ³ / 3", f"{digit}π(rₒ³ − rᵢ³) / 3"],
        )

    return calculate


for _id, _title, _title_en, _factor, _shape, _scope in [
    [
        "geometry.concentric-sphere-volumes.v1",
        "동심 구 내용적과 껍질 체적",
        "Concentric sphere inner volume and shell volume",
        4 / 3,
        "spheres",
        "spherical shell",
    ],
    [
        "geometry.concentric-hemisphere-volumes.v1",
        "동심 반구 내용적과 껍질 체적",
        "Concentric hemisphere inner volume and shell volume",
        2 / 3,
        "hemispheres",
        "hemispherical shell",
    ],
]:
    _digit = "4" if _factor == 4 / 3 else "2"
    register_formula(
        {
            "id": _id,
            "title": _title,
            "titleEn": _title_en,
            "domain": "기하",
            "summary": f"Calculates the interior volume of concentric {_shape} and the material volume of the {_scope}.",
            "latex": f"V_i={_digit}\\pi r_i^3/3, V_m={_digit}\\pi(r_o^3-r_i^3)/3",
            "sourceIds": ["SRC-NASA-VOLUME-01"],
            "contract": _contract,
            "assumptions": [
                "The inner and outer surfaces are concentric and the inner radius is no greater than the outer radius.",
                *(
                    [
                        "Hemispheres cut on the same equatorial plane; flanges and nozzles are excluded."
                    ]
                    if _shape == "hemispheres"
                    else ["Nozzles, openings and forming deviations are excluded."]
                ),
            ],
            "inputs": {"innerRadius": _length(), "outerRadius": _length()},
            "outputs": {"innerVolume": _volume(), "materialVolume": _volume()},
            "calculate": _make_concentric_shell(_factor),
        }
    )


def _hollow_cylinder_inertia(inputs, _context=None):
    m = _nonnegative(inputs, "mass", "mass")
    r, R = _radii(inputs)
    return _moment(m * (R * R + r * r) / 2, "m(rₒ² + rᵢ²) / 2")


register_formula(
    {
        "id": "mechanics.hollow-cylinder-axial-inertia.v1",
        "title": "균일 중공 원통 중심축 질량관성",
        "titleEn": "Mass moment of inertia of a uniform hollow cylinder about its central axis",
        "domain": "공통 역학",
        "latex": r"I=\frac12m(r_o^2+r_i^2)",
        "sourceIds": ["SRC-UIUC-MASS-INERTIA-01"],
        "contract": _contract,
        "assumptions": [
            "Mass is uniform, and the rotation axis is the longitudinal axis through the centre of the cylinder.",
            "The inner radius is no greater than the outer radius; a thin ring and a solid cylinder are special limiting cases.",
        ],
        "inputs": {"mass": _mass(), "innerRadius": _length(), "outerRadius": _length()},
        "outputs": {"inertia": _inertia()},
        "calculate": _hollow_cylinder_inertia,
    }
)


def _rectangular_plate_inertia(inputs, _context=None):
    m = _nonnegative(inputs, "mass", "mass")
    a = _nonnegative(inputs, "lengthA", "length")
    b = _nonnegative(inputs, "lengthB", "length")
    return _moment(m * (a * a + b * b) / 12, "m(a² + b²) / 12")


register_formula(
    {
        "id": "mechanics.rectangular-plate-centroid-inertia.v1",
        "title": "균일 직사각 판 중심 수직축 질량관성",
        "titleEn": "Mass moment of inertia of a uniform rectangular plate about the perpendicular axis through its center",
        "domain": "공통 역학",
        "latex": r"I=\frac1{12}m(a^2+b^2)",
        "sourceIds": ["SRC-UIUC-MASS-INERTIA-01"],
        "contract": _contract,
        "assumptions": [
            "Mass is uniform, and the axis passes through the centre of the plate perpendicular to the plate."
        ],
        "inputs": {"mass": _mass(), "lengthA": _length(), "lengthB": _length()},
        "outputs": {"inertia": _inertia()},
        "calculate": _rectangular_plate_inertia,
    }
)


def _slender_rod_inertia(inputs, _context=None):
    m = _nonnegative(inputs, "mass", "mass")
    L = _nonnegative(inputs, "length", "length")
    return _moment(m * L * L / 12, "mL² / 12")


register_formula(
    {
        "id": "mechanics.slender-rod-centroid-inertia.v1",
        "title": "균일 가는 봉 중심 수직축 질량관성",
        "titleEn": "Mass moment of inertia of a uniform slender rod about the perpendicular axis through its center",
        "domain": "공통 역학",
        "latex": r"I=\frac1{12}mL^2",
        "sourceIds": ["SRC-UIUC-MASS-INERTIA-01"],
        "contract": _contract,
        "assumptions": [
            "A slender rod of uniform mass, with the rotation axis passing through the centre of the rod perpendicular to the rod.",
            "The cross-sectional inertia of the rod is neglected.",
        ],
        "inputs": {"mass": _mass(), "length": _length()},
        "outputs": {"inertia": _inertia()},
        "calculate": _slender_rod_inertia,
    }
)
