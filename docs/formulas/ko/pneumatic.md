# 공압

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../pneumatic.md)

- [복동 실린더 표준 공기 소비량](#pneumaticair-consumptionv2)
- [단로드 공압 실린더 유효 면적](#pneumaticcylinder-areasv2)
- [일정 챔버 상태를 가정한 실린더 이상 속도](#pneumaticflow-speed-upper-boundv2)
- [완전기체 음속 임계 압력비](#pneumaticisentropic-critical-pressure-ratiov1)
- [ISO 6358 소닉 컨덕턴스 표준 유량](#pneumaticiso6358-flowv2)
- [실린더 이동부 운동 에너지](#pneumatickinetic-energyv1)
- [공압 실린더 순추력](#pneumaticnet-forcev2)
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
| `extendArea` | 면적 | m² | 필수 |  |
| `retractArea` | 면적 | m² | 필수 |  |
| `stroke` | 길이 | m | 필수 |  |
| `workingGaugePressure` | 압력 | Pa (gauge) | 필수 |  |
| `cyclesPerMinute` | 진동수 | Hz | 필수 |  |
| `standardAbsolutePressure` | 압력 | Pa (absolute) | 선택; 기본값 100000 Pa |  |
| `ambientAbsolutePressure` | 압력 | Pa (absolute) | 선택; 기본값 101325 Pa |  |
| `workingTemperature` | 온도 | K | 선택; 기본값 293.15 K |  |
| `standardTemperature` | 온도 | K | 선택; 기본값 293.15 K |  |
| `deadVolume` | 체적 | m³ | 선택; 기본값 0 m³ |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `extendStandardVolume` | 표준 체적 | m³(std) |
| `retractStandardVolume` | 표준 체적 | m³(std) |
| `standardVolumePerCycle` | 표준 체적 | m³(std) |
| `standardFlow` | 표준 유량 | m³(std)/s |

**가정**

- 이상기체와 등온 충전을 사용합니다. 표준 상태와 작동 온도를 입력 또는 명시적 기본 상수로 둡니다.
- deadVolume은 한 사이클의 추가 체적을 신장·복귀에 절반씩 나눠 그 전체를 작동 절대압 상태로 환산합니다. 잔류 공기와 배관의 초기압력·배기 조건은 모델링하지 않습니다.
- 배관 등 잔류 공기가 있는 실제 공급 소비량과 다를 수 있으므로 이 추가 체적의 의미와 충전 조건을 별도 검토해야 합니다.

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

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.air-consumption.v2",
  "inputs": {
    "extendArea": "? m²",
    "retractArea": "? m²",
    "stroke": "? mm",
    "workingGaugePressure": "? bar(g)",
    "cyclesPerMinute": "? Hz",
    "standardAbsolutePressure": "100000 Pa(a)  (optional; default 100000 Pa(a))",
    "ambientAbsolutePressure": "101325 Pa(a)  (optional; default 101325 Pa(a))",
    "workingTemperature": "293.15 K  (optional; default 293.15 K)",
    "standardTemperature": "293.15 K  (optional; default 293.15 K)",
    "deadVolume": "0 m³  (optional; default 0 m³)"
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
| `effectiveArea` | 면적 | m² | 필수 |  |
| `meanChamberGaugePressure` | 압력 | Pa (gauge) | 필수 |  |
| `stroke` | 길이 | m | 필수 |  |
| `standardAbsolutePressure` | 압력 | Pa (absolute) | 선택; 기본값 100000 Pa |  |
| `ambientAbsolutePressure` | 압력 | Pa (absolute) | 선택; 기본값 101325 Pa |  |
| `chamberTemperature` | 온도 | K | 선택; 기본값 293.15 K |  |
| `standardTemperature` | 온도 | K | 선택; 기본값 293.15 K |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `idealSpeedUpperBound` | 속도 | m/s |
| `idealMoveTimeLowerBound` | 시간 | s |
| `workingVolumetricFlow` | 체적 유량 | m³/s |

**가정**

- 챔버 압력과 온도가 일정한 준정상 상태이며 유입 기체의 체적 유량이 피스톤 체적 변화에 대응합니다.
- 압축 기체의 팽창·저장, 배출측 압력 변화, 배관 동특성, 쿠션, 마찰, stick-slip을 포함하지 않습니다.
- 출력 이름에 upper/lower가 남아 있지만 이 결과는 실제 속도의 보편적 상한이나 이동시간의 하한이 아니며, 그 자체로 설계 요구사항의 합격·기각에 사용할 수 없습니다.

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
- 기준 테스트: `pneumatic-flow-speed-upper-bound`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.flow-speed-upper-bound.v2",
  "inputs": {
    "availableStandardFlow": "? m³(std)/s",
    "effectiveArea": "? m²",
    "meanChamberGaugePressure": "? bar(g)",
    "stroke": "? mm",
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
| `backPressure` | 압력 | Pa (gauge) | 필수 |  |
| `driveArea` | 면적 | m² | 필수 |  |
| `backArea` | 면적 | m² | 필수 |  |
| `frictionForce` | 힘 | N | 필수 |  |
| `externalResistingForce` | 힘 | N | 선택; 기본값 0 N |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `drivePressureForce` | 힘 | N |
| `backPressureForce` | 힘 | N |
| `netForce` | 힘 | N |

**적용 조건**

- 챔버 게이지압과 방향별 면적을 알고 있음

**한계**

- 마찰은 입력값이거나 카탈로그 기반 추정값임

**근거**

- 구동측 챔버 압력에 의한 힘에서 배압측 챔버 압력에 의한 힘, 마찰, 외부 저항 하중을 뺀 값.
- `SRC-PNEUMATIC-01`: 실린더 힘 평형 및 사용 조건

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.net-force.v2",
  "inputs": {
    "drivePressure": "? bar(g)",
    "backPressure": "? bar(g)",
    "driveArea": "? m²",
    "backArea": "? m²",
    "frictionForce": "? N",
    "externalResistingForce": "0 N  (optional; default 0 N)"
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
| `effectiveArea` | 면적 | m² | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `theoreticalForce` | 힘 | N |

**가정**

- 게이지 압력과 대기 배기를 사용합니다.
- 마찰, 배압, 동적 압력 강하는 포함하지 않습니다.

**적용 조건**

- 게이지압과 유효 면적을 알고 있음

**한계**

- 마찰, 배압, 동적 압력손실은 포함하지 않음

**근거**

- 대기 배기 기준 게이지압을 사용한 이론 추력 F = pA.
- `SRC-PNEUMATIC-03`: 0.6 MPa에서의 Festo 실린더 이론 추력
- 기준 테스트: `festo-32mm-force`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pneumatic.theoretical-force.v1",
  "inputs": {
    "gaugePressure": "? bar(g)",
    "effectiveArea": "? m²"
  }
}
```

</details>
