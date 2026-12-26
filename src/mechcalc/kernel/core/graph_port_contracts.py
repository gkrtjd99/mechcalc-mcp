"""Typed port contracts of calculation-graph nodes (port of ``core/graph-port-contracts.js``).

A contract is data only: no registry reference or callable crosses a public result boundary.
Every public function returns plain ``dict``/``list`` results with the JavaScript keys.

The JavaScript defends against runtime tampering (captured intrinsics, Proxy/accessor/prototype
checks, ``node:util`` brand checks, ``Object.freeze``); Python inputs are plain JSON values, so
those defenses are replaced by a plain type check: anything that is not
``dict``/``list``/``str``/``bool``/``int``/``float``/``None`` is rejected at the boundary.
"""

from __future__ import annotations

import functools
import hashlib
import math
from typing import Any

from mechcalc import _js
from mechcalc.kernel.core.units import canonical_unit_by_kind as _canonical_unit_by_kind
from mechcalc.kernel.core.units import normalize_unit_token as _normalize_unit_token


class _Undefined:
    """JavaScript ``undefined`` where the kernel tells it apart from ``null`` internally."""

    __slots__ = ()

    def __repr__(self) -> str:
        return "undefined"


_UNDEF: Any = _Undefined()

TYPE_NAMES = ("quantity", "number", "text", "boolean", "object", "validationList", "candidateSet")
QUANTITY_TYPE = "quantity"
PRESSURE_REFERENCES = ("gauge", "absolute", "differential", None)
NUMERIC_DOMAINS = ("finite", "finiteOrInfinity")
GROUP_KINDS = ("oneOf", "allOf", "atLeastOne")
GROUP_RESOLUTIONS = ("none", "first-present")
STATUS_NAMES = ("active", "deprecated", "review_required", "unknown")
COMPLETENESS_NAMES = ("complete", "partial", "unknown")
SHAPE_KINDS = ("opaque", "named", "record", "object", "array")
DEFAULT_KINDS = ("literal", "copy", "derived")

GRAPH_PORT_CONTRACT_SCHEMA_VERSION = "fa.calc.graph-port-contract.v1"

GRAPH_PORT_CONTRACT_LIMITS = {
    "maxDepth": 32,
    "maxNodes": 2048,
    "maxArrayLength": 256,
    "maxProperties": 256,
    "maxTerms": 128,
    "maxStringLength": 4096,
    "maxDiagnostics": 64,
    "maxDiagnosticLength": 192,
}
_MAX_DEPTH = 32
_MAX_NODES = 2048
_MAX_ARRAY_LENGTH = 256
_MAX_PROPERTIES = 256
_MAX_TERMS = 128
_MAX_STRING_LENGTH = 4096
_MAX_DIAGNOSTICS = 64
_MAX_DIAGNOSTIC_LENGTH = 192

DIAGNOSTIC_MESSAGES = {
    "boundary": "port contract input was rejected at the package-owned boundary.",
    "limit": "port contract input exceeds package-owned boundary limits.",
    "invalidRecord": "port contract descriptor must be a plain record.",
    "unsupportedKey": "port contract contains an unsupported key.",
    "invalidType": "port contract descriptor has an invalid type.",
    "invalidQuantityKind": "port contract quantity kind is invalid.",
    "invalidUnit": "port contract quantity unit is invalid.",
    "unsupportedUnitMetadata": "unit token carries semantic metadata that the current port contract schema cannot preserve.",
    "invalidPressureReference": "port contract pressure reference is invalid.",
    "pressureReferenceRequired": "pressure quantity requires an explicit pressure reference in strict mode.",
    "pressureReferenceForbidden": "pressure reference is only valid for quantity pressure descriptors.",
    "invalidRequired": "port contract required flag must be boolean.",
    "nullableNotSupported": "port contract descriptors are never nullable.",
    "invalidCondition": "port contract condition is not a supported closed expression.",
    "contradictoryCondition": "port contract condition contains contradictory terms.",
    "invalidDefault": "port contract default is not a supported closed specification.",
    "invalidDefaultValue": "literal default does not satisfy its normalized port descriptor.",
    "invalidDefaultReference": "copy default must reference an existing compatible input port.",
    "defaultCopyCycle": "copy defaults cannot contain self-referential or cyclic input chains.",
    "invalidDerivedIdentifier": "derived default annotation must be a stable bounded identifier.",
    "requiredDefaultConflict": "required input ports cannot declare defaults.",
    "outputDefault": "output port descriptors cannot declare defaults.",
    "invalidAllowedValues": "port contract allowed values must be unique bounded primitives.",
    "invalidNumericDomain": "port contract numeric domain is invalid for this type.",
    "invalidShape": "port contract shape is not a supported bounded shape.",
    "invalidItems": "array-shaped object contracts require a recursive items contract.",
    "invalidIdentifier": "port contract key must be a bounded own-key identifier.",
    "invalidFormula": "formula contract requires a bounded formula identifier.",
    "invalidFormulaField": "formula contract contains an invalid field.",
    "invalidGroup": "formula input group is not a supported closed group.",
    "groupUnsatisfiable": "formula input group is proven impossible under its port conditions.",
    "groupSatisfactionUnproven": "formula input group satisfiability exceeds the bounded proof subset and is blocking.",
    "unknownPortReference": "formula input group references an unknown input port.",
    "duplicateAlternative": "formula input group contains a duplicate alternative.",
    "invalidStatus": "formula contract status or completeness is invalid.",
    "callerUnknownPort": "caller narrowing cannot add an unknown port.",
    "callerWidening": "caller narrowing attempted to weaken the authoritative contract.",
    "callerImmutable": "caller narrowing cannot change formula-level groups or identity metadata.",
    "ambiguousCaller": "caller narrowing input matches both shorthand and envelope grammar.",
    "incompatibleType": "port contracts have incompatible types.",
    "incompatibleQuantity": "quantity kind, unit, or pressure reference is incompatible.",
    "incompatibleDomain": "numeric domains are incompatible.",
    "incompatibleAllowedValues": "allowed-value constraints are incompatible.",
    "incompatibleShape": "object shapes are incompatible.",
    "incompatibleItems": "recursive item contracts are incompatible.",
    "conditionUnproven": "condition implication is not proven by the closed implication subset.",
    "requirednessUnproven": "conditional or optional source requiredness is not proven.",
    "hashFailure": "port contract fingerprint could not be computed.",
}

REJECT_TAG = "graph-port-contract-rejection"
LIMIT_TAG = "graph-port-contract-limit"


class _Rejection(Exception):  # noqa: N818 - mirrors the thrown JS rejection record
    """The tagged record the JavaScript throws (``REJECT``/``LIMIT``)."""

    def __init__(self, tag: str, code: str, path: str | None) -> None:
        super().__init__(code)
        self.tag = tag
        self.code = code
        self.path = path


def _reject(code: str, path: str | None = None) -> _Rejection:
    return _Rejection(REJECT_TAG, code, path)


def _limit(path: str | None = None) -> _Rejection:
    return _Rejection(LIMIT_TAG, "limit", path)


def _throw_reject(code: str, path: str | None = None) -> Any:
    raise _reject(code, path)


def _throw_limit(path: str | None = None) -> Any:
    raise _limit(path)


# --- UTF-16 helpers (JS strings are UTF-16 code-unit sequences) ---------------------------------


def _u16len(text: str) -> int:
    if text.isascii():
        return len(text)
    return len(text) + sum(1 for character in text if ord(character) > 0xFFFF)


def _u16key(text: str) -> bytes:
    return text.encode("utf-16-be", "surrogatepass")


def _sorted_strings(values: Any) -> list[str]:
    return sorted(values, key=_u16key)


def _compare_strings(left: str, right: str) -> int:
    if left == right:
        return 0
    return -1 if _u16key(left) < _u16key(right) else 1


# --- small value helpers ------------------------------------------------------------------------


def _is_record(value: Any) -> bool:
    return isinstance(value, dict)


def _has_own(value: Any, key: str) -> bool:
    return isinstance(value, dict) and key in value


def _own_value(value: dict, key: str, fallback: Any = _UNDEF) -> Any:
    return value[key] if key in value else fallback


def _strict_eq(left: Any, right: Any) -> bool:
    """``left === right``."""
    if _js.is_number(left) and _js.is_number(right):
        return left == right
    if left is right:
        return True
    if isinstance(left, str) and isinstance(right, str):
        return left == right
    return False


def _includes(values: tuple | list, value: Any) -> bool:
    """``Array.prototype.includes`` over lists of strings and ``null``."""
    for item in values:
        if item is None:
            if value is None:
                return True
        elif isinstance(value, str) and item == value:
            return True
    return False


def _key_list(value: dict) -> list[str]:
    keys = list(value.keys())
    if len(keys) > _MAX_ARRAY_LENGTH:
        _throw_limit(None)
    for key in keys:
        if not isinstance(key, str):
            _throw_reject("boundary", None)
        if _u16len(key) > _MAX_STRING_LENGTH:
            _throw_limit(None)
    return keys


def _path_key(key: Any) -> str:
    if not isinstance(key, str):
        return "?"
    parts: list[str] = []
    count = 0
    for character in key:
        if count >= 48:
            break
        code = ord(character)
        if code > 0xFFFF:
            parts.append("?")
            count += 1
            if count < 48:
                parts.append("?")
                count += 1
            continue
        safe = (
            0x30 <= code <= 0x39
            or 0x41 <= code <= 0x5A
            or 0x61 <= code <= 0x7A
            or code in (0x2E, 0x2D, 0x5F)
        )
        parts.append(character if safe else "?")
        count += 1
    return "".join(parts) or "?"


def _diagnostic(code: Any, path: Any = None) -> dict[str, Any]:
    known = code if isinstance(code, str) and code in DIAGNOSTIC_MESSAGES else "boundary"
    item: dict[str, Any] = {
        "code": known,
        "severity": "error",
        "message": DIAGNOSTIC_MESSAGES[known],
    }
    if path is not None:
        raw = path if isinstance(path, str) else "?"
        item["path"] = raw[:_MAX_DIAGNOSTIC_LENGTH]
    return item


def _diagnostics_for(error: Any) -> list[dict[str, Any]]:
    if isinstance(error, _Rejection) and error.tag == REJECT_TAG:
        return [_diagnostic(error.code, error.path)]
    if isinstance(error, _Rejection) and error.tag == LIMIT_TAG:
        return [_diagnostic("limit", error.path)]
    return [_diagnostic("boundary", None)]


def _diagnostic_sort_key(item: Any) -> tuple[bytes, bytes, bytes]:
    if not isinstance(item, dict):
        return (b"", b"", b"")
    path = item.get("path")
    code = item.get("code")
    message = item.get("message")
    return (
        _u16key(path if isinstance(path, str) else ""),
        _u16key(code if isinstance(code, str) else ""),
        _u16key(message if isinstance(message, str) else ""),
    )


def _bounded_diagnostics(diagnostics: list[Any]) -> list[Any]:
    return sorted(diagnostics, key=_diagnostic_sort_key)[:_MAX_DIAGNOSTICS]


def _ok_result(value: Any) -> dict[str, Any]:
    return {"ok": True, "value": value, "diagnostics": []}


def _fail_result(error_or_diagnostics: Any) -> dict[str, Any]:
    diagnostics = (
        error_or_diagnostics
        if isinstance(error_or_diagnostics, list)
        else _diagnostics_for(error_or_diagnostics)
    )
    return {"ok": False, "value": None, "diagnostics": _bounded_diagnostics(diagnostics)}


# --- boundary snapshot --------------------------------------------------------------------------


def _snapshot_value(
    value: Any,
    state: dict[str, Any],
    depth: int = 0,
    allow_undefined: bool = False,
    allow_infinity: bool = False,
) -> Any:
    if value is None:
        return None
    if value is _UNDEF:
        if allow_undefined:
            return _UNDEF
        _throw_reject("boundary", None)
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        if _u16len(value) > _MAX_STRING_LENGTH:
            _throw_limit(None)
        return value
    if _js.is_number(value):
        if _js.is_finite(value):
            return value + 0 if value == 0 else value
        if allow_infinity and isinstance(value, float) and math.isinf(value):
            return value
        _throw_reject("boundary", None)
    if callable(value):
        _throw_reject("boundary", None)
    if depth > _MAX_DEPTH:
        _throw_limit(None)
    if type(value) not in (dict, list):
        _throw_reject("boundary", None)
    identity = id(value)
    if identity in state["active"]:
        _throw_reject("boundary", None)
    if state["nodes"] >= _MAX_NODES:
        _throw_limit(None)
    state["active"].add(identity)
    state["nodes"] += 1
    try:
        if isinstance(value, list):
            # Reflect.ownKeys(array) lists every index plus "length".
            if len(value) + 1 > _MAX_ARRAY_LENGTH:
                _throw_limit(None)
            return [
                _snapshot_value(item, state, depth + 1, allow_undefined, allow_infinity)
                for item in value
            ]
        keys = _sorted_strings(_key_list(value))
        clone: dict[str, Any] = {}
        for key in keys:
            clone[key] = _snapshot_value(
                value[key], state, depth + 1, allow_undefined, allow_infinity
            )
        return clone
    finally:
        state["active"].discard(identity)


