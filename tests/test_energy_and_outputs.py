"""One-step forms that used to take two or three calls: rotational power solved for any of its
three terms, batch heating, pipe velocity from the inner diameter, a pulley drive from its pitch
diameter, the Wahl factor and active coils for compression springs, bending stress on the beam
cases, the liftable mass of suction cups and thin-wall stress from the inner diameter.

Every expected value is written out from the equation with the input numbers, so a reader can
check it by hand; table values are the source rows quoted in the comments."""

from __future__ import annotations

import math

import pytest

import mechcalc.formulas.common_energy  # noqa: F401 - registers fluid.batch-heating.v1
from mechcalc import engine
from mechcalc.formulas import fluid_properties

G0 = 9.80665
RPM = 2 * math.pi / 60


def inp(value, unit="1"):
    return {"value": value, "unit": unit, "source": "user_message"}


def run(formula_id, **inputs):
    result = engine.evaluate(formula_id, inputs)
    assert result["status"] == "ok", result
    return {name: out["value"] for name, out in result["artifact"]["outputs"].items()}


def rejected(formula_id, **inputs):
    result = engine.evaluate(formula_id, inputs)
    assert result["status"] == "error", result
    return result["code"]


def close(actual, expected, rel=1e-9):
    return math.isclose(actual, expected, rel_tol=rel)


# --- mechanics.rotational-power.v1 -------------------------------------------------------

ROT = "mechanics.rotational-power.v1"


def test_rotational_power_any_two_of_three():
    # P = T·ω = 10 N·m × 100 rad/s = 1000 W, and back.
    assert run(ROT, torque=inp(10, "N·m"), angularSpeed=inp(100, "rad/s")) == {"power": 1000}
    out = run(ROT, power=inp(1000, "W"), angularSpeed=inp(100, "rad/s"))
    assert set(out) == {"torque"} and close(out["torque"], 10)
    out = run(ROT, power=inp(1000, "W"), torque=inp(10, "N·m"))
    assert set(out) == {"angularSpeed"} and close(out["angularSpeed"], 100)
    # 1.5 kW at 1450 rpm: T = 1500 / (1450 × 2π/60) = 9.8786 N·m.
    out = run(ROT, power=inp(1.5, "kW"), angularSpeed=inp(1450, "rpm"))
    assert close(out["torque"], 1500 / (1450 * RPM))


def test_rotational_power_openstax_example_10_19():
    # 9.0e4 W at 300 rev/min: τ = P/ω = 90000 / 31.416 = 2864.8 N·m (the source rounds ω to 31.4).
    out = run(ROT, power=inp(9.0e4, "W"), angularSpeed=inp(300, "rpm"))
    assert close(out["torque"], 90000 / (300 * RPM))
    assert round(out["torque"], 1) == 2864.8


def test_rotational_power_input_errors():
    assert rejected(ROT) == "invalid_input"
    assert rejected(ROT, power=inp(1000, "W")) == "invalid_input"
    three = {"power": inp(1, "W"), "torque": inp(1, "N·m"), "angularSpeed": inp(1, "rad/s")}
    assert rejected(ROT, **three) == "invalid_input"
    assert rejected(ROT, power=inp(1000, "W"), torque=inp(0, "N·m")) == "invalid_input"
    assert rejected(ROT, power=inp(1000, "W"), angularSpeed=inp(0, "rad/s")) == "invalid_input"


# --- fluid.batch-heating.v1 --------------------------------------------------------------

HEAT = "fluid.batch-heating.v1"


def test_batch_heating_openstax_example_14_1():
    # Water of Example 14.1: Q = 0.250 kg × 4186 J/(kg·K) × 60 K = 62790 J (62.8 kJ).
    out = run(
        HEAT,
        mass=inp(0.250, "kg"),
        specificHeat=inp(4186, "J/(kg·K)"),
        initialTemperature=inp(20, "°C"),
        finalTemperature=inp(80, "°C"),
    )
    assert close(out["heatRequired"], 0.250 * 4186 * 60)
    assert round(out["heatRequired"] / 1000, 1) == 62.8
    assert close(out["temperatureChange"], 60)
    assert "heaterPower" not in out and "heatSupplied" not in out
    # temperatureChange alone gives the same heat.
    alone = run(
        HEAT,
        mass=inp(0.250, "kg"),
        specificHeat=inp(4.186, "kJ/(kg·K)"),
        temperatureChange=inp(60, "K"),
    )
    assert close(alone["heatRequired"], 0.250 * 4186 * 60)


