"""Port of ``engine/calculation-engine/src/core/graph-engine.js``.

Executes a compiled calculation graph. The JavaScript original captures intrinsics and
inspects property descriptors, prototypes and Proxies to resist runtime tampering; Python
inputs are plain JSON-decoded values, so those defences reduce to plain dict/list access.
Every check a JSON value can trigger (types, shapes, limits, allowed values, finite numbers)
is kept with the same messages and ordering.

Objects reaching the legacy evaluator through the package facade are null-prototype
snapshots in JavaScript, so ``Number(object)``/``String(object)`` throw ``TypeError: Cannot
convert object to primitive value`` there. The conversions below reproduce that for dicts.
"""

from __future__ import annotations

import copy
import math
from typing import Any

from ... import _js
from ..data.formula_verification import get_formula_verification
from .calculation_evidence import build_calculation_evidence
from .graph_compiler import (
    compile_template,
    diagnostic_messages,
    encode_input_state_key,
    get_compiled_authority,
)
from .graph_output_validator import validate_runtime_input_map, validate_runtime_output_map
from .graph_port_contracts import _UNDEF as _PORT_UNDEFINED
from .graph_port_contracts import evaluate_condition
from .units import normalize_unit_token, quantity
from .values import (
    boolean_value,
    extract_validation_items,
    number_value,
    object_value,
    status_from_validations,
    text_value,
    worst_status,
)

# JavaScript ``undefined`` where it must be told apart from ``null`` inside this module.
_UNDEFINED = object()
_PRIMITIVE_ERROR = "Cannot convert object to primitive value"


# ---------------------------------------------------------------------------
# Plain-value helpers (JavaScript semantics for JSON-shaped data)
# ---------------------------------------------------------------------------


def _utf16_len(text: str) -> int:
    if text.isascii():
        return len(text)
    return len(text.encode("utf-16-le")) // 2


def _is_canonical_index(key: Any) -> bool:
    return (
        isinstance(key, str)
        and key.isascii()
        and key.isdigit()
        and (key == "0" or key[0] != "0")
        and int(key) < 4_294_967_295
    )


def _own(source: Any, key: Any) -> Any:
    """``ownData``: an own data property of an object, else ``None`` (undefined)."""
    if isinstance(source, dict):
        return source.get(key)
    if isinstance(source, list):
        if key == "length":
            return len(source)
        if _is_canonical_index(key) and int(key) < len(source):
            return source[int(key)]
    return None


def _has(source: Any, key: Any) -> bool:
    """``Object.hasOwn`` for JSON-shaped data."""
    if isinstance(source, dict):
        return key in source
    if isinstance(source, list):
        return key == "length" or (_is_canonical_index(key) and int(key) < len(source))
    if isinstance(source, str):
        return key == "length" or (_is_canonical_index(key) and int(key) < _utf16_len(source))
    return False


def _keys(source: Any) -> list[Any]:
    """``Object.keys`` for JSON-shaped data."""
    if isinstance(source, dict):
        if all(isinstance(key, str) for key in source):
            return _js.object_keys(source)
        return list(source)
    if isinstance(source, list):
        return [str(index) for index in range(len(source))]
    return []


def _prop(source: Any, key: str) -> Any:
    """Ordinary property read ``source[key]``: reading from null/undefined throws."""
    if source is None or source is _UNDEFINED:
        kind = "undefined" if source is _UNDEFINED else "null"
        raise _js.JsTypeError(f"Cannot read properties of {kind} (reading '{key}')")
    if isinstance(source, str) and key == "length":
        return _utf16_len(source)
    return _own(source, key)


def _copy_own_record(source: Any) -> dict[str, Any]:
    result: dict[str, Any] = {}
    if not isinstance(source, (dict, list)):
        return result
    for key in _keys(source):
        result[key] = _own(source, key)
    return result


def _primitive_str(value: Any) -> str:
    """``String(value)`` where objects are null-prototype snapshots (they cannot convert)."""
    if value is _UNDEFINED:
        return "undefined"
    if isinstance(value, dict):
        raise _js.JsTypeError(_PRIMITIVE_ERROR)
    if isinstance(value, list):
        return ",".join(
            "" if item is None or item is _UNDEFINED else _primitive_str(item) for item in value
        )
    if callable(value):
        raise _js.JsTypeError(_PRIMITIVE_ERROR)
    return _js.to_str(value)


def _primitive_number(value: Any) -> float:
    """``Number(value)`` with the same object rule as :func:`_primitive_str`."""
    if value is _UNDEFINED:
        return math.nan
    if isinstance(value, (dict, list)) or callable(value):
        return _js.to_number(_primitive_str(value))
    return _js.to_number(value)


def _join(values: list[Any]) -> str:
    return ", ".join("" if item is None or item is _UNDEFINED else _primitive_str(item) for item in values)


def _defined(value: Any) -> Any:
    return None if value is _UNDEFINED else value


def _error_message(error: BaseException) -> str:
    message = getattr(error, "message", None)
    if isinstance(message, str):
        return message
    if isinstance(error, KeyError) and error.args:
        return _js.to_str(error.args[0]) if isinstance(error.args[0], str) else str(error.args[0])
    return str(error)


def _as_js_error(error: Exception) -> Exception:
    """Map an unexpected Python exception onto the JavaScript error a runtime would throw."""
    if isinstance(error, _js.JsError):
        return error
    message = _error_message(error)
    if isinstance(error, (TypeError, KeyError, AttributeError, IndexError)):
        converted: _js.JsError = _js.JsTypeError(message)
    elif isinstance(error, RecursionError):
        converted = _js.JsRangeError("Maximum call stack size exceeded")
    else:
        converted = _js.JsError(message)
    converted.__cause__ = error
    return converted


def _tracer_method(tracer: Any, key: str) -> Any:
    if isinstance(tracer, dict):
        return tracer.get(key)
    return getattr(tracer, key, None)


def _trace(tracer: Any, key: str, *args: Any) -> Any:
    """``tracer?.key(...args)``: skipped when there is no tracer, throws when not callable."""
    if tracer is None:
        return None
    method = _tracer_method(tracer, key)
    if not callable(method):
        raise _js.JsTypeError(f"tracer.{key} is not a function")
    return method(*args)


def _state_key(node_id: Any, port_id: Any) -> str:
    return encode_input_state_key(node_id, port_id)


# ---------------------------------------------------------------------------
# Input metadata and input-field values
# ---------------------------------------------------------------------------

QUANTITY_ONLY_INPUT_METADATA_KEYS = (
    "displayUnit",
    "displayProfileId",
    "submittedUnitToken",
    "normalizedInputUnit",
    "unitSource",
    "unitSystemVersion",
)
_PROVENANCE_KEYS = (
    "observationId",
    "propertyId",
    "itemId",
    "subjectId",
    "condition",
    "catalogVersion",
    "publishedCatalogVersion",
    "sourceReferenceId",
    "formulaId",
    "derivationId",
    "policyVersion",
    "sourcePaths",
    "sourcePackSchema",
    "sourcePackId",
    "sourcePackVersion",
    "sourcePackHash",
    "sourcePackReference",
    "policyPath",
    "policyValue",
    "policyUnit",
)
EMPTY_INPUT_METADATA: dict[str, Any] = {}


def _assert_input_metadata_record(metadata: Any) -> dict[str, Any]:
    if not isinstance(metadata, dict):
        raise _js.JsTypeError("입력 메타데이터는 객체여야 합니다.")
    return metadata


def _assert_nullable_string_metadata(metadata: dict[str, Any], key: str) -> None:
    value = metadata.get(key)
    if value is not None and not isinstance(value, str):
        raise _js.JsTypeError(f"{key} 입력 메타데이터는 문자열이어야 합니다.")


def _validate_input_field_metadata(metadata: Any, quantity_field: bool) -> dict[str, Any]:
    safe_metadata = _assert_input_metadata_record(metadata)
    for key in QUANTITY_ONLY_INPUT_METADATA_KEYS:
        _assert_nullable_string_metadata(safe_metadata, key)
    if not quantity_field:
        for key in QUANTITY_ONLY_INPUT_METADATA_KEYS:
            if key in safe_metadata:
                raise _js.JsTypeError("수량 전용 입력 메타데이터는 scalar 입력에 사용할 수 없습니다.")
    return safe_metadata


def _resolve_input_unit(field: Any, metadata: dict[str, Any]) -> tuple[dict[str, Any], Any, bool]:
    kind = _own(field, "quantityKind")
    unit = _own(field, "unit")
    declared = normalize_unit_token(kind, unit)
    has_submitted_unit = metadata.get("submittedUnitToken") is not None
    submitted = normalize_unit_token(
        kind, metadata["submittedUnitToken"] if has_submitted_unit else unit
    )
    if kind == "pressure" and declared.get("pressureReference") != submitted.get(
        "pressureReference"
    ):
        raise _js.JsTypeError("압력 입력 단위의 기준 프레임을 변경할 수 없습니다.")
    display_unit = metadata.get("displayUnit")
    if display_unit is None:
        display_unit = unit
    display = normalize_unit_token(kind, display_unit)
    if kind == "pressure" and submitted.get("pressureReference") != display.get(
        "pressureReference"
    ):
        raise _js.JsTypeError("압력 표시 단위의 기준 프레임을 변경할 수 없습니다.")
    return submitted, display_unit, has_submitted_unit


def _nullish(value: Any, fallback: Any) -> Any:
    return fallback if value is None else value


def _input_field_to_value(field: Any, raw_value: Any, metadata: Any = EMPTY_INPUT_METADATA) -> Any:
    quantity_kind = _own(field, "quantityKind")
    safe_metadata = _validate_input_field_metadata(metadata, _js.truthy(quantity_kind))
    provenance: dict[str, Any] = {
        "source": _nullish(safe_metadata.get("source"), "template_default"),
        "evidence": safe_metadata.get("evidence"),
        "confidence": safe_metadata.get("confidence"),
        "assumptionId": safe_metadata.get("assumptionId"),
        "policyId": safe_metadata.get("policyId"),
    }
    for key in _PROVENANCE_KEYS:
        if key in safe_metadata:
            provenance[key] = copy.deepcopy(safe_metadata[key])
    if _js.truthy(quantity_kind):
        submitted, display_unit, has_submitted_unit = _resolve_input_unit(field, safe_metadata)
        quantity_metadata: dict[str, Any] = {
            "displayUnit": display_unit,
            "displayProfileId": safe_metadata.get("displayProfileId"),
            # The normalized unit is always engine-derived; a caller-provided
            # normalizedInputUnit is never authoritative.
            "submittedUnitToken": submitted.get("token") if has_submitted_unit else None,
            "normalizedInputUnit": submitted.get("unit"),
            "unitSource": _nullish(safe_metadata.get("unitSource"), "explicit"),
            "unitSystemVersion": safe_metadata.get("unitSystemVersion"),
        }
        if _has(field, "label"):
            quantity_metadata["label"] = _own(field, "label")
        quantity_metadata.update(provenance)
        return quantity(
            quantity_kind, _primitive_number(raw_value), submitted.get("unit"), quantity_metadata
        )
    value_type = _own(field, "valueType")
    if value_type == "boolean":
        return boolean_value(_defined(raw_value), provenance)
    if value_type == "number":
        return number_value(_primitive_number(raw_value), provenance)
    if value_type == "object":
        return object_value(copy.deepcopy(_defined(raw_value)), provenance)
    return text_value(_primitive_str(raw_value), provenance)


