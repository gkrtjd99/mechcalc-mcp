"""ISO 286 fit limits, ISO 898-1 bolt property classes and water and air properties. Published
values are copied from the cited documents; cross-checks use the standards' own formulas and
physical laws, so a transcription slip in a table shows up as a disagreement."""

from __future__ import annotations

import math

import pytest

from mechcalc import mcp_server, standards
from mechcalc.formulas import fluid_properties as fluid
from mechcalc.formulas import iso286_fits as iso

FIT = "fit.iso286-fit-limits.v1"
PROPS = "fluid.water-air-properties.v1"


def fit(size: str, hole: str, shaft: str) -> dict:
    return mcp_server.calculate(FIT, {"nominalSize": size, "holeClass": hole, "shaftClass": shaft})


def um(result: dict, name: str) -> float:
    return round(result["exact"][name]["value"] * 1e6, 6)


def limits(result: dict) -> tuple[float, float, float, float]:
    names = ("holeUpperDeviation", "holeLowerDeviation")
    names += ("shaftUpperDeviation", "shaftLowerDeviation")
    return tuple(um(result, n) for n in names)


# --- ISO 286 fits ---------------------------------------------------------------------------


def test_published_fit_limits_at_50_mm():
    # ISO 286-2: H7 +25/0, p6 +42/+26, g6 -9/-25, k6 +18/+2 at 30-50 mm.
    p6 = fit("50 mm", "H7", "p6")
    assert limits(p6) == (25, 0, 42, 26)
    assert (um(p6, "maximumInterference"), um(p6, "minimumInterference")) == (42, 1)
    assert p6["results"]["fitType"] == "interference"
    g6 = fit("50 mm", "H7", "g6")
    assert limits(g6) == (25, 0, -9, -25)
    assert (um(g6, "maximumClearance"), um(g6, "minimumClearance")) == (50, 9)
    assert g6["results"]["fitType"] == "clearance"
    k6 = fit("50 mm", "H7", "k6")
    assert limits(k6) == (25, 0, 18, 2)
    assert (um(k6, "maximumClearance"), um(k6, "maximumInterference")) == (23, 18)
    assert k6["results"]["fitType"] == "transition"


@pytest.mark.parametrize(
    ("size", "tolerance_class", "upper", "lower"),
    [
        # ISO 286-2 (IS 919-2) Tables 7 to 10 (holes) and 24 (shafts k).
        ("25 mm", "JS7", 10.5, -10.5),
        ("450 mm", "JS11", 200, -200),
        ("2 mm", "K5", 0, -4),
        ("2 mm", "K9", 0, -25),
        ("60 mm", "K6", 4, -15),
        ("60 mm", "K7", 9, -21),
        ("60 mm", "K8", 14, -32),
        ("12 mm", "M5", -4, -12),
        ("40 mm", "M7", 0, -25),
        ("40 mm", "M8", 5, -34),
        ("300 mm", "M6", -9, -41),
        ("2 mm", "N6", -4, -10),
        ("60 mm", "N7", -9, -39),
        ("40 mm", "N9", 0, -62),
        ("12 mm", "P5", -15, -23),
        ("60 mm", "P6", -26, -45),
        ("25 mm", "P7", -14, -35),
        ("60 mm", "P7", -21, -51),
        ("60 mm", "P8", -32, -78),
        ("2 mm", "k5", 4, 0),
        ("40 mm", "k7", 27, 2),
        ("40 mm", "k8", 39, 0),
        ("450 mm", "k6", 45, 5),
    ],
)
def test_hole_limits_match_iso_286_2(size, tolerance_class, upper, lower):
    if tolerance_class[0].isupper():
        result = fit(size, tolerance_class, "h6")
        assert limits(result)[:2] == (upper, lower)
    else:
        result = fit(size, "H7", tolerance_class)
        assert limits(result)[2:] == (upper, lower)


def test_delta_rule_gives_the_same_fit_on_either_basis():
    # ISO 286-1 A.4.2 b): H7/p6 and P7/h6 have exactly the same clearances.
    for size in ("5 mm", "25 mm", "100 mm", "400 mm"):
        hole_basis, shaft_basis = fit(size, "H7", "p6"), fit(size, "P7", "h6")
        for name in ("maximumClearance", "minimumClearance"):
            assert um(hole_basis, name) == um(shaft_basis, name)


def _mean(i: int, edges: list[int]) -> float:
    return math.sqrt(3) if i == 0 else math.sqrt(edges[i - 1] * edges[i])


