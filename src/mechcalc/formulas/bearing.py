"""Rolling bearing and LM guide load, life and safety checks."""

from __future__ import annotations

import copy
import math
from typing import Any

from .. import numeric as num
from ..values import (
    object_value,
    text_value,
    validation_list_value,
    validation_result,
)
from ..verification_motion import source_ids as _motion_sources
from .confirmed_scalar import is_explicitly_confirmed
from .helpers import number, positive, q, qv, register_formula, text

MOMENT_FACTOR_INPUT_ERROR = "Linear guide moment equivalent factors must be finite numbers."

BEARING_SOURCE_IDS = ["SRC-STD-01", "SRC-BEARING-04"]
ISO_281_BASIC_LIFE_SOURCE_IDS = [*BEARING_SOURCE_IDS, "SRC-SKF-ISO281-01"]
ISO_76_STATIC_SAFETY_SOURCE_IDS = ["SRC-STD-01", "SRC-SKF-ISO76-01"]
ISO_281_LIFE_EXPONENTS = [3, 10 / 3]
GUIDE_SOURCE_IDS = ["SRC-LMG-01", "SRC-LMG-02", "SRC-LMG-03", "SRC-STD-02"]
CONTRACT_SCHEMA_VERSION = "fa.calc.graph-port-contract.v1"


def literal(value: Any) -> dict[str, Any]:
    return {"kind": "literal", "value": value}


def quantity_literal(kind: str, unit: str, value: Any) -> dict[str, Any]:
    return literal(
        {
            "type": "quantity",
            "kind": kind,
            "unit": unit,
            "pressureReference": None,
            "value": value,
        }
    )


def _opt(options: dict[str, Any], key: str, fallback: Any) -> Any:
    value = options.get(key)
    return fallback if value is None else value


def descriptor(type_: str, options: dict[str, Any] | None = None) -> dict[str, Any]:
    options = options or {}
    return {
        "type": type_,
        "kind": _opt(options, "kind", None),
        "unit": _opt(options, "unit", None),
        "pressureReference": _opt(options, "pressureReference", None),
        "required": _opt(options, "required", True),
        "nullable": False,
        "when": _opt(options, "when", None),
        "default": _opt(options, "default", None),
        "allowedValues": _opt(options, "allowedValues", None),
        "numericDomain": _opt(options, "numericDomain", "finite"),
        "shape": _opt(options, "shape", None),
        "items": _opt(options, "items", None),
    }


def quantity_descriptor(
    kind: str, unit: str, options: dict[str, Any] | None = None
) -> dict[str, Any]:
    return descriptor("quantity", {**(options or {}), "kind": kind, "unit": unit})


def number_descriptor(options: dict[str, Any] | None = None) -> dict[str, Any]:
    return descriptor("number", options)


def text_descriptor(options: dict[str, Any] | None = None) -> dict[str, Any]:
    return descriptor("text", options)


def boolean_descriptor(options: dict[str, Any] | None = None) -> dict[str, Any]:
    return descriptor("boolean", options)


def object_descriptor(options: dict[str, Any] | None = None) -> dict[str, Any]:
    return descriptor("object", options)


def validation_list_descriptor(items: Any = None) -> dict[str, Any]:
    return descriptor("validationList", {"items": items})


def record_shape(
    properties: dict[str, Any],
    required: list[str],
    min_properties: int | None = None,
    max_properties: int | None = None,
    additional_properties: str = "reject",
) -> dict[str, Any]:
    return {
        "kind": "record",
        "properties": properties,
        "required": required,
        "minProperties": len(required) if min_properties is None else min_properties,
        "maxProperties": len(required) if max_properties is None else max_properties,
        "additionalProperties": additional_properties,
    }


def array_shape(items: Any, min_items: int, max_items: int) -> dict[str, Any]:
    return {"kind": "array", "items": items, "minItems": min_items, "maxItems": max_items}


# Validation records may carry null `required`/`available` values. The graph
# descriptor grammar has no nullable nested fields, so declare each list item
# as a record object rather than an inaccurate stricter field schema.
BEARING_VALIDATION_ITEM = object_descriptor()
BEARING_VALIDATION_LIST = validation_list_descriptor(BEARING_VALIDATION_ITEM)

CONTRACT_COMPLETE = {
    "schemaVersion": CONTRACT_SCHEMA_VERSION,
    "status": "complete",
    "reasonCode": None,
    "inputGroups": [],
}
CONTRACT_REQUIRES_REVIEW = {
    "schemaVersion": CONTRACT_SCHEMA_VERSION,
    "status": "incomplete",
    "reasonCode": "requires-review",
    "inputGroups": [],
}

ISO_RELIABILITY_FACTORS = [
    {"reliabilityPercent": 90, "factor": 1},
    {"reliabilityPercent": 95, "factor": 0.64},
    {"reliabilityPercent": 96, "factor": 0.55},
    {"reliabilityPercent": 97, "factor": 0.47},
    {"reliabilityPercent": 98, "factor": 0.37},
    {"reliabilityPercent": 99, "factor": 0.25},
    {"reliabilityPercent": 99.2, "factor": 0.22},
    {"reliabilityPercent": 99.4, "factor": 0.19},
    {"reliabilityPercent": 99.6, "factor": 0.16},
    {"reliabilityPercent": 99.8, "factor": 0.12},
    {"reliabilityPercent": 99.9, "factor": 0.093},
    {"reliabilityPercent": 99.92, "factor": 0.087},
    {"reliabilityPercent": 99.94, "factor": 0.08},
    {"reliabilityPercent": 99.95, "factor": 0.077},
]
ISO_RELIABILITY_VALUES = [item["reliabilityPercent"] for item in ISO_RELIABILITY_FACTORS]
ISO_RELIABILITY_TABLE_ITEM = object_descriptor(
    {
        "shape": record_shape(
            {
                "reliabilityPercent": number_descriptor(),
                "factor": number_descriptor(),
            },
            ["reliabilityPercent", "factor"],
        ),
    }
)
ISO_RELIABILITY_TABLE_SHAPE = array_shape(ISO_RELIABILITY_TABLE_ITEM, 14, 14)
FOUR_BLOCK_LOADS_SHAPE = record_shape(
    {
        "leftFrontN": number_descriptor(),
        "rightFrontN": number_descriptor(),
        "leftRearN": number_descriptor(),
        "rightRearN": number_descriptor(),
        "equilibriumErrorN": number_descriptor(),
    },
    ["leftFrontN", "rightFrontN", "leftRearN", "rightRearN", "equilibriumErrorN"],
)

_n = num.number_text

CANDIDATE_TOLERANCE = 1e-9


def _candidate_verdict(ratio: float) -> dict[str, Any]:
    """'sufficient' when the candidate has at least what is required (ratio ≥ 1)."""
    return text_value("sufficient" if ratio >= 1 - CANDIDATE_TOLERANCE else "insufficient")


def _reliability_factor_for(reliability_percent: float) -> float:
    entry = next(
        (
            item
            for item in ISO_RELIABILITY_FACTORS
            if item["reliabilityPercent"] == reliability_percent
        ),
        None,
    )
    if entry is None:
        supported = ", ".join(_n(item["reliabilityPercent"]) for item in ISO_RELIABILITY_FACTORS)
        raise num.InputRangeError(
            f"reliabilityPercent must be one of the NSK/ISO table values: {supported}"
        )
    return entry["factor"]


def _life_validation(options: dict[str, Any]) -> dict[str, Any]:
    available_seconds = options["availableSeconds"]
    required_seconds = options["requiredSeconds"]
    margin = math.inf if required_seconds == 0 else num.div(available_seconds, required_seconds)
    return validation_result(
        {
            "id": options["id"],
            "title": options["title"],
            "status": "pass" if margin >= 1.1 else "warning" if margin >= 1 else "fail",
            "margin": margin,
            "message": "요구 수명을 만족합니다." if margin >= 1 else "요구 수명보다 짧습니다.",
            "sourceIds": list(options["sourceIds"]),
        }
    )


