"""Every export format prints the same sheet: the sections, columns and vocabulary of
docs/templates/README.md, in English or Korean."""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import pytest

from mechcalc import adapter, report, sheet
from mechcalc import mcp_server as m

DOCS = Path(__file__).resolve().parent.parent / "docs"
CHAIN = sheet._sample_chain("typical ball screw")
HEADER = {"project": "Gantry line 2", "document": "CALC-Z-001", "revision": "A"}


def build(fmt: str = "markdown", lang: str = "en", header: dict | None = None) -> dict:
    nodes = adapter.build_nodes(CHAIN)
    built = report.build(nodes, "Z-axis drive check", fmt=fmt, lang=lang, header=header)
    assert built["status"] == "ok", built
    return built


def test_samples_are_current():
    for name, text in sheet.samples().items():
        path = DOCS / name
        assert path.exists() and path.read_bytes() == text.encode("utf-8"), (
            f"docs/{name} is stale; run: uv run python -m mechcalc.docs"
        )


@pytest.mark.parametrize("lang", ["en", "ko"])
def test_markdown_and_html_have_every_section_in_order(lang):
    labels = sheet.LABELS[lang]
    keys = ["results", "inputs", "confirm", "review", "steps", "references", "replay"]
    markdown = build("markdown", lang)["text"]
    page = build("html", lang)["text"]
    headings = [f"## {i}. {labels[k]}" for i, k in enumerate(keys, 1)]
    assert [markdown.index(h) for h in headings] == sorted(markdown.index(h) for h in headings)
    assert [page.index(f"<h2>{i}. {labels[k]}</h2>") for i, k in enumerate(keys, 1)] == sorted(
        page.index(f"<h2>{i}. {labels[k]}</h2>") for i, k in enumerate(keys, 1)
    )
    assert page.startswith("<!DOCTYPE html>") and f'<html lang="{lang}">' in page
    assert "### 5.3 " in markdown and "$$" in markdown


def test_korean_labels_and_formula_text():
    text = build("markdown", "ko")["text"]
    assert "## 2. 입력 목록" in text and "| 효율 (efficiency) | 0.9 | **가정값** |" in text
    assert "연결값: screw.loadTorque" in text and "### 5.1 볼스크류" in text
    assert "**가정**" in text and "효율은 선택한 운전 방향의 값입니다." in text


def test_csv_has_fixed_columns_bom_and_exact_values():
    text = build("csv", header=HEADER)["text"]
    assert text.startswith("\ufeff")
    rows = list(csv.DictReader(io.StringIO(text.lstrip("\ufeff"))))
    assert list(rows[0]) == list(sheet.CSV_COLUMNS)
    assert {r["section"] for r in rows} == {
        "header", "result", "input", "confirm", "review", "step", "reference"
    }  # fmt: skip
    lead = next(r for r in rows if r["section"] == "input" and r["item"] == "lead")
    assert (lead["value"], lead["unit"], lead["si_value"], lead["si_unit"]) == (
        "10",
        "mm",
        "0.01",
        "m",
    )
    linked = next(r for r in rows if r["section"] == "input" and r["item"] == "loadTorque")
    assert linked["provenance"] == "linked" and linked["note"] == "screw.loadTorque"
    current = next(r for r in rows if r["section"] == "result")
    assert float(current["si_value"]) == 300 * 0.01 / (2 * 3.141592653589793 * 0.9) / 4.75 / 0.5
    assert {r["provenance"] for r in rows if r["section"] == "input"} <= set(sheet.PROVENANCE)


def test_json_round_trips_and_replay_verifies():
    data = json.loads(build("json")["text"])
    assert data["schema"] == "mechcalc.sheet.v1"
    assert data["results"][0]["value"]["unit"] == "A"
    assert data["toConfirm"][0]["reason"] == "typical ball screw"
    assert report.verify(data["replay"])["match"] is True


def test_header_fields_do_not_change_the_fingerprint():
    plain = build("json")
    signed = build("json", header={**HEADER, "checked": "J. Kim", "date": "2027-01-05"})
    assert plain["replay"]["fingerprint"] == signed["replay"]["fingerprint"]
    assert '"checked": "J. Kim"' in signed["text"]


