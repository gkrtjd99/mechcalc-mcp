"""Search on questions put the way designers talk: everyday objects and colloquial verbs do not
count against a match, missing engineering words and dimensionless symbols are understood, a top
hit that gives what is asked about the part it names needs no 'may not have' note, hits list the
formulas that compute inputs a designer seldom knows, and a chain is offered only when its last
step answers the question."""

from __future__ import annotations

import pytest

from mechcalc import catalog, engine, mcp_server


def found(query: str, limit: int = 5) -> dict:
    return mcp_server.search_formulas(query, limit=limit)


def ids(query: str, limit: int = 5) -> list[str]:
    return [item["formula_id"] for item in found(query, limit)["items"]]


def spellings(term: str) -> tuple[str, ...]:
    units = catalog.query_units(term)
    assert len(units) == 1, units
    return units[0][1]


def kinds(query: str) -> dict[str, str]:
    units = catalog.query_units(query)
    return {
        unit[0]: kind for unit, kind in zip(units, catalog._query_kinds(units, query), strict=True)
    }


# --- 1. everyday objects, places and colloquial verbs ---------------------------------------


@pytest.mark.parametrize(
    "word", ["물탱크", "제어반", "작업대", "프레임", "기계", "water tank", "control panel", "box"]
)
def test_everyday_objects_and_places_are_objects(word):
    assert catalog._unit_kind((word, ())) == "object"


@pytest.mark.parametrize(
    ("query", "word"),
    [
        ("돌려도", "돌려"),
        ("세우면", "세우"),
        ("옮기면", "옮기"),
        ("얹으면", "얹"),
        ("박으면", "박"),
    ],
)
def test_colloquial_verb_endings_come_off_and_the_verb_counts_only_when_found(query, word):
    assert kinds(query) == {word: "verb"}


def test_a_doubt_ending_comes_off_a_context_word():
    # '버틸까' is '버틸' (withstand), a context word.
    assert kinds("버틸까") == {"버틸": "context"}


@pytest.mark.parametrize(
    ("query", "family"),
    [
        ("작업대 위에 얹은 단순지지보 처짐", "beam."),
        ("how far does a beam holding up a storage tank deflect", "beam."),
        ("제어 판넬 발열 120W 냉각 팬 풍량", "fluid.sensible-cooling-airflow"),
        ("cooling fan airflow for an electrical cabinet with 300 W inside", "fluid.sensible"),
        ("축을 2000rpm으로 돌려도 비틀림 응력 괜찮을까", "shaft."),
        ("체인 걸어서 돌리면 안전율", "chain.working-load-safety"),
        ("기계 프레임 강성 3000 N/mm 질량 120kg 고유진동수", "structure.single-dof-frequency"),
        ("컨베이어로 상자 옮기면 구동 토크", "conveyor.drive-load"),
    ],
)
def test_objects_and_verbs_do_not_make_a_note(query, family):
    result = found(query)
    assert "note" not in result, result.get("note")
    assert any(item["formula_id"].startswith(family) for item in result["items"])


def test_an_object_still_anchors_when_the_formula_has_it():
    # The step-response formula is about a frame.
    match = catalog.relevance(
        engine.get_formula("vibration.step-force-response.v1"), "프레임 최대 변위"
    )
    assert match["anchored"] and "프레임" in match["matched"]


def test_verbs_and_objects_do_not_order_korean_results():
    # Words of the setting neither pull nor push a formula: the same top hit with and without.
    assert ids("단순지지보 처짐")[:3] == ids("작업대 위 단순지지보 처짐")[:3]


@pytest.mark.parametrize(
    "query",
    [
        "제어반 도장 색상",
        "물탱크 수질 검사 주기",
        "tank painting cost",
        "frame rate of a camera",
        "how many workers for the production line",
        "로봇 청소기 배터리 수명",
        "작업자 근무 시간 계산",
        "machine learning model size",
    ],
)
def test_out_of_domain_queries_with_objects_still_get_the_note(query):
    result = found(query)
    assert all(item["match"] != "strong" for item in result["items"])
    if result["items"]:
        assert "may not have this calculation" in result["note"]


def test_words_that_qualify_any_quantity_name_no_calculation():
    for word in ("rate", "factor", "coefficient", "number"):
        assert catalog._unit_kind((word, ())) == "generic"


# --- 2. missing engineering words and dimensionless symbols ---------------------------------


