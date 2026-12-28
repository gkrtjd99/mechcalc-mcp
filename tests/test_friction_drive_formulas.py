"""Reference cases for the clutch, brake, flywheel and plain-bearing formulas. Each expected value
is worked by hand from the closed-form equation, or quoted from a published example where the test
name says so, and checked through the MCP ``calculate`` tool so unit parsing is covered too."""

from __future__ import annotations

import math

import pytest

from mechcalc import mcp_server


def exact(formula_id: str, **inputs: str) -> dict[str, object]:
    """Canonical quantity outputs, plus text outputs (such as selfLocking) as shown."""
    result = mcp_server.calculate(formula_id, inputs)
    assert "exact" in result, result
    values: dict[str, object] = {name: v["value"] for name, v in result["exact"].items()}
    for name, shown_value in result["results"].items():
        values.setdefault(name, shown_value)
    return values


def close(actual: object, expected: float, rel: float = 1e-9) -> bool:
    return math.isclose(float(actual), expected, rel_tol=rel)  # type: ignore[arg-type]


RPM = 2 * math.pi / 60

# --- clutches ----------------------------------------------------------------------------


def test_disc_clutch_nptel_example_1() -> None:
    # NPTEL IIT Madras, Machine Design II 3_6, Worked out Example 1: 550 N·m automotive plate
    # clutch, f = 0.25, pa = 0.5 MPa, D = 250 mm; the source picks ri = 87 mm and gets
    # Fa = 10390.28 N (2π·0.5·87·38 is 10386.1 N; the source's last digits slip by 0.04 %),
    # each of the two faces carrying 275 N·m.
    out = exact(
        "clutch.disc-torque-capacity.v1",
        outerDiameter="250 mm",
        innerDiameter="174 mm",
        frictionCoefficient="0.25",
        maximumPressure="0.5 MPa",
        frictionFaces="2",
    )
    assert close(out["actuatingForce"], 10390.28, 1e-3)
    assert close(out["actuatingForce"], 2 * math.pi * 0.5e6 * 0.087 * 0.038)
    assert close(out["torquePerFace"], 275, 2e-3)  # ri rounded from 87.08 to 87 mm
    assert close(out["torqueCapacity"], 550, 2e-3)
    assert close(out["frictionRadius"], (0.250 + 0.174) / 4)


def test_disc_clutch_nptel_example_2() -> None:
    # Same source, Worked out Example 2: wet multi-disc clutch, 85 N·m, do = 100 mm,
    # di = 58 mm, f = 0.06, pmax = 1400 kPa: N = 6.69 faces needed, use 8, clamp F = 4483 N.
    out = exact(
        "clutch.disc-torque-capacity.v1",
        outerDiameter="100 mm",
        innerDiameter="58 mm",
        frictionCoefficient="0.06",
        maximumPressure="1.4 MPa",
        frictionFaces="8",
        requiredTorque="85 N·m",
    )
    assert close(out["frictionFacesNeeded"], 6.69, 1e-3)
    assert close(out["requiredActuatingForce"], 4483, 1e-3)
    assert close(out["torqueSafetyFactor"], 8 / 6.69, 2e-3)


def test_disc_clutch_uniform_pressure() -> None:
    out = exact(
        "clutch.disc-torque-capacity.v1",
        outerDiameter="200 mm",
        innerDiameter="100 mm",
        frictionCoefficient="0.3",
        maximumPressure="1 MPa",
        frictionFaces="1",
        pressureModel="uniform-pressure",
    )
    force = math.pi * 1e6 * (0.2**2 - 0.1**2) / 4
    radius = (0.2**3 - 0.1**3) / (3 * (0.2**2 - 0.1**2))
    assert close(out["actuatingForce"], force)
    assert close(out["torqueCapacity"], 0.3 * force * radius)
    wear = exact(
        "clutch.disc-torque-capacity.v1",
        outerDiameter="200 mm",
        innerDiameter="100 mm",
        frictionCoefficient="0.3",
        maximumPressure="1 MPa",
        frictionFaces="1",
    )
    assert wear["torqueCapacity"] < out["torqueCapacity"]  # type: ignore[operator]


