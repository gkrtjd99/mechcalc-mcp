"""Principal stresses, static failure safety factors, transverse shear in beams and Hertz
contact stresses, checked against the worked examples of Shigley's Mechanical Engineering
Design (2024 release) and, for Hertz contact (no worked example in the book), by hand."""

from __future__ import annotations

import math

import pytest

import mechcalc.formulas.stress_analysis  # noqa: F401 - registers the formulas
from mechcalc import engine

PRINCIPAL = "structure.principal-stresses.v1"
FAILURE = "structure.static-failure-safety.v1"
SHEAR = "beam.transverse-shear-stress.v1"
HERTZ = "mechanics.hertz-contact-stress.v1"
MPA, KSI, PSI = 1e6, 6894757.293168361, 6894.757293168361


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


def close(value, expected, rel=1e-3):
    return math.isclose(value, expected, rel_tol=rel)


# --- principal stresses -------------------------------------------------------------------


def test_principal_stresses_shigley_example_3_5():
    # σx = 80 MPa, σy = 0, τxy = 50 MPa clockwise on the x face (τxy = −50 MPa here):
    # σ1 = 40 + √(40² + 50²) = 104.0, σ2 = −24.0, τ = 64.0 MPa; 2φp = tan⁻¹(50/40) = 51.3°
    # clockwise, so φp = −25.7°; the maximum-shear element is at 19.3° counterclockwise.
    out = run(PRINCIPAL, normalStressX=inp(80, "MPa"), shearStressXY=inp(-50, "MPa"))
    assert close(out["principalStressA"], 104.0e6)
    assert close(out["principalStressB"], -24.0e6, 2e-3)
    assert close(out["maximumInPlaneShearStress"], 64.0e6)
    assert close(math.degrees(out["principalAngle"]), -25.67, 1e-3)
    assert close(math.degrees(out["maximumShearAngle"]), 19.33, 1e-3)
    assert close(out["averageNormalStress"], 40e6)
    # Opposite signs: the absolute maximum shear equals the in-plane value.
    assert close(out["absoluteMaximumShearStress"], out["maximumInPlaneShearStress"], 1e-12)
    assert out["principalStress2"] == 0


def test_principal_stresses_rotation_shigley_example_3_4():
    # σx = 120, σy = −200, τxy = −60 MPa rotated 35° counterclockwise:
    # σx' = −41.7, σy' = −38.3, τx'y' = −170.9 MPa.
    out = run(
        PRINCIPAL,
        normalStressX=inp(120, "MPa"),
        normalStressY=inp(-200, "MPa"),
        shearStressXY=inp(-60, "MPa"),
        rotationAngle=inp(35, "deg"),
    )
    assert close(out["rotatedNormalStressX"], -41.7e6, 2e-3)
    assert close(out["rotatedNormalStressY"], -38.3e6, 2e-3)
    assert close(out["rotatedShearStress"], -170.9e6)
    # Invariant: σx' + σy' = σx + σy.
    assert close(out["rotatedNormalStressX"] + out["rotatedNormalStressY"], -80e6, 1e-12)


def test_principal_stresses_absolute_maximum_shear_example_3_6():
    # σx = 60, σy = 140, τxy = 50 kpsi (cw, so −50 here): σ1 = 100 + √(40² + 50²) = 164.0,
    # τ12 = 64.0 kpsi but both principal stresses are positive, so τmax = τ13 = 82.0 kpsi.
    out = run(
        PRINCIPAL,
        normalStressX=inp(60, "ksi"),
        normalStressY=inp(140, "ksi"),
        shearStressXY=inp(-50, "ksi"),
    )
    assert close(out["principalStress1"], 164.0 * KSI)
    assert close(out["maximumInPlaneShearStress"], 64.0 * KSI)
    assert close(out["absoluteMaximumShearStress"], 82.0 * KSI)
    assert out["principalStress3"] == 0