@pytest.mark.parametrize(
    ("term", "meaning"),
    [
        ("간섭량", "interference"),
        ("응력진폭", "alternating stress"),
        ("교번응력", "alternating stress"),
        ("응력수정계수", "stress correction factor"),
        ("응력집중계수", "stress concentration"),
        ("치", "teeth"),
        ("치수", "dimensions"),
        ("Re", "reynolds"),
        ("Re수", "reynolds"),
        ("Pr", "prandtl"),
        ("Nu", "nusselt"),
        ("레이놀즈수", "reynolds"),
        ("열전도율", "thermal conductivity"),
        ("감쇠비", "damping ratio"),
        ("골경", "root diameter"),
        ("나선각", "helix angle"),
    ],
)
def test_engineering_words_and_symbols_mean_their_terms(term, meaning):
    assert meaning in spellings(term)


def test_a_fit_and_its_interference_are_kept_apart():
    # The fit names the part; the interference is a quantity.
    assert "interference" not in spellings("억지끼워맞춤")
    assert "interference fit" not in spellings("간섭량")


def test_a_short_symbol_counts_only_when_written():
    # For '누셀트' the symbol 'nu' would also find the ν of a kinematic viscosity.
    assert "nu" not in spellings("누셀트")
    assert "nu" in spellings("Nu")


@pytest.mark.parametrize(
    ("query", "first"),
    [
        ("Re 3000일 때 층류 마찰계수", "fluid.laminar-circular-pipe-darcy-factor.v1"),
        ("Nu 100일때 원형관 열전달계수", "fluid.circular-pipe-heat-transfer-coefficient.v1"),
        ("Pr 수 구하기", "fluid.prandtl-number.v1"),
        ("교번응력 평균응력 피로 안전율", "fatigue.mean-stress-safety.v1"),
        ("간섭량 20um 면압", "fit.interference-pressure.v1"),
        ("push force of a 50 mm bore cylinder at 5 bar", "pneumatic.theoretical-force.v1"),
    ],
)
def test_queries_with_symbols_and_shop_words_find_their_formula(query, first):
    result = found(query)
    assert "note" not in result, result.get("note")
    assert first in [item["formula_id"] for item in result["items"][:3]]


def test_a_value_after_a_korean_word_belongs_to_that_word():
    # '20um' is the interference's; the contact pressure is asked for.
    asked = [unit[0] for unit in catalog.asked_quantities("억지끼워맞춤 간섭량 20um 면압")]
    assert asked == ["면압"]
    assert catalog._given("stroke", "a 100 mm stroke cylinder")


# --- 3. a top hit that answers needs no note ------------------------------------------------


def test_a_top_hit_that_gives_the_asked_quantity_of_the_named_part_answers():
    # The angle of twist of the shaft; the motor and the pulley are only what sits on it.
    query = "모터 축에 풀리 끼우면 축 비틀림 각"
    result = found(query)
    assert result["items"][0]["formula_id"] == "shaft.angle-of-twist.v1"
    assert result["items"][0]["match"] != "strong"
    assert "note" not in result


def test_a_word_no_formula_has_keeps_the_note():
    # Creep may be the calculation the engine lacks.
    query = "외팔보 끝단 크리프 처짐"
    result = found(query)
    assert "may not have this calculation" in result["note"]
    pool = mcp_server._runnable_hits(query, mcp_server.CHAIN_POOL)
    assert not catalog.answers_query(pool[0], pool, query)


def test_a_hit_that_does_not_give_the_asked_quantity_does_not_answer():
    query = "모터 축에 풀리 끼우면 축 비틀림 각"
    pool = mcp_server._runnable_hits(query, mcp_server.CHAIN_POOL)
    key = engine.get_formula("key.parallel-key-stress.v1")
    assert not catalog.answers_query(key, pool, query)


def test_a_lacking_word_that_another_answer_has_keeps_the_note():
    # Both formulas give a deflection; only the second is about the guided end.
    query = "fixed guided cantilever deflection"
    cantilever = engine.get_formula("beam.cantilever-end-load.v1")
    guided = engine.get_formula("beam.fixed-guided-end-load.v1")
    assert not catalog.answers_query(cantilever, [cantilever, guided], query)


# --- 4. formulas that compute an input a designer seldom knows ------------------------------


def feeds_of(formula_id: str, query: str = "") -> dict[str, list[str]]:
    return catalog.feeds(engine.get_formula(formula_id), query=query)


def test_a_heat_transfer_coefficient_needs_a_nusselt_number():
    feeds = feeds_of("fluid.circular-pipe-heat-transfer-coefficient.v1")
    assert set(feeds) == {"nusseltNumber"}
    assert all("nusselt" in formula_id for formula_id in feeds["nusseltNumber"])