# ---------------------------------------------------------------------------
# Legacy public helpers
# ---------------------------------------------------------------------------


def create_default_input_state(template: Any) -> dict[str, Any]:
    plan = compile_template(template)
    if plan["diagnostics"]:
        raise _js.JsError(plan["diagnostics"][0]["message"])
    state: dict[str, Any] = {}
    for node in plan["nodes"]:
        if _own(node, "kind") != "input":
            continue
        fields = _own(node, "fields")
        for field in fields if isinstance(fields, list) else []:
            if plan.get("mode") == "strict" or _js.truthy(plan.get("strictInputs")):
                continue
            key = _state_key(_own(node, "id"), _own(field, "id"))
            if _has(field, "default"):
                state[key] = _own(field, "default")
    return state


def _build_incoming_edge_map(template: Any) -> dict[Any, dict[str, Any]]:
    incoming_map: dict[Any, dict[str, Any]] = {}
    for edge in _prop(template, "edges"):
        target = _prop(edge, "target")
        incoming = incoming_map.get(target)
        if not incoming:
            incoming = {"byPort": {}, "portIds": []}
            incoming_map[target] = incoming
        target_port = _prop(edge, "targetPort")
        if target_port in incoming["byPort"]:
            raise _js.JsError("입력 포트에 둘 이상의 edge가 연결되었습니다.")
        incoming["byPort"][target_port] = edge
        incoming["portIds"].append(target_port)
    return incoming_map


def topological_order(template: Any) -> list[Any]:
    plan = compile_template(template)
    if plan["diagnostics"]:
        raise _js.JsError(plan["diagnostics"][0]["message"])
    return list(plan["topologicalOrder"])


def validate_template(template: Any) -> list[Any]:
    plan = compile_template(template)
    return diagnostic_messages(plan)


def _collect_inputs(
    node: Any, incoming_edge_map: dict[Any, Any], node_results: dict[Any, Any]
) -> tuple[dict[str, Any], list[Any], list[dict[str, Any]]]:
    parameters = _own(node, "parameters")
    input_ports = _own(node, "inputPorts")
    inputs = _copy_own_record(parameters)
    port_ids = _keys(input_ports) if isinstance(input_ports, (dict, list)) else []
    known_ports = set(port_ids)
    incoming = incoming_edge_map.get(_prop(node, "id"))
    if incoming:
        for port_id in incoming["portIds"]:
            if port_id not in known_ports:
                known_ports.add(port_id)
                port_ids.append(port_id)

    missing: list[Any] = []
    dependencies: list[dict[str, Any]] = []
    for port_id in port_ids:
        edge = incoming["byPort"].get(port_id) if incoming else None
        if not edge:
            descriptor = _own(input_ports, port_id)
            required = _own(descriptor, "required") is not False
            if port_id not in inputs and required:
                missing.append(port_id)
            continue
        source_result = node_results.get(_prop(edge, "source"))
        outputs = _own(source_result, "outputs")
        value = _own(outputs, _prop(edge, "sourcePort"))
        dependencies.append(
            {
                "edgeId": _prop(edge, "id"),
                "sourceNodeId": _prop(edge, "source"),
                "sourcePort": _prop(edge, "sourcePort"),
                "targetPort": _prop(edge, "targetPort"),
                "sourceStatus": _nullish(_own(source_result, "status"), "unknown"),
                "resolved": value is not None,
            }
        )
        if value is None:
            missing.append(port_id)
        else:
            inputs[port_id] = value
    return inputs, missing, dependencies


def _collect_nested_validations(outputs: Any) -> list[Any]:
    validations: list[Any] = []
    if not isinstance(outputs, (dict, list)):
        return validations
    for key in _keys(outputs):
        validations.extend(extract_validation_items(_own(outputs, key)))
    return validations


def _definition_attributes(definition: Any, node: Any) -> dict[str, Any]:
    definition_id = _own(definition, "id")
    source_ids = _own(definition, "sourceIds")
    return {
        "definitionId": definition_id,
        "formulaId": _own(node, "formulaId"),
        "domain": _own(definition, "domain"),
        "sourceIds": [] if source_ids is None else source_ids,
        "latex": _own(definition, "latex"),
        "verification": get_formula_verification(definition_id)
        if _js.truthy(definition_id)
        else None,
    }


def _node_trace_attributes(node: Any, index: int, dependencies: Any = None) -> dict[str, Any]:
    dependencies = [] if dependencies is None else dependencies
    dependency_node_ids: list[Any] = []
    seen: set[Any] = set()
    for dependency in dependencies:
        source_node_id = _own(dependency, "sourceNodeId")
        key = source_node_id if isinstance(source_node_id, str) else _js.to_str(source_node_id)
        if key not in seen:
            seen.add(key)
            dependency_node_ids.append(source_node_id)
    return {
        "nodeId": _own(node, "id"),
        "nodeKind": _own(node, "kind"),
        "topologicalIndex": index,
        "dependencyNodeIds": dependency_node_ids,
        "inputPortCount": len(dependencies),
    }


def _call_calculate(definition: Any, inputs: Any, context: dict[str, Any]) -> Any:
    calculate = _prop(definition, "calculate")
    if not callable(calculate):
        raise _js.JsTypeError("definition.calculate is not a function")
    return calculate(inputs, context)


def _fallback_formula(formula_id: Any) -> Any:
    # ``getFormula`` from ``formula.js``; imported lazily because it is only reached when the
    # compiled root carries no definition for a formula node.
    from ..formula import get_formula

    return get_formula(formula_id)


def evaluate_compiled_graph(
    compiled: Any, input_state: Any, options: Any = None
) -> dict[str, Any]:
    options = {} if options is None else options
    tracer = _own(options, "tracer")
    input_metadata = (
        options["inputMetadata"]
        if isinstance(options, dict) and "inputMetadata" in options
        else EMPTY_INPUT_METADATA
    )
    context_metadata = (
        options["contextMetadata"]
        if isinstance(options, dict) and "contextMetadata" in options
        else {}
    )

    template = _own(compiled, "template")
    order = _own(compiled, "order")
    plan = _own(compiled, "plan")
    compiled_authority = get_compiled_authority(compiled)
    if (
        _own(compiled_authority, "mode") == "strict"
        or _own(plan, "mode") == "strict"
        or not _js.truthy(template)
        or not isinstance(_own(template, "nodes"), list)
        or not isinstance(_own(template, "edges"), list)
        or not isinstance(order, list)
    ):
        return {
            "template": template,
            "inputState": input_state,
            "nodeResults": {},
            "status": "error",
            "errors": ["calculation graph evaluation failed at the package boundary."],
        }
    incoming_edge_map = _build_incoming_edge_map(template)
    nodes_by_id: dict[Any, Any] = {}
    for node in template["nodes"]:
        nodes_by_id[_prop(node, "id")] = node
    node_results: dict[Any, Any] = {}
    errors: list[str] = []
    safe_input_metadata = _assert_input_metadata_record(
        EMPTY_INPUT_METADATA if input_metadata is None else input_metadata
    )
    strict_inputs = _js.truthy(template.get("strictInputs"))

    if tracer is not None:
        _trace(
            tracer,
            "event",
            _tracer_method(tracer, "rootSpanId"),
            "graph.validation.completed",
            {"nodes": len(template["nodes"]), "edges": len(template["edges"])},
        )

    for index, node_id in enumerate(order):
        node = nodes_by_id.get(node_id)
        span_id = None
        try:
            kind = _prop(node, "kind")
            if kind == "input":
                raw_inputs: dict[Any, Any] = {}
                missing_strict_inputs: list[Any] = []
                fields = _own(node, "fields")
                fields = fields if isinstance(fields, list) else []
                for field in fields:
                    key = _state_key(_prop(node, "id"), _prop(field, "id"))
                    supplied = (
                        input_state.get(key)
                        if isinstance(input_state, dict) and key in input_state
                        else None
                    )
                    supplied_is_nullish = supplied is None
                    if strict_inputs and supplied_is_nullish:
                        missing_strict_inputs.append(_prop(field, "id"))
                    if not supplied_is_nullish:
                        raw = supplied
                    elif strict_inputs or not _has(field, "default"):
                        raw = _UNDEFINED
                    else:
                        raw = _own(field, "default")
                    raw_inputs[_prop(field, "id")] = raw
                if missing_strict_inputs:
                    raise _js.JsError(f"필수 strict 입력이 없습니다: {_join(missing_strict_inputs)}")
                if tracer is not None:
                    span_id = _trace(
                        tracer,
                        "startSpan",
                        {
                            "name": _prop(node, "title"),
                            "kind": "node.input",
                            "nodeId": _prop(node, "id"),
                            "input": {key: _defined(value) for key, value in raw_inputs.items()},
                            "attributes": _node_trace_attributes(node, index),
                        },
                    )
                outputs: dict[Any, Any] = {}
                for field in fields:
                    key = _state_key(_prop(node, "id"), _prop(field, "id"))
                    metadata = EMPTY_INPUT_METADATA
                    if key in safe_input_metadata:
                        metadata = _nullish(safe_input_metadata[key], EMPTY_INPUT_METADATA)
                    outputs[_prop(field, "id")] = _input_field_to_value(
                        field, raw_inputs.get(_prop(field, "id"), _UNDEFINED), metadata
                    )
                node_result = {
                    "node": node,
                    "inputs": {},
                    "outputs": outputs,
                    "validations": [],
                    "status": "pass",
                    "messages": [],
                }
                node_results[_prop(node, "id")] = node_result
                if tracer is not None:
                    _trace(tracer, "finishSpan", span_id, {"status": "pass", "output": outputs})
                continue

            if kind == "note":
                if tracer is not None:
                    span_id = _trace(
                        tracer,
                        "startSpan",
                        {
                            "name": _prop(node, "title"),
                            "kind": "node.note",
                            "nodeId": _prop(node, "id"),
                            "attributes": _node_trace_attributes(node, index),
                        },
                    )
                node_results[_prop(node, "id")] = {
                    "node": node,
                    "inputs": {},
                    "outputs": {},
                    "validations": [],
                    "status": "info",
                    "messages": [],
                }
                if tracer is not None:
                    _trace(tracer, "finishSpan", span_id, {"status": "info", "output": {}})
                continue

            inputs, missing, dependencies = _collect_inputs(node, incoming_edge_map, node_results)
            if tracer is not None:
                span_id = _trace(
                    tracer,
                    "startSpan",
                    {
                        "name": _prop(node, "title"),
                        "kind": f"node.{'undefined' if kind is None else _primitive_str(kind)}",
                        "nodeId": _prop(node, "id"),
                        "input": inputs,
                        "attributes": _node_trace_attributes(node, index, dependencies),
                    },
                )
                for dependency in dependencies:
                    _trace(tracer, "event", span_id, "dependency.resolved", dependency)

            if missing:
                messages = [f"필수 입력이 없습니다: {_join(missing)}"]
                node_results[_prop(node, "id")] = {
                    "node": node,
                    "inputs": inputs,
                    "outputs": {},
                    "validations": [],
                    "status": "unknown",
                    "messages": messages,
                }
                if tracer is not None:
                    _trace(
                        tracer,
                        "finishSpan",
                        span_id,
                        {
                            "status": "unknown",
                            "output": {},
                            "messages": messages,
                            "attributes": {"missingInputs": missing},
                        },
                    )
                continue

            if kind in ("result", "component"):
                validations = _collect_nested_validations(inputs)
                status = status_from_validations(validations) if validations else "pass"
                node_result = {
                    "node": node,
                    "inputs": inputs,
                    "outputs": _copy_own_record(inputs),
                    "validations": validations,
                    "status": status,
                    "messages": [],
                }
                node_results[_prop(node, "id")] = node_result
                if tracer is not None:
                    for validation in validations:
                        _trace(tracer, "event", span_id, "validation.emitted", validation)
                    _trace(
                        tracer,
                        "finishSpan",
                        span_id,
                        {"status": status, "output": node_result["outputs"], "validations": validations},
                    )
                continue

            formula_definitions = _own(compiled, "formulaDefinitions")
            formula_info = None
            if _js.truthy(formula_definitions):
                if not isinstance(formula_definitions, dict):
                    raise _js.JsTypeError(
                        "Method Map.prototype.get called on incompatible receiver "
                        + _js.to_str(formula_definitions)
                    )
                formula_info = formula_definitions.get(_prop(node, "formulaId"))
            definition = _own(formula_info, "definition")
            if definition is None:
                definition = _fallback_formula(_prop(node, "formulaId"))
            if tracer is not None:
                _trace(
                    tracer,
                    "event",
                    span_id,
                    "definition.loaded",
                    _definition_attributes(definition, node),
                )
            trace_context = None
            if tracer is not None:
                trace_context = _trace(tracer, "childContext", span_id)
            result = _call_calculate(
                definition,
                inputs,
                {
                    "template": template,
                    "node": node,
                    "nodeResults": node_results,
                    "trace": trace_context,
                    "metadata": context_metadata,
                },
            )
            outputs = _nullish(_own(result, "outputs"), {})
            validations = []
            direct_validations = _own(result, "validations")
            if isinstance(direct_validations, list):
                validations.extend(direct_validations)
            validations.extend(_collect_nested_validations(outputs))
            status = _own(result, "status")
            if status is None:
                status = status_from_validations(validations)
            calculation = build_calculation_evidence(
                {
                    "definition": definition,
                    "inputs": inputs,
                    "outputs": outputs,
                    "calculation": _own(result, "calculation"),
                }
            )
            node_result = {
                "node": node,
                "definition": definition,
                "inputs": inputs,
                "outputs": outputs,
                "validations": validations,
                "status": status,
                "messages": _nullish(_own(result, "messages"), []),
            }
            if isinstance(result, dict) and "details" in result:
                node_result["details"] = result["details"]
            node_result["calculation"] = calculation
            node_results[_prop(node, "id")] = node_result
            if tracer is not None:
                for validation in validations:
                    _trace(tracer, "event", span_id, "validation.emitted", validation)
                if _js.truthy(calculation):
                    _trace(tracer, "event", span_id, "calculation.evaluated", calculation)
                _trace(
                    tracer,
                    "finishSpan",
                    span_id,
                    {
                        "status": status,
                        "output": outputs,
                        "calculation": calculation,
                        "validations": validations,
                        "messages": node_result["messages"],
                        "attributes": _definition_attributes(definition, node),
                    },
                )
        except Exception as raw_error:  # noqa: BLE001 - mirrors the per-node JavaScript catch
            error = _as_js_error(raw_error)
            node_identifier = _prop(node, "id")
            message = _error_message(error)
            errors.append(f"{_primitive_str(_defined(node_identifier))}: {message}")
            node_results[node_identifier] = {
                "node": node,
                "inputs": {},
                "outputs": {},
                "validations": [],
                "status": "error",
                "messages": [message],
                "error": error,
            }
            if _js.truthy(span_id):
                _trace(tracer, "finishSpan", span_id, {"status": "error", "error": error, "messages": [message]})
            elif tracer is not None:
                error_span_id = _trace(
                    tracer,
                    "startSpan",
                    {
                        "name": _prop(node, "title"),
                        "kind": f"node.{_primitive_str(_nullish(_prop(node, 'kind'), _UNDEFINED))}",
                        "nodeId": node_identifier,
                        "attributes": _node_trace_attributes(node, index),
                    },
                )
                if _js.truthy(error_span_id):
                    _trace(
                        tracer,
                        "finishSpan",
                        error_span_id,
                        {"status": "error", "error": error, "messages": [message]},
                    )

    result_statuses = []
    for node_id in order:
        status = _own(node_results.get(node_id), "status")
        result_statuses.append("unknown" if status is None else status)
    graph_status = "error" if errors else worst_status(result_statuses, "pass")
    return {
        "template": template,
        "inputState": input_state,
        "nodeResults": node_results,
        "status": graph_status,
        "errors": errors,
    }


