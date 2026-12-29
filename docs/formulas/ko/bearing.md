# 구름 베어링

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../bearing.md)

- [회전 베어링 기본 정격 수명](#bearingbasic-rating-lifev2)
- [베어링 등가 동하중](#bearingequivalent-dynamic-loadv1)
- [ISO 281 신뢰도 계수](#bearingreliability-factorv1)
- [요구 수명 기준 필요 동정격 하중](#bearingrequired-dynamic-load-ratingv1)
- [베어링 정적 안전율](#bearingstatic-safetyv1)

<a id="bearingbasic-rating-lifev2"></a>
### 회전 베어링 기본 정격 수명 (Rolling bearing basic rating life)

`bearing.basic-rating-life.v2` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
L_{10}=\left(\frac{C}{f_wP}\right)^p10^6,\quad L_{10h}=\frac{L_{10}}{60n}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `dynamicLoadRating` | 힘 | N | 필수 |  |
| `equivalentLoad` | 힘 | N | 필수 |  |
| `lifeExponent` | 수 | – | 필수 | `3`, `3.3333333333333335` |
| `angularSpeed` | 각속도 | rad/s | 선택 |  |
| `requiredLife` | 시간 | s | 선택 |  |
| `loadFactor` | 비율 | – | 선택; 기본값 1 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `lifeRevolutions` | 개수 | – |
| `lifeHours` | 시간 | s |
| `appliedLoad` | 힘 | N |
| `validation` | 판정 목록 | – |

**가정**

- ISO 281 기본 정격 수명은 loadFactor=1일 때 L10=(C/P)^p×10⁶ 이며, 90% 신뢰도의 기본 수명입니다.
- 선택적 loadFactor는 ISO 281 식에 정의된 계수가 아닙니다. 1 이외의 값은 별도 근거가 있는 응용 하중 보정으로만 사용하고, 결과를 순수 ISO 281 L10으로 표시하지 마세요.
- lifeExponent는 볼 베어링 p=3 또는 롤러 베어링 p=10/3만 허용합니다.
- 등가하중 P는 선택한 베어링의 제품 자료에 따라 계산된 값이어야 하며 radial/axial 하중 조합이나 제품 계수는 이 식이 추론하지 않습니다.
- 회전 속도는 일정하고 부하 크기와 방향은 수명 계산 구간에서 일정하다고 가정합니다. 가변 부하 스펙트럼, 수정수명, 윤활·오염·정렬 보정은 포함하지 않습니다.
- angularSpeed와 requiredLife는 선택 입력입니다. angularSpeed가 없으면 회전수 수명만 나오고, requiredLife가 없으면 요구 수명 판정을 하지 않습니다.
- 요구 수명 검증에서 1.0 이상은 요구 수명 충족, 1.0 미만은 미달, 1.0 이상 1.1 미만은 경고, 1.1 이상은 통과로 표시합니다. 1.1 여유 기준은 패키지 정책이며 ISO 281 요구사항이 아닙니다.

**적용 조건**

- 등가 동하중과 카탈로그 동정격하중이 동일한 제품별 정격 기준을 사용하는 경우
- 모델링 구간 동안 회전속도가 일정하고 하중의 크기·방향이 일정한 경우
- ISO 281 L10은 선택 입력 loadFactor가 1일 때만 해당됨. 1이 아닌 값은 별도의 적용 보정이며, 이 ISO 281 식이 정의하는 계수가 아님

**한계**

- 기본 정격수명은 보정 정격수명이 아니며, 실제 사용 수명을 보장하지 않음
- 선택 입력 loadFactor는 호환성을 위해 남겨 두었으나, 1이 아닌 값을 쓰려면 독립적인 적용 근거가 필요함
- 제품별 등가 하중, 하중 스펙트럼, 윤활·오염 보정, 회전속도 한계, 카탈로그 적합성은 도출하지 않음
- 검증 통과 여유 1.1은 패키지 정책이며, ISO 281의 보편적 기준값이 아님

**근거**

- SKF가 게재한 ISO 281 기본 정격수명 L10=(C/P)^p와 일정 회전속도 환산 L10h=10^6·L10/(60n)을 구현함. 볼 베어링은 p=3, 롤러 베어링은 p=10/3.
- `SRC-SKF-ISO281-01`: SKF, Principles of bearing selection and application, pp. 34–35: 기본 정격수명 식, 신뢰도 90% 정의, C/P 하중 기준, p=3(볼) 또는 10/3(롤러). https://cdn.skfmediahub.skf.com/api/public/0901d19680495562/pdf_preview_medium/0901d19680495562_pdf_preview_medium.pdf
- 기준 테스트: `bearing-basic-life`, `bearing-basic-life-10-percent-policy`, `bearing-required-rating-round-trip`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "bearing.basic-rating-life.v2",
  "inputs": {
    "dynamicLoadRating": "? N",
    "equivalentLoad": "? N",
    "lifeExponent": "3 | 3.3333333333333335",
    "angularSpeed": "? rpm  (optional)",
    "requiredLife": "? s  (optional)",
    "loadFactor": "1  (optional; default 1)"
  }
}
```

</details>

<a id="bearingequivalent-dynamic-loadv1"></a>
### 베어링 등가 동하중 (Bearing equivalent dynamic load)

`bearing.equivalent-dynamic-load.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

구름 베어링의 등가 동하중 P = X·Fr + Y·Fa. X와 Y는 제조사 표에서 읽어 입력하거나, 단열 깊은 홈 볼 베어링이면 기본 정정격하중 C0로 표준 표에서 e, X, Y를 보간해 쓴다.

```math
P = XF_r + YF_a,\quad \frac{F_a}{F_r}\le e:\ X=1,\ Y=0,\quad \frac{F_a}{F_r}>e:\ X=0.56,\ Y=Y\!\left(\frac{F_a}{C_0}\right)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `radialLoad` | 힘 | N | 필수 |  |
| `axialLoad` | 힘 | N | 필수 |  |
| `radialFactor` | 수 | – | 선택 |  |
| `axialFactor` | 수 | – | 선택 |  |
| `staticLoadRating` | 힘 | N | 선택 |  |
| `staticFactorF0` | 수 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `equivalentLoad` | 힘 | N |
| `relativeAxialLoad` | 비율 | – |
| `eFactor` | 비율 | – |
| `radialFactorX` | 비율 | – |
| `axialFactorY` | 비율 | – |

**가정**

- X, Y 계수는 베어링 형식과 하중비에 맞는 표에서 입력합니다.
- 단열 깊은 홈 볼 베어링이면 radialFactor와 axialFactor를 빼고 staticLoadRating C0를 입력해도 된다. 그러면 Fa/C0 표(0.014~0.56, 0.014 미만은 첫 행 사용)에서 e와 Y를 선형 보간하고, Fa/Fr ≤ e이면 X = 1, Y = 0, 그 밖에는 X = 0.56으로 둔다.
- 카탈로그에 베어링 계수 f0가 있으면 staticFactorF0로 입력해 f0·Fa/C0r 기준 ISO 281 표(0.172~6.89)를 대신 쓴다. 두 표 모두 보통 내부 틈새 기준이며, 상대 축하중이 마지막 행보다 크면 계산하지 않는다.

**적용 조건**

- 해당 표에서 X와 Y를 읽은 레이디얼 하중
- 표 사용 옵션: 단열 깊은 홈 볼 베어링

**한계**

- 보통 틈새가 아닌 틈새 등급에서는 e, X, Y가 달라진다
- Fa/C0가 표의 마지막 행보다 크면 계산하지 않는다

**근거**

- 입력한 X, Y로 P = X·Fr + Y·Fa를 구하거나, 단열 깊은 홈 볼 베어링이면 Fa/C0 표(f0를 주면 ISO 281의 f0·Fa/C0 표)에서 e와 Y를 선형 보간하고 Fa/Fr ≤ e이면 X = 1, Y = 0, 그보다 크면 X = 0.56으로 둔다. NTN의 6208 계산 예(e = 0.30, P ≈ 4.38 kN)를 재현한다.
- `SRC-DODGE-MOUNTED-METRIC-01`: https://tanriverdirulman.com/pdf/DODGE-YATAKLI-RULMAN-KATALOGU.pdf, PDF 9쪽, 표 1 'Radial/Thrust factors', Fa/C0 0.014~0.560
- `SRC-NTN-CAT2203-01`: https://ntnamericas.com/wp-content/uploads/2020/12/2203E_Web.pdf, B-27쪽, 깊은 홈 볼 베어링 f0·Fa/C0r 표, 0.172~6.89
- `SRC-NTN-CAT2203-01`: https://ntnamericas.com/wp-content/uploads/2020/12/2203E_Web.pdf, A-41쪽, Fa = 1.8 kN인 6208 계산 예, 비례 보간, e = 0.30, Pr = 4.38 kN
- `SRC-KOYO-BS004-01`: https://koyo.jtekt.co.jp/en/support/catalog-download/uploads/catbs004en_b.pdf, B7쪽, f0·Fa/C0r 표와 베어링 치수표의 f0
- 기준 테스트: `test_bearing_xy_from_fa_c0_table`, `test_bearing_xy_ntn_example_with_f0`, `test_bearing_xy_small_axial_load`, `test_bearing_xy_table_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "bearing.equivalent-dynamic-load.v1",
  "inputs": {
    "radialLoad": "? N",
    "axialLoad": "? N",
    "radialFactor": "?  (optional)",
    "axialFactor": "?  (optional)",
    "staticLoadRating": "? N  (optional)",
    "staticFactorF0": "?  (optional)"
  }
}
```

</details>

<a id="bearingreliability-factorv1"></a>
### ISO 281 신뢰도 계수 (ISO 281 reliability factor)

`bearing.reliability-factor.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
a_1=f(R)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `reliabilityPercent` | 수 | – | 필수 | `90`, `95`, `96`, `97`, `98`, `99`, `99.2`, `99.4`, `99.6`, `99.8`, `99.9`, `99.92`, `99.94`, `99.95` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `reliabilityFactor` | 비율 | – |
| `reliabilityTable` | 객체 | – |

**가정**

- 표에 없는 신뢰도는 보간하지 않습니다.

**적용 조건**

- 요구 신뢰도가 게재된 표 항목 중 하나인 경우

**한계**

- 승인된 출처 없이 표 항목 사이를 보간하지 않음

**근거**

- NSK 계산 도움말에 게재된 ISO 281 신뢰도 계수 이산 표를 사용함. 지원하지 않는 신뢰도 값은 보간하지 않고 거부함.
- `SRC-BEARING-04`: 신뢰도 90%~99.95%에 대한 신뢰도 계수 a1 표
- 기준 테스트: `nsk-reliability-factor-table`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "bearing.reliability-factor.v1",
  "inputs": {
    "reliabilityPercent": "90 | 95 | 96 | 97 | 98 | 99 | 99.2 | 99.4 | 99.6 | 99.8 | 99.9 | 99.92 | 99.94 | 99.95"
  }
}
```

</details>

<a id="bearingrequired-dynamic-load-ratingv1"></a>
### 요구 수명 기준 필요 동정격 하중 (Required basic dynamic load rating for target life)

`bearing.required-dynamic-load-rating.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
C_{\mathrm{req}}=P\left(\frac{N_{\mathrm{req}}}{10^6a_1a_{\mathrm{ISO}}}\right)^{1/p}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `equivalentLoad` | 힘 | N | 필수 |  |
| `lifeExponent` | 수 | – | 필수 | `3`, `3.3333333333333335` |
| `angularSpeed` | 각속도 | rad/s | 필수 |  |
| `requiredLife` | 시간 | s | 필수 |  |
| `reliabilityFactor` | 비율 | – | 선택; 기본값 1 |  |
| `isoLifeModificationFactor` | 비율 | – | 선택; 기본값 1 |  |
| `candidateDynamicLoadRating` | 힘 | N | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `requiredDynamicLoadRating` | 힘 | N |
| `requiredRevolutions` | 개수 | – |
| `candidateLifeRevolutions` | 개수 | – |
| `candidateLifeHours` | 시간 | s |
| `candidateRatingRatio` | 비율 | – |
| `candidateVerdict` | 텍스트 | – |

**가정**

- 출력은 ISO 281 기본 정격 수명 식의 C 수학적 하한입니다. ISO 281 역산에서 lifeExponent는 볼 3 또는 롤러 10/3을 사용합니다.
- 출력은 카탈로그 제품 선택이나 사용 적합성 승인이 아닙니다. C₀, 한계 회전수, 최소 하중과 적용 환경은 후보별로 별도 확인합니다.
- reliabilityFactor a1은 기본값 1(신뢰도 90 %), isoLifeModificationFactor aISO는 기본값 1(윤활·오염 평가 없음)이며, 이때는 기본 정격 수명 L10에 필요한 C가 나옵니다.
- 생각해 둔 베어링이 충분한지 보려면 candidateDynamicLoadRating을 넣어 주세요. 같은 하중·계수·지수로 구한 그 베어링의 수명 L = a1·aISO·(C/P)^p·10⁶(회전수와 시간), 비 C_candidate/C_required, 그리고 그 비가 1 이상이면 'sufficient', 아니면 'insufficient'인 candidateVerdict를 필요 C와 함께 보여 줍니다.

**적용 조건**

- 수명 계수와 등가 동하중이 정방향 계산과 동일한 기준으로 정의된 경우

**한계**

- 카탈로그 한계 회전속도, 정적 안전율, 최소 하중, 윤활, 끼워맞춤은 별도의 판정 항목으로 남음

**근거**

- ISO 281 기본 또는 보정 정격수명 식의 대수적 역산.
- `SRC-SKF-ISO281-01`: SKF, Principles of bearing selection and application, pp. 34–35: ISO 281 L10=(C/P)^p의 대수적 역산. https://cdn.skfmediahub.skf.com/api/public/0901d19680495562/pdf_preview_medium/0901d19680495562_pdf_preview_medium.pdf
- 기준 테스트: `bearing-required-rating-round-trip`, `test_bearing_life_factors_default_to_one`, `test_bearing_candidate_rating_life_and_verdict`, `test_bearing_candidate_uses_the_life_factors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "bearing.required-dynamic-load-rating.v1",
  "inputs": {
    "equivalentLoad": "? N",
    "lifeExponent": "3 | 3.3333333333333335",
    "angularSpeed": "? rpm",
    "requiredLife": "? s",
    "reliabilityFactor": "1  (optional; default 1)",
    "isoLifeModificationFactor": "1  (optional; default 1)",
    "candidateDynamicLoadRating": "? N  (optional)"
  }
}
```

</details>

<a id="bearingstatic-safetyv1"></a>
### 베어링 정적 안전율 (Bearing static safety factor)

`bearing.static-safety.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
s_0 = \frac{C_0}{P_0}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `staticLoadRating` | 힘 | N | 필수 |  |
| `equivalentStaticLoad` | 힘 | N | 필수 |  |
| `requiredSafetyFactor` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `staticSafetyFactor` | 비율 | – |
| `validation` | 판정 목록 | – |

**가정**

- s₀=C₀/P₀ 입니다. 입력 C₀는 카탈로그 기본 정적 정격 하중, P₀는 제품별 radial/axial 부하식으로 환산한 등가 정적 하중입니다.
- requiredSafetyFactor는 응용 조건에 맞게 호출자가 선택하는 설계 목표입니다. ISO 76이 모든 베어링에 하나의 목표값을 정하지 않습니다.
- 검증 status는 패키지 정책입니다: s₀/requiredSafetyFactor<1은 fail, 1 이상 1.1 미만은 warning, 1.1 이상은 pass. 10% 여유 기준은 ISO 76의 보편 규칙이 아닙니다.
- 이 계산은 정적 안전율만 비교합니다. 등가 정적 하중 산정, 충격/진동, 접촉 조건 및 정밀 베어링의 접촉 타원 가장자리 응력은 따로 검토해야 합니다.

**적용 조건**

- C0는 선택한 정격 기준에 따른 해당 베어링의 카탈로그 기본 정정격하중인 경우
- P0가 제품별 등가 정하중 계수와 하중 조건으로 이미 계산된 경우
- 요구 안전율은 용도에 맞게 선정하며, 이 식이 추정하지 않음

**한계**

- 반경 방향·축 방향 하중으로부터 P0를 계산하거나 용도별 요구 s0를 선정하지 않음
- 경고/통과 기준값 1.0과 1.1은 패키지 정책이며, ISO 76의 보편적 기준값이 아님
- 접촉 타원의 가장자리 응력이나 정밀 베어링의 상세 정적 검토는 다루지 않음

**근거**

- ISO 76 정적 안전율 s0=C0/P0를 계산하고 호출자가 제공한 설계 목표값과 비교함.
- `SRC-SKF-ISO76-01`: SKF, Principles of bearing selection and application, pp. 36–37: ISO 76 기본 정정격하중, 등가 정하중, s0=C0/P0, C0≥s0P0. https://cdn.skfmediahub.skf.com/api/public/0901d19680495562/pdf_preview_medium/0901d19680495562_pdf_preview_medium.pdf
- 기준 테스트: `bearing-static-safety`, `bearing-static-safety-10-percent-policy`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "bearing.static-safety.v1",
  "inputs": {
    "staticLoadRating": "? N",
    "equivalentStaticLoad": "? N",
    "requiredSafetyFactor": "?"
  }
}
```

</details>
