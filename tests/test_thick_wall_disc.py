"""Thick-walled cylinder stresses (Lamé), thick-cylinder wall thickness (Lamé, Clavarino,
Birnie) and rotating-disc stresses, checked against Shigley Examples 3–17 and 3–18, the
Machinery's Handbook thick-cylinder table example, and by hand."""

from __future__ import annotations

import math

import mechcalc.formulas.thick_wall_disc  # noqa: F401 - registers the formulas
from mechcalc import engine

STRESS = "pressure.thick-wall-cylinder-stress.v1"
THICKNESS = "pressure.thick-wall-cylinder-thickness.v1"
DISC = "flywheel.annular-disc-stress.v1"
PSI = 6894.757293168361
IN = 0.0254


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


# --- thick-walled cylinder stresses -------------------------------------------------------


def test_thick_wall_stress_shigley_example_3_17():
    # 8 in OD, 0.25 in wall (ri = 3.75, ro = 4 in), 774 psi inside, open ends:
    # (σt)max = 774·(16 + 14.0625)/(16 − 14.0625) = 12 009 psi (book: 12 000), (σr)max = −774,
    # τmax = 774·16/1.9375 = 6392 psi.
    out = run(
        STRESS,
        innerDiameter=inp(7.5, "in"),
        wallThickness=inp(0.25, "in"),
        internalPressure=inp(774, "psi(g)"),
    )
    assert close(out["boreTangentialStress"], 12000 * PSI, 1e-3)
    assert close(out["boreRadialStress"], -774 * PSI, 1e-12)
    assert close(out["boreMaximumShearStress"], 6392 * PSI, 1e-4)
    assert out["outerRadialStress"] == 0
    assert "axialStress" not in out
    assert close(out["wallThicknessToInnerRadius"], 0.25 / 3.75, 1e-12)


def test_thick_wall_stress_external_and_closed_ends():
    # Bore 40 mm, OD 80 mm, 30 MPa inside and 10 MPa outside, closed ends:
    # ri² = 400, ro² = 1600 mm², A = (30·400 − 10·1600)/1200 = −3.333 MPa,
    # B = 400·1600·20/1200 = 10 667 MPa·mm²; σt(ri) = A + B/400 = 23.333, σt(ro) = A + B/1600
    # = 3.333, σl = A = −3.333 MPa; at r = 30 mm σr = A − B/900 = −15.185 MPa.
    out = run(
        STRESS,
        innerDiameter=inp(40, "mm"),
        outerDiameter=inp(80, "mm"),
        internalPressure=inp(30, "MPa(g)"),
        externalPressure=inp(10, "MPa(g)"),
        endCondition=txt("closed"),
        evaluationRadius=inp(30, "mm"),
        yieldStrength=inp(250, "MPa"),
    )
    a, b = -10 / 3, 400 * 1600 * 20 / 1200
    assert close(out["boreTangentialStress"], (a + b / 400) * 1e6, 1e-12)
    assert close(out["outerTangentialStress"], (a + b / 1600) * 1e6, 1e-12)
    assert close(out["outerRadialStress"], -10e6, 1e-12)
    assert close(out["axialStress"], a * 1e6, 1e-12)
    assert close(out["radialStressAtRadius"], (a - b / 900) * 1e6, 1e-12)
    bore = (a + b / 400, -30.0, a)
    vm = math.sqrt(
        ((bore[0] - bore[1]) ** 2 + (bore[1] - bore[2]) ** 2 + (bore[2] - bore[0]) ** 2) / 2
    )
    assert close(out["boreVonMisesStress"], vm * 1e6, 1e-12)
    assert close(out["yieldSafetyFactor"], 250 / vm, 1e-12)
    # External pressure only: σt at the bore = −2·po·ro²/(ro² − ri²).
    out = run(
        STRESS,
        innerDiameter=inp(40, "mm"),
        outerDiameter=inp(80, "mm"),
        externalPressure=inp(10, "MPa(g)"),
    )
    assert close(out["boreTangentialStress"], -2 * 10e6 * 1600 / 1200, 1e-12)


def test_thick_wall_stress_input_errors():
    assert "one of them" in rejected(
        STRESS, innerDiameter=inp(40, "mm"), internalPressure=inp(10, "MPa(g)")
    )
    assert "internalPressure" in rejected(
        STRESS, innerDiameter=inp(40, "mm"), outerDiameter=inp(60, "mm")
    )
    assert "larger" in rejected(
        STRESS,
        innerDiameter=inp(40, "mm"),
        outerDiameter=inp(30, "mm"),
        internalPressure=inp(10, "MPa(g)"),
    )
    assert "radius" in rejected(
        STRESS,
        innerDiameter=inp(40, "mm"),
        outerDiameter=inp(60, "mm"),
        internalPressure=inp(10, "MPa(g)"),
        evaluationRadius=inp(40, "mm"),
    )


# --- thick-cylinder wall thickness --------------------------------------------------------


def test_thick_wall_thickness_lame_machinerys_example():
    # Cast-iron cylinder, 10 in bore, 2500 psi, S = 6000 psi: Ro/Ri = √(8500/3500) = 1.558,
    # outside diameter 15.58 in (about 15 5/8 in), wall 2.79 in.
    out = run(
        THICKNESS,
        internalPressure=inp(2500, "psi(g)"),
        innerDiameter=inp(10, "in"),
        allowableStress=inp(6000, "psi"),
        method=txt("lame"),
    )
    assert close(out["radiusRatio"], 1.558, 1e-3)
    assert close(out["wallThickness"], 2.79 * IN, 1e-3)
    assert close(out["outerDiameter"], 15.58 * IN, 1e-3)
    assert close(out["thinWallThickness"], 2500 * 10 / (2 * 6000) * IN, 1e-12)
    # The Lamé wall puts the bore tangential stress of the Lamé solution at exactly S.
    check = run(
        STRESS,
        innerDiameter=inp(10, "in"),
        outerDiameter={"value": out["outerDiameter"], "unit": "m", "source": "user_message"},
        internalPressure=inp(2500, "psi(g)"),
    )
    assert close(check["boreTangentialStress"], 6000 * PSI, 1e-9)


