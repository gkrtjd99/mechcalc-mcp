"""Machining formulas, checked against the worked examples of Machinery's Handbook 32 and
Manufacturing Process Planning (Abellán-Nebot et al.) and by hand from their equations."""

from __future__ import annotations

import math

import pytest

import mechcalc.formulas.machining  # noqa: F401 - registers the formulas
from mechcalc import engine

SPEED = "machining.cutting-speed.v1"
TURN = "machining.turning-cutting-force.v1"
MILL = "machining.milling-cutting-force.v1"
DRILL = "machining.drilling-cutting-force.v1"
UNIT = "machining.unit-power-method.v1"
TAYLOR = "machining.taylor-tool-life.v1"
ECON = "machining.economic-cutting-speed.v1"
ROUGH = "machining.turning-surface-roughness.v1"

M_MIN = 1 / 60  # m/s per m/min
RPM = 2 * math.pi / 60  # rad/s per rpm
FPM = 0.3048 / 60
HP = 745.6998715822702


def inp(value, unit="1"):
    return {"value": value, "unit": unit, "source": "user_message"}


def txt(value):
    return {"value": value, "source": "user_message"}


def run(formula, **inputs):
    result = engine.evaluate(formula, inputs)
    assert result["status"] == "ok", result
    return {name: out["value"] for name, out in result["artifact"]["outputs"].items()}


def rejected(formula, **inputs):
    result = engine.evaluate(formula, inputs)
    assert result["status"] == "error", result
    return result["message"] + str(result.get("detail", ""))


def close(actual, expected, rel=1e-9):
    return math.isclose(actual, expected, rel_tol=rel)


# --- cutting speed ---------------------------------------------------------------------------


def test_cutting_speed_handbook_examples():
    # MH p. 1072: 4 in (101.6 mm) bar at 575 fpm (175.3 m/min): N = 1000·175.3/(π·101.6) = 549 rpm.
    out = run(SPEED, diameter=inp(101.6, "mm"), cuttingSpeed=inp(175.3, "m/min"))
    assert round(out["spindleSpeed"] / RPM) == 549
    out = run(SPEED, diameter=inp(4, "in"), cuttingSpeed=inp(575, "ft/min"))
    assert round(out["spindleSpeed"] / RPM) == 549
    # 3/4 in drill at 400 rpm: V = π·0.75·400/12 = 78.5 fpm. The book's 24.9 m/min is a
    # misprint: π·19.05·400/1000 = 23.94 m/min.
    out = run(SPEED, diameter=inp(0.75, "in"), spindleSpeed=inp(400, "rpm"))
    assert round(out["cuttingSpeed"] / FPM, 1) == 78.5
    assert round(out["cuttingSpeed"] / M_MIN, 2) == 23.94
    # MH p. 1205 Example 3: Dist 105 mm, D 100 mm, f 0.3 mm, V 300 m/min:
    # tc = 105·π·100/(1000·300·0.3) = 0.3665 min = 22 s.
    out = run(
        SPEED,
        diameter=inp(100, "mm"),
        cuttingSpeed=inp(300, "m/min"),
        feedPerRevolution=inp(0.3, "mm"),
        cutLength=inp(105, "mm"),
    )
    assert close(out["cuttingTime"], 105 * math.pi * 100 / (1000 * 300 * 0.3) * 60)
    assert round(out["cuttingTime"] / 60, 3) == 0.367
    assert round(out["cuttingTime"]) == 22
    # Example 4: T 90 min at tc 3 min -> 30 parts. A cut length of 3 min at FR = 0.3·954.93.
    rate_mm_min = 0.3 * 1000 * 300 / (math.pi * 100)
    out = run(
        SPEED,
        diameter=inp(100, "mm"),
        cuttingSpeed=inp(300, "m/min"),
        feedPerRevolution=inp(0.3, "mm"),
        cutLength=inp(3 * rate_mm_min, "mm"),
        toolLife=inp(90, "min"),
    )
    assert close(out["cuttingTime"], 180)
    assert out["partsPerToolLife"] == 30


