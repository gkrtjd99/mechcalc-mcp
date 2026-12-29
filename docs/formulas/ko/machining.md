# 가공

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../machining.md)

- [절삭속도·주축 회전수·이송속도·가공시간](#machiningcutting-speedv1)
- [드릴 절삭력·토크·이송분력·동력 (킨츨레)](#machiningdrilling-cutting-forcev1)
- [경제적 절삭속도·최대 생산 절삭속도 (테일러)](#machiningeconomic-cutting-speedv1)
- [밀링 절삭력·절삭동력·토크 (평균 칩 두께, 킨츨레)](#machiningmilling-cutting-forcev1)
- [테일러 공구 수명 (V·Tⁿ = C)](#machiningtaylor-tool-lifev1)
- [선삭 절삭력·절삭동력·토크 (킨츨레 비절삭저항)](#machiningturning-cutting-forcev1)
- [선삭 이론 표면거칠기와 목표 거칠기의 이송 (노즈 반경)](#machiningturning-surface-roughnessv1)
- [단위동력법 절삭동력·모터동력·최대 절삭조건](#machiningunit-power-methodv1)

<a id="machiningcutting-speedv1"></a>
### 절삭속도·주축 회전수·이송속도·가공시간 (Cutting speed, spindle speed, feed rate and machining time)

`machining.cutting-speed.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

공작물 또는 공구 지름에서 절삭속도로부터 주축 회전수(또는 그 반대) N = 1000·V/(π·D)를 구하고, 회전당 이송 또는 날당 이송 × 날 수로부터 이송속도 FR = f·N, 절삭 길이에 대한 절삭시간 tc = L/FR, 공구 날 하나로 가공할 수 있는 부품 수 T/tc(정수)를 구합니다. 선삭, 밀링, 드릴링, 리밍에 씁니다.

```math
N=\frac{1000\,V}{\pi D},\quad F_R=f\,N=f_z\,z\,N,\quad t_c=\frac{L}{F_R},\quad N_{ch}=\frac{T}{t_c}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `diameter` | 길이 | m | 필수 |  |
| `cuttingSpeed` | 속도 | m/s | 선택 |  |
| `spindleSpeed` | 각속도 | rad/s | 선택 |  |
| `feedPerRevolution` | 길이 | m | 선택 |  |
| `feedPerTooth` | 길이 | m | 선택 |  |
| `numberOfTeeth` | 개수 | – | 선택 |  |
| `cutLength` | 길이 | m | 선택 |  |
| `toolLife` | 시간 | s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `spindleSpeed` | 각속도 | rad/s |
| `cuttingSpeed` | 속도 | m/s |
| `feedPerRevolution` | 길이 | m |
| `feedRate` | 속도 | m/s |
| `cuttingTime` | 시간 | s |
| `partsPerToolLife` | 개수 | – |

**가정**

- diameter는 선삭·보링에서는 공작물 지름, 밀링·드릴링·리밍에서는 공구 지름입니다. cuttingSpeed 또는 spindleSpeed를 주면 다른 하나를 계산합니다.
- 이송은 feedPerRevolution(선삭, 드릴링) 또는 밀링 커터의 경우 feedPerTooth와 numberOfTeeth(f = fz·z)로 줍니다. 이송속도와 절삭시간에 필요합니다.
- cutLength는 접근·이탈 거리를 포함한 이송 경로 길이입니다. 절삭시간에는 급속 이송, 대기, 공구 교환 시간이 들어가지 않습니다. 주축 회전수를 일정하게 둔 단면 가공은 평균 지름을 씁니다.
- toolLife(공구 자료 또는 테일러 식에서)를 주면 공구 교환 전까지 가공할 수 있는 부품 수를 내림한 정수로 줍니다.

**적용 조건**

- 주축 회전수가 일정한 선삭, 보링, 드릴링, 리밍, 밀링
- 이송 운동의 절삭시간만이며, 접근·이탈 거리는 절삭 길이에 포함합니다

**한계**

- 급속 이송, 대기, 공구 교환 시간은 포함하지 않습니다
- 주축 회전수를 일정하게 둔 단면 가공은 절삭 중 절삭속도가 바뀌므로 평균 지름을 씁니다
- 권장 절삭속도와 이송은 공구·재료 표에서 가져오는 입력값입니다

**근거**

- 절삭속도와 지름으로부터 주축 회전수 N = 1000·V/(π·D)와 그 반대 V = π·D·N/1000, 이송속도 FR = f·N(밀링 커터는 f = fz·z), 절삭시간 tc = Dist/FR, 공구 교환 전 부품 수 Nch = T/tc입니다. 핸드북의 4 in(101.6 mm) 봉재 575 ft/min(175.3 m/min)에서 549 rpm, 3/4 in 드릴 400 rpm에서 78.5 ft/min, 지름 100 mm에서 f 0.3 mm, V 300 m/min으로 105 mm를 깎는 절삭시간 0.366 min(22 s), 공구 수명 90 min에 부품당 3 min일 때 30개를 재현합니다. 예제의 오식 두 곳은 바로잡았습니다: 드릴 예제는 24.9 m/min으로 인쇄했지만 π·19.05·400/1000 = 23.9 m/min(78.5 ft/min)이고, 절삭시간 예제는 rpm 700과 FR 210 mm/min을 적었지만 D 100 mm에서 V 300 m/min이면 955 rpm, 286 mm/min이 되며, 0.366 min은 후자로부터 나옵니다.
- `SRC-MACHINERYS-HANDBOOK-32-01`: Machinery's Handbook, 32nd edition (Oberg et al., Industrial Press, 2024), 'Cutting Speed Formulas', 인쇄 쪽 1072 (PDF 1086쪽), 두 예제
- `SRC-MACHINERYS-HANDBOOK-32-01`: Machinery's Handbook, 32nd edition (Oberg et al., Industrial Press, 2024), 'Machining Econometrics', 'Calculation of Cutting Time and Feed Rate'와 'Scheduling of Tool Changes', 인쇄 쪽 1205-1206 (PDF 1219-1220쪽), 예제 3과 4
- `SRC-ABELLAN-MPP-2024-01`: Manufacturing Process Planning: A Practical Approach for Mechanical Engineering (Abellán-Nebot, Vila Pastor et al., Wiley, 2024), 14.6.4절, 가공시간 Tm = L/(fn·N) (PDF 446쪽)
- 기준 테스트: `test_cutting_speed_handbook_examples`, `test_cutting_speed_milling_feed_and_time`, `test_cutting_speed_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "machining.cutting-speed.v1",
  "inputs": {
    "diameter": "? mm",
    "cuttingSpeed": "? m/s  (optional)",
    "spindleSpeed": "? rpm  (optional)",
    "feedPerRevolution": "? mm  (optional)",
    "feedPerTooth": "? mm  (optional)",
    "numberOfTeeth": "?  (optional)",
    "cutLength": "? mm  (optional)",
    "toolLife": "? s  (optional)"
  }
}
```

</details>

<a id="machiningdrilling-cutting-forcev1"></a>
### 드릴 절삭력·토크·이송분력·동력 (킨츨레) (Drilling cutting force, torque, feed force and power (Kienzle))

`machining.drilling-cutting-force.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

솔리드 재료에 날 두 개로 구멍을 뚫는 드릴링입니다. 칩 두께 (fn/2)·sin κ, 비절삭저항 kc = kc1·(1/h)^mc·(1 − γ0/100), 주분력 kc·(Dc/2)·fn, 주축 토크 kc·Dc²·fn/8, 이송분력 ≈ 0.5·kc·(Dc/2)·fn·sin κ를 구하고, 절삭속도나 주축 회전수가 있으면 금속 제거율 Vc·Dc·fn/4와 절삭동력 kc·Q도 구합니다.

```math
h=\frac{f_n}{2}\sin\kappa,\quad M_c=\frac{k_c D_c^2 f_n}{8},\quad F_f\approx0.5\,k_c\frac{D_c}{2}f_n\sin\kappa,\quad P_c=k_c\frac{V_c D_c f_n}{4}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `specificCuttingForce` | 응력 | Pa | 필수 |  |
| `kienzleExponent` | 비율 | – | 필수 |  |
| `rakeAngle` | 각도 | rad | 선택 |  |
| `enteringAngle` | 각도 | rad | 선택 |  |
| `drillDiameter` | 길이 | m | 필수 |  |
| `feedPerRevolution` | 길이 | m | 필수 |  |
| `pointAngle` | 각도 | rad | 선택 |  |
| `cuttingSpeed` | 속도 | m/s | 선택 |  |
| `spindleSpeed` | 각속도 | rad/s | 선택 |  |
| `machineEfficiency` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `enteringAngleUsed` | 각도 | rad |
| `chipThickness` | 길이 | m |
| `specificCuttingForce` | 응력 | Pa |
| `cuttingForce` | 힘 | N |
| `feedForce` | 힘 | N |
| `spindleTorque` | 토크 | N·m |
| `spindleSpeed` | 각속도 | rad/s |
| `feedRate` | 속도 | m/s |
| `materialRemovalRate` | 체적 유량 | m³/s |
| `cuttingPower` | 동력 | W |
| `motorPower` | 동력 | W |

**가정**

- specificCuttingForce는 두께 1 mm 칩의 비절삭저항 kc1, kienzleExponent는 mc로, 둘 다 피삭재 값이며 공구 회사 표에서 가져옵니다(예: 일반 탄소강 kc1 1500 N/mm², mc 0.25). kc = kc1·(1 mm/h)^mc·(1 − γ0/100)이며 γ0는 경사각(도)입니다. rakeAngle이 없으면 보정 계수는 1(표의 기준인 경사각 0°)입니다.
- 킨츨레 식은 칩 두께 약 0.05~1 mm에서 맞습니다. 공구 마모로 절삭력과 동력이 10~30 % 늘 수 있습니다. machineEfficiency(보통 0.5~0.8)를 주었을 때만 모터 동력 Pc/η를 줍니다.
- pointAngle(κ는 그 절반, 118° 트위스트 드릴이면 59°) 또는 enteringAngle(인서트 드릴은 약 90°)을 줍니다.
- 트위스트 드릴의 치즐 에지가 더하는 추력은 feedForce에 들어 있지 않습니다. 파일럿 구멍이 있거나 인서트 드릴이면 이 추력은 없습니다.

**적용 조건**

- 유효 절삭날이 두 개인 트위스트 드릴과 인서트 드릴로 솔리드에서 뚫는 드릴링

**한계**

- 트위스트 드릴의 치즐 에지 추력은 이송분력에 포함하지 않습니다
- kc1과 mc는 입력값입니다. 출처에서 드릴링 칩 두께 관계식을 끝까지 읽을 수 없었습니다

**근거**

- 금속 제거율 Q = Vc·Dc·fn/4, 토크 Mc = Pc·30·10³/(π·N), 이송분력 Ff ≈ 0.5·kc·(Dc/2)·fn·sin κ는 출처의 드릴링 행을 따르고, kc = kc1·(1/h)^mc·(1 − γ0/100)입니다. 칩 두께 h = (fn/2)·sin κ(날 두 개)는 페이지에서 잘린 표 칸에서 읽었고, 드릴링 행의 절삭동력 칸은 밀링 식을 그대로 반복하고 있어, 동력은 같은 표의 드릴링 Q, 토크와 맞는 Pc = kc·Q(Mc = kc·Dc²·fn/8)로 잡았습니다. 손계산으로만 확인했습니다.
- `SRC-ABELLAN-MPP-2024-01`: Manufacturing Process Planning: A Practical Approach for Mechanical Engineering (Abellán-Nebot, Vila Pastor et al., Wiley, 2024), 10.2.3절, 표 10.4와 표 10.5, 드릴링 행 (PDF 326-327쪽)
- 기준 테스트: `test_drilling_force_hand_computed`, `test_drilling_force_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "machining.drilling-cutting-force.v1",
  "inputs": {
    "specificCuttingForce": "? MPa",
    "kienzleExponent": "?",
    "rakeAngle": "? rad  (optional)",
    "enteringAngle": "? rad  (optional)",
    "drillDiameter": "? mm",
    "feedPerRevolution": "? mm",
    "pointAngle": "? rad  (optional)",
    "cuttingSpeed": "? m/s  (optional)",
    "spindleSpeed": "? rpm  (optional)",
    "machineEfficiency": "?  (optional)"
  }
}
```

</details>

<a id="machiningeconomic-cutting-speedv1"></a>
### 경제적 절삭속도·최대 생산 절삭속도 (테일러) (Economic and maximum-production cutting speed (Taylor))

`machining.economic-cutting-speed.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

가장 많이 생산하는 절삭속도는 공구 수명 Tp = TRPL·(1/n − 1)(TRPL은 날 교환 시간)에서, 가장 싸게 가공하는 절삭속도는 경제적 공구 수명 TE = TV·(1/n − 1)(등가 공구비 시간 TV = TRPL + 60·CE/HR)에서 구하며, 각 속도는 테일러 상수로 C/Tⁿ입니다.

```math
T_V=T_{RPL}+\frac{60\,C_E}{H_R},\quad T_E=T_V\left(\frac{1}{n}-1\right),\quad V_E=\frac{C}{T_E^{\,n}},\quad V_p=\frac{C}{\left[T_{RPL}(1/n-1)\right]^{n}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `taylorExponent` | 비율 | – | 선택 |  |
| `taylorConstant` | 속도 | m/s | 선택 |  |
| `referenceSpeed` | 속도 | m/s | 선택 |  |
| `referenceToolLife` | 시간 | s | 선택 |  |
| `testSpeed1` | 속도 | m/s | 선택 |  |
| `testToolLife1` | 시간 | s | 선택 |  |
| `testSpeed2` | 속도 | m/s | 선택 |  |
| `testToolLife2` | 시간 | s | 선택 |  |
| `toolChangeTime` | 시간 | s | 선택 |  |
| `equivalentToolingTime` | 시간 | s | 선택 |  |
| `toolCostPerEdge` | 비율 | – | 선택 |  |
| `insertPrice` | 비율 | – | 선택 |  |
| `edgesPerInsert` | 개수 | – | 선택 |  |
| `machineRatePerHour` | 비율 | – | 선택 |  |
| `machineRatePerMinute` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `taylorExponent` | 비율 | – |
| `taylorConstant` | 속도 | m/s |
| `maximumProductionToolLife` | 시간 | s |
| `maximumProductionCuttingSpeed` | 속도 | m/s |
| `toolCostPerEdgeUsed` | 비율 | – |
| `equivalentToolingTime` | 시간 | s |
| `economicToolLife` | 시간 | s |
| `economicCuttingSpeed` | 속도 | m/s |

**가정**

- 테일러 식 V·Tⁿ = C에서 T는 분 단위이므로 C는 공구 수명 1 min에 해당하는 절삭속도입니다. taylorExponent n과 taylorConstant C, 또는 n과 기준점(referenceSpeed, referenceToolLife, 예: 15 min 기준 카탈로그 속도), 또는 시험점 두 개(testSpeed1, testToolLife1, testSpeed2, testToolLife2)를 주며, 시험점에서는 n = ln(V1/V2)/ln(T2/T1), C = V1·T1ⁿ입니다. 일반적인 n: HSS 0.1~0.17, 무코팅 초경 0.2~0.25, 코팅 초경 0.3, 세라믹 코팅 초경 0.4.
- toolChangeTime은 마모된 날을 바꾸거나 돌려 끼우는 시간(TRPL)입니다. 비용은 한 통화의 숫자로 줍니다: toolCostPerEdge CE(홀더 몫 포함), 또는 insertPrice와 edgesPerInsert(CE = 가격/날 수), 그리고 machineRatePerHour HR(기계와 작업자) 또는 machineRatePerMinute. 비용이 없으면 최대 생산 속도만 줍니다. 비용 대신 equivalentToolingTime TV를 바로 줄 수도 있습니다.
- 대기, 로딩, 셋업 시간과 배치 비용은 포함하지 않습니다.

**적용 조건**

- 테일러 상수를 알 때 한 공정의 절삭속도를 최소 비용 또는 최대 생산으로 고르기

**한계**

- 대기, 셋업, 로딩 시간과 배치 비용은 포함하지 않습니다
- 날당 비용에는 홀더 몫과 인서트 파손 여유를 넣어야 합니다

**근거**

- 등가 공구비 시간 TV = TRPL + 60·CE/HR, 경제적(최소 비용) 공구 수명 TE = TV·(1/n − 1)과 속도 VE = C/TE^n, 최대 생산 공구 수명 Tp = TRPL·(1/n − 1)과 속도 Vp = C/Tp^n입니다. 첫 번째 출처의 형태이며, 두 번째 출처의 Vcc = Vr·[(n/(1 − n))·Co·Tr/(Co·tc + Ct)]^n, Vcp = Vr·[(n/(1 − n))·Tr/tc]^n과 같습니다. 핸드북 예제 8(TV 4 min: TE 12 min, VE 278 m/min)과 예제 11(n 0.35, C 280, CE $6.00, TRPL 2.24 min, $50/h: TV 9.44 min, TE 17.5 min, VE 103 m/min), 두 번째 출처의 최소 비용 속도 159 m/min($12 인서트, 날 2개, 교환 1 min, $1.4/min, n 0.25, 150 m/min에서 20 min)을 재현합니다. 그 출처는 같은 예제의 최대 생산 속도를 303 m/min으로 인쇄했지만, 자체 식으로는 150·(0.25/0.75·20/1)^0.25 = 241 m/min이 되어 이 값을 씁니다. 핸드북 예제 6은 날당 비용을 $6.80으로 인쇄했지만 표의 자료로 식을 계산하면 $11.67이어서 이 예제는 쓰지 않았습니다.
- `SRC-MACHINERYS-HANDBOOK-32-01`: Machinery's Handbook, 32nd edition (Oberg et al., Industrial Press, 2024), 'Machining Econometrics', 'Calculation of Cost of Cutting and Grinding Operations', 등가 공구비 시간 TV, 인쇄 쪽 1206 (PDF 1220쪽)
- `SRC-MACHINERYS-HANDBOOK-32-01`: Machinery's Handbook, 32nd edition (Oberg et al., Industrial Press, 2024), 'Machining Econometrics', 경제적 공구 수명 TE와 예제 8, 11, 인쇄 쪽 1208-1211 (PDF 1222-1225쪽)
- `SRC-ABELLAN-MPP-2024-01`: Manufacturing Process Planning: A Practical Approach for Mechanical Engineering (Abellán-Nebot, Vila Pastor et al., Wiley, 2024), 10.2.1절, 최소 생산 비용과 최대 생산율 절삭속도, 선삭 예제 (PDF 315쪽)
- 기준 테스트: `test_economic_speed_handbook_examples`, `test_economic_speed_mpp_example`, `test_economic_speed_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "machining.economic-cutting-speed.v1",
  "inputs": {
    "taylorExponent": "?  (optional)",
    "taylorConstant": "? m/s  (optional)",
    "referenceSpeed": "? m/s  (optional)",
    "referenceToolLife": "? s  (optional)",
    "testSpeed1": "? m/s  (optional)",
    "testToolLife1": "? s  (optional)",
    "testSpeed2": "? m/s  (optional)",
    "testToolLife2": "? s  (optional)",
    "toolChangeTime": "? s  (optional)",
    "equivalentToolingTime": "? s  (optional)",
    "toolCostPerEdge": "?  (optional)",
    "insertPrice": "?  (optional)",
    "edgesPerInsert": "?  (optional)",
    "machineRatePerHour": "?  (optional)",
    "machineRatePerMinute": "?  (optional)"
  }
}
```

</details>

<a id="machiningmilling-cutting-forcev1"></a>
### 밀링 절삭력·절삭동력·토크 (평균 칩 두께, 킨츨레) (Milling cutting force, power and torque (mean chip thickness, Kienzle))

`machining.milling-cutting-force.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

정면 또는 측면 밀링에서 절삭 접촉각, 평균 칩 두께 hm = sin κ·(360/π)·fz·ae/(φ·D), 비절삭저항 kc = kc1·(1/hm)^mc·(1 − γ0/100), 절삭 중인 날 수 zc = z·φ/360과 그 주분력 Fc = zc·kc·(ap/sin κ)·hm을 구합니다. 절삭속도나 주축 회전수가 있으면 테이블 이송 Vf = z·fz·N, 금속 제거율 ap·ae·Vf, 절삭동력 ap·ae·Vf·kc, 주축 토크를, 기계 효율이 있으면 모터 동력도 구합니다.

```math
h_m=\sin\kappa\frac{360}{\pi}\frac{f_z a_e}{\varphi D},\quad F_c=z_c k_c\frac{a_p}{\sin\kappa}h_m,\quad P_c=a_p a_e V_f k_c
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `specificCuttingForce` | 응력 | Pa | 필수 |  |
| `kienzleExponent` | 비율 | – | 필수 |  |
| `rakeAngle` | 각도 | rad | 선택 |  |
| `enteringAngle` | 각도 | rad | 선택 |  |
| `cutterDiameter` | 길이 | m | 필수 |  |
| `numberOfTeeth` | 개수 | – | 필수 |  |
| `feedPerTooth` | 길이 | m | 필수 |  |
| `axialDepthOfCut` | 길이 | m | 필수 |  |
| `radialWidthOfCut` | 길이 | m | 필수 |  |
| `cutterPosition` | 텍스트 | – | 선택 | `centred`, `side` |
| `cuttingSpeed` | 속도 | m/s | 선택 |  |
| `spindleSpeed` | 각속도 | rad/s | 선택 |  |
| `machineEfficiency` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `engagementAngle` | 각도 | rad |
| `meanChipThickness` | 길이 | m |
| `specificCuttingForce` | 응력 | Pa |
| `teethInCut` | 비율 | – |
| `cuttingForce` | 힘 | N |
| `spindleSpeed` | 각속도 | rad/s |
| `cuttingSpeed` | 속도 | m/s |
| `tableFeedRate` | 속도 | m/s |
| `materialRemovalRate` | 체적 유량 | m³/s |
| `cuttingPower` | 동력 | W |
| `spindleTorque` | 토크 | N·m |
| `motorPower` | 동력 | W |

**가정**

- specificCuttingForce는 두께 1 mm 칩의 비절삭저항 kc1, kienzleExponent는 mc로, 둘 다 피삭재 값이며 공구 회사 표에서 가져옵니다(예: 일반 탄소강 kc1 1500 N/mm², mc 0.25). kc = kc1·(1 mm/h)^mc·(1 − γ0/100)이며 γ0는 경사각(도)입니다. rakeAngle이 없으면 보정 계수는 1(표의 기준인 경사각 0°)입니다.
- 킨츨레 식은 칩 두께 약 0.05~1 mm에서 맞습니다. 공구 마모로 절삭력과 동력이 10~30 % 늘 수 있습니다. machineEfficiency(보통 0.5~0.8)를 주었을 때만 모터 동력 Pc/η를 줍니다.
- cutterPosition 'centred'(기본)는 공작물 가운데에 놓인 정면 커터로 φ = 2·asin(ae/D)이고, 'side'는 커터 한쪽 끝이 공작물 가장자리에 있는 경우(숄더·측면 밀링)로 φ = acos(1 − 2·ae/D)입니다. ae는 반경 방향 절삭 폭이며 D 이하입니다.
- 인서트의 enteringAngle κ입니다. 없으면 90°(직각 숄더 커터)를 씁니다. axialDepthOfCut은 주축 방향 절삭 깊이 ap입니다.
- cuttingForce는 절삭 중인 zc개 날의 평균 주분력이며 동력과 맞습니다: Fc·Vc = ap·ae·Vf·kc.

**적용 조건**

- 진입각이 하나인 인서트로 하는 정면, 숄더, 측면 밀링
- 평균 칩 두께 약 0.05~1 mm

**한계**

- kc1과 mc는 입력값입니다. 공구 마모와 런아웃은 포함하지 않습니다
- Fc는 절삭 중인 날들의 평균 주분력이며 날 하나의 최대값이 아닙니다. 이송분력과 반경 방향 분력은 주지 않습니다

**근거**

- 공작물 가운데에 놓인 커터의 접촉각 φ = 2·asin(ae/D), 평균 칩 두께 hm = sin κ·(360/π)·fz·ae/(φ·D), kc = kc1·(1/hm)^mc·(1 − γ0/100), 절삭 중인 날 수 zc = z·φ/360, 절삭력 Fc = zc·kc·(ap/sin κ)·hm, 테이블 이송 Vf = z·fz·1000·Vc/(π·D), 금속 제거율 Q = ap·ae·Vf/1000, 동력 Pc = ap·ae·Vf·kc/(60·10⁶) kW, 토크 Mc = Pc·30·10³/(π·N)입니다. 출처의 정면 밀링 예제(D 200 mm, 인서트 12개, ap 4 mm, κ 60°, γ −1°, Vc 150 m/min, fz 0.25 mm, ae 140 mm, kc1 1500 N/mm², mc 0.25)를 재현합니다: φ 88.85°, hm 0.195 mm, kc 2280 N/mm², zc 2.96, Fc 6094 N, Vf 716.2 mm/min, Pc 15.24 kW(반올림 전 15.23). 커터 한쪽 끝이 공작물 가장자리에 있는 측면 밀링은 접촉각이 acos(1 − 2·ae/D)이며, 평균 칩 두께는 같은 식을 따릅니다. 두 경우 모두 이 식은 접촉 호에서 fz·sin κ·sin θ의 평균입니다.
- `SRC-ABELLAN-MPP-2024-01`: Manufacturing Process Planning: A Practical Approach for Mechanical Engineering (Abellán-Nebot, Vila Pastor et al., Wiley, 2024), 10.2.3절, 표 10.4와 10.5의 밀링 행, 그림 10.9의 정면 밀링 예제 (PDF 325-329쪽)
- 기준 테스트: `test_milling_force_book_example`, `test_milling_force_side_milling_and_speed_units`, `test_milling_force_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "machining.milling-cutting-force.v1",
  "inputs": {
    "specificCuttingForce": "? MPa",
    "kienzleExponent": "?",
    "rakeAngle": "? rad  (optional)",
    "enteringAngle": "? rad  (optional)",
    "cutterDiameter": "? mm",
    "numberOfTeeth": "?",
    "feedPerTooth": "? mm",
    "axialDepthOfCut": "? mm",
    "radialWidthOfCut": "? mm",
    "cutterPosition": "centred | side  (optional)",
    "cuttingSpeed": "? m/s  (optional)",
    "spindleSpeed": "? rpm  (optional)",
    "machineEfficiency": "?  (optional)"
  }
}
```

</details>

<a id="machiningtaylor-tool-lifev1"></a>
### 테일러 공구 수명 (V·Tⁿ = C) (Taylor tool life (V·Tⁿ = C))

`machining.taylor-tool-life.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

테일러 공구 수명 관계 V·Tⁿ = C입니다. 지수 n과 상수 C를 공구 수명 시험 두 번, 기준 속도와 수명, 또는 주어진 값으로 정하고, 절삭속도에서의 공구 수명 T = (C/V)^(1/n)과 원하는 수명의 절삭속도 V = C/Tⁿ을 구합니다.

```math
V T^{n}=C,\quad n=\frac{\ln(V_1/V_2)}{\ln(T_2/T_1)},\quad T=\left(\frac{C}{V}\right)^{1/n}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `taylorExponent` | 비율 | – | 선택 |  |
| `taylorConstant` | 속도 | m/s | 선택 |  |
| `referenceSpeed` | 속도 | m/s | 선택 |  |
| `referenceToolLife` | 시간 | s | 선택 |  |
| `testSpeed1` | 속도 | m/s | 선택 |  |
| `testToolLife1` | 시간 | s | 선택 |  |
| `testSpeed2` | 속도 | m/s | 선택 |  |
| `testToolLife2` | 시간 | s | 선택 |  |
| `cuttingSpeed` | 속도 | m/s | 선택 |  |
| `targetToolLife` | 시간 | s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `taylorExponent` | 비율 | – |
| `taylorConstant` | 속도 | m/s |
| `toolLife` | 시간 | s |
| `cuttingSpeedForToolLife` | 속도 | m/s |

**가정**

- 테일러 식 V·Tⁿ = C에서 T는 분 단위이므로 C는 공구 수명 1 min에 해당하는 절삭속도입니다. taylorExponent n과 taylorConstant C, 또는 n과 기준점(referenceSpeed, referenceToolLife, 예: 15 min 기준 카탈로그 속도), 또는 시험점 두 개(testSpeed1, testToolLife1, testSpeed2, testToolLife2)를 주며, 시험점에서는 n = ln(V1/V2)/ln(T2/T1), C = V1·T1ⁿ입니다. 일반적인 n: HSS 0.1~0.17, 무코팅 초경 0.2~0.25, 코팅 초경 0.3, 세라믹 코팅 초경 0.4.
- n과 C는 한 공구 재종, 피삭재, 이송, 절삭 깊이에 대해, 시험한 속도 범위 안에서 성립합니다.

**적용 조건**

- 주어진 공구, 피삭재, 이송에서 시험한 절삭속도 범위 안의 공구 수명

**한계**

- n과 C는 한 공구, 피삭재, 이송, 절삭 깊이에 대한 값이며, 시험한 속도 범위를 크게 벗어나 외삽하면 믿기 어렵습니다

**근거**

- 테일러 공구 수명 V·Tⁿ = C이며, 시험 두 번에서 n = ln(V1/V2)/ln(T2/T1), C = V1·T1ⁿ을 구하고, 속도에서의 수명 T = (C/V)^(1/n) 또는 수명에 대한 속도 V = C/Tⁿ을 구합니다(T는 분, C는 수명 1 min에 대한 m/min). 핸드북의 110 m/min 15 min, 65 m/min 60 min에서 n 0.38, C 308 m/min과, 200 m/min 45 min, 263 m/min 15 min에서 n 0.25를 재현합니다.
- `SRC-MACHINERYS-HANDBOOK-32-01`: Machinery's Handbook, 32nd edition (Oberg et al., Industrial Press, 2024), 'Machining Econometrics', 'Tool Life Relationships', 테일러 식과 예제, 인쇄 쪽 1187 (PDF 1201쪽)
- `SRC-MACHINERYS-HANDBOOK-32-01`: Machinery's Handbook, 32nd edition (Oberg et al., Industrial Press, 2024), 'Machining Econometrics', 예제 8, 인쇄 쪽 1208 (PDF 1222쪽)
- `SRC-ABELLAN-MPP-2024-01`: Manufacturing Process Planning: A Practical Approach for Mechanical Engineering (Abellán-Nebot, Vila Pastor et al., Wiley, 2024), 10.2.1절, 테일러 식과 n의 일반적인 값 (PDF 314쪽)
- 기준 테스트: `test_taylor_fit_handbook_examples`, `test_taylor_life_and_speed_from_constants`, `test_taylor_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "machining.taylor-tool-life.v1",
  "inputs": {
    "taylorExponent": "?  (optional)",
    "taylorConstant": "? m/s  (optional)",
    "referenceSpeed": "? m/s  (optional)",
    "referenceToolLife": "? s  (optional)",
    "testSpeed1": "? m/s  (optional)",
    "testToolLife1": "? s  (optional)",
    "testSpeed2": "? m/s  (optional)",
    "testToolLife2": "? s  (optional)",
    "cuttingSpeed": "? m/s  (optional)",
    "targetToolLife": "? s  (optional)"
  }
}
```

</details>

<a id="machiningturning-cutting-forcev1"></a>
### 선삭 절삭력·절삭동력·토크 (킨츨레 비절삭저항) (Turning cutting force, power and torque (Kienzle specific cutting force))

`machining.turning-cutting-force.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

선삭 또는 보링 절삭의 주분력을 킨츨레 비절삭저항 kc = kc1·(1/h)^mc·(1 − γ0/100)(칩 두께 h = fn·sin κ)로 Fc = kc·ap·fn으로 구합니다. 절삭속도가 있으면 금속 제거율 Q = Vc·ap·fn과 절삭동력 Pc = Fc·Vc를, 공작물 지름이 있으면 주축 토크 Fc·D/2와 주축 회전수를, 기계 효율이 있으면 모터 동력을 구합니다.

```math
k_c=k_{c1}\left(\frac{1}{h}\right)^{m_c}\left(1-\frac{\gamma_0}{100}\right),\ h=f_n\sin\kappa,\quad F_c=k_c a_p f_n,\quad P_c=F_c V_c
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `specificCuttingForce` | 응력 | Pa | 필수 |  |
| `kienzleExponent` | 비율 | – | 필수 |  |
| `rakeAngle` | 각도 | rad | 선택 |  |
| `enteringAngle` | 각도 | rad | 선택 |  |
| `depthOfCut` | 길이 | m | 필수 |  |
| `feedPerRevolution` | 길이 | m | 필수 |  |
| `cuttingSpeed` | 속도 | m/s | 선택 |  |
| `spindleSpeed` | 각속도 | rad/s | 선택 |  |
| `workpieceDiameter` | 길이 | m | 선택 |  |
| `machineEfficiency` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `chipThickness` | 길이 | m |
| `specificCuttingForce` | 응력 | Pa |
| `cuttingForce` | 힘 | N |
| `spindleTorque` | 토크 | N·m |
| `spindleSpeed` | 각속도 | rad/s |
| `materialRemovalRate` | 체적 유량 | m³/s |
| `cuttingPower` | 동력 | W |
| `motorPower` | 동력 | W |

**가정**

- specificCuttingForce는 두께 1 mm 칩의 비절삭저항 kc1, kienzleExponent는 mc로, 둘 다 피삭재 값이며 공구 회사 표에서 가져옵니다(예: 일반 탄소강 kc1 1500 N/mm², mc 0.25). kc = kc1·(1 mm/h)^mc·(1 − γ0/100)이며 γ0는 경사각(도)입니다. rakeAngle이 없으면 보정 계수는 1(표의 기준인 경사각 0°)입니다.
- 킨츨레 식은 칩 두께 약 0.05~1 mm에서 맞습니다. 공구 마모로 절삭력과 동력이 10~30 % 늘 수 있습니다. machineEfficiency(보통 0.5~0.8)를 주었을 때만 모터 동력 Pc/η를 줍니다.
- enteringAngle κ는 이송 방향에서 잰 공구의 진입각(어프로치각)입니다. 없으면 90°(h = fn)를 씁니다. 칩 단면적 ap·fn은 κ와 상관없습니다.
- workpieceDiameter는 절삭 위치의 지름입니다. 토크는 Fc·D/2이며, cuttingSpeed를 주축 회전수로(또는 spindleSpeed를 절삭속도로) 바꾸는 데 씁니다.

**적용 조건**

- 바이트 한 개로 하는 외경 선삭과 보링
- 표의 kc1, mc로 킨츨레 식이 맞는 칩 두께 약 0.05~1 mm

**한계**

- kc1과 mc는 재료표나 공구 회사 자료에서 가져오는 입력값입니다. 공구 마모로 절삭력과 동력이 10~30 % 늘 수 있습니다
- 이송분력, 배분력, 공구 처짐, 척 클램핑 토크는 확인하지 않습니다

**근거**

- 경사각으로 보정한 킨츨레 비절삭저항 kc = kc1·(1/h)^mc·(1 − γ0/100)(h는 mm), 절삭력 Fc = kc·ap·fn, 금속 제거율 Q = Vc·ap·fn, 절삭동력 Pc = Vc·ap·fn·kc/(60·10³) kW, 토크 Mc = Fc·d로, 출처의 선삭 표를 따릅니다. 칩 두께는 h = fn·sin κ로 잡았으며, 표에는 진입각 90°의 경우인 h = fn이 적혀 있습니다. 출처에 선삭 풀이 예제가 없어 시험값은 이 식들로 손계산했습니다.
- `SRC-ABELLAN-MPP-2024-01`: Manufacturing Process Planning: A Practical Approach for Mechanical Engineering (Abellán-Nebot, Vila Pastor et al., Wiley, 2024), 10.2.3절, 표 10.4 'Cutting forces in machining'과 표 10.5 'Cutting power requirement in machining', 선삭 행 (PDF 325-326쪽)
- 기준 테스트: `test_turning_force_hand_computed`, `test_turning_force_entering_angle_and_units`, `test_turning_force_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "machining.turning-cutting-force.v1",
  "inputs": {
    "specificCuttingForce": "? MPa",
    "kienzleExponent": "?",
    "rakeAngle": "? rad  (optional)",
    "enteringAngle": "? rad  (optional)",
    "depthOfCut": "? mm",
    "feedPerRevolution": "? mm",
    "cuttingSpeed": "? m/s  (optional)",
    "spindleSpeed": "? rpm  (optional)",
    "workpieceDiameter": "? mm  (optional)",
    "machineEfficiency": "?  (optional)"
  }
}
```

</details>

<a id="machiningturning-surface-roughnessv1"></a>
### 선삭 이론 표면거칠기와 목표 거칠기의 이송 (노즈 반경) (Theoretical turning roughness and the feed for a target roughness (nose radius))

`machining.turning-surface-roughness.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

이송과 인서트 노즈 반경으로 선삭면의 이론 거칠기 Ra = fn²/(32·rε), Rz = fn²/(8·rε)를 구하고, 같은 관계식으로 목표 Ra나 Rz에 대한 이송, 그리고 실무 이송 한계인 황삭 fn ≤ 0.5·rε와 정삭 fn ≤ 0.15·√(rε·Ra)(mm, µm)를 구합니다.

```math
R_a=\frac{f_n^2}{32\,r_\varepsilon},\quad R_z=\frac{f_n^2}{8\,r_\varepsilon},\quad f_n\le0.5\,r_\varepsilon,\quad f_n\le0.15\sqrt{r_\varepsilon R_a}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `noseRadius` | 길이 | m | 필수 |  |
| `feedPerRevolution` | 길이 | m | 선택 |  |
| `targetRa` | 길이 | m | 선택 |  |
| `targetRz` | 길이 | m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `roughingFeedLimit` | 길이 | m |
| `theoreticalRa` | 길이 | m |
| `theoreticalRz` | 길이 | m |
| `feedForTargetRa` | 길이 | m |
| `finishingFeedLimit` | 길이 | m |
| `feedForTargetRz` | 길이 | m |
| `feedCheck` | 텍스트 | – |

**가정**

- 이송이 노즈 반경에 비해 작을 때 둥근 노즈의 이상적인 단면입니다. 실제로 측정되는 거칠기는 보통 이론값의 1.5~3배이므로 목표값은 여유를 두고 맞춰야 합니다. 정삭 규칙 0.15·√(rε·Ra)(rε는 mm, Ra는 µm, fn은 mm)는 정확히 거꾸로 푼 √(32·rε·Ra/1000)보다 약 16 % 낮습니다.
- Ra와 Rz는 feedPerRevolution으로, 이송은 targetRa나 targetRz로 구합니다. 황삭 한계 0.5·rε는 항상 주며, 이송을 주면 feedCheck도 줍니다.
- 와이퍼 인서트, 밀링, 구성인선은 다루지 않습니다.

**적용 조건**

- 노즈 반경에 비해 작은 이송으로 둥근 노즈 인서트를 쓰는 선삭과 보링

**한계**

- 실제 거칠기는 보통 이론값의 1.5~3배입니다(구성인선, 진동, 공구 마모)
- 와이퍼 인서트와 밀링은 다루지 않습니다

**근거**

- 이송과 공구 노즈 반경으로 선삭면의 이론 거칠기 Ra = fn²/(32·rε)·1000, Rz = fn²/(8·rε)·1000(fn, rε는 mm일 때 µm)을 구하고, 이를 거꾸로 풀어 목표 Ra나 Rz에 대한 이송을, 출처의 실무 한계인 황삭 fn ≤ 0.5·rε와 정삭 fn ≤ 0.15·√(rε·Ra)를 구합니다. 출처에 풀이 예제가 없어 시험값은 이 식들로 손계산했습니다.
- `SRC-ABELLAN-MPP-2024-01`: Manufacturing Process Planning: A Practical Approach for Mechanical Engineering (Abellán-Nebot, Vila Pastor et al., Wiley, 2024), 10.2.2.2절 'Constraints on Feed Rate', 황삭·정삭 한계와 이론 Ra, Rz, 표 10.3 (PDF 317쪽)
- 기준 테스트: `test_roughness_from_feed`, `test_roughness_feed_for_target`, `test_roughness_input_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "machining.turning-surface-roughness.v1",
  "inputs": {
    "noseRadius": "? mm",
    "feedPerRevolution": "? mm  (optional)",
    "targetRa": "? mm  (optional)",
    "targetRz": "? mm  (optional)"
  }
}
```

</details>

<a id="machiningunit-power-methodv1"></a>
### 단위동력법 절삭동력·모터동력·최대 절삭조건 (Cutting and motor power by the unit-power method, and the full-power cut)

`machining.unit-power-method.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

Machinery's Handbook 방식의 동력 추정입니다. 선삭, 밀링, 드릴링 절삭의 금속 제거율 Q로 공구 끝 동력 Pc = Kp·C·Q·W와 모터 동력 Pm = Pc/E를 구하거나, 기계의 모터 동력으로 가장 큰 제거율 Qmax = Pm·E/(Kp·C·W)와 그것을 쓰는 절삭속도(선삭, 드릴링) 또는 이송속도(밀링)를 구합니다.

```math
P_c=K_p\,C\,Q\,W,\quad P_m=\frac{P_c}{E},\quad Q_{\max}=\frac{P_m E}{K_p C W}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `operation` | 텍스트 | – | 필수 | `turning`, `milling`, `drilling` |
| `powerConstantMetric` | 비율 | – | 선택 |  |
| `powerConstantInch` | 비율 | – | 선택 |  |
| `feedFactor` | 비율 | – | 필수 |  |
| `toolWearFactor` | 비율 | – | 필수 |  |
| `machineEfficiency` | 비율 | – | 선택 |  |
| `depthOfCut` | 길이 | m | 선택 |  |
| `feedPerRevolution` | 길이 | m | 선택 |  |
| `widthOfCut` | 길이 | m | 선택 |  |
| `feedRate` | 속도 | m/s | 선택 |  |
| `feedPerTooth` | 길이 | m | 선택 |  |
| `numberOfTeeth` | 개수 | – | 선택 |  |
| `diameter` | 길이 | m | 선택 |  |
| `cuttingSpeed` | 속도 | m/s | 선택 |  |
| `spindleSpeed` | 각속도 | rad/s | 선택 |  |
| `availableMotorPower` | 동력 | W | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `materialRemovalRate` | 체적 유량 | m³/s |
| `cuttingPower` | 동력 | W |
| `spindleTorque` | 토크 | N·m |
| `motorPower` | 동력 | W |
| `maximumRemovalRate` | 체적 유량 | m³/s |
| `fullPowerCuttingSpeed` | 속도 | m/s |
| `fullPowerFeedRate` | 속도 | m/s |
| `fullPowerSpindleSpeed` | 각속도 | rad/s |

**가정**

- 동력 상수 Kp는 피삭재와 경도에 따라 Machinery's Handbook 표 1a 또는 1b에서 가져옵니다. powerConstantMetric은 kW/(cm³/s)로, powerConstantInch는 hp/(in³/min)로 줍니다(1 hp/(in³/min) = 2.73 kW/(cm³/s)).
- feedFactor C(표 2, 회전당 또는 날당 이송에 따라)와 toolWearFactor W(표 3, 날카로운 공구 1.0, 일반 선삭·드릴링 약 1.3)는 꼭 줘야 합니다. machineEfficiency E(표 4, 0.6~0.9)는 모터 동력과 availableMotorPower에 필요합니다.
- 선삭: depthOfCut d, feedPerRevolution f, cuttingSpeed(또는 diameter와 spindleSpeed): Q = V·f·d. 밀링: widthOfCut w와 depthOfCut d에 feedRate fm, 또는 feedPerTooth, numberOfTeeth, spindleSpeed(또는 커터 지름과 cuttingSpeed): Q = fm·w·d. 드릴링: diameter, feedPerRevolution과 속도: Q = π·D²/4·f·N.
- availableMotorPower를 주면 모터 동력을 모두 쓰는 최대 제거율과 그 속도나 이송속도를 구합니다. 핸드북은 절삭 깊이를 먼저 가장 크게, 다음 이송을 가장 크게, 마지막으로 속도를 정하라고 합니다.

**적용 조건**

- 표의 동력 상수로 선삭, 밀링, 드릴링의 절삭동력과 모터 동력 추정
- 기계의 동력을 모두 쓰는 절삭속도나 이송속도 찾기

**한계**

- Kp, C, W, E는 핸드북 표에서 읽거나 측정한 입력값이며, 표를 내장하지 않았습니다
- 핸드북의 드릴 방법에 따른 드릴링 추력과 토크는 포함하지 않습니다

**근거**

- 공구 끝 동력 Pc = Kp·C·Q·W와 모터 동력 Pm = Pc/E이며, 금속 제거율은 Q = V·f·d(선삭), fm·w·d(밀링), π·D²/4·f·N(드릴링)입니다. 모터에 대한 최대 제거율 Qmax = Pm·E/(Kp·C·W)와 그것을 쓰는 절삭속도나 이송속도도 구합니다. 핸드북의 선삭 예제를 SI와 인치 단위로 재현합니다(AISI 4130, V 107 m/min, f 0.40 mm, d 2.54 mm, Kp 1.69, C 0.94, W 1.30, E 0.80: Q 1.81 cm³/s, Pc 3.74 kW, Pm 4.677 kW; Kp 0.62, 6.72 in³/min: 5.1 hp, 6.4 hp). 10 hp 기계의 정면 밀링 예제(Qmax 12.82 in³/min, fm 17.1 in/min, N 142.4 rpm, V 298.3 ft/min)와 7.5 kW 선반 예제(Qmax 2.16 cm³/s, V 90.0 m/min)도 재현합니다. 드릴링 제거율은 단위 시간당 원기둥 부피(두 번째 출처의 Vc·Dc·fn/4)입니다.
- `SRC-MACHINERYS-HANDBOOK-32-01`: Machinery's Handbook, 32nd edition (Oberg et al., Industrial Press, 2024), 'Machining Power', 'Power Constants'와 표 2~5, 예제 세 개, 인쇄 쪽 1133-1139 (PDF 1147-1153쪽)
- `SRC-ABELLAN-MPP-2024-01`: Manufacturing Process Planning: A Practical Approach for Mechanical Engineering (Abellán-Nebot, Vila Pastor et al., Wiley, 2024), 표 10.5, 드릴링 금속 제거율 (PDF 327쪽)
- 기준 테스트: `test_unit_power_turning_example_si_and_inch`, `test_unit_power_maximum_speed_examples`, `test_unit_power_drilling_and_errors`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "machining.unit-power-method.v1",
  "inputs": {
    "operation": "turning | milling | drilling",
    "powerConstantMetric": "?  (optional)",
    "powerConstantInch": "?  (optional)",
    "feedFactor": "?",
    "toolWearFactor": "?",
    "machineEfficiency": "?  (optional)",
    "depthOfCut": "? mm  (optional)",
    "feedPerRevolution": "? mm  (optional)",
    "widthOfCut": "? mm  (optional)",
    "feedRate": "? m/s  (optional)",
    "feedPerTooth": "? mm  (optional)",
    "numberOfTeeth": "?  (optional)",
    "diameter": "? mm  (optional)",
    "cuttingSpeed": "? m/s  (optional)",
    "spindleSpeed": "? rpm  (optional)",
    "availableMotorPower": "? W  (optional)"
  }
}
```

</details>
