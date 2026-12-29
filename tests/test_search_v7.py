"""Search v7: a formula's own inputs and choice values named in the query are conditions of that
formula ('... with load factor', '효율 주고 ...', '... hot rolled'), Korean condition words are
filler, a text output's states ('laminar', 'turbulent') are what a formula gives, a measured input
is fed by a same-family formula that works from what a designer has, and a ball screw's torque
asked in Korean reaches the ball screw formulas."""

from __future__ import annotations

import pytest

from mechcalc import catalog, engine, mcp_server


def found(query: str, limit: int = 5) -> dict:
    return mcp_server.search_formulas(query, limit=limit)


def ids(query: str, limit: int = 5) -> list[str]:
    return [item["formula_id"] for item in found(query, limit)["items"]]


def formula(formula_id: str) -> dict:
    return next(f for f in engine.formulas() if f["id"] == formula_id)


def terms(query: str) -> list[str]:
    return [unit[0] for unit in catalog.query_units(query)]


# --- 1. inputs and choice values are conditions of the formula ------------------------------


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("endurance limit of a hot rolled part", "fatigue.endurance-limit.v1"),
        ("short shoe brake lever force, self-energising", "brake.short-shoe.v1"),
        ("ball screw critical speed fixed-supported", "ballscrew.critical-speed-envelope.v2"),
        ("spring wire allowable stress for music wire", "spring.wire-strength.v1"),
        ("compression spring buckling with clamped-free ends", "spring.compression-buckling.v1"),
    ],
)
def test_a_choice_value_counts_as_matched_for_its_formula(query, expected):
    result = found(query)
    assert result["items"][0]["formula_id"] == expected
    assert result["items"][0]["match"] == "strong"
    assert "note" not in result


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("pneumatic cylinder bore with load factor", "pneumatic.bore-from-force.v1"),
        ("linear guide life with load factor", "linear-guide.modified-rating-life.v2"),
        ("bending stress from moment and section modulus", "beam.bending-stress.v1"),
        ("굽힘 모멘트와 단면계수로 굽힘응력", "beam.bending-stress.v1"),
        ("볼스크류 수명 하중계수 주고", "ballscrew.life.v1"),
        ("하중계수를 넣으면 볼스크류 수명", "ballscrew.life.v1"),
    ],
)
def test_naming_an_input_does_not_pull_formulas_about_it_ahead(query, expected):
    result = found(query)
    assert result["items"][0]["formula_id"] == expected
    assert "note" not in result


def test_a_word_only_another_formula_has_keeps_the_note():
    # No endurance-limit formula takes a gear ratio.
    result = found("endurance limit with gear ratio")
    assert result["items"][0]["formula_id"] == "fatigue.endurance-limit.v1"
    assert result["items"][0]["match"] != "strong"
    assert "note" in result


@pytest.mark.parametrize(
    ("term", "query", "expected"),
    [
        ("gear ratio", "output torque with gear ratio", True),
        ("gear ratio", "gear ratio with a 20 tooth pinion", False),
        # written also where it is asked
        ("speed", "feed speed from rotational speed", False),
        ("효율", "효율을 주고 토크", True),
        ("단면계수", "단면 계수 넣으면 응력", True),
        ("단면계수", "단면계수 구하기", False),
    ],
)
def test_condition_words_mark_a_term_as_given(term, query, expected):
    assert catalog._conditioned(term, query) is expected


def test_a_quantity_written_before_its_head_only_qualifies_it():
    units = catalog.query_units("저항 부하 토크")
    assert catalog._modifiers(units, "저항 부하 토크") == {"저항부하"}
    assert catalog._modifiers(catalog.query_units("저항 부하와 토크"), "저항 부하와 토크") == set()


