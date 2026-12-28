"""Reference cases for the fastening formulas: power screws, thread stress area, bolted-joint
stiffness and preload, keys, pins and fillet welds. Tests named after a Shigley example or
table use the published numbers; the rest are worked by hand from the closed-form equations."""

from __future__ import annotations

import math

import pytest

from mechcalc import mcp_server

MPA = 1e6
LBF_PER_IN = 4.4482216152605 / 0.0254


def exact(formula_id: str, **inputs: str) -> dict[str, float | str]:
    result = mcp_server.calculate(formula_id, inputs)
    assert "exact" in result, result
    values: dict[str, float | str] = {k: v["value"] for k, v in result["exact"].items()}
    # Text outputs (selfLocking, jointState) appear only in the readable results.
    values.update({k: v for k, v in result["results"].items() if k not in values})
    return values


def close(actual: float, expected: float, rel: float = 1e-9) -> bool:
    return math.isclose(actual, expected, rel_tol=rel)


# --- power screws: Shigley Example 8-1 (32 mm square thread, p = 4 mm, double start) -------

EXAMPLE_8_1 = {
    "axialLoad": "6.4 kN",
    "majorDiameter": "32 mm",
    "pitch": "4 mm",
    "threadStarts": "2",
    "threadFriction": "0.08",
    "collarFriction": "0.08",
    "collarMeanDiameter": "40 mm",
}


def test_power_screw_example_8_1_torque_and_efficiency() -> None:
    out = exact("screw.power-screw-torque.v1", **EXAMPLE_8_1)
    assert close(out["meanDiameter"], 0.030) and close(out["lead"], 0.008)
    assert close(out["rootDiameter"], 0.028)
    assert close(out["threadRaisingTorque"], 15.94, 1e-3)
    assert close(out["collarTorque"], 10.24, 1e-9)
    assert close(out["raisingTorque"], 26.18, 1e-3)
    assert close(out["threadLoweringTorque"], -0.466, 2e-3)
    assert close(out["loweringTorque"], 9.77, 1e-3)
    assert close(out["efficiency"], 0.311, 2e-3)
    assert out["selfLocking"] == "no"


def test_acme_thread_needs_more_torque_and_self_locking_flag() -> None:
    inputs = {**EXAMPLE_8_1, "threadStarts": "1", "threadAngle": "29 deg"}
    out = exact("screw.power-screw-torque.v1", **inputs)
    # By hand: dm = 30 mm, l = 4 mm, sec 14.5° = 1.032878.
    sec = 1 / math.cos(math.radians(14.5))
    f, dm, lead, load = 0.08, 0.030, 0.004, 6400
    t_raise = load * dm / 2 * (lead + math.pi * f * dm * sec) / (math.pi * dm - f * lead * sec)
    t_lower = load * dm / 2 * (math.pi * f * dm * sec - lead) / (math.pi * dm + f * lead * sec)
    assert close(out["threadRaisingTorque"], t_raise)
    assert close(out["threadLoweringTorque"], t_lower)
    assert close(out["efficiency"], load * lead / (2 * math.pi * (t_raise + 10.24)))
    assert out["selfLocking"] == "yes"  # f·sec α = 0.0826 > tan λ = 0.0424
    square = exact("screw.power-screw-torque.v1", **{**EXAMPLE_8_1, "threadStarts": "1"})
    assert out["threadRaisingTorque"] > square["threadRaisingTorque"]


def test_power_screw_example_8_1_stresses() -> None:
    out = exact(
        "screw.power-screw-thread-stresses.v1",
        axialLoad="6.4 kN",
        bodyTorque="26.18 N·m",
        majorDiameter="32 mm",
        pitch="4 mm",
    )
    assert close(out["bodyShearStress"], 6.07 * MPA, 2e-3)
    assert close(out["bodyAxialStress"], -10.39 * MPA, 1e-3)
    assert close(out["threadBearingStress"], 12.9 * MPA, 2e-3)
    assert close(out["threadRootBendingStress"], 41.5 * MPA, 1e-3)
    assert close(out["vonMisesStress"], 48.7 * MPA, 1e-3)
    assert close(out["maximumShearStress"], 27.3 * MPA, 2e-3)


# --- thread stress area: Shigley Table 8-1 ------------------------------------------------


