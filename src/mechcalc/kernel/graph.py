"""Port of ``engine/calculation-engine/src/graph.js``: the safe public graph facade.

The facade bounds and snapshots every caller value before delegating to the compiler and the
legacy evaluator, and replaces caller-controlled diagnostics with generic package messages.
The JavaScript original also captures intrinsics and inspects descriptors, prototypes and
Proxies; with plain JSON-decoded Python values those checks reduce to type checks on
``dict``/``list``/primitives, which are kept with the same limits and messages.
"""

from __future__ import annotations

from typing import Any

from .. import _js
from .core.graph_compiler import (
    GRAPH_BOUNDARY_LIMITS,
    GRAPH_COMPILED_PLAN_SCHEMA_VERSION,
    GRAPH_COMPILER_VERSION,
    compile_detached_template,
    diagnostic_messages,
    encode_input_state_key,
    snapshot_caller_value,
)
from .core.graph_compiler import compile_template as _compile_graph_template
from .core.graph_engine import evaluate_compiled_graph as _legacy_evaluate_compiled_graph

__all__ = [
    "GRAPH_BOUNDARY_LIMITS",
    "GRAPH_COMPILED_PLAN_SCHEMA_VERSION",
    "GRAPH_COMPILER_VERSION",
    "compile_template",
    "create_default_input_state",
    "evaluate_graph",
    "input_state_key",
    "read_node_output",
    "topological_order",
    "validate_template",
]

GRAPH_BOUNDARY_ERROR = "graph input rejected by the package-owned boundary."
GRAPH_LIMIT_ERROR = "graph input exceeds package-owned boundary limits."
GRAPH_INVALID_ERROR = "calculation graph is invalid at the package boundary."
GRAPH_EVALUATION_ERROR = "calculation graph evaluation failed at the package boundary."
GRAPH_NODE_ERROR = "calculation graph node evaluation failed at the package boundary."

_PRIMITIVES = (bool, int, float, str)


def _utf16_len(text: str) -> int:
    if text.isascii():
        return len(text)
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def _utf16_slice(text: str, limit: int) -> str:
    if _utf16_len(text) <= limit:
        return text
    return text.encode("utf-16-le", "surrogatepass")[: limit * 2].decode("utf-16-le", "surrogatepass")


def _is_canonical_index(key: Any) -> bool:
    return (
        isinstance(key, str)
        and key.isascii()
        and key.isdigit()
        and (key == "0" or key[0] != "0")
        and int(key) < 4_294_967_295
    )


def _cap_errors(errors: Any, fallback: str = GRAPH_INVALID_ERROR) -> list[str]:
    if not isinstance(errors, list) or not errors:
        return []
    # Root diagnostics can contain caller-controlled IDs, keys or exception text. A package
    # facade exposes only bounded generic diagnostics.
    return [fallback] * min(len(errors), GRAPH_BOUNDARY_LIMITS["maxErrors"])


def _own_enumerable(source: Any, key: Any) -> Any:
    """``getOwnDataProperty``: an own enumerable data property, else ``None`` (undefined)."""
    if isinstance(source, dict):
        return source.get(key)
    if isinstance(source, list):
        if _is_canonical_index(key) and int(key) < len(source):
            return source[int(key)]
        return None
    if source is None or isinstance(source, _PRIMITIVES):
        return None
    try:
        return vars(source).get(key)
    except TypeError:
        return None


# ---------------------------------------------------------------------------
# Tracer isolation
# ---------------------------------------------------------------------------


def _capture_tracer_method(tracer: Any, key: str) -> Any:
    if isinstance(tracer, dict):
        method = tracer.get(key)
    elif isinstance(tracer, list) or tracer is None or isinstance(tracer, _PRIMITIVES):
        return None
    else:
        method = getattr(tracer, key, None)
    return method if callable(method) else None


def _bounded_tracer_string(value: str, maximum: int | None = None) -> str:
    limit = GRAPH_BOUNDARY_LIMITS["maxStringLength"] if maximum is None else maximum
    return _utf16_slice(value, limit)


def _snapshot_tracer_error(error: BaseException) -> dict[str, Any]:
    limit = GRAPH_BOUNDARY_LIMITS["maxDiagnosticLength"]
    clone: dict[str, Any] = {}
    name = getattr(error, "js_name", type(error).__name__)
    if isinstance(name, str):
        clone["name"] = _bounded_tracer_string(name, limit)
    message = getattr(error, "message", str(error))
    if isinstance(message, str):
        clone["message"] = _bounded_tracer_string(message, limit)
    return clone


