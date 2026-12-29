"""Density, viscosity and specific heat of liquid water and dry air at atmospheric pressure as
functions of temperature, interpolated in sourced tables, for chaining into Reynolds-number,
pressure-drop and heating formulas."""

from __future__ import annotations

import bisect
from typing import Any

from .. import numeric as num
from ..verification_tables import sources
from .design_common import (
    choice,
    contract,
    out,
    quantity,
    read,
    read_choice,
    result,
    shown,
    step,
)
from .helpers import register_formula

KELVIN = 273.15

# Water, NIST Chemistry WebBook (IAPWS-95; viscosity IAPWS 2008): liquid at 0.101325 MPa
# for 0.01 to 99 °C, and at 0.102 MPa for 100 °C (water boils at 99.97 °C at 1 atm).
WATER_TEMPERATURE = [0.01] + [float(t) for t in range(1, 101)]  # °C
WATER_DENSITY = [  # kg/m³ at 0.01, 1, 2, ..., 100 °C
    999.84,
    999.9,
    999.94,
    999.97,
    999.97,
    999.97,
    999.94,
    999.9,
    999.85,
    999.78,
    999.7,
    999.61,
    999.5,
    999.38,
    999.25,
    999.1,
    998.95,
    998.78,
    998.6,
    998.41,
    998.21,
    998,
    997.77,
    997.54,
    997.3,
    997.05,
    996.79,
    996.52,
    996.24,
    995.95,
    995.65,
    995.34,
    995.03,
    994.7,
    994.37,
    994.03,
    993.69,
    993.33,
    992.97,
    992.6,
    992.22,
    991.83,
    991.44,
    991.04,
    990.63,
    990.21,
    989.79,
    989.36,
    988.93,
    988.48,
    988.04,
    987.58,
    987.12,
    986.65,
    986.17,
    985.69,
    985.21,
    984.71,
    984.21,
    983.71,
    983.2,
    982.68,
    982.16,
    981.63,
    981.09,
    980.55,
    980,
    979.45,
    978.9,
    978.33,
    977.76,
    977.19,
    976.61,
    976.03,
    975.44,
    974.84,
    974.24,
    973.64,
    973.03,
    972.41,
    971.79,
    971.16,
    970.53,
    969.9,
    969.26,
    968.61,
    967.96,
    967.31,
    966.64,
    965.98,
    965.31,
    964.63,
    963.96,
    963.27,
    962.58,
    961.89,
    961.19,
    960.49,
    959.78,
    959.07,
    958.35,
]
WATER_VISCOSITY = [  # µPa·s
    1791.1,
    1731,
    1673.5,
    1619,
    1567.3,
    1518.2,
    1471.5,
    1427,
    1384.7,
    1344.4,
    1305.9,
    1269.2,
    1234,
    1200.5,
    1168.3,
    1137.6,
    1108.1,
    1079.8,
    1052.7,
    1026.6,
    1001.6,
    977.54,
    954.4,
    932.13,
    910.68,
    890.02,
    870.11,
    850.91,
    832.38,
    814.49,
    797.22,
    780.54,
    764.41,
    748.81,
    733.73,
    719.13,
    704.99,
    691.3,
    678.04,
    665.19,
    652.73,
    640.64,
    628.92,
    617.54,
    606.5,
    595.77,
    585.35,
    575.23,
    565.39,
    555.82,
    546.52,
    537.47,
    528.66,
    520.09,
    511.75,
    503.62,
    495.71,
    488,
    480.49,
    473.17,
    466.04,
    459.08,
    452.29,
    445.67,
    439.21,
    432.9,
    426.75,
    420.74,
    414.87,
    409.15,
    403.55,
    398.08,
    392.74,
    387.51,
    382.41,
    377.42,
    372.53,
    367.76,
    363.09,
    358.52,
    354.05,
    349.68,
    345.39,
    341.2,
    337.1,
    333.08,
    329.14,
    325.28,
    321.5,
    317.8,
    314.18,
    310.62,
    307.14,
    303.72,
    300.37,
    297.09,
    293.86,
    290.71,
    287.61,
    284.57,
    281.58,
]
# Same NIST source and rows as above (isobaric heat capacity Cp column).
WATER_CP = [  # J/(kg·K), isobaric heat capacity at 0.01, 1, 2, ..., 100 °C
    4219.4,
    4216.1,
    4213,
    4210.2,
    4207.5,
    4205,
    4202.8,
    4200.6,
    4198.7,
    4196.8,
    4195.2,
    4193.6,
    4192.2,
    4190.8,
    4189.6,
    4188.5,
    4187.4,
    4186.5,
    4185.6,
    4184.8,
    4184.1,
    4183.4,
    4182.8,
    4182.2,
    4181.8,
    4181.3,
    4180.9,
    4180.6,
    4180.3,
    4180,
    4179.8,
    4179.6,
    4179.5,
    4179.4,
    4179.3,
    4179.3,
    4179.2,
    4179.2,
    4179.3,
    4179.3,
    4179.4,
    4179.5,
    4179.6,
    4179.8,
    4180,
    4180.1,
    4180.3,
    4180.6,
    4180.8,
    4181.1,
    4181.3,
    4181.6,
    4181.9,
    4182.3,
    4182.6,
    4183,
    4183.3,
    4183.7,
    4184.1,
    4184.5,
    4185,
    4185.4,
    4185.9,
    4186.3,
    4186.8,
    4187.3,
    4187.8,
    4188.4,
    4188.9,
    4189.5,
    4190.1,
    4190.7,
    4191.3,
    4191.9,
    4192.5,
    4193.2,
    4193.9,
    4194.6,
    4195.3,
    4196,
    4196.8,
    4197.5,
    4198.3,
    4199.1,
    4199.9,
    4200.7,
    4201.6,
    4202.5,
    4203.4,
    4204.3,
    4205.2,
    4206.2,
    4207.1,
    4208.1,
    4209.1,
    4210.2,
    4211.2,
    4212.3,
    4213.4,
    4214.5,
    4215.7,
]

