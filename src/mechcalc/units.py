"""Units, quantity kinds and conversions."""

from __future__ import annotations

import copy
import functools
import math
import re
from typing import Any

from . import numeric as num

# fmt: off
_WHITESPACE = (
    "\t\n\v\f\r              "
    "    　﻿"
)
# fmt: on
_WHITESPACE_RUN = re.compile("[" + re.escape(_WHITESPACE) + "]+")
_SEMANTIC_DENOMINATOR = re.compile(
    r"/[" + re.escape(_WHITESPACE) + r"]*(?:rev|회전)\Z", re.IGNORECASE
)


def _trim(text: str) -> str:
    return text.strip(_WHITESPACE)


def _linear(
    factor: float, kinds: list[str], metadata: dict[str, Any] | None = None
) -> dict[str, Any]:
    return {"factor": float(factor), "kinds": kinds, **(metadata or {})}


UNIT_SYSTEM_SCHEMA_VERSION = "engineering-units-2.3.0"

# fmt: off
canonical_unit_by_kind = {
    "ratio": "1",
    "count": "1",
    "mass": "kg",
    "length": "m",
    "time": "s",
    "speed": "m/s",
    "acceleration": "m/s²",
    "angle": "rad",
    "angularSpeed": "rad/s",
    "angularAcceleration": "rad/s²",
    "force": "N",
    "torque": "N·m",
    "pressure": "Pa",
    "area": "m²",
    "volume": "m³",
    "standardVolume": "m³(std)",
    "flow": "m³/s",
    "standardFlow": "m³(std)/s",
    "inertia": "kg·m²",
    "energy": "J",
    "power": "W",
    "apparentPower": "VA",
    "illuminance": "lx",
    "luminousFlux": "lm",
    "frequency": "Hz",
    "density": "kg/m³",
    "massFlow": "kg/s",
    "molarMass": "kg/mol",
    "dynamicViscosity": "Pa·s",
    "kinematicViscosity": "m²/s",
    "specificHeat": "J/(kg·K)",
    "thermalConductivity": "W/(m·K)",
    "heatTransferCoefficient": "W/(m²·K)",
    "specificGasConstant": "J/(kg·K)",
    "secondMoment": "m⁴",
    "sectionModulus": "m³(section)",
    "stress": "Pa",
    "linearStiffness": "N/m",
    "torsionalStiffness": "N·m/rad",
    "temperature": "K",
    "temperatureDifference": "K",
    "linearThermalExpansion": "1/K",
    "current": "A",
    "voltage": "V",
    "resistance": "Ω",
    "inductance": "H",
    "torqueConstant": "N·m/A",
    "backEmfConstant": "V·s/rad",
}

# Liquid-column (manometer) pressure units use the conventional values: water at 4 °C
# (1000 kg/m³) under standard gravity 9.80665 m/s², so 1 mH₂O = 9806.65 Pa, and mercury at
# 0 °C, so 1 mmHg = 133.322387415 Pa and 1 inHg = 3386.389 Pa; 1 Torr = 101325/760 Pa.
# Each also comes with the gauge (g), absolute (a) and differential (d) suffix, as kPa does.
_LIQUID_COLUMN_FACTORS = {
    "mH₂O": 9806.65,
    "cmH₂O": 98.0665,
    "mmH₂O": 9.80665,
    "inH₂O": 249.08891,
    "mmHg": 133.322387415,
    "inHg": 3386.389,
    "Torr": 101325 / 760,
}
_LIQUID_COLUMN_UNITS: dict[str, dict[str, Any]] = {}
for _name, _factor in _LIQUID_COLUMN_FACTORS.items():
    _LIQUID_COLUMN_UNITS[_name] = _linear(_factor, ["pressure"])
    for _reference, _suffix in (("gauge", "(g)"), ("absolute", "(a)"), ("differential", "(d)")):
        _LIQUID_COLUMN_UNITS[_name + _suffix] = _linear(
            _factor, ["pressure"], {"pressureReference": _reference}
        )
del _name, _factor, _reference, _suffix

