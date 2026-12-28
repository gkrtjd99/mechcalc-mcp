# 볼트 체결

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../joint.md)

- [볼트의 단순 축 인장 허용하중](#jointbolt-axial-tensile-allowable-loadv1)
- [볼트 공칭 평균 예압의 유효 조임 토크 추정](#jointfastener-nominal-effective-torquev1)
- [단일 접촉면 미끄럼 방지를 위한 최소 볼트 수](#jointfriction-slip-minimum-fastenersv1)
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
