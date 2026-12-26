"""JSON-schema documents for the calculation contracts (port of ``schemas.js``).

The documents are plain dicts with the same keys, values and key order as the JavaScript
originals. They are shared, read-only definitions: copy before changing.
"""

from __future__ import annotations

from typing import Any

_DRAFT_2020_12 = "https://json-schema.org/draft/2020-12/schema"
_HASH_PATTERN = "^[0-9a-f]{64}$"
_VERSION_PATTERN = "^\\d+\\.\\d+\\.\\d+$"
_NON_EMPTY: dict[str, Any] = {"type": "string", "minLength": 1}
_NULLABLE_STRING: dict[str, Any] = {"type": ["string", "null"]}
_STATUSES = ["pass", "warning", "fail", "unknown", "error", "info", "idle"]

_extension_schema: dict[str, Any] = {
    "type": "object",
    "description": "Namespaced, non-authoritative extension payload.",
    "additionalProperties": False,
    "patternProperties": {
        "^x-[A-Za-z0-9_.:-]+$": {},
    },
    "properties": {
        "x-fa": {
            "type": "object",
            "description": "Package-owned non-authoritative extension payload.",
            "additionalProperties": True,
        },
    },
}

_authority_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["kind", "immutableSuccessor", "notice"],
    "properties": {
        "kind": {"const": "compatibility-projection"},
        "immutableSuccessor": {"const": "future-immutable-projection"},
        "notice": _NON_EMPTY,
        "extensions": _extension_schema,
    },
}

# These are explicit compatibility fields emitted by the existing quantity/value
# modules. New non-authoritative fields belong under the namespaced extensions key.
_value_metadata_properties: dict[str, Any] = {
    "source": _NULLABLE_STRING,
    "evidence": _NULLABLE_STRING,
    "confidence": {"type": ["number", "null"], "minimum": 0, "maximum": 1},
    "assumptionId": _NULLABLE_STRING,
    "policyId": _NULLABLE_STRING,
    "observationId": _NULLABLE_STRING,
    "propertyId": _NULLABLE_STRING,
    "itemId": _NULLABLE_STRING,
    "subjectId": _NULLABLE_STRING,
    "condition": {"type": ["object", "null"]},
    "catalogVersion": {"type": ["number", "null"]},
    "publishedCatalogVersion": {"type": ["integer", "null"], "minimum": 1},
    "sourceReferenceId": _NULLABLE_STRING,
    "formulaId": _NULLABLE_STRING,
    "derivationId": _NULLABLE_STRING,
    "policyVersion": _NULLABLE_STRING,
    "sourcePaths": {"type": ["array", "null"], "items": {"type": "string"}},
    "sourcePackSchema": _NULLABLE_STRING,
    "sourcePackId": _NULLABLE_STRING,
    "sourcePackVersion": _NULLABLE_STRING,
    "sourcePackHash": {"type": ["string", "null"], "pattern": _HASH_PATTERN},
    "sourcePackReference": _NULLABLE_STRING,
    "policyPath": _NULLABLE_STRING,
    "policyValue": {},
    "policyUnit": _NULLABLE_STRING,
    "unitSource": _NULLABLE_STRING,
    "unitSystemVersion": _NULLABLE_STRING,
    "label": _NULLABLE_STRING,
    "curveBased": {"type": ["boolean", "null"]},
    "estimate": {"type": ["boolean", "null"]},
}

quantity_value_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["type", "kind", "value", "unit"],
    "properties": {
        "type": {"const": "quantity"},
        "kind": _NON_EMPTY,
        "value": {"type": "number"},
        "unit": _NON_EMPTY,
        "displayUnit": _NON_EMPTY,
        "displayProfileId": _NULLABLE_STRING,
        "submittedUnitToken": _NULLABLE_STRING,
        "normalizedInputUnit": _NULLABLE_STRING,
        "pressureReference": {
            "type": ["string", "null"],
            "enum": ["gauge", "absolute", "differential", None],
        },
        **_value_metadata_properties,
        "extensions": _extension_schema,
    },
}

scalar_value_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["type", "value"],
    "properties": {
        "type": {"enum": ["number", "text", "boolean"]},
        "value": {},
        **_value_metadata_properties,
        "extensions": _extension_schema,
    },
    "oneOf": [
        {"properties": {"type": {"const": "number"}, "value": {"type": "number"}}},
        {"properties": {"type": {"const": "text"}, "value": {"type": "string"}}},
        {"properties": {"type": {"const": "boolean"}, "value": {"type": "boolean"}}},
    ],
}

