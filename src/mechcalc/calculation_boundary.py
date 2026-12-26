"""Deterministic formula/graph boundary (port of ``engine/calculation-boundary.mjs``).

No provider, database, HTTP, or evidence registry access.
"""

from __future__ import annotations

import copy
import hashlib
import math
import re
import unicodedata
from typing import Any

from . import _js
from .kernel.index import (
    ENGINE_NAME,
    ENGINE_VERSION,
    FORMULA_PACK_VERSION,
    get_formula,
    get_formula_verification,
    quantity,
)
from .validation import graph_input_schema, stored_calculation_graph_schema

__all__ = [
    "build_formula_inputs",
    "compare_graph_keys",
    "describe_calculation_controls",
    "describe_graph_controls",
    "domain_search_terms",
    "evaluate_calculation_graph",
    "evaluate_calculation_snapshot",
    "formula_search_score",
    "formula_summary",
    "graph_output_input",
    "prepare_calculation_graph",
    "query_search_terms",
    "scalar_calculation_value",
    "search_formula_summary",
    "stable_json",
    "stored_calculation_graph_schema",
]

# Marks a JavaScript ``undefined`` argument where the JS distinguishes it from ``null``.
UNDEFINED: Any = object()

# Names every plain JavaScript object inherits from Object.prototype.
_PROTOTYPE_PROPERTIES = frozenset(
    (
        "__proto__",
        "constructor",
        "hasOwnProperty",
        "isPrototypeOf",
        "propertyIsEnumerable",
        "toLocaleString",
        "toString",
        "valueOf",
        "__defineGetter__",
        "__defineSetter__",
        "__lookupGetter__",
        "__lookupSetter__",
    )
)
_INHERITED: Any = object()

_JS_WHITESPACE = "\t\n\v\f\r                  　﻿"


def _error_result(code: str, message: str, retryable: bool = False) -> dict[str, Any]:
    return {"status": "error", "code": code, "message": message, "retryable": retryable}


def utf16_len(text: str) -> int:
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def _utf16_slice(text: str, end: int) -> str:
    units = text.encode("utf-16-le", "surrogatepass")
    if len(units) <= end * 2:
        return text
    return units[: end * 2].decode("utf-16-le", "surrogatepass")


def js_trim(text: str) -> str:
    return text.strip(_JS_WHITESPACE)


def get(value: Any, key: str) -> Any:
    """``value?.[key]`` / ``value.key`` on a JSON value: non-objects have no own properties."""
    return value.get(key) if isinstance(value, dict) else None


def has(value: Any, key: str) -> bool:
    """``key in value``: throws for primitives like JavaScript does."""
    if isinstance(value, dict):
        return key in value
    if isinstance(value, list):
        return False
    raise _js.JsTypeError(f"Cannot use 'in' operator to search for '{key}' in {_js.to_str(value)}")


def entries(value: Any) -> list[tuple[str, Any]]:
    """``Object.entries(value)`` for JSON values."""
    if isinstance(value, dict):
        return [(key, value[key]) for key in _js.object_keys(value)]
    if isinstance(value, list):
        return [(str(index), item) for index, item in enumerate(value)]
    if isinstance(value, str):
        return [(str(index), character) for index, character in enumerate(value)]
    if value is None:
        raise _js.JsTypeError("Cannot convert undefined or null to object")
    return []


def strict_equal(left: Any, right: Any) -> bool:
    """``left === right`` for JSON values (objects compare by identity)."""
    if left is right:
        return True
    if isinstance(left, bool) or isinstance(right, bool):
        return False
    if _js.is_number(left) and _js.is_number(right):
        return left == right
    if isinstance(left, str) and isinstance(right, str):
        return left == right
    return False


def compare_graph_keys(a: str, b: str) -> int:
    left = [ord(character) for character in a]
    right = [ord(character) for character in b]
    for index in range(min(len(left), len(right))):
        if left[index] != right[index]:
            return left[index] - right[index]
    return len(left) - len(right)


def sorted_graph_keys(keys: Any) -> list[str]:
    # Python compares str by code point with the shorter prefix first: compare_graph_keys order.
    return sorted(keys)


def stable_json(value: Any, *_ignored: Any) -> str:
    """Sorted-key canonical JSON; extra arguments (``array.map(stableJson)``) are ignored."""
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(stable_json(item) for item in value) + "]"
    if isinstance(value, dict):
        return (
            "{"
            + ",".join(
                f"{_js.json_quote(key)}:{stable_json(value[key])}"
                for key in sorted_graph_keys(value)
            )
            + "}"
        )
    if value is None or callable(value):
        # JSON.stringify(undefined) and JSON.stringify(function) are undefined -> "null".
        return "null"
    return _js.json_stringify(value) or "null"


