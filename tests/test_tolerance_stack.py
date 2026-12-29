"""Linear tolerance stack-up (fit.tolerance-stack-up.v1), checked against the worst-case,
RSS and statistical examples of Machinery's Handbook 32 ('Tolerance Analysis and Assignment')."""

from __future__ import annotations

import math

import pytest

import mechcalc.formulas.tolerance_stack  # noqa: F401 - registers the formula
from mechcalc import engine

STACK = "fit.tolerance-stack-up.v1"
IN = 0.0254

# Fig. 5: A = B + C + D − E − F − G, limits in inches, process means and standard deviations.
CHAIN = [
    ("add", 0.9395, 0.9355, 0.937331, 0.000517),
    ("add", 1.755, 1.745, 1.750748, 0.001200),
    ("add", 0.1875, 0.1825, 0.185147, 0.000874),
    ("subtract", 1.751, 1.749, 1.750128, 0.000203),
    ("subtract", 0.5906, 0.5858, 0.588126, 0.001004),
    ("subtract", 0.376, 0.375, 0.375464, 0.000106),
]


def inp(value, unit="1"):
    return {"value": value, "unit": unit, "source": "user_message"}


def txt(value):
    return {"value": value, "source": "user_message"}


def run(**inputs):
    result = engine.evaluate(STACK, inputs)
    assert result["status"] == "ok", result
    return {name: out["value"] for name, out in result["artifact"]["outputs"].items()}


def rejected(**inputs):
    result = engine.evaluate(STACK, inputs)
    assert result["status"] == "error", result
    return result["message"] + str(result.get("detail", ""))


def chain_inputs(statistical=False):
    inputs = {}
    for i, (direction, high, low, mean, sigma) in enumerate(CHAIN, 1):
        inputs[f"dimension{i}"] = inp((high + low) / 2, "in")
        inputs[f"dimension{i}Tolerance"] = inp((high - low) / 2, "in")
        inputs[f"dimension{i}Direction"] = txt(direction)
        if statistical:
            inputs[f"dimension{i}ProcessMean"] = inp(mean, "in")
            inputs[f"dimension{i}ProcessSigma"] = inp(sigma, "in")
    return inputs


def test_stack_up_handbook_worst_case_and_rss():
    # Worst case: μA = 0.9375 + 1.75 + 0.185 − 1.75 − 0.5882 − 0.3755 = 0.1588,
    # tA = 0.004 + 0.01 + 0.005 + 0.002 + 0.0048 + 0.001 = 0.0268 -> 0.1454 to 0.1722 in.
    # RSS: tA = √Σt² = 0.013002 -> 0.152299 to 0.165301 in.
    out = run(**chain_inputs())
    assert out["dimensionCount"] == 6
    assert out["meanResult"] / IN == pytest.approx(0.1588, abs=1e-9)
    assert out["worstCaseTolerance"] / IN == pytest.approx(0.0268, abs=1e-9)
    assert round(out["worstCaseMinimum"] / IN, 4) == 0.1454
    assert round(out["worstCaseMaximum"] / IN, 4) == 0.1722
    assert round(out["rssTolerance"] / IN, 6) == 0.013002
    assert round(out["rssMinimum"] / IN, 6) == 0.152299
    assert round(out["rssMaximum"] / IN, 6) == 0.165301
    assert "statisticalMean" not in out


def test_stack_up_handbook_statistical():
    # μA = 0.937331 + 1.750748 + 0.185147 − 1.750128 − 0.588126 − 0.375464 = 0.159508,
    # σA = 0.001879; 99 %: 0.159508 ± 2.5758·0.001879 = 0.154668 to 0.164348 in.
    out = run(**chain_inputs(statistical=True))
    assert round(out["statisticalMean"] / IN, 6) == 0.159508
    assert round(out["statisticalSigma"] / IN, 6) == 0.001879
    assert out["statisticalMinimum"] / IN == pytest.approx(0.154668, abs=2e-6)
    assert out["statisticalMaximum"] / IN == pytest.approx(0.164348, abs=2e-6)
    # Three sigma instead of 99 %.
    out3 = run(**chain_inputs(statistical=True), coverageFactor=inp(3))
    assert math.isclose(
        out3["statisticalMaximum"], out3["statisticalMean"] + 3 * out3["statisticalSigma"]
    )


def test_stack_up_asymmetric_deviations_and_requirement():
    # Housing 50 +0.1/0, minus a shaft collar 30 0/−0.05, minus a part 19.9 ±0.02 (mm):
    # means 50.05, 29.975, 19.9 -> μA = 0.175 mm; worst case t = 0.1 + 0.05 + 0.04 = 0.19,
    # limits 0.08 to 0.27; RSS t = √(0.01 + 0.0025 + 0.0016) = 0.11874.
    out = run(
        dimension1=inp(50, "mm"),
        dimension1UpperDeviation=inp(0.1, "mm"),
        dimension1LowerDeviation=inp(0, "mm"),
        dimension2=inp(30, "mm"),
        dimension2Direction=txt("subtract"),
        dimension2UpperDeviation=inp(0, "mm"),
        dimension2LowerDeviation=inp(-0.05, "mm"),
        dimension3=inp(19.9, "mm"),
        dimension3Direction=txt("subtract"),
        dimension3Tolerance=inp(0.02, "mm"),
        requiredMinimum=inp(0.1, "mm"),
    )
    assert math.isclose(out["nominalResult"], 0.1e-3, abs_tol=1e-12)
    assert math.isclose(out["meanResult"], 0.175e-3, rel_tol=1e-9)
    assert math.isclose(out["worstCaseTolerance"], 0.19e-3, rel_tol=1e-9)
    assert math.isclose(out["worstCaseMinimum"], 0.08e-3, rel_tol=1e-9)
    assert math.isclose(out["rssTolerance"], math.sqrt(0.01 + 0.0025 + 0.0016) * 1e-3)
    assert out["worstCaseVerdict"] == "outside requirement"
    assert out["rssVerdict"] == "meets requirement"


def test_stack_up_input_errors():
    one = {"dimension1": inp(10, "mm"), "dimension1Tolerance": inp(0.1, "mm")}
    assert rejected(**one)
    no_tol = rejected(**one, dimension2=inp(5, "mm"))
    assert "dimension2Tolerance" in no_tol
    both = rejected(
        **one,
        dimension2=inp(5, "mm"),
        dimension2Tolerance=inp(0.1, "mm"),
        dimension2UpperDeviation=inp(0.1, "mm"),
        dimension2LowerDeviation=inp(0, "mm"),
    )
    assert "not both" in both
    gap = rejected(
        **one,
        dimension2=inp(5, "mm"),
        dimension2Tolerance=inp(0.1, "mm"),
        dimension4=inp(5, "mm"),
        dimension4Tolerance=inp(0.1, "mm"),
    )
    assert "without gaps" in gap
    partial = rejected(
        **one,
        dimension1ProcessSigma=inp(0.01, "mm"),
        dimension2=inp(5, "mm"),
        dimension2Tolerance=inp(0.1, "mm"),
    )
    assert "every dimension" in partial
    inverted = rejected(
        **one,
        dimension2=inp(5, "mm"),
        dimension2UpperDeviation=inp(-0.1, "mm"),
        dimension2LowerDeviation=inp(0.1, "mm"),
    )
    assert "must not be below" in inverted
