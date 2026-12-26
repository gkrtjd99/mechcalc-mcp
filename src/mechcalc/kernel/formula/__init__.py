"""Port of ``formula.js``: the safe public formula facade.

This lives in the package ``kernel/formula/`` (whose ``helpers`` submodule ports
``formula/helpers.js``) because a ``kernel/formula.py`` module would be shadowed by it.

Importing the package-local formula pack is the only registration side effect of this facade.
The public API is read-only: every definition handed out is a fresh, bounded, data-only copy
whose callables are wrappers around the package-owned implementations, restricted to the
``SAFE_FORMULA_IDS`` allowlist. The JavaScript realm-tamper defenses (captured intrinsics,
proxy, descriptor and prototype checks, ``node:util`` brand checks) are not ported; the copy
limits and the rejection of non-plain values are.
"""

from __future__ import annotations

from typing import Any

from ... import _js
from ..core.formula_contract_metadata import (
    clone_formula_contract_metadata,
    invalid_formula_contract_metadata_marker,
)
from ..core.registry import list_formulas as _read_formula_definitions
from ..core.safe_formula_ids import SAFE_FORMULA_IDS
from ..data.formula_verification import (
    FORMULA_VERIFICATION_STATUSES,
)
from ..data.formula_verification import (
    formula_verification_catalog as _read_formula_verification_catalog,
)
from ..data.formula_verification import (
    get_formula_verification as _read_formula_verification,
)
from ..formulas import index as _formula_pack  # noqa: F401 - registers the formula pack

__all__ = [
    "FORMULA_REGISTRATION_MODE",
    "FORMULA_REGISTRATION_SCHEMA_VERSION",
    "FORMULA_VERIFICATION_STATUSES",
    "formula_verification_catalog",
    "get_formula",
    "get_formula_verification",
    "list_formula_ids",
    "list_formulas",
]

_STRUCTURAL_CLONE_LIMITS = {
    "maxDepth": 64,
    "maxNodes": 8192,
    "maxArrayLength": 4096,
    "maxProperties": 4096,
}


class _CloneFailure:
    __slots__ = ()


_FAILURE = _CloneFailure()
_MISSING = object()


def _clone_function(value: Any, state: dict[str, Any]) -> Any:
    target = value

    def package_formula_callable(*args: Any, **kwargs: Any) -> Any:
        return target(*args, **kwargs)

    state["seen"][id(value)] = (value, package_formula_callable)
    return package_formula_callable


def _clone_array(value: list[Any], state: dict[str, Any], depth: int) -> Any:
    if len(value) > _STRUCTURAL_CLONE_LIMITS["maxArrayLength"]:
        return _FAILURE
    clone: list[Any] = []
    state["seen"][id(value)] = (value, clone)
    state["active"].add(id(value))
    for item in value:
        copied = _deep_clone(item, state, depth + 1, False)
        if copied is _FAILURE:
            state["active"].discard(id(value))
            del state["seen"][id(value)]
            return _FAILURE
        clone.append(copied)
    state["active"].discard(id(value))
    return clone


def _clone_object(
    value: dict[str, Any], state: dict[str, Any], depth: int, preserve_formula_contract: bool
) -> Any:
    if len(value) > _STRUCTURAL_CLONE_LIMITS["maxProperties"]:
        return _FAILURE
    if any(not isinstance(key, str) for key in value):
        return _FAILURE
    clone: dict[str, Any] = {}
    state["seen"][id(value)] = (value, clone)
    state["active"].add(id(value))
    for key in _js.object_keys(value):
        if preserve_formula_contract and key == "contract":
            metadata = clone_formula_contract_metadata(value[key])
            clone[key] = (
                metadata["value"] if metadata["ok"] else invalid_formula_contract_metadata_marker()
            )
            continue
        copied = _deep_clone(value[key], state, depth + 1, False)
        if copied is _FAILURE:
            state["active"].discard(id(value))
            del state["seen"][id(value)]
            return _FAILURE
        clone[key] = copied
    state["active"].discard(id(value))
    return clone