object_value_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["type", "value"],
    "properties": {
        "type": {"const": "object"},
        "value": {"type": ["object", "array", "string", "number", "boolean", "null"]},
        **_value_metadata_properties,
        "extensions": _extension_schema,
    },
}

candidate_set_value_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["type", "candidates", "selectedId"],
    "properties": {
        "type": {"const": "candidateSet"},
        "candidates": {"type": "array", "items": {"type": "object"}},
        "selectedId": {"type": ["string", "null"]},
        **_value_metadata_properties,
        "extensions": _extension_schema,
    },
}

# Validation values deliberately use a non-recursive measured-value union. Validation
# nesting is not part of the v1 contract, and raw/untyped objects are not accepted.
validation_measured_value_schema: dict[str, Any] = {
    "anyOf": [
        quantity_value_schema,
        scalar_value_schema,
        object_value_schema,
        candidate_set_value_schema,
        {"type": "null"},
    ],
}

validation_value_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["type", "id", "title", "status", "message", "sourceIds"],
    "properties": {
        "type": {"const": "validation"},
        "id": _NON_EMPTY,
        "title": _NON_EMPTY,
        "status": {"enum": list(_STATUSES)},
        "required": validation_measured_value_schema,
        "available": validation_measured_value_schema,
        "margin": {"type": ["number", "string", "null"]},
        "message": {"type": "string"},
        "sourceIds": {"type": "array", "items": {"type": "string"}, "uniqueItems": True},
        "extensions": _extension_schema,
    },
}

validation_list_value_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["type", "items"],
    "properties": {
        "type": {"const": "validationList"},
        "items": {"type": "array", "items": validation_value_schema},
        **_value_metadata_properties,
        "extensions": _extension_schema,
    },
}

calculation_value_schema: dict[str, Any] = {
    "anyOf": [
        quantity_value_schema,
        scalar_value_schema,
        object_value_schema,
        candidate_set_value_schema,
        validation_value_schema,
        validation_list_value_schema,
    ],
}

_input_value_schema: dict[str, Any] = {
    "anyOf": [
        quantity_value_schema,
        scalar_value_schema,
        object_value_schema,
        {"type": ["string", "number", "boolean", "null"]},
    ],
}

_input_map_schema: dict[str, Any] = {
    "type": "object",
    "patternProperties": {
        "^[A-Za-z0-9_.:-]+$": _input_value_schema,
    },
    "additionalProperties": False,
}

_output_map_schema: dict[str, Any] = {
    "type": "object",
    "patternProperties": {
        "^[A-Za-z0-9_.:-]+$": calculation_value_schema,
    },
    "additionalProperties": False,
}

_source_pack_selection_value_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["schemaVersion", "id", "version"],
    "properties": {
        "schemaVersion": {"const": "fa.calc.source-pack-selection.v1"},
        "id": _NON_EMPTY,
        "version": {"type": "string", "pattern": _VERSION_PATTERN},
        "hash": {"type": ["string", "null"], "pattern": _HASH_PATTERN},
        "qualification": {
            "type": ["string", "null"],
            "enum": ["indicative", "sizing", "selection", "release", None],
        },
        "canonicalComponentType": {"type": ["string", "null"]},
        "extensions": _extension_schema,
    },
}

_behavior_identity_value_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "schemaVersion",
        "executionMode",
        "definitionId",
        "behaviorDefinitionHash",
        "authority",
    ],
    "properties": {
        "schemaVersion": {"const": "fa.calc.behavior-identity.v1"},
        "executionMode": {"enum": ["formula-graph", "solver-backed", "unresolved"]},
        "definitionId": _NON_EMPTY,
        "templateId": _NULLABLE_STRING,
        "templateVersion": _NULLABLE_STRING,
        "formulaIds": {"type": "array", "items": _NON_EMPTY, "uniqueItems": True},
        "executorId": _NULLABLE_STRING,
        "executorVersion": _NULLABLE_STRING,
        "behaviorDefinitionHash": {"type": "string", "pattern": _HASH_PATTERN},
        "authority": _authority_schema,
        "extensions": _extension_schema,
    },
}