def _sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()


_CAMEL_BOUNDARY = re.compile(r"([a-z0-9])([A-Z])")


def normalized_search_text(value: str) -> str:
    if not isinstance(value, str):
        raise _js.JsTypeError("value.replace is not a function")
    text = _CAMEL_BOUNDARY.sub(r"\1 \2", value).lower()
    # /[^\p{L}\p{N}]+/gu -> " "
    parts: list[str] = []
    in_gap = False
    for character in text:
        if character.isalpha() or _is_number_character(character):
            parts.append(character)
            in_gap = False
        elif not in_gap:
            parts.append(" ")
            in_gap = True
    return "".join(parts).strip(" ")


def _is_number_character(character: str) -> bool:
    return unicodedata.category(character)[0] == "N"


SEARCH_STOPWORDS = frozenset(
    (
        "a", "an", "and", "about", "calculate", "calculation", "compute", "does", "for",
        "formula", "from", "how", "in", "is", "law", "me", "of", "please", "second", "show",
        "the", "to", "use", "using", "value", "what", "which", "with", "계산", "계산해",
        "공식", "구하기", "구하는", "알려줘",
    )
)  # fmt: skip

SEARCH_SYNONYMS = {
    "acceleration": ["acceleration", "accel", "가속도", "가속", "m/s²"],
    "bearing": ["bearing", "베어링", "리니어 가이드"],
    "ballscrew": ["ballscrew", "볼스크류", "볼 스크류"],
    "force": ["force", "forces", "힘", "하중"],
    "friction": ["friction", "frictional", "마찰", "마찰력"],
    "gripper": ["gripper", "grip", "gripping", "그리퍼", "그리핑", "집게", "파지"],
    "jaw": ["jaw", "finger", "fingers", "손가락", "조"],
    "mass": ["mass", "질량"],
    "mechanics": ["mechanics", "역학", "공통 역학", "기계역학"],
    "pneumatic": ["pneumatic", "공압", "진공"],
    "servo": ["servo", "서보", "모터"],
    "torque": ["torque", "토크"],
}

DOMAIN_ALIASES = {
    "mechanics": ["mechanics", "역학", "공통 역학", "기계역학"],
    "gripper": ["gripper", "grip", "gripper mechanics", "그리퍼", "그리퍼 역학", "파지"],
    "bearing": ["bearing", "베어링", "리니어 가이드"],
    "ballscrew": ["ballscrew", "볼스크류", "볼 스크류"],
    "pneumatic": ["pneumatic", "공압", "진공"],
    "servo": ["servo", "서보", "모터"],
}

_S = f"[{_JS_WHITESPACE}]"
_F_EQUALS_MA = re.compile(rf"(?<![A-Za-z0-9_])[fF]{_S}*={_S}*[mM]{_S}*[aA](?![A-Za-z0-9_])")


def _split_words(normalized: str) -> list[str]:
    # A normalized text contains only single spaces between words and none at the ends.
    return normalized.split(" ")


def query_search_terms(query: str) -> list[str]:
    normalized = normalized_search_text(query)
    terms: dict[str, None] = {}
    for term in _split_words(normalized):
        if utf16_len(term) > 1 and term not in SEARCH_STOPWORDS:
            terms[term] = None
    for canonical, aliases in SEARCH_SYNONYMS.items():
        normalized_aliases = [
            word for alias in aliases for word in _split_words(normalized_search_text(alias))
        ]
        if any(alias in terms for alias in [canonical, *normalized_aliases]):
            for alias in normalized_aliases:
                terms[alias] = None
    if _F_EQUALS_MA.search(query) or "ma" in terms:
        for term in ("mass", "질량", "acceleration", "가속도", "inertial", "force", "힘"):
            terms[term] = None
    return list(terms)


def domain_search_terms(domain: str) -> list[str]:
    normalized = normalized_search_text(domain)
    aliases = next(
        (
            values
            for key, values in DOMAIN_ALIASES.items()
            if key == normalized
            or any(normalized_search_text(value) == normalized for value in values)
        ),
        None,
    )
    terms: dict[str, None] = {}
    for alias in aliases if aliases is not None else [domain]:
        for word in _split_words(normalized_search_text(alias)):
            if word:
                terms[word] = None
    return list(terms)


