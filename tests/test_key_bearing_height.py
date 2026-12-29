"""Key bearing stress on the shallower side of the keyway (key.parallel-key-stress.v1).

A DIN 6885 key seats deeper in the shaft than half its height, so the part in the hub, h − t1,
is what bears. Example: 30 mm shaft, 8 × 7 key (t1 4 mm, t2 3.3 mm), 40 mm long, 100 N·m.
F = 2T/D = 2·100/0.030 = 6666.7 N.
"""

from __future__ import annotations

import math

from mechcalc import engine

KEY = "key.parallel-key-stress.v1"


def inp(value, unit):
    return {"value": value, "unit": unit, "source": "user_message"}


BASE = {
    "torque": inp(100, "N·m"),
    "shaftDiameter": inp(30, "mm"),
    "keyWidth": inp(8, "mm"),
    "keyHeight": inp(7, "mm"),
    "keyLength": inp(40, "mm"),
}


def run(**extra):
    result = engine.evaluate(KEY, {**BASE, **extra})
    assert result["status"] == "ok", result
    return {name: out["value"] for name, out in result["artifact"]["outputs"].items()}


def test_key_bearing_without_depths_uses_half_height():
    out = run()
    # hc = 3.5 mm: σc = 6666.7/(0.0035·0.040) = 47.62 MPa
    assert math.isclose(out["bearingHeight"], 0.0035)
    assert math.isclose(out["keyBearingStress"], 47.619e6, rel_tol=1e-4)


def test_key_bearing_uses_the_hub_side_above_the_shaft_keyway():
    out = run(shaftKeywayDepth=inp(4, "mm"))
    # hc = min(t1, h − t1) = min(4, 3) = 3 mm: σc = 6666.7/(0.003·0.040) = 55.56 MPa
    assert math.isclose(out["bearingHeight"], 0.003)
    assert math.isclose(out["keyBearingStress"], 55.556e6, rel_tol=1e-4)
    both = run(shaftKeywayDepth=inp(4, "mm"), hubKeywayDepth=inp(3.3, "mm"))
    assert math.isclose(both["bearingHeight"], 0.003)


def test_key_bearing_from_the_hub_keyway_depth_alone():
    out = run(hubKeywayDepth=inp(3.3, "mm"))
    # hc = min(t2, h − t2) = min(3.3, 3.7) = 3.3 mm: σc = 50.51 MPa
    assert math.isclose(out["keyBearingStress"], 50.505e6, rel_tol=1e-4)


def test_key_minimum_bearing_length_uses_the_contact_height():
    out = run(
        shaftKeywayDepth=inp(4, "mm"),
        keyYieldStrength=inp(400, "MPa"),
        designSafetyFactor=inp(2, "1"),
    )
    # l = F·n/(Sy·hc) = 6666.7·2/(400e6·0.003) = 11.11 mm
    assert math.isclose(out["minimumLengthBearing"], 0.011111, rel_tol=1e-4)


def test_key_depth_must_be_inside_the_key_height():
    result = engine.evaluate(KEY, {**BASE, "shaftKeywayDepth": inp(7, "mm")})
    assert result["status"] != "ok"
    assert "shaftKeywayDepth" in json_text(result)


def json_text(result):
    import json

    return json.dumps(result)
