"""Reference cases for linear-axis drive sizing and the related additions: feed speed, the
linear move-time profile, ball screw acceleration torque, GD², bolts in direct shear, the
proof-load-only bolted joint, the pin without a bearing thickness, the deep-groove ball bearing
e, X, Y table, the steel-only S–N line and the spring-wire materials. Expected values are worked
by hand from the equations; tests named after a catalogue example use its printed numbers."""

from __future__ import annotations

import math

import pytest

import mechcalc.formulas.motion_drives  # noqa: F401 - registers the new formulas
from mechcalc import materials, mcp_server

MPA = 1e6
RPM = 2 * math.pi / 60  # rad/s per r/min


def exact(formula_id: str, **inputs: str) -> dict[str, float | str]:
    result = mcp_server.calculate(formula_id, inputs)
    assert "exact" in result, result
    values: dict[str, float | str] = {k: v["value"] for k, v in result["exact"].items()}
    values.update({k: v for k, v in result["results"].items() if k not in values})
    return values


def refused(formula_id: str, **inputs: str) -> str:
    result = mcp_server.calculate(formula_id, inputs)
    assert result.get("status") == "error", result
    return result.get("detail") or result.get("message") or ""


def close(actual: float, expected: float, rel: float = 1e-9) -> bool:
    return math.isclose(actual, expected, rel_tol=rel)


# --- drive.linear-feed-speed.v1 -----------------------------------------------------------


def test_feed_speed_ball_screw_oriental_example() -> None:
    # Oriental Motor H-8: V = NM·PB/(60·i) = 1470×5/(60×9) = 13.6 mm/s.
    out = exact(
        "drive.linear-feed-speed.v1",
        lead="5 mm",
        motorAngularSpeed="1470 rpm",
        reductionRatio="9",
    )
    assert close(out["travelPerRevolution"], 0.005)
    assert close(out["travelPerMotorRevolution"], 0.005 / 9)
    assert close(out["feedSpeed"], 1470 * 0.005 / (60 * 9))
    assert close(out["feedSpeed"], 0.0136, 1e-3)
    assert close(out["driveShaftSpeed"], 1470 / 9 * RPM)


def test_feed_speed_belt_oriental_example() -> None:
    # Oriental Motor H-12: V = NM·π·D/(60·i) = 1470×π×90/(60×36) = 192 mm/s.
    out = exact(
        "drive.linear-feed-speed.v1",
        pitchDiameter="90 mm",
        motorAngularSpeed="1470 rpm",
        reductionRatio="36",
    )
    assert close(out["travelPerRevolution"], math.pi * 0.090)
    assert close(out["feedSpeed"], 1470 * math.pi * 0.090 / (60 * 36))
    assert close(out["feedSpeed"], 0.192, 3e-3)


def test_feed_speed_inverse_and_belt_teeth() -> None:
    # 5 mm pitch × 20 teeth = 100 mm per turn; 0.5 m/s → 5 rev/s = 300 rpm; ×3 = 900 rpm.
    out = exact(
        "drive.linear-feed-speed.v1",
        toothPitch="5 mm",
        teeth="20",
        linearSpeed="0.5 m/s",
        reductionRatio="3",
    )
    assert close(out["travelPerRevolution"], 0.100)
    assert close(out["driveShaftSpeed"], 300 * RPM)
    assert close(out["motorSpeed"], 900 * RPM)
    assert close(out["feedSpeed"], 0.5)
    direct = exact("drive.linear-feed-speed.v1", lead="10 mm", linearSpeed="100 mm/s")
    assert close(direct["motorSpeed"], 600 * RPM)  # 10 rev/s, reductionRatio defaults to 1


def test_feed_speed_input_errors() -> None:
    fid = "drive.linear-feed-speed.v1"
    assert "exactly one of lead" in refused(
        fid, lead="5 mm", pitchDiameter="20 mm", linearSpeed="1 m/s"
    )
    assert "together" in refused(fid, toothPitch="5 mm", linearSpeed="1 m/s")
    assert "whole number" in refused(fid, toothPitch="5 mm", teeth="20.5", linearSpeed="1 m/s")
    assert "motorAngularSpeed or linearSpeed" in refused(
        fid, lead="5 mm", motorAngularSpeed="100 rpm", linearSpeed="1 m/s"
    )


