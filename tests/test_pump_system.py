"""Pump affinity laws, specific speed, NPSHa and water hammer, checked against the worked
examples of Hicks, Handbook of Mechanical Engineering Calculations (2nd ed.), and by hand."""

from __future__ import annotations

import math

import mechcalc.formulas.pump_system  # noqa: F401 - registers the formulas
from mechcalc import engine

AFFINITY = "fluid.pump-affinity.v1"
NS = "fluid.pump-specific-speed.v1"
NPSH = "fluid.npsh-available.v1"
HAMMER = "fluid.water-hammer-surge.v1"
GPM = 0.003785411784 / 60
HP = 745.6998715822702
FT = 0.3048
PSI = 6894.757293168361
LB_FT3 = 0.45359237 / FT**3
G0 = 9.80665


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
    return result["message"]


def test_pump_affinity_speed_and_trim_book_example():
    # Hicks pp. 7.16-7.17: 3000 gpm, 200 ft, 175 hp at 1800 rpm.
    reference = dict(
        referenceFlow=inp(3000, "gpm"), referenceHead=inp(200, "ft"), referencePower=inp(175, "hp")
    )
    # 1800 -> 1200 rpm: 2000 gpm, 200·(2/3)² = 88.9 ft, 175·(2/3)³ = 51.85 hp.
    out = run(AFFINITY, referenceSpeed=inp(1800, "rpm"), newSpeed=inp(1200, "rpm"), **reference)
    assert math.isclose(out["newFlow"] / GPM, 2000)
    assert math.isclose(out["newHead"] / FT, 88.9, rel_tol=0.001)
    assert math.isclose(out["newPower"] / HP, 51.8, rel_tol=0.002)
    # Trim 12 -> 10 in at 1800 rpm: 2500 gpm, 138.9 ft (printed 138.8), 101.3 hp (printed 101.2).
    out = run(
        AFFINITY,
        referenceImpellerDiameter=inp(12, "in"),
        newImpellerDiameter=inp(10, "in"),
        diameterLaw=txt("impeller-trim"),
        **reference,
    )
    assert math.isclose(out["newFlow"] / GPM, 2500)
    assert math.isclose(out["newHead"] / FT, 138.8, rel_tol=0.001)
    assert math.isclose(out["newPower"] / HP, 101.2, rel_tol=0.001)
    assert math.isclose(out["speedRatio"], 1)


def test_pump_affinity_geometric_similarity_book_example():
    # Hicks pp. 7.17-7.18: model 500 gpm, 350 ft, NPSHr 10 ft, 55 hp at 3500 rpm, 10.5 in.
    model = dict(
        referenceSpeed=inp(3500, "rpm"),
        referenceFlow=inp(500, "gpm"),
        referenceHead=inp(350, "ft"),
        referenceNpshRequired=inp(10, "ft"),
        referencePower=inp(55, "hp"),
    )
    # Model at 1750 rpm: 250 gpm, 87.5 ft, 2.5 ft, 55/8 = 6.875 hp (printed 6.9). The power uses
    # Kn³; the book's printed Kn⁵ would give 1.7 hp, not its own 6.9.
    out = run(AFFINITY, newSpeed=inp(1750, "rpm"), **model)
    assert math.isclose(out["newFlow"] / GPM, 250)
    assert math.isclose(out["newHead"] / FT, 87.5)
    assert math.isclose(out["newNpshRequired"] / FT, 2.5)
    assert math.isclose(out["newPower"] / HP, 6.875)
    # Prototype 20 in at 1170 rpm: Kd = 1.90476, Kn = 0.334286; Q = Kd³·Kn·500 = 1155.1 gpm,
    # H = 141.90 ft, NPSHr = 4.054 ft, P = Kd⁵·Kn³·55 = 51.51 hp (printed 1158, 142.5, 4.06 and
    # 51.8 from Kd and Kn rounded to 1.905 and 0.335).
    out = run(
        AFFINITY,
        newSpeed=inp(1170, "rpm"),
        referenceImpellerDiameter=inp(10.5, "in"),
        newImpellerDiameter=inp(20, "in"),
        diameterLaw=txt("geometric-similarity"),
        **model,
    )
    kd, kn = 20 / 10.5, 1170 / 3500
    assert math.isclose(out["newFlow"] / GPM, kd**3 * kn * 500)
    assert math.isclose(out["newPower"] / HP, kd**5 * kn**3 * 55)
    for name, unit, printed in [
        ("newFlow", GPM, 1158),
        ("newHead", FT, 142.5),
        ("newNpshRequired", FT, 4.06),
        ("newPower", HP, 51.8),
    ]:
        assert math.isclose(out[name] / unit, printed, rel_tol=0.006), name