def test_a_nusselt_number_needs_reynolds_and_prandtl_numbers():
    feeds = feeds_of("fluid.dittus-boelter-heating-nusselt.v1")
    assert feeds["prandtlNumber"] == ["fluid.prandtl-number.v1"]
    assert all("reynolds" in formula_id for formula_id in feeds["reynoldsNumber"])


def test_a_natural_frequency_needs_a_stiffness_that_a_beam_can_give():
    feeds = feeds_of("structure.single-dof-frequency.v1")["stiffness"]
    assert feeds[0] == "structure.equivalent-stiffness.v1"
    assert any(formula_id.startswith("beam.") for formula_id in feeds)


def test_an_input_the_query_gives_is_not_fed():
    assert "reynoldsNumber" not in feeds_of(
        "fluid.dittus-boelter-heating-nusselt.v1", "Re 20000 Pr 7 Nusselt number"
    )


@pytest.mark.parametrize(
    ("formula_id", "name"),
    [
        ("shaft.static-minimum-diameter.v1", "safetyFactor"),
        ("vacuum.required-holding-force.v1", "safetyFactor"),
        ("servo.inertia-ratio.v1", "motorInertia"),
        ("linear-guide.modified-rating-life.v2", "loadFactor"),
        ("bearing.basic-rating-life.v2", "dynamicLoadRating"),
    ],
)
def test_chosen_factors_and_data_sheet_values_are_not_fed(formula_id, name):
    assert name not in feeds_of(formula_id)


def test_measured_quantities_are_fed_only_within_the_family():
    # A brake's temperature rise is no allowed rise of cooling air.
    assert "temperatureRise" not in feeds_of("fluid.sensible-cooling-airflow.v1")
    assert feeds_of("belt.drive-geometry.v1")["centreDistance"] == [
        "belt.centre-distance-from-length.v1"
    ]


def test_feeds_are_short_and_on_the_top_hits_only():
    items = found("원형관 열전달계수", limit=6)["items"]
    assert items[0]["feeds"]["nusseltNumber"]
    for item in items:
        assert all(len(value) <= catalog.FEED_LIMIT for value in item.get("feeds", {}).values())
    assert all("feeds" not in item for item in items[mcp_server.FEED_HITS :])


def test_a_formula_whose_inputs_a_designer_knows_lists_no_feeds():
    assert feeds_of("mechanics.solid-cylinder-inertia.v1") == {}


# --- 5. chains: the last step answers, common kinds link only by name ------------------------


def test_a_chain_ends_with_the_step_that_gives_what_is_asked():
    found_note = found("solid cylinder rotational kinetic energy")["note"]
    assert "chain" in found_note
    assert found_note.index("mechanics.solid-cylinder-inertia") < found_note.index(
        "mechanics.rotational-kinetic-energy"
    )


def test_no_chain_whose_last_step_does_not_answer():
    section = engine.get_formula("section.hollow-round.v1")
    column = engine.get_formula("column.euler-critical-load.v1")
    # Asked for the second moment: the column only takes it.
    assert (
        catalog.covering_chain([section, column], "pipe column second moment of area", 0.75) == {}
    )
    # Asked about buckling: the column is about it.
    chain = catalog.covering_chain([section, column], "pipe column buckling", 0.75)
    assert chain["steps"] == ["section.hollow-round.v1", "column.euler-critical-load.v1"]


def test_no_chain_through_a_common_quantity_the_first_step_is_not_about():
    # The payload formula's acceleration does not make it a step before a conveyor.
    payload = engine.get_formula("ballscrew.inverse-payload.v1")
    conveyor = engine.get_formula("conveyor.drive-load.v2")
    assert catalog._links(payload, conveyor)
    assert catalog._chain_links(payload, conveyor) == []
    assert catalog.covering_chain([conveyor, payload], "conveyor motor power", 0.75) == {}
    assert "chain" not in found("conveyor motor power").get("note", "")


def test_mass_links_only_by_the_same_name():
    block = engine.get_formula("mechanics.rectangular-solid-mass.v1")
    axis = engine.get_formula("ballscrew.axis-acceleration-torque.v1")
    assert all(out == inp for out, inp in catalog._links(block, axis))


@pytest.mark.parametrize(
    "query",
    ["Cylinder rod Euler buckling", "ISO 281 modified rating life", "실린더 로드 좌굴"],
)
def test_a_formula_left_out_of_the_results_still_keeps_the_note(query):
    # The formula that has every word needs review before it runs, so it is not a result; the
    # runnable top hit about another part does not answer the query.
    assert "note" in found(query)


def test_an_output_named_with_its_unit_gives_the_quantity():
    bearing = engine.get_formula("bearing.iso281-modified-life.v1")
    life = catalog.query_units("rating life")[0]
    assert catalog._gives(bearing, life)
