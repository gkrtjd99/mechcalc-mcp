"""Reference cases for the spring and fit formulas. Published numbers come from the worked
examples of Shigley's chapter 10 lecture slides (9th edition), Shigley tutorial 3-16, a course
solution on interference fits, a shrink-fit paper and the ISO 286-1 tolerance table; the rest
are worked by hand from the closed-form equations. All go through the MCP ``calculate`` tool so
unit parsing is covered too."""

from __future__ import annotations

import math

import pytest

from mechcalc import mcp_server

IN = 0.0254
LBF = 4.4482216152605
PSI = 6894.757293168361
KPSI = 1e3 * PSI


def exact(formula_id: str, **inputs: str) -> dict[str, float]:
    result = mcp_server.calculate(formula_id, inputs)
    assert "exact" in result, result
    return {name: value["value"] for name, value in result["exact"].items()}


def close(actual: float, expected: float, rel: float = 1e-9) -> bool:
    return math.isclose(actual, expected, rel_tol=rel)


def refused(formula_id: str, **inputs: str) -> bool:
    return mcp_server.calculate(formula_id, inputs)["status"] == "error"


# --- spring wire strength -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("wire", "material", "sut_kpsi"),
    [
        ("0.037 in", "music-wire", 324),  # Example 10-1
        ("0.092 in", "music-wire", 284.1),  # Example 10-4
        ("0.035 in", "hard-drawn", 264.7),  # Example 10-6
        ("0.072 in", "music-wire", 294.4),  # Example 10-8
    ],
)
def test_wire_strength_matches_shigley_examples(wire: str, material: str, sut_kpsi: float) -> None:
    out = exact("spring.wire-strength.v1", wireDiameter=wire, material=material)
    # The SI constants of Table 10-4 agree with the inch ones to within about 0.5 %.
    assert close(out["tensileStrength"], sut_kpsi * KPSI, 0.006)
    assert close(out["compressionAllowableShear"], 0.45 * out["tensileStrength"])
    assert close(out["torsionalUltimateStrength"], 0.67 * out["tensileStrength"])
    assert close(out["torsionSpringBendingYield"], 0.78 * out["tensileStrength"])
    assert close(out["extensionHookAllowableBending"], 0.75 * out["tensileStrength"])


def test_wire_strength_ranges_and_classes() -> None:
    # Chrome-silicon, 3 mm: 1974/3^0.108 MPa, hardened and tempered class (50 %, 0.87).
    out = exact("spring.wire-strength.v1", wireDiameter="3 mm", material="chrome-silicon")
    assert close(out["tensileStrength"], 1974e6 / 3**0.108)
    assert close(out["compressionAllowableShear"], 0.50 * out["tensileStrength"])
    assert close(out["torsionSpringBendingYield"], 0.87 * out["tensileStrength"])
    # 302 stainless uses the middle range for 3 mm.
    steel = exact("spring.wire-strength.v1", wireDiameter="3 mm", material="stainless-302")
    assert close(steel["tensileStrength"], 2065e6 / 3**0.263)
    assert close(steel["compressionAllowableShear"], 0.35 * steel["tensileStrength"])
    assert refused("spring.wire-strength.v1", wireDiameter="8 mm", material="music-wire")


# --- helical compression spring, static ---------------------------------------------------


def test_compression_static_shigley_example_10_1() -> None:
    out = exact(
        "spring.compression-static-design.v1",
        wireDiameter="0.037 in",
        meanCoilDiameter="0.400 in",
        shearModulus="11850000 psi",
        totalCoils="12.5",
        endType="squared",
        torsionalYieldStrength="146000 psi",
    )
    assert close(out["bergstrasserFactor"], 1.124, 0.001)
    assert close(out["activeCoils"], 10.5)
    assert close(out["yieldForce"], 6.46 * LBF, 0.002)
    assert close(out["springRate"], 4.13 * LBF / IN, 0.002)
    assert close(out["solidLength"], 0.4995 * IN)
    assert close(out["solidSafeFreeLength"], 2.06 * IN, 0.003)
    assert close(out["pitch"], 0.186 * IN, 0.005)
    # At the solid-safe free length the stress at solid is exactly the allowable.
    assert close(out["safetyFactorAtSolid"], 1.0)
    assert out["workingSafetyFactor"] == "Infinity"