def test_cone_clutch_hand_worked() -> None:
    alpha = math.radians(12)
    common = {
        "outerDiameter": "330 mm",
        "innerDiameter": "300 mm",
        "coneHalfAngle": "12 deg",
        "frictionCoefficient": "0.26",
        "maximumPressure": "0.07 MPa",
    }
    wear = exact("clutch.cone-torque-capacity.v1", **common, requiredTorque="100 N·m")
    force = math.pi * 0.07e6 * 0.3 * (0.33 - 0.3) / 2
    torque = math.pi * 0.26 * 0.07e6 * 0.3 * (0.33**2 - 0.3**2) / (8 * math.sin(alpha))
    assert close(wear["actuatingForce"], force)
    assert close(wear["torqueCapacity"], torque)
    # Eq. 16-46: T = F·f·(D + d)/(4·sin α)
    assert close(wear["torqueCapacity"], force * 0.26 * (0.33 + 0.3) / (4 * math.sin(alpha)))
    assert close(wear["coneFaceWidth"], 0.015 / math.sin(alpha))
    assert close(wear["requiredActuatingForce"], 100 * force / torque)
    pressure = exact("clutch.cone-torque-capacity.v1", **common, pressureModel="uniform-pressure")
    assert close(
        pressure["torqueCapacity"],
        math.pi * 0.26 * 0.07e6 * (0.33**3 - 0.3**3) / (12 * math.sin(alpha)),
    )


# --- band brakes -------------------------------------------------------------------------

Q2 = {
    "brakingTorque": "1000 N·m",
    "drumDiameter": "500 mm",
    "wrapAngle": "240 deg",
    "frictionCoefficient": "0.3",
}


def test_band_brake_nptel_q2() -> None:
    # NPTEL IIT Kharagpur, Module 12 Lesson 2, Q.2: 1000 N·m, D = 500 mm, wrap 2/3 of a turn,
    # f = 0.3, lining 0.2 MPa, band 70 MPa: T1 = 5587 N, T2 = 1587 N, b ≈ 0.112 m (0.1117 m),
    # t = 0.0007145 m. The source rounds e^(−fθ); its T1 is 0.08 % low.
    out = exact(
        "brake.band-brake.v1",
        **Q2,
        allowableLiningPressure="0.2 MPa",
        allowableBandStress="70 MPa",
    )
    assert close(out["tightSideTension"], 5587, 2e-3)
    assert close(out["slackSideTension"], 1587, 4e-3)
    assert close(out["tensionRatio"], math.exp(0.3 * 4 * math.pi / 3))
    assert close(out["minimumBandWidth"], 0.1117, 2e-3)
    assert close(out["minimumBandThickness"], 0.0007145, 1e-3)
    assert close(out["tightSideTension"] - out["slackSideTension"], 1000 / 0.25)  # type: ignore[operator]


def test_band_lever_force_arrangements() -> None:
    ratio = math.exp(0.3 * 4 * math.pi / 3)
    t1 = 1000 / (0.25 * (1 - 1 / ratio))
    t2 = t1 / ratio
    simple = exact(
        "brake.band-lever-force.v1",
        **Q2,
        arrangement="simple-slack-end-on-lever",
        leverLength="1 m",
        slackEndArm="100 mm",
    )
    assert close(simple["leverForce"], t2 * 0.1)
    assert simple["selfLocking"] == "no"
    tight = exact(
        "brake.band-lever-force.v1",
        **Q2,
        arrangement="simple-tight-end-on-lever",
        leverLength="1 m",
        tightEndArm="100 mm",
    )
    assert close(tight["leverForce"], t1 * 0.1)
    differential = exact(
        "brake.band-lever-force.v1",
        **Q2,
        arrangement="differential",
        leverLength="500 mm",
        slackEndArm="100 mm",
        tightEndArm="20 mm",
    )
    assert close(differential["leverForce"], (t2 * 0.1 - t1 * 0.02) / 0.5)
    assert differential["selfLocking"] == "no"
    # a/b = 2.5 < e^(fθ) = 3.51: the tight end's pull alone applies the brake.
    locking = exact(
        "brake.band-lever-force.v1",
        **Q2,
        arrangement="differential",
        leverLength="500 mm",
        slackEndArm="50 mm",
        tightEndArm="20 mm",
    )
    assert locking["leverForce"] < 0  # type: ignore[operator]
    assert locking["selfLocking"] == "yes"


# --- block brake -------------------------------------------------------------------------


