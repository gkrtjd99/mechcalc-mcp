"""Replay recorded calculations and check the engine still gives the same answers.

``fixtures/baseline.json.gz`` holds about 4,600 cases: single evaluations (outputs, input
provenance and the substituted calculation trace, or the error code), searches (the ranked
formula ids), chains (evaluation order and every node's outputs) and unit conversions.

Everything must match exactly except the last bits of a float: ``math.cbrt`` and the platform
libm may round one ulp differently, so numbers are compared to a relative 1e-14.
"""

from __future__ import annotations

import gzip
import json
import math
import re
from collections import defaultdict
from pathlib import Path

import pytest

from mechcalc import catalog, engine

CASES = json.loads(gzip.open(Path(__file__).parent / "fixtures" / "baseline.json.gz", "rt").read())
BY_KIND: dict[str, list[dict]] = defaultdict(list)
for case in CASES:
    BY_KIND[case["kind"]].append(case)

OUTPUT_FIELDS = ("type", "kind", "value", "unit", "pressureReference")


def outputs_of(artifact: dict) -> dict:
    return {
        name: {key: out[key] for key in OUTPUT_FIELDS if key in out}
        if isinstance(out, dict)
        else out
        for name, out in (artifact.get("outputs") or {}).items()
    }


def same(actual, expected) -> bool:
    """Equal JSON values; floats may differ in their last few bits."""
    if isinstance(actual, bool) or isinstance(expected, bool):
        return actual is expected
    if isinstance(actual, (int, float)) and isinstance(expected, (int, float)):
        return math.isclose(actual, expected, rel_tol=1e-14, abs_tol=1e-300)
    if isinstance(actual, dict) and isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            same(actual[k], expected[k]) for k in actual
        )
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(map(same, actual, expected))
    if isinstance(actual, str) and isinstance(expected, str) and actual != expected:
        # A trace line prints its numbers in full: compare those numbers, the rest exactly.
        left, right = _NUMBER.split(actual), _NUMBER.split(expected)
        return len(left) == len(right) and all(
            a == b or (i % 2 == 1 and same(float(a), float(b)))
            for i, (a, b) in enumerate(zip(left, right, strict=True))
        )
    return actual == expected


_NUMBER = re.compile(r"(-?\d+(?:\.\d+)?(?:e[+-]?\d+)?)")


def roundtrip(value):
    """What the recording saw: JSON turns tuples into lists and keeps float digits."""
    return json.loads(json.dumps(value))


def mismatches(kind: str, check) -> list[str]:
    failures = []
    for index, case in enumerate(BY_KIND[kind]):
        problem = check(case)
        if problem:
            failures.append(f"#{index}: {problem}")
    return failures


def test_baseline_has_every_kind():
    assert {kind: len(cases) for kind, cases in BY_KIND.items()} == {
        "evaluate": 2421,
        "search": 499,
        "graph": 404,
        "convert": 1263,
    }


def _check_evaluate(case):
    result = engine.evaluate(case["formulaId"], case["inputs"])
    expect = case["expect"]
    if result["status"] != expect["status"]:
        return f"{case['formulaId']}: status {result['status']} {result.get('code')}, expected {expect}"
    if result["status"] != "ok":
        return (
            None
            if result["code"] == expect["code"]
            else f"code {result['code']} != {expect['code']}"
        )
    artifact = roundtrip(result["artifact"])
    for key, actual in (
        ("outputs", outputs_of(artifact)),
        ("inputs", artifact["inputs"]),
        ("calculation", artifact["calculation"]),
    ):
        if not same(actual, expect[key]):
            return f"{case['formulaId']}: {key} differ"
    return None


def test_evaluations_match_recording():
    failures = mismatches("evaluate", _check_evaluate)
    assert not failures, "\n".join(failures[:20])


def _check_search(case):
    found = [
        formula["id"] for formula, _ in catalog.search(case["query"], case["domain"], case["limit"])
    ]
    return (
        None
        if found == case["expect"]
        else f"{case['query']!r}/{case['domain']!r}: {found[:5]} != {case['expect'][:5]}"
    )


def test_searches_match_recording():
    failures = mismatches("search", _check_search)
    assert not failures, "\n".join(failures[:20])


def _check_graph(case):
    result = engine.evaluate_chain(case["nodes"])
    expect = case["expect"]
    if result["status"] != expect["status"]:
        return f"status {result['status']} {result.get('code')} {result.get('message')}, expected {expect.get('code')}"
    if result["status"] != "ok":
        return (
            None
            if result["code"] == expect["code"]
            else f"code {result['code']} != {expect['code']}"
        )
    results = roundtrip(result["results"])
    if [item["nodeId"] for item in results] != expect["order"]:
        return "order differs"
    if not same(
        {item["nodeId"]: outputs_of(item["artifact"]) for item in results}, expect["outputs"]
    ):
        return "outputs differ"
    if not same({item["nodeId"]: item["artifact"]["inputs"] for item in results}, expect["inputs"]):
        return "inputs differ"
    return None


def test_chains_match_recording():
    failures = mismatches("graph", _check_graph)
    assert not failures, "\n".join(failures[:20])


def _check_convert(case):
    result = engine.convert(case["quantity"], case["value"], case["from"], case["to"])
    expect = case["expect"]
    if result["status"] != expect["status"]:
        return f"{case['from']}->{case['to']}: {result['status']} {result.get('message')}, expected {expect}"
    if result["status"] != "ok":
        return (
            None
            if result["code"] == expect["code"]
            else f"code {result['code']} != {expect['code']}"
        )
    if (result["value"], result["unit"]) != (expect["value"], expect["unit"]):
        return f"{case['from']}->{case['to']}: {result['value']} {result['unit']} != {expect['value']} {expect['unit']}"
    return None


def test_conversions_match_recording():
    failures = mismatches("convert", _check_convert)
    assert not failures, "\n".join(failures[:20])


@pytest.mark.parametrize("kind", ["evaluate", "graph"])
def test_recording_covers_successes_and_errors(kind):
    statuses = {case["expect"]["status"] for case in BY_KIND[kind]}
    assert statuses == {"ok", "error"}