# Dry air at 1 atm, The Engineering ToolBox density and viscosity tables (°C rows).
AIR_TEMPERATURE = [-25, -15, -10, -5, 0, 5, 10, 15, 20, 25, 30, 40, 50, 60, 80, 100, 125, 150]
AIR_TEMPERATURE += [175, 200]
AIR_DENSITY = [1.422, 1.367, 1.341, 1.316, 1.292, 1.268, 1.246, 1.225, 1.204, 1.184, 1.164]
AIR_DENSITY += [1.127, 1.093, 1.060, 1.000, 0.9467, 0.8868, 0.8338, 0.7868, 0.7451]
AIR_VISCOSITY = [15.88, 16.40, 16.65, 16.90, 17.15, 17.40, 17.64, 17.89, 18.13, 18.37, 18.60]
AIR_VISCOSITY += [19.07, 19.53, 19.99, 20.88, 21.74, 22.79, 23.80, 24.78, 25.73]  # µPa·s

# Dry air at 1 bar, The Engineering ToolBox isobaric specific heat table (K rows; 288.71 K is
# the 60 °F row). Its own rows: the cp table is coarser than the density and viscosity tables.
AIR_CP_TEMPERATURE = [-33.15, -13.15, 0.0, 6.85, 15.56, 26.85, 46.85, 66.85, 86.85, 106.85]
AIR_CP_TEMPERATURE += [126.85, 226.85]  # °C
AIR_CP = [1006.0, 1006.0, 1006.0, 1006.0, 1006.0, 1006.0, 1007.0, 1009.0, 1010.0, 1012.0]
AIR_CP += [1014.0, 1030.0]  # J/(kg·K)
CP_TABLES = {
    "water": (WATER_TEMPERATURE, WATER_CP),
    "air": (AIR_CP_TEMPERATURE, AIR_CP),
}

TABLES = {
    "water": (WATER_TEMPERATURE, WATER_DENSITY, WATER_VISCOSITY),
    "air": (AIR_TEMPERATURE, AIR_DENSITY, AIR_VISCOSITY),
}
LOWEST = {"water": 0.0, "air": -25.0}  # water from 0 °C: 0 to 0.01 °C takes the first segment


def interpolate(xs: list[float], ys: list[float], x: float) -> float:
    """Linear interpolation in a table sorted by x; x inside [xs[0], xs[-1]] or on the first
    segment's extension."""
    i = min(max(bisect.bisect_right(xs, x), 1), len(xs) - 1)
    x0, x1 = xs[i - 1], xs[i]
    return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - x0) / (x1 - x0)


def properties(fluid: str, celsius: float) -> tuple[float, float, float]:
    """(density kg/m³, dynamic viscosity Pa·s, kinematic viscosity m²/s) at 1 atm."""
    xs, rho, mu = TABLES[fluid]
    lowest, highest = LOWEST[fluid], xs[-1]
    if not lowest - 1e-9 <= celsius <= highest + 1e-9:
        raise num.InputRangeError(
            f"temperature must be from {lowest:g} to {highest:g} °C for {fluid} at 1 atm"
            f" (got {celsius:.6g} °C)."
        )
    density = interpolate(xs, rho, celsius)
    viscosity = interpolate(xs, mu, celsius) * 1e-6
    return density, viscosity, viscosity / density


def specific_heat(fluid: str, celsius: float) -> float:
    """Isobaric specific heat cp in J/(kg·K) at 1 atm, over the same range as ``properties``."""
    properties(fluid, celsius)  # the range check
    xs, cp = CP_TABLES[fluid]
    return interpolate(xs, cp, celsius)


