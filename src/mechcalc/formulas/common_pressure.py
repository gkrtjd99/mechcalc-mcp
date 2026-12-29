"""Absolute pressure from gauge pressure."""

from __future__ import annotations

from .. import numeric as num
from .helpers import absolute_pressure_from_gauge, pressure_qv, q, register_formula


def _pressure_descriptor(pressure_reference):
    return {
        "type": "quantity", "kind": "pressure", "unit": "Pa", "pressureReference": pressure_reference,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _absolute_from_gauge(inputs, _context=None):
    gauge = pressure_qv(inputs, "gaugePressure", "gauge")
    ambient = pressure_qv(inputs, "ambientAbsolutePressure", "absolute")
    if ambient <= 0:
        raise num.InputRangeError("The ambient absolute pressure must be greater than 0.")
    absolute = absolute_pressure_from_gauge(gauge, ambient)
    if not num.is_finite(absolute) or absolute < 0:
        raise num.InputRangeError(
            "The calculated absolute pressure must be a finite number of at least 0."
        )
    return {
        "outputs": {
            "absolutePressure": q("pressure", absolute, "Pa(a)", {"pressureReference": "absolute"})
        },
        "calculation": {
            "steps": [
                {
                    "label": "absolute pressure",
                    "expression": "P_abs = P_gauge + P_ambient",
                    "value": absolute,
                    "unit": "Pa",
                }
            ]
        },
    }


# DOE-HDBK-1012/1-92, HT-01 pp. 9–10, pressure scales and Eq. (1-9).
register_formula(
    {
        "id": "pressure.absolute-from-gauge.v1",
        "title": "게이지압과 주변압에서 절대압",
        "titleEn": "Absolute pressure from gauge and ambient pressure",
        "domain": "유체",
        "latex": r"P_{\mathrm{abs}}=P_{\mathrm{gauge}}+P_{\mathrm{ambient}}",
        "sourceIds": ["SRC-DOE-PRESSURE-REFERENCE-01"],
        "assumptions": [
            "Gauge pressure is measured relative to the entered ambient absolute pressure.",
            "The ambient absolute pressure is the value for the measurement location and time concerned; standard atmospheric pressure is not assumed automatically.",
            "Gauge pressure may be negative, but the calculated absolute pressure must be at least 0.",
        ],
        "contract": {
            "schemaVersion": "fa.calc.graph-port-contract.v1",
            "status": "complete",
            "inputGroups": [],
        },
        "inputs": {
            "gaugePressure": _pressure_descriptor("gauge"),
            "ambientAbsolutePressure": _pressure_descriptor("absolute"),
        },
        "outputs": {"absolutePressure": _pressure_descriptor("absolute")},
        "calculate": _absolute_from_gauge,
    }
)