def _snapshot_caller(
    value: Any, allow_undefined: bool = False, allow_infinity: bool = False
) -> dict[str, Any]:
    try:
        state: dict[str, Any] = {"active": set(), "nodes": 0}
        return {
            "ok": True,
            "value": _snapshot_value(value, state, 0, allow_undefined, allow_infinity),
        }
    except Exception as error:  # noqa: BLE001 - JS catches every throw here
        return {"ok": False, "error": error}


def _snapshot_formula_definition(value: Any) -> dict[str, Any]:
    if type(value) is not dict:
        return {"ok": False, "error": _reject("boundary", None)}
    keys = _sorted_strings(_key_list(value))
    clone: dict[str, Any] = {}
    for key in keys:
        item = value[key]
        if key == "calculate":
            if not callable(item):
                return {"ok": False, "error": _reject("boundary", None)}
            continue
        if callable(item):
            return {"ok": False, "error": _reject("boundary", None)}
        child = _snapshot_caller(item, True, False)
        if not child["ok"]:
            return child
        clone[key] = child["value"]
    return {"ok": True, "value": clone}


def _require_allowed_keys(record: dict, allowed: Any, path: str) -> None:
    allowed_set = set(allowed)
    for key in _sorted_strings(_key_list(record)):
        if key not in allowed_set:
            _throw_reject("unsupportedKey", f"{path}.{_path_key(key)}")


def _require_safe_text(
    value: Any, path: str, non_empty: bool = True, code: str = "invalidIdentifier"
) -> str:
    """Bounded UTF-16 text without C0/C1 controls, DEL, NEL or line/paragraph separators."""
    if not isinstance(value, str):
        _throw_reject(code, path)
    length = _u16len(value)
    if length > _MAX_STRING_LENGTH or (non_empty and length == 0):
        if length > _MAX_STRING_LENGTH:
            _throw_limit(path)
        _throw_reject(code, path)
    for character in value:
        unit = ord(character)
        if unit <= 0x1F or 0x7F <= unit <= 0x9F or unit in (0x2028, 0x2029):
            _throw_reject(code, path)
    return value


def _require_string(value: Any, path: str, non_empty: bool = True) -> str:
    return _require_safe_text(value, path, non_empty, "invalidIdentifier")


def _own_key(value: Any, path: str) -> str:
    return _require_string(value, path, True)


def _normalize_unit(kind: str, raw_unit: Any, path: str) -> dict[str, Any]:
    token = _canonical_unit_by_kind.get(kind, _UNDEF) if raw_unit is _UNDEF else raw_unit
    if not isinstance(token, str) or _u16len(token) > _MAX_STRING_LENGTH:
        if isinstance(token, str) and _u16len(token) > _MAX_STRING_LENGTH:
            _throw_limit(path)
        _throw_reject("invalidUnit", path)
    _require_safe_text(token, path, True, "invalidUnit")
    try:
        resolution = _normalize_unit_token(kind, token)
    except Exception:  # noqa: BLE001 - any unit failure is an invalid unit
        _throw_reject("invalidUnit", path)
    if resolution.get("semanticDenominator") is not None:
        _throw_reject("unsupportedUnitMetadata", path)
    reference = resolution.get("pressureReference")
    return {"unit": resolution["unit"], "pressureReference": reference}


# --- primitives ---------------------------------------------------------------------------------


def _primitive_kind(value: Any) -> str | None:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if _js.is_number(value):
        return "number"
    if isinstance(value, str):
        return "string"
    return None


def _is_primitive_term(value: Any, allow_infinity: bool = False) -> bool:
    kind = _primitive_kind(value)
    if kind is None:
        return False
    if kind == "number":
        if value != value:
            return False
        return allow_infinity or _js.is_finite(value)
    return True


_PRIMITIVE_RANK = {"null": 0, "boolean": 1, "number": 2, "string": 3}


def _same_value(left: Any, right: Any) -> bool:
    """``Object.is``."""
    if _js.is_number(left) and _js.is_number(right):
        if left != left and right != right:
            return True
        if left == 0 and right == 0:
            return math.copysign(1.0, float(left)) == math.copysign(1.0, float(right))
        return left == right
    if left is right:
        return True
    if isinstance(left, str) and isinstance(right, str):
        return left == right
    return False


def _compare_primitives(left: Any, right: Any) -> int:
    left_kind = _primitive_kind(left)
    right_kind = _primitive_kind(right)
    left_rank = _PRIMITIVE_RANK.get(left_kind)  # type: ignore[arg-type]
    right_rank = _PRIMITIVE_RANK.get(right_kind)  # type: ignore[arg-type]
    if left_rank != right_rank:
        return left_rank - right_rank  # type: ignore[operator]
    if left_kind == "null":
        return 0
    if left_kind == "boolean":
        return 0 if left is right else (1 if left else -1)
    if left_kind == "number":
        if _same_value(left, right):
            return 0
        if left == math.inf:
            return 1
        if right == math.inf:
            return -1
        if left == -math.inf:
            return -1
        if right == -math.inf:
            return 1
        return -1 if left < right else 1
    return _compare_strings(left, right)


def _primitive_equal(left: Any, right: Any) -> bool:
    return _same_value(left, right) or (
        _js.is_number(left) and _js.is_number(right) and left == 0 and right == 0
    )


def _normalize_primitive_array(raw: Any, path: str, allow_infinity: bool = False) -> list[Any]:
    if not isinstance(raw, list):
        _throw_reject("invalidAllowedValues", path)
    if len(raw) > _MAX_ARRAY_LENGTH:
        _throw_limit(path)
    values: list[Any] = []
    for index, raw_value in enumerate(raw):
        value = raw_value + 0 if _js.is_number(raw_value) and raw_value == 0 else raw_value
        if not _is_primitive_term(value, allow_infinity):
            _throw_reject("invalidAllowedValues", f"{path}[{index}]")
        if not any(_primitive_equal(seen, value) for seen in values):
            values.append(value)
    return sorted(values, key=functools.cmp_to_key(_compare_primitives))


# --- canonical encoding and hashing -------------------------------------------------------------


def _canonical_encode(value: Any) -> str:
    if value is None:
        return "null"
    if value is _UNDEF:
        return "undefined"
    if isinstance(value, bool):
        return "boolean:true" if value else "boolean:false"
    if _js.is_number(value):
        if value != value:
            _throw_reject("boundary", None)
        if value == 0:
            return "number:0"
        if value == math.inf:
            return "number:+Infinity"
        if value == -math.inf:
            return "number:-Infinity"
        return f"number:{_js.num_str(value)}"
    if isinstance(value, str):
        return f"string:{_js.json_quote(value)}"
    if isinstance(value, list):
        return "array:[" + ",".join(_canonical_encode(item) for item in value) + "]"
    if isinstance(value, dict):
        entries = [
            f"{_js.json_quote(key)}:{_canonical_encode(value[key])}"
            for key in _sorted_strings(value.keys())
        ]
        return "object:{" + ",".join(entries) + "}"
    _throw_reject("boundary", None)
    return ""


def canonical_serialize(value: Any) -> str:
    try:
        snapshot = _snapshot_caller(value, True, True)
        if not snapshot["ok"]:
            return ""
        return _canonical_encode(snapshot["value"])
    except Exception:  # noqa: BLE001
        return ""


def hash_canonical(value: Any) -> str | None:
    try:
        snapshot = _snapshot_caller(value, True, True)
        if not snapshot["ok"]:
            return None
        encoded = _canonical_encode(snapshot["value"])
        return hashlib.sha256(encoded.encode("utf-8")).hexdigest()
    except Exception:  # noqa: BLE001
        return None


# --- conditions ---------------------------------------------------------------------------------


def _normalize_condition_internal(
    raw: Any, depth: int = 0, term_state: dict[str, int] | None = None
) -> dict:
    if term_state is None:
        term_state = {"count": 0}
    if not _is_record(raw):
        _throw_reject("invalidCondition", "when")
    if depth > _MAX_DEPTH:
        _throw_limit("when")
    term_state["count"] += 1
    if term_state["count"] > _MAX_TERMS:
        _throw_limit("when")
    keys = _key_list(raw)
    if len(keys) != 1:
        _throw_reject("invalidCondition", "when")
    operator = keys[0]
    operand = raw[operator]
    if operator in ("all", "any"):
        if not isinstance(operand, list):
            _throw_reject("invalidCondition", f"when.{operator}")
        if len(operand) > _MAX_TERMS:
            _throw_limit(f"when.{operator}")
        terms = [_normalize_condition_internal(item, depth + 1, term_state) for item in operand]
        encoded = [(_canonical_encode(term), term) for term in terms]
        encoded.sort(key=lambda pair: _u16key(pair[0]))
        unique = []
        encodings: set[str] = set()
        for encoding, term in encoded:
            if encoding not in encodings:
                encodings.add(encoding)
                unique.append(term)
        return {operator: unique}
    if operator == "not":
        return {"not": _normalize_condition_internal(operand, depth + 1, term_state)}
    if operator in ("present", "absent"):
        key = operand
        if _is_record(operand):
            _require_allowed_keys(operand, ["key"], f"when.{operator}")
            if not _has_own(operand, "key"):
                _throw_reject("invalidCondition", f"when.{operator}")
            key = operand["key"]
        return {operator: _own_key(key, f"when.{operator}")}
    if operator in ("equals", "notEquals", "in", "notIn"):
        listed = operator in ("in", "notIn")
        key: Any = _UNDEF
        value: Any = _UNDEF
        values: Any = _UNDEF
        if isinstance(operand, list):
            if len(operand) != 2:
                _throw_reject("invalidCondition", f"when.{operator}")
            key = operand[0]
            if listed:
                values = operand[1]
            else:
                value = operand[1]
        elif _is_record(operand):
            key_field = (
                "key"
                if _has_own(operand, "key")
                else "field"
                if _has_own(operand, "field")
                else None
            )
            if not key_field:
                _throw_reject("invalidCondition", f"when.{operator}")
            key = operand[key_field]
            if listed:
                if not _has_own(operand, "values"):
                    _throw_reject("invalidCondition", f"when.{operator}")
                values = operand["values"]
                _require_allowed_keys(operand, [key_field, "values"], f"when.{operator}")
            else:
                if not _has_own(operand, "value"):
                    _throw_reject("invalidCondition", f"when.{operator}")
                value = operand["value"]
                _require_allowed_keys(operand, [key_field, "value"], f"when.{operator}")
        else:
            _throw_reject("invalidCondition", f"when.{operator}")
        normalized_key = _own_key(key, f"when.{operator}")
        body: dict[str, Any] = {"key": normalized_key}
        if listed:
            body["values"] = _normalize_primitive_array(values, f"when.{operator}.values")
        else:
            if not _is_primitive_term(value, False):
                _throw_reject("invalidCondition", f"when.{operator}.value")
            body["value"] = value
        return {operator: body}
    _throw_reject("invalidCondition", f"when.{_path_key(operator)}")
    return {}


_INVERTED = {
    "present": "absent",
    "absent": "present",
    "equals": "notEquals",
    "notEquals": "equals",
    "in": "notIn",
    "notIn": "in",
}


def _condition_leaf_info(condition: dict, negated: bool = False) -> dict[str, Any] | None:
    keys = _key_list(condition)
    if len(keys) != 1:
        return None
    raw_operator = keys[0]
    if raw_operator == "not":
        return _condition_leaf_info(condition["not"], not negated)
    if raw_operator in ("all", "any"):
        return None
    operator = _INVERTED.get(raw_operator) if negated else raw_operator
    if operator is None:
        return None
    if operator in ("present", "absent"):
        return {"op": operator, "key": condition[raw_operator]}
    if operator in ("equals", "notEquals"):
        return {
            "op": operator,
            "key": condition[raw_operator]["key"],
            "value": condition[raw_operator]["value"],
        }
    if operator in ("in", "notIn"):
        return {
            "op": operator,
            "key": condition[raw_operator]["key"],
            "values": condition[raw_operator]["values"],
        }
    return None


def _primitive_array_contains(values: list[Any], value: Any) -> bool:
    return any(_primitive_equal(item, value) for item in values)


def _flatten_conjunctive_terms(condition: dict, target: list[dict]) -> None:
    keys = _key_list(condition)
    if len(keys) == 1 and keys[0] == "all":
        for term in condition["all"]:
            _flatten_conjunctive_terms(term, target)
        return
    target.append(condition)


