"""Inputs in the form designers have them, round 6: inputs that feed only side results are
optional (those results are left out), several identical springs in parallel, a clutch's axial
force instead of its lining pressure, a shrink-fit clearance in millimetres, 'is it OK?' checks
of a column load and a ball screw speed, the Lewis table rows, and calculation text without
float noise. Expected values are worked by hand from the equations in the comments."""

from __future__ import annotations

import gzip
import json
import math
import re
from pathlib import Path

import pytest

import mechcalc.formulas.index  # noqa: F401 - registers every formula
from mechcalc import engine, mcp_server
from mechcalc.formulas.helpers import q, tidy_numbers
from mechcalc.registry import get_formula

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


def direct(formula_id: str, **inputs: object) -> dict[str, object]:
    """Outputs of a formula called directly (also those whose contract still needs review):
    inputs are (kind, value in SI) pairs or plain values."""
    typed = {n: q(*v) if isinstance(v, tuple) else v for n, v in inputs.items()}
    outputs = get_formula(formula_id)["calculate"](typed)["outputs"]
    return {n: v.get("value") for n, v in outputs.items()}


def close(actual: float, expected: float, rel: float = 1e-9) -> bool:
    return math.isclose(actual, expected, rel_tol=rel)


# --- 1. inputs that feed only side results ---------------------------------------------------


def test_helical_gear_pinion_alone():
    # mn = 2 mm, β = 15°, z1 = 20: mt = 2/cos 15° = 2.070552 mm, d1 = 20·mt = 41.41105 mm,
    # zv = 20/cos³15° = 22.19. No mate: its diameters, centre distance and ratio are left out.
    out = exact(
        "gear.helical-geometry.v1", normalModule="2 mm", helixAngle="15 deg", pinionTeeth="20"
    )
    mt = 0.002 / math.cos(math.radians(15))
    assert close(out["transverseModule"], mt)
    assert close(out["pinionPitchDiameter"], 20 * mt)
    assert close(out["pinionVirtualTeeth"], 20 / math.cos(math.radians(15)) ** 3)
    for name in ("gearPitchDiameter", "centreDistance", "gearRatio", "gearVirtualTeeth"):
        assert name not in out
    # With the mate the pair values come back: a = (20 + 40)·mt/2.
    pair = exact(
        "gear.helical-geometry.v1",
        normalModule="2 mm",
        helixAngle="15 deg",
        pinionTeeth="20",
        gearTeeth="40",
    )
    assert close(pair["centreDistance"], 30 * mt)
    assert close(pair["pinionPitchDiameter"], out["pinionPitchDiameter"])


SPRING = dict(wireDiameter="2 mm", meanCoilDiameter="20 mm")


def test_compression_spring_stress_without_rate_inputs():
    # C = 10, KB = (4C + 2)/(4C − 3) = 42/37; τ = KB·8FD/(πd³) = (42/37)·8·50·0.02/(π·8e-9).
    # Without G and the coils there is no rate: springRate and the deflection are left out.
    out = exact("spring.compression-static-design.v1", **SPRING, workingForce="50 N")
    kb = 42 / 37
    assert close(out["workingStress"], kb * 8 * 50 * 0.02 / (math.pi * 0.002**3))
    assert close(out["bergstrasserFactor"], kb)
    for name in ("springRate", "workingDeflection", "activeCoils"):
        assert name not in out
    # With the yield strength the yield force needs no rate: Fsy = Ssy/(τ per newton).
    out = exact(
        "spring.compression-static-design.v1",
        **SPRING,
        workingForce="50 N",
        torsionalYieldStrength="700 MPa",
    )
    assert close(out["yieldForce"], 700e6 / (kb * 8 * 0.02 / (math.pi * 0.002**3)))
    assert "deflection" in error("spring.compression-static-design.v1", **SPRING, deflection="5 mm")


