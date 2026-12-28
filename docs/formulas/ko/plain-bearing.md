# 미끄럼 베어링

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../plain-bearing.md)

- [저널 베어링 Petroff 마찰 토크와 좀머펠트 수](#plain-bearingpetroff-frictionv1)
- [미끄럼 베어링(부시) 면압·미끄럼 속도·PV값 검토](#plain-bearingpv-checkv1)

<a id="plain-bearingpetroff-frictionv1"></a>
### 저널 베어링 Petroff 마찰 토크와 좀머펠트 수 (Journal bearing Petroff friction torque and Sommerfeld number)

`plain-bearing.petroff-friction.v1` · 참고용 · **golden_tested** (기준 예제로 시험함)

경하중 완전 유막 저널 베어링의 점성 마찰 토크, 동력 손실, 마찰계수를 Petroff 식으로 구하고, 투영 면적 기준 단위 하중과 Raimondi-Boyd 선도에 쓰는 좀머펠트 수를 함께 구합니다.

```math
T=\frac{4\pi^2r^3l\mu N}{c},\quad P=\frac{W}{2rl},\quad f=2\pi^2\frac{\mu N}{P}\frac{r}{c},\quad S=\left(\frac{r}{c}\right)^2\frac{\mu N}{P},\quad P_{\mathrm{loss}}=T\omega
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `journalDiameter` | 길이 | m | 필수 |  |
| `bearingLength` | 길이 | m | 필수 |  |
| `radialClearance` | 길이 | m | 필수 |  |
| `dynamicViscosity` | 점성계수 | Pa·s | 필수 |  |
| `rotationalSpeed` | 각속도 | rad/s | 필수 |  |
| `radialLoad` | 힘 | N | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `frictionTorque` | 토크 | N·m |
| `powerLoss` | 동력 | W |
| `frictionCoefficient` | 비율 | – |
| `unitLoad` | 응력 | Pa |
| `sommerfeldNumber` | 비율 | – |
| `clearanceRatio` | 비율 | – |

**가정**

- Petroff 모델: 360° 베어링에서 저널이 구멍 중심에 있고, 점도가 일정한 완전 유막이 반경 틈새 c를 가로질러 층류 전단된다고 봅니다. N은 초당 회전수입니다.
- 저널이 거의 동심으로 도는 경하중·고속 조건에서만 맞습니다. 하중이 커지면 편심 유막 때문에 마찰이 늘어나며, 최소 유막 두께, 온도 상승, 유량은 좀머펠트 수 S로 Raimondi-Boyd 선도에서 구해야 합니다.
- 예상 평균 유막 온도에서의 기름 점도를 씁니다. 점도는 온도에 따라 크게 떨어집니다. 축방향 누설, 오일 홈, 난류는 포함하지 않습니다.
- 건식이나 경계 윤활 부시는 plain-bearing.pv-check.v1로 면압과 미끄럼 속도를 확인합니다.

**적용 조건**

- 경하중 완전 유체윤활 저널 베어링

**한계**

- 편심률, 최소 유막 두께, 기름 온도 상승은 Raimondi-Boyd 선도가 필요함
- 난류, 축방향 누설, 오일 홈은 포함하지 않음

**근거**

- 동심 저널의 Petroff 점성 전단 토크, T = f·W·r로 구한 마찰계수, 좀머펠트 수이며, 손계산 사례로 확인했습니다.
- `SRC-IITKGP-JOURNAL-BEARINGS-01`: https://facweb.iitkgp.ac.in/~jeevanjyoti/teaching/dome/2025/notes/journal_bearings.pdf, 17-18쪽, Petroff 식과 좀머펠트 수
- 기준 테스트: `test_petroff_hand_worked`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "plain-bearing.petroff-friction.v1",
  "inputs": {
    "journalDiameter": "? mm",
    "bearingLength": "? mm",
    "radialClearance": "? mm",
    "dynamicViscosity": "? Pa·s",
    "rotationalSpeed": "? rpm",
    "radialLoad": "? N"
  }
}
```

</details>

<a id="plain-bearingpv-checkv1"></a>
### 미끄럼 베어링(부시) 면압·미끄럼 속도·PV값 검토 (Plain bearing (bushing) pressure, sliding speed and PV check)

`plain-bearing.pv-check.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

회전, 요동, 왕복 운동하는 레이디얼 미끄럼 부시의 투영 면적 기준 면압, 미끄럼 속도, PV값을 구하고 베어링 재료의 허용 P, V, PV와 비교합니다(Oiles 방법).

```math
P=\frac{W}{d\,L},\quad V=\begin{cases}\pi d n&\text{rotation}\\ \pi d\,\frac{\theta}{360^\circ}\,c&\text{oscillation}\\ c\,S&\text{reciprocation}\end{cases},\quad PV=P\cdot V\le (PV)_{\mathrm{allow}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `motion` | 텍스트 | – | 필수 | `rotation`, `oscillation`, `reciprocation` |
| `radialLoad` | 힘 | N | 필수 |  |
| `boreDiameter` | 길이 | m | 필수 |  |
| `bearingLength` | 길이 | m | 필수 |  |
| `rotationalSpeed` | 각속도 | rad/s | `motion`가 `rotation` 중 하나일 때만 |  |
| `oscillationAngle` | 각도 | rad | `motion`가 `oscillation` 중 하나일 때만 |  |
| `cycleFrequency` | 진동수 | Hz | `motion`가 `oscillation`, `reciprocation` 중 하나일 때만 |  |
| `strokePerCycle` | 길이 | m | `motion`가 `reciprocation` 중 하나일 때만 |  |
| `allowablePressure` | 응력 | Pa | 선택 |  |
| `allowableSpeed` | 속도 | m/s | 선택 |  |
| `allowablePVMPaMetrePerSecond` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `contactPressure` | 응력 | Pa |
| `slidingSpeed` | 속도 | m/s |
| `pvValueMPaMetrePerSecond` | 비율 | – |
| `pressureUtilisation` | 비율 | – |
| `speedUtilisation` | 비율 | – |
| `pvUtilisation` | 비율 | – |

**가정**

- 면압은 레이디얼 하중 W를 투영 면적 d·L(안지름 × 길이)로 나눈 값입니다. 실제 압력 최댓값은 더 높으며, 축 처짐이나 정렬 불량에 의한 모서리 하중은 포함하지 않습니다.
- rotation은 축 회전 속도를, oscillation은 한 주기에 쓸고 지나가는 각 oscillationAngle θ와 cycleFrequency c를, reciprocation(축이 부시 안을 축방향으로 미끄러짐)은 한 주기의 미끄럼 거리 strokePerCycle S(왕복 한 주기면 편도 행정의 2배)와 cycleFrequency를 씁니다.
- PV는 베어링 카탈로그에서 쓰는 MPa·m/s(N/mm²·m/s) 단위의 숫자로 냅니다. allowablePVMPaMetrePerSecond도 같은 단위로 넣습니다. 이용률이 1 이상이면 한계를 넘은 것입니다. P, V, PV 각각이 재료 한계 안에 있어야 합니다.
- 허용값은 재료, 윤활, 상대 축, 온도, 사용 주기에 따라 다르므로 베어링 제조사 자료에서 가져옵니다. 유막 저널 베어링은 plain-bearing.petroff-friction.v1을 씁니다.

**적용 조건**

- 건식, 자기윤활 또는 그리스 윤활 레이디얼 부시

**한계**

- 모서리 하중과 정렬 불량은 포함하지 않음
- 허용 P, V, PV는 실제 사용 조건에 맞춰 베어링 제조사 자료에서 가져와야 함

**근거**

- 투영 면적 기준 면압, 회전·요동·왕복 운동의 미끄럼 속도와 그 곱을 구합니다. 출처의 레이디얼 부시 예제 세 개를 재현합니다.
- `SRC-OILES-PV-01`: https://www.oiles.co.jp/en/files/bearing175.pdf, 347-348쪽, P / V / PV값 계산, 레이디얼 저널 예제
- 기준 테스트: `test_pv_check_oiles_examples`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "plain-bearing.pv-check.v1",
  "inputs": {
    "motion": "rotation | oscillation | reciprocation",
    "radialLoad": "? N",
    "boreDiameter": "? mm",
    "bearingLength": "? mm",
    "rotationalSpeed": "? rpm  (only when motion is one of rotation)",
    "oscillationAngle": "? rad  (only when motion is one of oscillation)",
    "cycleFrequency": "? Hz  (only when motion is one of oscillation, reciprocation)",
    "strokePerCycle": "? mm  (only when motion is one of reciprocation)",
    "allowablePressure": "? MPa  (optional)",
    "allowableSpeed": "? m/s  (optional)",
    "allowablePVMPaMetrePerSecond": "?  (optional)"
  }
}
```

</details>