def _check_conjunctive_contradiction(terms: list[dict]) -> bool:
    by_key: dict[Any, list[dict[str, Any]]] = {}
    for term in terms:
        info = _condition_leaf_info(term)
        if not info:
            continue
        by_key.setdefault(info["key"], []).append(info)
    for items in by_key.values():
        has_present = any(item["op"] == "present" for item in items)
        has_absent = any(item["op"] == "absent" for item in items)
        has_comparison = any(item["op"] in ("equals", "notEquals", "in", "notIn") for item in items)
        if has_present and has_absent:
            return True
        if has_absent and has_comparison:
            return True
        equals: Any = _UNDEF
        has_equals = False
        allowed: list[Any] | None = None
        excluded: list[Any] = []
        for item in items:
            op = item["op"]
            if op == "equals":
                if has_equals and not _primitive_equal(equals, item["value"]):
                    return True
                has_equals = True
                equals = item["value"]
                if allowed is not None and not _primitive_array_contains(allowed, item["value"]):
                    return True
            elif op == "in":
                if len(item["values"]) == 0:
                    return True
                allowed = (
                    item["values"]
                    if allowed is None
                    else [
                        value
                        for value in allowed
                        if _primitive_array_contains(item["values"], value)
                    ]
                )
                if len(allowed) == 0:
                    return True
                if has_equals and not _primitive_array_contains(allowed, equals):
                    return True
            elif op == "notEquals":
                if has_equals and _primitive_equal(equals, item["value"]):
                    return True
                if not _primitive_array_contains(excluded, item["value"]):
                    excluded.append(item["value"])
            elif op == "notIn":
                for value in item["values"]:
                    if not _primitive_array_contains(excluded, value):
                        excluded.append(value)
                    if has_equals and _primitive_equal(equals, value):
                        return True
        if allowed is not None and not any(
            not _primitive_array_contains(excluded, value) for value in allowed
        ):
            return True
    return False


def _condition_is_unsatisfiable(condition: dict) -> bool:
    keys = _key_list(condition)
    if len(keys) != 1:
        return True
    operator = keys[0]
    if operator == "all":
        flattened: list[dict] = []
        for term in condition["all"]:
            if _condition_is_unsatisfiable(term):
                return True
            _flatten_conjunctive_terms(term, flattened)
        return _check_conjunctive_contradiction(flattened)
    if operator == "any":
        terms = condition["any"]
        if len(terms) == 0:
            return True
        return all(_condition_is_unsatisfiable(term) for term in terms)
    if operator == "not":
        return False
    if operator == "in":
        return len(condition["in"]["values"]) == 0
    return False


def normalize_condition(raw: Any) -> dict[str, Any]:
    snapshot = _snapshot_caller(raw)
    if not snapshot["ok"]:
        return _fail_result(snapshot["error"])
    try:
        value = _normalize_condition_internal(snapshot["value"])
        if (
            _condition_is_unsatisfiable(value)
            or _condition_satisfiability_status(value) == "unsatisfiable"
        ):
            return _fail_result(_reject("contradictoryCondition", "when"))
        return _ok_result(value)
    except Exception as error:  # noqa: BLE001
        return _fail_result(error)


def _lookup_own_scalar(context: Any, key: str) -> dict[str, Any]:
    if not _is_record(context) or key not in context:
        return {"state": "unresolved", "key": key}
    value = context[key]
    if value is _UNDEF or not _is_primitive_term(value, True):
        return {"state": "unresolved", "key": key}
    return {"state": "resolved", "value": value, "key": key}


def _add_unresolved(items: list[Any], key: Any) -> None:
    for item in items:
        if _strict_eq(item, key):
            return
    items.append(key)


def _evaluate_condition_internal(condition: dict, context: dict) -> dict[str, Any]:
    keys = _key_list(condition)
    if len(keys) != 1:
        return {"outcome": "unresolved", "unresolved": []}
    op = keys[0]
    if op in ("all", "any"):
        unresolved: list[Any] = []
        has_unresolved = False
        for term in condition[op]:
            result = _evaluate_condition_internal(term, context)
            if op == "all" and result["outcome"] == "false":
                return {"outcome": "false", "unresolved": []}
            if op == "any" and result["outcome"] == "true":
                return {"outcome": "true", "unresolved": []}
            if result["outcome"] == "unresolved":
                has_unresolved = True
                for key in result["unresolved"]:
                    _add_unresolved(unresolved, key)
        if has_unresolved:
            return {"outcome": "unresolved", "unresolved": _sorted_strings(unresolved)}
        return {"outcome": "true" if op == "all" else "false", "unresolved": []}
    if op == "not":
        result = _evaluate_condition_internal(condition["not"], context)
        if result["outcome"] == "unresolved":
            return result
        return {"outcome": "false" if result["outcome"] == "true" else "true", "unresolved": []}
    if op in ("present", "absent"):
        present = condition[op] in context
        outcome = (
            ("true" if present else "false")
            if op == "present"
            else ("false" if present else "true")
        )
        return {"outcome": outcome, "unresolved": []}
    body = condition[op]
    lookup = _lookup_own_scalar(context, body["key"])
    if lookup["state"] != "resolved":
        return {"outcome": "unresolved", "unresolved": [body["key"]]}
    if op == "equals":
        return {
            "outcome": "true" if _primitive_equal(lookup["value"], body["value"]) else "false",
            "unresolved": [],
        }
    if op == "notEquals":
        return {
            "outcome": "false" if _primitive_equal(lookup["value"], body["value"]) else "true",
            "unresolved": [],
        }
    contains = _primitive_array_contains(body["values"], lookup["value"])
    return {
        "outcome": "true" if (contains if op == "in" else not contains) else "false",
        "unresolved": [],
    }


CONDITION_PROOF_ASSIGNMENT_LIMIT = 8192


def _add_condition_domain_value(values: list[Any], value: Any) -> None:
    if not _primitive_array_contains(values, value):
        values.append(value)


def _collect_condition_domains(
    condition: dict,
    domains: dict[str, list[Any]],
    comparison_keys: set[str],
    presence_keys: set[str],
) -> None:
    keys = _key_list(condition)
    if len(keys) != 1:
        return
    op = keys[0]
    if op in ("all", "any"):
        for term in condition[op]:
            _collect_condition_domains(term, domains, comparison_keys, presence_keys)
        return
    if op == "not":
        _collect_condition_domains(condition["not"], domains, comparison_keys, presence_keys)
        return
    presence = op in ("present", "absent")
    key = condition[op] if presence else condition[op]["key"]
    if presence:
        presence_keys.add(key)
    else:
        comparison_keys.add(key)
    values = domains.setdefault(key, [])
    if op in ("equals", "notEquals"):
        _add_condition_domain_value(values, condition[op]["value"])
    elif op in ("in", "notIn"):
        for value in condition[op]["values"]:
            _add_condition_domain_value(values, value)


def _other_condition_value(values: list[Any], key_index: int) -> str:
    candidate = f"__fa_condition_other_{key_index}__"
    while _primitive_array_contains(values, candidate):
        candidate += "_"
    return candidate


def _condition_proof_domains(conditions: list[dict]) -> dict[str, Any]:
    domains: dict[str, list[Any]] = {}
    comparison_keys: set[str] = set()
    presence_keys: set[str] = set()
    for condition in conditions:
        _collect_condition_domains(condition, domains, comparison_keys, presence_keys)
    ordered_keys = _sorted_strings(domains.keys())
    options: list[list[Any]] = []
    assignment_count = 1
    for index, key in enumerate(ordered_keys):
        values = domains[key]
        present_values: list[Any] = []
        # Own undefined is a separate equivalence class only when the same key is observed by
        # both presence and comparison operators.
        if key in comparison_keys and key in presence_keys:
            present_values.append(_UNDEF)
        present_values.extend(values)
        present_values.append(_other_condition_value(values, index))
        options.append(present_values)
        assignment_count *= len(present_values) + 1
        if assignment_count > CONDITION_PROOF_ASSIGNMENT_LIMIT:
            return {"status": "unproven", "keys": ordered_keys, "options": options}
    return {"status": "bounded", "keys": ordered_keys, "options": options}


def _walk_condition_assignments(proof: dict[str, Any], visit: Any) -> bool:
    if proof["status"] != "bounded":
        return False
    context: dict[str, Any] = {}
    keys = proof["keys"]
    options = proof["options"]

    def walk(index: int) -> bool:
        if index == len(keys):
            return visit(context) is True
        key = keys[index]
        if walk(index + 1):
            return True
        for value in options[index]:
            context[key] = value
            if walk(index + 1):
                return True
        context.pop(key, None)
        return False

    return walk(0)


def _condition_satisfiability_status(condition: dict) -> str:
    proof = _condition_proof_domains([condition])
    if proof["status"] != "bounded":
        return "unproven"
    satisfiable = _walk_condition_assignments(
        proof, lambda context: _evaluate_condition_internal(condition, context)["outcome"] == "true"
    )
    return "satisfiable" if satisfiable else "unsatisfiable"


def _bounded_condition_implication(source: dict, target: dict) -> str:
    proof = _condition_proof_domains([source, target])
    if proof["status"] != "bounded":
        return "unproven"
    found = {"counterexample": False}

    def visit(context: dict) -> bool:
        if _evaluate_condition_internal(source, context)["outcome"] != "true":
            return False
        if _evaluate_condition_internal(target, context)["outcome"] == "true":
            return False
        found["counterexample"] = True
        return True

    _walk_condition_assignments(proof, visit)
    return "unproven" if found["counterexample"] else "proven"


def evaluate_condition(condition: Any, context: Any = None) -> dict[str, Any]:
    normalized = normalize_condition(condition)
    if not normalized["ok"]:
        return {"outcome": "unresolved", "unresolved": [], "diagnostics": normalized["diagnostics"]}
    snapshot = _snapshot_caller(context, True, True)
    if not snapshot["ok"]:
        return {
            "outcome": "unresolved",
            "unresolved": [],
            "diagnostics": _diagnostics_for(snapshot["error"]),
        }
    try:
        if not _is_record(snapshot["value"]):
            _throw_reject("invalidRecord", "context")
        result = _evaluate_condition_internal(normalized["value"], snapshot["value"])
        result["diagnostics"] = []
        return result
    except Exception as error:  # noqa: BLE001
        return {"outcome": "unresolved", "unresolved": [], "diagnostics": _diagnostics_for(error)}


# --- defaults -----------------------------------------------------------------------------------


def _normalize_default_internal(raw: Any, path: str = "default") -> dict[str, Any]:
    if not _is_record(raw):
        _throw_reject("invalidDefault", path)
    keys = _key_list(raw)
    if len(keys) == 0:
        _throw_reject("invalidDefault", path)
    value: Any = _UNDEF
    source: Any = _UNDEF
    annotation: Any = _UNDEF
    has_kind = _has_own(raw, "kind")
    has_type = _has_own(raw, "type")
    if has_kind or has_type:
        if (has_kind and has_type) or len(keys) != 2:
            _throw_reject("invalidDefault", path)
        discriminator = raw["kind"] if has_kind else raw["type"]
        if not isinstance(discriminator, str) or not _includes(DEFAULT_KINDS, discriminator):
            _throw_reject("invalidDefault", path)
        kind = discriminator
        tag_key = "kind" if has_kind else "type"
        if kind == "literal":
            _require_allowed_keys(raw, [tag_key, "value"], path)
            if not _has_own(raw, "value"):
                _throw_reject("invalidDefault", path)
            value = raw["value"]
        elif kind == "copy":
            _require_allowed_keys(raw, [tag_key, "from"], path)
            if not _has_own(raw, "from"):
                _throw_reject("invalidDefault", path)
            source = raw["from"]
        else:
            _require_allowed_keys(raw, [tag_key, "annotation"], path)
            if not _has_own(raw, "annotation"):
                _throw_reject("invalidDefault", path)
            annotation = raw["annotation"]
    else:
        if len(keys) != 1:
            _throw_reject("invalidDefault", path)
        discriminator = keys[0]
        if not _includes(DEFAULT_KINDS, discriminator):
            _throw_reject("invalidDefault", path)
        kind = discriminator
        body = raw[discriminator]
        if kind == "literal":
            value = body
        elif kind == "copy":
            source = body["from"] if _is_record(body) and _has_own(body, "from") else body
            if _is_record(body):
                _require_allowed_keys(body, ["from"], f"{path}.copy")
        else:
            annotation = (
                body["annotation"] if _is_record(body) and _has_own(body, "annotation") else body
            )
            if _is_record(body):
                _require_allowed_keys(body, ["annotation"], f"{path}.derived")

    if kind == "literal":
        snapshot = _snapshot_caller(value, False, True)
        if not snapshot["ok"]:
            _throw_reject("invalidDefault", path)
        return {"kind": "literal", "value": snapshot["value"]}
    if kind == "copy":
        if not isinstance(source, str):
            _throw_reject("invalidDefault", path)
        return {"kind": "copy", "from": _own_key(source, f"{path}.from")}
    if kind == "derived":
        if not isinstance(annotation, str):
            _throw_reject("invalidDerivedIdentifier", f"{path}.annotation")
        normalized = _require_safe_text(
            annotation, f"{path}.annotation", True, "invalidDerivedIdentifier"
        )
        return {"kind": "derived", "annotation": normalized}
    _throw_reject("invalidDefault", path)
    return {}


