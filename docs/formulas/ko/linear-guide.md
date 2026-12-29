# LM 가이드

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../linear-guide.md)

- [LM 가이드 등가 하중](#linear-guideequivalent-loadv1)
- [LM 가이드 수정 정격 수명](#linear-guidemodified-rating-lifev2)
- [LM 가이드 모멘트 등가하중](#linear-guidemoment-equivalent-loadv1)
- [LM 가이드 요구 수명 기준 필요 동정격 하중](#linear-guiderequired-dynamic-load-ratingv1)

<a id="linear-guideequivalent-loadv1"></a>
### LM 가이드 등가 하중 (LM guide equivalent load)

`linear-guide.equivalent-load.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
P_E = XP_{R(L)} + YP_T
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `primaryLoad` | 힘 | N | 필수 |  |
| `transverseLoad` | 힘 | N | 필수 |  |
| `primaryFactor` | 수 | – | 필수 |  |
| `transverseFactor` | 수 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `equivalentLoad` | 힘 | N |

**가정**

- X, Y는 선택한 가이드 형식의 공식 계수입니다.

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "linear-guide.equivalent-load.v1",
  "inputs": {
    "primaryLoad": "? N",
    "transverseLoad": "? N",
    "primaryFactor": "?",
    "transverseFactor": "?"
  }
}
```

</details>

<a id="linear-guidemodified-rating-lifev2"></a>
### LM 가이드 수정 정격 수명 (LM guide modified rating life)

`linear-guide.modified-rating-life.v2` · 선정용 · **golden_tested** (기준 예제로 시험함)

볼 또는 롤러 LM 가이드 블록의 기본 동정격 하중, 계산 하중, 경도·온도·접촉·하중 계수로 정격 주행 수명(km)을 구하고, 스트로크와 왕복 횟수를 주면 시간 수명도 구한다.

```math
L=\left(\frac{f_Hf_Tf_C}{f_W}\frac{C}{P}\right)^pL_{\mathrm{ref}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `dynamicLoadRating` | 힘 | N | 필수 |  |
| `calculatedLoad` | 힘 | N | 필수 |  |
| `guideType` | 텍스트 | – | 선택; 기본값 ball | `ball`, `roller` |
| `stroke` | 길이 | m | 선택 |  |
| `cyclesPerMinute` | 진동수 | Hz | 선택 |  |
| `requiredLife` | 시간 | s | 선택 |  |
| `hardnessFactor` | 비율 | – | 선택; 기본값 1 |  |
| `temperatureFactor` | 비율 | – | 선택; 기본값 1 |  |
| `contactFactor` | 비율 | – | 선택; 기본값 1 |  |
| `loadFactor` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `adjustedDynamicLoadRating` | 힘 | N |
| `lifeDistance` | 길이 | m |
| `lifeHours` | 시간 | s |
| `validation` | 판정 목록 | – |

**가정**

- 볼 가이드 정격하중은 50 km 기준, 롤러 가이드 정격하중은 100 km 기준이어야 합니다. 다른 기준 거리의 카탈로그 값은 제조사 규정에 따라 먼저 환산합니다.
- 지수 p는 볼 가이드 3, 롤러 가이드 10/3이다(guideType, 기본값 ball).
- stroke와 cyclesPerMinute는 선택 입력이다. 둘이 없으면 주행 수명 lifeDistance만 구하며, lifeHours와 requiredLife 확인에는 둘 다 필요하다.
- 1회 왕복은 스트로크의 두 배 거리입니다. 스트로크가 블록 길이의 2배 이하인 경우에는 이 수명식이 적용되지 않을 수 있으므로 제조사에 확인합니다.
- THK 하중계수 f_W는 1 이상입니다. 1은 운전 하중 보정을 더하지 않습니다.
- THK 경도·온도·접촉 보정계수는 각각 0보다 크고 1 이하여야 합니다. 적용할 값은 실제 제품과 설치 조건에 따라 확인합니다.
- hardnessFactor fH, temperatureFactor fT, contactFactor fC는 기본값 1이다. 이는 궤도면이 충분한 경도(HRC 58~64)이고, 가이드 온도가 100 °C 이하이며, 블록 하나를 다른 블록과 밀착시키지 않고 쓰는 경우다(밀착 사용 시 2개 0.81, 3개 0.72, 4개 0.66, 5개 0.61, 6개 이상 0.6). 이 중 하나라도 맞지 않으면 카탈로그 값을 입력한다.
- loadFactor fW는 기본값이 없다. 용도의 진동·충격과 속도에 따라 설계자가 고른다(THK: 진동이 미미하고 V ≤ 0.25 m/s이면 1~1.2, 진동·충격이 강하고 V > 2 m/s이면 2~3.5).

**적용 조건**

- 계산 하중은 가장 크게 하중을 받는 블록의 하중이다
- 계수 값은 선정한 제품의 최신 카탈로그에서 가져온다
- THK 하중계수 fW >= 1; 보정계수 fH, fT, fC는 (0, 1] 범위

**한계**

- 이 공식을 쓰기 전에 하중 분배와 등가 하중 계산을 끝내야 한다

**근거**

- 경도·온도·접촉·하중 계수를 반영한 THK 수정 수명식을 구현한다. 볼 가이드는 50 km, 롤러 가이드는 100 km를 기준으로 한다.
- `SRC-LMG-02`: LM 가이드 정격 수명식과 fH, fT, fC, fW 계수
- 기준 테스트: `linear-guide-modified-life`, `linear-guide-required-rating-round-trip`, `test_guide_travel_life_without_stroke`, `test_guide_life_hours_with_stroke`, `test_guide_life_correction_factors_default_to_one`, `test_guide_life_given_contact_factor_overrides_default`, `test_guide_load_factor_has_no_default`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "linear-guide.modified-rating-life.v2",
  "inputs": {
    "dynamicLoadRating": "? N",
    "calculatedLoad": "? N",
    "guideType": "ball  (optional; default ball)",
    "stroke": "? mm  (optional)",
    "cyclesPerMinute": "? Hz  (optional)",
    "requiredLife": "? s  (optional)",
    "hardnessFactor": "1  (optional; default 1)",
    "temperatureFactor": "1  (optional; default 1)",
    "contactFactor": "1  (optional; default 1)",
    "loadFactor": "?"
  }
}
```

</details>

<a id="linear-guidemoment-equivalent-loadv1"></a>
### LM 가이드 모멘트 등가하중 (LM guide moment equivalent load)

`linear-guide.moment-equivalent-load.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

모멘트 등가계수 K로 MA·MB·MC 모멘트를 블록 하중으로 환산하고 직접 하중과 합산합니다.

```math
P = P_{\mathrm{direct}} + K_A M_A + K_B M_B + K_C M_C
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `directLoad` | 힘 | N | 선택; 기본값 0 N |  |
| `momentA` | 토크 | N·m | 선택; 기본값 0 N·m |  |
| `momentB` | 토크 | N·m | 선택; 기본값 0 N·m |  |
| `momentC` | 토크 | N·m | 선택; 기본값 0 N·m |  |
| `factorA` | 수 | – | 선택; 기본값 0 |  |
| `factorB` | 수 | – | 선택; 기본값 0 |  |
| `factorC` | 수 | – | 선택; 기본값 0 |  |
| `negativeLoadPolicy` | 텍스트 | – | 선택; 기본값 keep | `keep`, `zero` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `equivalentLoad` | 힘 | N |
| `momentLoad` | 힘 | N |
| `rawEquivalentLoad` | 힘 | N |

**가정**

- K는 선정한 LM 가이드/액추에이터 형번의 카탈로그 모멘트 등가계수이며 1/mm 단위의 순수 수치입니다. 적용 형번의 계수는 입력으로 명시해야 합니다.
- 모멘트는 같은 블록 기준으로 계산한 값이어야 합니다.
- negativeLoadPolicy='zero'는 계산 결과가 음수인 하중 성분을 0 으로 처리하는 적용 규약입니다(블록이 그 방향으로 하중을 받지 않음). 기본값 'keep'은 부호를 유지합니다.
- 부호가 있는 하중 성분을 여러 개 합성할 때는 각 성분에 대해 이 공식을 적용한 뒤(0 처리 포함) 합산합니다.

**적용 조건**

- K 계수는 해당 정확한 형번의 값이어야 함
- 모멘트는 같은 블록을 기준으로 함

**한계**

- 여러 외부 하중이 동시에 작용할 때의 블록별 강체 하중 분배 계산을 대신하지 않음

**근거**

- 카탈로그 모멘트 등가계수로 MA/MB/MC 모멘트를 블록 하중으로 환산하고, 음의 하중은 0으로 보는 제조사 규칙을 적용함.
- `SRC-LMG-03`: LM 가이드 액추에이터의 모멘트 등가계수 K와 작용 하중 환산
- 기준 테스트: `thk-kr5520a-horizontal-life`, `thk-kr5520a-vertical-life`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "linear-guide.moment-equivalent-load.v1",
  "inputs": {
    "directLoad": "0 N  (optional; default 0 N)",
    "momentA": "0 N·m  (optional; default 0 N·m)",
    "momentB": "0 N·m  (optional; default 0 N·m)",
    "momentC": "0 N·m  (optional; default 0 N·m)",
    "factorA": "0  (optional; default 0)",
    "factorB": "0  (optional; default 0)",
    "factorC": "0  (optional; default 0)",
    "negativeLoadPolicy": "keep  (optional; default keep)"
  }
}
```

</details>

<a id="linear-guiderequired-dynamic-load-ratingv1"></a>
### LM 가이드 요구 수명 기준 필요 동정격 하중 (LM guide required basic dynamic load rating for target life)

`linear-guide.required-dynamic-load-rating.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
C_{\mathrm{req}}=\frac{f_WP}{f_Hf_Tf_C}\left(\frac{L_{\mathrm{req}}}{L_{\mathrm{ref}}}\right)^{1/p}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `calculatedLoad` | 힘 | N | 필수 |  |
| `guideType` | 텍스트 | – | 선택; 기본값 ball | `ball`, `roller` |
| `stroke` | 길이 | m | 필수 |  |
| `cyclesPerMinute` | 진동수 | Hz | 필수 |  |
| `requiredLife` | 시간 | s | 필수 |  |
| `hardnessFactor` | 비율 | – | 선택; 기본값 1 |  |
| `temperatureFactor` | 비율 | – | 선택; 기본값 1 |  |
| `contactFactor` | 비율 | – | 선택; 기본값 1 |  |
| `loadFactor` | 비율 | – | 필수 |  |
| `candidateDynamicLoadRating` | 힘 | N | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `requiredDynamicLoadRating` | 힘 | N |
| `requiredTravelDistance` | 길이 | m |
| `candidateLifeDistance` | 길이 | m |
| `candidateLifeHours` | 시간 | s |
| `candidateRatingRatio` | 비율 | – |
| `candidateVerdict` | 텍스트 | – |

**가정**

- 필요 정격하중은 볼 가이드 50 km, 롤러 가이드 100 km 기준이며, 다른 기준의 카탈로그 정격하중과 비교할 때는 먼저 환산합니다.
- 1회 왕복은 스트로크의 두 배 거리입니다. 스트로크가 블록 길이의 2배 이하인 경우에는 이 수명식이 적용되지 않을 수 있으므로 제조사에 확인합니다.
- THK 하중계수 f_W는 1 이상입니다. 1은 운전 하중 보정을 더하지 않습니다.
- THK 경도·온도·접촉 보정계수는 각각 0보다 크고 1 이하여야 합니다. 적용할 값은 실제 제품과 설치 조건에 따라 확인합니다.
- hardnessFactor fH, temperatureFactor fT, contactFactor fC는 기본값 1이다. 이는 궤도면이 충분한 경도(HRC 58~64)이고, 가이드 온도가 100 °C 이하이며, 블록 하나를 다른 블록과 밀착시키지 않고 쓰는 경우다(밀착 사용 시 2개 0.81, 3개 0.72, 4개 0.66, 5개 0.61, 6개 이상 0.6). 이 중 하나라도 맞지 않으면 카탈로그 값을 입력한다.
- loadFactor fW는 기본값이 없다. 용도의 진동·충격과 속도에 따라 설계자가 고른다(THK: 진동이 미미하고 V ≤ 0.25 m/s이면 1~1.2, 진동·충격이 강하고 V > 2 m/s이면 2~3.5).
- 생각해 둔 블록이 충분한지 보려면 candidateDynamicLoadRating을 넣어 주세요. 같은 하중·계수로 구한 그 블록의 정격 주행 수명 L = (fH·fT·fC·C/(fW·P))^p·L_ref(km, 그리고 주어진 스트로크와 왕복 횟수에서의 시간), 비 C_candidate/C_required, 그리고 그 비가 1 이상이면 'sufficient', 아니면 'insufficient'인 candidateVerdict를 필요 C와 함께 보여 줍니다.

**적용 조건**

- 필요 주행거리는 스트로크, 사이클 속도, 사용 수명에서 구함
- THK 하중계수 fW >= 1; 보정계수 fH, fT, fC는 (0, 1] 범위

**한계**

- 정적 안전율, 허용 모멘트, 정밀도, 강성, 윤활은 별도의 선정 검토 항목으로 남음

**근거**

- THK 보정 LM 가이드 수명식의 대수적 역산.
- `SRC-LMG-02`: LM 가이드 정격수명 식과 보정계수
- 기준 테스트: `linear-guide-required-rating-round-trip`, `test_guide_required_rating_correction_factors_default_to_one`, `test_guide_load_factor_has_no_default`, `test_guide_candidate_travel_life_and_verdict`, `test_guide_candidate_uses_the_correction_factors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "linear-guide.required-dynamic-load-rating.v1",
  "inputs": {
    "calculatedLoad": "? N",
    "guideType": "ball  (optional; default ball)",
    "stroke": "? mm",
    "cyclesPerMinute": "? Hz",
    "requiredLife": "? s",
    "hardnessFactor": "1  (optional; default 1)",
    "temperatureFactor": "1  (optional; default 1)",
    "contactFactor": "1  (optional; default 1)",
    "loadFactor": "?",
    "candidateDynamicLoadRating": "? N  (optional)"
  }
}
```

</details>
