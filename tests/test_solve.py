"""solve: the input value at which an output meets a target, found by grid scan + bisection."""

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
# Simply supported beam, 1000 N at position a on a 1 m span: M = P a (L - a) / L, at most
# 250 N*m at mid-span, so a moment target below that is met at two positions.
BEAM = {
    "id": "b",
    "formula_id": "beam.simply-supported-offset-load.v1",
    "inputs": {
        "load": "1000 N",
        "length": "1000 mm",
        "loadPosition": "500 mm",
        "elasticModulus": "205 GPa",
        "secondMoment": "1e-6 m^4",
    },
}


def steps(*items):
    return [m.Step(**item) for item in items]


def solve_span(**kwargs):
    args = dict(
        steps=steps(CRITICAL_SPEED),
        vary="cs.supportSpanA",
        output="cs.criticalSpeed",
        target="3000 rpm",
        low="400 mm",
        high="1200 mm",
    )
    return m.solve(**{**args, **kwargs})


def solve_moment(target, low="10 mm", high="990 mm", **kwargs):
    return m.solve(
        steps(BEAM), "b.loadPosition", "b.maximumBendingMoment", target, low, high, **kwargs
    )


def test_span_for_3000_rpm_agrees_with_the_sweep_boundary():
    result = solve_span()
    (root,) = result["roots"]
    assert root["value"] == "777.1744 mm"
    assert root["output"] == "3000 rpm" and root["crossing"] == "falling"
    swept = m.sweep(
        steps(CRITICAL_SPEED),
        "cs.supportSpanA",
        "400 mm",
        "1200 mm",
        points=9,
        checks=[m.Check(output="cs.criticalSpeed", at_least="3000 rpm")],
    )["checks"][0]
    assert swept["boundaries"] == ["777.1744 mm"]
    (lo, hi), (slo, shi) = root["bracket"], swept["brackets"][0]
    assert math.isclose(lo, slo, rel_tol=1e-12) and math.isclose(hi, shi, rel_tol=1e-12)
    # The same target written in another unit gives the same root.
    assert solve_span(target=f"{100 * math.pi!r} rad/s")["roots"][0]["value"] == "777.1744 mm"


def test_solved_chain_goes_straight_into_a_report():
    (root,) = solve_span()["roots"]
    span = root["steps"][0]["inputs"]["supportSpanA"]
    assert span.startswith("777.1744 mm (assumed: solved so that cs.criticalSpeed = 3000 rpm")
    assert root["steps"][0]["inputs"]["rootDiameter"] == "12 mm"
    sheet = m.calculation_report(steps(*root["steps"]))
    assert not sheet.startswith("Error") and "777.1744" in sheet


def test_one_sided_target_keeps_the_written_value_on_the_side_that_holds():
    (root,) = solve_span(relation="at_least")["roots"]
    assert root["value"] == "777.1743 mm" and root["holds_when"] == "supportSpanA ≤ 777.1743 mm"
    (upper,) = solve_span(relation="at_most")["roots"]
    assert upper["value"] == "777.1744 mm" and upper["holds_when"] == "supportSpanA ≥ 777.1744 mm"
    # A bare number is read in the unit the output is shown in (rpm), as in sweep checks.
    assert solve_span(target="3000", relation="at_least")["roots"][0]["value"] == "777.1743 mm"


def test_two_roots_of_a_quadratic_output():
    result = solve_moment("160 N*m")
    values = [root["value"] for root in result["roots"]]
    assert values == ["200 mm", "800 mm"]
    assert [root["crossing"] for root in result["roots"]] == ["rising", "falling"]
    for root in result["roots"]:
        lo, hi = root["bracket"]
        assert hi - lo < 1e-9 and root["output"] == "160 N·m"


