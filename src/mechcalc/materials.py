"""A small table of material properties, each value with its source and condition.

The data lives in ``materials.json`` next to this module and is read once; nothing is fetched
at runtime. Every value names the page it was read from (``locator``) and whether it is a
``typical`` value or a specified ``minimum``. KS/JIS names are matched to AISI/AA/UNS grades
only approximately; the table says so where it pairs them.

``lookup`` returns values written the way ``calculate`` reads them, e.g.
``"68.9 GPa (standard: A6061-T6 typical, NASA 6061 handbook)"``. Where the source prints a
range, the value is its lower end and ``range`` gives both ends.
"""

from __future__ import annotations

import difflib
import json
import re
from functools import cache
from pathlib import Path
from typing import Any

PROVENANCE = "standard"
"""The word put in front of a table value's note: ``calculate`` reads "(standard: ...)" as a
value taken from a sourced table, so the sheet lists it as a standard value, not an assumption."""

PROPERTIES: dict[str, str] = {
    "elasticModulus": "elastic (Young's) modulus E",
    "shearModulus": "shear modulus G",
    "poissonRatio": "Poisson's ratio",
    "density": "density",
    "yieldStrength": "yield strength (0.2 % proof strength)",
    "ultimateStrength": "ultimate tensile strength",
    "elongation": "elongation at break",
    "hardness": "hardness",
    "thermalExpansion": "coefficient of linear thermal expansion",
    "thermalConductivity": "thermal conductivity",
    "maxServiceTemperature": "maximum service temperature (plastics)",
}

_PROPERTY_ALIASES = {
    "e": "elasticModulus",
    "youngsmodulus": "elasticModulus",
    "young": "elasticModulus",
    "modulus": "elasticModulus",
    "tensilemodulus": "elasticModulus",
    "g": "shearModulus",
    "nu": "poissonRatio",
    "poisson": "poissonRatio",
    "v": "poissonRatio",
    "rho": "density",
    "yield": "yieldStrength",
    "sy": "yieldStrength",
    "proofstrength": "yieldStrength",
    "uts": "ultimateStrength",
    "su": "ultimateStrength",
    "tensilestrength": "ultimateStrength",
    "tensile": "ultimateStrength",
    "cte": "thermalExpansion",
    "alpha": "thermalExpansion",
    "k": "thermalConductivity",
    "servicetemperature": "maxServiceTemperature",
    "maxtemperature": "maxServiceTemperature",
}

_UNITLESS = {"poissonRatio"}
_TEXT_ONLY = {"hardness", "elongation"}
"""Properties returned as plain text: no formula takes them, and their units (HB, %) are
not quantities the engine reads."""


def _key(text: str) -> str:
    return re.sub(r"[\s_\-./·]+", "", str(text)).upper()


@cache
def _data() -> dict[str, Any]:
    return json.loads(Path(__file__).with_name("materials.json").read_text(encoding="utf-8"))


def materials() -> list[dict[str, Any]]:
    return _data()["materials"]


def sources() -> dict[str, dict[str, str]]:
    return _data()["sources"]


@cache
def _alias_index() -> dict[str, list[str]]:
    index: dict[str, list[str]] = {}
    for material in materials():
        for name in [material["id"], *material.get("aliases", [])]:
            ids = index.setdefault(_key(name), [])
            if material["id"] not in ids:
                ids.append(material["id"])
    return index


def _by_id(material_id: str) -> dict[str, Any]:
    return next(m for m in materials() if m["id"] == material_id)


def property_name(text: str) -> str | None:
    """The table's property key for 'E', 'yield', 'elasticModulus', ...; None if unknown."""
    folded = re.sub(r"[\s_\-'.]+", "", text).lower()
    for name in PROPERTIES:
        if name.lower() == folded:
            return name
    return _PROPERTY_ALIASES.get(folded)


def _number(value: int | float) -> str:
    return f"{value:g}" if isinstance(value, float) else str(value)


def _value_text(prop: str, entry: dict[str, Any], *, whole_range: bool = False) -> str:
    number = _number(entry["value"])
    if whole_range and "valueMax" in entry:
        number += f"-{_number(entry['valueMax'])}"
    unit = entry.get("unit")
    return number if prop in _UNITLESS or not unit else f"{number} {unit}"


def _note(material: dict[str, Any], entry: dict[str, Any]) -> str:
    short = sources()[entry["source"]]["short"]
    return f"{material['id']} {entry['basis']}, {short}"


