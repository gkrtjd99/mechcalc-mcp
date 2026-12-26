"""Formula reference pages, generated from the catalog.

``python -m mechcalc.docs [DIR]`` writes one Markdown page per formula family (the part of the
id before the first dot) and an index, by default to ``docs/formulas``. Every page is rendered
from the same records the engine evaluates, so the reference cannot drift from the code; the
test suite checks that the committed pages match.
"""

from __future__ import annotations

import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any

from . import adapter, engine
from .numeric import number_text

STATUS = {
    "source_verified": "equation checked against its cited source",
    "golden_tested": "tested against worked reference cases",
    "review_required": "implemented, equation-level review pending",
    "estimate_only": "rough sizing estimate only",
}
LEVEL = {"sizing": "sizing", "indicative": "indicative"}

FAMILIES = {
    "ballscrew": "Ball screws",
    "bearing": "Rolling bearings",
    "belt": "Timing belts",
    "conveyor": "Conveyors",
    "coupling": "Couplings",
    "electrical": "Electrical",
    "fluid": "Fluids and piping",
    "gearbox": "Gearboxes",
    "geometry": "Geometry",
    "gripper": "Grippers",
    "joint": "Bolted joints",
    "lighting": "Lighting",
    "linear-guide": "Linear guides",
    "mechanics": "General mechanics",
    "motion": "Motion profiles",
    "optics": "Optics",
    "pneumatic": "Pneumatics",
    "pressure": "Pressure vessels",
    "rack-pinion": "Rack and pinion",
    "rotary": "Rotary shafts",
    "servo": "Servo motors and drives",
    "shock": "Shock absorbers",
    "spring": "Springs",
    "structure": "Structures and vibration",
    "transmission": "Transmissions",
    "vacuum": "Vacuum",
}


def family(formula_id: str) -> str:
    return formula_id.split(".", 1)[0]


def runnable() -> list[dict[str, Any]]:
    return [f for f in engine.formulas() if engine.is_runnable(f)]


def _cell(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def _value(value: Any) -> str:
    if isinstance(value, dict) and value.get("type") == "quantity":
        unit = value.get("unit")
        return _value(value.get("value")) + ("" if unit in (None, "1") else f" {unit}")
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int | float):
        return number_text(value)
    return str(value)


def _unit(d: dict[str, Any]) -> str:
    if d.get("type") != "quantity":
        return "–"
    unit = d.get("unit")
    unit = "–" if unit in (None, "1") else unit
    reference = d.get("pressureReference")
    return f"{unit} ({reference})" if reference else unit


def _requirement(d: dict[str, Any]) -> str:
    notes = []
    when = d.get("when")
    if when:
        notes.append(adapter._condition(when))
    elif d.get("required") is False:
        notes.append("optional")
    else:
        notes.append("required")
    default = d.get("default")
    if isinstance(default, dict) and default.get("kind") == "literal":
        notes.append(f"default {_value(default.get('value'))}")
    elif isinstance(default, dict) and default.get("kind") == "copy":
        notes.append(f"defaults to {default.get('from')}")
    return "; ".join(notes)


def _allowed(d: dict[str, Any]) -> str:
    values = d.get("allowedValues")
    return ", ".join(f"`{_value(v)}`" for v in values) if values else ""


def _kind(d: dict[str, Any]) -> str:
    return d.get("kind") or d.get("type") or ""


def _bullets(title: str, items: list[str] | None) -> list[str]:
    if not items:
        return []
    return [f"**{title}**", "", *(f"- {item}" for item in items), ""]


def _anchor(formula_id: str) -> str:
    return formula_id.replace(".", "").lower()


