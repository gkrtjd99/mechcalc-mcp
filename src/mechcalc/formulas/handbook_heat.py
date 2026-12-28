"""Pipe length at constant wall temperature, and sensible cooling airflow."""

from __future__ import annotations

import math

from .. import numeric as num
from ..registry import register_formula
from .helpers import q, qv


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


def _pipe_length(inputs, _context=None):
    flow = qv(inputs, "massFlow", "massFlow")
    heat = qv(inputs, "specificHeat", "specificHeat")
    coefficient = qv(inputs, "heatTransferCoefficient", "heatTransferCoefficient")
    diameter = qv(inputs, "innerDiameter", "length")
    wall = qv(inputs, "wallTemperature", "temperature")
    inlet = qv(inputs, "inletTemperature", "temperature")
    outlet = qv(inputs, "outletTemperature", "temperature")
    if any(value <= 0 for value in [flow, heat, coefficient, diameter, wall, inlet, outlet]):
        raise num.InputRangeError("유량·비열·열전달계수·내경과 절대온도는 모두 0보다 커야 합니다.")
    inlet_delta = wall - inlet
    outlet_delta = wall - outlet
    if inlet_delta == 0 or outlet_delta == 0 or num.sign(inlet_delta) != num.sign(outlet_delta):
        raise num.InputRangeError("입출구 온도는 벽온과 다르며 벽온의 같은 쪽에 있어야 합니다.")
    inlet_distance = abs(inlet_delta)
    outlet_distance = abs(outlet_delta)
    if outlet_distance > inlet_distance:
        raise num.InputRangeError("출구온도는 입구온도보다 벽온에서 멀어질 수 없습니다.")
    # log1p preserves precision near equal temperatures; the alternative avoids overflow of a huge ratio.
    delta = inlet_distance - outlet_distance
    log_ratio = (
        num.log1p(num.div(delta, outlet_distance))
        if delta <= outlet_distance
        else num.log(inlet_distance) - num.log(outlet_distance)
    )
    length = 0.0
    if log_ratio > 0:
        log_length = (
            num.log(flow)
            + num.log(heat)
            + num.log(log_ratio)
            - num.log(coefficient)
            - num.log(math.pi)
            - num.log(diameter)
        )
        length = num.exp(log_length)
        if not num.is_finite(length) or length <= 0:
            raise num.InputRangeError("관 길이를 표현할 수 없습니다.")
    return {
        "outputs": {"pipeLength": q("length", length, "m")},
        "calculation": {
            "steps": [
                {
                    "label": "pipe length at constant wall temperature",
                    "expression": "L = m_dot cp ln((Tw-Tin)/(Tw-Tout)) / (h pi D)",
                    "value": length,
                    "unit": "m",
                }
            ]
        },
    }


# MIT Thermodynamics and Propulsion §18.5.1, Eqs. 18.24–18.27, rearranged for length.
# https://web.mit.edu/16.unified/www/FALL/thermodynamics/notes/node131.html
register_formula(
    {
        "id": "fluid.constant-wall-temperature-pipe-length.v1",
        "title": "일정 벽온 원형관의 열교환 길이",
        "titleEn": "Heat exchange length of a circular pipe at constant wall temperature",
        "domain": "유체",
        "summary": "The pipe length required to reach a specified bulk outlet temperature in a circular pipe at constant wall temperature.",
        "latex": r"L=\frac{\dot m c_p}{h\pi D}\ln\left(\frac{T_w-T_{\mathrm{in}}}{T_w-T_{\mathrm{out}}}\right)",
        "sourceIds": ["SRC-MIT-HEAT-EXCHANGER-01"],
        "assumptions": [
            "Single-phase steady flow; the wall temperature, pipe inner diameter, mass flow rate, specific heat at constant pressure and convective heat transfer coefficient are constant.",
            "The bulk inlet and outlet fluid temperatures lie on the same side of the wall temperature, and the outlet temperature must be closer to the wall temperature than the inlet temperature, or equal to it.",
            "Do not use this equation if the fluid is at the wall temperature at the inlet or outlet. Actual property variation, phase change, axial conduction and heat loss are evaluated separately.",
            "Input h is a coefficient already determined for the flow, geometry and thermal boundary conditions concerned. This equation does not check the validity of the heat transfer correlation.",
        ],
        "contract": _contract,
        "inputs": {
            "massFlow": _quantity_descriptor("massFlow", "kg/s"),
            "specificHeat": _quantity_descriptor("specificHeat", "J/(kg·K)"),
            "heatTransferCoefficient": _quantity_descriptor("heatTransferCoefficient", "W/(m²·K)"),
            "innerDiameter": _quantity_descriptor("length", "m"),
            "wallTemperature": _quantity_descriptor("temperature", "K"),
            "inletTemperature": _quantity_descriptor("temperature", "K"),
            "outletTemperature": _quantity_descriptor("temperature", "K"),
        },
        "outputs": {"pipeLength": _quantity_descriptor("length", "m")},
        "calculate": _pipe_length,
    }
)


