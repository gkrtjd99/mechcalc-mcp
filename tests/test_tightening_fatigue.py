"""Bolt tightening torque from friction coefficients (joint.tightening-torque-friction.v1) and
the S–N line of a detail category (fatigue.sn-detail-category.v1), checked against the Bolt
Science M12 example, IIW Table {4.3}-2 and EN 1993-1-9 clause 7.1, and by hand."""

from __future__ import annotations

import math

import pytest

import mechcalc.formulas.tightening_fatigue  # noqa: F401 - registers the formulas
from mechcalc import engine

TORQUE = "joint.tightening-torque-friction.v1"
SN = "fatigue.sn-detail-category.v1"


def inp(value, unit="1"):
    return {"value": value, "unit": unit, "source": "user_message"}


def txt(value):
    return {"value": value, "source": "user_message"}


def run(formula_id, **inputs):
    result = engine.evaluate(formula_id, inputs)
    assert result["status"] == "ok", result
    return {name: out["value"] for name, out in result["artifact"]["outputs"].items()}


def rejected(formula_id, **inputs):
    result = engine.evaluate(formula_id, inputs)
    assert result["status"] == "error", result
    return result


# Bolt Science 'TORQUE Example Calculation: Metric': M12 x 1.75, d2 10.863 mm, μ 0.12 in the
# thread and under the head, clearance hole 13.0 mm, outer bearing diameter 16.6 mm (friction
# diameter 14.8 mm), preload 43111.24 N -> 12.007 + 32.447 + 38.283 = 82.737 N·m.
M12 = {
    "nominalDiameter": inp(12, "mm"),
    "pitch": inp(1.75, "mm"),
    "pitchDiameter": inp(10.863, "mm"),
    "threadFriction": inp(0.12),
    "bearingOuterDiameter": inp(16.6, "mm"),
    "holeDiameter": inp(13.0, "mm"),
}


def test_tightening_torque_boltscience_m12_example():
    out = run(TORQUE, **M12, preload=inp(43111.24, "N"), threadTerms=txt("exact"))
    assert math.isclose(out["effectiveBearingDiameter"], 0.0148)
    # F·P/(2π) = 43111.24 × 1.75/(2π) = 12007 N·mm
    assert math.isclose(out["pitchTorque"], 12.007, rel_tol=1e-4)
    # F·d2·μ/(2 cos 30°) = 43111.24 × 10.863 × 0.12/1.7321 = 32446 N·mm (printed 32.447)
    assert math.isclose(out["threadFrictionTorque"], 32.447, rel_tol=1e-4)
    # F·μK·D_Km/2 = 43111.24 × 0.12 × 7.4 = 38283 N·mm
    assert math.isclose(out["bearingFrictionTorque"], 38.283, rel_tol=1e-4)
    assert math.isclose(out["tighteningTorque"], 82.737, rel_tol=1e-4)
    assert math.isclose(out["threadTorque"], out["pitchTorque"] + out["threadFrictionTorque"])
    assert math.isclose(out["nutFactor"], out["tighteningTorque"] / (43111.24 * 0.012))


def test_preload_from_torque_boltscience_m12_example():
    out = run(TORQUE, **M12, tighteningTorque=inp(82.737, "N·m"), threadTerms=txt("exact"))
    assert math.isclose(out["preload"], 43111.24, rel_tol=1e-4)
    assert math.isclose(out["tighteningTorque"], 82.737)


def test_tightening_torque_rounded_vdi_coefficients():
    # Same joint with 0.16·P and 0.58·d2·μG: 43111.24 × (0.28 + 0.756065 + 0.888) mm
    # = 12071.1 + 32594.9 + 38282.8 = 82948.8 N·mm.
    out = run(TORQUE, **M12, preload=inp(43111.24, "N"))
    assert math.isclose(out["pitchTorque"], 43111.24 * 0.16 * 1.75e-3)
    assert math.isclose(out["threadFrictionTorque"], 43111.24 * 0.58 * 10.863e-3 * 0.12)
    assert math.isclose(out["tighteningTorque"], 82.9488, rel_tol=1e-5)
    # μK given apart from μG: the head part scales, the thread part does not.
    out2 = run(TORQUE, **M12, preload=inp(43111.24, "N"), bearingFriction=inp(0.06))
    assert math.isclose(out2["bearingFrictionTorque"], out["bearingFrictionTorque"] / 2)
    assert math.isclose(out2["threadTorque"], out["threadTorque"])


