"""In-process replacement for the JSONL calculation runner (port of ``engine/runner.mjs``).

``dispatch(request)`` performs one operation and returns the result as a Python caller would
have received it from the Node process (``_js.wire``). ``handle(request)`` adds the request
envelope rules: invalid request IDs and any exception become a generic rejection, and a
response over 2 MiB becomes ``response_too_large``.
"""

from __future__ import annotations

import functools
import math
import re
from typing import Any

from . import _js
from .calculation_boundary import (
    UNDEFINED,
    describe_calculation_controls,
    describe_graph_controls,
    domain_search_terms,
    entries,
    evaluate_calculation_graph,
    evaluate_calculation_snapshot,
    formula_search_score,
    formula_summary,
    get,
    graph_output_input,
    prepare_calculation_graph,
    query_search_terms,
    search_formula_summary,
    stable_json,
)
from .kernel.index import (
    ENGINE_NAME,
    ENGINE_VERSION,
    FORMULA_PACK_VERSION,
    canonical_unit_by_kind,
    get_formula,
    list_formulas,
    list_units_for_kind,
    normalize_unit_token,
    to_canonical,
)
from .preview_boundary import has_finite_calculation_data, preview_calculation
from .unit_preferences import (
    display_comparisons,
    display_outputs,
    pressure_reference_mismatch,
    validate_output_units,
)
from .validation import valid_input

__all__ = ["MAX_INPUT_BYTES", "MAX_OUTPUT_BYTES", "dispatch", "handle", "main"]

MAX_INPUT_BYTES = 256 * 1024
MAX_OUTPUT_BYTES = 2 * 1024 * 1024
_ENGINE = {
    "name": ENGINE_NAME,
    "version": ENGINE_VERSION,
    "formulaPackVersion": FORMULA_PACK_VERSION,
}
_PRECISION = re.compile(r"[0-5]")
_CONVERTIBLE_KINDS = {
    "length": "length",
    "acceleration": "acceleration",
    "speed": "speed",
    "angle": "angle",
    "angularVelocity": "angularSpeed",
    "mass": "mass",
    "density": "density",
    "force": "force",
    "torque": "torque",
    "pressure": "pressure",
    "stress": "stress",
    "power": "power",
    "energy": "energy",
    "area": "area",
    "volume": "volume",
    "flow": "flow",
    "inertia": "inertia",
}


def _fail(code: str, message: str) -> dict[str, Any]:
    return {"status": "error", "code": code, "message": message, "retryable": False}


def _prepared_data(prepared: dict[str, Any]) -> dict[str, Any]:
    if prepared["status"] != "ok":
        return prepared
    return {
        **prepared,
        "formulas": {
            node_id: formula_summary(formula) for node_id, formula in prepared["formulas"].items()
        },
    }


def _or(value: Any, fallback: Any) -> Any:
    return fallback if value is None else value


def _optional(request: dict[str, Any], key: str) -> Any:
    """``request.key`` where the callee tells ``undefined`` (absent) from ``null``."""
    return request[key] if key in request else UNDEFINED


def _slice_end(length: int, end: Any) -> int:
    """The end index ``Array.prototype.slice(0, end)`` uses."""
    number = _js.to_number(end)
    if number != number:
        return 0
    if math.isinf(number):
        return length if number > 0 else 0
    number = math.trunc(number)
    if number < 0:
        return max(length + number, 0)
    return min(number, length)


def _precision_ok(precision: Any) -> bool:
    return precision is not None and _PRECISION.fullmatch(_js.to_str(precision)) is not None


def _field(name: str, descriptor: dict[str, Any]) -> str:
    unit = descriptor.get("unit")
    text = name
    if _js.truthy(unit) and unit != "1":
        text += f"[{_js.to_str(unit)}]"
    if descriptor.get("required") is False:
        text += "?"
    if _js.truthy(descriptor.get("when")):
        text += "*"
    return text


def _index() -> dict[str, Any]:
    # One compact line per runnable formula, so a caller can pick a formula and its inputs
    # without a search round. `?` marks an optional input, `*` a conditional one.
    lines = []
    formulas = list_formulas()
    for formula in formulas:
        item = search_formula_summary(formula, 0)
        if item["contractStatus"] != "complete":
            continue
        inputs = ", ".join(_field(name, descriptor) for name, descriptor in entries(item["inputs"]))
        outputs = ", ".join(_js.object_keys(item["outputs"]))
        lines.append(f"{item['formulaId']} | {_js.to_str(item['title'])} | {inputs} -> {outputs}")
    # Inputs whose canonical unit is "1": a caller may leave their unit out.
    dimensionless = {
        formula["id"]: [
            name
            for name, descriptor in entries(_or(formula.get("inputs"), {}))
            if get(descriptor, "type") == "quantity" and get(descriptor, "unit") == "1"
        ]
        for formula in formulas
    }
    return {"status": "ok", "lines": lines, "dimensionless": dimensionless}