def test_compression_static_working_load_and_given_free_length() -> None:
    out = exact(
        "spring.compression-static-design.v1",
        wireDiameter="2 mm",
        meanCoilDiameter="16 mm",
        shearModulus="79.3 GPa",
        totalCoils="10",
        endType="squared-ground",
        torsionalYieldStrength="700 MPa",
        workingForce="50 N",
        freeLength="60 mm",
    )
    kb = (4 * 8 + 2) / (4 * 8 - 3)
    rate = 0.002**4 * 79.3e9 / (8 * 0.016**3 * 8)
    tau = kb * 8 * 50 * 0.016 / (math.pi * 0.002**3)
    assert close(out["springRate"], rate)
    assert close(out["workingStress"], tau)
    assert close(out["workingSafetyFactor"], 700e6 / tau)
    assert close(out["solidLength"], 0.020)
    assert close(out["pitch"], (0.060 - 0.004) / 8)
    assert close(out["forceAtSolid"], rate * 0.040)
    assert close(out["fractionalOverrun"], rate * 0.040 / 50 - 1)
    assert refused(
        "spring.compression-static-design.v1",
        wireDiameter="2 mm",
        meanCoilDiameter="2.5 mm",
        shearModulus="79.3 GPa",
        totalCoils="10",
        endType="plain",
        torsionalYieldStrength="700 MPa",
    )


# --- buckling -------------------------------------------------------------------------------


def test_buckling_limits_and_critical_deflection() -> None:
    steel = {"meanCoilDiameter": "0.400 in", "elasticModulus": "30000000 psi"}
    steel["shearModulus"] = "11500000 psi"
    # Example 10-1 (g): L0 < 2.63·D/α = 2.10 in for squared and ground ends; 2.06 in is stable.
    ok = exact(
        "spring.compression-buckling.v1",
        freeLength="2.06 in",
        endSupport="flat-parallel-plates",
        **steel,
    )
    assert close(ok["stableFreeLengthLimit"], 2.10 * IN, 0.002)
    assert ok["criticalDeflection"] == "Infinity"
    # By hand for L0 = 4 in: λ = 5, C1' = 30/37, C2' = 2π²·18.5/53.
    long = exact(
        "spring.compression-buckling.v1",
        freeLength="4 in",
        endSupport="flat-parallel-plates",
        workingDeflection="0.3 in",
        **steel,
    )
    c1 = 30 / 37
    c2 = 2 * math.pi**2 * 18.5 / 53
    ycr = 4 * IN * c1 * (1 - math.sqrt(1 - c2 / 25))
    assert close(long["effectiveSlenderness"], 5)
    assert close(long["criticalDeflection"], ycr)
    assert close(long["deflectionMargin"], ycr / (0.3 * IN))
    pivoted = exact(
        "spring.compression-buckling.v1", freeLength="2.06 in", endSupport="both-pivoted", **steel
    )
    assert close(pivoted["stableFreeLengthLimit"], ok["stableFreeLengthLimit"] / 2)


# --- surge frequency ------------------------------------------------------------------------


def test_surge_frequency_shigley_example_10_4() -> None:
    out = exact(
        "spring.surge-frequency.v1",
        wireDiameter="0.092 in",
        meanCoilDiameter="0.4705 in",
        activeCoils="21",
        shearModulus="11750000 psi",
        density="0.284 lb/in³",
        endCondition="both-ends-on-plates",
        excitationFrequency="10 Hz",
    )
    assert close(out["springRate"], 48.1 * LBF / IN, 0.002)
    assert close(out["activeCoilMass"], 0.0586 * 0.45359237, 0.002)
    assert close(out["surgeFrequency"], 281, 0.003)
    assert close(out["maximumExcitationFrequency"], out["surgeFrequency"] / 20)
    assert close(out["frequencyRatio"], out["surgeFrequency"] / 10)
    free = exact(
        "spring.surge-frequency.v1",
        wireDiameter="0.092 in",
        meanCoilDiameter="0.4705 in",
        activeCoils="21",
        shearModulus="11750000 psi",
        density="0.284 lb/in³",
        endCondition="one-end-free",
    )
    assert close(free["surgeFrequency"], out["surgeFrequency"] / 2)


# --- compression spring fatigue -------------------------------------------------------------

