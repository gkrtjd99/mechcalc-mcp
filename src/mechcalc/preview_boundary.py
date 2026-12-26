"""Stateless deterministic snapshot recomputation (port of ``engine/preview-boundary.mjs``).

Ownership and authentication are enforced by the Python service. The stored baseline is
matched structurally, with numbers compared within a 1e-12 relative bound so that snapshots
stored by the retired JavaScript engine (last-bit libm differences) still preview.
"""

from __future__ import annotations

import copy
import hashlib
import math
from typing import Any

from . import _js
from .calculation_boundary import (
    UNDEFINED,
    describe_calculation_controls,
    describe_graph_controls,
    evaluate_calculation_graph,
    evaluate_calculation_snapshot,
    get,
    prepare_calculation_graph,
    scalar_calculation_value,
    sorted_graph_keys,
    stable_json,
    stored_calculation_graph_schema,
    strict_equal,
    utf16_len,
)
from .kernel.index import ENGINE_NAME, ENGINE_VERSION, FORMULA_PACK_VERSION, get_formula
from .pack_formulas import PACK_FORMULAS
from .validation import request_schema, stored_input_schema

__all__ = ["compare_node_outputs", "has_finite_calculation_data", "preview_calculation"]

MAX_SNAPSHOT_BYTES = 128 * 1024
MAX_INPUTS = 100
_FORBIDDEN_KEYS = frozenset(("__proto__", "constructor", "prototype"))
MESSAGES = {
    "invalid_request": "The preview request is invalid.",
    "invalid_snapshot": "A complete original calculation snapshot is required.",
    "interaction_disabled": "This stored calculation does not enable numeric previews.",
    "engine_mismatch": "The stored calculation engine or formula pack does not match this service.",
    "formula_mismatch": "The stored formula metadata does not match the registered formula.",
    "formula_unavailable": "Only registered formulas with complete contracts can be previewed.",
    "invalid_overrides": "Only existing scalar numeric inputs may be changed using their original units.",
    "calculation_rejected": "The formula rejected these input values or units.",
    "invalid_result": "The preview produced an invalid or non-finite result.",
    "preview_too_large": "The calculation preview exceeds the size limit.",
}


# Stored baselines may come from the retired JavaScript engine, whose transcendental functions
# can differ from the host libm in the last bits. Numbers match within this relative bound;
# everything else (keys, types, strings, booleans, array lengths) must match exactly.
_BASELINE_RELATIVE_TOLERANCE = 1e-12


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _same_baseline(computed: Any, stored: Any) -> bool:
    if isinstance(computed, dict) and isinstance(stored, dict):
        return computed.keys() == stored.keys() and all(
            _same_baseline(computed[key], stored[key]) for key in computed
        )
    if isinstance(computed, (list, tuple)) and isinstance(stored, (list, tuple)):
        return len(computed) == len(stored) and all(
            _same_baseline(a, b) for a, b in zip(computed, stored, strict=True)
        )
    if _is_number(computed) and _is_number(stored):
        if computed == stored:
            return True
        return (
            math.isfinite(computed)
            and math.isfinite(stored)
            and math.isclose(computed, stored, rel_tol=_BASELINE_RELATIVE_TOLERANCE, abs_tol=0.0)
        )
    return stable_json(computed) == stable_json(stored)


def _fail(code: str) -> dict[str, Any]:
    return {"status": "error", "code": code, "message": MESSAGES[code]}


def _bounded_json(value: Any, limit: int) -> bool:
    try:
        return len(_js.json_stringify(value).encode("utf-8")) <= limit
    except Exception:  # noqa: BLE001
        return False


def _finite_tree(
    value: Any, seen: set[int] | None = None, depth: int = 0, budget: list[int] | None = None
) -> bool:
    """Also bounds traversal so cyclic or deeply nested engine output cannot escape."""
    if seen is None:
        seen = set()
    if budget is None:
        budget = [10000]
    budget[0] -= 1
    if budget[0] < 0 or depth > 32:
        return False
    if _js.is_number(value):
        return _js.is_finite(value)
    if value is None or isinstance(value, (str, bool)):
        return True
    if not isinstance(value, (dict, list)) or id(value) in seen:
        return False
    seen.add(id(value))
    items = value.values() if isinstance(value, dict) else value
    valid = all(_finite_tree(item, seen, depth + 1, budget) for item in items)
    seen.discard(id(value))
    return valid


