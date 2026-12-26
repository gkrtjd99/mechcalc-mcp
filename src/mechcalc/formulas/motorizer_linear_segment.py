"""Constant linear acceleration move segment."""

from __future__ import annotations

from .. import numeric as num
from ..registry import register_formula
from .helpers import positive, q, qv


def _descriptor(kind, unit):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": None, "required": True,
        "nullable": False, "when": None, "default": None, "allowedValues": None,
        "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


_contract = {
    "schemaVersion": "fa.calc.graph-port-contract.v1",
    "status": "complete",
    "inputGroups": [],
}


def _linear_segment(inputs, _context=None):
    start = qv(inputs, "startSpeed", "speed")
    end = qv(inputs, "endSpeed", "speed")
    duration = positive(qv(inputs, "duration", "time"), "duration")
    delta = end - start
    average = start + delta / 2 if num.is_finite(delta) else start / 2 + end / 2
    acceleration = (
        num.div(delta, duration)
        if num.is_finite(delta)
        else num.div(end, duration) - num.div(start, duration)
    )
    if (
        not num.is_finite(average)
        or not num.is_finite(acceleration)
        or (start != end and acceleration == 0)
    ):
        raise num.InputRangeError("평균 속도 또는 가속도를 유한한 정밀도로 표현할 수 없습니다.")
    return {
        "outputs": {
            "averageSpeed": q("speed", average, "m/s"),
            "acceleration": q("acceleration", acceleration, "m/s²"),
        },
        "calculation": {
            "steps": [
                {
                    "label": "average velocity",
                    "expression": "(vᵢ + vƒ) / 2",
                    "value": average,
                    "unit": "m/s",
                },
                {
                    "label": "acceleration",
                    "expression": "(vƒ − vᵢ) / Δt",
                    "value": acceleration,
                    "unit": "m/s²",
                },
            ]
        },
    }


register_formula(
    {
        "id": "motion.constant-linear-acceleration-segment.v1",
        "title": "등가속 직선 구간 평균 속도와 가속도",
        "titleEn": "Mean velocity and acceleration of a constant-acceleration linear segment",
        "domain": "모션 프로파일",
        "summary": "같은 직선축의 초기·최종 속도와 경과시간으로 등가속 구간의 부호 있는 평균 속도와 가속도를 계산합니다.",
        "latex": r"\bar v=\frac{v_i+v_f}{2},\qquad a=\frac{v_f-v_i}{\Delta t}",
        "sourceIds": ["SRC-OPENSTAX-LINEAR-SEGMENT-01"],
        "contract": _contract,
        "assumptions": [
            "초기·최종 속도는 같은 직선축과 동일한 양의 방향을 기준으로 한 부호 있는 값입니다.",
            "구간 동안 가속도는 일정하며 속도는 시간에 따라 선형으로 변합니다.",
            "duration은 양의 경과시간이며 속도가 0을 통과하는 역전도 부호 그대로 포함합니다.",
            "구간 평균 속도는 순간 최고속도나 절댓값 평균이 아니며, 정역전 시 총 이동거리는 별도 계산합니다.",
        ],
        "inputs": {
            "startSpeed": _descriptor("speed", "m/s"),
            "endSpeed": _descriptor("speed", "m/s"),
            "duration": _descriptor("time", "s"),
        },
        "outputs": {
            "averageSpeed": _descriptor("speed", "m/s"),
            "acceleration": _descriptor("acceleration", "m/s²"),
        },
        "calculate": _linear_segment,
    }
)
