"""JSON-only contracts for the calculation boundary (port of ``engine/validation.mjs``).

Each schema exposes ``safe_parse(value)`` returning ``{"success": True, "data": value}`` (the
same object, not a copy, and without normalization) or ``{"success": False}``.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from . import _js


def _utf16_len(text: str) -> int:
    return len(text.encode("utf-16-le", "surrogatepass")) // 2


def _record(value: Any) -> bool:
    return isinstance(value, dict)


def _string(value: Any, minimum: int, maximum: int) -> bool:
    return isinstance(value, str) and minimum <= _utf16_len(value) <= maximum


def _keys(value: dict[str, Any], allowed: list[str]) -> bool:
    return all(key in allowed for key in value)


_SOURCES = ("user_message", "catalog_spec", "derived_result", "explicit_assumption")
_FORBIDDEN = frozenset(("__proto__", "constructor", "prototype"))
_LIMITS = {"unit": 64, "sourceId": 256, "assumption": 1000}


def valid_input(value: Any, stored: bool = False) -> bool:
    if not _record(value) or "value" not in value:
        return False
    source = value.get("source")
    if not (
        (isinstance(source, str) and source in _SOURCES)
        or (stored and source == "formula_default" and isinstance(source, str))
    ):
        return False
    if not stored and not _keys(value, ["value", "unit", "source", "sourceId", "assumption"]):
        return False
    for key in ("unit", "sourceId", "assumption"):
        if key not in value:
            continue
        if stored and value[key] is None:
            continue
        if not _string(value[key], 0, _LIMITS[key]):
            return False
    return True


def _valid_inputs(value: Any) -> bool:
    return (
        _record(value)
        and len(value) <= 100
        and all(_string(key, 1, 128) and valid_input(entry) for key, entry in value.items())
    )


def _valid_binding(binding: Any) -> bool:
    return valid_input(binding) or (
        _record(binding)
        and (
            (
                _keys(binding, ["fromNode", "output"])
                and _string(binding.get("fromNode"), 1, 64)
                and _string(binding.get("output"), 1, 128)
            )
            or (_keys(binding, ["fromParameter"]) and _string(binding.get("fromParameter"), 1, 128))
        )
    )


def _valid_node(node: Any, stored: bool) -> bool:
    if not _record(node):
        return False
    if not _keys(node, ["id", "formulaId", "inputs", *(["formulaVersion"] if stored else [])]):
        return False
    if not _string(node.get("id"), 1, 64) or not _string(node.get("formulaId"), 1, 200):
        return False
    inputs = node.get("inputs")
    if not _record(inputs) or len(inputs) > 100:
        return False
    if not all(_string(key, 1, 128) and _valid_binding(binding) for key, binding in inputs.items()):
        return False
    if stored:
        if "formulaVersion" not in node:
            return False
        version = node["formulaVersion"]
        if not (version is None or _string(version, 0, 100)):
            return False
    return True


def _valid_nodes(value: Any, stored: bool = False) -> bool:
    return (
        isinstance(value, list)
        and 1 <= len(value) <= 32
        and all(_valid_node(node, stored) for node in value)
    )


class _Schema:
    """``safeParse``-style wrapper: validation only, ``data`` is the input object itself."""

    __slots__ = ("_validate",)

    def __init__(self, validate: Callable[[Any], bool]) -> None:
        self._validate = validate

    def safe_parse(self, data: Any) -> dict[str, Any]:
        return {"success": True, "data": data} if self._validate(data) else {"success": False}


graph_input_schema = _Schema(
    lambda v: (
        _record(v)
        and _keys(v, ["nodes", "parameters", "interactive"])
        and _valid_nodes(v.get("nodes"))
        and ("parameters" not in v or _valid_inputs(v["parameters"]))
        and ("interactive" not in v or isinstance(v["interactive"], bool))
    )
)

_GRAPH_ID = re.compile(r"calcgraph_[a-f0-9]{32}")


def _graph_id_ok(value: Any) -> bool:
    # RegExp.prototype.test coerces its argument with String(); undefined/null never match.
    if value is None:
        return False
    return _GRAPH_ID.fullmatch(_js.to_str(value)) is not None


stored_calculation_graph_schema = _Schema(
    lambda v: (
        _record(v)
        and _keys(v, ["schemaVersion", "graphId", "selectedNodeId", "parameters", "nodes"])
        and v.get("schemaVersion") == "datum.calculation-graph-inputs.v1"
        and isinstance(v.get("schemaVersion"), str)
        and _graph_id_ok(v.get("graphId"))
        and _string(v.get("selectedNodeId"), 1, 64)
        and _valid_nodes(v.get("nodes"), True)
        and ("parameters" not in v or _valid_inputs(v["parameters"]))
    )
)


def _valid_request(v: Any) -> bool:
    if not (_record(v) and _keys(v, ["snapshot", "overrides"])):
        return False
    snapshot = v.get("snapshot")
    overrides = v.get("overrides")
    if not (_record(snapshot) and _record(overrides)):
        return False
    if not 0 < len(overrides) <= 100:
        return False
    return all(
        _string(key, 1, 128) and key not in _FORBIDDEN and _js.is_finite(value)
        for key, value in overrides.items()
    )


request_schema = _Schema(_valid_request)
stored_input_schema = _Schema(lambda v: valid_input(v, True))
