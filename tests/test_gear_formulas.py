"""Reference cases for the gear formulas. Expected values are quoted from published worked
examples where the test name says so (KHK Gear Technical Reference, NPTEL Machine Design II,
Shigley SI edition), otherwise worked by hand from the closed-form equation. Every case goes
through the MCP ``calculate`` tool so unit parsing is covered too."""

from __future__ import annotations

import math

import pytest

from mechcalc import mcp_server


def exact(formula_id: str, **inputs: str) -> dict[str, float | str]:
    result = mcp_server.calculate(formula_id, inputs)
    assert "exact" in result, result
    values: dict[str, float | str] = dict(result["results"])  # text outputs appear here only
    values.update({name: value["value"] for name, value in result["exact"].items()})
    return values


def close(actual: float, expected: float, rel: float = 1e-9) -> bool:
    return math.isclose(actual, expected, rel_tol=rel)


def deg(value: float) -> float:
    return math.degrees(value)


# --- spur geometry -------------------------------------------------------------------------


def test_spur_geometry_khk_table_4_1() -> None:
    """KHK Table 4.1: m = 3, α = 20°, z = 12/24."""
    out = exact("gear.spur-geometry.v1", module="3 mm", pinionTeeth="12", gearTeeth="24")
    assert close(out["centreDistance"], 0.054)
    assert close(out["pinionPitchDiameter"], 0.036) and close(out["gearPitchDiameter"], 0.072)
    assert close(out["pinionBaseDiameter"], 0.033829, 1e-5)
    assert close(out["gearBaseDiameter"], 0.067658, 1e-5)
    assert close(out["addendum"], 0.003) and close(out["wholeDepth"], 0.00675)
    assert close(out["pinionTipDiameter"], 0.042) and close(out["gearTipDiameter"], 0.078)
    assert close(out["pinionRootDiameter"], 0.0285) and close(out["gearRootDiameter"], 0.0645)
    # A 12-tooth pinion at 20° is below the interference limit (NPTEL Lecture 4 gives 15).
    assert out["interference"] == "at pinion flank"


def test_spur_geometry_nptel_lecture_4_solution_2() -> None:
    """NPTEL Lecture 4, worked example 1, solution II: m = 2.5, z = 16/40, C = 70 mm."""
    out = exact("gear.spur-geometry.v1", module="2.5 mm", pinionTeeth="16", gearTeeth="40")
    assert close(out["centreDistance"], 0.070)
    assert close(out["dedendum"], 0.003125) and close(out["clearance"], 0.000625)
    assert close(out["pinionRootDiameter"], 0.03375) and close(out["pinionTipDiameter"], 0.045)
    assert close(out["gearRootDiameter"], 0.09375) and close(out["gearTipDiameter"], 0.105)
    assert close(out["gearRatio"], 2.5)
    assert close(out["contactRatio"], 1.607, 1e-3)
    assert out["interference"] == "none"
    assert close(out["basePitch"], math.pi * 0.0025 * math.cos(math.radians(20)))


# --- helical geometry ----------------------------------------------------------------------


def test_helical_geometry_nptel_lecture_12_problem_2() -> None:
    """NPTEL Lecture 12, problem 2: mn = 4 mm, αn = 20°, β = 30°, z = 18/72. The source rounds
    mt to 4.62 mm, so diameters agree to about 0.1 %."""
    out = exact(
        "gear.helical-geometry.v1",
        normalModule="4 mm",
        helixAngle="30 deg",
        pinionTeeth="18",
        gearTeeth="72",
    )
    assert close(deg(out["transversePressureAngle"]), 22.8, 1e-3)
    assert close(out["transverseModule"], 0.00462, 1e-3)
    assert close(out["pinionPitchDiameter"], 0.0832, 1e-3)
    assert close(out["transversePitch"], 0.01451, 1e-3)
    assert close(out["axialPitch"], 0.02513, 1e-3)
    assert close(out["pinionBaseDiameter"], 0.0767, 1e-3)
    assert close(out["addendum"], 0.004) and close(out["dedendum"], 0.005)
    assert close(out["pinionVirtualTeeth"], 27.7, 1e-3)
    assert close(out["gearVirtualTeeth"], 110.9, 1e-3)
    assert close(out["gearRatio"], 4.0)


