"""Reference cases for the machine-design formulas (beams, sections, columns, shafts, fatigue,
vibration). Each expected value is worked by hand from the closed-form equation, or quoted from a
published example where the test name says so, and checked through the MCP ``calculate`` tool so
unit parsing and display are covered too."""

from __future__ import annotations

import math

import pytest

from mechcalc import mcp_server


def exact(formula_id: str, **inputs: str) -> dict[str, float]:
    result = mcp_server.calculate(formula_id, inputs)
    assert "exact" in result, result
    return {name: value["value"] for name, value in result["exact"].items()}


def close(actual: float, expected: float, rel: float = 1e-9) -> bool:
    return math.isclose(actual, expected, rel_tol=rel)


# --- beams: P = 1 kN, L = 1 m, E = 200 GPa, I = 1e6 mm⁴ gives EI = 200 kN·m² -------------

BEAM = {"length": "1 m", "elasticModulus": "200 GPa", "secondMoment": "1000000 mm⁴"}
EI = 200e9 * 1e-6


@pytest.mark.parametrize(
    ("formula_id", "load", "moment", "deflection"),
    [
        ("beam.simply-supported-center-load.v1", "load", 1000 / 4, 1000 / (48 * EI)),
        ("beam.simply-supported-uniform-load.v1", "totalLoad", 1000 / 8, 5 * 1000 / (384 * EI)),
        ("beam.cantilever-end-load.v1", "load", 1000, 1000 / (3 * EI)),
        ("beam.cantilever-uniform-load.v1", "totalLoad", 1000 / 2, 1000 / (8 * EI)),
        ("beam.fixed-fixed-center-load.v1", "load", 1000 / 8, 1000 / (192 * EI)),
        ("beam.fixed-fixed-uniform-load.v1", "totalLoad", 1000 / 12, 1000 / (384 * EI)),
        ("beam.fixed-guided-end-load.v1", "load", 1000 / 2, 1000 / (12 * EI)),
    ],
)
def test_beam_cases(formula_id: str, load: str, moment: float, deflection: float) -> None:
    out = exact(formula_id, **{load: "1 kN"}, **BEAM)
    assert close(out["maximumBendingMoment"], moment)
    assert close(out["maximumDeflection"], deflection)


def test_cantilever_tip_stiffness_and_slope() -> None:
    out = exact("beam.cantilever-end-load.v1", load="1 kN", **BEAM)
    assert close(out["stiffnessAtLoad"], 3 * EI)  # 600 kN/m
    assert close(out["freeEndSlope"], 1000 / (2 * EI))


def test_offset_load_reduces_to_center_load_and_finds_peak_in_long_segment() -> None:
    center = exact(
        "beam.simply-supported-offset-load.v1", load="1 kN", loadPosition="500 mm", **BEAM
    )
    assert close(center["maximumDeflection"], 1000 / (48 * EI))
    assert close(center["maximumDeflectionPosition"], 0.5)
    # a = 0.25 m, b = 0.75 m: peak sits in the longer right segment, mirrored from a = 0.75 m.
    left = exact("beam.simply-supported-offset-load.v1", load="1 kN", loadPosition="250 mm", **BEAM)
    right = exact(
        "beam.simply-supported-offset-load.v1", load="1 kN", loadPosition="750 mm", **BEAM
    )
    assert close(left["maximumDeflection"], right["maximumDeflection"])
    assert close(left["maximumDeflectionPosition"], 1 - right["maximumDeflectionPosition"])
    assert close(left["leftReaction"], 750) and close(
        left["maximumBendingMoment"], 1000 * 0.25 * 0.75
    )
    # By hand: x = √(0.75·1.25/3) = 0.559017 m from the left support when a = 0.75 m.
    assert close(right["maximumDeflectionPosition"], math.sqrt(0.75 * 1.25 / 3))
    assert right["maximumDeflection"] > right["deflectionAtLoad"]


def test_offset_load_outside_span_is_refused() -> None:
    result = mcp_server.calculate(
        "beam.simply-supported-offset-load.v1", {"load": "1 kN", "loadPosition": "1 m", **BEAM}
    )
    assert result["status"] == "error"