def _snapshot_tracer_value(value: Any, state: dict[str, Any], depth: int = 0) -> Any:
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, str):
        return _bounded_tracer_string(value)
    if _js.is_number(value):
        return value if not isinstance(value, float) or value == value else None
    if isinstance(value, BaseException):
        return _snapshot_tracer_error(value) if depth <= GRAPH_BOUNDARY_LIMITS["maxDepth"] else None
    if not isinstance(value, (dict, list)) or depth > GRAPH_BOUNDARY_LIMITS["maxDepth"]:
        return None
    identity = id(value)
    if identity in state["seen"]:
        return state["seen"][identity]
    if state["nodes"] >= GRAPH_BOUNDARY_LIMITS["maxNodes"]:
        return None
    limit = GRAPH_BOUNDARY_LIMITS["maxArrayLength"]
    if isinstance(value, list):
        clone_list: list[Any] = []
        state["seen"][identity] = clone_list
        state["nodes"] += 1
        for item in value[:limit]:
            clone_list.append(_snapshot_tracer_value(item, state, depth + 1))
        return clone_list
    clone: dict[str, Any] = {}
    state["seen"][identity] = clone
    state["nodes"] += 1
    keys = _js.object_keys(value) if all(isinstance(key, str) for key in value) else list(value)
    for key in keys[:limit]:
        if not isinstance(key, str) or _utf16_len(key) > GRAPH_BOUNDARY_LIMITS["maxStringLength"]:
            continue
        clone[key] = _snapshot_tracer_value(value[key], state, depth + 1)
    return clone


def _snapshot_tracer_argument(value: Any) -> Any:
    try:
        return _snapshot_tracer_value(value, {"seen": {}, "nodes": 0})
    except Exception:  # noqa: BLE001 - tracer snapshots never fail evaluation
        return None


def _make_safe_tracer(tracer: Any) -> dict[str, Any] | None:
    if tracer is None or isinstance(tracer, _PRIMITIVES):
        return None
    methods: dict[str, Any] = {}
    for key in ("event", "startSpan", "finishSpan", "childContext"):
        method = _capture_tracer_method(tracer, key)
        if method:
            methods[key] = method
    if not methods:
        return None

    def safe_call(key: str, args: tuple[Any, ...]) -> None:
        method = methods.get(key)
        if not method:
            return
        try:
            safe_args = [_snapshot_tracer_argument(arg) for arg in args]
            # Tracer return values are observational only and never re-enter graph or
            # formula execution. Exceptions likewise remain isolated from evaluation.
            method(*safe_args)
        except Exception:  # noqa: BLE001,S110 - optional tracer failures are ignored
            pass

    caller_root_span_id = _own_enumerable(tracer, "rootSpanId")
    if isinstance(caller_root_span_id, str):
        root_span_id: Any = _bounded_tracer_string(caller_root_span_id)
    elif _js.is_finite(caller_root_span_id):
        root_span_id = caller_root_span_id
    else:
        root_span_id = None
    counter = {"next": 0}

    def event(*args: Any) -> None:
        safe_call("event", args)

    def start_span(*args: Any) -> str:
        span_id = f"graph-span-{counter['next']}"
        counter["next"] += 1
        safe_call("startSpan", args)
        return span_id

    def finish_span(*args: Any) -> None:
        safe_call("finishSpan", args)

    def child_context(*args: Any) -> None:
        safe_call("childContext", args)

    return {
        "rootSpanId": root_span_id,
        "event": event,
        "startSpan": start_span,
        "finishSpan": finish_span,
        "childContext": child_context,
    }


def _safe_evaluation_options(options: Any) -> dict[str, Any]:
    if options is None:
        return {"ok": True, "value": {}}
    # Options are caller-controlled input too. An invalid options object fails closed rather
    # than evaluating with a different effective configuration.
    if not isinstance(options, dict):
        return {"ok": False, "error": GRAPH_BOUNDARY_ERROR}
    if len(options) > GRAPH_BOUNDARY_LIMITS["maxArrayLength"]:
        return {"ok": False, "error": GRAPH_LIMIT_ERROR}
    for key in options:
        if not isinstance(key, str):
            return {"ok": False, "error": GRAPH_BOUNDARY_ERROR}
        if _utf16_len(key) > GRAPH_BOUNDARY_LIMITS["maxStringLength"]:
            return {"ok": False, "error": GRAPH_LIMIT_ERROR}

    result: dict[str, Any] = {}
    tracer = options.get("tracer")
    if "tracer" in options and tracer is not None and isinstance(tracer, _PRIMITIVES):
        return {"ok": False, "error": GRAPH_BOUNDARY_ERROR}
    safe_tracer = _make_safe_tracer(tracer)
    if safe_tracer:
        result["tracer"] = safe_tracer

    for key in ("inputMetadata", "contextMetadata"):
        if key not in options:
            continue
        snapshot = snapshot_caller_value(options[key])
        if not snapshot["ok"]:
            return {"ok": False, "error": snapshot["error"]}
        result[key] = snapshot["value"]
    return {"ok": True, "value": result}