# ---------------------------------------------------------------------------
# Strict evaluator
# ---------------------------------------------------------------------------

STRICT_MAX_DEPTH = 300
STRICT_MAX_NODES = 20_000
STRICT_MAX_ARRAY_LENGTH = 10_000
STRICT_MAX_PROPERTIES = 10_000
STRICT_MAX_DIAGNOSTICS = 64
STRICT_MAX_DIAGNOSTIC_LENGTH = 192
STRICT_MAX_PATH_LENGTH = 256
STRICT_CONTEXT_RESULT_LIMIT = 256
STRICT_BOUNDARY_MESSAGE = "calculation graph evaluation failed at the strict package boundary."
STRICT_OUTPUT_BOUNDARY_MESSAGE = "Runtime output contains an unsupported data boundary."
STRICT_INPUT_BOUNDARY_MESSAGE = "Runtime input contains an unsupported data boundary."
STRICT_INPUT_CONDITION_MESSAGE = "Runtime input condition could not be resolved."
STRICT_INPUT_GROUP_MESSAGE = "Runtime input group could not be resolved."
STRICT_FORMULA_FAILURE_MESSAGE = "Formula execution failed."
STRICT_STATUS_FAILURE_MESSAGE = "Formula returned an unsupported status."
_STRICT_FAIL = object()


def _strict_empty_record() -> dict[str, Any]:
    return {}


def _strict_empty_array() -> list[Any]:
    return []


def _strict_replacement_calculation() -> dict[str, Any]:
    return {"numericExpression": "", "steps": [], "notes": [], "answerLevel": None}


def _strict_field(value: Any, key: Any, enumerable: bool = False) -> tuple[bool, bool, Any]:
    """``strictOwnField`` → ``(safe, exists, value)``."""
    if isinstance(value, dict):
        if key in value:
            return True, True, value[key]
        return True, False, None
    if isinstance(value, list):
        if key == "length":
            return (False, True, None) if enumerable else (True, True, len(value))
        if _is_canonical_index(key) and int(key) < len(value):
            return True, True, value[int(key)]
        return True, False, None
    return True, False, None


def _strict_container_kind(value: Any, allow_custom_prototype: bool = False) -> str | None:
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    if (
        allow_custom_prototype
        and value is not None
        and not isinstance(value, (bool, int, float, str))
        and not callable(value)
    ):
        return "object"
    return None


def _strict_clone_internal(
    value: Any, state: dict[str, Any], depth: int, allow_undefined: bool, allow_infinity: bool
) -> Any:
    if value is None:
        return None
    if value is _UNDEFINED:
        return None if allow_undefined else _STRICT_FAIL
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value if _utf16_len(value) <= 16_384 else _STRICT_FAIL
    if _js.is_number(value):
        if isinstance(value, float):
            if value != value:
                return _STRICT_FAIL
            if math.isinf(value) and not allow_infinity:
                return _STRICT_FAIL
        return value
    if not isinstance(value, (dict, list)):
        return _STRICT_FAIL
    if depth > STRICT_MAX_DEPTH or state["nodes"] >= STRICT_MAX_NODES:
        return _STRICT_FAIL
    identity = id(value)
    if identity in state["active"]:
        return _STRICT_FAIL
    key_count = len(value) + 1 if isinstance(value, list) else len(value)
    if key_count > STRICT_MAX_PROPERTIES:
        return _STRICT_FAIL

    state["nodes"] += 1
    state["active"].add(identity)
    try:
        if isinstance(value, list):
            if len(value) > STRICT_MAX_ARRAY_LENGTH:
                return _STRICT_FAIL
            clone_list: list[Any] = []
            for item in value:
                child = _strict_clone_internal(
                    item, state, depth + 1, allow_undefined, allow_infinity
                )
                if child is _STRICT_FAIL:
                    return _STRICT_FAIL
                clone_list.append(child)
            return clone_list
        if not all(isinstance(key, str) for key in value):
            return _STRICT_FAIL
        clone: dict[str, Any] = {}
        for key in _js.object_keys(value):
            child = _strict_clone_internal(
                value[key], state, depth + 1, allow_undefined, allow_infinity
            )
            if child is _STRICT_FAIL:
                return _STRICT_FAIL
            clone[key] = child
        return clone
    finally:
        state["active"].discard(identity)


def _strict_clone_value(
    value: Any, allow_undefined: bool = True, allow_infinity: bool = True
) -> tuple[bool, Any]:
    try:
        clone = _strict_clone_internal(
            value, {"active": set(), "nodes": 0}, 0, allow_undefined, allow_infinity
        )
    except Exception:  # noqa: BLE001 - JavaScript returns a failed clone on any throw
        return False, None
    if clone is _STRICT_FAIL:
        return False, None
    return True, clone


def _object_is(left: Any, right: Any) -> bool:
    if _js.is_number(left) and _js.is_number(right):
        if left != left and right != right:
            return True
        if left != right:
            return False
        if left == 0:
            return math.copysign(1.0, left) == math.copysign(1.0, right)
        return True
    if isinstance(left, bool) or isinstance(right, bool):
        return left is right
    if isinstance(left, str) and isinstance(right, str):
        return left == right
    if left is None or right is None:
        return left is right
    if _js.is_number(left) or _js.is_number(right) or isinstance(left, str) or isinstance(right, str):
        return False
    return left is right


def _strict_exact_data_match(
    actual: Any, expected: Any, state: dict[str, dict[int, Any]] | None = None, depth: int = 0
) -> bool:
    if _object_is(actual, expected):
        return True
    if depth > STRICT_MAX_DEPTH:
        return False
    if actual is None or expected is None or _js.typeof(actual) != _js.typeof(expected):
        return False
    if _js.typeof(actual) != "object":
        return False
    actual_array = isinstance(actual, list)
    if actual_array != isinstance(expected, list):
        return False
    if not isinstance(actual, (dict, list)) or not isinstance(expected, (dict, list)):
        return False
    pair_state = state if state is not None else {"a2e": {}, "e2a": {}}
    if id(actual) in pair_state["a2e"]:
        return pair_state["a2e"][id(actual)] is expected
    if id(expected) in pair_state["e2a"]:
        return False
    pair_state["a2e"][id(actual)] = expected
    pair_state["e2a"][id(expected)] = actual
    if actual_array:
        if len(actual) != len(expected):
            return False
        return all(
            _strict_exact_data_match(left, right, pair_state, depth + 1)
            for left, right in zip(actual, expected, strict=True)
        )
    if len(actual) != len(expected):
        return False
    for key in actual:
        if key not in expected:
            return False
        if not _strict_exact_data_match(actual[key], expected[key], pair_state, depth + 1):
            return False
    return True


