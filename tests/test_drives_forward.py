"""Forward drive formulas from the values users usually have: pump power, gearbox output from the
motor side, inertia ratio, guide travel life, and alternative inputs for welds, worms and beams.
Expected values are worked by hand from the closed-form equations."""

from __future__ import annotations

import math

import mechcalc.formulas.common_drives  # noqa: F401 - registers the new formulas
from mechcalc import mcp_server

G = 9.80665


def exact(formula_id: str, **inputs: str) -> dict[str, float]:
    result = mcp_server.calculate(formula_id, inputs)
    assert "exact" in result, result
    return {name: value["value"] for name, value in result["exact"].items()}


def error(formula_id: str, **inputs: str) -> dict:
    result = mcp_server.calculate(formula_id, inputs)
    assert result["status"] == "error", result
    return result


def close(actual: float, expected: float, rel: float = 1e-9) -> bool:
    return math.isclose(actual, expected, rel_tol=rel)


# --- fluid.pump-power.v1 -----------------------------------------------------------------


def test_pump_power_from_head():
    # 30 m³/h = 1/120 m³/s against 25 m of water (998 kg/m³ default):
    # Ph = 998·9.80665·(1/120)·25 = 2039.0 W; Ps = Ph/0.75; Pm = Ps/0.9.
    out = exact(
        "fluid.pump-power.v1",
        volumeFlow="30 m3/h",
        head="25 m",
        pumpEfficiency="0.75",
        motorEfficiency="0.9",
    )
    hydraulic = 998 * G * (30 / 3600) * 25
    assert close(out["hydraulicPower"], hydraulic)
    assert close(out["shaftPower"], hydraulic / 0.75)
    assert close(out["motorInputPower"], hydraulic / 0.75 / 0.9)
    assert close(out["overallEfficiency"], 0.675)
    only = exact("fluid.pump-power.v1", volumeFlow="30 m3/h", head="25 m")
    assert set(only) == {"hydraulicPower"}
    # Engineering Toolbox SI example: 1 m³/h of water against 10 m is about 0.027 kW.
    etb = exact("fluid.pump-power.v1", volumeFlow="1 m3/h", head="10 m", density="1000 kg/m3")
    assert close(etb["hydraulicPower"], 1000 * G * 10 / 3600)
    assert round(etb["hydraulicPower"] / 1000, 3) == 0.027


def test_pump_power_from_pressure_rise():
    # 100 L/min at 3 bar: Ph = (0.1/60)·3e5 = 500 W, independent of density; Ps = 500/0.7.
    out = exact(
        "fluid.pump-power.v1",
        volumeFlow="100 L/min",
        pressureRise="3 bar(d)",
        density="850 kg/m3",
        pumpEfficiency="0.7",
    )
    assert close(out["hydraulicPower"], 500)
    assert close(out["shaftPower"], 500 / 0.7)
    assert "motorInputPower" not in out


def test_pump_power_libretexts_example_10_1():
    # 1500 gpm against 231 ft, pump 65 %, motor 85 %: the source gives 158 hp motor input.
    # 1500 gpm = 1500·3.785411784e-3/60 m³/s; 1 hp = 745.69987 W.
    out = exact(
        "fluid.pump-power.v1",
        volumeFlow=f"{1500 * 3.785411784e-3 / 60} m3/s",
        head="231 ft",
        pumpEfficiency="0.65",
        motorEfficiency="0.85",
    )
    assert math.isclose(out["motorInputPower"] / 745.69987, 158, rel_tol=5e-3)


def test_pump_power_input_errors():
    both = error("fluid.pump-power.v1", volumeFlow="1 m3/h", head="10 m", pressureRise="1 bar(d)")
    assert "exactly one" in both.get("detail", both["message"])
    error("fluid.pump-power.v1", volumeFlow="1 m3/h")
    error("fluid.pump-power.v1", volumeFlow="1 m3/h", head="10 m", motorEfficiency="0.9")
    error("fluid.pump-power.v1", volumeFlow="1 m3/h", head="10 m", pumpEfficiency="1.2")


# --- gearbox.output-from-motor.v1 --------------------------------------------------------


def test_gearbox_output_from_motor():
    # 3000 rpm, 1.27 N·m through i = 10 at 90 %: 300 rpm, 1.27·10·0.9 = 11.43 N·m,
    # Po = 11.43·(300·2π/60) = 359.08 W.
    out = exact(
        "gearbox.output-from-motor.v1",
        ratio="10",
        motorAngularSpeed="3000 rpm",
        motorTorque="1.27 N*m",
        efficiency="0.9",
    )
    assert close(out["outputAngularSpeed"], 300 * 2 * math.pi / 60)
    assert close(out["outputTorque"], 11.43)
    assert close(out["outputPower"], 11.43 * 10 * math.pi)
    speed = exact("gearbox.output-from-motor.v1", ratio="5", motorAngularSpeed="1500 rpm")
    assert set(speed) == {"outputAngularSpeed"} and close(speed["outputAngularSpeed"], 10 * math.pi)