def test_tolerance_stops_the_bisection_early_and_rounds_to_it():
    result = solve_moment("100 N*m", tolerance="0.5 mm")
    first, second = result["roots"]
    assert first["value"] == "112.8 mm" and second["value"] == "887.2 mm"
    lo, hi = first["bracket"]
    assert hi - lo <= 0.5 and lo <= 112.7016654 <= hi  # 500 - sqrt(150000)
    assert "tolerance" in solve_moment("100 N*m", tolerance="-1 mm")["message"]


def test_root_on_a_grid_point_is_exact():
    result = solve_moment("160 N*m", low="0.2 m", high="0.4 m", points=3)
    (root,) = result["roots"]
    assert root["value"] == "0.2 m" and root["bracket"] == [0.2, 0.2]


def test_no_crossing_reports_the_output_range():
    result = solve_moment("300 N*m")
    assert result["code"] == "no_crossing"
    assert result["min"] == "9.9 N·m" and result["max"] == "250 N·m"
    assert "does not reach 300 N*m" in result["message"]
    held = solve_span(target="500 rpm", relation="at_least")
    assert held["code"] == "no_crossing" and "holds everywhere" in held["message"]


def test_roots_hidden_between_grid_points_are_refused():
    # Grid 100, 400, 700, 1000 mm: 90, 240, 210, 0 N*m, all below 249, but the moment peaks
    # at 250 N*m at 500 mm, so 249 N*m is crossed twice between 400 and 700 mm.
    hidden = solve_moment("249 N*m", low="100 mm", high="1000 mm", points=4)
    assert hidden["code"] == "hidden_roots" and "Increase points" in hidden["message"]
    found = solve_moment("249 N*m", low="100 mm", high="1000 mm", points=41)
    assert [r["value"] for r in found["roots"]] == ["468.3772 mm", "531.6228 mm"]
    # A turn that stays clear of the target is not a hidden root.
    clear = solve_moment("251 N*m", low="100 mm", high="1000 mm", points=4)
    assert clear["code"] == "no_crossing"


def test_unit_mismatches_are_refused():
    wrong_target = solve_moment("300 rpm")
    assert (
        wrong_target["code"] == "invalid_units" and "units of the output" in wrong_target["message"]
    )
    wrong_range = solve_moment("100 N*m", low="10 kg", high="990 kg")
    assert wrong_range["code"] == "invalid_units" and "'kg' is not a unit" in wrong_range["message"]
    mixed = solve_moment("100 N*m", low="10 mm", high="0.9 m")
    assert "same unit" in mixed["message"]
    assert "smaller" in solve_moment("100 N*m", low="900 mm", high="100 mm")["message"]


def test_pressure_targets_keep_their_reference():
    gauge = {
        "id": "p",
        "formula_id": "pressure.absolute-from-gauge.v1",
        "inputs": {"gaugePressure": "6 bar(g)", "ambientAbsolutePressure": "101.325 kPa(a)"},
    }
    solve = m.solve
    args = (steps(gauge), "p.gaugePressure", "p.absolutePressure")
    (root,) = solve(*args, "700 kPa(a)", "5 bar(g)", "7 bar(g)")["roots"]
    assert root["value"] == "5.98675 bar(g)"
    assert "absolute pressure" in solve(*args, "700 kPa", "5 bar(g)", "7 bar(g)")["message"]


def test_deterministic():
    assert solve_moment("160 N*m") == solve_moment("160 N*m")


def test_solve_over_mcp_stdio():
    import json
    import sys

    import anyio
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters

    server = StdioServerParameters(command=sys.executable, args=["-m", "mechcalc.mcp_server"])
    arguments = {
        "steps": [BEAM],
        "vary": "b.loadPosition",
        "output": "b.maximumBendingMoment",
        "target": "160 N*m",
        "low": "10 mm",
        "high": "990 mm",
    }

    async def body():
        async with Client(server) as client:
            return await client.call_tool("solve", arguments)

    result = anyio.run(body)
    assert not result.is_error
    roots = json.loads(result.content[0].text)["roots"]
    assert [root["value"] for root in roots] == ["200 mm", "800 mm"]