def test_bad_format_and_language_are_refused():
    nodes = adapter.build_nodes(CHAIN)
    assert report.build(nodes, fmt="pdf")["code"] == "invalid_input"
    assert report.build(nodes, lang="de")["code"] == "invalid_input"


def test_sweep_exports():
    step = m.Step(**sheet._SAMPLE_SWEEP)
    check = m.Check(output="cs.criticalSpeed", at_least="3000 rpm")
    args = ([step], "cs.supportSpanA", "400 mm", "1200 mm")
    as_json = m.sweep(*args, points=9, checks=[check])
    assert isinstance(as_json, dict) and as_json["status"] == "ok"
    text = m.sweep(*args, points=9, checks=[check], format="markdown", language="ko")
    assert "| cs.criticalSpeed ≥ 3000 rpm | 400 – 777.1744 mm | **777.1744 mm** |" in text
    assert "`cs.supportCoefficient` = 15.1 — 가정값: catalog coefficient" in text
    rows = list(csv.reader(io.StringIO(m.sweep(*args, points=9, checks=[check], format="csv"))))
    assert rows[0][0] == "\ufeffkind" and rows[1] == ["point", "400", "11325", "PASS"]
    assert rows[-1][:2] == ["boundary", "777.1744"] and rows[-1][-1].startswith("PASS→FAIL")


def test_tool_formats_over_mcp():
    steps = [m.Step(**s) for s in CHAIN]
    header = m.SheetHeader(**HEADER)
    page = m.calculation_report(steps, "Z", format="html", language="ko", header=header)
    assert "<b>문서번호</b>CALC-Z-001" in page
    assert m.calculation_report(steps, format="csv").startswith("\ufeffsection,step,item")


def test_cli_report_and_verify(tmp_path, capsys):
    chain = tmp_path / "chain.json"
    chain.write_text(json.dumps({"title": "Z", "header": HEADER, "steps": CHAIN}), "utf-8")
    out = tmp_path / "sheet.json"
    with pytest.raises(SystemExit) as done:
        m.main(["report", str(chain), "--format", "json", "-o", str(out)])
    assert done.value.code == 0
    assert json.loads(out.read_text("utf-8"))["header"]["document"] == "CALC-Z-001"
    with pytest.raises(SystemExit) as done:
        m.main(["verify", str(out)])
    assert done.value.code == 0 and '"match": true' in capsys.readouterr().out
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps([{"id": "x", "formula_id": "nope.v1", "inputs": {}}]), "utf-8")
    with pytest.raises(SystemExit) as done:
        m.main(["report", str(bad)])
    assert done.value.code != 0


def test_standard_values_are_labelled_standard_on_every_format():
    row = m.lookup_standard("metric-thread", "M10")["values"]
    step = {
        "id": "thread",
        "formula_id": "joint.metric-thread-stress-area.v1",
        "inputs": {"nominalDiameter": row["nominalDiameter"], "pitch": row["pitch"]},
    }
    nodes = adapter.build_nodes([step])
    built = report.build(nodes, "M10", fmt="csv")
    rows = list(csv.DictReader(io.StringIO(built["text"].lstrip("\ufeff"))))
    pitch = next(r for r in rows if r["section"] == "input" and r["item"] == "pitch")
    assert pitch["provenance"] == "standard" and "ISO 261/262 coarse pitch" in pitch["note"]
    assert not [r for r in rows if r["section"] == "confirm"]
    korean = report.build(nodes, "M10", lang="ko")["text"]
    assert "규격값: ISO 261/262 coarse pitch, M10" in korean


def test_material_values_are_labelled_standard_not_assumed():
    found = m.lookup_material("6061-T6", "E")
    step = {
        "id": "column",
        "formula_id": "column.euler-critical-load.v1",
        "inputs": {
            "elasticModulus": found["values"][0]["value"],
            "secondMoment": "1000 mm^4",
            "length": "500 mm",
            "effectiveLengthFactor": "1",
        },
    }
    nodes = adapter.build_nodes([step])
    built = report.build(nodes, "Column", fmt="csv")
    rows = list(csv.DictReader(io.StringIO(built["text"].lstrip("\ufeff"))))
    modulus = next(r for r in rows if r["section"] == "input" and r["item"] == "elasticModulus")
    assert modulus["provenance"] == "standard" and "A6061-T6 typical" in modulus["note"]
    assert not [r for r in rows if r["section"] == "confirm"]