def test_parallel_compression_springs_share_the_load():
    # Four identical springs carry 200 N: each carries 50 N, so the stress is that of one
    # spring at 50 N. k = d⁴G/(8D³Na) = (0.002⁴·79.3e9)/(8·0.02³·10) = 1982.5 N/m each,
    # 4k = 7930 N/m together; the deflection 50/1982.5 m is shared.
    base = dict(**SPRING, shearModulus="79.3 GPa", activeCoils="10")
    one = exact("spring.compression-static-design.v1", **base, workingForce="50 N")
    four = exact(
        "spring.compression-static-design.v1", **base, workingForce="200 N", springCount="4"
    )
    rate = 0.002**4 * 79.3e9 / (8 * 0.02**3 * 10)
    assert close(four["springRate"], rate)
    assert close(four["combinedSpringRate"], 4 * rate)
    assert close(four["workingForceUsed"], 50)
    assert close(four["totalForce"], 200)
    assert close(four["workingStress"], one["workingStress"])
    assert close(four["workingDeflection"], 50 / rate)
    assert "whole number" in error(
        "spring.compression-static-design.v1", **base, workingForce="200 N", springCount="2.5"
    )


def test_parallel_springs_in_rate_fatigue_extension_and_wahl():
    # Rate alone: 3 springs of 1982.5 N/m are 5947.5 N/m together.
    rate = exact(
        "spring.compression-rate.v1",
        **SPRING,
        shearModulus="79.3 GPa",
        activeCoils="10",
        springCount="3",
    )
    assert close(rate["combinedSpringRate"], 3 * 0.002**4 * 79.3e9 / (8 * 0.02**3 * 10))
    # Fatigue: 2 springs between 100 N and 40 N total are each loaded 50 N to 20 N.
    fatigue = dict(**SPRING, tensileStrength="1700 MPa", surface="unpeened", criterion="goodman")
    one = exact(
        "spring.compression-fatigue.v1", **fatigue, maximumForce="50 N", minimumForce="20 N"
    )
    two = exact(
        "spring.compression-fatigue.v1",
        **fatigue,
        maximumForce="100 N",
        minimumForce="40 N",
        springCount="2",
    )
    assert close(two["fatigueSafetyFactor"], one["fatigueSafetyFactor"])
    assert close(two["maximumForcePerSpring"], 50) and close(two["minimumForcePerSpring"], 20)
    # Wahl stress (formula under review, called directly): 2 springs at 100 N total = 50 N each.
    single = direct(
        "spring.wahl-stress.v1",
        force=("force", 50),
        wireDiameter=("length", 0.002),
        meanCoilDiameter=("length", 0.02),
    )
    pair = direct(
        "spring.wahl-stress.v1",
        force=("force", 100),
        wireDiameter=("length", 0.002),
        meanCoilDiameter=("length", 0.02),
        springCount=("count", 2),
    )
    kw = 39 / 36 + 0.0615  # (4C − 1)/(4C − 4) + 0.615/C at C = 10
    assert close(single["shearStress"], kw * 8 * 50 * 0.02 / (math.pi * 0.002**3))
    assert close(pair["shearStress"], single["shearStress"])
    assert close(pair["forcePerSpring"], 50)
    assert "validation" not in single  # no allowableStress: no check


EXTENSION = dict(
    **SPRING,
    bodyCoils="20",
    shearModulus="79.3 GPa",
    elasticModulus="196.5 GPa",
    initialTension="10 N",
)


def test_extension_spring_without_hooks_or_strength():
    # Rate and body stress need neither the hook radii nor Sut: Na = 20 + G/E,
    # k = d⁴G/(8D³Na), τ = KB·8FD/(πd³) at F = 60 N.
    out = exact("spring.extension-design.v1", **EXTENSION, maximumForce="60 N")
    active = 20 + 79.3 / 196.5
    assert close(out["springRate"], 0.002**4 * 79.3e9 / (8 * 0.02**3 * active))
    assert close(out["bodyStress"], 42 / 37 * 8 * 60 * 0.02 / (math.pi * 0.002**3))
    for name in ("bodySafetyFactor", "hookBendingStress", "hookTorsionStress"):
        assert name not in out
    # One hook radius gives that hook's stress, Sut its safety factor; 2 springs share 120 N.
    out = exact(
        "spring.extension-design.v1",
        **EXTENSION,
        maximumForce="120 N",
        springCount="2",
        hookTorsionRadius="5 mm",
        tensileStrength="1700 MPa",
    )
    c2 = 2 * 5 / 2
    tau_b = (4 * c2 - 1) / (4 * c2 - 4) * 8 * 60 * 0.02 / (math.pi * 0.002**3)
    assert close(out["hookTorsionStress"], tau_b)
    assert close(out["hookTorsionSafetyFactor"], 0.40 * 1700e6 / tau_b)
    assert close(out["maximumForcePerSpring"], 60)
    assert close(out["combinedSpringRate"], 2 * out["springRate"])
    assert "hookBendingStress" not in out


