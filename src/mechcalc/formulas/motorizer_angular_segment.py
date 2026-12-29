"""Constant angular acceleration move segment."""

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
        raise num.InputRangeError(
            "The mean angular speed or angular acceleration cannot be represented with finite precision."
        )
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
        "summary": "Calculates the signed average angular velocity and angular acceleration of a constant angular acceleration segment from the initial and final angular velocities about the same axis and the elapsed time.",
        "latex": r"\bar\omega=\frac{\omega_i+\omega_f}{2},\qquad\alpha=\frac{\omega_f-\omega_i}{\Delta t}",
        "sourceIds": ["SRC-OPENSTAX-ANGULAR-SEGMENT-01"],
        "contract": _contract,
        "assumptions": [
            "The rotation axis is fixed, and initial and final angular velocities are signed values referenced to the same axis and the same positive direction.",
            "Angular acceleration is constant over the segment and angular velocity varies linearly with time.",
            "duration is the positive elapsed time of the segment, and reversals in which the speed passes through 0 are included with their signs preserved.",
            "The segment average velocity is not the instantaneous maximum velocity or the mean of absolute values, and transmission ratios and axis conversion are not inferred.",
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