def _strict_same_keys(actual: Any, expected: Any) -> bool:
    if not isinstance(actual, (list, tuple)) or not isinstance(expected, (list, tuple)):
        return False
    if len(actual) != len(expected):
        return False
    return all(left == right for left, right in zip(actual, expected, strict=True))


def _strict_own_keys(value: Any) -> list[Any]:
    if isinstance(value, dict):
        if all(isinstance(key, str) for key in value):
            return _js.object_keys(value)
        return list(value)
    if isinstance(value, list):
        return [*(str(index) for index in range(len(value))), "length"]
    return []


def _strict_capture_definition(
    raw: Any, formula_id: Any, expected_authority: Any, capsule_formula: Any
) -> dict[str, Any] | None:
    if (
        _strict_container_kind(raw) != "object"
        or _strict_container_kind(expected_authority) != "object"
        or _strict_container_kind(capsule_formula) != "object"
    ):
        return None
    keys = _strict_own_keys(raw)
    expected_keys = _own(expected_authority, "keys")
    expected_metadata = _own(expected_authority, "metadata")
    if not _strict_same_keys(keys, expected_keys):
        return None
    calculate = None
    for key in keys:
        if not isinstance(key, str):
            return None
        safe, exists, value = _strict_field(raw, key, True)
        if not safe or not exists:
            return None
        if key == "calculate":
            if not callable(value):
                return None
            calculate = value
            continue
        expected_safe, expected_exists, expected_value = _strict_field(expected_metadata, key, True)
        if (
            not expected_safe
            or not expected_exists
            or not _strict_exact_data_match(value, expected_value)
        ):
            return None
    if calculate is None or _own(expected_metadata, "id") != formula_id:
        return None
    return {
        "calculate": calculate,
        "metadata": _own(capsule_formula, "metadata"),
        "contractRecord": _own(capsule_formula, "contractRecord"),
        "acceptCalculation": calculate is _own(expected_authority, "calculate"),
    }


def _strict_authority_state(compiled: Any) -> dict[str, Any] | None:
    authority = get_compiled_authority(compiled)
    if (
        not isinstance(authority, dict)
        or authority.get("mode") != "strict"
        or authority.get("valid") is not True
        or _strict_container_kind(authority.get("capsule")) != "object"
    ):
        return None
    if (
        authority.get("plan") is not _own(compiled, "plan")
        or authority.get("template") is not _own(compiled, "template")
        or authority.get("order") is not _own(compiled, "order")
        or authority.get("formulaDefinitions") is not _own(compiled, "formulaDefinitions")
        or authority.get("diagnostics") is not _own(compiled, "diagnostics")
    ):
        return None
    if type(compiled) is not authority.get("rootPrototype"):
        return None
    root_keys = _strict_own_keys(compiled)
    if not _strict_same_keys(root_keys, authority.get("rootKeys")):
        return None
    root_descriptors = authority.get("rootDescriptors")
    if isinstance(root_descriptors, dict):
        for key in root_keys:
            if not root_descriptors.get(key):
                return None

    snapshot = authority.get("staticSnapshot")
    if (
        not _js.truthy(snapshot)
        or not _strict_exact_data_match(authority.get("plan"), _own(snapshot, "plan"))
        or not _strict_exact_data_match(authority.get("template"), _own(snapshot, "template"))
        or not _strict_exact_data_match(authority.get("order"), _own(snapshot, "order"))
        or not _strict_exact_data_match(authority.get("diagnostics"), _own(snapshot, "diagnostics"))
    ):
        return None

    formula_map = authority.get("formulaDefinitions")
    formula_entries = authority.get("formulaEntries")
    if not isinstance(formula_map, dict) or not isinstance(formula_entries, dict):
        return None
    if len(formula_map) != len(formula_entries):
        return None

    formula_runtimes: dict[Any, Any] = {}
    for formula_id, expected in formula_entries.items():
        if formula_id not in formula_map:
            return None
        current = formula_map[formula_id]
        if _strict_container_kind(current) != "object":
            return None
        current_keys = _strict_own_keys(current)
        if not _strict_same_keys(current_keys, _own(expected, "entryKeys")):
            return None
        metadata = current.get("metadata", _UNDEFINED)
        contract_record = current.get("contractRecord", _UNDEFINED)
        if (
            metadata is _UNDEFINED
            or metadata is not _own(expected, "metadata")
            or contract_record is _UNDEFINED
            or contract_record is not _own(expected, "contractRecord")
            or "definition" not in current
        ):
            return None
        runtime = _strict_capture_definition(
            current["definition"],
            formula_id,
            _own(expected, "definitionAuthority"),
            _own(expected, "capsule"),
        )
        if not runtime:
            return None
        formula_runtimes[formula_id] = runtime
    return {"authority": authority, "formulaRuntimes": formula_runtimes}


def _strict_bound_string(value: Any, fallback: Any) -> Any:
    if not isinstance(value, str):
        return fallback
    if _utf16_len(value) <= STRICT_MAX_DIAGNOSTIC_LENGTH:
        return value
    return _utf16_slice(value, STRICT_MAX_DIAGNOSTIC_LENGTH)


def _utf16_slice(text: str, limit: int) -> str:
    encoded = text.encode("utf-16-le", "surrogatepass")[: limit * 2]
    return encoded.decode("utf-16-le", "surrogatepass")


