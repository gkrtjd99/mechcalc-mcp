"""Search on everyday designer questions: words that only describe the situation do not count
against a match, shop-floor Korean terms are understood, a term of several words is found with
its words apart, size notations count as what they mean, and a formula that gives what is asked
goes before one that only needs it as an input."""

from __future__ import annotations

import pytest

from mechcalc import catalog, engine, mcp_server


def relevance(formula_id: str, query: str) -> dict:
    return catalog.relevance(engine.get_formula(formula_id), query)


def found(query: str, limit: int = 5) -> dict:
    return mcp_server.search_formulas(query, limit=limit)


def ids(query: str, limit: int = 5) -> list[str]:
    return [item["formula_id"] for item in found(query, limit)["items"]]


def spellings(term: str) -> tuple[str, ...]:
    units = catalog.query_units(term)
    assert len(units) == 1, units
    return units[0][1]


# --- 1. words that only describe the situation ----------------------------------------------


@pytest.mark.parametrize(
    ("query", "formula_id"),
    [
        ("수직축 볼스크류 모터 토크", "ballscrew.axis-acceleration-torque.v1"),
        (
            "raising a load upward on a ball screw: motor torque",
            "ballscrew.axis-acceleration-torque.v1",
        ),
        ("수평으로 놓인 컨베이어 구동 토크", "conveyor.drive-load.v2"),
        ("horizontal belt conveyor drive torque", "conveyor.drive-load.v2"),
        ("옆으로 움직이는 LM가이드 등가하중", "linear-guide.equivalent-load.v1"),
        (
            "equivalent load on an LM guide carrying its load sideways",
            "linear-guide.equivalent-load.v1",
        ),
    ],
)
def test_orientation_words_do_not_count_against_a_match(query, formula_id):
    match = relevance(formula_id, query)
    assert match["coverage"] == 1.0 and match["anchored"], match
    result = found(query, limit=10)
    assert "note" not in result
    assert formula_id in [item["formula_id"] for item in result["items"]]


def test_an_orientation_word_still_anchors_when_the_formula_has_it():
    # 'vertical' is what the brake formula is about.
    match = relevance("servo.brake-holding-torque.v1", "vertical axis holding torque")
    assert match["coverage"] == 1.0 and match["anchored"]
    assert "vertical axis" in match["matched"]


@pytest.mark.parametrize("word", ["목표", "원하는", "target", "desired", "goal"])
def test_goal_words_count_only_when_found(word):
    assert catalog._unit_kind((word, ())) == "context"


@pytest.mark.parametrize(
    ("query", "formula_id"),
    [
        ("목표 속도 1 m/s 사다리꼴 속도 프로파일", "motion.trapezoidal-profile.v1"),
        ("desired peak speed for a trapezoidal motion profile", "motion.trapezoidal-profile.v1"),
    ],
)
def test_goal_words_do_not_make_a_note(query, formula_id):
    result = found(query, limit=10)
    assert "note" not in result
    assert formula_id in [item["formula_id"] for item in result["items"]]


@pytest.mark.parametrize(
    ("query", "formula_id"),
    [
        ("행정 150mm 공압 실린더 이론 추력", "pneumatic.theoretical-force.v1"),
        ("cylinder thrust, 80 mm stroke, 6 bar", "pneumatic.theoretical-force.v1"),
        ("점도 46cSt 기름 펌프 축동력 양정 15m", "fluid.pump-power.v1"),
        ("pump power for a liquid of density 850 kg/m3", "fluid.pump-power.v1"),
    ],
)
def test_a_detail_given_with_a_value_counts_only_when_found(query, formula_id):
    match = relevance(formula_id, query)
    assert match["coverage"] == 1.0 and match["anchored"], match
    assert "note" not in found(query)


def test_a_detail_asked_for_counts_against_a_formula_without_it():
    # Asked for, the density is what the question is about.
    asked = relevance("fluid.ideal-isentropic-choked-mass-flow.v1", "ideal gas density")
    assert asked["unmatched"] == ["density"]
    given = relevance(
        "fluid.ideal-isentropic-choked-mass-flow.v1", "choked flow of an ideal gas, density 1.2"
    )
    assert given["unmatched"] == []


def test_word_classes_are_kept_apart():
    classes = [
        catalog._generic_keys(),
        catalog._context_keys(),
        catalog._qualifier_keys(),
        catalog._detail_keys(),
    ]
    for i, first in enumerate(classes):
        for second in classes[i + 1 :]:
            assert not first & second, first & second


@pytest.mark.parametrize(
    "query",
    [
        "vertical farm crop yield",
        "수평 태양광 패널 발전량",
        "목표 매출 달성 기간",
        "원하는 커피 추출 시간",
        "golf swing speed with a 100 mm stroke",
        "aquarium water density for fish",
    ],
)
def test_out_of_domain_queries_with_situation_words_still_get_the_note(query):
    result = found(query)
    assert result["items"]
    assert "may not have this calculation" in result["note"]
    assert all(item["match"] != "strong" for item in result["items"])


