"""Formula contract catalog: port of ``core/formula-contract-catalog.js``.

Internal census of the package-owned formula contracts: one record per safe formula ID with
its normalized port contract, completeness status, fingerprint and reason codes. The
JavaScript runtime tamper defenses (Proxy/brand/prototype/accessor checks, freezing) are not
ported; every check a JSON value can trigger is.
"""

from __future__ import annotations

import functools
from typing import Any

from ..formula import list_formulas as _read_safe_formula_definitions
from .formula_contract_metadata import (
    FORMULA_CONTRACT_INCOMPLETE_REASON_CODES,
    FORMULA_CONTRACT_INVALID_REASON_CODE,
    FORMULA_CONTRACT_METADATA_SCHEMA_VERSION,
    FORMULA_CONTRACT_MISSING_REASON_CODE,
    is_invalid_formula_contract_metadata_marker,
    metadata_failure_code,
    metadata_safe_text,
    snapshot_formula_metadata,
)
from .graph_port_contracts import (
    GRAPH_PORT_CONTRACT_LIMITS,
    canonical_serialize,
    normalize_formula_contract,
)
from .safe_formula_ids import SAFE_FORMULA_IDS

__all__ = [
    "FORMULA_CONTRACT_CATALOG_INTEGRITY_CODES",
    "FORMULA_CONTRACT_CATALOG_INVALID_REASON_CODE",
    "FORMULA_CONTRACT_CATALOG_SCHEMA_VERSION",
    "FORMULA_CONTRACT_INCOMPLETE_REASON_CODES",
    "FORMULA_CONTRACT_METADATA_SCHEMA_VERSION",
    "FORMULA_CONTRACT_STATUSES",
    "build_formula_contract_catalog",
    "build_formula_contract_census",
    "census_formula_contracts",
    "enumerate_formula_contracts",
    "formula_contract_catalog",
    "formula_contract_catalog_diagnostics",
    "formula_contract_census",
    "get_formula_contract",
    "list_formula_contracts",
]

FORMULA_CONTRACT_STATUSES = ["complete", "incomplete", "invalid"]

_DIAGNOSTIC_MESSAGES = {
    "catalog-input-boundary": "formula contract catalog input was rejected at the package-owned boundary.",
    "catalog-input-limit": "formula contract catalog input exceeds package-owned boundary limits.",
    "catalog-safe-id-invalid": "safe formula ID census input is invalid.",
    "catalog-safe-id-duplicate": "safe formula ID census contains a duplicate ID.",
    "catalog-definition-invalid": "formula definition census input is invalid.",
    "catalog-definition-duplicate": "formula definition census contains a duplicate ID.",
    "catalog-definition-conflict": "duplicate formula definitions disagree on catalog semantics.",
    "catalog-definition-missing": "safe formula ID has no corresponding formula definition.",
    "catalog-definition-unexpected": "formula definition is outside the safe formula ID census.",
    "catalog-record-invalid": "formula contract catalog contains an invalid record.",
    "formula-definition-boundary": "formula definition metadata could not be detached safely.",
    "contract-metadata-invalid": "formula-owned contract metadata is invalid.",
    "contract-metadata-limit": "formula-owned contract metadata exceeds package-owned boundary limits.",
    "contract-metadata-missing": "formula-owned contract metadata is not authored yet.",
}

_INTEGRITY_CODES = [
    "catalog-input-boundary",
    "catalog-input-limit",
    "catalog-safe-id-invalid",
    "catalog-safe-id-duplicate",
    "catalog-definition-invalid",
    "catalog-definition-duplicate",
    "catalog-definition-conflict",
    "catalog-definition-missing",
    "catalog-definition-unexpected",
    "catalog-record-invalid",
]
_OPTION_KEYS = ["formulaIds", "safeFormulaIds", "definitions", "formulaDefinitions"]
_MAX_ARRAY_LENGTH = GRAPH_PORT_CONTRACT_LIMITS["maxArrayLength"]
_MAX_DIAGNOSTICS = GRAPH_PORT_CONTRACT_LIMITS["maxDiagnostics"]
_MAX_DIAGNOSTIC_LENGTH = GRAPH_PORT_CONTRACT_LIMITS["maxDiagnosticLength"]

# A property JavaScript reads as ``undefined`` (absent), as opposed to ``null`` (``None``).
_UNDEF = object()


def _u16key(text: str) -> bytes:
    return text.encode("utf-16-be", "surrogatepass")


def _compare_strings(left: Any, right: Any) -> int:
    if isinstance(left, str) and isinstance(right, str):
        left, right = _u16key(left), _u16key(right)
    return -1 if left < right else 1 if left > right else 0


def _sorted_copy(values: list[Any], compare: Any = _compare_strings) -> list[Any]:
    return sorted(values, key=functools.cmp_to_key(compare))


