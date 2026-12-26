"""Bounded JSON-schema validator for the calculation contracts (port of ``schema-validators.js``).

The JavaScript original defends against runtime tampering (proxies, accessors, exotic
prototypes). Python inputs are plain JSON-decoded values, so only the checks such values can
trigger are kept; every resource limit, issue path, message and ordering is kept as is.
"""

from __future__ import annotations

import functools
import math
import re
import unicodedata
from typing import Any

from mechcalc import _js
from mechcalc.kernel.schemas import (
    behavior_identity_schema,
    calculation_projection_schema,
    calculation_request_schema,
    calculation_result_schema,
    calculation_schemas,
    replay_metadata_schema,
    source_pack_selection_schema,
    validation_projection_schema,
)

MAX_SCHEMA_DEPTH = 256
MAX_SCHEMA_NODES = 10_000
MAX_ARRAY_LENGTH = 10_000
MAX_ISSUE_COUNT = 100
MAX_ISSUE_PATH_LENGTH = 256
MAX_ISSUE_MESSAGE_LENGTH = 512
MAX_VALIDATION_STEPS = 100_000
MAX_STRING_LENGTH = 16_384
SCHEMA_VALIDATION_LIMITS = {
    "depth": MAX_SCHEMA_DEPTH,
    "nodes": MAX_SCHEMA_NODES,
    "arrayLength": MAX_ARRAY_LENGTH,
    "issueCount": MAX_ISSUE_COUNT,
    "pathLength": MAX_ISSUE_PATH_LENGTH,
    "messageLength": MAX_ISSUE_MESSAGE_LENGTH,
    "validationSteps": MAX_VALIDATION_STEPS,
    "stringLength": MAX_STRING_LENGTH,
}

_MAX_PATH_SEGMENT_LENGTH = 96
_KNOWN_TYPES = frozenset(["null", "boolean", "object", "array", "number", "integer", "string"])
_SUPPORTED_KEYWORDS = frozenset([
    "$schema", "$id", "title", "description", "$comment", "default", "examples", "deprecated",
    "readOnly", "writeOnly", "type", "const", "enum", "anyOf", "oneOf", "allOf", "not",
    "required", "properties", "patternProperties", "additionalProperties", "items",
    "minLength", "maxLength", "pattern", "format", "minimum", "maximum", "minItems", "maxItems",
    "uniqueItems",
])  # fmt: skip


class _Invalid:
    __slots__ = ()


_INVALID = _Invalid()
_DATE_TIME_PATTERN = re.compile(
    r"^([0-9]{4})-([0-9]{2})-([0-9]{2})[Tt]([0-9]{2}):([0-9]{2}):([0-9]{2})(?:\.[0-9]+)?"
    r"(?:[Zz]|([+-])([0-9]{2}):([0-9]{2}))\Z"
)


# ---------------------------------------------------------------------------------------------
# JavaScript regular expressions (``new RegExp(source, "u")``) translated to Python ``re``.

_JS_WHITESPACE = (
    "\\t\\n\\x0b\\x0c\\r \\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000\\ufeff"
)
_SYNTAX_CHARACTERS = frozenset("^$\\.*+?()[]{}|/")
_CLASS_ESCAPES = {
    "d": "0-9",
    "w": "A-Za-z0-9_",
    "s": _JS_WHITESPACE,
}


class _RegexSyntaxError(Exception):
    pass


_GENERAL_CATEGORY_NAMES = {
    "Letter": "L", "Cased_Letter": "LC", "Uppercase_Letter": "Lu", "Lowercase_Letter": "Ll",
    "Titlecase_Letter": "Lt", "Modifier_Letter": "Lm", "Other_Letter": "Lo", "Mark": "M",
    "Combining_Mark": "M", "Nonspacing_Mark": "Mn", "Spacing_Mark": "Mc", "Enclosing_Mark": "Me",
    "Number": "N", "Decimal_Number": "Nd", "digit": "Nd", "Letter_Number": "Nl",
    "Other_Number": "No", "Punctuation": "P", "punct": "P", "Connector_Punctuation": "Pc",
    "Dash_Punctuation": "Pd", "Open_Punctuation": "Ps", "Close_Punctuation": "Pe",
    "Initial_Punctuation": "Pi", "Final_Punctuation": "Pf", "Other_Punctuation": "Po",
    "Symbol": "S", "Math_Symbol": "Sm", "Currency_Symbol": "Sc", "Modifier_Symbol": "Sk",
    "Other_Symbol": "So", "Separator": "Z", "Space_Separator": "Zs", "Line_Separator": "Zl",
    "Paragraph_Separator": "Zp", "Other": "C", "Control": "Cc", "cntrl": "Cc", "Format": "Cf",
    "Surrogate": "Cs", "Private_Use": "Co", "Unassigned": "Cn",
}  # fmt: skip
_GENERAL_CATEGORIES = frozenset(_GENERAL_CATEGORY_NAMES.values())


@functools.cache
def _category_ranges() -> dict[str, tuple[tuple[int, int], ...]]:
    ranges: dict[str, list[list[int]]] = {}
    for code in range(0x110000):
        category = unicodedata.category(chr(code))
        groups = [category, category[0]] + (["LC"] if category in ("Lu", "Ll", "Lt") else [])
        for group in groups:
            bucket = ranges.setdefault(group, [])
            if bucket and bucket[-1][1] == code - 1:
                bucket[-1][1] = code
            else:
                bucket.append([code, code])
    return {key: tuple((start, end) for start, end in value) for key, value in ranges.items()}


def _complement(ranges: tuple[tuple[int, int], ...]) -> tuple[tuple[int, int], ...]:
    output: list[tuple[int, int]] = []
    next_code = 0
    for start, end in ranges:
        if start > next_code:
            output.append((next_code, start - 1))
        next_code = end + 1
    if next_code <= 0x10FFFF:
        output.append((next_code, 0x10FFFF))
    return tuple(output)


def _property_ranges(name: str) -> tuple[tuple[int, int], ...]:
    """Code point ranges of a ``\\p{...}`` property (general categories and Any/ASCII/Assigned).

    Uses Python's Unicode database, which can be older than the JavaScript engine's.
    """
    key, _, value = name.partition("=")
    if value:
        if key not in ("General_Category", "gc"):
            raise _RegexSyntaxError("unsupported unicode property")
        name = value
    elif name == "Any":
        return ((0, 0x10FFFF),)
    elif name == "ASCII":
        return ((0, 0x7F),)
    elif name == "Assigned":
        return _complement(_category_ranges().get("Cn", ()))
    category = _GENERAL_CATEGORY_NAMES.get(name, name)
    if category not in _GENERAL_CATEGORIES:
        raise _RegexSyntaxError("unsupported unicode property")
    return _category_ranges().get(category, ())


