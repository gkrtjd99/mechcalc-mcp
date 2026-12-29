"""Reference cases for the belt and chain drive formulas. Published examples are named in each
test (NPTEL IIT Kharagpur Module 13, the GCU belt-drive worked examples, the Gates Belt Sizing
Guide and Khurmi's chain drive chapter); the rest are worked by hand from the closed-form
equations. Every case runs through the MCP ``calculate`` tool so unit parsing is covered too."""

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


def refused(formula_id: str, **inputs: str) -> bool:
    return mcp_server.calculate(formula_id, inputs)["status"] == "error"


DEG = math.pi / 180


# --- belt geometry ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("small", "large", "centre", "beta_deg", "length_mm"),
    [
        # NPTEL Module 13 Lesson 1 sample: beta = 8.63 deg, alpha_S = 162.75 deg, L = 3436 mm.
        ("300 mm", "600 mm", "1000 mm", 8.63, 3436),
        # Lesson 2 sample: beta = 3.25 deg, L = 4151 mm.
        ("280 mm", "450 mm", "1500 mm", 3.25, 4151),
        # Lesson 3 sample: beta = 3.92 deg, L = 4444 mm.
        ("355 mm", "560 mm", "1500 mm", 3.92, 4444),
    ],
)
def test_nptel_open_belt_geometry(
    small: str, large: str, centre: str, beta_deg: float, length_mm: float
) -> None:
    out = exact(
        "belt.drive-geometry.v1",
        smallPulleyDiameter=small,
        largePulleyDiameter=large,
        centreDistance=centre,
    )
    assert math.isclose(out["smallWrapAngle"], (180 - 2 * beta_deg) * DEG, rel_tol=2e-4)
    assert math.isclose(out["largeWrapAngle"], (180 + 2 * beta_deg) * DEG, rel_tol=2e-4)
    assert math.isclose(out["beltPitchLengthApproximate"], length_mm / 1000, rel_tol=2e-4)
    # The exact tangent-line length is within 0.01 % of the series form here.
    assert math.isclose(out["beltPitchLength"], out["beltPitchLengthApproximate"], rel_tol=1e-4)


def test_crossed_belt_geometry() -> None:
    # By hand: phi = asin(0.45), theta = pi + 2 phi; L = 2·√(1 − 0.45²) + 0.45·theta (m).
    out = exact(
        "belt.drive-geometry.v1",
        smallPulleyDiameter="300 mm",
        largePulleyDiameter="600 mm",
        centreDistance="1000 mm",
        arrangement="crossed",
    )
    theta = math.pi + 2 * math.asin(0.45)
    assert close(out["smallWrapAngle"], theta) and close(out["largeWrapAngle"], theta)
    assert close(out["beltPitchLength"], math.sqrt(4 - 0.81) + 0.45 * theta)
    assert close(out["beltPitchLengthApproximate"], 2 + math.pi * 0.45 + 0.81 / 4)


def test_centre_distance_round_trip() -> None:
    # NPTEL Lesson 3: 355/560 mm sheaves at C = 1500 mm. Feeding back the series length must
    # give 1500 mm from the closed-form inverse, and the exact length gives 1500 mm exactly.
    forward = exact(
        "belt.drive-geometry.v1",
        smallPulleyDiameter="355 mm",
        largePulleyDiameter="560 mm",
        centreDistance="1500 mm",
    )
    approx = exact(
        "belt.centre-distance-from-length.v1",
        beltPitchLength=f"{forward['beltPitchLengthApproximate'] * 1000!r} mm",
        smallPulleyDiameter="355 mm",
        largePulleyDiameter="560 mm",
    )
    assert close(approx["centreDistanceApproximate"], 1.5, 1e-9)
    exact_back = exact(
        "belt.centre-distance-from-length.v1",
        beltPitchLength=f"{forward['beltPitchLength'] * 1000!r} mm",
        smallPulleyDiameter="355 mm",
        largePulleyDiameter="560 mm",
    )
    assert close(exact_back["centreDistance"], 1.5, 1e-9)
    assert close(exact_back["smallWrapAngle"], forward["smallWrapAngle"], 1e-9)


