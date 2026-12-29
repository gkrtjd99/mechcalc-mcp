"""Inputs in the form designers have them: liquid-column pressure units, a top speed with an
acceleration time instead of an acceleration, a head instead of a pressure, a bore instead of an
area, optional factors that cannot change the result, flow regimes, both even chain lengths,
speed outputs left out when no speed is given, coolant flow from a fluid name, and a candidate
cylinder bore check. Expected values are worked by hand from the equations in the comments."""

from __future__ import annotations

import math

import mechcalc.formulas.index  # noqa: F401 - registers every formula
from mechcalc import mcp_server, units
from mechcalc.formulas.helpers import q
from mechcalc.registry import get_formula

G = 9.80665
RPM = 2 * math.pi / 60


def exact(formula_id: str, **inputs: str) -> dict[str, float]:
    result = mcp_server.calculate(formula_id, inputs)
    assert "exact" in result, result
    return {name: value["value"] for name, value in result["exact"].items()}


def texts(formula_id: str, **inputs: str) -> dict[str, str]:
    result = mcp_server.calculate(formula_id, inputs)
    assert "results" in result, result
    return result["results"]


def error(formula_id: str, **inputs: str) -> str:
    result = mcp_server.calculate(formula_id, inputs)
    assert result["status"] == "error", result
    return result.get("detail") or result["message"]


def direct(formula_id: str, **inputs: object) -> dict[str, float]:
    """Outputs of a formula whose contract still needs review (not callable through the
    server): inputs are (kind, value in SI) pairs or plain values."""
    typed = {n: q(*v) if isinstance(v, tuple) else v for n, v in inputs.items()}
    outputs = get_formula(formula_id)["calculate"](typed)["outputs"]
    return {n: v.get("value") for n, v in outputs.items()}


def close(actual: float, expected: float, rel: float = 1e-9) -> bool:
    return math.isclose(actual, expected, rel_tol=rel)


# --- 1. liquid-column pressure units --------------------------------------------------------


def test_liquid_column_units_use_conventional_values():
    # Water at 4 °C under standard gravity: 1 mH2O = 1000 kg/m³ × 9.80665 m/s² × 1 m.
    assert close(units.to_canonical("pressure", 1, "mH2O"), 9806.65)
    assert close(units.to_canonical("pressure", 1, "mAq"), 9806.65)
    assert close(units.to_canonical("pressure", 1, "m water"), 9806.65)
    assert close(units.to_canonical("pressure", 1, "mH₂O"), 9806.65)
    assert close(units.to_canonical("pressure", 1, "cmH2O"), 98.0665)
    assert close(units.to_canonical("pressure", 1, "mmAq"), 9.80665)
    assert close(units.to_canonical("pressure", 1, "inH2O"), 249.08891)
    # Mercury at 0 °C: 1 mmHg = 133.322387415 Pa, 1 inHg = 25.4 mmHg ≈ 3386.389 Pa.
    assert close(units.to_canonical("pressure", 1, "mmHg"), 133.322387415)
    assert close(units.to_canonical("pressure", 1, "mm Hg"), 133.322387415)
    assert close(units.to_canonical("pressure", 1, "inHg"), 3386.389)
    assert close(units.to_canonical("pressure", 760, "torr"), 101325)


def test_liquid_column_units_take_reference_suffixes():
    gauge = units.normalize_unit_token("pressure", "mmH2O(g)")
    assert gauge["unit"] == "mmH₂O(g)" and gauge["pressureReference"] == "gauge"
    assert units.normalize_unit_token("pressure", "mmHg(a)")["pressureReference"] == "absolute"
    assert units.normalize_unit_token("pressure", "mAq(d)")["pressureReference"] == "differential"
    assert units.normalize_unit_token("pressure", "Torr(a)")["pressureReference"] == "absolute"
    # A suffix written after a space, for any pressure unit.
    assert units.normalize_unit_token("pressure", "kPa (g)")["unit"] == "kPa(g)"
    assert units.normalize_unit_token("pressure", "mmHg (a)")["unit"] == "mmHg(a)"


