"""Wall conduction, Q = U·A·ΔT and the LMTD of a heat exchanger, checked against the worked
examples of Hicks, Handbook of Mechanical Engineering Calculations (2nd ed.), and by hand."""

from __future__ import annotations

import math

import pytest

import mechcalc.formulas.heat_conduction  # noqa: F401 - registers the formulas
from mechcalc import engine

WALL = "fluid.wall-conduction.v1"
UADT = "fluid.overall-heat-transfer.v1"
LMTD = "fluid.heat-exchanger-lmtd.v1"
BTU_H = 1055.05585262 / 3600  # W
BTU_H_FT_F = BTU_H / 0.3048 * 1.8  # W/(m·K)
BTU_H_FT2_F = BTU_H / 0.3048**2 * 1.8  # W/(m²·K)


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
    return result


def f_to_k(f):
    return (f - 32) / 1.8 + 273.15


def test_wall_conduction_insulated_pipe_book_example():
    # Hicks pp. 11.62-11.65: 4 in bore, 1.5 in insulation k = 0.033 Btu/(h·ft·°F), outside film
    # 4.0 Btu/(h·ft²·°F), 342 °F inside surface, 20 °F air, per foot of pipe.
    # R_ins = ln(7/4)/(2π·0.033) = 2.69896, R_film = 1/(4·π·7/12) = 0.136418 (h·ft·°F/Btu);
    # q = 322/2.83538 = 113.57 Btu/(h·ft) (book 113), ts = 20 + 113.57·0.136418 = 35.49 °F (book 35).
    out = run(
        WALL,
        geometry=txt("cylinder"),
        layer1Thickness=inp(1.5, "in"),
        layer1Conductivity=inp(0.033, "BTU/(h·ft·°F)"),
        innerDiameter=inp(4, "in"),
        length=inp(1, "ft"),
        insideTemperature=inp(342, "°F"),
        outsideTemperature=inp(20, "°F"),
        outsideFilmCoefficient=inp(4.0, "BTU/(h·ft²·°F)"),
    )
    r_ins = math.log(7 / 4) / (2 * math.pi * 0.033)
    r_film = 1 / (4.0 * math.pi * 7 / 12)
    q_btu = 322 / (r_ins + r_film)
    assert math.isclose(out["heatFlow"] / BTU_H, q_btu, rel_tol=1e-9)
    assert math.isclose(out["heatFlow"] / BTU_H, 113, rel_tol=0.006)
    assert math.isclose(out["outsideSurfaceTemperature"], f_to_k(20 + q_btu * r_film), rel_tol=1e-9)
    assert abs(out["outsideSurfaceTemperature"] - f_to_k(35)) < 0.6 / 1.8
    assert math.isclose(out["outerDiameter"], 7 * 0.0254)
    assert out["heatFlowDirection"] == "inside to outside"
    assert "insideSurfaceTemperature" not in out


def test_wall_conduction_plane_and_composite_by_hand():
    # Single plane layer: Q = k·A·ΔT/t = 0.7 × 10 × 20 / 0.2 = 700 W.
    out = run(
        WALL,
        geometry=txt("plane"),
        layer1Thickness=inp(0.2, "m"),
        layer1Conductivity=inp(0.7, "W/(m·K)"),
        area=inp(10, "m²"),
        insideTemperature=inp(20, "°C"),
        outsideTemperature=inp(0, "°C"),
    )
    assert math.isclose(out["heatFlow"], 700)
    assert math.isclose(out["overallHeatTransferCoefficient"], 3.5)
    # Two layers with films, A = 2 m²: R = (1/8 + 0.1/0.7 + 0.05/0.04 + 1/25)/2
    # = 1.557857/2 = 0.778929 K/W; Q = 30/0.778929 = 38.514 W.
    out = run(
        WALL,
        geometry=txt("plane"),
        layer1Thickness=inp(100, "mm"),
        layer1Conductivity=inp(0.7, "W/(m·K)"),
        layer2Thickness=inp(50, "mm"),
        layer2Conductivity=inp(0.04, "W/(m·K)"),
        area=inp(2, "m²"),
        insideTemperature=inp(25, "°C"),
        outsideTemperature=inp(-5, "°C"),
        insideFilmCoefficient=inp(8, "W/(m²·K)"),
        outsideFilmCoefficient=inp(25, "W/(m²·K)"),
    )
    r = [1 / 16, 0.1 / 1.4, 0.05 / 0.08, 1 / 50]
    q = 30 / sum(r)
    assert math.isclose(out["heatFlow"], q)
    assert math.isclose(out["overallHeatTransferCoefficient"], 1 / (sum(r) * 2))
    assert math.isclose(out["insideSurfaceTemperature"], 298.15 - q * r[0])
    assert math.isclose(out["interface1Temperature"], 298.15 - q * (r[0] + r[1]))
    assert math.isclose(out["outsideSurfaceTemperature"], 268.15 + q * r[3])
    assert "interface2Temperature" not in out


