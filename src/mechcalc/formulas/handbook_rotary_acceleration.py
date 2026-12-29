"""Torque and power to accelerate an inertia from rest."""

from __future__ import annotations

from .. import numeric as num
from .confirmed_scalar import confirmation_gate
from .helpers import q, qv, register_formula


def _quantity_descriptor(kind, unit):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": None,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


_common_inputs = {
    "loadInertiaAtMotorAxis": _quantity_descriptor("inertia", "kg·m²"),
    "targetAngularSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
    "accelerationTime": _quantity_descriptor("time", "s"),
}
_CONDITIONS = (
    "The shaft starts from standstill and accelerates at a constant angular acceleration to the "
    "target speed, and the load inertia is referred to the same shaft as the speed."
)
_contract = {
    "schemaVersion": "fa.calc.graph-port-contract.v1",
    "status": "complete",
    "inputGroups": [],
}
_common_assumptions = [
    "Accelerates from standstill to the target speed at constant angular acceleration; the input speed is a non-negative rotational magnitude.",
    "Load inertia and torque are referred to the motor shaft, the same shaft as the input speed. If there is a gear, refer inertia and torque to that shaft before input.",
    "Direct-drive or ideal lossless transmission model. Efficiency, external forces, friction, gear losses and electrical losses are evaluated separately.",
    "Rotation direction and the drive's rated and peak limits are not assessed. The user must confirm the conditions of application.",
]


def _read_base(inputs):
    inertia = qv(inputs, "loadInertiaAtMotorAxis", "inertia")
    speed = qv(inputs, "targetAngularSpeed", "angularSpeed")
    time = qv(inputs, "accelerationTime", "time")
    if inertia < 0 or speed < 0 or time <= 0:
        raise num.InputRangeError(
            "Load inertia and target angular speed must be at least 0, and acceleration time must be positive."
        )
    acceleration = num.div(speed, time)
    if not num.is_finite(acceleration) or (speed > 0 and acceleration == 0):
        raise num.InputRangeError("The angular acceleration is not finite.")
    load_inertial_torque = inertia * acceleration
    if not num.is_finite(load_inertial_torque) or (
        inertia > 0 and acceleration > 0 and load_inertial_torque == 0
    ):
        raise num.InputRangeError("The load inertia torque is not finite.")
    return {
        "inertia": inertia,
        "speed": speed,
        "time": time,
        "acceleration": acceleration,
        "loadInertialTorque": load_inertial_torque,
    }


def _inertia_torque(inputs, _context=None):
    base = _read_base(inputs)
    if "motorRotorInertia" not in inputs:
        # Without a separate rotor inertia, loadInertia is taken as the whole inertia.
        return {
            "outputs": {
                "angularAcceleration": q("angularAcceleration", base["acceleration"], "rad/s²"),
                "loadInertialTorque": q("torque", base["loadInertialTorque"], "N·m"),
            },
            "calculation": {
                "steps": [
                    {
                        "label": "angular acceleration",
                        "expression": "alpha = omega / ta",
                        "value": base["acceleration"],
                        "unit": "rad/s²",
                    },
                    {
                        "label": "load inertial torque",
                        "expression": "T_load = J_load alpha",
                        "value": base["loadInertialTorque"],
                        "unit": "N·m",
                    },
                ]
            },
        }
    motor_inertia = qv(inputs, "motorRotorInertia", "inertia")
    if motor_inertia < 0:
        raise num.InputRangeError("The motor rotor inertia must be at least 0.")
    motor_torque = motor_inertia * base["acceleration"]
    total_torque = base["loadInertialTorque"] + motor_torque
    if (
        not num.is_finite(motor_torque)
        or not num.is_finite(total_torque)
        or (motor_inertia > 0 and base["acceleration"] > 0 and motor_torque == 0)
    ):
        raise num.InputRangeError("The motor or total inertia torque is not finite.")
    return {
        "outputs": {
            "angularAcceleration": q("angularAcceleration", base["acceleration"], "rad/s²"),
            "loadInertialTorque": q("torque", base["loadInertialTorque"], "N·m"),
            "totalInertialTorque": q("torque", total_torque, "N·m"),
        },
        "calculation": {
            "steps": [
                {
                    "label": "angular acceleration",
                    "expression": "alpha = omega / ta",
                    "value": base["acceleration"],
                    "unit": "rad/s²",
                },
                {
                    "label": "load inertial torque",
                    "expression": "T_load = J_load alpha",
                    "value": base["loadInertialTorque"],
                    "unit": "N·m",
                },
                {
                    "label": "total inertial torque",
                    "expression": "T_total = (J_load+J_motor) alpha",
                    "value": total_torque,
                    "unit": "N·m",
                },
            ]
        },
    }


