"""The material table: lookups, aliases, refusals, and values that calculate reads as they are."""

from __future__ import annotations

import math
import re

import pytest

from mechcalc import adapter, engine, materials
from mechcalc.units import normalize_unit_token

BASES = {"typical", "minimum", "maximum"}
KINDS = {
    "elasticModulus": "stress",
    "shearModulus": "stress",
    "yieldStrength": "stress",
    "ultimateStrength": "stress",
    "density": "density",
    "thermalExpansion": "linearThermalExpansion",
    "thermalConductivity": "thermalConductivity",
    "maxServiceTemperature": "temperature",
}


def test_every_value_names_its_source_condition_and_basis():
    known = materials.sources()
    for material in materials.materials():
        assert material["properties"], material["id"]
        for prop, entries in material["properties"].items():
            assert prop in materials.PROPERTIES, (material["id"], prop)
            for entry in entries:
                assert entry["basis"] in BASES, (material["id"], prop)
                assert entry["source"] in known, (material["id"], prop)
                assert entry["condition"].strip() and entry["locator"].strip()
                assert isinstance(entry["value"], int | float)
    for source in known.values():
        assert source["url"].startswith("https://") or source["url"].startswith("http://")
        assert not re.search(r"[()\[\]]", source["short"]), source["short"]


def test_aliases_are_unique_per_condition_and_resolve():
    for name in ("S45C", "sm45c", "AISI 1045", "1045"):
        result = materials.lookup(name)
        found = result.get("matches", [result])
        assert all(m["material"].startswith("S45C") for m in found), name
    for name in ("A6061", "6061-T6", "AL6061", "a6061-t6"):
        assert materials.lookup(name)["material"] == "A6061-T6", name
    assert materials.lookup("SUS304")["material"] == materials.lookup("304")["material"]


def test_listing_without_arguments():
    listing = materials.lookup()
    ids = {item["material"] for item in listing["items"]}
    assert {"A6061-T6", "SUS304"} <= ids
    assert len(ids) == len(listing["items"]) >= 12
    assert "elasticModulus" in listing["properties"]


def test_one_property_by_short_name():
    result = materials.lookup("A6061-T6", "E")
    assert result["property"] == "elasticModulus"
    value = result["values"][0]
    assert value["value"].startswith(f"{value['value'].split()[0]} GPa (assumed: A6061-T6 ")
    assert value["source"] in result["sources"]


def test_unknown_material_is_refused_with_suggestions():
    result = materials.lookup("A6016")
    assert result["status"] == "error" and result["code"] == "unknown_material"
    assert "A6061-T6" in result["suggestions"]
    assert materials.lookup("unobtainium")["code"] == "unknown_material"
    assert materials.lookup("A6061-T6", "colour")["code"] == "unknown_property"
    assert materials.lookup(property="E")["code"] == "invalid_input"


def _entries():
    for material in materials.materials():
        for prop in material["properties"]:
            for entry in materials.lookup(material["id"], prop)["values"]:
                yield material["id"], prop, entry["value"]


def test_every_quantity_value_has_a_unit_the_engine_reads():
    for material_id, prop, text in _entries():
        if prop in ("hardness", "elongation"):
            assert "(assumed" not in text
            continue
        match = re.match(r"^(\S+)(?: (.+?))? \(assumed: (.+)\)$", text)
        assert match, (material_id, prop, text)
        assert match.group(3).startswith(material_id)
        unit = match.group(2)
        if prop == "poissonRatio":
            assert unit is None
            continue
        kind = KINDS[prop]
        normalize_unit_token(kind, adapter.normalize_unit(unit, kind))


def _calculate(formula_id: str, inputs: dict[str, str]) -> dict:
    nodes = {
        name: adapter.parse_input(formula_id, name, raw, allow_reference=False)
        for name, raw in inputs.items()
    }
    result = engine.evaluate(formula_id, nodes)
    assert result["status"] == "ok", result
    return adapter.summarize(result["artifact"])


def test_values_feed_calculate_and_stay_marked():
    e = materials.lookup("A6061-T6", "elasticModulus")["values"][0]["value"]
    result = _calculate(
        "column.euler-critical-load.v1",
        {
            "elasticModulus": e,
            "secondMoment": "1000 mm^4",
            "length": "500 mm",
            "effectiveLengthFactor": "1",
        },
    )
    assert "[assumed: A6061-T6 typical" in result["inputs"]["elasticModulus"]
    gpa = float(e.split()[0])
    expected = math.pi**2 * gpa * 1e9 * 1000e-12 / 0.5**2
    assert math.isclose(result["exact"]["criticalLoad"]["value"], expected, rel_tol=1e-12)


@pytest.mark.parametrize("prop", ["density", "yieldStrength", "ultimateStrength"])
def test_strength_and_density_parse_in_their_inputs(prop):
    formula = {
        "density": ("mechanics.rectangular-solid-mass.v1", "density"),
        "yieldStrength": ("shaft.static-minimum-diameter.v1", "yieldStrength"),
        "ultimateStrength": ("fatigue.endurance-limit.v1", "ultimateStrength"),
    }[prop]
    for material in materials.materials():
        if prop not in material["properties"]:
            continue
        for entry in materials.lookup(material["id"], prop)["values"]:
            parsed = adapter.parse_input(*formula, entry["value"], allow_reference=False)
            assert parsed["source"] == "explicit_assumption"
            assert parsed["assumption"].startswith(material["id"])