def _read_property(source: str, index: int) -> tuple[str, int]:
    """Read ``\\p{...}``/``\\P{...}`` at ``index`` (the ``p``); returns (class body, next index)."""
    if not source.startswith("{", index + 1):
        raise _RegexSyntaxError("invalid property name")
    end = source.find("}", index + 2)
    if end < 0:
        raise _RegexSyntaxError("invalid property name")
    ranges = _property_ranges(source[index + 2 : end])
    if source[index] == "P":
        ranges = _complement(ranges)
    body = "".join(
        f"\\U{start:08x}" if start == end_code else f"\\U{start:08x}-\\U{end_code:08x}"
        for start, end_code in ranges
    )
    return body, end + 1


def _count_groups(source: str) -> tuple[int, dict[str, int]]:
    count = 0
    names: dict[str, int] = {}
    index = 0
    in_class = False
    while index < len(source):
        character = source[index]
        if character == "\\":
            index += 2
            continue
        if in_class:
            if character == "]":
                in_class = False
        elif character == "[":
            in_class = True
        elif character == "(":
            if not source.startswith("?", index + 1):
                count += 1
            elif source.startswith("?<", index + 1) and source[index + 3 : index + 4] not in (
                "=",
                "!",
            ):
                count += 1
                end = source.find(">", index + 3)
                if end > 0:
                    names[source[index + 3 : end]] = count
        index += 1
    return count, names


def _read_hex(source: str, index: int, digits: int) -> tuple[int, int]:
    text = source[index : index + digits]
    if len(text) != digits or not all(c in "0123456789abcdefABCDEF" for c in text):
        raise _RegexSyntaxError("invalid escape")
    return int(text, 16), index + digits


def _read_escape_char(source: str, index: int) -> tuple[int | None, int]:
    """Read a character escape after ``\\`` at ``index``; ``None`` when it is not one."""
    character = source[index]
    simple = {"f": 0x0C, "n": 0x0A, "r": 0x0D, "t": 0x09, "v": 0x0B}
    if character in simple:
        return simple[character], index + 1
    if character == "c":
        letter = source[index + 1 : index + 2]
        if letter.isascii() and letter.isalpha():
            return ord(letter) % 32, index + 2
        raise _RegexSyntaxError("invalid control escape")
    if character == "0":
        if source[index + 1 : index + 2].isdigit():
            raise _RegexSyntaxError("invalid decimal escape")
        return 0, index + 1
    if character == "x":
        return _read_hex(source, index + 1, 2)
    if character == "u":
        if source.startswith("{", index + 1):
            end = source.find("}", index + 2)
            digits = source[index + 2 : end] if end > 0 else ""
            if not digits or not all(c in "0123456789abcdefABCDEF" for c in digits):
                raise _RegexSyntaxError("invalid unicode escape")
            value = int(digits, 16)
            if value > 0x10FFFF:
                raise _RegexSyntaxError("invalid unicode escape")
            return value, end + 1
        value, after = _read_hex(source, index + 1, 4)
        if 0xD800 <= value <= 0xDBFF and source.startswith("\\u", after):
            try:
                low, low_after = _read_hex(source, after + 2, 4)
            except _RegexSyntaxError:
                return value, after
            if 0xDC00 <= low <= 0xDFFF:
                return 0x10000 + ((value - 0xD800) << 10) + (low - 0xDC00), low_after
        return value, after
    if character in _SYNTAX_CHARACTERS:
        return ord(character), index + 1
    return None, index


def _literal(code: int) -> str:
    return re.escape(chr(code)) if code >= 0x20 else f"\\x{code:02x}"


def _translate_class(source: str, index: int) -> tuple[str, int]:
    """Translate a character class starting after ``[``; returns (python, index after ``]``)."""
    negated = source.startswith("^", index)
    if negated:
        index += 1
    # Atoms: ("char", code), ("set", python_text) or ("dash", None) for an unescaped "-".
    atoms: list[tuple[str, Any]] = []
    while True:
        if index >= len(source):
            raise _RegexSyntaxError("unterminated character class")
        character = source[index]
        if character == "]":
            index += 1
            break
        if character != "\\":
            atoms.append(("dash", None) if character == "-" else ("char", ord(character)))
            index += 1
            continue
        index += 1
        if index >= len(source):
            raise _RegexSyntaxError("trailing backslash")
        escape = source[index]
        if escape in _CLASS_ESCAPES:
            atoms.append(("set", _CLASS_ESCAPES[escape]))
            index += 1
        elif escape in ("D", "W", "S"):
            atoms.append(("set", "\\" + escape))
            index += 1
        elif escape == "b":
            atoms.append(("char", 0x08))
            index += 1
        elif escape == "-":
            atoms.append(("char", ord("-")))
            index += 1
        elif escape in ("p", "P"):
            body, index = _read_property(source, index)
            atoms.append(("set", body))
        else:
            code, index = _read_escape_char(source, index)
            if code is None:
                raise _RegexSyntaxError("invalid escape")
            atoms.append(("char", code))

    def code_of(atom: tuple[str, Any]) -> int | None:
        if atom[0] == "dash":
            return ord("-")
        return atom[1] if atom[0] == "char" else None

    parts: list[str] = []
    position = 0
    while position < len(atoms):
        atom = atoms[position]
        if position + 2 < len(atoms) and atoms[position + 1][0] == "dash":
            start, end = code_of(atom), code_of(atoms[position + 2])
            if start is None or end is None:
                raise _RegexSyntaxError("invalid character class range")
            if start > end:
                raise _RegexSyntaxError("range out of order")
            parts.append(f"{_literal(start)}-{_literal(end)}")
            position += 3
            continue
        code = code_of(atom)
        parts.append(_literal(code) if code is not None else atom[1])
        position += 1
    body = "".join(parts)
    if not body:
        return ("(?s:.)" if negated else "(?!)"), index
    return f"[{'^' if negated else ''}{body}]", index


_QUANTIFIER = re.compile(r"\{([0-9]+)(,([0-9]*))?\}")


