"""Specific heat in the material table: sourced values for each material family, the property
names that find it, and a value that goes straight into the batch-heating formula."""

from __future__ import annotations

import math

from mechcalc import adapter, engine, materials

BTU_PER_LB_F = 4186.8  # J/(kg·K) per Btu/(lb·°F)


def _values(name: str) -> list[dict]:
    result = materials.lookup(name, "specificHeat")
    assert "values" in result, result
    return result["values"]


def _number(entry: dict) -> float:
    return float(entry["value"].split()[0])


def test_specific_heat_covers_the_material_families():
    families = {}
    for material in materials.materials():
        if "specificHeat" in material["properties"]:
            families.setdefault(material["family"], []).append(material["id"])
    for family in (
        "carbon steel",
        "alloy steel",
        "structural steel",
        "stainless steel",
        "aluminium alloy",
        "copper",
        "copper alloy",
        "cast iron",
        "titanium alloy",
        "plastic",
    ):
        assert family in families, family
    # Brass and bronze are both among the copper alloys.
    assert {"C36000-H02", "C51000", "C93200"} <= set(families["copper alloy"])


def test_every_specific_heat_is_sourced_in_joules_per_kilogram_kelvin():
    known = materials.sources()
    for material in materials.materials():
        for entry in material["properties"].get("specificHeat", []):
            assert entry["unit"] == "J/(kg·K)", material["id"]
            assert entry["source"] in known and entry["locator"].strip()
            assert entry["basis"] == "typical"
            # Metals 300-1000, plastics 1000-2500 J/(kg·K).
            assert 300 <= entry["value"] <= 2500, (material["id"], entry["value"])


def test_specific_heat_lookup_by_its_names():
    for name in ("specificHeat", "cp", "specific heat capacity", "heat capacity", "비열"):
        result = materials.lookup("SUS304", name)
        assert result["property"] == "specificHeat", name
    value = _values("SUS304")[0]
    assert value["value"].startswith("500 J/(kg·K) (standard: SUS304 typical, ")
    assert value["kind"] == "specificHeat"
    assert materials.KINDS["specificHeat"] == "specificHeat"
    assert "specificHeat" in materials.lookup()["properties"]


def test_specific_heat_values_as_printed_or_converted():
    # Ovako C45 prints 460-480 J/(kg·K): the lower end, with the range.
    entry = _values("S45C-N")[0]
    assert _number(entry) == 460 and entry["range"] == "460-480 J/(kg·K)"
    # copper.org prints 0.09 Btu/(lb·°F) for C36000 and 0.092 for C11000.
    assert math.isclose(_number(_values("C36000")[0]), round(0.09 * BTU_PER_LB_F, 1))
    assert math.isclose(_number(_values("C11000")[0]), round(0.092 * BTU_PER_LB_F, 1))
    # Carpenter 440C: 0.1100 Btu/(lb·°F) = 460.5 J/(kg·K).
    assert math.isclose(_number(_values("440C")[0]), 460.5)
    # Ensinger and Röchling print J/(g·K) and kJ/(kg·K).
    assert _number(_values("POM-C")[0]) == 1400
    assert _number(_values("UHMW-PE")[0]) == 1900
    # TIMET: 0.580 J/(g·K) at 20 °C for Ti-6Al-4V.
    assert _number(_values("Ti-6Al-4V")[0]) == 580


def test_new_metals_resolve_by_common_names():
    assert materials.lookup("titanium")["material"] == "Ti-6Al-4V"
    assert materials.lookup("copper")["material"] == "C11000"
    bronze = materials.lookup("bronze")
    assert {m["material"] for m in bronze["matches"]} == {"C51000", "C93200"}


def test_specific_heat_feeds_batch_heating():
    # 10 kg of A6061-T6 from 20 °C to 120 °C: Q = 10 × 896 × 100 = 896 kJ.
    cp = _values("A6061-T6")[0]["value"]
    formula = "fluid.batch-heating.v1"
    nodes = {
        name: adapter.parse_input(formula, name, raw, allow_reference=False)
        for name, raw in {
            "mass": "10 kg",
            "specificHeat": cp,
            "initialTemperature": "20 °C",
            "finalTemperature": "120 °C",
        }.items()
    }
    assert nodes["specificHeat"]["source"] == "standard_table"
    result = engine.evaluate(formula, nodes)
    assert result["status"] == "ok", result
    assert math.isclose(result["artifact"]["outputs"]["heatRequired"]["value"], 896e3)


def test_structural_carbon_steel_uses_the_eurocode_curve():
    # EN 1993-1-2 Eq. (3.2a) at 20 °C: 425 + 0.773·20 − 1.69e-3·20² + 2.22e-6·20³ = 439.8.
    for grade in ("SS400", "A36"):
        entry = _values(grade)[0]
        assert _number(entry) == 440 and entry["source"] == "EN1993-1-2"