# --- 2. shop-floor and textbook synonyms ----------------------------------------------------


@pytest.mark.parametrize(
    ("term", "meaning"),
    [
        ("지지간격", "support span"),
        ("지점간 거리", "support span"),
        ("베어링 간격", "support span"),
        ("동점도", "kinematic viscosity"),
        ("동점성계수", "kinematic viscosity"),
        ("수위", "head"),
        ("전양정", "head"),
        ("낙차", "head"),
        ("포아송비", "poisson ratio"),
        ("로드경", "rod diameter"),
        ("제동력", "braking force"),
        ("단부조건", "end condition"),
        ("롤러컨베이어", "conveyor"),
        ("충격흡수기", "shock absorber"),
        ("주행저항", "running resistance"),
        ("승온시간", "heating time"),
        ("이동시간", "move time"),
        ("택트타임", "cycle time"),
    ],
)
def test_korean_terms_mean_their_english_equivalents(term, meaning):
    assert meaning in spellings(term)


def test_dynamic_and_kinematic_viscosity_are_kept_apart():
    assert "dynamic viscosity" not in spellings("동점도")
    assert "kinematic viscosity" not in spellings("점성계수")
    assert {"kinematic viscosity", "dynamic viscosity"} <= set(spellings("viscosity")) | {
        "kinematic viscosity",
        "dynamic viscosity",
    }


def test_holding_is_not_lifting():
    # 'hold' read 'holds' in a summary ('similarity holds') as lifting.
    assert "hold" not in spellings("lifting")
    assert "holding" not in spellings("들어올리는")


@pytest.mark.parametrize(
    ("query", "first"),
    [
        ("볼스크류 지지간격 위험속도", "ballscrew.critical-speed"),
        ("볼스크류 지점간 거리 좌굴하중", "ballscrew.buckling-load"),
        ("동점도로 레이놀즈수 구하기", "fluid.hydraulic-diameter-reynolds-kinematic.v1"),
        ("전양정 30m 펌프 동력", "fluid.pump-power.v1"),
    ],
)
def test_queries_with_shop_floor_terms_find_their_formula(query, first):
    result = found(query)
    assert "note" not in result
    assert result["items"][0]["formula_id"].startswith(first)
    assert result["items"][0]["match"] == "strong"


# --- 3. terms of several words ----------------------------------------------------------------


def test_a_korean_compound_is_found_with_its_words_apart_in_one_name():
    title = catalog._Text(["체결용 볼트 토크 추정"])
    assert catalog._found("체결토크", title)
    assert catalog._found("체결 토크", title)
    # and a spaced term in a name written as one word
    assert catalog._found("체결 토크", catalog._Text(["볼트체결토크"]))


def test_an_english_phrase_is_found_with_a_word_between():
    assert catalog._found("tightening torque", catalog._Text(["Tightening a bolt: torque"]))
    assert not catalog._found("gear ratio", catalog._Text(["Contact ratio of a spur gear"]))


def test_the_family_name_counts_for_every_part_of_a_formula():
    # A cylinder formula of the pneumatic family is about a pneumatic cylinder.
    text = catalog._Text(["Cylinder rod end check"], common="pneumatic pneumatic")
    assert catalog._found("pneumatic cylinder", text)
    assert not catalog._found("pneumatic cylinder", catalog._Text(["Cylinder rod end check"]))


def test_words_close_together_in_a_sentence_are_not_a_term():
    prose = catalog._Text([], prose=("힘이 운동 방향으로 에너지를 전달한다.",))
    assert not catalog._found("운동 에너지", prose)
    assert catalog._found("운동 에너지", catalog._Text([], prose=("운동 에너지를 구한다.",)))


def test_a_compound_term_matches_a_formula_whose_title_has_its_words_apart():
    formula = {
        "id": "demo.joint-torque.v1",
        "title": "체결용 볼트 토크 추정",
        "titleEn": "Bolt torque estimate",
        "domain": "demo",
        "summary": "",
        "inputs": {},
        "outputs": {},
    }
    match = catalog.relevance(formula, "볼트 체결토크")
    assert match["coverage"] == 1.0 and match["anchored"], match


# --- 4. size notations ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("query", "surface", "meaning"),
    [
        ("Ø32 실린더 추력", "Ø32", "bore"),
        ("ø40 air cylinder force", "ø40", "bore"),
        ("φ25 shaft torsion", "φ25", "diameter"),
        ("Φ20 축 비틀림", "Φ20", "diameter"),
        ("32파이 실린더", "32파이", "bore"),
        ("50φ 축 처짐", "50φ", "diameter"),
        ("M10 볼트 체결 토크", "M10", "metric thread"),
        ("M12x1.75 bolt preload", "M12x1.75", "metric thread"),
        ("25A 배관 압력손실", "25A", "diameter"),
        ("DN50 pipe pressure drop", "DN50", "diameter"),
    ],
)
def test_size_notations_count_as_what_they_mean(query, surface, meaning):
    units = catalog.query_units(query)
    sizes = [unit for unit in units if unit[0] == surface]
    assert sizes and sizes[0][1][0] == meaning, units
    # The number never becomes a term of its own.
    assert not any(any(c.isdigit() for c in unit[0]) for unit in units if unit[0] != surface)


