"""Port of ``core/formula-contract-metadata.js``.

Formula-owned contract metadata is kept separate from the executable formula definition and is
copied across the formula facade only as bounded, data-only records. The JavaScript runtime
tamper defenses (captured intrinsics, proxy and accessor checks) are not ported; every limit
and shape check a JSON value can trigger is.
"""

from __future__ import annotations

from typing import Any

from ... import _js

FORMULA_CONTRACT_METADATA_KEY = "contract"
FORMULA_CONTRACT_METADATA_SCHEMA_VERSION = "fa.calc.graph-port-contract.v1"

_LIMITS = {
    "maxDepth": 32,
    "maxNodes": 2048,
    "maxArrayLength": 256,
    "maxProperties": 256,
    "maxStringLength": 4096,
}

# The list is intentionally finite. A package-owned incomplete contract may explain its state
# only with one of these stable codes; arbitrary strings are never carried across the formula
# boundary.
FORMULA_CONTRACT_INCOMPLETE_REASON_CODES = [
    "contract-not-authored",
    "module-batch-pending",
    "requires-review",
    "awaiting-authoritative-review",
    "not-applicable",
]

FORMULA_CONTRACT_INVALID_REASON_CODE = "invalid-contract-metadata"
FORMULA_CONTRACT_MISSING_REASON_CODE = "contract-metadata-missing"

_INCOMPLETE_REASON_SET = frozenset(FORMULA_CONTRACT_INCOMPLETE_REASON_CODES)
_METADATA_KEY_SET = frozenset(["schemaVersion", "status", "reasonCode", "inputGroups"])
_MISSING = object()


def _utf16_length(text: str) -> int:
    return len(text.encode("utf-16-le")) // 2


def _sorted_keys(value: dict[str, Any]) -> list[str]:
    # ``(left < right ? -1 : ...)`` on strings compares UTF-16 code units.
    return sorted(value, key=lambda key: key.encode("utf-16-be"))


def _safe_text(value: Any) -> bool:
    if (
        not isinstance(value, str)
        or value == ""
        or _utf16_length(value) > _LIMITS["maxStringLength"]
    ):
        return False
    for character in value:
        unit = ord(character)
        if unit <= 0x1F or 0x7F <= unit <= 0x9F or unit in (0x2028, 0x2029):
            return False
    return True


def _failure(code: str = "boundary") -> dict[str, Any]:
    return {"ok": False, "code": code}


def _safe_snapshot(value: Any, state: dict[str, Any], depth: int = 0) -> dict[str, Any]:
    if value is None:
        return {"ok": True, "value": None}
    if isinstance(value, str):
        if _utf16_length(value) <= _LIMITS["maxStringLength"]:
            return {"ok": True, "value": value}
        return _failure("limit")
    if isinstance(value, bool):
        return {"ok": True, "value": value}
    if _js.is_number(value):
        if not _js.is_finite(value):
            return _failure("boundary")
        return {"ok": True, "value": 0 if value == 0 else value}
    if not isinstance(value, (dict, list)):
        return _failure("boundary")
    if depth > _LIMITS["maxDepth"]:
        return _failure("limit")
    if state["nodes"] >= _LIMITS["maxNodes"]:
        return _failure("limit")
    if id(value) in state["active"]:
        return _failure("boundary")

    state["nodes"] += 1
    state["active"].add(id(value))
    try:
        if isinstance(value, list):
            # Own keys of an array are its indices plus "length".
            if len(value) + 1 > _LIMITS["maxArrayLength"] + 1:
                return _failure("limit")
            clone: Any = []
            for item in value:
                child = _safe_snapshot(item, state, depth + 1)
                if not child["ok"]:
                    return child
                clone.append(child["value"])
            return {"ok": True, "value": clone}

        if any(not isinstance(key, str) for key in value):
            return _failure("boundary")
        keys = _sorted_keys(value)
        if len(keys) > _LIMITS["maxProperties"]:
            return _failure("limit")
        clone = {}
        for key in keys:
            child = _safe_snapshot(value[key], state, depth + 1)
            if not child["ok"]:
                return child
            clone[key] = child["value"]
        return {"ok": True, "value": clone}
    finally:
        state["active"].discard(id(value))


