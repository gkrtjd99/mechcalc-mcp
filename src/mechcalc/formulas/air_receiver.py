"""Compressed-air receiver: the minimum volume for a compressor, the volume that carries a
demand through a pressure band, and the pump-up and supply times (Hicks, Handbook of
Mechanical Engineering Calculations, section 9)."""

from __future__ import annotations

from typing import Any

from .. import numeric as num
from ..verification_air_receiver import RECORDS
from .design_common import contract, optional_quantity, out, quantity, read, result, shown, step
from .helpers import qv, register_formula

STANDARD_ATMOSPHERE = 101325.0  # Pa(a)


def _source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _absolute(inputs: dict[str, Any], name: str, atmosphere: float) -> float:
    """A pressure given gauge or absolute, as absolute."""
    value = qv(inputs, name, "pressure")
    reference = inputs[name].get("pressureReference")
    if reference == "gauge":
        value += atmosphere
    elif reference != "absolute":
        raise num.InputRangeError(
            f"{name} needs its reference: write '7 bar(g)' for gauge or '8 bar(a)' for absolute."
        )
    if value <= 0:
        raise num.InputRangeError(f"{name} must be above absolute zero pressure.")
    return value


def _capacity(inputs: dict[str, Any]) -> tuple[float, float, str] | None:
    """(capacity for the minimum volume, free-air delivery for pump-up, note) or None."""
    free = inputs.get("compressorFreeAirDelivery") is not None
    displacement = inputs.get("compressorDisplacement") is not None
    if free and displacement:
        raise num.InputRangeError(
            "Give compressorFreeAirDelivery or compressorDisplacement with volumetricEfficiency, not both."
        )
    if free:
        if inputs.get("volumetricEfficiency") is not None:
            raise num.InputRangeError(
                "volumetricEfficiency goes with compressorDisplacement; a free-air delivery already includes it."
            )
        value = read(inputs, "compressorFreeAirDelivery", "flow")
        return value, value, "D (free air)"
    if displacement:
        value = read(inputs, "compressorDisplacement", "flow")
        if inputs.get("volumetricEfficiency") is None:
            raise num.InputRangeError(
                "compressorDisplacement needs volumetricEfficiency for the air it delivers."
            )
        efficiency = read(inputs, "volumetricEfficiency", "ratio")
        if efficiency > 1:
            raise num.InputRangeError("volumetricEfficiency must be above 0 and at most 1.")
        return value, value * efficiency, "d·e (displacement × volumetric efficiency)"
    if inputs.get("volumetricEfficiency") is not None:
        raise num.InputRangeError("volumetricEfficiency goes with compressorDisplacement.")
    return None