def _invalid_default_value(path: str) -> Any:
    _throw_reject("invalidDefaultValue", path)


def _validate_default_shape_value(value: Any, shape: Any, items: Any, path: str) -> None:
    if not _is_record(shape):
        _invalid_default_value(path)
    if shape["kind"] == "opaque":
        if not _is_record(value):
            _invalid_default_value(path)
        return
    if shape["kind"] == "array":
        if not isinstance(value, list):
            _invalid_default_value(path)
        if len(value) < shape["minItems"] or len(value) > shape["maxItems"]:
            _invalid_default_value(path)
        if items is not None:
            for index, item in enumerate(value):
                _validate_literal_value_against_descriptor(item, items, f"{path}[{index}]")
        return
    if shape["kind"] != "record":
        _invalid_default_value(path)
    if not _is_record(value):
        _invalid_default_value(path)
    keys = _js.object_keys(value)
    if len(keys) < shape["minProperties"] or len(keys) > shape["maxProperties"]:
        _invalid_default_value(path)
    for required in shape["required"]:
        if required not in value:
            _invalid_default_value(f"{path}.{_path_key(required)}")
    for key in keys:
        if key not in shape["properties"]:
            if shape["additionalProperties"] == "reject":
                _invalid_default_value(f"{path}.{_path_key(key)}")
            continue
        _validate_literal_value_against_descriptor(
            value[key], shape["properties"][key], f"{path}.{_path_key(key)}"
        )


def _validate_aggregate_default_value(value: Any, descriptor: dict, path: str) -> None:
    values = None
    if isinstance(value, list):
        values = value
    elif _is_record(value):
        if "type" in value and not _strict_eq(value["type"], descriptor["type"]):
            _invalid_default_value(path)
        field = "candidates" if descriptor["type"] == "candidateSet" else "items"
        if field in value and isinstance(value[field], list):
            values = value[field]
        if descriptor["type"] == "candidateSet" and _has_own(value, "selectedId"):
            selected_id = value["selectedId"]
            if selected_id is not None and not isinstance(selected_id, str):
                _invalid_default_value(f"{path}.selectedId")
    if values is None:
        _invalid_default_value(path)
    if descriptor["items"] is not None:
        for index, item in enumerate(values):
            _validate_literal_value_against_descriptor(
                item, descriptor["items"], f"{path}[{index}]"
            )


def _unwrap_tagged_literal_value(value: Any, descriptor: dict, path: str) -> Any:
    kind = descriptor["type"]
    if (
        kind == "object"
        and _is_record(value)
        and _has_own(value, "type")
        and _strict_eq(value["type"], "object")
        and _has_own(value, "value")
    ):
        return value["value"]
    if (
        kind in ("number", "quantity", "text", "boolean")
        and _is_record(value)
        and _has_own(value, "type")
    ):
        if not _has_own(value, "value") or not _strict_eq(value["type"], kind):
            _invalid_default_value(path)
        if kind == "quantity":
            if not _has_own(value, "kind") or not _strict_eq(value["kind"], descriptor["kind"]):
                _invalid_default_value(path)
            if not _has_own(value, "unit") or not _strict_eq(value["unit"], descriptor["unit"]):
                _invalid_default_value(path)
            reference = value["pressureReference"] if _has_own(value, "pressureReference") else None
            if not _strict_eq(reference, descriptor["pressureReference"]):
                _invalid_default_value(path)
        return value["value"]
    return value


def _validate_literal_value_against_descriptor(value: Any, descriptor: Any, path: str) -> None:
    if not _js.truthy(descriptor) or value is None or value is _UNDEF:
        _invalid_default_value(path)
    candidate = _unwrap_tagged_literal_value(value, descriptor, path)
    if candidate is None or candidate is _UNDEF:
        _invalid_default_value(path)
    kind = descriptor["type"]
    if kind in ("number", "quantity"):
        if not _js.is_number(candidate) or candidate != candidate:
            _invalid_default_value(path)
        if descriptor["numericDomain"] == "finite" and not _js.is_finite(candidate):
            _invalid_default_value(path)
    elif kind == "text":
        if not isinstance(candidate, str):
            _invalid_default_value(path)
    elif kind == "boolean":
        if not isinstance(candidate, bool):
            _invalid_default_value(path)
    elif kind == "object":
        if descriptor["shape"] is None:
            if not _is_record(candidate):
                _invalid_default_value(path)
        else:
            _validate_default_shape_value(candidate, descriptor["shape"], descriptor["items"], path)
    elif kind in ("candidateSet", "validationList"):
        _validate_aggregate_default_value(candidate, descriptor, path)
    else:
        _invalid_default_value(path)
    if descriptor["allowedValues"] is not None and not _primitive_array_contains(
        descriptor["allowedValues"], candidate
    ):
        _invalid_default_value(path)


def _validate_default_spec_against_descriptor(
    default_spec: Any, descriptor: dict, path: str
) -> None:
    if default_spec is None:
        return
    if default_spec["kind"] == "literal":
        _validate_literal_value_against_descriptor(
            default_spec["value"], descriptor, f"{path}.value"
        )
        return
    if default_spec["kind"] in ("copy", "derived"):
        return
    _throw_reject("invalidDefault", path)


def normalize_default_spec(raw: Any) -> dict[str, Any]:
    snapshot = _snapshot_caller(raw, False, True)
    if not snapshot["ok"]:
        return _fail_result(snapshot["error"])
    try:
        return _ok_result(_normalize_default_internal(snapshot["value"]))
    except Exception as error:  # noqa: BLE001
        return _fail_result(error)


# --- descriptors --------------------------------------------------------------------------------

CANONICAL_DESCRIPTOR_FIELDS = (
    "type", "kind", "unit", "pressureReference", "required", "nullable", "when", "default",
    "allowedValues", "numericDomain", "shape", "items",
)  # fmt: skip
_ALLOWED_EXTRA_ALIASES = ("quantityKind", "valueType")


def _is_canonical_descriptor_record(record: Any) -> bool:
    if not _is_record(record):
        return False
    keys = _key_list(record)
    if len(keys) < len(CANONICAL_DESCRIPTOR_FIELDS) or len(keys) > len(
        CANONICAL_DESCRIPTOR_FIELDS
    ) + len(_ALLOWED_EXTRA_ALIASES):
        return False
    if any(field not in record for field in CANONICAL_DESCRIPTOR_FIELDS):
        return False
    return all(key in CANONICAL_DESCRIPTOR_FIELDS or key in _ALLOWED_EXTRA_ALIASES for key in keys)


def _numeric_domain_for(
    kind: str, raw: Any, path: str, supplied: bool, canonical: bool = False
) -> str:
    if (
        supplied
        and kind not in ("number", "quantity")
        and not (canonical and _strict_eq(raw, "finite"))
    ):
        _throw_reject("invalidNumericDomain", path)
    domain = "finite" if raw is _UNDEF else raw
    if not isinstance(domain, str) or not _includes(NUMERIC_DOMAINS, domain):
        _throw_reject("invalidNumericDomain", path)
    if domain == "finiteOrInfinity" and kind not in ("number", "quantity"):
        _throw_reject("invalidNumericDomain", path)
    return domain


def _descriptor_type(record: dict, path: str) -> str:
    has_type = "type" in record
    has_value_type = "valueType" in record
    has_quantity_kind = "quantityKind" in record
    has_kind = "kind" in record
    kind = record["type"] if has_type else _UNDEF
    if not has_type and has_value_type:
        kind = record["valueType"]
    if (
        not has_type
        and not has_value_type
        and (
            (has_kind and record["kind"] is not None)
            or (has_quantity_kind and record["quantityKind"] is not None)
        )
    ):
        kind = "quantity"
    if kind is _UNDEF:
        _throw_reject("invalidType", f"{path}.type")
    if not isinstance(kind, str) or kind not in TYPE_NAMES:
        _throw_reject("invalidType", f"{path}.type")
    if has_type and has_value_type and not _strict_eq(record["type"], record["valueType"]):
        _throw_reject("invalidType", path)
    if has_quantity_kind and record["quantityKind"] is not None and kind != "quantity":
        _throw_reject("invalidQuantityKind", f"{path}.quantityKind")
    if has_kind and record["kind"] is not None and kind != "quantity":
        _throw_reject("invalidQuantityKind", f"{path}.kind")
    return kind


def _validate_allowed_value_type(kind: str, value: Any, path: str) -> None:
    if value is None:
        _throw_reject("invalidAllowedValues", path)
    if kind in ("number", "quantity"):
        if not _js.is_number(value):
            _throw_reject("invalidAllowedValues", path)
    elif kind == "text":
        if not isinstance(value, str):
            _throw_reject("invalidAllowedValues", path)
    elif kind == "boolean":
        if not isinstance(value, bool):
            _throw_reject("invalidAllowedValues", path)


def _integer_bound(value: Any, path: str, default_value: int, minimum: int = 0) -> Any:
    if value is _UNDEF:
        return default_value
    if not _js.is_safe_integer(value) or value < minimum or value > _MAX_ARRAY_LENGTH:
        _throw_reject("invalidShape", path)
    return value


def _canonical_shape_kind(kind: str) -> str | None:
    if kind in ("opaque", "named"):
        return "opaque"
    if kind in ("record", "object"):
        return "record"
    if kind == "array":
        return "array"
    return None


def _require_shape_family_keys(raw: dict, allowed: tuple[str, ...], path: str) -> None:
    for key in _sorted_strings(_key_list(raw)):
        if key not in allowed:
            _throw_reject("invalidShape", f"{path}.{_path_key(key)}")


_SHAPE_KEYS = (
    "kind", "type", "name", "closed", "properties", "required", "minProperties", "maxProperties",
    "additionalProperties", "items", "minItems", "maxItems",
)  # fmt: skip