def test_helical_geometry_khk_table_4_9_diameters() -> None:
    """KHK Table 4.9: mn = 3, αn = 20°, β = 30°, z = 12/60 (diameters unaffected by shift)."""
    out = exact(
        "gear.helical-geometry.v1",
        normalModule="3 mm",
        helixAngle="30 deg",
        pinionTeeth="12",
        gearTeeth="60",
    )
    assert close(deg(out["transversePressureAngle"]), 22.79588, 1e-6)
    assert close(out["pinionPitchDiameter"], 0.041569, 1e-5)
    assert close(out["gearPitchDiameter"], 0.207846, 1e-5)
    assert close(out["pinionBaseDiameter"], 0.038322, 1e-5)
    assert close(out["gearBaseDiameter"], 0.191611, 1e-5)


# --- contact ratio -------------------------------------------------------------------------

NPTEL_PAIR = {
    "pinionTipDiameter": "45 mm",
    "gearTipDiameter": "105 mm",
    "pinionBaseDiameter": f"{40 * math.cos(math.radians(20))} mm",
    "gearBaseDiameter": f"{100 * math.cos(math.radians(20))} mm",
    "pinionTeeth": "16",
}


def test_contact_ratio_nptel_solution_2() -> None:
    out = exact("gear.contact-ratio.v1", centreDistance="70 mm", **NPTEL_PAIR)
    assert close(out["pathOfContact"], 0.011854, 1e-3)
    assert close(out["contactRatio"], 1.607, 1e-3)
    assert close(deg(out["workingPressureAngle"]), 20.0, 1e-9)


def test_contact_ratio_stretched_centre_distance() -> None:
    """NPTEL Lecture 4 part (e): 1.5 % more centre distance gives a 22.21° pressure angle."""
    out = exact("gear.contact-ratio.v1", centreDistance=f"{70 * 1.015} mm", **NPTEL_PAIR)
    assert close(deg(out["workingPressureAngle"]), 22.21, 1e-3)
    assert out["contactRatio"] < 1.607


# --- tooth forces --------------------------------------------------------------------------


def test_tooth_forces_nptel_helical_problem_1() -> None:
    """NPTEL Lecture 12, problem 1: 75 kW at 740 rpm, d = 206.4 mm, αn = 20°, β = 23°."""
    out = exact(
        "gear.tooth-forces.v1",
        pitchDiameter="206.4 mm",
        power="75 kW",
        angularSpeed="740 rpm",
        helixAngle="23 deg",
    )
    assert close(out["pitchLineVelocity"], 8.0, 1e-3)
    assert close(out["tangentialForce"], 9375, 1e-3)
    assert close(out["radialForce"], 3706, 1e-3)
    assert close(out["axialForce"], 3980, 1e-3)
    assert close(out["normalForce"], 10838, 1e-3)
    assert close(deg(out["transversePressureAngle"]), 21.57, 1e-3)


def test_tooth_forces_spur() -> None:
    out = exact("gear.tooth-forces.v1", pitchDiameter="100 mm", torque="50 N·m")
    assert close(out["tangentialForce"], 1000)
    assert close(out["radialForce"], 1000 * math.tan(math.radians(20)))
    # No speed given: power and pitch-line velocity are left out rather than reported as 0.
    assert out["axialForce"] == 0 and "power" not in out and "pitchLineVelocity" not in out
    assert close(out["normalForce"], 1000 / math.cos(math.radians(20)))


# --- Lewis bending -------------------------------------------------------------------------


