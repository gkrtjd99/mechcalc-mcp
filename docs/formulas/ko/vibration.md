# 진동

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../vibration.md)

- [보의 굽힘 고유진동수 (지지 조건별, 1~3차 모드)](#vibrationbeam-natural-frequencyv1)
- [방진: 스프링 위 고유진동수, 진동 전달률과 필요 스프링 강성](#vibrationisolation-transmissibilityv1)
- [가감속 후 잔류 진동 진폭](#vibrationresidual-after-pulsev1)
- [진동 감쇠 안정 시간](#vibrationsettling-timev1)
- [급가속 시 프레임 최대 변위 (계단 하중 응답)](#vibrationstep-force-responsev1)

<a id="vibrationbeam-natural-frequencyv1"></a>
### 보의 굽힘 고유진동수 (지지 조건별, 1~3차 모드) (Transverse natural frequencies of a uniform beam by support condition)

`vibration.beam-natural-frequency.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

균일한 보, 튜브, 축의 1~3차 굽힘 고유진동수 f = C/(2π·L²)·√(E·I/m)를 구합니다. C = (βL)²는 지지 조건의 모드 상수(fixed-fixed 22.37, 61.67, 120.9; fixed-pinned 15.42, 49.97, 104.2; pinned-pinned 9.87, 39.48, 88.83; fixed-free 3.516, 22.03, 61.70)이고 m은 단위 길이당 질량입니다. 가진 진동수를 주면 그것이 어떤 모드의 20 % 안에 드는지도 봅니다.

```math
f_n=\frac{C_n}{2\pi L^2}\sqrt{\frac{EI}{m}},\quad C_n=(\beta_nL)^2
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `supportCondition` | 텍스트 | – | 필수 | `fixed-fixed`, `fixed-pinned`, `pinned-pinned`, `fixed-free` |
| `span` | 길이 | m | 필수 |  |
| `elasticModulus` | 응력 | Pa | 필수 |  |
| `secondMomentOfArea` | 단면 2차 모멘트 | m⁴ | 필수 |  |
| `beamMass` | 질량 | kg | 선택 |  |
| `density` | 밀도 | kg/m³ | 선택 |  |
| `crossSectionArea` | 면적 | m² | 선택 |  |
| `excitationFrequency` | 진동수 | Hz | 선택 |  |
| `excitationSpeed` | 각속도 | rad/s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `naturalFrequencyMode1` | 진동수 | Hz |
| `naturalFrequencyMode2` | 진동수 | Hz |
| `naturalFrequencyMode3` | 진동수 | Hz |
| `excitationToFirstModeRatio` | 비율 | – |
| `resonanceCheck` | 텍스트 | – |

**가정**

- 균일하고 가는 보의 굽힘(오일러-베르누이)으로 봅니다. 부가 질량과 축하중은 없고 전단 변형과 회전 관성은 무시하므로, 짧고 깊은 보에서는 고차 모드가 높게 나옵니다.
- supportCondition: 'fixed-fixed'는 양단 고정, 'fixed-pinned'는 한쪽 고정·다른 쪽 힌지, 'pinned-pinned'는 양단 힌지(단순 지지), 'fixed-free'는 외팔보입니다. 실제 지지는 이상적인 경우들 사이에 있습니다.
- 단위 길이당 질량 m은 beamMass/span 또는 density × crossSectionArea입니다. 액체가 든 튜브는 액체 질량을 beamMass에 더해 주세요. secondMomentOfArea I는 굽힘 축에 대한 값입니다(section.* 공식으로 구할 수 있습니다).
- excitationFrequency, 또는 1회전에 한 번 가해지는 힘이면 excitationSpeed를 주면, 가진 진동수와의 차이가 가진 진동수의 20 % 이내인 모드를 공진 위험으로 알려 줍니다. 핸드북이 쓰는 여유입니다.

**적용 조건**

- 굽힘을 받는 균일하고 가는(오일러-베르누이) 보, 튜브, 축
- 이상적인 고정, 힌지, 자유 끝단

**한계**

- 부가 질량, 축하중, 전단 변형, 회전 관성은 포함하지 않습니다
- 실제 지지는 고정이나 힌지보다 덜 이상적이어서 진동수는 경우들 사이에 놓입니다

**근거**

- 오일러-베르누이 굽힘 진동수 f = C/(2π·L²)·√(E·I/m)에 책 표의 모드 상수 C = (βL)²(양단 고정 22.37, 61.67, 120.9; 고정-힌지 15.42, 49.97, 104.2; 양단 힌지 9.87, 39.48, 88.8)를 특성방정식의 근으로 더 정밀하게 구해 씁니다. 고정-자유(외팔보) 상수 3.516, 22.03, 61.70은 책 표에 없으며 cos βL·cosh βL = -1의 근으로 구해 손계산으로 확인했습니다. 책의 공기 예열기 튜브(2 in × 1.84 in 강관, 양단 고정 13.5 ft, 1.67 lb/ft)를 재현합니다: 18.16 Hz와 50.07 Hz(책 18.2, 50.2 Hz)이며, E = 29e6 psi는 책의 식 fn = 90·C·√(do⁴ - di⁴)/(L²·√M)의 상수 90에 해당하는 강의 탄성계수입니다(30e6 psi면 91.3). 가진 진동수에 대한 20 % 근접 기준은 책의 것입니다.
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Tube bundle vibration and noise determination in HRSGs' 절, 1.22-1.24쪽 (모드 상수, fn, 20 % 기준)
- 기준 테스트: `test_beam_natural_frequency_tube_book_example`, `test_beam_natural_frequency_supports_and_units`, `test_beam_natural_frequency_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "vibration.beam-natural-frequency.v1",
  "inputs": {
    "supportCondition": "fixed-fixed | fixed-pinned | pinned-pinned | fixed-free",
    "span": "? mm",
    "elasticModulus": "? MPa",
    "secondMomentOfArea": "? m⁴",
    "beamMass": "? kg  (optional)",
    "density": "? kg/m³  (optional)",
    "crossSectionArea": "? m²  (optional)",
    "excitationFrequency": "? Hz  (optional)",
    "excitationSpeed": "? rpm  (optional)"
  }
}
```

</details>

<a id="vibrationisolation-transmissibilityv1"></a>
### 방진: 스프링 위 고유진동수, 진동 전달률과 필요 스프링 강성 (Vibration isolation: natural frequency, transmissibility and mount stiffness)

`vibration.isolation-transmissibility.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

스프링이나 탄성 마운트 위에 놓인 기계를 다룹니다. 강성과 질량으로 고유진동수 fn = √(k/m)/(2π), 또는 정적 처짐으로 fn = √(g/δ)/(2π)를 구하고, r = f/fn에서의 힘 전달률 T = √((1 + (2ζr)²)/((1 - r²)² + (2ζr)²))(감쇠가 없으면 1/(r² - 1)), 절연 효율 1 - T와 전달되는 힘을 냅니다. 허용 전달력을 주면 그것을 만족하는 고유진동수, 정적 처짐, 스프링 강성(전체와 마운트당)을 구합니다.

```math
f_n=\frac{1}{2\pi}\sqrt{\frac{k}{m}}=\frac{1}{2\pi}\sqrt{\frac{g}{\delta_{st}}},\quad T=\sqrt{\frac{1+(2\zeta r)^2}{(1-r^2)^2+(2\zeta r)^2}},\quad r=\frac{f}{f_n}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `excitationFrequency` | 진동수 | Hz | 선택 |  |
| `excitationSpeed` | 각속도 | rad/s | 선택 |  |
| `supportedMass` | 질량 | kg | 선택 |  |
| `totalStiffness` | 직선 강성 | N/m | 선택 |  |
| `stiffnessPerMount` | 직선 강성 | N/m | 선택 |  |
| `mountCount` | 개수 | – | 선택 |  |
| `staticDeflection` | 길이 | m | 선택 |  |
| `dampingRatio` | 비율 | – | 선택 |  |
| `disturbingForce` | 힘 | N | 선택 |  |
| `targetTransmissibility` | 비율 | – | 선택 |  |
| `allowedTransmittedForce` | 힘 | N | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `naturalFrequency` | 진동수 | Hz |
| `staticDeflection` | 길이 | m |
| `frequencyRatio` | 비율 | – |
| `transmissibility` | 비율 | – |
| `isolationEfficiency` | 비율 | – |
| `isolationRegion` | 텍스트 | – |
| `transmittedForce` | 힘 | N |
| `requiredNaturalFrequency` | 진동수 | Hz |
| `requiredStaticDeflection` | 길이 | m |
| `requiredSpringRate` | 직선 강성 | N/m |
| `requiredSpringRatePerMount` | 직선 강성 | N/m |

**가정**

- 1자유도로 봅니다: 기계는 하중을 고르게 나누는 마운트 위에서 수직(또는 고려하는 한 방향)으로만 움직이고, 기초는 강체이며, 한 진동수의 사인파 힘을 받습니다.
- excitationFrequency를 주거나, 1회전에 한 번 가해지는 힘(불평형)이면 excitationSpeed를 주세요. 왕복 기계나 기어 맞물림은 가진하는 차수의 진동수를 주세요.
- 마운트를 검토하려면 totalStiffness, 또는 stiffnessPerMount와 mountCount를 supportedMass와 함께 주거나, 기계 무게에 의한 staticDeflection을 주세요. 마운트를 고르려면 targetTransmissibility, 또는 allowedTransmittedForce와 disturbingForce를 주세요. 강성에는 supportedMass가, 마운트당 강성에는 mountCount가 필요합니다.
- 마운트의 감쇠비 dampingRatio ζ를 주면 반영합니다(강 스프링 약 0.005, 고무 0.02~0.1). 주지 않으면 감쇠 없는 마운트로 보며, 공진보다 훨씬 높은 영역에서는 전달률을 조금 낮게 잡습니다.
- 절연에는 r > √2가 필요합니다. 기동과 정지 중에 공진을 지나는 것은 여기서 검토하지 않습니다.

**적용 조건**

- 한 방향으로 움직이는(1자유도) 스프링·탄성 마운트 위의 기계
- 강체 기초와 한 진동수의 사인파 가진력

**한계**

- 로킹 모드, 기초의 유연성, 기동 때 공진 통과는 모델링하지 않습니다
- 마운트의 감쇠비는 주어야 하며, 주지 않으면 감쇠 없는 결과를 씁니다

**근거**

- 마운트 위 고유진동수 fn = √(k/m)/(2π) = √(g/δst)/(2π), r = f/fn에서 1자유도 마운트의 힘 전달률 T = √((1 + (2ζr)²)/((1 - r²)² + (2ζr)²))이며, ζ = 0이면 공진 위에서 책의 감쇠 없는 식 1/(r² - 1)과 같습니다. 목표 전달률에 맞는 마운트 강성은 같은 식을 r에 대해 풀어 구합니다. 책의 기계(스프링 6개 위 4000 lb, 2000 cpm에서 가진력 1200 lb, 전달력 20 lb)를 책의 식으로 풀면 fn = 4.27 Hz, 스프링당 1240 lb/in입니다. 책에 인쇄된 4.339 Hz와 128.1 lb/in은 그 식을 만족하지 않으므로(스프링당 128.1 lb/in이면 fn = 1.37 Hz) 시험은 서로 맞는 값을 씁니다.
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Spring support of machinery to control vibration forces' 절, 23.13-23.14쪽
- 기준 테스트: `test_isolation_spring_support_book_example`, `test_isolation_analysis_with_damping_and_units`, `test_isolation_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "vibration.isolation-transmissibility.v1",
  "inputs": {
    "excitationFrequency": "? Hz  (optional)",
    "excitationSpeed": "? rpm  (optional)",
    "supportedMass": "? kg  (optional)",
    "totalStiffness": "? N/m  (optional)",
    "stiffnessPerMount": "? N/m  (optional)",
    "mountCount": "?  (optional)",
    "staticDeflection": "? mm  (optional)",
    "dampingRatio": "?  (optional)",
    "disturbingForce": "? N  (optional)",
    "targetTransmissibility": "?  (optional)",
    "allowedTransmittedForce": "? N  (optional)"
  }
}
```

</details>

<a id="vibrationresidual-after-pulsev1"></a>
### 가감속 후 잔류 진동 진폭 (Residual vibration amplitude after an acceleration phase)

`vibration.residual-after-pulse.v1` · 참고용 · **golden_tested** (기준 예제로 시험함)

축의 가속·감속 구간처럼 일정한 힘이 정해진 시간 동안 작용한 뒤 프레임에 남는 잔류 진동 진폭과, 잔류 진동이 남지 않는 다음 구간 시간을 계산합니다.

```math
X=2\frac{F}{k}\left|\sin\left(\pi f_nT\right)\right|,\quad X=0\ \text{when}\ f_nT=1,2,3,\dots
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `force` | 힘 | N | 선택 |  |
| `stiffness` | 직선 강성 | N/m | 선택 |  |
| `naturalFrequency` | 진동수 | Hz | 필수 |  |
| `pulseDuration` | 시간 | s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `residualAmplitude` | 길이 | m |
| `staticDeflection` | 길이 | m |
| `periodsInPulse` | 비율 | – |
| `nextQuietDuration` | 시간 | s |

**가정**

- 프레임을 스프링 하나(k)와 질량 하나로 보고 한 방향, 한 고유진동수로 진동한다고 봅니다. 고차 모드, 다른 방향, 제어기는 모델링하지 않습니다.
- 사다리꼴 이동의 등가속 구간처럼 pulseDuration T 동안 일정한 힘 m·a가 작용한 뒤 0이 되는 사각 펄스입니다. S자(저크 제한) 프로파일은 가진이 더 작습니다.
- 펄스 동안의 감쇠는 무시하므로 진폭을 약간 크게 봅니다. 잔류 진폭은 이후 vibration.settling-time.v1에 따라 감쇠합니다.
- nextQuietDuration은 T 이상이면서 진동 주기의 정수배인 가장 짧은 구간 시간입니다. 실제 고유진동수는 불확실하므로 정확한 설정값이 아니라 조정 방향으로 보십시오.
- force와 stiffness는 함께 생략할 수 있습니다. 없으면 periodsInPulse와 nextQuietDuration을 계산하고, 둘 다 필요한 residualAmplitude와 staticDeflection은 빠집니다.

**적용 조건**

- 사각 힘 펄스로 작용하는 등가속 구간

**한계**

- 펄스 동안의 감쇠는 무시함
- 고유진동수가 불확실하므로 잔류 진동 0 시간은 근사값임

**근거**

- 사각 힘 펄스 뒤의 비감쇠 응답입니다: x = 2(F/k)·sin(ωT/2)·sin ω(t − T/2).
- `SRC-NASA-TM67-4-01`: https://ntrs.nasa.gov/api/citations/19690016022/downloads/19690016022.pdf, 인쇄 34-35쪽 (PDF 38-39쪽)
- 기준 테스트: `test_pulse_timing_without_force`, `test_pulse_amplitude_with_force`, `test_residual_vibration_vanishes_at_whole_periods`, `test_gantry_frame_chain`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "vibration.residual-after-pulse.v1",
  "inputs": {
    "force": "? N  (optional)",
    "stiffness": "? N/m  (optional)",
    "naturalFrequency": "? Hz",
    "pulseDuration": "? s"
  }
}
```

</details>

<a id="vibrationsettling-timev1"></a>
### 진동 감쇠 안정 시간 (Settling time of a decaying vibration)

`vibration.settling-time.v1` · 참고용 · **golden_tested** (기준 예제로 시험함)

감쇠가 작은 진동이 시작 진폭에서 허용값까지 줄어드는 시간과 감쇠 고유진동수를 계산합니다.

```math
x(t)=A_0e^{-\zeta\omega_nt},\quad t_s=\frac{\ln(A_0/A_{\mathrm{tol}})}{\zeta\,\omega_n},\quad \omega_n=2\pi f_n,\quad f_d=f_n\sqrt{1-\zeta^2}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `initialAmplitude` | 길이 | m | 필수 |  |
| `tolerance` | 길이 | m | 필수 |  |
| `naturalFrequency` | 진동수 | Hz | 필수 |  |
| `dampingRatio` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `settlingTime` | 시간 | s |
| `dampedFrequency` | 진동수 | Hz |

**가정**

- 프레임을 스프링 하나(k)와 질량 하나로 보고 한 방향, 한 고유진동수로 진동한다고 봅니다. 고차 모드, 다른 방향, 제어기는 모델링하지 않습니다.
- dampingRatio가 일정한 점성 감쇠이며, 포락선은 ζ·ωn(1/s)의 비율로 지수 감쇠합니다.
- dampingRatio는 시험 전에는 알기 어렵습니다. 참고로 DOE-STD-1020은 낮음~중간 응답에서 용접·마찰볼트 금속 구조물 0.02–0.04, 지압볼트 구조물 0.04–0.07을 제시합니다. 기계 프레임의 작은 진동은 이보다 감쇠가 작은 경우가 많습니다. 가정한 값은 가정값으로 표시하고 타격 시험으로 확인하십시오.
- 시작 진폭이 이미 허용값 이내이면 0을 돌려줍니다.

**적용 조건**

- 감쇠비를 알거나 가정한, 감쇠가 작은 진동

**한계**

- 인용한 표의 감쇠비는 금속 구조물의 내진 설계값이며 기계 프레임 측정값이 아님

**근거**

- 지수 포락선 A0·e^(−ζωn t)가 허용값까지 떨어지는 시간이며, 출처의 2 %, 5 % 정정 시간과 일치합니다.
- `SRC-WPI-ME3901-01`: https://users.wpi.edu/~cfurlong/me3901/lect11/Lect11_b.pdf, 13쪽, 감쇠 포락선과 감쇠 주기
- `SRC-MSU-ME451-01`: https://www.egr.msu.edu/classes/me451/jchoi/2014/notes/ME451_L15_Timeresp2nd.pdf, 슬라이드 12 (PDF 3쪽), 정정 시간
- `SRC-DOE-STD-1020-01`: https://www.energy.gov/sites/prod/files/2018/02/f48/DOE%202002_STD-1020-2002.pdf, 2-16쪽 (PDF 36쪽), 표 2-2 감쇠값
- 기준 테스트: `test_settling_time`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "vibration.settling-time.v1",
  "inputs": {
    "initialAmplitude": "? mm",
    "tolerance": "? mm",
    "naturalFrequency": "? Hz",
    "dampingRatio": "?"
  }
}
```

</details>

<a id="vibrationstep-force-responsev1"></a>
### 급가속 시 프레임 최대 변위 (계단 하중 응답) (Peak deflection under a suddenly applied force (step response))

`vibration.step-force-response.v1` · 참고용 · **golden_tested** (기준 예제로 시험함)

가속 시작 시의 관성력처럼 일정한 힘이 갑자기 걸릴 때 스프링–질량 프레임의 정적 변위와 최대 변위를 계산합니다. 최대 변위는 정적 변위의 최대 2배입니다.

```math
\delta_{\mathrm{st}}=\frac{F}{k},\quad \delta_{\max}=\frac{F}{k}\left(1+e^{-\zeta\pi/\sqrt{1-\zeta^2}}\right)\ \le\ \frac{2F}{k}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `force` | 힘 | N | 필수 |  |
| `stiffness` | 직선 강성 | N/m | 필수 |  |
| `dampingRatio` | 비율 | – | 선택; 기본값 0 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `staticDeflection` | 길이 | m |
| `peakDeflection` | 길이 | m |
| `dynamicAmplification` | 비율 | – |

**가정**

- 프레임을 스프링 하나(k)와 질량 하나로 보고 한 방향, 한 고유진동수로 진동한다고 봅니다. 고차 모드, 다른 방향, 제어기는 모델링하지 않습니다.
- 힘이 순간적으로 올라 일정하게 유지되는 최악의 경우입니다. 진동 주기 여러 개에 걸쳐 서서히 올라가는 힘이면 정적 변위에 가깝습니다.
- force는 강성 k를 잰 위치에 걸리는 이동 질량의 반력 m·a입니다. dampingRatio 기본값 0은 상한 2F/k를 줍니다.

**적용 조건**

- 운동 방향으로 질량 하나와 스프링 하나로 잘 나타나는 프레임

**한계**

- 고차 모드와 제어기 동특성은 모델링하지 않음

**근거**

- 1자유도계의 계단 응답입니다: 감쇠가 없으면 x = (F/k)(1 − cos ωt), 감쇠가 있으면 최대 초과량 e^(−ζπ/√(1−ζ²)).
- `SRC-NASA-TM67-4-01`: https://ntrs.nasa.gov/api/citations/19690016022/downloads/19690016022.pdf, 부록 A, 인쇄 34쪽 (PDF 38쪽)
- `SRC-MSU-ME451-01`: https://www.egr.msu.edu/classes/me451/jchoi/2014/notes/ME451_L15_Timeresp2nd.pdf, 슬라이드 9·12 (PDF 3쪽)
- 기준 테스트: `test_step_force_doubles_static_deflection_without_damping`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "vibration.step-force-response.v1",
  "inputs": {
    "force": "? N",
    "stiffness": "? N/m",
    "dampingRatio": "0  (optional; default 0)"
  }
}
```

</details>