def _normalize_shape_internal(
    raw: Any,
    path: str,
    depth: int,
    state: dict[str, int],
    array_items_optional: bool = False,
    strict_pressure: bool = False,
) -> dict[str, Any]:
    if raw is None:
        return {"shape": None, "items": None}
    if isinstance(raw, str):
        name = _require_string(raw, f"{path}.name", True)
        return {"shape": {"kind": "opaque", "name": name, "closed": False}, "items": None}
    if not _is_record(raw):
        _throw_reject("invalidShape", path)
    if depth > _MAX_DEPTH:
        _throw_limit(path)
    _require_allowed_keys(raw, _SHAPE_KEYS, path)
    has_kind = "kind" in raw
    has_type = "type" in raw
    if has_kind and (not isinstance(raw["kind"], str) or raw["kind"] not in SHAPE_KINDS):
        _throw_reject("invalidShape", f"{path}.kind")
    if has_type and (not isinstance(raw["type"], str) or raw["type"] not in SHAPE_KINDS):
        _throw_reject("invalidShape", f"{path}.type")
    kind_family = _canonical_shape_kind(raw["kind"]) if has_kind else None
    type_family = _canonical_shape_kind(raw["type"]) if has_type else None
    if has_kind and has_type and kind_family != type_family:
        _throw_reject("invalidShape", path)

    family = kind_family if kind_family is not None else type_family
    if family is None:
        if _has_own(raw, "name"):
            family = "opaque"
        elif _has_own(raw, "properties"):
            family = "record"
        elif _has_own(raw, "items"):
            family = "array"
        else:
            _throw_reject("invalidShape", path)

    if family == "opaque":
        _require_shape_family_keys(raw, ("kind", "type", "name", "closed"), path)
        if "name" not in raw:
            _throw_reject("invalidShape", f"{path}.name")
        name = _require_string(raw["name"], f"{path}.name", True)
        closed = raw["closed"] if "closed" in raw else False
        if not isinstance(closed, bool):
            _throw_reject("invalidShape", f"{path}.closed")
        return {"shape": {"kind": "opaque", "name": name, "closed": closed}, "items": None}

    if family == "record":
        _require_shape_family_keys(
            raw,
            (
                "kind",
                "type",
                "properties",
                "required",
                "minProperties",
                "maxProperties",
                "additionalProperties",
            ),
            path,
        )
        properties = _own_value(raw, "properties")
        if not _is_record(properties):
            _throw_reject("invalidShape", f"{path}.properties")
        property_keys = _sorted_strings(properties.keys())
        if len(property_keys) > _MAX_PROPERTIES:
            _throw_limit(f"{path}.properties")
        normalized_properties: dict[str, Any] = {}
        for prop in property_keys:
            _own_key(prop, f"{path}.properties.{_path_key(prop)}")
            normalized_properties[prop] = _normalize_port_descriptor_internal(
                properties[prop],
                {"role": "shape", "strictPressure": strict_pressure},
                depth + 1,
                state,
            )
        required_raw = _own_value(raw, "required", [])
        if not isinstance(required_raw, list):
            _throw_reject("invalidShape", f"{path}.required")
        required_values: list[str] = []
        for index, item in enumerate(required_raw):
            required = _own_key(item, f"{path}.required[{index}]")
            if required in required_values:
                _throw_reject("invalidShape", f"{path}.required[{index}]")
            if required not in normalized_properties:
                _throw_reject("invalidShape", f"{path}.required[{index}]")
            required_values.append(required)
        min_properties = _integer_bound(
            _own_value(raw, "minProperties"), f"{path}.minProperties", 0
        )
        max_properties = _integer_bound(
            _own_value(raw, "maxProperties"), f"{path}.maxProperties", _MAX_ARRAY_LENGTH
        )
        if min_properties > max_properties or max_properties < len(required_values):
            _throw_reject("invalidShape", path)
        additional_raw = _own_value(raw, "additionalProperties", "allow")
        additional = (
            "allow"
            if additional_raw is True
            else "reject"
            if additional_raw is False
            else additional_raw
        )
        if not (isinstance(additional, str) and additional in ("allow", "reject")):
            _throw_reject("invalidShape", f"{path}.additionalProperties")
        shape = {
            "kind": "record",
            "properties": normalized_properties,
            "required": _sorted_strings(required_values),
            "minProperties": min_properties,
            "maxProperties": max_properties,
            "additionalProperties": additional,
        }
        return {"shape": shape, "items": None}

    _require_shape_family_keys(raw, ("kind", "type", "items", "minItems", "maxItems"), path)
    if not _has_own(raw, "items") and not array_items_optional:
        _throw_reject("invalidItems", f"{path}.items")
    min_items = _integer_bound(_own_value(raw, "minItems"), f"{path}.minItems", 0)
    max_items = _integer_bound(_own_value(raw, "maxItems"), f"{path}.maxItems", _MAX_ARRAY_LENGTH)
    if min_items > max_items:
        _throw_reject("invalidShape", path)
    item = (
        _normalize_port_descriptor_internal(
            raw["items"], {"role": "shape", "strictPressure": strict_pressure}, depth + 1, state
        )
        if _has_own(raw, "items")
        else None
    )
    return {"shape": {"kind": "array", "minItems": min_items, "maxItems": max_items}, "items": item}


_DESCRIPTOR_KEYS = (
    "type", "kind", "quantityKind", "valueType", "unit", "pressureReference", "required", "nullable",
    "when", "default", "allowedValues", "numericDomain", "shape", "items",
)  # fmt: skip


def _normalize_port_descriptor_internal(
    raw: Any,
    options: dict[str, Any] | None = None,
    depth: int = 0,
    state: dict[str, int] | None = None,
) -> dict[str, Any]:
    if options is None:
        options = {}
    if state is None:
        state = {"count": 0}
    if not _is_record(raw):
        _throw_reject("invalidRecord", "descriptor")
    if depth > _MAX_DEPTH:
        _throw_limit("descriptor")
    state["count"] += 1
    if state["count"] > _MAX_NODES:
        _throw_limit("descriptor")
    _require_allowed_keys(raw, _DESCRIPTOR_KEYS, "descriptor")
    kind_name = _descriptor_type(raw, "descriptor")
    strict_pressure = options.get("strictPressure") is True
    is_quantity = kind_name == QUANTITY_TYPE
    has_kind = "kind" in raw
    has_quantity_kind = "quantityKind" in raw
    kind_value = raw.get("kind")
    quantity_kind_value = raw.get("quantityKind")
    if (
        has_kind
        and has_quantity_kind
        and kind_value is not None
        and quantity_kind_value is not None
        and not _strict_eq(kind_value, quantity_kind_value)
    ):
        _throw_reject("invalidQuantityKind", "descriptor.kind")
    if has_kind and kind_value is not None:
        raw_kind = kind_value
    elif has_quantity_kind and quantity_kind_value is not None:
        raw_kind = quantity_kind_value
    else:
        raw_kind = None
    kind = None
    unit = None
    pressure_reference = None
    if is_quantity:
        if not isinstance(raw_kind, str):
            _throw_reject("invalidQuantityKind", "descriptor.kind")
        kind = raw_kind
        if kind not in _canonical_unit_by_kind:
            _throw_reject("invalidQuantityKind", "descriptor.kind")
        unit_info = _normalize_unit(kind, _own_value(raw, "unit"), "descriptor.unit")
        unit = unit_info["unit"]
        pressure_reference = unit_info["pressureReference"]
        if "pressureReference" in raw:
            explicit = raw["pressureReference"]
            if not _includes(PRESSURE_REFERENCES, explicit):
                _throw_reject("invalidPressureReference", "descriptor.pressureReference")
            if kind != "pressure":
                if explicit is not None:
                    _throw_reject("pressureReferenceForbidden", "descriptor.pressureReference")
            elif pressure_reference is not None and explicit != pressure_reference:
                _throw_reject("invalidPressureReference", "descriptor.pressureReference")
            pressure_reference = explicit
        if kind == "pressure" and strict_pressure and pressure_reference is None:
            _throw_reject("pressureReferenceRequired", "descriptor.pressureReference")
    else:
        if (
            (has_kind and kind_value is not None)
            or (has_quantity_kind and quantity_kind_value is not None)
            or ("unit" in raw and raw["unit"] is not None)
        ):
            _throw_reject("invalidQuantityKind", "descriptor.kind")
        if "pressureReference" in raw and raw["pressureReference"] is not None:
            _throw_reject("pressureReferenceForbidden", "descriptor.pressureReference")
    has_required = "required" in raw
    required = raw["required"] if has_required else True
    if not isinstance(required, bool):
        _throw_reject("invalidRequired", "descriptor.required")
    if "nullable" in raw and raw["nullable"] is not False:
        _throw_reject("nullableNotSupported", "descriptor.nullable")
    nullable = False
    when = None
    if "when" in raw and raw["when"] is not None:
        condition = normalize_condition(raw["when"])
        if not condition["ok"]:
            _throw_reject(condition["diagnostics"][0]["code"], "descriptor.when")
        when = condition["value"]
    default_spec = None
    if "default" in raw and raw["default"] is not None:
        if options.get("role") == "output":
            _throw_reject("outputDefault", "descriptor.default")
        normalized_default = normalize_default_spec(raw["default"])
        if not normalized_default["ok"]:
            _throw_reject(normalized_default["diagnostics"][0]["code"], "descriptor.default")
        default_spec = normalized_default["value"]
        if options.get("role") == "shape" and default_spec["kind"] != "literal":
            _throw_reject("invalidDefault", "descriptor.default")
        if has_required and required is True:
            _throw_reject("requiredDefaultConflict", "descriptor.default")
        if not has_required:
            required = False
    has_numeric_domain = "numericDomain" in raw
    canonical_descriptor = _is_canonical_descriptor_record(raw)
    numeric_domain = _numeric_domain_for(
        kind_name,
        raw["numericDomain"] if has_numeric_domain else _UNDEF,
        "descriptor.numericDomain",
        has_numeric_domain,
        canonical_descriptor,
    )
    allowed_values = None
    if "allowedValues" in raw and raw["allowedValues"] is not None:
        if kind_name not in ("number", "quantity", "text", "boolean"):
            _throw_reject("invalidAllowedValues", "descriptor.allowedValues")
        allowed_values = _normalize_primitive_array(
            raw["allowedValues"], "descriptor.allowedValues", numeric_domain == "finiteOrInfinity"
        )
        if len(allowed_values) == 0:
            _throw_reject("invalidAllowedValues", "descriptor.allowedValues")
        for item in allowed_values:
            _validate_allowed_value_type(kind_name, item, "descriptor.allowedValues")
        if numeric_domain == "finite":
            for item in allowed_values:
                if _js.is_number(item) and math.isinf(item):
                    _throw_reject("invalidAllowedValues", "descriptor.allowedValues")
    shape = None
    items = None
    has_shape = "shape" in raw
    has_items = "items" in raw
    aggregate_type = kind_name in ("candidateSet", "validationList")
    if has_shape:
        normalized_shape = _normalize_shape_internal(
            raw["shape"], "descriptor.shape", depth + 1, state, True, strict_pressure
        )
        shape = normalized_shape["shape"]
        items = normalized_shape["items"]
    items_given = has_items and raw["items"] is not None
    if (
        not aggregate_type
        and kind_name != "object"
        and (shape is not None or (has_shape and raw["shape"] is not None) or items_given)
    ):
        if items_given:
            _throw_reject("invalidItems", "descriptor.items")
        _throw_reject("invalidShape", "descriptor.shape")
    if aggregate_type and shape is not None:
        _throw_reject("invalidShape", "descriptor.shape")
    if items_given:
        normalized_items = _normalize_port_descriptor_internal(
            raw["items"], {"role": "shape", "strictPressure": strict_pressure}, depth + 1, state
        )
        if items is not None and _canonical_encode(items) != _canonical_encode(normalized_items):
            _throw_reject("invalidItems", "descriptor.items")
        items = normalized_items
    if kind_name == "object":
        if shape is not None and shape["kind"] == "array" and items is None:
            _throw_reject("invalidItems", "descriptor.items")
        if shape is not None and shape["kind"] != "array" and items is not None:
            _throw_reject("invalidItems", "descriptor.items")
        if shape is None and items is not None:
            _throw_reject("invalidItems", "descriptor.items")
    elif not aggregate_type and items is not None:
        _throw_reject("invalidItems", "descriptor.items")
    result = {
        "type": kind_name,
        "kind": kind,
        "unit": unit,
        "pressureReference": pressure_reference,
        "required": required,
        "nullable": nullable,
        "when": when,
        "default": default_spec,
        "allowedValues": allowed_values,
        "numericDomain": numeric_domain,
        "shape": shape,
        "items": items,
    }
    _validate_default_spec_against_descriptor(default_spec, result, "descriptor.default")
    return result


def _safe_options(options: Any) -> dict[str, Any]:
    if options is None or options is _UNDEF:
        return {}
    snapshot = _snapshot_caller(options)
    if not snapshot["ok"]:
        raise snapshot["error"]
    value = snapshot["value"]
    if not _is_record(value):
        _throw_reject("boundary", "options")
    _require_allowed_keys(value, ["role", "strict", "strictPressure"], "options")
    role = value["role"] if _has_own(value, "role") else "input"
    if not (isinstance(role, str) and role in ("input", "output", "shape")):
        _throw_reject("invalidFormulaField", "options.role")
    strict_pressure = value.get("strict") is True or value.get("strictPressure") is True
    if _has_own(value, "strict") and not isinstance(value["strict"], bool):
        _throw_reject("invalidFormulaField", "options.strict")
    if _has_own(value, "strictPressure") and not isinstance(value["strictPressure"], bool):
        _throw_reject("invalidFormulaField", "options.strictPressure")
    return {"role": role, "strictPressure": strict_pressure}


def normalize_port_descriptor(raw: Any, options: Any = None) -> dict[str, Any]:
    snapshot = _snapshot_caller(raw, True, True)
    if not snapshot["ok"]:
        return _fail_result(snapshot["error"])
    try:
        return _ok_result(
            _normalize_port_descriptor_internal(snapshot["value"], _safe_options(options))
        )
    except Exception as error:  # noqa: BLE001
        return _fail_result(error)


def canonical_port_descriptor(raw: Any, options: Any = None) -> dict[str, Any] | None:
    result = normalize_port_descriptor(raw, options)
    return result["value"] if result["ok"] else None


normalize_port_contract = normalize_port_descriptor
canonicalize_port_descriptor = canonical_port_descriptor


def _normalize_port_map(
    raw: Any, role: str, path: str, strict_pressure: bool = False
) -> dict[str, Any]:
    if raw is None or raw is _UNDEF:
        return {}
    if not _is_record(raw):
        _throw_reject("invalidRecord", path)
    keys = _sorted_strings(raw.keys())
    if len(keys) > _MAX_PROPERTIES:
        _throw_limit(path)
    result: dict[str, Any] = {}
    for key in keys:
        _own_key(key, f"{path}.{_path_key(key)}")
        result[key] = _normalize_port_descriptor_internal(
            raw[key], {"role": role, "strictPressure": strict_pressure}
        )
    return result


def _default_descriptor_compatible(source: dict, target: dict, path: str) -> bool:
    return _port_compatibility_internal(source, target, path, []) == "compatible"


