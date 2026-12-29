"""Machining: cutting speed and spindle speed, feed rate and cutting time; cutting force, power
and torque from the Kienzle specific cutting force or the handbook's unit power; Taylor tool
life and the economic cutting speed; theoretical turning roughness. Material and tool data
(kc1, mc, power constants, Taylor constants) are inputs, never embedded tables."""

from __future__ import annotations

import math
from typing import Any

from .. import numeric as num
from ..values import text_value
from ..verification_machining import RECORDS
from .design_common import (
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
from .helpers import register_formula

MM = 1e-3
MINUTE = 60.0
KW_PER_CM3_S = 1e9  # 1 kW/(cm³/s) = 1 J/mm³ = 1e9 J/m³
HP = 745.6998715822702  # mechanical horsepower, W
HP_PER_IN3_MIN = HP * MINUTE / 0.0254**3  # 1 hp/(in³/min) in J/m³
DOMAIN = "가공"


def _source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _given(inputs: dict[str, Any], *names: str) -> list[str]:
    return [name for name in names if inputs.get(name) is not None]


def _whole(inputs: dict[str, Any], name: str) -> int:
    value = read(inputs, name, "count")
    if value != int(value):
        raise num.InputRangeError(f"{name} must be a whole number of at least 1.")
    return int(value)


def _rev_per_s(omega: float) -> float:
    return omega / (2 * math.pi)


def _speeds(
    inputs: dict[str, Any],
    diameter: float | None,
    *,
    diameter_name: str,
    required: bool,
) -> tuple[float | None, float | None]:
    """(V in m/s, ω in rad/s) from cuttingSpeed or spindleSpeed; the other one needs the
    diameter (V = ω·D/2). Either may stay None when the diameter is missing."""
    given = _given(inputs, "cuttingSpeed", "spindleSpeed")
    if len(given) == 2:
        raise num.InputRangeError("Give cuttingSpeed or spindleSpeed, not both.")
    if not given:
        if required:
            raise num.InputRangeError("Give cuttingSpeed or spindleSpeed.")
        return None, None
    if given == ["cuttingSpeed"]:
        speed = read(inputs, "cuttingSpeed", "speed")
        return speed, None if diameter is None else 2 * speed / diameter
    omega = read(inputs, "spindleSpeed", "angularSpeed")
    if diameter is None:
        raise num.InputRangeError(
            f"spindleSpeed needs {diameter_name} to give the cutting speed V = π·D·N."
        )
    return omega * diameter / 2, omega


def _optional_efficiency(inputs: dict[str, Any]) -> float | None:
    if inputs.get("machineEfficiency") is None:
        return None
    value = read(inputs, "machineEfficiency", "ratio")
    if value > 1:
        raise num.InputRangeError("machineEfficiency must be above 0 and at most 1.")
    return value


def _entering_angle(inputs: dict[str, Any]) -> float:
    if inputs.get("enteringAngle") is None:
        return math.pi / 2
    kappa = read(inputs, "enteringAngle", "angle")
    if kappa >= math.pi:
        raise num.InputRangeError("enteringAngle must be above 0° and below 180°.")
    return kappa


def _kienzle(inputs: dict[str, Any], thickness: float) -> tuple[float, float, float]:
    """(kc, rake factor, rake angle in degrees): kc = kc1·(1/h)^mc·(1 − γ0/100), h in mm."""
    kc1 = read(inputs, "specificCuttingForce", "stress")
    mc = read(inputs, "kienzleExponent", "ratio")
    if mc >= 1:
        raise num.InputRangeError(
            "kienzleExponent mc must be above 0 and below 1 (typically 0.2 to 0.3)."
        )
    rake = 0.0
    if inputs.get("rakeAngle") is not None:
        rake = math.degrees(read(inputs, "rakeAngle", "angle", minimum="any"))
    factor = 1 - rake / 100
    if not -30 <= rake <= 30:
        raise num.InputRangeError("rakeAngle must be between -30° and 30°.")
    return kc1 * (1 / (thickness / MM)) ** mc * factor, factor, rake


def _kienzle_inputs() -> dict[str, Any]:
    return {
        "specificCuttingForce": quantity("stress", "Pa"),
        "kienzleExponent": quantity("ratio", "1"),
        "rakeAngle": quantity("angle", "rad", required=False),
        "enteringAngle": quantity("angle", "rad", required=False),
    }


KIENZLE_ASSUMPTIONS = [
    "specificCuttingForce is kc1, the specific cutting force for a chip 1 mm thick, and kienzleExponent is mc, both for the work material, from a tool maker's table (for example kc1 1500 N/mm² and mc 0.25 for a plain carbon steel). kc = kc1·(1 mm/h)^mc·(1 − γ0/100), with γ0 the rake angle in degrees; without rakeAngle the correction factor is 1 (0° rake, the reference of the tables).",
    "The Kienzle fit holds for a chip thickness of roughly 0.05 to 1 mm. Tool wear can raise the force and power by 10 to 30 %; machineEfficiency (0.5 to 0.8 is usual) gives the motor power Pc/η only when given.",
]


# --- machining.cutting-speed.v1 -----------------------------------------------------------


def _feed_per_rev(inputs: dict[str, Any]) -> tuple[float | None, str]:
    given = _given(inputs, "feedPerRevolution", "feedPerTooth")
    if len(given) == 2:
        raise num.InputRangeError("Give feedPerRevolution or feedPerTooth, not both.")
    if given == ["feedPerRevolution"]:
        if inputs.get("numberOfTeeth") is not None:
            raise num.InputRangeError("numberOfTeeth goes with feedPerTooth.")
        return read(inputs, "feedPerRevolution", "length"), "f"
    if given == ["feedPerTooth"]:
        if inputs.get("numberOfTeeth") is None:
            raise num.InputRangeError("feedPerTooth needs numberOfTeeth (f = fz·z).")
        teeth = _whole(inputs, "numberOfTeeth")
        return read(inputs, "feedPerTooth", "length") * teeth, f"f = fz·z (z = {teeth})"
    if inputs.get("numberOfTeeth") is not None:
        raise num.InputRangeError("numberOfTeeth goes with feedPerTooth.")
    return None, ""


def _cutting_speed(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    diameter = read(inputs, "diameter", "length")
    speed, omega = _speeds(inputs, diameter, diameter_name="diameter", required=True)
    assert speed is not None and omega is not None
    outputs: dict[str, Any] = {
        "spindleSpeed": out("angularSpeed", omega, "rpm"),
        "cuttingSpeed": out("speed", speed, "m/min"),
    }
    steps = [
        step("spindleSpeed", "N = 1000·V/(π·D)", "angularSpeed", omega, "rpm"),
        step("cuttingSpeed", "V = π·D·N/1000", "speed", speed, "m/min"),
    ]
    parts = [
        f"D {shown('length', diameter, 'mm')}: N = {shown('angularSpeed', omega, 'rpm')}, "
        f"V = {shown('speed', speed, 'm/min')}"
    ]
    feed, feed_note = _feed_per_rev(inputs)
    time = None
    if feed is not None:
        rate = feed * _rev_per_s(omega)
        outputs["feedPerRevolution"] = out("length", feed, "mm")
        outputs["feedRate"] = out("speed", rate, "mm/min")
        steps += [
            step("feedPerRevolution", feed_note, "length", feed, "mm"),
            step("feedRate", "FR = f·N", "speed", rate, "mm/min"),
        ]
        parts.append(f"FR = {shown('speed', rate, 'mm/min')}")
        if inputs.get("cutLength") is not None:
            length = read(inputs, "cutLength", "length")
            time = length / rate
            outputs["cuttingTime"] = out("time", time, "min")
            steps.append(step("cuttingTime", "tc = Dist/FR", "time", time, "min"))
            parts.append(f"tc = {shown('time', time, 'min')}")
    elif inputs.get("cutLength") is not None:
        raise num.InputRangeError(
            "cutLength needs the feed: give feedPerRevolution, or feedPerTooth with numberOfTeeth."
        )
    if inputs.get("toolLife") is not None:
        if time is None:
            raise num.InputRangeError(
                "toolLife needs the cutting time per part: give cutLength and the feed."
            )
        life = read(inputs, "toolLife", "time")
        parts_count = math.floor(life / time + 1e-9)
        outputs["partsPerToolLife"] = out("count", parts_count, "1")
        steps.append(
            step("partsPerToolLife", "Nch = T/tc (whole parts)", "count", parts_count, "1")
        )
        parts.append(f"Nch = {parts_count}")
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "machining.cutting-speed.v1",
        "keywords": [
            "절삭속도",
            "주축 회전수",
            "주축 속도",
            "회전수",
            "이송속도",
            "이송",
            "날당 이송",
            "회전당 이송",
            "가공시간",
            "절삭시간",
            "공구 수명",
            "선반",
            "밀링",
            "드릴",
            "cutting speed",
            "surface speed",
            "sfm",
            "spindle speed",
            "rpm",
            "feed rate",
            "feed per tooth",
            "machining time",
            "cycle time",
            "turning",
            "milling",
            "drilling",
        ],
        "title": "절삭속도·주축 회전수·이송속도·가공시간",
        "titleEn": "Cutting speed, spindle speed, feed rate and machining time",
        "domain": DOMAIN,
        "summary": "Spindle speed from the cutting speed (or back) for a workpiece or tool diameter, N = 1000·V/(π·D); the feed rate from the feed per revolution, or per tooth times the number of teeth, FR = f·N; the cutting time for a cut length, tc = L/FR; and the whole number of parts a tool edge lasts, T/tc. For turning, milling, drilling and reaming.",
        "latex": r"N=\frac{1000\,V}{\pi D},\quad F_R=f\,N=f_z\,z\,N,\quad t_c=\frac{L}{F_R},\quad N_{ch}=\frac{T}{t_c}",
        "sourceIds": _source_ids("machining.cutting-speed.v1"),
        "assumptions": [
            "diameter is the workpiece diameter for turning and boring, and the tool diameter for milling, drilling and reaming. Give cuttingSpeed or spindleSpeed; the other one is computed.",
            "The feed is feedPerRevolution (turning, drilling), or feedPerTooth with numberOfTeeth for a milling cutter (f = fz·z). The feed rate and the cutting time need it.",
            "cutLength is the path of the feed motion including approach and overrun; the cutting time excludes rapid, idle and tool change time. For facing at constant spindle speed use a mean diameter.",
            "toolLife (from tool data or the Taylor relation) gives the whole number of parts before a tool change, rounded down.",
        ],
        "contract": contract(),
        "inputs": {
            "diameter": quantity("length", "m"),
            "cuttingSpeed": quantity("speed", "m/s", required=False),
            "spindleSpeed": quantity("angularSpeed", "rad/s", required=False),
            "feedPerRevolution": quantity("length", "m", required=False),
            "feedPerTooth": quantity("length", "m", required=False),
            "numberOfTeeth": quantity("count", "1", required=False),
            "cutLength": quantity("length", "m", required=False),
            "toolLife": quantity("time", "s", required=False),
        },
        "outputs": {
            "spindleSpeed": quantity("angularSpeed", "rad/s"),
            "cuttingSpeed": quantity("speed", "m/s"),
            "feedPerRevolution": quantity("length", "m", required=False),
            "feedRate": quantity("speed", "m/s", required=False),
            "cuttingTime": quantity("time", "s", required=False),
            "partsPerToolLife": quantity("count", "1", required=False),
        },
        "calculate": _cutting_speed,
    }
)


