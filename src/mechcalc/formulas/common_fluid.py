"""Common fluid formulas (port of ``formulas/common-fluid.js``)."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value
from .design_common import flow_regime
from .helpers import pressure_qv, q, qv, register_formula

_s = num.number_text


def quantity_descriptor(
    kind: str, unit: str, pressure_reference: str | None = None
) -> dict[str, Any]:
    return {
        "type": "quantity",
        "kind": kind,
        "unit": unit,
        "pressureReference": pressure_reference,
        "required": True,
        "nullable": False,
        "when": None,
        "default": None,
        "allowedValues": None,
        "numericDomain": "finite",
        "shape": None,
        "items": None,
    }


_REGIMES = ["laminar", "transitional", "turbulent"]
_REGIME_ASSUMPTION = (
    "flowRegime uses the usual limits for flow in a circular pipe: laminar below Re 2300, "
    "transitional from 2300 to 4000, turbulent above 4000. In the transitional range the "
    "flow may be either; disturbances and inlet conditions decide."
)


def _text_output(allowed: list[str]) -> dict[str, Any]:
    return {
        **quantity_descriptor("ratio", "1"),
        "type": "text",
        "kind": None,
        "unit": None,
        "allowedValues": list(allowed),
    }


def _contract() -> dict[str, Any]:
    return {
        "schemaVersion": "fa.calc.graph-port-contract.v1",
        "status": "complete",
        "inputGroups": [],
    }


def _all_finite(*values: float) -> bool:
    return all(num.is_finite(value) for value in values)


def reject_standard_flow_alias(flow_input: Any) -> None:
    token = flow_input.get("submittedUnitToken") if isinstance(flow_input, dict) else None
    unit_token = token.strip().lower() if isinstance(token, str) else ""
    # Existing unit aliases can normalize Nl/min to L/min for kind=flow;
    # reference conditions are unknown, so these are not actual volume flow.
    if unit_token in ("nl/min", "nlpm"):
        raise num.InputTypeError(
            "Standard (normal) volumetric flow is not accepted; convert it to actual flow first."
        )


# --- fluid.hydraulic-diameter-reynolds-kinematic.v1 --------------------------------------


def _hydraulic_diameter_reynolds_kinematic(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    speed = qv(inputs, "meanSpeed", "speed")
    diameter = qv(inputs, "hydraulicDiameter", "length")
    viscosity = qv(inputs, "kinematicViscosity", "kinematicViscosity")
    if not _all_finite(speed, diameter, viscosity) or speed < 0 or diameter <= 0 or viscosity <= 0:
        raise num.InputRangeError(
            "Velocity must be at least 0, and hydraulic diameter and kinematic viscosity must be finite and positive."
        )
    reynolds = speed * diameter / viscosity
    if not num.is_finite(reynolds) or (speed > 0 and reynolds == 0):
        raise num.InputRangeError("The Reynolds number is out of range.")
    return {
        "outputs": {
            "reynoldsNumber": q("ratio", reynolds, "1"),
            "flowRegime": text_value(flow_regime(reynolds)),
        },
        "calculation": {
            "steps": [
                {
                    "label": "hydraulic-diameter Reynolds number",
                    "expression": "Re = v D_h / ν",
                    "value": reynolds,
                    "unit": "1",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.hydraulic-diameter-reynolds-kinematic.v1",
        "title": "수력직경과 동점도를 이용한 Reynolds 수",
        "titleEn": "Reynolds number from hydraulic diameter and kinematic viscosity",
        "domain": "유체",
        "latex": r"Re=\frac{vD_h}{\nu},\quad D_h=4A/P_{\mathrm{wet}}",
        "sourceIds": ["SRC-NASA-REYNOLDS-01", "SRC-NASA-HYDRAULIC-DIAMETER-01"],
        "assumptions": [
            "Enter the mean velocity, the hydraulic diameter and the kinematic viscosity at the same fluid state. For a circular pipe, the inner diameter equals the hydraulic diameter.",
            "When this Reynolds number for a non-circular passage is used in another correlation, check that correlation's range of applicability separately.",
            _REGIME_ASSUMPTION
            + " For a non-circular duct these circular-pipe limits, applied with the hydraulic diameter, are a rough guide only; narrow slots and annuli can change regime at other values.",
        ],
        "contract": _contract(),
        "inputs": {
            "meanSpeed": quantity_descriptor("speed", "m/s"),
            "hydraulicDiameter": quantity_descriptor("length", "m"),
            "kinematicViscosity": quantity_descriptor("kinematicViscosity", "m²/s"),
        },  # noqa: E501
        "outputs": {
            "reynoldsNumber": quantity_descriptor("ratio", "1"),
            "flowRegime": _text_output(_REGIMES),
        },
        "calculate": _hydraulic_diameter_reynolds_kinematic,
    }
)


# --- fluid.pure-substance-saturated-vapor-fraction.v1 ------------------------------------


def _pure_substance_saturated_vapor_fraction(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    vapor = pressure_qv(inputs, "saturationVaporPressure", "absolute")
    total = pressure_qv(inputs, "totalPressure", "absolute")
    if not _all_finite(vapor, total) or vapor < 0 or total <= 0 or vapor > total:
        raise num.InputRangeError(
            "The absolute saturation vapor pressure must be between 0 and the total absolute pressure, and the total absolute pressure must be positive."
        )
    fraction = vapor / total
    if not num.is_finite(fraction) or (vapor > 0 and fraction == 0):
        raise num.InputRangeError("The saturated vapor fraction is out of range.")
    return {
        "outputs": {"saturatedVolumeFraction": q("ratio", fraction, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "equilibrium saturated vapor volume fraction",
                    "expression": "y_sat = p_sat / P",
                    "value": fraction,
                    "unit": "1",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.pure-substance-saturated-vapor-fraction.v1",
        "title": "순수 물질의 평형 포화 증기 부피분율",
        "titleEn": "Equilibrium saturated vapor volume fraction of a pure substance",
        "domain": "유체",
        "latex": r"y_{\mathrm{sat}}=p_{\mathrm{sat}}/P",
        "sourceIds": ["SRC-CDC-SATURATED-VAPOR-01"],
        "assumptions": [
            "The vapour and liquid of a pure substance are in equilibrium at the same temperature, and the gas mixture is approximated as an ideal gas.",
            "The input saturation vapour pressure and total pressure are absolute pressures at the same state. The result, 0–1, is a volume fraction; multiply by 100 for volume percent.",
            "The saturation fraction is not an actual measured concentration, exposure, flammability limit or safety determination.",
        ],
        "contract": _contract(),
        "inputs": {
            "saturationVaporPressure": quantity_descriptor("pressure", "Pa", "absolute"),
            "totalPressure": quantity_descriptor("pressure", "Pa", "absolute"),
        },  # noqa: E501
        "outputs": {"saturatedVolumeFraction": quantity_descriptor("ratio", "1")},
        "calculate": _pure_substance_saturated_vapor_fraction,
    }
)


# --- fluid.laminar-circular-pipe-darcy-factor.v1 -----------------------------------------
# NASA NTRS 19660025317: Darcy friction factor for fully developed laminar
# circular-pipe flow. This is not the Fanning factor.


def _laminar_circular_pipe_darcy_factor(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    reynolds = qv(inputs, "reynoldsNumber", "ratio")
    if not num.is_finite(reynolds) or reynolds <= 0 or reynolds >= 2300:
        raise num.InputRangeError(
            "The Reynolds number based on pipe inner diameter must be greater than 0 and less than 2300."
        )
    factor = 64 / reynolds
    if not num.is_finite(factor) or factor <= 0:
        raise num.InputRangeError("The Darcy friction factor is out of range.")
    return {
        "outputs": {"darcyFrictionFactor": q("ratio", factor, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "laminar Darcy friction factor",
                    "expression": "f_D = 64 / Re_D",
                    "value": factor,
                    "unit": "1",
                }
            ]
        },  # noqa: E501
    }


register_formula(
    {
        "id": "fluid.laminar-circular-pipe-darcy-factor.v1",
        "title": "원형관 층류 Darcy 마찰계수",
        "titleEn": "Darcy friction factor for laminar flow in a circular pipe",
        "domain": "유체",
        "latex": r"f_D=\frac{64}{Re_D}",
        "sourceIds": ["SRC-NASA-LAMINAR-DARCY-01"],
        "assumptions": [
            "Uses the Reynolds number based on the pipe inner diameter for single-phase steady fully developed laminar flow in a circular pipe.",
            "The result is the Darcy friction factor, not the Fanning friction factor.",
            "Only the range 0 < Re < 2300 is allowed. Transitional and turbulent flow and local losses are not calculated.",
        ],
        "contract": _contract(),
        "inputs": {"reynoldsNumber": quantity_descriptor("ratio", "1")},
        "outputs": {"darcyFrictionFactor": quantity_descriptor("ratio", "1")},
        "calculate": _laminar_circular_pipe_darcy_factor,
    }
)


# --- fluid.laminar-circular-pipe-thermal-entry-length.v1 ---------------------------------
# NASA NTRS 20170005169: a laminar thermal-entry-length estimate, not a
# guarantee that the thermal profile is fully developed at the result.


def _laminar_circular_pipe_thermal_entry_length(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    reynolds = qv(inputs, "reynoldsNumber", "ratio")
    prandtl = qv(inputs, "prandtlNumber", "ratio")
    diameter = qv(inputs, "innerDiameter", "length")
    if (
        not _all_finite(reynolds, prandtl, diameter)
        or reynolds <= 0
        or reynolds > 2300
        or prandtl <= 0
        or diameter <= 0
    ):
        raise num.InputRangeError(
            "Re must be greater than 0 and at most 2300, and Pr and the inner diameter must be finite and greater than 0."
        )
    length = 0.05 * reynolds * prandtl * diameter
    if not num.is_finite(length) or length <= 0:
        raise num.InputRangeError("The thermal entrance length is out of range.")
    return {
        "outputs": {"thermalEntryLength": q("length", length, "m")},
        "calculation": {
            "steps": [
                {
                    "label": "laminar thermal entry length",
                    "expression": "L_t ≈ 0.05 Re_D Pr D",
                    "value": length,
                    "unit": "m",
                }
            ]
        },  # noqa: E501
    }


register_formula(
    {
        "id": "fluid.laminar-circular-pipe-thermal-entry-length.v1",
        "title": "원형관 층류 열적 입구 길이 근사",
        "titleEn": "Approximate thermal entry length for laminar flow in a circular pipe",
        "domain": "유체",
        "latex": r"L_t\approx0.05Re_D Pr D",
        "sourceIds": ["SRC-NASA-THERMAL-ENTRY-01"],
        "assumptions": [
            "An approximation for the thermal entrance length of single-phase laminar flow in a circular pipe.",
            "The Reynolds and Prandtl numbers are evaluated at the same fluid state, and the equation is used only for 0 < Re ≤ 2300 based on the inner diameter.",
            "The actual length may vary depending on the inlet and wall conditions and the definition of fully developed flow.",
        ],
        "contract": _contract(),
        "inputs": {
            "reynoldsNumber": quantity_descriptor("ratio", "1"),
            "prandtlNumber": quantity_descriptor("ratio", "1"),
            "innerDiameter": quantity_descriptor("length", "m"),
        },
        "outputs": {"thermalEntryLength": quantity_descriptor("length", "m")},
        "calculate": _laminar_circular_pipe_thermal_entry_length,
    }
)


# --- fluid.turbulent-circular-pipe-colebrook-darcy-factor.v1 -----------------------------
# Colebrook's implicit Darcy relation, solved in x = 1/sqrt(f_D).


def _turbulent_circular_pipe_colebrook_darcy_factor(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    reynolds = qv(inputs, "reynoldsNumber", "ratio")
    roughness = qv(inputs, "absoluteRoughness", "length")
    diameter = qv(inputs, "innerDiameter", "length")
    if (
        not _all_finite(reynolds, roughness, diameter)
        or reynolds <= 4000
        or reynolds >= 1e8
        or roughness < 0
        or diameter <= 0
    ):
        raise num.InputRangeError(
            "Re must be greater than 4000 and less than 10⁸, roughness must be at least 0, and the inner diameter must be positive."
        )
    relative_roughness = roughness / diameter
    if not num.is_finite(relative_roughness) or relative_roughness > 0.05:
        raise num.InputRangeError("Roughness / inner diameter must be between 0 and 0.05.")
    a = relative_roughness / 3.7
    b = 2.51 / reynolds
    # For the supported domain g(x)=x+2log10(a+bx) is strictly increasing,
    # g(0)<0 and g(100)>0, so bisection has a unique positive root.
    low = 0.0
    high = 100.0
    for _iteration in range(80):
        mid = (low + high) / 2
        if mid + 2 * num.log10(a + b * mid) > 0:
            high = mid
        else:
            low = mid
    inverse_root = (low + high) / 2
    factor = num.div(1, inverse_root * inverse_root)
    if not num.is_finite(factor) or factor <= 0:
        raise num.InputRangeError("The Darcy friction factor is out of range.")
    return {
        "outputs": {"darcyFrictionFactor": q("ratio", factor, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "Colebrook Darcy friction factor",
                    "expression": "1/√f_D = -2 log10(ε/(3.7D) + 2.51/(Re_D √f_D))",
                    "value": factor,
                    "unit": "1",
                }
            ]
        },  # noqa: E501
    }


register_formula(
    {
        "id": "fluid.turbulent-circular-pipe-colebrook-darcy-factor.v1",
        "title": "원형관 난류 Colebrook Darcy 마찰계수",
        "titleEn": "Colebrook Darcy friction factor for turbulent flow in a circular pipe",
        "domain": "유체",
        "latex": r"\frac{1}{\sqrt{f_D}}=-2\log_{10}\!\left(\frac{\epsilon}{3.7D}+\frac{2.51}{Re_D\sqrt{f_D}}\right)",
        "sourceIds": ["SRC-NASA-COLEBROOK-01", "SRC-COLEBROOK-RANGE-01"],
        "assumptions": [
            "Uses the Reynolds number based on inner diameter and the absolute roughness for single-phase steady fully developed turbulent flow in a circular pipe.",
            "Applies only within 4000 < Re < 10⁸ and 0 ≤ roughness/inner diameter ≤ 0.05. Transitional flow and extreme roughness are excluded.",
            "The result is the Darcy factor, not the Fanning factor or a local loss coefficient.",
        ],
        "contract": _contract(),
        "inputs": {
            "reynoldsNumber": quantity_descriptor("ratio", "1"),
            "absoluteRoughness": quantity_descriptor("length", "m"),
            "innerDiameter": quantity_descriptor("length", "m"),
        },
        "outputs": {"darcyFrictionFactor": quantity_descriptor("ratio", "1")},
        "calculate": _turbulent_circular_pipe_colebrook_darcy_factor,
    }
)


# --- fluid.darcy-weisbach-pressure-drop.v1 -----------------------------------------------
# DOE, A Plug-and-Play Duct System Evaluation, printed p. 6, Eq. (2).


def _darcy_weisbach_pressure_drop(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    factor = qv(inputs, "darcyFrictionFactor", "ratio")
    length = qv(inputs, "pipeLength", "length")
    diameter = qv(inputs, "innerDiameter", "length")
    density = qv(inputs, "fluidDensity", "density")
    speed = qv(inputs, "meanSpeed", "speed")
    if (
        not _all_finite(factor, length, diameter, density, speed)
        or factor < 0
        or length < 0
        or diameter <= 0
        or density <= 0
        or speed < 0
    ):
        raise num.InputRangeError(
            "Friction factor, length and velocity must be at least 0, and inner diameter and density must be finite and greater than 0."
        )
    pressure_drop = factor * (length / diameter) * density * speed * speed / 2
    if not num.is_finite(pressure_drop):
        raise num.InputRangeError("The pressure loss must be a finite number.")
    return {
        "outputs": {
            "pressureDrop": q(
                "pressure", pressure_drop, "Pa(d)", {"pressureReference": "differential"}
            )
        },
        "calculation": {
            "numericExpression": (
                f"Δp = {_s(factor)} × ({_s(length)} / {_s(diameter)}) × {_s(density)} × {_s(speed)}² / 2"
                f" = {_s(pressure_drop)} Pa"
            ),
            "steps": [
                {
                    "label": "straight-pipe friction pressure drop",
                    "expression": "Δp = f_D (L/D) ρv²/2",
                    "value": pressure_drop,
                    "unit": "Pa",
                }
            ],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "fluid.darcy-weisbach-pressure-drop.v1",
        "title": "직관 Darcy 마찰 압력손실",
        "titleEn": "Straight pipe Darcy friction pressure drop",
        "domain": "유체",
        "latex": r"\Delta p=f_D\frac{L}{D}\frac{\rho v^2}{2}",
        "sourceIds": ["SRC-DOE-DARCY-01"],
        "assumptions": [
            "Uses a straight pipe of constant inner diameter, the cross-section mean velocity, and a density and Darcy friction factor that are constant over the section.",
            "Velocity and inner diameter must correspond to the same circular pipe cross-section. This equation does not automatically check that the cross-sectional area and inner diameter are consistent.",
            "The input friction factor is the Darcy friction factor, not the Fanning friction factor.",
            "Local losses from bends, valves and the like, elevation differences and abrupt density changes are not included.",
        ],
        "contract": _contract(),
        "inputs": {
            "darcyFrictionFactor": quantity_descriptor("ratio", "1"),
            "pipeLength": quantity_descriptor("length", "m"),
            "innerDiameter": quantity_descriptor("length", "m"),
            "fluidDensity": quantity_descriptor("density", "kg/m³"),
            "meanSpeed": quantity_descriptor("speed", "m/s"),
        },
        "outputs": {"pressureDrop": quantity_descriptor("pressure", "Pa", "differential")},
        "calculate": _darcy_weisbach_pressure_drop,
    }
)


# --- fluid.full-rectangular-duct-hydraulic-radius.v1 -------------------------------------
# FHWA Eq. (4.4): hydraulic radius is area / wetted perimeter.
# NASA CR-145069, printed p. 49 item (6): hydraulic diameter = 4 area / perimeter.


def _full_rectangular_duct_hydraulic_radius(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    width = qv(inputs, "width", "length")
    height = qv(inputs, "height", "length")
    if not _all_finite(width, height) or width <= 0 or height <= 0:
        raise num.InputRangeError("The channel width and height must be finite and greater than 0.")
    # Avoid overflowing width*height or width+height for large finite inputs.
    smaller = num.nan_min(width, height)
    larger = num.nan_max(width, height)
    hydraulic_radius = (smaller / (1 + smaller / larger)) / 2
    hydraulic_diameter = 4 * hydraulic_radius
    if (
        not num.is_finite(hydraulic_radius)
        or not num.is_finite(hydraulic_diameter)
        or hydraulic_radius <= 0
    ):
        raise num.InputRangeError("The hydraulic radius is out of range.")
    return {
        "outputs": {
            "hydraulicRadius": q("length", hydraulic_radius, "m"),
            "hydraulicDiameter": q("length", hydraulic_diameter, "m"),
        },
        "calculation": {
            "steps": [
                {
                    "label": "hydraulic radius",
                    "expression": "R_h = wh / [2(w+h)]",
                    "value": hydraulic_radius,
                    "unit": "m",
                },  # noqa: E501
                {
                    "label": "hydraulic diameter",
                    "expression": "D_h = 4R_h",
                    "value": hydraulic_diameter,
                    "unit": "m",
                },
            ],
        },
    }


register_formula(
    {
        "id": "fluid.full-rectangular-duct-hydraulic-radius.v1",
        "title": "완전 충만 직사각 유로의 수력반경",
        "titleEn": "Hydraulic radius of a completely filled rectangular duct",
        "domain": "유체",
        "latex": r"R_h=\frac{wh}{2(w+h)},\quad D_h=4R_h",
        "sourceIds": ["SRC-FHWA-HYDRAULIC-RADIUS-01", "SRC-NASA-HYDRAULIC-DIAMETER-01"],
        "assumptions": [
            "The rectangular passage is completely full, with fluid in contact with all four sides.",
            "The hydraulic radius is the flow area divided by the wetted perimeter, and the hydraulic diameter is four times that value.",
            "When the hydraulic diameter is used in another flow correlation, that correlation's applicability to non-circular passages must be checked separately.",
        ],
        "contract": _contract(),
        "inputs": {
            "width": quantity_descriptor("length", "m"),
            "height": quantity_descriptor("length", "m"),
        },
        "outputs": {
            "hydraulicRadius": quantity_descriptor("length", "m"),
            "hydraulicDiameter": quantity_descriptor("length", "m"),
        },
        "calculate": _full_rectangular_duct_hydraulic_radius,
    }
)


# --- fluid.ideal-gas-density-from-molar-mass.v1 ------------------------------------------
# NASA equation of state p = rho*(R_u/M)*T. R_u is the exact SI molar
# gas constant evaluated in double precision; temperature is absolute.
MOLAR_GAS_CONSTANT = 8.31446261815324


def _ideal_gas_density_from_molar_mass(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    pressure = pressure_qv(inputs, "absolutePressure", "absolute")
    mass = qv(inputs, "molarMass", "molarMass")
    temperature = qv(inputs, "absoluteTemperature", "temperature")
    if (
        not _all_finite(pressure, mass, temperature)
        or pressure < 0
        or mass <= 0
        or temperature <= 0
    ):
        raise num.InputRangeError(
            "Absolute pressure must be at least 0, and molar mass and absolute temperature must be finite and greater than 0."
        )
    density = num.div(pressure * mass, MOLAR_GAS_CONSTANT * temperature)
    if not num.is_finite(density) or (pressure > 0 and density == 0):
        raise num.InputRangeError("The density is out of range.")
    return {
        "outputs": {"density": q("density", density, "kg/m³")},
        "calculation": {
            "steps": [
                {
                    "label": "ideal gas density",
                    "expression": "rho = p M / (R_u T)",
                    "value": density,
                    "unit": "kg/m³",
                }
            ]
        },  # noqa: E501
    }


register_formula(
    {
        "id": "fluid.ideal-gas-density-from-molar-mass.v1",
        "title": "이상기체의 밀도",
        "titleEn": "Ideal gas density",
        "domain": "유체",
        "latex": r"\rho=\frac{pM}{R_uT}",
        "sourceIds": ["SRC-NASA-IDEAL-GAS-01", "SRC-NIST-MOLAR-GAS-CONSTANT-01"],
        "assumptions": [
            "Applies only to a single gas state that is ideal or for which the ideal gas approximation is valid.",
            "Pressure is absolute pressure and temperature is absolute temperature. For mixtures, enter the mean molar mass corresponding to the state.",
            "The universal molar gas constant is taken as 8.31446261815324 J/(mol·K).",
        ],
        "contract": _contract(),
        "inputs": {
            "absolutePressure": quantity_descriptor("pressure", "Pa", "absolute"),
            "molarMass": quantity_descriptor("molarMass", "kg/mol"),
            "absoluteTemperature": quantity_descriptor("temperature", "K"),
        },
        "outputs": {"density": quantity_descriptor("density", "kg/m³")},
        "calculate": _ideal_gas_density_from_molar_mass,
    }
)


# --- fluid.mass-flow-from-actual-volume-flow.v1 ------------------------------------------


def _mass_flow_from_actual_volume_flow(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    reject_standard_flow_alias(inputs.get("actualVolumetricFlow"))
    flow = qv(inputs, "actualVolumetricFlow", "flow")
    density = qv(inputs, "density", "density")
    if not _all_finite(flow, density) or flow < 0 or density <= 0:
        raise num.InputRangeError(
            "Actual volumetric flow must be at least 0, and density must be finite and greater than 0."
        )
    mass_flow = flow * density
    if not num.is_finite(mass_flow) or (flow > 0 and mass_flow == 0):
        raise num.InputRangeError("The mass flow rate is out of range.")
    return {
        "outputs": {"massFlow": q("massFlow", mass_flow, "kg/s")},
        "calculation": {
            "steps": [
                {
                    "label": "mass flow",
                    "expression": "mass flow = density × actual volume flow",
                    "value": mass_flow,
                    "unit": "kg/s",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.mass-flow-from-actual-volume-flow.v1",
        "title": "실제 체적유량에서 질량유량",
        "titleEn": "Mass flow rate from actual volumetric flow rate",
        "domain": "유체",
        "latex": r"\dot m=\rho Q",
        "sourceIds": ["SRC-NASA-VOLUME-FLOW-01"],
        "assumptions": [
            "The volumetric flow rate is the actual flow measured at the same pressure, temperature and composition as the fluid density.",
            "Convert standard volumetric flow to actual conditions before input.",
        ],  # noqa: E501
        "contract": _contract(),
        "inputs": {
            "actualVolumetricFlow": quantity_descriptor("flow", "m³/s"),
            "density": quantity_descriptor("density", "kg/m³"),
        },  # noqa: E501
        "outputs": {"massFlow": quantity_descriptor("massFlow", "kg/s")},
        "calculate": _mass_flow_from_actual_volume_flow,
    }
)


# --- fluid.actual-volume-flow-from-mass-flow.v1 ------------------------------------------


def _actual_volume_flow_from_mass_flow(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    mass_flow = qv(inputs, "massFlow", "massFlow")
    density = qv(inputs, "density", "density")
    if not _all_finite(mass_flow, density) or mass_flow < 0 or density <= 0:
        raise num.InputRangeError(
            "Mass flow rate must be at least 0, and density must be finite and greater than 0."
        )
    flow = mass_flow / density
    if not num.is_finite(flow) or (mass_flow > 0 and flow == 0):
        raise num.InputRangeError("The volumetric flow rate is out of range.")
    return {
        "outputs": {"actualVolumetricFlow": q("flow", flow, "m³/s")},
        "calculation": {
            "steps": [
                {
                    "label": "actual volume flow",
                    "expression": "actual volume flow = mass flow / density",
                    "value": flow,
                    "unit": "m³/s",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.actual-volume-flow-from-mass-flow.v1",
        "title": "질량유량에서 실제 체적유량",
        "titleEn": "Actual volumetric flow rate from mass flow rate",
        "domain": "유체",
        "latex": r"Q=\frac{\dot m}{\rho}",
        "sourceIds": ["SRC-NASA-VOLUME-FLOW-01"],
        "assumptions": [
            "The density is at the same pressure, temperature and composition as the volumetric flow rate to be determined.",
            "The output is the actual volumetric flow rate at this state, not a standard volumetric flow rate.",
        ],  # noqa: E501
        "contract": _contract(),
        "inputs": {
            "massFlow": quantity_descriptor("massFlow", "kg/s"),
            "density": quantity_descriptor("density", "kg/m³"),
        },
        "outputs": {"actualVolumetricFlow": quantity_descriptor("flow", "m³/s")},
        "calculate": _actual_volume_flow_from_mass_flow,
    }
)


# --- fluid.circular-pipe-reynolds-dynamic-viscosity.v1 -----------------------------------


def _circular_pipe_reynolds_dynamic_viscosity(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    density = qv(inputs, "density", "density")
    speed = qv(inputs, "meanSpeed", "speed")
    diameter = qv(inputs, "innerDiameter", "length")
    viscosity = qv(inputs, "dynamicViscosity", "dynamicViscosity")
    if (
        not _all_finite(density, speed, diameter, viscosity)
        or density <= 0
        or speed < 0
        or diameter <= 0
        or viscosity <= 0
    ):
        raise num.InputRangeError(
            "Density, inner diameter and dynamic viscosity must be greater than 0, and the speed must be at least 0; all must be finite."
        )
    reynolds = density * speed * diameter / viscosity
    if not num.is_finite(reynolds) or (speed > 0 and reynolds == 0):
        raise num.InputRangeError("The Reynolds number is out of range.")
    return {
        "outputs": {
            "reynoldsNumber": q("ratio", reynolds, "1"),
            "flowRegime": text_value(flow_regime(reynolds)),
        },
        "calculation": {
            "steps": [
                {
                    "label": "Reynolds number",
                    "expression": "Re = rho v D / dynamic viscosity",
                    "value": reynolds,
                    "unit": "1",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.circular-pipe-reynolds-dynamic-viscosity.v1",
        "title": "원형관 Reynolds 수 (동적 점도 입력)",
        "titleEn": "Circular pipe Reynolds number (dynamic viscosity input)",
        "domain": "유체",
        "latex": r"Re=\frac{\rho vD}{\mu}",
        "sourceIds": ["SRC-NASA-REYNOLDS-01"],
        "assumptions": [
            "Uses the pipe inner diameter as the characteristic length and the magnitude of the cross-sectional mean velocity.",
            "Density and dynamic viscosity correspond to the same fluid at the same operating state.",
            "Do not confuse dynamic viscosity μ with kinematic viscosity ν.",
            _REGIME_ASSUMPTION,
        ],  # noqa: E501
        "contract": _contract(),
        "inputs": {
            "density": quantity_descriptor("density", "kg/m³"),
            "meanSpeed": quantity_descriptor("speed", "m/s"),
            "innerDiameter": quantity_descriptor("length", "m"),
            "dynamicViscosity": quantity_descriptor("dynamicViscosity", "Pa·s"),
        },
        "outputs": {
            "reynoldsNumber": quantity_descriptor("ratio", "1"),
            "flowRegime": _text_output(_REGIMES),
        },
        "calculate": _circular_pipe_reynolds_dynamic_viscosity,
    }
)


# --- fluid.prandtl-number.v1 -------------------------------------------------------------


def _prandtl_number(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    cp = qv(inputs, "specificHeat", "specificHeat")
    viscosity = qv(inputs, "dynamicViscosity", "dynamicViscosity")
    conductivity = qv(inputs, "thermalConductivity", "thermalConductivity")
    if (
        not _all_finite(cp, viscosity, conductivity)
        or cp <= 0
        or viscosity <= 0
        or conductivity <= 0
    ):
        raise num.InputRangeError(
            "Specific heat at constant pressure, dynamic viscosity and thermal conductivity must be finite and greater than 0."
        )
    prandtl = cp * viscosity / conductivity
    if not num.is_finite(prandtl) or prandtl <= 0:
        raise num.InputRangeError("The Prandtl number is out of range.")
    return {
        "outputs": {"prandtlNumber": q("ratio", prandtl, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "Prandtl number",
                    "expression": "Pr = cp mu / k",
                    "value": prandtl,
                    "unit": "1",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.prandtl-number.v1",
        "title": "Prandtl 수",
        "titleEn": "Prandtl number",
        "domain": "유체",
        "latex": r"Pr=\frac{c_p\mu}{k}",
        "sourceIds": ["SRC-NASA-PRANDTL-01"],
        "assumptions": [
            "Specific heat cp is the mass-based specific heat at constant pressure, and viscosity μ is the dynamic viscosity.",
            "Specific heat, viscosity and thermal conductivity correspond to the same fluid at the same temperature and pressure.",
        ],  # noqa: E501
        "contract": _contract(),
        "inputs": {
            "specificHeat": quantity_descriptor("specificHeat", "J/(kg·K)"),
            "dynamicViscosity": quantity_descriptor("dynamicViscosity", "Pa·s"),
            "thermalConductivity": quantity_descriptor("thermalConductivity", "W/(m·K)"),
        },
        "outputs": {"prandtlNumber": quantity_descriptor("ratio", "1")},
        "calculate": _prandtl_number,
    }
)


# --- fluid.ideal-isentropic-choked-mass-flow.v1 ------------------------------------------


def _ideal_isentropic_choked_mass_flow(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    area = qv(inputs, "throatArea", "area")
    pressure = pressure_qv(inputs, "upstreamStagnationPressure", "absolute")
    temperature = qv(inputs, "upstreamStagnationTemperature", "temperature")
    gamma = qv(inputs, "specificHeatRatio", "ratio")
    gas_constant = qv(inputs, "specificGasConstant", "specificGasConstant")
    if (
        not _all_finite(area, pressure, temperature, gamma, gas_constant)
        or area <= 0
        or pressure <= 0
        or temperature <= 0
        or gamma <= 1
        or gas_constant <= 0
    ):
        raise num.InputRangeError(
            "Area, stagnation absolute pressure, stagnation temperature and gas constant must be positive, and the specific heat ratio must be greater than 1."
        )
    # log1p preserves the finite gamma→1 limit and log-domain products avoid
    # premature overflow for individually finite positive engineering inputs.
    delta = gamma - 1
    exponent = (num.div(gamma, delta) + num.div(1, delta)) / 2
    log_flow = (
        num.log(area)
        + num.log(pressure)
        + 0.5 * (num.log(gamma) - num.log(gas_constant) - num.log(temperature))
        - exponent * num.log1p(delta / 2)
    )
    mass_flow = num.exp(log_flow)
    if not num.is_finite(mass_flow) or mass_flow <= 0:
        raise num.InputRangeError("The choked mass flow rate is out of range.")
    return {
        "outputs": {"massFlow": q("massFlow", mass_flow, "kg/s")},
        "calculation": {
            "steps": [
                {
                    "label": "ideal choked mass flow",
                    "expression": "m_dot = A*p_t*sqrt(gamma/(R*T_t))*(2/(gamma+1))^((gamma+1)/(2*(gamma-1)))",
                    "value": mass_flow,
                    "unit": "kg/s",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.ideal-isentropic-choked-mass-flow.v1",
        "title": "완전기체 이상 노즐의 초크 질량유량",
        "titleEn": "Choked mass flow rate of an ideal nozzle for a perfect gas",
        "domain": "유체",
        "latex": r"\dot m_*=A_*p_t\sqrt{\frac{\gamma}{R T_t}}\left(\frac{2}{\gamma+1}\right)^{\frac{\gamma+1}{2(\gamma-1)}}",
        "sourceIds": ["SRC-NASA-CHOKED-MASS-FLOW-01"],
        "assumptions": [
            "Isentropic flow of a calorically perfect ideal gas through an ideal nozzle with a Mach number of 1 at the throat.",
            "Pressure and temperature are the upstream stagnation absolute pressure and stagnation absolute temperature; area is the cross-sectional area of the choked throat.",
            "Losses and heat transfer are neglected. Actual nozzle discharge coefficients and measured ISO 6358 valve coefficients are not included.",
            "γ is the ratio of specific heats at constant pressure and constant volume, and R is the specific gas constant of the gas on a mass basis.",
        ],
        "contract": _contract(),
        "inputs": {
            "throatArea": quantity_descriptor("area", "m²"),
            "upstreamStagnationPressure": quantity_descriptor("pressure", "Pa", "absolute"),
            "upstreamStagnationTemperature": quantity_descriptor("temperature", "K"),
            "specificHeatRatio": quantity_descriptor("ratio", "1"),
            "specificGasConstant": quantity_descriptor("specificGasConstant", "J/(kg·K)"),
        },
        "outputs": {"massFlow": quantity_descriptor("massFlow", "kg/s")},
        "calculate": _ideal_isentropic_choked_mass_flow,
    }
)


# --- fluid.sensible-heat-to-fluid.v1 -----------------------------------------------------


def _sensible_heat_to_fluid(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    from .fluid_properties import KELVIN, TABLES, properties, specific_heat

    inlet = qv(inputs, "inletTemperature", "temperature")
    outlet = qv(inputs, "outletTemperature", "temperature")
    if not _all_finite(inlet, outlet) or inlet <= 0 or outlet <= 0:
        raise num.InputRangeError(
            "The inlet and outlet absolute temperatures must be finite and greater than 0."
        )
    fluid = inputs.get("fluid")
    if fluid is not None:
        fluid = fluid.get("value") if isinstance(fluid, dict) else fluid
        if fluid not in TABLES:
            raise num.InputRangeError(f"fluid must be one of: {', '.join(TABLES)}.")
    steps: list[dict[str, Any]] = []
    outputs: dict[str, Any] = {}
    has_mass = inputs.get("massFlow") is not None
    has_volume = inputs.get("actualVolumetricFlow") is not None
    if has_mass == has_volume:
        raise num.InputRangeError(
            "Give massFlow, or actualVolumetricFlow with density or fluid (water or air); one of them."
        )
    if has_mass:
        if inputs.get("density") is not None:
            raise num.InputRangeError("density is used only with actualVolumetricFlow.")
        flow = qv(inputs, "massFlow", "massFlow")
    else:
        volume = qv(inputs, "actualVolumetricFlow", "flow")
        if inputs.get("density") is not None:
            density = qv(inputs, "density", "density")
        elif fluid is not None:
            density = properties(fluid, round(inlet - KELVIN, 9))[0]
            steps.append(
                {
                    "label": f"density of {fluid} at the inlet temperature",
                    "expression": "rho(T_in)",
                    "value": density,
                    "unit": "kg/m³",
                }
            )
        else:
            raise num.InputRangeError(
                "actualVolumetricFlow needs density, or fluid (water or air) for the table density."
            )
        if density <= 0 or volume < 0:
            raise num.InputRangeError("density must be above 0 and the flow at least 0.")
        flow = volume * density
        outputs["massFlowUsed"] = q("massFlow", flow, "kg/s")
        steps.append(
            {
                "label": "mass flow",
                "expression": "mass_flow = rho V_dot",
                "value": flow,
                "unit": "kg/s",
            }
        )
    if inputs.get("specificHeat") is not None:
        heat = qv(inputs, "specificHeat", "specificHeat")
    elif fluid is not None:
        properties(fluid, round(outlet - KELVIN, 9))  # both ends inside the table
        heat = specific_heat(fluid, round((inlet + outlet) / 2 - KELVIN, 9))
        outputs["specificHeatUsed"] = q("specificHeat", heat, "kJ/(kg·K)")
        steps.append(
            {
                "label": f"cp of {fluid} at the mean temperature",
                "expression": "cp((T_in + T_out)/2)",
                "value": heat,
                "unit": "J/(kg·K)",
            }
        )
    else:
        raise num.InputRangeError(
            "Give specificHeat, or fluid (water or air) to read cp from the table."
        )
    if not _all_finite(flow, heat) or flow < 0 or heat <= 0:
        raise num.InputRangeError(
            "Mass flow rate must be at least 0, and specific heat must be finite and greater than 0."
        )
    delta = outlet - inlet
    power = flow * heat * delta
    if not num.is_finite(power) or (flow > 0 and delta != 0 and power == 0):
        raise num.InputRangeError("The sensible heat rate is out of range.")
    outputs["heatToFluid"] = q("power", power, "W")
    steps.append(
        {
            "label": "sensible heat to fluid",
            "expression": "Q_fluid = mass_flow cp (T_out - T_in)",
            "value": power,
            "unit": "W",
        }
    )
    return {"outputs": outputs, "calculation": {"steps": steps}}


register_formula(
    {
        "id": "fluid.sensible-heat-to-fluid.v1",
        "keywords": [
            "현열",
            "냉각수 열량",
            "냉각수 온도 상승",
            "공기 가열량",
            "열량",
            "sensible heat",
            "coolant heat",
            "water heat pickup",
            "air heat pickup",
        ],
        "title": "유체가 얻는 현열 전달률 (공기·액체)",
        "titleEn": "Sensible heat transfer rate to a flowing fluid (air or liquid)",
        "domain": "유체",
        "latex": r"\dot Q_{\mathrm{fluid}}=\dot m\,c_p(T_{\mathrm{out}}-T_{\mathrm{in}}),\quad \dot m=\rho\dot V",
        "sourceIds": ["SRC-MIT-HEAT-EXCHANGER-01"],
        "assumptions": [
            "Single-phase steady flow; the specific heat at constant pressure is constant or is the mean value over the specified temperature range.",
            "Heat gained by the fluid is defined as positive. The heat transferred to the wall in the MIT source has the opposite sign.",
            "Changes in kinetic and potential energy, phase change, and separate power terms such as shaft work and electrical work are neglected.",
            "Give massFlow, or actualVolumetricFlow with density, or with fluid (water or air) for the density from fluid.water-air-properties.v1 at the inlet temperature (about 1 atm). specificHeat may also come from the same table for the named fluid, at the mean of the inlet and outlet temperatures; a given value overrides it.",
        ],
        "contract": _contract(),
        "inputs": {
            "massFlow": {**quantity_descriptor("massFlow", "kg/s"), "required": False},
            "actualVolumetricFlow": {**quantity_descriptor("flow", "m³/s"), "required": False},
            "density": {**quantity_descriptor("density", "kg/m³"), "required": False},
            "fluid": {**_text_output(["water", "air"]), "required": False},
            "specificHeat": {**quantity_descriptor("specificHeat", "J/(kg·K)"), "required": False},
            "inletTemperature": quantity_descriptor("temperature", "K"),
            "outletTemperature": quantity_descriptor("temperature", "K"),
        },
        "outputs": {
            "massFlowUsed": {**quantity_descriptor("massFlow", "kg/s"), "required": False},
            "specificHeatUsed": {
                **quantity_descriptor("specificHeat", "J/(kg·K)"),
                "required": False,
            },
            "heatToFluid": quantity_descriptor("power", "W"),
        },
        "calculate": _sensible_heat_to_fluid,
    }
)


# --- fluid.circular-pipe-heat-transfer-coefficient.v1 ------------------------------------


def _circular_pipe_heat_transfer_coefficient(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    nu = qv(inputs, "nusseltNumber", "ratio")
    conductivity = qv(inputs, "thermalConductivity", "thermalConductivity")
    diameter = qv(inputs, "innerDiameter", "length")
    if not _all_finite(nu, conductivity, diameter) or nu < 0 or conductivity <= 0 or diameter <= 0:
        raise num.InputRangeError(
            "Nu must be at least 0, and thermal conductivity and inner diameter must be finite and greater than 0."
        )
    coefficient = nu * conductivity / diameter
    if not num.is_finite(coefficient) or (nu > 0 and coefficient == 0):
        raise num.InputRangeError("The heat transfer coefficient is out of range.")
    return {
        "outputs": {
            "heatTransferCoefficient": q("heatTransferCoefficient", coefficient, "W/(m²·K)")
        },
        "calculation": {
            "steps": [
                {
                    "label": "convective heat transfer coefficient",
                    "expression": "h = Nu k / D",
                    "value": coefficient,
                    "unit": "W/(m²·K)",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.circular-pipe-heat-transfer-coefficient.v1",
        "title": "원형관 대류 열전달계수",
        "titleEn": "Circular pipe convective heat transfer coefficient",
        "domain": "유체",
        "latex": r"h=\frac{Nu\,k}{D}",
        "sourceIds": ["SRC-NASA-NUSSELT-TRANSFER-01"],
        "assumptions": [
            "D is the inner diameter of the same circular pipe, and k is the thermal conductivity of the fluid at the relevant temperature and pressure.",
            "Input Nu is the Nusselt number matching the cross-section, fluid state, and flow and thermal boundary conditions concerned.",
            "This equation does not select a Nu correlation or guarantee that correlation's applicability or accuracy.",
        ],
        "contract": _contract(),
        "inputs": {
            "nusseltNumber": quantity_descriptor("ratio", "1"),
            "thermalConductivity": quantity_descriptor("thermalConductivity", "W/(m·K)"),
            "innerDiameter": quantity_descriptor("length", "m"),
        },
        "outputs": {
            "heatTransferCoefficient": quantity_descriptor("heatTransferCoefficient", "W/(m²·K)")
        },
        "calculate": _circular_pipe_heat_transfer_coefficient,
    }
)


# --- fluid.water-dynamic-viscosity-0p1mpa.v1 ---------------------------------------------


def _water_dynamic_viscosity_0p1mpa(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    temperature = qv(inputs, "absoluteTemperature", "temperature")
    if not num.is_finite(temperature) or temperature < 273.16 or temperature > 372.75:
        raise num.InputRangeError(
            "For liquid water at 0.1 MPa, the temperature must be between 273.16 and 372.75 K."
        )
    t = temperature / 300
    viscosity = 1e-6 * (
        280.68 * num.pow(t, -1.9)
        + 511.45 * num.pow(t, -7.7)
        + 61.131 * num.pow(t, -19.6)
        + 0.45903 * num.pow(t, -40)
    )
    return {
        "outputs": {"dynamicViscosity": q("dynamicViscosity", viscosity, "Pa·s")},
        "calculation": {
            "steps": [
                {
                    "label": "water dynamic viscosity",
                    "expression": "NIST Eq.7 and Table 5, p = 0.1 MPa",
                    "value": viscosity,
                    "unit": "Pa·s",
                }
            ]
        },
    }  # noqa: E501


register_formula(
    {
        "id": "fluid.water-dynamic-viscosity-0p1mpa.v1",
        "title": "0.1 MPa 안정 액체 물의 동적 점도",
        "titleEn": "Dynamic viscosity of stable liquid water at 0.1 MPa",
        "domain": "유체",
        "latex": r"\mu=10^{-6}\sum_{i=1}^4 a_i\left(\frac{T}{300\,\mathrm K}\right)^{b_i}\ \mathrm{Pa\,s}",
        "sourceIds": ["SRC-NIST-WATER-VISCOSITY-01"],
        "assumptions": [
            "This equation is for pure water in the stable liquid region at an absolute pressure of 0.1 MPa.",
            "The range of use is limited to 273.16 K to 372.75 K inclusive, within the stable liquid region of the source.",
            "Over this range the source gives an expanded uncertainty of about 1% (k=2). Do not apply to other pressures, fluids or states.",
        ],  # noqa: E501
        "contract": _contract(),
        "inputs": {"absoluteTemperature": quantity_descriptor("temperature", "K")},
        "outputs": {"dynamicViscosity": quantity_descriptor("dynamicViscosity", "Pa·s")},
        "calculate": _water_dynamic_viscosity_0p1mpa,
    }
)


# --- fluid.cross-section-mean-speed.v1 ---------------------------------------------------
# NASA's swept volume V = A v t gives the actual volumetric flow Q = A v.
# `flow` means volumetric flow at the actual cross-section, not standard flow.


def _circular_pipe_speed_or_diameter(flow: float, inputs: dict[str, Any]) -> dict[str, Any]:
    """Mean speed from the inner diameter of a round pipe, or the inner diameter for a target
    mean speed: v = Q/(πd²/4), d = √(4Q/(πv))."""
    if inputs.get("innerDiameter") is not None:
        diameter = qv(inputs, "innerDiameter", "length")
        if not num.is_finite(diameter) or diameter <= 0:
            raise num.InputRangeError("innerDiameter must be above 0.")
        area = math.pi * diameter**2 / 4
        speed = flow / area
        outputs = {"meanSpeed": q("speed", speed, "m/s"), "flowArea": q("area", area, "mm²")}
        trace = (
            f"A = π·{_s(diameter)}²/4 = {_s(area)} m²; v_avg = {_s(flow)} / {_s(area)}"
            f" = {_s(speed)} m/s"
        )
        steps = [
            {"label": "flow area", "expression": "A = pi d^2 / 4", "value": area, "unit": "m²"},
            {"label": "cross-section mean speed", "expression": "v_avg = Q / A", "value": speed, "unit": "m/s"},
        ]  # fmt: skip
    else:
        target = qv(inputs, "targetSpeed", "speed")
        if not num.is_finite(target) or target <= 0:
            raise num.InputRangeError("targetSpeed must be above 0.")
        area = flow / target
        diameter = math.sqrt(4 * area / math.pi)
        outputs = {"innerDiameter": q("length", diameter, "mm"), "flowArea": q("area", area, "mm²")}
        trace = (
            f"A = {_s(flow)} / {_s(target)} = {_s(area)} m²; d = √(4·{_s(area)}/π)"
            f" = {_s(diameter)} m"
        )
        steps = [
            {"label": "flow area", "expression": "A = Q / v", "value": area, "unit": "m²"},
            {"label": "inner diameter", "expression": "d = sqrt(4 A / pi)", "value": diameter, "unit": "m"},
        ]  # fmt: skip
    if not all(num.is_finite(item["value"]) for item in outputs.values()):
        raise num.InputRangeError("The result is not a finite number; check the inputs.")
    return {"outputs": outputs, "calculation": {"numericExpression": trace, "steps": steps}}


def _cross_section_mean_speed(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    reject_standard_flow_alias(inputs.get("actualVolumetricFlow"))
    flow = qv(inputs, "actualVolumetricFlow", "flow")
    if not num.is_finite(flow) or flow < 0:
        raise num.InputRangeError(
            "The actual volumetric flow magnitude must be a finite number of at least 0."
        )
    given = [n for n in ("flowArea", "innerDiameter", "targetSpeed") if inputs.get(n) is not None]
    if len(given) != 1:
        raise num.InputRangeError("Give exactly one of flowArea, innerDiameter and targetSpeed.")
    if given != ["flowArea"]:
        return _circular_pipe_speed_or_diameter(flow, inputs)
    area = qv(inputs, "flowArea", "area")
    if not num.is_finite(area) or area <= 0:
        raise num.InputRangeError("The flow cross-section area must be finite and greater than 0.")
    speed = flow / area
    if not num.is_finite(speed):
        raise num.InputRangeError("The mean velocity must be a finite number.")
    return {
        "outputs": {"meanSpeed": q("speed", speed, "m/s")},
        "calculation": {
            "numericExpression": f"v_avg = {_s(flow)} / {_s(area)} = {_s(speed)} m/s",
            "steps": [
                {
                    "label": "cross-section mean speed",
                    "expression": "v_avg = Q / A",
                    "value": speed,
                    "unit": "m/s",
                }
            ],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "fluid.cross-section-mean-speed.v1",
        "title": "유로 단면 평균 유속",
        "titleEn": "Mean flow velocity over a flow cross-section",
        "domain": "유체",
        "latex": r"v_{\mathrm{avg}}=\frac{Q}{A}",
        "sourceIds": ["SRC-NASA-VOLUME-FLOW-01"],
        "keywords": [
            "유속",
            "배관 유속",
            "호스 유속",
            "관 내경",
            "배관 지름",
            "유량",
            "pipe velocity",
            "flow velocity",
            "hose velocity",
            "pipe diameter",
            "pipe sizing",
        ],
        "summary": "Mean flow velocity v = Q/A over a flow cross-section; for a round pipe or hose, from the inner diameter, A = πd²/4, or the inner diameter that gives a target mean velocity.",
        "assumptions": [
            "Q is the volumetric flow rate measured at the actual conditions in the relevant flow cross-section. Convert standard or reference-condition volumetric flow rates before input.",
            "The result is the magnitude of the cross-sectional mean velocity, not the local maximum velocity or the velocity distribution.",
            "Give exactly one of flowArea (any cross-section), innerDiameter (a round pipe or hose, A = πd²/4, gives meanSpeed and flowArea) or targetSpeed (gives the round inner diameter d = √(4Q/(πv)) and flowArea for that mean velocity).",
        ],
        "contract": _contract(),
        "inputs": {
            "actualVolumetricFlow": quantity_descriptor("flow", "m³/s"),
            "flowArea": {**quantity_descriptor("area", "m²"), "required": False},
            "innerDiameter": {**quantity_descriptor("length", "m"), "required": False},
            "targetSpeed": {**quantity_descriptor("speed", "m/s"), "required": False},
        },
        "outputs": {
            "meanSpeed": {**quantity_descriptor("speed", "m/s"), "required": False},
            "flowArea": {**quantity_descriptor("area", "m²"), "required": False},
            "innerDiameter": {**quantity_descriptor("length", "m"), "required": False},
        },
        "calculate": _cross_section_mean_speed,
    }
)