def test_batch_heating_engineering_toolbox_tank():
    # 1000 L at 1 kg/L, cp 4.2 kJ/(kg·K), 20 -> 90 °C: E = 4.2 × 70 × 1000 = 294000 kJ = 81.7 kWh.
    out = run(
        HEAT,
        volume=inp(1000, "L"),
        density=inp(1000, "kg/m³"),
        specificHeat=inp(4.2, "kJ/(kg·K)"),
        initialTemperature=inp(20, "°C"),
        finalTemperature=inp(90, "°C"),
        heatingTime=inp(2, "h"),
        efficiency=inp(0.9),
    )
    assert close(out["mass"], 1000)
    assert close(out["heatRequired"], 4200 * 70 * 1000)
    assert round(out["heatRequired"] / 3.6e6, 1) == 81.7
    # P = Q/(t·η) = 2.94e8 J / (7200 s × 0.9) = 45370 W; the heater supplies Q/η.
    assert close(out["heaterPower"], 2.94e8 / (7200 * 0.9))
    assert close(out["heatSupplied"], 2.94e8 / 0.9)


def test_batch_heating_tank_from_volume_and_fluid():
    # 100 L of water, 20 -> 60 °C. Density at the initial 20 °C, NIST row 998.21 kg/m³;
    # cp at the mean 40 °C, NIST row 4.1794 J/(g·K).
    out = run(
        HEAT,
        volume=inp(100, "L"),
        fluid=inp("water"),
        initialTemperature=inp(20, "°C"),
        finalTemperature=inp(60, "°C"),
        heatingTime=inp(30, "min"),
    )
    mass = 0.100 * 998.21
    assert close(out["densityUsed"], 998.21)
    assert close(out["mass"], mass)
    assert close(out["specificHeatUsed"], 4179.4)
    assert close(out["heatRequired"], mass * 4179.4 * 40)
    assert close(out["heaterPower"], mass * 4179.4 * 40 / 1800)
    # initialTemperature with temperatureChange is the same batch.
    same = run(
        HEAT,
        volume=inp(100, "L"),
        fluid=inp("water"),
        initialTemperature=inp(20, "°C"),
        temperatureChange=inp(40, "K"),
    )
    assert close(same["heatRequired"], out["heatRequired"])
    # Dry air, 10 kg, 20 -> 100 °C: cp at 60 °C between the 320 K (1.007) and 340 K (1.009)
    # rows, 1007 + 2 × (60 − 46.85)/20 = 1008.315 J/(kg·K).
    air = run(
        HEAT,
        mass=inp(10, "kg"),
        fluid=inp("air"),
        initialTemperature=inp(20, "°C"),
        finalTemperature=inp(100, "°C"),
    )
    assert close(air["specificHeatUsed"], 1007 + 2 * (60 - 46.85) / 20)
    assert close(air["heatRequired"], 10 * (1007 + 2 * (60 - 46.85) / 20) * 80)


def test_batch_heating_time_from_heater_power():
    # t = Q/(P·η) = 62790 J / (1000 W × 0.8) = 78.4875 s.
    out = run(
        HEAT,
        mass=inp(0.250, "kg"),
        specificHeat=inp(4186, "J/(kg·K)"),
        temperatureChange=inp(60, "K"),
        heaterPower=inp(1, "kW"),
        efficiency=inp(0.8),
    )
    assert close(out["heatingTime"], 62790 / (1000 * 0.8))
    assert "heaterPower" not in out