# --- sections -----------------------------------------------------------------------------


def test_square_tube_130x130x4() -> None:
    out = exact(
        "section.rectangular-tube.v1",
        outerWidth="130 mm",
        outerHeight="130 mm",
        wallThickness="4 mm",
    )
    # (130⁴ − 122⁴)/12 = 64,076,544/12 = 5,339,712 mm⁴; area 130² − 122² = 2016 mm².
    assert close(out["secondMoment"], 5_339_712e-12)
    assert close(out["area"], 2016e-6)
    assert close(out["sectionModulus"], 5_339_712e-12 / 0.065)


def test_rectangle_strong_and_weak_axes() -> None:
    out = exact("section.rectangle.v1", width="50 mm", height="100 mm")
    assert close(out["secondMoment"], 50 * 100**3 / 12 * 1e-12)  # 4,166,667 mm⁴
    assert close(out["secondMomentWeak"], 100 * 50**3 / 12 * 1e-12)
    assert close(out["minimumRadiusOfGyration"], 0.05 / math.sqrt(12))


def test_round_sections() -> None:
    solid = exact("section.solid-round.v1", diameter="20 mm")
    assert close(solid["secondMoment"], math.pi * 0.02**4 / 64)  # 7854 mm⁴
    assert close(solid["polarSectionModulus"], math.pi * 0.02**3 / 16)
    hollow = exact("section.hollow-round.v1", outerDiameter="40 mm", innerDiameter="30 mm")
    assert close(hollow["polarMoment"], math.pi * (0.04**4 - 0.03**4) / 32)
    assert (
        mcp_server.calculate(
            "section.hollow-round.v1", {"outerDiameter": "30 mm", "innerDiameter": "30 mm"}
        )["status"]
        == "error"
    )


# --- columns ------------------------------------------------------------------------------


def test_euler_pinned_column() -> None:
    out = exact(
        "column.euler-critical-load.v1",
        elasticModulus="200 GPa", secondMoment="1000000 mm⁴", length="2 m", effectiveLengthFactor="1",
    )  # fmt: skip
    assert close(out["criticalLoad"], math.pi**2 * EI / 4)  # 493.48 kN


def test_euler_johnson_switches_at_transition_slenderness() -> None:
    common = {"elasticModulus": "200 GPa", "yieldStrength": "250 MPa", "effectiveLengthFactor": "1"}
    # Solid 20 mm bar: r = 5 mm. (KL/r)t = √(2π²·200e9/250e6) = 125.66.
    section = {"area": f"{math.pi * 100} mm²", "secondMoment": f"{math.pi * 20**4 / 64} mm⁴"}
    slender = exact("column.critical-load.v1", **common, **section, length="1 m")  # KL/r = 200
    assert (
        mcp_server.calculate("column.critical-load.v1", {**common, **section, "length": "1 m"})[
            "results"
        ]["governingMethod"]
        == "euler"
    )
    assert close(slender["criticalStress"], math.pi**2 * 200e9 / 200**2)
    short = mcp_server.calculate(
        "column.critical-load.v1", {**common, **section, "length": "0.4 m"}
    )
    assert short["results"]["governingMethod"] == "johnson"  # KL/r = 80
    expected = 250e6 - (250e6 * 80 / (2 * math.pi)) ** 2 / 200e9
    assert close(short["exact"]["criticalStress"]["value"], expected)
    assert close(
        short["exact"]["transitionSlenderness"]["value"], math.sqrt(2 * math.pi**2 * 200e9 / 250e6)
    )


# --- shafts -------------------------------------------------------------------------------


def test_shaft_torsion_and_twist() -> None:
    out = exact("shaft.torsional-stress.v1", torque="100 N·m", diameter="25 mm")
    assert close(out["maximumShearStress"], 16 * 100 / (math.pi * 0.025**3))  # 32.6 MPa
    twist = exact(
        "shaft.angle-of-twist.v1",
        torque="100 N·m",
        length="1 m",
        shearModulus="79 GPa",
        diameter="25 mm",
    )
    assert close(twist["twistAngle"], 100 / (79e9 * math.pi * 0.025**4 / 32))


