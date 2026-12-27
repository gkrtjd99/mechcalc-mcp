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
        "summary": "일정한 벽온의 원형관에서 지정된 벌크 출구온도에 도달하기 위한 관 길이입니다.",
        "latex": r"L=\frac{\dot m c_p}{h\pi D}\ln\left(\frac{T_w-T_{\mathrm{in}}}{T_w-T_{\mathrm{out}}}\right)",
        "sourceIds": ["SRC-MIT-HEAT-EXCHANGER-01"],
        "assumptions": [
            "단상 정상 유동이며 벽온, 관 내경, 질량유량, 정압비열 및 대류 열전달계수는 일정합니다.",
            "유체의 벌크 입출구 온도는 벽온의 같은 편에 있고, 출구 온도는 입구보다 벽온에 가깝거나 같아야 합니다.",
            "유체가 입구나 출구에서 벽온과 같으면 이 식을 사용하지 않습니다. 실제 물성 변화, 상변화, 축방향 전도 및 열손실은 별도 평가합니다.",
            "입력 h는 해당 유동·형상·열 경계조건에 맞게 이미 결정된 계수입니다. 이 식은 열전달 상관식의 타당성을 확인하지 않습니다.",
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
        "summary": "정상 현열 수지와 사용자가 지정한 여유율로 실제 상태의 냉각 체적유량을 계산합니다.",
        "latex": r"\dot V=SF\frac{P}{\rho c_p\Delta T}",
        "sourceIds": ["SRC-DOE-SENSIBLE-COOLING-01"],
        "assumptions": [
            "정상 단상 현열 수지이며 밀도와 정압비열은 실제 운전 조건과 온도 범위에 적합한 평균값입니다.",
            "온도상승은 냉각 유체의 출구온도에서 입구온도를 뺀 값입니다. 0보다 커야 하며 절대온도가 아닌 온도차입니다.",
            "여유율은 사용자가 선택한 무차원 값으로 1 이상입니다. 1은 여유를 더하지 않은 기본 현열 수지입니다.",
            "잠열, 누출, 미입력 열원 및 축일·전기일은 따로 고려해야 합니다. 이 계산은 설비의 안전 승인이나 최소 환기량 판정이 아닙니다.",
            "결과는 실제 상태의 m³/s입니다. m³/h로 표시할 때는 3600을 곱합니다. 기준 상태나 표준 체적유량이 아닙니다.",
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