def test_wall_conduction_units_and_direction():
    # Steel pipe 50 mm bore, 5 mm wall (k 45) with 30 mm insulation (k 0.04), 10 m long,
    # outside 150 °C, inside 20 °C: heat flows inward. R1 = ln(30/25)/(2π·45·10),
    # R2 = ln(60/30)/(2π·0.04·10), Q = 130/(R1 + R2).
    out = run(
        WALL,
        geometry=txt("cylinder"),
        layer1Thickness=inp(5, "mm"),
        layer1Conductivity=inp(45, "W/(m·K)"),
        layer2Thickness=inp(30, "mm"),
        layer2Conductivity=inp(0.04, "W/(m·K)"),
        innerDiameter=inp(50, "mm"),
        length=inp(10, "m"),
        insideTemperature=inp(20, "°C"),
        outsideTemperature=inp(150, "°C"),
    )
    r1 = math.log(30 / 25) / (2 * math.pi * 45 * 10)
    r2 = math.log(60 / 30) / (2 * math.pi * 0.04 * 10)
    q = 130 / (r1 + r2)
    assert math.isclose(out["heatFlow"], q)
    assert out["heatFlowDirection"] == "outside to inside"
    assert math.isclose(out["interface1Temperature"], 293.15 + q * r1)
    assert math.isclose(
        out["overallHeatTransferCoefficient"], 1 / ((r1 + r2) * math.pi * 0.12 * 10)
    )


def test_wall_conduction_input_errors():
    base = {
        "layer1Thickness": inp(10, "mm"),
        "layer1Conductivity": inp(1, "W/(m·K)"),
        "insideTemperature": inp(50, "°C"),
        "outsideTemperature": inp(20, "°C"),
    }
    assert "area" in rejected(WALL, geometry=txt("plane"), **base)["message"]
    rejected(WALL, geometry=txt("cylinder"), area=inp(1, "m²"), **base)
    rejected(WALL, geometry=txt("plane"), area=inp(1, "m²"), layer2Thickness=inp(5, "mm"), **base)  # fmt: skip
    rejected(
        WALL,
        geometry=txt("plane"),
        area=inp(1, "m²"),
        layer3Thickness=inp(5, "mm"),
        layer3Conductivity=inp(1, "W/(m·K)"),
        **base,
    )
    rejected(
        WALL,
        geometry=txt("plane"),
        area=inp(1, "m²"),
        **{**base, "outsideTemperature": inp(50, "°C")},
    )
    rejected(WALL, geometry=txt("sphere"), area=inp(1, "m²"), **base)


def test_overall_heat_transfer_window_book_example():
    # Hicks p. 16.54: double glass, U = 0.45 Btu/(h·ft²·°F), 928 ft², 70 °F: 29,232 Btu/h
    # (printed 29,200).
    out = run(
        UADT,
        overallHeatTransferCoefficient=inp(0.45, "BTU/(h·ft²·°F)"),
        area=inp(928, "ft²"),
        temperatureDifference=inp(70, "Δ°F"),
    )
    assert math.isclose(out["heatFlow"] / BTU_H, 0.45 * 928 * 70, rel_tol=1e-9)
    assert math.isclose(out["heatFlow"] / BTU_H, 29200, rel_tol=0.002)


def test_overall_heat_transfer_from_temperatures_and_errors():
    # 1.2 W/(m²·K) × 2.5 m² × (20 - (-10)) K = 90 W, given as 0.09 kW of temperatures in °C.
    out = run(
        UADT,
        overallHeatTransferCoefficient=inp(1.2, "W/(m²·K)"),
        area=inp(2.5, "m²"),
        hotTemperature=inp(20, "°C"),
        coldTemperature=inp(-10, "°C"),
    )
    assert math.isclose(out["heatFlow"], 90)
    assert math.isclose(out["temperatureDifferenceUsed"], 30)
    rejected(UADT, overallHeatTransferCoefficient=inp(1, "W/(m²·K)"), area=inp(1, "m²"))
    rejected(
        UADT,
        overallHeatTransferCoefficient=inp(1, "W/(m²·K)"),
        area=inp(1, "m²"),
        hotTemperature=inp(10, "°C"),
        coldTemperature=inp(20, "°C"),
    )