_UNIT_DEFINITIONS = {
    "1": _linear(1, ["ratio", "count"]),
    "%": _linear(0.01, ["ratio"]),

    "kg": _linear(1, ["mass"]),
    "g": _linear(1e-3, ["mass"]),
    "mg": _linear(1e-6, ["mass"]),
    "t": _linear(1e3, ["mass"]),
    "lb": _linear(0.45359237, ["mass"]),
    "oz": _linear(0.45359237 / 16, ["mass"]),

    "m": _linear(1, ["length"]),
    "km": _linear(1e3, ["length"]),
    "mm": _linear(1e-3, ["length"]),
    "cm": _linear(1e-2, ["length"]),
    "µm": _linear(1e-6, ["length"]),
    "in": _linear(0.0254, ["length"]),
    "ft": _linear(0.3048, ["length"]),
    "yd": _linear(0.9144, ["length"]),
    "mile": _linear(1609.344, ["length"]),
    "thou": _linear(25.4e-6, ["length"]),

    "s": _linear(1, ["time"]),
    "ms": _linear(1e-3, ["time"]),
    "min": _linear(60, ["time"]),
    "h": _linear(3600, ["time"]),
    "µs": _linear(1e-6, ["time"]),
    "d": _linear(86400, ["time"]),

    "m/s": _linear(1, ["speed"]),
    "mm/s": _linear(1e-3, ["speed"]),
    "m/min": _linear(1 / 60, ["speed"]),
    "mm/min": _linear(1e-3 / 60, ["speed"]),
    "in/s": _linear(0.0254, ["speed"]),
    "ft/s": _linear(0.3048, ["speed"]),
    "km/h": _linear(1 / 3.6, ["speed"]),
    "ft/min": _linear(0.3048 / 60, ["speed"]),
    "in/min": _linear(0.0254 / 60, ["speed"]),
    "mph": _linear(0.44704, ["speed"]),

    "m/s²": _linear(1, ["acceleration"]),
    "mm/s²": _linear(1e-3, ["acceleration"]),
    "cm/s²": _linear(1e-2, ["acceleration"]),
    "in/s²": _linear(0.0254, ["acceleration"]),
    "ft/s²": _linear(0.3048, ["acceleration"]),
    "g0": _linear(9.80665, ["acceleration"]),

    "rad": _linear(1, ["angle"]),
    "deg": _linear(math.pi / 180, ["angle"]),
    "rev": _linear(2 * math.pi, ["angle"]),
    "arcmin": _linear(math.pi / 10800, ["angle"]),
    "arcsec": _linear(math.pi / 648000, ["angle"]),

    "rad/s": _linear(1, ["angularSpeed"]),
    "deg/s": _linear(math.pi / 180, ["angularSpeed"]),
    "rpm": _linear((2 * math.pi) / 60, ["angularSpeed"]),
    "rps": _linear(2 * math.pi, ["angularSpeed"]),
    "rad/min": _linear(1 / 60, ["angularSpeed"]),

    "rad/s²": _linear(1, ["angularAcceleration"]),
    "deg/s²": _linear(math.pi / 180, ["angularAcceleration"]),
    "rpm/s": _linear((2 * math.pi) / 60, ["angularAcceleration"]),
    "rev/s²": _linear(2 * math.pi, ["angularAcceleration"]),

    "N": _linear(1, ["force"]),
    "kN": _linear(1e3, ["force"]),
    "kgf": _linear(9.80665, ["force"]),
    "lbf": _linear(4.4482216152605, ["force"]),
    "mN": _linear(1e-3, ["force"]),
    "kip": _linear(4448.2216152605, ["force"]),
    "ozf": _linear(4.4482216152605 / 16, ["force"]),
    "dyn": _linear(1e-5, ["force"]),
    "tf": _linear(9806.65, ["force"]),

    "N·m": _linear(1, ["torque", "energy"]),
    "N·cm": _linear(1e-2, ["torque"]),
    "kN·m": _linear(1e3, ["torque"]),
    "kgf·m": _linear(9.80665, ["torque"]),
    "kgf·cm": _linear(0.0980665, ["torque"]),
    "kgf·mm": _linear(0.00980665, ["torque"]),
    "lbf·in": _linear(0.1129848290276167, ["torque"]),
    "lbf·ft": _linear(1.3558179483314004, ["torque"]),
    "mN·m": _linear(1e-3, ["torque"]),
    "ozf·in": _linear(4.4482216152605 / 16 * 0.0254, ["torque"]),
    "kip·ft": _linear(4448.2216152605 * 0.3048, ["torque"]),

    "Pa": _linear(1, ["pressure", "stress"]),
    "kPa": _linear(1e3, ["pressure", "stress"]),
    "MPa": _linear(1e6, ["pressure", "stress"]),
    "GPa": _linear(1e9, ["stress"]),
    "N/mm²": _linear(1e6, ["stress", "pressure"]),
    "kgf/mm²": _linear(9.80665e6, ["stress"]),
    "bar": _linear(1e5, ["pressure"]),
    "mbar": _linear(100, ["pressure"]),
    "kgf/cm²": _linear(98066.5, ["pressure", "stress"]),
    "psi": _linear(6894.757293168361, ["pressure", "stress"]),
    "hPa": _linear(100, ["pressure"]),
    "atm": _linear(101325, ["pressure"]),
    # Liquid-column (manometer) pressures and Torr, each with (g), (a) and (d) variants.
    **_LIQUID_COLUMN_UNITS,
    # ksi and Msi are stresses and moduli in US data sheets (1 ksi = 1000 psi).
    "ksi": _linear(6894757.293168361, ["stress"]),
    "Msi": _linear(6894757293.168361, ["stress"]),

    "Pa(g)": _linear(1, ["pressure"], {"pressureReference": "gauge"}),
    "kPa(g)": _linear(1e3, ["pressure"], {"pressureReference": "gauge"}),
    "MPa(g)": _linear(1e6, ["pressure"], {"pressureReference": "gauge"}),
    "bar(g)": _linear(1e5, ["pressure"], {"pressureReference": "gauge"}),
    "mbar(g)": _linear(100, ["pressure"], {"pressureReference": "gauge"}),
    "N/mm²(g)": _linear(1e6, ["pressure"], {"pressureReference": "gauge"}),
    "psi(g)": _linear(6894.757293168361, ["pressure"], {"pressureReference": "gauge"}),
    "kgf/cm²(g)": _linear(98066.5, ["pressure"], {"pressureReference": "gauge"}),

    "Pa(a)": _linear(1, ["pressure"], {"pressureReference": "absolute"}),
    "kPa(a)": _linear(1e3, ["pressure"], {"pressureReference": "absolute"}),
    "MPa(a)": _linear(1e6, ["pressure"], {"pressureReference": "absolute"}),
    "bar(a)": _linear(1e5, ["pressure"], {"pressureReference": "absolute"}),
    "N/mm²(a)": _linear(1e6, ["pressure"], {"pressureReference": "absolute"}),
    "mbar(a)": _linear(100, ["pressure"], {"pressureReference": "absolute"}),
    "psi(a)": _linear(6894.757293168361, ["pressure"], {"pressureReference": "absolute"}),
    "kgf/cm²(a)": _linear(98066.5, ["pressure"], {"pressureReference": "absolute"}),

    "Pa(d)": _linear(1, ["pressure"], {"pressureReference": "differential"}),
    "kPa(d)": _linear(1e3, ["pressure"], {"pressureReference": "differential"}),
    "MPa(d)": _linear(1e6, ["pressure"], {"pressureReference": "differential"}),
    "bar(d)": _linear(1e5, ["pressure"], {"pressureReference": "differential"}),
    "N/mm²(d)": _linear(1e6, ["pressure"], {"pressureReference": "differential"}),
    "mbar(d)": _linear(100, ["pressure"], {"pressureReference": "differential"}),
    "psi(d)": _linear(6894.757293168361, ["pressure"], {"pressureReference": "differential"}),
    "kgf/cm²(d)": _linear(98066.5, ["pressure"], {"pressureReference": "differential"}),

    "m²": _linear(1, ["area"]),
    "mm²": _linear(1e-6, ["area"]),
    "cm²": _linear(1e-4, ["area"]),
    "in²": _linear(0.00064516, ["area"]),
    "ft²": _linear(0.09290304, ["area"]),

    "m³": _linear(1, ["volume"]),
    "L": _linear(1e-3, ["volume"]),
    "mL": _linear(1e-6, ["volume"]),
    "cm³": _linear(1e-6, ["volume", "sectionModulus"]),
    "mm³": _linear(1e-9, ["volume", "sectionModulus"]),
    "in³": _linear(0.000016387064, ["volume", "sectionModulus"]),
    "ft³": _linear(0.028316846592, ["volume"]),
    "gal": _linear(0.003785411784, ["volume"]),

    "m³(std)": _linear(1, ["standardVolume"]),
    "L(std)": _linear(1e-3, ["standardVolume"]),
    "NL": _linear(1e-3, ["standardVolume"]),
    "Nm³": _linear(1, ["standardVolume"]),

    "m³/s": _linear(1, ["flow"]),
    "m³/min": _linear(1 / 60, ["flow"]),
    "L/s": _linear(1e-3, ["flow"]),
    "L/min": _linear(1e-3 / 60, ["flow"]),
    "m³/h": _linear(1 / 3600, ["flow"]),
    "L/h": _linear(1e-3 / 3600, ["flow"]),
    "mL/min": _linear(1e-6 / 60, ["flow"]),
    "gpm": _linear(0.003785411784 / 60, ["flow"]),
    "cfm": _linear(0.028316846592 / 60, ["flow"]),

    "m³(std)/s": _linear(1, ["standardFlow"]),
    "m³(std)/min": _linear(1 / 60, ["standardFlow"]),
    "L(std)/s": _linear(1e-3, ["standardFlow"]),
    "L(std)/min": _linear(1e-3 / 60, ["standardFlow"]),
    "Nl/min": _linear(1e-3 / 60, ["standardFlow"]),
    "dm³/min(ANR)": _linear(1e-3 / 60, ["standardFlow"]),
    "Nm³/min": _linear(1 / 60, ["standardFlow"]),
    "Nm³/h": _linear(1 / 3600, ["standardFlow"]),

    "kg·m²": _linear(1, ["inertia"]),
    "×10⁻⁴ kg·m²": _linear(1e-4, ["inertia"]),
    "kg·mm²": _linear(1e-6, ["inertia"]),
    "g·mm²": _linear(1e-9, ["inertia"]),
    "g·cm²": _linear(1e-7, ["inertia"]),
    "kg·cm²": _linear(1e-4, ["inertia"]),
    "kgf·cm·s²": _linear(0.0980665, ["inertia"]),
    "kgf·m·s²": _linear(9.80665, ["inertia"]),
    "lb·in²": _linear(0.45359237 * 0.0254 ** 2, ["inertia"]),
    "lb·ft²": _linear(0.45359237 * 0.3048 ** 2, ["inertia"]),
    "oz·in²": _linear(0.45359237 / 16 * 0.0254 ** 2, ["inertia"]),

    "J": _linear(1, ["energy"]),
    "kJ": _linear(1e3, ["energy"]),
    "MJ": _linear(1e6, ["energy"]),
    "W·h": _linear(3600, ["energy"]),
    "kW·h": _linear(3.6e6, ["energy"]),
    "mJ": _linear(1e-3, ["energy"]),
    "W·s": _linear(1, ["energy"]),
    # International Table calorie and BTU.
    "cal": _linear(4.1868, ["energy"]),
    "kcal": _linear(4186.8, ["energy"]),
    "BTU": _linear(1055.05585262, ["energy"]),
    "N·mm": _linear(1e-3, ["torque", "energy"]),

    "W": _linear(1, ["power"]),
    "kW": _linear(1e3, ["power"]),
    # Two different horsepowers: "hp" is mechanical (imperial) horsepower, 550 ft·lbf/s
    # = 745.6999 W; "PS" is metric horsepower, 75 kgf·m/s = 735.49875 W. Unambiguous aliases:
    # hp(I), hp(mech) -> hp; hp(M), hp(metric) -> PS (see _BASE_ALIASES).
    "hp": _linear(745.6998715822702, ["power"]),
    "PS": _linear(735.49875, ["power"]),
    "mW": _linear(1e-3, ["power"]),
    "kgf·m/s": _linear(9.80665, ["power"]),
    "ft·lbf/s": _linear(1.3558179483314004, ["power"]),
    "kcal/h": _linear(4186.8 / 3600, ["power"]),
    "BTU/h": _linear(1055.05585262 / 3600, ["power"]),
    "VA": _linear(1, ["apparentPower"]),
    "kVA": _linear(1e3, ["apparentPower"]),

    "lx": _linear(1, ["illuminance"]),
    "lm": _linear(1, ["luminousFlux"]),

    "Hz": _linear(1, ["frequency"]),
    "1/min": _linear(1 / 60, ["frequency"]),
    "kHz": _linear(1e3, ["frequency"]),
    "1/s": _linear(1, ["frequency"]),

    "kg/m³": _linear(1, ["density"]),
    "g/cm³": _linear(1e3, ["density"]),
    "lb/in³": _linear(0.45359237 / 0.0254 ** 3, ["density"]),
    "lb/ft³": _linear(0.45359237 / 0.3048 ** 3, ["density"]),
    "g/mm³": _linear(1e6, ["density"]),
    "kg/L": _linear(1e3, ["density"]),
    "t/m³": _linear(1e3, ["density"]),
    "kg/s": _linear(1, ["massFlow"]),
    "kg/h": _linear(1 / 3600, ["massFlow"]),
    "g/s": _linear(1e-3, ["massFlow"]),
    "kg/min": _linear(1 / 60, ["massFlow"]),
    "t/h": _linear(1 / 3.6, ["massFlow"]),
    "lb/h": _linear(0.45359237 / 3600, ["massFlow"]),
    "kg/mol": _linear(1, ["molarMass"]),
    "g/mol": _linear(1e-3, ["molarMass"]),
    "Pa·s": _linear(1, ["dynamicViscosity"]),
    "mPa·s": _linear(1e-3, ["dynamicViscosity"]),
    "cP": _linear(1e-3, ["dynamicViscosity"]),
    "P": _linear(0.1, ["dynamicViscosity"]),
    "m²/s": _linear(1, ["kinematicViscosity"]),
    "mm²/s": _linear(1e-6, ["kinematicViscosity"]),
    "cSt": _linear(1e-6, ["kinematicViscosity"]),
    "St": _linear(1e-4, ["kinematicViscosity"]),
    "cm²/s": _linear(1e-4, ["kinematicViscosity"]),
    "J/(kg·K)": _linear(1, ["specificHeat", "specificGasConstant"]),
    "kJ/(kg·K)": _linear(1e3, ["specificHeat", "specificGasConstant"]),
    "J/(g·K)": _linear(1e3, ["specificHeat", "specificGasConstant"]),
    "kcal/(kg·K)": _linear(4186.8, ["specificHeat"]),
    "BTU/(lb·°F)": _linear(4186.8, ["specificHeat"]),
    "W/(m·K)": _linear(1, ["thermalConductivity"]),
    "kcal/(m·h·K)": _linear(4186.8 / 3600, ["thermalConductivity"]),
    "BTU/(h·ft·°F)": _linear(1055.05585262 / 3600 / 0.3048 * 1.8, ["thermalConductivity"]),
    "BTU·in/(h·ft²·°F)": _linear(1055.05585262 / 3600 * 0.0254 / 0.3048 ** 2 * 1.8, ["thermalConductivity"]),
    "W/(m²·K)": _linear(1, ["heatTransferCoefficient"]),
    "kW/(m²·K)": _linear(1e3, ["heatTransferCoefficient"]),
    "kcal/(m²·h·K)": _linear(4186.8 / 3600, ["heatTransferCoefficient"]),
    "BTU/(h·ft²·°F)": _linear(1055.05585262 / 3600 / 0.3048 ** 2 * 1.8, ["heatTransferCoefficient"]),

    "m⁴": _linear(1, ["secondMoment"]),
    "mm⁴": _linear(1e-12, ["secondMoment"]),
    "cm⁴": _linear(1e-8, ["secondMoment"]),
    "in⁴": _linear(0.0254 ** 4, ["secondMoment"]),

    "m³(section)": _linear(1, ["sectionModulus"]),
    "cm³(section)": _linear(1e-6, ["sectionModulus"]),

    "N/m": _linear(1, ["linearStiffness"]),
    "N/mm": _linear(1e3, ["linearStiffness"]),
    "kN/mm": _linear(1e6, ["linearStiffness"]),
    "N/µm": _linear(1e6, ["linearStiffness"]),
    "kN/µm": _linear(1e9, ["linearStiffness"]),
    "N/cm": _linear(1e2, ["linearStiffness"]),
    "kN/m": _linear(1e3, ["linearStiffness"]),
    "kgf/mm": _linear(9806.65, ["linearStiffness"]),
    "lbf/in": _linear(4.4482216152605 / 0.0254, ["linearStiffness"]),

    "N·m/rad": _linear(1, ["torsionalStiffness"]),
    "kN·m/rad": _linear(1e3, ["torsionalStiffness"]),
    "N·mm/rad": _linear(1e-3, ["torsionalStiffness"]),
    "N·m/deg": _linear(180 / math.pi, ["torsionalStiffness"]),
    "N·m/arcmin": _linear(10800 / math.pi, ["torsionalStiffness"]),

    "K": {"factor": 1.0, "offset": 0.0, "kinds": ["temperature", "temperatureDifference"]},
    "°C": {"factor": 1.0, "offset": 273.15, "kinds": ["temperature"]},
    "°F": {"factor": 5 / 9, "offset": 459.67 * 5 / 9, "kinds": ["temperature"]},
    "Δ°C": _linear(1, ["temperatureDifference"]),
    "Δ°F": _linear(5 / 9, ["temperatureDifference"]),
    "1/K": _linear(1, ["linearThermalExpansion"]),
    "ppm/K": _linear(1e-6, ["linearThermalExpansion"]),
    "1/°F": _linear(1.8, ["linearThermalExpansion"]),

    "A": _linear(1, ["current"]),
    "mA": _linear(1e-3, ["current"]),
    "µA": _linear(1e-6, ["current"]),
    "kA": _linear(1e3, ["current"]),
    "V": _linear(1, ["voltage"]),
    "mV": _linear(1e-3, ["voltage"]),
    "kV": _linear(1e3, ["voltage"]),
    "Ω": _linear(1, ["resistance"]),
    "mΩ": _linear(1e-3, ["resistance"]),
    "kΩ": _linear(1e3, ["resistance"]),
    "H": _linear(1, ["inductance"]),
    "mH": _linear(1e-3, ["inductance"]),
    "µH": _linear(1e-6, ["inductance"]),
    "N·m/A": _linear(1, ["torqueConstant"]),
    "N·mm/A": _linear(1e-3, ["torqueConstant"]),
    "mN·m/A": _linear(1e-3, ["torqueConstant"]),
    "V·s/rad": _linear(1, ["backEmfConstant"]),
    # Back-EMF per speed, as servo catalogs print it: V per 1000 rpm and mV per rpm.
    "V/krpm": _linear(1 / (1000 * 2 * math.pi / 60), ["backEmfConstant"]),
    "mV/rpm": _linear(1e-3 / (2 * math.pi / 60), ["backEmfConstant"]),
}