def test_pump_pressure_rise_in_metres_of_water():
    # 1 m³/h against 10 mH2O: Ph = Q·Δp = (1/3600) × 98066.5 = 27.240 W.
    out = exact("fluid.pump-power.v1", volumeFlow="1 m3/h", pressureRise="10 mH2O(d)")
    assert close(out["hydraulicPower"], 98066.5 / 3600)


# --- 2a. acceleration from the top speed and the acceleration time --------------------------


def test_ballscrew_axis_torque_from_motor_speed_and_acceleration_time():
    # 3000 rpm on a 10 mm lead: v = 50 rev/s × 0.01 m = 0.5 m/s; in 0.1 s, a = 5 m/s².
    # ω′ = 2π·5/0.01 = 3141.59 rad/s²; JL = 20·(0.01/2π)² kg·m²; Js = 1 kg·cm² = 1e-4 kg·m².
    out = exact(
        "ballscrew.axis-acceleration-torque.v1",
        movingMass="20 kg",
        lead="10 mm",
        efficiency="0.9",
        motorAngularSpeed="3000 rpm",
        accelerationTime="0.1 s",
        screwInertia="1 kg·cm²",
    )
    alpha = 2 * math.pi * 5 / 0.01
    inertia = 20 * (0.01 / (2 * math.pi)) ** 2 + 1e-4
    assert close(out["linearSpeed"], 0.5)
    assert close(out["linearAcceleration"], 5)
    assert close(out["angularAcceleration"], alpha)
    assert close(out["accelerationTorque"], inertia * alpha)
    same = exact(
        "ballscrew.axis-acceleration-torque.v1",
        movingMass="20 kg",
        lead="10 mm",
        efficiency="0.9",
        linearSpeed="500 mm/s",
        accelerationTime="100 ms",
        screwInertia="1 kg·cm²",
    )
    assert close(same["accelerationTorque"], out["accelerationTorque"])
    assert close(same["motorAngularSpeed"], 3000 * RPM)


def test_ballscrew_axis_torque_acceleration_input_errors():
    base = {"movingMass": "20 kg", "lead": "10 mm", "efficiency": "0.9", "screwInertia": "1 kg·cm²"}
    assert "top speed" in error(
        "ballscrew.axis-acceleration-torque.v1", **base, accelerationTime="0.1 s"
    )
    assert "not both" in error(
        "ballscrew.axis-acceleration-torque.v1",
        **base,
        linearAcceleration="2 m/s2",
        accelerationTime="0.1 s",
        linearSpeed="0.5 m/s",
    )
    # Neither an acceleration nor an acceleration time now means constant speed (see
    # test_inputs_v7.py::test_ballscrew_axis_torque_constant_speed), not an error.


def test_belt_and_rack_axis_speed_from_rotation_and_time():
    # Drum D = 40 mm, r = 0.02 m. 600 rpm: ω = 62.832 rad/s, v = ω·r = 1.2566 m/s;
    # in 0.2 s, a = 6.2832 m/s², α = a/r = 314.16 rad/s². T = 50 × 0.02 / 0.95 N·m.
    out = exact(
        "belt.pulley-drive.v2",
        resistingForce="50 N",
        pitchDiameter="40 mm",
        efficiency="0.95",
        pulleyAngularSpeed="600 rpm",
        accelerationTime="0.2 s",
    )
    assert close(out["pulleyLoadTorque"], 50 * 0.02 / 0.95)
    assert close(out["linearSpeed"], 600 * RPM * 0.02)
    assert close(out["linearAcceleration"], 600 * RPM * 0.02 / 0.2)
    assert close(out["pulleyAngularAcceleration"], 600 * RPM / 0.2)
    # The load torque alone needs neither a speed nor an acceleration.
    torque_only = exact(
        "belt.pulley-drive.v2", resistingForce="50 N", pitchDiameter="40 mm", efficiency="0.95"
    )
    assert set(torque_only) == {"pitchRadius", "pulleyLoadTorque"}
    # Rack m = 2, z = 20: d = 40 mm. 1 m/s reached in 0.5 s: a = 2 m/s²; ω = 50, α = 100.
    rack = exact(
        "rack-pinion.drive.v2",
        resistingForce="100 N",
        module="2 mm",
        pinionTeeth="20",
        efficiency="0.95",
        linearSpeed="1 m/s",
        accelerationTime="0.5 s",
    )
    assert close(rack["pinionAngularSpeed"], 50)
    assert close(rack["linearAcceleration"], 2)
    assert close(rack["pinionAngularAcceleration"], 100)


