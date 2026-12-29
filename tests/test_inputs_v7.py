"""Inputs in the form designers have them, round 7: a formula no longer asks for an input that
the asked result does not use. Each changed formula is checked twice: without the input (the
outputs that need it are left out, or a neutral value such as constant speed is used) and with
it (the same numbers as before the change). Expected values are worked by hand from the
equations in the comments."""

from __future__ import annotations

import math

import pytest

import mechcalc.formulas.index  # noqa: F401 - registers every formula
from mechcalc import mcp_server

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


def close(actual: float, expected: float, rel: float = 1e-9) -> bool:
    return math.isclose(actual, expected, rel_tol=rel)


def absent(out: dict, *names: str) -> bool:
    return all(name not in out for name in names)


# --- constant speed and a horizontal axis when no acceleration or incline is given ----------


def test_conveyor_constant_speed_horizontal():
    # 100 kg on a level belt, μ = 0.05, 0.5 m/s, drum radius 50 mm, η = 0.9, no acceleration:
    # Fr = 0.05·100·9.80665 = 49.03325 N, Fi = 0, T = 49.03325·0.05/0.9 = 2.72407 N·m,
    # P = 49.03325·0.5/0.9 = 27.2407 W.
    out = exact(
        "conveyor.drive-load.v2",
        totalMass="100 kg",
        frictionCoefficient="0.05",
        speed="0.5 m/s",
        driveRadius="50 mm",
        efficiency="0.9",
    )
    fr = 0.05 * 100 * G
    assert close(out["resistingForce"], fr)
    assert out["inertialForce"] == 0
    assert close(out["maximumForce"], fr)
    assert close(out["loadTorque"], fr * 0.05 / 0.9)
    assert close(out["loadPower"], fr * 0.5 / 0.9)


def test_conveyor_with_acceleration_and_incline():
    # Same belt rising 10° and accelerating at 0.5 m/s²: Fr = μmg·cos10° + mg·sin10°
    # = 48.288 + 170.290 = 218.578 N, Fi = 100·0.5 = 50 N, Fmax = 268.578 N.
    out = exact(
        "conveyor.drive-load.v2",
        totalMass="100 kg",
        frictionCoefficient="0.05",
        incline="10 deg",
        acceleration="0.5 m/s^2",
    )
    theta = math.radians(10)
    fr = 0.05 * 100 * G * math.cos(theta) + 100 * G * math.sin(theta)
    assert close(out["resistingForce"], fr)
    assert close(out["inertialForce"], 50)
    assert close(out["maximumForce"], fr + 50)


def test_linear_axis_constant_speed_horizontal():
    # 20 kg on a level guide, μ = 0.1: N = 196.133 N, Ff = 19.6133 N, no inertial force.
    out = exact("mechanics.linear-axis-forces.v2", mass="20 kg", frictionCoefficient="0.1")
    assert close(out["normalForce"], 20 * G)
    assert close(out["frictionForce"], 2 * G)
    assert out["inertialForce"] == 0
    assert out["gravityForce"] == 0
    assert close(out["requiredForce"], 2 * G)


def test_linear_axis_with_acceleration_and_incline():
    # 30° incline, 2 m/s²: N = 20g·cos30° = 169.856 N, Fg = 20g·sin30° = 98.0665 N,
    # Ff = 16.9856 N, Fi = 40 N, Freq = 155.052 N.
    out = exact(
        "mechanics.linear-axis-forces.v2",
        mass="20 kg",
        frictionCoefficient="0.1",
        incline="30 deg",
        acceleration="2 m/s^2",
    )
    normal = 20 * G * math.cos(math.radians(30))
    gravity = 20 * G * 0.5
    assert close(out["normalForce"], normal)
    assert close(out["gravityForce"], gravity)
    assert close(out["inertialForce"], 40)
    assert close(out["requiredForce"], gravity + 0.1 * normal + 40)


def test_ballscrew_axis_torque_constant_speed():
    # 30 kg, lead 10 mm, η = 0.9, μ = 0.1, no acceleration: Ff = 29.42 N,
    # T1 = 29.42·0.01/(2π·0.9) = 0.052026 N·m; the inertia torques are 0 and Tk = T1. The
    # screw inertia is not needed at constant speed.
    out = exact(
        "ballscrew.axis-acceleration-torque.v1",
        movingMass="30 kg",
        lead="10 mm",
        efficiency="0.9",
        frictionCoefficient="0.1",
    )
    t1 = 0.1 * 30 * G * 0.01 / (2 * math.pi * 0.9)
    assert close(out["loadTorque"], t1)
    assert out["angularAcceleration"] == 0
    assert out["inertiaTorque"] == 0
    assert close(out["accelerationTorque"], t1)
    assert absent(out, "screwInertia", "totalInertia")


