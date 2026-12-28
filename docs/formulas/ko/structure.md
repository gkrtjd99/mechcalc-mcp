# 구조·진동

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../structure.md)

- [자세 변화(피칭·요잉)에 의한 위치 오차](#structureangular-offset-errorv1)
- [단축 평균 법선응력으로부터 축력](#structureaxial-force-from-average-stressv1)
- [대표 보 하중 조건의 최대 굽힘 모멘트](#structurebeam-max-momentv1)
- [하중과 처짐의 등가 강성](#structureequivalent-stiffnessv1)
- [완전 구속 막대의 열응력 크기](#structurefully-restrained-thermal-stressv1)
- [1자유도 고유진동수](#structuresingle-dof-frequencyv1)
- [발열에 의한 열변위](#structurethermal-displacementv1)

<a id="structureangular-offset-errorv1"></a>
### 자세 변화(피칭·요잉)에 의한 위치 오차 (Position error from attitude change (pitching/yawing))

`structure.angular-offset-error.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

테이블 각도 오차와 측정점까지의 오프셋 거리로 위치결정 오차 성분을 계산합니다.

```math
\Delta a = \ell \sin\theta
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `offsetDistance` | 길이 | m | 필수 |  |
| `angularError` | 각도 | rad | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `positioningError` | 길이 | m |

**가정**

- offsetDistance는 회전 중심에서 위치를 평가하는 점까지의 거리입니다.
- angularError는 부호 있는 각도 물리량이며 초(arcsec) 단위 입력도 deg 로 환산해 넣습니다(1″ = 1/3600°).
- 미소각이면 Δa ≈ ℓ·θ 로 근사할 수 있지만 여기서는 sin 을 그대로 계산합니다.

**적용 조건**

- 알려진 중심을 기준으로 한 미소 강체 회전

**한계**

- 가이드의 실측 또는 카탈로그 각도 오차가 필요함

**근거**

- 테이블 자세 변화(피칭/요잉)를 측정 오프셋 거리에 투영함.
- `SRC-BALLSCREW-01`: 이동 중 자세 변화로 인한 위치결정 오차
- 기준 테스트: `thk-bs-horizontal-highspeed`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "structure.angular-offset-error.v1",
  "inputs": {
    "offsetDistance": "? mm",
    "angularError": "? rad"
  }
}
```

</details>

<a id="structureaxial-force-from-average-stressv1"></a>
### 단축 평균 법선응력으로부터 축력 (Axial force from uniaxial average normal stress)

`structure.axial-force-from-average-stress.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

단면 평균 법선응력과 단면적으로 단축 하중을 계산합니다.

```math
F=\sigma A
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `averageNormalStress` | 응력 | Pa | 필수 |  |
| `crossSectionalArea` | 면적 | m² | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `axialForce` | 힘 | N |

**가정**

- 평균 법선응력이며 단면은 힘의 방향에 수직입니다. 국부 최대응력이나 굽힘·전단은 계산하지 않습니다.
- 응력에 사용한 단면적 정의와 입력 단면적이 일치해야 합니다. 응력과 축력은 인장 양수, 압축 음수입니다.

**적용 조건**

- 지정 횡단면적에 대한 평균 수직응력

**한계**

- 국부 최대 응력이나 강도 한계가 아님

**근거**

- 평균 수직응력 정의식을 축력에 대해 정리한 식.
- `SRC-DOE-AXIAL-STRESS-01`: https://www.energy.gov/sites/default/files/2026-04/DOE-HDBK-1017-93_VOL1.pdf, MS-02 인쇄본 2쪽, 식 2-1
- 기준 테스트: `doe-average-stress-to-force`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "structure.axial-force-from-average-stress.v1",
  "inputs": {
    "averageNormalStress": "? MPa",
    "crossSectionalArea": "? m²"
  }
}
```

</details>

<a id="structurebeam-max-momentv1"></a>
### 대표 보 하중 조건의 최대 굽힘 모멘트 (Maximum bending moment for standard beam load cases)

`structure.beam-max-moment.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
M_{\mathrm{max}}=C_MFL
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `load` | 힘 | N | 필수 |  |
| `length` | 길이 | m | 필수 |  |
| `loadCase` | 텍스트 | – | 필수 | `cantilever-end`, `cantilever-udl-total`, `fixed-center`, `fixed-udl-total`, `simple-center`, `simple-udl-total` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `maximumBendingMoment` | 토크 | N·m |

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "structure.beam-max-moment.v1",
  "inputs": {
    "load": "? N",
    "length": "? mm",
    "loadCase": "cantilever-end | cantilever-udl-total | fixed-center | fixed-udl-total | simple-center | simple-udl-total"
  }
}
```

</details>

<a id="structureequivalent-stiffnessv1"></a>
### 하중과 처짐의 등가 강성 (Equivalent stiffness from load and deflection)

`structure.equivalent-stiffness.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
k=\frac{F}{\delta}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `load` | 힘 | N | 필수 |  |
| `deflection` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `stiffness` | 직선 강성 | N/m |

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "structure.equivalent-stiffness.v1",
  "inputs": {
    "load": "? N",
    "deflection": "? mm"
  }
}
```

</details>

<a id="structurefully-restrained-thermal-stressv1"></a>
### 완전 구속 막대의 열응력 크기 (Thermal stress magnitude in a fully restrained bar)

`structure.fully-restrained-thermal-stress.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

균일 온도 변화로 양끝이 완전히 구속된 막대의 단축 열응력 크기를 계산합니다.

```math
|\sigma|=E|\alpha\Delta T|
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `elasticModulus` | 응력 | Pa | 필수 |  |
| `expansionCoefficient` | 선팽창계수 | 1/K | 필수 |  |
| `temperatureChange` | 온도차 | K | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `thermalStressMagnitude` | 응력 | Pa |

**가정**

- 양끝의 축방향 변위가 완전히 구속되고, 온도 변화는 균일하며 재료는 선형 탄성입니다.
- 선팽창계수는 지정된 온도 변화 범위의 일정한 값입니다. 온도차는 절대온도가 아닙니다.
- 결과는 열응력의 크기이며 인장·압축 방향과 항복, 국부 구속 및 온도 구배는 별도로 평가해야 합니다.

**적용 조건**

- 균일한 온도 변화와 완전한 축방향 구속
- 선형 탄성

**한계**

- 부호 있는 응력이 아닌 크기를 반환함
- 부분 구속과 항복은 모델링하지 않음

**근거**

- 축방향으로 완전 구속된 부재의 선형 탄성 열응력.
- `SRC-DOE-THERMAL-STRESS-01`: https://www.energy.gov/sites/default/files/2026-04/DOE-HDBK-1017-93_VOL2.pdf, MS-03 인쇄본 3쪽, 식 3-5
- 기준 테스트: `doe-fully-restrained-thermal-stress`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "structure.fully-restrained-thermal-stress.v1",
  "inputs": {
    "elasticModulus": "? MPa",
    "expansionCoefficient": "? 1/K",
    "temperatureChange": "? K"
  }
}
```

</details>

<a id="structuresingle-dof-frequencyv1"></a>
### 1자유도 고유진동수 (Single-degree-of-freedom natural frequency)

`structure.single-dof-frequency.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
f_n=\frac{1}{2\pi}\sqrt{\frac{k}{m}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `stiffness` | 직선 강성 | N/m | 필수 |  |
| `mass` | 질량 | kg | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `naturalFrequency` | 진동수 | Hz |

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "structure.single-dof-frequency.v1",
  "inputs": {
    "stiffness": "? N/m",
    "mass": "? kg"
  }
}
```

</details>

<a id="structurethermal-displacementv1"></a>
### 발열에 의한 열변위 (Thermal displacement from heat generation)

`structure.thermal-displacement.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

선팽창계수, 온도 상승, 대상 길이로 축방향 열변위를 계산합니다.

```math
\Delta\ell = \rho\,\Delta t\,\ell
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `expansionCoefficient` | 선팽창계수 | 1/K | 필수 |  |
| `temperatureRise` | 온도차 | K | 필수 |  |
| `length` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `thermalDisplacement` | 길이 | m |

**가정**

- expansionCoefficient(ρ)는 단위를 붙인 선팽창계수입니다. 12 ppm/K, 12 µm/(m·K), 1.2e-5 1/K, 1.2e-5 1/°C는 같은 값입니다. 강재 볼스크류축은 12×10⁻⁶ /K를 씁니다.
- temperatureRise(Δt)는 60 K나 60 °C처럼 단위를 붙인 온도차입니다(절대 온도가 아닌 차이).
- 축 전체가 균일하게 승온한다고 가정하며, 구배가 있는 경우 구간별로 나누어 합산해야 합니다.

**적용 조건**

- 평가 길이 전체에 걸친 균일한 온도 상승

**한계**

- 온도 구배가 있으면 구간별 합산이 필요함

**근거**

- 평가 길이에 대한 나사축의 선형 열팽창.
- `SRC-BALLSCREW-01`: 운전 중 발열로 인한 열변위
- 기준 테스트: `thk-bs-horizontal-highspeed`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "structure.thermal-displacement.v1",
  "inputs": {
    "expansionCoefficient": "? 1/K",
    "temperatureRise": "? K",
    "length": "? mm"
  }
}
```

</details>
