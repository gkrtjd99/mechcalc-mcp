"""Constant angular acceleration move segment."""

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


def _angular_segment(inputs, _context=None):
    start = qv(inputs, "startAngularSpeed", "angularSpeed")
    end = qv(inputs, "endAngularSpeed", "angularSpeed")
    duration = positive(qv(inputs, "duration", "time"), "duration")
    delta = end - start
    # The difference may overflow even when the average and quotient fit.
    # For ordinary finite differences this form also preserves tiny equal speeds.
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
        raise num.InputRangeError("평균 각속도 또는 각가속도를 유한한 정밀도로 표현할 수 없습니다.")
    return {
        "outputs": {
            "averageAngularSpeed": q("angularSpeed", average, "rad/s"),
            "angularAcceleration": q("angularAcceleration", acceleration, "rad/s²"),
        },
        "calculation": {
            "steps": [
                {
                    "label": "average angular velocity",
                    "expression": "(ωᵢ + ωƒ) / 2",
                    "value": average,
                    "unit": "rad/s",
                },
                {
                    "label": "angular acceleration",
                    "expression": "(ωƒ − ωᵢ) / Δt",
                    "value": acceleration,
                    "unit": "rad/s²",
                },
            ]
        },
    }


register_formula(
    {
        "id": "motion.constant-angular-acceleration-segment.v1",
        "title": "등각가속 구간 평균 각속도와 각가속도",
        "titleEn": "Mean angular velocity and angular acceleration of a constant angular acceleration segment",
        "domain": "모션 프로파일",
        "summary": "같은 축의 초기·최종 각속도와 경과시간으로 등각가속 구간의 부호 있는 평균 각속도와 각가속도를 계산합니다.",
        "latex": r"\bar\omega=\frac{\omega_i+\omega_f}{2},\qquad\alpha=\frac{\omega_f-\omega_i}{\Delta t}",
        "sourceIds": ["SRC-OPENSTAX-ANGULAR-SEGMENT-01"],
        "contract": _contract,
        "assumptions": [
            "회전축은 고정되어 있고 초기·최종 각속도는 같은 축과 동일한 양의 방향을 기준으로 한 부호 있는 값입니다.",
            "구간 동안 각가속도는 일정하며 각속도는 시간에 따라 선형으로 변합니다.",
            "duration은 구간의 양의 경과시간이며 속도가 0을 통과하는 역전도 부호 그대로 포함합니다.",
            "구간 평균 속도는 순간 최대 속도나 절댓값 평균이 아니며, 전달비와 축 환산을 추정하지 않습니다.",
        ],
        "inputs": {
            "startAngularSpeed": _descriptor("angularSpeed", "rad/s"),
            "endAngularSpeed": _descriptor("angularSpeed", "rad/s"),
            "duration": _descriptor("time", "s"),
        },
        "outputs": {
            "averageAngularSpeed": _descriptor("angularSpeed", "rad/s"),
            "angularAcceleration": _descriptor("angularAcceleration", "rad/s²"),
        },
        "calculate": _angular_segment,
    }
)