def test_ballscrew_axis_torque_accelerating():
    # a = 2 m/s²: ω' = 2π·2/0.01 = 1256.64 rad/s², JL = 30·(0.01/2π)² = 7.599e-5 kg·m²,
    # Js = 1e-5 kg·m²: Tk = 0.052026 + (7.599e-5 + 1e-5)·1256.64 = 0.16009 N·m.
    out = exact(
        "ballscrew.axis-acceleration-torque.v1",
        movingMass="30 kg",
        lead="10 mm",
        efficiency="0.9",
        frictionCoefficient="0.1",
        linearAcceleration="2 m/s^2",
        screwInertia="1e-5 kg*m^2",
    )
    t1 = 0.1 * 30 * G * 0.01 / (2 * math.pi * 0.9)
    alpha = 2 * math.pi * 2 / 0.01
    jl = 30 * (0.01 / (2 * math.pi)) ** 2
    assert close(out["angularAcceleration"], alpha)
    assert close(out["accelerationTorque"], t1 + (jl + 1e-5) * alpha)


def test_inverse_payload_constant_speed_horizontal():
    # 1 N·m motor, lead 10 mm, ηs = 0.9, μ = 0.1, level, no acceleration, no inertias:
    # torque per kg = g·0.1·0.01/(2π·0.9) = 1.73420e-3 N·m/kg, so m = 1/1.7342e-3 = 576.64 kg;
    # axial limit (5000 N)/(0.1·g) = 5098.6 kg; the motor torque governs.
    out = exact(
        "ballscrew.inverse-payload.v1",
        availableMotorTorque="1 N*m",
        lead="10 mm",
        screwEfficiency="0.9",
        frictionCoefficient="0.1",
        allowableAxialLoad="5000 N",
    )
    per_kg = 0.1 * G * 0.01 / (2 * math.pi * 0.9)
    assert close(out["torquePerMass"], per_kg)
    assert out["fixedMotorTorque"] == 0
    assert close(out["torqueLimitedMass"], 1 / per_kg)
    assert close(out["axialLoadLimitedMass"], 5000 / (0.1 * G))
    # Accelerating without the inertias is refused, saying what to give.
    message = error(
        "ballscrew.inverse-payload.v1",
        availableMotorTorque="1 N*m",
        lead="10 mm",
        screwEfficiency="0.9",
        frictionCoefficient="0.1",
        allowableAxialLoad="5000 N",
        acceleration="2 m/s^2",
    )
    assert "motorInertia" in message


def test_inverse_payload_accelerating():
    # a = 2 m/s², Jm = 1e-4, Js = 2e-4 kg·m²: α = 2π·2/0.01 = 1256.64 rad/s²,
    # T_fixed = (2e-4 + 1e-4)·1256.64 = 0.37699 N·m, per kg = 1.7342e-3 + 2·0.01/2π
    # = 4.9173e-3 N·m/kg, m = (1 − 0.37699)/4.9173e-3 = 126.70 kg.
    out = exact(
        "ballscrew.inverse-payload.v1",
        availableMotorTorque="1 N*m",
        motorInertia="1e-4 kg*m^2",
        screwInertia="2e-4 kg*m^2",
        lead="10 mm",
        screwEfficiency="0.9",
        frictionCoefficient="0.1",
        incline="0 deg",
        acceleration="2 m/s^2",
        allowableAxialLoad="5000 N",
    )
    alpha = 2 * math.pi * 2 / 0.01
    fixed = 3e-4 * alpha
    per_kg = 0.1 * G * 0.01 / (2 * math.pi * 0.9) + 2 * 0.01 / (2 * math.pi)
    assert close(out["fixedMotorTorque"], fixed)
    assert close(out["torqueLimitedMass"], (1 - fixed) / per_kg)


# --- inputs that feed only some outputs ------------------------------------------------------


def test_reflected_inertia_without_rotor():
    # 0.01 kg·m² behind a 10:1 reduction: 0.01/10² = 1e-4 kg·m² at the motor; no ratio.
    out = exact("servo.inertia-ratio.v1", loadInertia="0.01 kg*m^2", ratio="10")
    assert close(out["reflectedLoadInertia"], 1e-4)
    assert absent(out, "inertiaRatio")


def test_inertia_ratio_with_rotor():
    # With a 2e-5 kg·m² rotor the ratio is 1e-4/2e-5 = 5.
    out = exact(
        "servo.inertia-ratio.v1",
        loadInertia="0.01 kg*m^2",
        ratio="10",
        motorRotorInertia="2e-5 kg*m^2",
    )
    assert close(out["reflectedLoadInertia"], 1e-4)
    assert close(out["inertiaRatio"], 5)


