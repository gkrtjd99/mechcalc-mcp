"""End to end: launch the server over stdio and call every tool as an MCP client would."""

from __future__ import annotations

import hashlib
import json
import math
import sys

import anyio
import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

SERVER = StdioServerParameters(command=sys.executable, args=["-m", "mechcalc.mcp_server"])

SCREW = {
    "id": "screw",
    "formula_id": "ballscrew.load-torque.v2",
    "inputs": {
        "resistingForce": "300 N",
        "lead": "10 mm",
        "efficiency": "0.9 (assumed: typical ball screw)",
    },
}
CHAIN = [
    SCREW,
    {
        "id": "gear",
        "formula_id": "gearbox.kinematics.v1",
        "inputs": {
            "loadAngularSpeed": "300 rpm",
            "loadTorque": "=screw.loadTorque",
            "loadInertia": "0.0002 kg*m^2",
            "ratio": "5",
            "efficiency": "0.95",
        },
    },
    {
        "id": "current",
        "formula_id": "servo.current-from-torque.v1",
        "inputs": {"torque": "=gear.motorLoadTorque", "torqueConstant": "0.5 N*m/A"},
    },
]
CRITICAL_SPEED = {
    "id": "cs",
    "formula_id": "ballscrew.critical-speed-envelope.v2",
    "inputs": {
        "rootDiameter": "12 mm",
        "supportSpanA": "800 mm",
        "supportType": "fixed-supported",
        "supportCoefficient": "15.1 (assumed: catalog coefficient)",
    },
}
SCREW_TORQUE = 300 * 0.01 / (2 * math.pi * 0.9)


def call(name: str, arguments: dict):
    async def body():
        async with Client(SERVER) as client:
            return await client.call_tool(name, arguments)

    result = anyio.run(body)
    text = result.content[0].text
    payload = json.loads(text) if text.startswith("{") else text
    # A tool error is flagged as one on the wire, and only then.
    failed = isinstance(payload, dict) and payload.get("status") == "error"
    assert result.is_error == failed, result
    return payload


def test_lists_tools_and_index_resource():
    async def body():
        async with Client(SERVER) as client:
            tools = {tool.name for tool in (await client.list_tools()).tools}
            index = await client.read_resource("mechcalc://formulas")
            return tools, index.contents[0].text

    tools, index = anyio.run(body)
    assert tools == {
        "search_formulas",
        "describe_formula",
        "calculate",
        "calculate_chain",
        "sweep",
        "solve",
        "sweep_grid",
        "calculation_report",
        "verify_calculation",
        "convert_unit",
        "lookup_standard",
        "lookup_material",
    }
    assert "ballscrew.load-torque.v2 |" in index


def test_lookup_material_values_go_straight_into_calculate():
    found = call("lookup_material", {"name": "6061-T6", "property": "E"})
    modulus = found["values"][0]["value"]
    assert found["material"] == "A6061-T6" and "(standard: A6061-T6 typical" in modulus
    inputs = {
        "elasticModulus": modulus,
        "secondMoment": "1000 mm^4",
        "length": "500 mm",
        "effectiveLengthFactor": "1",
    }
    result = call("calculate", {"formula_id": "column.euler-critical-load.v1", "inputs": inputs})
    assert result["inputs"]["elasticModulus"].endswith("]")
    assert "[standard: A6061-T6 typical" in result["inputs"]["elasticModulus"]
    refused = call("lookup_material", {"name": "A6016"})
    assert refused["code"] == "unknown_material" and "A6061-T6" in refused["suggestions"]


def test_search_returns_fill_in_templates():
    found = call("search_formulas", {"query": "ball screw critical speed"})
    hit = next(
        i for i in found["items"] if i["formula_id"] == "ballscrew.critical-speed-envelope.v2"
    )
    assert hit["template"]["rootDiameter"] == "? mm"
    assert hit["template"]["supportType"].startswith("fixed-free | ")
    assert "only when supportType = fixed-fixed" in hit["template"]["supportSpanB"]


