"""Readers for explicitly confirmed boolean and text inputs.

Public direct calculations may receive typed scalar records; the application boundary instead
passes validated primitive booleans and strings. Do not coerce truthy values.
"""

from __future__ import annotations

from typing import Any

from .. import numeric as num


def _typed_or_primitive(value: Any, expected_type: str) -> Any:
    primitive_type = expected_type
    if value is not None and num.type_name(value) == primitive_type:
        return value
    if not isinstance(value, dict):
        return None
    if "type" not in value or "value" not in value:
        return None
    type_value = value["type"]
    inner = value["value"]
    if not isinstance(type_value, str) or type_value != expected_type:
        return None
    if inner is None or num.type_name(inner) != primitive_type:
        return None
    return inner


def is_explicitly_confirmed(value: Any) -> bool:
    return _typed_or_primitive(value, "boolean") is True


def confirmed_text(value: Any) -> Any:
    return _typed_or_primitive(value, "text")


# --- confirmation inputs that warn instead of blocking -----------------------------------

CONDITIONS_CHECK = "conditionsCheck"
"""The output that says whether the user confirmed a formula's conditions of application."""


def confirmation_descriptor() -> dict[str, Any]:
    """An optional boolean that defaults to false (not confirmed)."""
    return {
        "type": "boolean", "kind": None, "unit": None, "pressureReference": None,
        "required": False, "nullable": False, "when": None,
        "default": {"kind": "literal", "value": False},
        "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _check_descriptor() -> dict[str, Any]:
    return {
        "type": "validationList", "kind": None, "unit": None, "pressureReference": None,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def conditions_check(confirmed: bool, name: str, conditions: str) -> dict[str, Any]:
    """A pass when the user confirmed ``conditions``; otherwise a warning naming them."""
    from ..values import validation_result

    if confirmed:
        message = f"Confirmed by the user: {conditions}"
    else:
        message = (
            f"Not confirmed: {conditions} The results are calculated on these conditions; "
            f"check them before relying on the numbers, then set {name} to true."
        )
    return validation_result(
        {
            "id": "conditions-of-application",
            "title": "Conditions of application",
            "status": "pass" if confirmed else "warning",
            "message": message,
        }
    )


def confirmation_gate(definition: dict[str, Any], name: str, conditions: str) -> dict[str, Any]:
    """``definition`` with ``name`` an optional confirmation (default false) that does not block
    the calculation: the results are always given, with a ``conditionsCheck`` output that warns
    while the conditions (``conditions``, one or more sentences) are not confirmed."""
    calculate = definition["calculate"]

    def checked(inputs: Any, context: Any = None) -> dict[str, Any]:
        result = calculate(inputs, context)
        confirmed = isinstance(inputs, dict) and is_explicitly_confirmed(inputs.get(name))
        check = conditions_check(confirmed, name, conditions)
        outputs = {
            **(result.get("outputs") or {}),
            CONDITIONS_CHECK: {"type": "validationList", "items": [check]},
        }
        return {
            **result,
            "outputs": outputs,
            "validations": [*result.get("validations", []), check],
        }

    assumption = (
        f"{name} is optional and defaults to false. The results are calculated either way; "
        f"until {name} is true, {CONDITIONS_CHECK} warns that these conditions were not "
        f"confirmed: {conditions}"
    )
    return {
        **definition,
        "assumptions": [*(definition.get("assumptions") or []), assumption],
        "inputs": {**definition["inputs"], name: confirmation_descriptor()},
        "outputs": {**definition["outputs"], CONDITIONS_CHECK: _check_descriptor()},
        "calculate": checked,
    }
