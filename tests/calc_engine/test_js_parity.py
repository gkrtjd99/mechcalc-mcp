"""Replay calls recorded from the original JavaScript kernel against the Python port.

Golden files live in ``tests/fixtures/calc_engine_golden``. They were recorded from the
original JavaScript engine, which is not part of this repository. Each record is ``{"m": module, "f": function, "a": args, "r": result}`` or
``{..., "t": {"name", "message"}}`` for a thrown error.

Narrow a run with environment variables:
  CALC_PARITY_FN=<js function name>        only that function
  CALC_PARITY_FORMULA=<formula id prefix>  only matching formula ids (module ``formula``)
  CALC_PARITY_SHOW=<n>                     print the first n mismatches in full (default 12)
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

GOLDEN = Path(__file__).resolve().parents[1] / "fixtures" / "calc_engine_golden"
PACKAGE = "mechcalc"
MODULES = sorted(path.name.removesuffix(".jsonl.gz") for path in GOLDEN.glob("*.jsonl.gz"))
FORMULA_MODULES = [
    "motion", "mechanics", "ballscrew", "transmission", "servo", "servo_curve", "bearing",
    "pneumatic", "vacuum", "structure", "optics", "electrical", "misc", "inverse",
    "common_geometry", "common_fluid", "common_mechanics", "common_fasteners", "common_pressure",
    "handbook_heat", "handbook_force", "motorizer_inertia", "handbook_limits",
    "handbook_angular_timing", "handbook_linear_friction", "motorizer_angular_segment",
    "motorizer_shape_mass", "handbook_nusselt", "handbook_fastener_count", "handbook_asme_pressure",
    "handbook_asme_hemispherical_thickness", "handbook_restriction_flow",
    "handbook_rotary_acceleration", "motorizer_affinity", "motorizer_linear_segment",
]  # fmt: skip
MISSING = object()
REL_TOL = 1e-11


def snake(name: str) -> str:
    name = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", name)
    name = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", name)
    return name.lower()


def _number(tag: str) -> float:
    return {"NaN": math.nan, "Infinity": math.inf, "-Infinity": -math.inf, "-0": -0.0}[tag]


def _formula(formula_id: str) -> Any:
    registry = importlib.import_module(f"{PACKAGE}.kernel.core.registry")
    return registry.get_formula(formula_id)


# Functions the graph engine calls with keys explicitly set to ``undefined`` and that count
# those keys; everywhere else an ``undefined`` property is an absent key, as in JSON.
KEEP_UNDEFINED_KEYS = {("kernel.core.calculation_evidence", "buildCalculationEvidence")}
_NUMBER_IN_TEXT = re.compile(r"-?\d+(?:\.\d+)?(?:e[+-]?\d+)?")


def _same_text(expected: str, actual: str) -> bool:
    """Equal text, allowing numbers printed inside it to differ in the last digits.

    Trigonometric results differ by one unit in the last place between V8 and a host libm,
    which shows only where a formula prints a full-precision number into a trace string.
    """
    if expected == actual:
        return True
    if _NUMBER_IN_TEXT.sub("#", expected) != _NUMBER_IN_TEXT.sub("#", actual):
        return False
    pairs = zip(_NUMBER_IN_TEXT.findall(expected), _NUMBER_IN_TEXT.findall(actual), strict=True)
    return all(
        want == got or math.isclose(float(want), float(got), rel_tol=1e-9, abs_tol=0.0)
        for want, got in pairs
    )


def decode(value: Any, keep_undefined: bool = False) -> Any:
    if isinstance(value, list):
        return [decode(item, keep_undefined) for item in value]
    if isinstance(value, dict):
        if "$u" in value:
            return None
        if "$n" in value:
            return _number(value["$n"])
        if "$formula" in value:
            return _formula(value["$formula"])
        if "$map" in value:
            return {decode(key): decode(item) for key, item in value["$map"]}
        if "$set" in value:
            return {decode(item) for item in value["$set"]}
        return {
            key: decode(item, keep_undefined)
            for key, item in value.items()
            if keep_undefined or not (isinstance(item, dict) and "$u" in item)
        }
    return value


def decode_args(args: list[Any], keep_undefined: bool = False) -> list[Any]:
    while args and isinstance(args[-1], dict) and "$u" in args[-1]:
        args = args[:-1]
    return [decode(item, keep_undefined) for item in args]


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def diff(expected: Any, actual: Any, path: str = "$") -> str | None:
    """First difference between a recorded value and a Python value, or None."""
    if isinstance(expected, dict) and "$u" in expected:
        return None if actual is None or actual is MISSING else f"{path}: expected undefined, got {actual!r}"
    if actual is MISSING:
        return f"{path}: missing (expected {json.dumps(expected, ensure_ascii=False)[:120]})"
    if expected is None:
        return None if actual is None else f"{path}: expected null, got {actual!r}"
    if isinstance(expected, bool):
        return None if actual is expected else f"{path}: expected {expected}, got {actual!r}"
    if isinstance(expected, dict) and "$n" in expected:
        want = _number(expected["$n"])
        if not _is_number(actual):
            return f"{path}: expected {expected['$n']}, got {actual!r}"
        same = (want != want and actual != actual) or want == actual
        return None if same else f"{path}: expected {expected['$n']}, got {actual!r}"
    if _is_number(expected):
        if not _is_number(actual):
            return f"{path}: expected number {expected!r}, got {actual!r}"
        if expected == actual or math.isclose(expected, actual, rel_tol=REL_TOL, abs_tol=0.0):
            return None
        return f"{path}: expected {expected!r}, got {actual!r}"
    if isinstance(expected, str):
        if isinstance(actual, str) and _same_text(expected, actual):
            return None
        return f"{path}: expected {expected!r}, got {actual!r}"
    if isinstance(expected, list):
        if not isinstance(actual, (list, tuple)):
            return f"{path}: expected array, got {type(actual).__name__}"
        if len(actual) != len(expected):
            return f"{path}: expected {len(expected)} items, got {len(actual)}"
        for index, (want, got) in enumerate(zip(expected, actual, strict=True)):
            problem = diff(want, got, f"{path}[{index}]")
            if problem:
                return problem
        return None
    if isinstance(expected, dict):
        if "$formula" in expected:
            ok = isinstance(actual, dict) and actual.get("id") == expected["$formula"]
            return None if ok else f"{path}: expected formula {expected['$formula']}"
        if "$error" in expected:
            want = expected["$error"]
            name = getattr(actual, "js_name", type(actual).__name__)
            message = getattr(actual, "message", str(actual))
            ok = name == want["name"] and message == want["message"]
            return None if ok else f"{path}: expected error {want}, got {name}: {message}"
        if "$map" in expected:
            if not isinstance(actual, dict):
                return f"{path}: expected Map, got {type(actual).__name__}"
            pairs = [(decode(key), item) for key, item in expected["$map"]]
            if len(pairs) != len(actual):
                return f"{path}: expected Map of {len(pairs)}, got {len(actual)}"
            for key, item in pairs:
                problem = diff(item, actual.get(key, MISSING), f"{path}.get({key!r})")
                if problem:
                    return problem
            return None
        if "$set" in expected:
            if not isinstance(actual, (set, frozenset, list, tuple, dict)):
                return f"{path}: expected Set, got {type(actual).__name__}"
            want = sorted(json.dumps(item, sort_keys=True) for item in expected["$set"])
            got = sorted(json.dumps(item, sort_keys=True) for item in actual)
            return None if want == got else f"{path}: expected Set {want[:8]}, got {got[:8]}"
        if not isinstance(actual, dict):
            return f"{path}: expected object, got {type(actual).__name__}: {actual!r:.80}"
        for key, want in expected.items():
            problem = diff(want, actual.get(key, MISSING), f"{path}.{key}")
            if problem:
                return problem
        extra = [key for key in actual if key not in expected and actual[key] is not None]
        if extra:
            return f"{path}: unexpected keys {extra[:6]}"
        return None
    return f"{path}: unsupported expected value {expected!r}"


def _load(module: str) -> list[dict[str, Any]]:
    with gzip.open(GOLDEN / f"{module}.jsonl.gz", "rt", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def _load_formulas() -> None:
    for name in FORMULA_MODULES:
        importlib.import_module(f"{PACKAGE}.kernel.formulas.{name}")


def _target(module: str, function: str) -> Any:
    if module == "formula":
        return _formula(function)["calculate"]
    loaded = importlib.import_module(f"{PACKAGE}.{module}")
    return getattr(loaded, snake(function))


def _error_name(error: BaseException) -> str:
    return getattr(error, "js_name", type(error).__name__)


def check(record: dict[str, Any]) -> str | None:
    try:
        target = _target(record["m"], record["f"])
    except Exception as error:  # noqa: BLE001 - any lookup failure is a parity failure
        return f"cannot resolve {record['m']}.{record['f']}: {type(error).__name__}: {error}"
    try:
        args = decode_args(record["a"], (record["m"], record["f"]) in KEEP_UNDEFINED_KEYS)
    except Exception as error:  # noqa: BLE001
        return f"cannot decode arguments: {type(error).__name__}: {error}"
    try:
        actual = target(*args)
    except Exception as error:  # noqa: BLE001 - compared against the recorded throw
        if "t" not in record:
            return f"raised {_error_name(error)}: {getattr(error, 'message', error)}"
        want = record["t"]
        message = getattr(error, "message", str(error))
        if _error_name(error) != want["name"] or not _same_text(want["message"], str(message)):
            return (
                f"expected {want['name']}: {want['message']!r}, "
                f"raised {_error_name(error)}: {message!r}"
            )
        return None
    if "t" in record:
        return f"expected {record['t']['name']}: {record['t']['message']!r}, returned {actual!r:.160}"
    return diff(record["r"], actual)


@pytest.mark.parametrize("module", MODULES)
def test_python_port_matches_recorded_javascript_calls(module: str) -> None:
    records = _load(module)
    if module == "kernel.core.registry":
        # Registration happens once at import; replaying it would only report duplicates.
        records = [record for record in records if record["f"] != "registerFormula"]
    only_fn = os.environ.get("CALC_PARITY_FN")
    only_formula = os.environ.get("CALC_PARITY_FORMULA")
    if only_fn:
        records = [record for record in records if record["f"] == only_fn]
    if only_formula and module == "formula":
        records = [record for record in records if record["f"].startswith(only_formula)]
    if not records:
        pytest.skip("no records selected")
    _load_formulas()
    failures: list[tuple[dict[str, Any], str]] = []
    for record in records:
        problem = check(record)
        if problem:
            failures.append((record, problem))
    if failures:
        show = int(os.environ.get("CALC_PARITY_SHOW", "12"))
        by_function = Counter(record["f"] for record, _ in failures)
        lines = [
            f"{len(failures)} of {len(records)} recorded calls differ in {module}",
            "by function: " + ", ".join(f"{name} ({count})" for name, count in by_function.most_common(40)),
        ]
        for record, problem in failures[:show]:
            lines.append(f"- {record['f']}({json.dumps(record['a'], ensure_ascii=False)[:600]})\n    {problem}")
        pytest.fail("\n".join(lines), pytrace=False)


def test_runner_catalog_matches_javascript() -> None:
    """The full formula catalogue (``metadata`` and ``index`` operations)."""
    runner = importlib.import_module(f"{PACKAGE}.runner")
    with gzip.open(GOLDEN / "_runner_catalog.json.gz", "rt", encoding="utf-8") as handle:
        golden = json.load(handle)
    for op in ("metadata", "index"):
        problem = diff(golden[op], runner.dispatch({"op": op}))
        assert problem is None, f"{op}: {problem}"