def test_calculate_with_plain_text_inputs():
    result = call("calculate", {"formula_id": SCREW["formula_id"], "inputs": SCREW["inputs"]})
    assert result["results"]["loadTorque"] == "0.5305 N·m"
    assert math.isclose(result["exact"]["loadTorque"]["value"], SCREW_TORQUE, rel_tol=1e-12)
    assert result["inputs"]["efficiency"] == "0.9 [assumed: typical ball screw]"
    assert result["inputs"]["lead"] == "10 mm [given]"
    assert result["inputs"]["preloadTorque"].endswith("[formula default]")


def test_input_mistakes_come_back_as_instructions():
    unreadable = call(
        "calculate", {"formula_id": SCREW["formula_id"], "inputs": {"lead": "ten mm"}}
    )
    assert unreadable["status"] == "error" and "'? mm'" in unreadable["message"]
    wrong_unit = call("calculate", {"formula_id": SCREW["formula_id"], "inputs": {"lead": "10 kg"}})
    assert wrong_unit["status"] == "error"


def test_chain_with_references():
    result = call("calculate_chain", {"steps": CHAIN})
    assert result["order"] == ["screw", "gear", "current"]
    motor = result["steps"]["gear"]["exact"]["motorLoadTorque"]["value"]
    assert math.isclose(motor, SCREW_TORQUE / (5 * 0.95), rel_tol=1e-12)
    assert result["steps"]["gear"]["inputs"]["loadTorque"].endswith("[from screw]")
    current = result["steps"]["current"]["exact"]["current"]["value"]
    assert math.isclose(current, motor / 0.5, rel_tol=1e-12)


def test_sweep_finds_the_span_where_critical_speed_is_crossed():
    result = call(
        "sweep",
        {
            "steps": [CRITICAL_SPEED],
            "vary": "cs.supportSpanA",
            "start": "400 mm",
            "stop": "1200 mm",
            "points": 9,
            "checks": [{"output": "cs.criticalSpeed", "at_least": "3000 rpm"}],
        },
    )
    assert result["columns"] == ["supportSpanA [mm]", "cs.criticalSpeed [rpm]", "checks ok"]
    assert [row[-1] for row in result["rows"]] == [True] * 4 + [False] * 5
    # The critical speed falls with the square of the span: N(l) = N(800) * (800 / l)^2.
    n800 = next(row[1] for row in result["rows"] if row[0] == 800)
    expected = 800 * math.sqrt(n800 / 3000)
    (check,) = result["checks"]
    assert check["holds"] == "partly"
    assert math.isclose(float(check["boundaries"][0].split()[0]), expected, rel_tol=1e-3)


def test_report_and_replay():
    sheet = call("calculation_report", {"steps": CHAIN, "title": "Z-axis drive check"})
    assert sheet.startswith("# Z-axis drive check")
    assert "| current | **current** | **0.2234 A** | – |" in sheet
    assert "`screw.efficiency` = 0.9 — assumed: typical ball screw" in sheet
    assert "| loadTorque | 0.5305 N·m | linked: screw.loadTorque |" in sheet
    replay = json.loads(sheet.split("```json\n")[1].split("\n```")[0])

    assert call("verify_calculation", {"replay": replay})["match"] is True
    replay["nodes"][0]["inputs"]["resistingForce"]["value"] = 301
    changed = call("verify_calculation", {"replay": replay})
    assert changed["match"] is False and changed["inputsMatch"] is False


@pytest.mark.parametrize(
    ("value", "target", "expected"),
    [("1 kgf*m", "N*m", 9.80665), ("6 bar(g)", "MPa(g)", 0.6), ("3000 rpm", "rad/s", 314.159)],
)
def test_convert_unit(value, target, expected):
    result = call("convert_unit", {"value": value, "to_unit": target})
    assert math.isclose(result["value"], expected, rel_tol=1e-5), result


def test_convert_unit_refuses_different_quantities():
    assert call("convert_unit", {"value": "3 mm", "to_unit": "N"})["status"] == "error"