def test_bolt_joint_loads_without_area_and_strength():
    # Fi = 20 kN, P = 5 kN, C = 0.2: Fb = 0.2·5 + 20 = 21 kN, clamp = 20 − 0.8·5 = 16 kN,
    # n0 = 20/(5·0.8) = 5. Stress and proof-load results are left out.
    out = exact(
        "joint.preloaded-tension-joint.v1",
        preload="20 kN",
        externalLoad="5 kN",
        jointConstant="0.2",
    )
    assert close(out["boltLoad"], 21000)
    assert close(out["memberClampForce"], 16000)
    assert close(out["separationFactor"], 5)
    assert absent(out, "boltStress", "proofLoad", "yieldSafetyFactor", "loadFactor")
    assert absent(out, "recommendedPreloadReused", "recommendedPreloadPermanent")
    assert (
        texts(
            "joint.preloaded-tension-joint.v1",
            preload="20 kN",
            externalLoad="5 kN",
            jointConstant="0.2",
        )["jointState"]
        == "clamped"
    )
    # The stress area alone adds the bolt stress: 21000 N/58 mm² = 362.07 MPa.
    with_area = exact(
        "joint.preloaded-tension-joint.v1",
        preload="20 kN",
        externalLoad="5 kN",
        jointConstant="0.2",
        tensileStressArea="58 mm^2",
    )
    assert close(with_area["boltStress"], 21000 / 58e-6)
    assert absent(with_area, "proofLoad")
    # A preload fraction needs the proof load, so it asks for both.
    message = error("joint.preloaded-tension-joint.v1", preloadFraction="0.75")
    assert "tensileStressArea" in message and "proofStrength" in message


def test_bolt_joint_with_area_and_strength():
    # At = 58 mm², Sp = 600 MPa: Fp = 34.8 kN, np = 34.8/21 = 1.6571, nL = (34.8 − 20)/(0.2·5)
    # = 14.8, recommended preloads 0.75·Fp = 26.1 kN and 0.90·Fp = 31.32 kN.
    out = exact(
        "joint.preloaded-tension-joint.v1",
        preload="20 kN",
        externalLoad="5 kN",
        jointConstant="0.2",
        tensileStressArea="58 mm^2",
        proofStrength="600 MPa",
    )
    assert close(out["boltLoad"], 21000)
    assert close(out["proofLoad"], 34800)
    assert close(out["yieldSafetyFactor"], 34.8 / 21)
    assert close(out["loadFactor"], 14.8)
    assert close(out["separationFactor"], 5)
    assert close(out["recommendedPreloadReused"], 26100)


def test_motor_input_power_without_power_factor():
    # 3 kW shaft at η = 0.85: Pin = 3529.41 W. Without the power factor there is no apparent
    # power and no current, even with the voltage.
    out = exact(
        "electrical.three-phase-motor-load.v1",
        shaftPower="3 kW",
        efficiency="0.85",
        lineVoltage="400 V",
    )
    assert close(out["inputPower"], 3000 / 0.85)
    assert absent(out, "apparentPower", "lineCurrent")


def test_motor_current_with_power_factor():
    # PF 0.8: S = 3529.41/0.8 = 4411.76 VA, I = 4411.76/(√3·400) = 6.368 A.
    out = exact(
        "electrical.three-phase-motor-load.v1",
        shaftPower="3 kW",
        efficiency="0.85",
        powerFactor="0.8",
        lineVoltage="400 V",
    )
    apparent = 3000 / 0.85 / 0.8
    assert close(out["apparentPower"], apparent)
    assert close(out["lineCurrent"], apparent / (math.sqrt(3) * 400))


def test_weld_group_geometry_without_load():
    # Box 100 × 150 mm, leg 6 mm: L = 500 mm, A = 0.707·6·500 = 2121 mm²,
    # Ju = (b + d)³/6 = 250³/6 = 2.6042e6 mm³, J = 0.707·6·Ju = 1.10469e7 mm⁴, x̄ = 50 mm.
    out = exact(
        "weld.fillet-group-torsion.v1",
        weldPattern="box",
        legSize="6 mm",
        width="100 mm",
        depth="150 mm",
    )
    assert close(out["throatArea"], 2121e-6)
    assert close(out["polarMoment"], 0.707 * 0.006 * 0.25**3 / 6)
    assert close(out["centroidOffset"], 0.05)
    assert absent(out, "torsionalMoment", "primaryShearStress", "maximumShearStress")
    # A load without its eccentricity is refused.
    message = error(
        "weld.fillet-group-torsion.v1",
        weldPattern="box",
        legSize="6 mm",
        width="100 mm",
        depth="150 mm",
        shearLoad="10 kN",
    )
    assert "eccentricity" in message


def test_weld_group_stresses_with_load():
    # V = 10 kN at e = 200 mm: M = 2000 N·m, τ' = 10000/2121 mm² = 4.7148 MPa. At the corner
    # nearest the load line (x − x̄ = −50, y − ȳ = ±75 mm) the twist adds (M/J)·50 mm = 9.052 MPa
    # along the load and (M/J)·75 mm = 13.578 MPa across it: τmax = √(13.767² + 13.578²) = 19.34 MPa.
    out = exact(
        "weld.fillet-group-torsion.v1",
        weldPattern="box",
        legSize="6 mm",
        width="100 mm",
        depth="150 mm",
        shearLoad="10 kN",
        eccentricity="200 mm",
    )
    polar = 0.707 * 0.006 * 0.25**3 / 6
    primary = 10000 / 2121e-6
    rate = 2000 / polar
    assert close(out["torsionalMoment"], 2000)
    assert close(out["primaryShearStress"], primary)
    assert close(out["maximumShearStress"], math.hypot(primary + rate * 0.05, rate * 0.075))