def test_principal_stresses_input_errors():
    assert "Give the stresses" in rejected(PRINCIPAL)
    assert "unit" in rejected(PRINCIPAL, normalStressX=inp(80))


# --- static failure -----------------------------------------------------------------------


def test_failure_ductile_shigley_example_5_1():
    # (c) σx = 0, σy = 40, τxy = 45 kpsi, Sy = 100 kpsi: σ' = √(40² + 3·45²) = 87.6 kpsi,
    # n = 1.14; τmax = √(20² + 45²) = 49.2 kpsi, n = 100/(2·49.2) = 1.02; σA, σB = 69.2, −29.2.
    out = run(
        FAILURE,
        normalStressY=inp(40, "ksi"),
        shearStressXY=inp(45, "ksi"),
        yieldStrength=inp(100, "ksi"),
    )
    assert close(out["vonMisesStress"], 87.6 * KSI)
    assert close(out["distortionEnergySafetyFactor"], 1.14, 2e-3)
    assert close(out["maximumShearStress"], 49.2 * KSI)
    assert close(out["maximumShearSafetyFactor"], 1.02, 5e-3)
    assert close(out["principalStress1"], 69.2 * KSI)
    assert close(out["principalStress3"], -29.2 * KSI, 2e-3)
    assert close(out["shearYieldStrength"], 57.7 * KSI)
    # (b) σx = 60, σy = 40, τxy = −15 kpsi: σA, σB = 68.0, 32.0; σ' = 59.0, n = 1.70 (DE),
    # τmax = 34.0 with σ3 = 0, n = 1.47 (MSS).
    out = run(
        FAILURE,
        normalStressX=inp(60, "ksi"),
        normalStressY=inp(40, "ksi"),
        shearStressXY=inp(-15, "ksi"),
        yieldStrength=inp(100, "ksi"),
    )
    assert close(out["distortionEnergySafetyFactor"], 1.70, 3e-3)
    assert close(out["maximumShearSafetyFactor"], 1.47, 3e-3)
    # (d) the same state in compression: σ1 = 0, σ2 = −32.0, σ3 = −68.0, the same factors.
    out = run(
        FAILURE,
        normalStressX=inp(-40, "ksi"),
        normalStressY=inp(-60, "ksi"),
        shearStressXY=inp(15, "ksi"),
        yieldStrength=inp(100, "ksi"),
    )
    assert out["principalStress1"] == 0
    assert close(out["maximumShearSafetyFactor"], 1.47, 3e-3)
    # (e) σ1 = σ2 = σ3 = 30 kpsi: no distortion, no shear, so neither theory predicts yield.
    out = run(
        FAILURE,
        principalStress1=inp(30, "ksi"),
        principalStress2=inp(30, "ksi"),
        principalStress3=inp(30, "ksi"),
        yieldStrength=inp(100, "ksi"),
    )
    assert out["vonMisesStress"] == pytest.approx(0, abs=1e-6)
    assert math.isinf(out["distortionEnergySafetyFactor"])
    assert math.isinf(out["maximumShearSafetyFactor"])


def test_failure_coulomb_mohr_shigley_example_5_2():
    # 25 mm shaft, 230 N·m: τ = 75 MPa, σ1 = 75, σ3 = −75 MPa; Syt = 160, Syc = 170 MPa:
    # n = 1/(75/160 + 75/170) = 1.10, Ssy = 160·170/330 = 82.4 MPa.
    out = run(
        FAILURE,
        principalStress1=inp(75, "MPa"),
        principalStress3=inp(-75, "MPa"),
        yieldStrength=inp(160, "MPa"),
        compressiveYieldStrength=inp(170, "MPa"),
    )
    assert close(out["coulombMohrSafetyFactor"], 1 / (75 / 160 + 75 / 170), 1e-9)
    assert close(out["coulombMohrSafetyFactor"], 1.10, 5e-3)
    assert close(out["coulombMohrShearYieldStrength"], 82.4e6)


