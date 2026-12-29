# 볼스크류

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../ballscrew.md)

- [볼스크류 허용 축하중 운전영역](#ballscrewallowable-axial-load-envelopev1)
- [볼스크류축 가속 토크·모터 토크 (부하·관성 토크 한 번에)](#ballscrewaxis-acceleration-torquev1)
- [볼스크류 좌굴 허용하중 경간 운전영역](#ballscrewbuckling-load-envelopev2)
- [볼스크류 좌굴 허용하중 (완전형 오일러식)](#ballscrewbuckling-load-fullv1)
- [볼스크류 위험속도 경간 운전영역](#ballscrewcritical-speed-envelopev2)
- [볼스크류 위험속도 (완전형 Rayleigh식)](#ballscrewcritical-speed-fullv1)
- [볼스크류 DN 한계 회전수](#ballscrewdn-limitv2)
- [볼스크류 등가 평균 축하중 (deprecated)](#ballscrewequivalent-mean-loadv1)
- [모터 토크·볼스크류 제약 기반 최대 적재량](#ballscrewinverse-payloadv1)
- [하중계수를 반영한 볼스크류 정격 수명](#ballscrewlifev1)
- [직선 질량의 볼스크류축 환산 관성](#ballscrewlinear-mass-inertiav1)
- [볼스크류 저항 부하 토크](#ballscrewload-torquev2)
- [볼스크류 재료 허용 축하중](#ballscrewmaterial-allowable-loadv1)
- [볼스크류 사이클 평균 회전수](#ballscrewmean-rotation-speedv1)
- [볼스크류 축 이론 위치 분해능](#ballscrewposition-resolutionv1)
- [볼스크류 축 종합 위치결정정도](#ballscrewpositioning-accuracy-sumv1)
- [볼스크류 예압 기준토크](#ballscrewpreload-torquev1)
- [볼스크류 정격수명 시간 (평균 회전수 기준)](#ballscrewrated-life-hoursv1)
- [볼스크류축 최대 회전수·이송속도](#ballscrewspeed-envelopev1)
- [볼스크류 주행수명](#ballscrewtravel-lifev1)

<a id="ballscrewallowable-axial-load-envelopev1"></a>
### 볼스크류 허용 축하중 운전영역 (Ball screw allowable axial load envelope)

`ballscrew.allowable-axial-load-envelope.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

정적 안전율, 정격수명, 좌굴과 재료 허용하중 중 가장 작은 축하중을 계산합니다.

```math
F_{\mathrm{life}}=\frac{C_a}{f_w\left(\frac{60nL_h}{10^6}\right)^{1/3}},\quad F_{\mathrm{allow}}=\min\left(\frac{C_{0a}}{f_s},F_{\mathrm{life}},P_1,P_2\right)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `dynamicLoadRating` | 힘 | N | 필수 |  |
| `staticLoadRating` | 힘 | N | 필수 |  |
| `requiredStaticSafetyFactor` | 비율 | – | 필수 |  |
| `loadFactor` | 비율 | – | 필수 |  |
| `operatingSpeed` | 각속도 | rad/s | 필수 |  |
| `requiredLife` | 시간 | s | 필수 |  |
| `allowableBucklingLoad` | 힘 | N | 필수 |  |
| `allowableMaterialLoad` | 힘 | N | 필수 |  |
| `constantAxialLoadConfirmed` | 참/거짓 | – | 선택; 기본값 false |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `staticAllowableLoad` | 힘 | N |
| `lifeAllowableLoad` | 힘 | N |
| `allowableAxialLoad` | 힘 | N |
| `limitingSource` | 텍스트 | – |
| `conditionsCheck` | 판정 목록 | – |

**가정**

- 속도와 축하중은 요구 수명 동안 일정한 등가값입니다.
- 수명 식은 L10 기준입니다.
- 여기서 나오는 F_life 는 '이 값이 사이클 등가 평균 축하중(Fam)일 때' 요구 수명을 만족한다는 뜻입니다. 구간별로 하중이 변하거나 왕복으로 부호가 바뀌는 실제 사이클은 ballscrew.equivalent-mean-load.v2 로 Fam 을 먼저 구해 이 상한과 비교하십시오(분모는 사이클 전체 주행거리).
- allowableAxialLoad에 하나의 하중값을 비교하는 방식은 해당 값이 일정한 축하중일 때만 각 한계를 함께 확인합니다. 변동 하중에서는 Fam을 lifeAllowableLoad와 비교하고, 최대 정적하중·최대 압축하중을 각각 정적 정격 및 좌굴·재료 한계와 별도로 비교해야 합니다.
- loadFactor(f_w)는 1 이상이며 볼나사 수명식과 같은 규약입니다. 1은 운전 하중 보정을 더하지 않습니다.
- constantAxialLoadConfirmed는 선택 입력이며 기본값은 false입니다. 결과는 어느 경우에도 계산되며, constantAxialLoadConfirmed가 true가 될 때까지 conditionsCheck가 다음 조건이 확인되지 않았다고 경고합니다: 축하중과 회전수가 요구 수명 동안 일정하므로 하나의 하중을 allowableAxialLoad와 비교할 수 있습니다. 하중이 변하면 사이클 등가 평균 하중을 lifeAllowableLoad와 비교합니다.

**적용 조건**

- 축하중이 일정하다고 명시적으로 확인했고, 회전속도가 듀티 사이클을 대표하는 경우
- 요구 수명은 입력한 회전속도에서의 운전 시간으로 계산함
- THK 부하계수 fW >= 1

**한계**

- 예압을 반영한 수명과 방향이 바뀌는 하중은 제조사별 처리가 필요함
- 설치 오차와 윤활 상태에 따라 수명이 줄어들 수 있음

**근거**

- THK L10 볼스크류 수명식을 역산하고, 정정격하중·좌굴·재료 한계와 함께 검토함.
- `SRC-BALLSCREW-01`: L10 수명, 사용 수명 시간, 정적 안전율 선정 식
- `SRC-BALLSCREW-04`: 나사축의 허용 좌굴하중 및 허용 인장·압축하중
- `SRC-BALLSCREW-05`: 평균 축하중과 정격수명의 정의
- 기준 테스트: `ballscrew-inverse-life-load`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.allowable-axial-load-envelope.v1",
  "inputs": {
    "dynamicLoadRating": "? N",
    "staticLoadRating": "? N",
    "requiredStaticSafetyFactor": "?",
    "loadFactor": "?",
    "operatingSpeed": "? rpm",
    "requiredLife": "? s",
    "allowableBucklingLoad": "? N",
    "allowableMaterialLoad": "? N",
    "constantAxialLoadConfirmed": "false  (optional; default false)"
  }
}
```

</details>

<a id="ballscrewaxis-acceleration-torquev1"></a>
### 볼스크류축 가속 토크·모터 토크 (부하·관성 토크 한 번에) (Ball screw axis motor torque during acceleration (load and inertia torque in one step))

`ballscrew.axis-acceleration-torque.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

직결 볼스크류축이 가속할 때의 모터 토크. 각가속도 2π·a/Ph, 스크류 효율을 거친 마찰·외력의 부하 토크, 이동 질량과 스크류·커플링·모터의 관성 토크, 그 합계, 그리고 감속 중 토크를 구한다.

```math
\dot\omega=\frac{2\pi a}{P_h},\quad T_1=\frac{(\mu mg+F_{\mathrm{ext}})P_h}{2\pi\eta}+T_p,\quad J=m\left(\frac{P_h}{2\pi}\right)^2+J_s+J_c+J_m,\quad J_s=\frac{\pi\rho D^4L}{32},\quad T_k=T_1+J\dot\omega,\quad T_g=T_1-J\dot\omega
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `movingMass` | 질량 | kg | 필수 |  |
| `lead` | 길이 | m | 필수 |  |
| `efficiency` | 비율 | – | 필수 |  |
| `linearAcceleration` | 가속도 | m/s² | 선택 |  |
| `accelerationTime` | 시간 | s | 선택 |  |
| `linearSpeed` | 속도 | m/s | 선택 |  |
| `motorAngularSpeed` | 각속도 | rad/s | 선택 |  |
| `frictionCoefficient` | 비율 | – | 선택 |  |
| `frictionForce` | 힘 | N | 선택 |  |
| `externalForce` | 힘 | N | 선택; 기본값 0 N |  |
| `preloadTorque` | 토크 | N·m | 선택; 기본값 0 N·m |  |
| `screwInertia` | 관성 모멘트 | kg·m² | 선택 |  |
| `screwDiameter` | 길이 | m | 선택 |  |
| `screwLength` | 길이 | m | 선택 |  |
| `screwDensity` | 밀도 | kg/m³ | 선택; 기본값 7850 kg/m³ |  |
| `couplingInertia` | 관성 모멘트 | kg·m² | 선택; 기본값 0 kg·m² |  |
| `motorInertia` | 관성 모멘트 | kg·m² | 선택; 기본값 0 kg·m² |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `linearSpeed` | 속도 | m/s |
| `motorAngularSpeed` | 각속도 | rad/s |
| `linearAcceleration` | 가속도 | m/s² |
| `angularAcceleration` | 각가속도 | rad/s² |
| `frictionForce` | 힘 | N |
| `axialForce` | 힘 | N |
| `loadTorque` | 토크 | N·m |
| `screwInertia` | 관성 모멘트 | kg·m² |
| `linearMassInertia` | 관성 모멘트 | kg·m² |
| `totalInertia` | 관성 모멘트 | kg·m² |
| `linearInertiaTorque` | 토크 | N·m |
| `rotaryInertiaTorque` | 토크 | N·m |
| `inertiaTorque` | 토크 | N·m |
| `accelerationTorque` | 토크 | N·m |
| `decelerationTorque` | 토크 | N·m |

**가정**

- 스크류를 직결하거나 강성 커플링으로 구동한다(기어단 없음). 감속기가 있으면 먼저 부하를 모터축으로 환산한다(servo.inertia-ratio.v1, gearbox.kinematics.v1).
- frictionCoefficient μ(가이드 마찰, Ff = μ·m·g)와 frictionForce 중 하나까지만 입력한다. 둘 다 없으면 가이드 마찰은 0이다. externalForce(기본값 0)는 절삭력이나 가압력 같은 그 밖의 축방향 힘이다. 수직축이면 무게 m·g를 여기에 넣고 마찰은 빼둔다.
- THK·NSK 카탈로그처럼 부하 토크만 스크류 효율 η(볼스크류 0.9~0.95)로 나누고 이동 질량의 관성 토크는 나누지 않는다. 따라서 결과는 accelerationForce를 넣은 ballscrew.load-torque.v2가 아니라 두 카탈로그 식과 같다.
- 등속(linearAcceleration 0)에서는 스크류 관성이 필요 없다. screwInertia나 screwDiameter·screwLength 없이 입력하면 부하 토크를 구하고, 관성 토크는 0으로, screwInertia와 totalInertia는 결과에서 뺀다. 가속할 때는 screwInertia Js와, screwDiameter·screwLength 쌍 중 정확히 하나만 입력한다. 후자는 축을 호칭 지름의 속이 찬 원기둥으로 보고 π·ρ·D⁴·L/32로 계산하며, screwDensity는 강의 7850 kg/m³가 기본값이다. couplingInertia와 motorInertia는 기본값 0이며, 모터 자체 몫까지 넣으려면 모터 로터 관성을 더한다.
- preloadTorque(기본값 0)는 너트 예압 토크에 서포트 베어링·실 마찰을 더한 값으로, 부하 토크에 더한다. 구동계가 제동해야 하면 decelerationTorque는 음수가 된다.
- linearAcceleration과 accelerationTime이 모두 없으면 등속 운전으로 보고 가속도를 0으로 둡니다. 따라서 관성 토크는 0이고 accelerationTorque는 loadTorque와 같습니다.
- linearAcceleration 대신 accelerationTime을 최고 속도와 함께 줄 수 있습니다. 최고 속도는 linearSpeed 또는 motorAngularSpeed(스크루 회전수, v = n·Ph)로 줍니다. 정지에서 최고 속도까지 일정하게 가속한다고 보고 a = v/t로 구해 linearAcceleration으로 보여 줍니다. 속도만 주면 다른 쪽 속도로 바꿔(n = v/Ph) 보여 주며, 토크는 달라지지 않습니다.

**적용 조건**

- 볼스크류를 직결하거나 강성 커플링으로 구동하는 경우
- 강체 이동 질량의 일정한 직선 가속

**한계**

- 모터와 스크류 사이의 기어단은 모델링하지 않는다. 직결 구동으로 보거나 먼저 환산한다
- 서포트 베어링과 실의 마찰은 사용자가 preloadTorque에 포함해야 한다

**근거**

- 직결 볼스크류축의 모터 토크: 마찰과 외력에 의한 부하 토크 Fa·Ph/(2π·η)(THK 식 48, NSK 식 26)에 J·ω′를 더한다. ω′ = 2π·a/Ph, J = m(Ph/2π)² + Js + 커플링 + 모터(THK 식 49, NSK 식 30; 직선 질량 항은 η로 나누지 않는다). 지름과 길이로 구하는 스크류 관성은 π·ρ·D⁴·L/32(NSK 식 31)이다. THK 계산 예(Tk ≈ 4.73 N·m, Tg ≈ −4.49 N·m)를 재현한다.
- `SRC-THK-BALLSCREW-CAT-01`: https://www.acorn-ind.co.uk/_assets/THK-Ball-Screw.pdf, A15-61쪽과 A15-63쪽, 식 (45)~(49), 회전 토크와 가속 토크
- `SRC-THK-BALLSCREW-CAT-01`: https://www.acorn-ind.co.uk/_assets/THK-Ball-Screw.pdf, B15-80쪽, 계산 예: T1 = 120 N·mm, J = 3.39×10⁻³ kg·m², Tk = 4730 N·mm
- `SRC-NSK-PRECISION-CAT-01`: https://www.nsk.com/content/dam/nsk/common/catalogs/ctrgPdf/precision/e3162.pdf, B63~B64쪽, 식 26, 28~31, 구동 토크와 원기둥의 관성 모멘트
- 기준 테스트: `test_ballscrew_axis_torque_constant_speed`, `test_ballscrew_axis_torque_accelerating`, `test_ballscrew_acceleration_torque_thk_example`, `test_ballscrew_acceleration_torque_from_screw_size`, `test_ballscrew_acceleration_torque_input_errors`, `test_ballscrew_torque_constant_speed_needs_no_screw_inertia`, `test_ballscrew_torque_constant_speed_keeps_given_screw_inertia`, `test_ballscrew_torque_still_needs_screw_when_accelerating`, `test_ballscrew_axis_torque_from_motor_speed_and_acceleration_time`, `test_ballscrew_axis_torque_acceleration_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.axis-acceleration-torque.v1",
  "inputs": {
    "movingMass": "? kg",
    "lead": "? mm",
    "efficiency": "?",
    "linearAcceleration": "? m/s²  (optional)",
    "accelerationTime": "? s  (optional)",
    "linearSpeed": "? m/s  (optional)",
    "motorAngularSpeed": "? rpm  (optional)",
    "frictionCoefficient": "?  (optional)",
    "frictionForce": "? N  (optional)",
    "externalForce": "0 N  (optional; default 0 N)",
    "preloadTorque": "0 N·m  (optional; default 0 N·m)",
    "screwInertia": "? kg·m²  (optional)",
    "screwDiameter": "? mm  (optional)",
    "screwLength": "? mm  (optional)",
    "screwDensity": "7850 kg/m³  (optional; default 7850 kg/m³)",
    "couplingInertia": "0 kg·m²  (optional; default 0 kg·m²)",
    "motorInertia": "0 kg·m²  (optional; default 0 kg·m²)"
  }
}
```

</details>

<a id="ballscrewbuckling-load-envelopev2"></a>
### 볼스크류 좌굴 허용하중 경간 운전영역 (Ball screw allowable buckling load envelope by span)

`ballscrew.buckling-load-envelope.v2` · 선정용 · **golden_tested** (기준 예제로 시험함)

좌굴 허용하중을 경간별로 계산합니다. 고정-고정은 A와 B 중 작은 값을 사용합니다.

```math
P_{1,i}=\eta_2\frac{d_1^4}{\ell_i^2}\times10^4,\quad P_1=\min_i P_{1,i}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `rootDiameter` | 길이 | m | 필수 |  |
| `supportSpanA` | 길이 | m | 필수 |  |
| `supportSpanB` | 길이 | m | `supportType` = `fixed-fixed`일 때만 |  |
| `supportType` | 텍스트 | – | 필수 | `fixed-free`, `supported-supported`, `fixed-supported`, `fixed-fixed` |
| `supportCoefficient` | 수 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `allowableBucklingLoad` | 힘 | N |
| `governingSpan` | 텍스트 | – |
| `spanResults` | 객체 | – |

**가정**

- d₁과 각 경간은 mm 단위입니다.
- supportCoefficient는 생략할 수 있습니다. 생략하면 supportType에 따라 THK 카탈로그 표에서 가져옵니다(η₂: 고정-자유 1.3, 지지-지지 5.0(NSK 값, THK 표에는 이 행이 없음), 고정-지지 10, 고정-고정 20). 표 값에는 오일러 좌굴 하중에 곱하는 THK 안전계수 0.5가 이미 들어 있으므로 다시 곱하지 마십시오. 다른 카탈로그 값을 쓰려면 supportCoefficient를 입력하십시오.
- 압축 하중이 작용하는 설치 경간을 입력합니다.

**적용 조건**

- 최대 축하중이 압축 방향인 경우
- 나사 골지름과 실제 압축 측 지지 간격을 알고 있는 경우

**한계**

- 가공된 축 끝단과 제조사별 형상은 별도로 확인함

**근거**

- THK 간이 좌굴하중 식을 구현함. 고정-고정 설치는 설치 간격 A와 B를 각각 평가하고 더 낮은 값을 사용함.
- `SRC-BALLSCREW-04`: 나사축의 좌굴하중(Buckling Load on the Screw Shaft), 식 5
- `SRC-BALLSCREW-07`: 고정-고정 설치 절차: 간격 A와 B를 각각 계산하고 더 낮은 허용하중을 사용함
- 기준 테스트: `ballscrew-buckling-load-envelope`, `ballscrew-fixed-fixed-governing-span`, `test_buckling_coefficient_from_support_type`, `test_buckling_fixed_fixed_from_table_and_override`, `test_support_tables_already_include_the_catalogue_safety_factors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.buckling-load-envelope.v2",
  "inputs": {
    "rootDiameter": "? mm",
    "supportSpanA": "? mm",
    "supportSpanB": "? mm  (only when supportType = fixed-fixed)",
    "supportType": "fixed-free | supported-supported | fixed-supported | fixed-fixed",
    "supportCoefficient": "?  (optional)"
  }
}
```

</details>

<a id="ballscrewbuckling-load-fullv1"></a>
### 볼스크류 좌굴 허용하중 (완전형 오일러식) (Ball screw allowable buckling load (full Euler formula))

`ballscrew.buckling-load-full.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

축약 계수식이 아니라 오일러 좌굴 완전형으로 허용 좌굴하중을 계산합니다. 축약식(η₂·d₁⁴/ℓ²×10⁴)의 검증용 기준식입니다.

```math
I=\frac{\pi d_1^4}{64},\quad P_{\mathrm{cr}}=\frac{n\pi^2EI}{\ell^2},\quad P_1 = P_{\mathrm{cr}}\,S
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `rootDiameter` | 길이 | m | 필수 |  |
| `span` | 길이 | m | 필수 |  |
| `endFixityFactor` | 수 | – | 필수 |  |
| `elasticModulus` | 응력 | Pa | 필수 |  |
| `safetyRatio` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `allowableBucklingLoad` | 힘 | N |
| `criticalBucklingLoad` | 힘 | N |
| `secondMoment` | 단면 2차 모멘트 | m⁴ |
| `equivalentSupportCoefficient` | 수 | – |

**가정**

- 단면은 나사축 곡경(d₁) 기준 중실 원형으로 봅니다.
- n은 호출자가 선택한 지지 조건 정책에서 명시적으로 제공하는 단부 구속 계수입니다.
- 허용 안전비 S와 탄성계수 E는 호출자가 선택한 검증된 정책에서 명시적으로 제공합니다.
- 축약식과의 비교는 실행 정책의 계수와 완전형 결과를 함께 기록하는 경우에만 수행합니다.

**적용 조건**

- 나사 골지름 기준의 중실 원형 단면
- 단부 고정 계수를 알고 있는 경우

**한계**

- 카탈로그의 간이 계수에 안전율 0.5가 이미 포함되어 있음

**근거**

- 원형 단면의 단면 2차 모멘트를 사용한 오일러 좌굴 원식으로, 간이 계수식의 이론적 기준으로 사용함.
- `SRC-BALLSCREW-04`: 나사축의 좌굴하중
- `SRC-STRUCTURE-01`: 오일러 기둥 좌굴과 중실 원형 단면의 단면 2차 모멘트
- 기준 테스트: `thk-kr5520a-horizontal-life`, `physics-buckling-condensation`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.buckling-load-full.v1",
  "inputs": {
    "rootDiameter": "? mm",
    "span": "? mm",
    "endFixityFactor": "?",
    "elasticModulus": "? MPa",
    "safetyRatio": "?"
  }
}
```

</details>

<a id="ballscrewcritical-speed-envelopev2"></a>
### 볼스크류 위험속도 경간 운전영역 (Ball screw critical speed envelope by span)

`ballscrew.critical-speed-envelope.v2` · 선정용 · **golden_tested** (기준 예제로 시험함)

위험속도를 경간별로 계산합니다. 고정-고정은 A와 B 중 작은 값을 사용합니다.

```math
N_{1,i}=\lambda_2\frac{d_1}{\ell_i^2}\times10^7,\quad N_1=\min_i N_{1,i}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `rootDiameter` | 길이 | m | 필수 |  |
| `supportSpanA` | 길이 | m | 필수 |  |
| `supportSpanB` | 길이 | m | `supportType` = `fixed-fixed`일 때만 |  |
| `supportType` | 텍스트 | – | 필수 | `fixed-free`, `supported-supported`, `fixed-supported`, `fixed-fixed` |
| `supportCoefficient` | 수 | – | 선택 |  |
| `operatingSpeed` | 각속도 | rad/s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `criticalSpeed` | 각속도 | rad/s |
| `governingSpan` | 텍스트 | – |
| `spanResults` | 객체 | – |
| `candidateSpeedMargin` | 비율 | – |
| `candidateVerdict` | 텍스트 | – |

**가정**

- d₁과 각 경간은 mm 단위입니다.
- supportCoefficient는 생략할 수 있습니다. 생략하면 supportType에 따라 THK 카탈로그 표에서 가져옵니다(λ₂: 고정-자유 3.4, 지지-지지 9.7, 고정-지지 15.1, 고정-고정 21.9). 표 값에는 위험속도에 곱하는 THK 안전계수 0.8이 이미 들어 있으므로 다시 곱하지 마십시오. 다른 카탈로그 값을 쓰려면 supportCoefficient를 입력하십시오.
- 입력 경간은 설치 형상에서 식별한 실제 장착면 거리입니다.
- operatingSpeed는 생각해 둔 스크류 회전속도를 확인할 때 쓰는 선택 입력입니다. candidateSpeedMargin = criticalSpeed/operatingSpeed(허용 속도 ÷ 운전 속도)를 내고, 그 값이 1 이상이면 candidateVerdict 'sufficient', 아니면 'insufficient'로 표시합니다. criticalSpeed에 계수나 safetyRatio의 안전율이 이미 들어 있으므로 따로 안전율을 더 곱하지 않습니다.

**적용 조건**

- 나사 골지름과 실제 설치면 간 간격을 알고 있는 경우
- 선택한 지지 조건이 실제 설치와 일치하는 경우

**한계**

- 선택한 모델의 카탈로그 허용 회전속도는 별도로 적용함
- 설치 간격을 나사 전체 길이로부터 추정하지 않음

**근거**

- THK 간이 위험속도 식을 구현함. 고정-고정 설치는 설치 간격 A와 B를 각각 평가하고 더 낮은 값을 사용함.
- `SRC-BALLSCREW-02`: 나사축의 위험속도(Critical Speed of the Screw Shaft), 식 7
- `SRC-BALLSCREW-07`: 고정-고정 설치 절차: 간격 A와 B를 각각 계산하고 더 낮은 허용 회전속도를 사용함
- 기준 테스트: `ballscrew-critical-speed-envelope`, `ballscrew-fixed-fixed-governing-span`, `test_critical_speed_coefficient_from_support_type`, `test_critical_speed_fixed_fixed_from_table_uses_lower_span`, `test_critical_speed_explicit_coefficient_overrides_table`, `test_support_tables_already_include_the_catalogue_safety_factors`, `test_ball_screw_critical_speed_check`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.critical-speed-envelope.v2",
  "inputs": {
    "rootDiameter": "? mm",
    "supportSpanA": "? mm",
    "supportSpanB": "? mm  (only when supportType = fixed-fixed)",
    "supportType": "fixed-free | supported-supported | fixed-supported | fixed-fixed",
    "supportCoefficient": "?  (optional)",
    "operatingSpeed": "? rpm  (optional)"
  }
}
```

</details>

<a id="ballscrewcritical-speed-fullv1"></a>
### 볼스크류 위험속도 (완전형 Rayleigh식) (Ball screw critical speed (full Rayleigh formula))

`ballscrew.critical-speed-full.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

축약 계수식이 아니라 균일단면 보의 횡진동 고유진동수 완전형으로 허용 회전수를 계산합니다. 축약식(λ₂·d₁/ℓ²×10⁷)의 검증용 기준식입니다.

```math
N_1=\frac{60\lambda^2}{2\pi\ell^2}\sqrt{\frac{EI}{\gamma A}}\,S
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `rootDiameter` | 길이 | m | 필수 |  |
| `span` | 길이 | m | 필수 |  |
| `modeCoefficient` | 수 | – | 필수 |  |
| `elasticModulus` | 응력 | Pa | 필수 |  |
| `density` | 밀도 | kg/m³ | 필수 |  |
| `safetyRatio` | 비율 | – | 필수 |  |
| `operatingSpeed` | 각속도 | rad/s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `criticalSpeed` | 각속도 | rad/s |
| `undampedCriticalSpeed` | 각속도 | rad/s |
| `equivalentSupportCoefficient` | 수 | – |
| `candidateSpeedMargin` | 비율 | – |
| `candidateVerdict` | 텍스트 | – |

**가정**

- λ는 선택한 지지 조건 정책에서 명시적으로 제공하는 진동 모드 상수입니다.
- 단면은 나사축 곡경(d₁) 기준 중실 원형이며 I/A = d₁²/16 입니다.
- S는 선택한 source pack에서 명시적으로 제공하는 안전비입니다.
- 축약식과의 관계는 실행 시 제공된 모드 상수, 탄성계수, 밀도, 안전비로 유도합니다.
- operatingSpeed는 생각해 둔 스크류 회전속도를 확인할 때 쓰는 선택 입력입니다. candidateSpeedMargin = criticalSpeed/operatingSpeed(허용 속도 ÷ 운전 속도)를 내고, 그 값이 1 이상이면 candidateVerdict 'sufficient', 아니면 'insufficient'로 표시합니다. criticalSpeed에 계수나 safetyRatio의 안전율이 이미 들어 있으므로 따로 안전율을 더 곱하지 않습니다.

**적용 조건**

- 나사 골지름 기준의 중실 원형 단면
- 모드 상수 lambda를 알고 있는 경우

**한계**

- 카탈로그의 간이 계수에 안전율 0.8이 이미 포함되어 있음

**근거**

- 균일 단면 축의 횡진동(Rayleigh) 원식으로, 간이 계수식의 이론적 기준으로 사용함.
- `SRC-BALLSCREW-02`: 나사축의 위험속도
- `SRC-STRUCTURE-01`: 균일 단면 보의 횡방향 고유진동수
- 기준 테스트: `thk-kr5520a-horizontal-life`, `physics-critical-speed-condensation`, `test_ball_screw_critical_speed_check`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.critical-speed-full.v1",
  "inputs": {
    "rootDiameter": "? mm",
    "span": "? mm",
    "modeCoefficient": "?",
    "elasticModulus": "? MPa",
    "density": "? kg/m³",
    "safetyRatio": "?",
    "operatingSpeed": "? rpm  (optional)"
  }
}
```

</details>

<a id="ballscrewdn-limitv2"></a>
### 볼스크류 DN 한계 회전수 (Ball screw DN-limited rotational speed)

`ballscrew.dn-limit.v2` · 선정용 · **golden_tested** (기준 예제로 시험함)

제품 사양에 제공된 볼 중심지름으로 DN 제한 회전수를 계산합니다.

```math
n_{\mathrm{DN}}=\frac{DN_{\mathrm{lim}}}{D}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `ballCenterDiameter` | 길이 | m | 필수 |  |
| `dnLimit` | 수 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `dnLimitedSpeed` | 각속도 | rad/s |

**가정**

- D는 제품 사양에 제공된 볼 중심 간 지름입니다(호칭 지름이 아닙니다).
- DN 한계값은 제품군과 적용 조건에 따라 다르며 dnLimit 입력으로 받습니다. 값의 출처는 선택한 source pack 또는 사실 입력이어야 합니다.
- 예시 source pack은 제품군별 DN 한계 범위를 제공할 수 있으며, 이 값은 해당 pack의 자격과 적용 조건 안에서만 사용합니다.
- 제품군과 적용 조건을 확인하지 않은 채 단일 DN 값을 보편적인 기본값처럼 사용하면 허용 회전수를 과대평가할 수 있습니다.

**적용 조건**

- 카탈로그에 볼 중심 지름과 모델별 DN 한계값이 제시된 경우

**한계**

- 나사 호칭 지름으로 볼 중심 지름을 대신하면 안 됨

**근거**

- THK가 정의한 볼 중심 지름을 사용해 입력한 DN 한계값으로부터 역산함.
- `SRC-BALLSCREW-02`: 볼 중심 지름 D를 사용한 DN 값 식
- 기준 테스트: `ballscrew-dn-ball-center-diameter`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.dn-limit.v2",
  "inputs": {
    "ballCenterDiameter": "? mm",
    "dnLimit": "?"
  }
}
```

</details>

<a id="ballscrewequivalent-mean-loadv1"></a>
### 볼스크류 등가 평균 축하중 (deprecated) (Ball screw equivalent mean axial load (deprecated))

`ballscrew.equivalent-mean-load.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

[deprecated — ballscrew.equivalent-mean-load.v2 사용] 가속, 정속, 감속 3구간의 이동거리로 하중 절대값을 세제곱 평균합니다. 분모가 입력한 3구간 거리 합으로 고정되어 있어 왕복(6구간) 사이클과 부호가 바뀌는 하중을 전체 사이클 규약대로 처리하지 못합니다.

```math
F_m=\sqrt[3]{\frac{|F_a|^3s_a+|F_c|^3s_c+|F_d|^3s_d}{s_a+s_c+s_d}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `accelerationForce` | 힘 | N | 필수 |  |
| `constantForce` | 힘 | N | 필수 |  |
| `decelerationForce` | 힘 | N | 필수 |  |
| `accelerationDistance` | 길이 | m | 필수 |  |
| `constantDistance` | 길이 | m | 필수 |  |
| `decelerationDistance` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `equivalentMeanForce` | 힘 | N |

**가정**

- 동일한 볼스크류 리드를 사용하므로 이동거리 가중은 회전수 가중과 같습니다.
- 정지 구간은 회전 수명 가중에서 제외합니다.
- DEPRECATED: 이 단순식은 왕복 전체 구간과 하중 방향을 표현하지 않으므로 ballscrew.equivalent-mean-load.v2를 사용하십시오.

**적용 조건**

- 축하중의 부호가 바뀌지 않는 단방향 듀티 사이클

**한계**

- ballscrew.equivalent-mean-load.v2로 대체됨.
- 분모는 한 사이클 전체 이동거리여야 함. THK 왕복 운동 선정 예(515-1K_15_BallScrew, B15-76)에서 이 식은 283.4 N을 내지만 제조사 값은 225 N임(+26%, 수명 -50%).
- 부호가 바뀌는 하중은 방향별로 묶어야 하는데, 이 버전은 abs()로 부호를 없앰.

**근거**

- 사용 중단됨(DEPRECATED). 구간 하중 절댓값의 3제곱 평균이며, 분모를 입력된 세 구간으로 고정함.
- `SRC-BALLSCREW-05`: 하중과 이동거리가 단계적으로 변할 때의 평균 축하중

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.equivalent-mean-load.v1",
  "inputs": {
    "accelerationForce": "? N",
    "constantForce": "? N",
    "decelerationForce": "? N",
    "accelerationDistance": "? mm",
    "constantDistance": "? mm",
    "decelerationDistance": "? mm"
  }
}
```

</details>

<a id="ballscrewinverse-payloadv1"></a>
### 모터 토크·볼스크류 제약 기반 최대 적재량 (Maximum payload from motor torque and ball screw limits)

`ballscrew.inverse-payload.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

가용 모터 토크와 볼스크류 허용 축하중에서 지정 속도·가속도의 최대 이동 질량을 역산합니다.

```math
m_{\mathrm{max}}=\min\left(\frac{T_{\mathrm{avail}}-T_{\mathrm{fixed}}}{T_m},\frac{F_{\mathrm{allow}}-F_{\mathrm{ext}}}{g(\sin\theta+\mu\cos\theta)+a}\right),\quad T_m=\frac{P_h}{2\pi\,i\,\eta_g}\left[\frac{g(\sin\theta+\mu\cos\theta)}{\eta_s}+a\right]
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `availableMotorTorque` | 토크 | N·m | 필수 |  |
| `motorInertia` | 관성 모멘트 | kg·m² | 선택 |  |
| `screwInertia` | 관성 모멘트 | kg·m² | 선택 |  |
| `additionalMotorSideInertia` | 관성 모멘트 | kg·m² | 선택; 기본값 0 kg·m² |  |
| `lead` | 길이 | m | 필수 |  |
| `screwEfficiency` | 비율 | – | 필수 |  |
| `gearRatio` | 비율 | – | 선택; 기본값 1 |  |
| `gearEfficiency` | 비율 | – | 선택; 기본값 1 |  |
| `preloadTorque` | 토크 | N·m | 선택; 기본값 0 N·m |  |
| `externalResistanceForce` | 힘 | N | 선택; 기본값 0 N |  |
| `incline` | 각도 | rad | 선택; 기본값 0 rad |  |
| `frictionCoefficient` | 비율 | – | 선택 |  |
| `acceleration` | 가속도 | m/s² | 선택 |  |
| `accelerationTime` | 시간 | s | 선택 |  |
| `linearSpeed` | 속도 | m/s | 선택 |  |
| `motorAngularSpeed` | 각속도 | rad/s | 선택 |  |
| `allowableAxialLoad` | 힘 | N | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `linearSpeed` | 속도 | m/s |
| `acceleration` | 가속도 | m/s² |
| `torqueLimitedMass` | 질량 | kg |
| `axialLoadLimitedMass` | 질량 | kg |
| `maximumPayloadMass` | 질량 | kg |
| `fixedMotorTorque` | 토크 | N·m |
| `torquePerMass` | 수 | – |
| `axialForcePerMass` | 수 | – |
| `limitingSource` | 텍스트 | – |

**가정**

- 양의 이동 방향은 수평에서 위쪽으로 측정한 0~90도 경사입니다.
- 가이드 저항은 Coulomb 마찰계수로 근사합니다.
- 이동 질량의 관성 토크와 저항 부하 토크를 한 번씩만 포함합니다.
- 스크류 효율 η_s는 저항력에만 적용하고, 가속 항은 THK·Oriental Motor 선정식처럼 반사 관성 m(P_h/2π)²α로 효율 없이 더합니다. ballscrew.load-torque.v2에 accelerationForce를 넣는 경로(가속력에도 η_s 적용)보다 가반하중이 최대 1/η_s배 크게 나올 수 있습니다.
- 감속비 i는 모터 회전수/스크류 회전수입니다.
- gearRatio와 gearEfficiency는 기본값 1로, 스크루를 직결하거나 커플링으로 구동한다고 봅니다.
- frictionCoefficient는 축이 수직(경사 90°)이 아니면 필요합니다. 수직축에서는 가이드가 수직 하중을 받지 않습니다.
- acceleration 대신 accelerationTime을 최고 속도와 함께 줄 수 있습니다. 최고 속도는 linearSpeed 또는 motorAngularSpeed(v = n/i·Ph)로 줍니다. 정지에서 최고 속도까지 일정하게 가속한다고 보고 a = v/t로 구해 acceleration으로 보여 줍니다.
- acceleration과 accelerationTime이 모두 없으면 등속 운전으로 보고 가속도를 0으로 둡니다. 이때 각가속도에만 곱해지는 motorInertia와 screwInertia는 필요 없습니다. incline의 기본값은 0(수평 축)입니다.

**적용 조건**

- 강체 단일 축 모델
- 경사는 0~90도이며 오르막 방향이 양(+)인 경우
- 쿨롱 마찰 형태의 가이드 저항

**한계**

- 설계 확정 수준의 가반하중 한계를 정하려면 제조사의 토크-속도 곡선이 필요함
- 유연 동역학, 정지 마찰(기동 마찰), 열적 듀티 디레이팅은 포함하지 않음

**근거**

- 분리된 부하 토크 식과 가속 토크 식을 이동 질량에 대해 풀고, 축하중 한계를 적용함.
- `SRC-BALLSCREW-03`: 등속 운동, 가속, 외부 하중, 예압, 가속 토크 식
- `SRC-MOTOR-01`: 볼스크류의 부하력, 부하 토크, 부하 관성 모멘트, 회전속도, 가속 토크
- `SRC-MOTOR-02`: 피크 토크와 속도-토크 곡선 검증 절차
- 기준 테스트: `test_inverse_payload_constant_speed_horizontal`, `test_inverse_payload_accelerating`, `ballscrew-inverse-payload`, `inverse-no-double-count`, `test_inverse_payload_vertical_direct_drive_from_speed_and_time`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.inverse-payload.v1",
  "inputs": {
    "availableMotorTorque": "? N·m",
    "motorInertia": "? kg·m²  (optional)",
    "screwInertia": "? kg·m²  (optional)",
    "additionalMotorSideInertia": "0 kg·m²  (optional; default 0 kg·m²)",
    "lead": "? mm",
    "screwEfficiency": "?",
    "gearRatio": "1  (optional; default 1)",
    "gearEfficiency": "1  (optional; default 1)",
    "preloadTorque": "0 N·m  (optional; default 0 N·m)",
    "externalResistanceForce": "0 N  (optional; default 0 N)",
    "incline": "0 rad  (optional; default 0 rad)",
    "frictionCoefficient": "?  (optional)",
    "acceleration": "? m/s²  (optional)",
    "accelerationTime": "? s  (optional)",
    "linearSpeed": "? m/s  (optional)",
    "motorAngularSpeed": "? rpm  (optional)",
    "allowableAxialLoad": "? N"
  }
}
```

</details>

<a id="ballscrewlifev1"></a>
### 하중계수를 반영한 볼스크류 정격 수명 (Ball screw rated life with load factor)

`ballscrew.life.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
L_{10m}=\left(\frac{C_a}{f_w F_m}\right)^3 10^6,\quad L_h=\frac{L_{10m}}{60n}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `dynamicLoadRating` | 힘 | N | 필수 |  |
| `meanAxialLoad` | 힘 | N | 필수 |  |
| `loadFactor` | 비율 | – | 필수 |  |
| `angularSpeed` | 각속도 | rad/s | 선택 |  |
| `lead` | 길이 | m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `lifeRevolutions` | 개수 | – |
| `lifeDistance` | 길이 | m |
| `lifeHours` | 시간 | s |

**가정**

- 지수 3은 볼 접촉(점 접촉) 기준입니다.
- angularSpeed는 사이클 평균 회전수 N_m 이어야 합니다. 운전 회전수(N_max)를 넣으면 정지·가감속 시간이 반영되지 않아 수명시간이 과소평가됩니다. N_m 은 ballscrew.mean-rotation-speed.v1 로 계산합니다.
- loadFactor f_w 는 1 이상이며 운전 속도와 적용 조건에 따라 선택하는 명시적 정책 입력입니다. 1은 운전 하중 보정을 더하지 않습니다.
- THK에서는 하중계수를 적용한 수명을 수정 정격 수명 L10m이라 부릅니다. f_w=1이면 기본 정격 수명과 일치합니다. 예압 등의 제품별 영향은 별도 검토합니다.
- angularSpeed와 lead는 선택입니다. lifeHours는 angularSpeed가, lifeDistance(주행 수명 L10m·Ph)는 lead가 있어야 나옵니다. 둘 다 없으면 회전수 수명만 냅니다.

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.life.v1",
  "inputs": {
    "dynamicLoadRating": "? N",
    "meanAxialLoad": "? N",
    "loadFactor": "?",
    "angularSpeed": "? rpm  (optional)",
    "lead": "? mm  (optional)"
  }
}
```

</details>

<a id="ballscrewlinear-mass-inertiav1"></a>
### 직선 질량의 볼스크류축 환산 관성 (Linear mass inertia reflected to the ball screw shaft)

`ballscrew.linear-mass-inertia.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

```math
J_L = m\left(\frac{P_h}{2\pi}\right)^2
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass` | 질량 | kg | 필수 |  |
| `lead` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `inertia` | 관성 모멘트 | kg·m² |

**적용 조건**

- 강체 동력 전달
- 미끄럼 없음

**근거**

- x = lead·theta/(2π)에 대한 운동에너지 등가.
- `SRC-MOTOR-01`: 볼스크류의 부하 관성 모멘트 계산

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.linear-mass-inertia.v1",
  "inputs": {
    "mass": "? kg",
    "lead": "? mm"
  }
}
```

</details>

<a id="ballscrewload-torquev2"></a>
### 볼스크류 저항 부하 토크 (Ball screw resisting load torque)

`ballscrew.load-torque.v2` · 선정용 · **golden_tested** (기준 예제로 시험함)

축방향 저항력을 토크로 변환합니다. 전달효율이 가속 하중에도 적용되면 accelerationForce를 별도 입력하여 (F_r+F_a)P/(2πη)를 계산합니다.

```math
T_L=\frac{(F_r+F_a)P_h}{2\pi\eta}+T_p
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `resistingForce` | 힘 | N | 필수 |  |
| `accelerationForce` | 힘 | N | 선택; 기본값 0 N |  |
| `lead` | 길이 | m | 필수 |  |
| `efficiency` | 비율 | – | 필수 |  |
| `preloadTorque` | 토크 | N·m | 선택; 기본값 0 N·m |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `loadTorque` | 토크 | N·m |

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

**근거**

- 나사 리드와 기계 효율에 대한 일(work)의 평형. 가속력은 선택 입력: accelerationForce로 넣으면 여기서 포함하고, 0으로 두면 반사 관성 토크를 따로 더함.
- `SRC-BALLSCREW-03`: 외부 하중에 의한 마찰 토크와 가속에 필요한 별도의 토크
- `SRC-MOTOR-01`: 볼스크류의 부하 토크와 별도의 가속 토크
- 기준 테스트: `servo-no-double-count`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.load-torque.v2",
  "inputs": {
    "resistingForce": "? N",
    "accelerationForce": "0 N  (optional; default 0 N)",
    "lead": "? mm",
    "efficiency": "?",
    "preloadTorque": "0 N·m  (optional; default 0 N·m)"
  }
}
```

</details>

<a id="ballscrewmaterial-allowable-loadv1"></a>
### 볼스크류 재료 허용 축하중 (Ball screw material allowable axial load)

`ballscrew.material-allowable-load.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

```math
P_2 = k_m d_1^2
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `rootDiameter` | 길이 | m | 필수 |  |
| `materialAllowableLoadCoefficient` | 수 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `allowableMaterialLoad` | 힘 | N |

**가정**

- d₁은 mm 단위입니다.
- 허용하중 계수는 호출자가 선택한 검증된 정책에서 명시적으로 제공합니다.
- 완전형 재료 응력식과 축약 계수식의 비교는 실행 정책의 계수와 함께 기록하는 경우에만 수행합니다.

**적용 조건**

- 나사 골지름이 최소 하중 지지 단면을 대표하는 경우

**한계**

- 이 식은 가공된 축 끝단의 응력 집중에 대한 제조사 검토를 대신하지 않음

**근거**

- 나사축의 허용 인장·압축하중에 대한 THK 식 6을 구현함.
- `SRC-BALLSCREW-04`: 나사축의 허용 인장·압축하중(Permissible Tensile Compressive Load on the Screw Shaft), 식 6
- 기준 테스트: `ballscrew-material-load`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.material-allowable-load.v1",
  "inputs": {
    "rootDiameter": "? mm",
    "materialAllowableLoadCoefficient": "?"
  }
}
```

</details>

<a id="ballscrewmean-rotation-speedv1"></a>
### 볼스크류 사이클 평균 회전수 (Ball screw cycle mean rotational speed)

`ballscrew.mean-rotation-speed.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

분당 왕복 횟수와 스트로크로 사이클 평균 회전수를 계산합니다. 1왕복은 2·ℓs 만큼 나사축이 회전합니다.

```math
N_m=\frac{2 n \ell_s}{P_h}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `reciprocationsPerMinute` | 진동수 | Hz | 필수 |  |
| `strokeLength` | 길이 | m | 필수 |  |
| `lead` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `meanAngularSpeed` | 각속도 | rad/s |
| `meanRevolutionsPerMinute` | 수 | – |

**가정**

- 1 사이클은 스트로크 왕복 1회입니다.
- 정지 시간과 가감속 시간은 이미 분당 왕복 횟수에 포함되어 있습니다.
- 편도 운전에는 계수 2가 맞지 않으므로 이 공식을 사용하지 않습니다.

**적용 조건**

- 왕복 횟수에 정지 시간과 가감속 시간이 이미 포함된 경우

**한계**

- 단방향 듀티 사이클에는 계수 2를 쓰면 안 됨

**근거**

- 사이클 평균 나사 회전속도 Nm = 2 n ls / Ph이며, 한 사이클은 1회 완전 왕복임.
- `SRC-BALLSCREW-05`: 사용 수명 시간은 듀티 사이클 전체의 평균 회전속도를 사용함
- 기준 테스트: `thk-bs-horizontal-highspeed`, `thk-bs-vertical-transfer`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.mean-rotation-speed.v1",
  "inputs": {
    "reciprocationsPerMinute": "? Hz",
    "strokeLength": "? mm",
    "lead": "? mm"
  }
}
```

</details>

<a id="ballscrewposition-resolutionv1"></a>
### 볼스크류 축 이론 위치 분해능 (Ball screw axis theoretical position resolution)

`ballscrew.position-resolution.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
\Delta x = \frac{P_h}{N_e i}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `lead` | 길이 | m | 필수 |  |
| `encoderCountsPerRev` | 개수 | – | 필수 |  |
| `gearRatio` | 비율 | – | 선택; 기본값 1 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `positionResolution` | 길이 | m |

**가정**

- 감속비 gearRatio i(모터 회전수 / 스크루 회전수)는 기본값 1로, 스크루를 직결하거나 커플링으로 구동한다고 봅니다.

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.position-resolution.v1",
  "inputs": {
    "lead": "? mm",
    "encoderCountsPerRev": "?",
    "gearRatio": "1  (optional; default 1)"
  }
}
```

</details>

<a id="ballscrewpositioning-accuracy-sumv1"></a>
### 볼스크류 축 종합 위치결정정도 (Ball screw axis total positioning accuracy)

`ballscrew.positioning-accuracy-sum.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

리드정도 오차, 자세변화(피칭·요잉) 오차, 열변위를 산술 합산해 종합 위치결정정도를 계산합니다.

```math
\Delta p = \Delta_{\mathrm{lead}} + \Delta_a + \Delta\ell
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `leadAccuracyError` | 길이 | m | 필수 |  |
| `angularOffsetError` | 길이 | m | 선택; 기본값 0 m |  |
| `thermalDisplacement` | 길이 | m | 선택; 기본값 0 m |  |
| `additionalError` | 길이 | m | 선택; 기본값 0 m |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `totalPositioningError` | 길이 | m |
| `rootSumSquareComparison` | 길이 | m |

**가정**

- indicative reference model 선정예는 각 성분을 제곱합평방근(RSS)이 아니라 산술 합으로 더합니다(최악값 기준).
- 리드정도 오차는 정도등급표의 이동량 오차를 실제 이송 거리로 환산한 값입니다.
- 통계적 합성이 정당화되는 경우에만 rootSumSquareComparison 값을 참고로 사용할 수 있습니다.

**적용 조건**

- 서로 독립적인 오차 항목을 최악 조건으로 누적

**한계**

- 제조사는 제곱합 제곱근(RSS)이 아니라 산술합을 사용함

**근거**

- 제조사 선정 예에 기재된 대로 리드 정밀도, 자세 변화, 열변위 오차 성분을 산술합함.
- `SRC-BALLSCREW-01`: 위치결정 정밀도 검토: 리드 정밀도, 축방향 틈새, 자세 변화, 열변위
- 기준 테스트: `thk-bs-horizontal-highspeed`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.positioning-accuracy-sum.v1",
  "inputs": {
    "leadAccuracyError": "? mm",
    "angularOffsetError": "0 m  (optional; default 0 m)",
    "thermalDisplacement": "0 m  (optional; default 0 m)",
    "additionalError": "0 m  (optional; default 0 m)"
  }
}
```

</details>

<a id="ballscrewpreload-torquev1"></a>
### 볼스크류 예압 기준토크 (Ball screw reference preload torque)

`ballscrew.preload-torque.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

예압하중과 리드각으로 정위치 예압 너트의 기준 예압토크를 계산합니다.

```math
\tan\beta=\frac{P_h}{\pi D},\quad T_p = k_p\,(\tan\beta)^{-0.5}\,\frac{F_{a0}P_h}{2\pi}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `preloadForce` | 힘 | N | 필수 |  |
| `lead` | 길이 | m | 필수 |  |
| `ballCenterDiameter` | 길이 | m | 필수 |  |
| `preloadTorqueCoefficient` | 수 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `preloadTorque` | 토크 | N·m |
| `leadAngleTangent` | 수 | – |

**가정**

- D는 볼 중심경입니다(나사축 외경이 아닙니다).
- 예압토크 계수 k_p는 호출자가 선택한 검증된 정책에서 명시적으로 제공합니다.
- 결과는 기준토크이며 실제 허용 범위는 제품 자료의 토크 변동율 조건으로 별도 결정합니다.

**적용 조건**

- 정위치 예압(더블 너트 또는 오프셋 리드) 방식의 볼스크류
- 볼 중심 지름을 알고 있는 경우

**한계**

- 허용 토크 범위는 이 식이 아니라 카탈로그의 토크 변동 표에서 정함

**근거**

- THK 예압 기준 토크 Tp = 0.05 (tan beta)^-0.5 Fa0 Ph / (2 pi)이며, tan beta는 볼 중심 지름으로부터 구함.
- `SRC-BALLSCREW-03`: 정위치 예압 너트의 예압 토크와 토크 변동 표
- 기준 테스트: `thk-bs-preload-torque`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.preload-torque.v1",
  "inputs": {
    "preloadForce": "? N",
    "lead": "? mm",
    "ballCenterDiameter": "? mm",
    "preloadTorqueCoefficient": "?"
  }
}
```

</details>

<a id="ballscrewrated-life-hoursv1"></a>
### 볼스크류 정격수명 시간 (평균 회전수 기준) (Ball screw rated life in hours (based on mean rotational speed))

`ballscrew.rated-life-hours.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

회전 정격수명을 사이클 평균 회전수로 나누어 수명시간으로 환산합니다.

```math
L_h=\frac{L_{10}}{60 N_m}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `lifeRevolutions` | 개수 | – | 필수 |  |
| `meanAngularSpeed` | 각속도 | rad/s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `lifeHours` | 시간 | s |

**가정**

- N_m 은 정지 시간을 포함한 사이클 평균 회전수입니다.

**적용 조건**

- Nm은 운전 속도가 아니라 사이클 평균 회전속도임

**근거**

- 회전수 기준 정격수명을 사이클 평균 회전속도로 시간 단위로 환산함.
- `SRC-BALLSCREW-05`: Lh = L10 / (60 Nm)
- 기준 테스트: `thk-bs-horizontal-highspeed`, `thk-bs-vertical-transfer`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.rated-life-hours.v1",
  "inputs": {
    "lifeRevolutions": "?",
    "meanAngularSpeed": "? rpm"
  }
}
```

</details>

<a id="ballscrewspeed-envelopev1"></a>
### 볼스크류축 최대 회전수·이송속도 (Ball screw shaft maximum rotational speed and feed speed)

`ballscrew.speed-envelope.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

모터, 위험속도, DN, 카탈로그, 커플링과 감속기 회전수 제한 중 가장 작은 값을 적용합니다.

```math
n_{s,\mathrm{max}}=\min\left(\frac{n_{m,\mathrm{max}}}{i},n_{\mathrm{cr}},n_{\mathrm{DN}},n_{\mathrm{cat}},n_c,\frac{n_{g,\mathrm{in}}}{i}\right),\quad v_{\mathrm{max}}=\frac{P_h n_{s,\mathrm{max}}}{60}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `lead` | 길이 | m | 필수 |  |
| `gearRatio` | 비율 | – | 선택; 기본값 1 |  |
| `motorMaximumSpeed` | 각속도 | rad/s | 필수 |  |
| `criticalSpeed` | 각속도 | rad/s | 선택 |  |
| `dnLimitedSpeed` | 각속도 | rad/s | 선택 |  |
| `catalogMaximumSpeed` | 각속도 | rad/s | 선택 |  |
| `couplingMaximumSpeed` | 각속도 | rad/s | 선택 |  |
| `gearboxMaximumInputSpeed` | 각속도 | rad/s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `maximumScrewSpeed` | 각속도 | rad/s |
| `maximumMotorSpeed` | 각속도 | rad/s |
| `maximumLinearSpeed` | 속도 | m/s |
| `limitingSource` | 텍스트 | – |
| `limitsNotChecked` | 텍스트 | – |

**가정**

- 감속비 i는 모터 회전수/스크류 회전수입니다.
- 커플링은 스크류축에 위치한다고 가정합니다.
- criticalSpeed, dnLimitedSpeed, catalogMaximumSpeed는 선택 입력입니다. 빠진 스크류 한계는 검토하지 않으며, 최대 속도는 주어진 한계(최소한 모터)로 정하고, limitsNotChecked에 빠진 한계를 적습니다.
- 감속비 gearRatio i(모터 회전수 / 스크루 회전수)는 기본값 1로, 스크루를 직결하거나 커플링으로 구동한다고 봅니다.

**적용 조건**

- 모든 회전속도 한계가 올바른 축 기준으로 환산된 경우
- 감속비는 모터 회전속도를 나사 회전속도로 나눈 값임

**한계**

- 카탈로그별 일시적 과속 허용치는 추정하지 않음

**근거**

- 나사 측 회전속도 한계 중 최솟값을 취하고, 나사 리드를 사용해 직선 속도로 환산함.
- `SRC-BALLSCREW-02`: 허용 회전속도는 위험속도와 DN 한계 중 낮은 값임
- `SRC-MOTOR-02`: 이송 속도, 리드, 감속비로부터 구한 모터 회전속도
- 기준 테스트: `ballscrew-speed-envelope`, `test_defaults_for_gear_ratio_gravity_settling_and_vertical_move`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.speed-envelope.v1",
  "inputs": {
    "lead": "? mm",
    "gearRatio": "1  (optional; default 1)",
    "motorMaximumSpeed": "? rpm",
    "criticalSpeed": "? rpm  (optional)",
    "dnLimitedSpeed": "? rpm  (optional)",
    "catalogMaximumSpeed": "? rpm  (optional)",
    "couplingMaximumSpeed": "? rpm  (optional)",
    "gearboxMaximumInputSpeed": "? rpm  (optional)"
  }
}
```

</details>

<a id="ballscrewtravel-lifev1"></a>
### 볼스크류 주행수명 (Ball screw travel life)

`ballscrew.travel-life.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

회전 정격수명에 리드를 곱해 주행거리 수명으로 환산합니다.

```math
L_s = L_{10}\,P_h\times10^{-6}\ [\mathrm{km}]
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `lifeRevolutions` | 개수 | – | 필수 |  |
| `lead` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `travelLife` | 길이 | m |

**가정**

- 10^-6 은 mm → km 환산 계수입니다. 엔진 내부는 SI(m)로 계산합니다.

**적용 조건**

- 리드가 일정한 경우

**근거**

- 회전수 기준 정격수명을 나사 리드로 이동거리로 환산함.
- `SRC-BALLSCREW-05`: Ls = L10 * Ph * 1e-6 km
- 기준 테스트: `thk-bs-horizontal-highspeed`, `thk-bs-vertical-transfer`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "ballscrew.travel-life.v1",
  "inputs": {
    "lifeRevolutions": "?",
    "lead": "? mm"
  }
}
```

</details>