def test_torsion_spring_without_yield_strength():
    # Ki = (4C² − C − 1)/(4C(C − 1)) = 389/360 at C = 10; σ = Ki·32M/(πd³) at M = 0.5 N·m.
    out = exact(
        "spring.torsion-design.v1",
        **SPRING,
        bodyTurns="5",
        elasticModulus="196.5 GPa",
        moment="0.5 N*m",
    )
    assert close(out["bendingStress"], 389 / 360 * 32 * 0.5 / (math.pi * 0.002**3))
    assert "safetyFactor" not in out and "yieldMoment" not in out


def test_block_brake_forces_without_shoe_geometry():
    # T = 100 N·m on D = 300 mm: F = T/R = 666.67 N; no contact angle: short shoe, μ' = μ = 0.3,
    # N = F/μ = 2222.2 N. No lever: leverForce and selfLocking are left out; no peak pressure.
    out = exact(
        "brake.short-shoe.v1",
        brakingTorque="100 N*m",
        drumDiameter="300 mm",
        frictionCoefficient="0.3",
        frictionAction="de-energising",
    )
    assert close(out["frictionForce"], 100 / 0.15)
    assert close(out["equivalentFrictionCoefficient"], 0.3)
    assert close(out["normalForce"], 100 / 0.15 / 0.3)
    for name in ("leverForce", "selfLocking", "peakLiningPressure"):
        assert name not in out
    # Lever without the contact angle: P = N·(x + μ'a)/l = 2222.2·0.2/0.5 (a = 0).
    lever = exact(
        "brake.short-shoe.v1",
        brakingTorque="100 N*m",
        drumDiameter="300 mm",
        frictionCoefficient="0.3",
        frictionAction="de-energising",
        leverLength="500 mm",
        normalForceArm="200 mm",
    )
    assert close(lever["leverForce"], 100 / 0.15 / 0.3 * 0.2 / 0.5)
    assert "leverLength" in error(
        "brake.short-shoe.v1",
        brakingTorque="100 N*m",
        drumDiameter="300 mm",
        frictionCoefficient="0.3",
        frictionAction="de-energising",
        normalForceArm="200 mm",
    )


def test_band_brake_tensions_without_lining_pressure():
    # e^(fθ) = e^(0.25·π) = 2.1933; T1 = 2T/(D(1 − e^(−fθ))) = 2·200/(0.4·(1 − 1/2.1933)).
    out = exact(
        "brake.band-brake.v1",
        brakingTorque="200 N*m",
        drumDiameter="400 mm",
        wrapAngle="180 deg",
        frictionCoefficient="0.25",
    )
    ratio = math.exp(0.25 * math.pi)
    assert close(out["tensionRatio"], ratio)
    assert close(out["tightSideTension"], 2 * 200 / (0.4 * (1 - 1 / ratio)))
    assert "minimumBandWidth" not in out and "minimumBandThickness" not in out


def test_slip_energy_without_heated_mass():
    # E = I·ω²/2 = 0.5·0.2·(1500 rpm)² = 0.1·157.08² = 2467.4 J; no mass, no temperature rise.
    out = exact(
        "brake.slip-energy-temperature-rise.v1",
        operation="brake",
        inertia="0.2 kg*m^2",
        initialSpeed="1500 rpm",
    )
    assert close(out["dissipatedEnergy"], 0.1 * (1500 * RPM) ** 2)
    assert "temperatureRise" not in out


