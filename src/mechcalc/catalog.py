"""Find formulas by keyword, and list them one line each.

Search is plain keyword scoring, so the same query always gives the same order: each query
term scores by where it appears (id 7, title 6, domain and search keywords 5, inputs/outputs 4,
summary 2, LaTeX 1, allowed values of a text input 1). Terms of four or more characters also
match word prefixes. A few synonyms map English and Korean words onto each other, and ``F = ma``
expands to mass and acceleration. A summary is searched in English and in its Korean edition
from ``docs_ko.json``. A quantity the query puts as a condition ('... with gear ratio', 'from
bending moment and section modulus', '효율 주고', '하중 기준') scores at most as an input does
(``_conditioned``), so naming an input does not pull formulas about it ahead.

A query with Korean in it is read through ``search_glossary.json`` instead: particles and verb
endings come off ('추력은' is '추력', '처지는지' is '처지'), filler ('얼마', '대충', '구해줘')
is dropped, spacing does not matter ('압력 손실' is '압력손실'), and each term scores as the
best of its glossary group, so '압손' finds the pressure-drop formula through 'pressure drop'
and a term with many spellings counts no more than one with a single spelling. Queries
without Korean keep the plain scoring above.

In both, a query that names a formula family besides another term ('steel column buckling')
puts that family's formulas about the other term ahead of other families that share only the
phenomenon (``_promote_family``); the order within a family stays as scored.

How well a hit matches (``relevance``) weighs each term by how rare it is in the catalog, leaves
out words that a formula does not have and need not have: a material or medium ('steel',
'공기'), a goal ('target', '목표'), the orientation of the motion ('vertical', '옆으로'), and a
detail given with a value ('stroke 100 mm', '점도 30cSt'). It calls a match strong only when a
specific term, not just general quantities such as temperature or force, is in what the formula
is about. A glossary term of several words also counts with its words apart in one name
('pneumatic' family, 'cylinder' title), and size notations count as what they mean ('Ø32' a
diameter or a cylinder's bore, 'M10' a metric thread). Everyday objects and places ('water
tank', '제어반') and colloquial verbs ('push', '돌려도', '버틸까') count only when found too, and
dimensionless symbols ('Re', 'Nu') mean their numbers. The allowed values of a formula's text
inputs ('machined', 'fixed-free', 'de-energising') are conditions it knows and count as found,
and the one-word states a text output gives ('laminar', 'turbulent') count as what it is about.
When no hit is strong, ``answers_query``
tells whether the top hit still answers (it gives the asked quantity of the part it names, and
what it lacks is only the setting), and ``covering_chain`` looks for two or three results that
feed one another, together cover the query and end with the step that answers.
``quantity_roles`` tells which hits give the quantity the query asks for and which only take it
as an input (a quantity given as a condition, or one that only qualifies the next, as in '부하
토크', is not asked), so the search tool can put the ones that answer first; ``feeds`` lists
the formulas that compute an input a designer seldom knows (a Nusselt number, a stiffness, or a
mean flow speed from a flow rate and a bore).
"""

from __future__ import annotations

import json
import math
import re
import unicodedata
from functools import cache
from itertools import pairwise, permutations
from pathlib import Path
from typing import Any

from . import engine
from . import numeric as num

STOPWORDS = frozenset(
    (
        "a", "an", "and", "about", "calculate", "calculation", "compute", "does", "for",
        "formula", "from", "how", "in", "is", "law", "me", "of", "please", "second", "show",
        "the", "to", "use", "using", "value", "what", "which", "with", "계산", "계산해",
        "공식", "구하기", "구하는", "알려줘",
    )
)  # fmt: skip

SYNONYMS = {
    "acceleration": ["acceleration", "accel", "가속도", "가속", "m/s²"],
    "bearing": ["bearing", "베어링"],
    "ballscrew": ["ballscrew", "볼스크류", "볼 스크류"],
    "force": ["force", "forces", "힘", "하중"],
    "friction": ["friction", "frictional", "마찰", "마찰력"],
    "gripper": ["gripper", "grip", "gripping", "그리퍼", "그리핑", "집게", "파지"],
    "jaw": ["jaw", "finger", "fingers", "손가락", "조"],
    "mass": ["mass", "질량"],
    "mechanics": ["mechanics", "역학", "공통 역학", "기계역학"],
    "pneumatic": ["pneumatic", "공압"],
    "servo": ["servo", "서보", "모터"],
    "torque": ["torque", "토크"],
}

DOMAIN_ALIASES = {
    "mechanics": ["mechanics", "역학", "공통 역학", "기계역학"],
    "gripper": ["gripper", "grip", "gripper mechanics", "그리퍼", "그리퍼 역학", "파지"],
    "bearing": ["bearing", "베어링", "리니어 가이드"],
    "ballscrew": ["ballscrew", "볼스크류", "볼 스크류"],
    "pneumatic": ["pneumatic", "공압"],
    "servo": ["servo", "서보", "모터"],
}

_CAMEL_BOUNDARY = re.compile(r"([a-z0-9])([A-Z])")
_F_EQUALS_MA = re.compile(r"(?<![A-Za-z0-9_])[fF]\s*=\s*[mM]\s*[aA](?![A-Za-z0-9_])")
_F_EQUALS_MA_TERMS = ("mass", "질량", "acceleration", "가속도", "inertial", "force", "힘")
# 'choices' holds the allowed values of a formula's text inputs ('pinned-pinned', 'machined'):
# conditions it knows, so they weigh least. A text output's one-word states ('laminar',
# 'turbulent') are what the formula gives and count with its outputs.
_FIELD_WEIGHTS = (
    ("id", 7), ("title", 6), ("domain", 5), ("keywords", 5), ("inputs", 4), ("outputs", 4),
    ("summary", 2), ("latex", 1), ("choices", 1),
)  # fmt: skip


_HANGUL_SYLLABLE = re.compile("[가-힣]")

# How far a formula of the family the query names may score below one of another family and
# still go ahead of it (see ``_promote_family``): as much as naming its domain gives.
FAMILY_MARGIN = 8
FAMILY_MARGIN_KOREAN = 5


def words(text: str) -> list[str]:
    """Lower-case words of ``text`` in NFKC form ('Tⁿ' is 'tn', 'GD²' 'gd2'): camelCase is
    split, and anything but letters and digits separates words."""
    text = _CAMEL_BOUNDARY.sub(r"\1 \2", unicodedata.normalize("NFKC", text)).lower()
    cleaned = "".join(c if c.isalpha() or unicodedata.category(c)[0] == "N" else " " for c in text)
    return cleaned.split()


def query_terms(query: str) -> list[str]:
    # A size notation ('Ø32', 'M10') is read as the term it stands for (see ``_size_units``).
    sizes, query = _size_units(unicodedata.normalize("NFKC", query))
    # A one-syllable Korean word is a whole noun (키 key, 축 shaft, 핀 pin), so it stays.
    terms = dict.fromkeys(
        word
        for word in [*(w for unit in sizes for w in words(unit[1][0])), *words(query)]
        if (len(word) > 1 or _HANGUL_SYLLABLE.fullmatch(word)) and word not in STOPWORDS
    )
    for canonical, aliases in SYNONYMS.items():
        alias_words = [word for alias in aliases for word in words(alias)]
        if canonical in terms or any(word in terms for word in alias_words):
            terms.update(dict.fromkeys(alias_words))
    if _F_EQUALS_MA.search(query) or "ma" in terms:
        terms.update(dict.fromkeys(_F_EQUALS_MA_TERMS))
    return list(terms)


def domain_terms(domain: str) -> list[str]:
    normalized = " ".join(words(domain))
    aliases = next(
        (
            values
            for key, values in DOMAIN_ALIASES.items()
            if key == normalized or any(" ".join(words(value)) == normalized for value in values)
        ),
        [domain],
    )
    return list(dict.fromkeys(word for alias in aliases for word in words(alias)))


@cache
def _korean() -> dict[str, str]:
    """English catalog text -> its Korean edition, so Korean queries match English summaries."""
    path = Path(__file__).with_name("docs_ko.json")
    return json.loads(path.read_text(encoding="utf-8"))


def _both(text: str) -> str:
    return f"{text} {_korean().get(text, '')}"


def _descriptor_text(descriptors: dict[str, Any]) -> str:
    parts = []
    for name, descriptor in descriptors.items():
        items = [name, descriptor.get("kind"), descriptor.get("unit"), descriptor.get("type")]
        parts.append(" ".join(num.to_text(item) for item in items if num.truthy(item)))
    return " ".join(parts)


def _korean_names(descriptors: dict[str, Any]) -> str:
    """Korean names of inputs or outputs ('springRate' -> '스프링 상수'), where known."""
    names = (_korean().get(" ".join(words(name))) for name in descriptors)
    return " ".join(name for name in names if name)


def _choice_values(descriptors: dict[str, Any], single: bool = False) -> list[str]:
    """Allowed values of the text inputs or outputs ('de-energising', 'laminar'), without
    numbers ('3', '99.9'). With ``single`` only those of a set of one-word values: the states
    a formula tells ('laminar', 'transitional', 'turbulent'). A set with values of several
    words often names the limit or check that governs ('ball-screw-critical-speed',
    'buckling') rather than what the formula gives."""
    found = []
    for descriptor in descriptors.values():
        if not isinstance(descriptor, dict) or descriptor.get("type") != "text":
            continue
        values = [
            words(value)
            for value in descriptor.get("allowedValues") or ()
            if isinstance(value, str)
        ]
        values = [parts for parts in values if any(part.isalpha() for part in parts)]
        if single and any(len(parts) > 1 for parts in values):
            continue
        found.extend(" ".join(parts) for parts in values)
    return list(dict.fromkeys(found))


