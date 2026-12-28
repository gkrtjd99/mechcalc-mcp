"""Solve a calculation chain for one input.

Find the value of one input (``'step.input'``) at which an output (``'step.output'``) equals a
target, or where a one-sided target (at most / at least) starts or stops holding, inside
[low, high]. The chain is first evaluated on an even grid; every sign change of
``output - target`` between neighbouring grid points is a bracketed root, narrowed by
bisection exactly as ``sweep`` locates a check's boundary (40 halvings, or down to the
tolerance). All roots in the range are returned, each with its bracket, the output there and
the chain with the solved value written in, ready for ``calculation_report``.

Two roots can hide between grid points when the output turns back toward the target and away
again. Where the samples show such a turn, its extremum is searched (golden section); if the
target is reached there, the call is refused with a request for more points rather than
returning an incomplete list.
"""

from __future__ import annotations

import copy
import math
from decimal import Decimal
from typing import Any

from . import adapter
from .sweep import (
    BISECTIONS,
    MAX_POINTS,
    SweepError,
    _Chain,
    _Check,
    _grid,
    _numeric,
    _outputs,
    _quantity,
    _sample,
    _shown_unit,
    _shown_value,
    _split,
)

DEFAULT_POINTS = 41
MAX_HALVINGS = 200  # with a fine tolerance; float resolution ends the search before this
TURN_PROBES = 40
_GOLDEN = (math.sqrt(5) - 1) / 2


def _error(message: str, code: str = "invalid_input", **extra: Any) -> dict[str, Any]:
    return {"status": "error", "code": code, "message": message, **extra}


