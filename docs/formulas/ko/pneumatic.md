# 공압

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../pneumatic.md)

- [복동 실린더 표준 공기 소비량](#pneumaticair-consumptionv2)
- [공압 실린더 내경 선정 (A = F/(p·η))](#pneumaticbore-from-forcev1)
- [단로드 공압 실린더 유효 면적](#pneumaticcylinder-areasv2)
- [일정 챔버 상태를 가정한 실린더 이상 속도](#pneumaticflow-speed-upper-boundv2)
- [완전기체 음속 임계 압력비](#pneumaticisentropic-critical-pressure-ratiov1)
- [ISO 6358 소닉 컨덕턴스 표준 유량](#pneumaticiso6358-flowv2)
- [실린더 이동부 운동 에너지](#pneumatickinetic-energyv1)
- [공압 실린더 순추력](#pneumaticnet-forcev2)
- [압축공기 리시버 탱크 용량, 충전 시간, 공급 시간](#pneumaticreceiver-sizingv1)
- [목표 이동시간 기반 평균 표준 유량](#pneumaticrequired-average-flowv2)
- [공압 실린더 이론 추력](#pneumatictheoretical-forcev1)

<a id="pneumaticair-consumptionv2"></a>
### 복동 실린더 표준 공기 소비량 (Double-acting cylinder standard air consumption)

`pneumatic.air-consumption.v2` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

```math
V_N=V_w\frac{P_{\mathrm{abs}}}{P_N}\frac{T_N}{T_w}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `extendArea` | 면적 | m² | 선택 |  |
| `boreDiameter` | 길이 | m | 선택 |  |
| `rodDiameter` | 길이 | m | 선택 |  |
| `retractArea` | 면적 | m² | 선택; 기본값은 `extendArea`과 같음 |  |
| `stroke` | 길이 | m | 필수 |  |
| `workingGaugePressure` | 압력 | Pa (gauge) | 필수 |  |
| `cyclesPerMinute` | 진동수 | Hz | 선택 |  |
| `standardAbsolutePressure` | 압력 | Pa (absolute) | 선택; 기본값 100000 Pa |  |
| `ambientAbsolutePressure` | 압력 | Pa (absolute) | 선택; 기본값 101325 Pa |  |
| `workingTemperature` | 온도 | K | 선택; 기본값 293.15 K |  |
| `standardTemperature` | 온도 | K | 선택; 기본값 293.15 K |  |
| `deadVolume` | 체적 | m³ | 선택; 기본값 0 m³ |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `extendAreaUsed` | 면적 | m² |
| `retractAreaUsed` | 면적 | m² |
| `extendStandardVolume` | 표준 체적 | m³(std) |
| `retractStandardVolume` | 표준 체적 | m³(std) |
| `standardVolumePerCycle` | 표준 체적 | m³(std) |
| `standardFlow` | 표준 유량 | m³(std)/s |

**가정**

- 이상기체와 등온 충전을 사용합니다. 표준 상태와 작동 온도를 입력 또는 명시적 기본 상수로 둡니다.
- deadVolume은 한 사이클의 추가 체적을 신장·복귀에 절반씩 나눠 그 전체를 작동 절대압 상태로 환산합니다. 잔류 공기와 배관의 초기압력·배기 조건은 모델링하지 않습니다.
- 배관 등 잔류 공기가 있는 실제 공급 소비량과 다를 수 있으므로 이 추가 체적의 의미와 충전 조건을 별도 검토해야 합니다.
- retractArea는 기본값이 extendArea와 같습니다. 이는 피스톤 로드를 무시하므로 후진 소비량을 크게 잡습니다(공급 용량 산정에는 안전한 쪽). 단로드 실린더는 pneumatic.cylinder-areas.v2로 retractArea = π(D²−d²)/4를 구해 넣으십시오.
- 면적 대신 boreDiameter D와 rodDiameter d를 줄 수 있습니다. extendArea = πD²/4, retractArea = π(D²−d²)/4로 구해 extendAreaUsed와 retractAreaUsed로 보여 줍니다. rodDiameter가 없으면 위와 같이 후진 면적도 πD²/4로 봅니다.
- cyclesPerMinute는 선택 입력입니다. 없으면 행정당·사이클당 표준 체적을 계산하고 standardFlow는 빠집니다.

**적용 조건**

- 등온 이상기체 근사
- 표준 상태 압력과 주위 절대압을 명시적으로 지정함

**한계**

- 추가 사공간(dead volume)은 각 행정에 균등하게 배분하고, 그 전체 체적을 작동 절대압 기준으로 환산함
- 잔류 공기, 배관 초기 압력, 배기 조건은 모델링하지 않으므로 실제 공급 소비량은 다를 수 있음

**근거**

- 챔버 행정 체적을 지정된 표준 압력·온도 기준으로 이상기체 환산.
- `SRC-PNEUMATIC-02`: 공기 소비량 및 필요 유량 계산 절차
- `SRC-PNEUMATIC-05`: 실린더 공기 소비량 예제 및 컴프레서 용량 안내
- 기준 테스트: `test_air_consumption_retract_area_defaults_to_extend_area`, `test_air_consumption_given_retract_area_is_used`, `test_air_consumption_from_bore_and_rod`, `test_side_outputs_left_out_elsewhere`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.air-consumption.v2",
  "inputs": {
    "extendArea": "? m²  (optional)",
    "boreDiameter": "? mm  (optional)",
    "rodDiameter": "? mm  (optional)",
    "retractArea": "? m²  (optional; defaults to extendArea)",
    "stroke": "? mm",
    "workingGaugePressure": "? bar(g)",
    "cyclesPerMinute": "? Hz  (optional)",
    "standardAbsolutePressure": "100000 Pa(a)  (optional; default 100000 Pa(a))",
    "ambientAbsolutePressure": "101325 Pa(a)  (optional; default 101325 Pa(a))",
    "workingTemperature": "293.15 K  (optional; default 293.15 K)",
    "standardTemperature": "293.15 K  (optional; default 293.15 K)",
    "deadVolume": "0 m³  (optional; default 0 m³)"
  }
}
```

</details>

<a id="pneumaticbore-from-forcev1"></a>
### 공압 실린더 내경 선정 (A = F/(p·η)) (Pneumatic cylinder bore from the required force)

`pneumatic.bore-from-force.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

작업에 필요한 실린더 내경입니다. 사용 게이지 압력과 부하율로 필요한 힘을 내는 피스톤 면적 A = F/(p·η), 그 면적의 최소 내경, 그 이상인 가장 작은 표준 내경과 그때의 이론 추력·부하율을 구합니다. 전진은 피스톤 면, 후진은 로드를 뺀 고리 면적을 씁니다.

```math
A=\frac{F}{p\,\eta},\quad D_{\min}=\sqrt{\frac{4A}{\pi}+d^2}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `requiredForce` | 힘 | N | 선택 |  |
| `loadMass` | 질량 | kg | 선택 |  |
| `gaugePressure` | 압력 | Pa (gauge) | 필수 |  |
| `loadFactor` | 비율 | – | 선택 |  |
| `operation` | 텍스트 | – | 선택 | `static`, `guided-horizontal`, `moving-load` |
| `direction` | 텍스트 | – | 선택 | `extend`, `retract` |
| `rodDiameter` | 길이 | m | 선택 |  |
| `candidateBoreDiameter` | 길이 | m | 선택 |  |
| `candidateRodDiameter` | 길이 | m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `requiredForce` | 힘 | N |
| `loadFactorUsed` | 비율 | – |
| `requiredArea` | 면적 | m² |
| `minimumBoreDiameter` | 길이 | m |
| `standardBoreDiameter` | 길이 | m |
| `rodDiameterUsed` | 길이 | m |
| `theoreticalForceAtStandardBore` | 힘 | N |
| `loadRatioAtStandardBore` | 비율 | – |
| `candidateTheoreticalForce` | 힘 | N |
| `candidateLoadRatio` | 비율 | – |
| `candidateVerdict` | 텍스트 | – |

**가정**

- requiredForce를 주거나, 실린더가 무게를 받는 부하라면 loadMass를 줍니다. loadMass는 F = m·g(g = 9.80665 m/s²)로 환산합니다. 가이드 위를 수평으로 움직이는 부하라면 마찰력이 아니라 SMC 가이드의 보수적인 잡는 법입니다.
- 부하율 η는 이론 추력 중 작업에 쓸 수 있는 비율입니다. loadFactor를 주거나, operation으로 SMC 가이드 값을 고릅니다: static(클램프, 저속 압입) 0.7, guided-horizontal(가이드 위 수평 이동) 1, moving-load(수직·수평으로 부하 이동) 0.5. 둘 다 없으면 moving-load(0.5)를 씁니다. 고속이면 가이드는 0.4 이하로 더 낮추라고 합니다.
- gaugePressure는 실린더에 걸리는 게이지 압력입니다. SMC 가이드는 레귤레이터를 공급 압력의 약 85 %로 잡습니다.
- direction 'extend'(기본)는 피스톤 면적 전체를, 'retract'는 로드를 뺀 고리 면적을 씁니다. rodDiameter를 주면 모든 내경에 그 로드를, 없으면 각 표준 내경의 로드(25 mm까지 ISO 6432, 32 mm부터 ISO 15552)를 씁니다. 같은 부하를 밀고 당기기도 한다면 후진 기준으로 선정합니다.
- 표준 내경은 8, 10, 12, 16, 20, 25(ISO 6432)와 32, 40, 50, 63, 80, 100, 125, 160, 200, 250, 320 mm(ISO 15552)입니다. 카탈로그 시리즈마다 내경이나 로드가 다를 수 있으니 결과를 카탈로그와 맞춰 보세요.
- 힘만 봅니다. 행정 끝 쿠션, 로드 횡하중, 로드 좌굴, 속도에 필요한 공기량은 따로 확인합니다(pneumatic.kinetic-energy, pneumatic.rod-buckling, pneumatic.air-consumption).
- 생각해 둔 보어가 있으면 candidateBoreDiameter로 확인할 수 있습니다. 그 보어의 이론 추력 p·A_eff, 그때의 부하율 F/F_th, 부하율이 부하 계수 η 이하이면 'sufficient', 아니면 'insufficient'인 candidateVerdict를 표준 보어와 함께 보여 줍니다. 후진 쪽은 candidateRodDiameter, 없으면 rodDiameter, 그것도 없으면 그 보어의 표준 로드를 씁니다.

**적용 조건**

- 사용 압력이 정해진 복동 공압 실린더를 힘으로 선정할 때

**한계**

- 행정 끝 충격, 로드 횡하중, 좌굴, 속도는 확인하지 않음
- 표준 내경과 로드는 ISO 6432·ISO 15552 기준이며 카탈로그 시리즈는 다를 수 있음

**근거**

- 힘, 게이지 압력, 부하율로 필요한 피스톤 면적 A = F/(p·η)을 구하고, 피스톤 면(전진) 또는 로드를 뺀 고리 면적(후진)이 그 이상인 가장 작은 표준 내경을 고릅니다. SMC 선정 예제의 내경 세 가지를 재현합니다: 1000 N 전진, 0.5 MPa, η 0.7에서 63 mm, 30 kg 후진, 0.4 MPa, η 1에서 40 mm, 100 kg 들어올림 후진, 0.5 MPa, η 0.5에서 80 mm. 용도별 부하율도 같은 가이드의 값입니다. 내경·로드 계열은 ISO 6432와 ISO 15552의 치수표로, 흔히 인용되는 값을 썼고 규격 원문은 열어 보지 않았습니다.
- `SRC-SMC-CYLINDER-SELECTION-01`: https://ca01.smcworld.com/catalog/BEST-technical-data-en/pdf/6-2-1-m21-43-tech_en.pdf, 'Air Cylinders Model Selection', Step 1 부하율 표와 예제 1~3
- 기준 테스트: `test_bore_from_force_smc_examples`, `test_bore_from_force_given_rod_and_load_factor`, `test_bore_from_force_input_errors`, `test_bore_from_force_checks_a_candidate_bore`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.bore-from-force.v1",
  "inputs": {
    "requiredForce": "? N  (optional)",
    "loadMass": "? kg  (optional)",
    "gaugePressure": "? bar(g)",
    "loadFactor": "?  (optional)",
    "operation": "static | guided-horizontal | moving-load  (optional)",
    "direction": "extend | retract  (optional)",
    "rodDiameter": "? mm  (optional)",
    "candidateBoreDiameter": "? mm  (optional)",
    "candidateRodDiameter": "? mm  (optional)"
  }
}
```

</details>

<a id="pneumaticcylinder-areasv2"></a>
### 단로드 공압 실린더 유효 면적 (Single-rod pneumatic cylinder effective areas)

`pneumatic.cylinder-areas.v2` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
A_{\mathrm{ext}}=\frac{\pi D^2}{4},\quad A_{\mathrm{ret}}=\frac{\pi(D^2-d^2)}{4}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `boreDiameter` | 길이 | m | 필수 |  |
| `rodDiameter` | 길이 | m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `extendArea` | 면적 | m² |
| `retractArea` | 면적 | m² |
| `rodArea` | 면적 | m² |

**가정**

- rodDiameter는 선택 입력입니다. 없으면 전진 면적만 나옵니다.

**적용 조건**

- 편로드 원형 실린더

**한계**

- 특수한 피스톤 형상은 제조사 유효 단면적을 사용함

**근거**

- 원형 피스톤 면적과 환형 복귀측 면적.
- `SRC-PNEUMATIC-03`: Festo 이론 전진·복귀 추력 제품 데이터
- 기준 테스트: `festo-32mm-force`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.cylinder-areas.v2",
  "inputs": {
    "boreDiameter": "? mm",
    "rodDiameter": "? mm  (optional)"
  }
}
```

</details>

<a id="pneumaticflow-speed-upper-boundv2"></a>
### 일정 챔버 상태를 가정한 실린더 이상 속도 (Ideal cylinder speed assuming constant chamber conditions)

`pneumatic.flow-speed-upper-bound.v2` · 참고용 · **estimate_only** (대략적인 선정용 추정)

표준 유량을 챔버 상태의 체적 유량으로 환산해 면적으로 나눈 조건부 이상 속도입니다.

```math
Q_w=Q_N\frac{P_N}{P_m}\frac{T_m}{T_N},\quad v_{\mathrm{ideal}}=\frac{Q_w}{A},\quad t_{\mathrm{ideal}}=\frac{h}{v_{\mathrm{ideal}}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `availableStandardFlow` | 표준 유량 | m³(std)/s | 필수 |  |
| `effectiveArea` | 면적 | m² | 선택 |  |
| `boreDiameter` | 길이 | m | 선택 |  |
| `rodDiameter` | 길이 | m | 선택 |  |
| `direction` | 텍스트 | – | 선택 | `extend`, `retract` |
| `meanChamberGaugePressure` | 압력 | Pa (gauge) | 필수 |  |
| `stroke` | 길이 | m | 선택 |  |
| `standardAbsolutePressure` | 압력 | Pa (absolute) | 선택; 기본값 100000 Pa |  |
| `ambientAbsolutePressure` | 압력 | Pa (absolute) | 선택; 기본값 101325 Pa |  |
| `chamberTemperature` | 온도 | K | 선택; 기본값 293.15 K |  |
| `standardTemperature` | 온도 | K | 선택; 기본값 293.15 K |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `effectiveAreaUsed` | 면적 | m² |
| `idealSpeedUpperBound` | 속도 | m/s |
| `idealMoveTimeLowerBound` | 시간 | s |
| `workingVolumetricFlow` | 체적 유량 | m³/s |

**가정**

- 챔버 압력과 온도가 일정한 준정상 상태이며 유입 기체의 체적 유량이 피스톤 체적 변화에 대응합니다.
- 압축 기체의 팽창·저장, 배출측 압력 변화, 배관 동특성, 쿠션, 마찰, stick-slip을 포함하지 않습니다.
- 출력 이름에 upper/lower가 남아 있지만 이 결과는 실제 속도의 보편적 상한이나 이동시간의 하한이 아니며, 그 자체로 설계 요구사항의 합격·기각에 사용할 수 없습니다.
- effectiveArea를 주거나 boreDiameter D를 주세요. 그러면 direction이 'extend'(기본값)일 때 피스톤 면 πD²/4, 'retract'일 때 환형 면 π(D²−d²)/4를 쓰며, 'retract'에는 rodDiameter d가 필요합니다. 사용한 면적은 effectiveAreaUsed로 보여 줍니다.
- stroke는 선택 입력입니다. 없으면 이상 속도와 작동 유량을 계산하고 idealMoveTimeLowerBound는 빠집니다.

**적용 조건**

- 챔버 압력·온도가 일정하고 유입 유량이 피스톤 변위와 일치함
- 챔버 게이지압, 주위 절대압, 표준 상태 압력이 주어짐

**한계**

- 기존 출력 이름과 달리, 보편적인 속도 상한이나 이동 시간 하한을 확정하지 않음
- 이 추정값만으로 요구사항의 합격·불합격을 판단하지 말 것
- 과도 상태의 기체 팽창·압축, 배기, 배관, 미터아웃 제어, 쿠션, 씰 마찰은 제외함

**근거**

- 표준 유량을 지정 압력·온도에서의 챔버 유량으로 환산한 뒤 피스톤 면적으로 나누어 정상 상태 이상(ideal) 추정값을 구함.
- `SRC-PNEUMATIC-02`: 유량 및 압력손실 기준 선정; 실제 장비는 사이징 계산과 다를 수 있음
- `SRC-PNEUMATIC-07`: SMC 선정 절차는 평균 속도, 최대 속도, 행정 끝 속도를 구분함
- 기준 테스트: `pneumatic-flow-speed-upper-bound`, `test_ideal_cylinder_speed_from_bore`, `test_side_outputs_left_out_elsewhere`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.flow-speed-upper-bound.v2",
  "inputs": {
    "availableStandardFlow": "? m³(std)/s",
    "effectiveArea": "? m²  (optional)",
    "boreDiameter": "? mm  (optional)",
    "rodDiameter": "? mm  (optional)",
    "direction": "extend | retract  (optional)",
    "meanChamberGaugePressure": "? bar(g)",
    "stroke": "? mm  (optional)",
    "standardAbsolutePressure": "100000 Pa(a)  (optional; default 100000 Pa(a))",
    "ambientAbsolutePressure": "101325 Pa(a)  (optional; default 101325 Pa(a))",
    "chamberTemperature": "293.15 K  (optional; default 293.15 K)",
    "standardTemperature": "293.15 K  (optional; default 293.15 K)"
  }
}
```

</details>

<a id="pneumaticisentropic-critical-pressure-ratiov1"></a>
### 완전기체 음속 임계 압력비 (Perfect gas sonic critical pressure ratio)

`pneumatic.isentropic-critical-pressure-ratio.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
\frac{p_*}{p_t}=\left(\frac{2}{\gamma+1}\right)^{\frac{\gamma}{\gamma-1}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `specificHeatRatio` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `criticalPressureRatio` | 비율 | – |

**가정**

- 열량적으로 완전한 이상기체의 등엔트로피 유동이며 목에서 마하 수는 1입니다.
- 압력비의 분모는 상류 정체 절대압입니다.

**적용 조건**

- 열량적 완전 이상기체
- 등엔트로피 유동; gamma > 1
- 목(throat) 마하수 1 및 상류 정체압

**한계**

- 실제 부품에 대한 ISO 6358 경험적 임계 압력비가 아님
- 충격파, 마찰, 열전달은 모델링하지 않음

**근거**

- 지정 비열비에서 마하 1일 때의 NASA 등엔트로피 압력 관계식.
- `SRC-NASA-ISENTROPIC-01`: https://www.grc.nasa.gov/www/k-12/airplane/isentrop.html, 식 6 및 별표(*) 조건 M=1
- 기준 테스트: `nasa-isentropic-mach-one`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.isentropic-critical-pressure-ratio.v1",
  "inputs": {
    "specificHeatRatio": "?"
  }
}
```

</details>

<a id="pneumaticiso6358-flowv2"></a>
### ISO 6358 소닉 컨덕턴스 표준 유량 (ISO 6358 sonic conductance standard flow rate)

`pneumatic.iso6358-flow.v2` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
Q=600C(P_1+0.1)\sqrt{\frac{293}{273+t}}\,\phi(r,b)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `upstreamGaugePressure` | 압력 | Pa (gauge) | 필수 |  |
| `downstreamGaugePressure` | 압력 | Pa (gauge) | 필수 |  |
| `sonicConductance` | 수 | – | 필수 |  |
| `criticalPressureRatio` | 수 | – | 필수 |  |
| `temperature` | 온도 | K | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `standardFlow` | 표준 유량 | m³(std)/s |
| `pressureRatio` | 비율 | – |
| `flowFactor` | 비율 | – |

**가정**

- P1과 P2는 MPa 게이지 압력입니다.
- C는 dm³/(s·bar)입니다.
- 출력은 dm³/min(ANR)입니다.

**적용 조건**

- 공기
- 상류 압력이 하류 압력 이상인 순방향 유동
- 상류·하류 절대압 비
- 지정 기준 온도

**한계**

- 카탈로그 C와 b는 전체 유로에 해당하는 값이어야 함
- 역방향 유동은 방향별 C·b 데이터나 별도 모델이 필요함

**근거**

- SMC 공학 단위 형식의 ISO 6358 음속 컨덕턴스 C와 임계 압력비 b 유량 관계식.
- `SRC-STD-03`: ISO 6358-1 공압 유량 특성
- `SRC-PNEUMATIC-06`: SMC C/b 유량 계산 예제: 420 dm³/min (ANR)
- 기준 테스트: `smc-iso6358-420-anr`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.iso6358-flow.v2",
  "inputs": {
    "upstreamGaugePressure": "? bar(g)",
    "downstreamGaugePressure": "? bar(g)",
    "sonicConductance": "?",
    "criticalPressureRatio": "?",
    "temperature": "? K"
  }
}
```

</details>

<a id="pneumatickinetic-energyv1"></a>
### 실린더 이동부 운동 에너지 (Kinetic energy of cylinder moving parts)

`pneumatic.kinetic-energy.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
E_k=\frac{1}{2}mv^2
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `movingMass` | 질량 | kg | 필수 |  |
| `speed` | 속도 | m/s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `kineticEnergy` | 에너지 | J |

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.kinetic-energy.v1",
  "inputs": {
    "movingMass": "? kg",
    "speed": "? m/s"
  }
}
```

</details>

<a id="pneumaticnet-forcev2"></a>
### 공압 실린더 순추력 (Pneumatic cylinder net thrust)

`pneumatic.net-force.v2` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

```math
F_{\mathrm{net}}=p_{\mathrm{drive}}A_{\mathrm{drive}}-p_{\mathrm{back}}A_{\mathrm{back}}-F_f-F_{\mathrm{ext}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `drivePressure` | 압력 | Pa (gauge) | 필수 |  |
| `backPressure` | 압력 | Pa (gauge) | 선택; 기본값 0 Pa |  |
| `driveArea` | 면적 | m² | 선택 |  |
| `backArea` | 면적 | m² | 선택 |  |
| `boreDiameter` | 길이 | m | 선택 |  |
| `rodDiameter` | 길이 | m | 선택 |  |
| `direction` | 텍스트 | – | 선택 | `extend`, `retract` |
| `frictionForce` | 힘 | N | 필수 |  |
| `externalResistingForce` | 힘 | N | 선택; 기본값 0 N |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `driveAreaUsed` | 면적 | m² |
| `backAreaUsed` | 면적 | m² |
| `drivePressureForce` | 힘 | N |
| `backPressureForce` | 힘 | N |
| `netForce` | 힘 | N |

**가정**

- backPressure는 기본값 0(게이지)으로, 배기 쪽이 대기에 열려 있다고 봅니다. backArea는 배압이 있을 때만 필요합니다.
- driveArea와 backArea를 주거나, boreDiameter와 rodDiameter를 주세요. direction이 'extend'(기본값)이면 구동 쪽은 피스톤 면 πD²/4, 배압 쪽은 환형 면 π(D²−d²)/4이고, 'retract'이면 반대입니다. 사용한 면적도 함께 보여 줍니다.

**적용 조건**

- 챔버 게이지압과 방향별 면적을 알고 있음

**한계**

- 마찰은 입력값이거나 카탈로그 기반 추정값임

**근거**

- 구동측 챔버 압력에 의한 힘에서 배압측 챔버 압력에 의한 힘, 마찰, 외부 저항 하중을 뺀 값.
- `SRC-PNEUMATIC-01`: 실린더 힘 평형 및 사용 조건
- 기준 테스트: `test_cylinder_force_from_bore_and_rod`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.net-force.v2",
  "inputs": {
    "drivePressure": "? bar(g)",
    "backPressure": "0 Pa(g)  (optional; default 0 Pa(g))",
    "driveArea": "? m²  (optional)",
    "backArea": "? m²  (optional)",
    "boreDiameter": "? mm  (optional)",
    "rodDiameter": "? mm  (optional)",
    "direction": "extend | retract  (optional)",
    "frictionForce": "? N",
    "externalResistingForce": "0 N  (optional; default 0 N)"
  }
}
```

</details>

<a id="pneumaticreceiver-sizingv1"></a>
### 압축공기 리시버 탱크 용량, 충전 시간, 공급 시간 (Compressed-air receiver volume, pump-up time and supply time)

`pneumatic.receiver-sizing.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

대기압의 자유 공기 기준으로 압축공기 리시버 탱크를 정합니다: 압축기에 맞는 최소 탱크 용량 V = D·(1 min)·p_i/p_d(1분간 토출량을 토출 압력으로 압축한 부피), 압력 범위를 채우는 충전 시간 t = V·Δp/(p_a·D), 탱크만으로 공기 소비량 c를 그 범위 동안 대는 공급 시간 t_s = V·Δp/(p_a·c), 정한 시간 동안 소비량을 대는 데 필요한 용량 V = t_s·c·p_a/Δp를 구합니다.

```math
V_\mathrm{min}=\frac{D\,(1\,\mathrm{min})\,p_i}{p_d},\quad t=\frac{V\,(p_\mathrm{upper}-p_\mathrm{lower})}{p_a\,D\,e},\quad t_s=\frac{V\,(p_\mathrm{upper}-p_\mathrm{lower})}{p_a\,c}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `atmosphericPressure` | 압력 | Pa (absolute) | 선택; 기본값 101325 Pa |  |
| `compressorFreeAirDelivery` | 체적 유량 | m³/s | 선택 |  |
| `compressorDisplacement` | 체적 유량 | m³/s | 선택 |  |
| `volumetricEfficiency` | 비율 | – | 선택 |  |
| `compressorDischargePressure` | 압력 | Pa (absolute) | 선택 |  |
| `receiverVolume` | 체적 | m³ | 선택 |  |
| `upperPressure` | 압력 | Pa (gauge) | 선택 |  |
| `lowerPressure` | 압력 | Pa (gauge) | 선택 |  |
| `airDemand` | 체적 유량 | m³/s | 선택 |  |
| `supplyDuration` | 시간 | s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `minimumReceiverVolume` | 체적 | m³ |
| `pumpUpTime` | 시간 | s |
| `supplyTime` | 시간 | s |
| `requiredReceiverVolume` | 체적 | m³ |

**가정**

- 등온 충전·방출이며 누설은 없다고 봅니다. 자유 공기(압축기 토출량과 소비량)는 atmosphericPressure의 공기이며, 이는 압축기 흡입 압력이기도 합니다. atmosphericPressure를 주지 않으면 표준 대기압 101.325 kPa(a)를 씁니다.
- 압축기는 compressorFreeAirDelivery로 주거나, compressorDisplacement를 volumetricEfficiency와 함께 주세요(다단 압축기는 1단 행정 체적). 최소 용량 규칙은 핸드북대로 주어진 용량, 즉 자유 공기 토출량이나 행정 체적 자체를 씁니다.
- upperPressure와 lowerPressure는 탱크의 압력 범위로 게이지('8 bar(g)')나 절대('9 bar(a)')로 줍니다. 예를 들어 압력 스위치의 차단·투입 압력이나 공구가 필요로 하는 최저 압력입니다. 충전 시간은 공기를 쓰지 않는 상태로 하한에서 상한까지, 공급 시간은 압축기가 멈춘 상태로 상한에서 하한까지입니다.
- compressorDischargePressure(게이지 또는 절대)는 최소 용량에만 필요합니다. airDemand는 공구나 기계의 자유 공기 소비량이며, supplyDuration을 주면 그 소비량을 압력 범위 동안 대는 탱크 용량을 구합니다.
- 최소 용량 규칙은 핸드북의 경험식입니다. 여유와 압축기 기동 횟수를 줄이기 위해 보통 더 큰 탱크를 씁니다.

**적용 조건**

- 압축기로 채우고 공구나 기계가 쓰는 공기 탱크
- 등온 충전·방출(탱크가 식는 속도보다 느린 경우)

**한계**

- 누설, 충전 중 사용하는 공기, 압축기 제어의 불감대는 포함하지 않습니다
- 최소 용량 규칙은 경험식이며, 제어 방식과 운전 패턴에 따라 더 큰 탱크가 필요할 수 있습니다

**근거**

- 대기압 자유 공기 기준의 등온 탱크 수지입니다: 최소 용량 V = D·(1 min)·p_i/p_d(압축기 1분간 흡입량을 토출 압력으로 압축한 부피), 충전 시간 t = V·(p_upper - p_lower)/(p_a·D·e), 공급 시간 t = V·(p_upper - p_lower)/(p_a·c), 정한 시간 동안 소비량을 대는 용량. 책의 800 cfm 압축기, 14.7→120 psia(98 ft³, 책 98과 97)와 300 ft³ 탱크를 체적효율 68 %로 80→120 psia까지 채우는 경우(1.50 min, 책 1.5)를 재현합니다. 인쇄된 결과 두 개는 책의 식과 맞지 않아 쓰지 않습니다: 10 cfm으로 120→85 psia의 공급 시간은 c·p_a를 1.47로 적어 7.15 min으로 인쇄되었지만 10 × 14.7 = 147이면 71.4 min이며, 이는 80 psia까지 내려갈 때의 책 자신의 81.5 min과도 맞습니다. 두 번째 충전 예제(9.26쪽)는 14.7을 빠뜨려 13.22 min이 되었으며 0.90 min이 맞습니다.
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Sizing compressed-air-system components' 절, 9.24-9.25쪽
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Compressed-air receiver size and pump-up time' 절, 9.26쪽
- 기준 테스트: `test_receiver_minimum_volume_and_pump_up_book_example`, `test_receiver_supply_time_book_example_corrected`, `test_receiver_units_and_required_volume`, `test_receiver_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.receiver-sizing.v1",
  "inputs": {
    "atmosphericPressure": "101325 Pa(a)  (optional; default 101325 Pa(a))",
    "compressorFreeAirDelivery": "? L/min  (optional)",
    "compressorDisplacement": "? L/min  (optional)",
    "volumetricEfficiency": "?  (optional)",
    "compressorDischargePressure": "? kPa(a)  (optional)",
    "receiverVolume": "? m³  (optional)",
    "upperPressure": "? bar(g)  (optional)",
    "lowerPressure": "? bar(g)  (optional)",
    "airDemand": "? L/min  (optional)",
    "supplyDuration": "? s  (optional)"
  }
}
```

</details>

<a id="pneumaticrequired-average-flowv2"></a>
### 목표 이동시간 기반 평균 표준 유량 (Average standard flow rate for target stroke time)

`pneumatic.required-average-flow.v2` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

```math
Q_{N,\mathrm{req}}=\frac{V_N}{t_m}S_Q
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `standardVolume` | 표준 체적 | m³(std) | 필수 |  |
| `targetMoveTime` | 시간 | s | 필수 |  |
| `flowMargin` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `requiredStandardFlow` | 표준 유량 | m³(std)/s |

**적용 조건**

- 목표 시간은 사용자가 지정함

**한계**

- 평균 유량은 실제 과도 상태의 실린더 속도와 같지 않음

**근거**

- 표준 체적을 목표 이동 시간으로 나누고, 명시적인 사이징 여유를 적용함.
- `SRC-PNEUMATIC-02`: 필요 공기 유량 용량 산정 절차
- `SRC-PNEUMATIC-05`: 지정 하중·속도에 필요한 공기량

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.required-average-flow.v2",
  "inputs": {
    "standardVolume": "? m³(std)",
    "targetMoveTime": "? s",
    "flowMargin": "?"
  }
}
```

</details>

<a id="pneumatictheoretical-forcev1"></a>
### 공압 실린더 이론 추력 (Pneumatic cylinder theoretical thrust)

`pneumatic.theoretical-force.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
F_{\mathrm{th}}=p_gA
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `gaugePressure` | 압력 | Pa (gauge) | 필수 |  |
| `effectiveArea` | 면적 | m² | 선택 |  |
| `boreDiameter` | 길이 | m | 선택 |  |
| `rodDiameter` | 길이 | m | 선택 |  |
| `direction` | 텍스트 | – | 선택 | `extend`, `retract` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `effectiveAreaUsed` | 면적 | m² |
| `theoreticalForce` | 힘 | N |
| `extendForce` | 힘 | N |
| `retractForce` | 힘 | N |

**가정**

- 게이지 압력과 대기 배기를 사용합니다.
- 마찰, 배압, 동적 압력 강하는 포함하지 않습니다.
- effectiveArea를 주거나 boreDiameter D를 주세요. 그러면 direction이 'extend'(기본값)일 때 피스톤 면 πD²/4, 'retract'일 때 환형 면 π(D²−d²)/4를 쓰며, 'retract'에는 rodDiameter d가 필요합니다. 사용한 면적은 effectiveAreaUsed로 보여 줍니다.
- boreDiameter와 rodDiameter를 모두 주면 extendForce와 retractForce도 함께 보여 줍니다.

**적용 조건**

- 게이지압과 유효 면적을 알고 있음

**한계**

- 마찰, 배압, 동적 압력손실은 포함하지 않음

**근거**

- 대기 배기 기준 게이지압을 사용한 이론 추력 F = pA.
- `SRC-PNEUMATIC-03`: 0.6 MPa에서의 Festo 실린더 이론 추력
- 기준 테스트: `festo-32mm-force`, `test_cylinder_force_from_bore_and_rod`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.theoretical-force.v1",
  "inputs": {
    "gaugePressure": "? bar(g)",
    "effectiveArea": "? m²  (optional)",
    "boreDiameter": "? mm  (optional)",
    "rodDiameter": "? mm  (optional)",
    "direction": "extend | retract  (optional)"
  }
}
```

</details>