def test_batch_heating_input_errors():
    cp = {"specificHeat": inp(4186, "J/(kg·K)")}
    rise = {"temperatureChange": inp(10, "K")}
    assert rejected(HEAT, **cp, **rise) == "invalid_input"  # no mass
    assert rejected(HEAT, volume=inp(1, "L"), **cp, **rise) == "invalid_input"  # no density
    assert rejected(HEAT, mass=inp(1, "kg"), volume=inp(1, "L"), **cp, **rise) == "invalid_input"
    assert rejected(HEAT, mass=inp(1, "kg"), **rise) == "invalid_input"  # no cp
    # fluid tables need a temperature, not only the change.
    assert rejected(HEAT, mass=inp(1, "kg"), fluid=inp("water"), **rise) == "invalid_input"
    temps = {"initialTemperature": inp(60, "°C"), "finalTemperature": inp(20, "°C")}
    assert rejected(HEAT, mass=inp(1, "kg"), **cp, **temps) == "invalid_input"  # cooling
    three = {
        "initialTemperature": inp(20, "°C"),
        "finalTemperature": inp(30, "°C"),
        "temperatureChange": inp(10, "K"),
    }
    assert rejected(HEAT, mass=inp(1, "kg"), **cp, **three) == "invalid_input"
    both = {"heatingTime": inp(1, "min"), "heaterPower": inp(1, "kW")}
    assert rejected(HEAT, mass=inp(1, "kg"), **cp, **rise, **both) == "invalid_input"
    assert rejected(HEAT, mass=inp(1, "kg"), **cp, **rise, efficiency=inp(1.2)) == "invalid_input"
    hot = {"initialTemperature": inp(20, "°C"), "finalTemperature": inp(120, "°C")}
    assert rejected(HEAT, mass=inp(1, "kg"), fluid=inp("water"), **hot) == "invalid_input"


# --- fluid.water-air-properties.v1: cp ---------------------------------------------------


def test_water_air_specific_heat_rows():
    def cp(fluid, celsius):
        return run(
            "fluid.water-air-properties.v1", fluid=inp(fluid), temperature=inp(celsius, "°C")
        )["specificHeat"]

    # NIST WebBook rows (Cp in J/(g·K)): 0.01 °C 4.2194, 20 °C 4.1841, 100 °C (0.102 MPa) 4.2157.
    assert close(cp("water", 0.01), 4219.4)
    assert close(cp("water", 20), 4184.1)
    assert close(cp("water", 100), 4215.7)
    assert close(cp("water", 20.5), (4184.1 + 4183.4) / 2)  # 20 and 21 °C rows
    # Engineering ToolBox 1 bar rows: 300 K 1.006; 200 °C between 400 K 1.014 and 500 K 1.030.
    assert close(cp("air", 26.85), 1006)
    assert close(cp("air", 200), 1014 + 16 * (200 - 126.85) / 100)
    assert close(cp("air", -25), 1006)
    # One cp per water temperature row, and the air table covers the whole air range.
    assert len(fluid_properties.WATER_CP) == len(fluid_properties.WATER_TEMPERATURE)
    assert fluid_properties.AIR_CP_TEMPERATURE[0] <= fluid_properties.AIR_TEMPERATURE[0]
    assert fluid_properties.AIR_CP_TEMPERATURE[-1] >= fluid_properties.AIR_TEMPERATURE[-1]
    # The density and viscosity outputs are unchanged: 20 °C water, 998.21 kg/m³.
    out = run("fluid.water-air-properties.v1", fluid=inp("water"), temperature=inp(20, "°C"))
    assert close(out["density"], 998.21)


# --- fluid.cross-section-mean-speed.v1 ---------------------------------------------------

SPEED = "fluid.cross-section-mean-speed.v1"


def test_pipe_speed_from_inner_diameter_and_back():
    flow = inp(30, "L/min")  # 5e-4 m³/s
    # v = Q/(πd²/4) = 5e-4 / (π × 0.020² / 4) = 1.5915 m/s
    out = run(SPEED, actualVolumetricFlow=flow, innerDiameter=inp(20, "mm"))
    assert close(out["flowArea"], math.pi * 0.020**2 / 4)
    assert close(out["meanSpeed"], 5e-4 / (math.pi * 0.020**2 / 4))
    # d = √(4Q/(πv)) = √(4 × 5e-4 / (π × 2)) = 17.84 mm
    out = run(SPEED, actualVolumetricFlow=flow, targetSpeed=inp(2, "m/s"))
    assert close(out["innerDiameter"], math.sqrt(4 * 5e-4 / (math.pi * 2)))
    assert close(out["flowArea"], 5e-4 / 2)
    assert "meanSpeed" not in out
    # The area form is unchanged.
    assert close(run(SPEED, actualVolumetricFlow=flow, flowArea=inp(250, "mm²"))["meanSpeed"], 2)