def test_gearbox_output_needs_efficiency_for_torque():
    missing = error("gearbox.output-from-motor.v1", ratio="10", motorTorque="1 N*m")
    assert "efficiency" in missing.get("detail", missing["message"])
    error("gearbox.output-from-motor.v1", ratio="10")


def test_gearbox_kinematics_round_trip_with_output_from_motor():
    # Motor side to load side and back: load speed × i gives the motor speed again.
    load = exact("gearbox.output-from-motor.v1", ratio="7", motorAngularSpeed="2100 rpm")
    back = exact(
        "gearbox.kinematics.v1", ratio="7", loadAngularSpeed=f"{load['outputAngularSpeed']} rad/s"
    )
    assert close(back["motorAngularSpeed"], 2100 * 2 * math.pi / 60)


# --- servo.inertia-ratio.v1 --------------------------------------------------------------


def test_inertia_ratio_through_a_reduction():
    # 20 kg·cm² load through 5:1 to a 0.1 kg·cm² rotor: 20/25 = 0.8 kg·cm², ratio 8.
    out = exact(
        "servo.inertia-ratio.v1",
        loadInertia="20 kg*cm2",
        motorRotorInertia="0.1 kg*cm2",
        ratio="5",
    )
    assert close(out["reflectedLoadInertia"], 0.8e-4)
    assert close(out["inertiaRatio"], 8)


def test_inertia_ratio_direct_drive():
    out = exact("servo.inertia-ratio.v1", loadInertia="0.003 kg*m2", motorRotorInertia="3 kg*cm2")
    assert close(out["inertiaRatio"], 10)
    error("servo.inertia-ratio.v1", loadInertia="1 kg*cm2", motorRotorInertia="0 kg*cm2")


# --- linear-guide.modified-rating-life.v2 ------------------------------------------------

GUIDE = dict(hardnessFactor="1", temperatureFactor="1", contactFactor="0.81", loadFactor="1.2")


def test_guide_travel_life_without_stroke():
    # Ball: (1·1·0.81·10 kN/(1.2·2 kN))³·50 km = 3.375³·50 = 1922.17 km.
    out = exact(
        "linear-guide.modified-rating-life.v2",
        dynamicLoadRating="10 kN",
        calculatedLoad="2 kN",
        **GUIDE,
    )
    assert close(out["lifeDistance"], 3.375**3 * 50e3)
    assert close(out["adjustedDynamicLoadRating"], 6750)
    assert "lifeHours" not in out
    # Roller: exponent 10/3 and 100 km.
    roller = exact(
        "linear-guide.modified-rating-life.v2",
        dynamicLoadRating="10 kN",
        calculatedLoad="2 kN",
        guideType="roller",
        **GUIDE,
    )
    assert close(roller["lifeDistance"], 3.375 ** (10 / 3) * 100e3)


def test_guide_life_hours_with_stroke():
    # 1922.17 km at 2·0.5 m per cycle, 10 cycles/min: 1922.17e3 m / (10 m/min) = 3203.6 h.
    out = exact(
        "linear-guide.modified-rating-life.v2",
        dynamicLoadRating="10 kN",
        calculatedLoad="2 kN",
        stroke="500 mm",
        cyclesPerMinute="10 1/min",
        **GUIDE,
    )
    assert close(out["lifeHours"], 3.375**3 * 50e3 / (2 * 0.5 * 10 / 60))
    error(
        "linear-guide.modified-rating-life.v2",
        dynamicLoadRating="10 kN",
        calculatedLoad="2 kN",
        stroke="500 mm",
        **GUIDE,
    )
    error(
        "linear-guide.modified-rating-life.v2",
        dynamicLoadRating="10 kN",
        calculatedLoad="2 kN",
        requiredLife="20000 h",
        **GUIDE,
    )


# --- weld.fillet-direct-shear.v1 ---------------------------------------------------------


def test_fillet_weld_from_throat_thickness():
    # t = 5 mm, L = 100 mm, 20 kN: τ = 20000/(0.005·0.1) = 40 MPa; n = 120/40 = 3;
    # Lmin = 20000/(0.005·120e6) = 33.3 mm.
    out = exact(
        "weld.fillet-direct-shear.v1",
        load="20 kN",
        throatThickness="5 mm",
        weldLength="100 mm",
        allowableShearStress="120 MPa",
    )
    assert close(out["throatThickness"], 0.005)
    assert close(out["throatShearStress"], 40e6)
    assert close(out["safetyFactor"], 3)
    assert close(out["minimumWeldLength"], 20000 / (0.005 * 120e6))
    leg = exact("weld.fillet-direct-shear.v1", load="20 kN", legSize="6 mm", weldLength="100 mm")
    assert close(leg["throatThickness"], 0.707 * 0.006)


def test_fillet_weld_needs_exactly_one_size():
    both = error(
        "weld.fillet-direct-shear.v1",
        load="20 kN",
        legSize="6 mm",
        throatThickness="4 mm",
        weldLength="100 mm",
    )
    assert "exactly one" in both.get("detail", both["message"])
    error("weld.fillet-direct-shear.v1", load="20 kN", weldLength="100 mm")


# --- gear.worm-geometry-efficiency.v1 ----------------------------------------------------