def test_shaft_combined_stress_von_mises() -> None:
    out = exact(
        "shaft.combined-stress.v1",
        diameter="30 mm",
        bendingMoment="200 N·m",
        torque="150 N·m",
        yieldStrength="400 MPa",
    )
    sigma = 32 * 200 / (math.pi * 0.03**3)
    tau = 16 * 150 / (math.pi * 0.03**3)
    assert close(out["vonMisesStress"], math.sqrt(sigma**2 + 3 * tau**2))
    assert close(out["yieldSafetyFactor"], 400e6 / math.sqrt(sigma**2 + 3 * tau**2))


def test_static_diameter_gives_back_the_safety_factor() -> None:
    d = exact(
        "shaft.static-minimum-diameter.v1",
        bendingMoment="200 N·m",
        torque="150 N·m",
        yieldStrength="400 MPa",
        safetyFactor="2",
    )["minimumDiameter"]
    back = exact(
        "shaft.combined-stress.v1",
        diameter=f"{d * 1000} mm",
        bendingMoment="200 N·m",
        torque="150 N·m",
        yieldStrength="400 MPa",
    )
    assert close(back["yieldSafetyFactor"], 2, rel=1e-9)


def test_fatigue_diameter_de_goodman() -> None:
    out = exact(
        "shaft.fatigue-minimum-diameter.v1",
        alternatingMoment="70 N·m", meanTorque="45 N·m", bendingStressConcentration="1.7",
        torsionStressConcentration="1.5", enduranceLimit="200 MPa", ultimateStrength="700 MPa", safetyFactor="1.5",
    )  # fmt: skip
    a = 2 * 1.7 * 70
    b = math.sqrt(3) * 1.5 * 45
    assert close(out["minimumDiameter"], (16 * 1.5 / math.pi * (a / 200e6 + b / 700e6)) ** (1 / 3))


# --- fatigue ------------------------------------------------------------------------------


def test_marin_factors_match_published_examples() -> None:
    """Shigley-style examples: Sut = 520 MPa machined gives ka = 0.860; a 32 mm rotating
    shaft gives kb = 0.858."""
    out = exact(
        "fatigue.endurance-limit.v1",
        ultimateStrength="520 MPa",
        surfaceFinish="machined",
        loadType="bending",
        diameter="32 mm",
    )
    assert round(out["surfaceFactor"], 3) == 0.860
    assert round(out["sizeFactor"], 3) == 0.858
    assert close(out["enduranceLimit"], out["surfaceFactor"] * out["sizeFactor"] * 260e6)


def test_endurance_limit_cap_reliability_and_axial() -> None:
    strong = exact(
        "fatigue.endurance-limit.v1",
        ultimateStrength="1600 MPa",
        surfaceFinish="ground",
        loadType="axial",
        reliability="0.99",
    )
    assert close(strong["rotatingBeamEnduranceLimit"], 700e6)
    assert strong["sizeFactor"] == 1 and strong["loadFactor"] == 0.85
    assert round(strong["reliabilityFactor"], 3) == 0.814
    missing = mcp_server.calculate(
        "fatigue.endurance-limit.v1",
        {"ultimateStrength": "600 MPa", "surfaceFinish": "ground", "loadType": "bending"},
    )
    assert missing["status"] == "error"