def test_lmtd_parallel_flow_heater_book_example():
    # Hicks pp. 11.4-11.6: steam at 382 °F, oil 60 to 120 °F, parallel flow; G = 322, L = 262,
    # LMTD = 60/ln(322/262) = 290.97 °F (printed 290); U = 25 Btu/(h·ft²·°F),
    # Q = 1,350,000 Btu/h: A = 1.35e6/(25 × 290.97) = 185.6 ft² (printed 186.4 with LMTD 290).
    out = run(
        LMTD,
        flowArrangement=txt("parallel-flow"),
        hotInletTemperature=inp(382, "°F"),
        hotOutletTemperature=inp(382, "°F"),
        coldInletTemperature=inp(60, "°F"),
        coldOutletTemperature=inp(120, "°F"),
        overallHeatTransferCoefficient=inp(25, "BTU/(h·ft²·°F)"),
        heatDuty=inp(1350000, "BTU/h"),
    )
    lmtd_f = 60 / math.log(322 / 262)
    assert math.isclose(out["logMeanTemperatureDifference"] * 1.8, lmtd_f, rel_tol=1e-9)
    assert math.isclose(lmtd_f, 290, rel_tol=0.004)
    area_ft2 = out["requiredHeatTransferArea"] / 0.3048**2
    assert math.isclose(area_ft2, 1.35e6 / (25 * lmtd_f), rel_tol=1e-9)
    assert math.isclose(area_ft2, 186.4, rel_tol=0.005)
    assert math.isclose(out["effectivenessParameterP"], 60 / 322)


def test_lmtd_counterflow_with_correction_book_example():
    # Hicks pp. 11.6-11.7: T1 300, T2 250, t1 100, t2 230 °F; G = 150, L = 70, LMTD = 104.97 °F
    # (printed 105), P = 0.65, R = 0.385, F = 0.90 -> 94.5 °F.
    out = run(
        LMTD,
        flowArrangement=txt("counterflow"),
        hotInletTemperature=inp(300, "°F"),
        hotOutletTemperature=inp(250, "°F"),
        coldInletTemperature=inp(100, "°F"),
        coldOutletTemperature=inp(230, "°F"),
        correctionFactor=inp(0.90),
    )
    lmtd_f = 80 / math.log(150 / 70)
    assert math.isclose(out["logMeanTemperatureDifference"] * 1.8, lmtd_f, rel_tol=1e-9)
    assert round(lmtd_f) == 105
    assert math.isclose(out["correctedMeanTemperatureDifference"] * 1.8, 94.5, rel_tol=0.001)
    assert math.isclose(out["effectivenessParameterP"], 0.65)
    assert math.isclose(out["capacityRatioR"], 50 / 130)
    # Duty of 2 m² at U = 500 W/(m²·K): Q = 500 × 2 × 0.9 × LMTD.
    out = run(
        LMTD,
        flowArrangement=txt("counterflow"),
        hotInletTemperature=inp(300, "°F"),
        hotOutletTemperature=inp(250, "°F"),
        coldInletTemperature=inp(100, "°F"),
        coldOutletTemperature=inp(230, "°F"),
        correctionFactor=inp(0.90),
        overallHeatTransferCoefficient=inp(0.5, "kW/(m²·K)"),
        heatTransferArea=inp(2, "m²"),
    )
    assert math.isclose(out["heatDutyFromArea"], 500 * 2 * 0.9 * lmtd_f / 1.8)


@pytest.mark.parametrize(
    "temps",
    [
        (80, 60, 20, 70),  # parallel flow: cold outlet above hot outlet
        (60, 80, 20, 40),  # hot fluid warming
    ],
)
def test_lmtd_input_errors(temps):
    hot_in, hot_out, cold_in, cold_out = temps
    rejected(
        LMTD,
        flowArrangement=txt("parallel-flow"),
        hotInletTemperature=inp(hot_in, "°C"),
        hotOutletTemperature=inp(hot_out, "°C"),
        coldInletTemperature=inp(cold_in, "°C"),
        coldOutletTemperature=inp(cold_out, "°C"),
    )
    rejected(
        LMTD,
        flowArrangement=txt("counterflow"),
        hotInletTemperature=inp(90, "°C"),
        hotOutletTemperature=inp(50, "°C"),
        coldInletTemperature=inp(20, "°C"),
        coldOutletTemperature=inp(40, "°C"),
        heatDuty=inp(10, "kW"),
    )