def test_cutting_speed_milling_feed_and_time():
    # 50 mm cutter, 4 teeth, fz 0.1 mm, 120 m/min: N = 1000·120/(π·50) = 763.94 rpm,
    # Vf = 0.1·4·763.94 = 305.58 mm/min, 300 mm in 0.9817 min.
    out = run(
        SPEED,
        diameter=inp(50, "mm"),
        cuttingSpeed=inp(120, "m/min"),
        feedPerTooth=inp(0.1, "mm"),
        numberOfTeeth=inp(4),
        cutLength=inp(0.3, "m"),
    )
    n_rpm = 1000 * 120 / (math.pi * 50)
    assert close(out["spindleSpeed"], n_rpm * RPM)
    assert close(out["feedPerRevolution"], 0.4e-3)
    assert close(out["feedRate"], 0.4 * n_rpm * 1e-3 / 60)
    assert close(out["cuttingTime"], 300 / (0.4 * n_rpm) * 60)


def test_cutting_speed_input_errors():
    base = {"diameter": inp(50, "mm")}
    assert "cuttingSpeed or spindleSpeed" in rejected(SPEED, **base)
    both = rejected(SPEED, cuttingSpeed=inp(1, "m/s"), spindleSpeed=inp(100, "rpm"), **base)
    assert "not both" in both
    assert "numberOfTeeth" in rejected(
        SPEED, cuttingSpeed=inp(100, "m/min"), feedPerTooth=inp(0.1, "mm"), **base
    )
    assert "feed" in rejected(SPEED, cuttingSpeed=inp(100, "m/min"), cutLength=inp(1, "m"), **base)
    assert "cutLength" in rejected(
        SPEED,
        cuttingSpeed=inp(100, "m/min"),
        feedPerRevolution=inp(0.1, "mm"),
        toolLife=inp(10, "min"),
        **base,
    )
    assert rejected(SPEED, diameter=inp(-5, "mm"), cuttingSpeed=inp(100, "m/min"))


# --- Kienzle forces --------------------------------------------------------------------------

KIENZLE = {"specificCuttingForce": inp(1500, "N/mm²"), "kienzleExponent": inp(0.25)}


def test_turning_force_hand_computed():
    # ap 2 mm, fn 0.2 mm, κ 90°: h = 0.2 mm, kc = 1500·5^0.25 = 2243.0 N/mm², Fc = kc·2·0.2
    # = 897.2 N; Vc 200 m/min: Pc = 897.2·200/60 = 2990.7 W; D 50 mm: Mc = Fc·0.025 = 22.43 N·m,
    # N = 1000·200/(π·50) = 1273.2 rpm; η 0.8: Pm = 3738.4 W.
    out = run(
        TURN,
        **KIENZLE,
        depthOfCut=inp(2, "mm"),
        feedPerRevolution=inp(0.2, "mm"),
        cuttingSpeed=inp(200, "m/min"),
        workpieceDiameter=inp(50, "mm"),
        machineEfficiency=inp(0.8),
    )
    kc = 1500 * 5**0.25
    assert close(out["specificCuttingForce"], kc * 1e6)
    assert close(out["cuttingForce"], kc * 2 * 0.2)
    assert close(out["materialRemovalRate"], 200 / 60 * 2e-3 * 0.2e-3)
    assert close(out["cuttingPower"], kc * 2 * 0.2 * 200 / 60)
    assert close(out["spindleTorque"], kc * 2 * 0.2 * 0.025)
    assert close(out["spindleSpeed"], 2 * (200 / 60) / 0.05)
    assert close(out["motorPower"], kc * 2 * 0.2 * 200 / 60 / 0.8)