def test_tightening_torque_bearing_diameter_from_tables():
    # M10, coarse pitch 1.5 mm from ISO 261, hex head d_w 14.63 (ISO 4017) and medium hole
    # 11 mm (ISO 273): D_Km = 12.815 mm, d2 = 10 − 0.649519 × 1.5 = 9.02572 mm. At 20 kN and
    # μ 0.14: 20000 × (0.24 + 0.58 × 9.02572 × 0.14 + 6.4075 × 0.14) = 20000 × 1.870944
    # = 37.42 N·m, K = 1.870944/10 = 0.1871.
    out = run(TORQUE, nominalDiameter=inp(10, "mm"), threadFriction=inp(0.14), preload=inp(20, "kN"))  # fmt: skip
    assert math.isclose(out["pitch"], 1.5e-3)
    assert math.isclose(out["pitchDiameter"], 10e-3 - 0.649519053 * 1.5e-3)
    assert math.isclose(out["bearingOuterDiameter"], 14.63e-3)
    assert math.isclose(out["holeDiameter"], 11e-3)
    lever = 0.16 * 1.5 + 0.58 * (10 - 0.649519053 * 1.5) * 0.14 + 12.815 / 2 * 0.14
    assert math.isclose(out["tighteningTorque"], 20 * lever, rel_tol=1e-9)
    assert math.isclose(out["nutFactor"], lever / 10, rel_tol=1e-9)
    # M20 socket head (ISO 4762 d_w 28.87) in a fine hole (21): D_Km = 24.935 mm.
    out = run(
        TORQUE,
        nominalDiameter=inp(20, "mm"),
        threadFriction=inp(0.1),
        preload=inp(100, "kN"),
        headType=txt("socket-head"),
        holeSeries=txt("fine"),
    )
    assert math.isclose(out["effectiveBearingDiameter"], 24.935e-3)
    # Given D_Km directly.
    out = run(
        TORQUE,
        nominalDiameter=inp(12, "mm"),
        threadFriction=inp(0.12),
        effectiveBearingDiameter=inp(14.8, "mm"),
        preload=inp(43111.24, "N"),
    )
    assert "bearingOuterDiameter" not in out
    assert math.isclose(out["bearingFrictionTorque"], 38.283, rel_tol=1e-4)


def test_tightening_torque_input_errors():
    base = {"nominalDiameter": inp(10, "mm"), "threadFriction": inp(0.12)}
    rejected(TORQUE, **base)  # neither preload nor torque
    rejected(TORQUE, **base, preload=inp(10, "kN"), tighteningTorque=inp(40, "N·m"))
    # Not a coarse size of the table and no pitch.
    rejected(TORQUE, nominalDiameter=inp(11, "mm"), threadFriction=inp(0.12), preload=inp(10, "kN"))  # fmt: skip
    # M7 has no socket head in ISO 4762.
    rejected(TORQUE, nominalDiameter=inp(7, "mm"), threadFriction=inp(0.12), preload=inp(5, "kN"), headType=txt("socket-head"))  # fmt: skip
    rejected(TORQUE, **base, preload=inp(10, "kN"), effectiveBearingDiameter=inp(13, "mm"), holeDiameter=inp(11, "mm"))  # fmt: skip
    rejected(TORQUE, **base, preload=inp(10, "kN"), bearingOuterDiameter=inp(10.5, "mm"))
    rejected(TORQUE, nominalDiameter=inp(10, "mm"), threadFriction=inp(1.5), preload=inp(10, "kN"))  # fmt: skip


# IIW-1823-07 (2008) Table {4.3}-2, FAT 71: 41.5 MPa at the knee (1e7 cycles), C = 7.158E+11
# for m = 3, 3.954E+42 for m = 22 (constant amplitude) and 1.236E+15 for m = 5 (variable).
def test_sn_detail_iiw_fat71_table_values():
    fat = inp(71, "MPa")
    out = run(SN, detailCategory=fat, curve=txt("iiw-normal"), targetLife=inp(1e7))
    # 71 × (2e6/1e7)^(1/3) = 41.52 MPa
    assert math.isclose(out["allowableStressRange"], 41.5e6, rel_tol=2e-3)
    assert math.isclose(out["kneeStressRange"], out["allowableStressRange"])
    # Above the knee: N = C/Δσ³ = 7.158e11/100³ = 7.158e5.
    out = run(SN, detailCategory=fat, curve=txt("iiw-normal"), stressRange=inp(100, "MPa"))
    assert math.isclose(out["cyclesToFailure"], 7.158e11 / 100**3, rel_tol=1e-4)
    assert out["slopeUsed"] == 3
    # Below the knee, variable amplitude: N = 1.236e15/30⁵ = 5.086e7 (the table's C is
    # rounded from the knee stress; 0.2 % apart).
    out = run(SN, detailCategory=fat, curve=txt("iiw-normal"), stressRange=inp(30, "MPa"))
    assert math.isclose(out["cyclesToFailure"], 1.236e15 / 30**5, rel_tol=3e-3)
    assert out["slopeUsed"] == 5
    # Constant amplitude, m = 22: N = 3.954e42/35²² (the 22nd power magnifies the rounding of
    # the knee stress to about 1 %).
    out = run(
        SN,
        detailCategory=fat,
        curve=txt("iiw-normal"),
        loading=txt("constant-amplitude"),
        stressRange=inp(35, "MPa"),
    )
    assert math.isclose(out["cyclesToFailure"], 3.954e42 / 35**22, rel_tol=1.5e-2)