def test_gates_equal_pulley_centre_distance() -> None:
    # Gates Belt Sizing Guide, linear positioning example: 1232 teeth × 5 mm = 6160 mm on two
    # 32-tooth AT5 pulleys (d = 50.93 mm) sits at C = 3000 mm, C = (L − πd)/2.
    d = f"{5 * 32 / math.pi!r} mm"
    out = exact(
        "belt.centre-distance-from-length.v1",
        beltPitchLength="6160 mm",
        smallPulleyDiameter=d,
        largePulleyDiameter=d,
    )
    assert close(out["centreDistance"], 3.0, 1e-9)
    assert close(out["centreDistanceApproximate"], 3.0, 1e-9)


# --- pulley selection ------------------------------------------------------------------------


def test_nptel_pulley_selection() -> None:
    # Lesson 2: 1440 → 900 rpm at 20 m/s gives dS = 265.3 mm, dL = 1.6·265.3 = 424.5 mm.
    flat = exact(
        "belt.pulley-size-from-speed-ratio.v1",
        driverSpeed="1440 rpm",
        drivenSpeed="900 rpm",
        designBeltSpeed="20 m/s",
    )
    assert close(flat["speedRatio"], 1.6)
    assert math.isclose(flat["driverDiameter"], 0.2653, rel_tol=1e-3)
    assert math.isclose(flat["requiredDrivenDiameter"], 0.4245, rel_tol=1e-3)
    # Lesson 3 (V-belt): at 25 m/s, dS = 331.6 mm and dL = 530.6 mm.
    vee = exact(
        "belt.pulley-size-from-speed-ratio.v1",
        driverSpeed="1440 rpm",
        drivenSpeed="900 rpm",
        designBeltSpeed="25 m/s",
    )
    assert math.isclose(vee["driverDiameter"], 0.3316, rel_tol=1e-3)
    assert math.isclose(vee["requiredDrivenDiameter"], 0.5306, rel_tol=1e-3)
    # Lesson 2 then picks stock 280/450 mm, a ratio of 1.607: driven speed 896 rpm.
    stock = exact(
        "belt.pulley-size-from-speed-ratio.v1",
        driverSpeed="1440 rpm",
        drivenSpeed="900 rpm",
        driverDiameter="280 mm",
        chosenDrivenDiameter="450 mm",
    )
    assert close(stock["actualDrivenSpeed"], 1440 * 280 / 450 * math.pi / 30)
    assert close(stock["drivenSpeedError"], 280 * 1.6 / 450 - 1)


def test_pulley_slip_and_thickness() -> None:
    # By hand: (d2 + t) = (d1 + t)(1 − s)·i with d1 = 200 mm, t = 5 mm, s = 0.02, i = 2.
    out = exact(
        "belt.pulley-size-from-speed-ratio.v1",
        driverSpeed="1000 rpm",
        drivenSpeed="500 rpm",
        driverDiameter="200 mm",
        beltSlip="0.02",
        beltThickness="5 mm",
    )
    assert close(out["requiredDrivenDiameter"], 0.205 * 0.98 * 2 - 0.005)
    assert close(out["beltSpeed"], 1000 * math.pi / 30 * 0.205 / 2)
    assert close(out["actualDrivenSpeed"], 500 * math.pi / 30)


# --- belt tensions ---------------------------------------------------------------------------


def test_gcu_flat_belt_problem_1() -> None:
    # GCU Problem 1: 360 mm pulley at 180 rpm, mu = 0.35, lap 145 deg; T1 = 500 N, T2 = 206.2 N
    # at P = 997 W. Run in reverse: 997 W gives back T1 ≈ 500 N.
    out = exact(
        "belt.flat-belt-tensions.v1",
        transmittedPower="997 W",
        beltSpeed=f"{math.pi * 0.36 * 3!r} m/s",
        frictionCoefficient="0.35",
        wrapAngle="145 deg",
    )
    assert math.isclose(out["tensionRatio"], 2.425, rel_tol=1e-3)
    assert math.isclose(out["tightSideTension"], 500, rel_tol=1e-3)
    assert math.isclose(out["slackSideTension"], 206.2, rel_tol=1e-3)


