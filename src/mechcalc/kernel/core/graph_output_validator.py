"""Port of ``engine/calculation-engine/src/core/graph-output-validator.js``.

Validates a runtime input or output map against port descriptors and returns
``{"value": <detached copy or None>, "diagnostics": [...]}``.  The JS defences against
runtime tampering (captured intrinsics, Proxy/accessor/prototype checks) are dropped; every
check a plain Python value can trigger is kept with the same code, path and ordering.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from typing import Any

from ... import _js
from .graph_port_contracts import evaluate_condition
from .units import canonical_unit_by_kind, normalize_unit_token

MAX_DEPTH = 32
MAX_NODES = 2048
MAX_PROPERTIES = 256
MAX_ARRAY_LENGTH = 256
MAX_STRING_LENGTH = 4096
MAX_DIAGNOSTICS = 64
MAX_DIAGNOSTIC_LENGTH = 192
MAX_PATH_LENGTH = 256

DIAGNOSTIC_MESSAGES = {
    "boundary": "Runtime output contains an unsupported data boundary.",
    "limit": "Runtime output exceeds a validator limit.",
    "unknownOutput": "Runtime output contains an undeclared output.",
    "missingRequired": "Runtime output is missing a required output.",
    "conditionalPresent": "Runtime output is present while its condition is false.",
    "conditionUnresolved": "Runtime output condition could not be resolved.",
    "type": "Runtime output has an incompatible value type.",
    "nullability": "Runtime output contains a disallowed null value.",
    "quantity": "Runtime output quantity metadata is incompatible.",
    "numericDomain": "Runtime output number is outside its declared numeric domain.",
    "allowedValue": "Runtime output value is not in its declared allowed set.",
    "shape": "Runtime output shape is incompatible.",
    "aggregate": "Runtime output aggregate envelope is incompatible.",
    "item": "Runtime output aggregate item is incompatible.",
}

DIAGNOSTIC_CODES = {
    "boundary": "runtime-output-boundary",
    "limit": "runtime-output-limit",
    "unknownOutput": "runtime-output-unknown-output",
    "missingRequired": "runtime-output-missing-required",
    "conditionalPresent": "runtime-output-conditional-present",
    "conditionUnresolved": "runtime-output-condition-unresolved",
    "type": "runtime-output-type",
    "nullability": "runtime-output-nullability",
    "quantity": "runtime-output-quantity",
    "numericDomain": "runtime-output-numeric-domain",
    "allowedValue": "runtime-output-allowed-value",
    "shape": "runtime-output-shape",
    "aggregate": "runtime-output-aggregate",
    "item": "runtime-output-item",
}

INPUT_DIAGNOSTIC_MESSAGES = {
    "boundary": "Runtime input contains an unsupported data boundary.",
    "unknownInput": "Runtime input contains an undeclared input.",
    "conditionalPresent": "Runtime input is present while its condition is false.",
    "conditionUnresolved": "Runtime input condition could not be resolved.",
    "type": "Runtime input has an incompatible value type.",
    "nullability": "Runtime input contains a disallowed null value.",
    "quantity": "Runtime input quantity metadata is incompatible.",
    "numericDomain": "Runtime input number is outside its declared numeric domain.",
    "allowedValue": "Runtime input value is not in its declared allowed set.",
    "shape": "Runtime input shape is incompatible.",
    "aggregate": "Runtime input aggregate envelope is incompatible.",
    "item": "Runtime input aggregate item is incompatible.",
}

INPUT_DIAGNOSTIC_CODES = {
    "boundary": "runtime-input-boundary",
    "unknownInput": "runtime-input-unknown-input",
    "conditionalPresent": "runtime-input-conditional-present",
    "conditionUnresolved": "runtime-input-condition-unresolved",
    "type": "runtime-input-type",
    "nullability": "runtime-input-nullability",
    "quantity": "runtime-input-quantity",
    "numericDomain": "runtime-input-numeric-domain",
    "allowedValue": "runtime-input-allowed-value",
    "shape": "runtime-input-shape",
    "aggregate": "runtime-input-aggregate",
    "item": "runtime-input-item",
}

VALUE_TYPES = ("quantity", "number", "text", "boolean", "object", "validationList", "candidateSet")
DESCRIPTOR_FIELDS = (
    "type", "kind", "unit", "pressureReference", "required", "nullable", "when", "default",
    "allowedValues", "numericDomain", "shape", "items",
)  # fmt: skip
RUNTIME_ENVELOPE_FIELDS = (
    "type", "value", "kind", "unit", "pressureReference", "displayUnit", "displayProfileId",
    "submittedUnitToken", "normalizedInputUnit", "items", "candidates", "selectedId",
)  # fmt: skip
_PRESSURE_REFERENCE_NAMES = ("gauge", "absolute", "differential")
NUMERIC_DOMAINS = ("finite", "finiteOrInfinity")
SHAPE_KINDS = ("opaque", "record", "array")
_COMPARISON_OPERATORS = ("equals", "notEquals", "in", "notIn")
_SCALAR_TYPES = ("number", "text", "boolean")
_AGGREGATE_TYPES = ("validationList", "candidateSet")


_UNDEFINED: Any = object()  # an omitted ``options`` argument (JS default ``{}``)


class _ValidatorError(Exception):
    """The JS ``{ tag: INTERNAL_ERROR_TAG, code, path }`` throwable."""

    def __init__(self, code: str, path: Any) -> None:
        super().__init__(code)
        self.code = code
        self.path = path


def _throw(code: str, path: Any) -> None:
    raise _ValidatorError(code, path)


def _reject_boundary(path: Any) -> None:
    raise _ValidatorError("boundary", path)


def _reject_limit(path: Any) -> None:
    raise _ValidatorError("limit", path)


# --- JS value helpers ---------------------------------------------------------------------


def _len16(text: str) -> int:
    """``string.length`` in UTF-16 code units."""
    if text.isascii():
        return len(text)
    return len(text) + sum(1 for character in text if ord(character) > 0xFFFF)


def _u16(text: str) -> bytes:
    """Sort key giving the JS ``<`` order on strings (UTF-16 code units)."""
    return text.encode("utf-16-be", "surrogatepass")


def _compare_strings(left: str, right: str) -> int:
    left_key = _u16(left)
    right_key = _u16(right)
    return -1 if left_key < right_key else 1 if left_key > right_key else 0


def _js_type(value: Any) -> str:
    """``typeof`` with ``null`` reported separately ("null")."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if _js.is_number(value):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, (dict, list)):
        return "object"
    if callable(value):
        return "function"
    return "object"


def _is_object(value: Any) -> bool:
    return _js_type(value) == "object"


def _is_exotic(value: Any) -> bool:
    """Anything that is an object but not a plain ``dict``/``list`` (JS branded exotics)."""
    return not isinstance(value, (dict, list))


def _is_nan(value: Any) -> bool:
    return _js.is_number(value) and value != value


def _strict_equals(left: Any, right: Any) -> bool:
    """``===`` between JSON-like values."""
    if left is None or right is None:
        return left is None and right is None
    if isinstance(left, bool) or isinstance(right, bool):
        return isinstance(left, bool) and isinstance(right, bool) and left == right
    if _js.is_number(left) and _js.is_number(right):
        return left == right
    if isinstance(left, str) and isinstance(right, str):
        return left == right
    return left is right


def _same_value_zero(left: Any, right: Any) -> bool:
    if _is_nan(left) and _is_nan(right):
        return True
    return _strict_equals(left, right)


def _includes(values: tuple[Any, ...], value: Any) -> bool:
    return any(_same_value_zero(item, value) for item in values)


def _is_pressure_reference(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value in _PRESSURE_REFERENCE_NAMES)


def _is_safe_string(value: Any, allow_empty: bool = True) -> bool:
    return (
        isinstance(value, str)
        and _len16(value) <= MAX_STRING_LENGTH
        and (allow_empty or len(value) > 0)
    )


def _is_safe_key(value: Any) -> bool:
    if not _is_safe_string(value, False):
        return False
    for character in value:
        code = ord(character)
        if code <= 0x1F or 0x7F <= code <= 0x9F or code in (0x2028, 0x2029):
            return False
    return True


