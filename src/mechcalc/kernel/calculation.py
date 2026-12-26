"""Calculation subpath facade (port of ``calculation.js``).

The calculation subpath is the same safe generic graph facade as ``graph``. It must not bypass
the package-owned formula allowlist or solver rejection boundary.
"""

from .evidence import build_calculation_evidence, evidence_value
from .graph import (
    GRAPH_BOUNDARY_LIMITS,
    GRAPH_COMPILED_PLAN_SCHEMA_VERSION,
    GRAPH_COMPILER_VERSION,
    compile_template,
    create_default_input_state,
    evaluate_graph,
    input_state_key,
    read_node_output,
    topological_order,
    validate_template,
)

__all__ = [
    "GRAPH_BOUNDARY_LIMITS",
    "GRAPH_COMPILED_PLAN_SCHEMA_VERSION",
    "GRAPH_COMPILER_VERSION",
    "build_calculation_evidence",
    "compile_template",
    "create_default_input_state",
    "evaluate_graph",
    "evidence_value",
    "input_state_key",
    "read_node_output",
    "topological_order",
    "validate_template",
]
