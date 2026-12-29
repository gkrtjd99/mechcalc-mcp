"""Basic stress formulas, and inputs that only some outputs need. Expected values are worked by
hand from the closed-form equations."""

from __future__ import annotations

import math

from mechcalc import mcp_server


def exact(formula_id: str, **inputs: str) -> dict[str, float]:
    result = mcp_server.calculate(formula_id, inputs)
    assert "exact" in result, result
    return {name: value["value"] for name, value in result["exact"].items()}


def close(actual: float, expected: float, rel: float = 1e-9) -> bool:
    return math.isclose(actual, expected, rel_tol=rel)


# --- new formulas -------------------------------------------------------------------------


def test_bending_stress():
    # 1.2 kN·m on a 60 x 100 mm rectangle: Z = b·h²/6 = 1e5 mm³, σ = 12 MPa, n = 250/12.
    out = exact(
        "beam.bending-stress.v1",
        bendingMoment="1.2 kN*m",
        sectionModulus="100000 mm^3",
        yieldStrength="250 MPa",
    )
    assert close(out["bendingStress"], 12e6)
    assert close(out["yieldSafetyFactor"], 250 / 12)
    assert "yieldSafetyFactor" not in exact(
        "beam.bending-stress.v1", bendingMoment="-1.2 kN*m", sectionModulus="100000 mm^3"
    )


def test_bending_stress_chains_from_a_beam_and_section():
    S = mcp_server.Step
    result = mcp_server.calculate_chain(
        [
            S(id="sec", formula_id="section.rectangle.v1", inputs={"width": "60 mm", "height": "100 mm"}),
            S(id="beam", formula_id="beam.simply-supported-center-load.v1", inputs={"load": "4.8 kN", "length": "1 m", "elasticModulus": "200 GPa", "secondMoment": "=sec.secondMoment"}),
            S(id="s", formula_id="beam.bending-stress.v1", inputs={"bendingMoment": "=beam.maximumBendingMoment", "sectionModulus": "=sec.sectionModulus"}),
        ]
    )  # fmt: skip
    stress = result["steps"]["s"]["exact"]["bendingStress"]["value"]
    assert close(stress, 4800 * 1 / 4 / 1e-4)  # M = P·L/4 = 1.2 kN·m, Z = 1e-4 m³


def test_thin_wall_stress():
    # p = 1.5 MPa, D = 600 mm, t = 6 mm: r/t = 50, hoop 75 MPa, axial 37.5 MPa.
    out = exact(
        "pressure.thin-wall-stress.v1",
        internalPressure="1.5 MPa(g)",
        meanDiameter="600 mm",
        wallThickness="6 mm",
        yieldStrength="300 MPa",
    )
    assert close(out["hoopStress"], 75e6)
    assert close(out["axialStress"], 37.5e6)
    assert close(out["radiusToThickness"], 50)
    assert close(out["yieldSafetyFactor"], 4)
    sphere = exact(
        "pressure.thin-wall-stress.v1",
        internalPressure="1.5 MPa(g)",
        meanDiameter="600 mm",
        wallThickness="6 mm",
        shape="sphere",
    )
    assert close(sphere["sphereStress"], 37.5e6) and "hoopStress" not in sphere


def test_thin_wall_needs_gauge_pressure_and_a_thin_wall():
    bad = mcp_server.calculate(
        "pressure.thin-wall-stress.v1",
        {"internalPressure": "1.5 MPa(a)", "meanDiameter": "600 mm", "wallThickness": "6 mm"},
    )
    assert bad["status"] == "error"
    solid = mcp_server.calculate(
        "pressure.thin-wall-stress.v1",
        {"internalPressure": "1 MPa(g)", "meanDiameter": "20 mm", "wallThickness": "10 mm"},
    )
    assert solid["status"] == "error"