def _fields(formula: dict[str, Any], korean: bool = False) -> dict[str, list[str]]:
    """The words of each scored field. ``korean`` adds the Korean names of inputs and outputs,
    which only Korean queries can match."""
    inputs, outputs = formula.get("inputs") or {}, formula.get("outputs") or {}
    input_text, output_text = _descriptor_text(inputs), _descriptor_text(outputs)
    if korean:
        input_text += " " + _korean_names(inputs)
        output_text += " " + _korean_names(outputs)
    return {
        "id": words(formula.get("id") or ""),
        "title": words(f"{formula.get('title') or ''} {formula.get('titleEn') or ''}"),
        "domain": words(formula.get("domain") or ""),
        "keywords": words(" ".join(formula.get("keywords") or [])),
        "summary": words(_both(formula.get("summary") or "")),
        "latex": words(formula.get("latex") or ""),
        "inputs": words(input_text),
        "outputs": words(" ".join([output_text, *_choice_values(outputs, single=True)])),
        "choices": words(" ".join(_choice_values(inputs))),
    }


def _points(fields: dict[str, list[str]], term: str, inside: bool = False) -> int:
    """Field weights of every field that has ``term``: as a word, as the start of a word when
    the term has four or more characters, and with ``inside`` also anywhere inside a word
    (Korean compounds: '하중' in '임계하중')."""
    prefix = len(term) >= 4
    return sum(
        weight
        for field, weight in _FIELD_WEIGHTS
        if any(
            word == term or (prefix and word.startswith(term)) or (inside and term in word)
            for word in fields[field]
        )
    )


# What a term the query puts as a condition ('with gear ratio', '효율 주고') scores at most: as
# much as an input that has it, so naming an input does not pull formulas about it ahead.
CONDITION_POINTS = 4


def score(
    formula: dict[str, Any],
    query: list[str],
    domain: list[str],
    capped: frozenset[str] = frozenset(),
) -> int:
    """Plain keyword score; a word of ``capped`` (a condition's) scores at most
    ``CONDITION_POINTS``."""
    fields = _fields(formula)
    total = sum(
        min(_points(fields, term), CONDITION_POINTS) if term in capped else _points(fields, term)
        for term in dict.fromkeys([*query, *domain])
    )
    id_prefix = fields["id"][0] if fields["id"] else ""
    if any(id_prefix.startswith(term) for term in domain):
        total += 8
    return total


_KoreanFields = tuple[dict[str, list[str]], dict[str, str]]
_KOREAN_FIELDS: dict[int, tuple[dict[str, Any], dict[str, list[str]], dict[str, str]]] = {}


def _korean_fields(formula: dict[str, Any]) -> _KoreanFields:
    """Scored fields with Korean input and output names, and each field written without spaces,
    cached per formula object."""
    cached = _KOREAN_FIELDS.get(id(formula))
    if cached is None or cached[0] is not formula:
        fields = _fields(formula, korean=True)
        cached = (formula, fields, {name: "".join(text) for name, text in fields.items()})
        _KOREAN_FIELDS[id(formula)] = cached
    return cached[1], cached[2]


def _field_hits(fields: dict[str, list[str]], term: str, inside: bool = False) -> list[int]:
    """Weights of the fields that have ``term``, matched as in ``_points``."""
    prefix = len(term) >= 4
    return [
        weight
        for field, weight in _FIELD_WEIGHTS
        if any(
            word == term or (prefix and word.startswith(term)) or (inside and term in word)
            for word in fields[field]
        )
    ]


def _alternative_points(
    entry: _KoreanFields, alternative: str, text: _Text | None = None
) -> tuple[float, float]:
    """Points for one spelling of a term: the weight of the best field it is in, and the sum
    over every field it is in. A Korean spelling is one word whatever its spacing: one of three
    or more syllables counts anywhere in a field written without spaces, a shorter one inside a
    word ('하중' in '임계하중'). An English phrase counts only when all its words are there, at
    the mean of their points, and, given the formula's ``text``, only when it is found there as
    ``relevance`` reads it: 'gear ratio' is not in 'contact ratio of a spur gear'."""
    fields, joined = entry
    if _HANGUL_SYLLABLE.search(alternative):
        key = _key(alternative)
        if len(key) >= 3:
            hits = [weight for field, weight in _FIELD_WEIGHTS if key in joined[field]]
        else:
            hits = _field_hits(fields, key, inside=len(key) >= 2)
        return (max(hits), sum(hits)) if hits else (0, 0)
    parts = [_field_hits(fields, word) for word in words(alternative) if word not in STOPWORDS]
    if not parts or not all(parts):
        return (0, 0)
    if text is not None and len(parts) > 1 and not _found(alternative, text):
        return (0, 0)
    return (sum(map(max, parts)) / len(parts), sum(map(sum, parts)) / len(parts))


def _glossary_scores(
    formulas: list[dict[str, Any]],
    units: list[Unit],
    domain: list[str],
    capped: frozenset[str] = frozenset(),
) -> list[tuple[float, float]]:
    """``(score, breadth)`` of every formula for a Korean query.

    Each term counts once, at the best of its spellings, by the weight of the best field it is
    in, times how rare the term is in the catalog (1 + ln(formulas / formulas with the term)):
    a specific term ('컨베이어') outweighs a common one ('토크'), and a long keyword list does
    not make up for a missing word. The rarity weights are scaled to a mean of 1, so a
    ``domain`` weighs against the query about as it does for an English query. A term of
    ``capped`` (a condition) counts at most as an input field. ``breadth`` is the same sum
    with every field a term is in counted, used only to break ties."""
    entries = [_korean_fields(formula) for formula in formulas]
    texts = [_texts(formula)[0] for formula in formulas]
    spellings = [list({_key(alt): alt for alt in unit[1]}.values()) for unit in units]
    caps = [CONDITION_POINTS if unit[0] in capped else math.inf for unit in units]
    table = [
        [
            tuple(
                min(points, cap)
                for points in map(
                    max,
                    zip(*(_alternative_points(entry, alt, text) for alt in alts), strict=True),
                )
            )
            for alts, cap in zip(spellings, caps, strict=True)
        ]
        for entry, text in zip(entries, texts, strict=True)
    ]
    weights = []
    for column in zip(*table, strict=True) if table and units else ():
        found = sum(1 for best, _breadth in column if best)
        weights.append(1 + math.log(len(formulas) / found) if found else 0.0)
    mean = sum(weights) / len(weights) if any(weights) else 1.0
    scores = []
    for (fields, _joined), row in zip(entries, table, strict=True):
        total = sum(best * weight for (best, _), weight in zip(row, weights, strict=False)) / mean
        breadth = sum(every * weight for (_, every), weight in zip(row, weights, strict=False))
        domain_hits = [hits for hits in (_field_hits(fields, term) for term in domain) if hits]
        total += sum(map(max, domain_hits))
        breadth += sum(map(sum, domain_hits))
        id_prefix = fields["id"][0] if fields["id"] else ""
        if any(id_prefix.startswith(term) for term in domain):
            total += 5  # 8 for English queries, whose terms count every field they are in
        scores.append((round(total, 6), round(breadth, 6)))
    return scores


def search(query: str, domain: str = "", limit: int = 10) -> list[tuple[dict[str, Any], float]]:
    """``(formula, score)`` pairs, best first; ties go by formula id. The query is read in
    NFKC form, so full-width letters and decomposed Hangul match too. A query with Korean in
    it is scored through the glossary (``_glossary_scores``; ties keep the order ``score``
    gives); any other query by ``score`` alone, as before the glossary."""
    query = unicodedata.normalize("NFKC", query if isinstance(query, str) else "")
    domain = unicodedata.normalize("NFKC", domain if isinstance(domain, str) else "")
    limit = limit if isinstance(limit, int) and not isinstance(limit, bool) and limit > 0 else 0
    domains = domain_terms(domain)
    conditions = _condition_terms(query)
    if _HANGUL_SYLLABLE.search(query):
        # Objects and verbs describe the setting; they do not order the results.
        units = [
            unit
            for unit in query_units(query, ranking=True)
            if _unit_kind(unit) not in ("object", "verb")
        ]
        if _F_EQUALS_MA.search(query):
            units += [(term, (term,)) for term in _F_EQUALS_MA_TERMS]
        # Formulas level on the glossary score keep the order plain keyword scoring gives them
        # (its score, then id). Only among those plain scoring does not find at all does breadth
        # decide.
        formulas, terms = engine.formulas(), query_terms(query)
        ranked = []
        capped = frozenset(conditions)
        for formula, (points, breadth) in zip(
            formulas, _glossary_scores(formulas, units, domains, capped), strict=True
        ):
            if points > 0:
                plain = score(formula, terms, domains)
                ranked.append((-points, -plain, 0 if plain else -breadth, formula["id"], formula))
        ranked.sort(key=lambda item: item[:4])
        found = [(item[4], -item[0]) for item in ranked]
        return _promote_family(found, query, FAMILY_MARGIN_KOREAN)[:limit]
    terms = query_terms(query)
    # A word also written in a term that is no condition scores in full.
    free = {
        word for unit in query_units(query) if unit[0] not in conditions for word in words(unit[0])
    }
    capped = frozenset(word for group in conditions.values() for word in group) - free
    scored = [(formula, score(formula, terms, domains, capped)) for formula in engine.formulas()]
    scored = [item for item in scored if item[1] > 0]
    scored.sort(key=lambda item: (-item[1], item[0]["id"]))
    return _promote_family(scored, query, FAMILY_MARGIN)[:limit]