@pytest.mark.parametrize(
    ("size", "pitch", "stress_area", "minor_area"),
    [
        ("10 mm", "1.5 mm", 58.0, 52.3),
        ("12 mm", "1.75 mm", 84.3, 76.3),
        ("20 mm", "2.5 mm", 245, 225),
        ("8 mm", "1 mm", 39.2, 36.0),
        ("16 mm", "1.5 mm", 167, 157),
    ],
)
def test_metric_stress_area_matches_table_8_1(
    size: str, pitch: str, stress_area: float, minor_area: float
) -> None:
    out = exact("joint.metric-thread-stress-area.v1", nominalDiameter=size, pitch=pitch)
    assert close(out["tensileStressArea"], stress_area * 1e-6, 4e-3)
    assert close(out["minorDiameterArea"], minor_area * 1e-6, 4e-3)


def test_metric_stress_area_tensile_stress() -> None:
    out = exact(
        "joint.metric-thread-stress-area.v1", nominalDiameter="10 mm", pitch="1.5 mm",
        axialLoad="20 kN",
    )  # fmt: skip
    assert close(out["pitchDiameter"], 0.010 - 0.649519e-3 * 1.5, 1e-6)
    assert close(out["tensileStress"], 20e3 / out["tensileStressArea"])


# --- bolted joint stiffness ---------------------------------------------------------------


@pytest.mark.parametrize(("grip", "km"), [("2 in", 12.69), ("3 in", 11.33), ("4 in", 10.63)])
def test_member_stiffness_matches_table_8_12(grip: str, km: float) -> None:
    out = exact(
        "joint.bolt-member-stiffness.v1",
        nominalDiameter="0.5 in",
        gripLength=grip,
        threadedLengthInGrip="0.5 in",
        tensileStressArea="0.1419 in²",
        boltModulus="30000000 psi",
        memberModulus="30000000 psi",
    )
    assert close(out["memberStiffness"], km * 1e6 * LBF_PER_IN, 2e-3)
    kb, kmember = out["boltStiffness"], out["memberStiffness"]
    assert close(out["jointConstant"], kb / (kb + kmember))
    assert close(out["washerFaceDiameter"], 0.75 * 0.0254)


def test_bolt_stiffness_by_hand() -> None:
    # M14 bolt, grip 30 mm with 19 mm of thread in it, At = 115 mm², steel 207 GPa.
    out = exact(
        "joint.bolt-member-stiffness.v1",
        nominalDiameter="14 mm",
        gripLength="30 mm",
        threadedLengthInGrip="19 mm",
        tensileStressArea="115 mm²",
        boltModulus="207 GPa",
        memberModulus="207 GPa",
    )
    ad = math.pi * 14**2 / 4
    kb = ad * 115 * 207e3 / (ad * 19 + 115 * 11) * 1e3  # N/m
    assert close(out["boltStiffness"], kb)  # 874.6 MN/m
    t = 0.5774 * 30
    km = 0.5774 * math.pi * 207e3 * 14 / (2 * math.log(5 * (t + 0.5 * 14) / (t + 2.5 * 14))) * 1e3
    assert close(out["memberStiffness"], km, 1e-4)  # Eq. 8-22, about 3117 MN/m
    assert close(out["shankLengthInGrip"], 0.011)


# --- preloaded tension joint ----------------------------------------------------------------

M12_JOINT = {"jointConstant": "0.2", "tensileStressArea": "84.3 mm²", "proofStrength": "600 MPa"}


def test_preloaded_tension_joint_by_hand() -> None:
    out = exact(
        "joint.preloaded-tension-joint.v1", preload="30 kN", externalLoad="10 kN", **M12_JOINT
    )
    proof = 600e6 * 84.3e-6  # 50.58 kN
    assert close(out["boltLoad"], 32e3)
    assert close(out["memberClampForce"], 22e3)
    assert close(out["boltStress"], 32e3 / 84.3e-6)
    assert close(out["proofLoad"], proof)
    assert close(out["yieldSafetyFactor"], proof / 32e3)
    assert close(out["loadFactor"], (proof - 30e3) / (0.2 * 10e3))
    assert close(out["separationFactor"], 30e3 / (10e3 * 0.8))
    assert close(out["recommendedPreloadReused"], 0.75 * proof)
    assert close(out["recommendedPreloadPermanent"], 0.90 * proof)
    assert out["jointState"] == "clamped"


