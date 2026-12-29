"""Disc spring (spring.disc-spring.v1), checked against Examples 1 and 2 of the disc spring
section of Machinery's Handbook 32 and by hand."""

from __future__ import annotations

import math

import pytest

import mechcalc.formulas.disc_spring  # noqa: F401 - registers the formula
from mechcalc import engine

DISC = "spring.disc-spring.v1"
MPA = 1e6


def inp(value, unit="1"):
    return {"value": value, "unit": unit, "source": "user_message"}


def txt(value):
    return {"value": value, "source": "user_message"}


def run(**inputs):
    result = engine.evaluate(DISC, inputs)
    assert result["status"] == "ok", result
    return {name: out["value"] for name, out in result["artifact"]["outputs"].items()}


def rejected(**inputs):
    result = engine.evaluate(DISC, inputs)
    assert result["status"] == "error", result
    return result["message"] + str(result.get("detail", ""))


EX1 = {
    "outerDiameter": inp(80, "mm"),
    "innerDiameter": inp(41, "mm"),
    "thickness": inp(4, "mm"),
    "freeConeHeight": inp(2.2, "mm"),
    "elasticModulus": inp(206000, "N/mm²"),
    "poissonRatio": inp(0.3),
}


def test_disc_spring_handbook_example_1():
    # 80-41-4, h 2.2, six in series, s 0.9 (min) and 1.32 mm (max): α 6.4°, Da 77.78 mm,
    # K1 0.6841, K2 1.2086, K3 1.3589, Fmin 14390 N, Fmax 20050 N, σ0 −1103, σ2 654/1032,
    # σ3 815/1149 N/mm², point 3 governs, N = 1.321e6 cycles (1.328e6 unrounded).
    out = run(
        **EX1,
        discsInSeries=inp(6),
        deflection=inp(1.32, "mm"),
        minimumDeflection=inp(0.9, "mm"),
    )
    assert round(math.degrees(out["coneAngle"]), 1) == 6.4
    assert round(out["effectiveOuterDiameter"] * 1e3, 2) == 77.78
    assert round(out["k1"], 4) == 0.6841
    assert round(out["k2"], 4) == 1.2086
    assert round(out["k3"], 4) == 1.3589
    assert out["k4"] == 1
    assert out["force"] == pytest.approx(20050, rel=1e-3)
    assert out["minimumForce"] == pytest.approx(14390, rel=1e-3)
    assert round(out["stressPoint0"] / MPA) == -1103
    assert round(out["stressPoint2"] / MPA) == 1032
    assert round(out["stressPoint2Minimum"] / MPA) == 654
    assert round(out["stressPoint3"] / MPA) == 1149
    assert round(out["stressPoint3Minimum"] / MPA) == 815
    assert out["stressPoint1"] < 0
    assert out["criticalPoint"] == 3
    assert out["fatigueGroup"] == 2
    assert out["fatigueLife"] == pytest.approx(1.321e6, rel=0.01)
    assert out["fatigueLifeRange"] == "limited life range"
    # Stack: L0 = 6·(2.2 + 4) = 37.2 mm; 6·1.32 = 7.92 mm deflection.
    assert math.isclose(out["freeStackLength"], 37.2e-3)
    assert math.isclose(out["stackDeflection"], 7.92e-3)
    assert math.isclose(out["stackForce"], out["force"])
    assert out["proportionCheck"] == "within recommended ratios"


