"""Parameter sweeps over a calculation chain.

One input of one step is varied over a range; the chain is recomputed by the engine at every
point, and the requested outputs are tabulated. A check such as "critical speed at least
3000 rpm" is evaluated at every point, and where it changes from holding to failing between
two grid points the boundary is located by bisection, so the answer can say "the lead may go
up to 12.6 mm" rather than "somewhere between 12 and 13 mm".
"""

from __future__ import annotations

import copy
import math
from typing import Any

from . import adapter, engine

MAX_POINTS = 101
MAX_CHECKS = 5
BISECTIONS = 40


class SweepError(ValueError):
    pass


def _split(reference: str, what: str) -> tuple[str, str]:
    step, sep, name = reference.strip().removeprefix("=").partition(".")
    if not sep or not step or not name:
        raise SweepError(f"{what} must be written 'step.name', got {reference!r}.")
    return step, name


def _quantity(text: Any, what: str) -> tuple[float, str | None]:
    match = adapter.NUMBER.match(str(text).strip())
    if not match:
        raise SweepError(f"{what}: write a number with its unit, e.g. '20 mm'.")
    return float(match.group(1)), (match.group(2) or None)


def _grid(start: float, stop: float, points: int, scale: str) -> list[float]:
    if points == 1:
        return [start]
    if scale == "log":
        if start <= 0 or stop <= 0:
            raise SweepError("A log sweep needs a positive range.")
        a, b = math.log(start), math.log(stop)
        return [math.exp(a + (b - a) * i / (points - 1)) for i in range(points)]
    return [start + (stop - start) * i / (points - 1) for i in range(points)]


class _Chain:
    """The chain with one input replaced by the swept value."""

    def __init__(self, nodes: list[dict[str, Any]], step: str, name: str, unit: str | None):
        self.nodes = nodes
        self.index = next((i for i, node in enumerate(nodes) if node["id"] == step), None)
        if self.index is None:
            raise SweepError(f"No step named {step!r}.")
        node = nodes[self.index]
        current = node["inputs"].get(name)
        if current is not None and "fromNode" in current:
            raise SweepError(f"{step}.{name} comes from another step and cannot be swept.")
        descriptor = adapter.input_descriptor(node["formulaId"], name)
        if not descriptor:
            raise SweepError(f"{node['formulaId']} has no input {name!r}.")
        if descriptor.get("type") not in ("quantity", "number"):
            raise SweepError(f"{step}.{name} is not numeric.")
        self.name = name
        self.kind = descriptor.get("kind")
        self.unit = adapter.normalize_unit(unit, self.kind) if unit else (current or {}).get("unit")
        if descriptor.get("type") == "quantity" and not self.unit:
            self.unit = "1" if descriptor.get("unit") == "1" else None
            if self.unit is None:
                raise SweepError(f"Give the unit of the range for {step}.{name}.")
        self.source = current or {"source": "user_message"}

    def run(self, x: float) -> dict[str, Any]:
        nodes = copy.deepcopy(self.nodes)
        value = {k: v for k, v in self.source.items() if k in ("source", "assumption")}
        value["value"] = x
        if self.unit:
            value["unit"] = self.unit
        nodes[self.index]["inputs"][self.name] = value
        return engine.evaluate_chain(nodes)


