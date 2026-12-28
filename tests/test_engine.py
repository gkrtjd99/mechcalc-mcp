"""Engine behaviour that the recordings do not pin: defaults, conditions, choices, limits."""

from mechcalc import convert, evaluate, evaluate_chain


def given(value, unit=None):
    record = {"value": value, "source": "user_message"}
    if unit is not None:
        record["unit"] = unit
    return record


def test_pressure_default_keeps_its_reference():
    result = evaluate(
        "pneumatic.air-consumption.v2",
        {
            "extendArea": given(1963.5, "mm²"),
            "retractArea": given(1649.3, "mm²"),
            "stroke": given(100, "mm"),
            "workingGaugePressure": given(0.5, "MPa(g)"),
            "cyclesPerMinute": given(10, "1/min"),
        },
    )
    assert result["status"] == "ok", result
    assert result["artifact"]["inputs"]["standardAbsolutePressure"]["unit"] == "Pa(a)"


def test_quantity_default_is_applied():
    result = evaluate(
        "linear-guide.moment-equivalent-load.v1",
        {"momentA": given(10, "N·m"), "factorA": given(0.1)},
    )
    assert result["status"] == "ok", result
    assert result["artifact"]["inputs"]["directLoad"]["source"] == "formula_default"


def test_copied_default_is_recorded():
    result = evaluate(
        "servo.brake-holding-torque.v1",
        {
            "mass": given(10, "kg"),
            "travelPerRevolution": given(10, "mm"),
            "gearRatio": given(1, "1"),
            "efficiency": given(0.9, "1"),
            "safetyFactor": given(2, "1"),
        },
    )
    assert result["status"] == "ok", result
    assert result["artifact"]["inputs"]["holdingMass"]["copiedFrom"] == "mass"


def test_conditional_input_is_reported_missing():
    result = evaluate(
        "ballscrew.critical-speed-envelope.v2",
        {
            "rootDiameter": given(20, "mm"),
            "supportSpanA": given(500, "mm"),
            "supportCoefficient": given(21.9),
            "supportType": given("fixed-fixed"),
        },
    )
    assert result["code"] == "missing_input"
    assert [item["name"] for item in result["missing"]] == ["supportSpanB"]


def test_choice_must_be_allowed():
    result = evaluate(
        "ballscrew.critical-speed-envelope.v2",
        {
            "rootDiameter": given(20, "mm"),
            "supportSpanA": given(500, "mm"),
            "supportSpanB": given(1000, "mm"),
            "supportCoefficient": given(21.9),
            "supportType": given("Fixed-Fixed"),
        },
    )
    assert result["code"] == "invalid_input"
    assert "fixed-fixed" in result["message"]


def test_infinite_life_is_a_result():
    result = evaluate(
        "ballscrew.rated-life-hours.v1",
        {
            "lifeRevolutions": given(1e9, "1"),
            "meanAngularSpeed": given(0, "rad/s"),
        },
    )
    assert result["status"] == "ok", result
    assert result["artifact"]["outputs"]["lifeHours"]["value"] == float("inf")


def test_caller_cannot_claim_formula_default():
    result = evaluate(
        "pneumatic.theoretical-force.v1",
        {"gaugePressure": {"value": 0.5, "unit": "MPa(g)", "source": "formula_default"}},
    )
    assert result["code"] == "invalid_input"


def test_bad_shapes_are_errors_not_exceptions():
    assert evaluate("ballscrew.load-torque.v2", {1: given(1, "N")})["code"] == "invalid_input"
    assert convert("length", 10**400, "mm", "m")["code"] == "invalid_input"
    deep: dict = {}
    for _ in range(500):
        deep = {"x": deep}
    node = {"id": "a", "formulaId": "ballscrew.load-torque.v2", "inputs": {}}
    assert evaluate_chain([{**node, "inputs": {1: {}}}])["code"] == "invalid_input"
    nested = {"resistingForce": {"value": deep, "unit": "N", "source": "user_message"}}
    assert evaluate_chain([{**node, "inputs": nested}])["status"] == "error"


def test_si_prefix_case_is_not_folded():
    assert convert("mass", 1, "Mg", "kg")["code"] == "invalid_units"
    assert convert("pressure", 1, "mPa", "Pa")["code"] == "invalid_units"
    assert convert("pressure", 1, "MPa", "Pa")["value"] == 1e6
    assert convert("pressure", 1, "mpa", "Pa")["value"] == 1e6


def test_converted_pressure_unit_reads_back():
    first = convert("pressure", 1, "bar(g)", "mbar")
    assert first["unit"] == "mbar(g)"
    assert convert("pressure", first["value"], first["unit"], "bar(g)")["value"] == 1