# --- shared power outputs ------------------------------------------------------------------


def _power_outputs(
    outputs: dict[str, Any],
    steps: list[dict[str, Any]],
    parts: list[str],
    power: float,
    omega: float | None,
    efficiency: float | None,
    power_expr: str,
) -> None:
    outputs["cuttingPower"] = out("power", power, "kW")
    steps.append(step("cuttingPower", power_expr, "power", power, "kW"))
    parts.append(f"Pc = {shown('power', power, 'kW')}")
    if omega is not None:
        torque = power / omega
        outputs["spindleTorque"] = out("torque", torque, "N·m")
        steps.append(step("spindleTorque", "Mc = Pc/ω", "torque", torque, "N·m"))
        parts.append(f"Mc = {shown('torque', torque, 'N·m')}")
    if efficiency is not None:
        outputs["motorPower"] = out("power", power / efficiency, "kW")
        steps.append(step("motorPower", "Pm = Pc/η", "power", power / efficiency, "kW"))


# --- machining.turning-cutting-force.v1 -------------------------------------------------------


def _turning_force(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    depth = read(inputs, "depthOfCut", "length")
    feed = read(inputs, "feedPerRevolution", "length")
    kappa = _entering_angle(inputs)
    thickness = feed * math.sin(kappa)
    kc, factor, rake = _kienzle(inputs, thickness)
    force = kc * depth * feed
    diameter = (
        None
        if inputs.get("workpieceDiameter") is None
        else read(inputs, "workpieceDiameter", "length")
    )
    speed, omega = _speeds(inputs, diameter, diameter_name="workpieceDiameter", required=False)
    efficiency = _optional_efficiency(inputs)
    if efficiency is not None and speed is None:
        raise num.InputRangeError("machineEfficiency needs cuttingSpeed or spindleSpeed.")
    outputs: dict[str, Any] = {
        "chipThickness": out("length", thickness, "mm"),
        "specificCuttingForce": out("stress", kc, "N/mm²"),
        "cuttingForce": out("force", force, "N"),
    }
    steps = [
        step("chipThickness", "h = fn·sin κ", "length", thickness, "mm"),
        step(
            "specificCuttingForce",
            f"kc = kc1·(1/h)^mc·(1 − γ0/100), γ0 = {rake:g}°",
            "stress",
            kc,
            "N/mm²",
        ),
        step("cuttingForce", "Fc = kc·ap·fn", "force", force, "N"),
    ]
    parts = [
        f"h = {shown('length', thickness, 'mm')}, kc = {shown('stress', kc, 'N/mm²')} "
        f"(rake factor {factor:g}), Fc = {shown('force', force, 'N')}"
    ]
    if diameter is not None:
        torque = force * diameter / 2
        outputs["spindleTorque"] = out("torque", torque, "N·m")
        steps.append(step("spindleTorque", "Mc = Fc·D/2", "torque", torque, "N·m"))
        parts.append(f"Mc = {shown('torque', torque, 'N·m')}")
    if speed is not None:
        removal = speed * depth * feed
        power = force * speed
        if omega is not None:
            outputs["spindleSpeed"] = out("angularSpeed", omega, "rpm")
            steps.append(step("spindleSpeed", "N = 1000·Vc/(π·D)", "angularSpeed", omega, "rpm"))
        outputs["materialRemovalRate"] = out("flow", removal, "mL/min")
        steps.append(step("materialRemovalRate", "Q = Vc·ap·fn", "flow", removal, "mL/min"))
        _power_outputs(outputs, steps, parts, power, None, efficiency, "Pc = Vc·ap·fn·kc")
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "machining.turning-cutting-force.v1",
        "keywords": [
            "절삭력",
            "주분력",
            "비절삭저항",
            "비절삭력",
            "절삭동력",
            "소요동력",
            "주축 동력",
            "주축 토크",
            "선반",
            "선삭",
            "킨츨레",
            "칩 두께",
            "절삭 깊이",
            "금속 제거율",
            "cutting force",
            "specific cutting force",
            "kc1",
            "kienzle",
            "cutting power",
            "spindle power",
            "turning",
            "lathe",
            "depth of cut",
            "metal removal rate",
            "mrr",
        ],
        "title": "선삭 절삭력·절삭동력·토크 (킨츨레 비절삭저항)",
        "titleEn": "Turning cutting force, power and torque (Kienzle specific cutting force)",
        "domain": DOMAIN,
        "summary": "Main cutting force of a turning or boring cut from the Kienzle specific cutting force, kc = kc1·(1/h)^mc·(1 − γ0/100) with the chip thickness h = fn·sin κ, Fc = kc·ap·fn; with the cutting speed, the metal removal rate Q = Vc·ap·fn and the cutting power Pc = Fc·Vc; with the workpiece diameter, the spindle torque Fc·D/2 and the spindle speed; with the machine efficiency, the motor power.",
        "latex": r"k_c=k_{c1}\left(\frac{1}{h}\right)^{m_c}\left(1-\frac{\gamma_0}{100}\right),\ h=f_n\sin\kappa,\quad F_c=k_c a_p f_n,\quad P_c=F_c V_c",
        "sourceIds": _source_ids("machining.turning-cutting-force.v1"),
        "assumptions": [
            *KIENZLE_ASSUMPTIONS,
            "enteringAngle κ is the tool's entering (approach) angle measured from the feed direction; without it 90° is used (h = fn). The chip cross-section ap·fn does not depend on κ.",
            "workpieceDiameter is the diameter at the cut: the torque is Fc·D/2 and it turns cuttingSpeed into a spindle speed (or spindleSpeed into a cutting speed).",
        ],
        "contract": contract(),
        "inputs": {
            **_kienzle_inputs(),
            "depthOfCut": quantity("length", "m"),
            "feedPerRevolution": quantity("length", "m"),
            "cuttingSpeed": quantity("speed", "m/s", required=False),
            "spindleSpeed": quantity("angularSpeed", "rad/s", required=False),
            "workpieceDiameter": quantity("length", "m", required=False),
            "machineEfficiency": quantity("ratio", "1", required=False),
        },
        "outputs": {
            "chipThickness": quantity("length", "m"),
            "specificCuttingForce": quantity("stress", "Pa"),
            "cuttingForce": quantity("force", "N"),
            "spindleTorque": quantity("torque", "N·m", required=False),
            "spindleSpeed": quantity("angularSpeed", "rad/s", required=False),
            "materialRemovalRate": quantity("flow", "m³/s", required=False),
            "cuttingPower": quantity("power", "W", required=False),
            "motorPower": quantity("power", "W", required=False),
        },
        "calculate": _turning_force,
    }
)