def _deep_clone(
    value: Any, state: dict[str, Any], depth: int = 0, preserve_formula_contract: bool = False
) -> Any:
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if (
        depth > _STRUCTURAL_CLONE_LIMITS["maxDepth"]
        or state["nodes"] >= _STRUCTURAL_CLONE_LIMITS["maxNodes"]
    ):
        return _FAILURE
    if id(value) in state["active"]:
        return _FAILURE
    if id(value) in state["seen"]:
        return state["seen"][id(value)][1]
    state["nodes"] += 1
    if isinstance(value, list):
        return _clone_array(value, state, depth)
    if isinstance(value, dict):
        return _clone_object(value, state, depth, preserve_formula_contract)
    if callable(value):
        return _clone_function(value, state)
    # Sets, tuples, class instances and other non-plain values are not carried across.
    return _FAILURE


def _clone_detached(value: Any, preserve_formula_contract: bool = False) -> Any:
    try:
        return _deep_clone(
            value, {"seen": {}, "active": set(), "nodes": 0}, 0, preserve_formula_contract
        )
    except Exception:  # noqa: BLE001 - any copy failure is a boundary failure
        return _FAILURE


def _clone_formula_definition(raw: Any) -> Any:
    if not isinstance(raw, dict):
        return _FAILURE
    cloned = _clone_detached(raw, True)
    if not isinstance(cloned, dict):
        return _FAILURE
    if not isinstance(cloned.get("id"), str) or not callable(cloned.get("calculate")):
        return _FAILURE
    return cloned


_PACKAGE_FORMULA_ID_ALLOWLIST = frozenset(SAFE_FORMULA_IDS)

_PACKAGE_FORMULA_DEFINITIONS: list[dict[str, Any]] = []
for _raw_definition in _read_formula_definitions():
    _definition = _clone_formula_definition(_raw_definition)
    if _definition is _FAILURE:
        continue
    if _definition["id"] not in _PACKAGE_FORMULA_ID_ALLOWLIST:
        continue
    _PACKAGE_FORMULA_DEFINITIONS.append(_definition)

_PACKAGE_FORMULA_BY_ID: dict[str, dict[str, Any]] = {
    definition["id"]: definition for definition in _PACKAGE_FORMULA_DEFINITIONS
}
_PACKAGE_FORMULA_IDS: list[str] = [definition["id"] for definition in _PACKAGE_FORMULA_DEFINITIONS]


def _detached_formula_or_throw(definition: dict[str, Any]) -> dict[str, Any]:
    clone = _clone_formula_definition(definition)
    if clone is _FAILURE:
        raise _js.JsError("패키지 공식 정의를 안전하게 분리할 수 없습니다.")
    return clone


def get_formula(formula_id: Any = _MISSING) -> dict[str, Any]:
    definition = _PACKAGE_FORMULA_BY_ID.get(formula_id) if isinstance(formula_id, str) else None
    if not definition:
        text = "undefined" if formula_id is _MISSING else _js.to_str(formula_id)
        raise _js.JsError(f"공식이 패키지 safe formula pack에 없습니다: {text}")
    return _detached_formula_or_throw(definition)


def list_formulas() -> list[dict[str, Any]]:
    return [_detached_formula_or_throw(definition) for definition in _PACKAGE_FORMULA_DEFINITIONS]


def get_formula_verification(formula_id: Any = None) -> dict[str, Any]:
    # ``records["__proto__"]`` is Object.prototype, whose non-enumerable members cannot be
    # copied across the boundary.
    if formula_id is not None and _js.to_str(formula_id) == "__proto__":
        raise _js.JsError("공식 검증 메타데이터를 안전하게 분리할 수 없습니다.")
    clone = _clone_detached(_read_formula_verification(formula_id))
    if clone is _FAILURE:
        raise _js.JsError("공식 검증 메타데이터를 안전하게 분리할 수 없습니다.")
    return clone


def _detached_catalog() -> list[dict[str, Any]]:
    records = []
    for record in _read_formula_verification_catalog:
        clone = _clone_detached(record)
        if clone is _FAILURE:
            raise _js.JsError("공식 검증 카탈로그를 안전하게 분리할 수 없습니다.")
        records.append(clone)
    return records


formula_verification_catalog: list[dict[str, Any]] = _detached_catalog()

FORMULA_REGISTRATION_MODE = "safe-core-formula-pack"
FORMULA_REGISTRATION_SCHEMA_VERSION = "fa.calc.formula-registration.v1"


def list_formula_ids() -> list[str]:
    return list(_PACKAGE_FORMULA_IDS)