def _outputs(result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {
        f"{item['nodeId']}.{name}": out
        for item in result["results"]
        for name, out in (item["artifact"].get("outputs") or {}).items()
        if isinstance(out, dict)
    }


def _numeric(out: dict[str, Any] | None) -> bool:
    value = (out or {}).get("value")
    return isinstance(value, (int, float)) and not isinstance(value, bool)


class _Check:
    def __init__(self, spec: dict[str, Any], sample: dict[str, dict[str, Any]]):
        self.output = spec["output"].strip().removeprefix("=")
        if self.output not in sample or not _numeric(sample[self.output]):
            raise SweepError(f"Check: {self.output!r} is not a numeric output of the chain.")
        bound = spec.get("at_most") if spec.get("at_most") is not None else spec.get("at_least")
        if bound is None or (spec.get("at_most") is not None and spec.get("at_least") is not None):
            raise SweepError("A check needs exactly one of at_most or at_least.")
        self.upper = spec.get("at_most") is not None
        self.text = f"{self.output} {'≤' if self.upper else '≥'} {bound}"
        out = sample[self.output]
        bound = str(bound).strip()
        if bound.startswith("="):
            self.other = bound.removeprefix("=")
            if self.other not in sample or not _numeric(sample[self.other]):
                raise SweepError(f"Check: {self.other!r} is not a numeric output of the chain.")
            if sample[self.other].get("unit") != out.get("unit"):
                raise SweepError(f"Check: {self.output} and {self.other} have different units.")
            self.limit = None
        else:
            self.other = None
            value, unit = _quantity(bound, f"Check on {self.output}")
            unit = adapter.normalize_unit(unit, out.get("kind")) if unit else out.get("unit")
            if unit != out.get("unit"):
                converted = adapter.convert(out.get("kind"), value, unit, out.get("unit"))
                if converted is None:
                    raise SweepError(f"Check: cannot convert {bound!r} to {out.get('unit')}.")
                value = converted
            self.limit = value

    def margin(self, outputs: dict[str, dict[str, Any]]) -> float | None:
        out = outputs.get(self.output)
        limit = self.limit if self.other is None else (outputs.get(self.other) or {}).get("value")
        if not _numeric(out) or not isinstance(limit, (int, float)):
            return None
        return limit - out["value"] if self.upper else out["value"] - limit


def run(
    nodes: list[dict[str, Any]],
    vary: str,
    start: str,
    stop: str,
    points: int = 21,
    scale: str = "linear",
    track: list[str] | None = None,
    checks: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    try:
        step, name = _split(vary, "vary")
        a, unit_a = _quantity(start, "start")
        b, unit_b = _quantity(stop, "stop")
        if unit_a and unit_b and unit_a != unit_b:
            raise SweepError("Give start and stop in the same unit.")
        if not 1 <= points <= MAX_POINTS:
            raise SweepError(f"points must be 1..{MAX_POINTS}.")
        if len(checks or []) > MAX_CHECKS:
            raise SweepError(f"At most {MAX_CHECKS} checks.")
        chain = _Chain(nodes, step, name, unit_a or unit_b)
        grid = _grid(a, b, points, scale)

        runs = [(x, chain.run(x)) for x in grid]
        sample = next((_outputs(r) for _, r in runs if r.get("status") == "ok"), None)
        if sample is None:
            return {
                "status": "error",
                "code": "invalid_input",
                "message": runs[0][1].get("message"),
            }
        parsed_checks = [_Check(spec, sample) for spec in checks or []]
        if track:
            tracked = [t.strip().removeprefix("=") for t in track]
            missing = [t for t in tracked if t not in sample or not _numeric(sample[t])]
            if missing:
                raise SweepError(f"Not numeric outputs of the chain: {', '.join(missing)}.")
        else:
            last = nodes[-1]["id"]
            tracked = [k for k, out in sample.items() if k.startswith(f"{last}.") and _numeric(out)]
        for check in parsed_checks:
            for key in (check.output, check.other):
                if key and key not in tracked:
                    tracked.append(key)
    except SweepError as exc:
        return {"status": "error", "code": "invalid_input", "message": str(exc)}
    except adapter.InputError as exc:
        return adapter.input_error(exc)

    # Show each tracked output in the unit an engineer reads it in.
    shown_unit: dict[str, str] = {}
    for key in tracked:
        shown = adapter.display(sample[key])
        shown_unit[key] = shown[1] if shown else (sample[key].get("unit") or "")

    def shown_value(out: dict[str, Any]) -> float | None:
        if not _numeric(out):
            return None
        target = adapter.display(out)
        value = target[0] if target else out["value"]
        return float(f"{value:.6g}")

    x_label = f"{name} [{chain.unit}]" if chain.unit and chain.unit != "1" else name
    columns = [x_label] + [
        f"{key} [{shown_unit[key]}]" if shown_unit[key] not in ("", "1") else key for key in tracked
    ]
    if parsed_checks:
        columns.append("checks ok")
    rows, errors, states = [], [], []
    for x, result in runs:
        if result.get("status") != "ok":
            errors.append(
                {
                    "at": f"{adapter.fmt(x)} {chain.unit or ''}".strip(),
                    "message": result.get("message"),
                }
            )
            states.append(None)
            continue
        outputs = _outputs(result)
        row: list[Any] = [float(f"{x:.6g}")] + [shown_value(outputs.get(k)) for k in tracked]
        margins = [check.margin(outputs) for check in parsed_checks]
        state = [m is not None and m >= 0 for m in margins]
        if parsed_checks:
            row.append(all(state))
        rows.append(row)
        states.append(state)

    summaries = []
    for index, check in enumerate(parsed_checks):
        boundaries = []
        for (x0, _), (x1, _), s0, s1 in zip(runs, runs[1:], states, states[1:], strict=False):
            if s0 is None or s1 is None or s0[index] == s1[index]:
                continue
            lo, hi, lo_ok = x0, x1, s0[index]
            for _ in range(BISECTIONS):
                mid = math.sqrt(lo * hi) if scale == "log" else (lo + hi) / 2
                result = chain.run(mid)
                margin = check.margin(_outputs(result)) if result.get("status") == "ok" else None
                if margin is None:
                    break
                if (margin >= 0) == lo_ok:
                    lo = mid
                else:
                    hi = mid
            boundaries.append(f"{adapter.fmt((lo + hi) / 2)} {chain.unit or ''}".strip())
        held = [s[index] for s in states if s is not None]
        summaries.append(
            {
                "check": check.text,
                "holds": "everywhere" if all(held) else "nowhere" if not any(held) else "partly",
                "boundaries": boundaries,
            }
        )

    markdown = "\n".join(
        ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
        + [
            "| "
            + " | ".join(
                "✓" if c is True else "✗" if c is False else "" if c is None else adapter.fmt(c)
                for c in row
            )
            + " |"
            for row in rows
        ]
    )
    return adapter.compact(
        {
            "status": "ok",
            "varied": f"{step}.{name}",
            "columns": columns,
            "rows": rows,
            "checks": summaries,
            "errors": errors,
            "table": markdown,
        }
    )