FATIGUE = {
    "wireDiameter": "0.092 in",
    "meanCoilDiameter": "0.4705 in",
    "maximumForce": "35 lbf",
    "minimumForce": "5 lbf",
    "tensileStrength": "284100 psi",
    "surface": "unpeened",
}


@pytest.mark.parametrize(
    ("criterion", "sse_kpsi", "ssa_kpsi", "nf"),
    [("gerber", 38.2, 35.8, 1.21), ("goodman", 49.2, 36.6, 1.23), ("sines", 35, 35, 1.18)],
)
def test_compression_fatigue_shigley_example_10_4(
    criterion: str, sse_kpsi: float, ssa_kpsi: float, nf: float
) -> None:
    out = exact("spring.compression-fatigue.v1", **FATIGUE, criterion=criterion)
    assert close(out["bergstrasserFactor"], 1.287, 0.001)
    assert close(out["alternatingStress"], 29.7 * KPSI, 0.003)
    assert close(out["meanStress"], 39.6 * KPSI, 0.003)
    assert close(out["torsionalUltimateStrength"], 190.3 * KPSI, 0.001)
    assert close(out["enduranceIntercept"], sse_kpsi * KPSI, 0.002)
    assert close(out["alternatingStrength"], ssa_kpsi * KPSI, 0.002)
    assert close(out["fatigueSafetyFactor"], nf, 0.005)


def test_compression_fatigue_refusals() -> None:
    assert refused(
        "spring.compression-fatigue.v1", **{**FATIGUE, "minimumForce": "40 lbf"}, criterion="gerber"
    )
    assert refused(
        "spring.compression-fatigue.v1",
        **{**FATIGUE, "wireDiameter": "12 mm", "meanCoilDiameter": "80 mm"},
        criterion="gerber",
    )


# --- extension spring -----------------------------------------------------------------------


def test_extension_spring_shigley_example_10_6() -> None:
    out = exact(
        "spring.extension-design.v1",
        wireDiameter="0.035 in",
        meanCoilDiameter="0.213 in",
        bodyCoils="12.17",
        shearModulus="11600000 psi",
        elasticModulus="28700000 psi",
        initialTension="1.19 lbf",
        maximumForce="5.25 lbf",
        hookBendRadius="0.106 in",
        hookTorsionRadius="0.089 in",
        tensileStrength="264700 psi",
    )
    assert close(out["springIndex"], 6.086, 0.001)
    assert close(out["bergstrasserFactor"], 1.234, 0.001)
    assert close(out["activeCoils"], 12.57, 0.001)
    assert close(out["springRate"], 17.91 * LBF / IN, 0.002)
    assert close(out["freeLength"], 0.817 * IN, 0.002)
    assert close(out["deflection"], 0.227 * IN, 0.003)
    assert close(out["initialStress"], 15.1 * KPSI, 0.005)
    assert close(out["preferredInitialStressMinimum"], 14.2 * KPSI, 0.004)
    assert close(out["preferredInitialStressMaximum"], 21.2 * KPSI, 0.004)
    assert close(out["bodyStress"], 82.0 * KPSI, 0.003)
    assert close(out["bodySafetyFactor"], 1.45, 0.004)
    assert close(out["hookBendingStress"], 156.9 * KPSI, 0.003)
    assert close(out["hookBendingSafetyFactor"], 1.27, 0.004)
    assert close(out["hookTorsionStress"], 78.4 * KPSI, 0.003)
    assert close(out["hookTorsionSafetyFactor"], 1.35, 0.004)


# --- torsion spring -------------------------------------------------------------------------


def test_torsion_spring_shigley_example_10_8() -> None:
    out = exact(
        "spring.torsion-design.v1",
        wireDiameter="0.072 in",
        meanCoilDiameter="0.5218 in",
        bodyTurns="4.25",
        elasticModulus="28500000 psi",
        moment="7.546 lbf·in",
        bendingYieldStrength="229600 psi",
        endLength1="1 in",
        endLength2="1 in",
        pinDiameter="0.400 in",
    )
    assert close(out["stressCorrectionFactor"], 1.115, 0.001)
    assert close(out["yieldMoment"], 7.546 * 0.1129848290276167, 0.002)
    assert close(out["safetyFactor"], 1.0, 0.002)
    assert close(out["activeTurns"], 4.657, 0.001)
    assert close(out["torquePerTurn"], 29.18 * 0.1129848290276167, 0.002)
    assert close(out["angularDeflection"], math.radians(93.24), 0.003)
    assert close(out["bodyAngularDeflection"], math.radians(85.0), 0.003)
    assert close(out["loadedMeanDiameter"], 0.494 * IN, 0.002)
    assert close(out["pinClearance"], 0.022 * IN, 0.03)
    assert close(out["torsionalStiffness"], out["torquePerTurn"] / (2 * math.pi))