def _fluid_properties(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    fluid = read_choice(inputs, "fluid", list(TABLES))
    kelvin = read(inputs, "temperature", "temperature")
    celsius = round(kelvin - KELVIN, 9)
    density, viscosity, kinematic = properties(fluid, celsius)
    cp = specific_heat(fluid, celsius)
    xs = TABLES[fluid][0]
    i = min(max(bisect.bisect_right(xs, celsius), 1), len(xs) - 1)
    rows = f"{xs[i - 1]:g} and {xs[i]:g} °C"
    outputs = {
        "density": out("density", density, "kg/m³"),
        "dynamicViscosity": out("dynamicViscosity", viscosity, "mPa·s"),
        "kinematicViscosity": out("kinematicViscosity", kinematic, "mm²/s"),
        "specificHeat": out("specificHeat", cp, "kJ/(kg·K)"),
    }
    steps = [
        step("density", f"ρ interpolated between {rows}", "density", density, "kg/m³"),
        step("dynamicViscosity", f"μ interpolated between {rows}", "dynamicViscosity", viscosity, "mPa·s"),
        step("kinematicViscosity", "ν = μ / ρ", "kinematicViscosity", kinematic, "mm²/s"),
        step("specificHeat", "cp interpolated in the cp table", "specificHeat", cp, "kJ/(kg·K)"),
    ]  # fmt: skip
    trace = (
        f"{fluid} at {celsius:.6g} °C, 1 atm: ρ = {shown('density', density, 'kg/m³')},"
        f" μ = {shown('dynamicViscosity', viscosity, 'mPa·s')},"
        f" ν = {shown('kinematicViscosity', kinematic, 'mm²/s')},"
        f" cp = {shown('specificHeat', cp, 'kJ/(kg·K)')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fluid.water-air-properties.v1",
        "keywords": [
            "물성치",
            "물 밀도",
            "물 점도",
            "공기 밀도",
            "공기 점도",
            "점성계수",
            "동점도",
            "동점성계수",
            "온도별 물성",
            "water properties",
            "air properties",
            "density",
            "viscosity",
            "kinematic viscosity",
            "비열",
            "정압비열",
            "specific heat",
            "cp",
        ],
        "title": "물·공기 물성치: 온도별 밀도·점도·비열 (1 atm)",
        "titleEn": "Water and air properties: density, viscosity and specific heat against temperature (1 atm)",
        "domain": "유체",
        "summary": "Density, dynamic viscosity, kinematic viscosity and isobaric specific heat of liquid water (0 to 100 °C) or dry air (-25 to 200 °C) at atmospheric pressure, interpolated linearly in sourced tables, ready to chain into Reynolds-number, pressure-drop and heating formulas.",
        "latex": r"\rho(T),\ \mu(T),\ c_p(T)\ \text{interpolated},\quad \nu=\frac{\mu}{\rho}",
        "sourceIds": sources("fluid.water-air-properties.v1"),
        "assumptions": [
            "Water is pure liquid water at 0.101325 MPa from the NIST WebBook (IAPWS-95, viscosity IAPWS 2008) in 1 K steps; water boils at 99.97 °C at 1 atm, so the 100 °C row is liquid at 0.102 MPa. Below 0.01 °C the first table segment is used.",
            "Air is dry air at 1 atm (101.325 kPa) from the Engineering ToolBox tables; its density is proportional to absolute pressure (ideal gas), so scale it for other pressures, while the viscosity hardly changes with pressure. Humidity is not included.",
            "Values between table rows are linear interpolations; kinematicViscosity is dynamicViscosity divided by density at the same temperature.",
            "specificHeat is the isobaric specific heat cp: water from the same NIST rows (IAPWS-95), dry air from the Engineering ToolBox table at 1 bar (rows about 20 K apart below 127 °C, then 227 °C); cp of air hardly changes between 1 bar and 1 atm. Chain it into fluid.batch-heating.v1 or fluid.sensible-heat-to-fluid.v1.",
            "Chain density, dynamicViscosity or kinematicViscosity into the Reynolds-number and pressure-drop formulas, for example fluid.circular-pipe-reynolds-dynamic-viscosity.v1 and fluid.darcy-weisbach-pressure-drop.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "fluid": choice(list(TABLES)),
            "temperature": quantity("temperature", "K"),
        },
        "outputs": {
            "density": quantity("density", "kg/m³"),
            "dynamicViscosity": quantity("dynamicViscosity", "Pa·s"),
            "kinematicViscosity": quantity("kinematicViscosity", "m²/s"),
            "specificHeat": quantity("specificHeat", "J/(kg·K)"),
        },
        "calculate": _fluid_properties,
    }
)