# --- machining.milling-cutting-force.v1 -------------------------------------------------------


def _milling_force(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    diameter = read(inputs, "cutterDiameter", "length")
    teeth = _whole(inputs, "numberOfTeeth")
    feed_tooth = read(inputs, "feedPerTooth", "length")
    axial = read(inputs, "axialDepthOfCut", "length")
    radial = read(inputs, "radialWidthOfCut", "length")
    if radial > diameter * (1 + 1e-12):
        raise num.InputRangeError("radialWidthOfCut must not exceed cutterDiameter.")
    ratio = min(radial / diameter, 1.0)
    position = (
        "centred"
        if inputs.get("cutterPosition") is None
        else read_choice(inputs, "cutterPosition", ["centred", "side"])
    )
    phi = 2 * math.asin(ratio) if position == "centred" else math.acos(1 - 2 * ratio)
    phi_deg = math.degrees(phi)
    kappa = _entering_angle(inputs)
    thickness = math.sin(kappa) * (360 / math.pi) * feed_tooth * radial / (phi_deg * diameter)
    kc, factor, rake = _kienzle(inputs, thickness)
    in_cut = teeth * phi_deg / 360
    force = in_cut * kc * axial / math.sin(kappa) * thickness
    speed, omega = _speeds(inputs, diameter, diameter_name="cutterDiameter", required=False)
    efficiency = _optional_efficiency(inputs)
    if efficiency is not None and speed is None:
        raise num.InputRangeError("machineEfficiency needs cuttingSpeed or spindleSpeed.")
    outputs: dict[str, Any] = {
        "engagementAngle": out("angle", phi, "deg"),
        "meanChipThickness": out("length", thickness, "mm"),
        "specificCuttingForce": out("stress", kc, "N/mm²"),
        "teethInCut": out("ratio", in_cut, "1"),
        "cuttingForce": out("force", force, "N"),
    }
    phi_expr = "φ = 2·asin(ae/D)" if position == "centred" else "φ = acos(1 − 2·ae/D)"
    steps = [
        step("engagementAngle", phi_expr, "angle", phi, "deg"),
        step("meanChipThickness", "hm = sin κ·(360/π)·fz·ae/(φ·D)", "length", thickness, "mm"),
        step(
            "specificCuttingForce",
            f"kc = kc1·(1/hm)^mc·(1 − γ0/100), γ0 = {rake:g}°",
            "stress",
            kc,
            "N/mm²",
        ),
        step("teethInCut", "zc = z·φ/360", "ratio", in_cut, "1"),
        step("cuttingForce", "Fc = zc·kc·(ap/sin κ)·hm", "force", force, "N"),
    ]
    parts = [
        f"φ = {phi_deg:.6g}°, hm = {shown('length', thickness, 'mm')}, "
        f"kc = {shown('stress', kc, 'N/mm²')} (rake factor {factor:g}), zc = {in_cut:.6g}, "
        f"Fc = {shown('force', force, 'N')}"
    ]
    if speed is not None:
        assert omega is not None
        table = teeth * feed_tooth * _rev_per_s(omega)
        removal = axial * radial * table
        power = removal * kc
        outputs["spindleSpeed"] = out("angularSpeed", omega, "rpm")
        outputs["cuttingSpeed"] = out("speed", speed, "m/min")
        outputs["tableFeedRate"] = out("speed", table, "mm/min")
        outputs["materialRemovalRate"] = out("flow", removal, "mL/min")
        steps += [
            step("spindleSpeed", "N = 1000·Vc/(π·D)", "angularSpeed", omega, "rpm"),
            step("tableFeedRate", "Vf = z·fz·N", "speed", table, "mm/min"),
            step("materialRemovalRate", "Q = ap·ae·Vf", "flow", removal, "mL/min"),
        ]
        parts.append(f"Vf = {shown('speed', table, 'mm/min')}")
        _power_outputs(outputs, steps, parts, power, omega, efficiency, "Pc = ap·ae·Vf·kc")
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "machining.milling-cutting-force.v1",
        "keywords": [
            "밀링 절삭력",
            "정면 밀링",
            "페이스밀",
            "엔드밀",
            "측면 밀링",
            "절삭력",
            "비절삭저항",
            "평균 칩 두께",
            "절삭동력",
            "주축 동력",
            "주축 토크",
            "테이블 이송",
            "금속 제거율",
            "milling force",
            "face milling",
            "end milling",
            "side milling",
            "mean chip thickness",
            "specific cutting force",
            "kienzle",
            "cutting power",
            "spindle torque",
            "table feed",
            "metal removal rate",
            "mrr",
        ],
        "title": "밀링 절삭력·절삭동력·토크 (평균 칩 두께, 킨츨레)",
        "titleEn": "Milling cutting force, power and torque (mean chip thickness, Kienzle)",
        "domain": DOMAIN,
        "summary": "Face or side milling: the engagement angle of the cut, the mean chip thickness hm = sin κ·(360/π)·fz·ae/(φ·D), the specific cutting force kc = kc1·(1/hm)^mc·(1 − γ0/100), the teeth in cut zc = z·φ/360 and their tangential force Fc = zc·kc·(ap/sin κ)·hm; with the cutting or spindle speed, the table feed Vf = z·fz·N, the metal removal rate ap·ae·Vf, the cutting power ap·ae·Vf·kc, the spindle torque and, with the machine efficiency, the motor power.",
        "latex": r"h_m=\sin\kappa\frac{360}{\pi}\frac{f_z a_e}{\varphi D},\quad F_c=z_c k_c\frac{a_p}{\sin\kappa}h_m,\quad P_c=a_p a_e V_f k_c",
        "sourceIds": _source_ids("machining.milling-cutting-force.v1"),
        "assumptions": [
            *KIENZLE_ASSUMPTIONS,
            "cutterPosition 'centred' (default) is a face cutter centred on the work, φ = 2·asin(ae/D); 'side' is a cutter with one edge on the work edge (shoulder or side milling), φ = acos(1 − 2·ae/D). ae is the radial width of cut, at most D.",
            "enteringAngle κ of the inserts; without it 90° is used (square shoulder cutter). axialDepthOfCut is ap along the spindle axis.",
            "cuttingForce is the mean tangential force of the zc teeth in cut, consistent with the power: Fc·Vc = ap·ae·Vf·kc.",
        ],
        "contract": contract(),
        "inputs": {
            **_kienzle_inputs(),
            "cutterDiameter": quantity("length", "m"),
            "numberOfTeeth": quantity("count", "1"),
            "feedPerTooth": quantity("length", "m"),
            "axialDepthOfCut": quantity("length", "m"),
            "radialWidthOfCut": quantity("length", "m"),
            "cutterPosition": choice(["centred", "side"], required=False),
            "cuttingSpeed": quantity("speed", "m/s", required=False),
            "spindleSpeed": quantity("angularSpeed", "rad/s", required=False),
            "machineEfficiency": quantity("ratio", "1", required=False),
        },
        "outputs": {
            "engagementAngle": quantity("angle", "rad"),
            "meanChipThickness": quantity("length", "m"),
            "specificCuttingForce": quantity("stress", "Pa"),
            "teethInCut": quantity("ratio", "1"),
            "cuttingForce": quantity("force", "N"),
            "spindleSpeed": quantity("angularSpeed", "rad/s", required=False),
            "cuttingSpeed": quantity("speed", "m/s", required=False),
            "tableFeedRate": quantity("speed", "m/s", required=False),
            "materialRemovalRate": quantity("flow", "m³/s", required=False),
            "cuttingPower": quantity("power", "W", required=False),
            "spindleTorque": quantity("torque", "N·m", required=False),
            "motorPower": quantity("power", "W", required=False),
        },
        "calculate": _milling_force,
    }
)


