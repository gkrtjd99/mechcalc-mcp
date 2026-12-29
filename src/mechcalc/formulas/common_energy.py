"""Energy from the values users usually have: the heat to warm a batch of liquid, gas or solid
by a temperature step, and the heater power or heating time that delivers it."""

from __future__ import annotations

from typing import Any

from .. import numeric as num
from ..verification_energy import RECORDS
from .design_common import choice, contract, out, quantity, read, result, shown, step
from .fluid_properties import KELVIN, TABLES, properties, specific_heat
from .helpers import register_formula


def _source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _given(inputs: dict[str, Any], *names: str) -> list[str]:
    return [name for name in names if inputs.get(name) is not None]


# --- fluid.batch-heating.v1 --------------------------------------------------------------


def _temperatures(inputs: dict[str, Any]) -> tuple[float, float | None, float | None]:
    """(ΔT, initial K or None, final K or None) from any two of initial, final and change, or
    the change alone."""
    given = _given(inputs, "initialTemperature", "finalTemperature", "temperatureChange")
    if len(given) == 3:
        raise num.InputRangeError(
            "Give two of initialTemperature, finalTemperature and temperatureChange, not all three."
        )
    initial = None if "initialTemperature" not in given else read(inputs, "initialTemperature", "temperature")  # fmt: skip
    final = None if "finalTemperature" not in given else read(inputs, "finalTemperature", "temperature")  # fmt: skip
    if "temperatureChange" in given:
        change = read(inputs, "temperatureChange", "temperatureDifference")
        if initial is not None:
            final = initial + change
        elif final is not None:
            initial = final - change
    elif initial is not None and final is not None:
        change = final - initial
    else:
        raise num.InputRangeError(
            "Give initialTemperature and finalTemperature, or temperatureChange."
        )
    if change <= 0:
        raise num.InputRangeError("finalTemperature must be above initialTemperature (heating).")
    return change, initial, final


def _efficiency(inputs: dict[str, Any]) -> float:
    if inputs.get("efficiency") is None:
        return 1.0
    value = read(inputs, "efficiency", "ratio")
    if value > 1:
        raise num.InputRangeError("efficiency must be above 0 and at most 1.")
    return value