def test_thick_wall_thickness_clavarino_birnie_by_hand():
    # Steel, 100 mm bore, 50 MPa, S = 150 MPa, μ = 0.3:
    # Clavarino √((150 + 0.4·50)/(150 − 1.3·50)) = √2 -> t = 50·(√2 − 1) = 20.71 mm;
    # Birnie √((150 + 0.7·50)/85) = √(185/85) -> t = 50·(1.4753 − 1) = 23.76 mm.
    common = {
        "internalPressure": inp(50, "MPa(g)"),
        "innerDiameter": inp(100, "mm"),
        "allowableStress": inp(150, "MPa"),
        "poissonRatio": inp(0.3),
    }
    out = run(THICKNESS, method=txt("clavarino"), **common)
    assert close(out["wallThickness"], 0.05 * (math.sqrt(2) - 1), 1e-12)
    out = run(THICKNESS, method=txt("birnie"), **common)
    assert close(out["wallThickness"], 0.05 * (math.sqrt(185 / 85) - 1), 1e-12)


def test_thick_wall_thickness_input_errors():
    common = {
        "internalPressure": inp(50, "MPa(g)"),
        "innerDiameter": inp(100, "mm"),
        "allowableStress": inp(150, "MPa"),
    }
    assert "poissonRatio" in rejected(THICKNESS, method=txt("clavarino"), **common)
    assert "poissonRatio" in rejected(
        THICKNESS, method=txt("lame"), poissonRatio=inp(0.3), **common
    )
    assert "too high" in rejected(
        THICKNESS, method=txt("lame"), **{**common, "internalPressure": inp(150, "MPa(g)")}
    )


# --- rotating disc ------------------------------------------------------------------------


def test_rotating_disc_shigley_example_3_18():
    # Steel flywheel, 36 in OD, 8 in bore, 6000 rpm, ν = 0.292, γ = 0.282 lbf/in³
    # (0.282 lb/in³), E = 30 Mpsi: (σt)max = 77 719 psi, τmax = 38 860 psi, (σr)max = 23 260 psi
    # at √(4·18) = 8.485 in, σt(ro) = 20.3 kpsi, Δro = 0.0122 in. The book takes g = 386 in/s²
    # for the mass density, 0.02 % off the standard gravity used here.
    out = run(
        DISC,
        outerDiameter=inp(36, "in"),
        innerDiameter=inp(8, "in"),
        rotationalSpeed=inp(6000, "rpm"),
        density=inp(0.282, "lb/in³"),
        poissonRatio=inp(0.292),
        youngsModulus=inp(30, "Msi"),
        evaluationRadius=inp(18, "in"),
    )
    assert close(out["maximumTangentialStress"], 77719 * PSI, 5e-4)
    assert close(out["maximumShearStress"], 38860 * PSI, 5e-4)
    assert close(out["maximumRadialStress"], 23260 * PSI, 5e-4)
    assert close(out["radiusOfMaximumRadialStress"], 8.485 * IN, 1e-4)
    assert close(out["outerTangentialStress"], 20.3e3 * PSI, 3e-3)
    assert close(out["outerRadiusGrowth"], 0.0122 * IN, 3e-3)
    assert abs(out["radialStressAtRadius"]) < 1e-6 * out["maximumTangentialStress"]


def test_rotating_disc_solid_by_hand():
    # Solid steel disc, 300 mm, 3000 rpm, ρ = 7850 kg/m³, ν = 0.3: the centre stress is
    # σt = σr = ρω²(3 + ν)·ro²/8 = 7850·314.16²·3.3·0.0225/8 = 7.193 MPa.
    omega = 3000 * 2 * math.pi / 60
    out = run(
        DISC,
        outerDiameter=inp(300, "mm"),
        rotationalSpeed=inp(3000, "rpm"),
        density=inp(7850, "kg/m³"),
        poissonRatio=inp(0.3),
        yieldStrength=inp(250, "MPa"),
    )
    centre = 7850 * omega**2 * 3.3 * 0.15**2 / 8
    assert close(out["maximumTangentialStress"], centre, 1e-12)
    assert close(out["maximumRadialStress"], centre, 1e-12)
    assert out["radiusOfMaximumRadialStress"] == 0
    assert close(out["yieldSafetyFactor"], 250e6 / centre, 1e-12)
    # Rim: σt = ρω²(3 + ν)/8·ro²·(1 − (1 + 3ν)/(3 + ν)) = ρω²·ro²·(1 − ν)/4.
    assert close(out["outerTangentialStress"], 7850 * omega**2 * 0.15**2 * 0.7 / 4, 1e-12)


def test_rotating_disc_input_errors():
    common = {
        "rotationalSpeed": inp(3000, "rpm"),
        "density": inp(7850, "kg/m³"),
        "poissonRatio": inp(0.3),
    }
    assert "smaller" in rejected(
        DISC, outerDiameter=inp(100, "mm"), innerDiameter=inp(120, "mm"), **common
    )
    assert "below 0.5" in rejected(
        DISC, outerDiameter=inp(100, "mm"), **{**common, "poissonRatio": inp(0.6)}
    )