def test_linear_axis_forces_from_speed_and_time_on_a_vertical_axis():
    # 10 kg lifted vertically to 0.5 m/s in 0.25 s: a = 2 m/s², F = m·g + m·a = 98.0665 + 20.
    # No friction coefficient is needed: the guide carries no weight at 90°.
    out = exact(
        "mechanics.linear-axis-forces.v2",
        mass="10 kg",
        incline="90 deg",
        linearSpeed="0.5 m/s",
        accelerationTime="0.25 s",
    )
    assert close(out["acceleration"], 2)
    assert close(out["requiredForce"], 10 * G + 20)
    assert out["frictionForce"] == 0
    message = error(
        "mechanics.linear-axis-forces.v2", mass="10 kg", incline="0 deg", acceleration="1 m/s2"
    )
    assert "frictionCoefficient" in message


def test_conveyor_acceleration_from_speed_and_time():
    # 100 kg at μ 0.1 on the level, 0.5 m/s in 1 s: a = 0.5, Fr = 0.1·100·g, Fi = 50 N.
    out = exact(
        "conveyor.drive-load.v2",
        totalMass="100 kg",
        incline="0 deg",
        frictionCoefficient="0.1",
        speed="0.5 m/s",
        accelerationTime="1 s",
    )
    assert close(out["acceleration"], 0.5)
    assert close(out["resistingForce"], 0.1 * 100 * G)
    assert close(out["inertialForce"], 50)
    # A vertical lift needs no friction coefficient and no external resistance.
    lift = exact(
        "conveyor.drive-load.v2", totalMass="50 kg", incline="90 deg", acceleration="1 m/s2"
    )
    assert close(lift["resistingForce"], 50 * G)


def test_inverse_payload_vertical_direct_drive_from_speed_and_time():
    # Direct drive (i = 1, ηg = 1), vertical: 0.5 m/s in 0.1 s, a = 5 m/s², αs = 2π·5/0.01.
    # Fixed torque = Js·αs + Jm·αs; per kg: (g/ηs + a)·Ph/2π. m = (T − T_fixed)/T_per_kg.
    out = exact(
        "ballscrew.inverse-payload.v1",
        availableMotorTorque="1.3 N·m",
        motorInertia="0.3 kg·cm²",
        screwInertia="1 kg·cm²",
        lead="10 mm",
        screwEfficiency="0.9",
        incline="90 deg",
        linearSpeed="0.5 m/s",
        accelerationTime="0.1 s",
        allowableAxialLoad="3000 N",
    )
    alpha = 2 * math.pi * 5 / 0.01
    fixed = 1e-4 * alpha + 0.3e-4 * alpha
    per_kg = (G / 0.9 + 5) * 0.01 / (2 * math.pi)
    assert close(out["acceleration"], 5)
    assert close(out["torqueLimitedMass"], (1.3 - fixed) / per_kg)


def test_rotary_conversions_leave_out_acceleration_without_one():
    # 0.5 m/s on 10 mm per revolution: ω = 2π·0.5/0.01 = 314.16 rad/s; no acceleration given.
    out = exact("mechanics.linear-to-rotary.v1", speed="0.5 m/s", travelPerRevolution="10 mm")
    assert close(out["angularSpeed"], 2 * math.pi * 0.5 / 0.01)
    assert "angularAcceleration" not in out
    # 0.5 m/s at r = 20 mm in 0.1 s: a = 5 m/s², α = a/r = 250 rad/s².
    radius = exact(
        "mechanics.radius-kinematics.v1", speed="0.5 m/s", radius="20 mm", accelerationTime="0.1 s"
    )
    assert close(radius["acceleration"], 5) and close(radius["angularAcceleration"], 250)