def _defined(target: dict[str, Any], key: str, source: Any, source_key: str) -> None:
    """Copy ``source[source_key]`` unless JavaScript would leave the property undefined."""
    if isinstance(source, dict) and source_key in source:
        target[key] = source[source_key]


def _or(value: Any, key: str, fallback: Any) -> Any:
    """``value.key ?? fallback``."""
    item = get(value, key)
    return fallback if item is None else item


def search_formula_summary(formula: dict[str, Any], relevance: Any) -> dict[str, Any]:
    full = formula_summary(formula)

    def fields(record: dict[str, Any]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for name, descriptor in entries(record):
            field: dict[str, Any] = {}
            _defined(field, "type", descriptor, "type")
            field["kind"] = _or(descriptor, "kind", None)
            field["unit"] = _or(descriptor, "unit", None)
            field["required"] = get(descriptor, "required") is not False
            field["when"] = _or(descriptor, "when", None)
            result[name] = field
        return result

    verification: dict[str, Any] = {}
    _defined(verification, "status", full["verification"], "status")
    _defined(verification, "level", full["verification"], "level")
    return {
        "formulaId": full["formulaId"],
        "title": full["title"],
        "domain": full["domain"],
        "summary": full["summary"],
        "inputs": fields(_or(formula, "inputs", {})),
        "outputs": fields(_or(formula, "outputs", {})),
        "contractStatus": full["contractStatus"],
        "verification": verification,
        "matchScore": relevance,
    }


def _descriptor_text(record: dict[str, Any]) -> str:
    words = []
    for name, descriptor in entries(record):
        items = [name, get(descriptor, "kind"), get(descriptor, "unit"), get(descriptor, "type")]
        words.append(" ".join(_js.to_str(item) for item in items if _js.truthy(item)))
    return " ".join(words)


def formula_search_score(
    formula: dict[str, Any], query_terms: list[str], domain_terms: list[str]
) -> int:
    parts = {
        "id": normalized_search_text(_or(formula, "id", "")),
        "title": normalized_search_text(_or(formula, "title", "")),
        "domain": normalized_search_text(_or(formula, "domain", "")),
        "summary": normalized_search_text(_or(formula, "summary", "")),
        "latex": normalized_search_text(_or(formula, "latex", "")),
        "inputs": normalized_search_text(_descriptor_text(_or(formula, "inputs", {}))),
        "outputs": normalized_search_text(_descriptor_text(_or(formula, "outputs", {}))),
    }
    words = {name: _split_words(text) for name, text in parts.items()}

    def matches(part: str, term: str) -> bool:
        long_term = utf16_len(term) >= 4
        return any(word == term or (long_term and word.startswith(term)) for word in words[part])

    all_terms = dict.fromkeys([*query_terms, *domain_terms])
    score = 0
    for term in all_terms:
        if matches("id", term):
            score += 7
        if matches("title", term):
            score += 6
        if matches("domain", term):
            score += 5
        if matches("inputs", term):
            score += 4
        if matches("outputs", term):
            score += 4
        if matches("summary", term):
            score += 2
        if matches("latex", term):
            score += 1
    id_prefix = words["id"][0]
    if domain_terms and any(
        id_prefix == term or id_prefix.startswith(term) for term in domain_terms
    ):
        score += 8
    return score


def formula_summary(formula: dict[str, Any]) -> dict[str, Any]:
    verification = get_formula_verification(formula["id"])
    verification_summary: dict[str, Any] = {}
    _defined(verification_summary, "status", verification, "status")
    _defined(verification_summary, "level", verification, "level")
    _defined(verification_summary, "method", verification, "method")
    verification_summary["sourceLocators"] = _or(verification, "sourceLocators", [])
    verification_summary["goldenTests"] = _or(verification, "goldenTests", [])
    return {
        "formulaId": formula["id"],
        "title": _or(formula, "title", formula["id"]),
        "domain": _or(formula, "domain", None),
        "summary": _or(formula, "summary", None),
        "latex": _or(formula, "latex", None),
        "inputs": _or(formula, "inputs", {}),
        "outputs": _or(formula, "outputs", {}),
        "assumptions": _or(formula, "assumptions", []),
        "applicability": _or(verification, "applicability", []),
        "limitations": _or(verification, "limitations", []),
        "verification": verification_summary,
        "contractStatus": _or(get(formula, "contract"), "status", "incomplete"),
        "formulaSourceIds": _or(formula, "sourceIds", []),
        "engine": {
            "name": ENGINE_NAME,
            "version": ENGINE_VERSION,
            "formulaPackVersion": FORMULA_PACK_VERSION,
        },
    }


def _default_input(descriptor: dict[str, Any]) -> Any:
    value = get(descriptor, "default")
    if _js.truthy(value) and get(value, "kind") == "literal":
        return value["value"] if "value" in value else UNDEFINED
    return UNDEFINED


def _as_plain_record(value: Any) -> dict[str, Any] | None:
    return value if isinstance(value, dict) else None


_INPUT_TYPES = ("quantity", "number", "text", "boolean", "object", "validationList")


def _validate_scalar_input(
    name: str, descriptor: dict[str, Any], value: Any, unit: Any
) -> str | None:
    kind = get(descriptor, "type")
    if kind == "quantity":
        if not _js.is_finite(value):
            return f"{name} requires a finite numeric value."
        if not isinstance(unit, str) or utf16_len(js_trim(unit)) == 0 or utf16_len(unit) > 64:
            return f"{name} requires an explicit unit."
        return None
    if kind == "number" and not _js.is_finite(value):
        return f"{name} must be finite."
    if kind == "text" and (not isinstance(value, str) or utf16_len(value) > 4096):
        return f"{name} must be text."
    if kind == "boolean" and not isinstance(value, bool):
        return f"{name} must be boolean."
    if kind == "object" and _as_plain_record(value) is None:
        return f"{name} must be an object."
    if kind == "validationList" and not isinstance(value, list):
        return f"{name} must be a list."
    if not (isinstance(kind, str) and kind in _INPUT_TYPES):
        return f"{name} uses an unsupported input type."
    return None


def _blank(entry: Any, key: str, expression: str) -> bool:
    """``!entry[key]?.trim()``: a non-string value without ``trim`` throws like JavaScript."""
    value = get(entry, key)
    if value is None:
        return True
    if not isinstance(value, str):
        raise _js.JsTypeError(f"{expression} is not a function")
    return js_trim(value) == ""


def build_formula_inputs(formula: dict[str, Any], submitted: Any) -> dict[str, Any]:
    descriptors = _or(formula, "inputs", {})
    unknown = [name for name, _ in entries(submitted) if name not in descriptors]
    if unknown:
        return {"error": f"Unknown input field(s): {', '.join(unknown)}.", "code": "invalid_input"}

    missing: list[dict[str, Any]] = []
    values: dict[str, Any] = {}
    provenance: dict[str, Any] = {}

    for name, descriptor in entries(descriptors):
        entry = submitted.get(name) if isinstance(submitted, dict) else None
        if not _js.truthy(entry):
            fallback = _default_input(descriptor)
            if fallback is not UNDEFINED:
                error = _validate_scalar_input(name, descriptor, fallback, get(descriptor, "unit"))
                if error:
                    return {
                        "error": error,
                        "code": "invalid_units"
                        if get(descriptor, "type") == "quantity"
                        else "invalid_input",
                    }
                values[name] = (
                    quantity(descriptor.get("kind"), fallback, descriptor.get("unit"))
                    if descriptor.get("type") == "quantity"
                    else fallback
                )
                provenance[name] = {
                    "source": "formula_default",
                    "value": fallback,
                    "unit": _or(descriptor, "unit", None),
                }
            elif get(descriptor, "required") is not False:
                missing.append({"name": name, "when": _or(descriptor, "when", None)})
            continue
        source = get(entry, "source")
        if source == "explicit_assumption" and _blank(
            entry, "assumption", "entry.assumption?.trim"
        ):
            return {
                "error": f"{name} needs an explicit assumption description.",
                "code": "invalid_input",
            }
        if (
            isinstance(source, str)
            and source in ("catalog_spec", "derived_result")
            and _blank(entry, "sourceId", "entry.sourceId?.trim")
        ):
            return {"error": f"{name} needs sourceId for {source}.", "code": "invalid_input"}
        error = _validate_scalar_input(name, descriptor, get(entry, "value"), get(entry, "unit"))
        if error:
            return {
                "error": error,
                "code": "invalid_units"
                if get(descriptor, "type") == "quantity" and "unit" in error
                else "invalid_input",
            }
        if descriptor.get("type") == "quantity":
            try:
                values[name] = quantity(descriptor.get("kind"), entry["value"], entry["unit"])
            except Exception:  # noqa: BLE001 - any unit failure is reported as invalid units
                return {"error": f"Invalid unit for {name}.", "code": "invalid_units"}
        else:
            values[name] = entry["value"]
        record: dict[str, Any] = {}
        _defined(record, "source", entry, "source")
        record["sourceId"] = _or(entry, "sourceId", None)
        record["assumption"] = _or(entry, "assumption", None)
        record["value"] = entry["value"]
        record["unit"] = _or(entry, "unit", None)
        provenance[name] = record
    return {"missing": missing} if missing else {"values": values, "provenance": provenance}


def _lookup(inputs: Any, key: str) -> Any:
    """``inputs[key]``: reading a property of undefined/null throws."""
    if isinstance(inputs, dict):
        return inputs.get(key)
    if inputs is None:
        raise _js.JsTypeError(f"Cannot read properties of undefined (reading '{key}')")
    return None


def describe_calculation_controls(formula: dict[str, Any], inputs: Any) -> list[dict[str, Any]]:
    controls: list[dict[str, Any]] = []
    for key, descriptor in entries(_or(formula, "inputs", {})):
        entry = _lookup(inputs, key)
        if (
            get(descriptor, "type") not in ("quantity", "number")
            or not _js.truthy(entry)
            or not _js.is_finite(get(entry, "value"))
        ):
            continue
        label = get(descriptor, "label")
        if label is None:
            label = get(descriptor, "title")
        if label is None:
            label = key
        unit = entry.get("unit")
        controls.append(
            {
                "key": key,
                "label": _utf16_slice(_js.to_str(label), 200),
                "unit": unit if isinstance(unit, str) else None,
                "value": entry["value"],
            }
        )
    return controls[:100]


def evaluate_calculation_snapshot(
    formula_id: Any,
    inputs: Any,
    interactive: Any = False,
    graph_node_id: Any = UNDEFINED,
    graph: Any = None,
) -> dict[str, Any]:
    """Pure evaluation: live tools validate retrieved source IDs before calling this helper.

    Preview callers may reuse only immutable, already-owned stored provenance.
    """
    try:
        formula = get_formula(formula_id)
    except Exception:  # noqa: BLE001
        return _error_result(
            "not_found", "That formula ID is not in the registered safe formula catalog."
        )
    if get(get(formula, "contract"), "status") != "complete":
        return _error_result(
            "unavailable",
            "This formula does not have a complete input contract and cannot be run through the tool.",
        )
    prepared = build_formula_inputs(formula, inputs)
    if isinstance(prepared.get("error"), str):
        return _error_result(prepared["code"], prepared["error"])
    if "missing" in prepared:
        return {
            "status": "error",
            "code": "missing_input",
            "message": "Required inputs are missing. No value was inferred.",
            "missing": prepared["missing"],
        }
    try:
        evaluation = formula["calculate"](prepared["values"])
        if evaluation is None:
            raise _js.JsTypeError("Cannot read properties of undefined (reading 'outputs')")
        verification = get_formula_verification(formula_id)
        artifact: dict[str, Any] = {
            "engine": {
                "name": ENGINE_NAME,
                "version": ENGINE_VERSION,
                "formulaPackVersion": FORMULA_PACK_VERSION,
            },
            "formulaId": formula_id,
            "formulaTitle": _or(formula, "title", formula_id),
        }
        # English catalog title for answers in other languages; older snapshots lack it.
        if isinstance(formula.get("titleEn"), str):
            artifact["formulaTitleEn"] = formula["titleEn"]
        artifact["formulaVersion"] = _or(formula, "version", None)
        if isinstance(formula.get("latex"), str):
            artifact["formulaLatex"] = formula["latex"]
        verification_summary: dict[str, Any] = {}
        _defined(verification_summary, "status", verification, "status")
        _defined(verification_summary, "level", verification, "level")
        verification_summary["limitations"] = _or(verification, "limitations", [])
        verification_summary["applicability"] = _or(verification, "applicability", [])
        verification_summary["sourceLocators"] = _or(verification, "sourceLocators", [])
        artifact["verification"] = verification_summary
        artifact["inputs"] = prepared["provenance"]
        artifact["outputs"] = _or(evaluation, "outputs", {})
        artifact["calculation"] = _or(evaluation, "calculation", None)
        artifact["assumptions"] = _or(formula, "assumptions", [])
        artifact["limitations"] = _or(verification, "limitations", [])
        artifact["formulaSourceIds"] = _or(formula, "sourceIds", [])
        if _js.truthy(interactive):
            if _js.truthy(graph):
                artifact["interaction"] = {
                    "enabled": True,
                    "scope": "calculation_graph",
                    "controls": describe_graph_controls(
                        get(graph, "nodes"), _or(graph, "parameters", {})
                    ),
                }
            else:
                interaction: dict[str, Any] = {
                    "enabled": True,
                    "scope": "single_formula",
                    "controls": describe_calculation_controls(formula, prepared["provenance"]),
                }
                if graph_node_id is not UNDEFINED:
                    interaction["graphNodeId"] = graph_node_id
                artifact["interaction"] = interaction
        if _js.truthy(graph):
            artifact["graph"] = copy.deepcopy(graph)
        return {"status": "ok", "artifact": artifact}
    except Exception:  # noqa: BLE001 - any formula failure is a rejected input
        return _error_result(
            "invalid_input", "The formula rejected these values or their unit combination."
        )


def _graph_port_compatible(source: Any, target: Any) -> bool:
    source_type = get(source, "type")
    if not strict_equal(source_type, get(target, "type")):
        return False
    if source_type == "quantity":
        kind = get(source, "kind")
        if not isinstance(kind, str) or not strict_equal(kind, get(target, "kind")):
            return False
        if kind == "pressure":
            reference = get(source, "pressureReference")
            return (
                isinstance(reference, str)
                and reference in ("absolute", "gauge", "differential")
                and strict_equal(reference, get(target, "pressureReference"))
            )
        return True
    return isinstance(source_type, str) and source_type in ("number", "text", "boolean")


def scalar_calculation_value(value: Any, type_: Any) -> Any:
    record = _as_plain_record(value)
    scalar = (
        record.get("value")
        if record is not None and strict_equal(record.get("type"), type_)
        else value
    )
    if type_ == "number":
        return scalar if _js.is_finite(scalar) else None
    if type_ == "text":
        return scalar if isinstance(scalar, str) else None
    return scalar if isinstance(scalar, bool) else None


_REFERENCE_UNIT = {"absolute": "Pa(a)", "gauge": "Pa(g)", "differential": "Pa(d)"}


def graph_output_input(
    value: Any, descriptor: Any, source_id: Any = UNDEFINED
) -> dict[str, Any] | None:
    if descriptor is None:
        raise _js.JsTypeError("Cannot read properties of undefined (reading 'type')")
    descriptor_type = get(descriptor, "type")
    if descriptor_type == "quantity":
        result = _as_plain_record(value)
        if (
            result is None
            or ("kind" in result and not strict_equal(result["kind"], descriptor.get("kind")))
            or not _js.is_finite(result.get("value"))
            or not isinstance(result.get("unit"), str)
            or utf16_len(result["unit"]) > 64
        ):
            return None
        unit = result["unit"]
        if descriptor.get("kind") == "pressure":
            # Values emitted by the engine are canonical Pa, not display-unit values. Preserve
            # the validated reference by tagging Pa; never rescale or trust displayUnit.
            reference = descriptor.get("pressureReference")
            if (
                not isinstance(reference, str)
                or reference not in _REFERENCE_UNIT
                or descriptor.get("unit") != "Pa"
                or result.get("kind") != "pressure"
                or result["unit"] != "Pa"
                or not strict_equal(result.get("pressureReference"), reference)
            ):
                return None
            unit = _REFERENCE_UNIT[reference]
        derived = {"value": result["value"], "unit": unit, "source": "derived_result"}
        if source_id is not UNDEFINED:
            derived["sourceId"] = source_id
        return derived
    if isinstance(descriptor_type, str) and descriptor_type in ("number", "text", "boolean"):
        scalar = scalar_calculation_value(value, descriptor_type)
        if scalar is not None:
            derived = {"value": scalar, "source": "derived_result"}
            if source_id is not UNDEFINED:
                derived["sourceId"] = source_id
            return derived
    return None


def _js_length(value: Any) -> float:
    """``value.length`` as a number for a relational comparison (undefined -> NaN)."""
    if isinstance(value, list):
        return float(len(value))
    if isinstance(value, str):
        return float(utf16_len(value))
    if value is None:
        raise _js.JsTypeError("Cannot read properties of undefined (reading 'length')")
    if isinstance(value, dict) and "length" in value:
        length = value["length"]
        return 0.0 if length is None else _js.to_number(length)
    return math.nan


def _output_descriptor(formula: dict[str, Any], output: str) -> Any:
    outputs = get(formula, "outputs")
    if not isinstance(outputs, dict):
        return None
    if output in outputs:
        return outputs[output]
    return _INHERITED if output in _PROTOTYPE_PROPERTIES else None


def prepare_calculation_graph(nodes: Any, parameters: Any = UNDEFINED) -> dict[str, Any]:
    if parameters is UNDEFINED:
        parameters = {}

    def fail(code: str, message: str, node_id: Any = None) -> dict[str, Any]:
        result = _error_result(code, message)
        if _js.truthy(node_id):
            result["nodeId"] = node_id
        return result

    length = _js_length(nodes)
    if length < 1 or length > 32:
        return _error_result(
            "invalid_input", "A calculation graph must contain between 1 and 32 nodes."
        )
    if utf16_len(stable_json(nodes)) > 65_536:
        return _error_result("invalid_input", "Calculation graph input is too large.")

    parsed = graph_input_schema.safe_parse({"nodes": nodes, "parameters": parameters})
    if not parsed["success"]:
        return fail("invalid_input", "Calculation graph bindings are invalid.")
    nodes = parsed["data"]["nodes"]
    parameters = _or(parsed["data"], "parameters", {})
    by_id: dict[str, dict[str, Any]] = {}
    for node in nodes:
        if node["id"] in by_id:
            return fail("invalid_input", "Calculation graph node IDs must be unique.", node["id"])
        if len(node["inputs"]) > 100:
            return fail("invalid_input", "A graph node can contain at most 100 inputs.", node["id"])
        by_id[node["id"]] = node

    formulas: dict[str, dict[str, Any]] = {}
    for node in nodes:
        try:
            formula = get_formula(node["formulaId"])
        except Exception:  # noqa: BLE001
            return fail(
                "not_found",
                "A graph node refers to a formula outside the registered safe catalog.",
                node["id"],
            )
        if get(get(formula, "contract"), "status") != "complete":
            return fail(
                "unavailable",
                "Every graph node must use a formula with a complete input contract.",
                node["id"],
            )
        formulas[node["id"]] = formula

    dependencies: dict[str, set[str]] = {node["id"]: set() for node in nodes}
    edges: list[dict[str, Any]] = []
    for node in nodes:
        target_formula = formulas[node["id"]]
        target_inputs = _or(target_formula, "inputs", {})
        for input_name, binding in entries(node["inputs"]):
            if input_name not in target_inputs:
                return fail(
                    "invalid_input",
                    f"Graph node input '{input_name}' is not in its formula contract.",
                    node["id"],
                )
            if "fromParameter" in binding:
                descriptor = target_inputs[input_name]
                if binding["fromParameter"] not in parameters:
                    return fail(
                        "invalid_input", "A graph parameter reference is not defined.", node["id"]
                    )
                parameter = parameters[binding["fromParameter"]]
                error = _validate_scalar_input(
                    input_name, descriptor, parameter.get("value"), parameter.get("unit")
                )
                if error:
                    return fail(
                        "invalid_units",
                        "A graph parameter has incompatible type or units.",
                        node["id"],
                    )
                if get(descriptor, "type") == "quantity":
                    try:
                        quantity(descriptor.get("kind"), parameter["value"], parameter["unit"])
                    except Exception:  # noqa: BLE001
                        return fail(
                            "invalid_units",
                            "A graph parameter has incompatible units.",
                            node["id"],
                        )
                elif "unit" in parameter and parameter["unit"] != "1":
                    return fail(
                        "invalid_units",
                        "A scalar graph parameter cannot carry physical units.",
                        node["id"],
                    )
                continue
            if not ("fromNode" in binding and "output" in binding):
                continue
            if binding["fromNode"] not in by_id:
                return fail(
                    "invalid_input",
                    f"Graph input '{input_name}' refers to an unknown node.",
                    node["id"],
                )
            source_formula = formulas[binding["fromNode"]]
            source_output = _output_descriptor(source_formula, binding["output"])
            if not _js.truthy(source_output):
                return fail(
                    "invalid_input",
                    f"Graph reference names an unknown output '{binding['output']}'.",
                    node["id"],
                )
            target_input = target_inputs[input_name]
            if source_output is _INHERITED or not _graph_port_compatible(
                source_output, target_input
            ):
                return fail(
                    "invalid_units",
                    f"Graph output '{binding['output']}' is incompatible with input '{input_name}'.",
                    node["id"],
                )
            dependencies[node["id"]].add(binding["fromNode"])
            edges.append(
                {
                    "fromNode": binding["fromNode"],
                    "output": binding["output"],
                    "toNode": node["id"],
                    "input": input_name,
                }
            )

    ready = [node["id"] for node in nodes if not dependencies[node["id"]]]
    scheduled = set(ready)
    order: list[dict[str, Any]] = []
    index = 0
    while index < len(ready):
        node_id = ready[index]
        index += 1
        order.append(by_id[node_id])
        for node in nodes:
            node_dependencies = dependencies[node["id"]]
            if node_id in node_dependencies:
                node_dependencies.discard(node_id)
                if not node_dependencies and node["id"] not in scheduled:
                    scheduled.add(node["id"])
                    ready.append(node["id"])
    if len(order) != len(nodes):
        return fail("invalid_input", "Calculation graph contains a cycle.")

    definitions = []
    for node in nodes:
        definition = dict(node)
        definition["formulaVersion"] = _or(formulas[node["id"]], "version", None)
        definition["inputs"] = copy.deepcopy(
            {key: node["inputs"][key] for key in sorted_graph_keys(node["inputs"])}
        )
        definitions.append(definition)
    normalized_parameters = copy.deepcopy(
        {key: parameters[key] for key in sorted_graph_keys(parameters)}
    )
    graph_hash = _sha256(
        stable_json(
            {
                "schemaVersion": "datum.calculation-graph-inputs.v1",
                "engine": {
                    "name": ENGINE_NAME,
                    "version": ENGINE_VERSION,
                    "formulaPackVersion": FORMULA_PACK_VERSION,
                },
                "nodes": definitions,
                "parameters": normalized_parameters,
            }
        )
    )
    return {
        "status": "ok",
        "order": order,
        "formulas": formulas,
        "edges": edges,
        "definitions": definitions,
        "parameters": normalized_parameters,
        "graphHash": graph_hash,
        "graphId": f"calcgraph_{graph_hash[:32]}",
    }


def _is_graph_reference(binding: Any) -> bool:
    return has(binding, "fromNode") and has(binding, "output")


def _is_parameter_reference(binding: Any) -> bool:
    return has(binding, "fromParameter")


def describe_graph_controls(nodes: Any, parameters: Any = UNDEFINED) -> list[dict[str, Any]]:
    if parameters is UNDEFINED:
        parameters = {}
    controls: list[dict[str, Any]] = []
    parameter_entries = sorted(entries(parameters), key=lambda item: item[0])
    for index, (input_key, entry) in enumerate(parameter_entries):
        value = get(entry, "value")
        if _js.is_finite(value):
            unit = entry.get("unit")
            controls.append(
                {
                    "key": f"p{index}",
                    "nodeId": None,
                    "inputKey": input_key,
                    "label": input_key,
                    "unit": unit if isinstance(unit, str) else None,
                    "value": value,
                }
            )
    if not isinstance(nodes, list):
        raise _js.JsTypeError("nodes.forEach is not a function")
    for node_index, node in enumerate(nodes):
        formula = get_formula(get(node, "formulaId"))
        literals = [
            (key, binding)
            for key, binding in entries(get(node, "inputs"))
            if not _is_graph_reference(binding) and not _is_parameter_reference(binding)
        ]
        literals.sort(key=lambda item: item[0])
        for literal_index, (input_key, binding) in enumerate(literals):
            described = describe_calculation_controls(formula, {input_key: binding})
            if described:
                control = described[0]
                control["key"] = f"g{node_index}_{literal_index}"
                if "id" in node:
                    control["nodeId"] = node["id"]
                else:
                    control.pop("nodeId", None)
                control["inputKey"] = input_key
                controls.append(control)
    return controls


def evaluate_calculation_graph(nodes: Any, parameters: Any = UNDEFINED) -> dict[str, Any]:
    """Pure deterministic graph evaluation; reference IDs are local lineage, never evidence."""
    prepared = prepare_calculation_graph(nodes, parameters)
    if prepared["status"] != "ok":
        return prepared
    results: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    for node in prepared["order"]:
        inputs: dict[str, Any] = {}
        for input_key, binding in entries(node["inputs"]):
            if "fromParameter" in binding:
                inputs[input_key] = copy.deepcopy(prepared["parameters"][binding["fromParameter"]])
            elif "fromNode" in binding and "output" in binding:
                descriptor = prepared["formulas"][binding["fromNode"]]["outputs"][binding["output"]]
                source = by_id.get(binding["fromNode"])
                derived = graph_output_input(
                    get(get(source, "outputs"), binding["output"]),
                    descriptor,
                    f"graph:{binding['fromNode']}",
                )
                if not derived:
                    return _error_result(
                        "invalid_units",
                        "A graph reference did not produce a finite compatible value.",
                    )
                inputs[input_key] = derived
            else:
                inputs[input_key] = copy.deepcopy(binding)
        result = evaluate_calculation_snapshot(node["formulaId"], inputs)
        if result["status"] != "ok":
            return result
        results.append({"nodeId": node["id"], "artifact": result["artifact"]})
        by_id[node["id"]] = result["artifact"]
    return {"status": "ok", "results": results, "prepared": prepared}
