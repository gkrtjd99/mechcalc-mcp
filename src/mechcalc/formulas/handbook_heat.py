"""Pipe length at constant wall temperature, and the coolant flow (air or liquid) for a heat load."""

from __future__ import annotations

import math

from .. import numeric as num
from .design_common import read_choice, shown, step
from .fluid_properties import KELVIN, TABLES, properties, specific_heat
from .helpers import q, qv, register_formula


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
        raise num.InputRangeError(
            "Flow rate, specific heat, heat transfer coefficient, inner diameter and absolute temperatures must all be greater than 0."
        )
    inlet_delta = wall - inlet
    outlet_delta = wall - outlet
    if inlet_delta == 0 or outlet_delta == 0 or num.sign(inlet_delta) != num.sign(outlet_delta):
        raise num.InputRangeError(
            "The inlet and outlet temperatures must differ from the wall temperature and lie on the same side of it."
        )
    inlet_distance = abs(inlet_delta)
    outlet_distance = abs(outlet_delta)
    if outlet_distance > inlet_distance:
        raise num.InputRangeError(
            "The outlet temperature cannot be farther from the wall temperature than the inlet temperature."
        )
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
            raise num.InputRangeError("The pipe length is out of range.")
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


def _coolant_properties(inputs, rise):
    """(ρ, cp, steps, outputs): given, or read for the named fluid (water or air) from
    fluid.water-air-properties.v1, ρ at fluidTemperature (default 20 °C) and cp at the mean
    coolant temperature fluidTemperature + ΔT/2."""
    fluid = None
    if inputs.get("fluid") is not None:
        fluid = read_choice(inputs, "fluid", list(TABLES))
    elif inputs.get("fluidTemperature") is not None:
        raise num.InputRangeError("fluidTemperature goes with fluid (water or air).")
    celsius = (
        round(qv(inputs, "fluidTemperature", "temperature") - KELVIN, 9)
        if inputs.get("fluidTemperature") is not None
        else 20.0
    )
    steps, outputs = [], {}
    if inputs.get("fluidDensity") is not None:
        density = qv(inputs, "fluidDensity", "density")
    elif fluid is not None:
        density = properties(fluid, celsius)[0]
        outputs["densityUsed"] = q("density", density, "kg/m³")
        steps.append(
            step("densityUsed", f"ρ of {fluid} at {celsius:g} °C", "density", density, "kg/m³")
        )
    else:
        raise num.InputRangeError(
            "Give fluidDensity, or fluid (water or air) to read it from the table."
        )
    if inputs.get("specificHeat") is not None:
        heat = qv(inputs, "specificHeat", "specificHeat")
    elif fluid is not None:
        mean = round(celsius + rise / 2, 9)
        properties(fluid, round(celsius + rise, 9))  # the outlet must be inside the table too
        heat = specific_heat(fluid, mean)
        outputs["specificHeatUsed"] = q("specificHeat", heat, "kJ/(kg·K)")
        steps.append(
            step(
                "specificHeatUsed",
                f"cp of {fluid} at {mean:g} °C (mean)",
                "specificHeat",
                heat,
                "kJ/(kg·K)",
            )
        )
    else:
        raise num.InputRangeError(
            "Give specificHeat, or fluid (water or air) to read it from the table."
        )
    return density, heat, steps, outputs


def _sensible_cooling(inputs, _context=None):
    power = qv(inputs, "coolingLoad", "power")
    rise = qv(inputs, "temperatureRise", "temperatureDifference")
    factor = 1.0 if inputs.get("safetyFactor") is None else qv(inputs, "safetyFactor", "ratio")
    if power <= 0 or rise <= 0 or factor < 1:
        raise num.InputRangeError(
            "Heat to remove and temperature rise must be positive, and the margin factor must be at least 1."
        )
    density, heat, steps, outputs = _coolant_properties(inputs, rise)
    if density <= 0 or heat <= 0:
        raise num.InputRangeError("Density and specific heat must be positive.")
    log_flow = num.log(power) + num.log(factor) - num.log(density) - num.log(heat) - num.log(rise)
    flow = num.exp(log_flow)
    if not num.is_finite(flow) or flow <= 0:
        raise num.InputRangeError("The cooling volumetric flow rate is out of range.")
    mass_flow = flow * density
    outputs["requiredActualVolumetricFlow"] = q("flow", flow, "m³/s")
    outputs["requiredMassFlow"] = q("massFlow", mass_flow, "kg/s")
    steps += [
        {
            "label": "sensible cooling airflow",
            "expression": "V_dot = SF P / (rho cp delta_T)",
            "value": flow,
            "unit": "m³/s",
        },
        {
            "label": "cooling mass flow",
            "expression": "m_dot = SF P / (cp delta_T) = rho V_dot",
            "value": mass_flow,
            "unit": "kg/s",
        },
    ]
    return {
        "outputs": outputs,
        "calculation": {
            "steps": steps,
            "numericExpression": (
                f"V = {factor:g} × {shown('power', power, 'W')} / ({shown('density', density, 'kg/m³')}"
                f" × {shown('specificHeat', heat, 'J/(kg·K)')} × {shown('temperatureDifference', rise, 'K')})"
                f" = {shown('flow', flow, 'L/min')}; m = {shown('massFlow', mass_flow, 'kg/s')}"
            ),
        },
    }