def test_failure_brittle_shigley_example_5_5():
    # Grade 30 cast iron, Sut = 31, Suc = 109 kpsi; σx = 142.6F, τxy = 76.4F give
    # σA = 175.8F, σB = −33.2F. With F = 1 lbf the safety factor equals the fracture force:
    # BCM 1/n = 175.8/31000 + 33.2/109000 -> 167 lbf; MM |σB/σA| = 0.189 < 1 -> 31000/175.8
    # = 176 lbf.
    out = run(
        FAILURE,
        normalStressX=inp(142.6, "psi"),
        shearStressXY=inp(76.4, "psi"),
        ultimateTensileStrength=inp(31, "ksi"),
        ultimateCompressiveStrength=inp(109, "ksi"),
    )
    assert close(out["principalStress1"], 175.8 * PSI)
    assert close(out["brittleCoulombMohrSafetyFactor"], 167, 3e-3)
    assert close(out["modifiedMohrSafetyFactor"], 176, 3e-3)
    # Fourth quadrant with |σB/σA| > 1: 1/n = (Suc − Sut)σA/(Suc·Sut) − σB/Suc.
    out = run(
        FAILURE,
        principalStress1=inp(10, "ksi"),
        principalStress2=inp(-50, "ksi"),
        ultimateTensileStrength=inp(31, "ksi"),
        ultimateCompressiveStrength=inp(109, "ksi"),
    )
    expected = 1 / ((109 - 31) * 10 / (109 * 31) + 50 / 109)
    assert close(out["modifiedMohrSafetyFactor"], expected, 1e-9)
    assert close(out["brittleCoulombMohrSafetyFactor"], 1 / (10 / 31 + 50 / 109), 1e-9)


def test_failure_input_errors():
    assert "not both" in rejected(
        FAILURE,
        normalStressX=inp(10, "MPa"),
        principalStress1=inp(10, "MPa"),
        yieldStrength=inp(200, "MPa"),
    )
    assert "yieldStrength" in rejected(FAILURE, normalStressX=inp(10, "MPa"))
    assert "both" in rejected(
        FAILURE, normalStressX=inp(10, "MPa"), ultimateTensileStrength=inp(200, "MPa")
    )
    assert "plane" in rejected(
        FAILURE,
        principalStress1=inp(10, "MPa"),
        principalStress2=inp(5, "MPa"),
        principalStress3=inp(-5, "MPa"),
        ultimateTensileStrength=inp(200, "MPa"),
        ultimateCompressiveStrength=inp(700, "MPa"),
    )


# --- transverse shear ---------------------------------------------------------------------


def test_transverse_shear_shigley_examples_3_9_and_3_10():
    # Example 3–9: 50 mm round peg, V = 40 kN: τmax = 4V/(3A) = 27.2 MPa.
    out = run(SHEAR, shearForce=inp(40, "kN"), section=txt("solid-round"), diameter=inp(50, "mm"))
    assert close(out["maximumShearStress"], 27.2e6, 2e-3)  # 27.16 MPa, book rounds
    assert close(out["averageShearStress"], 40e3 / (math.pi * 0.05**2 / 4), 1e-12)
    # Example 3–10: V = 366 lbf, I = 2.5 in⁴; at the neutral axis Q = 0.961 in³, b = 0.17 in:
    # τ = 828 psi; in the flange Q = 0.830 in³, b = 2.33 in: τ = 52.2 psi.
    common = {"shearForce": inp(366, "lbf"), "section": txt("general")}
    out = run(
        SHEAR,
        **common,
        firstMomentOfArea=inp(0.961, "in³"),
        secondMoment=inp(2.5, "in⁴"),
        widthAtLevel=inp(0.17, "in"),
    )
    assert close(out["shearStress"], 828 * PSI)
    out = run(
        SHEAR,
        **common,
        firstMomentOfArea=inp(0.830, "in³"),
        secondMoment=inp(2.5, "in⁴"),
        widthAtLevel=inp(2.33, "in"),
    )
    assert close(out["shearStress"], 52.2 * PSI)