def test_nusselt_numbers_without_check_inputs():
    # Dittus–Boelter heating: Nu = 0.023·Re^0.8·Pr^0.4 needs neither the tube nor temperatures.
    out = exact(
        "fluid.dittus-boelter-heating-nusselt.v1", reynoldsNumber="50000", prandtlNumber="5"
    )
    assert close(out["nusseltNumber"], 0.023 * 50000**0.8 * 5**0.4)
    # Given, they are still checked: L/D = 50 is too short.
    assert "L/D" in error(
        "fluid.dittus-boelter-heating-nusselt.v1",
        reynoldsNumber="50000",
        prandtlNumber="5",
        tubeLength="1 m",
        tubeInnerDiameter="20 mm",
    )
    assert "tubeInnerDiameter" in error(
        "fluid.dittus-boelter-heating-nusselt.v1",
        reynoldsNumber="50000",
        prandtlNumber="5",
        tubeLength="3 m",
    )
    # Laminar constant-wall: Nu = 3.66 whatever Re and Pr.
    assert exact("fluid.fully-developed-laminar-constant-wall-nusselt.v1")["nusseltNumber"] == 3.66


def test_coolant_flow_margin_defaults_to_one():
    # V = SF·P/(ρ·cp·ΔT) = 1·2000/(1000·4180·10) = 4.785e-5 m³/s; m = 0.04785 kg/s.
    out = exact(
        "fluid.sensible-cooling-airflow.v1",
        coolingLoad="2 kW",
        temperatureRise="10 K",
        fluidDensity="1000 kg/m3",
        specificHeat="4180 J/(kg*K)",
    )
    assert close(out["requiredActualVolumetricFlow"], 2000 / (1000 * 4180 * 10))
    assert close(out["requiredMassFlow"], 2000 / (4180 * 10))
    margin = exact(
        "fluid.sensible-cooling-airflow.v1",
        coolingLoad="2 kW",
        temperatureRise="10 K",
        fluidDensity="1000 kg/m3",
        specificHeat="4180 J/(kg*K)",
        safetyFactor="1.2",
    )
    assert close(margin["requiredMassFlow"], 1.2 * out["requiredMassFlow"])


def test_goodman_without_yield_strength():
    # Goodman: n = 1/(σa/Se + σm/Sut) = 1/(100/250 + 150/600) = 1/0.65 = 1.5385; no Sy, so the
    # first-cycle yield factor is left out. Soderberg needs Sy.
    out = texts(
        "fatigue.mean-stress-safety.v1",
        alternatingStress="100 MPa",
        meanStress="150 MPa",
        enduranceLimit="250 MPa",
        ultimateStrength="600 MPa",
        criterion="goodman",
    )
    values = exact(
        "fatigue.mean-stress-safety.v1",
        alternatingStress="100 MPa",
        meanStress="150 MPa",
        enduranceLimit="250 MPa",
        ultimateStrength="600 MPa",
        criterion="goodman",
    )
    assert close(values["fatigueSafetyFactor"], 1 / 0.65)
    assert "firstCycleYieldSafetyFactor" not in out
    assert "yieldStrength" in error(
        "fatigue.mean-stress-safety.v1",
        alternatingStress="100 MPa",
        meanStress="150 MPa",
        enduranceLimit="250 MPa",
        ultimateStrength="600 MPa",
        criterion="soderberg",
    )


def test_beam_moment_without_stiffness():
    # Simply supported, 1000 N at mid-span of 1 m: R = 500 N, M = PL/4 = 250 N·m; with Z = 2 cm³
    # σ = 125 MPa. Without E and I the deflection, slope and stiffness are left out.
    out = exact(
        "beam.simply-supported-center-load.v1",
        load="1000 N",
        length="1 m",
        sectionModulus="2 cm3",
    )
    assert close(out["maximumBendingMoment"], 250)
    assert close(out["maximumShear"], 500)
    assert close(out["maximumBendingStress"], 125e6)
    for name in ("maximumDeflection", "endSlope", "stiffnessAtLoad"):
        assert name not in out
    offset = exact(
        "beam.simply-supported-offset-load.v1", load="1000 N", length="1 m", loadPosition="0.25 m"
    )
    assert close(offset["maximumBendingMoment"], 1000 * 0.25 * 0.75)  # P·a·b/L
    assert "maximumDeflection" not in offset
    assert "secondMoment" in error(
        "beam.cantilever-end-load.v1", load="100 N", length="1 m", elasticModulus="200 GPa"
    )