def _validate_input_default_copies(input_map: dict[str, Any], path: str = "inputs") -> None:
    visiting: set[str] = set()
    finished: set[str] = set()
    usable_defaults: dict[str, bool] = {}

    def source_guaranteed_for(source_key: str, need_when: Any) -> bool:
        source = input_map[source_key]
        if not _condition_implication_proven(need_when, source["when"]):
            return False
        if source["required"]:
            return True
        return default_usable(source_key)

    def default_usable(key: str) -> bool:
        if key in usable_defaults:
            return usable_defaults[key]
        descriptor = input_map[key]
        spec = descriptor["default"]
        usable = False
        if spec is not None and spec["kind"] in ("literal", "derived"):
            usable = True
        elif spec is not None and spec["kind"] == "copy" and spec["from"] in input_map:
            usable = source_guaranteed_for(spec["from"], descriptor["when"])
        usable_defaults[key] = usable
        return usable

    def visit(key: str) -> None:
        if key in visiting:
            _throw_reject("defaultCopyCycle", f"{path}.{_path_key(key)}.default.from")
        if key in finished:
            return
        descriptor = input_map[key]
        visiting.add(key)
        if descriptor["default"] is not None and descriptor["default"]["kind"] == "copy":
            source = descriptor["default"]["from"]
            if source not in input_map:
                _throw_reject("invalidDefaultReference", f"{path}.{_path_key(key)}.default.from")
            visit(source)
            if not _default_descriptor_compatible(
                input_map[source], descriptor, f"{path}.{_path_key(key)}.default"
            ):
                _throw_reject("invalidDefaultReference", f"{path}.{_path_key(key)}.default.from")
            if not source_guaranteed_for(source, descriptor["when"]):
                _throw_reject("invalidDefaultReference", f"{path}.{_path_key(key)}.default.from")
        visiting.discard(key)
        finished.add(key)

    for key in _sorted_strings(input_map.keys()):
        visit(key)


# --- input groups -------------------------------------------------------------------------------


def _normalize_alternatives(raw: Any, path: str, input_map: dict[str, Any]) -> list[str]:
    if not isinstance(raw, list):
        _throw_reject("invalidGroup", path)
    if len(raw) == 0 or len(raw) > _MAX_TERMS:
        _throw_reject("invalidGroup", path)
    alternatives: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(raw):
        value = item
        if _is_record(item):
            _require_allowed_keys(item, ["id", "port", "name"], f"{path}[{index}]")
            selected = 0
            if "id" in item:
                value = item["id"]
                selected += 1
            if "port" in item:
                if selected > 0:
                    _throw_reject("invalidGroup", f"{path}[{index}]")
                value = item["port"]
                selected += 1
            if "name" in item:
                if selected > 0:
                    _throw_reject("invalidGroup", f"{path}[{index}]")
                value = item["name"]
                selected += 1
            if selected != 1:
                _throw_reject("invalidGroup", f"{path}[{index}]")
        port = _own_key(value, f"{path}[{index}]")
        if port in seen:
            _throw_reject("duplicateAlternative", f"{path}[{index}]")
        seen.add(port)
        if port not in input_map:
            _throw_reject("unknownPortReference", f"{path}[{index}]")
        alternatives.append(port)
    return alternatives


def _collect_condition_references(condition: dict, target: list[Any]) -> None:
    keys = _key_list(condition)
    if len(keys) != 1:
        return
    op = keys[0]
    if op in ("all", "any"):
        for term in condition[op]:
            _collect_condition_references(term, target)
        return
    if op == "not":
        _collect_condition_references(condition["not"], target)
        return
    key = condition[op] if op in ("present", "absent") else condition[op]["key"]
    _add_unresolved(target, key)


def _validate_condition_references(condition: Any, input_map: dict[str, Any], path: str) -> None:
    if condition is None:
        return
    references: list[Any] = []
    _collect_condition_references(condition, references)
    for reference in _sorted_strings(references):
        if reference not in input_map:
            _throw_reject("unknownPortReference", f"{path}.{_path_key(reference)}")


def _combined_condition_status(conditions: list[dict]) -> str:
    if len(conditions) == 0:
        return "satisfiable"
    if len(conditions) == 1:
        return _condition_satisfiability_status(conditions[0])
    normalized = normalize_condition({"all": conditions})
    if not normalized["ok"]:
        return (
            "unsatisfiable"
            if normalized["diagnostics"][0]["code"] == "contradictoryCondition"
            else "unproven"
        )
    return _condition_satisfiability_status(normalized["value"])


def _validate_group_satisfiability(
    group: dict[str, Any], input_map: dict[str, Any], path: str
) -> None:
    _validate_condition_references(group["when"], input_map, f"{path}.when")
    shared = [] if group["when"] is None else [group["when"]]
    alternative_statuses: list[str] = []
    for port in group["alternatives"]:
        descriptor = input_map[port]
        _validate_condition_references(
            descriptor["when"], input_map, f"{path}.alternatives.{_path_key(port)}.when"
        )
        conditions = list(shared)
        if descriptor["when"] is not None:
            conditions.append(descriptor["when"])
        alternative_statuses.append(_combined_condition_status(conditions))
    if group["kind"] == "allOf":
        conditions = list(shared)
        for port in group["alternatives"]:
            when = input_map[port]["when"]
            if when is not None:
                conditions.append(when)
        status = _combined_condition_status(conditions)
        if status == "unsatisfiable":
            _throw_reject("groupUnsatisfiable", path)
        if status == "unproven":
            _throw_reject("groupSatisfactionUnproven", path)
        return
    if "satisfiable" in alternative_statuses:
        return
    if "unproven" in alternative_statuses:
        _throw_reject("groupSatisfactionUnproven", path)
    _throw_reject("groupUnsatisfiable", path)


_GROUP_KEYS = (
    "kind", "type", "oneOf", "allOf", "atLeastOne", "alternatives", "ports", "when", "optionalWhen", "resolution",
)  # fmt: skip


def _normalize_input_groups_internal(raw: Any, input_map: dict[str, Any]) -> list[dict[str, Any]]:
    if raw is None or raw is _UNDEF:
        return []
    if not isinstance(raw, list):
        _throw_reject("invalidGroup", "inputGroups")
    if len(raw) > _MAX_TERMS:
        _throw_limit("inputGroups")
    groups: list[dict[str, Any]] = []
    for index, group_raw in enumerate(raw):
        path = f"inputGroups[{index}]"
        if not _is_record(group_raw):
            _throw_reject("invalidGroup", path)
        _require_allowed_keys(group_raw, _GROUP_KEYS, path)
        has_kind = "kind" in group_raw
        has_type = "type" in group_raw
        has_alternatives = "alternatives" in group_raw
        has_ports = "ports" in group_raw
        has_when = "when" in group_raw
        has_optional_when = "optionalWhen" in group_raw
        if has_kind and has_type and not _strict_eq(group_raw["kind"], group_raw["type"]):
            _throw_reject("invalidGroup", f"{path}.kind")
        if has_alternatives and has_ports:
            _throw_reject("invalidGroup", f"{path}.alternatives")
        if has_when and has_optional_when:
            _throw_reject("invalidGroup", f"{path}.when")
        kind = group_raw["kind"] if has_kind else group_raw["type"] if has_type else None
        alternatives_raw = (
            group_raw["alternatives"]
            if has_alternatives
            else group_raw["ports"]
            if has_ports
            else _UNDEF
        )
        for candidate in GROUP_KINDS:
            if candidate in group_raw:
                if kind is not None and not _strict_eq(kind, candidate):
                    _throw_reject("invalidGroup", path)
                kind = candidate
                if alternatives_raw is not _UNDEF:
                    _throw_reject("invalidGroup", path)
                alternatives_raw = group_raw[candidate]
        if not _includes(GROUP_KINDS, kind):
            _throw_reject("invalidGroup", f"{path}.kind")
        alternatives = _normalize_alternatives(alternatives_raw, f"{path}.alternatives", input_map)
        when_raw = (
            group_raw["when"]
            if has_when
            else group_raw["optionalWhen"]
            if has_optional_when
            else None
        )
        when = None
        if when_raw is not None:
            condition = normalize_condition(when_raw)
            if not condition["ok"]:
                _throw_reject(condition["diagnostics"][0]["code"], f"{path}.when")
            when = condition["value"]
        resolution = _own_value(group_raw, "resolution", "none")
        if not _includes(GROUP_RESOLUTIONS, resolution):
            _throw_reject("invalidGroup", f"{path}.resolution")
        result = {
            "kind": kind,
            "alternatives": alternatives,
            "when": when,
            "resolution": resolution,
        }
        _validate_group_satisfiability(result, input_map, path)
        groups.append(result)
    return groups


def normalize_input_groups(raw: Any = None, input_map: Any = None) -> dict[str, Any]:
    map_snapshot = _snapshot_caller({} if input_map is None else input_map)
    if not map_snapshot["ok"]:
        return _fail_result(map_snapshot["error"])
    raw_snapshot = {"ok": True, "value": None} if raw is None else _snapshot_caller(raw)
    if not raw_snapshot["ok"]:
        return _fail_result(raw_snapshot["error"])
    try:
        normalized_map = _normalize_port_map(map_snapshot["value"], "input", "inputs", False)
        _validate_input_default_copies(normalized_map, "inputs")
        return _ok_result(_normalize_input_groups_internal(raw_snapshot["value"], normalized_map))
    except Exception as error:  # noqa: BLE001
        return _fail_result(error)


# --- formula contracts --------------------------------------------------------------------------


def _read_formula_id(record: dict) -> str:
    has_id = "id" in record
    has_formula_id = "formulaId" in record
    if has_id and has_formula_id and not _strict_eq(record["id"], record["formulaId"]):
        _throw_reject("invalidFormulaField", "formula.id")
    formula_id = record["id"] if has_id else record["formulaId"] if has_formula_id else _UNDEF
    return _require_string(formula_id, "formulaId", True)


def _derive_version(formula_id: str) -> str:
    found = -1
    for index in range(len(formula_id) - 1):
        if formula_id[index] == "." and formula_id[index + 1] == "v":
            found = index + 2
    if 0 <= found < len(formula_id):
        return formula_id[found:]
    return "1"


def _normalize_contract_status(
    record: dict, field: str, allowed: tuple[str, ...], default_value: str, path: str
) -> str:
    value = _own_value(record, field, default_value)
    if not isinstance(value, str) or value not in allowed:
        _throw_reject("invalidStatus", path)
    return value


_FORMULA_TOP_KEYS = (
    "id", "formulaId", "inputs", "outputs", "inputGroups", "groups", "completeness", "status", "version",
    "schemaVersion", "fingerprint", "calculate", "title", "domain", "summary", "latex", "sourceIds", "assumptions",
)  # fmt: skip


def _build_contract(record: dict) -> dict[str, Any]:
    _require_allowed_keys(record, _FORMULA_TOP_KEYS, "formula")
    if "schemaVersion" in record and not _strict_eq(
        record["schemaVersion"], GRAPH_PORT_CONTRACT_SCHEMA_VERSION
    ):
        _throw_reject("invalidFormulaField", "formula.schemaVersion")
    formula_id = _read_formula_id(record)
    version = record["version"] if "version" in record else _derive_version(formula_id)
    _require_safe_text(version, "formula.version", True, "invalidFormulaField")
    inputs = _normalize_port_map(_own_value(record, "inputs"), "input", "formula.inputs", False)
    outputs = _normalize_port_map(_own_value(record, "outputs"), "output", "formula.outputs", False)
    _validate_input_default_copies(inputs, "formula.inputs")
    normalized_input_groups = (
        _normalize_input_groups_internal(record["inputGroups"], inputs)
        if "inputGroups" in record
        else None
    )
    normalized_groups = (
        _normalize_input_groups_internal(record["groups"], inputs) if "groups" in record else None
    )
    if (
        normalized_input_groups is not None
        and normalized_groups is not None
        and _canonical_encode(normalized_input_groups) != _canonical_encode(normalized_groups)
    ):
        _throw_reject("invalidFormulaField", "formula.inputGroups")
    if normalized_input_groups is not None:
        input_groups = normalized_input_groups
    elif normalized_groups is not None:
        input_groups = normalized_groups
    else:
        input_groups = []
    completeness = _normalize_contract_status(
        record, "completeness", COMPLETENESS_NAMES, "complete", "formula.completeness"
    )
    status = _normalize_contract_status(record, "status", STATUS_NAMES, "active", "formula.status")
    contract: dict[str, Any] = {
        "schemaVersion": GRAPH_PORT_CONTRACT_SCHEMA_VERSION,
        "id": formula_id,
        "version": version,
        "inputs": inputs,
        "outputs": outputs,
        "inputGroups": input_groups,
        "completeness": completeness,
        "status": status,
    }
    fingerprint = hash_canonical(contract)
    if fingerprint is None:
        _throw_reject("hashFailure", "formula.fingerprint")
    if "fingerprint" in record and not _strict_eq(record["fingerprint"], fingerprint):
        _throw_reject("invalidFormulaField", "formula.fingerprint")
    contract["fingerprint"] = fingerprint
    return contract