def test_pump_affinity_units_and_errors():
    # 30 m³/h, 25 m, 3 kW at 2900 rpm slowed to 2400 rpm by an inverter:
    # Q = 30·2400/2900 = 24.83 m³/h, H = 25·(24/29)² = 17.12 m, P = 3·(24/29)³ = 1.700 kW.
    out = run(
        AFFINITY,
        referenceSpeed=inp(2900, "rpm"),
        newSpeed=inp(2400, "rpm"),
        referenceFlow=inp(30, "m³/h"),
        referenceHead=inp(25000, "mm"),
        referencePower=inp(3, "kW"),
    )
    r = 24 / 29
    assert math.isclose(out["newFlow"], 30 / 3600 * r)
    assert math.isclose(out["newHead"], 25 * r**2)
    assert math.isclose(out["newPower"], 3000 * r**3)
    assert "newNpshRequired" not in out
    assert "diameterLaw" in rejected(
        AFFINITY,
        referenceImpellerDiameter=inp(200, "mm"),
        newImpellerDiameter=inp(180, "mm"),
        referenceFlow=inp(30, "m³/h"),
    )
    rejected(AFFINITY, referenceFlow=inp(30, "m³/h"))
    rejected(AFFINITY, referenceSpeed=inp(2900, "rpm"), newSpeed=inp(2400, "rpm"))
    rejected(AFFINITY, referenceSpeed=inp(2900, "rpm"), referenceFlow=inp(30, "m³/h"))
    rejected(
        AFFINITY,
        referenceImpellerDiameter=inp(200, "mm"),
        newImpellerDiameter=inp(180, "mm"),
        diameterLaw=txt("impeller-trim"),
        referenceNpshRequired=inp(3, "m"),
    )


def test_pump_specific_speed_book_example():
    # Hicks p. 7.18, model pump: Ns = 3500·√500/350^0.75 = 967 (printed 965),
    # S = 3500·√500/10^0.75 = 13,917 (printed 13,900).
    out = run(
        NS,
        speed=inp(3500, "rpm"),
        flow=inp(500, "gpm"),
        head=inp(350, "ft"),
        npshRequired=inp(10, "ft"),
    )
    assert math.isclose(out["specificSpeedUS"], 3500 * math.sqrt(500) / 350**0.75)
    assert math.isclose(out["specificSpeedUS"], 965, rel_tol=0.003)
    assert math.isclose(out["suctionSpecificSpeedUS"], 13900, rel_tol=0.002)
    # Metric nq = Ns/51.65 for the same point.
    assert math.isclose(out["specificSpeedUS"] / out["specificSpeedMetric"], 51.65, rel_tol=0.001)


def test_pump_specific_speed_metric_and_errors():
    # 1450 rpm, 0.05 m³/s, 20 m: nq = 1450·√0.05/20^0.75 = 30.66;
    # ω·√Q/(gH)^0.75 = 151.84·0.22361/(196.13)^0.75 = 0.5615.
    out = run(NS, speed=inp(1450, "rpm"), flow=inp(180, "m³/h"), head=inp(20, "m"))
    assert math.isclose(out["specificSpeedMetric"], 1450 * math.sqrt(0.05) / 20**0.75)
    omega = 1450 * 2 * math.pi / 60
    assert math.isclose(
        out["specificSpeedDimensionless"], omega * math.sqrt(0.05) / (G0 * 20) ** 0.75
    )
    assert "suctionSpecificSpeedUS" not in out
    rejected(NS, speed=inp(1450, "rpm"), flow=inp(180, "m³/h"), head=inp(0, "m"))