def has_finite_calculation_data(value: Any) -> bool:
    return _finite_tree(value)


def _utf16_sorted(keys: Any) -> list[str]:
    # Array.prototype.sort() without a comparator orders by UTF-16 code units.
    return sorted(keys, key=lambda key: key.encode("utf-16-be", "surrogatepass"))


def compare_node_outputs(
    node_id: Any, before: dict[str, Any], after: dict[str, Any]
) -> list[dict[str, Any]] | None:
    formula = get_formula(before.get("formulaId"))
    formula_outputs = get(formula, "outputs")
    formula_outputs = {} if formula_outputs is None else formula_outputs
    before_outputs = before["outputs"]
    after_outputs = after["outputs"]
    names = list(
        dict.fromkeys(
            [
                *_js.object_keys(formula_outputs),
                *_utf16_sorted(before_outputs),
                *_utf16_sorted(after_outputs),
            ]
        )
    )
    rows: list[dict[str, Any]] = []
    for output in names:
        if output not in before_outputs and output not in after_outputs:
            continue
        a = before_outputs.get(output)
        b = after_outputs.get(output)
        output_type = get(get(formula_outputs, output), "type")
        row: dict[str, Any] = {"nodeId": node_id, "formulaId": before.get("formulaId")}
        if "formulaTitle" in before:
            row["title"] = before["formulaTitle"]
        row.update(
            {
                "output": output,
                "type": "unsupported",
                "unit": None,
                "before": a,
                "after": b,
                "delta": None,
                "percentChange": None,
                "changed": stable_json(a) != stable_json(b),
            }
        )
        if output_type == "quantity":
            if (
                not _js.truthy(a)
                or not _js.truthy(b)
                or not _js.is_number(get(a, "value"))
                or not _js.is_number(get(b, "value"))
                or not isinstance(get(a, "unit"), str)
                or not strict_equal(a["unit"], get(b, "unit"))
                or not strict_equal(get(a, "kind"), get(b, "kind"))
            ):
                return None
            row["type"] = "quantity"
            row["unit"] = a["unit"]
            row["before"] = a["value"]
            row["after"] = b["value"]
            row["delta"] = float(b["value"]) - float(a["value"])
            row["percentChange"] = (
                None if a["value"] == 0 else _js.div(row["delta"], abs(float(a["value"]))) * 100
            )
            row["changed"] = not (a["value"] == b["value"])
        elif isinstance(output_type, str) and output_type in ("number", "boolean", "text"):
            av = scalar_calculation_value(a, output_type)
            bv = scalar_calculation_value(b, output_type)
            if av is None or bv is None:
                return None
            row["type"] = output_type
            row["before"] = av
            row["after"] = bv
            row["changed"] = not strict_equal(av, bv)
            if output_type == "number":
                au = a.get("unit") if isinstance(a, dict) and a.get("type") == "number" else None
                bu = b.get("unit") if isinstance(b, dict) and b.get("type") == "number" else None
                if (au is not None and (not isinstance(au, str) or utf16_len(au) > 64)) or not (
                    strict_equal(au, bu)
                ):
                    return None
                row["unit"] = au
                row["delta"] = float(bv) - float(av)
                row["percentChange"] = (
                    None if av == 0 else _js.div(row["delta"], abs(float(av))) * 100
                )
        rows.append(row)
    return rows if _finite_tree(rows) else None


def _annotate_override(entry: Any, original: dict[str, Any]) -> dict[str, Any]:
    annotated = dict(entry) if isinstance(entry, dict) else {}
    annotated["source"] = "user_override"
    annotated["sourceId"] = None
    annotated["assumption"] = None
    annotated["originalInput"] = copy.deepcopy(original)
    override: dict[str, Any] = {"source": "user_override"}
    if "value" in original:
        override["originalValue"] = original["value"]
    annotated["userOverride"] = override
    return annotated


