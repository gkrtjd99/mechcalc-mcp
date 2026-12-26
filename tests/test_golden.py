"""Replay recorded reference calls against every formula and the unit, value and check helpers.

``fixtures/golden/<module>.jsonl.gz`` holds one call per line:
``{"m": module, "f": function, "a": args, "r": result}``, or ``"t": {"name", "message"}`` in
place of ``r`` when the call must raise. Module ``formula`` calls ``calculate`` of the formula
whose id is ``f``. Encoded values: ``{"$absent": true}`` an absent argument or key,
``{"$n": "NaN" | "Infinity" | "-Infinity" | "-0"}`` a number JSON cannot hold, and
``{"$formula": id}`` a registered formula definition.

Narrow a run with environment variables:
  GOLDEN_FN=<function name>            only that function
  GOLDEN_FORMULA=<formula id prefix>   only matching formula ids (module ``formula``)
  GOLDEN_SHOW=<n>                      print the first n mismatches in full (default 12)
"""

from __future__ import annotations

import gzip
import importlib
import json
import math
import os
import re
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from mechcalc import catalog, engine
from mechcalc.registry import get_formula

GOLDEN = Path(__file__).parent / "fixtures" / "golden"
MODULES = sorted(path.name.removesuffix(".jsonl.gz") for path in GOLDEN.glob("*.jsonl.gz"))
MISSING = object()
REL_TOL = 1e-11
_NUMBER_IN_TEXT = re.compile(r"-?\d+(?:\.\d+)?(?:e[+-]?\d+)?")
_SPECIAL = {"NaN": math.nan, "Infinity": math.inf, "-Infinity": -math.inf, "-0": -0.0}


def _absent(value: Any) -> bool:
    return isinstance(value, dict) and "$absent" in value


def _same_text(expected: str, actual: str) -> bool:
    """Equal text, allowing numbers printed inside it to differ in their last digits: libm
    trigonometry and roots may round one ulp differently, which shows only where a formula
    prints a full-precision number into its calculation trace."""
    if expected == actual:
        return True
    if _NUMBER_IN_TEXT.sub("#", expected) != _NUMBER_IN_TEXT.sub("#", actual):
        return False
    pairs = zip(_NUMBER_IN_TEXT.findall(expected), _NUMBER_IN_TEXT.findall(actual), strict=True)
    return all(a == b or math.isclose(float(a), float(b), rel_tol=1e-9) for a, b in pairs)


def decode(value: Any) -> Any:
    if isinstance(value, list):
        return [decode(item) for item in value]
    if isinstance(value, dict):
        if _absent(value):
            return None
        if "$n" in value:
            return _SPECIAL[value["$n"]]
        if "$formula" in value:
            return get_formula(value["$formula"])
        return {key: decode(item) for key, item in value.items() if not _absent(item)}
    return value


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def diff(expected: Any, actual: Any, path: str = "$") -> str | None:
    """The first difference between a recorded value and a Python value, or None."""
    if _absent(expected):
        return (
            None
            if actual is None or actual is MISSING
            else f"{path}: expected absent, got {actual!r}"
        )
    if actual is MISSING:
        return f"{path}: missing (expected {json.dumps(expected, ensure_ascii=False)[:120]})"
    if expected is None or isinstance(expected, bool):
        return None if actual is expected else f"{path}: expected {expected}, got {actual!r}"
    if isinstance(expected, dict) and "$n" in expected:
        want = _SPECIAL[expected["$n"]]
        same = _is_number(actual) and ((want != want and actual != actual) or want == actual)
        return None if same else f"{path}: expected {expected['$n']}, got {actual!r}"
    if _is_number(expected):
        if _is_number(actual) and math.isclose(expected, actual, rel_tol=REL_TOL):
            return None
        return f"{path}: expected {expected!r}, got {actual!r}"
    if isinstance(expected, str):
        ok = isinstance(actual, str) and _same_text(expected, actual)
        return None if ok else f"{path}: expected {expected!r}, got {actual!r}"
    if isinstance(expected, list):
        if not isinstance(actual, (list, tuple)) or len(actual) != len(expected):
            return f"{path}: expected {len(expected)} items, got {actual!r:.120}"
        for index, (want, got) in enumerate(zip(expected, actual, strict=True)):
            if problem := diff(want, got, f"{path}[{index}]"):
                return problem
        return None
    if isinstance(expected, dict):
        if "$formula" in expected:
            ok = isinstance(actual, dict) and actual.get("id") == expected["$formula"]
            return None if ok else f"{path}: expected formula {expected['$formula']}"
        if not isinstance(actual, dict):
            return f"{path}: expected object, got {type(actual).__name__}: {actual!r:.80}"
        for key, want in expected.items():
            if problem := diff(want, actual.get(key, MISSING), f"{path}.{key}"):
                return problem
        extra = [key for key in actual if key not in expected and actual[key] is not None]
        return f"{path}: unexpected keys {extra[:6]}" if extra else None
    return f"{path}: unsupported expected value {expected!r}"


