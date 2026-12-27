"""Minimum fastener count for friction-slip and single-shear joints."""

from __future__ import annotations

import struct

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


def _binary_parts(value):
    """A positive finite IEEE-754 double as an exact integer significand * 2^exponent."""
    bits = struct.unpack(">Q", struct.pack(">d", float(value)))[0]
    exponent = (bits >> 52) & 0x7FF
    fraction = bits & ((1 << 52) - 1)
    if exponent == 0:
        return fraction, -1074
    return (1 << 52) | fraction, exponent - 1023 - 52


def _ceil_exact_positive_product_ratio(a, b, c, d):
    if not all(num.is_finite(v) and v > 0 for v in [a, b, c, d]):
        raise num.InputRangeError("하중, 계수 및 저항 입력은 모두 0보다 큰 유한한 수여야 합니다.")
    sa, ea = _binary_parts(a)
    sb, eb = _binary_parts(b)
    sc, ec = _binary_parts(c)
    sd, ed = _binary_parts(d)
    numerator = sa * sb
    denominator = sc * sd
    shift = ea + eb - ec - ed
    if shift >= 0:
        numerator <<= shift
    else:
        denominator <<= -shift
    # Exact integer arithmetic on positive integers (division truncates).
    count = (numerator + denominator - 1) // denominator
    if count < 1 or count > num.MAX_SAFE_INTEGER:
        raise num.InputRangeError(
            "필요 체결품 수가 안전하게 표현할 수 있는 양의 정수 범위를 벗어났습니다."
        )
    return float(count)


def _friction_slip(inputs, _context=None):
    load = qv(inputs, "jointLimitShearLoad", "force")
    factor = qv(inputs, "slipSafetyFactor", "ratio")
    friction = qv(inputs, "frictionCoefficient", "ratio")
    preload = qv(inputs, "minimumPreloadPerFastener", "force")
    if factor < 1:
        raise num.InputRangeError("slipSafetyFactor는 1 이상이어야 합니다.")
    count = _ceil_exact_positive_product_ratio(load, factor, friction, preload)
    return {
        "outputs": {"minimumFasteners": q("count", count, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "minimum fastener count for joint slip",
                    "expression": "ceil(FS P_sL / (mu P_p_min))",
                    "value": count,
                    "unit": "1",
                }
            ]
        },
    }


# NASA-STD-5020A w/Change 1, Appendix A.10 Eq.(85), solved for n_f at MS>=0.
# https://www.nasa.gov/wp-content/uploads/2018/01/nasa-std-5020a_w-chg_1_nasa_fastener_standards.pdf
register_formula(
    {
        "id": "joint.friction-slip-minimum-fasteners.v1",
        "title": "단일 접촉면 미끄럼 방지를 위한 최소 볼트 수",
        "titleEn": "Minimum bolt count to prevent slip at a single friction interface",
        "domain": "체결",
        "summary": "단일 접촉면에서 최소 예압을 이용한 마찰 미끄럼 여유가 0 이상이 되는 볼트 수입니다.",
        "latex": r"n_{\min}=\left\lceil\frac{FS\,P_{\mathrm{sL}}}{\mu P_{p,\min}}\right\rceil",
        "sourceIds": ["SRC-NASA-FASTENERS-5020A-01"],
        "assumptions": [
            "단일 마찰 접촉면이며 동일한 크기와 공칭 예압을 갖는 체결품의 최소 잔류 예압을 입력합니다. 값은 개별 체결품 하나에 대한 최소 예압입니다.",
            "접합부 전체 한계 전단하중은 볼트 패턴 중심을 통과하고 외부 인장하중과 편심에 의한 모멘트는 없습니다.",
            "FS는 1 이상의 안전계수이며 미끄럼으로 영향을 받는 파손 모드에 맞게 사용자가 선정합니다. 하중에는 아직 적용되지 않았습니다.",
            "마찰계수는 접촉 재질·윤활·표면·오염과 접합 조건에 따라 근거를 갖고 선정합니다. 다중 접촉면의 수를 볼트 수와 혼동하지 않습니다.",
            "미끄럼에 대한 이 단순 기준만 계산합니다. 접합부 분리, 판재 및 볼트 파손, 피로, 예압 감소 등 다른 한계와 설계 승인은 별도입니다.",
            "볼트 수는 정규 단위로 변환된 입력의 IEEE-754 값을 정확한 정수비로 비교하여 올립니다. 십진 입력의 부동소수 변환이 정수 경계에 영향을 줄 수 있습니다.",
        ],
        "contract": _contract,
        "inputs": {
            "jointLimitShearLoad": _quantity_descriptor("force", "N"),
            "slipSafetyFactor": _quantity_descriptor("ratio", "1"),
            "frictionCoefficient": _quantity_descriptor("ratio", "1"),
            "minimumPreloadPerFastener": _quantity_descriptor("force", "N"),
        },
        "outputs": {"minimumFasteners": _quantity_descriptor("count", "1")},
        "calculate": _friction_slip,
    }
)