# --- machining.drilling-cutting-force.v1 -----------------------------------------------------


def _drill_kappa(inputs: dict[str, Any]) -> tuple[float, str]:
    given = _given(inputs, "pointAngle", "enteringAngle")
    if len(given) != 1:
        raise num.InputRangeError(
            "Give pointAngle (for example 118° or 140°) or enteringAngle (κ = half the point angle), one of them."
        )
    if given == ["pointAngle"]:
        point = read(inputs, "pointAngle", "angle")
        if point >= math.pi:
            raise num.InputRangeError("pointAngle must be above 0° and below 180°.")
        return point / 2, "κ = point angle/2"
    return _entering_angle(inputs), "κ"


def _drilling_force(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    diameter = read(inputs, "drillDiameter", "length")
    feed = read(inputs, "feedPerRevolution", "length")
    kappa, kappa_note = _drill_kappa(inputs)
    thickness = feed / 2 * math.sin(kappa)
    kc, factor, rake = _kienzle(inputs, thickness)
    force = kc * diameter / 2 * feed
    thrust = 0.5 * kc * diameter / 2 * feed * math.sin(kappa)
    torque = force * diameter / 4
    speed, omega = _speeds(inputs, diameter, diameter_name="drillDiameter", required=False)
    efficiency = _optional_efficiency(inputs)
    if efficiency is not None and speed is None:
        raise num.InputRangeError("machineEfficiency needs cuttingSpeed or spindleSpeed.")
    outputs: dict[str, Any] = {
        "enteringAngleUsed": out("angle", kappa, "deg"),
        "chipThickness": out("length", thickness, "mm"),
        "specificCuttingForce": out("stress", kc, "N/mm²"),
        "cuttingForce": out("force", force, "N"),
        "feedForce": out("force", thrust, "N"),
        "spindleTorque": out("torque", torque, "N·m"),
    }
    steps = [
        step("enteringAngleUsed", kappa_note, "angle", kappa, "deg"),
        step("chipThickness", "h = (fn/2)·sin κ", "length", thickness, "mm"),
        step(
            "specificCuttingForce",
            f"kc = kc1·(1/h)^mc·(1 − γ0/100), γ0 = {rake:g}°",
            "stress",
            kc,
            "N/mm²",
        ),
        step("cuttingForce", "Fc = kc·(Dc/2)·fn (both edges)", "force", force, "N"),
        step("feedForce", "Ff ≈ 0.5·kc·(Dc/2)·fn·sin κ", "force", thrust, "N"),
        step("spindleTorque", "Mc = Fc·Dc/4 = kc·Dc²·fn/8", "torque", torque, "N·m"),
    ]
    parts = [
        f"h = {shown('length', thickness, 'mm')}, kc = {shown('stress', kc, 'N/mm²')} "
        f"(rake factor {factor:g}), Fc = {shown('force', force, 'N')}, "
        f"Ff = {shown('force', thrust, 'N')}, Mc = {shown('torque', torque, 'N·m')}"
    ]
    if speed is not None:
        assert omega is not None
        removal = speed * diameter * feed / 4
        outputs["spindleSpeed"] = out("angularSpeed", omega, "rpm")
        outputs["feedRate"] = out("speed", feed * _rev_per_s(omega), "mm/min")
        outputs["materialRemovalRate"] = out("flow", removal, "mL/min")
        steps += [
            step("spindleSpeed", "N = 1000·Vc/(π·Dc)", "angularSpeed", omega, "rpm"),
            step("materialRemovalRate", "Q = Vc·Dc·fn/4", "flow", removal, "mL/min"),
        ]
        _power_outputs(outputs, steps, parts, removal * kc, None, efficiency, "Pc = kc·Q")
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "machining.drilling-cutting-force.v1",
        "keywords": [
            "드릴 절삭력",
            "드릴링",
            "드릴 토크",
            "추력",
            "이송분력",
            "드릴 동력",
            "구멍 가공",
            "선단각",
            "비절삭저항",
            "drilling force",
            "drilling torque",
            "drill thrust",
            "feed force",
            "drilling power",
            "point angle",
            "kienzle",
        ],
        "title": "드릴 절삭력·토크·이송분력·동력 (킨츨레)",
        "titleEn": "Drilling cutting force, torque, feed force and power (Kienzle)",
        "domain": DOMAIN,
        "summary": "Drilling from solid with two cutting edges: the chip thickness (fn/2)·sin κ, the specific cutting force kc = kc1·(1/h)^mc·(1 − γ0/100), the tangential force kc·(Dc/2)·fn, the spindle torque kc·Dc²·fn/8 and the feed force ≈ 0.5·kc·(Dc/2)·fn·sin κ; with the cutting or spindle speed, the metal removal rate Vc·Dc·fn/4 and the cutting power kc·Q.",
        "latex": r"h=\frac{f_n}{2}\sin\kappa,\quad M_c=\frac{k_c D_c^2 f_n}{8},\quad F_f\approx0.5\,k_c\frac{D_c}{2}f_n\sin\kappa,\quad P_c=k_c\frac{V_c D_c f_n}{4}",
        "sourceIds": _source_ids("machining.drilling-cutting-force.v1"),
        "assumptions": [
            *KIENZLE_ASSUMPTIONS,
            "Give pointAngle (κ = half of it, 59° for a 118° twist drill) or enteringAngle (about 90° for an indexable drill).",
            "The chisel edge of a twist drill adds thrust that is not included in feedForce; a pilot hole or an indexable drill has none.",
        ],
        "contract": contract(),
        "inputs": {
            **_kienzle_inputs(),
            "drillDiameter": quantity("length", "m"),
            "feedPerRevolution": quantity("length", "m"),
            "pointAngle": quantity("angle", "rad", required=False),
            "cuttingSpeed": quantity("speed", "m/s", required=False),
            "spindleSpeed": quantity("angularSpeed", "rad/s", required=False),
            "machineEfficiency": quantity("ratio", "1", required=False),
        },
        "outputs": {
            "enteringAngleUsed": quantity("angle", "rad"),
            "chipThickness": quantity("length", "m"),
            "specificCuttingForce": quantity("stress", "Pa"),
            "cuttingForce": quantity("force", "N"),
            "feedForce": quantity("force", "N"),
            "spindleTorque": quantity("torque", "N·m"),
            "spindleSpeed": quantity("angularSpeed", "rad/s", required=False),
            "feedRate": quantity("speed", "m/s", required=False),
            "materialRemovalRate": quantity("flow", "m³/s", required=False),
            "cuttingPower": quantity("power", "W", required=False),
            "motorPower": quantity("power", "W", required=False),
        },
        "calculate": _drilling_force,
    }
)


# --- machining.unit-power-method.v1 --------------------------------------------------------