def run(
    nodes: list[dict[str, Any]],
    steps: list[dict[str, Any]],
    vary: str,
    output: str,
    target: str,
    low: str,
    high: str,
    relation: str = "equals",
    tolerance: str | None = None,
    points: int = DEFAULT_POINTS,
) -> dict[str, Any]:
    """``nodes`` are the engine nodes of ``steps``, the model-written chain the solved chain
    is copied from."""
    try:
        step, name = _split(vary, "vary")
        output = output.strip().removeprefix("=")
        a, unit_a = _quantity(low, "low")
        b, unit_b = _quantity(high, "high")
        if unit_a and unit_b and unit_a != unit_b:
            raise SweepError("Give low and high in the same unit.")
        if not a < b:
            raise SweepError("low must be smaller than high.")
        if not 3 <= points <= MAX_POINTS:
            raise SweepError(f"points must be 3..{MAX_POINTS}.")
        if relation not in ("equals", "at_most", "at_least"):
            raise SweepError("relation must be equals, at_most or at_least.")
        chain = _Chain(nodes, step, name, unit_a or unit_b)
        chain.check_unit()
        tol = _tolerance(tolerance, chain)
        grid = _grid(a, b, points, "linear")
        runs = [chain.run(x) for x in grid]
        first_ok = next((r for r in runs if r.get("status") == "ok"), None)
        if first_ok is None:
            failed = adapter.error(runs[0])
            failed["message"] = f"Every point failed; at {low}: {failed.get('message')}"
            return failed
        sample = _sample(first_ok, runs)
        bound = "at_most" if relation == "at_most" else "at_least"
        check = _Check({"output": output, bound: target}, sample)
    except SweepError as exc:
        message = str(exc)
        if "cannot convert" in message:
            message += " The target must be in units of the output."
        code = "invalid_units" if "unit" in message else "invalid_input"
        return _error(message, code)
    except adapter.InputError as exc:
        return adapter.input_error(exc)

    unit = chain.unit if chain.unit and chain.unit != "1" else ""
    out_unit = _shown_unit(sample[output])
    sign = "=" if relation == "equals" else check.text.split()[1]
    goal = f"{output} {sign} {target}"

    def x_text(x: float) -> str:
        return f"{adapter.fmt(x) if abs(x) < 1e4 else f'{x:.7g}'} {unit}".strip()

    def margin_of(result: dict[str, Any]) -> float | None:
        if result.get("status") != "ok":
            return None
        m = check.margin(_outputs(result))
        return None if m is None or math.isnan(m) else m

    def margin_at(x: float) -> float | None:
        return margin_of(chain.run(x))

    margins = [margin_of(r) for r in runs]
    errors = []
    for x, result in zip(grid, runs, strict=True):
        if result.get("status") != "ok":
            failed = adapter.error(result)
            failed.pop("status", None)
            errors.append({"at": x_text(x), **failed})

    # A turn toward the target between same-sided grid points may hide two roots.
    for i in range(1, points - 1):
        m0, m1, m2 = margins[i - 1], margins[i], margins[i + 1]
        if m0 is None or m1 is None or m2 is None or 0 in (m0, m1, m2):
            continue
        s = 1 if m1 > 0 else -1
        if not (s * m0 > 0 and s * m2 > 0 and s * m1 < s * m0 and s * m1 <= s * m2):
            continue
        reached = _turn_reaches(margin_at, grid[i - 1], grid[i + 1], s)
        if reached is not None:
            return _error(
                f"{output} turns back toward {target} between {x_text(grid[i - 1])} and "
                f"{x_text(grid[i + 1])} and reaches it there (at {x_text(reached)}), between "
                f"grid points; the roots there are hidden. Increase points (now {points}) or "
                "narrow low..high.",
                "hidden_roots",
            )

    roots = []
    for i in range(points):
        m = margins[i]
        if m == 0:
            left = margins[i - 1] if i > 0 else None
            right = margins[i + 1] if i + 1 < points else None
            if relation != "equals" and (left is None or right is None or left * right >= 0):
                continue  # one-sided: a touch, not a boundary
            rising = None if left is None or right is None or left * right > 0 else right > 0
            roots.append(_root(grid[i], grid[i], grid[i], rising, True))
        if i + 1 < points and m and margins[i + 1] and (m > 0) != (margins[i + 1] > 0):
            lo, hi, located, exact = _bisect(margin_at, grid[i], grid[i + 1], m > 0, tol)
            roots.append(
                _root(exact if exact is not None else (lo + hi) / 2, lo, hi, m < 0, located)
            )

    if not roots:
        values = [
            (x, _shown_value(_outputs(r).get(output), out_unit, 7))
            for x, r in zip(grid, runs, strict=True)
            if r.get("status") == "ok"
        ]
        values = [(x, v) for x, v in values if v is not None and math.isfinite(v)]
        lowest = min(values, key=lambda item: item[1], default=None)
        highest = max(values, key=lambda item: item[1], default=None)
        held = [m >= 0 for m in margins if m is not None]
        if relation == "equals":
            message = f"{output} does not reach {target} between {low} and {high}"
        else:
            where = "everywhere" if all(held) else "nowhere"
            message = f"{check.text} holds {where} between {low} and {high}; no boundary"
        if lowest and highest:
            message += (
                f": over the range it goes from {adapter.fmt(lowest[1])} {out_unit} (min, at "
                f"{x_text(lowest[0])}) to {adapter.fmt(highest[1])} {out_unit} (max, at "
                f"{x_text(highest[0])})"
            )
        return adapter.compact(
            _error(
                message + ".",
                "no_crossing",
                min=f"{lowest[1]:.7g} {out_unit}".strip() if lowest else None,
                max=f"{highest[1]:.7g} {out_unit}".strip() if highest else None,
                errors=errors,
            )
        )

    results = []
    for root in roots:
        if not root["located"]:
            results.append(
                {
                    "value": f"between {x_text(root['lo'])} and {x_text(root['hi'])} "
                    "(not located: the engine rejected a point inside)",
                    "bracket": [root["lo"], root["hi"]],
                }
            )
            continue
        holds_above = root["rising"]
        value = _round(root["x"], tol)
        if relation != "equals" and holds_above is not None:
            # Keep the written value on the side where the target holds.
            quantum = _quantum(root["x"], tol)
            for _ in range(3):
                m = margin_at(value)
                if m is None or m >= 0:
                    break
                value = _round(value + (quantum if holds_above else -quantum), tol)
        text = _number_text(value, root["x"], tol)
        result = chain.run(value)
        out = _outputs(result).get(output) if result.get("status") == "ok" else None
        shown = _shown_value(out, out_unit, 7) if _numeric(out) else None
        item: dict[str, Any] = {
            "value": f"{text} {unit}".strip(),
            "bracket": [root["lo"], root["hi"]],
            "output": f"{shown:.7g} {out_unit}".strip() if shown is not None else None,
        }
        if root["rising"] is not None:
            output_rises = root["rising"] != check.upper
            item["crossing"] = "rising" if output_rises else "falling"
            if relation != "equals":
                item["holds_when"] = f"{name} {'≥' if holds_above else '≤'} {item['value']}"
        item["steps"] = _solved_steps(steps, step, name, f"{text} {unit}".strip(), goal)
        results.append(adapter.compact(item))

    return adapter.compact(
        {
            "status": "ok",
            "solved": f"{step}.{name}",
            "goal": goal,
            "range": f"{low} .. {high}",
            "roots": results,
            "errors": errors,
            "note": "Each root's steps is the chain with the solved value written in; pass it "
            "to calculation_report for a sheet.",
        }
    )