def test_fillet_throat_without_load():
    # Leg 6 mm, 100 mm of weld: t = 0.707·6 = 4.242 mm, A = 424.2 mm².
    out = exact("weld.fillet-direct-shear.v1", legSize="6 mm", weldLength="100 mm")
    assert close(out["throatThickness"], 0.004242)
    assert close(out["throatArea"], 424.2e-6)
    assert absent(out, "throatShearStress", "safetyFactor", "minimumWeldLength")


def test_fillet_stress_with_load():
    # F = 20 kN: τ = 20000/424.2 mm² = 47.148 MPa; against 100 MPa n = 2.121 and
    # Lmin = 20000/(4.242 mm·100 MPa) = 47.15 mm.
    out = exact(
        "weld.fillet-direct-shear.v1",
        load="20 kN",
        legSize="6 mm",
        weldLength="100 mm",
        allowableShearStress="100 MPa",
    )
    assert close(out["throatShearStress"], 20000 / 424.2e-6)
    assert close(out["safetyFactor"], 100e6 * 424.2e-6 / 20000)
    assert close(out["minimumWeldLength"], 20000 / (0.004242 * 100e6))


# E = 200 GPa, I = 1e6 mm⁴ = 1e-6 m⁴, L = 1 m, so EI/L³ = 2e5 N/m.
BEAM_STIFFNESS = {
    "beam.cantilever-end-load.v1": 3,  # k = 3EI/L³ = 600 N/mm
    "beam.simply-supported-center-load.v1": 48,  # k = 48EI/L³ = 9600 N/mm
    "beam.fixed-fixed-center-load.v1": 192,  # k = 192EI/L³ = 38400 N/mm
    "beam.fixed-guided-end-load.v1": 12,  # k = 12EI/L³ = 2400 N/mm
}


@pytest.mark.parametrize("formula_id", list(BEAM_STIFFNESS))
def test_beam_stiffness_without_load(formula_id):
    out = exact(formula_id, length="1 m", elasticModulus="200 GPa", secondMoment="1e6 mm^4")
    assert close(out["stiffnessAtLoad"], BEAM_STIFFNESS[formula_id] * 2e5)
    assert absent(out, "maximumShear", "maximumBendingMoment", "maximumDeflection")
    # Neither the load nor the stiffness data: say what to give.
    assert "elasticModulus" in error(formula_id, length="1 m")


@pytest.mark.parametrize("formula_id", list(BEAM_STIFFNESS))
def test_beam_with_load_unchanged(formula_id):
    # P = 1 kN: the deflection is P/k, and the stiffness is the same as without the load.
    out = exact(
        formula_id, load="1 kN", length="1 m", elasticModulus="200 GPa", secondMoment="1e6 mm^4"
    )
    k = BEAM_STIFFNESS[formula_id] * 2e5
    assert close(out["stiffnessAtLoad"], k)
    assert close(out["maximumDeflection"], 1000 / k)


def test_shaft_torsional_stiffness_without_torque():
    # Ø20 mm, 1 m, G = 79 GPa: J = π·20⁴/32 = 15708 mm⁴, k = G·J/L = 1240.93 N·m/rad.
    out = exact("shaft.angle-of-twist.v1", length="1 m", shearModulus="79 GPa", diameter="20 mm")
    k = 79e9 * math.pi * 0.02**4 / 32
    assert close(out["torsionalStiffness"], k)
    assert absent(out, "twistAngle")


def test_shaft_twist_with_torque():
    # T = 10 N·m: θ = 10/1240.93 = 8.0585e-3 rad (0.4617°).
    out = exact(
        "shaft.angle-of-twist.v1",
        torque="10 N*m",
        length="1 m",
        shearModulus="79 GPa",
        diameter="20 mm",
    )
    k = 79e9 * math.pi * 0.02**4 / 32
    assert close(out["twistAngle"], 10 / k)
    assert close(out["torsionalStiffness"], k)


TORSION_SPRING = {
    "wireDiameter": "2 mm",
    "meanCoilDiameter": "20 mm",
    "bodyTurns": "5",
    "elasticModulus": "200 GPa",
}


def test_torsion_spring_rate_without_moment():
    # d = 2, D = 20 mm, Nb = 5, E = 200 GPa: C = 10, Ki = 389/360 = 1.08056,
    # k' = d⁴E/(10.8·D·Na) = 3.2/1.08 = 2.96296 N·m per turn, k = k'/2π = 0.47157 N·m/rad.
    out = exact("spring.torsion-design.v1", **TORSION_SPRING)
    assert close(out["stressCorrectionFactor"], 389 / 360)
    assert close(out["torquePerTurn"], 3.2 / 1.08)
    assert close(out["torsionalStiffness"], 3.2 / 1.08 / (2 * math.pi))
    assert absent(out, "bendingStress", "angularDeflection", "loadedMeanDiameter", "pinClearance")