def test_transverse_shear_rectangle_tube_and_web():
    # 20 × 60 mm rectangle, 12 kN: A = 1200 mm², τmax = 1.5·12000/1200 = 15 MPa; at y = 15 mm
    # (c = 30): 15·(1 − 0.25) = 11.25 MPa. Sy 235 MPa: Ssy = 135.7, n = 9.05.
    out = run(
        SHEAR,
        shearForce=inp(12, "kN"),
        section=txt("rectangle"),
        width=inp(20, "mm"),
        height=inp(60, "mm"),
        distanceFromNeutralAxis=inp(15, "mm"),
        yieldStrength=inp(235, "MPa"),
    )
    assert close(out["maximumShearStress"], 15e6, 1e-12)
    assert close(out["shearStressAtLevel"], 11.25e6, 1e-12)
    assert close(out["safetyFactor"], 235e6 / math.sqrt(3) / 15e6, 1e-12)
    # Tube 60 × 3 mm, 10 kN: A = π/4(60² − 54²) = 537.2 mm², τmax = 2V/A = 37.23 MPa.
    out = run(
        SHEAR,
        shearForce=inp(10, "kN"),
        section=txt("thin-wall-tube"),
        outerDiameter=inp(60, "mm"),
        wallThickness=inp(3, "mm"),
    )
    assert close(out["maximumShearStress"], 2 * 10e3 / (math.pi / 4 * (0.06**2 - 0.054**2)), 1e-12)
    # I-beam web 6 × 180 mm, 50 kN: τ ≈ V/A_web = 46.3 MPa.
    out = run(
        SHEAR,
        shearForce=inp(50, "kN"),
        section=txt("i-beam-web"),
        webThickness=inp(6, "mm"),
        webHeight=inp(180, "mm"),
    )
    assert close(out["maximumShearStress"], 50e3 / (0.006 * 0.18), 1e-12)


def test_transverse_shear_input_errors():
    assert "not used" in rejected(
        SHEAR, shearForce=inp(1, "kN"), section=txt("rectangle"), diameter=inp(10, "mm")
    )
    assert "half" in rejected(
        SHEAR,
        shearForce=inp(1, "kN"),
        section=txt("thin-wall-tube"),
        outerDiameter=inp(10, "mm"),
        wallThickness=inp(5, "mm"),
    )
    assert "within" in rejected(
        SHEAR,
        shearForce=inp(1, "kN"),
        section=txt("solid-round"),
        diameter=inp(10, "mm"),
        distanceFromNeutralAxis=inp(6, "mm"),
    )


# --- Hertz contact ------------------------------------------------------------------------

STEEL = {
    "youngsModulus1": inp(207, "GPa"),
    "poissonRatio1": inp(0.3),
    "youngsModulus2": inp(207, "GPa"),
    "poissonRatio2": inp(0.3),
}


def test_hertz_spheres_by_hand():
    # 25 mm steel ball on a flat, 2 kN: Δ = 2(1 − 0.09)/207e9 = 8.792e-12 1/Pa;
    # a = ∛(3·2000/8 · 8.792e-12 · 0.025) = 0.5484 mm; pmax = 3F/(2πa²) = 3175 MPa.
    out = run(
        HERTZ,
        geometry=txt("spheres"),
        contactForce=inp(2, "kN"),
        diameter1=inp(25, "mm"),
        secondSurface=txt("flat"),
        **STEEL,
    )
    delta = 2 * (1 - 0.3**2) / 207e9
    a = (3 * 2000 / 8 * delta * 0.025) ** (1 / 3)
    assert close(out["contactRadius"], a, 1e-12)
    assert close(out["maximumContactPressure"], 3 * 2000 / (2 * math.pi * a**2), 1e-12)
    # The same ball in a 26 mm spherical seat: 1/d1 − 1/d2 = 1/0.025 − 1/0.026.
    out = run(
        HERTZ,
        geometry=txt("spheres"),
        contactForce=inp(2, "kN"),
        diameter1=inp(25, "mm"),
        diameter2=inp(26, "mm"),
        secondSurface=txt("concave"),
        **STEEL,
    )
    seat = (3 * 2000 / 8 * delta / (1 / 0.025 - 1 / 0.026)) ** (1 / 3)
    assert close(out["contactRadius"], seat, 1e-12)


