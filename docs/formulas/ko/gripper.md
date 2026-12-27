# 그리퍼

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../gripper.md)

- [대칭 마찰 파지 요구력](#grippersymmetric-friction-grip-forcev1)

<a id="grippersymmetric-friction-grip-forcev1"></a>
### 대칭 마찰 파지 요구력 (Required grip force for symmetric friction gripping)

`gripper.symmetric-friction-grip-force.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

대칭형 마찰 전용 그리퍼 선정: 접선 하중, 안전율, 마찰계수, 조 개수로 전체 수직 파지력과 조당 균등 힘을 구함.

```math
F_{N,\mathrm{total}}=\frac{S F_t}{\mu},\quad F_{N,\mathrm{jaw}}=\frac{F_{N,\mathrm{total}}}{n}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `tangentialForce` | 힘 | N | 필수 |  |
| `safetyFactor` | 비율 | – | 필수 |  |
| `frictionCoefficient` | 비율 | – | 필수 |  |
| `jawCount` | 개수 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `totalNormalGrippingForce` | 힘 | N |
| `normalForcePerJaw` | 힘 | N |

**가정**

- 입력한 tangentialForce는 그리퍼가 저항해야 할 전체 접선 하중이므로, 해당하는 중력·가속도·충격 하중을 이 입력값에 포함할 것.
- 파지는 마찰만으로 이루어지며, 기하학적 또는 형상 구속에 의한 파지는 포함하지 않음.
- 모든 조가 수직 파지력을 균등하게 분담하며 대칭으로 작용함.
- frictionCoefficient는 실제 공작물/접촉 쌍에 대해 입력한 값이며, 재질명으로부터 추정하지 않음.

**적용 조건**

- 입력한 양의 정수 조(jaw) 개수에 수직력을 균등 분담하는 대칭형 그리퍼
- 마찰만으로 파지함; 형상 구속(form closure)과 기하학적 맞물림은 제외함
- 입력한 접선력은 저항해야 할 전체 하중이며, 관련 중력·가속도·충격 하중을 이미 반영한 값임
- 안전율은 1 이상이며, 마찰계수는 양수이고 실제 접촉 쌍에 대해 입력한 값임

**한계**

- 조·공작물 형상, 접촉 압력, 핑거 굽힘, 액추에이터 힘 곡선, 카탈로그 파지력 정격은 모델링하지 않음
- 마찰계수는 결정하지 않으므로 실제 표면, 표면 거칠기(마감), 오염, 운전 조건에 대해 검증할 것
- 파지가 형상 구속이나 불균등한 조 하중에 의존하는 경우에는 이 마찰 전용 모델을 사용하지 말 것

**근거**

- 마찰 평형 조건은 n·μ·F_perJaw ≥ S·F_t. 전체 수직력은 균등한 조 힘의 합으로 F_N,total=S·F_t/μ이며, 조 하나당 F_N,total/n을 부담함.
- `SRC-IPR-GRIP-01`: 파지력 계산(Calculation of Gripping Force): 파지력은 개별 핑거 힘의 산술 합; 마찰 고정식 핸들링. https://en.iprworldwide.com/calculation-of-gripping-force/
- `SRC-SMC-MHS2-GRIP-01`: MHS 시리즈 카탈로그, 인쇄 p. 700 (PDF p. 6): n·μ·F > mg 및 F = a·mg/(n·μ), F는 핑거 1개당 힘. https://ca01.smcworld.com/catalog/en/rotary_airchuck/MHS2-E/7-6-3-p0695-0787-MHS_en/data/7-6-3-p0695-0787-MHS_en.pdf
- 기준 테스트: `gripper-symmetric-friction-force`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "gripper.symmetric-friction-grip-force.v1",
  "inputs": {
    "tangentialForce": "? N",
    "safetyFactor": "?",
    "frictionCoefficient": "?",
    "jawCount": "?"
  }
}
```

</details>
