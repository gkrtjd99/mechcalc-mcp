"""Torque and power to accelerate an inertia from rest."""

from __future__ import annotations

from .. import numeric as num
from ..registry import register_formula
from .confirmed_scalar import is_explicitly_confirmed
from .helpers import q, qv


def _quantity_descriptor(kind, unit):
    return {
        "type": "quantity", "kind": kind, "unit": unit, "pressureReference": None,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": None, "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


def _confirmed_descriptor():
    return {
        "type": "boolean", "kind": None, "unit": None, "pressureReference": None,
        "required": True, "nullable": False, "when": None, "default": None,
        "allowedValues": [True], "numericDomain": "finite", "shape": None, "items": None,
    }  # fmt: skip


_common_inputs = {
    "loadInertiaAtMotorAxis": _quantity_descriptor("inertia", "kg·m²"),
    "targetAngularSpeed": _quantity_descriptor("angularSpeed", "rad/s"),
    "accelerationTime": _quantity_descriptor("time", "s"),
    "conditionsConfirmed": _confirmed_descriptor(),
}
_contract = {
    "schemaVersion": "fa.calc.graph-port-contract.v1",
    "status": "complete",
    "inputGroups": [],
}
_common_assumptions = [
    "정지 상태에서 목표 속도까지 일정한 각가속도로 가속하며, 입력 속도는 0 이상의 회전 크기입니다.",
    "부하 관성과 토크는 입력 속도와 같은 모터 축을 기준으로 합니다. 기어가 있으면 관성과 토크의 축 환산은 입력 전에 수행합니다.",
    "직결 또는 이상적인 무손실 전달 모델입니다. 효율, 외력, 마찰, 기어 손실 및 전기적 손실은 별도로 평가합니다.",
    "회전 방향이나 구동기의 정격·피크 제한을 판정하지 않습니다. 적용 조건을 입력자가 확인해야 합니다.",
]


def _read_base(inputs):
    inertia = qv(inputs, "loadInertiaAtMotorAxis", "inertia")
    speed = qv(inputs, "targetAngularSpeed", "angularSpeed")
    time = qv(inputs, "accelerationTime", "time")
    if not is_explicitly_confirmed(inputs.get("conditionsConfirmed")):
        raise num.InputRangeError("정지 출발, 일정 가속 및 같은 축의 관성 조건을 확인해야 합니다.")
    if inertia < 0 or speed < 0 or time <= 0:
        raise num.InputRangeError("부하 관성과 목표 각속도는 0 이상, 가속 시간은 양수여야 합니다.")
    acceleration = num.div(speed, time)
    if not num.is_finite(acceleration) or (speed > 0 and acceleration == 0):
        raise num.InputRangeError("각가속도를 유한하게 표현할 수 없습니다.")
    load_inertial_torque = inertia * acceleration
    if not num.is_finite(load_inertial_torque) or (
        inertia > 0 and acceleration > 0 and load_inertial_torque == 0
    ):
        raise num.InputRangeError("부하 관성 토크를 유한하게 표현할 수 없습니다.")
    return {
        "inertia": inertia,
        "speed": speed,
        "time": time,
        "acceleration": acceleration,
        "loadInertialTorque": load_inertial_torque,
    }


def _inertia_torque(inputs, _context=None):
    base = _read_base(inputs)
    motor_inertia = qv(inputs, "motorRotorInertia", "inertia")
    if motor_inertia < 0:
        raise num.InputRangeError("모터 로터 관성은 0 이상이어야 합니다.")
    motor_torque = motor_inertia * base["acceleration"]
    total_torque = base["loadInertialTorque"] + motor_torque
    if (
        not num.is_finite(motor_torque)
        or not num.is_finite(total_torque)
        or (motor_inertia > 0 and base["acceleration"] > 0 and motor_torque == 0)
    ):
        raise num.InputRangeError("모터 또는 합산 관성 토크를 유한하게 표현할 수 없습니다.")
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
    {
        "id": "mechanics.rest-to-speed-inertia-torque.v1",
        "title": "정지에서 목표 회전속도까지의 관성 가속 토크",
        "titleEn": "Inertial acceleration torque from rest to target rotational speed",
        "domain": "공통 역학",
        "summary": "정지에서 일정하게 가속하는 부하 관성과 모터 로터 관성의 각 축 토크를 분리합니다.",
        "latex": r"T_{a,L}=J_L\frac{\omega}{t_a},\qquad T_{a,\mathrm{total}}=(J_L+J_M)\frac{\omega}{t_a}",
        "sourceIds": ["SRC-THK-ACCELERATION-TORQUE-01", "SRC-UTK-ROTATIONAL-POWER-01"],
        "contract": _contract,
        "assumptions": [
            *_common_assumptions,
            "모터 관성 및 부하 관성은 중복 없이 각각 모터축 기준입니다. 산출 토크는 관성 성분만이며 저항 부하 토크가 아닙니다.",
        ],
        "inputs": {**_common_inputs, "motorRotorInertia": _quantity_descriptor("inertia", "kg·m²")},
        "outputs": {
            "angularAcceleration": _quantity_descriptor("angularAcceleration", "rad/s²"),
            "loadInertialTorque": _quantity_descriptor("torque", "N·m"),
            "totalInertialTorque": _quantity_descriptor("torque", "N·m"),
        },
        "calculate": _inertia_torque,
    }
)