_evidence_row_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["name"],
    "properties": {
        "name": _NON_EMPTY,
        "expected": {},
        "type": _NON_EMPTY,
        "kind": _NULLABLE_STRING,
        "value": {},
        "unit": _NULLABLE_STRING,
        "canonicalValue": {"type": ["number", "null"]},
        "canonicalUnit": _NULLABLE_STRING,
        "text": {"type": "string"},
        "source": _NULLABLE_STRING,
        "evidence": _NULLABLE_STRING,
        "confidence": {"type": ["number", "null"], "minimum": 0, "maximum": 1},
        "assumptionId": _NULLABLE_STRING,
        "extensions": _extension_schema,
    },
}

_evidence_step_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "label": _NON_EMPTY,
        "expression": {"type": "string"},
        "value": {},
        "unit": _NULLABLE_STRING,
        "text": {"type": ["string", "null"]},
        "extensions": _extension_schema,
    },
}

_verification_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "status": _NULLABLE_STRING,
        "level": _NULLABLE_STRING,
        "method": _NULLABLE_STRING,
        "sourceLocators": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "required": ["sourceId", "locator"],
                "properties": {
                    "sourceId": _NON_EMPTY,
                    "locator": _NON_EMPTY,
                    "extensions": _extension_schema,
                },
            },
        },
        "applicability": {"type": "array", "items": {"type": "string"}},
        "limitations": {"type": "array", "items": {"type": "string"}},
        "goldenTests": {"type": "array", "items": {"type": "string"}},
        "extensions": _extension_schema,
    },
}

_evidence_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["schemaVersion", "definitionId", "substitutions", "steps", "results", "notes"],
    "properties": {
        "schemaVersion": {"const": "fa.calc.calculation-evidence.v1"},
        "definitionId": _NON_EMPTY,
        "title": _NULLABLE_STRING,
        "equation": {"type": ["string", "null"]},
        "substitutions": {"type": "array", "items": _evidence_row_schema},
        "numericExpression": {"type": ["string", "null"]},
        "steps": {"type": "array", "items": _evidence_step_schema},
        "results": {"type": "array", "items": _evidence_row_schema},
        "notes": {"type": "array", "items": {"type": "string"}},
        "answerLevel": {
            "type": ["string", "null"],
            "enum": ["indicative", "sizing", "selection", "release", None],
        },
        "verification": {"anyOf": [_verification_schema, {"type": "null"}]},
        "extensions": _extension_schema,
    },
}

_validation_item_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["id", "title", "status", "message", "sourceIds"],
    "properties": {
        "id": _NON_EMPTY,
        "title": _NON_EMPTY,
        "status": {"enum": list(_STATUSES)},
        "required": validation_measured_value_schema,
        "available": validation_measured_value_schema,
        "margin": {"type": ["number", "string", "null"]},
        "message": {"type": "string"},
        "sourceIds": {"type": "array", "items": {"type": "string"}, "uniqueItems": True},
        "extensions": _extension_schema,
    },
}

_projection_fields: dict[str, Any] = {
    "projectionStatus": {"const": "compatibility"},
    "authority": _authority_schema,
    "extensions": _extension_schema,
}

_calculation_projection_value_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": [
        "schemaVersion",
        "projectionStatus",
        "definitionId",
        "status",
        "inputs",
        "outputs",
        "evidence",
        "authority",
    ],
    "properties": {
        "schemaVersion": {"const": "fa.calc.calculation-projection.v1"},
        **_projection_fields,
        "definitionId": _NON_EMPTY,
        "title": _NULLABLE_STRING,
        "status": {"enum": list(_STATUSES)},
        "inputs": _input_map_schema,
        "outputs": _output_map_schema,
        "evidence": {"anyOf": [_evidence_schema, {"type": "null"}]},
    },
}

_validation_projection_value_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["schemaVersion", "projectionStatus", "status", "items", "summary", "authority"],
    "properties": {
        "schemaVersion": {"const": "fa.calc.validation-projection.v1"},
        **_projection_fields,
        "status": {"enum": list(_STATUSES)},
        "items": {"type": "array", "items": _validation_item_schema},
        "summary": {
            "type": "object",
            "additionalProperties": False,
            "required": ["total", "pass", "warning", "fail", "unknown", "error", "info", "idle"],
            "properties": {
                "total": {"type": "integer", "minimum": 0},
                "pass": {"type": "integer", "minimum": 0},
                "warning": {"type": "integer", "minimum": 0},
                "fail": {"type": "integer", "minimum": 0},
                "unknown": {"type": "integer", "minimum": 0},
                "error": {"type": "integer", "minimum": 0},
                "info": {"type": "integer", "minimum": 0},
                "idle": {"type": "integer", "minimum": 0},
                "extensions": _extension_schema,
            },
        },
        "extensions": _extension_schema,
    },
}

