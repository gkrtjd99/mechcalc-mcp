"""Find formulas by keyword, and list them one line each.

Search is plain keyword scoring, so the same query always gives the same order: each query
term scores by where it appears (id 7, title 6, domain and search keywords 5, inputs/outputs 4,
summary 2, LaTeX 1). Terms of four or more characters also match word prefixes. A few synonyms map
English and Korean words onto each other, and ``F = ma`` expands to mass and acceleration.
A summary is searched in English and in its Korean edition from ``docs_ko.json``.
"""

from __future__ import annotations

import json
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


def score(formula: dict[str, Any], query: list[str], domain: list[str]) -> int:
    fields = {
        "id": words(formula.get("id") or ""),
        "title": words(f"{formula.get('title') or ''} {formula.get('titleEn') or ''}"),
        "domain": words(formula.get("domain") or ""),
        "keywords": words(" ".join(formula.get("keywords") or [])),
        "summary": words(_both(formula.get("summary") or "")),
        "latex": words(formula.get("latex") or ""),
        "inputs": words(_descriptor_text(formula.get("inputs") or {})),
        "outputs": words(_descriptor_text(formula.get("outputs") or {})),
    }

    def matches(field: str, term: str) -> bool:
        prefix = len(term) >= 4
        return any(word == term or (prefix and word.startswith(term)) for word in fields[field])

    total = 0
    for term in dict.fromkeys([*query, *domain]):
        total += sum(weight for field, weight in _FIELD_WEIGHTS if matches(field, term))
    id_prefix = fields["id"][0] if fields["id"] else ""
    if any(id_prefix.startswith(term) for term in domain):
        total += 8
    return total


def search(query: str, domain: str = "", limit: int = 10) -> list[tuple[dict[str, Any], int]]:
    """``(formula, score)`` pairs, best first; ties go by formula id. The query is read in
    NFKC form, so full-width letters and decomposed Hangul match too."""
    query = unicodedata.normalize("NFKC", query if isinstance(query, str) else "")
    domain = unicodedata.normalize("NFKC", domain if isinstance(domain, str) else "")
    limit = limit if isinstance(limit, int) and not isinstance(limit, bool) and limit > 0 else 0
    terms, domains = query_terms(query), domain_terms(domain)
    scored = [(formula, score(formula, terms, domains)) for formula in engine.formulas()]
    scored = [item for item in scored if item[1] > 0]
    scored.sort(key=lambda item: (-item[1], item[0]["id"]))
    return scored[:limit]


# Words of a request that say nothing about the calculation. Used only to judge how well a
# result covers the query; the search order itself still uses STOPWORDS alone.
_FILLER = frozenset(
    (
        "at", "on", "by", "per", "into", "my", "i", "we", "need", "want", "find", "get",
        "give", "tell", "can", "could", "you", "it", "this", "that", "be", "are", "do", "much",
        "many", "should", "would", "will", "some", "given", "when", "if", "or",
        "해줘", "해주세요", "구해줘", "구해", "알려", "주세요", "얼마", "얼마나", "어떻게", "뭐야",
        "하는", "하려면", "필요한",
    )
)  # fmt: skip
# Trailing Korean particles: '물의' is '물', '하중을' is '하중'.
_PARTICLES = ("으로", "에서", "의", "을", "를", "은", "는", "이", "가", "에", "로", "와", "과")


def _query_words(query: str) -> list[str]:
    """The words a user typed that carry meaning: no stopwords, no synonym expansion."""
    query = unicodedata.normalize("NFKC", query if isinstance(query, str) else "")
    return list(
        dict.fromkeys(
            word
            for word in words(query)
            if (len(word) > 1 or _HANGUL_SYLLABLE.fullmatch(word))
            and word not in STOPWORDS
            and word not in _FILLER
        )
    )


def _stem(word: str) -> str:
    """A Korean word without a trailing particle, when at least one syllable is left."""
    for particle in _PARTICLES:
        if word.endswith(particle) and len(word) > len(particle) and _HANGUL_SYLLABLE.match(word):
            return word[: -len(particle)]
    return word


def _alternatives(word: str) -> list[str]:
    """``word`` and the words of every synonym group it belongs to."""
    found = [word]
    for canonical, aliases in SYNONYMS.items():
        alias_words = [w for alias in aliases for w in words(alias)]
        if word == canonical or word in alias_words:
            found.extend([canonical, *alias_words])
    return list(dict.fromkeys(found))


def relevance(formula: dict[str, Any], query: str) -> dict[str, Any]:
    """How much of the query a formula covers: the share of the user's own words (synonyms
    count) found anywhere in its id, titles, keywords, domain, summary, inputs or outputs. A
    Korean word also counts when it appears inside the Korean title or summary, since Korean
    compounds are written with or without spaces. This does not change the search order; it
    only tells a weak best match ("the engine may not have this") from a real one."""
    terms = _query_words(query)
    if not terms:
        return {"coverage": 0.0, "matched": [], "unmatched": []}
    text = " ".join(
        [
            formula.get("id") or "",
            formula.get("title") or "",
            formula.get("titleEn") or "",
            formula.get("domain") or "",
            " ".join(formula.get("keywords") or []),
            _both(formula.get("summary") or ""),
            _both(formula.get("titleEn") or ""),
            _descriptor_text(formula.get("inputs") or {}),
            _descriptor_text(formula.get("outputs") or {}),
        ]
    )
    vocabulary = set(words(text))
    hangul = re.sub(r"\s+", "", unicodedata.normalize("NFKC", text).lower())

    def found(term: str) -> bool:
        if term in vocabulary:
            return True
        if len(term) >= 4 and any(word.startswith(term) for word in vocabulary):
            return True
        if not _HANGUL_SYLLABLE.search(term):
            return False
        stem = _stem(term)
        return (
            (len(term) >= 2 and term in hangul)
            or stem in vocabulary
            or (len(stem) >= 2 and stem in hangul)
        )

    matched = [term for term in terms if any(found(alt) for alt in _alternatives(term))]
    unmatched = [term for term in terms if term not in matched]
    return {"coverage": len(matched) / len(terms), "matched": matched, "unmatched": unmatched}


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
