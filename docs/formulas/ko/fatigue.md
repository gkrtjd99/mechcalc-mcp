# 피로

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../fatigue.md)

- [보정 피로한도 (Marin 계수)](#fatigueendurance-limitv1)
- [평균응력 피로 안전율 (Goodman·Soderberg·Gerber·ASME)](#fatiguemean-stress-safetyv1)
- [S–N 선도 파손 사이클 수](#fatiguesn-cycles-to-failurev1)
- [상세 등급(FAT)의 S–N 선도로 구하는 피로 수명과 허용 응력범위 (N = N_ref·(Δσ_ref/Δσ)^m)](#fatiguesn-detail-categoryv1)
- [S–N 선도 수명별 피로강도](#fatiguesn-strength-at-lifev1)
- [피로 응력집중계수 Kf](#fatiguestress-concentrationv1)

<a id="fatigueendurance-limitv1"></a>
### 보정 피로한도 (Marin 계수) (Corrected endurance limit (Marin factors))

`fatigue.endurance-limit.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

강재 부품의 피로한도를 인장강도로 추정하고 표면 상태, 치수, 하중 형태, 신뢰도, 온도 등의 영향으로 보정합니다.

```math
S_e=k_ak_bk_ck_dk_ek_f\,S_e',\quad S_e'=\begin{cases}0.5S_{ut}&S_{ut}\le1400\,\mathrm{MPa}\\700\,\mathrm{MPa}&S_{ut}>1400\,\mathrm{MPa}\end{cases},\quad k_a=aS_{ut}^{\,b},\quad k_b=\left(\frac{d}{7.62}\right)^{-0.107},\quad k_e=1-0.08z_a
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `ultimateStrength` | 응력 | Pa | 필수 |  |
| `surfaceFinish` | 텍스트 | – | 필수 | `ground`, `machined`, `cold-drawn`, `hot-rolled`, `as-forged` |
| `loadType` | 텍스트 | – | 필수 | `bending`, `axial`, `torsion` |
| `diameter` | 길이 | m | `loadType`가 `bending`, `torsion` 중 하나일 때만 |  |
| `reliability` | 비율 | – | 선택; 기본값 0.5 |  |
| `temperatureFactor` | 비율 | – | 선택; 기본값 1 |  |
| `miscellaneousFactor` | 비율 | – | 선택; 기본값 1 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `rotatingBeamEnduranceLimit` | 응력 | Pa |
| `surfaceFactor` | 비율 | – |
| `sizeFactor` | 비율 | – |
| `loadFactor` | 비율 | – |
| `reliabilityFactor` | 비율 | – |
| `enduranceLimit` | 응력 | Pa |

**가정**

- 강재용입니다. Se' = 0.5·Sut 추정과 Marin 계수는 강재 회전굽힘 시험에서 나온 값이므로, 다른 금속·주물·용접부는 실측 피로 데이터를 쓰십시오.
- surfaceFactor는 a·Sut^b이며 Sut는 MPa 단위입니다: 연삭 1.58, −0.085; 기계가공·냉간인발 4.51, −0.265; 열간압연 57.7, −0.718; 단조 그대로 272, −0.995.
- sizeFactor는 회전하는 원형 단면 기준입니다: 2.79–51 mm는 (d/7.62)^−0.107, 51–254 mm는 1.51·d^−0.157. 회전하지 않는 원형은 등가 지름 0.370·d를 쓰고, 축하중에는 치수 효과가 없습니다.
- loadFactor: 굽힘 1, 축하중 0.85, 비틀림 0.59. 비틀림을 굽힘과 von Mises 응력으로 조합할 때는 loadType을 bending으로 두십시오(kc = 1).
- reliabilityFactor = 1 − 0.08·z이며 z는 선택한 생존 확률의 표준정규변수입니다(0.5 → 1, 0.9 → 0.897, 0.99 → 0.814). temperatureFactor와 miscellaneousFactor(부식, 도금, 잔류응력)는 기본값 1입니다.

**적용 조건**

- 강재 부품, 고사이클 피로, 응력–수명 방법

**한계**

- 교재마다 계수가 다름(예: 축하중 kc가 여기서는 0.85, 다른 교재에서는 0.70~0.92)
- 주철, 비철 합금, 용접부에는 쓰지 않음

**근거**

- Marin 계수로 보정한 피로한도이며, 신뢰도 계수는 피로한도 표준편차 8 %를 가정한 1 − 0.08·z입니다. 출처의 계산 예제를 재현합니다.
- `SRC-HU-SHIGLEY10-CH6-01`: https://eis.hu.edu.jo/ACUploads/10526/CH%206.pdf, 4쪽 (Se'), 5쪽 (kb), 6쪽 (kc)
- `SRC-NPTEL-MD2-01`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/1_4.pdf, 4쪽, 표면계수 표
- `SRC-SHIGLEY8-CH7-01`: https://highered.mheducation.com/sites/dl/free/0070668612/365766/chapter07.pdf, 358-359쪽, 예제 7-1
- 기준 테스트: `test_marin_factors_match_published_examples`, `test_endurance_limit_cap_reliability_and_axial`, `test_shigley_example_7_1`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fatigue.endurance-limit.v1",
  "inputs": {
    "ultimateStrength": "? MPa",
    "surfaceFinish": "ground | machined | cold-drawn | hot-rolled | as-forged",
    "loadType": "bending | axial | torsion",
    "diameter": "? mm  (only when loadType is one of bending, torsion)",
    "reliability": "0.5  (optional; default 0.5)",
    "temperatureFactor": "1  (optional; default 1)",
    "miscellaneousFactor": "1  (optional; default 1)"
  }
}
```

</details>

<a id="fatiguemean-stress-safetyv1"></a>
### 평균응력 피로 안전율 (Goodman·Soderberg·Gerber·ASME) (Fatigue safety factor with mean stress (Goodman, Soderberg, Gerber, ASME elliptic))

`fatigue.mean-stress-safety.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

평균 성분이 있는 변동응력의 무한수명 피로 안전율을 선택한 기준으로 계산하고, 첫 사이클 항복(Langer) 안전율도 함께 계산합니다.

```math
\text{Goodman: }\frac{\sigma_a}{S_e}+\frac{\sigma_m}{S_{ut}}=\frac{1}{n},\quad \text{Soderberg: }\frac{\sigma_a}{S_e}+\frac{\sigma_m}{S_y}=\frac{1}{n},\quad \text{Gerber: }\frac{n\sigma_a}{S_e}+\left(\frac{n\sigma_m}{S_{ut}}\right)^2=1,\quad \text{ASME: }\left(\frac{n\sigma_a}{S_e}\right)^2+\left(\frac{n\sigma_m}{S_y}\right)^2=1,\quad n_y=\frac{S_y}{\sigma_a+\sigma_m}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `alternatingStress` | 응력 | Pa | 필수 |  |
| `meanStress` | 응력 | Pa | 필수 |  |
| `enduranceLimit` | 응력 | Pa | 필수 |  |
| `ultimateStrength` | 응력 | Pa | 선택 |  |
| `yieldStrength` | 응력 | Pa | 선택 |  |
| `criterion` | 텍스트 | – | 필수 | `goodman`, `soderberg`, `gerber`, `asme-elliptic` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `fatigueSafetyFactor` | 비율 | – |
| `firstCycleYieldSafetyFactor` | 비율 | – |
| `appliedCriterion` | 텍스트 | – |

**가정**

- alternatingStress와 meanStress에는 피로 응력집중계수가 이미 반영되어 있고, enduranceLimit는 보정된 Se입니다.
- 평균응력이 0 이하(압축)이면 유리한 효과를 보지 않고, 어떤 기준을 고르든 n = Se/σa로 계산합니다.
- 설계에는 보통 Goodman을 씁니다. Soderberg는 더 보수적이고, Gerber와 ASME 타원은 시험 데이터에 더 가깝습니다.
- firstCycleYieldSafetyFactor도 확인하십시오. 피로는 통과해도 첫 사이클에 항복할 수 있습니다.
- Goodman과 Gerber는 ultimateStrength가, Soderberg와 ASME 타원은 yieldStrength가 필요하고, 나머지 강도는 선택 입력입니다. yieldStrength가 없으면 첫 사이클 항복 안전율은 빠집니다.

**적용 조건**

- 평균응력과 변동응력이 일정한 무한 수명 설계

**한계**

- 비례 하중선 이외의 하중선은 모델링하지 않음

**근거**

- Goodman, Soderberg, Gerber, ASME 타원 안전율과 Langer 첫 사이클 항복 검토이며, 출처의 계산 예제를 재현합니다.
- `SRC-HU-SHIGLEY10-CH6-01`: https://eis.hu.edu.jo/ACUploads/10526/CH%206.pdf, 15-16쪽
- `SRC-SHIGLEY8-CH7-01`: https://highered.mheducation.com/sites/dl/free/0070668612/365766/chapter07.pdf, 357쪽, 식 7-9~7-14; 358-359쪽, 예제 7-1
- 기준 테스트: `test_kf_and_mean_stress_criteria`, `test_shigley_example_7_1`, `test_goodman_without_yield_strength`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fatigue.mean-stress-safety.v1",
  "inputs": {
    "alternatingStress": "? MPa",
    "meanStress": "? MPa",
    "enduranceLimit": "? MPa",
    "ultimateStrength": "? MPa  (optional)",
    "yieldStrength": "? MPa  (optional)",
    "criterion": "goodman | soderberg | gerber | asme-elliptic"
  }
}
```

</details>

<a id="fatiguesn-cycles-to-failurev1"></a>
### S–N 선도 파손 사이클 수 (Cycles to failure from the S–N line)

`fatigue.sn-cycles-to-failure.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

완전 양진 응력진폭에서 강재 부품의 파손 사이클 수를 10³~10⁶ 사이클의 log–log 직선 S–N 선도로 계산합니다. 피로한도 이하이면 무한대입니다.

```math
S_f=aN^b,\quad a=\frac{(fS_{ut})^2}{S_e},\quad b=-\frac{1}{3}\log_{10}\frac{fS_{ut}}{S_e},\quad N=\left(\frac{\sigma_{\mathrm{rev}}}{a}\right)^{1/b}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `ultimateStrength` | 응력 | Pa | 필수 |  |
| `enduranceLimit` | 응력 | Pa | 필수 |  |
| `fatigueStrengthFraction` | 비율 | – | 필수 |  |
| `reversedStress` | 응력 | Pa | 필수 |  |
| `materialFamily` | 텍스트 | – | 선택; 기본값 steel | `steel`, `aluminium`, `copper-alloy`, `titanium`, `cast-iron`, `other` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `cyclesToFailure` | 개수 | – |
| `coefficientA` | 응력 | Pa |
| `exponentB` | 비율 | – |

**가정**

- 강재용입니다. Se' = 0.5·Sut 추정과 Marin 계수는 강재 회전굽힘 시험에서 나온 값이므로, 다른 금속·주물·용접부는 실측 피로 데이터를 쓰십시오.
- log–log 축에서 10³ 사이클의 f·Sut부터 10⁶ 사이클의 Se까지 잇는 직선입니다. 10³ 사이클 미만은 저사이클(변형률–수명) 방법을 쓰십시오.
- fatigueStrengthFraction f는 Sut가 약 490 MPa 이하이면 약 0.9이고, 1400 MPa에서는 약 0.77로 줄어듭니다.
- 완전 양진 응력(평균 0)입니다. 평균응력이 있으면 먼저 등가 양진 응력으로 바꾸십시오.
- materialFamily의 기본값은 이 직선이 성립하는 유일한 재료군인 steel이다. 다른 재료군(알루미늄, 구리 합금, 타이타늄, 주철, 기타)은 측정한 S–N 데이터가 필요하므로 이유와 함께 계산하지 않는다.

**적용 조건**

- 강재, 완전 양진 응력, 10³~10⁶ 사이클

**한계**

- f는 재료 강도에 맞게 출처의 선도에서 읽어야 함

**근거**

- 10³ 사이클의 f·Sut와 10⁶ 사이클의 Se를 지나는 log–log 직선 S–N 선도이며, 출처의 계산 예제를 재현합니다.
- `SRC-HU-SHIGLEY10-CH6-01`: https://eis.hu.edu.jo/ACUploads/10526/CH%206.pdf, 8-10쪽, a·b 식과 1045 CD 예제
- 기준 테스트: `test_sn_line_round_trip_and_infinite_life`, `test_sn_example_1045_cd`, `test_sn_cycles_refuses_aluminium`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fatigue.sn-cycles-to-failure.v1",
  "inputs": {
    "ultimateStrength": "? MPa",
    "enduranceLimit": "? MPa",
    "fatigueStrengthFraction": "?",
    "reversedStress": "? MPa",
    "materialFamily": "steel  (optional; default steel)"
  }
}
```

</details>

<a id="fatiguesn-detail-categoryv1"></a>
### 상세 등급(FAT)의 S–N 선도로 구하는 피로 수명과 허용 응력범위 (N = N_ref·(Δσ_ref/Δσ)^m) (Fatigue life or allowable stress range from an S–N line of a detail category (EN 1993-1-9, IIW))

`fatigue.sn-detail-category.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

응력범위에서 피로 수명 N = N_ref·(Δσ_ref/Δσ)^m을, 또는 목표 수명에서 허용 응력범위를 구합니다. 기준 응력범위(2·10⁶회에서의 상세 등급 FAT 또는 Δσ_C)를 지나는 멱법칙 S–N 직선을 씁니다. 단일 기울기(기본 m = 3) 외에 EN 1993-1-9 수직응력 곡선(5·10⁶회까지 m = 3, 10⁸회까지 m = 5, 차단 한계), 같은 기준의 전단 곡선(10⁸회까지 m = 5, 차단 한계), IIW 곡선(10⁷회에서 꺾임)을 고를 수 있고, 어느 구간이 적용되었는지 함께 알려 줍니다.

```math
N=N_{ref}\left(\frac{\Delta\sigma_{ref}}{\Delta\sigma}\right)^m,\quad \Delta\sigma=\Delta\sigma_{ref}\left(\frac{N_{ref}}{N}\right)^{1/m},\quad \Delta\sigma_D=\left(\tfrac{2}{5}\right)^{1/3}\Delta\sigma_C,\ \Delta\sigma_L=\left(\tfrac{5}{100}\right)^{1/5}\Delta\sigma_D
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `detailCategory` | 응력 | Pa | 필수 |  |
| `stressRange` | 응력 | Pa | 선택 |  |
| `targetLife` | 개수 | – | 선택 |  |
| `curve` | 텍스트 | – | 선택; 기본값 single-slope | `single-slope`, `en1993-1-9-direct`, `en1993-1-9-shear`, `iiw-normal` |
| `loading` | 텍스트 | – | 선택; 기본값 variable-amplitude | `variable-amplitude`, `constant-amplitude` |
| `slope` | 비율 | – | 선택 |  |
| `referenceCycles` | 개수 | – | 선택 |  |
| `resistanceFactor` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `cyclesToFailure` | 개수 | – |
| `allowableStressRange` | 응력 | Pa |
| `referenceStressRange` | 응력 | Pa |
| `kneeStressRange` | 응력 | Pa |
| `cutoffStressRange` | 응력 | Pa |
| `segment` | 텍스트 | – |
| `slopeUsed` | 비율 | – |

**가정**

- 수명을 구하려면 stressRange를, 허용 응력범위를 구하려면 targetLife를 주세요. 응력범위는 상세 위치의 공칭 범위 Δσ = σmax − σmin이며, 하중 계수 γFf가 있으면 이미 곱한 값입니다.
- detailCategory는 기준 수명에서의 기준 응력범위로, 2·10⁶회에서의 Δσ_C(EN 1993-1-9) 또는 FAT(IIW)입니다. resistanceFactor γMf(기본 1)로 나눕니다.
- curve의 single-slope(기본)는 referenceCycles(기본 2·10⁶)에서 detailCategory를 지나고 기울기 slope(기본 3, 용접 상세의 일반값)인 하나의 log–log 직선이며 피로 한도가 없습니다.
- curve의 en1993-1-9-direct는 5·10⁶회까지 m = 3이고 그 점에서 ΔσD = 0.737·Δσ_C입니다. loading이 variable-amplitude(기본)이면 10⁸회까지 m = 5로 이어지다 차단 한계 ΔσL = 0.549·ΔσD에서 멈추고(그 아래는 손상 없음), constant-amplitude이면 ΔσD 아래에서는 파손이 없습니다.
- curve의 en1993-1-9-shear는 10⁸회까지 m = 5이고 그 아래는 차단 한계 ΔτL = 0.457·Δτ_C입니다. 이때 detailCategory는 Δτ_C입니다.
- curve의 iiw-normal은 10⁷회의 꺾임점(0.585·FAT)까지 m = 3이고, 그 뒤로는 constant-amplitude면 m = 22, variable-amplitude면 m = 5입니다(IIW 표 {4.3}-2와 같음). 차단 한계는 없습니다.
- 변동 응력 스펙트럼은 먼저 등가 일정 범위로 바꾸거나, 블록별 수명을 팜그렌–마이너 법칙으로 합산해야 합니다. 약 10⁴회보다 짧은 수명은 이 곡선들의 범위 밖입니다.

**적용 조건**

- 2·10⁶회 기준의 상세 등급(FAT, Δσ_C)으로 평가하는 강재 용접 상세와 강재 부재
- S–N 자료가 알려진 한 점을 지나는 log–log 직선을 따르는 부품(single-slope 곡선 사용)

**한계**

- 상세 등급, 상세 위치의 응력범위, 부분 안전계수 γFf와 γMf는 사용자가 정합니다
- 응력 스펙트럼은 먼저 등가 범위로 바꾸거나 팜그렌–마이너 법칙으로 합산해야 합니다
- 약 10⁴회보다 짧은 수명은 두 문서의 곡선 범위 밖입니다

**근거**

- 기준 수명에서의 기준 응력범위를 지나는 멱법칙 S–N 직선 N = N_ref·(Δσ_ref/Δσ)^m을 응력범위에서의 수명, 또는 수명에서의 응력범위에 대해 풉니다. EN 1993-1-9 곡선은 7.1절을 따릅니다. 5·10⁶회까지 m = 3, 일정 진폭 피로 한도 Δσ_D = (2/5)^(1/3)·Δσ_C = 0.737·Δσ_C, 변동 하중에서 5·10⁶~10⁸회 m = 5, 차단 한계 Δσ_L = (5/100)^(1/5)·Δσ_D = 0.549·Δσ_D이며, 전단은 10⁸회까지 m = 5, Δτ_L = 0.457·Δτ_C입니다. IIW 곡선은 10⁷회 꺾임점까지 m = 3, 그 뒤 일정 진폭 m = 22, 변동 진폭 m = 5입니다. IIW 표 {4.3}-2의 FAT 71 행(꺾임점 41.5 MPa, m = 3일 때 C = 7.158·10¹¹, m = 5일 때 1.236·10¹⁵, m = 22일 때 3.954·10⁴², 표의 반올림 범위 안)과 EN 1993-1-9의 계수 0.737, 0.549, 0.457을 재현합니다.
- `SRC-EN1993-1-9-01`: https://www.phd.eng.br/wp-content/uploads/2015/12/en.1993.1.9.2005.pdf, 7.1(2)·(3)절, ΔσD·ΔσL·ΔτL 식, 그림 7.1·7.2 (인쇄 쪽수 14~16)
- `SRC-IIW-FATIGUE-2008-01`: https://svv.cz/files/IIW182307FatigueRecomm20121017.pdf, 3.2절 'Fatigue resistance of classified structural details(분류된 구조 상세의 피로 강도)' (S-N 곡선 기울기와 꺾임점)와 표 {4.3}-2 'FAT data, stress at knee point of S-N curve, constants of S-N curves(FAT 값, 꺾임점 응력, S-N 곡선 상수)'
- 기준 테스트: `test_sn_detail_iiw_fat71_table_values`, `test_sn_detail_en1993_fat71_limits`, `test_sn_detail_single_slope_and_inverse`, `test_sn_detail_en1993_segments`, `test_sn_detail_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fatigue.sn-detail-category.v1",
  "inputs": {
    "detailCategory": "? MPa",
    "stressRange": "? MPa  (optional)",
    "targetLife": "?  (optional)",
    "curve": "single-slope  (optional; default single-slope)",
    "loading": "variable-amplitude  (optional; default variable-amplitude)",
    "slope": "?  (optional)",
    "referenceCycles": "?  (optional)",
    "resistanceFactor": "?  (optional)"
  }
}
```

</details>

<a id="fatiguesn-strength-at-lifev1"></a>
### S–N 선도 수명별 피로강도 (Fatigue strength at a given life from the S–N line)

`fatigue.sn-strength-at-life.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

10³~10⁶ 사이클 사이의 요구 수명에 대한 강재 부품의 완전 양진 피로강도를 log–log 직선 S–N 선도로 계산합니다.

```math
S_f=aN^b,\quad a=\frac{(fS_{ut})^2}{S_e},\quad b=-\frac{1}{3}\log_{10}\frac{fS_{ut}}{S_e}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `ultimateStrength` | 응력 | Pa | 필수 |  |
| `enduranceLimit` | 응력 | Pa | 필수 |  |
| `fatigueStrengthFraction` | 비율 | – | 필수 |  |
| `cycles` | 개수 | – | 필수 |  |
| `materialFamily` | 텍스트 | – | 선택; 기본값 steel | `steel`, `aluminium`, `copper-alloy`, `titanium`, `cast-iron`, `other` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `fatigueStrength` | 응력 | Pa |

**가정**

- 강재용입니다. Se' = 0.5·Sut 추정과 Marin 계수는 강재 회전굽힘 시험에서 나온 값이므로, 다른 금속·주물·용접부는 실측 피로 데이터를 쓰십시오.
- log–log 축에서 10³ 사이클의 f·Sut부터 10⁶ 사이클의 Se까지 잇는 직선입니다. 10³ 사이클 미만은 저사이클(변형률–수명) 방법을 쓰십시오.
- fatigueStrengthFraction f는 Sut가 약 490 MPa 이하이면 약 0.9이고, 1400 MPa에서는 약 0.77로 줄어듭니다.
- 완전 양진 응력(평균 0)입니다. 평균응력이 있으면 먼저 등가 양진 응력으로 바꾸십시오.
- materialFamily의 기본값은 이 직선이 성립하는 유일한 재료군인 steel이다. 다른 재료군(알루미늄, 구리 합금, 타이타늄, 주철, 기타)은 측정한 S–N 데이터가 필요하므로 이유와 함께 계산하지 않는다.

**적용 조건**

- 강재, 완전 양진 응력, 10³~10⁶ 사이클

**한계**

- f는 재료 강도에 맞게 출처의 선도에서 읽어야 함

**근거**

- 10³ 사이클의 f·Sut와 10⁶ 사이클의 Se를 지나는 log–log 직선 S–N 선도이며, 출처의 계산 예제를 재현합니다.
- `SRC-HU-SHIGLEY10-CH6-01`: https://eis.hu.edu.jo/ACUploads/10526/CH%206.pdf, 8-10쪽, a·b 식과 1045 CD 예제
- 기준 테스트: `test_sn_line_round_trip_and_infinite_life`, `test_sn_example_1045_cd`, `test_sn_line_is_steel_only`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fatigue.sn-strength-at-life.v1",
  "inputs": {
    "ultimateStrength": "? MPa",
    "enduranceLimit": "? MPa",
    "fatigueStrengthFraction": "?",
    "cycles": "?",
    "materialFamily": "steel  (optional; default steel)"
  }
}
```

</details>

<a id="fatiguestress-concentrationv1"></a>
### 피로 응력집중계수 Kf (Fatigue stress-concentration factor Kf)

`fatigue.stress-concentration.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

노치의 이론(형상) 응력집중계수와 재료의 노치 민감도로 피로 응력집중계수를 계산합니다.

```math
K_f=1+q\,(K_t-1)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `theoreticalFactor` | 비율 | – | 필수 |  |
| `notchSensitivity` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `fatigueFactor` | 비율 | – |

**가정**

- Kt는 노치 형상과 하중 형태에 맞는 응력집중 선도에서 읽습니다(굽힘·축하중·비틀림마다 Kt와 Kf가 따로 있습니다).
- q는 0(노치 영향 없음)과 1(Kt 그대로) 사이이며 인장강도와 노치 반경이 클수록 커집니다. q를 모르면 q = 1이 안전측입니다.

**적용 조건**

- Kt와 노치 민감도를 아는 노치 부품

**한계**

- Kt와 q는 실제 형상과 재료에 맞는 선도에서 읽어야 함

**근거**

- Kf = 1 + q(Kt − 1)입니다.
- `SRC-HU-SHIGLEY10-CH6-01`: https://eis.hu.edu.jo/ACUploads/10526/CH%206.pdf, 7쪽
- 기준 테스트: `test_kf_and_mean_stress_criteria`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fatigue.stress-concentration.v1",
  "inputs": {
    "theoreticalFactor": "?",
    "notchSensitivity": "?"
  }
}
```

</details>