def _rendered_key(value: Any) -> str:
    if not isinstance(value, str):
        return "?"
    parts = []
    for character in value:
        code = ord(character)
        safe = (
            0x30 <= code <= 0x39
            or 0x41 <= code <= 0x5A
            or 0x61 <= code <= 0x7A
            or code in (0x2E, 0x2D, 0x5F)
        )
        if safe:
            parts.append(character)
        else:
            parts.append("??" if code > 0xFFFF else "?")
    return "".join(parts) or "?"


def _base(path: Any) -> str:
    return path if isinstance(path, str) and len(path) > 0 else "?"


def _append_path(path: Any, segment: Any) -> str:
    return f"{_base(path)}.{_rendered_key(segment)}"


def _append_index(path: Any, index: int) -> str:
    return f"{_base(path)}[{index}]"


def _bound_path(path: Any) -> str:
    if not isinstance(path, str):
        return "?"
    if path.isascii():
        return path[:MAX_PATH_LENGTH]
    units = _u16(path)[: MAX_PATH_LENGTH * 2]
    return units.decode("utf-16-be", "surrogatepass")


def _own_field(entries: list[tuple[str, Any]], key: Any) -> tuple[bool, Any]:
    for entry_key, entry_value in entries:
        if isinstance(key, str) and entry_key == key:
            return True, entry_value
    return False, None


def _record_entries(value: Any, path: Any) -> list[tuple[str, Any]]:
    if not isinstance(value, dict):
        _reject_boundary(path)
    if len(value) > MAX_PROPERTIES:
        _reject_limit(path)
    # Reflect.ownKeys lists string keys before symbol keys, so an over-long key is reported
    # before a key that is not a string.
    for key in value:
        if isinstance(key, str) and _len16(key) > MAX_STRING_LENGTH:
            _reject_limit(path)
    for key in value:
        if not isinstance(key, str):
            _reject_boundary(path)
    entries = list(value.items())
    entries.sort(key=lambda entry: _u16(entry[0]))
    return entries


def _array_entries(value: Any, path: Any) -> list[Any]:
    if not isinstance(value, list):
        _reject_boundary(path)
    if len(value) > MAX_ARRAY_LENGTH:
        _reject_limit(path)
    return list(value)


