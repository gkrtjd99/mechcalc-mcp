"""Constant linear acceleration move segment."""

from __future__ import annotations

from .. import numeric as num
from .helpers import positive, q, qv, register_formula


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
        raise num.InputRangeError(
            "The mean speed or acceleration cannot be represented with finite precision."
        )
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
        "summary": "Calculates the signed average velocity and acceleration of a constant-acceleration segment from the initial and final velocities along the same linear axis and the elapsed time.",
        "latex": r"\bar v=\frac{v_i+v_f}{2},\qquad a=\frac{v_f-v_i}{\Delta t}",
        "sourceIds": ["SRC-OPENSTAX-LINEAR-SEGMENT-01"],
        "contract": _contract,
        "assumptions": [
            "Initial and final velocities are signed values referenced to the same linear axis and the same positive direction.",
            "Acceleration is constant over the segment and velocity varies linearly with time.",
            "duration is the positive elapsed time, and reversals in which the speed passes through 0 are included with their signs preserved.",
            "The segment average velocity is not the instantaneous maximum speed or the mean of absolute values; for forward and reverse motion, the total travel distance is calculated separately.",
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
