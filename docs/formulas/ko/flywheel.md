# 플라이휠

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../flywheel.md)

- [원판 플라이휠 두께·질량·회전 응력](#flywheeldisc-dimensionsv1)
- [플라이휠 소요 관성모멘트 (속도 변동률)](#flywheelrequired-inertiav1)

<a id="flywheeldisc-dimensionsv1"></a>
### 원판 플라이휠 두께·질량·회전 응력 (Disc flywheel thickness, mass and rotational stress)

`flywheel.disc-dimensions.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

주어진 지름의 평평한 원판형(속찬 또는 환형) 플라이휠이 요구 관성을 내는 두께와 질량, 림 속도, 최고 속도로 회전할 때의 최대 원주 방향 응력을 구하고, 허용 응력을 주면 안전율과 그 응력에 이르는 속도를 구합니다.

```math
I=\frac{\pi\rho t}{2}\left(r_o^4-r_i^4\right),\quad m=\pi\rho t\left(r_o^2-r_i^2\right),\quad \sigma_{t,\max}=\begin{cases}\frac{\rho\omega^2}{4}\left[(3+\nu)r_o^2+(1-\nu)r_i^2\right]&r_i>0\\[2pt]\frac{(3+\nu)\rho\omega^2r_o^2}{8}&r_i=0\end{cases}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `requiredInertia` | 관성 모멘트 | kg·m² | 필수 |  |
| `outerDiameter` | 길이 | m | 필수 |  |
| `innerDiameter` | 길이 | m | 선택; 기본값 0 m |  |
| `density` | 밀도 | kg/m³ | 선택; 기본값 7850 kg/m³ |  |
| `poissonsRatio` | 비율 | – | 선택; 기본값 0.3 |  |
| `maximumSpeed` | 각속도 | rad/s | 필수 |  |
| `allowableStress` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `thickness` | 길이 | m |
| `mass` | 질량 | kg |
| `rimSpeed` | 속도 | m/s |
| `maximumTangentialStress` | 응력 | Pa |
| `outerRadiusToThickness` | 비율 | – |
| `stressSafetyFactor` | 비율 | – |
| `speedAtAllowableStress` | 각속도 | rad/s |

**가정**

- 두께 t가 일정하고 가운데에 지름 innerDiameter의 구멍이 있는 평판 원판입니다(속찬 원판은 0). 허브, 웨브, 암, 축은 셈하지 않습니다. density 기본값은 7850 kg/m³(강), poissonsRatio 기본값은 0.3입니다.
- 응력은 자유 회전하는 균일 원판의 탄성 평면 응력 해입니다. 원주 방향 응력은 환형 원판에서는 구멍 가장자리에서, 속찬 원판에서는 중심에서 가장 큽니다. 작은 구멍 하나로도 최댓값이 약 두 배가 되고, 얇은 림(ri → ro)에서는 ρ·v²에 가까워집니다. 이 해는 얇은 원판(ro가 t의 약 10배 이상)에 대한 것이므로 outerRadiusToThickness를 확인합니다.
- 볼트 구멍, 키홈, 구멍의 억지 끼워맞춤 압력, 주조 결함은 포함하지 않으므로 허용 응력으로 감당해야 하며, 주철은 허용 응력을 낮게 잡습니다.
- requiredInertia는 보통 flywheel.required-inertia.v1에서 가져옵니다.

**적용 조건**

- 두께가 일정한 평평한 속찬 또는 환형 원판, 선형 탄성

**한계**

- 허브, 웨브, 암, 구멍, 억지 끼워맞춤 응력은 포함하지 않음
- 응력 해는 얇은 원판(바깥 반지름이 두께의 약 10배 이상)을 가정함

**근거**

- 원판 관성 (π/2)·ρ·t·(ro⁴ − ri⁴)을 두께에 대해 풀고, 균일 회전 원판의 최대 원주 방향 응력을 구멍 가장자리(또는 중심)에서 계산합니다. 두께는 출처 플라이휠 예제와 그 반올림 범위에서 일치하며(예제의 밀도·응력 계산 줄에는 산술 실수가 있어 두께만 비교), 응력은 손계산으로 확인했습니다.
- `SRC-NPTEL-IITM-MD2-FLYWHEEL-01`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/3_7.pdf, 8쪽, 원판 플라이휠의 관성모멘트와 질량; 11쪽, 풀이 예제 1의 원판 두께
- `SRC-HU-SHIGLEY10-CH3-01`: https://eis.hu.edu.jo/ACUploads/10526/CH%203.pdf, 23쪽, 회전 링·원판의 원주 방향·반지름 방향 응력
- 기준 테스트: `test_flywheel_disc_dimensions`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "flywheel.disc-dimensions.v1",
  "inputs": {
    "requiredInertia": "? kg·m²",
    "outerDiameter": "? mm",
    "innerDiameter": "0 m  (optional; default 0 m)",
    "density": "7850 kg/m³  (optional; default 7850 kg/m³)",
    "poissonsRatio": "0.3  (optional; default 0.3)",
    "maximumSpeed": "? rpm",
    "allowableStress": "? MPa  (optional)"
  }
}
```

</details>

<a id="flywheelrequired-inertiav1"></a>
### 플라이휠 소요 관성모멘트 (속도 변동률) (Flywheel inertia for a given coefficient of speed fluctuation)

`flywheel.required-inertia.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

주기적인 에너지 변동 ΔE가 있어도 속도가 평균 속도 주위의 정해진 속도 변동률 Cs 안에 머물도록 플라이휠 계통에 필요한 관성모멘트와, 그때의 최고·최저 속도를 구합니다.

```math
C_s=\frac{\omega_{\max}-\omega_{\min}}{\omega},\quad \omega=\frac{\omega_{\max}+\omega_{\min}}{2},\quad E_2-E_1=C_s I\omega^2\ \Rightarrow\ I=\frac{\Delta E}{C_s\,\omega^2}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `energyFluctuation` | 에너지 | J | 필수 |  |
| `meanSpeed` | 각속도 | rad/s | 필수 |  |
| `speedFluctuationCoefficient` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `requiredInertia` | 관성 모멘트 | kg·m² |
| `maximumSpeed` | 각속도 | rad/s |
| `minimumSpeed` | 각속도 | rad/s |
| `kineticEnergyAtMeanSpeed` | 에너지 | J |

**가정**

- energyFluctuation ΔE는 한 주기 동안 운동 에너지의 최대 변동폭, 즉 가장 느린 점과 가장 빠른 점 사이에서 (부하 토크 − 평균 토크)를 축 회전각에 대해 적분한 순면적입니다. 한 주기의 짧은 구간에서 에너지 W를 쓰고 구동이 일정한 프레스라면 ΔE ≈ W − (그 구간에서 구동이 공급하는 에너지)입니다.
- meanSpeed는 플라이휠 축 최고 속도와 최저 속도의 평균입니다. Cs는 설계자가 정하며 정밀 기계는 약 0.01-0.05, 분쇄기·해머류는 0.2까지입니다.
- requiredInertia는 플라이휠 축에 대한 계통 전체 관성이므로, 다른 회전 부품(모터 회전자, 기어; mechanics.reflected-inertia.v1로 환산)의 관성을 빼야 플라이휠 자체 값이 됩니다. 휠 치수는 flywheel.disc-dimensions.v1로 정합니다.
- 구동기의 토크-속도 특성(모터 슬립)은 모델링하지 않으며, 속도 변동이 작아 평균 속도가 그대로 유지된다고 봅니다.

**적용 조건**

- 평균 속도 주위의 속도 변동이 작은 주기 하중

**한계**

- 에너지 변동은 토크-회전각 선도에서 미리 구해야 함
- 모터 슬립과 구동계 유연성은 모델링하지 않음

**근거**

- 에너지 변동 E2 − E1 = Cs·I·ω²를 관성에 대해 풉니다. 출처의 프레스 플라이휠 예제를 재현합니다.
- `SRC-NPTEL-IITM-MD2-FLYWHEEL-01`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/3_7.pdf, 2-3쪽, 속도 변동률과 설계식; 10-11쪽, 풀이 예제 1
- `SRC-SHIGLEY-CH16-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_16_slides_m.pdf, 슬라이드 90, 식 16-61 ~ 16-64
- 기준 테스트: `test_flywheel_inertia_nptel_example`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "flywheel.required-inertia.v1",
  "inputs": {
    "energyFluctuation": "? J",
    "meanSpeed": "? rpm",
    "speedFluctuationCoefficient": "?"
  }
}
```

</details>
