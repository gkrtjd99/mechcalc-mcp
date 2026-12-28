"""Calculation sheets and sweeps in one fixed structure, exported as Markdown, HTML, CSV or JSON.

``model`` turns an evaluated chain into the sheet model described in
``docs/templates/README.md``: a title block, key results, the input register, values to
confirm, review notes, one block per step, numbered references and the replay block. Every
renderer prints the same sections in the same order with the same column names, in English
or Korean (``lang="ko"`` translates labels and the formula text that ``docs_ko.json`` covers;
numbers, units, ids and the five provenance codes in CSV/JSON stay as they are).
"""

from __future__ import annotations

import csv
import html
import io
import json
import math
import re
from functools import cache
from pathlib import Path
from typing import Any

from . import adapter, engine, units
from .engine import ENGINE_NAME, ENGINE_VERSION, FORMULA_PACK_VERSION

SHEET_SCHEMA = "mechcalc.sheet.v1"
FORMATS = ("markdown", "html", "csv", "json")
HEADER_FIELDS = ("project", "document", "revision", "date", "prepared", "checked", "approved")
PROVENANCE = ("given", "assumed", "standard", "default", "linked")
CSV_COLUMNS = (
    "section",
    "step",
    "item",
    "value",
    "unit",
    "si_value",
    "si_unit",
    "provenance",
    "note",
)

LABELS: dict[str, dict[str, str]] = {
    "en": {
        "sheet": "Calculation sheet",
        "project": "Project",
        "document": "Document",
        "revision": "Revision",
        "date": "Date",
        "prepared": "Prepared",
        "checked": "Checked",
        "approved": "Approved",
        "engine": "Engine",
        "results": "Key results",
        "inputs": "Input register",
        "confirm": "To confirm",
        "review": "Review notes",
        "steps": "Calculation",
        "references": "References",
        "replay": "Reproduce",
        "step": "step",
        "result": "result",
        "input": "input",
        "value": "value",
        "check": "check",
        "provenance": "provenance",
        "note": "note",
        "formula": "formula",
        "verification": "verification",
        "refs": "references",
        "assumptions": "Assumptions",
        "applicability": "Applicability",
        "limitations": "Limitations",
        "none": "None.",
        "uses": "uses a formula marked",
        "replay_text": "Recompute with the `verify_calculation` tool or "
        "`mechcalc.report.verify(replay)`; the same engine gives the same fingerprint.",
        "footer": "a sizing aid, not a certified design tool",
        "varied": "varied",
        "from": "from",
        "to": "to",
        "points": "points",
        "holds": "holds",
        "boundary": "boundary",
        "bracket": "bracket",
        "range": "Range and boundaries",
        "grid": "Grid",
        "sweep_replay": "Each grid point is an ordinary chain; `calculation_report` on any one "
        "gives its full sheet.",
        "never": "never",
        "always": "whole range",
        "sweep": "Sweep",
    },
    "ko": {
        "sheet": "계산서",
        "project": "프로젝트",
        "document": "문서번호",
        "revision": "개정",
        "date": "일자",
        "prepared": "작성",
        "checked": "검토",
        "approved": "승인",
        "engine": "엔진",
        "results": "주요 결과",
        "inputs": "입력 목록",
        "confirm": "확인 필요",
        "review": "검토 메모",
        "steps": "계산",
        "references": "참고문헌",
        "replay": "재현",
        "step": "단계",
        "result": "결과",
        "input": "입력",
        "value": "값",
        "check": "판정",
        "provenance": "구분",
        "note": "비고",
        "formula": "공식",
        "verification": "검증",
        "refs": "참고",
        "assumptions": "가정",
        "applicability": "적용 조건",
        "limitations": "한계",
        "none": "없음.",
        "uses": "단계의 공식 검증 등급:",
        "replay_text": "`verify_calculation` 도구나 `mechcalc.report.verify(replay)`로 다시 "
        "계산할 수 있습니다. 같은 엔진이면 fingerprint가 같습니다.",
        "footer": "설계 선정을 돕는 도구이며 인증된 설계 도구가 아닙니다",
        "varied": "변화 입력",
        "from": "시작",
        "to": "끝",
        "points": "점 수",
        "holds": "만족 구간",
        "boundary": "경계",
        "bracket": "경계 구간",
        "range": "범위와 경계",
        "grid": "격자",
        "sweep_replay": "격자의 각 점은 일반 체인입니다. 어느 점이든 `calculation_report`로 "
        "전체 계산서를 만들 수 있습니다.",
        "never": "없음",
        "always": "전 구간",
        "sweep": "범위 탐색",
    },
}
PROVENANCE_KO = {
    "given": "제공값",
    "assumed": "가정값",
    "standard": "규격값",
    "default": "기본값",
    "linked": "연결값",
}
STATUS_KO = {
    "source_verified": "출처 대조",
    "golden_tested": "기준 예제 시험",
    "review_required": "검토 대기",
    "estimate_only": "추정용",
}
LEVEL_KO = {"sizing": "선정용", "indicative": "참고용"}
WEAK = ("review_required", "estimate_only")


# --- the model ------------------------------------------------------------------------------


@cache
def _korean() -> dict[str, str]:
    return json.loads(Path(__file__).with_name("docs_ko.json").read_text(encoding="utf-8"))


def _say(text: str, lang: str) -> str:
    return _korean().get(text, text) if lang == "ko" else text