def _binds_parameter(node: dict[str, Any], name: str) -> bool:
    return any(
        "fromParameter" in binding and strict_equal(binding["fromParameter"], name)
        for binding in node["inputs"].values()
    )


def _preview_graph(
    snapshot: dict[str, Any], overrides: dict[str, Any], recalculation: dict[str, Any] | None
) -> dict[str, Any]:
    parsed = stored_calculation_graph_schema.safe_parse(snapshot.get("graph"))
    if not parsed["success"]:
        return _fail("invalid_snapshot")
    graph = parsed["data"]
    nodes = [
        {key: value for key, value in node.items() if key != "formulaVersion"}
        for node in graph["nodes"]
    ]
    parameters = graph.get("parameters")
    parameters = {} if parameters is None else parameters
    prepared = prepare_calculation_graph(nodes, parameters)
    if prepared["status"] != "ok":
        return _fail("invalid_snapshot")
    if recalculation:
        original_parameters = graph.get("parameters")
        original_hash = hashlib.sha256(
            stable_json(
                {
                    "schemaVersion": graph["schemaVersion"],
                    "engine": recalculation["originalEngine"],
                    "nodes": graph["nodes"],
                    "parameters": {} if original_parameters is None else original_parameters,
                }
            ).encode("utf-8", "surrogatepass")
        ).hexdigest()
        original_pack = recalculation["originalEngine"]["formulaPackVersion"]
        allowed = PACK_FORMULAS.get(original_pack) if isinstance(original_pack, str) else None
        if f"calcgraph_{original_hash[:32]}" != graph["graphId"] or (
            allowed is not None and any(node["formulaId"] not in allowed for node in graph["nodes"])
        ):
            return _fail("invalid_snapshot")
        recalculation["originalGraphId"] = graph["graphId"]
        recalculation["baselineScope"] = "selected_node"
    elif prepared["graphId"] != graph["graphId"]:
        return _fail("invalid_snapshot")
    for node in graph["nodes"]:
        version = get(prepared["formulas"][node["id"]], "version")
        if not strict_equal(node["formulaVersion"], version):
            return _fail("formula_mismatch")
    selected = next(
        (node for node in graph["nodes"] if node["id"] == graph["selectedNodeId"]), None
    )
    if (
        selected is None
        or not strict_equal(selected["formulaId"], snapshot.get("formulaId"))
        or not strict_equal(selected["formulaVersion"], snapshot.get("formulaVersion"))
    ):
        return _fail("formula_mismatch")
    controls = describe_graph_controls(nodes, parameters)
    if not controls or len(controls) > 100:
        return _fail("invalid_snapshot")
    by_control = {control["key"]: control for control in controls}
    if any(key not in by_control for key in overrides):
        return _fail("invalid_overrides")
    baseline = evaluate_calculation_graph(nodes, parameters)
    if baseline["status"] != "ok":
        return _fail("calculation_rejected")
    if any(
        not _finite_tree(node["artifact"]["outputs"])
        or not _finite_tree(node["artifact"]["calculation"])
        for node in baseline["results"]
    ):
        return _fail("invalid_result")
    baseline_by_id = {node["nodeId"]: node["artifact"] for node in baseline["results"]}
    if not _same_baseline(
        baseline_by_id[graph["selectedNodeId"]]["outputs"], snapshot.get("outputs")
    ):
        return _fail("invalid_snapshot")
    # Some historical snapshots may include all node outputs. If present, they must be
    # complete and match; otherwise only the selected output is known.
    if recalculation and "graphResults" in snapshot:
        graph_results = snapshot["graphResults"]
        if not isinstance(graph_results, list) or len(graph_results) != len(baseline["results"]):
            return _fail("invalid_snapshot")
        seen: set[str] = set()
        for result in graph_results:
            result_node_id = get(result, "nodeId")
            node = baseline_by_id.get(result_node_id) if isinstance(result_node_id, str) else None
            if (
                node is None
                or result_node_id in seen
                or not strict_equal(result.get("formulaId"), node["formulaId"])
                or not _same_baseline(node["outputs"], result.get("outputs"))
            ):
                return _fail("invalid_snapshot")
            seen.add(result_node_id)
    current_graph_id = prepared["graphId"] if recalculation else graph["graphId"]
    changed_nodes = copy.deepcopy(nodes)
    changed_parameters = copy.deepcopy(parameters)
    changed_by_id = {node["id"]: node for node in changed_nodes}
    affected: set[str] = set()
    applied_overrides = []
    for key in sorted_graph_keys(overrides):
        control = by_control[key]
        if control["nodeId"] is None:
            changed_parameters[control["inputKey"]]["value"] = overrides[key]
            for node in nodes:
                if _binds_parameter(node, control["inputKey"]):
                    affected.add(node["id"])
        else:
            changed_by_id[control["nodeId"]]["inputs"][control["inputKey"]]["value"] = overrides[
                key
            ]
            affected.add(control["nodeId"])
        applied_overrides.append(
            {
                "key": key,
                "nodeId": control["nodeId"],
                "inputKey": control["inputKey"],
                "value": overrides[key],
                "unit": control["unit"],
                "originalValue": control["value"],
            }
        )
    for _ in range(len(nodes)):
        for edge in prepared["edges"]:
            if edge["fromNode"] in affected:
                affected.add(edge["toNode"])
    after = evaluate_calculation_graph(changed_nodes, changed_parameters)
    if after["status"] != "ok":
        return _fail("calculation_rejected")
    after_by_id = {node["nodeId"]: node["artifact"] for node in after["results"]}
    comparisons: list[dict[str, Any]] = []
    for node in after["results"]:
        artifact = node["artifact"]
        if not _finite_tree(artifact["outputs"]) or not _finite_tree(artifact["calculation"]):
            return _fail("invalid_result")
        rows = compare_node_outputs(node["nodeId"], baseline_by_id[node["nodeId"]], artifact)
        if rows is None:
            return _fail("invalid_result")
        comparisons.extend(rows)
        definition = next(item for item in nodes if item["id"] == node["nodeId"])
        for input_key, binding in definition["inputs"].items():
            if "fromNode" in binding:
                reference = dict(artifact["inputs"].get(input_key) or {})
                reference["source"] = "derived_result"
                reference["sourceId"] = None
                reference["graphReference"] = {
                    "graphId": current_graph_id,
                    "fromNode": binding["fromNode"],
                    "output": binding["output"],
                }
                artifact["inputs"][input_key] = reference
    for change in applied_overrides:
        if change["nodeId"] is None:
            targets = [node for node in nodes if _binds_parameter(node, change["inputKey"])]
        else:
            targets = [node for node in nodes if node["id"] == change["nodeId"]]
        for node in targets:
            if change["nodeId"] is None:
                keys = [
                    key
                    for key, binding in node["inputs"].items()
                    if "fromParameter" in binding
                    and strict_equal(binding["fromParameter"], change["inputKey"])
                ]
            else:
                keys = [change["inputKey"]]
            for key in keys:
                after_by_id[node["id"]]["inputs"][key] = _annotate_override(
                    after_by_id[node["id"]]["inputs"].get(key),
                    baseline_by_id[node["id"]]["inputs"].get(key),
                )
    result = after_by_id[graph["selectedNodeId"]]
    result["graph"] = {**copy.deepcopy(graph), "graphId": current_graph_id}
    result["interaction"] = {
        "enabled": True,
        "scope": "calculation_graph",
        "controls": [
            {
                **control,
                "value": overrides[control["key"]]
                if control["key"] in overrides
                else control["value"],
            }
            for control in controls
        ],
    }
    recomputed_node_ids = [node["nodeId"] for node in after["results"]]
    graph_results_out = []
    for node in after["results"]:
        item: dict[str, Any] = {
            "nodeId": node["nodeId"],
            "formulaId": node["artifact"]["formulaId"],
        }
        if "formulaTitle" in node["artifact"]:
            item["title"] = node["artifact"]["formulaTitle"]
        item["outputs"] = node["artifact"]["outputs"]
        graph_results_out.append(item)
    result["graphResults"] = graph_results_out
    preview: dict[str, Any] = {
        "kind": "user_override",
        "scope": "calculation_graph",
        "graphId": current_graph_id,
        "selectedNodeId": graph["selectedNodeId"],
        "overrideKeys": sorted_graph_keys(overrides),
        "appliedOverrides": applied_overrides,
        "affectedNodeIds": [node_id for node_id in recomputed_node_ids if node_id in affected],
        "recomputedNodeIds": recomputed_node_ids,
        "comparisons": comparisons,
    }
    if recalculation:
        preview["recalculation"] = recalculation
    result["preview"] = preview
    if not _finite_tree(result["graphResults"]) or not _finite_tree(comparisons):
        return _fail("invalid_result")
    if not _bounded_json(result, MAX_SNAPSHOT_BYTES):
        return _fail("preview_too_large")
    return {"status": "ok", "snapshot": result}