# THK A15-63 Eq.49 and University of Tennessee rotational kinematics.
register_formula(
    confirmation_gate(
        {
            "id": "mechanics.rest-to-speed-inertia-torque.v1",
            "title": "정지에서 목표 회전속도까지의 관성 가속 토크",
            "titleEn": "Inertial acceleration torque from rest to target rotational speed",
            "domain": "공통 역학",
            "summary": "Separates the shaft torques of the load inertia and the motor rotor inertia when accelerating uniformly from standstill.",
            "latex": r"T_{a,L}=J_L\frac{\omega}{t_a},\qquad T_{a,\mathrm{total}}=(J_L+J_M)\frac{\omega}{t_a}",
            "sourceIds": ["SRC-THK-ACCELERATION-TORQUE-01", "SRC-UTK-ROTATIONAL-POWER-01"],
            "contract": _contract,
            "assumptions": [
                *_common_assumptions,
                "Motor inertia and load inertia are each referred to the motor shaft without double counting. The calculated torque is the inertial component only, not the resisting load torque.",
                "motorRotorInertia is optional: without it, loadInertiaAtMotorAxis is taken as the whole inertia and totalInertialTorque is not given.",
            ],
            "inputs": {
                **_common_inputs,
                "motorRotorInertia": {
                    **_quantity_descriptor("inertia", "kg·m²"),
                    "required": False,
                },
            },
            "outputs": {
                "angularAcceleration": _quantity_descriptor("angularAcceleration", "rad/s²"),
                "loadInertialTorque": _quantity_descriptor("torque", "N·m"),
                "totalInertialTorque": {**_quantity_descriptor("torque", "N·m"), "required": False},
            },
            "calculate": _inertia_torque,
        },
        "conditionsConfirmed",
        _CONDITIONS,
    )
)


def _acceleration_end_power(inputs, _context=None):
    base = _read_base(inputs)
    load_torque = qv(inputs, "loadTorqueMagnitude", "torque")
    if load_torque < 0:
        raise num.InputRangeError(
            "The load torque must be a magnitude of at least 0 that resists rotation."
        )
    load_power = load_torque * base["speed"]
    end_power = base["loadInertialTorque"] * base["speed"]
    if (
        not num.is_finite(load_power)
        or not num.is_finite(end_power)
        or (load_torque > 0 and base["speed"] > 0 and load_power == 0)
        or (base["loadInertialTorque"] > 0 and base["speed"] > 0 and end_power == 0)
    ):
        raise num.InputRangeError(
            "The load output or the inertia output at the end of acceleration is not finite."
        )
    return {
        "outputs": {
            "loadPower": q("power", load_power, "W"),
            "accelerationEndLoadInertialPower": q("power", end_power, "W"),
        },
        "calculation": {
            "steps": [
                {
                    "label": "load power at target speed",
                    "expression": "P_L = T_L omega",
                    "value": load_power,
                    "unit": "W",
                },
                {
                    "label": "load inertial power at acceleration end",
                    "expression": "P_a,end = J_L omega² / ta",
                    "value": end_power,
                    "unit": "W",
                },
            ]
        },
    }


# P=torque*angular speed; acceleration-end inertial power uses load inertia only.
register_formula(
    confirmation_gate(
        {
            "id": "mechanics.acceleration-end-load-power.v1",
            "title": "회전 부하 출력과 가속 종료 시 부하 관성 출력",
            "titleEn": "Rotary load power and load inertia power at the end of acceleration",
            "domain": "공통 역학",
            "summary": "Separates the resisting load power at the target speed from the load inertia power at the instant acceleration ends.",
            "latex": r"P_L=T_L\omega,\qquad P_{a,\mathrm{end}}=J_L\omega^2/t_a",
            "sourceIds": ["SRC-THK-ACCELERATION-TORQUE-01", "SRC-UTK-ROTATIONAL-POWER-01"],
            "contract": _contract,
            "assumptions": [
                *_common_assumptions,
                "Load torque is a non-negative magnitude that resists rotation; the mechanical power is calculated at the target speed.",
                "The inertial power output is the load inertia component at the instant acceleration ends. It is not the average power over the acceleration segment.",
                "The load inertia power output excludes motor rotor inertia, resisting load power and losses, and does not represent the total rated power of the machine.",
            ],
            "inputs": {
                **_common_inputs,
                "loadTorqueMagnitude": _quantity_descriptor("torque", "N·m"),
            },
            "outputs": {
                "loadPower": _quantity_descriptor("power", "W"),
                "accelerationEndLoadInertialPower": _quantity_descriptor("power", "W"),
            },
            "calculate": _acceleration_end_power,
        },
        "conditionsConfirmed",
        _CONDITIONS,
    )
)
