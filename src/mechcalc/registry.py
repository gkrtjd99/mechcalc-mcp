"""The formula registry."""

from __future__ import annotations

from typing import Any

from . import numeric as num

_formulas: dict[str, dict[str, Any]] = {}


def _validate_definition(definition: Any, kind: str) -> None:
    identifier = definition.get("id") if isinstance(definition, dict) else None
    if not num.truthy(identifier) or not isinstance(identifier, str):
        raise num.InputTypeError(f"{kind} 정의에는 문자열 id가 필요합니다.")
    if not callable(definition.get("calculate")):
        raise num.InputTypeError(f"{identifier} 정의에는 calculate 함수가 필요합니다.")


def register_formula(definition: dict[str, Any]) -> dict[str, Any]:
    _validate_definition(definition, "공식")
    if definition["id"] in _formulas:
        raise num.KernelError(f"공식 ID가 중복되었습니다: {definition['id']}")
    _formulas[definition["id"]] = definition
    return definition


def get_formula(identifier: Any) -> dict[str, Any]:
    definition = _formulas.get(identifier) if isinstance(identifier, str) else None
    if not definition:
        raise num.KernelError(f"등록되지 않은 공식입니다: {num.to_text(identifier)}")
    return definition


def list_formulas() -> list[dict[str, Any]]:
    return sorted(_formulas.values(), key=lambda definition: definition["id"])