def test_tables_agree_with_the_iso_286_formulas():
    """ISO 286-1 Table 9 formulas reproduce the tabulated deviations above 3 mm to within the
    rounding of Table 10 (the standard's tables depart slightly in places)."""

    def near(table: float, formula: float) -> bool:
        return abs(table - formula) <= max(1.5, 0.03 * formula)

    formulas = {
        "d": lambda D: 16 * D**0.44,
        "e": lambda D: 11 * D**0.41,
        "f": lambda D: 5.5 * D**0.41,
        "g": lambda D: 2.5 * D**0.34,
    }
    for i in range(1, len(iso.MAIN)):
        D = _mean(i, iso.MAIN)
        for letter, formula in formulas.items():
            assert near(iso.UPPER[letter][i], formula(D)), (letter, iso.MAIN[i])
        assert near(iso.LOWER["k"][i], 0.6 * D ** (1 / 3)), iso.MAIN[i]
        assert near(iso.LOWER["n"][i], 5 * D**0.34), iso.MAIN[i]
        assert iso.LOWER["m"][i] == iso.IT[7][i] - iso.IT[6][i]
        assert 0 <= iso.LOWER["p"][i] - iso.IT[7][i] <= 5
    for j in range(1, len(iso.INTERMEDIATE)):
        main = iso._step_index(iso.MAIN, iso.INTERMEDIATE[j])
        s, r, p = iso.LOWER_INTERMEDIATE["s"][j], iso.LOWER_INTERMEDIATE["r"][j], iso.LOWER["p"]
        if iso.INTERMEDIATE[j] <= 50:
            assert 1 <= s - iso.IT[8][main] <= 4
        else:
            assert near(s, iso.IT[7][main] + 0.4 * _mean(j, iso.INTERMEDIATE))
        assert abs(r - math.sqrt(p[main] * s)) <= 1.5, iso.INTERMEDIATE[j]


def test_it_table_agrees_with_the_it_grade_formula():
    # fit.iso286-standard-tolerance.v1 gives the unrounded IT; Table 1 rounds it (Table 8) and,
    # as the standard notes, departs for small sizes (IT6 from 3 to 6 mm is 8, not 7.3).
    for i in range(1, len(iso.MAIN)):
        size = f"{(iso.MAIN[i - 1] + iso.MAIN[i]) / 2:g} mm"
        for grade in range(5, 12):
            out = mcp_server.calculate(
                "fit.iso286-standard-tolerance.v1", {"nominalSize": size, "grade": f"IT{grade}"}
            )
            formula = out["exact"]["standardTolerance"]["value"] * 1e6
            if (grade, iso.MAIN[i]) == (6, 6):
                continue
            assert abs(iso.IT[grade][i] - formula) <= max(1.0, 0.03 * formula), (grade, size)


def test_delta_rule_matches_published_delta_values():
    # ISO 286-1 Table 3, 'Values for Δ', IT5 to IT8 columns, main steps above 3 mm.
    published = {
        5: [1, 2, 3, 3, 4, 5, 5, 6, 6, 7, 7, 7],
        6: [3, 3, 3, 4, 5, 6, 7, 7, 9, 9, 11, 13],
        7: [4, 6, 7, 8, 9, 11, 13, 15, 17, 20, 21, 23],
        8: [6, 7, 9, 12, 14, 16, 19, 23, 26, 29, 32, 34],
    }
    for grade, values in published.items():
        assert [iso._delta(grade, i) for i in range(1, len(iso.MAIN))] == values
        assert iso._delta(grade, 0) == 0


@pytest.mark.parametrize(
    ("size", "hole", "shaft", "message"),
    [
        ("50 mm", "h7", "p6", "'h' is a shaft letter"),
        ("50 mm", "H7", "P6", "'P' is a hole letter"),
        ("50 mm", "H7", "x6", "shaft letter 'x' is not covered"),
        ("50 mm", "A11", "h11", "hole letter 'A' is not covered"),
        ("50 mm", "H7", "p13", "grades IT5 to IT11"),
        ("50 mm", "H", "p6", "tolerance class like H7"),
        ("10 mm", "K9", "h9", "K above IT8"),
        ("1 mm", "N9", "h9", "1 mm or less"),
        ("600 mm", "H7", "g6", "at most 500 mm"),
    ],
)
def test_unknown_classes_are_refused(size, hole, shaft, message):
    result = fit(size, hole, shaft)
    assert result["status"] == "error"
    assert message in result["detail"]


