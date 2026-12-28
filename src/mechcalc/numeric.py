"""Arithmetic and number formatting shared by every formula.

The math functions are total: a zero divisor, a negative square root or an overflow give
``inf`` or ``nan`` as IEEE-754 defines, instead of raising. A formula therefore always returns,
and the engine rejects a result that is not finite with a clear message rather than a
traceback from deep inside a formula.

``number_text`` prints a float the way the calculation traces show numbers: the shortest
round-trip digits, no trailing ``.0`` on integers, and exponent form outside 1e-6..1e21.
"""

from __future__ import annotations

import json
import math
import re
from decimal import ROUND_HALF_UP, Context, Decimal
from typing import Any

MAX_SAFE_INTEGER = 2**53 - 1
EPSILON = 2.220446049250313e-16
_WIDE = Context(prec=1200)


class KernelError(Exception):
    """A calculation that cannot be carried out; ``message`` is meant for the user."""

    def __init__(self, message: str = "") -> None:
        super().__init__(message)
        self.message = message


class InputTypeError(KernelError, TypeError):
    """An input of the wrong type or shape."""


class InputRangeError(KernelError, ValueError):
    """An input outside the range a formula accepts."""


# --- predicates --------------------------------------------------------------------------


def is_number(value: Any) -> bool:
    """An int or float, not a bool."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_finite(value: Any) -> bool:
    if not is_number(value):
        return False
    try:
        return math.isfinite(value)
    except OverflowError:  # an int too large for a float
        return False


def is_integer(value: Any) -> bool:
    return is_finite(value) and float(value).is_integer()


def is_safe_integer(value: Any) -> bool:
    return is_integer(value) and abs(value) <= MAX_SAFE_INTEGER


def truthy(value: Any) -> bool:
    """Whether an optional value was given: ``None``, ``False``, ``0``, ``nan`` and ``""`` were not;
    any dict or list (even empty) was."""
    if value is None or value is False:
        return False
    if is_number(value):
        return not (value == 0 or value != value)
    if isinstance(value, str):
        return value != ""
    return True


def type_name(value: Any) -> str:
    if value is None:
        return "missing"
    if isinstance(value, bool):
        return "boolean"
    if is_number(value):
        return "number"
    if isinstance(value, str):
        return "text"
    return "object"


# --- text --------------------------------------------------------------------------------


def number_text(value: float | int) -> str:
    """Shortest round-trip decimal: 300, 0.01, 1.5e-7, 2.5e+21, nan, inf."""
    try:
        number = float(value)
    except OverflowError:  # an int beyond float range
        number = math.inf if value > 0 else -math.inf
    if number != number:
        return "NaN"
    if number == 0:
        return "0"
    if math.isinf(number):
        return "Infinity" if number > 0 else "-Infinity"
    sign = "-" if number < 0 else ""
    mantissa, _, exponent_text = repr(abs(number)).partition("e")
    whole, _, fraction = mantissa.partition(".")
    if fraction == "0":
        fraction = ""
    digits = (whole + fraction).lstrip("0")
    point = len(whole) if whole != "0" else -(len(fraction) - len(fraction.lstrip("0")))
    n = point + (int(exponent_text) if exponent_text else 0)
    digits = digits.rstrip("0") or "0"
    k = len(digits)
    if k <= n <= 21:
        return sign + digits + "0" * (n - k)
    if 0 < n <= 21:
        return sign + digits[:n] + "." + digits[n:]
    if -6 < n <= 0:
        return sign + "0." + "0" * (-n) + digits
    exponent = n - 1
    head = digits[0] + ("." + digits[1:] if k > 1 else "")
    return f"{sign}{head}e{'+' if exponent >= 0 else '-'}{abs(exponent)}"


def to_text(value: Any) -> str:
    """A value as it appears inside a message."""
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if is_number(value):
        return number_text(value)
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return ",".join("" if item is None else to_text(item) for item in value)
    if isinstance(value, dict):
        return "[object]"
    return str(value)


_NUMERIC_LITERAL = re.compile(
    r"^[+-]?(?:Infinity|(?:\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?))$"
)


def as_number(value: Any) -> float:
    """Read a number from a value: bools as 0/1, numeric text as its number, else ``nan``.
    ``None`` and empty text read as 0."""
    if value is None:
        return 0.0
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if is_number(value):
        return float(value)
    if isinstance(value, str):
        text = value.strip()
        if text == "":
            return 0.0
        if _NUMERIC_LITERAL.match(text):
            return float(text.replace("Infinity", "inf"))
        return math.nan
    if isinstance(value, list) and len(value) <= 1:
        return as_number(value[0]) if value else 0.0
    return math.nan


def format_exponential(value: float, fraction_digits: int) -> str:
    """``1.235e+3`` style with a fixed number of fraction digits, rounding half up."""
    number = float(value)
    if number != number:
        return "NaN"
    if math.isinf(number):
        return "Infinity" if number > 0 else "-Infinity"
    sign_text = "-" if number < 0 else ""
    magnitude = Decimal(abs(number))
    if magnitude == 0:
        digits, exponent = "0" * (fraction_digits + 1), 0
    else:
        exponent = magnitude.adjusted()
        quantum = Decimal(1).scaleb(-fraction_digits)
        scaled = magnitude.scaleb(-exponent).quantize(
            quantum, rounding=ROUND_HALF_UP, context=_WIDE
        )
        if scaled >= 10:
            exponent += 1
            scaled = magnitude.scaleb(-exponent).quantize(
                quantum, rounding=ROUND_HALF_UP, context=_WIDE
            )
        digits = format(scaled, "f").replace(".", "")
    head = digits[0] + ("." + digits[1:] if fraction_digits > 0 else "")
    return f"{sign_text}{head}e{'+' if exponent >= 0 else '-'}{abs(exponent)}"


def format_grouped(
    value: float,
    *,
    maximum_significant_digits: int | None = None,
    minimum_fraction_digits: int | None = None,
    maximum_fraction_digits: int | None = None,
    use_grouping: bool = True,
) -> str:
    """Decimal text with ``,`` thousands grouping, rounding half away from zero."""
    number = float(value)
    if number != number:
        return "NaN"
    if math.isinf(number):
        return "∞" if number > 0 else "-∞"
    decimal = Decimal(repr(abs(number)))
    if maximum_significant_digits is not None:
        if decimal != 0:
            quantum = Decimal(1).scaleb(decimal.adjusted() - maximum_significant_digits + 1)
            decimal = decimal.quantize(quantum, rounding=ROUND_HALF_UP, context=_WIDE)
        text = format(decimal, "f")
        if "." in text:
            text = text.rstrip("0").rstrip(".")
    else:
        maximum = 3 if maximum_fraction_digits is None else maximum_fraction_digits
        minimum = 0 if minimum_fraction_digits is None else minimum_fraction_digits
        maximum = max(maximum, minimum)
        decimal = decimal.quantize(
            Decimal(1).scaleb(-maximum), rounding=ROUND_HALF_UP, context=_WIDE
        )
        text = format(decimal, "f")
        if "." in text:
            whole, fraction = text.split(".")
            fraction = fraction.rstrip("0")
            fraction = fraction + "0" * (minimum - len(fraction))
            text = whole + ("." + fraction if fraction else "")
    whole, _, fraction = text.partition(".")
    if use_grouping and len(whole) > 3:
        whole = f"{int(whole):,}"
    body = whole + ("." + fraction if fraction else "")
    return ("-" if math.copysign(1.0, number) < 0 else "") + body


# --- total arithmetic --------------------------------------------------------------------


def div(left: float, right: float) -> float:
    """``left / right``; a zero divisor gives ±inf (or nan for 0/0)."""
    left = float(left)
    right = float(right)
    if right == 0:
        if left != left or left == 0:
            return math.nan
        negative = (left < 0) != (math.copysign(1.0, right) < 0)
        return -math.inf if negative else math.inf
    return left / right


def sqrt(value: float) -> float:
    value = float(value)
    if value != value or value < 0:
        return math.nan
    return math.sqrt(value)


def cbrt(value: float) -> float:
    return math.cbrt(float(value))


def _logarithm(function, lowest: float):
    def total(value: float) -> float:
        value = float(value)
        if value != value or value < lowest:
            return math.nan
        if value == lowest:
            return -math.inf
        return function(value)

    total.__name__ = function.__name__
    return total


log = _logarithm(math.log, 0.0)
log2 = _logarithm(math.log2, 0.0)
log10 = _logarithm(math.log10, 0.0)
log1p = _logarithm(math.log1p, -1.0)


def exp(value: float) -> float:
    try:
        return math.exp(float(value))
    except OverflowError:
        return math.inf


def pow(base: float, exponent: float) -> float:  # noqa: A001 - the math name reads best here
    """``base ** exponent`` without exceptions: overflow gives ±inf, an undefined power nan."""
    base = float(base)
    exponent = float(exponent)
    if exponent != exponent:
        return math.nan
    if exponent == 0:
        return 1.0
    if base != base:
        return math.nan
    if abs(base) == 1 and math.isinf(exponent):
        return math.nan
    try:
        return math.pow(base, exponent)
    except OverflowError:
        negative = base < 0 and exponent.is_integer() and exponent % 2 == 1
        return -math.inf if negative else math.inf
    except ValueError:
        if base == 0 and exponent < 0:
            negative = math.copysign(1.0, base) < 0 and exponent.is_integer() and exponent % 2 == 1
            return -math.inf if negative else math.inf
        return math.nan


def sin(value: float) -> float:
    value = float(value)
    return math.nan if not math.isfinite(value) else math.sin(value)


def cos(value: float) -> float:
    value = float(value)
    return math.nan if not math.isfinite(value) else math.cos(value)


def round_half_up(value: float) -> float:
    """Round to an integer, halves toward +inf."""
    value = float(value)
    if not math.isfinite(value):
        return value
    return float(math.floor(value + 0.5)) if abs(value) < 2**52 else value


def nan_max(*values: float) -> float:
    """``max`` that propagates nan; ``-inf`` for no values."""
    result = -math.inf
    for value in values:
        value = float(value)
        if value != value:
            return math.nan
        result = max(result, value)
    return result


def nan_min(*values: float) -> float:
    """``min`` that propagates nan; ``inf`` for no values."""
    result = math.inf
    for value in values:
        value = float(value)
        if value != value:
            return math.nan
        result = min(result, value)
    return result


def sign(value: float) -> float:
    value = float(value)
    if value != value or value == 0:
        return value
    return 1.0 if value > 0 else -1.0


# --- serialisation -----------------------------------------------------------------------


def to_json(value: Any) -> str:
    """Compact JSON with numbers printed by ``number_text``; non-finite numbers become null."""
    if value is None or value is True or value is False:
        return json.dumps(value)
    if is_number(value):
        return number_text(value) if is_finite(value) else "null"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(to_json(item) for item in value) + "]"
    if isinstance(value, dict):
        return (
            "{"
            + ",".join(
                f"{json.dumps(str(k), ensure_ascii=False)}:{to_json(v)}" for k, v in value.items()
            )
            + "}"
        )
    raise InputTypeError("Value is not JSON serializable")