def test_kf_and_mean_stress_criteria() -> None:
    assert close(
        exact("fatigue.stress-concentration.v1", theoreticalFactor="2", notchSensitivity="0.8")[
            "fatigueFactor"
        ],
        1.8,
    )
    base = {
        "alternatingStress": "100 MPa",
        "meanStress": "150 MPa",
        "enduranceLimit": "250 MPa",
        "ultimateStrength": "700 MPa",
        "yieldStrength": "500 MPa",
    }
    goodman = exact("fatigue.mean-stress-safety.v1", **base, criterion="goodman")
    assert close(goodman["fatigueSafetyFactor"], 1 / (100 / 250 + 150 / 700))
    assert close(goodman["firstCycleYieldSafetyFactor"], 2.0)
    assert close(
        exact("fatigue.mean-stress-safety.v1", **base, criterion="soderberg")[
            "fatigueSafetyFactor"
        ],
        1 / (0.4 + 0.3),
    )
    elliptic = exact("fatigue.mean-stress-safety.v1", **base, criterion="asme-elliptic")[
        "fatigueSafetyFactor"
    ]
    assert close(elliptic, 1 / math.hypot(0.4, 0.3))  # 2.0
    gerber = exact("fatigue.mean-stress-safety.v1", **base, criterion="gerber")[
        "fatigueSafetyFactor"
    ]
    # Gerber's n solves n·σa/Se + (n·σm/Sut)² = 1.
    assert close(gerber * 0.4 + (gerber * 150 / 700) ** 2, 1.0)
    assert gerber > goodman["fatigueSafetyFactor"]
    compressive = exact(
        "fatigue.mean-stress-safety.v1", **{**base, "meanStress": "-50 MPa"}, criterion="goodman"
    )
    assert close(compressive["fatigueSafetyFactor"], 2.5)


def test_sn_line_round_trip_and_infinite_life() -> None:
    base = {
        "ultimateStrength": "600 MPa",
        "enduranceLimit": "250 MPa",
        "fatigueStrengthFraction": "0.9",
    }
    at_1e3 = exact("fatigue.sn-strength-at-life.v1", **base, cycles="1000")["fatigueStrength"]
    at_1e6 = exact("fatigue.sn-strength-at-life.v1", **base, cycles="1000000")["fatigueStrength"]
    assert close(at_1e3, 540e6) and close(at_1e6, 250e6)
    life = exact("fatigue.sn-cycles-to-failure.v1", **base, reversedStress="400 MPa")[
        "cyclesToFailure"
    ]
    back = exact("fatigue.sn-strength-at-life.v1", **base, cycles=str(life))["fatigueStrength"]
    assert close(back, 400e6)
    infinite = mcp_server.calculate(
        "fatigue.sn-cycles-to-failure.v1", {**base, "reversedStress": "200 MPa"}
    )
    assert infinite["exact"]["cyclesToFailure"]["value"] == "Infinity"  # JSON-safe ∞


# --- vibration ----------------------------------------------------------------------------


def test_step_force_doubles_static_deflection_without_damping() -> None:
    out = exact("vibration.step-force-response.v1", force="150 N", stiffness="276 N/mm")
    assert close(out["peakDeflection"], 2 * 150 / 276e3)
    damped = exact(
        "vibration.step-force-response.v1", force="150 N", stiffness="276 N/mm", dampingRatio="0.05"
    )
    assert close(
        damped["dynamicAmplification"], 1 + math.exp(-0.05 * math.pi / math.sqrt(1 - 0.05**2))
    )


def test_residual_vibration_vanishes_at_whole_periods() -> None:
    base = {"force": "150 N", "stiffness": "276 N/mm", "naturalFrequency": "10 Hz"}
    assert (
        exact("vibration.residual-after-pulse.v1", **base, pulseDuration="0.2 s")[
            "residualAmplitude"
        ]
        < 1e-15
    )
    half = exact("vibration.residual-after-pulse.v1", **base, pulseDuration="0.25 s")
    assert close(half["residualAmplitude"], 2 * 150 / 276e3)  # worst case: half a period over
    assert close(half["nextQuietDuration"], 0.3)


def test_settling_time() -> None:
    out = exact(
        "vibration.settling-time.v1",
        initialAmplitude="0.4 mm",
        tolerance="0.05 mm",
        naturalFrequency="10 Hz",
        dampingRatio="0.03",
    )
    assert close(out["settlingTime"], math.log(8) / (0.03 * 2 * math.pi * 10))  # 1.103 s
    assert (
        exact(
            "vibration.settling-time.v1",
            initialAmplitude="0.01 mm",
            tolerance="0.05 mm",
            naturalFrequency="10 Hz",
            dampingRatio="0.03",
        )["settlingTime"]
        == 0
    )