# Words of a request that say nothing about the calculation: no formula needs them, so they
# neither match nor count against a match. Korean filler is also left out of the search terms
# of a Korean query; English queries are searched with STOPWORDS alone.
_FILLER = frozenset(
    (
        "at", "on", "by", "per", "into", "my", "i", "we", "need", "want", "find", "get",
        "give", "tell", "can", "could", "you", "it", "this", "that", "be", "are", "do", "much",
        "many", "should", "would", "will", "some", "given", "when", "if", "or", "roughly",
        "approximately", "approx", "rough", "quick", "quickly", "just", "our", "your", "its",
        "there", "have", "has", "needed", "mm", "cm", "km", "kg", "kgf", "ton", "rpm", "mpa",
        "kpa", "gpa", "pa", "bar", "psi", "nm", "kn", "kw", "hp", "hz", "sec", "ms", "min",
        "deg", "lpm", "through", "along", "under", "over", "between", "across", "within",
        "onto", "out", "up", "away", "far", "what's", "whats", "relation", "relationship", "relations",
        "얼마", "얼마나", "얼만큼", "얼마쯤", "몇", "몇개", "개", "대충", "대략", "대강", "약", "정도",
        "쯤", "가량", "필요", "소요", "구해", "구하", "구하기", "구할", "구해줘", "계산", "계산하",
        "계산법", "계산식", "공식", "식", "해줘", "해주", "해주세요", "주세요", "알려", "알려줘",
        "알려주세요", "알고", "싶어", "싶은데", "싶다", "궁금", "궁금해", "인가요", "인가", "인지",
        "일까", "어떻게", "어느", "어떤", "무슨", "뭐", "뭐야", "뭔가요", "무엇", "좀", "혹시", "그냥",
        "이거", "이것", "그거", "이런", "경우", "때", "위한", "위해", "대해", "관련", "하", "하는",
        "하려면", "할때", "하면", "하나요", "되", "되나", "되나요", "될까", "나와", "나오", "나오나",
        "나오는", "생기", "생기나", "생기는", "넣", "넣으면", "넣고", "걸", "걸면", "걸리는", "쓰",
        "써야", "확인", "검토", "체크", "값", "수치", "및", "그리고", "또는", "랑", "하고", "내",
        "우리", "제", "저희", "보통", "일반적", "기준", "사용", "줄어드", "늘어나", "변하", "바뀌",
        "도", "초", "키로", "킬로", "미리", "밀리", "이야", "야", "요", "걸리", "해", "해야", "배",
        "할지", "산정", "산출", "있는", "있어", "있나", "있을까", "있을", "해야돼", "돼", "되야",
        "몇배", "박아야", "안", "나가", "나가나", "일어나", "드는", "거", "까지", "한", "두", "세",
        "네", "한개", "두개", "세개", "네개", "여러", "여러개", "관계", "관계식", "상관",
        "st", "cst", "mpas", "lbf", "lb", "ft", "inch", "inches", "kwh", "rps", "수", "일때",
        # conditions: '효율 주고', '0.9 넣으면', '하중 기준', '…이면', '…라면'
        "주고", "주면", "주어", "주어지면", "주어졌을", "주어질", "줬을", "줬는데", "준다면", "넣어",
        "넣었을", "넣는다면", "이면", "라면", "이라면", "이라고", "라고", "했을", "했을때", "시",
        # 'whether': '층류인지 판단', '안전 여부'
        "판단", "판별", "여부", "판정",
    )
)  # fmt: skip
# '… 일 때' and '…일때': the condition, not the word 일 (work).
_WHEN = re.compile(r"일\s*때(?:는|에는|에)?(?![가-힣])")
# Trailing Korean particles and verb endings, longest first: '물의' is '물', '하중을' is '하중',
# '좌굴되는' is '좌굴', '처지는지' is '처지', 'DN값' is 'DN'.
_SUFFIXES = tuple(
    sorted(
        {
            "으로는", "에서는", "에서의", "이라는", "으로", "에서", "에게", "까지", "부터", "보다",
            "처럼", "이랑", "하고", "에는", "에도", "이나", "이면", "이고", "이란", "의", "을", "를",
            "은", "는", "이", "가", "에", "로", "와", "과", "도", "만", "랑", "나", "란", "면", "고",
            "되는지", "하는지", "되는", "하는", "되나요", "되나", "되면", "될까요", "될까", "된",
            "될", "되", "한가요", "인가요", "인가", "인지", "일까", "이야", "예요", "이에요", "나요",
            "가요", "는지", "은지", "려면", "으면", "할때", "때", "시", "냐", "니", "야", "요", "해",
            "해서", "해야", "하면", "하기", "하려면", "한", "할", "함", "값", "한지", "할지", "될지",
            "해줘", "해주세요", "주세요", "줘", "는거", "는게", "은거",
            # colloquial endings: '버틸까' is '버틸', '돌려도' '돌려', '걸어서' '걸'
            "까", "을까", "어도", "아도", "여도", "어서", "아서", "여서", "서", "는데", "은데",
            "니까", "으니까", "지만", "거나", "면서", "다가", "려고", "으려고", "어야", "아야",
            "을지", "었을", "았을", "었는데", "았는데", "더라도", "라도", "다면", "라면", "어요",
            "아요", "어", "아", "던",
        },
        key=len,
        reverse=True,
    )
)  # fmt: skip

# Words that say what is wanted ('필요 동정격': the required rating). They help the search order
# of a Korean query but do not count for or against a match.
_SOFT = frozenset(("필요", "요구", "소요", "required", "needed", "requirement"))
_SOFT_UNIT = ("필요", ("필요", "요구", "소요", "required", "requirement"))

# One query term: what the user wrote (shown in 'unmatched'), and every spelling that counts.
Unit = tuple[str, tuple[str, ...]]


def _key(text: str) -> str:
    """Letters and digits of ``text``, lower-cased, with nothing between them: the form glossary
    terms and query phrases are compared in, so '압력 손실' is '압력손실', 'V-belt' 'vbelt'."""
    return "".join(words(unicodedata.normalize("NFKC", text)))


@cache
def _glossary_data() -> dict[str, Any]:
    path = Path(__file__).with_name("search_glossary.json")
    return json.loads(path.read_text(encoding="utf-8"))


@cache
def _generic_keys() -> frozenset[str]:
    """Keys of general quantity words ('temperature', 'force', '하중'): a formula about any
    part has them, so they alone never make a strong match (see ``relevance``)."""
    return frozenset(_key(term) for term in _glossary_data().get("generic", []))


@cache
def _context_keys() -> frozenset[str]:
    """Keys of words that name a material, a medium, an unnamed part or what the asker hopes
    for ('steel', '공기', '부품', '버티는'): an input value or the setting, not the
    calculation. They count for a match when a formula has them and never against it."""
    return frozenset(_key(term) for term in _glossary_data().get("context", []))


@cache
def _qualifier_keys() -> frozenset[str]:
    """Keys of words that describe the situation rather than the calculation: the orientation or
    direction of a motion ('vertical', '옆으로'), how far it moves ('stroke', '이동거리') and
    properties of the fluid ('viscosity', '밀도'). Many formulas do not need them, so like
    context words they count only when found; unlike context words a found one anchors a match,
    as 'vertical' does for the vertical-axis brake."""
    return frozenset(_key(term) for term in _glossary_data().get("qualifier", []))


@cache
def _detail_keys() -> frozenset[str]:
    """Keys of quantities that are often a given detail of the situation: how far it moves
    ('stroke', '이동거리'), a head and properties of the fluid ('viscosity', '밀도'). Written
    with a value ('stroke 100 mm') they are qualifiers; asked for they are specific (see
    ``_query_kinds``)."""
    return frozenset(_key(term) for term in _glossary_data().get("detail", []))


@cache
def _object_keys() -> frozenset[str]:
    """Keys of everyday objects, places and people ('water tank', '제어반', 'frame', '작업대'):
    what is moved, held up or cooled rather than the calculation. Like qualifiers they count
    only when found and anchor a match when found."""
    return frozenset(_key(term) for term in _glossary_data().get("object", []))


@cache
def _verb_keys() -> frozenset[str]:
    """Keys of colloquial verbs ('push', '세우', '돌려', '밀'): how the question is put. They
    count only when found, never anchor a match and do not order the results."""
    return frozenset(_key(term) for term in _glossary_data().get("verb", []))


@cache
def _glossary() -> dict[str, tuple[str, ...]]:
    """Glossary key -> every term of every group it belongs to, SYNONYMS included. Context
    words are terms of their own, so particles come off them and phrases ('cast iron') stay
    whole."""
    data = _glossary_data()
    groups = [
        *data["groups"],
        *([canonical, *aliases] for canonical, aliases in SYNONYMS.items()),
        *([term] for term in data.get("context", [])),
        *([term] for term in data.get("qualifier", [])),
        *([term] for term in data.get("detail", [])),
        *([term] for term in data.get("object", [])),
        *([term] for term in data.get("verb", [])),
    ]
    index: dict[str, list[str]] = {}
    for group in groups:
        for term in group:
            index.setdefault(_key(term), []).extend(group)
    return {key: tuple(dict.fromkeys(terms)) for key, terms in index.items() if key}


def _candidates(word: str) -> list[str]:
    """``word`` and, for a Korean word, every form left after taking particles and endings off
    its end, longest first."""
    found = [word]
    if not _HANGUL_SYLLABLE.search(word):
        return found
    for form in found:  # grows while it is read: each new form is stripped again
        for suffix in _SUFFIXES:
            if form.endswith(suffix) and len(form) > len(suffix):
                stem = form[: -len(suffix)]
                if stem not in found:
                    found.append(stem)
    return sorted(found, key=len, reverse=True)


def _glossary_unit(word: str) -> Unit | None:
    glossary = _glossary()
    key = next((form for form in _candidates(word) if form in glossary), None)
    return (key, _spellings(key)) if key else None


@cache
def _spellings(key: str) -> tuple[str, ...]:
    """``key`` and the terms of its glossary groups. A symbol of one or two Latin letters ('Nu',
    'Re', 'μ') counts only when the user wrote it: for '누셀트' it would also find the ν of a
    kinematic viscosity."""
    return tuple(
        term
        for term in (key, *_glossary()[key])
        if _key(term) == key or _HANGUL_SYLLABLE.search(term) or len(_key(term)) > 2
    )


def _segments(word: str, whole: bool = True) -> list[str] | None:
    """A Korean compound written without spaces, split into glossary terms of two or more
    characters ('실린더추력' -> ['실린더', '추력']); the last piece may be an ending or filler.
    Without ``whole`` a compound that is itself a glossary term is split too ('공압실린더' ->
    ['공압', '실린더'])."""
    glossary = _glossary()

    def split(rest: str, longest: int) -> list[str] | None:
        if not rest or rest in _SUFFIXES or rest in _FILLER:
            return []
        for size in range(min(len(rest), longest), 1, -1):
            if rest[:size] in glossary:
                tail = split(rest[size:], len(word))
                if tail is not None:
                    return [rest[:size], *tail]
        return None

    parts = split(word, len(word) if whole else len(word) - 1) if len(word) >= 4 else None
    return parts if parts and len(parts) > 1 else None


