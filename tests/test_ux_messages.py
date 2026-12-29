"""Error messages, search relevance and sheet display that tell a client how to fix its next call."""

from __future__ import annotations

import json

import pytest

from mechcalc import adapter, catalog, engine, materials, mcp_server, report, sheet, units

PNEUMATIC = "pneumatic.theoretical-force.v1"  # inputs: gaugePressure, effectiveArea
THIN_WALL = "pressure.thin-wall-stress.v1"


def record(value, unit=None):
    out = {"value": value, "source": "user_message"}
    if unit is not None:
        out["unit"] = unit
    return out


# --- 1. a wrong input name ----------------------------------------------------------------


def test_wrong_input_name_suggests_the_close_name_and_lists_what_is_missing():
    result = mcp_server.calculate(PNEUMATIC, {"pressure": "5 bar(g)"})
    assert result["status"] == "error" and result["code"] == "invalid_input"
    message = result["message"]
    assert "'pressure'" in message and "gaugePressure" in message
    assert "Did you mean" in message
    # effectiveArea may be replaced by boreDiameter, so only the pressure is always required.
    assert "Required inputs still missing: gaugePressure." in message


def test_wrong_input_name_in_a_chain_and_in_the_engine():
    step = mcp_server.Step(id="cyl", formula_id=PNEUMATIC, inputs={"area": "100 mm2"})
    chained = mcp_server.calculate_chain([step])
    assert chained["code"] == "invalid_input" and "effectiveArea" in chained["message"]
    assert chained["message"].startswith("cyl: ")
    direct = engine.evaluate(PNEUMATIC, {"presure": record(5, "bar(g)")})
    assert direct["suggestions"] == {"presure": ["gaugePressure"]}
    nodes = [{"id": "a", "formulaId": PNEUMATIC, "inputs": {"pressure": record(5, "bar(g)")}}]
    assert "gaugePressure" in engine.evaluate_chain(nodes)["message"]


@pytest.mark.parametrize(
    ("typed", "meant"),
    [("pressure", "gaugePressure"), ("gauge_pressure", "gaugePressure"), ("Area", "effectiveArea")],
)
def test_similar_input_names(typed, meant):
    assert engine.similar_input_names(engine.get_formula(PNEUMATIC), typed)[0] == meant


def test_unrelated_input_name_gets_no_guess():
    assert engine.similar_input_names(engine.get_formula(PNEUMATIC), "colour") == []


# --- 2. a unit that does not fit ----------------------------------------------------------


def test_invalid_unit_names_input_unit_kind_examples_and_pressure_suffix():
    result = mcp_server.calculate(PNEUMATIC, {"gaugePressure": "5 kg", "effectiveArea": "1 cm2"})
    assert result["code"] == "invalid_units"
    message = result["message"]
    for part in ("gaugePressure", "'kg'", "pressure", "mass", "(g)", "'bar(g)'"):
        assert part in message, part
    assert result["examples"] == ["bar(g)", "kPa(g)"] and result["expected"] == "pressure"


def test_unit_of_another_kind_and_unknown_unit():
    message = units.unit_mismatch_message("length", "length", "N")
    assert "'N' is a unit of force" in message and "'mm'" in message
    assert "not a known unit" in units.unit_mismatch_message("x", "torque", "blorp")


def test_pressure_without_its_reference_says_which_suffix():
    result = mcp_server.calculate(PNEUMATIC, {"gaugePressure": "5 bar", "effectiveArea": "1 cm2"})
    assert result["code"] == "invalid_input"  # the code the engine has always used here
    assert "gauge pressure" in result["message"] and "(g)" in result["message"]
    assert "bar(g)" in result["message"]


# --- 3. search relevance ------------------------------------------------------------------

