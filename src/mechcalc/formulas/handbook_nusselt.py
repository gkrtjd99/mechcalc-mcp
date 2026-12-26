"""Laminar constant-wall and Dittus-Boelter Nusselt numbers."""

from __future__ import annotations

from .. import numeric as num
from ..registry import register_formula
from .confirmed_scalar import is_explicitly_confirmed
from .helpers import q, qv


def _quantity_descriptor(kind, unit):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": None,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _confirmed_descriptor():
    return {
        "type": "boolean", "kind": None, "unit": None, "pressureReference": None,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": [True], "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _require_confirmed(inputs):
    if not is_explicitly_confirmed(inputs.get("conditionsConfirmed")):
        raise num.InputRangeError("단상·관 형상·완전 발달 및 벽면 조건을 확인해야 합니다.")


def _laminar_nusselt(inputs, _context=None):
    reynolds = qv(inputs, "reynoldsNumber", "ratio")
    prandtl = qv(inputs, "prandtlNumber", "ratio")
    _require_confirmed(inputs)
    if reynolds <= 0 or reynolds >= 2000 or prandtl <= 0:
        raise num.InputRangeError("층류의 Reynolds 수는 0<Re<2000, Prandtl 수는 양수여야 합니다.")
    return {
        "outputs": {"nusseltNumber": q("ratio", 3.66, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "fully developed laminar constant-wall Nusselt number",
                    "expression": "Nu_D = 3.66",
                    "value": 3.66,
                    "unit": "1",
                }
            ]
        },
    }


# NASA/TM—2020-220473 p.6: constant-wall-temperature laminar tube Nu=3.66.
register_formula(
    {
        "id": "fluid.fully-developed-laminar-constant-wall-nusselt.v1",
        "title": "완전 발달 원형관 층류의 일정 벽온 누셀트 수",
        "titleEn": "Constant wall temperature Nusselt number for fully developed laminar flow in a circular pipe",
        "domain": "유체",
        "latex": r"Nu_D=3.66",
        "sourceIds": ["SRC-NASA-LAMINAR-CONSTANT-WALL-NU-01"],
        "summary": "일정 벽면온도에서 수력학적·열적으로 완전 발달한 원형관 층류의 누셀트 수입니다.",
        "assumptions": [
            "단상 정상 강제대류이며 원형관 유동과 열경계층이 모두 완전히 발달했습니다. 이 상태는 Reynolds 수만으로 보장되지 않습니다.",
            "관 벽 온도는 축 방향 일정하고 유체 물성은 일정합니다. 일정 열유속 벽면의 값 4.36과 혼동하지 않습니다.",
            "축방향 열전도 및 점성 발열은 무시하며, 이를 포함해 입력자가 조건 확인을 명시해야 합니다.",
            "보수적으로 0<Re<2000만 허용하며 Pr>0입니다. 입구 영역과 천이는 계산하지 않습니다.",
        ],
        "contract": {
            "schemaVersion": "fa.calc.graph-port-contract.v1",
            "status": "complete",
            "inputGroups": [],
        },
        "inputs": {
            "reynoldsNumber": _quantity_descriptor("ratio", "1"),
            "prandtlNumber": _quantity_descriptor("ratio", "1"),
            "conditionsConfirmed": _confirmed_descriptor(),
        },
        "outputs": {"nusseltNumber": _quantity_descriptor("ratio", "1")},
        "calculate": _laminar_nusselt,
    }
)


def _dittus_boelter(inputs, _context=None):
    reynolds = qv(inputs, "reynoldsNumber", "ratio")
    prandtl = qv(inputs, "prandtlNumber", "ratio")
    length = qv(inputs, "tubeLength", "length")
    diameter = qv(inputs, "tubeInnerDiameter", "length")
    wall = qv(inputs, "wallTemperature", "temperature")
    bulk = qv(inputs, "meanBulkTemperature", "temperature")
    _require_confirmed(inputs)
    if reynolds <= 10000 or reynolds >= 120000 or prandtl <= 0.7 or prandtl >= 100:
        raise num.InputRangeError("10000<Re<120000 및 0.7<Pr<100 범위만 지원합니다.")
    if length <= 0 or diameter <= 0 or num.div(length, diameter) <= 60:
        raise num.InputRangeError("양수 관 길이와 내경 및 L/D>60이 필요합니다.")
    if bulk <= 0 or wall <= bulk:
        raise num.InputRangeError(
            "유체 가열 조건: 벽면 절대온도는 양수인 평균 벌크 온도보다 높아야 합니다."
        )
    nusselt = 0.023 * num.pow(reynolds, 0.8) * num.pow(prandtl, 0.4)
    if not num.is_finite(nusselt) or nusselt <= 0:
        raise num.InputRangeError("Nusselt 수를 유한한 양수로 표현할 수 없습니다.")
    return {
        "outputs": {"nusseltNumber": q("ratio", nusselt, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "Dittus–Boelter heating Nusselt number",
                    "expression": "Nu_D = 0.023 Re_D^0.8 Pr^0.4",
                    "value": nusselt,
                    "unit": "1",
                }
            ]
        },
    }


# NASA/TM—2020-220473 p.6 and ANL/EES-TM-214 p.97 Table 6.1,
# narrow fully-developed Dittus-Boelter heating correlation.
register_formula(
    {
        "id": "fluid.dittus-boelter-heating-nusselt.v1",
        "title": "원형관 난류 가열 Dittus–Boelter 누셀트 수",
        "titleEn": "Dittus–Boelter Nusselt number for turbulent heating in a circular pipe",
        "domain": "유체",
        "latex": r"Nu_D=0.023Re_D^{0.8}Pr^{0.4}",
        "sourceIds": ["SRC-NASA-DITTUS-BOELTER-01", "SRC-ARGONNE-DITTUS-BOELTER-01"],
        "summary": "완전 발달한 원형관 난류의 유체 가열에 대한 제한된 경험 상관식입니다.",
        "assumptions": [
            "단상 정상 강제대류, 매끈한 직선 원형관, 수력학적·열적으로 발달한 난류 조건을 입력자가 확인해야 합니다.",
            "유체가 가열될 때의 지수 0.4만 지원하며 벽면의 대표 온도는 평균 벌크 유체 온도보다 높아야 합니다. 유체 냉각에 적용하지 않습니다.",
            "Re와 Pr은 내경과 평균 벌크 온도에서의 유체 물성으로 계산합니다. 물성의 큰 변화 또는 상변화는 이 식으로 평가하지 않습니다.",
            "Argonne 표 6.1의 10000<Re<120000, 0.7<Pr<100, L/D>60 범위를 엄격히 적용합니다. 경험적 근사이며 실제 완전 발달을 숫자 조건만으로 보장하지 않습니다.",
        ],
        "contract": {
            "schemaVersion": "fa.calc.graph-port-contract.v1",
            "status": "complete",
            "inputGroups": [],
        },
        "inputs": {
            "reynoldsNumber": _quantity_descriptor("ratio", "1"),
            "prandtlNumber": _quantity_descriptor("ratio", "1"),
            "tubeLength": _quantity_descriptor("length", "m"),
            "tubeInnerDiameter": _quantity_descriptor("length", "m"),
            "wallTemperature": _quantity_descriptor("temperature", "K"),
            "meanBulkTemperature": _quantity_descriptor("temperature", "K"),
            "conditionsConfirmed": _confirmed_descriptor(),
        },
        "outputs": {"nusseltNumber": _quantity_descriptor("ratio", "1")},
        "calculate": _dittus_boelter,
    }
)
