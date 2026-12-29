"""Servo torque envelope, ball screw envelopes and inverse payload (port of ``formulas/inverse.js``)."""

from __future__ import annotations

import functools
import math
from typing import Any

from .. import numeric as num
from ..values import number_value, text_value
from .confirmed_scalar import confirmation_gate
from .design_common import acceleration_from_time, acceleration_step
from .helpers import G0, positive, q, qv, register_formula, text

CONTRACT_SCHEMA_VERSION = "fa.calc.graph-port-contract.v1"
_s = num.number_text


def literal(value: Any) -> dict[str, Any]:
    return {"kind": "literal", "value": value}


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


CONTRACT_COMPLETE = {
    "schemaVersion": CONTRACT_SCHEMA_VERSION,
    "status": "complete",
    "inputGroups": [],
}
CURVE_MODE_VALUES = ["constant-power-above-rated", "constant-torque-to-max"]
REGION_VALUES = [
    "constant-power-estimate",
    "constant-torque",
    "constant-torque-extended",
    "over-speed",
]
SPEED_LIMITING_SOURCE_VALUES = [
    "motor-maximum-speed",
    "ball-screw-critical-speed",
    "ball-screw-dn-limit",
    "ball-screw-catalog-limit",
    "coupling-maximum-speed",
    "gearbox-maximum-input-speed",
]
AXIAL_LOAD_LIMITING_SOURCE_VALUES = [
    "static-load-rating",
    "required-life",
    "buckling",
    "material-stress",
]
INVERSE_PAYLOAD_LIMITING_SOURCE_VALUES = ["motor-torque", "ball-screw-axial-load"]


def _contract(base: dict[str, Any]) -> dict[str, Any]:
    return {**base, "inputGroups": list(base["inputGroups"])}


def speed_rpm(angular_speed: float) -> float:
    return abs(angular_speed) * 60 / (2 * math.pi)


def _compare_by_value(left: dict[str, Any], right: dict[str, Any]) -> int:
    # (left, right) => left.value - right.value; a NaN difference counts as equal.
    difference = left["value"] - right["value"]
    if difference != difference or difference == 0:
        return 0
    return -1 if difference < 0 else 1