def _bearing_basic_life_validations(options: dict[str, Any]) -> list[dict[str, Any]]:
    available_seconds = options["availableSeconds"]
    required_seconds = options["requiredSeconds"]
    source_ids = options["sourceIds"]
    margin = math.inf if required_seconds == 0 else num.div(available_seconds, required_seconds)
    return [
        validation_result(
            {
                "id": "bearing-basic-life",
                "title": "요구 기본 정격 수명",
                "status": "pass" if margin >= 1 else "fail",
                "margin": margin,
                "message": (
                    "계산 기본 정격 수명이 요구 수명 이상입니다."
                    if margin >= 1
                    else "계산 기본 정격 수명이 요구 수명보다 짧습니다."
                ),
                "sourceIds": list(source_ids),
            }
        ),
        validation_result(
            {
                "id": "bearing-basic-life-10-percent-policy",
                "title": "패키지 10% 여유 정책",
                "status": "pass" if margin >= 1.1 else "warning",
                "margin": margin,
                "message": (
                    "요구 수명보다 10% 이상 여유가 있습니다 (패키지 정책)."
                    if margin >= 1.1
                    else "요구 수명은 만족하거나 미달 여부와 별개로, 패키지의 10% 여유 기준은 충족하지 않습니다."
                ),
                "sourceIds": list(source_ids),
            }
        ),
    ]


def _guide_life_constants(guide_type: str) -> dict[str, float]:
    if guide_type == "ball":
        return {"exponent": 3, "referenceDistance": 50_000}
    if guide_type == "roller":
        return {"exponent": 10 / 3, "referenceDistance": 100_000}
    raise num.InputRangeError(f"guideType must be ball or roller: {guide_type}")


def _invalid_moment_factor() -> num.InputTypeError:
    return num.InputTypeError(MOMENT_FACTOR_INPUT_ERROR)


def _read_tagged_finite_factor(value: Any) -> float:
    # Only an object with `type: "number"` and a finite number `value` is accepted.
    if not isinstance(value, dict):
        raise _invalid_moment_factor()
    if "type" not in value or "value" not in value:
        raise _invalid_moment_factor()
    type_ = value["type"]
    number_ = value["value"]
    if not isinstance(type_, str) or type_ != "number" or not num.is_finite(number_):
        raise _invalid_moment_factor()
    return number_


def _optional_finite_factor(inputs: dict[str, Any], name: str) -> float:
    if name not in inputs:
        return 0
    value = inputs[name]
    if value is None:
        return 0
    if num.is_number(value):
        if num.is_finite(value):
            return value
        raise _invalid_moment_factor()
    if not isinstance(value, (dict, list)) and not callable(value):
        raise _invalid_moment_factor()
    return _read_tagged_finite_factor(value)


# Single-row deep-groove ball bearings, Fa/Fr > e: X = 0.56 and Y from the table; Fa/Fr ≤ e:
# X = 1, Y = 0. Rows are (relative axial load, e, Y). Keyed on Fa/C0 (Dodge Table 1, as in
# Shigley Table 11-1) or, when the bearing's factor f0 is given, on f0·Fa/C0r (ISO 281 form, NTN
# p. B-27, Koyo p. B7). Linear interpolation between rows; below the first row the first row.
DEEP_GROOVE_FA_C0 = [
    (0.014, 0.19, 2.30),
    (0.021, 0.21, 2.15),
    (0.028, 0.22, 1.99),
    (0.042, 0.24, 1.85),
    (0.056, 0.26, 1.71),
    (0.070, 0.27, 1.63),
    (0.084, 0.28, 1.55),
    (0.110, 0.30, 1.45),
    (0.170, 0.34, 1.31),
    (0.280, 0.38, 1.15),
    (0.420, 0.42, 1.04),
    (0.560, 0.44, 1.00),
]
DEEP_GROOVE_F0_FA_C0 = [
    (0.172, 0.19, 2.30),
    (0.345, 0.22, 1.99),
    (0.689, 0.26, 1.71),
    (1.03, 0.28, 1.55),
    (1.38, 0.30, 1.45),
    (2.07, 0.34, 1.31),
    (3.45, 0.38, 1.15),
    (5.17, 0.42, 1.04),
    (6.89, 0.44, 1.00),
]
DEEP_GROOVE_X = 0.56


def _deep_groove_factors(relative: float, table: list[tuple[float, float, float]]):
    """(e, Y for Fa/Fr > e) at a relative axial load, interpolated linearly in ``table``."""
    if relative <= table[0][0]:
        return table[0][1], table[0][2]
    for (x0, e0, y0), (x1, e1, y1) in zip(table, table[1:], strict=False):
        if relative <= x1:
            share = (relative - x0) / (x1 - x0)
            return e0 + share * (e1 - e0), y0 + share * (y1 - y0)
    raise num.InputRangeError(
        f"The relative axial load {relative:.4g} is above the last row of the deep-groove "
        f"ball bearing table ({table[-1][0]:g}); the axial load is too large for this bearing."
    )


def _equivalent_load_from_table(inputs: dict[str, Any]) -> dict[str, Any]:
    radial = abs(qv(inputs, "radialLoad", "force"))
    axial = abs(qv(inputs, "axialLoad", "force"))
    static = positive(qv(inputs, "staticLoadRating", "force"), "staticLoadRating")
    has_f0 = inputs.get("staticFactorF0") is not None
    if has_f0:
        f0 = positive(number(inputs, "staticFactorF0"), "staticFactorF0")
        relative = f0 * axial / static
        table, key = DEEP_GROOVE_F0_FA_C0, "f0·Fa/C0"
    else:
        relative = axial / static
        table, key = DEEP_GROOVE_FA_C0, "Fa/C0"
    e, y_table = _deep_groove_factors(relative, table)
    ratio = math.inf if radial == 0 else axial / radial
    if axial == 0 or ratio <= e:
        x, y = 1.0, 0.0
    else:
        x, y = DEEP_GROOVE_X, y_table
    load = x * radial + y * axial
    side = "≤" if (x, y) == (1.0, 0.0) else ">"
    return {
        "outputs": {
            "equivalentLoad": q("force", load, "N"),
            "relativeAxialLoad": q("ratio", relative, "1"),
            "eFactor": q("ratio", e, "1"),
            "radialFactorX": q("ratio", x, "1"),
            "axialFactorY": q("ratio", y, "1"),
        },
        "calculation": {
            "numericExpression": (
                f"{key} = {relative:.4g} → e = {e:.4g}; Fa/Fr = {ratio:.4g} {side} e → "
                f"X = {x:g}, Y = {y:.4g}; P = {x:g}×{radial:.6g} N + {y:.4g}×{axial:.6g} N"
                f" = {load:.6g} N"
            ),
            "steps": [
                {"label": "relative axial load", "expression": key, "value": relative, "unit": "1"},
                {
                    "label": "e",
                    "expression": "linear interpolation in the deep-groove table",
                    "value": e,
                    "unit": "1",
                },
                {
                    "label": "X, Y",
                    "expression": f"Fa/Fr {side} e",
                    "value": y,
                    "unit": "1",
                },
                {
                    "label": "equivalent load",
                    "expression": "P = X·Fr + Y·Fa",
                    "value": load,
                    "unit": "N",
                },
            ],
        },
    }


