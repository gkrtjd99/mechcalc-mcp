"""The formula registry."""

from __future__ import annotations

from typing import Any

from . import numeric as num

_formulas: dict[str, dict[str, Any]] = {}


def _validate_definition(definition: Any, kind: str) -> None:
    identifier = definition.get("id") if isinstance(definition, dict) else None
    if not num.truthy(identifier) or not isinstance(identifier, str):
        raise num.InputTypeError(f"A {kind} definition needs a string id.")
    if not callable(definition.get("calculate")):
        raise num.InputTypeError(f"The {identifier} definition needs a calculate function.")


def register_formula(definition: dict[str, Any]) -> dict[str, Any]:
    _validate_definition(definition, "formula")
    if definition["id"] in _formulas:
        raise num.KernelError(f"Duplicate formula id: {definition['id']}")
    _formulas[definition["id"]] = definition
    return definition


def get_formula(identifier: Any) -> dict[str, Any]:
    definition = _formulas.get(identifier) if isinstance(identifier, str) else None
    if not definition:
        raise num.KernelError(f"Unknown formula id: {num.to_text(identifier)}")
    return definition


def list_formulas() -> list[dict[str, Any]]:
    return sorted(_formulas.values(), key=lambda definition: definition["id"])