def test_turning_force_entering_angle_and_units():
    # κ 45°, γ0 +6°: h = 0.3·sin 45° = 0.21213 mm, kc = 1800·(1/0.21213)^0.26·0.94;
    # Fc = kc·3·0.3. Speed as spindle speed 800 rpm on D 80 mm (Vc = π·80·800/1000 m/min).
    out = run(
        TURN,
        specificCuttingForce=inp(1.8, "GPa"),
        kienzleExponent=inp(0.26),
        rakeAngle=inp(6, "deg"),
        enteringAngle=inp(45, "deg"),
        depthOfCut=inp(3, "mm"),
        feedPerRevolution=inp(0.3, "mm"),
        spindleSpeed=inp(800, "rpm"),
        workpieceDiameter=inp(80, "mm"),
    )
    h = 0.3 * math.sin(math.radians(45))
    kc = 1800 * (1 / h) ** 0.26 * 0.94
    assert close(out["chipThickness"], h * 1e-3)
    assert close(out["cuttingForce"], kc * 3 * 0.3)
    vc = math.pi * 0.08 * 800 / 60
    assert close(out["cuttingPower"], kc * 3 * 0.3 * vc)
    # Force only, without a speed: no power, no removal rate.
    out = run(TURN, **KIENZLE, depthOfCut=inp(2, "mm"), feedPerRevolution=inp(0.2, "mm"))
    assert "cuttingPower" not in out and "materialRemovalRate" not in out


def test_turning_force_input_errors():
    base = {**KIENZLE, "depthOfCut": inp(2, "mm"), "feedPerRevolution": inp(0.2, "mm")}
    assert "workpieceDiameter" in rejected(TURN, spindleSpeed=inp(500, "rpm"), **base)
    assert "machineEfficiency" in rejected(TURN, machineEfficiency=inp(0.8), **base)
    assert "at most 1" in rejected(
        TURN, cuttingSpeed=inp(100, "m/min"), machineEfficiency=inp(1.2), **base
    )
    bad_mc = {**base, "kienzleExponent": inp(1.5)}
    assert "kienzleExponent" in rejected(TURN, **bad_mc)
    assert "rakeAngle" in rejected(TURN, rakeAngle=inp(45, "deg"), **base)


def test_milling_force_book_example():
    # MPP face milling example: D 200, z 12, ap 4, κ 60°, γ0 −1°, Vc 150, fz 0.25, ae 140,
    # kc1 1500, mc 0.25 -> φ 88.85°, hm 0.195, kc 2280, zc 2.96, Fc 6094 N, Vf 716.2 mm/min,
    # Pc 15.24 kW (15.23 unrounded).
    out = run(
        MILL,
        **KIENZLE,
        rakeAngle=inp(-1, "deg"),
        enteringAngle=inp(60, "deg"),
        cutterDiameter=inp(200, "mm"),
        numberOfTeeth=inp(12),
        feedPerTooth=inp(0.25, "mm"),
        axialDepthOfCut=inp(4, "mm"),
        radialWidthOfCut=inp(140, "mm"),
        cuttingSpeed=inp(150, "m/min"),
    )
    assert round(math.degrees(out["engagementAngle"]), 2) == 88.85
    assert round(out["meanChipThickness"] * 1e3, 3) == 0.195
    assert out["specificCuttingForce"] / 1e6 == pytest.approx(2280, rel=2e-3)
    assert round(out["teethInCut"], 2) == 2.96
    assert out["cuttingForce"] == pytest.approx(6094, rel=1e-3)
    assert round(out["tableFeedRate"] * 60e3, 1) == 716.2
    assert out["cuttingPower"] / 1e3 == pytest.approx(15.24, rel=1e-3)
    # Power from the force and from the removal rate agree: Fc·Vc = ap·ae·Vf·kc.
    assert close(out["cuttingPower"], out["cuttingForce"] * 150 / 60)
    assert close(out["spindleTorque"], out["cuttingPower"] / out["spindleSpeed"])