# --- motion.linear-move-time-profile.v1 ---------------------------------------------------

PROFILE = "motion.linear-move-time-profile.v1"


def test_move_profile_from_timing_trapezoid() -> None:
    # v = 0.3/(1 − 0.2) = 0.375 m/s, a = 0.375/0.2 = 1.875 m/s², tc = 1 − 0.4 = 0.6 s.
    out = exact(PROFILE, distance="300 mm", totalTime="1 s", accelerationTime="0.2 s")
    assert out["profileType"] == "trapezoidal"
    assert close(out["peakSpeed"], 0.375)
    assert close(out["acceleration"], 1.875) and close(out["deceleration"], 1.875)
    assert close(out["constantTime"], 0.6) and close(out["positioningTime"], 1.0)
    # Unequal ramps and settling: 0.9 s left, ramps 0.5 s, v = 0.3/(0.4 + 0.25) = 0.461538 m/s.
    out = exact(
        PROFILE,
        distance="300 mm",
        totalTime="1 s",
        accelerationTime="0.2 s",
        decelerationTime="0.3 s",
        settlingTime="0.1 s",
    )
    assert close(out["peakSpeed"], 0.3 / 0.65)
    assert close(out["acceleration"], 0.3 / 0.65 / 0.2)
    assert close(out["deceleration"], 0.3 / 0.65 / 0.3)
    assert close(out["constantTime"], 0.4) and close(out["moveTime"], 0.9)
    assert close(out["positioningTime"], 1.0)


def test_move_profile_triangle_when_ramps_fill_the_time() -> None:
    # ta = td = t/2: v = 2L/t = 0.6 m/s, a = 0.6/0.5 = 1.2 m/s².
    out = exact(PROFILE, distance="300 mm", totalTime="1 s", accelerationTime="0.5 s")
    assert out["profileType"] == "triangular"
    assert close(out["peakSpeed"], 0.6) and close(out["acceleration"], 1.2)
    assert out["constantTime"] == 0


def test_move_profile_minimum_time_trapezoid() -> None:
    # v²/a = 0.125 m ≤ 0.3 m: t = L/v + v/a = 0.6 + 0.25 = 0.85 s; tc = 0.175/0.5 = 0.35 s.
    out = exact(
        PROFILE,
        distance="300 mm",
        maximumSpeed="0.5 m/s",
        maximumAcceleration="2 m/s^2",
        settlingTime="0.05 s",
    )
    assert out["profileType"] == "trapezoidal"
    assert close(out["peakSpeed"], 0.5)
    assert close(out["accelerationTime"], 0.25) and close(out["constantTime"], 0.35)
    assert close(out["moveTime"], 0.85) and close(out["positioningTime"], 0.90)


def test_move_profile_minimum_time_triangle() -> None:
    # 0.1 m < v²/a: vp = √(L·a) = √0.2, t = 2√(L/a) = 2√0.05.
    out = exact(PROFILE, distance="100 mm", maximumSpeed="0.5 m/s", maximumAcceleration="2 m/s^2")
    assert out["profileType"] == "triangular"
    assert close(out["peakSpeed"], math.sqrt(0.2)) and close(out["moveTime"], 2 * math.sqrt(0.05))
    # Unequal rates: vp = √(2·0.1·2·1/3), t = vp/2 + vp/1.
    out = exact(
        PROFILE,
        distance="100 mm",
        maximumSpeed="0.5 m/s",
        maximumAcceleration="2 m/s^2",
        maximumDeceleration="1 m/s^2",
    )
    vp = math.sqrt(2 * 0.1 * 2 * 1 / 3)
    assert close(out["peakSpeed"], vp) and close(out["moveTime"], vp / 2 + vp)