def test_lewis_bending_by_hand() -> None:
    """Ft = 1 kN, b = 40 mm, m = 3 mm, Y = 0.322 (20 teeth), V = 5 m/s, cut teeth:
    Kv = (6.1 + 5)/6.1, σ = Kv·1000/(0.04·0.003·0.322) = 47.09 MPa."""
    out = exact(
        "gear.lewis-bending-stress.v1",
        tangentialForce="1 kN",
        faceWidth="40 mm",
        module="3 mm",
        teeth="20",
        pitchLineVelocity="5 m/s",
        allowableStress="100 MPa",
    )
    kv = 11.1 / 6.1
    stress = kv * 1000 / (0.04 * 0.003 * 0.322)
    assert close(out["lewisFormFactor"], 0.322)
    assert close(out["velocityFactor"], kv)
    assert close(out["bendingStress"], stress)
    assert close(out["safetyFactor"], 100e6 / stress)
    assert close(out["allowableTangentialForce"], 1000 * 100e6 / stress)


def test_lewis_table_interpolation() -> None:
    out = exact(
        "gear.lewis-bending-stress.v1",
        tangentialForce="1 kN",
        faceWidth="40 mm",
        module="3 mm",
        teeth="23",
        pitchLineVelocity="4 m/s",
        toothProfile="hobbed",
    )
    assert close(out["lewisFormFactor"], 0.334)  # halfway between 22 (0.331) and 24 (0.337)
    assert close(out["velocityFactor"], (3.56 + 2) / 3.56)
    assert "safetyFactor" not in out


# --- contact stress ------------------------------------------------------------------------


def test_contact_stress_shigley_example_14_3() -> None:
    """Shigley (SI) Example 14-3: steel pinion on ASTM No. 50 cast-iron gear, Wt = 1700 N,
    F = 38 mm, dP = 48 mm, dG = 150 mm, Kv = 1.5: σc = 511.5 MPa, n = (578/511.5)² = 1.28."""
    out = exact(
        "gear.spur-contact-stress.v1",
        tangentialForce="1700 N",
        faceWidth="38 mm",
        pinionPitchDiameter="48 mm",
        gearPitchDiameter="150 mm",
        pinionElasticModulus="207 GPa",
        pinionPoissonRatio="0.292",
        gearElasticModulus="100 GPa",
        gearPoissonRatio="0.211",
        velocityFactor="1.5",
        surfaceEnduranceStrength="578 MPa",
    )
    assert close(out["contactStress"], 511.5e6, 1e-3)
    assert close(out["pinionCurvatureRadius"], 0.0082, 2e-3)
    assert close(out["gearCurvatureRadius"], 0.0257, 2e-3)
    assert close(out["loadSafetyFactor"], 1.28, 5e-3)


def test_contact_stress_same_material_default() -> None:
    same = exact(
        "gear.spur-contact-stress.v1",
        tangentialForce="1700 N",
        faceWidth="38 mm",
        pinionPitchDiameter="48 mm",
        gearPitchDiameter="150 mm",
        pinionElasticModulus="207 GPa",
        pinionPoissonRatio="0.3",
    )
    cp = math.sqrt(207e9 / (2 * math.pi * 0.91))
    radii = 2 / (0.048 * math.sin(math.radians(20))) + 2 / (0.150 * math.sin(math.radians(20)))
    expected = cp * math.sqrt(1700 / (0.038 * math.cos(math.radians(20))) * radii)
    assert close(same["contactStress"], expected)


# --- gear trains ---------------------------------------------------------------------------


def test_gear_train_khk_table_2_1() -> None:
    """KHK Table 2.1: 10/24 then 12/30, 1200 rpm in: ratio 6, 200 rpm out, same direction."""
    out = exact(
        "gear.train-ratio.v1",
        stage1DriverTeeth="10",
        stage1DrivenTeeth="24",
        stage2DriverTeeth="12",
        stage2DrivenTeeth="30",
        inputSpeed="1200 rpm",
    )
    assert close(out["overallRatio"], 6.0)
    assert close(out["outputSpeed"], 200 * 2 * math.pi / 60)
    assert out["outputRotation"] == "same as input"
    assert out["stageCount"] == 2


def test_gear_train_single_stage() -> None:
    out = exact(
        "gear.train-ratio.v1",
        stage1DriverTeeth="20",
        stage1DrivenTeeth="60",
        inputTorque="10 N·m",
        stageEfficiency="0.98",
    )
    assert close(out["overallRatio"], 3.0)
    assert close(out["outputTorque"], 29.4)
    assert out["outputRotation"] == "opposite to input"