def test_flat_belt_centrifugal_and_shaft_load() -> None:
    # By hand: P = 10 kW, v = 20 m/s, mu·theta = 0.3·pi, rho·A = 1000·(100·5 mm²) = 0.5 kg/m.
    out = exact(
        "belt.flat-belt-tensions.v1",
        transmittedPower="10 kW",
        beltSpeed="20 m/s",
        frictionCoefficient="0.3",
        wrapAngle="180 deg",
        beltDensity="1000 kg/m³",
        beltSectionArea="500 mm²",
        serviceFactor="1.2",
    )
    ratio = math.exp(0.3 * math.pi)
    pull = 1.2 * 10000 / 20
    tc = 0.5 * 400
    t1 = tc + pull * ratio / (ratio - 1)
    assert close(out["centrifugalTension"], tc)
    assert close(out["tightSideTension"], t1)
    assert close(out["slackSideTension"], t1 - pull)
    assert close(out["initialTension"], t1 - pull / 2 - tc)
    # At 180 deg wrap the shaft carries both spans less Tc in line.
    assert close(out["shaftLoad"], 2 * t1 - pull - 2 * tc)


def test_gcu_v_belt_problems() -> None:
    # GCU Problem 2: 30 kW, 160 mm at 450 rpm, lap 170 deg, groove 40 deg, mu = 0.35:
    # ratio 20.83, total T1 = 8359 N, so 8359/1560 = 5.36 → 6 belts.
    two = exact(
        "belt.v-belt-tensions.v1",
        transmittedPower="30 kW",
        beltSpeed=f"{math.pi * 0.16 * 7.5!r} m/s",
        frictionCoefficient="0.35",
        wrapAngle="170 deg",
        grooveAngle="40 deg",
    )
    assert math.isclose(two["tensionRatio"], 20.83, rel_tol=5e-4)
    assert math.isclose(two["effectiveTension"], 7958, rel_tol=1e-4)
    assert math.isclose(two["tightSideTension"], 8359, rel_tol=1e-4)
    assert math.ceil(two["tightSideTension"] / 1560) == 6
    # GCU Problem 3: 24 kW, 150 mm at 600 rpm, wrap 2.9915 rad, mu = 0.31: ratio 15.05,
    # T1 = 5455 N, 11 belts at 500 N each. The wrap comes from the drive geometry.
    geometry = exact(
        "belt.drive-geometry.v1",
        smallPulleyDiameter="150 mm",
        largePulleyDiameter="300 mm",
        centreDistance="1000 mm",
    )
    assert math.isclose(geometry["smallWrapAngle"], 2.9915, rel_tol=1e-4)
    three = exact(
        "belt.v-belt-tensions.v1",
        transmittedPower="24 kW",
        beltSpeed=f"{math.pi * 0.15 * 10!r} m/s",
        frictionCoefficient="0.31",
        wrapAngle=f"{geometry['smallWrapAngle']!r} rad",
        grooveAngle="40 deg",
    )
    assert math.isclose(three["tensionRatio"], 15.05, rel_tol=5e-4)
    assert math.isclose(three["tightSideTension"], 5455.42, rel_tol=2e-4)
    assert math.ceil(three["tightSideTension"] / 500) == 11


def test_v_belt_count_shares_power() -> None:
    base = {
        "transmittedPower": "30 kW",
        "beltSpeed": "20 m/s",
        "frictionCoefficient": "0.3",
        "wrapAngle": "160 deg",
        "grooveAngle": "38 deg",
    }
    one = exact("belt.v-belt-tensions.v1", **base)
    three = exact("belt.v-belt-tensions.v1", **base, beltCount="3")
    assert close(three["tightSideTension"], one["tightSideTension"] / 3)
    assert close(three["shaftLoad"], one["shaftLoad"])
    assert close(one["effectiveFrictionCoefficient"], 0.3 / math.sin(19 * DEG))


def test_nptel_flat_belt_section() -> None:
    # Lesson 1 sample: 20 kW at 22.62 m/s, mu·alpha = 0.20·3.44 rad, sigma = 2 MPa,
    # rho = 1000 kg/m³, t = 5 mm: b ≈ 240 mm.
    one = exact(
        "belt.flat-belt-section-from-stress.v1",
        transmittedPower="20 kW",
        beltSpeed=f"{math.pi * 0.3 * 24!r} m/s",
        frictionCoefficient="0.20",
        wrapAngle="3.44 rad",
        allowableStress="2 MPa",
        beltThickness="5 mm",
        beltDensity="1000 kg/m³",
    )
    assert math.isclose(one["tensionRatio"], 1.99, rel_tol=1e-3)
    assert math.isclose(one["requiredWidth"], 0.240, rel_tol=1e-2)
    # Lesson 2 sample: 26 kW design power, 20 m/s, mu·alpha = 0.4·3.03: bt = 1156.78 mm².
    two = exact(
        "belt.flat-belt-section-from-stress.v1",
        transmittedPower="20 kW",
        serviceFactor="1.3",
        beltSpeed="20 m/s",
        frictionCoefficient="0.4",
        wrapAngle="3.03 rad",
        allowableStress="2 MPa",
        beltThickness="6.5 mm",
        beltDensity="1000 kg/m³",
    )
    assert math.isclose(two["requiredSectionArea"], 1156.78e-6, rel_tol=1e-4)
    assert two["requiredWidth"] < 0.180  # the lesson's 180 mm standard width suffices


