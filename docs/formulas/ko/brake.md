# 브레이크

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../brake.md)

- [밴드 브레이크 장력·밴드 폭·두께](#brakeband-brakev1)
- [밴드 브레이크 레버 조작력과 자립 조건](#brakeband-lever-forcev1)
- [블록(슈) 브레이크 레버 조작력·자립 조건](#brakeshort-shoev1)
- [브레이크·클러치 1회 작동 흡수 에너지와 온도 상승](#brakeslip-energy-temperature-risev1)

<a id="brakeband-brakev1"></a>
### 밴드 브레이크 장력·밴드 폭·두께 (Band brake tensions, band width and thickness)

`brake.band-brake.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

요구 제동 토크에 대한 긴장측·이완측 밴드 장력을 장력비 T1/T2 = e^(fθ)로 구하고, 최대 라이닝 압력이 허용값을 넘지 않는 최소 밴드 폭과, 허용 응력을 주면 밴드 두께를 구합니다.

```math
\frac{T_1}{T_2}=e^{f\theta},\quad T_b=(T_1-T_2)\frac{D}{2}=T_1\left(1-e^{-f\theta}\right)\frac{D}{2},\quad p_{\max}=\frac{2T_1}{bD},\quad b=\frac{2T_1}{D\,p_a},\quad t=\frac{T_1}{b\,\sigma_a}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `brakingTorque` | 토크 | N·m | 필수 |  |
| `drumDiameter` | 길이 | m | 필수 |  |
| `wrapAngle` | 각도 | rad | 필수 |  |
| `frictionCoefficient` | 비율 | – | 필수 |  |
| `allowableLiningPressure` | 응력 | Pa | 선택 |  |
| `allowableBandStress` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `tightSideTension` | 힘 | N |
| `slackSideTension` | 힘 | N |
| `tensionRatio` | 비율 | – |
| `minimumBandWidth` | 길이 | m |
| `minimumBandThickness` | 길이 | m |

**가정**

- 연속 라이닝을 붙인 유연한 밴드가 지름 D인 드럼에 감김각 θ만큼 감겨 있습니다. 밴드 자체의 굽힘 강성과 원심력 영향은 무시하며, 마찰계수는 미끄럼 상태의 값입니다.
- 최대 라이닝 압력은 긴장측 끝에 생기며 2·T1/(b·D)입니다. minimumBandWidth는 이 최댓값이 allowableLiningPressure와 같아지는 밴드 폭입니다.
- allowableBandStress는 선택 입력입니다. 주면 그 폭의 평강 밴드에 대해 minimumBandThickness = T1/(b·σa)를 구합니다. 밴드 끝의 리벳·핀 구멍은 빼지 않습니다.
- allowableLiningPressure는 선택 입력입니다. 없으면 밴드 장력만 계산하고 minimumBandWidth와 minimumBandThickness는 빠집니다.
- 레버 조작력과 자립 조건은 brake.band-lever-force.v1에서, 1회 제동 발열은 brake.slip-energy-temperature-rise.v1에서 확인합니다.
- 블록을 따로 붙인 블록 밴드 브레이크에는 쓰지 않습니다. 그 경우 장력비가 다른 식을 따릅니다.

**적용 조건**

- 원통 드럼에 연속 라이닝을 붙인 유연 밴드

**한계**

- 블록을 따로 붙인 블록 밴드 브레이크는 다루지 않음
- 밴드 끝의 리벳·핀 구멍은 빼지 않음

**근거**

- 장력비 e^(fθ), 장력 차로 구한 제동 토크, 최대 라이닝 압력 2T1/(bD), 허용 인장 응력으로 구한 밴드 두께입니다. 출처의 밴드 브레이크 설계 예제를 재현합니다.
- `SRC-NPTEL-IITKGP-BAND-DISC-BRAKE-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod12les2.pdf, 3쪽, 장력비와 제동 토크; 9-10쪽, 문제 2 밴드 설계 예제
- `SRC-SHIGLEY-CH16-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_16_slides_m.pdf, 슬라이드 42-43, 식 16-19 ~ 16-22
- 기준 테스트: `test_band_brake_nptel_q2`, `test_band_brake_tensions_without_lining_pressure`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "brake.band-brake.v1",
  "inputs": {
    "brakingTorque": "? N·m",
    "drumDiameter": "? mm",
    "wrapAngle": "? rad",
    "frictionCoefficient": "?",
    "allowableLiningPressure": "? MPa  (optional)",
    "allowableBandStress": "? MPa  (optional)"
  }
}
```

</details>

<a id="brakeband-lever-forcev1"></a>
### 밴드 브레이크 레버 조작력과 자립 조건 (Band brake lever force and self-locking check)

`brake.band-lever-force.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

단동식 또는 차동식 밴드 브레이크에서 요구 제동 토크를 내기 위해 레버 끝에 가해야 하는 힘을 밴드 장력과 함께 구하고, 차동식이 자립(레버 힘 0 이하)하는지 판정합니다.

```math
\frac{T_1}{T_2}=e^{f\theta},\quad T_1=\frac{2T_b}{D\left(1-e^{-f\theta}\right)};\quad P=\frac{T_2\,a}{l}\ \text{or}\ \frac{T_1\,b}{l}\ \text{(simple)},\quad P=\frac{T_2\,a-T_1\,b}{l}\ \text{(differential)},\quad \text{self-locking if } e^{f\theta}\ge\frac{a}{b}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `brakingTorque` | 토크 | N·m | 필수 |  |
| `drumDiameter` | 길이 | m | 필수 |  |
| `wrapAngle` | 각도 | rad | 필수 |  |
| `frictionCoefficient` | 비율 | – | 필수 |  |
| `arrangement` | 텍스트 | – | 필수 | `simple-slack-end-on-lever`, `simple-tight-end-on-lever`, `differential` |
| `leverLength` | 길이 | m | 선택 |  |
| `slackEndArm` | 길이 | m | `arrangement`가 `simple-slack-end-on-lever`, `differential` 중 하나일 때만 |  |
| `tightEndArm` | 길이 | m | `arrangement`가 `simple-tight-end-on-lever`, `differential` 중 하나일 때만 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `tightSideTension` | 힘 | N |
| `slackSideTension` | 힘 | N |
| `tensionRatio` | 비율 | – |
| `leverForce` | 힘 | N |
| `selfLocking` | 텍스트 | – |
| `armRatio` | 비율 | – |

**가정**

- 레버는 지점에서 손이나 작동기의 힘 P까지 길이 l인 직선 레버입니다. 어느 밴드 끝이 긴장측인지는 드럼 회전 방향에 달려 있으며, 드럼의 마찰이 끌어당기는 쪽 끝이 긴장측입니다.
- simple-slack-end-on-lever: 긴장측 끝을 지점에 고정하고 이완측 끝을 팔 길이 a 위치에 연결하므로 P = T2·a/l입니다(힘이 덜 드는 배치). simple-tight-end-on-lever: 이완측 끝이 지점에, 긴장측 끝이 팔 길이 b에 있어 P = T1·b/l이며, 단동식에서 드럼이 반대로 돌면 이렇게 됩니다.
- differential: 팔 길이 a의 이완측 끝과 팔 길이 b의 긴장측 끝이 지점 양쪽에 있어 긴장측 장력이 제동을 돕고 P = (T2·a − T1·b)/l입니다. P가 0 이하이면 자립(selfLocking = yes)으로, 역전 방지용으로는 쓸모 있지만 급격히 물리고 레버만으로는 풀 수 없습니다.
- 레버와 핀의 마찰은 무시합니다. 밴드 폭, 두께, 라이닝 압력은 brake.band-brake.v1에서 구합니다.
- leverLength는 선택 입력입니다. 없으면 레버 길이와 무관한 밴드 장력, armRatio, selfLocking을 계산하고, 레버 길이가 필요한 leverForce는 빠집니다.

**적용 조건**

- 직선 레버를 쓰는 단동식·차동식 밴드 브레이크

**한계**

- 레버와 핀의 마찰은 무시함

**근거**

- 단동식·차동식 밴드 브레이크에서 지점에 대한 레버 모멘트 평형과 자립 조건 e^(fθ) ≥ a/b입니다. 출처의 밴드 예제를 바탕으로 한 손계산 사례로 확인했습니다.
- `SRC-NPTEL-IITKGP-BAND-DISC-BRAKE-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod12les2.pdf, 3-5쪽, 단동식·차동식 밴드 브레이크 레버 조작력과 자립
- 기준 테스트: `test_band_brake_self_locking_without_lever`, `test_band_brake_lever_force_with_lever`, `test_band_lever_force_arrangements`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "brake.band-lever-force.v1",
  "inputs": {
    "brakingTorque": "? N·m",
    "drumDiameter": "? mm",
    "wrapAngle": "? rad",
    "frictionCoefficient": "?",
    "arrangement": "simple-slack-end-on-lever | simple-tight-end-on-lever | differential",
    "leverLength": "? mm  (optional)",
    "slackEndArm": "? mm  (only when arrangement is one of simple-slack-end-on-lever, differential)",
    "tightEndArm": "? mm  (only when arrangement is one of simple-tight-end-on-lever, differential)"
  }
}
```

</details>

<a id="brakeshort-shoev1"></a>
### 블록(슈) 브레이크 레버 조작력·자립 조건 (Block (shoe) brake lever force and self-locking check)

`brake.short-shoe.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

레버 한 개로 누르는 블록 브레이크가 요구 제동 토크를 내는 데 필요한 레버 조작력을 블록의 수직력, 최대 라이닝 압력, 자립 여부와 함께 구합니다. 마찰계수는 블록의 접촉각에 맞춰 보정합니다.

```math
\mu'=\frac{4\mu\sin\theta_0}{2\theta_0+\sin2\theta_0},\quad F=\frac{T}{R},\quad N=\frac{F}{\mu'},\quad P=\frac{N\,(x\pm\mu' a)}{l},\quad p_0=\frac{N}{Rb\left(\theta_0+\tfrac12\sin2\theta_0\right)}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `brakingTorque` | 토크 | N·m | 필수 |  |
| `drumDiameter` | 길이 | m | 필수 |  |
| `frictionCoefficient` | 비율 | – | 필수 |  |
| `contactAngle` | 각도 | rad | 선택 |  |
| `shoeWidth` | 길이 | m | 선택 |  |
| `leverLength` | 길이 | m | 선택 |  |
| `normalForceArm` | 길이 | m | 선택 |  |
| `frictionForceArm` | 길이 | m | 선택; 기본값 0 m |  |
| `frictionAction` | 텍스트 | – | 필수 | `de-energising`, `self-energising` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `equivalentFrictionCoefficient` | 비율 | – |
| `frictionForce` | 힘 | N |
| `normalForce` | 힘 | N |
| `leverForce` | 힘 | N |
| `selfLocking` | 텍스트 | – |
| `peakLiningPressure` | 응력 | Pa |

**가정**

- 강체 블록이 힌지로 지지된 직선 레버에 붙어 지름 D인 드럼을 반지름 방향으로 누릅니다. contactAngle은 라이닝이 덮는 전체 각 2θ0이고, 압력을 블록 중심선에서 p0·cos θ로 가정하여 등가 마찰계수 μ'를 얻습니다(60° 이하에서는 거의 μ와 같습니다).
- leverLength l은 힌지에서 조작력까지, normalForceArm x는 힌지에서 블록 수직력 작용선까지, frictionForceArm a는 마찰력 작용선과 힌지 사이의 거리입니다(힌지가 블록 접선 위에 있으면 0).
- frictionAction은 드럼이 블록에 주는 마찰력이 레버를 드럼에서 떼는 쪽으로 돌리는지(de-energising, P = N·(x + μ'a)/l), 드럼 쪽으로 돌리는지(self-energising, P = N·(x − μ'a)/l)를 나타냅니다. self-energising에서 x ≤ μ'·a이면 자립(selfLocking = yes)하여 레버 힘 없이도 물리므로 한 방향 역전 방지용으로만 씁니다.
- 복식 블록 브레이크는 블록마다 그 블록이 맡는 토크로 한 번씩 계산하여(두 블록은 마찰 작용이 서로 반대) 결과를 더합니다. 접촉각이 약 90°를 넘는 긴 피벗 슈는 피벗 슈 해석이 필요하며 여기서는 다루지 않습니다.
- peakLiningPressure는 블록 중심에서의 코사인 분포 최대 압력이며, 라이닝 허용 압력과 비교합니다.
- contactAngle, shoeWidth, leverLength, normalForceArm은 선택 입력입니다. contactAngle이 없으면 짧은 슈로 보고 μ' = μ로 둡니다(접촉각 45°까지 보정값과 약 3 % 이내). 이때 peakLiningPressure는 빠집니다. shoeWidth가 없어도 peakLiningPressure는 빠집니다. leverLength와 normalForceArm(함께 입력)이 없으면 leverForce와 selfLocking은 빠지고, 마찰력과 수직력은 그대로 계산합니다.

**적용 조건**

- 직선 피벗 레버에 붙은 짧은 강체 블록(단식 또는 복식 블록 브레이크)

**한계**

- 긴 피벗 슈와 내확 슈는 다루지 않음
- 라이닝 마모와 드럼 변형은 포함하지 않음

**근거**

- 코사인 압력 분포에 대한 등가 마찰계수, 두 마찰 방향에 대한 힌지 중심 레버 모멘트 평형, 수직력 적분으로 구한 최대 라이닝 압력이며, 손계산 사례로 확인했습니다.
- `SRC-NPTEL-IITKGP-SHOE-BRAKE-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod12les1.pdf, 5-7쪽, 단식 블록 브레이크: 압력 분포, μ', 레버 조작력
- `SRC-NPTEL-IITKGP-BAND-DISC-BRAKE-01`: https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod12les2.pdf, 8-9쪽, 문제 1 복식 블록 브레이크(μ' = 0.44와 수직력 적분)
- 기준 테스트: `test_short_shoe_hand_worked`, `test_block_brake_forces_without_shoe_geometry`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "brake.short-shoe.v1",
  "inputs": {
    "brakingTorque": "? N·m",
    "drumDiameter": "? mm",
    "frictionCoefficient": "?",
    "contactAngle": "? rad  (optional)",
    "shoeWidth": "? mm  (optional)",
    "leverLength": "? mm  (optional)",
    "normalForceArm": "? mm  (optional)",
    "frictionForceArm": "0 m  (optional; default 0 m)",
    "frictionAction": "de-energising | self-energising"
  }
}
```

</details>

<a id="brakeslip-energy-temperature-risev1"></a>
### 브레이크·클러치 1회 작동 흡수 에너지와 온도 상승 (Energy dissipated and temperature rise in one brake stop or clutch engagement)

`brake.slip-energy-temperature-rise.v1` · 참고용 · **source_verified** (인용한 출처와 식을 대조함)

브레이크가 회전 관성을 감속시키거나 클러치가 두 관성을 같은 속도로 맞출 때 열로 바뀌는 운동 에너지와, 그 열을 받는 부품의 평균 온도 상승 ΔT = E/(m·c)를 구합니다. 미끄럼 토크를 주면 미끄럼 시간과 평균 미끄럼 동력도 구합니다.

```math
\text{brake: }E=\frac{I}{2}\left(\omega_1^2-\omega_2^2\right),\quad\text{clutch: }E=\frac{I_1I_2(\omega_1-\omega_2)^2}{2(I_1+I_2)},\quad \Delta T=\frac{E}{m\,c},\quad t=\frac{I_1I_2(\omega_1-\omega_2)}{T(I_1+I_2)}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `operation` | 텍스트 | – | 필수 | `brake`, `clutch` |
| `inertia` | 관성 모멘트 | kg·m² | 필수 |  |
| `initialSpeed` | 각속도 | rad/s | 필수 |  |
| `finalSpeed` | 각속도 | rad/s | 선택; 기본값 0 rad/s |  |
| `secondInertia` | 관성 모멘트 | kg·m² | `operation`가 `clutch` 중 하나일 때만 |  |
| `secondSpeed` | 각속도 | rad/s | 선택; 기본값 0 rad/s |  |
| `heatedMass` | 질량 | kg | 선택 |  |
| `specificHeat` | 비열 | J/(kg·K) | 선택; 기본값 500 J/(kg·K) |  |
| `slipTorque` | 토크 | N·m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `dissipatedEnergy` | 에너지 | J |
| `temperatureRise` | 온도차 | K |
| `slipTime` | 시간 | s |
| `averageSlipPower` | 동력 | W |

**가정**

- brake: 관성 I 하나(모두 브레이크 축으로 환산, 예: mechanics.reflected-inertia.v1)를 initialSpeed에서 finalSpeed(기본값 0)까지 감속합니다. 내려가는 하중의 위치 에너지는 포함하지 않으므로 호이스트는 따로 더합니다.
- clutch: initialSpeed의 관성 I1이 secondSpeed(기본값 0)의 관성 I2와 맞물려 같은 속도가 될 때까지입니다. 미끄럼 중의 구동·부하 토크는 무시하므로 미끄럼 동안 모터가 넣는 에너지는 포함하지 않습니다.
- temperatureRise는 열을 흡수하는 heatedMass(드럼, 디스크, 판)가 비열 specificHeat c(기본값 500 J/(kg·K), 강과 주철)로 단열 상태에서 한 번 오르는 온도입니다. 표면 순간 온도는 이보다 높고, 반복 제동 사이의 냉각은 포함하지 않으므로 잦은 제동에서는 평균 동력을 브레이크 냉각 능력과 비교합니다.
- slipTorque는 선택 입력입니다. 미끄럼 토크가 일정하다고 보고 미끄럼 시간과 평균 미끄럼 동력도 구합니다.
- heatedMass는 선택 입력입니다. 없으면 에너지(slipTorque가 있으면 슬립 시간과 동력도)만 계산하고 temperatureRise는 빠집니다.

**적용 조건**

- 미끄럼 토크가 일정한 1회 제동 또는 체결

**한계**

- 제동 사이의 냉각, 순간 온도, 부품 사이 열 분배는 포함하지 않음
- 미끄럼 중의 구동·부하 토크는 무시함

**근거**

- 관성 하나(브레이크) 또는 같은 속도로 맞춰지는 관성 둘(클러치)이 잃는 운동 에너지와 단열 평균 온도 상승 E/(m·c)입니다. Shigley 캘리퍼 브레이크 예제의 에너지와 온도 상승을 미국 단위를 SI로 바꿔 재현합니다.
- `SRC-NPTEL-IITM-MD2-CLUTCH-ENERGY-01`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/3_6.pdf, 1-2쪽, 두 관성의 미끄럼 시간과 에너지
- `SRC-NPTEL-IITM-MD2-BRAKE-ENERGY-01`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/3_4.pdf, 2쪽, ΔT = E/(C·m)
- `SRC-SHIGLEY-CH16-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_16_slides_m.pdf, 슬라이드 68, 식 16-55; 슬라이드 75-77, 예제 16-5
- 기준 테스트: `test_slip_energy_shigley_example_16_5`, `test_clutch_engagement_energy_and_slip_time`, `test_slip_energy_without_heated_mass`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "brake.slip-energy-temperature-rise.v1",
  "inputs": {
    "operation": "brake | clutch",
    "inertia": "? kg·m²",
    "initialSpeed": "? rpm",
    "finalSpeed": "0 rad/s  (optional; default 0 rad/s)",
    "secondInertia": "? kg·m²  (only when operation is one of clutch)",
    "secondSpeed": "0 rad/s  (optional; default 0 rad/s)",
    "heatedMass": "? kg  (optional)",
    "specificHeat": "500 J/(kg·K)  (optional; default 500 J/(kg·K))",
    "slipTorque": "? N·m  (optional)"
  }
}
```

</details>
