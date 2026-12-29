"""Planetary gear train ratio (gear.planetary-ratio.v1) by Willis' relation, checked by hand
against the ratio forms of the Machinery's Handbook 32 planetary gearing table."""

from __future__ import annotations

import math

import pytest

import mechcalc.formulas.planetary  # noqa: F401 - registers the formula
from mechcalc import engine

PLANET = "gear.planetary-ratio.v1"
RPM = 2 * math.pi / 60


def inp(value, unit="1"):
    return {"value": value, "unit": unit, "source": "user_message"}


def txt(value):
    return {"value": value, "source": "user_message"}


def run(**inputs):
    result = engine.evaluate(PLANET, inputs)
    assert result["status"] == "ok", result
    return {name: out["value"] for name, out in result["artifact"]["outputs"].items()}


def rejected(**inputs):
    result = engine.evaluate(PLANET, inputs)
    assert result["status"] == "error", result
    return result["message"] + str(result.get("detail", ""))


GEARS = {"sunTeeth": inp(20), "ringTeeth": inp(70)}


def ratio(fixed, driver, **extra):
    return run(**GEARS, fixedMember=txt(fixed), inputMember=txt(driver), **extra)["speedRatio"]


def test_planetary_ratios_simple():
    # Zs 20, Zr 70, k = 3.5. Ring held, sun in, carrier out: 1 + 70/20 = 4.5 (MH Figs. 10/11,
    # a = 1 + C/A); sun held, ring in: 1 + 20/70 = 1.2857; carrier held, sun in, ring out: −3.5.
    assert math.isclose(ratio("ring", "sun"), 4.5)
    assert math.isclose(ratio("sun", "ring"), 1 + 20 / 70)
    assert math.isclose(ratio("carrier", "sun"), -3.5)
    # Inverse drives are the reciprocals (MH: c = 1/a), e.g. carrier driving the sun with the
    # ring held, MH Fig. 12: F = 1 + C/B follower turns per driver turn.
    assert math.isclose(ratio("ring", "carrier"), 1 / 4.5)
    assert math.isclose(ratio("sun", "carrier"), 1 / (1 + 20 / 70))
    assert math.isclose(ratio("carrier", "ring"), -1 / 3.5)
    out = run(
        **GEARS,
        fixedMember=txt("ring"),
        inputMember=txt("sun"),
        inputSpeed=inp(1800, "rpm"),
    )
    assert out["outputMember"] == "carrier"
    assert out["outputRotation"] == "same as input"
    assert math.isclose(out["outputSpeed"], 400 * RPM)
    out = run(
        **GEARS, fixedMember=txt("carrier"), inputMember=txt("sun"), inputSpeed=inp(700, "rpm")
    )
    assert out["outputRotation"] == "opposite to input"
    assert math.isclose(out["outputSpeed"], -200 * RPM)


def test_planetary_compound_and_two_speed_mode():
    # Stepped planet: Zs 18 with Zp1 36, Zp2 18 with Zr 72: k = 72·36/(18·18) = 8, ring held:
    # i = 9 (MH Figs. 7/8 form 1 + (x·C)/(y·A)). Coaxial with one module: 18 + 36 = 72 − 18.
    out = run(
        sunTeeth=inp(18),
        ringTeeth=inp(72),
        planetSunMeshTeeth=inp(36),
        planetRingMeshTeeth=inp(18),
        fixedMember=txt("ring"),
        inputMember=txt("sun"),
    )
    assert math.isclose(out["basicRatio"], 8)
    assert math.isclose(out["speedRatio"], 9)
    assert out["coaxialCheck"].startswith("coaxial")
    # Two speeds: sun 1000 rpm, ring −200 rpm: ωc = (1000 + 3.5·(−200))/4.5 = 66.67 rpm,
    # and back from the carrier and the ring.
    out = run(**GEARS, sunSpeed=inp(1000, "rpm"), ringSpeed=inp(-200, "rpm"))
    assert math.isclose(out["carrierSpeed"], (1000 - 700) / 4.5 * RPM)
    back = run(**GEARS, carrierSpeed=inp(out["carrierSpeed"], "rad/s"), ringSpeed=inp(-200, "rpm"))
    assert math.isclose(back["sunSpeed"], 1000 * RPM)
    ring = run(**GEARS, carrierSpeed=inp(out["carrierSpeed"], "rad/s"), sunSpeed=inp(1000, "rpm"))
    assert math.isclose(ring["ringSpeed"], -200 * RPM)


def test_planetary_assembly_checks_and_torque():
    # Zs 20, Zp 25, Zr 70: coaxial (20 + 50 = 70); three planets: (20 + 70)/3 = 30 whole;
    # four planets: 22.5, not whole. Ring held, sun in, 10 N·m at η 0.97: T_out = 10·4.5·0.97,
    # held ring reacts T_out − T_in.
    out = run(
        **GEARS,
        planetTeeth=inp(25),
        numberOfPlanets=inp(3),
        fixedMember=txt("ring"),
        inputMember=txt("sun"),
        inputTorque=inp(10, "N·m"),
        efficiency=inp(0.97),
    )
    assert out["coaxialCheck"].startswith("coaxial")
    assert out["spacingCheck"].startswith("equal spacing possible")
    assert out["outputTorque"] == pytest.approx(10 * 4.5 * 0.97)
    assert out["reactionTorque"] == pytest.approx(10 * 4.5 * 0.97 - 10)
    out = run(
        **GEARS,
        planetTeeth=inp(24),
        numberOfPlanets=inp(4),
        fixedMember=txt("ring"),
        inputMember=txt("sun"),
    )
    assert out["coaxialCheck"].startswith("not coaxial")
    assert out["spacingCheck"].startswith("no equal spacing")
    # Ideal torque without efficiency, input in N·mm.
    out = run(
        **GEARS, fixedMember=txt("carrier"), inputMember=txt("sun"), inputTorque=inp(500, "N·mm")
    )
    assert out["outputTorque"] == pytest.approx(0.5 * 3.5)
    assert out["reactionTorque"] == pytest.approx(0.5 * 4.5)


def test_planetary_input_errors():
    assert "more than sunTeeth" in rejected(
        sunTeeth=inp(70), ringTeeth=inp(20), fixedMember=txt("ring"), inputMember=txt("sun")
    )
    assert "differ" in rejected(**GEARS, fixedMember=txt("ring"), inputMember=txt("ring"))
    assert "inputMember" in rejected(**GEARS, fixedMember=txt("ring"))
    assert "two of" in rejected(**GEARS, sunSpeed=inp(100, "rpm"))
    assert "not both" in rejected(
        **GEARS, fixedMember=txt("ring"), inputMember=txt("sun"), sunSpeed=inp(100, "rpm")
    )
    assert "whole number" in rejected(
        sunTeeth=inp(20.5), ringTeeth=inp(70), fixedMember=txt("ring"), inputMember=txt("sun")
    )
    assert "planetRingMeshTeeth" in rejected(
        **GEARS, planetSunMeshTeeth=inp(30), fixedMember=txt("ring"), inputMember=txt("sun")
    )
