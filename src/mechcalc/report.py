"""Calculation sheets that anyone can recompute.

``build`` evaluates a chain and writes it up as a Markdown calculation sheet: each formula with
its LaTeX, the inputs and where each came from (given, assumed, formula default, earlier
step), the substituted expression, results, limitations and sources. The sheet ends with a
replay block: the exact engine inputs, the engine version, the graph id (a hash of the inputs)
and a fingerprint (a hash of the exact outputs). ``verify`` recomputes a replay block and says
whether the same engine still gives the same numbers.
"""

from __future__ import annotations

import json
from typing import Any

from . import adapter, engine
from .engine import ENGINE, ENGINE_NAME, ENGINE_VERSION, FORMULA_PACK_VERSION

REPLAY_SCHEMA = "mechcalc.replay.v1"
_evaluate = engine.evaluate_chain


def _cell(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _section(index: int, node_id: str, artifact: dict[str, Any]) -> list[str]:
    verification = artifact.get("verification") or {}
    title = artifact.get("formulaTitleEn") or artifact.get("formulaTitle")
    lines = [
        f"## {index}. {title}",
        "",
        f"Step `{node_id}` · formula `{artifact.get('formulaId')}` · verification "
        f"**{verification.get('status')}** ({verification.get('level')})",
        "",
    ]
    if artifact.get("formulaLatex"):
        lines += ["$$", artifact["formulaLatex"], "$$", ""]
    lines += ["| input | value | source |", "|---|---|---|"]
    for name, item in (artifact.get("inputs") or {}).items():
        value = adapter.input_text(item).rsplit(" [", 1)[0]
        lines.append(f"| {name} | {_cell(value)} | {_cell(adapter.input_note(item))} |")
    lines.append("")
    calculation = artifact.get("calculation") or {}
    if calculation.get("numericExpression"):
        lines += ["```text", calculation["numericExpression"]]
        for step in calculation.get("steps") or []:
            if isinstance(step, dict) and step.get("label"):
                value = step.get("value")
                shown = adapter.fmt(value) if isinstance(value, (int, float)) else value
                lines.append(
                    f"  {step['label']}: {step.get('expression', '')} = {shown} {step.get('unit') or ''}".rstrip()
                )
        lines += ["```", ""]
    lines += ["| result | value |", "|---|---|"]
    for name, out in (artifact.get("outputs") or {}).items():
        text = adapter.readable(out)
        if text is not None:
            lines.append(f"| **{name}** | {_cell(text)} |")
    lines.append("")
    for heading, items in (
        ("Assumptions", artifact.get("assumptions")),
        ("Applicability", verification.get("applicability")),
        ("Limitations", artifact.get("limitations")),
        (
            "Sources",
            [
                f"{s.get('sourceId')}: {s.get('locator')}"
                for s in verification.get("sourceLocators") or []
            ],
        ),
    ):
        if items:
            lines += [f"**{heading}**", ""] + [f"- {item}" for item in items] + [""]
    return lines


def build(nodes: list[dict[str, Any]], title: str | None = None) -> dict[str, Any]:
    result = _evaluate(nodes)
    if result.get("status") != "ok":
        return adapter.error(result)
    results = result["results"]
    graph_id = result["graphId"]
    fingerprint = adapter.fingerprint(results)

    assumed = [
        (item["nodeId"], name, value)
        for item in results
        for name, value in (item["artifact"].get("inputs") or {}).items()
        if value.get("source") == "explicit_assumption"
    ]
    weakest = [
        (item["nodeId"], (item["artifact"].get("verification") or {}).get("status"))
        for item in results
        if (item["artifact"].get("verification") or {}).get("status")
        in ("review_required", "estimate_only")
    ]

    lines = [
        f"# {title or 'Calculation sheet'}",
        "",
        f"Engine `{ENGINE_NAME} {ENGINE_VERSION}` · formula pack `{FORMULA_PACK_VERSION}` · "
        f"graph `{graph_id}` · fingerprint `{fingerprint[:19]}…`",
        "",
        "## Results",
        "",
        "| step | result | value |",
        "|---|---|---|",
    ]
    last = results[-1]
    for item in results:
        for name, out in (item["artifact"].get("outputs") or {}).items():
            text = adapter.readable(out)
            if text is None:
                continue
            bold = "**" if item is last else ""
            lines.append(f"| {item['nodeId']} | {bold}{name}{bold} | {bold}{_cell(text)}{bold} |")
    lines.append("")
    if assumed:
        lines += ["## Assumed values", "", "These were not given and should be confirmed:", ""]
        lines += [
            f"- `{node}.{name}` = {adapter.input_text(v).rsplit(' [', 1)[0]}: {v.get('assumption')}"
            for node, name, v in assumed
        ]
        lines.append("")
    if weakest:
        lines += ["## Review notes", ""]
        lines += [
            f"- Step `{node}` uses a formula marked **{status}**." for node, status in weakest
        ]
        lines.append("")
    for index, item in enumerate(results, 1):
        lines += _section(index, item["nodeId"], item["artifact"])

    replay = {
        "schema": REPLAY_SCHEMA,
        "engine": ENGINE,
        "graphId": graph_id,
        "fingerprint": fingerprint,
        "nodes": nodes,
    }
    lines += [
        "## Reproduce",
        "",
        "Recompute this sheet with the `verify_calculation` tool, or with "
        "`mechcalc.report.verify(replay)`. The same engine gives the same fingerprint.",
        "",
        "```json",
        json.dumps(replay, ensure_ascii=False, indent=1),
        "```",
        "",
    ]
    return {"status": "ok", "markdown": "\n".join(lines), "replay": replay}


def verify(replay: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(replay, dict) or replay.get("schema") != REPLAY_SCHEMA:
        return {
            "status": "error",
            "code": "invalid_input",
            "message": f"Not a {REPLAY_SCHEMA} block.",
        }
    result = _evaluate(replay.get("nodes"))
    if result.get("status") != "ok":
        return adapter.error(result)
    graph_id = result["graphId"]
    fingerprint = adapter.fingerprint(result["results"])
    same_inputs = graph_id == replay.get("graphId")
    same_outputs = fingerprint == replay.get("fingerprint")
    verdict = {
        "status": "ok",
        "match": same_inputs and same_outputs,
        "inputsMatch": same_inputs,
        "outputsMatch": same_outputs,
        "engine": {"recorded": replay.get("engine"), "current": ENGINE},
        "fingerprint": fingerprint,
    }
    if not same_inputs:
        verdict["note"] = "The inputs were changed after the sheet was made (graph id differs)."
    elif not same_outputs:
        verdict["note"] = (
            "Same inputs, different outputs: the engine or formula pack changed since the sheet "
            "was made, or the recorded fingerprint was edited."
        )
    verdict["results"] = {
        item["nodeId"]: {
            name: text
            for name, out in (item["artifact"].get("outputs") or {}).items()
            if (text := adapter.readable(out)) is not None
        }
        for item in result["results"]
    }
    return verdict