def _calculate_equivalent_dynamic_load(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    manual = inputs.get("radialFactor") is not None or inputs.get("axialFactor") is not None
    if manual and inputs.get("staticLoadRating") is not None:
        raise num.InputRangeError(
            "Give either radialFactor and axialFactor, or staticLoadRating for the "
            "deep-groove ball bearing table, not both."
        )
    if not manual:
        if inputs.get("staticLoadRating") is None:
            raise num.InputRangeError(
                "Give radialFactor and axialFactor from the bearing table, or staticLoadRating "
                "C0 to take e, X and Y from the single-row deep-groove ball bearing table."
            )
        return _equivalent_load_from_table(inputs)
    if inputs.get("staticFactorF0") is not None:
        raise num.InputRangeError("staticFactorF0 is used only with staticLoadRating.")
    radial_factor = positive(number(inputs, "radialFactor"), "radialFactor", True)
    axial_factor = positive(number(inputs, "axialFactor"), "axialFactor", True)
    load = radial_factor * abs(qv(inputs, "radialLoad", "force")) + axial_factor * abs(
        qv(inputs, "axialLoad", "force")
    )
    return {"outputs": {"equivalentLoad": q("force", load, "N")}}


register_formula(
    {
        "id": "bearing.equivalent-dynamic-load.v1",
        "title": "베어링 등가 동하중",
        "titleEn": "Bearing equivalent dynamic load",
        "domain": "베어링",
        "summary": "Equivalent dynamic load P = X·Fr + Y·Fa of a rolling bearing, with X and Y entered from the maker's table, or, for a single-row deep-groove ball bearing, e, X and Y interpolated from the standard table using the static load rating C0.",
        "latex": r"P = XF_r + YF_a,\quad \frac{F_a}{F_r}\le e:\ X=1,\ Y=0,\quad \frac{F_a}{F_r}>e:\ X=0.56,\ Y=Y\!\left(\frac{F_a}{C_0}\right)",
        "sourceIds": list(
            dict.fromkeys(
                [
                    "SRC-BEARING-01",
                    "SRC-STD-01",
                    *_motion_sources("bearing.equivalent-dynamic-load.v1"),
                ]
            )
        ),
        "assumptions": [
            "Enter the X and Y factors from the table matching the bearing type and load ratio.",
            "Or, for a single-row deep-groove ball bearing, leave radialFactor and axialFactor out and give staticLoadRating C0: e and Y are interpolated linearly in the Fa/C0 table (0.014 to 0.56; below 0.014 the first row is used), with X = 1, Y = 0 when Fa/Fr ≤ e and X = 0.56 otherwise.",
            "When the catalogue lists the factor f0 for the bearing, give it as staticFactorF0 to use the ISO 281 table keyed on f0·Fa/C0r (0.172 to 6.89) instead. Both tables are for normal internal clearance; a relative axial load above the last row is refused.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "radialLoad": quantity_descriptor("force", "N"),
            "axialLoad": quantity_descriptor("force", "N"),
            "radialFactor": number_descriptor({"required": False}),
            "axialFactor": number_descriptor({"required": False}),
            "staticLoadRating": quantity_descriptor("force", "N", {"required": False}),
            "staticFactorF0": number_descriptor({"required": False}),
        },
        "outputs": {
            "equivalentLoad": quantity_descriptor("force", "N"),
            "relativeAxialLoad": quantity_descriptor("ratio", "1", {"required": False}),
            "eFactor": quantity_descriptor("ratio", "1", {"required": False}),
            "radialFactorX": quantity_descriptor("ratio", "1", {"required": False}),
            "axialFactorY": quantity_descriptor("ratio", "1", {"required": False}),
        },
        "calculate": _calculate_equivalent_dynamic_load,
    }
)


def _calculate_reliability_factor(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    reliability_percent = number(inputs, "reliabilityPercent")
    reliability_factor = _reliability_factor_for(reliability_percent)
    return {
        "outputs": {
            "reliabilityFactor": q("ratio", reliability_factor, "1"),
            "reliabilityTable": object_value(copy.deepcopy(ISO_RELIABILITY_FACTORS)),
        },
    }


register_formula(
    {
        "id": "bearing.reliability-factor.v1",
        "title": "ISO 281 신뢰도 계수",
        "titleEn": "ISO 281 reliability factor",
        "domain": "베어링",
        "latex": r"a_1=f(R)",
        "sourceIds": BEARING_SOURCE_IDS,
        "assumptions": ["Reliabilities not in the table are not interpolated."],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "reliabilityPercent": number_descriptor({"allowedValues": ISO_RELIABILITY_VALUES}),
        },
        "outputs": {
            "reliabilityFactor": quantity_descriptor("ratio", "1"),
            "reliabilityTable": object_descriptor({"shape": ISO_RELIABILITY_TABLE_SHAPE}),
        },
        "calculate": _calculate_reliability_factor,
    }
)


def _calculate_basic_rating_life(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    rating = positive(qv(inputs, "dynamicLoadRating", "force"), "dynamicLoadRating")
    load = positive(qv(inputs, "equivalentLoad", "force"), "equivalentLoad")
    load_factor = (
        positive(qv(inputs, "loadFactor", "ratio"), "loadFactor")
        if num.truthy(inputs.get("loadFactor"))
        else 1
    )
    applied_load = load_factor * load
    if not num.is_finite(applied_load):
        raise num.InputRangeError("bearing basic-life applied load overflowed.")
    exponent = positive(number(inputs, "lifeExponent"), "lifeExponent")
    if exponent not in ISO_281_LIFE_EXPONENTS:
        raise num.InputRangeError(
            "lifeExponent must be 3 (ISO 281 ball bearing) or 10/3 (roller bearing)."
        )
    life_revolutions = num.pow(num.div(rating, applied_load), exponent) * 1e6
    if not num.is_finite(life_revolutions) or life_revolutions <= 0:
        raise num.InputRangeError("bearing basic-life revolution result overflowed or underflowed.")
    outputs: dict[str, Any] = {
        "lifeRevolutions": q("count", life_revolutions, "1"),
        "appliedLoad": q("force", applied_load, "N"),
    }
    validations: list[dict[str, Any]] = []
    if inputs.get("angularSpeed") is not None:
        speed = abs(qv(inputs, "angularSpeed", "angularSpeed"))
        revolutions_per_second = speed / (2 * math.pi)
        life_seconds = math.inf if speed == 0 else num.div(life_revolutions, revolutions_per_second)
        if speed > 0 and (
            not num.is_finite(revolutions_per_second)
            or revolutions_per_second == 0
            or not num.is_finite(life_seconds)
        ):
            raise num.InputRangeError("bearing basic-life time result overflowed.")
        outputs["lifeHours"] = q("time", life_seconds, "h")
        if inputs.get("requiredLife") is not None:
            required_life = positive(qv(inputs, "requiredLife", "time"), "requiredLife", True)
            validations = _bearing_basic_life_validations(
                {
                    "availableSeconds": life_seconds,
                    "requiredSeconds": required_life,
                    "sourceIds": ISO_281_BASIC_LIFE_SOURCE_IDS,
                }
            )
    elif inputs.get("requiredLife") is not None:
        raise num.InputRangeError("requiredLife needs angularSpeed to be checked.")
    outputs["validation"] = validation_list_value(validations)
    return {
        "outputs": outputs,
        "validations": validations,
        "calculation": {
            "numericExpression": (
                f"L10 = ({_n(rating)}/({_n(load_factor)}×{_n(load)}))^{_n(exponent)}×10^6"
                f" = {_n(life_revolutions)} rev"
            ),
            "steps": [
                {
                    "label": "applied load",
                    "expression": "f_w P",
                    "value": applied_load,
                    "unit": "N",
                },
                {
                    "label": "basic rating life",
                    "expression": "(C / (f_w P))^p × 1e6",
                    "value": life_revolutions,
                    "unit": "rev",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "bearing.basic-rating-life.v2",
        "title": "회전 베어링 기본 정격 수명",
        "titleEn": "Rolling bearing basic rating life",
        "domain": "베어링",
        "keywords": [
            "구름 베어링",
            "볼 베어링",
            "롤러 베어링",
            "베어링 수명",
            "정격 수명",
            "L10",
            "rolling bearing",
            "ball bearing",
            "bearing life",
            "rating life",
        ],
        "latex": r"L_{10}=\left(\frac{C}{f_wP}\right)^p10^6,\quad L_{10h}=\frac{L_{10}}{60n}",
        "sourceIds": ISO_281_BASIC_LIFE_SOURCE_IDS,
        "assumptions": [
            "The ISO 281 basic rating life with loadFactor=1 is L10=(C/P)^p×10⁶, the basic life at 90% reliability.",
            "The optional loadFactor is not a factor defined in the ISO 281 equation. Use values other than 1 only as an application load correction with separate justification, and do not present the result as a pure ISO 281 L10.",  # noqa: E501
            "lifeExponent allows only p=3 for ball bearings or p=10/3 for roller bearings.",
            "The equivalent load P must be calculated according to the product data for the selected bearing; this equation does not infer radial/axial load combinations or product factors.",  # noqa: E501
            "Rotational speed is assumed constant, and load magnitude and direction are assumed constant over the life calculation interval. Variable load spectra, modified life, and lubrication, contamination and alignment corrections are not included.",  # noqa: E501
            "angularSpeed and requiredLife are optional: without angularSpeed only the life in revolutions is given, and without requiredLife no required-life check is made.",  # noqa: E501
            "In required-life verification, 1.0 or above means the required life is met and below 1.0 means it is not; 1.0 up to but not including 1.1 is shown as a warning, and 1.1 or above as a pass. The 1.1 margin criterion is a package policy, not an ISO 281 requirement.",  # noqa: E501
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "dynamicLoadRating": quantity_descriptor("force", "N"),
            "equivalentLoad": quantity_descriptor("force", "N"),
            "lifeExponent": number_descriptor({"allowedValues": ISO_281_LIFE_EXPONENTS}),
            "angularSpeed": quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
            "requiredLife": quantity_descriptor("time", "s", {"required": False}),
            "loadFactor": quantity_descriptor(
                "ratio", "1", {"required": False, "default": quantity_literal("ratio", "1", 1)}
            ),  # noqa: E501
        },
        "outputs": {
            "lifeRevolutions": quantity_descriptor("count", "1"),
            "lifeHours": quantity_descriptor(
                "time", "s", {"required": False, "numericDomain": "finiteOrInfinity"}
            ),
            "appliedLoad": quantity_descriptor("force", "N"),
            "validation": BEARING_VALIDATION_LIST,
        },
        "calculate": _calculate_basic_rating_life,
    }
)


def _calculate_iso281_modified_life(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    basic_life_revolutions = positive(
        qv(inputs, "basicLifeRevolutions", "count"), "basicLifeRevolutions"
    )
    rating = positive(qv(inputs, "dynamicLoadRating", "force"), "dynamicLoadRating")
    static_rating = positive(qv(inputs, "staticLoadRating", "force"), "staticLoadRating")
    load = positive(qv(inputs, "equivalentLoad", "force"), "equivalentLoad")
    speed = abs(qv(inputs, "angularSpeed", "angularSpeed"))
    limiting_speed = positive(qv(inputs, "limitingSpeed", "angularSpeed"), "limitingSpeed")
    reliability_factor = positive(qv(inputs, "reliabilityFactor", "ratio"), "reliabilityFactor")
    iso_factor = positive(
        qv(inputs, "isoLifeModificationFactor", "ratio"), "isoLifeModificationFactor"
    )
    viscosity_ratio = positive(qv(inputs, "viscosityRatio", "ratio"), "viscosityRatio", True)
    minimum_load_verified = is_explicitly_confirmed(inputs.get("minimumLoadRequirementVerified"))
    application_conditions_verified = is_explicitly_confirmed(
        inputs.get("applicationConditionsVerified")
    )
    required_life = (
        positive(qv(inputs, "requiredLife", "time"), "requiredLife", True)
        if inputs.get("requiredLife") is not None
        else None
    )

    applicability = [
        validation_result(
            {
                "id": "bearing-modified-static-load-domain",
                "title": "수정수명 정적하중 적용 범위",
                "status": "pass" if load <= static_rating else "fail",
                "margin": static_rating / load,
                "message": (
                    "P ≤ C₀ 조건을 만족합니다."
                    if load <= static_rating
                    else "P가 C₀를 초과하여 수정수명을 적용할 수 없습니다."
                ),
                "sourceIds": list(BEARING_SOURCE_IDS),
            }
        ),
        validation_result(
            {
                "id": "bearing-modified-dynamic-load-domain",
                "title": "수정수명 동하중 적용 범위",
                "status": "pass" if load <= 0.5 * rating else "fail",
                "margin": (0.5 * rating) / load,
                "message": (
                    "P ≤ 0.5C 조건을 만족합니다."
                    if load <= 0.5 * rating
                    else "P가 0.5C를 초과하여 NSK 수정수명 계산 범위를 벗어납니다."
                ),
                "sourceIds": list(BEARING_SOURCE_IDS),
            }
        ),
        validation_result(
            {
                "id": "bearing-modified-speed-domain",
                "title": "수정수명 한계 회전수",
                "status": "pass" if speed <= limiting_speed else "fail",
                "margin": math.inf if speed == 0 else num.div(limiting_speed, speed),
                "message": "한계 회전수 이하입니다."
                if speed <= limiting_speed
                else "한계 회전수를 초과했습니다.",
                "sourceIds": list(BEARING_SOURCE_IDS),
            }
        ),
        validation_result(
            {
                "id": "bearing-modified-viscosity-domain",
                "title": "수정수명 점도비 적용 범위",
                "status": "pass" if viscosity_ratio > 0.1 else "fail",
                "margin": viscosity_ratio / 0.1,
                "message": (
                    "κ > 0.1 조건을 만족합니다."
                    if viscosity_ratio > 0.1
                    else "κ ≤ 0.1에서는 수정수명을 적용할 수 없습니다."
                ),
                "sourceIds": list(BEARING_SOURCE_IDS),
            }
        ),
        validation_result(
            {
                "id": "bearing-modified-minimum-load",
                "title": "최소 하중 확인",
                "status": "pass" if minimum_load_verified else "fail",
                "message": (
                    "제공 기준 최소 하중 조건을 확인했습니다."
                    if minimum_load_verified
                    else "제공 기준 최소 하중 조건 확인이 필요합니다."
                ),
                "sourceIds": list(BEARING_SOURCE_IDS),
            }
        ),
        validation_result(
            {
                "id": "bearing-modified-application-conditions",
                "title": "수정수명 적용 환경 확인",
                "status": "pass" if application_conditions_verified else "fail",
                "message": (
                    "물·마모·부식·전식·정렬오차·경질 이물 조건을 확인했습니다."
                    if application_conditions_verified
                    else "제공 기준가 제외한 환경과 설치 조건의 확인이 필요합니다."
                ),
                "sourceIds": list(BEARING_SOURCE_IDS),
            }
        ),
    ]

    is_applicable = all(item["status"] == "pass" for item in applicability)
    if not is_applicable:
        return {
            "outputs": {"validation": validation_list_value(applicability)},
            "validations": applicability,
            "status": "fail",
            "messages": ["수정수명 적용 조건을 만족하지 않아 Lnm 값을 출력하지 않습니다."],
        }

    modified_life_revolutions = reliability_factor * iso_factor * basic_life_revolutions
    modified_life_seconds = (
        num.div(modified_life_revolutions, speed / (2 * math.pi)) if speed > 0 else math.inf
    )
    validations = list(applicability)
    if required_life is not None:
        validations.append(
            _life_validation(
                {
                    "id": "bearing-modified-life",
                    "title": "베어링 수정 정격 수명",
                    "availableSeconds": modified_life_seconds,
                    "requiredSeconds": required_life,
                    "sourceIds": BEARING_SOURCE_IDS,
                }
            )
        )
    return {
        "outputs": {
            "modifiedLifeRevolutions": q("count", modified_life_revolutions, "1"),
            "modifiedLifeHours": q("time", modified_life_seconds, "h"),
            "validation": validation_list_value(validations),
        },
        "validations": validations,
    }


register_formula(
    {
        "id": "bearing.iso281-modified-life.v1",
        "title": "ISO 281 수정 정격 수명",
        "titleEn": "ISO 281 modified rating life",
        "domain": "베어링",
        "latex": r"L_{\mathrm{nm}}=a_1a_{\mathrm{ISO}}L_{10}",
        "sourceIds": BEARING_SOURCE_IDS,
        "assumptions": [
            "aISO is taken from the supplied reference calculation or the ISO 281 procedure.",
            "The user checks the minimum load and operating environment against the supplier's reference conditions.",
            "reliabilityFactor a1 defaults to 1 (90 % reliability, the L10 basis; bearing.reliability-factor.v1 gives other levels) and isoLifeModificationFactor aISO defaults to 1 (lubrication and contamination not evaluated), so without them Lnm equals the basic rating life. aISO can be well below 1 with thin oil films or contamination; give it when it has been evaluated.",
        ],
        "contract": {**CONTRACT_REQUIRES_REVIEW},
        "inputs": {
            "basicLifeRevolutions": quantity_descriptor("count", "1"),
            "dynamicLoadRating": quantity_descriptor("force", "N"),
            "staticLoadRating": quantity_descriptor("force", "N"),
            "equivalentLoad": quantity_descriptor("force", "N"),
            "angularSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "limitingSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "reliabilityFactor": quantity_descriptor(
                "ratio", "1", {"required": False, "default": literal(1)}
            ),
            "isoLifeModificationFactor": quantity_descriptor(
                "ratio", "1", {"required": False, "default": literal(1)}
            ),
            "viscosityRatio": quantity_descriptor("ratio", "1"),
            "minimumLoadRequirementVerified": boolean_descriptor(),
            "applicationConditionsVerified": boolean_descriptor(),
            "requiredLife": quantity_descriptor("time", "s", {"required": False}),
        },
        "outputs": {
            "modifiedLifeRevolutions": quantity_descriptor("count", "1", {"required": False}),
            "modifiedLifeHours": quantity_descriptor(
                "time", "s", {"required": False, "numericDomain": "finiteOrInfinity"}
            ),  # noqa: E501
            "validation": validation_list_descriptor(),
        },
        "calculate": _calculate_iso281_modified_life,
    }
)


def _calculate_required_dynamic_load_rating(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    load = positive(qv(inputs, "equivalentLoad", "force"), "equivalentLoad")
    exponent = positive(number(inputs, "lifeExponent"), "lifeExponent")
    if exponent not in ISO_281_LIFE_EXPONENTS:
        raise num.InputRangeError(
            "lifeExponent must be 3 (ISO 281 ball bearing) or 10/3 (roller bearing)."
        )
    speed = positive(abs(qv(inputs, "angularSpeed", "angularSpeed")), "angularSpeed")
    required_life = positive(qv(inputs, "requiredLife", "time"), "requiredLife")
    reliability_factor = positive(qv(inputs, "reliabilityFactor", "ratio"), "reliabilityFactor")
    iso_factor = positive(
        qv(inputs, "isoLifeModificationFactor", "ratio"), "isoLifeModificationFactor"
    )
    required_revolutions = required_life * speed / (2 * math.pi)
    required_rating = load * num.pow(
        num.div(required_revolutions, 1e6 * reliability_factor * iso_factor), 1 / exponent
    )
    outputs: dict[str, Any] = {
        "requiredDynamicLoadRating": q("force", required_rating, "N"),
        "requiredRevolutions": q("count", required_revolutions, "1"),
    }
    if inputs.get("candidateDynamicLoadRating") is not None:
        # 'Is this bearing enough?': the life of the chosen C under the same load, factors and
        # exponent, L = a1·aISO·(C/P)^p·10⁶, and C_candidate/C_required.
        candidate = positive(
            qv(inputs, "candidateDynamicLoadRating", "force"), "candidateDynamicLoadRating"
        )
        revolutions = reliability_factor * iso_factor * num.pow(candidate / load, exponent) * 1e6
        if not num.is_finite(revolutions):
            raise num.InputRangeError("The candidate life overflowed; check the candidate C.")
        ratio = candidate / required_rating
        outputs["candidateLifeRevolutions"] = q("count", revolutions, "1")
        outputs["candidateLifeHours"] = q("time", revolutions / (speed / (2 * math.pi)), "h")
        outputs["candidateRatingRatio"] = q("ratio", ratio, "1")
        outputs["candidateVerdict"] = _candidate_verdict(ratio)
    return {"outputs": outputs}


register_formula(
    {
        "id": "bearing.required-dynamic-load-rating.v1",
        "title": "요구 수명 기준 필요 동정격 하중",
        "titleEn": "Required basic dynamic load rating for target life",
        "domain": "베어링",
        "latex": r"C_{\mathrm{req}}=P\left(\frac{N_{\mathrm{req}}}{10^6a_1a_{\mathrm{ISO}}}\right)^{1/p}",
        "sourceIds": ISO_281_BASIC_LIFE_SOURCE_IDS,
        "assumptions": [
            "The output is the mathematical lower bound of C from the ISO 281 basic rating life equation. In ISO 281 back-calculation, lifeExponent is 3 for balls or 10/3 for rollers.",
            "The output is not a catalogue product selection or an approval of fitness for use. C₀, limiting speed, minimum load and operating environment are checked separately for each candidate.",
            "reliabilityFactor a1 defaults to 1 (90 % reliability) and isoLifeModificationFactor aISO defaults to 1 (lubrication and contamination not evaluated), which gives the C needed for the basic rating life L10.",
            "To check a bearing already in mind, give candidateDynamicLoadRating: its life under the same load, factors and exponent, L = a1·aISO·(C/P)^p·10⁶ in revolutions and hours, the ratio C_candidate/C_required and candidateVerdict 'sufficient' when that ratio is at least 1, otherwise 'insufficient', are reported beside the required C.",
        ],  # noqa: E501
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "equivalentLoad": quantity_descriptor("force", "N"),
            "lifeExponent": number_descriptor({"allowedValues": ISO_281_LIFE_EXPONENTS}),
            "angularSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "requiredLife": quantity_descriptor("time", "s"),
            "reliabilityFactor": quantity_descriptor(
                "ratio", "1", {"required": False, "default": literal(1)}
            ),
            "isoLifeModificationFactor": quantity_descriptor(
                "ratio", "1", {"required": False, "default": literal(1)}
            ),
            "candidateDynamicLoadRating": quantity_descriptor("force", "N", {"required": False}),
        },
        "outputs": {
            "requiredDynamicLoadRating": quantity_descriptor("force", "N"),
            "requiredRevolutions": quantity_descriptor("count", "1"),
            "candidateLifeRevolutions": quantity_descriptor("count", "1", {"required": False}),
            "candidateLifeHours": quantity_descriptor("time", "s", {"required": False}),
            "candidateRatingRatio": quantity_descriptor("ratio", "1", {"required": False}),
            "candidateVerdict": text_descriptor({"required": False}),
        },
        "calculate": _calculate_required_dynamic_load_rating,
    }
)


def _calculate_static_safety(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    safety = positive(qv(inputs, "staticLoadRating", "force"), "staticLoadRating") / positive(
        qv(inputs, "equivalentStaticLoad", "force"), "equivalentStaticLoad"
    )
    if not num.is_finite(safety):
        raise num.InputRangeError("bearing static-safety ratio overflowed.")
    required = positive(qv(inputs, "requiredSafetyFactor", "ratio"), "requiredSafetyFactor")
    margin = safety / required
    if not num.is_finite(margin):
        raise num.InputRangeError("bearing static-safety margin overflowed.")
    validations = [
        validation_result(
            {
                "id": "bearing-static-safety",
                "title": "요구 정적 안전율",
                "status": "pass" if margin >= 1 else "fail",
                "margin": margin,
                "message": (
                    "계산 정적 안전율이 요청한 설계 목표 이상입니다."
                    if margin >= 1
                    else "계산 정적 안전율이 요청한 설계 목표보다 낮습니다."
                ),
                "sourceIds": list(ISO_76_STATIC_SAFETY_SOURCE_IDS),
            }
        ),
        validation_result(
            {
                "id": "bearing-static-safety-10-percent-policy",
                "title": "패키지 10% 여유 정책",
                "status": "pass" if margin >= 1.1 else "warning",
                "margin": margin,
                "message": (
                    "요구 정적 안전율보다 10% 이상 여유가 있습니다 (패키지 정책)."
                    if margin >= 1.1
                    else "요구 정적 안전율은 별도 결과로 표시했으며, 패키지의 10% 여유 기준은 충족하지 않습니다."
                ),
                "sourceIds": list(ISO_76_STATIC_SAFETY_SOURCE_IDS),
            }
        ),
    ]
    return {
        "outputs": {
            "staticSafetyFactor": q("ratio", safety, "1"),
            "validation": validation_list_value(validations),
        },
        "validations": validations,
    }


register_formula(
    {
        "id": "bearing.static-safety.v1",
        "title": "베어링 정적 안전율",
        "titleEn": "Bearing static safety factor",
        "domain": "베어링",
        "latex": r"s_0 = \frac{C_0}{P_0}",
        "sourceIds": ISO_76_STATIC_SAFETY_SOURCE_IDS,
        "assumptions": [
            "s₀=C₀/P₀. The input C₀ is the catalogue basic static load rating, and P₀ is the equivalent static load converted with the product-specific radial/axial load equation.",  # noqa: E501
            "requiredSafetyFactor is a design target chosen by the caller to suit the application. ISO 76 does not set a single target value for all bearings.",  # noqa: E501
            "The verification status is a package policy: s₀/requiredSafetyFactor<1 is fail, at least 1 but below 1.1 is warning, and 1.1 or above is pass. The 10% margin criterion is not a universal rule of ISO 76.",  # noqa: E501
            "This calculation compares only the static safety factor. Equivalent static load estimation, shock and vibration, contact conditions and contact-ellipse edge stresses in precision bearings must be reviewed separately.",  # noqa: E501
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "staticLoadRating": quantity_descriptor("force", "N"),
            "equivalentStaticLoad": quantity_descriptor("force", "N"),
            "requiredSafetyFactor": quantity_descriptor("ratio", "1"),
        },
        "outputs": {
            "staticSafetyFactor": quantity_descriptor("ratio", "1"),
            "validation": BEARING_VALIDATION_LIST,
        },
        "calculate": _calculate_static_safety,
    }
)


def _calculate_four_block_distribution(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    total_load = positive(qv(inputs, "totalNormalLoad", "force"), "totalNormalLoad", True)
    roll_moment = qv(inputs, "rollMoment", "torque")
    pitch_moment = qv(inputs, "pitchMoment", "torque")
    rail_span = positive(qv(inputs, "railSpan", "length"), "railSpan")
    block_span = positive(qv(inputs, "blockSpan", "length"), "blockSpan")
    base = total_load / 4
    roll_term = num.div(roll_moment, 2 * rail_span)
    pitch_term = num.div(pitch_moment, 2 * block_span)
    loads = {
        "leftFront": base + roll_term + pitch_term,
        "rightFront": base - roll_term + pitch_term,
        "leftRear": base + roll_term - pitch_term,
        "rightRear": base - roll_term - pitch_term,
    }
    values = list(loads.values())
    maximum_load = num.nan_max(*values)
    minimum_load = num.nan_min(*values)
    value_sum = 0
    for value in values:
        value_sum = value_sum + value
    equilibrium_error = abs(value_sum - total_load)
    validation = validation_result(
        {
            "id": "linear-guide-four-block-contact",
            "title": "4블록 접촉 하중",
            "status": "pass" if minimum_load >= 0 else "fail",
            "available": q("force", minimum_load, "N"),
            "margin": None if total_load == 0 else num.div(minimum_load, total_load / 4),
            "message": (
                "강체 대칭 모델에서 모든 블록이 압축 접촉을 유지합니다."
                if minimum_load >= 0
                else "음의 블록 반력이 발생했습니다. 프리로드와 강성 행렬 없이 이 모델을 사용할 수 없습니다."
            ),
            "sourceIds": list(GUIDE_SOURCE_IDS),
        }
    )
    return {
        "outputs": {
            "blockLoads": object_value(
                {
                    "leftFrontN": loads["leftFront"],
                    "rightFrontN": loads["rightFront"],
                    "leftRearN": loads["leftRear"],
                    "rightRearN": loads["rightRear"],
                    "equilibriumErrorN": equilibrium_error,
                }
            ),
            "maximumBlockLoad": q("force", maximum_load, "N"),
            "minimumBlockLoad": q("force", minimum_load, "N"),
            "validation": validation_list_value([validation]),
        },
        "validations": [validation],
    }


register_formula(
    {
        "id": "linear-guide.four-block-normal-load-distribution.v1",
        "title": "4블록 LM 가이드 수직 하중 분배",
        "titleEn": "Normal load distribution on a four-block LM guide",
        "domain": "LM 가이드",
        "latex": r"P_i=\frac{F_z}{4}\pm\frac{M_x}{2B}\pm\frac{M_y}{2L}",
        "sourceIds": GUIDE_SOURCE_IDS,
        "assumptions": [
            "The two rails, and the two blocks on each rail, are arranged symmetrically.",
            "The block and bed are rigid and have the same vertical stiffness.",
            "Yaw moment and horizontal loads are calculated separately.",
        ],
        "contract": {**CONTRACT_REQUIRES_REVIEW},
        "inputs": {
            "totalNormalLoad": quantity_descriptor("force", "N"),
            "rollMoment": quantity_descriptor("torque", "N·m"),
            "pitchMoment": quantity_descriptor("torque", "N·m"),
            "railSpan": quantity_descriptor("length", "m"),
            "blockSpan": quantity_descriptor("length", "m"),
        },
        "outputs": {
            "blockLoads": object_descriptor({"shape": FOUR_BLOCK_LOADS_SHAPE}),
            "maximumBlockLoad": quantity_descriptor("force", "N"),
            "minimumBlockLoad": quantity_descriptor("force", "N"),
            "validation": validation_list_descriptor(),
        },
        "calculate": _calculate_four_block_distribution,
    }
)


def _calculate_guide_equivalent_load(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    primary_factor = positive(number(inputs, "primaryFactor"), "primaryFactor", True)
    transverse_factor = positive(number(inputs, "transverseFactor"), "transverseFactor", True)
    load = primary_factor * abs(qv(inputs, "primaryLoad", "force")) + transverse_factor * abs(
        qv(inputs, "transverseLoad", "force")
    )
    return {"outputs": {"equivalentLoad": q("force", load, "N")}}


register_formula(
    {
        "id": "linear-guide.equivalent-load.v1",
        "title": "LM 가이드 등가 하중",
        "titleEn": "LM guide equivalent load",
        "domain": "LM 가이드",
        "latex": r"P_E = XP_{R(L)} + YP_T",
        "sourceIds": ["SRC-LMG-01", "SRC-STD-02"],
        "assumptions": ["X and Y are the equation factors for the selected guide type."],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "primaryLoad": quantity_descriptor("force", "N"),
            "transverseLoad": quantity_descriptor("force", "N"),
            "primaryFactor": number_descriptor(),
            "transverseFactor": number_descriptor(),
        },
        "outputs": {"equivalentLoad": quantity_descriptor("force", "N")},
        "calculate": _calculate_guide_equivalent_load,
    }
)


def _calculate_moment_equivalent_load(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    direct_load = 0 if inputs.get("directLoad") is None else qv(inputs, "directLoad", "force")

    def contribution(moment_name: str, factor_name: str) -> float:
        moment = 0 if inputs.get(moment_name) is None else qv(inputs, moment_name, "torque")
        factor_per_millimetre = _optional_finite_factor(inputs, factor_name)
        return factor_per_millimetre * 1000 * moment

    moment_load = (
        contribution("momentA", "factorA")
        + contribution("momentB", "factorB")
        + contribution("momentC", "factorC")
    )
    raw_load = direct_load + moment_load
    policy = text(inputs, "negativeLoadPolicy", "keep")
    if policy not in ("keep", "zero"):
        raise num.InputRangeError(f"Unsupported negativeLoadPolicy: {policy}; use keep or zero.")
    equivalent_load = num.nan_max(0, raw_load) if policy == "zero" else raw_load
    return {
        "outputs": {
            "equivalentLoad": q("force", equivalent_load, "N"),
            "momentLoad": q("force", moment_load, "N"),
            "rawEquivalentLoad": q("force", raw_load, "N"),
        },
        "calculation": {
            "numericExpression": (
                f"P = {_n(direct_load)} + {_n(moment_load)} = {_n(raw_load)} N"
                f" -> {_n(equivalent_load)} N ({policy})"
            ),
            "steps": [
                {
                    "label": "moment equivalent load",
                    "expression": "sum(K_i M_i)",
                    "value": moment_load,
                    "unit": "N",
                },
                {
                    "label": "combined load",
                    "expression": "P_direct + sum(K_i M_i)",
                    "value": raw_load,
                    "unit": "N",
                },
                {
                    "label": "applied load",
                    "expression": "max(0, P)" if policy == "zero" else "P",
                    "value": equivalent_load,
                    "unit": "N",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "linear-guide.moment-equivalent-load.v1",
        "title": "LM 가이드 모멘트 등가하중",
        "titleEn": "LM guide moment equivalent load",
        "domain": "LM 가이드",
        "summary": "Converts MA·MB·MC moments to block loads using the moment equivalent factor K and adds them to the direct loads.",
        "latex": r"P = P_{\mathrm{direct}} + K_A M_A + K_B M_B + K_C M_C",
        "sourceIds": ["SRC-LMG-03", "SRC-LMG-01"],
        "assumptions": [
            "K is the catalogue moment equivalent factor for the selected LM guide/actuator model, a pure number in units of 1/mm. The factor for the applicable model must be given explicitly as an input.",  # noqa: E501
            "Moments must be calculated with respect to the same block.",
            "negativeLoadPolicy='zero' is an application convention that treats load components with a negative calculated value as 0 (the block takes no load in that direction). The default 'keep' preserves the sign.",  # noqa: E501
            "When combining several signed load components, apply this formula to each component (including the zero treatment) and then sum.",
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "directLoad": quantity_descriptor(
                "force", "N", {"required": False, "default": quantity_literal("force", "N", 0)}
            ),  # noqa: E501
            "momentA": quantity_descriptor(
                "torque",
                "N·m",
                {"required": False, "default": quantity_literal("torque", "N·m", 0)},
            ),  # noqa: E501
            "momentB": quantity_descriptor(
                "torque",
                "N·m",
                {"required": False, "default": quantity_literal("torque", "N·m", 0)},
            ),  # noqa: E501
            "momentC": quantity_descriptor(
                "torque",
                "N·m",
                {"required": False, "default": quantity_literal("torque", "N·m", 0)},
            ),  # noqa: E501
            "factorA": number_descriptor({"required": False, "default": literal(0)}),
            "factorB": number_descriptor({"required": False, "default": literal(0)}),
            "factorC": number_descriptor({"required": False, "default": literal(0)}),
            "negativeLoadPolicy": text_descriptor(
                {"required": False, "default": literal("keep"), "allowedValues": ["keep", "zero"]}
            ),  # noqa: E501
        },
        "outputs": {
            "equivalentLoad": quantity_descriptor("force", "N"),
            "momentLoad": quantity_descriptor("force", "N"),
            "rawEquivalentLoad": quantity_descriptor("force", "N"),
        },
        "calculate": _calculate_moment_equivalent_load,
    }
)


def _guide_factors_over_one(*factors: float) -> bool:
    return any(factor > 1 for factor in factors)


# THK fH, fT and fC are 1 for the usual case; fW (load factor) is the designer's choice of
# operating severity and stays a required input.
def _guide_correction_factor() -> dict[str, Any]:
    return quantity_descriptor(
        "ratio", "1", {"required": False, "default": quantity_literal("ratio", "1", 1)}
    )


GUIDE_CORRECTION_DEFAULTS = "hardnessFactor fH, temperatureFactor fT and contactFactor fC default to 1: raceways at full hardness (HRC 58 to 64), the guide at or below 100 °C, and a single block not used in close contact with another (2 blocks in close contact 0.81, 3 0.72, 4 0.66, 5 0.61, 6 or more 0.6). Enter the catalogue value when any of these does not hold."  # noqa: E501
GUIDE_LOAD_FACTOR_REQUIRED = "loadFactor fW has no default: choose it from the vibration, impact and speed of the application (THK: 1 to 1.2 with faint vibration at V ≤ 0.25 m/s, up to 2 to 3.5 with strong vibration or impact at V > 2 m/s)."  # noqa: E501


def _calculate_guide_modified_rating_life(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    rating = positive(qv(inputs, "dynamicLoadRating", "force"), "dynamicLoadRating")
    load = positive(qv(inputs, "calculatedLoad", "force"), "calculatedLoad")
    guide_type = text(inputs, "guideType", "ball")
    constants = _guide_life_constants(guide_type)
    exponent = constants["exponent"]
    reference_distance = constants["referenceDistance"]
    hardness_factor = positive(qv(inputs, "hardnessFactor", "ratio"), "hardnessFactor")
    temperature_factor = positive(qv(inputs, "temperatureFactor", "ratio"), "temperatureFactor")
    contact_factor = positive(qv(inputs, "contactFactor", "ratio"), "contactFactor")
    if _guide_factors_over_one(hardness_factor, temperature_factor, contact_factor):
        raise num.InputRangeError(
            "hardnessFactor, temperatureFactor and contactFactor must each be at most 1."
        )
    load_factor = positive(qv(inputs, "loadFactor", "ratio"), "loadFactor")
    if load_factor < 1:
        raise num.InputRangeError("loadFactor must be at least 1.")
    adjusted_rating = rating * hardness_factor * temperature_factor * contact_factor / load_factor
    life_distance = num.pow(adjusted_rating / load, exponent) * reference_distance
    outputs: dict[str, Any] = {
        "adjustedDynamicLoadRating": q("force", adjusted_rating, "N"),
        "lifeDistance": q("length", life_distance, "km"),
    }
    has_stroke = inputs.get("stroke") is not None
    has_cycles = inputs.get("cyclesPerMinute") is not None
    if has_stroke != has_cycles:
        raise num.InputRangeError("lifeHours needs both stroke and cyclesPerMinute.")
    validations = []
    if has_stroke:
        stroke = positive(qv(inputs, "stroke", "length"), "stroke")
        cycles_per_second = positive(
            qv(inputs, "cyclesPerMinute", "frequency"), "cyclesPerMinute", True
        )
        travel_per_second = 2 * stroke * cycles_per_second
        life_seconds = life_distance / travel_per_second if travel_per_second > 0 else math.inf
        outputs["lifeHours"] = q("time", life_seconds, "h")
        if inputs.get("requiredLife") is not None:
            required_life = positive(qv(inputs, "requiredLife", "time"), "requiredLife", True)
            validations.append(
                _life_validation(
                    {
                        "id": "linear-guide-life",
                        "title": "LM 가이드 수정 정격 수명",
                        "availableSeconds": life_seconds,
                        "requiredSeconds": required_life,
                        "sourceIds": GUIDE_SOURCE_IDS,
                    }
                )
            )
    elif inputs.get("requiredLife") is not None:
        raise num.InputRangeError("requiredLife needs stroke and cyclesPerMinute to be checked.")
    outputs["validation"] = validation_list_value(validations)
    return {"outputs": outputs, "validations": validations}


register_formula(
    {
        "id": "linear-guide.modified-rating-life.v2",
        "title": "LM 가이드 수정 정격 수명",
        "titleEn": "LM guide modified rating life",
        "domain": "LM 가이드",
        "keywords": [
            "LM 가이드",
            "리니어 가이드",
            "직선 가이드",
            "가이드 수명",
            "주행 수명",
            "linear guide",
            "LM guide",
            "guide life",
            "travel life",
        ],
        "summary": "Rated travel life in km of a ball or roller LM guide block from its basic dynamic load rating, the calculated load and the hardness, temperature, contact and load factors, with the life in hours when the stroke and cycle rate are given.",  # noqa: E501
        "latex": r"L=\left(\frac{f_Hf_Tf_C}{f_W}\frac{C}{P}\right)^pL_{\mathrm{ref}}",
        "sourceIds": GUIDE_SOURCE_IDS,
        "assumptions": [
            "Ball guide rated loads must be based on 50 km and roller guide rated loads on 100 km. Catalogue values based on other reference distances are first converted according to the manufacturer's rules.",  # noqa: E501
            "The exponent p is 3 for ball guides and 10/3 for roller guides (guideType, default ball).",
            "stroke and cyclesPerMinute are optional: without them only the travel life lifeDistance is given; lifeHours and the requiredLife check need both.",  # noqa: E501
            "One round trip is twice the stroke distance. If the stroke is no more than twice the block length, this life equation may not apply, so check with the manufacturer.",  # noqa: E501
            "The THK load factor f_W is at least 1. A value of 1 adds no correction for operating loads.",
            "The THK hardness, temperature and contact factors must each be greater than 0 and no greater than 1. Confirm the values to apply against the actual product and installation conditions.",  # noqa: E501
            GUIDE_CORRECTION_DEFAULTS,
            GUIDE_LOAD_FACTOR_REQUIRED,
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "dynamicLoadRating": quantity_descriptor("force", "N"),
            "calculatedLoad": quantity_descriptor("force", "N"),
            "guideType": text_descriptor(
                {"required": False, "default": literal("ball"), "allowedValues": ["ball", "roller"]}
            ),  # noqa: E501
            "stroke": quantity_descriptor("length", "m", {"required": False}),
            "cyclesPerMinute": quantity_descriptor("frequency", "Hz", {"required": False}),
            "requiredLife": quantity_descriptor("time", "s", {"required": False}),
            "hardnessFactor": _guide_correction_factor(),
            "temperatureFactor": _guide_correction_factor(),
            "contactFactor": _guide_correction_factor(),
            "loadFactor": quantity_descriptor("ratio", "1"),
        },
        "outputs": {
            "adjustedDynamicLoadRating": quantity_descriptor("force", "N"),
            "lifeDistance": quantity_descriptor("length", "m"),
            "lifeHours": quantity_descriptor(
                "time", "s", {"required": False, "numericDomain": "finiteOrInfinity"}
            ),
            "validation": validation_list_descriptor(),
        },
        "calculate": _calculate_guide_modified_rating_life,
    }
)


def _calculate_guide_required_dynamic_load_rating(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    load = positive(qv(inputs, "calculatedLoad", "force"), "calculatedLoad")
    guide_type = text(inputs, "guideType", "ball")
    constants = _guide_life_constants(guide_type)
    exponent = constants["exponent"]
    reference_distance = constants["referenceDistance"]
    stroke = positive(qv(inputs, "stroke", "length"), "stroke")
    cycles_per_second = positive(qv(inputs, "cyclesPerMinute", "frequency"), "cyclesPerMinute")
    required_life = positive(qv(inputs, "requiredLife", "time"), "requiredLife")
    hardness_factor = positive(qv(inputs, "hardnessFactor", "ratio"), "hardnessFactor")
    temperature_factor = positive(qv(inputs, "temperatureFactor", "ratio"), "temperatureFactor")
    contact_factor = positive(qv(inputs, "contactFactor", "ratio"), "contactFactor")
    if _guide_factors_over_one(hardness_factor, temperature_factor, contact_factor):
        raise num.InputRangeError(
            "hardnessFactor, temperatureFactor and contactFactor must each be at most 1."
        )
    load_factor = positive(qv(inputs, "loadFactor", "ratio"), "loadFactor")
    if load_factor < 1:
        raise num.InputRangeError("loadFactor must be at least 1.")
    required_distance = 2 * stroke * cycles_per_second * required_life
    required_rating = num.div(
        load * load_factor, hardness_factor * temperature_factor * contact_factor
    ) * num.pow(required_distance / reference_distance, 1 / exponent)
    outputs: dict[str, Any] = {
        "requiredDynamicLoadRating": q("force", required_rating, "N"),
        "requiredTravelDistance": q("length", required_distance, "km"),
    }
    if inputs.get("candidateDynamicLoadRating") is not None:
        # 'Is this block enough?': its rated travel life under the same load and factors,
        # L = (fH·fT·fC·C/(fW·P))^p·L_ref, and C_candidate/C_required.
        candidate = positive(
            qv(inputs, "candidateDynamicLoadRating", "force"), "candidateDynamicLoadRating"
        )
        adjusted = candidate * hardness_factor * temperature_factor * contact_factor / load_factor
        distance = num.pow(adjusted / load, exponent) * reference_distance
        if not num.is_finite(distance):
            raise num.InputRangeError("The candidate life overflowed; check the candidate C.")
        ratio = candidate / required_rating
        outputs["candidateLifeDistance"] = q("length", distance, "km")
        outputs["candidateLifeHours"] = q("time", distance / (2 * stroke * cycles_per_second), "h")
        outputs["candidateRatingRatio"] = q("ratio", ratio, "1")
        outputs["candidateVerdict"] = _candidate_verdict(ratio)
    return {"outputs": outputs}


register_formula(
    {
        "id": "linear-guide.required-dynamic-load-rating.v1",
        "title": "LM 가이드 요구 수명 기준 필요 동정격 하중",
        "titleEn": "LM guide required basic dynamic load rating for target life",
        "domain": "LM 가이드",
        "latex": r"C_{\mathrm{req}}=\frac{f_WP}{f_Hf_Tf_C}\left(\frac{L_{\mathrm{req}}}{L_{\mathrm{ref}}}\right)^{1/p}",
        "sourceIds": GUIDE_SOURCE_IDS,
        "assumptions": [
            "The required rated load is based on 50 km for ball guides and 100 km for roller guides; convert first when comparing with catalogue rated loads on other bases.",  # noqa: E501
            "One round trip is twice the stroke distance. If the stroke is no more than twice the block length, this life equation may not apply, so check with the manufacturer.",  # noqa: E501
            "The THK load factor f_W is at least 1. A value of 1 adds no correction for operating loads.",
            "The THK hardness, temperature and contact factors must each be greater than 0 and no greater than 1. Confirm the values to apply against the actual product and installation conditions.",  # noqa: E501
            GUIDE_CORRECTION_DEFAULTS,
            GUIDE_LOAD_FACTOR_REQUIRED,
            "To check a block already in mind, give candidateDynamicLoadRating: its rated travel life under the same load and factors, L = (fH·fT·fC·C/(fW·P))^p·L_ref in km and in hours at the given stroke and cycle rate, the ratio C_candidate/C_required and candidateVerdict 'sufficient' when that ratio is at least 1, otherwise 'insufficient', are reported beside the required C.",  # noqa: E501
        ],
        "contract": {**CONTRACT_COMPLETE},
        "inputs": {
            "calculatedLoad": quantity_descriptor("force", "N"),
            "guideType": text_descriptor(
                {"required": False, "default": literal("ball"), "allowedValues": ["ball", "roller"]}
            ),  # noqa: E501
            "stroke": quantity_descriptor("length", "m"),
            "cyclesPerMinute": quantity_descriptor("frequency", "Hz"),
            "requiredLife": quantity_descriptor("time", "s"),
            "hardnessFactor": _guide_correction_factor(),
            "temperatureFactor": _guide_correction_factor(),
            "contactFactor": _guide_correction_factor(),
            "loadFactor": quantity_descriptor("ratio", "1"),
            "candidateDynamicLoadRating": quantity_descriptor("force", "N", {"required": False}),
        },
        "outputs": {
            "requiredDynamicLoadRating": quantity_descriptor("force", "N"),
            "requiredTravelDistance": quantity_descriptor("length", "m"),
            "candidateLifeDistance": quantity_descriptor("length", "m", {"required": False}),
            "candidateLifeHours": quantity_descriptor("time", "s", {"required": False}),
            "candidateRatingRatio": quantity_descriptor("ratio", "1", {"required": False}),
            "candidateVerdict": text_descriptor({"required": False}),
        },
        "calculate": _calculate_guide_required_dynamic_load_rating,
    }
)


def _calculate_guide_static_safety(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    rating = positive(qv(inputs, "staticLoadRating", "force"), "staticLoadRating")
    hardness_factor = positive(qv(inputs, "hardnessFactor", "ratio"), "hardnessFactor")
    temperature_factor = positive(qv(inputs, "temperatureFactor", "ratio"), "temperatureFactor")
    contact_factor = positive(qv(inputs, "contactFactor", "ratio"), "contactFactor")
    if _guide_factors_over_one(hardness_factor, temperature_factor, contact_factor):
        raise num.InputRangeError(
            "hardnessFactor, temperatureFactor and contactFactor must each be at most 1."
        )
    adjusted_rating = rating * hardness_factor * temperature_factor * contact_factor
    if not num.is_finite(adjusted_rating) or adjusted_rating <= 0:
        raise num.InputRangeError(
            "The adjusted static load rating is not a finite positive number."
        )
    safety = adjusted_rating / positive(qv(inputs, "maximumLoad", "force"), "maximumLoad")
    required = positive(qv(inputs, "requiredSafetyFactor", "ratio"), "requiredSafetyFactor")
    margin = safety / required
    if not num.is_finite(safety) or safety <= 0 or not num.is_finite(margin) or margin <= 0:
        raise num.InputRangeError(
            "The static safety factor and margin are not finite positive numbers."
        )
    validation = validation_result(
        {
            "id": "linear-guide-static-safety",
            "title": "LM 가이드 정적 안전율",
            "status": "pass"
            if safety >= required * 1.1
            else "warning"
            if safety >= required
            else "fail",
            "margin": margin,
            "message": "요구 정적 안전율을 만족합니다."
            if safety >= required
            else "정적 안전율이 부족합니다.",
            "sourceIds": ["SRC-LMG-01", "SRC-LMG-02"],
        }
    )
    return {
        "outputs": {
            "staticSafetyFactor": q("ratio", safety, "1"),
            "validation": validation_list_value([validation]),
        },
        "validations": [validation],
    }


register_formula(
    {
        "id": "linear-guide.static-safety.v1",
        "title": "LM 가이드 정적 안전율",
        "titleEn": "LM guide static safety factor",
        "domain": "LM 가이드",
        "latex": r"f_s = \frac{f_H f_T f_C C_0}{P_{\mathrm{max}}}",
        "sourceIds": ["SRC-LMG-01", "SRC-LMG-02"],
        "assumptions": [
            "The THK hardness, temperature and contact factors must each be greater than 0 and no greater than 1. Factors appropriate to the product and installation conditions, and the static safety factor target, must be checked separately.",  # noqa: E501
            GUIDE_CORRECTION_DEFAULTS,
        ],
        "contract": {**CONTRACT_REQUIRES_REVIEW},
        "inputs": {
            "staticLoadRating": quantity_descriptor("force", "N"),
            "maximumLoad": quantity_descriptor("force", "N"),
            "hardnessFactor": _guide_correction_factor(),
            "temperatureFactor": _guide_correction_factor(),
            "contactFactor": _guide_correction_factor(),
            "requiredSafetyFactor": quantity_descriptor("ratio", "1"),
        },
        "outputs": {
            "staticSafetyFactor": quantity_descriptor("ratio", "1"),
            "validation": validation_list_descriptor(),
        },
        "calculate": _calculate_guide_static_safety,
    }
)