def _tolerance(text: str | None, chain: _Chain) -> float | None:
    if text is None or not str(text).strip():
        return None
    value, unit = _quantity(text, "tolerance")
    if unit and chain.unit and unit != chain.unit:
        converted = adapter.convert(
            chain.kind, value, adapter.normalize_unit(unit, chain.kind), chain.unit
        )
        if converted is None:
            raise SweepError(f"tolerance: cannot convert {text!r} to {chain.unit}.")
        value = converted
    if not value > 0 or not math.isfinite(value):
        raise SweepError("tolerance must be a positive number.")
    return value


def _root(x: float, lo: float, hi: float, rising: bool | None, located: bool) -> dict[str, Any]:
    return {"x": x, "lo": lo, "hi": hi, "rising": rising, "located": located}


def _bisect(margin_at, lo: float, hi: float, lo_ok: bool, tol: float | None):
    """Narrow a sign change of the margin; (lo, hi, located, exact root or None)."""
    limit = MAX_HALVINGS if tol is not None else BISECTIONS
    for _ in range(limit):
        if tol is not None and hi - lo <= tol:
            break
        mid = (lo + hi) / 2
        if mid in (lo, hi):
            break
        margin = margin_at(mid)
        if margin is None:
            return lo, hi, False, None
        if margin == 0:
            return mid, mid, True, mid
        if (margin >= 0) == lo_ok:
            lo = mid
        else:
            hi = mid
    return lo, hi, True, None


def _turn_reaches(margin_at, a: float, b: float, s: int) -> float | None:
    """Golden-section search for the extremum of ``s * margin`` on [a, b]; the first point
    where the margin reaches zero or changes sign, else None."""
    c, d = b - _GOLDEN * (b - a), a + _GOLDEN * (b - a)
    fc, fd = margin_at(c), margin_at(d)
    for _ in range(TURN_PROBES):
        for x, f in ((c, fc), (d, fd)):
            if f is not None and s * f <= 0:
                return x
        if fc is None or fd is None:
            return None
        if s * fc < s * fd:
            b, d, fd = d, c, fc
            c = b - _GOLDEN * (b - a)
            fc = margin_at(c)
        else:
            a, c, fc = c, d, fd
            d = a + _GOLDEN * (b - a)
            fd = margin_at(d)
    return None


def _exponent(x: float, tol: float | None) -> int:
    """Decimal exponent of the last digit written: 7 significant digits, or the tolerance."""
    e = math.floor(math.log10(abs(x))) - 6 if x else -12
    return max(e, math.floor(math.log10(tol))) if tol else e


def _quantum(x: float, tol: float | None) -> float:
    return 10.0 ** _exponent(x, tol)


def _round(x: float, tol: float | None) -> float:
    return float(Decimal(repr(x)).quantize(Decimal(1).scaleb(_exponent(x, tol))))


def _number_text(value: float, x: float, tol: float | None) -> str:
    text = format(Decimal(repr(value)).quantize(Decimal(1).scaleb(_exponent(x, tol))), "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if float(text) == 0 else text


def _solved_steps(
    steps: list[dict[str, Any]], step: str, name: str, value: str, goal: str
) -> list[dict[str, Any]]:
    solved = copy.deepcopy(steps)
    for item in solved:
        if item["id"] == step:
            item["inputs"][name] = f"{value} (assumed: solved so that {goal})"
    return solved
