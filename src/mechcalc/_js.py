"""ECMAScript value semantics the calculation kernel's published results depend on.

The kernel was first written in JavaScript. Hashes, messages and stored snapshots embed
JavaScript's number-to-string conversion, JSON encoding and IEEE-754 arithmetic (division by
zero and domain errors yield Infinity/NaN rather than raising). These helpers reproduce exactly
those rules so that identities computed here equal the ones already stored.
"""

from __future__ import annotations

import math
import re
import struct
from decimal import ROUND_HALF_UP, Context, Decimal
from typing import Any

MAX_SAFE_INTEGER = 9007199254740991
_WIDE = Context(prec=1200)
EPSILON = 2.220446049250313e-16
NaN = math.nan
Infinity = math.inf


class JsError(Exception):
    """JavaScript ``Error``; ``js_name`` is the constructor name callers branch on."""

    js_name = "Error"

    def __init__(self, message: str = "") -> None:
        super().__init__(message)
        self.message = message


class JsTypeError(JsError, TypeError):
    js_name = "TypeError"


class JsRangeError(JsError, ValueError):
    js_name = "RangeError"


def is_number(value: Any) -> bool:
    """``typeof value === "number"``: bool is not a number."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def is_finite(value: Any) -> bool:
    """``Number.isFinite``: no coercion."""
    return is_number(value) and math.isfinite(value)


def is_safe_integer(value: Any) -> bool:
    return is_finite(value) and float(value).is_integer() and abs(value) <= MAX_SAFE_INTEGER


def is_integer(value: Any) -> bool:
    return is_finite(value) and float(value).is_integer()


def is_plain_object(value: Any) -> bool:
    return isinstance(value, dict)


def truthy(value: Any) -> bool:
    """JavaScript truthiness: empty list and empty dict are truthy; NaN is falsy."""
    if value is None or value is False:
        return False
    if is_number(value):
        return not (value == 0 or value != value)
    if isinstance(value, str):
        return value != ""
    return True


def typeof(value: Any) -> str:
    if value is None:
        return "undefined"
    if isinstance(value, bool):
        return "boolean"
    if is_number(value):
        return "number"
    if isinstance(value, str):
        return "string"
    if callable(value):
        return "function"
    return "object"


def num_str(value: float | int) -> str:
    """``Number.prototype.toString()`` (radix 10)."""
    number = float(value)
    if number != number:
        return "NaN"
    if number == 0:
        return "0"
    if math.isinf(number):
        return "Infinity" if number > 0 else "-Infinity"
    sign = "-" if number < 0 else ""
    text = repr(abs(number))
    mantissa, _, exponent_text = text.partition("e")
    whole, _, fraction = mantissa.partition(".")
    if fraction == "0":
        fraction = ""
    digits = (whole + fraction).lstrip("0")
    # n: position of the decimal point relative to the first significant digit.
    point = len(whole) if whole != "0" else -(len(fraction) - len(fraction.lstrip("0")))
    if whole == "0" and not exponent_text:
        point = -(len(fraction) - len(fraction.lstrip("0")))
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
    exponent_sign = "+" if exponent >= 0 else "-"
    head = digits[0] + ("." + digits[1:] if k > 1 else "")
    return f"{sign}{head}e{exponent_sign}{abs(exponent)}"


def to_str(value: Any) -> str:
    """``String(value)`` for the primitives the kernel interpolates into messages."""
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if is_number(value):
        return num_str(value)
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return ",".join("" if item is None else to_str(item) for item in value)
    if isinstance(value, dict):
        return "[object Object]"
    return str(value)


_NUMERIC_LITERAL = re.compile(
    r"^[+-]?(?:Infinity|(?:\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?))$"
)


def to_number(value: Any) -> float:
    """``Number(value)``; ``None`` is treated as ``null`` (0)."""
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
        if re.match(r"^0[xX][0-9a-fA-F]+$", text):
            return float(int(text, 16))
        if re.match(r"^0[oO][0-7]+$", text):
            return float(int(text[2:], 8))
        if re.match(r"^0[bB][01]+$", text):
            return float(int(text[2:], 2))
        if _NUMERIC_LITERAL.match(text):
            return float(text.replace("Infinity", "inf"))
        return math.nan
    if isinstance(value, list):
        if not value:
            return 0.0
        if len(value) == 1:
            return to_number(to_str(value[0]) if value[0] is not None else "")
        return math.nan
    return math.nan


def div(left: float, right: float) -> float:
    """``left / right`` with IEEE-754 results for a zero divisor."""
    left = float(left)
    right = float(right)
    if right == 0:
        if left != left or left == 0:
            return math.nan
        negative = (left < 0) != (math.copysign(1.0, right) < 0)
        return -math.inf if negative else math.inf
    return left / right


def mod(left: float, right: float) -> float:
    """``left % right``: the result takes the dividend's sign."""
    left = float(left)
    right = float(right)
    if right == 0 or math.isinf(left) or left != left or right != right:
        return math.nan
    if math.isinf(right):
        return left
    return math.fmod(left, right)


