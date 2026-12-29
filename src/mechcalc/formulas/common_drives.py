"""Drive sizing from the values users usually have: pump power from flow and head or pressure,
gearbox output from the motor side, and the load-to-rotor inertia ratio."""

from __future__ import annotations

from typing import Any

from .. import numeric as num
from ..verification_drives import RECORDS
from .design_common import (
    choice,
    contract,
    fluid_density,
    optional_quantity,
    out,
    quantity,
    read,
    read_optional,
    result,
    shown,
    step,
)
from .helpers import pressure_qv, register_formula

STANDARD_GRAVITY = 9.80665  # m/s², standard acceleration of gravity
WATER_DENSITY = 998.0  # kg/m³, water at about 20 °C


def _source_ids(formula_id: str) -> list[str]:
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))


def _efficiency(inputs: dict[str, Any], name: str) -> float:
    value = read(inputs, name, "ratio")
    if value > 1:
        raise num.InputRangeError(f"{name} must be above 0 and at most 1.")
    return value


# --- fluid.pump-power.v1 -----------------------------------------------------------------


def _pump_power(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    flow = read(inputs, "volumeFlow", "flow")
    has_head = inputs.get("head") is not None
    has_pressure = inputs.get("pressureRise") is not None
    if has_head == has_pressure:
        raise num.InputRangeError("Give exactly one of head or pressureRise.")
    steps = []
    if has_head:
        head = read(inputs, "head", "length")
        density, density_rule = fluid_density(inputs, "density", WATER_DENSITY)
        if density <= 0:
            raise num.InputRangeError("density must be above 0.")
        hydraulic = density * STANDARD_GRAVITY * flow * head
        if inputs.get("fluid") is not None:
            steps.append(step("densityUsed", density_rule, "density", density, "kg/m³"))
        steps.append(step("hydraulicPower", "Ph = ρ·g·Q·H", "power", hydraulic, "kW"))
        trace = (
            f"Ph = {shown('density', density, 'kg/m³')} × 9.80665 m/s² × "
            f"{shown('flow', flow, 'm³/h')} × {shown('length', head, 'm')}"
        )
    else:
        rise = pressure_qv(inputs, "pressureRise", "differential")
        if rise <= 0:
            raise num.InputRangeError("pressureRise must be above 0.")
        hydraulic = flow * rise
        steps.append(step("hydraulicPower", "Ph = Q·Δp", "power", hydraulic, "kW"))
        trace = f"Ph = {shown('flow', flow, 'm³/h')} × {shown('pressure', rise, 'kPa')}"
    trace += f" = {shown('power', hydraulic, 'kW')}"
    outputs = {"hydraulicPower": out("power", hydraulic, "kW")}
    if inputs.get("pumpEfficiency") is not None:
        pump_eff = _efficiency(inputs, "pumpEfficiency")
        shaft = hydraulic / pump_eff
        outputs["shaftPower"] = out("power", shaft, "kW")
        steps.append(step("shaftPower", "Ps = Ph/ηp", "power", shaft, "kW"))
        trace += f"; Ps = Ph/{pump_eff:g} = {shown('power', shaft, 'kW')}"
        if inputs.get("motorEfficiency") is not None:
            motor_eff = _efficiency(inputs, "motorEfficiency")
            motor = shaft / motor_eff
            outputs["motorInputPower"] = out("power", motor, "kW")
            outputs["overallEfficiency"] = out("ratio", pump_eff * motor_eff, "1")
            steps.append(step("motorInputPower", "Pm = Ps/ηm", "power", motor, "kW"))
            steps.append(step("overallEfficiency", "η = ηp·ηm", "ratio", pump_eff * motor_eff, "1"))
            trace += f"; Pm = Ps/{motor_eff:g} = {shown('power', motor, 'kW')}"
    elif inputs.get("motorEfficiency") is not None:
        raise num.InputRangeError("motorEfficiency needs pumpEfficiency as well.")
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "fluid.pump-power.v1",
        "keywords": [
            "펌프",
            "펌프 동력",
            "축동력",
            "수동력",
            "양정",
            "유량",
            "모터 출력",
            "펌프 효율",
            "pump",
            "pump power",
            "shaft power",
            "hydraulic power",
            "water power",
            "head",
            "brake horsepower",
        ],
        "title": "펌프 수동력·축동력·모터 입력 (P = ρgQH/η)",
        "titleEn": "Pump hydraulic, shaft and motor input power",
        "domain": "유체",
        "summary": "Hydraulic power of a pump from the flow and either the head (ρ·g·Q·H) or the pressure rise (Q·Δp), the shaft power after the pump efficiency and the motor input power after the motor efficiency.",
        "latex": r"P_h=\rho gQH=Q\,\Delta p,\quad P_s=\frac{P_h}{\eta_p},\quad P_m=\frac{P_s}{\eta_m}",
        "sourceIds": _source_ids("fluid.pump-power.v1"),
        "assumptions": [
            "Give exactly one of head (total differential head of the pump, in metres of the pumped liquid) or pressureRise (the pressure the pump adds between suction and discharge).",
            "density is used only with head and defaults to 998 kg/m³, water at about 20 °C; give it for other liquids or temperatures, or give fluid 'water' (with fluidTemperature, default 20 °C) to read it from fluid.water-air-properties.v1. g is the standard 9.80665 m/s². A pressureRise may also be written as a water column (mH2O(d), mmH2O(d), conventional 9806.65 Pa per metre).",
            "pumpEfficiency and motorEfficiency are optional: without pumpEfficiency only the hydraulic power is given, and motorInputPower needs both. Take them from the pump curve at the duty point and the motor data sheet.",
            "Steady flow of an incompressible liquid. Choose the motor rating from the shaft power with a service margin; the motor input is the electrical power drawn at that load.",
        ],
        "contract": contract(),
        "inputs": {
            "volumeFlow": quantity("flow", "m³/s"),
            "head": quantity("length", "m", required=False),
            "pressureRise": {
                **quantity("pressure", "Pa", required=False),
                "pressureReference": "differential",
            },
            "density": quantity("density", "kg/m³", required=False),
            "fluid": choice(["water"], required=False),
            "fluidTemperature": quantity("temperature", "K", required=False),
            "pumpEfficiency": quantity("ratio", "1", required=False),
            "motorEfficiency": quantity("ratio", "1", required=False),
        },
        "outputs": {
            "hydraulicPower": quantity("power", "W"),
            "shaftPower": quantity("power", "W", required=False),
            "motorInputPower": quantity("power", "W", required=False),
            "overallEfficiency": quantity("ratio", "1", required=False),
        },
        "calculate": _pump_power,
    }
)


