"""First critical speed of a shaft with lumped masses (Rayleigh, Dunkerley), checked against
Shigley Example 7–5 and by hand."""

from __future__ import annotations

import math

import mechcalc.formulas.shaft_critical_speed  # noqa: F401 - registers the formula
from mechcalc import engine

CRITICAL = "shaft.lumped-mass-critical-speed.v1"
IN = 0.0254
RPM = 2 * math.pi / 60
G0 = 9.80665


def inp(value, unit="1"):
    return {"value": value, "unit": unit, "source": "user_message"}


def run(**inputs):
    result = engine.evaluate(CRITICAL, inputs)
    assert result["status"] == "ok", result
    return {name: out["value"] for name, out in result["artifact"]["outputs"].items()}


def rejected(**inputs):
    result = engine.evaluate(CRITICAL, inputs)
    assert result["status"] == "error", result
    return result["message"]


def close(value, expected, rel=1e-3):
    return math.isclose(value, expected, rel_tol=rel)


EXAMPLE_7_5 = {
    "span": inp(31, "in"),
    "youngsModulus": inp(30e6, "psi"),
    "shaftDiameter": inp(1, "in"),
    "mass1": inp(35, "lb"),
    "position1": inp(7, "in"),
    "mass2": inp(55, "lb"),
    "position2": inp(20, "in"),
}


def test_critical_speed_shigley_example_7_5():
    # 1 in steel shaft on a 31 in span, gears of 35 lbf at 7 in and 55 lbf at 20 in:
    # y1 = 0.01945 in, y2 = 0.02722 in; Rayleigh 124.8 rad/s (1192 rev/min); ω11 = 231.4,
    # ω22 = 140.9 rad/s, Dunkerley 120.3 rad/s (1149 rev/min). Shaft alone (γ = 0.282 lbf/in³)
    # 520.4 rad/s; Dunkerley with the shaft 117.3 rad/s (1120 rev/min).
    out = run(**EXAMPLE_7_5, shaftDensity=inp(0.282, "lb/in³"))
    assert close(out["deflectionAtMass1"], 0.01945 * IN)
    assert close(out["deflectionAtMass2"], 0.02722 * IN)
    assert close(out["rayleighCriticalSpeed"], 124.8, 5e-4)
    assert close(out["rayleighCriticalSpeed"] / RPM, 1192, 1e-3)
    assert close(out["dunkerleyCriticalSpeed"], 120.3, 1e-3)
    assert close(out["dunkerleyCriticalSpeed"] / RPM, 1149, 1e-3)
    assert close(out["shaftCriticalSpeed"], 520.4, 5e-4)
    assert close(out["dunkerleyWithShaftCriticalSpeed"], 117.3, 5e-4)
    assert out["dunkerleyCriticalSpeed"] < out["rayleighCriticalSpeed"]


def test_critical_speed_from_static_deflections():
    # Rayleigh from given deflections: ω² = g·Σmy/Σmy². The Example 7–5 deflections in mm
    # (0.4940, 0.6914) give back 124.8 rad/s; the self deflections w·δii (35·2.061e-4 and
    # 55·3.534e-4 in) give Dunkerley 120.3 rad/s.
    out = run(
        mass1=inp(35, "lb"),
        staticDeflection1=inp(0.01945 * 25.4, "mm"),
        selfDeflection1=inp(35 * 2.061e-4 * 25.4, "mm"),
        mass2=inp(55, "lb"),
        staticDeflection2=inp(0.02722 * 25.4, "mm"),
        selfDeflection2=inp(55 * 3.534e-4 * 25.4, "mm"),
        operatingSpeed=inp(600, "rpm"),
    )
    assert close(out["rayleighCriticalSpeed"], 124.8, 1e-3)
    assert close(out["dunkerleyCriticalSpeed"], 120.3, 1e-3)
    assert close(
        out["criticalToOperatingRatio"], out["dunkerleyCriticalSpeed"] / (600 * RPM), 1e-12
    )
    assert out["speedVerdict"] == "insufficient"  # 1149/600 = 1.9 < 2
    # One mass, its own deflection: ω = √(g/y) from both methods.
    out = run(mass1=inp(10, "kg"), staticDeflection1=inp(0.1, "mm"), selfDeflection1=inp(0.1, "mm"))
    assert close(out["rayleighCriticalSpeed"], math.sqrt(G0 / 1e-4), 1e-12)
    assert close(out["dunkerleyCriticalSpeed"], math.sqrt(G0 / 1e-4), 1e-12)


def test_critical_speed_input_errors():
    assert "overhung" in rejected(**{**EXAMPLE_7_5, "position2": inp(35, "in")})
    assert "position" in rejected(**{k: v for k, v in EXAMPLE_7_5.items() if k != "position2"})
    assert "not both" in rejected(**EXAMPLE_7_5, staticDeflection1=inp(0.5, "mm"))
    assert "one of them" in rejected(**EXAMPLE_7_5, secondMoment=inp(0.049, "in⁴"))
    assert "cross-section" in rejected(
        **{k: v for k, v in EXAMPLE_7_5.items() if k != "shaftDiameter"},
        secondMoment=inp(0.049, "in⁴"),
        shaftDensity=inp(7850, "kg/m³"),
    )