def _translate_js_regex(source: str) -> str:
    groups, names = _count_groups(source)
    output: list[str] = []
    index = 0
    can_quantify = False
    # Open groups: (is_lookaround, capture number or None). Lookarounds cannot be quantified.
    group_kinds: list[tuple[bool, int | None]] = []
    captures = 0
    closed: set[int] = set()

    def back_reference(number: int) -> str:
        # JavaScript matches the empty string for a group that has not captured (forward
        # references, references inside the group itself, non-participating groups).
        return f"(?({number})\\{number})" if number in closed else "(?:)"

    while index < len(source):
        character = source[index]
        if character == "\\":
            index += 1
            if index >= len(source):
                raise _RegexSyntaxError("trailing backslash")
            escape = source[index]
            if escape in _CLASS_ESCAPES:
                output.append(f"[{_CLASS_ESCAPES[escape]}]")
                index += 1
            elif escape in ("D", "W", "S"):
                output.append(f"[^{_CLASS_ESCAPES[escape.lower()]}]")
                index += 1
            elif escape in ("b", "B"):
                output.append("\\" + escape)
                index += 1
                can_quantify = False
                continue
            elif escape in "123456789":
                end = index
                while end < len(source) and source[end].isdigit():
                    end += 1
                number = int(source[index:end])
                if number > groups:
                    raise _RegexSyntaxError("invalid back reference")
                output.append(back_reference(number))
                index = end
            elif escape == "k":
                end = source.find(">", index)
                name = (
                    source[index + 2 : end]
                    if source.startswith("<", index + 1) and end > 0
                    else None
                )
                if name is None or name not in names:
                    raise _RegexSyntaxError("invalid named reference")
                output.append(back_reference(names[name]))
                index = end + 1
            elif escape in ("p", "P"):
                body, index = _read_property(source, index)
                output.append(f"[{body}]" if body else "(?!)")
            else:
                code, index = _read_escape_char(source, index)
                if code is None:
                    raise _RegexSyntaxError("invalid escape")
                output.append(_literal(code))
            can_quantify = True
            continue
        if character == "[":
            text, index = _translate_class(source, index + 1)
            output.append(text)
            can_quantify = True
            continue
        if character == "(":
            if source.startswith("?", index + 1):
                for prefix in ("?:", "?=", "?!", "?<=", "?<!"):
                    if source.startswith(prefix, index + 1):
                        group_kinds.append((prefix != "?:", None))
                        output.append("(" + prefix)
                        index += 1 + len(prefix)
                        break
                else:
                    if source.startswith("?<", index + 1):
                        end = source.find(">", index + 3)
                        name = source[index + 3 : end] if end > 0 else ""
                        if not re.fullmatch(r"[A-Za-z_$][A-Za-z0-9_$]*", name):
                            raise _RegexSyntaxError("invalid group name")
                        captures += 1
                        group_kinds.append((False, captures))
                        output.append("(")
                        index = end + 1
                    else:
                        raise _RegexSyntaxError("invalid group")
            else:
                captures += 1
                group_kinds.append((False, captures))
                output.append("(")
                index += 1
            can_quantify = False
            continue
        if character == ")":
            if not group_kinds:
                raise _RegexSyntaxError("unmatched parenthesis")
            lookaround, number = group_kinds.pop()
            if number is not None:
                closed.add(number)
            output.append(")")
            index += 1
            can_quantify = not lookaround
            continue
        if character in "*+?" or character == "{":
            if character == "{":
                match = _QUANTIFIER.match(source, index)
                if not match:
                    raise _RegexSyntaxError("lone quantifier bracket")
                if match.group(3):
                    if int(match.group(1)) > int(match.group(3)):
                        raise _RegexSyntaxError("numbers out of order")
                text = match.group(0)
                index = match.end()
            else:
                text = character
                index += 1
            if not can_quantify:
                raise _RegexSyntaxError("nothing to repeat")
            if source.startswith("?", index):
                text += "?"
                index += 1
            output.append(text)
            can_quantify = False
            continue
        if character in "}]":
            raise _RegexSyntaxError("lone bracket")
        if character == "|":
            output.append("|")
            index += 1
            can_quantify = False
            continue
        if character == "^":
            output.append("^")
            index += 1
            can_quantify = False
            continue
        if character == "$":
            output.append("\\Z")
            index += 1
            can_quantify = False
            continue
        if character == ".":
            output.append("[^\\n\\r\\u2028\\u2029]")
            index += 1
            can_quantify = True
            continue
        output.append(_literal(ord(character)))
        index += 1
        can_quantify = True
    if group_kinds:
        raise _RegexSyntaxError("unterminated group")
    return "".join(output)


@functools.lru_cache(maxsize=512)
def _compile_js_regex(source: str) -> re.Pattern[str]:
    """``new RegExp(source, "u")``; raises ``_RegexSyntaxError`` where JavaScript throws."""
    try:
        return re.compile(_translate_js_regex(source), re.ASCII)
    except re.error as error:
        raise _RegexSyntaxError(str(error)) from error


def _regex_test(source: str, text: str) -> bool:
    return _compile_js_regex(source).search(text) is not None


def _regex_is_valid(source: str) -> bool:
    try:
        _compile_js_regex(source)
    except _RegexSyntaxError:
        return False
    return True


# ---------------------------------------------------------------------------------------------
# Issue bookkeeping.


def _issue_state(issues: list[dict[str, str]] | None = None) -> dict[str, Any]:
    return {
        "issues": [] if issues is None else issues,
        "truncated": False,
        "resourceReported": False,
    }


def _safe_string(value: Any) -> str:
    return value if isinstance(value, str) else _js.to_str(value)


def _escape_piece(character: str) -> str:
    return f"\\u{{{ord(character):x}}}"


def _bounded_text(value: Any, limit: int = MAX_ISSUE_MESSAGE_LENGTH) -> str:
    output: list[str] = []
    length = 0
    for character in _safe_string(value):
        code = ord(character)
        piece = character if 0x20 <= code <= 0x7E else _escape_piece(character)
        if length + len(piece) > limit - 3:
            output.append("...")
            break
        output.append(piece)
        length += len(piece)
    return "".join(output)


def _is_segment_safe(character: str) -> bool:
    return (character.isascii() and character.isalnum()) or character in ("_", "-")


def _bounded_segment(value: Any) -> str:
    output: list[str] = []
    length = 0
    for character in _safe_string(value):
        piece = character if _is_segment_safe(character) else _escape_piece(character)
        if length + len(piece) > _MAX_PATH_SEGMENT_LENGTH - 3:
            output.append("...")
            break
        output.append(piece)
        length += len(piece)
    return "".join(output)


