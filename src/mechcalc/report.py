"""Calculation sheets that anyone can recompute.

``build`` evaluates a chain and writes it up as a Markdown calculation sheet: each formula with
its LaTeX, the inputs and where each came from (given, assumed, formula default, earlier
step), the substituted expression, results, limitations and sources. The sheet ends with a
replay block: the exact engine inputs, the engine version, the graph id (a hash of the inputs)
and a fingerprint (a hash of the exact outputs). ``verify`` recomputes a replay block and says
whether the same engine still gives the same numbers.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

from . import adapter, engine
from .engine import ENGINE_NAME, ENGINE_VERSION, FORMULA_PACK_VERSION

REPLAY_SCHEMA = "mechcalc.replay.v1"
_evaluate = engine.evaluate_chain


def _cell(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _result_cell(out: Any) -> str | None:
    """A result for a table cell: verdicts one per line, everything else as ``readable``."""
    lines = adapter.validation_lines(out)
    if lines is not None:
        return "<br>".join(_cell(line) for line in lines) if lines else "no checks"
    text = adapter.readable(out)
    return None if text is None else _cell(text)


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
                numeric = isinstance(value, (int, float)) and not isinstance(value, bool)
                shown = adapter.fmt(value) if numeric else value
                lines.append(
                    f"  {step['label']}: {step.get('expression', '')} = {shown} {step.get('unit') or ''}".rstrip()
                )
        lines += ["```", ""]
    lines += ["| result | value |", "|---|---|"]
    for name, out in (artifact.get("outputs") or {}).items():
        text = _result_cell(out)
        if text is not None:
            lines.append(f"| **{name}** | {text} |")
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
    failed = [
        (item["nodeId"], line)
        for item in results
        for out in (item["artifact"].get("outputs") or {}).values()
        for line in adapter.validation_lines(out) or []
        if not line.startswith("PASS")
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
            text = _result_cell(out)
            if text is None:
                continue
            bold = "**" if item is last else ""
            lines.append(f"| {item['nodeId']} | {bold}{name}{bold} | {bold}{text}{bold} |")
    lines.append("")
    if assumed:
        lines += ["## Assumed values", "", "These were not given and should be confirmed:", ""]
        lines += [
            f"- `{node}.{name}` = {adapter.input_text(v).rsplit(' [', 1)[0]}: {v.get('assumption')}"
            for node, name, v in assumed
        ]
        lines.append("")
    if weakest or failed:
        lines += ["## Review notes", ""]
        lines += [f"- Step `{node}`: {_cell(line)}" for node, line in failed]
        lines += [
            f"- Step `{node}` uses a formula marked **{status}**." for node, status in weakest
        ]
        lines.append("")
    for index, item in enumerate(results, 1):
        lines += _section(index, item["nodeId"], item["artifact"])

    replay = {
        "schema": REPLAY_SCHEMA,
        "engine": engine.ENGINE,
        "graphId": graph_id,
        "fingerprint": fingerprint,
        "nodes": nodes,
        "formulaVersions": _formula_versions(nodes),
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


def _formula_versions(nodes: Any) -> dict[str, Any]:
    return {
        node["id"]: (engine.get_formula(node.get("formulaId")) or {}).get("version")
        for node in (nodes if isinstance(nodes, list) else [])
        if isinstance(node, dict) and isinstance(node.get("id"), str)
    }


def _graph_id(nodes: list[dict[str, Any]], recorded_engine: Any) -> str:
    """The graph id the recorded engine would give these nodes with today's formula versions
    (the same hash as ``engine.prepare_chain``)."""
    definitions = [
        {**node, "formulaVersion": (engine.get_formula(node["formulaId"]) or {}).get("version")}
        for node in nodes
    ]
    payload = {
        "schemaVersion": "mechcalc.chain.v1",
        "engine": recorded_engine,
        "nodes": definitions,
    }
    digest = hashlib.sha256(engine.stable_json(payload).encode()).hexdigest()
    return f"calcgraph_{digest[:32]}"


def _why_graph_differs(replay: dict[str, Any], current_graph: str) -> tuple[bool, str]:
    """``(inputs_same, note)`` for a replay whose graph id differs from today's."""
    nodes = replay.get("nodes")
    recorded = replay.get("engine")
    try:
        reproducible = _graph_id(nodes, engine.ENGINE) == current_graph
        same_with_recorded = reproducible and _graph_id(nodes, recorded) == replay.get("graphId")
    except (KeyError, TypeError):
        reproducible = same_with_recorded = False
    versions = replay.get("formulaVersions")
    changed_formulas = (
        sorted(k for k, v in _formula_versions(nodes).items() if versions.get(k) != v)
        if isinstance(versions, dict)
        else []
    )
    if recorded != engine.ENGINE and same_with_recorded:
        return True, (
            "The engine or formula pack changed since the sheet was made (recorded "
            f"{_engine_text(recorded)}, now {_engine_text(engine.ENGINE)}); the inputs are the same."
        )
    if changed_formulas:
        return True, (
            "The engine or formula pack changed since the sheet was made: the formula version "
            f"of step(s) {', '.join(changed_formulas)} differs; the inputs are the same."
        )
    if recorded != engine.ENGINE:
        return False, (
            "The engine or formula pack changed since the sheet was made (recorded "
            f"{_engine_text(recorded)}, now {_engine_text(engine.ENGINE)}), so the graph id cannot "
            "tell whether the inputs changed too."
        )
    return False, "The inputs were changed after the sheet was made (graph id differs)."


def _engine_text(value: Any) -> str:
    if isinstance(value, dict):
        return (
            f"{value.get('name')} {value.get('version')} / pack {value.get('formulaPackVersion')}"
        )
    return repr(value)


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
    same_graph = graph_id == replay.get("graphId")
    same_outputs = fingerprint == replay.get("fingerprint")
    same_inputs, note = (True, None) if same_graph else _why_graph_differs(replay, graph_id)
    verdict = {
        "status": "ok",
        "match": same_graph and same_outputs,
        "inputsMatch": same_inputs,
        "outputsMatch": same_outputs,
        "engineMatch": replay.get("engine") == engine.ENGINE,
        "engine": {"recorded": replay.get("engine"), "current": engine.ENGINE},
        "fingerprint": fingerprint,
    }
    if note:
        verdict["note"] = note
    elif not same_outputs:
        verdict["note"] = (
            "Same inputs, different outputs: the engine or formula pack changed since the sheet "
            "was made, or the recorded fingerprint was edited."
        )
    verdict["results"] = {
        item["nodeId"]: {
            name: text
            for name, out in (item["artifact"].get("outputs") or {}).items()
            if (
                text := adapter.validation_lines(out)
                if adapter.validation_lines(out) is not None
                else adapter.readable(out)
            )
            is not None
        }
        for item in result["results"]
    }
    return verdict