def test_gantry_frame_chain() -> None:
    """Two 2 m aluminium posts (130×130×4 tube) carry an axis whose 30 kg payload accelerates at
    5 m/s²; the frame's moving top mass is 80 kg."""
    S = mcp_server.Step
    result = mcp_server.calculate_chain(
        [
            S(id="sec", formula_id="section.rectangular-tube.v1", inputs={"outerWidth": "130 mm", "outerHeight": "130 mm", "wallThickness": "4 mm"}),
            S(id="post", formula_id="beam.cantilever-end-load.v1", inputs={"load": "75 N", "length": "2 m", "elasticModulus": "69 GPa", "secondMoment": "=sec.secondMoment"}),
            S(id="frame", formula_id="structure.equivalent-stiffness.v1", inputs={"load": "150 N", "deflection": "=post.maximumDeflection"}),
            S(id="fn", formula_id="structure.single-dof-frequency.v1", inputs={"stiffness": "=frame.stiffness", "mass": "80 kg"}),
            S(id="res", formula_id="vibration.residual-after-pulse.v1", inputs={"force": "150 N", "stiffness": "=frame.stiffness", "naturalFrequency": "=fn.naturalFrequency", "pulseDuration": "0.2 s"}),
        ]
    )  # fmt: skip
    k = 2 * 3 * 69e9 * 5_339_712e-12 / 2**3
    fn = math.sqrt(k / 80) / (2 * math.pi)
    assert close(result["steps"]["fn"]["exact"]["naturalFrequency"]["value"], fn)  # 9.354 Hz
    amplitude = result["steps"]["res"]["exact"]["residualAmplitude"]["value"]
    assert close(amplitude, 2 * 150 / k * abs(math.sin(math.pi * fn * 0.2)))  # 0.429 mm


# --- published worked examples -------------------------------------------------------------


def test_shigley_example_7_1() -> None:
    """Shigley 8th ed., Example 7-1 (pp. 358-359): shaft shoulder d = 1.100 in, Ma = 1260
    lbf·in, Tm = 1100 lbf·in, Sut = 105 kpsi, Sy = 82 kpsi, machined, 99 % reliability,
    Kf = 1.58, Kfs = 1.39. Published: Se = 29.3 kpsi, σ'a = 15 235 psi, σ'm = 10 134 psi,
    n = 1.62 (Goodman), 1.87 (Gerber), 1.88 (ASME elliptic), 1.56 (Soderberg)."""
    se = exact(
        "fatigue.endurance-limit.v1", ultimateStrength="105000 psi", surfaceFinish="machined",
        loadType="bending", diameter="1.1 in", reliability="0.99",
    )  # fmt: skip
    assert math.isclose(se["enduranceLimit"] / 6894.757, 29_300, rel_tol=2e-3)
    stresses = {
        "alternatingStress": "15235 psi", "meanStress": "10134 psi", "enduranceLimit": "29300 psi",
        "ultimateStrength": "105000 psi", "yieldStrength": "82000 psi",
    }  # fmt: skip
    published = {"goodman": 1.62, "gerber": 1.87, "asme-elliptic": 1.88, "soderberg": 1.56}
    for criterion, n in published.items():
        got = exact("fatigue.mean-stress-safety.v1", **stresses, criterion=criterion)
        assert math.isclose(got["fatigueSafetyFactor"], n, rel_tol=6e-3), (criterion, got)
    # Solving the same DE-Goodman equation for d at n = 1.62 gives back the 1.100 in shoulder.
    d = exact(
        "shaft.fatigue-minimum-diameter.v1", alternatingMoment="1260 lbf·in", meanTorque="1100 lbf·in",
        bendingStressConcentration="1.58", torsionStressConcentration="1.39",
        enduranceLimit="29300 psi", ultimateStrength="105000 psi", safetyFactor="1.62",
    )["minimumDiameter"]  # fmt: skip
    assert math.isclose(d / 0.0254, 1.100, rel_tol=2e-3)


