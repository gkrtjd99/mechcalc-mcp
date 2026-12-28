"""sweep_grid: a chain recomputed on a 2-D grid of two inputs."""

from __future__ import annotations

import math

from mechcalc import mcp_server as m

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


def grid(x=("400 mm", "1200 mm", 5), y=("10 mm", "16 mm", 4), **kwargs):
    args = dict(
        steps=[m.Step(**CRITICAL_SPEED)],
        vary_x="cs.supportSpanA",
        x_range=m.Range(start=x[0], stop=x[1], points=x[2]),
        vary_y="cs.rootDiameter",
        y_range=m.Range(start=y[0], stop=y[1], points=y[2]),
        track=["cs.criticalSpeed"],
        checks=[m.Check(output="cs.criticalSpeed", at_least="3000 rpm")],
    )
    return m.sweep_grid(**{**args, **kwargs})


def test_table_rows_are_y_and_columns_are_x():
    result = grid()
    assert result["columns"] == "cs.supportSpanA [mm]" and result["x"] == [
        400,
        600,
        800,
        1000,
        1200,
    ]
    assert result["rows"] == "cs.rootDiameter [mm]" and result["y"] == [10, 12, 14, 16]
    table = result["tables"]["cs.criticalSpeed [rpm]"]
    assert len(table) == 4 and all(len(row) == 5 for row in table)
    # n = coefficient * d / L^2 * 1e7 (d, L in mm): 15.1 * 12 / 800^2 * 1e7 at y = 12, x = 800.
    assert math.isclose(table[1][2], 15.1 * 12 / 800**2 * 1e7, rel_tol=1e-6)
    assert table[0][0] > table[0][-1] and table[-1][0] > table[0][0]


def test_check_map_marks_each_point():
    (check,) = grid()["checks"]
    assert check["check"] == "cs.criticalSpeed ≥ 3000 rpm" and check["holds"] == "partly"
    assert check["map"] == ["✓✓✗✗✗", "✓✓✗✗✗", "✓✓✓✗✗", "✓✓✓✗✗"]
    assert check["passing"] == "10 of 20"


def test_the_grid_cell_matches_a_single_calculation():
    result = grid()
    single = m.calculate(
        CRITICAL_SPEED["formula_id"],
        {**CRITICAL_SPEED["inputs"], "supportSpanA": "1000 mm", "rootDiameter": "14 mm"},
    )
    exact = single["exact"]["criticalSpeed"]["value"] * 60 / (2 * math.pi)
    assert result["tables"]["cs.criticalSpeed [rpm]"][2][3] == float(f"{exact:.6g}")


def test_limits_and_mistakes():
    too_many = grid(x=("400 mm", "1200 mm", 21), y=("10 mm", "16 mm", 20))
    assert too_many["code"] == "invalid_input" and "at most 400" in too_many["message"]
    same = grid(vary_y="cs.supportSpanA")
    assert "different inputs" in same["message"]
    wrong = grid(y=("10 kg", "16 kg", 3))
    assert "'kg' is not a unit" in wrong["message"]
    missing = grid(track=["cs.nothing"])
    assert "Not numeric outputs" in missing["message"]


def test_points_the_engine_rejects_are_marked():
    result = grid(y=("-2 mm", "12 mm", 2), checks=None)
    table = result["tables"]["cs.criticalSpeed [rpm]"]
    assert table[0] == [None] * 5 and None not in table[1]
    assert len(result["errors"]) == 5 and "null: not evaluated" in result["legend"]


def test_deterministic():
    assert grid() == grid()


def test_sweep_grid_over_mcp_stdio():
    import json
    import sys

    import anyio
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters

    server = StdioServerParameters(command=sys.executable, args=["-m", "mechcalc.mcp_server"])
    arguments = {
        "steps": [CRITICAL_SPEED],
        "vary_x": "cs.supportSpanA",
        "x_range": {"start": "400 mm", "stop": "1200 mm", "points": 5},
        "vary_y": "cs.rootDiameter",
        "y_range": {"start": "10 mm", "stop": "16 mm", "points": 4},
        "track": ["cs.criticalSpeed"],
        "checks": [{"output": "cs.criticalSpeed", "at_least": "3000 rpm"}],
    }

    async def body():
        async with Client(server) as client:
            return await client.call_tool("sweep_grid", arguments)

    result = anyio.run(body)
    assert not result.is_error
    data = json.loads(result.content[0].text)
    assert data["checks"][0]["map"][0] == "✓✓✗✗✗"
