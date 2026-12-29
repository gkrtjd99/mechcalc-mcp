"""Cylinder bore from the required force (pneumatic.bore-from-force.v1), checked against the
three selection examples of the SMC air cylinder model selection guide and by hand."""

from __future__ import annotations

import math

import mechcalc.formulas.pneumatic_sizing  # noqa: F401 - registers the formula
from mechcalc import engine

BORE = "pneumatic.bore-from-force.v1"
G0 = 9.80665


def inp(value, unit="1"):
    return {"value": value, "unit": unit, "source": "user_message"}


def txt(value):
    return {"value": value, "source": "user_message"}


def run(**inputs):
    result = engine.evaluate(BORE, inputs)
    assert result["status"] == "ok", result
    return {name: out["value"] for name, out in result["artifact"]["outputs"].items()}


def rejected(**inputs):
    result = engine.evaluate(BORE, inputs)
    assert result["status"] == "error", result
    return result


def test_bore_from_force_smc_examples():
    # Example 1: 1000 N pressing (extend), 0.5 MPa, η 0.7 -> 63 mm.
    # A = 1000 / (0.5e6 × 0.7) = 2.857e-3 m², D = √(4A/π) = 60.31 mm.
    out = run(
        requiredForce=inp(1000, "N"), gaugePressure=inp(0.5, "MPa(g)"), operation=txt("static")
    )
    assert math.isclose(out["requiredArea"], 1000 / (0.5e6 * 0.7))
    assert math.isclose(out["minimumBoreDiameter"], math.sqrt(4 * 1000 / (0.5e6 * 0.7) / math.pi))
    assert math.isclose(out["standardBoreDiameter"], 0.063)
    # Example 2: 30 kg on a guide, retract, 0.4 MPa, η 1 -> 40 mm. A = 294.2 N / 0.4 MPa =
    # 735.5 mm²; 32 mm with its 12 mm rod has π/4(32² - 12²) = 691 mm², 40/16 has 1056 mm².
    out = run(
        loadMass=inp(30, "kg"),
        gaugePressure=inp(0.4, "MPa(g)"),
        operation=txt("guided-horizontal"),
        direction=txt("retract"),
    )
    assert math.isclose(out["requiredForce"], 30 * G0)
    assert math.isclose(out["standardBoreDiameter"], 0.040)
    assert math.isclose(out["rodDiameterUsed"], 0.016)
    assert "minimumBoreDiameter" not in out
    # Example 3: 100 kg lifted, retract, 0.5 MPa, η 0.5 -> 80 mm. A = 980.7 / 0.25e6 = 3923 mm²;
    # 63/20 has 2803 mm², 80/25 has 4536 mm².
    out = run(loadMass=inp(100, "kg"), gaugePressure=inp(0.5, "MPa(g)"), direction=txt("retract"))
    assert math.isclose(out["loadFactorUsed"], 0.5)
    assert math.isclose(out["standardBoreDiameter"], 0.080)
    area = math.pi / 4 * (0.080**2 - 0.025**2)
    assert math.isclose(out["theoreticalForceAtStandardBore"], 0.5e6 * area)
    assert math.isclose(out["loadRatioAtStandardBore"], 100 * G0 / (0.5e6 * area))


def test_bore_from_force_given_rod_and_load_factor():
    # 500 N pull at 0.6 MPa, η 0.6, 10 mm rod: A = 500/(0.36e6) = 1.389e-3 m²,
    # D = √(4A/π + d²) = √(1.768e-3 + 1e-4) = 43.22 mm -> 50 mm.
    out = run(
        requiredForce=inp(500, "N"),
        gaugePressure=inp(0.6, "MPa(g)"),
        loadFactor=inp(0.6),
        direction=txt("retract"),
        rodDiameter=inp(10, "mm"),
    )
    area = 500 / (0.6e6 * 0.6)
    assert math.isclose(out["minimumBoreDiameter"], math.sqrt(4 * area / math.pi + 0.01**2))
    assert math.isclose(out["standardBoreDiameter"], 0.050)
    assert math.isclose(out["rodDiameterUsed"], 0.010)


def test_bore_from_force_input_errors():
    base = {"gaugePressure": inp(0.5, "MPa(g)")}
    assert rejected(**base)["code"] in ("invalid_input", "missing_input")
    both = rejected(requiredForce=inp(1, "N"), loadMass=inp(1, "kg"), **base)
    assert "requiredForce or loadMass" in both["message"] + str(both.get("detail", ""))
    assert rejected(requiredForce=inp(1, "N"), loadFactor=inp(1.2), **base)
    assert rejected(requiredForce=inp(1, "N"), loadFactor=inp(0.5), operation=txt("static"), **base)
    assert rejected(requiredForce=inp(1, "N"), rodDiameter=inp(10, "mm"), **base)
    # 200 kN at 0.5 MPa and η 0.5 needs 0.8 m² - far beyond a 320 mm bore.
    huge = rejected(requiredForce=inp(200, "kN"), **base)
    assert "320 mm" in huge["message"] + str(huge.get("detail", ""))