# --- interference fit -----------------------------------------------------------------------

TUTORIAL = {
    "fitDiameter": "1 in",
    "hubOuterDiameter": "2 in",
    "hubElasticModulus": "30000000 psi",
    "hubPoissonRatio": "0.292",
    "shaftElasticModulus": "30000000 psi",
    "shaftPoissonRatio": "0.292",
    "fitLength": "1 in",
    "frictionCoefficient": "0.2",
}


def test_interference_fit_shigley_tutorial() -> None:
    # Example T3.16.1, FN4 fit on a 1 in shaft: loosest 0.0010 in, tightest 0.0023 in.
    loose = exact("fit.interference-pressure.v1", **TUTORIAL, diametralInterference="0.0010 in")
    assert close(loose["contactPressure"], 11250 * PSI, 1e-6)
    assert close(loose["hubTangentialStress"], 18750 * PSI, 1e-4)
    assert close(loose["shaftTangentialStress"], -11250 * PSI, 1e-6)
    assert close(loose["shaftVonMisesStress"], 11250 * PSI, 1e-6)
    tight = exact("fit.interference-pressure.v1", **TUTORIAL, diametralInterference="0.0023 in")
    assert close(tight["contactPressure"], 25875 * PSI, 1e-6)
    assert close(tight["hubTangentialStress"], 43125 * PSI, 1e-4)
    assert close(tight["hubBoreExpansion"] + tight["shaftContraction"], 0.0023 * IN)


def test_interference_fit_course_solution_mixed_materials() -> None:
    # Steel hub on an aluminium shaft, radial interference 0.003 in (diametral 0.006 in).
    out = exact(
        "fit.interference-pressure.v1",
        fitDiameter="2 in",
        hubOuterDiameter="3 in",
        diametralInterference="0.006 in",
        hubElasticModulus="27600000 psi",
        hubPoissonRatio="0.305",
        shaftElasticModulus="10400000 psi",
        shaftPoissonRatio="0.333",
        fitLength="1.25 in",
        frictionCoefficient="0.2",
    )
    assert close(out["contactPressure"], 17711 * PSI, 1e-4)
    assert close(out["hubTangentialStress"], 46048 * PSI, 1e-4)
    assert close(out["axialForceCapacity"], 2.782e4 * LBF, 0.001)
    assert close(out["torqueCapacity"], 2318.3 * 1.3558179483314004, 1e-4)


def test_interference_fit_course_solution_si() -> None:
    base = {
        "fitDiameter": "150 mm",
        "hubOuterDiameter": "300 mm",
        "hubElasticModulus": "207 GPa",
        "hubPoissonRatio": "0.3",
        "shaftElasticModulus": "207 GPa",
        "shaftPoissonRatio": "0.3",
        "fitLength": "25 mm",
        "frictionCoefficient": "0.2",
    }
    low = exact("fit.interference-pressure.v1", **base, diametralInterference="0.150 mm")
    assert close(low["contactPressure"], 77.625e6, 1e-5)
    assert close(low["axialForceCapacity"], 182899.6, 1e-5)
    assert close(low["torqueCapacity"], 13717.5, 1e-5)
    high = exact("fit.interference-pressure.v1", **base, diametralInterference="0.215 mm")
    assert close(high["contactPressure"], 111.262e6, 1e-5)
    assert close(high["hubTangentialStress"], 185.44e6, 1e-4)
    assert close(high["hubVonMisesStress"], 259.612e6, 1e-5)
    hollow = exact(
        "fit.interference-pressure.v1",
        **base,
        diametralInterference="0.150 mm",
        shaftInnerDiameter="75 mm",
    )
    c_i = (150**2 + 75**2) / (150**2 - 75**2)
    c_o = (300**2 + 150**2) / (300**2 - 150**2)
    p = 0.15e-3 / (0.150 * ((c_o + 0.3) + (c_i - 0.3)) / 207e9)
    assert close(hollow["contactPressure"], p)
    assert close(hollow["shaftTangentialStress"], -p * c_i)
    assert refused("fit.interference-pressure.v1", **{**base, "hubOuterDiameter": "150 mm"})


