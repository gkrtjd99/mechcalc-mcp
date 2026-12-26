"""Deterministic mechanical design calculations, with the inputs and sources behind each number.

    >>> import mechcalc
    >>> given = {"source": "user_message"}
    >>> result = mechcalc.evaluate("ballscrew.load-torque.v2", {
    ...     "resistingForce": {"value": 300, "unit": "N", **given},
    ...     "lead": {"value": 10, "unit": "mm", **given},
    ...     "efficiency": {"value": 0.9, "unit": "1", "source": "explicit_assumption",
    ...                    "assumption": "typical ball screw"},
    ... })
    >>> result["artifact"]["outputs"]["loadTorque"]["value"]  # N·m
    0.5305164769729844

``evaluate`` runs one formula, ``evaluate_chain`` several where outputs feed later inputs,
``search`` finds formulas by keyword and ``convert`` converts units. ``mechcalc-mcp`` (or
``python -m mechcalc``) serves the same calculations to a language model over MCP.
"""

from .catalog import search
from .engine import (
    ENGINE_VERSION,
    FORMULA_PACK_VERSION,
    convert,
    describe,
    evaluate,
    evaluate_chain,
    formulas,
    get_formula,
)

__version__ = ENGINE_VERSION
__all__ = [
    "ENGINE_VERSION",
    "FORMULA_PACK_VERSION",
    "convert",
    "describe",
    "evaluate",
    "evaluate_chain",
    "formulas",
    "get_formula",
    "search",
]
