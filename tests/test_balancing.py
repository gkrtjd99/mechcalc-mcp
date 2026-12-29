"""Centrifugal force and single-plane counterbalance, checked against the examples of
Machinery's Handbook 32 ('Centrifugal Force' and 'Balancing Rotating Parts')."""

from __future__ import annotations

import math

import pytest

import mechcalc.formulas.balancing  # noqa: F401 - registers the formulas
from mechcalc import engine

FORCE = "mechanics.centrifugal-force.v1"
UNBAL = "mechanics.static-unbalance.v1"
LBF = 4.4482216152605
LB = 0.45359237
IN = 0.0254
RPM = 2 * math.pi / 60


def inp(value, unit="1"):
    return {"value": value, "unit": unit, "source": "user_message"}


def run(formula, **inputs):
    result = engine.evaluate(formula, inputs)
    assert result["status"] == "ok", result
    return {name: out["value"] for name, out in result["artifact"]["outputs"].items()}


def rejected(formula, **inputs):
    result = engine.evaluate(formula, inputs)
    assert result["status"] == "error", result
    return result["message"] + str(result.get("detail", ""))


def test_centrifugal_force_handbook_examples():
    # 5 kg rim on 120 mm at 1100 rpm: F = 0.001·C1·M·R1 = 0.001·13269.1·5·120 = 7961.5 N.
    out = run(FORCE, mass=inp(5, "kg"), radius=inp(120, "mm"), rotationSpeed=inp(1100, "rpm"))
    assert round(out["centrifugalForce"], 1) == pytest.approx(7961.5, abs=0.3)
    assert math.isclose(out["centrifugalForce"], math.pi**2 / 900 * 5 * 0.12 * 1100**2)
    # 20 lb rim on 9 in at 800 rpm: 3273.52 lb by the handbook's table constant.
    out = run(FORCE, mass=inp(20, "lb"), radius=inp(9, "in"), rotationSpeed=inp(800, "rpm"))
    assert out["centrifugalForce"] / LBF == pytest.approx(3273.52, rel=5e-4)
    # From the rim speed: v = ω·R gives the same force.
    v = 1100 * RPM * 0.12
    out = run(FORCE, mass=inp(5, "kg"), radius=inp(0.12, "m"), tangentialSpeed=inp(v, "m/s"))
    assert math.isclose(out["centrifugalForce"], 5 * v**2 / 0.12)
    assert math.isclose(out["rotationSpeed"], 1100 * RPM)


def test_centrifugal_force_input_errors():
    base = {"mass": inp(1, "kg"), "radius": inp(0.1, "m")}
    assert "one of them" in rejected(FORCE, **base)
    assert "one of them" in rejected(
        FORCE, rotationSpeed=inp(100, "rpm"), tangentialSpeed=inp(1, "m/s"), **base
    )
    assert rejected(FORCE, mass=inp(1, "kg"), radius=inp(0, "m"), rotationSpeed=inp(100, "rpm"))


HANDBOOK = {
    "mass1": inp(10, "lb"),
    "radius1": inp(10, "in"),
    "angle1": inp(30, "deg"),
    "mass2": inp(5, "lb"),
    "radius2": inp(20, "in"),
    "angle2": inp(120, "deg"),
    "mass3": inp(15, "lb"),
    "radius3": inp(15, "in"),
    "angle3": inp(200, "deg"),
}


def test_static_unbalance_handbook_example():
    # ΣMr cos θ = −174.8, ΣMr sin θ = 59.6 (lb·in); on rB = 10 in: MB = 184.7/10 = 18.5 lb at
    # θB = 341°10′.
    out = run(UNBAL, **HANDBOOK, correctionRadius=inp(10, "in"))
    assert round(out["correctionMass"] / LB, 1) == 18.5
    assert math.degrees(out["correctionAngle"]) == pytest.approx(341 + 10 / 60, abs=0.05)
    assert math.degrees(out["unbalanceAngle"]) == pytest.approx(161 + 10 / 60, abs=0.05)
    # The counterweight's own M·r cancels the resultant.
    total = math.hypot(-174.8, 59.6)
    out = run(UNBAL, **HANDBOOK, correctionMass=inp(20, "lb"))
    assert out["correctionRadius"] / IN == pytest.approx(total / 20, rel=1e-3)


def test_static_unbalance_force_and_offset():
    # One 2 g mass on 50 mm at 90°: U = 1e-4 kg·m; counterweight 5 g at 20 mm and 270°;
    # at 3000 rpm F = 1e-4·(314.16)² = 9.87 N; rotor 10 kg: e = 10 µm.
    out = run(
        UNBAL,
        mass1=inp(2, "g"),
        radius1=inp(50, "mm"),
        angle1=inp(90, "deg"),
        correctionMass=inp(5, "g"),
        rotationSpeed=inp(3000, "rpm"),
        rotorMass=inp(10, "kg"),
    )
    assert math.isclose(out["correctionRadius"], 0.02)
    assert math.isclose(math.degrees(out["correctionAngle"]), 270)
    assert math.isclose(out["unbalanceForce"], 1e-4 * (3000 * RPM) ** 2)
    assert math.isclose(out["centreOfMassOffset"], 1e-5)


def test_static_unbalance_input_errors():
    assert "one of them" in rejected(UNBAL, **HANDBOOK)
    partial = {**HANDBOOK, "mass4": inp(1, "kg")}
    assert "radius4" in rejected(UNBAL, **partial, correctionRadius=inp(10, "in"))
    balanced = {
        "mass1": inp(1, "kg"),
        "radius1": inp(0.1, "m"),
        "angle1": inp(0, "deg"),
        "mass2": inp(1, "kg"),
        "radius2": inp(0.1, "m"),
        "angle2": inp(180, "deg"),
    }
    assert "already in balance" in rejected(UNBAL, **balanced, correctionRadius=inp(0.1, "m"))