def _clip_path(candidate: str) -> str:
    if len(candidate) <= MAX_ISSUE_PATH_LENGTH:
        return candidate
    return f"{candidate[: MAX_ISSUE_PATH_LENGTH - 3]}..."


def _property_path(path: str, key: Any) -> str:
    return _clip_path(f"{path}.{_bounded_segment(key)}")


def _item_path(path: str, index: int) -> str:
    return _clip_path(f"{path}[{index}]")


def _bounded_path(value: Any) -> str:
    output: list[str] = []
    length = 0
    for character in _safe_string(value):
        safe = (character.isascii() and character.isalnum()) or character in "$._-[]"
        piece = character if safe else _escape_piece(character)
        if length + len(piece) > MAX_ISSUE_PATH_LENGTH - 3:
            output.append("...")
            break
        output.append(piece)
        length += len(piece)
    result = "".join(output)
    if result.startswith("$"):
        return result
    return "$" + (f".{result}" if result else "")


def _add_issue(target: Any, path: Any, keyword: Any, message: Any) -> None:
    state = _issue_state(target) if isinstance(target, list) else target
    if not state or state["truncated"]:
        return
    if len(state["issues"]) >= MAX_ISSUE_COUNT - 1:
        state["issues"].append(
            {
                "path": _bounded_path(path),
                "keyword": "limit",
                "message": "validation issue limit exceeded; further issues were truncated.",
            }
        )
        state["truncated"] = True
        return
    state["issues"].append(
        {
            "path": _bounded_path(path),
            "keyword": _bounded_text(keyword, 64),
            "message": _bounded_text(message),
        }
    )


def _add_resource_issue(
    state: dict[str, Any] | None,
    path: str,
    message: str = "bounded validation resource limit exceeded.",
) -> None:
    if not state or state["resourceReported"]:
        return
    state["resourceReported"] = True
    target = state.get("issueTarget")
    _add_issue(state if target is None else target, path, "resourceLimit", message)


def _malformed_schema(target: Any, path: str, keyword: str, message: str) -> None:
    _add_issue(target, path, "schema", f"{_bounded_text(keyword, 96)}: {message}")


# ---------------------------------------------------------------------------------------------
# Value classification.


def _is_array(value: Any) -> bool:
    return isinstance(value, list)


def is_plain_record(value: Any) -> bool:
    return isinstance(value, dict)


def _is_plain_object(value: Any) -> bool:
    return isinstance(value, dict)


def _is_composite(value: Any) -> bool:
    return isinstance(value, (list, dict))


def _exceeds_string_limit(text: str) -> bool:
    """``text.length > MAX_STRING_LENGTH`` with JavaScript's UTF-16 length."""
    if len(text) > MAX_STRING_LENGTH:
        return True
    if len(text) * 2 <= MAX_STRING_LENGTH:
        return False
    return len(text.encode("utf-16-le", "surrogatepass")) // 2 > MAX_STRING_LENGTH


# ---------------------------------------------------------------------------------------------
# Detaching (copying and bounding) JSON data.


def _detach_json(value: Any, path: str, target: Any, state: dict[str, Any], depth: int = 0) -> Any:
    if depth > MAX_SCHEMA_DEPTH:
        _add_resource_issue(state, path, "maximum detached-data depth exceeded.")
        return _INVALID
    if value is None:
        return None
    if isinstance(value, bool):
        return value
    if callable(value):
        _add_issue(target, path, "json", "value must be JSON-compatible detached data.")
        return _INVALID
    if _js.is_number(value):
        if not _js.is_finite(value):
            _add_issue(target, path, "json", "number must be finite.")
            return _INVALID
        return value
    if isinstance(value, str):
        if _exceeds_string_limit(value):
            _add_resource_issue(state, path, "string exceeds the bounded validation length.")
            return _INVALID
        return value
    if not _is_composite(value) or (
        isinstance(value, dict) and not all(isinstance(key, str) for key in value)
    ):
        _add_issue(target, path, "json", "value must be a plain JSON object or array.")
        return _INVALID
    state["nodes"] += 1
    if state["nodes"] > MAX_SCHEMA_NODES:
        _add_resource_issue(state, path, "maximum detached-data node count exceeded.")
        return _INVALID
    if id(value) in state["active"]:
        _add_issue(target, path, "circular", "cyclic values are not supported.")
        return _INVALID

    array = isinstance(value, list)
    # Reflect.ownKeys of an array also lists "length".
    key_count = len(value) + 1 if array else len(value)
    max_own_keys = MAX_ARRAY_LENGTH + 1 if array else MAX_SCHEMA_NODES
    if key_count > max_own_keys:
        _add_resource_issue(state, path, "maximum detached-data property count exceeded.")
        return _INVALID

    state["active"].add(id(value))
    try:
        if array:
            length = len(value)
            state["entries"] += length
            if state["entries"] > MAX_SCHEMA_NODES:
                _add_resource_issue(state, path, "maximum detached-data member count exceeded.")
                return _INVALID
            detached: list[Any] = [None] * length
            valid = True
            for index in range(length):
                if state["resourceReported"]:
                    valid = False
                    break
                child = _detach_json(
                    value[index], _item_path(path, index), target, state, depth + 1
                )
                if child is _INVALID:
                    valid = False
                else:
                    detached[index] = child
            return detached if valid else _INVALID

        keys = _js.object_keys(value)
        state["entries"] += len(keys)
        if state["entries"] > MAX_SCHEMA_NODES:
            _add_resource_issue(state, path, "maximum detached-data member count exceeded.")
            return _INVALID
        detached_object: dict[str, Any] = {}
        valid = True
        for key in keys:
            if state["resourceReported"]:
                valid = False
                break
            child = _detach_json(value[key], _property_path(path, key), target, state, depth + 1)
            if child is _INVALID:
                valid = False
            else:
                detached_object[key] = child
        return detached_object if valid else _INVALID
    finally:
        state["active"].discard(id(value))


def _detach_boundary(value: Any, path: str, target: Any) -> Any:
    state = {
        "nodes": 0,
        "entries": 0,
        "active": set(),
        "resourceReported": False,
        "issueTarget": target,
    }
    try:
        return _detach_json(value, path, target, state)
    except Exception:
        _add_issue(target, path, "json", "value could not be detached safely.")
        return _INVALID


# ---------------------------------------------------------------------------------------------
# Schema shape scan.


def _is_schema_node(value: Any) -> bool:
    return value is True or value is False or _is_plain_object(value)


def _schema_child_path(path: str, key: str) -> str:
    return f"{path}.{_bounded_segment(key)}"