# Other spellings of the liquid-column units (alias keys are case-folded): mAq, mmAq, m water,
# mm WC, mm Hg, inches of water. Each also takes a reference suffix: mmH2O(g), mmHg(a).
_LIQUID_COLUMN_SPELLINGS = {
    "mH₂O": ("mh2o", "maq", "m h2o", "m h₂o", "m aq", "m water", "mwc", "m wc", "mwg", "m wg",
             "m water column", "m of water", "mh2o column", "mh20"),
    "cmH₂O": ("cmh2o", "cmaq", "cm h2o", "cm h₂o", "cm aq", "cm water", "cmwc", "cm wc",
              "cm of water", "cmh20"),
    "mmH₂O": ("mmh2o", "mmaq", "mm h2o", "mm h₂o", "mm aq", "mm water", "mmwc", "mm wc", "mmwg",
              "mm wg", "mm of water", "mm water column", "mmh20"),
    "inH₂O": ("inh2o", "in h2o", "in h₂o", "in water", "inwc", "in wc", "in. wc", "in.wc",
              "\"wc", "inwg", "in wg", "in of water", "inches of water", "inh20"),
    "mmHg": ("mm hg", "mm of mercury", "mm mercury"),
    "inHg": ("in hg", "in. hg", "in of mercury", "inches of mercury"),
    "Torr": ("torr",),
}
_LIQUID_COLUMN_ALIASES: dict[str, str] = {}
for _unit_name, _spellings in _LIQUID_COLUMN_SPELLINGS.items():
    for _spelling in _spellings:
        _LIQUID_COLUMN_ALIASES[_spelling] = _unit_name
        for _suffix in ("(g)", "(a)", "(d)"):
            _LIQUID_COLUMN_ALIASES[_spelling + _suffix] = _unit_name + _suffix
del _unit_name, _spellings, _spelling, _suffix

