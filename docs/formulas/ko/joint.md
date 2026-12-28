# 볼트 체결

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../joint.md)

- [볼트의 단순 축 인장 허용하중](#jointbolt-axial-tensile-allowable-loadv1)
- [볼트 그룹의 직접 전단 (볼트당 하중·전단응력·안전율)](#jointbolt-group-direct-shearv1)
- [볼트·피체결물 강성과 결합 상수](#jointbolt-member-stiffnessv1)
- [볼트 공칭 평균 예압의 유효 조임 토크 추정](#jointfastener-nominal-effective-torquev1)
- [단일 접촉면 미끄럼 방지를 위한 최소 볼트 수](#jointfriction-slip-minimum-fastenersv1)
- [미터나사의 인장 응력 단면적](#jointmetric-thread-stress-areav1)
- [예압된 인장 볼트 체결부의 하중과 안전율](#jointpreloaded-tension-jointv1)
- [균등분담 단일 전단면의 최소 볼트 수](#jointsingle-shear-minimum-fastenersv1)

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
| `tensileStressArea` | 면적 | m² | 필수 |  |
| `proofStrength` | 응력 | Pa | 필수 |  |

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
- 기준 테스트: `test_preloaded_tension_joint_by_hand`, `test_tension_joint_separation`, `test_tension_joint_proof_load_alone`, `test_tension_joint_preload_fraction`, `test_tension_joint_without_external_load_is_infinite`, `test_tension_joint_optional_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "joint.preloaded-tension-joint.v1",
  "inputs": {
    "preload": "? N  (optional)",
    "preloadFraction": "?  (optional)",
    "externalLoad": "? N  (optional)",
    "jointConstant": "?  (optional)",
    "tensileStressArea": "? m²",
    "proofStrength": "? MPa"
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
