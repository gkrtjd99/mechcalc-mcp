# 구조·진동

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../structure.md)

- [자세 변화(피칭·요잉)에 의한 위치 오차](#structureangular-offset-errorv1)
- [단축 평균 법선응력으로부터 축력](#structureaxial-force-from-average-stressv1)
- [대표 보 하중 조건의 최대 굽힘 모멘트](#structurebeam-max-momentv1)
- [하중과 처짐의 등가 강성](#structureequivalent-stiffnessv1)
- [완전 구속 막대의 열응력 크기](#structurefully-restrained-thermal-stressv1)
- [평면응력 주응력·최대 전단응력 (모어 원)](#structureprincipal-stressesv1)
- [1자유도 고유진동수](#structuresingle-dof-frequencyv1)
- [정적 파손 안전율 (최대전단·폰미세스·쿨롱-모어·수정 모어)](#structurestatic-failure-safetyv1)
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

<a id="structureprincipal-stressesv1"></a>
### 평면응력 주응력·최대 전단응력 (모어 원) (Plane-stress principal stresses and maximum shear stress (Mohr's circle))

`structure.principal-stresses.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

평면응력 상태 σx, σy, τxy의 주응력과 그 방향, 면내 최대 전단응력과 절대 최대 전단응력, 폰미세스 응력을 구하고, 주어진 각도만큼 회전한 요소의 응력도 줍니다.

```math
\sigma_{A,B}=\frac{\sigma_x+\sigma_y}{2}\pm\sqrt{\left(\frac{\sigma_x-\sigma_y}{2}\right)^2+\tau_{xy}^2},\quad \tan 2\phi_p=\frac{2\tau_{xy}}{\sigma_x-\sigma_y},\quad \tau_{\max}=\frac{\sigma_1-\sigma_3}{2}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `normalStressX` | 응력 | Pa | 선택 |  |
| `normalStressY` | 응력 | Pa | 선택 |  |
| `shearStressXY` | 응력 | Pa | 선택 |  |
| `rotationAngle` | 각도 | rad | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `principalStressA` | 응력 | Pa |
| `principalStressB` | 응력 | Pa |
| `principalStress1` | 응력 | Pa |
| `principalStress2` | 응력 | Pa |
| `principalStress3` | 응력 | Pa |
| `maximumInPlaneShearStress` | 응력 | Pa |
| `absoluteMaximumShearStress` | 응력 | Pa |
| `averageNormalStress` | 응력 | Pa |
| `principalAngle` | 각도 | rad |
| `maximumShearAngle` | 각도 | rad |
| `vonMisesStress` | 응력 | Pa |
| `rotatedNormalStressX` | 응력 | Pa |
| `rotatedNormalStressY` | 응력 | Pa |
| `rotatedShearStress` | 응력 | Pa |

**가정**

- 평면응력: σz = τxz = τyz = 0입니다. 인장이 양(+)입니다. τxy는 +x 면에서 +y 방향으로 작용할 때(x 면에서 반시계 방향) 양이며, 모어 원 스케치에서 x 면에 시계 방향으로 그린 전단은 여기서 음입니다. 빠진 성분은 0으로 봅니다.
- principalStressA ≥ principalStressB는 두 면내 주응력이고, principalStress1 ≥ principalStress2 ≥ principalStress3은 면외 주응력 0을 포함해 크기순으로 정렬한 값입니다.
- principalAngle φp는 x축에서 principalStressA 방향까지의 각도로, 반시계 방향이 양이며 −90°~90° 범위입니다. 면내 최대 전단이 작용하는 면은 φp ± 45°에 있고(maximumShearAngle = φp + 45°, 같은 범위로 환산), 그 면에는 평균 수직응력 (σx + σy)/2가 작용합니다.
- maximumInPlaneShearStress는 τ12 = (σA − σB)/2입니다. σA와 σB의 부호가 같으면 절대 최대 전단응력 (σ1 − σ3)/2가 더 크며, 파손 이론에는 이 값을 써야 합니다.
- rotationAngle(선택)은 요소를 반시계 방향으로 φ만큼 회전시켜 회전한 면의 σx', σy', τx'y'를 줍니다.
- 항복 또는 파단에 대한 안전율은 structure.static-failure-safety.v1에서 구합니다.

**적용 조건**

- 평면응력 상태(세 번째 면에 응력이 없음)에 있는 부품의 한 점, 예를 들어 자유 표면

**한계**

- 평면응력만 다루며, 일반 3차원 응력 상태는 풀지 않습니다
- 그 점의 응력은 사용자가 주며, 응력집중은 적용하지 않습니다

**근거**

- 회전각 φ에 대한 평면응력 변환 σx', σy', τx'y', 면내 주응력 (σx+σy)/2 ± √(((σx−σy)/2)² + τxy²), 주응력 방향 tan 2φp = 2τxy/(σx−σy), φp ± 45°의 면내 극값 전단면, 그리고 0인 세 번째 주응력을 포함한 세 주전단응력(가장 큰 값이 절대 최대 전단응력)을 구합니다. 예제 3–4(35°에서 σx' = −41.7, σy' = −38.3, τx'y' = −170.9 MPa), 예제 3–5(σ1 = 104, σ2 = −24, τ = 64 MPa, φp = 시계 방향 25.7°, φs = 반시계 방향 19.3°), 예제 3–6(τ12 = 64.0 kpsi, 절대 최대 τ13 = 82.0 kpsi)을 재현합니다.
- `SRC-SHIGLEY-MED-2024-01`: R. G. Budynas, J. K. Nisbett, Shigley's Mechanical Engineering Design, 2024 release (McGraw Hill), 3–6, 3–7절, 식 (3–10)~(3–17), (3–19), 예제 3–4, 3–5, 3–6, 103–111쪽
- 기준 테스트: `test_principal_stresses_shigley_example_3_5`, `test_principal_stresses_rotation_shigley_example_3_4`, `test_principal_stresses_absolute_maximum_shear_example_3_6`, `test_principal_stresses_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "structure.principal-stresses.v1",
  "inputs": {
    "normalStressX": "? MPa  (optional)",
    "normalStressY": "? MPa  (optional)",
    "shearStressXY": "? MPa  (optional)",
    "rotationAngle": "? rad  (optional)"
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

<a id="structurestatic-failure-safetyv1"></a>
### 정적 파손 안전율 (최대전단·폰미세스·쿨롱-모어·수정 모어) (Static failure safety factor: maximum shear, distortion energy, Coulomb-Mohr, modified Mohr)

`structure.static-failure-safety.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

정하중을 받는 응력 상태의 안전율을 구합니다. 연성 재료는 최대 전단응력설과 변형에너지설(폰미세스), 압축 항복강도가 다르면 연성 쿨롱-모어 이론, 취성 재료는 취성 쿨롱-모어와 수정 모어 이론을 쓰며, 입력은 σx, σy, τxy 또는 주응력입니다.

```math
n_{MSS}=\frac{S_y}{\sigma_1-\sigma_3},\quad n_{DE}=\frac{S_y}{\sigma'},\quad \frac{\sigma_1}{S_{yt}}-\frac{\sigma_3}{S_{yc}}=\frac{1}{n},\quad \frac{(S_{uc}-S_{ut})\sigma_A}{S_{uc}S_{ut}}-\frac{\sigma_B}{S_{uc}}=\frac{1}{n}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `normalStressX` | 응력 | Pa | 선택 |  |
| `normalStressY` | 응력 | Pa | 선택 |  |
| `shearStressXY` | 응력 | Pa | 선택 |  |
| `principalStress1` | 응력 | Pa | 선택 |  |
| `principalStress2` | 응력 | Pa | 선택 |  |
| `principalStress3` | 응력 | Pa | 선택 |  |
| `yieldStrength` | 응력 | Pa | 선택 |  |
| `compressiveYieldStrength` | 응력 | Pa | 선택 |  |
| `ultimateTensileStrength` | 응력 | Pa | 선택 |  |
| `ultimateCompressiveStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `principalStress1` | 응력 | Pa |
| `principalStress2` | 응력 | Pa |
| `principalStress3` | 응력 | Pa |
| `vonMisesStress` | 응력 | Pa |
| `maximumShearStress` | 응력 | Pa |
| `distortionEnergySafetyFactor` | 비율 | – |
| `maximumShearSafetyFactor` | 비율 | – |
| `shearYieldStrength` | 응력 | Pa |
| `coulombMohrSafetyFactor` | 비율 | – |
| `coulombMohrShearYieldStrength` | 응력 | Pa |
| `brittleCoulombMohrSafetyFactor` | 비율 | – |
| `modifiedMohrSafetyFactor` | 비율 | – |

**가정**

- 응력 상태는 normalStressX, normalStressY, shearStressXY(평면응력, 빠진 성분은 0) 또는 principalStress1, principalStress2, principalStress3(순서 무관, 빠진 값은 0)으로 줍니다. 인장이 양이며, 주응력은 σ1 ≥ σ2 ≥ σ3 순으로 정렬해 보고합니다.
- 연성 재료(파단 진변형률이 약 0.05 초과): yieldStrength를 줍니다. 출처가 권하는 것은 변형에너지 안전율 Sy/σ'이며, 최대 전단응력 안전율 Sy/(σ1 − σ3)은 더 보수적입니다. shearYieldStrength는 Ssy = 0.577·Sy입니다.
- 압축 항복강도가 인장 항복강도와 다르면 compressiveYieldStrength도 주어 연성 쿨롱-모어 안전율 1/n = σ1/Syt − σ3/Syc와 Ssy = Syt·Syc/(Syt + Syc)를 구합니다.
- 취성 재료(주철 등): ultimateTensileStrength와 ultimateCompressiveStrength를 양수로 줍니다. 취성 쿨롱-모어 안전율은 보수적이고, 수정 모어 안전율이 시험 데이터에 더 잘 맞습니다. 출처와 같이 평면응력에만 적용하며, σA ≥ σB는 0이 아닌 두 주응력입니다.
- 응력은 위험 지점의 값이며, 응력집중이 있으면 이미 반영된 값이어야 합니다(출처는 정하중의 취성 재료에는 응력집중을 적용하고, 연성 재료에는 보통 적용하지 않습니다). 피로는 다루지 않습니다.
- 기준 응력이 0이거나 그 기준으로는 파손되지 않는 상태(예: 변형에너지설에서 같은 크기의 3축 인장)이면 안전율은 무한대입니다.

**적용 조건**

- 등방성 재료(연성 또는 취성)의 정하중(피로 아님)

**한계**

- 피로, 충격, 연성 부품의 응력집중은 다루지 않습니다
- 취성 기준은 출처와 같이 평면응력에만 적용합니다
- 어떤 기준을 쓸지는 사용자가 정합니다. 출처는 연성 재료에 변형에너지설, 취성 재료에 수정 모어 이론을 권합니다

**근거**

- 크기순 주응력 σ1 ≥ σ2 ≥ σ3으로 정적 안전율을 구합니다: 최대 전단응력설 n = Sy/(σ1 − σ3), 폰미세스 응력 σ'에 의한 변형에너지설 n = Sy/σ', 연성 쿨롱-모어 1/n = σ1/Syt − σ3/Syc(Ssy = Syt·Syc/(Syt + Syc)), 그리고 평면응력의 취성 재료에는 사분면별 취성 쿨롱-모어와 수정 모어 설계식을 씁니다. 예제 5–1 (b)~(e)((c)의 경우 σ' = 87.6 kpsi, DE n = 1.14, MSS n = 1.02), 예제 5–2(쿨롱-모어 n = 1.10, Ssy = 82.4 MPa), 예제 5–5(취성 쿨롱-모어 167 lbf, 수정 모어 176 lbf에서 파단)를 재현합니다.
- `SRC-SHIGLEY-MED-2024-01`: R. G. Budynas, J. K. Nisbett, Shigley's Mechanical Engineering Design, 2024 release (McGraw Hill), 5–4~5–6절, 식 (5–3), (5–12), (5–13), (5–15), (5–19), (5–21), (5–26), (5–27), 예제 5–1, 5–2, 259–270쪽
- `SRC-SHIGLEY-MED-2024-01`: R. G. Budynas, J. K. Nisbett, Shigley's Mechanical Engineering Design, 2024 release (McGraw Hill), 5–9, 5–10절, 식 (5–31), (5–32), 예제 5–5, 275–278쪽
- 기준 테스트: `test_failure_ductile_shigley_example_5_1`, `test_failure_coulomb_mohr_shigley_example_5_2`, `test_failure_brittle_shigley_example_5_5`, `test_failure_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "structure.static-failure-safety.v1",
  "inputs": {
    "normalStressX": "? MPa  (optional)",
    "normalStressY": "? MPa  (optional)",
    "shearStressXY": "? MPa  (optional)",
    "principalStress1": "? MPa  (optional)",
    "principalStress2": "? MPa  (optional)",
    "principalStress3": "? MPa  (optional)",
    "yieldStrength": "? MPa  (optional)",
    "compressiveYieldStrength": "? MPa  (optional)",
    "ultimateTensileStrength": "? MPa  (optional)",
    "ultimateCompressiveStrength": "? MPa  (optional)"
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