def test_milling_force_side_milling_and_speed_units():
    # Side milling, D 20 mm, ae 5 mm: φ = acos(1 − 0.5) = 60°; hm = (360/π)·0.05·5/(60·20)
    # = 0.023873 mm; zc = 3·60/360 = 0.5. Spindle speed 3000 rpm, η 0.75.
    out = run(
        MILL,
        **KIENZLE,
        cutterDiameter=inp(20, "mm"),
        numberOfTeeth=inp(3),
        feedPerTooth=inp(0.05, "mm"),
        axialDepthOfCut=inp(10, "mm"),
        radialWidthOfCut=inp(5, "mm"),
        cutterPosition=txt("side"),
        spindleSpeed=inp(3000, "rpm"),
        machineEfficiency=inp(0.75),
    )
    hm = (360 / math.pi) * 0.05 * 5 / (60 * 20)
    kc = 1500 * (1 / hm) ** 0.25
    assert close(math.degrees(out["engagementAngle"]), 60)
    assert close(out["meanChipThickness"], hm * 1e-3)
    assert close(out["teethInCut"], 0.5)
    vf = 3 * 0.05 * 3000  # mm/min
    assert close(out["tableFeedRate"], vf * 1e-3 / 60)
    power = 10 * 5 * vf * kc / 60e6 * 1e3  # W
    assert close(out["cuttingPower"], power)
    assert close(out["motorPower"], power / 0.75)


def test_milling_force_input_errors():
    base = {
        **KIENZLE,
        "cutterDiameter": inp(50, "mm"),
        "numberOfTeeth": inp(4),
        "feedPerTooth": inp(0.1, "mm"),
        "axialDepthOfCut": inp(2, "mm"),
    }
    assert "radialWidthOfCut" in rejected(MILL, radialWidthOfCut=inp(60, "mm"), **base)
    assert rejected(MILL, radialWidthOfCut=inp(30, "mm"), cutterPosition=txt("middle"), **base)
    fractional = {**base, "numberOfTeeth": inp(4.5)}
    assert "whole number" in rejected(MILL, radialWidthOfCut=inp(30, "mm"), **fractional)


def test_drilling_force_hand_computed():
    # Dc 10 mm, fn 0.2 mm, 118° point (κ 59°): h = 0.1·sin 59° = 0.085717 mm,
    # kc = 1500·h^−0.25, Fc = kc·5·0.2, Mc = kc·10²·0.2/8 N·mm, Ff = 0.5·kc·5·0.2·sin 59°;
    # Vc 80 m/min: Q = 80·10·0.2/4 cm³/min = 40 cm³/min, Pc = kc·Q.
    out = run(
        DRILL,
        **KIENZLE,
        drillDiameter=inp(10, "mm"),
        feedPerRevolution=inp(0.2, "mm"),
        pointAngle=inp(118, "deg"),
        cuttingSpeed=inp(80, "m/min"),
    )
    h = 0.1 * math.sin(math.radians(59))
    kc = 1500 * (1 / h) ** 0.25
    assert close(out["chipThickness"], h * 1e-3)
    assert close(out["cuttingForce"], kc * 5 * 0.2)
    assert close(out["spindleTorque"], kc * 100 * 0.2 / 8 * 1e-3)
    assert close(out["feedForce"], 0.5 * kc * 5 * 0.2 * math.sin(math.radians(59)))
    assert close(out["materialRemovalRate"], 40e-6 / 60)
    assert close(out["cuttingPower"], kc * 1e6 * 40e-6 / 60)
    # Torque from the power agrees: Mc = Pc/ω.
    assert close(out["spindleTorque"], out["cuttingPower"] / out["spindleSpeed"])


def test_drilling_force_input_errors():
    base = {**KIENZLE, "drillDiameter": inp(10, "mm"), "feedPerRevolution": inp(0.2, "mm")}
    assert "pointAngle" in rejected(DRILL, **base)
    assert "one of them" in rejected(
        DRILL, pointAngle=inp(118, "deg"), enteringAngle=inp(59, "deg"), **base
    )


