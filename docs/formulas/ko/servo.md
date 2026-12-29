# 서보 모터·드라이버

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../servo.md)

- [수직축 브레이크·정지 유지 토크](#servobrake-holding-torquev1)
- [원심 팬·펌프의 동적 상사 부하 토크](#servocentrifugal-load-torque-affinityv1)
- [토크 상수 기반 모터 전류](#servocurrent-from-torquev1)
- [왕복 사이클 실효(RMS) 토크](#servocycle-rms-torquev1)
- [모터 권선 등가 전압](#servoelectrical-voltagev1)
- [제공 곡선 부재 시 서보 토크 상한 근사](#servoestimated-torque-envelopev2)
- [부하·로터 관성비 (감속비 반영)](#servoinertia-ratiov1)
- [감속·수직 이동 회생 가능 에너지](#servoregeneration-energyv2)
- [서보 구간별 피크·실효 토크](#servotorque-profilev2)

<a id="servobrake-holding-torquev1"></a>
### 수직축 브레이크·정지 유지 토크 (Vertical axis brake and holding torque)

`servo.brake-holding-torque.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

수직축을 정지 상태로 유지하는 데 필요한 축 토크를 계산합니다. 안내면 저항을 입력하면 제공된(예시) 정지 유지 토크식 Ts=(mg−f)Ph/(2πη)와 같은 형태가 됩니다.

```math
T_b = \frac{\max(0,mg|\sin\theta|-f)P_h}{2\pi i\eta}S
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass` | 질량 | kg | 필수 |  |
| `travelPerRevolution` | 길이 | m | 필수 |  |
| `gearRatio` | 비율 | – | 선택; 기본값 1 |  |
| `efficiency` | 비율 | – | 필수 |  |
| `safetyFactor` | 비율 | – | 필수 |  |
| `guideResistance` | 힘 | N | 선택; 기본값 0 N |  |
| `incline` | 각도 | rad | 선택; 기본값 1.5707963267948966 rad |  |
| `holdingMass` | 질량 | kg | 선택; 기본값은 `mass`과 같음 |  |
| `candidateBrakeTorque` | 토크 | N·m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `requiredBrakeTorque` | 토크 | N·m |
| `netHoldingForce` | 힘 | N |
| `holdingMass` | 질량 | kg |
| `candidateTorqueRatio` | 비율 | – |
| `candidateVerdict` | 텍스트 | – |

**가정**

- 브레이크는 정지 유지용입니다. 동적 제동 능력은 별도 검증합니다.
- guideResistance(f)는 정지 상태에서 확실히 인정할 수 있는 안내면 저항입니다. 기본값 0 은 저항 크레딧을 인정하지 않는 보수적 설정입니다.
- 예시 선정예(수직 반송장치, 정지 유지 토크 Ts=658 N·mm)는 f 를 빼고 S=1 로 계산합니다. 같은 입력을 주면 엔진도 동일한 값을 냅니다.
- mg·|sinθ| − f 가 음수면 명시된 저항을 인정하는 이 모델에서 순 유지력은 0 으로 처리합니다.
- incline(θ)은 선택 입력이며 기본값 90°(수직축)입니다. 기본값에서 sinθ=1 이므로 기존 동작과 완전히 같습니다. 수평축(0°)에서는 유지 토크가 0 이 됩니다.
- holdingMass 는 정지 상태에서 실제로 걸리는 질량입니다(예: 워크를 내려놓아 테이블 질량만 남는 조건). 0 이거나 지정하지 않으면 mass 를 사용합니다. 예시 수직 선정예는 워크 질량 m2=0 인 40 kg 조건으로 Ts 를 계산합니다.
- η는 정방향 효율이며 분모에 두는 이 값은 역구동 토크를 직접 계산한 값이 아니라 보수적 추정입니다. 실제 역구동에는 제조사의 역효율과 기어 전달 조건이 필요합니다.
- 이 식은 중력과 명시된 안내 저항만 다룹니다. 외력, 정지 후 하중 변화, 충격, 브레이크의 실제 장착 축·마모·동작 조건과 비상 제동은 별도 검토합니다.
- 감속비 gearRatio i(모터 회전수 / 구동축 회전수)는 기본값 1로, 직결 구동축에 단 브레이크로 봅니다.
- 생각해 둔 브레이크가 충분한지 보려면 candidateBrakeTorque에 그 브레이크의 정격 정지 유지 토크를 requiredBrakeTorque와 같은 축 기준으로 넣어 주세요. 비 T_candidate/T_b와, 그 비가 1 이상이면 'sufficient', 아니면 'insufficient'인 candidateVerdict를 필요 토크와 함께 보여 줍니다.

**적용 조건**

- 명시적으로 지정한 축에서의 정지 상태 중력 유지 추정
- 가이드 저항은 별도로 근거를 확인한 정적 저항임

**한계**

- 정효율은 역효율과 다르며, 이 추정값은 역구동 토크를 보증하지 않음
- 브레이크 정격, 마모, 비상 제동, 외부 하중, 신뢰성은 제조사별 검토가 필요함

**근거**

- 정방향 구동 효율을 사용한 유지 하중 추정값; 측정된 역구동 토크나 브레이크 적합성 판정이 아님.
- `SRC-BALLSCREW-03`: https://tech.thk.com/en/products/pdf/en_b15_006.pdf, 인쇄본 B15-7 식 1과 식 3에서 구동 토크와 역구동 토크를 구분함
- `SRC-DRIVE-01`: https://www.yaskawa.com/delegate/getAttachment?cmd=documents&documentId=YEA-SIA-S800-32.2&documentName=YEA-SIA-S800-32.2.pdf, 5.4.4절 유지 브레이크(holding brake)
- 기준 테스트: `test_defaults_for_gear_ratio_gravity_settling_and_vertical_move`, `test_brake_candidate_torque_ratio`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "servo.brake-holding-torque.v1",
  "inputs": {
    "mass": "? kg",
    "travelPerRevolution": "? mm",
    "gearRatio": "1  (optional; default 1)",
    "efficiency": "?",
    "safetyFactor": "?",
    "guideResistance": "0 N  (optional; default 0 N)",
    "incline": "1.5707963267948966 rad  (optional; default 1.5707963267948966 rad)",
    "holdingMass": "? kg  (optional; defaults to mass)",
    "candidateBrakeTorque": "? N·m  (optional)"
  }
}
```

</details>

<a id="servocentrifugal-load-torque-affinityv1"></a>
### 원심 팬·펌프의 동적 상사 부하 토크 (Centrifugal fan/pump load torque by dynamic similarity)

`servo.centrifugal-load-torque-affinity.v1` · 선정용 · **estimate_only** (대략적인 선정용 추정)

동적 상사가 성립하는 정상 운전 범위에서 기준점과 목표 속도 크기로 유체 부하 토크의 크기를 추정합니다.

```math
T=T_{\mathrm{ref}}\left(\frac{|\omega|}{\omega_{\mathrm{ref}}}\right)^2
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `referenceTorque` | 토크 | N·m | 필수 |  |
| `referenceSpeed` | 각속도 | rad/s | 필수 |  |
| `speedMagnitude` | 각속도 | rad/s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `torqueMagnitude` | 토크 | N·m |

**가정**

- 원심 팬 또는 펌프에서 같은 유체·밀도·임펠러 형상과 기하학적 크기를 사용하고 기준점과 목표점 사이에 정상 동적 상사 법칙이 유효한 근사입니다.
- 기준 토크는 동일한 부하 축·동일 효율 적용 단계의 유체 부하 토크 크기이며, referenceSpeed는 0보다 큰 그 기준점의 속도 크기입니다.
- speedMagnitude는 방향 부호가 없는 속도 크기이며, 출력도 토크 크기입니다. 역회전에서 같은 곡선이 성립하는지와 토크 방향은 판단하지 않습니다.
- 정양정·고정 마찰·기동 토크가 큰 시스템 전체나 효율 변화에 따른 모터축 토크를 이 식만으로 일반화하지 않습니다.
- 실제 운전점, 캐비테이션, 장치의 속도·토크·온도 한계와 모터 선정 적합성은 별도 검증해야 합니다.

**적용 조건**

- 동일한 유체, 형상, 부하 축, 토크 효율 단
- 정상 상태이며 동역학적으로 상사한 원심 팬 또는 펌프 부하

**한계**

- 정수두, 고정 마찰, 모터 손실, 효율 변화는 제외함
- 역회전 성능이나 장치 운전 한계는 추정하지 않음

**근거**

- 동역학적으로 상사한 속도에서의 원심 유체 부하 토크 크기.
- `SRC-DOE-CENTRIFUGAL-AFFINITY-01`: https://www.energy.gov/sites/prod/files/2014/04/f15/amo_motors_guidebook_web.pdf, 8장 가변 토크 원심 팬 및 펌프
- 기준 테스트: `doe-centrifugal-torque-affinity`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "servo.centrifugal-load-torque-affinity.v1",
  "inputs": {
    "referenceTorque": "? N·m",
    "referenceSpeed": "? rpm",
    "speedMagnitude": "? rpm"
  }
}
```

</details>

<a id="servocurrent-from-torquev1"></a>
### 토크 상수 기반 모터 전류 (Motor current from torque constant)

`servo.current-from-torque.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
I = \frac{T}{K_t}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `torque` | 토크 | N·m | 필수 |  |
| `torqueConstant` | 토크 상수 | N·m/A | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `current` | 전류 | A |

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "servo.current-from-torque.v1",
  "inputs": {
    "torque": "? N·m",
    "torqueConstant": "? N·m/A"
  }
}
```

</details>

<a id="servocycle-rms-torquev1"></a>
### 왕복 사이클 실효(RMS) 토크 (Reciprocating cycle effective (RMS) torque)

`servo.cycle-rms-torque.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

왕로 3구간, 복로 3구간, 정지 구간을 하나의 사이클로 묶어 제곱-시간 가중 실효 토크와 피크 토크를 계산합니다. 편도 모드에서는 복로 구간을 제외해 기존 servo.torque-profile.v2 와 같은 4구간 결과를 냅니다.

```math
T_{\mathrm{rms}}=\sqrt{\frac{\sum_i T_i^2 t_i}{\sum_i t_i}},\quad i \in \{\text{3 outbound},\ \text{3 return},\ \text{dwell}\}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `cycleMode` | 텍스트 | – | 선택; 기본값 one-way | `one-way`, `round-trip` |
| `forwardAccelerationTorque` | 토크 | N·m | 필수 |  |
| `forwardConstantTorque` | 토크 | N·m | 필수 |  |
| `forwardDecelerationTorque` | 토크 | N·m | 필수 |  |
| `returnAccelerationTorque` | 토크 | N·m | `cycleMode` = `round-trip`일 때만 |  |
| `returnConstantTorque` | 토크 | N·m | `cycleMode` = `round-trip`일 때만 |  |
| `returnDecelerationTorque` | 토크 | N·m | `cycleMode` = `round-trip`일 때만 |  |
| `holdingTorque` | 토크 | N·m | 선택; 기본값 0 N·m |  |
| `accelerationTime` | 시간 | s | 필수 |  |
| `constantTime` | 시간 | s | 필수 |  |
| `decelerationTime` | 시간 | s | 필수 |  |
| `dwellTime` | 시간 | s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `cycleRmsTorque` | 토크 | N·m |
| `cyclePeakTorque` | 토크 | N·m |
| `cycleTime` | 시간 | s |
| `motionTime` | 시간 | s |
| `dutyRatio` | 비율 | – |
| `segmentCount` | 수 | – |
| `segmentTable` | 객체 | – |

**가정**

- 각 구간의 토크는 그 구간에서 일정한 값으로 근사합니다.
- cycleMode='round-trip' 이면 복로(하강·복귀) 3구간을 포함해 7구간(왕로 3 + 복로 3 + 정지 1)으로 계산합니다. 예시 수직 반송장치 선정예의 실효토크 산출 구간 구성과 같습니다. 복로 3구간 토크는 0으로 가정하지 않으므로 이 모드에서는 모두 입력해야 하며, 실제로 0이면 0을 명시합니다.
- cycleMode='one-way' 이면 복로 구간을 제외하고 왕로 3구간 + 정지 1구간만 사용합니다(기존 동작).
- dwellTime 은 1 사이클 전체의 정지 시간 합입니다. 양단 정지처럼 정지가 2회면 motion.duty-cycle-plan.v1 이 dwellTime×dwellCount 로 합산한 값을 넣습니다.
- holdingTorque는 정지 중 모터가 실제로 내는 토크이며 기계 브레이크의 정격 토크와 다릅니다. 독립 브레이크가 하중을 유지하고 모터가 무여자되면 모터의 holdingTorque는 0입니다.
- 복로 구간 토크의 부호는 그대로 제곱되므로 왕로·복로 구간 라벨의 가·감속 대응 관계가 바뀌어도 결과는 같습니다.
- 전체 주기는 0초보다 커야 하며 피크는 시간이 0보다 큰 실제 구간에서만 계산합니다.

**적용 조건**

- 구간별로 일정한 토크 구간
- 정지(dwell) 입력값은 한 사이클 전체의 총 정지 시간임
- 전진·복귀 이동 시간이 대칭임
- 정지 구간 토크는 실제 모터 토크를 의미함; 모터 무여자 상태에서 별도의 기계식 브레이크가 하중을 유지하는 경우 모터 토크는 0에 해당함

**한계**

- 구간 토크에는 방향에 따른 부하 토크가 이미 포함되어 있어야 하며, 공식이 이를 도출하지 않음
- 모터 열적 디레이팅과 토크-속도 한계는 별도로 검토함

**근거**

- 전체 듀티 사이클에 대해 토크 제곱을 시간으로 가중한 RMS 토크: 전진 3구간, 복귀 3구간, 실제 모터 유지 토크를 적용한 정지 구간.
- `SRC-BALLSCREW-01`: 수직 반송 선정 예제: 상승, 하강, 정지 구간에 대한 실효 토크
- `SRC-MOTOR-02`: 운전 사이클에 대한 실효(RMS) 토크
- 기준 테스트: `thk-bs-vertical-transfer`, `thk-bs-horizontal-highspeed`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "servo.cycle-rms-torque.v1",
  "inputs": {
    "cycleMode": "one-way  (optional; default one-way)",
    "forwardAccelerationTorque": "? N·m",
    "forwardConstantTorque": "? N·m",
    "forwardDecelerationTorque": "? N·m",
    "returnAccelerationTorque": "? N·m  (only when cycleMode = round-trip)",
    "returnConstantTorque": "? N·m  (only when cycleMode = round-trip)",
    "returnDecelerationTorque": "? N·m  (only when cycleMode = round-trip)",
    "holdingTorque": "0 N·m  (optional; default 0 N·m)",
    "accelerationTime": "? s",
    "constantTime": "? s",
    "decelerationTime": "? s",
    "dwellTime": "? s"
  }
}
```

</details>

<a id="servoelectrical-voltagev1"></a>
### 모터 권선 등가 전압 (Motor winding equivalent voltage)

`servo.electrical-voltage.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
V = IR + L\frac{dI}{dt} + K_e\omega
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `current` | 전류 | A | 필수 |  |
| `resistance` | 저항 | Ω | 필수 |  |
| `inductance` | 인덕턴스 | H | 필수 |  |
| `currentDerivative` | 수 | – | 선택; 기본값 0 |  |
| `backEmfConstant` | 역기전력 상수 | V·s/rad | 필수 |  |
| `angularSpeed` | 각속도 | rad/s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `requiredVoltage` | 전압 | V |

**가정**

- 단순 등가 권선 모델입니다.
- AC 서보의 실제 전압 검증은 제공된 드라이브 모델을 우선합니다.

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "servo.electrical-voltage.v1",
  "inputs": {
    "current": "? A",
    "resistance": "? Ω",
    "inductance": "? H",
    "currentDerivative": "0  (optional; default 0)",
    "backEmfConstant": "? V·s/rad",
    "angularSpeed": "? rpm"
  }
}
```

</details>

<a id="servoestimated-torque-envelopev2"></a>
### 제공 곡선 부재 시 서보 토크 상한 근사 (Approximate servo torque limit without supplied torque curves)

`servo.estimated-torque-envelope.v2` · 참고용 · **estimate_only** (대략적인 선정용 추정)

제공 곡선이 없을 때만 정격속도 이하 정토크와 정출력 가정을 적용합니다. 결과는 예비 비교용 근사입니다.

```math
T(n)=\begin{cases}T_0,&n\le n_r\\T_0\frac{n_r}{n},&n_r<n\le n_{\mathrm{max}}\\0,&n>n_{\mathrm{max}}\end{cases}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `operatingSpeed` | 각속도 | rad/s | 필수 |  |
| `ratedTorque` | 토크 | N·m | 선택 |  |
| `peakTorque` | 토크 | N·m | 선택 |  |
| `ratedSpeed` | 각속도 | rad/s | 필수 |  |
| `maximumSpeed` | 각속도 | rad/s | 필수 |  |
| `curveMode` | 텍스트 | – | 선택; 기본값 constant-power-above-rated | `constant-power-above-rated`, `constant-torque-to-max` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `continuousAvailableTorque` | 토크 | N·m |
| `peakAvailableTorque` | 토크 | N·m |
| `speedFactor` | 비율 | – |
| `region` | 텍스트 | – |

**가정**

- 제공 토크-속도 곡선이 제공되지 않은 예비 산정 모델입니다.
- 정격속도 이하에서는 입력 토크를 유지하고, 정격속도 초과 구간은 정출력으로 근사합니다.
- 최종 선정은 제공 토크-속도 곡선의 연속·피크 운전영역으로 다시 검증해야 합니다.
- ratedTorque와 peakTorque는 각각 선택 입력이지만 적어도 하나는 필요합니다. continuousAvailableTorque에는 ratedTorque가, peakAvailableTorque에는 peakTorque가 필요하며, 해당 토크가 없으면 그 결과는 빠집니다.

**적용 조건**

- 예비 비교용으로만 사용
- 정격 토크, 피크 토크, 정격 속도, 최고 속도 데이터를 알고 있음

**한계**

- 결과는 제조사 곡선이 아님
- 설계 확정이나 구매 결정에 사용하지 않음

**근거**

- 제조사 곡선이 없을 때에 한해, 정격 속도 이하에서는 정격 토크를, 정격 속도 초과에서는 정출력 가정을 사용함.
- `SRC-MOTOR-02`: 모터 선정 시 필요 토크를 실제 속도-토크 곡선과 비교하여 검토함
- `SRC-MOTOR-01`: 필요 속도, 부하 토크, 가속 토크, 피크 토크, RMS 토크 산정 절차
- 기준 테스트: `test_torque_envelope_one_torque`, `test_torque_envelope_both_torques`, `servo-estimated-torque-envelope`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "servo.estimated-torque-envelope.v2",
  "inputs": {
    "operatingSpeed": "? rpm",
    "ratedTorque": "? N·m  (optional)",
    "peakTorque": "? N·m  (optional)",
    "ratedSpeed": "? rpm",
    "maximumSpeed": "? rpm",
    "curveMode": "constant-power-above-rated  (optional; default constant-power-above-rated)"
  }
}
```

</details>

<a id="servoinertia-ratiov1"></a>
### 부하·로터 관성비 (감속비 반영) (Load-to-rotor inertia ratio through a reduction)

`servo.inertia-ratio.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

감속비로 모터 축에 환산한 부하 관성과, 이를 모터 로터 관성으로 나눈 관성비를 구한다. 서보·스테핑 모터 선정에 쓰는 값이다.

```math
J_{\mathrm{ref}}=\frac{J_L}{i^2},\quad \frac{J_{\mathrm{ref}}}{J_M}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `loadInertia` | 관성 모멘트 | kg·m² | 필수 |  |
| `motorRotorInertia` | 관성 모멘트 | kg·m² | 선택 |  |
| `ratio` | 비율 | – | 선택; 기본값 1 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `reflectedLoadInertia` | 관성 모멘트 | kg·m² |
| `inertiaRatio` | 비율 | – |

**가정**

- loadInertia는 감속기 부하 쪽 관성이다. ratio i는 모터 회전수를 부하 회전수로 나눈 값이며, 직결 구동이면 기본값 1을 쓴다(모터 축 기준 관성을 loadInertia로 주고 ratio는 생략).
- 모터 축에 붙은 관성(커플링, 풀리, 감속기 입력부)은 i²로 나누지 않는다. mechanics.sum-inertias.v1로 환산 부하 관성에 더한 뒤 나누거나, ratio 1로 두고 loadInertia에 넣는다.
- 허용 관성비는 모터, 드라이버, 튜닝에 따라 다르다. 서보 모터는 보통 10 이하를 목표로 하며, 제조사마다 자체 한계를 제시한다. 관성비가 낮을수록 늘 좋은 것은 아니며, 너무 낮으면 모터가 과대 선정된 것이다.
- motorRotorInertia는 선택 입력입니다. 없으면 reflectedLoadInertia만 계산하고, 로터 관성이 필요한 inertiaRatio는 빠집니다.

**적용 조건**

- 감속비가 일정한 강체 전동
- 부하 관성을 감속기 부하 쪽 값으로 입력

**한계**

- 허용 관성비는 모터·드라이버 제조사가 정한다
- 컴플라이언스(비틀림 강성)와 백래시는 고려하지 않는다

**근거**

- 관성비는 부하 관성을 모터 관성으로 나눈 값이며, 감속기를 넣으면 부하 관성은 감속비의 제곱만큼 줄어든다.
- `SRC-MCT-INERTIA-RATIO-01`: https://www.motioncontroltips.com/how-do-i-determine-what-gear-ratio-i-need-for-servo-system/, 'Why inertia ratio is important' 절과 'How the gear ratio affects the inertia ratio' 절
- 기준 테스트: `test_reflected_inertia_without_rotor`, `test_inertia_ratio_with_rotor`, `test_inertia_ratio_through_a_reduction`, `test_inertia_ratio_direct_drive`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "servo.inertia-ratio.v1",
  "inputs": {
    "loadInertia": "? kg·m²",
    "motorRotorInertia": "? kg·m²  (optional)",
    "ratio": "1  (optional; default 1)"
  }
}
```

</details>

<a id="servoregeneration-energyv2"></a>
### 감속·수직 이동 회생 가능 에너지 (Recoverable regenerative energy from deceleration and vertical motion)

`servo.regeneration-energy.v2` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

회전 운동에너지 감소와 부호가 있는 중력 위치에너지 변화를 합산합니다.

```math
E_{\mathrm{removed}}=\frac12J(\omega_i^2-\omega_f^2)-mg\Delta h,\quad E_{\mathrm{regen}}=\max(0,E_{\mathrm{removed}})\eta_r
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `totalInertia` | 관성 모멘트 | kg·m² | 필수 |  |
| `initialAngularSpeed` | 각속도 | rad/s | 필수 |  |
| `finalAngularSpeed` | 각속도 | rad/s | 선택; 기본값 0 rad/s |  |
| `movingMass` | 질량 | kg | 선택 |  |
| `verticalDisplacement` | 길이 | m | 선택; 기본값 0 m |  |
| `recoveryEfficiency` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `rotationalEnergyReleased` | 에너지 | J |
| `gravitationalEnergyReleased` | 에너지 | J |
| `mechanicalEnergyReleased` | 에너지 | J |
| `regenerativeEnergy` | 에너지 | J |

**가정**

- verticalDisplacement는 종료 높이에서 시작 높이를 뺀 값입니다.
- 하강은 음수이고 상승은 양수입니다.
- verticalDisplacement는 기본값 0(수평축 또는 회전축)이며, movingMass는 이 값이 0이 아닐 때만 필요합니다.
- DC 버스, 저항기, 공유 버스의 실제 허용 에너지는 제공된 자료로 별도 검증합니다.
- finalAngularSpeed의 기본값은 0으로, 정지할 때까지 감속하는 경우입니다.
- recoveryEfficiency는 선택 입력입니다. 없으면 회전·위치·전체 방출 에너지를 계산하고, 효율이 필요한 regenerativeEnergy는 빠집니다.

**적용 조건**

- 부호 있는 수직 변위를 알고 있음
- 초기 및 최종 각속도를 알고 있음

**한계**

- 드라이브 손실과 DC 버스 공유는 제조사별 확정 전 검토가 필요함

**근거**

- 운동 에너지와 중력 위치 에너지의 감소량에 회수 가능 효율을 곱하고, 0 미만은 0으로 처리한 값.
- `SRC-DRIVE-01`: 감속 중인 관성 및 수직 하중으로부터의 회생 에너지 산정
- 기준 테스트: `test_regeneration_released_energy_to_standstill`, `test_regeneration_with_efficiency`, `regen-horizontal`, `regen-descending`, `test_defaults_for_gear_ratio_gravity_settling_and_vertical_move`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "servo.regeneration-energy.v2",
  "inputs": {
    "totalInertia": "? kg·m²",
    "initialAngularSpeed": "? rpm",
    "finalAngularSpeed": "0 rad/s  (optional; default 0 rad/s)",
    "movingMass": "? kg  (optional)",
    "verticalDisplacement": "0 m  (optional; default 0 m)",
    "recoveryEfficiency": "?  (optional)"
  }
}
```

</details>

<a id="servotorque-profilev2"></a>
### 서보 구간별 피크·실효 토크 (Servo peak and RMS torque by segment)

`servo.torque-profile.v2` · 선정용 · **golden_tested** (기준 예제로 시험함)

저항 부하 토크와 전체 관성의 가속·감속 토크를 분리해 구간별 토크와 RMS 토크를 계산합니다.

```math
T_a=T_L+J_T\alpha_a,\quad T_c=T_L,\quad T_d=T_L-J_T\alpha_d,\quad T_{\mathrm{rms}}=\sqrt{\frac{T_a^2t_a+T_c^2t_c+T_d^2t_d+T_h^2t_h}{t_a+t_c+t_d+t_h}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `loadTorque` | 토크 | N·m | 필수 |  |
| `holdingTorque` | 토크 | N·m | 선택; 기본값 0 N·m |  |
| `externalInertia` | 관성 모멘트 | kg·m² | 필수 |  |
| `motorInertia` | 관성 모멘트 | kg·m² | 필수 |  |
| `angularAcceleration` | 각가속도 | rad/s² | 필수 |  |
| `angularDeceleration` | 각가속도 | rad/s² | 선택; 기본값은 `angularAcceleration`과 같음 |  |
| `accelerationTime` | 시간 | s | 선택 |  |
| `constantTime` | 시간 | s | 선택 |  |
| `decelerationTime` | 시간 | s | 선택 |  |
| `dwellTime` | 시간 | s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `accelerationInertialTorque` | 토크 | N·m |
| `decelerationInertialTorque` | 토크 | N·m |
| `accelerationTorque` | 토크 | N·m |
| `constantTorque` | 토크 | N·m |
| `decelerationTorque` | 토크 | N·m |
| `holdingTorque` | 토크 | N·m |
| `peakTorque` | 토크 | N·m |
| `rmsTorque` | 토크 | N·m |

**가정**

- 각 구간의 토크는 일정한 값으로 근사합니다.
- loadTorque에는 관성 가속 성분이 포함되지 않습니다.
- angularAcceleration과 angularDeceleration은 크기로 사용하며 입력 부호는 운동 방향을 지정하지 않습니다.
- externalInertia와 motorInertia는 0 이상이며 전체 주기 시간은 0보다 커야 합니다.
- 피크 토크는 지속 시간이 0보다 큰 실제 구간에서만 계산합니다.
- 최종 선정에서는 제공된 토크-속도 곡선과 듀티 제한을 별도 검증합니다.
- 네 구간 시간은 선택 입력이며 rmsTorque에만 필요합니다. 없으면 구간별 토크와 모든 구간에 대한 피크 토크를 내고 rmsTorque는 생략합니다. 일부만 주면 거부합니다.

**적용 조건**

- 구간별로 일정한 토크 구간
- 지정된 모터축 환산 관성과 각가속도

**한계**

- 최종 확정에는 제조사 토크-속도 영역과 듀티 디레이팅을 사용함

**근거**

- 부하 토크 ± 전체 관성 × 각가속도, 그리고 시간 가중 RMS 토크.
- `SRC-MOTOR-01`: 토크는 부하 성분과 가속 성분으로 구성됨; 서보 모터의 실효 부하 토크
- `SRC-MOTOR-02`: 서보 모터 선정을 위한 최대 토크, 실효 토크, 관성 검토
- 기준 테스트: `servo-torque-profile-rms`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "servo.torque-profile.v2",
  "inputs": {
    "loadTorque": "? N·m",
    "holdingTorque": "0 N·m  (optional; default 0 N·m)",
    "externalInertia": "? kg·m²",
    "motorInertia": "? kg·m²",
    "angularAcceleration": "? rad/s²",
    "angularDeceleration": "? rad/s²  (optional; defaults to angularAcceleration)",
    "accelerationTime": "? s  (optional)",
    "constantTime": "? s  (optional)",
    "decelerationTime": "? s  (optional)",
    "dwellTime": "? s  (optional)"
  }
}
```

</details>