def test_torsion_spring_with_moment():
    # M = 0.5 N·m: σ = Ki·32M/(πd³) = 1.08056·16/(π·8e-9) = 687.9 MPa, θ = M/k = 1.0603 rad.
    out = exact("spring.torsion-design.v1", moment="0.5 N*m", **TORSION_SPRING)
    assert close(out["bendingStress"], 389 / 360 * 32 * 0.5 / (math.pi * 0.002**3))
    assert close(out["angularDeflection"], 0.5 / (3.2 / 1.08 / (2 * math.pi)))
    assert close(out["torquePerTurn"], 3.2 / 1.08)


EXTENSION_SPRING = {
    "wireDiameter": "2 mm",
    "meanCoilDiameter": "16 mm",
    "bodyCoils": "20",
    "shearModulus": "79 GPa",
    "elasticModulus": "200 GPa",
}
# Na = 20 + 79/200 = 20.395, k = d⁴G/(8D³Na) = 1.264/(8·4.096e-3·20.395) = 1891.36 N/m.
EXT_RATE = 0.002**4 * 79e9 / (8 * 0.016**3 * (20 + 79 / 200))


def test_extension_spring_rate_without_loads():
    # L0 = (2C − 1 + Nb)·d = (15 + 20)·2 = 70 mm; no loads, so no stresses or deflection.
    out = exact("spring.extension-design.v1", **EXTENSION_SPRING)
    assert close(out["springRate"], EXT_RATE)
    assert close(out["freeLength"], 0.070)
    assert absent(out, "initialStress", "bodyStress", "deflection", "loadedLength")
    # Maximum force without the initial tension: the body stress, but no deflection.
    loaded = exact("spring.extension-design.v1", maximumForce="50 N", **EXTENSION_SPRING)
    kb = 34 / 29
    assert close(loaded["bodyStress"], kb * 8 * 50 * 0.016 / (math.pi * 0.002**3))
    assert absent(loaded, "initialStress", "deflection", "loadedLength")


def test_extension_spring_with_loads():
    # Fi = 10 N, F = 50 N: y = 40/1891.36 = 21.149 mm, τi = 8·10·16/(π·2³) = 50.93 MPa,
    # τ = KB·8FD/(πd³) with KB = 34/29: 298.6 MPa.
    out = exact(
        "spring.extension-design.v1",
        initialTension="10 N",
        maximumForce="50 N",
        **EXTENSION_SPRING,
    )
    assert close(out["deflection"], 40 / EXT_RATE)
    assert close(out["loadedLength"], 0.070 + 40 / EXT_RATE)
    assert close(out["initialStress"], 8 * 10 * 0.016 / (math.pi * 0.002**3))
    assert close(out["bodyStress"], 34 / 29 * 8 * 50 * 0.016 / (math.pi * 0.002**3))


FATIGUE_SPRING = {
    "wireDiameter": "3 mm",
    "meanCoilDiameter": "20 mm",
    "maximumForce": "200 N",
    "minimumForce": "50 N",
    "surface": "unpeened",
    "criterion": "goodman",
}
# C = 20/3, KB = (4C + 2)/(4C − 3) = 86/71; per newton τ = KB·8D/(πd³).
FATIGUE_UNIT = 86 / 71 * 8 * 0.020 / (math.pi * 0.003**3)


def test_spring_fatigue_stresses_without_strength():
    # Fa = 75 N, Fm = 125 N: τa = 171.36 MPa, τm = 285.60 MPa, τmax = 456.96 MPa.
    out = exact("spring.compression-fatigue.v1", **FATIGUE_SPRING)
    assert close(out["alternatingStress"], 75 * FATIGUE_UNIT)
    assert close(out["meanStress"], 125 * FATIGUE_UNIT)
    assert close(out["maximumStress"], 200 * FATIGUE_UNIT)
    assert absent(out, "torsionalUltimateStrength", "alternatingStrength", "fatigueSafetyFactor")


def test_spring_fatigue_with_strength():
    # Sut = 1700 MPa: Ssu = 1139 MPa; Zimmerli unpeened 35/55 kpsi = 241.32/379.21 MPa;
    # Goodman Sse = 241.32/(1 − 379.21/1139) = 361.76 MPa, r = 0.6,
    # Ssa = r·Sse·Ssu/(r·Ssu + Sse) = 236.6 MPa, nf = Ssa/τa = 1.381.
    out = exact("spring.compression-fatigue.v1", tensileStrength="1700 MPa", **FATIGUE_SPRING)
    psi = 6894.757293168361
    ssu = 0.67 * 1700e6
    sse = 35e3 * psi / (1 - 55e3 * psi / ssu)
    ssa = 0.6 * sse * ssu / (0.6 * ssu + sse)
    assert close(out["alternatingStress"], 75 * FATIGUE_UNIT)
    assert close(out["torsionalUltimateStrength"], ssu)
    assert close(out["fatigueSafetyFactor"], ssa / (75 * FATIGUE_UNIT))


