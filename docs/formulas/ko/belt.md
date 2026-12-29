# 벨트·풀리

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../belt.md)

- [표준 벨트 길이에서 축간거리](#beltcentre-distance-from-lengthv1)
- [벨트 전동 기하: 벨트 길이와 감김각](#beltdrive-geometryv1)
- [허용 응력에서 평벨트 단면·폭](#beltflat-belt-section-from-stressv1)
- [평벨트 장력 (오일러-아이텔바인 식, 원심 장력 포함)](#beltflat-belt-tensionsv1)
- [타이밍 벨트축 저항 토크와 운동학](#beltpulley-drivev2)
- [속도비에서 풀리 지름 선정](#beltpulley-size-from-speed-ratiov1)
- [타이밍벨트 기하: 피치원 지름·벨트 잇수·물림 잇수](#belttiming-belt-geometryv1)
- [V벨트 장력 (쐐기 효과)](#beltv-belt-tensionsv1)

<a id="beltcentre-distance-from-lengthv1"></a>
### 표준 벨트 길이에서 축간거리 (Centre distance from a chosen belt length)

`belt.centre-distance-from-length.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

주어진 두 풀리에 고른 표준 벨트 피치 길이가 맞는 평행걸기 벨트 전동의 축간거리를, 정확한 접선 기하와 편람의 닫힌 근사식으로 각각 구하고 그때의 작은 풀리 감김각을 준다.

```math
C\approx\frac14\left[Y+\sqrt{Y^2-2(D-d)^2}\right],\quad Y=L_p-\frac{\pi(D+d)}{2}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `beltPitchLength` | 길이 | m | 필수 |  |
| `smallPulleyDiameter` | 길이 | m | 필수 |  |
| `largePulleyDiameter` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `centreDistance` | 길이 | m |
| `centreDistanceApproximate` | 길이 | m |
| `smallWrapAngle` | 각도 | rad |

**가정**

- 평행걸기 전용이다. 지름과 길이는 피치선 기준이다. V벨트는 먼저 안쪽 둘레에 단면별 길이 보정값을 더하고(예: C형은 약 56 mm), 타이밍벨트의 피치 길이는 벨트 잇수에 피치를 곱한 값이다.
- centreDistance는 정확한 접선 길이식을 푼 값이고, centreDistanceApproximate는 급수 길이식을 닫힌 꼴로 거꾸로 푼 편람식이다. 일반적인 배치에서 둘은 1 mm 미만으로 일치한다.
- 공칭 축간거리에는 설치·장력 조정 여유가 없다. 벨트 길이의 약 1–2 %(V벨트는 더 크게)만큼 조정 여유를 두거나 아이들러를 둔다.
- 정방향 계산에는 belt.drive-geometry.v1을 쓴다.

**적용 조건**

- 평행걸기, 두 풀리

**한계**

- 설치·장력 조정 여유는 포함하지 않음

**근거**

- 접선 길이식을 이분법으로 풀어 정확한 축간거리를 구하고, 급수 길이식의 닫힌 역식도 함께 준다. NPTEL V벨트 예제의 왕복 계산과 Gates의 같은 지름 타이밍벨트 예제로 확인했다.
- `SRC-HU-SHIGLEY10-CH17-01`: https://eis.hu.edu.jo/ACUploads/10526/CH%2017.pdf, 6쪽, V벨트 피치 길이와 축간거리
- `SRC-GATES-BSG-01`: https://gates.com/content/dam/documents-library/installation-guides/BeltSizingGuide.pdf, PDF 5쪽, Step 4, 같은 지름·다른 지름 풀리의 축간거리
- 기준 테스트: `test_centre_distance_round_trip`, `test_gates_equal_pulley_centre_distance`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "belt.centre-distance-from-length.v1",
  "inputs": {
    "beltPitchLength": "? mm",
    "smallPulleyDiameter": "? mm",
    "largePulleyDiameter": "? mm"
  }
}
```

</details>

<a id="beltdrive-geometryv1"></a>
### 벨트 전동 기하: 벨트 길이와 감김각 (Belt drive geometry: belt length and wrap angles)

`belt.drive-geometry.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

주어진 축간거리에서 두 풀리에 감긴 평행걸기 또는 십자걸기 벨트의 피치 길이, 각 풀리의 감김각, 자유 스팬 길이를 구한다. 피치선 기준으로 잰 평벨트·V벨트·타이밍벨트에 모두 쓸 수 있다.

```math
\theta_{d,D}=\pi\mp2\sin^{-1}\frac{D-d}{2C},\quad L=\sqrt{4C^2-(D-d)^2}+\tfrac12(D\theta_D+d\theta_d),\quad L\approx2C+\frac{\pi(D+d)}{2}+\frac{(D-d)^2}{4C}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `smallPulleyDiameter` | 길이 | m | 필수 |  |
| `largePulleyDiameter` | 길이 | m | 필수 |  |
| `centreDistance` | 길이 | m | 필수 |  |
| `arrangement` | 텍스트 | – | 선택; 기본값 open | `open`, `crossed` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `beltPitchLength` | 길이 | m |
| `beltPitchLengthApproximate` | 길이 | m |
| `smallWrapAngle` | 각도 | rad |
| `largeWrapAngle` | 각도 | rad |
| `freeSpanLength` | 길이 | m |

**가정**

- 지름은 피치원 지름(벨트 중립선)이다. V벨트는 풀리 피치원 지름, 타이밍벨트는 p·z/π, 평벨트는 풀리 지름이며 필요하면 벨트 두께를 더한다.
- beltPitchLength는 접선 기하로 구한 정확한 길이이고, beltPitchLengthApproximate는 대부분의 편람·카탈로그에 실린 교재의 급수 근사식이다. 일반적인 배치에서 둘의 차이는 0.1 %보다 훨씬 작다.
- 십자걸기는 두 풀리의 감김각이 같고 π보다 크며 회전 방향이 반대가 된다. 평벨트나 둥근 벨트에만 쓴다.
- 벨트 처짐, 아이들러, 텐셔너는 고려하지 않는다. 가장 가까운 표준 벨트 길이를 고른 뒤 belt.centre-distance-from-length.v1로 그에 맞는 축간거리를 구한다.
- 작은 풀리의 감김각이 벨트 종류별 최솟값(V벨트와 체인은 약 120°) 이상인지 확인한다. 감김각이 줄면 마찰 전달 능력도 떨어진다.

**적용 조건**

- 한 평면 위의 두 풀리, 피치선 기준으로 잰 벨트

**한계**

- 벨트 처짐, 아이들러, 텐셔너는 고려하지 않음

**근거**

- 평행걸기·십자걸기 벨트의 정확한 접선 길이와 감김각을 급수 근사식과 함께 계산하며, NPTEL 예제 세 개의 감김각과 벨트 길이를 재현한다.
- `SRC-NPTEL-BELT-L1-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod13les1.pdf, 4-5쪽, 13.1.3절과 13.1.4절; 10-11쪽, 예제
- `SRC-NPTEL-BELT-L2-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod13les2.pdf, 6-7쪽, 예제
- `SRC-NPTEL-BELT-L3-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod13les3.pdf, 7-9쪽, 예제
- `SRC-HU-SHIGLEY10-CH17-01`: https://eis.hu.edu.jo/ACUploads/10526/CH%2017.pdf, 2쪽, 평행걸기·십자걸기의 접촉각과 벨트 길이
- 기준 테스트: `test_nptel_open_belt_geometry`, `test_crossed_belt_geometry`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "belt.drive-geometry.v1",
  "inputs": {
    "smallPulleyDiameter": "? mm",
    "largePulleyDiameter": "? mm",
    "centreDistance": "? mm",
    "arrangement": "open  (optional; default open)"
  }
}
```

</details>

<a id="beltflat-belt-section-from-stressv1"></a>
### 허용 응력에서 평벨트 단면·폭 (Flat belt cross-section and width from allowable stress)

`belt.flat-belt-section-from-stress.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

긴장측을 허용 응력까지 걸었을 때 설계 동력을 전달하는 데 필요한 평벨트 단면적과 폭을 원심 응력과 캡스턴 장력비를 고려해 구한다.

```math
P_d=K_sP=b\,t\,(\sigma-\rho v^2)\left(1-e^{-\mu\theta}\right)v,\quad b=\frac{A}{t}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `transmittedPower` | 동력 | W | 필수 |  |
| `beltSpeed` | 속도 | m/s | 필수 |  |
| `frictionCoefficient` | 비율 | – | 필수 |  |
| `wrapAngle` | 각도 | rad | 필수 |  |
| `allowableStress` | 응력 | Pa | 필수 |  |
| `beltThickness` | 길이 | m | 필수 |  |
| `beltDensity` | 밀도 | kg/m³ | 선택; 기본값 0 kg/m³ |  |
| `serviceFactor` | 비율 | – | 선택; 기본값 1 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `tensionRatio` | 비율 | – |
| `centrifugalStress` | 응력 | Pa |
| `designPower` | 동력 | W |
| `requiredSectionArea` | 면적 | m² |
| `requiredWidth` | 길이 | m |
| `tightSideTension` | 힘 | N |

**가정**

- allowableStress는 벨트 제조사나 편람에 따라 속도와 180° 미만 감김각에 대해 이미 낮춘 벨트 설계 인장 응력이다(가죽 벨트는 흔히 약 2 MPa로 본다).
- wrapAngle은 지배 풀리, 곧 μ·θ가 작은 쪽(보통 작은 풀리)의 감김각이다(belt.drive-geometry.v1에서 구함).
- beltDensity의 기본값 0은 원심 응력을 무시한다. 가죽은 약 1000 kg/m³이며, 약 10 m/s를 넘으면 값을 주어야 한다.
- 결과보다 큰 다음 표준 폭과 두께를 고른 뒤, belt.flat-belt-tensions.v1로 고른 벨트의 장력과 축하중을 구한다.
- 풀리에서의 굽힘 응력과 이음 효율은 포함하지 않는다. 이음한 벨트는 이음 없는 벨트보다 약하다.

**적용 조건**

- 균일한 직사각형 단면의 평벨트

**한계**

- 굽힘 응력과 이음 효율은 포함하지 않음

**근거**

- 긴장측이 허용 응력에 이른 평벨트의 전달 동력식을 단면적에 대해 풀었으며, NPTEL 평벨트 예제 두 개의 벨트 폭과 단면적을 재현한다.
- `SRC-NPTEL-BELT-L2-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod13les2.pdf, 6쪽, 식 13.2.2; 6-8쪽, 예제
- `SRC-NPTEL-BELT-L1-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod13les1.pdf, 10-11쪽, 예제
- 기준 테스트: `test_nptel_flat_belt_section`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "belt.flat-belt-section-from-stress.v1",
  "inputs": {
    "transmittedPower": "? W",
    "beltSpeed": "? m/s",
    "frictionCoefficient": "?",
    "wrapAngle": "? rad",
    "allowableStress": "? MPa",
    "beltThickness": "? mm",
    "beltDensity": "0 kg/m³  (optional; default 0 kg/m³)",
    "serviceFactor": "1  (optional; default 1)"
  }
}
```

</details>

<a id="beltflat-belt-tensionsv1"></a>
### 평벨트 장력 (오일러-아이텔바인 식, 원심 장력 포함) (Flat belt tensions (Euler–Eytelwein with centrifugal tension))

`belt.flat-belt-tensions.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

주어진 동력을 미끄럼 직전 상태로 전달하는 평벨트의 긴장측·이완측·초기 장력을 원심 장력을 포함한 오일러-아이텔바인(캡스턴) 식으로 구하고, 그에 따른 축하중을 준다.

```math
\frac{T_1-T_c}{T_2-T_c}=e^{\mu\theta},\quad T_1-T_2=\frac{K_sP}{v},\quad T_c=\rho Av^2,\quad T_i=\frac{T_1+T_2}{2}-T_c
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `transmittedPower` | 동력 | W | 필수 |  |
| `beltSpeed` | 속도 | m/s | 필수 |  |
| `frictionCoefficient` | 비율 | – | 필수 |  |
| `wrapAngle` | 각도 | rad | 필수 |  |
| `beltDensity` | 밀도 | kg/m³ | 선택; 기본값 0 kg/m³ |  |
| `beltSectionArea` | 면적 | m² | 선택; 기본값 0 m² |  |
| `serviceFactor` | 비율 | – | 선택; 기본값 1 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `effectiveFrictionCoefficient` | 비율 | – |
| `tensionRatio` | 비율 | – |
| `effectiveTension` | 힘 | N |
| `centrifugalTension` | 힘 | N |
| `tightSideTension` | 힘 | N |
| `slackSideTension` | 힘 | N |
| `initialTension` | 힘 | N |
| `shaftLoad` | 힘 | N |

**가정**

- 구한 장력은 미끄러지지 않고 동력을 막 전달하는 최솟값이다. initialTension 이상의 초기 장력이 필요하며, 그보다 크게 걸면 양쪽 스팬 장력이 함께 커질 뿐이다.
- wrapAngle은 지배 풀리, 곧 μ·θ가 작은 쪽(보통 작은 풀리)의 감김각이다(belt.drive-geometry.v1에서 구함).
- 대표적인 μ: 주철 풀리 위 가죽 벨트 0.3–0.4, 폴리아미드·우레탄 벨트 0.5–0.8. 크리프가 생길 수 있는 벨트에는 운동 마찰계수를 쓴다.
- 원심 장력 Tc = ρ·A·v²는 beltDensity와 beltSectionArea를 줄 때만 계산한다(둘 다 기본값 0). 양쪽 스팬에 더해지지만 축에는 하중을 주지 않으며, 약 10 m/s를 넘으면 무시할 수 없다.
- transmittedPower는 공칭 동력이다. serviceFactor Ks(기본값 1, 가벼운 충격에서 심한 충격까지 보통 1.1–1.8)를 곱해 설계 동력으로 만든다.
- 풀리에서 생기는 벨트 굽힘 응력은 포함하지 않는다. tightSideTension을 벨트 허용 장력과 비교하거나 belt.flat-belt-section-from-stress.v1로 벨트를 선정한다.
- shaftLoad는 두 스팬 장력에서 Tc를 뺀 값의 벡터 합이며 같은 감김각을 쓴다. 지름이 다른 풀리에서는 지배 풀리 축의 하중이다.

**적용 조건**

- 지배 풀리에서 미끄럼 직전 상태의 평벨트

**한계**

- 굽힘 응력과 벨트 크리프는 포함하지 않음
- 감긴 호 전체에 하나의 마찰계수를 씀

**근거**

- 원심 장력을 포함한 캡스턴 식, 동력과 속도로 구한 유효 장력, 양 스팬 평균에서 원심 장력을 뺀 초기 장력으로 계산하며 GCU 평벨트 문제 1을 재현한다. 축하중은 스팬 장력의 벡터 합으로, 출처에 실린 값이 아니라 정역학으로 유도했다.
- `SRC-NPTEL-BELT-L1-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod13les1.pdf, 8쪽, 식 13.1.10; 9쪽, 식 13.1.11; 10쪽, 식 13.1.13
- `SRC-HU-SHIGLEY10-CH17-01`: https://eis.hu.edu.jo/ACUploads/10526/CH%2017.pdf, 3쪽, 원심 장력, 초기 장력, 벨트 장력식
- `SRC-GCU-BELT-EX-01`: https://edshare.gcu.ac.uk/3303/2/files/belt_drives_worked_examples.pdf, 1쪽, 문제 1
- 기준 테스트: `test_gcu_flat_belt_problem_1`, `test_flat_belt_centrifugal_and_shaft_load`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "belt.flat-belt-tensions.v1",
  "inputs": {
    "transmittedPower": "? W",
    "beltSpeed": "? m/s",
    "frictionCoefficient": "?",
    "wrapAngle": "? rad",
    "beltDensity": "0 kg/m³  (optional; default 0 kg/m³)",
    "beltSectionArea": "0 m²  (optional; default 0 m²)",
    "serviceFactor": "1  (optional; default 1)"
  }
}
```

</details>

<a id="beltpulley-drivev2"></a>
### 타이밍 벨트축 저항 토크와 운동학 (Timing belt axis resisting torque and kinematics)

`belt.pulley-drive.v2` · 선정용 · **golden_tested** (기준 예제로 시험함)

저항력만 부하 토크로 변환하고 질량 가속 성분은 환산 관성 계산에 남깁니다.

```math
r_p=\frac{pz}{2\pi}=\frac{D}{2},\quad T_L=\frac{F_rr_p}{\eta},\quad \omega=\frac{v}{r_p},\quad \alpha=\frac{a}{r_p}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `resistingForce` | 힘 | N | 필수 |  |
| `linearSpeed` | 속도 | m/s | 선택 |  |
| `pulleyAngularSpeed` | 각속도 | rad/s | 선택 |  |
| `linearAcceleration` | 가속도 | m/s² | 선택 |  |
| `accelerationTime` | 시간 | s | 선택 |  |
| `beltPitch` | 길이 | m | 선택 |  |
| `pulleyTeeth` | 개수 | – | 선택 |  |
| `pitchDiameter` | 길이 | m | 선택 |  |
| `efficiency` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `pitchRadius` | 길이 | m |
| `pulleyLoadTorque` | 토크 | N·m |
| `pulleyAngularSpeed` | 각속도 | rad/s |
| `linearSpeed` | 속도 | m/s |
| `linearAcceleration` | 가속도 | m/s² |
| `pulleyAngularAcceleration` | 각가속도 | rad/s² |

**가정**

- beltPitch와 pulleyTeeth(치형 풀리, r = p·z/(2π))를 함께 주거나, pitchDiameter D(풀리의 피치원 지름, 또는 벨트·로프 중심선까지 잰 드럼·롤러 지름, r = D/2)를 주되 둘을 함께 주지는 마십시오.
- linearSpeed와 linearAcceleration은 선택 입력이며, 부하 토크에는 둘 다 필요 없습니다. 속도는 linearSpeed 또는 풀리 회전 속도(pulleyAngularSpeed, v = ω·r)로 주고, 가속도는 linearAcceleration 또는 속도와 함께 accelerationTime(정지에서 최고 속도까지 일정 가속, a = v/t)으로 주세요. 구할 근거가 없는 속도·가속도 결과는 빼고 보여 줍니다.

**적용 조건**

- 벨트 미끄럼 없음
- 유효 피치 반지름을 알고 있는 경우

**한계**

- 벨트 치형 강도와 최소 맞물림 수는 카탈로그로 별도 확인 필요
- 음의 부하(역구동)도 효율로 나눔. 모터 선정에는 보수적이지만 회생 토크를 과대평가하므로 회생·제동 에너지 계산에는 쓰지 않음

**근거**

- 접선 방향 부하 토크 T = F r / η와 운동학 관계 v = rω.
- `SRC-MOTOR-01`: 풀리·벨트 구동의 부하 토크 계산
- 기준 테스트: `servo-no-double-count`, `test_pulley_drive_from_pitch_diameter`, `test_pulley_drive_pitch_input_errors`, `test_belt_and_rack_axis_speed_from_rotation_and_time`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "belt.pulley-drive.v2",
  "inputs": {
    "resistingForce": "? N",
    "linearSpeed": "? m/s  (optional)",
    "pulleyAngularSpeed": "? rpm  (optional)",
    "linearAcceleration": "? m/s²  (optional)",
    "accelerationTime": "? s  (optional)",
    "beltPitch": "? mm  (optional)",
    "pulleyTeeth": "?  (optional)",
    "pitchDiameter": "? mm  (optional)",
    "efficiency": "?"
  }
}
```

</details>

<a id="beltpulley-size-from-speed-ratiov1"></a>
### 속도비에서 풀리 지름 선정 (Pulley size from speed ratio)

`belt.pulley-size-from-speed-ratio.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

요구 속도비를 얻는 종동 풀리 지름을 정한 원동 풀리 지름 또는 목표 벨트 속도로부터 벨트 미끄럼과 두께를 고려해 구한다. 표준 종동 풀리 지름을 고르면 실제 종동 회전수와 그 오차도 준다.

```math
\frac{n_2}{n_1}=\frac{d_1+t}{d_2+t}(1-s),\quad d_2=(d_1+t)(1-s)\frac{n_1}{n_2}-t,\quad v=\frac{\omega_1(d_1+t)}{2}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `driverSpeed` | 각속도 | rad/s | 필수 |  |
| `drivenSpeed` | 각속도 | rad/s | 필수 |  |
| `driverDiameter` | 길이 | m | 선택; 기본값 0 m |  |
| `designBeltSpeed` | 속도 | m/s | 선택; 기본값 0 m/s |  |
| `beltSlip` | 비율 | – | 선택; 기본값 0 |  |
| `beltThickness` | 길이 | m | 선택; 기본값 0 m |  |
| `chosenDrivenDiameter` | 길이 | m | 선택; 기본값 0 m |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `speedRatio` | 비율 | – |
| `driverDiameter` | 길이 | m |
| `requiredDrivenDiameter` | 길이 | m |
| `beltSpeed` | 속도 | m/s |
| `actualDrivenSpeed` | 각속도 | rad/s |
| `drivenSpeedError` | 비율 | – |

**가정**

- driverDiameter와 designBeltSpeed 중 하나만 준다. 보통의 벨트 속도는 평벨트 15–25 m/s, V벨트 20–25 m/s(30 m/s 이하)이다. 두 풀리를 표준 치수로 고른 뒤 driverDiameter와 chosenDrivenDiameter를 넣어 다시 계산하면 속도 오차를 알 수 있다.
- beltSlip s는 미끄럼과 크리프를 합친 값으로 기본값은 0이며, 평벨트·V벨트는 보통 0.01–0.03이다. 타이밍벨트와 체인은 미끄럼이 없으므로 0으로 둔다.
- beltThickness t는 지름을 풀리 바깥면에서 잰 평벨트용이다. 지름이 피치원 지름일 때(V벨트·타이밍벨트 풀리)는 0으로 둔다.
- 작은 풀리가 벨트 단면별 최소 지름 이상인지 확인하고, 다음으로 belt.drive-geometry.v1에서 벨트 길이와 감김각을 구한다.

**적용 조건**

- 평벨트·V벨트 전동, 미끄럼 0인 타이밍벨트

**한계**

- 미끄럼을 상수로 주지만 실제로는 하중에 따라 커짐

**근거**

- 벨트 두께와 미끄럼을 넣은 속도비 식을 종동 풀리 지름에 대해 풀었으며, NPTEL 평벨트·V벨트 예제의 풀리 지름을 재현한다.
- `SRC-NPTEL-BELT-L1-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod13les1.pdf, 9쪽, 식 13.1.12
- `SRC-NPTEL-BELT-L2-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod13les2.pdf, 6-7쪽, 예제
- `SRC-NPTEL-BELT-L3-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod13les3.pdf, 7-8쪽, 예제
- 기준 테스트: `test_nptel_pulley_selection`, `test_pulley_slip_and_thickness`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "belt.pulley-size-from-speed-ratio.v1",
  "inputs": {
    "driverSpeed": "? rpm",
    "drivenSpeed": "? rpm",
    "driverDiameter": "0 m  (optional; default 0 m)",
    "designBeltSpeed": "0 m/s  (optional; default 0 m/s)",
    "beltSlip": "0  (optional; default 0)",
    "beltThickness": "0 m  (optional; default 0 m)",
    "chosenDrivenDiameter": "0 m  (optional; default 0 m)"
  }
}
```

</details>

<a id="belttiming-belt-geometryv1"></a>
### 타이밍벨트 기하: 피치원 지름·벨트 잇수·물림 잇수 (Timing belt geometry: pitch diameters, belt teeth and teeth in mesh)

`belt.timing-belt-geometry.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

잇수와 피치로 두 타이밍벨트 풀리의 피치원 지름을 구하고, 주어진 축간거리에 필요한 벨트 잇수, 정확한 피치 길이, 작은 풀리의 물림 잇수를 Gates 선정법으로 구한다.

```math
d=\frac{p\,z}{\pi},\quad z_b\approx\frac{2C}{p}+\frac{z_1+z_2}{2}+\frac{p}{4C}\left(\frac{z_2-z_1}{\pi}\right)^2,\quad z_m\approx z_1\left(0.5-\frac{d_2-d_1}{2\pi C}\right)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `beltPitch` | 길이 | m | 필수 |  |
| `smallPulleyTeeth` | 개수 | – | 필수 |  |
| `largePulleyTeeth` | 개수 | – | 선택 |  |
| `centreDistance` | 길이 | m | 선택 |  |
| `angularSpeed` | 각속도 | rad/s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `smallPitchDiameter` | 길이 | m |
| `beltSpeed` | 속도 | m/s |
| `largePitchDiameter` | 길이 | m |
| `speedRatio` | 비율 | – |
| `beltTeeth` | 개수 | – |
| `beltPitchLength` | 길이 | m |
| `smallWrapAngle` | 각도 | rad |
| `teethInMesh` | 개수 | – |

**가정**

- 벨트 피치 p는 치형 이름대로 준다(예: GT2는 2 mm, AT5/T5/HTD 5M은 5 mm, H는 0.5 in). 풀리 잇수는 정수이다.
- beltTeeth는 주어진 축간거리에서의 예비 잇수이다. 그 근처의 표준 정수 벨트 잇수를 고르고, 피치 길이 zb·p로 belt.centre-distance-from-length.v1에서 그에 맞는 축간거리를 구한다.
- teethInMesh는 감긴 호를 실수로 센 값이므로 정수 잇수로 내림한다. Gates는 물림 잇수가 6개 미만이면 벨트 정격을 낮춘다. 최소 물림 잇수 검토는 belt.tooth-engagement.v1이 한다.
- 벨트 구동 직선축의 풀리 피치원 반지름, 부하 토크, 축 운동학은 belt.pulley-drive.v2에 있다. 벨트 장력, 이의 전단, 강성은 여기서 다루지 않는다.
- largePulleyTeeth와 centreDistance는 선택입니다. 작은 풀리만 주면 그 피치원 지름(작은 풀리의 angularSpeed를 주면 벨트 속도도)만 냅니다. 벨트 길이와 물림 잇수는 둘 다 있어야 나옵니다.

**적용 조건**

- 두 풀리 동기 벨트 전동

**한계**

- 벨트 장력, 이의 전단, 강성은 포함하지 않음

**근거**

- 잇수로 피치원 지름을, Gates 선정법으로 예비 벨트 잇수와 물림 잇수를 구하며, Gates 선정 예제 두 개(미터계 AT5, 인치계 H 피치)를 재현한다.
- `SRC-GATES-BSG-01`: https://gates.com/content/dam/documents-library/installation-guides/BeltSizingGuide.pdf, PDF 3쪽, Step 3-4; PDF 5쪽, Step 4-5
- `SRC-GATES-BSG-01`: https://gates.com/content/dam/documents-library/installation-guides/BeltSizingGuide.pdf, 13-14쪽, 벨트 선정 예제, Step 3-5
- 기준 테스트: `test_gates_timing_belt_examples`, `test_timing_belt_unequal_pulleys`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "belt.timing-belt-geometry.v1",
  "inputs": {
    "beltPitch": "? mm",
    "smallPulleyTeeth": "?",
    "largePulleyTeeth": "?  (optional)",
    "centreDistance": "? mm  (optional)",
    "angularSpeed": "? rpm  (optional)"
  }
}
```

</details>

<a id="beltv-belt-tensionsv1"></a>
### V벨트 장력 (쐐기 효과) (V-belt tensions (wedge effect))

`belt.v-belt-tensions.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

주어진 동력을 전달하는 V벨트 전동의 벨트 한 가닥당 긴장측·이완측·초기 장력을 홈의 쐐기 효과(상당 마찰계수 μ/sin(β/2))와 원심 장력을 넣은 캡스턴 식으로 구하고, 전체 벨트의 축하중을 준다.

```math
\frac{T_1-T_c}{T_2-T_c}=e^{\mu\theta/\sin(\beta/2)},\quad T_1-T_2=\frac{K_sP}{n\,v},\quad T_c=\rho Av^2,\quad T_i=\frac{T_1+T_2}{2}-T_c
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `transmittedPower` | 동력 | W | 필수 |  |
| `beltSpeed` | 속도 | m/s | 필수 |  |
| `frictionCoefficient` | 비율 | – | 필수 |  |
| `wrapAngle` | 각도 | rad | 필수 |  |
| `beltDensity` | 밀도 | kg/m³ | 선택; 기본값 0 kg/m³ |  |
| `beltSectionArea` | 면적 | m² | 선택; 기본값 0 m² |  |
| `serviceFactor` | 비율 | – | 선택; 기본값 1 |  |
| `grooveAngle` | 각도 | rad | 필수 |  |
| `beltCount` | 개수 | – | 선택; 기본값 1 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `effectiveFrictionCoefficient` | 비율 | – |
| `tensionRatio` | 비율 | – |
| `effectiveTension` | 힘 | N |
| `centrifugalTension` | 힘 | N |
| `tightSideTension` | 힘 | N |
| `slackSideTension` | 힘 | N |
| `initialTension` | 힘 | N |
| `shaftLoad` | 힘 | N |

**가정**

- grooveAngle β는 풀리 홈의 전체 홈각이다(표준 단면은 34°–40°). 쐐기 작용으로 마찰계수가 μ/sin(β/2)로 커진다. Gates는 자사 벨트의 상당 마찰계수를 약 0.51로 제시하며, 이는 40°에서 μ ≈ 0.18에 해당한다.
- wrapAngle은 지배 풀리, 곧 μ·θ가 작은 쪽(보통 작은 풀리)의 감김각이다(belt.drive-geometry.v1에서 구함).
- beltCount n가닥이 동력을 똑같이 나눠 진다. 장력은 한 가닥당 값이고 shaftLoad는 전체 벨트의 값이다. 필요한 가닥수는 n = 1로 계산한 tightSideTension을 한 가닥 허용 장력으로 나누고 올림해서 구한다.
- 원심 장력 Tc = ρ·A·v²는 beltDensity와 beltSectionArea를 줄 때만 계산한다(둘 다 기본값 0). 양쪽 스팬에 더해지지만 축에는 하중을 주지 않으며, 약 10 m/s를 넘으면 무시할 수 없다. V벨트는 한 가닥의 밀도와 단면적으로 단위 길이당 질량을 준다.
- transmittedPower는 공칭 동력이다. serviceFactor Ks(기본값 1, 보통 1.1–1.8)를 곱해 설계 동력으로 만든다. 감김각·길이 보정계수를 포함한 카탈로그의 가닥당 전달 동력 선정은 별도 단계로 여기서 다루지 않는다.
- 굽힘에 의한 장력 최댓값과 벨트 수명은 포함하지 않는다.

**적용 조건**

- 홈 풀리에 걸린 미끄럼 직전 상태의 V벨트

**한계**

- 카탈로그 전달 동력과 그 보정계수는 포함하지 않음
- 굽힘에 의한 장력 최댓값과 벨트 수명은 포함하지 않음

**근거**

- 쐐기 효과 마찰계수 μ/sin(β/2)와 원심 장력을 넣은 캡스턴 식이며, GCU 문제 2와 3의 장력비와 전체 긴장측 장력을 재현한다.
- `SRC-NPTEL-BELT-L3-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod13les3.pdf, 5쪽, 식 13.3.2
- `SRC-NPTEL-BELT-L1-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod13les1.pdf, 8쪽, 식 13.1.10; 9쪽, 식 13.1.11; 10쪽, 식 13.1.13
- `SRC-HU-SHIGLEY10-CH17-01`: https://eis.hu.edu.jo/ACUploads/10526/CH%2017.pdf, 3쪽, 원심 장력, 초기 장력, 벨트 장력식
- `SRC-GCU-BELT-EX-01`: https://edshare.gcu.ac.uk/3303/2/files/belt_drives_worked_examples.pdf, 1-3쪽, 문제 2와 3
- 기준 테스트: `test_gcu_v_belt_problems`, `test_v_belt_count_shares_power`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "belt.v-belt-tensions.v1",
  "inputs": {
    "transmittedPower": "? W",
    "beltSpeed": "? m/s",
    "frictionCoefficient": "?",
    "wrapAngle": "? rad",
    "beltDensity": "0 kg/m³  (optional; default 0 kg/m³)",
    "beltSectionArea": "0 m²  (optional; default 0 m²)",
    "serviceFactor": "1  (optional; default 1)",
    "grooveAngle": "? rad",
    "beltCount": "1  (optional; default 1)"
  }
}
```

</details>