def test_hertz_cylinders_by_hand():
    # Wheel d = 5 in on a flat rail, l = 2 in, F = 600 lbf, steel on steel (E = 30 Mpsi,
    # ν = 0.292): b = √(2F/(πl)·Δ·d) and pmax = 2F/(πbl).
    out = run(
        HERTZ,
        geometry=txt("cylinders"),
        contactForce=inp(600, "lbf"),
        diameter1=inp(5, "in"),
        secondSurface=txt("flat"),
        contactLength=inp(2, "in"),
        youngsModulus1=inp(30, "Msi"),
        poissonRatio1=inp(0.292),
        youngsModulus2=inp(30, "Msi"),
        poissonRatio2=inp(0.292),
    )
    force, length, d = 600 * 4.4482216152605, 2 * 0.0254, 5 * 0.0254
    delta = 2 * (1 - 0.292**2) / (30e6 * PSI)
    b = math.sqrt(2 * force / (math.pi * length) * delta * d)
    assert close(out["contactHalfWidth"], b, 1e-12)
    assert close(out["maximumContactPressure"], 2 * force / (math.pi * b * length), 1e-12)
    # b = √(2·2669 N/(π·0.0508 m)·8.846e-12·0.127 m) = 0.1939 mm, pmax = 172.6 MPa (25.0 kpsi).
    assert close(out["maximumContactPressure"], 172.6e6, 1e-3)


def test_hertz_subsurface_shear_ratios():
    # Shigley Fig. 3–43 (spheres, ν = 0.3): τmax ≈ 0.31·pmax at z ≈ 0.48a; Fig. 3–45
    # (cylinders): τmax = 0.30·pmax at z = 0.786b, the same for any ν.
    out = run(
        HERTZ,
        geometry=txt("spheres"),
        contactForce=inp(1, "kN"),
        diameter1=inp(20, "mm"),
        diameter2=inp(30, "mm"),
        **STEEL,
    )
    assert close(out["maximumShearStress1"] / out["maximumContactPressure"], 0.310, 5e-3)
    assert close(out["depthOfMaximumShear1"] / out["contactRadius"], 0.48, 1e-2)
    out = run(
        HERTZ,
        geometry=txt("cylinders"),
        contactForce=inp(1, "kN"),
        diameter1=inp(20, "mm"),
        diameter2=inp(30, "mm"),
        contactLength=inp(10, "mm"),
        **{**STEEL, "poissonRatio2": inp(0.25)},
    )
    for body in (1, 2):
        ratio = out[f"maximumShearStress{body}"] / out["maximumContactPressure"]
        assert close(ratio, 0.300, 2e-3)
        assert close(out[f"depthOfMaximumShear{body}"] / out["contactHalfWidth"], 0.786, 2e-3)


def test_hertz_input_errors():
    base = {"contactForce": inp(1, "kN"), "diameter1": inp(20, "mm"), **STEEL}
    assert "diameter2" in rejected(HERTZ, geometry=txt("spheres"), **base)
    assert "larger" in rejected(
        HERTZ,
        geometry=txt("spheres"),
        diameter2=inp(15, "mm"),
        secondSurface=txt("concave"),
        **base,
    )
    assert "contactLength" in rejected(
        HERTZ, geometry=txt("cylinders"), secondSurface=txt("flat"), **base
    )
