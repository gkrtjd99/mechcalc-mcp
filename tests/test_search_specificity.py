"""Specificity in search: rare terms outweigh common ones, general quantity words alone never
make a strong match, a named family goes ahead of a shared phenomenon, and a chain of results
is offered when no single formula covers the query."""

from __future__ import annotations

import pytest

from mechcalc import catalog, engine, mcp_server


def relevance(formula_id: str, query: str) -> dict:
    return catalog.relevance(engine.get_formula(formula_id), query)


def ranked(query: str, limit: int = 10) -> list[str]:
    return [formula["id"] for formula, _ in catalog.search(query, limit=limit)]


# --- match level ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "query",
    [
        "heating energy to raise the temperature of a mass",
        "질량 가열 온도 상승 열량",
        "force and speed",
    ],
)
def test_general_words_alone_never_make_a_strong_match(query):
    found = mcp_server.search_formulas(query)
    assert found["items"]
    assert all(item["match"] != "strong" for item in found["items"])
    assert "general quantities" in found["note"]


def test_a_formula_sharing_only_general_words_is_not_anchored():
    # The brake formula has energy and temperature rise, but nothing the query names.
    found = relevance("brake.slip-energy-temperature-rise.v1", "energy and temperature rise")
    assert found["coverage"] == 1.0
    assert not found["anchored"] and found["general_only"]
    named = relevance("brake.slip-energy-temperature-rise.v1", "brake temperature rise")
    assert named["coverage"] == 1.0 and named["anchored"]


def test_rare_terms_outweigh_common_ones():
    # 'bolt' is rare and 'torque' common, but a formula without the torque is not a strong
    # match for a torque question.
    shear = relevance("joint.bolt-group-direct-shear.v1", "bolt torque")
    torque = relevance("joint.fastener-nominal-effective-torque.v1", "bolt torque")
    assert shear["unmatched"] == ["torque"]
    assert mcp_server.PARTIAL_MATCH <= shear["coverage"] < mcp_server.STRONG_MATCH
    assert torque["coverage"] == 1.0 and torque["anchored"]


@pytest.mark.parametrize(
    "query",
    ["Euler buckling of a steel column", "강재 기둥 오일러 좌굴", "스테인리스 기둥 좌굴"],
)
def test_material_words_never_count_against_a_match(query):
    found = relevance("column.euler-critical-load.v1", query)
    assert found["coverage"] == 1.0, found
    assert found["unmatched"] == []


def test_material_and_medium_words_count_when_found():
    found = relevance("fluid.water-air-properties.v1", "water viscosity")
    assert found["matched"] == ["water", "viscosity"]


def test_a_term_no_formula_has_weighs_most():
    common = catalog.query_units("load")[0]
    unknown = catalog.query_units("gasket")[0]
    assert catalog._unit_weight(unknown[1]) > catalog._unit_weight(common[1])


# --- order ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "query", ["buckling of a steel column under axial load", "steel column buckling"]
)
def test_a_named_family_goes_ahead_of_a_shared_phenomenon(query):
    top = ranked(query, 2)
    assert all(formula_id.startswith("column.") for formula_id in top), top


def test_a_formula_with_the_family_name_in_its_title_is_not_passed():
    # structure.beam-deflection is titled 'Beam deflection': beam.* formulas do not jump it.
    assert ranked("beam deflection")[0] == "structure.beam-deflection.v1"


def test_order_within_the_named_family_stays_as_scored():
    terms = catalog.query_terms("ball screw critical speed")
    plain = sorted(
        ((formula, catalog.score(formula, terms, [])) for formula in engine.formulas()),
        key=lambda item: (-item[1], item[0]["id"]),
    )
    expected = [formula["id"] for formula, points in plain if points > 0][:10]
    assert ranked("ball screw critical speed") == expected


# --- glossary ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("query", "spelling"),
    [
        ("ANR", "standard flow"),
        ("PCD", "pitch diameter"),
        ("호스", "pipe"),
        ("강관", "pipe"),
        ("비열", "specific heat"),
        ("들 수 있는", "holding"),
        ("유속", "flow velocity"),
        ("1자유도계", "single degree of freedom"),
    ],
)
def test_abbreviations_and_names_from_the_catalog_expand(query, spelling):
    units = catalog.query_units(query)
    assert len(units) == 1, units
    assert spelling in units[0][1]


