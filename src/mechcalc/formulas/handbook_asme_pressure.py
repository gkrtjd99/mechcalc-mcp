"""ASME 2025 cylindrical and spherical shell pressure terms."""

from __future__ import annotations

from .. import numeric as num
from ..registry import register_formula
from .confirmed_scalar import confirmed_text, is_explicitly_confirmed
from .helpers import q, qv


def _quantity_descriptor(kind, unit, pressure_reference=None):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": pressure_reference,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _confirmed_descriptor():
    return {
        "type": "boolean", "kind": None, "unit": None, "pressureReference": None,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": [True], "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _shape_descriptor():
    return {
        "type": "text", "kind": None, "unit": None, "pressureReference": None,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": ["spherical_shell", "hemispherical_head"],
        "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


_inputs = {
    "allowableStress": _quantity_descriptor("stress", "Pa"),
    "jointOrLigamentEfficiency": _quantity_descriptor("ratio", "1"),
    "insideRadius": _quantity_descriptor("length", "m"),
    "effectiveThickness": _quantity_descriptor("length", "m"),
    "conditionsConfirmed": _confirmed_descriptor(),
}
_output = {"pressureTerm": _quantity_descriptor("pressure", "Pa", "differential")}
_contract = {
    "schemaVersion": "fa.calc.graph-port-contract.v1",
    "status": "complete",
    "inputGroups": [],
}
_common_assumptions = [
    "ASME BPVC VIII-1 2025판의 내부압력에 대한 해당 부위 압력항입니다. 모든 하중 또는 전체 압력용기 설계·검사·운전 승인이 아닙니다.",
    "허용응력은 해당 재질과 설계온도의 값이며 효율은 해당 이음과 개구 사이 리가먼트 효율 중 적용되는 더 작은 값입니다.",
    "유효두께는 압력 저항에 사용할 두께로 부식·가공 등 적용 여유를 반영했습니다. 반경은 해당 부위의 내측 반경입니다.",
    "전단, 노즐·개구, 외력, 외압, 접합부 상세, 다른 형상 및 해당 코드의 나머지 요건은 별도 검토합니다. 입력자는 적용 조건을 확인해야 합니다.",
]


def _read_common(args):
    stress = qv(args, "allowableStress", "stress")
    efficiency = qv(args, "jointOrLigamentEfficiency", "ratio")
    radius = qv(args, "insideRadius", "length")
    thickness = qv(args, "effectiveThickness", "length")
    if not is_explicitly_confirmed(args.get("conditionsConfirmed")):
        raise num.InputRangeError("형상·재질·온도·유효두께 및 코드 적용 조건을 확인해야 합니다.")
    if stress <= 0 or efficiency <= 0 or efficiency > 1 or radius <= 0 or thickness < 0:
        raise num.InputRangeError(
            "허용응력과 내측반경은 양수, 유효두께는 0 이상, 효율은 0<E≤1이어야 합니다."
        )
    ratio = num.div(thickness, radius)
    strength = stress * efficiency
    if (
        not num.is_finite(ratio)
        or (thickness > 0 and ratio == 0)
        or not num.is_finite(strength)
        or strength <= 0
    ):
        raise num.InputRangeError(
            "두께 비율 또는 허용응력과 효율의 곱을 유한하게 표현할 수 없습니다."
        )
    return ratio, strength, thickness


def _calculate(args, config):
    ratio, strength, thickness = _read_common(args)
    if config.get("shape"):
        shape = confirmed_text(args.get("componentShape"))
        if shape not in ["spherical_shell", "hemispherical_head"]:
            raise num.InputRangeError("구형 쉘 또는 반구형 헤드 중 적용 형상을 선택해야 합니다.")
    denominator = 1 + config["coefficient"] * ratio
    if not num.is_finite(denominator) or denominator <= 0:
        raise num.InputRangeError("압력항의 분모는 0보다 큰 유한한 수여야 합니다.")
    factor = num.div(config["multiplier"] * ratio, denominator)
    if not num.is_finite(factor) or (thickness > 0 and factor == 0):
        raise num.InputRangeError("압력 비율을 유한하게 표현할 수 없습니다.")
    # ASME states each thickness condition OR the corresponding pressure limit.
    # factor is the pressure term divided by S*E, so both sides of the
    # pressure condition are compared without overflow in S*E*limit.
    if not (ratio <= config["thicknessLimit"] or factor <= config["pressureLimit"]):
        raise num.InputRangeError("해당 조항의 두께 또는 압력 적용 범위를 벗어났습니다.")
    pressure = strength * factor
    if not num.is_finite(pressure) or (factor > 0 and pressure == 0):
        raise num.InputRangeError("압력항을 유한하게 표현할 수 없습니다.")
    return {
        "outputs": {
            "pressureTerm": q("pressure", pressure, "Pa(d)", {"pressureReference": "differential"})
        },
        "calculation": {
            "steps": [
                {
                    "label": config["stepLabel"],
                    "expression": config["expression"],
                    "value": pressure,
                    "unit": "Pa",
                }
            ]
        },
    }


def _make_calculate(config):
    def calculate(args, _context=None):
        return _calculate(args, config)

    return calculate


for _config in [
    {
        "id": "pressure.asme-2025-cylindrical-hoop-term.v1",
        "title": "ASME 2025 원통 쉘 원주응력 압력항",
        "titleEn": "ASME 2025 cylindrical shell circumferential stress pressure term",
        "latex": r"P_c=\frac{SEt}{R+0.6t}",
        "expression": "P_c = SEt / (R+0.6t)",
        "sourceIds": ["SRC-ASME-2025-UG27-01"],
        "coefficient": 0.6,
        "multiplier": 1,
        "thicknessLimit": 0.5,
        "pressureLimit": 0.385,
        "stepLabel": "UG-27(c)(1) circumferential stress pressure term",
        "shapeAssumption": "원통 쉘의 원주응력과 관련된 세로 이음 또는 개구 리가먼트의 효율을 사용합니다.",
    },
    {
        "id": "pressure.asme-2025-cylindrical-longitudinal-term.v1",
        "title": "ASME 2025 원통 쉘 길이응력 압력항",
        "titleEn": "ASME 2025 cylindrical shell longitudinal stress pressure term",
        "latex": r"P_l=\frac{2SEt}{R-0.4t}",
        "expression": "P_l = 2SEt / (R-0.4t)",
        "sourceIds": ["SRC-ASME-2025-UG27-01"],
        "coefficient": -0.4,
        "multiplier": 2,
        "thicknessLimit": 0.5,
        "pressureLimit": 1.25,
        "stepLabel": "UG-27(c)(2) longitudinal stress pressure term",
        "shapeAssumption": "원통 쉘의 길이응력과 관련된 원주 이음 또는 개구 리가먼트의 효율을 사용합니다. 원주응력 항도 별도 평가합니다.",
    },
    {
        "id": "pressure.asme-2025-spherical-or-hemispherical-term.v1",
        "title": "ASME 2025 구형 쉘·반구형 헤드 압력항",
        "titleEn": "ASME 2025 spherical shell / hemispherical head pressure term",
        "latex": r"P_s=\frac{2SEt}{R+0.2t}",
        "expression": "P_s = 2SEt / (R+0.2t)",
        "sourceIds": ["SRC-ASME-2025-UG27-01", "SRC-ASME-2025-UG32-01"],
        "coefficient": 0.2,
        "multiplier": 2,
        "thicknessLimit": 0.356,
        "pressureLimit": 0.665,
        "shape": True,
        "stepLabel": "UG-27(d) sphere or UG-32(e) hemispherical head pressure term",
        "shapeAssumption": "형상은 전체 구형 쉘 또는 압력에 대해 오목한 반구형 헤드만 지원합니다. 반구형 헤드의 반경은 내측 크라운 반경입니다.",
    },
]:
    register_formula(
        {
            "id": _config["id"],
            "title": _config["title"],
            "titleEn": _config["titleEn"],
            "domain": "압력 용기",
            "latex": _config["latex"],
            "summary": "ASME 2025판의 한 부위에 대한 내부 압력차 계산항입니다.",
            "sourceIds": _config["sourceIds"],
            "contract": _contract,
            "assumptions": [*_common_assumptions, _config["shapeAssumption"]],
            "inputs": {
                **_inputs,
                **({"componentShape": _shape_descriptor()} if _config.get("shape") else {}),
            },
            "outputs": _output,
            "calculate": _make_calculate(_config),
        }
    )