# --- unit power ------------------------------------------------------------------------------

UNIT_TURNING = {
    "operation": txt("turning"),
    "feedFactor": inp(0.94),
    "toolWearFactor": inp(1.30),
    "machineEfficiency": inp(0.80),
}


def test_unit_power_turning_example_si_and_inch():
    # MH p. 1133: AISI 4130, V 107 m/min, f 0.40 mm, d 2.54 mm, Kp 1.69: Q = 107/60·0.40·2.54
    # = 1.81 cm³/s, Pc = 1.69·0.94·1.81·1.30 = 3.74 kW, Pm = 4.677 kW.
    out = run(
        UNIT,
        **UNIT_TURNING,
        powerConstantMetric=inp(1.69),
        cuttingSpeed=inp(107, "m/min"),
        feedPerRevolution=inp(0.40, "mm"),
        depthOfCut=inp(2.54, "mm"),
    )
    assert round(out["materialRemovalRate"] * 1e6, 2) == 1.81
    assert round(out["cuttingPower"] / 1e3, 2) == 3.74
    assert round(out["motorPower"] / 1e3, 3) == 4.677
    # Inch units: 350 fpm, 0.016 in/rev, 0.100 in, Kp 0.62: Q 6.72 in³/min, 5.1 hp, 6.4 hp.
    out = run(
        UNIT,
        **UNIT_TURNING,
        powerConstantInch=inp(0.62),
        cuttingSpeed=inp(350, "ft/min"),
        feedPerRevolution=inp(0.016, "in"),
        depthOfCut=inp(0.100, "in"),
    )
    assert round(out["materialRemovalRate"] * 60 / 0.0254**3, 2) == 6.72
    assert round(out["cuttingPower"] / HP, 1) == 5.1
    assert round(out["motorPower"] / HP, 1) == 6.4


def test_unit_power_maximum_speed_examples():
    # MH p. 1138: 10 hp mill, gray iron, 6 in wide, 0.125 in deep, 8 in 10-tooth cutter,
    # 0.012 in/tooth, Kp 0.52, C 1.00, W 1.20, E 0.80: Qmax = 12.82 in³/min,
    # fm = 17.1 in/min, N = 142.4 rpm, V = 298.3 fpm.
    out = run(
        UNIT,
        operation=txt("milling"),
        powerConstantInch=inp(0.52),
        feedFactor=inp(1.00),
        toolWearFactor=inp(1.20),
        machineEfficiency=inp(0.80),
        availableMotorPower=inp(10, "hp"),
        widthOfCut=inp(6, "in"),
        depthOfCut=inp(0.125, "in"),
        feedPerTooth=inp(0.012, "in"),
        numberOfTeeth=inp(10),
        diameter=inp(8, "in"),
    )
    assert round(out["maximumRemovalRate"] * 60 / 0.0254**3, 2) == 12.82
    assert round(out["fullPowerFeedRate"] * 60 / 0.0254, 1) == 17.1
    assert out["fullPowerSpindleSpeed"] / RPM == pytest.approx(142.4, abs=0.1)
    assert out["fullPowerCuttingSpeed"] / FPM == pytest.approx(298.3, abs=0.2)
    # MH p. 1139: 7.5 kW lathe, f 0.45 mm, d 3.2 mm, Kp 2.32, C 0.92, W 1.30, E 0.80:
    # Qmax = 2.16 cm³/s and V = 90.0 m/min (90.1 from the unrounded Qmax 2.1624).
    out = run(
        UNIT,
        operation=txt("turning"),
        powerConstantMetric=inp(2.32),
        feedFactor=inp(0.92),
        toolWearFactor=inp(1.30),
        machineEfficiency=inp(0.80),
        availableMotorPower=inp(7.5, "kW"),
        feedPerRevolution=inp(0.45, "mm"),
        depthOfCut=inp(3.2, "mm"),
    )
    assert round(out["maximumRemovalRate"] * 1e6, 2) == 2.16
    assert out["fullPowerCuttingSpeed"] / M_MIN == pytest.approx(90.0, abs=0.15)


