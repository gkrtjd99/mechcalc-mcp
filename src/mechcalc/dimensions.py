"""Unit algebra for conversions the unit table does not list.

``convert_unit`` first looks a unit up in the table in ``units.py``. When that fails, this module
reads each side as a product of table units with powers, such as ``N·m·s`` or ``kgf·cm·s²``,
works out its SI factor and its dimensions, and converts when both sides have the same
dimensions.

Rules:

- The plane angle counts as its own dimension, so ``rpm`` never becomes ``Hz`` with a lost 2π.
- A unit with an offset (``°C``, ``°F``) is a temperature difference inside a compound unit
  (``J/(kg·°C)``). On its own it goes through the table, which applies the offset.
- Gauge or absolute pressure units and standard (normal) volumes are not read here: their
  meaning depends on a reference that the algebra cannot carry.
"""

from __future__ import annotations

import math
import re
from functools import cache
from typing import Any

from . import units

# Dimension order: mass, length, time, current, temperature, amount, angle.
_NAMES = ("kg", "m", "s", "A", "K", "mol", "rad")
Dims = tuple[int, int, int, int, int, int, int]

# fmt: off
_KIND_DIMS: dict[str, Dims] = {
    "ratio": (0, 0, 0, 0, 0, 0, 0), "count": (0, 0, 0, 0, 0, 0, 0),
    "mass": (1, 0, 0, 0, 0, 0, 0), "length": (0, 1, 0, 0, 0, 0, 0), "time": (0, 0, 1, 0, 0, 0, 0),
    "speed": (0, 1, -1, 0, 0, 0, 0), "acceleration": (0, 1, -2, 0, 0, 0, 0),
    "angle": (0, 0, 0, 0, 0, 0, 1), "angularSpeed": (0, 0, -1, 0, 0, 0, 1),
    "angularAcceleration": (0, 0, -2, 0, 0, 0, 1),
    "force": (1, 1, -2, 0, 0, 0, 0), "torque": (1, 2, -2, 0, 0, 0, 0),
    "pressure": (1, -1, -2, 0, 0, 0, 0), "stress": (1, -1, -2, 0, 0, 0, 0),
    "area": (0, 2, 0, 0, 0, 0, 0), "volume": (0, 3, 0, 0, 0, 0, 0), "flow": (0, 3, -1, 0, 0, 0, 0),
    "inertia": (1, 2, 0, 0, 0, 0, 0), "energy": (1, 2, -2, 0, 0, 0, 0),
    "power": (1, 2, -3, 0, 0, 0, 0), "apparentPower": (1, 2, -3, 0, 0, 0, 0),
    "frequency": (0, 0, -1, 0, 0, 0, 0), "density": (1, -3, 0, 0, 0, 0, 0),
    "massFlow": (1, 0, -1, 0, 0, 0, 0), "molarMass": (1, 0, 0, 0, 0, -1, 0),
    "dynamicViscosity": (1, -1, -1, 0, 0, 0, 0), "kinematicViscosity": (0, 2, -1, 0, 0, 0, 0),
    "specificHeat": (0, 2, -2, 0, -1, 0, 0), "specificGasConstant": (0, 2, -2, 0, -1, 0, 0),
    "thermalConductivity": (1, 1, -3, 0, -1, 0, 0),
    "heatTransferCoefficient": (1, 0, -3, 0, -1, 0, 0),
    "secondMoment": (0, 4, 0, 0, 0, 0, 0), "sectionModulus": (0, 3, 0, 0, 0, 0, 0),
    "linearStiffness": (1, 0, -2, 0, 0, 0, 0), "torsionalStiffness": (1, 2, -2, 0, 0, 0, -1),
    "temperatureDifference": (0, 0, 0, 0, 1, 0, 0), "linearThermalExpansion": (0, 0, 0, 0, -1, 0, 0),
    "current": (0, 0, 0, 1, 0, 0, 0), "voltage": (1, 2, -3, -1, 0, 0, 0),
    "resistance": (1, 2, -3, -2, 0, 0, 0), "inductance": (1, 2, -2, -2, 0, 0, 0),
    "torqueConstant": (1, 2, -2, -1, 0, 0, 0), "backEmfConstant": (1, 2, -2, -1, 0, 0, -1),
}
# fmt: on
"""Dimensions of each table kind. Temperature, standard volumes and light are left out."""