def _validate_schema_shape(
    schema: Any, path: str, target: Any, queue: list[dict[str, Any]]
) -> None:
    if schema is True or schema is False:
        return
    if not _is_plain_object(schema):
        _malformed_schema(target, path, "schema", "schema must be an object or boolean.")
        return

    for keyword in _js.object_keys(schema):
        if keyword not in _SUPPORTED_KEYWORDS and not keyword.startswith("x-"):
            _add_issue(
                target,
                path,
                "unsupported",
                f"schema keyword is not supported by this validator: {_bounded_text(keyword, 96)}.",
            )

    for keyword in ("$schema", "$id", "title", "description", "$comment"):
        if keyword in schema and not isinstance(schema[keyword], str):
            _malformed_schema(
                target, _schema_child_path(path, keyword), keyword, "must be a string."
            )
    for keyword in ("deprecated", "readOnly", "writeOnly"):
        if keyword in schema and not isinstance(schema[keyword], bool):
            _malformed_schema(
                target, _schema_child_path(path, keyword), keyword, "must be a boolean."
            )
    if "format" in schema and not isinstance(schema["format"], str):
        _malformed_schema(target, _schema_child_path(path, "format"), "format", "must be a string.")
    if "examples" in schema and not _is_array(schema["examples"]):
        _malformed_schema(
            target, _schema_child_path(path, "examples"), "examples", "must be an array."
        )

    for keyword in ("anyOf", "oneOf", "allOf"):
        if keyword not in schema:
            continue
        branches = schema[keyword]
        if not _is_array(branches) or len(branches) == 0:
            _malformed_schema(
                target,
                _schema_child_path(path, keyword),
                keyword,
                "must be a non-empty array of schemas.",
            )
            continue
        for index, branch in enumerate(branches):
            child_path = _item_path(_schema_child_path(path, keyword), index)
            if not _is_schema_node(branch):
                _malformed_schema(
                    target, child_path, keyword, "branch must be an object or boolean schema."
                )
            else:
                queue.append({"schema": branch, "path": child_path})

    if "not" in schema:
        child_path = _schema_child_path(path, "not")
        if not _is_schema_node(schema["not"]):
            _malformed_schema(target, child_path, "not", "must be an object or boolean schema.")
        else:
            queue.append({"schema": schema["not"], "path": child_path})

    for keyword in ("properties", "patternProperties"):
        if keyword not in schema:
            continue
        property_schemas = schema[keyword]
        prefix = _schema_child_path(path, keyword)
        if not _is_plain_object(property_schemas):
            _malformed_schema(target, prefix, keyword, "must be an object of schemas.")
            continue
        for key in _js.object_keys(property_schemas):
            property_schema = property_schemas[key]
            child_path = _property_path(prefix, key)
            if not _is_schema_node(property_schema):
                _malformed_schema(
                    target, child_path, keyword, "property schema must be an object or boolean."
                )
            else:
                queue.append({"schema": property_schema, "path": child_path})
            if keyword == "patternProperties" and not _regex_is_valid(key):
                _malformed_schema(
                    target, child_path, keyword, "contains an invalid regular expression."
                )

    if "additionalProperties" in schema:
        child_path = _schema_child_path(path, "additionalProperties")
        additional = schema["additionalProperties"]
        if not _is_schema_node(additional):
            _malformed_schema(
                target, child_path, "additionalProperties", "must be an object or boolean schema."
            )
        elif _is_plain_object(additional):
            queue.append({"schema": additional, "path": child_path})

    if "items" in schema:
        child_path = _schema_child_path(path, "items")
        items = schema["items"]
        if not _is_schema_node(items):
            _malformed_schema(
                target,
                child_path,
                "items",
                "must be an object or boolean schema; tuple array syntax is not supported.",
            )
        elif _is_plain_object(items):
            queue.append({"schema": items, "path": child_path})

    if "type" in schema:
        types = schema["type"] if _is_array(schema["type"]) else [schema["type"]]
        if (
            len(types) == 0
            or any(not isinstance(kind, str) or kind not in _KNOWN_TYPES for kind in types)
            or len(set(types)) != len(types)
        ):
            _malformed_schema(
                target,
                _schema_child_path(path, "type"),
                "type",
                "must contain one or more distinct supported type names.",
            )
    if "enum" in schema and (not _is_array(schema["enum"]) or len(schema["enum"]) == 0):
        _malformed_schema(
            target, _schema_child_path(path, "enum"), "enum", "must be a non-empty array."
        )
    if "required" in schema:
        required = schema["required"]
        if (
            not _is_array(required)
            or any(not isinstance(key, str) for key in required)
            or len(set(required)) != len(required)
        ):
            _malformed_schema(
                target,
                _schema_child_path(path, "required"),
                "required",
                "must be an array of distinct strings.",
            )
    for keyword in ("minLength", "maxLength", "minItems", "maxItems"):
        if keyword in schema and (not _js.is_integer(schema[keyword]) or schema[keyword] < 0):
            _malformed_schema(
                target,
                _schema_child_path(path, keyword),
                keyword,
                "must be a non-negative integer.",
            )
    for keyword in ("minimum", "maximum"):
        if keyword in schema and not _js.is_finite(schema[keyword]):
            _malformed_schema(
                target, _schema_child_path(path, keyword), keyword, "must be a finite number."
            )
    if "pattern" in schema:
        if not isinstance(schema["pattern"], str):
            _malformed_schema(
                target, _schema_child_path(path, "pattern"), "pattern", "must be a string."
            )
        elif not _regex_is_valid(schema["pattern"]):
            _malformed_schema(
                target,
                _schema_child_path(path, "pattern"),
                "pattern",
                "must be a valid regular expression.",
            )
    if "uniqueItems" in schema and not isinstance(schema["uniqueItems"], bool):
        _malformed_schema(
            target, _schema_child_path(path, "uniqueItems"), "uniqueItems", "must be a boolean."
        )


def _scan_schema_keywords(schema: Any, target: dict[str, Any]) -> None:
    queue: list[dict[str, Any]] = [{"schema": schema, "path": "$"}]
    queue_index = 0
    visited = 0
    while queue_index < len(queue) and not target["truncated"]:
        current = queue[queue_index]
        queue_index += 1
        visited += 1
        if visited > MAX_SCHEMA_NODES:
            _add_resource_issue(
                target, current["path"], "maximum schema traversal node count exceeded."
            )
            break
        _validate_schema_shape(current["schema"], current["path"], target, queue)


# ---------------------------------------------------------------------------------------------
# Value validation.


