"""Calculation-graph compiler: port of ``engine/calculation-engine/src/core/graph-compiler.js``.

Compiles a graph template (nodes, edges, parameters) into a validated, data-only plan with
structural diagnostics, a topological order and sha256 identities. The JavaScript runtime
tamper defenses (captured intrinsics, Proxy/accessor/prototype checks, ``node:util`` brand
checks, freezing) are not ported; every check a JSON value can trigger is.
"""

from __future__ import annotations

import functools
import hashlib
import math
import weakref
from typing import Any

from ... import _js

# Loading the package formula pack keeps the graph module self-contained (side effect only).
from ..engine.version import (
    ENGINE_NAME,
    ENGINE_VERSION,
    FORMULA_PACK_VERSION,
    UNIT_SYSTEM_VERSION,
)
from ..formula import get_formula, list_formula_ids
from ..formulas import index as _formula_pack  # noqa: F401
from .formula_contract_catalog import (
    FORMULA_CONTRACT_CATALOG_SCHEMA_VERSION,
    formula_contract_catalog,
    formula_contract_catalog_diagnostics,
    formula_contract_census,
)
from .graph_port_contracts import (
    GRAPH_PORT_CONTRACT_SCHEMA_VERSION,
    canonical_serialize,
    check_port_compatibility,
    formula_contract_fingerprint,
    normalize_formula_contract,
    resolve_caller_narrowing,
)
from .units import canonical_unit_by_kind, normalize_unit_token

GRAPH_BOUNDARY_LIMITS = {
    "maxDepth": 256,
    "maxNodes": 10_000,
    "maxArrayLength": 10_000,
    "maxErrors": 100,
    "maxStringLength": 16_384,
    "maxDiagnosticLength": 256,
}
_MAX_DEPTH = GRAPH_BOUNDARY_LIMITS["maxDepth"]
_MAX_NODES = GRAPH_BOUNDARY_LIMITS["maxNodes"]
_MAX_ARRAY = GRAPH_BOUNDARY_LIMITS["maxArrayLength"]
_MAX_ERRORS = GRAPH_BOUNDARY_LIMITS["maxErrors"]
_MAX_STRING = GRAPH_BOUNDARY_LIMITS["maxStringLength"]
_MAX_DIAGNOSTIC = GRAPH_BOUNDARY_LIMITS["maxDiagnosticLength"]

GRAPH_COMPILED_PLAN_SCHEMA_VERSION = "fa.calc.graph-compiled-plan.v1"
GRAPH_COMPILER_VERSION = GRAPH_COMPILED_PLAN_SCHEMA_VERSION

GRAPH_BOUNDARY_ERROR = "graph input rejected by the package-owned boundary."
GRAPH_LIMIT_ERROR = "graph input exceeds package-owned boundary limits."
GRAPH_INVALID_ERROR = "calculation graph is invalid at the package boundary."
SOLVER_BOUNDARY_ERROR = "solver-backed execution is outside the safe calculation-engine facade."
FORMULA_BOUNDARY_ERROR = "formula is not part of the package-owned safe formula pack."
_INVALID_GRAPH_KIND_ERROR = "calculation graph contains an invalid node kind."
_INVALID_NODE_ERROR = "calculation graph contains an invalid node descriptor."
_INVALID_INPUT_FIELD_ERROR = "calculation graph contains an invalid input field descriptor."
_INVALID_EDGE_ERROR = "calculation graph contains an invalid edge descriptor."
_RESERVED_IDENTIFIER_ERROR = (
    "calculation graph contains a reserved control character in an identifier."
)
_DUPLICATE_NODE_ERROR = "calculation graph contains duplicate node IDs."
_DUPLICATE_EDGE_ERROR = "calculation graph contains duplicate edge IDs."
_MISSING_SOURCE_NODE_ERROR = "calculation graph edge references a missing source node."
_MISSING_TARGET_NODE_ERROR = "calculation graph edge references a missing target node."
_MISSING_SOURCE_PORT_ERROR = "calculation graph edge references a missing source port."
_MISSING_TARGET_PORT_ERROR = "calculation graph edge references a missing target port."
_DUPLICATE_INCOMING_ERROR = "calculation graph contains multiple incoming edges for one input port."
_CYCLE_ERROR = "calculation graph contains a cycle."
_STRICT_INPUT_ERROR = "strict graph compilation found an unresolved required input."
_STRICT_INPUT_AVAILABILITY_ERROR = "strict graph compilation could not prove input availability."
_STRICT_INPUT_GROUP_ERROR = "strict graph compilation found an unsatisfied input group."
_STRICT_INPUT_GROUP_AVAILABILITY_ERROR = (
    "strict graph compilation could not prove input group availability."
)
_INVALID_MODE_ERROR = "graph compiler mode must be legacy or strict."
_STRICT_FORMULA_CONTRACT_MISSING_ERROR = (
    "strict formula compilation requires a package-owned contract record."
)
_STRICT_FORMULA_CONTRACT_INCOMPLETE_ERROR = (
    "strict formula compilation requires a complete package-owned contract."
)
_STRICT_FORMULA_CONTRACT_INVALID_ERROR = (
    "strict formula compilation rejected an invalid package-owned contract record."
)
_STRICT_FORMULA_CONTRACT_SCHEMA_ERROR = (
    "strict formula compilation rejected a contract with an unexpected schema."
)
_STRICT_FORMULA_CONTRACT_VERSION_ERROR = (
    "strict formula compilation requires a contract version matching its terminal formula ID version."
)
_STRICT_FORMULA_CONTRACT_STATUS_ERROR = (
    "strict formula compilation requires an active package-owned contract."
)
_STRICT_FORMULA_CONTRACT_INTEGRITY_ERROR = (
    "strict formula compilation rejected a contract integrity failure."
)
_STRICT_FORMULA_CATALOG_SCHEMA_ERROR = (
    "strict formula compilation rejected an unexpected contract catalog schema."
)
_STRICT_FORMULA_CATALOG_INTEGRITY_ERROR = (
    "strict formula compilation rejected a contract catalog integrity failure."
)
_STRICT_FORMULA_INPUT_PORT_UNKNOWN_ERROR = (
    "strict formula input ports must be declared by the package-owned contract."
)
_STRICT_FORMULA_OUTPUT_PORT_UNKNOWN_ERROR = (
    "strict formula output ports must be declared by the package-owned contract."
)
_STRICT_FORMULA_INPUT_PORT_INVALID_ERROR = (
    "strict formula input ports must exactly restate the package-owned contract."
)
_STRICT_FORMULA_OUTPUT_PORT_INVALID_ERROR = (
    "strict formula output ports must exactly restate the package-owned contract."
)
_STRICT_INPUT_PORT_INVALID_ERROR = (
    "strict graph compilation rejected an invalid input port contract."
)
_STRICT_OUTPUT_PORT_INVALID_ERROR = (
    "strict graph compilation rejected an invalid output port contract."
)
_STRICT_INPUT_OUTPUT_PORT_CONFLICT_ERROR = (
    "strict input node output port conflicts with its field descriptor."
)
_STRICT_INPUT_OUTPUT_PORT_UNKNOWN_ERROR = (
    "strict input node output port does not name a declared field."
)
_STRICT_EDGE_COMPATIBILITY_INCOMPATIBLE_ERROR = (
    "strict graph compilation found incompatible edge port contracts."
)
_STRICT_EDGE_COMPATIBILITY_UNPROVEN_ERROR = (
    "strict graph compilation could not prove edge port compatibility."
)
_STRICT_EDGE_COMPATIBILITY_MESSAGES = {
    "incompatibleType": "port contracts have incompatible types.",
    "incompatibleQuantity": "quantity kind, unit, or pressure reference is incompatible.",
    "incompatibleDomain": "numeric domains are incompatible.",
    "incompatibleAllowedValues": "allowed-value constraints are incompatible.",
    "incompatibleShape": "object shapes are incompatible.",
    "incompatibleItems": "recursive item contracts are incompatible.",
    "conditionUnproven": "condition implication is not proven by the closed implication subset.",
    "requirednessUnproven": "conditional or optional source requiredness is not proven.",
}
_STRICT_CONTRACT_IDENTITY_MISSING = "fa.calc.strict-contract-identity.missing"
_STRICT_CONTRACT_IDENTITY_INVALID = "fa.calc.strict-contract-identity.invalid"
_EXPECTED_FORMULA_CONTRACT_CATALOG_SCHEMA_VERSION = "fa.calc.formula-contract-catalog.v1"
_EXPECTED_GRAPH_PORT_CONTRACT_SCHEMA_VERSION = "fa.calc.graph-port-contract.v1"

_ALLOWED_NODE_KINDS = frozenset(["input", "formula", "note", "result", "component", "solver"])
_STRICT_REQUIRED_NODE_KINDS = frozenset(["formula", "result", "component"])
_INPUT_VALUE_TYPES = frozenset(["number", "boolean", "object", "text"])

# Marks a property JavaScript would read as ``undefined`` (absent key), as opposed to ``null``.
_UNDEF = object()


class _BoundaryRejection(Exception):
    pass


class _LimitRejection(Exception):
    pass


# --------------------------------------------------------------------------- small helpers


def _u16len(text: str) -> int:
    """``string.length``: UTF-16 code units."""
    if text.isascii():
        return len(text)
    return len(text) + sum(1 for character in text if ord(character) > 0xFFFF)


def _u16key(text: str) -> bytes:
    """Sort key matching JavaScript ``<`` on strings (UTF-16 code-unit order)."""
    return text.encode("utf-16-be", "surrogatepass")


def _compare_keys(left: Any, right: Any) -> int:
    if isinstance(left, str) and isinstance(right, str):
        left_key, right_key = _u16key(left), _u16key(right)
        return -1 if left_key < right_key else 1 if left_key > right_key else 0
    return -1 if left < right else 1 if left > right else 0


def _sorted_keys(keys: list[str]) -> list[str]:
    return sorted(keys, key=_u16key)


def _strict_eq(left: Any, right: Any) -> bool:
    """``left === right`` for the values compared here (objects compare by identity)."""
    if left is _UNDEF or right is _UNDEF:
        return left is right
    if _js.is_number(left) and _js.is_number(right):
        return left == right
    if isinstance(left, (dict, list)) or isinstance(right, (dict, list)):
        return left is right
    if type(left) is not type(right):
        return False
    return left == right


def _is_record(value: Any) -> bool:
    return isinstance(value, dict)


def _has_own(value: Any, key: Any) -> bool:
    if not isinstance(value, dict):
        return False
    return (key if isinstance(key, str) else _js.to_str(key)) in value


def _get(value: Any, key: str) -> Any:
    """``value.key`` on a plain record; ``None`` for anything else (null/undefined)."""
    if isinstance(value, dict):
        return value.get(key)
    return None


def _read(value: Any, key: str) -> Any:
    """``value.key`` keeping ``undefined`` (``_UNDEF``) apart from ``null`` (``None``)."""
    if isinstance(value, dict):
        return value.get(key, _UNDEF)
    return _UNDEF


def _is_null(value: Any, key: str) -> bool:
    """``value.key === null``."""
    return isinstance(value, dict) and key in value and value[key] is None


