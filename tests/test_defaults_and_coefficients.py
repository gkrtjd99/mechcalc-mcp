"""Inputs that the engine fills itself or no longer needs: constant-speed ball screw torque
without the screw inertia, travel per revolution without a speed, the retract area of an air
cylinder, the THK correction factors of a linear guide, the support coefficient of the ball
screw critical speed and buckling load from the support condition, and a hollow round section
with no bore. Expected values are worked by hand from the equations."""

from __future__ import annotations

import math

import pytest

import mechcalc.formulas.motion_drives  # noqa: F401 - registers the drive formulas
from mechcalc import mcp_server
from mechcalc.formulas.ballscrew import BUCKLING_COEFFICIENTS, CRITICAL_SPEED_COEFFICIENTS

RPM = 2 * math.pi / 60  # rad/s per r/min
G = 9.80665


def run(formula_id: str, **inputs: str) -> dict:
    return mcp_server.calculate(formula_id, inputs)


def exact(formula_id: str, **inputs: str) -> dict[str, float | str]:
    result = run(formula_id, **inputs)
    assert "exact" in result, result
    values: dict[str, float | str] = {k: v["value"] for k, v in result["exact"].items()}
    values.update({k: v for k, v in result["results"].items() if k not in values})
    return values


def refused(formula_id: str, **inputs: str) -> str:
    result = run(formula_id, **inputs)
    assert result.get("status") == "error", result
    return str(result)


def close(actual: float, expected: float, rel: float = 1e-9) -> bool:
    return math.isclose(actual, expected, rel_tol=rel)


# --- ballscrew.axis-acceleration-torque.v1 -----------------------------------------------

TORQUE = "ballscrew.axis-acceleration-torque.v1"
AXIS = {"movingMass": "10 kg", "lead": "10 mm", "efficiency": "0.9", "frictionCoefficient": "0.01"}


def test_ballscrew_torque_constant_speed_needs_no_screw_inertia() -> None:
    # Ff = 0.01 × 10 × 9.80665 = 0.980665 N; T1 = 0.980665 × 0.01/(2π × 0.9) = 1.73419e-3 N·m.
    out = exact(TORQUE, **AXIS, linearAcceleration="0 m/s^2")
    load = 0.980665 * 0.01 / (2 * math.pi * 0.9)
    assert close(out["loadTorque"], load) and close(load, 1.73419e-3, 1e-5)
    assert out["angularAcceleration"] == 0 and out["inertiaTorque"] == 0
    assert close(out["accelerationTorque"], load) and close(out["decelerationTorque"], load)
    # JL = m·(Ph/2π)² = 10 × (0.01/2π)² = 2.533e-5 kg·m²; the screw is left out.
    assert close(out["linearMassInertia"], 10 * (0.01 / (2 * math.pi)) ** 2)
    assert "screwInertia" not in out and "totalInertia" not in out


def test_ballscrew_torque_constant_speed_keeps_given_screw_inertia() -> None:
    out = exact(TORQUE, **AXIS, linearAcceleration="0 m/s^2", screwInertia="2 kg·cm^2")
    assert close(out["screwInertia"], 2e-4)
    assert close(out["totalInertia"], 2e-4 + 10 * (0.01 / (2 * math.pi)) ** 2)
    assert out["inertiaTorque"] == 0


def test_ballscrew_torque_still_needs_screw_when_accelerating() -> None:
    assert "exactly one of screwInertia" in refused(TORQUE, **AXIS, linearAcceleration="1 m/s^2")


# --- drive.linear-feed-speed.v1 -----------------------------------------------------------

FEED = "drive.linear-feed-speed.v1"


def test_travel_per_revolution_without_a_speed() -> None:
    screw = exact(FEED, lead="5 mm", reductionRatio="9")
    assert close(screw["travelPerRevolution"], 0.005)
    assert close(screw["travelPerMotorRevolution"], 0.005 / 9)
    assert "feedSpeed" not in screw and "motorSpeed" not in screw
    pulley = exact(FEED, pitchDiameter="20 mm")  # π × 20 = 62.832 mm
    assert close(pulley["travelPerRevolution"], math.pi * 0.02)
    assert close(pulley["travelPerMotorRevolution"], math.pi * 0.02)
    belt = exact(FEED, toothPitch="5 mm", teeth="20")  # 5 × 20 = 100 mm
    assert close(belt["travelPerRevolution"], 0.1)


def test_travel_per_revolution_still_refuses_two_speeds() -> None:
    assert "motorAngularSpeed or linearSpeed" in refused(
        FEED, lead="5 mm", motorAngularSpeed="100 rpm", linearSpeed="1 m/s"
    )


# --- pneumatic.air-consumption.v2 ---------------------------------------------------------