def test_pipe_speed_input_errors():
    flow = inp(30, "L/min")
    assert rejected(SPEED) == "missing_input"
    assert rejected(SPEED, actualVolumetricFlow=flow) == "invalid_input"
    two = {"flowArea": inp(250, "mm²"), "innerDiameter": inp(20, "mm")}
    assert rejected(SPEED, actualVolumetricFlow=flow, **two) == "invalid_input"
    assert rejected(SPEED, actualVolumetricFlow=flow, targetSpeed=inp(0, "m/s")) == "invalid_input"


# --- belt.pulley-drive.v2 ----------------------------------------------------------------

PULLEY = "belt.pulley-drive.v2"
AXIS = {
    "resistingForce": inp(100, "N"),
    "linearSpeed": inp(1, "m/s"),
    "linearAcceleration": inp(2, "m/s²"),
    "efficiency": inp(0.9),
}


def test_pulley_drive_from_pitch_diameter():
    # r = D/2 = 25 mm; T = F·r/η = 100 × 0.025 / 0.9 = 2.7778 N·m; ω = v/r = 40 rad/s;
    # α = a/r = 80 rad/s².
    out = run(PULLEY, **AXIS, pitchDiameter=inp(50, "mm"))
    assert close(out["pitchRadius"], 0.025)
    assert close(out["pulleyLoadTorque"], 100 * 0.025 / 0.9)
    assert close(out["pulleyAngularSpeed"], 40)
    assert close(out["pulleyAngularAcceleration"], 80)
    # The same radius from pitch × teeth gives the same result: 5 mm × 20 / (2π).
    teeth = run(PULLEY, **AXIS, beltPitch=inp(5, "mm"), pulleyTeeth=inp(20))
    by_d = run(PULLEY, **AXIS, pitchDiameter=inp(5 * 20 / math.pi, "mm"))
    for name in teeth:
        assert close(by_d[name], teeth[name])


def test_pulley_drive_pitch_input_errors():
    both = {"beltPitch": inp(5, "mm"), "pulleyTeeth": inp(20), "pitchDiameter": inp(50, "mm")}
    assert rejected(PULLEY, **AXIS, **both) == "invalid_input"
    assert rejected(PULLEY, **AXIS) == "invalid_input"
    assert rejected(PULLEY, **AXIS, beltPitch=inp(5, "mm")) == "invalid_input"
    assert rejected(PULLEY) == "missing_input"


# --- spring.compression-static-design.v1 -------------------------------------------------

SPRING = "spring.compression-static-design.v1"
WIRE = {
    "wireDiameter": inp(2, "mm"),
    "meanCoilDiameter": inp(20, "mm"),  # C = 10
    "shearModulus": inp(79.3, "GPa"),
    "workingForce": inp(50, "N"),
}
NOMINAL = 8 * 50 * 0.020 / (math.pi * 0.002**3)  # 8FD/(πd³) = 318.31 MPa


def test_compression_static_wahl_factor():
    # KW = (4C − 1)/(4C − 4) + 0.615/C = 39/36 + 0.0615 = 1.14483; KB = 42/37 = 1.13514.
    kw = 39 / 36 + 0.615 / 10
    out = run(
        SPRING, **WIRE, activeCoils=inp(10), stressFactor=inp("wahl"),
        torsionalYieldStrength=inp(700, "MPa"),
    )  # fmt: skip
    assert close(out["wahlFactor"], kw) and "bergstrasserFactor" not in out
    assert close(out["workingStress"], kw * NOMINAL)
    assert close(out["yieldForce"], 700e6 / (kw * NOMINAL / 50))
    default = run(SPRING, **WIRE, activeCoils=inp(10))
    assert close(default["bergstrasserFactor"], 42 / 37) and "wahlFactor" not in default
    assert close(default["workingStress"], 42 / 37 * NOMINAL)
    named = run(SPRING, **WIRE, activeCoils=inp(10), stressFactor=inp("bergstrasser"))
    assert close(named["workingStress"], default["workingStress"])