# Atoms the table has no single-word entry for, or whose meaning differs inside a compound.
_EXTRA_ATOMS: dict[str, tuple[float, Dims]] = {
    "mol": (1.0, (0, 0, 0, 0, 0, 1, 0)),
    "C": (1.0, (0, 0, 1, 1, 0, 0, 0)),
    "°C": (1.0, (0, 0, 0, 0, 1, 0, 0)),
    "°F": (5 / 9, (0, 0, 0, 0, 1, 0, 0)),
    "Δ°C": (1.0, (0, 0, 0, 0, 1, 0, 0)),
    "Δ°F": (5 / 9, (0, 0, 0, 0, 1, 0, 0)),
    "ppm": (1e-6, (0, 0, 0, 0, 0, 0, 0)),
}
_PREFIXES = {"G": 1e9, "M": 1e6, "k": 1e3, "h": 1e2, "c": 1e-2, "m": 1e-3, "µ": 1e-6, "n": 1e-9}
_PREFIXABLE = ("m", "g", "s", "N", "Pa", "J", "W", "V", "A", "Ω", "H", "Hz", "L", "mol", "bar")
_SUPERSCRIPT = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")


class DimensionError(ValueError):
    """A unit the algebra cannot read."""


def _table_unit(token: str) -> tuple[float, Dims] | None:
    """Factor to SI and dimensions of a unit the table knows, in a kind with dimensions."""
    for kind, dims in _KIND_DIMS.items():
        try:
            resolution = units.normalize_unit_token(kind, token)
        except Exception:  # noqa: BLE001 - not a unit of this kind
            continue
        if resolution.get("pressureReference") or resolution.get("semanticDenominator"):
            raise DimensionError(
                f"{token} carries a pressure reference or a per-revolution meaning; "
                "convert it with its own quantity."
            )
        factor = units._UNIT_DEFINITIONS[resolution["unit"]]["factor"]
        return float(factor), dims
    return None


def _is_temperature(token: str) -> bool:
    try:
        units.normalize_unit_token("temperature", token)
    except Exception:  # noqa: BLE001 - not a temperature unit
        return False
    return True


@cache
def _atom(name: str) -> tuple[float, Dims]:
    if name in _EXTRA_ATOMS:
        return _EXTRA_ATOMS[name]
    if name in units._UNIT_DEFINITIONS:
        found = _table_unit(name)
        if found:
            return found
    for prefix, scale in _PREFIXES.items():
        rest = name[len(prefix) :]
        if name.startswith(prefix) and rest in _PREFIXABLE:
            factor, dims = _atom(rest)
            return scale * factor, dims
    if name.lower() == name and name.upper() != name:
        found = _table_unit(name)  # case-folded spellings the table accepts, such as 'kgf'
        if found:
            return found
    raise DimensionError(f"Unknown unit {name!r}.")


_TOKEN = re.compile(r"\s*(?:(?P<num>\d+(?:\.\d+)?)|(?P<atom>[A-Za-zµΩ°Δ]+)|(?P<op>[*/()^-]))")


def _tokens(text: str) -> list[tuple[str, str]]:
    text = text.replace("μ", "µ").translate(str.maketrans({"·": "*", "⋅": "*", "∙": "*"}))
    text = re.sub(r"[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+", lambda m: "^" + m.group(0).translate(_SUPERSCRIPT), text)
    text = re.sub(r"(?<=[A-Za-z])(\d)(?![\d.])", r"^\1", text)  # m2 -> m^2
    text = re.sub(r"(?<=[A-Za-z°])-(?=[A-Za-zµΩ°Δ])", "*", text)  # N-m -> N*m
    text = re.sub(r"(?<=[A-Za-z0-9)])\s+(?=[A-Za-zµΩ°Δ(])", "*", text.strip())
    out, position = [], 0
    while position < len(text):
        match = _TOKEN.match(text, position)
        if not match or match.end() == position:
            raise DimensionError(f"Cannot read the unit {text!r}.")
        kind = match.lastgroup or ""
        out.append((kind, match.group(kind)))
        position = match.end()
    return out