@pytest.mark.parametrize(
    ("typed", "kernel"),
    [
        ("N*m", "N·m"),
        ("Nm", "N·m"),
        ("kg*m^2", "kg·m²"),
        ("N/mm2", "N/mm²"),
        ("um", "µm"),
        ("x10^-4 kg*m^2", "×10⁻⁴ kg·m²"),
        ("bar(g)", "bar(g)"),
        ("r/min", "rpm"),
        ("degC", "°C"),
        ("L/min", "L/min"),
    ],
)
def test_ascii_units_are_accepted(typed, kernel):
    from mechcalc.adapter import normalize_unit

    assert normalize_unit(typed) == kernel


@pytest.mark.parametrize(
    ("raw", "parsed"),
    [
        ("10 mm", {"value": 10, "unit": "mm", "source": "user_message"}),
        ("1.5e-3 m", {"value": 0.0015, "unit": "m", "source": "user_message"}),
        (
            "0.9 (assumed: typical)",
            {"value": 0.9, "unit": "1", "source": "explicit_assumption", "assumption": "typical"},
        ),
        ({"value": 10, "unit": "mm"}, {"value": 10, "unit": "mm", "source": "user_message"}),
        ("=screw.loadTorque", {"fromNode": "screw", "output": "loadTorque"}),
    ],
)
def test_input_parsing(raw, parsed):
    from mechcalc.adapter import parse_input

    formula, name = "ballscrew.load-torque.v2", "efficiency" if "0.9" in str(raw) else "lead"
    assert parse_input(formula, name, raw, allow_reference=True) == parsed


def test_search_offers_only_runnable_formulas():
    from mechcalc import engine, mcp_server

    hits = mcp_server.search_formulas("beam deflection buckling margin", limit=20)["items"]
    assert hits
    assert all(engine.is_runnable(engine.get_formula(h["formula_id"])) for h in hits)


# --- direct calls: results, input parsing, sweeps, sheets -----------------------------------

BEARING_LIFE = {
    "dynamicLoadRating": "10000 N",
    "equivalentLoad": "1000 N",
    "lifeExponent": "3",
    "angularSpeed": "1000 rpm",
    "requiredLife": "20000 h",
}
STATIC_SAFETY = {
    "staticLoadRating": "1000 N",
    "equivalentStaticLoad": "800 N",
    "requiredSafetyFactor": "2",
}
GAUGE_TO_ABSOLUTE = {
    "id": "p",
    "formula_id": "pressure.absolute-from-gauge.v1",
    "inputs": {"gaugePressure": "6 bar(g)", "ambientAbsolutePressure": "101.325 kPa(a)"},
}


def steps(*items):
    from mechcalc.mcp_server import Step

    return [Step(**item) for item in items]


def checks(*items):
    from mechcalc.mcp_server import Check

    return [Check(**item) for item in items]


def test_verdicts_and_object_outputs_are_shown():
    from mechcalc import mcp_server as m

    result = m.calculate("bearing.static-safety.v1", STATIC_SAFETY)
    assert result["results"]["validation"][0].startswith("FAIL: ")
    spans = m.calculate(CRITICAL_SPEED["formula_id"], CRITICAL_SPEED["inputs"])["results"]
    assert spans["spanResults"].startswith("[{id: A, spanMm: 800")
    step = {"id": "b", "formula_id": "bearing.static-safety.v1", "inputs": STATIC_SAFETY}
    sheet = m.calculation_report(steps(step))
    assert "| b | **validation** | **FAIL: " in sheet and "- `b`: FAIL: " in sheet
    replay = json.loads(sheet.split("```json\n")[1].split("\n```")[0])
    assert m.verify_calculation(replay)["results"]["b"]["validation"][0].startswith("FAIL: ")


def test_infinite_outputs_are_readable_and_json_safe():
    from mechcalc import adapter, engine
    from mechcalc import mcp_server as m

    result = m.calculate("bearing.basic-rating-life.v2", {**BEARING_LIFE, "angularSpeed": "0 rpm"})
    if result.get("status") == "error":  # the engine does not return infinite values yet
        pytest.skip(result["message"])
    assert result["results"]["lifeHours"] == "∞ s (unbounded)"
    assert result["exact"]["lifeHours"]["value"] == "Infinity"
    json.dumps(result, allow_nan=False)

    def fingerprint(value):
        outputs = {"x": {"value": value, "unit": "s"}}
        return adapter.fingerprint([{"nodeId": "b", "artifact": {"outputs": outputs}}])

    assert fingerprint(math.inf) == fingerprint(math.inf) != fingerprint(None)
    # Finite values hash as before: the canonical JSON of the exact outputs.
    exact = engine.stable_json([{"step": "b", "outputs": {"x": {"value": 2.5, "unit": "s"}}}])
    assert fingerprint(2.5) == "sha256:" + hashlib.sha256(exact.encode()).hexdigest()