def test_compression_static_active_coils_direct():
    # k = d⁴G/(8D³Na) = 0.002⁴ × 79.3e9 / (8 × 0.020³ × 10) = 1982.5 N/m.
    rate = 0.002**4 * 79.3e9 / (8 * 0.020**3 * 10)
    out = run(SPRING, **WIRE, activeCoils=inp(10), torsionalYieldStrength=inp(700, "MPa"))
    assert close(out["springRate"], rate) and close(out["activeCoils"], 10)
    assert close(out["workingDeflection"], 50 / rate)
    for left_out in ("solidLength", "solidSafeFreeLength", "pitch", "forceAtSolid"):
        assert left_out not in out
    assert "yieldForce" in out and "workingSafetyFactor" in out
    # The same spring through totalCoils: squared ends have 2 end coils, Nt = 12, Ls = d(Nt+1).
    total = run(SPRING, **WIRE, totalCoils=inp(12), endType=inp("squared"))
    assert close(total["springRate"], rate) and close(total["solidLength"], 0.002 * 13)
    # Both: activeCoils sets the rate, totalCoils the solid length.
    both = run(
        SPRING, **WIRE, activeCoils=inp(10), totalCoils=inp(12.5), endType=inp("squared"),
        freeLength=inp(60, "mm"),
    )  # fmt: skip
    assert close(both["springRate"], rate) and close(both["solidLength"], 0.002 * 13.5)
    assert close(both["forceAtSolid"], rate * (0.060 - 0.027))
    assert close(both["pitch"], (0.060 - 3 * 0.002) / 10)  # squared: (L0 − 3d)/Na


def test_compression_static_coil_input_errors():
    # Without coils the stress is still given (no rate), but a deflection needs the rate.
    assert rejected(SPRING, **WIRE, deflection=inp(5, "mm")) == "invalid_input"
    assert rejected(SPRING, **WIRE, totalCoils=inp(12)) == "invalid_input"
    assert rejected(SPRING, **WIRE, activeCoils=inp(10), freeLength=inp(60, "mm")) == (
        "invalid_input"
    )
    assert rejected(SPRING, **WIRE, activeCoils=inp(10), stressFactor=inp("other")) == (
        "invalid_input"
    )


# --- beams: bending stress ---------------------------------------------------------------

STIFF = {"elasticModulus": inp(200, "GPa"), "secondMoment": inp(1e-8, "m⁴")}


def test_beam_bending_stress_and_safety():
    # Simply supported, centre load: M = PL/4 = 1000 × 1/4 = 250 N·m; σ = M/Z = 250/2e-6
    # = 125 MPa; n = Sy/σ = 250/125 = 2.
    out = run(
        "beam.simply-supported-center-load.v1", load=inp(1000, "N"), length=inp(1, "m"), **STIFF,
        sectionModulus=inp(2, "cm³"), yieldStrength=inp(250, "MPa"),
    )  # fmt: skip
    assert close(out["maximumBendingStress"], 250 / 2e-6)
    assert close(out["yieldSafetyFactor"], 2)
    # Cantilever, uniform 1000 N/m over 2 m: W = 2000 N, M = WL/2 = 2000 N·m; σ = 2000/1e-5.
    out = run(
        "beam.cantilever-uniform-load.v1", distributedLoad=inp(1000, "N/m"), length=inp(2, "m"),
        **STIFF, sectionModulus=inp(10, "cm³"),
    )  # fmt: skip
    assert close(out["maximumBendingStress"], 2000 / 1e-5) and "yieldSafetyFactor" not in out
    # Fixed-fixed, uniform 1200 N over 1 m: Mmax = WL/12 = 100 N·m at the ends; σ = 100/1e-6.
    out = run(
        "beam.fixed-fixed-uniform-load.v1", totalLoad=inp(1200, "N"), length=inp(1, "m"),
        **STIFF, sectionModulus=inp(1, "cm³"),
    )  # fmt: skip
    assert close(out["maximumBendingStress"], 100 / 1e-6)
    # Cantilever, end load: M = PL = 500 × 0.4 = 200 N·m; σ = 200/4e-6 = 50 MPa; n = 235/50.
    out = run(
        "beam.cantilever-end-load.v1", load=inp(500, "N"), length=inp(0.4, "m"), **STIFF,
        sectionModulus=inp(4000, "mm³"), yieldStrength=inp(235, "MPa"),
    )  # fmt: skip
    assert close(out["maximumBendingStress"], 50e6) and close(out["yieldSafetyFactor"], 4.7)
    # Simply supported, offset load: M = Pab/L = 1000 × 0.25 × 0.75 / 1 = 187.5 N·m; σ = M/1.5e-6.
    out = run(
        "beam.simply-supported-offset-load.v1", load=inp(1000, "N"), length=inp(1, "m"),
        loadPosition=inp(0.25, "m"), **STIFF, sectionModulus=inp(1.5, "cm³"),
    )  # fmt: skip
    assert close(out["maximumBendingStress"], 187.5 / 1.5e-6)
    # Zero load: the stress is 0 and the safety factor infinite.
    out = run(
        "beam.fixed-fixed-center-load.v1", load=inp(0, "N"), length=inp(1, "m"), **STIFF,
        sectionModulus=inp(1, "cm³"), yieldStrength=inp(250, "MPa"),
    )  # fmt: skip
    assert out["maximumBendingStress"] == 0 and out["yieldSafetyFactor"] == math.inf