_ACRONYM = re.compile(r"([A-Z]+)([A-Z][a-z])")
_CAMEL = re.compile(r"([a-z0-9])([A-Z])")


def label_key(name: str) -> str:
    """The English phrase of an input or output name, the key its Korean label has in
    ``docs_ko.json``: 'gaugePressure' -> 'gauge pressure', 'loadInertiaAtMotorAxis' -> 'load
    inertia at motor axis'."""
    spaced = _CAMEL.sub(r"\1 \2", _ACRONYM.sub(r"\1 \2", name))
    return " ".join(spaced.replace("_", " ").split()).lower()


def label(name: str, lang: str) -> str:
    """How a sheet shows an input or output name: in Korean, its Korean label with the name
    after it ('게이지 압력 (gaugePressure)') when ``docs_ko.json`` has one; the name itself
    otherwise. The name stays the key in CSV, JSON and the replay block."""
    if lang != "ko":
        return name
    korean = _korean().get(label_key(name))
    return f"{korean} ({name})" if korean else name


def _number(value: Any) -> bool:
    return isinstance(value, int | float) and not isinstance(value, bool)


def _exact(value: Any) -> Any:
    if isinstance(value, float) and not math.isfinite(value):
        return "NaN" if value != value else ("Infinity" if value > 0 else "-Infinity")
    return value


def _value(display: str, exact: Any, unit: str | None, shown: Any = None, shown_unit: str = ""):
    return {
        "display": display,
        "exact": _exact(exact),
        "unit": unit or "1",
        "shown": shown,
        "shownUnit": shown_unit,
    }


def _provenance(item: dict[str, Any]) -> str:
    source = item.get("source")
    if source == "explicit_assumption":
        return "assumed"
    if source == "formula_default":
        return "default"
    if source == "derived_result":
        return "linked"
    if isinstance(source, str) and source.startswith("standard"):
        return "standard"
    return "given"


def _input_kind(formula_id: str, name: str) -> str | None:
    descriptor = ((engine.get_formula(formula_id) or {}).get("inputs") or {}).get(name) or {}
    return descriptor.get("kind")


def _input_entry(
    step: str, formula_id: str, name: str, item: dict[str, Any], node_input: Any, lang: str = "en"
) -> dict[str, Any]:
    provenance = _provenance(item)
    value, unit = item.get("value"), item.get("unit") or "1"
    if _number(value):
        shown = adapter.fmt(value)
        display = shown + (f" {unit}" if unit != "1" else "")
        kind = _input_kind(formula_id, name)
        si_unit = units.canonical_unit_by_kind.get(kind, unit) if kind else unit
        try:
            exact = units.to_canonical(kind, value, unit) if kind and unit != "1" else value
        except Exception:  # noqa: BLE001 - a unit the table cannot convert keeps its own
            exact, si_unit = value, unit
    else:
        shown, display, exact, si_unit = str(value), str(value), value, ""
    note = None
    if provenance == "assumed":
        note = item.get("assumption")
    elif item.get("source") == "catalog_spec":
        note = item.get("sourceId")
    elif provenance == "linked" and isinstance(node_input, dict):
        note = f"{node_input.get('fromNode')}.{node_input.get('output')}"
    elif provenance == "standard":
        note = item.get("sourceId") or item.get("assumption")
    if item.get("note"):  # free text written with the value: '50 mm (bore)'
        note = f"{note}; {item['note']}" if note else str(item["note"])
    return {
        "step": step,
        "name": name,
        "label": label(name, lang),
        "value": _value(display, exact, si_unit, shown, "" if unit == "1" else unit),
        "provenance": provenance,
        "note": note,
    }


def _output_entry(name: str, out: Any, lang: str = "en") -> dict[str, Any] | None:
    lines = adapter.validation_lines(out)
    if lines is not None:
        verdict = "PASS" if lines and all(line.startswith("PASS") for line in lines) else "FAIL"
        if not lines:
            verdict = None
        return {
            "name": name,
            "label": label(name, lang),
            "lines": lines,
            "check": verdict,
            "value": None,
        }
    text = adapter.readable(out)
    if text is None:
        return None
    value = out.get("value") if isinstance(out, dict) else None
    unit = out.get("unit") if isinstance(out, dict) else None
    shown = adapter.display(out) if isinstance(out, dict) else None
    if shown and _number(shown[0]) and math.isfinite(shown[0]):
        shown_value, shown_unit = adapter.fmt(shown[0]), shown[1]
    else:
        shown_value, shown_unit = (text, "") if not _number(value) else (adapter.fmt(value), unit)
    if shown_unit == "1":
        shown_unit = ""
    exact = value if _number(value) else text
    return {
        "name": name,
        "label": label(name, lang),
        "lines": None,
        "check": None,
        "value": _value(text, exact, unit if _number(value) else "", shown_value, shown_unit),
    }