def test_tension_joint_separation() -> None:
    out = exact(
        "joint.preloaded-tension-joint.v1", preload="5 kN", externalLoad="10 kN", **M12_JOINT
    )
    assert out["jointState"] == "separated"
    assert close(out["boltLoad"], 10e3) and out["memberClampForce"] == 0
    assert out["separationFactor"] < 1


# --- keys and pins --------------------------------------------------------------------------


def test_key_example_7_6() -> None:
    out = exact(
        "key.parallel-key-stress.v1",
        torque="4200 lbf·in",
        shaftDiameter="1.4375 in",
        keyWidth="0.375 in",
        keyHeight="0.375 in",
        keyLength="1.4375 in",
        keyYieldStrength="65000 psi",
        designSafetyFactor="2.8",
    )
    assert close(out["shaftSurfaceForce"], 5850 * 4.4482216152605, 2e-3)
    assert close(out["minimumLengthBearing"], 1.34 * 0.0254, 3e-3)
    assert out["minimumKeyLength"] == out["minimumLengthBearing"]
    # By hand: shear length F·n/(0.577·Sy·w) = 5843.5·2.8/(37 505·0.375) = 1.163 in.
    force = 2 * 4200 / 1.4375
    assert close(out["minimumLengthShear"], force * 2.8 / (0.577 * 65000 * 0.375) * 0.0254)
    assert close(out["bearingSafetyFactor"], 2.8 * 1.4375 / out["minimumLengthBearing"] * 0.0254)


def test_pin_double_shear_by_hand() -> None:
    out = exact(
        "key.pin-shear-bearing.v1",
        load="10 kN",
        pinDiameter="10 mm",
        shearPlanes="double",
        bearingThickness="12 mm",
        pinYieldStrength="400 MPa",
        bearingYieldStrength="250 MPa",
    )
    area = 2 * math.pi * 0.010**2 / 4
    assert close(out["shearArea"], area)
    assert close(out["pinShearStress"], 10e3 / area)  # 31.83 MPa
    assert close(out["bearingStress"], 10e3 / (0.010 * 0.012))  # 83.33 MPa
    assert close(out["shearSafetyFactor"], 0.577 * 400e6 * area / 10e3)
    assert close(out["bearingSafetyFactor"], 3.0)
    assert close(out["governingSafetyFactor"], 3.0)
    single = exact(
        "key.pin-shear-bearing.v1", load="10 kN", pinDiameter="10 mm", shearPlanes="single",
        bearingThickness="12 mm", pinYieldStrength="400 MPa",
    )  # fmt: skip
    assert close(single["pinShearStress"], 2 * out["pinShearStress"])
    assert close(single["bearingSafetyFactor"], 400e6 / out["bearingStress"])


# --- fillet welds: Shigley Example 9-1 (channel weld, b = 56 mm, d = 190 mm, h = 6 mm) -------


def test_fillet_direct_shear_example_9_1_primary() -> None:
    out = exact(
        "weld.fillet-direct-shear.v1",
        load="25 kN",
        legSize="6 mm",
        weldLength="302 mm",
        allowableShearStress="100 MPa",
    )
    assert close(out["throatArea"], 1280e-6, 2e-3)
    assert close(out["throatShearStress"], 19.5 * MPA, 2e-3)
    assert close(out["safetyFactor"], 100e6 / out["throatShearStress"])
    assert close(out["minimumWeldLength"], 25e3 / (0.707 * 0.006 * 100e6))


def test_weld_group_torsion_example_9_1() -> None:
    x_bar = 56**2 / 302  # 10.38 mm
    out = exact(
        "weld.fillet-group-torsion.v1",
        weldPattern="channel",
        shearLoad="25 kN",
        legSize="6 mm",
        width="56 mm",
        depth="190 mm",
        eccentricity=f"{100 + x_bar} mm",
    )
    assert close(out["throatArea"], 1280e-6, 2e-3)
    assert close(out["centroidOffset"], 10.4e-3, 3e-3)
    assert close(out["polarMoment"], 7.07e6 * 1e-12, 1e-3)
    assert close(out["torsionalMoment"], 2760, 1e-3)
    assert close(out["primaryShearStress"], 19.5 * MPA, 2e-3)
    assert close(out["maximumSecondaryShearStress"], 41.0 * MPA, 5e-3)  # source rounds r
    assert close(out["maximumShearStress"], 43.9 * MPA, 2e-3)
    other_side = exact(
        "weld.fillet-group-torsion.v1", weldPattern="channel", shearLoad="25 kN", legSize="6 mm",
        width="56 mm", depth="190 mm", eccentricity=f"{100 + x_bar} mm", loadSide="open-side",
    )  # fmt: skip
    assert other_side["maximumShearStress"] != out["maximumShearStress"]