# --- 2b. a liquid head instead of a pressure ------------------------------------------------


def test_orifice_flow_from_a_liquid_head():
    # Q = Cd·(π/4)d²·√(2gh) = 0.61 × π/4 × 0.01² × √(2 × 9.80665 × 2) = 3.0007e-4 m³/s.
    expected = 0.61 * math.pi / 4 * 0.01**2 * math.sqrt(2 * G * 2)
    out = exact(
        "fluid.single-orifice-incompressible-flow.v1",
        orificeDiameter="10 mm",
        dischargeCoefficient="0.61",
        headDrop="2 m",
    )
    assert close(out["actualVolumetricFlow"], expected)
    # The same head as a pressure ρ·g·h of an oil gives the same flow.
    oil = exact(
        "fluid.single-orifice-incompressible-flow.v1",
        orificeDiameter="10 mm",
        dischargeCoefficient="0.61",
        pressureDrop=f"{850 * G * 2} Pa(d)",
        fluidDensity="850 kg/m3",
    )
    assert close(oil["actualVolumetricFlow"], expected)
    assert "fluidDensity" in error(
        "fluid.single-orifice-incompressible-flow.v1",
        orificeDiameter="10 mm",
        dischargeCoefficient="0.61",
        pressureDrop="10 kPa(d)",
    )


def test_pump_power_density_from_the_water_table():
    # Water at 60 °C is 983.2 kg/m³ (NIST): Ph = 983.2 × g × (30/3600) × 25.
    out = exact(
        "fluid.pump-power.v1",
        volumeFlow="30 m3/h",
        head="25 m",
        fluid="water",
        fluidTemperature="60 °C",
    )
    assert close(out["hydraulicPower"], 983.2 * G * 30 / 3600 * 25, 1e-4)


# --- 2c. a bore and rod instead of the areas ------------------------------------------------


def test_air_consumption_from_bore_and_rod():
    # D 40, d 16: A_ext = π/4·0.04², A_ret = π/4·(0.04² − 0.016²); the same as giving the areas.
    extend, retract = math.pi / 4 * 0.04**2, math.pi / 4 * (0.04**2 - 0.016**2)
    common = {
        "stroke": "100 mm",
        "workingGaugePressure": "0.5 MPa(g)",
        "cyclesPerMinute": "10 /min",
    }
    by_bore = exact(
        "pneumatic.air-consumption.v2", boreDiameter="40 mm", rodDiameter="16 mm", **common
    )
    by_area = exact(
        "pneumatic.air-consumption.v2",
        extendArea=f"{extend} m2",
        retractArea=f"{retract} m2",
        **common,
    )
    assert close(by_bore["retractAreaUsed"], retract)
    assert close(by_bore["standardFlow"], by_area["standardFlow"])
    # Extend volume at standard state: A·h·(P_abs/P_N)·(T_N/T_w) = A × 0.1 × 601325/100000.
    assert close(by_bore["extendStandardVolume"], extend * 0.1 * 601325 / 100000)
    assert "one of them" in error(
        "pneumatic.air-consumption.v2", boreDiameter="40 mm", extendArea="1000 mm2", **common
    )


