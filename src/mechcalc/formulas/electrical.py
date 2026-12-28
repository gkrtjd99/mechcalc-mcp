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
        "summary": "Calculates the steady-state input power, apparent power and line current at the motor terminals from the given actual shaft output, operating efficiency, actual power factor and line-to-line RMS voltage.",  # noqa: E501
        "latex": r"P_{\mathrm{in}}=P_{\mathrm{shaft}}/\eta,\quad S=P_{\mathrm{in}}/PF,\quad I=S/(\sqrt{3}V_{\mathrm{LL}})",
        "sourceIds": ["SRC-ELECTRICAL-01"],
        "assumptions": [
            "Balanced three-phase steady state; the line-to-line voltage is RMS and the power factor is the actual power factor at that operating point.",
            "Shaft output, efficiency and power factor must be measured or reasonably estimated values at the same operating point.",
            "The result is the electrical input at the motor terminals and excludes inverter, transformer and wiring losses and starting current.",
            "The calculated value is not a final selection of protective device, cable or transformer ratings.",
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
        "summary": "Calculates the minimum whole number of luminaires and the connected power from area, target maintained average illuminance, luminaire luminous flux, utilisation factor and maintenance factor.",
        "latex": r"N=\left\lceil\frac{E_{\mathrm{target}}A}{\Phi_{\mathrm{luminaire}}UF\,MF}\right\rceil,\quad P=N P_{\mathrm{luminaire}}",
        "sourceIds": ["SRC-LIGHTING-01", "SRC-LIGHTING-02"],
        "assumptions": [
            "The target is the maintained average illuminance on the working plane; this is a preliminary lumen-method estimate in which luminaires are evenly arranged and have the same luminous intensity characteristics.",
            "The luminous flux is the initial flux emitted by the whole luminaire, not the lamp, and the utilisation factor is the room utilization factor relative to that luminaire flux. Do not mix in a lamp-based CU as is.",  # noqa: E501
            "The utilisation factor is taken from photometric data matching the chosen luminaire and the room's reflectance and layout conditions. Utilisation factors above 1 are not excluded across the board, since they can occur depending on reflectance conditions.",  # noqa: E501
            "The maintenance factor is applied to the initial value of the selected luminous flux; if an already depreciated maintained flux is entered, depreciation must not be applied twice.",
            "Power per luminaire is the input power at the relevant operating condition, including the driver. Dimming and wiring and control losses must be accounted for separately.",  # noqa: E501
            "Uniformity, glare, light distribution, emergency lighting, daylight and local lighting, and wiring and control losses are not assessed.",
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
