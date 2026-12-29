"""Pumps and pipe lines beyond the pump power: the affinity laws for a speed change, an impeller
trim or a similar pump, specific speed, the net positive suction head available and the
water-hammer surge of a fast valve closure (Hicks, Handbook of Mechanical Engineering
Calculations, sections 7 and 8)."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value
from ..verification_pump_system import RECORDS
from .design_common import (
    STANDARD_GRAVITY,
    choice,
    contract,
    out,
    quantity,
    read,
    read_choice,
    result,
    shown,
    step,
    text_output,
)
from .helpers import pressure_qv, q, register_formula

RPM = 2 * math.pi / 60  # rad/s per rpm
GPM = 0.003785411784 / 60  # m³/s per US gpm
FOOT = 0.3048  # m
DIAMETER_LAWS = ["impeller-trim", "geometric-similarity"]


def _source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _pair(inputs: dict[str, Any], first: str, second: str) -> bool:
    given = [inputs.get(first) is not None, inputs.get(second) is not None]
    if given[0] != given[1]:
        raise num.InputRangeError(f"Give {first} and {second} together.")
    return given[0]


# --- fluid.pump-affinity.v1 ---------------------------------------------------------------


def _pump_affinity(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    has_speed = _pair(inputs, "referenceSpeed", "newSpeed")
    has_diameter = _pair(inputs, "referenceImpellerDiameter", "newImpellerDiameter")
    if not (has_speed or has_diameter):
        raise num.InputRangeError(
            "Give referenceSpeed and newSpeed, or referenceImpellerDiameter and newImpellerDiameter, or both."
        )
    kn = read(inputs, "newSpeed", "angularSpeed") / read(inputs, "referenceSpeed", "angularSpeed") if has_speed else 1.0  # fmt: skip
    outputs: dict[str, Any] = {"speedRatio": out("ratio", kn, "1")}
    steps = [step("speedRatio", "Kn = N2/N1", "ratio", kn, "1")]
    law = None
    kd = 1.0
    if has_diameter:
        if inputs.get("diameterLaw") is None:
            raise num.InputRangeError(
                "With impeller diameters give diameterLaw: 'impeller-trim' (same pump, trimmed "
                "impeller) or 'geometric-similarity' (a scaled, similar pump)."
            )
        law = read_choice(inputs, "diameterLaw", DIAMETER_LAWS)
        kd = read(inputs, "newImpellerDiameter", "length") / read(inputs, "referenceImpellerDiameter", "length")  # fmt: skip
        outputs["diameterRatio"] = out("ratio", kd, "1")
        steps.append(step("diameterRatio", "Kd = D2/D1", "ratio", kd, "1"))
    elif inputs.get("diameterLaw") is not None:
        raise num.InputRangeError("diameterLaw goes with the impeller diameters.")

    similar = law == "geometric-similarity"
    # Exponents of Kd for flow, head and power: trim 1, 2, 3; similar pumps 3, 2, 5. The book
    # prints Kn⁵ for power in the general form, but its worked example and the physics use Kn³.
    flow_d, head_d, power_d = (3, 2, 5) if similar else (1, 2, 3)
    scaled = {
        "Flow": ("referenceFlow", "flow", kd**flow_d * kn, "m³/h", f"Q2 = Q1·Kd^{flow_d}·Kn"),
        "Head": ("referenceHead", "length", kd**head_d * kn**2, "m", f"H2 = H1·Kd^{head_d}·Kn²"),
        "Power": ("referencePower", "power", kd**power_d * kn**3, "kW", f"P2 = P1·Kd^{power_d}·Kn³"),
        "NpshRequired": ("referenceNpshRequired", "length", kd**2 * kn**2, "m", "NPSHr2 = NPSHr1·Kd²·Kn²"),
    }  # fmt: skip
    if not any(inputs.get(name) is not None for name, *_ in scaled.values()):
        raise num.InputRangeError(
            "Give at least one of referenceFlow, referenceHead, referencePower and referenceNpshRequired."
        )
    if law == "impeller-trim" and inputs.get("referenceNpshRequired") is not None and kd != 1:
        raise num.InputRangeError(
            "The trim law does not predict the NPSHr of a trimmed impeller; take it from the "
            "pump curve, or leave referenceNpshRequired out."
        )
    parts = [f"Kn = {kn:.6g}" + ("" if law is None else f", Kd = {kd:.6g} ({law})")]
    for label, (name, kind, factor, unit, expression) in scaled.items():
        if inputs.get(name) is None:
            continue
        value = read(inputs, name, kind) * factor
        outputs[f"new{label}"] = out(kind, value, unit)
        steps.append(step(f"new{label}", expression, kind, value, unit))
        parts.append(f"{expression.split(' =')[0]} = {shown(kind, value, unit)}")
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "fluid.pump-affinity.v1",
        "keywords": [
            "상사법칙",
            "펌프 상사법칙",
            "친화법칙",
            "회전수 변경",
            "인버터",
            "임펠러 가공",
            "임펠러 트림",
            "유량",
            "양정",
            "축동력",
            "팬 상사법칙",
            "affinity laws",
            "pump affinity",
            "similarity laws",
            "speed change",
            "VFD",
            "impeller trim",
            "fan laws",
        ],
        "title": "펌프 상사법칙: 회전수·임펠러 지름 변화의 유량·양정·동력",
        "titleEn": "Pump affinity laws: flow, head and power at a new speed or impeller diameter",
        "domain": "유체",
        "summary": "Flow, head, power and NPSHr of a centrifugal pump (or fan) at a new speed, a trimmed impeller or a geometrically similar size, from one known operating point: Q2 = Q1·Kd^a·Kn, H2 = H1·Kd²·Kn², P2 = P1·Kd^b·Kn³, with Kn = N2/N1, Kd = D2/D1, a = 1 and b = 3 for an impeller trim and a = 3 and b = 5 for a similar pump.",
        "latex": r"Q_2=Q_1K_d^{a}K_n,\quad H_2=H_1K_d^2K_n^2,\quad P_2=P_1K_d^{b}K_n^3,\quad K_n=\frac{N_2}{N_1},\ K_d=\frac{D_2}{D_1}",
        "sourceIds": _source_ids("fluid.pump-affinity.v1"),
        "assumptions": [
            "Same liquid, viscosity effects negligible and efficiency nearly the same at both points; the scaled point is the corresponding point on the new pump curve, not the operating point on a system curve with static head.",
            "Give referenceSpeed and newSpeed for a speed change, referenceImpellerDiameter and newImpellerDiameter with diameterLaw for a diameter change, or both. Give any of referenceFlow, referenceHead, referencePower and referenceNpshRequired; each one given is scaled.",
            "diameterLaw 'impeller-trim' is the same pump with a cut-down impeller (Q ∝ D, H ∝ D², P ∝ D³), approximate and best for modest trims of low specific-speed pumps; it does not predict NPSHr. 'geometric-similarity' is a pump scaled in all dimensions (Q ∝ D³, H and NPSHr ∝ D², P ∝ D⁵).",
            "Power uses Kn³: the handbook prints Kn⁵ in its general form, but its own worked example and the physics use Kn³.",
        ],
        "contract": contract(),
        "inputs": {
            "referenceSpeed": quantity("angularSpeed", "rad/s", required=False),
            "newSpeed": quantity("angularSpeed", "rad/s", required=False),
            "referenceImpellerDiameter": quantity("length", "m", required=False),
            "newImpellerDiameter": quantity("length", "m", required=False),
            "diameterLaw": choice(DIAMETER_LAWS, required=False),
            "referenceFlow": quantity("flow", "m³/s", required=False),
            "referenceHead": quantity("length", "m", required=False),
            "referencePower": quantity("power", "W", required=False),
            "referenceNpshRequired": quantity("length", "m", required=False),
        },
        "outputs": {
            "speedRatio": quantity("ratio", "1"),
            "diameterRatio": quantity("ratio", "1", required=False),
            "newFlow": quantity("flow", "m³/s", required=False),
            "newHead": quantity("length", "m", required=False),
            "newPower": quantity("power", "W", required=False),
            "newNpshRequired": quantity("length", "m", required=False),
        },
        "calculate": _pump_affinity,
    }
)


# --- fluid.pump-specific-speed.v1 ---------------------------------------------------------


def _specific_speed(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    speed = read(inputs, "speed", "angularSpeed")
    flow = read(inputs, "flow", "flow")
    head = read(inputs, "head", "length")
    rpm, gpm, feet = speed / RPM, flow / GPM, head / FOOT
    us = rpm * math.sqrt(gpm) / feet**0.75
    metric = rpm * math.sqrt(flow) / head**0.75
    dimensionless = speed * math.sqrt(flow) / (STANDARD_GRAVITY * head) ** 0.75
    outputs: dict[str, Any] = {
        "specificSpeedUS": out("ratio", us, "1"),
        "specificSpeedMetric": out("ratio", metric, "1"),
        "specificSpeedDimensionless": out("ratio", dimensionless, "1"),
    }
    steps = [
        step("specificSpeedUS", "Ns = N·√Q/H^0.75 (rpm, gpm, ft)", "ratio", us, "1"),
        step("specificSpeedMetric", "nq = N·√Q/H^0.75 (rpm, m³/s, m)", "ratio", metric, "1"),
        step("specificSpeedDimensionless", "ω·√Q/(g·H)^0.75", "ratio", dimensionless, "1"),
    ]
    trace = f"Ns = {rpm:.6g} × √{gpm:.6g} / {feet:.6g}^0.75 = {us:.6g} (US units)"
    if inputs.get("npshRequired") is not None:
        npsh = read(inputs, "npshRequired", "length")
        suction_us = rpm * math.sqrt(gpm) / (npsh / FOOT) ** 0.75
        suction_metric = rpm * math.sqrt(flow) / npsh**0.75
        outputs["suctionSpecificSpeedUS"] = out("ratio", suction_us, "1")
        outputs["suctionSpecificSpeedMetric"] = out("ratio", suction_metric, "1")
        steps += [
            step(
                "suctionSpecificSpeedUS",
                "S = N·√Q/NPSHr^0.75 (rpm, gpm, ft)",
                "ratio",
                suction_us,
                "1",
            ),  # fmt: skip
            step(
                "suctionSpecificSpeedMetric",
                "S = N·√Q/NPSHr^0.75 (rpm, m³/s, m)",
                "ratio",
                suction_metric,
                "1",
            ),  # fmt: skip
        ]
        trace += f"; S = {suction_us:.6g}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fluid.pump-specific-speed.v1",
        "keywords": [
            "비속도",
            "비교회전도",
            "흡입 비속도",
            "펌프 형식",
            "임펠러 형식",
            "specific speed",
            "suction specific speed",
            "Ns",
            "nq",
            "pump type",
        ],
        "title": "펌프 비속도와 흡입 비속도 (Ns = N·√Q/H^0.75)",
        "titleEn": "Pump specific speed and suction specific speed",
        "domain": "유체",
        "summary": "Specific speed Ns = N·√Q/H^0.75 at the best-efficiency point, which classes the impeller type (radial, mixed or axial flow), in US customary units (rpm, gpm, ft), in metric units (rpm, m³/s, m) and dimensionless ω·√Q/(g·H)^0.75; with NPSHr, the suction specific speed S = N·√Q/NPSHr^0.75.",
        "latex": r"N_s=\frac{N\sqrt{Q}}{H^{0.75}},\quad S=\frac{N\sqrt{Q}}{\mathrm{NPSH_r}^{0.75}}",
        "sourceIds": _source_ids("fluid.pump-specific-speed.v1"),
        "assumptions": [
            "speed, flow and head are at the best-efficiency point. Give the flow per impeller eye (half the pump flow for a double-suction impeller) and the head per stage, as the classification charts expect.",
            "The US value Ns is about 51.6 times the metric nq (rpm, m³/s, m); the dimensionless value uses ω in rad/s and g = 9.80665 m/s².",
        ],
        "contract": contract(),
        "inputs": {
            "speed": quantity("angularSpeed", "rad/s"),
            "flow": quantity("flow", "m³/s"),
            "head": quantity("length", "m"),
            "npshRequired": quantity("length", "m", required=False),
        },
        "outputs": {
            "specificSpeedUS": quantity("ratio", "1"),
            "specificSpeedMetric": quantity("ratio", "1"),
            "specificSpeedDimensionless": quantity("ratio", "1"),
            "suctionSpecificSpeedUS": quantity("ratio", "1", required=False),
            "suctionSpecificSpeedMetric": quantity("ratio", "1", required=False),
        },
        "calculate": _specific_speed,
    }
)


# --- fluid.npsh-available.v1 --------------------------------------------------------------


def _npsh_available(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    surface = pressure_qv(inputs, "surfacePressure", "absolute")
    vapor = pressure_qv(inputs, "vaporPressure", "absolute")
    if surface <= 0 or vapor < 0:
        raise num.InputRangeError(
            "surfacePressure must be above 0 and vaporPressure at least 0 (absolute)."
        )
    density = read(inputs, "liquidDensity", "density")
    level = read(inputs, "liquidLevelAbovePump", "length", minimum="any")
    losses = [n for n in ("suctionHeadLoss", "suctionPressureLoss") if inputs.get(n) is not None]
    if len(losses) != 1:
        raise num.InputRangeError(
            "Give suctionHeadLoss (head of the liquid pumped) or suctionPressureLoss, one of them "
            "('0 m' if negligible)."
        )
    weight = density * STANDARD_GRAVITY
    if losses == ["suctionHeadLoss"]:
        loss = read(inputs, "suctionHeadLoss", "length", minimum="non-negative")
    else:
        pressure_loss = pressure_qv(inputs, "suctionPressureLoss", "differential")
        if pressure_loss < 0:
            raise num.InputRangeError("suctionPressureLoss must be at least 0.")
        loss = pressure_loss / weight
    surface_head = surface / weight
    vapor_head = vapor / weight
    npsh = surface_head + level - loss - vapor_head
    outputs: dict[str, Any] = {
        "surfacePressureHead": out("length", surface_head, "m"),
        "vaporPressureHead": out("length", vapor_head, "m"),
        "suctionLossHead": out("length", loss, "m"),
        "npshAvailable": out("length", npsh, "m"),
    }
    steps = [
        step("surfacePressureHead", "p_s/(ρ·g)", "length", surface_head, "m"),
        step("vaporPressureHead", "p_v/(ρ·g)", "length", vapor_head, "m"),
        step("suctionLossHead", "h_f (or Δp_f/(ρ·g))", "length", loss, "m"),
        step("npshAvailable", "NPSHa = p_s/(ρg) + z - h_f - p_v/(ρg)", "length", npsh, "m"),
    ]
    trace = (
        f"NPSHa = {shown('length', surface_head, 'm')} + {shown('length', level, 'm')} - "
        f"{shown('length', loss, 'm')} - {shown('length', vapor_head, 'm')} = "
        f"{shown('length', npsh, 'm')}"
    )
    if inputs.get("npshRequired") is not None:
        required = read(inputs, "npshRequired", "length")
        outputs["npshMargin"] = out("length", npsh - required, "m")
        outputs["npshRatio"] = out("ratio", npsh / required, "1")
        verdict = "above NPSHr" if npsh > required else "not above NPSHr: cavitation expected"
        outputs["npshVerdict"] = text_value(verdict)
        steps += [
            step("npshMargin", "NPSHa - NPSHr", "length", npsh - required, "m"),
            step("npshRatio", "NPSHa/NPSHr", "ratio", npsh / required, "1"),
        ]
        trace += f"; NPSHa/NPSHr = {npsh / required:.4g} ({verdict})"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fluid.npsh-available.v1",
        "keywords": [
            "유효흡입양정",
            "흡입양정",
            "NPSH",
            "NPSHa",
            "캐비테이션",
            "공동현상",
            "흡입 조건",
            "증기압",
            "흡상",
            "npsh available",
            "net positive suction head",
            "cavitation",
            "suction lift",
            "vapor pressure",
        ],
        "title": "유효흡입양정 NPSHa (흡입측 조건으로부터)",
        "titleEn": "Net positive suction head available from the suction conditions",
        "domain": "유체",
        "summary": "Net positive suction head available at the pump inlet, NPSHa = (p_surface - p_vapor)/(ρ·g) + z - h_loss: the absolute pressure on the liquid surface plus the static head of the liquid level above the pump centreline (negative for a suction lift), less the suction line loss and the vapor pressure, all as head of the liquid pumped; with NPSHr, the margin and the ratio NPSHa/NPSHr.",
        "latex": r"\mathrm{NPSH_a}=\frac{p_s-p_v}{\rho g}+z-h_f",
        "sourceIds": _source_ids("fluid.npsh-available.v1"),
        "assumptions": [
            "surfacePressure is the absolute pressure on the liquid surface (atmospheric for an open tank, the vessel pressure for a closed one) and vaporPressure the absolute vapor pressure of the liquid at the pumping temperature, from a property table; both are absolute.",
            "liquidLevelAbovePump is the height of the liquid surface above the pump centreline: positive for a flooded suction, negative for a suction lift. Take the lowest level the vessel reaches.",
            "Give the suction line and inlet loss as suctionHeadLoss in head of the liquid pumped, or as suctionPressureLoss, a differential pressure such as '12 kPa(d)', converted with the liquid density; a loss worked out for cold water in water-column units (inH₂O, mH₂O) is converted as a pressure, as the handbook does.",
            "Velocity head at the inlet and dissolved or entrained gas are not included. NPSHa must stay above the pump's NPSHr with a margin; the margin needed depends on the pump and the service and is not judged here.",
        ],
        "contract": contract(),
        "inputs": {
            "surfacePressure": {**quantity("pressure", "Pa"), "pressureReference": "absolute"},
            "vaporPressure": {**quantity("pressure", "Pa"), "pressureReference": "absolute"},
            "liquidDensity": quantity("density", "kg/m³"),
            "liquidLevelAbovePump": quantity("length", "m"),
            "suctionHeadLoss": quantity("length", "m", required=False),
            "suctionPressureLoss": {
                **quantity("pressure", "Pa", required=False),
                "pressureReference": "differential",
            },
            "npshRequired": quantity("length", "m", required=False),
        },
        "outputs": {
            "surfacePressureHead": quantity("length", "m"),
            "vaporPressureHead": quantity("length", "m"),
            "suctionLossHead": quantity("length", "m"),
            "npshAvailable": quantity("length", "m"),
            "npshMargin": quantity("length", "m", required=False),
            "npshRatio": quantity("ratio", "1", required=False),
            "npshVerdict": {**text_output(), "required": False},
        },
        "calculate": _npsh_available,
    }
)


# --- fluid.water-hammer-surge.v1 ----------------------------------------------------------

_REFERENCE_UNIT = {"absolute": "kPa(a)", "gauge": "kPa(g)", "differential": "kPa(d)", None: "kPa"}


def _water_hammer(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    density = read(inputs, "liquidDensity", "density")
    bulk = read(inputs, "bulkModulus", "stress")
    diameter = read(inputs, "innerDiameter", "length")
    velocities = [n for n in ("flowVelocity", "volumetricFlow") if inputs.get(n) is not None]
    if len(velocities) != 1:
        raise num.InputRangeError("Give flowVelocity or volumetricFlow, one of them.")
    if velocities == ["flowVelocity"]:
        velocity = read(inputs, "flowVelocity", "speed")
    else:
        velocity = read(inputs, "volumetricFlow", "flow") / (math.pi / 4 * diameter**2)
    elastic = _pair(inputs, "pipeElasticModulus", "wallThickness")
    if elastic:
        modulus = read(inputs, "pipeElasticModulus", "stress")
        wall = read(inputs, "wallThickness", "length")
        stretch = bulk * diameter / (modulus * wall)
        wall_note = "elastic pipe"
    else:
        stretch = 0.0
        wall_note = "rigid pipe (upper bound)"
    wave = math.sqrt(bulk / density / (1 + stretch))
    surge = density * wave * velocity
    outputs: dict[str, Any] = {
        "waveSpeed": out("speed", wave, "m/s"),
        "flowVelocity": out("speed", velocity, "m/s"),
        "surgePressure": q("pressure", surge, "kPa(d)", {"pressureReference": "differential"}),
    }
    steps = [
        step("waveSpeed", "a = √((K/ρ)/(1 + K·D/(E·t)))", "speed", wave, "m/s"),
        step("surgePressure", "Δp = ρ·a·V", "pressure", surge, "kPa"),
    ]
    if velocities == ["volumetricFlow"]:
        steps.insert(0, step("flowVelocity", "V = Q/(π·D²/4)", "speed", velocity, "m/s"))
    trace = (
        f"a = {shown('speed', wave, 'm/s')} ({wall_note}); Δp = ρ·a·V = "
        f"{shown('pressure', surge, 'kPa')}"
    )
    if inputs.get("pipeLength") is not None:
        length = read(inputs, "pipeLength", "length")
        round_trip = 2 * length / wave
        outputs["reflectionTime"] = out("time", round_trip, "ms")
        outputs["wavePeriod"] = out("time", 2 * round_trip, "ms")
        steps += [
            step("reflectionTime", "2L/a", "time", round_trip, "ms"),
            step("wavePeriod", "4L/a", "time", 2 * round_trip, "ms"),
        ]
        if inputs.get("closureTime") is not None:
            closure = read(inputs, "closureTime", "time")
            if closure <= round_trip:
                kind = "rapid: closure within 2L/a, the full surge Δp = ρ·a·V occurs"
            else:
                kind = "slow: closure longer than 2L/a, Δp = ρ·a·V is an upper bound"
            outputs["closureType"] = text_value(kind)
            trace += f"; T = {shown('time', closure, 'ms')} vs 2L/a = {shown('time', round_trip, 'ms')}: {kind.split(':')[0]}"  # fmt: skip
    elif inputs.get("closureTime") is not None:
        raise num.InputRangeError("closureTime needs pipeLength to compare it with 2L/a.")
    if inputs.get("initialPressure") is not None:
        initial = read(inputs, "initialPressure", "pressure", minimum="any")
        reference = inputs["initialPressure"].get("pressureReference")
        metadata = {} if reference is None else {"pressureReference": reference}
        outputs["maximumPressure"] = q("pressure", initial + surge, _REFERENCE_UNIT.get(reference, "kPa"), metadata)  # fmt: skip
        steps.append(step("maximumPressure", "p + Δp", "pressure", initial + surge, "kPa"))
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fluid.water-hammer-surge.v1",
        "keywords": [
            "수격",
            "수격작용",
            "워터해머",
            "서지압",
            "압력 서지",
            "밸브 급폐쇄",
            "압력파",
            "압력파 속도",
            "솔레노이드 밸브",
            "water hammer",
            "pressure surge",
            "surge pressure",
            "joukowsky",
            "valve closure",
            "wave speed",
            "hydraulic shock",
        ],
        "title": "수격 작용: 압력파 속도와 급폐쇄 서지압 (Δp = ρ·a·V)",
        "titleEn": "Water hammer: pressure wave speed and Joukowsky surge pressure",
        "domain": "유체",
        "summary": "Pressure surge when a valve at the end of a liquid line closes quickly: the pressure wave speed in the elastic pipe a = √((K/ρ)/(1 + K·D/(E·t))), the round-trip time 2L/a and period 4L/a, the Joukowsky surge Δp = ρ·a·V for a closure within 2L/a, whether a given closure time is rapid or slow, and the peak pressure from the line pressure before closure.",
        "latex": r"a=\sqrt{\frac{K/\rho}{1+\frac{K D}{E t}}},\quad \Delta p=\rho\,a\,V,\quad T_c=\frac{2L}{a}",
        "sourceIds": _source_ids("fluid.water-hammer-surge.v1"),
        "assumptions": [
            "A single uniform pipe, liquid-filled, with the flow brought from V to rest by the valve; friction, column separation and trapped air are not included.",
            "bulkModulus K is the liquid's (about 2.2 GPa for water, 1.4 to 1.8 GPa for mineral oils); pipeElasticModulus E and wallThickness t give the pipe-wall stretch for a thin wall. Without them the pipe is taken as rigid, which gives the largest wave speed and surge.",
            "Give flowVelocity, or volumetricFlow with the inner diameter. pipeLength L is the distance from the valve to the reservoir or the first open end where the wave reflects.",
            "With closureTime, a closure within 2L/a is rapid and the full surge occurs; a slower closure gives less, and the Joukowsky value is then an upper bound only.",
            "initialPressure is the pressure just upstream of the valve before closure, in any reference; maximumPressure adds the surge to it in the same reference.",
        ],
        "contract": contract(),
        "inputs": {
            "liquidDensity": quantity("density", "kg/m³"),
            "bulkModulus": quantity("stress", "Pa"),
            "innerDiameter": quantity("length", "m"),
            "pipeElasticModulus": quantity("stress", "Pa", required=False),
            "wallThickness": quantity("length", "m", required=False),
            "flowVelocity": quantity("speed", "m/s", required=False),
            "volumetricFlow": quantity("flow", "m³/s", required=False),
            "pipeLength": quantity("length", "m", required=False),
            "closureTime": quantity("time", "s", required=False),
            "initialPressure": quantity("pressure", "Pa", required=False),
        },
        "outputs": {
            "waveSpeed": quantity("speed", "m/s"),
            "flowVelocity": quantity("speed", "m/s"),
            "surgePressure": {**quantity("pressure", "Pa"), "pressureReference": "differential"},
            "reflectionTime": quantity("time", "s", required=False),
            "wavePeriod": quantity("time", "s", required=False),
            "closureType": {**text_output(), "required": False},
            "maximumPressure": quantity("pressure", "Pa", required=False),
        },
        "calculate": _water_hammer,
    }
)