SQUARE_SCREW = {"majorDiameter": "32 mm", "pitch": "4 mm", "threadFriction": "0.08"}


def test_power_screw_efficiency_without_load():
    # d = 32, p = 4 mm square thread, f = 0.08: dm = 30 mm, l = 4 mm,
    # e = l(π·dm − f·l)/(π·dm·(l + π·f·dm)) = 4·93.928/(94.248·11.540) = 0.34545;
    # self-locking because f = 0.08 > tan λ = 4/(π·30) = 0.0424.
    out = exact("screw.power-screw-torque.v1", **SQUARE_SCREW)
    dm, lead, f = 0.030, 0.004, 0.08
    efficiency = lead * (math.pi * dm - f * lead) / (math.pi * dm * (lead + math.pi * f * dm))
    assert close(out["meanDiameter"], dm)
    assert close(out["efficiency"], efficiency)
    assert absent(out, "raisingTorque", "loweringTorque", "collarTorque")
    assert texts("screw.power-screw-torque.v1", **SQUARE_SCREW)["selfLocking"] == "yes"


def test_power_screw_torque_with_load():
    # F = 10 kN: T_R = F·dm/2·(l + π·f·dm)/(π·dm − f·l) = 10000·0.015·11.540/93.928 = 18.43 N·m.
    out = exact("screw.power-screw-torque.v1", axialLoad="10 kN", **SQUARE_SCREW)
    dm, lead, f = 0.030, 0.004, 0.08
    raising = 10000 * dm / 2 * (lead + math.pi * f * dm) / (math.pi * dm - f * lead)
    assert close(out["raisingTorque"], raising)
    assert close(out["efficiency"], 10000 * lead / (2 * math.pi * raising))


def test_lewis_allowable_force_without_load():
    # b = 20, m = 2 mm, z = 20 (Y = 0.322), Kv = 1, σa = 100 MPa:
    # Wt,allow = 100e6·0.020·0.002·0.322 = 1288 N.
    out = exact(
        "gear.lewis-bending-stress.v1",
        faceWidth="20 mm",
        module="2 mm",
        teeth="20",
        allowableStress="100 MPa",
    )
    assert close(out["allowableTangentialForce"], 1288)
    assert close(out["lewisFormFactor"], 0.322)
    assert absent(out, "bendingStress", "safetyFactor")
    # Neither the load nor an allowable stress: say what to give.
    message = error("gear.lewis-bending-stress.v1", faceWidth="20 mm", module="2 mm", teeth="20")
    assert "tangentialForce" in message


def test_lewis_stress_with_load():
    # Wt = 500 N: σ = 500/(0.020·0.002·0.322) = 38.82 MPa, n = 100/38.82 = 2.576.
    out = exact(
        "gear.lewis-bending-stress.v1",
        tangentialForce="500 N",
        faceWidth="20 mm",
        module="2 mm",
        teeth="20",
        allowableStress="100 MPa",
    )
    stress = 500 / (0.020 * 0.002 * 0.322)
    assert close(out["bendingStress"], stress)
    assert close(out["safetyFactor"], 100e6 / stress)
    assert close(out["allowableTangentialForce"], 1288)


WORM = {
    "axialModule": "4 mm",
    "wormStarts": "2",
    "wheelTeeth": "40",
    "wormPitchDiameter": "40 mm",
    "wormSpeed": "1440 rpm",
}


def test_worm_geometry_without_friction():
    # mx = 4 mm, 2 starts, d1 = 40 mm: L = 2π·4 = 25.133 mm, tan γ = 25.133/(π·40) = 0.2,
    # d2 = 160 mm, a = 100 mm, i = 20, μ limit = cos 20°·0.2 = 0.18794,
    # Vs = ω·d1/(2 cos γ) = 150.80·0.02/0.98058 = 3.0757 m/s (to read μ from a chart).
    out = exact("gear.worm-geometry-efficiency.v1", **WORM)
    gamma = math.atan(0.2)
    assert close(out["leadAngle"], gamma)
    assert close(out["centreDistance"], 0.100)
    assert close(out["selfLockingFrictionLimit"], math.cos(math.radians(20)) * 0.2)
    assert close(out["slidingVelocity"], 1440 * RPM * 0.02 / math.cos(gamma))
    assert absent(out, "efficiency")
    assert "selfLocking" not in texts("gear.worm-geometry-efficiency.v1", **WORM)