def _own_data(record: Any, key: Any) -> dict[str, Any]:
    """``Object.getOwnPropertyDescriptor`` read of one data property."""
    if record is None:
        return {"ok": False, "exists": False}
    name = _js.to_str(key)
    if isinstance(record, dict):
        if name in record:
            return {"ok": True, "exists": True, "value": record[name]}
        return {"ok": True, "exists": False}
    if isinstance(record, (list, str)):
        if name == "length":
            return {"ok": False, "exists": True}
        length = len(record) if isinstance(record, list) else _utf16_length(record)
        if (
            name.isascii()
            and name.isdigit()
            and (name == "0" or name[0] != "0")
            and int(name) < length
        ):
            if isinstance(record, list):
                return {"ok": True, "exists": True, "value": record[int(name)]}
            units = record.encode("utf-16-le")
            index = int(name)
            unit = units[index * 2 : index * 2 + 2].decode("utf-16-le", errors="surrogatepass")
            return {"ok": True, "exists": True, "value": unit}
        return {"ok": True, "exists": False}
    if callable(record) and name in ("length", "name", "prototype"):
        return {"ok": False, "exists": True}
    return {"ok": True, "exists": False}


def _metadata_validation(snapshot: dict[str, Any]) -> dict[str, Any]:
    if not snapshot["ok"]:
        return snapshot
    metadata = snapshot["value"]
    if not isinstance(metadata, dict):
        return _failure("boundary")
    if any(key not in _METADATA_KEY_SET for key in metadata):
        return _failure("invalid")

    if metadata.get("schemaVersion", _MISSING) != FORMULA_CONTRACT_METADATA_SCHEMA_VERSION:
        return _failure("invalid")
    status = metadata.get("status", _MISSING)
    if status not in ("complete", "incomplete") or not isinstance(status, str):
        return _failure("invalid")
    if "inputGroups" in metadata and not isinstance(metadata["inputGroups"], list):
        return _failure("invalid")

    if status == "complete":
        if "reasonCode" in metadata and metadata["reasonCode"] is not None:
            return _failure("invalid")
    else:
        reason = metadata.get("reasonCode", _MISSING)
        if not isinstance(reason, str) or reason not in _INCOMPLETE_REASON_SET:
            return _failure("invalid")
    return {"ok": True, "value": metadata}


def clone_formula_contract_metadata(raw: Any) -> dict[str, Any]:
    snapshot = _safe_snapshot(raw, {"active": set(), "nodes": 0})
    validated = _metadata_validation(snapshot)
    if validated["ok"]:
        return validated
    return {"ok": False, "code": validated["code"]}


def snapshot_formula_metadata(raw: Any) -> dict[str, Any]:
    return clone_formula_contract_metadata(raw)


def snapshot_detached_formula_data(raw: Any) -> dict[str, Any]:
    return _safe_snapshot(raw, {"active": set(), "nodes": 0})


def invalid_formula_contract_metadata_marker() -> dict[str, Any]:
    return {
        "schemaVersion": FORMULA_CONTRACT_METADATA_SCHEMA_VERSION,
        "status": "invalid",
        "reasonCode": FORMULA_CONTRACT_INVALID_REASON_CODE,
    }


def metadata_failure_code(error_code: Any) -> str:
    return "contract-metadata-limit" if error_code == "limit" else "contract-metadata-invalid"


def is_invalid_formula_contract_metadata_marker(value: Any) -> bool:
    if not isinstance(value, dict):
        return False
    return (
        value.get("schemaVersion", _MISSING) == FORMULA_CONTRACT_METADATA_SCHEMA_VERSION
        and value.get("status", _MISSING) == "invalid"
        and value.get("reasonCode", _MISSING) == FORMULA_CONTRACT_INVALID_REASON_CODE
    )


def metadata_own_data(raw: Any, key: Any) -> dict[str, Any]:
    return _own_data(raw, key)


def metadata_safe_text(value: Any) -> bool:
    return _safe_text(value)
