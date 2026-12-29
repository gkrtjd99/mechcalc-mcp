"""Verification records for the transverse natural frequencies of a uniform beam by support
condition and for vibration isolation on springs (transmissibility). The equations and worked
examples were checked in Hicks's handbook."""

from __future__ import annotations

from typing import Any

HICKS = "T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2nd ed., McGraw-Hill, 2006"
HICKS_ID = "SRC-HICKS-MEC-2006-01"


def _at(where: str) -> dict[str, str]:
    return {"sourceId": HICKS_ID, "locator": f"{HICKS}, {where}"}


RECORDS: dict[str, dict[str, Any]] = {
    "vibration.beam-natural-frequency.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Euler-Bernoulli bending frequencies f = C/(2π·L²)·√(E·I/m) with the mode constants C = (βL)² of the book's table (both ends clamped 22.37, 61.67, 120.9; clamped-hinged 15.42, 49.97, 104.2; both hinged 9.87, 39.48, 88.8), used here to more digits from the roots of the characteristic equations; the clamped-free (cantilever) constants 3.516, 22.03, 61.70 are not in the book's table and come from the root of cos βL·cosh βL = -1, checked by hand. Reproduces the book's air-heater tube (2 in by 1.84 in steel tube, 13.5 ft between clamped ends, 1.67 lb/ft): 18.16 and 50.07 Hz against the printed 18.2 and 50.2 Hz, with E = 29e6 psi, the steel modulus that the book's constant 90 in fn = 90·C·√(do⁴ - di⁴)/(L²·√M) corresponds to (30e6 psi would give 91.3). The 20 % proximity rule for a forcing frequency is the book's.",
        "sourceLocators": [
            _at(
                "section 'Tube bundle vibration and noise determination in HRSGs', pp. 1.22-1.24 (mode constants, fn and the 20 percent rule)"
            ),
        ],
        "applicability": [
            "Uniform, slender (Euler-Bernoulli) beams, tubes and shafts in bending",
            "Ideal clamped, hinged or free ends",
        ],
        "limitations": [
            "Added masses, axial load, shear deformation and rotary inertia are not included",
            "Real supports are less ideal than clamped or hinged, so the frequencies lie between the cases",
        ],
        "goldenTests": [
            "test_beam_natural_frequency_tube_book_example",
            "test_beam_natural_frequency_supports_and_units",
            "test_beam_natural_frequency_input_errors",
        ],
    },
    "vibration.isolation-transmissibility.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Natural frequency on the mounts fn = √(k/m)/(2π) = √(g/δst)/(2π); force transmissibility of a single-degree-of-freedom mount T = √((1 + (2ζr)²)/((1 - r²)² + (2ζr)²)) with r = f/fn, which is the book's undamped 1/(r² - 1) above resonance when ζ = 0; and the mount stiffness for a target transmissibility from the same relation solved for r. The book's machine (4000 lb on six springs, 1200 lb disturbing force at 2000 cpm, 20 lb transmitted) is worked with its own equations: fn = 4.27 Hz and 1240 lb/in per spring. The printed 4.339 Hz and 128.1 lb/in do not satisfy those equations (128.1 lb/in per spring gives fn = 1.37 Hz), so the test uses the consistent values.",
        "sourceLocators": [
            _at(
                "section 'Spring support of machinery to control vibration forces', pp. 23.13-23.14"
            ),
        ],
        "applicability": [
            "Machines on springs or elastic mounts that move in one direction (single degree of freedom)",
            "Rigid foundation and a sinusoidal disturbing force at one frequency",
        ],
        "limitations": [
            "Rocking modes, foundation flexibility and the passage through resonance at start-up are not modelled",
            "The damping ratio of the mounts must be supplied; the undamped result is used without it",
        ],
        "goldenTests": [
            "test_isolation_spring_support_book_example",
            "test_isolation_analysis_with_damping_and_units",
            "test_isolation_input_errors",
        ],
    },
}
