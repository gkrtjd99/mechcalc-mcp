"""Every unit the table lists converts to every other unit of its quantity, and compound units
convert by their dimensions."""

from __future__ import annotations

import math

import pytest

from mechcalc import mcp_server as m
from mechcalc import units


def test_every_unit_converts_to_every_other_unit_of_its_quantity():
    failures = []
    for kind in units.canonical_unit_by_kind:
        if kind in ("ratio", "count"):
            continue
        names = units.list_units_for_kind(kind)
        for source in names:
            for target in names:
                result = m.convert_unit(f"1 {source}", target)
                if result.get("status") == "error" and "reference differs" not in result["message"]:
                    failures.append((kind, source, target, result["message"]))
    assert not failures, failures[:10]


@pytest.mark.parametrize(
    ("value", "target", "expected"),
    [
        ("20 °C", "K", 293.15),
        ("68 degF", "°C", 20),
        ("10 Δ°C", "Δ°F", 18),
        ("29000 ksi", "GPa", 199.948),
        ("1 kWh", "MJ", 3.6),
        ("1 mile", "km", 1.609344),
        ("2 h", "min", 120),
        ("1 atm", "kPa", 101.325),
        ("760 Torr", "atm", 1),
        ("1 kip", "kN", 4.4482216),
        ("1 oz-in", "N·mm", 7.0615518),
        ("100 cfm", "m³/h", 169.9011),
        ("1 kgf*cm*s^2", "kg*m^2", 0.0980665),
        ("1 lb*in^2", "kg·cm²", 2.9263965),
        ("1 BTU*in/(h*ft^2*°F)", "W/(m·K)", 0.1442279),
        ("10 cSt", "mm²/s", 10),
        ("1 V/krpm", "V·s/rad", 0.0095492966),
        ("1 N·m/arcmin", "N·m/rad", 3437.7468),
        ("1 lbf/in", "N/mm", 0.17512684),
        ("1 J", "N·m", 1),
        # Compound units the table does not list, by their dimensions.
        ("1 N*m*s", "kg*m^2/s", 1),
        ("1000 W", "J/s", 1000),
        ("1 lbf*s/in^2", "Pa*s", 6894.757),
        ("10 N-m", "lbf-in", 88.507457),
        ("1 mm^3/s", "L/min", 6e-5),
        ("1 A*s", "C", 1),
    ],
)
def test_conversions(value, target, expected):
    result = m.convert_unit(value, target)
    assert math.isclose(result["value"], expected, rel_tol=1e-6), result


@pytest.mark.parametrize(
    ("value", "target", "reason"),
    [
        ("3000 rpm", "Hz", "different quantities"),
        ("20 °C", "Δ°C", "temperature with an offset"),
        ("1 kgf", "kg", "different quantities"),
        ("1 N*m/rad", "N*m", "different quantities"),
        ("5 MN·m", "N·m", "Ambiguous unit prefix"),
        ("6 bar(g)", "bar(a)", "reference differs"),
    ],
)
def test_refusals_say_why(value, target, reason):
    result = m.convert_unit(value, target)
    assert result["status"] == "error" and reason in result["message"], result


@pytest.mark.parametrize(
    ("value", "target", "shown"),
    [
        ("20 degC", "K", "293.15 K"),
        ("1 kgf*cm", "N*m", "0.0980665 N·m"),
        ("1500 rpm", "rad/s", "157.0796 rad/s"),
        ("1 in", "mm", "25.4 mm"),
    ],
)
def test_converted_text_keeps_the_digits(value, target, shown):
    assert m.convert_unit(value, target)["result"] == shown
