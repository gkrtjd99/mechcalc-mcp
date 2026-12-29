"""Single-degree-of-freedom response to motion forces: peak deflection when a force is applied
suddenly, residual vibration after an acceleration phase, and the time it takes to settle.

These answer "will the frame shake when the axis starts and stops": the axis's inertial force
m·a acts on the frame's stiffness k, and the frame rings at its natural frequency."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from .design_common import (
    contract,
    keywords,
    optional_quantity,
    out,
    quantity,
    read,
    read_optional,
    result,
    shown,
    source_ids,
    step,
)
from .helpers import register_formula

SDOF = (
    "The frame is treated as one spring k with one mass, vibrating in one direction at one "
    "natural frequency. Higher modes, other directions and the controller are not modelled."
)


def _damping(inputs: dict[str, Any], fallback: float | None) -> float:
    zeta = (
        read(inputs, "dampingRatio", "ratio", minimum="non-negative")
        if fallback is None
        else read_optional(inputs, "dampingRatio", "ratio", fallback)
    )
    if not 0 <= zeta < 1:
        raise num.InputRangeError("dampingRatio must be at least 0 and below 1 (for example 0.03).")
    return zeta


# --- vibration.step-force-response.v1 ----------------------------------------------------


def _step_response(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    force = abs(read(inputs, "force", "force", minimum="any"))
    k = read(inputs, "stiffness", "linearStiffness")
    zeta = _damping(inputs, 0.0)
    static = force / k
    amplification = 1 + math.exp(-zeta * math.pi / math.sqrt(1 - zeta**2))
    peak = static * amplification
    outputs = {
        "staticDeflection": out("length", static, "mm"),
        "peakDeflection": out("length", peak, "mm"),
        "dynamicAmplification": out("ratio", amplification, "1"),
    }
    steps = [
        step("staticDeflection", "F/k", "length", static, "mm"),
        step("dynamicAmplification", "1 + exp(−ζπ/√(1−ζ²))", "ratio", amplification, "1"),
        step("peakDeflection", "F/k · amplification", "length", peak, "mm"),
    ]
    trace = f"F/k = {shown('length', static, 'mm')} × {amplification:.5g} = {shown('length', peak, 'mm')}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "vibration.step-force-response.v1",
        "keywords": keywords("vibration.step-force-response.v1"),
        "title": "급가속 시 프레임 최대 변위 (계단 하중 응답)",
        "titleEn": "Peak deflection under a suddenly applied force (step response)",
        "domain": "구조·진동",
        "summary": "Static and peak deflection of a spring–mass frame when a constant force, such as an axis's inertial force at the start of acceleration, is applied suddenly; up to twice the static deflection.",
        "latex": r"\delta_{\mathrm{st}}=\frac{F}{k},\quad \delta_{\max}=\frac{F}{k}\left(1+e^{-\zeta\pi/\sqrt{1-\zeta^2}}\right)\ \le\ \frac{2F}{k}",
        "sourceIds": source_ids("vibration.step-force-response.v1"),
        "assumptions": [
            SDOF,
            "The force rises instantly and then stays constant, the worst case; a force that ramps up over several vibration periods gives close to the static deflection.",
            "force is the reaction of the moving mass, m·a, at the point where stiffness k is measured. dampingRatio defaults to 0, which gives the upper bound 2F/k.",
        ],
        "contract": contract(),
        "inputs": {
            "force": quantity("force", "N"),
            "stiffness": quantity("linearStiffness", "N/m"),
            "dampingRatio": optional_quantity("ratio", "1", 0),
        },
        "outputs": {
            "staticDeflection": quantity("length", "m"),
            "peakDeflection": quantity("length", "m"),
            "dynamicAmplification": quantity("ratio", "1"),
        },
        "calculate": _step_response,
    }
)


# --- vibration.residual-after-pulse.v1 ---------------------------------------------------


def _residual(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    # The force and stiffness set only the amplitude; the timing needs neither.
    given = [inputs.get(n) is not None for n in ("force", "stiffness")]
    if given[0] != given[1]:
        missing = "stiffness" if given[0] else "force"
        raise num.InputRangeError(
            f"The amplitude needs force and stiffness together: give {missing} too, or leave "
            "out both for the periods in the pulse and the next quiet duration."
        )
    fn = read(inputs, "naturalFrequency", "frequency")
    duration = read(inputs, "pulseDuration", "time")
    periods = fn * duration
    quiet = math.ceil(periods - 1e-9) / fn
    if not given[0]:
        outputs = {
            "periodsInPulse": out("ratio", periods, "1"),
            "nextQuietDuration": out("time", quiet, "s"),
        }
        steps = [
            step("periodsInPulse", "fn·T", "ratio", periods, "1"),
            step("nextQuietDuration", "⌈fn·T⌉/fn", "time", quiet, "s"),
        ]
        trace = f"fn·T = {periods:.5g}; next quiet duration = {shown('time', quiet, 's')}"
        return result(outputs, steps, trace)
    force = abs(read(inputs, "force", "force", minimum="any"))
    k = read(inputs, "stiffness", "linearStiffness")
    static = force / k
    amplitude = 2 * static * abs(math.sin(math.pi * periods))
    outputs = {
        "residualAmplitude": out("length", amplitude, "mm"),
        "staticDeflection": out("length", static, "mm"),
        "periodsInPulse": out("ratio", periods, "1"),
        "nextQuietDuration": out("time", quiet, "s"),
    }
    steps = [
        step("staticDeflection", "F/k", "length", static, "mm"),
        step("periodsInPulse", "fn·T", "ratio", periods, "1"),
        step("residualAmplitude", "2·(F/k)·|sin(π·fn·T)|", "length", amplitude, "mm"),
        step("nextQuietDuration", "⌈fn·T⌉/fn", "time", quiet, "s"),
    ]
    trace = (
        f"X = 2·{shown('length', static, 'mm')}·|sin(π·{periods:.5g})| = "
        f"{shown('length', amplitude, 'mm')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "vibration.residual-after-pulse.v1",
        "keywords": keywords("vibration.residual-after-pulse.v1"),
        "title": "가감속 후 잔류 진동 진폭",
        "titleEn": "Residual vibration amplitude after an acceleration phase",
        "domain": "구조·진동",
        "summary": "Amplitude a frame keeps ringing with after a constant force acts for a set time, such as an axis's acceleration or deceleration phase, and the next phase duration that leaves no residual vibration.",
        "latex": r"X=2\frac{F}{k}\left|\sin\left(\pi f_nT\right)\right|,\quad X=0\ \text{when}\ f_nT=1,2,3,\dots",
        "sourceIds": source_ids("vibration.residual-after-pulse.v1"),
        "assumptions": [
            SDOF,
            "A rectangular force pulse: constant force m·a for pulseDuration T, then zero, as in the constant-acceleration phase of a trapezoidal move. S-curve (jerk-limited) profiles excite less.",
            "Damping during the pulse is ignored, which slightly overestimates the amplitude. The residual amplitude then decays as described by vibration.settling-time.v1.",
            "nextQuietDuration is the shortest phase at least as long as T that is a whole number of vibration periods; real frequencies are uncertain, so treat it as a tuning direction rather than an exact setting.",
            "force and stiffness are optional together: without them periodsInPulse and nextQuietDuration are given, and residualAmplitude and staticDeflection, which need both, are left out.",
        ],
        "contract": contract(),
        "inputs": {
            "force": quantity("force", "N", required=False),
            "stiffness": quantity("linearStiffness", "N/m", required=False),
            "naturalFrequency": quantity("frequency", "Hz"),
            "pulseDuration": quantity("time", "s"),
        },
        "outputs": {
            "residualAmplitude": quantity("length", "m", required=False),
            "staticDeflection": quantity("length", "m", required=False),
            "periodsInPulse": quantity("ratio", "1"),
            "nextQuietDuration": quantity("time", "s"),
        },
        "calculate": _residual,
    }
)


# --- vibration.settling-time.v1 ----------------------------------------------------------


def _settling(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    start = read(inputs, "initialAmplitude", "length")
    tolerance = read(inputs, "tolerance", "length")
    fn = read(inputs, "naturalFrequency", "frequency")
    zeta = _damping(inputs, None)
    if zeta == 0:
        raise num.InputRangeError("dampingRatio must be above 0; an undamped frame never settles.")
    rate = zeta * 2 * math.pi * fn
    settling = max(0.0, math.log(start / tolerance) / rate)
    damped = fn * math.sqrt(1 - zeta**2)
    outputs = {
        "settlingTime": out("time", settling, "s"),
        "dampedFrequency": out("frequency", damped, "Hz"),
    }
    steps = [
        step("decay rate ζ·ωn (1/s)", "ζ·2π·fn", "frequency", rate, "Hz"),
        step("settlingTime", "ln(A0/Atol)/(ζ·ωn)", "time", settling, "s"),
        step("dampedFrequency", "fn·√(1−ζ²)", "frequency", damped, "Hz"),
    ]
    trace = (
        f"t = ln({shown('length', start, 'mm')}/{shown('length', tolerance, 'mm')})/"
        f"({zeta:g}·2π·{shown('frequency', fn, 'Hz')}) = {shown('time', settling, 's')}"
    )
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "vibration.settling-time.v1",
        "keywords": keywords("vibration.settling-time.v1"),
        "title": "진동 감쇠 안정 시간",
        "titleEn": "Settling time of a decaying vibration",
        "domain": "구조·진동",
        "summary": "Time for a lightly damped vibration to decay from a starting amplitude to a tolerance, with the damped natural frequency.",
        "latex": r"x(t)=A_0e^{-\zeta\omega_nt},\quad t_s=\frac{\ln(A_0/A_{\mathrm{tol}})}{\zeta\,\omega_n},\quad \omega_n=2\pi f_n,\quad f_d=f_n\sqrt{1-\zeta^2}",
        "sourceIds": source_ids("vibration.settling-time.v1"),
        "assumptions": [
            SDOF,
            "Viscous damping with a constant dampingRatio; the envelope decays exponentially at the rate ζ·ωn (1/s).",
            "dampingRatio is rarely known before testing. For orientation, DOE-STD-1020 lists 0.02–0.04 for welded and friction-bolted metal structures and 0.04–0.07 for bearing-bolted ones at low to moderate response; small vibrations of a machine frame are often damped less. Treat any value you assume as an assumption and confirm it by a tap test.",
            "Returns 0 when the starting amplitude is already within the tolerance.",
        ],
        "contract": contract(),
        "inputs": {
            "initialAmplitude": quantity("length", "m"),
            "tolerance": quantity("length", "m"),
            "naturalFrequency": quantity("frequency", "Hz"),
            "dampingRatio": quantity("ratio", "1"),
        },
        "outputs": {
            "settlingTime": quantity("time", "s"),
            "dampedFrequency": quantity("frequency", "Hz"),
        },
        "calculate": _settling,
    }
)