# --- timing belts ----------------------------------------------------------------------------


def test_gates_timing_belt_examples() -> None:
    # Gates linear positioning example: AT5, 32 teeth, C = 3000 mm → d = 50.93 mm,
    # 1232 belt teeth, 16 teeth in mesh.
    metric = exact(
        "belt.timing-belt-geometry.v1",
        beltPitch="5 mm",
        smallPulleyTeeth="32",
        largePulleyTeeth="32",
        centreDistance="3000 mm",
    )
    assert math.isclose(metric["smallPitchDiameter"], 0.05093, rel_tol=1e-4)
    assert close(metric["beltTeeth"], 1232)
    assert close(metric["beltPitchLength"], 6.16)
    assert close(metric["teethInMesh"], 16)
    # Gates conveying example: H pitch (0.5 in), 22 teeth, C = 336 in → 1366 teeth, 11 in mesh.
    inch = exact(
        "belt.timing-belt-geometry.v1",
        beltPitch="0.5 in",
        smallPulleyTeeth="22",
        largePulleyTeeth="22",
        centreDistance="336 in",
    )
    assert close(inch["beltTeeth"], 1366)
    assert close(inch["teethInMesh"], 11)


def test_timing_belt_unequal_pulleys() -> None:
    # By hand: p = 5 mm, z = 20/40, C = 200 mm; d = 31.831/63.662 mm.
    out = exact(
        "belt.timing-belt-geometry.v1",
        beltPitch="5 mm",
        smallPulleyTeeth="20",
        largePulleyTeeth="40",
        centreDistance="200 mm",
    )
    d1, d2 = 0.1 / math.pi, 0.2 / math.pi
    assert close(out["beltTeeth"], 80 + 30 + 0.005 / 0.8 * (20 / math.pi) ** 2)
    assert close(out["teethInMesh"], 20 * (0.5 - (d2 - d1) / (2 * math.pi * 0.2)))
    assert math.isclose(out["beltPitchLength"] / 0.005, out["beltTeeth"], rel_tol=1e-4)


# --- roller chains ---------------------------------------------------------------------------


def test_khurmi_chain_example_geometry() -> None:
    # Khurmi Example 21.1: p = 19.05 mm, T1 = 25, T2 = 72, x = 568 mm, N1 = 1000 rpm →
    # d1 = 152 mm, d2 = 436 mm, K = 110, L = 2096 mm, v1 = π·d1·N1 = 7.96 m/s.
    out = exact(
        "chain.drive-geometry.v1",
        chainPitch="19.05 mm",
        smallSprocketTeeth="25",
        largeSprocketTeeth="72",
        centreDistance="568 mm",
        smallSprocketSpeed="1000 rpm",
    )
    assert math.isclose(out["smallPitchDiameter"], 0.152, rel_tol=1e-3)
    assert math.isclose(out["largePitchDiameter"], 0.436, rel_tol=2e-3)
    assert math.isclose(out["chainLinks"], 110, rel_tol=1e-3)
    assert out["chainLinksEven"] == 110
    assert math.isclose(out["chainLength"], 2.096, rel_tol=1e-3)
    assert math.isclose(out["pitchLineSpeedMaximum"], 7.96, rel_tol=1e-3)
    assert close(out["chainMeanSpeed"], 25 * 0.01905 * 1000 / 60)
    assert close(out["speedRatio"], 72 / 25)