def test_sn_detail_en1993_fat71_limits():
    # EN 1993-1-9 7.1: ΔσD = (2/5)^(1/3)·ΔσC = 0.737·ΔσC = 52.3 MPa, ΔσL = (5/100)^(1/5)·ΔσD
    # = 0.549·ΔσD = 28.7 MPa; for shear ΔτL = (2/100)^(1/5)·ΔτC = 0.457·ΔτC.
    out = run(SN, detailCategory=inp(71, "MPa"), curve=txt("en1993-1-9-direct"), targetLife=inp(1e9))  # fmt: skip
    assert math.isclose(out["kneeStressRange"], 0.737 * 71e6, rel_tol=1e-3)
    assert math.isclose(out["cutoffStressRange"], 0.549 * 0.737 * 71e6, rel_tol=1e-3)
    assert math.isclose(out["allowableStressRange"], out["cutoffStressRange"])
    out = run(SN, detailCategory=inp(80, "MPa"), curve=txt("en1993-1-9-shear"), targetLife=inp(2e8))  # fmt: skip
    assert math.isclose(out["cutoffStressRange"], 0.457 * 80e6, rel_tol=1e-3)


def test_sn_detail_single_slope_and_inverse():
    # FAT 90 at 2e6, m 3: Δσ 120 MPa -> N = 2e6 × (90/120)³ = 843750.
    out = run(SN, detailCategory=inp(90, "MPa"), stressRange=inp(120, "MPa"))
    assert math.isclose(out["cyclesToFailure"], 843750)
    out = run(SN, detailCategory=inp(90, "MPa"), targetLife=inp(843750))
    assert math.isclose(out["allowableStressRange"], 120e6)
    # m 5 through 200 MPa at 1e6, with γMf 1.35: Δσ_ref = 148.15 MPa;
    # N at 100 MPa = 1e6 × (148.148/100)⁵ = 7.1371e6.
    out = run(
        SN,
        detailCategory=inp(200, "MPa"),
        stressRange=inp(100, "MPa"),
        slope=inp(5),
        referenceCycles=inp(1e6),
        resistanceFactor=inp(1.35),
    )
    assert math.isclose(out["referenceStressRange"], 200e6 / 1.35)
    assert math.isclose(out["cyclesToFailure"], 1e6 * (2 / 1.35) ** 5)


@pytest.mark.parametrize(
    ("stress", "expected", "segment"),
    [
        # 100 MPa: m = 3, N = 2e6 × (71/100)³ = 715822
        (100, 2e6 * 0.71**3, "m = 3 to 5e6"),
        # 40 MPa: between ΔσL 28.7 and ΔσD 52.3, N = 5e6 × (52.313/40)⁵
        (40, 5e6 * (71 * 0.4 ** (1 / 3) / 40) ** 5, "m = 5 from 5e6 to 1e8"),
        # 20 MPa: below the cut-off
        (20, math.inf, "below the cut-off ΔσL"),
    ],
)
def test_sn_detail_en1993_segments(stress, expected, segment):
    out = run(SN, detailCategory=inp(71, "MPa"), curve=txt("en1993-1-9-direct"), stressRange=inp(stress, "MPa"))  # fmt: skip
    if math.isinf(expected):
        assert out["cyclesToFailure"] == math.inf and "slopeUsed" not in out
    else:
        assert math.isclose(out["cyclesToFailure"], expected, rel_tol=1e-9)
    assert out["segment"] == segment
    if stress == 40:
        # Constant amplitude below ΔσD: no failure.
        out = run(
            SN,
            detailCategory=inp(71, "MPa"),
            curve=txt("en1993-1-9-direct"),
            loading=txt("constant-amplitude"),
            stressRange=inp(stress, "MPa"),
        )
        assert out["cyclesToFailure"] == math.inf


def test_sn_detail_input_errors():
    fat = inp(71, "MPa")
    rejected(SN, detailCategory=fat)
    rejected(SN, detailCategory=fat, stressRange=inp(50, "MPa"), targetLife=inp(1e6))
    rejected(SN, detailCategory=fat, curve=txt("en1993-1-9-direct"), slope=inp(4), stressRange=inp(50, "MPa"))  # fmt: skip
    rejected(SN, detailCategory=fat, resistanceFactor=inp(0.8), stressRange=inp(50, "MPa"))
    rejected(SN, detailCategory=fat, curve=txt("bs7608"), stressRange=inp(50, "MPa"))