def _days_in_month(year: int, month: int) -> int:
    if month == 2:
        leap = year % 400 == 0 or (year % 4 == 0 and year % 100 != 0)
        return 29 if leap else 28
    return 30 if month in (4, 6, 9, 11) else 31


def _is_valid_date_time(value: Any) -> bool:
    if not isinstance(value, str):
        return False
    match = _DATE_TIME_PATTERN.match(value)
    if not match:
        return False
    year, month, day, hour, minute, second = (int(match.group(index)) for index in range(1, 7))
    if month < 1 or month > 12 or day < 1 or day > _days_in_month(year, month):
        return False
    if hour > 23 or minute > 59 or second > 59:
        return False
    if match.group(7):
        if int(match.group(8)) > 23 or int(match.group(9)) > 59:
            return False
    return True


def _type_matches(value: Any, kind: Any) -> bool:
    if kind not in _KNOWN_TYPES:
        return False
    if kind == "null":
        return value is None
    if kind == "array":
        return _is_array(value)
    if kind == "object":
        return _is_plain_object(value)
    if kind == "integer":
        return _js.is_integer(value)
    if kind == "number":
        return _js.is_finite(value)
    if kind == "boolean":
        return isinstance(value, bool)
    return isinstance(value, str)


def _object_is(left: Any, right: Any) -> bool:
    """``Object.is`` for detached JSON values (composites by identity)."""
    if _js.is_number(left) and _js.is_number(right):
        if left != left and right != right:
            return True
        if left == 0 and right == 0:
            return math.copysign(1.0, left) == math.copysign(1.0, right)
        return left == right
    if _is_composite(left) or _is_composite(right):
        return left is right
    return type(left) is type(right) and left == right


def _same_type(left: Any, right: Any) -> bool:
    return _js.typeof(left) == _js.typeof(right)


def _utf16_sort_key(text: str) -> bytes:
    return text.encode("utf-16-be", "surrogatepass")


def _same_value(left: Any, right: Any, context: dict[str, Any], path: str) -> bool:
    stack: list[tuple[Any, Any]] = [(left, right)]
    seen_pairs: dict[int, set[int]] = {}
    while stack:
        steps = context["steps"]
        context["steps"] = steps + 1
        if steps > MAX_VALIDATION_STEPS:
            _add_resource_issue(
                context["output"], path, "maximum equality traversal budget exceeded."
            )
            return False
        current_left, current_right = stack.pop()
        if _object_is(current_left, current_right):
            continue
        if not _same_type(current_left, current_right):
            return False
        if (
            not _is_composite(current_left)
            or not _is_composite(current_right)
            or _is_array(current_left) != _is_array(current_right)
        ):
            return False
        paired = seen_pairs.get(id(current_left))
        if paired is not None and id(current_right) in paired:
            continue
        if paired is None:
            paired = set()
            seen_pairs[id(current_left)] = paired
        paired.add(id(current_right))
        if _is_array(current_left):
            if len(current_left) != len(current_right):
                return False
            for index in range(len(current_left)):
                stack.append((current_left[index], current_right[index]))
            continue
        left_keys = sorted(current_left, key=_utf16_sort_key)
        right_keys = sorted(current_right, key=_utf16_sort_key)
        if len(left_keys) != len(right_keys):
            return False
        for left_key, right_key in zip(left_keys, right_keys, strict=True):
            if left_key != right_key:
                return False
            stack.append((current_left[left_key], current_right[right_key]))
    return True


def _string_length(value: str) -> int:
    """``[...value].length``: code points."""
    return len(value)