def test_sn_example_1045_cd() -> None:
    """Hashemite Univ. notes on Shigley 10th ed. Ch. 6, p. 10: 1045 CD steel, Sut = 630 MPa,
    Se = 315 MPa, f = 0.856. Published: Sf at 5×10⁴ cycles = 397.5 MPa, and N at 400 MPa =
    46.14×10³ cycles."""
    base = {
        "ultimateStrength": "630 MPa",
        "enduranceLimit": "315 MPa",
        "fatigueStrengthFraction": "0.856",
    }
    strength = exact("fatigue.sn-strength-at-life.v1", **base, cycles="50000")["fatigueStrength"]
    assert math.isclose(strength, 397.5e6, rel_tol=1e-3)
    cycles = exact("fatigue.sn-cycles-to-failure.v1", **base, reversedStress="400 MPa")[
        "cyclesToFailure"
    ]
    # The notes round b to −0.0779 (unrounded −0.07783); life is that sensitive to b, so the
    # unrounded line gives 46.46×10³, within 1 % of the published 46.14×10³.
    assert math.isclose(cycles, 46.14e3, rel_tol=1e-2)


# --- bracing ------------------------------------------------------------------------------


def test_diagonal_brace_stiffness() -> None:
    """A 20×20×2 mm steel tube diagonal (A = 144 mm²) across a 1.5 m × 2 m bay: Ld = 2.5 m,
    cos θ = 0.6, k = 205e9·144e-6/2.5·0.36 = 4.25 kN/mm."""
    out = exact(
        "brace.diagonal-lateral-stiffness.v1",
        braceArea="144 mm²", elasticModulus="205 GPa", bayWidth="1.5 m", bayHeight="2 m",
        frameStiffness="276 N/mm", lateralLoad="150 N",
    )  # fmt: skip
    brace = 205e9 * 144e-6 / 2.5 * 0.36
    assert close(out["braceLength"], 2.5)
    assert close(out["braceStiffness"], brace)
    assert close(out["totalStiffness"], brace + 276e3)
    assert close(out["lateralDeflection"], 150 / (brace + 276e3))
    assert close(out["braceAxialForce"], 150 * brace / (brace + 276e3) / 0.6)
    two = exact(
        "brace.diagonal-lateral-stiffness.v1",
        braceArea="144 mm²",
        elasticModulus="205 GPa",
        bayWidth="1.5 m",
        bayHeight="2 m",
        effectiveBraces="2",
    )
    assert close(two["braceStiffness"], 2 * brace)
    bad = mcp_server.calculate(
        "brace.diagonal-lateral-stiffness.v1",
        {
            "braceArea": "144 mm²",
            "elasticModulus": "205 GPa",
            "bayWidth": "1.5 m",
            "bayHeight": "2 m",
            "effectiveBraces": "1.5",
        },
    )
    assert bad["status"] == "error"


def test_braced_gantry_chain() -> None:
    """The gantry from test_gantry_frame_chain with one diagonal per side raises the natural
    frequency from 9.4 Hz to above 30 Hz."""
    S = mcp_server.Step
    result = mcp_server.calculate_chain(
        [
            S(id="sec", formula_id="section.rectangular-tube.v1", inputs={"outerWidth": "130 mm", "outerHeight": "130 mm", "wallThickness": "4 mm"}),
            S(id="post", formula_id="beam.cantilever-end-load.v1", inputs={"load": "75 N", "length": "2 m", "elasticModulus": "69 GPa", "secondMoment": "=sec.secondMoment"}),
            S(id="frame", formula_id="structure.equivalent-stiffness.v1", inputs={"load": "150 N", "deflection": "=post.maximumDeflection"}),
            S(id="brace", formula_id="brace.diagonal-lateral-stiffness.v1", inputs={"braceArea": "144 mm²", "elasticModulus": "205 GPa", "bayWidth": "1.5 m", "bayHeight": "2 m", "frameStiffness": "=frame.stiffness"}),
            S(id="fn", formula_id="structure.single-dof-frequency.v1", inputs={"stiffness": "=brace.totalStiffness", "mass": "80 kg"}),
        ]
    )  # fmt: skip
    k = 2 * 3 * 69e9 * 5_339_712e-12 / 2**3 + 205e9 * 144e-6 / 2.5 * 0.36
    assert close(
        result["steps"]["fn"]["exact"]["naturalFrequency"]["value"],
        math.sqrt(k / 80) / (2 * math.pi),
    )
    assert result["steps"]["fn"]["exact"]["naturalFrequency"]["value"] > 30