def _strict_frozen_strings(values: list[Any]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in values:
        if len(result) >= STRICT_MAX_DIAGNOSTICS:
            break
        bounded = _strict_bound_string(value, None)
        if bounded is None or bounded in seen:
            continue
        seen.add(bounded)
        result.append(bounded)
    return result


def _strict_rejected_evaluation(message: str = STRICT_BOUNDARY_MESSAGE) -> dict[str, Any]:
    return {
        "template": None,
        "inputState": {},
        "nodeResults": {},
        "status": "error",
        "errors": _strict_frozen_strings([message]),
    }


def _strict_read_caller_own(record: Any, key: Any) -> tuple[bool, bool, Any]:
    if not isinstance(record, (dict, list)):
        return True, False, None
    return _strict_field(record, key)


def _strict_option_value(options: Any, key: str) -> Any:
    if _strict_container_kind(options, True) != "object":
        return None
    if isinstance(options, dict):
        return options.get(key)
    return None


def _strict_tracer_fields(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    try:
        return dict(vars(raw))
    except TypeError:
        return {}


def _strict_capture_tracer(raw: Any) -> dict[str, Any] | None:
    if _strict_container_kind(raw, True) != "object":
        return None
    fields = _strict_tracer_fields(raw)
    tracer: dict[str, Any] = {"receiver": raw, "rootSpanId": "strict-root"}
    if "rootSpanId" in fields:
        root = fields["rootSpanId"]
        if root is None or isinstance(root, str) or _js.is_number(root):
            tracer["rootSpanId"] = root
    for key in ("startSpan", "event", "finishSpan", "childContext"):
        value = fields.get(key)
        if callable(value):
            tracer[key] = value
    return tracer


def _strict_trace_payload(value: Any) -> Any:
    ok, clone = _strict_clone_value(value)
    return clone if ok else {}


def _strict_tracer_call(tracer: Any, method: str, args: list[Any]) -> None:
    callback = tracer.get(method) if isinstance(tracer, dict) else None
    if not callable(callback):
        return
    try:
        callback(*args)
    except Exception:  # noqa: BLE001,S110 - tracing never changes strict execution
        pass


def _strict_trace_event(tracer: Any, span_id: Any, name: Any, payload: Any) -> None:
    if tracer is None:
        return
    _strict_tracer_call(tracer, "event", [span_id, name, _strict_trace_payload(payload)])


def _strict_trace_start(
    tracer: Any, node: Any, index: int, inputs: Any = _UNDEFINED, dependencies: Any = None
) -> str:
    node_id = _own(node, "id")
    span_id = f"strict:{index}:{_js.to_str('node' if node_id is None else node_id)}"
    if tracer is None:
        return span_id
    title = _own(node, "title")
    kind = _own(node, "kind")
    payload: dict[str, Any] = {
        "name": title if title is not None else (node_id if node_id is not None else "node"),
        "kind": f"node.{_js.to_str('unknown' if kind is None else kind)}",
        "nodeId": node_id,
        "attributes": _node_trace_attributes(node, index, dependencies),
    }
    if inputs is not _UNDEFINED:
        payload["input"] = inputs
    _strict_tracer_call(tracer, "startSpan", [_strict_trace_payload(payload)])
    return span_id


def _strict_trace_finish(tracer: Any, span_id: Any, payload: Any) -> None:
    if tracer is None:
        return
    _strict_tracer_call(tracer, "finishSpan", [span_id, _strict_trace_payload(payload)])


def _strict_formula_trace(tracer: Any, span_id: Any) -> dict[str, Any]:
    if tracer is not None:
        _strict_tracer_call(tracer, "childContext", [span_id])

    def strict_formula_trace_event(name: Any = None, payload: Any = None) -> None:
        safe_name = (
            _strict_bound_string(name, "formula.event") if isinstance(name, str) else "formula.event"
        )
        _strict_trace_event(tracer, span_id, safe_name, {} if payload is None else payload)

    return {"event": strict_formula_trace_event}


def _strict_call_output_validator(outputs: Any, descriptors: Any, condition_context: Any) -> Any:
    try:
        return validate_runtime_output_map(
            outputs, descriptors, {"conditionContext": condition_context}
        )
    except Exception:  # noqa: BLE001 - a throwing validator is a boundary failure
        return None


def _strict_call_input_validator(inputs: Any, descriptors: Any, condition_context: Any) -> Any:
    try:
        return validate_runtime_input_map(
            inputs, descriptors, {"conditionContext": condition_context}
        )
    except Exception:  # noqa: BLE001 - a throwing validator is a boundary failure
        return None


def _strict_formula_input_validation_candidate(
    inputs: Any, descriptors: Any
) -> tuple[dict[str, Any], set[Any], set[Any]]:
    candidate: dict[str, Any] = {}
    raw_quantity_ports: set[Any] = set()
    false_quantity_ports: set[Any] = set()
    for key in _keys({} if inputs is None else inputs):
        value = _own(inputs, key)
        descriptor = _own(descriptors, key)
        if _own(descriptor, "type") == "quantity" and (_js.is_number(value) or value is False):
            candidate[key] = {
                "type": "quantity",
                "kind": _own(descriptor, "kind"),
                "value": 0 if value is False else value,
                "unit": _own(descriptor, "unit"),
                "displayUnit": _own(descriptor, "unit"),
                "pressureReference": _own(descriptor, "pressureReference"),
            }
            raw_quantity_ports.add(key)
            if value is False:
                false_quantity_ports.add(key)
        else:
            candidate[key] = value
    return candidate, raw_quantity_ports, false_quantity_ports


def _strict_validated_formula_inputs(
    value: Any, raw_quantity_ports: set[Any], false_quantity_ports: set[Any]
) -> dict[str, Any]:
    inputs: dict[str, Any] = {}
    for key in _keys({} if value is None else value):
        validated = _own(value, key)
        accepted = validated
        if key in raw_quantity_ports:
            accepted = False if key in false_quantity_ports else _own(validated, "value")
        inputs[key] = accepted
    return inputs


def _strict_consumable_status(status: Any) -> bool:
    return isinstance(status, str) and status in ("pass", "info", "warning", "fail")


def _strict_known_status(status: Any) -> bool:
    return _strict_consumable_status(status) or (
        isinstance(status, str) and status in ("error", "unknown")
    )


_STRICT_STATUS_RANK = {"error": 6, "fail": 5, "warning": 4, "unknown": 3, "pass": 2, "info": 1}


def _strict_status_rank(status: Any) -> int:
    return _STRICT_STATUS_RANK.get(status, -1) if isinstance(status, str) else -1


def _strict_worst_status(statuses: list[Any], fallback: Any = "pass") -> Any:
    selected = fallback
    for status in statuses:
        if _strict_status_rank(status) > _strict_status_rank(selected):
            selected = status
    return selected


def _unknown_fact(**extra: Any) -> dict[str, Any]:
    return {
        "state": "unresolved",
        "available": False,
        "comparisonKnown": False,
        "comparisonValue": _UNDEFINED,
        **extra,
    }


def _absent_fact(**extra: Any) -> dict[str, Any]:
    return {
        "state": "absent",
        "available": False,
        "comparisonKnown": False,
        "comparisonValue": _UNDEFINED,
        **extra,
    }


def _strict_condition_projection(value: Any) -> tuple[bool, Any]:
    if value is _UNDEFINED:
        return False, _UNDEFINED
    if value is None or isinstance(value, (bool, str)):
        return True, value
    if _js.is_number(value):
        return (False, _UNDEFINED) if value != value else (True, value)
    if _strict_container_kind(value) != "object":
        return False, _UNDEFINED
    if "type" not in value or "value" not in value:
        return False, _UNDEFINED
    value_type = value["type"]
    scalar = value["value"]
    if value_type in ("number", "quantity") and _js.is_number(scalar) and scalar == scalar:
        return True, scalar
    if value_type == "text" and isinstance(scalar, str):
        return True, scalar
    if value_type == "boolean" and isinstance(scalar, bool):
        return True, scalar
    return False, _UNDEFINED


def _strict_condition_references(
    condition: Any, target: list[Any] | None = None, seen: set[Any] | None = None, depth: int = 0
) -> list[Any] | None:
    target = [] if target is None else target
    seen = set() if seen is None else seen
    if depth > 64 or _strict_container_kind(condition) != "object":
        return None
    keys = _strict_own_keys(condition)
    if len(keys) != 1 or not isinstance(keys[0], str):
        return None
    operator = keys[0]
    operand = condition[operator]
    if operator in ("all", "any"):
        if _strict_container_kind(operand) != "array":
            return None
        for item in operand:
            if _strict_condition_references(item, target, seen, depth + 1) is None:
                return None
        return target
    if operator == "not":
        return _strict_condition_references(operand, target, seen, depth + 1)
    if operator in ("present", "absent"):
        if isinstance(operand, str) and operand not in seen:
            seen.add(operand)
            target.append(operand)
        return target
    if operator not in ("equals", "notEquals", "in", "notIn"):
        return None
    if _strict_container_kind(operand) != "object":
        return None
    key = operand.get("key", _UNDEFINED)
    if not isinstance(key, str):
        return None
    if key not in seen:
        seen.add(key)
        target.append(key)
    return target


def _context_value(fact: dict[str, Any]) -> Any:
    if fact.get("state") == "present" and fact.get("comparisonKnown") is True:
        return fact.get("comparisonValue", _UNDEFINED)
    return _UNDEFINED


def _export_context(context: dict[str, Any], undefined: Any = _UNDEFINED) -> dict[str, Any]:
    """Hand a condition context to another module with its own spelling of ``undefined``.

    ``graph_port_contracts.evaluate_condition`` keeps JavaScript ``undefined`` as its ``_UNDEF``
    sentinel (a key present with ``undefined`` still counts as present). The runtime
    validators accept only JSON values; for them an ``undefined`` key is omitted, which reads
    as unresolved exactly like the JavaScript ``undefined`` (``None`` would read as ``null``).
    """
    if undefined is _UNDEFINED:
        return {key: value for key, value in context.items() if value is not _UNDEFINED}
    return {key: (undefined if value is _UNDEFINED else value) for key, value in context.items()}


def _strict_condition_context(condition: Any, fact_for: Any) -> dict[str, Any] | None:
    references = _strict_condition_references(condition)
    if references is None:
        return None
    context: dict[str, Any] = {}
    for reference in references:
        fact = fact_for(reference)
        if not fact or fact.get("state") == "absent":
            continue
        context[reference] = _context_value(fact)
    return context


def _strict_condition_outcome(condition: Any, fact_for: Any) -> str:
    if condition is None:
        return "true"
    context = _strict_condition_context(condition, fact_for)
    if context is None:
        return "unresolved"
    try:
        result = evaluate_condition(condition, _export_context(context, _PORT_UNDEFINED))
    except Exception:  # noqa: BLE001 - JavaScript treats a throw as unresolved
        return "unresolved"
    outcome = _own(result, "outcome")
    return outcome if outcome in ("true", "false", "unresolved") else "unresolved"


def _strict_build_incoming_map(template: Any) -> dict[Any, dict[str, Any]]:
    incoming: dict[Any, dict[str, Any]] = {}
    edges = _own(template, "edges")
    for edge in edges if isinstance(edges, list) else []:
        target = _own(edge, "target")
        port = _own(edge, "targetPort")
        entry = incoming.get(target)
        if not entry:
            entry = {"byPort": {}, "ports": []}
            incoming[target] = entry
        entry["byPort"][port] = edge
        entry["ports"].append(port)
    return incoming


def _strict_dependency_fact(edge: Any, node_results: dict[Any, Any]) -> dict[str, Any]:
    source_node_id = _own(edge, "source")
    source_result = node_results.get(source_node_id)
    source_status = _nullish(_own(source_result, "status"), "unknown")
    dependency = {
        "edgeId": _own(edge, "id"),
        "sourceNodeId": source_node_id,
        "sourcePort": _own(edge, "sourcePort"),
        "targetPort": _own(edge, "targetPort"),
        "sourceStatus": source_status,
        "resolved": False,
    }
    if not _strict_consumable_status(source_status):
        return {"fact": _unknown_fact(), "dependency": dependency}
    outputs = _own(source_result, "outputs")
    safe, exists, output = _strict_field(outputs, _own(edge, "sourcePort"), True)
    if not safe or not exists or output is None:
        return {"fact": _absent_fact(), "dependency": dependency}
    ok, clone = _strict_clone_value(output)
    if not ok:
        return {"fact": _unknown_fact(), "dependency": dependency}
    known, comparison = _strict_condition_projection(clone)
    dependency["resolved"] = True
    return {
        "fact": {
            "state": "present",
            "available": True,
            "value": clone,
            "comparisonKnown": known,
            "comparisonValue": comparison,
        },
        "dependency": dependency,
    }


def _strict_resolve_inputs(
    node: Any,
    input_descriptors: Any,
    input_groups: Any,
    incoming_entry: Any,
    node_results: dict[Any, Any],
) -> dict[str, Any]:
    port_ids = _keys({} if input_descriptors is None else input_descriptors)
    cache: dict[Any, Any] = {}
    direct_cache: dict[Any, Any] = {}
    visiting: set[Any] = set()
    dependencies: list[Any] = []
    parameters = _own(node, "parameters")

    def direct_fact(port_id: Any) -> dict[str, Any]:
        if port_id in direct_cache:
            return direct_cache[port_id]
        edge = incoming_entry["byPort"].get(port_id) if incoming_entry else None
        if edge:
            resolved = _strict_dependency_fact(edge, node_results)
            dependencies.append(resolved["dependency"])
            result = {"exists": True, "fact": resolved["fact"]}
            direct_cache[port_id] = result
            return result
        safe, exists, value = _strict_field(parameters, port_id, True)
        if not safe:
            result = {"exists": True, "fact": _unknown_fact()}
            direct_cache[port_id] = result
            return result
        if exists:
            known, comparison = _strict_condition_projection(value)
            if value is None:
                result = {
                    "exists": True,
                    "fact": {
                        "state": "present",
                        "available": False,
                        "comparisonKnown": known,
                        "comparisonValue": comparison,
                    },
                }
                direct_cache[port_id] = result
                return result
            ok, clone = _strict_clone_value(value)
            result = {
                "exists": True,
                "fact": {
                    "state": "present",
                    "available": True,
                    "value": clone,
                    "comparisonKnown": known,
                    "comparisonValue": comparison,
                }
                if ok
                else {
                    "state": "present",
                    "available": False,
                    "comparisonKnown": False,
                    "comparisonValue": _UNDEFINED,
                },
            }
            direct_cache[port_id] = result
            return result
        result = {"exists": False, "fact": None}
        direct_cache[port_id] = result
        return result

    def condition_fact(port_id: Any, owner_port: Any = None) -> dict[str, Any]:
        direct = direct_fact(port_id)
        if direct["exists"]:
            return direct["fact"]
        if not _has(input_descriptors, port_id):
            return _absent_fact()
        if owner_port == port_id and port_id in visiting:
            return _absent_fact()
        if port_id in visiting:
            return _unknown_fact()
        return resolve_port(port_id)

    def resolve_port(port_id: Any) -> dict[str, Any]:
        if port_id in cache:
            return cache[port_id]
        if port_id in visiting:
            return _unknown_fact()
        visiting.add(port_id)
        try:
            descriptor = _own(input_descriptors, port_id)
            if not _js.truthy(descriptor):
                result = _absent_fact()
            else:
                condition = _own(descriptor, "when")
                applicability = (
                    "true"
                    if condition is None
                    else _strict_condition_outcome(
                        condition, lambda reference: condition_fact(reference, port_id)
                    )
                )
                if applicability == "false":
                    result = _absent_fact(inapplicable=True)
                elif applicability == "unresolved":
                    result = _unknown_fact(conditionUnresolved=True)
                else:
                    direct = direct_fact(port_id)
                    if direct["exists"]:
                        result = direct["fact"]
                    else:
                        result = _resolve_default(_own(descriptor, "default"))
        finally:
            visiting.discard(port_id)
        cache[port_id] = result
        return result

    def _resolve_default(default_spec: Any) -> dict[str, Any]:
        if default_spec is None:
            return _absent_fact()
        default_kind = _own(default_spec, "kind")
        if default_kind == "literal":
            raw = default_spec.get("value", _UNDEFINED) if isinstance(default_spec, dict) else _UNDEFINED
            ok, clone = _strict_clone_value(raw)
            known, comparison = _strict_condition_projection(raw)
            if ok:
                return {
                    "state": "present",
                    "available": True,
                    "value": clone,
                    "comparisonKnown": known,
                    "comparisonValue": comparison,
                }
            return _unknown_fact()
        if default_kind == "copy":
            source_port = _own(default_spec, "from")
            source = resolve_port(source_port) if isinstance(source_port, str) else None
            if source and source.get("state") == "present" and source.get("available") is True:
                ok, clone = _strict_clone_value(source.get("value"))
                if ok:
                    return {
                        "state": "present",
                        "available": True,
                        "value": clone,
                        "comparisonKnown": source.get("comparisonKnown") is True,
                        "comparisonValue": source.get("comparisonValue", _UNDEFINED),
                    }
                return _unknown_fact()
            if source and source.get("state") == "absent":
                return _absent_fact()
            return _unknown_fact()
        return _unknown_fact()

    resolutions: dict[Any, Any] = {}
    for port_id in port_ids:
        resolutions[port_id] = resolve_port(port_id)

    grouped_ports: set[Any] = set()
    group_blocked = False
    condition_blocked = False
    for port_id in port_ids:
        resolution = resolutions.get(port_id)
        if resolution and resolution.get("conditionUnresolved") is True:
            condition_blocked = True
    groups = input_groups if isinstance(input_groups, list) else []
    for group in groups:
        alternatives = _own(group, "alternatives")
        if not isinstance(alternatives, list):
            group_blocked = True
            continue
        for alternative in alternatives:
            try:
                grouped_ports.add(alternative)
            except TypeError:
                grouped_ports.add(id(alternative))
        when = _own(group, "when")
        applicability = (
            "true"
            if when is None
            else _strict_condition_outcome(when, lambda reference: condition_fact(reference))
        )
        if applicability == "false":
            continue
        if applicability == "unresolved":
            group_blocked = True
            continue
        present = 0
        absent = 0
        unresolved_indexes: list[int] = []
        present_indexes: list[int] = []
        for index, alternative in enumerate(alternatives):
            resolution = resolutions.get(alternative) if isinstance(alternative, str) else None
            if resolution is None:
                resolution = resolve_port(alternative)
            if resolution.get("state") == "unresolved":
                unresolved_indexes.append(index)
            elif resolution.get("state") == "present" and resolution.get("available") is True:
                present += 1
                present_indexes.append(index)
            else:
                absent += 1
        kind = _own(group, "kind")
        if kind == "allOf":
            if absent > 0 or unresolved_indexes:
                group_blocked = True
        elif kind == "oneOf":
            if present != 1 or unresolved_indexes:
                group_blocked = True
        elif kind == "atLeastOne":
            if present == 0:
                group_blocked = True
            elif _own(group, "resolution") == "first-present":
                selected = present_indexes[0]
                if any(index < selected for index in unresolved_indexes):
                    group_blocked = True
        else:
            group_blocked = True

    missing: list[Any] = []
    inputs: dict[str, Any] = {}
    for port_id in port_ids:
        resolution = resolutions.get(port_id) or {}
        descriptor = _own(input_descriptors, port_id)
        if resolution.get("available") is True:
            inputs[port_id] = resolution.get("value")
        if (
            port_id not in grouped_ports
            and resolution.get("inapplicable") is not True
            and _own(descriptor, "required") is not False
            and not (resolution.get("state") == "present" and resolution.get("available") is True)
        ):
            missing.append(port_id)

    condition_context: dict[str, Any] = {}
    for port_id in port_ids:
        fact = resolutions.get(port_id)
        if not fact or fact.get("state") == "absent":
            continue
        condition_context[port_id] = _context_value(fact)
    inputs_ok, frozen_inputs = _strict_clone_value(inputs)
    dependencies_ok, frozen_dependencies = _strict_clone_value(dependencies)
    return {
        "inputs": frozen_inputs if inputs_ok else {},
        "dependencies": frozen_dependencies if dependencies_ok else [],
        "conditionContext": condition_context,
        "missing": missing,
        "conditionBlocked": condition_blocked,
        "groupBlocked": group_blocked,
    }


def _strict_normalize_validation_item(raw: Any) -> Any:
    ok, clone = _strict_clone_value(raw)
    if not ok or _strict_container_kind(clone) != "object":
        return None
    if "status" not in clone or _strict_status_rank(clone["status"]) < 0:
        return None
    return clone


def _strict_normalize_validations(raw: Any) -> tuple[bool, Any]:
    if raw is _UNDEFINED:
        return True, []
    ok, clone = _strict_clone_value(raw)
    if not ok or _strict_container_kind(clone) != "array":
        return False, None
    result: list[Any] = []
    for item in clone:
        if len(result) >= STRICT_MAX_DIAGNOSTICS:
            break
        normalized = _strict_normalize_validation_item(item)
        if not normalized:
            return False, None
        result.append(normalized)
    return True, result


def _strict_nested_validations(outputs: Any) -> list[Any]:
    result: list[Any] = []
    for key in _keys({} if outputs is None else outputs):
        value = _own(outputs, key)
        if _strict_container_kind(value) != "object":
            continue
        value_type = value.get("type")
        if value_type == "validation":
            item = _strict_normalize_validation_item(value)
            if item:
                result.append(item)
        elif value_type == "validationList":
            items = value.get("items")
            if not isinstance(items, list):
                continue
            for raw_item in items:
                item = _strict_normalize_validation_item(raw_item)
                if item:
                    result.append(item)
    return result


def _strict_validation_status(validations: list[Any]) -> Any:
    statuses = [_nullish(_own(validation, "status"), "error") for validation in validations]
    status = _strict_worst_status(statuses, "pass")
    return status if _strict_known_status(status) else "error"


def _strict_normalize_messages(raw: Any) -> tuple[bool, Any]:
    if raw is _UNDEFINED:
        return True, []
    ok, clone = _strict_clone_value(raw, allow_undefined=False, allow_infinity=False)
    if not ok or _strict_container_kind(clone) != "array":
        return False, None
    messages: list[str] = []
    for item in clone:
        if not isinstance(item, str):
            return False, None
        messages.append(item)
    return True, _strict_frozen_strings(messages)


def _strict_normalize_validator_diagnostics(raw: Any) -> list[dict[str, Any]]:
    diagnostics: list[dict[str, Any]] = []
    if not isinstance(raw, list):
        return diagnostics
    for item in raw:
        if len(diagnostics) >= STRICT_MAX_DIAGNOSTICS:
            break
        if _strict_container_kind(item) != "object":
            continue
        raw_path = item.get("path")
        diagnostics.append(
            {
                "code": _strict_bound_string(item.get("code"), "runtime-output-boundary"),
                "severity": "error",
                "message": _strict_bound_string(item.get("message"), STRICT_OUTPUT_BOUNDARY_MESSAGE),
                "path": _utf16_slice(raw_path, STRICT_MAX_PATH_LENGTH)
                if isinstance(raw_path, str)
                else "outputs",
            }
        )
    return diagnostics


def _strict_evidence_value(value: Any) -> dict[str, Any]:
    if _strict_container_kind(value) == "object":
        value_type = value.get("type")
        if value_type == "quantity":
            number = value.get("value", _UNDEFINED)
            unit = _nullish(_nullish(value.get("displayUnit"), value.get("unit")), None)
            return {
                "type": "quantity",
                "kind": value.get("kind"),
                "value": _defined(number),
                "unit": unit,
                "canonicalValue": _defined(number),
                "canonicalUnit": value.get("unit"),
                "text": f"{_primitive_str(number)} {'' if unit is None else _primitive_str(unit)}",
                "source": value.get("source"),
                "evidence": value.get("evidence"),
                "confidence": value.get("confidence"),
                "assumptionId": value.get("assumptionId"),
            }
        if value_type in ("number", "text", "boolean"):
            scalar = value.get("value", _UNDEFINED)
            return {
                "type": value_type,
                "value": _defined(scalar),
                "text": _primitive_str(scalar),
                "source": value.get("source"),
            }
        return {"type": "object", "value": value, "text": "[object]"}
    if isinstance(value, bool):
        return {"type": "boolean", "value": value, "text": "true" if value else "false"}
    if _js.is_number(value):
        return {"type": "number", "value": value, "text": _js.num_str(value)}
    if isinstance(value, str):
        return {"type": "text", "value": value, "text": value}
    return {"type": "object", "value": None, "text": "[object]"}


def _strict_build_evidence(
    definition: Any, contract: Any, inputs: Any, outputs: Any, calculation: Any
) -> Any:
    steps = _own(calculation, "steps") if _js.truthy(calculation) else None
    notes = _own(calculation, "notes") if _js.truthy(calculation) else None
    evidence: dict[str, Any] = {
        "schemaVersion": "fa.calc.calculation-evidence.v1",
        "definitionId": _own(definition, "id"),
        "title": _own(definition, "title"),
        "equation": _own(definition, "latex"),
        "substitutions": [],
        "numericExpression": _own(calculation, "numericExpression") if _js.truthy(calculation) else None,
        "steps": steps if isinstance(steps, list) else [],
        "results": [],
        "notes": notes if isinstance(notes, list) else [],
        "answerLevel": _own(calculation, "answerLevel") if _js.truthy(calculation) else None,
        "verification": None,
    }
    input_descriptors = _nullish(_own(contract, "inputs"), {})
    for key in _keys(input_descriptors):
        safe, exists, value = _strict_field(inputs, key, True)
        if not safe or not exists:
            continue
        evidence["substitutions"].append(
            {"name": key, "expected": _own(input_descriptors, key), **_strict_evidence_value(value)}
        )
    output_descriptors = _nullish(_own(contract, "outputs"), {})
    for key in _keys(output_descriptors):
        safe, exists, value = _strict_field(outputs, key, True)
        if not safe or not exists:
            continue
        evidence["results"].append(
            {"name": key, "expected": _own(output_descriptors, key), **_strict_evidence_value(value)}
        )
    try:
        verification = get_formula_verification(evidence["definitionId"])
        ok, clone = _strict_clone_value(verification)
        if ok:
            evidence["verification"] = clone
            if evidence["answerLevel"] is None:
                evidence["answerLevel"] = _own(clone, "level")
    except Exception:  # noqa: BLE001 - verification lookup failures leave it null
        evidence["verification"] = None
    ok, clone = _strict_clone_value(evidence)
    return clone if ok else None


def _strict_node_results_context(node_results: dict[Any, Any]) -> dict[str, Any]:
    context: dict[str, Any] = {}
    count = 0
    for node_id, result in node_results.items():
        if count >= STRICT_CONTEXT_RESULT_LIMIT:
            break
        projection = {
            "status": _nullish(_own(result, "status"), "unknown"),
            "inputs": _nullish(_own(result, "inputs"), {}),
            "outputs": _nullish(_own(result, "outputs"), {}),
            "validations": _nullish(_own(result, "validations"), []),
            "messages": _nullish(_own(result, "messages"), []),
            "calculation": _own(result, "calculation"),
        }
        ok, clone = _strict_clone_value(projection)
        if ok:
            context[node_id] = clone
            count += 1
    return context


def _strict_definition_trace(definition: Any, node: Any) -> dict[str, Any]:
    ok, source_ids = _strict_clone_value(_nullish(_own(definition, "sourceIds"), []))
    return {
        "definitionId": _own(definition, "id"),
        "formulaId": _own(node, "formulaId"),
        "domain": _own(definition, "domain"),
        "sourceIds": source_ids if ok else [],
        "latex": _own(definition, "latex"),
    }


def _strict_result_record(fields: dict[str, Any]) -> dict[str, Any]:
    ok, clone = _strict_clone_value(fields)
    if not ok:
        return {
            "node": {},
            "inputs": {},
            "outputs": {},
            "validations": [],
            "status": "error",
            "messages": _strict_frozen_strings([STRICT_BOUNDARY_MESSAGE]),
            "calculation": None,
        }
    return clone


def _strict_node_without_parameters(node: Any) -> dict[str, Any]:
    if _strict_container_kind(node) != "object":
        return {}
    sanitized: dict[str, Any] = {}
    for key in _strict_own_keys(node):
        if key == "parameters":
            sanitized[key] = {}
            continue
        ok, clone = _strict_clone_value(node[key])
        if not ok:
            return {}
        sanitized[key] = clone
    return sanitized


def _strict_unknown_result(node: Any, inputs: Any, messages: list[Any]) -> dict[str, Any]:
    return _strict_result_record(
        {
            "node": node,
            "inputs": inputs,
            "outputs": {},
            "validations": [],
            "status": "unknown",
            "messages": _strict_frozen_strings(messages),
            "calculation": None,
        }
    )


def _strict_error_result(node: Any, inputs: Any, messages: list[Any]) -> dict[str, Any]:
    return _strict_result_record(
        {
            "node": node,
            "inputs": inputs,
            "outputs": {},
            "validations": [],
            "status": "error",
            "messages": _strict_frozen_strings(messages),
            "calculation": None,
        }
    )


def _strict_resolution_messages(resolution: dict[str, Any]) -> list[str]:
    messages: list[str] = []
    if resolution["conditionBlocked"]:
        messages.append(STRICT_INPUT_CONDITION_MESSAGE)
    if resolution["groupBlocked"]:
        messages.append(STRICT_INPUT_GROUP_MESSAGE)
    if resolution["missing"]:
        messages.append(f"필수 입력이 없습니다: {_join(resolution['missing'])}")
    return messages


def _strict_input_provenance(metadata: Any) -> dict[str, Any]:
    provenance: dict[str, Any] = {
        "source": _nullish(_own(metadata, "source"), "template_default"),
        "evidence": _own(metadata, "evidence"),
        "confidence": _own(metadata, "confidence"),
        "assumptionId": _own(metadata, "assumptionId"),
        "policyId": _own(metadata, "policyId"),
    }
    for key in _PROVENANCE_KEYS:
        safe, exists, value = _strict_field(metadata, key, True)
        if safe and exists:
            provenance[key] = value
    return provenance


def _strict_input_field_to_value(field: Any, raw_value: Any, metadata: Any = None) -> Any:
    metadata = {} if metadata is None else metadata
    safe_metadata = _validate_input_field_metadata(
        metadata, _js.truthy(_own(field, "quantityKind"))
    )
    provenance = _strict_input_provenance(safe_metadata)
    quantity_kind = _own(field, "quantityKind")
    if isinstance(quantity_kind, str):
        submitted, display_unit, has_submitted_unit = _resolve_input_unit(field, safe_metadata)
        quantity_metadata: dict[str, Any] = {
            "displayUnit": display_unit,
            "displayProfileId": _own(safe_metadata, "displayProfileId"),
            "submittedUnitToken": submitted.get("token") if has_submitted_unit else None,
            "normalizedInputUnit": submitted.get("unit"),
            "unitSource": _nullish(_own(safe_metadata, "unitSource"), "explicit"),
            "unitSystemVersion": _own(safe_metadata, "unitSystemVersion"),
            **provenance,
        }
        if _has(field, "label"):
            quantity_metadata["label"] = _own(field, "label")
        return quantity(
            quantity_kind, _primitive_number(raw_value), submitted.get("unit"), quantity_metadata
        )
    value_type = _own(field, "valueType")
    if value_type == "boolean":
        return {"type": "boolean", "value": _js.truthy(_defined(raw_value)), **provenance}
    if value_type == "number":
        numeric = _primitive_number(raw_value)
        if not _js.is_finite(numeric):
            raise _js.JsTypeError("strict number input is invalid")
        return {"type": "number", "value": numeric, **provenance}
    if value_type == "object":
        ok, clone = _strict_clone_value(raw_value, allow_undefined=False, allow_infinity=True)
        if not ok:
            raise _js.JsTypeError("strict object input is invalid")
        return {"type": "object", "value": clone, **provenance}
    return {"type": "text", "value": _primitive_str(raw_value), **provenance}


def _strict_capture_caller_inputs(
    template: Any, input_state: Any, input_metadata: Any
) -> tuple[dict[str, Any], dict[str, Any]]:
    state: dict[str, Any] = {}
    metadata: dict[str, Any] = {}
    nodes = _own(template, "nodes")
    for node in nodes if isinstance(nodes, list) else []:
        if _own(node, "kind") != "input":
            continue
        fields = _own(node, "fields")
        for field in fields if isinstance(fields, list) else []:
            key = _state_key(_own(node, "id"), _own(field, "id"))
            safe, exists, supplied = _strict_read_caller_own(input_state, key)
            if safe and exists:
                ok, clone = _strict_clone_value(supplied)
                if ok:
                    state[key] = clone
            safe, exists, raw_metadata = _strict_read_caller_own(input_metadata, key)
            if safe and exists:
                ok, clone = _strict_clone_value(raw_metadata)
                if ok and _strict_container_kind(clone) == "object":
                    metadata[key] = clone
    return state, metadata


def _strict_input_metadata_for(raw_metadata: Any, key: Any) -> dict[str, Any]:
    safe, exists, value = _strict_read_caller_own(raw_metadata, key)
    if not safe or not exists or value is None:
        return {}
    ok, clone = _strict_clone_value(value)
    return clone if ok and _strict_container_kind(clone) == "object" else {}


def _strict_output_port_map(plan_node: Any) -> Any:
    return _nullish(_own(_own(plan_node, "resolvedPorts"), "outputs"), {})


def _strict_input_port_map(plan_node: Any) -> Any:
    return _nullish(_own(_own(plan_node, "resolvedPorts"), "inputs"), {})


def _strict_evaluate_input_node(
    node: Any,
    plan_node: Any,
    input_state: dict[str, Any],
    input_metadata: dict[str, Any],
    safe_input_state: dict[str, Any],
    runtime_output_descriptors: Any,
) -> dict[str, Any]:
    fields = _own(node, "fields")
    fields = fields if isinstance(fields, list) else []
    raw_inputs: dict[Any, Any] = {}
    pending_state: dict[str, Any] = {}
    missing: list[Any] = []
    for field in fields:
        field_id = _own(field, "id")
        key = _state_key(_own(node, "id"), field_id)
        safe, exists, supplied = _strict_read_caller_own(input_state, key)
        if not safe or not exists or supplied is None:
            missing.append("input" if field_id is None else field_id)
            continue
        ok, clone = _strict_clone_value(supplied)
        if not ok:
            missing.append("input" if field_id is None else field_id)
            continue
        raw_inputs[field_id] = clone
        pending_state[key] = clone
    if missing:
        return _strict_unknown_result(node, {}, [f"필수 strict 입력이 없습니다: {_join(missing)}"])

    candidates: dict[Any, Any] = {}
    try:
        for field in fields:
            field_id = _own(field, "id")
            key = _state_key(_own(node, "id"), field_id)
            metadata = _strict_input_metadata_for(input_metadata, key)
            candidates[field_id] = _strict_input_field_to_value(
                field, raw_inputs.get(field_id, _UNDEFINED), metadata
            )
    except Exception:  # noqa: BLE001 - any conversion failure is an invalid strict input
        return _strict_error_result(node, {}, ["Strict input value is invalid."])

    descriptors = (
        runtime_output_descriptors
        if _strict_container_kind(runtime_output_descriptors) == "object"
        else _strict_output_port_map(plan_node)
    )
    validation = _strict_call_output_validator(candidates, descriptors, {})
    diagnostics = _own(validation, "diagnostics")
    if not _js.truthy(validation) or (diagnostics is not None and _js.truthy(_own(diagnostics, "length"))):
        return _strict_error_result(node, {}, ["Strict input value is invalid."])
    outputs = _own(validation, "value")
    if _strict_container_kind(outputs) != "object":
        return _strict_error_result(node, {}, ["Strict input value is invalid."])

    for key in _keys(pending_state):
        safe_input_state[key] = pending_state[key]
    return _strict_result_record(
        {
            "node": node,
            "inputs": {},
            "outputs": outputs,
            "validations": [],
            "status": "pass",
            "messages": [],
            "calculation": None,
        }
    )


def _diagnostic_messages_from(diagnostics: list[dict[str, Any]]) -> list[Any]:
    return [diagnostic.get("message") for diagnostic in diagnostics]


def _strict_evaluate_pass_through(
    node: Any, plan_node: Any, resolution: dict[str, Any]
) -> dict[str, Any]:
    candidates: dict[str, Any] = {}
    output_descriptors = _strict_output_port_map(plan_node)
    for key in _keys(output_descriptors):
        safe, exists, value = _strict_field(resolution["inputs"], key, True)
        if not safe or not exists:
            continue
        ok, clone = _strict_clone_value(value)
        if ok:
            candidates[key] = clone
    validation = _strict_call_output_validator(
        candidates, output_descriptors, _export_context(resolution["conditionContext"])
    )
    if not _js.truthy(validation):
        return _strict_error_result(
            _strict_node_without_parameters(node), {}, [STRICT_OUTPUT_BOUNDARY_MESSAGE]
        )
    diagnostics = _strict_normalize_validator_diagnostics(_own(validation, "diagnostics"))
    if diagnostics:
        return _strict_error_result(
            _strict_node_without_parameters(node), {}, _diagnostic_messages_from(diagnostics)
        )
    outputs = _own(validation, "value")
    if _strict_container_kind(outputs) != "object":
        return _strict_error_result(
            _strict_node_without_parameters(node), {}, [STRICT_OUTPUT_BOUNDARY_MESSAGE]
        )
    validations = _strict_nested_validations(outputs)
    status = _strict_validation_status(validations)
    return _strict_result_record(
        {
            "node": node,
            "inputs": resolution["inputs"],
            "outputs": outputs,
            "validations": validations,
            "status": status,
            "messages": [],
            "calculation": None,
        }
    )


def _strict_raw_formula_result(raw: Any) -> dict[str, Any] | None:
    if _strict_container_kind(raw) != "object":
        return None
    return {"raw": raw, "outputs": raw["outputs"] if "outputs" in raw else {}}


def _raw_field(raw: dict[str, Any], key: str) -> Any:
    return raw[key] if key in raw else _UNDEFINED


def _strict_formula_node_result(
    node: Any,
    template_view: Any,
    runtime: dict[str, Any],
    resolution: dict[str, Any],
    node_results: dict[Any, Any],
    context_metadata: Any,
    tracer: Any,
    span_id: Any,
) -> dict[str, Any]:
    contract = _own(runtime.get("contractRecord"), "contract")
    output_descriptors = _nullish(_own(contract, "outputs"), {})
    node_ok, node_clone = _strict_clone_value(node)
    metadata_ok, metadata_clone = _strict_clone_value(
        {} if context_metadata is None else context_metadata
    )
    formula_context = {
        "template": template_view,
        "node": node_clone if node_ok else {},
        "nodeResults": _strict_node_results_context(node_results),
        "trace": _strict_formula_trace(tracer, span_id),
        "metadata": metadata_clone if metadata_ok else {},
    }
    inputs = resolution["inputs"]
    try:
        raw_result = runtime["calculate"](inputs, formula_context)
    except Exception:  # noqa: BLE001 - every formula throw becomes the same strict failure
        return _strict_error_result(node, inputs, [STRICT_FORMULA_FAILURE_MESSAGE])
    captured = _strict_raw_formula_result(raw_result)
    if not captured:
        return _strict_error_result(node, inputs, [STRICT_OUTPUT_BOUNDARY_MESSAGE])

    condition_context = _export_context(resolution["conditionContext"])
    validation = _strict_call_output_validator(
        captured["outputs"], output_descriptors, condition_context
    )
    if not _js.truthy(validation):
        return _strict_error_result(node, inputs, [STRICT_OUTPUT_BOUNDARY_MESSAGE])
    diagnostics = _strict_normalize_validator_diagnostics(_own(validation, "diagnostics"))
    if diagnostics:
        return _strict_error_result(node, inputs, _diagnostic_messages_from(diagnostics))
    outputs = _own(validation, "value")
    if _strict_container_kind(outputs) != "object":
        return _strict_error_result(node, inputs, [STRICT_OUTPUT_BOUNDARY_MESSAGE])

    raw = captured["raw"]
    explicit_status = _raw_field(raw, "status")
    if explicit_status is not _UNDEFINED and not _strict_known_status(explicit_status):
        return _strict_error_result(node, inputs, [STRICT_STATUS_FAILURE_MESSAGE])
    if explicit_status == "error":
        return _strict_error_result(node, inputs, ["Formula reported an error status."])
    if explicit_status == "unknown":
        return _strict_unknown_result(node, inputs, ["Formula result is unresolved."])

    ok, direct_validations = _strict_normalize_validations(_raw_field(raw, "validations"))
    if not ok:
        return _strict_error_result(node, inputs, [STRICT_OUTPUT_BOUNDARY_MESSAGE])
    validations = list(direct_validations)
    validations.extend(_strict_nested_validations(outputs))

    ok, messages = _strict_normalize_messages(_raw_field(raw, "messages"))
    if not ok:
        return _strict_error_result(node, inputs, [STRICT_OUTPUT_BOUNDARY_MESSAGE])

    details: Any = _UNDEFINED
    if "details" in raw:
        ok, details_clone = _strict_clone_value(raw["details"])
        if not ok:
            return _strict_error_result(node, inputs, [STRICT_OUTPUT_BOUNDARY_MESSAGE])
        details = details_clone

    raw_calculation: Any = _strict_replacement_calculation()
    if runtime.get("acceptCalculation") is True:
        raw_calculation = None
        calculation_value = raw.get("calculation")
        if calculation_value is not None:
            ok, calculation_clone = _strict_clone_value(calculation_value)
            if not ok or _strict_container_kind(calculation_clone) != "object":
                return _strict_error_result(node, inputs, [STRICT_OUTPUT_BOUNDARY_MESSAGE])
            raw_calculation = calculation_clone

    status = (
        _strict_validation_status(validations) if explicit_status is _UNDEFINED else explicit_status
    )
    if status == "error":
        return _strict_error_result(node, inputs, ["Formula validation failed at runtime."])
    if status == "unknown":
        return _strict_unknown_result(node, inputs, ["Formula validation is unresolved."])
    if not _strict_consumable_status(status):
        return _strict_error_result(node, inputs, [STRICT_STATUS_FAILURE_MESSAGE])
    calculation = _strict_build_evidence(
        runtime.get("metadata"), contract, inputs, outputs, raw_calculation
    )
    result: dict[str, Any] = {
        "node": node,
        "definition": runtime.get("metadata"),
        "inputs": inputs,
        "outputs": outputs,
        "validations": validations,
        "status": status,
        "messages": messages,
        "calculation": calculation,
    }
    if details is not _UNDEFINED:
        result["details"] = details
    return _strict_result_record(result)


def evaluate_strict_compiled_graph(
    compiled: Any, input_state: Any, options: Any = None
) -> dict[str, Any]:
    """Internal-only evaluator for compiler-authorized strict detached roots."""
    authority_state = _strict_authority_state(compiled)
    if not authority_state:
        return _strict_rejected_evaluation()
    authority = authority_state["authority"]
    formula_runtimes = authority_state["formulaRuntimes"]
    capsule = authority["capsule"]
    tracer = _strict_capture_tracer(_strict_option_value(options, "tracer"))
    raw_input_metadata = _strict_option_value(options, "inputMetadata")
    raw_context_metadata = (
        options["contextMetadata"]
        if isinstance(options, dict) and "contextMetadata" in options
        else _UNDEFINED
    )
    if raw_context_metadata is _UNDEFINED:
        context_ok, context_metadata = True, {}
    else:
        context_ok, context_metadata = _strict_clone_value(raw_context_metadata)
    if not context_ok or _strict_container_kind(context_metadata) != "object":
        return _strict_rejected_evaluation()

    template = _own(capsule, "template")
    plan = _own(capsule, "plan")
    order = _own(capsule, "order")
    input_output_descriptors = _nullish(_own(capsule, "inputOutputDescriptors"), {})
    template_ok, template_view = _strict_clone_value(template)
    if not template_ok:
        return _strict_rejected_evaluation()
    input_state_snapshot, input_metadata_snapshot = _strict_capture_caller_inputs(
        template, input_state, raw_input_metadata
    )
    incoming = _strict_build_incoming_map(template)
    nodes_by_id: dict[Any, Any] = {}
    plan_nodes_by_id: dict[Any, Any] = {}
    nodes = _own(template, "nodes")
    nodes = nodes if isinstance(nodes, list) else []
    plan_nodes = _own(plan, "nodes")
    plan_nodes = plan_nodes if isinstance(plan_nodes, list) else []
    for index, node in enumerate(nodes):
        nodes_by_id[_own(node, "id")] = node
        if index < len(plan_nodes) and _js.truthy(plan_nodes[index]):
            plan_nodes_by_id[_own(node, "id")] = plan_nodes[index]

    node_results: dict[Any, Any] = {}
    errors: list[str] = []
    statuses: list[Any] = []
    safe_input_state: dict[str, Any] = {}
    edges = _own(template, "edges")
    _strict_trace_event(
        tracer,
        "strict-root" if tracer is None or tracer.get("rootSpanId") is None else tracer["rootSpanId"],
        "graph.validation.completed",
        {"nodes": len(nodes), "edges": len(edges) if isinstance(edges, list) else 0},
    )

    for index, node_id in enumerate(order if isinstance(order, list) else []):
        node = nodes_by_id.get(node_id)
        plan_node = plan_nodes_by_id.get(node_id)
        node_kind = _own(node, "kind")
        result: Any = None
        span_id: Any = None

        if node_kind == "input":
            span_id = _strict_trace_start(tracer, node, index)
            result = _strict_evaluate_input_node(
                node,
                plan_node,
                input_state_snapshot,
                input_metadata_snapshot,
                safe_input_state,
                _own(input_output_descriptors, node_id),
            )
        elif node_kind == "note":
            span_id = _strict_trace_start(tracer, node, index)
            result = _strict_result_record(
                {
                    "node": node,
                    "inputs": {},
                    "outputs": {},
                    "validations": [],
                    "status": "info",
                    "messages": [],
                    "calculation": None,
                }
            )
        else:
            input_groups: Any = []
            runtime = None
            if node_kind == "formula":
                runtime = formula_runtimes.get(_own(node, "formulaId"))
                contract = _own(runtime.get("contractRecord") if runtime else None, "contract")
                input_descriptors = _nullish(_own(contract, "inputs"), {})
                input_groups = _nullish(_own(contract, "inputGroups"), [])
            else:
                input_descriptors = _strict_input_port_map(plan_node)
            resolution = _strict_resolve_inputs(
                node, input_descriptors, input_groups, incoming.get(node_id), node_results
            )

            if node_kind == "formula" and runtime:
                candidate, raw_quantity_ports, false_quantity_ports = (
                    _strict_formula_input_validation_candidate(resolution["inputs"], input_descriptors)
                )
                input_validation = _strict_call_input_validator(
                    candidate, input_descriptors, _export_context(resolution["conditionContext"])
                )
                if not _js.truthy(input_validation):
                    result = _strict_error_result(
                        _strict_node_without_parameters(node), {}, [STRICT_INPUT_BOUNDARY_MESSAGE]
                    )
                else:
                    diagnostics = _strict_normalize_validator_diagnostics(
                        _own(input_validation, "diagnostics")
                    )
                    if diagnostics:
                        result = _strict_error_result(
                            _strict_node_without_parameters(node),
                            {},
                            _diagnostic_messages_from(diagnostics),
                        )
                    else:
                        safe_inputs = _own(input_validation, "value")
                        if _strict_container_kind(safe_inputs) != "object":
                            result = _strict_error_result(
                                _strict_node_without_parameters(node),
                                {},
                                [STRICT_INPUT_BOUNDARY_MESSAGE],
                            )
                        else:
                            resolution["inputs"] = _strict_validated_formula_inputs(
                                safe_inputs, raw_quantity_ports, false_quantity_ports
                            )

            if result is None:
                resolution_messages = _strict_resolution_messages(resolution)
                if resolution_messages:
                    result = _strict_unknown_result(node, resolution["inputs"], resolution_messages)
                elif node_kind in ("component", "result"):
                    result = _strict_evaluate_pass_through(node, plan_node, resolution)

            status_before_trace = None if result is None else _own(result, "status")
            trace_inputs = _UNDEFINED if status_before_trace == "error" else resolution["inputs"]
            span_id = _strict_trace_start(
                tracer, node, index, trace_inputs, resolution["dependencies"]
            )
            for dependency in resolution["dependencies"]:
                _strict_trace_event(tracer, span_id, "dependency.resolved", dependency)

            if result is None and node_kind == "formula" and runtime:
                _strict_trace_event(
                    tracer,
                    span_id,
                    "definition.loaded",
                    _strict_definition_trace(runtime.get("metadata"), node),
                )
                result = _strict_formula_node_result(
                    node,
                    template_view,
                    runtime,
                    resolution,
                    node_results,
                    context_metadata,
                    tracer,
                    span_id,
                )
            elif result is None:
                result = _strict_error_result(node, resolution["inputs"], [STRICT_BOUNDARY_MESSAGE])

        node_results[node_id] = result
        status = _nullish(_own(result, "status"), "error")
        statuses.append(status)
        result_validations = _nullish(_own(result, "validations"), [])
        for validation in result_validations:
            _strict_trace_event(tracer, span_id, "validation.emitted", validation)
        calculation = _own(result, "calculation")
        if _js.truthy(calculation):
            _strict_trace_event(tracer, span_id, "calculation.evaluated", calculation)
        _strict_trace_finish(
            tracer,
            span_id,
            {
                "status": status,
                "output": _nullish(_own(result, "outputs"), {}),
                "calculation": calculation,
                "validations": result_validations,
                "messages": _nullish(_own(result, "messages"), []),
            },
        )
        if status == "error":
            messages = _nullish(_own(result, "messages"), [])
            message = messages[0] if messages else STRICT_BOUNDARY_MESSAGE
            errors.append(
                f"{_js.to_str(node_id)}: {_strict_bound_string(message, STRICT_BOUNDARY_MESSAGE)}"
            )

    state_ok, frozen_input_state = _strict_clone_value(safe_input_state)
    graph_status = _strict_worst_status(statuses, "pass")
    ordered_node_results: dict[Any, Any] = {}
    for node in nodes:
        node_id = _own(node, "id")
        if node_id in node_results:
            ordered_node_results[node_id] = node_results[node_id]
    return {
        "template": template_view,
        "inputState": frozen_input_state if state_ok else {},
        "nodeResults": ordered_node_results,
        "status": graph_status,
        "errors": _strict_frozen_strings(errors),
    }


def read_node_output(evaluation: Any, node_id: Any, port_id: Any) -> Any:
    node_results = _own(evaluation, "nodeResults")
    if not isinstance(node_results, dict):
        return None
    try:
        node_result = node_results.get(node_id)
    except TypeError:
        return None
    return _own(_own(node_result, "outputs"), port_id)


def input_state_key(node_id: Any, field_id: Any) -> str:
    return _state_key(node_id, field_id)