_BASE_ALIASES = {
    "": "",
    "hp(I)": "hp",
    "hp(mech)": "hp",
    "hp(M)": "PS",
    "hp(metric)": "PS",
    "unitless": "1",
    "none": "1",
    "배": "1",
    "times": "1",
    "ea": "1",
    "개": "1",
    "pct": "%",
    "percent": "%",
    "％": "%",
    "㎏": "kg",
    "kilometer": "km",
    "kilometers": "km",
    "㎎": "mg",
    "㎜": "mm",
    "㎝": "cm",
    "㎛": "µm",
    "um": "µm",
    "μm": "µm",
    "sec": "s",
    "second": "s",
    "seconds": "s",
    "초": "s",
    "hr": "h",
    "hour": "h",
    "hours": "h",
    "mm/sec": "mm/s",
    "mm/s": "mm/s",
    "mmps": "mm/s",
    "m/sec": "m/s",
    "m/s": "m/s",
    "mps": "m/s",
    "mm/minute": "mm/min",
    "m/minute": "m/min",
    "m/s2": "m/s²",
    "m/s^2": "m/s²",
    "m/sec2": "m/s²",
    "mm/s2": "mm/s²",
    "mm/s^2": "mm/s²",
    "mm/sec2": "mm/s²",
    "ft/s2": "ft/s²",
    "in/s2": "in/s²",
    "degree": "deg",
    "degrees": "deg",
    "도": "deg",
    "rev/min": "rpm",
    "r/min": "rpm",
    "rev/minute": "rpm",
    "min-1": "rpm",
    "min⁻¹": "rpm",
    "min^-1": "rpm",
    "회전/분": "rpm",
    "rev/s": "rps",
    "n-mm": "N·mm",
    "n.mm": "N·mm",
    "n*mm": "N·mm",
    "n mm": "N·mm",
    "nmm": "N·mm",
    "n-m": "N·m",
    "n.m": "N·m",
    "n*m": "N·m",
    "n m": "N·m",
    "nm": "N·m",
    "n-cm": "N·cm",
    "n*cm": "N·cm",
    "n cm": "N·cm",
    "ncm": "N·cm",
    "kn-m": "kN·m",
    "kn*m": "kN·m",
    "kn m": "kN·m",
    "knm": "kN·m",
    "kgf-cm": "kgf·cm",
    "kgf.cm": "kgf·cm",
    "kgf*cm": "kgf·cm",
    "kgfcm": "kgf·cm",
    "lbf.in": "lbf·in",
    "lbf.ft": "lbf·ft",
    "lbf-ft": "lbf·ft",
    "lb·ft": "lbf·ft",
    "lb-ft": "lbf·ft",
    "ft·lbf": "lbf·ft",
    "ft.lbf": "lbf·ft",
    "ft-lbf": "lbf·ft",
    "kgf-mm": "kgf·mm",
    "kgfmm": "kgf·mm",
    "n/mm2": "N/mm²",
    "n/mm^2": "N/mm²",
    "n/mm²": "N/mm²",
    "n/um": "N/µm",
    "n/㎛": "N/µm",
    "kn/um": "kN/µm",
    "kn/㎛": "kN/µm",
    "kgf/cm2": "kgf/cm²",
    "kgf/cm^2": "kgf/cm²",
    "kgf/cm²": "kgf/cm²",
    "barg": "bar(g)",
    "bar-g": "bar(g)",
    "bar(g)": "bar(g)",
    "pag": "Pa(g)",
    "kpag": "kPa(g)",
    "mpag": "MPa(g)",
    "psig": "psi(g)",
    "kgf/cm2g": "kgf/cm²(g)",
    "kgf/cm^2g": "kgf/cm²(g)",
    "kgf/cm²g": "kgf/cm²(g)",
    "kgf/cm2(g)": "kgf/cm²(g)",
    "kgf/cm^2(g)": "kgf/cm²(g)",
    "pa-g": "Pa(g)",
    "kpa-g": "kPa(g)",
    "mpa-g": "MPa(g)",
    "bara": "bar(a)",
    "bar-a": "bar(a)",
    "bar abs": "bar(a)",
    "paa": "Pa(a)",
    "kpaa": "kPa(a)",
    "mpaa": "MPa(a)",
    "psia": "psi(a)",
    "kgf/cm2a": "kgf/cm²(a)",
    "kgf/cm^2a": "kgf/cm²(a)",
    "kgf/cm²a": "kgf/cm²(a)",
    "pa-a": "Pa(a)",
    "kpa-a": "kPa(a)",
    "mpa-a": "MPa(a)",
    "bard": "bar(d)",
    "bar-d": "bar(d)",
    "pad": "Pa(d)",
    "kpad": "kPa(d)",
    "mpad": "MPa(d)",
    "psid": "psi(d)",
    "kgf/cm2d": "kgf/cm²(d)",
    "kgf/cm^2d": "kgf/cm²(d)",
    "kgf/cm²d": "kgf/cm²(d)",
    "m3/s": "m³/s",
    "m3/min": "m³/min",
    "m3/h": "m³/h",
    "kgf/mm2": "kgf/mm²",
    "lpm": "L/min",
    "l/min": "L/min",
    "nl/min": "Nl/min",
    "nlpm": "Nl/min",
    "n l/min": "Nl/min",
    "l(std)/min": "L(std)/min",
    "m3(std)/s": "m³(std)/s",
    "m3(std)/min": "m³(std)/min",
    "dm3/min(anr)": "dm³/min(ANR)",
    "kg*m2": "kg·m²",
    "kgm2": "kg·m²",
    "kg*m^2": "kg·m²",
    "*10⁻⁴ kg·m²": "×10⁻⁴ kg·m²",
    "*10-4 kg·m²": "×10⁻⁴ kg·m²",
    "*10^-4 kg·m²": "×10⁻⁴ kg·m²",
    "*10⁻⁴kg·m²": "×10⁻⁴ kg·m²",
    "10⁻⁴ kg·m²": "×10⁻⁴ kg·m²",
    "kg*mm2": "kg·mm²",
    "kg*mm^2": "kg·mm²",
    "g*mm2": "g·mm²",
    "g*mm^2": "g·mm²",
    "g*cm2": "g·cm²",
    "g*cm^2": "g·cm²",
    "kg/m3": "kg/m³",
    "g/cm3": "g/cm³",
    "lb/in3": "lb/in³",
    "lb/ft3": "lb/ft³",
    "g/mm3": "g/mm³",
    "mm2": "mm²",
    "mm^2": "mm²",
    "cm2": "cm²",
    "cm^2": "cm²",
    "m2": "m²",
    "m^2": "m²",
    "mm3": "mm³",
    "mm^3": "mm³",
    "cm3": "cm³",
    "cm^3": "cm³",
    "m3": "m³",
    "m^3": "m³",
    "mm4": "mm⁴",
    "mm^4": "mm⁴",
    "cm4": "cm⁴",
    "cm^4": "cm⁴",
    "m4": "m⁴",
    "m^4": "m⁴",
    "ohm": "Ω",
    "ohms": "Ω",
    "celsius": "°C",
    "degc": "°C",
    "°c": "°C",
    "fahrenheit": "°F",
    "degf": "°F",
    "°f": "°F",
    "kelvin": "K",
    "mi": "mile",
    "mil": "thou",
    "us": "µs",
    "μs": "µs",
    "day": "d",
    "days": "d",
    "kph": "km/h",
    "km/hr": "km/h",
    "fpm": "ft/min",
    "ipm": "in/min",
    "cm/s2": "cm/s²",
    "cm/s^2": "cm/s²",
    "°": "deg",
    "turn": "rev",
    "turns": "rev",
    "rev/s2": "rev/s²",
    "rad/s2": "rad/s²",
    "rad/s^2": "rad/s²",
    "deg/s2": "deg/s²",
    "deg/s^2": "deg/s²",
    "kips": "kip",
    "oz-f": "ozf",
    "dyne": "dyn",
    "mn·m": "mN·m",
    "mn*m": "mN·m",
    "mn-m": "mN·m",
    "mnm": "mN·m",
    "oz·in": "ozf·in",
    "oz-in": "ozf·in",
    "ozf-in": "ozf·in",
    "ozf*in": "ozf·in",
    "oz*in": "ozf·in",
    "kip-ft": "kip·ft",
    "kip*ft": "kip·ft",
    "n/m2": "Pa",
    "n/m^2": "Pa",
    "n/m²": "Pa",
    "kn/m2": "kPa",
    "kn/m^2": "kPa",
    "kn/m²": "kPa",
    "torr": "Torr",
    **_LIQUID_COLUMN_ALIASES,
    "ft2": "ft²",
    "ft^2": "ft²",
    "in2": "in²",
    "in^2": "in²",
    "ft3": "ft³",
    "ft^3": "ft³",
    "in3": "in³",
    "in^3": "in³",
    "dm3": "L",
    "dm^3": "L",
    "dm³": "L",
    "l": "L",
    "cc": "cm³",
    "usgal": "gal",
    "gal(us)": "gal",
    "l/h": "L/h",
    "lph": "L/h",
    "ml/min": "mL/min",
    "cc/min": "mL/min",
    "nm3": "Nm³",
    "nm^3": "Nm³",
    "nm3/min": "Nm³/min",
    "nm3/h": "Nm³/h",
    "nm^3/h": "Nm³/h",
    "nm^3/min": "Nm³/min",
    "kg*cm2": "kg·cm²",
    "kg*cm^2": "kg·cm²",
    "kgf*cm*s2": "kgf·cm·s²",
    "kgf*cm*s^2": "kgf·cm·s²",
    "kgf·cm·s2": "kgf·cm·s²",
    "kgf*m*s2": "kgf·m·s²",
    "kgf*m*s^2": "kgf·m·s²",
    "lb*in2": "lb·in²",
    "lb*in^2": "lb·in²",
    "lb-in2": "lb·in²",
    "lb-in^2": "lb·in²",
    "lb*ft2": "lb·ft²",
    "lb*ft^2": "lb·ft²",
    "oz*in2": "oz·in²",
    "oz*in^2": "oz·in²",
    "oz-in2": "oz·in²",
    "oz-in^2": "oz·in²",
    "w*s": "W·s",
    "ws": "W·s",
    "btu": "BTU",
    "kgf*m/s": "kgf·m/s",
    "ft*lbf/s": "ft·lbf/s",
    "btu/h": "BTU/h",
    "btu/hr": "BTU/h",
    "kg/l": "kg/L",
    "g/ml": "g/cm³",
    "t/m3": "t/m³",
    "in4": "in⁴",
    "in^4": "in⁴",
    "n/cm": "N/cm",
    "kn/m": "kN/m",
    "kgf/mm": "kgf/mm",
    "lbf/in": "lbf/in",
    "lb/in": "lbf/in",
    "n*m/deg": "N·m/deg",
    "nm/deg": "N·m/deg",
    "n*m/arcmin": "N·m/arcmin",
    "nm/arcmin": "N·m/arcmin",
    "n·m/arcmin": "N·m/arcmin",
    "n·m/deg": "N·m/deg",
    "1/°c": "1/K",
    "/k": "1/K",
    "1/degc": "1/K",
    # Expansion coefficients as data sheets print them: per kelvin or per degree Celsius
    # (the same step), in ppm, µm/(m·K) or ×10⁻⁶.
    "1/℃": "1/K",
    "/°c": "1/K",
    "/℃": "1/K",
    "/degc": "1/K",
    "k⁻¹": "1/K",
    "°c⁻¹": "1/K",
    "℃⁻¹": "1/K",
    "ppm/°c": "ppm/K",
    "ppm/℃": "ppm/K",
    "ppm/degc": "ppm/K",
    "µm/(m·k)": "ppm/K",
    "um/(m*k)": "ppm/K",
    "µm/(m*k)": "ppm/K",
    "um/(m·k)": "ppm/K",
    "µm/(m·°c)": "ppm/K",
    "µm/(m*°c)": "ppm/K",
    "um/(m·°c)": "ppm/K",
    "um/(m*°c)": "ppm/K",
    "µm/m/k": "ppm/K",
    "um/m/k": "ppm/K",
    "µm/m/°c": "ppm/K",
    "um/m/°c": "ppm/K",
    "µm/m·k": "ppm/K",
    "µm/(m·℃)": "ppm/K",
    "*10⁻⁶/k": "ppm/K",
    "*10⁻⁶/°c": "ppm/K",
    "x10⁻⁶/k": "ppm/K",
    "x10⁻⁶/°c": "ppm/K",
    "10⁻⁶/k": "ppm/K",
    "10⁻⁶/°c": "ppm/K",
    "1/degf": "1/°F",
    "ua": "µA",
    "μa": "µA",
    "uh": "µH",
    "μh": "µH",
    "kohm": "kΩ",
    "mn·m/a": "mN·m/A",
    "mnm/a": "mN·m/A",
    "nm/a": "N·m/A",
    "n*m/a": "N·m/A",
    "v/(rad/s)": "V·s/rad",
    "v/krpm": "V/krpm",
    "v/1000rpm": "V/krpm",
    "v/1000 rpm": "V/krpm",
    "miles": "mile",
    "wh": "W·h",
    "w*h": "W·h",
    "w-h": "W·h",
    "kwh": "kW·h",
    "kw*h": "kW·h",
    "kw-h": "kW·h",
    "mm/rev": "mm",
    "cm/rev": "cm",
    "m/rev": "m",
}
# fmt: on