def normalize_formula_contract(raw: Any) -> dict[str, Any]:
    try:
        snapshot = _snapshot_formula_definition(raw)
    except Exception as error:  # noqa: BLE001
        return _fail_result(error)
    if not snapshot["ok"]:
        return _fail_result(snapshot["error"])
    try:
        return _ok_result(_build_contract(snapshot["value"]))
    except Exception as error:  # noqa: BLE001
        return _fail_result(error)


def canonicalize_formula_contract(raw: Any) -> dict[str, Any] | None:
    result = normalize_formula_contract(raw)
    return result["value"] if result["ok"] else None


def formula_contract_fingerprint(contract: Any) -> str | None:
    normalized = normalize_formula_contract(contract)
    return normalized["value"]["fingerprint"] if normalized["ok"] else None


# --- implication and compatibility --------------------------------------------------------------


def _subset_values(source: Any, target: Any) -> bool:
    if source is None:
        return target is None
    if target is None:
        return True
    return all(_primitive_array_contains(target, item) for item in source)


def _implication_status(source: dict, target: dict) -> str:
    if _canonical_encode(source) == _canonical_encode(target):
        return "proven"
    source_keys = _key_list(source)
    target_keys = _key_list(target)
    if len(source_keys) != 1 or len(target_keys) != 1:
        return "unproven"
    source_op = source_keys[0]
    target_op = target_keys[0]
    if source_op == "all":
        source_terms = source["all"]
        if target_op == "all":
            for target_term in target["all"]:
                proven = False
                for source_term in source_terms:
                    if _implication_status(source_term, target_term) == "proven":
                        proven = True
                if not proven:
                    return "unproven"
            return "proven"
        for source_term in source_terms:
            if _implication_status(source_term, target) == "proven":
                return "proven"
        return "unproven"
    if target_op == "all":
        for target_term in target["all"]:
            if _implication_status(source, target_term) != "proven":
                return "unproven"
        return "proven"
    if source_op == "any":
        for source_term in source["any"]:
            if _implication_status(source_term, target) != "proven":
                return "unproven"
        return "proven"
    if target_op == "any":
        for target_term in target["any"]:
            if _implication_status(source, target_term) == "proven":
                return "proven"
        return "unproven"
    if source_op == "not" or target_op == "not":
        return "unproven"
    source_info = _condition_leaf_info(source)
    target_info = _condition_leaf_info(target)
    if not source_info or not target_info or not _strict_eq(source_info["key"], target_info["key"]):
        return "unproven"
    source_kind = source_info["op"]
    target_kind = target_info["op"]
    if source_kind == "equals":
        if target_kind == "equals":
            return (
                "proven"
                if _primitive_equal(source_info["value"], target_info["value"])
                else "unproven"
            )
        if target_kind == "notEquals":
            return (
                "unproven"
                if _primitive_equal(source_info["value"], target_info["value"])
                else "proven"
            )
        if target_kind == "in":
            return (
                "proven"
                if _primitive_array_contains(target_info["values"], source_info["value"])
                else "unproven"
            )
        if target_kind == "notIn":
            return (
                "unproven"
                if _primitive_array_contains(target_info["values"], source_info["value"])
                else "proven"
            )
        if target_kind == "present":
            return "proven"
    if source_kind == "in":
        if target_kind == "in":
            return (
                "proven"
                if _subset_values(source_info["values"], target_info["values"])
                else "unproven"
            )
        if target_kind == "notIn":
            for value in source_info["values"]:
                if _primitive_array_contains(target_info["values"], value):
                    return "unproven"
            return "proven"
        if target_kind == "present":
            return "proven"
        if (
            target_kind == "equals"
            and len(source_info["values"]) == 1
            and _primitive_equal(source_info["values"][0], target_info["value"])
        ):
            return "proven"
    if source_kind == "present" and target_kind == "present":
        return "proven"
    if source_kind == "absent" and target_kind == "absent":
        return "proven"
    if source_kind == "notEquals":
        if target_kind == "present":
            return "proven"
        if target_kind == "notEquals" and _primitive_equal(
            source_info["value"], target_info["value"]
        ):
            return "proven"
    if source_kind == "notIn":
        if target_kind == "present":
            return "proven"
        if target_kind == "notIn" and _subset_values(target_info["values"], source_info["values"]):
            return "proven"
    return "unproven"


def condition_implies(source: Any, target: Any) -> dict[str, Any]:
    source_result = normalize_condition(source)
    target_result = normalize_condition(target)
    if not source_result["ok"] or not target_result["ok"]:
        diagnostics: list[Any] = []
        if not source_result["ok"]:
            diagnostics.extend(source_result["diagnostics"])
        if not target_result["ok"]:
            diagnostics.extend(target_result["diagnostics"])
        return {
            "result": "unproven",
            "proven": False,
            "diagnostics": _bounded_diagnostics(diagnostics),
        }
    try:
        structural = _implication_status(source_result["value"], target_result["value"])
        result = (
            "proven"
            if structural == "proven"
            else _bounded_condition_implication(source_result["value"], target_result["value"])
        )
        return {
            "result": "proven" if result == "proven" else "unproven",
            "proven": result == "proven",
            "diagnostics": [],
        }
    except Exception as error:  # noqa: BLE001
        return {
            "result": "unproven",
            "proven": False,
            "diagnostics": _bounded_diagnostics(_diagnostics_for(error)),
        }


def _merge_compatibility(status: str, diagnostic_value: str) -> str:
    if status == "incompatible":
        return status
    if diagnostic_value == "incompatible":
        return "incompatible"
    if status == "unproven" or diagnostic_value == "unproven":
        return "unproven"
    return "compatible"


def _shape_compatibility(
    source: Any,
    target: Any,
    source_items: Any,
    target_items: Any,
    path: str,
    diagnostics: list[Any],
) -> str:
    if target is None:
        # An unshaped object accepts plain records, not arrays.
        if source is not None and source["kind"] == "array":
            diagnostics.append(_diagnostic("incompatibleShape", path))
            return "incompatible"
        return "compatible"
    if source is None:
        diagnostics.append(_diagnostic("incompatibleShape", f"{path}.shape"))
        return "incompatible"
    if source["kind"] != target["kind"]:
        if source["kind"] == "array" or target["kind"] == "array":
            diagnostics.append(_diagnostic("incompatibleShape", path))
            return "incompatible"
        if source["kind"] == "opaque" or target["kind"] == "opaque":
            return "unproven"
        diagnostics.append(_diagnostic("incompatibleShape", path))
        return "incompatible"
    if target["kind"] == "opaque":
        if source["name"] != target["name"]:
            diagnostics.append(_diagnostic("incompatibleShape", f"{path}.shape"))
            return "incompatible"
        if target["closed"] and not source["closed"]:
            diagnostics.append(_diagnostic("incompatibleShape", f"{path}.shape"))
            return "incompatible"
        return "compatible"
    if target["kind"] == "array":
        if source["minItems"] < target["minItems"] or source["maxItems"] > target["maxItems"]:
            diagnostics.append(_diagnostic("incompatibleShape", f"{path}.shape"))
            return "incompatible"
        return _port_compatibility_internal(
            source_items, target_items, f"{path}.items", diagnostics
        )
    status = "compatible"
    if (
        source["minProperties"] < target["minProperties"]
        or source["maxProperties"] > target["maxProperties"]
    ):
        diagnostics.append(_diagnostic("incompatibleShape", f"{path}.shape"))
        return "incompatible"
    target_properties = target["properties"]
    source_properties = source["properties"]
    for key in _js.object_keys(target_properties):
        target_required = key in target["required"]
        if key not in source_properties:
            if target_required:
                diagnostics.append(
                    _diagnostic("incompatibleShape", f"{path}.properties.{_path_key(key)}")
                )
                return "incompatible"
            if source["additionalProperties"] == "allow":
                # The source may emit this optional key with an arbitrary value.
                diagnostics.append(
                    _diagnostic("incompatibleShape", f"{path}.properties.{_path_key(key)}")
                )
                status = _merge_compatibility(status, "unproven")
            continue
        if target_required and key not in source["required"]:
            status = _merge_compatibility(status, "unproven")
        nested = _port_compatibility_internal(
            source_properties[key],
            target_properties[key],
            f"{path}.properties.{_path_key(key)}",
            diagnostics,
        )
        status = _merge_compatibility(status, nested)
    if target["additionalProperties"] == "reject":
        if source["additionalProperties"] == "allow":
            diagnostics.append(
                _diagnostic("incompatibleShape", f"{path}.shape.additionalProperties")
            )
            return "incompatible"
        for key in _js.object_keys(source_properties):
            if key not in target_properties:
                diagnostics.append(
                    _diagnostic("incompatibleShape", f"{path}.properties.{_path_key(key)}")
                )
                return "incompatible"
    return status


def _condition_implication_proven(antecedent: Any, consequent: Any) -> bool:
    if consequent is None:
        return True
    if antecedent is None:
        return False
    return condition_implies(antecedent, consequent)["proven"]


def _descriptor_has_standalone_fallback(descriptor: dict) -> bool:
    return descriptor["default"] is not None and descriptor["default"]["kind"] in (
        "literal",
        "derived",
    )


def _port_compatibility_internal(
    source: Any, target: Any, path: str, diagnostics: list[Any]
) -> str:
    if not source or not target:
        diagnostics.append(_diagnostic("incompatibleItems", path))
        return "incompatible"
    if source["type"] != target["type"]:
        diagnostics.append(_diagnostic("incompatibleType", path))
        return "incompatible"
    status = "compatible"
    if source["type"] == "quantity" and (
        source["kind"] != target["kind"]
        or source["unit"] != target["unit"]
        or source["pressureReference"] != target["pressureReference"]
    ):
        diagnostics.append(_diagnostic("incompatibleQuantity", path))
        return "incompatible"
    if source["numericDomain"] == "finiteOrInfinity" and target["numericDomain"] == "finite":
        diagnostics.append(_diagnostic("incompatibleDomain", path))
        return "incompatible"
    if not _subset_values(source["allowedValues"], target["allowedValues"]):
        diagnostics.append(_diagnostic("incompatibleAllowedValues", path))
        return "incompatible"
    if source["type"] == "object":
        status = _merge_compatibility(
            status,
            _shape_compatibility(
                source["shape"],
                target["shape"],
                source["items"],
                target["items"],
                path,
                diagnostics,
            ),
        )
    elif source["type"] in ("candidateSet", "validationList"):
        if source["items"] is None or target["items"] is None:
            diagnostics.append(_diagnostic("incompatibleItems", f"{path}.items"))
            status = _merge_compatibility(status, "incompatible")
        else:
            nested = _port_compatibility_internal(
                source["items"], target["items"], f"{path}.items", diagnostics
            )
            if nested != "compatible":
                diagnostics.append(_diagnostic("incompatibleItems", f"{path}.items"))
            status = _merge_compatibility(status, nested)
    condition_unproven = not _condition_implication_proven(source["when"], target["when"])
    if target["required"]:
        if not source["required"] and not _descriptor_has_standalone_fallback(source):
            status = _merge_compatibility(status, "unproven")
            diagnostics.append(_diagnostic("requirednessUnproven", path))
        # Required target availability is the reverse implication from target applicability to
        # source applicability.
        if not _condition_implication_proven(target["when"], source["when"]):
            condition_unproven = True
    if condition_unproven:
        status = _merge_compatibility(status, "unproven")
        diagnostics.append(_diagnostic("conditionUnproven", path))
    return status


def check_port_compatibility(source_raw: Any, target_raw: Any) -> dict[str, Any]:
    source = normalize_port_descriptor(source_raw)
    target = normalize_port_descriptor(target_raw)
    if not source["ok"] or not target["ok"]:
        failed: list[Any] = []
        if not source["ok"]:
            failed.extend(source["diagnostics"])
        if not target["ok"]:
            failed.extend(target["diagnostics"])
        return {
            "status": "unproven",
            "compatible": False,
            "diagnostics": _bounded_diagnostics(failed),
        }
    diagnostics: list[Any] = []
    try:
        status = _port_compatibility_internal(source["value"], target["value"], "port", diagnostics)
    except Exception as error:  # noqa: BLE001
        status = "unproven"
        diagnostics.extend(_diagnostics_for(error))
    return {
        "status": status,
        "compatible": status == "compatible",
        "diagnostics": _bounded_diagnostics(diagnostics),
    }


port_compatibility = check_port_compatibility
check_descriptor_compatibility = check_port_compatibility


# --- caller narrowing ---------------------------------------------------------------------------