def test_move_profile_input_errors() -> None:
    assert "at least settlingTime" in refused(
        PROFILE, distance="300 mm", totalTime="1 s", accelerationTime="0.6 s"
    )
    assert "exactly one of totalTime" in refused(
        PROFILE,
        distance="300 mm",
        totalTime="1 s",
        accelerationTime="0.2 s",
        maximumSpeed="1 m/s",
    )
    assert "only with totalTime" in refused(
        PROFILE,
        distance="300 mm",
        maximumSpeed="1 m/s",
        maximumAcceleration="2 m/s^2",
        accelerationTime="0.2 s",
    )
    assert "accelerationTime is needed" in refused(PROFILE, distance="300 mm", totalTime="1 s")


# --- ballscrew.axis-acceleration-torque.v1 ------------------------------------------------

TORQUE = "ballscrew.axis-acceleration-torque.v1"


def test_ballscrew_acceleration_torque_thk_example() -> None:
    # THK 514-2E p. B15-80: m = 80 kg, Ph = 40 mm, η = 0.9, μ = 0.003, f = 15 N, Js = 1.48 kg·cm²,
    # Jm = 1×10⁻³ kg·m², Nm = 1500 rpm reached in 0.15 s (V = 1 m/s, a = 1/0.15 m/s²).
    a = 1 / 0.15
    out = exact(
        TORQUE,
        movingMass="80 kg",
        lead="40 mm",
        efficiency="0.9",
        linearAcceleration=f"{a!r} m/s^2",
        frictionCoefficient="0.003",
        externalForce="15 N",
        screwInertia="1.48 kg·cm^2",
        motorInertia="0.001 kg·m^2",
    )
    axial = 0.003 * 80 * 9.80665 + 15
    alpha = 2 * math.pi * a / 0.040
    t1 = axial * 0.040 / (2 * math.pi * 0.9)
    j_linear = 80 * (0.040 / (2 * math.pi)) ** 2
    j_total = j_linear + 1.48e-4 + 1e-3
    assert close(out["axialForce"], axial) and close(out["angularAcceleration"], alpha)
    assert close(out["loadTorque"], t1) and close(out["linearMassInertia"], j_linear)
    assert close(out["totalInertia"], j_total)
    assert close(out["accelerationTorque"], t1 + j_total * alpha)
    assert close(out["decelerationTorque"], t1 - j_total * alpha)
    # THK's printed figures, which round Fa to 17 N and ω′ to 1050 rad/s².
    assert close(out["loadTorque"], 0.120, 0.025)
    assert close(out["linearMassInertia"] + 1.48e-4, 3.39e-3, 1e-3)
    assert close(alpha, 1050, 3e-3)
    assert close(out["accelerationTorque"], 4.730, 5e-3)
    assert close(out["decelerationTorque"], -4.490, 5e-3)


def test_ballscrew_acceleration_torque_from_screw_size() -> None:
    # Js = π·7850·0.02⁴·1.2/32 = 1.4797×10⁻⁴ kg·m², THK's 1.23×10⁻³ kg·cm²/mm × 1200 mm.
    out = exact(
        TORQUE,
        movingMass="50 kg",
        lead="10 mm",
        efficiency="0.9",
        linearAcceleration="2 m/s^2",
        frictionForce="20 N",
        screwDiameter="20 mm",
        screwLength="1200 mm",
        couplingInertia="0.5 kg·cm^2",
    )
    js = math.pi * 7850 * 0.020**4 * 1.2 / 32
    alpha = 2 * math.pi * 2 / 0.010
    assert close(out["screwInertia"], js) and close(js, 1.48e-4, 1e-3)
    assert close(out["loadTorque"], 20 * 0.010 / (2 * math.pi * 0.9))
    assert close(out["linearInertiaTorque"], 50 * 2 * 0.010 / (2 * math.pi))
    assert close(out["rotaryInertiaTorque"], (js + 0.5e-4) * alpha)
    assert close(
        out["accelerationTorque"],
        out["loadTorque"] + out["linearInertiaTorque"] + out["rotaryInertiaTorque"],
    )


