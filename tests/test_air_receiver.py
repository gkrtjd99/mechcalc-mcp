"""Compressed-air receiver sizing, checked against the worked examples of Hicks, Handbook of
Mechanical Engineering Calculations (2nd ed.), section 9, and by hand."""

from __future__ import annotations

import math

import mechcalc.formulas.air_receiver  # noqa: F401 - registers the formula
from mechcalc import engine

RECEIVER = "pneumatic.receiver-sizing.v1"
FT3 = 0.028316846592
CFM = FT3 / 60
PSI = 6894.757293168361


def inp(value, unit="1"):
    return {"value": value, "unit": unit, "source": "user_message"}


def run(**inputs):
    result = engine.evaluate(RECEIVER, inputs)
    assert result["status"] == "ok", result
    return {name: out["value"] for name, out in result["artifact"]["outputs"].items()}


def rejected(**inputs):
    result = engine.evaluate(RECEIVER, inputs)
    assert result["status"] == "error", result
    return result["message"]


BOOK_ATMOSPHERE = inp(14.7, "psia")


def test_receiver_minimum_volume_and_pump_up_book_example():
    # Hicks pp. 9.24-9.25: 800 cfm displacement, 14.7 to 120 psia: V_min = 800 × 14.7/120 =
    # 98 ft³ (printed 97 there, 98 on p. 9.26). 300 ft³ from 80 to 120 psia at e = 0.68:
    # t = 300 × 40/(14.7 × 800 × 0.68) = 1.5006 min (printed 1.5).
    out = run(
        atmosphericPressure=BOOK_ATMOSPHERE,
        compressorDisplacement=inp(800, "cfm"),
        volumetricEfficiency=inp(0.68),
        compressorDischargePressure=inp(120, "psia"),
        receiverVolume=inp(300, "ft³"),
        upperPressure=inp(120, "psia"),
        lowerPressure=inp(80, "psia"),
    )
    assert math.isclose(out["minimumReceiverVolume"] / FT3, 98, rel_tol=1e-9)
    assert math.isclose(out["pumpUpTime"] / 60, 300 * 40 / (14.7 * 800 * 0.68), rel_tol=1e-9)
    assert math.isclose(out["pumpUpTime"] / 60, 1.5, rel_tol=0.001)
    # p. 9.26 with the 14.7 factor its own formula omits: 150 ft³, 60 to 120 psia, 800 cfm,
    # e = 0.85: 150 × 60/(14.7 × 800 × 0.85) = 0.900 min, not the printed 13.22 min.
    out = run(
        atmosphericPressure=BOOK_ATMOSPHERE,
        compressorDisplacement=inp(800, "cfm"),
        volumetricEfficiency=inp(0.85),
        receiverVolume=inp(150, "ft³"),
        upperPressure=inp(120, "psia"),
        lowerPressure=inp(60, "psia"),
    )
    assert math.isclose(out["pumpUpTime"] / 60, 0.900, rel_tol=0.001)


def test_receiver_supply_time_book_example_corrected():
    # Hicks p. 9.25: 300 ft³ from 120 to 85 psia at 10 cfm of free air:
    # t_s = 300 × 35/(10 × 14.7) = 71.4 min. The book prints 7.15 min with c·p_a written 1.47;
    # its own 81.5 min for a fall to 80 psia (300 × 40/147 = 81.6) confirms 147.
    out = run(
        atmosphericPressure=BOOK_ATMOSPHERE,
        receiverVolume=inp(300, "ft³"),
        upperPressure=inp(120, "psia"),
        lowerPressure=inp(85, "psia"),
        airDemand=inp(10, "cfm"),
    )
    assert math.isclose(out["supplyTime"] / 60, 300 * 35 / 147, rel_tol=1e-9)
    assert math.isclose(out["supplyTime"] / 60, 71.4, rel_tol=0.001)
    out = run(
        atmosphericPressure=BOOK_ATMOSPHERE,
        receiverVolume=inp(300, "ft³"),
        upperPressure=inp(120, "psia"),
        lowerPressure=inp(80, "psia"),
        airDemand=inp(10, "cfm"),
    )
    assert math.isclose(out["supplyTime"] / 60, 81.5, rel_tol=0.002)
    assert "pumpUpTime" not in out


def test_receiver_units_and_required_volume():
    # Standard atmosphere by default. 500 L tank, switch band 6 to 8 bar(g), compressor
    # 400 L/min free air, demand 250 L/min:
    # pump-up = 0.5 × 2e5/(101325 × 400e-3/60) = 148.04 s; supply = 0.5 × 2e5/(101325 × 250e-3/60)
    # = 236.86 s. For 10 min of supply: V = 600 × (250e-3/60) × 101325/2e5 = 1.2666 m³.
    out = run(
        compressorFreeAirDelivery=inp(400, "L/min"),
        compressorDischargePressure=inp(8, "bar(g)"),
        receiverVolume=inp(500, "L"),
        upperPressure=inp(8, "bar(g)"),
        lowerPressure=inp(6, "bar(g)"),
        airDemand=inp(250, "L/min"),
        supplyDuration=inp(10, "min"),
    )
    q_in, q_out = 0.4 / 60, 0.25 / 60
    assert math.isclose(out["pumpUpTime"], 0.5 * 2e5 / (101325 * q_in))
    assert math.isclose(out["supplyTime"], 0.5 * 2e5 / (101325 * q_out))
    assert math.isclose(out["requiredReceiverVolume"], 600 * q_out * 101325 / 2e5)
    # V_min = 0.4 m³/min × 1 min × 101325/(8e5 + 101325) = 0.04497 m³.
    assert math.isclose(out["minimumReceiverVolume"], 0.4 * 101325 / 901325)
    # A gauge lower and an absolute upper pressure are combined through the atmosphere.
    mixed = run(
        compressorFreeAirDelivery=inp(400, "L/min"),
        receiverVolume=inp(500, "L"),
        upperPressure=inp(901.325, "kPa(a)"),
        lowerPressure=inp(6, "bar(g)"),
    )
    assert math.isclose(mixed["pumpUpTime"], out["pumpUpTime"])


def test_receiver_input_errors():
    assert "Nothing to calculate" in rejected(receiverVolume=inp(500, "L"))
    rejected(receiverVolume=inp(500, "L"), upperPressure=inp(8, "bar(g)"))
    rejected(
        receiverVolume=inp(500, "L"),
        upperPressure=inp(6, "bar(g)"),
        lowerPressure=inp(8, "bar(g)"),
        airDemand=inp(100, "L/min"),
    )
    rejected(compressorDisplacement=inp(800, "cfm"), compressorDischargePressure=inp(8, "bar(g)"))
    rejected(
        compressorFreeAirDelivery=inp(400, "L/min"),
        volumetricEfficiency=inp(0.8),
        compressorDischargePressure=inp(8, "bar(g)"),
    )
    rejected(supplyDuration=inp(5, "min"), airDemand=inp(100, "L/min"))
