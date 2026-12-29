# 볼트 체결

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../joint.md)

- [볼트의 단순 축 인장 허용하중](#jointbolt-axial-tensile-allowable-loadv1)
- [볼트 그룹의 직접 전단 (볼트당 하중·전단응력·안전율)](#jointbolt-group-direct-shearv1)
- [편심 하중을 받는 볼트 그룹 (1차·2차 전단, 볼트별 하중)](#jointbolt-group-eccentric-shearv1)
- [볼트·피체결물 강성과 결합 상수](#jointbolt-member-stiffnessv1)
- [볼트 공칭 평균 예압의 유효 조임 토크 추정](#jointfastener-nominal-effective-torquev1)
- [단일 접촉면 미끄럼 방지를 위한 최소 볼트 수](#jointfriction-slip-minimum-fastenersv1)
- [미터나사의 인장 응력 단면적](#jointmetric-thread-stress-areav1)
- [예압된 인장 볼트 체결부의 하중과 안전율](#jointpreloaded-tension-jointv1)
- [균등분담 단일 전단면의 최소 볼트 수](#jointsingle-shear-minimum-fastenersv1)
- [마찰계수로 구하는 볼트 조임 토크와 예압 (VDI 2230, M_A = F_M·(0.16P + 0.58d₂μG + D_Km/2·μK))](#jointtightening-torque-frictionv1)

<a id="jointbolt-axial-tensile-allowable-loadv1"></a>
### 볼트의 단순 축 인장 허용하중 (Bolt allowable load in simple axial tension)

`joint.bolt-axial-tensile-allowable-load.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

선정된 기준강도, 안전계수와 유효 인장 단면적에서 단순 축 인장 허용하중을 산출합니다.

```math
\sigma_{\mathrm{allow}}=\frac{\sigma_{\mathrm{ref}}}{SF},\quad F_{\mathrm{allow}}=\sigma_{\mathrm{allow}} A_s
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `referenceStrength` | 응력 | Pa | 필수 |  |
| `safetyFactor` | 비율 | – | 필수 |  |
| `effectiveTensileArea` | 면적 | m² | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `allowableTensileStress` | 응력 | Pa |
| `allowableTensileLoad` | 힘 | N |

**가정**

- 기준강도와 안전계수는 사용자가 재료, 하중 형태 및 적용 설계 기준에 맞게 선택합니다. 이 함수는 강도 종류나 안전계수의 타당성을 선택하거나 확인하지 않습니다.
- 유효 인장 단면적은 하중을 받는 나사부의 실제 유효 단면이며 공칭 원형 단면으로 자동 대체하지 않습니다.
- 단순 축 인장 식입니다. 예압, 피로, 응력집중, 편심, 전단 및 재료와 결합부의 파손은 별도 검토해야 하며 이 결과는 설계 승인이나 보증값이 아닙니다.
- SF는 1 이상이어야 합니다. 선택한 값이 적용 설계 기준에 맞는지는 별도 확인이 필요합니다.

**적용 조건**

- 사용자가 선택한 해당 강도와 유효 인장 단면적; 안전율 >= 1
- 단순 축방향 인장 하중

**한계**

- 안전율을 선정하거나 승인하지 않음
- 피로, 체결력, 굽힘, 전단, 체결부 파손은 제외함

**근거**

- 선택한 기준 강도를 안전율로 나누고 인장 응력 단면적을 곱한 값.
- `SRC-MISUMI-BOLT-TENSILE-01`: https://uk.misumi-ec.com/pdf/fa/2014/P1_2297-2298_F80_EN.pdf, 볼트의 강도(Strength of Bolt), 인장 하중
- 기준 테스트: `misumi-bolt-tensile-load`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "joint.bolt-axial-tensile-allowable-load.v1",
  "inputs": {
    "referenceStrength": "? MPa",
    "safetyFactor": "?",
    "effectiveTensileArea": "? m²"
  }
}
```

</details>

<a id="jointbolt-group-direct-shearv1"></a>
### 볼트 그룹의 직접 전단 (볼트당 하중·전단응력·안전율) (Bolt group in direct shear: load per bolt, shear stress and safety factor)

`joint.bolt-group-direct-shear.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

볼트군 도심을 지나는 전단 하중을 같은 볼트들이 나누어 받을 때, 볼트당 하중, 단일 또는 이중 전단에서 몸통부나 나사부 단면의 평균 전단응력, 전단강도 0.577·Sy(또는 입력한 전단강도)에 대한 안전율을 구한다.

```math
F_1=\frac{V}{n},\quad \tau=\frac{F_1}{m\,A},\quad S_{sy}=0.577S_y,\quad n_s=\frac{S_{sy}}{\tau}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `boltCount` | 개수 | – | 필수 |  |
| `shearLoad` | 힘 | N | 필수 |  |
| `shankDiameter` | 길이 | m | 선택 |  |
| `tensileStressArea` | 면적 | m² | 선택 |  |
| `minorDiameterExternal` | 길이 | m | 선택 |  |
| `shearPlanes` | 텍스트 | – | 선택; 기본값 single | `single`, `double` |
| `yieldStrength` | 응력 | Pa | 선택 |  |
| `shearStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `loadPerBolt` | 힘 | N |
| `shearAreaPerPlane` | 면적 | m² |
| `shearStress` | 응력 | Pa |
| `shearStrength` | 응력 | Pa |
| `safetyFactor` | 비율 | – |

**가정**

- 하중은 같은 볼트 n개의 도심을 지나며 고르게 나뉜다. 편심 하중이면 2차 전단을 더하고, 예압된 마찰 접합이면 joint.friction-slip-minimum-fasteners.v1을 쓴다.
- 단면은 정확히 하나만 입력한다. 전단면에 원통 몸통부가 있으면 shankDiameter, 나사부가 있으면 tensileStressArea나 minorDiameterExternal(골지름 d3)을 쓴다. 두 나사 값은 lookup_standard('M10')에서 얻는다. shearPlanes는 single(기본값) 또는 double이다.
- 강도는 하나까지만 입력한다. yieldStrength(예: lookup_standard('8.8') → 640 MPa)는 최대 전단 변형 에너지설에 따라 Ssy = 0.577·Sy로 쓰고, shearStrength는 그대로 쓴다. 둘 다 없으면 하중과 응력만 돌려준다.
- 판의 면압, 가장자리 찢어짐, 긴 볼트의 굽힘은 검토하지 않는다. 판 두께에 대한 면압은 key.pin-shear-bearing.v1을 쓴다.

**적용 조건**

- 전단을 받는 지압형(미끄럼 한계가 아닌) 볼트 체결부
- 같은 볼트들의 도심을 지나는 하중

**한계**

- 편심 하중(2차 전단)과 판의 면압은 검토하지 않는다
- 마찰 접합은 대신 미끄럼 공식으로 설계한다

**근거**

- 같은 볼트들이 볼트군 도심을 지나는 하중을 나누어 받는다. 볼트 하나가 V/n을 받고(Shigley 1차 전단), 평균 전단응력은 그 하중을 전단면의 볼트 단면적과 전단면 수의 곱으로 나눈 값이다(Shigley 식 8-53, 단일·이중 전단). 전단강도는 최대 전단 변형 에너지설에 따라 0.577·Sy로 둔다. 손계산으로 확인했다.
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 83쪽, 식 8-53, 볼트의 전단 파손
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 89쪽, 1차 전단 F′ = V/n
- `SRC-UFL-FASTENER-GUIDE-01`: https://web.mae.ufl.edu/designlab/Lab%20Assignments/Fastener%20Design%20Guide.pdf, 2쪽(PDF 4쪽), 단일 전단과 이중 전단
- `SRC-WPI-ME3320-LECT09-01`: https://users.wpi.edu/~cfurlong/me3320/lect09-10/Lect09-10.pdf, 13쪽, Ssy = 0.577·Sy
- 기준 테스트: `test_bolt_group_shear_thread_area_by_hand`, `test_bolt_group_shear_shank_double_shear`, `test_bolt_group_shear_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "joint.bolt-group-direct-shear.v1",
  "inputs": {
    "boltCount": "?",
    "shearLoad": "? N",
    "shankDiameter": "? mm  (optional)",
    "tensileStressArea": "? m²  (optional)",
    "minorDiameterExternal": "? mm  (optional)",
    "shearPlanes": "single  (optional; default single)",
    "yieldStrength": "? MPa  (optional)",
    "shearStrength": "? MPa  (optional)"
  }
}
```

</details>

<a id="jointbolt-group-eccentric-shearv1"></a>
### 편심 하중을 받는 볼트 그룹 (1차·2차 전단, 볼트별 하중) (Bolt group under an eccentric in-plane load: primary and secondary shear on each bolt)

`joint.bolt-group-eccentric-shear.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

도심을 벗어난 면내 하중을 받는 볼트 그룹(브래킷이나 외팔로 고정한 바)의 각 볼트 하중: 도심, 도심에 대한 모멘트, 1차 전단 F/n, 2차 전단 M·r/Σr²와 각 볼트에서의 벡터 합, 가장 큰 하중을 받는 볼트와 그 전단응력, 지압응력, 안전율을 구합니다. 볼트는 좌표(최대 12개) 또는 원형·직사각형 배열로 줍니다.

```math
F'=\frac{F}{n},\quad F''_i=\frac{M\,r_i}{\sum r_j^2},\quad \vec F_i=\vec F'+\vec F''_i,\quad \tau=\frac{F_{\max}}{mA},\quad \sigma_b=\frac{F_{\max}}{t\,d}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `boltX1` | 길이 | m | 선택 |  |
| `boltY1` | 길이 | m | 선택 |  |
| `boltX2` | 길이 | m | 선택 |  |
| `boltY2` | 길이 | m | 선택 |  |
| `boltX3` | 길이 | m | 선택 |  |
| `boltY3` | 길이 | m | 선택 |  |
| `boltX4` | 길이 | m | 선택 |  |
| `boltY4` | 길이 | m | 선택 |  |
| `boltX5` | 길이 | m | 선택 |  |
| `boltY5` | 길이 | m | 선택 |  |
| `boltX6` | 길이 | m | 선택 |  |
| `boltY6` | 길이 | m | 선택 |  |
| `boltX7` | 길이 | m | 선택 |  |
| `boltY7` | 길이 | m | 선택 |  |
| `boltX8` | 길이 | m | 선택 |  |
| `boltY8` | 길이 | m | 선택 |  |
| `boltX9` | 길이 | m | 선택 |  |
| `boltY9` | 길이 | m | 선택 |  |
| `boltX10` | 길이 | m | 선택 |  |
| `boltY10` | 길이 | m | 선택 |  |
| `boltX11` | 길이 | m | 선택 |  |
| `boltY11` | 길이 | m | 선택 |  |
| `boltX12` | 길이 | m | 선택 |  |
| `boltY12` | 길이 | m | 선택 |  |
| `pattern` | 텍스트 | – | 선택 | `circle`, `rectangular-grid` |
| `boltCount` | 개수 | – | 선택 |  |
| `boltCircleDiameter` | 길이 | m | 선택 |  |
| `patternAngle` | 각도 | rad | 선택 |  |
| `rowCount` | 개수 | – | 선택 |  |
| `columnCount` | 개수 | – | 선택 |  |
| `pitchX` | 길이 | m | 선택 |  |
| `pitchY` | 길이 | m | 선택 |  |
| `forceX` | 힘 | N | 선택 |  |
| `forceY` | 힘 | N | 선택 |  |
| `loadPointX` | 길이 | m | 선택 |  |
| `loadPointY` | 길이 | m | 선택 |  |
| `moment` | 토크 | N·m | 선택 |  |
| `shankDiameter` | 길이 | m | 선택 |  |
| `shearArea` | 면적 | m² | 선택 |  |
| `shearPlanes` | 텍스트 | – | 선택; 기본값 single | `single`, `double` |
| `plateThickness` | 길이 | m | 선택 |  |
| `yieldStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `boltCount` | 개수 | – |
| `centroidX` | 길이 | m |
| `centroidY` | 길이 | m |
| `momentAboutCentroid` | 토크 | N·m |
| `sumOfSquaredRadii` | 면적 | m² |
| `primaryShearPerBolt` | 힘 | N |
| `maximumSecondaryShear` | 힘 | N |
| `maximumBoltLoad` | 힘 | N |
| `governingBolt` | 텍스트 | – |
| `boltLoad1` | 힘 | N |
| `boltLoad2` | 힘 | N |
| `boltLoad3` | 힘 | N |
| `boltLoad4` | 힘 | N |
| `boltLoad5` | 힘 | N |
| `boltLoad6` | 힘 | N |
| `boltLoad7` | 힘 | N |
| `boltLoad8` | 힘 | N |
| `boltLoad9` | 힘 | N |
| `boltLoad10` | 힘 | N |
| `boltLoad11` | 힘 | N |
| `boltLoad12` | 힘 | N |
| `shearAreaPerPlane` | 면적 | m² |
| `shearStress` | 응력 | Pa |
| `bearingStress` | 응력 | Pa |
| `shearYieldStrength` | 응력 | Pa |
| `safetyFactor` | 비율 | – |

**가정**

- 모든 볼트는 지름이 같고 꼭 맞게 끼워지며(또는 예압이 없어진 것으로 보아 마찰을 무시), 판은 강체입니다. 판은 볼트 그룹 도심을 중심으로 돌고, 각 볼트의 2차 전단은 도심까지 거리에 비례합니다.
- 볼트: 하나의 x-y 좌표계에서 boltX1, boltY1, boltX2, boltY2, …(2개 이상, 최대 12개), 또는 pattern 'circle'(boltCircleDiameter 위에 boltCount개, 첫 볼트는 +x에서 patternAngle, 기본 0°)이나 'rectangular-grid'(pitchX, pitchY 간격의 rowCount × columnCount)로 주며, 배열은 원점이 중심이고 왼쪽 위부터 행 순서로 번호를 매깁니다.
- 하중: forceX와 forceY는 면내 힘의 성분이며 점 loadPointX, loadPointY(기본은 도심)를 지납니다. moment는 우력을 더하며 반시계 방향이 양입니다. 도심에 대한 모멘트는 M = (xP − x̄)·Fy − (yP − ȳ)·Fx + M0입니다.
- boltLoad1 …은 볼트 12개까지 각 볼트의 합력을 주며, governingBolt는 가장 큰 하중을 받는 볼트를 가리킵니다.
- shankDiameter(전단면에 나사부가 있으면 shearArea, 예를 들어 lookup_standard의 유효 단면적)를 주면 shearPlanes single(기본) 또는 double로 전단응력 F/(m·A)를 구합니다. plateThickness와 shankDiameter를 주면 가장 얇은 판의 지압응력을 구합니다. yieldStrength를 주면 Ssy = 0.577·Sy와 전단 안전율을 줍니다.
- 판의 순단면 인장, 가장자리 찢김과 굽힘, 면외 하중에 의한 볼트 인장, 마찰 접합(미끄럼 한계) 이음은 확인하지 않습니다. 도심을 지나는 하중은 joint.bolt-group-direct-shear.v1을 보십시오.

**적용 조건**

- 면내 하중을 전단과 지압으로 받는 같은 지름의 꼭 맞는 볼트, 숄더 볼트, 핀, 리벳

**한계**

- 판은 강체로 볼트 그룹 도심을 중심으로 회전하며, 예압에 의한 마찰은 무시합니다
- 지름이 다른 볼트, 면외 하중, 판의 순단면과 가장자리 거리는 다루지 않습니다

**근거**

- 편심 면내 하중을 받는 볼트 그룹: 같은 볼트의 도심, 하중 방향의 1차 전단 F/n, 도심에서의 반지름에 수직인 2차 전단 M·r/Σr², 각 볼트에서의 벡터 합을 구하며, 가장 큰 합력으로 볼트 전단응력과 가장 얇은 판의 지압응력을 구합니다. 예제 8–7을 재현합니다: 1차 전단 4 kN, 2차 전단 17.7 kN, 볼트 A·B 21.0 kN, C·D 14.8 kN, 몸통 전단응력 104 MPa, 10 mm 채널 웨브의 지압 131 MPa.
- `SRC-SHIGLEY-MED-2024-01`: R. G. Budynas, J. K. Nisbett, Shigley's Mechanical Engineering Design, 2024 release (McGraw Hill), 8–12절, 식 (8–53), (8–55)~(8–57), 예제 8–7, 474–482쪽
- 기준 테스트: `test_eccentric_bolt_group_shigley_example_8_7`, `test_eccentric_bolt_group_patterns`, `test_eccentric_bolt_group_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "joint.bolt-group-eccentric-shear.v1",
  "inputs": {
    "boltX1": "? mm  (optional)",
    "boltY1": "? mm  (optional)",
    "boltX2": "? mm  (optional)",
    "boltY2": "? mm  (optional)",
    "boltX3": "? mm  (optional)",
    "boltY3": "? mm  (optional)",
    "boltX4": "? mm  (optional)",
    "boltY4": "? mm  (optional)",
    "boltX5": "? mm  (optional)",
    "boltY5": "? mm  (optional)",
    "boltX6": "? mm  (optional)",
    "boltY6": "? mm  (optional)",
    "boltX7": "? mm  (optional)",
    "boltY7": "? mm  (optional)",
    "boltX8": "? mm  (optional)",
    "boltY8": "? mm  (optional)",
    "boltX9": "? mm  (optional)",
    "boltY9": "? mm  (optional)",
    "boltX10": "? mm  (optional)",
    "boltY10": "? mm  (optional)",
    "boltX11": "? mm  (optional)",
    "boltY11": "? mm  (optional)",
    "boltX12": "? mm  (optional)",
    "boltY12": "? mm  (optional)",
    "pattern": "circle | rectangular-grid  (optional)",
    "boltCount": "?  (optional)",
    "boltCircleDiameter": "? mm  (optional)",
    "patternAngle": "? rad  (optional)",
    "rowCount": "?  (optional)",
    "columnCount": "?  (optional)",
    "pitchX": "? mm  (optional)",
    "pitchY": "? mm  (optional)",
    "forceX": "? N  (optional)",
    "forceY": "? N  (optional)",
    "loadPointX": "? mm  (optional)",
    "loadPointY": "? mm  (optional)",
    "moment": "? N·m  (optional)",
    "shankDiameter": "? mm  (optional)",
    "shearArea": "? m²  (optional)",
    "shearPlanes": "single  (optional; default single)",
    "plateThickness": "? mm  (optional)",
    "yieldStrength": "? MPa  (optional)"
  }
}
```

</details>

<a id="jointbolt-member-stiffnessv1"></a>
### 볼트·피체결물 강성과 결합 상수 (Bolt and member stiffness and joint constant)

`joint.bolt-member-stiffness.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

그립 구간에서 일부만 나사가 깎인 볼트의 축 강성, 30° 원뿔대 모델에 의한 단일 재료 피체결물의 강성, 외부 인장하중 중 볼트가 받는 몫인 결합 상수 C를 구한다.

```math
k_b=\frac{A_d A_t E_b}{A_d l_t+A_t l_d},\quad k_m=\frac{\pi E_m d\tan30^\circ}{2\ln\dfrac{(l\tan30^\circ+d_w-d)(d_w+d)}{(l\tan30^\circ+d_w+d)(d_w-d)}},\quad C=\frac{k_b}{k_b+k_m}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `nominalDiameter` | 길이 | m | 필수 |  |
| `gripLength` | 길이 | m | 필수 |  |
| `threadedLengthInGrip` | 길이 | m | 필수 |  |
| `tensileStressArea` | 면적 | m² | 필수 |  |
| `boltModulus` | 응력 | Pa | 필수 |  |
| `memberModulus` | 응력 | Pa | 필수 |  |
| `washerFaceDiameter` | 길이 | m | 선택; 기본값 0 m |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `washerFaceDiameter` | 길이 | m |
| `shankLengthInGrip` | 길이 | m |
| `boltStiffness` | 직선 강성 | N/m |
| `memberStiffness` | 직선 강성 | N/m |
| `jointConstant` | 비율 | – |

**가정**

- 그립 l은 볼트 머리 자리면과 너트 자리면 사이에 끼인 모든 두께이며 와셔를 포함한다. 탭 구멍에 체결하는 캡 스크루는 유효 그립(t2 < d이면 h + t2/2, 아니면 h + d/2)을 쓴다.
- threadedLengthInGrip lt는 그립 안의 나사부 길이이고, 나머지 ld = l − lt는 호칭 지름의 원통부이다. 전나사 볼트는 lt = l로 넣는다.
- tensileStressArea At는 나사부 응력 단면적(joint.metric-thread-stress-area.v1)이고, boltModulus와 memberModulus는 세로 탄성계수이다.
- 피체결물은 모두 한 재료이며, 와셔 자리면에서 그립 중앙까지 반꼭지각 30°로 퍼지는 같은 원뿔대 두 개로 모델링한다. washerFaceDiameter의 기본값은 1.5·d이다.
- 재료가 다른 피체결물, 개스킷, 나사 물림부의 유연성은 모델링하지 않는다. 피체결물 폭이 압력 원뿔보다 좁으면 원뿔대 모델이 km을 크게 볼 수 있다.

**적용 조건**

- 피체결물이 한 재료인 관통 볼트 또는 캡 스크루 체결부
- 30° 압력 원뿔이 들어갈 만큼 넓은 피체결물

**한계**

- 재료가 섞인 그립과 개스킷은 원뿔대를 따로 더해야 함
- 나사부와 너트의 유연성은 포함하지 않음

**근거**

- 볼트는 나사부와 원통부를 직렬 스프링으로, 피체결물은 한 재료의 같은 30° 원뿔대 두 개(Shigley 식 8-21, dw = 1.5d이면 식 8-22)로 보고, 결합 상수는 병렬 스프링에서 구한다. 피체결물 강성과 C는 1/2-13 강 볼트에 대한 Shigley 표 8-12를 재현하며, 볼트 강성은 손계산으로 확인했다.
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 42-44쪽, 체결구 강성을 구하는 절차
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 47-49쪽, 식 8-19, 8-21, 8-22
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 60쪽, 강성 상수 C와 표 8-12
- `SRC-HU-SHIGLEY-CH8-NOTES-01`: https://eis.hu.edu.jo/acuploads/10526/CH%208.pdf, 8-10쪽, 체결구 강성, 피체결물 강성, 결합 상수
- 기준 테스트: `test_member_stiffness_matches_table_8_12`, `test_bolt_stiffness_by_hand`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "joint.bolt-member-stiffness.v1",
  "inputs": {
    "nominalDiameter": "? mm",
    "gripLength": "? mm",
    "threadedLengthInGrip": "? mm",
    "tensileStressArea": "? m²",
    "boltModulus": "? MPa",
    "memberModulus": "? MPa",
    "washerFaceDiameter": "0 m  (optional; default 0 m)"
  }
}
```

</details>

<a id="jointfastener-nominal-effective-torquev1"></a>
### 볼트 공칭 평균 예압의 유효 조임 토크 추정 (Estimated effective tightening torque for nominal mean bolt preload)

`joint.fastener-nominal-effective-torque.v1` · 선정용 · **estimate_only** (대략적인 선정용 추정)

명시된 너트 계수와 공칭 직경으로 공칭 평균 초기 예압에 대응하는 유효 토크를 추정합니다.

```math
T_{\mathrm{eff}}=K_{\mathrm{nom}}P_{\mathrm{pi,nom}}D
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `nominalInitialPreload` | 힘 | N | 필수 |  |
| `nutFactor` | 비율 | – | 필수 |  |
| `nominalDiameter` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `nominalEffectiveTorque` | 토크 | N·m |

**가정**

- 입력 예압은 공칭 평균 초기 예압이며 최소 보장 예압이 아닙니다.
- Knom은 해당 체결 조건에 대해 명시한 양의 너트 계수입니다. NASA 정의에서 1/Knom은 1/K의 평균입니다.
- 토크는 유효 토크입니다. 러닝 토크가 별도로 존재하면 설치 토크와 같다고 가정하지 않습니다.
- 토크와 예압 관계는 실제로 분포를 가지며 선형식은 근사입니다. 시험으로 너트 계수와 산포를 확인해야 합니다.
- 이 계산은 최소 예압 보장이나 체결 적합성·설계 승인을 판정하지 않습니다.

**적용 조건**

- 실제 체결부에 대해 명시적으로 지정한 너트 계수
- 공칭 평균 초기 체결력

**한계**

- 선형 경험 근사; 공칭 너트 계수의 역수는 실측 계수 역수들의 평균
- 최소 체결력을 보장하거나 러닝 토크를 포함한 체결 토크를 결정하지 않음
- 체결 적격성 평가나 설계 승인이 아님

**근거**

- 공칭 평균 초기 체결력과 실측 너트 계수로 추정한 공칭 유효 토크.
- `SRC-NASA-FASTENER-TORQUE-01`: https://standards.nasa.gov/system/files/tmp/NASA-STD-5020B%20Revalidated%201-5-2026.pdf, 부록 A.2 인쇄 p. 46 식 (24)
- 기준 테스트: `nasa-effective-torque-from-nominal-preload`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "joint.fastener-nominal-effective-torque.v1",
  "inputs": {
    "nominalInitialPreload": "? N",
    "nutFactor": "?",
    "nominalDiameter": "? mm"
  }
}
```

</details>

<a id="jointfriction-slip-minimum-fastenersv1"></a>
### 단일 접촉면 미끄럼 방지를 위한 최소 볼트 수 (Minimum bolt count to prevent slip at a single friction interface)

`joint.friction-slip-minimum-fasteners.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

단일 접촉면에서 최소 예압을 이용한 마찰 미끄럼 여유가 0 이상이 되는 볼트 수입니다.

```math
n_{\min}=\left\lceil\frac{FS\,P_{\mathrm{sL}}}{\mu P_{p,\min}}\right\rceil
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `jointLimitShearLoad` | 힘 | N | 필수 |  |
| `slipSafetyFactor` | 비율 | – | 필수 |  |
| `frictionCoefficient` | 비율 | – | 필수 |  |
| `minimumPreloadPerFastener` | 힘 | N | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `minimumFasteners` | 개수 | – |

**가정**

- 단일 마찰 접촉면이며 동일한 크기와 공칭 예압을 갖는 체결품의 최소 잔류 예압을 입력합니다. 값은 개별 체결품 하나에 대한 최소 예압입니다.
- 접합부 전체 한계 전단하중은 볼트 패턴 중심을 통과하고 외부 인장하중과 편심에 의한 모멘트는 없습니다.
- FS는 1 이상의 안전계수이며 미끄럼으로 영향을 받는 파손 모드에 맞게 사용자가 선정합니다. 하중에는 아직 적용되지 않았습니다.
- 마찰계수는 접촉 재질·윤활·표면·오염과 접합 조건에 따라 근거를 갖고 선정합니다. 다중 접촉면의 수를 볼트 수와 혼동하지 않습니다.
- 미끄럼에 대한 이 단순 기준만 계산합니다. 접합부 분리, 판재 및 볼트 파손, 피로, 예압 감소 등 다른 한계와 설계 승인은 별도입니다.
- 볼트 수는 정규 단위로 변환한 입력의 비를 올림합니다. 비가 정수와 상대오차 1e-9 이내이면 부동소수 반올림 오차로 보고 그 정수를 사용합니다.

**적용 조건**

- 단일 마찰 접촉면, 동일한 체결구, 중심 전단, 외부 인장 없음
- 사용자가 선택한 마찰계수와 최소 잔류 체결력; 미끄럼 안전율 >= 1

**한계**

- 피로, 접합면 분리, 지압, 체결구 파단은 평가하지 않음
- 정수와 상대오차 1e-9 이내인 비는 그 정수로 보아 올림하므로, 십진 입력의 부동소수 오차로 체결품이 하나 더 늘지 않음

**근거**

- 같은 체결력으로 조인 볼트에 대해 NASA 단일 접촉면 미끄럼 여유를 만족하는 최소 개수.
- `SRC-NASA-FASTENERS-5020A-01`: https://www.nasa.gov/wp-content/uploads/2018/01/nasa-std-5020a_w-chg_1_nasa_fastener_standards.pdf, 부록 A.10 식 85
- 기준 테스트: `nasa-single-interface-slip-count`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "joint.friction-slip-minimum-fasteners.v1",
  "inputs": {
    "jointLimitShearLoad": "? N",
    "slipSafetyFactor": "?",
    "frictionCoefficient": "?",
    "minimumPreloadPerFastener": "? N"
  }
}
```

</details>

<a id="jointmetric-thread-stress-areav1"></a>
### 미터나사의 인장 응력 단면적 (Tensile stress area of an ISO metric thread)

`joint.metric-thread-stress-area.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

ISO 미터 수나사의 호칭 지름과 피치로 인장 응력 단면적을 구한다. 기본 유효지름과 골지름, 나사부를 지나는 전단용 골지름 단면적, 축하중에 의한 인장응력도 함께 낸다.

```math
A_s=\frac{\pi}{4}\left(\frac{d_2+d_3}{2}\right)^2=\frac{\pi}{4}\left(d-0.9382\,p\right)^2,\quad d_2=d-0.6495\,p,\quad d_3=d-1.2269\,p,\quad \sigma=\frac{F}{A_s}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `nominalDiameter` | 길이 | m | 필수 |  |
| `pitch` | 길이 | m | 필수 |  |
| `axialLoad` | 힘 | N | 선택; 기본값 0 N |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `pitchDiameter` | 길이 | m |
| `minorDiameter` | 길이 | m |
| `stressDiameter` | 길이 | m |
| `tensileStressArea` | 면적 | m² |
| `minorDiameterArea` | 면적 | m² |
| `tensileStress` | 응력 | Pa |

**가정**

- ISO 미터 60° 나사(M 계열, 보통·가는 나사)에 적용한다. 응력 단면적은 기본 유효지름과 수나사 골지름의 평균을 지름으로 하는 봉의 단면적이다.
- 기본 치수만 쓰며 공차 등급과 MJ 나사의 큰 골 반지름은 반영하지 않으므로 결과는 표에 실린 공칭 단면적이다.
- 전단면이 나사부를 지나면 minorDiameterArea를, 원통부를 지나면 원통부 단면적을 쓴다.
- axialLoad(기본값 0)는 볼트의 인장력이다. tensileStressArea를 joint.bolt-axial-tensile-allowable-load.v1, joint.bolt-member-stiffness.v1, joint.preloaded-tension-joint.v1에 넘겨 쓴다.

**적용 조건**

- ISO 미터 M 계열 수나사, 보통 나사와 가는 나사

**한계**

- 공차 등급 없이 기본 치수만 사용
- 골 반지름이 큰 MJ 나사는 단면적이 약간 다름

**근거**

- 응력 단면적을 기본 유효지름(60° 기본 산형에서 d − 3√3/8·p)과 수나사 골지름(d1 − H/6 = d − 17√3/24·p)의 평균을 지름으로 하는 봉의 단면적으로 구하며, 이는 π/4·(d − 0.9382p)²와 같다. Shigley 표 8-1의 인장 응력 단면적과 골지름 단면적을 재현한다.
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 7쪽, 그림 8-2 미터나사 기본 산형
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 8쪽, 표 8-1
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 10쪽, 인장 응력 단면적의 정의
- `SRC-ENGTOOLBOX-BOLT-STRESS-AREA-01`: https://engineeringtoolbox.com/bolt-threads-stress-d_856.html, ISO 898 Bolts Tensile Stress Area 절, 식 (2)
- 기준 테스트: `test_metric_stress_area_matches_table_8_1`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "joint.metric-thread-stress-area.v1",
  "inputs": {
    "nominalDiameter": "? mm",
    "pitch": "? mm",
    "axialLoad": "0 N  (optional; default 0 N)"
  }
}
```

</details>

<a id="jointpreloaded-tension-jointv1"></a>
### 예압된 인장 볼트 체결부의 하중과 안전율 (Preloaded bolted tension joint: bolt load, separation and load factors)

`joint.preloaded-tension-joint.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

예압된 볼트 체결부에 외부 인장하중이 걸릴 때의 볼트 축력, 남은 체결력, 볼트 응력을 구하고, 보증응력 기준 안전율, 보증응력에 대한 하중계수, 체결부 분리에 대한 하중계수, 권장 예압을 낸다.

```math
F_b=C P+F_i,\quad F_{\mathrm{clamp}}=F_i-(1-C)P,\quad n_p=\frac{S_p A_t}{C P+F_i},\quad n_L=\frac{S_p A_t-F_i}{C P},\quad n_0=\frac{F_i}{P(1-C)},\quad F_i=\{0.75,\,0.90\}\,S_p A_t
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `preload` | 힘 | N | 선택 |  |
| `preloadFraction` | 비율 | – | 선택 |  |
| `externalLoad` | 힘 | N | 선택 |  |
| `jointConstant` | 비율 | – | 선택 |  |
| `tensileStressArea` | 면적 | m² | 선택 |  |
| `proofStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `boltLoad` | 힘 | N |
| `memberClampForce` | 힘 | N |
| `boltStress` | 응력 | Pa |
| `proofLoad` | 힘 | N |
| `yieldSafetyFactor` | 비율 | – |
| `loadFactor` | 비율 | – |
| `separationFactor` | 비율 | – |
| `recommendedPreloadReused` | 힘 | N |
| `recommendedPreloadPermanent` | 힘 | N |
| `jointState` | 텍스트 | – |
| `preloadForce` | 힘 | N |

**가정**

- 볼트 1개당 정하중이다. externalLoad P는 분리력 중 볼트 1개가 받는 몫이고, preload Fi는 조임 후 그 볼트의 예압이다.
- jointConstant C는 joint.bolt-member-stiffness.v1에서 구한다(강 피체결물이면 보통 0.15~0.3). 선형 분배는 피체결물이 눌린 상태일 때만 성립하며, Fi − (1 − C)·P가 0에 이르면 체결부가 분리되어 볼트가 P를 모두 받는다.
- proofStrength Sp는 볼트의 최소 보증응력이다(예: 강도 구분 8.8은 M16 이하 580 MPa, M16 초과 600 MPa, 10.9는 830 MPa이며 lookup_standard('8.8')로 확인). tensileStressArea는 joint.metric-thread-stress-area.v1에서 구한다.
- 권장 예압은 재사용하는 체결이면 0.75·Fp, 영구 체결이면 0.90·Fp이며 Fp = Sp·At이다. 정한 예압을 내는 조임 토크는 joint.fastener-nominal-effective-torque.v1로 구한다.
- 변동 하중에 의한 피로, 토크 조임의 예압 산포, 초기 마모(안착)와 열에 의한 예압 손실은 포함하지 않는다. 체결부의 하중계수는 loadFactor와 separationFactor 중 작은 값으로 본다.
- 필수 입력은 tensileStressArea와 proofStrength뿐이며, 이 둘만 주면 보증하중과 권장 예압을 구한다. 볼트 하중·응력·안전율이 필요하면 예압 preload Fi 또는 preloadFraction(Sp·At에 대한 Fi의 비율, 예: 재사용 0.75, 영구 0.90)을 입력한다. externalLoad(생략하면 0)를 주면 jointConstant도 필요하다. 외력이 없으면 loadFactor와 separationFactor는 무한대다.
- 예압을 뉴턴 값으로 주면 tensileStressArea와 proofStrength는 선택 입력입니다. boltLoad, memberClampForce, separationFactor, jointState는 둘 다 필요 없습니다. boltStress에는 tensileStressArea가, proofLoad, yieldSafetyFactor, loadFactor와 권장 예압에는 둘 다 필요하며, 없으면 해당 결과는 빠집니다.

**적용 조건**

- 정하중을 받는 인장 체결부, 볼트 1개당 하중

**한계**

- 변동 하중에 의한 피로는 검토하지 않음
- 예압 산포, 안착에 의한 손실과 열 영향은 포함하지 않음

**근거**

- 볼트와 피체결물을 병렬 스프링으로 보고 외부 하중을 예압 위에 C : (1 − C)로 나누며, Shigley 식 8-24~8-32의 보증응력 기준 항복 안전율, 하중계수, 분리 계수를 구한다. 손계산으로 확인했다.
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 61쪽, 식 8-24, 8-25
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 68쪽, 식 8-28~8-30
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 69쪽, 식 8-31, 8-32
- `SRC-HU-SHIGLEY-CH8-NOTES-01`: https://eis.hu.edu.jo/acuploads/10526/CH%208.pdf, 10-12쪽, 외부 하중, 하중계수와 권장 예압
- 기준 테스트: `test_bolt_joint_loads_without_area_and_strength`, `test_bolt_joint_with_area_and_strength`, `test_preloaded_tension_joint_by_hand`, `test_tension_joint_separation`, `test_tension_joint_proof_load_alone`, `test_tension_joint_preload_fraction`, `test_tension_joint_without_external_load_is_infinite`, `test_tension_joint_optional_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "joint.preloaded-tension-joint.v1",
  "inputs": {
    "preload": "? N  (optional)",
    "preloadFraction": "?  (optional)",
    "externalLoad": "? N  (optional)",
    "jointConstant": "?  (optional)",
    "tensileStressArea": "? m²  (optional)",
    "proofStrength": "? MPa  (optional)"
  }
}
```

</details>

<a id="jointsingle-shear-minimum-fastenersv1"></a>
### 균등분담 단일 전단면의 최소 볼트 수 (Minimum bolt count in single shear with equal load sharing)

`joint.single-shear-minimum-fasteners.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

전단 한계하중을 동일 볼트가 균등하게 부담한다고 가정해 필요한 볼트 수를 계산합니다.

```math
n_{\min}=\left\lceil\frac{SF\,V}{F_{\mathrm{su}} A_s}\right\rceil
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `jointLimitShearLoad` | 힘 | N | 필수 |  |
| `ultimateAndFittingFactor` | 비율 | – | 필수 |  |
| `ultimateShearStrength` | 응력 | Pa | 필수 |  |
| `fastenerShearArea` | 면적 | m² | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `minimumFasteners` | 개수 | – |

**가정**

- 각 볼트는 하나의 전단면을 가지며 접합부 전체 하중을 동일한 볼트가 균등하게 분담해야 합니다. 편심, 유격, 접합부 강성이나 재분배로 이 가정이 깨질 수 있습니다.
- V는 계수를 곱하기 전의 접합부 전체 한계 전단하중이며 SF는 적용되는 극한 안전계수와 체결계수(fitting factor)의 곱으로 1 이상입니다.
- F_su는 적용할 설계 안전계수로 아직 나누지 않은 체결품 재료의 허용 극한 전단강도입니다. 이미 설계 안전계수가 반영된 값을 넣으면 SF를 중복 적용하지 않아야 합니다.
- A_s는 각 볼트의 전단면 실제 면적입니다. 나사가 전단면에 있으면 최소 나사부 직경의 면적을 쓰고, 매끈한 몸체가 있으면 해당 몸체 단면을 사용합니다.
- 단일 전단 파손 기준에 한정되며 지압, 판재 파단, 인장과의 상호작용, 굽힘, 피로 및 전체 접합 설계 승인을 평가하지 않습니다.
- 볼트 수는 정규 단위로 변환한 입력의 비를 올림합니다. 비가 정수와 상대오차 1e-9 이내이면 부동소수 반올림 오차로 보고 그 정수를 사용합니다.

**적용 조건**

- 체결구 간 하중이 균등하게 분담되고 체결구마다 전단면이 1개인 경우
- 계수를 곱하지 않은 하중, 해당 실제 전단 면적, 사용자가 정한 1 이상의 종합 계수

**한계**

- 편심, 지압, 피로, 굽힘, 인장 복합 작용은 평가하지 않음
- 정수와 상대오차 1e-9 이내인 비는 그 정수로 보아 올림하므로, 십진 입력의 부동소수 오차로 체결품이 하나 더 늘지 않음

**근거**

- 단일 전단 극한강도와 안전계수·피팅 계수로 구한, 하중을 균등하게 받는 최소 체결구 개수.
- `SRC-NASA-FASTENERS-5020A-01`: https://www.nasa.gov/wp-content/uploads/2018/01/nasa-std-5020a_w-chg_1_nasa_fastener_standards.pdf, §4.4.1 식 12–14
- 기준 테스트: `nasa-single-shear-fastener-count`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "joint.single-shear-minimum-fasteners.v1",
  "inputs": {
    "jointLimitShearLoad": "? N",
    "ultimateAndFittingFactor": "?",
    "ultimateShearStrength": "? MPa",
    "fastenerShearArea": "? m²"
  }
}
```

</details>

<a id="jointtightening-torque-frictionv1"></a>
### 마찰계수로 구하는 볼트 조임 토크와 예압 (VDI 2230, M_A = F_M·(0.16P + 0.58d₂μG + D_Km/2·μK)) (Bolt tightening torque and preload from the thread and bearing friction coefficients (VDI 2230))

`joint.tightening-torque-friction.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

예압을 내는 미터 볼트·나사의 조임 토크 M_A = F_M·(0.16·P + 0.58·d2·μG + D_Km/2·μK)를 볼트를 늘이는 몫, 나사부 마찰, 머리·너트 좌면 마찰로 나누어 구하고, 등가 너트계수 K = M_A/(F_M·d)도 함께 냅니다. 토크를 주면 그 토크가 내는 예압을 구합니다. 따로 주지 않으면 피치와 유효지름은 ISO 보통나사에서, 평균 좌면 지름 D_Km = (d_w + D_Ki)/2는 ISO 4017 또는 ISO 4762 머리와 ISO 273 볼트 구멍에서 가져옵니다.

```math
M_A=F_M\left(0.16\,P+0.58\,d_2\,\mu_G+\frac{D_{Km}}{2}\,\mu_K\right),\quad D_{Km}=\frac{d_w+D_{Ki}}{2},\quad K=\frac{M_A}{F_M\,d}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `preload` | 힘 | N | 선택 |  |
| `tighteningTorque` | 토크 | N·m | 선택 |  |
| `nominalDiameter` | 길이 | m | 필수 |  |
| `pitch` | 길이 | m | 선택 |  |
| `pitchDiameter` | 길이 | m | 선택 |  |
| `threadFriction` | 비율 | – | 필수 |  |
| `bearingFriction` | 비율 | – | 선택; 기본값은 `threadFriction`과 같음 |  |
| `effectiveBearingDiameter` | 길이 | m | 선택 |  |
| `bearingOuterDiameter` | 길이 | m | 선택 |  |
| `holeDiameter` | 길이 | m | 선택 |  |
| `headType` | 텍스트 | – | 선택; 기본값 hex-head | `socket-head`, `hex-head` |
| `holeSeries` | 텍스트 | – | 선택; 기본값 medium | `fine`, `medium`, `coarse` |
| `threadTerms` | 텍스트 | – | 선택; 기본값 vdi-rounded | `vdi-rounded`, `exact` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `tighteningTorque` | 토크 | N·m |
| `preload` | 힘 | N |
| `pitchTorque` | 토크 | N·m |
| `threadFrictionTorque` | 토크 | N·m |
| `threadTorque` | 토크 | N·m |
| `bearingFrictionTorque` | 토크 | N·m |
| `nutFactor` | 비율 | – |
| `pitch` | 길이 | m |
| `pitchDiameter` | 길이 | m |
| `effectiveBearingDiameter` | 길이 | m |
| `bearingOuterDiameter` | 길이 | m |
| `holeDiameter` | 길이 | m |

**가정**

- 조임 토크를 구하려면 preload를, 그 토크가 내는 예압을 구하려면 tighteningTorque를 주세요. 나머지 하나가 결과로 나옵니다.
- ISO 미터 60° 나사입니다. pitch를 주지 않으면 nominalDiameter의 ISO 261/262 보통 피치를, pitchDiameter를 주지 않으면 기준 유효지름 d2 = d − 0.649519·P를 씁니다.
- bearingFriction μK는 따로 주지 않으면 threadFriction μG와 같게 봅니다. 마찰계수를 하나만 알 때 흔히 쓰는 가정입니다. 마찰계수는 표면 상태, 도금, 윤활에 따라 달라지므로 실제 부품의 시험값이나 표 값을 쓰는 것이 좋습니다.
- D_Km = (d_w + D_Ki)/2는 돌리는 쪽 머리나 너트의 평균 마찰 지름입니다. effectiveBearingDiameter나 두 지름을 주지 않으면, d_w는 headType(기본 hex-head)에 따라 육각 볼트(ISO 4017, M24까지 부품 등급 A, 그 위는 B) 또는 육각 구멍붙이 볼트(ISO 4762)의 최소 좌면 지름을, D_Ki는 holeSeries(기본 medium)의 ISO 273 볼트 구멍 지름을 씁니다. 너트, 와셔, 모따기된 구멍이면 실제 좌면의 지름을 주세요.
- threadTerms의 vdi-rounded(기본)는 VDI 2230의 반올림 계수 0.16·P와 0.58·d2·μG를, exact는 그 원래 값인 P/(2π)와 d2·μG/(2·cos 30°)를 씁니다.
- 평균적인 관계입니다. 같은 토크에서도 마찰 편차만큼 예압이 흩어지는데(체결계수 αA) 이는 반영하지 않으며, 예압과 나사 토크에 의한 볼트 응력도 확인하지 않습니다.

**적용 조건**

- 토크로 조이는 미터 60° 나사, 예압이 탄성 범위 안일 때
- 표면과 윤활 상태에 맞는 나사부·좌면 마찰계수를 알거나 가정할 수 있을 때

**한계**

- 마찰계수의 편차와 그에 따른 같은 토크에서의 예압 편차는 반영하지 않습니다(체결계수 αA 없음)
- 예압과 비틀림을 함께 받는 볼트 응력, 체결부 강성, 좌면 압력은 확인하지 않습니다
- 풀림 방지 요소의 프리베일링 토크는 포함하지 않습니다

**근거**

- 조임 토크를 나사부 토크와 머리·너트 좌면 마찰 토크의 합 M_A = F_M·(0.16·P + 0.58·d2·μG + D_Km/2·μK), D_Km = (d_w + D_Ki)/2로 구합니다. 첫째 출처가 반올림하지 않은 식 F_M·(d2/2·(P/(π·d2) + 1.155·μG) + D_Km/2·μK)과 함께 이 식을 제시하며, 토크에서 구하는 예압은 같은 식을 F_M에 대해 푼 것입니다. 반올림하지 않은 계수(P/2π와 d2/(2·cos 30°))로 둘째 출처의 M12 x 1.75 예제를 재현합니다. 예압 43111 N에서 볼트를 늘이는 토크 12.007 N·m, 나사부 마찰 32.447 N·m, 좌면 마찰 38.283 N·m, 합계 82.737 N·m이며, 거꾸로도 확인합니다. 반올림 계수 0.16과 0.58을 쓴 공개 예제는 열어 보지 못해 그 식은 손계산으로 확인했습니다. 좌면 지름 d_w는 ISO 4762:2004 표 1의 최솟값(M3~M12; M14~M36은 fasteners.eu 표의 값이며, 이 표는 M3~M12에서 ISO 미리보기와 일치합니다)과 ISO 4017:2022 표 1~3의 최솟값이고, 볼트 구멍은 IS 1821:1987에 실린 ISO 273 값입니다.
- `SRC-HSANHALT-VDI2230-01`: https://www.hs-anhalt.de/fileadmin/Dateien/FB6/personen/voigt_st/Lehrunterlagen/01_ME/04_Schraubenverbindungen_VDI_2230.pdf, 4.1절 'Anziehdrehmoment(조임 토크)', 슬라이드 64~65 (M_G, M_R, D_Km, M_A)
- `SRC-BOLTSCIENCE-TORQUE-01`: https://www.boltscience.com/pages/torque2.htm, 'TORQUE Example Calculation: Metric', M12 x 1.75 강도 등급 8.8 입력·출력 데이터
- `SRC-ISO4762-PREVIEW-01`: https://cdn.standards.iteh.ai/samples/34460/06335046afaf46fb8e84d91a3eda001d/ISO-4762-2004.pdf, 표 1 'Dimensions', dw min 행 (M1,6~M12)
- `SRC-FASTENERSEU-ISO4762-01`: https://www.fasteners.eu/standards/ISO/4762/, 'Table according to ISO 4762' 표, dw min 행 (M1,6~M64)
- `SRC-ISO4017-PREVIEW-01`: https://cdn.standards.iteh.ai/samples/72585/1179998ddd594550a909d6e13c416f3e/ISO-4017-2022.pdf, 표 1·2 (부품 등급 A, M1,6~M24)와 표 3 (부품 등급 B, M16~M36), dw min 행
- `SRC-IS1821-ISO273-01`: https://law.resource.org/pub/in/bis/S01/is.1821.1987.pdf, 2절 'Dimensions', 볼트 구멍 dh 표, 정밀·중간·거친 계열 (ISO 273-1979와 동일)
- 기준 테스트: `test_tightening_torque_boltscience_m12_example`, `test_preload_from_torque_boltscience_m12_example`, `test_tightening_torque_rounded_vdi_coefficients`, `test_tightening_torque_bearing_diameter_from_tables`, `test_tightening_torque_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "joint.tightening-torque-friction.v1",
  "inputs": {
    "preload": "? N  (optional)",
    "tighteningTorque": "? N·m  (optional)",
    "nominalDiameter": "? mm",
    "pitch": "? mm  (optional)",
    "pitchDiameter": "? mm  (optional)",
    "threadFriction": "?",
    "bearingFriction": "?  (optional; defaults to threadFriction)",
    "effectiveBearingDiameter": "? mm  (optional)",
    "bearingOuterDiameter": "? mm  (optional)",
    "holeDiameter": "? mm  (optional)",
    "headType": "hex-head  (optional; default hex-head)",
    "holeSeries": "medium  (optional; default medium)",
    "threadTerms": "vdi-rounded  (optional; default vdi-rounded)"
  }
}
```

</details>
