"""'Is the size I have in mind enough?': the candidate check of the sizing formulas for bearings,
linear guides, shafts, vacuum cups and holding brakes. Each candidate is checked by the same
equation, factors and exponent the formula sizes with; expected values are worked by hand in
the comments."""

from __future__ import annotations

import math

import mechcalc.formulas.index  # noqa: F401 - registers every formula
from mechcalc import engine

BEARING = "bearing.required-dynamic-load-rating.v1"
GUIDE = "linear-guide.required-dynamic-load-rating.v1"
STATIC_SHAFT = "shaft.static-minimum-diameter.v1"
FATIGUE_SHAFT = "shaft.fatigue-minimum-diameter.v1"
VACUUM = "vacuum.required-area.v1"
BRAKE = "servo.brake-holding-torque.v1"
G0 = 9.80665


def inp(value, unit="1"):
    return {"value": value, "unit": unit, "source": "user_message"}


def run(formula_id, **inputs):
    result = engine.evaluate(formula_id, inputs)
    assert result["status"] == "ok", result
    return {name: out["value"] for name, out in result["artifact"]["outputs"].items()}


def close(actual, expected, rel=1e-9):
    return math.isclose(actual, expected, rel_tol=rel)


# --- bearing ---------------------------------------------------------------------------------

BEARING_BASE = dict(
    equivalentLoad=inp(2, "kN"),
    lifeExponent={"value": 3, "source": "user_message"},
    angularSpeed=inp(1500, "rpm"),
    requiredLife=inp(20000, "h"),
)


def test_bearing_candidate_rating_life_and_verdict():
    # N = 20000 h × 3600 × 25 rev/s = 1.8e9 rev, C_req = 2000 × 1800^(1/3) = 24 329 N.
    # C = 30 kN: L10 = (30000/2000)³ × 10⁶ = 3.375e9 rev = 3.375e9 / 25 / 3600 = 37 500 h,
    # C/C_req = 30000 / 24 329 = 1.233: sufficient.
    out = run(BEARING, **BEARING_BASE, candidateDynamicLoadRating=inp(30, "kN"))
    required = 2000 * 1800 ** (1 / 3)
    assert close(out["requiredDynamicLoadRating"], required)
    assert close(out["candidateLifeRevolutions"], 3.375e9)
    assert close(out["candidateLifeHours"], 37500 * 3600)
    assert close(out["candidateRatingRatio"], 30000 / required)
    assert out["candidateVerdict"] == "sufficient"
    # C = 20 kN: L10 = 10³ × 10⁶ = 1e9 rev = 11 111 h < 20 000 h: insufficient.
    out = run(BEARING, **BEARING_BASE, candidateDynamicLoadRating=inp(20, "kN"))
    assert close(out["candidateLifeRevolutions"], 1e9)
    assert close(out["candidateLifeHours"], 1e9 / 25)
    assert out["candidateVerdict"] == "insufficient"


def test_bearing_candidate_uses_the_life_factors():
    # a1 = 0.25 (99 % reliability): C_req = 2000 × (1800/0.25)^(1/3) = 38 620 N; the 30 kN
    # bearing then lives 0.25 × 3.375e9 = 8.4375e8 rev = 9375 h: insufficient.
    out = run(
        BEARING,
        **BEARING_BASE,
        reliabilityFactor=inp(0.25),
        candidateDynamicLoadRating=inp(30, "kN"),
    )
    assert close(out["requiredDynamicLoadRating"], 2000 * 7200 ** (1 / 3))
    assert close(out["candidateLifeRevolutions"], 8.4375e8)
    assert close(out["candidateLifeHours"], 9375 * 3600)
    assert out["candidateVerdict"] == "insufficient"


# --- linear guide ----------------------------------------------------------------------------

GUIDE_BASE = dict(
    calculatedLoad=inp(2, "kN"),
    stroke=inp(500, "mm"),
    cyclesPerMinute=inp(10, "/min"),
    requiredLife=inp(10000, "h"),
    loadFactor=inp(1.5),
)