OPERATIONS = ["turning", "milling", "drilling"]


def _power_constant(inputs: dict[str, Any]) -> tuple[float, str]:
    given = _given(inputs, "powerConstantMetric", "powerConstantInch")
    if len(given) != 1:
        raise num.InputRangeError(
            "Give powerConstantMetric (kW per cm³/s, handbook Table 1b SI column) or "
            "powerConstantInch (hp per in³/min), one of them."
        )
    if given == ["powerConstantMetric"]:
        value = read(inputs, "powerConstantMetric", "ratio")
        return value * KW_PER_CM3_S, f"Kp = {value:g} kW/(cm³/s)"
    value = read(inputs, "powerConstantInch", "ratio")
    return value * HP_PER_IN3_MIN, f"Kp = {value:g} hp/(in³/min)"


def _forward_rate(inputs: dict[str, Any], operation: str) -> tuple[float, str, float | None] | None:
    """(Q in m³/s, expression, ω or None) for the cut as given, or None without a speed."""
    if operation == "turning":
        depth = read(inputs, "depthOfCut", "length")
        feed = read(inputs, "feedPerRevolution", "length")
        diameter = None if inputs.get("diameter") is None else read(inputs, "diameter", "length")
        speed, omega = _speeds(inputs, diameter, diameter_name="diameter", required=False)
        return None if speed is None else (speed * feed * depth, "Q = V·f·d", omega)
    if operation == "drilling":
        diameter = read(inputs, "diameter", "length")
        feed = read(inputs, "feedPerRevolution", "length")
        speed, omega = _speeds(inputs, diameter, diameter_name="diameter", required=False)
        if omega is None:
            return None
        return math.pi / 4 * diameter**2 * feed * _rev_per_s(omega), "Q = π·D²/4·f·N", omega
    width = read(inputs, "widthOfCut", "length")
    depth = read(inputs, "depthOfCut", "length")
    if inputs.get("feedRate") is not None:
        if _given(inputs, "cuttingSpeed", "spindleSpeed"):
            raise num.InputRangeError(
                "For milling give feedRate, or feedPerTooth with numberOfTeeth and the speed, not both."
            )
        return width * depth * read(inputs, "feedRate", "speed"), "Q = fm·w·d", None
    diameter = None if inputs.get("diameter") is None else read(inputs, "diameter", "length")
    speed, omega = _speeds(inputs, diameter, diameter_name="diameter", required=False)
    if speed is None and omega is None:
        return None
    if omega is None:
        raise num.InputRangeError("cuttingSpeed for milling needs the cutter diameter.")
    if _given(inputs, "feedPerTooth", "numberOfTeeth") != ["feedPerTooth", "numberOfTeeth"]:
        raise num.InputRangeError(
            "For milling give feedRate, or feedPerTooth and numberOfTeeth with the speed."
        )
    rate = (
        read(inputs, "feedPerTooth", "length") * _whole(inputs, "numberOfTeeth") * _rev_per_s(omega)
    )
    return width * depth * rate, "Q = fm·w·d, fm = ft·nt·N", omega