@cache
def _term_words(alternative: str) -> tuple[str, ...]:
    """The words of a spelling of several words: 'pneumatic cylinder' -> ('pneumatic',
    'cylinder'), '공압 실린더' -> ('공압', '실린더'), and a Korean compound written as one
    word split into glossary terms ('공압실린더' -> ('공압', '실린더')). Empty for one word."""
    parts = tuple(word for word in words(alternative) if word not in STOPWORDS)
    if len(parts) > 1:
        return parts
    key = _key(alternative)
    if _HANGUL_SYLLABLE.search(key) and len(key) >= 4:
        return tuple(_segments(key, whole=False) or ())
    return ()


def _plain_unit(word: str) -> Unit:
    forms = _candidates(word)
    if word.endswith("s") and len(word) > 3 and not _HANGUL_SYLLABLE.search(word):
        forms.append(word[:-1])
    return (word, tuple(dict.fromkeys([*forms, *_alternatives(word)])))


def _word_units(word: str, ranking: bool = False) -> list[Unit]:
    """The terms in one query word: none for filler, quantities ('20kg') and one-letter Latin
    words; a glossary term after its particles come off; the pieces of a compound; or the word
    itself. With ``ranking``, words like '필요' give a term too (see ``_SOFT``)."""
    if any(form in _SOFT for form in _candidates(word)):
        return [_SOFT_UNIT] if ranking else []
    if word in STOPWORDS or word in _FILLER:
        return []
    if not _HANGUL_SYLLABLE.search(word):
        if len(word) < 2:
            return []
        unit = _glossary_unit(word)
        if unit:
            return [unit]
        return [] if any(c.isdigit() for c in word) else [_plain_unit(word)]
    glossary = _glossary()
    for form in _candidates(word):
        if form in _FILLER:
            return []
        if form in glossary:
            return [(form, _spellings(form))]
    parts = _segments(word)
    if parts:
        return [(part, _spellings(part)) for part in parts if part in glossary]
    return [] if any(c.isdigit() for c in word) else [_plain_unit(word)]


def query_units(query: str, ranking: bool = False) -> list[Unit]:
    """The query as calculation terms, each with every spelling that counts for it. Runs of up
    to three words that make one glossary term are read as one ('압력 손실', 'ball screw', 'LM
    가이드'); where runs overlap, the reading that puts the most words into glossary terms wins
    ('압축 스프링 상수' is '압축' + '스프링 상수'). Filler and quantities are left out, and a
    term that appears twice counts once. ``ranking`` keeps the words of ``_SOFT``."""
    sizes, text = _size_units(
        unicodedata.normalize("NFKC", query if isinstance(query, str) else "")
    )
    raw = words(_WHEN.sub(" ", text))
    glossary = _glossary()
    # best[i]: (words of raw[i:] inside glossary terms or filler, -number of terms, terms)
    best: list[tuple[int, int, list[Unit]]] = [(0, 0, [])] * (len(raw) + 1)
    for i in range(len(raw) - 1, -1, -1):
        options = []
        for size in (3, 2):
            run = raw[i : i + size]
            unit = _glossary_unit("".join(run)) if i + size <= len(raw) else None
            if unit and not any(_HANGUL_SYLLABLE.search(word) for word in run):
                # English words make one term only as a phrase the glossary has: 'ball screw',
                # but not 'air flow' for 'airflow' ('how fast does air flow').
                unit = unit if any(words(term) == run for term in unit[1]) else None
            if unit:
                surface = (
                    unit[0] if _HANGUL_SYLLABLE.search(unit[0]) else " ".join(raw[i : i + size])
                )
                options.append((size, [(surface, unit[1])], i + size))
        units = _word_units(raw[i], ranking)
        known = all(unit[0] in glossary or unit is _SOFT_UNIT for unit in units)
        options.append((int(known), units, i + 1))
        candidates = [
            (covered + best[rest][0], best[rest][1] - len(units), units + best[rest][2])
            for covered, units, rest in options
        ]
        best[i] = max(candidates, key=lambda option: option[:2])  # first of equals: longest run
    return list({unit[0]: unit for unit in [*sizes, *best[0][2]]}.values())


# Size notations: a diameter sign or 파이 with a number ('Ø32', '32φ', '32파이'), a metric
# thread ('M10', 'M10x1.5') and a nominal pipe size ('DN50', '25A').
_DIAMETER_SIGNS = "ØøΦφϕ⌀"
_NUMBER = r"\d+(?:\.\d+)?"
_SIZE_NOTATION = re.compile(
    rf"(?P<sign>[{_DIAMETER_SIGNS}]\s*{_NUMBER}(?:\s*mm)?"
    rf"|{_NUMBER}\s*(?:mm\s*)?(?:[{_DIAMETER_SIGNS}]|파이(?!프))"
    rf"|파이(?!프)\s*{_NUMBER}(?:\s*mm)?)"
    rf"|(?P<thread>M{_NUMBER}(?:\s*[x×X*]\s*{_NUMBER})?)"
    rf"|(?P<nominal>DN\s*{_NUMBER}|{_NUMBER}\s*A)"
)
# What a metric thread size names besides the thread itself: the bolt or screw it is on.
_THREAD_PARTS = ("thread", "나사", "bolt", "볼트", "screw")
_SIZE_IN_TEXT = re.compile(rf"(?<![A-Za-z0-9.])(?:{_SIZE_NOTATION.pattern})(?![A-Za-z0-9.])")


def _mentions(text: str, english: tuple[str, ...], korean: tuple[str, ...]) -> bool:
    """Whether a word of ``text`` starts with one of ``english`` or has one of ``korean``."""
    return any(
        word.startswith(english) or any(part in word for part in korean) for word in words(text)
    )


def _size_units(text: str) -> tuple[list[Unit], str]:
    """The size notations in ``text`` as terms, and the text without them. A diameter sign
    means a diameter, and with a cylinder its bore; an M size a metric thread, unless the text
    is about gears (where 'M2' is a module); a nominal pipe size a diameter, '25A' only beside a
    pipe (elsewhere it may be a current). The number never becomes a term of its own; a
    notation that means nothing here is left out."""
    if not _SIZE_IN_TEXT.search(text):
        return [], text
    glossary = _glossary()
    cylinder = _mentions(text, ("cylinder",), ("실린더",))
    gear = _mentions(text, ("gear", "module", "pinion", "rack"), ("기어", "모듈", "피니언", "랙"))
    pipe_keys = tuple(_key(term) for term in glossary.get("pipe", ()))
    pipe = _mentions(text, ("pipe", "piping", "tube", "hose"), ("배관", "파이프", "관로", "호스"))
    pipe |= any(_key(word) in pipe_keys for word in words(text))
    units: list[Unit] = []
    for match in _SIZE_IN_TEXT.finditer(text):
        surface = re.sub(r"\s+", "", match.group(0))
        if match.group("sign"):
            term = "bore" if cylinder else "diameter"
            units.append((surface, (term, *glossary.get(term, ()))))
        elif match.group("thread") and not gear:
            spellings = (*glossary.get("metricthread", ()), *_THREAD_PARTS)
            units.append((surface, ("metric thread", *spellings)))
        elif match.group("nominal") and (pipe or surface.startswith("DN")):
            spellings = (*glossary.get("nominaldiameter", ()), *glossary.get("diameter", ()))
            units.append((surface, ("diameter", *spellings)))
    return units, _SIZE_IN_TEXT.sub(" ", text)


def _alternatives(word: str) -> list[str]:
    """``word`` and the words of every synonym group it belongs to."""
    found = [word]
    for canonical, aliases in SYNONYMS.items():
        alias_words = [w for alias in aliases for w in words(alias)]
        if word == canonical or word in alias_words:
            found.extend([canonical, *alias_words])
    return list(dict.fromkeys(found))


class _Text:
    """One formula's searchable text, ready for ``_found``: its words (with Korean particles
    off), the same written without spaces, and its words joined by spaces (so a two-syllable
    Korean term is found inside a word and an English term at the start of one). ``pieces``
    holds the words of each name on its own (a title, a keyword, one input's name), and
    ``common`` the words of the formula's family and domain, which qualify all of it: where the
    words of a term of several words are looked for (see ``_found``). ``prose`` (a summary) is
    searched as a whole only: in a sentence, words close together need not make a term."""

    __slots__ = ("common", "family", "joined", "pieces", "spaced", "vocabulary")

    def __init__(
        self, parts: list[str], common: str = "", prose: tuple[str, ...] = (), family: str = ""
    ) -> None:
        text = " ".join([*parts, *prose])
        vocabulary = set(words(text))
        vocabulary |= {form for word in vocabulary for form in _candidates(word)}
        self.vocabulary = vocabulary
        self.joined = _key(text)
        self.spaced = " " + " ".join(sorted(vocabulary))
        self.pieces = [
            [(word, frozenset(_candidates(word))) for word in words(part)] for part in parts
        ]
        self.common = [(word, frozenset(_candidates(word))) for word in words(common)]
        self.family = frozenset(words(family))


_TEXTS: dict[int, tuple[dict[str, Any], _Text, _Text]] = {}


def _texts(formula: dict[str, Any]) -> tuple[_Text, _Text]:
    """``(everything, core)`` text of a formula, cached per formula object. Everything is its
    id, titles, keywords, domain, summary and input and output names, in English and Korean;
    core leaves out the summary and the inputs: what the formula is about and what it gives."""
    cached = _TEXTS.get(id(formula))
    if cached is None or cached[0] is not formula:
        inputs, outputs = formula.get("inputs") or {}, formula.get("outputs") or {}
        # A text output's one-word states ('laminar', 'turbulent') are what the formula tells;
        # the allowed values of its inputs are conditions it knows ('machined', 'fixed-free').
        core = [
            formula.get("id") or "",
            formula.get("title") or "",
            formula.get("titleEn") or "",
            formula.get("domain") or "",
            *(formula.get("keywords") or []),
            _korean().get(formula.get("titleEn") or "", ""),
            *_descriptor_parts(outputs),
            *_choice_values(outputs, single=True),
        ]
        summary = formula.get("summary") or ""
        prose = (summary, _korean().get(summary, ""))
        family = (formula.get("id") or "").split(".")[0]
        common = f"{family} {formula.get('domain') or ''}"
        choices = _choice_values(inputs)
        everything = _Text([*core, *_descriptor_parts(inputs), *choices], common, prose, family)
        cached = (formula, everything, _Text(core, common, family=family))
        _TEXTS[id(formula)] = cached
    return cached[1], cached[2]


