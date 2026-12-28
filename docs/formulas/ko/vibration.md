# 진동

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../vibration.md)

- [가감속 후 잔류 진동 진폭](#vibrationresidual-after-pulsev1)
- [진동 감쇠 안정 시간](#vibrationsettling-timev1)
- [급가속 시 프레임 최대 변위 (계단 하중 응답)](#vibrationstep-force-responsev1)

<a id="vibrationresidual-after-pulsev1"></a>
### 가감속 후 잔류 진동 진폭 (Residual vibration amplitude after an acceleration phase)

`vibration.residual-after-pulse.v1` · 참고용 · **golden_tested** (기준 예제로 시험함)

축의 가속·감속 구간처럼 일정한 힘이 정해진 시간 동안 작용한 뒤 프레임에 남는 잔류 진동 진폭과, 잔류 진동이 남지 않는 다음 구간 시간을 계산합니다.

```math
X=2\frac{F}{k}\left|\sin\left(\pi f_nT\right)\right|,\quad X=0\ \text{when}\ f_nT=1,2,3,\dots
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `force` | 힘 | N | 필수 |  |
| `stiffness` | 직선 강성 | N/m | 필수 |  |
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

**적용 조건**

- 사각 힘 펄스로 작용하는 등가속 구간

**한계**

- 펄스 동안의 감쇠는 무시함
- 고유진동수가 불확실하므로 잔류 진동 0 시간은 근사값임

**근거**

- 사각 힘 펄스 뒤의 비감쇠 응답입니다: x = 2(F/k)·sin(ωT/2)·sin ω(t − T/2).
- `SRC-NASA-TM67-4-01`: https://ntrs.nasa.gov/api/citations/19690016022/downloads/19690016022.pdf, 인쇄 34-35쪽 (PDF 38-39쪽)
- 기준 테스트: `test_residual_vibration_vanishes_at_whole_periods`, `test_gantry_frame_chain`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "vibration.residual-after-pulse.v1",
  "inputs": {
    "force": "? N",
    "stiffness": "? N/m",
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
