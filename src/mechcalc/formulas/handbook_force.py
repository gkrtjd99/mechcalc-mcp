"""RMS force over a duty cycle."""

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


def _hypot(*values):
    """Euclidean norm with max scaling and Kahan summation, so results are reproducible."""
    if not values:
        return 0.0
    magnitudes = []
    one_is_nan = False
    largest = 0.0
    for value in values:
        magnitude = abs(float(value))
        magnitudes.append(magnitude)
        if magnitude != magnitude:
            one_is_nan = True
        elif magnitude > largest:
            largest = magnitude
    if largest == math.inf:
        return math.inf
    if one_is_nan:
        return math.nan
    if largest == 0:
        return 0.0
    total = 0.0
    compensation = 0.0
    for magnitude in magnitudes:
        n = magnitude / largest
        summand = n * n - compensation
        preliminary = total + summand
        compensation = (preliminary - total) - summand
        total = preliminary
    return math.sqrt(total) * largest


def _cycle_rms_force(inputs, _context=None):
    forces = [
        qv(inputs, "accelerationForce", "force"),
        qv(inputs, "constantForce", "force"),
        qv(inputs, "decelerationForce", "force"),
    ]
    durations = [
        qv(inputs, "accelerationTime", "time"),
        qv(inputs, "constantTime", "time"),
        qv(inputs, "decelerationTime", "time"),
    ]
    cycle = qv(inputs, "cycleTime", "time")
    if cycle <= 0 or any(duration < 0 for duration in durations):
        raise num.InputRangeError("각 구간 시간은 0 이상, 전체 주기는 0보다 커야 합니다.")
    active_time = durations[0] + durations[1] + durations[2]
    if not num.is_finite(active_time) or active_time <= 0:
        raise num.InputRangeError("세 구간 시간의 합은 유한한 양수여야 합니다.")
    # Tolerate only floating-point accumulation noise, e.g. 0.1+0.2+0.3.
    tolerance = 8 * num.EPSILON * num.nan_max(cycle, active_time)
    if active_time > cycle and active_time - cycle > tolerance:
        raise num.InputRangeError("전체 주기는 가속·등속·감속 구간 시간의 합 이상이어야 합니다.")
    # Form weighted components without squaring large forces or dividing a
    # subnormal duration directly by a huge cycle; hypot rescales internally.
    cycle_root = num.sqrt(cycle)
    components = [
        abs(force) * num.div(num.sqrt(durations[i]), cycle_root) for i, force in enumerate(forces)
    ]
    result = _hypot(*components)
    has_nonzero_contribution = any(
        force != 0 and durations[i] > 0 for i, force in enumerate(forces)
    )
    if not num.is_finite(result) or (has_nonzero_contribution and result == 0):
        raise num.InputRangeError("실효 추력 결과를 유한한 값으로 표현할 수 없습니다.")
    return {
        "outputs": {"rmsForce": q("force", result, "N")},
        "calculation": {
            "steps": [
                {
                    "label": "cycle RMS thrust",
                    "expression": "sqrt((Fa² ta + Fc² tc + Fd² td) / T)",
                    "value": result,
                    "unit": "N",
                }
            ],
        },
    }


# THK linear-motor technical data: time-weighted mean-square thrust over
# the complete cycle. This model explicitly excludes nonzero dwell force.
register_formula(
    {
        "id": "mechanics.cycle-rms-force.v1",
        "title": "세 구간 추력의 실효값",
        "titleEn": "RMS thrust over three segments",
        "domain": "공통 역학",
        "summary": "가속·등속·감속 구간의 일정 추력과 전체 주기로 시간가중 실효 추력을 계산합니다.",
        "latex": r"F_{\mathrm{rms}}=\sqrt{\frac{F_a^2t_a+F_c^2t_c+F_d^2t_d}{T}}",
        "sourceIds": ["SRC-THK-RMS-THRUST-01"],
        "assumptions": [
            "가속·등속·감속 각 구간의 추력은 일정하며 힘 방향의 부호는 제곱해 반영합니다.",
            "세 구간 외의 대기 시간에 추력은 0입니다. 정지 중 추력이 있으면 이 식을 사용할 수 없습니다.",
            "전체 주기는 각 구간 시간의 합 이상이며, 세 구간의 합은 0보다 커야 합니다.",
            "결과는 힘(N)의 실효값이며 토크가 아닙니다. 모터의 연속 정격 추력과 속도 조건은 별도로 확인합니다.",
        ],
        "contract": {
            "schemaVersion": "fa.calc.graph-port-contract.v1",
            "status": "complete",
            "inputGroups": [],
        },
        "inputs": {
            "accelerationForce": _quantity_descriptor("force", "N"),
            "constantForce": _quantity_descriptor("force", "N"),
            "decelerationForce": _quantity_descriptor("force", "N"),
            "accelerationTime": _quantity_descriptor("time", "s"),
            "constantTime": _quantity_descriptor("time", "s"),
            "decelerationTime": _quantity_descriptor("time", "s"),
            "cycleTime": _quantity_descriptor("time", "s"),
        },
        "outputs": {"rmsForce": _quantity_descriptor("force", "N")},
        "calculate": _cycle_rms_force,
    }
)