def _descriptor_parts(descriptors: dict[str, Any]) -> list[str]:
    """Each input's or output's name with its kind and unit, and its Korean name, one part
    each (see ``_Text.pieces``)."""
    parts = [_descriptor_text({name: descriptor}) for name, descriptor in descriptors.items()]
    return parts + [_korean_names({name: None}) for name in descriptors]


def _found(alternative: str, text: _Text) -> bool:
    """Whether one spelling of a term is in ``text``. A Korean spelling of three or more
    syllables counts anywhere (Korean compounds are written with or without spaces), a shorter
    one inside a word; an English word of four or more letters also at the start of a word. A
    spelling of several words ('pneumatic cylinder', '공압 실린더', '공압실린더') counts written
    together, or with its words in order and close together (at most ``_WORD_GAP`` words
    between) in one name: a title '공압 복동 실린더 …' has '공압 실린더'. A word
    that names the formula's family or domain counts wherever it is, so a cylinder formula of
    the pneumatic family has 'pneumatic cylinder'; but a family's name with only a general
    quantity left must be written with it: a gear formula's 'contact ratio' has no 'gear
    ratio'."""
    key, together, parts = _spelling(alternative)
    if not key:
        return False
    if together and key in text.joined:
        return True
    if parts:
        rest = [part for part in parts if not any(_word_has(part, w) for w in text.common)]
        pieces = text.pieces
        if rest and all(part in _generic_keys() for part in rest):
            # A family's name and a general quantity name a quantity of their own: a gear
            # formula's 'contact ratio' is no 'gear ratio', nor is its id 'gear.contact-ratio'
            # (the first piece of a formula's text, where the family always leads). A domain
            # ('클러치·브레이크') still qualifies all of the formula.
            rest = [
                part
                for part in parts
                if not any(_word_has(part, w) for w in text.common if w[0] not in text.family)
            ]
            pieces = pieces[1:] if text.family else pieces
        return not rest or any(_in_order(rest, piece) for piece in pieces)
    return _found_word(key, text)


_WORD_GAP = 2


def _in_order(parts: list[str], piece: list[tuple[str, frozenset[str]]], start: int = 0) -> bool:
    """Whether ``parts`` appear in ``piece`` in this order, each within ``_WORD_GAP`` words of
    the one before."""
    if not parts:
        return True
    end = len(piece) if start == 0 else min(len(piece), start + _WORD_GAP + 1)
    return any(
        _word_has(parts[0], piece[i]) and _in_order(parts[1:], piece, i + 1)
        for i in range(start, end)
    )


def _word_has(key: str, word: tuple[str, frozenset[str]]) -> bool:
    """Whether one word of the text, with its forms without particles, has ``key`` as
    ``_found_word`` reads it."""
    text, forms = word
    if _HANGUL_SYLLABLE.search(key):
        return key in forms or (len(key) >= 2 and key in text)
    return key in forms or (len(key) >= 4 and text.startswith(key))


@cache
def _spelling(alternative: str) -> tuple[str, bool, tuple[str, ...]]:
    """``(key, together, words)`` of a spelling for ``_found``: whether it counts written
    together anywhere (several words, or Korean of three or more syllables), and its words."""
    key = _key(alternative)
    together = len(words(alternative)) > 1 or bool(_HANGUL_SYLLABLE.search(key) and len(key) >= 3)
    return key, together, _term_words(alternative)


def _found_word(key: str, text: _Text) -> bool:
    """One word of a spelling, as ``_found`` reads it."""
    if _HANGUL_SYLLABLE.search(key):
        if len(key) >= 3:
            return key in text.joined
        return key in text.vocabulary or (len(key) == 2 and key in text.spaced)
    return key in text.vocabulary or (len(key) >= 4 and " " + key in text.spaced)


def _unit_found(unit: Unit, text: _Text) -> bool:
    return any(_found(alternative, text) for alternative in unit[1])


def _unit_kind(unit: Unit) -> str:
    """'context' (see ``_context_keys``), 'qualifier' (see ``_qualifier_keys``), 'detail', 'object'
    (``_object_keys``), 'verb' (``_verb_keys``), 'generic' (see ``_generic_keys``) or 'specific'. Read from what the user wrote, so '현열' (sensible heat) is
    specific although its group also holds 'heat'; a size notation ('Ø32', 'M10') is read as
    the term it stands for."""
    surface = unit[1][0] if _SIZE_NOTATION.fullmatch(unit[0]) and unit[1] else unit[0]
    forms = {_key(surface), *(_key(form) for form in _candidates(surface))}
    if forms & _context_keys():
        return "context"
    if forms & _qualifier_keys():
        return "qualifier"
    if forms & _detail_keys():
        return "detail"
    if forms & _object_keys():
        return "object"
    if forms & _verb_keys():
        return "verb"
    return "generic" if forms & _generic_keys() else "specific"


_VALUE_AFTER = r"(?:[가-힣]{0,3}|\s+(?:of|is|about|around|approx\.?))?\s*[:=≈~]?\s*[-+]?\d"
_VALUE_BEFORE = r"\d(?:[\d.,]*)\s*[^\s\d]{0,6}\s*(?:of\s+)?$"


# A Korean word right before a value: the value is that word's ('간섭량 20um 면압').
_KOREAN_BEFORE_VALUE = re.compile(r"[가-힣]\s*[-+]?\d[\d.,]*\s*[^\s\d]{0,6}\s*$")


def _given(surface: str, query: str) -> bool:
    """Whether the query writes a value with this term: '스트로크 100mm', 'stroke = 100',
    '100 mm stroke', '점도가 30cSt'. A value written after a Korean word belongs to that word,
    so in '간섭량 20um 면압' the contact pressure is not given."""
    text = unicodedata.normalize("NFKC", query).lower()
    surface = surface.lower()
    start = text.find(surface)
    while start >= 0:
        end = start + len(surface)
        before = text[:start]
        if re.match(_VALUE_AFTER, text[end:]) or (
            re.search(_VALUE_BEFORE, before) and not _KOREAN_BEFORE_VALUE.search(before)
        ):
            return True
        start = text.find(surface, end)
    return False


# Words that put what follows as a condition ('torque from power and speed', 'with gear
# ratio'), and a list of conditions going on after one ('from bending moment and section
# modulus'): items of up to three words, and at most two words right before the term.
_WORD = r"[a-z0-9²³\-]+"
_ARTICLES = r"(?:(?:the|a|an|its|their|known|some)\s+)*"
_CONDITION_BEFORE = re.compile(
    r"(?:^|[^a-z0-9])(?:from|with|given|using|knowing|for\s+a\s+given|for\s+given)\s+"
    rf"{_ARTICLES}(?:{_WORD}(?:\s+{_WORD}){{0,2}}\s*(?:,\s*(?:and\s+|or\s+)?|and\s+|or\s+)"
    rf"{_ARTICLES})*(?:{_WORD}\s+){{0,2}}$"
)
# Korean words after a term that make it a condition: '효율 주고', '단면계수를 넣으면', '하중 기준'.
_CONDITION_AFTER = re.compile(
    r"^(?:[을를이가은는도만]|으로|로)?\s*(?:주고|주면|주어지면|주어졌을|주어질|줬을|준다면|넣고|넣으면"
    r"|넣었을|넣는다면|일\s*때|일때|이면|이라면|라면|기준|으로부터|로부터|까지)"
)


def _places(surface: str, text: str) -> list[tuple[int, int]]:
    """Where ``text`` (NFKC, lower-case) writes a term: Korean with or without spaces between
    its syllables, English as whole words joined by spaces or hyphens."""
    parts = words(surface)
    if not parts:
        return []
    if _HANGUL_SYLLABLE.search(surface):
        pattern = r"\s*".join(re.escape(c) for c in "".join(parts))
    else:
        pattern = r"(?<![a-z0-9])" + r"[\s\-]+".join(map(re.escape, parts)) + r"(?![a-z0-9])"
    return [place.span() for place in re.finditer(pattern, text)]


def _conditioned(surface: str, query: str) -> bool:
    """Whether every place the query writes this term puts it as a condition rather than what
    is asked: after 'from', 'with', 'given' or 'using' ('payload with gear ratio', 'stress from
    bending moment and section modulus'), or before a Korean '주고', '넣으면', '일 때', '기준'
    ('단면계수 주고 처짐'). A term written also elsewhere ('feed speed from rotational speed')
    is not."""
    text = unicodedata.normalize("NFKC", query).lower()
    places = _places(surface, text)
    return bool(places) and all(
        _CONDITION_BEFORE.search(text[:start]) or _CONDITION_AFTER.match(text[end:].lstrip())
        for start, end in places
    )


def _condition_terms(query: str) -> dict[str, tuple[str, ...]]:
    """Quantities the query puts as conditions (``_conditioned``) -> their words. A part
    named after 'with' or 'from' ('thrust from a 40 mm cylinder') is no condition: it is what
    the formula is about."""
    _asked, given = _quantity_terms(query)
    return {
        unit[0]: tuple(words(unit[0]))
        for unit in given
        if not _SIZE_NOTATION.fullmatch(unit[0]) and _conditioned(unit[0], query)
    }


def _modifiers(units: list[Unit], query: str) -> set[str]:
    """Terms of ``units`` that only qualify the quantity written right after them, as in a
    compound name ('저항 부하 토크' and 'load torque' are torques, '관성 가속 토크' too): every
    place of the term, outside a longer term, is followed by another term with nothing but
    spaces between."""
    text = unicodedata.normalize("NFKC", query).lower()
    places = {unit[0]: _places(unit[0], text) for unit in units}
    spans = [(span, name) for name, found in places.items() for span in found]
    found = set()
    for name, own in places.items():
        free = [
            (start, end)
            for start, end in own
            if not any(
                other != name and s <= start and end <= e and e - s > end - start
                for (s, e), other in spans
            )
        ]
        if free and all(
            any(other != name and s >= end and not text[end:s].strip() for (s, _e), other in spans)
            for _start, end in free
        ):
            found.add(name)
    return found


