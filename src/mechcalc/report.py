"""Calculation sheets that anyone can recompute.

``build`` evaluates a chain and writes it up as a calculation sheet (Markdown, HTML, CSV or
JSON, in English or Korean; the layout is in ``sheet.py`` and ``docs/templates``): each formula
with its LaTeX, the inputs and where each came from (given, assumed, standard, formula default,
earlier step), the substituted expression, results, limitations and sources. The sheet ends with a
replay block: the exact engine inputs, the engine version, the graph id (a hash of the inputs)
and a fingerprint (a hash of the exact outputs). ``verify`` recomputes a replay block and says
whether the same engine still gives the same numbers.
"""

from __future__ import annotations

import hashlib
from typing import Any

from . import adapter, engine, sheet

REPLAY_SCHEMA = "mechcalc.replay.v1"
_evaluate = engine.evaluate_chain


def build(
    nodes: list[dict[str, Any]],
    title: str | None = None,
    *,
    fmt: str = "markdown",
    lang: str = "en",
    header: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Evaluate ``nodes`` and write the sheet in ``fmt`` (markdown, html, csv or json) and
    ``lang`` (en or ko). The result carries ``text`` in that format, ``markdown`` (the English
    or Korean Markdown sheet), the sheet ``model`` and the ``replay`` block."""
    if fmt not in sheet.FORMATS:
        return {
            "status": "error",
            "code": "invalid_input",
            "message": f"format must be one of {', '.join(sheet.FORMATS)}.",
        }
    if lang not in sheet.LABELS:
        return {"status": "error", "code": "invalid_input", "message": "language must be en or ko."}
    result = _evaluate(nodes)
    if result.get("status") != "ok":
        return adapter.error(result)
    replay = {
        "schema": REPLAY_SCHEMA,
        "engine": engine.ENGINE,
        "graphId": result["graphId"],
        "fingerprint": adapter.fingerprint(result["results"]),
        "nodes": nodes,
        "formulaVersions": _formula_versions(nodes),
    }
    model = sheet.model(nodes, result, replay, title, header, lang)
    markdown = sheet.to_markdown(model)
    text = markdown if fmt == "markdown" else sheet.render(model, fmt)
    return {"status": "ok", "text": text, "markdown": markdown, "model": model, "replay": replay}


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