def _unit_power(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    operation = read_choice(inputs, "operation", OPERATIONS)
    kp, kp_note = _power_constant(inputs)
    feed_factor = read(inputs, "feedFactor", "ratio")
    wear = read(inputs, "toolWearFactor", "ratio")
    efficiency = _optional_efficiency(inputs)
    unit = kp * feed_factor * wear
    outputs: dict[str, Any] = {}
    steps = [step("unitPower", f"{kp_note}; Kp·C·W", "stress", unit, "N/mm²")]
    parts: list[str] = []
    forward = _forward_rate(inputs, operation)
    if forward is not None:
        rate, expression, omega = forward
        power = unit * rate
        outputs["materialRemovalRate"] = out("flow", rate, "mL/min")
        steps.append(step("materialRemovalRate", expression, "flow", rate, "mL/min"))
        parts.append(f"Q = {shown('flow', rate, 'mL/min')}")
        _power_outputs(outputs, steps, parts, power, omega, efficiency, "Pc = Kp·C·Q·W")
    if inputs.get("availableMotorPower") is not None:
        if efficiency is None:
            raise num.InputRangeError(
                "availableMotorPower needs machineEfficiency (handbook Table 4)."
            )
        motor = read(inputs, "availableMotorPower", "power")
        maximum = motor * efficiency / unit
        outputs["maximumRemovalRate"] = out("flow", maximum, "mL/min")
        steps.append(step("maximumRemovalRate", "Qmax = Pm·E/(Kp·C·W)", "flow", maximum, "mL/min"))
        parts.append(f"Qmax = {shown('flow', maximum, 'mL/min')}")
        _full_power_speed(inputs, operation, maximum, outputs, steps, parts)
    if not outputs:
        raise num.InputRangeError(
            "Give the cut speed (cuttingSpeed or spindleSpeed; for milling feedRate) for the "
            "power, or availableMotorPower with machineEfficiency for the largest cut."
        )
    return result(outputs, steps, "; ".join(parts))


def _full_power_speed(
    inputs: dict[str, Any],
    operation: str,
    maximum: float,
    outputs: dict[str, Any],
    steps: list[dict[str, Any]],
    parts: list[str],
) -> None:
    diameter = None if inputs.get("diameter") is None else read(inputs, "diameter", "length")
    omega: float | None = None
    if operation == "turning":
        feed = read(inputs, "feedPerRevolution", "length")
        speed = maximum / (feed * read(inputs, "depthOfCut", "length"))
        outputs["fullPowerCuttingSpeed"] = out("speed", speed, "m/min")
        steps.append(step("fullPowerCuttingSpeed", "V = Qmax/(f·d)", "speed", speed, "m/min"))
        parts.append(f"V = {shown('speed', speed, 'm/min')}")
        if diameter is not None:
            omega = 2 * speed / diameter
    elif operation == "drilling":
        assert diameter is not None
        feed = read(inputs, "feedPerRevolution", "length")
        omega = 2 * math.pi * maximum / (math.pi / 4 * diameter**2 * feed)
        speed = omega * diameter / 2
        outputs["fullPowerCuttingSpeed"] = out("speed", speed, "m/min")
        steps.append(
            step("fullPowerCuttingSpeed", "N = Qmax/(π·D²/4·f), V = π·D·N", "speed", speed, "m/min")
        )
        parts.append(f"V = {shown('speed', speed, 'm/min')}")
    else:
        rate = maximum / (
            read(inputs, "widthOfCut", "length") * read(inputs, "depthOfCut", "length")
        )
        outputs["fullPowerFeedRate"] = out("speed", rate, "mm/min")
        steps.append(step("fullPowerFeedRate", "fm = Qmax/(w·d)", "speed", rate, "mm/min"))
        parts.append(f"fm = {shown('speed', rate, 'mm/min')}")
        if _given(inputs, "feedPerTooth", "numberOfTeeth") == ["feedPerTooth", "numberOfTeeth"]:
            per_rev = read(inputs, "feedPerTooth", "length") * _whole(inputs, "numberOfTeeth")
            omega = 2 * math.pi * rate / per_rev
            if diameter is not None:
                speed = omega * diameter / 2
                outputs["fullPowerCuttingSpeed"] = out("speed", speed, "m/min")
                steps.append(step("fullPowerCuttingSpeed", "V = π·D·N", "speed", speed, "m/min"))
    if omega is not None:
        outputs["fullPowerSpindleSpeed"] = out("angularSpeed", omega, "rpm")
        steps.append(step("fullPowerSpindleSpeed", "N", "angularSpeed", omega, "rpm"))
        parts.append(f"N = {shown('angularSpeed', omega, 'rpm')}")


register_formula(
    {
        "id": "machining.unit-power-method.v1",
        "keywords": [
            "단위 동력",
            "비에너지",
            "절삭동력",
            "모터 동력",
            "기계 효율",
            "금속 제거율",
            "최대 절삭 속도",
            "동력 상수",
            "이송 계수",
            "공구 마모 계수",
            "unit power",
            "unit horsepower",
            "power constant",
            "specific energy",
            "cutting power",
            "motor power",
            "metal removal rate",
            "mrr",
            "machine efficiency",
            "feed factor",
            "tool wear factor",
            "machinery's handbook",
        ],
        "title": "단위동력법 절삭동력·모터동력·최대 절삭조건",
        "titleEn": "Cutting and motor power by the unit-power method, and the full-power cut",
        "domain": DOMAIN,
        "summary": "Machinery's Handbook power estimate: the power at the cutting tool Pc = Kp·C·Q·W and at the motor Pm = Pc/E from the metal removal rate Q of a turning, milling or drilling cut; or, for a machine's motor power, the largest removal rate Qmax = Pm·E/(Kp·C·W) and the cutting speed (turning, drilling) or feed rate (milling) that uses it.",
        "latex": r"P_c=K_p\,C\,Q\,W,\quad P_m=\frac{P_c}{E},\quad Q_{\max}=\frac{P_m E}{K_p C W}",
        "sourceIds": _source_ids("machining.unit-power-method.v1"),
        "assumptions": [
            "The power constant Kp comes from Machinery's Handbook Table 1a or 1b for the work material and hardness: give powerConstantMetric in kW per cm³/s, or powerConstantInch in hp per in³/min (1 hp/(in³/min) = 2.73 kW/(cm³/s)).",
            "feedFactor C (Table 2, by the feed per revolution or per tooth) and toolWearFactor W (Table 3, 1.0 for sharp tools, about 1.3 for normal turning and drilling) are required; machineEfficiency E (Table 4, 0.6 to 0.9) is needed for the motor power and for availableMotorPower.",
            "Turning: depthOfCut d, feedPerRevolution f and cuttingSpeed (or spindleSpeed with diameter): Q = V·f·d. Milling: widthOfCut w and depthOfCut d with feedRate fm, or with feedPerTooth, numberOfTeeth and spindleSpeed (or cuttingSpeed with the cutter diameter): Q = fm·w·d. Drilling: diameter, feedPerRevolution and the speed: Q = π·D²/4·f·N.",
            "With availableMotorPower the largest removal rate and the speed or feed rate that use the whole motor power are found, the handbook's order being the largest depth of cut first, then the largest feed, then the speed.",
        ],
        "contract": contract(),
        "inputs": {
            "operation": choice(OPERATIONS),
            "powerConstantMetric": quantity("ratio", "1", required=False),
            "powerConstantInch": quantity("ratio", "1", required=False),
            "feedFactor": quantity("ratio", "1"),
            "toolWearFactor": quantity("ratio", "1"),
            "machineEfficiency": quantity("ratio", "1", required=False),
            "depthOfCut": quantity("length", "m", required=False),
            "feedPerRevolution": quantity("length", "m", required=False),
            "widthOfCut": quantity("length", "m", required=False),
            "feedRate": quantity("speed", "m/s", required=False),
            "feedPerTooth": quantity("length", "m", required=False),
            "numberOfTeeth": quantity("count", "1", required=False),
            "diameter": quantity("length", "m", required=False),
            "cuttingSpeed": quantity("speed", "m/s", required=False),
            "spindleSpeed": quantity("angularSpeed", "rad/s", required=False),
            "availableMotorPower": quantity("power", "W", required=False),
        },
        "outputs": {
            "materialRemovalRate": quantity("flow", "m³/s", required=False),
            "cuttingPower": quantity("power", "W", required=False),
            "spindleTorque": quantity("torque", "N·m", required=False),
            "motorPower": quantity("power", "W", required=False),
            "maximumRemovalRate": quantity("flow", "m³/s", required=False),
            "fullPowerCuttingSpeed": quantity("speed", "m/s", required=False),
            "fullPowerFeedRate": quantity("speed", "m/s", required=False),
            "fullPowerSpindleSpeed": quantity("angularSpeed", "rad/s", required=False),
        },
        "calculate": _unit_power,
    }
)


# --- Taylor constants ------------------------------------------------------------------------

TAYLOR_INPUTS: dict[str, Any] = {
    "taylorExponent": quantity("ratio", "1", required=False),
    "taylorConstant": quantity("speed", "m/s", required=False),
    "referenceSpeed": quantity("speed", "m/s", required=False),
    "referenceToolLife": quantity("time", "s", required=False),
    "testSpeed1": quantity("speed", "m/s", required=False),
    "testToolLife1": quantity("time", "s", required=False),
    "testSpeed2": quantity("speed", "m/s", required=False),
    "testToolLife2": quantity("time", "s", required=False),
}

TAYLOR_ASSUMPTION = "Taylor's V·Tⁿ = C with T in minutes, so C is the cutting speed for a 1 min tool life. Give taylorExponent n with taylorConstant C, or n with a reference point (referenceSpeed, referenceToolLife, for example a catalog speed for 15 min), or two test points (testSpeed1, testToolLife1, testSpeed2, testToolLife2) from which n = ln(V1/V2)/ln(T2/T1) and C = V1·T1ⁿ. Typical n: 0.1 to 0.17 HSS, 0.2 to 0.25 uncoated carbide, 0.3 coated carbide, 0.4 ceramic-coated carbide."


def _taylor(inputs: dict[str, Any]) -> tuple[float, float, list[dict[str, Any]], str]:
    """(n, C in m/s for a 1 min life, steps, note)."""
    tests = _given(inputs, "testSpeed1", "testToolLife1", "testSpeed2", "testToolLife2")
    reference = _given(inputs, "referenceSpeed", "referenceToolLife")
    if tests:
        if len(tests) != 4 or reference or _given(inputs, "taylorExponent", "taylorConstant"):
            raise num.InputRangeError(
                "Two test points need all of testSpeed1, testToolLife1, testSpeed2 and "
                "testToolLife2, and no taylorExponent, taylorConstant or reference point."
            )
        v1, v2 = read(inputs, "testSpeed1", "speed"), read(inputs, "testSpeed2", "speed")
        t1 = read(inputs, "testToolLife1", "time") / MINUTE
        t2 = read(inputs, "testToolLife2", "time") / MINUTE
        if v1 == v2 or t1 == t2 or (v1 - v2) * (t2 - t1) <= 0:
            raise num.InputRangeError(
                "The test points must differ, with the higher speed giving the shorter tool life."
            )
        n = math.log(v1 / v2) / math.log(t2 / t1)
        note = "n = ln(V1/V2)/ln(T2/T1), C = V1·T1ⁿ"
        constant = v1 * t1**n
    else:
        if inputs.get("taylorExponent") is None:
            raise num.InputRangeError(
                "Give taylorExponent with taylorConstant or a reference point, or two test points."
            )
        n = read(inputs, "taylorExponent", "ratio")
        if inputs.get("taylorConstant") is not None:
            if reference:
                raise num.InputRangeError("Give taylorConstant or a reference point, not both.")
            constant = read(inputs, "taylorConstant", "speed")
            note = "n, C given"
        elif len(reference) == 2:
            vr = read(inputs, "referenceSpeed", "speed")
            constant = vr * (read(inputs, "referenceToolLife", "time") / MINUTE) ** n
            note = "C = Vr·Trⁿ"
        else:
            raise num.InputRangeError(
                "taylorExponent needs taylorConstant, or referenceSpeed with referenceToolLife."
            )
    if not 0 < n < 1:
        raise num.InputRangeError("The Taylor exponent n must be above 0 and below 1.")
    steps = [
        step("taylorExponent", note, "ratio", n, "1"),
        step("taylorConstant", "C (speed for T = 1 min)", "speed", constant, "m/min"),
    ]
    return n, constant, steps, note


def _taylor_life(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    n, constant, steps, _note = _taylor(inputs)
    outputs: dict[str, Any] = {
        "taylorExponent": out("ratio", n, "1"),
        "taylorConstant": out("speed", constant, "m/min"),
    }
    parts = [f"n = {n:.6g}, C = {shown('speed', constant, 'm/min')}"]
    if inputs.get("cuttingSpeed") is not None:
        speed = read(inputs, "cuttingSpeed", "speed")
        life = (constant / speed) ** (1 / n) * MINUTE
        outputs["toolLife"] = out("time", life, "min")
        steps.append(step("toolLife", "T = (C/V)^(1/n)", "time", life, "min"))
        parts.append(f"T = {shown('time', life, 'min')}")
    if inputs.get("targetToolLife") is not None:
        life = read(inputs, "targetToolLife", "time")
        speed = constant / (life / MINUTE) ** n
        outputs["cuttingSpeedForToolLife"] = out("speed", speed, "m/min")
        steps.append(step("cuttingSpeedForToolLife", "V = C/Tⁿ", "speed", speed, "m/min"))
        parts.append(f"V = {shown('speed', speed, 'm/min')}")
    if len(outputs) == 2 and not inputs.get("testSpeed1"):
        raise num.InputRangeError(
            "Give cuttingSpeed (for its tool life) or targetToolLife (for its speed)."
        )
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "machining.taylor-tool-life.v1",
        "keywords": [
            "공구 수명",
            "테일러",
            "테일러 수명식",
            "공구수명 지수",
            "절삭속도",
            "수명 시험",
            "tool life",
            "taylor",
            "taylor equation",
            "taylor exponent",
            "cutting speed",
            "tool wear",
        ],
        "title": "테일러 공구 수명 (V·Tⁿ = C)",
        "titleEn": "Taylor tool life (V·Tⁿ = C)",
        "domain": DOMAIN,
        "summary": "Taylor's tool-life relation V·Tⁿ = C: the exponent n and constant C from two tool-life tests, from a reference speed and life, or given; the tool life at a cutting speed, T = (C/V)^(1/n), and the cutting speed for a wanted life, V = C/Tⁿ.",
        "latex": r"V T^{n}=C,\quad n=\frac{\ln(V_1/V_2)}{\ln(T_2/T_1)},\quad T=\left(\frac{C}{V}\right)^{1/n}",
        "sourceIds": _source_ids("machining.taylor-tool-life.v1"),
        "assumptions": [
            TAYLOR_ASSUMPTION,
            "n and C hold for one tool grade, work material, feed and depth of cut, within the range of speeds tested.",
        ],
        "contract": contract(),
        "inputs": {
            **TAYLOR_INPUTS,
            "cuttingSpeed": quantity("speed", "m/s", required=False),
            "targetToolLife": quantity("time", "s", required=False),
        },
        "outputs": {
            "taylorExponent": quantity("ratio", "1"),
            "taylorConstant": quantity("speed", "m/s"),
            "toolLife": quantity("time", "s", required=False),
            "cuttingSpeedForToolLife": quantity("speed", "m/s", required=False),
        },
        "calculate": _taylor_life,
    }
)