def test_cylinder_force_from_bore_and_rod():
    # 0.5 MPa on D 40: push = 0.5e6·π/4·0.04² = 628.32 N; pull = 0.5e6·π/4·(0.04² − 0.016²).
    out = exact(
        "pneumatic.theoretical-force.v1",
        gaugePressure="0.5 MPa(g)",
        boreDiameter="40 mm",
        rodDiameter="16 mm",
        direction="retract",
    )
    assert close(out["extendForce"], 0.5e6 * math.pi / 4 * 0.04**2)
    assert close(out["retractForce"], 0.5e6 * math.pi / 4 * (0.04**2 - 0.016**2))
    assert close(out["theoreticalForce"], out["retractForce"])
    assert "rodDiameter" in error(
        "pneumatic.theoretical-force.v1",
        gaugePressure="0.5 MPa(g)",
        boreDiameter="40 mm",
        direction="retract",
    )
    # Net thrust: exhaust open (back pressure 0) needs no back area; 628.32 − 20 N friction.
    net = exact(
        "pneumatic.net-force.v2",
        drivePressure="0.5 MPa(g)",
        boreDiameter="40 mm",
        frictionForce="20 N",
    )
    assert close(net["netForce"], 0.5e6 * math.pi / 4 * 0.04**2 - 20)
    # With 0.1 MPa back pressure on the annulus: − 0.1e6·π/4·(0.04² − 0.016²).
    back = exact(
        "pneumatic.net-force.v2",
        drivePressure="0.5 MPa(g)",
        backPressure="0.1 MPa(g)",
        boreDiameter="40 mm",
        rodDiameter="16 mm",
        frictionForce="20 N",
    )
    assert close(back["netForce"], net["netForce"] - 0.1e6 * math.pi / 4 * (0.04**2 - 0.016**2))


def test_ideal_cylinder_speed_from_bore():
    # 100 L(std)/min at 0.4 MPa(g): Qw = (0.1/60)·100/501.325 m³/s; v = Qw/(π/4·0.04²).
    out = exact(
        "pneumatic.flow-speed-upper-bound.v2",
        availableStandardFlow="100 L(std)/min",
        boreDiameter="40 mm",
        meanChamberGaugePressure="0.4 MPa(g)",
        stroke="100 mm",
    )
    working = 0.1 / 60 * 100 / 501.325
    assert close(out["idealSpeedUpperBound"], working / (math.pi / 4 * 0.04**2))


# --- 3. inputs that cannot change the result ------------------------------------------------


def test_bearing_life_factors_default_to_one():
    # C = P·(N/10⁶)^(1/3), N = 20000 h × 3600 × 25 rev/s = 1.8e9: C = 2000 × 1800^(1/3).
    out = exact(
        "bearing.required-dynamic-load-rating.v1",
        equivalentLoad="2 kN",
        lifeExponent="3",
        angularSpeed="1500 rpm",
        requiredLife="20000 h",
    )
    assert close(out["requiredDynamicLoadRating"], 2000 * 1800 ** (1 / 3))
    # Lnm = a1·aISO·L10 with both factors left at 1: the basic life itself.
    life = direct(
        "bearing.iso281-modified-life.v1",
        basicLifeRevolutions=("count", 2e9),
        dynamicLoadRating=("force", 30000),
        staticLoadRating=("force", 20000),
        equivalentLoad=("force", 2000),
        angularSpeed=("angularSpeed", 1500 * RPM),
        limitingSpeed=("angularSpeed", 10000 * RPM),
        reliabilityFactor=("ratio", 1),
        isoLifeModificationFactor=("ratio", 1),
        viscosityRatio=("ratio", 1.5),
        minimumLoadRequirementVerified=True,
        applicationConditionsVerified=True,
    )
    assert get_formula("bearing.iso281-modified-life.v1")["inputs"]["reliabilityFactor"][
        "default"
    ] == {"kind": "literal", "value": 1}
    assert close(life["modifiedLifeRevolutions"], 2e9)