def test_size_step_boundaries_belong_to_the_lower_step():
    # 'Above 30 up to and including 50': 50 mm takes the 30-50 values, 50.001 mm the next.
    assert limits(fit("50 mm", "H7", "g6")) == (25, 0, -9, -25)
    assert limits(fit("50.001 mm", "H7", "g6")) == (30, 0, -10, -29)
    assert limits(fit("3 mm", "H7", "g6")) == (10, 0, -2, -8)


# --- ISO 898-1 bolt property classes --------------------------------------------------------

BOLT_TABLE_3 = {
    # ISO 898-1:2013 Table 3: Rm nom, Rm min, yield nom, yield min, Sp nom, Sp/yield min.
    "4.6": (400, 400, 240, 240, 225, 0.94),
    "4.8": (400, 420, 320, 340, 310, 0.91),
    "5.6": (500, 500, 300, 300, 280, 0.93),
    "5.8": (500, 520, 400, 420, 380, 0.90),
    "6.8": (600, 600, 480, 480, 440, 0.92),
    "8.8 M12": (800, 800, 640, 640, 580, 0.91),
    "8.8 M20": (800, 830, 640, 660, 600, 0.91),
    "9.8": (900, 900, 720, 720, 650, 0.90),
    "10.9": (1000, 1040, 900, 940, 830, 0.88),
    "12.9": (1200, 1220, 1080, 1100, 970, 0.88),
}


def number(text: str) -> float:
    return float(text.split()[0])


@pytest.mark.parametrize("key", list(BOLT_TABLE_3))
def test_bolt_classes_match_iso_898_1(key):
    row = standards.lookup_standard("bolt-property-class", key)
    names = ("tensileStrengthNominal", "tensileStrength", "yieldStrengthNominal")
    names += ("yieldStrength", "proofStrength")
    values = tuple(number(row["values"][n]) for n in names)
    assert values == BOLT_TABLE_3[key][:5]
    # The proof strength ratio printed in Table 3 follows from the transcribed values.
    assert round(values[4] / values[3], 2) == BOLT_TABLE_3[key][5]
    # The designation: Rm,nom/100 before the dot, 10 × yield/tensile ratio after it.
    cls = row["info"]["property class"].split(",")[0]
    assert cls == f"{values[0] / 100:g}.{round(10 * values[2] / values[0]):d}"


def test_lookup_standard_routes_property_classes():
    assert standards.lookup_standard("8.8")["key"] == "8.8 d<=16"
    assert standards.lookup_standard(key="8.8")["table"] == "bolt-property-class"
    assert standards.lookup_standard("bolt", "10.9")["key"] == "10.9"
    assert standards.lookup_standard(table="bolt-property-class", key="8.8")["key"] == "8.8 d<=16"
    assert "d ≤ 16 mm row" in standards.find("8.8")["matched"]
    for key in ("8.8 M20", "8.8 d>16", "8.8 (d>16)", "8.8 >M16"):
        assert standards.find(key)["key"] == "8.8 d>16"
    assert standards.find("8.8 M16")["key"] == "8.8 d<=16"
    assert standards.find("class 12.9")["key"] == "12.9"
    # A bare number with a unit is still a shaft diameter for the parallel-key table.
    assert standards.lookup_standard(key="8.8 mm")["table"] == "parallel-key"


def test_unknown_bolt_classes_are_refused():
    unknown = standards.lookup_standard("bolt-property-class", "3.6")
    assert unknown["status"] == "error" and "Keys: 4.6" in unknown["message"]
    large = standards.lookup_standard(key="9.8 M20")
    assert large["status"] == "error" and "d ≤ 16 mm only" in large["message"]
    assert standards.lookup_standard("not-a-table")["status"] == "error"


def test_bolt_row_feeds_the_preloaded_joint():
    row = standards.lookup_standard(key="8.8 M20")
    inputs = {
        "preload": "100 kN",
        "externalLoad": "20 kN",
        "jointConstant": "0.25",
        "tensileStressArea": "245 mm^2",
        **row["use_with"]["joint.preloaded-tension-joint.v1"],
    }
    result = mcp_server.calculate("joint.preloaded-tension-joint.v1", inputs)
    assert math.isclose(result["exact"]["proofLoad"]["value"], 245e-6 * 600e6)
    assert "standard: ISO 898-1 class 8.8, d > 16 mm" in str(result["inputs"])