def test_disc_spring_contact_flats_example_2():
    # Group 3 with flats: 200-102-14, t′ 13.1, h 4.2, 22 in series, Si 33.9 mm, Si + Sa 69.9 mm.
    # Book: σ2 674/1513, σ3 707/1379 N/mm², point 2 governs, N about 3 cycles. Reproduced to
    # 0.5 % with the nominal diameter D (DIN 2092 form); see the verification record.
    out = run(
        outerDiameter=inp(200, "mm"),
        innerDiameter=inp(102, "mm"),
        thickness=inp(14, "mm"),
        freeConeHeight=inp(4.2, "mm"),
        reducedThickness=inp(13.1, "mm"),
        elasticModulus=inp(206000, "N/mm²"),
        poissonRatio=inp(0.3),
        discsInSeries=inp(22),
        stackDeflection=inp(69.9, "mm"),
        minimumStackDeflection=inp(33.9, "mm"),
        forceDiameter=txt("nominal"),
    )
    assert out["k4"] > 1
    assert out["stressPoint2"] / MPA == pytest.approx(1513, rel=5e-3)
    assert out["stressPoint2Minimum"] / MPA == pytest.approx(674, rel=5e-3)
    assert out["stressPoint3"] / MPA == pytest.approx(1379, rel=5e-3)
    assert out["stressPoint3Minimum"] / MPA == pytest.approx(707, rel=5e-3)
    assert out["criticalPoint"] == 2
    assert out["fatigueGroup"] == 3
    assert out["fatigueLife"] < 10
    assert "outside recommended" in out["proportionCheck"]


def test_disc_spring_stacking_and_units():
    # Two in parallel, three sets in series, inch inputs; force from the per-disc relation by hand
    # (Eq. 10 with Da): stack force doubles, rate per stack = 2/3 of a disc's.
    d_out, d_in, t, h = 3.15 * 25.4, 1.61 * 25.4, 0.157 * 25.4, 0.087 * 25.4
    s = 0.5 * h
    out = run(
        outerDiameter=inp(3.15, "in"),
        innerDiameter=inp(1.61, "in"),
        thickness=inp(0.157, "in"),
        freeHeight=inp(0.157 + 0.087, "in"),
        elasticModulus=inp(206, "GPa"),
        poissonRatio=inp(0.3),
        discsInSeries=inp(3),
        discsInParallel=inp(2),
        deflection=inp(s, "mm"),
    )
    delta = d_out / d_in
    ln = math.log(delta)
    k1 = ((delta - 1) / delta) ** 2 / (math.pi * ((delta + 1) / (delta - 1) - 2 / ln))
    alpha = math.atan(2 * h / (d_out - d_in))
    da = d_out - 2 * t * (math.sin(alpha) + math.cos(alpha) / 6)
    force = 4 * 206000 * s / ((1 - 0.09) * k1 * da**2) * ((h - s / 2) * (h - s) * t + t**3)
    assert out["force"] == pytest.approx(force, rel=1e-9)
    assert math.isclose(out["stackForce"], 2 * out["force"])
    assert math.isclose(out["stackDeflection"], 3 * s * 1e-3)
    assert math.isclose(out["freeStackLength"], 3 * (h + 2 * t) * 1e-3)
    assert math.isclose(out["stackSpringRate"], out["springRate"] * 2 / 3)
    # Rate is the slope of the force: compare with a central difference.
    eps = 1e-4
    hi = run(**{**EX1, "deflection": inp(1.0 + eps, "mm")})["force"]
    lo = run(**{**EX1, "deflection": inp(1.0 - eps, "mm")})["force"]
    mid = run(**{**EX1, "deflection": inp(1.0, "mm")})
    assert mid["springRate"] == pytest.approx((hi - lo) / (2 * eps * 1e-3), rel=1e-6)


def test_disc_spring_input_errors():
    assert "cone height" in rejected(**{**EX1, "deflection": inp(2.5, "mm")})
    assert "one of them" in rejected(**{**EX1, "freeHeight": inp(6.2, "mm")})
    swapped = {**EX1, "innerDiameter": inp(90, "mm")}
    assert "smaller than outerDiameter" in rejected(**swapped)
    assert "goes with deflection" in rejected(**EX1, minimumDeflection=inp(0.5, "mm"))
    assert "not exceed deflection" in rejected(
        **EX1, deflection=inp(0.5, "mm"), minimumDeflection=inp(1, "mm")
    )
    assert "reducedThickness" in rejected(**EX1, reducedThickness=inp(5, "mm"))