# --- machining.economic-cutting-speed.v1 ------------------------------------------------------


def _cost_per_edge(inputs: dict[str, Any]) -> tuple[float, str] | None:
    direct = inputs.get("toolCostPerEdge") is not None
    insert = _given(inputs, "insertPrice", "edgesPerInsert")
    if direct and insert:
        raise num.InputRangeError(
            "Give toolCostPerEdge or insertPrice with edgesPerInsert, not both."
        )
    if direct:
        return read(inputs, "toolCostPerEdge", "ratio"), "CE (given)"
    if insert:
        if len(insert) != 2:
            raise num.InputRangeError("insertPrice goes with edgesPerInsert (CE = price/edges).")
        edges = _whole(inputs, "edgesPerInsert")
        return read(inputs, "insertPrice", "ratio") / edges, f"CE = insert price/{edges} edges"
    return None


def _rate_per_minute(inputs: dict[str, Any]) -> float | None:
    given = _given(inputs, "machineRatePerHour", "machineRatePerMinute")
    if len(given) == 2:
        raise num.InputRangeError("Give machineRatePerHour or machineRatePerMinute, not both.")
    if not given:
        return None
    if given == ["machineRatePerHour"]:
        return read(inputs, "machineRatePerHour", "ratio") / 60
    return read(inputs, "machineRatePerMinute", "ratio")


def _economic(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    n, constant, steps, _note = _taylor(inputs)
    factor = 1 / n - 1
    outputs: dict[str, Any] = {
        "taylorExponent": out("ratio", n, "1"),
        "taylorConstant": out("speed", constant, "m/min"),
    }
    parts = [f"n = {n:.6g}, C = {shown('speed', constant, 'm/min')}"]
    change = None
    if inputs.get("toolChangeTime") is not None:
        change = read(inputs, "toolChangeTime", "time") / MINUTE
        life_p = change * factor
        speed_p = constant / life_p**n
        outputs["maximumProductionToolLife"] = out("time", life_p * MINUTE, "min")
        outputs["maximumProductionCuttingSpeed"] = out("speed", speed_p, "m/min")
        steps += [
            step(
                "maximumProductionToolLife",
                "Tp = TRPL·(1/n − 1)",
                "time",
                life_p * MINUTE,
                "min",
            ),
            step("maximumProductionCuttingSpeed", "Vp = C/Tpⁿ", "speed", speed_p, "m/min"),
        ]
        parts.append(f"Tp = {life_p:.6g} min, Vp = {shown('speed', speed_p, 'm/min')}")
    edge = _cost_per_edge(inputs)
    rate = _rate_per_minute(inputs)
    equivalent = None
    if inputs.get("equivalentToolingTime") is not None:
        if edge is not None or rate is not None:
            raise num.InputRangeError(
                "Give equivalentToolingTime, or the tool cost per edge with the machine rate, "
                "not both."
            )
        equivalent = read(inputs, "equivalentToolingTime", "time") / MINUTE
        steps.append(
            step("equivalentToolingTime", "TV (given)", "time", equivalent * MINUTE, "min")
        )
    elif edge is not None or rate is not None:
        if edge is None or rate is None or change is None:
            raise num.InputRangeError(
                "The minimum-cost speed needs toolChangeTime, the tool cost per edge "
                "(toolCostPerEdge, or insertPrice with edgesPerInsert) and the machine rate "
                "(machineRatePerHour or machineRatePerMinute), or equivalentToolingTime."
            )
        equivalent = change + edge[0] / rate
        outputs["toolCostPerEdgeUsed"] = out("ratio", edge[0], "1")
        steps += [
            step("toolCostPerEdgeUsed", edge[1], "ratio", edge[0], "1"),
            step(
                "equivalentToolingTime",
                "TV = TRPL + 60·CE/HR",
                "time",
                equivalent * MINUTE,
                "min",
            ),
        ]
    if equivalent is not None:
        life_e = equivalent * factor
        speed_e = constant / life_e**n
        outputs["equivalentToolingTime"] = out("time", equivalent * MINUTE, "min")
        outputs["economicToolLife"] = out("time", life_e * MINUTE, "min")
        outputs["economicCuttingSpeed"] = out("speed", speed_e, "m/min")
        steps += [
            step("economicToolLife", "TE = TV·(1/n − 1)", "time", life_e * MINUTE, "min"),
            step("economicCuttingSpeed", "VE = C/TEⁿ", "speed", speed_e, "m/min"),
        ]
        parts.append(
            f"TV = {equivalent:.6g} min, TE = {life_e:.6g} min, "
            f"VE = {shown('speed', speed_e, 'm/min')}"
        )
    if len(outputs) == 2:
        raise num.InputRangeError(
            "Give toolChangeTime (maximum-production speed), with the tool cost per edge and "
            "the machine rate for the minimum-cost speed, or equivalentToolingTime."
        )
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "machining.economic-cutting-speed.v1",
        "keywords": [
            "경제적 절삭속도",
            "최소 비용 절삭속도",
            "최대 생산 절삭속도",
            "경제적 공구수명",
            "공구 교환 시간",
            "인서트 가격",
            "가공비",
            "테일러",
            "economic cutting speed",
            "minimum cost speed",
            "maximum production speed",
            "economic tool life",
            "tool change time",
            "cost per edge",
            "machining economics",
            "taylor",
        ],
        "title": "경제적 절삭속도·최대 생산 절삭속도 (테일러)",
        "titleEn": "Economic and maximum-production cutting speed (Taylor)",
        "domain": DOMAIN,
        "summary": "Cutting speed for the highest output, from the tool life Tp = TRPL·(1/n − 1) with TRPL the time to change an edge, and for the lowest cost, from the economic tool life TE = TV·(1/n − 1) with the equivalent tooling-cost time TV = TRPL + 60·CE/HR; each speed is C/Tⁿ from Taylor's constants.",
        "latex": r"T_V=T_{RPL}+\frac{60\,C_E}{H_R},\quad T_E=T_V\left(\frac{1}{n}-1\right),\quad V_E=\frac{C}{T_E^{\,n}},\quad V_p=\frac{C}{\left[T_{RPL}(1/n-1)\right]^{n}}",
        "sourceIds": _source_ids("machining.economic-cutting-speed.v1"),
        "assumptions": [
            TAYLOR_ASSUMPTION,
            "toolChangeTime is the time to replace or index a worn edge (TRPL). Costs are plain numbers in one currency: toolCostPerEdge CE (including the holder share), or insertPrice with edgesPerInsert (CE = price/edges); machineRatePerHour HR (machine and operator) or machineRatePerMinute. Without the costs only the maximum-production speed is given; equivalentToolingTime TV may be given directly instead of the costs.",
            "Idle, loading and setup time and the batch cost are not included.",
        ],
        "contract": contract(),
        "inputs": {
            **TAYLOR_INPUTS,
            "toolChangeTime": quantity("time", "s", required=False),
            "equivalentToolingTime": quantity("time", "s", required=False),
            "toolCostPerEdge": quantity("ratio", "1", required=False),
            "insertPrice": quantity("ratio", "1", required=False),
            "edgesPerInsert": quantity("count", "1", required=False),
            "machineRatePerHour": quantity("ratio", "1", required=False),
            "machineRatePerMinute": quantity("ratio", "1", required=False),
        },
        "outputs": {
            "taylorExponent": quantity("ratio", "1"),
            "taylorConstant": quantity("speed", "m/s"),
            "maximumProductionToolLife": quantity("time", "s", required=False),
            "maximumProductionCuttingSpeed": quantity("speed", "m/s", required=False),
            "toolCostPerEdgeUsed": quantity("ratio", "1", required=False),
            "equivalentToolingTime": quantity("time", "s", required=False),
            "economicToolLife": quantity("time", "s", required=False),
            "economicCuttingSpeed": quantity("speed", "m/s", required=False),
        },
        "calculate": _economic,
    }
)


