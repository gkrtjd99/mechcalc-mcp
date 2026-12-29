"""Liquid flow through valves (Cv) and single orifices."""

from __future__ import annotations

import math

from .. import numeric as num
from ..values import number_value
from .helpers import pressure_qv, q, qv, register_formula


def _quantity_descriptor(kind, unit, pressure_reference=None):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": pressure_reference, "required": True, "nullable": False,
        "when": None, "default": None, "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _number_descriptor():
    return {
        "type": "number", "kind": None, "unit": None, "pressureReference": None, "required": True, "nullable": False,
        "when": None, "default": None, "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


_contract = {
    "schemaVersion": "fa.calc.graph-port-contract.v1",
    "status": "complete",
    "inputGroups": [],
}
# One U.S. liquid gallon is exactly 3.785411784 L. The same psi factor is used
# by this engine's pressure unit table. 1 U.S. liquid gpm = 6.30901964e-5 m³/s.
US_GPM_M3_S = 3.785411784e-3 / 60
PSI_PA = 6894.757293168361
STANDARD_GRAVITY = 9.80665  # m/s²


def _us_cv_flow(inputs, _context=None):
    cv_input = inputs.get("usLiquidCv")
    if num.is_number(cv_input):
        cv = cv_input
    elif isinstance(cv_input, dict) and cv_input.get("type") == "number":
        cv = cv_input.get("value")
    else:
        cv = math.nan
    if not num.is_number(cv) or not num.is_finite(cv):
        raise num.InputTypeError("The US Cv must be a finite number.")
    cv = float(cv)
    dp = pressure_qv(inputs, "pressureDrop", "differential")
    gravity = qv(inputs, "specificGravity60F", "ratio")
    if cv < 0 or dp < 0 or gravity <= 0:
        raise num.InputRangeError(
            "The US Cv and differential pressure must be at least 0, and the specific gravity at 60°F must be positive."
        )
    flow = 0.0
    if cv > 0 and dp > 0:
        log_flow = (
            num.log(cv)
            + num.log(US_GPM_M3_S)
            + 0.5 * (num.log(dp) - num.log(PSI_PA) - num.log(gravity))
        )
        flow = num.exp(log_flow)
        if not num.is_finite(flow) or flow <= 0:
            raise num.InputRangeError("The Cv liquid flow rate is out of range.")
    return {
        "outputs": {"actualVolumetricFlow": q("flow", flow, "m³/s")},
        "calculation": {
            "steps": [
                {
                    "label": "actual liquid flow using U.S. Cv",
                    "expression": "Q = Cv sqrt(delta_P_psi / G) in US gpm, converted to m³/s",
                    "value": flow,
                    "unit": "m³/s",
                }
            ]
        },
    }


# Fisher Valve Sizing Calculations (Traditional Method), liquid sizing Eq. 1.
# https://www.emerson.com/is/content/emerson/en/final-control/flow-controls/documents/d351798x012_11.pdf
# https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8
register_formula(
    {
        "id": "fluid.us-liquid-cv-unchoked-flow.v1",
        "title": "미국식 Cv 기준 비초크 액체 유량",
        "titleEn": "Non-choked liquid flow rate from US Cv",
        "domain": "유체",
        "summary": "Calculates the actual volumetric flow rate from the US valve Cv and the specific gravity relative to water at 60°F.",
        "latex": r"Q[\mathrm{US\ gal/min}]=C_v\sqrt{\Delta P[\mathrm{psi}]/G}",
        "sourceIds": ["SRC-FISHER-VALVE-CV-US-01", "SRC-NIST-CONVERSION-01"],
        "assumptions": [
            "Cv is the US valve flow coefficient, defined as a value in US liquid gallon/min of water at 60°F with a differential pressure of 1 psi. Its numeric value depends on the reference units, so it is not treated as a dimensionless physical constant.",
            "The flow is a steady, single-phase, incompressible liquid under non-choked conditions, and viscosity correction must be negligible.",
            "G is the fluid specific gravity relative to the density of water at 60°F on the same basis. Do not enter a density value in kg/m³ directly as specific gravity.",
            "Cavitation, choking, valve pressure recovery, piping effects and viscosity correction are neither assessed nor calculated. These must be checked separately using the manufacturer's procedure.",
            "The output is in m³/s at actual conditions. It is not a standard or reference volumetric flow rate, and the Cv definition and fluid state are not checked.",
        ],
        "contract": _contract,
        "inputs": {
            "usLiquidCv": _number_descriptor(),
            "pressureDrop": _quantity_descriptor("pressure", "Pa", "differential"),
            "specificGravity60F": _quantity_descriptor("ratio", "1"),
        },
        "outputs": {"actualVolumetricFlow": _quantity_descriptor("flow", "m³/s")},
        "calculate": _us_cv_flow,
    }
)


def _orifice_flow(inputs, _context=None):
    diameter = qv(inputs, "orificeDiameter", "length")
    coefficient = qv(inputs, "dischargeCoefficient", "ratio")
    has_pressure = inputs.get("pressureDrop") is not None
    has_head = inputs.get("headDrop") is not None
    if has_pressure == has_head:
        raise num.InputRangeError(
            "Give pressureDrop (with fluidDensity), or headDrop, the liquid head across the "
            "orifice in metres of the flowing liquid; one of them."
        )
    head_steps = []
    if has_head:
        if inputs.get("fluidDensity") is not None:
            raise num.InputRangeError(
                "headDrop needs no fluidDensity: Q = Cd·A·√(2·g·h) for any liquid."
            )
        head = qv(inputs, "headDrop", "length")
        if head < 0:
            raise num.InputRangeError("headDrop must be at least 0.")
        density = 1000.0  # cancels: ΔP/ρ = g·h
        pressure = density * STANDARD_GRAVITY * head
        head_steps.append(
            {
                "label": "head as ΔP/ρ",
                "expression": "ΔP/ρ = g h",
                "value": STANDARD_GRAVITY * head,
                "unit": "J/kg",
            }
        )
    else:
        if inputs.get("fluidDensity") is None:
            raise num.InputRangeError("pressureDrop needs fluidDensity, the liquid density.")
        pressure = pressure_qv(inputs, "pressureDrop", "differential")
        density = qv(inputs, "fluidDensity", "density")
    if diameter <= 0 or coefficient < 0 or pressure < 0 or density <= 0:
        raise num.InputRangeError(
            "Orifice diameter and density must be positive, and discharge coefficient and effective differential pressure must be at least 0."
        )
    flow = 0.0
    if coefficient > 0 and pressure > 0:
        log_flow = (
            num.log(coefficient)
            + num.log(math.pi / 4)
            + 2 * num.log(diameter)
            + 0.5 * (num.log(2) + num.log(pressure) - num.log(density))
        )
        flow = num.exp(log_flow)
        if not num.is_finite(flow) or flow <= 0:
            raise num.InputRangeError("The orifice flow rate is out of range.")
    return {
        "outputs": {"actualVolumetricFlow": q("flow", flow, "m³/s")},
        "calculation": {
            "steps": [
                *head_steps,
                {
                    "label": "single-orifice actual flow",
                    "expression": "Q = Cd (pi d²/4) sqrt(2 ΔP/rho)",
                    "value": flow,
                    "unit": "m³/s",
                },
            ]
        },
    }


# USBR Water Measurement Manual 3rd ed. §14-3, Eq. 14-2b, with ΔP/ρ.
# https://www.usbr.gov/tsc/techreferences/mands/wmm/chap14_03.html
register_formula(
    {
        "id": "fluid.single-orifice-incompressible-flow.v1",
        "title": "단일 원형 오리피스의 비압축성 유량",
        "titleEn": "Incompressible flow rate through a single circular orifice",
        "domain": "유체",
        "summary": "Estimates circular orifice flow from the discharge coefficient and effective differential pressure applicable to the measurement location and geometry.",
        "latex": r"Q=C_d\frac{\pi d^2}{4}\sqrt{\frac{2\Delta P}{\rho}}",
        "sourceIds": ["SRC-USBR-ORIFICE-FLOW-01"],
        "assumptions": [
            "Assumes a steady, single-phase, incompressible liquid with constant density. The differential pressure must be measured at points of equal height or be the effective driving differential pressure accounting for elevation head.",
            "Cd is the discharge coefficient measured or specified to suit this equation's geometry, pressure tap locations, and flow and measurement conditions. Check which corrections are included in the coefficient.",
            "If approach velocity and diameter ratio β corrections matter, do not apply this simple equation; use a separate orifice model and correction suited to those conditions.",
            "This function does not automatically implement the 1/sqrt(1−β⁴) correction or ISO orifice flowmeters, and does not verify compressibility, gas bubble formation, cavitation, viscosity or installation effects.",
            "Give pressureDrop with fluidDensity, or headDrop h, the head across the orifice in metres of the flowing liquid (a tank level above a free outlet, for example): then ΔP/ρ = g·h and Q = Cd·A·√(2·g·h), so no density is needed. A water column written as a pressure (mH2O(d)) uses 9806.65 Pa per metre and needs fluidDensity.",
        ],
        "contract": _contract,
        "inputs": {
            "orificeDiameter": _quantity_descriptor("length", "m"),
            "dischargeCoefficient": _quantity_descriptor("ratio", "1"),
            "pressureDrop": {
                **_quantity_descriptor("pressure", "Pa", "differential"),
                "required": False,
            },
            "headDrop": {**_quantity_descriptor("length", "m"), "required": False},
            "fluidDensity": {**_quantity_descriptor("density", "kg/m³"), "required": False},
        },
        "outputs": {"actualVolumetricFlow": _quantity_descriptor("flow", "m³/s")},
        "calculate": _orifice_flow,
    }
)


def _orifice_cv(inputs, _context=None):
    diameter = qv(inputs, "orificeDiameter", "length")
    coefficient = qv(inputs, "referenceDischargeCoefficient", "ratio")
    density = qv(inputs, "referenceWaterDensity60F", "density")
    if diameter <= 0 or coefficient < 0 or density <= 0:
        raise num.InputRangeError(
            "Orifice diameter and the density of water at 60°F must be positive, and the reference discharge coefficient must be at least 0."
        )
    cv = 0.0
    if coefficient > 0:
        log_cv = (
            num.log(coefficient)
            + num.log(math.pi / 4)
            + 2 * num.log(diameter)
            + 0.5 * (num.log(2) + num.log(PSI_PA) - num.log(density))
            - num.log(US_GPM_M3_S)
        )
        cv = num.exp(log_cv)
        if not num.is_finite(cv) or cv <= 0:
            raise num.InputRangeError("The US Cv value is out of range.")
    return {
        "outputs": {"usLiquidCv": number_value(cv)},
        "calculation": {
            "steps": [
                {
                    "label": "U.S. liquid Cv at reference point",
                    "expression": "Cv = Cd_ref (pi d²/4) sqrt(2 psi_Pa/rho_60F) / (US gallon_m³/60)",
                    "value": cv,
                    "unit": "US gpm at 1 psi, 60°F water",
                }
            ]
        },
    }


# Combining the same restricted orifice equation with Fisher's reference test
# definition, NOT a manufacturer-certified capacity or a reusable Cd model.
register_formula(
    {
        "id": "fluid.orifice-us-cv-reference.v1",
        "title": "기준 시험점의 오리피스 미국식 Cv 수치",
        "titleEn": "Orifice US Cv value at the reference test point",
        "domain": "유체",
        "summary": "Calculates the US Cv value by definition from the coefficient of the given orifice with water at 60°F and a differential pressure of 1 psi.",
        "latex": r"C_{v,\mathrm{US}}=\frac{C_{d,\mathrm{ref}}\pi d^2}{4(3.785411784\cdot10^{-3}/60)}\sqrt{\frac{2\cdot6894.757293168361}{\rho_{60F}}}",
        "sourceIds": [
            "SRC-USBR-ORIFICE-FLOW-01",
            "SRC-FISHER-VALVE-CV-US-01",
            "SRC-NIST-CONVERSION-01",
        ],
        "assumptions": [
            "Cd_ref is the reference discharge coefficient, measured or specified for this simplified equation, for the same orifice and differential-pressure taps with water at 60°F and a differential pressure of 1 psi. It is not assumed to equal the Cd at the operating point.",
            "The input density must be the density of water at the 60°F reference, and the user confirms the suitability of that state and value. This function does not verify properties or test conditions.",
            "If approach velocity and diameter ratio β corrections matter, a separately validated model is needed. β is not corrected automatically, and a manufacturer-certified Cv or valve sizing is not guaranteed.",
            "The output is the US Cv, defined as the flow in US gallon/min of 60°F water at a differential pressure of 1 psi. Note that the numerical value of the coefficient depends on the unit convention.",
        ],
        "contract": _contract,
        "inputs": {
            "orificeDiameter": _quantity_descriptor("length", "m"),
            "referenceDischargeCoefficient": _quantity_descriptor("ratio", "1"),
            "referenceWaterDensity60F": _quantity_descriptor("density", "kg/m³"),
        },
        "outputs": {"usLiquidCv": _number_descriptor()},
        "calculate": _orifice_cv,
    }
)
