"""Standard-part tables: lookups, refusals, '(standard: ...)' provenance and agreement with the
formulas the rows feed."""

from __future__ import annotations

import json
import math
import sys

import anyio
import pytest
from mcp import Client
from mcp.client.stdio import StdioServerParameters

from mechcalc import adapter, engine, mcp_server, report, standards
from mechcalc import sweep as sweeps

TABLES = (
    "metric-thread",
    "parallel-key",
    "roller-chain",
    "timing-belt",
    "v-belt",
    "bolt-property-class",
)


def number(text: str) -> float:
    return float(text.split()[0])


def label(text: str) -> str:
    match = adapter._STANDARD.search(text)
    assert match, text
    return match.group(1)


# --- listing and rows ----------------------------------------------------------------------


def test_lists_every_table_with_its_keys():
    listed = standards.lookup_standard()["tables"]
    assert tuple(listed) == TABLES
    assert "M10x1.25" in listed["metric-thread"]["keys"]
    assert "8x7" in listed["parallel-key"]["keys"]
    assert {"08B", "40"} <= set(listed["roller-chain"]["keys"])
    assert {"MXL", "XL", "L", "T5", "T10", "AT5", "HTD 3M", "HTD 5M", "HTD 8M", "GT2 2mm"} == set(
        listed["timing-belt"]["keys"]
    )
    assert {"Z", "A", "B", "C", "SPZ", "SPA", "SPB"} <= set(listed["v-belt"]["keys"])


@pytest.mark.parametrize("table", TABLES)
def test_every_row_cites_a_document_and_a_locator(table):
    whole = standards.lookup_standard(table)
    assert whole["rows"] and whole["notes"] and whole["sources"]
    for key in whole["rows"]:
        row = standards.lookup_standard(table, key)
        assert row["key"] == key
        assert row["sources"]
        for source in row["sources"]:
            assert "https://" in source and ": " in source
        for value in row["values"].values():
            assert len(label(value)) <= 256


@pytest.mark.parametrize(
    ("table", "key", "canonical", "field", "expected"),
    [
        ("metric-thread", "M10", "M10", "pitch", "1.5 mm"),
        ("metric-thread", "m10 x 1.25", "M10x1.25", "pitch", "1.25 mm"),
        ("metric-thread", "M10x1.5", "M10", "pitch", "1.5 mm"),
        ("metric-thread", "M8×0.75", "M8x0.75", "pitch", "0.75 mm"),
        ("metric-thread", "M1.6", "M1.6", "pitch", "0.35 mm"),
        ("metric-thread", "M64", "M64", "pitch", "6 mm"),
        ("thread", "M12", "M12", "pitchDiameter", "10.863 mm"),
        ("parallel-key", "30 mm", "8x7", "keyWidth", "8 mm"),
        ("parallel-key", "30", "8x7", "shaftKeywayDepth", "4 mm"),
        ("parallel-key", "Ø30.5", "10x8", "hubKeywayDepth", "3.3 mm"),
        ("parallel-key", "6 mm", "2x2", "keyHeight", "2 mm"),
        ("parallel-key", "22 mm", "6x6", "keyWidth", "6 mm"),
        ("parallel-key", "22.1 mm", "8x7", "keyWidth", "8 mm"),
        ("parallel-key", "1 in", "8x7", "keyWidth", "8 mm"),
        ("key", "12x8", "12x8", "keyLengthMax", "140 mm"),
        ("roller-chain", "08B", "08B", "chainPitch", "12.7 mm"),
        ("roller-chain", "08b-1", "08B", "minimumTensileStrength", "18 kN"),
        ("roller-chain", "8B", "08B", "innerWidth", "7.75 mm"),
        ("roller-chain", "ANSI 40", "40", "chainPitch", "0.5 in"),
        ("chain", "#60", "60", "minimumTensileStrength", "7030 lbf"),
        ("timing-belt", "5M", "HTD 5M", "beltPitch", "5 mm"),
        ("timing-belt", "htd-8m", "HTD 8M", "beltPitch", "8 mm"),
        ("timing-belt", "XL", "XL", "beltPitch", "0.2 in"),
        ("timing-belt", "GT2", "GT2 2mm", "beltPitch", "2 mm"),
        ("v-belt", "spa", "SPA", "topWidth", "12.7 mm"),
        ("v-belt", "B", "B", "height", "11 mm"),
    ],
)
def test_row_lookups(table, key, canonical, field, expected):
    row = standards.lookup_standard(table, key)
    assert row["key"] == canonical
    assert row["values"][field].startswith(expected + " (standard: ")


def test_values_are_ready_for_calculate():
    row = standards.lookup_standard("metric-thread", "M10")
    assert row["values"]["pitch"] == "1.5 mm (standard: ISO 261/262 coarse pitch, M10)"
    assert set(row["use_with"]["joint.metric-thread-stress-area.v1"]) == {
        "nominalDiameter",
        "pitch",
    }


