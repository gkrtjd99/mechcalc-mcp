# 진공

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../vacuum.md)

- [진공 흡착 필요 유효 면적](#vacuumrequired-areav1)
- [진공 흡착 필요 유지력](#vacuumrequired-holding-forcev1)
- [진공 패드 이론 흡착력 (F = Δp·A)](#vacuumsuction-cup-holding-forcev1)

<a id="vacuumrequired-areav1"></a>
### 진공 흡착 필요 유효 면적 (Required effective suction area for vacuum gripping)

`vacuum.required-area.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
A_{\mathrm{req}}=\frac{F_{\mathrm{req}}}{\Delta p},\quad D=\sqrt{\frac{4A_{\mathrm{req}}}{\pi n}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `requiredHoldingForce` | 힘 | N | 필수 |  |
| `vacuumPressureDifference` | 압력 | Pa (differential) | 필수 |  |
| `cupCount` | 개수 | – | 필수 |  |
| `candidateCupDiameter` | 길이 | m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `requiredTotalArea` | 면적 | m² |
| `requiredAreaPerCup` | 면적 | m² |
| `idealCupDiameter` | 길이 | m |
| `candidateTotalArea` | 면적 | m² |
| `candidateHoldingForce` | 힘 | N |
| `candidateForceRatio` | 비율 | – |
| `candidateVerdict` | 텍스트 | – |

**가정**

- 생각해 둔 흡착 패드가 충분한지 보려면 candidateCupDiameter를 넣어 주세요. 그 패드 cupCount개의 전체 면적 n·π/4·D², 같은 진공도에서 내는 유지력 Δp·A, requiredHoldingForce에 대한 비, 그리고 그 비가 1 이상이면 'sufficient', 아니면 'insufficient'인 candidateVerdict를 필요 면적과 함께 보여 줍니다. 지름은 유효 흡착 지름으로 봅니다.

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "vacuum.required-area.v1",
  "inputs": {
    "requiredHoldingForce": "? N",
    "vacuumPressureDifference": "? kPa(d)",
    "cupCount": "?",
    "candidateCupDiameter": "? mm  (optional)"
  }
}
```

</details>

<a id="vacuumrequired-holding-forcev1"></a>
### 진공 흡착 필요 유지력 (Required holding force for vacuum gripping)

`vacuum.required-holding-force.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

```math
F_{\mathrm{TH}}=m\left(g+\frac{a_t}{\mu}+a_n\right)S
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass` | 질량 | kg | 필수 |  |
| `normalAcceleration` | 가속도 | m/s² | 필수 |  |
| `tangentialAcceleration` | 가속도 | m/s² | 필수 |  |
| `frictionCoefficient` | 비율 | – | 필수 |  |
| `safetyFactor` | 비율 | – | 필수 |  |
| `horizontalSuctionConfirmed` | 참/거짓 | – | 선택; 기본값 false |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `requiredHoldingForce` | 힘 | N |
| `conditionsCheck` | 판정 목록 | – |

**가정**

- 흡착면은 수평이며 중력은 흡착면의 법선 방향으로 작용합니다. 수직 또는 기울어진 흡착면에는 이 식을 적용하지 않습니다.
- 가속도 성분은 패드 법선과 전단 방향으로 분리합니다.
- 마찰계수는 실제 워크와 패드 조합으로 확인합니다.
- horizontalSuctionConfirmed는 선택 입력이며 기본값은 false입니다. 결과는 어느 경우에도 계산되며, horizontalSuctionConfirmed가 true가 될 때까지 conditionsCheck가 다음 조건이 확인되지 않았다고 경고합니다: 흡착면이 수평이고 중력이 흡착면의 법선 방향으로 작용합니다(수직·경사 패드가 아님).

**적용 조건**

- 흡착면이 수평임을 명시적으로 확인함
- 법선 방향과 접선 방향 가속도 크기는 패드를 기준으로 분해함

**한계**

- 수직면 또는 경사면은 다른 방식의 중력 분해가 필요함
- 안전율, 마찰, 패드 접촉, 하중 분포는 해당 용도에 맞게 정해야 함

**근거**

- 수평 흡착면: 중력과 법선 가속도는 면에 수직으로 작용하고, 수평 가속도는 마찰로 저항함.
- `SRC-VACUUM-01`: https://www.schmalz.com/en-at/support/know-how/vacuum-knowledge/the-vacuum-system-and-its-components/system-design-calculation-example/theoretical-holding-force-of-a-suction-cup, 하중 케이스 I 및 II
- 기준 테스트: `vacuum.required-holding-force.acceleration`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "vacuum.required-holding-force.v1",
  "inputs": {
    "mass": "? kg",
    "normalAcceleration": "? m/s²",
    "tangentialAcceleration": "? m/s²",
    "frictionCoefficient": "?",
    "safetyFactor": "?",
    "horizontalSuctionConfirmed": "false  (optional; default false)"
  }
}
```

</details>

<a id="vacuumsuction-cup-holding-forcev1"></a>
### 진공 패드 이론 흡착력 (F = Δp·A) (Theoretical holding force of vacuum suction cups)

`vacuum.suction-cup-holding-force.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

패드 지름과 진공도(대기와의 압력 차)로 하나 이상의 진공 패드 이론 흡착력을 구하고, 안전율을 적용한 허용 흡착력과 들 수 있는 질량 F/(g·S)를 함께 구합니다.

```math
F=\Delta p\,A\,n,\quad A=\frac{\pi d^2}{4},\quad F_{\mathrm{allow}}=\frac{F}{S},\quad m=\frac{F}{gS}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `cupDiameter` | 길이 | m | 필수 |  |
| `vacuumPressureDifference` | 압력 | Pa (differential) | 필수 |  |
| `cupCount` | 개수 | – | 선택; 기본값 1 |  |
| `safetyFactor` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `effectiveArea` | 면적 | m² |
| `theoreticalHoldingForce` | 힘 | N |
| `allowableHoldingForce` | 힘 | N |
| `liftableMass` | 질량 | kg |

**가정**

- vacuumPressureDifference는 대기압과 패드 안 압력의 차이를 양의 차압으로 씁니다. 진공 -60 kPa(g)는 60 kPa(d)입니다.
- cupDiameter로 유효 면적 π·d²/4를 구합니다. 실제 패드의 진공 시 유효 면적은 공칭 지름과 다르므로, 제조사가 유효 지름을 주면 그 값을 씁니다.
- 매끄럽고 밀폐된 공작물을 면에 수직으로 당길 때의 힘입니다. 전단, 벗겨짐, 다공성·거친 면, 누설은 힘을 낮추므로 패드는 vacuum.required-holding-force.v1의 필요 유지력으로 선정합니다.
- safetyFactor는 선택 입력입니다. Schmalz는 매끄럽고 치밀한 공작물에 1.5 이상, 까다롭거나 다공성·거칠거나 기름 묻은 공작물에 2 이상을 씁니다.
- liftableMass = F/(g·S)는 패드면에 수직으로 당기는 정적 수직 들어올림에서 패드가 붙잡을 수 있는 질량이며 g = 9.80665 m/s²입니다. safetyFactor가 없으면 여유 없는 이론값 F/g입니다. 이동 가속도와 수평(전단) 방향 당김은 vacuum.required-holding-force.v1로 확인하십시오.

**적용 조건**

- 매끄럽고 밀폐된 면에 수직으로 당기는 경우
- 패드 유효 지름을 알고 있음

**한계**

- 전단, 벗겨짐, 누설, 다공성 공작물은 흡착력을 낮춤
- 패드의 공칭 지름과 유효 지름은 다름

**근거**

- 흡착력은 압력차와 유효 흡착 면적의 곱 F = Δp × A이며 패드 n개에 적용합니다. 안전율 값은 두 번째 출처가 선정용으로 제시한 값입니다.
- `SRC-SCHMALZ-SUCTION-CUPS-01`: https://www.schmalz.com/en/support/know-how/vacuum-knowledge/the-vacuum-system-and-its-components/vacuum-suction-cups, 흡착력 F = Δp × A
- `SRC-VACUUM-01`: https://www.schmalz.com/en-at/support/know-how/vacuum-knowledge/the-vacuum-system-and-its-components/system-design-calculation-example/theoretical-holding-force-of-a-suction-cup, 안전율 S ≥ 1.5, 까다로운 공작물은 ≥ 2.0
- 기준 테스트: `test_suction_cup_holding_force`, `test_suction_cup_liftable_mass`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "vacuum.suction-cup-holding-force.v1",
  "inputs": {
    "cupDiameter": "? mm",
    "vacuumPressureDifference": "? kPa(d)",
    "cupCount": "1  (optional; default 1)",
    "safetyFactor": "?  (optional)"
  }
}
```

</details>