_replay_metadata_value_schema: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "required": ["schemaVersion", "replayable", "engine", "inputHash", "recordedAt", "authority"],
    "properties": {
        "schemaVersion": {"const": "fa.calc.replay-metadata.v1"},
        "replayable": {"type": "boolean"},
        "engine": {
            "type": "object",
            "additionalProperties": False,
            "required": ["name", "version", "formulaPackVersion", "unitSystemVersion"],
            "properties": {
                "name": _NON_EMPTY,
                "version": {"type": "string", "pattern": _VERSION_PATTERN},
                "formulaPackVersion": _NON_EMPTY,
                "unitSystemVersion": _NON_EMPTY,
                "extensions": _extension_schema,
            },
        },
        "inputHash": {"type": "string", "pattern": _HASH_PATTERN},
        "outputHash": {"type": ["string", "null"], "pattern": _HASH_PATTERN},
        "recordedAt": {"type": "string", "format": "date-time", "minLength": 1},
        "sourcePackSelection": {"anyOf": [_source_pack_selection_value_schema, {"type": "null"}]},
        "behaviorIdentity": {"anyOf": [_behavior_identity_value_schema, {"type": "null"}]},
        "authority": _authority_schema,
        "extensions": _extension_schema,
    },
}

_calculation_request_schema_definition: dict[str, Any] = {
    "$schema": _DRAFT_2020_12,
    "$id": "fa.catalog.calculation-request.v1",
    "title": "FA Catalog Calculation Request",
    "description": (
        "Provider-free compatibility request projection; "
        "not the future immutable calculation authority."
    ),
    "x-fa": {
        "authority": "compatibility-projection",
        "futureImmutableProjection": "fa.catalog.calculation-request.immutable.v1",
    },
    "type": "object",
    "additionalProperties": False,
    "required": ["schemaVersion", "requestId", "calculation"],
    "properties": {
        "schemaVersion": {"const": "fa.catalog.calculation-request.v1"},
        "requestId": _NON_EMPTY,
        "calculation": {
            "type": "object",
            "additionalProperties": False,
            "required": ["definitionId", "inputs"],
            "properties": {
                "definitionId": _NON_EMPTY,
                "templateId": _NULLABLE_STRING,
                "inputs": _input_map_schema,
                "options": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "inputProfileId": _NULLABLE_STRING,
                        "displayProfileId": _NULLABLE_STRING,
                        "answerLevel": {"enum": ["indicative", "sizing", "selection", "release"]},
                        "strict": {"type": "boolean"},
                        "extensions": _extension_schema,
                    },
                },
                "sourcePackSelection": {
                    "anyOf": [_source_pack_selection_value_schema, {"type": "null"}]
                },
                "replayMetadata": {"anyOf": [_replay_metadata_value_schema, {"type": "null"}]},
                "extensions": _extension_schema,
            },
        },
        "metadata": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "clientRequestId": _NULLABLE_STRING,
                "correlationId": _NULLABLE_STRING,
                "submittedAt": {"type": ["string", "null"], "format": "date-time"},
                "extensions": _extension_schema,
            },
        },
        "extensions": _extension_schema,
    },
}

_calculation_result_schema_definition: dict[str, Any] = {
    "$schema": _DRAFT_2020_12,
    "$id": "fa.catalog.calculation-result.v1",
    "title": "FA Catalog Calculation Result",
    "description": (
        "Provider-free compatibility result projection; "
        "not the future immutable calculation authority."
    ),
    "x-fa": {
        "authority": "compatibility-projection",
        "futureImmutableProjection": "fa.catalog.calculation-result.immutable.v1",
    },
    "type": "object",
    "additionalProperties": False,
    "required": [
        "schemaVersion",
        "requestId",
        "status",
        "calculation",
        "validation",
        "replayMetadata",
    ],
    "properties": {
        "schemaVersion": {"const": "fa.catalog.calculation-result.v1"},
        "requestId": _NON_EMPTY,
        "status": {
            "enum": ["completed", "completed_with_warnings", "completed_with_failures", "failed"]
        },
        "calculation": _calculation_projection_value_schema,
        "validation": _validation_projection_value_schema,
        "replayMetadata": _replay_metadata_value_schema,
        "behaviorIdentity": {"anyOf": [_behavior_identity_value_schema, {"type": "null"}]},
        "sourcePackSelection": {"anyOf": [_source_pack_selection_value_schema, {"type": "null"}]},
        "metadata": {
            "type": "object",
            "additionalProperties": False,
            "properties": {
                "completedAt": {"type": ["string", "null"], "format": "date-time"},
                "durationMs": {"type": ["number", "null"], "minimum": 0},
                "extensions": _extension_schema,
            },
        },
        "extensions": _extension_schema,
    },
}

