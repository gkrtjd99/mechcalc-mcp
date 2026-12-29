"""Peak speed from an angular move's timing."""

from __future__ import annotations

import math

from .. import numeric as num
from .helpers import q, qv, register_formula


def _quantity_descriptor(kind, unit):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": None,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _peak_speed(inputs, _context=None):
    angle = qv(inputs, "angle", "angle")
    total = qv(inputs, "totalTime", "time")
    settling = qv(inputs, "settlingTime", "time")
    acceleration = qv(inputs, "accelerationTime", "time")
    deceleration = qv(inputs, "decelerationTime", "time")
    if angle < 0 or total <= 0 or settling < 0 or acceleration < 0 or deceleration < 0:
        raise num.InputRangeError(
            "The rotation angle and segment times must be at least 0, and the total time must be greater than 0."
        )
    if angle > 0 and (acceleration == 0 or deceleration == 0):
        raise num.InputRangeError(
            "A rest-to-rest move needs positive acceleration and deceleration times."
        )
    required_time = settling + acceleration + deceleration
    if not num.is_finite(required_time):
        raise num.InputRangeError("The sum of segment times is out of range.")
    tolerance = 8 * num.EPSILON * num.nan_max(total, required_time)
    if required_time > total and required_time - total > tolerance:
        raise num.InputRangeError(
            "The total time must be at least the sum of the settling, acceleration and deceleration times."
        )
    constant_time = num.nan_max(0, total - required_time)
    # Summing half times avoids overflow and preserves the area denominator.
    effective_time = constant_time + acceleration / 2 + deceleration / 2
    if not num.is_finite(effective_time) or effective_time <= 0:
        raise num.InputRangeError("The effective rotation time must be finite and greater than 0.")
    angular_speed = num.div(angle, effective_time)
    revolutions_per_minute = angular_speed * (30 / math.pi)
    if (
        not num.is_finite(angular_speed)
        or not num.is_finite(revolutions_per_minute)
        or (angle > 0 and angular_speed == 0)
    ):
        raise num.InputRangeError("The peak angular speed is not finite.")
    return {
        "outputs": {
            "peakAngularSpeed": q("angularSpeed", angular_speed, "r/min"),
            "constantTime": q("time", constant_time, "s"),
        },
        "calculation": {
            "steps": [
                {
                    "label": "constant-speed time",
                    "expression": "tc = T - ts - ta - td",
                    "value": constant_time,
                    "unit": "s",
                },
                {
                    "label": "peak angular speed",
                    "expression": "omega = theta / (tc + ta/2 + td/2)",
                    "value": angular_speed,
                    "unit": "rad/s",
                },
            ]
        },
    }


# Derivation from THK's acceleration/constant/deceleration trapezoid areas.
register_formula(
    {
        "id": "motion.peak-speed-from-angular-timing.v1",
        "title": "회전 구간 시간에서 최대 회전속도",
        "titleEn": "Peak rotational speed from rotary move time",
        "domain": "모션 프로파일",
        "summary": "Back-calculates the peak angular velocity of a trapezoidal motion from the rotation angle magnitude and the total time including settling and acceleration and deceleration times.",
        "latex": r"\omega_p=\frac{\theta}{T-t_s-\frac12(t_a+t_d)}",
        "sourceIds": ["SRC-THK-ANGULAR-TIMING-01"],
        "assumptions": [
            "Starts and ends at standstill, with constant acceleration and constant deceleration. Settling time follows the end of rotation.",
            "The rotation angle is a non-negative magnitude excluding direction. Direction is controlled separately.",
            "The total time is at least the sum of the settling, acceleration and deceleration times. For a finite non-zero rotation, the acceleration and deceleration times must each be positive.",
            "Triangular velocity profiles (zero constant-velocity time) are included, but instantaneous velocity jumps are not.",
            "settlingTime defaults to 0, when totalTime is the motion time alone.",
        ],
        "contract": {
            "schemaVersion": "fa.calc.graph-port-contract.v1",
            "status": "complete",
            "inputGroups": [],
        },
        "inputs": {
            "angle": _quantity_descriptor("angle", "rad"),
            "totalTime": _quantity_descriptor("time", "s"),
            "settlingTime": {
                **_quantity_descriptor("time", "s"),
                "required": False,
                "default": {"kind": "literal", "value": 0},
            },
            "accelerationTime": _quantity_descriptor("time", "s"),
            "decelerationTime": _quantity_descriptor("time", "s"),
        },
        "outputs": {
            "peakAngularSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
            "constantTime": _quantity_descriptor("time", "s"),
        },
        "calculate": _peak_speed,
    }
)
