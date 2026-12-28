# Z-axis drive check

Engine `mechcalc 0.2.0` · formula pack `1.8.0` · graph `calcgraph_d6ef6d8ab86326655eeb7ecb983bbb20` · fingerprint `sha256:67fdf4c24c6a…`

## Results

| step | result | value |
|---|---|---|
| screw | loadTorque | 0.5305 N·m |
| gear | motorAngularSpeed | 1500 rpm (157.1 rad/s) |
| gear | motorLoadTorque | 0.1117 N·m |
| gear | reflectedInertia | 8e-06 kg·m² |
| current | **current** | **0.2234 A** |

## Assumed values

These were not given and should be confirmed:

- `screw.efficiency` = 0.9: typical ball screw

## Review notes

- Step `gear` uses a formula marked **review_required**.
- Step `current` uses a formula marked **review_required**.

## 1. Ball screw resisting load torque

Step `screw` · formula `ballscrew.load-torque.v2` · verification **golden_tested** (sizing)

$$
T_L=\frac{(F_r+F_a)P_h}{2\pi\eta}+T_p
$$

| input | value | source |
|---|---|---|
| resistingForce | 300 N | given |
| accelerationForce | 0 N | formula default |
| lead | 10 mm | given |
| efficiency | 0.9 | assumed: typical ball screw |
| preloadTorque | 0 N·m | formula default |

```text
T_load = 300×0.01/(2π×0.9) + 0 = 0.5305164769729844 N·m
  resisting-force torque: F_r P_h / (2 pi eta) = 0.5305 N·m
  load torque: T_load = T_resist + T_preload = 0.5305 N·m
```

| result | value |
|---|---|
| **loadTorque** | 0.5305 N·m |

**Assumptions**

- resistingForce에는 중력, 마찰, 외력만 포함합니다.
- accelerationForce 기본값은 0이므로 기존 저항 토크 계산은 유지됩니다.
- accelerationForce를 입력하면 해당 직선 질량의 가속 토크가 이미 포함됩니다. 같은 질량의 Jα를 다시 더하지 않습니다.
- 직선 하중 전달효율은 저항력과 가속력 모두에 적용합니다. 모터축 측 회전 관성 토크는 이 효율 경계 밖에서 별도로 더합니다.
- 효율은 선택한 운전 방향의 값입니다.

**Applicability**

- Motor drives a screw that converts rotation to translation
- Efficiency is specified for the driven direction

**Limitations**

- Add preload and seal torque separately when catalog data provides them
- Negative (overhauling) loads are also divided by efficiency; this is conservative for motor sizing but overstates regenerative torque, so do not use it for regeneration or braking energy.

**Sources**

- SRC-BALLSCREW-03: Frictional torque due to an external load and separate torque required for acceleration
- SRC-MOTOR-01: Ball-screw load torque and separate acceleration torque

## 2. Gearbox speed, torque and inertia conversion

Step `gear` · formula `gearbox.kinematics.v1` · verification **review_required** (indicative)

$$
\omega_m=i\omega_L,\quad T_m=\frac{T_L}{i\eta},\quad J_{\mathrm{ref}}=\frac{J_L}{i^2}
$$

| input | value | source |
|---|---|---|
| loadAngularSpeed | 300 rpm | given |
| loadTorque | 0.5305 N·m | from screw |
| loadInertia | 0.0002 kg·m² | given |
| ratio | 5 | given |
| efficiency | 0.95 | given |

| result | value |
|---|---|
| **motorAngularSpeed** | 1500 rpm (157.1 rad/s) |
| **motorLoadTorque** | 0.1117 N·m |
| **reflectedInertia** | 8e-06 kg·m² |

**Limitations**

- Do not use this formula for release decisions until an equation-level review is complete.
- Negative (overhauling) loads are also divided by efficiency; this is conservative for motor sizing but overstates regenerative torque, so do not use it for regeneration or braking energy.

## 3. Motor current from torque constant

Step `current` · formula `servo.current-from-torque.v1` · verification **review_required** (indicative)

$$
I = \frac{T}{K_t}
$$

| input | value | source |
|---|---|---|
| torque | 0.1117 N·m | from gear |
| torqueConstant | 0.5 N·m/A | given |

| result | value |
|---|---|
| **current** | 0.2234 A |

**Limitations**

- Do not use this formula for release decisions until an equation-level review is complete.

## Reproduce

Recompute this sheet with the `verify_calculation` tool, or with `mechcalc.report.verify(replay)`. The same engine gives the same fingerprint.

```json
{
 "schema": "mechcalc.replay.v1",
 "engine": {
  "name": "mechcalc",
  "version": "0.2.0",
  "formulaPackVersion": "1.8.0"
 },
 "graphId": "calcgraph_d6ef6d8ab86326655eeb7ecb983bbb20",
 "fingerprint": "sha256:67fdf4c24c6a4062d3f3def81142a750e8af005b02eda55a77dce252ee08e176",
 "nodes": [
  {
   "id": "screw",
   "formulaId": "ballscrew.load-torque.v2",
   "inputs": {
    "resistingForce": {
     "value": 300,
     "unit": "N",
     "source": "user_message"
    },
    "lead": {
     "value": 10,
     "unit": "mm",
     "source": "user_message"
    },
    "efficiency": {
     "value": 0.9,
     "unit": "1",
     "source": "explicit_assumption",
     "assumption": "typical ball screw"
    }
   }
  },
  {
   "id": "gear",
   "formulaId": "gearbox.kinematics.v1",
   "inputs": {
    "loadAngularSpeed": {
     "value": 300,
     "unit": "rpm",
     "source": "user_message"
    },
    "loadTorque": {
     "fromNode": "screw",
     "output": "loadTorque"
    },
    "loadInertia": {
     "value": 0.0002,
     "unit": "kg·m²",
     "source": "user_message"
    },
    "ratio": {
     "value": 5,
     "unit": "1",
     "source": "user_message"
    },
    "efficiency": {
     "value": 0.95,
     "unit": "1",
     "source": "user_message"
    }
   }
  },
  {
   "id": "current",
   "formulaId": "servo.current-from-torque.v1",
   "inputs": {
    "torque": {
     "fromNode": "gear",
     "output": "motorLoadTorque"
    },
    "torqueConstant": {
     "value": 0.5,
     "unit": "N·m/A",
     "source": "user_message"
    }
   }
  }
 ],
 "formulaVersions": {
  "screw": null,
  "gear": null,
  "current": null
 }
}
```