AIR = "pneumatic.air-consumption.v2"
CYLINDER = {
    "extendArea": "1963.5 mm^2",
    "stroke": "100 mm",
    "workingGaugePressure": "0.5 MPa(g)",
    "cyclesPerMinute": "10 /min",
}
# (0.5 MPa + 101325 Pa)/100000 Pa × (293.15 K/293.15 K) = 6.01325.
STATE = 601325 / 100000


def test_air_consumption_retract_area_defaults_to_extend_area() -> None:
    out = exact(AIR, **CYLINDER)
    stroke_volume = 1963.5e-6 * 0.1 * STATE  # 1.180702e-3 m³(std)
    assert close(out["extendStandardVolume"], stroke_volume)
    assert close(out["retractStandardVolume"], stroke_volume)
    assert close(out["standardVolumePerCycle"], 2 * stroke_volume)
    assert close(out["standardFlow"], 2 * stroke_volume * 10 / 60)
    assert "formula default" in run(AIR, **CYLINDER)["inputs"]["retractArea"]


def test_air_consumption_given_retract_area_is_used() -> None:
    # Ø50 bore with Ø20 rod: A_ret = π(50² − 20²)/4 = 1649.34 mm².
    out = exact(AIR, **CYLINDER, retractArea="1649.34 mm^2")
    assert close(out["retractStandardVolume"], 1649.34e-6 * 0.1 * STATE)
    assert close(out["extendStandardVolume"], 1963.5e-6 * 0.1 * STATE)


# --- linear-guide factors -----------------------------------------------------------------

LIFE = "linear-guide.modified-rating-life.v2"
REQUIRED = "linear-guide.required-dynamic-load-rating.v1"


def test_guide_life_correction_factors_default_to_one() -> None:
    # C·1·1·1/fW = 10000/1.5 = 6666.67 N; L = (6666.67/2000)³ × 50 km = 1851.852 km.
    out = exact(LIFE, dynamicLoadRating="10 kN", calculatedLoad="2 kN", loadFactor="1.5")
    assert close(out["adjustedDynamicLoadRating"], 10000 / 1.5)
    assert close(out["lifeDistance"], (10000 / 1.5 / 2000) ** 3 * 50e3)
    assert close(out["lifeDistance"], 1851.852e3, 1e-6)
    inputs = run(LIFE, dynamicLoadRating="10 kN", calculatedLoad="2 kN", loadFactor="1.5")["inputs"]
    for name in ("hardnessFactor", "temperatureFactor", "contactFactor"):
        assert "formula default" in inputs[name]


def test_guide_life_given_contact_factor_overrides_default() -> None:
    # Two blocks in close contact, fC = 0.81: L = (0.81 × 6666.67/2000)³ × 50 km.
    out = exact(
        LIFE,
        dynamicLoadRating="10 kN",
        calculatedLoad="2 kN",
        loadFactor="1.5",
        contactFactor="0.81",
    )
    assert close(out["lifeDistance"], (0.81 * 10000 / 1.5 / 2000) ** 3 * 50e3)


def test_guide_load_factor_has_no_default() -> None:
    assert "loadFactor" in refused(LIFE, dynamicLoadRating="10 kN", calculatedLoad="2 kN")
    assert "loadFactor" in refused(
        REQUIRED, calculatedLoad="2 kN", stroke="500 mm", cyclesPerMinute="10 /min",
        requiredLife="10000 h",
    )  # fmt: skip


def test_guide_required_rating_correction_factors_default_to_one() -> None:
    # Distance = 2 × 0.5 m × (10/60) s⁻¹ × 3.6e7 s = 6000 km;
    # C = 2000 × 1.5 × (6000/50)^(1/3) = 3000 × 4.93242 = 14797.3 N.
    out = exact(
        REQUIRED, calculatedLoad="2 kN", stroke="500 mm", cyclesPerMinute="10 /min",
        requiredLife="10000 h", loadFactor="1.5",
    )  # fmt: skip
    assert close(out["requiredTravelDistance"], 6e6)
    assert close(out["requiredDynamicLoadRating"], 3000 * 120 ** (1 / 3))
    assert close(out["requiredDynamicLoadRating"], 14797.3, 1e-5)


# --- ball screw support coefficients ------------------------------------------------------

CRITICAL = "ballscrew.critical-speed-envelope.v2"
BUCKLING = "ballscrew.buckling-load-envelope.v2"
SCREW = {"rootDiameter": "12 mm", "supportSpanA": "800 mm"}