def _search(request: dict[str, Any]) -> dict[str, Any]:
    query = _or(request.get("query"), "")
    query_terms = query_search_terms(query)
    domain_terms = domain_search_terms(_or(request.get("domain"), ""))
    scored = [
        (formula, formula_search_score(formula, query_terms, domain_terms))
        for formula in list_formulas()
    ]
    scored = [item for item in scored if item[1] > 0]

    def compare(a: tuple[dict[str, Any], int], b: tuple[dict[str, Any], int]) -> int:
        difference = b[1] - a[1]
        if difference:
            return difference
        return _js.locale_compare(a[0]["id"], b[0]["id"])

    scored.sort(key=functools.cmp_to_key(compare))
    limit = _or(request.get("limit"), 10)
    scored = scored[: _slice_end(len(scored), limit)]
    items = [search_formula_summary(formula, score) for formula, score in scored]
    return {"status": "ok", "query": query, "items": items, "totalReturned": len(items)}


def _evaluate(request: dict[str, Any]) -> dict[str, Any]:
    inputs = request.get("inputs")
    if (
        not isinstance(inputs, dict)
        or len(inputs) > 100
        or any(not valid_input(value, True) for value in inputs.values())
    ):
        return _fail("invalid_input", "Calculation inputs are invalid.")
    result = evaluate_calculation_snapshot(
        request.get("formulaId"),
        inputs,
        _or(request.get("interactive"), False),
        _optional(request, "graphNodeId"),
        request.get("graph"),
    )
    if result["status"] == "ok" and (
        not has_finite_calculation_data(result["artifact"]["outputs"])
        or not has_finite_calculation_data(result["artifact"]["calculation"])
    ):
        return _fail("invalid_input", "The formula produced a non-finite result.")
    return result


def _property_key(value: Any) -> str | None:
    if isinstance(value, str):
        return value
    return None if value is None else _js.to_str(value)


def _convert_unit(request: dict[str, Any]) -> dict[str, Any]:
    # Linear engineering quantities only. Temperatures need offset semantics and stay out;
    # a pressure keeps its gauge/absolute reference, so a gauge value is never relabelled
    # as absolute (display_outputs refuses that).
    requested_kind = request.get("kind")
    key = _property_key(requested_kind)
    kind = _CONVERTIBLE_KINDS.get(key) if key is not None else None
    value = request.get("value")
    input_unit = request.get("inputUnit")
    output_unit = request.get("outputUnit")
    precision = request.get("precision")
    if (
        not kind
        or not _js.is_finite(value)
        or not isinstance(input_unit, str)
        or not isinstance(output_unit, str)
        or not _precision_ok(precision)
    ):
        return _fail("invalid_input", "The quantity, units or decimal limit are invalid.")
    try:
        source = normalize_unit_token(kind, input_unit)
        target = normalize_unit_token(kind, output_unit)
    except _js.JsError:
        # Name the accepted units so the next call can be right in one round.
        return _fail(
            "invalid_units",
            f"Supported {_js.to_str(requested_kind)} units: {', '.join(list_units_for_kind(kind))}.",
        )
    # The engine's formula context can use length-per-revolution as a lead, but an isolated
    # conversion must not discard that denominator.
    if _js.truthy(source.get("semanticDenominator")) or _js.truthy(
        target.get("semanticDenominator")
    ):
        return _fail("invalid_units", "Units per revolution require a separate physical quantity.")
    canonical = to_canonical(kind, value, source["unit"])
    if not _js.is_finite(canonical):
        return _fail("invalid_input", "The input is outside the supported numeric range.")
    quantity = {
        "type": "quantity",
        "kind": kind,
        "value": canonical,
        "unit": canonical_unit_by_kind[kind],
    }
    if _js.truthy(source.get("pressureReference")):
        quantity["pressureReference"] = source["pressureReference"]
    preferences = {key: {"unit": target["unit"], "precision": precision}}
    output = display_outputs({"result": quantity}, preferences).get("result")
    if not output:
        return _fail("invalid_units", "The requested unit conversion is unavailable.")
    return {
        "status": "ok",
        "quantityKind": requested_kind,
        "input": {"value": value, "unit": source["unit"]},
        "canonical": {"value": canonical, "unit": quantity["unit"]},
        "output": output,
    }