def _js_record(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """An object built by defining ``pairs`` in order, in JS property order."""
    record = dict(pairs)
    if any(key[:1].isdigit() for key in record):
        return {key: record[key] for key in _js.object_keys(record)}
    return record


# --- traversal state -----------------------------------------------------------------------


def _new_state() -> dict[str, Any]:
    return {"active": set(), "nodes": 0}


def _enter(
    value: Any, state: dict[str, Any], depth: int, path: Any, array: bool, visit: Callable[[], Any]
) -> Any:
    if depth > MAX_DEPTH:
        _reject_limit(path)
    if not _is_object(value):
        _reject_boundary(path)
    identity = id(value)
    if identity in state["active"]:
        _reject_boundary(path)
    if state["nodes"] >= MAX_NODES:
        _reject_limit(path)
    if not isinstance(value, list if array else dict):
        _reject_boundary(path)
    state["nodes"] += 1
    state["active"].add(identity)
    try:
        return visit()
    finally:
        state["active"].discard(identity)


# --- descriptor (authority) validation -----------------------------------------------------


def _validate_primitive_array_authority(
    raw: Any, path: str, state: dict[str, Any], validate_value: Callable[[Any, str], None]
) -> list[Any]:
    def visit() -> list[Any]:
        values = _array_entries(raw, path)
        for index, item in enumerate(values):
            validate_value(item, _append_index(path, index))
        return values

    return _enter(raw, state, 0, path, True, visit)


def _validate_condition_primitive(value: Any, path: str, allow_infinity: bool) -> None:
    if value is None or isinstance(value, (bool, str)):
        if isinstance(value, str) and _len16(value) > MAX_STRING_LENGTH:
            _reject_limit(path)
        return
    if _js.is_number(value):
        if value != value or (not allow_infinity and not math.isfinite(value)):
            _reject_boundary(path)
        return
    _reject_boundary(path)


def _validate_condition(raw: Any, path: str, state: dict[str, Any], depth: int = 0) -> None:
    if raw is None:
        if depth == 0:
            return
        _reject_boundary(path)

    def visit() -> None:
        entries = _record_entries(raw, path)
        if len(entries) != 1:
            _reject_boundary(path)
        operator, operand = entries[0]
        operator_path = _append_path(path, operator)
        if operator in ("all", "any"):

            def visit_terms() -> None:
                terms = _array_entries(operand, operator_path)
                if operator == "any" and len(terms) == 0:
                    _reject_boundary(path)
                for index, term in enumerate(terms):
                    _validate_condition(term, _append_index(operator_path, index), state, depth + 1)

            _enter(operand, state, depth + 1, operator_path, True, visit_terms)
            return
        if operator == "not":
            _validate_condition(operand, _append_path(path, "not"), state, depth + 1)
            return
        if operator in ("present", "absent"):
            if isinstance(operand, str):
                if not _is_safe_key(operand):
                    if _len16(operand) > MAX_STRING_LENGTH:
                        _reject_limit(path)
                    _reject_boundary(path)
                return

            def visit_presence() -> None:
                body = _record_entries(operand, operator_path)
                if len(body) != 1 or body[0][0] != "key" or not _is_safe_key(body[0][1]):
                    _reject_boundary(path)

            _enter(operand, state, depth + 1, operator_path, False, visit_presence)
            return
        if operator not in _COMPARISON_OPERATORS:
            _reject_boundary(path)
        membership = operator in ("in", "notIn")

        def check_item(item: Any, item_path: str) -> None:
            _validate_condition_primitive(item, item_path, False)

        if isinstance(operand, list):

            def visit_tuple() -> None:
                pair = _array_entries(operand, operator_path)
                if len(pair) != 2:
                    _reject_boundary(path)
                if not _is_safe_key(pair[0]):
                    _reject_boundary(path)
                if membership:
                    _validate_primitive_array_authority(
                        pair[1], f"{path}.{operator}.values", state, check_item
                    )
                else:
                    _validate_condition_primitive(pair[1], f"{path}.{operator}.value", False)

            _enter(operand, state, depth + 1, operator_path, True, visit_tuple)
            return

        def visit_body() -> None:
            body = _record_entries(operand, operator_path)
            if _own_field(body, "key")[0]:
                key_field = "key"
            elif _own_field(body, "field")[0]:
                key_field = "field"
            else:
                key_field = None
                _reject_boundary(path)
            permitted = (key_field, "values") if membership else (key_field, "value")
            if len(body) != len(permitted):
                _reject_boundary(path)
            for entry_key, _ in body:
                if entry_key not in permitted:
                    _reject_boundary(path)
            if not _is_safe_key(_own_field(body, key_field)[1]):
                _reject_boundary(path)
            if membership:
                exists, values = _own_field(body, "values")
                if not exists:
                    _reject_boundary(path)
                _validate_primitive_array_authority(
                    values, f"{path}.{operator}.values", state, check_item
                )
            else:
                exists, value = _own_field(body, "value")
                if not exists:
                    _reject_boundary(path)
                _validate_condition_primitive(value, f"{path}.{operator}.value", False)

        _enter(operand, state, depth + 1, operator_path, False, visit_body)

    _enter(raw, state, depth, path, False, visit)


def _invert_runtime_condition_operator(operator: str) -> str | None:
    return {
        "present": "absent",
        "absent": "present",
        "equals": "notEquals",
        "notEquals": "equals",
        "in": "notIn",
        "notIn": "in",
    }.get(operator)


def _runtime_condition_leaf(raw: Any, negated: bool = False) -> dict[str, Any] | None:
    entries = _record_entries(raw, "outputDescriptors")
    operator, operand = entries[0]
    if operator == "not":
        return _runtime_condition_leaf(operand, not negated)
    if operator in ("all", "any"):
        return None
    effective = _invert_runtime_condition_operator(operator) if negated else operator
    if effective in ("present", "absent"):
        if isinstance(operand, str):
            key = operand
        else:
            key = _own_field(_record_entries(operand, "outputDescriptors"), "key")[1]
        return {"op": effective, "key": key}
    if effective not in _COMPARISON_OPERATORS:
        return None
    value = None
    values = None
    membership = effective in ("in", "notIn")
    if isinstance(operand, list):
        pair = _array_entries(operand, "outputDescriptors")
        key = pair[0]
        if membership:
            values = pair[1]
        else:
            value = pair[1]
    else:
        body = _record_entries(operand, "outputDescriptors")
        key_field = "key" if _own_field(body, "key")[0] else "field"
        key = _own_field(body, key_field)[1]
        if membership:
            values = _own_field(body, "values")[1]
        else:
            value = _own_field(body, "value")[1]
    return {"op": effective, "key": key, "value": value, "values": values}


def _collect_runtime_condition_leaves(raw: Any, target: list[dict[str, Any]]) -> None:
    entries = _record_entries(raw, "outputDescriptors")
    operator, operand = entries[0]
    if operator == "all":
        for term in _array_entries(operand, "outputDescriptors"):
            _collect_runtime_condition_leaves(term, target)
        return
    leaf = _runtime_condition_leaf(raw)
    if leaf is not None:
        target.append(leaf)


def _runtime_primitive_array_contains(values: list[Any], value: Any) -> bool:
    return any(_same_value_zero(item, value) for item in values)


def _runtime_condition_is_contradictory(raw: Any) -> bool:
    leaves: list[dict[str, Any]] = []
    _collect_runtime_condition_leaves(raw, leaves)
    comparison = _COMPARISON_OPERATORS
    for left_index, left in enumerate(leaves):
        for right in leaves[left_index + 1 :]:
            if not _strict_equals(left["key"], right["key"]):
                continue
            lop = left["op"]
            rop = right["op"]
            if (lop == "present" and rop == "absent") or (lop == "absent" and rop == "present"):
                return True
            if (lop == "absent" and rop in comparison) or (rop == "absent" and lop in comparison):
                return True
            lv = left.get("value")
            rv = right.get("value")
            if lop == "equals" and rop == "equals" and not _same_value_zero(lv, rv):
                return True
            if lop == "equals" and rop == "notEquals" and _same_value_zero(lv, rv):
                return True
            if rop == "equals" and lop == "notEquals" and _same_value_zero(lv, rv):
                return True
            if (
                lop == "equals"
                and rop == "in"
                and not _runtime_primitive_array_contains(right["values"], lv)
            ):
                return True
            if (
                rop == "equals"
                and lop == "in"
                and not _runtime_primitive_array_contains(left["values"], rv)
            ):
                return True
            if lop == "equals" and rop == "notIn" and _runtime_primitive_array_contains(right["values"], lv):
                return True
            if rop == "equals" and lop == "notIn" and _runtime_primitive_array_contains(left["values"], rv):
                return True
            if lop == "in" and rop == "in":
                overlap = any(
                    _runtime_primitive_array_contains(right["values"], item) for item in left["values"]
                )
                if not overlap:
                    return True
    for leaf in leaves:
        if leaf["op"] == "in" and len(leaf["values"]) == 0:
            return True
    return False


def _validate_bound_integer(value: Any, path: str) -> None:
    if not _js.is_safe_integer(value) or value < 0 or value > MAX_ARRAY_LENGTH:
        _reject_boundary(path)


def _validate_string_array(raw: Any, path: str, state: dict[str, Any], sorted_: bool) -> None:
    def visit() -> None:
        values = _array_entries(raw, path)
        previous = None
        for index, item in enumerate(values):
            if not _is_safe_key(item):
                _reject_boundary(_append_index(path, index))
            if sorted_ and previous is not None and _compare_strings(previous, item) >= 0:
                _reject_boundary(_append_index(path, index))
            previous = item

    _enter(raw, state, 0, path, True, visit)


def _validate_shape(
    raw: Any, path: str, state: dict[str, Any], depth: int, input_role: bool = False
) -> str:
    def visit() -> str:
        entries = _record_entries(raw, path)
        exists, kind = _own_field(entries, "kind")
        if not exists or not isinstance(kind, str) or kind not in SHAPE_KINDS:
            _reject_boundary(path)
        if kind == "opaque":
            if input_role and len(entries) == 1:
                return kind
            if len(entries) != 3:
                _reject_boundary(path)
            name_exists, name = _own_field(entries, "name")
            closed_exists, closed = _own_field(entries, "closed")
            if not name_exists or not _is_safe_key(name) or not closed_exists or not isinstance(closed, bool):
                _reject_boundary(path)
            for key, _ in entries:
                if key not in ("kind", "name", "closed"):
                    _reject_boundary(path)
            return kind
        if kind == "array":
            if len(entries) != 3:
                _reject_boundary(path)
            min_exists, min_items = _own_field(entries, "minItems")
            max_exists, max_items = _own_field(entries, "maxItems")
            if not min_exists or not max_exists:
                _reject_boundary(path)
            _validate_bound_integer(min_items, f"{path}.minItems")
            _validate_bound_integer(max_items, f"{path}.maxItems")
            if min_items > max_items:
                _reject_boundary(path)
            for key, _ in entries:
                if key not in ("kind", "minItems", "maxItems"):
                    _reject_boundary(path)
            return kind

        properties = _own_field(entries, "properties")
        required = _own_field(entries, "required")
        min_properties = _own_field(entries, "minProperties")
        max_properties = _own_field(entries, "maxProperties")
        additional = _own_field(entries, "additionalProperties")
        if (
            len(entries) != 6
            or not properties[0]
            or not required[0]
            or not min_properties[0]
            or not max_properties[0]
            or not additional[0]
        ):
            _reject_boundary(path)
        allowed_keys = (
            "kind", "properties", "required", "minProperties", "maxProperties",
            "additionalProperties",
        )  # fmt: skip
        for key, _ in entries:
            if key not in allowed_keys:
                _reject_boundary(path)
        properties_path = f"{path}.properties"

        def visit_properties() -> None:
            property_entries = _record_entries(properties[1], properties_path)
            previous = None
            for property_key, property_descriptor in property_entries:
                if not _is_safe_key(property_key):
                    _reject_boundary(properties_path)
                if previous is not None and _compare_strings(previous, property_key) > 0:
                    _reject_boundary(properties_path)
                previous = property_key
                if input_role:
                    _validate_input_descriptor(property_descriptor, state, depth + 2)
                else:
                    _validate_descriptor(property_descriptor, state, depth + 2)

        _enter(properties[1], state, depth + 1, properties_path, False, visit_properties)
        required_path = f"{path}.required"
        _validate_string_array(required[1], required_path, state, True)
        required_values = _array_entries(required[1], required_path)
        property_keys = {key for key, _ in _record_entries(properties[1], properties_path)}
        previous_required = None
        for required_key in required_values:
            if not _is_safe_key(required_key) or required_key not in property_keys:
                _reject_boundary(required_path)
            if previous_required is not None and _compare_strings(previous_required, required_key) >= 0:
                _reject_boundary(required_path)
            previous_required = required_key
        _validate_bound_integer(min_properties[1], f"{path}.minProperties")
        _validate_bound_integer(max_properties[1], f"{path}.maxProperties")
        if min_properties[1] > max_properties[1] or max_properties[1] < len(required_values):
            _reject_boundary(path)
        if not (isinstance(additional[1], str) and additional[1] in ("allow", "reject")):
            _reject_boundary(f"{path}.additionalProperties")
        return kind

    return _enter(raw, state, depth, path, False, visit)


def _validate_allowed_values(raw: Any, type_: str, domain: str, path: str, state: dict[str, Any]) -> None:
    if raw is None:
        return

    def visit() -> None:
        values = _array_entries(raw, path)
        if len(values) == 0:
            _reject_boundary(path)
        seen: list[Any] = []
        for index, value in enumerate(values):
            if type_ in ("number", "quantity"):
                if not _js.is_number(value) or value != value:
                    _reject_boundary(_append_index(path, index))
                if domain == "finite" and not _js.is_finite(value):
                    _reject_boundary(_append_index(path, index))
            elif type_ == "text":
                if not _is_safe_string(value):
                    _reject_boundary(_append_index(path, index))
            elif type_ == "boolean":
                if not isinstance(value, bool):
                    _reject_boundary(_append_index(path, index))
            else:
                _reject_boundary(path)
            for prior in seen:
                if _same_value_zero(prior, value):
                    _reject_boundary(_append_index(path, index))
            seen.append(value)

    _enter(raw, state, 0, path, True, visit)


def _check_quantity_descriptor(kind: Any, unit: Any, pressure_reference: Any) -> bool:
    """The quantity branch of a descriptor: True when it is acceptable."""
    if not isinstance(kind, str) or kind not in canonical_unit_by_kind:
        return False
    if not isinstance(unit, str):
        return False
    try:
        resolution = normalize_unit_token(kind, unit)
    except Exception:  # noqa: BLE001 - JS catches every failure
        return False
    if resolution.get("semanticDenominator") is not None:
        return False
    if resolution.get("unit") != unit:
        return False
    if not _is_pressure_reference(pressure_reference):
        return False
    if kind != "pressure" and pressure_reference is not None:
        return False
    embedded = resolution.get("pressureReference")
    return not (kind == "pressure" and embedded is not None and embedded != pressure_reference)


def _validate_descriptor(raw: Any, state: dict[str, Any], depth: int = 0) -> None:
    where = "outputDescriptors"

    def visit() -> None:
        entries = _record_entries(raw, where)
        if len(entries) != len(DESCRIPTOR_FIELDS):
            _reject_boundary(where)
        for key, _ in entries:
            if key not in DESCRIPTOR_FIELDS:
                _reject_boundary(where)
        for field in DESCRIPTOR_FIELDS:
            if not _own_field(entries, field)[0]:
                _reject_boundary(where)
        fields = dict(entries)

        type_ = fields["type"]
        if not isinstance(type_, str) or type_ not in VALUE_TYPES:
            _reject_boundary(where)
        kind = fields["kind"]
        unit = fields["unit"]
        pressure_reference = fields["pressureReference"]
        if type_ == "quantity":
            if not _check_quantity_descriptor(kind, unit, pressure_reference):
                _reject_boundary(where)
        elif kind is not None or unit is not None or pressure_reference is not None:
            _reject_boundary(where)

        if not isinstance(fields["required"], bool) or fields["nullable"] is not False:
            _reject_boundary(where)
        if fields["default"] is not None:
            _reject_boundary(where)

        when = fields["when"]
        if when is not None:
            _validate_condition(when, where, state)
            if _runtime_condition_is_contradictory(when):
                _reject_boundary(where)

        numeric_domain = fields["numericDomain"]
        if not isinstance(numeric_domain, str) or numeric_domain not in NUMERIC_DOMAINS:
            _reject_boundary(where)
        if numeric_domain == "finiteOrInfinity" and type_ not in ("number", "quantity"):
            _reject_boundary(where)

        allowed_values = fields["allowedValues"]
        if allowed_values is not None:
            _validate_allowed_values(allowed_values, type_, numeric_domain, where, state)

        shape = fields["shape"]
        items = fields["items"]
        if type_ in _AGGREGATE_TYPES:
            if shape is not None:
                _reject_boundary(where)
            if allowed_values is not None:
                _reject_boundary(where)
            if items is not None:
                _validate_descriptor(items, state, depth + 1)
            return
        if type_ != "object":
            if shape is not None or items is not None or (
                allowed_values is not None and type_ not in ("number", "quantity", "text", "boolean")
            ):
                _reject_boundary(where)
            return
        if allowed_values is not None:
            _reject_boundary(where)
        if shape is None:
            if items is not None:
                _reject_boundary(where)
            return
        shape_kind = _validate_shape(shape, where, state, depth + 1)
        if shape_kind == "array":
            if items is None:
                _reject_boundary(where)
            _validate_descriptor(items, state, depth + 1)
        elif items is not None:
            _reject_boundary(where)

    _enter(raw, state, depth, where, False, visit)


def _validate_input_default(raw: Any, state: dict[str, Any], depth: int) -> None:
    where = "inputDescriptors"
    if raw is None:
        return

    def visit() -> None:
        entries = _record_entries(raw, where)
        if len(entries) != 2:
            _reject_boundary(where)
        exists, kind = _own_field(entries, "kind")
        if not exists or not isinstance(kind, str):
            _reject_boundary(where)
        if kind == "literal":
            value_exists, value = _own_field(entries, "value")
            if not value_exists:
                _reject_boundary(where)
            _snapshot_generic(value, _new_state(), 0, where, False, True)
            return
        if kind == "copy":
            from_exists, source = _own_field(entries, "from")
            if not from_exists or not _is_safe_key(source):
                _reject_boundary(where)
            return
        if kind == "derived":
            annotation_exists, annotation = _own_field(entries, "annotation")
            if not annotation_exists or not _is_safe_string(annotation, False):
                _reject_boundary(where)
            return
        _reject_boundary(where)

    _enter(raw, state, depth, where, False, visit)


def _validate_input_descriptor(raw: Any, state: dict[str, Any], depth: int = 0) -> None:
    where = "inputDescriptors"

    def visit() -> None:
        entries = _record_entries(raw, where)
        if len(entries) != len(DESCRIPTOR_FIELDS):
            _reject_boundary(where)
        for field in DESCRIPTOR_FIELDS:
            if not _own_field(entries, field)[0]:
                _reject_boundary(where)
        for key, _ in entries:
            if key not in DESCRIPTOR_FIELDS:
                _reject_boundary(where)
        fields = dict(entries)

        type_ = fields["type"]
        if not isinstance(type_, str) or type_ not in VALUE_TYPES:
            _reject_boundary(where)
        kind = fields["kind"]
        unit = fields["unit"]
        pressure_reference = fields["pressureReference"]
        if type_ == "quantity":
            if not _check_quantity_descriptor(kind, unit, pressure_reference):
                _reject_boundary(where)
        elif kind is not None or unit is not None or pressure_reference is not None:
            _reject_boundary(where)

        if not isinstance(fields["required"], bool) or not isinstance(fields["nullable"], bool):
            _reject_boundary(where)
        _validate_input_default(fields["default"], state, depth + 1)

        when = fields["when"]
        if when is not None:
            _validate_condition(when, where, state)
            if _runtime_condition_is_contradictory(when):
                _reject_boundary(where)

        numeric_domain = fields["numericDomain"]
        if (
            not isinstance(numeric_domain, str)
            or numeric_domain not in NUMERIC_DOMAINS
            or (numeric_domain == "finiteOrInfinity" and type_ not in ("number", "quantity"))
        ):
            _reject_boundary(where)

        allowed_values = fields["allowedValues"]
        if allowed_values is not None:
            _validate_allowed_values(allowed_values, type_, numeric_domain, where, state)

        shape = fields["shape"]
        items = fields["items"]
        if type_ in _AGGREGATE_TYPES:
            if shape is not None or allowed_values is not None:
                _reject_boundary(where)
            if items is not None:
                _validate_input_descriptor(items, state, depth + 1)
            return
        if type_ != "object":
            if shape is not None or items is not None or (
                allowed_values is not None and type_ not in ("number", "quantity", "text", "boolean")
            ):
                _reject_boundary(where)
            return
        if allowed_values is not None:
            _reject_boundary(where)
        if shape is None:
            if items is not None:
                _reject_boundary(where)
            return
        shape_kind = _validate_shape(shape, where, state, depth + 1, True)
        if shape_kind == "array":
            if items is None:
                _reject_boundary(where)
            _validate_input_descriptor(items, state, depth + 1)
        elif items is not None:
            _reject_boundary(where)

    _enter(raw, state, depth, where, False, visit)


def _capture_descriptor_map(
    raw: Any, where: str, validate: Callable[[Any, dict[str, Any]], None]
) -> list[tuple[str, Any]]:
    state = _new_state()

    def visit() -> list[tuple[str, Any]]:
        entries = _record_entries(raw, where)
        for key, descriptor in entries:
            if not _is_safe_key(key):
                if _len16(key) > MAX_STRING_LENGTH:
                    _reject_limit(where)
                _reject_boundary(where)
            validate(descriptor, state)
        return entries

    try:
        return _enter(raw, state, 0, where, False, visit)
    except _ValidatorError:
        raise
    except Exception:  # noqa: BLE001 - JS maps any foreign failure to a boundary
        _reject_boundary(where)
        raise  # unreachable


def _capture_input_descriptor_map(raw: Any) -> list[tuple[str, Any]]:
    return _capture_descriptor_map(raw, "inputDescriptors", _validate_input_descriptor)


def _capture_output_descriptor_map(raw: Any) -> list[tuple[str, Any]]:
    return _capture_descriptor_map(raw, "outputDescriptors", _validate_descriptor)


# --- runtime values ------------------------------------------------------------------------


def _snapshot_generic(
    value: Any,
    state: dict[str, Any],
    depth: int,
    path: Any,
    allow_undefined: bool = False,
    allow_infinity: bool = True,
    trusted_path: bool = True,
) -> Any:
    kind = _js_type(value)
    if kind == "null":
        return None
    if kind == "boolean":
        return value
    if kind == "string":
        if _len16(value) > MAX_STRING_LENGTH:
            _reject_limit(path)
        return value
    if kind == "number":
        if value != value:
            _reject_boundary(path)
        if not math.isfinite(value) and not allow_infinity:
            _reject_boundary(path)
        return value
    if kind == "function":
        _reject_boundary(path)
    array = isinstance(value, list)

    def visit() -> Any:
        if array:
            values = _array_entries(value, path)
            return [
                _snapshot_generic(
                    item, state, depth + 1, _append_index(path, index),
                    allow_undefined, allow_infinity, trusted_path,
                )  # fmt: skip
                for index, item in enumerate(values)
            ]
        entries = _record_entries(value, path)
        clone = []
        for key, item in entries:
            child_path = _append_path(path, key) if trusted_path else path
            clone.append(
                (
                    key,
                    _snapshot_generic(
                        item, state, depth + 1, child_path, allow_undefined, allow_infinity, trusted_path
                    ),
                )
            )
        return _js_record(clone)

    return _enter(value, state, depth, path, array, visit)


def _snapshot_condition_context(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, dict):
        _reject_boundary("conditionContext")
    state = _new_state()
    try:
        clone = _snapshot_generic(raw, state, 0, "conditionContext", True, True, False)
    except _ValidatorError as error:
        _throw(error.code, "options")
    return clone


def _capture_options(raw: Any) -> dict[str, Any]:
    if raw is _UNDEFINED:
        # The exported functions default ``options`` to ``{}``.
        raw = {}
    if raw is None or not _is_object(raw) or isinstance(raw, list):
        _reject_boundary("options")
    entries = _record_entries(raw, "options")
    for key, _ in entries:
        if key != "conditionContext":
            _reject_boundary("options")
    exists, context = _own_field(entries, "conditionContext")
    if exists:
        return {"conditionContext": _snapshot_condition_context(context)}
    return {"conditionContext": {}}


def _descriptor_map_has_condition(raw: Any) -> bool:
    if not isinstance(raw, dict):
        return False
    try:
        for _, descriptor in _record_entries(raw, "outputDescriptors"):
            if not isinstance(descriptor, dict):
                return False
            exists, when = _own_field(_record_entries(descriptor, "outputDescriptors"), "when")
            if exists and when is not None:
                return True
    except Exception:  # noqa: BLE001
        return False
    return False


def _reject_nested_primitive_container(value: Any, path: Any) -> None:
    if isinstance(value, list):
        _array_entries(value, path)
    elif isinstance(value, dict):
        _record_entries(value, path)
    else:
        _reject_boundary(path)
    _throw("shape", path)


def _reject_primitive_mismatch(value: Any, path: Any, nested: bool) -> None:
    kind = _js_type(value)
    if kind == "function":
        _reject_boundary(path)
    if kind == "object":
        if nested:
            _reject_nested_primitive_container(value, path)
        _reject_boundary(path)
    _throw("type", path)


def _check_allowed_runtime(value: Any, descriptor: dict[str, Any], path: Any) -> None:
    allowed = descriptor.get("allowedValues")
    if allowed is None:
        return
    for item in allowed:
        if _same_value_zero(item, value):
            return
    _throw("allowedValue", path)


def _primitive_runtime(value: Any, descriptor: dict[str, Any], path: Any, nested: bool = False) -> Any:
    type_ = descriptor.get("type")
    if type_ in ("number", "quantity"):
        if not _js.is_number(value):
            _reject_primitive_mismatch(value, path, nested)
        if value != value:
            _throw("numericDomain", path)
        if descriptor.get("numericDomain") == "finite" and not math.isfinite(value):
            _throw("numericDomain", path)
        _check_allowed_runtime(value, descriptor, path)
        return value
    if type_ == "text":
        if not isinstance(value, str):
            _reject_primitive_mismatch(value, path, nested)
        if _len16(value) > MAX_STRING_LENGTH:
            _reject_limit(path)
        _check_allowed_runtime(value, descriptor, path)
        return value
    if type_ == "boolean":
        if not isinstance(value, bool):
            _reject_primitive_mismatch(value, path, nested)
        _check_allowed_runtime(value, descriptor, path)
        return value
    _reject_boundary(path)
    return None  # unreachable


def _required_envelope_field(entries: list[tuple[str, Any]], key: str, path: Any) -> Any:
    exists, value = _own_field(entries, key)
    if not exists:
        _reject_boundary(path)
    return value


def _validate_type_tag(entries: list[tuple[str, Any]], expected: Any, path: Any) -> None:
    exists, value = _own_field(entries, "type")
    if not exists:
        _reject_boundary(path)
    if not isinstance(value, str):
        _reject_boundary(_append_path(path, "type"))
    if not _strict_equals(value, expected):
        _throw("type", _append_path(path, "type"))


def _clone_envelope(
    entries: list[tuple[str, Any]],
    state: dict[str, Any],
    depth: int,
    path: Any,
    special: list[tuple[str, Any]] | None = None,
) -> dict[str, Any]:
    special = special or []
    clone = []
    for key, raw in entries:
        handled = False
        for special_key, special_value in special:
            if special_key == key:
                clone.append((key, special_value))
                handled = True
                break
        if not handled:
            trusted = key in RUNTIME_ENVELOPE_FIELDS
            clone.append(
                (
                    key,
                    _snapshot_generic(
                        raw, state, depth + 1, _append_path(path, key) if trusted else path,
                        False, True, trusted,
                    ),  # fmt: skip
                )
            )
    return _js_record(clone)


def _check_unit(kind: str, token: Any, expected_pressure_reference: Any, path: str, role: str) -> dict[str, Any]:
    if not isinstance(token, str):
        if token is None or _js_type(token) in ("function", "object"):
            _reject_boundary(path)
        _throw("quantity", path)
    if _len16(token) > MAX_STRING_LENGTH:
        _reject_limit(path)
    try:
        resolution = normalize_unit_token(kind, token)
    except Exception:  # noqa: BLE001 - JS catches every failure
        _throw("quantity", path)
    if resolution.get("semanticDenominator") is not None:
        _throw("quantity", path)
    if kind == "pressure":
        embedded = resolution.get("pressureReference")
        expected = expected_pressure_reference
        if embedded is not None and not _strict_equals(embedded, expected):
            _throw("quantity", path)
        if (
            embedded is None
            and expected is not None
            and role not in ("unit", "normalized", "inputDisplay")
        ):
            _throw("quantity", path)
    if role in ("unit", "normalized") and resolution.get("unit") != token:
        _throw("quantity", path)
    return resolution


def _validate_quantity_envelope(
    value: Any, descriptor: dict[str, Any], state: dict[str, Any], depth: int, path: Any,
    input_role: bool = False,
) -> dict[str, Any]:  # fmt: skip
    def visit() -> dict[str, Any]:
        entries = _record_entries(value, path)
        _validate_type_tag(entries, "quantity", path)
        kind = _required_envelope_field(entries, "kind", path)
        if not isinstance(kind, str):
            _reject_boundary(_append_path(path, "kind"))
        if not _strict_equals(kind, descriptor.get("kind")):
            _throw("quantity", _append_path(path, "kind"))
        unit = _required_envelope_field(entries, "unit", path)
        if not isinstance(unit, str):
            _reject_boundary(_append_path(path, "unit"))
        if not _strict_equals(unit, descriptor.get("unit")):
            _throw("quantity", _append_path(path, "unit"))
        expected_reference = descriptor.get("pressureReference")
        _check_unit(kind, unit, expected_reference, _append_path(path, "unit"), "unit")

        numeric = _required_envelope_field(entries, "value", path)
        numeric_value = _primitive_runtime(numeric, descriptor, _append_path(path, "value"))

        reference_path = _append_path(path, "pressureReference")
        reference_exists, reference = _own_field(entries, "pressureReference")
        if kind == "pressure":
            if not reference_exists:
                _throw("quantity", reference_path)
            if not _strict_equals(reference, expected_reference):
                _throw("quantity", reference_path)
        elif reference_exists and reference is not None:
            if _js_type(reference) in ("function", "object"):
                _reject_boundary(reference_path)
            _throw("quantity", reference_path)

        display_exists, display_unit = _own_field(entries, "displayUnit")
        if display_exists:
            _check_unit(
                kind, display_unit, expected_reference, _append_path(path, "displayUnit"),
                "inputDisplay" if input_role else "display",
            )  # fmt: skip
        profile_exists, profile = _own_field(entries, "displayProfileId")
        if profile_exists and profile is not None and not _is_safe_string(profile):
            if not isinstance(profile, str):
                _reject_boundary(_append_path(path, "displayProfileId"))
            _reject_limit(_append_path(path, "displayProfileId"))

        submitted_exists, submitted = _own_field(entries, "submittedUnitToken")
        normalized_exists, normalized = _own_field(entries, "normalizedInputUnit")
        if submitted_exists and submitted is not None:
            _check_unit(
                kind, submitted, expected_reference, _append_path(path, "submittedUnitToken"), "submitted"
            )
        if normalized_exists and normalized is not None:
            _check_unit(
                kind, normalized, expected_reference, _append_path(path, "normalizedInputUnit"), "normalized"
            )
        return _clone_envelope(entries, state, depth, path, [("value", numeric_value)])

    return _enter(value, state, depth, path, False, visit)


def _clone_record_entries(
    entries: list[tuple[str, Any]], state: dict[str, Any], depth: int, path: Any
) -> dict[str, Any]:
    return _js_record(
        [(key, _snapshot_generic(item, state, depth + 1, path, False, True, False)) for key, item in entries]
    )


def _shape_kind(shape: Any) -> Any:
    return None if shape is None else shape.get("kind")


def _validate_native_record(
    entries: list[tuple[str, Any]], descriptor: dict[str, Any], shape: dict[str, Any],
    state: dict[str, Any], depth: int, path: Any,
) -> dict[str, Any]:  # fmt: skip
    properties = shape["properties"]
    required = shape["required"]
    if len(entries) < shape["minProperties"] or len(entries) > shape["maxProperties"]:
        _throw("shape", path)
    property_entries = _record_entries(properties, "outputDescriptors")
    required_values = _array_entries(required, "outputDescriptors")
    for required_key in required_values:
        if not _own_field(entries, required_key)[0]:
            _throw("shape", path)
    clone = []
    has_unknown = False
    for key, item in entries:
        declared_exists, declared = _own_field(property_entries, key)
        if not declared_exists:
            if shape["additionalProperties"] == "reject":
                has_unknown = True
            else:
                clone.append((key, _snapshot_generic(item, state, depth + 1, path, False, True, False)))
            continue
        clone.append((key, _validate_native_node(item, declared, state, depth + 1, _append_path(path, key))))
    if has_unknown:
        _throw("shape", path)
    return _js_record(clone)


def _validate_native_array(
    value: Any, descriptor: dict[str, Any], shape: dict[str, Any],
    state: dict[str, Any], depth: int, path: Any,
) -> list[Any]:  # fmt: skip
    values = _array_entries(value, path)
    if len(values) < shape["minItems"] or len(values) > shape["maxItems"]:
        _throw("shape", path)
    item_descriptor = descriptor.get("items")
    return [
        _validate_native_node(item, item_descriptor, state, depth + 1, _append_index(path, index))
        for index, item in enumerate(values)
    ]


def _validate_native_object(
    value: Any, descriptor: dict[str, Any], state: dict[str, Any], depth: int, path: Any
) -> Any:
    shape = descriptor.get("shape")
    shape_kind = _shape_kind(shape)
    expects_array = shape_kind == "array"
    if not _is_object(value):
        _throw("shape", path)
    if _is_exotic(value):
        _reject_boundary(path)
    if isinstance(value, list) != expects_array:
        _throw("shape", path)

    def visit() -> Any:
        if expects_array:
            return _validate_native_array(value, descriptor, shape, state, depth, path)
        entries = _record_entries(value, path)
        if shape is None or shape_kind == "opaque":
            return _clone_record_entries(entries, state, depth, path)
        return _validate_native_record(entries, descriptor, shape, state, depth, path)

    return _enter(value, state, depth, path, expects_array, visit)


def _validate_tagged_object(
    value: Any, descriptor: dict[str, Any], state: dict[str, Any], depth: int, path: Any
) -> dict[str, Any]:
    def visit() -> dict[str, Any]:
        entries = _record_entries(value, path)
        _validate_type_tag(entries, "object", path)
        raw_value = _required_envelope_field(entries, "value", path)
        detached = _validate_native_object(raw_value, descriptor, state, depth + 1, _append_path(path, "value"))
        return _clone_envelope(entries, state, depth, path, [("value", detached)])

    return _enter(value, state, depth, path, False, visit)


def _validate_aggregate_array(
    raw: Any, descriptor: dict[str, Any], state: dict[str, Any], depth: int, path: Any,
    node: Callable[..., Any],
) -> list[Any]:  # fmt: skip
    def visit() -> list[Any]:
        values = _array_entries(raw, path)
        item_descriptor = descriptor.get("items")
        clone = []
        for index, item in enumerate(values):
            item_path = _append_index(path, index)
            try:
                clone.append(node(item, item_descriptor, state, depth + 1, item_path))
            except _ValidatorError as error:
                if error.code not in ("boundary", "limit"):
                    _throw("item", item_path)
                raise
        return clone

    return _enter(raw, state, depth, path, True, visit)


def _validate_aggregate_envelope(
    value: Any, descriptor: dict[str, Any], state: dict[str, Any], depth: int, path: Any
) -> dict[str, Any]:
    def visit() -> dict[str, Any]:
        entries = _record_entries(value, path)
        type_ = descriptor.get("type")
        _validate_type_tag(entries, type_, path)
        field = "candidates" if type_ == "candidateSet" else "items"
        field_path = _append_path(path, field)
        exists, aggregate = _own_field(entries, field)
        if not exists:
            _reject_boundary(field_path)
        if descriptor.get("items") is None:
            _throw("aggregate", field_path)
        if not isinstance(aggregate, list):
            if _js_type(aggregate) in ("function", "object"):
                _reject_boundary(field_path)
            _throw("aggregate", field_path)
        detached = _validate_aggregate_array(
            aggregate, descriptor, state, depth + 1, field_path, _validate_native_node
        )
        special = [(field, detached)]
        if type_ == "candidateSet":
            selected_path = _append_path(path, "selectedId")
            selected_exists, selected = _own_field(entries, "selectedId")
            if not selected_exists:
                _throw("aggregate", selected_path)
            if selected is not None and not isinstance(selected, str):
                if _js_type(selected) in ("function", "object"):
                    _reject_boundary(selected_path)
                _throw("aggregate", selected_path)
            if isinstance(selected, str) and _len16(selected) > MAX_STRING_LENGTH:
                _reject_limit(selected_path)
            special.append(("selectedId", selected))
        return _clone_envelope(entries, state, depth, path, special)

    return _enter(value, state, depth, path, False, visit)


def _validate_native_node(
    value: Any, descriptor: dict[str, Any], state: dict[str, Any], depth: int, path: Any
) -> Any:
    type_ = descriptor.get("type")
    if type_ in _SCALAR_TYPES:
        return _primitive_runtime(value, descriptor, path, True)
    if type_ == "quantity":
        return _validate_quantity_envelope(value, descriptor, state, depth, path)
    if type_ == "object":
        return _validate_native_object(value, descriptor, state, depth, path)
    if type_ in _AGGREGATE_TYPES:
        return _validate_aggregate_envelope(value, descriptor, state, depth, path)
    _reject_boundary(path)
    return None  # unreachable


def _validate_top_value(
    value: Any, descriptor: dict[str, Any], state: dict[str, Any], depth: int, path: Any
) -> Any:
    if value is None:
        _throw("nullability", path)
    type_ = descriptor.get("type")
    if type_ in _SCALAR_TYPES:

        def visit() -> dict[str, Any]:
            entries = _record_entries(value, path)
            _validate_type_tag(entries, type_, path)
            raw = _required_envelope_field(entries, "value", path)
            scalar = _primitive_runtime(raw, descriptor, _append_path(path, "value"))
            return _clone_envelope(entries, state, depth, path, [("value", scalar)])

        return _enter(value, state, depth, path, False, visit)
    if type_ == "quantity":
        return _validate_quantity_envelope(value, descriptor, state, depth, path)
    if type_ == "object":
        return _validate_tagged_object(value, descriptor, state, depth, path)
    if type_ in _AGGREGATE_TYPES:
        return _validate_aggregate_envelope(value, descriptor, state, depth, path)
    _reject_boundary(path)
    return None  # unreachable


# --- runtime inputs ------------------------------------------------------------------------


def _validate_input_scalar(
    value: Any, descriptor: dict[str, Any], state: dict[str, Any], depth: int, path: Any
) -> Any:
    if not _is_object(value):
        return _primitive_runtime(value, descriptor, path)
    if _is_exotic(value):
        _reject_boundary(path)
    if isinstance(value, list):
        _throw("type", path)

    def visit() -> dict[str, Any]:
        entries = _record_entries(value, path)
        type_exists, type_value = _own_field(entries, "type")
        value_exists, inner = _own_field(entries, "value")
        if not type_exists or not value_exists or not _strict_equals(type_value, descriptor.get("type")):
            _throw("type", path)
        scalar = _primitive_runtime(inner, descriptor, path)
        return _clone_envelope(entries, state, depth, path, [("value", scalar)])

    return _enter(value, state, depth, path, False, visit)


def _validate_input_quantity(
    value: Any, descriptor: dict[str, Any], state: dict[str, Any], depth: int, path: Any
) -> dict[str, Any]:
    if not _is_object(value) or isinstance(value, list):
        _throw("type", path)
    if _is_exotic(value):
        _reject_boundary(path)
    try:
        return _validate_quantity_envelope(value, descriptor, state, depth, path, True)
    except _ValidatorError as error:
        if error.code in ("numericDomain", "allowedValue"):
            _throw(error.code, path)
        if error.code in ("type", "quantity"):
            _throw("quantity", path)
        raise


def _validate_input_native_record(
    entries: list[tuple[str, Any]], shape: dict[str, Any], state: dict[str, Any], depth: int, path: Any
) -> dict[str, Any]:
    if len(entries) < shape["minProperties"] or len(entries) > shape["maxProperties"]:
        _throw("shape", path)
    property_entries = _record_entries(shape["properties"], "inputDescriptors")
    required_values = _array_entries(shape["required"], "inputDescriptors")
    for required_key in required_values:
        if not _own_field(entries, required_key)[0]:
            _throw("shape", path)
    clone = []
    has_unknown = False
    for key, item in entries:
        declared_exists, declared = _own_field(property_entries, key)
        if not declared_exists:
            if shape["additionalProperties"] == "reject":
                has_unknown = True
            else:
                clone.append((key, _snapshot_generic(item, state, depth + 1, path, False, True, False)))
            continue
        try:
            clone.append((key, _validate_input_node(item, declared, state, depth + 1, _append_path(path, key))))
        except _ValidatorError as error:
            if error.code not in ("boundary", "limit"):
                _throw("shape", path)
            raise
    if has_unknown:
        _throw("shape", path)
    return _js_record(clone)


def _validate_input_native_array(
    value: Any, descriptor: dict[str, Any], shape: dict[str, Any],
    state: dict[str, Any], depth: int, path: Any,
) -> list[Any]:  # fmt: skip
    values = _array_entries(value, path)
    if len(values) < shape["minItems"] or len(values) > shape["maxItems"]:
        _throw("shape", path)
    item_descriptor = descriptor.get("items")
    return [
        _validate_input_node(item, item_descriptor, state, depth + 1, _append_index(path, index))
        for index, item in enumerate(values)
    ]


def _validate_input_native_object(
    value: Any, descriptor: dict[str, Any], state: dict[str, Any], depth: int, path: Any
) -> Any:
    shape = descriptor.get("shape")
    shape_kind = _shape_kind(shape)
    expects_array = shape_kind == "array"
    if not _is_object(value):
        _throw("shape", path)
    if _is_exotic(value):
        _reject_boundary(path)
    if isinstance(value, list) != expects_array:
        _throw("shape", path)

    def visit() -> Any:
        if expects_array:
            return _validate_input_native_array(value, descriptor, shape, state, depth, path)
        entries = _record_entries(value, path)
        if shape is None or shape_kind == "opaque":
            return _clone_record_entries(entries, state, depth, path)
        return _validate_input_native_record(entries, shape, state, depth, path)

    return _enter(value, state, depth, path, expects_array, visit)


def _validate_input_object(
    value: Any, descriptor: dict[str, Any], state: dict[str, Any], depth: int, path: Any
) -> Any:
    if not _is_object(value):
        _throw("shape", path)
    if _is_exotic(value):
        _reject_boundary(path)
    if not isinstance(value, list):
        entries = _record_entries(value, path)
        type_exists, type_value = _own_field(entries, "type")
        value_exists, inner = _own_field(entries, "value")
        if type_exists and _strict_equals(type_value, "object") and value_exists:

            def visit() -> dict[str, Any]:
                detached = _validate_input_native_object(inner, descriptor, state, depth + 1, path)
                return _clone_envelope(entries, state, depth, path, [("value", detached)])

            return _enter(value, state, depth, path, False, visit)
    return _validate_input_native_object(value, descriptor, state, depth, path)


def _validate_input_aggregate(
    value: Any, descriptor: dict[str, Any], state: dict[str, Any], depth: int, path: Any
) -> dict[str, Any]:
    if not _is_object(value) or isinstance(value, list):
        _throw("aggregate", path)
    if _is_exotic(value):
        _reject_boundary(path)

    def visit() -> dict[str, Any]:
        entries = _record_entries(value, path)
        type_ = descriptor.get("type")
        type_exists, type_value = _own_field(entries, "type")
        if not type_exists or not _strict_equals(type_value, type_):
            _throw("aggregate", path)
        field = "candidates" if type_ == "candidateSet" else "items"
        exists, aggregate = _own_field(entries, field)
        if not exists or descriptor.get("items") is None or not isinstance(aggregate, list):
            _throw("aggregate", path)
        detached = _validate_aggregate_array(
            aggregate, descriptor, state, depth + 1, _append_path(path, field), _validate_input_node
        )
        special = [(field, detached)]
        if type_ == "candidateSet":
            selected_exists, selected = _own_field(entries, "selectedId")
            if not selected_exists or (selected is not None and not isinstance(selected, str)):
                _throw("aggregate", path)
            if isinstance(selected, str) and _len16(selected) > MAX_STRING_LENGTH:
                _reject_limit(path)
            special.append(("selectedId", selected))
        return _clone_envelope(entries, state, depth, path, special)

    return _enter(value, state, depth, path, False, visit)


def _validate_input_node(
    value: Any, descriptor: dict[str, Any], state: dict[str, Any], depth: int, path: Any
) -> Any:
    if value is None:
        if _js.truthy(descriptor.get("nullable")):
            return None
        _throw("nullability", path)
    type_ = descriptor.get("type")
    if type_ in _SCALAR_TYPES:
        return _validate_input_scalar(value, descriptor, state, depth, path)
    if type_ == "quantity":
        return _validate_input_quantity(value, descriptor, state, depth, path)
    if type_ == "object":
        return _validate_input_object(value, descriptor, state, depth, path)
    if type_ in _AGGREGATE_TYPES:
        return _validate_input_aggregate(value, descriptor, state, depth, path)
    _reject_boundary(path)
    return None  # unreachable


# --- results -------------------------------------------------------------------------------


def _condition_result(condition: Any, context: Any) -> str:
    if condition is None:
        return "true"
    try:
        result = evaluate_condition(condition, context)
        if not isinstance(result, dict) or "outcome" not in result:
            return "unresolved"
        outcome = result["outcome"]
        if not isinstance(outcome, str) or outcome not in ("true", "false", "unresolved"):
            return "unresolved"
        return outcome
    except Exception:  # noqa: BLE001 - JS treats any failure as unresolved
        return "unresolved"


def _make_diagnostic(code: Any, path: Any, messages: dict[str, str], codes: dict[str, str]) -> dict[str, Any]:
    normalized = code if isinstance(code, str) and code in messages else "boundary"
    return {
        "code": codes[normalized],
        "severity": "error",
        "message": messages[normalized][:MAX_DIAGNOSTIC_LENGTH],
        "path": _bound_path(path),
    }


def _add_diagnostic(state: dict[str, Any], code: Any, path: Any) -> None:
    state["diagnostics"].append(_make_diagnostic(code, path, DIAGNOSTIC_MESSAGES, DIAGNOSTIC_CODES))


def _add_input_diagnostic(state: dict[str, Any], code: Any, path: Any) -> None:
    state["diagnostics"].append(
        _make_diagnostic(code, path, INPUT_DIAGNOSTIC_MESSAGES, INPUT_DIAGNOSTIC_CODES)
    )


def _error_code(error: BaseException, messages: dict[str, str]) -> str:
    if not isinstance(error, _ValidatorError):
        return "boundary"
    return error.code if error.code in messages else "boundary"


def _error_path(error: BaseException, fallback: Any) -> Any:
    return error.path if isinstance(error, _ValidatorError) else fallback


def _unknown_input_path(key: str) -> str:
    rendered = _rendered_key(key)
    return _append_path("inputs", rendered[:16])


def _finalize(value: Any, state: dict[str, Any]) -> dict[str, Any]:
    ordered = sorted(
        state["diagnostics"],
        key=lambda item: (_u16(item["path"]), _u16(item["code"]), _u16(item["message"])),
    )
    unique: list[dict[str, Any]] = []
    for diagnostic in ordered:
        duplicate = any(
            prior["code"] == diagnostic["code"]
            and prior["message"] == diagnostic["message"]
            and prior["path"] == diagnostic["path"]
            for prior in unique
        )
        if not duplicate:
            unique.append(diagnostic)
    diagnostics = unique[:MAX_DIAGNOSTICS]
    return {"value": value if len(diagnostics) == 0 else None, "diagnostics": diagnostics}


def validate_runtime_input_map(inputs: Any, input_descriptors: Any, options: Any = _UNDEFINED) -> dict[str, Any]:
    state: dict[str, Any] = {"diagnostics": []}
    try:
        safe_options = _capture_options(options)
    except Exception as error:  # noqa: BLE001
        _add_input_diagnostic(state, _error_code(error, INPUT_DIAGNOSTIC_MESSAGES), _error_path(error, "options"))
        return _finalize(None, state)

    try:
        descriptor_entries = _capture_input_descriptor_map(input_descriptors)
    except Exception as error:  # noqa: BLE001
        _add_input_diagnostic(
            state, _error_code(error, INPUT_DIAGNOSTIC_MESSAGES), _error_path(error, "inputDescriptors")
        )
        return _finalize(None, state)

    runtime_state = _new_state()
    try:
        input_entries = _enter(
            inputs, runtime_state, 0, "inputs", False, lambda: _record_entries(inputs, "inputs")
        )
    except Exception as error:  # noqa: BLE001
        _add_input_diagnostic(state, _error_code(error, INPUT_DIAGNOSTIC_MESSAGES), _error_path(error, "inputs"))
        return _finalize(None, state)

    context = safe_options["conditionContext"]
    value_map = []
    for input_key, input_value in input_entries:
        exists, descriptor = _own_field(descriptor_entries, input_key)
        if not exists:
            _add_input_diagnostic(state, "unknownInput", _unknown_input_path(input_key))
            continue
        path = _append_path("inputs", input_key)
        outcome = _condition_result(descriptor.get("when"), context)
        if outcome == "unresolved":
            _add_input_diagnostic(state, "conditionUnresolved", path)
            continue
        if outcome == "false":
            _add_input_diagnostic(state, "conditionalPresent", path)
            continue
        try:
            value_map.append((input_key, _validate_input_node(input_value, descriptor, runtime_state, 1, path)))
        except Exception as error:  # noqa: BLE001
            _add_input_diagnostic(state, _error_code(error, INPUT_DIAGNOSTIC_MESSAGES), _error_path(error, path))

    return _finalize(_js_record(value_map), state)


def validate_runtime_output_map(outputs: Any, output_descriptors: Any, options: Any = _UNDEFINED) -> dict[str, Any]:
    state: dict[str, Any] = {"diagnostics": []}
    try:
        safe_options = _capture_options(options)
    except Exception as error:  # noqa: BLE001
        path = _error_path(error, "options")
        if path == "conditionContext" and not _descriptor_map_has_condition(output_descriptors):
            path = "options"
        _add_diagnostic(state, _error_code(error, DIAGNOSTIC_MESSAGES), path)
        return _finalize(None, state)

    try:
        descriptor_entries = _capture_output_descriptor_map(output_descriptors)
    except Exception as error:  # noqa: BLE001
        _add_diagnostic(state, _error_code(error, DIAGNOSTIC_MESSAGES), _error_path(error, "outputDescriptors"))
        return _finalize(None, state)

    runtime_state = _new_state()
    try:
        output_entries = _enter(
            outputs, runtime_state, 0, "outputs", False, lambda: _record_entries(outputs, "outputs")
        )
    except Exception as error:  # noqa: BLE001
        _add_diagnostic(state, _error_code(error, DIAGNOSTIC_MESSAGES), _error_path(error, "outputs"))
        return _finalize(None, state)

    context = safe_options["conditionContext"]
    value_map = []
    has_unknown_output = False
    for output_key, output_value in output_entries:
        exists, descriptor = _own_field(descriptor_entries, output_key)
        if not exists:
            _add_diagnostic(state, "unknownOutput", "outputs")
            has_unknown_output = True
            continue
        path = _append_path("outputs", output_key)
        outcome = _condition_result(descriptor.get("when"), context)
        if outcome == "unresolved":
            _add_diagnostic(state, "conditionUnresolved", _append_path(path, "when"))
            continue
        if outcome == "false":
            _add_diagnostic(state, "conditionalPresent", _append_path(path, "when"))
            continue
        try:
            value_map.append((output_key, _validate_top_value(output_value, descriptor, runtime_state, 1, path)))
        except Exception as error:  # noqa: BLE001
            _add_diagnostic(state, _error_code(error, DIAGNOSTIC_MESSAGES), _error_path(error, path))

    if not has_unknown_output:
        for output_key, descriptor in descriptor_entries:
            if _own_field(output_entries, output_key)[0]:
                continue
            outcome = _condition_result(descriptor.get("when"), context)
            path = _append_path("outputs", output_key)
            if outcome == "unresolved":
                _add_diagnostic(state, "conditionUnresolved", _append_path(path, "when"))
            elif outcome == "true" and descriptor.get("required") is True:
                _add_diagnostic(state, "missingRequired", path)

    return _finalize(_js_record(value_map), state)