def test_side_outputs_left_out_elsewhere():
    # Motor: P_in = 7.5/0.9 kW, S = P_in/0.85; no voltage, no line current.
    motor = exact(
        "electrical.three-phase-motor-load.v1",
        shaftPower="7.5 kW",
        efficiency="0.9",
        powerFactor="0.85",
    )
    assert close(motor["apparentPower"], 7500 / 0.9 / 0.85) and "lineCurrent" not in motor
    # Lighting: N = ceil(500·50/(3000·0.6·0.8)) = ceil(17.36) = 18; no power per luminaire.
    light = exact(
        "lighting.lumen-method-count.v1",
        area="50 m2",
        targetIlluminance="500 lx",
        luminaireFlux="3000 lm",
        utilizationFactor="0.6",
        maintenanceFactor="0.8",
    )
    assert light["luminaireCount"] == 18 and "connectedPower" not in light
    # Air per cycle without a cycle rate: (A_ext + A_ret)·h·(p_abs/p_N), A = π·0.04²/4.
    air = exact(
        "pneumatic.air-consumption.v2",
        boreDiameter="40 mm",
        stroke="100 mm",
        workingGaugePressure="0.5 MPa(g)",
    )
    area = math.pi * 0.04**2 / 4
    assert close(air["standardVolumePerCycle"], 2 * area * 0.1 * 601325 / 100000)
    assert "standardFlow" not in air
    # Ideal speed without the stroke: v = Q_N·(p_N/p_m)/A, no move time.
    speed = exact(
        "pneumatic.flow-speed-upper-bound.v2",
        availableStandardFlow="100 L/min(ANR)",
        boreDiameter="40 mm",
        meanChamberGaugePressure="0.4 MPa(g)",
    )
    assert close(speed["idealSpeedUpperBound"], 100e-3 / 60 * 100000 / 501325 / area)
    assert "idealMoveTimeLowerBound" not in speed


def test_structure_checks_are_optional():
    # Deflection without an allowable value, and bending stress without Sy (both still under
    # review, so called directly): δ = FL³/(48EI) for a centre load, σ = M/W.
    deflection = direct(
        "structure.beam-deflection.v1",
        load=("force", 1000),
        length=("length", 1),
        elasticModulus=("stress", 200e9),
        secondMoment=("secondMoment", 1e-8),
        loadCase="simple-center",
    )
    assert close(deflection["deflection"], 1000 / (48 * 200e9 * 1e-8))
    assert "validation" not in deflection
    stress = direct(
        "structure.bending-stress.v1",
        bendingMoment=("torque", 250),
        sectionModulus=("sectionModulus", 2e-6),
    )
    assert close(stress["bendingStress"], 125e6) and "allowableStress" not in stress


# --- 2. other input forms --------------------------------------------------------------------

CLUTCH = dict(outerDiameter="200 mm", innerDiameter="100 mm", frictionCoefficient="0.3")


def test_disc_clutch_from_axial_force():
    # Uniform wear: pa = 2F/(π·d·(D − d)) = 2·5000/(π·0.1·0.1) = 318 310 Pa, Rf = (D + d)/4 =
    # 75 mm, T = N·f·F·Rf = 2·0.3·5000·0.075 = 225 N·m. The same pa gives the same torque.
    out = exact("clutch.disc-torque-capacity.v1", **CLUTCH, axialForce="5 kN")
    pa = 2 * 5000 / (math.pi * 0.1 * 0.1)
    assert close(out["maximumPressureUsed"], pa)
    assert close(out["torqueCapacity"], 225)
    assert close(out["actuatingForce"], 5000)
    same = exact("clutch.disc-torque-capacity.v1", **CLUTCH, maximumPressure=f"{pa} Pa")
    assert close(same["torqueCapacity"], 225)
    # Uniform pressure: pa = 4F/(π(D² − d²)) = 4·5000/(π·0.03) = 212 207 Pa.
    flat = exact(
        "clutch.disc-torque-capacity.v1",
        **CLUTCH,
        axialForce="5 kN",
        pressureModel="uniform-pressure",
    )
    assert close(flat["maximumPressureUsed"], 4 * 5000 / (math.pi * 0.03))
    assert "not both" in error(
        "clutch.disc-torque-capacity.v1", **CLUTCH, axialForce="5 kN", maximumPressure="1 MPa"
    )
    assert "axialForce" in error("clutch.disc-torque-capacity.v1", **CLUTCH)