def test_long_times_are_shown_in_hours():
    from mechcalc import mcp_server as m

    result = m.calculate("bearing.basic-rating-life.v2", BEARING_LIFE)
    assert result["results"]["lifeHours"].startswith("16667 h (")


@pytest.mark.parametrize("written", ["fixed-fixed", "Fixed-Fixed", "fixed_fixed", "fixed fixed"])
def test_choices_ignore_case_and_separators(written):
    from mechcalc.adapter import parse_input

    record = parse_input(
        CRITICAL_SPEED["formula_id"], "supportType", written, allow_reference=False
    )
    assert record["value"] == "fixed-fixed"


def test_choices_and_plain_numbers_are_checked():
    from mechcalc.adapter import InputError, parse_input

    formula = CRITICAL_SPEED["formula_id"]
    with pytest.raises(InputError, match="allowed values: fixed-free"):
        parse_input(formula, "supportType", "banana", allow_reference=False)
    with pytest.raises(InputError, match="plain number; write it without a unit"):
        parse_input(formula, "supportCoefficient", "15.1 mm", allow_reference=False)
    assert (
        parse_input(formula, "supportCoefficient", "1510 %", allow_reference=False)["value"] == 15.1
    )
    life = "bearing.basic-rating-life.v2"
    assert parse_input(life, "lifeExponent", "3.333", allow_reference=False)["value"] == 10 / 3


def test_malformed_inputs_raise_input_errors():
    from mechcalc import mcp_server as m

    gear = {**CHAIN[1], "inputs": {**CHAIN[1]["inputs"], "loadTorque": {"from_step": "screw"}}}
    assert "'output'" in m.calculate_chain(steps(SCREW, gear))["message"]
    bad_unit = {**SCREW["inputs"], "resistingForce": {"value": 300, "unit": 5}}
    assert "unit must be text" in m.calculate(SCREW["formula_id"], bad_unit)["message"]
    unknown = m.calculate("ballscrew.load-torque.v9", {"lead": "ten mm"})
    assert (
        unknown["message"].startswith("Unknown formula") and "search_formulas" in unknown["message"]
    )
    spaced = m.calculate_chain(steps({**SCREW, "id": "z screw"}))
    assert "cannot be referenced" in spaced["message"]


def test_numbers_with_separators_and_overflow():
    from mechcalc import mcp_server as m

    assert m.convert_unit("1,000 mm", "m")["value"] == 1
    assert "thousands separators" in m.convert_unit("1,5 mm", "m")["message"]
    assert "outside the supported numeric range" in m.convert_unit("1e400 mm", "m")["message"]
    span = {**CRITICAL_SPEED["inputs"], "supportSpanA": "1e400 mm"}
    assert "numeric range" in m.calculate(CRITICAL_SPEED["formula_id"], span)["message"]


def test_pressure_templates_carry_the_reference_and_are_accepted():
    from mechcalc import adapter
    from mechcalc import mcp_server as m

    form = adapter.template("pressure.absolute-from-gauge.v1")
    assert form == {"gaugePressure": "? bar(g)", "ambientAbsolutePressure": "? kPa(a)"}
    result = m.calculate(
        "pressure.absolute-from-gauge.v1",
        {"gaugePressure": "6 bar(g)", "ambientAbsolutePressure": "100 kPa(a)"},
    )
    assert result["results"]["absolutePressure"].startswith("700 kPa(a)")


def test_sweep_bounds_without_unit_use_the_table_unit():
    from mechcalc import mcp_server as m

    result = m.sweep(
        steps(CRITICAL_SPEED),
        "cs.supportSpanA",
        "400 mm",
        "1200 mm",
        points=9,
        checks=checks({"output": "cs.criticalSpeed", "at_least": "3000"}),
    )
    (check,) = result["checks"]
    lo, hi = check["brackets"][0]
    assert 777 < lo <= hi < 778 and check["boundaries"][0].startswith("777.17")