def _scale(value: tuple[float, list[int]], power: int) -> tuple[float, list[int]]:
    return value[0] ** power, [d * power for d in value[1]]


def _multiply(left, right, sign: int):
    return left[0] * right[0] ** sign, [
        a + sign * b for a, b in zip(left[1], right[1], strict=True)
    ]


def _parse(tokens: list[tuple[str, str]]) -> tuple[float, list[int]]:
    position = 0

    def peek() -> tuple[str, str] | None:
        return tokens[position] if position < len(tokens) else None

    def take() -> tuple[str, str]:
        nonlocal position
        position += 1
        return tokens[position - 1]

    def factor():
        token = take() if peek() else None
        if token is None:
            raise DimensionError("The unit ends too early.")
        kind, text = token
        if kind == "num":
            value: tuple[float, list[int]] = (float(text), [0] * 7)
        elif kind == "atom":
            atom = _atom(text)
            value = (atom[0], list(atom[1]))
        elif text == "(":
            value = expression()
            if take() != ("op", ")"):
                raise DimensionError("A bracket is not closed.")
        else:
            raise DimensionError(f"Unexpected {text!r} in the unit.")
        if peek() == ("op", "^"):
            take()
            sign = -1 if peek() == ("op", "-") else 1
            if sign < 0:
                take()
            kind, text = take() if peek() else ("", "")
            if kind != "num" or "." in text:
                raise DimensionError("A power must be a whole number.")
            value = _scale(value, sign * int(text))
        return value

    def expression():
        # '/min' is '1/min': a leading '/' divides one.
        value = (1.0, [0] * 7) if peek() == ("op", "/") else factor()
        while peek() in (("op", "*"), ("op", "/")):
            sign = 1 if take()[1] == "*" else -1
            value = _multiply(value, factor(), sign)
        return value

    value = expression()
    if peek() is not None:
        raise DimensionError("The unit has text the algebra cannot read.")
    return value


def read(unit: str) -> tuple[float, Dims]:
    """SI factor and dimensions of ``unit``: ``read('kgf·cm·s²')`` -> (0.0980665, kg·m²)."""
    whole = _table_unit(unit)
    if not whole and _is_temperature(unit):
        raise DimensionError(
            f"{unit} is a temperature with an offset: convert it to K, °C or °F, or write a "
            "difference as Δ°C."
        )
    if whole:
        return whole
    factor, dims = _parse(_tokens(unit))
    if not math.isfinite(factor) or factor == 0:
        raise DimensionError(f"The unit {unit!r} has no finite factor.")
    return factor, tuple(dims)  # type: ignore[return-value]


def describe(dims: Dims) -> str:
    """'kg·m²/s' for (1, 2, -1, 0, 0, 0, 0); '1' when dimensionless."""
    top = [
        n + ("" if p == 1 else str(p).translate(_POWER))
        for n, p in zip(_NAMES, dims, strict=True)
        if p > 0
    ]
    bottom = [
        n + ("" if p == -1 else str(-p).translate(_POWER))
        for n, p in zip(_NAMES, dims, strict=True)
        if p < 0
    ]
    text = "·".join(top) or "1"
    if bottom:
        text += "/" + (bottom[0] if len(bottom) == 1 else "(" + "·".join(bottom) + ")")
    return text


_POWER = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def convert(value: float, source: str, target: str) -> dict[str, Any]:
    """Convert ``value`` from ``source`` to ``target`` by dimensions; an error dict otherwise."""
    try:
        from_factor, from_dims = read(source)
        to_factor, to_dims = read(target)
    except DimensionError as exc:
        return {"status": "error", "code": "invalid_units", "message": str(exc)}
    if from_dims != to_dims:
        return {
            "status": "error",
            "code": "invalid_units",
            "message": (
                f"{source} is {describe(from_dims)} and {target} is {describe(to_dims)}: "
                "different quantities."
            ),
        }
    result = value * from_factor / to_factor
    if not math.isfinite(result):
        return {"status": "error", "code": "invalid_input", "message": "The result is not finite."}
    return {"status": "ok", "value": result, "dimension": describe(from_dims)}