# --- machining.turning-surface-roughness.v1 ---------------------------------------------------


def _roughness(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    radius = read(inputs, "noseRadius", "length")
    r_mm = radius / MM
    rough = 0.5 * radius
    outputs: dict[str, Any] = {"roughingFeedLimit": out("length", rough, "mm")}
    steps = [step("roughingFeedLimit", "fn ≤ 0.5·rε", "length", rough, "mm")]
    parts = [f"roughing fn ≤ {shown('length', rough, 'mm')}"]
    targets = _given(inputs, "targetRa", "targetRz")
    if inputs.get("feedPerRevolution") is None and not targets:
        raise num.InputRangeError(
            "Give feedPerRevolution (for Ra and Rz), or targetRa or targetRz."
        )
    if inputs.get("feedPerRevolution") is not None:
        feed = read(inputs, "feedPerRevolution", "length")
        f_mm = feed / MM
        ra = f_mm**2 / (32 * r_mm) * 1000 * 1e-6
        rz = f_mm**2 / (8 * r_mm) * 1000 * 1e-6
        outputs["theoreticalRa"] = out("length", ra, "µm")
        outputs["theoreticalRz"] = out("length", rz, "µm")
        steps += [
            step("theoreticalRa", "Ra = fn²/(32·rε)·1000", "length", ra, "µm"),
            step("theoreticalRz", "Rz = fn²/(8·rε)·1000", "length", rz, "µm"),
        ]
        parts.append(f"Ra = {shown('length', ra, 'µm')}, Rz = {shown('length', rz, 'µm')}")
        if feed > rough * (1 + 1e-12):
            parts.append("feed above the roughing limit 0.5·rε")
    if inputs.get("targetRa") is not None:
        ra_um = read(inputs, "targetRa", "length") / 1e-6
        exact = math.sqrt(32 * r_mm * ra_um / 1000) * MM
        practical = 0.15 * math.sqrt(r_mm * ra_um) * MM
        outputs["feedForTargetRa"] = out("length", exact, "mm")
        outputs["finishingFeedLimit"] = out("length", practical, "mm")
        steps += [
            step("feedForTargetRa", "fn = √(32·rε·Ra/1000)", "length", exact, "mm"),
            step("finishingFeedLimit", "fn ≤ 0.15·√(rε·Ra)", "length", practical, "mm"),
        ]
        parts.append(
            f"Ra target: fn = {shown('length', exact, 'mm')} (theory), "
            f"≤ {shown('length', practical, 'mm')} (finishing rule)"
        )
    if inputs.get("targetRz") is not None:
        rz_um = read(inputs, "targetRz", "length") / 1e-6
        feed_rz = math.sqrt(8 * r_mm * rz_um / 1000) * MM
        outputs["feedForTargetRz"] = out("length", feed_rz, "mm")
        steps.append(step("feedForTargetRz", "fn = √(8·rε·Rz/1000)", "length", feed_rz, "mm"))
        parts.append(f"Rz target: fn = {shown('length', feed_rz, 'mm')}")
    if inputs.get("feedPerRevolution") is not None:
        verdict = "within roughing limit" if feed <= rough * (1 + 1e-12) else "above roughing limit"
        outputs["feedCheck"] = text_value(verdict)
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "machining.turning-surface-roughness.v1",
        "keywords": [
            "표면 거칠기",
            "면조도",
            "조도",
            "이론 거칠기",
            "노즈 반경",
            "인서트 R",
            "이송",
            "정삭 이송",
            "황삭 이송",
            "Ra",
            "Rz",
            "surface roughness",
            "surface finish",
            "nose radius",
            "feed for finish",
            "theoretical roughness",
            "turning",
        ],
        "title": "선삭 이론 표면거칠기와 목표 거칠기의 이송 (노즈 반경)",
        "titleEn": "Theoretical turning roughness and the feed for a target roughness (nose radius)",
        "domain": DOMAIN,
        "summary": "Theoretical roughness of a turned surface from the feed and the insert nose radius, Ra = fn²/(32·rε) and Rz = fn²/(8·rε); the feed for a target Ra or Rz from the same relations; and the practical feed limits fn ≤ 0.5·rε for roughing and fn ≤ 0.15·√(rε·Ra) (mm, µm) for finishing.",
        "latex": r"R_a=\frac{f_n^2}{32\,r_\varepsilon},\quad R_z=\frac{f_n^2}{8\,r_\varepsilon},\quad f_n\le0.5\,r_\varepsilon,\quad f_n\le0.15\sqrt{r_\varepsilon R_a}",
        "sourceIds": _source_ids("machining.turning-surface-roughness.v1"),
        "assumptions": [
            "Ideal profile of a round nose at a feed small against the nose radius. The measured roughness is usually 1.5 to 3 times the theoretical value, so a target should be met with margin: the finishing rule 0.15·√(rε·Ra) (rε in mm, Ra in µm, fn in mm) is about 16 % below the exact inversion √(32·rε·Ra/1000).",
            "Give feedPerRevolution for Ra and Rz, targetRa or targetRz for the feed; the roughing limit 0.5·rε is always given, with feedCheck when a feed is given.",
            "Wiper inserts, milling and built-up edge are not covered.",
        ],
        "contract": contract(),
        "inputs": {
            "noseRadius": quantity("length", "m"),
            "feedPerRevolution": quantity("length", "m", required=False),
            "targetRa": quantity("length", "m", required=False),
            "targetRz": quantity("length", "m", required=False),
        },
        "outputs": {
            "roughingFeedLimit": quantity("length", "m"),
            "theoreticalRa": quantity("length", "m", required=False),
            "theoreticalRz": quantity("length", "m", required=False),
            "feedForTargetRa": quantity("length", "m", required=False),
            "finishingFeedLimit": quantity("length", "m", required=False),
            "feedForTargetRz": quantity("length", "m", required=False),
            "feedCheck": {**text_output(), "required": False},
        },
        "calculate": _roughness,
    }
)