def sqrt(value: float) -> float:
    value = float(value)
    if value != value or value < 0:
        return math.nan
    return math.sqrt(value)


def _bits(value: float) -> int:
    return struct.unpack("<Q", struct.pack("<d", value))[0]


def _from_bits(bits: int) -> float:
    return struct.unpack("<d", struct.pack("<Q", bits & 0xFFFFFFFFFFFFFFFF))[0]


def cbrt(value: float) -> float:
    """``Math.cbrt``: V8's fdlibm algorithm, so the last bit does not depend on the host libm."""
    x = float(value)
    bits = _bits(x)
    high = bits >> 32
    low = bits & 0xFFFFFFFF
    sign_bit = high & 0x80000000
    high ^= sign_bit
    if high >= 0x7FF00000:
        return x + x
    if high < 0x00100000:
        if (high | low) == 0:
            return x
        t = _from_bits(0x43500000 << 32) * x
        t = _from_bits((sign_bit | (((_bits(t) >> 32) & 0x7FFFFFFF) // 3 + 696219795)) << 32)
    else:
        t = _from_bits((sign_bit | (high // 3 + 715094163)) << 32)
    r = (t * t) * (t / x)
    t = t * (
        (1.87595182427177009643 + r * (-1.88497979543377169875 + r * 1.621429720105354466140))
        + ((r * r) * r) * (-0.758397934778766047437 + r * 0.145996192886612446982)
    )
    t = _from_bits((_bits(t) + 0x80000000) & 0xFFFFFFFFC0000000)
    s = t * t
    r = x / s
    w = t + t
    r = (r - t) / (w + r)
    return t + t * r


def log(value: float) -> float:
    value = float(value)
    if value != value or value < 0:
        return math.nan
    if value == 0:
        return -math.inf
    return math.log(value)


def log2(value: float) -> float:
    value = float(value)
    if value != value or value < 0:
        return math.nan
    if value == 0:
        return -math.inf
    return math.log2(value)


def log10(value: float) -> float:
    value = float(value)
    if value != value or value < 0:
        return math.nan
    if value == 0:
        return -math.inf
    return math.log10(value)


def log1p(value: float) -> float:
    value = float(value)
    if value != value or value < -1:
        return math.nan
    if value == -1:
        return -math.inf
    return math.log1p(value)


def exp(value: float) -> float:
    value = float(value)
    try:
        return math.exp(value)
    except OverflowError:
        return math.inf


def pow(base: float, exponent: float) -> float:  # noqa: A001 - mirrors Math.pow
    """``Math.pow`` / ``**``: NaN exponent or (±1, ±Infinity) is NaN; no exceptions."""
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
        negative = base < 0 and float(exponent).is_integer() and exponent % 2 == 1
        return -math.inf if negative else math.inf
    except ValueError:
        if base == 0 and exponent < 0:
            negative = (
                math.copysign(1.0, base) < 0 and float(exponent).is_integer() and exponent % 2 == 1
            )
            return -math.inf if negative else math.inf
        return math.nan


def sin(value: float) -> float:
    value = float(value)
    return math.nan if math.isinf(value) or value != value else math.sin(value)


def cos(value: float) -> float:
    value = float(value)
    return math.nan if math.isinf(value) or value != value else math.cos(value)


def tan(value: float) -> float:
    value = float(value)
    return math.nan if math.isinf(value) or value != value else math.tan(value)


def js_round(value: float) -> float:
    """``Math.round``: halves round toward +Infinity."""
    value = float(value)
    if value != value or math.isinf(value):
        return value
    return float(math.floor(value + 0.5)) if abs(value) < 2**52 else value


def js_max(*values: float) -> float:
    """``Math.max``: any NaN argument yields NaN; no arguments yield -Infinity."""
    result = -math.inf
    for value in values:
        value = float(value)
        if value != value:
            return math.nan
        if value > result:
            result = value
    return result


def js_min(*values: float) -> float:
    result = math.inf
    for value in values:
        value = float(value)
        if value != value:
            return math.nan
        if value < result:
            result = value
    return result


def sign(value: float) -> float:
    value = float(value)
    if value != value or value == 0:
        return value
    return 1.0 if value > 0 else -1.0


def to_exponential(value: float, fraction_digits: int) -> str:
    """``Number.prototype.toExponential(fractionDigits)`` for finite values."""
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
        scaled = magnitude.scaleb(-exponent).quantize(
            Decimal(1).scaleb(-fraction_digits), rounding=ROUND_HALF_UP, context=_WIDE
        )
        if scaled >= 10:
            exponent += 1
            scaled = magnitude.scaleb(-exponent).quantize(
                Decimal(1).scaleb(-fraction_digits), rounding=ROUND_HALF_UP, context=_WIDE
            )
        digits = format(scaled, "f").replace(".", "")
    head = digits[0] + ("." + digits[1:] if fraction_digits > 0 else "")
    return f"{sign_text}{head}e{'+' if exponent >= 0 else '-'}{abs(exponent)}"


def intl_format(
    value: float,
    *,
    maximum_significant_digits: int | None = None,
    minimum_fraction_digits: int | None = None,
    maximum_fraction_digits: int | None = None,
    use_grouping: bool = True,
) -> str:
    """``Intl.NumberFormat("en-US" | "ko-KR", options).format(value)`` for decimal notation.

    Both locales use ``,`` grouping and ``.`` decimals. Rounding is half away from zero on
    the shortest round-trip decimal, as ICU does.
    """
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
        decimal = decimal.quantize(Decimal(1).scaleb(-maximum), rounding=ROUND_HALF_UP, context=_WIDE)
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
    negative = math.copysign(1.0, number) < 0  # ICU keeps the sign of negative zero.
    return ("-" if negative else "") + body


_ESCAPES = {
    '"': '\\"',
    "\\": "\\\\",
    "\b": "\\b",
    "\f": "\\f",
    "\n": "\\n",
    "\r": "\\r",
    "\t": "\\t",
}


def json_quote(text: str) -> str:
    """``JSON.stringify(string)``: well-formed, lone surrogates escaped."""
    parts = ['"']
    for character in text:
        code = ord(character)
        if character in _ESCAPES:
            parts.append(_ESCAPES[character])
        elif code < 0x20 or 0xD800 <= code <= 0xDFFF:
            parts.append(f"\\u{code:04x}")
        else:
            parts.append(character)
    parts.append('"')
    return "".join(parts)


def object_keys(value: dict[str, Any]) -> list[str]:
    """``Object.keys`` order: canonical array indices ascending, then insertion order."""
    indices: list[tuple[int, str]] = []
    names: list[str] = []
    for key in value:
        if key.isascii() and key.isdigit() and (key == "0" or key[0] != "0") and int(key) < 2**32 - 1:
            indices.append((int(key), key))
        else:
            names.append(key)
    if not indices:
        return names
    return [key for _, key in sorted(indices)] + names


def json_stringify(value: Any) -> str | None:
    """``JSON.stringify(value)`` without indentation; ``None`` encodes as ``null``."""
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if is_number(value):
        return num_str(value) if math.isfinite(value) else "null"
    if isinstance(value, str):
        return json_quote(value)
    if isinstance(value, (list, tuple)):
        return "[" + ",".join(json_stringify(item) or "null" for item in value) + "]"
    if isinstance(value, dict):
        return (
            "{"
            + ",".join(
                f"{json_quote(key)}:{json_stringify(value[key])}" for key in object_keys(value)
            )
            + "}"
        )
    raise JsTypeError("Value is not JSON serializable")


def wire(value: Any) -> Any:
    """The value a caller receives after ``JSON.parse(JSON.stringify(value))`` in Python.

    Integral finite numbers below 1e21 become ``int`` (JSON prints them without a fraction),
    non-finite numbers become ``None``, tuples become lists, and containers are copied.
    """
    if isinstance(value, bool) or value is None or isinstance(value, str):
        return value
    if isinstance(value, int):
        return value if abs(value) < 10**21 else float(value)
    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        if value.is_integer() and abs(value) < 1e21:
            return int(value)
        return value
    if isinstance(value, (list, tuple)):
        return [wire(item) for item in value]
    if isinstance(value, dict):
        return {key: wire(value[key]) for key in object_keys(value)}
    raise JsTypeError("Value is not JSON serializable")


def _collation_key(text: str) -> tuple:
    # ICU root collation for the ASCII identifiers the kernel sorts: punctuation < digits <
    # letters at the primary level, case decides only at the tertiary level (lower first).
    primary = []
    tertiary = []
    for character in text:
        lowered = character.lower()
        if lowered.isalpha():
            group = 2
        elif lowered.isdigit():
            group = 1
        else:
            group = 0
        order = _PUNCTUATION_ORDER.get(lowered, ord(lowered)) if group == 0 else ord(lowered)
        primary.append((group, order))
        tertiary.append(0 if character == lowered else 1)
    return (primary, tertiary)


_PUNCTUATION_ORDER = {
    character: index
    for index, character in enumerate("_-,;:!?.'\"()[]{}@*/\\&#%`^+<=>|~$ ")
}
_PUNCTUATION_ORDER[" "] = -1


def locale_compare(left: str, right: str) -> int:
    """``left.localeCompare(right)`` for the identifier-like strings the kernel sorts."""
    left_key = _collation_key(left)
    right_key = _collation_key(right)
    if left_key == right_key:
        return 0
    return -1 if left_key < right_key else 1


def locale_sort_key(text: str) -> tuple:
    return _collation_key(text)