def _batch_heating(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    change, initial, final = _temperatures(inputs)
    fluid = inputs.get("fluid")
    if fluid is not None and fluid not in TABLES:
        raise num.InputRangeError(f"fluid must be one of: {', '.join(TABLES)}.")
    outputs: dict[str, Any] = {"temperatureChange": out("temperatureDifference", change, "K")}
    steps = []
    parts = []

    def need_temperatures(what: str) -> tuple[float, float]:
        if initial is None or final is None:
            raise num.InputRangeError(
                f"The {what} of fluid needs the temperatures: give initialTemperature or "
                "finalTemperature as well."
            )
        return initial - KELVIN, final - KELVIN

    # Mass: given, or volume times a density that is given or read at the start temperature.
    if _given(inputs, "mass"):
        if _given(inputs, "volume", "density"):
            raise num.InputRangeError("Give mass, or volume with density or fluid, not both.")
        mass = read(inputs, "mass", "mass")
    elif _given(inputs, "volume"):
        volume = read(inputs, "volume", "volume")
        if _given(inputs, "density"):
            density = read(inputs, "density", "density")
        elif fluid is not None:
            start, _ = need_temperatures("density")
            density = properties(fluid, round(start, 9))[0]
            outputs["densityUsed"] = out("density", density, "kg/m³")
            steps.append(step("densityUsed", f"ρ of {fluid} at the initial temperature", "density", density, "kg/m³"))  # fmt: skip
        else:
            raise num.InputRangeError("volume needs density or fluid to give the mass.")
        mass = volume * density
        steps.append(step("mass", "m = V·ρ", "mass", mass, "kg"))
        parts.append(
            f"m = {shown('volume', volume, 'L')} × {shown('density', density, 'kg/m³')}"
            f" = {shown('mass', mass, 'kg')}"
        )
    else:
        raise num.InputRangeError("Give mass, or volume with density or fluid.")
    outputs["mass"] = out("mass", mass, "kg")

    # Specific heat: given, or the table value at the mean temperature.
    if _given(inputs, "specificHeat"):
        cp = read(inputs, "specificHeat", "specificHeat")
    elif fluid is not None:
        start, end = need_temperatures("specific heat")
        cp = specific_heat(fluid, round((start + end) / 2, 9))
        specific_heat(fluid, round(end, 9))  # the end temperature must be inside the table too
        steps.append(step("specificHeatUsed", f"cp of {fluid} at the mean temperature", "specificHeat", cp, "kJ/(kg·K)"))  # fmt: skip
    else:
        raise num.InputRangeError("Give specificHeat, or fluid to read it from the table.")
    outputs["specificHeatUsed"] = out("specificHeat", cp, "kJ/(kg·K)")

    heat = mass * cp * change
    outputs["heatRequired"] = out("energy", heat, "kJ")
    steps.append(step("heatRequired", "Q = m·cp·ΔT", "energy", heat, "kJ"))
    parts.append(
        f"Q = {shown('mass', mass, 'kg')} × {shown('specificHeat', cp, 'kJ/(kg·K)')} × "
        f"{shown('temperatureDifference', change, 'K')} = {shown('energy', heat, 'kJ')}"
        f" ({heat / 3.6e6:.6g} kWh)"
    )

    efficiency = _efficiency(inputs)
    timing = _given(inputs, "heatingTime", "heaterPower")
    if len(timing) == 2:
        raise num.InputRangeError("Give heatingTime or heaterPower, not both.")
    if inputs.get("efficiency") is not None:
        supplied = heat / efficiency
        outputs["heatSupplied"] = out("energy", supplied, "kJ")
        steps.append(step("heatSupplied", "Q/η", "energy", supplied, "kJ"))
    if timing == ["heatingTime"]:
        time = read(inputs, "heatingTime", "time")
        power = heat / (time * efficiency)
        outputs["heaterPower"] = out("power", power, "kW")
        steps.append(step("heaterPower", "P = Q/(t·η)", "power", power, "kW"))
        parts.append(
            f"P = Q/({shown('time', time, 'min')} × {efficiency:g}) = {shown('power', power, 'kW')}"
        )
    elif timing == ["heaterPower"]:
        power = read(inputs, "heaterPower", "power")
        time = heat / (power * efficiency)
        outputs["heatingTime"] = out("time", time, "min")
        steps.append(step("heatingTime", "t = Q/(P·η)", "time", time, "min"))
        parts.append(
            f"t = Q/({shown('power', power, 'kW')} × {efficiency:g}) = {shown('time', time, 'min')}"
        )
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "fluid.batch-heating.v1",
        "keywords": [
            "가열",
            "가열량",
            "열량",
            "승온",
            "히터 용량",
            "히터 출력",
            "가열 시간",
            "물 데우기",
            "탱크 가열",
            "비열",
            "heating",
            "heat required",
            "heater power",
            "heater sizing",
            "heating time",
            "tank heating",
            "warm up",
            "mcΔT",
        ],
        "title": "배치 가열 열량과 히터 출력 (Q = m·c·ΔT, P = Q/(t·η))",
        "titleEn": "Batch heating: heat required and heater power",
        "domain": "유체",
        "summary": "Heat to raise a batch of mass m by ΔT, Q = m·cp·ΔT, and the heater power that delivers it in a given time, P = Q/(t·η), or the time a given heater takes. The mass may come from a volume and a density, and for water or dry air the density and cp may come from the property tables.",
        "latex": r"Q=m\,c_p\,\Delta T,\quad m=\rho V,\quad P=\frac{Q}{t\,\eta},\quad t=\frac{Q}{P\,\eta}",
        "sourceIds": _source_ids("fluid.batch-heating.v1"),
        "assumptions": [
            "Give mass, or volume with density; with fluid (water or air) and no density, the density is read at the initial temperature from fluid.water-air-properties.v1.",
            "Give specificHeat, or fluid to take cp from the same tables at the mean of the initial and final temperatures; water 0 to 100 °C and dry air -25 to 200 °C at about 1 atm.",
            "Give initialTemperature and finalTemperature, or temperatureChange alone; with fluid and no specificHeat or density, one of the temperatures is needed as well. Heating only: the final temperature must be above the initial one.",
            "Sensible heat only: no phase change (boiling, melting), no reaction, and cp constant at the value used. For air, cp is at constant pressure, so the air is free to expand as it warms (an open or vented space).",
            "efficiency η is the fraction of the heater output that reaches the batch and defaults to 1; heat lost to the tank wall, the surroundings or a lid left open over the heating time is not included unless it is taken into η.",
            "heatingTime gives the average heater power P = Q/(t·η); heaterPower gives the heating time t = Q/(P·η) instead. Give at most one of them.",
        ],
        "contract": contract(),
        "inputs": {
            "mass": quantity("mass", "kg", required=False),
            "volume": quantity("volume", "m³", required=False),
            "density": quantity("density", "kg/m³", required=False),
            "fluid": choice(list(TABLES), required=False),
            "specificHeat": quantity("specificHeat", "J/(kg·K)", required=False),
            "initialTemperature": quantity("temperature", "K", required=False),
            "finalTemperature": quantity("temperature", "K", required=False),
            "temperatureChange": quantity("temperatureDifference", "K", required=False),
            "heatingTime": quantity("time", "s", required=False),
            "heaterPower": quantity("power", "W", required=False),
            "efficiency": quantity("ratio", "1", required=False),
        },
        "outputs": {
            "mass": quantity("mass", "kg"),
            "densityUsed": quantity("density", "kg/m³", required=False),
            "specificHeatUsed": quantity("specificHeat", "J/(kg·K)"),
            "temperatureChange": quantity("temperatureDifference", "K"),
            "heatRequired": quantity("energy", "J"),
            "heatSupplied": quantity("energy", "J", required=False),
            "heaterPower": quantity("power", "W", required=False),
            "heatingTime": quantity("time", "s", required=False),
        },
        "calculate": _batch_heating,
    }
)
