"""Snapshots stored by the retired JavaScript engine must still preview.

V8 and the host libm can differ in the last bits of a result, so the stored baseline is
matched within a tight relative bound instead of by exact serialization.
"""

from __future__ import annotations

import copy
import math

from mechcalc.calculation_boundary import evaluate_calculation_snapshot
from mechcalc.preview_boundary import preview_calculation

FORMULA_ID = "fluid.sensible-cooling-airflow.v1"
INPUTS = {
    "coolingLoad": {"value": 12000, "unit": "W", "source": "user_message"},
    "fluidDensity": {"value": 1.2, "unit": "kg/m³", "source": "user_message"},
    "specificHeat": {"value": 1000, "unit": "J/(kg·K)", "source": "user_message"},
    "temperatureRise": {"value": 300, "unit": "K", "source": "user_message"},
    "safetyFactor": {"value": 1.2, "unit": "1", "source": "user_message"},
}


def _snapshot() -> dict:
    evaluated = evaluate_calculation_snapshot(FORMULA_ID, copy.deepcopy(INPUTS), True)
    assert evaluated["status"] == "ok", evaluated
    return evaluated["artifact"]


def _shift_numbers(value, shift):
    if isinstance(value, dict):
        return {key: _shift_numbers(item, shift) for key, item in value.items()}
    if isinstance(value, list):
        return [_shift_numbers(item, shift) for item in value]
    if isinstance(value, float) and not value.is_integer():
        return shift(value)
    return value


def _preview(snapshot: dict) -> dict:
    return preview_calculation({"snapshot": snapshot, "overrides": {"coolingLoad": 15000}})


def test_unshifted_snapshot_previews() -> None:
    assert _preview(_snapshot())["status"] == "ok"


def test_last_bit_difference_in_stored_outputs_still_previews() -> None:
    snapshot = _snapshot()
    shifted = _shift_numbers(snapshot["outputs"], lambda x: math.nextafter(x, math.inf))
    assert shifted != snapshot["outputs"]
    snapshot["outputs"] = shifted
    assert _preview(snapshot)["status"] == "ok"


def test_real_difference_in_stored_outputs_is_rejected() -> None:
    snapshot = _snapshot()
    snapshot["outputs"] = _shift_numbers(snapshot["outputs"], lambda x: x * (1 + 1e-9))
    result = _preview(snapshot)
    assert result["status"] != "ok"
    assert result["code"] == "invalid_snapshot"
