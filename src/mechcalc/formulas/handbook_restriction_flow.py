"""Liquid flow through valves (Cv) and single orifices."""

from __future__ import annotations

import math

from .. import numeric as num
from ..registry import register_formula
from ..values import number_value
from .helpers import pressure_qv, q, qv


def _quantity_descriptor(kind, unit, pressure_reference=None):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": pressure_reference, "required": True, "nullable": False,
        "when": None, "default": None, "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _number_descriptor():
    return {
        "type": "number", "kind": None, "unit": None, "pressureReference": None, "required": True, "nullable": False,
        "when": None, "default": None, "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


_contract = {
    "schemaVersion": "fa.calc.graph-port-contract.v1",
    "status": "complete",
    "inputGroups": [],
}
# One U.S. liquid gallon is exactly 3.785411784 L. The same psi factor is used
# by this engine's pressure unit table. 1 U.S. liquid gpm = 6.30901964e-5 m³/s.
US_GPM_M3_S = 3.785411784e-3 / 60
PSI_PA = 6894.757293168361


def _us_cv_flow(inputs, _context=None):
    cv_input = inputs.get("usLiquidCv")
    if num.is_number(cv_input):
        cv = cv_input
    elif isinstance(cv_input, dict) and cv_input.get("type") == "number":
        cv = cv_input.get("value")
    else:
        cv = math.nan
    if not num.is_number(cv) or not num.is_finite(cv):
        raise num.InputTypeError("미국식 Cv는 유한한 수치여야 합니다.")
    cv = float(cv)
    dp = pressure_qv(inputs, "pressureDrop", "differential")
    gravity = qv(inputs, "specificGravity60F", "ratio")
    if cv < 0 or dp < 0 or gravity <= 0:
        raise num.InputRangeError("미국식 Cv와 차압은 0 이상, 60°F 기준 비중은 양수여야 합니다.")
    flow = 0.0
    if cv > 0 and dp > 0:
        log_flow = (
            num.log(cv)
            + num.log(US_GPM_M3_S)
            + 0.5 * (num.log(dp) - num.log(PSI_PA) - num.log(gravity))
        )
        flow = num.exp(log_flow)
        if not num.is_finite(flow) or flow <= 0:
            raise num.InputRangeError("Cv 액체유량을 표현할 수 없습니다.")
    return {
        "outputs": {"actualVolumetricFlow": q("flow", flow, "m³/s")},
        "calculation": {
            "steps": [
                {
                    "label": "actual liquid flow using U.S. Cv",
                    "expression": "Q = Cv sqrt(delta_P_psi / G) in US gpm, converted to m³/s",
                    "value": flow,
                    "unit": "m³/s",
                }
            ]
        },
    }


# Fisher Valve Sizing Calculations (Traditional Method), liquid sizing Eq. 1.
# https://www.emerson.com/is/content/emerson/en/final-control/flow-controls/documents/d351798x012_11.pdf
# https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8
register_formula(
    {
        "id": "fluid.us-liquid-cv-unchoked-flow.v1",
        "title": "미국식 Cv 기준 비초크 액체 유량",
        "titleEn": "Non-choked liquid flow rate from US Cv",
        "domain": "유체",
        "summary": "미국식 밸브 Cv와 물 60°F 기준 비중으로 실제 체적유량을 계산합니다.",
        "latex": r"Q[\mathrm{US\ gal/min}]=C_v\sqrt{\Delta P[\mathrm{psi}]/G}",
        "sourceIds": ["SRC-FISHER-VALVE-CV-US-01", "SRC-NIST-CONVERSION-01"],
        "assumptions": [
            "Cv는 물 60°F, 차압 1 psi에서의 US liquid gallon/min 수치로 정의된 미국식 밸브 유량계수입니다. 숫자는 기준 단위에 의존하므로 무차원 물리상수로 취급하지 않습니다.",
            "유동은 정상 단상 비압축성 액체의 비초크 조건이며, 점성 보정이 무시될 수 있어야 합니다.",
            "G는 같은 기준의 물 60°F 밀도 대비 유체 비중입니다. 밀도 kg/m³ 수치를 그대로 비중에 넣지 않습니다.",
            "캐비테이션, 초크 여부, 밸브 압력 회복, 배관 영향 및 점도 보정은 판정하거나 계산하지 않습니다. 제조사 절차로 별도 확인해야 합니다.",
            "출력은 실제 상태의 m³/s입니다. Cv의 정의 및 유체 상태를 확인하지 않은 표준·기준 체적유량이 아닙니다.",
        ],
        "contract": _contract,
        "inputs": {
            "usLiquidCv": _number_descriptor(),
            "pressureDrop": _quantity_descriptor("pressure", "Pa", "differential"),
            "specificGravity60F": _quantity_descriptor("ratio", "1"),
        },
        "outputs": {"actualVolumetricFlow": _quantity_descriptor("flow", "m³/s")},
        "calculate": _us_cv_flow,
    }
)


def _orifice_flow(inputs, _context=None):
    diameter = qv(inputs, "orificeDiameter", "length")
    coefficient = qv(inputs, "dischargeCoefficient", "ratio")
    pressure = pressure_qv(inputs, "pressureDrop", "differential")
    density = qv(inputs, "fluidDensity", "density")
    if diameter <= 0 or coefficient < 0 or pressure < 0 or density <= 0:
        raise num.InputRangeError(
            "오리피스 직경과 밀도는 양수, 유출계수와 유효 차압은 0 이상이어야 합니다."
        )
    flow = 0.0
    if coefficient > 0 and pressure > 0:
        log_flow = (
            num.log(coefficient)
            + num.log(math.pi / 4)
            + 2 * num.log(diameter)
            + 0.5 * (num.log(2) + num.log(pressure) - num.log(density))
        )
        flow = num.exp(log_flow)
        if not num.is_finite(flow) or flow <= 0:
            raise num.InputRangeError("오리피스 유량을 표현할 수 없습니다.")
    return {
        "outputs": {"actualVolumetricFlow": q("flow", flow, "m³/s")},
        "calculation": {
            "steps": [
                {
                    "label": "single-orifice actual flow",
                    "expression": "Q = Cd (pi d²/4) sqrt(2 ΔP/rho)",
                    "value": flow,
                    "unit": "m³/s",
                }
            ]
        },
    }


# USBR Water Measurement Manual 3rd ed. §14-3, Eq. 14-2b, with ΔP/ρ.
# https://www.usbr.gov/tsc/techreferences/mands/wmm/chap14_03.html
register_formula(
    {
        "id": "fluid.single-orifice-incompressible-flow.v1",
        "title": "단일 원형 오리피스의 비압축성 유량",
        "titleEn": "Incompressible flow rate through a single circular orifice",
        "domain": "유체",
        "summary": "측정 위치와 형상에 적용되는 유출계수와 유효 차압으로 원형 오리피스 유량을 추산합니다.",
        "latex": r"Q=C_d\frac{\pi d^2}{4}\sqrt{\frac{2\Delta P}{\rho}}",
        "sourceIds": ["SRC-USBR-ORIFICE-FLOW-01"],
        "assumptions": [
            "정상 단상 비압축성 액체와 일정 밀도를 가정합니다. 차압은 압력 측정점의 높이가 같거나 위치수두를 반영한 유효 구동 차압이어야 합니다.",
            "Cd는 이 식의 형상·압력 탭 위치·유동 및 측정 조건에 적합하게 실험 또는 지정한 유출계수입니다. 어떤 보정이 계수에 포함되는지 확인합니다.",
            "접근유속 및 지름비 β 보정이 중요하면 이 단순식을 적용하지 말고 해당 조건에 맞는 별도 오리피스 모델과 보정을 사용합니다.",
            "이 함수는 1/sqrt(1−β⁴) 보정이나 ISO 오리피스 유량계를 자동으로 구현하지 않으며, 압축성·기포 발생·캐비테이션·점도 및 설치 영향도 검증하지 않습니다.",
        ],
        "contract": _contract,
        "inputs": {
            "orificeDiameter": _quantity_descriptor("length", "m"),
            "dischargeCoefficient": _quantity_descriptor("ratio", "1"),
            "pressureDrop": _quantity_descriptor("pressure", "Pa", "differential"),
            "fluidDensity": _quantity_descriptor("density", "kg/m³"),
        },
        "outputs": {"actualVolumetricFlow": _quantity_descriptor("flow", "m³/s")},
        "calculate": _orifice_flow,
    }
)


def _orifice_cv(inputs, _context=None):
    diameter = qv(inputs, "orificeDiameter", "length")
    coefficient = qv(inputs, "referenceDischargeCoefficient", "ratio")
    density = qv(inputs, "referenceWaterDensity60F", "density")
    if diameter <= 0 or coefficient < 0 or density <= 0:
        raise num.InputRangeError(
            "오리피스 직경과 60°F 물 밀도는 양수, 기준 유출계수는 0 이상이어야 합니다."
        )
    cv = 0.0
    if coefficient > 0:
        log_cv = (
            num.log(coefficient)
            + num.log(math.pi / 4)
            + 2 * num.log(diameter)
            + 0.5 * (num.log(2) + num.log(PSI_PA) - num.log(density))
            - num.log(US_GPM_M3_S)
        )
        cv = num.exp(log_cv)
        if not num.is_finite(cv) or cv <= 0:
            raise num.InputRangeError("미국식 기준 Cv 수치를 표현할 수 없습니다.")
    return {
        "outputs": {"usLiquidCv": number_value(cv)},
        "calculation": {
            "steps": [
                {
                    "label": "U.S. liquid Cv at reference point",
                    "expression": "Cv = Cd_ref (pi d²/4) sqrt(2 psi_Pa/rho_60F) / (US gallon_m³/60)",
                    "value": cv,
                    "unit": "US gpm at 1 psi, 60°F water",
                }
            ]
        },
    }


# Combining the same restricted orifice equation with Fisher's reference test
# definition, NOT a manufacturer-certified capacity or a reusable Cd model.
register_formula(
    {
        "id": "fluid.orifice-us-cv-reference.v1",
        "title": "기준 시험점의 오리피스 미국식 Cv 수치",
        "titleEn": "Orifice US Cv value at the reference test point",
        "domain": "유체",
        "summary": "물 60°F·차압 1 psi의 해당 오리피스 계수로 정의상 미국식 Cv 수치를 계산합니다.",
        "latex": r"C_{v,\mathrm{US}}=\frac{C_{d,\mathrm{ref}}\pi d^2}{4(3.785411784\cdot10^{-3}/60)}\sqrt{\frac{2\cdot6894.757293168361}{\rho_{60F}}}",
        "sourceIds": [
            "SRC-USBR-ORIFICE-FLOW-01",
            "SRC-FISHER-VALVE-CV-US-01",
            "SRC-NIST-CONVERSION-01",
        ],
        "assumptions": [
            "Cd_ref는 동일 오리피스와 차압 탭의 물 60°F, 차압 1 psi에서 이 단순식에 적합하게 실험 또는 지정된 기준 유출계수입니다. 운전점 Cd와 같다고 추정하지 않습니다.",
            "입력 밀도는 해당 60°F 기준 물의 밀도여야 하며 그 상태와 값의 적합성은 사용자가 확인합니다. 이 함수는 물성이나 실험 조건을 검증하지 않습니다.",
            "접근유속 및 지름비 β 보정이 중요하면 별도 검증된 모델이 필요합니다. β를 자동 보정하지 않고 제조사 공인 Cv나 밸브 크기 선정을 보장하지 않습니다.",
            "출력은 차압 1 psi 물 60°F의 US gallon/min 유량 수치로 정의된 미국식 Cv입니다. 계수의 수치가 단위 규약에 의존한다는 점에 주의합니다.",
        ],
        "contract": _contract,
        "inputs": {
            "orificeDiameter": _quantity_descriptor("length", "m"),
            "referenceDischargeCoefficient": _quantity_descriptor("ratio", "1"),
            "referenceWaterDensity60F": _quantity_descriptor("density", "kg/m³"),
        },
        "outputs": {"usLiquidCv": _number_descriptor()},
        "calculate": _orifice_cv,
    }
)
