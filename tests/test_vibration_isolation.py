"""Beam natural frequencies and vibration isolation, checked against the worked examples of
Hicks, Handbook of Mechanical Engineering Calculations (2nd ed.), and by hand."""

from __future__ import annotations

import math

import mechcalc.formulas.vibration_isolation  # noqa: F401 - registers the formulas
from mechcalc import engine
from mechcalc.formulas.vibration_isolation import MODE_CONSTANTS

BEAM = "vibration.beam-natural-frequency.v1"
ISOLATION = "vibration.isolation-transmissibility.v1"
LBF_IN = 4.4482216152605 / 0.0254
G0 = 9.80665


def inp(value, unit="1"):
    return {"value": value, "unit": unit, "source": "user_message"}


def txt(value):
    return {"value": value, "source": "user_message"}


def run(formula, **inputs):
    result = engine.evaluate(formula, inputs)
    assert result["status"] == "ok", result
    return {name: out["value"] for name, out in result["artifact"]["outputs"].items()}


def rejected(formula, **inputs):
    result = engine.evaluate(formula, inputs)
    assert result["status"] == "error", result
    return result["message"]


def test_beam_natural_frequency_tube_book_example():
    # Hicks pp. 1.22-1.23: steel tube 2 in OD, 1.84 in ID, 13.5 ft between clamped ends,
    # 1.67 lb/ft. The book's constant 90 corresponds to E = 29e6 psi: f1 = 18.16 Hz (printed
    # 18.2) and f2 = 50.07 Hz (printed 50.2, from 18.2 × 61.67/22.37). The book's vortex shedding
    # frequency 41.6 Hz is not within 20 % of either mode (mode 2 is 8.47 Hz = 20.4 % away), as the
    # book concludes.
    inertia_in4 = math.pi / 64 * (2**4 - 1.84**4)
    out = run(
        BEAM,
        supportCondition=txt("fixed-fixed"),
        span=inp(13.5, "ft"),
        elasticModulus=inp(29e6, "psi"),
        secondMomentOfArea=inp(inertia_in4, "in⁴"),
        beamMass=inp(1.67 * 13.5, "lb"),
        excitationFrequency=inp(41.6, "Hz"),
    )
    assert math.isclose(out["naturalFrequencyMode1"], 18.2, rel_tol=0.003)
    assert math.isclose(out["naturalFrequencyMode2"], 50.2, rel_tol=0.003)
    assert out["resonanceCheck"] == "no mode within 20 % of the excitation"
    # Mode constants as printed in the book's table, to its rounding.
    printed = {
        "fixed-fixed": (22.37, 61.67, 120.9),
        "fixed-pinned": (15.42, 49.97, 104.2),
        "pinned-pinned": (9.87, 39.48, 88.8),
    }
    for support, values in printed.items():
        for c, p in zip(MODE_CONSTANTS[support], values, strict=True):
            assert math.isclose(c, p, rel_tol=6e-4), (support, c, p)


def test_beam_natural_frequency_supports_and_units():
    # Steel cantilever 500 mm, 20 × 20 mm bar: I = 20⁴/12 = 13333 mm⁴, m = 7850 × 4e-4 =
    # 3.14 kg/m; f1 = 3.516/(2π·0.25)·√(200e9·1.3333e-8/3.14) = 65.2 Hz.
    out = run(
        BEAM,
        supportCondition=txt("fixed-free"),
        span=inp(500, "mm"),
        elasticModulus=inp(200, "GPa"),
        secondMomentOfArea=inp(20**4 / 12, "mm⁴"),
        density=inp(7850, "kg/m³"),
        crossSectionArea=inp(400, "mm²"),
        excitationSpeed=inp(3600, "rpm"),
    )
    root = math.sqrt(200e9 * (0.02**4 / 12) / (7850 * 4e-4)) / (2 * math.pi * 0.5**2)
    assert math.isclose(MODE_CONSTANTS["fixed-free"][0], 3.51602, rel_tol=1e-5)
    assert math.isclose(out["naturalFrequencyMode1"], 3.51602 * root, rel_tol=1e-5)
    assert math.isclose(out["naturalFrequencyMode2"], 22.0345 * root, rel_tol=1e-5)
    # 3600 rpm = 60 Hz, within 20 % of 65.2 Hz.
    assert math.isclose(out["excitationToFirstModeRatio"], 60 / out["naturalFrequencyMode1"])
    assert out["resonanceCheck"].startswith("within 20 % of mode 1")
    # Simply supported: f_n = n²·π/(2·L²)·√(EI/m).
    out = run(
        BEAM,
        supportCondition=txt("pinned-pinned"),
        span=inp(500, "mm"),
        elasticModulus=inp(200, "GPa"),
        secondMomentOfArea=inp(20**4 / 12, "mm⁴"),
        beamMass=inp(7850 * 4e-4 * 0.5, "kg"),
    )
    assert math.isclose(out["naturalFrequencyMode3"], 9 * math.pi**2 * root)