def test_cone_clutch_from_axial_force():
    # Uniform wear: pa = 2F/(π·d·(D − d)); T = π·f·pa·d·(D² − d²)/(8 sin α) = F·f·(D + d)/(4 sin α)
    # = 2000·0.3·0.3/(4·sin 12.5°) = 831.6 N·m.
    out = exact(
        "clutch.cone-torque-capacity.v1", **CLUTCH, coneHalfAngle="12.5 deg", axialForce="2 kN"
    )
    assert close(out["maximumPressureUsed"], 2 * 2000 / (math.pi * 0.1 * 0.1))
    assert close(out["torqueCapacity"], 2000 * 0.3 * 0.3 / (4 * math.sin(math.radians(12.5))))


def test_shrink_fit_clearance_in_millimetres():
    # ΔT = (δ + s)/(αh·d) = (0.05 + 0.05) mm/(11.5e-6 /K · 50 mm) = 173.91 K.
    out = exact(
        "fit.shrink-assembly-temperature.v1",
        fitDiameter="50 mm",
        maximumDiametralInterference="0.05 mm",
        hubExpansionCoefficient="11.5e-6 1/K",
        assemblyClearance="0.05 mm",
    )
    assert close(out["joiningClearance"], 0.05e-3)
    assert close(out["hubTemperatureRise"], 0.1e-3 / (11.5e-6 * 0.05))
    # Without either, the 0.001·d default (0.05 mm here) gives the same answer.
    default = exact(
        "fit.shrink-assembly-temperature.v1",
        fitDiameter="50 mm",
        maximumDiametralInterference="0.05 mm",
        hubExpansionCoefficient="11.5e-6 1/K",
    )
    assert close(default["hubTemperatureRise"], out["hubTemperatureRise"])
    assert "not both" in error(
        "fit.shrink-assembly-temperature.v1",
        fitDiameter="50 mm",
        maximumDiametralInterference="0.05 mm",
        hubExpansionCoefficient="11.5e-6 1/K",
        assemblyClearance="0.05 mm",
        joiningClearanceRatio="0.002",
    )


# --- 3. 'is it OK?' checks -------------------------------------------------------------------

COLUMN = dict(elasticModulus="200 GPa", secondMoment="1e4 mm4", length="1 m")


def test_euler_column_load_check():
    # Pcr = π²·E·I/(KL)² = π²·200e9·1e-8/1² = 19 739 N; P = 5 kN: n = 3.948.
    out = texts("column.euler-critical-load.v1", **COLUMN, effectiveLengthFactor="1",
                appliedLoad="5 kN", requiredSafetyFactor="3")  # fmt: skip
    values = exact("column.euler-critical-load.v1", **COLUMN, effectiveLengthFactor="1",
                   appliedLoad="5 kN", requiredSafetyFactor="3")  # fmt: skip
    critical = math.pi**2 * 200e9 * 1e-8
    assert close(values["candidateSafetyFactor"], critical / 5000)
    assert out["candidateVerdict"] == "sufficient"
    strict = texts("column.euler-critical-load.v1", **COLUMN, effectiveLengthFactor="1",
                   appliedLoad="5 kN", requiredSafetyFactor="4")  # fmt: skip
    assert strict["candidateVerdict"] == "insufficient"
    # Without requiredSafetyFactor the verdict only asks P < Pcr.
    over = texts("column.euler-critical-load.v1", **COLUMN, effectiveLengthFactor="1",
                 appliedLoad="25 kN")  # fmt: skip
    assert over["candidateVerdict"] == "insufficient"
    plain = exact("column.euler-critical-load.v1", **COLUMN, effectiveLengthFactor="1")
    assert "candidateSafetyFactor" not in plain