def _validate_value(
    schema: Any,
    value: Any,
    path: str,
    target: Any,
    context: dict[str, Any],
    depth: int = 0,
) -> None:
    steps = context["steps"]
    context["steps"] = steps + 1
    if steps > MAX_VALIDATION_STEPS:
        _add_resource_issue(
            context["output"], path, "maximum schema/value traversal budget exceeded."
        )
        return
    if depth > MAX_SCHEMA_DEPTH:
        _add_resource_issue(
            context["output"], path, "maximum schema/value validation depth exceeded."
        )
        return
    if schema is True or schema is None:
        return
    if schema is False:
        _add_issue(target, path, "falseSchema", "value is not allowed by the schema.")
        return
    if not _is_plain_object(schema):
        _add_issue(target, path, "schema", "schema must be an object or boolean.")
        return

    if _is_array(schema.get("anyOf")):
        branch_matches = False
        for branch in schema["anyOf"]:
            branch_issues = _issue_state()
            _validate_value(branch, value, path, branch_issues, context, depth + 1)
            if len(branch_issues["issues"]) == 0:
                branch_matches = True
        if not branch_matches:
            _add_issue(target, path, "anyOf", "value does not match any allowed schema branch.")
    if _is_array(schema.get("oneOf")):
        match_count = 0
        for branch in schema["oneOf"]:
            branch_issues = _issue_state()
            _validate_value(branch, value, path, branch_issues, context, depth + 1)
            if len(branch_issues["issues"]) == 0:
                match_count += 1
        if match_count != 1:
            _add_issue(target, path, "oneOf", "value must match exactly one schema branch.")
    if _is_array(schema.get("allOf")):
        for branch in schema["allOf"]:
            _validate_value(branch, value, path, target, context, depth + 1)
    if "not" in schema:
        not_issues = _issue_state()
        _validate_value(schema["not"], value, path, not_issues, context, depth + 1)
        if len(not_issues["issues"]) == 0:
            _add_issue(target, path, "not", "value must not match the excluded schema.")

    if "const" in schema and not _same_value(value, schema["const"], context, path):
        _add_issue(target, path, "const", "value must equal the schema const value.")
    if _is_array(schema.get("enum")):
        matched = False
        for candidate in schema["enum"]:
            if _same_value(value, candidate, context, path):
                matched = True
                break
        if not matched:
            _add_issue(target, path, "enum", "value is not in the allowed set.")
    if schema.get("type") is not None:
        types = schema["type"] if _is_array(schema["type"]) else [schema["type"]]
        if not any(_type_matches(value, kind) for kind in types):
            joined = ", ".join("" if kind is None else _js.to_str(kind) for kind in types)
            _add_issue(target, path, "type", f"value must have one of these types: {joined}.")
            return

    if isinstance(value, str):
        length = _string_length(value)
        min_length = schema.get("minLength")
        max_length = schema.get("maxLength")
        if min_length is not None and length < min_length:
            _add_issue(
                target,
                path,
                "minLength",
                f"string length must be at least {_js.to_str(min_length)}.",
            )
        if max_length is not None and length > max_length:
            _add_issue(
                target,
                path,
                "maxLength",
                f"string length must be at most {_js.to_str(max_length)}.",
            )
        if "pattern" in schema:
            try:
                if not _regex_test(schema["pattern"], value):
                    _add_issue(
                        target, path, "pattern", "string does not match the required pattern."
                    )
            except (_RegexSyntaxError, TypeError):
                _add_issue(target, path, "schema", "schema contains an invalid regular expression.")
        if schema.get("format") == "date-time" and not _is_valid_date_time(value):
            _add_issue(target, path, "format", "string must be a valid RFC3339 date-time.")
    if _js.is_finite(value):
        minimum = schema.get("minimum")
        maximum = schema.get("maximum")
        if minimum is not None and value < minimum:
            _add_issue(target, path, "minimum", f"number must be at least {_js.to_str(minimum)}.")
        if maximum is not None and value > maximum:
            _add_issue(target, path, "maximum", f"number must be at most {_js.to_str(maximum)}.")

    if _is_array(value):
        min_items = schema.get("minItems")
        max_items = schema.get("maxItems")
        if min_items is not None and len(value) < min_items:
            _add_issue(
                target,
                path,
                "minItems",
                f"array must contain at least {_js.to_str(min_items)} item(s).",
            )
        if max_items is not None and len(value) > max_items:
            _add_issue(
                target,
                path,
                "maxItems",
                f"array must contain at most {_js.to_str(max_items)} item(s).",
            )
        if _js.truthy(schema.get("uniqueItems")):
            duplicate = False
            index = 0
            while index < len(value) and not duplicate:
                for previous in range(index):
                    if _same_value(value[previous], value[index], context, path):
                        duplicate = True
                        break
                    if context["output"]["resourceReported"]:
                        break
                index += 1
            if duplicate:
                _add_issue(target, path, "uniqueItems", "array items must be unique.")
        if schema.get("items") is not None:
            for index, item in enumerate(value):
                _validate_value(
                    schema["items"], item, _item_path(path, index), target, context, depth + 1
                )
                if context["output"]["resourceReported"]:
                    break

    if _is_plain_object(value):
        required = schema.get("required")
        for key in [] if required is None else required:
            if key not in value:
                _add_issue(
                    target, _property_path(path, key), "required", "required property is missing."
                )
        properties = schema.get("properties")
        pattern_properties = schema.get("patternProperties")
        additional = schema.get("additionalProperties")
        for key in _js.object_keys(value):
            child_path = _property_path(path, key)
            evaluated = False
            if _is_plain_object(properties) and key in properties:
                evaluated = True
                _validate_value(properties[key], value[key], child_path, target, context, depth + 1)
            matching_patterns: list[Any] = []
            if _is_plain_object(pattern_properties):
                for pattern in _js.object_keys(pattern_properties):
                    try:
                        if _regex_test(pattern, key):
                            matching_patterns.append(pattern_properties[pattern])
                    except _RegexSyntaxError:
                        _add_issue(
                            target,
                            child_path,
                            "schema",
                            "schema contains an invalid regular expression.",
                        )
            if matching_patterns:
                evaluated = True
                for property_schema in matching_patterns:
                    _validate_value(
                        property_schema, value[key], child_path, target, context, depth + 1
                    )
            if not evaluated and additional is False:
                _add_issue(
                    target, child_path, "additionalProperties", "unknown property is not allowed."
                )
            elif not evaluated and _is_plain_object(additional):
                _validate_value(additional, value[key], child_path, target, context, depth + 1)
            if context["output"]["resourceReported"]:
                break


# ---------------------------------------------------------------------------------------------
# Results.


def _schema_id(schema: Any) -> str | None:
    if _js.truthy(schema) and isinstance(schema, dict) and isinstance(schema.get("$id"), str):
        return _bounded_text(schema["$id"])
    return None


def _issue_field(issue: Any, key: str, fallback: str) -> Any:
    value = issue.get(key) if isinstance(issue, dict) else None
    return fallback if value is None else value


def _detach_issues(issues: list[Any]) -> list[dict[str, str]]:
    return [
        {
            "path": _bounded_path(_issue_field(issue, "path", "$")),
            "keyword": _bounded_text(_issue_field(issue, "keyword", "validation"), 64),
            "message": _bounded_text(_issue_field(issue, "message", "validation failed.")),
        }
        for issue in issues[:MAX_ISSUE_COUNT]
    ]


def _freeze_issue_result(schema: Any, issues: list[Any]) -> dict[str, Any]:
    detached_issues = _detach_issues(issues)
    return {
        "valid": len(detached_issues) == 0,
        "schemaId": _schema_id(schema),
        "issues": detached_issues,
    }


def _run_validation(schema: Any, value: Any) -> dict[str, Any]:
    state = _issue_state()
    detached_schema = _detach_boundary(schema, "$schema", state)
    detached_value = _detach_boundary(value, "$", state)
    if detached_schema is not _INVALID and (
        detached_schema is True or detached_schema is False or _is_plain_object(detached_schema)
    ):
        _scan_schema_keywords(detached_schema, state)
    elif detached_schema is not True and detached_schema is not False:
        _malformed_schema(state, "$", "schema", "schema must be an object or boolean.")
    if detached_schema is _INVALID or detached_value is _INVALID or len(state["issues"]) > 0:
        return {
            "result": _freeze_issue_result(
                None if detached_schema is _INVALID else detached_schema, state["issues"]
            ),
            "value": None,
        }
    output = _issue_state()
    context = {"steps": 0, "output": output}
    _validate_value(detached_schema, detached_value, "$", output, context)
    return {
        "result": _freeze_issue_result(detached_schema, output["issues"]),
        "value": detached_value,
    }


def validate_against_schema(schema: Any, value: Any) -> dict[str, Any]:
    try:
        return _run_validation(schema, value)["result"]
    except Exception:
        state = _issue_state()
        _add_issue(state, "$", "json", "schema and value could not be validated safely.")
        return _freeze_issue_result(None, state["issues"])


class SchemaValidationError(_js.JsError):
    js_name = "SchemaValidationError"

    def __init__(
        self, schema: Any, issues: list[Any] | None, schema_id_override: Any = None
    ) -> None:
        identifier = schema_id_override
        if identifier is None:
            identifier = _schema_id(schema)
        if identifier is None:
            identifier = "the requested schema"
        super().__init__(_bounded_text(f"Value does not satisfy {_safe_string(identifier)}."))
        self.name = "SchemaValidationError"
        self.schema_id = (
            _schema_id(schema) if schema_id_override is None else _bounded_text(schema_id_override)
        )
        self.schemaId = self.schema_id
        self.issues = _detach_issues(issues or [])