def test_beam_natural_frequency_input_errors():
    base = dict(
        supportCondition=txt("fixed-fixed"),
        span=inp(1, "m"),
        elasticModulus=inp(200, "GPa"),
        secondMomentOfArea=inp(1e4, "mm⁴"),
    )
    assert "beamMass" in rejected(BEAM, **base)
    rejected(BEAM, **base, beamMass=inp(2, "kg"), density=inp(7850, "kg/m³"))
    rejected(BEAM, **{**base, "supportCondition": txt("free-free")}, beamMass=inp(2, "kg"))
    rejected(BEAM, **{**base, "span": inp(0, "m")}, beamMass=inp(2, "kg"))


def test_isolation_spring_support_book_example():
    # Hicks pp. 23.13-23.14: 4000 lb machine on 6 springs, 1200 lb at 2000 cpm, at most 20 lb
    # transmitted. T = 20/1200 = 1/(r² - 1) -> r² = 61, fn = 33.333/√61 = 4.268 Hz;
    # k = m·(2π·fn)²/6 = 1241.7 lb/in per spring (1240.7 with the book's g = 386.4 in/s²). The printed 4.339 Hz and 128.1 lb/in do not
    # satisfy the book's own equations (128.1 lb/in per spring gives 1.37 Hz).
    out = run(
        ISOLATION,
        supportedMass=inp(4000, "lb"),
        excitationFrequency=inp(2000, "1/min"),
        disturbingForce=inp(1200, "lbf"),
        allowedTransmittedForce=inp(20, "lbf"),
        mountCount=inp(6),
    )
    fn = (2000 / 60) / math.sqrt(61)
    assert math.isclose(out["requiredNaturalFrequency"], fn)
    assert math.isclose(out["requiredNaturalFrequency"], 4.27, rel_tol=0.001)
    per_spring = out["requiredSpringRatePerMount"] / LBF_IN
    assert math.isclose(per_spring, 1241.7, rel_tol=1e-4)
    # Back-check: those springs transmit 20 lb.
    out = run(
        ISOLATION,
        supportedMass=inp(4000, "lb"),
        excitationFrequency=inp(2000, "1/min"),
        disturbingForce=inp(1200, "lbf"),
        stiffnessPerMount=inp(per_spring, "lbf/in"),
        mountCount=inp(6),
    )
    assert math.isclose(out["transmissibility"], 1 / 60)
    assert math.isclose(out["transmittedForce"] / 4.4482216152605, 20)
    assert math.isclose(out["isolationEfficiency"], 59 / 60)
    assert out["isolationRegion"].startswith("isolating")


def test_isolation_analysis_with_damping_and_units():
    # 5 mm static deflection: fn = √(9.80665/0.005)/(2π) = 7.048 Hz; 1450 rpm = 24.17 Hz;
    # r = 3.429, ζ = 0.05: T = √((1 + 0.1182)/((1 - 11.76)² + 0.1182)) = 0.0981.
    out = run(
        ISOLATION,
        staticDeflection=inp(5, "mm"),
        excitationSpeed=inp(1450, "rpm"),
        dampingRatio=inp(0.05),
    )
    fn = math.sqrt(G0 / 0.005) / (2 * math.pi)
    r = 1450 / 60 / fn
    t = math.sqrt((1 + (0.1 * r) ** 2) / ((1 - r**2) ** 2 + (0.1 * r) ** 2))
    assert math.isclose(out["naturalFrequency"], fn)
    assert math.isclose(out["transmissibility"], t)
    # Design with the same damping for T = 0.1 returns the ratio that gives it.
    out = run(
        ISOLATION,
        supportedMass=inp(200, "kg"),
        excitationSpeed=inp(1450, "rpm"),
        dampingRatio=inp(0.05),
        targetTransmissibility=inp(0.1),
    )
    r_design = 1450 / 60 / out["requiredNaturalFrequency"]
    check = math.sqrt((1 + (0.1 * r_design) ** 2) / ((1 - r_design**2) ** 2 + (0.1 * r_design) ** 2))  # fmt: skip
    assert math.isclose(check, 0.1)
    assert math.isclose(
        out["requiredSpringRate"], 200 * (2 * math.pi * out["requiredNaturalFrequency"]) ** 2
    )
    # Below √2 the mount amplifies: k = 1000 N/mm, 100 kg -> fn = 15.92 Hz, 1000 rpm = 16.67 Hz.
    out = run(
        ISOLATION,
        supportedMass=inp(100, "kg"),
        totalStiffness=inp(1000, "N/mm"),
        excitationSpeed=inp(1000, "rpm"),
    )
    assert out["transmissibility"] > 1
    assert "isolationEfficiency" not in out
    assert out["isolationRegion"].startswith("amplifying")


def test_isolation_input_errors():
    assert "excitationFrequency" in rejected(ISOLATION, staticDeflection=inp(5, "mm"))
    rejected(ISOLATION, excitationFrequency=inp(25, "Hz"))
    rejected(ISOLATION, excitationFrequency=inp(25, "Hz"), totalStiffness=inp(100, "N/mm"))
    rejected(ISOLATION, excitationFrequency=inp(25, "Hz"), targetTransmissibility=inp(1.2))
    rejected(ISOLATION, excitationFrequency=inp(25, "Hz"), allowedTransmittedForce=inp(10, "N"))
    rejected(
        ISOLATION,
        excitationFrequency=inp(25, "Hz"),
        supportedMass=inp(100, "kg"),
        stiffnessPerMount=inp(100, "N/mm"),
    )