def test_short_shoe_hand_worked() -> None:
    common = {
        "brakingTorque": "30 N·m",
        "drumDiameter": "300 mm",
        "frictionCoefficient": "0.4",
        "contactAngle": "90 deg",
        "shoeWidth": "6 mm",
        "leverLength": "500 mm",
    }
    out = exact(
        "brake.short-shoe.v1",
        **common,
        normalForceArm="250 mm",
        frictionForceArm="50 mm",
        frictionAction="de-energising",
    )
    mu_eq = 4 * 0.4 * math.sin(math.pi / 4) / (math.pi / 2 + 1)
    # NPTEL IIT Kharagpur Module 12 Lesson 2, Q.1 quotes μ' = 0.44 for the same μ and angle.
    assert close(out["equivalentFrictionCoefficient"], 0.44, 1e-3)
    normal = 200 / mu_eq
    assert close(out["normalForce"], normal)
    assert close(out["leverForce"], normal * (0.25 + mu_eq * 0.05) / 0.5)
    assert close(out["peakLiningPressure"], normal / (0.15 * 0.006 * (math.pi / 4 + 0.5)))
    assert out["selfLocking"] == "no"
    energising = exact(
        "brake.short-shoe.v1",
        **common,
        normalForceArm="250 mm",
        frictionForceArm="50 mm",
        frictionAction="self-energising",
    )
    assert close(energising["leverForce"], normal * (0.25 - mu_eq * 0.05) / 0.5)
    locking = exact(
        "brake.short-shoe.v1",
        **common,
        normalForceArm="20 mm",
        frictionForceArm="100 mm",
        frictionAction="self-energising",
    )
    assert locking["selfLocking"] == "yes"


# --- energy and temperature ---------------------------------------------------------------

LBF_IN_S2 = 4.4482216152605 * 0.0254  # kg·m² per lbf·in·s²
LBM = 0.45359237
BTU = 1055.05585262
BTU_PER_LBM_F = 4186.8


def test_slip_energy_shigley_example_16_5() -> None:
    # Shigley Example 16-5: I = 289 lbf·in·s² stopped from 250 rev/min, steel disc 1.99 lbm,
    # Cp = 0.108 Btu/(lbm·°F): E = 10.6 Btu and ΔT = 49.3 °F.
    out = exact(
        "brake.slip-energy-temperature-rise.v1",
        operation="brake",
        inertia=f"{289 * LBF_IN_S2} kg·m²",
        initialSpeed="250 rpm",
        heatedMass=f"{1.99 * LBM} kg",
        specificHeat=f"{0.108 * BTU_PER_LBM_F} J/(kg·K)",
    )
    assert close(out["dissipatedEnergy"], 10.6 * BTU, 2e-3)
    assert close(out["temperatureRise"], 49.3 / 1.8, 2e-3)


def test_clutch_engagement_energy_and_slip_time() -> None:
    out = exact(
        "brake.slip-energy-temperature-rise.v1",
        operation="clutch",
        inertia="0.5 kg·m²",
        initialSpeed="1000 rpm",
        secondInertia="1.5 kg·m²",
        heatedMass="2 kg",
        slipTorque="20 N·m",
    )
    reduced = 0.5 * 1.5 / 2.0
    w = 1000 * RPM
    assert close(out["dissipatedEnergy"], reduced * w**2 / 2)
    assert close(out["temperatureRise"], reduced * w**2 / 2 / (2 * 500))
    assert close(out["slipTime"], reduced * w / 20)
    assert close(out["averageSlipPower"], 20 * w / 2)
    brake = exact(
        "brake.slip-energy-temperature-rise.v1",
        operation="brake",
        inertia="0.5 kg·m²",
        initialSpeed="1000 rpm",
        finalSpeed="500 rpm",
        heatedMass="2 kg",
        slipTorque="20 N·m",
    )
    assert close(brake["dissipatedEnergy"], 0.5 * (w**2 - (w / 2) ** 2) / 2)
    assert close(brake["slipTime"], 0.5 * (w / 2) / 20)


# --- flywheels ---------------------------------------------------------------------------


def test_flywheel_inertia_nptel_example() -> None:
    # NPTEL IIT Madras, Machine Design II 3_7, Worked out Example 1: Ek = 538.125 N·m at
    # 960 rpm with Cf = 0.02 needs I = 2.6622 kg·m².
    out = exact(
        "flywheel.required-inertia.v1",
        energyFluctuation="538.125 J",
        meanSpeed="960 rpm",
        speedFluctuationCoefficient="0.02",
    )
    assert close(out["requiredInertia"], 2.6622, 1e-4)
    assert close(out["maximumSpeed"], 960 * RPM * 1.01)
    assert close(out["minimumSpeed"], 960 * RPM * 0.99)
    # Shigley Eq. 16-61: the kinetic-energy swing between the speed limits equals ΔE.
    swing = out["requiredInertia"] * (out["maximumSpeed"] ** 2 - out["minimumSpeed"] ** 2) / 2  # type: ignore[operator]
    assert close(swing, 538.125)