# --- water and air properties ---------------------------------------------------------------


def props(fluid_name: str, temperature: str) -> dict[str, float]:
    result = mcp_server.calculate(PROPS, {"fluid": fluid_name, "temperature": temperature})
    assert "exact" in result, result
    return {name: value["value"] for name, value in result["exact"].items()}


def test_water_rows_and_interpolation():
    # NIST WebBook, 0.101325 MPa: 20 °C 998.21 kg/m³, 1.0016 mPa·s; 100 °C (liquid) 958.35.
    at20 = props("water", "20 °C")
    assert at20["density"] == pytest.approx(998.21)
    assert at20["dynamicViscosity"] == pytest.approx(1.0016e-3)
    assert at20["kinematicViscosity"] == pytest.approx(1.0016e-3 / 998.21)
    assert props("water", "100 °C")["density"] == pytest.approx(958.35)
    assert props("water", "0 °C")["dynamicViscosity"] == pytest.approx(1.7917e-3, rel=1e-4)
    mid = props("water", "293.65 K")  # 20.5 °C, halfway between the 20 and 21 °C rows
    assert mid["density"] == pytest.approx((998.21 + 998.00) / 2)
    assert mid["dynamicViscosity"] == pytest.approx((1.0016e-3 + 0.97754e-3) / 2)
    assert props("water", "68 °F")["density"] == pytest.approx(998.21)
    assert len(fluid.WATER_TEMPERATURE) == len(fluid.WATER_DENSITY) == len(fluid.WATER_VISCOSITY)


def test_air_rows_match_ideal_gas_and_sutherland():
    assert len(fluid.AIR_TEMPERATURE) == len(fluid.AIR_DENSITY) == len(fluid.AIR_VISCOSITY)
    for celsius, rho, mu in zip(
        fluid.AIR_TEMPERATURE, fluid.AIR_DENSITY, fluid.AIR_VISCOSITY, strict=True
    ):
        kelvin = celsius + 273.15
        assert rho == pytest.approx(101325 / (287.05 * kelvin), rel=3e-3), celsius
        sutherland = 1.458e-6 * kelvin**1.5 / (kelvin + 110.4) * 1e6  # US Std Atmosphere 1976
        assert mu == pytest.approx(sutherland, rel=3e-3), celsius
    at20 = props("air", "20 °C")
    assert at20["density"] == pytest.approx(1.204)
    assert at20["kinematicViscosity"] == pytest.approx(15.06e-6, rel=1e-3)  # table's ν column
    assert props("air", "-20 °C")["density"] == pytest.approx((1.422 + 1.367) / 2)


@pytest.mark.parametrize(
    ("fluid_name", "temperature", "message"),
    [
        ("water", "-1 °C", "from 0 to 100 °C"),
        ("water", "120 °C", "from 0 to 100 °C"),
        ("air", "250 °C", "from -25 to 200 °C"),
    ],
)
def test_properties_out_of_range_are_refused(fluid_name, temperature, message):
    result = mcp_server.calculate(PROPS, {"fluid": fluid_name, "temperature": temperature})
    assert result["status"] == "error" and message in result["detail"]


def test_unknown_fluid_is_refused():
    result = mcp_server.calculate(PROPS, {"fluid": "oil", "temperature": "20 °C"})
    assert result["status"] == "error"


def test_properties_chain_into_reynolds():
    S = mcp_server.Step
    result = mcp_server.calculate_chain(
        [
            S(id="w", formula_id=PROPS, inputs={"fluid": "water", "temperature": "20 °C"}),
            S(id="re", formula_id="fluid.circular-pipe-reynolds-dynamic-viscosity.v1", inputs={"density": "=w.density", "meanSpeed": "2 m/s", "innerDiameter": "50 mm", "dynamicViscosity": "=w.dynamicViscosity"}),
            S(id="rk", formula_id="fluid.hydraulic-diameter-reynolds-kinematic.v1", inputs={"meanSpeed": "2 m/s", "hydraulicDiameter": "50 mm", "kinematicViscosity": "=w.kinematicViscosity"}),
        ]
    )  # fmt: skip
    expected = 998.21 * 2 * 0.05 / 1.0016e-3
    for name in ("re", "rk"):
        reynolds = result["steps"][name]["exact"]["reynoldsNumber"]["value"]
        assert reynolds == pytest.approx(expected)