def test_ballscrew_acceleration_torque_input_errors() -> None:
    base = {
        "movingMass": "10 kg",
        "lead": "10 mm",
        "efficiency": "0.9",
        "linearAcceleration": "1 m/s^2",
    }
    assert "at most one of frictionCoefficient" in refused(
        TORQUE, **base, frictionCoefficient="0.01", frictionForce="5 N", screwInertia="1 kg·cm^2"
    )
    assert "exactly one of screwInertia" in refused(TORQUE, **base)
    assert "together" in refused(TORQUE, **base, screwDiameter="20 mm")
    assert "at most 1" in refused(TORQUE, **{**base, "efficiency": "1.2"}, screwInertia="1 kg·cm^2")


# --- mechanics.gd2-inertia.v1 -------------------------------------------------------------


def test_gd2_to_inertia_and_back() -> None:
    # KYPipe G.27: GD² = 1230 → WR² = 1230/4 = 307.5 kg·m².
    out = exact("mechanics.gd2-inertia.v1", gd2="1230 kg·m^2")
    assert close(out["momentOfInertia"], 307.5)
    back = exact("mechanics.gd2-inertia.v1", momentOfInertia="0.03 kg·m^2")
    assert close(back["gd2"], 0.12)


def test_gd2_needs_exactly_one_input() -> None:
    fid = "mechanics.gd2-inertia.v1"
    assert "exactly one" in refused(fid, gd2="1 kg·m^2", momentOfInertia="0.25 kg·m^2")
    assert "exactly one" in refused(fid)


# --- joint.bolt-group-direct-shear.v1 -----------------------------------------------------

GROUP = "joint.bolt-group-direct-shear.v1"


def test_bolt_group_shear_thread_area_by_hand() -> None:
    # 4 × M10, 20 kN through the threads: 5 kN each, τ = 5000/57.99 mm² = 86.22 MPa;
    # Ssy = 0.577 × 640 = 369.28 MPa, n = 4.283.
    out = exact(
        GROUP,
        boltCount="4",
        shearLoad="20 kN",
        tensileStressArea="57.99 mm^2",
        yieldStrength="640 MPa",
    )
    tau = 5000 / 57.99e-6
    assert close(out["loadPerBolt"], 5000) and close(out["shearStress"], tau)
    assert close(out["shearStrength"], 0.577 * 640 * MPA)
    assert close(out["safetyFactor"], 0.577 * 640 * MPA / tau)
    root = exact(GROUP, boltCount="4", shearLoad="20 kN", minorDiameterExternal="8.16 mm")
    assert close(root["shearAreaPerPlane"], math.pi * 0.00816**2 / 4)
    assert "safetyFactor" not in root


def test_bolt_group_shear_shank_double_shear() -> None:
    # 3 × 12 mm shanks in double shear, 30 kN: 10 kN each over 2 × 113.1 mm² = 44.21 MPa.
    out = exact(
        GROUP,
        boltCount="3",
        shearLoad="30 kN",
        shankDiameter="12 mm",
        shearPlanes="double",
        shearStrength="300 MPa",
    )
    area = math.pi * 0.012**2 / 4
    assert close(out["shearStress"], 10000 / (2 * area))
    assert close(out["safetyFactor"], 300 * MPA * 2 * area / 10000)


def test_bolt_group_shear_input_errors() -> None:
    assert "exactly one of shankDiameter" in refused(
        GROUP, boltCount="2", shearLoad="1 kN", shankDiameter="8 mm", tensileStressArea="36.6 mm^2"
    )
    assert "at most one of yieldStrength" in refused(
        GROUP,
        boltCount="2",
        shearLoad="1 kN",
        shankDiameter="8 mm",
        yieldStrength="640 MPa",
        shearStrength="300 MPa",
    )
    assert "whole number" in refused(GROUP, boltCount="2.5", shearLoad="1 kN", shankDiameter="8 mm")


# --- joint.preloaded-tension-joint.v1 and key.pin-shear-bearing.v1 (optional inputs) -----

JOINT = "joint.preloaded-tension-joint.v1"


def test_tension_joint_proof_load_alone() -> None:
    # Fp = 600 MPa × 58 mm² = 34.8 kN; 0.75·Fp = 26.1 kN, 0.90·Fp = 31.32 kN.
    out = exact(JOINT, tensileStressArea="58 mm^2", proofStrength="600 MPa")
    assert close(out["proofLoad"], 34800)
    assert close(out["recommendedPreloadReused"], 26100)
    assert close(out["recommendedPreloadPermanent"], 31320)
    assert "boltLoad" not in out and "loadFactor" not in out