def test_shaft_diameter_says_how_it_matched():
    row = standards.lookup_standard("parallel-key", "30 mm")
    assert row["matched"] == "shaft diameter 30 mm"
    assert row["info"]["shaft diameter"] == "over 22 up to 30 mm"


def test_key_without_a_table_finds_the_one_table_that_has_it():
    assert standards.lookup_standard(key="M10x1.25")["table"] == "metric-thread"
    assert standards.lookup_standard(key="08B")["table"] == "roller-chain"
    assert standards.lookup_standard(key="SPZ")["table"] == "v-belt"
    ambiguous = standards.lookup_standard(key="40")
    assert ambiguous["status"] == "error" and "give the table" in ambiguous["message"]


# --- refusals ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("table", "key", "hint"),
    [
        ("metric-thread", "M10x2", "Pitches listed for M10: M10, M10x1.25, M10x1"),
        ("metric-thread", "M11", "ISO 262 selected sizes M1.6–M64"),
        ("metric-thread", "bolt", "'M10' (coarse pitch)"),
        ("parallel-key", "600 mm", "from 6 mm up to 500 mm"),
        ("parallel-key", "5 mm", "from 6 mm up to 500 mm"),
        ("parallel-key", "9x9", "'30 mm' or key size '8x7'"),
        ("roller-chain", "99B", "'08B' (ISO B series)"),
        ("timing-belt", "T20", "'HTD 5M'"),
        ("v-belt", "SPX", "'SPZ'"),
        ("gear", "M10", "Tables: metric-thread"),
    ],
)
def test_unknown_rows_are_refused_with_a_hint(table, key, hint):
    result = standards.lookup_standard(table, key)
    assert result["status"] == "error" and result["code"] == "not_found"
    assert hint in result["message"]


# --- '(standard: ...)' provenance ----------------------------------------------------------


def test_standard_note_is_its_own_provenance():
    parsed = adapter.parse_input(
        "joint.metric-thread-stress-area.v1",
        "pitch",
        "1.5 mm (standard: ISO 261/262 coarse pitch, M10)",
        allow_reference=False,
    )
    assert parsed == {
        "value": 1.5,
        "unit": "mm",
        "source": "standard_table",
        "sourceId": "ISO 261/262 coarse pitch, M10",
    }
    korean = adapter.parse_input(
        "joint.metric-thread-stress-area.v1",
        "pitch",
        "1.5 mm (규격: KS B 0201)",
        allow_reference=False,
    )
    assert korean["source"] == "standard_table" and korean["sourceId"] == "KS B 0201"
    record = adapter.parse_input(
        "joint.metric-thread-stress-area.v1",
        "pitch",
        {"value": 1.5, "unit": "mm", "standard": "ISO 261"},
        allow_reference=False,
    )
    assert record["source"] == "standard_table" and record["sourceId"] == "ISO 261"


def test_a_label_with_parentheses_is_kept_whole():
    row = standards.lookup_standard("metric-thread", "M10")
    text = row["values"]["minorDiameterExternal"]
    parsed = adapter.parse_input(
        "joint.metric-thread-stress-area.v1", "nominalDiameter", text, allow_reference=False
    )
    assert parsed["value"] == 8.16 and parsed["sourceId"].endswith("(computed), M10")


def test_standard_note_mistakes_are_refused():
    with pytest.raises(adapter.InputError, match="say which standard"):
        adapter.parse_input(
            "joint.metric-thread-stress-area.v1",
            "pitch",
            "1.5 mm (standard:)",
            allow_reference=False,
        )
    with pytest.raises(adapter.InputError, match="not both"):
        adapter.parse_input(
            "joint.metric-thread-stress-area.v1",
            "pitch",
            {"value": 1.5, "unit": "mm", "standard": "ISO 261", "assumption": "typical"},
            allow_reference=False,
        )
    missing = engine.evaluate(
        "joint.metric-thread-stress-area.v1",
        {
            "nominalDiameter": {"value": 10, "unit": "mm", "source": "user_message"},
            "pitch": {"value": 1.5, "unit": "mm", "source": "standard_table"},
        },
    )
    assert missing["status"] != "ok" and "sourceId" in json.dumps(missing)


def test_calculate_and_sheet_show_standard_not_assumed():
    row = standards.lookup_standard("metric-thread", "M10")
    inputs = row["use_with"]["joint.metric-thread-stress-area.v1"]
    result = mcp_server.calculate("joint.metric-thread-stress-area.v1", inputs)
    assert result["inputs"]["pitch"] == "1.5 mm [standard: ISO 261/262 coarse pitch, M10]"

    steps = [{"id": "bolt", "formula_id": "joint.metric-thread-stress-area.v1", "inputs": inputs}]
    sheet = report.build(adapter.build_nodes(steps), "M10 bolt")
    assert sheet["status"] == "ok"
    markdown = sheet["markdown"]
    assert "| pitch | 1.5 mm | standard: ISO 261/262 coarse pitch, M10 |" in markdown
    assert "## Assumed values" not in markdown
    replay = json.loads(markdown.split("```json")[1].split("```")[0])
    assert report.verify(replay)["status"] == "ok"


