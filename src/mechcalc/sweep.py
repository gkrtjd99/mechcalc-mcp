"""Parameter sweeps over a calculation chain.

One input of one step is varied over a range; the chain is recomputed by the engine at every
point, and the requested outputs are tabulated. A check such as "critical speed at least
3000 rpm" is evaluated at every point, and where it changes from holding to failing between
two grid points the boundary is located by bisection, so the answer can say "the lead may go
up to 12.6 mm" rather than "somewhere between 12 and 13 mm". Each boundary is given as text to
7 significant digits and as the numeric bracket [lo, hi] the bisection ended with. If the
engine rejects a point inside that interval, the bisection stops and the boundary is reported
as "between lo and hi (not located)".

A bound written without a unit is read in the unit the table shows for that output (rpm for a
speed, kPa(a) for an absolute pressure); a pressure bound with a unit must carry the same
reference (gauge, absolute or differential) as the output.
"""

from __future__ import annotations

import copy
import math
from typing import Any

from . import adapter, engine
from .units import normalize_unit_token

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
    try:
        parts = adapter.split_number(str(text), what)
    except adapter.InputError as exc:
        raise SweepError(str(exc)) from None
    if not parts:
        raise SweepError(f"{what}: write a number with its unit, e.g. '20 mm'.")
    return float(parts[0]), (parts[1] or None)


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
        if value.get("source") == "standard_table":  # a swept value is no longer the table's
            value = {"source": "user_message"}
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


def _finite(out: dict[str, Any] | None) -> bool:
    return _numeric(out) and math.isfinite(out["value"])  # type: ignore[index]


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
            other = sample[self.other]
            if other.get("unit") != out.get("unit") or other.get("pressureReference") != out.get(
                "pressureReference"
            ):
                raise SweepError(f"Check: {self.output} and {self.other} have different units.")
            self.limit = None
        else:
            self.other = None
            value, unit = _quantity(bound, f"Check on {self.output}")
            shown = adapter.display(out)
            column = shown[1] if shown else out.get("unit")
            if unit is None:
                unit = column  # a bare number is read in the unit the table shows
            else:
                unit = adapter.normalize_unit(unit, out.get("kind"))
            reference = out.get("pressureReference") if out.get("kind") == "pressure" else None
            if reference:
                try:
                    given = normalize_unit_token("pressure", unit).get("pressureReference")
                except Exception:  # noqa: BLE001 - an unknown unit is reported below
                    given = None
                if given != reference:
                    example = {"gauge": "6 bar(g)", "absolute": "700 kPa(a)"}.get(
                        reference, "50 kPa(d)"
                    )
                    raise SweepError(
                        f"Check on {self.output}: the output is {reference} pressure; write "
                        f"the bound with that reference, e.g. {example!r} (got {bound!r})."
                    )
            stored = adapter.stored_unit(out)
            if unit and unit not in (stored, out.get("unit"), "1"):
                converted = adapter.convert(out.get("kind"), value, unit, stored)
                if converted is None:
                    raise SweepError(f"Check: cannot convert {bound!r} to {column}.")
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
        first_ok = next((r for _, r in runs if r.get("status") == "ok"), None)
        if first_ok is None:
            failed = adapter.error(runs[0][1])
            failed["message"] = f"Every point failed; at {start}: {failed.get('message')}"
            return failed
        # One output record per key, taken where its value is finite, to choose display units.
        sample = _outputs(first_ok)
        for _, result in runs:
            if result.get("status") == "ok":
                for key, out in _outputs(result).items():
                    if key in sample and _finite(out) and not _finite(sample[key]):
                        sample[key] = out
        parsed_checks = [_Check(spec, sample) for spec in checks or []]
        if track:
            tracked = [t.strip().removeprefix("=") for t in track]
            missing = [t for t in tracked if t not in sample or not _numeric(sample[t])]
            if missing:
                raise SweepError(f"Not numeric outputs of the chain: {', '.join(missing)}.")
        else:
            last = first_ok["results"][-1]["nodeId"]
            tracked = [k for k, out in sample.items() if k.startswith(f"{last}.") and _numeric(out)]
        for check in parsed_checks:
            for key in (check.output, check.other):
                if key and key not in tracked:
                    tracked.append(key)
    except SweepError as exc:
        return {"status": "error", "code": "invalid_input", "message": str(exc)}
    except adapter.InputError as exc:
        return adapter.input_error(exc)

    # Show each tracked output in the unit an engineer reads it in, the same unit on every row.
    shown_unit: dict[str, str] = {}
    for key in tracked:
        shown = adapter.display(sample[key])
        shown_unit[key] = shown[1] if shown else (sample[key].get("unit") or "")

    def shown_value(out: dict[str, Any] | None, key: str) -> float | None:
        if not _numeric(out):
            return None
        if not math.isfinite(out["value"]):
            return out["value"]
        value = adapter.in_unit(out, shown_unit[key]) if out.get("type") == "quantity" else None
        value = out["value"] if value is None else value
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
            failed = adapter.error(result)
            failed.pop("status", None)
            errors.append({"at": f"{adapter.fmt(x)} {chain.unit or ''}".strip(), **failed})
            states.append(None)
            continue
        outputs = _outputs(result)
        row: list[Any] = [float(f"{x:.6g}")] + [shown_value(outputs.get(k), k) for k in tracked]
        margins = [check.margin(outputs) for check in parsed_checks]
        state = [m is not None and m >= 0 for m in margins]
        if parsed_checks:
            row.append(all(state))
        rows.append(row)
        states.append(state)

    unit_text = f" {chain.unit}" if chain.unit and chain.unit != "1" else ""
    summaries = []
    for index, check in enumerate(parsed_checks):
        boundaries, brackets = [], []
        for (x0, _), (x1, _), s0, s1 in zip(runs, runs[1:], states, states[1:], strict=False):
            if s0 is None or s1 is None or s0[index] == s1[index]:
                continue
            lo, hi, lo_ok = x0, x1, s0[index]
            located = True
            for _ in range(BISECTIONS):
                mid = math.sqrt(lo * hi) if scale == "log" else (lo + hi) / 2
                result = chain.run(mid)
                margin = check.margin(_outputs(result)) if result.get("status") == "ok" else None
                if margin is None:
                    located = False
                    break
                if (margin >= 0) == lo_ok:
                    lo = mid
                else:
                    hi = mid
            a, b = sorted((lo, hi))
            brackets.append([a, b])
            if located:
                mid = math.sqrt(a * b) if scale == "log" else (a + b) / 2
                boundaries.append(f"{mid:.7g}{unit_text}")
            else:
                boundaries.append(f"between {a:.7g} and {b:.7g}{unit_text} (not located)")
        held = [s[index] for s in states if s is not None]
        summaries.append(
            {
                "check": check.text,
                "holds": "everywhere" if all(held) else "nowhere" if not any(held) else "partly",
                "boundaries": boundaries,
                "brackets": brackets,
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
