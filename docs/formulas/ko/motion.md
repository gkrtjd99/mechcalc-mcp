# 운동 프로파일

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../motion.md)

- [정지-정지 회전 사다리꼴·삼각형 프로파일](#motionangular-trapezoidal-profilev1)
- [명령 펄스 주파수](#motioncommand-pulse-frequencyv1)
- [등각가속 구간 평균 각속도와 각가속도](#motionconstant-angular-acceleration-segmentv1)
- [등가속 직선 구간 평균 속도와 가속도](#motionconstant-linear-acceleration-segmentv1)
- [평균 속도·시간·거리 일관성 검증](#motionlinear-average-speed-consistencyv2)
- [회전 구간 시간에서 최대 회전속도](#motionpeak-speed-from-angular-timingv1)
- [직선 이동의 부호 있는 수직 변위](#motionsigned-vertical-displacementv1)
- [정지-정지 사다리꼴·삼각형 운동 프로파일](#motiontrapezoidal-profilev1)

<a id="motionangular-trapezoidal-profilev1"></a>
### 정지-정지 회전 사다리꼴·삼각형 프로파일 (Rest-to-rest rotary trapezoidal/triangular profile)

`motion.angular-trapezoidal-profile.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

```math
\theta_a=\frac{\omega_p^2}{2\alpha},\quad \theta_d=\frac{\omega_p^2}{2\delta}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `angle` | 각도 | rad | 필수 |  |
| `maximumAngularSpeed` | 각속도 | rad/s | 필수 |  |
| `angularAcceleration` | 각가속도 | rad/s² | 필수 |  |
| `angularDeceleration` | 각가속도 | rad/s² | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `profileType` | 텍스트 | – |
| `peakAngularSpeed` | 각속도 | rad/s |
| `accelerationTime` | 시간 | s |
| `constantTime` | 시간 | s |
| `decelerationTime` | 시간 | s |
| `totalTime` | 시간 | s |

**가정**

- 시작 속도와 종료 속도는 0입니다.
- 가속도와 감속도는 일정합니다.

**적용 조건**

- 정지-정지 회전
- 일정 각가속도와 일정 각감속도

**한계**

- 저크는 제한하지 않음

**근거**

- 정지-정지 이동에 대한 등가속도 운동학의 회전형.
- `SRC-MOTOR-01`: 가감속 운전 패턴과 가속 토크
- `SRC-BALLSCREW-01`: 가속·등속·감속 구간 정의

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "motion.angular-trapezoidal-profile.v1",
  "inputs": {
    "angle": "? rad",
    "maximumAngularSpeed": "? rpm",
    "angularAcceleration": "? rad/s²",
    "angularDeceleration": "? rad/s²"
  }
}
```

</details>

<a id="motioncommand-pulse-frequencyv1"></a>
### 명령 펄스 주파수 (Command pulse frequency)

`motion.command-pulse-frequency.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

선형 이송 속도와 명령 펄스 하나당 이동거리로 명령 펄스 주파수를 계산합니다.

```math
f=\frac{v}{\Delta l}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `speed` | 속도 | m/s | 필수 |  |
| `distancePerPulse` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `frequency` | 진동수 | Hz |

**가정**

- 속도는 방향이 아닌 0 이상의 크기입니다. 방향 신호는 별도로 제어합니다.
- 입력 이동거리는 명령 펄스 하나에 대응하며 감속비와 전자 기어를 이미 반영한 양입니다.
- 계산된 주파수는 이상 명령값이며 드라이브의 실제 주파수 한계나 입력 사양 검증을 포함하지 않습니다.

**적용 조건**

- 속도 크기는 음수가 아니고, 지령 펄스당 이동량은 양수
- 감속비와 전자 기어는 이미 지령 펄스당 이동량에 반영되어 있음

**한계**

- 방향, 드라이브 입력 주파수 한계, 펄스 인터페이스 호환성은 판단하지 않음
- 펄스 수는 무차원이며, 길이 입력은 지령 펄스 1개당 값임

**근거**

- 이송 속도와 지령 펄스당 이동량으로 구한 지령 펄스 주파수.
- `SRC-MITSUBISHI-COMMAND-PULSE-01`: https://www.mitsubishielectric.com/dl/fa/document/manual/school_text/sh030278eng/sh030278enga.pdf, 1.2.1절, 볼스크류 위치결정, Vs=V/A
- 기준 테스트: `mitsubishi-command-pulse-frequency`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "motion.command-pulse-frequency.v1",
  "inputs": {
    "speed": "? m/s",
    "distancePerPulse": "? mm"
  }
}
```

</details>

<a id="motionconstant-angular-acceleration-segmentv1"></a>
### 등각가속 구간 평균 각속도와 각가속도 (Mean angular velocity and angular acceleration of a constant angular acceleration segment)

`motion.constant-angular-acceleration-segment.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

같은 축의 초기·최종 각속도와 경과시간으로 등각가속 구간의 부호 있는 평균 각속도와 각가속도를 계산합니다.

```math
\bar\omega=\frac{\omega_i+\omega_f}{2},\qquad\alpha=\frac{\omega_f-\omega_i}{\Delta t}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `startAngularSpeed` | 각속도 | rad/s | 필수 |  |
| `endAngularSpeed` | 각속도 | rad/s | 필수 |  |
| `duration` | 시간 | s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `averageAngularSpeed` | 각속도 | rad/s |
| `angularAcceleration` | 각가속도 | rad/s² |

**가정**

- 회전축은 고정되어 있고 초기·최종 각속도는 같은 축과 동일한 양의 방향을 기준으로 한 부호 있는 값입니다.
- 구간 동안 각가속도는 일정하며 각속도는 시간에 따라 선형으로 변합니다.
- duration은 구간의 양의 경과시간이며 속도가 0을 통과하는 역전도 부호 그대로 포함합니다.
- 구간 평균 속도는 순간 최대 속도나 절댓값 평균이 아니며, 전달비와 축 환산을 추정하지 않습니다.

**적용 조건**

- 일정 각가속도, 고정 축
- 시작·종료 각속도는 같은 축과 같은 부호 규약을 따름

**한계**

- 평균은 부호를 고려한 값이며 크기의 평균이 아님
- 감속비를 추정하거나 축 매핑을 검증하지 않음

**근거**

- 일정 각가속도 구간의 부호 있는 평균 각속도와 각가속도.
- `SRC-OPENSTAX-ANGULAR-SEGMENT-01`: https://openstax.org/books/university-physics-volume-1/pages/10-2-rotation-with-constant-angular-acceleration, 식 10.9 및 10.11
- 기준 테스트: `openstax-constant-angular-segment`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "motion.constant-angular-acceleration-segment.v1",
  "inputs": {
    "startAngularSpeed": "? rpm",
    "endAngularSpeed": "? rpm",
    "duration": "? s"
  }
}
```

</details>

<a id="motionconstant-linear-acceleration-segmentv1"></a>
### 등가속 직선 구간 평균 속도와 가속도 (Mean velocity and acceleration of a constant-acceleration linear segment)

`motion.constant-linear-acceleration-segment.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

같은 직선축의 초기·최종 속도와 경과시간으로 등가속 구간의 부호 있는 평균 속도와 가속도를 계산합니다.

```math
\bar v=\frac{v_i+v_f}{2},\qquad a=\frac{v_f-v_i}{\Delta t}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `startSpeed` | 속도 | m/s | 필수 |  |
| `endSpeed` | 속도 | m/s | 필수 |  |
| `duration` | 시간 | s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `averageSpeed` | 속도 | m/s |
| `acceleration` | 가속도 | m/s² |

**가정**

- 초기·최종 속도는 같은 직선축과 동일한 양의 방향을 기준으로 한 부호 있는 값입니다.
- 구간 동안 가속도는 일정하며 속도는 시간에 따라 선형으로 변합니다.
- duration은 양의 경과시간이며 속도가 0을 통과하는 역전도 부호 그대로 포함합니다.
- 구간 평균 속도는 순간 최고속도나 절댓값 평균이 아니며, 정역전 시 총 이동거리는 별도 계산합니다.

**적용 조건**

- 일정 가속도; 양 끝 속도는 같은 축과 같은 부호 규약을 따름
- 시간은 양수

**한계**

- 부호 있는 평균 속도는 평균 속력 크기나 방향 반전 시의 총 이동 경로 길이가 아님

**근거**

- 일정 가속도 구간의 부호 있는 평균 직선 속도와 가속도.
- `SRC-OPENSTAX-LINEAR-SEGMENT-01`: https://openstax.org/books/university-physics-volume-1/pages/3-4-motion-with-constant-acceleration, 식 3.11–3.12
- 기준 테스트: `openstax-constant-linear-segment`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "motion.constant-linear-acceleration-segment.v1",
  "inputs": {
    "startSpeed": "? m/s",
    "endSpeed": "? m/s",
    "duration": "? s"
  }
}
```

</details>

<a id="motionlinear-average-speed-consistencyv2"></a>
### 평균 속도·시간·거리 일관성 검증 (Average speed, time and distance consistency check)

`motion.linear-average-speed-consistency.v2` · 선정용 · **golden_tested** (기준 예제로 시험함)

입력 속도를 편도 평균 속도로 정의하고 거리/시간 항등식을 강제합니다.

```math
v_{\mathrm{mean}} = \frac{s}{t},\quad s_{\mathrm{implied}}=v_{\mathrm{mean}}t
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `distance` | 길이 | m | 필수 |  |
| `averageSpeed` | 속도 | m/s | 필수 |  |
| `targetMoveTime` | 시간 | s | 필수 |  |
| `tolerance` | 비율 | – | 선택; 기본값 0.05 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `impliedDistance` | 길이 | m |
| `requiredAverageSpeed` | 속도 | m/s |
| `validation` | 판정 목록 | – |

**가정**

- averageSpeed는 최고속도나 종단속도가 아니라 편도 평균 속도입니다.

**적용 조건**

- 속도 입력은 전체 스트로크 평균 속도임

**한계**

- 최고 속도와 충돌 속도는 별도 입력이 필요함

**근거**

- 거리 = 입력한 평균 속도 × 이동 시간 항등식을 확인함. 일치하지 않으면 입력 조건 위반으로 봄.
- `SRC-MOTOR-01`: 표준 속도 계산: 속도는 거리를 시간으로 나눈 값
- 기준 테스트: `motion-average-speed-consistency`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "motion.linear-average-speed-consistency.v2",
  "inputs": {
    "distance": "? mm",
    "averageSpeed": "? m/s",
    "targetMoveTime": "? s",
    "tolerance": "0.05  (optional; default 0.05)"
  }
}
```

</details>

<a id="motionpeak-speed-from-angular-timingv1"></a>
### 회전 구간 시간에서 최대 회전속도 (Peak rotational speed from rotary move time)

`motion.peak-speed-from-angular-timing.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

회전각 크기와 정착·가감속 시간을 포함한 전체 시간으로 사다리꼴 운동의 최고 각속도를 역산합니다.

```math
\omega_p=\frac{\theta}{T-t_s-\frac12(t_a+t_d)}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `angle` | 각도 | rad | 필수 |  |
| `totalTime` | 시간 | s | 필수 |  |
| `settlingTime` | 시간 | s | 필수 |  |
| `accelerationTime` | 시간 | s | 필수 |  |
| `decelerationTime` | 시간 | s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `peakAngularSpeed` | 각속도 | rad/s |
| `constantTime` | 시간 | s |

**가정**

- 정지에서 시작해 정지하며, 가속과 감속은 각각 일정합니다. 정착 시간은 회전이 종료된 후입니다.
- 회전각은 방향을 제외한 음이 아닌 크기입니다. 방향은 별도로 제어합니다.
- 전체 시간은 정착·가속·감속 시간의 합 이상입니다. 유한한 0이 아닌 회전에는 가속·감속 시간이 각각 양수여야 합니다.
- 삼각형 속도 프로파일(등속 시간 0)은 포함하지만 순간적인 속도 점프는 포함하지 않습니다.

**적용 조건**

- 정지에서 시작해 정지로 끝나며, 가속과 감속은 일정함
- 정정(settling)은 회전 후에 이루어지며, 각도 크기는 음수가 아님

**한계**

- 방향이나 저크 제한 프로파일은 다루지 않음
- 모터 토크나 속도 한계는 검토하지 않음

**근거**

- 각변위와 정지-정지 사다리꼴 시간 배분으로 구한 최고 속도.
- `SRC-THK-ANGULAR-TIMING-01`: https://tech.thk.com/en/products/pdf/en_a15_008.pdf, PDF p.3, 가속·등속·감속 운동 면적
- 기준 테스트: `thk-peak-angular-speed-from-timing`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "motion.peak-speed-from-angular-timing.v1",
  "inputs": {
    "angle": "? rad",
    "totalTime": "? s",
    "settlingTime": "? s",
    "accelerationTime": "? s",
    "decelerationTime": "? s"
  }
}
```

</details>

<a id="motionsigned-vertical-displacementv1"></a>
### 직선 이동의 부호 있는 수직 변위 (Signed vertical displacement of a linear move)

`motion.signed-vertical-displacement.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

양의 이동 방향의 경사각으로 이동 전후 높이 차를 계산합니다.

```math
\Delta h=s\sin\theta
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `distance` | 길이 | m | 필수 |  |
| `incline` | 각도 | rad | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `verticalDisplacement` | 길이 | m |

**가정**

- incline은 양의 이동 방향에 대한 부호 있는 경사각입니다.
- +90°는 상승, -90°는 하강, 0°는 수평입니다.

**적용 조건**

- 경사각은 수평에서 잰 값임
- 각도의 부호는 양의 이동 방향을 따름

**한계**

- 이 식은 지령 이동이 상승인지 하강인지 추정하지 않음

**근거**

- 부호 있는 이동 거리를 수직축에 직교 투영한 값.
- `SRC-MOTOR-01`: 경사축 힘 모델과 부호 있는 이동 방향
- 기준 테스트: `regen-horizontal`, `regen-descending`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "motion.signed-vertical-displacement.v1",
  "inputs": {
    "distance": "? mm",
    "incline": "? rad"
  }
}
```

</details>

<a id="motiontrapezoidal-profilev1"></a>
### 정지-정지 사다리꼴·삼각형 운동 프로파일 (Rest-to-rest trapezoidal/triangular motion profile)

`motion.trapezoidal-profile.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

거리, 제한 속도, 가속도와 감속도로 정지-정지 운동 구간을 계산합니다.

```math
s_a=\frac{v_p^2}{2a},\quad s_d=\frac{v_p^2}{2d},\quad s=s_a+s_c+s_d
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `distance` | 길이 | m | 필수 |  |
| `maximumSpeed` | 속도 | m/s | 필수 |  |
| `acceleration` | 가속도 | m/s² | 필수 |  |
| `deceleration` | 가속도 | m/s² | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `profileType` | 텍스트 | – |
| `peakSpeed` | 속도 | m/s |
| `accelerationTime` | 시간 | s |
| `constantTime` | 시간 | s |
| `decelerationTime` | 시간 | s |
| `totalTime` | 시간 | s |
| `accelerationDistance` | 길이 | m |
| `constantDistance` | 길이 | m |
| `decelerationDistance` | 길이 | m |

**가정**

- 시작 속도와 종료 속도는 0입니다.
- 가속 구간과 감속 구간의 가속도는 일정합니다.
- 저크 제한은 적용하지 않습니다.

**적용 조건**

- 정지에서 정지까지의 점대점 이동
- 일정 가속 구간과 일정 감속 구간

**한계**

- 저크는 제한하지 않음
- 진동이나 정정 시간이 설계를 좌우하면 S자 곡선 모델을 사용함

**근거**

- THK 공식 운전 조건 식과 독립적인 운동학 항등식.
- `SRC-BALLSCREW-01`: 볼스크류의 사용 조건(Conditions of the Ball Screw): 가속·등속·감속 거리
- `SRC-MOTION-02`: 사다리꼴 프로파일은 직선 가속과 직선 감속을 사용함
- 기준 테스트: `motion-profile-trapezoidal`, `motion-profile-triangular`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "motion.trapezoidal-profile.v1",
  "inputs": {
    "distance": "? mm",
    "maximumSpeed": "? m/s",
    "acceleration": "? m/s²",
    "deceleration": "? m/s²"
  }
}
```

</details>
