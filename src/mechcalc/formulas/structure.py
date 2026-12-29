"""Structural formulas (port of ``formulas/structure.js``)."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value, validation_list_value, validation_result
from .helpers import number, positive, q, qv, register_formula, text

CONTRACT_SCHEMA_VERSION = "fa.calc.graph-port-contract.v1"
_s = num.number_text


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
        "when": None,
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


def text_descriptor(options: dict[str, Any] | None = None) -> dict[str, Any]:
    return descriptor("text", options)


def number_descriptor(options: dict[str, Any] | None = None) -> dict[str, Any]:
    return descriptor("number", options)


CONTRACT_COMPLETE = {
    "schemaVersion": CONTRACT_SCHEMA_VERSION,
    "status": "complete",
    "inputGroups": [],
}
CONTRACT_REQUIRES_REVIEW = {
    "schemaVersion": CONTRACT_SCHEMA_VERSION,
    "status": "incomplete",
    "reasonCode": "requires-review",
    "inputGroups": [],
}
BEAM_LOAD_CASES = [
    "cantilever-end",
    "cantilever-udl-total",
    "fixed-center",
    "fixed-udl-total",
    "simple-center",
    "simple-udl-total",
]


def _lookup_coefficient(table: dict[str, float], key: str) -> float | None:
    """The coefficient for a supported load case, or None for any other name."""
    return table.get(key)


def _contract(base: dict[str, Any]) -> dict[str, Any]:
    return {**base, "inputGroups": list(base["inputGroups"])}


# --- structure.thermal-displacement.v1 ---------------------------------------------------


def _quantity_or_number(inputs: dict[str, Any], name: str, kind: str) -> float:
    """A quantity input in its SI unit (1/K, K); a bare number, as earlier versions of this
    formula took, is read as already in that unit."""
    value = inputs.get(name)
    if isinstance(value, dict) and value.get("type") == "quantity":
        return qv(inputs, name, kind)
    return number(inputs, name)


def _thermal_displacement(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    expansion_coefficient = _quantity_or_number(
        inputs, "expansionCoefficient", "linearThermalExpansion"
    )
    temperature_rise = _quantity_or_number(inputs, "temperatureRise", "temperatureDifference")
    length = positive(qv(inputs, "length", "length"), "length")
    displacement = expansion_coefficient * temperature_rise * length
    return {
        "outputs": {"thermalDisplacement": q("length", displacement, "mm")},
        "calculation": {
            "numericExpression": (
                f"Δℓ = {_s(expansion_coefficient)}×{_s(temperature_rise)}×{_s(length * 1000)}"
                f" = {_s(displacement * 1000)} mm"
            ),
            "steps": [
                {
                    "label": "thermal displacement",
                    "expression": "rho × delta_t × l",
                    "value": displacement * 1000,
                    "unit": "mm",
                }
            ],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "structure.thermal-displacement.v1",
        "title": "발열에 의한 열변위",
        "titleEn": "Thermal displacement from heat generation",
        "domain": "구조",
        "summary": "Calculates axial thermal displacement from the linear expansion coefficient, temperature rise and length concerned.",
        "latex": r"\Delta\ell = \rho\,\Delta t\,\ell",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-STRUCTURE-01"],
        "assumptions": [
            "expansionCoefficient(ρ) is a linear expansion coefficient with its unit: 12 ppm/K, 12 µm/(m·K), 1.2e-5 1/K or 1.2e-5 1/°C are the same value. For steel ball screw shafts, use 12×10⁻⁶ /K.",  # noqa: E501
            "temperatureRise(Δt) is a temperature difference with its unit, such as 60 K or 60 °C (a difference, not an absolute temperature).",  # noqa: E501
            "The whole shaft is assumed to heat uniformly; if there is a temperature gradient, divide it into segments and sum.",
        ],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "expansionCoefficient": quantity_descriptor("linearThermalExpansion", "1/K"),
            "temperatureRise": quantity_descriptor("temperatureDifference", "K"),
            "length": quantity_descriptor("length", "m"),
        },
        "outputs": {"thermalDisplacement": quantity_descriptor("length", "m")},
        "calculate": _thermal_displacement,
    }
)


# --- structure.angular-offset-error.v1 ---------------------------------------------------


def _angular_offset_error(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    offset_distance = qv(inputs, "offsetDistance", "length")
    angular_error = qv(inputs, "angularError", "angle")
    error = offset_distance * num.sin(angular_error)
    return {
        "outputs": {"positioningError": q("length", error, "mm")},
        "calculation": {
            "numericExpression": (
                f"Δa = {_s(offset_distance * 1000)}×sin({_s(angular_error)} rad) = {_s(error * 1000)} mm"
            ),
            "steps": [
                {
                    "label": "angular offset error",
                    "expression": "l × sin(theta)",
                    "value": error * 1000,
                    "unit": "mm",
                }
            ],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "structure.angular-offset-error.v1",
        "title": "자세 변화(피칭·요잉)에 의한 위치 오차",
        "titleEn": "Position error from attitude change (pitching/yawing)",
        "domain": "구조",
        "summary": "Calculates the positioning error component from the table angular error and the offset distance to the measurement point.",
        "latex": r"\Delta a = \ell \sin\theta",
        "sourceIds": ["SRC-BALLSCREW-01", "SRC-LMG-03"],
        "assumptions": [
            "offsetDistance is the distance from the centre of rotation to the point at which position is evaluated.",
            "angularError is a signed angular quantity; inputs in arcseconds (arcsec) are also converted to deg before entry (1″ = 1/3600°).",
            "For small angles this can be approximated as Δa ≈ ℓ·θ, but here sin is calculated as is.",
        ],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "offsetDistance": quantity_descriptor("length", "m"),
            "angularError": quantity_descriptor("angle", "rad"),
        },
        "outputs": {"positioningError": quantity_descriptor("length", "m")},
        "calculate": _angular_offset_error,
    }
)


deflection_coefficient = {
    "cantilever-end": 1 / 3,
    "simple-center": 1 / 48,
    "fixed-center": 1 / 192,
    "cantilever-udl-total": 1 / 8,
    "simple-udl-total": 5 / 384,
    "fixed-udl-total": 1 / 384,
}


# --- structure.beam-deflection.v1 --------------------------------------------------------


def _beam_deflection(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    load = abs(qv(inputs, "load", "force"))
    length = positive(qv(inputs, "length", "length"), "length")
    modulus = positive(qv(inputs, "elasticModulus", "stress"), "elasticModulus")
    second_moment = positive(qv(inputs, "secondMoment", "secondMoment"), "secondMoment")
    load_case = text(inputs, "loadCase")
    coefficient = _lookup_coefficient(deflection_coefficient, load_case)
    if not num.truthy(coefficient) and not (coefficient is not None and coefficient != coefficient):
        raise num.InputRangeError(f"Unsupported beam load case: {load_case}")
    deflection = num.div(coefficient * load * num.pow(length, 3), modulus * second_moment)
    if inputs.get("allowableDeflection") is None:
        return {"outputs": {"deflection": q("length", deflection, "mm")}}
    allowable = positive(qv(inputs, "allowableDeflection", "length"), "allowableDeflection")
    margin = math.inf if deflection == 0 else num.div(allowable, deflection)
    validation = validation_result(
        {
            "id": "beam-deflection",
            "title": "보 처짐",
            "status": "pass"
            if deflection <= allowable * 0.9
            else "warning"
            if deflection <= allowable
            else "fail",
            "margin": margin,
            "message": "허용 처짐 이내입니다."
            if deflection <= allowable
            else "허용 처짐을 초과합니다.",
            "sourceIds": ["SRC-STRUCTURE-01"],
        }
    )
    return {
        "outputs": {
            "deflection": q("length", deflection, "mm"),
            "validation": validation_list_value([validation]),
        },
        "validations": [validation],
    }


register_formula(
    {
        "id": "structure.beam-deflection.v1",
        "title": "보 처짐",
        "titleEn": "Beam deflection",
        "domain": "구조",
        "latex": r"\delta = C\frac{FL^3}{EI}",
        "sourceIds": ["SRC-STRUCTURE-01"],
        "assumptions": [
            "allowableDeflection is optional: without it only the deflection is given and the validation against the allowable deflection is left out."
        ],
        "contract": _contract(CONTRACT_REQUIRES_REVIEW),
        "inputs": {
            "load": quantity_descriptor("force", "N"),
            "length": quantity_descriptor("length", "m"),
            "elasticModulus": quantity_descriptor("stress", "Pa"),
            "secondMoment": quantity_descriptor("secondMoment", "m⁴"),
            "loadCase": text_descriptor({"allowedValues": list(BEAM_LOAD_CASES)}),
            "allowableDeflection": quantity_descriptor("length", "m", {"required": False}),
        },
        "outputs": {
            "deflection": quantity_descriptor("length", "m"),
            "validation": descriptor("validationList", {"required": False}),
        },
        "calculate": _beam_deflection,
    }
)


# --- structure.bending-stress.v1 ---------------------------------------------------------


def _bending_stress(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    moment = abs(qv(inputs, "bendingMoment", "torque"))
    section_modulus = positive(qv(inputs, "sectionModulus", "sectionModulus"), "sectionModulus")
    if inputs.get("yieldStrength") is None:
        if inputs.get("safetyFactor") is not None:
            raise num.InputRangeError(
                "safetyFactor goes with yieldStrength: give yieldStrength too."
            )
        return {"outputs": {"bendingStress": q("stress", moment / section_modulus, "MPa")}}
    if inputs.get("safetyFactor") is None:
        raise num.InputRangeError(
            "The allowable stress needs safetyFactor with yieldStrength: give safetyFactor too."
        )
    yield_strength = positive(qv(inputs, "yieldStrength", "stress"), "yieldStrength")
    safety_factor = positive(qv(inputs, "safetyFactor", "ratio"), "safetyFactor")
    if safety_factor < 1:
        raise num.InputRangeError("safetyFactor must be at least 1.")
    stress = moment / section_modulus
    allowable = yield_strength / safety_factor
    margin = math.inf if stress == 0 else allowable / stress
    validation = validation_result(
        {
            "id": "beam-bending-stress",
            "title": "굽힘 응력",
            "status": "pass"
            if stress <= allowable * 0.9
            else "warning"
            if stress <= allowable
            else "fail",
            "margin": margin,
            "message": "허용 응력 이내입니다."
            if stress <= allowable
            else "허용 응력을 초과합니다.",
            "sourceIds": ["SRC-STRUCTURE-01"],
        }
    )
    return {
        "outputs": {
            "bendingStress": q("stress", stress, "MPa"),
            "allowableStress": q("stress", allowable, "MPa"),
            "validation": validation_list_value([validation]),
        },
        "validations": [validation],
    }


register_formula(
    {
        "id": "structure.bending-stress.v1",
        "title": "보 굽힘 응력",
        "titleEn": "Beam bending stress",
        "domain": "구조",
        "latex": r"\sigma = \frac{M}{W},\quad \sigma_{\mathrm{allow}}=\frac{R_{p0.2}}{S}",
        "sourceIds": ["SRC-STRUCTURE-01"],
        "assumptions": [
            "The safety factor is at least 1. A value of 1 is a calculation without added margin and does not guarantee compliance with the applicable design standard.",
            "yieldStrength and safetyFactor are optional together: without them only the bending stress is given, and allowableStress and the validation are left out.",
        ],
        "contract": _contract(CONTRACT_REQUIRES_REVIEW),
        "inputs": {
            "bendingMoment": quantity_descriptor("torque", "N·m"),
            "sectionModulus": quantity_descriptor("sectionModulus", "m³(section)"),
            "yieldStrength": quantity_descriptor("stress", "Pa", {"required": False}),
            "safetyFactor": quantity_descriptor("ratio", "1", {"required": False}),
        },
        "outputs": {
            "bendingStress": quantity_descriptor("stress", "Pa"),
            "allowableStress": quantity_descriptor("stress", "Pa", {"required": False}),
            "validation": descriptor("validationList", {"required": False}),
        },
        "calculate": _bending_stress,
    }
)


# --- structure.euler-buckling.v1 ---------------------------------------------------------


def _euler_buckling(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    modulus = positive(qv(inputs, "elasticModulus", "stress"), "elasticModulus")
    second_moment = positive(qv(inputs, "secondMoment", "secondMoment"), "secondMoment")
    length = positive(qv(inputs, "length", "length"), "length")
    k = positive(qv(inputs, "effectiveLengthFactor", "ratio"), "effectiveLengthFactor")
    safety = positive(qv(inputs, "safetyFactor", "ratio"), "safetyFactor")
    if safety < 1:
        raise num.InputRangeError("safetyFactor must be at least 1.")
    critical = num.div(num.pow(math.pi, 2) * modulus * second_moment, num.pow(k * length, 2))
    allowable = critical / safety
    outputs: dict[str, Any] = {
        "allowableLoad": q("force", allowable, "N"),
        "criticalLoad": q("force", critical, "N"),
    }
    expression = (
        f"Pcr = π²EI/(KL)² = {_s(critical)} N; P_allow = Pcr/{_s(safety)} = {_s(allowable)} N"
    )
    if inputs.get("appliedLoad") is None:
        return {"outputs": outputs, "calculation": {"numericExpression": expression}}
    applied = abs(qv(inputs, "appliedLoad", "force"))
    margin = math.inf if applied == 0 else allowable / applied
    factor = math.inf if applied == 0 else critical / applied
    validation = validation_result(
        {
            "id": "column-buckling",
            "title": "기둥 좌굴",
            "status": "pass" if margin >= 1.1 else "warning" if margin >= 1 else "fail",
            "margin": margin,
            "message": "좌굴 허용 하중 이내입니다." if margin >= 1 else "좌굴 위험이 있습니다.",
            "sourceIds": ["SRC-STRUCTURE-01"],
        }
    )
    outputs["candidateSafetyFactor"] = q("ratio", factor, "1")
    outputs["candidateVerdict"] = text_value(
        "sufficient" if factor >= safety * (1 - 1e-9) else "insufficient"
    )
    outputs["validation"] = validation_list_value([validation])
    expression += f"; n = Pcr/P = {_s(factor)}"
    return {
        "outputs": outputs,
        "validations": [validation],
        "calculation": {"numericExpression": expression},
    }


register_formula(
    {
        "id": "structure.euler-buckling.v1",
        "title": "기둥 오일러 좌굴",
        "titleEn": "Column Euler buckling",
        "domain": "구조",
        "latex": r"P_{\mathrm{cr}}=\frac{\pi^2EI}{(KL)^2},\quad P_{\mathrm{allow}}=\frac{P_{\mathrm{cr}}}{S}",
        "sourceIds": ["SRC-STRUCTURE-01"],
        "assumptions": [
            "The safety factor is at least 1. A value of 1 adds no margin to the ideal elastic buckling load and does not guarantee compliance with design standards.",
            "appliedLoad is optional: without it only criticalLoad and allowableLoad are given. With it, candidateSafetyFactor = Pcr/P is the safety factor against the critical load, candidateVerdict is 'sufficient' when that factor is at least safetyFactor (the load is within allowableLoad), otherwise 'insufficient', and the validation compares the load with allowableLoad.",
        ],  # noqa: E501
        "contract": _contract(CONTRACT_REQUIRES_REVIEW),
        "inputs": {
            "elasticModulus": quantity_descriptor("stress", "Pa"),
            "secondMoment": quantity_descriptor("secondMoment", "m⁴"),
            "length": quantity_descriptor("length", "m"),
            "effectiveLengthFactor": quantity_descriptor("ratio", "1"),
            "safetyFactor": quantity_descriptor("ratio", "1"),
            "appliedLoad": quantity_descriptor("force", "N", {"required": False}),
        },
        "outputs": {
            "allowableLoad": quantity_descriptor("force", "N"),
            "criticalLoad": quantity_descriptor("force", "N"),
            "candidateSafetyFactor": quantity_descriptor(
                "ratio", "1", {"required": False, "numericDomain": "finiteOrInfinity"}
            ),
            "candidateVerdict": text_descriptor({"required": False}),
            "validation": descriptor("validationList", {"required": False}),
        },
        "calculate": _euler_buckling,
    }
)


# --- structure.single-dof-frequency.v1 ---------------------------------------------------


def _single_dof_frequency(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    stiffness = positive(qv(inputs, "stiffness", "linearStiffness"), "stiffness")
    mass = positive(qv(inputs, "mass", "mass"), "mass")
    return {
        "outputs": {
            "naturalFrequency": q("frequency", num.sqrt(stiffness / mass) / (2 * math.pi), "Hz")
        }
    }


register_formula(
    {
        "id": "structure.single-dof-frequency.v1",
        "title": "1자유도 고유진동수",
        "titleEn": "Single-degree-of-freedom natural frequency",
        "domain": "구조·진동",
        "latex": r"f_n=\frac{1}{2\pi}\sqrt{\frac{k}{m}}",
        "sourceIds": ["SRC-STRUCTURE-01"],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "stiffness": quantity_descriptor("linearStiffness", "N/m"),
            "mass": quantity_descriptor("mass", "kg"),
        },
        "outputs": {"naturalFrequency": quantity_descriptor("frequency", "Hz")},
        "calculate": _single_dof_frequency,
    }
)


# --- structure.beam-max-moment.v1 --------------------------------------------------------


def _beam_max_moment(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    coefficients = {
        "cantilever-end": 1,
        "simple-center": 1 / 4,
        "fixed-center": 1 / 8,
        "cantilever-udl-total": 1 / 2,
        "simple-udl-total": 1 / 8,
        "fixed-udl-total": 1 / 12,
    }
    load_case = text(inputs, "loadCase")
    coefficient = _lookup_coefficient(coefficients, load_case)
    if not num.truthy(coefficient) and not (coefficient is not None and coefficient != coefficient):
        raise num.InputRangeError(f"Unsupported beam load case: {load_case}")
    length = positive(qv(inputs, "length", "length"), "length")
    return {
        "outputs": {
            "maximumBendingMoment": q(
                "torque", abs(qv(inputs, "load", "force")) * length * coefficient, "N·m"
            )
        }
    }  # noqa: E501


register_formula(
    {
        "id": "structure.beam-max-moment.v1",
        "title": "대표 보 하중 조건의 최대 굽힘 모멘트",
        "titleEn": "Maximum bending moment for standard beam load cases",
        "domain": "구조",
        "latex": r"M_{\mathrm{max}}=C_MFL",
        "sourceIds": ["SRC-STRUCTURE-01"],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "load": quantity_descriptor("force", "N"),
            "length": quantity_descriptor("length", "m"),
            "loadCase": text_descriptor({"allowedValues": list(BEAM_LOAD_CASES)}),
        },
        "outputs": {"maximumBendingMoment": quantity_descriptor("torque", "N·m")},
        "calculate": _beam_max_moment,
    }
)


# --- structure.equivalent-stiffness.v1 ---------------------------------------------------


def _equivalent_stiffness(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    deflection = positive(abs(qv(inputs, "deflection", "length")), "deflection")
    return {
        "outputs": {
            "stiffness": q("linearStiffness", abs(qv(inputs, "load", "force")) / deflection, "N/mm")
        }
    }


register_formula(
    {
        "id": "structure.equivalent-stiffness.v1",
        "title": "하중과 처짐의 등가 강성",
        "titleEn": "Equivalent stiffness from load and deflection",
        "domain": "구조·진동",
        "latex": r"k=\frac{F}{\delta}",
        "sourceIds": ["SRC-STRUCTURE-01"],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "load": quantity_descriptor("force", "N"),
            "deflection": quantity_descriptor("length", "m"),
        },
        "outputs": {"stiffness": quantity_descriptor("linearStiffness", "N/m")},
        "calculate": _equivalent_stiffness,
    }
)