# --- worm gears ----------------------------------------------------------------------------


def test_worm_nptel_lecture_16_problem_1() -> None:
    """NPTEL Lecture 16, problem 1: double-start worm, m = 4 mm, d1 = 50 mm, 32-tooth wheel,
    20° (axial plane), 2950 rpm, f = 0.024: λ = 9.09°, Vs = 7.82 m/s, η = 0.859."""
    out = exact(
        "gear.worm-geometry-efficiency.v1",
        axialModule="4 mm",
        wormStarts="2",
        wheelTeeth="32",
        wormPitchDiameter="50 mm",
        frictionCoefficient="0.024",
        pressureAnglePlane="axial",
        wormSpeed="2950 rpm",
    )
    # The source prints C = 79 mm, an arithmetic slip for 0.5·(50 + 128) = 89 mm.
    assert close(out["centreDistance"], 0.089)
    assert close(out["wheelPitchDiameter"], 0.128)
    assert close(out["lead"], 0.02512, 1e-3)
    assert close(deg(out["leadAngle"]), 9.09, 1e-3)
    assert close(deg(out["normalPressureAngle"]), 19.77, 1e-3)
    assert close(out["slidingVelocity"], 7.82, 1e-3)
    assert close(out["wheelSpeed"], 184.38 * 2 * math.pi / 60, 1e-4)
    assert close(out["efficiency"], 0.859, 1e-3)
    assert out["selfLocking"] == "no"


def test_worm_khk_table_4_23_and_self_locking() -> None:
    """KHK Table 4.23: mx = 3, double start, d1 = 44 mm, 30-tooth wheel: γ = 7.76517°,
    a = 67 mm. A single start at the same size has tan γ = 3/44, so μ = 0.1 self-locks."""
    out = exact(
        "gear.worm-geometry-efficiency.v1",
        axialModule="3 mm",
        wormStarts="2",
        wheelTeeth="30",
        wormPitchDiameter="44 mm",
        frictionCoefficient="0.05",
    )
    assert close(deg(out["leadAngle"]), 7.76517, 1e-6)
    assert close(out["centreDistance"], 0.067) and close(out["wheelPitchDiameter"], 0.090)
    single = exact(
        "gear.worm-geometry-efficiency.v1",
        axialModule="3 mm",
        wormStarts="1",
        wheelTeeth="30",
        wormPitchDiameter="44 mm",
        frictionCoefficient="0.1",
    )
    limit = math.cos(math.radians(20)) * 3 / 44
    assert close(single["selfLockingFrictionLimit"], limit)
    assert single["selfLocking"] == "yes"
    assert single["efficiency"] < 0.5


# --- bevel gears ---------------------------------------------------------------------------


def test_bevel_khk_table_4_16() -> None:
    """KHK Table 4.16: Σ = 90°, m = 3, z = 20/40: δ = 26.56505°/63.43495°, R = 67.08204 mm."""
    out = exact("gear.straight-bevel-geometry.v1", module="3 mm", pinionTeeth="20", gearTeeth="40")
    assert close(out["pinionPitchDiameter"], 0.060) and close(out["gearPitchDiameter"], 0.120)
    assert close(deg(out["pinionPitchConeAngle"]), 26.56505, 1e-6)
    assert close(deg(out["gearPitchConeAngle"]), 63.43495, 1e-6)
    assert close(out["coneDistance"], 0.06708204, 1e-6)
    assert close(out["maximumFaceWidth"], 0.06708204 / 3, 1e-6)  # KHK uses b = 22 ≤ R/3
    assert out["tangentialForce"] == 0