def test_flywheel_disc_dimensions() -> None:
    # Thickness from the same NPTEL example: ro = 0.3 m, ri/ro = 0.8, γ/g = 78500/9.81 kg/m³
    # gives t = 0.0445 m in the source (its coefficient 59.805 is rounded; exact is 60.11).
    rho = 78500 / 9.81
    out = exact(
        "flywheel.disc-dimensions.v1",
        requiredInertia="2.6622 kg·m²",
        outerDiameter="600 mm",
        innerDiameter="480 mm",
        density=f"{rho} kg/m³",
        maximumSpeed="960 rpm",
        allowableStress="150 MPa",
    )
    t = 2 * 2.6622 / (math.pi * rho * (0.3**4 - 0.24**4))
    assert close(out["thickness"], t)
    assert close(out["thickness"], 0.0445, 1e-2)
    w = 960 * RPM
    stress = rho * w**2 / 4 * (3.3 * 0.3**2 + 0.7 * 0.24**2)
    assert close(out["maximumTangentialStress"], stress)
    assert close(out["mass"], math.pi * rho * (0.3**2 - 0.24**2) * t)
    assert close(out["rimSpeed"], w * 0.3)
    assert close(out["stressSafetyFactor"], 150e6 / stress)
    assert close(out["speedAtAllowableStress"], w * math.sqrt(150e6 / stress))
    solid = exact(
        "flywheel.disc-dimensions.v1",
        requiredInertia="2.6622 kg·m²",
        outerDiameter="600 mm",
        maximumSpeed="960 rpm",
    )
    assert close(solid["maximumTangentialStress"], 7850 * w**2 * 3.3 * 0.09 / 8)
    # A thin ring tends to ρ·v².
    ring = exact(
        "flywheel.disc-dimensions.v1",
        requiredInertia="1 kg·m²",
        outerDiameter="1000 mm",
        innerDiameter="999.9 mm",
        maximumSpeed="600 rpm",
    )
    assert close(ring["maximumTangentialStress"], 7850 * (600 * RPM * 0.5) ** 2, 1e-3)


# --- plain bearings ----------------------------------------------------------------------


def test_petroff_hand_worked() -> None:
    out = exact(
        "plain-bearing.petroff-friction.v1",
        journalDiameter="50 mm",
        bearingLength="50 mm",
        radialClearance="25 µm",
        dynamicViscosity="30 mPa·s",
        rotationalSpeed="1800 rpm",
        radialLoad="2000 N",
    )
    r, length, c, mu, n, load = 0.025, 0.05, 25e-6, 0.03, 30.0, 2000.0
    torque = 4 * math.pi**2 * r**3 * length * mu * n / c
    unit = load / (2 * r * length)
    assert close(out["frictionTorque"], torque)
    assert close(out["unitLoad"], unit)
    assert close(out["frictionCoefficient"], 2 * math.pi**2 * mu * n / unit * r / c)
    assert close(out["sommerfeldNumber"], (r / c) ** 2 * mu * n / unit)
    assert close(out["powerLoss"], torque * 1800 * RPM)
    assert close(out["clearanceRatio"], 1000)