def test_suction_cup_holding_force():
    # Two Ø50 mm cups at 70 kPa: A = 1963.5 mm², F = 2·70e3·A = 274.9 N, /2 = 137.4 N.
    area = math.pi * 0.05**2 / 4
    out = exact(
        "vacuum.suction-cup-holding-force.v1",
        cupDiameter="50 mm",
        vacuumPressureDifference="70 kPa(d)",
        cupCount="2",
        safetyFactor="2",
    )
    assert close(out["effectiveArea"], area)
    assert close(out["theoreticalHoldingForce"], 70e3 * area * 2)
    assert close(out["allowableHoldingForce"], 70e3 * area)
    one = exact(
        "vacuum.suction-cup-holding-force.v1",
        cupDiameter="50 mm",
        vacuumPressureDifference="70 kPa(d)",
    )
    assert close(one["theoreticalHoldingForce"], 70e3 * area) and "allowableHoldingForce" not in one


def test_new_formulas_are_found_in_korean_and_english():
    for query, formula_id in [
        ("굽힘응력", "beam.bending-stress.v1"),
        ("bending stress", "beam.bending-stress.v1"),
        ("원주응력 압력용기", "pressure.thin-wall-stress.v1"),
        ("hoop stress", "pressure.thin-wall-stress.v1"),
        ("진공 패드 흡착력", "vacuum.suction-cup-holding-force.v1"),
        ("suction cup holding force", "vacuum.suction-cup-holding-force.v1"),
    ]:
        hits = [h["formula_id"] for h in mcp_server.search_formulas(query)["items"]]
        assert formula_id in hits[:3], (query, hits)


# --- inputs that only some outputs need ---------------------------------------------------


def test_bearing_life_without_speed_or_required_life():
    out = exact(
        "bearing.basic-rating-life.v2",
        dynamicLoadRating="13.5 kN",
        equivalentLoad="1.5 kN",
        lifeExponent="3",
    )
    assert close(out["lifeRevolutions"], 9**3 * 1e6)
    assert "lifeHours" not in out
    result = mcp_server.calculate(
        "bearing.basic-rating-life.v2",
        {"dynamicLoadRating": "13.5 kN", "equivalentLoad": "1.5 kN", "lifeExponent": "3",
         "angularSpeed": "1500 rpm"},
    )  # fmt: skip
    assert close(result["exact"]["lifeHours"]["value"], 9**3 * 1e6 / 25)
    assert not result.get("checks"), result.get("checks")


def test_bearing_required_life_needs_speed():
    result = mcp_server.calculate(
        "bearing.basic-rating-life.v2",
        {"dynamicLoadRating": "13.5 kN", "equivalentLoad": "1.5 kN", "lifeExponent": "3",
         "requiredLife": "20000 h"},
    )  # fmt: skip
    assert result["status"] == "error" and "angularSpeed" in result.get("detail", "")


def test_gearbox_converts_only_what_is_given():
    out = exact("gearbox.kinematics.v1", loadInertia="0.0125 kg*m^2", ratio="5")
    assert close(out["reflectedInertia"], 0.0125 / 25)
    assert set(out) == {"reflectedInertia"}
    torque = mcp_server.calculate("gearbox.kinematics.v1", {"loadTorque": "10 N*m", "ratio": "5"})
    assert torque["status"] == "error" and "efficiency" in torque.get("detail", "")
    nothing = mcp_server.calculate("gearbox.kinematics.v1", {"ratio": "5"})
    assert nothing["status"] == "error"


def test_inertia_torque_without_rotor_inertia():
    out = exact(
        "mechanics.rest-to-speed-inertia-torque.v1",
        loadInertiaAtMotorAxis="0.002 kg*m^2",
        targetAngularSpeed="3000 rpm",
        accelerationTime="0.1 s",
        conditionsConfirmed="true",
    )
    assert close(out["loadInertialTorque"], 0.002 * 3000 * 2 * math.pi / 60 / 0.1)
    assert "totalInertialTorque" not in out


def test_cylinder_extend_area_without_rod():
    out = exact("pneumatic.cylinder-areas.v2", boreDiameter="50 mm")
    assert close(out["extendArea"], math.pi * 0.05**2 / 4)
    assert set(out) == {"extendArea"}