def _query_kinds(units: list[Unit], query: str) -> list[str]:
    """``_unit_kind`` of each term, with a 'detail' read as a qualifier when the query gives its
    value and as a specific term when it asks for it ('ideal gas density')."""
    kinds = [_unit_kind(unit) for unit in units]
    return [
        ("qualifier" if _given(unit[0], query) or _conditioned(unit[0], query) else "specific")
        if kind == "detail"
        else kind
        for unit, kind in zip(units, kinds, strict=True)
    ]


# Kinds of term that count only when a formula has them, and kinds that can anchor a match.
_ONLY_WHEN_FOUND = frozenset(("context", "qualifier", "object", "verb"))
_ANCHORING = frozenset(("specific", "qualifier", "object"))


@cache
def _unit_weight(spellings: tuple[str, ...]) -> float:
    """How specific a term is: 1 + ln(formulas / formulas that have it), the same rarity
    weight the Korean search order uses. A term no formula has weighs most, so a query about
    something the engine lacks stays unmatched however many common words it shares."""
    formulas = engine.formulas()
    found = sum(1 for formula in formulas if _unit_found(("", spellings), _texts(formula)[0]))
    return 1 + math.log(len(formulas) / max(found, 1))


def relevance(formula: dict[str, Any], query: str) -> dict[str, Any]:
    """How much of the query a formula covers, weighted by how specific each term is.

    ``coverage`` is the rarity-weighted share of the query's terms (``query_units``) that the
    formula has anywhere in its id, titles, keywords, domain, summary, inputs or outputs
    (English names and their Korean editions): 'column' outweighs 'load', and a term no formula
    has outweighs both. Words naming a material, a medium, an unnamed part or a goal ('steel',
    '공기', 'target'), words that only qualify the situation ('vertical', 'stroke',
    'viscosity'), everyday objects and places ('water tank', '제어반') and colloquial verbs
    ('세우면') count only when found. ``anchored`` says a specific, qualifying or object term
    (not a general quantity such as temperature or force) is in what the formula is about: its
    id, titles, keywords, domain or outputs. ``general_only`` says the query has no specific term at all. A
    strong match needs both coverage and an anchor, so a query of general words ('heat to raise
    a mass's temperature') is not strongly matched by a formula that happens to share them (a
    brake's temperature rise). This does not change the search order."""
    units = query_units(query)
    everything, core = _texts(formula)
    matched, unmatched = [], []
    got = total = 0.0
    general_only = True
    kinds = _query_kinds(units, query)
    for unit, kind in zip(units, kinds, strict=True):
        found = _unit_found(unit, everything)
        general_only &= kind != "specific"
        if kind in _ONLY_WHEN_FOUND and not found:
            continue
        weight = _unit_weight(unit[1])
        total += weight
        if found:
            matched.append(unit[0])
            got += weight
        else:
            unmatched.append(unit[0])
    anchored = any(
        kind in _ANCHORING and _unit_found(unit, core)
        for unit, kind in zip(units, kinds, strict=True)
        if unit[0] in matched
    )
    return {
        "coverage": round(got / total, 6) if total else 0.0,
        "matched": matched,
        "unmatched": unmatched,
        "anchored": anchored,
        "general_only": bool(units) and general_only,
    }


def _family(formula: dict[str, Any]) -> str:
    return _key(formula["id"].split(".")[0])


def _promote_family(
    ranked: list[tuple[dict[str, Any], float]], query: str, margin: float
) -> list[tuple[dict[str, Any], float]]:
    """Put a qualified object ahead of a shared phenomenon. When the query names a formula
    family ('column' for column.*, '볼스크류' for ballscrew.*) besides another specific term
    ('buckling'), a formula of that family that is about the other term too (has it in its id,
    titles, keywords or outputs) moves ahead of any formula that does not carry the name, in
    its family or its title, and scores less than ``margin`` more ('steel column buckling under
    axial load': the column formulas before the ball screw axial load envelope). A formula
    with the name in its title (structure.beam-deflection, 'Beam deflection') is not passed,
    and every other order stays as scored."""
    units = query_units(query)
    units = [
        unit for unit, k in zip(units, _query_kinds(units, query), strict=True) if k in _ANCHORING
    ]
    if len(units) < 2:
        return ranked
    spelled = [{_key(alternative) for alternative in unit[1]} for unit in units]
    families = {_family(formula) for formula, _ in ranked}
    qualifiers = [i for i, keys in enumerate(spelled) if keys & families]
    if not qualifiers:
        return ranked

    def carries(formula: dict[str, Any]) -> set[int]:
        family = _family(formula)
        title = _title_text(formula)
        return {i for i in qualifiers if family in spelled[i] or _unit_found(units[i], title)}

    def qualified(formula: dict[str, Any], named: set[int]) -> bool:
        family = _family(formula)
        core = _texts(formula)[1]
        return any(family in spelled[i] for i in named) and any(
            _unit_found(unit, core) for i, unit in enumerate(units) if i not in named
        )

    items = list(ranked)
    names = [carries(formula) for formula, _ in items]
    promoted = [qualified(formula, named) for (formula, _), named in zip(items, names, strict=True)]
    moved = True
    while moved:
        moved = False
        for i in range(len(items) - 1):
            if promoted[i + 1] and not names[i] and items[i][1] - items[i + 1][1] < margin:
                for column in (items, names, promoted):
                    column[i], column[i + 1] = column[i + 1], column[i]
                moved = True
    return items


_TITLES: dict[int, tuple[dict[str, Any], _Text]] = {}


def _title_text(formula: dict[str, Any]) -> _Text:
    cached = _TITLES.get(id(formula))
    if cached is None or cached[0] is not formula:
        parts = [formula.get("title") or "", formula.get("titleEn") or ""]
        cached = (formula, _Text(parts))
        _TITLES[id(formula)] = cached
    return cached[1]


_LINK_KINDS_EXCLUDED = frozenset((None, "ratio", "count"))
# Kinds so common that only the same name links them: a 'pipeLength' is no column 'length', a
# block's 'mass' no ball screw axis 'movingMass'.
_LINK_KINDS_BY_NAME = frozenset(
    (
        "length", "force", "stress", "torque", "angularSpeed", "speed", "time", "angle",
        "pressure", "mass", "acceleration", "angularAcceleration", "temperature",
        "temperatureDifference", "density", "frequency",
    )
)  # fmt: skip


def _links(first: dict[str, Any], second: dict[str, Any]) -> list[tuple[str, str]]:
    """``(output of first, input of second)`` pairs that can feed one another: the same kind of
    quantity and the same name, or for a less common kind a general output feeding a more
    particular input ('area' -> 'flowArea'). A 'pipeLength' does not feed a column's 'length',
    nor a weld's 'throatArea' a room's 'area'. An input fed by an output of its own name is fed
    by that one only."""
    outputs = {
        name: out
        for name, out in (first.get("outputs") or {}).items()
        if isinstance(out, dict) and out.get("kind") not in _LINK_KINDS_EXCLUDED
    }
    pairs = []
    for in_name, inp in (second.get("inputs") or {}).items():
        if not isinstance(inp, dict):
            continue
        out = outputs.get(in_name)
        if out is not None and out.get("kind") == inp.get("kind"):
            pairs.append((in_name, in_name))
            continue
        in_words = set(words(in_name))
        for out_name, out in outputs.items():
            if (
                out.get("kind") == inp.get("kind")
                and out.get("kind") not in _LINK_KINDS_BY_NAME
                and set(words(out_name)) <= in_words
            ):
                pairs.append((out_name, in_name))
    return pairs


def _chain_links(first: dict[str, Any], second: dict[str, Any]) -> list[tuple[str, str]]:
    """``_links`` of two chain steps, or none unless one of them is worth computing first: an
    input a designer seldom knows (``_feed_pairs``) or one of the same name that ``first`` is
    about (its id or title names it: a block's 'mass' from the block mass formula). A ball screw
    payload formula's 'acceleration' does not make it a step before a conveyor."""
    pairs = _links(first, second)
    if not pairs:
        return []
    fed = {inp for _, inp in _feed_pairs(first, second)}
    title = set(words(f"{first['id']} {first.get('titleEn') or ''}"))
    title |= {word[:-1] for word in title if word.endswith("s")}
    useful = any(
        inp in fed or (out == inp and words(inp) and words(inp)[-1] in title) for out, inp in pairs
    )
    return pairs if useful else []


def covering_chain(formulas: list[dict[str, Any]], query: str, strong: float) -> dict[str, Any]:
    """Two or three of ``formulas`` (search results, best first) that together cover the query
    when none does alone. Kept conservative: each step's output must feed the next step's input
    (``_chain_links``; common kinds such as mass and time only by the same name), each step must
    bring a specific query term the others lack and have it in what it is about (id, titles,
    keywords, outputs), together they must reach ``strong`` coverage, and the last step must
    answer: give the quantity the query asks for or be about it, or, when the query asks for
    none, be about its most specific term that a step has (a column after its section for 'pipe
    column buckling'). Among such chains the one with the most coverage wins, then the most
    links by the same name, then the best-ranked results. Returns ``{"steps": [ids], "links":
    [[(output, input), ...] per step]}``, or ``{}``."""
    units = query_units(query)
    if not units or len(formulas) < 2:
        return {}
    texts = [_texts(formula) for formula in formulas]
    kinds = _query_kinds(units, query)
    weights = [_unit_weight(unit[1]) for unit in units]
    found = [[_unit_found(unit, text[0]) for unit in units] for text in texts]
    total_units = range(len(units))
    asked = _particular_asked(query)

    def answers(members: tuple[int, ...]) -> bool:
        last = members[-1]
        if asked:
            return any(
                _gives(formulas[last], unit) or _unit_found(unit, texts[last][1]) for unit in asked
            )
        present = [
            j for j in total_units if kinds[j] == "specific" and any(found[i][j] for i in members)
        ]
        if not present:
            return False
        top = max(weights[j] for j in present)
        return any(_unit_found(units[j], texts[last][1]) for j in present if weights[j] == top)

    def coverage(members: tuple[int, ...]) -> float:
        got = total = 0.0
        for j in total_units:
            hit = any(found[i][j] for i in members)
            if kinds[j] in _ONLY_WHEN_FOUND and not hit:
                continue
            total += weights[j]
            got += weights[j] if hit else 0.0
        return got / total if total else 0.0

    def brings_own(members: tuple[int, ...]) -> bool:
        return all(
            any(
                kinds[j] == "specific"
                and found[i][j]
                and not any(found[k][j] for k in members if k != i)
                and _unit_found(units[j], texts[i][1])
                for j in total_units
            )
            for i in members
        )

    links: dict[tuple[int, int], list[tuple[str, str]]] = {}

    def link(a: int, b: int) -> list[tuple[str, str]]:
        if (a, b) not in links:
            links[(a, b)] = _chain_links(formulas[a], formulas[b])
        return links[(a, b)]

    best: tuple[tuple[float, int, int], tuple[int, ...]] | None = None
    for size in (2, 3):
        for order in permutations(range(len(formulas)), size):
            steps = list(pairwise(order))
            if not all(link(a, b) for a, b in steps):
                continue
            share = coverage(order)
            if share < strong or not brings_own(order) or not answers(order):
                continue
            same_name = sum(out == inp for a, b in steps for out, inp in link(a, b))
            rank = (round(share, 6), same_name, -sum(order))
            if best is None or rank > best[0]:
                best = (rank, order)
        if best:
            break
    if not best:
        return {}
    order = best[1]
    return {
        "steps": [formulas[i]["id"] for i in order],
        "links": [link(a, b) for a, b in pairwise(order)],
    }