def _caller_shape_narrower(
    base: Any,
    nxt: Any,
    base_items: Any,
    next_items: Any,
    path: str,
    diagnostics: list[Any],
    role: str = "output",
) -> bool:
    start = len(diagnostics)
    if base is None:
        if nxt is not None and nxt["kind"] == "array":
            diagnostics.append(_diagnostic("callerWidening", path))
            return False
        return True
    if nxt is None or base["kind"] != nxt["kind"]:
        diagnostics.append(_diagnostic("callerWidening", path))
        return False
    if base["kind"] == "opaque":
        if base["name"] != nxt["name"] or (base["closed"] and not nxt["closed"]):
            diagnostics.append(_diagnostic("callerWidening", path))
        return len(diagnostics) == start
    if base["kind"] == "array":
        if nxt["minItems"] < base["minItems"] or nxt["maxItems"] > base["maxItems"]:
            diagnostics.append(_diagnostic("callerWidening", path))
        if base_items is None or next_items is None:
            diagnostics.append(_diagnostic("callerWidening", f"{path}.items"))
        else:
            _caller_descriptor_narrower(base_items, next_items, f"{path}.items", diagnostics, role)
        return len(diagnostics) == start
    if nxt["minProperties"] < base["minProperties"] or nxt["maxProperties"] > base["maxProperties"]:
        diagnostics.append(_diagnostic("callerWidening", path))
    if base["additionalProperties"] == "reject" and nxt["additionalProperties"] != "reject":
        diagnostics.append(_diagnostic("callerWidening", f"{path}.additionalProperties"))
    base_keys = _sorted_strings(base["properties"].keys())
    next_keys = _sorted_strings(nxt["properties"].keys())
    for key in base["required"]:
        if key not in nxt["required"]:
            diagnostics.append(_diagnostic("callerWidening", f"{path}.required"))
    for key in base_keys:
        if key in nxt["properties"]:
            _caller_descriptor_narrower(
                base["properties"][key],
                nxt["properties"][key],
                f"{path}.properties.{_path_key(key)}",
                diagnostics,
                role,
            )
        elif key in base["required"] or nxt["additionalProperties"] == "allow":
            diagnostics.append(_diagnostic("callerWidening", f"{path}.properties.{_path_key(key)}"))
    for key in next_keys:
        if key not in base["properties"] and base["additionalProperties"] == "reject":
            diagnostics.append(_diagnostic("callerWidening", f"{path}.properties.{_path_key(key)}"))
    return len(diagnostics) == start


def _caller_descriptor_narrower(
    base: dict, nxt: dict, path: str, diagnostics: list[Any], role: str = "output"
) -> bool:
    start = len(diagnostics)
    if (
        base["type"] != nxt["type"]
        or base["kind"] != nxt["kind"]
        or base["unit"] != nxt["unit"]
        or base["pressureReference"] != nxt["pressureReference"]
        or base["nullable"] is not nxt["nullable"]
        or _canonical_encode(base["when"]) != _canonical_encode(nxt["when"])
        or _canonical_encode(base["default"]) != _canonical_encode(nxt["default"])
    ):
        diagnostics.append(_diagnostic("callerWidening", path))
        return False
    # Input overrides constrain caller-supplied values; output overrides describe claims about
    # emitted values, so requiredness and numeric domain must remain exact for outputs.
    if (
        (base["required"] is not nxt["required"])
        if role == "output"
        else (base["required"] and not nxt["required"])
    ):
        diagnostics.append(_diagnostic("callerWidening", f"{path}.required"))
    if (
        base["numericDomain"] != nxt["numericDomain"]
        if role == "output"
        else base["numericDomain"] == "finite" and nxt["numericDomain"] != "finite"
    ):
        diagnostics.append(_diagnostic("callerWidening", f"{path}.numericDomain"))
    if not _subset_values(nxt["allowedValues"], base["allowedValues"]):
        diagnostics.append(_diagnostic("callerWidening", f"{path}.allowedValues"))
    if base["type"] == "object":
        _caller_shape_narrower(
            base["shape"],
            nxt["shape"],
            base["items"],
            nxt["items"],
            f"{path}.shape",
            diagnostics,
            role,
        )
    elif base["type"] in ("candidateSet", "validationList"):
        if base["items"] is None and nxt["items"] is not None:
            pass  # Adding an item contract to an untyped aggregate is a strict narrowing.
        elif base["items"] is None or nxt["items"] is None:
            diagnostics.append(_diagnostic("callerWidening", f"{path}.items"))
        else:
            _caller_descriptor_narrower(
                base["items"], nxt["items"], f"{path}.items", diagnostics, role
            )
    return len(diagnostics) == start


CALLER_DESCRIPTOR_KEYS = _DESCRIPTOR_KEYS


def _merge_caller_shape(
    base_shape: Any, override_shape: Any, path: str, diagnostics: list[Any]
) -> Any:
    if not _is_record(base_shape) or not _is_record(override_shape):
        return override_shape
    merged: dict[str, Any] = {}
    for key in _sorted_strings(base_shape.keys()):
        merged[key] = base_shape[key]
    for key in _sorted_strings(_key_list(override_shape)):
        value = override_shape[key]
        if key == "properties" and _is_record(value) and _is_record(base_shape.get("properties")):
            base_properties = base_shape["properties"]
            properties: dict[str, Any] = {}
            for prop in _sorted_strings(base_properties.keys()):
                properties[prop] = base_properties[prop]
            for prop in _sorted_strings(_key_list(value)):
                override_descriptor = value[prop]
                properties[prop] = (
                    _merge_caller_descriptor(
                        base_properties[prop],
                        override_descriptor,
                        f"{path}.properties.{_path_key(prop)}",
                        diagnostics,
                    )
                    if prop in base_properties and _is_record(override_descriptor)
                    else override_descriptor
                )
            merged[key] = properties
        else:
            merged[key] = value
    return merged


def _merge_caller_descriptor(
    base: dict, override: dict, path: str, diagnostics: list[Any]
) -> dict[str, Any]:
    merged: dict[str, Any] = {}
    for key in _sorted_strings(base.keys()):
        merged[key] = base[key]
    for key in _sorted_strings(_key_list(override)):
        if key not in CALLER_DESCRIPTOR_KEYS:
            diagnostics.append(_diagnostic("unsupportedKey", f"{path}.{_path_key(key)}"))
            continue
        value = override[key]
        if key == "items" and _is_record(base.get("items")) and _is_record(value):
            merged[key] = _merge_caller_descriptor(
                base["items"], value, f"{path}.items", diagnostics
            )
        elif key == "shape" and _is_record(base.get("shape")) and _is_record(value):
            merged[key] = _merge_caller_shape(base["shape"], value, f"{path}.shape", diagnostics)
        else:
            merged[key] = value
    return merged


def _apply_caller_map(
    base_map: dict[str, Any], caller_map: Any, role: str, path: str, diagnostics: list[Any]
) -> dict[str, Any]:
    result: dict[str, Any] = {}
    base_keys = _sorted_strings(base_map.keys())
    caller_keys = _sorted_strings(caller_map.keys()) if caller_map else []
    for key in caller_keys:
        if key not in base_map:
            diagnostics.append(_diagnostic("callerUnknownPort", f"{path}.{_path_key(key)}"))
    for key in base_keys:
        base = base_map[key]
        nxt = base
        if caller_map and key in caller_map:
            override = caller_map[key]
            if not _is_record(override):
                diagnostics.append(_diagnostic("callerWidening", f"{path}.{_path_key(key)}"))
            else:
                merged = _merge_caller_descriptor(
                    base, override, f"{path}.{_path_key(key)}", diagnostics
                )
                normalized = normalize_port_descriptor(merged, {"role": role})
                if not normalized["ok"]:
                    diagnostics.extend(normalized["diagnostics"])
                else:
                    nxt = normalized["value"]
                    _caller_descriptor_narrower(
                        base, nxt, f"{path}.{_path_key(key)}", diagnostics, role
                    )
        result[key] = nxt
    return result


CALLER_ENVELOPE_KEYS = (
    "inputs", "outputs", "inputGroups", "groups", "formulaId", "id", "version", "status", "completeness",
    "schemaVersion", "fingerprint", "hash",
)  # fmt: skip
CALLER_IMMUTABLE_KEYS = (
    "inputGroups", "groups", "formulaId", "id", "version", "status", "completeness", "schemaVersion", "fingerprint",
    "hash",
)  # fmt: skip


def _descriptor_override_grammar(value: Any) -> bool:
    if not _is_record(value):
        return False
    return all(key in CALLER_DESCRIPTOR_KEYS for key in _key_list(value))


def _port_override_map_grammar(value: Any) -> bool:
    if not _is_record(value):
        return False
    return all(_is_record(value[key]) for key in _key_list(value))


def _caller_shorthand_grammar(caller: dict, base_contract: dict) -> bool:
    for key in _key_list(caller):
        if key not in base_contract["inputs"] or not _descriptor_override_grammar(caller[key]):
            return False
    return True


def _caller_envelope_grammar(caller: dict) -> bool:
    keys = _key_list(caller)
    if len(keys) == 0:
        return False
    for key in keys:
        if key not in CALLER_ENVELOPE_KEYS:
            return False
        value = caller[key]
        if key in ("inputs", "outputs"):
            if not _port_override_map_grammar(value):
                return False
        elif key in ("inputGroups", "groups"):
            if not isinstance(value, list):
                return False
        elif not isinstance(value, str):
            return False
    return True


def _caller_mode(caller: dict, base_contract: dict) -> str:
    shorthand = _caller_shorthand_grammar(caller, base_contract)
    envelope = _caller_envelope_grammar(caller)
    if shorthand and envelope:
        _throw_reject("ambiguousCaller", "caller")
    if envelope:
        return "envelope"
    if shorthand:
        return "shorthand"
    for key in _key_list(caller):
        if key in CALLER_ENVELOPE_KEYS:
            return "envelope"
    return "shorthand"


def resolve_caller_narrowing(base_raw: Any, caller_raw: Any = _UNDEF) -> dict[str, Any]:
    base_result = normalize_formula_contract(base_raw)
    if not base_result["ok"]:
        return _fail_result(base_result["diagnostics"])
    caller_snapshot = _snapshot_caller({} if caller_raw is _UNDEF else caller_raw)
    if not caller_snapshot["ok"]:
        return _fail_result(caller_snapshot["error"])
    try:
        caller = caller_snapshot["value"]
        if not _is_record(caller):
            _throw_reject("invalidRecord", "caller")
        base = base_result["value"]
        mode = _caller_mode(caller, base)
        if mode == "envelope":
            _require_allowed_keys(caller, CALLER_ENVELOPE_KEYS, "caller")
            input_overrides = _own_value(caller, "inputs", {})
            output_overrides = _own_value(caller, "outputs", {})
        else:
            input_overrides = caller
            output_overrides = {}
        if not _is_record(input_overrides) or not _is_record(output_overrides):
            _throw_reject("invalidRecord", "caller")
        diagnostics: list[Any] = []
        inputs = _apply_caller_map(
            base["inputs"], input_overrides, "input", "caller.inputs", diagnostics
        )
        outputs = _apply_caller_map(
            base["outputs"], output_overrides, "output", "caller.outputs", diagnostics
        )
        if mode == "envelope":
            for key in CALLER_IMMUTABLE_KEYS:
                if _has_own(caller, key):
                    diagnostics.append(_diagnostic("callerImmutable", f"caller.{key}"))
        if len(diagnostics) > 0:
            return _fail_result(diagnostics)
        contract: dict[str, Any] = {
            "schemaVersion": base["schemaVersion"],
            "id": base["id"],
            "version": base["version"],
            "inputs": inputs,
            "outputs": outputs,
            "inputGroups": base["inputGroups"],
            "completeness": base["completeness"],
            "status": base["status"],
        }
        contract["fingerprint"] = hash_canonical(contract)
        return _ok_result(contract)
    except Exception as error:  # noqa: BLE001
        return _fail_result(error)


narrow_formula_contract = resolve_caller_narrowing
resolve_caller_contract = resolve_caller_narrowing
apply_caller_narrowing = resolve_caller_narrowing


def normalize_formula_port_contract(raw: Any) -> dict[str, Any]:
    return normalize_formula_contract(raw)


def validate_formula_contract(raw: Any) -> list[Any]:
    result = normalize_formula_contract(raw)
    return [] if result["ok"] else result["diagnostics"]


GRAPH_PORT_CONTRACT_ERRORS = DIAGNOSTIC_MESSAGES

# Internal aliases (see the JavaScript source).
serialize_canonical = canonical_serialize
fingerprint_canonical = hash_canonical
evaluate_closed_condition = evaluate_condition
normalize_closed_condition = normalize_condition
normalize_closed_default = normalize_default_spec
compare_port_contracts = check_port_compatibility