def test_single_spur_gear():
    out = exact("gear.spur-geometry.v1", module="2 mm", pinionTeeth="25")
    assert close(out["pinionPitchDiameter"], 0.05)
    assert close(out["pinionTipDiameter"], 0.054)
    assert "centreDistance" not in out and "gearPitchDiameter" not in out


def test_chain_speed_from_the_small_sprocket_only():
    out = exact(
        "chain.drive-geometry.v1",
        chainPitch="12.7 mm",
        smallSprocketTeeth="17",
        smallSprocketSpeed="300 rpm",
    )
    assert close(out["chainMeanSpeed"], 17 * 0.0127 * 300 / 60)
    assert "chainLinks" not in out and "speedRatio" not in out
    ratio = exact(
        "chain.drive-geometry.v1",
        chainPitch="12.7 mm",
        smallSprocketTeeth="17",
        largeSprocketTeeth="34",
    )
    assert close(ratio["speedRatio"], 2) and "chainLinks" not in ratio


def test_shaft_stress_without_yield_strength():
    out = exact(
        "shaft.combined-stress.v1", diameter="30 mm", bendingMoment="200 N·m", torque="150 N·m"
    )
    bending = 32 * 200 / (math.pi * 0.03**3)
    shear = 16 * 150 / (math.pi * 0.03**3)
    assert close(out["vonMisesStress"], math.sqrt(bending**2 + 3 * shear**2))
    assert "yieldSafetyFactor" not in out


def test_key_stress_without_strengths():
    base = dict(
        torque="100 N·m",
        shaftDiameter="25 mm",
        keyWidth="8 mm",
        keyHeight="7 mm",
        keyLength="30 mm",
    )
    out = exact("key.parallel-key-stress.v1", **base)
    assert close(out["keyShearStress"], 8000 / (0.008 * 0.03))
    assert close(out["keyBearingStress"], 2 * 8000 / (0.007 * 0.03))
    assert set(out) == {
        "shaftSurfaceForce",
        "keyShearStress",
        "bearingHeight",
        "keyBearingStress",
    }
    full = exact("key.parallel-key-stress.v1", keyYieldStrength="400 MPa", **base)
    assert "governingSafetyFactor" in full and "minimumKeyLength" in full


def test_fillet_weld_stress_without_allowable():
    out = exact("weld.fillet-direct-shear.v1", load="20 kN", legSize="6 mm", weldLength="100 mm")
    assert close(out["throatShearStress"], 20000 / (0.707 * 0.006 * 0.1))
    assert "safetyFactor" not in out and "minimumWeldLength" not in out


def test_spring_stress_from_deflection_without_strength():
    out = exact(
        "spring.compression-static-design.v1",
        wireDiameter="2 mm",
        meanCoilDiameter="16 mm",
        shearModulus="79 GPa",
        totalCoils="10",
        endType="squared-ground",
        deflection="10 mm",
    )
    rate = 0.002**4 * 79e9 / (8 * 0.016**3 * 8)
    kb = (4 * 8 + 2) / (4 * 8 - 3)
    assert close(out["springRate"], rate)
    assert close(out["workingStress"], kb * 8 * rate * 0.01 * 0.016 / (math.pi * 0.002**3))
    assert "safetyFactorAtSolid" not in out and "pitch" not in out


def test_timing_belt_speed_from_the_small_pulley_only():
    out = exact(
        "belt.timing-belt-geometry.v1",
        beltPitch="5 mm",
        smallPulleyTeeth="20",
        angularSpeed="1500 rpm",
    )
    assert close(out["beltSpeed"], 20 * 0.005 * 1500 / 60)
    assert "beltTeeth" not in out


def test_ballscrew_travel_life_without_speed():
    out = exact(
        "ballscrew.life.v1",
        dynamicLoadRating="10 kN",
        meanAxialLoad="2 kN",
        loadFactor="1.2",
        lead="10 mm",
    )
    revolutions = (10 / 2.4) ** 3 * 1e6
    assert close(out["lifeDistance"], revolutions * 0.01)
    assert "lifeHours" not in out