_PREVIOUS_ENGINE_VERSIONS = ("1.0.0", "1.0.1", "1.0.2", "1.0.3")


def _is_str(value: Any, *candidates: str) -> bool:
    return isinstance(value, str) and value in candidates


def preview_calculation(body: Any) -> dict[str, Any]:
    """Stateless calculation only. The authenticated backend supplies its owned snapshot."""
    parsed = request_schema.safe_parse(body)
    if not parsed["success"]:
        return _fail("invalid_request")
    snapshot = parsed["data"]["snapshot"]
    overrides = parsed["data"]["overrides"]
    if not _bounded_json(snapshot, MAX_SNAPSHOT_BYTES):
        return _fail("preview_too_large")
    if "preview" in snapshot:
        return _fail("invalid_snapshot")
    interaction = snapshot.get("interaction")
    if not _js.truthy(interaction) or get(interaction, "enabled") is not True:
        return _fail("interaction_disabled")
    if not _is_str(interaction.get("scope"), "single_formula", "calculation_graph"):
        return _fail("invalid_snapshot")
    engine = snapshot.get("engine")
    if not _js.truthy(engine) or not _is_str(get(engine, "name"), ENGINE_NAME):
        return _fail("engine_mismatch")
    version = engine.get("version")
    pack = engine.get("formulaPackVersion")
    # Historical snapshots migrate only for local pack IDs after the current engine
    # reproduces their stored baseline; this is not historical replay.
    previous_engine = _is_str(version, *_PREVIOUS_ENGINE_VERSIONS) and ENGINE_VERSION == "1.0.4"
    if not _is_str(version, ENGINE_VERSION) and not previous_engine:
        return _fail("engine_mismatch")
    previous_pack = FORMULA_PACK_VERSION == "fa-core-1.8.0" and (
        (_is_str(version, "1.0.0") and _is_str(pack, "fa-core-1.4.0"))
        or (_is_str(version, "1.0.0", "1.0.1") and _is_str(pack, "fa-core-1.5.0"))
        or (_is_str(version, "1.0.2") and _is_str(pack, "fa-core-1.6.0"))
        or (_is_str(version, "1.0.3") and _is_str(pack, "fa-core-1.7.0"))
    )
    if previous_engine and _is_str(pack, FORMULA_PACK_VERSION):
        return _fail("engine_mismatch")
    if not _is_str(pack, FORMULA_PACK_VERSION) and not previous_pack:
        return _fail("engine_mismatch")
    formula_id = snapshot.get("formulaId")
    if (
        not isinstance(formula_id, str)
        or utf16_len(formula_id) > 200
        or "formulaVersion" not in snapshot
    ):
        return _fail("invalid_snapshot")
    if previous_pack and formula_id not in PACK_FORMULAS[pack]:
        return _fail("formula_unavailable")
    recalculation = (
        {
            "mode": "current_engine",
            "originalEngine": {"name": ENGINE_NAME, "version": version, "formulaPackVersion": pack},
            "originalGraphId": None,
            "baselineMatched": True,
            "baselineScope": "single_formula",
        }
        if previous_pack or previous_engine
        else None
    )
    try:
        formula = get_formula(formula_id)
    except Exception:  # noqa: BLE001
        return _fail("formula_unavailable")
    if get(get(formula, "contract"), "status") != "complete":
        return _fail("formula_unavailable")
    if not strict_equal(snapshot["formulaVersion"], get(formula, "version")):
        return _fail("formula_mismatch")
    if interaction["scope"] == "calculation_graph":
        return _preview_graph(snapshot, overrides, recalculation)
    raw_inputs = snapshot.get("inputs")
    if not isinstance(raw_inputs, dict) or len(raw_inputs) > MAX_INPUTS:
        return _fail("invalid_snapshot")
    formula_inputs = get(formula, "inputs")
    formula_inputs = {} if formula_inputs is None else formula_inputs
    inputs: dict[str, Any] = {}
    for key in _js.object_keys(raw_inputs):
        if key in _FORBIDDEN_KEYS or key not in formula_inputs:
            return _fail("invalid_snapshot")
        original = stored_input_schema.safe_parse(raw_inputs[key])
        if not original["success"]:
            return _fail("invalid_snapshot")
        value = original["data"]
        if not _finite_tree(value["value"]):
            return _fail("invalid_snapshot")
        entry: dict[str, Any] = {"value": copy.deepcopy(value["value"]), "source": value["source"]}
        for name in ("unit", "sourceId", "assumption"):
            if isinstance(value.get(name), str):
                entry[name] = value[name]
        inputs[key] = entry
    # Never trust stored/client-authored controls to widen the current engine's editable fields.
    controls = describe_calculation_controls(formula, inputs)
    allowed = {control["key"] for control in controls}
    if any(key not in allowed for key in overrides):
        return _fail("invalid_overrides")
    baseline = evaluate_calculation_snapshot(formula_id, inputs)
    if baseline["status"] != "ok":
        return _fail("calculation_rejected")
    if not _same_baseline(baseline["artifact"]["outputs"], snapshot.get("outputs")):
        return _fail("invalid_snapshot")
    originals = {key: inputs[key]["value"] for key in _js.object_keys(overrides)}
    for key in _js.object_keys(overrides):
        inputs[key] = {**inputs[key], "value": overrides[key]}
    graph_node_id = interaction.get("graphNodeId")
    evaluated = evaluate_calculation_snapshot(
        formula_id,
        inputs,
        True,
        graph_node_id
        if isinstance(graph_node_id, str) and utf16_len(graph_node_id) <= 64
        else UNDEFINED,
    )
    if evaluated["status"] != "ok":
        return _fail("calculation_rejected")
    result = evaluated["artifact"]
    if not _finite_tree(result["outputs"]) or not _finite_tree(result["calculation"]):
        return _fail("invalid_result")
    for key, original_value in originals.items():
        result["inputs"][key] = _annotate_override(
            result["inputs"].get(key),
            {**(baseline["artifact"]["inputs"].get(key) or {}), "value": original_value},
        )
    comparisons = compare_node_outputs("single", baseline["artifact"], result)
    if comparisons is None:
        return _fail("invalid_result")
    override_keys = sorted_graph_keys(overrides)
    preview: dict[str, Any] = {
        "kind": "user_override",
        "scope": "single_formula",
        "overrideKeys": override_keys,
        "appliedOverrides": [
            {
                "key": key,
                "nodeId": "single",
                "inputKey": key,
                "value": overrides[key],
                "unit": inputs[key]["unit"] if isinstance(inputs[key].get("unit"), str) else None,
                "originalValue": originals[key],
            }
            for key in override_keys
        ],
        "affectedNodeIds": ["single"],
        "recomputedNodeIds": ["single"],
        "comparisons": comparisons,
    }
    if recalculation:
        preview["recalculation"] = recalculation
    result["preview"] = preview
    if not _bounded_json(result, MAX_SNAPSHOT_BYTES):
        return _fail("preview_too_large")
    return {"status": "ok", "snapshot": result}