def test_bevel_nptel_problem_1_sixty_degrees() -> None:
    """NPTEL Lecture 14, problem 1: Σ = 60°, i = 3, d1 = 200 mm, b = 40 mm, 10 kW at 600 rpm:
    γ2 = 46.1°, Ft = 1673 N, gear axial 439 N, gear radial 422 N."""
    torque = 10000 / (600 * 2 * math.pi / 60)
    out = exact(
        "gear.straight-bevel-geometry.v1",
        module="10 mm",
        pinionTeeth="20",
        gearTeeth="60",
        shaftAngle="60 deg",
        faceWidth="40 mm",
        pinionTorque=f"{torque} N·m",
    )
    assert close(deg(out["gearPitchConeAngle"]), 46.1, 1e-3)
    assert close(deg(out["pinionPitchConeAngle"]), 13.9, 1e-3)
    assert close(out["tangentialForce"], 1673, 2e-3)
    assert close(out["gearAxialForce"], 439, 2e-3)
    assert close(out["gearRadialForce"], 422, 2e-3)


def test_bevel_nptel_problem_2_forces() -> None:
    """NPTEL Lecture 14, problem 2: Σ = 90°, m = 5, z = 15/45, b = 30 mm, 5 kW at 960 rpm:
    γ1 = 18.43°, d1av = 65.52 mm, Ft = 1519 N, gear radial 175 N, gear axial 525 N."""
    torque = 5000 / (960 * 2 * math.pi / 60)
    out = exact(
        "gear.straight-bevel-geometry.v1",
        module="5 mm",
        pinionTeeth="15",
        gearTeeth="45",
        faceWidth="30 mm",
        pinionTorque=f"{torque} N·m",
    )
    assert close(deg(out["pinionPitchConeAngle"]), 18.43, 1e-3)
    assert close(out["pinionMeanDiameter"], 0.06552, 1e-3)
    assert close(out["tangentialForce"], 1519, 1e-3)
    assert close(out["gearRadialForce"], 175, 3e-3)
    assert close(out["gearAxialForce"], 525, 3e-3)
    assert close(out["pinionAxialForce"], out["gearRadialForce"])  # 90° pair


# --- refused inputs ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("formula_id", "inputs"),
    [
        ("gear.spur-geometry.v1", {"module": "2 mm", "pinionTeeth": "12.5", "gearTeeth": "40"}),
        (
            "gear.helical-geometry.v1",
            {
                "normalModule": "2 mm",
                "helixAngle": "50 deg",
                "pinionTeeth": "20",
                "gearTeeth": "40",
            },
        ),
        ("gear.contact-ratio.v1", {**NPTEL_PAIR, "centreDistance": "60 mm"}),
        (
            "gear.tooth-forces.v1",
            {"pitchDiameter": "100 mm", "torque": "50 N·m", "power": "1 kW"},
        ),
        ("gear.tooth-forces.v1", {"pitchDiameter": "100 mm", "power": "1 kW"}),
        (
            "gear.lewis-bending-stress.v1",
            {"tangentialForce": "1 kN", "faceWidth": "40 mm", "module": "3 mm"},
        ),
        (
            "gear.spur-contact-stress.v1",
            {
                "tangentialForce": "1 kN",
                "faceWidth": "40 mm",
                "pinionPitchDiameter": "48 mm",
                "gearPitchDiameter": "150 mm",
                "pinionElasticModulus": "207 GPa",
                "pinionPoissonRatio": "0.6",
            },
        ),
        (
            "gear.train-ratio.v1",
            {"stage1DriverTeeth": "10", "stage1DrivenTeeth": "30", "stage3DriverTeeth": "10"},
        ),
        (
            "gear.worm-geometry-efficiency.v1",
            {
                "axialModule": "3 mm",
                "wormStarts": "1",
                "wheelTeeth": "30",
                "wormPitchDiameter": "44 mm",
                "frictionCoefficient": "0.6",
            },
        ),
        (
            "gear.straight-bevel-geometry.v1",
            {"module": "3 mm", "pinionTeeth": "20", "gearTeeth": "40", "pinionTorque": "10 N·m"},
        ),
    ],
)
def test_impossible_inputs_are_refused(formula_id: str, inputs: dict[str, str]) -> None:
    result = mcp_server.calculate(formula_id, inputs)
    assert result["status"] == "error", result
