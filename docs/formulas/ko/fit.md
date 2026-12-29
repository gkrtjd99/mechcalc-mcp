# 끼워맞춤·공차

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../fit.md)

- [억지 끼워맞춤 면압·응력·전달 토크 (라메 두꺼운 원통)](#fitinterference-pressurev1)
- [ISO 286 끼워맞춤: 구멍·축 허용차와 틈새·죔새](#fitiso286-fit-limitsv1)
- [ISO 286 기본 공차 (IT 등급 계산식)](#fitiso286-standard-tolerancev1)
- [열박음 조립 가열 온도](#fitshrink-assembly-temperaturev1)
- [치수 공차 누적 (최악 조건·RSS·통계)](#fittolerance-stack-upv1)

<a id="fitinterference-pressurev1"></a>
### 억지 끼워맞춤 면압·응력·전달 토크 (라메 두꺼운 원통) (Interference fit contact pressure, stresses and holding torque (Lamé))

`fit.interference-pressure.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

서로 다른 재료의 허브와 중실 또는 중공 축 사이 압입·열박음 끼워맞춤의 접촉 압력을 라메의 두꺼운 원통 이론으로 구하고, 허브와 축 구멍면의 응력, 그리고 접촉면 마찰로 전달할 수 있는 축방향 힘과 토크를 계산합니다.

```math
p=\frac{\delta}{d\left[\frac{1}{E_o}\left(\frac{d_o^2+d^2}{d_o^2-d^2}+\nu_o\right)+\frac{1}{E_i}\left(\frac{d^2+d_i^2}{d^2-d_i^2}-\nu_i\right)\right]},\quad \sigma_{t,\mathrm{hub}}=p\frac{d_o^2+d^2}{d_o^2-d^2},\quad \sigma_{t,\mathrm{shaft}}=-p\frac{d^2+d_i^2}{d^2-d_i^2},\quad F_a=\mu p\pi dL,\quad T=\frac{\mu p\pi d^2L}{2}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `fitDiameter` | 길이 | m | 필수 |  |
| `hubOuterDiameter` | 길이 | m | 필수 |  |
| `shaftInnerDiameter` | 길이 | m | 선택; 기본값 0 m |  |
| `diametralInterference` | 길이 | m | 필수 |  |
| `hubElasticModulus` | 응력 | Pa | 필수 |  |
| `hubPoissonRatio` | 비율 | – | 필수 |  |
| `shaftElasticModulus` | 응력 | Pa | 필수 |  |
| `shaftPoissonRatio` | 비율 | – | 필수 |  |
| `fitLength` | 길이 | m | 선택 |  |
| `frictionCoefficient` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `contactPressure` | 압력 | Pa |
| `hubTangentialStress` | 응력 | Pa |
| `hubRadialStress` | 응력 | Pa |
| `hubVonMisesStress` | 응력 | Pa |
| `shaftTangentialStress` | 응력 | Pa |
| `shaftVonMisesStress` | 응력 | Pa |
| `hubBoreExpansion` | 길이 | m |
| `shaftContraction` | 길이 | m |
| `axialForceCapacity` | 힘 | N |
| `torqueCapacity` | 토크 | N·m |

**가정**

- diametralInterference δ는 축 지름과 구멍 지름의 차(반지름 죔새의 두 배)입니다. 체결력 확인에는 끼워맞춤의 최소 죔새를, 응력 확인에는 최대 죔새를 쓰십시오.
- 허브와 축의 길이가 같고 평면 응력으로 볼 수 있을 만큼 길다고 봅니다. 축이 더 길면 허브 끝단의 면압과 응력이 커지므로 응력 집중 계수를 적용해야 합니다.
- 응력은 가장 큰 접촉면에서 계산합니다. 허브는 원주 방향 인장 p·Co와 반지름 방향 −p, 축은 원주 방향 −p·Ci(중실 축이면 −p)입니다. 폰 미세스 응력을 각 부품의 항복 강도와 비교하십시오.
- frictionCoefficient에는 기본값이 없습니다. 건조한 강재는 보통 0.1~0.2 정도이며, 기름을 바르고 압입하면 더 낮습니다. 전달 능력은 접촉 압력이 끼워맞춤 길이 전체에 고르게 작용한다고 가정합니다.
- fitLength와 frictionCoefficient는 axialForceCapacity와 torqueCapacity를 구할 때만 필요합니다. 둘 다 없으면 접촉 압력, 응력, 지름 변화만 보여 줍니다.
- 열박음 조립에 필요한 가열·냉각 온도는 fit.shrink-assembly-temperature.v1로, ISO 공차 폭은 fit.iso286-standard-tolerance.v1로 이어서 계산하십시오.

**적용 조건**

- 길이가 같은 허브와 축, 선형 탄성, 평면 응력
- 지름에 비해 작은 죔새

**한계**

- 축이 허브보다 길면 허브 끝단에서 면압과 응력이 커지므로 그곳에 응력 집중 계수를 적용하십시오
- 표면 평탄화, 원심력에 의한 풀림, 사용 중 온도차는 포함하지 않습니다

**근거**

- 재료가 다른 허브와 중실 또는 중공 축의 라메 두꺼운 원통 압입: 반지름 죔새와 부재 상수 Ko, Ki로 구한 접촉 압력, 구멍면 응력, 마찰로 버틸 수 있는 축방향 힘과 토크입니다. 출처 튜토리얼의 예제와 강의 풀이의 두 문항을 모두 재현합니다.
- `SRC-SHIGLEY-TUT-3-16-01`: https://highered.mheducation.com/sites/dl/free/0071311130/365764/Ch03_Section16_Press_and_Shrink_Fits.pdf, 2~3쪽, 식 T-1, T-2와 수정된 식 3-56
- `SRC-SHIGLEY-TUT-3-16-01`: https://highered.mheducation.com/sites/dl/free/0071311130/365764/Ch03_Section16_Press_and_Shrink_Fits.pdf, 4~6쪽, 예제 T3.16.1
- `SRC-PITT-MEMS1029-HW02-01`: https://jinliuchao.github.io//files/Course_Materials/Undergraduate_Course/MEMS1029/HW02_Solution.pdf, 1~2쪽, 접촉 압력, 허브 응력과 전달 토크
- `SRC-PITT-MEMS1029-HW02-01`: https://jinliuchao.github.io//files/Course_Materials/Undergraduate_Course/MEMS1029/HW02_Solution.pdf, 4~5쪽, 접촉 압력, 허브 응력과 마찰력
- 기준 테스트: `test_interference_fit_shigley_tutorial`, `test_interference_fit_course_solution_mixed_materials`, `test_interference_fit_course_solution_si`, `test_optional_target_time_and_fit_capacity`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fit.interference-pressure.v1",
  "inputs": {
    "fitDiameter": "? mm",
    "hubOuterDiameter": "? mm",
    "shaftInnerDiameter": "0 m  (optional; default 0 m)",
    "diametralInterference": "? mm",
    "hubElasticModulus": "? MPa",
    "hubPoissonRatio": "?",
    "shaftElasticModulus": "? MPa",
    "shaftPoissonRatio": "?",
    "fitLength": "? mm  (optional)",
    "frictionCoefficient": "?  (optional)"
  }
}
```

</details>

<a id="fitiso286-fit-limitsv1"></a>
### ISO 286 끼워맞춤: 구멍·축 허용차와 틈새·죔새 (ISO 286 fit: hole and shaft limit deviations, clearance and interference)

`fit.iso286-fit-limits.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

구멍과 축 공차역 클래스(예: H7, g6)의 위·아래 치수 허용차를 ISO 286-1 표에서 구하고, 끼워맞춤의 최대·최소 틈새 또는 죔새와 헐거운·중간·억지 끼워맞춤 여부를 판정합니다. 기준 치수 500 mm 이하, 공차 등급 IT5~IT11.

```math
ES=EI+IT_h,\quad ei=es-IT_s,\quad C_{\max}=ES-ei,\quad C_{\min}=EI-es,\quad I=-C
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `nominalSize` | 길이 | m | 필수 |  |
| `holeClass` | 텍스트 | – | 필수 |  |
| `shaftClass` | 텍스트 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `holeUpperDeviation` | 길이 | m |
| `holeLowerDeviation` | 길이 | m |
| `shaftUpperDeviation` | 길이 | m |
| `shaftLowerDeviation` | 길이 | m |
| `holeTolerance` | 길이 | m |
| `shaftTolerance` | 길이 | m |
| `maximumClearance` | 길이 | m |
| `minimumClearance` | 길이 | m |
| `maximumInterference` | 길이 | m |
| `minimumInterference` | 길이 | m |
| `fitType` | 텍스트 | – |

**가정**

- 기본 공차와 기초 편차는 ISO 286-1 표 1~3의 값이며, 규격은 이 표 값을 우선 적용하도록 정합니다. 치수 구간은 하한 초과, 상한 이하입니다.
- IT8 이하의 구멍 K, M, N과 IT7 이하의 구멍 P, R, S에는 ISO 286-1 A.4.2항의 Δ = ITn − IT(n−1) 보정을 적용합니다. 그래서 예컨대 H7/p6와 P7/h6의 죔새가 같습니다. 250~315 mm의 M6에는 특례값 ES = −9 µm를 씁니다.
- JS와 js는 ±IT/2로 대칭이며, IT가 홀수여도 반올림하지 않습니다. ISO 286-1은 JS7~JS11을 정수 µm로 내려 맞추는 것을 허용합니다.
- 음의 틈새는 죔새입니다: maximumInterference = −minimumClearance, minimumInterference = −maximumClearance. 최소 틈새가 0 이상이면 헐거운 끼워맞춤, 최대 틈새가 0 이하이면 억지 끼워맞춤, 그 밖에는 중간 끼워맞춤입니다.
- 허용차는 20 °C 기준입니다. 형상 오차, 표면 거칠기, 열·탄성 변형은 포함하지 않습니다. 억지 끼워맞춤의 접촉 압력과 전달 토크는 fit.interference-pressure.v1을 쓰십시오.

**적용 조건**

- 기준 치수 500 mm 이하, 공차 등급 IT5~IT11
- 구멍 D, E, F, G, H, JS, K, M, N, P, R, S와 축 d, e, f, g, h, js, k, m, n, p, r, s

**한계**

- 20 °C 기준 허용차이며, 열팽창과 형상 오차는 포함하지 않습니다
- IT8을 넘는 K는 3 mm 이하에서만 정의되고, IT8을 넘는 N은 1 mm 이하에 쓰지 않습니다

**근거**

- ISO 286-1 표의 기본 공차와 기초 편차로 치수 허용차를 구하고, IT8 이하의 K, M, N과 IT7 이하의 P, R, S에는 Δ 규칙을 적용하며, 틈새는 허용차의 차로 구합니다. 표는 규격에서 옮겨 적었고, 테스트에서 ISO 286-2의 허용차 표와 규격의 기초 편차 계산식으로 대조합니다.
- `SRC-IS919-1-ISO286-1-01`: https://law.resource.org/pub/in/bis/S01/is.919.1.1993.pdf, 11쪽(PDF 16쪽), 표 1, 기본 공차
- `SRC-IS919-1-ISO286-1-01`: https://law.resource.org/pub/in/bis/S01/is.919.1.1993.pdf, 12~13쪽(PDF 17~18쪽), 표 2, 축
- `SRC-IS919-1-ISO286-1-01`: https://law.resource.org/pub/in/bis/S01/is.919.1.1993.pdf, 14~15쪽(PDF 19~20쪽), 표 3, 구멍과 Δ 값
- `SRC-IS919-1-ISO286-1-01`: https://law.resource.org/pub/in/bis/S01/is.919.1.1993.pdf, 20쪽(PDF 25쪽), A.4.2항, Δ 규칙
- `SRC-IS919-1-ISO286-1-01`: https://law.resource.org/pub/in/bis/S01/is.919.1.1993.pdf, 21쪽(PDF 26쪽), 표 9, 대조용 계산식
- `SRC-IS919-2-ISO286-2-01`: https://law.resource.org/pub/in/bis/S01/is.919.2.1993.pdf, 13~16쪽(PDF 18~21쪽), 표 7~10, 구멍 JS~P
- `SRC-IS919-2-ISO286-2-01`: https://law.resource.org/pub/in/bis/S01/is.919.2.1993.pdf, 30쪽(PDF 35쪽), 표 24, 축 k
- 기준 테스트: `test_published_fit_limits_at_50_mm`, `test_hole_limits_match_iso_286_2`, `test_tables_agree_with_the_iso_286_formulas`, `test_delta_rule_matches_published_delta_values`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fit.iso286-fit-limits.v1",
  "inputs": {
    "nominalSize": "? mm",
    "holeClass": "?",
    "shaftClass": "?"
  }
}
```

</details>

<a id="fitiso286-standard-tolerancev1"></a>
### ISO 286 기본 공차 (IT 등급 계산식) (ISO 286 standard tolerance (IT grade formula))

`fit.iso286-standard-tolerance.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

기준 치수와 공차 등급 IT5~IT18에 대한 ISO 286 기본 공차의 폭을 치수 구간 기하 평균에서의 공차 단위로 계산합니다. 값을 반올림하지 않으므로 규격 표의 값이 우선합니다.

```math
i=0.45\sqrt[3]{D}+0.001D\ (D\le 500\,\mathrm{mm}),\quad I=0.004D+2.1\ (500<D\le 3150\,\mathrm{mm}),\quad D=\sqrt{D_1D_2},\quad \mathrm{IT}=k\,i,\ k=7,10,16,25,40,64,100,\ldots
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `nominalSize` | 길이 | m | 필수 |  |
| `grade` | 텍스트 | – | 필수 | `IT5`, `IT6`, `IT7`, `IT8`, `IT9`, `IT10`, `IT11`, `IT12`, `IT13`, `IT14`, `IT15`, `IT16`, `IT17`, `IT18` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `sizeStepFrom` | 길이 | m |
| `sizeStepTo` | 길이 | m |
| `geometricMeanDiameter` | 길이 | m |
| `toleranceFactor` | 길이 | m |
| `gradeMultiplier` | 비율 | – |
| `standardTolerance` | 길이 | m |

**가정**

- 치수 구간은 ISO 286-1 표 4의 주 구간(하한 초과, 상한 이하)입니다. 3 mm 이하의 첫 구간은 D = √(1·3) = 1.732 mm를 씁니다.
- 등급 배수: IT5 7, IT6 10, IT7 16, IT8 25, IT9 40, IT10 64, IT11 100, IT12 160, IT13 250, IT14 400, IT15 640, IT16 1000, IT17 1600, IT18 2500이며, 두 치수 범위에 모두 같습니다.
- 결과는 반올림하지 않습니다. ISO 286-1 표 1은 이 값을 반올림하며(IT6의 3~6 mm처럼 몇몇 작은 치수에서는 계산값과 다르기도 함), 도면에는 표 값을 쓰십시오. 이 식은 표 사이의 치수나 등급, 그리고 확인용입니다.
- IT01~IT4(500 mm 이하에서 단일 식이 없음)와 공차역의 위치를 정하는 기초 편차는 다루지 않습니다. IT14~IT18은 1 mm 이하 치수에는 쓰지 않으므로 거부합니다.

**적용 조건**

- 기준 치수 3150 mm 이하, 공차 등급 IT5~IT18

**한계**

- 계산값은 반올림하지 않으며, ISO 286-1의 표 값이 우선합니다
- IT01~IT4와 기초 편차는 다루지 않습니다

**근거**

- 공차 단위 i = 0.45∛D + 0.001D(500 mm 이하) 또는 I = 0.004D + 2.1(500~3150 mm)을 주 치수 구간의 기하 평균에서 구하고 등급 배수를 곱합니다. 이 값을 반올림한 규격 자체의 공차 표로 확인했습니다.
- `SRC-IS919-1-ISO286-1-01`: https://law.resource.org/pub/in/bis/S01/is.919.1.1993.pdf, 17~18쪽(PDF 22~23쪽), A.2항과 표 4
- `SRC-IS919-1-ISO286-1-01`: https://law.resource.org/pub/in/bis/S01/is.919.1.1993.pdf, 18쪽(PDF 23쪽), A.3.2.2항
- `SRC-IS919-1-ISO286-1-01`: https://law.resource.org/pub/in/bis/S01/is.919.1.1993.pdf, 19쪽(PDF 24쪽), A.3.3항과 표 7, 8
- `SRC-IS919-1-ISO286-1-01`: https://law.resource.org/pub/in/bis/S01/is.919.1.1993.pdf, 11쪽(PDF 16쪽), 표 1
- 기준 테스트: `test_iso286_matches_table_1`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fit.iso286-standard-tolerance.v1",
  "inputs": {
    "nominalSize": "? mm",
    "grade": "IT5 | IT6 | IT7 | IT8 | IT9 | IT10 | IT11 | IT12 | IT13 | IT14 | IT15 | IT16 | IT17 | IT18"
  }
}
```

</details>

<a id="fitshrink-assembly-temperaturev1"></a>
### 열박음 조립 가열 온도 (Shrink-fit assembly heating temperature)

`fit.shrink-assembly-temperature.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

끼워맞춤의 최대 죔새에서 허브 구멍이 조립 틈새만큼 축보다 커지도록 허브를 가열해야 하는 온도이며, 축을 냉각해 돕는 경우도 계산합니다.

```math
\Delta T_h=\frac{\delta_{\max}+s-\alpha_s d\,\Delta T_s}{\alpha_h d},\quad s=c\,d,\quad T_h=T_0+\Delta T_h
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `fitDiameter` | 길이 | m | 필수 |  |
| `maximumDiametralInterference` | 길이 | m | 필수 |  |
| `hubExpansionCoefficient` | 선팽창계수 | 1/K | 필수 |  |
| `joiningClearanceRatio` | 비율 | – | 선택 |  |
| `assemblyClearance` | 길이 | m | 선택 |  |
| `shaftExpansionCoefficient` | 선팽창계수 | 1/K | 선택; 기본값 0 1/K |  |
| `shaftCooling` | 온도차 | K | 선택; 기본값 0 K |  |
| `ambientTemperature` | 온도 | K | 선택; 기본값 293.15 K |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `joiningClearance` | 길이 | m |
| `shaftContraction` | 길이 | m |
| `requiredBoreGrowth` | 길이 | m |
| `hubTemperatureRise` | 온도차 | K |
| `hubTemperature` | 온도 | K |
| `shaftTemperature` | 온도 | K |

**가정**

- maximumDiametralInterference는 공차가 주어진 끼워맞춤에서 가장 큰 죔새(최대 축, 최소 구멍)입니다.
- joiningClearanceRatio c의 기본값은 0.001로, DIN 7190-1이 개별 조립에 제안하는 0.001·d의 조립 틈새입니다. 틈새 없이 계산하려면 0을 넣으십시오.
- assemblyClearance는 조립 틈새 s 자체(예: 0.05 mm)로, joiningClearanceRatio 대신 줄 수 있으며 주어진 값을 그대로 씁니다.
- shaftCooling(기본값 0)은 축을 주위 온도보다 낮춘 온도차이며, shaftExpansionCoefficient는 축의 열팽창 계수입니다. 축 냉각만으로 충분하면 허브 온도 상승은 0입니다.
- 열팽창 계수가 일정한 선형 팽창으로 봅니다(강은 약 11~13 ppm/K). 허브는 뜨임 온도 아래로 유지하고, 옮기는 동안의 열 손실을 고려해 여유를 두십시오.
- 끼워맞춤의 면압과 전달 토크는 fit.interference-pressure.v1에서 구합니다.

**적용 조건**

- 허브를 가열해 조립하는 원통 열박음, 필요하면 축 냉각 병행

**한계**

- 열팽창 계수는 일정하다고 봅니다. 온도 범위가 크면 평균 열팽창 계수를 쓰십시오
- 허브 재료의 뜨임 한계와 옮기는 동안의 열 손실은 확인하지 않습니다

**근거**

- 선형 열팽창: 허브 구멍은 최대 죔새에 조립 틈새를 더하고 냉각한 축의 수축량을 뺀 만큼 커져야 합니다. 출처 논문의 열박음 예제를 재현합니다. 논문에 인쇄된 식은 허브의 열팽창 계수를 축 온도와 짝지었지만, 논문의 수치는 여기서처럼 각 계수를 그 부품의 온도와 짝지어야 나옵니다.
- `SRC-ETB-SHRINK-FITS-01`: https://engineeringtoolbox.com/assembly-shrink-fits-d_951.html, 식 1과 2
- `SRC-MDPI-MACHINES-13-776-01`: https://www.mdpi.com/2075-1702/13/9/776, 4.1.2절, 식 4와 5
- 기준 테스트: `test_shrink_temperature_reproduces_mdpi_example`, `test_shrink_fit_clearance_in_millimetres`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fit.shrink-assembly-temperature.v1",
  "inputs": {
    "fitDiameter": "? mm",
    "maximumDiametralInterference": "? mm",
    "hubExpansionCoefficient": "? 1/K",
    "joiningClearanceRatio": "?  (optional)",
    "assemblyClearance": "? mm  (optional)",
    "shaftExpansionCoefficient": "0 1/K  (optional; default 0 1/K)",
    "shaftCooling": "0 K  (optional; default 0 K)",
    "ambientTemperature": "293.15 K  (optional; default 293.15 K)"
  }
}
```

</details>

<a id="fittolerance-stack-upv1"></a>
### 치수 공차 누적 (최악 조건·RSS·통계) (Linear tolerance stack-up (worst case, RSS, statistical))

`fit.tolerance-stack-up.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

더하거나 빼는 2~8개 치수가 틈새 같은 조립 치수를 이루는 치수 사슬의 공차 누적입니다. 평균 결과 Σ ±μi, 최악 조건 공차 Σ ti와 제곱합 제곱근(RSS) 공차 √Σ ti²와 각 한계를 구하고, 공정 표준편차가 있으면 통계적 평균과 한계 μA ± z·√Σσi²도 구합니다. 필요한 최솟값이나 최댓값을 주면 최악 조건과 RSS 한계에 대한 판정을 줍니다.

```math
\mu_A=\sum\pm\mu_i,\quad t_{WC}=\sum t_i,\quad t_{RSS}=\sqrt{\sum t_i^2},\quad A=\mu_A\pm\frac{t_A}{2},\quad \sigma_A=\sqrt{\sum\sigma_i^2}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `dimension1` | 길이 | m | 필수 |  |
| `dimension1Direction` | 텍스트 | – | 선택 | `add`, `subtract` |
| `dimension1Tolerance` | 길이 | m | 선택 |  |
| `dimension1UpperDeviation` | 길이 | m | 선택 |  |
| `dimension1LowerDeviation` | 길이 | m | 선택 |  |
| `dimension1ProcessMean` | 길이 | m | 선택 |  |
| `dimension1ProcessSigma` | 길이 | m | 선택 |  |
| `dimension2` | 길이 | m | 필수 |  |
| `dimension2Direction` | 텍스트 | – | 선택 | `add`, `subtract` |
| `dimension2Tolerance` | 길이 | m | 선택 |  |
| `dimension2UpperDeviation` | 길이 | m | 선택 |  |
| `dimension2LowerDeviation` | 길이 | m | 선택 |  |
| `dimension2ProcessMean` | 길이 | m | 선택 |  |
| `dimension2ProcessSigma` | 길이 | m | 선택 |  |
| `dimension3` | 길이 | m | 선택 |  |
| `dimension3Direction` | 텍스트 | – | 선택 | `add`, `subtract` |
| `dimension3Tolerance` | 길이 | m | 선택 |  |
| `dimension3UpperDeviation` | 길이 | m | 선택 |  |
| `dimension3LowerDeviation` | 길이 | m | 선택 |  |
| `dimension3ProcessMean` | 길이 | m | 선택 |  |
| `dimension3ProcessSigma` | 길이 | m | 선택 |  |
| `dimension4` | 길이 | m | 선택 |  |
| `dimension4Direction` | 텍스트 | – | 선택 | `add`, `subtract` |
| `dimension4Tolerance` | 길이 | m | 선택 |  |
| `dimension4UpperDeviation` | 길이 | m | 선택 |  |
| `dimension4LowerDeviation` | 길이 | m | 선택 |  |
| `dimension4ProcessMean` | 길이 | m | 선택 |  |
| `dimension4ProcessSigma` | 길이 | m | 선택 |  |
| `dimension5` | 길이 | m | 선택 |  |
| `dimension5Direction` | 텍스트 | – | 선택 | `add`, `subtract` |
| `dimension5Tolerance` | 길이 | m | 선택 |  |
| `dimension5UpperDeviation` | 길이 | m | 선택 |  |
| `dimension5LowerDeviation` | 길이 | m | 선택 |  |
| `dimension5ProcessMean` | 길이 | m | 선택 |  |
| `dimension5ProcessSigma` | 길이 | m | 선택 |  |
| `dimension6` | 길이 | m | 선택 |  |
| `dimension6Direction` | 텍스트 | – | 선택 | `add`, `subtract` |
| `dimension6Tolerance` | 길이 | m | 선택 |  |
| `dimension6UpperDeviation` | 길이 | m | 선택 |  |
| `dimension6LowerDeviation` | 길이 | m | 선택 |  |
| `dimension6ProcessMean` | 길이 | m | 선택 |  |
| `dimension6ProcessSigma` | 길이 | m | 선택 |  |
| `dimension7` | 길이 | m | 선택 |  |
| `dimension7Direction` | 텍스트 | – | 선택 | `add`, `subtract` |
| `dimension7Tolerance` | 길이 | m | 선택 |  |
| `dimension7UpperDeviation` | 길이 | m | 선택 |  |
| `dimension7LowerDeviation` | 길이 | m | 선택 |  |
| `dimension7ProcessMean` | 길이 | m | 선택 |  |
| `dimension7ProcessSigma` | 길이 | m | 선택 |  |
| `dimension8` | 길이 | m | 선택 |  |
| `dimension8Direction` | 텍스트 | – | 선택 | `add`, `subtract` |
| `dimension8Tolerance` | 길이 | m | 선택 |  |
| `dimension8UpperDeviation` | 길이 | m | 선택 |  |
| `dimension8LowerDeviation` | 길이 | m | 선택 |  |
| `dimension8ProcessMean` | 길이 | m | 선택 |  |
| `dimension8ProcessSigma` | 길이 | m | 선택 |  |
| `coverageFactor` | 비율 | – | 선택 |  |
| `requiredMinimum` | 길이 | m | 선택 |  |
| `requiredMaximum` | 길이 | m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `dimensionCount` | 개수 | – |
| `nominalResult` | 길이 | m |
| `meanResult` | 길이 | m |
| `worstCaseTolerance` | 길이 | m |
| `worstCaseMaximum` | 길이 | m |
| `worstCaseMinimum` | 길이 | m |
| `rssTolerance` | 길이 | m |
| `rssMaximum` | 길이 | m |
| `rssMinimum` | 길이 | m |
| `statisticalMean` | 길이 | m |
| `statisticalSigma` | 길이 | m |
| `statisticalMaximum` | 길이 | m |
| `statisticalMinimum` | 길이 | m |
| `worstCaseVerdict` | 텍스트 | – |
| `rssVerdict` | 텍스트 | – |

**가정**

- 각 dimension<i>는 ± 공차(dimension<i>Tolerance) 또는 부호가 있는 위·아래 치수 허용차를 가진 기준 치수입니다. 평균은 한계의 가운데, 공차 t는 전체 폭입니다. dimension<i>Direction은 공차 누적식의 부호를 따라 'add'(기본) 또는 'subtract'로 줍니다. 예: A = B + C + D − E − F − G. 치수는 1번부터 차례로 채웁니다.
- 최악 조건은 전체 폭을 더하므로 모든 부품에서 성립합니다. RSS는 각 치수가 서로 독립이고 공차 폭 가운데에 있다고 보아 더 그럴듯하고 좁은 범위를 줍니다. 두 한계 모두 μA ± tA/2입니다.
- 통계적 결과에는 모든 치수의 dimension<i>ProcessSigma가 필요합니다(측정한 dimension<i>ProcessMean은 선택이며, 없으면 한계의 가운데를 씁니다). 한계는 coverageFactor z를 써서 μA ± z·σA이며, 기본값은 정규분포 99 %에 해당하는 2.5758입니다.
- requiredMinimum과 requiredMaximum(예: 0보다 커야 하는 틈새)을 주면 최악 조건과 RSS 한계에 대한 판정을 줍니다.

**적용 조건**

- 더하거나 빼는 서로 독립인 치수 8개 이하로 된 1차원 치수 사슬

**한계**

- 기하 공차는 먼저 같은 효과의 ± 치수로 바꿔야 합니다. 각도 사슬과 비선형 사슬은 다루지 않습니다
- RSS와 통계적 방법은 치수가 서로 독립이며 공차 가운데에 있거나(RSS) 정규분포를 따른다고(통계) 가정합니다

**근거**

- 각 치수를 평균 μ = (Max + Min)/2와 전체 공차 t = Max − Min으로 나타냅니다. 조립 평균은 평균들의 부호 합, 최악 조건 공차는 공차의 합, RSS 공차는 공차 제곱합의 제곱근이며, 한계는 μA ± tA/2입니다. 통계적 방법은 공정 평균의 부호 합과 σA = √Σσi²를 쓰고 한계는 μA ± z·σA(99 %에 z = 2.5758)입니다. 핸드북의 치수 사슬 A = B + C + D − E − F − G에 대한 세 결과를 모두 재현합니다: 최악 조건 0.1588 ± 0.0134(0.1454~0.1722), RSS 0.152299~0.165301, 통계적 μA 0.159508, σA 0.001879, 0.154668~0.164348.
- `SRC-MACHINERYS-HANDBOOK-32-01`: Machinery's Handbook, 32nd edition (Oberg et al., Industrial Press, 2024), 'Tolerance Analysis and Assignment', 식 (1)~(8), 그림 5와 6, 최악 조건·RSS·통계 예제, 인쇄 쪽 685-687 (PDF 699-701쪽)
- 기준 테스트: `test_stack_up_handbook_worst_case_and_rss`, `test_stack_up_handbook_statistical`, `test_stack_up_asymmetric_deviations_and_requirement`, `test_stack_up_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fit.tolerance-stack-up.v1",
  "inputs": {
    "dimension1": "? mm",
    "dimension1Direction": "add | subtract  (optional)",
    "dimension1Tolerance": "? mm  (optional)",
    "dimension1UpperDeviation": "? mm  (optional)",
    "dimension1LowerDeviation": "? mm  (optional)",
    "dimension1ProcessMean": "? mm  (optional)",
    "dimension1ProcessSigma": "? mm  (optional)",
    "dimension2": "? mm",
    "dimension2Direction": "add | subtract  (optional)",
    "dimension2Tolerance": "? mm  (optional)",
    "dimension2UpperDeviation": "? mm  (optional)",
    "dimension2LowerDeviation": "? mm  (optional)",
    "dimension2ProcessMean": "? mm  (optional)",
    "dimension2ProcessSigma": "? mm  (optional)",
    "dimension3": "? mm  (optional)",
    "dimension3Direction": "add | subtract  (optional)",
    "dimension3Tolerance": "? mm  (optional)",
    "dimension3UpperDeviation": "? mm  (optional)",
    "dimension3LowerDeviation": "? mm  (optional)",
    "dimension3ProcessMean": "? mm  (optional)",
    "dimension3ProcessSigma": "? mm  (optional)",
    "dimension4": "? mm  (optional)",
    "dimension4Direction": "add | subtract  (optional)",
    "dimension4Tolerance": "? mm  (optional)",
    "dimension4UpperDeviation": "? mm  (optional)",
    "dimension4LowerDeviation": "? mm  (optional)",
    "dimension4ProcessMean": "? mm  (optional)",
    "dimension4ProcessSigma": "? mm  (optional)",
    "dimension5": "? mm  (optional)",
    "dimension5Direction": "add | subtract  (optional)",
    "dimension5Tolerance": "? mm  (optional)",
    "dimension5UpperDeviation": "? mm  (optional)",
    "dimension5LowerDeviation": "? mm  (optional)",
    "dimension5ProcessMean": "? mm  (optional)",
    "dimension5ProcessSigma": "? mm  (optional)",
    "dimension6": "? mm  (optional)",
    "dimension6Direction": "add | subtract  (optional)",
    "dimension6Tolerance": "? mm  (optional)",
    "dimension6UpperDeviation": "? mm  (optional)",
    "dimension6LowerDeviation": "? mm  (optional)",
    "dimension6ProcessMean": "? mm  (optional)",
    "dimension6ProcessSigma": "? mm  (optional)",
    "dimension7": "? mm  (optional)",
    "dimension7Direction": "add | subtract  (optional)",
    "dimension7Tolerance": "? mm  (optional)",
    "dimension7UpperDeviation": "? mm  (optional)",
    "dimension7LowerDeviation": "? mm  (optional)",
    "dimension7ProcessMean": "? mm  (optional)",
    "dimension7ProcessSigma": "? mm  (optional)",
    "dimension8": "? mm  (optional)",
    "dimension8Direction": "add | subtract  (optional)",
    "dimension8Tolerance": "? mm  (optional)",
    "dimension8UpperDeviation": "? mm  (optional)",
    "dimension8LowerDeviation": "? mm  (optional)",
    "dimension8ProcessMean": "? mm  (optional)",
    "dimension8ProcessSigma": "? mm  (optional)",
    "coverageFactor": "?  (optional)",
    "requiredMinimum": "? mm  (optional)",
    "requiredMaximum": "? mm  (optional)"
  }
}
```

</details>