_calculation_projection_schema_definition: dict[str, Any] = {
    "$schema": _DRAFT_2020_12,
    "$id": "fa.calc.calculation-projection.v1",
    "title": "Calculation Projection",
    "description": "Compatibility projection of calculation outputs and evidence.",
    "x-fa": {
        "authority": "compatibility-projection",
        "futureImmutableProjection": "fa.calc.calculation-projection.immutable.v1",
    },
    **_calculation_projection_value_schema,
}

_validation_projection_schema_definition: dict[str, Any] = {
    "$schema": _DRAFT_2020_12,
    "$id": "fa.calc.validation-projection.v1",
    "title": "Validation Projection",
    "description": "Compatibility projection of validation status and evidence.",
    "x-fa": {
        "authority": "compatibility-projection",
        "futureImmutableProjection": "fa.calc.validation-projection.immutable.v1",
    },
    **_validation_projection_value_schema,
}

_replay_metadata_schema_definition: dict[str, Any] = {
    "$schema": _DRAFT_2020_12,
    "$id": "fa.calc.replay-metadata.v1",
    "title": "Calculation Replay Metadata",
    "description": (
        "Compatibility replay identity; "
        "it does not itself authorize release or recreate provider data."
    ),
    "x-fa": {
        "authority": "compatibility-projection",
        "futureImmutableProjection": "fa.calc.replay-metadata.immutable.v1",
    },
    **_replay_metadata_value_schema,
}

_source_pack_selection_schema_definition: dict[str, Any] = {
    "$schema": _DRAFT_2020_12,
    "$id": "fa.calc.source-pack-selection.v1",
    "title": "Source Pack Selection",
    "description": "Generic source-pack identity selection without catalog/provider semantics.",
    "x-fa": {
        "authority": "compatibility-projection",
        "futureImmutableProjection": "fa.calc.source-pack-selection.immutable.v1",
    },
    **_source_pack_selection_value_schema,
}

_behavior_identity_schema_definition: dict[str, Any] = {
    "$schema": _DRAFT_2020_12,
    "$id": "fa.calc.behavior-identity.v1",
    "title": "Calculation Behavior Identity",
    "description": (
        "Provider-free behavior identity projection; "
        "current template/solver authority is intentionally deferred."
    ),
    "x-fa": {
        "authority": "compatibility-projection",
        "futureImmutableProjection": "fa.calc.behavior-identity.immutable.v1",
    },
    **_behavior_identity_value_schema,
}

calculation_request_schema = _calculation_request_schema_definition
calculation_result_schema = _calculation_result_schema_definition
calculation_projection_schema = _calculation_projection_schema_definition
validation_projection_schema = _validation_projection_schema_definition
replay_metadata_schema = _replay_metadata_schema_definition
source_pack_selection_schema = _source_pack_selection_schema_definition
behavior_identity_schema = _behavior_identity_schema_definition

calculation_schemas: dict[str, dict[str, Any]] = {
    "fa.catalog.calculation-request.v1": calculation_request_schema,
    "fa.catalog.calculation-result.v1": calculation_result_schema,
    "fa.calc.calculation-projection.v1": calculation_projection_schema,
    "fa.calc.validation-projection.v1": validation_projection_schema,
    "fa.calc.replay-metadata.v1": replay_metadata_schema,
    "fa.calc.source-pack-selection.v1": source_pack_selection_schema,
    "fa.calc.behavior-identity.v1": behavior_identity_schema,
}

CALCULATION_SCHEMA_DRAFT = _DRAFT_2020_12
CALCULATION_PROJECTION_AUTHORITY: dict[str, str] = {
    "kind": "compatibility-projection",
    "immutableSuccessor": "future-immutable-projection",
    "notice": "Compatibility projection; immutable authority is deferred.",
}