# --- 2. Korean condition words are filler ---------------------------------------------------


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("하중이 100N일 때 외팔보 처짐", ["하중", "외팔보", "처짐"]),
        ("효율 0.9 주고 볼스크류 부하 토크", ["효율", "볼스크류", "부하토크"]),
        ("외팔보 처짐 하중 기준", ["외팔보", "처짐", "하중"]),
        ("마찰계수 주면 마찰력", ["마찰계수", "마찰력"]),
    ],
)
def test_korean_condition_words_are_left_out(query, expected):
    assert terms(query) == expected


def test_a_korean_condition_word_does_not_make_a_match_partial():
    result = found("효율 0.9 주고 볼스크류 부하 토크")
    assert result["items"][0]["formula_id"] == "ballscrew.load-torque.v2"
    assert result["items"][0]["match"] == "strong"
    assert "note" not in result


# --- 3. a text output's states are what the formula gives -----------------------------------


@pytest.mark.parametrize(
    "query", ["pipe flow laminar or turbulent", "층류 난류 판별", "배관 유동이 층류인지 난류인지"]
)
def test_a_flow_regime_question_finds_the_reynolds_formulas(query):
    result = found(query)
    top = result["items"][0]
    assert "reynolds" in top["formula_id"] and top["match"] == "strong", top
    assert "note" not in result


def test_one_word_states_count_and_a_governing_limit_does_not():
    reynolds = catalog._texts(formula("fluid.circular-pipe-reynolds-dynamic-viscosity.v1"))[1]
    assert catalog._found("turbulent", reynolds)
    # 'buckling' is one of the limits that may govern a ball screw's allowable axial load; it
    # does not make that formula one about buckling.
    envelope = catalog._texts(formula("ballscrew.allowable-axial-load-envelope.v1"))[1]
    assert not catalog._found("buckling", envelope)


# --- 4. feeds for a measured input -----------------------------------------------------------


def test_a_pressure_drop_lists_the_formula_for_its_mean_speed():
    feeds = catalog.feeds(formula("fluid.darcy-weisbach-pressure-drop.v1"))
    assert feeds["meanSpeed"] == ["fluid.cross-section-mean-speed.v1"]
    # A heat-exchange pipe length needs a heat-transfer coefficient: no feed for a length the
    # designer lays out.
    assert "pipeLength" not in feeds


def test_the_darcy_hit_names_the_mean_speed_feed():
    item = found("darcy pressure drop in a pipe")["items"][0]
    assert item["formula_id"] == "fluid.darcy-weisbach-pressure-drop.v1"
    assert item["feeds"]["meanSpeed"] == ["fluid.cross-section-mean-speed.v1"]


# --- 5. further general causes ----------------------------------------------------------------


@pytest.mark.parametrize(
    "query", ["볼스크류 구동 토크", "볼스크류 구동토크 얼마", "볼스크류 축 토크"]
)
def test_a_ball_screw_torque_in_korean_reaches_the_ball_screw_formulas(query):
    top = ids(query, 2)
    assert all(formula_id.startswith("ballscrew.") for formula_id in top), top
    assert not any(formula_id.startswith("conveyor.") for formula_id in ids(query, 3))


def test_a_gear_formula_with_another_ratio_has_no_gear_ratio():
    contact = catalog._texts(formula("gear.contact-ratio.v1"))[0]
    assert not catalog._found("gear ratio", contact)
    assert catalog._found("gear ratio", catalog._texts(formula("gear.train-ratio.v1"))[0])
    assert "gear.contact-ratio.v1" not in ids("기어 기어비", 3)


def test_vacuum_is_not_pneumatic():
    assert all(formula_id.startswith("vacuum.") for formula_id in ids("진공 흡착 면적", 3))
    assert "pneumatic" not in catalog._spellings("진공")


def test_gd_squared_written_apart_is_the_flywheel_effect():
    assert "gd2" in catalog.query_units("gd 2")[0][1]
    result = found("convert gd 2 to moment of inertia")
    assert result["items"][0]["formula_id"] == "mechanics.gd2-inertia.v1"
    assert "note" not in result