IN_DOMAIN = [
    "ball screw critical speed",
    "bolt tightening torque",
    "timing belt length",
    "thin wall pressure vessel stress",
    "볼스크류 위험속도",
    "공압 실린더 추력",
    "외팔보 처짐",
]
OUT_OF_DOMAIN = [
    "concrete curing time",
    "solar panel output",
    "welding cost estimate",
    "콘크리트 양생 시간",
    "전기차 배터리 주행거리",
]


@pytest.mark.parametrize("query", IN_DOMAIN)
def test_in_domain_queries_are_strong_and_keep_their_order(query):
    found = mcp_server.search_formulas(query)
    assert "note" not in found
    assert found["items"][0]["match"] == "strong"
    # The search order, with the strong matches of the first 20 moved ahead of the rest, and
    # among those the ones that only take the asked quantity as an input last.
    pool = [f for f, _ in catalog.search(query, limit=200) if engine.is_runnable(f)][:20]
    roles = dict(zip((f["id"] for f in pool), catalog.quantity_roles(pool, query), strict=True))
    strong = [
        f["id"]
        for f in pool
        if mcp_server._match_level(
            catalog.relevance(f, query)["coverage"], catalog.relevance(f, query)["anchored"]
        )
        == "strong"
    ]
    strong.sort(key=lambda formula_id: roles[formula_id] == "takes")
    expected = strong + [f["id"] for f in pool if f["id"] not in strong]
    assert [item["formula_id"] for item in found["items"]] == expected[:5]


@pytest.mark.parametrize("query", OUT_OF_DOMAIN)
def test_out_of_domain_queries_say_there_is_no_strong_match(query):
    found = mcp_server.search_formulas(query)
    assert "may not have this calculation" in found["note"]
    assert all(item["match"] != "strong" for item in found["items"])
    assert all(item["unmatched_terms"] for item in found["items"])


def test_relevance_counts_synonyms_and_korean_particles():
    formula = engine.get_formula("fluid.water-dynamic-viscosity-0p1mpa.v1")
    assert catalog.relevance(formula, "물의 점도")["coverage"] == 1.0
    assert catalog.relevance(formula, "")["coverage"] == 0.0


# --- 4. material names --------------------------------------------------------------------


@pytest.mark.parametrize("name", ["water", "8.8", "6204", "air"])
def test_non_material_names_get_no_unrelated_suggestions(name):
    result = materials.lookup(name)
    assert result["code"] == "unknown_material" and result["suggestions"] == []
    assert "lookup_standard" in result["message"]
    assert "search_formulas for fluid properties" in result["message"]


def test_close_material_names_are_still_suggested_and_standard_rows_are_named():
    assert "A6061-T6" in materials.lookup("A6016")["suggestions"]
    assert materials.lookup("SUS303")["suggestions"] == ["SUS304"]
    thread = materials.lookup("M10")
    assert (
        thread["suggestions"] == [] and "lookup_standard(table='metric-thread'" in thread["message"]
    )


# --- 5. sphere stress shows only the sphere -----------------------------------------------


def test_sphere_trace_and_latex_show_only_the_sphere_expression():
    inputs = {
        "internalPressure": "1 MPa(g)",
        "meanDiameter": "500 mm",
        "wallThickness": "5 mm",
        "shape": "sphere",
    }
    result = mcp_server.calculate(THIN_WALL, inputs)
    assert "p·r/(2t)" in result["expression"] and "p·r/t =" not in result["expression"]
    nodes = adapter.build_nodes([{"id": "v", "formula_id": THIN_WALL, "inputs": inputs}])
    latex = report.build(nodes, fmt="json")["model"]["steps"][0]["latex"]
    assert "sigma_\\theta" not in latex and "\\frac{pr}{2t}" in latex
    cylinder = mcp_server.calculate(THIN_WALL, {**inputs, "shape": "cylinder"})
    assert "p·r/t =" in cylinder["expression"]


# --- 6. horsepower ------------------------------------------------------------------------