def test_worm_efficiency_with_friction():
    # μ = 0.05: η = (cos 20° − 0.05·0.2)/(cos 20° + 0.05/0.2) = 0.92969/1.18969 = 0.78146.
    out = exact("gear.worm-geometry-efficiency.v1", frictionCoefficient="0.05", **WORM)
    cos_a = math.cos(math.radians(20))
    assert close(out["efficiency"], (cos_a - 0.05 * 0.2) / (cos_a + 0.05 / 0.2))
    assert close(out["centreDistance"], 0.100)
    result = texts("gear.worm-geometry-efficiency.v1", frictionCoefficient="0.05", **WORM)
    assert result["selfLocking"] == "no"


def test_pulse_timing_without_force():
    # fn = 20 Hz, T = 0.12 s: fn·T = 2.4 periods; the next whole number is 3, so 0.15 s.
    out = exact(
        "vibration.residual-after-pulse.v1", naturalFrequency="20 Hz", pulseDuration="0.12 s"
    )
    assert close(out["periodsInPulse"], 2.4)
    assert close(out["nextQuietDuration"], 0.15)
    assert absent(out, "residualAmplitude", "staticDeflection")


def test_pulse_amplitude_with_force():
    # F = 100 N, k = 1e6 N/m: F/k = 0.1 mm, X = 2·0.1·|sin(2.4π)| = 0.19021 mm.
    out = exact(
        "vibration.residual-after-pulse.v1",
        force="100 N",
        stiffness="1e6 N/m",
        naturalFrequency="20 Hz",
        pulseDuration="0.12 s",
    )
    assert close(out["staticDeflection"], 1e-4)
    assert close(out["residualAmplitude"], 2e-4 * abs(math.sin(2.4 * math.pi)))
    assert close(out["nextQuietDuration"], 0.15)


ENVELOPE = {"operatingSpeed": "4000 rpm", "ratedSpeed": "3000 rpm", "maximumSpeed": "5000 rpm"}


def test_torque_envelope_one_torque():
    # 4000 rpm above a 3000 rpm rated speed: factor 3000/4000 = 0.75.
    # Rated 1.27 N·m alone: 0.9525 N·m continuous, no peak. Peak 3.8 N·m alone: 2.85 N·m.
    rated = exact("servo.estimated-torque-envelope.v2", ratedTorque="1.27 N*m", **ENVELOPE)
    assert close(rated["continuousAvailableTorque"], 0.9525)
    assert absent(rated, "peakAvailableTorque")
    peak = exact("servo.estimated-torque-envelope.v2", peakTorque="3.8 N*m", **ENVELOPE)
    assert close(peak["peakAvailableTorque"], 2.85)
    assert absent(peak, "continuousAvailableTorque")
    assert "ratedTorque" in error("servo.estimated-torque-envelope.v2", **ENVELOPE)


def test_torque_envelope_both_torques():
    out = exact(
        "servo.estimated-torque-envelope.v2",
        ratedTorque="1.27 N*m",
        peakTorque="3.8 N*m",
        **ENVELOPE,
    )
    assert close(out["continuousAvailableTorque"], 0.9525)
    assert close(out["peakAvailableTorque"], 2.85)
    assert close(out["speedFactor"], 0.75)


def test_regeneration_released_energy_to_standstill():
    # J = 0.001 kg·m² from 3000 rpm (314.16 rad/s) to a stop: E = 0.5·0.001·314.16² = 49.348 J.
    # No recovery efficiency, so no regenerative energy.
    out = exact(
        "servo.regeneration-energy.v2", totalInertia="0.001 kg*m^2", initialAngularSpeed="3000 rpm"
    )
    energy = 0.5 * 0.001 * (3000 * RPM) ** 2
    assert close(out["rotationalEnergyReleased"], energy)
    assert close(out["mechanicalEnergyReleased"], energy)
    assert absent(out, "regenerativeEnergy")


def test_regeneration_with_efficiency():
    # η = 0.8, final speed 0 given: 0.8·49.348 = 39.478 J.
    out = exact(
        "servo.regeneration-energy.v2",
        totalInertia="0.001 kg*m^2",
        initialAngularSpeed="3000 rpm",
        finalAngularSpeed="0 rpm",
        recoveryEfficiency="0.8",
    )
    assert close(out["regenerativeEnergy"], 0.8 * 0.5 * 0.001 * (3000 * RPM) ** 2)


def test_chain_pull_without_rating():
    # 5 kW at 2 m/s: W = 2500 N; Ks = 1.3 gives Wd = 3250 N.
    out = exact(
        "chain.working-load-safety.v1",
        transmittedPower="5 kW",
        chainSpeed="2 m/s",
        serviceFactor="1.3",
    )
    assert close(out["chainPull"], 2500)
    assert close(out["designChainPull"], 3250)
    assert absent(out, "safetyFactor")


def test_chain_safety_with_rating():
    # Rated 30 kN: n = 30000/3250 = 9.2308.
    out = exact(
        "chain.working-load-safety.v1",
        transmittedPower="5 kW",
        chainSpeed="2 m/s",
        serviceFactor="1.3",
        ratedLoad="30 kN",
    )
    assert close(out["designChainPull"], 3250)
    assert close(out["safetyFactor"], 30000 / 3250)