def test_guide_candidate_travel_life_and_verdict():
    # Travel 2 × 0.5 m × 10/60 Hz × 10000 h × 3600 = 6000 km; ball guide, 50 km basis:
    # C_req = 2000 × 1.5 × (6000/50)^(1/3) = 3000 × 120^(1/3) = 14 797 N.
    # C = 20 kN: L = (20000/1.5/2000)³ × 50 km = 296.30 × 50 = 14 815 km; at 1/6 m/s that is
    # 8.889e7 s = 24 691 h. C/C_req = 1.352: sufficient.
    out = run(GUIDE, **GUIDE_BASE, candidateDynamicLoadRating=inp(20, "kN"))
    required = 3000 * 120 ** (1 / 3)
    assert close(out["requiredDynamicLoadRating"], required)
    life = (20000 / 1.5 / 2000) ** 3 * 50e3
    assert close(out["candidateLifeDistance"], life)
    assert close(out["candidateLifeDistance"], 14814.815e3, 1e-7)
    assert close(out["candidateLifeHours"], life / (1 / 6))
    assert close(out["candidateRatingRatio"], 20000 / required)
    assert out["candidateVerdict"] == "sufficient"
    # C = 14 kN < 14 797 N: L = (14000/3000)³ × 50 km = 5081 km < 6000 km: insufficient.
    out = run(GUIDE, **GUIDE_BASE, candidateDynamicLoadRating=inp(14, "kN"))
    assert close(out["candidateLifeDistance"], (14000 / 3000) ** 3 * 50e3)
    assert out["candidateVerdict"] == "insufficient"


def test_guide_candidate_uses_the_correction_factors():
    # Roller guide (p = 10/3, 100 km) with fC = 0.81: C = 20 kN gives
    # L = (0.81 × 20000/(1.5 × 2000))^(10/3) × 100 km.
    out = run(
        GUIDE,
        **GUIDE_BASE,
        guideType={"value": "roller", "source": "user_message"},
        contactFactor=inp(0.81),
        candidateDynamicLoadRating=inp(20, "kN"),
    )
    assert close(out["candidateLifeDistance"], (0.81 * 20000 / 3000) ** (10 / 3) * 100e3)
    assert close(out["requiredDynamicLoadRating"], 3000 / 0.81 * (6000 / 100) ** (3 / 10))


# --- shafts ----------------------------------------------------------------------------------

STATIC_BASE = dict(
    bendingMoment=inp(100, "N·m"),
    torque=inp(200, "N·m"),
    yieldStrength=inp(300, "MPa"),
    safetyFactor=inp(2),
)


def test_static_shaft_candidate_safety_factor():
    # √(M² + ¾T²) = √(100² + 0.75 × 200²) = 200 N·m; d_min = (32 × 2 × 200/(π × 300e6))^(1/3)
    # = 23.86 mm. d = 30 mm: n = π × 300e6 × 0.03³/(32 × 200) = 3.976, d/d_min = 1.257:
    # sufficient.
    out = run(STATIC_SHAFT, **STATIC_BASE, candidateDiameter=inp(30, "mm"))
    minimum = (32 * 2 * 200 / (math.pi * 300e6)) ** (1 / 3)
    assert close(out["minimumDiameter"], minimum)
    assert close(out["candidateSafetyFactor"], math.pi * 300e6 * 0.03**3 / (32 * 200))
    assert close(out["candidateSafetyFactor"], 3.9761, 1e-4)
    assert close(out["candidateDiameterRatio"], 0.03 / minimum)
    assert out["candidateVerdict"] == "sufficient"
    # d = 20 mm: n = π × 300e6 × 0.02³/6400 = 1.178 < 2: insufficient.
    out = run(STATIC_SHAFT, **STATIC_BASE, candidateDiameter=inp(20, "mm"))
    assert close(out["candidateSafetyFactor"], math.pi * 300e6 * 0.02**3 / 6400)
    assert out["candidateVerdict"] == "insufficient"