def _load(module: str) -> list[dict[str, Any]]:
    with gzip.open(GOLDEN / f"{module}.jsonl.gz", "rt", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _target(module: str, function: str) -> Any:
    if module == "formula":
        return get_formula(function)["calculate"]
    return getattr(importlib.import_module(f"mechcalc.{module}"), function)


def check(record: dict[str, Any]) -> str | None:
    try:
        target = _target(record["m"], record["f"])
    except Exception as error:  # noqa: BLE001 - any lookup failure is a mismatch
        return f"cannot resolve {record['m']}.{record['f']}: {type(error).__name__}: {error}"
    args = list(record["a"])
    while args and _absent(args[-1]):
        args.pop()
    try:
        actual = target(*[decode(item) for item in args])
    except Exception as error:  # noqa: BLE001 - compared against the recorded raise
        name, message = type(error).__name__, getattr(error, "message", str(error))
        if "t" not in record:
            return f"raised {name}: {message}"
        want = record["t"]
        if name != want["name"] or not _same_text(want["message"], str(message)):
            return f"expected {want['name']}: {want['message']!r}, raised {name}: {message!r}"
        return None
    if "t" in record:
        return (
            f"expected {record['t']['name']}: {record['t']['message']!r}, returned {actual!r:.160}"
        )
    return diff(record["r"], actual)


@pytest.mark.parametrize("module", MODULES)
def test_module_matches_recorded_calls(module: str) -> None:
    records = _load(module)
    if only_fn := os.environ.get("GOLDEN_FN"):
        records = [record for record in records if record["f"] == only_fn]
    if (only_formula := os.environ.get("GOLDEN_FORMULA")) and module == "formula":
        records = [record for record in records if record["f"].startswith(only_formula)]
    if not records:
        pytest.skip("no records selected")
    failures = [(record, problem) for record in records if (problem := check(record))]
    if failures:
        by_function = Counter(record["f"] for record, _ in failures)
        lines = [
            f"{len(failures)} of {len(records)} recorded calls differ in {module}",
            "by function: " + ", ".join(f"{name} ({n})" for name, n in by_function.most_common(40)),
        ]
        for record, problem in failures[: int(os.environ.get("GOLDEN_SHOW", "12"))]:
            lines.append(
                f"- {record['f']}({json.dumps(record['a'], ensure_ascii=False)[:600]})\n    {problem}"
            )
        pytest.fail("\n".join(lines), pytrace=False)


def test_catalog_matches_recording() -> None:
    """Every formula's description, and the one-line index the MCP resource serves."""
    with gzip.open(GOLDEN / "catalog.json.gz", "rt", encoding="utf-8") as handle:
        golden = json.load(handle)
    described = [engine.describe(formula) for formula in engine.formulas()]
    assert diff(golden["describe"], described) is None, diff(golden["describe"], described)
    assert catalog.index_lines() == golden["index"]