@pytest.mark.parametrize(
    ("support", "rpm"),
    [
        ("fixed-free", 3.4 * 12 / 800**2 * 1e7),  # 637.5 r/min
        ("supported-supported", 9.7 * 12 / 800**2 * 1e7),  # 1818.75 r/min
        ("fixed-supported", 15.1 * 12 / 800**2 * 1e7),  # 2831.25 r/min
    ],
)
def test_critical_speed_coefficient_from_support_type(support: str, rpm: float) -> None:
    out = exact(CRITICAL, **SCREW, supportType=support)
    assert close(out["criticalSpeed"], rpm * RPM)


def test_critical_speed_fixed_fixed_from_table_uses_lower_span() -> None:
    # λ2 = 21.9, d1 = 20 mm: A 500 mm → 17520 r/min, B 1000 mm → 4380 r/min.
    out = exact(
        CRITICAL, rootDiameter="20 mm", supportSpanA="500 mm", supportSpanB="1000 mm",
        supportType="fixed-fixed",
    )  # fmt: skip
    assert close(out["criticalSpeed"], 4380 * RPM) and out["governingSpan"] == "B"


def test_critical_speed_explicit_coefficient_overrides_table() -> None:
    # 10 × 12/800² × 10⁷ = 1875 r/min instead of the table's 2831.25.
    out = exact(CRITICAL, **SCREW, supportType="fixed-supported", supportCoefficient="10")
    assert close(out["criticalSpeed"], 1875 * RPM)


@pytest.mark.parametrize(
    ("support", "load"),
    [
        ("fixed-free", 1.3 * 12**4 / 800**2 * 1e4),  # 421.2 N
        ("supported-supported", 5.0 * 12**4 / 800**2 * 1e4),  # 1620 N
        ("fixed-supported", 10 * 12**4 / 800**2 * 1e4),  # 3240 N
    ],
)
def test_buckling_coefficient_from_support_type(support: str, load: float) -> None:
    out = exact(BUCKLING, **SCREW, supportType=support)
    assert close(out["allowableBucklingLoad"], load)


def test_buckling_fixed_fixed_from_table_and_override() -> None:
    # η2 = 20, d1 = 20 mm: A 500 mm → 128000 N, B 1000 mm → 32000 N.
    fixed = {"rootDiameter": "20 mm", "supportSpanA": "500 mm", "supportSpanB": "1000 mm"}
    out = exact(BUCKLING, **fixed, supportType="fixed-fixed")
    assert close(out["allowableBucklingLoad"], 32000) and out["governingSpan"] == "B"
    given = exact(BUCKLING, **fixed, supportType="fixed-fixed", supportCoefficient="19.9")
    assert close(given["allowableBucklingLoad"], 19.9 * 20**4 / 1000**2 * 1e4)  # 31840 N


def test_support_tables_already_include_the_catalogue_safety_factors() -> None:
    # THK eq. (7): λ2 = 60·λ1²/(2π)·√(E·10³/(16γ))·0.8/10⁷ with E = 2.06e5 MPa and
    # γ = 7.85e-6 kg/mm³, so λ2 ≈ 0.97836·λ1² (3.44, 9.66, 15.09, 21.89).
    lam = 60 / (2 * math.pi) * math.sqrt(2.06e5 * 1e3 / (16 * 7.85e-6)) * 0.8 / 1e7
    for support, lambda1 in {
        "fixed-free": 1.875,
        "supported-supported": math.pi,
        "fixed-supported": 3.927,
        "fixed-fixed": 4.73,
    }.items():
        assert close(CRITICAL_SPEED_COEFFICIENTS[support], lam * lambda1**2, 0.015)
    # THK eq. (5): η2 = η1·π²·E·(π/64)·0.5/10⁴ ≈ 4.99·η1 (1.25, 4.99, 9.98, 19.96).
    eta = math.pi**2 * 2.06e5 * math.pi / 64 * 0.5 / 1e4
    for support, eta1 in {
        "fixed-free": 0.25,
        "supported-supported": 1,
        "fixed-supported": 2,
        "fixed-fixed": 4,
    }.items():
        assert close(BUCKLING_COEFFICIENTS[support], eta * eta1, 0.05)


# --- section.hollow-round.v1 --------------------------------------------------------------


def test_hollow_round_with_zero_bore_is_the_solid_section() -> None:
    hollow = exact("section.hollow-round.v1", outerDiameter="20 mm", innerDiameter="0 mm")
    solid = exact("section.solid-round.v1", diameter="20 mm")
    assert close(hollow["secondMoment"], math.pi * 0.02**4 / 64)  # 7853.98 mm⁴
    assert close(hollow["radiusOfGyration"], 0.005)  # d/4
    for name in ("area", "secondMoment", "sectionModulus", "polarMoment", "polarSectionModulus"):
        assert close(hollow[name], solid[name])
    assert (
        run("section.hollow-round.v1", outerDiameter="20 mm", innerDiameter="-1 mm")["status"]
        == "error"
    )
