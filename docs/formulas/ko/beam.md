# 보

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../beam.md)

- [굽힘응력: 굽힘 모멘트와 단면계수 (σ = M/Z)](#beambending-stressv1)
- [외팔보 자유단 집중하중](#beamcantilever-end-loadv1)
- [외팔보 등분포하중](#beamcantilever-uniform-loadv1)
- [양단고정보 중앙 집중하중](#beamfixed-fixed-center-loadv1)
- [양단고정보 등분포하중](#beamfixed-fixed-uniform-loadv1)
- [일단고정·타단안내 보 끝단 집중하중](#beamfixed-guided-end-loadv1)
- [단순지지보 중앙 집중하중](#beamsimply-supported-center-loadv1)
- [단순지지보 임의 위치 집중하중](#beamsimply-supported-offset-loadv1)
- [단순지지보 등분포하중](#beamsimply-supported-uniform-loadv1)
- [보의 횡전단응력 (τ = VQ/Ib)](#beamtransverse-shear-stressv1)

<a id="beambending-stressv1"></a>
### 굽힘응력: 굽힘 모멘트와 단면계수 (σ = M/Z) (Bending stress from bending moment and section modulus)

`beam.bending-stress.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

굽힘 모멘트와 탄성 단면계수로 보 바깥 섬유의 최대 수직응력을 구하고, 항복강도를 주면 항복 안전율도 냅니다.

```math
\sigma=\frac{M}{Z}=\frac{Mc}{I},\quad n=\frac{S_y}{\sigma}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `bendingMoment` | 토크 | N·m | 필수 |  |
| `sectionModulus` | sectionModulus | m³(section) | 필수 |  |
| `yieldStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `bendingStress` | 응력 | Pa |
| `yieldSafetyFactor` | 비율 | – |

**가정**

- 선형 탄성의 곧은 보가 주축에 대해 순수 굽힘을 받는다고 보며, 응력은 바깥 섬유 값 M·c/I = M/Z입니다.
- 굽힘 모멘트는 보 공식의 maximumBendingMoment를, 단면계수는 같은 축의 값(sectionModulus, 약축은 sectionModulusWeak)을 씁니다.
- 전단응력, 축하중, 구멍·노치의 응력집중, 얇은 플랜지의 좌굴은 포함하지 않습니다.
- yieldStrength는 선택 입력입니다. 주면 yieldSafetyFactor = Sy/σ를 냅니다. 필요한 안전율은 용도에 맞게 따로 정합니다.

**적용 조건**

- 주축에 대해 굽힘을 받는 곧은 선형 탄성 보
- 바깥 섬유의 수직응력

**한계**

- 전단, 축하중, 응력집중은 포함하지 않음
- 얇은 플랜지는 항복 전에 좌굴할 수 있음

**근거**

- 바깥 섬유에서의 굽힘 공식 σ = M·y/I를 탄성 단면계수 Z = I/c로 쓴 식입니다.
- `SRC-MIT-311-BSTRESS-01`: https://web.mit.edu/course/3/3.11/www/modules/bstress.pdf, 4쪽, 식 (7), σx = −My/I
- 기준 테스트: `test_bending_stress`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "beam.bending-stress.v1",
  "inputs": {
    "bendingMoment": "? N·m",
    "sectionModulus": "? m³(section)",
    "yieldStrength": "? MPa  (optional)"
  }
}
```

</details>

<a id="beamcantilever-end-loadv1"></a>
### 외팔보 자유단 집중하중 (Cantilever beam, point load at the free end)

`beam.cantilever-end-load.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

자유단에 집중하중을 받는 외팔보의 고정단 반력·모멘트, 자유단 처짐·처짐각과 끝단 강성을 계산합니다.

```math
R=P,\quad M_{\max}=PL,\quad \delta_{\max}=\frac{PL^3}{3EI},\quad \theta_{\mathrm{free}}=\frac{PL^2}{2EI},\quad k=\frac{3EI}{L^3}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `load` | 힘 | N | 선택 |  |
| `length` | 길이 | m | 필수 |  |
| `elasticModulus` | 응력 | Pa | 선택 |  |
| `secondMoment` | 단면 2차 모멘트 | m⁴ | 선택 |  |
| `sectionModulus` | sectionModulus | m³(section) | 선택 |  |
| `yieldStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `maximumShear` | 힘 | N |
| `maximumBendingMoment` | 토크 | N·m |
| `maximumDeflection` | 길이 | m |
| `freeEndSlope` | 각도 | rad |
| `stiffnessAtLoad` | 직선 강성 | N/m |
| `maximumBendingStress` | 응력 | Pa |
| `yieldSafetyFactor` | 비율 | – |

**가정**

- EI가 일정한 균일 단면 보, 선형 탄성 재료, 미소 처짐을 가정합니다.
- 전단 변형은 무시합니다. 짧고 깊은 보(경간이 높이의 약 10배 미만)에서는 영향이 큽니다.
- 결과는 크기입니다. 자중은 하중에 더하지 않으면 포함되지 않습니다.
- 고정단은 회전과 이동이 전혀 없다고 봅니다. 실제 베이스 플레이트나 볼트 체결 발은 더 유연하므로 실제 처짐은 더 큽니다.
- sectionModulus Z와 yieldStrength Sy는 선택 입력입니다. Z를 주면 바깥 섬유의 maximumBendingStress = maximumBendingMoment / Z를, Sy도 주면 yieldSafetyFactor = Sy / σ를 구합니다. Z는 굽힘 축에 대한 값을 쓰십시오(단면 공식의 sectionModulus 또는 sectionModulusWeak).
- elasticModulus와 secondMoment는 함께 주는 선택 입력으로, 처짐·처짐각·강성에만 필요합니다. 없으면 반력, 전단력, 굽힘 모멘트(sectionModulus가 있으면 굽힘 응력도)는 그대로 계산하고 EI가 필요한 출력은 빠집니다.
- elasticModulus와 secondMoment를 주면 load는 선택 입력입니다. 없으면 하중과 무관한 stiffnessAtLoad만 계산하고, 하중이 필요한 전단력, 모멘트, 처짐, 처짐각, 굽힘 응력은 빠집니다.

**적용 조건**

- 균일 단면, 선형 탄성, 미소 처짐 보
- 정하중

**한계**

- 전단 변형, 지점 유연성, 자중은 포함하지 않음
- 실제 끝단 연결은 이상적인 핀·완전 고정보다 덜 이상적임

**근거**

- 탄성 외팔보의 닫힌 해이며, 끝단 강성은 P를 끝단 처짐으로 나눈 값입니다.
- `SRC-AWC-DA6-01`: https://web-media.awc.org/wp-content/uploads/2021/12/17210710/AWC-DA6-BeamFormulas-0710.pdf, 10쪽, 그림 13
- `SRC-MST-BEAM-01`: https://web.mst.edu/jthomas/classes/2210/formulas/mst_beam_table.pdf, 사례 19 (자유단 처짐각)
- 기준 테스트: `test_beam_stiffness_without_load`, `test_beam_with_load_unchanged`, `test_beam_moment_without_stiffness`, `test_beam_cases`, `test_cantilever_tip_stiffness_and_slope`, `test_gantry_frame_chain`, `test_beam_bending_stress_and_safety`, `test_beam_without_section_modulus_is_unchanged`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "beam.cantilever-end-load.v1",
  "inputs": {
    "load": "? N  (optional)",
    "length": "? mm",
    "elasticModulus": "? MPa  (optional)",
    "secondMoment": "? m⁴  (optional)",
    "sectionModulus": "? m³(section)  (optional)",
    "yieldStrength": "? MPa  (optional)"
  }
}
```

</details>

<a id="beamcantilever-uniform-loadv1"></a>
### 외팔보 등분포하중 (Cantilever beam, uniform load)

`beam.cantilever-uniform-load.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

전 길이에 등분포하중을 받는 외팔보의 고정단 반력·모멘트와 자유단 처짐·처짐각을 계산합니다.

```math
R=W,\quad M_{\max}=\frac{WL}{2},\quad \delta_{\max}=\frac{WL^3}{8EI},\quad \theta_{\mathrm{free}}=\frac{WL^2}{6EI},\quad W=wL
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `totalLoad` | 힘 | N | 선택 |  |
| `distributedLoad` | 직선 강성 | N/m | 선택 |  |
| `length` | 길이 | m | 필수 |  |
| `elasticModulus` | 응력 | Pa | 선택 |  |
| `secondMoment` | 단면 2차 모멘트 | m⁴ | 선택 |  |
| `sectionModulus` | sectionModulus | m³(section) | 선택 |  |
| `yieldStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `totalLoad` | 힘 | N |
| `maximumShear` | 힘 | N |
| `maximumBendingMoment` | 토크 | N·m |
| `maximumDeflection` | 길이 | m |
| `freeEndSlope` | 각도 | rad |
| `maximumBendingStress` | 응력 | Pa |
| `yieldSafetyFactor` | 비율 | – |

**가정**

- EI가 일정한 균일 단면 보, 선형 탄성 재료, 미소 처짐을 가정합니다.
- 전단 변형은 무시합니다. 짧고 깊은 보(경간이 높이의 약 10배 미만)에서는 영향이 큽니다.
- 결과는 크기입니다. 자중은 하중에 더하지 않으면 포함되지 않습니다.
- 하중은 전체 분포하중 W(totalLoad)나 단위 길이당 하중 w(distributedLoad, 예: N/m, kN/m) 중 하나로만 입력한다. W = w·L. maximumShear는 가장 큰 지점 반력과 같다.
- 고정단은 회전과 이동이 전혀 없다고 봅니다. 실제 바닥 고정부는 더 유연합니다.
- sectionModulus Z와 yieldStrength Sy는 선택 입력입니다. Z를 주면 바깥 섬유의 maximumBendingStress = maximumBendingMoment / Z를, Sy도 주면 yieldSafetyFactor = Sy / σ를 구합니다. Z는 굽힘 축에 대한 값을 쓰십시오(단면 공식의 sectionModulus 또는 sectionModulusWeak).
- elasticModulus와 secondMoment는 함께 주는 선택 입력으로, 처짐·처짐각·강성에만 필요합니다. 없으면 반력, 전단력, 굽힘 모멘트(sectionModulus가 있으면 굽힘 응력도)는 그대로 계산하고 EI가 필요한 출력은 빠집니다.

**적용 조건**

- 균일 단면, 선형 탄성, 미소 처짐 보
- 정하중

**한계**

- 전단 변형, 지점 유연성, 자중은 포함하지 않음
- 실제 끝단 연결은 이상적인 핀·완전 고정보다 덜 이상적임

**근거**

- 전체 하중 W = w·L로 쓴 탄성 외팔보의 닫힌 해입니다.
- `SRC-AWC-DA6-01`: https://web-media.awc.org/wp-content/uploads/2021/12/17210710/AWC-DA6-BeamFormulas-0710.pdf, 9쪽, 그림 12
- `SRC-MST-BEAM-01`: https://web.mst.edu/jthomas/classes/2210/formulas/mst_beam_table.pdf, 사례 28 (자유단 처짐각)
- 기준 테스트: `test_beam_cases`, `test_cantilever_from_load_per_length`, `test_beam_bending_stress_and_safety`, `test_beam_without_section_modulus_is_unchanged`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "beam.cantilever-uniform-load.v1",
  "inputs": {
    "totalLoad": "? N  (optional)",
    "distributedLoad": "? N/m  (optional)",
    "length": "? mm",
    "elasticModulus": "? MPa  (optional)",
    "secondMoment": "? m⁴  (optional)",
    "sectionModulus": "? m³(section)  (optional)",
    "yieldStrength": "? MPa  (optional)"
  }
}
```

</details>

<a id="beamfixed-fixed-center-loadv1"></a>
### 양단고정보 중앙 집중하중 (Fixed-fixed beam, point load at midspan)

`beam.fixed-fixed-center-load.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

중앙에 집중하중 하나를 받는 양단고정보의 반력, 끝단·중앙 모멘트, 중앙 처짐과 중앙 강성을 계산합니다.

```math
R=\frac{P}{2},\quad M_{\mathrm{end}}=M_{\mathrm{center}}=\frac{PL}{8},\quad \delta_{\max}=\frac{PL^3}{192EI},\quad k=\frac{192EI}{L^3}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `load` | 힘 | N | 선택 |  |
| `length` | 길이 | m | 필수 |  |
| `elasticModulus` | 응력 | Pa | 선택 |  |
| `secondMoment` | 단면 2차 모멘트 | m⁴ | 선택 |  |
| `sectionModulus` | sectionModulus | m³(section) | 선택 |  |
| `yieldStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `maximumShear` | 힘 | N |
| `maximumBendingMoment` | 토크 | N·m |
| `centerMoment` | 토크 | N·m |
| `maximumDeflection` | 길이 | m |
| `stiffnessAtLoad` | 직선 강성 | N/m |
| `maximumBendingStress` | 응력 | Pa |
| `yieldSafetyFactor` | 비율 | – |

**가정**

- EI가 일정한 균일 단면 보, 선형 탄성 재료, 미소 처짐을 가정합니다.
- 전단 변형은 무시합니다. 짧고 깊은 보(경간이 높이의 약 10배 미만)에서는 영향이 큽니다.
- 결과는 크기입니다. 자중은 하중에 더하지 않으면 포함되지 않습니다.
- 양 끝은 회전이 완전히 구속된다고 봅니다. 볼트·용접 끝단은 그만큼 강하지 않은 경우가 많으므로 결과를 처짐의 하한으로 보십시오.
- sectionModulus Z와 yieldStrength Sy는 선택 입력입니다. Z를 주면 바깥 섬유의 maximumBendingStress = maximumBendingMoment / Z를, Sy도 주면 yieldSafetyFactor = Sy / σ를 구합니다. Z는 굽힘 축에 대한 값을 쓰십시오(단면 공식의 sectionModulus 또는 sectionModulusWeak).
- elasticModulus와 secondMoment는 함께 주는 선택 입력으로, 처짐·처짐각·강성에만 필요합니다. 없으면 반력, 전단력, 굽힘 모멘트(sectionModulus가 있으면 굽힘 응력도)는 그대로 계산하고 EI가 필요한 출력은 빠집니다.
- elasticModulus와 secondMoment를 주면 load는 선택 입력입니다. 없으면 하중과 무관한 stiffnessAtLoad만 계산하고, 하중이 필요한 전단력, 모멘트, 처짐, 처짐각, 굽힘 응력은 빠집니다.

**적용 조건**

- 균일 단면, 선형 탄성, 미소 처짐 보
- 정하중

**한계**

- 전단 변형, 지점 유연성, 자중은 포함하지 않음
- 실제 끝단 연결은 이상적인 핀·완전 고정보다 덜 이상적임

**근거**

- 양단고정보의 탄성 닫힌 해이며, 강성은 P를 중앙 처짐으로 나눈 값입니다.
- `SRC-AWC-DA6-01`: https://web-media.awc.org/wp-content/uploads/2021/12/17210710/AWC-DA6-BeamFormulas-0710.pdf, 15쪽, 그림 24
- 기준 테스트: `test_beam_stiffness_without_load`, `test_beam_with_load_unchanged`, `test_beam_cases`, `test_beam_bending_stress_and_safety`, `test_beam_without_section_modulus_is_unchanged`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "beam.fixed-fixed-center-load.v1",
  "inputs": {
    "load": "? N  (optional)",
    "length": "? mm",
    "elasticModulus": "? MPa  (optional)",
    "secondMoment": "? m⁴  (optional)",
    "sectionModulus": "? m³(section)  (optional)",
    "yieldStrength": "? MPa  (optional)"
  }
}
```

</details>

<a id="beamfixed-fixed-uniform-loadv1"></a>
### 양단고정보 등분포하중 (Fixed-fixed beam, uniform load)

`beam.fixed-fixed-uniform-load.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

전 경간에 등분포하중을 받는 양단고정보의 반력, 끝단·중앙 모멘트와 중앙 처짐을 계산합니다.

```math
R=\frac{W}{2},\quad M_{\mathrm{end}}=\frac{WL}{12},\quad M_{\mathrm{center}}=\frac{WL}{24},\quad \delta_{\max}=\frac{WL^3}{384EI},\quad W=wL
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `totalLoad` | 힘 | N | 선택 |  |
| `distributedLoad` | 직선 강성 | N/m | 선택 |  |
| `length` | 길이 | m | 필수 |  |
| `elasticModulus` | 응력 | Pa | 선택 |  |
| `secondMoment` | 단면 2차 모멘트 | m⁴ | 선택 |  |
| `sectionModulus` | sectionModulus | m³(section) | 선택 |  |
| `yieldStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `totalLoad` | 힘 | N |
| `maximumShear` | 힘 | N |
| `maximumBendingMoment` | 토크 | N·m |
| `centerMoment` | 토크 | N·m |
| `maximumDeflection` | 길이 | m |
| `maximumBendingStress` | 응력 | Pa |
| `yieldSafetyFactor` | 비율 | – |

**가정**

- EI가 일정한 균일 단면 보, 선형 탄성 재료, 미소 처짐을 가정합니다.
- 전단 변형은 무시합니다. 짧고 깊은 보(경간이 높이의 약 10배 미만)에서는 영향이 큽니다.
- 결과는 크기입니다. 자중은 하중에 더하지 않으면 포함되지 않습니다.
- 하중은 전체 분포하중 W(totalLoad)나 단위 길이당 하중 w(distributedLoad, 예: N/m, kN/m) 중 하나로만 입력한다. W = w·L. maximumShear는 가장 큰 지점 반력과 같다.
- 양 끝은 회전이 완전히 구속된다고 봅니다. 실제 끝단 연결부는 더 유연합니다.
- sectionModulus Z와 yieldStrength Sy는 선택 입력입니다. Z를 주면 바깥 섬유의 maximumBendingStress = maximumBendingMoment / Z를, Sy도 주면 yieldSafetyFactor = Sy / σ를 구합니다. Z는 굽힘 축에 대한 값을 쓰십시오(단면 공식의 sectionModulus 또는 sectionModulusWeak).
- elasticModulus와 secondMoment는 함께 주는 선택 입력으로, 처짐·처짐각·강성에만 필요합니다. 없으면 반력, 전단력, 굽힘 모멘트(sectionModulus가 있으면 굽힘 응력도)는 그대로 계산하고 EI가 필요한 출력은 빠집니다.

**적용 조건**

- 균일 단면, 선형 탄성, 미소 처짐 보
- 정하중

**한계**

- 전단 변형, 지점 유연성, 자중은 포함하지 않음
- 실제 끝단 연결은 이상적인 핀·완전 고정보다 덜 이상적임

**근거**

- 전체 하중 W = w·L로 쓴 양단고정보의 탄성 닫힌 해입니다.
- `SRC-AWC-DA6-01`: https://web-media.awc.org/wp-content/uploads/2021/12/17210710/AWC-DA6-BeamFormulas-0710.pdf, 15쪽, 그림 23
- 기준 테스트: `test_beam_cases`, `test_beam_bending_stress_and_safety`, `test_beam_without_section_modulus_is_unchanged`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "beam.fixed-fixed-uniform-load.v1",
  "inputs": {
    "totalLoad": "? N  (optional)",
    "distributedLoad": "? N/m  (optional)",
    "length": "? mm",
    "elasticModulus": "? MPa  (optional)",
    "secondMoment": "? m⁴  (optional)",
    "sectionModulus": "? m³(section)  (optional)",
    "yieldStrength": "? MPa  (optional)"
  }
}
```

</details>

<a id="beamfixed-guided-end-loadv1"></a>
### 일단고정·타단안내 보 끝단 집중하중 (Beam fixed at one end and guided at the other, point load at the guided end)

`beam.fixed-guided-end-load.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

한쪽 끝은 고정되고 다른 끝은 이동만 하고 회전하지 않는 부재(강한 상부 보 아래의 기둥 등)의 모멘트, 횡변위와 횡강성을 계산합니다.

```math
R=P,\quad M_{\mathrm{fixed}}=M_{\mathrm{guided}}=\frac{PL}{2},\quad \delta_{\max}=\frac{PL^3}{12EI},\quad k=\frac{12EI}{L^3}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `load` | 힘 | N | 선택 |  |
| `length` | 길이 | m | 필수 |  |
| `elasticModulus` | 응력 | Pa | 선택 |  |
| `secondMoment` | 단면 2차 모멘트 | m⁴ | 선택 |  |
| `sectionModulus` | sectionModulus | m³(section) | 선택 |  |
| `yieldStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `maximumShear` | 힘 | N |
| `maximumBendingMoment` | 토크 | N·m |
| `maximumDeflection` | 길이 | m |
| `stiffnessAtLoad` | 직선 강성 | N/m |
| `maximumBendingStress` | 응력 | Pa |
| `yieldSafetyFactor` | 비율 | – |

**가정**

- EI가 일정한 균일 단면 보, 선형 탄성 재료, 미소 처짐을 가정합니다.
- 전단 변형은 무시합니다. 짧고 깊은 보(경간이 높이의 약 10배 미만)에서는 영향이 큽니다.
- 결과는 크기입니다. 자중은 하중에 더하지 않으면 포함되지 않습니다.
- 안내단은 자유롭게 이동하지만 회전하지 않습니다. 상부 보 아래 기둥이라면 상부 보가 강체라고 가정한 것이며, 상부 보가 유연하면 이 경우와 외팔보 사이의 값이 됩니다.
- 같은 기둥 여러 개가 하나의 강한 상부 보를 공유하면 횡강성은 더해집니다: n·12EI/L³.
- sectionModulus Z와 yieldStrength Sy는 선택 입력입니다. Z를 주면 바깥 섬유의 maximumBendingStress = maximumBendingMoment / Z를, Sy도 주면 yieldSafetyFactor = Sy / σ를 구합니다. Z는 굽힘 축에 대한 값을 쓰십시오(단면 공식의 sectionModulus 또는 sectionModulusWeak).
- elasticModulus와 secondMoment는 함께 주는 선택 입력으로, 처짐·처짐각·강성에만 필요합니다. 없으면 반력, 전단력, 굽힘 모멘트(sectionModulus가 있으면 굽힘 응력도)는 그대로 계산하고 EI가 필요한 출력은 빠집니다.
- elasticModulus와 secondMoment를 주면 load는 선택 입력입니다. 없으면 하중과 무관한 stiffnessAtLoad만 계산하고, 하중이 필요한 전단력, 모멘트, 처짐, 처짐각, 굽힘 응력은 빠집니다.

**적용 조건**

- 균일 단면, 선형 탄성, 미소 처짐 보
- 정하중
- 안내단의 회전이 완전히 구속됨(강체 상부 보)

**한계**

- 전단 변형, 지점 유연성, 자중은 포함하지 않음
- 실제 끝단 연결은 이상적인 핀·완전 고정보다 덜 이상적임

**근거**

- 양단고정보 중앙 집중하중 사례에서 대칭으로 유도했습니다. 2P를 받는 경간 2L 보의 절반은 한 끝이 고정되고 중앙에서 안내되는 길이 L, 하중 P의 부재입니다. 따라서 δ = 2P(2L)³/(192EI) = PL³/(12EI), M = 2P·2L/8 = PL/2입니다.
- `SRC-AWC-DA6-01`: https://web-media.awc.org/wp-content/uploads/2021/12/17210710/AWC-DA6-BeamFormulas-0710.pdf, 15쪽, 그림 24, 대칭으로 유도
- 기준 테스트: `test_beam_stiffness_without_load`, `test_beam_with_load_unchanged`, `test_beam_cases`, `test_beam_bending_stress_and_safety`, `test_beam_without_section_modulus_is_unchanged`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "beam.fixed-guided-end-load.v1",
  "inputs": {
    "load": "? N  (optional)",
    "length": "? mm",
    "elasticModulus": "? MPa  (optional)",
    "secondMoment": "? m⁴  (optional)",
    "sectionModulus": "? m³(section)  (optional)",
    "yieldStrength": "? MPa  (optional)"
  }
}
```

</details>

<a id="beamsimply-supported-center-loadv1"></a>
### 단순지지보 중앙 집중하중 (Simply supported beam, point load at midspan)

`beam.simply-supported-center-load.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

중앙에 집중하중 하나를 받는 단순지지보의 반력, 최대 모멘트, 중앙 처짐, 끝단 처짐각과 중앙 강성을 계산합니다.

```math
R=\frac{P}{2},\quad M_{\max}=\frac{PL}{4},\quad \delta_{\max}=\frac{PL^3}{48EI},\quad \theta_{\mathrm{end}}=\frac{PL^2}{16EI},\quad k=\frac{48EI}{L^3}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `load` | 힘 | N | 선택 |  |
| `length` | 길이 | m | 필수 |  |
| `elasticModulus` | 응력 | Pa | 선택 |  |
| `secondMoment` | 단면 2차 모멘트 | m⁴ | 선택 |  |
| `sectionModulus` | sectionModulus | m³(section) | 선택 |  |
| `yieldStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `maximumShear` | 힘 | N |
| `maximumBendingMoment` | 토크 | N·m |
| `maximumDeflection` | 길이 | m |
| `endSlope` | 각도 | rad |
| `stiffnessAtLoad` | 직선 강성 | N/m |
| `maximumBendingStress` | 응력 | Pa |
| `yieldSafetyFactor` | 비율 | – |

**가정**

- EI가 일정한 균일 단면 보, 선형 탄성 재료, 미소 처짐을 가정합니다.
- 전단 변형은 무시합니다. 짧고 깊은 보(경간이 높이의 약 10배 미만)에서는 영향이 큽니다.
- 결과는 크기입니다. 자중은 하중에 더하지 않으면 포함되지 않습니다.
- 두 지점은 핀 지지(회전 자유)이고 하중은 정확히 L/2에 작용합니다.
- sectionModulus Z와 yieldStrength Sy는 선택 입력입니다. Z를 주면 바깥 섬유의 maximumBendingStress = maximumBendingMoment / Z를, Sy도 주면 yieldSafetyFactor = Sy / σ를 구합니다. Z는 굽힘 축에 대한 값을 쓰십시오(단면 공식의 sectionModulus 또는 sectionModulusWeak).
- elasticModulus와 secondMoment는 함께 주는 선택 입력으로, 처짐·처짐각·강성에만 필요합니다. 없으면 반력, 전단력, 굽힘 모멘트(sectionModulus가 있으면 굽힘 응력도)는 그대로 계산하고 EI가 필요한 출력은 빠집니다.
- elasticModulus와 secondMoment를 주면 load는 선택 입력입니다. 없으면 하중과 무관한 stiffnessAtLoad만 계산하고, 하중이 필요한 전단력, 모멘트, 처짐, 처짐각, 굽힘 응력은 빠집니다.

**적용 조건**

- 균일 단면, 선형 탄성, 미소 처짐 보
- 정하중

**한계**

- 전단 변형, 지점 유연성, 자중은 포함하지 않음
- 실제 끝단 연결은 이상적인 핀·완전 고정보다 덜 이상적임

**근거**

- 탄성 보의 닫힌 해이며, 하중점 강성은 P를 중앙 처짐으로 나눈 값입니다.
- `SRC-AWC-DA6-01`: https://web-media.awc.org/wp-content/uploads/2021/12/17210710/AWC-DA6-BeamFormulas-0710.pdf, 7쪽, 그림 7
- `SRC-MST-BEAM-01`: https://web.mst.edu/jthomas/classes/2210/formulas/mst_beam_table.pdf, 1쪽, 사례 1 (끝단 처짐각)
- 기준 테스트: `test_beam_stiffness_without_load`, `test_beam_with_load_unchanged`, `test_beam_moment_without_stiffness`, `test_beam_cases`, `test_offset_load_reduces_to_center_load_and_finds_peak_in_long_segment`, `test_beam_bending_stress_and_safety`, `test_beam_without_section_modulus_is_unchanged`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "beam.simply-supported-center-load.v1",
  "inputs": {
    "load": "? N  (optional)",
    "length": "? mm",
    "elasticModulus": "? MPa  (optional)",
    "secondMoment": "? m⁴  (optional)",
    "sectionModulus": "? m³(section)  (optional)",
    "yieldStrength": "? MPa  (optional)"
  }
}
```

</details>

<a id="beamsimply-supported-offset-loadv1"></a>
### 단순지지보 임의 위치 집중하중 (Simply supported beam, point load at any position)

`beam.simply-supported-offset-load.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

경간 임의 위치에 집중하중 하나를 받는 단순지지보의 반력, 최대 모멘트, 하중점 처짐, 최대 처짐과 그 위치를 계산합니다.

```math
R_1=\frac{Pb}{L},\ R_2=\frac{Pa}{L},\ M_{\max}=\frac{Pab}{L},\ \delta_P=\frac{Pa^2b^2}{3EIL},\ \delta_{\max}=\frac{Pab(a+2b)\sqrt{3a(a+2b)}}{27EIL}\ (a\ge b),\ x=\sqrt{\frac{a(a+2b)}{3}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `load` | 힘 | N | 필수 |  |
| `length` | 길이 | m | 필수 |  |
| `loadPosition` | 길이 | m | 필수 |  |
| `elasticModulus` | 응력 | Pa | 선택 |  |
| `secondMoment` | 단면 2차 모멘트 | m⁴ | 선택 |  |
| `sectionModulus` | sectionModulus | m³(section) | 선택 |  |
| `yieldStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `leftReaction` | 힘 | N |
| `rightReaction` | 힘 | N |
| `maximumShear` | 힘 | N |
| `maximumBendingMoment` | 토크 | N·m |
| `deflectionAtLoad` | 길이 | m |
| `maximumDeflection` | 길이 | m |
| `maximumDeflectionPosition` | 길이 | m |
| `maximumBendingStress` | 응력 | Pa |
| `yieldSafetyFactor` | 비율 | – |

**가정**

- EI가 일정한 균일 단면 보, 선형 탄성 재료, 미소 처짐을 가정합니다.
- 전단 변형은 무시합니다. 짧고 깊은 보(경간이 높이의 약 10배 미만)에서는 영향이 큽니다.
- 결과는 크기입니다. 자중은 하중에 더하지 않으면 포함되지 않습니다.
- loadPosition a는 왼쪽 지점에서 잰 거리이고 b = L − a입니다. 최대 처짐 식은 a ≥ b 기준이며, a < b이면 보를 좌우 반전해 계산하고 위치는 항상 왼쪽 지점에서 잰 값으로 보고합니다.
- sectionModulus Z와 yieldStrength Sy는 선택 입력입니다. Z를 주면 바깥 섬유의 maximumBendingStress = maximumBendingMoment / Z를, Sy도 주면 yieldSafetyFactor = Sy / σ를 구합니다. Z는 굽힘 축에 대한 값을 쓰십시오(단면 공식의 sectionModulus 또는 sectionModulusWeak).
- elasticModulus와 secondMoment는 함께 주는 선택 입력으로, 처짐·처짐각·강성에만 필요합니다. 없으면 반력, 전단력, 굽힘 모멘트(sectionModulus가 있으면 굽힘 응력도)는 그대로 계산하고 EI가 필요한 출력은 빠집니다.

**적용 조건**

- 균일 단면, 선형 탄성, 미소 처짐 보
- 정하중

**한계**

- 전단 변형, 지점 유연성, 자중은 포함하지 않음
- 실제 끝단 연결은 이상적인 핀·완전 고정보다 덜 이상적임

**근거**

- 임의 위치 집중하중에 대한 탄성 보의 닫힌 해이며, 하중이 오른쪽 지점에 더 가까우면 보를 좌우 반전해 계산합니다.
- `SRC-AWC-DA6-01`: https://web-media.awc.org/wp-content/uploads/2021/12/17210710/AWC-DA6-BeamFormulas-0710.pdf, 7쪽, 그림 8
- `SRC-MST-BEAM-01`: https://web.mst.edu/jthomas/classes/2210/formulas/mst_beam_table.pdf, 사례 4·5
- 기준 테스트: `test_beam_moment_without_stiffness`, `test_offset_load_reduces_to_center_load_and_finds_peak_in_long_segment`, `test_beam_bending_stress_and_safety`, `test_beam_without_section_modulus_is_unchanged`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "beam.simply-supported-offset-load.v1",
  "inputs": {
    "load": "? N",
    "length": "? mm",
    "loadPosition": "? mm",
    "elasticModulus": "? MPa  (optional)",
    "secondMoment": "? m⁴  (optional)",
    "sectionModulus": "? m³(section)  (optional)",
    "yieldStrength": "? MPa  (optional)"
  }
}
```

</details>

<a id="beamsimply-supported-uniform-loadv1"></a>
### 단순지지보 등분포하중 (Simply supported beam, uniform load)

`beam.simply-supported-uniform-load.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

전 경간에 등분포하중을 받는 단순지지보의 반력, 최대 모멘트, 중앙 처짐과 끝단 처짐각을 계산합니다.

```math
R=\frac{W}{2},\quad M_{\max}=\frac{WL}{8},\quad \delta_{\max}=\frac{5WL^3}{384EI},\quad \theta_{\mathrm{end}}=\frac{WL^2}{24EI},\quad W=wL
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `totalLoad` | 힘 | N | 선택 |  |
| `distributedLoad` | 직선 강성 | N/m | 선택 |  |
| `length` | 길이 | m | 필수 |  |
| `elasticModulus` | 응력 | Pa | 선택 |  |
| `secondMoment` | 단면 2차 모멘트 | m⁴ | 선택 |  |
| `sectionModulus` | sectionModulus | m³(section) | 선택 |  |
| `yieldStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `totalLoad` | 힘 | N |
| `maximumShear` | 힘 | N |
| `maximumBendingMoment` | 토크 | N·m |
| `maximumDeflection` | 길이 | m |
| `endSlope` | 각도 | rad |
| `maximumBendingStress` | 응력 | Pa |
| `yieldSafetyFactor` | 비율 | – |

**가정**

- EI가 일정한 균일 단면 보, 선형 탄성 재료, 미소 처짐을 가정합니다.
- 전단 변형은 무시합니다. 짧고 깊은 보(경간이 높이의 약 10배 미만)에서는 영향이 큽니다.
- 결과는 크기입니다. 자중은 하중에 더하지 않으면 포함되지 않습니다.
- 하중은 전체 분포하중 W(totalLoad)나 단위 길이당 하중 w(distributedLoad, 예: N/m, kN/m) 중 하나로만 입력한다. W = w·L. maximumShear는 가장 큰 지점 반력과 같다.
- sectionModulus Z와 yieldStrength Sy는 선택 입력입니다. Z를 주면 바깥 섬유의 maximumBendingStress = maximumBendingMoment / Z를, Sy도 주면 yieldSafetyFactor = Sy / σ를 구합니다. Z는 굽힘 축에 대한 값을 쓰십시오(단면 공식의 sectionModulus 또는 sectionModulusWeak).
- elasticModulus와 secondMoment는 함께 주는 선택 입력으로, 처짐·처짐각·강성에만 필요합니다. 없으면 반력, 전단력, 굽힘 모멘트(sectionModulus가 있으면 굽힘 응력도)는 그대로 계산하고 EI가 필요한 출력은 빠집니다.

**적용 조건**

- 균일 단면, 선형 탄성, 미소 처짐 보
- 정하중

**한계**

- 전단 변형, 지점 유연성, 자중은 포함하지 않음
- 실제 끝단 연결은 이상적인 핀·완전 고정보다 덜 이상적임

**근거**

- 전체 하중 W = w·L로 쓴 탄성 보의 닫힌 해입니다.
- `SRC-AWC-DA6-01`: https://web-media.awc.org/wp-content/uploads/2021/12/17210710/AWC-DA6-BeamFormulas-0710.pdf, 4쪽, 그림 1
- `SRC-MST-BEAM-01`: https://web.mst.edu/jthomas/classes/2210/formulas/mst_beam_table.pdf, 사례 10 (끝단 처짐각)
- 기준 테스트: `test_beam_cases`, `test_simply_supported_beam_from_load_per_length`, `test_uniform_beam_needs_exactly_one_load`, `test_beam_bending_stress_and_safety`, `test_beam_without_section_modulus_is_unchanged`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "beam.simply-supported-uniform-load.v1",
  "inputs": {
    "totalLoad": "? N  (optional)",
    "distributedLoad": "? N/m  (optional)",
    "length": "? mm",
    "elasticModulus": "? MPa  (optional)",
    "secondMoment": "? m⁴  (optional)",
    "sectionModulus": "? m³(section)  (optional)",
    "yieldStrength": "? MPa  (optional)"
  }
}
```

</details>

<a id="beamtransverse-shear-stressv1"></a>
### 보의 횡전단응력 (τ = VQ/Ib) (Transverse shear stress in beams (VQ/Ib))

`beam.transverse-shear-stress.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

보에 작용하는 횡전단력에 의한 전단응력: 직사각형(3V/2A), 중실 원형(4V/3A), 얇은 원형관(2V/A), 얇은 웨브 I형보(V/A_web)의 중립축 최댓값, 또는 Q, I, b로 임의 높이의 τ = VQ/(Ib)를 구하고, 평균 V/A와 전단 항복에 대한 안전율(선택)도 줍니다.

```math
\tau=\frac{VQ}{Ib},\quad \tau_{\max}=\frac{3V}{2A}\ (\text{rect}),\ \frac{4V}{3A}\ (\text{round}),\ \frac{2V}{A}\ (\text{tube}),\ \frac{V}{A_{web}}\ (\text{I})
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `shearForce` | 힘 | N | 필수 |  |
| `section` | 텍스트 | – | 필수 | `rectangle`, `solid-round`, `thin-wall-tube`, `i-beam-web`, `general` |
| `width` | 길이 | m | 선택 |  |
| `height` | 길이 | m | 선택 |  |
| `diameter` | 길이 | m | 선택 |  |
| `outerDiameter` | 길이 | m | 선택 |  |
| `wallThickness` | 길이 | m | 선택 |  |
| `webArea` | 면적 | m² | 선택 |  |
| `webThickness` | 길이 | m | 선택 |  |
| `webHeight` | 길이 | m | 선택 |  |
| `firstMomentOfArea` | sectionModulus | m³(section) | 선택 |  |
| `secondMoment` | 단면 2차 모멘트 | m⁴ | 선택 |  |
| `widthAtLevel` | 길이 | m | 선택 |  |
| `distanceFromNeutralAxis` | 길이 | m | 선택 |  |
| `yieldStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `maximumShearStress` | 응력 | Pa |
| `shearStress` | 응력 | Pa |
| `crossSectionArea` | 면적 | m² |
| `averageShearStress` | 응력 | Pa |
| `webArea` | 면적 | m² |
| `shearStressAtLevel` | 응력 | Pa |
| `shearYieldStrength` | 응력 | Pa |
| `safetyFactor` | 비율 | – |

**가정**

- section으로 단면을 고릅니다: rectangle(width, height), solid-round(diameter), thin-wall-tube(outerDiameter, wallThickness), i-beam-web(webArea, 또는 webThickness와 webHeight), general(그 높이 바깥 면적의 단면 1차 모멘트 firstMomentOfArea Q, 전체 단면의 secondMoment I, 그 높이의 폭 widthAtLevel b).
- 최댓값은 굽힘응력이 0인 중립축에서 생기며, 최외곽 섬유에서는 횡전단응력이 0입니다. distanceFromNeutralAxis를 주면 직사각형이나 중실 원형의 그 높이에서의 τ를 줍니다.
- 전단응력은 폭 방향으로 균일하다고 봅니다. 원형관 값은 얇은 벽에 대한 것이고, I형보 값 V/A_web는 흔히 쓰는 얇은 웨브 근사입니다.
- 횡전단응력은 주로 짧고 깊은 보(스팬/높이 약 10 미만)와 얇은 웨브에서 중요합니다. 같은 점의 굽힘응력과 합성하려면 structure.principal-stresses.v1을 쓰십시오.
- yieldStrength(선택)를 주면 전단 항복강도 Ssy = 0.577·Sy(변형에너지설)와 안전율 Ssy/τ를 줍니다.

**적용 조건**

- 전단력을 받으며 선형 탄성 굽힘을 하는 곧은 균일 단면 보

**한계**

- 전단응력은 폭 b에 걸쳐 균일하다고 보며, I형보 값은 얇은 웨브 근사입니다
- 같은 점의 굽힘응력과 비틀림 전단은 더하지 않습니다

**근거**

- 횡전단응력 τ = V·Q/(I·b)와 표 3–1의 중립축 최댓값(직사각형 3V/(2A), 중실 원형 4V/(3A), 얇은 원형관 2V/A, 얇은 웨브 I형보 V/A_web)을 구하며, 직사각형과 원형의 분포 τ(y)도 같은 Q에서 얻습니다. 예제 3–9(40 kN을 받는 50 mm 핀에서 27.2 MPa)와 예제 3–10(I형보 중립축 828 psi, 플랜지 52.2 psi)을 재현합니다.
- `SRC-SHIGLEY-MED-2024-01`: R. G. Budynas, J. K. Nisbett, Shigley's Mechanical Engineering Design, 2024 release (McGraw Hill), 3–11절, 식 (3–33), (3–34), 표 3–1, 예제 3–9, 3–10, 118–125쪽
- 기준 테스트: `test_transverse_shear_shigley_examples_3_9_and_3_10`, `test_transverse_shear_rectangle_tube_and_web`, `test_transverse_shear_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "beam.transverse-shear-stress.v1",
  "inputs": {
    "shearForce": "? N",
    "section": "rectangle | solid-round | thin-wall-tube | i-beam-web | general",
    "width": "? mm  (optional)",
    "height": "? mm  (optional)",
    "diameter": "? mm  (optional)",
    "outerDiameter": "? mm  (optional)",
    "wallThickness": "? mm  (optional)",
    "webArea": "? m²  (optional)",
    "webThickness": "? mm  (optional)",
    "webHeight": "? mm  (optional)",
    "firstMomentOfArea": "? m³(section)  (optional)",
    "secondMoment": "? m⁴  (optional)",
    "widthAtLevel": "? mm  (optional)",
    "distanceFromNeutralAxis": "? mm  (optional)",
    "yieldStrength": "? MPa  (optional)"
  }
}
```

</details>
