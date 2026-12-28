"""Electrical and lighting formulas (port of ``formulas/electrical.js``)."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..registry import register_formula
from .helpers import ceil_count, positive, q, qv

CONTRACT_SCHEMA_VERSION = "fa.calc.graph-port-contract.v1"
_s = num.number_text


def quantity_descriptor(kind: str, unit: str) -> dict[str, Any]:
    return {
        "type": "quantity",
        "kind": kind,
        "unit": unit,
        "pressureReference": None,
        "required": True,
        "nullable": False,
        "when": None,
        "default": None,
        "allowedValues": None,
        "numericDomain": "finite",
        "shape": None,
        "items": None,
    }


def fraction(value: float, name: str) -> float:
    positive(value, name)
    if value > 1:
        raise num.InputRangeError(f"{name} 값은 1을 초과할 수 없습니다.")
    return value


def finite_positive(value: float, name: str) -> float:
    if not num.is_finite(value) or value <= 0:
        raise num.InputRangeError(f"{name} 결과는 유한한 양수여야 합니다.")
    return value


# --- electrical.three-phase-motor-load.v1 ------------------------------------------------


def _three_phase_motor_load(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    shaft = positive(qv(inputs, "shaftPower", "power"), "shaftPower")
    efficiency = fraction(qv(inputs, "efficiency", "ratio"), "efficiency")
    power_factor = fraction(qv(inputs, "powerFactor", "ratio"), "powerFactor")
    voltage = positive(qv(inputs, "lineVoltage", "voltage"), "lineVoltage")
    input_power = finite_positive(shaft / efficiency, "inputPower")
    apparent_power = finite_positive(input_power / power_factor, "apparentPower")
    line_current = finite_positive((apparent_power / voltage) / math.sqrt(3), "lineCurrent")
    return {
        "outputs": {
            "inputPower": q("power", input_power, "kW"),
            "apparentPower": q("apparentPower", apparent_power, "kVA"),
            "lineCurrent": q("current", line_current, "A"),
        },
        "calculation": {
            "numericExpression": (
                f"P_in = {_s(shaft)} / {_s(efficiency)} = {_s(input_power)} W; "
                f"S = {_s(input_power)} / {_s(power_factor)} = {_s(apparent_power)} VA; "
                f"I = {_s(apparent_power)} / (sqrt(3) × {_s(voltage)}) = {_s(line_current)} A"
            ),
            "steps": [
                {
                    "label": "motor electrical input power",
                    "expression": "P_in = P_shaft / efficiency",
                    "value": input_power,
                    "unit": "W",
                },  # noqa: E501
                {
                    "label": "motor apparent power",
                    "expression": "S = P_in / power factor",
                    "value": apparent_power,
                    "unit": "VA",
                },  # noqa: E501
                {
                    "label": "three-phase line current",
                    "expression": "I = S / (sqrt(3) × V_LL)",
                    "value": line_current,
                    "unit": "A",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "electrical.three-phase-motor-load.v1",
        "title": "3상 모터 부하 전력과 선전류",
        "titleEn": "Three-phase motor load power and line current",
        "domain": "전기",
        "summary": "주어진 실제 축 출력, 운전 효율, 실제 역률과 선간 RMS 전압으로 모터 단자의 정상상태 입력 전력·피상전력·선전류를 계산합니다.",  # noqa: E501
        "latex": r"P_{\mathrm{in}}=P_{\mathrm{shaft}}/\eta,\quad S=P_{\mathrm{in}}/PF,\quad I=S/(\sqrt{3}V_{\mathrm{LL}})",
        "sourceIds": ["SRC-ELECTRICAL-01"],
        "assumptions": [
            "평형 3상 정상상태이며 선간 전압은 RMS이고 역률은 해당 운전점의 실제 역률입니다.",
            "축 출력, 효율 및 역률은 같은 운전점의 실측값 또는 타당한 추정값이어야 합니다.",
            "결과는 모터 단자의 전기 입력이며 인버터·변압기·배선 손실과 기동전류를 포함하지 않습니다.",
            "계산값은 보호기기, 케이블 또는 변압기 정격의 최종 선정이 아닙니다.",
        ],
        "contract": {
            "schemaVersion": CONTRACT_SCHEMA_VERSION,
            "status": "complete",
            "inputGroups": [],
        },
        "inputs": {
            "shaftPower": quantity_descriptor("power", "W"),
            "efficiency": quantity_descriptor("ratio", "1"),
            "powerFactor": quantity_descriptor("ratio", "1"),
            "lineVoltage": quantity_descriptor("voltage", "V"),
        },
        "outputs": {
            "inputPower": quantity_descriptor("power", "W"),
            "apparentPower": quantity_descriptor("apparentPower", "VA"),
            "lineCurrent": quantity_descriptor("current", "A"),
        },
        "calculate": _three_phase_motor_load,
    }
)


# --- lighting.lumen-method-count.v1 ------------------------------------------------------


def _lumen_method_count(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    area = positive(qv(inputs, "area", "area"), "area")
    target = positive(qv(inputs, "targetIlluminance", "illuminance"), "targetIlluminance")
    flux = positive(qv(inputs, "luminaireFlux", "luminousFlux"), "luminaireFlux")
    utilization = positive(qv(inputs, "utilizationFactor", "ratio"), "utilizationFactor")
    maintenance = fraction(qv(inputs, "maintenanceFactor", "ratio"), "maintenanceFactor")
    luminaire_power = positive(qv(inputs, "luminairePower", "power"), "luminairePower")
    delivered_flux = finite_positive((flux * utilization) * maintenance, "deliveredFlux")
    unrounded_count = finite_positive((target / delivered_flux) * area, "unroundedCount")
    count = float(ceil_count(unrounded_count))
    if not num.is_safe_integer(count) or count < 1:
        raise num.InputRangeError("등기구 수가 안전한 정수 범위를 벗어났습니다.")
    power = finite_positive(count * luminaire_power, "connectedPower")
    achieved = finite_positive((delivered_flux / area) * count, "maintainedIlluminance")
    return {
        "outputs": {
            "luminaireCount": q("count", count, "1"),
            "connectedPower": q("power", power, "kW"),
            "maintainedIlluminance": q("illuminance", achieved, "lx"),
        },
        "calculation": {
            "numericExpression": (
                f"N = ceil(({_s(target)} × {_s(area)}) / ({_s(flux)} × {_s(utilization)} × {_s(maintenance)}))"
                f" = {_s(count)}; P = {_s(count)} × {_s(luminaire_power)} = {_s(power)} W"
            ),
            "steps": [
                {
                    "label": "maintained work-plane flux per luminaire",
                    "expression": "Φ_delivered = Φ_luminaire × UF × MF",
                    "value": delivered_flux,
                    "unit": "lm",
                },  # noqa: E501
                {
                    "label": "unrounded luminaire count",
                    "expression": "N_raw = E_target × A / Φ_delivered",
                    "value": unrounded_count,
                    "unit": "1",
                },  # noqa: E501
                {
                    "label": "minimum whole luminaire count",
                    "expression": "N = ceil(N_raw)",
                    "value": count,
                    "unit": "1",
                },  # noqa: E501
                {
                    "label": "connected lighting power",
                    "expression": "P = N × P_luminaire",
                    "value": power,
                    "unit": "W",
                },  # noqa: E501
                {
                    "label": "estimated maintained average illuminance",
                    "expression": "E = N × Φ_delivered / A",
                    "value": achieved,
                    "unit": "lx",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "lighting.lumen-method-count.v1",
        "title": "광속법 조명 기구 수와 소비 전력",
        "titleEn": "Luminaire count and power consumption by the lumen method",
        "domain": "조명",
        "summary": "면적, 목표 평균 유지조도, 등기구 광속, 이용률과 유지율로 최소 정수 기구 수 및 연결 전력을 계산합니다.",
        "latex": r"N=\left\lceil\frac{E_{\mathrm{target}}A}{\Phi_{\mathrm{luminaire}}UF\,MF}\right\rceil,\quad P=N P_{\mathrm{luminaire}}",
        "sourceIds": ["SRC-LIGHTING-01", "SRC-LIGHTING-02"],
        "assumptions": [
            "목표는 작업면의 평균 유지조도이며 등기구가 균일하게 배치되고 같은 광도 특성을 갖는 광속법의 예비 추정입니다.",
            "광속은 램프가 아닌 등기구 전체에서 방출되는 초기 광속이며 이용률은 이 등기구 광속에 대한 room utilization factor입니다. 램프 기준 CU를 그대로 혼용하지 않습니다.",  # noqa: E501
            "이용률은 선택한 기구와 공간의 반사·배치 조건에 맞는 광도 자료에서 가져옵니다. 반사 조건에 따라 1을 넘는 이용률도 일률적으로 배제하지 않습니다.",  # noqa: E501
            "유지율은 선택된 광속의 초기 값에 적용되며 이미 감가된 유지 광속을 넣을 경우 감가를 중복해서는 안 됩니다.",
            "기구당 전력은 드라이버를 포함한 해당 운전 조건의 입력 전력입니다. 조광이나 배선·제어 손실은 별도로 반영해야 합니다.",  # noqa: E501
            "균제도, 눈부심, 배광, 비상조명, 자연광·국부조명 및 배선·제어 손실은 평가하지 않습니다.",
        ],
        "contract": {
            "schemaVersion": CONTRACT_SCHEMA_VERSION,
            "status": "complete",
            "inputGroups": [],
        },
        "inputs": {
            "area": quantity_descriptor("area", "m²"),
            "targetIlluminance": quantity_descriptor("illuminance", "lx"),
            "luminaireFlux": quantity_descriptor("luminousFlux", "lm"),
            "utilizationFactor": quantity_descriptor("ratio", "1"),
            "maintenanceFactor": quantity_descriptor("ratio", "1"),
            "luminairePower": quantity_descriptor("power", "W"),
        },
        "outputs": {
            "luminaireCount": quantity_descriptor("count", "1"),
            "connectedPower": quantity_descriptor("power", "W"),
            "maintainedIlluminance": quantity_descriptor("illuminance", "lx"),
        },
        "calculate": _lumen_method_count,
    }
)