def _keys(value: dict[str, Any]) -> list[str]:
    return _js.object_keys(value)


def _has_reserved_control_character(value: str) -> bool:
    for character in value:
        code = ord(character)
        if code <= 0x1F or code == 0x7F:
            return True
    return False


def _is_accepted_identifier(value: Any) -> bool:
    return (
        isinstance(value, str)
        and len(value) > 0
        and _u16len(value) <= _MAX_STRING
        and not _has_reserved_control_character(value)
    )


def _hashable_key(value: Any) -> Any:
    """A dict key with JavaScript ``Map``/``Set`` SameValueZero identity."""
    if isinstance(value, bool):
        return ("boolean", value)
    if _js.is_number(value):
        return ("number", float(value) if value == value else "NaN")
    if value is None or isinstance(value, str):
        return ("primitive", value)
    return ("object", id(value))


# --------------------------------------------------------------------------- boundary snapshot


def _snapshot_boundary_value(value: Any, state: dict[str, Any], depth: int, allow_infinity: bool) -> Any:
    if value is None or isinstance(value, bool):
        return value
    if isinstance(value, str):
        if _u16len(value) > _MAX_STRING:
            raise _LimitRejection
        return value
    if _js.is_number(value):
        if not _js.is_finite(value):
            if allow_infinity and (value == _js.Infinity or value == -_js.Infinity):
                return value
            raise _BoundaryRejection
        return value
    if callable(value):
        raise _BoundaryRejection
    if depth > _MAX_DEPTH:
        raise _LimitRejection

    identity = id(value)
    if identity in state["active"]:
        raise _BoundaryRejection
    previous = state["completed"].get(identity)
    if previous is not None:
        return previous[1]
    if state["nodes"] >= _MAX_NODES:
        raise _LimitRejection

    array = isinstance(value, list)
    if not array and not isinstance(value, dict):
        raise _BoundaryRejection

    key_count = len(value) + 1 if array else len(value)
    if key_count > _MAX_ARRAY:
        raise _LimitRejection

    clone: Any = [] if array else {}
    state["nodes"] += 1
    state["active"].add(identity)
    state["completed"][identity] = (value, clone)
    try:
        if array:
            children = list(value)
            for child in children:
                clone.append(_snapshot_boundary_value(child, state, depth + 1, allow_infinity))
            return clone
        string_keys = [key for key in value if isinstance(key, str)]
        for key in _keys({key: None for key in string_keys}):
            if _u16len(key) > _MAX_STRING:
                raise _LimitRejection
        if len(string_keys) != len(value):
            raise _BoundaryRejection
        for key in _keys(value):
            clone[key] = _snapshot_boundary_value(value[key], state, depth + 1, allow_infinity)
        return clone
    finally:
        state["active"].discard(identity)


def snapshot_caller_value(value: Any, allow_infinity: bool = False) -> dict[str, Any]:
    state: dict[str, Any] = {"active": set(), "completed": {}, "nodes": 0}
    try:
        return {"ok": True, "value": _snapshot_boundary_value(value, state, 0, allow_infinity)}
    except _LimitRejection:
        return {"ok": False, "error": GRAPH_LIMIT_ERROR}
    except _BoundaryRejection:
        return {"ok": False, "error": GRAPH_BOUNDARY_ERROR}
    except RecursionError:
        return {"ok": False, "error": GRAPH_BOUNDARY_ERROR}


# Preserve the historical `node::field` key for ordinary documented IDs. Any colon-bearing
# component uses a control-prefixed JSON tuple.
_ESCAPED_INPUT_STATE_KEY_PREFIX = "\x00fa.calc.graph.input:"


def encode_input_state_key(node_id: Any, port_id: Any) -> str:
    if not _is_accepted_identifier(node_id) or not _is_accepted_identifier(port_id):
        return ""
    if ":" not in node_id and ":" not in port_id:
        return f"{node_id}::{port_id}"
    return f"{_ESCAPED_INPUT_STATE_KEY_PREFIX}{_js.json_stringify([node_id, port_id])}"


# --------------------------------------------------------------------------- data normalization


def _js_ordered(entries: list[tuple[str, Any]]) -> dict[str, Any]:
    """An object built by defining ``entries`` in order, in JavaScript property order."""
    built = dict(entries)
    keys = _keys(built)
    if keys == list(built):
        return built
    return {key: built[key] for key in keys}


def _normalize_data(value: Any, seen: dict[int, Any] | None = None) -> Any:
    if not isinstance(value, (dict, list)):
        return value
    if seen is None:
        seen = {}
    identity = id(value)
    if identity in seen:
        return seen[identity][1]
    if isinstance(value, list):
        clone: list[Any] = []
        seen[identity] = (value, clone)
        for item in value:
            clone.append(_normalize_data(item, seen))
        return clone
    result: dict[str, Any] = {}
    seen[identity] = (value, result)
    for key in _sorted_keys(_keys(value)):
        result[key] = _normalize_data(value[key], seen)
    ordered = _keys(result)
    if ordered != list(result):
        reordered = {key: result[key] for key in ordered}
        result.clear()
        result.update(reordered)
    return result


def _normalize_authority_data(value: Any, seen: dict[int, Any] | None = None) -> Any:
    if not isinstance(value, (dict, list)):
        return value
    if seen is None:
        seen = {}
    identity = id(value)
    if identity in seen:
        return seen[identity][1]
    if isinstance(value, list):
        clone: list[Any] = []
        seen[identity] = (value, clone)
        for item in value:
            clone.append(_normalize_authority_data(item, seen))
        return clone
    result: dict[str, Any] = {}
    seen[identity] = (value, result)
    for key in _keys(value):
        if not isinstance(key, str):
            continue
        result[key] = _normalize_authority_data(value[key], seen)
    return result


def _copy_record(value: Any) -> dict[str, Any]:
    if not _is_record(value):
        return {}
    return _normalize_data(value)


def _descriptor_map(value: Any) -> dict[str, Any]:
    if not _is_record(value):
        return {}
    entries = []
    for key in _sorted_keys(_keys(value)):
        descriptor = value[key]
        entries.append((key, _copy_record(descriptor) if _is_record(descriptor) else {}))
    return _js_ordered(entries)


def _validate_port_identifiers(value: Any, path: str, diagnostics: dict[str, Any]) -> None:
    if not _is_record(value):
        return
    for key in _keys(value):
        if not _is_accepted_identifier(key):
            _add_diagnostic(
                diagnostics, _diagnostic("invalid-node-port-id", _RESERVED_IDENTIFIER_ERROR, path)
            )


