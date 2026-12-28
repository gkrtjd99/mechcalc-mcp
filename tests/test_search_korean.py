"""Korean and loosely worded search: glossary expansion, particle stripping, filler, and the
strong/partial verdict that tells a client whether the engine has the calculation at all."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from mechcalc import catalog, engine, mcp_server


def surfaces(query: str) -> list[str]:
    return [unit[0] for unit in catalog.query_units(query)]


def spellings(query: str) -> set[str]:
    return {alt for unit in catalog.query_units(query) for alt in unit[1]}


# --- glossary ---------------------------------------------------------------------------


def test_glossary_is_broad_and_keeps_families_apart():
    path = Path(catalog.__file__).with_name("search_glossary.json")
    groups = json.loads(path.read_text(encoding="utf-8"))["groups"]
    assert len(groups) >= 150
    for group in groups:
        keys = {catalog._key(term) for term in group}
        # A linear guide is not a rolling bearing: merging them pulls bearing formulas first.
        assert not ({"베어링", "bearing"} & keys and {"리니어가이드", "lmguide"} & keys)


# --- expansion ----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("query", "english"),
    [
        ("압력손실", "pressure drop"),
        ("압력 손실", "pressure drop"),
        ("압손", "pressure drop"),
        ("미는 힘", "thrust"),
        ("관성모멘트", "moment of inertia"),
        ("동정격", "dynamic load rating"),
        ("예압", "preload"),
        ("이송 속도", "feed speed"),
        ("감속비", "reduction ratio"),
        ("체결 토크", "tightening torque"),
        ("좌굴", "buckling"),
    ],
)
def test_korean_terms_expand_to_english(query, english):
    assert len(catalog.query_units(query)) == 1
    assert english in spellings(query)


@pytest.mark.parametrize(
    ("variants", "canonical"),
    [
        (["실린더", "씰린더", "에어 실린더"], "pneumatic cylinder"),
        (["볼스크류", "볼스크루", "볼 스크루", "볼나사"], "ball screw"),
        (["리니어 가이드", "LM가이드", "LM 가이드"], "linear guide"),
    ],
)
def test_spelling_and_spacing_variants_are_one_term(variants, canonical):
    for variant in variants:
        assert len(catalog.query_units(variant)) == 1, variant
        assert canonical in spellings(variant), variant


def test_phrases_are_read_so_that_most_words_are_glossary_terms():
    # '압축 스프링' + '상수' would leave '상수' unknown; '압축' + '스프링 상수' does not.
    assert surfaces("압축 스프링 상수") == ["압축", "스프링상수"]


def test_compounds_without_spaces_are_split():
    assert surfaces("실린더추력계산") == ["실린더", "추력"]


# --- particles, endings, filler ---------------------------------------------------------


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("추력은", ["추력"]),
        ("기둥이 좌굴되는 하중을", ["기둥", "좌굴", "하중"]),
        ("보가 얼마나 처지는지", ["보", "처지"]),
        ("외팔보 처짐량", ["외팔보", "처짐량"]),
        ("원판 돌릴때", ["원판", "돌릴"]),
        ("DN값", ["dn값"]),
    ],
)
def test_particles_and_endings_come_off(query, expected):
    assert surfaces(query) == expected


def test_words_known_as_they_are_keep_their_last_syllable():
    # '온도' and '속도' end like the particle '도' but are words in their own right.
    assert surfaces("온도 속도") == ["온도", "속도"]


@pytest.mark.parametrize(
    "query", ["대충 얼마 정도 구해줘", "몇 개 필요해?", "어떻게 계산해줘", "얼마인가요", "20 kg"]
)
def test_filler_and_quantities_are_not_terms(query):
    assert catalog.query_units(query) == []


def test_quantities_and_filler_do_not_count_against_a_match():
    formula = engine.get_formula("joint.fastener-nominal-effective-torque.v1")
    assert catalog.relevance(formula, "M8 볼트 체결 토크 대충")["coverage"] == 1.0


# --- strong for what the engine has, not for what it lacks ------------------------------

IN_DOMAIN = [
    ("공압 실린더 추력", "pneumatic."),
    ("실린더 미는 힘 대충 얼마 나와?", "pneumatic."),
    ("씰린더 추력 계산", "pneumatic."),
    ("기둥이 좌굴되는 하중 구해줘", "column."),
    ("파이프 압손 얼마나 생기나", "fluid.darcy-weisbach-pressure-drop"),
    ("압력 손실 배관 대충", "fluid.darcy-weisbach-pressure-drop"),
    ("원판 돌릴때 관성모멘트 몇이야", "inertia"),
    ("압축 스프링 상수", "spring.compression-rate"),
    ("베어링 동정격 얼마 필요해?", "bearing.required-dynamic-load-rating"),
    ("볼스크류 예압 걸면 토크 얼마?", "ballscrew.preload-torque"),
    ("볼 스크루 수명 몇 시간 정도", "ballscrew."),
    ("M8 볼트 체결 토크 대충", "joint.fastener-nominal-effective-torque"),
    ("축이 비틀리는 각도 계산해줘", "shaft.angle-of-twist"),
    ("보가 얼마나 처지는지 알려줘", "beam."),
    ("컨베이어 모터 토크 얼마 필요해", "conveyor.drive-load"),
    ("감속비 넣으면 모터 토크 얼마 줄어드나", "gear"),
    ("레이놀즈 수", "reynolds"),
    ("리니어 가이드 수명 시간", "linear-guide.modified-rating-life"),
    ("euler buckling load of a column", "column."),
    ("pipe pressure drop darcy", "fluid.darcy-weisbach-pressure-drop"),
]
OUT_OF_DOMAIN = [
    "O-ring squeeze",
    "오링 압축률",
    "태양광 패널 발전량",
    "PCB 패턴 폭 허용 전류",
    "건물 냉방 부하 계산",
    "용접 입열량",
    "기어 소음 데시벨",
    "사출 성형 냉각 시간",
    "판금 전개 길이",
    "HVAC load",
]


@pytest.mark.parametrize(("query", "expected"), IN_DOMAIN)
def test_in_domain_queries_find_a_strong_match(query, expected):
    found = mcp_server.search_formulas(query)
    assert "note" not in found
    strong = [item["formula_id"] for item in found["items"] if item["match"] == "strong"]
    assert any(expected in formula_id for formula_id in strong), (query, strong)


@pytest.mark.parametrize("query", OUT_OF_DOMAIN)
def test_out_of_domain_queries_stay_without_a_strong_match(query):
    found = mcp_server.search_formulas(query)
    assert all(item["match"] != "strong" for item in found["items"])
    if found["items"]:
        assert "may not have this calculation" in found["note"]


# --- English order --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "query",
    ["ball screw critical speed", "pipe pressure drop", "moment of inertia", "bolt torque"],
)
def test_english_queries_keep_plain_keyword_order(query):
    terms = catalog.query_terms(query)
    plain = sorted(
        ((formula, catalog.score(formula, terms, [])) for formula in engine.formulas()),
        key=lambda item: (-item[1], item[0]["id"]),
    )
    expected = [formula["id"] for formula, points in plain if points > 0][:10]
    assert [formula["id"] for formula, _ in catalog.search(query)] == expected
