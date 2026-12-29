# 유체·배관

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../fluid.md)

- [질량유량에서 실제 체적유량](#fluidactual-volume-flow-from-mass-flowv1)
- [배치 가열 열량과 히터 출력 (Q = m·c·ΔT, P = Q/(t·η))](#fluidbatch-heatingv1)
- [원형관 대류 열전달계수](#fluidcircular-pipe-heat-transfer-coefficientv1)
- [원형관 Reynolds 수 (동적 점도 입력)](#fluidcircular-pipe-reynolds-dynamic-viscosityv1)
- [일정 벽온 원형관의 열교환 길이](#fluidconstant-wall-temperature-pipe-lengthv1)
- [유로 단면 평균 유속](#fluidcross-section-mean-speedv1)
- [직관 Darcy 마찰 압력손실](#fluiddarcy-weisbach-pressure-dropv1)
- [원형관 난류 가열 Dittus–Boelter 누셀트 수](#fluiddittus-boelter-heating-nusseltv1)
- [완전 충만 직사각 유로의 수력반경](#fluidfull-rectangular-duct-hydraulic-radiusv1)
- [완전 발달 원형관 층류의 일정 벽온 누셀트 수](#fluidfully-developed-laminar-constant-wall-nusseltv1)
- [대수평균온도차와 열교환기 전열면적 (A = Q/(U·F·LMTD))](#fluidheat-exchanger-lmtdv1)
- [수력직경과 동점도를 이용한 Reynolds 수](#fluidhydraulic-diameter-reynolds-kinematicv1)
- [이상기체의 밀도](#fluidideal-gas-density-from-molar-massv1)
- [완전기체 이상 노즐의 초크 질량유량](#fluidideal-isentropic-choked-mass-flowv1)
- [원형관 층류 Darcy 마찰계수](#fluidlaminar-circular-pipe-darcy-factorv1)
- [원형관 층류 열적 입구 길이 근사](#fluidlaminar-circular-pipe-thermal-entry-lengthv1)
- [실제 체적유량에서 질량유량](#fluidmass-flow-from-actual-volume-flowv1)
- [유효흡입양정 NPSHa (흡입측 조건으로부터)](#fluidnpsh-availablev1)
- [기준 시험점의 오리피스 미국식 Cv 수치](#fluidorifice-us-cv-referencev1)
- [총괄 열전달 (Q = U·A·ΔT)](#fluidoverall-heat-transferv1)
- [Prandtl 수](#fluidprandtl-numberv1)
- [펌프 상사법칙: 회전수·임펠러 지름 변화의 유량·양정·동력](#fluidpump-affinityv1)
- [펌프 수동력·축동력·모터 입력 (P = ρgQH/η)](#fluidpump-powerv1)
- [펌프 비속도와 흡입 비속도 (Ns = N·√Q/H^0.75)](#fluidpump-specific-speedv1)
- [순수 물질의 평형 포화 증기 부피분율](#fluidpure-substance-saturated-vapor-fractionv1)
- [냉각 유체 유량 (공기·액체): 열부하를 빼낼 체적·질량유량](#fluidsensible-cooling-airflowv1)
- [유체가 얻는 현열 전달률 (공기·액체)](#fluidsensible-heat-to-fluidv1)
- [단일 원형 오리피스의 비압축성 유량](#fluidsingle-orifice-incompressible-flowv1)
- [원형관 난류 Colebrook Darcy 마찰계수](#fluidturbulent-circular-pipe-colebrook-darcy-factorv1)
- [미국식 Cv 기준 비초크 액체 유량](#fluidus-liquid-cv-unchoked-flowv1)
- [평판·복합벽·원통벽 열전도 (Q = ΔT/ΣR)](#fluidwall-conductionv1)
- [물·공기 물성치: 온도별 밀도·점도·비열 (1 atm)](#fluidwater-air-propertiesv1)
- [0.1 MPa 안정 액체 물의 동적 점도](#fluidwater-dynamic-viscosity-0p1mpav1)
- [수격 작용: 압력파 속도와 급폐쇄 서지압 (Δp = ρ·a·V)](#fluidwater-hammer-surgev1)

<a id="fluidactual-volume-flow-from-mass-flowv1"></a>
### 질량유량에서 실제 체적유량 (Actual volumetric flow rate from mass flow rate)

`fluid.actual-volume-flow-from-mass-flow.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
Q=\frac{\dot m}{\rho}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `massFlow` | 질량 유량 | kg/s | 필수 |  |
| `density` | 밀도 | kg/m³ | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `actualVolumetricFlow` | 체적 유량 | m³/s |

**가정**

- 밀도는 구하려는 체적유량의 압력·온도·조성과 동일한 상태의 밀도입니다.
- 출력은 이 상태의 실제 체적유량이며 표준 체적유량은 아닙니다.

**적용 조건**

- 밀도가 대상 유체 상태에 해당하는 경우

**한계**

- 출력은 표준 유량이 아니라 실제 체적 유량임

**근거**

- NASA 질량 유량·통과 체적 관계식을 실제 체적 유량에 대해 푼 것.
- `SRC-NASA-VOLUME-FLOW-01`: https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/mass-flow-rate/, 질량 유량(Mass Flow Rate): 통과 체적 V=A v t, 질량 유량 m_dot=rho A v
- 기준 테스트: `nasa-mass-volume-flow-reverse`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.actual-volume-flow-from-mass-flow.v1",
  "inputs": {
    "massFlow": "? kg/s",
    "density": "? kg/m³"
  }
}
```

</details>

<a id="fluidbatch-heatingv1"></a>
### 배치 가열 열량과 히터 출력 (Q = m·c·ΔT, P = Q/(t·η)) (Batch heating: heat required and heater power)

`fluid.batch-heating.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

질량 m인 배치를 ΔT만큼 올리는 열량 Q = m·cp·ΔT와, 주어진 시간 안에 그 열을 내는 히터 출력 P = Q/(t·η) 또는 주어진 히터로 걸리는 시간을 구합니다. 질량은 부피와 밀도로 구할 수 있고, 물이나 건공기는 밀도와 cp를 물성 표에서 가져올 수 있습니다.

```math
Q=m\,c_p\,\Delta T,\quad m=\rho V,\quad P=\frac{Q}{t\,\eta},\quad t=\frac{Q}{P\,\eta}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass` | 질량 | kg | 선택 |  |
| `volume` | 체적 | m³ | 선택 |  |
| `density` | 밀도 | kg/m³ | 선택 |  |
| `fluid` | 텍스트 | – | 선택 | `water`, `air` |
| `specificHeat` | 비열 | J/(kg·K) | 선택 |  |
| `initialTemperature` | 온도 | K | 선택 |  |
| `finalTemperature` | 온도 | K | 선택 |  |
| `temperatureChange` | 온도차 | K | 선택 |  |
| `heatingTime` | 시간 | s | 선택 |  |
| `heaterPower` | 동력 | W | 선택 |  |
| `efficiency` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `mass` | 질량 | kg |
| `densityUsed` | 밀도 | kg/m³ |
| `specificHeatUsed` | 비열 | J/(kg·K) |
| `temperatureChange` | 온도차 | K |
| `heatRequired` | 에너지 | J |
| `heatSupplied` | 에너지 | J |
| `heaterPower` | 동력 | W |
| `heatingTime` | 시간 | s |

**가정**

- mass를 주거나 volume과 density를 함께 줍니다. density 없이 fluid(물 또는 공기)를 주면 밀도는 fluid.water-air-properties.v1에서 초기 온도 기준으로 읽습니다.
- specificHeat을 주거나, fluid를 주어 같은 표에서 초기·최종 온도의 평균 온도 기준 cp를 읽습니다. 약 1 atm에서 물은 0~100 °C, 건공기는 -25~200 °C입니다.
- initialTemperature와 finalTemperature를 주거나 temperatureChange만 줍니다. fluid로 specificHeat이나 density를 읽을 때는 온도 하나도 함께 필요합니다. 가열만 다루므로 최종 온도는 초기 온도보다 높아야 합니다.
- 현열만 다룹니다. 상변화(끓음, 녹음)와 반응은 없고, cp는 사용한 값으로 일정하다고 봅니다. 공기의 cp는 정압 비열이므로 공기가 데워지며 자유롭게 팽창한다고 봅니다(열린 공간이나 환기되는 공간).
- efficiency η는 히터 출력 중 배치에 전달되는 비율이며 기본값은 1입니다. 가열 시간 동안 탱크 벽, 주위, 열린 뚜껑으로 잃는 열은 η에 반영하지 않으면 포함되지 않습니다.
- heatingTime을 주면 평균 히터 출력 P = Q/(t·η)를, heaterPower를 주면 대신 가열 시간 t = Q/(P·η)를 구합니다. 둘 중 하나만 주십시오.

**적용 조건**

- 상변화 없는 배치의 현열 가열
- 비열이 온도 구간에서 일정하거나 그 평균값을 씀

**한계**

- 가열 중 열손실은 효율로만 반영됨
- 끓음, 녹음과 밀폐된 기체의 정적 가열은 다루지 않음

**근거**

- 열량은 질량 × 비열 × 온도 변화 Q = m·c·ΔT, 동력은 에너지를 시간으로 나눈 P = Q/t이며, 효율은 유효 출력을 전체 입력으로 나눈 값이므로 히터가 공급할 열은 Q/η입니다. 첫째 출처 예제 14.1의 물 62.8 kJ와 넷째 출처 1000 L 탱크 예제의 294000 kJ(81.7 kWh)를 재현합니다.
- `SRC-OPENSTAX-HEAT-CAPACITY-01`: https://openstax.org/books/college-physics-2e/pages/14-2-temperature-change-and-heat-capacity, 식 14.2와 예제 14.1
- `SRC-OPENSTAX-POWER-01`: https://openstax.org/books/college-physics-2e/pages/7-7-power, 식 7.69, P = W/t
- `SRC-OPENSTAX-EFFICIENCY-01`: https://openstax.org/books/college-physics-2e/pages/7-6-conservation-of-energy, 'Efficiency' 절, Eff = Wout/Ein
- `SRC-ETB-WATER-ENERGY-01`: https://www.engineeringtoolbox.com/energy-storage-water-d_1463.html, 식 (1)과 1000 L 물탱크 예제
- 기준 테스트: `test_batch_heating_openstax_example_14_1`, `test_batch_heating_tank_from_volume_and_fluid`, `test_batch_heating_time_from_heater_power`, `test_batch_heating_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.batch-heating.v1",
  "inputs": {
    "mass": "? kg  (optional)",
    "volume": "? m³  (optional)",
    "density": "? kg/m³  (optional)",
    "fluid": "water | air  (optional)",
    "specificHeat": "? J/(kg·K)  (optional)",
    "initialTemperature": "? K  (optional)",
    "finalTemperature": "? K  (optional)",
    "temperatureChange": "? K  (optional)",
    "heatingTime": "? s  (optional)",
    "heaterPower": "? W  (optional)",
    "efficiency": "?  (optional)"
  }
}
```

</details>

<a id="fluidcircular-pipe-heat-transfer-coefficientv1"></a>
### 원형관 대류 열전달계수 (Circular pipe convective heat transfer coefficient)

`fluid.circular-pipe-heat-transfer-coefficient.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
h=\frac{Nu\,k}{D}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `nusseltNumber` | 비율 | – | 필수 |  |
| `thermalConductivity` | 열전도율 | W/(m·K) | 필수 |  |
| `innerDiameter` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `heatTransferCoefficient` | 열전달계수 | W/(m²·K) |

**가정**

- D는 동일 원형관의 내경, k는 해당 유체 및 온도·압력의 열전도율입니다.
- 입력 Nu는 해당 단면·유체상태·유동 및 열 경계조건에 맞는 Nusselt 수입니다.
- 이 식은 Nu 상관식을 선택하거나 그 상관식의 적용 가능성·정확성을 보증하지 않습니다.

**적용 조건**

- 누셀 수, 열전도율, 원형 관 지름이 같은 유동·조건을 기준으로 하는 경우

**한계**

- 입력한 누셀 수 상관식과 그 적용 범위는 이 계산에서 선정하거나 검증하지 않음

**근거**

- 누셀 수, 열전도율, 관 지름으로부터 구한 열전달계수.
- `SRC-NASA-NUSSELT-TRANSFER-01`: https://ntrs.nasa.gov/api/citations/20100036659/downloads/20100036659.pdf?attachment=true, Partridge 2010 학위논문 인쇄 p. 46 식 (45)–(46), h=Nu k/D
- 기준 테스트: `nasa-nusselt-heat-transfer-coefficient`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.circular-pipe-heat-transfer-coefficient.v1",
  "inputs": {
    "nusseltNumber": "?",
    "thermalConductivity": "? W/(m·K)",
    "innerDiameter": "? mm"
  }
}
```

</details>

<a id="fluidcircular-pipe-reynolds-dynamic-viscosityv1"></a>
### 원형관 Reynolds 수 (동적 점도 입력) (Circular pipe Reynolds number (dynamic viscosity input))

`fluid.circular-pipe-reynolds-dynamic-viscosity.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
Re=\frac{\rho vD}{\mu}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `density` | 밀도 | kg/m³ | 필수 |  |
| `meanSpeed` | 속도 | m/s | 필수 |  |
| `innerDiameter` | 길이 | m | 필수 |  |
| `dynamicViscosity` | 점성계수 | Pa·s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `reynoldsNumber` | 비율 | – |
| `flowRegime` | 텍스트 | – |

**가정**

- 관의 내경을 특성 길이로, 해당 단면 평균 유속의 크기를 사용합니다.
- 밀도와 동적 점도는 같은 유체의 같은 운전 상태에 대응합니다.
- 동적 점도 μ와 동점도 ν를 혼동하지 않습니다.
- flowRegime은 원형관 흐름의 일반적인 기준을 씁니다. Re 2300 미만은 층류, 2300~4000은 천이, 4000 초과는 난류입니다. 천이 구간에서는 교란과 입구 조건에 따라 어느 쪽도 될 수 있습니다.

**적용 조건**

- 원형 관 내경과 단면 평균 유속
- 같은 유체 상태에서의 밀도와 점성계수

**한계**

- 입력은 동점성계수가 아니라 점성계수(절대 점도)임

**근거**

- 관 내경을 대표 길이로 한 NASA 레이놀즈 수 정의.
- `SRC-NASA-REYNOLDS-01`: https://www.grc.nasa.gov/www/k-12/airplane/reynolds.html, Re=rho V L/mu, nu=mu/rho
- 기준 테스트: `nasa-reynolds-dynamic-viscosity`, `test_reynolds_number_comes_with_the_flow_regime`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.circular-pipe-reynolds-dynamic-viscosity.v1",
  "inputs": {
    "density": "? kg/m³",
    "meanSpeed": "? m/s",
    "innerDiameter": "? mm",
    "dynamicViscosity": "? Pa·s"
  }
}
```

</details>

<a id="fluidconstant-wall-temperature-pipe-lengthv1"></a>
### 일정 벽온 원형관의 열교환 길이 (Heat exchange length of a circular pipe at constant wall temperature)

`fluid.constant-wall-temperature-pipe-length.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

일정한 벽온의 원형관에서 지정된 벌크 출구온도에 도달하기 위한 관 길이입니다.

```math
L=\frac{\dot m c_p}{h\pi D}\ln\left(\frac{T_w-T_{\mathrm{in}}}{T_w-T_{\mathrm{out}}}\right)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `massFlow` | 질량 유량 | kg/s | 필수 |  |
| `specificHeat` | 비열 | J/(kg·K) | 필수 |  |
| `heatTransferCoefficient` | 열전달계수 | W/(m²·K) | 필수 |  |
| `innerDiameter` | 길이 | m | 필수 |  |
| `wallTemperature` | 온도 | K | 필수 |  |
| `inletTemperature` | 온도 | K | 필수 |  |
| `outletTemperature` | 온도 | K | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `pipeLength` | 길이 | m |

**가정**

- 단상 정상 유동이며 벽온, 관 내경, 질량유량, 정압비열 및 대류 열전달계수는 일정합니다.
- 유체의 벌크 입출구 온도는 벽온의 같은 편에 있고, 출구 온도는 입구보다 벽온에 가깝거나 같아야 합니다.
- 유체가 입구나 출구에서 벽온과 같으면 이 식을 사용하지 않습니다. 실제 물성 변화, 상변화, 축방향 전도 및 열손실은 별도 평가합니다.
- 입력 h는 해당 유동·형상·열 경계조건에 맞게 이미 결정된 계수입니다. 이 식은 열전달 상관식의 타당성을 확인하지 않습니다.

**적용 조건**

- 단상 정상 유동이며 벽면 온도, 지름, 질량 유량, 열용량, 열전달계수가 일정한 경우
- 입구와 출구 온도가 벽면 온도의 같은 쪽에 있으며, 벽면 온도에 가까워지되 도달하지는 않는 경우

**한계**

- 열전달계수를 선정하거나 검증하지 않음
- 물성 변화, 열손실, 상변화는 제외함

**근거**

- 벽면 온도 일정 조건의 단상 관 열전달 식을 길이에 대해 푼 것.
- `SRC-MIT-HEAT-EXCHANGER-01`: https://web.mit.edu/16.unified/www/FALL/thermodynamics/notes/node131.html, §18.5.1 식 18.24–18.27
- 기준 테스트: `mit-constant-wall-pipe-length`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.constant-wall-temperature-pipe-length.v1",
  "inputs": {
    "massFlow": "? kg/s",
    "specificHeat": "? J/(kg·K)",
    "heatTransferCoefficient": "? W/(m²·K)",
    "innerDiameter": "? mm",
    "wallTemperature": "? K",
    "inletTemperature": "? K",
    "outletTemperature": "? K"
  }
}
```

</details>

<a id="fluidcross-section-mean-speedv1"></a>
### 유로 단면 평균 유속 (Mean flow velocity over a flow cross-section)

`fluid.cross-section-mean-speed.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

유로 단면의 평균 유속 v = Q/A를 구합니다. 원형 배관이나 호스는 내경으로 A = πd²/4를 쓰거나, 목표 평균 유속을 내는 내경을 구합니다.

```math
v_{\mathrm{avg}}=\frac{Q}{A}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `actualVolumetricFlow` | 체적 유량 | m³/s | 필수 |  |
| `flowArea` | 면적 | m² | 선택 |  |
| `innerDiameter` | 길이 | m | 선택 |  |
| `targetSpeed` | 속도 | m/s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `meanSpeed` | 속도 | m/s |
| `flowArea` | 면적 | m² |
| `innerDiameter` | 길이 | m |

**가정**

- Q는 해당 유로 단면의 실제 상태에서 측정한 체적유량입니다. 표준·기준 상태 체적유량은 변환 후 입력합니다.
- 결과는 단면 평균 유속의 크기이며 국부 최대 유속이나 유속 분포가 아닙니다.
- flowArea(임의 단면), innerDiameter(원형 배관·호스, A = πd²/4, meanSpeed와 flowArea를 줌), targetSpeed(그 평균 유속을 내는 원형 내경 d = √(4Q/(πv))와 flowArea를 줌) 중 정확히 하나를 주십시오.

**적용 조건**

- 해당 단면에서의 실제 체적 유량
- 단면적이 양수인 경우

**한계**

- 표준 유량은 실제 조건으로 환산해야 함
- 국부 최대 유속이 아니라 평균 유속을 반환함

**근거**

- 실제 체적 유량을 사용해 NASA 통과 체적 관계식을 시간으로 나눈 것.
- `SRC-NASA-VOLUME-FLOW-01`: https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/mass-flow-rate/, 질량 유량(Mass Flow Rate): 통과 체적 V = A v t; Q = V/t
- 기준 테스트: `nasa-actual-volume-flow-area`, `test_pipe_speed_from_inner_diameter_and_back`, `test_pipe_speed_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.cross-section-mean-speed.v1",
  "inputs": {
    "actualVolumetricFlow": "? L/min",
    "flowArea": "? m²  (optional)",
    "innerDiameter": "? mm  (optional)",
    "targetSpeed": "? m/s  (optional)"
  }
}
```

</details>

<a id="fluiddarcy-weisbach-pressure-dropv1"></a>
### 직관 Darcy 마찰 압력손실 (Straight pipe Darcy friction pressure drop)

`fluid.darcy-weisbach-pressure-drop.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
\Delta p=f_D\frac{L}{D}\frac{\rho v^2}{2}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `darcyFrictionFactor` | 비율 | – | 필수 |  |
| `pipeLength` | 길이 | m | 필수 |  |
| `innerDiameter` | 길이 | m | 필수 |  |
| `fluidDensity` | 밀도 | kg/m³ | 필수 |  |
| `meanSpeed` | 속도 | m/s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `pressureDrop` | 압력 | Pa (differential) |

**가정**

- 일정한 내경의 직관, 단면 평균 유속 및 구간에서 일정한 밀도와 Darcy 마찰계수를 사용합니다.
- 유속과 내경은 같은 원형관 단면에 대응해야 합니다. 이 식은 단면적과 내경의 일치 여부를 자동 확인하지 않습니다.
- 입력 마찰계수는 Fanning 마찰계수가 아닌 Darcy 마찰계수입니다.
- 굴곡·밸브 등 국부손실, 고도차, 급격한 밀도 변화는 포함하지 않습니다.

**적용 조건**

- 관경과 유체 밀도가 일정함
- Darcy 마찰계수

**한계**

- 국부(관이음) 손실과 높이 변화는 제외함

**근거**

- Darcy-Weisbach 직관(덕트) 압력손실.
- `SRC-DOE-DARCY-01`: https://www1.eere.energy.gov/buildings/publications/pdfs/building_america/osti-ibacos-plug-and-play.pdf, 인쇄 p. 6, 식 (2)
- 기준 테스트: `doe-darcy-straight-pipe`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.darcy-weisbach-pressure-drop.v1",
  "inputs": {
    "darcyFrictionFactor": "?",
    "pipeLength": "? mm",
    "innerDiameter": "? mm",
    "fluidDensity": "? kg/m³",
    "meanSpeed": "? m/s"
  }
}
```

</details>

<a id="fluiddittus-boelter-heating-nusseltv1"></a>
### 원형관 난류 가열 Dittus–Boelter 누셀트 수 (Dittus–Boelter Nusselt number for turbulent heating in a circular pipe)

`fluid.dittus-boelter-heating-nusselt.v1` · 선정용 · **estimate_only** (대략적인 선정용 추정)

완전 발달한 원형관 난류의 유체 가열에 대한 제한된 경험 상관식입니다.

```math
Nu_D=0.023Re_D^{0.8}Pr^{0.4}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `reynoldsNumber` | 비율 | – | 필수 |  |
| `prandtlNumber` | 비율 | – | 필수 |  |
| `tubeLength` | 길이 | m | 선택 |  |
| `tubeInnerDiameter` | 길이 | m | 선택 |  |
| `wallTemperature` | 온도 | K | 선택 |  |
| `meanBulkTemperature` | 온도 | K | 선택 |  |
| `conditionsConfirmed` | 참/거짓 | – | 선택; 기본값 false |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `nusseltNumber` | 비율 | – |
| `conditionsCheck` | 판정 목록 | – |

**가정**

- 단상 정상 강제대류, 매끈한 직선 원형관, 수력학적·열적으로 발달한 난류 조건을 입력자가 확인해야 합니다.
- 유체가 가열될 때의 지수 0.4만 지원하며 벽면의 대표 온도는 평균 벌크 유체 온도보다 높아야 합니다. 유체 냉각에 적용하지 않습니다.
- Re와 Pr은 내경과 평균 벌크 온도에서의 유체 물성으로 계산합니다. 물성의 큰 변화 또는 상변화는 이 식으로 평가하지 않습니다.
- Argonne 표 6.1의 10000<Re<120000, 0.7<Pr<100, L/D>60 범위를 엄격히 적용합니다. 경험적 근사이며 실제 완전 발달을 숫자 조건만으로 보장하지 않습니다.
- tubeLength와 tubeInnerDiameter, wallTemperature와 meanBulkTemperature는 각각 짝으로 주는 선택 입력으로, L/D>60인지와 유체가 가열되는지 확인하는 데만 씁니다. Nu는 이 값들과 무관합니다. 짝이 없으면 그 확인은 하지 않고, L/D>60이며 벽이 유체보다 뜨겁다고 가정합니다.
- conditionsConfirmed는 선택 입력이며 기본값은 false입니다. 결과는 어느 경우에도 계산되며, conditionsConfirmed가 true가 될 때까지 conditionsCheck가 다음 조건이 확인되지 않았다고 경고합니다: 원형관 안의 단상 유동이고 수력학적·열적으로 완전 발달했으며, 벽면 조건이 상관식의 가정과 같습니다.

**적용 조건**

- 매끄러운 원형관 내 완전 발달 단상 가열 유동
- 10000 < Re < 120000, 0.7 < Pr < 100, L/D > 60, 벌크(혼합 평균) 물성 사용

**한계**

- 경험적 추정값이며, 유동·열적 발달 여부는 호출 측이 확인함
- 냉각, 상변화 또는 유체 물성 변화가 큰 경우에는 적용 불가

**근거**

- 가열되는 원형관 난류 유동에 한정한 Dittus–Boelter 상관식.
- `SRC-NASA-DITTUS-BOELTER-01`: https://ntrs.nasa.gov/api/citations/20200001620/downloads/20200001620.pdf, 인쇄 p.6, 가열 지수 0.4
- `SRC-ARGONNE-DITTUS-BOELTER-01`: https://ntrs.nasa.gov/api/citations/19830022277/downloads/19830022277.pdf, 인쇄 p.97 표 6.1, 적용 범위
- 기준 테스트: `dittus-boelter-heating-example`, `test_nusselt_numbers_without_check_inputs`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.dittus-boelter-heating-nusselt.v1",
  "inputs": {
    "reynoldsNumber": "?",
    "prandtlNumber": "?",
    "tubeLength": "? mm  (optional)",
    "tubeInnerDiameter": "? mm  (optional)",
    "wallTemperature": "? K  (optional)",
    "meanBulkTemperature": "? K  (optional)",
    "conditionsConfirmed": "false  (optional; default false)"
  }
}
```

</details>

<a id="fluidfull-rectangular-duct-hydraulic-radiusv1"></a>
### 완전 충만 직사각 유로의 수력반경 (Hydraulic radius of a completely filled rectangular duct)

`fluid.full-rectangular-duct-hydraulic-radius.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
R_h=\frac{wh}{2(w+h)},\quad D_h=4R_h
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `width` | 길이 | m | 필수 |  |
| `height` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `hydraulicRadius` | 길이 | m |
| `hydraulicDiameter` | 길이 | m |

**가정**

- 직사각 유로가 완전히 충만하여 네 변 모두 유체에 접촉합니다.
- 수력반경은 유동 단면적을 젖은 둘레로 나눈 값이며 수력직경은 그 네 배입니다.
- 수력직경을 다른 유동 상관식에 사용할 때 해당 식의 비원형 유로 적용 범위를 별도로 확인해야 합니다.

**적용 조건**

- 네 벽면이 모두 젖은, 유체로 가득 찬 직사각형 단면

**한계**

- 부분적으로 채워진 개수로(채널)는 아님
- 수력 직경만으로는 어떤 유동 상관식의 유효성도 보장되지 않음

**근거**

- 가득 찬 직사각형 단면의 수력 반경 A/P와 수력 직경 4A/P.
- `SRC-FHWA-HYDRAULIC-RADIUS-01`: https://www.fhwa.dot.gov/engineering/hydraulics/pubs/08090/hds4_608.pdf, §4.3.1 식 (4.4), R=A/P
- `SRC-NASA-HYDRAULIC-DIAMETER-01`: https://ntrs.nasa.gov/api/citations/19770006424/downloads/19770006424.pdf, 인쇄 p. 49, IV절 요소 데이터 항목 (6)
- 기준 테스트: `fhwa-nasa-rectangle-hydraulic-radius`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.full-rectangular-duct-hydraulic-radius.v1",
  "inputs": {
    "width": "? mm",
    "height": "? mm"
  }
}
```

</details>

<a id="fluidfully-developed-laminar-constant-wall-nusseltv1"></a>
### 완전 발달 원형관 층류의 일정 벽온 누셀트 수 (Constant wall temperature Nusselt number for fully developed laminar flow in a circular pipe)

`fluid.fully-developed-laminar-constant-wall-nusselt.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

일정 벽면온도에서 수력학적·열적으로 완전 발달한 원형관 층류의 누셀트 수입니다.

```math
Nu_D=3.66
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `reynoldsNumber` | 비율 | – | 선택 |  |
| `prandtlNumber` | 비율 | – | 선택 |  |
| `conditionsConfirmed` | 참/거짓 | – | 선택; 기본값 false |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `nusseltNumber` | 비율 | – |
| `conditionsCheck` | 판정 목록 | – |

**가정**

- 단상 정상 강제대류이며 원형관 유동과 열경계층이 모두 완전히 발달했습니다. 이 상태는 Reynolds 수만으로 보장되지 않습니다.
- 관 벽 온도는 축 방향 일정하고 유체 물성은 일정합니다. 일정 열유속 벽면의 값 4.36과 혼동하지 않습니다.
- 축방향 열전도 및 점성 발열은 무시하며, 이를 포함해 입력자가 조건 확인을 명시해야 합니다.
- 보수적으로 0<Re<2000만 허용하며 Pr>0입니다. 입구 영역과 천이는 계산하지 않습니다.
- reynoldsNumber와 prandtlNumber는 선택 입력입니다. Nu = 3.66은 이 값들과 무관하며, 주어지면 층류 범위 안인지만 확인합니다.
- conditionsConfirmed는 선택 입력이며 기본값은 false입니다. 결과는 어느 경우에도 계산되며, conditionsConfirmed가 true가 될 때까지 conditionsCheck가 다음 조건이 확인되지 않았다고 경고합니다: 원형관 안의 단상 유동이고 수력학적·열적으로 완전 발달했으며, 벽면 조건이 상관식의 가정과 같습니다.

**적용 조건**

- 단상, 유체역학적·열적으로 완전 발달한 유동, 벽면 온도 일정
- 0 < Re < 2000 및 Pr > 0

**한계**

- 발달 상태와 경계 조건은 호출 측이 확인해야 함
- 열유속 일정 조건이나 입구 영역의 값이 아님

**근거**

- 완전 발달 원형관 층류 유동의 벽면 온도 일정 조건 누셀트 수.
- `SRC-NASA-LAMINAR-CONSTANT-WALL-NU-01`: https://ntrs.nasa.gov/api/citations/20200001620/downloads/20200001620.pdf, 인쇄 p.6, 벽면 온도 일정
- 기준 테스트: `nasa-constant-wall-laminar-nusselt`, `test_nusselt_numbers_without_check_inputs`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.fully-developed-laminar-constant-wall-nusselt.v1",
  "inputs": {
    "reynoldsNumber": "?  (optional)",
    "prandtlNumber": "?  (optional)",
    "conditionsConfirmed": "false  (optional; default false)"
  }
}
```

</details>

<a id="fluidheat-exchanger-lmtdv1"></a>
### 대수평균온도차와 열교환기 전열면적 (A = Q/(U·F·LMTD)) (Log-mean temperature difference and heat exchanger area)

`fluid.heat-exchanger-lmtd.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

대향류 또는 병류 열교환기의 큰 쪽과 작은 쪽 끝단 온도차로 대수평균온도차 LMTD = (G - L)/ln(G/L)을 구하고, 다중 패스 보정계수 F를 읽는 데 쓰는 P, R 값도 냅니다. 총괄 계수 U를 주면 열부하에 필요한 면적 A = Q/(U·F·LMTD), 또는 주어진 면적이 전달하는 열부하를 구합니다.

```math
\mathrm{LMTD}=\frac{G-L}{\ln(G/L)},\quad A=\frac{Q}{U\,F\,\mathrm{LMTD}},\quad P=\frac{t_2-t_1}{T_1-t_1},\quad R=\frac{T_1-T_2}{t_2-t_1}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `flowArrangement` | 텍스트 | – | 필수 | `counterflow`, `parallel-flow` |
| `hotInletTemperature` | 온도 | K | 필수 |  |
| `hotOutletTemperature` | 온도 | K | 필수 |  |
| `coldInletTemperature` | 온도 | K | 필수 |  |
| `coldOutletTemperature` | 온도 | K | 필수 |  |
| `correctionFactor` | 비율 | – | 선택 |  |
| `overallHeatTransferCoefficient` | 열전달계수 | W/(m²·K) | 선택 |  |
| `heatDuty` | 동력 | W | 선택 |  |
| `heatTransferArea` | 면적 | m² | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `greaterTerminalDifference` | 온도차 | K |
| `lesserTerminalDifference` | 온도차 | K |
| `logMeanTemperatureDifference` | 온도차 | K |
| `effectivenessParameterP` | 비율 | – |
| `capacityRatioR` | 비율 | – |
| `correctedMeanTemperatureDifference` | 온도차 | K |
| `requiredHeatTransferArea` | 면적 | m² |
| `heatDutyFromArea` | 동력 | W |

**가정**

- 정상 유동, U와 비열은 일정하고 주위로 잃는 열은 없다고 봅니다. 일정 온도로 응축·비등하는 유체는 입구와 출구 온도를 같게 주세요.
- flowArrangement 'counterflow'는 끝단 온도차를 서로 반대쪽 끝에서(T_hot,in - t_cold,out와 T_hot,out - t_cold,in), 'parallel-flow'는 같은 쪽 끝에서(T_hot,in - t_cold,in와 T_hot,out - t_cold,out) 잡습니다. 둘 다 0보다 커야 합니다.
- correctionFactor F(0~1)는 다중 패스 셸앤튜브나 직교류 열교환기용으로, P와 R로 선도에서 읽습니다. 주지 않으면 F = 1이며, 이는 단일 패스 대향류나 병류에서만 정확합니다.
- overallHeatTransferCoefficient와 함께 heatDuty를 주면 필요한 면적을, heatTransferArea를 주면 그 면적이 전달하는 열부하를 구합니다. 열부하 자체는 어느 한쪽 유체의 w·c·Δt입니다(fluid.sensible-heat-to-fluid.v1).

**적용 조건**

- U와 비열이 일정한 두 유체 열교환기
- 단일 패스 병류나 대향류, 그 밖의 배열은 보정계수 F와 함께

**한계**

- 다중 패스·직교류 열교환기의 F는 선도에서 읽어 주어야 합니다
- 한쪽에서 부분 응축이나 부분 증발이 일어나면 LMTD가 부정확해집니다

**근거**

- 같은 쪽 끝(병류) 또는 반대쪽 끝(대향류)에서 잡은 큰 끝단 온도차와 작은 끝단 온도차의 대수평균 (G - L)/ln(G/L)에 다중 패스 보정계수 F를 곱하고, 면적은 A = Q/(U·F·LMTD)입니다. Hicks의 병류 오일 가열기(382 °F 증기, 오일 60→120 °F, U = 25, 1,350,000 Btu/h: LMTD 291 °F(책은 290으로 반올림), 면적 185.6 ft²(책은 반올림한 LMTD로 186.4 ft²))와 대향류 예제(끝단 온도차 150 °F와 70 °F: 105 °F, P = 0.65, R = 0.385, F = 0.90일 때 94.5 °F)를 재현합니다.
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Shell-and-tube heat exchanger size' 절, 11.4-11.6쪽 (Q = w·c·Δt, LMTD, A = Q/(U·LMTD))
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Heat-exchanger actual temperature difference' 절, 11.6-11.7쪽 (P, R과 보정계수 F)
- 기준 테스트: `test_lmtd_parallel_flow_heater_book_example`, `test_lmtd_counterflow_with_correction_book_example`, `test_lmtd_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.heat-exchanger-lmtd.v1",
  "inputs": {
    "flowArrangement": "counterflow | parallel-flow",
    "hotInletTemperature": "? K",
    "hotOutletTemperature": "? K",
    "coldInletTemperature": "? K",
    "coldOutletTemperature": "? K",
    "correctionFactor": "?  (optional)",
    "overallHeatTransferCoefficient": "? W/(m²·K)  (optional)",
    "heatDuty": "? W  (optional)",
    "heatTransferArea": "? m²  (optional)"
  }
}
```

</details>

<a id="fluidhydraulic-diameter-reynolds-kinematicv1"></a>
### 수력직경과 동점도를 이용한 Reynolds 수 (Reynolds number from hydraulic diameter and kinematic viscosity)

`fluid.hydraulic-diameter-reynolds-kinematic.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
Re=\frac{vD_h}{\nu},\quad D_h=4A/P_{\mathrm{wet}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `meanSpeed` | 속도 | m/s | 필수 |  |
| `hydraulicDiameter` | 길이 | m | 필수 |  |
| `kinematicViscosity` | 동점성계수 | m²/s | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `reynoldsNumber` | 비율 | – |
| `flowRegime` | 텍스트 | – |

**가정**

- 평균속도와 수력직경, 같은 유체 상태의 동점도를 입력합니다. 원형관 내경은 수력직경과 같습니다.
- 비원형 유로에서 이 Reynolds 수를 다른 상관식에 사용할 때 그 상관식의 적용 범위를 별도로 확인합니다.
- flowRegime은 원형관 흐름의 일반적인 기준을 씁니다. Re 2300 미만은 층류, 2300~4000은 천이, 4000 초과는 난류입니다. 천이 구간에서는 교란과 입구 조건에 따라 어느 쪽도 될 수 있습니다. 원형이 아닌 덕트에 수력 직경으로 이 기준을 적용하면 대략적인 참고값이며, 좁은 슬롯이나 환형 유로는 다른 값에서 흐름 상태가 바뀔 수 있습니다.

**적용 조건**

- 평균 유속과 수력 직경이 같은 유동에 대한 값임
- 해당 유체 상태에서 동점성계수가 양수임

**한계**

- 수력 직경 기준 레이놀즈 수가 특정 비원형 덕트 상관식의 적용 가능성을 입증하지는 않음

**근거**

- 평균 유속, 수력 직경, 동점성계수로 구한 레이놀즈 수.
- `SRC-NASA-REYNOLDS-01`: https://www.grc.nasa.gov/www/k-12/airplane/reynolds.html, Re=VL/ν, ν=μ/ρ
- `SRC-NASA-HYDRAULIC-DIAMETER-01`: https://ntrs.nasa.gov/api/citations/19770006424/downloads/19770006424.pdf, 인쇄 p.49, 수력 직경 4A/젖음 둘레
- 기준 테스트: `nasa-reynolds-kinematic-hydraulic`, `test_reynolds_number_comes_with_the_flow_regime`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.hydraulic-diameter-reynolds-kinematic.v1",
  "inputs": {
    "meanSpeed": "? m/s",
    "hydraulicDiameter": "? mm",
    "kinematicViscosity": "? m²/s"
  }
}
```

</details>

<a id="fluidideal-gas-density-from-molar-massv1"></a>
### 이상기체의 밀도 (Ideal gas density)

`fluid.ideal-gas-density-from-molar-mass.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
\rho=\frac{pM}{R_uT}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `absolutePressure` | 압력 | Pa (absolute) | 필수 |  |
| `molarMass` | 몰질량 | kg/mol | 필수 |  |
| `absoluteTemperature` | 온도 | K | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `density` | 밀도 | kg/m³ |

**가정**

- 이상기체 또는 이상기체 근사가 유효한 단일 기체 상태에만 적용합니다.
- 압력은 절대압이며 온도는 절대온도입니다. 혼합물은 상태에 해당하는 평균 몰질량을 입력합니다.
- 범용 몰 기체상수는 8.31446261815324 J/(mol·K)를 사용합니다.

**적용 조건**

- 이상기체 근사
- 절대압과 절대온도
- 같은 혼합물·같은 상태에 대한 몰질량

**한계**

- 실제 기체(비이상) 거동은 모델링하지 않음

**근거**

- 몰질량으로 표현한 NASA 이상기체 상태방정식; 정확한 몰 기체상수는 수치를 반올림함.
- `SRC-NASA-IDEAL-GAS-01`: https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/equation-of-state-ideal-gas-2/, 식 유도(Deriving an Equation): p=rho R_specific T 및 R_specific=R_universal/M
- `SRC-NIST-MOLAR-GAS-CONSTANT-01`: https://physics.nist.gov/cgi-bin/cuu/Value?r, 2022 CODATA 몰 기체상수; 수치 반올림
- 기준 테스트: `nasa-ideal-gas-density`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.ideal-gas-density-from-molar-mass.v1",
  "inputs": {
    "absolutePressure": "? kPa(a)",
    "molarMass": "? kg/mol",
    "absoluteTemperature": "? K"
  }
}
```

</details>

<a id="fluidideal-isentropic-choked-mass-flowv1"></a>
### 완전기체 이상 노즐의 초크 질량유량 (Choked mass flow rate of an ideal nozzle for a perfect gas)

`fluid.ideal-isentropic-choked-mass-flow.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
\dot m_*=A_*p_t\sqrt{\frac{\gamma}{R T_t}}\left(\frac{2}{\gamma+1}\right)^{\frac{\gamma+1}{2(\gamma-1)}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `throatArea` | 면적 | m² | 필수 |  |
| `upstreamStagnationPressure` | 압력 | Pa (absolute) | 필수 |  |
| `upstreamStagnationTemperature` | 온도 | K | 필수 |  |
| `specificHeatRatio` | 비율 | – | 필수 |  |
| `specificGasConstant` | 기체 상수 | J/(kg·K) | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `massFlow` | 질량 유량 | kg/s |

**가정**

- 열량적으로 완전한 이상기체의 등엔트로피 유동이며 목에서 마하 수가 1인 이상 노즐입니다.
- 압력과 온도는 상류 정체 절대압과 정체 절대온도, 면적은 초크된 목의 단면적입니다.
- 손실과 열전달은 무시합니다. 실제 노즐 유출계수나 밸브의 ISO 6358 실측 계수는 포함하지 않습니다.
- γ는 정압·정적 비열비이며 R은 해당 기체의 질량 기준 비기체상수입니다.

**적용 조건**

- 열량적 완전 이상기체와 등엔트로피 유동
- 음속 노즐 목, 목 면적은 양수, 정체 절대압·절대온도 사용

**한계**

- 유출계수나 경험적 밸브 유량계수는 반영하지 않음
- 임의의 부품이 초킹(choked) 상태인지는 판정하지 않음

**근거**

- 음속 목(M=1)에서 계산한 NASA 이상 압축성 유동 질량 유량 식.
- `SRC-NASA-CHOKED-MASS-FLOW-01`: https://www.grc.nasa.gov/www/k-12/airplane/mflchk.html, 식 10 및 초킹 M=1
- 기준 테스트: `nasa-ideal-choked-mass-flow`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.ideal-isentropic-choked-mass-flow.v1",
  "inputs": {
    "throatArea": "? m²",
    "upstreamStagnationPressure": "? kPa(a)",
    "upstreamStagnationTemperature": "? K",
    "specificHeatRatio": "?",
    "specificGasConstant": "? J/(kg·K)"
  }
}
```

</details>

<a id="fluidlaminar-circular-pipe-darcy-factorv1"></a>
### 원형관 층류 Darcy 마찰계수 (Darcy friction factor for laminar flow in a circular pipe)

`fluid.laminar-circular-pipe-darcy-factor.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
f_D=\frac{64}{Re_D}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `reynoldsNumber` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `darcyFrictionFactor` | 비율 | – |

**가정**

- 단상 정상 완전발달 원형관 층류에서 관 내경 기준 Reynolds 수를 사용합니다.
- 결과는 Darcy 마찰계수이며 Fanning 마찰계수가 아닙니다.
- 0 < Re < 2300 범위만 허용합니다. 천이·난류와 국부 손실은 계산하지 않습니다.

**적용 조건**

- 원형관 내 정상 완전 발달 단상 유동
- 0 < 내경 기준 레이놀즈 수 < 2300

**한계**

- Fanning이 아닌 Darcy 마찰계수
- 천이, 난류, 국부 손실은 제외함

**근거**

- 완전 발달 원형관 층류 Darcy 마찰계수 f_D=64/Re_D.
- `SRC-NASA-LAMINAR-DARCY-01`: https://ntrs.nasa.gov/api/citations/19660025317/downloads/19660025317.pdf, 관 내 층류 유동, Darcy-Weisbach 마찰계수
- 기준 테스트: `nasa-laminar-darcy-factor`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.laminar-circular-pipe-darcy-factor.v1",
  "inputs": {
    "reynoldsNumber": "?"
  }
}
```

</details>

<a id="fluidlaminar-circular-pipe-thermal-entry-lengthv1"></a>
### 원형관 층류 열적 입구 길이 근사 (Approximate thermal entry length for laminar flow in a circular pipe)

`fluid.laminar-circular-pipe-thermal-entry-length.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
L_t\approx0.05Re_D Pr D
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `reynoldsNumber` | 비율 | – | 필수 |  |
| `prandtlNumber` | 비율 | – | 필수 |  |
| `innerDiameter` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `thermalEntryLength` | 길이 | m |

**가정**

- 단상 원형관 층류의 열적 입구 길이에 대한 근사식입니다.
- Reynolds 수와 Prandtl 수는 같은 유체 상태에서 구하며 내경 기준 0 < Re ≤ 2300에만 사용합니다.
- 입구 및 벽면 조건과 완전 발달의 정의에 따라 실제 길이는 달라질 수 있습니다.

**적용 조건**

- 원형관 내 단상 층류 유동
- 내경 기준 Re, 0 < Re <= 2300; Pr > 0

**한계**

- 근사 추정값; 입구·벽면·발달 조건에 따라 실제 길이가 달라짐
- 난류 유동 상관식이 아님

**근거**

- 층류 열적 입구 길이 추정 L_t/D ≈ 0.05 Re Pr.
- `SRC-NASA-THERMAL-ENTRY-01`: https://ntrs.nasa.gov/api/citations/20170005169/downloads/20170005169.pdf, 유체역학 및 열적 고려사항(Hydrodynamics and Thermal Considerations), 층류 열적 입구 길이
- 기준 테스트: `nasa-laminar-thermal-entry`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.laminar-circular-pipe-thermal-entry-length.v1",
  "inputs": {
    "reynoldsNumber": "?",
    "prandtlNumber": "?",
    "innerDiameter": "? mm"
  }
}
```

</details>

<a id="fluidmass-flow-from-actual-volume-flowv1"></a>
### 실제 체적유량에서 질량유량 (Mass flow rate from actual volumetric flow rate)

`fluid.mass-flow-from-actual-volume-flow.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
\dot m=\rho Q
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `actualVolumetricFlow` | 체적 유량 | m³/s | 필수 |  |
| `density` | 밀도 | kg/m³ | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `massFlow` | 질량 유량 | kg/s |

**가정**

- 체적유량은 해당 유체의 밀도와 같은 압력·온도·조성에서 측정한 실제 유량입니다.
- 표준 체적유량은 실제 상태로 변환한 뒤 입력합니다.

**적용 조건**

- 밀도와 실제 체적유량이 같은 유체 상태에 대한 값임

**한계**

- 표준 체적유량은 실제 조건으로 환산해야 함

**근거**

- 같은 유체 상태를 사용하는 NASA 질량 유량·통과 체적 관계식.
- `SRC-NASA-VOLUME-FLOW-01`: https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/mass-flow-rate/, 질량 유량(Mass Flow Rate): 통과 체적 V=A v t, 질량 유량 m_dot=rho A v
- 기준 테스트: `nasa-mass-volume-flow-forward`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.mass-flow-from-actual-volume-flow.v1",
  "inputs": {
    "actualVolumetricFlow": "? L/min",
    "density": "? kg/m³"
  }
}
```

</details>

<a id="fluidnpsh-availablev1"></a>
### 유효흡입양정 NPSHa (흡입측 조건으로부터) (Net positive suction head available from the suction conditions)

`fluid.npsh-available.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

펌프 입구의 유효흡입양정 NPSHa = (p_surface - p_vapor)/(ρ·g) + z - h_loss를 구합니다. 액면에 걸리는 절대압력에 펌프 중심선 위 액면 높이의 정수두(흡상이면 음수)를 더하고, 흡입관 손실과 증기압을 빼며, 모두 펌프로 보내는 액체의 수두로 나타냅니다. NPSHr을 주면 여유와 NPSHa/NPSHr 비도 냅니다.

```math
\mathrm{NPSH_a}=\frac{p_s-p_v}{\rho g}+z-h_f
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `surfacePressure` | 압력 | Pa (absolute) | 필수 |  |
| `vaporPressure` | 압력 | Pa (absolute) | 필수 |  |
| `liquidDensity` | 밀도 | kg/m³ | 필수 |  |
| `liquidLevelAbovePump` | 길이 | m | 필수 |  |
| `suctionHeadLoss` | 길이 | m | 선택 |  |
| `suctionPressureLoss` | 압력 | Pa (differential) | 선택 |  |
| `npshRequired` | 길이 | m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `surfacePressureHead` | 길이 | m |
| `vaporPressureHead` | 길이 | m |
| `suctionLossHead` | 길이 | m |
| `npshAvailable` | 길이 | m |
| `npshMargin` | 길이 | m |
| `npshRatio` | 비율 | – |
| `npshVerdict` | 텍스트 | – |

**가정**

- surfacePressure는 액면에 걸리는 절대압력(개방 탱크는 대기압, 밀폐 용기는 용기 압력)이고, vaporPressure는 물성표에서 읽은 펌핑 온도에서의 액체 절대 증기압입니다. 둘 다 절대압력입니다.
- liquidLevelAbovePump는 펌프 중심선 위 액면의 높이로, 압입 흡입은 양수, 흡상은 음수입니다. 용기가 내려가는 가장 낮은 액면을 쓰세요.
- 흡입관과 입구 손실은 suctionHeadLoss로 펌프로 보내는 액체의 수두로 주거나, suctionPressureLoss로 '12 kPa(d)' 같은 차압으로 주면 액체 밀도로 환산합니다. 찬물 기준 수주 단위(inH₂O, mH₂O)로 구한 손실은 핸드북처럼 압력으로 환산됩니다.
- 입구의 속도수두와 녹아 있거나 섞인 기체는 포함하지 않습니다. NPSHa는 펌프의 NPSHr보다 여유 있게 커야 하며, 필요한 여유는 펌프와 용도에 따라 달라 여기서는 판정하지 않습니다.

**적용 조건**

- 개방 또는 밀폐 용기에서 액체를 빨아들이는 정상 흡입

**한계**

- 흡입 손실수두와 펌핑 온도에서의 증기압은 주어야 합니다
- 펌프 입구의 속도수두와 녹아 있는 기체는 포함하지 않습니다

**근거**

- NPSHa = (p_surface - p_vapor)/(ρ·g) + z - h_loss로, 액면 압력에 정수두(흡상이면 음수)를 더하고 흡입 마찰수두와 증기압을 빼며, 모두 펌프로 보내는 액체의 수두입니다. 책의 핫웰 복수 펌프(절대 2.0 inHg, 펌프 위 10 ft, 찬물 기준 마찰 5 ft, 62.0 lb/ft³의 100 °F 물, 증기압 0.949 psia)를 재현합니다: 마찰 5.03 ft와 증기압 2.204 ft는 책과 같고, 액면 수두는 2.0 × 1.133 × 62.4/62.0 = 2.28 ft로 책에 인쇄된 2.24가 아니므로 NPSHa는 5.04 ft입니다(책 5.01).
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Net positive suction head for hot-liquid pumps' 절, 7.41쪽
- 기준 테스트: `test_npsh_available_hot_well_book_example`, `test_npsh_available_lift_and_margin`, `test_npsh_available_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.npsh-available.v1",
  "inputs": {
    "surfacePressure": "? kPa(a)",
    "vaporPressure": "? kPa(a)",
    "liquidDensity": "? kg/m³",
    "liquidLevelAbovePump": "? mm",
    "suctionHeadLoss": "? mm  (optional)",
    "suctionPressureLoss": "? kPa(d)  (optional)",
    "npshRequired": "? mm  (optional)"
  }
}
```

</details>

<a id="fluidorifice-us-cv-referencev1"></a>
### 기준 시험점의 오리피스 미국식 Cv 수치 (Orifice US Cv value at the reference test point)

`fluid.orifice-us-cv-reference.v1` · 선정용 · **estimate_only** (대략적인 선정용 추정)

물 60°F·차압 1 psi의 해당 오리피스 계수로 정의상 미국식 Cv 수치를 계산합니다.

```math
C_{v,\mathrm{US}}=\frac{C_{d,\mathrm{ref}}\pi d^2}{4(3.785411784\cdot10^{-3}/60)}\sqrt{\frac{2\cdot6894.757293168361}{\rho_{60F}}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `orificeDiameter` | 길이 | m | 필수 |  |
| `referenceDischargeCoefficient` | 비율 | – | 필수 |  |
| `referenceWaterDensity60F` | 밀도 | kg/m³ | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `usLiquidCv` | 수 | – |

**가정**

- Cd_ref는 동일 오리피스와 차압 탭의 물 60°F, 차압 1 psi에서 이 단순식에 적합하게 실험 또는 지정된 기준 유출계수입니다. 운전점 Cd와 같다고 추정하지 않습니다.
- 입력 밀도는 해당 60°F 기준 물의 밀도여야 하며 그 상태와 값의 적합성은 사용자가 확인합니다. 이 함수는 물성이나 실험 조건을 검증하지 않습니다.
- 접근유속 및 지름비 β 보정이 중요하면 별도 검증된 모델이 필요합니다. β를 자동 보정하지 않고 제조사 공인 Cv나 밸브 크기 선정을 보장하지 않습니다.
- 출력은 차압 1 psi 물 60°F의 US gallon/min 유량 수치로 정의된 미국식 Cv입니다. 계수의 수치가 단위 규약에 의존한다는 점에 주의합니다.

**적용 조건**

- 60°F 물과 1 psi 기준에서 동일한 오리피스와 압력 탭을 쓰고, 그에 대응하는 계수와 밀도를 입력함

**한계**

- 제조사 인증 Cv가 아님; 기준 계수를 운전 조건 계수로부터 추정하지 않음
- 베타(직경비)나 접근 유속 보정은 없음

**근거**

- 60°F 물, 1 psi 기준점에 대해 명시적으로 입력한 오리피스 계수로 구한 미국식 Cv 값.
- `SRC-USBR-ORIFICE-FLOW-01`: https://www.usbr.gov/tsc/techreferences/mands/wmm/chap14_03.html, 식 14-2b
- `SRC-FISHER-VALVE-CV-US-01`: https://www.emerson.com/is/content/emerson/en/final-control/flow-controls/documents/d351798x012_11.pdf, 미국식 Cv 정의
- `SRC-NIST-CONVERSION-01`: https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8
- 기준 테스트: `usbr-reference-us-cv`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.orifice-us-cv-reference.v1",
  "inputs": {
    "orificeDiameter": "? mm",
    "referenceDischargeCoefficient": "?",
    "referenceWaterDensity60F": "? kg/m³"
  }
}
```

</details>

<a id="fluidoverall-heat-transferv1"></a>
### 총괄 열전달 (Q = U·A·ΔT) (Overall heat transmission Q = U·A·ΔT)

`fluid.overall-heat-transfer.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

총괄 열전달계수로 면을 지나는 열류량 Q = U·A·ΔT를 구합니다. ΔT는 직접 주거나 고온·저온 온도로 줍니다.

```math
Q=U\,A\,\Delta T
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `overallHeatTransferCoefficient` | 열전달계수 | W/(m²·K) | 필수 |  |
| `area` | 면적 | m² | 필수 |  |
| `temperatureDifference` | 온도차 | K | 선택 |  |
| `hotTemperature` | 온도 | K | 선택 |  |
| `coldTemperature` | 온도 | K | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `temperatureDifferenceUsed` | 온도차 | K |
| `heatFlow` | 동력 | W |

**가정**

- 정상 열류이며, U는 막, 층, 오염을 모두 포함한 면 전체의 총괄 계수입니다(fluid.wall-conduction.v1이 층으로부터 U를 구합니다).
- temperatureDifference를 주거나, 양쪽의 hotTemperature와 coldTemperature를 주세요. 면을 따라 유체 온도가 바뀌는 열교환기에는 fluid.heat-exchanger-lmtd.v1의 대수평균온도차를 쓰세요.

**적용 조건**

- 총괄 계수 U를 아는 정상 열류

**한계**

- U에는 이미 그 면의 막, 층, 오염이 포함되어 있어야 합니다

**근거**

- 총괄 계수로 면을 지나는 열류량 Q = U·A·ΔT를 구합니다. Hicks의 이중 유리창 예제(U = 0.45 Btu/(h·ft²·°F), 928 ft², 70 °F)의 29,200 Btu/h를 재현합니다.
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Building or structure heat-loss determination' 절, 16.53-16.54쪽 (HL = U·A·Δt)
- 기준 테스트: `test_overall_heat_transfer_window_book_example`, `test_overall_heat_transfer_from_temperatures_and_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.overall-heat-transfer.v1",
  "inputs": {
    "overallHeatTransferCoefficient": "? W/(m²·K)",
    "area": "? m²",
    "temperatureDifference": "? K  (optional)",
    "hotTemperature": "? K  (optional)",
    "coldTemperature": "? K  (optional)"
  }
}
```

</details>

<a id="fluidprandtl-numberv1"></a>
### Prandtl 수 (Prandtl number)

`fluid.prandtl-number.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
Pr=\frac{c_p\mu}{k}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `specificHeat` | 비열 | J/(kg·K) | 필수 |  |
| `dynamicViscosity` | 점성계수 | Pa·s | 필수 |  |
| `thermalConductivity` | 열전도율 | W/(m·K) | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `prandtlNumber` | 비율 | – |

**가정**

- 비열 cp는 질량 기준 정압 비열이며 점도 μ는 동적 점도입니다.
- 비열·점도·열전도율은 같은 유체의 같은 온도와 압력에 대응합니다.

**적용 조건**

- 점성계수, 비열, 열전도율이 같은 유체·같은 상태에 대한 값임

**한계**

- 동점성계수가 아닌 점성계수(동역학적 점성계수)가 필요함
- 열전달 상관식을 선택하거나 검증하지 않음

**근거**

- 점성계수, 비열, 열전도율을 사용한 NASA의 프란틀 수 정의.
- `SRC-NASA-PRANDTL-01`: https://ntrs.nasa.gov/api/citations/20200001620/downloads/20200001620.pdf, NASA/TM—2020-220473 인쇄 p. 6 식 (4): Pr=mu cp/k
- 기준 테스트: `nasa-prandtl-same-state-si`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.prandtl-number.v1",
  "inputs": {
    "specificHeat": "? J/(kg·K)",
    "dynamicViscosity": "? Pa·s",
    "thermalConductivity": "? W/(m·K)"
  }
}
```

</details>

<a id="fluidpump-affinityv1"></a>
### 펌프 상사법칙: 회전수·임펠러 지름 변화의 유량·양정·동력 (Pump affinity laws: flow, head and power at a new speed or impeller diameter)

`fluid.pump-affinity.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

알고 있는 운전점 하나로부터 원심 펌프(또는 팬)의 새 회전수, 가공한 임펠러, 기하학적으로 상사한 크기에서의 유량, 양정, 동력, NPSHr을 구합니다: Q2 = Q1·Kd^a·Kn, H2 = H1·Kd²·Kn², P2 = P1·Kd^b·Kn³이며, Kn = N2/N1, Kd = D2/D1, 임펠러 가공은 a = 1, b = 3, 상사 펌프는 a = 3, b = 5입니다.

```math
Q_2=Q_1K_d^{a}K_n,\quad H_2=H_1K_d^2K_n^2,\quad P_2=P_1K_d^{b}K_n^3,\quad K_n=\frac{N_2}{N_1},\ K_d=\frac{D_2}{D_1}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `referenceSpeed` | 각속도 | rad/s | 선택 |  |
| `newSpeed` | 각속도 | rad/s | 선택 |  |
| `referenceImpellerDiameter` | 길이 | m | 선택 |  |
| `newImpellerDiameter` | 길이 | m | 선택 |  |
| `diameterLaw` | 텍스트 | – | 선택 | `impeller-trim`, `geometric-similarity` |
| `referenceFlow` | 체적 유량 | m³/s | 선택 |  |
| `referenceHead` | 길이 | m | 선택 |  |
| `referencePower` | 동력 | W | 선택 |  |
| `referenceNpshRequired` | 길이 | m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `speedRatio` | 비율 | – |
| `diameterRatio` | 비율 | – |
| `newFlow` | 체적 유량 | m³/s |
| `newHead` | 길이 | m |
| `newPower` | 동력 | W |
| `newNpshRequired` | 길이 | m |

**가정**

- 같은 액체이고 점성 영향은 무시할 만하며 두 점의 효율이 거의 같다고 봅니다. 환산한 점은 새 펌프 곡선 위의 대응점이며, 정압 양정이 있는 시스템 곡선 위의 운전점이 아닙니다.
- 회전수 변경은 referenceSpeed와 newSpeed를, 지름 변경은 referenceImpellerDiameter와 newImpellerDiameter를 diameterLaw와 함께 주고, 둘 다 줄 수도 있습니다. referenceFlow, referenceHead, referencePower, referenceNpshRequired 중 준 값을 각각 환산합니다.
- diameterLaw 'impeller-trim'은 같은 펌프의 임펠러를 깎은 경우입니다(Q ∝ D, H ∝ D², P ∝ D³). 근사식이며 비속도가 낮은 펌프의 작은 가공에 가장 잘 맞고, NPSHr은 예측하지 않습니다. 'geometric-similarity'는 모든 치수를 비례로 키우거나 줄인 펌프입니다(Q ∝ D³, H와 NPSHr ∝ D², P ∝ D⁵).
- 동력은 Kn³을 씁니다. 핸드북의 일반식에는 Kn⁵로 인쇄되어 있지만, 책의 풀이 예제와 물리 법칙은 Kn³입니다.

**적용 조건**

- 같은 유체에서 효율이 거의 일정한 원심 펌프와 팬
- 같은 펌프의 작은 임펠러 가공, 기하학적으로 상사한 펌프

**한계**

- 점성이 큰 액체, 큰 가공, 최고효율점에서 먼 운전점은 정확도가 떨어집니다
- 시스템 곡선은 포함하지 않습니다. 새 운전점은 환산한 펌프 곡선만이 아니라 시스템 곡선 위에 놓입니다

**근거**

- 상사법칙: 회전수 변경은 Q ∝ N, H ∝ N², P ∝ N³, 같은 펌프의 임펠러 가공은 Q ∝ D, H ∝ D², P ∝ D³, 기하학적으로 상사한 펌프 사이는 Q ∝ Kd³·Kn, H와 NPSHr ∝ Kd²·Kn², P ∝ Kd⁵·Kn³입니다. 책은 일반식의 동력 법칙에 Kn⁵를 인쇄했지만, 책의 풀이 예제(6.9 hp, 51.8 hp)는 물리적 지수이기도 한 Kn³을 쓰므로 Kn³을 씁니다. 네 가지 풀이를 재현합니다: 1800→1200 rpm(2000 gpm, 88.9 ft, 51.8 hp), 12→10 in 가공(2500 gpm, 138.8 ft, 101.2 hp), 1750 rpm의 모형(250 gpm, 87.5 ft, NPSHr 2.5 ft, 6.9 hp), 1170 rpm의 20 in 원형(1155 gpm, 141.9 ft, 4.05 ft, 51.5 hp; 책은 Kd와 Kn을 1.905와 0.335로 반올림해 1158, 142.5, 4.06, 51.8).
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Similarity or affinity laws for centrifugal pumps' 절, 7.16-7.17쪽
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Similarity or affinity laws in centrifugal pump selection' 절, 7.17-7.18쪽
- 기준 테스트: `test_pump_affinity_speed_and_trim_book_example`, `test_pump_affinity_geometric_similarity_book_example`, `test_pump_affinity_units_and_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.pump-affinity.v1",
  "inputs": {
    "referenceSpeed": "? rpm  (optional)",
    "newSpeed": "? rpm  (optional)",
    "referenceImpellerDiameter": "? mm  (optional)",
    "newImpellerDiameter": "? mm  (optional)",
    "diameterLaw": "impeller-trim | geometric-similarity  (optional)",
    "referenceFlow": "? L/min  (optional)",
    "referenceHead": "? mm  (optional)",
    "referencePower": "? W  (optional)",
    "referenceNpshRequired": "? mm  (optional)"
  }
}
```

</details>

<a id="fluidpump-powerv1"></a>
### 펌프 수동력·축동력·모터 입력 (P = ρgQH/η) (Pump hydraulic, shaft and motor input power)

`fluid.pump-power.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

유량과 양정(ρ·g·Q·H) 또는 승압(Q·Δp)으로 펌프 수동력을 구하고, 펌프 효율로 축동력을, 모터 효율로 모터 입력 동력을 구한다.

```math
P_h=\rho gQH=Q\,\Delta p,\quad P_s=\frac{P_h}{\eta_p},\quad P_m=\frac{P_s}{\eta_m}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `volumeFlow` | 체적 유량 | m³/s | 필수 |  |
| `head` | 길이 | m | 선택 |  |
| `pressureRise` | 압력 | Pa (differential) | 선택 |  |
| `density` | 밀도 | kg/m³ | 선택 |  |
| `fluid` | 텍스트 | – | 선택 | `water` |
| `fluidTemperature` | 온도 | K | 선택 |  |
| `pumpEfficiency` | 비율 | – | 선택 |  |
| `motorEfficiency` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `hydraulicPower` | 동력 | W |
| `shaftPower` | 동력 | W |
| `motorInputPower` | 동력 | W |
| `overallEfficiency` | 비율 | – |

**가정**

- head(펌프 전양정, 이송 액체의 m 단위)와 pressureRise(흡입과 토출 사이에서 펌프가 올리는 압력) 중 정확히 하나만 입력한다.
- density는 head를 쓸 때만 쓰며, 기본값은 약 20 °C 물인 998 kg/m³입니다. 다른 액체나 온도라면 값을 주거나, fluid를 'water'로 주면(fluidTemperature, 기본 20 °C) fluid.water-air-properties.v1에서 읽습니다. g는 표준값 9.80665 m/s²입니다. pressureRise는 수주(mH2O(d), mmH2O(d), 관례값 1 m당 9806.65 Pa)로도 쓸 수 있습니다.
- pumpEfficiency와 motorEfficiency는 선택 입력이다. pumpEfficiency가 없으면 수동력만 구하고, motorInputPower에는 둘 다 필요하다. 운전점의 펌프 성능 곡선과 모터 데이터시트에서 값을 가져온다.
- 비압축성 액체의 정상 유동으로 본다. 모터 정격은 축동력에 사용 여유를 두어 고르며, 모터 입력은 그 부하에서 모터가 받는 전기 동력이다.

**적용 조건**

- 비압축성 액체의 정상 유동
- 운전점에서의 펌프·모터 효율

**한계**

- 배관 손실 수두는 사용자가 양정에 포함해야 한다
- 모터 정격 여유와 부분 부하 효율은 반영하지 않는다

**근거**

- 수동력은 q·ρ·g·h, 차압으로는 q·p이고, 축동력은 수동력을 펌프 효율로 나눈 값, 모터 입력은 축동력(제동 동력)을 모터 효율로 나눈 값이다. 첫 번째 출처의 SI 예제 0.027 kW와 두 번째 출처 예제 10.1의 모터 입력 158 hp를 재현한다.
- `SRC-ETB-PUMP-POWER-01`: https://www.engineeringtoolbox.com/pumps-power-d_505.html, 식 (1), (3)과 SI 예제
- `SRC-LIBRETEXTS-WATER-HP-01`: https://workforce.libretexts.org/Bookshelves/Water_Systems_Technology/Water_131%3A_Advanced_Water_Mathematics_(Alvord)/10%3A_Horsepower_and_Efficiency/10.01%3A_The_Power_of_Water, 수마력·제동마력·모터 마력; 예제 10.1
- 기준 테스트: `test_pump_power_from_head`, `test_pump_power_from_pressure_rise`, `test_pump_power_libretexts_example_10_1`, `test_pump_power_input_errors`, `test_pump_pressure_rise_in_metres_of_water`, `test_pump_power_density_from_the_water_table`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.pump-power.v1",
  "inputs": {
    "volumeFlow": "? L/min",
    "head": "? mm  (optional)",
    "pressureRise": "? kPa(d)  (optional)",
    "density": "? kg/m³  (optional)",
    "fluid": "water  (optional)",
    "fluidTemperature": "? K  (optional)",
    "pumpEfficiency": "?  (optional)",
    "motorEfficiency": "?  (optional)"
  }
}
```

</details>

<a id="fluidpump-specific-speedv1"></a>
### 펌프 비속도와 흡입 비속도 (Ns = N·√Q/H^0.75) (Pump specific speed and suction specific speed)

`fluid.pump-specific-speed.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

최고효율점에서의 비속도 Ns = N·√Q/H^0.75로 임펠러 형식(반경류, 사류, 축류)을 가늠합니다. 미국 단위(rpm, gpm, ft), 미터 단위(rpm, m³/s, m), 무차원 ω·√Q/(g·H)^0.75로 내고, NPSHr을 주면 흡입 비속도 S = N·√Q/NPSHr^0.75도 냅니다.

```math
N_s=\frac{N\sqrt{Q}}{H^{0.75}},\quad S=\frac{N\sqrt{Q}}{\mathrm{NPSH_r}^{0.75}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `speed` | 각속도 | rad/s | 필수 |  |
| `flow` | 체적 유량 | m³/s | 필수 |  |
| `head` | 길이 | m | 필수 |  |
| `npshRequired` | 길이 | m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `specificSpeedUS` | 비율 | – |
| `specificSpeedMetric` | 비율 | – |
| `specificSpeedDimensionless` | 비율 | – |
| `suctionSpecificSpeedUS` | 비율 | – |
| `suctionSpecificSpeedMetric` | 비율 | – |

**가정**

- speed, flow, head는 최고효율점 값입니다. 분류 선도가 쓰는 대로 유량은 임펠러 흡입구 하나당(양흡입 임펠러는 펌프 유량의 절반), 양정은 단당 값을 주세요.
- 미국 단위 Ns는 미터 단위 nq(rpm, m³/s, m)의 약 51.6배입니다. 무차원 값은 ω를 rad/s로, g = 9.80665 m/s²를 씁니다.

**적용 조건**

- 최고효율점의 원심·사류·축류 펌프

**한계**

- 유량은 임펠러 흡입구 하나당, 양정은 단당 값으로 사용자가 줍니다

**근거**

- 최고효율점에서의 비속도 Ns = N·√Q/H^0.75와 흡입 비속도 S = N·√Q/NPSHr^0.75를 책의 미국 단위(rpm, gpm, ft)로 구하고, rpm, m³/s, m의 미터 형식과 무차원 형식 ω·√Q/(g·H)^0.75도 냅니다. 책의 시험 모형 펌프(3500 rpm, 500 gpm, 350 ft, NPSHr 10 ft)를 재현합니다: Ns 967과 S 13,900(책 965와 13,900).
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Similarity or affinity laws in centrifugal pump selection' 절, 3단계, 7.18쪽
- 기준 테스트: `test_pump_specific_speed_book_example`, `test_pump_specific_speed_metric_and_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.pump-specific-speed.v1",
  "inputs": {
    "speed": "? rpm",
    "flow": "? L/min",
    "head": "? mm",
    "npshRequired": "? mm  (optional)"
  }
}
```

</details>

<a id="fluidpure-substance-saturated-vapor-fractionv1"></a>
### 순수 물질의 평형 포화 증기 부피분율 (Equilibrium saturated vapor volume fraction of a pure substance)

`fluid.pure-substance-saturated-vapor-fraction.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
y_{\mathrm{sat}}=p_{\mathrm{sat}}/P
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `saturationVaporPressure` | 압력 | Pa (absolute) | 필수 |  |
| `totalPressure` | 압력 | Pa (absolute) | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `saturatedVolumeFraction` | 비율 | – |

**가정**

- 순수 물질의 증기와 액체가 같은 온도에서 평형이고 기체 혼합물을 이상기체로 근사합니다.
- 입력 포화 증기압과 전체 압력은 같은 상태의 절대압입니다. 결과 0–1은 부피분율이며 100을 곱하면 부피 퍼센트입니다.
- 포화 분율은 실제 측정 농도, 노출량, 가연한계 또는 안전 판정이 아닙니다.

**적용 조건**

- 기액 평형 상태의 순물질
- 이상기체 혼합물이며 절대압은 같은 상태 기준

**한계**

- 실측 농도, 노출량, 폭발(연소) 한계 또는 안전 승인이 아님
- 혼합물과 비평형 조건은 별도 처리가 필요함

**근거**

- 포화 증기압과 절대 전압으로 구한 포화 증기 체적분율.
- `SRC-CDC-SATURATED-VAPOR-01`: https://stacks.cdc.gov/view/cdc/202029/cdc_202029_DS1.pdf, 증기압과 대기압으로 구한 포화 증기 농도
- 기준 테스트: `cdc-saturated-vapor-fraction`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.pure-substance-saturated-vapor-fraction.v1",
  "inputs": {
    "saturationVaporPressure": "? kPa(a)",
    "totalPressure": "? kPa(a)"
  }
}
```

</details>

<a id="fluidsensible-cooling-airflowv1"></a>
### 냉각 유체 유량 (공기·액체): 열부하를 빼낼 체적·질량유량 (Coolant flow of air or liquid to carry away a heat load)

`fluid.sensible-cooling-airflow.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

냉각 공기나 액체(물, 오일, 냉각수)가 정해진 온도 상승으로 열부하를 빼내는 데 필요한 유량을, 여유 계수를 둔 정상 상태 현열 수지로 구합니다. 실제 조건의 체적유량과 질량유량을 보여 줍니다. 물이나 건조 공기는 밀도와 비열을 물성표에서 읽을 수 있습니다.

```math
\dot V=SF\frac{P}{\rho c_p\Delta T},\quad \dot m=\rho\dot V=SF\frac{P}{c_p\Delta T}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `coolingLoad` | 동력 | W | 필수 |  |
| `fluidDensity` | 밀도 | kg/m³ | 선택 |  |
| `specificHeat` | 비열 | J/(kg·K) | 선택 |  |
| `fluid` | 텍스트 | – | 선택 | `water`, `air` |
| `fluidTemperature` | 온도 | K | 선택 |  |
| `temperatureRise` | 온도차 | K | 필수 |  |
| `safetyFactor` | 비율 | – | 선택; 기본값 1 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `densityUsed` | 밀도 | kg/m³ |
| `specificHeatUsed` | 비열 | J/(kg·K) |
| `requiredActualVolumetricFlow` | 체적 유량 | m³/s |
| `requiredMassFlow` | 질량 유량 | kg/s |

**가정**

- 정상 단상 현열 수지이며 밀도와 정압비열은 실제 운전 조건과 온도 범위에 적합한 평균값입니다.
- 온도상승은 냉각 유체의 출구온도에서 입구온도를 뺀 값입니다. 0보다 커야 하며 절대온도가 아닌 온도차입니다.
- 여유율은 사용자가 선택한 무차원 값으로 1 이상입니다. 1은 여유를 더하지 않은 기본 현열 수지입니다.
- safetyFactor는 선택 입력이며 기본값은 1(여유 없음)입니다. 유량에 곱해지기만 하므로, 다른 여유율의 유량은 이 결과에 그 배수를 곱하면 됩니다.
- 잠열, 누출, 미입력 열원 및 축일·전기일은 따로 고려해야 합니다. 이 계산은 설비의 안전 승인이나 최소 환기량 판정이 아닙니다.
- 결과는 실제 상태의 m³/s입니다. m³/h로 표시할 때는 3600을 곱합니다. 기준 상태나 표준 체적유량이 아닙니다.
- 기체든 액체든 어떤 냉각 유체에도 쓸 수 있습니다. fluidDensity와 specificHeat를 주거나, fluid(water 또는 air)를 주면 약 1 atm 기준으로 fluid.water-air-properties.v1에서 읽습니다. 밀도는 fluidTemperature(기본 20 °C, 유량을 정한 지점의 온도로 보통 입구)에서, cp는 평균 온도 fluidTemperature + ΔT/2에서 읽습니다. fluidDensity나 specificHeat를 직접 주면 표 값 대신 그 값을 씁니다.
- requiredMassFlow는 ρ·V̇ = SF·P/(cp·ΔT)로, 밀도와 관계없습니다.

**적용 조건**

- 온도 상승이 양수인 정상 단상 현열 수지
- 실제 운전 상태의 밀도와 열용량; 계수 >=1

**한계**

- 잠열, 누설 및 기타 열원은 별도 처리가 필요함
- 환기 안전 또는 격리(밀폐) 승인이 아님

**근거**

- 현열 에너지 수지와 사용자가 선택한 풍량 계수로 구하며, 실제 상태 기준으로 출력함.
- `SRC-DOE-SENSIBLE-COOLING-01`: https://www.energy.gov/documents/doe-hdbk-1169-2003chapter-7pdf, 7장 글로브박스 냉각 풍량
- 기준 테스트: `doe-sensible-cooling-airflow`, `test_coolant_flow_of_water_from_the_table`, `test_coolant_flow_margin_defaults_to_one`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.sensible-cooling-airflow.v1",
  "inputs": {
    "coolingLoad": "? W",
    "fluidDensity": "? kg/m³  (optional)",
    "specificHeat": "? J/(kg·K)  (optional)",
    "fluid": "water | air  (optional)",
    "fluidTemperature": "? K  (optional)",
    "temperatureRise": "? K",
    "safetyFactor": "1  (optional; default 1)"
  }
}
```

</details>

<a id="fluidsensible-heat-to-fluidv1"></a>
### 유체가 얻는 현열 전달률 (공기·액체) (Sensible heat transfer rate to a flowing fluid (air or liquid))

`fluid.sensible-heat-to-fluid.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
\dot Q_{\mathrm{fluid}}=\dot m\,c_p(T_{\mathrm{out}}-T_{\mathrm{in}}),\quad \dot m=\rho\dot V
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `massFlow` | 질량 유량 | kg/s | 선택 |  |
| `actualVolumetricFlow` | 체적 유량 | m³/s | 선택 |  |
| `density` | 밀도 | kg/m³ | 선택 |  |
| `fluid` | 텍스트 | – | 선택 | `water`, `air` |
| `specificHeat` | 비열 | J/(kg·K) | 선택 |  |
| `inletTemperature` | 온도 | K | 필수 |  |
| `outletTemperature` | 온도 | K | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `massFlowUsed` | 질량 유량 | kg/s |
| `specificHeatUsed` | 비열 | J/(kg·K) |
| `heatToFluid` | 동력 | W |

**가정**

- 단상 정상유동이며 정압 비열은 일정하거나 지정한 온도 범위의 평균값입니다.
- 유체가 얻는 열을 양수로 정의합니다. MIT 원문의 벽으로 전달되는 열은 반대 부호입니다.
- 운동·위치 에너지 변화와 상변화, 축일·전기일 등 별도 일률은 무시합니다.
- massFlow를 주거나, actualVolumetricFlow를 density와 함께 주세요. density 대신 fluid(water 또는 air)를 주면 입구 온도(약 1 atm)에서의 밀도를 fluid.water-air-properties.v1에서 읽습니다. specificHeat도 같은 표에서 입구와 출구 온도의 평균값으로 읽을 수 있으며, 값을 직접 주면 그 값을 씁니다.

**적용 조건**

- 단상 정상 유동이며 비열은 일정하거나 적절한 평균값을 사용

**한계**

- 상변화, 축일, 운동·위치 에너지 변화는 제외함

**근거**

- 유체가 얻은 열을 나타내도록 부호를 반대로 한 MIT 정상 유동 열전달 관계식.
- `SRC-MIT-HEAT-EXCHANGER-01`: https://web.mit.edu/16.unified/www/FALL/thermodynamics/notes/node131.html, 18.5절 식 (18.26), 벽으로의 열전달; 유체의 열은 부호가 반대
- 기준 테스트: `mit-heat-to-fluid-signed`, `test_heat_to_fluid_from_volumetric_flow_and_fluid_name`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.sensible-heat-to-fluid.v1",
  "inputs": {
    "massFlow": "? kg/s  (optional)",
    "actualVolumetricFlow": "? L/min  (optional)",
    "density": "? kg/m³  (optional)",
    "fluid": "water | air  (optional)",
    "specificHeat": "? J/(kg·K)  (optional)",
    "inletTemperature": "? K",
    "outletTemperature": "? K"
  }
}
```

</details>

<a id="fluidsingle-orifice-incompressible-flowv1"></a>
### 단일 원형 오리피스의 비압축성 유량 (Incompressible flow rate through a single circular orifice)

`fluid.single-orifice-incompressible-flow.v1` · 선정용 · **estimate_only** (대략적인 선정용 추정)

측정 위치와 형상에 적용되는 유출계수와 유효 차압으로 원형 오리피스 유량을 추산합니다.

```math
Q=C_d\frac{\pi d^2}{4}\sqrt{\frac{2\Delta P}{\rho}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `orificeDiameter` | 길이 | m | 필수 |  |
| `dischargeCoefficient` | 비율 | – | 필수 |  |
| `pressureDrop` | 압력 | Pa (differential) | 선택 |  |
| `headDrop` | 길이 | m | 선택 |  |
| `fluidDensity` | 밀도 | kg/m³ | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `actualVolumetricFlow` | 체적 유량 | m³/s |

**가정**

- 정상 단상 비압축성 액체와 일정 밀도를 가정합니다. 차압은 압력 측정점의 높이가 같거나 위치수두를 반영한 유효 구동 차압이어야 합니다.
- Cd는 이 식의 형상·압력 탭 위치·유동 및 측정 조건에 적합하게 실험 또는 지정한 유출계수입니다. 어떤 보정이 계수에 포함되는지 확인합니다.
- 접근유속 및 지름비 β 보정이 중요하면 이 단순식을 적용하지 말고 해당 조건에 맞는 별도 오리피스 모델과 보정을 사용합니다.
- 이 함수는 1/sqrt(1−β⁴) 보정이나 ISO 오리피스 유량계를 자동으로 구현하지 않으며, 압축성·기포 발생·캐비테이션·점도 및 설치 영향도 검증하지 않습니다.
- pressureDrop을 fluidDensity와 함께 주거나, 오리피스 앞뒤의 수두 headDrop h를 흐르는 액체 기준 미터로 주세요(예: 자유 배출구 위의 탱크 수위). 이때 ΔP/ρ = g·h, Q = Cd·A·√(2·g·h)이므로 밀도가 필요 없습니다. 압력 단위로 쓴 수주(mH2O(d))는 1 m당 9806.65 Pa로 보고 fluidDensity가 필요합니다.

**적용 조건**

- 단상 비압축성 유동
- 유출계수가 형상, 압력 탭, 측정 조건에 맞는 값임

**한계**

- 베타(직경비), 접근 유속, 캐비테이션, 점성 보정은 자동으로 하지 않음
- 완전한 ISO 오리피스 유량계 모델이 아님

**근거**

- 지정한 유출계수와 유효 차압으로 구한 단일 오리피스 비압축성 실제 유량.
- `SRC-USBR-ORIFICE-FLOW-01`: https://www.usbr.gov/tsc/techreferences/mands/wmm/chap14_03.html, 식 14-2b
- 기준 테스트: `usbr-single-orifice-flow`, `test_orifice_flow_from_a_liquid_head`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.single-orifice-incompressible-flow.v1",
  "inputs": {
    "orificeDiameter": "? mm",
    "dischargeCoefficient": "?",
    "pressureDrop": "? kPa(d)  (optional)",
    "headDrop": "? mm  (optional)",
    "fluidDensity": "? kg/m³  (optional)"
  }
}
```

</details>

<a id="fluidturbulent-circular-pipe-colebrook-darcy-factorv1"></a>
### 원형관 난류 Colebrook Darcy 마찰계수 (Colebrook Darcy friction factor for turbulent flow in a circular pipe)

`fluid.turbulent-circular-pipe-colebrook-darcy-factor.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
\frac{1}{\sqrt{f_D}}=-2\log_{10}\!\left(\frac{\epsilon}{3.7D}+\frac{2.51}{Re_D\sqrt{f_D}}\right)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `reynoldsNumber` | 비율 | – | 필수 |  |
| `absoluteRoughness` | 길이 | m | 필수 |  |
| `innerDiameter` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `darcyFrictionFactor` | 비율 | – |

**가정**

- 단상 정상 완전발달 원형관 난류에서 내경 기준 Reynolds 수와 절대 조도를 사용합니다.
- 4000 < Re < 10⁸, 0 ≤ 조도/내경 ≤ 0.05 범위에만 적용합니다. 천이·극단 조도는 제외합니다.
- 결과는 Darcy 계수이며 Fanning 계수나 국부 손실 계수가 아닙니다.

**적용 조건**

- 원형관 내 정상 완전 발달 단상 난류 유동
- 4000 < Re < 10^8 및 0 <= 상대 조도 <= 0.05

**한계**

- Fanning이 아닌 Darcy 마찰계수
- 천이, 국부 손실, 명시한 한계를 넘는 적용은 제외함

**근거**

- 단조 이분법으로 푼 Colebrook 음함수형 Darcy 마찰계수.
- `SRC-NASA-COLEBROOK-01`: https://standards.nasa.gov/sites/default/files/standards/KSC/A/0/Historical/KSC-STD-Z-0017.pdf, §7.4.1 식 4, 원형관 난류 Colebrook 식
- `SRC-COLEBROOK-RANGE-01`: https://pmc.ncbi.nlm.nih.gov/articles/PMC8276860/, 서론(Introduction), 레이놀즈 수 및 상대 조도 적용 범위
- 기준 테스트: `colebrook-independent-residual`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.turbulent-circular-pipe-colebrook-darcy-factor.v1",
  "inputs": {
    "reynoldsNumber": "?",
    "absoluteRoughness": "? mm",
    "innerDiameter": "? mm"
  }
}
```

</details>

<a id="fluidus-liquid-cv-unchoked-flowv1"></a>
### 미국식 Cv 기준 비초크 액체 유량 (Non-choked liquid flow rate from US Cv)

`fluid.us-liquid-cv-unchoked-flow.v1` · 선정용 · **estimate_only** (대략적인 선정용 추정)

미국식 밸브 Cv와 물 60°F 기준 비중으로 실제 체적유량을 계산합니다.

```math
Q[\mathrm{US\ gal/min}]=C_v\sqrt{\Delta P[\mathrm{psi}]/G}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `usLiquidCv` | 수 | – | 필수 |  |
| `pressureDrop` | 압력 | Pa (differential) | 필수 |  |
| `specificGravity60F` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `actualVolumetricFlow` | 체적 유량 | m³/s |

**가정**

- Cv는 물 60°F, 차압 1 psi에서의 US liquid gallon/min 수치로 정의된 미국식 밸브 유량계수입니다. 숫자는 기준 단위에 의존하므로 무차원 물리상수로 취급하지 않습니다.
- 유동은 정상 단상 비압축성 액체의 비초크 조건이며, 점성 보정이 무시될 수 있어야 합니다.
- G는 같은 기준의 물 60°F 밀도 대비 유체 비중입니다. 밀도 kg/m³ 수치를 그대로 비중에 넣지 않습니다.
- 캐비테이션, 초크 여부, 밸브 압력 회복, 배관 영향 및 점도 보정은 판정하거나 계산하지 않습니다. 제조사 절차로 별도 확인해야 합니다.
- 출력은 실제 상태의 m³/s입니다. Cv의 정의 및 유체 상태를 확인하지 않은 표준·기준 체적유량이 아닙니다.

**적용 조건**

- 초킹되지 않은 단상 액체; 점성 영향은 무시할 수 있음
- 미국식 Cv와 60°F 물 기준 비중

**한계**

- 초킹, 캐비테이션, 압력 회복, 점성 보정 여부는 판정하지 않음
- Cv 수치 규약은 기준 단위에 따라 달라짐

**근거**

- 초킹되지 않은 비압축성 액체에 대한 Fisher 미국식 액체 Cv 관계식을 SI 실제 유량으로 환산.
- `SRC-FISHER-VALVE-CV-US-01`: https://www.emerson.com/is/content/emerson/en/final-control/flow-controls/documents/d351798x012_11.pdf, PDF p.1 액체 식 1
- `SRC-NIST-CONVERSION-01`: https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8, 미국 갤런과 psi
- 기준 테스트: `fisher-us-liquid-cv-flow`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.us-liquid-cv-unchoked-flow.v1",
  "inputs": {
    "usLiquidCv": "?",
    "pressureDrop": "? kPa(d)",
    "specificGravity60F": "?"
  }
}
```

</details>

<a id="fluidwall-conductionv1"></a>
### 평판·복합벽·원통벽 열전도 (Q = ΔT/ΣR) (Steady conduction through a plane, composite or cylindrical wall)

`fluid.wall-conduction.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

최대 네 겹까지 직렬로 겹친 벽을 지나는 정상 열류량을 구하며, 양쪽에 막 열전달계수를 줄 수 있습니다. Q = ΔT/ΣR이고, 평판층은 t/(k·A), 원통층은 ln(r_o/r_i)/(2π·k·L), 막은 1/(h·A)입니다. 열류량, 총괄 열전달계수 U = 1/(ΣR·A)(원통은 바깥 표면 기준), 각 표면과 층 경계의 온도를 냅니다. 막 없는 평판 한 겹이면 Q = k·A·ΔT/t입니다.

```math
Q=\frac{T_\mathrm{in}-T_\mathrm{out}}{\frac{1}{h_iA_i}+\sum R_j+\frac{1}{h_oA_o}},\quad R_\mathrm{plane}=\frac{t}{kA},\quad R_\mathrm{cyl}=\frac{\ln(r_o/r_i)}{2\pi kL}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `geometry` | 텍스트 | – | 필수 | `plane`, `cylinder` |
| `layer1Thickness` | 길이 | m | 필수 |  |
| `layer1Conductivity` | 열전도율 | W/(m·K) | 필수 |  |
| `layer2Thickness` | 길이 | m | 선택 |  |
| `layer2Conductivity` | 열전도율 | W/(m·K) | 선택 |  |
| `layer3Thickness` | 길이 | m | 선택 |  |
| `layer3Conductivity` | 열전도율 | W/(m·K) | 선택 |  |
| `layer4Thickness` | 길이 | m | 선택 |  |
| `layer4Conductivity` | 열전도율 | W/(m·K) | 선택 |  |
| `insideTemperature` | 온도 | K | 필수 |  |
| `outsideTemperature` | 온도 | K | 필수 |  |
| `insideFilmCoefficient` | 열전달계수 | W/(m²·K) | 선택 |  |
| `outsideFilmCoefficient` | 열전달계수 | W/(m²·K) | 선택 |  |
| `area` | 면적 | m² | 선택 |  |
| `innerDiameter` | 길이 | m | 선택 |  |
| `length` | 길이 | m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `heatFlow` | 동력 | W |
| `heatFlowDirection` | 텍스트 | – |
| `overallHeatTransferCoefficient` | 열전달계수 | W/(m²·K) |
| `outerDiameter` | 길이 | m |
| `insideSurfaceTemperature` | 온도 | K |
| `interface1Temperature` | 온도 | K |
| `interface2Temperature` | 온도 | K |
| `interface3Temperature` | 온도 | K |
| `outsideSurfaceTemperature` | 온도 | K |

**가정**

- 정상 상태 1차원 전도이며, 각 층의 열전도율은 일정하고 벽 안에서 열이 생기지 않는다고 봅니다.
- 층은 안쪽부터 번호를 매깁니다. layer1이 안쪽(원통이면 innerDiameter 구멍 쪽)에, 마지막 층이 바깥쪽에 닿습니다. 각 층의 두께와 열전도율은 함께 주고, layer1부터 layer4까지 빠짐없이 차례로 주세요.
- insideTemperature와 outsideTemperature는 그쪽 막 열전달계수를 주면 유체 온도, 주지 않으면 그쪽 벽 표면 온도입니다. 열류량은 크기와 방향으로 나타냅니다.
- geometry 'plane'은 열이 지나는 면적 area가 필요합니다. geometry 'cylinder'는 innerDiameter와 length가 필요하며, 바깥지름은 층 두께의 두 배씩 커지고 U는 바깥 표면 π·D_o·L 기준입니다.
- 층 사이 접촉 저항, 오염(파울링), 복사는 포함하지 않습니다. 필요하면 막 열전달계수나 얇은 층 하나로 넣어 주세요. 전체 열저항 ΣR(K/W)은 계산 단계에 표시됩니다.

**적용 조건**

- 최대 네 겹의 직렬 층을 지나는 정상 1차원 전도
- 면적을 아는 평판 벽과 긴 원통(배관, 보온 튜브)

**한계**

- 층 사이 접촉 저항, 오염, 복사는 막 열전달계수에 넣지 않는 한 포함하지 않습니다
- 가장자리·끝단 손실, 벽 안의 발열, 온도에 따라 변하는 열전도율은 모델링하지 않습니다

**근거**

- 직렬 열저항으로 계산합니다: 양쪽 막 1/(h·A), 평판층마다 t/(k·A), 원통층마다 ln(r_out/r_in)/(2π·k·L)이며, Q = ΔT/ΣR이고 각 경계 온도는 Q·R을 차례로 더해 구합니다. Hicks의 증기 트레이싱 예제의 보온 배관(구멍 4 in, k = 0.033 Btu/(h·ft·°F)인 보온재 1.5 in, 바깥 막 4.0 Btu/(h·ft²·°F), 안쪽 342 °F, 공기 20 °F)을 재현합니다: 피트당 113.6 Btu/h(책 113), 바깥 표면 35.5 °F(책 35 °F)이며, 책은 중간값을 반올림해 계산했습니다. 평판과 복합벽은 책에 풀이 예제가 없어 손계산으로 확인했습니다.
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Designing heat-transfer surfaces for external steam tracing of pipelines' 절, 11.62-11.65쪽 (원통 전도 2πk(tp - ts)/ln(do/di)를 바깥 막 손실과 같게 놓음)
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Building or structure heat-loss determination' 절, 16.53-16.54쪽 (HL = U·A·Δt)
- 기준 테스트: `test_wall_conduction_insulated_pipe_book_example`, `test_wall_conduction_plane_and_composite_by_hand`, `test_wall_conduction_units_and_direction`, `test_wall_conduction_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.wall-conduction.v1",
  "inputs": {
    "geometry": "plane | cylinder",
    "layer1Thickness": "? mm",
    "layer1Conductivity": "? W/(m·K)",
    "layer2Thickness": "? mm  (optional)",
    "layer2Conductivity": "? W/(m·K)  (optional)",
    "layer3Thickness": "? mm  (optional)",
    "layer3Conductivity": "? W/(m·K)  (optional)",
    "layer4Thickness": "? mm  (optional)",
    "layer4Conductivity": "? W/(m·K)  (optional)",
    "insideTemperature": "? K",
    "outsideTemperature": "? K",
    "insideFilmCoefficient": "? W/(m²·K)  (optional)",
    "outsideFilmCoefficient": "? W/(m²·K)  (optional)",
    "area": "? m²  (optional)",
    "innerDiameter": "? mm  (optional)",
    "length": "? mm  (optional)"
  }
}
```

</details>

<a id="fluidwater-air-propertiesv1"></a>
### 물·공기 물성치: 온도별 밀도·점도·비열 (1 atm) (Water and air properties: density, viscosity and specific heat against temperature (1 atm))

`fluid.water-air-properties.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

대기압에서 액체 물(0~100 °C) 또는 건공기(-25~200 °C)의 밀도, 점성계수, 동점성계수와 정압비열을 출처 표에서 선형 보간해 구하며, 레이놀즈 수·압력 강하·가열 공식에 바로 연결할 수 있습니다.

```math
\rho(T),\ \mu(T),\ c_p(T)\ \text{interpolated},\quad \nu=\frac{\mu}{\rho}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `fluid` | 텍스트 | – | 필수 | `water`, `air` |
| `temperature` | 온도 | K | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `density` | 밀도 | kg/m³ |
| `dynamicViscosity` | 점성계수 | Pa·s |
| `kinematicViscosity` | 동점성계수 | m²/s |
| `specificHeat` | 비열 | J/(kg·K) |

**가정**

- 물은 NIST WebBook의 0.101325 MPa 순수 액체 물 값(IAPWS-95, 점도는 IAPWS 2008)을 1 K 간격으로 씁니다. 1 atm에서 물은 99.97 °C에서 끓으므로 100 °C 행은 0.102 MPa의 액체 값입니다. 0.01 °C 미만에서는 표의 첫 구간을 씁니다.
- 공기는 Engineering ToolBox 표의 1 atm(101.325 kPa) 건조 공기입니다. 밀도는 절대압에 비례하므로(이상기체) 다른 압력에서는 비례 환산하고, 점도는 압력에 따라 거의 변하지 않습니다. 습도는 반영하지 않습니다.
- 표의 행 사이 값은 선형 보간값이며, kinematicViscosity는 같은 온도의 dynamicViscosity를 density로 나눈 값입니다.
- specificHeat은 정압비열 cp입니다. 물은 같은 NIST 행(IAPWS-95), 건공기는 1 bar의 Engineering ToolBox 표(127 °C 아래는 약 20 K 간격, 그 위는 227 °C 행)에서 가져오며, 공기의 cp는 1 bar와 1 atm 사이에서 거의 변하지 않습니다. fluid.batch-heating.v1이나 fluid.sensible-heat-to-fluid.v1에 연결하십시오.
- density, dynamicViscosity, kinematicViscosity를 Reynolds 수와 압력손실 공식에 연결해 쓰십시오. 예: fluid.circular-pipe-reynolds-dynamic-viscosity.v1, fluid.darcy-weisbach-pressure-drop.v1.

**적용 조건**

- 약 1 atm의 액체 물, 0~100 °C
- 1 atm 건조 공기, -25~200 °C

**한계**

- 물은 1 K, 공기는 5~25 K 간격의 행 사이를 선형 보간하며, 출처 대비 오차는 1 %보다 훨씬 작습니다
- 공기 밀도는 절대압에 비례합니다(이상기체). 습도와 다른 압력 조건은 다루지 않습니다

**근거**

- 대기압에서의 밀도, 점성계수, 정압비열 표를 선형 보간하고, 동점성계수는 같은 온도에서 ν = μ/ρ로 구합니다. 물은 NIST WebBook(IAPWS-95와 IAPWS 2008 점도식), 건공기는 Engineering ToolBox 표에서 가져왔고 이상기체 법칙과 Sutherland 법칙으로 확인했습니다.
- `SRC-NIST-WEBBOOK-WATER-01`: https://webbook.nist.gov/cgi/fluid.cgi?Action=Load&ID=C7732185&Type=IsoBar&Digits=5&P=0.101325&THigh=99&TLow=1&TInc=1&RefState=DEF&TUnit=C&PUnit=MPa&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=Pa*s&STUnit=N%2Fm, 0.101325 MPa 등압 데이터, 1~99 °C, 1 K 간격. 0.01 °C 행(같은 등압선)과 100 °C 행(0.102 MPa 액체, 등온선)도 같은 방법으로 읽음
- `SRC-ETB-AIR-DENSITY-01`: https://www.engineeringtoolbox.com/air-density-specific-weight-d_600.html, 'Density and specific weight of air at 1 atmosphere pressure' 표, °C 행
- `SRC-ETB-AIR-VISCOSITY-01`: https://www.engineeringtoolbox.com/air-absolute-kinematic-viscosity-d_601.html, 1 bara 공기의 점성계수·동점성계수 표, °C 행
- `SRC-NIST-WEBBOOK-WATER-01`: https://webbook.nist.gov/cgi/fluid.cgi?Action=Load&ID=C7732185&Type=IsoBar&Digits=5&P=0.101325&THigh=99&TLow=1&TInc=1&RefState=DEF&TUnit=C&PUnit=MPa&DUnit=kg%2Fm3&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=Pa*s&STUnit=N%2Fm, 같은 행의 Cp 열, 0.01~100 °C
- `SRC-ETB-AIR-CP-01`: https://www.engineeringtoolbox.com/air-specific-heat-capacity-d_705.html, 'Specific heat of air at 1 bar' 표, 정압비열 Cp(kJ/kg K), 240~500 K 행
- 기준 테스트: `test_water_rows_and_interpolation`, `test_air_rows_match_ideal_gas_and_sutherland`, `test_properties_chain_into_reynolds`, `test_water_air_specific_heat_rows`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.water-air-properties.v1",
  "inputs": {
    "fluid": "water | air",
    "temperature": "? K"
  }
}
```

</details>

<a id="fluidwater-dynamic-viscosity-0p1mpav1"></a>
### 0.1 MPa 안정 액체 물의 동적 점도 (Dynamic viscosity of stable liquid water at 0.1 MPa)

`fluid.water-dynamic-viscosity-0p1mpa.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
\mu=10^{-6}\sum_{i=1}^4 a_i\left(\frac{T}{300\,\mathrm K}\right)^{b_i}\ \mathrm{Pa\,s}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `absoluteTemperature` | 온도 | K | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `dynamicViscosity` | 점성계수 | Pa·s |

**가정**

- 순수한 물, 절대압력 0.1 MPa의 안정 액체 영역에 대한 식입니다.
- 사용 범위는 273.16 K 이상 372.75 K 이하로 원문 액체 안정 영역 내로 제한합니다.
- 이 범위에서 원문은 약 1% 확장 불확도(k=2)를 제시합니다. 다른 압력·유체·상태에 적용하지 않습니다.

**적용 조건**

- 0.1 MPa의 순수한 물
- 절대온도 273.16–372.75 K

**한계**

- 다른 유체나 압력에는 적용 불가
- NIST는 안정 액체 영역에서 약 1%의 확장 불확도(k=2)를 보고함

**근거**

- 0.1 MPa에서 물의 점성계수에 대한 NIST 기준 상관식, 안정 액체 조건으로 한정.
- `SRC-NIST-WATER-VISCOSITY-01`: https://www.nist.gov/document/jpcrd38200921ppdf, 인쇄 pp. 26–29, 3.2–3.3절 식 (7), 표 5 및 8
- 기준 테스트: `nist-water-viscosity-table8`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.water-dynamic-viscosity-0p1mpa.v1",
  "inputs": {
    "absoluteTemperature": "? K"
  }
}
```

</details>

<a id="fluidwater-hammer-surgev1"></a>
### 수격 작용: 압력파 속도와 급폐쇄 서지압 (Δp = ρ·a·V) (Water hammer: pressure wave speed and Joukowsky surge pressure)

`fluid.water-hammer-surge.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

액체 배관 끝의 밸브가 빨리 닫힐 때의 압력 서지를 구합니다: 탄성 배관 속 압력파 속도 a = √((K/ρ)/(1 + K·D/(E·t))), 왕복 시간 2L/a와 주기 4L/a, 2L/a 안에 닫힐 때의 주코프스키 서지압 Δp = ρ·a·V, 주어진 폐쇄 시간이 급폐쇄인지 완폐쇄인지, 폐쇄 전 배관 압력에서의 최대 압력을 냅니다.

```math
a=\sqrt{\frac{K/\rho}{1+\frac{K D}{E t}}},\quad \Delta p=\rho\,a\,V,\quad T_c=\frac{2L}{a}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `liquidDensity` | 밀도 | kg/m³ | 필수 |  |
| `bulkModulus` | 응력 | Pa | 필수 |  |
| `innerDiameter` | 길이 | m | 필수 |  |
| `pipeElasticModulus` | 응력 | Pa | 선택 |  |
| `wallThickness` | 길이 | m | 선택 |  |
| `flowVelocity` | 속도 | m/s | 선택 |  |
| `volumetricFlow` | 체적 유량 | m³/s | 선택 |  |
| `pipeLength` | 길이 | m | 선택 |  |
| `closureTime` | 시간 | s | 선택 |  |
| `initialPressure` | 압력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `waveSpeed` | 속도 | m/s |
| `flowVelocity` | 속도 | m/s |
| `surgePressure` | 압력 | Pa (differential) |
| `reflectionTime` | 시간 | s |
| `wavePeriod` | 시간 | s |
| `closureType` | 텍스트 | – |
| `maximumPressure` | 압력 | Pa |

**가정**

- 액체로 찬 균일한 배관 하나에서 밸브가 유속 V를 0으로 멈춘다고 봅니다. 마찰, 수주 분리, 갇힌 공기는 포함하지 않습니다.
- bulkModulus K는 액체의 체적탄성계수입니다(물 약 2.2 GPa, 광유 1.4~1.8 GPa). pipeElasticModulus E와 wallThickness t를 주면 얇은 관벽의 늘어남을 반영합니다. 주지 않으면 강체 배관으로 보아 파속과 서지압이 가장 크게 나옵니다.
- flowVelocity를 주거나, volumetricFlow를 안지름과 함께 주세요. pipeLength L은 밸브에서 압력파가 반사되는 저수조나 첫 개방단까지의 거리입니다.
- closureTime을 주면, 2L/a 안에 닫히면 급폐쇄로 서지압 전체가 생깁니다. 더 천천히 닫히면 덜 생기며, 이때 주코프스키 값은 상한일 뿐입니다.
- initialPressure는 폐쇄 전 밸브 바로 앞의 압력으로 기준(게이지·절대 등)은 상관없습니다. maximumPressure는 같은 기준으로 여기에 서지압을 더한 값입니다.

**적용 조건**

- 끝에서 밸브가 닫히는, 액체로 찬 균일한 배관 하나
- 얇은 탄성 관벽, 또는 파속의 상한으로서의 강체 배관

**한계**

- 2L/a보다 천천히 닫히면 주코프스키 값은 상한이며 실제 상승은 더 작습니다
- 마찰, 수주 분리, 공기 포켓, 지름이 다른 관을 이은 복합 배관은 모델링하지 않습니다

**근거**

- 액체로 찬 탄성 배관의 압력파 속도 a = √((K/ρ)/(1 + K·D/(E·t)))(책의 a = 68.094/√(γ·(1/K + D/(E·t)))를 SI로 쓴 식), 왕복 시간 2L/a와 주기 4L/a, 2L/a보다 빨리 닫힐 때의 서지압 Δp = ρ·a·V(책의 γ·a·V/(144·g))입니다. 책의 오일 배관(52 lb/ft³, K = 250,000 psi, 스테인리스관 E = 29e6 psi, 안지름 1.402 in, 두께 0.049 in, 40 ft, 40 gpm, 폐쇄 0.015 s)을 재현합니다: a = 4227 ft/s(책 4228), 2L/a = 0.0189 s, Δp = 394 psi(책은 유속을 8.3 ft/s로 반올림해 393.5 psi). 알루미늄관(E = 10.7e6 psi, 3654 ft/s, 책 3655)과 물(K = 300,000 psi, 62.42 lb/ft³, 4145 ft/s, 책 4147) 변형 예의 파속도도 재현합니다.
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Pressure surge in a piping system from rapid valve closure' 절, 8.2-8.4쪽
- `SRC-HICKS-MEC-2006-01`: T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2판, McGraw-Hill, 2006, 'Piping pressure surge with different material and fluid' 절, 8.5-8.6쪽
- 기준 테스트: `test_water_hammer_oil_line_book_example`, `test_water_hammer_material_and_fluid_variants`, `test_water_hammer_slow_closure_and_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "fluid.water-hammer-surge.v1",
  "inputs": {
    "liquidDensity": "? kg/m³",
    "bulkModulus": "? MPa",
    "innerDiameter": "? mm",
    "pipeElasticModulus": "? MPa  (optional)",
    "wallThickness": "? mm  (optional)",
    "flowVelocity": "? m/s  (optional)",
    "volumetricFlow": "? L/min  (optional)",
    "pipeLength": "? mm  (optional)",
    "closureTime": "? s  (optional)",
    "initialPressure": "? Pa  (optional)"
  }
}
```

</details>
