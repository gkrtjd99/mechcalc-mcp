# 축 설계

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../shaft.md)

- [축 비틀림각과 비틀림 강성](#shaftangle-of-twistv1)
- [축 조합응력 (굽힘·비틀림·축력, von Mises)](#shaftcombined-stressv1)
- [피로하중 축 최소 지름 (DE-Goodman)](#shaftfatigue-minimum-diameterv1)
- [집중질량을 단 축의 1차 위험속도 (레일리·던커리)](#shaftlumped-mass-critical-speedv1)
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
| `torque` | 토크 | N·m | 선택 |  |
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
- torque는 선택 입력입니다. 없으면 토크와 무관한 torsionalStiffness만 계산하고, twistAngle은 빠집니다.

**적용 조건**

- 길이 방향으로 토크가 일정한 균일 원형축

**한계**

- 단차축은 구간별 합산이 필요함

**근거**

- 단면이 일정한 원형축의 탄성 비틀림각, φ = T·L/(J·G)입니다.
- `SRC-UW-TORSION-01`: https://faculty.washington.edu/gmiller/WebMoM/MoMpdf/TorsionII.pdf, 3쪽
- 기준 테스트: `test_shaft_torsional_stiffness_without_torque`, `test_shaft_twist_with_torque`, `test_shaft_torsion_and_twist`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "shaft.angle-of-twist.v1",
  "inputs": {
    "torque": "? N·m  (optional)",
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

<a id="shaftlumped-mass-critical-speedv1"></a>
### 집중질량을 단 축의 1차 위험속도 (레일리·던커리) (First critical speed of a shaft with lumped masses (Rayleigh, Dunkerley))

`shaft.lumped-mass-critical-speed.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

두 베어링 사이에 기어, 풀리, 로터를 최대 6개 단 축의 1차 위험속도: 균일 단순지지 축의 영향계수 또는 사용자가 준 처짐으로 레일리 추정값(높은 쪽)과 던커리 추정값(낮은 쪽)을 구하고, 축 자체의 위험속도를 던커리에 더하며, 운전 속도의 2배와 비교합니다.

```math
\omega_1=\sqrt{\frac{g\sum w_i y_i}{\sum w_i y_i^2}},\quad \frac{1}{\omega_1^2}\approx\frac{1}{\omega_s^2}+\sum\frac{1}{\omega_{ii}^2},\ \omega_{ii}^2=\frac{g}{w_i\delta_{ii}},\quad \omega_s=\left(\frac{\pi}{l}\right)^2\sqrt{\frac{EI}{\rho A}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `span` | 길이 | m | 선택 |  |
| `youngsModulus` | 응력 | Pa | 선택 |  |
| `shaftDiameter` | 길이 | m | 선택 |  |
| `secondMoment` | 단면 2차 모멘트 | m⁴ | 선택 |  |
| `crossSectionArea` | 면적 | m² | 선택 |  |
| `shaftDensity` | 밀도 | kg/m³ | 선택 |  |
| `mass1` | 질량 | kg | 필수 |  |
| `position1` | 길이 | m | 선택 |  |
| `staticDeflection1` | 길이 | m | 선택 |  |
| `selfDeflection1` | 길이 | m | 선택 |  |
| `mass2` | 질량 | kg | 선택 |  |
| `position2` | 길이 | m | 선택 |  |
| `staticDeflection2` | 길이 | m | 선택 |  |
| `selfDeflection2` | 길이 | m | 선택 |  |
| `mass3` | 질량 | kg | 선택 |  |
| `position3` | 길이 | m | 선택 |  |
| `staticDeflection3` | 길이 | m | 선택 |  |
| `selfDeflection3` | 길이 | m | 선택 |  |
| `mass4` | 질량 | kg | 선택 |  |
| `position4` | 길이 | m | 선택 |  |
| `staticDeflection4` | 길이 | m | 선택 |  |
| `selfDeflection4` | 길이 | m | 선택 |  |
| `mass5` | 질량 | kg | 선택 |  |
| `position5` | 길이 | m | 선택 |  |
| `staticDeflection5` | 길이 | m | 선택 |  |
| `selfDeflection5` | 길이 | m | 선택 |  |
| `mass6` | 질량 | kg | 선택 |  |
| `position6` | 길이 | m | 선택 |  |
| `staticDeflection6` | 길이 | m | 선택 |  |
| `selfDeflection6` | 길이 | m | 선택 |  |
| `operatingSpeed` | 각속도 | rad/s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `rayleighCriticalSpeed` | 각속도 | rad/s |
| `dunkerleyCriticalSpeed` | 각속도 | rad/s |
| `shaftCriticalSpeed` | 각속도 | rad/s |
| `dunkerleyWithShaftCriticalSpeed` | 각속도 | rad/s |
| `deflectionAtMass1` | 길이 | m |
| `deflectionAtMass2` | 길이 | m |
| `deflectionAtMass3` | 길이 | m |
| `deflectionAtMass4` | 길이 | m |
| `deflectionAtMass5` | 길이 | m |
| `deflectionAtMass6` | 길이 | m |
| `criticalToOperatingRatio` | 비율 | – |
| `speedVerdict` | 텍스트 | – |

**가정**

- 축은 span만큼 떨어진 두 강체 베어링에 단순지지되며, mass1 … mass6은 축에 단 질량입니다(무게가 lbf로 주어지면 질량을 lb로 주십시오).
- 균일 축: span, youngsModulus, shaftDiameter(중실) 또는 secondMoment, position1 …(왼쪽 베어링에서 각 질량까지 거리, 스팬 안)을 줍니다. 무게에 의한 처짐은 식 (7–24)의 영향계수 δij로 구합니다.
- 계단 축 등 균일하지 않은 축: 대신 staticDeflection1 …(모든 무게가 작용할 때 각 질량 위치의 처짐, 보 계산이나 FEA 결과)을 주면 레일리 추정값을, selfDeflection1 …(각 질량 자신의 무게만 작용할 때 그 위치의 처짐)을 주면 던커리 추정값을 구합니다.
- 레일리 추정값은 실제 1차 위험속도보다 높고 던커리 추정값은 낮으며, 실제 값은 그 사이에 있습니다. shaftDensity(균일 축일 때)를 주면 축 자체의 질량을 위험속도 (π/l)²·√(EI/(ρA))로 던커리에 더합니다. 레일리에서는 축을 집중질량으로 나누어 넣지 않는 한 축 질량을 빼고 계산합니다.
- operatingSpeed(선택)를 주면 낮은 쪽 추정값과 운전 속도의 비를 주고, 그 비가 2 이상이면(출처가 말하는 설계 여유) speedVerdict 'sufficient'를 줍니다.
- 돌출(오버행) 질량, 베어링과 하우징의 유연성, 자이로 효과, 비틀림 위험속도는 다루지 않습니다. 볼스크류는 ballscrew.critical-speed-full.v1을 쓰십시오.

**적용 조건**

- 기어, 풀리, 로터, 척을 달고 두 베어링 사이에 있는 축과 롤러

**한계**

- 단순지지, 강체 베어링이며, 돌출 질량과 베어링 강성은 다루지 않습니다
- 영향계수는 균일 축에 대한 것이며, 계단 축은 처짐을 직접 주십시오
- 자이로 효과와 고차 모드는 고려하지 않습니다

**근거**

- 집중질량을 단 단순지지 축의 1차 위험속도: 레일리 ω² = g·Σwy/Σwy²(상한)와 던커리 1/ω² ≈ Σ 1/ωii²(하한)를 구하며, 처짐은 균일 축의 영향계수(식 7–24) 또는 사용자가 준 값을 쓰고, 축 자체의 위험속도 (π/l)²·√(EI/(ρA))를 식 (7–34)처럼 던커리에 더합니다. 예제 7–5를 재현합니다: δ11 = 2.061·10⁻⁴, δ22 = 3.534·10⁻⁴, δ12 = 2.224·10⁻⁴ in/lbf, 레일리 124.8 rad/s(1192 rev/min), 던커리 120.3 rad/s(1149 rev/min), 축 단독 520.4 rad/s, 축을 포함한 던커리 117.3 rad/s.
- `SRC-SHIGLEY-MED-2024-01`: R. G. Budynas, J. K. Nisbett, Shigley's Mechanical Engineering Design, 2024 release (McGraw Hill), 7–6절, 식 (7–22)~(7–25), (7–32), (7–34), 예제 7–5, 407–412쪽
- 기준 테스트: `test_critical_speed_shigley_example_7_5`, `test_critical_speed_from_static_deflections`, `test_critical_speed_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "shaft.lumped-mass-critical-speed.v1",
  "inputs": {
    "span": "? mm  (optional)",
    "youngsModulus": "? MPa  (optional)",
    "shaftDiameter": "? mm  (optional)",
    "secondMoment": "? m⁴  (optional)",
    "crossSectionArea": "? m²  (optional)",
    "shaftDensity": "? kg/m³  (optional)",
    "mass1": "? kg",
    "position1": "? mm  (optional)",
    "staticDeflection1": "? mm  (optional)",
    "selfDeflection1": "? mm  (optional)",
    "mass2": "? kg  (optional)",
    "position2": "? mm  (optional)",
    "staticDeflection2": "? mm  (optional)",
    "selfDeflection2": "? mm  (optional)",
    "mass3": "? kg  (optional)",
    "position3": "? mm  (optional)",
    "staticDeflection3": "? mm  (optional)",
    "selfDeflection3": "? mm  (optional)",
    "mass4": "? kg  (optional)",
    "position4": "? mm  (optional)",
    "staticDeflection4": "? mm  (optional)",
    "selfDeflection4": "? mm  (optional)",
    "mass5": "? kg  (optional)",
    "position5": "? mm  (optional)",
    "staticDeflection5": "? mm  (optional)",
    "selfDeflection5": "? mm  (optional)",
    "mass6": "? kg  (optional)",
    "position6": "? mm  (optional)",
    "staticDeflection6": "? mm  (optional)",
    "selfDeflection6": "? mm  (optional)",
    "operatingSpeed": "? rpm  (optional)"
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
