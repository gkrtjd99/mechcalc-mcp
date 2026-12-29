"""Linear tolerance stack-up of a chain of dimensions: worst case, root sum of squares and the
statistical method with process means and standard deviations."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value
from ..verification_tolerance_stack import RECORDS
from .design_common import (
    choice,
    contract,
    out,
    quantity,
    read,
    read_choice,
    result,
    shown,
    step,
    text_output,
)
from .helpers import register_formula

MAX_DIMENSIONS = 8
Z_99 = 2.5758  # two-sided 99 % coverage of a normal distribution, as the handbook uses


def _source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _fields(i: int) -> dict[str, str]:
    base = f"dimension{i}"
    return {
        "nominal": base,
        "direction": f"{base}Direction",
        "tolerance": f"{base}Tolerance",
        "upper": f"{base}UpperDeviation",
        "lower": f"{base}LowerDeviation",
        "mean": f"{base}ProcessMean",
        "sigma": f"{base}ProcessSigma",
    }


def _dimension(inputs: dict[str, Any], i: int) -> dict[str, Any] | None:
    f = _fields(i)
    if inputs.get(f["nominal"]) is None:
        extra = [
            name for key, name in f.items() if key != "nominal" and inputs.get(name) is not None
        ]
        if extra:
            raise num.InputRangeError(f"{extra[0]} needs {f['nominal']}.")
        return None
    nominal = read(inputs, f["nominal"], "length")
    sign = 1
    if inputs.get(f["direction"]) is not None:
        sign = 1 if read_choice(inputs, f["direction"], ["add", "subtract"]) == "add" else -1
    symmetric = inputs.get(f["tolerance"]) is not None
    asym = [name for name in (f["upper"], f["lower"]) if inputs.get(name) is not None]
    if symmetric and asym:
        raise num.InputRangeError(
            f"Give {f['tolerance']} (±) or {f['upper']} with {f['lower']}, not both."
        )
    if symmetric:
        half = read(inputs, f["tolerance"], "length", minimum="non-negative")
        upper, lower = half, -half
    elif len(asym) == 2:
        upper = read(inputs, f["upper"], "length", minimum="any")
        lower = read(inputs, f["lower"], "length", minimum="any")
        if upper < lower:
            raise num.InputRangeError(f"{f['upper']} must not be below {f['lower']}.")
    else:
        raise num.InputRangeError(
            f"Give {f['tolerance']} (±), or {f['upper']} and {f['lower']} (signed, for example "
            f"+0.1 mm and -0.05 mm), for {f['nominal']}; use 0 for an exact dimension."
        )
    sigma = None
    if inputs.get(f["sigma"]) is not None:
        sigma = read(inputs, f["sigma"], "length", minimum="non-negative")
    elif inputs.get(f["mean"]) is not None:
        raise num.InputRangeError(f"{f['mean']} goes with {f['sigma']}.")
    mid = nominal + (upper + lower) / 2
    process_mean = mid if inputs.get(f["mean"]) is None else read(inputs, f["mean"], "length")
    return {
        "i": i,
        "sign": sign,
        "nominal": nominal,
        "mean": mid,
        "tolerance": upper - lower,
        "sigma": sigma,
        "processMean": process_mean,
    }


def _verdict(low: float, high: float, minimum: float | None, maximum: float | None) -> str:
    ok = (minimum is None or low >= minimum - 1e-15) and (
        maximum is None or high <= maximum + 1e-15
    )
    return "meets requirement" if ok else "outside requirement"


def _stack(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    dims = [d for i in range(1, MAX_DIMENSIONS + 1) if (d := _dimension(inputs, i)) is not None]
    numbers = [d["i"] for d in dims]
    if numbers != list(range(1, len(dims) + 1)) or len(dims) < 2:
        raise num.InputRangeError(
            f"Fill dimension1, dimension2 and onward in order, without gaps (2 to {MAX_DIMENSIONS})."
        )
    nominal = sum(d["sign"] * d["nominal"] for d in dims)
    mean = sum(d["sign"] * d["mean"] for d in dims)
    worst = sum(d["tolerance"] for d in dims)
    rss = math.sqrt(sum(d["tolerance"] ** 2 for d in dims))
    outputs: dict[str, Any] = {
        "dimensionCount": out("count", len(dims), "1"),
        "nominalResult": out("length", nominal, "mm"),
        "meanResult": out("length", mean, "mm"),
        "worstCaseTolerance": out("length", worst, "mm"),
        "worstCaseMaximum": out("length", mean + worst / 2, "mm"),
        "worstCaseMinimum": out("length", mean - worst / 2, "mm"),
        "rssTolerance": out("length", rss, "mm"),
        "rssMaximum": out("length", mean + rss / 2, "mm"),
        "rssMinimum": out("length", mean - rss / 2, "mm"),
    }
    chain = " ".join(f"{'+' if d['sign'] > 0 else '−'} D{d['i']}" for d in dims).lstrip("+ ")
    steps = [
        step("nominalResult", f"A = {chain} (nominal)", "length", nominal, "mm"),
        step("meanResult", "μA = Σ ±μi, μi = (Max + Min)/2", "length", mean, "mm"),
        step("worstCaseTolerance", "tA = Σ ti, ti = Max − Min", "length", worst, "mm"),
        step("rssTolerance", "tA = √Σ ti²", "length", rss, "mm"),
    ]
    parts = [
        f"μA = {shown('length', mean, 'mm')}; worst case ± {shown('length', worst / 2, 'mm')}; "
        f"RSS ± {shown('length', rss / 2, 'mm')}"
    ]
    sigmas = [d["sigma"] for d in dims]
    if any(s is not None for s in sigmas):
        if any(s is None for s in sigmas):
            raise num.InputRangeError(
                "The statistical method needs dimension<i>ProcessSigma for every dimension of the chain."
            )
        z = Z_99
        if inputs.get("coverageFactor") is not None:
            z = read(inputs, "coverageFactor", "ratio")
        stat_mean = sum(d["sign"] * d["processMean"] for d in dims)
        sigma = math.sqrt(sum(s**2 for s in sigmas))  # type: ignore[operator]
        outputs |= {
            "statisticalMean": out("length", stat_mean, "mm"),
            "statisticalSigma": out("length", sigma, "mm"),
            "statisticalMaximum": out("length", stat_mean + z * sigma, "mm"),
            "statisticalMinimum": out("length", stat_mean - z * sigma, "mm"),
        }
        steps += [
            step("statisticalMean", "μA = Σ ±μi (process means)", "length", stat_mean, "mm"),
            step("statisticalSigma", "σA = √Σ σi²", "length", sigma, "mm"),
            step("statisticalMaximum", f"μA + {z:g}·σA", "length", stat_mean + z * sigma, "mm"),
        ]
        parts.append(f"statistical {shown('length', stat_mean, 'mm')} ± {z:g}σ")
    elif inputs.get("coverageFactor") is not None:
        raise num.InputRangeError("coverageFactor goes with dimension<i>ProcessSigma.")
    minimum = (
        None
        if inputs.get("requiredMinimum") is None
        else read(inputs, "requiredMinimum", "length", minimum="any")
    )
    maximum = (
        None
        if inputs.get("requiredMaximum") is None
        else read(inputs, "requiredMaximum", "length", minimum="any")
    )
    if minimum is not None or maximum is not None:
        outputs["worstCaseVerdict"] = text_value(
            _verdict(mean - worst / 2, mean + worst / 2, minimum, maximum)
        )
        outputs["rssVerdict"] = text_value(
            _verdict(mean - rss / 2, mean + rss / 2, minimum, maximum)
        )
    return result(outputs, steps, "; ".join(parts))


def _inputs() -> dict[str, Any]:
    fields: dict[str, Any] = {}
    for i in range(1, MAX_DIMENSIONS + 1):
        f = _fields(i)
        fields[f["nominal"]] = quantity("length", "m", required=i <= 2)
        fields[f["direction"]] = choice(["add", "subtract"], required=False)
        fields[f["tolerance"]] = quantity("length", "m", required=False)
        fields[f["upper"]] = quantity("length", "m", required=False)
        fields[f["lower"]] = quantity("length", "m", required=False)
        fields[f["mean"]] = quantity("length", "m", required=False)
        fields[f["sigma"]] = quantity("length", "m", required=False)
    fields["coverageFactor"] = quantity("ratio", "1", required=False)
    fields["requiredMinimum"] = quantity("length", "m", required=False)
    fields["requiredMaximum"] = quantity("length", "m", required=False)
    return fields


register_formula(
    {
        "id": "fit.tolerance-stack-up.v1",
        "keywords": [
            "공차 누적",
            "공차 스택업",
            "누적 공차",
            "치수 사슬",
            "치수 체인",
            "최악 조건",
            "RSS",
            "제곱합 제곱근",
            "통계적 공차",
            "조립 틈새",
            "간극",
            "tolerance stack-up",
            "tolerance stack",
            "stackup",
            "dimension chain",
            "worst case",
            "root sum square",
            "rss",
            "statistical tolerance",
            "assembly gap",
            "clearance",
        ],
        "title": "치수 공차 누적 (최악 조건·RSS·통계)",
        "titleEn": "Linear tolerance stack-up (worst case, RSS, statistical)",
        "domain": "공차",
        "summary": "Tolerance stack-up of a chain of two to eight dimensions that add to or subtract from an assembly dimension such as a gap: the mean result Σ ±μi, the worst-case tolerance Σ ti and the root-sum-square tolerance √Σ ti² with their limits, and, with the process standard deviations, the statistical mean and limits μA ± z·√Σσi². A required minimum or maximum gives a verdict for the worst-case and RSS limits.",
        "latex": r"\mu_A=\sum\pm\mu_i,\quad t_{WC}=\sum t_i,\quad t_{RSS}=\sqrt{\sum t_i^2},\quad A=\mu_A\pm\frac{t_A}{2},\quad \sigma_A=\sqrt{\sum\sigma_i^2}",
        "sourceIds": _source_ids("fit.tolerance-stack-up.v1"),
        "assumptions": [
            "Each dimension<i> is a nominal size with a ± tolerance (dimension<i>Tolerance) or signed upper and lower deviations; its mean is the middle of its limits and its tolerance t the full band. dimension<i>Direction 'add' (default) or 'subtract' follows the sign of the stack-up equation, for example A = B + C + D − E − F − G. Fill dimensions from 1 upward.",
            "Worst case adds the full bands and holds for every part; RSS assumes independent dimensions centred in their bands and gives a likelier, narrower range. Both limits are μA ± tA/2.",
            "The statistical result needs dimension<i>ProcessSigma for every dimension (and optionally the measured dimension<i>ProcessMean, otherwise the middle of the limits); its limits are μA ± z·σA with coverageFactor z, default 2.5758 for 99 % of a normal distribution.",
            "requiredMinimum and requiredMaximum (for example a gap that must stay above 0) give a verdict on the worst-case and RSS limits.",
        ],
        "contract": contract(),
        "inputs": _inputs(),
        "outputs": {
            "dimensionCount": quantity("count", "1"),
            "nominalResult": quantity("length", "m"),
            "meanResult": quantity("length", "m"),
            "worstCaseTolerance": quantity("length", "m"),
            "worstCaseMaximum": quantity("length", "m"),
            "worstCaseMinimum": quantity("length", "m"),
            "rssTolerance": quantity("length", "m"),
            "rssMaximum": quantity("length", "m"),
            "rssMinimum": quantity("length", "m"),
            "statisticalMean": quantity("length", "m", required=False),
            "statisticalSigma": quantity("length", "m", required=False),
            "statisticalMaximum": quantity("length", "m", required=False),
            "statisticalMinimum": quantity("length", "m", required=False),
            "worstCaseVerdict": {**text_output(), "required": False},
            "rssVerdict": {**text_output(), "required": False},
        },
        "calculate": _stack,
    }
)