def _alias_key(token: Any) -> str:
    value = _trim(num.to_text("" if token is None else token))
    for search, replacement in (("⋅", "·"), ("∙", "·"), ("×", "*"), ("−", "-"), ("μ", "µ")):
        value = value.replace(search, replacement)
    value = _WHITESPACE_RUN.sub(" ", value)
    return value.lower()


_CANONICAL_BY_ALIAS_KEY: dict[str, str] = {}
for _unit in _UNIT_DEFINITIONS:
    _CANONICAL_BY_ALIAS_KEY[_alias_key(_unit)] = _unit
for _alias, _unit in _BASE_ALIASES.items():
    if _unit:
        _CANONICAL_BY_ALIAS_KEY[_alias_key(_alias)] = _unit
del _unit, _alias

# SI prefixes are case-sensitive. The historical alias table intentionally
# folds case, but doing that for these new units could read MPa·s as mPa·s.
# Restrict the new dimensions to explicit, case-sensitive tokens instead of
# changing the interpretation of any existing physical quantity.
# fmt: off
_FLUID_UNITS_BY_KIND: dict[str, dict[str, str]] = {
    "massFlow": {"kg/s": "kg/s", "kg/h": "kg/h", "g/s": "g/s", "kg/min": "kg/min", "t/h": "t/h", "lb/h": "lb/h"},  # noqa: E501
    "molarMass": {"kg/mol": "kg/mol", "g/mol": "g/mol"},
    "dynamicViscosity": {"Pa·s": "Pa·s", "Pa*s": "Pa·s", "mPa·s": "mPa·s", "mPa*s": "mPa·s", "cP": "cP", "cp": "cP", "P": "P", "N·s/m²": "Pa·s", "N*s/m^2": "Pa·s"},  # noqa: E501
    "kinematicViscosity": {"m²/s": "m²/s", "m^2/s": "m²/s", "mm²/s": "mm²/s", "mm^2/s": "mm²/s", "cSt": "cSt", "cst": "cSt", "St": "St", "cm²/s": "cm²/s", "cm^2/s": "cm²/s"},  # noqa: E501
    "specificHeat": {"J/(kg·K)": "J/(kg·K)", "J/(kg*K)": "J/(kg·K)", "kJ/(kg·K)": "kJ/(kg·K)", "kJ/(kg*K)": "kJ/(kg·K)", "J/(kg·°C)": "J/(kg·K)", "kJ/(kg·°C)": "kJ/(kg·K)", "J/(g·K)": "J/(g·K)", "J/(g*K)": "J/(g·K)", "kcal/(kg·K)": "kcal/(kg·K)", "kcal/(kg·°C)": "kcal/(kg·K)", "kcal/(kg*K)": "kcal/(kg·K)", "BTU/(lb·°F)": "BTU/(lb·°F)", "BTU/(lb*°F)": "BTU/(lb·°F)"},  # noqa: E501
    "thermalConductivity": {"W/(m·K)": "W/(m·K)", "W/(m*K)": "W/(m·K)", "W/(m·°C)": "W/(m·K)", "W/mK": "W/(m·K)", "kcal/(m·h·K)": "kcal/(m·h·K)", "kcal/(m·h·°C)": "kcal/(m·h·K)", "BTU/(h·ft·°F)": "BTU/(h·ft·°F)", "BTU·in/(h·ft²·°F)": "BTU·in/(h·ft²·°F)", "BTU*in/(h*ft^2*°F)": "BTU·in/(h·ft²·°F)"},  # noqa: E501
    "heatTransferCoefficient": {"W/(m²·K)": "W/(m²·K)", "W/(m^2*K)": "W/(m²·K)", "W/(m²*K)": "W/(m²·K)", "W/(m²·°C)": "W/(m²·K)", "kW/(m²·K)": "kW/(m²·K)", "kcal/(m²·h·K)": "kcal/(m²·h·K)", "kcal/(m²·h·°C)": "kcal/(m²·h·K)", "BTU/(h·ft²·°F)": "BTU/(h·ft²·°F)"},  # noqa: E501
    "specificGasConstant": {"J/(kg·K)": "J/(kg·K)", "J/(kg*K)": "J/(kg·K)", "kJ/(kg·K)": "kJ/(kg·K)", "kJ/(kg*K)": "kJ/(kg·K)", "J/(g·K)": "J/(g·K)"},  # noqa: E501
}