def test_sweeping_a_standard_input_records_the_range_as_given():
    nodes = adapter.build_nodes(
        [
            {
                "id": "bolt",
                "formula_id": "joint.metric-thread-stress-area.v1",
                "inputs": standards.lookup_standard("metric-thread", "M10")["use_with"][
                    "joint.metric-thread-stress-area.v1"
                ],
            }
        ]
    )
    result = sweeps.run(nodes, "bolt.pitch", "1 mm", "2 mm", points=3)
    assert result["status"] == "ok", result


# --- agreement with the formulas -----------------------------------------------------------


@pytest.mark.parametrize("key", list(standards.TABLES["metric-thread"]["rows"]))
def test_thread_rows_agree_with_the_stress_area_formula(key):
    row = standards.lookup_standard("metric-thread", key)
    result = mcp_server.calculate(
        "joint.metric-thread-stress-area.v1", row["use_with"]["joint.metric-thread-stress-area.v1"]
    )
    exact = {name: item["value"] for name, item in result["exact"].items()}
    values = row["values"]
    assert math.isclose(exact["pitchDiameter"] * 1e3, number(values["pitchDiameter"]), abs_tol=5e-4)
    assert math.isclose(
        exact["minorDiameter"] * 1e3, number(values["minorDiameterExternal"]), abs_tol=5e-4
    )
    assert math.isclose(
        exact["tensileStressArea"] * 1e6, number(values["tensileStressArea"]), abs_tol=5e-3
    )
    assert "[standard: " in result["inputs"]["pitch"]


def test_stress_areas_match_the_published_cross_check():
    # The Engineering ToolBox, 'ISO 724 - Metric Threads': M10 58.0 mm², M10x1.25 61.2 mm².
    m10 = number(standards.lookup_standard("metric-thread", "M10")["values"]["tensileStressArea"])
    fine = standards.lookup_standard("metric-thread", "M10x1.25")["values"]["tensileStressArea"]
    assert round(m10, 1) == 58.0 and round(number(fine), 1) == 61.2


@pytest.mark.parametrize(
    ("table", "key", "formula", "extra"),
    [
        (
            "parallel-key",
            "30 mm",
            "key.parallel-key-stress.v1",
            {
                "torque": "100 N*m",
                "shaftDiameter": "30 mm",
                "keyLength": "40 mm",
                "keyYieldStrength": "350 MPa",
            },
        ),
        (
            "roller-chain",
            "08B",
            "chain.drive-geometry.v1",
            {"smallSprocketTeeth": "17", "largeSprocketTeeth": "34", "centreDistance": "400 mm"},
        ),
        (
            "roller-chain",
            "40",
            "chain.drive-geometry.v1",
            {"smallSprocketTeeth": "17", "largeSprocketTeeth": "34", "centreDistance": "400 mm"},
        ),
        (
            "timing-belt",
            "HTD 5M",
            "belt.timing-belt-geometry.v1",
            {"smallPulleyTeeth": "20", "largePulleyTeeth": "40", "centreDistance": "200 mm"},
        ),
        (
            "timing-belt",
            "MXL",
            "belt.timing-belt-geometry.v1",
            {"smallPulleyTeeth": "20", "largePulleyTeeth": "40", "centreDistance": "200 mm"},
        ),
    ],
)
def test_rows_feed_their_formulas(table, key, formula, extra):
    row = standards.lookup_standard(table, key)
    filled = row["use_with"][formula]
    result = mcp_server.calculate(formula, {**extra, **filled})
    assert "results" in result, result
    for name in filled:
        assert "[standard: " in result["inputs"][name]


def test_key_length_range_holds_the_key_size():
    for key, row in standards.TABLES["parallel-key"]["rows"].items():
        b, h = (float(n) for n in key.split("x"))
        assert number(standards.input_text(*row["values"]["keyWidth"])) == b
        assert number(standards.input_text(*row["values"]["keyHeight"])) == h
        assert row["values"]["keyLengthMin"][0] < row["values"]["keyLengthMax"][0]
        assert row["values"]["shaftKeywayDepth"][0] < h


# --- over MCP ------------------------------------------------------------------------------


def test_lookup_standard_over_mcp():
    server = StdioServerParameters(command=sys.executable, args=["-m", "mechcalc.mcp_server"])

    async def body():
        async with Client(server) as client:
            row = await client.call_tool("lookup_standard", {"table": "thread", "key": "M10"})
            missing = await client.call_tool("lookup_standard", {"key": "M11"})
            return row, missing

    row, missing = anyio.run(body)
    assert not row.is_error
    data = json.loads(row.content[0].text)
    assert data["values"]["pitch"] == "1.5 mm (standard: ISO 261/262 coarse pitch, M10)"
    assert json.loads(missing.content[0].text)["status"] == "error"
    assert missing.is_error