def _receiver(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    atmosphere = qv(inputs, "atmosphericPressure", "pressure")
    if atmosphere <= 0:
        raise num.InputRangeError("atmosphericPressure must be above 0 (absolute).")
    capacity = _capacity(inputs)
    has_band = [inputs.get(n) is not None for n in ("upperPressure", "lowerPressure")]
    if has_band[0] != has_band[1]:
        raise num.InputRangeError("Give upperPressure and lowerPressure together.")
    band = None
    if has_band[0]:
        upper = _absolute(inputs, "upperPressure", atmosphere)
        lower = _absolute(inputs, "lowerPressure", atmosphere)
        if upper <= lower:
            raise num.InputRangeError("upperPressure must be above lowerPressure.")
        band = upper - lower
    volume = None if inputs.get("receiverVolume") is None else read(inputs, "receiverVolume", "volume")  # fmt: skip
    demand = None if inputs.get("airDemand") is None else read(inputs, "airDemand", "flow")
    duration = None if inputs.get("supplyDuration") is None else read(inputs, "supplyDuration", "time")  # fmt: skip

    outputs: dict[str, Any] = {}
    steps: list[dict[str, Any]] = []
    parts: list[str] = []
    if inputs.get("compressorDischargePressure") is not None:
        if capacity is None:
            raise num.InputRangeError(
                "The minimum volume needs compressorFreeAirDelivery or compressorDisplacement."
            )
        discharge = _absolute(inputs, "compressorDischargePressure", atmosphere)
        minimum = capacity[0] * 60 * atmosphere / discharge
        outputs["minimumReceiverVolume"] = out("volume", minimum, "m³")
        steps.append(step("minimumReceiverVolume", "V_min = D·(1 min)·p_i/p_d", "volume", minimum, "m³"))  # fmt: skip
        parts.append(f"V_min = {shown('volume', minimum, 'm³')}")
    if band is not None and volume is not None and capacity is not None:
        pump_up = volume * band / (atmosphere * capacity[1])
        outputs["pumpUpTime"] = out("time", pump_up, "min")
        steps.append(step("pumpUpTime", f"t = V·Δp/(p_a·{capacity[2].split(' ')[0]})", "time", pump_up, "min"))  # fmt: skip
        parts.append(f"pump-up {shown('time', pump_up, 'min')}")
    if band is not None and volume is not None and demand is not None:
        supply = volume * band / (atmosphere * demand)
        outputs["supplyTime"] = out("time", supply, "min")
        steps.append(step("supplyTime", "t_s = V·Δp/(p_a·c)", "time", supply, "min"))
        parts.append(f"supply {shown('time', supply, 'min')}")
    if duration is not None:
        if band is None or demand is None:
            raise num.InputRangeError(
                "supplyDuration needs upperPressure, lowerPressure and airDemand for the required volume."
            )
        required = duration * demand * atmosphere / band
        outputs["requiredReceiverVolume"] = out("volume", required, "m³")
        steps.append(step("requiredReceiverVolume", "V = t_s·c·p_a/Δp", "volume", required, "m³"))
        parts.append(f"V for {shown('time', duration, 'min')} = {shown('volume', required, 'm³')}")
    if not outputs:
        raise num.InputRangeError(
            "Nothing to calculate: give compressorDischargePressure with the compressor capacity "
            "(minimum volume); receiverVolume with upperPressure, lowerPressure and the capacity "
            "(pump-up time) or airDemand (supply time); or supplyDuration with the band and "
            "airDemand (required volume)."
        )
    return result(outputs, steps, "; ".join(parts))


def _pressure(reference: str, *, required: bool = False) -> dict[str, Any]:
    return {**quantity("pressure", "Pa", required=required), "pressureReference": reference}


register_formula(
    {
        "id": "pneumatic.receiver-sizing.v1",
        "keywords": [
            "에어탱크",
            "공기탱크",
            "리시버 탱크",
            "압축공기 탱크",
            "탱크 용량",
            "충전 시간",
            "공급 시간",
            "컴프레서",
            "압축기",
            "air receiver",
            "receiver tank",
            "air tank",
            "compressed air",
            "pump-up time",
            "fill time",
            "supply time",
            "compressor",
        ],
        "title": "압축공기 리시버 탱크 용량, 충전 시간, 공급 시간",
        "titleEn": "Compressed-air receiver volume, pump-up time and supply time",
        "domain": "공압",
        "summary": "Compressed-air receiver sizing with free air at atmospheric pressure: the minimum receiver volume for a compressor, V = D·(1 min)·p_i/p_d (one minute of delivery compressed to the discharge pressure); the pump-up time through a pressure band, t = V·Δp/(p_a·D); the time the receiver alone supplies an air demand c through the band, t_s = V·Δp/(p_a·c); and the volume that supplies the demand for a given time, V = t_s·c·p_a/Δp.",
        "latex": r"V_\mathrm{min}=\frac{D\,(1\,\mathrm{min})\,p_i}{p_d},\quad t=\frac{V\,(p_\mathrm{upper}-p_\mathrm{lower})}{p_a\,D\,e},\quad t_s=\frac{V\,(p_\mathrm{upper}-p_\mathrm{lower})}{p_a\,c}",
        "sourceIds": _source_ids("pneumatic.receiver-sizing.v1"),
        "assumptions": [
            "Isothermal filling and emptying, no leakage; free air (the compressor delivery and the demand) is air at atmosphericPressure, which is also the compressor intake pressure. atmosphericPressure defaults to the standard atmosphere, 101.325 kPa(a).",
            "Give the compressor as compressorFreeAirDelivery, or compressorDisplacement with volumetricEfficiency (first-stage displacement for a multistage compressor). The minimum-volume rule uses the given capacity as the handbook does: the free-air delivery, or the displacement itself.",
            "upperPressure and lowerPressure are the receiver pressure band, gauge ('8 bar(g)') or absolute ('9 bar(a)'), for example the cut-out and cut-in pressures of the pressure switch, or the minimum pressure the tool needs. The pump-up time runs from lower to upper with no air drawn; the supply time runs from upper to lower with the compressor stopped.",
            "compressorDischargePressure (gauge or absolute) is needed only for the minimum volume. airDemand is the free-air consumption of the tools or machines; supplyDuration gives the receiver volume that carries that demand through the band.",
            "The minimum-volume rule is the handbook's rule of thumb; a larger receiver is usual for reserve and for fewer compressor starts.",
        ],
        "contract": contract(),
        "inputs": {
            "atmosphericPressure": {
                **optional_quantity("pressure", "Pa", STANDARD_ATMOSPHERE),
                "pressureReference": "absolute",
            },
            "compressorFreeAirDelivery": quantity("flow", "m³/s", required=False),
            "compressorDisplacement": quantity("flow", "m³/s", required=False),
            "volumetricEfficiency": quantity("ratio", "1", required=False),
            "compressorDischargePressure": _pressure("absolute"),
            "receiverVolume": quantity("volume", "m³", required=False),
            "upperPressure": _pressure("gauge"),
            "lowerPressure": _pressure("gauge"),
            "airDemand": quantity("flow", "m³/s", required=False),
            "supplyDuration": quantity("time", "s", required=False),
        },
        "outputs": {
            "minimumReceiverVolume": quantity("volume", "m³", required=False),
            "pumpUpTime": quantity("time", "s", required=False),
            "supplyTime": quantity("time", "s", required=False),
            "requiredReceiverVolume": quantity("volume", "m³", required=False),
        },
        "calculate": _receiver,
    }
)
