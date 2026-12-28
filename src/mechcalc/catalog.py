"""Find formulas by keyword, and list them one line each.

Search is plain keyword scoring, so the same query always gives the same order: each query
term scores by where it appears (id 7, title 6, domain and search keywords 5, inputs/outputs 4,
summary 2, LaTeX 1). Terms of four or more characters also match word prefixes. A few synonyms map
English and Korean words onto each other, and ``F = ma`` expands to mass and acceleration.
A summary is searched in English and in its Korean edition from ``docs_ko.json``.

A query with Korean in it is read through ``search_glossary.json`` instead: particles and verb
endings come off ('추력은' is '추력', '처지는지' is '처지'), filler ('얼마', '대충', '구해줘')
is dropped, spacing does not matter ('압력 손실' is '압력손실'), and each term scores as the
best of its glossary group, so '압손' finds the pressure-drop formula through 'pressure drop'
and a term with many spellings counts no more than one with a single spelling. Queries
without Korean keep the plain scoring above, so their order does not change.
"""

from __future__ import annotations

import json
import math
import re
import unicodedata
from functools import cache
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
    "pneumatic": ["pneumatic", "공압", "진공"],
    "servo": ["servo", "서보", "모터"],
    "torque": ["torque", "토크"],
}

DOMAIN_ALIASES = {
    "mechanics": ["mechanics", "역학", "공통 역학", "기계역학"],
    "gripper": ["gripper", "grip", "gripper mechanics", "그리퍼", "그리퍼 역학", "파지"],
    "bearing": ["bearing", "베어링", "리니어 가이드"],
    "ballscrew": ["ballscrew", "볼스크류", "볼 스크류"],
    "pneumatic": ["pneumatic", "공압", "진공"],
    "servo": ["servo", "서보", "모터"],
}

_CAMEL_BOUNDARY = re.compile(r"([a-z0-9])([A-Z])")
_F_EQUALS_MA = re.compile(r"(?<![A-Za-z0-9_])[fF]\s*=\s*[mM]\s*[aA](?![A-Za-z0-9_])")
_F_EQUALS_MA_TERMS = ("mass", "질량", "acceleration", "가속도", "inertial", "force", "힘")
_FIELD_WEIGHTS = (
    ("id", 7), ("title", 6), ("domain", 5), ("keywords", 5), ("inputs", 4), ("outputs", 4),
    ("summary", 2), ("latex", 1),
)  # fmt: skip


_HANGUL_SYLLABLE = re.compile("[가-힣]")


def words(text: str) -> list[str]:
    """Lower-case words of ``text``: camelCase is split, and anything but letters and digits
    separates words."""
    text = _CAMEL_BOUNDARY.sub(r"\1 \2", text).lower()
    cleaned = "".join(c if c.isalpha() or unicodedata.category(c)[0] == "N" else " " for c in text)
    return cleaned.split()


def query_terms(query: str) -> list[str]:
    # A one-syllable Korean word is a whole noun (키 key, 축 shaft, 핀 pin), so it stays.
    terms = dict.fromkeys(
        word
        for word in words(query)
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
        "outputs": words(output_text),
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


def score(formula: dict[str, Any], query: list[str], domain: list[str]) -> int:
    fields = _fields(formula)
    total = sum(_points(fields, term) for term in dict.fromkeys([*query, *domain]))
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


def _alternative_points(entry: _KoreanFields, alternative: str) -> tuple[float, float]:
    """Points for one spelling of a term: the weight of the best field it is in, and the sum
    over every field it is in. A Korean spelling is one word whatever its spacing: one of three
    or more syllables counts anywhere in a field written without spaces, a shorter one inside a
    word ('하중' in '임계하중'). An English phrase counts only when all its words are there, at
    the mean of their points."""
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
    return (sum(map(max, parts)) / len(parts), sum(map(sum, parts)) / len(parts))


def _glossary_scores(
    formulas: list[dict[str, Any]], units: list[Unit], domain: list[str]
) -> list[tuple[float, float]]:
    """``(score, breadth)`` of every formula for a Korean query.

    Each term counts once, at the best of its spellings, by the weight of the best field it is
    in, times how rare the term is in the catalog (1 + ln(formulas / formulas with the term)):
    a specific term ('컨베이어') outweighs a common one ('토크'), and a long keyword list does
    not make up for a missing word. The rarity weights are scaled to a mean of 1, so a
    ``domain`` weighs against the query about as it does for an English query. ``breadth`` is
    the same sum with every field a term is in counted, used only to break ties."""
    entries = [_korean_fields(formula) for formula in formulas]
    spellings = [list({_key(alt): alt for alt in unit[1]}.values()) for unit in units]
    table = [
        [
            tuple(map(max, zip(*(_alternative_points(entry, alt) for alt in alts), strict=True)))
            for alts in spellings
        ]
        for entry in entries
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
    if _HANGUL_SYLLABLE.search(query):
        units = query_units(query, ranking=True)
        if _F_EQUALS_MA.search(query):
            units += [(term, (term,)) for term in _F_EQUALS_MA_TERMS]
        # Formulas level on the glossary score keep the order plain keyword scoring gives them
        # (its score, then id). Only among those plain scoring does not find at all does breadth
        # decide.
        formulas, terms = engine.formulas(), query_terms(query)
        ranked = []
        for formula, (points, breadth) in zip(
            formulas, _glossary_scores(formulas, units, domains), strict=True
        ):
            if points > 0:
                plain = score(formula, terms, domains)
                ranked.append((-points, -plain, 0 if plain else -breadth, formula["id"], formula))
        ranked.sort(key=lambda item: item[:4])
        return [(item[4], -item[0]) for item in ranked[:limit]]
    terms = query_terms(query)
    scored = [(formula, score(formula, terms, domains)) for formula in engine.formulas()]
    scored = [item for item in scored if item[1] > 0]
    scored.sort(key=lambda item: (-item[1], item[0]["id"]))
    return scored[:limit]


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
        "deg", "lpm",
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
        "할지",
    )
)  # fmt: skip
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
            "해줘", "해주세요", "주세요", "줘",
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
def _glossary() -> dict[str, tuple[str, ...]]:
    """Glossary key -> every term of every group it belongs to, SYNONYMS included."""
    path = Path(__file__).with_name("search_glossary.json")
    groups = json.loads(path.read_text(encoding="utf-8"))["groups"]
    groups = [*groups, *([canonical, *aliases] for canonical, aliases in SYNONYMS.items())]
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
    return (key, (key, *glossary[key])) if key else None