def test_unit_power_drilling_and_errors():
    # Drilling 20 mm at 0.3 mm/rev, 600 rpm: Q = π·20²/4·0.3·600 mm³/min = 56549 mm³/min;
    # Pc = 2.0 kW/(cm³/s)·1.0·1.3·Q.
    out = run(
        UNIT,
        operation=txt("drilling"),
        powerConstantMetric=inp(2.0),
        feedFactor=inp(1.0),
        toolWearFactor=inp(1.3),
        diameter=inp(20, "mm"),
        feedPerRevolution=inp(0.3, "mm"),
        spindleSpeed=inp(600, "rpm"),
    )
    q = math.pi / 4 * 20**2 * 0.3 * 600 * 1e-9 / 60
    assert close(out["materialRemovalRate"], q)
    assert close(out["cuttingPower"], 2.0e9 * 1.3 * q)
    assert "motorPower" not in out
    base = {"operation": txt("turning"), "feedFactor": inp(1), "toolWearFactor": inp(1)}
    assert "one of them" in rejected(UNIT, **base)
    cut = {"feedPerRevolution": inp(0.3, "mm"), "depthOfCut": inp(2, "mm")}
    assert "machineEfficiency" in rejected(
        UNIT, powerConstantMetric=inp(1.7), availableMotorPower=inp(5, "kW"), **base, **cut
    )
    assert "availableMotorPower" in rejected(UNIT, powerConstantMetric=inp(1.7), **base, **cut)


# --- Taylor tool life and economics ----------------------------------------------------------


def test_taylor_fit_handbook_examples():
    # MH p. 1187: 110 m/min for 15 min and 65 m/min for 60 min: n = ln(110/65)/ln(60/15) = 0.38,
    # C = 110·15^0.38 = 308 m/min (307.4 with the unrounded n 0.3795).
    out = run(
        TAYLOR,
        testSpeed1=inp(110, "m/min"),
        testToolLife1=inp(15, "min"),
        testSpeed2=inp(65, "m/min"),
        testToolLife2=inp(60, "min"),
    )
    assert round(out["taylorExponent"], 2) == 0.38
    assert out["taylorConstant"] / M_MIN == pytest.approx(308, abs=1)
    # Example 8: 200 m/min at 45 min, 263 m/min at 15 min -> n = 0.25.
    out = run(
        TAYLOR,
        testSpeed1=inp(200, "m/min"),
        testToolLife1=inp(45, "min"),
        testSpeed2=inp(263, "m/min"),
        testToolLife2=inp(15, "min"),
        cuttingSpeed=inp(200, "m/min"),
    )
    assert round(out["taylorExponent"], 2) == 0.25
    assert close(out["toolLife"], 45 * 60)


def test_taylor_life_and_speed_from_constants():
    # n 0.25, C 400 m/min: T at 200 m/min = 2^4 = 16 min; V for 30 min = 400/30^0.25.
    out = run(
        TAYLOR,
        taylorExponent=inp(0.25),
        taylorConstant=inp(400, "m/min"),
        cuttingSpeed=inp(200, "m/min"),
        targetToolLife=inp(30, "min"),
    )
    assert close(out["toolLife"], 16 * 60)
    assert close(out["cuttingSpeedForToolLife"], 400 / 30**0.25 * M_MIN)
    # From a catalog point: 225 m/min for 15 min, n 0.3: C = 225·15^0.3, life in seconds input.
    out = run(
        TAYLOR,
        taylorExponent=inp(0.3),
        referenceSpeed=inp(225, "m/min"),
        referenceToolLife=inp(900, "s"),
        targetToolLife=inp(20, "min"),
    )
    assert close(out["taylorConstant"], 225 * 15**0.3 * M_MIN)
    assert close(out["cuttingSpeedForToolLife"], 225 * (15 / 20) ** 0.3 * M_MIN)


