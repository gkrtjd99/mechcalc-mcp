"""RMS force over a duty cycle."""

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
        raise num.InputRangeError(
            "Each segment time must be at least 0, and the total cycle time must be greater than 0."
        )
    active_time = durations[0] + durations[1] + durations[2]
    if not num.is_finite(active_time) or active_time <= 0:
        raise num.InputRangeError(
            "The sum of the three segment times must be a finite positive number."
        )
    # Tolerate only floating-point accumulation noise, e.g. 0.1+0.2+0.3.
    tolerance = 8 * num.EPSILON * num.nan_max(cycle, active_time)
    if active_time > cycle and active_time - cycle > tolerance:
        raise num.InputRangeError(
            "The total cycle time must be at least the sum of the acceleration, constant-speed and deceleration times."
        )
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
        raise num.InputRangeError("The RMS thrust is not finite.")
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
        "summary": "Calculates the time-weighted RMS thrust from the constant thrust in the acceleration, constant-speed and deceleration segments and the total cycle time.",
        "latex": r"F_{\mathrm{rms}}=\sqrt{\frac{F_a^2t_a+F_c^2t_c+F_d^2t_d}{T}}",
        "sourceIds": ["SRC-THK-RMS-THRUST-01"],
        "assumptions": [
            "Thrust in each of the acceleration, constant-speed and deceleration segments is constant, and the sign of the force direction is accounted for by squaring.",
            "Thrust is zero during dwell time outside the three segments. This equation cannot be used if thrust is present at standstill.",
            "The total period is at least the sum of the segment times, and the sum of the three segments must be greater than zero.",
            "The result is the RMS value of force (N), not torque. Check the motor's continuous rated thrust and speed conditions separately.",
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
