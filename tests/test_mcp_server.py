"""End-to-end: launch the server over stdio and call every tool as an MCP client would."""

from __future__ import annotations

import json
import math
import sys

import anyio
import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

SERVER = StdioServerParameters(command=sys.executable, args=["-m", "mechcalc.mcp_server"])


def _json(result) -> dict:
    assert not result.is_error, result
    return json.loads(result.content[0].text)


async def _session(body):
    async with Client(SERVER) as client:
        return await body(client)


def run(body):
    return anyio.run(_session, body)


def test_lists_tools_and_index_resource():
    async def body(client):
        tools = {tool.name for tool in (await client.list_tools()).tools}
        index = await client.read_resource("mechcalc://formulas")
        return tools, index.contents[0].text

    tools, index = run(body)
    assert tools == {
        "search_formulas",
        "describe_formula",
        "calculate",
        "calculate_chain",
        "convert_unit",
    }
    assert "ballscrew.load-torque.v2 |" in index


def test_search_then_calculate_ball_screw_torque():
    async def body(client):
        found = _json(
            await client.call_tool("search_formulas", {"query": "ball screw load torque"})
        )
        result = _json(
            await client.call_tool(
                "calculate",
                {
                    "formula_id": "ballscrew.load-torque.v2",
                    "inputs": {
                        "resistingForce": {"value": 300, "unit": "N"},
                        "lead": {"value": 10, "unit": "mm"},
                        "efficiency": {"value": 0.9, "assumption": "typical ball screw"},
                    },
                },
            )
        )
        return found, result

    found, result = run(body)
    assert "ballscrew.load-torque.v2" in [item["formulaId"] for item in found["items"]]
    torque = result["outputs"]["loadTorque"]
    assert torque["unit"] == "N·m"
    assert math.isclose(torque["value"], 300 * 0.01 / (2 * math.pi * 0.9), rel_tol=1e-12)
    assert result["inputsUsed"]["efficiency"]["source"] == "explicit_assumption"
    assert result["inputsUsed"]["resistingForce"]["source"] == "user_message"


def test_kernel_errors_come_back_as_data():
    async def body(client):
        return _json(
            await client.call_tool(
                "calculate",
                {
                    "formula_id": "ballscrew.load-torque.v2",
                    "inputs": {"lead": {"value": 10, "unit": "kg"}},
                },
            )
        )

    assert run(body)["status"] == "error"


def test_chain_screw_torque_through_gearbox_to_motor_current():
    async def body(client):
        return _json(
            await client.call_tool(
                "calculate_chain",
                {
                    "steps": [
                        {
                            "id": "screw",
                            "formula_id": "ballscrew.load-torque.v2",
                            "inputs": {
                                "resistingForce": {"value": 300, "unit": "N"},
                                "lead": {"value": 10, "unit": "mm"},
                                "efficiency": {"value": 0.9},
                            },
                        },
                        {
                            "id": "gear",
                            "formula_id": "gearbox.kinematics.v1",
                            "inputs": {
                                "loadAngularSpeed": {"value": 300, "unit": "rpm"},
                                "loadTorque": {"from_step": "screw", "output": "loadTorque"},
                                "loadInertia": {"value": 0.0002, "unit": "kg*m^2"},
                                "ratio": {"value": 5},
                                "efficiency": {"value": 0.95},
                            },
                        },
                        {
                            "id": "current",
                            "formula_id": "servo.current-from-torque.v1",
                            "inputs": {
                                "torque": {"from_step": "gear", "output": "motorLoadTorque"},
                                "torqueConstant": {"value": 0.5, "unit": "N*m/A"},
                            },
                        },
                    ]
                },
            )
        )

    result = run(body)
    assert result["order"] == ["screw", "gear", "current"]
    screw = 300 * 0.01 / (2 * math.pi * 0.9)
    motor = result["steps"]["gear"]["outputs"]["motorLoadTorque"]["value"]
    assert math.isclose(motor, screw / (5 * 0.95), rel_tol=1e-12)
    current = result["steps"]["current"]["outputs"]["current"]["value"]
    assert math.isclose(current, motor / 0.5, rel_tol=1e-12)


@pytest.mark.parametrize(
    ("kind", "value", "source", "target", "expected"),
    [("torque", 1, "kgf*m", "N*m", 9.8066), ("pressure", 1, "bar(g)", "MPa(g)", 0.1)],
)
def test_convert_unit(kind, value, source, target, expected):
    async def body(client):
        return _json(
            await client.call_tool(
                "convert_unit",
                {"kind": kind, "value": value, "from_unit": source, "to_unit": target},
            )
        )

    output = run(body)["output"]
    assert math.isclose(float(output["value"]), expected, rel_tol=1e-4), output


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
        ("rpm", "rpm"),
        ("L/min", "L/min"),
    ],
)
def test_ascii_units_are_accepted(typed, kernel):
    from mechcalc.mcp_server import _unit

    assert _unit(typed) == kernel