def test_defaults_for_gear_ratio_gravity_settling_and_vertical_move():
    # Position resolution with a direct drive: 10 mm / 10000 counts = 1 µm.
    res = exact("ballscrew.position-resolution.v1", lead="10 mm", encoderCountsPerRev="10000")
    assert close(res["positionResolution"], 1e-6)
    # Linear motor guide friction with standard gravity: μ·[(mL + mP)·g + FD].
    friction = exact(
        "mechanics.horizontal-linear-motor-guide-friction.v1",
        loadMass="5 kg",
        movingPrimaryMass="3 kg",
        magneticAttractionForce="400 N",
        frictionCoefficient="0.005",
    )
    assert close(friction["frictionForce"], 0.005 * (8 * G + 400))
    # Rotary move without settling: ωp = θ/(T − (ta + td)/2) = π/(1 − 0.2) rad/s.
    timing = exact(
        "motion.peak-speed-from-angular-timing.v1",
        angle="180 deg",
        totalTime="1 s",
        accelerationTime="0.2 s",
        decelerationTime="0.2 s",
    )
    assert close(timing["peakAngularSpeed"], math.pi / 0.8)
    # Regeneration on a horizontal axis: ½·J·ω² with no mass needed; 10 kg·cm² at 3000 rpm.
    regen = exact(
        "servo.regeneration-energy.v2",
        totalInertia="10 kg·cm²",
        initialAngularSpeed="3000 rpm",
        finalAngularSpeed="0 rpm",
        recoveryEfficiency="0.9",
    )
    assert close(regen["rotationalEnergyReleased"], 0.5 * 1e-3 * (3000 * RPM) ** 2)
    assert regen["gravitationalEnergyReleased"] == 0
    # Speed envelope of a directly driven screw: 3000 rpm × 10 mm = 0.5 m/s.
    envelope = exact("ballscrew.speed-envelope.v1", lead="10 mm", motorMaximumSpeed="3000 rpm")
    assert close(envelope["maximumLinearSpeed"], 0.5)
    # Brake on a direct drive: same torque as with gearRatio 1 given.
    brake = dict(mass="20 kg", travelPerRevolution="10 mm", efficiency="0.9", safetyFactor="2")
    assert close(
        exact("servo.brake-holding-torque.v1", **brake)["requiredBrakeTorque"],
        exact("servo.brake-holding-torque.v1", gearRatio="1", **brake)["requiredBrakeTorque"],
    )


def test_optional_target_time_and_fit_capacity():
    # Evacuation without a target: t = V·ln(Pa/Pe)·k/Q = 0.001·ln(101.3/20)·1/(10 L/min).
    out = direct(
        "vacuum.evacuation-time.v1",
        totalVolume=("volume", 0.001),
        initialAbsolutePressure=("pressure", 101300, None, {"pressureReference": "absolute"}),
        finalAbsolutePressure=("pressure", 20000, None, {"pressureReference": "absolute"}),
        suctionFlow=("flow", 0.01 / 60),
        correctionFactor=("ratio", 1),
    )
    assert close(out["evacuationTime"], 0.001 * math.log(101.3 / 20) / (0.01 / 60))
    assert "validation" not in out
    # Interference fit stresses without the length and friction: no capacities reported.
    fit = exact(
        "fit.interference-pressure.v1",
        fitDiameter="2 in",
        hubOuterDiameter="3 in",
        diametralInterference="0.006 in",
        hubElasticModulus="27600000 psi",
        hubPoissonRatio="0.305",
        shaftElasticModulus="10400000 psi",
        shaftPoissonRatio="0.333",
    )
    assert "torqueCapacity" not in fit and fit["contactPressure"] > 0
    assert "fitLength" in error(
        "fit.interference-pressure.v1",
        fitDiameter="2 in",
        hubOuterDiameter="3 in",
        diametralInterference="0.006 in",
        hubElasticModulus="27600000 psi",
        hubPoissonRatio="0.305",
        shaftElasticModulus="10400000 psi",
        shaftPoissonRatio="0.333",
        frictionCoefficient="0.2",
    )


# --- 4. judgements the client should not have to make ---------------------------------------