def _segments(word: str) -> list[str] | None:
    """A Korean compound written without spaces, split into glossary terms of two or more
    characters ('실린더추력' -> ['실린더', '추력']); the last piece may be an ending or filler."""
    glossary = _glossary()

    def split(rest: str) -> list[str] | None:
        if not rest or rest in _SUFFIXES or rest in _FILLER:
            return []
        for size in range(len(rest), 1, -1):
            if rest[:size] in glossary:
                tail = split(rest[size:])
                if tail is not None:
                    return [rest[:size], *tail]
        return None

    parts = split(word) if len(word) >= 4 else None
    return parts if parts and len(parts) > 1 else None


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
            return [(form, (form, *glossary[form]))]
    parts = _segments(word)
    if parts:
        return [(part, (part, *glossary[part])) for part in parts if part in glossary]
    return [] if any(c.isdigit() for c in word) else [_plain_unit(word)]


def query_units(query: str, ranking: bool = False) -> list[Unit]:
    """The query as calculation terms, each with every spelling that counts for it. Runs of up
    to three words that make one glossary term are read as one ('압력 손실', 'ball screw', 'LM
    가이드'); where runs overlap, the reading that puts the most words into glossary terms wins
    ('압축 스프링 상수' is '압축' + '스프링 상수'). Filler and quantities are left out, and a
    term that appears twice counts once. ``ranking`` keeps the words of ``_SOFT``."""
    raw = words(unicodedata.normalize("NFKC", query if isinstance(query, str) else ""))
    glossary = _glossary()
    # best[i]: (words of raw[i:] inside glossary terms or filler, -number of terms, terms)
    best: list[tuple[int, int, list[Unit]]] = [(0, 0, [])] * (len(raw) + 1)
    for i in range(len(raw) - 1, -1, -1):
        options = []
        for size in (3, 2):
            unit = _glossary_unit("".join(raw[i : i + size])) if i + size <= len(raw) else None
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
    return list({unit[0]: unit for unit in best[0][2]}.values())


def _alternatives(word: str) -> list[str]:
    """``word`` and the words of every synonym group it belongs to."""
    found = [word]
    for canonical, aliases in SYNONYMS.items():
        alias_words = [w for alias in aliases for w in words(alias)]
        if word == canonical or word in alias_words:
            found.extend([canonical, *alias_words])
    return list(dict.fromkeys(found))


def relevance(formula: dict[str, Any], query: str) -> dict[str, Any]:
    """How much of the query a formula covers: the share of the query's terms (``query_units``)
    with at least one spelling found anywhere in its id, titles, keywords, domain, summary,
    inputs or outputs (English names and their Korean editions). A Korean spelling also counts
    inside a longer Korean word, since Korean compounds are written with or without spaces, and
    an English phrase counts when its words appear together. This does not change the search
    order; it only tells a weak best match ("the engine may not have this") from a real one."""
    units = query_units(query)
    if not units:
        return {"coverage": 0.0, "matched": [], "unmatched": []}
    inputs, outputs = formula.get("inputs") or {}, formula.get("outputs") or {}
    text = " ".join(
        [
            formula.get("id") or "",
            formula.get("title") or "",
            formula.get("titleEn") or "",
            formula.get("domain") or "",
            " ".join(formula.get("keywords") or []),
            _both(formula.get("summary") or ""),
            _both(formula.get("titleEn") or ""),
            _descriptor_text(inputs),
            _descriptor_text(outputs),
            _korean_names(inputs),
            _korean_names(outputs),
        ]
    )
    vocabulary = set(words(text))
    vocabulary |= {form for word in vocabulary for form in _candidates(word)}
    joined = _key(text)

    def found(alternative: str) -> bool:
        key = _key(alternative)
        if not key:
            return False
        if _HANGUL_SYLLABLE.search(key):
            if len(key) >= 3:
                return key in joined
            return key in vocabulary or (len(key) == 2 and any(key in w for w in vocabulary))
        if len(words(alternative)) > 1:
            return key in joined
        return key in vocabulary or (len(key) >= 4 and any(w.startswith(key) for w in vocabulary))

    matched = [unit[0] for unit in units if any(found(alt) for alt in unit[1])]
    unmatched = [unit[0] for unit in units if unit[0] not in matched]
    return {"coverage": len(matched) / len(units), "matched": matched, "unmatched": unmatched}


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