def test_generic_and_context_words_are_kept_apart():
    assert not catalog._generic_keys() & catalog._context_keys()
    assert {"temperature", "force", "하중"} <= catalog._generic_keys()
    assert {"steel", "공기", "부품"} <= catalog._context_keys()


def test_english_words_make_one_term_only_as_a_glossary_phrase():
    # 'air flow' in 'how fast does air flow' is not 'airflow' (the cooling air volume).
    surfaces = [unit[0] for unit in catalog.query_units("how fast does air flow through a hose")]
    assert "air flow" not in surfaces and "hose" in surfaces
    assert [unit[0] for unit in catalog.query_units("ball screw lead")] == ["ball screw", "lead"]


# --- chains -----------------------------------------------------------------------------------


def test_links_need_the_same_kind_and_name():
    section = engine.get_formula("section.hollow-round.v1")
    column = engine.get_formula("column.euler-critical-load.v1")
    assert ("secondMoment", "secondMoment") in catalog._links(section, column)
    # A pipe's heat-exchange length is not a column length.
    pipe = engine.get_formula("fluid.constant-wall-temperature-pipe-length.v1")
    assert catalog._links(pipe, column) == []


@pytest.mark.parametrize("query", ["pipe column buckling", "강관 좌굴"])
def test_a_chain_is_offered_when_results_together_cover_the_query(query):
    found = mcp_server.search_formulas(query)
    assert all(item["match"] != "strong" for item in found["items"])
    note = found["note"]
    assert "chain" in note and "may not have" not in note
    assert "section." in note and "column." in note
    assert note.index("section.") < note.index("column.")


def test_no_chain_when_nothing_links():
    formulas = [
        engine.get_formula(i)
        for i in ("weld.fillet-direct-shear.v1", "lighting.lumen-method-count.v1")
    ]
    assert catalog.covering_chain(formulas, "fillet weld lumen", 0.75) == {}


# --- result order and request words ---------------------------------------------------------


@pytest.mark.parametrize(
    ("query", "first"),
    [
        ("pressure loss along a pipe", "fluid.darcy-weisbach-pressure-drop.v1"),
        ("head loss in a water pipe", "fluid.darcy-weisbach-pressure-drop.v1"),
    ],
)
def test_strong_matches_come_before_keyword_neighbours(query, first):
    # Plain keyword scoring ranks thin-wall pipe stress first ('pressure', 'pipe'); the
    # search tool puts the formula that covers the whole query ahead of it.
    items = mcp_server.search_formulas(query)["items"]
    assert items[0]["formula_id"] == first and items[0]["match"] == "strong"
    levels = [item["match"] for item in items]
    assert levels == sorted(levels, key=lambda level: level != "strong")


@pytest.mark.parametrize(
    "query",
    ["motor power and torque relationship", "모터 출력과 토크의 관계식", "모터 토크 출력 상관"],
)
def test_words_asking_for_a_relation_are_not_terms(query):
    units = [unit[0] for unit in catalog.query_units(query)]
    assert not {"relationship", "관계식", "관계", "상관"} & set(units)
    found = mcp_server.search_formulas(query)
    assert "mechanics.rotational-power.v1" in [item["formula_id"] for item in found["items"]]
    assert "note" not in found


def test_selection_words_are_general():
    # 'sizing' or '선정' says what is wanted; alone it anchors nothing.
    assert catalog._unit_kind(("선정", ())) == "generic"
    assert catalog._unit_kind(("sizing", ())) == "generic"


@pytest.mark.parametrize(
    "query", ["에어 실린더 보어 선정", "air cylinder bore selection", "실린더 내경 고르기"]
)
def test_cylinder_bore_queries_find_the_sizing_formula(query):
    items = mcp_server.search_formulas(query)["items"]
    assert items[0]["formula_id"] == "pneumatic.bore-from-force.v1"
    assert items[0]["match"] == "strong"
