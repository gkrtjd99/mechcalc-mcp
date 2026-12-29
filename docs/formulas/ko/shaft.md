# 축 설계

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../shaft.md)

- [축 비틀림각과 비틀림 강성](#shaftangle-of-twistv1)
- [축 조합응력 (굽힘·비틀림·축력, von Mises)](#shaftcombined-stressv1)
- [피로하중 축 최소 지름 (DE-Goodman)](#shaftfatigue-minimum-diameterv1)
- [정하중 축 최소 지름](#shaftstatic-minimum-diameterv1)
- [축 비틀림 전단응력](#shafttorsional-stressv1)

<a id="shaftangle-of-twistv1"></a>
### 축 비틀림각과 비틀림 강성 (Shaft angle of twist and torsional stiffness)

`shaft.angle-of-twist.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

단면이 일정한 중실·중공 원형축의 두 단면 사이 비틀림각과 비틀림 강성을 계산합니다.

```math
\theta=\frac{TL}{GJ},\quad k_t=\frac{GJ}{L},\quad J=\frac{\pi(D^4-d^4)}{32}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `torque` | 토크 | N·m | 필수 |  |
| `length` | 길이 | m | 필수 |  |
| `shearModulus` | 응력 | Pa | 필수 |  |
| `diameter` | 길이 | m | 필수 |  |
| `innerDiameter` | 길이 | m | 선택; 기본값 0 m |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `twistAngle` | 각도 | rad |
| `torsionalStiffness` | 비틀림 강성 | N·m/rad |

**가정**

- 길이 L 전체에서 단면과 토크가 일정하다고 봅니다. 단차축은 구간별 비틀림각을 더하십시오.
- shearModulus G는 강재 약 79 GPa, 알루미늄 합금 약 26 GPa입니다. 중실축은 innerDiameter가 0입니다.

**적용 조건**

- 길이 방향으로 토크가 일정한 균일 원형축

**한계**

- 단차축은 구간별 합산이 필요함

**근거**

- 단면이 일정한 원형축의 탄성 비틀림각, φ = T·L/(J·G)입니다.
- `SRC-UW-TORSION-01`: https://faculty.washington.edu/gmiller/WebMoM/MoMpdf/TorsionII.pdf, 3쪽
- 기준 테스트: `test_shaft_torsion_and_twist`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "shaft.angle-of-twist.v1",
  "inputs": {
    "torque": "? N·m",
    "length": "? mm",
    "shearModulus": "? MPa",
    "diameter": "? mm",
    "innerDiameter": "0 m  (optional; default 0 m)"
  }
}
```

</details>

<a id="shaftcombined-stressv1"></a>
### 축 조합응력 (굽힘·비틀림·축력, von Mises) (Shaft combined stress (bending, torsion, axial; von Mises))

`shaft.combined-stress.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

굽힘·토크·축력을 받는 중실 원형축의 표면 응력을 von Mises(전단변형에너지)와 Tresca(최대전단)로 조합하고 정적 항복 안전율을 계산합니다.

```math
\sigma=\frac{32M}{\pi d^3}+\frac{4F}{\pi d^2},\quad \tau=\frac{16T}{\pi d^3},\quad \sigma'=\sqrt{\sigma^2+3\tau^2},\quad \tau_{\max}=\sqrt{\left(\frac{\sigma}{2}\right)^2+\tau^2},\quad n=\frac{S_y}{\sigma'}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `diameter` | 길이 | m | 필수 |  |
| `bendingMoment` | 토크 | N·m | 필수 |  |
| `torque` | 토크 | N·m | 필수 |  |
| `axialForce` | 힘 | N | 선택; 기본값 0 N |  |
| `yieldStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `bendingStress` | 응력 | Pa |
| `axialStress` | 응력 | Pa |
| `shearStress` | 응력 | Pa |
| `vonMisesStress` | 응력 | Pa |
| `maximumShearStress` | 응력 | Pa |
| `yieldSafetyFactor` | 비율 | – |

**가정**

- 중실 원형축, 정하중이며 굽힘·비틀림 응력이 모두 최대인 바깥 표면의 응력입니다.
- 축응력은 굽힘응력과 부호가 같은 쪽, 즉 안전측에서 더합니다.
- 응력집중은 포함하지 않습니다. 단차·키홈·홈에서는 Kt를 적용하십시오.
- 변동하중에는 shaft.fatigue-minimum-diameter.v1이나 fatigue.mean-stress-safety.v1을 쓰십시오.
- yieldStrength는 선택입니다. 없으면 응력만 내고 yieldSafetyFactor는 뺍니다.

**적용 조건**

- 원형축, 선형 탄성
- 바깥 표면의 응력

**한계**

- 정하중만
- 응력집중은 적용하지 않음

**근거**

- 중실 원형축의 굽힘·축·비틀림 응력을 von Mises와 최대전단으로 조합합니다.
- `SRC-SHIGLEY8-CH7-01`: https://highered.mheducation.com/sites/dl/free/0070668612/365766/chapter07.pdf, 356쪽, 식 7-5·7-6; 358쪽, 식 7-15·7-16
- 기준 테스트: `test_shaft_combined_stress_von_mises`, `test_static_diameter_gives_back_the_safety_factor`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "shaft.combined-stress.v1",
  "inputs": {
    "diameter": "? mm",
    "bendingMoment": "? N·m",
    "torque": "? N·m",
    "axialForce": "0 N  (optional; default 0 N)",
    "yieldStrength": "? MPa  (optional)"
  }
}
```

</details>

<a id="shaftfatigue-minimum-diameterv1"></a>
### 피로하중 축 최소 지름 (DE-Goodman) (Minimum shaft diameter for fatigue (DE-Goodman))

`shaft.fatigue-minimum-diameter.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

변동 굽힘과 비틀림을 받는 중실 원형축의 최소 지름을 DE-Goodman 기준으로 계산합니다. 회전축 초기 선정에 흔히 씁니다.

```math
d=\left\{\frac{16n}{\pi}\left[\frac{\sqrt{4(K_fM_a)^2+3(K_{fs}T_a)^2}}{S_e}+\frac{\sqrt{4(K_fM_m)^2+3(K_{fs}T_m)^2}}{S_{ut}}\right]\right\}^{1/3}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `alternatingMoment` | 토크 | N·m | 필수 |  |
| `meanMoment` | 토크 | N·m | 선택; 기본값 0 N·m |  |
| `alternatingTorque` | 토크 | N·m | 선택; 기본값 0 N·m |  |
| `meanTorque` | 토크 | N·m | 필수 |  |
| `bendingStressConcentration` | 비율 | – | 필수 |  |
| `torsionStressConcentration` | 비율 | – | 필수 |  |
| `enduranceLimit` | 응력 | Pa | 필수 |  |
| `ultimateStrength` | 응력 | Pa | 필수 |  |
| `safetyFactor` | 비율 | – | 필수 |  |
| `candidateDiameter` | 길이 | m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `minimumDiameter` | 길이 | m |
| `candidateSafetyFactor` | 비율 | – |
| `candidateDiameterRatio` | 비율 | – |
| `candidateVerdict` | 텍스트 | – |

**가정**

- 일정한 굽힘과 일정한 토크를 받는 회전축은 alternatingMoment = 굽힘 모멘트, meanMoment = 0, alternatingTorque = 0, meanTorque = 토크입니다.
- enduranceLimit Se는 모든 보정을 마친 값입니다(Marin 계수 적용, von Mises로 응력을 조합하므로 kc = 1). fatigue.endurance-limit.v1을 참고하십시오.
- Kf와 Kfs는 아직 모르는 지름에 따라 달라집니다. 보수적인 값으로 시작해 지름을 정한 뒤 실제 노치 형상으로 다시 확인하십시오.
- 축하중은 없습니다. Goodman은 첫 사이클 항복을 보지 않으므로 fatigue.mean-stress-safety.v1로 따로 확인하십시오.
- 생각해 둔 지름이 충분한지 보려면 candidateDiameter를 넣어 주세요. 같은 Kf, Kfs, Se로 그 지름이 주는 DE-Goodman 안전율 n·(d/d_min)³, 비 d/d_min, 그리고 d가 최소 지름 이상이면 'sufficient', 아니면 'insufficient'인 candidateVerdict를 최소 지름과 함께 보여 줍니다.

**적용 조건**

- 중실 원형축, 굽힘과 비틀림, 무한 수명

**한계**

- 지름과 노치 형상이 정해지면 Kf와 Kfs를 다시 확인해야 함
- 축하중과 첫 사이클 항복은 포함하지 않음

**근거**

- DE-Goodman 축 설계식을 지름에 대해 푼 식이며, 출처의 계산 예제를 재현합니다.
- `SRC-SHIGLEY8-CH7-01`: https://highered.mheducation.com/sites/dl/free/0070668612/365766/chapter07.pdf, 356쪽, 식 7-7·7-8; 358-359쪽, 예제 7-1
- 기준 테스트: `test_fatigue_diameter_de_goodman`, `test_shigley_example_7_1`, `test_fatigue_shaft_candidate_safety_factor`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "shaft.fatigue-minimum-diameter.v1",
  "inputs": {
    "alternatingMoment": "? N·m",
    "meanMoment": "0 N·m  (optional; default 0 N·m)",
    "alternatingTorque": "0 N·m  (optional; default 0 N·m)",
    "meanTorque": "? N·m",
    "bendingStressConcentration": "?",
    "torsionStressConcentration": "?",
    "enduranceLimit": "? MPa",
    "ultimateStrength": "? MPa",
    "safetyFactor": "?",
    "candidateDiameter": "? mm  (optional)"
  }
}
```

</details>

<a id="shaftstatic-minimum-diameterv1"></a>
### 정하중 축 최소 지름 (Minimum shaft diameter for static loads)

`shaft.static-minimum-diameter.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

정적 굽힘 모멘트와 토크를 주어진 안전율로 항복 아래에 두는 중실 원형축의 최소 지름을 von Mises로, 비교용으로 Tresca로도 계산합니다.

```math
d=\left[\frac{32n}{\pi S_y}\sqrt{M^2+\tfrac{3}{4}T^2}\right]^{1/3}\ (\text{von Mises}),\qquad d=\left[\frac{32n}{\pi S_y}\sqrt{M^2+T^2}\right]^{1/3}\ (\text{Tresca})
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `bendingMoment` | 토크 | N·m | 필수 |  |
| `torque` | 토크 | N·m | 필수 |  |
| `yieldStrength` | 응력 | Pa | 필수 |  |
| `safetyFactor` | 비율 | – | 필수 |  |
| `candidateDiameter` | 길이 | m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `minimumDiameter` | 길이 | m |
| `minimumDiameterMaxShear` | 길이 | m |
| `candidateSafetyFactor` | 비율 | – |
| `candidateDiameterRatio` | 비율 | – |
| `candidateVerdict` | 텍스트 | – |

**가정**

- 중실 원형축, 변동 없는 정적 굽힘과 토크이며 축력과 응력집중은 없습니다.
- 일정한 굽힘을 받는 회전축에는 완전 양진 굽힘응력이 걸리므로 shaft.fatigue-minimum-diameter.v1로 선정하십시오.
- Tresca 지름은 조금 더 크며, 이 기준을 쓰는 규격과 비교하도록 함께 제공합니다.
- 생각해 둔 지름이 충분한지 보려면 candidateDiameter를 넣어 주세요. 그 지름이 주는 von Mises 안전율 n·(d/d_min)³, 비 d/d_min, 그리고 d가 최소 지름 이상이면 'sufficient', 아니면 'insufficient'인 candidateVerdict를 최소 지름과 함께 보여 줍니다.

**적용 조건**

- 정적 굽힘과 토크를 받는 중실 원형축

**한계**

- 변동 굽힘응력을 받는 회전축에는 쓰지 않음

**근거**

- 출처의 식 7-15와 7-16을 Kf = 1, 변동 성분 없음으로 두고 d에 대해 푼 식이며, 최대전단 변형식은 3/4 T²를 T²로 바꿉니다.
- `SRC-SHIGLEY8-CH7-01`: https://highered.mheducation.com/sites/dl/free/0070668612/365766/chapter07.pdf, 358쪽, 식 7-15·7-16
- 기준 테스트: `test_static_diameter_gives_back_the_safety_factor`, `test_static_shaft_candidate_safety_factor`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "shaft.static-minimum-diameter.v1",
  "inputs": {
    "bendingMoment": "? N·m",
    "torque": "? N·m",
    "yieldStrength": "? MPa",
    "safetyFactor": "?",
    "candidateDiameter": "? mm  (optional)"
  }
}
```

</details>

<a id="shafttorsional-stressv1"></a>
### 축 비틀림 전단응력 (Shaft torsional shear stress)

`shaft.torsional-stress.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

토크를 받는 중실·중공 원형축 표면의 최대 비틀림 전단응력을 계산합니다.

```math
\tau_{\max}=\frac{T\,(D/2)}{J}=\frac{16TD}{\pi(D^4-d^4)},\quad J=\frac{\pi(D^4-d^4)}{32}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `torque` | 토크 | N·m | 필수 |  |
| `diameter` | 길이 | m | 필수 |  |
| `innerDiameter` | 길이 | m | 선택; 기본값 0 m |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `maximumShearStress` | 응력 | Pa |
| `polarMoment` | 단면 2차 모멘트 | m⁴ |

**가정**

- 원형 단면, 선형 탄성이며 단차·키홈 등 응력집중부에서 떨어진 위치입니다. 그런 위치에서는 응력집중계수를 곱하십시오.
- 중실축은 innerDiameter가 0입니다.

**적용 조건**

- 원형축, 선형 탄성
- 바깥 표면의 응력

**한계**

- 응력집중부는 포함하지 않음

**근거**

- 원형 단면의 탄성 비틀림, τ = T·c/J입니다.
- `SRC-UW-TORSION-01`: https://faculty.washington.edu/gmiller/WebMoM/MoMpdf/TorsionI.pdf, 14·16쪽
- 기준 테스트: `test_shaft_torsion_and_twist`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "shaft.torsional-stress.v1",
  "inputs": {
    "torque": "? N·m",
    "diameter": "? mm",
    "innerDiameter": "0 m  (optional; default 0 m)"
  }
}
```

</details>