def test_worm_efficiency_from_lead_angle_only():
    # γ = 5°, αn = 20°, μ = 0.05: η = (cos20 − 0.05·tan5)/(cos20 + 0.05·cot5) = 0.6189;
    # self-locking limit cos20·tan5 = 0.0822 > μ, so it is not self-locking.
    out = exact("gear.worm-geometry-efficiency.v1", leadAngle="5 deg", frictionCoefficient="0.05")
    c, t = math.cos(math.radians(20)), math.tan(math.radians(5))
    assert close(out["efficiency"], (c - 0.05 * t) / (c + 0.05 / t))
    assert close(out["selfLockingFrictionLimit"], c * t)
    assert "lead" not in out and "centreDistance" not in out and "slidingVelocity" not in out


def test_worm_lead_angle_with_geometry_matches_pitch_diameter_path():
    # mx = 4 mm, z1 = 2: L = 8π mm. With d1 = 40 mm, γ = atan(8π/(40π)) = atan(0.2);
    # giving that γ instead must return d1 = 40 mm and the same centre distance (40 + 160)/2.
    base = dict(axialModule="4 mm", wormStarts="2", wheelTeeth="40", frictionCoefficient="0.05")
    by_diameter = exact("gear.worm-geometry-efficiency.v1", wormPitchDiameter="40 mm", **base)
    by_angle = exact("gear.worm-geometry-efficiency.v1", leadAngle=f"{math.atan(0.2)} rad", **base)
    assert close(by_diameter["leadAngle"], math.atan(0.2))
    assert close(by_angle["wormPitchDiameter"], 0.040)
    assert close(by_angle["centreDistance"], 0.100)
    assert close(by_angle["efficiency"], by_diameter["efficiency"])
    assert close(by_angle["gearRatio"], 20)


def test_worm_needs_exactly_one_of_diameter_or_lead_angle():
    both = error(
        "gear.worm-geometry-efficiency.v1",
        axialModule="4 mm",
        wormStarts="2",
        wormPitchDiameter="40 mm",
        leadAngle="5 deg",
        frictionCoefficient="0.05",
    )
    assert "exactly one" in both.get("detail", both["message"])
    error("gear.worm-geometry-efficiency.v1", frictionCoefficient="0.05")
    error("gear.worm-geometry-efficiency.v1", wormPitchDiameter="40 mm", frictionCoefficient="0.05")


# --- beams under a load per unit length ---------------------------------------------------

SECTION = dict(length="3 m", elasticModulus="200 GPa", secondMoment="1e7 mm4")


def test_simply_supported_beam_from_load_per_length():
    # w = 2 kN/m over 3 m: W = 6 kN, R = 3 kN, M = wL²/8 = 2250 N·m,
    # δ = 5wL⁴/(384EI) = 5·2000·81/(384·200e9·1e-5) = 1.0547 mm.
    out = exact("beam.simply-supported-uniform-load.v1", distributedLoad="2 kN/m", **SECTION)
    assert close(out["totalLoad"], 6000)
    assert close(out["maximumShear"], 3000)
    assert close(out["maximumBendingMoment"], 2000 * 9 / 8)
    assert close(out["maximumDeflection"], 5 * 2000 * 81 / (384 * 200e9 * 1e-5))
    total = exact("beam.simply-supported-uniform-load.v1", totalLoad="6 kN", **SECTION)
    assert "totalLoad" not in total
    assert close(total["maximumDeflection"], out["maximumDeflection"])


def test_cantilever_from_load_per_length():
    # w = 500 N/m over 3 m: R = wL = 1500 N, M = wL²/2 = 2250 N·m, δ = wL⁴/(8EI).
    out = exact("beam.cantilever-uniform-load.v1", distributedLoad="500 N/m", **SECTION)
    assert close(out["maximumShear"], 1500)
    assert close(out["maximumBendingMoment"], 500 * 9 / 2)
    assert close(out["maximumDeflection"], 500 * 81 / (8 * 200e9 * 1e-5))


def test_uniform_beam_needs_exactly_one_load():
    both = error(
        "beam.simply-supported-uniform-load.v1",
        distributedLoad="2 kN/m",
        totalLoad="6 kN",
        **SECTION,
    )
    assert "exactly one" in both.get("detail", both["message"])
    error("beam.fixed-fixed-uniform-load.v1", **SECTION)


# --- search ------------------------------------------------------------------------------


def test_new_drive_formulas_are_found():
    for query, formula_id in [
        ("펌프 축동력", "fluid.pump-power.v1"),
        ("pump shaft power", "fluid.pump-power.v1"),
        ("감속기 출력 토크", "gearbox.output-from-motor.v1"),
        ("gearbox output torque", "gearbox.output-from-motor.v1"),
        ("관성비", "servo.inertia-ratio.v1"),
        ("inertia ratio", "servo.inertia-ratio.v1"),
        ("LM 가이드 수명", "linear-guide.modified-rating-life.v2"),
        ("linear guide life km", "linear-guide.modified-rating-life.v2"),
    ]:
        hits = [h["formula_id"] for h in mcp_server.search_formulas(query)["items"]]
        assert formula_id in hits[:3], (query, hits)
