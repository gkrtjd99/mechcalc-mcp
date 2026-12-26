"""Peak speed from an angular move's timing."""

from __future__ import annotations

import math

from .. import numeric as num
from ..registry import register_formula
from .helpers import q, qv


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
        raise num.InputRangeError("회전각과 구간 시간은 0 이상, 전체 시간은 0보다 커야 합니다.")
    if angle > 0 and (acceleration == 0 or deceleration == 0):
        raise num.InputRangeError(
            "움직이는 정지-정지 구간은 가속 및 감속 시간이 각각 양수여야 합니다."
        )
    required_time = settling + acceleration + deceleration
    if not num.is_finite(required_time):
        raise num.InputRangeError("구간 시간 합이 표현 범위를 초과했습니다.")
    tolerance = 8 * num.EPSILON * num.nan_max(total, required_time)
    if required_time > total and required_time - total > tolerance:
        raise num.InputRangeError("전체 시간은 정착·가속·감속 시간의 합 이상이어야 합니다.")
    constant_time = num.nan_max(0, total - required_time)
    # Summing half times avoids overflow and preserves the area denominator.
    effective_time = constant_time + acceleration / 2 + deceleration / 2
    if not num.is_finite(effective_time) or effective_time <= 0:
        raise num.InputRangeError("유효 회전 시간이 0보다 큰 유한한 수여야 합니다.")
    angular_speed = num.div(angle, effective_time)
    revolutions_per_minute = angular_speed * (30 / math.pi)
    if (
        not num.is_finite(angular_speed)
        or not num.is_finite(revolutions_per_minute)
        or (angle > 0 and angular_speed == 0)
    ):
        raise num.InputRangeError("최대 각속도를 유한하게 표현할 수 없습니다.")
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
        "summary": "회전각 크기와 정착·가감속 시간을 포함한 전체 시간으로 사다리꼴 운동의 최고 각속도를 역산합니다.",
        "latex": r"\omega_p=\frac{\theta}{T-t_s-\frac12(t_a+t_d)}",
        "sourceIds": ["SRC-THK-ANGULAR-TIMING-01"],
        "assumptions": [
            "정지에서 시작해 정지하며, 가속과 감속은 각각 일정합니다. 정착 시간은 회전이 종료된 후입니다.",
            "회전각은 방향을 제외한 음이 아닌 크기입니다. 방향은 별도로 제어합니다.",
            "전체 시간은 정착·가속·감속 시간의 합 이상입니다. 유한한 0이 아닌 회전에는 가속·감속 시간이 각각 양수여야 합니다.",
            "삼각형 속도 프로파일(등속 시간 0)은 포함하지만 순간적인 속도 점프는 포함하지 않습니다.",
        ],
        "contract": {
            "schemaVersion": "fa.calc.graph-port-contract.v1",
            "status": "complete",
            "inputGroups": [],
        },
        "inputs": {
            "angle": _quantity_descriptor("angle", "rad"),
            "totalTime": _quantity_descriptor("time", "s"),
            "settlingTime": _quantity_descriptor("time", "s"),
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
