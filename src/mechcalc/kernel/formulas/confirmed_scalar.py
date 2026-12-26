"""Port of ``formulas/confirmed-scalar.js``.

Public direct calculations may receive typed scalar records; the application boundary instead
passes validated primitive booleans and strings. Do not coerce truthy values.
"""

from __future__ import annotations

from typing import Any

from ... import _js


def _typed_or_primitive(value: Any, expected_type: str) -> Any:
    primitive_type = "string" if expected_type == "text" else expected_type
    if value is not None and _js.typeof(value) == primitive_type:
        return value
    if not isinstance(value, dict):
        return None
    if "type" not in value or "value" not in value:
        return None
    type_value = value["type"]
    inner = value["value"]
    if not isinstance(type_value, str) or type_value != expected_type:
        return None
    if inner is None or _js.typeof(inner) != primitive_type:
        return None
    return inner


def is_explicitly_confirmed(value: Any) -> bool:
    return _typed_or_primitive(value, "boolean") is True


def confirmed_text(value: Any) -> Any:
    return _typed_or_primitive(value, "text")
