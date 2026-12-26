"""Nominal and effective tightening torque of a fastener."""

from __future__ import annotations

from .. import numeric as num
from ..registry import register_formula
from .helpers import positive, q, qv


def _quantity_descriptor(kind, unit):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": None, "required": True, "nullable": False,
        "when": None, "default": None, "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _effective_torque(inputs, _context=None):
    preload = positive(qv(inputs, "nominalInitialPreload", "force"), "nominalInitialPreload", True)
    factor = positive(qv(inputs, "nutFactor", "ratio"), "nutFactor")
    diameter = positive(qv(inputs, "nominalDiameter", "length"), "nominalDiameter")
    result = factor * preload * diameter
    if not num.is_finite(result):
        raise num.InputRangeError("계산한 유효 토크는 유한해야 합니다.")
    return {
        "outputs": {"nominalEffectiveTorque": q("torque", result, "N·m")},
        "calculation": {
            "steps": [
                {
                    "label": "nominal effective torque",
                    "expression": "T_eff = K_nom P_pi,nom D",
                    "value": result,
                    "unit": "N·m",
                }
            ],
        },
    }


# NASA-STD-5020B, Appendix A.2, Eq. (24), algebraically solved for effective torque.
register_formula(
    {
        "id": "joint.fastener-nominal-effective-torque.v1",
        "title": "볼트 공칭 평균 예압의 유효 조임 토크 추정",
        "titleEn": "Estimated effective tightening torque for nominal mean bolt preload",
        "domain": "체결",
        "summary": "명시된 너트 계수와 공칭 직경으로 공칭 평균 초기 예압에 대응하는 유효 토크를 추정합니다.",
        "latex": r"T_{\mathrm{eff}}=K_{\mathrm{nom}}P_{\mathrm{pi,nom}}D",
        "sourceIds": ["SRC-NASA-FASTENER-TORQUE-01"],
        "assumptions": [
            "입력 예압은 공칭 평균 초기 예압이며 최소 보장 예압이 아닙니다.",
            "Knom은 해당 체결 조건에 대해 명시한 양의 너트 계수입니다. NASA 정의에서 1/Knom은 1/K의 평균입니다.",
            "토크는 유효 토크입니다. 러닝 토크가 별도로 존재하면 설치 토크와 같다고 가정하지 않습니다.",
            "토크와 예압 관계는 실제로 분포를 가지며 선형식은 근사입니다. 시험으로 너트 계수와 산포를 확인해야 합니다.",
            "이 계산은 최소 예압 보장이나 체결 적합성·설계 승인을 판정하지 않습니다.",
        ],
        "contract": {
            "schemaVersion": "fa.calc.graph-port-contract.v1",
            "status": "complete",
            "inputGroups": [],
        },
        "inputs": {
            "nominalInitialPreload": _quantity_descriptor("force", "N"),
            "nutFactor": _quantity_descriptor("ratio", "1"),
            "nominalDiameter": _quantity_descriptor("length", "m"),
        },
        "outputs": {"nominalEffectiveTorque": _quantity_descriptor("torque", "N·m")},
        "calculate": _effective_torque,
    }
)