def test_taylor_input_errors():
    assert "taylorExponent" in rejected(TAYLOR, cuttingSpeed=inp(100, "m/min"))
    assert "taylorConstant" in rejected(TAYLOR, taylorExponent=inp(0.25))
    assert "cuttingSpeed" in rejected(
        TAYLOR, taylorExponent=inp(0.25), taylorConstant=inp(300, "m/min")
    )
    assert "below 1" in rejected(
        TAYLOR,
        taylorExponent=inp(1.2),
        taylorConstant=inp(300, "m/min"),
        targetToolLife=inp(1, "h"),
    )
    assert "shorter tool life" in rejected(
        TAYLOR,
        testSpeed1=inp(100, "m/min"),
        testToolLife1=inp(15, "min"),
        testSpeed2=inp(120, "m/min"),
        testToolLife2=inp(30, "min"),
    )
    assert "testToolLife2" in rejected(
        TAYLOR, testSpeed1=inp(100, "m/min"), testToolLife1=inp(15, "min")
    )


def test_economic_speed_handbook_examples():
    # MH Example 8: n from 200/45 and 263/15 (0.2493), TV = 4 min given: TE = 4·(1/n − 1) = 12 min,
    # VE = 263·(15/12)^0.25 = 278 m/min.
    out = run(
        ECON,
        testSpeed1=inp(200, "m/min"),
        testToolLife1=inp(45, "min"),
        testSpeed2=inp(263, "m/min"),
        testToolLife2=inp(15, "min"),
        equivalentToolingTime=inp(4, "min"),
    )
    assert round(out["economicToolLife"] / 60) == 12
    assert round(out["economicCuttingSpeed"] / M_MIN) == 278
    # Example 11: n 0.35, C 280 m/min, CE $6.00, TRPL 2.24 min, $50/h: TV = 2.24 + 60·6/50 = 9.44,
    # TE = 9.44·(1/0.35 − 1) = 17.5 min, VE = 280/17.5^0.35 = 103 m/min.
    out = run(
        ECON,
        taylorExponent=inp(0.35),
        taylorConstant=inp(280, "m/min"),
        toolChangeTime=inp(2.24, "min"),
        toolCostPerEdge=inp(6.00),
        machineRatePerHour=inp(50),
    )
    assert close(out["equivalentToolingTime"], 9.44 * 60)
    assert round(out["economicToolLife"] / 60, 1) == 17.5
    assert round(out["economicCuttingSpeed"] / M_MIN) == 103
    tp = 2.24 * (1 / 0.35 - 1)
    assert close(out["maximumProductionToolLife"], tp * 60)
    assert close(out["maximumProductionCuttingSpeed"], 280 / tp**0.35 * M_MIN)


def test_economic_speed_mpp_example():
    # MPP p. 315: insert $12 with 2 edges (Ct $6), tc 1 min, Co $1.4/min, n 0.25, 20 min at
    # 150 m/min: Vcc = 150·[(0.25/0.75)·(1.4·20/(1.4·1 + 6))]^0.25 = 159 m/min. The book prints
    # Vcp = 303 m/min; its formula gives 150·[(0.25/0.75)·20/1]^0.25 = 241 m/min (misprint).
    out = run(
        ECON,
        taylorExponent=inp(0.25),
        referenceSpeed=inp(150, "m/min"),
        referenceToolLife=inp(20, "min"),
        toolChangeTime=inp(1, "min"),
        insertPrice=inp(12),
        edgesPerInsert=inp(2),
        machineRatePerMinute=inp(1.4),
    )
    assert close(out["toolCostPerEdgeUsed"], 6)
    assert round(out["economicCuttingSpeed"] / M_MIN) == 159
    vcc = 150 * ((0.25 / 0.75) * (1.4 * 20 / (1.4 * 1 + 6))) ** 0.25
    assert close(out["economicCuttingSpeed"], vcc * M_MIN)
    assert round(out["maximumProductionCuttingSpeed"] / M_MIN) == 241
    # The same with $84/h gives the same speed.
    same = run(
        ECON,
        taylorExponent=inp(0.25),
        referenceSpeed=inp(150, "m/min"),
        referenceToolLife=inp(20, "min"),
        toolChangeTime=inp(60, "s"),
        toolCostPerEdge=inp(6),
        machineRatePerHour=inp(84),
    )
    assert close(same["economicCuttingSpeed"], vcc * M_MIN)