def test_tension_joint_preload_fraction() -> None:
    # Fi = 0.75 × 34.8 kN = 26.1 kN; Fb = 0.25 × 5 + 26.1 = 27.35 kN; clamp = 26.1 − 3.75;
    # nL = (34.8 − 26.1)/(0.25 × 5) = 6.96, n0 = 26.1/(5 × 0.75) = 6.96.
    out = exact(
        JOINT,
        tensileStressArea="58 mm^2",
        proofStrength="600 MPa",
        preloadFraction="0.75",
        externalLoad="5 kN",
        jointConstant="0.25",
    )
    assert close(out["preloadForce"], 26100) and close(out["boltLoad"], 27350)
    assert close(out["memberClampForce"], 22350)
    assert close(out["boltStress"], 27350 / 58e-6)
    assert close(out["loadFactor"], 6.96) and close(out["separationFactor"], 6.96)
    assert out["jointState"] == "clamped"


def test_tension_joint_without_external_load_is_infinite() -> None:
    for extra in ({"externalLoad": "0 N", "jointConstant": "0.25"}, {}):
        out = exact(
            JOINT, tensileStressArea="58 mm^2", proofStrength="600 MPa", preload="20 kN", **extra
        )
        # exact infinities are written "Infinity"
        assert float(out["loadFactor"]) == math.inf
        assert float(out["separationFactor"]) == math.inf
        assert close(out["boltLoad"], 20000)
        assert close(out["yieldSafetyFactor"], 34800 / 20000)


def test_tension_joint_optional_input_errors() -> None:
    area = {"tensileStressArea": "58 mm^2", "proofStrength": "600 MPa"}
    assert "jointConstant is needed" in refused(JOINT, **area, preload="20 kN", externalLoad="5 kN")
    assert "preload or preloadFraction is needed" in refused(
        JOINT, **area, externalLoad="5 kN", jointConstant="0.25"
    )
    assert "at most one of preload" in refused(
        JOINT, **area, preload="20 kN", preloadFraction="0.75"
    )
    assert "at most 1" in refused(JOINT, **area, preloadFraction="1.2")


def test_pin_without_bearing_thickness() -> None:
    # Double shear: A = 2·π·10²/4 = 157.08 mm², τ = 10 kN/A = 63.66 MPa, n = 0.577·400/τ.
    out = exact(
        "key.pin-shear-bearing.v1",
        load="10 kN",
        pinDiameter="10 mm",
        shearPlanes="double",
        pinYieldStrength="400 MPa",
    )
    area = 2 * math.pi * 0.010**2 / 4
    assert close(out["pinShearStress"], 10000 / area)
    assert close(out["shearSafetyFactor"], 0.577 * 400 * MPA * area / 10000)
    assert not {"bearingStress", "bearingSafetyFactor", "governingSafetyFactor"} & set(out)


# --- bearing.equivalent-dynamic-load.v1 (deep-groove table) -------------------------------

BEARING = "bearing.equivalent-dynamic-load.v1"


def test_bearing_xy_from_fa_c0_table() -> None:
    # Fa/C0 = 1.8/17.8 = 0.10112, between 0.084 (e 0.28, Y 1.55) and 0.110 (0.30, 1.45).
    out = exact(BEARING, radialLoad="3.2 kN", axialLoad="1.8 kN", staticLoadRating="17.8 kN")
    share = (1.8 / 17.8 - 0.084) / (0.110 - 0.084)
    e = 0.28 + share * 0.02
    y = 1.55 - share * 0.10
    assert close(out["relativeAxialLoad"], 1.8 / 17.8)
    assert close(out["eFactor"], e) and close(out["axialFactorY"], y)
    assert close(out["radialFactorX"], 0.56)  # Fa/Fr = 0.5625 > e
    assert close(out["equivalentLoad"], 0.56 * 3200 + y * 1800)