def test_pv_check_oiles_examples() -> None:
    # Oiles catalogue pp. 347-348: bore 20 mm, length 10 mm, 1000 N gives P = 5 N/mm²;
    # 2 s⁻¹ rotation gives V = 0.126 m/s and PV = 0.63; 3 s⁻¹ oscillation through 180° gives
    # V = 0.094 m/s and PV = 0.47; 3 s⁻¹ reciprocation over 20 mm gives V = 0.06 m/s, PV = 0.3.
    base = {"radialLoad": "1000 N", "boreDiameter": "20 mm", "bearingLength": "10 mm"}
    rotation = exact(
        "plain-bearing.pv-check.v1",
        motion="rotation",
        **base,
        rotationalSpeed="120 rpm",
        allowablePressure="25 MPa",
        allowableSpeed="0.5 m/s",
        allowablePVMPaMetrePerSecond="1.65",
    )
    assert close(rotation["contactPressure"], 5e6)
    assert close(rotation["slidingSpeed"], 0.126, 3e-3)
    assert close(rotation["pvValueMPaMetrePerSecond"], 0.63, 3e-3)
    assert close(rotation["pressureUtilisation"], 0.2)
    assert close(rotation["speedUtilisation"], math.pi * 0.02 * 2 / 0.5)
    assert close(rotation["pvUtilisation"], 5 * math.pi * 0.02 * 2 / 1.65)
    oscillation = exact(
        "plain-bearing.pv-check.v1",
        motion="oscillation",
        **base,
        oscillationAngle="180 deg",
        cycleFrequency="3 Hz",
    )
    assert close(oscillation["slidingSpeed"], 0.094, 3e-3)
    assert close(oscillation["pvValueMPaMetrePerSecond"], 0.47, 3e-3)
    reciprocation = exact(
        "plain-bearing.pv-check.v1",
        motion="reciprocation",
        **base,
        strokePerCycle="20 mm",
        cycleFrequency="3 Hz",
    )
    assert close(reciprocation["slidingSpeed"], 0.06)
    assert close(reciprocation["pvValueMPaMetrePerSecond"], 0.3)


# --- refusals ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("formula_id", "inputs"),
    [
        (
            "clutch.disc-torque-capacity.v1",
            {
                "outerDiameter": "100 mm",
                "innerDiameter": "120 mm",
                "frictionCoefficient": "0.3",
                "maximumPressure": "1 MPa",
            },
        ),
        (
            "clutch.disc-torque-capacity.v1",
            {
                "outerDiameter": "100 mm",
                "innerDiameter": "60 mm",
                "frictionCoefficient": "1.2",
                "maximumPressure": "1 MPa",
            },
        ),
        (
            "clutch.cone-torque-capacity.v1",
            {
                "outerDiameter": "100 mm",
                "innerDiameter": "60 mm",
                "coneHalfAngle": "90 deg",
                "frictionCoefficient": "0.3",
                "maximumPressure": "1 MPa",
            },
        ),
        ("brake.band-brake.v1", {**Q2, "wrapAngle": "400 deg", "allowableLiningPressure": "1 MPa"}),
        (
            "brake.band-lever-force.v1",
            {**Q2, "arrangement": "differential", "leverLength": "1 m", "slackEndArm": "0.1 m"},
        ),
        (
            "brake.short-shoe.v1",
            {
                "brakingTorque": "30 N·m",
                "drumDiameter": "300 mm",
                "frictionCoefficient": "0.4",
                "contactAngle": "200 deg",
                "shoeWidth": "6 mm",
                "leverLength": "500 mm",
                "normalForceArm": "250 mm",
                "frictionAction": "de-energising",
            },
        ),
        (
            "brake.slip-energy-temperature-rise.v1",
            {
                "operation": "brake",
                "inertia": "1 kg·m²",
                "initialSpeed": "100 rpm",
                "finalSpeed": "200 rpm",
                "heatedMass": "1 kg",
            },
        ),
        (
            "brake.slip-energy-temperature-rise.v1",
            {
                "operation": "clutch",
                "inertia": "1 kg·m²",
                "initialSpeed": "100 rpm",
                "heatedMass": "1 kg",
            },
        ),
        (
            "flywheel.required-inertia.v1",
            {
                "energyFluctuation": "500 J",
                "meanSpeed": "960 rpm",
                "speedFluctuationCoefficient": "1.5",
            },
        ),
        (
            "flywheel.disc-dimensions.v1",
            {
                "requiredInertia": "1 kg·m²",
                "outerDiameter": "500 mm",
                "innerDiameter": "600 mm",
                "maximumSpeed": "960 rpm",
            },
        ),
        (
            "plain-bearing.petroff-friction.v1",
            {
                "journalDiameter": "50 mm",
                "bearingLength": "50 mm",
                "radialClearance": "5 mm",
                "dynamicViscosity": "30 mPa·s",
                "rotationalSpeed": "1800 rpm",
                "radialLoad": "2000 N",
            },
        ),
        (
            "plain-bearing.pv-check.v1",
            {
                "motion": "rotation",
                "radialLoad": "1000 N",
                "boreDiameter": "20 mm",
                "bearingLength": "10 mm",
            },
        ),
    ],
)
def test_bad_inputs_are_refused(formula_id: str, inputs: dict[str, str]) -> None:
    result = mcp_server.calculate(formula_id, inputs)
    assert "exact" not in result, result