def test_npsh_available_hot_well_book_example():
    # Hicks p. 7.41: 2.0 inHg absolute on the hot well, level 10 ft above the pump, 5 ft of
    # cold-water friction (60 inH₂O), 100 °F water at 62.0 lb/ft³ with 0.949 psia vapor pressure.
    # Friction 5.03 ft and vapor 2.204 ft as printed. The surface head is
    # 2.0 × 1.133 × 62.4/62.0 = 2.28 ft (the book prints 2.24, an arithmetic slip), so
    # NPSHa = 2.28 + 10 - 5.03 - 2.204 = 5.04 ft (printed 5.01).
    out = run(
        NPSH,
        surfacePressure=inp(2.0, "inHg(a)"),
        vaporPressure=inp(0.949, "psia"),
        liquidDensity=inp(62.0, "lb/ft³"),
        liquidLevelAbovePump=inp(10, "ft"),
        suctionPressureLoss=inp(60, "inH₂O(d)"),
    )
    assert math.isclose(out["suctionLossHead"] / FT, 5.03, rel_tol=0.002)
    assert math.isclose(out["vaporPressureHead"] / FT, 2.204, rel_tol=0.001)
    assert math.isclose(out["surfacePressureHead"] / FT, 2.0 * 1.133 * 62.4 / 62.0, rel_tol=0.001)
    weight = 62.0 * LB_FT3 * G0
    expected = (2.0 * 3386.389 - 0.949 * PSI) / weight + 10 * FT - 60 * 249.08891 / weight
    assert math.isclose(out["npshAvailable"], expected)
    assert math.isclose(out["npshAvailable"] / FT, 5.01, rel_tol=0.01)


def test_npsh_available_lift_and_margin():
    # Open tank at 101.325 kPa, water 998 kg/m³ at 20 °C (p_v 2.339 kPa), 3 m suction lift,
    # 0.8 m loss: NPSHa = (101325 - 2339)/(998·g) - 3 - 0.8 = 6.3137 m; NPSHr 4 m.
    out = run(
        NPSH,
        surfacePressure=inp(101.325, "kPa(a)"),
        vaporPressure=inp(2.339, "kPa(a)"),
        liquidDensity=inp(998, "kg/m³"),
        liquidLevelAbovePump=inp(-3000, "mm"),
        suctionHeadLoss=inp(0.8, "m"),
        npshRequired=inp(4, "m"),
    )
    npsha = (101325 - 2339) / (998 * G0) - 3.8
    assert math.isclose(out["npshAvailable"], npsha)
    assert math.isclose(out["npshMargin"], npsha - 4)
    assert out["npshVerdict"] == "above NPSHr"


def test_npsh_available_input_errors():
    base = dict(
        surfacePressure=inp(101.325, "kPa(a)"),
        vaporPressure=inp(2.339, "kPa(a)"),
        liquidDensity=inp(998, "kg/m³"),
        liquidLevelAbovePump=inp(1, "m"),
    )
    assert "suctionHeadLoss" in rejected(NPSH, **base)
    rejected(NPSH, **base, suctionHeadLoss=inp(1, "m"), suctionPressureLoss=inp(5, "kPa(d)"))
    rejected(NPSH, **{**base, "surfacePressure": inp(0, "kPa(g)")}, suctionHeadLoss=inp(1, "m"))


def _oil_line(**extra):
    return dict(
        liquidDensity=inp(52, "lb/ft³"),
        bulkModulus=inp(250000, "psi"),
        innerDiameter=inp(1.402, "in"),
        volumetricFlow=inp(40, "gpm"),
        **extra,
    )


