"""Pneumatic cylinder and flow formulas (port of ``formulas/pneumatic.js``)."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import validation_list_value, validation_result
from .helpers import (
    absolute_pressure_from_gauge,
    number,
    positive,
    pressure_qv,
    primitive,
    q,
    qv,
    register_formula,
)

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


def number_descriptor(options: dict[str, Any] | None = None) -> dict[str, Any]:
    return descriptor("number", options)


def literal_default(value: Any) -> dict[str, Any]:
    return {"kind": "literal", "value": value}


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


def validation_list_descriptor(items: Any = None) -> dict[str, Any]:
    return descriptor("validationList", {"items": items})


def _contract(base: dict[str, Any]) -> dict[str, Any]:
    return {**base, "inputGroups": list(base["inputGroups"])}


# --- cylinder areas from the bore -------------------------------------------------------

_DIRECTIONS = ["extend", "retract"]


def _bore_and_rod(inputs: dict[str, Any]) -> tuple[float, float | None]:
    bore = positive(qv(inputs, "boreDiameter", "length"), "boreDiameter")
    if inputs.get("rodDiameter") is None:
        return bore, None
    rod = positive(qv(inputs, "rodDiameter", "length"), "rodDiameter", True)
    if rod >= bore:
        raise num.InputRangeError("rodDiameter must be smaller than boreDiameter.")
    return bore, rod


def _direction(inputs: dict[str, Any]) -> str:
    if inputs.get("direction") is None:
        return "extend"
    value = primitive(inputs, "direction")
    if value not in _DIRECTIONS:
        raise num.InputRangeError("direction must be one of: extend, retract.")
    return value


def _area_or_bore(
    inputs: dict[str, Any], area_name: str
) -> tuple[float, list[dict[str, Any]], dict[str, Any]]:
    """The piston area that does the work: ``area_name`` given, or the piston face (extend) or
    the annulus around the rod (retract) of boreDiameter. Returns the area, trace steps and the
    outputs that report the area used."""
    has_area = inputs.get(area_name) is not None
    has_bore = inputs.get("boreDiameter") is not None
    if has_area == has_bore:
        raise num.InputRangeError(
            f"Give {area_name}, or boreDiameter (with rodDiameter for direction 'retract'), "
            "one of them."
        )
    if has_area:
        if inputs.get("rodDiameter") is not None or inputs.get("direction") is not None:
            raise num.InputRangeError(
                f"rodDiameter and direction go with boreDiameter, not with {area_name}."
            )
        return positive(qv(inputs, area_name, "area"), area_name), [], {}
    bore, rod = _bore_and_rod(inputs)
    direction = _direction(inputs)
    if direction == "retract" and rod is None:
        raise num.InputRangeError("direction 'retract' needs rodDiameter for the annulus area.")
    if direction == "extend":
        area = math.pi * bore**2 / 4
        expression = "A = pi D^2 / 4"
    else:
        area = math.pi * (bore**2 - rod**2) / 4
        expression = "A = pi (D^2 - d^2) / 4"
    steps = [{"label": "effective area", "expression": expression, "value": area, "unit": "m²"}]
    return area, steps, {"effectiveAreaUsed": q("area", area, "mm²")}


_BORE_ASSUMPTION = (
    "Give {area}, or boreDiameter D: the area is then the piston face πD²/4 for direction "
    "'extend' (default) or the annulus π(D²−d²)/4 for 'retract', which needs rodDiameter d; "
    "the area used is reported as effectiveAreaUsed."
)


# --- pneumatic.isentropic-critical-pressure-ratio.v1 -------------------------------------


def _isentropic_critical_pressure_ratio(
    inputs: dict[str, Any], context: Any = None
) -> dict[str, Any]:
    gamma = qv(inputs, "specificHeatRatio", "ratio")
    if gamma <= 1:
        raise num.InputRangeError("specificHeatRatio must be greater than 1.")
    delta = gamma - 1
    # log1p retains precision when gamma is close to 1.
    value = num.exp(-(num.div(gamma, delta)) * num.log1p(delta / 2))
    return {
        "outputs": {"criticalPressureRatio": q("ratio", value, "1")},
        "calculation": {
            "steps": [
                {
                    "label": "critical pressure ratio",
                    "expression": "(2 / (γ + 1))^(γ / (γ - 1))",
                    "value": value,
                    "unit": "1",
                }
            ]
        },
    }


register_formula(
    {
        "id": "pneumatic.isentropic-critical-pressure-ratio.v1",
        "title": "완전기체 음속 임계 압력비",
        "titleEn": "Perfect gas sonic critical pressure ratio",
        "domain": "공압",
        "latex": r"\frac{p_*}{p_t}=\left(\frac{2}{\gamma+1}\right)^{\frac{\gamma}{\gamma-1}}",
        "sourceIds": ["SRC-NASA-ISENTROPIC-01"],
        "assumptions": [
            "Isentropic flow of a calorically perfect ideal gas, with a Mach number of 1 at the throat.",
            "The denominator of the pressure ratio is the upstream stagnation absolute pressure.",
        ],  # noqa: E501
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {"specificHeatRatio": quantity_descriptor("ratio", "1")},
        "outputs": {"criticalPressureRatio": quantity_descriptor("ratio", "1")},
        "calculate": _isentropic_critical_pressure_ratio,
    }
)


# --- pneumatic.cylinder-areas.v2 ---------------------------------------------------------


def _cylinder_areas(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    bore = positive(qv(inputs, "boreDiameter", "length"), "boreDiameter")
    extend_area = math.pi * num.pow(bore, 2) / 4
    if "rodDiameter" not in inputs:
        return {
            "outputs": {"extendArea": q("area", extend_area, "mm²")},
            "calculation": {
                "numericExpression": f"A_ext = π×{_s(bore)}²/4 = {_s(extend_area)} m²",
                "steps": [
                    {
                        "label": "extend area",
                        "expression": "pi D^2 / 4",
                        "value": extend_area,
                        "unit": "m²",
                    }
                ],
            },
        }
    rod = positive(qv(inputs, "rodDiameter", "length"), "rodDiameter", True)
    if rod >= bore:
        raise num.InputRangeError("rodDiameter must be smaller than boreDiameter.")
    rod_area = math.pi * num.pow(rod, 2) / 4
    retract_area = extend_area - rod_area
    return {
        "outputs": {
            "extendArea": q("area", extend_area, "mm²"),
            "retractArea": q("area", retract_area, "mm²"),
            "rodArea": q("area", rod_area, "mm²"),
        },
        "calculation": {
            "numericExpression": (
                f"A_ext = π×{_s(bore)}²/4 = {_s(extend_area)} m²; "
                f"A_ret = {_s(extend_area)}-{_s(rod_area)} = {_s(retract_area)} m²"
            ),
            "steps": [
                {
                    "label": "extend area",
                    "expression": "pi D^2 / 4",
                    "value": extend_area,
                    "unit": "m²",
                },
                {"label": "rod area", "expression": "pi d^2 / 4", "value": rod_area, "unit": "m²"},
                {
                    "label": "retract area",
                    "expression": "A_ext - A_rod",
                    "value": retract_area,
                    "unit": "m²",
                },
            ],
        },
    }


register_formula(
    {
        "id": "pneumatic.cylinder-areas.v2",
        "title": "단로드 공압 실린더 유효 면적",
        "titleEn": "Single-rod pneumatic cylinder effective areas",
        "domain": "공압",
        "latex": r"A_{\mathrm{ext}}=\frac{\pi D^2}{4},\quad A_{\mathrm{ret}}=\frac{\pi(D^2-d^2)}{4}",
        "sourceIds": ["SRC-PNEUMATIC-01", "SRC-PNEUMATIC-03"],
        "assumptions": [
            "rodDiameter is optional: without it only the extend area is given.",
        ],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "boreDiameter": quantity_descriptor("length", "m"),
            "rodDiameter": quantity_descriptor("length", "m", {"required": False}),
        },
        "outputs": {
            "extendArea": quantity_descriptor("area", "m²"),
            "retractArea": quantity_descriptor("area", "m²", {"required": False}),
            "rodArea": quantity_descriptor("area", "m²", {"required": False}),
        },
        "calculate": _cylinder_areas,
    }
)


# --- pneumatic.theoretical-force.v1 ------------------------------------------------------

STANDARD_ATMOSPHERE = 101325  # Pa; a gauge pressure below -1 atm would be below absolute vacuum.


def _gauge_pressure(inputs: dict[str, Any], name: str) -> float:
    pressure = pressure_qv(inputs, name, "gauge")
    if pressure < -STANDARD_ATMOSPHERE:
        raise num.InputRangeError(
            f"{name} must be at least -101325 Pa (full vacuum); a gauge pressure cannot be below vacuum."
        )
    return pressure


def _theoretical_force(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    pressure = _gauge_pressure(inputs, "gaugePressure")
    area, area_steps, area_outputs = _area_or_bore(inputs, "effectiveArea")
    force = pressure * area
    outputs = {**area_outputs, "theoreticalForce": q("force", force, "N")}
    steps = [
        *area_steps,
        {"label": "theoretical force", "expression": "F = p_g A", "value": force, "unit": "N"},
    ]
    if inputs.get("boreDiameter") is not None and inputs.get("rodDiameter") is not None:
        bore, rod = _bore_and_rod(inputs)
        extend = pressure * math.pi * bore**2 / 4
        retract = pressure * math.pi * (bore**2 - rod**2) / 4
        outputs["extendForce"] = q("force", extend, "N")
        outputs["retractForce"] = q("force", retract, "N")
        steps.append(
            {"label": "extend force", "expression": "p_g pi D^2/4", "value": extend, "unit": "N"}
        )
        steps.append(
            {
                "label": "retract force",
                "expression": "p_g pi (D^2 - d^2)/4",
                "value": retract,
                "unit": "N",
            }
        )
    return {
        "outputs": outputs,
        "calculation": {
            "numericExpression": f"F = {_s(pressure)}×{_s(area)} = {_s(force)} N",
            "steps": steps,
        },
    }


register_formula(
    {
        "id": "pneumatic.theoretical-force.v1",
        "keywords": ["cylinder force", "cylinder thrust", "실린더 힘", "실린더 출력", "추력"],
        "title": "공압 실린더 이론 추력",
        "titleEn": "Pneumatic cylinder theoretical thrust",
        "domain": "공압",
        "latex": r"F_{\mathrm{th}}=p_gA",
        "sourceIds": ["SRC-PNEUMATIC-01", "SRC-PNEUMATIC-03"],
        "assumptions": [
            "Uses gauge pressure and exhaust to atmosphere.",
            "Friction, back pressure and dynamic pressure drop are not included.",
            _BORE_ASSUMPTION.format(area="effectiveArea"),
            "With boreDiameter and rodDiameter both given, extendForce and retractForce are reported as well.",
        ],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "gaugePressure": quantity_descriptor("pressure", "Pa", {"pressureReference": "gauge"}),
            "effectiveArea": quantity_descriptor("area", "m²", {"required": False}),
            "boreDiameter": quantity_descriptor("length", "m", {"required": False}),
            "rodDiameter": quantity_descriptor("length", "m", {"required": False}),
            "direction": descriptor(
                "text", {"required": False, "allowedValues": list(_DIRECTIONS)}
            ),
        },
        "outputs": {
            "effectiveAreaUsed": quantity_descriptor("area", "m²", {"required": False}),
            "theoreticalForce": quantity_descriptor("force", "N"),
            "extendForce": quantity_descriptor("force", "N", {"required": False}),
            "retractForce": quantity_descriptor("force", "N", {"required": False}),
        },
        "calculate": _theoretical_force,
    }
)


# --- pneumatic.net-force.v2 --------------------------------------------------------------


def _net_force_areas(
    inputs: dict[str, Any],
) -> tuple[float, float | None, list[dict[str, Any]], dict[str, Any]]:
    """(drive area, back area or None, steps, outputs): given, or from boreDiameter and
    rodDiameter by direction (extend: drive on the piston face, back on the annulus)."""
    has_areas = inputs.get("driveArea") is not None or inputs.get("backArea") is not None
    has_bore = inputs.get("boreDiameter") is not None
    if has_areas == has_bore:
        raise num.InputRangeError(
            "Give driveArea (and backArea), or boreDiameter (with rodDiameter), one of them."
        )
    if has_areas:
        if inputs.get("driveArea") is None:
            raise num.InputRangeError("driveArea is needed with backArea.")
        if inputs.get("rodDiameter") is not None or inputs.get("direction") is not None:
            raise num.InputRangeError("rodDiameter and direction go with boreDiameter.")
        drive = positive(qv(inputs, "driveArea", "area"), "driveArea")
        back = (
            positive(qv(inputs, "backArea", "area"), "backArea")
            if inputs.get("backArea") is not None
            else None
        )
        return drive, back, [], {}
    bore, rod = _bore_and_rod(inputs)
    direction = _direction(inputs)
    face = math.pi * bore**2 / 4
    annulus = None if rod is None else math.pi * (bore**2 - rod**2) / 4
    if direction == "retract" and annulus is None:
        raise num.InputRangeError("direction 'retract' needs rodDiameter for the annulus area.")
    drive, back = (face, annulus) if direction == "extend" else (annulus, face)
    steps = [{"label": "drive area", "expression": "from D and d", "value": drive, "unit": "m²"}]
    outputs = {"driveAreaUsed": q("area", drive, "mm²")}
    if back is not None:
        steps.append(
            {"label": "back area", "expression": "from D and d", "value": back, "unit": "m²"}
        )
        outputs["backAreaUsed"] = q("area", back, "mm²")
    return drive, back, steps, outputs


def _net_force(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    drive_area, back_area, area_steps, area_outputs = _net_force_areas(inputs)
    drive_pressure_force = _gauge_pressure(inputs, "drivePressure") * drive_area
    back_pressure = (
        _gauge_pressure(inputs, "backPressure") if inputs.get("backPressure") is not None else 0.0
    )
    if back_pressure != 0 and back_area is None:
        raise num.InputRangeError(
            "backArea is needed with a back pressure: give backArea, or boreDiameter with "
            "rodDiameter."
        )
    back_pressure_force = back_pressure * (back_area or 0.0)
    friction = positive(qv(inputs, "frictionForce", "force"), "frictionForce", True)
    external = (
        positive(qv(inputs, "externalResistingForce", "force"), "externalResistingForce", True)
        if num.truthy(inputs.get("externalResistingForce"))
        else 0
    )
    force = drive_pressure_force - back_pressure_force - friction - external
    return {
        "outputs": {
            **area_outputs,
            "drivePressureForce": q("force", drive_pressure_force, "N"),
            "backPressureForce": q("force", back_pressure_force, "N"),
            "netForce": q("force", force, "N"),
        },
        "calculation": {
            "numericExpression": (
                f"F_net = {_s(drive_pressure_force)}-{_s(back_pressure_force)}-{_s(friction)}-{_s(external)}"
                f" = {_s(force)} N"
            ),
            "steps": [
                *area_steps,
                {
                    "label": "drive pressure force",
                    "expression": "p_drive A_drive",
                    "value": drive_pressure_force,
                    "unit": "N",
                },  # noqa: E501
                {
                    "label": "back pressure force",
                    "expression": "p_back A_back",
                    "value": back_pressure_force,
                    "unit": "N",
                },  # noqa: E501
                {
                    "label": "net force",
                    "expression": "F_drive - F_back - F_f - F_ext",
                    "value": force,
                    "unit": "N",
                },
            ],
        },
    }


register_formula(
    {
        "id": "pneumatic.net-force.v2",
        "title": "공압 실린더 순추력",
        "titleEn": "Pneumatic cylinder net thrust",
        "domain": "공압",
        "latex": r"F_{\mathrm{net}}=p_{\mathrm{drive}}A_{\mathrm{drive}}-p_{\mathrm{back}}A_{\mathrm{back}}-F_f-F_{\mathrm{ext}}",
        "sourceIds": ["SRC-PNEUMATIC-01", "SRC-PNEUMATIC-03"],
        "assumptions": [
            "backPressure defaults to 0 (gauge), the exhaust side open to atmosphere; backArea is needed only with a back pressure.",
            "Give driveArea and backArea, or boreDiameter with rodDiameter: for direction 'extend' (default) the drive side is the piston face πD²/4 and the back side the annulus π(D²−d²)/4, for 'retract' the other way round; the areas used are reported.",
        ],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "drivePressure": quantity_descriptor("pressure", "Pa", {"pressureReference": "gauge"}),
            "backPressure": quantity_descriptor(
                "pressure",
                "Pa",
                {"pressureReference": "gauge", "required": False, "default": literal_default(0)},
            ),
            "driveArea": quantity_descriptor("area", "m²", {"required": False}),
            "backArea": quantity_descriptor("area", "m²", {"required": False}),
            "boreDiameter": quantity_descriptor("length", "m", {"required": False}),
            "rodDiameter": quantity_descriptor("length", "m", {"required": False}),
            "direction": descriptor(
                "text", {"required": False, "allowedValues": list(_DIRECTIONS)}
            ),
            "frictionForce": quantity_descriptor("force", "N"),
            "externalResistingForce": quantity_descriptor(
                "force", "N", {"required": False, "default": literal_default(0)}
            ),
        },
        "outputs": {
            "driveAreaUsed": quantity_descriptor("area", "m²", {"required": False}),
            "backAreaUsed": quantity_descriptor("area", "m²", {"required": False}),
            "drivePressureForce": quantity_descriptor("force", "N"),
            "backPressureForce": quantity_descriptor("force", "N"),
            "netForce": quantity_descriptor("force", "N"),
        },
        "calculate": _net_force,
    }
)


# --- pneumatic.air-consumption.v2 --------------------------------------------------------


def _consumption_areas(
    inputs: dict[str, Any],
) -> tuple[float, float, list[dict[str, Any]], dict[str, Any]]:
    """(extend area, retract area, steps, outputs): the areas given, or from boreDiameter and
    rodDiameter (without the rod the retract area is the piston face, as for retractArea)."""
    has_areas = inputs.get("extendArea") is not None
    has_bore = inputs.get("boreDiameter") is not None
    if has_areas == has_bore:
        raise num.InputRangeError(
            "Give extendArea (and retractArea), or boreDiameter (and rodDiameter), one of them."
        )
    if has_areas:
        if inputs.get("rodDiameter") is not None:
            raise num.InputRangeError("rodDiameter goes with boreDiameter, not with extendArea.")
        extend = positive(qv(inputs, "extendArea", "area"), "extendArea")
        retract = (
            positive(qv(inputs, "retractArea", "area"), "retractArea")
            if inputs.get("retractArea") is not None
            else extend
        )
        return extend, retract, [], {}
    if inputs.get("retractArea") is not None:
        raise num.InputRangeError(
            "retractArea goes with extendArea; with boreDiameter give rodDiameter."
        )
    bore, rod = _bore_and_rod(inputs)
    extend = math.pi * bore**2 / 4
    retract = extend if rod is None else math.pi * (bore**2 - rod**2) / 4
    steps = [
        {"label": "extend area", "expression": "pi D^2 / 4", "value": extend, "unit": "m²"},
        {
            "label": "retract area",
            "expression": "pi D^2 / 4 (no rod given)" if rod is None else "pi (D^2 - d^2) / 4",
            "value": retract,
            "unit": "m²",
        },
    ]
    outputs = {
        "extendAreaUsed": q("area", extend, "mm²"),
        "retractAreaUsed": q("area", retract, "mm²"),
    }
    return extend, retract, steps, outputs


def _air_consumption(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    extend_area, retract_area, area_steps, area_outputs = _consumption_areas(inputs)
    stroke = positive(qv(inputs, "stroke", "length"), "stroke")
    gauge_pressure = pressure_qv(inputs, "workingGaugePressure", "gauge")
    cycles_per_second = (
        None
        if inputs.get("cyclesPerMinute") is None
        else positive(qv(inputs, "cyclesPerMinute", "frequency"), "cyclesPerMinute", True)
    )
    standard_pressure = (
        positive(
            pressure_qv(inputs, "standardAbsolutePressure", "absolute"), "standardAbsolutePressure"
        )
        if num.truthy(inputs.get("standardAbsolutePressure"))
        else 100000
    )
    ambient_pressure = (
        positive(
            pressure_qv(inputs, "ambientAbsolutePressure", "absolute"), "ambientAbsolutePressure"
        )
        if num.truthy(inputs.get("ambientAbsolutePressure"))
        else 101325
    )
    working_temperature = (
        positive(qv(inputs, "workingTemperature", "temperature"), "workingTemperature")
        if num.truthy(inputs.get("workingTemperature"))
        else 293.15
    )
    standard_temperature = (
        positive(qv(inputs, "standardTemperature", "temperature"), "standardTemperature")
        if num.truthy(inputs.get("standardTemperature"))
        else 293.15
    )
    dead_volume = (
        positive(qv(inputs, "deadVolume", "volume"), "deadVolume", True)
        if num.truthy(inputs.get("deadVolume"))
        else 0
    )
    absolute_pressure = absolute_pressure_from_gauge(gauge_pressure, ambient_pressure)
    if not num.is_finite(absolute_pressure) or absolute_pressure <= 0:
        raise num.InputRangeError(
            "The working absolute pressure must be finite and greater than 0."
        )
    state_factor = (
        absolute_pressure / standard_pressure * standard_temperature / working_temperature
    )
    extend_standard_volume = (extend_area * stroke + dead_volume / 2) * state_factor
    retract_standard_volume = (retract_area * stroke + dead_volume / 2) * state_factor
    standard_volume = extend_standard_volume + retract_standard_volume
    flow_output = (
        {}
        if cycles_per_second is None
        else {"standardFlow": q("standardFlow", standard_volume * cycles_per_second, "L(std)/min")}
    )
    return {
        "outputs": {
            **area_outputs,
            "extendStandardVolume": q("standardVolume", extend_standard_volume, "L(std)"),
            "retractStandardVolume": q("standardVolume", retract_standard_volume, "L(std)"),
            "standardVolumePerCycle": q("standardVolume", standard_volume, "L(std)"),
            **flow_output,
        },
        "calculation": {
            "numericExpression": (
                f"V_cycle,N = [({_s(extend_area)}+{_s(retract_area)})×{_s(stroke)}+{_s(dead_volume)}]"
                f"×({_s(absolute_pressure)}/{_s(standard_pressure)})"
                f"×({_s(standard_temperature)}/{_s(working_temperature)}) = {_s(standard_volume)} m³(std)"
            ),
            "steps": [
                *area_steps,
                {
                    "label": "absolute pressure",
                    "expression": "P_abs = P_g + P_amb",
                    "value": absolute_pressure,
                    "unit": "Pa",
                },  # noqa: E501
                {
                    "label": "state factor",
                    "expression": "P_abs/P_N × T_N/T_w",
                    "value": state_factor,
                    "unit": "1",
                },
                {
                    "label": "extend standard volume",
                    "expression": "(A_ext h + V_dead/2) state factor",
                    "value": extend_standard_volume,
                    "unit": "m³(std)",
                },  # noqa: E501
                {
                    "label": "retract standard volume",
                    "expression": "(A_ret h + V_dead/2) state factor",
                    "value": retract_standard_volume,
                    "unit": "m³(std)",
                },  # noqa: E501
                {
                    "label": "cycle standard volume",
                    "expression": "V_ext,N + V_ret,N",
                    "value": standard_volume,
                    "unit": "m³(std)",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "pneumatic.air-consumption.v2",
        "title": "복동 실린더 표준 공기 소비량",
        "titleEn": "Double-acting cylinder standard air consumption",
        "domain": "공압",
        "latex": r"V_N=V_w\frac{P_{\mathrm{abs}}}{P_N}\frac{T_N}{T_w}",
        "sourceIds": ["SRC-PNEUMATIC-01", "SRC-PNEUMATIC-02", "SRC-PNEUMATIC-05"],
        "assumptions": [
            "Uses an ideal gas and isothermal filling. Standard conditions and operating temperature are set as inputs or explicit default constants.",
            "deadVolume splits the additional volume per cycle equally between extension and retraction and converts all of it to the absolute working pressure state. Residual air and the initial pressure and exhaust conditions of the piping are not modelled.",  # noqa: E501
            "This may differ from actual supply consumption where residual air remains in piping and the like, so the meaning of this additional volume and the filling conditions must be reviewed separately.",  # noqa: E501
            "retractArea defaults to extendArea, which neglects the piston rod and so overestimates the retract consumption (on the safe side for supply sizing). For a single-rod cylinder, take retractArea = π(D²−d²)/4 from pneumatic.cylinder-areas.v2.",  # noqa: E501
            "Instead of the areas, give boreDiameter D and rodDiameter d: extendArea = πD²/4 and retractArea = π(D²−d²)/4, reported as extendAreaUsed and retractAreaUsed. Without rodDiameter the retract area is taken as πD²/4, as above.",
            "cyclesPerMinute is optional: without it the standard volumes per stroke and per cycle are given and standardFlow is left out.",
        ],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "extendArea": quantity_descriptor("area", "m²", {"required": False}),
            "boreDiameter": quantity_descriptor("length", "m", {"required": False}),
            "rodDiameter": quantity_descriptor("length", "m", {"required": False}),
            "retractArea": quantity_descriptor(
                "area", "m²", {"required": False, "default": {"kind": "copy", "from": "extendArea"}}
            ),
            "stroke": quantity_descriptor("length", "m"),
            "workingGaugePressure": quantity_descriptor(
                "pressure", "Pa", {"pressureReference": "gauge"}
            ),
            "cyclesPerMinute": quantity_descriptor("frequency", "Hz", {"required": False}),
            "standardAbsolutePressure": quantity_descriptor(
                "pressure",
                "Pa",
                {
                    "required": False,
                    "pressureReference": "absolute",
                    "default": literal_default(100000),
                },
            ),
            "ambientAbsolutePressure": quantity_descriptor(
                "pressure",
                "Pa",
                {
                    "required": False,
                    "pressureReference": "absolute",
                    "default": literal_default(101325),
                },
            ),
            "workingTemperature": quantity_descriptor(
                "temperature", "K", {"required": False, "default": literal_default(293.15)}
            ),  # noqa: E501
            "standardTemperature": quantity_descriptor(
                "temperature", "K", {"required": False, "default": literal_default(293.15)}
            ),  # noqa: E501
            "deadVolume": quantity_descriptor(
                "volume", "m³", {"required": False, "default": literal_default(0)}
            ),
        },
        "outputs": {
            "extendAreaUsed": quantity_descriptor("area", "m²", {"required": False}),
            "retractAreaUsed": quantity_descriptor("area", "m²", {"required": False}),
            "extendStandardVolume": quantity_descriptor("standardVolume", "m³(std)"),
            "retractStandardVolume": quantity_descriptor("standardVolume", "m³(std)"),
            "standardVolumePerCycle": quantity_descriptor("standardVolume", "m³(std)"),
            "standardFlow": quantity_descriptor("standardFlow", "m³(std)/s", {"required": False}),
        },
        "calculate": _air_consumption,
    }
)


# --- pneumatic.required-average-flow.v2 --------------------------------------------------


def _required_average_flow(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    volume = positive(qv(inputs, "standardVolume", "standardVolume"), "standardVolume", True)
    time = positive(qv(inputs, "targetMoveTime", "time"), "targetMoveTime")
    margin = positive(qv(inputs, "flowMargin", "ratio"), "flowMargin")
    flow = volume / time * margin
    return {
        "outputs": {"requiredStandardFlow": q("standardFlow", flow, "L(std)/min")},
        "calculation": {
            "numericExpression": f"Q_N = {_s(volume)}/{_s(time)}×{_s(margin)} = {_s(flow)} m³(std)/s",
            "steps": [
                {
                    "label": "required average standard flow",
                    "expression": "V_N / t × S_Q",
                    "value": flow,
                    "unit": "m³(std)/s",
                }
            ],  # noqa: E501
            "notes": [
                "이 값은 목표 시간을 만족하기 위한 평균 유량입니다. 실제 순간 속도는 아닙니다."
            ],
        },
    }


register_formula(
    {
        "id": "pneumatic.required-average-flow.v2",
        "title": "목표 이동시간 기반 평균 표준 유량",
        "titleEn": "Average standard flow rate for target stroke time",
        "domain": "공압",
        "latex": r"Q_{N,\mathrm{req}}=\frac{V_N}{t_m}S_Q",
        "sourceIds": ["SRC-PNEUMATIC-01", "SRC-PNEUMATIC-02", "SRC-PNEUMATIC-05"],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "standardVolume": quantity_descriptor("standardVolume", "m³(std)"),
            "targetMoveTime": quantity_descriptor("time", "s"),
            "flowMargin": quantity_descriptor("ratio", "1"),
        },
        "outputs": {"requiredStandardFlow": quantity_descriptor("standardFlow", "m³(std)/s")},
        "calculate": _required_average_flow,
    }
)


# --- pneumatic.iso6358-flow.v2 -----------------------------------------------------------


def _iso6358_flow(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    p1_mpa = pressure_qv(inputs, "upstreamGaugePressure", "gauge") / 1e6
    p2_mpa = pressure_qv(inputs, "downstreamGaugePressure", "gauge") / 1e6
    if p1_mpa + 0.1 <= 0 or p2_mpa + 0.1 <= 0:
        raise num.InputRangeError(
            "upstreamGaugePressure and downstreamGaugePressure must each be above 0 as absolute pressure."
        )
    if p2_mpa > p1_mpa:
        raise num.InputRangeError(
            "downstreamGaugePressure cannot exceed upstreamGaugePressure in this forward-flow formula."
        )
    conductance = positive(number(inputs, "sonicConductance"), "sonicConductance")
    b = positive(number(inputs, "criticalPressureRatio"), "criticalPressureRatio")
    if b >= 1:
        raise num.InputRangeError("criticalPressureRatio must be less than 1.")
    temperature_c = qv(inputs, "temperature", "temperature") - 273.15
    ratio = (p2_mpa + 0.1) / (p1_mpa + 0.1)
    flow_factor = (
        1 if ratio <= b else num.sqrt(num.nan_max(0, 1 - num.pow((ratio - b) / (1 - b), 2)))
    )
    q_dm3_min = (
        600
        * conductance
        * (p1_mpa + 0.1)
        * num.sqrt(num.div(293, 273 + temperature_c))
        * flow_factor
    )
    flow = q_dm3_min * 1e-3 / 60
    return {
        "outputs": {
            "standardFlow": q("standardFlow", flow, "dm³/min(ANR)"),
            "pressureRatio": q("ratio", ratio, "1"),
            "flowFactor": q("ratio", flow_factor, "1"),
        },
        "calculation": {
            "numericExpression": (
                f"Q = 600×{_s(conductance)}×({_s(p1_mpa)}+0.1)×sqrt(293/(273+{_s(temperature_c)}))"
                f"×{_s(flow_factor)} = {_s(q_dm3_min)} dm³/min(ANR)"
            ),
            "steps": [
                {
                    "label": "absolute pressure ratio",
                    "expression": "r = (P2+0.1)/(P1+0.1)",
                    "value": ratio,
                    "unit": "1",
                },  # noqa: E501
                {
                    "label": "flow factor",
                    "expression": "phi(r,b)",
                    "value": flow_factor,
                    "unit": "1",
                },
                {
                    "label": "standard flow",
                    "expression": "ISO 6358 C/b relation",
                    "value": q_dm3_min,
                    "unit": "dm³/min(ANR)",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "pneumatic.iso6358-flow.v2",
        "title": "ISO 6358 소닉 컨덕턴스 표준 유량",
        "titleEn": "ISO 6358 sonic conductance standard flow rate",
        "domain": "공압",
        "latex": r"Q=600C(P_1+0.1)\sqrt{\frac{293}{273+t}}\,\phi(r,b)",
        "sourceIds": ["SRC-STD-03", "SRC-PNEUMATIC-06"],
        "assumptions": [
            "P1 and P2 are gauge pressures in MPa.",
            "C is in dm³/(s·bar).",
            "The output is in dm³/min (ANR).",
        ],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "upstreamGaugePressure": quantity_descriptor(
                "pressure", "Pa", {"pressureReference": "gauge"}
            ),
            "downstreamGaugePressure": quantity_descriptor(
                "pressure", "Pa", {"pressureReference": "gauge"}
            ),
            "sonicConductance": number_descriptor(),
            "criticalPressureRatio": number_descriptor(),
            "temperature": quantity_descriptor("temperature", "K"),
        },
        "outputs": {
            "standardFlow": quantity_descriptor("standardFlow", "m³(std)/s"),
            "pressureRatio": quantity_descriptor("ratio", "1"),
            "flowFactor": quantity_descriptor("ratio", "1"),
        },
        "calculate": _iso6358_flow,
    }
)


# --- pneumatic.flow-speed-upper-bound.v2 -------------------------------------------------


def _flow_speed_upper_bound(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    standard_flow = positive(
        qv(inputs, "availableStandardFlow", "standardFlow"), "availableStandardFlow", True
    )
    area, area_steps, area_outputs = _area_or_bore(inputs, "effectiveArea")
    mean_gauge = pressure_qv(inputs, "meanChamberGaugePressure", "gauge")
    stroke = (
        None if inputs.get("stroke") is None else positive(qv(inputs, "stroke", "length"), "stroke")
    )
    standard_pressure = (
        positive(
            pressure_qv(inputs, "standardAbsolutePressure", "absolute"), "standardAbsolutePressure"
        )
        if num.truthy(inputs.get("standardAbsolutePressure"))
        else 100000
    )
    ambient_pressure = (
        positive(
            pressure_qv(inputs, "ambientAbsolutePressure", "absolute"), "ambientAbsolutePressure"
        )
        if num.truthy(inputs.get("ambientAbsolutePressure"))
        else 101325
    )
    chamber_temperature = (
        positive(qv(inputs, "chamberTemperature", "temperature"), "chamberTemperature")
        if num.truthy(inputs.get("chamberTemperature"))
        else 293.15
    )
    standard_temperature = (
        positive(qv(inputs, "standardTemperature", "temperature"), "standardTemperature")
        if num.truthy(inputs.get("standardTemperature"))
        else 293.15
    )
    mean_absolute = absolute_pressure_from_gauge(mean_gauge, ambient_pressure)
    if not num.is_finite(mean_absolute) or mean_absolute <= 0:
        raise num.InputRangeError(
            "The mean chamber absolute pressure must be finite and greater than 0."
        )
    working_flow = (
        standard_flow
        * standard_pressure
        / mean_absolute
        * chamber_temperature
        / standard_temperature
    )
    ideal_speed = working_flow / area
    time_outputs: dict[str, Any] = {}
    time_steps: list[dict[str, Any]] = []
    if stroke is not None:
        ideal_move_time = stroke / ideal_speed if ideal_speed > 0 else math.inf
        time_outputs["idealMoveTimeLowerBound"] = q(
            "time", ideal_move_time, "s", {"estimate": True}
        )
        time_steps.append(
            {
                "label": "ideal move time",
                "expression": "t = stroke/v",
                "value": ideal_move_time,
                "unit": "s",
            }
        )
    return {
        "outputs": {
            **area_outputs,
            "idealSpeedUpperBound": q("speed", ideal_speed, "mm/s", {"estimate": True}),
            **time_outputs,
            "workingVolumetricFlow": q("flow", working_flow, "L/min", {"estimate": True}),
        },
        "calculation": {
            "answerLevel": "indicative",
            "numericExpression": (
                f"v_ideal = [{_s(standard_flow)}×{_s(standard_pressure)}/({_s(mean_gauge)}+{_s(ambient_pressure)})"
                f"×{_s(chamber_temperature)}/{_s(standard_temperature)}]/{_s(area)} = {_s(ideal_speed)} m/s"
            ),
            "steps": [
                *area_steps,
                {
                    "label": "working volumetric flow",
                    "expression": "Q_w = Q_N P_N/P_m T_m/T_N",
                    "value": working_flow,
                    "unit": "m³/s",
                },  # noqa: E501
                {
                    "label": "ideal speed",
                    "expression": "v = Q_w/A",
                    "value": ideal_speed,
                    "unit": "m/s",
                },
                *time_steps,
            ],
            "notes": [
                "일정 챔버 상태를 가정한 이상 추정입니다. 출력 이름과 달리 실제 속도의 상한이나 실제 이동시간의 하한을 보장하지 않습니다."
            ],  # noqa: E501
        },
    }


register_formula(
    {
        "id": "pneumatic.flow-speed-upper-bound.v2",
        "title": "일정 챔버 상태를 가정한 실린더 이상 속도",
        "titleEn": "Ideal cylinder speed assuming constant chamber conditions",
        "domain": "공압",
        "summary": "A conditional ideal velocity obtained by converting the standard flow to volumetric flow at chamber conditions and dividing by the area.",
        "latex": r"Q_w=Q_N\frac{P_N}{P_m}\frac{T_m}{T_N},\quad v_{\mathrm{ideal}}=\frac{Q_w}{A},\quad t_{\mathrm{ideal}}=\frac{h}{v_{\mathrm{ideal}}}",  # noqa: E501
        "sourceIds": ["SRC-PNEUMATIC-02"],
        "assumptions": [
            "Quasi-steady state with constant chamber pressure and temperature; the volumetric flow of incoming gas corresponds to the change in piston volume.",
            "Expansion and storage of the compressed gas, exhaust-side pressure changes, piping dynamics, cushioning, friction and stick-slip are not included.",
            "Although the output names retain upper/lower, these results are not universal upper limits on actual speed or lower limits on travel time, and cannot on their own be used to accept or reject design requirements.",
            _BORE_ASSUMPTION.format(area="effectiveArea"),
            "stroke is optional: without it the ideal speed and working flow are given and idealMoveTimeLowerBound is left out.",
        ],  # noqa: E501
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "availableStandardFlow": quantity_descriptor("standardFlow", "m³(std)/s"),
            "effectiveArea": quantity_descriptor("area", "m²", {"required": False}),
            "boreDiameter": quantity_descriptor("length", "m", {"required": False}),
            "rodDiameter": quantity_descriptor("length", "m", {"required": False}),
            "direction": descriptor(
                "text", {"required": False, "allowedValues": list(_DIRECTIONS)}
            ),
            "meanChamberGaugePressure": quantity_descriptor(
                "pressure", "Pa", {"pressureReference": "gauge"}
            ),
            "stroke": quantity_descriptor("length", "m", {"required": False}),
            "standardAbsolutePressure": quantity_descriptor(
                "pressure",
                "Pa",
                {
                    "required": False,
                    "pressureReference": "absolute",
                    "default": literal_default(100000),
                },
            ),
            "ambientAbsolutePressure": quantity_descriptor(
                "pressure",
                "Pa",
                {
                    "required": False,
                    "pressureReference": "absolute",
                    "default": literal_default(101325),
                },
            ),
            "chamberTemperature": quantity_descriptor(
                "temperature", "K", {"required": False, "default": literal_default(293.15)}
            ),  # noqa: E501
            "standardTemperature": quantity_descriptor(
                "temperature", "K", {"required": False, "default": literal_default(293.15)}
            ),  # noqa: E501
        },
        "outputs": {
            "effectiveAreaUsed": quantity_descriptor("area", "m²", {"required": False}),
            "idealSpeedUpperBound": quantity_descriptor("speed", "m/s"),
            "idealMoveTimeLowerBound": quantity_descriptor(
                "time", "s", {"numericDomain": "finiteOrInfinity", "required": False}
            ),
            "workingVolumetricFlow": quantity_descriptor("flow", "m³/s"),
        },
        "calculate": _flow_speed_upper_bound,
    }
)


# --- pneumatic.rod-buckling.v1 -----------------------------------------------------------


def _rod_buckling(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    diameter = positive(qv(inputs, "rodDiameter", "length"), "rodDiameter")
    length = positive(qv(inputs, "unsupportedLength", "length"), "unsupportedLength")
    modulus = positive(qv(inputs, "elasticModulus", "stress"), "elasticModulus")
    k = positive(qv(inputs, "effectiveLengthFactor", "ratio"), "effectiveLengthFactor")
    safety = positive(qv(inputs, "safetyFactor", "ratio"), "safetyFactor")
    if safety < 1:
        raise num.InputRangeError("safetyFactor must be at least 1.")
    second_moment = math.pi * num.pow(diameter, 4) / 64
    allowable = num.div(
        num.pow(math.pi, 2) * modulus * second_moment, num.pow(k * length, 2) * safety
    )
    applied = abs(qv(inputs, "appliedCompressionLoad", "force"))
    margin = math.inf if applied == 0 else allowable / applied
    validation = validation_result(
        {
            "id": "cylinder-rod-buckling",
            "title": "실린더 로드 좌굴",
            "status": "pass" if margin >= 1.1 else "warning" if margin >= 1 else "fail",
            "margin": margin,
            "message": "좌굴 허용 하중 이내입니다."
            if margin >= 1
            else "로드 좌굴 위험이 있습니다.",
            "sourceIds": ["SRC-PNEUMATIC-01"],
        }
    )
    return {
        "outputs": {
            "allowableBucklingLoad": q("force", allowable, "N"),
            "validation": validation_list_value([validation]),
        },
        "validations": [validation],
    }


register_formula(
    {
        "id": "pneumatic.rod-buckling.v1",
        "title": "실린더 로드 오일러 좌굴",
        "titleEn": "Cylinder rod Euler buckling",
        "domain": "공압",
        "latex": r"F_{\mathrm{allow}}=\frac{\pi^2EI}{(KL)^2S},\quad I=\frac{\pi d^4}{64}",
        "sourceIds": ["SRC-PNEUMATIC-01"],
        "assumptions": [
            "The safety factor is at least 1. A value of 1 adds no margin to the ideal elastic buckling load and does not guarantee compliance with installation or design standards."
        ],  # noqa: E501
        "contract": _contract(CONTRACT_REQUIRES_REVIEW),
        "inputs": {
            "rodDiameter": quantity_descriptor("length", "m"),
            "unsupportedLength": quantity_descriptor("length", "m"),
            "elasticModulus": quantity_descriptor("stress", "Pa"),
            "effectiveLengthFactor": quantity_descriptor("ratio", "1"),
            "safetyFactor": quantity_descriptor("ratio", "1"),
            "appliedCompressionLoad": quantity_descriptor("force", "N"),
        },
        "outputs": {
            "allowableBucklingLoad": quantity_descriptor("force", "N"),
            "validation": validation_list_descriptor(),
        },
        "calculate": _rod_buckling,
    }
)


# --- pneumatic.kinetic-energy.v1 ---------------------------------------------------------


def _kinetic_energy(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    mass = positive(qv(inputs, "movingMass", "mass"), "movingMass", True)
    speed = qv(inputs, "speed", "speed")
    return {"outputs": {"kineticEnergy": q("energy", 0.5 * mass * num.pow(speed, 2), "J")}}


register_formula(
    {
        "id": "pneumatic.kinetic-energy.v1",
        "title": "실린더 이동부 운동 에너지",
        "titleEn": "Kinetic energy of cylinder moving parts",
        "domain": "공압",
        "latex": r"E_k=\frac{1}{2}mv^2",
        "sourceIds": ["SRC-PNEUMATIC-03", "SRC-SHOCK-01"],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "movingMass": quantity_descriptor("mass", "kg"),
            "speed": quantity_descriptor("speed", "m/s"),
        },
        "outputs": {"kineticEnergy": quantity_descriptor("energy", "J")},
        "calculate": _kinetic_energy,
    }
)
