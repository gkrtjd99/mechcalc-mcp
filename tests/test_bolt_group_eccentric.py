"""Bolt group under an eccentric in-plane load (primary and secondary shear), checked against
Shigley Example 8–7 and by hand for circular and rectangular patterns."""

from __future__ import annotations

import math

import mechcalc.formulas.bolt_group_eccentric  # noqa: F401 - registers the formula
from mechcalc import engine

ECCENTRIC = "joint.bolt-group-eccentric-shear.v1"


def inp(value, unit="1"):
    return {"value": value, "unit": unit, "source": "user_message"}


def txt(value):
    return {"value": value, "source": "user_message"}


def run(**inputs):
    result = engine.evaluate(ECCENTRIC, inputs)
    assert result["status"] == "ok", result
    return {name: out["value"] for name, out in result["artifact"]["outputs"].items()}


def rejected(**inputs):
    result = engine.evaluate(ECCENTRIC, inputs)
    assert result["status"] == "error", result
    return result["message"]


def close(value, expected, rel=1e-3):
    return math.isclose(value, expected, rel_tol=rel)


# Example 8–7: four M16 bolts at x = ±75 mm, y = ±60 mm about the centroid O; A (75, −60),
# B (75, 60), C (−75, 60), D (−75, −60); 16 kN downward at 75 + 50 + 300 = 425 mm from O.
EXAMPLE_8_7 = {
    "boltX1": inp(75, "mm"),
    "boltY1": inp(-60, "mm"),
    "boltX2": inp(75, "mm"),
    "boltY2": inp(60, "mm"),
    "boltX3": inp(-75, "mm"),
    "boltY3": inp(60, "mm"),
    "boltX4": inp(-75, "mm"),
    "boltY4": inp(-60, "mm"),
    "forceY": inp(-16, "kN"),
    "loadPointX": inp(425, "mm"),
}


def test_eccentric_bolt_group_shigley_example_8_7():
    # M = 16·0.425 = 6800 N·m, r = 96.0 mm, F' = 4 kN, F'' = 6800/(4·0.096) = 17.7 kN,
    # FA = FB = 21.0 kN, FC = FD = 14.8 kN; τ = 21.0e3/201.1 = 104 MPa; bearing on the 10 mm
    # channel web 21.0e3/160 = 131 MPa.
    out = run(**EXAMPLE_8_7, shankDiameter=inp(16, "mm"), plateThickness=inp(10, "mm"))
    assert close(out["momentAboutCentroid"], -6800, 1e-12)
    assert close(out["primaryShearPerBolt"], 4000, 1e-12)
    assert close(out["maximumSecondaryShear"], 17.7e3, 2e-3)
    assert close(out["boltLoad1"], 21.0e3, 2e-3)
    assert close(out["boltLoad2"], 21.0e3, 2e-3)
    assert close(out["boltLoad3"], 14.8e3, 2e-3)
    assert close(out["boltLoad4"], 14.8e3, 2e-3)
    assert out["governingBolt"] == "bolt 1"
    assert close(out["shearStress"], 104e6, 3e-3)
    assert close(out["bearingStress"], 131e6, 1e-3)
    assert out["centroidX"] == 0 and out["centroidY"] == 0


def test_eccentric_bolt_group_patterns():
    # Six bolts on a 100 mm circle, a pure 300 N·m couple: F'' = M·r/Σr² = 300/(6·0.05)
    # = 1000 N on every bolt; with Sy 640 MPa and a 10 mm shank: τ = 12.73 MPa.
    out = run(
        pattern=txt("circle"),
        boltCount=inp(6),
        boltCircleDiameter=inp(100, "mm"),
        moment=inp(300, "N·m"),
        shankDiameter=inp(10, "mm"),
        yieldStrength=inp(640, "MPa"),
    )
    assert close(out["maximumBoltLoad"], 1000, 1e-12)
    assert all(close(out[f"boltLoad{i}"], 1000, 1e-12) for i in range(1, 7))
    tau = 1000 / (math.pi * 0.01**2 / 4)
    assert close(out["safetyFactor"], 0.577 * 640e6 / tau, 1e-12)
    # 2 × 3 grid at 50 × 40 mm (bolts 1-3 top row left to right, y = +20 mm), 1 kN in +x
    # through the centroid and a 100 N·m couple: Σr² = 4·(50² + 20²) + 2·20² = 12 400 mm²,
    # k = 100/0.0124 N/m; bottom-left bolt 4 at (−50, −20): (166.7 + 161.3, −403.2) -> 519.8 N.
    out = run(
        pattern=txt("rectangular-grid"),
        rowCount=inp(2),
        columnCount=inp(3),
        pitchX=inp(50, "mm"),
        pitchY=inp(40, "mm"),
        forceX=inp(1, "kN"),
        moment=inp(100, "N·m"),
    )
    k = 100 / 0.0124
    assert close(out["sumOfSquaredRadii"], 0.0124, 1e-12)
    assert close(out["boltLoad4"], math.hypot(1000 / 6 + k * 0.02, -k * 0.05), 1e-12)
    assert close(out["boltLoad2"], abs(1000 / 6 - k * 0.02), 1e-9)
    assert out["governingBolt"] == "bolt 4"


def test_eccentric_bolt_group_input_errors():
    assert "not both" in rejected(**EXAMPLE_8_7, pattern=txt("circle"))
    assert "load" in rejected(
        boltX1=inp(0, "mm"), boltY1=inp(0, "mm"), boltX2=inp(50, "mm"), boltY2=inp(0, "mm")
    )
    assert "boltY2" in rejected(
        boltX1=inp(0, "mm"), boltY1=inp(0, "mm"), boltX2=inp(50, "mm"), forceY=inp(1, "kN")
    )
    assert "shankDiameter" in rejected(**EXAMPLE_8_7, plateThickness=inp(10, "mm"))
    assert "whole number" in rejected(
        pattern=txt("circle"),
        boltCount=inp(2.5),
        boltCircleDiameter=inp(100, "mm"),
        moment=inp(10, "N·m"),
    )