def test_bearing_xy_ntn_example_with_f0() -> None:
    # NTN CAT. 2203/E p. A-41, 6208: f0·Fa/C0r = 14 × 1.8/17.8 = 1.42, e = 0.30, Pr = 4.38 kN.
    out = exact(
        BEARING,
        radialLoad="3.2 kN",
        axialLoad="1.8 kN",
        staticLoadRating="17.8 kN",
        staticFactorF0="14",
    )
    relative = 14 * 1.8 / 17.8
    share = (relative - 1.38) / (2.07 - 1.38)
    y = 1.45 - share * 0.14
    assert close(out["eFactor"], 0.30 + share * 0.04) and close(out["eFactor"], 0.30, 1e-2)
    assert close(out["equivalentLoad"], 0.56 * 3200 + y * 1800)
    assert close(out["equivalentLoad"], 4380, 3e-3)


def test_bearing_xy_small_axial_load() -> None:
    # Fa/C0 = 0.0112 < 0.014: first row, e = 0.19; Fa/Fr = 0.0625 ≤ e → X = 1, Y = 0, P = Fr.
    out = exact(BEARING, radialLoad="3.2 kN", axialLoad="0.2 kN", staticLoadRating="17.8 kN")
    assert close(out["eFactor"], 0.19) and out["axialFactorY"] == 0
    assert close(out["equivalentLoad"], 3200)
    manual = exact(
        BEARING, radialLoad="100 N", axialLoad="40 N", radialFactor="1.5", axialFactor="2"
    )
    assert manual == {"equivalentLoad": 230}


def test_bearing_xy_table_errors() -> None:
    assert "above the last row" in refused(
        BEARING, radialLoad="3 kN", axialLoad="12 kN", staticLoadRating="17.8 kN"
    )
    assert "staticLoadRating" in refused(BEARING, radialLoad="3 kN", axialLoad="1 kN")
    assert "not both" in refused(
        BEARING,
        radialLoad="3 kN",
        axialLoad="1 kN",
        radialFactor="0.56",
        axialFactor="1.5",
        staticLoadRating="17.8 kN",
    )


# --- fatigue S–N line: steel only ---------------------------------------------------------

SN = {
    "ultimateStrength": "770 MPa",
    "enduranceLimit": "310 MPa",
    "fatigueStrengthFraction": "0.85",
}


@pytest.mark.parametrize("formula_id", ["fatigue.sn-strength-at-life.v1"])
def test_sn_line_is_steel_only(formula_id: str) -> None:
    steel = exact(formula_id, **SN, cycles="1e5")
    a = (0.85 * 770) ** 2 / 310
    b = -math.log10(0.85 * 770 / 310) / 3
    assert close(steel["fatigueStrength"], a * 1e5**b * MPA)
    for family in ("aluminium", "cast-iron"):
        message = refused(formula_id, **SN, cycles="1e5", materialFamily=family)
        assert "limited to steels" in message and family in message


def test_sn_cycles_refuses_aluminium() -> None:
    message = refused(
        "fatigue.sn-cycles-to-failure.v1",
        **SN,
        reversedStress="400 MPa",
        materialFamily="aluminium",
    )
    assert "no endurance limit" in message


# --- spring-wire materials ----------------------------------------------------------------


def test_spring_wire_materials_resolve_and_match_the_strength_fit() -> None:
    assert materials.lookup("SWP-B")["material"] == "SWP"
    assert materials.lookup("A313")["material"] == "SUS304-WPB"
    assert materials.lookup("SUS304")["material"] == "SUS304"
    g = materials.lookup("SWP", "G")["values"][0]["value"]
    assert g.startswith("78.5 GPa (standard: SWP ")
    density = materials.lookup("SUS304-WPB", "density")["values"][0]["value"]
    assert density.startswith("7.9 g/cm³")
    # Sut = A/d^m equals A at d = 1 mm: the table entry and spring.wire-strength.v1 agree.
    for material_id, wire in (("SWP", "music-wire"), ("SW", "hard-drawn"), ("SWO", "oil-tempered")):
        entry = materials.lookup(material_id, "ultimateStrength")["values"][0]["value"]
        fit = exact("spring.wire-strength.v1", wireDiameter="1 mm", material=wire)
        assert close(float(entry.split()[0]) * MPA, fit["tensileStrength"])