def test_water_hammer_oil_line_book_example():
    # Hicks pp. 8.2-8.4: a = 4228 ft/s, 2L/a = 0.0189 s, period 0.0378 s, V = 8.3 ft/s,
    # Δp = 393.5 psi with V rounded to 8.3 (394.4 psi with V = 8.313), p_max = 893.5 psia.
    out = run(
        HAMMER,
        **_oil_line(
            pipeElasticModulus=inp(29e6, "psi"),
            wallThickness=inp(0.049, "in"),
            pipeLength=inp(40, "ft"),
            closureTime=inp(15, "ms"),
            initialPressure=inp(500, "psia"),
        ),
    )
    assert math.isclose(out["waveSpeed"] / FT, 4228, rel_tol=0.001)
    assert math.isclose(out["flowVelocity"] / FT, 8.3, rel_tol=0.002)
    assert math.isclose(out["reflectionTime"], 0.0189, rel_tol=0.002)
    assert math.isclose(out["wavePeriod"], 0.0378, rel_tol=0.002)
    assert math.isclose(out["surgePressure"] / PSI, 393.5, rel_tol=0.003)
    rho = 52 * LB_FT3
    assert math.isclose(out["surgePressure"], rho * out["waveSpeed"] * out["flowVelocity"])
    assert math.isclose(out["maximumPressure"] / PSI, 893.5, rel_tol=0.002)
    assert out["closureType"].startswith("rapid")


def test_water_hammer_material_and_fluid_variants():
    # Aluminum pipe E = 10.7e6 psi: a = 3655 ft/s (printed). Water K = 300,000 psi,
    # 62.42 lb/ft³ in the stainless pipe: a = 4147 ft/s (printed).
    out = run(
        HAMMER,
        **_oil_line(pipeElasticModulus=inp(10.7e6, "psi"), wallThickness=inp(0.049, "in")),
    )
    assert math.isclose(out["waveSpeed"] / FT, 3655, rel_tol=0.001)
    out = run(
        HAMMER,
        liquidDensity=inp(62.42, "lb/ft³"),
        bulkModulus=inp(300000, "psi"),
        innerDiameter=inp(1.402, "in"),
        flowVelocity=inp(8.3, "ft/s"),
        pipeElasticModulus=inp(29e6, "psi"),
        wallThickness=inp(0.049, "in"),
    )
    assert math.isclose(out["waveSpeed"] / FT, 4147, rel_tol=0.001)
    assert math.isclose(out["surgePressure"] / PSI, 463.4, rel_tol=0.002)


def test_water_hammer_slow_closure_and_errors():
    # Rigid pipe, water 1000 kg/m³, K = 2.2 GPa: a = √(2.2e6) = 1483.2 m/s; V = 2 m/s gives
    # Δp = 2.966 MPa; 100 m line: 2L/a = 0.1348 s, so a 0.5 s closure is slow.
    out = run(
        HAMMER,
        liquidDensity=inp(1000, "kg/m³"),
        bulkModulus=inp(2.2, "GPa"),
        innerDiameter=inp(50, "mm"),
        flowVelocity=inp(2, "m/s"),
        pipeLength=inp(100, "m"),
        closureTime=inp(0.5, "s"),
        initialPressure=inp(0.5, "MPa(g)"),
    )
    assert math.isclose(out["waveSpeed"], math.sqrt(2.2e6))
    assert math.isclose(out["surgePressure"], 1000 * math.sqrt(2.2e6) * 2)
    assert out["closureType"].startswith("slow")
    assert math.isclose(out["maximumPressure"], 0.5e6 + 1000 * math.sqrt(2.2e6) * 2)
    base = dict(
        liquidDensity=inp(1000, "kg/m³"),
        bulkModulus=inp(2.2, "GPa"),
        innerDiameter=inp(50, "mm"),
    )
    rejected(HAMMER, **base)
    rejected(HAMMER, **base, flowVelocity=inp(2, "m/s"), wallThickness=inp(3, "mm"))
    rejected(HAMMER, **base, flowVelocity=inp(2, "m/s"), closureTime=inp(0.1, "s"))