def test_economic_speed_input_errors():
    taylor = {"taylorExponent": inp(0.3), "taylorConstant": inp(300, "m/min")}
    assert "toolChangeTime" in rejected(ECON, **taylor)
    assert "machine rate" in rejected(
        ECON, toolChangeTime=inp(2, "min"), toolCostPerEdge=inp(5), **taylor
    )
    assert "not both" in rejected(
        ECON,
        toolChangeTime=inp(2, "min"),
        equivalentToolingTime=inp(5, "min"),
        toolCostPerEdge=inp(5),
        machineRatePerHour=inp(60),
        **taylor,
    )
    assert "edgesPerInsert" in rejected(
        ECON,
        toolChangeTime=inp(2, "min"),
        insertPrice=inp(10),
        machineRatePerHour=inp(60),
        **taylor,
    )


# --- roughness -------------------------------------------------------------------------------


def test_roughness_from_feed():
    # rε 0.4 mm, fn 0.22 mm: Ra = 0.22²/(32·0.4)·1000 = 3.781 µm, Rz = 15.125 µm; above 0.5·rε.
    out = run(ROUGH, noseRadius=inp(0.4, "mm"), feedPerRevolution=inp(0.22, "mm"))
    assert close(out["theoreticalRa"], 0.22**2 / (32 * 0.4) * 1e-3)
    assert close(out["theoreticalRz"], 0.22**2 / (8 * 0.4) * 1e-3)
    assert close(out["roughingFeedLimit"], 0.2e-3)
    assert out["feedCheck"] == "above roughing limit"
    out = run(ROUGH, noseRadius=inp(0.8, "mm"), feedPerRevolution=inp(0.004, "in"))
    assert close(out["theoreticalRa"], (0.004 * 25.4) ** 2 / (32 * 0.8) * 1e-3)
    assert out["feedCheck"] == "within roughing limit"


def test_roughness_feed_for_target():
    # rε 0.8 mm, Ra 1.6 µm: fn = √(32·0.8·1.6/1000) = 0.2024 mm (theory) and
    # 0.15·√(0.8·1.6) = 0.1697 mm (finishing rule); Rz 4 µm: fn = √(8·0.8·4/1000) = 0.16 mm,
    # close to the 0.15 mm of the source's Table 10.3.
    out = run(ROUGH, noseRadius=inp(0.8, "mm"), targetRa=inp(1.6, "um"), targetRz=inp(4, "µm"))
    assert close(out["feedForTargetRa"], math.sqrt(32 * 0.8 * 1.6 / 1000) * 1e-3)
    assert close(out["finishingFeedLimit"], 0.15 * math.sqrt(0.8 * 1.6) * 1e-3)
    assert close(out["feedForTargetRz"], 0.16e-3)
    # Round trip: the feed for a target Ra gives that Ra.
    back = run(ROUGH, noseRadius=inp(0.8, "mm"), feedPerRevolution=inp(out["feedForTargetRa"], "m"))
    assert close(back["theoreticalRa"], 1.6e-6)


def test_roughness_input_errors():
    assert "feedPerRevolution" in rejected(ROUGH, noseRadius=inp(0.4, "mm"))
    assert rejected(ROUGH, noseRadius=inp(0, "mm"), feedPerRevolution=inp(0.1, "mm"))