PIN = {
    "load": "10 kN",
    "pinDiameter": "10 mm",
    "shearPlanes": "double",
    "bearingThickness": "12 mm",
}


def test_pin_stresses_without_strength():
    # Ø10 mm in double shear: A = 2·π·10²/4 = 157.08 mm², τ = 10000/157.08 = 63.66 MPa;
    # bearing on 12 mm: σb = 10000/(10·12) = 83.33 MPa. No safety factors.
    out = exact("key.pin-shear-bearing.v1", **PIN)
    assert close(out["pinShearStress"], 10000 / (2 * math.pi * 0.01**2 / 4))
    assert close(out["bearingStress"], 10000 / (0.01 * 0.012))
    assert absent(out, "shearSafetyFactor", "bearingSafetyFactor", "governingSafetyFactor")


def test_pin_safety_with_strength():
    # Sy = 300 MPa: ns = 0.577·300/63.66 = 2.719, nb = 300/83.33 = 3.6, governing 2.719.
    out = exact("key.pin-shear-bearing.v1", pinYieldStrength="300 MPa", **PIN)
    shear = 10000 / (2 * math.pi * 0.01**2 / 4)
    assert close(out["shearSafetyFactor"], 0.577 * 300e6 / shear)
    assert close(out["bearingSafetyFactor"], 3.6)
    assert close(out["governingSafetyFactor"], 0.577 * 300e6 / shear)


FLYWHEEL = {"requiredInertia": "2 kg*m^2", "outerDiameter": "500 mm", "allowableStress": "50 MPa"}
# Solid steel disc, ro = 0.25 m: σt,max/ω² = ρ(3 + ν)ro²/8 = 7850·3.3·0.0625/8 = 202.38 Pa·s².
FLYWHEEL_STRESS_PER_W2 = 7850 * 3.3 * 0.25**2 / 8


def test_flywheel_size_without_speed():
    # t = 2I/(πρ·ro⁴) = 4/(π·7850·0.0039063) = 41.52 mm, m = πρ·ro²·t = 64.0 kg,
    # and σa = 50 MPa is reached at ω = √(50e6/202.38) = 497.05 rad/s.
    out = exact("flywheel.disc-dimensions.v1", **FLYWHEEL)
    thickness = 2 * 2 / (math.pi * 7850 * 0.25**4)
    assert close(out["thickness"], thickness)
    assert close(out["mass"], math.pi * 7850 * 0.25**2 * thickness)
    assert close(out["speedAtAllowableStress"], math.sqrt(50e6 / FLYWHEEL_STRESS_PER_W2))
    assert absent(out, "rimSpeed", "maximumTangentialStress", "stressSafetyFactor")


def test_flywheel_stress_with_speed():
    # 3000 rpm: σ = 202.38·314.16² = 19.97 MPa, n = 50/19.97 = 2.503; the speed at the
    # allowable stress is the same 497.05 rad/s.
    out = exact("flywheel.disc-dimensions.v1", maximumSpeed="3000 rpm", **FLYWHEEL)
    stress = FLYWHEEL_STRESS_PER_W2 * (3000 * RPM) ** 2
    assert close(out["maximumTangentialStress"], stress)
    assert close(out["stressSafetyFactor"], 50e6 / stress)
    assert close(out["speedAtAllowableStress"], math.sqrt(50e6 / FLYWHEEL_STRESS_PER_W2))


BAND = {
    "brakingTorque": "300 N*m",
    "drumDiameter": "400 mm",
    "wrapAngle": "270 deg",
    "frictionCoefficient": "0.25",
    "arrangement": "differential",
    "slackEndArm": "150 mm",
    "tightEndArm": "30 mm",
}
# e^(fθ) = e^(0.25·3π/2) = 3.2482, T1 = 2Tb/(D(1 − e^(−fθ))) = 2167.2 N, T2 = T1 − 1500 = 667.2 N.
BAND_RATIO = math.exp(0.25 * 1.5 * math.pi)
BAND_T1 = 2 * 300 / (0.4 * (1 - 1 / BAND_RATIO))


def test_band_brake_self_locking_without_lever():
    # a/b = 5 > e^(fθ) = 3.248, so T2·a − T1·b = 100.08 − 65.02 > 0: not self-locking.
    out = exact("brake.band-lever-force.v1", **BAND)
    assert close(out["tightSideTension"], BAND_T1)
    assert close(out["armRatio"], 5)
    assert absent(out, "leverForce")
    assert texts("brake.band-lever-force.v1", **BAND)["selfLocking"] == "no"


def test_band_brake_lever_force_with_lever():
    # l = 500 mm: P = (667.2·0.150 − 2167.2·0.030)/0.5 = 70.13 N.
    out = exact("brake.band-lever-force.v1", leverLength="500 mm", **BAND)
    slack = BAND_T1 - 1500
    assert close(out["leverForce"], (slack * 0.150 - BAND_T1 * 0.030) / 0.5)