# ---------------------------------------------------------------------------
# Evaluation sanitizing
# ---------------------------------------------------------------------------


def _safe_error_evaluation(
    template: Any, input_state: Any, message: str = GRAPH_BOUNDARY_ERROR
) -> dict[str, Any]:
    return {
        "template": template,
        "inputState": input_state,
        "nodeResults": {},
        "status": "error",
        "errors": [message],
    }


def _clone_boundary_value(value: Any, seen: dict[int, Any] | None = None) -> Any:
    seen = {} if seen is None else seen
    if not isinstance(value, (dict, list)):
        return value
    identity = id(value)
    if identity in seen:
        return seen[identity]
    if isinstance(value, list):
        clone_list: list[Any] = []
        seen[identity] = clone_list
        clone_list.extend(_clone_boundary_value(item, seen) for item in value)
        return clone_list
    clone: dict[Any, Any] = {}
    seen[identity] = clone
    for key, item in value.items():
        if isinstance(key, str):
            clone[key] = _clone_boundary_value(item, seen)
    return clone


def _isolate_formula_metadata(evaluation: Any) -> Any:
    if not isinstance(evaluation, dict) or not isinstance(evaluation.get("nodeResults"), dict):
        return evaluation
    node_results: dict[Any, Any] = {}
    for node_id, node_result in evaluation["nodeResults"].items():
        node = node_result.get("node") if isinstance(node_result, dict) else None
        kind = node.get("kind") if isinstance(node, dict) else None
        if kind != "formula" or not _js.truthy(node_result.get("definition")):
            node_results[node_id] = node_result
            continue
        isolated = dict(node_result)
        isolated["definition"] = _clone_boundary_value(node_result["definition"])
        if "calculation" in node_result:
            calculation = node_result["calculation"]
            isolated["calculation"] = (
                _clone_boundary_value(calculation) if _js.truthy(calculation) else calculation
            )
        node_results[node_id] = isolated
    return {**evaluation, "nodeResults": node_results}


def _sanitize_evaluation(evaluation: Any) -> dict[str, Any]:
    if not isinstance(evaluation, dict):
        return _safe_error_evaluation(None, None, GRAPH_EVALUATION_ERROR)
    result = dict(evaluation)
    errors = evaluation.get("errors")
    result["errors"] = _cap_errors(errors, GRAPH_EVALUATION_ERROR) if isinstance(errors, list) else []

    raw_node_results = evaluation.get("nodeResults")
    if isinstance(raw_node_results, dict):
        node_results: dict[Any, Any] = {}
        count = 0
        output_boundary_failure = False
        for node_id, node_result in raw_node_results.items():
            if count >= GRAPH_BOUNDARY_LIMITS["maxNodes"]:
                break
            count += 1
            if not isinstance(node_result, dict):
                node_results[node_id] = node_result
                continue
            copy = dict(node_result)
            # Formula implementations must not be able to return a caller-owned object
            # through an output. Snapshot every output record again after execution; this
            # also preserves legitimate +/-Infinity result values.
            outputs = node_result.get("outputs")
            output_snapshot = snapshot_caller_value({} if outputs is None else outputs, True)
            if output_snapshot["ok"]:
                copy["outputs"] = output_snapshot["value"]
            else:
                output_boundary_failure = True
                copy["outputs"] = {}
                copy["status"] = "error"
                copy["messages"] = [GRAPH_NODE_ERROR]
                copy.pop("error", None)
            if node_result.get("status") in ("error", "unknown"):
                copy["messages"] = [GRAPH_NODE_ERROR]
                copy.pop("error", None)
            elif isinstance(node_result.get("messages"), list):
                # Messages are diagnostics too; caller-controlled field IDs or exception text
                # never leave through a successful facade result.
                copy["messages"] = [GRAPH_NODE_ERROR] if node_result["messages"] else []
            node_results[node_id] = copy
        result["nodeResults"] = node_results
        if output_boundary_failure:
            result["status"] = "error"
            if len(result["errors"]) < GRAPH_BOUNDARY_LIMITS["maxErrors"]:
                result["errors"].append(GRAPH_EVALUATION_ERROR)
    else:
        result["nodeResults"] = {}
    return result