def _sensible_cooling(inputs, _context=None):
    power = qv(inputs, "coolingLoad", "power")
    density = qv(inputs, "fluidDensity", "density")
    heat = qv(inputs, "specificHeat", "specificHeat")
    rise = qv(inputs, "temperatureRise", "temperatureDifference")
    factor = qv(inputs, "safetyFactor", "ratio")
    if power <= 0 or density <= 0 or heat <= 0 or rise <= 0 or factor < 1:
        raise num.InputRangeError(
            "제거 현열·밀도·비열·온도상승은 양수이며 여유율은 1 이상이어야 합니다."
        )
    log_flow = num.log(power) + num.log(factor) - num.log(density) - num.log(heat) - num.log(rise)
    flow = num.exp(log_flow)
    if not num.is_finite(flow) or flow <= 0:
        raise num.InputRangeError("냉각 체적유량을 표현할 수 없습니다.")
    return {
        "outputs": {"requiredActualVolumetricFlow": q("flow", flow, "m³/s")},
        "calculation": {
            "steps": [
                {
                    "label": "sensible cooling airflow",
                    "expression": "V_dot = SF P / (rho cp delta_T)",
                    "value": flow,
                    "unit": "m³/s",
                }
            ]
        },
    }


# DOE-HDBK-1169-2003 ch. 7, sensible cooling airflow, rearranged as a mass/energy balance.
# https://www.energy.gov/documents/doe-hdbk-1169-2003chapter-7pdf
register_formula(
    {
        "id": "fluid.sensible-cooling-airflow.v1",
        "title": "현열 제거를 위한 냉각 체적유량",
        "titleEn": "Cooling volumetric flow rate for sensible heat removal",
        "domain": "유체",
        "summary": "Calculates the actual-state cooling volumetric flow rate from a steady sensible heat balance and a user-specified margin factor.",
        "latex": r"\dot V=SF\frac{P}{\rho c_p\Delta T}",
        "sourceIds": ["SRC-DOE-SENSIBLE-COOLING-01"],
        "assumptions": [
            "Steady single-phase sensible heat balance; density and specific heat at constant pressure are mean values suited to the actual operating conditions and temperature range.",
            "Temperature rise is the coolant outlet temperature minus the inlet temperature. It must be greater than zero and is a temperature difference, not an absolute temperature.",
            "The margin factor is a user-selected dimensionless value of at least 1. A value of 1 is the basic sensible heat balance without added margin.",
            "Latent heat, leakage, heat sources not entered, and shaft and electrical work must be considered separately. This calculation is not a safety approval of the equipment or a determination of the minimum ventilation rate.",
            "The result is in m³/s at actual conditions. Multiply by 3600 to express it in m³/h. It is not a reference-condition or standard volumetric flow rate.",
        ],
        "contract": _contract,
        "inputs": {
            "coolingLoad": _quantity_descriptor("power", "W"),
            "fluidDensity": _quantity_descriptor("density", "kg/m³"),
            "specificHeat": _quantity_descriptor("specificHeat", "J/(kg·K)"),
            "temperatureRise": _quantity_descriptor("temperatureDifference", "K"),
            "safetyFactor": _quantity_descriptor("ratio", "1"),
        },
        "outputs": {"requiredActualVolumetricFlow": _quantity_descriptor("flow", "m³/s")},
        "calculate": _sensible_cooling,
    }
)