def _strict_equal(left: Any, right: Any) -> bool:
    if _js.is_number(left) and _js.is_number(right):
        return left == right
    if _is_composite(left) or _is_composite(right):
        return left is right
    return type(left) is type(right) and left == right


_SEMANTIC_STATUSES = ("pass", "warning", "fail", "unknown", "error", "info", "idle")


def _validation_projection_semantics(value: Any, issues: Any, path_prefix: str = "$") -> None:
    items = value.get("items")
    summary = value.get("summary")
    if not _is_array(items) or not _is_plain_object(summary):
        return
    counts = {status: 0 for status in _SEMANTIC_STATUSES}
    for item in items:
        if (
            _is_plain_object(item)
            and isinstance(item.get("status"), str)
            and item["status"] in counts
        ):
            counts[item["status"]] += 1
    if not _strict_equal(summary.get("total"), len(items)):
        _add_issue(
            issues,
            f"{path_prefix}.summary.total",
            "semantic",
            "summary.total must equal items.length.",
        )
    for status in _SEMANTIC_STATUSES:
        if not _strict_equal(summary.get(status), counts[status]):
            _add_issue(
                issues,
                f"{path_prefix}.summary.{status}",
                "semantic",
                f"summary.{status} must equal the number of {status} items.",
            )
    total = 0.0
    for status in _SEMANTIC_STATUSES:
        total += _js.to_number(summary.get(status)) if status in summary else math.nan
    if not _strict_equal(total, summary.get("total")):
        _add_issue(
            issues,
            f"{path_prefix}.summary",
            "semantic",
            "summary status counts must sum to summary.total.",
        )


def _calculation_result_semantics(value: Any, issues: Any) -> None:
    if isinstance(value, dict) and _is_plain_object(value.get("validation")):
        _validation_projection_semantics(value["validation"], issues, "$.validation")


def _make_validator(schema: Any, semantic: Any = None) -> Any:
    def validator(value: Any) -> dict[str, Any]:
        run = _run_validation(schema, value)
        if not semantic or not run["result"]["valid"]:
            return run["result"]
        semantic_issues = _issue_state()
        try:
            semantic(run["value"], semantic_issues)
        except Exception:
            _add_issue(
                semantic_issues,
                "$",
                "semantic",
                "semantic validation could not inspect detached data safely.",
            )
        if semantic_issues["issues"]:
            return _freeze_issue_result(schema, semantic_issues["issues"])
        return run["result"]

    return validator


def _make_assertion(schema: Any, validator: Any = None) -> Any:
    check = _make_validator(schema) if validator is None else validator

    def assertion(value: Any) -> Any:
        result = check(value)
        if not result["valid"]:
            raise SchemaValidationError(schema, result["issues"], result["schemaId"])
        return value

    return assertion


def assert_detached_against_schema(schema: Any, value: Any) -> Any:
    """Validate and return the detached copy inspected by the schema boundary.

    Callers that persist or hash authority must use this form rather than retaining the
    original caller-owned object.
    """
    run = _run_validation(schema, value)
    if not run["result"]["valid"]:
        raise SchemaValidationError(schema, run["result"]["issues"], run["result"]["schemaId"])
    return run["value"]


validate_calculation_request = _make_validator(calculation_request_schema)
validate_calculation_result = _make_validator(
    calculation_result_schema, _calculation_result_semantics
)
validate_calculation_projection = _make_validator(calculation_projection_schema)
validate_validation_projection = _make_validator(
    validation_projection_schema, _validation_projection_semantics
)
validate_replay_metadata = _make_validator(replay_metadata_schema)
validate_source_pack_selection = _make_validator(source_pack_selection_schema)
validate_behavior_identity = _make_validator(behavior_identity_schema)

assert_calculation_request = _make_assertion(
    calculation_request_schema, validate_calculation_request
)
assert_calculation_result = _make_assertion(calculation_result_schema, validate_calculation_result)
assert_calculation_projection = _make_assertion(
    calculation_projection_schema, validate_calculation_projection
)
assert_validation_projection = _make_assertion(
    validation_projection_schema, validate_validation_projection
)
assert_replay_metadata = _make_assertion(replay_metadata_schema, validate_replay_metadata)
assert_source_pack_selection = _make_assertion(
    source_pack_selection_schema, validate_source_pack_selection
)
assert_behavior_identity = _make_assertion(behavior_identity_schema, validate_behavior_identity)


def is_calculation_request(value: Any) -> bool:
    return validate_calculation_request(value)["valid"]


def is_calculation_result(value: Any) -> bool:
    return validate_calculation_result(value)["valid"]


def is_calculation_projection(value: Any) -> bool:
    return validate_calculation_projection(value)["valid"]


def is_validation_projection(value: Any) -> bool:
    return validate_validation_projection(value)["valid"]


def is_replay_metadata(value: Any) -> bool:
    return validate_replay_metadata(value)["valid"]


def is_source_pack_selection(value: Any) -> bool:
    return validate_source_pack_selection(value)["valid"]


def is_behavior_identity(value: Any) -> bool:
    return validate_behavior_identity(value)["valid"]


# Names inherited from ``Object.prototype`` resolve on the frozen JS schema map: the function
# ones reach the validator as a non-JSON function, ``__proto__`` as a non-plain object.
_OBJECT_PROTOTYPE_FUNCTIONS = frozenset([
    "constructor", "__defineGetter__", "__defineSetter__", "hasOwnProperty", "__lookupGetter__",
    "__lookupSetter__", "isPrototypeOf", "propertyIsEnumerable", "toString", "valueOf",
    "toLocaleString",
])  # fmt: skip


def _inherited_function() -> None:
    return None


def validate_calculation_document(schema_version: Any, value: Any) -> dict[str, Any]:
    key = _js.to_str(schema_version) if schema_version is not None else "undefined"
    schema: Any
    if key in calculation_schemas:
        schema = calculation_schemas[key]
    elif key in _OBJECT_PROTOTYPE_FUNCTIONS:
        schema = _inherited_function
    elif key == "__proto__":
        schema = object()
    else:
        schema = None
    if schema is None:
        raise _js.JsRangeError(f"Unknown calculation schema: {_bounded_text(key)}.")
    if schema is validation_projection_schema:
        return validate_validation_projection(value)
    return validate_against_schema(schema, value)