# --- shrink-fit temperature -----------------------------------------------------------------


def test_shrink_temperature_reproduces_mdpi_example() -> None:
    # Breuning et al. (2025): D = 30 mm, hub 13.3 ppm/K heated to 300 °C, coated shaft
    # 2 ppm/K cooled to −73 °C, ambient 22 °C, clearance 0.001·D: ζmax = 0.086 mm.
    paper = {
        "fitDiameter": "30 mm",
        "hubExpansionCoefficient": "13.3 ppm/K",
        "shaftExpansionCoefficient": "2 ppm/K",
        "shaftCooling": "95 K",
        "ambientTemperature": "22 °C",
    }
    zeta = 0.030 * (13.3e-6 * 278 + 2e-6 * 95) - 0.03e-3
    out = exact(
        "fit.shrink-assembly-temperature.v1", **paper, maximumDiametralInterference=f"{zeta} m"
    )
    assert close(out["joiningClearance"], 0.03e-3)
    assert close(out["hubTemperature"], 573.15, 1e-9)
    assert close(out["shaftTemperature"], 273.15 - 73)
    printed = exact(
        "fit.shrink-assembly-temperature.v1", **paper, maximumDiametralInterference="0.086 mm"
    )
    assert abs(printed["hubTemperature"] - 573.15) < 2.0


def test_shrink_temperature_by_hand_and_refusal() -> None:
    out = exact(
        "fit.shrink-assembly-temperature.v1",
        fitDiameter="50 mm",
        maximumDiametralInterference="0.05 mm",
        hubExpansionCoefficient="12 ppm/K",
        joiningClearanceRatio="0",
    )
    assert close(out["hubTemperatureRise"], 0.05e-3 / (12e-6 * 0.05))
    assert close(out["hubTemperature"], 293.15 + 0.05e-3 / (12e-6 * 0.05))
    assert refused(
        "fit.shrink-assembly-temperature.v1",
        fitDiameter="50 mm",
        maximumDiametralInterference="1 mm",
        hubExpansionCoefficient="12 ppm/K",
    )


# --- ISO 286 standard tolerances ------------------------------------------------------------


@pytest.mark.parametrize(
    ("size", "grade", "low", "high", "table_um"),
    [
        ("25 mm", "IT7", 18, 30, 21),
        ("30 mm", "IT6", 18, 30, 13),
        ("60 mm", "IT7", 50, 80, 30),
        ("60 mm", "IT11", 50, 80, 190),
        ("2 mm", "IT8", 0, 3, 14),
        ("1100 mm", "IT7", 1000, 1250, 105),
        ("3000 mm", "IT9", 2500, 3150, 540),
    ],
)
def test_iso286_matches_table_1(
    size: str, grade: str, low: float, high: float, table_um: float
) -> None:
    out = exact("fit.iso286-standard-tolerance.v1", nominalSize=size, grade=grade)
    assert close(out["sizeStepFrom"], low * 1e-3)
    assert close(out["sizeStepTo"], high * 1e-3)
    mean = math.sqrt(3) if low == 0 else math.sqrt(low * high)
    factor = 0.45 * mean ** (1 / 3) + 0.001 * mean if high <= 500 else 0.004 * mean + 2.1
    multiplier = {"IT6": 10, "IT7": 16, "IT8": 25, "IT9": 40, "IT11": 100}[grade]
    assert close(out["toleranceFactor"], factor * 1e-6)
    assert close(out["standardTolerance"], multiplier * factor * 1e-6)
    # Table 1 rounds the calculated value; the difference stays within the rounding step.
    assert close(out["standardTolerance"], table_um * 1e-6, 0.04)


def test_iso286_refusals() -> None:
    assert refused("fit.iso286-standard-tolerance.v1", nominalSize="4000 mm", grade="IT7")
    assert refused("fit.iso286-standard-tolerance.v1", nominalSize="1 mm", grade="IT14")