def _entry(material: dict[str, Any], prop: str, entry: dict[str, Any]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    if prop in _TEXT_ONLY:
        out["value"] = _value_text(prop, entry, whole_range=True)
    else:
        out["value"] = f"{_value_text(prop, entry)} ({PROVENANCE}: {_note(material, entry)})"
        if "valueMax" in entry:
            out["range"] = _value_text(prop, entry, whole_range=True)
    out.update(
        {
            "basis": entry["basis"],
            "condition": entry["condition"],
            "source": entry["source"],
            "locator": entry["locator"],
        }
    )
    if entry.get("note"):
        out["note"] = entry["note"]
    return out


def _describe(material: dict[str, Any], prop: str | None) -> dict[str, Any]:
    props = material["properties"]
    wanted = [prop] if prop else [p for p in PROPERTIES if p in props]
    used = sorted({e["source"] for p in wanted for e in props.get(p, [])})
    out: dict[str, Any] = {
        "material": material["id"],
        "name": material["name"],
        "condition": material["condition"],
    }
    if material.get("equivalence"):
        out["equivalence"] = material["equivalence"]
    if prop:
        out["property"] = prop
        out["values"] = [_entry(material, prop, e) for e in props.get(prop, [])]
    else:
        out["properties"] = {p: [_entry(material, p, e) for e in props[p]] for p in wanted}
    out["sources"] = {s: {k: v for k, v in sources()[s].items() if k != "short"} for s in used}
    return out


def _suggest(name: str) -> list[str]:
    index = _alias_index()
    key = _key(name)
    close = difflib.get_close_matches(key, list(index), n=6, cutoff=0.5)
    partial = [k for k in index if key and (key in k or k in key)] if len(key) >= 2 else []
    ids: list[str] = []
    for k in partial + close:
        for material_id in index[k]:
            if material_id not in ids:
                ids.append(material_id)
    return ids[:6]


def listing() -> dict[str, Any]:
    return {
        "items": [
            {
                "material": m["id"],
                "name": m["name"],
                "family": m["family"],
                "condition": m["condition"],
                "aliases": m.get("aliases", []),
                "properties": [p for p in PROPERTIES if p in m["properties"]],
            }
            for m in materials()
        ],
        "properties": PROPERTIES,
        "how_to_use": (
            "Call again with name (and optionally property). Each value is ready to pass to "
            "calculate as it is. 'typical' values are data-sheet averages; 'minimum' values are "
            "specified minimums, the safer choice for strength checks. KS/JIS and AISI/AA "
            "grades are only approximately equivalent."
        ),
    }


def lookup(name: str | None = None, property: str | None = None) -> dict[str, Any]:
    """The listing without a name; a material's properties with one; one property with both."""
    if not name:
        if property:
            return {
                "status": "error",
                "code": "invalid_input",
                "message": "Give the material name too, e.g. name='A6061-T6'.",
            }
        return listing()
    prop = None
    if property:
        prop = property_name(property)
        if prop is None:
            return {
                "status": "error",
                "code": "unknown_property",
                "message": f"No property {property!r}. Known: {', '.join(PROPERTIES)}.",
            }
    ids = _alias_index().get(_key(name))
    if not ids:
        suggestions = _suggest(name)
        message = f"No material {name!r} in the table."
        if suggestions:
            message += f" Did you mean: {', '.join(suggestions)}?"
        message += " Call lookup_material() without arguments for the list."
        return {
            "status": "error",
            "code": "unknown_material",
            "message": message,
            "suggestions": suggestions,
        }
    found = [_by_id(i) for i in ids]
    if prop:
        missing = [m["id"] for m in found if prop not in m["properties"]]
        if len(missing) == len(found):
            return {
                "status": "error",
                "code": "no_value",
                "message": (
                    f"The table has no sourced {PROPERTIES[prop]} for {', '.join(missing)}. "
                    "Ask the user or mark your own value '(assumed: why)'."
                ),
                "available": [p for p in PROPERTIES if p in found[0]["properties"]],
            }
        found = [m for m in found if prop in m["properties"]]
    if len(found) == 1:
        return _describe(found[0], prop)
    return {
        "matches": [_describe(m, prop) for m in found],
        "note": (
            f"{name!r} is listed in {len(found)} conditions; use the one that matches the "
            "part (heat treatment, temper)."
        ),
    }