def test_beam_without_section_modulus_is_unchanged():
    out = run(
        "beam.simply-supported-uniform-load.v1", totalLoad=inp(800, "N"), length=inp(2, "m"),
        **STIFF,
    )  # fmt: skip
    assert "maximumBendingStress" not in out and close(out["maximumBendingMoment"], 800 * 2 / 8)
    code = rejected(
        "beam.fixed-guided-end-load.v1", load=inp(100, "N"), length=inp(1, "m"), **STIFF,
        yieldStrength=inp(250, "MPa"),
    )  # fmt: skip
    assert code == "invalid_input"


# --- vacuum.suction-cup-holding-force.v1 and pressure.thin-wall-stress.v1 --------------------


def test_suction_cup_liftable_mass():
    # A = π × 0.050²/4; F = 60 kPa × A × 2 = 235.62 N; m = F/(g·S) = 235.62/(9.80665 × 2) = 12.01 kg.
    force = 60e3 * math.pi * 0.050**2 / 4 * 2
    cups = {
        "cupDiameter": inp(50, "mm"),
        "vacuumPressureDifference": inp(60, "kPa(d)"),
        "cupCount": inp(2),
    }
    out = run("vacuum.suction-cup-holding-force.v1", **cups, safetyFactor=inp(2))
    assert close(out["theoreticalHoldingForce"], force)
    assert close(out["liftableMass"], force / (G0 * 2))
    # Without a safety factor, the theoretical F/g.
    out = run("vacuum.suction-cup-holding-force.v1", **cups)
    assert close(out["liftableMass"], force / G0)


def test_thin_wall_stress_from_inner_diameter():
    # D = Di + t = 100 + 5 = 105 mm, r = 52.5 mm: hoop = p·r/t = 1 MPa × 52.5/5 = 10.5 MPa.
    wall = {"internalPressure": inp(1, "MPa(g)"), "wallThickness": inp(5, "mm")}
    out = run("pressure.thin-wall-stress.v1", **wall, innerDiameter=inp(100, "mm"))
    assert close(out["meanDiameterUsed"], 0.105)
    assert close(out["hoopStress"], 1e6 * 0.0525 / 0.005)
    assert close(out["axialStress"], 1e6 * 0.0525 / (2 * 0.005))
    same = run("pressure.thin-wall-stress.v1", **wall, meanDiameter=inp(105, "mm"))
    assert close(same["hoopStress"], out["hoopStress"]) and "meanDiameterUsed" not in same
    both = {"innerDiameter": inp(100, "mm"), "meanDiameter": inp(105, "mm")}
    assert rejected("pressure.thin-wall-stress.v1", **wall, **both) == "invalid_input"
    assert rejected("pressure.thin-wall-stress.v1", **wall) == "invalid_input"


@pytest.mark.parametrize(
    "formula_id",
    [
        HEAT,
        ROT,
        SPEED,
        PULLEY,
        SPRING,
        "beam.simply-supported-center-load.v1",
        "vacuum.suction-cup-holding-force.v1",
        "pressure.thin-wall-stress.v1",
        "fluid.water-air-properties.v1",
    ],
)
def test_changed_formulas_stay_runnable(formula_id):
    assert engine.is_runnable(engine.get_formula(formula_id))