def test_reynolds_number_comes_with_the_flow_regime():
    # Re = ρvD/μ = 998 × v × 0.02 / 0.001: v 0.1 → 1996, v 0.15 → 2994, v 1 → 19960.
    regimes = {
        speed: texts(
            "fluid.circular-pipe-reynolds-dynamic-viscosity.v1",
            density="998 kg/m3",
            meanSpeed=f"{speed} m/s",
            innerDiameter="20 mm",
            dynamicViscosity="1 mPa·s",
        )["flowRegime"]
        for speed in (0.1, 0.15, 1)
    }
    assert regimes == {0.1: "laminar", 0.15: "transitional", 1: "turbulent"}
    # Re = vDh/ν = 1 × 0.01 / 1e-6 = 10000.
    duct = texts(
        "fluid.hydraulic-diameter-reynolds-kinematic.v1",
        meanSpeed="1 m/s",
        hydraulicDiameter="10 mm",
        kinematicViscosity="1 mm²/s",
    )
    assert duct["flowRegime"] == "turbulent"


def test_chain_links_give_both_even_counts_with_their_centre_distances():
    # p 12.7, T1 17, T2 34, x 500: K = 25.5 + 2·500/12.7 + (17/2π)²·12.7/500 = 104.43.
    # x(K) = p/4·[(K − 25.5) + √((K − 25.5)² − 8(17/2π)²)]: K 104 → 497.29 mm, K 106 → 510.02 mm.
    out = exact(
        "chain.drive-geometry.v1",
        chainPitch="12.7 mm",
        smallSprocketTeeth="17",
        largeSprocketTeeth="34",
        centreDistance="500 mm",
    )
    c = (17 / (2 * math.pi)) ** 2

    def centre(links: int) -> float:
        a = links - 25.5
        return 0.0127 / 4 * (a + math.sqrt(a * a - 8 * c))

    assert close(out["chainLinks"], 25.5 + 2 * 500 / 12.7 + c * 12.7 / 500)
    assert out["chainLinksEvenShorter"] == 104 and out["chainLinksEvenLonger"] == 106
    assert close(out["centreDistanceShorter"], centre(104))
    assert close(out["centreDistanceLonger"], centre(106))
    assert "chainMeanSpeed" not in out
    # With 300 rpm on the small sprocket: v = T1·p·n = 17 × 0.0127 × 5 = 1.0795 m/s.
    fast = exact(
        "chain.drive-geometry.v1",
        chainPitch="12.7 mm",
        smallSprocketTeeth="17",
        smallSprocketSpeed="300 rpm",
    )
    assert close(fast["chainMeanSpeed"], 17 * 0.0127 * 5)


def test_speed_outputs_are_left_out_without_a_speed():
    train = exact("gear.train-ratio.v1", stage1DriverTeeth="20", stage1DrivenTeeth="60")
    assert close(train["overallRatio"], 3)
    assert "outputSpeed" not in train and "outputTorque" not in train
    torque = exact(
        "gear.train-ratio.v1", stage1DriverTeeth="20", stage1DrivenTeeth="60", inputTorque="10 N·m"
    )
    assert close(torque["outputTorque"], 30) and "outputSpeed" not in torque
    worm = exact(
        "gear.worm-geometry-efficiency.v1",
        axialModule="4 mm",
        wormStarts="1",
        wheelTeeth="40",
        wormPitchDiameter="40 mm",
        frictionCoefficient="0.05",
    )
    assert "slidingVelocity" not in worm and "wheelSpeed" not in worm
    surge = exact(
        "spring.surge-frequency.v1",
        wireDiameter="2 mm",
        meanCoilDiameter="16 mm",
        activeCoils="8",
        shearModulus="79 GPa",
        density="7850 kg/m3",
        endCondition="both-ends-on-plates",
    )
    assert "frequencyRatio" not in surge


# --- 5. coolant flow for air and liquids ----------------------------------------------------