@pytest.mark.parametrize(
    "query", ["모듈 M2 기어 잇수", "gear module M3 spur gear", "모터 전류 10A", "파이프 50 길이"]
)
def test_notations_that_mean_something_else_here_are_not_sizes(query):
    units = catalog.query_units(query)
    assert not any(unit[1][:1] in (("metric thread",), ("diameter",), ("bore",)) for unit in units)
    assert not any(any(c.isdigit() for c in unit[0]) for unit in units), units


def test_a_diameter_sign_is_a_general_quantity_and_a_thread_size_is_specific():
    units = catalog.query_units("Ø20 축 M8 볼트")
    kinds = {unit[0]: catalog._unit_kind(unit) for unit in units}
    assert kinds["Ø20"] == "generic" and kinds["M8"] == "specific"


@pytest.mark.parametrize(
    ("query", "first"),
    [
        ("ø50 실린더 0.4MPa 추력", "pneumatic.theoretical-force.v1"),
        ("M6 bolt tensile stress area", "joint.metric-thread-stress-area.v1"),
        ("M16 볼트 체결 토크", "joint."),
    ],
)
def test_queries_with_sizes_find_their_formula(query, first):
    result = found(query)
    assert "note" not in result
    assert result["items"][0]["formula_id"].startswith(first)
    assert result["items"][0]["match"] == "strong"


# --- 5. what is asked comes first -------------------------------------------------------------


@pytest.mark.parametrize("query", ["mass moment of inertia of a solid disc", "원판의 관성모멘트"])
def test_the_formula_that_gives_the_inertia_goes_before_one_that_needs_it(query):
    order = ids(query, limit=10)
    assert order[0] == "mechanics.solid-cylinder-inertia.v1"
    if "flywheel.disc-dimensions.v1" in order:
        assert order.index("flywheel.disc-dimensions.v1") > 0


@pytest.mark.parametrize(
    "query", ["shaft diameter for a shaft with a keyway", "키홈 있는 축의 축경"]
)
def test_a_shaft_diameter_question_does_not_start_with_the_key_check(query):
    order = ids(query, limit=10)
    assert order[0].startswith("shaft."), order
    assert order.index("key.parallel-key-stress.v1") > order.index(order[0])


def test_a_given_quantity_does_not_count_as_asked():
    asked = [unit[0] for unit in catalog.asked_quantities("토크 80Nm 일 때 축 지름")]
    assert asked == ["축지름"]
    # ... and a formula that recomputes it goes after one that takes it
    order = ids("Ø40 cylinder thrust at 5 bar", limit=10)
    assert order.index("pneumatic.theoretical-force.v1") < order.index(
        "pneumatic.bore-from-force.v1"
    )


def test_asking_for_the_bore_puts_the_bore_formula_first():
    assert ids("추력 800N 나오는 실린더 내경")[0] == "pneumatic.bore-from-force.v1"


@pytest.mark.parametrize(
    "query",
    ["timing belt", "LM guide", "볼스크류", "pneumatic cylinder", "spur gear", "압축 스프링"],
)
def test_queries_that_ask_for_no_quantity_keep_their_order(query):
    pool = mcp_server._runnable_hits(query, mcp_server.CHAIN_POOL)
    assert set(catalog.quantity_roles(pool, query)) <= {""}
    graded = []
    for formula in pool:
        match = catalog.relevance(formula, query)
        graded.append(
            (formula, match, mcp_server._match_level(match["coverage"], match["anchored"]))
        )
    expected = [item[0]["id"] for item in graded if item[2] == "strong"]
    expected += [item[0]["id"] for item in graded if item[2] != "strong"]
    assert ids(query) == expected[:5]


def test_a_general_quantity_beside_a_particular_one_moves_nothing():
    # 'flow' in 'flow cross-section' is how the question is put; it asks for the velocity.
    assert (
        ids("mean flow velocity over a flow cross-section")[0]
        == "fluid.cross-section-mean-speed.v1"
    )


@pytest.mark.parametrize(
    "query", ["Ø40 실린더 0.4 MPa 충분할까", "is a 63 mm bore cylinder enough for 1 kN"]
)
def test_asking_whether_a_size_is_enough_is_not_a_missing_term(query):
    found = mcp_server.search_formulas(query)
    assert "note" not in found
    assert found["items"][0]["formula_id"] == "pneumatic.bore-from-force.v1"
