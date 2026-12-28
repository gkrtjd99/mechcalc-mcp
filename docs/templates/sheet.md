# Z-axis drive check

| Project | Document | Revision | Date |
|---|---|---|---|
| Gantry line 2 | CALC-Z-001 | A | 2026-12-28 |

| Prepared | Checked | Approved |
|---|---|---|
|  |  |  |

Engine `mechcalc 0.3.1` · formula pack `1.10.0` · graph `calcgraph_47307345b7273d48798a7ff5275bd826` · fingerprint `sha256:67fdf4c24c6a…`

## 1. Key results

| step | result | value | check |
|---|---|---|---|
| current | **current** | **0.2234 A** | – |

## 2. Input register

| step | input | value | provenance | note |
|---|---|---|---|---|
| screw | resistingForce | 300 N | given |  |
| screw | accelerationForce | 0 N | default |  |
| screw | lead | 10 mm | given |  |
| screw | efficiency | 0.9 | **assumed** | typical ball screw |
| screw | preloadTorque | 0 N·m | default |  |
| gear | loadAngularSpeed | 300 rpm | given |  |
| gear | loadTorque | 0.5305 N·m | linked | screw.loadTorque |
| gear | loadInertia | 0.0002 kg·m² | given |  |
| gear | ratio | 5 | given |  |
| gear | efficiency | 0.95 | given |  |
| current | torque | 0.1117 N·m | linked | gear.motorLoadTorque |
| current | torqueConstant | 0.5 N·m/A | given |  |

## 3. To confirm

- `screw.efficiency` = 0.9 — assumed: typical ball screw

## 4. Review notes

- `gear` uses a formula marked **review_required**.
- `current` uses a formula marked **review_required**.

## 5. Calculation

### 5.1 Ball screw resisting load torque (screw)

formula `ballscrew.load-torque.v2` · verification **golden_tested** (sizing) · references [1] [2]

$$
T_L=\frac{(F_r+F_a)P_h}{2\pi\eta}+T_p
$$

| input | value | provenance |
|---|---|---|
| resistingForce | 300 N | given |
| accelerationForce | 0 N | default |
| lead | 10 mm | given |
| efficiency | 0.9 | **assumed** |
| preloadTorque | 0 N·m | default |

```text
T_load = 300×0.01/(2π×0.9) + 0 = 0.5305164769729844 N·m
  resisting-force torque: F_r P_h / (2 pi eta) = 0.5305 N·m
  load torque: T_load = T_resist + T_preload = 0.5305 N·m
```

| result | value |
|---|---|
| loadTorque | 0.5305 N·m |

**Assumptions**
- resistingForce includes only gravity, friction and external forces.
- accelerationForce defaults to 0, so the existing resisting torque calculation is unchanged.
- When accelerationForce is entered, the acceleration torque of that linear mass is already included. Do not add Jα for the same mass again.
- The linear load transmission efficiency applies to both the resisting and acceleration forces. Rotational inertia torque on the motor shaft side is added separately, outside this efficiency boundary.
- Efficiency is the value for the selected operating direction.

**Applicability**
- Motor drives a screw that converts rotation to translation
- Efficiency is specified for the driven direction

**Limitations**
- Add preload and seal torque separately when catalog data provides them
- Negative (overhauling) loads are also divided by efficiency; this is conservative for motor sizing but overstates regenerative torque, so do not use it for regeneration or braking energy.

### 5.2 Gearbox speed, torque and inertia conversion (gear)

formula `gearbox.kinematics.v1` · verification **review_required** (indicative) · references –

$$
\omega_m=i\omega_L,\quad T_m=\frac{T_L}{i\eta},\quad J_{\mathrm{ref}}=\frac{J_L}{i^2}
$$

| input | value | provenance |
|---|---|---|
| loadAngularSpeed | 300 rpm | given |
| loadTorque | 0.5305 N·m | linked: screw.loadTorque |
| loadInertia | 0.0002 kg·m² | given |
| ratio | 5 | given |
| efficiency | 0.95 | given |

| result | value |
|---|---|
| motorAngularSpeed | 1500 rpm (157.1 rad/s) |
| motorLoadTorque | 0.1117 N·m |
| reflectedInertia | 8e-06 kg·m² |

**Assumptions**
- Give any of loadAngularSpeed, loadTorque and loadInertia; only the matching outputs are given. efficiency is needed only with loadTorque.
- This converts load-side values to the motor side. For output speed and torque from the motor speed and torque, use gearbox.output-from-motor.v1.

**Applicability**
- None.

**Limitations**
- Do not use this formula for release decisions until an equation-level review is complete.
- Negative (overhauling) loads are also divided by efficiency; this is conservative for motor sizing but overstates regenerative torque, so do not use it for regeneration or braking energy.

### 5.3 Motor current from torque constant (current)

formula `servo.current-from-torque.v1` · verification **review_required** (indicative) · references –

$$
I = \frac{T}{K_t}
$$

| input | value | provenance |
|---|---|---|
| torque | 0.1117 N·m | linked: gear.motorLoadTorque |
| torqueConstant | 0.5 N·m/A | given |

| result | value |
|---|---|
| current | 0.2234 A |

**Assumptions**
- None.

**Applicability**
- None.

**Limitations**
- Do not use this formula for release decisions until an equation-level review is complete.

## 6. References

1. SRC-BALLSCREW-03 — Frictional torque due to an external load and separate torque required for acceleration
2. SRC-MOTOR-01 — Ball-screw load torque and separate acceleration torque

## 7. Reproduce

Recompute with the `verify_calculation` tool or `mechcalc.report.verify(replay)`; the same engine gives the same fingerprint.

```json
{
 "schema": "mechcalc.replay.v1",
 "engine": {
  "name": "mechcalc",
  "version": "0.3.1",
  "formulaPackVersion": "1.10.0"
 },
 "graphId": "calcgraph_47307345b7273d48798a7ff5275bd826",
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
  "ballscrew.load-torque.v2": "v2",
  "gearbox.kinematics.v1": "v1",
  "servo.current-from-torque.v1": "v1"
 }
}
```