def test_coolant_flow_of_water_from_the_table():
    # 5 kW into water warming 5 K: ṁ = P/(cp·ΔT) = 5000/(4182 × 5) = 0.2391 kg/s;
    # V̇ = ṁ/ρ with ρ = 998.2 kg/m³ at 20 °C: 2.396e-4 m³/s = 14.37 L/min.
    out = exact(
        "fluid.sensible-cooling-airflow.v1",
        coolingLoad="5 kW",
        fluid="water",
        temperatureRise="5 K",
        safetyFactor="1",
    )
    assert close(out["requiredMassFlow"], 5000 / (4182 * 5), 1e-3)
    assert close(out["requiredActualVolumetricFlow"], 5000 / (4182 * 5) / 998.2, 1e-3)
    # Given properties: 1 kW into air ρ 1.2, cp 1005, ΔT 10 K: V̇ = 1000/(1.2 × 1005 × 10).
    air = exact(
        "fluid.sensible-cooling-airflow.v1",
        coolingLoad="1 kW",
        fluidDensity="1.2 kg/m3",
        specificHeat="1005 J/(kg·K)",
        temperatureRise="10 K",
        safetyFactor="1",
    )
    assert close(air["requiredActualVolumetricFlow"], 1000 / (1.2 * 1005 * 10))
    assert close(air["requiredMassFlow"], 1000 / (1005 * 10))


def test_heat_to_fluid_from_volumetric_flow_and_fluid_name():
    # 10 L/min of water 20 → 30 °C: ṁ = 10/60000 × 998.21 = 0.16637 kg/s (ρ at the inlet);
    # cp at 25 °C ≈ 4181 J/(kg·K): Q = 0.16637 × 4181 × 10 = 6956 W.
    out = exact(
        "fluid.sensible-heat-to-fluid.v1",
        actualVolumetricFlow="10 L/min",
        fluid="water",
        inletTemperature="20 °C",
        outletTemperature="30 °C",
    )
    assert close(out["massFlowUsed"], 10 / 60000 * 998.21, 1e-4)
    assert close(out["heatToFluid"], 10 / 60000 * 998.21 * 4181 * 10, 1e-3)


# --- 6. is a candidate bore enough? ---------------------------------------------------------


def test_bore_from_force_checks_a_candidate_bore():
    # 1000 N at 0.5 MPa with η 0.7. Bore 50: F_th = 0.5e6·π/4·0.05² = 981.75 N, F/F_th = 1.019
    # > 0.7: insufficient. Bore 63: F_th = 1558.6 N, F/F_th = 0.642 ≤ 0.7: sufficient.
    base = {"requiredForce": "1000 N", "gaugePressure": "0.5 MPa(g)", "loadFactor": "0.7"}
    small = exact("pneumatic.bore-from-force.v1", **base, candidateBoreDiameter="50 mm")
    assert close(small["candidateTheoreticalForce"], 0.5e6 * math.pi / 4 * 0.05**2)
    assert close(small["candidateLoadRatio"], 1000 / (0.5e6 * math.pi / 4 * 0.05**2))
    assert close(small["standardBoreDiameter"], 0.063)
    verdict = texts("pneumatic.bore-from-force.v1", **base, candidateBoreDiameter="50 mm")
    assert verdict["candidateVerdict"] == "insufficient"
    verdict = texts("pneumatic.bore-from-force.v1", **base, candidateBoreDiameter="63 mm")
    assert verdict["candidateVerdict"] == "sufficient"
    # Retracting 30 kg at 0.4 MPa, η 1, candidate 32 with its standard 12 mm rod:
    # F_th = 0.4e6·π/4·(0.032² − 0.012²) = 276.46 N < 294.2 N: insufficient.
    pull = exact(
        "pneumatic.bore-from-force.v1",
        loadMass="30 kg",
        gaugePressure="0.4 MPa(g)",
        operation="guided-horizontal",
        direction="retract",
        candidateBoreDiameter="32 mm",
    )
    assert close(pull["candidateTheoreticalForce"], 0.4e6 * math.pi / 4 * (0.032**2 - 0.012**2))
    assert "retract" in error(
        "pneumatic.bore-from-force.v1",
        **base,
        candidateBoreDiameter="50 mm",
        candidateRodDiameter="20 mm",
    )