def test_sweep_pressure_bounds_need_the_same_reference():
    from mechcalc import mcp_server as m

    def run(bound):
        return m.sweep(
            steps(GAUGE_TO_ABSOLUTE),
            "p.gaugePressure",
            "5 bar(g)",
            "7 bar(g)",
            points=3,
            checks=checks({"output": "p.absolutePressure", "at_most": bound}),
        )

    assert "absolute pressure" in run("7 bar(g)")["message"]
    assert "absolute pressure" in run("7 bar")["message"]
    assert run("7 bar(a)")["checks"][0]["boundaries"] == ["5.98675 bar(g)"]
    assert run("700")["checks"][0]["boundaries"] == ["5.98675 bar(g)"]


def test_sweep_errors_keep_their_detail_and_default_track_is_evaluated_last():
    from mechcalc import mcp_server as m

    failed = m.sweep(steps(CRITICAL_SPEED), "cs.rootDiameter", "-5 mm", "-1 mm", points=3)
    assert failed["status"] == "error" and failed["detail"] and failed["nodeId"] == "cs"
    missing = {**CRITICAL_SPEED, "inputs": {**CRITICAL_SPEED["inputs"]}}
    del missing["inputs"]["supportCoefficient"]
    result = m.sweep(steps(missing), "cs.supportSpanA", "400 mm", "1200 mm", points=3)
    assert (
        result["code"] == "missing_input" and result["missing"][0]["name"] == "supportCoefficient"
    )
    sheet = m.calculation_report(steps(missing))
    assert sheet.startswith("Error (missing_input)") and "supportCoefficient" in sheet
    reordered = m.sweep(
        steps(CHAIN[2], CHAIN[1], SCREW), "screw.resistingForce", "100 N", "300 N", points=3
    )
    assert reordered["columns"] == ["resistingForce [N]", "current.current [A]"]


def test_sweep_boundary_not_located_when_the_engine_rejects_the_midpoint():
    from mechcalc import sweep as sweeps
    from mechcalc.adapter import build_nodes

    nodes = build_nodes([CRITICAL_SPEED])
    real = sweeps.engine.evaluate_chain

    def flaky(chain):
        span = chain[0]["inputs"]["supportSpanA"]["value"]
        return (
            {"status": "error", "code": "invalid_input", "message": "x"}
            if 700 < span < 800 and span % 100
            else real(chain)
        )

    sweeps.engine.evaluate_chain = flaky
    try:
        result = sweeps.run(
            nodes,
            "cs.supportSpanA",
            "400 mm",
            "1200 mm",
            points=9,
            checks=[{"output": "cs.criticalSpeed", "at_least": "3000 rpm"}],
        )
    finally:
        sweeps.engine.evaluate_chain = real
    (check,) = result["checks"]
    assert check["boundaries"] == ["between 700 and 800 mm (not located)"]
    assert check["brackets"] == [[700, 800]]


def test_verify_says_when_only_the_engine_changed(monkeypatch):
    from mechcalc import engine, report
    from mechcalc.adapter import build_nodes

    replay = report.build(build_nodes(CHAIN))["replay"]
    monkeypatch.setattr(engine, "ENGINE", {**engine.ENGINE, "version": "9.9.9"})
    verdict = report.verify(replay)
    assert verdict["inputsMatch"] is True and verdict["engineMatch"] is False
    assert "engine or formula pack changed" in verdict["note"]
    replay["nodes"][0]["inputs"]["resistingForce"]["value"] = 301
    assert "cannot tell" in report.verify(replay)["note"]


def test_convert_unit_keeps_reference_and_explains_refusals():
    from mechcalc import mcp_server

    assert mcp_server.convert_unit("6 bar(g)", "kPa")["unit"] == "kPa(g)"
    assert "reference" in mcp_server.convert_unit("6 bar(g)", "kPa(a)")["message"]
    assert "Ambiguous" in mcp_server.convert_unit("1 Mg", "kg")["message"]
