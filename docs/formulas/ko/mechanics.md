# 일반 역학

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../mechanics.md)

- [회전 부하 출력과 가속 종료 시 부하 관성 출력](#mechanicsacceleration-end-load-powerv1)
- [회전 질량의 원심력 (F = M·R·ω²)](#mechanicscentrifugal-forcev1)
- [세 구간 추력의 실효값](#mechanicscycle-rms-forcev1)
- [GD²와 관성 모멘트 J 환산 (J = GD²/4)](#mechanicsgd2-inertiav1)
- [헤르츠 접촉응력 (구·원통)](#mechanicshertz-contact-stressv1)
- [균일 중공 원통 중심축 질량관성](#mechanicshollow-cylinder-axial-inertiav1)
- [선형 스프링 힘](#mechanicshooke-lawv1)
- [수평 리니어모터 안내면 마찰력](#mechanicshorizontal-linear-motor-guide-frictionv1)
- [직선축 저항력·관성력·필요 힘](#mechanicslinear-axis-forcesv2)
- [직선 운동 에너지](#mechanicslinear-kinetic-energyv1)
- [직선 기계 동력](#mechanicslinear-powerv1)
- [직선 운동의 회전 운동 변환](#mechanicslinear-to-rotaryv1)
- [구간 최대 절대 힘](#mechanicsmaximum-absolute-forcev1)
- [반경 위치 질량의 회전 관성](#mechanicspoint-mass-rotational-inertiav1)
- [반경 구동의 회전 속도와 각가속도](#mechanicsradius-kinematicsv1)
- [균일 직사각 판 중심 수직축 질량관성](#mechanicsrectangular-plate-centroid-inertiav1)
- [균일 중실 직육면체의 질량](#mechanicsrectangular-solid-massv1)
- [감속기 환산 관성](#mechanicsreflected-inertiav1)
- [정지에서 목표 회전속도까지의 관성 가속 토크](#mechanicsrest-to-speed-inertia-torquev1)
- [회전 운동 에너지](#mechanicsrotational-kinetic-energyv1)
- [회전 기계 동력](#mechanicsrotational-powerv1)
- [균일 가는 봉 중심 수직축 질량관성](#mechanicsslender-rod-centroid-inertiav1)
- [균일 중실 직원뿔대의 대칭축 질량관성](#mechanicssolid-conical-frustum-axial-inertiav1)
- [균일 중실 직원뿔대의 질량](#mechanicssolid-conical-frustum-massv1)
- [중실 원통의 질량과 회전 관성](#mechanicssolid-cylinder-inertiav1)
- [균일 중실 구의 중심축 질량관성](#mechanicssolid-sphere-inertiav1)
- [단일 평면 불평형과 평형추 (정적 밸런싱)](#mechanicsstatic-unbalancev1)
- [회전 관성 합산](#mechanicssum-inertiasv1)

<a id="mechanicsacceleration-end-load-powerv1"></a>
### 회전 부하 출력과 가속 종료 시 부하 관성 출력 (Rotary load power and load inertia power at the end of acceleration)

`mechanics.acceleration-end-load-power.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

목표 속도에서 저항 부하 출력과 가속 종료 순간의 부하 관성 출력을 구분합니다.

```math
P_L=T_L\omega,\qquad P_{a,\mathrm{end}}=J_L\omega^2/t_a
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `loadInertiaAtMotorAxis` | 관성 모멘트 | kg·m² | 필수 |  |
| `targetAngularSpeed` | 각속도 | rad/s | 필수 |  |
| `accelerationTime` | 시간 | s | 필수 |  |
| `loadTorqueMagnitude` | 토크 | N·m | 필수 |  |
| `conditionsConfirmed` | 참/거짓 | – | 선택; 기본값 false |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `loadPower` | 동력 | W |
| `accelerationEndLoadInertialPower` | 동력 | W |
| `conditionsCheck` | 판정 목록 | – |

**가정**

- 정지 상태에서 목표 속도까지 일정한 각가속도로 가속하며, 입력 속도는 0 이상의 회전 크기입니다.
- 부하 관성과 토크는 입력 속도와 같은 모터 축을 기준으로 합니다. 기어가 있으면 관성과 토크의 축 환산은 입력 전에 수행합니다.
- 직결 또는 이상적인 무손실 전달 모델입니다. 효율, 외력, 마찰, 기어 손실 및 전기적 손실은 별도로 평가합니다.
- 회전 방향이나 구동기의 정격·피크 제한을 판정하지 않습니다. 적용 조건을 입력자가 확인해야 합니다.
- 부하 토크는 회전에 저항하는 음이 아닌 크기이며 목표 속도에서의 기계 출력으로 계산합니다.
- 관성 출력은 가속이 끝나는 순간의 부하 관성 성분입니다. 가속 구간 평균 출력이 아닙니다.
- 부하 관성 출력에는 모터 로터 관성, 저항 부하 출력 및 손실이 포함되지 않으며 장치의 총 정격 출력을 의미하지 않습니다.
- conditionsConfirmed는 선택 입력이며 기본값은 false입니다. 결과는 어느 경우에도 계산되며, conditionsConfirmed가 true가 될 때까지 conditionsCheck가 다음 조건이 확인되지 않았다고 경고합니다: 축이 정지 상태에서 출발해 일정한 각가속도로 목표 속도까지 가속하고, 부하 관성은 속도와 같은 축으로 환산되어 있습니다.

**적용 조건**

- 정지 상태에서 목표 속도까지 일정 각가속도
- 부하 관성, 부하 토크, 속도가 같은 축 기준임

**한계**

- 가속 종료 시점의 관성 동력은 평균 동력이 아님
- 모터 관성, 손실, 모터 전체 정격은 제외

**근거**

- 일정 가속 종료 시점의 저항 부하 동력과 부하 관성 동력.
- `SRC-THK-ACCELERATION-TORQUE-01`: https://tech.thk.com/en/products/pdf_download.php?file=E_15_BallScrew.pdf, 인쇄 페이지 A15-63 식 49
- `SRC-UTK-ROTATIONAL-POWER-01`: https://labs.phys.utk.edu/mbreinig/phys135core/formulas2.html, 회전 기계 동력
- 기준 테스트: `utk-acceleration-end-load-power`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.acceleration-end-load-power.v1",
  "inputs": {
    "loadInertiaAtMotorAxis": "? kg·m²",
    "targetAngularSpeed": "? rpm",
    "accelerationTime": "? s",
    "loadTorqueMagnitude": "? N·m",
    "conditionsConfirmed": "false  (optional; default false)"
  }
}
```

</details>

<a id="mechanicscentrifugal-forcev1"></a>
### 회전 질량의 원심력 (F = M·R·ω²) (Centrifugal force of a rotating mass (F = M·R·ω²))

`mechanics.centrifugal-force.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

고정 축을 중심으로 반지름 위에서 도는 질량의 원심력 F = M·R·ω² = M·v²/R을 회전 속도나 접선(림) 속도로 구합니다. n이 rpm이면 F = 0.010966·M·R·n²(N, kg, m)입니다.

```math
F=M R\omega^2=\frac{M v^2}{R}=\frac{\pi^2}{900}M R n^2
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass` | 질량 | kg | 필수 |  |
| `radius` | 길이 | m | 필수 |  |
| `rotationSpeed` | 각속도 | rad/s | 선택 |  |
| `tangentialSpeed` | 속도 | m/s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `centrifugalForce` | 힘 | N |
| `rotationSpeed` | 각속도 | rad/s |
| `tangentialSpeed` | 속도 | m/s |

**가정**

- radius는 축에서 질량 중심까지 거리입니다(얇은 림이면 평균 림 반지름). 그 반지름에서의 rotationSpeed 또는 tangentialSpeed를 줍니다.
- 파운드 무게를 lb 질량으로 넣으면 힘은 파운드힘(lbf)으로 나옵니다.

**적용 조건**

- 고정 축을 중심으로 질량 중심 반지름에서 도는 강체 질량 또는 얇은 림의 질량

**한계**

- 회전하는 링이나 원판의 원주 응력과 베어링 하중은 주지 않습니다

**근거**

- 반지름 위 질량의 원심력 F = M·v²/R = M·R·ω² = (π²/900)·M·R·n²(n은 rpm)입니다(핸드북은 π²/900 = 0.010966을 0.01097로 반올림). 핸드북의 5 kg, 120 mm, 1100 rpm에서 7961.5 N(표 6 상수 13269.1)과, 인치 단위로 20 lb 림, 9 in, 800 rpm에서 3273.5 lb를 0.05 % 이내로 재현합니다(핸드북 상수 0.000028416은 g = 386.09 in/s²일 때의 π²/(900·g)보다 조금 큽니다).
- `SRC-MACHINERYS-HANDBOOK-32-01`: Machinery's Handbook, 32nd edition (Oberg et al., Industrial Press, 2024), 'Centrifugal Force', 'Calculating Centrifugal Force'와 두 예제, 인쇄 쪽 189 (PDF 203쪽)
- 기준 테스트: `test_centrifugal_force_handbook_examples`, `test_centrifugal_force_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.centrifugal-force.v1",
  "inputs": {
    "mass": "? kg",
    "radius": "? mm",
    "rotationSpeed": "? rpm  (optional)",
    "tangentialSpeed": "? m/s  (optional)"
  }
}
```

</details>

<a id="mechanicscycle-rms-forcev1"></a>
### 세 구간 추력의 실효값 (RMS thrust over three segments)

`mechanics.cycle-rms-force.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

가속·등속·감속 구간의 일정 추력과 전체 주기로 시간가중 실효 추력을 계산합니다.

```math
F_{\mathrm{rms}}=\sqrt{\frac{F_a^2t_a+F_c^2t_c+F_d^2t_d}{T}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `accelerationForce` | 힘 | N | 필수 |  |
| `constantForce` | 힘 | N | 필수 |  |
| `decelerationForce` | 힘 | N | 필수 |  |
| `accelerationTime` | 시간 | s | 필수 |  |
| `constantTime` | 시간 | s | 필수 |  |
| `decelerationTime` | 시간 | s | 필수 |  |
| `cycleTime` | 시간 | s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `rmsForce` | 힘 | N |

**가정**

- 가속·등속·감속 각 구간의 추력은 일정하며 힘 방향의 부호는 제곱해 반영합니다.
- 세 구간 외의 대기 시간에 추력은 0입니다. 정지 중 추력이 있으면 이 식을 사용할 수 없습니다.
- 전체 주기는 각 구간 시간의 합 이상이며, 세 구간의 합은 0보다 커야 합니다.
- 결과는 힘(N)의 실효값이며 토크가 아닙니다. 모터의 연속 정격 추력과 속도 조건은 별도로 확인합니다.

**적용 조건**

- 각 구간의 힘은 일정함
- 시간은 음수가 아니고 총 작동 시간은 양수이며, 사이클은 적어도 각 시간의 합 이상임
- 정지(dwell) 구간의 힘은 0임

**한계**

- 정지 구간 힘이 0이 아니면 별도 항이 필요함
- 뉴턴 단위의 힘은 토크가 아니며, 이것만으로 모터 정격이 정해지지 않음

**근거**

- 일정한 힘의 3개 구간과 힘이 0인 정지 구간에 대한 시간 가중 RMS 힘(실효 추력).
- `SRC-THK-RMS-THRUST-01`: https://www.thk.com/jp/ja/products/actuator/linearmotor/technical_materials/0001/, 二乗平均推力比(실효 추력비)
- 기준 테스트: `thk-cycle-rms-force`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.cycle-rms-force.v1",
  "inputs": {
    "accelerationForce": "? N",
    "constantForce": "? N",
    "decelerationForce": "? N",
    "accelerationTime": "? s",
    "constantTime": "? s",
    "decelerationTime": "? s",
    "cycleTime": "? s"
  }
}
```

</details>

<a id="mechanicsgd2-inertiav1"></a>
### GD²와 관성 모멘트 J 환산 (J = GD²/4) (GD² (flywheel effect) to moment of inertia and back)

`mechanics.gd2-inertia.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

한국·일본 모터와 감속기 카탈로그에 적힌 GD²(플라이휠 효과)를 관성 모멘트 J = GD²/4 (kg·m²)로 바꾸거나, 관성 모멘트를 GD²로 되돌린다.

```math
J=\frac{GD^2}{4},\quad GD^2=4J
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `gd2` | 관성 모멘트 | kg·m² | 선택 |  |
| `momentOfInertia` | 관성 모멘트 | kg·m² | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `momentOfInertia` | 관성 모멘트 | kg·m² |
| `gd2` | 관성 모멘트 | kg·m² |

**가정**

- GD²는 중력 단위계에서 무게와 회전 지름 제곱의 곱(kgf·m²)이다. 그 수치는 kg·m² 단위의 질량 × 지름²과 같으므로 단위를 kg·m²로 입력한다(예: 카탈로그의 0.12 kgf·m²는 0.12 kg·m²). 그러면 J = GD²/4가 kg·m²로 나온다.
- gd2와 momentOfInertia 중 정확히 하나만 입력한다. N·m²로 적힌 GD²는 먼저 g = 9.80665 m/s²로 나눈다.
- 여기서 J는 회전축에 대한 질량 관성 모멘트로, 서보·감속기 공식(예: servo.inertia-ratio.v1)이 쓰는 값이다.

**적용 조건**

- 모터·감속기·플라이휠·로터 카탈로그의 GD²

**한계**

- N·m²로 적힌 GD²(일부 오래된 카탈로그)는 먼저 g로 나누어야 한다

**근거**

- J = GD²/4: GD²는 중력 단위계에서 무게와 지름 제곱의 곱(kgf·m²)이므로, kgf 무게를 kg 질량으로 보고 D = 2R로 두면 kg·m² 단위 질량 관성 모멘트 J = M·R²의 4배가 된다. 출처의 GD² = 1230 → 307.5 kg·m² 환산을 재현한다.
- `SRC-ORIENTAL-TECH-REF-01`: https://www.orientalmotor.com/products/pdfs/2018-2019/technical-reference/Technical_Reference_Overview.pdf, H-4쪽, J와 GD²의 관계식, J = GD²/4
- `SRC-MIKI-TECH24-01`: https://www.mikipulley.co.jp/EN/Services/Tech_data/tech24.html, 관성의 SI 단위와 중력 단위, GD² = W·D²
- `SRC-KYPIPE-APPENDIX-G-01`: https://kypipe.com/?p=9602, 부록 G, G.27 풀이, WR² = GD²/4
- 기준 테스트: `test_gd2_to_inertia_and_back`, `test_gd2_needs_exactly_one_input`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.gd2-inertia.v1",
  "inputs": {
    "gd2": "? kg·m²  (optional)",
    "momentOfInertia": "? kg·m²  (optional)"
  }
}
```

</details>

<a id="mechanicshertz-contact-stressv1"></a>
### 헤르츠 접촉응력 (구·원통) (Hertz contact stress of spheres and parallel cylinders)

`mechanics.hertz-contact-stress.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

두 구 또는 평행한 두 원통(한쪽은 평면이나 오목한 시트일 수 있음)의 헤르츠 접촉: 접촉 반지름 또는 반폭, 최대 접촉 압력, 그리고 각 물체의 표면 아래 최대 전단응력과 그 깊이를 구합니다.

```math
a=\sqrt[3]{\frac{3F}{8}\frac{\Delta}{1/d_1+1/d_2}},\ p_{\max}=\frac{3F}{2\pi a^2};\quad b=\sqrt{\frac{2F}{\pi l}\frac{\Delta}{1/d_1+1/d_2}},\ p_{\max}=\frac{2F}{\pi b l};\quad \Delta=\frac{1-\nu_1^2}{E_1}+\frac{1-\nu_2^2}{E_2}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `geometry` | 텍스트 | – | 필수 | `spheres`, `cylinders` |
| `contactForce` | 힘 | N | 필수 |  |
| `diameter1` | 길이 | m | 필수 |  |
| `diameter2` | 길이 | m | 선택 |  |
| `secondSurface` | 텍스트 | – | 선택 | `convex`, `flat`, `concave` |
| `contactLength` | 길이 | m | 선택 |  |
| `youngsModulus1` | 응력 | Pa | 필수 |  |
| `poissonRatio1` | 비율 | – | 필수 |  |
| `youngsModulus2` | 응력 | Pa | 필수 |  |
| `poissonRatio2` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `contactRadius` | 길이 | m |
| `contactHalfWidth` | 길이 | m |
| `maximumContactPressure` | 응력 | Pa |
| `maximumShearStress1` | 응력 | Pa |
| `depthOfMaximumShear1` | 길이 | m |
| `maximumShearStress2` | 응력 | Pa |
| `depthOfMaximumShear2` | 길이 | m |

**가정**

- geometry 'spheres'는 반지름 a의 원형 접촉(볼과 볼, 평면 위의 볼, 구면 시트 안의 볼), 'cylinders'는 contactLength l에 걸친 반폭 b의 직사각형 접촉(롤러와 롤러, 휠과 레일, 평면 위나 구멍 안의 롤러)이며, 힘은 l을 따라 고르게 분포한다고 봅니다.
- secondSurface는 convex(diameter2가 있으면 기본값), flat(diameter2 없음), concave(diameter1보다 큰 diameter2의 시트나 구멍)입니다.
- 각 물체의 영률과 푸아송비를 줍니다. 흔한 재료는 lookup_material에서 얻을 수 있습니다.
- 매끄럽고 균질한 물체의 탄성, 무마찰 접촉이며, 응력은 가장 큰 값이 생기는 하중 축 위의 값입니다. 물체 1과 2는 푸아송비로만 차이가 납니다.
- maximumShearStress1과 maximumShearStress2는 각 물체의 표면 아래 최대 주전단응력 (σ1 − σ3)/2로, 깊이를 탐색해 찾습니다. ν = 0.3인 구에서는 약 0.48a에 약 0.3·pmax, 원통에서는 0.786b에 0.30·pmax입니다. 표면 피로(피팅) 균열이 여기서 시작된다고 보므로, 표면 경화 깊이는 이보다 충분히 깊어야 합니다.
- 타원 접촉을 이루는 교차 또는 크라우닝된 물체, 짧은 롤러의 가장자리 하중, 재료의 허용 접촉응력은 다루지 않습니다.

**적용 조건**

- 매끄러운 표면의 구와 구·평면·구면 시트, 원통과 원통·평면·원통 구멍

**한계**

- 균질한 물체의 무마찰 탄성 접촉이며, 접선력, 윤활, 잔류응력은 없습니다
- 타원 접촉면을 이루는 교차 또는 크라우닝된 물체는 다루지 않습니다
- 원통 결과는 접촉 끝부분에서 떨어진 곳에서 성립합니다

**근거**

- 두 구의 헤르츠 접촉(접촉 반지름 a, pmax = 3F/(2πa²))과 평행한 두 원통의 접촉(반폭 b, pmax = 2F/(πbl))을 다루며, 표면 아래 하중 축 위의 주응력과 깊이를 탐색해 찾은 최대 전단응력을 줍니다. 출처의 식과 대조해 확인했으며, 출처에 수치 예제가 없어 시험값은 그 식으로 손계산했습니다. 표면하 최댓값은 그림 3–43, 3–45에 적힌 값(ν = 0.3인 구에서 z = 0.48a에 약 0.3·pmax, 원통에서 z = 0.786b에 0.30·pmax)과 일치합니다.
- `SRC-SHIGLEY-MED-2024-01`: R. G. Budynas, J. K. Nisbett, Shigley's Mechanical Engineering Design, 2024 release (McGraw Hill), 3–19절, 식 (3–72)~(3–81), 그림 3–43, 3–45, 150–153쪽
- 기준 테스트: `test_hertz_spheres_by_hand`, `test_hertz_cylinders_by_hand`, `test_hertz_subsurface_shear_ratios`, `test_hertz_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.hertz-contact-stress.v1",
  "inputs": {
    "geometry": "spheres | cylinders",
    "contactForce": "? N",
    "diameter1": "? mm",
    "diameter2": "? mm  (optional)",
    "secondSurface": "convex | flat | concave  (optional)",
    "contactLength": "? mm  (optional)",
    "youngsModulus1": "? MPa",
    "poissonRatio1": "?",
    "youngsModulus2": "? MPa",
    "poissonRatio2": "?"
  }
}
```

</details>

<a id="mechanicshollow-cylinder-axial-inertiav1"></a>
### 균일 중공 원통 중심축 질량관성 (Mass moment of inertia of a uniform hollow cylinder about its central axis)

`mechanics.hollow-cylinder-axial-inertia.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
I=\frac12m(r_o^2+r_i^2)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass` | 질량 | kg | 필수 |  |
| `innerRadius` | 길이 | m | 필수 |  |
| `outerRadius` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `inertia` | 관성 모멘트 | kg·m² |

**가정**

- 질량이 균일하며 회전축은 원통 중심의 길이방향 축입니다.
- 내반경은 외반경 이하이며 얇은 링과 중실 원통은 특수한 극한입니다.

**적용 조건**

- 질량 분포가 균일하고 동축 원통인 경우

**한계**

- 지정한 질량은 원통 셸의 질량임

**근거**

- 균일한 두꺼운 원통 셸의 길이 방향 도심축에 대한 관성 모멘트.
- `SRC-UIUC-MASS-INERTIA-01`: https://courses.physics.illinois.edu/tam212/su2025/rem.html, 기본 형상(Basic shapes): 두꺼운 원통 셸(Cylindrical thick shell), I_C,z
- 기준 테스트: `illinois-hollow-cylinder-inertia`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.hollow-cylinder-axial-inertia.v1",
  "inputs": {
    "mass": "? kg",
    "innerRadius": "? mm",
    "outerRadius": "? mm"
  }
}
```

</details>

<a id="mechanicshooke-lawv1"></a>
### 선형 스프링 힘 (Linear spring force)

`mechanics.hooke-law.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
F=kx
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `stiffness` | 직선 강성 | N/m | 필수 |  |
| `deflection` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `force` | 힘 | N |

**가정**

- 선형 탄성 범위에서 x와 같은 양의 방향으로 변형을 유지하는 외력을 반환합니다. 스프링 복원력은 이 값의 반대 부호입니다.

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.hooke-law.v1",
  "inputs": {
    "stiffness": "? N/m",
    "deflection": "? mm"
  }
}
```

</details>

<a id="mechanicshorizontal-linear-motor-guide-frictionv1"></a>
### 수평 리니어모터 안내면 마찰력 (Guide friction force of a horizontal linear motor)

`mechanics.horizontal-linear-motor-guide-friction.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

수평 가이드의 이동 질량과 자기 흡인력을 법선 하중에 합산하여 마찰력의 크기를 계산합니다.

```math
F_R=\mu\left[(m_L+m_P)g+F_D\right]
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `loadMass` | 질량 | kg | 필수 |  |
| `movingPrimaryMass` | 질량 | kg | 필수 |  |
| `gravity` | 가속도 | m/s² | 선택; 기본값 9.80665 m/s² |  |
| `magneticAttractionForce` | 힘 | N | 필수 |  |
| `frictionCoefficient` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `normalForce` | 힘 | N |
| `frictionForce` | 힘 | N |

**가정**

- 가이드는 수평이며 모터 2차측은 고정되고 1차측은 가이드를 따라 이동합니다.
- 자기 흡인력은 중력 법선 하중과 같은 방향으로 가이드를 누르는 크기이며 이동 질량에는 포함하지 않습니다.
- 입력 마찰계수는 실제 가이드의 값입니다. 결과는 미끄럼 저항의 크기로, 운동 방향은 따로 적용합니다.
- 추가 이송 저항, 케이블 항력, 외력 및 가감속력은 포함하지 않습니다. 자기 흡인력을 별도 마찰이나 법선 하중에 중복 반영하지 않습니다.
- gravity는 기본값으로 표준 중력가속도 9.80665 m/s²를 씁니다.

**적용 조건**

- 수평 가이드, 1차측 가동·2차측 고정
- 자기 흡인력이 수직항력에 더해짐

**한계**

- 마찰력의 크기를 반환하며, 방향은 별도로 처리함
- 기타 저항, 가속, 이중 계산은 제외

**근거**

- 가동 질량, 중력, 자기 흡인 수직력에 의한 가이드 마찰력.
- `SRC-SEW-SL2-GUIDE-FRICTION-01`: https://download.sew-eurodrive.com/download/pdf/11658215.pdf, 인쇄 페이지 p.36 §3.4.2
- 기준 테스트: `sew-horizontal-guide-friction`, `test_defaults_for_gear_ratio_gravity_settling_and_vertical_move`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.horizontal-linear-motor-guide-friction.v1",
  "inputs": {
    "loadMass": "? kg",
    "movingPrimaryMass": "? kg",
    "gravity": "9.80665 m/s²  (optional; default 9.80665 m/s²)",
    "magneticAttractionForce": "? N",
    "frictionCoefficient": "?"
  }
}
```

</details>

<a id="mechanicslinear-axis-forcesv2"></a>
### 직선축 저항력·관성력·필요 힘 (Linear axis resisting force, inertial force and required force)

`mechanics.linear-axis-forces.v2` · 선정용 · **golden_tested** (기준 예제로 시험함)

중력, 마찰, 외력의 저항 성분과 질량 가속 성분을 분리해 계산합니다.

```math
F_r=s_eF_{\mathrm{ext}}+s_gmg\sin\theta+s_f\mu mg\cos\theta,\quad F_i=ma,\quad F_{\mathrm{req}}=F_r+F_i
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass` | 질량 | kg | 필수 |  |
| `gravity` | 가속도 | m/s² | 선택; 기본값 9.80665 m/s² |  |
| `acceleration` | 가속도 | m/s² | 선택 |  |
| `accelerationTime` | 시간 | s | 선택 |  |
| `linearSpeed` | 속도 | m/s | 선택 |  |
| `incline` | 각도 | rad | 선택; 기본값 0 rad |  |
| `frictionCoefficient` | 비율 | – | 선택 |  |
| `externalForce` | 힘 | N | 선택; 기본값 0 N |  |
| `gravitySign` | 수 | – | 선택; 기본값 1 |  |
| `frictionSign` | 수 | – | 선택; 기본값 1 |  |
| `accelerationSign` | 수 | – | 선택; 기본값 1 |  |
| `externalForceSign` | 수 | – | 선택; 기본값 1 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `acceleration` | 가속도 | m/s² |
| `resistingForce` | 힘 | N |
| `inertialForce` | 힘 | N |
| `requiredForce` | 힘 | N |
| `gravityForce` | 힘 | N |
| `frictionForce` | 힘 | N |
| `normalForce` | 힘 | N |

**가정**

- 집중 질량 모델을 사용합니다.
- 마찰계수는 등가 쿨롱 마찰계수입니다.
- gravitySign과 frictionSign은 양의 이동 방향에 대한 저항력 부호입니다.
- externalForceSign은 안내면 저항 등 방향 의존 외력의 부호입니다. 기본값 1은 기존 동작(양의 이동 방향 저항)과 같습니다. 복로(역방향) 구간은 frictionSign과 함께 −1로 두면 F' = 2·F_gravity − F 관계를 만족합니다.
- 가속 성분은 전달기구 토크에 직접 포함하지 않고 환산 관성으로 한 번만 계산합니다.
- acceleration 대신 accelerationTime을 최고 속도 linearSpeed와 함께 줄 수 있습니다. 정지에서 최고 속도까지 일정하게 가속한다고 보고 a = v/t로 구해 acceleration으로 보여 줍니다.
- frictionCoefficient는 가이드가 무게 일부를 받을 때(경사 90° 미만)만 필요합니다. 수직축에서는 수직력이 0이라 값이 없어도 마찰은 0입니다. externalForce는 기본값 0(공정력 등 외력 없음)입니다.
- acceleration과 accelerationTime이 모두 없으면 등속 운전으로 보고 가속도를 0으로 둡니다. 따라서 inertialForce는 0이고 requiredForce는 resistingForce와 같습니다. incline의 기본값은 0(수평 축)입니다.

**적용 조건**

- 강체 단일 축 집중질량 모델
- 방향 부호를 알고 있는 경우

**한계**

- 속도 의존 마찰이나 유연체 동역학은 모델링하지 않음

**근거**

- 부호를 고려한 중력, 쿨롱 가이드 저항, 외부 축방향 하중을 넣은 뉴턴 제2법칙.
- `SRC-MOTOR-01`: 모터 선정 계산(Motor Sizing Calculations): 수직·수평·경사 힘 계산
- `SRC-BALLSCREW-01`: 볼스크류 선정 조건: 질량, 설치 방향, 가이드 마찰, 축방향 외부 하중
- 기준 테스트: `test_linear_axis_constant_speed_horizontal`, `test_linear_axis_with_acceleration_and_incline`, `linear-axis-force-separation`, `test_linear_axis_forces_from_speed_and_time_on_a_vertical_axis`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.linear-axis-forces.v2",
  "inputs": {
    "mass": "? kg",
    "gravity": "9.80665 m/s²  (optional; default 9.80665 m/s²)",
    "acceleration": "? m/s²  (optional)",
    "accelerationTime": "? s  (optional)",
    "linearSpeed": "? m/s  (optional)",
    "incline": "0 rad  (optional; default 0 rad)",
    "frictionCoefficient": "?  (optional)",
    "externalForce": "0 N  (optional; default 0 N)",
    "gravitySign": "1  (optional; default 1)",
    "frictionSign": "1  (optional; default 1)",
    "accelerationSign": "1  (optional; default 1)",
    "externalForceSign": "1  (optional; default 1)"
  }
}
```

</details>

<a id="mechanicslinear-kinetic-energyv1"></a>
### 직선 운동 에너지 (Linear kinetic energy)

`mechanics.linear-kinetic-energy.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
E_k = \frac{1}{2}mv^2
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass` | 질량 | kg | 필수 |  |
| `speed` | 속도 | m/s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `energy` | 에너지 | J |

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.linear-kinetic-energy.v1",
  "inputs": {
    "mass": "? kg",
    "speed": "? m/s"
  }
}
```

</details>

<a id="mechanicslinear-powerv1"></a>
### 직선 기계 동력 (Linear mechanical power)

`mechanics.linear-power.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

1차원 작용점의 부호 있는 힘 성분과 속력으로 순간 기계 동력을 계산합니다. 양수는 힘이 운동 방향으로 에너지를 전달하고, 음수는 힘이 에너지를 흡수함을 뜻합니다.

```math
P = F_{\parallel}v
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `force` | 힘 | N | 필수 |  |
| `speed` | 속도 | m/s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `power` | 동력 | W |

**가정**

- force는 운동 방향 축에 투영한 부호 있는 힘 성분이고 speed는 같은 축의 0 이상 속력입니다.
- 힘과 속도는 같은 작용점에서 평가하며, 이 식은 그 작용점의 순간 기계 동력만 계산합니다.

**적용 조건**

- 힘은 속도에 평행한 부호 있는 성분이고, 속도는 같은 축 위의 음이 아닌 크기임
- 힘과 속도는 같은 점, 같은 순간 기준임

**한계**

- 구동계·모터·전동 효율과 손실은 포함하지 않음
- 모터 명판 정격, 가감속 프로파일, 듀티 사이클 RMS 동력, 열적 한계, 토크-속도 한계는 계산하지 않음

**근거**

- 순간 동력 P = F·v를 운동 축 방향의 1차원 부호 있는 힘 성분으로 줄여 P = F_parallel·speed로 계산함.
- `SRC-OPENSTAX-POWER-01`: OpenStax University Physics Volume 1, 7.4절, 식 7.12: P = F·v; 1차원 스칼라의 경우 P = F_parallel v. https://openstax.org/books/university-physics-volume-1/pages/7-4-power
- 기준 테스트: `mechanics.linear-power.primary`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.linear-power.v1",
  "inputs": {
    "force": "? N",
    "speed": "? m/s"
  }
}
```

</details>

<a id="mechanicslinear-to-rotaryv1"></a>
### 직선 운동의 회전 운동 변환 (Linear-to-rotary motion conversion)

`mechanics.linear-to-rotary.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

리드 또는 1회전 이동량으로 회전 속도와 각가속도를 계산합니다.

```math
\omega = \frac{2\pi v}{p},\quad n = \frac{60v}{p},\quad \alpha = \frac{2\pi a}{p}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `speed` | 속도 | m/s | 필수 |  |
| `acceleration` | 가속도 | m/s² | 선택 |  |
| `accelerationTime` | 시간 | s | 선택 |  |
| `travelPerRevolution` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `angularSpeed` | 각속도 | rad/s |
| `acceleration` | 가속도 | m/s² |
| `angularAcceleration` | 각가속도 | rad/s² |

**가정**

- 미끄럼이 없습니다.
- p는 회전 1회당 직선 이동량입니다.
- acceleration은 선택 입력입니다. 직접 주거나, accelerationTime을 주면 speed를 정지에서 도달하는 최고 속도로 보고 a = v/t로 구합니다. 둘 다 없으면 angularAcceleration은 빼고 보여 줍니다.

**적용 조건**

- 미끄럼 없음
- 1회전당 이송량이 일정함

**근거**

- 1회전하면 1회전당 이송량만큼 이동함.
- `SRC-MOTOR-01`: 볼스크류·벨트·랙 기구의 속도 환산
- 기준 테스트: `test_rotary_conversions_leave_out_acceleration_without_one`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.linear-to-rotary.v1",
  "inputs": {
    "speed": "? m/s",
    "acceleration": "? m/s²  (optional)",
    "accelerationTime": "? s  (optional)",
    "travelPerRevolution": "? mm"
  }
}
```

</details>

<a id="mechanicsmaximum-absolute-forcev1"></a>
### 구간 최대 절대 힘 (Maximum absolute force across segments)

`mechanics.maximum-absolute-force.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

```math
F_{\mathrm{max}}=\max(|F_1|,|F_2|,|F_3|)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `force1` | 힘 | N | 필수 |  |
| `force2` | 힘 | N | 필수 |  |
| `force3` | 힘 | N | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `maximumForce` | 힘 | N |

**적용 조건**

- 관련된 모든 구간 하중이 주어진 경우

**한계**

- 연속적인 하중 이력은 추가 샘플링이나 해석적 최댓값이 필요함

**근거**

- 평가한 운동 구간 중 축방향 하중의 절댓값이 가장 큰 것을 고름.
- `SRC-BALLSCREW-01`: 가속·등속·감속 구간별 운전 조건
- 기준 테스트: `linear-axis-force-separation`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.maximum-absolute-force.v1",
  "inputs": {
    "force1": "? N",
    "force2": "? N",
    "force3": "? N"
  }
}
```

</details>

<a id="mechanicspoint-mass-rotational-inertiav1"></a>
### 반경 위치 질량의 회전 관성 (Rotational inertia of a mass at a radius)

`mechanics.point-mass-rotational-inertia.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

```math
J = mr^2
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass` | 질량 | kg | 필수 |  |
| `radius` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `inertia` | 관성 모멘트 | kg·m² |

**적용 조건**

- 직선 속도는 축 각속도에 유효 반경을 곱한 값임

**근거**

- 운동에너지 등가 J = m r².
- `SRC-MOTOR-01`: 직선 운동하는 물체의 관성 모멘트

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.point-mass-rotational-inertia.v1",
  "inputs": {
    "mass": "? kg",
    "radius": "? mm"
  }
}
```

</details>

<a id="mechanicsradius-kinematicsv1"></a>
### 반경 구동의 회전 속도와 각가속도 (Rotational speed and angular acceleration of a radius drive)

`mechanics.radius-kinematics.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
\omega=\frac{v}{r},\quad \alpha=\frac{a}{r}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `speed` | 속도 | m/s | 필수 |  |
| `acceleration` | 가속도 | m/s² | 선택 |  |
| `accelerationTime` | 시간 | s | 선택 |  |
| `radius` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `angularSpeed` | 각속도 | rad/s |
| `acceleration` | 가속도 | m/s² |
| `angularAcceleration` | 각가속도 | rad/s² |

**가정**

- acceleration은 선택 입력입니다. 직접 주거나, accelerationTime을 주면 speed를 정지에서 도달하는 최고 속도로 보고 a = v/t로 구합니다. 둘 다 없으면 angularAcceleration은 빼고 보여 줍니다.

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.radius-kinematics.v1",
  "inputs": {
    "speed": "? m/s",
    "acceleration": "? m/s²  (optional)",
    "accelerationTime": "? s  (optional)",
    "radius": "? mm"
  }
}
```

</details>

<a id="mechanicsrectangular-plate-centroid-inertiav1"></a>
### 균일 직사각 판 중심 수직축 질량관성 (Mass moment of inertia of a uniform rectangular plate about the perpendicular axis through its center)

`mechanics.rectangular-plate-centroid-inertia.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
I=\frac1{12}m(a^2+b^2)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass` | 질량 | kg | 필수 |  |
| `lengthA` | 길이 | m | 필수 |  |
| `lengthB` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `inertia` | 관성 모멘트 | kg·m² |

**가정**

- 질량이 균일하며 축은 판의 중심을 통과하고 판에 수직입니다.

**적용 조건**

- 균일한 직사각형 판의 도심 법선축 기준

**한계**

- 도심에서 벗어난 축은 다루지 않음

**근거**

- 판에 수직하고 중심을 지나는 축에 대한 직육면체 공식.
- `SRC-UIUC-MASS-INERTIA-01`: https://courses.physics.illinois.edu/tam212/su2025/rem.html, 기본 형상(Basic shapes): 직육면체(Rectangular prism), I_C,z
- 기준 테스트: `illinois-rectangular-plate-inertia`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.rectangular-plate-centroid-inertia.v1",
  "inputs": {
    "mass": "? kg",
    "lengthA": "? mm",
    "lengthB": "? mm"
  }
}
```

</details>

<a id="mechanicsrectangular-solid-massv1"></a>
### 균일 중실 직육면체의 질량 (Mass of a uniform solid rectangular block)

`mechanics.rectangular-solid-mass.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

균일 밀도와 서로 수직인 세 모서리 길이로 중실 직육면체 한 개의 질량을 계산합니다.

```math
m=\rho abc
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `density` | 밀도 | kg/m³ | 필수 |  |
| `width` | 길이 | m | 필수 |  |
| `length` | 길이 | m | 필수 |  |
| `thickness` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `mass` | 질량 | kg |

**가정**

- 균일 밀도의 중실 직육면체이며 구멍, 절단면, 부착물과 이종 재료는 제외합니다.
- 밀도와 서로 수직인 세 모서리 길이는 모두 0보다 큽니다.

**적용 조건**

- 치수와 밀도가 양수인 균일한 속이 찬 직육면체

**한계**

- 구멍, 부착물, 이종 재료는 제외

**근거**

- 밀도에 3차원 체적을 곱한 균일한 직육면체 질량.
- `SRC-NASA-VOLUME-01`: https://www.grc.nasa.gov/www/k-12/BGP/volume.html, 직육면체 체적
- `SRC-NIST-MASS-DENSITY-01`: https://www.nist.gov/glossary-term/21726, 질량 밀도
- 기준 테스트: `nasa-nist-rectangular-solid-mass`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.rectangular-solid-mass.v1",
  "inputs": {
    "density": "? kg/m³",
    "width": "? mm",
    "length": "? mm",
    "thickness": "? mm"
  }
}
```

</details>

<a id="mechanicsreflected-inertiav1"></a>
### 감속기 환산 관성 (Gearbox reflected inertia)

`mechanics.reflected-inertia.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
J_{\mathrm{ref}} = \frac{J_L}{i^2},\quad i=\frac{\omega_m}{\omega_L}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `loadInertia` | 관성 모멘트 | kg·m² | 필수 |  |
| `ratio` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `reflectedInertia` | 관성 모멘트 | kg·m² |

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.reflected-inertia.v1",
  "inputs": {
    "loadInertia": "? kg·m²",
    "ratio": "?"
  }
}
```

</details>

<a id="mechanicsrest-to-speed-inertia-torquev1"></a>
### 정지에서 목표 회전속도까지의 관성 가속 토크 (Inertial acceleration torque from rest to target rotational speed)

`mechanics.rest-to-speed-inertia-torque.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

정지에서 일정하게 가속하는 부하 관성과 모터 로터 관성의 각 축 토크를 분리합니다.

```math
T_{a,L}=J_L\frac{\omega}{t_a},\qquad T_{a,\mathrm{total}}=(J_L+J_M)\frac{\omega}{t_a}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `loadInertiaAtMotorAxis` | 관성 모멘트 | kg·m² | 필수 |  |
| `targetAngularSpeed` | 각속도 | rad/s | 필수 |  |
| `accelerationTime` | 시간 | s | 필수 |  |
| `motorRotorInertia` | 관성 모멘트 | kg·m² | 선택 |  |
| `conditionsConfirmed` | 참/거짓 | – | 선택; 기본값 false |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `angularAcceleration` | 각가속도 | rad/s² |
| `loadInertialTorque` | 토크 | N·m |
| `totalInertialTorque` | 토크 | N·m |
| `conditionsCheck` | 판정 목록 | – |

**가정**

- 정지 상태에서 목표 속도까지 일정한 각가속도로 가속하며, 입력 속도는 0 이상의 회전 크기입니다.
- 부하 관성과 토크는 입력 속도와 같은 모터 축을 기준으로 합니다. 기어가 있으면 관성과 토크의 축 환산은 입력 전에 수행합니다.
- 직결 또는 이상적인 무손실 전달 모델입니다. 효율, 외력, 마찰, 기어 손실 및 전기적 손실은 별도로 평가합니다.
- 회전 방향이나 구동기의 정격·피크 제한을 판정하지 않습니다. 적용 조건을 입력자가 확인해야 합니다.
- 모터 관성 및 부하 관성은 중복 없이 각각 모터축 기준입니다. 산출 토크는 관성 성분만이며 저항 부하 토크가 아닙니다.
- motorRotorInertia는 선택 입력입니다. 없으면 loadInertiaAtMotorAxis를 전체 관성으로 보고 totalInertialTorque는 내지 않습니다.
- conditionsConfirmed는 선택 입력이며 기본값은 false입니다. 결과는 어느 경우에도 계산되며, conditionsConfirmed가 true가 될 때까지 conditionsCheck가 다음 조건이 확인되지 않았다고 경고합니다: 축이 정지 상태에서 출발해 일정한 각가속도로 목표 속도까지 가속하고, 부하 관성은 속도와 같은 축으로 환산되어 있습니다.

**적용 조건**

- 정지 상태에서 목표 속도까지 일정 각가속도
- 모터 관성과 부하 관성이 이미 같은 모터 축 기준으로 환산된 경우

**한계**

- 관성 토크만 계산하며 마찰, 외부 하중, 손실은 제외
- 방향이나 드라이브 정격은 결정하지 않음

**근거**

- 정지에서 목표 속도까지 일정 각가속도로 가속할 때, 같은 축 기준 부하·모터 회전 관성에 의한 토크.
- `SRC-THK-ACCELERATION-TORQUE-01`: https://tech.thk.com/en/products/pdf_download.php?file=E_15_BallScrew.pdf, 인쇄 페이지 A15-63 식 49
- `SRC-UTK-ROTATIONAL-POWER-01`: https://labs.phys.utk.edu/mbreinig/phys135core/formulas2.html, 토크와 각가속도
- 기준 테스트: `thk-rest-to-speed-inertial-torque`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.rest-to-speed-inertia-torque.v1",
  "inputs": {
    "loadInertiaAtMotorAxis": "? kg·m²",
    "targetAngularSpeed": "? rpm",
    "accelerationTime": "? s",
    "motorRotorInertia": "? kg·m²  (optional)",
    "conditionsConfirmed": "false  (optional; default false)"
  }
}
```

</details>

<a id="mechanicsrotational-kinetic-energyv1"></a>
### 회전 운동 에너지 (Rotational kinetic energy)

`mechanics.rotational-kinetic-energy.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
E_k = \frac{1}{2}J\omega^2
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `inertia` | 관성 모멘트 | kg·m² | 필수 |  |
| `angularSpeed` | 각속도 | rad/s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `energy` | 에너지 | J |

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.rotational-kinetic-energy.v1",
  "inputs": {
    "inertia": "? kg·m²",
    "angularSpeed": "? rpm"
  }
}
```

</details>

<a id="mechanicsrotational-powerv1"></a>
### 회전 기계 동력 (Rotational mechanical power)

`mechanics.rotational-power.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

토크와 각속도로 축동력 P = T·ω를 구하거나, 동력과 나머지 하나로 토크 또는 각속도를 구합니다.

```math
P = T\omega
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `torque` | 토크 | N·m | 선택 |  |
| `angularSpeed` | 각속도 | rad/s | 선택 |  |
| `power` | 동력 | W | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `power` | 동력 | W |
| `torque` | 토크 | N·m |
| `angularSpeed` | 각속도 | rad/s |

**가정**

- power, torque, angularSpeed 중 정확히 두 개를 주면 나머지 하나를 돌려줍니다(torque와 angularSpeed로 power, power와 angularSpeed로 torque, power와 torque로 angularSpeed).
- 토크와 각속도는 같은 축의 같은 순간 값입니다. 각속도는 rpm으로 줄 수 있으며, 동력은 모터의 전기 입력이 아니라 기계적 축동력입니다.

**적용 조건**

- 같은 축, 같은 순간의 토크와 각속도

**한계**

- 순간 동력만 다루며 모터와 부하 사이 손실은 포함하지 않음

**근거**

- 회전 동력은 토크 × 각속도 P = τω이며, 동력·토크·각속도 중 주어지지 않은 하나를 풉니다. 출처 예제 10.19의 프로펠러축 토크를 재현합니다.
- `SRC-OPENSTAX-ROTATIONAL-POWER-01`: https://openstax.org/books/university-physics-volume-1/pages/10-8-work-and-power-for-rotational-motion, 식 10.31과 예제 10.19
- 기준 테스트: `test_rotational_power_any_two_of_three`, `test_rotational_power_openstax_example_10_19`, `test_rotational_power_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.rotational-power.v1",
  "inputs": {
    "torque": "? N·m  (optional)",
    "angularSpeed": "? rpm  (optional)",
    "power": "? W  (optional)"
  }
}
```

</details>

<a id="mechanicsslender-rod-centroid-inertiav1"></a>
### 균일 가는 봉 중심 수직축 질량관성 (Mass moment of inertia of a uniform slender rod about the perpendicular axis through its center)

`mechanics.slender-rod-centroid-inertia.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
I=\frac1{12}mL^2
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass` | 질량 | kg | 필수 |  |
| `length` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `inertia` | 관성 모멘트 | kg·m² |

**가정**

- 질량이 균일한 가느다란 봉이며 회전축은 봉 중심을 통과하고 봉에 수직입니다.
- 봉의 단면 관성은 무시합니다.

**적용 조건**

- 균일한 가는 막대

**한계**

- 단면의 회전 관성은 무시함

**근거**

- 균일한 가는 막대의 도심을 지나는 수직축 기준.
- `SRC-UIUC-MASS-INERTIA-01`: https://courses.physics.illinois.edu/tam212/su2025/rem.html, 단순화 형상(Simplified shapes): 막대(Rod), I_C,z
- 기준 테스트: `illinois-slender-rod-inertia`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.slender-rod-centroid-inertia.v1",
  "inputs": {
    "mass": "? kg",
    "length": "? mm"
  }
}
```

</details>

<a id="mechanicssolid-conical-frustum-axial-inertiav1"></a>
### 균일 중실 직원뿔대의 대칭축 질량관성 (Mass moment of inertia of a uniform solid right conical frustum about its axis of symmetry)

`mechanics.solid-conical-frustum-axial-inertia.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

균일한 중실 직원뿔대의 질량과 양 끝 원의 반지름으로 길이방향 대칭축의 질량관성을 계산합니다.

```math
J=\frac{3m}{10}\frac{R^5-r^5}{R^3-r^3}\quad(R\ne r),\qquad J=\frac{1}{2}mR^2\quad(R=r)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass` | 질량 | kg | 필수 |  |
| `endRadius1` | 길이 | m | 필수 |  |
| `endRadius2` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `inertia` | 관성 모멘트 | kg·m² |

**가정**

- 균일 밀도의 중실 직원뿔대이며 회전축은 두 원형 끝면의 중심을 잇는 길이방향 대칭축입니다.
- endRadius1과 endRadius2는 지름이 아닌 반지름이며 0 이상이고 둘 중 하나는 0보다 큽니다. 어느 쪽이 더 큰지는 무관합니다.
- 두 반지름이 같으면 중실 원통, 한쪽만 0이면 중실 직원뿔의 극한을 사용합니다. 두 반지름이 모두 0인 퇴화 형상은 제외합니다.
- 질량은 0 이상인 해당 부품 하나의 질량입니다. 속이 빈 형상·편심축·부착 부품은 포함하지 않습니다.

**적용 조건**

- 균일한 속이 찬 직원뿔대의 길이 방향 대칭축 기준
- 양 끝 반경은 음수가 아니고 적어도 하나는 양수; 질량 >=0

**한계**

- 중공 형상, 편심 축, 부착 부품은 제외
- 두 반경이 같으면 속이 찬 원통의 극한값을 사용함

**근거**

- 균일한 속이 찬 원뿔대의 길이 방향 대칭축에 대한 관성 모멘트.
- `SRC-ROCKWELL-CONICAL-FRUSTUM-01`: https://literature.rockwellautomation.com/idc/groups/literature/documents/at/drive-at001_-en-p.pdf#page=188, 인쇄 페이지 p.187, 원뿔대 관성
- 기준 테스트: `rockwell-solid-frustum-axial-inertia`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.solid-conical-frustum-axial-inertia.v1",
  "inputs": {
    "mass": "? kg",
    "endRadius1": "? mm",
    "endRadius2": "? mm"
  }
}
```

</details>

<a id="mechanicssolid-conical-frustum-massv1"></a>
### 균일 중실 직원뿔대의 질량 (Mass of a uniform solid right conical frustum)

`mechanics.solid-conical-frustum-mass.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

균일 밀도, 높이와 양 끝면 반지름으로 중실 직원뿔대 한 개의 질량을 계산합니다.

```math
m=\frac{\rho\pi h}{3}\left(R^2+Rr+r^2\right)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `density` | 밀도 | kg/m³ | 필수 |  |
| `height` | 길이 | m | 필수 |  |
| `endRadius1` | 길이 | m | 필수 |  |
| `endRadius2` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `mass` | 질량 | kg |

**가정**

- 균일 밀도의 중실 직원뿔대로 원형 끝면은 평행하고 두 중심을 잇는 축은 끝면에 수직입니다.
- 밀도와 끝면 사이 축방향 높이는 0보다 큽니다.
- 끝면 반지름은 0 이상이고 적어도 하나는 0보다 큽니다. 두 반지름이 같으면 원통, 한쪽만 0이면 원뿔입니다.
- 속이 빈 형상이나 구멍 및 부착 부품은 제외하며 endRadius1/2는 지름이 아니라 반지름입니다.

**적용 조건**

- 균일한 속이 찬 직원뿔대
- 높이와 밀도는 양수, 양 끝 반경은 음수가 아니고 적어도 하나는 양수

**한계**

- 중공 형상, 개구부, 부착물은 제외

**근거**

- 밀도에 기하학적 체적을 곱한 균일한 속이 찬 원뿔대 질량.
- `SRC-NASA-VOLUME-01`: https://www.grc.nasa.gov/www/k-12/BGP/volume.html, 원뿔대 체적
- `SRC-NIST-MASS-DENSITY-01`: https://www.nist.gov/glossary-term/21726, 질량 밀도
- 기준 테스트: `nasa-nist-solid-frustum-mass`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.solid-conical-frustum-mass.v1",
  "inputs": {
    "density": "? kg/m³",
    "height": "? mm",
    "endRadius1": "? mm",
    "endRadius2": "? mm"
  }
}
```

</details>

<a id="mechanicssolid-cylinder-inertiav1"></a>
### 중실 원통의 질량과 회전 관성 (Mass and rotational inertia of a solid cylinder)

`mechanics.solid-cylinder-inertia.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

```math
m = \rho\frac{\pi d^2}{4}L,\quad J = \frac{1}{2}m\left(\frac{d}{2}\right)^2
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `diameter` | 길이 | m | 필수 |  |
| `length` | 길이 | m | 필수 |  |
| `density` | 밀도 | kg/m³ | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `mass` | 질량 | kg |
| `inertia` | 관성 모멘트 | kg·m² |

**적용 조건**

- 균일한 속이 찬 원통
- 원통 축 중심 회전

**한계**

- 단차, 보어, 키홈이 있거나 균일하지 않은 축은 실측값 또는 CAD 관성을 사용함

**근거**

- 속이 찬 원통의 질량 공식과 극 질량 관성 모멘트 공식을 사용함.
- `SRC-MOTOR-01`: 회전체 관성 및 부하 관성 계산 절차
- 기준 테스트: `solid-cylinder-inertia`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.solid-cylinder-inertia.v1",
  "inputs": {
    "diameter": "? mm",
    "length": "? mm",
    "density": "? kg/m³"
  }
}
```

</details>

<a id="mechanicssolid-sphere-inertiav1"></a>
### 균일 중실 구의 중심축 질량관성 (Mass moment of inertia of a uniform solid sphere about a central axis)

`mechanics.solid-sphere-inertia.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

균일한 중실 구의 질량과 반지름으로 중심을 통과하는 축의 질량관성을 계산합니다.

```math
J=\frac{2}{5}mr^2
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass` | 질량 | kg | 필수 |  |
| `radius` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `inertia` | 관성 모멘트 | kg·m² |

**가정**

- 균일한 밀도의 중실 강체 구이며 중심을 지나는 축에 대한 관성입니다.
- radius는 지름이 아니라 구의 반지름이고 0보다 큽니다. 질량은 0 이상입니다.
- 속이 빈 구, 편심 회전축과 부착 부품은 포함하지 않습니다.

**적용 조건**

- 균일한 속이 찬 구, 중심을 지나는 축
- 질량 >=0, 반경 >0

**한계**

- 중공 구, 오프셋, 부착 부품은 제외

**근거**

- 균일한 속이 찬 구의 중심축에 대한 질량 관성 모멘트.
- `SRC-OPENSTAX-SOLID-SPHERE-01`: https://openstax.org/books/university-physics-volume-1/pages/10-5-calculating-moments-of-inertia, 균일한 속이 찬 구 I=2MR²/5
- 기준 테스트: `openstax-solid-sphere-inertia`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.solid-sphere-inertia.v1",
  "inputs": {
    "mass": "? kg",
    "radius": "? mm"
  }
}
```

</details>

<a id="mechanicsstatic-unbalancev1"></a>
### 단일 평면 불평형과 평형추 (정적 밸런싱) (Single-plane unbalance and counterweight (static balancing))

`mechanics.static-unbalance.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

한 평면에서 도는 질량 6개까지를 맞추는 평형추입니다. 합성 불평형 √[(ΣM·r·cos θ)² + (ΣM·r·sin θ)²], 정한 반지름에서의 평형추 질량(또는 정한 질량에서의 반지름)과 그 각도 θB = atan2(−ΣM·r·sin θ, −ΣM·r·cos θ)를 구하고, 회전 속도가 있으면 불평형력 U·ω²를, 회전체 질량이 있으면 질량 중심의 편심량을 구합니다.

```math
M_B r_B=\sqrt{\left(\sum M r\cos\theta\right)^2+\left(\sum M r\sin\theta\right)^2},\quad \tan\theta_B=\frac{-\sum M r\sin\theta}{-\sum M r\cos\theta}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass1` | 질량 | kg | 필수 |  |
| `radius1` | 길이 | m | 필수 |  |
| `angle1` | 각도 | rad | 필수 |  |
| `mass2` | 질량 | kg | 선택 |  |
| `radius2` | 길이 | m | 선택 |  |
| `angle2` | 각도 | rad | 선택 |  |
| `mass3` | 질량 | kg | 선택 |  |
| `radius3` | 길이 | m | 선택 |  |
| `angle3` | 각도 | rad | 선택 |  |
| `mass4` | 질량 | kg | 선택 |  |
| `radius4` | 길이 | m | 선택 |  |
| `angle4` | 각도 | rad | 선택 |  |
| `mass5` | 질량 | kg | 선택 |  |
| `radius5` | 길이 | m | 선택 |  |
| `angle5` | 각도 | rad | 선택 |  |
| `mass6` | 질량 | kg | 선택 |  |
| `radius6` | 길이 | m | 선택 |  |
| `angle6` | 각도 | rad | 선택 |  |
| `correctionRadius` | 길이 | m | 선택 |  |
| `correctionMass` | 질량 | kg | 선택 |  |
| `rotationSpeed` | 각속도 | rad/s | 선택 |  |
| `rotorMass` | 질량 | kg | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `correctionAngle` | 각도 | rad |
| `unbalanceAngle` | 각도 | rad |
| `correctionMass` | 질량 | kg |
| `correctionRadius` | 길이 | m |
| `unbalanceForce` | 힘 | N |
| `centreOfMassOffset` | 길이 | m |

**가정**

- 각 mass<i>를 radius<i>(축에서 질량 중심까지)와 공통 기준에서 잰 angle<i>로 주며, 모두 한 회전 평면에 있습니다. 질량은 1번부터 차례로 채웁니다.
- 평형추 질량을 구하려면 correctionRadius를, 반지름을 구하려면 correctionMass를 줍니다. correctionAngle은 같은 기준에서 잰 각도(0~360°)입니다. unbalanceAngle은 평형추 반대쪽인 무거운 쪽의 방향입니다.
- 축을 따라 여러 평면에 있는 질량은 2면(동적) 밸런싱이 필요합니다. 이 식은 정적(단일 평면) 부분만 맞춥니다.

**적용 조건**

- 한 횡단 평면에 있는 점질량 6개까지(정적, 단일 평면 밸런싱)

**한계**

- 여러 평면에 있는 질량은 2면(동적) 밸런싱이 필요하며 다루지 않습니다
- 허용 잔류 불평형(밸런싱 등급)은 주지 않습니다

**근거**

- 한 회전 평면에 있는 여러 질량의 평형: MB·rB = √[(ΣM·r·cos θ)² + (ΣM·r·sin θ)²], tan θB = (−ΣM·r·sin θ)/(−ΣM·r·cos θ)이며, 사분면은 핸드북처럼 부호로 정합니다(atan2). 핸드북 예제(10 lb, 10 in, 30°; 5 lb, 20 in, 120°; 15 lb, 15 in, 200°; 평형추 반지름 10 in)를 재현합니다: ΣM·r·cos θ = −174.8, ΣM·r·sin θ = 59.6, MB = 18.5 lb, θB = 341°10′. 불평형력 U·ω²와 질량 중심 편심량 U/M은 F = M·R·ω²에서 나옵니다.
- `SRC-MACHINERYS-HANDBOOK-32-01`: Machinery's Handbook, 32nd edition (Oberg et al., Industrial Press, 2024), 'Balancing Rotating Parts', 'Counterbalancing Several Masses Located in a Single Plane', 식 (1)과 (2), 그림 4, 표 1과 예제, 인쇄 쪽 192-194 (PDF 206-208쪽)
- 기준 테스트: `test_static_unbalance_handbook_example`, `test_static_unbalance_force_and_offset`, `test_static_unbalance_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.static-unbalance.v1",
  "inputs": {
    "mass1": "? kg",
    "radius1": "? mm",
    "angle1": "? rad",
    "mass2": "? kg  (optional)",
    "radius2": "? mm  (optional)",
    "angle2": "? rad  (optional)",
    "mass3": "? kg  (optional)",
    "radius3": "? mm  (optional)",
    "angle3": "? rad  (optional)",
    "mass4": "? kg  (optional)",
    "radius4": "? mm  (optional)",
    "angle4": "? rad  (optional)",
    "mass5": "? kg  (optional)",
    "radius5": "? mm  (optional)",
    "angle5": "? rad  (optional)",
    "mass6": "? kg  (optional)",
    "radius6": "? mm  (optional)",
    "angle6": "? rad  (optional)",
    "correctionRadius": "? mm  (optional)",
    "correctionMass": "? kg  (optional)",
    "rotationSpeed": "? rpm  (optional)",
    "rotorMass": "? kg  (optional)"
  }
}
```

</details>

<a id="mechanicssum-inertiasv1"></a>
### 회전 관성 합산 (Sum of rotational inertias)

`mechanics.sum-inertias.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

같은 회전축 기준으로 환산한 관성을 합산합니다.

```math
J_T=J_1+J_2
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `inertia1` | 관성 모멘트 | kg·m² | 필수 |  |
| `inertia2` | 관성 모멘트 | kg·m² | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `totalInertia` | 관성 모멘트 | kg·m² |

**가정**

- 두 관성은 같은 회전축 기준입니다.

**적용 조건**

- 모든 항이 같은 축 기준임

**한계**

- 기준 축이 다른 관성은 감속비로 환산하지 않고 더하지 말 것

**근거**

- 각 관성을 같은 축 기준으로 환산한 뒤 강체 관성을 합산함.
- `SRC-MOTOR-01`: 모터 선정용 관성 모멘트 계산
- `SRC-MOTOR-02`: 구동 모터 선정에 쓰는 총 부하 관성

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "mechanics.sum-inertias.v1",
  "inputs": {
    "inertia1": "? kg·m²",
    "inertia2": "? kg·m²"
  }
}
```

</details>