def _field(name: str, descriptor: dict[str, Any]) -> str:
    unit = descriptor.get("unit")
    text = name
    if unit and unit != "1":
        text += f"[{unit}]"
    if descriptor.get("required") is False:
        text += "?"
    if descriptor.get("when"):
        text += "*"
    return text


def index_lines() -> list[str]:
    """One line per runnable formula: ``id | title | inputs -> outputs``. ``?`` marks an
    optional input and ``*`` one that applies only under a condition."""
    lines = []
    for formula in engine.formulas():
        if not engine.is_runnable(formula):
            continue
        inputs = ", ".join(_field(name, d) for name, d in (formula.get("inputs") or {}).items())
        outputs = ", ".join(formula.get("outputs") or {})
        lines.append(
            f"{formula['id']} | {formula.get('title') or formula['id']} | {inputs} -> {outputs}"
        )
    return lines


# Words that qualify a quantity's name without changing what it is: 'minimumDiameter' and
# 'requiredInertia' give a diameter and an inertia.
_NAME_QUALIFIERS = frozenset(
    (
        "minimum", "min", "maximum", "max", "required", "total", "allowable", "peak", "mean",
        "average", "design", "actual", "nominal", "theoretical", "calculated", "net", "rated",
        "used", "candidate", "최소", "최대", "필요", "허용", "총", "평균", "설계", "실제", "공칭", "이론", "정격", "순",
    )
)  # fmt: skip
_QUANTITY_TYPES = frozenset(("quantity", "number"))
_QUANTITY_NAMES: dict[int, tuple[dict[str, Any], frozenset[str], frozenset[str]]] = {}


_NAME_LINKS = frozenset(("per", "in", "at", "to", "of", "from", "for", "당"))
# Words that end a name only to say the unit or basis of the value ('modifiedLifeHours' is a
# life in hours, 'basicLifeRevolutions' a life in revolutions).
_NAME_BASES = frozenset(
    ("hours", "hour", "revolutions", "revs", "cycles", "seconds", "minutes", "days", "years", "km")
)


def _name_keys(name: str) -> set[str]:
    """Keys an input or output name answers to: the whole name, the name without qualifying
    words, and its head word, the last before any 'per', 'in', 'at' ('minimumShaftDiameter':
    'minimumshaftdiameter', 'shaftdiameter', 'diameter'; 'distancePerPulse': 'distance'), in
    English and in its Korean edition."""
    keys = set()
    for text in (" ".join(words(name)), _korean().get(" ".join(words(name)), "")):
        parts = words(text)
        if not parts:
            continue
        plain = [part for part in parts if part not in _NAME_QUALIFIERS] or parts
        cut = next((i for i, part in enumerate(plain) if part in _NAME_LINKS and i), len(plain))
        while cut > 1 and plain[cut - 1] in _NAME_BASES:
            cut -= 1
        keys |= {"".join(parts), "".join(plain), "".join(plain[:cut]), plain[cut - 1]}
    return keys


def _quantity_names(formula: dict[str, Any]) -> tuple[frozenset[str], frozenset[str]]:
    """``(outputs, inputs)``: the keys the formula's numeric outputs and inputs answer to."""
    cached = _QUANTITY_NAMES.get(id(formula))
    if cached is None or cached[0] is not formula:
        found = []
        for section in ("outputs", "inputs"):
            keys: set[str] = set()
            for name, descriptor in (formula.get(section) or {}).items():
                if isinstance(descriptor, dict) and descriptor.get("type") in _QUANTITY_TYPES:
                    keys |= _name_keys(name)
            found.append(frozenset(keys))
        cached = (formula, found[0], found[1])
        _QUANTITY_NAMES[id(formula)] = cached
    return cached[1], cached[2]


@cache
def _all_quantity_names() -> frozenset[str]:
    names: set[str] = set()
    for formula in engine.formulas():
        outputs, inputs = _quantity_names(formula)
        names |= outputs | inputs
    return frozenset(names)


def _asked_keys(unit: Unit, formula: dict[str, Any]) -> set[str]:
    """Keys of a query term as a quantity name for this formula: each spelling, and each
    spelling without the formula's family and domain words ('shaft diameter' is a 'diameter'
    for a shaft formula)."""
    own = set(words(f"{formula['id'].split('.')[0]} {formula.get('domain') or ''}"))
    keys = set()
    for spelling in unit[1]:
        parts = [word for word in words(spelling) if word not in STOPWORDS]
        keys.add("".join(parts))
        rest = [word for word in parts if word not in own]
        if rest:
            keys.add("".join(rest))
    return keys


def _quantity_terms(query: str) -> tuple[list[Unit], list[Unit]]:
    """``(asked, given)``: terms of the query that name a quantity some formula has as an
    input or output ('diameter', '관성모멘트', 'power'), split by whether the query writes a
    value with them ('torque 100 Nm' and a size notation such as 'Ø32' give the quantity), puts
    them as a condition ('with gear ratio', '효율 주고', see ``_conditioned``) or asks for
    them."""
    units = query_units(query)
    names = _all_quantity_names()
    asked, given = [], []
    for unit, kind in zip(units, _query_kinds(units, query), strict=True):
        if kind == "context" or not any(
            "".join(w for w in words(s) if w not in STOPWORDS) in names for s in unit[1]
        ):
            continue
        if (
            _SIZE_NOTATION.fullmatch(unit[0])
            or _given(unit[0], query)
            or _conditioned(unit[0], query)
        ):
            given.append(unit)
        else:
            asked.append(unit)
    return asked, given


def asked_quantities(query: str) -> list[Unit]:
    """Terms of the query that ask for a quantity (see ``_quantity_terms``)."""
    return _quantity_terms(query)[0]


def quantity_roles(formulas: list[dict[str, Any]], query: str) -> list[str]:
    """What each of ``formulas`` does with the quantity the query asks for: 'gives' (an output
    has it), 'gives own' (gives it, and the quantity names the formula's family: 'shaft
    diameter' for a shaft formula), 'takes' (only an input has it, or an output recomputes a
    quantity the query already gives, as a bore formula does for 'Ø32 cylinder thrust') or ''
    (neither). Only a
    quantity that one of ``formulas`` outputs and another only takes counts, and only in a
    query that asks for something (see ``_quantity_terms``); otherwise every role is ''."""
    asked, given = _quantity_terms(query)
    # Taking a quantity that only qualifies the one asked ('부하' of '부하 토크') is no reason
    # to put a formula after others.
    modifiers = _modifiers([*asked, *given], query) if asked else set()
    # A general quantity ('flow', 'load') asked beside a particular one ('flow velocity', 'bolt
    # count') is part of how the question is put, not what it asks for.
    particular = [unit for unit in asked if _unit_kind(unit) != "generic"]
    asked = particular or asked
    if not asked or len(formulas) < 2:
        return [""] * len(formulas)

    def roles(units: list[Unit]) -> list[tuple[list[bool], list[bool]]]:
        found = []
        for formula in formulas:
            outputs, inputs = _quantity_names(formula)
            keys = [_asked_keys(unit, formula) for unit in units]
            found.append(([bool(k & outputs) for k in keys], [bool(k & inputs) for k in keys]))
        return found

    def contrasted(found: list[tuple[list[bool], list[bool]]], count: int) -> list[int]:
        """Terms one formula outputs and another only takes."""
        return [
            j
            for j in range(count)
            if any(gives[j] for gives, _ in found)
            and any(takes[j] and not gives[j] for gives, takes in found)
        ]

    want, have = roles(asked), roles(given)
    moving_asked, moving_given = contrasted(want, len(asked)), contrasted(have, len(given))
    taken = [j for j in moving_asked if asked[j][0] not in modifiers]
    result = []
    for formula, (gives, takes), (recomputed, _) in zip(formulas, want, have, strict=True):
        family = _family(formula)
        if any(gives[j] and _names_family(asked[j], family) for j in moving_asked):
            result.append("gives own")
        elif any(gives[j] for j in moving_asked):
            result.append("gives")
        elif not any(gives) and (
            any(takes[j] for j in taken) or any(recomputed[j] for j in moving_given)
        ):
            # One that gives another quantity the query asks for (a bending stress from the
            # section modulus it takes) still answers.
            result.append("takes")
        else:
            result.append("")
    return result


def _names_family(unit: Unit, family: str) -> bool:
    """Whether a spelling of the term has the family's name as a word ('shaft diameter')."""
    return any(family in words(spelling) or family == _key(spelling) for spelling in unit[1])