def _single_shear(inputs, _context=None):
    load = qv(inputs, "jointLimitShearLoad", "force")
    factor = qv(inputs, "ultimateAndFittingFactor", "ratio")
    strength = qv(inputs, "ultimateShearStrength", "stress")
    area = qv(inputs, "fastenerShearArea", "area")
    if factor < 1:
        raise num.InputRangeError("ultimateAndFittingFactor는 1 이상이어야 합니다.")
    count = _ceil_exact_positive_product_ratio(load, factor, strength, area)
    return {
        "outputs": {"minimumFasteners": q("count", count, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "minimum fastener count for single shear",
                    "expression": "ceil(SF V / (F_su A_s))",
                    "value": count,
                    "unit": "1",
                }
            ]
        },
    }


# NASA-STD-5020A w/Change 1 §4.4.1 Eqs.(12–14); simple single-shear
# equally shared total load derived by solving the nonnegative margin for n.
register_formula(
    {
        "id": "joint.single-shear-minimum-fasteners.v1",
        "title": "균등분담 단일 전단면의 최소 볼트 수",
        "titleEn": "Minimum bolt count in single shear with equal load sharing",
        "domain": "체결",
        "summary": "전단 한계하중을 동일 볼트가 균등하게 부담한다고 가정해 필요한 볼트 수를 계산합니다.",
        "latex": r"n_{\min}=\left\lceil\frac{SF\,V}{F_{\mathrm{su}} A_s}\right\rceil",
        "sourceIds": ["SRC-NASA-FASTENERS-5020A-01"],
        "assumptions": [
            "각 볼트는 하나의 전단면을 가지며 접합부 전체 하중을 동일한 볼트가 균등하게 분담해야 합니다. 편심, 유격, 접합부 강성이나 재분배로 이 가정이 깨질 수 있습니다.",
            "V는 계수를 곱하기 전의 접합부 전체 한계 전단하중이며 SF는 적용되는 극한 안전계수와 체결계수(fitting factor)의 곱으로 1 이상입니다.",
            "F_su는 적용할 설계 안전계수로 아직 나누지 않은 체결품 재료의 허용 극한 전단강도입니다. 이미 설계 안전계수가 반영된 값을 넣으면 SF를 중복 적용하지 않아야 합니다.",
            "A_s는 각 볼트의 전단면 실제 면적입니다. 나사가 전단면에 있으면 최소 나사부 직경의 면적을 쓰고, 매끈한 몸체가 있으면 해당 몸체 단면을 사용합니다.",
            "단일 전단 파손 기준에 한정되며 지압, 판재 파단, 인장과의 상호작용, 굽힘, 피로 및 전체 접합 설계 승인을 평가하지 않습니다.",
            "볼트 수는 정규 단위로 변환된 입력의 IEEE-754 값을 정확한 정수비로 비교하여 올립니다. 십진 입력의 부동소수 변환이 정수 경계에 영향을 줄 수 있습니다.",
        ],
        "contract": _contract,
        "inputs": {
            "jointLimitShearLoad": _quantity_descriptor("force", "N"),
            "ultimateAndFittingFactor": _quantity_descriptor("ratio", "1"),
            "ultimateShearStrength": _quantity_descriptor("stress", "Pa"),
            "fastenerShearArea": _quantity_descriptor("area", "m²"),
        },
        "outputs": {"minimumFasteners": _quantity_descriptor("count", "1")},
        "calculate": _single_shear,
    }
)
