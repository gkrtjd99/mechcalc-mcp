"""Optics formulas (port of ``formulas/optics.js``)."""

from __future__ import annotations

from typing import Any

from .. import numeric as num
from .helpers import positive, q, qv, register_formula

CONTRACT_SCHEMA_VERSION = "fa.calc.graph-port-contract.v1"
_s = num.number_text


def quantity_descriptor(kind: str, unit: str) -> dict[str, Any]:
    return {
        "type": "quantity",
        "kind": kind,
        "unit": unit,
        "pressureReference": None,
        "required": True,
        "nullable": False,
        "when": None,
        "default": None,
        "allowedValues": None,
        "numericDomain": "finite",
        "shape": None,
        "items": None,
    }


def _thin_lens_focal_length(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    object_distance = positive(qv(inputs, "objectDistance", "length"), "objectDistance")
    image_distance = qv(inputs, "imageDistance", "length")
    if image_distance == 0:
        raise num.InputRangeError("imageDistance cannot be 0.")

    # Use the smaller-magnitude distance as the numerator to avoid the
    # unnecessary product overflow in u*v/(u+v).
    focal_length = (
        num.div(object_distance, 1 + object_distance / image_distance)
        if abs(object_distance) <= abs(image_distance)
        else num.div(image_distance, 1 + image_distance / object_distance)
    )
    if not num.is_finite(focal_length) or focal_length == 0:
        raise num.InputRangeError("These distances do not give a finite, non-zero focal length.")

    inverse_object = 1 / object_distance
    inverse_image = 1 / image_distance
    if not num.is_finite(inverse_object) or not num.is_finite(inverse_image):
        raise num.InputRangeError("The reciprocals of the distances are not finite.")
    return {
        "outputs": {"focalLength": q("length", focal_length, "m")},
        "calculation": {
            "numericExpression": (
                f"1/f = 1/{_s(object_distance)} + 1/{_s(image_distance)}; f = {_s(focal_length)} m"
            ),
            "steps": [
                {
                    "label": "object vergence",
                    "expression": "1/u",
                    "value": inverse_object,
                    "unit": "1/m",
                },
                {
                    "label": "image vergence",
                    "expression": "1/v",
                    "value": inverse_image,
                    "unit": "1/m",
                },
                {
                    "label": "signed focal length",
                    "expression": "f = 1 / (1/u + 1/v)",
                    "value": focal_length,
                    "unit": "m",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "optics.thin-lens-focal-length.v1",
        "title": "얇은 렌즈 초점거리",
        "titleEn": "Thin lens focal length",
        "domain": "광학",
        "summary": "Calculates the signed focal length of a thin lens from a positive object distance and a signed image distance.",
        "latex": r"f=\left(\frac{1}{u}+\frac{1}{v}\right)^{-1}=\frac{uv}{u+v}",
        "sourceIds": ["SRC-OPTICS-01"],
        "assumptions": [
            "Uses the thin-lens and paraxial approximations.",
            "The real object distance u is the positive distance from the lens to the object.",
            "The image distance v is positive for a real image and negative for a virtual image.",
            "The focal length f is positive for a converging lens and negative for a diverging lens.",
            "Distances must be measured from the lens reference plane. Lens thickness, principal plane positions and lens combinations are not calculated in this model.",  # noqa: E501
        ],
        "contract": {
            "schemaVersion": CONTRACT_SCHEMA_VERSION,
            "status": "complete",
            "inputGroups": [],
        },
        "inputs": {
            "objectDistance": quantity_descriptor("length", "m"),
            "imageDistance": quantity_descriptor("length", "m"),
        },
        "outputs": {
            "focalLength": quantity_descriptor("length", "m"),
        },
        "calculate": _thin_lens_focal_length,
    }
)