def _gives(formula: dict[str, Any], unit: Unit) -> bool:
    """Whether an output of the formula is the quantity the term names: by its name, as
    ``quantity_roles`` reads it, or by a name that ends with it ('fatigueSafetyFactor' gives a
    'safety factor', '피로 안전율' a '안전율')."""
    outputs = _quantity_names(formula)[0]
    keys = {key for key in _asked_keys(unit, formula) if len(key) >= 3}
    return any(name == key or name.endswith(key) for name in outputs for key in keys)


def _particular_asked(query: str) -> list[Unit]:
    """The quantities the query asks for, the particular ones when there are any (see
    ``quantity_roles``)."""
    asked = _quantity_terms(query)[0]
    return [unit for unit in asked if _unit_kind(unit) != "generic"] or asked


@cache
def _known(spellings: tuple[str, ...]) -> bool:
    """Whether any formula has the term."""
    return any(_unit_found(("", spellings), _texts(formula)[0]) for formula in engine.formulas())


def answers_query(formula: dict[str, Any], pool: list[dict[str, Any]], query: str) -> bool:
    """Whether ``formula`` answers the query although it does not cover every word: it gives a
    quantity the query asks for, has a part or phenomenon the query names besides that quantity
    in what it is about, covers at least half the query, and each word it lacks is one the
    catalog knows from other formulas but no formula that gives the asked quantity has
    ('외팔보 끝에 모터를 올리면 처짐': no deflection formula is about a motor, so the motor is
    only the load). A word no formula has may name a calculation the engine lacks, so it keeps
    the answer open, as does a lacking word that another result giving the quantity has."""
    asked = _particular_asked(query)
    giving = [unit for unit in asked if _gives(formula, unit)]
    if not giving:
        return False
    match = relevance(formula, query)
    if not match["anchored"] or match["coverage"] < 0.5:
        return False
    units = query_units(query)
    kinds = _query_kinds(units, query)
    asked_terms = {unit[0] for unit in asked}
    core = _texts(formula)[1]
    if not any(
        kind == "specific" and unit[0] not in asked_terms and _unit_found(unit, core)
        for unit, kind in zip(units, kinds, strict=True)
    ):
        return False
    # Every formula of the catalog counts, not only ``pool``: a formula left out of the results
    # (one that needs review before it runs) that has the lacking word still names the
    # calculation the query asks for, so the top hit does not answer it.
    seen = {id(other) for other in pool}
    others = [
        other
        for other in [*pool, *(f for f in engine.formulas() if id(f) not in seen)]
        if other is not formula and any(_gives(other, unit) for unit in giving)
    ]
    for unit, kind in zip(units, kinds, strict=True):
        if unit[0] not in match["unmatched"]:
            continue
        if kind == "specific" and not _known(unit[1]):
            return False
        if any(_unit_found(unit, _texts(other)[0]) for other in others):
            return False
    return True


# Kinds of input a designer seldom has as a number: properties of a section, a stiffness, an
# inertia, an area, a heat-transfer coefficient. They are fed as ``_links`` reads them, or by an
# output whose name narrows theirs ('stiffnessAtLoad' gives a 'stiffness').
_DERIVED_KINDS = frozenset(
    (
        "secondMoment", "sectionModulus", "linearStiffness", "torsionalStiffness", "inertia",
        "heatTransferCoefficient", "area",
    )
)  # fmt: skip
# Kinds a designer usually measures or chooses: fed only by a formula of the same family that
# is about the quantity ('beltSpeed' from the belt pulley formula, not a temperature rise of a
# brake for a cooling-air flow).
_MEASURED_KINDS = frozenset(
    (
        "length", "time", "speed", "angularSpeed", "angle", "acceleration",
        "angularAcceleration", "pressure", "temperature", "temperatureDifference", "mass",
        "frequency", "density", "volume", "flow",
    )
)  # fmt: skip
# Words of an input name that say its value comes from a part's data sheet ('motorInertia',
# 'ratedTorque', 'dynamicLoadRating'), and words of a dimensionless input that say it is chosen
# ('safetyFactor', 'loadFactor', 'efficiency').
_DATA_SHEET_WORDS = frozenset(("motor", "rotor", "rated", "rating", "catalog", "catalogue"))
_CHOSEN_WORDS = frozenset(("safety", "load", "service", "application", "efficiency"))
_DIMENSIONLESS_KINDS = frozenset((None, "ratio", "count"))
# Families of general formulas that may feed a formula of any family.
_GENERAL_FAMILIES = frozenset(("mechanics",))
FEED_LIMIT = 2


def _about(formula: dict[str, Any], name: str) -> bool:
    """Whether the formula's id or English title names the quantity: its head word and another
    of its words ('meanAngularSpeed' for 'mean rotation speed'; 'meanSpeed' for 'mean flow
    velocity … mean speed', where the qualifier is all there is besides the head). A name of
    one word is too general to tell."""
    text = set(words(f"{formula['id']} {formula.get('titleEn') or ''}"))
    text |= {word[:-1] for word in text if word.endswith("s")}
    parts = [word for word in words(name) if word not in _NAME_QUALIFIERS]
    if len(parts) < 2:
        # 'meanSpeed': with one word left the qualifier is part of what the name says.
        parts = words(name)
    if len(parts) < 2:
        return False
    return parts[-1] in text and any(word in text for word in parts[:-1])


def _related(first: dict[str, Any], second: dict[str, Any]) -> bool:
    """Same family, a domain word in common ('구조' and '구조·진동'), or a general family."""
    if _family(first) == _family(second) or _family(first) in _GENERAL_FAMILIES:
        return True
    return bool(set(words(first.get("domain") or "")) & set(words(second.get("domain") or "")))


def _from_known(formula: dict[str, Any]) -> bool:
    """Whether the formula works from what a designer has: none of its required inputs is of a
    kind seldom known (``_DERIVED_KINDS``). A mean flow speed from a flow rate and a bore
    feeds a pressure drop; a pipe length from a heat-transfer coefficient does not."""
    return not any(
        isinstance(descriptor, dict)
        and descriptor.get("required") is not False
        and not descriptor.get("when")
        and descriptor.get("kind") in _DERIVED_KINDS
        for descriptor in (formula.get("inputs") or {}).values()
    )


def _feed_pairs(first: dict[str, Any], second: dict[str, Any]) -> list[tuple[str, str]]:
    """``(output, input)`` pairs by which ``first`` computes a required input of ``second`` that a
    designer seldom knows. A derived quantity (``_DERIVED_KINDS``) is fed by a related formula
    (``_related``) as ``_links`` reads it or by an output whose name narrows its own; any other
    input only by an output of the same name and kind of a formula about it (``_about``), of the
    same family and working from what a designer has (``_from_known``) for a measured kind
    (``_MEASURED_KINDS``). Inputs that come from a data sheet or
    are a chosen factor (``_DATA_SHEET_WORDS``, ``_CHOSEN_WORDS``) are left out."""
    pairs = []
    outputs = first.get("outputs") or {}
    linked = {inp: out for out, inp in _links(first, second)}
    related = _related(first, second)
    for name, descriptor in (second.get("inputs") or {}).items():
        if not isinstance(descriptor, dict) or descriptor.get("required") is False:
            continue
        if descriptor.get("type") not in _QUANTITY_TYPES or descriptor.get("when"):
            continue
        kind = descriptor.get("kind")
        name_words = set(words(name))
        if _DATA_SHEET_WORDS & name_words or (
            kind in _DIMENSIONLESS_KINDS and _CHOSEN_WORDS & name_words
        ):
            continue
        if kind in _DERIVED_KINDS:
            if not related:
                continue
            key = "".join(words(name))
            narrower = [
                out_name
                for out_name, out in outputs.items()
                if isinstance(out, dict) and out.get("kind") == kind and key in _name_keys(out_name)
            ]
            source = linked.get(name) or next(iter(narrower), None)
            if source:
                pairs.append((source, name))
            continue
        out = outputs.get(name)
        if not isinstance(out, dict) or out.get("kind") != kind or not _about(first, name):
            continue
        if kind in _MEASURED_KINDS and not (
            _family(first) == _family(second) and _from_known(first)
        ):
            continue
        pairs.append((name, name))
    return pairs


def _required_count(formula: dict[str, Any]) -> int:
    return sum(
        1
        for descriptor in (formula.get("inputs") or {}).values()
        if isinstance(descriptor, dict) and descriptor.get("required") is not False
    )


def feeds(
    formula: dict[str, Any],
    pool: list[dict[str, Any]] = (),
    limit: int = FEED_LIMIT,
    query: str = "",
) -> dict[str, list[str]]:
    """Required inputs of ``formula`` that a designer seldom knows and another formula outputs
    (see ``_feed_pairs``) -> up to ``limit`` such formulas: a heat-transfer coefficient needs a
    Nusselt number, a natural frequency a stiffness. Related formulas (``_related``) only, unless
    none gives the input; among them results of ``pool`` (search results, best first) go first,
    then formulas of the same family, of a general family, about the input, and with fewer
    inputs. Deprecated formulas and those that cannot run are left out, as
    are inputs whose value the ``query`` gives ('Re 20000' for a Reynolds number)."""
    given = _quantity_terms(query)[1] if query else []
    known = {key for unit in given for key in _asked_keys(unit, formula)}
    order = {other["id"]: i for i, other in enumerate(pool)}
    found: dict[str, list[tuple[tuple[int, ...], str]]] = {}
    for other in engine.formulas():
        if other["id"] == formula["id"] or not engine.is_runnable(other):
            continue
        if "deprecated" in (other.get("titleEn") or other.get("title") or "").lower():
            continue
        for _out, inp in _feed_pairs(other, formula):
            if known & _name_keys(inp):
                continue
            rank = (
                0 if _related(other, formula) else 1,
                order.get(other["id"], len(order)),
                0 if _family(other) == _family(formula) else 1,
                0 if _family(other) in _GENERAL_FAMILIES else 1,
                0 if _about(other, inp) else 1,
                _required_count(other),
                other["id"],
            )
            found.setdefault(inp, []).append((rank, other["id"]))
    result = {}
    for name, items in found.items():
        items.sort()
        # A formula of another domain only when no related one gives the input.
        best = [formula_id for rank, formula_id in items if rank[0] == items[0][0][0]]
        result[name] = list(dict.fromkeys(best))[:limit]
    return result