def _merge_descriptor_maps(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    keys: dict[str, bool] = {}
    for key in _keys(base):
        keys[key] = True
    for key in _keys(override):
        keys[key] = True
    entries = []
    for key in _sorted_keys(_keys(keys)):
        first = base.get(key) if _is_record(base.get(key)) else {}
        second = override.get(key) if _is_record(override.get(key)) else {}
        entries.append((key, {**_copy_record(first), **_copy_record(second)}))
    return _js_ordered(entries)


def _fields_port_map(fields: Any) -> dict[str, Any]:
    entries: list[tuple[str, Any]] = []
    if not isinstance(fields, list):
        return {}
    for field in fields:
        if not _is_record(field) or not isinstance(field.get("id"), str):
            continue
        descriptor: dict[str, Any] = {}
        quantity_kind = field.get("quantityKind")
        unit = field.get("unit")
        if isinstance(quantity_kind, str) and isinstance(unit, str):
            resolution = normalize_unit_token(quantity_kind, unit)
            descriptor["type"] = "quantity"
            descriptor["kind"] = quantity_kind
            descriptor["unit"] = resolution["unit"]
            descriptor["pressureReference"] = (
                resolution.get("pressureReference") if quantity_kind == "pressure" else None
            )
        elif isinstance(field.get("valueType"), str):
            descriptor["type"] = field["valueType"]
        entries.append((field["id"], descriptor))
    return _js_ordered(entries)


def _public_port_descriptors(port_map: dict[str, Any]) -> list[dict[str, Any]]:
    return [{"id": key, **_copy_record(port_map[key])} for key in _sorted_keys(_keys(port_map))]


def _safe_formula_metadata(definition: dict[str, Any]) -> dict[str, Any]:
    metadata: dict[str, Any] = {}
    for key in ("id", "title", "domain", "summary", "latex", "sourceIds", "assumptions"):
        if _has_own(definition, key):
            metadata[key] = _normalize_data(definition[key])
    metadata["inputs"] = _descriptor_map(_get(definition, "inputs"))
    metadata["outputs"] = _descriptor_map(_get(definition, "outputs"))
    return metadata


# --------------------------------------------------------------------------- diagnostics


def _diagnostic(code: str, message: Any, path: str | None = None, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    bounded = message[:_MAX_DIAGNOSTIC] if isinstance(message, str) else GRAPH_INVALID_ERROR
    result: dict[str, Any] = {"code": code, "severity": "error", "message": bounded}
    if path is not None:
        result["path"] = path
    extra = extra or {}
    for key in _keys(extra):
        value = extra[key]
        if isinstance(value, str) and _u16len(value) > _MAX_STRING:
            continue
        if callable(value) or isinstance(value, (dict, list)):
            continue
        result[key] = value
    return result


def _create_diagnostic_list(initial: dict[str, Any] | None = None) -> dict[str, Any]:
    diagnostics: dict[str, Any] = {"items": [], "invalid": False}
    if initial is None:
        return diagnostics
    if initial.get("invalid") is True or len(initial["items"]) > 0:
        diagnostics["invalid"] = True
    for item in initial["items"]:
        if len(diagnostics["items"]) >= _MAX_ERRORS:
            break
        diagnostics["items"].append(item)
    return diagnostics


def _add_diagnostic(diagnostics: dict[str, Any], item: dict[str, Any]) -> None:
    diagnostics["invalid"] = True
    if len(diagnostics["items"]) < _MAX_ERRORS:
        diagnostics["items"].append(item)


def _bounded_diagnostics(diagnostics: dict[str, Any]) -> list[dict[str, Any]]:
    return diagnostics["items"][:_MAX_ERRORS]


# --------------------------------------------------------------------------- identity hashing


def _canonical_encode(value: Any) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true" if value else "false"
    if _js.is_number(value):
        if value == 0 and math.copysign(1.0, value) < 0:
            return "number:-0"
        return f"number:{_js.num_str(value)}"
    if isinstance(value, str):
        return f"string:{_js.json_quote(value)}"
    if isinstance(value, (list, tuple)):
        return "array:[" + ",".join(_canonical_encode(item) for item in value) + "]"
    if not isinstance(value, dict):
        return "object:{}"
    entries = [
        f"{_js.json_quote(key)}:{_canonical_encode(value[key])}"
        for key in _sorted_keys(_keys(value))
    ]
    return "object:{" + ",".join(entries) + "}"


def _hash_template(template: Any) -> str:
    return hashlib.sha256(_canonical_encode(template).encode("utf-8")).hexdigest()


# --------------------------------------------------------------------------- contract catalog


def _catalog_diagnostic_list_is_safe(value: Any) -> bool:
    if not isinstance(value, list) or len(value) > _MAX_ERRORS:
        return False
    for item in value:
        if (
            not _is_record(item)
            or not isinstance(item.get("code"), str)
            or len(item["code"]) == 0
            or _u16len(item["code"]) > _MAX_STRING
            or not isinstance(item.get("message"), str)
            or _u16len(item["message"]) > _MAX_DIAGNOSTIC
        ):
            return False
    return True


def _catalog_reason_codes_are_safe(value: Any) -> bool:
    if not isinstance(value, list) or len(value) > _MAX_ERRORS:
        return False
    seen: set[str] = set()
    for item in value:
        if not _is_accepted_identifier(item) or item in seen:
            return False
        seen.add(item)
    return list(value) == _sorted_keys(list(value))


def _terminal_numeric_formula_version(formula_id: Any) -> str | None:
    if not isinstance(formula_id, str) or len(formula_id) < 3:
        return None
    marker = -1
    for index in range(len(formula_id) - 2):
        if formula_id[index] == "." and formula_id[index + 1] == "v":
            marker = index + 2
    if marker < 0 or marker >= len(formula_id):
        return None
    for character in formula_id[marker:]:
        if not ("0" <= character <= "9"):
            return None
    return formula_id[marker:]


def _contract_record_shape_is_consistent(record: Any) -> bool:
    if (
        not _is_record(record)
        or not _is_accepted_identifier(record.get("formulaId"))
        or not _catalog_diagnostic_list_is_safe(record.get("diagnostics"))
        or not _catalog_reason_codes_are_safe(record.get("reasonCodes"))
        or not isinstance(record.get("complete"), bool)
    ):
        return False

    status = record.get("status")
    if _strict_eq(status, "invalid"):
        return (
            record["complete"] is False
            and _is_null(record, "contract")
            and _is_null(record, "fingerprint")
        )
    if not _strict_eq(status, "complete") and not _strict_eq(status, "incomplete"):
        return False
    if record["complete"] != (status == "complete"):
        return False
    if status == "complete" and (len(record["diagnostics"]) != 0 or len(record["reasonCodes"]) != 0):
        return False
    if status == "incomplete" and len(record["reasonCodes"]) == 0:
        return False

    if _is_null(record, "contract"):
        return status == "incomplete" and _is_null(record, "fingerprint")
    contract = record.get("contract")
    fingerprint = record.get("fingerprint")
    if (
        not _is_record(contract)
        or not _strict_eq(_read(contract, "schemaVersion"), _EXPECTED_GRAPH_PORT_CONTRACT_SCHEMA_VERSION)
        or not _strict_eq(_read(contract, "id"), record["formulaId"])
        or (status == "complete" and not _strict_eq(_read(contract, "completeness"), "complete"))
        or not isinstance(fingerprint, str)
        or len(fingerprint) != 64
        or not _strict_eq(_read(contract, "fingerprint"), fingerprint)
    ):
        return False

    normalized = normalize_formula_contract(contract)
    if not normalized.get("ok"):
        return False
    authoritative = canonical_serialize(contract)
    checked = canonical_serialize(normalized["value"])
    return (
        len(authoritative) > 0
        and authoritative == checked
        and _strict_eq(_read(normalized["value"], "fingerprint"), fingerprint)
        and formula_contract_fingerprint(contract) == fingerprint
    )


_SAFE_FORMULA_IDS_LIST = list(list_formula_ids())
_SAFE_FORMULA_IDS: set[str] = set()
_SAFE_FORMULA_DEFINITIONS: dict[str, Any] = {}
for _formula_id in _SAFE_FORMULA_IDS_LIST:
    _SAFE_FORMULA_IDS.add(_formula_id)
    _SAFE_FORMULA_DEFINITIONS[_formula_id] = get_formula(_formula_id)

_SAFE_FORMULA_CONTRACT_RECORDS: dict[str, Any] = {}
_SAFE_FORMULA_CONTRACT_RECORD_INTEGRITY: dict[str, bool] = {}
_SAFE_FORMULA_CONTRACT_TERMINAL_VERSIONS: dict[str, str | None] = {}
_SAFE_FORMULA_CONTRACT_IDENTITY_RECORDS: dict[str, Any] = {}
_SAFE_FORMULA_CONTRACT_IDENTITY_ENCODINGS: dict[str, str] = {}
_catalog_state = {
    "schemaIdentity": _STRICT_CONTRACT_IDENTITY_INVALID,
    "schemaOk": False,
    "integrityOk": False,
}


def _capture_formula_contract_catalog() -> None:
    _catalog_state["schemaIdentity"] = (
        FORMULA_CONTRACT_CATALOG_SCHEMA_VERSION
        if _is_accepted_identifier(FORMULA_CONTRACT_CATALOG_SCHEMA_VERSION)
        else _STRICT_CONTRACT_IDENTITY_INVALID
    )
    _catalog_state["schemaOk"] = (
        FORMULA_CONTRACT_CATALOG_SCHEMA_VERSION == _EXPECTED_FORMULA_CONTRACT_CATALOG_SCHEMA_VERSION
        and GRAPH_PORT_CONTRACT_SCHEMA_VERSION == _EXPECTED_GRAPH_PORT_CONTRACT_SCHEMA_VERSION
    )

    catalog_snapshot = snapshot_caller_value(formula_contract_catalog, True)
    diagnostics_snapshot = snapshot_caller_value(formula_contract_catalog_diagnostics, True)
    census_snapshot = snapshot_caller_value(formula_contract_census, True)
    if (
        not catalog_snapshot["ok"]
        or not isinstance(catalog_snapshot["value"], list)
        or not diagnostics_snapshot["ok"]
        or not isinstance(diagnostics_snapshot["value"], list)
        or not census_snapshot["ok"]
        or not _is_record(census_snapshot["value"])
    ):
        return

    records = catalog_snapshot["value"]
    records_consistent = True
    complete = incomplete = invalid = 0
    reason_code_set: dict[str, bool] = {}
    for raw in records:
        record = _normalize_data(raw)
        identity_eligible = (
            _is_record(record)
            and _is_accepted_identifier(record.get("formulaId"))
            and record["formulaId"] in _SAFE_FORMULA_IDS
        )
        if identity_eligible:
            formula_id = record["formulaId"]
            encoding = canonical_serialize(record)
            previous = _SAFE_FORMULA_CONTRACT_IDENTITY_ENCODINGS.get(formula_id)
            if len(encoding) > 0 and (
                not isinstance(previous, str) or _compare_keys(encoding, previous) < 0
            ):
                _SAFE_FORMULA_CONTRACT_IDENTITY_ENCODINGS[formula_id] = encoding
                _SAFE_FORMULA_CONTRACT_IDENTITY_RECORDS[formula_id] = record
        if not identity_eligible or record["formulaId"] in _SAFE_FORMULA_CONTRACT_RECORDS:
            records_consistent = False
            continue
        formula_id = record["formulaId"]
        _SAFE_FORMULA_CONTRACT_RECORDS[formula_id] = record
        _SAFE_FORMULA_CONTRACT_TERMINAL_VERSIONS[formula_id] = _terminal_numeric_formula_version(
            formula_id
        )
        integrity = _contract_record_shape_is_consistent(record)
        _SAFE_FORMULA_CONTRACT_RECORD_INTEGRITY[formula_id] = integrity
        if not integrity:
            records_consistent = False
        if _catalog_reason_codes_are_safe(record.get("reasonCodes")):
            for code in record["reasonCodes"]:
                reason_code_set[code] = True
        status = record.get("status")
        if _strict_eq(status, "complete"):
            complete += 1
        elif _strict_eq(status, "incomplete"):
            incomplete += 1
        else:
            invalid += 1

    for formula_id in _SAFE_FORMULA_IDS_LIST:
        if formula_id not in _SAFE_FORMULA_CONTRACT_RECORDS:
            records_consistent = False

    census = census_snapshot["value"]
    census_diagnostics = census.get("diagnostics")
    catalog_reason_codes = _sorted_keys(_keys(reason_code_set))
    _catalog_state["integrityOk"] = bool(
        _catalog_state["schemaOk"]
        and records_consistent
        and len(records) == len(_SAFE_FORMULA_IDS_LIST)
        and _catalog_diagnostic_list_is_safe(diagnostics_snapshot["value"])
        and len(diagnostics_snapshot["value"]) == 0
        and _catalog_diagnostic_list_is_safe(census_diagnostics)
        and len(census_diagnostics) == 0
        and _catalog_reason_codes_are_safe(census.get("reasonCodes"))
        and canonical_serialize(census["reasonCodes"]) == canonical_serialize(catalog_reason_codes)
        and census.get("integrityOk") is True
        and _strict_eq(census.get("total"), len(records))
        and _strict_eq(census.get("complete"), complete)
        and _strict_eq(census.get("incomplete"), incomplete)
        and _strict_eq(census.get("invalid"), invalid)
        and _strict_eq(census.get("strictAvailable"), complete)
        and complete + incomplete + invalid == len(records)
        and invalid == 0
    )


_capture_formula_contract_catalog()


# --------------------------------------------------------------------------- node/edge records


def _normalize_mode(options_snapshot: Any, diagnostics: dict[str, Any]) -> str:
    if options_snapshot is None:
        return "legacy"
    if not _is_record(options_snapshot):
        _add_diagnostic(diagnostics, _diagnostic("invalid-options", GRAPH_BOUNDARY_ERROR))
        return "legacy"
    if "mode" not in options_snapshot:
        return "legacy"
    mode = options_snapshot["mode"]
    if mode == "legacy" or mode == "strict":
        return mode
    _add_diagnostic(diagnostics, _diagnostic("invalid-mode", _INVALID_MODE_ERROR, "options.mode"))
    return "legacy"


def _node_kind_info(node: Any, index: int, diagnostics: dict[str, Any]) -> dict[str, Any]:
    if not _is_record(node):
        _add_diagnostic(diagnostics, _diagnostic("invalid-node", _INVALID_NODE_ERROR, f"nodes[{index}]"))
        return {"valid": False, "kind": None}
    valid = True
    node_id = node.get("id")
    if not _is_accepted_identifier(node_id):
        message = (
            _RESERVED_IDENTIFIER_ERROR
            if isinstance(node_id, str) and _has_reserved_control_character(node_id)
            else _INVALID_NODE_ERROR
        )
        _add_diagnostic(diagnostics, _diagnostic("invalid-node-id", message, f"nodes[{index}].id"))
        valid = False
    kind = node.get("kind")
    if not isinstance(kind, str):
        _add_diagnostic(
            diagnostics, _diagnostic("invalid-node-kind", _INVALID_GRAPH_KIND_ERROR, f"nodes[{index}].kind")
        )
        return {"valid": False, "kind": None}
    if kind not in _ALLOWED_NODE_KINDS:
        _add_diagnostic(
            diagnostics, _diagnostic("invalid-node-kind", _INVALID_GRAPH_KIND_ERROR, f"nodes[{index}].kind")
        )
        return {"valid": False, "kind": kind}
    return {"valid": valid, "kind": kind}


def _edge_validity(edge: Any, index: int, diagnostics: dict[str, Any]) -> bool:
    if not _is_record(edge):
        _add_diagnostic(diagnostics, _diagnostic("invalid-edge", _INVALID_EDGE_ERROR, f"edges[{index}]"))
        return False
    valid = True
    for key in ("id", "source", "sourcePort", "target", "targetPort"):
        value = edge.get(key)
        if not _is_accepted_identifier(value):
            message = (
                _RESERVED_IDENTIFIER_ERROR
                if isinstance(value, str) and _has_reserved_control_character(value)
                else _INVALID_EDGE_ERROR
            )
            _add_diagnostic(
                diagnostics, _diagnostic("invalid-edge-field", message, f"edges[{index}].{key}")
            )
            valid = False
    return valid


def _formula_info(node: dict[str, Any], index: int, diagnostics: dict[str, Any], formula_definitions: dict[str, Any]) -> dict[str, Any] | None:
    if node.get("kind") != "formula":
        return None
    formula_id = node.get("formulaId")
    path = f"nodes[{index}].formulaId"
    if not isinstance(formula_id, str) or len(formula_id) == 0:
        _add_diagnostic(diagnostics, _diagnostic("unknown-formula", FORMULA_BOUNDARY_ERROR, path))
        return None
    if formula_id not in _SAFE_FORMULA_IDS:
        _add_diagnostic(diagnostics, _diagnostic("unknown-formula", FORMULA_BOUNDARY_ERROR, path))
        return None
    if formula_id in formula_definitions:
        return formula_definitions[formula_id]
    definition = _SAFE_FORMULA_DEFINITIONS.get(formula_id)
    if not definition:
        _add_diagnostic(diagnostics, _diagnostic("unknown-formula", FORMULA_BOUNDARY_ERROR, path))
        return None
    info = {"definition": definition, "metadata": _safe_formula_metadata(definition)}
    formula_definitions[formula_id] = info
    return info


def _strict_formula_contract_record(formula_id: str, index: int, diagnostics: dict[str, Any]) -> dict[str, Any] | None:
    path = f"nodes[{index}].formulaId"

    def reject(code: str, message: str) -> None:
        _add_diagnostic(diagnostics, _diagnostic(code, message, path))

    record = _SAFE_FORMULA_CONTRACT_RECORDS.get(formula_id)
    if not record:
        reject("strict-formula-contract-missing", _STRICT_FORMULA_CONTRACT_MISSING_ERROR)
        return None
    status = record.get("status")
    if _strict_eq(status, "incomplete"):
        reject("strict-formula-contract-incomplete", _STRICT_FORMULA_CONTRACT_INCOMPLETE_ERROR)
        return None
    if not _strict_eq(status, "complete"):
        reject("strict-formula-contract-invalid", _STRICT_FORMULA_CONTRACT_INVALID_ERROR)
        return None
    if not _catalog_state["schemaOk"]:
        reject("strict-formula-contract-catalog-schema", _STRICT_FORMULA_CATALOG_SCHEMA_ERROR)
        return None
    contract = record.get("contract")
    if not _is_record(contract):
        reject("strict-formula-contract-integrity", _STRICT_FORMULA_CONTRACT_INTEGRITY_ERROR)
        return None
    if not _strict_eq(_read(contract, "schemaVersion"), _EXPECTED_GRAPH_PORT_CONTRACT_SCHEMA_VERSION):
        reject("strict-formula-contract-schema", _STRICT_FORMULA_CONTRACT_SCHEMA_ERROR)
        return None
    terminal_version = _SAFE_FORMULA_CONTRACT_TERMINAL_VERSIONS.get(formula_id)
    if not isinstance(terminal_version, str) or not _strict_eq(_read(contract, "version"), terminal_version):
        reject("strict-formula-contract-version", _STRICT_FORMULA_CONTRACT_VERSION_ERROR)
        return None
    if not _strict_eq(_read(contract, "status"), "active"):
        reject("strict-formula-contract-status", _STRICT_FORMULA_CONTRACT_STATUS_ERROR)
        return None
    if _SAFE_FORMULA_CONTRACT_RECORD_INTEGRITY.get(formula_id) is not True:
        reject("strict-formula-contract-integrity", _STRICT_FORMULA_CONTRACT_INTEGRITY_ERROR)
        return None
    if not _catalog_state["integrityOk"]:
        reject("strict-formula-contract-catalog-integrity", _STRICT_FORMULA_CATALOG_INTEGRITY_ERROR)
        return None
    return record


def _strict_formula_restatement(record: dict[str, Any], node: dict[str, Any], index: int, role: str, diagnostics: dict[str, Any]) -> None:
    field = "inputPorts" if role == "input" else "outputPorts"
    if not _has_own(node, field):
        return
    raw = node[field]
    path = f"nodes[{index}].{field}"
    if role == "input":
        unknown_code = "strict-formula-input-port-unknown"
        unknown_message = _STRICT_FORMULA_INPUT_PORT_UNKNOWN_ERROR
        mismatch_code = "strict-formula-input-port-mismatch"
        mismatch_message = _STRICT_FORMULA_INPUT_PORT_INVALID_ERROR
    else:
        unknown_code = "strict-formula-output-port-unknown"
        unknown_message = _STRICT_FORMULA_OUTPUT_PORT_UNKNOWN_ERROR
        mismatch_code = "strict-formula-output-port-mismatch"
        mismatch_message = _STRICT_FORMULA_OUTPUT_PORT_INVALID_ERROR
    if not _is_record(raw):
        _add_diagnostic(diagnostics, _diagnostic(mismatch_code, mismatch_message, path))
        return

    contract = record["contract"]
    authoritative_map = _get(contract, "inputs" if role == "input" else "outputs")
    for key in _keys(raw):
        if not _has_own(authoritative_map, key):
            _add_diagnostic(diagnostics, _diagnostic(unknown_code, unknown_message, path))
            return

    envelope = {"inputs": raw} if role == "input" else {"outputs": raw}
    resolved = resolve_caller_narrowing(contract, envelope)
    resolved_ok = bool(_get(resolved, "ok"))
    resolved_map = (
        _get(resolved["value"], "inputs" if role == "input" else "outputs") if resolved_ok else None
    )
    authoritative_encoding = canonical_serialize(authoritative_map)
    resolved_encoding = "" if resolved_map is None else canonical_serialize(resolved_map)
    if (
        not resolved_ok
        or len(authoritative_encoding) == 0
        or authoritative_encoding != resolved_encoding
    ):
        _add_diagnostic(diagnostics, _diagnostic(mismatch_code, mismatch_message, path))


def _normalize_strict_port_map(raw: Any, role: str, index: int, diagnostics: dict[str, Any]) -> dict[str, Any]:
    field = "inputPorts" if role == "input" else "outputPorts"
    source: dict[str, Any] = {"id": "fa.calc.graph.compiler-node-ports.v1"}
    # An absent caller port map is ``undefined`` in JavaScript: leave the key out.
    if role == "input":
        if raw is not _UNDEF:
            source["inputs"] = raw
        source["outputs"] = {}
    else:
        source["inputs"] = {}
        if raw is not _UNDEF:
            source["outputs"] = raw
    source["completeness"] = "complete"
    source["status"] = "active"
    normalized = normalize_formula_contract(source)
    if not _get(normalized, "ok"):
        _add_diagnostic(
            diagnostics,
            _diagnostic(
                "strict-input-port-invalid" if role == "input" else "strict-output-port-invalid",
                _STRICT_INPUT_PORT_INVALID_ERROR if role == "input" else _STRICT_OUTPUT_PORT_INVALID_ERROR,
                f"nodes[{index}].{field}",
            ),
        )
        return {}
    return normalized["value"]["inputs"] if role == "input" else normalized["value"]["outputs"]


def _strict_input_output_port_conflicts(field_descriptor: dict[str, Any], raw_descriptor: Any) -> bool:
    if not _is_record(raw_descriptor):
        return False
    expected_type = _read(field_descriptor, "type")
    if "type" in raw_descriptor and not _strict_eq(raw_descriptor["type"], expected_type):
        return True
    if not _strict_eq(expected_type, "quantity"):
        for key in ("kind", "unit", "pressureReference"):
            if key in raw_descriptor and raw_descriptor[key] is not None:
                return True
        return False
    if "kind" in raw_descriptor and not _strict_eq(raw_descriptor["kind"], _read(field_descriptor, "kind")):
        return True
    if "pressureReference" in raw_descriptor and not _strict_eq(
        raw_descriptor["pressureReference"], _read(field_descriptor, "pressureReference")
    ):
        return True
    if "unit" not in raw_descriptor:
        return False
    if not isinstance(raw_descriptor["unit"], str):
        return True
    try:
        resolution = normalize_unit_token(field_descriptor.get("kind"), raw_descriptor["unit"])
        if not _strict_eq(resolution["unit"], _read(field_descriptor, "unit")):
            return True
        pressure_reference = resolution.get("pressureReference")
        if pressure_reference is not None and not _strict_eq(
            pressure_reference, _read(field_descriptor, "pressureReference")
        ):
            return True
    except Exception:  # noqa: BLE001 - any unit failure is a conflict, as in JS
        return True
    return False


def _strict_input_node_output_map(field_ports: dict[str, Any], raw: Any, index: int, diagnostics: dict[str, Any]) -> Any:
    if raw is None or raw is _UNDEF:
        return field_ports
    if not _is_record(raw):
        return raw
    merged: dict[str, Any] = {}
    for key in _keys(field_ports):
        merged[key] = _copy_record(field_ports[key])
    for key in _keys(raw):
        path = f"nodes[{index}].outputPorts.{key}"
        if not _has_own(field_ports, key):
            _add_diagnostic(
                diagnostics,
                _diagnostic("strict-input-output-port-unknown", _STRICT_INPUT_OUTPUT_PORT_UNKNOWN_ERROR, path),
            )
            continue
        if _strict_input_output_port_conflicts(field_ports[key], raw[key]):
            _add_diagnostic(
                diagnostics,
                _diagnostic("strict-input-output-port-conflict", _STRICT_INPUT_OUTPUT_PORT_CONFLICT_ERROR, path),
            )
            continue
        if _is_record(raw[key]):
            merged[key] = {**_copy_record(field_ports[key]), **_copy_record(raw[key])}
    return _js_ordered(list(merged.items()))


def _validate_input_fields(fields: Any, node_index: int, diagnostics: dict[str, Any]) -> list[Any]:
    if fields is _UNDEF:
        return []
    if not isinstance(fields, list):
        _add_diagnostic(
            diagnostics,
            _diagnostic("invalid-input-fields", _INVALID_INPUT_FIELD_ERROR, f"nodes[{node_index}].fields"),
        )
        return []

    valid_fields: list[Any] = []
    seen: set[str] = set()
    for index, field in enumerate(fields):
        path = f"nodes[{node_index}].fields[{index}]"
        valid = True
        if not _is_record(field):
            _add_diagnostic(diagnostics, _diagnostic("invalid-input-field", _INVALID_INPUT_FIELD_ERROR, path))
            continue

        field_id = field.get("id")
        if not _is_accepted_identifier(field_id):
            message = (
                _RESERVED_IDENTIFIER_ERROR
                if isinstance(field_id, str) and _has_reserved_control_character(field_id)
                else _INVALID_INPUT_FIELD_ERROR
            )
            _add_diagnostic(diagnostics, _diagnostic("invalid-input-field-id", message, f"{path}.id"))
            valid = False

        def metadata_error(suffix: str, path: str = path) -> None:
            _add_diagnostic(
                diagnostics,
                _diagnostic("invalid-input-field-metadata", _INVALID_INPUT_FIELD_ERROR, f"{path}{suffix}"),
            )

        if "quantityKind" in field:
            quantity_kind = field["quantityKind"]
            if (
                not isinstance(quantity_kind, str)
                or len(quantity_kind) == 0
                or _u16len(quantity_kind) > _MAX_STRING
            ):
                metadata_error(".quantityKind")
                valid = False
            else:
                try:
                    unit = field.get("unit")
                    if not isinstance(unit, str) or _u16len(unit) > _MAX_STRING:
                        raise _js.JsError("invalid unit")
                    normalize_unit_token(quantity_kind, unit)
                except Exception:  # noqa: BLE001 - any unit failure is invalid metadata
                    metadata_error(".unit")
                    valid = False
        elif "unit" in field:
            metadata_error(".unit")
            valid = False

        if "valueType" in field:
            value_type = field["valueType"]
            if (
                not isinstance(value_type, str)
                or _u16len(value_type) > _MAX_STRING
                or value_type not in _INPUT_VALUE_TYPES
            ):
                metadata_error(".valueType")
                valid = False
        if "quantityKind" in field and "valueType" in field:
            metadata_error("")
            valid = False
        label = field.get("label")
        if label is not None and (not isinstance(label, str) or _u16len(label) > _MAX_STRING):
            metadata_error(".label")
            valid = False

        if valid and field_id in seen:
            _add_diagnostic(
                diagnostics,
                _diagnostic(
                    "duplicate-node-port",
                    "calculation graph contains duplicate node port IDs.",
                    f"{path}.id",
                ),
            )
            valid = False
        if valid:
            seen.add(field_id)
            valid_fields.append(field)
    return valid_fields


def _build_node_records(snapshot: dict[str, Any], diagnostics: dict[str, Any], formula_definitions: dict[str, Any], mode: str) -> dict[str, Any]:
    raw_nodes = snapshot.get("nodes")
    nodes = raw_nodes if isinstance(raw_nodes, list) else []
    if not isinstance(raw_nodes, list):
        _add_diagnostic(diagnostics, _diagnostic("invalid-nodes", GRAPH_INVALID_ERROR, "nodes"))
    if len(nodes) > _MAX_NODES:
        _add_diagnostic(diagnostics, _diagnostic("graph-limit", GRAPH_LIMIT_ERROR, "nodes"))

    node_ids: set[str] = set()
    records: list[dict[str, Any]] = []
    public_nodes: list[Any] = []
    known_by_id: dict[str, dict[str, Any]] = {}

    for index, node in enumerate(nodes):
        info = _node_kind_info(node, index, diagnostics)
        if not info["valid"] or not _is_record(node):
            placeholder = {"invalid": True, "path": f"nodes[{index}]", "index": index}
            records.append({
                "executionNode": dict(placeholder),
                "publicNode": placeholder,
                "kind": info["kind"],
                "inputPorts": {},
                "outputPorts": {},
                "formulaInfo": None,
            })
            public_nodes.append(placeholder)
            continue

        node_id = node["id"]
        kind = node["kind"]
        if node_id in node_ids:
            _add_diagnostic(diagnostics, _diagnostic("duplicate-node-id", _DUPLICATE_NODE_ERROR, f"nodes[{index}].id"))
        node_ids.add(node_id)

        input_fields = (
            _validate_input_fields(node.get("fields", _UNDEF), index, diagnostics)
            if kind == "input"
            else []
        )
        if kind == "solver":
            _add_diagnostic(diagnostics, _diagnostic("solver-node", SOLVER_BOUNDARY_ERROR, f"nodes[{index}].kind"))
        _validate_port_identifiers(node.get("inputPorts"), f"nodes[{index}].inputPorts", diagnostics)
        _validate_port_identifiers(node.get("outputPorts"), f"nodes[{index}].outputPorts", diagnostics)
        formula = _formula_info(node, index, diagnostics, formula_definitions)
        field_ports = _fields_port_map(input_fields)
        if mode == "strict" and kind == "formula":
            contract_record = (
                _strict_formula_contract_record(node["formulaId"], index, diagnostics) if formula else None
            )
            if contract_record:
                _strict_formula_restatement(contract_record, node, index, "input", diagnostics)
                _strict_formula_restatement(contract_record, node, index, "output", diagnostics)
                if "contractRecord" not in formula:
                    formula["contractRecord"] = contract_record
                resolved_inputs = contract_record["contract"]["inputs"]
                resolved_outputs = contract_record["contract"]["outputs"]
            else:
                resolved_inputs = {}
                resolved_outputs = {}
        elif mode == "strict":
            resolved_inputs = _normalize_strict_port_map(
                node.get("inputPorts", _UNDEF), "input", index, diagnostics
            )
            output_source = (
                _strict_input_node_output_map(field_ports, node.get("outputPorts", _UNDEF), index, diagnostics)
                if kind == "input"
                else node.get("outputPorts", _UNDEF)
            )
            resolved_outputs = _normalize_strict_port_map(output_source, "output", index, diagnostics)
        else:
            explicit_inputs = _descriptor_map(node.get("inputPorts"))
            explicit_outputs = _descriptor_map(node.get("outputPorts"))
            metadata = formula.get("metadata") if formula else None
            formula_inputs = _get(metadata, "inputs")
            formula_outputs = _get(metadata, "outputs")
            resolved_inputs = _merge_descriptor_maps(
                {} if formula_inputs is None else formula_inputs, explicit_inputs
            )
            resolved_outputs = (
                _merge_descriptor_maps(field_ports, explicit_outputs)
                if kind == "input"
                else _merge_descriptor_maps(
                    {} if formula_outputs is None else formula_outputs, explicit_outputs
                )
            )

        execution_node = _normalize_data(node)
        # Keep caller-declared inputPorts unchanged for legacy execution.
        if "inputPorts" in node:
            execution_node["inputPorts"] = _copy_record(node["inputPorts"])
        if "outputPorts" in node:
            execution_node["outputPorts"] = _copy_record(node["outputPorts"])

        public_node = _normalize_data(node)
        public_node["resolvedPorts"] = {
            "inputs": _normalize_data(resolved_inputs),
            "outputs": _normalize_data(resolved_outputs),
            "inputDescriptors": _public_port_descriptors(resolved_inputs),
            "outputDescriptors": _public_port_descriptors(resolved_outputs),
        }
        formula_metadata = formula.get("metadata") if formula else None
        public_node["formula"] = _normalize_data(formula_metadata) if formula_metadata else None
        safe_formula_id = _get(formula_metadata, "id")
        public_node["safeFormulaId"] = safe_formula_id

        record = {
            "executionNode": execution_node,
            "publicNode": public_node,
            "kind": kind,
            "inputPorts": resolved_inputs,
            "outputPorts": resolved_outputs,
            "formulaInfo": formula,
        }
        records.append(record)
        public_nodes.append(public_node)
        if node_id not in known_by_id:
            known_by_id[node_id] = record

    return {"nodes": records, "publicNodes": public_nodes, "nodeIds": node_ids, "knownById": known_by_id}


def _build_edge_records(snapshot: dict[str, Any], node_state: dict[str, Any], diagnostics: dict[str, Any], mode: str) -> dict[str, Any]:
    raw_edges = snapshot.get("edges")
    edges = raw_edges if isinstance(raw_edges, list) else []
    if not isinstance(raw_edges, list):
        _add_diagnostic(diagnostics, _diagnostic("invalid-edges", GRAPH_INVALID_ERROR, "edges"))
    if len(edges) > _MAX_ARRAY:
        _add_diagnostic(diagnostics, _diagnostic("graph-limit", GRAPH_LIMIT_ERROR, "edges"))

    edge_ids: set[str] = set()
    incoming: dict[str, dict[str, bool]] = {}
    incoming_claims: dict[str, set[str]] = {}
    compatibility_candidates: list[dict[str, Any]] = []
    public_edges: list[Any] = []
    execution_edges: list[Any] = []
    known_by_id = node_state["knownById"]

    for index, edge in enumerate(edges):
        if not _edge_validity(edge, index, diagnostics):
            execution_edges.append(_normalize_data(edge))
            public_edges.append(_normalize_data(edge))
            continue
        if edge["id"] in edge_ids:
            _add_diagnostic(diagnostics, _diagnostic("duplicate-edge-id", _DUPLICATE_EDGE_ERROR, f"edges[{index}].id"))
        edge_ids.add(edge["id"])

        source_record = known_by_id.get(edge["source"])
        target_record = known_by_id.get(edge["target"])
        if not source_record:
            _add_diagnostic(
                diagnostics, _diagnostic("missing-source-node", _MISSING_SOURCE_NODE_ERROR, f"edges[{index}].source")
            )
        if not target_record:
            _add_diagnostic(
                diagnostics, _diagnostic("missing-target-node", _MISSING_TARGET_NODE_ERROR, f"edges[{index}].target")
            )

        source_port_resolved = (
            _has_own(source_record["outputPorts"], edge["sourcePort"]) if source_record else False
        )
        target_port_resolved = (
            _has_own(target_record["inputPorts"], edge["targetPort"]) if target_record else False
        )
        if (
            source_record
            and (mode == "strict" or len(source_record["outputPorts"]) > 0)
            and not source_port_resolved
        ):
            _add_diagnostic(
                diagnostics,
                _diagnostic("missing-source-port", _MISSING_SOURCE_PORT_ERROR, f"edges[{index}].sourcePort"),
            )
        if target_record and len(target_record["inputPorts"]) > 0 and not target_port_resolved:
            _add_diagnostic(
                diagnostics,
                _diagnostic("missing-target-port", _MISSING_TARGET_PORT_ERROR, f"edges[{index}].targetPort"),
            )

        claimed_ports = incoming_claims.setdefault(edge["target"], set())
        if edge["targetPort"] in claimed_ports:
            _add_diagnostic(
                diagnostics, _diagnostic("duplicate-incoming-edge", _DUPLICATE_INCOMING_ERROR, f"edges[{index}]")
            )
        claimed_ports.add(edge["targetPort"])

        structurally_resolved = bool(
            source_record and target_record and source_port_resolved and target_port_resolved
        )
        if mode != "strict" or structurally_resolved:
            incoming.setdefault(edge["target"], {})[edge["targetPort"]] = True
        if mode == "strict" and structurally_resolved:
            compatibility_candidates.append({
                "index": index,
                "source": source_record["outputPorts"][edge["sourcePort"]],
                "target": target_record["inputPorts"][edge["targetPort"]],
            })

        execution_edges.append(_normalize_data(edge))
        public_edges.append(_normalize_data(edge))

    return {
        "executionEdges": execution_edges,
        "publicEdges": public_edges,
        "edgeIds": edge_ids,
        "incoming": incoming,
        "compatibilityCandidates": compatibility_candidates,
    }


def _strict_edge_compatibility(candidates: Any, mode: str, diagnostics: dict[str, Any]) -> None:
    if mode != "strict" or not isinstance(candidates, list):
        return
    for candidate in candidates:
        path = f"edges[{candidate['index']}].compatibility"
        result = None
        try:
            raw = check_port_compatibility(candidate["source"], candidate["target"])
            snapshot = snapshot_caller_value(raw, True)
            if snapshot["ok"] and _is_record(snapshot["value"]):
                result = snapshot["value"]
        except Exception:  # noqa: BLE001 - package-owned fallback ignores raw exceptions
            pass

        if _get(result, "status") == "compatible" and _get(result, "compatible") is True:
            continue
        status = (
            "incompatible"
            if _get(result, "status") == "incompatible" and _get(result, "compatible") is False
            else "unproven"
        )
        emitted = False
        items = _get(result, "diagnostics")
        if isinstance(items, list):
            for item in items:
                code = _get(item, "code")
                if not _is_record(item) or not isinstance(code, str) or code not in _STRICT_EDGE_COMPATIBILITY_MESSAGES:
                    continue
                _add_diagnostic(diagnostics, _diagnostic(code, _STRICT_EDGE_COMPATIBILITY_MESSAGES[code], path))
                emitted = True
        if not emitted:
            _add_diagnostic(
                diagnostics,
                _diagnostic(
                    "edge-compatibility-incompatible" if status == "incompatible" else "edge-compatibility-unproven",
                    _STRICT_EDGE_COMPATIBILITY_INCOMPATIBLE_ERROR
                    if status == "incompatible"
                    else _STRICT_EDGE_COMPATIBILITY_UNPROVEN_ERROR,
                    path,
                ),
            )


def _graph_order(execution_nodes: list[Any], execution_edges: list[Any], diagnostics: dict[str, Any]) -> list[str]:
    ids = [
        node["id"]
        for node in execution_nodes
        if _is_record(node) and isinstance(node.get("id"), str)
    ]
    node_set: set[str] = set()
    outgoing: dict[str, list[str]] = {}
    indegree: dict[str, int] = {}
    for node_id in ids:
        node_set.add(node_id)
        outgoing[node_id] = []
        indegree[node_id] = 0

    for edge in execution_edges:
        if not _is_record(edge):
            continue
        source = edge.get("source")
        target = edge.get("target")
        if not isinstance(source, str) or source not in node_set:
            continue
        if not isinstance(target, str) or target not in node_set:
            continue
        outgoing[source].append(target)
        indegree[target] += 1

    queue = [node_id for node_id in ids if indegree[node_id] == 0]
    ordered: list[str] = []
    cursor = 0
    while cursor < len(queue):
        node_id = queue[cursor]
        cursor += 1
        ordered.append(node_id)
        for target in outgoing.get(node_id, []):
            indegree[target] -= 1
            if indegree[target] == 0:
                queue.append(target)

    if len(ordered) != len(ids):
        _add_diagnostic(diagnostics, _diagnostic("cycle", _CYCLE_ERROR, "edges"))
    return ordered


# --------------------------------------------------------------------------- strict availability


def _primitive_availability_value(value: Any) -> bool:
    return value is None or isinstance(value, (bool, str)) or _js.is_number(value)


def _primitive_availability_equal(left: Any, right: Any) -> bool:
    """``Object.is(left, right) || (left === 0 && right === 0)``."""
    if _js.is_number(left) and _js.is_number(right):
        if left != left and right != right:
            return True
        return left == right
    if left is _UNDEF or right is _UNDEF:
        return left is right
    if isinstance(left, (dict, list)) or isinstance(right, (dict, list)):
        return left is right
    if type(left) is not type(right):
        return False
    return left == right


def _availability_fact(outcome: str, value_known: bool = False, value: Any = _UNDEF) -> dict[str, Any]:
    return {"outcome": outcome, "valueKnown": value_known, "value": value}


def _condition_outcome(outcome: str) -> dict[str, str]:
    return {"outcome": outcome}


def _evaluate_availability_condition(condition: Any, fact_for: Any, depth: int = 0) -> dict[str, str]:
    if not _is_record(condition) or depth > _MAX_DEPTH:
        return _condition_outcome("unresolved")
    keys = _keys(condition)
    if len(keys) != 1:
        return _condition_outcome("unresolved")
    operator = keys[0]
    if operator in ("all", "any"):
        terms = condition[operator]
        if not isinstance(terms, list):
            return _condition_outcome("unresolved")
        unresolved = False
        for term in terms:
            result = _evaluate_availability_condition(term, fact_for, depth + 1)
            if operator == "all" and result["outcome"] == "false":
                return _condition_outcome("false")
            if operator == "any" and result["outcome"] == "true":
                return _condition_outcome("true")
            if result["outcome"] == "unresolved":
                unresolved = True
        if unresolved:
            return _condition_outcome("unresolved")
        return _condition_outcome("true" if operator == "all" else "false")
    if operator == "not":
        result = _evaluate_availability_condition(condition["not"], fact_for, depth + 1)
        if result["outcome"] == "unresolved":
            return result
        return _condition_outcome("false" if result["outcome"] == "true" else "true")
    if operator in ("present", "absent"):
        fact = fact_for(condition[operator], depth + 1)
        if not fact or fact["outcome"] == "unresolved":
            return _condition_outcome("unresolved")
        present = fact["outcome"] == "present"
        if operator == "present":
            return _condition_outcome("true" if present else "false")
        return _condition_outcome("false" if present else "true")
    if operator not in ("equals", "notEquals", "in", "notIn"):
        return _condition_outcome("unresolved")
    body = condition[operator]
    if not _is_record(body) or not isinstance(body.get("key"), str):
        return _condition_outcome("unresolved")
    fact = fact_for(body["key"], depth + 1)
    if not fact or fact["outcome"] != "present" or fact["valueKnown"] is not True:
        return _condition_outcome("unresolved")
    if operator in ("equals", "notEquals"):
        equal = _primitive_availability_equal(fact["value"], body.get("value", _UNDEF))
        return _condition_outcome("true" if (equal if operator == "equals" else not equal) else "false")
    values = body.get("values")
    if not isinstance(values, list):
        return _condition_outcome("unresolved")
    contains = any(_primitive_availability_equal(fact["value"], item) for item in values)
    return _condition_outcome("true" if (contains if operator == "in" else not contains) else "false")


def _strict_node_availability(record: dict[str, Any], node: dict[str, Any], incoming_ports: dict[str, bool] | None) -> tuple[Any, Any]:
    inputs = record["inputPorts"]
    parameters = node.get("parameters") if _is_record(node.get("parameters")) else None
    cache: dict[Any, dict[str, Any]] = {}
    visiting: set[Any] = set()

    def direct_fact(port_id: Any) -> dict[str, Any]:
        if incoming_ports and isinstance(port_id, str) and port_id in incoming_ports:
            return {"exists": True, "fact": _availability_fact("present")}
        if parameters is not None and _has_own(parameters, port_id):
            value = parameters[port_id if isinstance(port_id, str) else _js.to_str(port_id)]
            if value is None:
                return {"exists": True, "fact": _availability_fact("absent")}
            return {
                "exists": True,
                "fact": _availability_fact("present", _primitive_availability_value(value), value),
            }
        return {"exists": False, "fact": _availability_fact("absent")}

    def resolve_port(port_id: Any, depth: int = 0) -> dict[str, Any]:
        if depth > _MAX_DEPTH:
            return _availability_fact("unresolved")
        cache_key = _hashable_key(port_id)
        if cache_key in cache:
            return cache[cache_key]
        if not _has_own(inputs, port_id) or cache_key in visiting:
            return _availability_fact("unresolved")
        visiting.add(cache_key)
        descriptor = inputs[port_id if isinstance(port_id, str) else _js.to_str(port_id)]
        result = _availability_fact("unresolved")
        if _is_record(descriptor):
            applicability = _condition_outcome("true")
            if not _is_null(descriptor, "when"):
                applicability = _evaluate_availability_condition(
                    descriptor.get("when"),
                    lambda reference, _depth=0: condition_fact(reference, depth + 1, port_id),
                )
            if applicability["outcome"] == "false":
                result = {**_availability_fact("absent"), "inapplicable": True}
            elif applicability["outcome"] == "true":
                binding = direct_fact(port_id)
                default = descriptor.get("default", _UNDEF)
                if binding["exists"]:
                    result = binding["fact"]
                elif default is None:
                    result = _availability_fact("absent")
                elif not _is_record(default):
                    result = _availability_fact("unresolved")
                elif default.get("kind") == "literal":
                    value = default.get("value")
                    result = (
                        _availability_fact("unresolved")
                        if value is None
                        else _availability_fact("present", _primitive_availability_value(value), value)
                    )
                elif default.get("kind") == "copy":
                    source = default.get("from")
                    if isinstance(source, str) and _has_own(inputs, source):
                        source_fact = resolve_port(source, depth + 1)
                        result = _availability_fact(
                            source_fact["outcome"],
                            source_fact.get("valueKnown") is True,
                            source_fact.get("value", _UNDEF),
                        )
                    else:
                        result = _availability_fact("unresolved")
                elif default.get("kind") == "derived":
                    result = _availability_fact("unresolved")
        visiting.discard(cache_key)
        cache[cache_key] = result
        return result

    def condition_fact(port_id: Any, depth: int = 0, owner_port: Any = None) -> dict[str, Any]:
        binding = direct_fact(port_id)
        if binding["exists"]:
            return binding["fact"]
        if not _has_own(inputs, port_id):
            return _availability_fact("absent")
        key = _hashable_key(port_id)
        if _strict_eq(owner_port, port_id) and key in visiting:
            return _availability_fact("absent")
        if key in visiting:
            return _availability_fact("unresolved")
        return resolve_port(port_id, depth)

    return resolve_port, condition_fact


def _input_group_outcome(group: Any, resolve_port: Any) -> str:
    if not _is_record(group) or not isinstance(group.get("alternatives"), list):
        return "unresolved"
    alternatives = []
    for port_id in group["alternatives"]:
        if not isinstance(port_id, str):
            return "unresolved"
        alternatives.append(resolve_port(port_id))
    present: list[int] = []
    unresolved: list[int] = []
    absent = 0
    for index, alternative in enumerate(alternatives):
        outcome = _get(alternative, "outcome")
        if outcome == "present":
            present.append(index)
        elif outcome == "absent":
            absent += 1
        else:
            unresolved.append(index)

    kind = group.get("kind")
    if kind == "oneOf":
        if len(present) > 1:
            return "failed"
        if len(present) == 0:
            return "unresolved" if unresolved else "failed"
        return "unresolved" if unresolved else "satisfied"
    if kind == "allOf":
        if absent > 0:
            return "failed"
        return "unresolved" if unresolved else "satisfied"
    if kind != "atLeastOne":
        return "unresolved"
    if len(present) == 0:
        return "unresolved" if unresolved else "failed"
    if group.get("resolution") == "first-present":
        selected = present[0]
        if any(index < selected for index in unresolved):
            return "unresolved"
    return "satisfied"


def _strict_input_availability(node_state: dict[str, Any], execution_nodes: list[Any], incoming: dict[str, Any], mode: str, diagnostics: dict[str, Any]) -> None:
    if mode != "strict":
        return
    for index, node in enumerate(execution_nodes):
        record = node_state["nodes"][index] if index < len(node_state["nodes"]) else None
        if (
            not _is_record(node)
            or not record
            or not isinstance(node.get("kind"), str)
            or node["kind"] not in _STRICT_REQUIRED_NODE_KINDS
        ):
            continue
        formula_info = record.get("formulaInfo")
        contract_record = _get(formula_info, "contractRecord")
        contract = _get(contract_record, "contract")
        groups = (
            contract["inputGroups"]
            if contract and isinstance(_get(contract, "inputGroups"), list)
            else []
        )
        owned_ports: set[str] = set()
        for group in groups:
            if not _is_record(group) or not isinstance(group.get("alternatives"), list):
                continue
            for alternative in group["alternatives"]:
                if isinstance(alternative, str):
                    owned_ports.add(alternative)

        incoming_ports = incoming.get(node["id"]) if isinstance(node.get("id"), str) else None
        resolve_port, condition_fact = _strict_node_availability(record, node, incoming_ports)
        for group_index, group in enumerate(groups):
            group_when = _condition_outcome("true")
            if _is_record(group) and not _is_null(group, "when"):
                group_when = _evaluate_availability_condition(
                    group.get("when"), lambda port_id, _depth=0, _fact=condition_fact: _fact(port_id)
                )
            if group_when["outcome"] == "false":
                continue
            outcome = (
                "unresolved"
                if group_when["outcome"] == "unresolved"
                else _input_group_outcome(group, resolve_port)
            )
            path = f"nodes[{index}].inputGroups[{group_index}]"
            if outcome == "failed":
                _add_diagnostic(diagnostics, _diagnostic("strict-input-group", _STRICT_INPUT_GROUP_ERROR, path))
            elif outcome == "unresolved":
                _add_diagnostic(
                    diagnostics,
                    _diagnostic("strict-input-group-unresolved", _STRICT_INPUT_GROUP_AVAILABILITY_ERROR, path),
                )

        for port_id in _keys(record["inputPorts"]):
            if port_id in owned_ports:
                continue
            descriptor = record["inputPorts"][port_id]
            availability = resolve_port(port_id)
            path = f"nodes[{index}].inputPorts.{port_id}"
            if availability["outcome"] == "unresolved":
                _add_diagnostic(
                    diagnostics,
                    _diagnostic("strict-input-availability-unresolved", _STRICT_INPUT_AVAILABILITY_ERROR, path),
                )
            elif (
                availability["outcome"] == "absent"
                and availability.get("inapplicable") is not True
                and (not _is_record(descriptor) or descriptor.get("required", _UNDEF) is not False)
            ):
                _add_diagnostic(diagnostics, _diagnostic("strict-required-input", _STRICT_INPUT_ERROR, path))


# --------------------------------------------------------------------------- contract identity


def _contract_identity_string(value: Any) -> str:
    return value if _is_accepted_identifier(value) else _STRICT_CONTRACT_IDENTITY_INVALID


def _contract_identity_string_field(record: Any, key: str) -> str:
    if not _is_record(record) or key not in record:
        return _STRICT_CONTRACT_IDENTITY_MISSING
    return _contract_identity_string(record[key])


def _contract_identity_boolean_field(record: Any, key: str) -> Any:
    if not _is_record(record) or key not in record:
        return _STRICT_CONTRACT_IDENTITY_MISSING
    return record[key] if isinstance(record[key], bool) else _STRICT_CONTRACT_IDENTITY_INVALID


def _contract_identity_reason_codes(record: Any) -> list[str]:
    if not _is_record(record) or "reasonCodes" not in record:
        return [_STRICT_CONTRACT_IDENTITY_MISSING]
    reason_codes = record["reasonCodes"]
    if not isinstance(reason_codes, list) or len(reason_codes) > _MAX_ERRORS:
        return [_STRICT_CONTRACT_IDENTITY_INVALID]
    return _sorted_keys([_contract_identity_string(code) for code in reason_codes])


def _strict_contract_identity_authority_state(node: Any, formula_id: Any, record: Any) -> str:
    if (
        not _is_accepted_identifier(_get(node, "id"))
        or not _is_accepted_identifier(formula_id)
        or formula_id not in _SAFE_FORMULA_IDS
        or not _SAFE_FORMULA_DEFINITIONS.get(formula_id)
    ):
        return _STRICT_CONTRACT_IDENTITY_INVALID
    if not record:
        return _STRICT_CONTRACT_IDENTITY_MISSING
    contract = record.get("contract")
    if (
        not _catalog_state["schemaOk"]
        or not _catalog_state["integrityOk"]
        or not _strict_eq(record.get("status", _UNDEF), "complete")
        or record.get("complete") is not True
        or not _is_record(contract)
        or not _strict_eq(_read(contract, "schemaVersion"), _EXPECTED_GRAPH_PORT_CONTRACT_SCHEMA_VERSION)
        or not _strict_eq(_read(contract, "version"), _terminal_numeric_formula_version(formula_id))
        or not _strict_eq(_read(contract, "status"), "active")
    ):
        return _STRICT_CONTRACT_IDENTITY_INVALID
    try:
        return "accepted" if _contract_record_shape_is_consistent(record) else _STRICT_CONTRACT_IDENTITY_INVALID
    except Exception:  # noqa: BLE001
        return _STRICT_CONTRACT_IDENTITY_INVALID


def _strict_contract_identity_manifest(snapshot: dict[str, Any], mode: str) -> list[dict[str, Any]] | None:
    if mode != "strict":
        return None
    raw_nodes = snapshot.get("nodes")
    nodes = raw_nodes if isinstance(raw_nodes, list) else []
    manifest: list[dict[str, Any]] = []
    for index, node in enumerate(nodes):
        if not _is_record(node) or node.get("kind") != "formula":
            continue
        formula_id = (
            node["formulaId"]
            if _is_accepted_identifier(node.get("formulaId"))
            else _STRICT_CONTRACT_IDENTITY_INVALID
        )
        record = (
            None
            if formula_id == _STRICT_CONTRACT_IDENTITY_INVALID
            else _SAFE_FORMULA_CONTRACT_IDENTITY_RECORDS.get(formula_id)
        )
        contract = _get(record, "contract") if _is_record(_get(record, "contract")) else None
        manifest.append({
            "nodeIndex": index,
            "nodeId": node["id"] if _is_accepted_identifier(node.get("id")) else _STRICT_CONTRACT_IDENTITY_INVALID,
            "formulaId": formula_id,
            "authorityState": _strict_contract_identity_authority_state(node, formula_id, record),
            "catalogSchema": _catalog_state["schemaIdentity"],
            "catalogIntegrity": _catalog_state["integrityOk"],
            "graphContractSchema": _contract_identity_string_field(contract, "schemaVersion"),
            "outerFormulaId": _contract_identity_string_field(record, "formulaId"),
            "outerStatus": _contract_identity_string_field(record, "status"),
            "outerComplete": _contract_identity_boolean_field(record, "complete"),
            "outerReasonCodes": _contract_identity_reason_codes(record),
            "innerCompleteness": _contract_identity_string_field(contract, "completeness"),
            "innerStatus": _contract_identity_string_field(contract, "status"),
            "innerVersion": _contract_identity_string_field(contract, "version"),
            "authoritativeFingerprint": _contract_identity_string_field(record, "fingerprint"),
            "innerFingerprint": _contract_identity_string_field(contract, "fingerprint"),
        })

    def compare(left: dict[str, Any], right: dict[str, Any]) -> int:
        node_order = _compare_keys(left["nodeId"], right["nodeId"])
        if node_order != 0:
            return node_order
        formula_order = _compare_keys(left["formulaId"], right["formulaId"])
        if formula_order != 0:
            return formula_order
        return left["nodeIndex"] - right["nodeIndex"]

    return sorted(manifest, key=functools.cmp_to_key(compare))


# --------------------------------------------------------------------------- plans


def _plan_for(
    mode: str,
    normalized_template: dict[str, Any],
    public_nodes: list[Any],
    public_edges: list[Any],
    order: list[str],
    formula_definitions: dict[str, Any],
    diagnostics: dict[str, Any],
    template_hash: str,
    identity_hash: str,
) -> dict[str, Any]:
    formula_metadata = [_normalize_data(item["metadata"]) for item in formula_definitions.values()]

    def metadata_id(item: Any) -> Any:
        value = _get(item, "id")
        return "" if value is None else value

    formula_metadata.sort(
        key=functools.cmp_to_key(lambda left, right: _compare_keys(metadata_id(left), metadata_id(right)))
    )
    formula_ids = [_get(item, "id") for item in formula_metadata]
    return {
        "schema": GRAPH_COMPILED_PLAN_SCHEMA_VERSION,
        "schemaVersion": GRAPH_COMPILED_PLAN_SCHEMA_VERSION,
        "compilerVersion": GRAPH_COMPILER_VERSION,
        "mode": mode,
        "strictInputs": normalized_template.get("strictInputs") is True,
        "valid": diagnostics["invalid"] is not True,
        # templateIdentity remains the structural compatibility identity; identityHash also
        # covers the effective execution mode and strict-input semantics.
        "templateIdentity": template_hash,
        "templateHash": template_hash,
        "identityHash": identity_hash,
        "nodes": public_nodes,
        "edges": public_edges,
        "topologicalOrder": order,
        "formulaIds": formula_ids,
        "safeFormulaIds": formula_ids,
        "formulas": formula_metadata,
        "diagnostics": _bounded_diagnostics(diagnostics),
    }


def _invalid_plan(mode: str, diagnostics: dict[str, Any], normalized_template: Any = None) -> dict[str, Any]:
    plan = {
        "schema": GRAPH_COMPILED_PLAN_SCHEMA_VERSION,
        "schemaVersion": GRAPH_COMPILED_PLAN_SCHEMA_VERSION,
        "compilerVersion": GRAPH_COMPILER_VERSION,
        "mode": mode,
        "strictInputs": False,
        "valid": False,
        "templateIdentity": None,
        "templateHash": None,
        "identityHash": None,
        "nodes": [],
        "edges": [],
        "topologicalOrder": [],
        "formulaIds": [],
        "safeFormulaIds": [],
        "formulas": [],
        "diagnostics": _bounded_diagnostics(diagnostics),
    }
    if normalized_template is not None:
        nodes = _get(normalized_template, "nodes")
        edges = _get(normalized_template, "edges")
        plan["nodes"] = nodes if isinstance(nodes, list) else []
        plan["edges"] = edges if isinstance(edges, list) else []
    return plan


# --------------------------------------------------------------------------- compiled authority


class _CompiledRoot(dict):
    """A plain ``dict`` that can be weakly referenced, so the authority registry does not
    keep compiled roots alive (the JavaScript registry is a ``WeakMap``)."""

    __slots__ = ("__weakref__",)


_COMPILED_AUTHORITY: dict[int, tuple[weakref.ref, dict[str, Any]]] = {}


def _definition_authority_snapshot(definition: Any) -> dict[str, Any]:
    if not _is_record(definition):
        return {"keys": [], "metadata": {}, "calculate": None}
    keys = [key for key in _keys({k: None for k in definition if isinstance(k, str)})]
    metadata: dict[str, Any] = {}
    calculate = None
    for key in keys:
        if key == "calculate":
            calculate = definition[key]
        else:
            metadata[key] = _normalize_authority_data(definition[key])
    return {"keys": list(keys), "metadata": metadata, "calculate": calculate}


def _runtime_input_output_authorities(template: Any, plan: Any) -> dict[str, Any]:
    result: dict[str, Any] = {}
    template_nodes = template.get("nodes") if _has_own(template, "nodes") else None
    public_plan_nodes = plan.get("nodes") if _has_own(plan, "nodes") else None
    nodes = template_nodes if isinstance(template_nodes, list) else []
    plan_nodes = public_plan_nodes if isinstance(public_plan_nodes, list) else []
    for index, node in enumerate(nodes):
        if (
            not _is_record(node)
            or "kind" not in node
            or node["kind"] != "input"
            or "id" not in node
            or not _is_accepted_identifier(node["id"])
        ):
            continue
        plan_node = plan_nodes[index] if index < len(plan_nodes) else None
        resolved_ports = plan_node.get("resolvedPorts") if _has_own(plan_node, "resolvedPorts") else None
        public_outputs = resolved_ports.get("outputs") if _has_own(resolved_ports, "outputs") else None
        resolved = _normalize_data(public_outputs) if _is_record(public_outputs) else {}
        raw_fields = node.get("fields") if "fields" in node else None
        fields = raw_fields if isinstance(raw_fields, list) else []
        for field in fields:
            if (
                not _is_record(field)
                or "id" not in field
                or not _is_accepted_identifier(field["id"])
                or not isinstance(field.get("quantityKind"), str)
                or not isinstance(field.get("unit"), str)
                or field["quantityKind"] not in canonical_unit_by_kind
            ):
                continue
            descriptor = resolved.get(field["id"]) if field["id"] in resolved else None
            if not _is_record(descriptor):
                continue
            try:
                resolution = normalize_unit_token(field["quantityKind"], field["unit"])
            except Exception:  # noqa: BLE001
                continue
            descriptor["type"] = "quantity"
            descriptor["kind"] = field["quantityKind"]
            descriptor["unit"] = canonical_unit_by_kind[field["quantityKind"]]
            descriptor["pressureReference"] = (
                resolution.get("pressureReference") if field["quantityKind"] == "pressure" else None
            )
        result[node["id"]] = resolved
    return result


def _register_compiled_authority(compiled: _CompiledRoot) -> _CompiledRoot:
    formula_entries: dict[str, Any] = {}
    for formula_id, info in compiled["formulaDefinitions"].items():
        definition = info.get("definition") if _has_own(info, "definition") else None
        definition_authority = _definition_authority_snapshot(definition)
        contract_record = info.get("contractRecord") if _has_own(info, "contractRecord") else None
        formula_entries[formula_id] = {
            "formulaId": formula_id,
            "definition": definition,
            "definitionAuthority": definition_authority,
            "metadata": info.get("metadata") if _has_own(info, "metadata") else None,
            "contractRecord": contract_record,
            "capsule": {
                "formulaId": formula_id,
                "metadata": _normalize_authority_data(definition_authority["metadata"]),
                "contractRecord": _normalize_authority_data(contract_record),
            },
            "entryKeys": list(info) if _is_record(info) else [],
        }

    root_keys = list(compiled)
    root_descriptors = {
        key: {"enumerable": True, "configurable": True, "writable": True, "data": True}
        for key in root_keys
    }
    static_snapshot = {
        "plan": _normalize_data(compiled["plan"]),
        "template": _normalize_data(compiled["template"]),
        "order": _normalize_data(compiled["order"]),
        "diagnostics": _normalize_data(compiled["diagnostics"]),
    }
    capsule = {
        "plan": _normalize_data(compiled["plan"]),
        "template": _normalize_data(compiled["template"]),
        "order": _normalize_data(compiled["order"]),
        "diagnostics": _normalize_data(compiled["diagnostics"]),
        "inputOutputDescriptors": _runtime_input_output_authorities(compiled["template"], compiled["plan"]),
    }
    plan = compiled["plan"]
    authority = {
        "mode": _get(plan, "mode"),
        "valid": _get(plan, "valid") is True and len(compiled["diagnostics"]) == 0,
        "plan": plan,
        "template": compiled["template"],
        "order": compiled["order"],
        "formulaDefinitions": compiled["formulaDefinitions"],
        "diagnostics": compiled["diagnostics"],
        "formulaEntries": formula_entries,
        "rootPrototype": type(compiled),
        "rootKeys": root_keys,
        "rootDescriptors": root_descriptors,
        "staticSnapshot": static_snapshot,
        "capsule": capsule,
    }
    identity = id(compiled)

    def forget(_reference: weakref.ref, identity: int = identity) -> None:
        entry = _COMPILED_AUTHORITY.get(identity)
        if entry is not None and entry[0] is _reference:
            del _COMPILED_AUTHORITY[identity]

    _COMPILED_AUTHORITY[identity] = (weakref.ref(compiled, forget), authority)
    return compiled


def get_compiled_authority(compiled: Any) -> dict[str, Any] | None:
    """Internal-only lookup used by ``graph_engine``: the authority registered for exactly
    this compiled root object, or ``None``."""
    if compiled is None:
        return None
    entry = _COMPILED_AUTHORITY.get(id(compiled))
    if entry is None or entry[0]() is not compiled:
        return None
    return entry[1]


# --------------------------------------------------------------------------- compilation


def _compile_detached(snapshot: Any, mode: str, initial_diagnostics: dict[str, Any] | None = None) -> _CompiledRoot:
    diagnostics = _create_diagnostic_list(initial_diagnostics)
    if not _is_record(snapshot):
        _add_diagnostic(diagnostics, _diagnostic("invalid-template", GRAPH_INVALID_ERROR))
        plan = _invalid_plan(mode, diagnostics)
        return _register_compiled_authority(_CompiledRoot(
            plan=plan,
            template={"strictInputs": False, "nodes": [], "edges": []},
            order=[],
            formulaDefinitions={},
            diagnostics=plan["diagnostics"],
        ))

    normalized_template = _normalize_data(snapshot)
    if not isinstance(snapshot.get("nodes"), list) or not isinstance(snapshot.get("edges"), list):
        _add_diagnostic(diagnostics, _diagnostic("invalid-template", GRAPH_INVALID_ERROR))
    mode_strict_inputs = snapshot.get("strictInputs") is True
    normalized_template["strictInputs"] = mode_strict_inputs

    formula_definitions: dict[str, Any] = {}
    node_state = _build_node_records(snapshot, diagnostics, formula_definitions, mode)
    edge_state = _build_edge_records(snapshot, node_state, diagnostics, mode)
    execution_nodes = [record["executionNode"] for record in node_state["nodes"]]
    order = _graph_order(execution_nodes, edge_state["executionEdges"], diagnostics)
    _strict_edge_compatibility(edge_state["compatibilityCandidates"], mode, diagnostics)
    _strict_input_availability(node_state, execution_nodes, edge_state["incoming"], mode, diagnostics)

    normalized_template["nodes"] = execution_nodes
    normalized_template["edges"] = edge_state["executionEdges"]
    normalized_template["strictInputs"] = mode_strict_inputs
    template_hash = _hash_template(normalized_template)
    identity_payload: dict[str, Any] = {
        "engine": {
            "name": ENGINE_NAME,
            "version": ENGINE_VERSION,
            "formulaPackVersion": FORMULA_PACK_VERSION,
            "unitSystemVersion": UNIT_SYSTEM_VERSION,
        },
        "executionMode": mode,
        "strictInputs": normalized_template["strictInputs"] is True,
        "effectiveStrictInputs": mode == "strict" or normalized_template["strictInputs"] is True,
        "template": normalized_template,
    }
    if mode == "strict":
        identity_payload["contractIdentityManifest"] = _strict_contract_identity_manifest(snapshot, mode)
    identity_hash = _hash_template(identity_payload)
    plan = _plan_for(
        mode,
        normalized_template,
        node_state["publicNodes"],
        edge_state["publicEdges"],
        order,
        formula_definitions,
        diagnostics,
        template_hash,
        identity_hash,
    )
    return _register_compiled_authority(_CompiledRoot(
        plan=plan,
        template=normalized_template,
        order=order,
        formulaDefinitions=formula_definitions,
        diagnostics=plan["diagnostics"],
    ))


def compile_detached_template(snapshot: Any, options: Any = None) -> _CompiledRoot:
    if options is None:
        options = {}
    diagnostics = _create_diagnostic_list()
    requested = options.get("mode", _UNDEF) if isinstance(options, dict) else _UNDEF
    mode = requested if requested in ("strict", "legacy") else "legacy"
    if requested is not _UNDEF and not _strict_eq(requested, mode):
        _add_diagnostic(diagnostics, _diagnostic("invalid-mode", _INVALID_MODE_ERROR, "options.mode"))
    return _compile_detached(snapshot, mode, diagnostics)


def compile_template(template: Any, options: Any = None) -> dict[str, Any]:
    if options is None:
        options = {}
    options_snapshot = snapshot_caller_value(options)
    option_diagnostics = _create_diagnostic_list()
    mode = "legacy"
    if not options_snapshot["ok"]:
        _add_diagnostic(option_diagnostics, _diagnostic("boundary", options_snapshot["error"]))
    else:
        mode = _normalize_mode(options_snapshot["value"], option_diagnostics)

    template_snapshot = snapshot_caller_value(template)
    if not template_snapshot["ok"]:
        _add_diagnostic(option_diagnostics, _diagnostic("boundary", template_snapshot["error"]))
        return _invalid_plan(mode, option_diagnostics)
    compiled = _compile_detached(template_snapshot["value"], mode, option_diagnostics)
    return compiled["plan"]


def diagnostic_messages(plan: Any) -> list[Any]:
    if not _js.truthy(plan) or not isinstance(_get(plan, "diagnostics"), list):
        return [GRAPH_INVALID_ERROR]
    items = plan["diagnostics"]
    messages = []
    for item in items[:_MAX_ERRORS]:
        if item is None:
            raise _js.JsTypeError("Cannot read properties of null (reading 'message')")
        messages.append(_get(item, "message"))
    return messages


GRAPH_COMPILER_ERRORS = {
    "GRAPH_BOUNDARY_ERROR": GRAPH_BOUNDARY_ERROR,
    "GRAPH_LIMIT_ERROR": GRAPH_LIMIT_ERROR,
    "GRAPH_INVALID_ERROR": GRAPH_INVALID_ERROR,
    "SOLVER_BOUNDARY_ERROR": SOLVER_BOUNDARY_ERROR,
    "FORMULA_BOUNDARY_ERROR": FORMULA_BOUNDARY_ERROR,
}