# DOE-HDBK-1169-2003 ch. 7, sensible cooling airflow, rearranged as a mass/energy balance.
# https://www.energy.gov/documents/doe-hdbk-1169-2003chapter-7pdf
register_formula(
    {
        "id": "fluid.sensible-cooling-airflow.v1",
        "keywords": [
            "냉각수",
            "냉각수 유량",
            "냉각 유량",
            "냉각 풍량",
            "필요 풍량",
            "환기량",
            "발열 제거",
            "현열",
            "칠러",
            "cooling water",
            "coolant flow",
            "cooling airflow",
            "air flow for cooling",
            "heat removal",
            "fan sizing",
            "chiller",
        ],
        "title": "냉각 유체 유량 (공기·액체): 열부하를 빼낼 체적·질량유량",
        "titleEn": "Coolant flow of air or liquid to carry away a heat load",
        "domain": "유체",
        "summary": "The flow of cooling air or liquid (water, oil, coolant) that carries away a heat load with a given temperature rise of the coolant, from a steady sensible heat balance with a margin factor: the volumetric flow at actual conditions and the mass flow. For water or dry air the density and specific heat may come from the property tables.",
        "latex": r"\dot V=SF\frac{P}{\rho c_p\Delta T},\quad \dot m=\rho\dot V=SF\frac{P}{c_p\Delta T}",
        "sourceIds": ["SRC-DOE-SENSIBLE-COOLING-01"],
        "assumptions": [
            "Steady single-phase sensible heat balance; density and specific heat at constant pressure are mean values suited to the actual operating conditions and temperature range.",
            "Temperature rise is the coolant outlet temperature minus the inlet temperature. It must be greater than zero and is a temperature difference, not an absolute temperature.",
            "The margin factor is a user-selected dimensionless value of at least 1. A value of 1 is the basic sensible heat balance without added margin.",
            "safetyFactor is optional and defaults to 1 (no margin); it only scales the flow, so the flows for another margin are these times that factor.",
            "Latent heat, leakage, heat sources not entered, and shaft and electrical work must be considered separately. This calculation is not a safety approval of the equipment or a determination of the minimum ventilation rate.",
            "The result is in m³/s at actual conditions. Multiply by 3600 to express it in m³/h. It is not a reference-condition or standard volumetric flow rate.",
            "Works for any coolant, gas or liquid: give fluidDensity and specificHeat, or fluid (water or air) to read them from fluid.water-air-properties.v1 at about 1 atm, the density at fluidTemperature (default 20 °C, the temperature where the flow is stated, usually the inlet) and cp at the mean coolant temperature fluidTemperature + ΔT/2. A given fluidDensity or specificHeat overrides the table value.",
            "requiredMassFlow is ρ·V̇ = SF·P/(cp·ΔT); it does not depend on the density.",
        ],
        "contract": _contract,
        "inputs": {
            "coolingLoad": _quantity_descriptor("power", "W"),
            "fluidDensity": {**_quantity_descriptor("density", "kg/m³"), "required": False},
            "specificHeat": {**_quantity_descriptor("specificHeat", "J/(kg·K)"), "required": False},
            "fluid": {
                **_quantity_descriptor("ratio", "1"),
                "type": "text",
                "kind": None,
                "unit": None,
                "required": False,
                "allowedValues": list(TABLES),
            },
            "fluidTemperature": {**_quantity_descriptor("temperature", "K"), "required": False},
            "temperatureRise": _quantity_descriptor("temperatureDifference", "K"),
            "safetyFactor": {
                **_quantity_descriptor("ratio", "1"),
                "required": False,
                "default": {"kind": "literal", "value": 1},
            },
        },
        "outputs": {
            "densityUsed": {**_quantity_descriptor("density", "kg/m³"), "required": False},
            "specificHeatUsed": {
                **_quantity_descriptor("specificHeat", "J/(kg·K)"),
                "required": False,
            },
            "requiredActualVolumetricFlow": _quantity_descriptor("flow", "m³/s"),
            "requiredMassFlow": _quantity_descriptor("massFlow", "kg/s"),
        },
        "calculate": _sensible_cooling,
    }
)