def _compile_operation_template(template: Any, mode: str = "legacy") -> Any:
    snapshot = snapshot_caller_value(template)
    if not snapshot["ok"]:
        raise _js.JsError(snapshot["error"])
    compiled = compile_detached_template(snapshot["value"], {"mode": mode})
    if compiled["diagnostics"]:
        raise _js.JsError(compiled["diagnostics"][0]["message"])
    return compiled


# ---------------------------------------------------------------------------
# Public facade
# ---------------------------------------------------------------------------


def create_default_input_state(template: Any) -> dict[str, Any]:
    compiled = _compile_operation_template(template)
    compiled_template = compiled["template"]
    state: dict[str, Any] = {}
    for node in compiled_template["nodes"]:
        if node.get("kind") != "input":
            continue
        fields = node.get("fields")
        for field in fields if isinstance(fields, list) else []:
            if _js.truthy(compiled_template.get("strictInputs")):
                continue
            key = encode_input_state_key(node.get("id"), field.get("id"))
            if "default" in field:
                state[key] = field["default"]
    return state


def topological_order(template: Any) -> list[Any]:
    compiled = _compile_operation_template(template)
    return list(compiled["order"])


def compile_template(template: Any, options: Any = None) -> dict[str, Any]:
    return _compile_graph_template(template, {} if options is None else options)


def validate_template(template: Any) -> list[Any]:
    return diagnostic_messages(_compile_graph_template(template))


def evaluate_graph(template: Any, input_state: Any = None, options: Any = None) -> dict[str, Any]:
    template_snapshot = snapshot_caller_value(template)
    if not template_snapshot["ok"]:
        return _safe_error_evaluation(None, None, template_snapshot["error"])

    input_snapshot = snapshot_caller_value({} if input_state is None else input_state)
    if not input_snapshot["ok"]:
        return _safe_error_evaluation(template_snapshot["value"], None, input_snapshot["error"])

    compiled = compile_detached_template(template_snapshot["value"], {"mode": "legacy"})
    if compiled["diagnostics"]:
        return _safe_error_evaluation(
            compiled["template"], input_snapshot["value"], compiled["diagnostics"][0]["message"]
        )

    options_snapshot = _safe_evaluation_options({} if options is None else options)
    if not options_snapshot["ok"]:
        return _safe_error_evaluation(
            compiled["template"], input_snapshot["value"], options_snapshot["error"]
        )

    try:
        evaluation = _legacy_evaluate_compiled_graph(
            compiled, input_snapshot["value"], options_snapshot["value"]
        )
        return _sanitize_evaluation(_isolate_formula_metadata(evaluation))
    except Exception:  # noqa: BLE001 - every evaluator throw becomes the generic failure
        return _safe_error_evaluation(
            compiled["template"], input_snapshot["value"], GRAPH_EVALUATION_ERROR
        )


def read_node_output(evaluation: Any, node_id: Any, port_id: Any) -> Any:
    if not isinstance(node_id, str) or not isinstance(port_id, str):
        return None
    limit = GRAPH_BOUNDARY_LIMITS["maxStringLength"]
    if _utf16_len(node_id) > limit or _utf16_len(port_id) > limit:
        return None

    if not isinstance(evaluation, dict):
        return None
    if len(evaluation) > GRAPH_BOUNDARY_LIMITS["maxArrayLength"]:
        return None
    if not all(isinstance(key, str) for key in evaluation):
        return None

    node_results = evaluation.get("nodeResults")
    if not isinstance(node_results, dict):
        return None
    node_result = node_results.get(node_id)
    if not isinstance(node_result, dict):
        return None
    if len(node_result) > GRAPH_BOUNDARY_LIMITS["maxArrayLength"]:
        return None
    if not all(isinstance(key, str) for key in node_result):
        return None
    outputs = node_result.get("outputs")
    if not isinstance(outputs, (dict, list)):
        return None
    output = _own_enumerable(outputs, port_id)
    # +/-Infinity is a legitimate result representation for unbounded legacy calculations.
    # Template and input snapshots continue to reject every non-finite caller value.
    output_snapshot = snapshot_caller_value(output, True)
    return output_snapshot["value"] if output_snapshot["ok"] else None


def input_state_key(node_id: Any, field_id: Any) -> str:
    return encode_input_state_key(node_id, field_id)