def test_horsepower_conversions_say_which_horsepower():
    mechanical = mcp_server.convert_unit("1 hp", "W")
    metric = mcp_server.convert_unit("1 PS", "W")
    assert mechanical["value"] == pytest.approx(745.69987) and "mechanical" in mechanical["note"]
    assert metric["value"] == pytest.approx(735.49875) and "metric" in metric["note"]
    assert mcp_server.convert_unit("1 hp(M)", "W")["value"] == metric["value"]
    assert mcp_server.convert_unit("1 hp(I)", "W")["value"] == mechanical["value"]
    assert "note" not in mcp_server.convert_unit("3 kW", "W")


# --- 7 and 8. sheets ----------------------------------------------------------------------

CHAIN = [
    {
        "id": "cyl",
        "formula_id": PNEUMATIC,
        "inputs": {"gaugePressure": "5 bar(g)", "effectiveArea": "100 mm2 (assumed: bore 12)"},
    }
]


def test_korean_sheet_uses_korean_labels_and_keeps_machine_keys(monkeypatch):
    labels = {"gauge pressure": "게이지 압력", "theoretical force": "이론 추력"}
    korean = {**sheet._korean(), **labels}
    korean.pop("effective area", None)
    monkeypatch.setattr(sheet, "_korean", lambda: korean)
    nodes = adapter.build_nodes(CHAIN)
    markdown = report.build(nodes, lang="ko")["text"]
    assert "| 게이지 압력 (gaugePressure) |" in markdown
    assert "**이론 추력 (theoreticalForce)**" in markdown
    assert "| effectiveArea |" in markdown  # no Korean label: the name as it is
    data = json.loads(report.build(nodes, fmt="json", lang="ko")["text"])
    entry = next(e for e in data["inputs"] if e["name"] == "gaugePressure")
    assert entry["label"] == "게이지 압력 (gaugePressure)"
    assert "gaugePressure" in data["replay"]["nodes"][0]["inputs"]
    csv_text = report.build(nodes, fmt="csv", lang="ko")["text"]
    assert ",gaugePressure," in csv_text and "게이지 압력" not in csv_text
    english = report.build(nodes, lang="en")["text"]
    assert "| gaugePressure |" in english


def test_label_key_spells_names_as_phrases():
    assert sheet.label_key("gaugePressure") == "gauge pressure"
    assert sheet.label_key("loadInertiaAtMotorAxis") == "load inertia at motor axis"
    assert sheet.label_key("DNValue") == "dn value"


def test_replay_lists_formula_versions_and_still_verifies():
    built = report.build(adapter.build_nodes(CHAIN), fmt="json")
    assert built["replay"]["formulaVersions"] == {PNEUMATIC: "v1"}
    assert report.verify(built["replay"])["match"] is True
    old = {**built["replay"], "formulaVersions": {"cyl": None}, "graphId": "calcgraph_x"}
    assert "formula version" not in report.verify(old).get("note", "")


def test_formula_version_comes_from_the_id():
    assert engine.formula_version({"id": "ballscrew.critical-speed-envelope.v2"}) == "v2"
    assert engine.formula_version({"id": "x.y", "version": "3"}) == "3"
    assert engine.formula_version({"id": "no-version"}) is None


# --- errors stay MCP errors ---------------------------------------------------------------


def test_new_error_bodies_are_still_flagged_as_tool_errors_over_mcp():
    import sys

    import anyio
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters

    server = StdioServerParameters(command=sys.executable, args=["-m", "mechcalc.mcp_server"])

    async def body():
        async with Client(server) as client:
            wrong = await client.call_tool(
                "calculate", {"formula_id": PNEUMATIC, "inputs": {"pressure": "5 bar(g)"}}
            )
            found = await client.call_tool("search_formulas", {"query": "solar panel output"})
            return wrong, found

    wrong, found = anyio.run(body)
    assert wrong.is_error and "gaugePressure" in wrong.content[0].text
    assert not found.is_error and "may not have this calculation" in found.content[0].text
