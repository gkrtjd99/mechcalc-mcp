# Z축 구동 검토

| 프로젝트 | 문서번호 | 개정 | 일자 |
|---|---|---|---|
| Gantry line 2 | CALC-Z-001 | A | 2026-12-28 |

| 작성 | 검토 | 승인 |
|---|---|---|
|  |  |  |

엔진 `mechcalc 0.3.1` · formula pack `1.10.0` · graph `calcgraph_52dc55843babd771c9615ed17f3a473f` · fingerprint `sha256:67fdf4c24c6a…`

## 1. 주요 결과

| 단계 | 결과 | 값 | 판정 |
|---|---|---|---|
| current | **전류 (current)** | **0.2234 A** | – |

## 2. 입력 목록

| 단계 | 입력 | 값 | 구분 | 비고 |
|---|---|---|---|---|
| screw | 저항력 (resistingForce) | 300 N | 제공값 |  |
| screw | 가속력 (accelerationForce) | 0 N | 기본값 |  |
| screw | 리드 (lead) | 10 mm | 제공값 |  |
| screw | 효율 (efficiency) | 0.9 | **가정값** | 일반적인 볼스크류 효율 |
| screw | 예압 토크 (preloadTorque) | 0 N·m | 기본값 |  |
| gear | 부하 각속도 (loadAngularSpeed) | 300 rpm | 제공값 |  |
| gear | 부하 토크 (loadTorque) | 0.5305 N·m | 연결값 | screw.loadTorque |
| gear | 부하 관성 (loadInertia) | 0.0002 kg·m² | 제공값 |  |
| gear | 비 (ratio) | 5 | 제공값 |  |
| gear | 효율 (efficiency) | 0.95 | 제공값 |  |
| current | 토크 (torque) | 0.1117 N·m | 연결값 | gear.motorLoadTorque |
| current | 토크 상수 (torqueConstant) | 0.5 N·m/A | 제공값 |  |

## 3. 확인 필요

- `screw.efficiency` (효율) = 0.9 — 가정값: 일반적인 볼스크류 효율

## 4. 검토 메모

- `gear` 단계의 공식 검증 등급: **review_required (검토 대기)**.
- `current` 단계의 공식 검증 등급: **review_required (검토 대기)**.

## 5. 계산

### 5.1 볼스크류 저항 부하 토크 (screw)

공식 `ballscrew.load-torque.v2` · 검증 **golden_tested (기준 예제 시험)** (선정용) · 참고 [1] [2]

$$
T_L=\frac{(F_r+F_a)P_h}{2\pi\eta}+T_p
$$

| 입력 | 값 | 구분 |
|---|---|---|
| 저항력 (resistingForce) | 300 N | 제공값 |
| 가속력 (accelerationForce) | 0 N | 기본값 |
| 리드 (lead) | 10 mm | 제공값 |
| 효율 (efficiency) | 0.9 | **가정값** |
| 예압 토크 (preloadTorque) | 0 N·m | 기본값 |

```text
T_load = 300×0.01/(2π×0.9) + 0 = 0.5305164769729844 N·m
  resisting-force torque: F_r P_h / (2 pi eta) = 0.5305 N·m
  부하 토크: T_load = T_resist + T_preload = 0.5305 N·m
```

| 결과 | 값 |
|---|---|
| 부하 토크 (loadTorque) | 0.5305 N·m |

**가정**
- resistingForce에는 중력, 마찰, 외력만 포함합니다.
- accelerationForce 기본값은 0이므로 기존 저항 토크 계산은 유지됩니다.
- accelerationForce를 입력하면 해당 직선 질량의 가속 토크가 이미 포함됩니다. 같은 질량의 Jα를 다시 더하지 않습니다.
- 직선 하중 전달효율은 저항력과 가속력 모두에 적용합니다. 모터축 측 회전 관성 토크는 이 효율 경계 밖에서 별도로 더합니다.
- 효율은 선택한 운전 방향의 값입니다.

**적용 조건**
- 모터가 회전을 직선 운동으로 바꾸는 나사를 구동하는 경우
- 효율은 구동 방향 기준으로 지정된 경우

**한계**
- 카탈로그에 예압 토크와 씰 토크가 제시되면 별도로 더함
- 음의 부하(역구동)도 효율로 나눔. 모터 선정에는 보수적이지만 회생 토크를 과대평가하므로 회생·제동 에너지 계산에는 쓰지 않음

### 5.2 감속기 속도·토크·관성 변환 (gear)

공식 `gearbox.kinematics.v1` · 검증 **review_required (검토 대기)** (참고용) · 참고 –

$$
\omega_m=i\omega_L,\quad T_m=\frac{T_L}{i\eta},\quad J_{\mathrm{ref}}=\frac{J_L}{i^2}
$$

| 입력 | 값 | 구분 |
|---|---|---|
| 부하 각속도 (loadAngularSpeed) | 300 rpm | 제공값 |
| 부하 토크 (loadTorque) | 0.5305 N·m | 연결값: screw.loadTorque |
| 부하 관성 (loadInertia) | 0.0002 kg·m² | 제공값 |
| 비 (ratio) | 5 | 제공값 |
| 효율 (efficiency) | 0.95 | 제공값 |

| 결과 | 값 |
|---|---|
| 모터 각속도 (motorAngularSpeed) | 1500 rpm (157.1 rad/s) |
| 모터 부하 토크 (motorLoadTorque) | 0.1117 N·m |
| 환산 관성 (reflectedInertia) | 8e-06 kg·m² |

**가정**
- loadAngularSpeed, loadTorque, loadInertia 중 필요한 것만 넣으면 그에 맞는 출력만 나옵니다. efficiency는 loadTorque를 넣을 때만 필요합니다.
- 이 공식은 부하 쪽 값을 모터 쪽으로 환산한다. 모터 회전수와 토크에서 출력 회전수와 토크를 구하려면 gearbox.output-from-motor.v1을 쓴다.

**적용 조건**
- 없음.

**한계**
- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.
- 음의 부하(역구동)도 효율로 나눔. 모터 선정에는 보수적이지만 회생 토크를 과대평가하므로 회생·제동 에너지 계산에는 쓰지 않음

### 5.3 토크 상수 기반 모터 전류 (current)

공식 `servo.current-from-torque.v1` · 검증 **review_required (검토 대기)** (참고용) · 참고 –

$$
I = \frac{T}{K_t}
$$

| 입력 | 값 | 구분 |
|---|---|---|
| 토크 (torque) | 0.1117 N·m | 연결값: gear.motorLoadTorque |
| 토크 상수 (torqueConstant) | 0.5 N·m/A | 제공값 |

| 결과 | 값 |
|---|---|
| 전류 (current) | 0.2234 A |

**가정**
- 없음.

**적용 조건**
- 없음.

**한계**
- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

## 6. 참고문헌

1. SRC-BALLSCREW-03 — 외부 하중에 의한 마찰 토크와 가속에 필요한 별도의 토크
2. SRC-MOTOR-01 — 볼스크류의 부하 토크와 별도의 가속 토크

## 7. 재현

`verify_calculation` 도구나 `mechcalc.report.verify(replay)`로 다시 계산할 수 있습니다. 같은 엔진이면 fingerprint가 같습니다.

```json
{
 "schema": "mechcalc.replay.v1",
 "engine": {
  "name": "mechcalc",
  "version": "0.3.1",
  "formulaPackVersion": "1.10.0"
 },
 "graphId": "calcgraph_52dc55843babd771c9615ed17f3a473f",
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
     "assumption": "일반적인 볼스크류 효율"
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