def test_fatigue_shaft_candidate_safety_factor():
    # Rotating shaft, Ma = 100 N·m, Tm = 200 N·m, Kf = Kfs = 1, Se = 200 MPa, Sut = 600 MPa:
    # A = √(4 × 100²) = 200, B = √(3 × 200²) = 346.41; A/Se + B/Sut = 1.5774e-6.
    # d = 25 mm: n = π d³/(16 (A/Se + B/Sut)) = 1.945 ≥ 1.5: sufficient.
    base = dict(
        alternatingMoment=inp(100, "N·m"),
        meanTorque=inp(200, "N·m"),
        bendingStressConcentration=inp(1),
        torsionStressConcentration=inp(1),
        enduranceLimit=inp(200, "MPa"),
        ultimateStrength=inp(600, "MPa"),
        safetyFactor=inp(1.5),
    )
    term = 200 / 200e6 + math.sqrt(3) * 200 / 600e6
    out = run(FATIGUE_SHAFT, **base, candidateDiameter=inp(25, "mm"))
    minimum = (16 * 1.5 / math.pi * term) ** (1 / 3)
    assert close(out["minimumDiameter"], minimum)
    assert close(out["candidateSafetyFactor"], math.pi * 0.025**3 / (16 * term))
    assert close(out["candidateSafetyFactor"], 1.9450, 1e-4)
    assert close(out["candidateDiameterRatio"], 0.025 / minimum)
    assert out["candidateVerdict"] == "sufficient"
    # d = 22 mm: n = π × 0.022³/(16 × 1.5774e-6) = 1.326 < 1.5: insufficient.
    out = run(FATIGUE_SHAFT, **base, candidateDiameter=inp(22, "mm"))
    assert close(out["candidateSafetyFactor"], math.pi * 0.022**3 / (16 * term))
    assert out["candidateVerdict"] == "insufficient"


# --- vacuum cups -----------------------------------------------------------------------------


def test_vacuum_candidate_cup_holding_force():
    # 200 N at 60 kPa with 4 cups: A_req = 200/60000 = 3333 mm². D = 40 mm: 4 × π/4 × 40² =
    # 5026.5 mm², F = 60000 × 5.0265e-3 = 301.6 N, ratio 1.508: sufficient.
    base = dict(
        requiredHoldingForce=inp(200, "N"),
        vacuumPressureDifference=inp(60, "kPa(d)"),
        cupCount=inp(4),
    )
    out = run(VACUUM, **base, candidateCupDiameter=inp(40, "mm"))
    area = 4 * math.pi / 4 * 0.04**2
    assert close(out["requiredTotalArea"], 200 / 60000)
    assert close(out["candidateTotalArea"], area)
    assert close(out["candidateHoldingForce"], 60000 * area)
    assert close(out["candidateHoldingForce"], 301.59, 1e-4)
    assert close(out["candidateForceRatio"], 60000 * area / 200)
    assert out["candidateVerdict"] == "sufficient"
    # D = 30 mm: 4 × π/4 × 30² = 2827 mm², F = 169.6 N < 200 N: insufficient.
    out = run(VACUUM, **base, candidateCupDiameter=inp(30, "mm"))
    assert close(out["candidateHoldingForce"], 60000 * math.pi * 0.03**2)
    assert out["candidateVerdict"] == "insufficient"


# --- holding brake ---------------------------------------------------------------------------


def test_brake_candidate_torque_ratio():
    # 20 kg, 10 mm lead, η 0.9, S 2: T_b = 20 × 9.80665 × 0.01/(2π × 0.9) × 2 = 0.6937 N·m.
    # A 1 N·m brake: ratio 1.442, sufficient; a 0.5 N·m brake: 0.721, insufficient.
    base = dict(
        mass=inp(20, "kg"),
        travelPerRevolution=inp(10, "mm"),
        efficiency=inp(0.9),
        safetyFactor=inp(2),
    )
    required = 20 * G0 * 0.01 / (2 * math.pi * 0.9) * 2
    out = run(BRAKE, **base, candidateBrakeTorque=inp(1, "N·m"))
    assert close(out["requiredBrakeTorque"], required)
    assert close(out["candidateTorqueRatio"], 1 / required)
    assert close(out["candidateTorqueRatio"], 1.4416, 1e-4)
    assert out["candidateVerdict"] == "sufficient"
    out = run(BRAKE, **base, candidateBrakeTorque=inp(0.5, "N·m"))
    assert close(out["candidateTorqueRatio"], 0.5 / required)
    assert out["candidateVerdict"] == "insufficient"


# --- without a candidate ---------------------------------------------------------------------


def test_sizing_outputs_unchanged_without_a_candidate():
    cases = [
        (BEARING, BEARING_BASE),
        (GUIDE, GUIDE_BASE),
        (STATIC_SHAFT, STATIC_BASE),
        (
            VACUUM,
            dict(
                requiredHoldingForce=inp(200, "N"),
                vacuumPressureDifference=inp(60, "kPa(d)"),
                cupCount=inp(4),
            ),
        ),
    ]
    for formula_id, base in cases:
        out = run(formula_id, **base)
        assert not any(name.startswith("candidate") for name in out), (formula_id, out)
