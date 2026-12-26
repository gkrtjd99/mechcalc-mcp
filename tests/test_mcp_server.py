"""End to end: launch the server over stdio and call every tool as an MCP client would."""

from __future__ import annotations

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
    assert not result.is_error, result
    text = result.content[0].text
    return json.loads(text) if text.startswith("{") else text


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
        "calculation_report",
        "verify_calculation",
        "convert_unit",
    }
    assert "ballscrew.load-torque.v2 |" in index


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
    assert "| current | **current** | **0.2234 A** |" in sheet
    assert "`screw.efficiency` = 0.9: typical ball screw" in sheet
    assert "| loadTorque | 0.5305 N·m | from screw |" in sheet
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
