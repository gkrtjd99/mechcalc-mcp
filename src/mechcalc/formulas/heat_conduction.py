"""Steady heat conduction through walls: plane, composite (layers in series, with films) and
cylindrical walls, the overall Q = U·A·ΔT and the log-mean temperature difference that sizes a
heat exchanger (Hicks, Handbook of Mechanical Engineering Calculations, sections 11 and 16)."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value
from ..verification_heat_conduction import RECORDS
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
    text_output,
)
from .helpers import register_formula

MAX_LAYERS = 4


def _source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _resistance_step(label: str, expression: str, value: float) -> dict[str, Any]:
    # No thermal-resistance unit kind exists; the value is shown in K/W in the trace only.
    return {"label": label, "expression": expression, "value": value, "unit": "K/W"}


# --- fluid.wall-conduction.v1 ------------------------------------------------------------


def _layers(inputs: dict[str, Any]) -> list[tuple[float, float]]:
    layers = []
    for n in range(1, MAX_LAYERS + 1):
        t_name, k_name = f"layer{n}Thickness", f"layer{n}Conductivity"
        given = [inputs.get(t_name) is not None, inputs.get(k_name) is not None]
        if given == [False, False]:
            break
        if given != [True, True]:
            raise num.InputRangeError(f"Give {t_name} and {k_name} together.")
        layers.append((read(inputs, t_name, "length"), read(inputs, k_name, "thermalConductivity")))
    if not layers:
        raise num.InputRangeError("Give layer1Thickness and layer1Conductivity.")
    for n in range(len(layers) + 1, MAX_LAYERS + 1):
        if any(inputs.get(f"layer{n}{p}") is not None for p in ("Thickness", "Conductivity")):
            raise num.InputRangeError(
                f"Layers are numbered from 1 without gaps: give layer{len(layers) + 1} before layer{n}."
            )
    return layers


def _wall_conduction(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    geometry = read_choice(inputs, "geometry", ["plane", "cylinder"])
    layers = _layers(inputs)
    inside = read(inputs, "insideTemperature", "temperature")
    outside = read(inputs, "outsideTemperature", "temperature")
    if inside == outside:
        raise num.InputRangeError("insideTemperature and outsideTemperature must differ.")
    h_in = None if inputs.get("insideFilmCoefficient") is None else read(inputs, "insideFilmCoefficient", "heatTransferCoefficient")  # fmt: skip
    h_out = None if inputs.get("outsideFilmCoefficient") is None else read(inputs, "outsideFilmCoefficient", "heatTransferCoefficient")  # fmt: skip

    outputs: dict[str, Any] = {}
    steps: list[dict[str, Any]] = []
    resistances: list[float] = []  # in order from the inside fluid to the outside fluid
    if geometry == "plane":
        if inputs.get("innerDiameter") is not None or inputs.get("length") is not None:
            raise num.InputRangeError("innerDiameter and length are for geometry 'cylinder'.")
        if inputs.get("area") is None:
            raise num.InputRangeError("A plane wall needs area (the wall face area).")
        area = read(inputs, "area", "area")
        inner_area = outer_area = area
        if h_in is not None:
            resistances.append(1 / (h_in * area))
            steps.append(_resistance_step("insideFilmResistance", "1/(h_i·A)", resistances[-1]))
        for n, (t, k) in enumerate(layers, 1):
            resistances.append(t / (k * area))
            steps.append(_resistance_step(f"layer{n}Resistance", "t/(k·A)", resistances[-1]))
    else:
        if inputs.get("area") is not None:
            raise num.InputRangeError(
                "area is for geometry 'plane'; a cylinder takes innerDiameter and length."
            )
        if inputs.get("innerDiameter") is None or inputs.get("length") is None:
            raise num.InputRangeError("A cylindrical wall needs innerDiameter and length.")
        diameter = read(inputs, "innerDiameter", "length")
        length = read(inputs, "length", "length")
        radius = diameter / 2
        inner_area = 2 * math.pi * radius * length
        if h_in is not None:
            resistances.append(1 / (h_in * inner_area))
            steps.append(_resistance_step("insideFilmResistance", "1/(h_i·π·D_i·L)", resistances[-1]))  # fmt: skip
        for n, (t, k) in enumerate(layers, 1):
            outer = radius + t
            resistances.append(math.log(outer / radius) / (2 * math.pi * k * length))
            steps.append(_resistance_step(f"layer{n}Resistance", "ln(r_o/r_i)/(2π·k·L)", resistances[-1]))  # fmt: skip
            radius = outer
        outer_area = 2 * math.pi * radius * length
        outputs["outerDiameter"] = out("length", 2 * radius, "mm")
        steps.append(step("outerDiameter", "D_i + 2·Σt", "length", 2 * radius, "mm"))
    if h_out is not None:
        resistances.append(1 / (h_out * outer_area))
        expression = "1/(h_o·A)" if geometry == "plane" else "1/(h_o·π·D_o·L)"
        steps.append(_resistance_step("outsideFilmResistance", expression, resistances[-1]))

    total = sum(resistances)
    steps.append(_resistance_step("totalResistance", "ΣR", total))
    flow = (inside - outside) / total
    u_value = 1 / (total * outer_area)
    outputs["heatFlow"] = out("power", abs(flow), "W")
    outputs["heatFlowDirection"] = text_value("inside to outside" if flow > 0 else "outside to inside")  # fmt: skip
    outputs["overallHeatTransferCoefficient"] = out("heatTransferCoefficient", u_value, "W/(m²·K)")
    steps.append(step("heatFlow", "Q = (T_in - T_out)/ΣR", "power", abs(flow), "W"))
    expression_u = "U = 1/(ΣR·A)" if geometry == "plane" else "U_o = 1/(ΣR·π·D_o·L)"
    steps.append(step("overallHeatTransferCoefficient", expression_u, "heatTransferCoefficient", u_value, "W/(m²·K)"))  # fmt: skip

    # Temperatures at each surface, walking from the inside fluid through the resistances.
    temperature = inside
    index = 0
    if h_in is not None:
        temperature -= flow * resistances[index]
        index += 1
        outputs["insideSurfaceTemperature"] = out("temperature", temperature, "°C")
        steps.append(step("insideSurfaceTemperature", "T_in - Q·R_film,i", "temperature", temperature, "°C"))  # fmt: skip
    for n in range(1, len(layers)):
        temperature -= flow * resistances[index]
        index += 1
        name = f"interface{n}Temperature"
        outputs[name] = out("temperature", temperature, "°C")
        steps.append(step(name, f"between layers {n} and {n + 1}", "temperature", temperature, "°C"))  # fmt: skip
    if h_out is not None:
        temperature -= flow * resistances[index]
        outputs["outsideSurfaceTemperature"] = out("temperature", temperature, "°C")
        steps.append(step("outsideSurfaceTemperature", "T_out + Q·R_film,o", "temperature", temperature, "°C"))  # fmt: skip

    trace = (
        f"ΣR = {total:.6g} K/W; Q = ({shown('temperature', inside, '°C')} - "
        f"{shown('temperature', outside, '°C')})/ΣR = {shown('power', abs(flow), 'W')}"
    )
    return result(outputs, steps, trace)


_LAYER_INPUTS: dict[str, Any] = {}
for _n in range(1, MAX_LAYERS + 1):
    _LAYER_INPUTS[f"layer{_n}Thickness"] = quantity("length", "m", required=_n == 1)
    _LAYER_INPUTS[f"layer{_n}Conductivity"] = quantity(
        "thermalConductivity", "W/(m·K)", required=_n == 1
    )
del _n

register_formula(
    {
        "id": "fluid.wall-conduction.v1",
        "keywords": [
            "열전도",
            "전도",
            "벽체 열손실",
            "단열",
            "단열재",
            "보온",
            "복합벽",
            "다층벽",
            "열저항",
            "열관류율",
            "배관 보온",
            "계면 온도",
            "표면 온도",
            "conduction",
            "heat loss",
            "insulation",
            "composite wall",
            "thermal resistance",
            "pipe insulation",
            "interface temperature",
            "kAΔT/t",
        ],
        "title": "평판·복합벽·원통벽 열전도 (Q = ΔT/ΣR)",
        "titleEn": "Steady conduction through a plane, composite or cylindrical wall",
        "domain": "유체",
        "summary": "Steady heat flow through a wall of up to four layers in series, with an optional film coefficient on each side: Q = ΔT/ΣR with t/(k·A) for a plane layer, ln(r_o/r_i)/(2π·k·L) for a cylindrical layer and 1/(h·A) for a film. Gives the heat flow, the overall coefficient U = 1/(ΣR·A) (on the outer surface of a cylinder) and the temperature at each surface and interface; a single plane layer without films is Q = k·A·ΔT/t.",
        "latex": r"Q=\frac{T_\mathrm{in}-T_\mathrm{out}}{\frac{1}{h_iA_i}+\sum R_j+\frac{1}{h_oA_o}},\quad R_\mathrm{plane}=\frac{t}{kA},\quad R_\mathrm{cyl}=\frac{\ln(r_o/r_i)}{2\pi kL}",
        "sourceIds": _source_ids("fluid.wall-conduction.v1"),
        "assumptions": [
            "Steady, one-dimensional conduction with constant conductivity in each layer and no heat generated in the wall.",
            "Layers are numbered from the inside: layer1 touches the inside (for a cylinder, the bore of innerDiameter) and the last layer the outside. Give each layer's thickness and conductivity together, from layer1 up to layer4 without gaps.",
            "insideTemperature and outsideTemperature are the fluid temperatures when the film coefficient of that side is given, otherwise the wall surface temperatures of that side. The heat flow is reported as a magnitude with its direction.",
            "geometry 'plane' needs area, the face area through which the heat flows. geometry 'cylinder' needs innerDiameter and length; the outer diameter grows by twice each layer thickness, and U is referred to the outer surface π·D_o·L.",
            "Contact resistance between layers, fouling and radiation are not included; take them into a film coefficient or an extra thin layer if needed. The total thermal resistance ΣR (K/W) is shown in the calculation steps.",
        ],
        "contract": contract(),
        "inputs": {
            "geometry": choice(["plane", "cylinder"]),
            **_LAYER_INPUTS,
            "insideTemperature": quantity("temperature", "K"),
            "outsideTemperature": quantity("temperature", "K"),
            "insideFilmCoefficient": quantity(
                "heatTransferCoefficient", "W/(m²·K)", required=False
            ),  # fmt: skip
            "outsideFilmCoefficient": quantity(
                "heatTransferCoefficient", "W/(m²·K)", required=False
            ),  # fmt: skip
            "area": quantity("area", "m²", required=False),
            "innerDiameter": quantity("length", "m", required=False),
            "length": quantity("length", "m", required=False),
        },
        "outputs": {
            "heatFlow": quantity("power", "W"),
            "heatFlowDirection": text_output(),
            "overallHeatTransferCoefficient": quantity("heatTransferCoefficient", "W/(m²·K)"),
            "outerDiameter": quantity("length", "m", required=False),
            "insideSurfaceTemperature": quantity("temperature", "K", required=False),
            "interface1Temperature": quantity("temperature", "K", required=False),
            "interface2Temperature": quantity("temperature", "K", required=False),
            "interface3Temperature": quantity("temperature", "K", required=False),
            "outsideSurfaceTemperature": quantity("temperature", "K", required=False),
        },
        "calculate": _wall_conduction,
    }
)


# --- fluid.overall-heat-transfer.v1 -------------------------------------------------------


def _temperature_difference(inputs: dict[str, Any]) -> float:
    pair = [inputs.get(n) is not None for n in ("hotTemperature", "coldTemperature")]
    if inputs.get("temperatureDifference") is not None:
        if any(pair):
            raise num.InputRangeError(
                "Give temperatureDifference, or hotTemperature and coldTemperature, not both."
            )
        return read(inputs, "temperatureDifference", "temperatureDifference")
    if pair != [True, True]:
        raise num.InputRangeError(
            "Give temperatureDifference, or hotTemperature and coldTemperature."
        )
    hot = read(inputs, "hotTemperature", "temperature")
    cold = read(inputs, "coldTemperature", "temperature")
    if hot <= cold:
        raise num.InputRangeError("hotTemperature must be above coldTemperature.")
    return hot - cold


def _overall_heat_transfer(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    u_value = read(inputs, "overallHeatTransferCoefficient", "heatTransferCoefficient")
    area = read(inputs, "area", "area")
    delta = _temperature_difference(inputs)
    flow = u_value * area * delta
    outputs = {
        "temperatureDifferenceUsed": out("temperatureDifference", delta, "K"),
        "heatFlow": out("power", flow, "W"),
    }
    steps = [step("heatFlow", "Q = U·A·ΔT", "power", flow, "W")]
    trace = (
        f"Q = {shown('heatTransferCoefficient', u_value, 'W/(m²·K)')} × {shown('area', area, 'm²')}"
        f" × {shown('temperatureDifference', delta, 'K')} = {shown('power', flow, 'W')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fluid.overall-heat-transfer.v1",
        "keywords": [
            "열관류",
            "열관류율",
            "총괄 열전달계수",
            "열손실",
            "열량",
            "UAΔT",
            "overall heat transfer",
            "U value",
            "heat loss",
            "heat transmission",
            "UA",
        ],
        "title": "총괄 열전달 (Q = U·A·ΔT)",
        "titleEn": "Overall heat transmission Q = U·A·ΔT",
        "domain": "유체",
        "summary": "Heat flow through a surface from its overall heat transfer coefficient, Q = U·A·ΔT, with ΔT given or taken from a hot and a cold temperature.",
        "latex": r"Q=U\,A\,\Delta T",
        "sourceIds": _source_ids("fluid.overall-heat-transfer.v1"),
        "assumptions": [
            "Steady heat flow; U is the overall coefficient of the whole surface, films, layers and fouling included (fluid.wall-conduction.v1 builds it from the layers).",
            "Give temperatureDifference, or hotTemperature and coldTemperature on the two sides. For a heat exchanger whose fluid temperatures change along the surface, use the log-mean difference of fluid.heat-exchanger-lmtd.v1 instead.",
        ],
        "contract": contract(),
        "inputs": {
            "overallHeatTransferCoefficient": quantity("heatTransferCoefficient", "W/(m²·K)"),
            "area": quantity("area", "m²"),
            "temperatureDifference": quantity("temperatureDifference", "K", required=False),
            "hotTemperature": quantity("temperature", "K", required=False),
            "coldTemperature": quantity("temperature", "K", required=False),
        },
        "outputs": {
            "temperatureDifferenceUsed": quantity("temperatureDifference", "K"),
            "heatFlow": quantity("power", "W"),
        },
        "calculate": _overall_heat_transfer,
    }
)


# --- fluid.heat-exchanger-lmtd.v1 ---------------------------------------------------------


def _log_mean(greater: float, lesser: float) -> float:
    if math.isclose(greater, lesser, rel_tol=1e-12):
        return greater
    return (greater - lesser) / math.log(greater / lesser)


def _lmtd(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    arrangement = read_choice(inputs, "flowArrangement", ["counterflow", "parallel-flow"])
    hot_in = read(inputs, "hotInletTemperature", "temperature")
    hot_out = read(inputs, "hotOutletTemperature", "temperature")
    cold_in = read(inputs, "coldInletTemperature", "temperature")
    cold_out = read(inputs, "coldOutletTemperature", "temperature")
    if hot_out > hot_in or cold_out < cold_in:
        raise num.InputRangeError(
            "The hot fluid must cool (outlet at or below inlet) and the cold fluid warm (outlet at or above inlet)."
        )
    if hot_in == hot_out and cold_in == cold_out:
        raise num.InputRangeError("At least one fluid must change temperature.")
    if arrangement == "counterflow":
        ends = (hot_in - cold_out, hot_out - cold_in)
    else:
        ends = (hot_in - cold_in, hot_out - cold_out)
    if min(ends) <= 0:
        raise num.InputRangeError(
            "Both terminal temperature differences must be above 0: the temperatures cross for "
            f"{arrangement} (in parallel flow the cold outlet must stay below the hot outlet)."
        )
    greater, lesser = max(ends), min(ends)
    lmtd = _log_mean(greater, lesser)
    outputs: dict[str, Any] = {
        "greaterTerminalDifference": out("temperatureDifference", greater, "K"),
        "lesserTerminalDifference": out("temperatureDifference", lesser, "K"),
        "logMeanTemperatureDifference": out("temperatureDifference", lmtd, "K"),
    }
    steps = [step("logMeanTemperatureDifference", "LMTD = (G - L)/ln(G/L)", "temperatureDifference", lmtd, "K")]  # fmt: skip
    if cold_out > cold_in:
        p_value = (cold_out - cold_in) / (hot_in - cold_in)
        r_value = (hot_in - hot_out) / (cold_out - cold_in)
        outputs["effectivenessParameterP"] = out("ratio", p_value, "1")
        outputs["capacityRatioR"] = out("ratio", r_value, "1")
        steps += [
            step("effectivenessParameterP", "P = (t2 - t1)/(T1 - t1)", "ratio", p_value, "1"),
            step("capacityRatioR", "R = (T1 - T2)/(t2 - t1)", "ratio", r_value, "1"),
        ]
    factor = 1.0
    if inputs.get("correctionFactor") is not None:
        factor = read(inputs, "correctionFactor", "ratio")
        if factor > 1:
            raise num.InputRangeError("correctionFactor F must be above 0 and at most 1.")
        outputs["correctedMeanTemperatureDifference"] = out("temperatureDifference", factor * lmtd, "K")  # fmt: skip
        steps.append(step("correctedMeanTemperatureDifference", "F·LMTD", "temperatureDifference", factor * lmtd, "K"))  # fmt: skip
    trace = (
        f"LMTD = ({shown('temperatureDifference', greater, 'K')} - "
        f"{shown('temperatureDifference', lesser, 'K')})/ln(G/L) = "
        f"{shown('temperatureDifference', lmtd, 'K')}"
    )

    has_u = inputs.get("overallHeatTransferCoefficient") is not None
    has_duty = inputs.get("heatDuty") is not None
    has_area = inputs.get("heatTransferArea") is not None
    if has_duty and has_area:
        raise num.InputRangeError(
            "Give heatDuty (for the area) or heatTransferArea (for the duty), not both."
        )
    if (has_duty or has_area) and not has_u:
        raise num.InputRangeError(
            "The area or duty needs overallHeatTransferCoefficient U as well."
        )
    if has_u and not (has_duty or has_area):
        raise num.InputRangeError(
            "overallHeatTransferCoefficient goes with heatDuty (for the area) or heatTransferArea (for the duty)."
        )
    if has_u:
        u_value = read(inputs, "overallHeatTransferCoefficient", "heatTransferCoefficient")
        mean = factor * lmtd
        if has_duty:
            duty = read(inputs, "heatDuty", "power")
            area = duty / (u_value * mean)
            outputs["requiredHeatTransferArea"] = out("area", area, "m²")
            steps.append(step("requiredHeatTransferArea", "A = Q/(U·F·LMTD)", "area", area, "m²"))
            trace += f"; A = {shown('power', duty, 'kW')}/(U·F·LMTD) = {shown('area', area, 'm²')}"
        else:
            area = read(inputs, "heatTransferArea", "area")
            duty = u_value * area * mean
            outputs["heatDutyFromArea"] = out("power", duty, "W")
            steps.append(step("heatDutyFromArea", "Q = U·A·F·LMTD", "power", duty, "kW"))
            trace += f"; Q = U·A·F·LMTD = {shown('power', duty, 'kW')}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fluid.heat-exchanger-lmtd.v1",
        "keywords": [
            "대수평균온도차",
            "LMTD",
            "열교환기",
            "열교환기 면적",
            "전열면적",
            "대향류",
            "병류",
            "평행류",
            "보정계수",
            "heat exchanger",
            "log mean temperature difference",
            "counterflow",
            "parallel flow",
            "heat transfer area",
            "exchanger sizing",
            "correction factor",
        ],
        "title": "대수평균온도차와 열교환기 전열면적 (A = Q/(U·F·LMTD))",
        "titleEn": "Log-mean temperature difference and heat exchanger area",
        "domain": "유체",
        "summary": "Log-mean temperature difference LMTD = (G - L)/ln(G/L) of the greater and lesser terminal temperature differences of a counterflow or parallel-flow heat exchanger, with the P and R parameters used to read a multipass correction factor F; with the overall coefficient U, the area for a heat duty, A = Q/(U·F·LMTD), or the duty of a given area.",
        "latex": r"\mathrm{LMTD}=\frac{G-L}{\ln(G/L)},\quad A=\frac{Q}{U\,F\,\mathrm{LMTD}},\quad P=\frac{t_2-t_1}{T_1-t_1},\quad R=\frac{T_1-T_2}{t_2-t_1}",
        "sourceIds": _source_ids("fluid.heat-exchanger-lmtd.v1"),
        "assumptions": [
            "Steady flow, constant U and constant specific heats, no heat lost to the surroundings. A condensing or boiling fluid at constant temperature is given with equal inlet and outlet temperatures.",
            "flowArrangement 'counterflow' takes the terminal differences across opposite ends (T_hot,in - t_cold,out and T_hot,out - t_cold,in), 'parallel-flow' across the same end (T_hot,in - t_cold,in and T_hot,out - t_cold,out). Both must be above 0.",
            "correctionFactor F (0 to 1) is for multipass shell-and-tube or crossflow exchangers, read from a chart with P and R; without it F = 1, which is exact only for single-pass counterflow or parallel flow.",
            "With overallHeatTransferCoefficient give heatDuty for the required area, or heatTransferArea for the duty it transfers. The duty itself is w·c·Δt of either stream (fluid.sensible-heat-to-fluid.v1).",
        ],
        "contract": contract(),
        "inputs": {
            "flowArrangement": choice(["counterflow", "parallel-flow"]),
            "hotInletTemperature": quantity("temperature", "K"),
            "hotOutletTemperature": quantity("temperature", "K"),
            "coldInletTemperature": quantity("temperature", "K"),
            "coldOutletTemperature": quantity("temperature", "K"),
            "correctionFactor": quantity("ratio", "1", required=False),
            "overallHeatTransferCoefficient": quantity(
                "heatTransferCoefficient", "W/(m²·K)", required=False
            ),  # fmt: skip
            "heatDuty": quantity("power", "W", required=False),
            "heatTransferArea": quantity("area", "m²", required=False),
        },
        "outputs": {
            "greaterTerminalDifference": quantity("temperatureDifference", "K"),
            "lesserTerminalDifference": quantity("temperatureDifference", "K"),
            "logMeanTemperatureDifference": quantity("temperatureDifference", "K"),
            "effectivenessParameterP": quantity("ratio", "1", required=False),
            "capacityRatioR": quantity("ratio", "1", required=False),
            "correctedMeanTemperatureDifference": quantity(
                "temperatureDifference", "K", required=False
            ),  # fmt: skip
            "requiredHeatTransferArea": quantity("area", "m²", required=False),
            "heatDutyFromArea": quantity("power", "W", required=False),
        },
        "calculate": _lmtd,
    }
)