def test_johnson_column_load_check():
    # Solid 20 mm round, L = 300 mm, K = 1: A = 314.16 mm², I = 7854 mm⁴, r = 5 mm, KL/r = 60;
    # (KL/r)t = √(2π²·200e9/250e6) = 125.7 > 60, so Johnson: σcr = Sy − (Sy·60/(2π))²/E
    # = 250 − 28.5 = 221.5 MPa; Pcr = σcr·A = 69.6 kN; P = 30 kN gives n = 2.32.
    out = exact(
        "column.critical-load.v1",
        elasticModulus="200 GPa",
        yieldStrength="250 MPa",
        area=f"{math.pi * 100} mm2",
        secondMoment=f"{math.pi * 20**4 / 64} mm4",
        length="300 mm",
        effectiveLengthFactor="1",
        appliedLoad="30 kN",
        requiredSafetyFactor="2",
    )
    stress = 250e6 - (250e6 * 60 / (2 * math.pi)) ** 2 / 200e9
    assert close(out["criticalLoad"], stress * math.pi * 1e-4, 1e-9)
    assert close(out["candidateSafetyFactor"], stress * math.pi * 1e-4 / 30000, 1e-9)


def test_structure_euler_buckling_check():
    # Pcr = 19 739 N, S = 2: P_allow = 9870 N; P = 5 kN: Pcr/P = 3.948 ≥ 2, sufficient.
    out = direct(
        "structure.euler-buckling.v1",
        elasticModulus=("stress", 200e9),
        secondMoment=("secondMoment", 1e-8),
        length=("length", 1),
        effectiveLengthFactor=("ratio", 1),
        safetyFactor=("ratio", 2),
        appliedLoad=("force", 5000),
    )
    critical = math.pi**2 * 200e9 * 1e-8
    assert close(out["criticalLoad"], critical)
    assert close(out["allowableLoad"], critical / 2)
    assert close(out["candidateSafetyFactor"], critical / 5000)
    assert out["candidateVerdict"] == "sufficient"
    no_load = direct(
        "structure.euler-buckling.v1",
        elasticModulus=("stress", 200e9),
        secondMoment=("secondMoment", 1e-8),
        length=("length", 1),
        effectiveLengthFactor=("ratio", 1),
        safetyFactor=("ratio", 2),
    )
    assert "validation" not in no_load and "candidateVerdict" not in no_load


def test_ball_screw_critical_speed_check():
    # Envelope: λ2 = 15.1 (fixed-supported), N = λ2·d1/l²·1e7 = 15.1·20/1000²·1e7 = 3020 rpm.
    # At 2500 rpm the margin is 3020/2500 = 1.208 (sufficient); at 3500 rpm it is 0.863.
    base = dict(rootDiameter="20 mm", supportSpanA="1000 mm", supportType="fixed-supported")
    ok = exact("ballscrew.critical-speed-envelope.v2", **base, operatingSpeed="2500 rpm")
    assert close(ok["criticalSpeed"], 3020 * RPM)
    assert close(ok["candidateSpeedMargin"], 3020 / 2500)
    assert (
        texts("ballscrew.critical-speed-envelope.v2", **base, operatingSpeed="2500 rpm")[
            "candidateVerdict"
        ]
        == "sufficient"
    )
    assert (
        texts("ballscrew.critical-speed-envelope.v2", **base, operatingSpeed="3500 rpm")[
            "candidateVerdict"
        ]
        == "insufficient"
    )
    # Full Rayleigh form: N = (λ²/l²)·√(E·I/(ρ·A))·S, I/A = d²/16; margin = N/n.
    full = exact(
        "ballscrew.critical-speed-full.v1",
        rootDiameter="20 mm",
        span="1000 mm",
        modeCoefficient="3.927",
        elasticModulus="206 GPa",
        density="7850 kg/m3",
        safetyRatio="0.8",
        operatingSpeed="1000 rpm",
    )
    allowable = 3.927**2 / 1.0 * math.sqrt(206e9 * 0.02**2 / 16 / 7850) * 0.8
    assert close(full["criticalSpeed"], allowable)
    assert close(full["candidateSpeedMargin"], allowable / (1000 * RPM))


# --- 4. Lewis form factor ----------------------------------------------------------------------

