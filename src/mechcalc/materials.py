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
    "specificHeat": "specific heat capacity c (room temperature, or the mean over the range stated)",
    "maxServiceTemperature": "maximum service temperature (plastics)",
}

KINDS: dict[str, str] = {
    "elasticModulus": "stress",
    "shearModulus": "stress",
    "poissonRatio": "ratio",
    "density": "density",
    "yieldStrength": "stress",
    "ultimateStrength": "stress",
    "thermalExpansion": "linearThermalExpansion",
    "thermalConductivity": "thermalConductivity",
    "specificHeat": "specificHeat",
    "maxServiceTemperature": "temperature",
}
"""The quantity kind of each property a formula can take, as formula inputs declare it: a
material's specificHeat goes into an input of kind ``specificHeat`` (fluid.batch-heating.v1),
its density into one of kind ``density``. Text-only properties (hardness, elongation) have none."""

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
    "cp": "specificHeat",
    "c": "specificHeat",
    "heatcapacity": "specificHeat",
    "specificheatcapacity": "specificHeat",
    "thermalcapacity": "specificHeat",
    "비열": "specificHeat",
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
        out["kind"] = KINDS[prop]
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


SUGGEST_SIMILARITY = 0.8
"""How alike a name must be to a table name to be offered as 'did you mean'. Below this the
best matches are unrelated grades ('water' -> POM-H, '6204' -> C3604), which mislead more
than they help."""


def _similarity(key: str, alias: str) -> float:
    """difflib's ratio, or the share of the longer name that the shorter one covers when it is
    contained in it ('S45' in 'S45C')."""
    ratio = difflib.SequenceMatcher(None, key, alias).ratio()
    short, long = sorted((key, alias), key=len)
    contained = len(short) / len(long) if len(short) >= 3 and short in long else 0.0
    return max(ratio, contained)


def _suggest(name: str) -> list[str]:
    """Materials whose id or alias is genuinely close to ``name``, best first. Names of fewer
    than three letters and digits get none: '8.8' is as close to '18-8' as to anything."""
    key = _key(name)
    if len(key) < 3:
        return []
    scored = sorted(
        ((_similarity(key, alias), alias) for alias in _alias_index()),
        key=lambda item: (-item[0], item[1]),
    )
    ids: list[str] = []
    for similarity, alias in scored:
        if similarity < SUGGEST_SIMILARITY:
            break
        for material_id in _alias_index()[alias]:
            if material_id not in ids:
                ids.append(material_id)
    return ids[:6]


def _standard_tables(name: str) -> list[str]:
    """Standard tables with a row named ``name`` itself. A row reached only by reading the
    name as something else (a number as a shaft diameter, for a parallel key) does not count."""
    try:
        from . import standards
    except Exception:  # noqa: BLE001 - no standard tables to point to
        return []

    def direct(hit: Any) -> bool:
        return isinstance(hit, dict) and bool(hit.get("table")) and not hit.get("matched")

    try:
        hit = standards.find(name)
        if direct(hit):
            return [hit["table"]]
    except Exception:  # noqa: BLE001 - not found, or in several tables: look table by table
        pass
    tables = []
    for table in getattr(standards, "TABLES", {}):
        try:
            hit = standards.lookup(table, name)
        except Exception:  # noqa: BLE001 - not a row of this table
            continue
        if direct(hit):
            tables.append(hit["table"])
    return tables


def _elsewhere(name: str) -> str:
    """Where to look for a name that is not a material: a standard-table row (a bolt property
    class, a thread, a chain), or fluid properties."""
    tables = _standard_tables(name)
    if len(tables) == 1:
        return (
            f" {name!r} is in the {tables[0]} standard table: use "
            f"lookup_standard(table={tables[0]!r}, key={name!r})."
        )
    if tables:
        return (
            f" {name!r} is a row of the standard tables {', '.join(tables)}; use lookup_standard."
        )
    return (
        " If it is a standard part or grade (bolt property class, thread, key, chain, belt), "
        "use lookup_standard; for a fluid such as water or air, search_formulas for fluid "
        "properties."
    )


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
        else:
            message += _elsewhere(name)
        message += " Call lookup_material() without arguments for the list of materials."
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