def model(
    nodes: list[dict[str, Any]],
    result: dict[str, Any],
    replay: dict[str, Any],
    title: str | None = None,
    header: dict[str, Any] | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    """The sheet model of an evaluated chain (``result`` from ``engine.evaluate_chain``)."""
    results = result["results"]
    by_id = {node["id"]: node for node in nodes}
    header = header or {}
    head = {"title": title or LABELS[lang]["sheet"]}
    head.update({key: (str(header[key]) if header.get(key) else None) for key in HEADER_FIELDS})
    head.update(
        {
            "engine": f"{ENGINE_NAME} {ENGINE_VERSION}",
            "formulaPack": FORMULA_PACK_VERSION,
            "graphId": replay["graphId"],
            "fingerprint": replay["fingerprint"],
        }
    )

    references: list[dict[str, Any]] = []
    ref_index: dict[tuple[str, str], int] = {}
    steps, inputs, key_results, confirm, review = [], [], [], [], []
    last = results[-1]
    for index, item in enumerate(results, 1):
        step_id, artifact = item["nodeId"], item["artifact"]
        formula_id = artifact.get("formulaId")
        verification = artifact.get("verification") or {}
        node_inputs = (by_id.get(step_id) or {}).get("inputs") or {}
        step_inputs = [
            _input_entry(step_id, formula_id, name, value, node_inputs.get(name), lang)
            for name, value in (artifact.get("inputs") or {}).items()
        ]
        inputs += step_inputs
        confirm += [
            {
                "step": e["step"],
                "name": e["name"],
                "label": e["label"],
                "value": e["value"],
                "reason": e["note"],
            }
            for e in step_inputs
            if e["provenance"] == "assumed"
        ]
        outputs = [
            entry
            for name, out in (artifact.get("outputs") or {}).items()
            if (entry := _output_entry(name, out, lang)) is not None
        ]
        for entry in outputs:
            if item is last or entry["lines"] is not None:
                key_results.append({"step": step_id, **entry})
            if entry["lines"]:
                review += [
                    {"step": step_id, "kind": "check", "text": line}
                    for line in entry["lines"]
                    if not line.startswith("PASS")
                ]
        status = verification.get("status")
        if status in WEAK:
            review.append({"step": step_id, "kind": "verification", "status": status})
        cited = []
        for source in verification.get("sourceLocators") or []:
            key = (str(source.get("sourceId") or ""), str(source.get("locator") or ""))
            if key not in ref_index:
                ref_index[key] = len(references) + 1
                references.append(
                    {"n": ref_index[key], "id": key[0], "locator": _say(key[1], lang)}
                )
            if ref_index[key] not in cited:
                cited.append(ref_index[key])
        calculation = artifact.get("calculation") or {}
        substitution = []
        if calculation.get("numericExpression"):
            substitution.append(str(calculation["numericExpression"]))
            for part in calculation.get("steps") or []:
                if isinstance(part, dict) and part.get("label"):
                    value = part.get("value")
                    shown = adapter.fmt(value) if _number(value) else value
                    name = str(part["label"])
                    if lang == "ko":
                        name = _korean().get(label_key(name), name)
                    line = f"  {name}: {part.get('expression', '')} = {shown}"
                    substitution.append(f"{line} {part.get('unit') or ''}".rstrip())
        title_text = (
            artifact.get("formulaTitle")
            if lang == "ko"
            else artifact.get("formulaTitleEn") or artifact.get("formulaTitle")
        )
        steps.append(
            {
                "index": index,
                "id": step_id,
                "title": title_text,
                "formulaId": formula_id,
                "verification": {"status": status, "level": verification.get("level")},
                "latex": artifact.get("formulaLatex"),
                "inputs": step_inputs,
                "substitution": substitution,
                "results": outputs,
                "assumptions": [_say(t, lang) for t in artifact.get("assumptions") or []],
                "applicability": [_say(t, lang) for t in verification.get("applicability") or []],
                "limitations": [_say(t, lang) for t in artifact.get("limitations") or []],
                "references": cited,
            }
        )
    return {
        "schema": SHEET_SCHEMA,
        "language": lang,
        "header": head,
        "results": key_results,
        "inputs": inputs,
        "toConfirm": confirm,
        "review": review,
        "steps": steps,
        "references": references,
        "replay": replay,
    }


# --- shared wording -------------------------------------------------------------------------


def _prov(word: str, lang: str) -> str:
    return PROVENANCE_KO.get(word, word) if lang == "ko" else word


def _status(status: Any, level: Any, lang: str) -> tuple[str, str]:
    if lang == "ko":
        return (
            f"{status} ({STATUS_KO.get(status, '')})" if status else "–",
            LEVEL_KO.get(level, level or ""),
        )
    return str(status or "–"), str(level or "")


def _review_text(entry: dict[str, Any], lang: str) -> tuple[str, str | None]:
    """(text before the badge, status for the badge)."""
    L = LABELS[lang]
    if entry["kind"] == "check":
        return entry["text"], None
    return f"{L['uses']}", entry["status"]


def _aside(entry: dict[str, Any], lang: str) -> str:
    """' (게이지 압력)' after a 'step.name' reference when the name has a Korean label."""
    shown = entry.get("label") or entry["name"]
    return "" if shown == entry["name"] else f" ({shown.rsplit(' (', 1)[0]})"


def _cell(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _value_text(entry: dict[str, Any]) -> str:
    return "<br>".join(entry["lines"]) if entry["lines"] is not None else entry["value"]["display"]


# --- Markdown -------------------------------------------------------------------------------


def to_markdown(sheet: dict[str, Any]) -> str:
    lang = sheet["language"]
    L = LABELS[lang]
    h = sheet["header"]
    out = [f"# {h['title']}", ""]
    out += [
        f"| {L['project']} | {L['document']} | {L['revision']} | {L['date']} |",
        "|---|---|---|---|",
        "| "
        + " | ".join(_cell(h[k] or "") for k in ("project", "document", "revision", "date"))
        + " |",
        "",
        f"| {L['prepared']} | {L['checked']} | {L['approved']} |",
        "|---|---|---|",
        "| " + " | ".join(_cell(h[k] or "") for k in ("prepared", "checked", "approved")) + " |",
        "",
        f"{L['engine']} `{h['engine']}` · formula pack `{h['formulaPack']}` · graph "
        f"`{h['graphId']}` · fingerprint `{h['fingerprint'][:19]}…`",
        "",
        f"## 1. {L['results']}",
        "",
        f"| {L['step']} | {L['result']} | {L['value']} | {L['check']} |",
        "|---|---|---|---|",
    ]
    for r in sheet["results"]:
        out.append(
            f"| {r['step']} | **{_cell(r['label'])}** | **{_cell(_value_text(r))}** | "
            f"{r['check'] or '–'} |"
        )
    out += ["", f"## 2. {L['inputs']}", ""]
    out += [
        f"| {L['step']} | {L['input']} | {L['value']} | {L['provenance']} | {L['note']} |",
        "|---|---|---|---|---|",
    ]
    for e in sheet["inputs"]:
        prov = _prov(e["provenance"], lang)
        prov = f"**{prov}**" if e["provenance"] == "assumed" else prov
        out.append(
            f"| {e['step']} | {_cell(e['label'])} | {_cell(e['value']['display'])} | {prov} | "
            f"{_cell(e['note'] or '')} |"
        )
    out += ["", f"## 3. {L['confirm']}", ""]
    out += [
        f"- `{c['step']}.{c['name']}`{_aside(c, lang)} = {c['value']['display']} — "
        f"{_prov('assumed', lang)}: "
        f"{c['reason']}"
        for c in sheet["toConfirm"]
    ] or [f"- {L['none']}"]
    out += ["", f"## 4. {L['review']}", ""]
    lines = []
    for r in sheet["review"]:
        text, status = _review_text(r, lang)
        lines.append(
            f"- `{r['step']}`: {_cell(text)}"
            if status is None
            else f"- `{r['step']}` {text} **{_status(status, None, lang)[0]}**."
        )
    out += lines or [f"- {L['none']}"]
    out += ["", f"## 5. {L['steps']}", ""]
    for s in sheet["steps"]:
        status, level = _status(s["verification"]["status"], s["verification"]["level"], lang)
        refs = " ".join(f"[{n}]" for n in s["references"]) or "–"
        out += [
            f"### 5.{s['index']} {s['title']} ({s['id']})",
            "",
            f"{L['formula']} `{s['formulaId']}` · {L['verification']} **{status}** ({level}) · "
            f"{L['refs']} {refs}",
            "",
        ]
        if s["latex"]:
            out += ["$$", s["latex"], "$$", ""]
        out += [f"| {L['input']} | {L['value']} | {L['provenance']} |", "|---|---|---|"]
        for e in s["inputs"]:
            prov = _prov(e["provenance"], lang)
            if e["provenance"] == "assumed":
                prov = f"**{prov}**"
            elif e["provenance"] in ("linked", "standard", "given") and e["note"]:
                prov = f"{prov}: {e['note']}"
            out.append(f"| {_cell(e['label'])} | {_cell(e['value']['display'])} | {_cell(prov)} |")
        out.append("")
        if s["substitution"]:
            out += ["```text", *s["substitution"], "```", ""]
        out += [f"| {L['result']} | {L['value']} |", "|---|---|"]
        out += [f"| {_cell(r['label'])} | {_cell(_value_text(r))} |" for r in s["results"]]
        out.append("")
        for key in ("assumptions", "applicability", "limitations"):
            out += [f"**{L[key]}**"]
            out += [f"- {t}" for t in s[key]] or [f"- {L['none']}"]
            out.append("")
    out += [f"## 6. {L['references']}", ""]
    out += [f"{r['n']}. {r['id']} — {r['locator']}" for r in sheet["references"]] or [L["none"]]
    out += [
        "",
        f"## 7. {L['replay']}",
        "",
        L["replay_text"],
        "",
        "```json",
        json.dumps(sheet["replay"], ensure_ascii=False, indent=1),
        "```",
        "",
    ]
    return "\n".join(out)


# --- HTML -----------------------------------------------------------------------------------


@cache
def _html_style() -> str:
    return Path(__file__).with_name("sheet.css").read_text(encoding="utf-8")


def _e(text: Any) -> str:
    return html.escape("" if text is None else str(text))


def _badge(word: str, lang: str, css: str | None = None) -> str:
    return f'<span class="badge {_e(css or word)}">{_e(_prov(word, lang))}</span>'


def _status_badge(status: Any, lang: str) -> str:
    label = f"{status} · {STATUS_KO.get(status, '')}" if lang == "ko" and status else status
    return f'<span class="badge {_e(status)}">{_e(label or "–")}</span>'


def _ul(items: list[str], lang: str) -> str:
    if not items:
        return f'<ul><li class="none">{_e(LABELS[lang]["none"])}</li></ul>'
    return "<ul>" + "".join(f"<li>{_e(t)}</li>" for t in items) + "</ul>"


def _html_value(entry: dict[str, Any]) -> str:
    if entry["lines"] is not None:
        return "<br>".join(_e(line) for line in entry["lines"])
    return _e(entry["value"]["display"])


def _html_input_rows(entries: list[dict[str, Any]], lang: str, register: bool) -> str:
    rows = []
    for e in entries:
        note = _e(e["note"] or "")
        badge = _badge(e["provenance"], lang)
        if register:
            rows.append(
                f"<tr><td>{_e(e['step'])}</td><td>{_e(e['label'])}</td>"
                f'<td class="num">{_e(e["value"]["display"])}</td><td>{badge}</td><td>{note}</td></tr>'
            )
        else:
            extra = (
                f" {note}" if e["provenance"] in ("linked", "standard", "given") and note else ""
            )
            rows.append(
                f"<tr><td>{_e(e['label'])}</td>"
                f'<td class="num">{_e(e["value"]["display"])}</td><td>{badge}{extra}</td></tr>'
            )
    return "".join(rows)


def to_html(sheet: dict[str, Any]) -> str:
    lang = sheet["language"]
    L = LABELS[lang]
    h = sheet["header"]
    doc = " · ".join(_e(h[k]) for k in ("document", "revision") if h[k])
    title = _e(h["title"]) + (f" · {doc}" if doc else "")
    cells = [(L[k], h[k]) for k in ("project", "document", "revision", "date")]
    cells += [(L[k], h[k]) for k in ("prepared", "checked", "approved")]
    cells.append((L["engine"], f"{h['engine']} · pack {h['formulaPack']}"))
    block = "".join(f"<div><b>{_e(k)}</b>{_e(v or '')}</div>" for k, v in cells)
    parts = [
        "<!DOCTYPE html>",
        f'<html lang="{lang}">',
        "<head>",
        '<meta charset="utf-8">',
        f"<title>{title}</title>",
        f'<meta name="generator" content="{_e(h["engine"])}">',
        "<script>window.MathJax = {tex: {inlineMath: [['\\\\(', '\\\\)']]}, "
        "svg: {fontCache: 'global'}};</script>",
        '<script async src="https://cdn.jsdelivr.net/npm/mathjax@3/es5/tex-svg.js"></script>',
        f"<style>\n{_html_style()}</style>",
        "</head>",
        "<body>",
        f"<h1>{_e(h['title'])}</h1>",
        f'<div class="titleblock">{block}</div>',
        f'<p class="meta">graph <code>{_e(h["graphId"])}</code> · fingerprint '
        f"<code>{_e(h['fingerprint'][:19])}…</code></p>",
        f"<h2>1. {_e(L['results'])}</h2>",
        '<table class="key">',
        f"<tr><th>{_e(L['step'])}</th><th>{_e(L['result'])}</th><th>{_e(L['value'])}</th>"
        f"<th>{_e(L['check'])}</th></tr>",
    ]
    for r in sheet["results"]:
        check = (
            f'<span class="badge {r["check"]}">{r["check"]}</span>'
            if r["check"]
            else '<span class="none">–</span>'
        )
        parts.append(
            f"<tr><td>{_e(r['step'])}</td><td>{_e(r['label'])}</td>"
            f'<td class="num">{_html_value(r)}</td><td>{check}</td></tr>'
        )
    parts += [
        "</table>",
        f"<h2>2. {_e(L['inputs'])}</h2>",
        "<table>",
        f"<tr><th>{_e(L['step'])}</th><th>{_e(L['input'])}</th><th>{_e(L['value'])}</th>"
        f"<th>{_e(L['provenance'])}</th><th>{_e(L['note'])}</th></tr>",
        _html_input_rows(sheet["inputs"], lang, register=True),
        "</table>",
        f"<h2>3. {_e(L['confirm'])}</h2>",
    ]
    confirm = [
        f"<li><code>{_e(c['step'])}.{_e(c['name'])}</code>{_e(_aside(c, lang))} = "
        f"{_e(c['value']['display'])} "
        f"{_badge('assumed', lang)} {_e(c['reason'])}</li>"
        for c in sheet["toConfirm"]
    ]
    parts.append(
        "<ul>" + "".join(confirm) + "</ul>"
        if confirm
        else f'<ul><li class="none">{_e(L["none"])}</li></ul>'
    )
    parts.append(f"<h2>4. {_e(L['review'])}</h2>")
    notes = []
    for r in sheet["review"]:
        text, status = _review_text(r, lang)
        if status is None:
            notes.append(f"<li><code>{_e(r['step'])}</code>: {_e(text)}</li>")
        else:
            notes.append(
                f"<li><code>{_e(r['step'])}</code> {_e(text)} {_status_badge(status, lang)}</li>"
            )
    parts.append(
        "<ul>" + "".join(notes) + "</ul>"
        if notes
        else f'<ul><li class="none">{_e(L["none"])}</li></ul>'
    )
    parts.append(f"<h2>5. {_e(L['steps'])}</h2>")
    for s in sheet["steps"]:
        level = s["verification"]["level"] or ""
        level = LEVEL_KO.get(level, level) if lang == "ko" else level
        refs = " ".join(f"[{n}]" for n in s["references"]) or "–"
        parts += [
            '<section class="step">',
            f'<h3>5.{s["index"]} {_e(s["title"])} <span class="meta">({_e(s["id"])})</span></h3>',
            f'<p class="meta">{_e(L["formula"])} <code>{_e(s["formulaId"])}</code> · '
            f"{_status_badge(s['verification']['status'], lang)} {_e(level)} · "
            f"{_e(L['refs'])} {refs}</p>",
        ]
        if s["latex"]:
            parts.append(f'<div class="eq">$${_e(s["latex"])}$$</div>')
        parts += [
            "<table>",
            f"<tr><th>{_e(L['input'])}</th><th>{_e(L['value'])}</th>"
            f"<th>{_e(L['provenance'])}</th></tr>",
            _html_input_rows(s["inputs"], lang, register=False),
            "</table>",
        ]
        if s["substitution"]:
            parts.append("<pre>" + _e("\n".join(s["substitution"])) + "</pre>")
        parts += [
            "<table>",
            f"<tr><th>{_e(L['result'])}</th><th>{_e(L['value'])}</th></tr>",
            "".join(
                f'<tr><td>{_e(r["label"])}</td><td class="num">{_html_value(r)}</td></tr>'
                for r in s["results"]
            ),
            "</table>",
        ]
        for key in ("assumptions", "applicability", "limitations"):
            parts.append(f"<b>{_e(L[key])}</b>{_ul(s[key], lang)}")
        parts.append("</section>")
    parts.append(f"<h2>6. {_e(L['references'])}</h2>")
    refs = "".join(f"<li>{_e(r['id'])} — {_e(r['locator'])}</li>" for r in sheet["references"])
    parts.append(f"<ol>{refs}</ol>" if refs else f'<p class="none">{_e(L["none"])}</p>')
    replay_text = L["replay_text"].replace("`", "")
    parts += [
        f"<h2>7. {_e(L['replay'])}</h2>",
        f"<p>{_e(replay_text)}</p>",
        "<pre>" + _e(json.dumps(sheet["replay"], ensure_ascii=False, indent=1)) + "</pre>",
        f"<footer>{_e(h['engine'])} · {_e(L['footer'])} · fingerprint {_e(h['fingerprint'])}"
        "</footer>",
        "</body>",
        "</html>",
        "",
    ]
    return "\n".join(parts)


# --- CSV and JSON ---------------------------------------------------------------------------


def _csv_text(rows: list[list[Any]]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\r\n")
    writer.writerows(rows)
    return "\ufeff" + buffer.getvalue()


def _si(value: dict[str, Any] | None) -> tuple[Any, Any]:
    if not value or not _number(value.get("exact")):
        return "", ""
    exact = value["exact"]
    if isinstance(exact, float):
        exact = str(int(exact)) if exact.is_integer() and abs(exact) < 1e15 else repr(exact)
    return exact, value["unit"]


def to_csv(sheet: dict[str, Any]) -> str:
    rows: list[list[Any]] = [list(CSV_COLUMNS)]
    h = sheet["header"]
    for key in ("title", *HEADER_FIELDS, "engine", "formulaPack", "graphId", "fingerprint"):
        rows.append(["header", "", key, h.get(key) or "", "", "", "", "", ""])
    for r in sheet["results"]:
        if r["lines"] is not None:
            for line in r["lines"]:
                rows.append(["result", r["step"], r["name"], line, "", "", "", "", r["check"]])
            continue
        si_value, si_unit = _si(r["value"])
        rows.append(
            ["result", r["step"], r["name"], r["value"]["shown"], r["value"]["shownUnit"]]
            + [si_value, si_unit, "", ""]
        )
    for e in sheet["inputs"]:
        si_value, si_unit = _si(e["value"])
        rows.append(
            ["input", e["step"], e["name"], e["value"]["shown"], e["value"]["shownUnit"]]
            + [si_value, si_unit, e["provenance"], e["note"] or ""]
        )
    for c in sheet["toConfirm"]:
        si_value, si_unit = _si(c["value"])
        rows.append(
            ["confirm", c["step"], c["name"], c["value"]["shown"], c["value"]["shownUnit"]]
            + [si_value, si_unit, "assumed", c["reason"] or ""]
        )
    formula_of = {s["id"]: s["formulaId"] for s in sheet["steps"]}
    for r in sheet["review"]:
        if r["kind"] == "check":
            rows.append(["review", r["step"], "", r["text"], "", "", "", "FAIL", ""])
        else:
            rows.append(
                ["review", r["step"], "", "", "", "", "", r["status"], formula_of[r["step"]]]
            )
    for s in sheet["steps"]:
        for r in s["results"]:
            if r["lines"] is not None:
                for line in r["lines"]:
                    rows.append(
                        ["step", s["id"], r["name"], line, "", "", ""]
                        + [s["verification"]["status"] or "", s["formulaId"]]
                    )
                continue
            si_value, si_unit = _si(r["value"])
            rows.append(
                ["step", s["id"], r["name"], r["value"]["shown"], r["value"]["shownUnit"]]
                + [si_value, si_unit, s["verification"]["status"] or "", s["formulaId"]]
            )
    for ref in sheet["references"]:
        steps = [s["id"] for s in sheet["steps"] if ref["n"] in s["references"]]
        rows.append(
            [
                "reference",
                " ".join(steps),
                ref["n"],
                "",
                "",
                "",
                "",
                "",
                f"{ref['id']}: {ref['locator']}",
            ]
        )
    return _csv_text(rows)


def _strip(value: Any) -> Any:
    """The JSON value object: display, exact and SI unit only."""
    if isinstance(value, dict) and "display" in value:
        return {"display": value["display"], "exact": value["exact"], "unit": value["unit"]}
    return value


def to_json(sheet: dict[str, Any]) -> str:
    def entry(e: dict[str, Any]) -> dict[str, Any]:
        # A label is written only when it says more than the name (a Korean label).
        return {k: _strip(v) for k, v in e.items() if not (k == "label" and v == e.get("name"))}

    def output(r: dict[str, Any]) -> dict[str, Any]:
        out = {"name": r["name"]}
        if r["label"] != r["name"]:
            out["label"] = r["label"]
        if r["lines"] is not None:
            out.update({"checks": r["lines"], "verdict": r["check"]})
        else:
            out["value"] = _strip(r["value"])
        return out

    data = {
        "schema": sheet["schema"],
        "language": sheet["language"],
        "header": sheet["header"],
        "results": [{"step": r["step"], **output(r)} for r in sheet["results"]],
        "inputs": [entry(e) for e in sheet["inputs"]],
        "toConfirm": [entry(c) for c in sheet["toConfirm"]],
        "review": sheet["review"],
        "steps": [
            {
                **{k: v for k, v in s.items() if k not in ("inputs", "results")},
                "inputs": [entry(e) for e in s["inputs"]],
                "results": [output(r) for r in s["results"]],
            }
            for s in sheet["steps"]
        ],
        "references": sheet["references"],
        "replay": sheet["replay"],
    }
    return json.dumps(adapter.json_safe(data), ensure_ascii=False, indent=1) + "\n"


def render(sheet: dict[str, Any], fmt: str) -> str:
    return {"markdown": to_markdown, "html": to_html, "csv": to_csv, "json": to_json}[fmt](sheet)


# --- sweeps ---------------------------------------------------------------------------------


def sweep_model(
    result: dict[str, Any],
    start: str,
    stop: str,
    points: int,
    scale: str,
    assumed: list[dict[str, Any]],
    title: str | None = None,
    lang: str = "en",
) -> dict[str, Any]:
    """A sweep result (``sweep.run``) with the range it covered and the assumed inputs."""
    return {
        "schema": "mechcalc.sweep.v1",
        "language": lang,
        "title": title or LABELS[lang]["sweep"],
        "engine": f"{ENGINE_NAME} {ENGINE_VERSION}",
        "formulaPack": FORMULA_PACK_VERSION,
        "varied": result.get("varied"),
        "start": start,
        "stop": stop,
        "points": points,
        "scale": scale,
        "columns": result.get("columns") or [],
        "rows": result.get("rows") or [],
        "checks": result.get("checks") or [],
        "errors": result.get("errors") or [],
        "toConfirm": assumed,
    }


def _grid_cell(value: Any) -> str:
    if value is True:
        return "PASS"
    if value is False:
        return "FAIL"
    if value is None:
        return ""
    return adapter.fmt(value) if _number(value) else str(value)


def _held(check: dict[str, Any], sweep: dict[str, Any], lang: str) -> str:
    L = LABELS[lang]
    holds = check.get("holds")
    if holds == "everywhere":
        return L["always"]
    if holds == "nowhere":
        return L["never"]
    bounds = check.get("boundaries") or []
    rows = sweep["rows"]
    single = len(sweep["checks"]) == 1 and len(bounds) == 1 and rows
    if single and isinstance(rows[0][-1], bool) and bounds[0][:1].isdigit():
        number = bounds[0].split()[0]
        unit = bounds[0][len(number) :].strip()
        start, stop = sweep["start"].split()[0], sweep["stop"].split()[0]
        span = f"{start} – {number}" if rows[0][-1] else f"{number} – {stop}"
        return f"{span} {unit}".strip()
    return "partly" if lang == "en" else "일부"


def sweep_markdown(sweep: dict[str, Any]) -> str:
    lang = sweep["language"]
    L = LABELS[lang]
    columns = sweep["columns"]
    out = [
        f"# {sweep['title']}",
        "",
        f"{L['engine']} `{sweep['engine']}` · formula pack `{sweep['formulaPack']}` · "
        + (
            f"{sweep['points']} points, {sweep['scale']}"
            if lang == "en"
            else f"점 {sweep['points']}개, {'로그' if sweep['scale'] == 'log' else '선형'} 간격"
        ),
        "",
        f"## 1. {L['range']}",
        "",
        f"| {L['varied']} | {L['from']} | {L['to']} | {L['points']} |",
        "|---|---|---|---|",
        f"| {sweep['varied']} | {sweep['start']} | {sweep['stop']} | {sweep['points']} |",
        "",
    ]
    if sweep["checks"]:
        out += [
            f"| {L['check']} | {L['holds']} | {L['boundary']} | {L['bracket']} |",
            "|---|---|---|---|",
        ]
        for c in sweep["checks"]:
            bounds = ", ".join(f"**{b}**" for b in c.get("boundaries") or []) or "–"
            brackets = ", ".join(f"[{a:.8g}, {b:.8g}]" for a, b in (c.get("brackets") or [])) or "–"
            out.append(f"| {_cell(c['check'])} | {_held(c, sweep, lang)} | {bounds} | {brackets} |")
        out.append("")
    else:
        out += [L["none"], ""]
    header = [c.replace("checks ok", L["check"]) for c in columns]
    out += [f"## 2. {L['grid']}", "", "| " + " | ".join(header) + " |"]
    out.append("|" + "---|" * len(header))
    out += ["| " + " | ".join(_grid_cell(v) for v in row) + " |" for row in sweep["rows"]]
    out += ["", f"## 3. {L['confirm']}", ""]
    out += [
        f"- `{c['step']}.{c['name']}` = {c['value']} — {_prov('assumed', lang)}: {c['reason']}"
        for c in sweep["toConfirm"]
    ] or [f"- {L['none']}"]
    out += ["", f"## 4. {L['replay']}", "", L["sweep_replay"], ""]
    return "\n".join(out)


def _csv_number(value: Any) -> Any:
    if isinstance(value, bool):
        return "PASS" if value else "FAIL"
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e15:
        return int(value)
    return value


def sweep_csv(sweep: dict[str, Any]) -> str:
    columns = ["kind", *sweep["columns"]]
    has_check = columns[-1] == "checks ok"
    if has_check:
        columns[-1] = "check " + " & ".join(c["check"] for c in sweep["checks"])
    rows: list[list[Any]] = [columns]
    for row in sweep["rows"]:
        rows.append(["point", *(_csv_number(v) for v in row)])
    first = sweep["rows"][0][-1] if sweep["rows"] and has_check else None
    for check in sweep["checks"]:
        for index, bound in enumerate(check.get("boundaries") or []):
            number = bound.split()[0]
            flip = (first if index % 2 == 0 else not first) if isinstance(first, bool) else None
            change = {True: "PASS→FAIL", False: "FAIL→PASS", None: "boundary"}[flip]
            pad = [""] * (len(columns) - 3)
            rows.append(["boundary", number, *pad, f"{change} {check['check']}"])
    return _csv_text(rows)


def sweep_render(sweep: dict[str, Any], fmt: str) -> str:
    if fmt == "csv":
        return sweep_csv(sweep)
    if fmt == "markdown":
        return sweep_markdown(sweep)
    raise ValueError(f"sweep format must be json, markdown or csv, not {fmt!r}")


# --- samples --------------------------------------------------------------------------------

_SAMPLE_HEADER = {"project": "Gantry line 2", "document": "CALC-Z-001", "revision": "A"}
_SAMPLE_HEADER |= {"date": "2026-12-28"}


def _sample_chain(reason: str) -> list[dict[str, Any]]:
    return [
        {
            "id": "screw",
            "formula_id": "ballscrew.load-torque.v2",
            "inputs": {
                "resistingForce": "300 N",
                "lead": "10 mm",
                "efficiency": f"0.9 (assumed: {reason})",
            },
        },
        {
            "id": "gear",
            "formula_id": "gearbox.kinematics.v1",
            "inputs": {
                "loadAngularSpeed": "300 rpm",
                "loadTorque": "=screw.loadTorque",
                "loadInertia": "0.0002 kg*m^2",
                "ratio": "5",
                "efficiency": "0.95",
            },
        },
        {
            "id": "current",
            "formula_id": "servo.current-from-torque.v1",
            "inputs": {"torque": "=gear.motorLoadTorque", "torqueConstant": "0.5 N*m/A"},
        },
    ]


_SAMPLE_SWEEP = {
    "id": "cs",
    "formula_id": "ballscrew.critical-speed-envelope.v2",
    "inputs": {
        "rootDiameter": "12 mm",
        "supportSpanA": "800 mm",
        "supportType": "fixed-supported",
        "supportCoefficient": "15.1 (assumed: catalog coefficient)",
    },
}


def samples() -> dict[str, str]:
    """The sample sheets under ``docs/templates`` (and the README's example sheet), keyed by
    their path below ``docs``; ``python -m mechcalc.docs`` writes them and a test keeps them
    current."""
    from . import report
    from . import sweep as sweeps

    out: dict[str, str] = {}
    for lang, folder, title, reason in (
        ("en", "templates", "Z-axis drive check", "typical ball screw"),
        ("ko", "templates/ko", "Z축 구동 검토", "일반적인 볼스크류 효율"),
    ):
        nodes = adapter.build_nodes(_sample_chain(reason))
        for fmt, ext in (("markdown", "md"), ("html", "html"), ("csv", "csv"), ("json", "json")):
            built = report.build(nodes, title, fmt=fmt, lang=lang, header=_SAMPLE_HEADER)
            out[f"{folder}/sheet.{ext}"] = built["text"]
        if lang == "en":
            out["examples/calculation-sheet.md"] = report.build(nodes, title, lang="en")["markdown"]
        sweep_nodes = adapter.build_nodes([_SAMPLE_SWEEP])
        check = [{"output": "cs.criticalSpeed", "at_most": None, "at_least": "3000 rpm"}]
        result = sweeps.run(
            sweep_nodes, "cs.supportSpanA", "400 mm", "1200 mm", points=9, checks=check
        )
        evaluated = engine.evaluate_chain(sweep_nodes)
        assumed = [
            {
                "step": item["nodeId"],
                "name": name,
                "value": adapter.input_text(value).rsplit(" [", 1)[0],
                "reason": value.get("assumption"),
            }
            for item in evaluated["results"]
            for name, value in (item["artifact"].get("inputs") or {}).items()
            if value.get("source") == "explicit_assumption"
        ]
        sweep_title = "Ball screw span limit" if lang == "en" else "볼스크류 경간 한계"
        model_ = sweep_model(result, "400 mm", "1200 mm", 9, "linear", assumed, sweep_title, lang)
        out[f"{folder}/sweep.md"] = sweep_markdown(model_)
        out[f"{folder}/sweep.csv"] = sweep_csv(model_)
    return out