# Shigley (Budynas–Nisbett) Table 14-2, 20° full depth, every tabulated tooth count.
TABLE_14_2 = [
    (12, 0.245), (13, 0.261), (14, 0.277), (15, 0.290), (16, 0.296), (17, 0.303), (18, 0.309),
    (19, 0.314), (20, 0.322), (21, 0.328), (22, 0.331), (24, 0.337), (26, 0.346), (28, 0.353),
    (30, 0.359), (34, 0.371), (38, 0.384), (43, 0.397), (50, 0.409), (60, 0.422), (75, 0.435),
    (100, 0.447), (150, 0.460), (300, 0.472), (400, 0.480),
]  # fmt: skip


@pytest.mark.parametrize(("teeth", "form"), TABLE_14_2)
def test_lewis_form_factor_at_tabulated_teeth(teeth, form):
    out = exact(
        "gear.lewis-bending-stress.v1",
        tangentialForce="1 kN",
        faceWidth="40 mm",
        module="3 mm",
        teeth=str(teeth),
    )
    assert close(out["lewisFormFactor"], form)


def test_lewis_form_factor_between_rows_is_linear():
    # The table has no 25-tooth row: halfway between 24 (0.337) and 26 (0.346) is 0.3415.
    out = exact(
        "gear.lewis-bending-stress.v1",
        tangentialForce="1 kN",
        faceWidth="40 mm",
        module="3 mm",
        teeth="25",
    )
    assert close(out["lewisFormFactor"], 0.3415)


# --- 5. calculation text without float noise ---------------------------------------------------

NOISE = re.compile(r"\d\.\d*(?:9{6,}|0{6,}[1-9])")


def test_tidy_numbers_keeps_six_significant_digits():
    assert (
        tidy_numbers("A = 0.000049999999999999996 m² × 5000000 Pa") == "A = 0.00005 m² × 5000000 Pa"
    )
    assert tidy_numbers("x = 3.141592653589793²; v2 S45C 1.5e-7") == "x = 3.14159²; v2 S45C 1.5e-7"
    assert tidy_numbers("n = 1999.9999999999998 rpm") == "n = 2000 rpm"
    assert tidy_numbers("Pcr = 19739.208802178713 N") == "Pcr = 19739.2 N"
    assert tidy_numbers(None) is None


def _golden_cases(limit_per_formula: int = 4):
    path = Path(__file__).parent / "fixtures" / "golden" / "formula.jsonl.gz"
    seen: dict[str, int] = {}

    def decode(value):
        if isinstance(value, dict):
            if set(value) == {"$n"}:
                return float(value["$n"])
            return {k: decode(v) for k, v in value.items()}
        if isinstance(value, list):
            return [decode(v) for v in value]
        return value

    with gzip.open(path, "rt") as lines:
        for line in lines:
            case = json.loads(line)
            if case.get("m") != "formula" or not isinstance(case.get("a"), list):
                continue
            if seen.get(case["f"], 0) >= limit_per_formula:
                continue
            seen[case["f"]] = seen.get(case["f"], 0) + 1
            yield case["f"], decode(case["a"][0])


def test_calculation_text_has_no_float_noise():
    checked = 0
    for formula_id, inputs in _golden_cases():
        try:
            calculation = get_formula(formula_id)["calculate"](inputs).get("calculation") or {}
        except Exception:  # noqa: BLE001 - recorded error cases
            continue
        texts_ = [calculation.get("numericExpression") or ""]
        texts_ += [str(s.get("expression", "")) for s in calculation.get("steps") or []]
        for text in texts_:
            assert not NOISE.search(text), (formula_id, text)
        checked += 1
    assert checked > 200
    # A case that printed 0.000049999999999999996 m² before: 50 mm² in square metres.
    result = engine.evaluate(
        "structure.axial-force-from-average-stress.v1",
        {
            "averageNormalStress": {"value": 5, "unit": "MPa", "source": "user_message"},
            "crossSectionalArea": {"value": 50, "unit": "mm²", "source": "user_message"},
        },
    )
    assert result["status"] == "ok", result
    expression = result["artifact"]["calculation"]["numericExpression"]
    assert not NOISE.search(expression) and "0.00005 m²" in expression, expression