def test_weld_group_symmetric_patterns_by_hand() -> None:
    box = exact(
        "weld.fillet-group-torsion.v1",
        weldPattern="box",
        shearLoad="10 kN",
        legSize="5 mm",
        width="100 mm",
        depth="200 mm",
        eccentricity="300 mm",
    )
    area = 0.707 * 5 * 600  # mm²
    polar = 0.707 * 5 * 300**3 / 6  # mm⁴
    primary = 10e3 / area
    rate = 10e3 * 300 / polar
    corner = math.hypot(rate * 100, primary + rate * 50)
    assert close(box["throatArea"], area * 1e-6)
    assert close(box["polarMoment"], polar * 1e-12)
    assert close(box["maximumShearStress"], corner * MPA)
    circle = exact(
        "weld.fillet-group-torsion.v1",
        weldPattern="circle",
        shearLoad="10 kN",
        legSize="5 mm",
        width="100 mm",
        eccentricity="200 mm",
    )
    area_c = 0.707 * 5 * math.pi * 100
    polar_c = 0.707 * 5 * 2 * math.pi * 50**3
    expected = 10e3 / area_c + 10e3 * 200 * 50 / polar_c
    assert close(circle["maximumShearStress"], expected * MPA)
    pair = exact(
        "weld.fillet-group-torsion.v1", weldPattern="two-parallel", shearLoad="10 kN",
        legSize="5 mm", width="100 mm", depth="200 mm", eccentricity="0 mm",
    )  # fmt: skip
    assert close(pair["maximumShearStress"], 10e3 / (0.707 * 5 * 400) * MPA)


# --- refusals -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("formula_id", "inputs"),
    [
        ("screw.power-screw-torque.v1", {**EXAMPLE_8_1, "pitch": "40 mm"}),
        ("screw.power-screw-torque.v1", {**EXAMPLE_8_1, "threadAngle": "90 deg"}),
        ("screw.power-screw-torque.v1", {**EXAMPLE_8_1, "threadStarts": "1.5"}),
        (
            "screw.power-screw-thread-stresses.v1",
            {"axialLoad": "1 kN", "bodyTorque": "1 N·m", "majorDiameter": "20 mm",
             "pitch": "4 mm", "axialSense": "sideways"},
        ),
        ("joint.metric-thread-stress-area.v1", {"nominalDiameter": "4 mm", "pitch": "3 mm"}),
        (
            "joint.bolt-member-stiffness.v1",
            {"nominalDiameter": "14 mm", "gripLength": "30 mm", "threadedLengthInGrip": "40 mm",
             "tensileStressArea": "115 mm²", "boltModulus": "207 GPa", "memberModulus": "207 GPa"},
        ),
        (
            "joint.preloaded-tension-joint.v1",
            {"preload": "30 kN", "externalLoad": "10 kN", "jointConstant": "1.2",
             "tensileStressArea": "84.3 mm²", "proofStrength": "600 MPa"},
        ),
        (
            "key.parallel-key-stress.v1",
            {"torque": "100 N·m", "shaftDiameter": "10 mm", "keyWidth": "12 mm",
             "keyHeight": "8 mm", "keyLength": "30 mm", "keyYieldStrength": "300 MPa"},
        ),
        (
            "weld.fillet-group-torsion.v1",
            {"weldPattern": "box", "shearLoad": "10 kN", "legSize": "5 mm", "width": "100 mm",
             "eccentricity": "300 mm"},
        ),
        (
            "weld.fillet-direct-shear.v1",
            {"load": "10 kN", "legSize": "0 mm", "weldLength": "100 mm",
             "allowableShearStress": "100 MPa"},
        ),
    ],
)  # fmt: skip
def test_impossible_inputs_are_refused(formula_id: str, inputs: dict[str, str]) -> None:
    result = mcp_server.calculate(formula_id, inputs)
    assert "exact" not in result, result