# --- gearbox.output-from-motor.v1 --------------------------------------------------------


def _gearbox_output(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    ratio = read(inputs, "ratio", "ratio")
    has_speed = inputs.get("motorAngularSpeed") is not None
    has_torque = inputs.get("motorTorque") is not None
    if not (has_speed or has_torque):
        raise num.InputRangeError("Give motorAngularSpeed, motorTorque or both.")
    outputs: dict[str, Any] = {}
    steps = []
    parts = []
    if has_speed:
        speed = read(inputs, "motorAngularSpeed", "angularSpeed", minimum="any")
        out_speed = speed / ratio
        outputs["outputAngularSpeed"] = out("angularSpeed", out_speed, "rpm")
        steps.append(step("outputAngularSpeed", "ωo = ωm/i", "angularSpeed", out_speed, "rpm"))
        parts.append(
            f"ωo = {shown('angularSpeed', speed, 'rpm')}/{ratio:g} = "
            f"{shown('angularSpeed', out_speed, 'rpm')}"
        )
    if has_torque:
        if inputs.get("efficiency") is None:
            raise num.InputRangeError("efficiency is needed to convert motorTorque.")
        efficiency = _efficiency(inputs, "efficiency")
        torque = read(inputs, "motorTorque", "torque", minimum="any")
        out_torque = torque * ratio * efficiency
        outputs["outputTorque"] = out("torque", out_torque, "N·m")
        steps.append(step("outputTorque", "To = Tm·i·η", "torque", out_torque, "N·m"))
        parts.append(
            f"To = {shown('torque', torque, 'N·m')}×{ratio:g}×{efficiency:g} = "
            f"{shown('torque', out_torque, 'N·m')}"
        )
        if has_speed:
            power = out_torque * out_speed
            outputs["outputPower"] = out("power", power, "kW")
            steps.append(step("outputPower", "Po = To·ωo", "power", power, "kW"))
    return result(outputs, steps, "; ".join(parts))


register_formula(
    {
        "id": "gearbox.output-from-motor.v1",
        "keywords": [
            "감속기",
            "기어드 모터",
            "출력 토크",
            "출력 회전수",
            "감속비",
            "모터 토크",
            "효율",
            "gearbox",
            "gearhead",
            "gear motor",
            "reducer",
            "output torque",
            "output speed",
            "reduction ratio",
        ],
        "title": "감속기 출력 회전수·토크 (모터 쪽 값에서)",
        "titleEn": "Gearbox output speed and torque from the motor side",
        "domain": "감속기",
        "summary": "Output speed, output torque and output power of a gearbox or gearhead from the motor speed and torque, the reduction ratio and the gearbox efficiency.",
        "latex": r"\omega_o=\frac{\omega_m}{i},\quad T_o=T_m\,i\,\eta,\quad P_o=T_o\,\omega_o",
        "sourceIds": _source_ids("gearbox.output-from-motor.v1"),
        "assumptions": [
            "ratio i is the reduction ratio, motor speed over output speed (i > 1 reduces speed). Give motorAngularSpeed, motorTorque or both; only the matching outputs are given, and outputPower needs both.",
            "efficiency is needed only with motorTorque. Take it from the gearbox data; it depends on the type, the number of stages, the load and the temperature.",
            "Steady running in the driving direction. The result is not limited by the gearbox ratings: check outputTorque against the rated and peak output torque, and the motor speed against the maximum input speed.",
            "For load-side values reflected back to the motor (motor speed, motor torque, reflected inertia), use gearbox.kinematics.v1.",
        ],
        "contract": contract(),
        "inputs": {
            "ratio": quantity("ratio", "1"),
            "motorAngularSpeed": quantity("angularSpeed", "rad/s", required=False),
            "motorTorque": quantity("torque", "N·m", required=False),
            "efficiency": quantity("ratio", "1", required=False),
        },
        "outputs": {
            "outputAngularSpeed": quantity("angularSpeed", "rad/s", required=False),
            "outputTorque": quantity("torque", "N·m", required=False),
            "outputPower": quantity("power", "W", required=False),
        },
        "calculate": _gearbox_output,
    }
)


# --- servo.inertia-ratio.v1 --------------------------------------------------------------


def _inertia_ratio(inputs: dict[str, Any], _context: Any = None) -> dict[str, Any]:
    load = read(inputs, "loadInertia", "inertia", minimum="non-negative")
    ratio = read_optional(inputs, "ratio", "ratio", 1.0)
    if ratio <= 0:
        raise num.InputRangeError("ratio must be above 0.")
    reflected = load / ratio**2
    outputs = {"reflectedLoadInertia": out("inertia", reflected, "kg·cm²")}
    steps = [step("reflectedLoadInertia", "J_ref = J_L/i²", "inertia", reflected, "kg·cm²")]
    trace = (
        f"{shown('inertia', load, 'kg·cm²')}/{ratio:g}² = {shown('inertia', reflected, 'kg·cm²')}"
    )
    # Without the rotor inertia the reflected load inertia is the whole answer.
    if inputs.get("motorRotorInertia") is not None:
        rotor = read(inputs, "motorRotorInertia", "inertia")
        inertia_ratio = reflected / rotor
        if not num.is_finite(inertia_ratio):
            raise num.InputRangeError("inertiaRatio came out non-finite; check the inputs.")
        outputs["inertiaRatio"] = out("ratio", inertia_ratio, "1")
        steps.append(step("inertiaRatio", "J_ref/J_M", "ratio", inertia_ratio, "1"))
        trace += f"; ÷ {shown('inertia', rotor, 'kg·cm²')} = {inertia_ratio:.4g}"
    return result(outputs, steps, trace)


register_formula(
    {
        "id": "servo.inertia-ratio.v1",
        "keywords": [
            "관성비",
            "부하 관성비",
            "관성 모멘트비",
            "로터 관성",
            "환산 관성",
            "서보 선정",
            "inertia ratio",
            "inertia mismatch",
            "load to motor inertia",
            "rotor inertia",
            "reflected inertia",
        ],
        "title": "부하·로터 관성비 (감속비 반영)",
        "titleEn": "Load-to-rotor inertia ratio through a reduction",
        "domain": "서보 모터",
        "summary": "Load inertia reflected to the motor shaft through the reduction ratio and its ratio to the motor rotor inertia, the inertia ratio used in servo and stepper motor selection.",
        "latex": r"J_{\mathrm{ref}}=\frac{J_L}{i^2},\quad \frac{J_{\mathrm{ref}}}{J_M}",
        "sourceIds": _source_ids("servo.inertia-ratio.v1"),
        "assumptions": [
            "loadInertia is the inertia on the load side of the reduction; ratio i is motor speed over load speed and defaults to 1 for a direct drive (give loadInertia already at the motor shaft and leave ratio out).",
            "Inertia on the motor shaft (coupling, pulley, gearbox input) is not divided by i²; add it to the reflected load with mechanics.sum-inertias.v1 before dividing, or give it as loadInertia with ratio 1.",
            "The allowable ratio depends on the motor, the drive and the tuning: about 10 or less is a common target for servo motors, and manufacturers state their own limits. A lower ratio is not always better; a very low one means an oversized motor.",
            "motorRotorInertia is optional: without it only reflectedLoadInertia is given, and inertiaRatio, which needs the rotor inertia, is left out.",
        ],
        "contract": contract(),
        "inputs": {
            "loadInertia": quantity("inertia", "kg·m²"),
            "motorRotorInertia": quantity("inertia", "kg·m²", required=False),
            "ratio": optional_quantity("ratio", "1", 1),
        },
        "outputs": {
            "reflectedLoadInertia": quantity("inertia", "kg·m²"),
            "inertiaRatio": quantity("ratio", "1", required=False),
        },
        "calculate": _inertia_ratio,
    }
)
