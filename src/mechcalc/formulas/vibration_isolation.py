"""Bending natural frequencies of a uniform beam by support condition, and vibration isolation
of a machine on springs: natural frequency, transmissibility and the mount stiffness for an
allowed transmitted force (Hicks, Handbook of Mechanical Engineering Calculations, sections
1 and 23)."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value
from ..verification_vibration_isolation import RECORDS
from .design_common import (
    STANDARD_GRAVITY,
    choice,
    contract,
    out,
    quantity,
    read,
    read_choice,
    result,
    shown,
    step,
    text_output,
)
from .helpers import register_formula

RESONANCE_BAND = 0.2  # the book's rule: a natural frequency within 20 % of the forcing one


def _source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _root(function: Any, low: float, high: float) -> float:
    for _ in range(200):
        middle = (low + high) / 2
        if (function(low) < 0) == (function(middle) < 0):
            low = middle
        else:
            high = middle
    return (low + high) / 2


def _mode_constants() -> dict[str, tuple[float, float, float]]:
    """C = (βL)² of the first three bending modes from the characteristic equations."""

    def roots(function: Any, guesses: list[float]) -> tuple[float, float, float]:
        found = [_root(function, g - 0.3, g + 0.3) ** 2 for g in guesses]
        return found[0], found[1], found[2]

    pi = math.pi
    return {
        "fixed-fixed": roots(
            lambda x: math.cos(x) * math.cosh(x) - 1, [1.5 * pi, 2.5 * pi, 3.5 * pi]
        ),  # fmt: skip
        "fixed-pinned": roots(
            lambda x: math.tan(x) - math.tanh(x), [1.25 * pi, 2.25 * pi, 3.25 * pi]
        ),  # fmt: skip
        "pinned-pinned": (pi**2, (2 * pi) ** 2, (3 * pi) ** 2),
        "fixed-free": roots(
            lambda x: math.cos(x) * math.cosh(x) + 1, [0.6 * pi, 1.5 * pi, 2.5 * pi]
        ),  # fmt: skip
    }


MODE_CONSTANTS = _mode_constants()
SUPPORTS = list(MODE_CONSTANTS)


def _excitation(inputs: dict[str, Any], required: bool) -> float | None:
    given = [n for n in ("excitationFrequency", "excitationSpeed") if inputs.get(n) is not None]
    if len(given) > 1:
        raise num.InputRangeError("Give excitationFrequency or excitationSpeed, not both.")
    if not given:
        if required:
            raise num.InputRangeError(
                "Give excitationFrequency, or excitationSpeed for a disturbance once per revolution."
            )
        return None
    if given == ["excitationFrequency"]:
        return read(inputs, "excitationFrequency", "frequency")
    return read(inputs, "excitationSpeed", "angularSpeed") / (2 * math.pi)


# --- vibration.beam-natural-frequency.v1 --------------------------------------------------


def _beam_frequency(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    support = read_choice(inputs, "supportCondition", SUPPORTS)
    span = read(inputs, "span", "length")
    modulus = read(inputs, "elasticModulus", "stress")
    inertia = read(inputs, "secondMomentOfArea", "secondMoment")
    if inputs.get("beamMass") is not None:
        if inputs.get("density") is not None or inputs.get("crossSectionArea") is not None:
            raise num.InputRangeError("Give beamMass, or density with crossSectionArea, not both.")
        per_length = read(inputs, "beamMass", "mass") / span
        mass_note = "m = beamMass/L"
    elif inputs.get("density") is not None and inputs.get("crossSectionArea") is not None:
        per_length = read(inputs, "density", "density") * read(inputs, "crossSectionArea", "area")
        mass_note = "m = ρ·A"
    else:
        raise num.InputRangeError(
            "Give beamMass (the mass of the span), or density with crossSectionArea."
        )
    root = math.sqrt(modulus * inertia / per_length) / (2 * math.pi * span**2)
    frequencies = [c * root for c in MODE_CONSTANTS[support]]
    outputs: dict[str, Any] = {}
    steps = [{"label": "massPerLength", "expression": mass_note, "value": per_length, "unit": "kg/m"}]  # fmt: skip
    for n, (c, f) in enumerate(zip(MODE_CONSTANTS[support], frequencies, strict=True), 1):
        outputs[f"naturalFrequencyMode{n}"] = out("frequency", f, "Hz")
        steps.append(step(f"naturalFrequencyMode{n}", f"f = {c:.4f}/(2π·L²)·√(E·I/m)", "frequency", f, "Hz"))  # fmt: skip
    trace = (
        f"{support}: f1 = {MODE_CONSTANTS[support][0]:.4f}/(2π·{shown('length', span, 'm')}²)"
        f"·√(E·I/m) = {shown('frequency', frequencies[0], 'Hz')}"
    )
    excitation = _excitation(inputs, required=False)
    if excitation is not None:
        ratio = excitation / frequencies[0]
        near = [
            n
            for n, f in enumerate(frequencies, 1)
            if abs(excitation - f) <= RESONANCE_BAND * excitation
        ]
        check = (
            f"within 20 % of mode {near[0]}: resonance risk"
            if near
            else "no mode within 20 % of the excitation"
        )
        outputs["excitationToFirstModeRatio"] = out("ratio", ratio, "1")
        outputs["resonanceCheck"] = text_value(check)
        steps.append(step("excitationToFirstModeRatio", "f_exc/f1", "ratio", ratio, "1"))
        trace += f"; f_exc = {shown('frequency', excitation, 'Hz')}: {check}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "vibration.beam-natural-frequency.v1",
        "keywords": [
            "고유진동수",
            "보 고유진동수",
            "굽힘 진동",
            "횡진동",
            "공진",
            "튜브 진동",
            "배관 진동",
            "외팔보 진동",
            "양단고정",
            "단순지지",
            "natural frequency",
            "beam vibration",
            "bending frequency",
            "transverse vibration",
            "resonance",
            "tube vibration",
            "cantilever frequency",
        ],
        "title": "보의 굽힘 고유진동수 (지지 조건별, 1~3차 모드)",
        "titleEn": "Transverse natural frequencies of a uniform beam by support condition",
        "domain": "구조·진동",
        "summary": "First three bending natural frequencies of a uniform beam, tube or shaft, f = C/(2π·L²)·√(E·I/m), with the mode constant C = (βL)² of the support condition (fixed-fixed 22.37, 61.67, 120.9; fixed-pinned 15.42, 49.97, 104.2; pinned-pinned 9.87, 39.48, 88.83; fixed-free 3.516, 22.03, 61.70) and m the mass per unit length; with a forcing frequency, whether it lies within 20 % of a mode.",
        "latex": r"f_n=\frac{C_n}{2\pi L^2}\sqrt{\frac{EI}{m}},\quad C_n=(\beta_nL)^2",
        "sourceIds": _source_ids("vibration.beam-natural-frequency.v1"),
        "assumptions": [
            "Uniform, slender beam in bending (Euler-Bernoulli): no added masses, no axial load, shear deformation and rotary inertia neglected; for short, deep beams the higher modes come out high.",
            "supportCondition: 'fixed-fixed' both ends clamped, 'fixed-pinned' one end clamped and the other hinged, 'pinned-pinned' both ends hinged (simply supported), 'fixed-free' a cantilever. Real supports lie between the ideal cases.",
            "The mass per length m is beamMass/span, or density × crossSectionArea; for a tube carrying liquid, add the liquid to beamMass. secondMomentOfArea I is about the bending axis (section.* formulas give it).",
            "With excitationFrequency, or excitationSpeed for a once-per-revolution force, a mode whose frequency differs from the forcing frequency by at most 20 % of it is reported as a resonance risk, the margin the handbook uses.",
        ],
        "contract": contract(),
        "inputs": {
            "supportCondition": choice(SUPPORTS),
            "span": quantity("length", "m"),
            "elasticModulus": quantity("stress", "Pa"),
            "secondMomentOfArea": quantity("secondMoment", "m⁴"),
            "beamMass": quantity("mass", "kg", required=False),
            "density": quantity("density", "kg/m³", required=False),
            "crossSectionArea": quantity("area", "m²", required=False),
            "excitationFrequency": quantity("frequency", "Hz", required=False),
            "excitationSpeed": quantity("angularSpeed", "rad/s", required=False),
        },
        "outputs": {
            "naturalFrequencyMode1": quantity("frequency", "Hz"),
            "naturalFrequencyMode2": quantity("frequency", "Hz"),
            "naturalFrequencyMode3": quantity("frequency", "Hz"),
            "excitationToFirstModeRatio": quantity("ratio", "1", required=False),
            "resonanceCheck": {**text_output(), "required": False},
        },
        "calculate": _beam_frequency,
    }
)


# --- vibration.isolation-transmissibility.v1 ----------------------------------------------


def _transmissibility(ratio: float, damping: float) -> float:
    damping_term = (2 * damping * ratio) ** 2
    return math.sqrt((1 + damping_term) / ((1 - ratio**2) ** 2 + damping_term))


def _ratio_for(target: float, damping: float) -> float:
    """Frequency ratio r > √2 at which the transmissibility equals ``target`` (< 1)."""
    t2, z2 = target**2, damping**2
    b = 4 * z2 * t2 - 2 * t2 - 4 * z2
    x = (-b + math.sqrt(b * b - 4 * t2 * (t2 - 1))) / (2 * t2)
    return math.sqrt(x)


def _mount_stiffness(inputs: dict[str, Any]) -> tuple[float | None, str | None]:
    if inputs.get("stiffnessPerMount") is not None:
        if inputs.get("totalStiffness") is not None:
            raise num.InputRangeError("Give totalStiffness or stiffnessPerMount, not both.")
        if inputs.get("mountCount") is None:
            raise num.InputRangeError("stiffnessPerMount needs mountCount.")
        count = read(inputs, "mountCount", "count")
        return read(inputs, "stiffnessPerMount", "linearStiffness") * count, "k = n·k_mount"
    if inputs.get("totalStiffness") is not None:
        return read(inputs, "totalStiffness", "linearStiffness"), "k (given)"
    return None, None


def _isolation(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    excitation = _excitation(inputs, required=True)
    assert excitation is not None
    damping = 0.0
    if inputs.get("dampingRatio") is not None:
        damping = read(inputs, "dampingRatio", "ratio", minimum="non-negative")
        if damping >= 1:
            raise num.InputRangeError("dampingRatio must be at least 0 and below 1.")
    mass = None if inputs.get("supportedMass") is None else read(inputs, "supportedMass", "mass")
    count = None if inputs.get("mountCount") is None else read(inputs, "mountCount", "count")
    if count is not None and (count != int(count)):
        raise num.InputRangeError("mountCount must be a whole number.")
    stiffness, stiffness_note = _mount_stiffness(inputs)
    force = None if inputs.get("disturbingForce") is None else read(inputs, "disturbingForce", "force")  # fmt: skip

    outputs: dict[str, Any] = {}
    steps: list[dict[str, Any]] = []
    parts: list[str] = []

    # Analysis: the mounts are known.
    natural = None
    if stiffness is not None:
        if inputs.get("staticDeflection") is not None:
            raise num.InputRangeError("Give the mount stiffness or staticDeflection, not both.")
        if mass is None:
            raise num.InputRangeError("The mount stiffness needs supportedMass.")
        natural = math.sqrt(stiffness / mass) / (2 * math.pi)
        deflection = mass * STANDARD_GRAVITY / stiffness
        steps.append(step("naturalFrequency", f"fn = √(k/m)/(2π), {stiffness_note}", "frequency", natural, "Hz"))  # fmt: skip
    elif inputs.get("staticDeflection") is not None:
        deflection = read(inputs, "staticDeflection", "length")
        natural = math.sqrt(STANDARD_GRAVITY / deflection) / (2 * math.pi)
        steps.append(step("naturalFrequency", "fn = √(g/δst)/(2π)", "frequency", natural, "Hz"))
    if natural is not None:
        ratio = excitation / natural
        transmissibility = _transmissibility(ratio, damping)
        region = (
            "isolating (r > √2)"
            if ratio > math.sqrt(2)
            else "amplifying (r ≤ √2): the mounts make the transmitted force larger"
        )
        outputs |= {
            "naturalFrequency": out("frequency", natural, "Hz"),
            "staticDeflection": out("length", deflection, "mm"),
            "frequencyRatio": out("ratio", ratio, "1"),
            "transmissibility": out("ratio", transmissibility, "1"),
            "isolationRegion": text_value(region),
        }
        steps += [
            step("frequencyRatio", "r = f/fn", "ratio", ratio, "1"),
            step(
                "transmissibility",
                "T = √((1+(2ζr)²)/((1-r²)²+(2ζr)²))",
                "ratio",
                transmissibility,
                "1",
            ),  # fmt: skip
        ]
        if transmissibility < 1:
            outputs["isolationEfficiency"] = out("ratio", 1 - transmissibility, "1")
            steps.append(step("isolationEfficiency", "1 - T", "ratio", 1 - transmissibility, "1"))
        if force is not None:
            outputs["transmittedForce"] = out("force", transmissibility * force, "N")
            steps.append(step("transmittedForce", "F_T = T·F", "force", transmissibility * force, "N"))  # fmt: skip
        parts.append(
            f"fn = {shown('frequency', natural, 'Hz')}, r = {ratio:.4g}, T = {transmissibility:.4g}"
        )

    # Design: the mounts that give a target transmissibility.
    target = None
    if inputs.get("targetTransmissibility") is not None:
        if inputs.get("allowedTransmittedForce") is not None:
            raise num.InputRangeError(
                "Give targetTransmissibility or allowedTransmittedForce, not both."
            )
        target = read(inputs, "targetTransmissibility", "ratio")
    elif inputs.get("allowedTransmittedForce") is not None:
        if force is None:
            raise num.InputRangeError("allowedTransmittedForce needs disturbingForce.")
        target = read(inputs, "allowedTransmittedForce", "force") / force
    if target is not None:
        if target >= 1:
            raise num.InputRangeError(
                "The target transmissibility must be below 1: springs reduce the transmitted force only above resonance."
            )
        ratio = _ratio_for(target, damping)
        required = excitation / ratio
        required_deflection = STANDARD_GRAVITY / (2 * math.pi * required) ** 2
        outputs["requiredNaturalFrequency"] = out("frequency", required, "Hz")
        outputs["requiredStaticDeflection"] = out("length", required_deflection, "mm")
        steps += [
            step(
                "requiredNaturalFrequency", "fn = f/r, T(r) = target", "frequency", required, "Hz"
            ),
            step(
                "requiredStaticDeflection", "δst = g/(2π·fn)²", "length", required_deflection, "mm"
            ),  # fmt: skip
        ]
        parts.append(f"target T = {target:.4g}: fn ≤ {shown('frequency', required, 'Hz')}")
        if mass is not None:
            total = mass * (2 * math.pi * required) ** 2
            outputs["requiredSpringRate"] = out("linearStiffness", total, "N/mm")
            steps.append(step("requiredSpringRate", "k = m·(2π·fn)²", "linearStiffness", total, "N/mm"))  # fmt: skip
            parts.append(f"k ≤ {shown('linearStiffness', total, 'N/mm')}")
            if count is not None:
                outputs["requiredSpringRatePerMount"] = out(
                    "linearStiffness", total / count, "N/mm"
                )
                steps.append(step("requiredSpringRatePerMount", "k/n", "linearStiffness", total / count, "N/mm"))  # fmt: skip
    if natural is None and target is None:
        raise num.InputRangeError(
            "Give the mounts (totalStiffness or stiffnessPerMount with supportedMass, or "
            "staticDeflection) to check them, or targetTransmissibility or "
            "allowedTransmittedForce to size them."
        )
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "vibration.isolation-transmissibility.v1",
        "keywords": [
            "방진",
            "방진 스프링",
            "방진고무",
            "방진 마운트",
            "진동 절연",
            "전달률",
            "진동 전달률",
            "절연 효율",
            "정적 처짐",
            "기초 진동",
            "vibration isolation",
            "isolator",
            "isolation mount",
            "transmissibility",
            "isolation efficiency",
            "static deflection",
            "spring mount",
            "anti-vibration",
        ],
        "title": "방진: 스프링 위 고유진동수, 진동 전달률과 필요 스프링 강성",
        "titleEn": "Vibration isolation: natural frequency, transmissibility and mount stiffness",
        "domain": "구조·진동",
        "summary": "A machine on springs or elastic mounts: the natural frequency from the stiffness and mass, fn = √(k/m)/(2π), or from the static deflection, fn = √(g/δ)/(2π); the force transmissibility T = √((1 + (2ζr)²)/((1 - r²)² + (2ζr)²)) at r = f/fn (1/(r² - 1) undamped), the isolation efficiency 1 - T and the transmitted force; or, for an allowed transmitted force, the natural frequency, static deflection and spring stiffness (total and per mount) that give it.",
        "latex": r"f_n=\frac{1}{2\pi}\sqrt{\frac{k}{m}}=\frac{1}{2\pi}\sqrt{\frac{g}{\delta_{st}}},\quad T=\sqrt{\frac{1+(2\zeta r)^2}{(1-r^2)^2+(2\zeta r)^2}},\quad r=\frac{f}{f_n}",
        "sourceIds": _source_ids("vibration.isolation-transmissibility.v1"),
        "assumptions": [
            "Single degree of freedom: the machine moves only vertically (or along the one direction considered) on mounts that share the load equally, on a rigid foundation, under a sinusoidal force at one frequency.",
            "Give excitationFrequency, or excitationSpeed for a force once per revolution (unbalance). For a reciprocating machine or a gear mesh, give the frequency of the disturbing order instead.",
            "To check mounts, give totalStiffness, or stiffnessPerMount with mountCount, together with supportedMass; or staticDeflection under the machine's weight. To size them, give targetTransmissibility, or allowedTransmittedForce with disturbingForce; the stiffness needs supportedMass and the stiffness per mount mountCount.",
            "dampingRatio ζ of the mounts is used when given (steel springs about 0.005, rubber 0.02 to 0.1); without it the mount is undamped, which slightly understates the transmissibility well above resonance.",
            "Isolation needs r > √2; the machine passes through resonance while starting and stopping, which is not checked here.",
        ],
        "contract": contract(),
        "inputs": {
            "excitationFrequency": quantity("frequency", "Hz", required=False),
            "excitationSpeed": quantity("angularSpeed", "rad/s", required=False),
            "supportedMass": quantity("mass", "kg", required=False),
            "totalStiffness": quantity("linearStiffness", "N/m", required=False),
            "stiffnessPerMount": quantity("linearStiffness", "N/m", required=False),
            "mountCount": quantity("count", "1", required=False),
            "staticDeflection": quantity("length", "m", required=False),
            "dampingRatio": quantity("ratio", "1", required=False),
            "disturbingForce": quantity("force", "N", required=False),
            "targetTransmissibility": quantity("ratio", "1", required=False),
            "allowedTransmittedForce": quantity("force", "N", required=False),
        },
        "outputs": {
            "naturalFrequency": quantity("frequency", "Hz", required=False),
            "staticDeflection": quantity("length", "m", required=False),
            "frequencyRatio": quantity("ratio", "1", required=False),
            "transmissibility": quantity("ratio", "1", required=False),
            "isolationEfficiency": quantity("ratio", "1", required=False),
            "isolationRegion": {**text_output(), "required": False},
            "transmittedForce": quantity("force", "N", required=False),
            "requiredNaturalFrequency": quantity("frequency", "Hz", required=False),
            "requiredStaticDeflection": quantity("length", "m", required=False),
            "requiredSpringRate": quantity("linearStiffness", "N/m", required=False),
            "requiredSpringRatePerMount": quantity("linearStiffness", "N/m", required=False),
        },
        "calculate": _isolation,
    }
)