unit_profiles: list[dict[str, Any]] = [
    {
        "id": "metric-mechanical-v1",
        "title": "Metric Mechanical",
        "description": "FA·기계설계 기본 표시 단위입니다. 제조사 카탈로그 최빈 관용 표기를 따르며, 내부 계산은 항상 SI canonical 을 사용합니다.",  # noqa: E501
        "units": {
            "ratio": "1", "count": "1", "mass": "kg", "length": "mm", "time": "s", "speed": "mm/s", "acceleration": "m/s²",  # noqa: E501
            "angle": "deg", "angularSpeed": "r/min", "angularAcceleration": "rad/s²", "force": "N", "torque": "N·m", "pressure": "MPa",  # noqa: E501
            "area": "mm²", "volume": "L", "standardVolume": "L(std)", "flow": "L/min", "standardFlow": "L(std)/min",  # noqa: E501
            "inertia": "kg·m²", "energy": "J", "power": "W", "apparentPower": "kVA", "illuminance": "lx", "luminousFlux": "lm", "frequency": "Hz", "density": "kg/m³", "secondMoment": "mm⁴",  # noqa: E501
            "sectionModulus": "mm³", "stress": "MPa", "linearStiffness": "N/µm", "torsionalStiffness": "N·m/rad",  # noqa: E501
            "temperature": "°C", "temperatureDifference": "K", "linearThermalExpansion": "ppm/K", "massFlow": "kg/s", "molarMass": "kg/mol", "dynamicViscosity": "Pa·s", "kinematicViscosity": "m²/s", "specificHeat": "J/(kg·K)", "thermalConductivity": "W/(m·K)", "heatTransferCoefficient": "W/(m²·K)", "specificGasConstant": "J/(kg·K)", "current": "A", "voltage": "V", "resistance": "Ω", "inductance": "mH",  # noqa: E501
            "torqueConstant": "N·m/A", "backEmfConstant": "V·s/rad",
        },
    },
    {
        "id": "mmgs-cad-v1",
        "title": "MMGS CAD",
        "description": "millimeter, gram, second 중심의 CAD 질량 특성 표시 단위입니다. 힘은 N으로 표시합니다.",  # noqa: E501
        "units": {
            "ratio": "1", "count": "1", "mass": "g", "length": "mm", "time": "s", "speed": "mm/s", "acceleration": "mm/s²",  # noqa: E501
            "angle": "deg", "angularSpeed": "rpm", "angularAcceleration": "rpm/s", "force": "N", "torque": "N·mm", "pressure": "N/mm²",  # noqa: E501
            "area": "mm²", "volume": "mm³", "standardVolume": "L(std)", "flow": "L/min", "standardFlow": "Nl/min",  # noqa: E501
            "inertia": "g·mm²", "energy": "N·mm", "power": "W", "apparentPower": "kVA", "illuminance": "lx", "luminousFlux": "lm", "frequency": "Hz", "density": "g/mm³", "secondMoment": "mm⁴",  # noqa: E501
            "sectionModulus": "mm³", "stress": "N/mm²", "linearStiffness": "N/mm", "torsionalStiffness": "N·mm/rad",  # noqa: E501
            "temperature": "°C", "temperatureDifference": "K", "linearThermalExpansion": "ppm/K", "massFlow": "kg/s", "molarMass": "kg/mol", "dynamicViscosity": "Pa·s", "kinematicViscosity": "m²/s", "specificHeat": "J/(kg·K)", "thermalConductivity": "W/(m·K)", "heatTransferCoefficient": "W/(m²·K)", "specificGasConstant": "J/(kg·K)", "current": "A", "voltage": "V", "resistance": "Ω", "inductance": "mH",  # noqa: E501
            "torqueConstant": "N·mm/A", "backEmfConstant": "V·s/rad",
        },
    },
    {
        "id": "mks-si-v1",
        "title": "MKS / SI",
        "description": "meter, kilogram, second와 SI 유도 단위를 사용합니다.",
        "units": dict(canonical_unit_by_kind),
    },
]
# fmt: on

_PROFILE_BY_ID = {profile["id"]: profile for profile in unit_profiles}
DEFAULT_INPUT_UNIT_PROFILE_ID = "metric-mechanical-v1"
DEFAULT_DISPLAY_UNIT_PROFILE_ID = "metric-mechanical-v1"


def _key(value: Any) -> str | None:
    """Property key for a lookup; non-string keys never match the string-keyed tables."""
    return value if isinstance(value, str) else None


def get_unit_profile(profile_id: Any = DEFAULT_DISPLAY_UNIT_PROFILE_ID) -> dict[str, Any]:
    if profile_id is None:
        profile_id = DEFAULT_DISPLAY_UNIT_PROFILE_ID
    profile = _PROFILE_BY_ID.get(_key(profile_id))
    if not profile:
        raise num.InputRangeError(f"Unsupported unit profile: {num.to_text(profile_id)}")
    return profile


def list_unit_profiles() -> list[dict[str, Any]]:
    return [
        {
            "id": profile["id"],
            "title": profile["title"],
            "description": profile["description"],
            "units": dict(profile["units"]),
        }
        for profile in unit_profiles
    ]


def display_unit_for_kind(kind: Any, profile_id: Any = DEFAULT_DISPLAY_UNIT_PROFILE_ID) -> str:
    profile = get_unit_profile(profile_id)
    unit = profile["units"].get(_key(kind))
    if unit is None:
        unit = canonical_unit_by_kind.get(_key(kind))
    if not num.truthy(unit):
        raise num.InputRangeError(f"Unknown quantity kind: {num.to_text(kind)}")
    return unit


default_display_unit_by_kind = dict(get_unit_profile(DEFAULT_DISPLAY_UNIT_PROFILE_ID)["units"])


def list_units_for_kind(kind: Any, options: dict[str, Any] | None = None) -> list[str]:
    preferred_profile_id = (options or {}).get("preferredProfileId")
    units = [unit for unit, definition in _UNIT_DEFINITIONS.items() if kind in definition["kinds"]]
    if not num.truthy(preferred_profile_id):
        return units
    preferred = display_unit_for_kind(kind, preferred_profile_id)
    canonical = canonical_unit_by_kind.get(_key(kind))

    def compare(left: str, right: str) -> int:
        if left == preferred:
            return -1
        if right == preferred:
            return 1
        if left == canonical:
            return -1
        if right == canonical:
            return 1
        return (left.casefold() > right.casefold()) - (left.casefold() < right.casefold())

    return sorted(units, key=functools.cmp_to_key(compare))


def _number_out(value: Any) -> Any:
    return float(value) if num.is_number(value) else value


def _is_kind(kind: Any) -> bool:
    return isinstance(kind, str) and kind in canonical_unit_by_kind


class AmbiguousUnitError(num.InputRangeError):
    """A unit spelling whose SI prefix could mean milli or mega."""


def _prefix_case_conflict(raw: str, normalized: str) -> bool:
    """A mixed-case token whose m/M prefix reads differently from the unit it matched, such as
    ``mPa`` (millipascal) matching ``MPa`` or ``Mg`` matching ``mg``. All-lowercase and
    all-uppercase spellings (``mpa``, ``MM``) keep their case-insensitive meaning."""
    if raw in (raw.lower(), raw.upper()) or not raw or not normalized:
        return False
    return raw[0] in "mM" and normalized[0] in "mM" and raw[0] != normalized[0]


# Spellings of "per minute" and "per second" (alias keys: case-folded), read by the kind.
_PER_MINUTE = (
    "1/min", "/min", "min⁻¹", "min^-1", "min-1", "1/minute", "/minute", "per min",
    "per·min", "per minute", "per·minute", "1/분", "/분",
)  # fmt: skip
_PER_SECOND = ("/s", "s⁻¹", "s^-1", "s-1", "/sec", "per second", "per·second")
_RATE_PER_MINUTE = ("cpm", "cycles/min", "cycle/min", "times/min", "strokes/min", "회/분")


_SPACED_REFERENCE = re.compile(r" (\([gad]\))\Z")


def normalize_unit_token(kind: Any, token: Any) -> dict[str, Any]:
    if not _is_kind(kind):
        raise num.InputRangeError(f"Unknown quantity kind: {num.to_text(kind)}")
    if not isinstance(token, str):
        raise num.InputTypeError(f"A {kind} quantity needs a unit string.")
    raw = _trim(token)
    if not raw:
        raise num.InputTypeError(f"A {kind} quantity needs a unit string.")
    fluid_units = _FLUID_UNITS_BY_KIND.get(kind)
    if fluid_units:
        normalized = fluid_units.get(raw)
    elif raw in _UNIT_DEFINITIONS and kind in _UNIT_DEFINITIONS[raw]["kinds"]:
        normalized = raw
    else:
        normalized = _CANONICAL_BY_ALIAS_KEY.get(_alias_key(raw))
    if not normalized and kind == "pressure":
        # A reference suffix written after a space: 'kPa (g)', 'mmHg (a)'.
        normalized = _CANONICAL_BY_ALIAS_KEY.get(_SPACED_REFERENCE.sub(r"\1", _alias_key(raw)))
    key = _alias_key(raw)
    if kind == "acceleration" and key == "g":
        normalized = "g0"
    # "1/min" 은 frequency(1/60 Hz)와 angularSpeed(1회전/분 = 2π/60 rad/s)에서 배율이 다릅니다.
    # 물리량 종류가 angularSpeed 이면 회전수 표기로 해석합니다(카탈로그 r/min·min⁻¹ 과 동일).
    if kind == "angularSpeed" and key in _PER_MINUTE:
        normalized = "rpm"
    # A rate (cycles, strokes, reciprocations) per minute or per second: '15 /min',
    # '15 min⁻¹'. As a frequency, min⁻¹ is 1/60 Hz; only an angular speed reads it as rpm.
    if kind == "frequency" and (key in _PER_MINUTE or key in _RATE_PER_MINUTE):
        normalized = "1/min"
    if kind == "frequency" and key in _PER_SECOND:
        normalized = "1/s"
    # A temperature difference written with an explicit Δ on the kelvin.
    if kind == "temperatureDifference" and key in ("δk", "delta k", "delta·k", "deltak"):
        normalized = "K"
    if kind == "standardFlow" and key in ("lpm", "l/min"):
        normalized = "L(std)/min"
    if kind == "flow" and key in ("nl/min", "nlpm"):
        normalized = "L/min"
    if not normalized:
        raise num.InputRangeError(f"Unsupported unit: {raw}")
    if _prefix_case_conflict(raw, normalized):
        raise AmbiguousUnitError(
            f"Ambiguous unit prefix in {raw!r}: m is milli and M is mega. "
            f"Write {normalized!r} if that is what you mean."
        )
    definition = _UNIT_DEFINITIONS.get(normalized)
    if not definition or kind not in definition["kinds"]:
        raise num.InputTypeError(f"{raw} is not a unit of {kind}.")
    semantic_denominator = "rev" if _SEMANTIC_DENOMINATOR.search(raw) else None
    return {
        "token": raw,
        "unit": normalized,
        "aliasApplied": raw != normalized,
        "semanticDenominator": semantic_denominator,
        "pressureReference": definition.get("pressureReference"),
    }