def _sorted_limits(limits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(limits, key=functools.cmp_to_key(_compare_by_value))


# --- servo.estimated-torque-envelope.v2 --------------------------------------------------


def _estimated_torque_envelope(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    operating = abs(qv(inputs, "operatingSpeed", "angularSpeed"))
    # Either torque alone is enough for its own available torque; the other is left out.
    has_rated = inputs.get("ratedTorque") is not None
    has_peak = inputs.get("peakTorque") is not None
    if not has_rated and not has_peak:
        raise num.InputRangeError(
            "Give ratedTorque (for the continuous torque), peakTorque (for the peak torque), "
            "or both."
        )
    rated_torque = positive(qv(inputs, "ratedTorque", "torque"), "ratedTorque") if has_rated else 0
    peak_torque = positive(qv(inputs, "peakTorque", "torque"), "peakTorque") if has_peak else 0
    rated_speed = positive(qv(inputs, "ratedSpeed", "angularSpeed"), "ratedSpeed")
    maximum_speed = positive(qv(inputs, "maximumSpeed", "angularSpeed"), "maximumSpeed")
    if has_rated and has_peak and peak_torque < rated_torque:
        raise num.InputRangeError("peakTorque must be at least ratedTorque.")
    if maximum_speed < rated_speed:
        raise num.InputRangeError("maximumSpeed must be at least ratedSpeed.")
    mode = text(inputs, "curveMode", "constant-power-above-rated")
    if mode not in ("constant-power-above-rated", "constant-torque-to-max"):
        raise num.InputRangeError(f"Unsupported torque curve approximation: {mode}")
    factor: float = 0
    region = "over-speed"
    if operating <= maximum_speed:
        if mode == "constant-torque-to-max" or operating <= rated_speed:
            factor = 1
            region = "constant-torque" if operating <= rated_speed else "constant-torque-extended"
        else:
            factor = rated_speed / num.nan_max(operating, rated_speed)
            region = "constant-power-estimate"
    continuous = rated_torque * factor
    peak = peak_torque * factor
    outputs: dict[str, Any] = {}
    expression = f"n={_s(speed_rpm(operating))} rpm, factor={_s(factor)}"
    steps = [
        {
            "label": "speed factor",
            "expression": "min(1, n_rated/n), n <= n_max"
            if mode == "constant-power-above-rated"
            else "1, n <= n_max",  # noqa: E501
            "value": factor,
            "unit": "1",
        }
    ]
    if has_rated:
        outputs["continuousAvailableTorque"] = q("torque", continuous, "N·m", {"estimate": True})
        expression += f", T_cont={_s(rated_torque)}×{_s(factor)}={_s(continuous)} N·m"
        steps.append(
            {
                "label": "continuous available torque",
                "expression": "T_rated × factor",
                "value": continuous,
                "unit": "N·m",
            }
        )
    if has_peak:
        outputs["peakAvailableTorque"] = q("torque", peak, "N·m", {"estimate": True})
        expression += f", T_peak={_s(peak_torque)}×{_s(factor)}={_s(peak)} N·m"
        steps.append(
            {
                "label": "peak available torque",
                "expression": "T_peak × factor",
                "value": peak,
                "unit": "N·m",
            }
        )
    outputs["speedFactor"] = q("ratio", factor, "1", {"estimate": True})
    outputs["region"] = text_value(region)
    return {
        "outputs": outputs,
        "calculation": {
            "answerLevel": "indicative",
            "numericExpression": expression,
            "steps": steps,
            "notes": ["Manufacturer torque-speed curve required for release-level validation."],
        },
    }


register_formula(
    {
        "id": "servo.estimated-torque-envelope.v2",
        "title": "제공 곡선 부재 시 서보 토크 상한 근사",
        "titleEn": "Approximate servo torque limit without supplied torque curves",
        "domain": "서보",
        "summary": "Constant torque below the rated speed and constant power are assumed only when no supplied curve is available. The result is an approximation for preliminary comparison.",
        "latex": r"T(n)=\begin{cases}T_0,&n\le n_r\\T_0\frac{n_r}{n},&n_r<n\le n_{\mathrm{max}}\\0,&n>n_{\mathrm{max}}\end{cases}",
        "sourceIds": ["SRC-MOTOR-01", "SRC-MOTOR-02"],
        "assumptions": [
            "Preliminary estimation model for use when no supplied torque-speed curve is provided.",
            "The input torque is maintained up to the rated speed, and the region above the rated speed is approximated as constant power.",
            "The final selection must be re-verified against the continuous and peak operating regions of the supplied torque-speed curve.",
            "ratedTorque and peakTorque are each optional, but at least one is needed: continuousAvailableTorque needs ratedTorque and peakAvailableTorque needs peakTorque; the one without its torque is left out.",
        ],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "operatingSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "ratedTorque": quantity_descriptor("torque", "N·m", {"required": False}),
            "peakTorque": quantity_descriptor("torque", "N·m", {"required": False}),
            "ratedSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "maximumSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "curveMode": text_descriptor(
                {
                    "required": False,
                    "default": literal("constant-power-above-rated"),
                    "allowedValues": list(CURVE_MODE_VALUES),
                }
            ),  # noqa: E501
        },
        "outputs": {
            "continuousAvailableTorque": quantity_descriptor("torque", "N·m", {"required": False}),
            "peakAvailableTorque": quantity_descriptor("torque", "N·m", {"required": False}),
            "speedFactor": quantity_descriptor("ratio", "1"),
            "region": text_descriptor({"allowedValues": list(REGION_VALUES)}),
        },
        "calculate": _estimated_torque_envelope,
    }
)


# --- ballscrew.speed-envelope.v1 ---------------------------------------------------------

SCREW_SPEED_LIMITS = (
    ("ball-screw-critical-speed", "criticalSpeed"),
    ("ball-screw-dn-limit", "dnLimitedSpeed"),
    ("ball-screw-catalog-limit", "catalogMaximumSpeed"),
)


def _speed_envelope(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    lead = positive(qv(inputs, "lead", "length"), "lead")
    ratio = positive(qv(inputs, "gearRatio", "ratio"), "gearRatio")
    limits = [
        {
            "id": "motor-maximum-speed",
            "value": qv(inputs, "motorMaximumSpeed", "angularSpeed") / ratio,
        },
    ]
    # The screw's own limits are optional: a limit not given is not checked, and is named
    # in limitsNotChecked so the result is not read as checked against it.
    not_checked = []
    for limit_id, name in SCREW_SPEED_LIMITS:
        if inputs.get(name) is None:
            not_checked.append(limit_id)
        else:
            limits.append({"id": limit_id, "value": qv(inputs, name, "angularSpeed")})
    if num.truthy(inputs.get("couplingMaximumSpeed")):
        limits.append(
            {
                "id": "coupling-maximum-speed",
                "value": qv(inputs, "couplingMaximumSpeed", "angularSpeed"),
            }
        )
    if num.truthy(inputs.get("gearboxMaximumInputSpeed")):
        limits.append(
            {
                "id": "gearbox-maximum-input-speed",
                "value": qv(inputs, "gearboxMaximumInputSpeed", "angularSpeed") / ratio,
            }
        )
    for limit in limits:
        positive(limit["value"], limit["id"])
    limiting = _sorted_limits(limits)[0]
    screw_speed = limiting["value"]
    motor_speed = screw_speed * ratio
    linear_speed = lead * screw_speed / (2 * math.pi)
    limit_text = ", ".join(f"{item['id']}:{_s(speed_rpm(item['value']))} rpm" for item in limits)
    outputs = {
        "maximumScrewSpeed": q("angularSpeed", screw_speed, "r/min"),
        "maximumMotorSpeed": q("angularSpeed", motor_speed, "r/min"),
        "maximumLinearSpeed": q("speed", linear_speed, "mm/s"),
        "limitingSource": text_value(limiting["id"]),
    }
    if not_checked:
        outputs["limitsNotChecked"] = text_value(", ".join(not_checked))
    return {
        "outputs": outputs,
        "calculation": {
            "numericExpression": (
                f"n_s,max=min({limit_text})={_s(speed_rpm(screw_speed))} rpm; "
                f"v_max={_s(lead)}×{_s(screw_speed)}/(2π)={_s(linear_speed)} m/s"
            ),
            "steps": [
                {
                    "label": "maximum screw speed",
                    "expression": "minimum of all screw-side speed limits",
                    "value": speed_rpm(screw_speed),
                    "unit": "r/min",
                },  # noqa: E501
                {
                    "label": "maximum linear speed",
                    "expression": "lead × screw angular speed / 2π",
                    "value": linear_speed,
                    "unit": "m/s",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "ballscrew.speed-envelope.v1",
        "title": "볼스크류축 최대 회전수·이송속도",
        "titleEn": "Ball screw shaft maximum rotational speed and feed speed",
        "domain": "볼스크류",
        "summary": "Applies the smallest of the motor, critical speed, DN, catalogue, coupling and gearbox rotational speed limits.",
        "latex": r"n_{s,\mathrm{max}}=\min\left(\frac{n_{m,\mathrm{max}}}{i},n_{\mathrm{cr}},n_{\mathrm{DN}},n_{\mathrm{cat}},n_c,\frac{n_{g,\mathrm{in}}}{i}\right),\quad v_{\mathrm{max}}=\frac{P_h n_{s,\mathrm{max}}}{60}",  # noqa: E501
        "sourceIds": ["SRC-BALLSCREW-02", "SRC-MOTOR-02", "SRC-GEARBOX-01", "SRC-COUPLING-01"],
        "assumptions": [
            "The reduction ratio i is motor rotational speed / screw rotational speed.",
            "The coupling is assumed to be located on the screw shaft.",
            "criticalSpeed, dnLimitedSpeed and catalogMaximumSpeed are optional: a screw limit left out is not checked, the maximum speeds then follow from the limits given (at least the motor), and limitsNotChecked names the limits left out.",  # noqa: E501
            "gearRatio i (motor speed / screw speed) defaults to 1, a screw driven directly or through a coupling.",
        ],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "lead": quantity_descriptor("length", "m"),
            "gearRatio": quantity_descriptor(
                "ratio", "1", {"required": False, "default": literal(1)}
            ),
            "motorMaximumSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "criticalSpeed": quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
            "dnLimitedSpeed": quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
            "catalogMaximumSpeed": quantity_descriptor(
                "angularSpeed", "rad/s", {"required": False}
            ),
            "couplingMaximumSpeed": quantity_descriptor(
                "angularSpeed", "rad/s", {"required": False}
            ),
            "gearboxMaximumInputSpeed": quantity_descriptor(
                "angularSpeed", "rad/s", {"required": False}
            ),
        },
        "outputs": {
            "maximumScrewSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "maximumMotorSpeed": quantity_descriptor("angularSpeed", "rad/s"),
            "maximumLinearSpeed": quantity_descriptor("speed", "m/s"),
            "limitingSource": text_descriptor(
                {"allowedValues": list(SPEED_LIMITING_SOURCE_VALUES)}
            ),
            "limitsNotChecked": text_descriptor({"required": False}),
        },
        "calculate": _speed_envelope,
    }
)


# --- ballscrew.allowable-axial-load-envelope.v1 ------------------------------------------


_CONSTANT_AXIAL_LOAD = (
    "The axial load and speed are constant over the required life, so one load can be "
    "compared with allowableAxialLoad; for a varying load compare the cycle-equivalent mean "
    "load with lifeAllowableLoad instead."
)


def _allowable_axial_load_envelope(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    dynamic_rating = positive(qv(inputs, "dynamicLoadRating", "force"), "dynamicLoadRating")
    static_rating = positive(qv(inputs, "staticLoadRating", "force"), "staticLoadRating")
    static_safety = positive(
        qv(inputs, "requiredStaticSafetyFactor", "ratio"), "requiredStaticSafetyFactor"
    )
    load_factor = positive(qv(inputs, "loadFactor", "ratio"), "loadFactor")
    if load_factor < 1:
        raise num.InputRangeError("loadFactor must be at least 1.")
    speed = abs(qv(inputs, "operatingSpeed", "angularSpeed"))
    life_seconds = positive(qv(inputs, "requiredLife", "time"), "requiredLife")
    buckling = positive(qv(inputs, "allowableBucklingLoad", "force"), "allowableBucklingLoad")
    material = positive(qv(inputs, "allowableMaterialLoad", "force"), "allowableMaterialLoad")
    static_allowable = static_rating / static_safety
    total_revolutions = speed / (2 * math.pi) * life_seconds
    life_allowable = (
        num.div(dynamic_rating, load_factor * num.cbrt(total_revolutions / 1e6))
        if total_revolutions > 0
        else math.inf
    )
    limits = [
        {"id": "static-load-rating", "value": static_allowable},
        {"id": "required-life", "value": life_allowable},
        {"id": "buckling", "value": buckling},
        {"id": "material-stress", "value": material},
    ]
    limiting = _sorted_limits(limits)[0]
    return {
        "outputs": {
            "staticAllowableLoad": q("force", static_allowable, "N"),
            "lifeAllowableLoad": q("force", life_allowable, "N"),
            "allowableAxialLoad": q("force", limiting["value"], "N"),
            "limitingSource": text_value(limiting["id"]),
        },
        "calculation": {
            "numericExpression": (
                f"F_static={_s(static_rating)}/{_s(static_safety)}={_s(static_allowable)} N; "
                f"N_life={_s(total_revolutions)} rev; F_life={_s(life_allowable)} N; "
                f"F_allow={_s(limiting['value'])} N"
            ),
            "steps": [
                {
                    "label": "static allowable load",
                    "expression": "C0a / fs",
                    "value": static_allowable,
                    "unit": "N",
                },
                {
                    "label": "required life revolutions",
                    "expression": "omega/(2π) × life seconds",
                    "value": total_revolutions,
                    "unit": "rev",
                },  # noqa: E501
                {
                    "label": "life allowable load",
                    "expression": "Ca / (fw × cbrt(L10/1e6))",
                    "value": life_allowable,
                    "unit": "N",
                },  # noqa: E501
                {
                    "label": "allowable axial load",
                    "expression": "min(static, life, buckling, material)",
                    "value": limiting["value"],
                    "unit": "N",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    confirmation_gate(
        {
            "id": "ballscrew.allowable-axial-load-envelope.v1",
            "title": "볼스크류 허용 축하중 운전영역",
            "titleEn": "Ball screw allowable axial load envelope",
            "domain": "볼스크류",
            "summary": "Calculates the smallest axial load among the static safety factor, rated life, buckling and material allowable load limits.",
            "latex": r"F_{\mathrm{life}}=\frac{C_a}{f_w\left(\frac{60nL_h}{10^6}\right)^{1/3}},\quad F_{\mathrm{allow}}=\min\left(\frac{C_{0a}}{f_s},F_{\mathrm{life}},P_1,P_2\right)",  # noqa: E501
            "sourceIds": ["SRC-BALLSCREW-01", "SRC-BALLSCREW-04", "SRC-BALLSCREW-05"],
            "assumptions": [
                "Speed and axial load are equivalent values that are constant over the required life.",
                "The life equation is on an L10 basis.",
                "F_life here means the required life is met 'when this value is the cycle-equivalent mean axial load (Fam)'. For real cycles in which the load varies by segment or changes sign on reciprocation, first obtain Fam with ballscrew.equivalent-mean-load.v2 and compare it with this upper limit (the denominator is the total cycle travel distance).",  # noqa: E501
                "Comparing a single load value against allowableAxialLoad checks all the limits together only when that value is a constant axial load. For varying loads, compare Fam with lifeAllowableLoad, and compare the maximum static load and maximum compressive load separately against the static rating and the buckling and material limits.",  # noqa: E501
                "loadFactor(f_w) is at least 1 and follows the same convention as the ball screw life equation. A value of 1 adds no correction for operating loads.",
            ],
            "contract": _contract(CONTRACT_COMPLETE),
            "inputs": {
                "dynamicLoadRating": quantity_descriptor("force", "N"),
                "staticLoadRating": quantity_descriptor("force", "N"),
                "requiredStaticSafetyFactor": quantity_descriptor("ratio", "1"),
                "loadFactor": quantity_descriptor("ratio", "1"),
                "operatingSpeed": quantity_descriptor("angularSpeed", "rad/s"),
                "requiredLife": quantity_descriptor("time", "s"),
                "allowableBucklingLoad": quantity_descriptor("force", "N"),
                "allowableMaterialLoad": quantity_descriptor("force", "N"),
            },
            "outputs": {
                "staticAllowableLoad": quantity_descriptor("force", "N"),
                "lifeAllowableLoad": quantity_descriptor(
                    "force", "N", {"numericDomain": "finiteOrInfinity"}
                ),
                "allowableAxialLoad": quantity_descriptor("force", "N"),
                "limitingSource": text_descriptor(
                    {"allowedValues": list(AXIAL_LOAD_LIMITING_SOURCE_VALUES)}
                ),
            },
            "calculate": _allowable_axial_load_envelope,
        },
        "constantAxialLoadConfirmed",
        _CONSTANT_AXIAL_LOAD,
    )
)


# --- ballscrew.inverse-payload.v1 --------------------------------------------------------


def _inverse_payload(inputs: dict[str, Any], context: Any = None) -> dict[str, Any]:
    available_torque = positive(
        qv(inputs, "availableMotorTorque", "torque"), "availableMotorTorque", True
    )
    additional_inertia = (
        positive(
            qv(inputs, "additionalMotorSideInertia", "inertia"), "additionalMotorSideInertia", True
        )
        if num.truthy(inputs.get("additionalMotorSideInertia"))
        else 0
    )
    lead = positive(qv(inputs, "lead", "length"), "lead")
    screw_efficiency = positive(qv(inputs, "screwEfficiency", "ratio"), "screwEfficiency")
    gear_ratio = (
        positive(qv(inputs, "gearRatio", "ratio"), "gearRatio")
        if inputs.get("gearRatio") is not None
        else 1.0
    )
    gear_efficiency = (
        positive(qv(inputs, "gearEfficiency", "ratio"), "gearEfficiency")
        if inputs.get("gearEfficiency") is not None
        else 1.0
    )
    if screw_efficiency > 1 or gear_efficiency > 1:
        raise num.InputRangeError("efficiency must be at most 1.")
    preload_torque = (
        positive(qv(inputs, "preloadTorque", "torque"), "preloadTorque", True)
        if num.truthy(inputs.get("preloadTorque"))
        else 0
    )
    external_force = (
        positive(qv(inputs, "externalResistanceForce", "force"), "externalResistanceForce", True)
        if num.truthy(inputs.get("externalResistanceForce"))
        else 0
    )
    incline = qv(inputs, "incline", "angle") if inputs.get("incline") is not None else 0.0
    if incline < 0 or incline > math.pi / 2 + 1e-12:
        raise num.InputRangeError("incline must be between 0 and 90 degrees.")
    if inputs.get("frictionCoefficient") is not None:
        friction = positive(qv(inputs, "frictionCoefficient", "ratio"), "frictionCoefficient", True)
    elif abs(num.cos(incline)) > 1e-9:
        raise num.InputRangeError(
            "frictionCoefficient is needed unless the axis is vertical (incline 90°)."
        )
    else:
        friction = 0.0
    speeds = [n for n in ("linearSpeed", "motorAngularSpeed") if inputs.get(n) is not None]
    if len(speeds) > 1:
        raise num.InputRangeError("Give linearSpeed or motorAngularSpeed, not both.")
    top_speed = None
    if speeds == ["linearSpeed"]:
        top_speed = positive(qv(inputs, "linearSpeed", "speed"), "linearSpeed", True)
    elif speeds == ["motorAngularSpeed"]:
        motor_speed = positive(
            qv(inputs, "motorAngularSpeed", "angularSpeed"), "motorAngularSpeed", True
        )
        top_speed = motor_speed / gear_ratio * lead / (2 * math.pi)
    acceleration, derived = acceleration_from_time(
        inputs,
        "acceleration",
        top_speed,
        "linearSpeed, or motorAngularSpeed with the lead and gearRatio",
        required=False,
    )
    if acceleration is None:
        acceleration = 0.0  # neither acceleration nor accelerationTime: constant speed
    # The rotor and screw inertias only multiply the angular acceleration.
    inertias = {}
    for name in ("motorInertia", "screwInertia"):
        if inputs.get(name) is not None:
            inertias[name] = positive(qv(inputs, name, "inertia"), name, True)
        elif acceleration != 0:
            raise num.InputRangeError(
                f"{name} is needed when the axis accelerates; give it, or leave out "
                "acceleration and accelerationTime for constant speed."
            )
        else:
            inertias[name] = 0.0
    motor_inertia, screw_inertia = inertias["motorInertia"], inertias["screwInertia"]
    allowable_axial_load = positive(
        qv(inputs, "allowableAxialLoad", "force"), "allowableAxialLoad", True
    )

    resistance_force_per_mass = G0 * (num.sin(incline) + friction * num.cos(incline))
    screw_angular_acceleration = 2 * math.pi * acceleration / lead
    motor_angular_acceleration = screw_angular_acceleration * gear_ratio
    fixed_screw_torque = (
        external_force * lead / (2 * math.pi * screw_efficiency)
        + preload_torque
        + screw_inertia * screw_angular_acceleration
    )
    fixed_motor_torque = (
        num.div(fixed_screw_torque, gear_ratio * gear_efficiency)
        + (motor_inertia + additional_inertia) * motor_angular_acceleration
    )
    # The acceleration term is the reflected inertia m(Ph/2π)²·α, not divided by the screw
    # efficiency, as in the THK and Oriental Motor sizing equations.
    torque_per_mass = num.div(
        resistance_force_per_mass * lead / (2 * math.pi * screw_efficiency)
        + acceleration * lead / (2 * math.pi),
        gear_ratio * gear_efficiency,
    )
    axial_force_per_mass = resistance_force_per_mass + acceleration

    if torque_per_mass > 0:
        torque_limited_mass = num.nan_max(
            0, (available_torque - fixed_motor_torque) / torque_per_mass
        )
    else:
        torque_limited_mass = math.inf if available_torque >= fixed_motor_torque else 0
    if axial_force_per_mass > 0:
        axial_load_limited_mass = num.nan_max(
            0, (allowable_axial_load - external_force) / axial_force_per_mass
        )
    else:
        axial_load_limited_mass = math.inf if allowable_axial_load >= external_force else 0
    maximum_payload_mass = num.nan_min(torque_limited_mass, axial_load_limited_mass)
    limiting_source = (
        "motor-torque"
        if torque_limited_mass <= axial_load_limited_mass
        else "ball-screw-axial-load"
    )
    derived_outputs = {}
    derived_steps = []
    if derived:
        if top_speed is not None and speeds == ["motorAngularSpeed"]:
            derived_outputs["linearSpeed"] = q("speed", top_speed, "mm/s")
        derived_outputs["acceleration"] = q("acceleration", acceleration, "m/s²")
        derived_steps.append(acceleration_step("acceleration", acceleration))
    return {
        "outputs": {
            **derived_outputs,
            "torqueLimitedMass": q("mass", torque_limited_mass, "kg"),
            "axialLoadLimitedMass": q("mass", axial_load_limited_mass, "kg"),
            "maximumPayloadMass": q("mass", maximum_payload_mass, "kg"),
            "fixedMotorTorque": q("torque", fixed_motor_torque, "N·m"),
            "torquePerMass": number_value(torque_per_mass, {"unit": "N·m/kg"}),
            "axialForcePerMass": number_value(axial_force_per_mass, {"unit": "N/kg"}),
            "limitingSource": text_value(limiting_source),
        },
        "calculation": {
            "numericExpression": (
                f"T_fixed={_s(fixed_motor_torque)} N·m; T_per_mass={_s(torque_per_mass)} N·m/kg; "
                f"m_torque={_s(torque_limited_mass)} kg; F_per_mass={_s(axial_force_per_mass)} N/kg; "
                f"m_axial={_s(axial_load_limited_mass)} kg; m_max={_s(maximum_payload_mass)} kg"
            ),
            "steps": [
                *derived_steps,
                {
                    "label": "resistance force per mass",
                    "expression": "g(sin(theta)+mu cos(theta))",
                    "value": resistance_force_per_mass,
                    "unit": "N/kg",
                },  # noqa: E501
                {
                    "label": "fixed motor torque",
                    "expression": "fixed screw torque/(i eta_g) + motor-side inertia alpha_m",
                    "value": fixed_motor_torque,
                    "unit": "N·m",
                },  # noqa: E501
                {
                    "label": "motor torque per moving mass",
                    "expression": "resistance and linear acceleration torque per kg",
                    "value": torque_per_mass,
                    "unit": "N·m/kg",
                },  # noqa: E501
                {
                    "label": "torque-limited mass",
                    "expression": "(T_available-T_fixed)/T_per_mass",
                    "value": torque_limited_mass,
                    "unit": "kg",
                },  # noqa: E501
                {
                    "label": "axial-load-limited mass",
                    "expression": "(F_allow-F_external)/(F_resistance/kg+a)",
                    "value": axial_load_limited_mass,
                    "unit": "kg",
                },  # noqa: E501
                {
                    "label": "maximum payload mass",
                    "expression": "min(torque-limited, axial-load-limited)",
                    "value": maximum_payload_mass,
                    "unit": "kg",
                },  # noqa: E501
            ],
        },
    }


register_formula(
    {
        "id": "ballscrew.inverse-payload.v1",
        "title": "모터 토크·볼스크류 제약 기반 최대 적재량",
        "titleEn": "Maximum payload from motor torque and ball screw limits",
        "domain": "볼스크류",
        "summary": "Back-calculates the maximum moving mass at the specified speed and acceleration from the available motor torque and the allowable axial load of the ball screw.",
        "latex": r"m_{\mathrm{max}}=\min\left(\frac{T_{\mathrm{avail}}-T_{\mathrm{fixed}}}{T_m},\frac{F_{\mathrm{allow}}-F_{\mathrm{ext}}}{g(\sin\theta+\mu\cos\theta)+a}\right),\quad T_m=\frac{P_h}{2\pi\,i\,\eta_g}\left[\frac{g(\sin\theta+\mu\cos\theta)}{\eta_s}+a\right]",  # noqa: E501
        "sourceIds": ["SRC-BALLSCREW-03", "SRC-MOTOR-01", "SRC-MOTOR-02", "SRC-GEARBOX-01"],
        "assumptions": [
            "The positive direction of travel is an incline of 0–90 degrees measured upward from horizontal.",
            "Guide resistance is approximated with a Coulomb friction coefficient.",
            "The inertia torque of the moving mass and the resisting load torque are each included only once.",
            "Screw efficiency η_s is applied only to the resisting force; the acceleration term is added without efficiency as the reflected inertia m(P_h/2π)²α, as in the THK and Oriental Motor selection equations. The payload can come out up to 1/η_s times larger than via the path that enters accelerationForce into ballscrew.load-torque.v2 (where η_s is also applied to the acceleration force).",
            "The reduction ratio i is motor rotational speed / screw rotational speed.",
            "gearRatio and gearEfficiency default to 1, a screw driven directly or through a coupling.",
            "frictionCoefficient is needed unless the axis is vertical (incline 90°), where the guide carries no normal load.",
            "Instead of acceleration, give accelerationTime with the top speed, as linearSpeed or as motorAngularSpeed (v = n/i·Ph): a = v/t, constant from rest to the top speed, reported as acceleration.",
            "Without acceleration or accelerationTime the axis moves at constant speed: the acceleration is taken as 0, and motorInertia and screwInertia, which only multiply the angular acceleration, are not needed. incline defaults to 0 (a horizontal axis).",
        ],
        "contract": _contract(CONTRACT_COMPLETE),
        "inputs": {
            "availableMotorTorque": quantity_descriptor("torque", "N·m"),
            "motorInertia": quantity_descriptor("inertia", "kg·m²", {"required": False}),
            "screwInertia": quantity_descriptor("inertia", "kg·m²", {"required": False}),
            "additionalMotorSideInertia": quantity_descriptor(
                "inertia", "kg·m²", {"required": False, "default": literal(0)}
            ),  # noqa: E501
            "lead": quantity_descriptor("length", "m"),
            "screwEfficiency": quantity_descriptor("ratio", "1"),
            "gearRatio": quantity_descriptor(
                "ratio", "1", {"required": False, "default": literal(1)}
            ),
            "gearEfficiency": quantity_descriptor(
                "ratio", "1", {"required": False, "default": literal(1)}
            ),
            "preloadTorque": quantity_descriptor(
                "torque", "N·m", {"required": False, "default": literal(0)}
            ),
            "externalResistanceForce": quantity_descriptor(
                "force", "N", {"required": False, "default": literal(0)}
            ),
            "incline": quantity_descriptor(
                "angle", "rad", {"required": False, "default": literal(0)}
            ),
            "frictionCoefficient": quantity_descriptor("ratio", "1", {"required": False}),
            "acceleration": quantity_descriptor("acceleration", "m/s²", {"required": False}),
            "accelerationTime": quantity_descriptor("time", "s", {"required": False}),
            "linearSpeed": quantity_descriptor("speed", "m/s", {"required": False}),
            "motorAngularSpeed": quantity_descriptor("angularSpeed", "rad/s", {"required": False}),
            "allowableAxialLoad": quantity_descriptor("force", "N"),
        },
        "outputs": {
            "linearSpeed": quantity_descriptor("speed", "m/s", {"required": False}),
            "acceleration": quantity_descriptor("acceleration", "m/s²", {"required": False}),
            "torqueLimitedMass": quantity_descriptor(
                "mass", "kg", {"numericDomain": "finiteOrInfinity"}
            ),
            "axialLoadLimitedMass": quantity_descriptor(
                "mass", "kg", {"numericDomain": "finiteOrInfinity"}
            ),
            "maximumPayloadMass": quantity_descriptor(
                "mass", "kg", {"numericDomain": "finiteOrInfinity"}
            ),
            "fixedMotorTorque": quantity_descriptor("torque", "N·m"),
            "torquePerMass": descriptor("number"),
            "axialForcePerMass": descriptor("number"),
            "limitingSource": text_descriptor(
                {"allowedValues": list(INVERSE_PAYLOAD_LIMITING_SOURCE_VALUES)}
            ),
        },
        "calculate": _inverse_payload,
    }
)