def _array_values(raw: Any) -> dict[str, Any]:
    if not isinstance(raw, list):
        return {"ok": False, "code": "boundary", "value": []}
    if len(raw) > _MAX_ARRAY_LENGTH:
        return {"ok": False, "code": "limit", "value": []}
    return {"ok": True, "code": None, "value": list(raw)}


def _diagnostic(code: str, path: Any = None) -> dict[str, Any]:
    known = code if code in _DIAGNOSTIC_MESSAGES else "catalog-input-boundary"
    result = {"code": known, "severity": "error", "message": _DIAGNOSTIC_MESSAGES[known]}
    if path is not None:
        result["path"] = path[:_MAX_DIAGNOSTIC_LENGTH] if isinstance(path, str) else "?"
    return result


def _path_text(item: dict[str, Any]) -> str:
    path = item.get("path")
    return path if isinstance(path, str) else ""


def _dedupe_diagnostics(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def compare(left: dict[str, Any], right: dict[str, Any]) -> int:
        order = _compare_strings(_path_text(left), _path_text(right))
        if order != 0:
            return order
        order = _compare_strings(left.get("code"), right.get("code"))
        if order != 0:
            return order
        return _compare_strings(left.get("message"), right.get("message"))

    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in _sorted_copy(items, compare):
        if len(result) >= _MAX_DIAGNOSTICS:
            break
        path = item.get("path")
        key = f"{item.get('code')} {'' if path is None else path} {item.get('message')}"
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def _codes_from_diagnostics(diagnostics: list[dict[str, Any]]) -> list[str]:
    codes: list[str] = []
    seen: set[str] = set()
    for item in diagnostics:
        code = item.get("code")
        if isinstance(code, str) and code not in seen:
            seen.add(code)
            codes.append(code)
    return _sorted_copy(codes)


def _read_options(options: Any) -> dict[str, Any]:
    result: dict[str, Any] = {
        "ok": True,
        "formulaIds": _UNDEF,
        "definitions": _UNDEF,
        "diagnostics": [],
    }
    if options is None:
        return result
    if not isinstance(options, dict):
        result["ok"] = False
        result["diagnostics"].append(_diagnostic("catalog-input-boundary", "options"))
        return result
    for key in _OPTION_KEYS:
        if key not in options:
            continue
        if key in ("formulaIds", "safeFormulaIds"):
            if result["formulaIds"] is _UNDEF:
                result["formulaIds"] = options[key]
        elif result["definitions"] is _UNDEF:
            result["definitions"] = options[key]
    return result


def _read_safe_ids(raw: Any, diagnostics: list[dict[str, Any]]) -> list[str]:
    source = SAFE_FORMULA_IDS if raw is _UNDEF else raw
    values = _array_values(source)
    if not values["ok"]:
        diagnostics.append(_diagnostic(
            "catalog-input-limit" if values["code"] == "limit" else "catalog-safe-id-invalid",
            "formulaIds",
        ))
        return []
    ids: list[str] = []
    for item in values["value"]:
        if not metadata_safe_text(item):
            diagnostics.append(_diagnostic("catalog-safe-id-invalid", "formulaIds"))
            continue
        ids.append(item)
    ordered = _sorted_copy(ids)
    for index in range(1, len(ordered)):
        if ordered[index] == ordered[index - 1]:
            diagnostics.append(_diagnostic("catalog-safe-id-duplicate", "formulaIds"))
    return [item for index, item in enumerate(ordered) if index == 0 or item != ordered[index - 1]]


def _read_definitions(raw: Any, diagnostics: list[dict[str, Any]]) -> list[Any]:
    source = _read_safe_formula_definitions() if raw is _UNDEF else raw
    values = _array_values(source)
    if not values["ok"]:
        diagnostics.append(_diagnostic(
            "catalog-input-limit" if values["code"] == "limit" else "catalog-definition-invalid",
            "definitions",
        ))
        return []
    return values["value"]


def _source_candidate(definition: Any) -> dict[str, Any]:
    if not isinstance(definition, dict):
        return {"ok": False, "id": None, "invalidCode": "formula-definition-boundary"}
    formula_id = definition.get("id", _UNDEF)
    if not metadata_safe_text(None if formula_id is _UNDEF else formula_id):
        return {"ok": False, "id": None, "invalidCode": "catalog-definition-invalid"}
    metadata: dict[str, Any] = {"kind": "missing", "value": None, "code": None}
    if "contract" in definition:
        contract = definition["contract"]
        if is_invalid_formula_contract_metadata_marker(contract):
            metadata = {"kind": "invalid", "value": None, "code": FORMULA_CONTRACT_INVALID_REASON_CODE}
        else:
            cloned = snapshot_formula_metadata(contract)
            if not cloned.get("ok"):
                metadata = {"kind": "invalid", "value": None, "code": metadata_failure_code(cloned.get("code"))}
            else:
                metadata = {"kind": "valid", "value": cloned["value"], "code": None}
    return {
        "ok": True,
        "id": formula_id,
        "invalidCode": None,
        "inputs": definition.get("inputs", _UNDEF),
        "outputs": definition.get("outputs", _UNDEF),
        "metadata": metadata,
    }


def _build_raw_contract(candidate: dict[str, Any]) -> dict[str, Any]:
    raw: dict[str, Any] = {"id": candidate["id"]}
    if candidate["inputs"] is not _UNDEF:
        raw["inputs"] = candidate["inputs"]
    if candidate["outputs"] is not _UNDEF:
        raw["outputs"] = candidate["outputs"]
    if candidate["metadata"]["kind"] == "valid":
        metadata = candidate["metadata"]["value"]
        raw["schemaVersion"] = FORMULA_CONTRACT_METADATA_SCHEMA_VERSION
        raw["completeness"] = "complete" if metadata.get("status") == "complete" else "partial"
        raw["status"] = "active"
        if "inputGroups" in metadata:
            raw["inputGroups"] = metadata["inputGroups"]
    else:
        raw["completeness"] = "partial"
        raw["status"] = "unknown"
    return raw


def _custom_diagnostics_for_candidate(candidate: dict[str, Any]) -> list[dict[str, Any]]:
    if candidate["ok"]:
        return []
    if candidate["invalidCode"] == "catalog-definition-missing":
        return [_diagnostic("catalog-definition-missing", "definition")]
    return [_diagnostic(
        "catalog-definition-invalid"
        if candidate["invalidCode"] == "catalog-definition-invalid"
        else "formula-definition-boundary",
        "definition",
    )]


def _make_record(candidate: dict[str, Any]) -> dict[str, Any]:
    status = "invalid"
    complete = False
    contract = None
    fingerprint = None
    diagnostics = _custom_diagnostics_for_candidate(candidate)
    reason_codes: list[Any] = []

    metadata = candidate.get("metadata")
    if not candidate["ok"]:
        reason_codes.append(candidate["invalidCode"])
    elif metadata["kind"] == "missing":
        status = "incomplete"
        reason_codes.append(FORMULA_CONTRACT_MISSING_REASON_CODE)
        diagnostics.append(_diagnostic("contract-metadata-missing", "contract"))
    elif metadata["kind"] == "invalid":
        reason_codes.append(metadata["code"])
        diagnostics.append(_diagnostic(
            "contract-metadata-limit" if metadata["code"] == "contract-metadata-limit" else "contract-metadata-invalid",
            "contract",
        ))
    elif metadata["value"].get("status") == "incomplete":
        reason_codes.append(metadata["value"].get("reasonCode"))

    if candidate["ok"] and metadata["kind"] != "invalid":
        normalized = normalize_formula_contract(_build_raw_contract(candidate))
        if normalized["ok"]:
            contract = normalized["value"]
            fingerprint = contract["fingerprint"]
            if metadata["kind"] == "valid" and metadata["value"].get("status") == "complete":
                status = "complete"
                complete = True
            else:
                status = "incomplete"
        else:
            status = "invalid"
        diagnostics.extend(normalized["diagnostics"])

    bounded_diagnostics = _dedupe_diagnostics(diagnostics)
    bounded_reasons: list[str] = []
    reason_set: set[str] = set()
    for code in reason_codes:
        if isinstance(code, str) and code not in reason_set:
            reason_set.add(code)
            bounded_reasons.append(code)
    for code in _codes_from_diagnostics(bounded_diagnostics):
        if code not in reason_set:
            reason_set.add(code)
            bounded_reasons.append(code)
    return {
        "formulaId": candidate["id"],
        "status": status,
        "complete": complete,
        "contract": contract,
        "fingerprint": fingerprint,
        "diagnostics": bounded_diagnostics,
        "reasonCodes": _sorted_copy(bounded_reasons),
    }


def _make_duplicate_conflict_record(formula_id: str) -> dict[str, Any]:
    return {
        "formulaId": formula_id,
        "status": "invalid",
        "complete": False,
        "contract": None,
        "fingerprint": None,
        "diagnostics": _dedupe_diagnostics([_diagnostic("catalog-definition-conflict", "definition")]),
        "reasonCodes": ["catalog-definition-conflict"],
    }


def _record_semantic_key(record: dict[str, Any]) -> str:
    return canonical_serialize(record)


def _build_result(options: Any) -> dict[str, Any]:
    parsed = _read_options(options)
    diagnostics: list[dict[str, Any]] = list(parsed["diagnostics"])
    safe_ids = _read_safe_ids(parsed["formulaIds"], diagnostics)
    definitions = _read_definitions(parsed["definitions"], diagnostics)
    safe_id_set = set(safe_ids)

    candidates_by_id: dict[str, list[dict[str, Any]]] = {}
    for definition in definitions:
        candidate = _source_candidate(definition)
        if not candidate["ok"] or candidate["id"] not in safe_id_set:
            if candidate["ok"] and candidate["id"] is not None:
                diagnostics.append(_diagnostic("catalog-definition-unexpected", "definitions"))
            else:
                diagnostics.append(_diagnostic("catalog-definition-invalid", "definitions"))
            continue
        candidates_by_id.setdefault(candidate["id"], []).append(candidate)

    records: list[dict[str, Any]] = []
    for formula_id in safe_ids:
        candidates = candidates_by_id.get(formula_id)
        if not candidates:
            diagnostics.append(_diagnostic("catalog-definition-missing", "definitions"))
            records.append(_make_record({
                "ok": False,
                "id": formula_id,
                "invalidCode": "catalog-definition-missing",
            }))
            continue
        candidate_records = [_make_record(candidate) for candidate in candidates]
        ordered = _sorted_copy(
            candidate_records,
            lambda left, right: _compare_strings(_record_semantic_key(left), _record_semantic_key(right)),
        )
        duplicate_conflict = False
        if len(ordered) > 1:
            diagnostics.append(_diagnostic("catalog-definition-duplicate", "definitions"))
            first_key = _record_semantic_key(ordered[0])
            for other in ordered[1:]:
                if _record_semantic_key(other) != first_key:
                    duplicate_conflict = True
        if duplicate_conflict:
            diagnostics.append(_diagnostic("catalog-definition-conflict", "definitions"))
            records.append(_make_duplicate_conflict_record(formula_id))
        else:
            records.append(ordered[0])

    # A safe ID always produces exactly one record; an invalid record is also promoted to a
    # result-level integrity diagnostic.
    ordered_records = _sorted_copy(
        records, lambda left, right: _compare_strings(left["formulaId"], right["formulaId"])
    )
    has_invalid_record = any(record["status"] == "invalid" for record in ordered_records)
    if has_invalid_record:
        diagnostics.append(_diagnostic("catalog-record-invalid", "records"))
    ordered_diagnostics = _dedupe_diagnostics(diagnostics)
    return {
        "records": ordered_records,
        "diagnostics": ordered_diagnostics,
        "integrityOk": len(ordered_diagnostics) == 0 and not has_invalid_record,
    }


def _build_census(result: dict[str, Any]) -> dict[str, Any]:
    complete = incomplete = invalid = 0
    reasons: list[str] = []
    reason_set: set[str] = set()
    for record in result["records"]:
        if record["status"] == "complete":
            complete += 1
        elif record["status"] == "incomplete":
            incomplete += 1
        else:
            invalid += 1
        for code in record["reasonCodes"]:
            if code not in reason_set:
                reason_set.add(code)
                reasons.append(code)
    return {
        "total": len(result["records"]),
        "complete": complete,
        "incomplete": incomplete,
        "invalid": invalid,
        "strictAvailable": complete,
        "integrityOk": result["integrityOk"],
        "diagnostics": result["diagnostics"],
        "reasonCodes": _sorted_copy(reasons),
    }


_DEFAULT_RESULT = _build_result(None)
_DEFAULT_CENSUS = _build_census(_DEFAULT_RESULT)

formula_contract_catalog: list[dict[str, Any]] = _DEFAULT_RESULT["records"]
formula_contract_catalog_diagnostics: list[dict[str, Any]] = _DEFAULT_RESULT["diagnostics"]
formula_contract_census: dict[str, Any] = _DEFAULT_CENSUS


def build_formula_contract_catalog(options: Any = None) -> dict[str, Any]:
    return _DEFAULT_RESULT if options is None else _build_result(options)


def enumerate_formula_contracts(options: Any = None) -> list[dict[str, Any]]:
    return formula_contract_catalog if options is None else _build_result(options)["records"]


list_formula_contracts = enumerate_formula_contracts


def get_formula_contract(formula_id: Any) -> dict[str, Any] | None:
    if not isinstance(formula_id, str):
        return None
    for record in formula_contract_catalog:
        if record["formulaId"] == formula_id:
            return record
    return None


def census_formula_contracts(options: Any = None) -> dict[str, Any]:
    return formula_contract_census if options is None else _build_census(_build_result(options))


build_formula_contract_census = census_formula_contracts

FORMULA_CONTRACT_CATALOG_SCHEMA_VERSION = "fa.calc.formula-contract-catalog.v1"
FORMULA_CONTRACT_CATALOG_INTEGRITY_CODES = _INTEGRITY_CODES
FORMULA_CONTRACT_CATALOG_INVALID_REASON_CODE = FORMULA_CONTRACT_INVALID_REASON_CODE