def render_formula(formula: dict[str, Any]) -> list[str]:
    d = engine.describe(formula)
    fid = d["formulaId"]
    v = d["verification"]
    english = formula.get("titleEn")
    heading = f"{english} ({d['title']})" if english and english != d["title"] else d["title"]
    lines = [
        f'<a id="{_anchor(fid)}"></a>',
        f"### {heading}",
        "",
        f"`{fid}` · {LEVEL.get(v.get('level'), v.get('level'))} · "
        f"**{v.get('status')}** ({STATUS.get(v.get('status'), '')})",
        "",
    ]
    if d.get("summary"):
        lines += [d["summary"], ""]
    if d.get("latex"):
        lines += ["```math", d["latex"], "```", ""]
    rows = ["| Input | Quantity | Unit | Use | Allowed values |", "|---|---|---|---|---|"]
    rows += [
        f"| `{name}` | {_cell(_kind(i))} | {_cell(_unit(i))} | {_cell(_requirement(i))} "
        f"| {_cell(_allowed(i))} |"
        for name, i in d["inputs"].items()
    ]
    lines += [*rows, ""]
    rows = ["| Output | Quantity | Unit |", "|---|---|---|"]
    rows += [
        f"| `{name}` | {_cell(_kind(o))} | {_cell(_unit(o))} |" for name, o in d["outputs"].items()
    ]
    lines += [*rows, ""]
    lines += _bullets("Assumptions", d.get("assumptions"))
    lines += _bullets("Applies when", d.get("applicability"))
    lines += _bullets("Limitations", d.get("limitations"))
    basis = []
    if v.get("method"):
        basis.append(v["method"])
    basis += [
        f"`{s.get('sourceId')}`: {s.get('locator')}"
        if s.get("locator")
        else f"`{s.get('sourceId')}`"
        for s in v.get("sourceLocators") or []
    ]
    if v.get("goldenTests"):
        basis.append("Golden tests: " + ", ".join(f"`{t}`" for t in v["goldenTests"]))
    lines += _bullets("Basis", basis)
    call = {"formula_id": fid, "inputs": adapter.template(fid)}
    lines += [
        "<details><summary>Fill-in template for <code>calculate</code></summary>",
        "",
        "```json",
        json.dumps(call, ensure_ascii=False, indent=2),
        "```",
        "",
        "</details>",
        "",
    ]
    return lines


def render_family(name: str, members: list[dict[str, Any]]) -> str:
    title = FAMILIES.get(name, name)
    lines = [
        f"# {title}",
        "",
        "Generated by `python -m mechcalc.docs` from the formula catalog; do not edit by hand.",
        "[All formulas](README.md)",
        "",
    ]
    lines += [f"- [{f.get('titleEn') or f['title']}](#{_anchor(f['id'])})" for f in members]
    lines.append("")
    for formula in members:
        lines += render_formula(formula)
    return "\n".join(lines).rstrip() + "\n"


def render_index(groups: dict[str, list[dict[str, Any]]]) -> str:
    total = sum(len(m) for m in groups.values())
    lines = [
        "# Formula reference",
        "",
        "Generated by `python -m mechcalc.docs` from the formula catalog; do not edit by hand.",
        "",
        f"{total} formulas in {len(groups)} families. Each entry gives what the formula computes,",
        "its equation, every input with its unit and whether it is required, the outputs, the",
        "assumptions and limits, where the formula comes from, and a template to fill in.",
        "",
        "Verification status:",
        "",
        *(f"- **{k}**: {text}" for k, text in STATUS.items()),
        "",
        "Units in the tables are the engine's base units; any unit of the same quantity works",
        "(`10 mm`, `0.4 in`). Pressures marked (absolute), (gauge) or (differential) must be",
        "given in that reference.",
        "",
    ]
    for name, members in groups.items():
        page = f"{name}.md"
        lines += [
            f"## [{FAMILIES.get(name, name)}]({page})",
            "",
            "| Formula | Computes | Status |",
            "|---|---|---|",
        ]
        for f in members:
            title = f.get("titleEn") or f["title"]
            outputs = ", ".join(f"`{o}`" for o in f.get("outputs") or {})
            status = engine.describe(f)["verification"].get("status")
            lines.append(
                f"| [{_cell(title)}]({page}#{_anchor(f['id'])})<br>`{f['id']}` | {outputs} "
                f"| {status} |"
            )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def pages() -> dict[str, str]:
    """Every page by file name: ``README.md`` and one ``<family>.md`` per family."""
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for formula in runnable():
        groups[family(formula["id"])].append(formula)
    groups = dict(sorted(groups.items()))
    out = {f"{name}.md": render_family(name, members) for name, members in groups.items()}
    out["README.md"] = render_index(groups)
    return out


def write(directory: Path) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    written = []
    for name, text in pages().items():
        path = directory / name
        path.write_text(text, encoding="utf-8")
        written.append(path)
    return written


def main(argv: list[str] | None = None) -> None:
    args = sys.argv[1:] if argv is None else argv
    directory = Path(args[0]) if args else Path("docs/formulas")
    written = write(directory)
    print(f"wrote {len(written)} pages to {directory}")


if __name__ == "__main__":
    main()
