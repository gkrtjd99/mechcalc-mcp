"""Unit conversion and display rules the calculation tool relies on."""

import pytest

from mechcalc.runner import dispatch
from mechcalc.unit_preferences import display_outputs


def _convert(kind, value, source, target, precision="3"):
    return dispatch(
        {
            "op": "convert_unit",
            "kind": kind,
            "value": value,
            "inputUnit": source,
            "outputUnit": target,
            "precision": precision,
        }
    )


@pytest.mark.parametrize(
    ("kind", "value", "source", "target", "expected"),
    [
        ("torque", 10, "lb-ft", "N·m", 13.558),
        ("stress", 50, "kgf/mm2", "MPa", 490.333),
        ("flow", 3.6, "m3/h", "L/min", 60),
        ("power", 2, "hp", "kW", 1.491),
        ("power", 1, "PS", "W", 735.499),
        ("pressure", 0.5, "MPa", "bar", 5),
    ],
)
def test_linear_quantities_convert_in_one_call(kind, value, source, target, expected):
    result = _convert(kind, value, source, target)
    assert result["status"] == "ok", result
    assert result["output"]["value"] == pytest.approx(expected, rel=1e-3)


def test_an_unknown_unit_names_the_accepted_units():
    result = _convert("power", 1, "horsepowers", "kW")
    assert result["status"] == "error"
    assert result["code"] == "invalid_units"
    assert "hp" in result["message"] and "kW" in result["message"]


def test_small_values_keep_three_significant_figures_under_the_selected_decimals():
    outputs = {
        "perPulse": {"type": "quantity", "kind": "length", "value": 0.0000015625, "unit": "m"},
        "pitch": {"type": "quantity", "kind": "length", "value": 0.0000125, "unit": "m"},
        "ordinary": {"type": "quantity", "kind": "length", "value": 0.012345, "unit": "m"},
    }
    projected = display_outputs(outputs, {"length": {"unit": "mm", "precision": "3"}})
    assert projected["perPulse"]["text"] == "0.00156"
    assert projected["pitch"]["text"] == "0.0125"
    assert projected["ordinary"]["text"] == "12.345"
    one = display_outputs(outputs, {"length": {"unit": "mm", "precision": "1"}})
    assert one["ordinary"]["text"] == "12.3"


@pytest.mark.parametrize(
    ("precision", "expected"), [("0", "1.23e-7"), ("1", "1.23e-7"), ("5", "1.23457e-7")]
)
def test_scientific_notation_keeps_three_significant_figures_or_the_selected_decimals(
    precision, expected
):
    outputs = {
        "tiny": {"type": "quantity", "kind": "length", "value": 0.0000001234567, "unit": "m"},
        "negative": {"type": "quantity", "kind": "length", "value": -0.0000001234567, "unit": "m"},
    }
    projected = display_outputs(outputs, {"length": {"unit": "m", "precision": precision}})
    assert projected["tiny"]["text"] == expected
    assert projected["negative"]["text"] == f"-{expected}"