def _acceleration_end_power(inputs, _context=None):
    base = _read_base(inputs)
    load_torque = qv(inputs, "loadTorqueMagnitude", "torque")
    if load_torque < 0:
        raise num.InputRangeError("부하 토크는 회전에 저항하는 0 이상의 크기여야 합니다.")
    load_power = load_torque * base["speed"]
    end_power = base["loadInertialTorque"] * base["speed"]
    if (
        not num.is_finite(load_power)
        or not num.is_finite(end_power)
        or (load_torque > 0 and base["speed"] > 0 and load_power == 0)
        or (base["loadInertialTorque"] > 0 and base["speed"] > 0 and end_power == 0)
    ):
        raise num.InputRangeError("부하 또는 가속 종료 관성 출력을 유한하게 표현할 수 없습니다.")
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
    {
        "id": "mechanics.acceleration-end-load-power.v1",
        "title": "회전 부하 출력과 가속 종료 시 부하 관성 출력",
        "titleEn": "Rotary load power and load inertia power at the end of acceleration",
        "domain": "공통 역학",
        "summary": "목표 속도에서 저항 부하 출력과 가속 종료 순간의 부하 관성 출력을 구분합니다.",
        "latex": r"P_L=T_L\omega,\qquad P_{a,\mathrm{end}}=J_L\omega^2/t_a",
        "sourceIds": ["SRC-THK-ACCELERATION-TORQUE-01", "SRC-UTK-ROTATIONAL-POWER-01"],
        "contract": _contract,
        "assumptions": [
            *_common_assumptions,
            "부하 토크는 회전에 저항하는 음이 아닌 크기이며 목표 속도에서의 기계 출력으로 계산합니다.",
            "관성 출력은 가속이 끝나는 순간의 부하 관성 성분입니다. 가속 구간 평균 출력이 아닙니다.",
            "부하 관성 출력에는 모터 로터 관성, 저항 부하 출력 및 손실이 포함되지 않으며 장치의 총 정격 출력을 의미하지 않습니다.",
        ],
        "inputs": {**_common_inputs, "loadTorqueMagnitude": _quantity_descriptor("torque", "N·m")},
        "outputs": {
            "loadPower": _quantity_descriptor("power", "W"),
            "accelerationEndLoadInertialPower": _quantity_descriptor("power", "W"),
        },
        "calculate": _acceleration_end_power,
    }
)