def _dispatch(request: dict[str, Any]) -> dict[str, Any]:
    op = request.get("op")
    if not isinstance(op, str):
        op = None
    if op == "metadata":
        return {
            "status": "ok",
            "engine": dict(_ENGINE),
            "formulas": [formula_summary(formula) for formula in list_formulas()],
        }
    if op == "index":
        return _index()
    if op == "describe":
        return {"status": "ok", "formula": formula_summary(get_formula(request.get("formulaId")))}
    if op == "search":
        return _search(request)
    if op == "evaluate":
        return _evaluate(request)
    if op == "prepare_graph":
        return _prepared_data(
            prepare_calculation_graph(request.get("nodes"), _or(request.get("parameters"), {}))
        )
    if op == "evaluate_graph":
        result = evaluate_calculation_graph(
            request.get("nodes"), _or(request.get("parameters"), {})
        )
        if result["status"] == "ok":
            return {**result, "prepared": _prepared_data(result["prepared"])}
        return result
    if op == "graph_controls":
        return {
            "status": "ok",
            "controls": describe_graph_controls(
                request.get("nodes"), _or(request.get("parameters"), {})
            ),
        }
    if op == "controls":
        return {
            "status": "ok",
            "controls": describe_calculation_controls(
                get_formula(request.get("formulaId")), request.get("inputs")
            ),
        }
    if op == "output_input":
        return {
            "status": "ok",
            "input": graph_output_input(
                request.get("value"), request.get("descriptor"), _optional(request, "sourceId")
            ),
        }
    if op == "preview":
        return preview_calculation(request.get("body"))
    if op == "display_outputs":
        if pressure_reference_mismatch(request.get("outputs"), request.get("preferences")):
            return _fail(
                "invalid_units",
                "The requested pressure reference differs from the result; a reference conversion requires additional information.",
            )
        return {
            "status": "ok",
            "outputs": display_outputs(request.get("outputs"), request.get("preferences")),
        }
    if op == "display_comparisons":
        return {
            "status": "ok",
            "comparisons": display_comparisons(request.get("rows"), request.get("preferences")),
        }
    if op == "convert_unit":
        return _convert_unit(request)
    if op == "validate_output_units":
        if validate_output_units(request.get("units")):
            return {"status": "ok"}
        return _fail("invalid_units", "An output unit is not supported for its quantity kind.")
    if op == "stable_json":
        return {"status": "ok", "value": stable_json(request.get("value"))}
    return _fail("invalid_input", "Unknown calculation operation.")


def dispatch(request: dict[str, Any]) -> dict[str, Any]:
    """One runner operation; raises where the JavaScript ``dispatch`` throws."""
    return _js.wire(_dispatch(request))


def handle(request: Any) -> dict[str, Any]:
    """The ``result`` the runner process would have written for this decoded request line."""
    request_id = None
    try:
        if not isinstance(request, dict):
            raise _js.JsError("Invalid request ID")
        candidate = request.get("id")
        if not _js.is_safe_integer(candidate) or candidate < 1:
            raise _js.JsError("Invalid request ID")
        request_id = candidate
        result = dispatch(request)
    except Exception:  # noqa: BLE001 - the runner rejects every failed request the same way
        result = _fail("invalid_input", "The calculation request was rejected.")
    output = _js.json_stringify({"id": request_id, "result": result})
    if len(output.encode("utf-8", "surrogatepass")) > MAX_OUTPUT_BYTES:
        return _fail("response_too_large", "Calculation response exceeds the size limit.")
    return result


def main() -> int:
    """Serve one JSON request per line on stdin and one ``{"id", "result"}`` line on stdout.

    A host can keep this process running and can kill it on timeout or cancellation.
    It reads no environment, opens no files and makes no network calls.
    """
    import json
    import sys

    stdin = sys.stdin.buffer
    stdout = sys.stdout.buffer
    while True:
        line = stdin.readline(MAX_INPUT_BYTES + 2)
        if not line:
            return 0
        if not line.endswith(b"\n"):
            # Either an over-long line or input that ended without a newline.
            return 65
        request_id = None
        try:
            request = json.loads(line)
            candidate = request.get("id") if isinstance(request, dict) else None
            if _js.is_safe_integer(candidate) and candidate >= 1:
                request_id = candidate
            result = handle(request)
        except Exception:  # noqa: BLE001 - malformed input is answered, never fatal
            result = _fail("invalid_input", "The calculation request was rejected.")
        output = _js.json_stringify({"id": request_id, "result": result})
        stdout.write(output.encode("utf-8", "surrogatepass") + b"\n")
        stdout.flush()