def test_chordal_speed_variation() -> None:
    # Khurmi Art. 21.15: an 11-tooth sprocket gives about 4 % speed variation.
    out = exact(
        "chain.drive-geometry.v1",
        chainPitch="12.7 mm",
        smallSprocketTeeth="11",
        largeSprocketTeeth="22",
        centreDistance="500 mm",
    )
    assert math.isclose(out["chordalSpeedVariation"], 0.04, abs_tol=1e-3)
    # No sprocket speed given: the speeds are left out rather than reported as 0.
    assert "chainMeanSpeed" not in out and "largeSprocketSpeed" not in out


def test_chain_centre_distance_round_trip() -> None:
    # Khurmi Example 21.1 in reverse: 110 links of 19.05 mm on 25/72 teeth sit at x ≈ 568 mm.
    out = exact(
        "chain.centre-distance-from-links.v1",
        chainPitch="19.05 mm",
        smallSprocketTeeth="25",
        largeSprocketTeeth="72",
        chainLinks="110",
    )
    assert math.isclose(out["centreDistance"], 0.568, rel_tol=1e-3)
    back = exact(
        "chain.drive-geometry.v1",
        chainPitch="19.05 mm",
        smallSprocketTeeth="25",
        largeSprocketTeeth="72",
        centreDistance=f"{out['centreDistance']!r} m",
    )
    assert close(back["chainLinks"], 110, 1e-9)


def test_khurmi_chain_load_and_safety() -> None:
    # Khurmi Example 21.1: 15 kW at 7.96 m/s against a 59 kN breaking load. 15000/7.96 is
    # 1884 N and the factor 31.3 (the book prints 1844 N and 32, an arithmetic slip).
    out = exact(
        "chain.working-load-safety.v1",
        transmittedPower="15 kW",
        chainSpeed="7.96 m/s",
        ratedLoad="59 kN",
    )
    assert close(out["chainPull"], 15000 / 7.96)
    assert math.isclose(out["safetyFactor"], 31.3, rel_tol=1e-3)
    shock = exact(
        "chain.working-load-safety.v1",
        transmittedPower="15 kW",
        chainSpeed="7.96 m/s",
        ratedLoad="59 kN",
        serviceFactor="1.875",
    )
    assert close(shock["designChainPull"], 1.875 * 15000 / 7.96)


# --- refusals --------------------------------------------------------------------------------


def test_impossible_inputs_are_refused() -> None:
    # Pulleys overlapping, swapped diameters, too-short belt, both or neither sizing inputs,
    # fractional teeth, too few links and a groove angle of 180 deg.
    assert refused(
        "belt.drive-geometry.v1",
        smallPulleyDiameter="300 mm",
        largePulleyDiameter="600 mm",
        centreDistance="400 mm",
    )
    assert refused(
        "belt.drive-geometry.v1",
        smallPulleyDiameter="600 mm",
        largePulleyDiameter="300 mm",
        centreDistance="1000 mm",
    )
    assert refused(
        "belt.centre-distance-from-length.v1",
        beltPitchLength="1000 mm",
        smallPulleyDiameter="300 mm",
        largePulleyDiameter="600 mm",
    )
    assert refused(
        "belt.pulley-size-from-speed-ratio.v1", driverSpeed="1440 rpm", drivenSpeed="900 rpm"
    )
    assert refused(
        "belt.pulley-size-from-speed-ratio.v1",
        driverSpeed="1440 rpm",
        drivenSpeed="900 rpm",
        driverDiameter="200 mm",
        designBeltSpeed="20 m/s",
    )
    assert refused(
        "belt.timing-belt-geometry.v1",
        beltPitch="5 mm",
        smallPulleyTeeth="20.5",
        largePulleyTeeth="40",
        centreDistance="200 mm",
    )
    assert refused(
        "chain.centre-distance-from-links.v1",
        chainPitch="19.05 mm",
        smallSprocketTeeth="25",
        largeSprocketTeeth="72",
        chainLinks="50",
    )
    assert refused(
        "belt.v-belt-tensions.v1",
        transmittedPower="1 kW",
        beltSpeed="10 m/s",
        frictionCoefficient="0.3",
        wrapAngle="180 deg",
        grooveAngle="180 deg",
    )
    assert refused(
        "belt.flat-belt-section-from-stress.v1",
        transmittedPower="1 kW",
        beltSpeed="50 m/s",
        frictionCoefficient="0.3",
        wrapAngle="180 deg",
        allowableStress="2 MPa",
        beltThickness="5 mm",
        beltDensity="1000 kg/m³",
    )