def _definition_for(kind: Any, unit_token: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    resolution = normalize_unit_token(kind, unit_token)
    return resolution, _UNIT_DEFINITIONS[resolution["unit"]]


def to_canonical(kind: Any, value: Any, unit_token: Any) -> float:
    number = num.as_number(value)
    if not math.isfinite(number):
        raise num.InputTypeError(f"Value must be a finite number: {num.to_text(value)}")
    _, definition = _definition_for(kind, unit_token)
    if kind == "temperature":
        return number * definition["factor"] + definition.get("offset", 0.0)
    return number * definition["factor"]


def from_canonical(kind: Any, value: Any, unit_token: Any) -> float:
    number = num.as_number(value)
    if number != number:
        raise num.InputTypeError(f"Value must be a number: {num.to_text(value)}")
    _, definition = _definition_for(kind, unit_token)
    if kind == "temperature":
        return num.div(number - definition.get("offset", 0.0), definition["factor"])
    return num.div(number, definition["factor"])


def convert_value(kind: Any, value: Any, from_unit: Any, to_unit: Any) -> float:
    return from_canonical(kind, to_canonical(kind, value, from_unit), to_unit)


def conversion_evidence(
    kind: Any, value: Any, from_unit_token: Any, to_unit_token: Any
) -> dict[str, Any]:
    source = normalize_unit_token(kind, from_unit_token)
    target = normalize_unit_token(kind, to_unit_token)
    canonical_value = to_canonical(kind, value, source["unit"])
    converted_value = from_canonical(kind, canonical_value, target["unit"])
    semantic = source["semanticDenominator"]
    pressure = source["pressureReference"]
    return {
        "schemaVersion": "fa.units.conversion.v1",
        "kind": kind,
        "input": {
            "value": num.as_number(value),
            "unitToken": source["token"],
            "unit": source["unit"],
        },
        "canonical": {"value": canonical_value, "unit": canonical_unit_by_kind[kind]},
        "output": {"value": converted_value, "unitToken": target["token"], "unit": target["unit"]},
        "aliasApplied": source["aliasApplied"] or target["aliasApplied"],
        "semanticDenominator": target["semanticDenominator"] if semantic is None else semantic,
        "pressureReference": target["pressureReference"] if pressure is None else pressure,
        "unitSystemVersion": UNIT_SYSTEM_SCHEMA_VERSION,
    }


_QUANTITY_RESERVED = ("displayUnit", "displayProfileId", "type", "kind", "value", "unit")
_CANONICAL_RESERVED = (*_QUANTITY_RESERVED, "pressureReference")


def quantity(
    kind: Any, value: Any, unit: Any = None, metadata: dict[str, Any] | None = None
) -> dict[str, Any]:
    if not _is_kind(kind):
        raise num.InputRangeError(f"Unknown quantity kind: {num.to_text(kind)}")
    if unit is None:
        unit = canonical_unit_by_kind[kind]
    metadata = {} if metadata is None else metadata
    resolution = normalize_unit_token(kind, unit)
    display_unit = metadata.get("displayUnit")
    display_profile_id = metadata.get("displayProfileId")
    provenance = {key: item for key, item in metadata.items() if key not in _QUANTITY_RESERVED}
    if display_unit is not None:
        selected_display_unit = display_unit
    elif num.truthy(display_profile_id):
        selected_display_unit = display_unit_for_kind(kind, display_profile_id)
    else:
        selected_display_unit = resolution["unit"]
    result = {
        "type": "quantity",
        "kind": kind,
        "value": to_canonical(kind, value, resolution["unit"]),
        "unit": canonical_unit_by_kind[kind],
        "displayUnit": selected_display_unit,
        "displayProfileId": display_profile_id,
        "submittedUnitToken": resolution["token"],
        "normalizedInputUnit": resolution["unit"],
        "pressureReference": resolution["pressureReference"],
    }
    result.update(provenance)
    return result


def canonical_quantity(
    kind: Any, canonical_value: Any, metadata: dict[str, Any] | None = None
) -> dict[str, Any]:
    if not _is_kind(kind):
        raise num.InputRangeError(f"Unknown quantity kind: {num.to_text(kind)}")
    if not num.is_number(canonical_value) or canonical_value != canonical_value:
        raise num.InputTypeError(f"The result must be a number: {num.to_text(canonical_value)}")
    metadata = {} if metadata is None else metadata
    display_unit = metadata.get("displayUnit")
    display_profile_id = metadata.get("displayProfileId")
    explicit_pressure_reference = metadata.get("pressureReference")
    provenance = {key: item for key, item in metadata.items() if key not in _CANONICAL_RESERVED}
    if display_unit is not None:
        selected_display_unit = display_unit
    else:
        selected_display_unit = display_unit_for_kind(
            kind,
            DEFAULT_DISPLAY_UNIT_PROFILE_ID if display_profile_id is None else display_profile_id,
        )
    display_resolution = normalize_unit_token(kind, selected_display_unit)
    result: dict[str, Any] = {
        "type": "quantity",
        "kind": kind,
        "value": float(canonical_value),
        "unit": canonical_unit_by_kind[kind],
        "displayUnit": selected_display_unit,
        "displayProfileId": display_profile_id,
    }
    if kind == "pressure":
        result["pressureReference"] = (
            display_resolution["pressureReference"]
            if explicit_pressure_reference is None
            else explicit_pressure_reference
        )
    result.update(provenance)
    return result


def is_quantity(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and value.get("type") == "quantity"
        and isinstance(value.get("kind"), str)
    )


def quantity_value(value: Any, expected_kind: Any = None) -> Any:
    if not is_quantity(value):
        raise num.InputTypeError("A quantity value is required.")
    if num.truthy(expected_kind) and value["kind"] != expected_kind:
        raise num.InputTypeError(
            f"Expected a {num.to_text(expected_kind)} value but got {value['kind']}."
        )
    return _number_out(value.get("value"))


def convert_quantity(value: Any, target_unit: Any) -> float:
    if not is_quantity(value):
        raise num.InputTypeError("A quantity value is required.")
    return from_canonical(value["kind"], value.get("value"), target_unit)


def with_display_profile(value: Any, profile_id: Any = DEFAULT_DISPLAY_UNIT_PROFILE_ID) -> Any:
    if not is_quantity(value):
        return value
    if profile_id is None:
        profile_id = DEFAULT_DISPLAY_UNIT_PROFILE_ID
    return {
        **value,
        "displayUnit": display_unit_for_kind(value["kind"], profile_id),
        "displayProfileId": profile_id,
    }


def format_number(value: Any, significant_digits: Any = 5) -> str:
    if significant_digits is None:
        significant_digits = 5
    if num.is_number(value) and value == math.inf:
        return "∞"
    if num.is_number(value) and value == -math.inf:
        return "−∞"
    if not num.is_finite(value):
        return "—"
    if value == 0:
        return "0"
    absolute = abs(value)
    if absolute >= 1e6 or absolute < 1e-4:
        return num.format_exponential(value, int(num.nan_max(1, significant_digits - 1)))
    return num.format_grouped(value, maximum_significant_digits=int(significant_digits))


def format_quantity(value: Any, target_unit: Any = None) -> str:
    if target_unit is None and isinstance(value, dict):
        target_unit = value.get("displayUnit")
    if not is_quantity(value):
        return "—"
    unit = default_display_unit_by_kind.get(value["kind"]) if target_unit is None else target_unit
    converted = from_canonical(value["kind"], value.get("value"), unit)
    return f"{format_number(converted)} {num.to_text(unit)}"


def assert_compatible_quantity(value: Any, kind: Any, name: Any) -> Any:
    if not is_quantity(value):
        raise num.InputTypeError(f"{num.to_text(name)} must be a physical quantity.")
    if value["kind"] != kind:
        raise num.InputTypeError(
            f"{num.to_text(name)} must be of kind {num.to_text(kind)}, but got {value['kind']}."
        )
    return _number_out(value.get("value"))


def unit_definition(unit: Any) -> dict[str, Any] | None:
    normalized = _CANONICAL_BY_ALIAS_KEY.get(_alias_key(unit))
    return (
        {"unit": normalized, **copy.deepcopy(_UNIT_DEFINITIONS[normalized])} if normalized else None
    )


# --- explaining unit mistakes -------------------------------------------------------------

_REFERENCE_SUFFIXES = {"gauge": "(g)", "absolute": "(a)", "differential": "(d)"}
_EXAMPLE_UNITS = {
    "pressure": ("bar", "kPa"),
    "stress": ("MPa", "N/mm²"),
    "length": ("mm", "m"),
    "angularSpeed": ("rpm", "rad/s"),
    "flow": ("L/min", "m³/s"),
    "time": ("s", "ms"),
    "force": ("N", "kN"),
    "torque": ("N·m", "N·mm"),
    "mass": ("kg", "g"),
    "speed": ("mm/s", "m/s"),
    "area": ("mm²", "m²"),
    "power": ("W", "kW"),
    "energy": ("J", "kJ"),
    "angle": ("deg", "rad"),
    "temperature": ("°C", "K"),
}


UNIT_NOTES = {
    "hp": "hp is mechanical (imperial) horsepower, 745.6999 W; metric horsepower is PS "
    "(735.4988 W), also written hp(M).",
    "PS": "PS is metric horsepower, 735.4988 W; mechanical (imperial) horsepower is hp "
    "(745.6999 W), also written hp(I).",
}
"""What a unit means when its name alone could be read two ways."""


def unit_notes(kind: Any, *tokens: Any) -> list[str]:
    """Notes for the units among ``tokens`` whose names are easily confused (horsepower)."""
    notes = []
    for token in tokens:
        try:
            unit = normalize_unit_token(kind, token)["unit"]
        except num.KernelError:
            continue
        if unit in UNIT_NOTES and UNIT_NOTES[unit] not in notes:
            notes.append(UNIT_NOTES[unit])
    return notes


def kind_label(kind: Any) -> str:
    """'angularSpeed' -> 'angular speed'."""
    return re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", num.to_text(kind)).lower()


def kinds_of_unit(token: Any) -> list[str]:
    """Every quantity kind a unit spelling belongs to: 'kg' -> ['mass']."""
    found = []
    for kind in canonical_unit_by_kind:
        try:
            normalize_unit_token(kind, token)
        except num.KernelError:
            continue
        found.append(kind)
    return found


def example_units(kind: Any, pressure_reference: Any = None) -> list[str]:
    """Two units that work for ``kind``; for a pressure, with the reference suffix the input
    needs ('bar(g)', 'kPa(g)')."""
    examples = list(_EXAMPLE_UNITS.get(kind, ()))
    if not examples and _is_kind(kind):
        candidates = [display_unit_for_kind(kind), canonical_unit_by_kind.get(kind)]
        candidates += list_units_for_kind(kind)
        for unit in candidates:
            if unit and unit not in examples and unit not in ("1", "r/min"):
                examples.append(unit)
    suffix = _REFERENCE_SUFFIXES.get(pressure_reference) if kind == "pressure" else None
    return [unit + suffix if suffix else unit for unit in examples][:2]


_WEIGHT_OF = {"kg": "kgf", "t": "tf", "lb": "lbf", "oz": "ozf"}
_MASS_OF = {weight: mass for mass, weight in _WEIGHT_OF.items()}
_STANDARD_GRAVITY = 9.80665


def _fits(kind: Any, unit: str) -> bool:
    try:
        normalize_unit_token(kind, unit)
    except num.KernelError:
        return False
    return True


def weight_hint(kind: Any, unit: Any, value: Any = None) -> str | None:
    """A mass unit given for a force (or a torque, pressure or stress built on one), or a force
    unit given for a mass: how to write what was probably meant. '15 kg' for a force ->
    '15 kgf' (147.1 N); '147 N' for a mass -> 147 N ÷ g = 14.99 kg."""
    if not isinstance(unit, str):
        return None
    number = value if num.is_finite(value) else None
    shown = "" if number is None else f"{num.number_text(number)} "
    g = num.number_text(_STANDARD_GRAVITY)
    if kind in ("force", "torque", "pressure", "stress"):
        swapped = re.sub(
            r"(?<![A-Za-z])(kg|lb|oz|t)(?![A-Za-z])", lambda m: _WEIGHT_OF[m.group(1)], unit
        )
        if swapped == unit or not _fits(kind, swapped):
            return None
        if unit in _WEIGHT_OF:
            hint = (
                f"A mass is not a force: for the weight of a {shown}{unit} mass write "
                f"'{shown}{swapped}' (mass × g, g = {g} m/s²)"
            )
            if kind == "force" and number is not None:
                hint += f", which is {to_canonical('force', number, swapped):.4g} N"
            return hint + "."
        return (
            f"The {unit!r} here is built on a mass unit; for the force-based unit write "
            f"'{shown}{swapped}' (1 kgf = {g} N)."
        )
    if kind == "mass":
        swapped = re.sub(
            r"(?<![A-Za-z])(kgf|lbf|ozf|tf)(?![A-Za-z])", lambda m: _MASS_OF[m.group(1)], unit
        )
        if swapped != unit and _fits("mass", swapped):
            return (
                f"{unit} is a weight, not a mass: a {shown}{unit} weight is the weight of a "
                f"{shown}{swapped} mass, so write '{shown}{swapped}'."
            )
        if _fits("force", unit):
            hint = f"{unit} is a force, not a mass: a mass is its weight divided by g ({g} m/s²)"
            if number is not None:
                kilograms = to_canonical("force", number, unit) / _STANDARD_GRAVITY
                hint += f", {shown}{unit} ÷ g = {kilograms:.4g} kg"
            return hint + "."
    return None


# 'kgf·m²', 'kgfm2', 'kgf*m^2': the unit motor catalogs give GD² in.
_GD2_UNIT = re.compile(r"kgf[·*.]?m(?:²|\^?2)", re.IGNORECASE)


def unit_mismatch_message(
    name: str, kind: Any, unit: Any, pressure_reference: Any = None, value: Any = None
) -> str:
    """Why ``unit`` does not fit an input: the input, the unit given, the quantity it needs,
    what the unit is instead, and units that would work. ``value``, when given, makes a hint
    concrete ('write 15 kgf')."""
    given = num.to_text(unit)
    label = kind_label(kind)
    article = "an" if label[:1].lower() in "aeiou" else "a"
    message = f"{name}: unit {given!r} does not fit; {name} needs {article} {label} unit"
    suffix = _REFERENCE_SUFFIXES.get(pressure_reference) if kind == "pressure" else None
    if suffix:
        message += f" with the {pressure_reference} suffix {suffix}"
    message += "."
    try:
        normalize_unit_token(kind, unit)
    except AmbiguousUnitError as exc:
        message += f" {exc.message}"
    except num.KernelError:
        other = [k for k in kinds_of_unit(unit) if k != kind]
        if other:
            message += f" {given!r} is a unit of {' or '.join(kind_label(k) for k in other)}."
        else:
            message += f" {given!r} is not a known unit."
    hint = weight_hint(kind, unit, value)
    if hint:
        message += f" {hint}"
    if kind == "inertia" and _GD2_UNIT.fullmatch(given.replace(" ", "")):
        message += (
            f" {given!r} is how catalogs write GD² (flywheel effect), not J: give the same "
            "number in 'kg·m²' as gd2 of mechanics.gd2-inertia.v1, which gives J = GD²/4."
        )
    examples = example_units(kind, pressure_reference)
    if examples:
        message += f" Use e.g. {' or '.join(repr(u) for u in examples)}."
    if suffix:
        message += " Write (g) for gauge, (a) for absolute, (d) for differential pressure."
    return message


def pressure_reference_message(name: str, required: Any, given: Any) -> str:
    """A pressure given with the wrong reference, or with none: say which one the input needs."""
    suffix = _REFERENCE_SUFFIXES.get(required, "")
    stated = f"is {given}" if given in _REFERENCE_SUFFIXES else "has no reference suffix"
    examples = " or ".join(repr(u) for u in example_units("pressure", required))
    return (
        f"{name} must be a {required} pressure, but the value given {stated}. Write the unit "
        f"with {suffix}, e.g. {examples}; (g) is gauge, (a) absolute, (d) differential. "
        "Converting between them needs the ambient pressure."
    )
