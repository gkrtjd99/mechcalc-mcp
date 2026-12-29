# 전기

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../electrical.md)

- [3상 모터 부하 전력과 선전류](#electricalthree-phase-motor-loadv1)

<a id="electricalthree-phase-motor-loadv1"></a>
### 3상 모터 부하 전력과 선전류 (Three-phase motor load power and line current)

`electrical.three-phase-motor-load.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

주어진 실제 축 출력, 운전 효율, 실제 역률과 선간 RMS 전압으로 모터 단자의 정상상태 입력 전력·피상전력·선전류를 계산합니다.

```math
P_{\mathrm{in}}=P_{\mathrm{shaft}}/\eta,\quad S=P_{\mathrm{in}}/PF,\quad I=S/(\sqrt{3}V_{\mathrm{LL}})
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `shaftPower` | 동력 | W | 필수 |  |
| `efficiency` | 비율 | – | 필수 |  |
| `powerFactor` | 비율 | – | 선택 |  |
| `lineVoltage` | 전압 | V | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `inputPower` | 동력 | W |
| `apparentPower` | 피상전력 | VA |
| `lineCurrent` | 전류 | A |

**가정**

- 평형 3상 정상상태이며 선간 전압은 RMS이고 역률은 해당 운전점의 실제 역률입니다.
- 축 출력, 효율 및 역률은 같은 운전점의 실측값 또는 타당한 추정값이어야 합니다.
- 결과는 모터 단자의 전기 입력이며 인버터·변압기·배선 손실과 기동전류를 포함하지 않습니다.
- 계산값은 보호기기, 케이블 또는 변압기 정격의 최종 선정이 아닙니다.
- lineVoltage는 선택 입력입니다. 없으면 입력 전력과 피상 전력을 계산하고 lineCurrent는 빠집니다.
- powerFactor는 선택 입력입니다. 없으면 inputPower만 계산하고, 역률이 필요한 apparentPower와 lineCurrent는 빠집니다.

**적용 조건**

- 선간 RMS 전압 기준의 평형 3상 정상 상태 계통
- 축 출력, 모터 효율, 실제 역률이 같은 운전점을 기준으로 하는 경우

**한계**

- VFD, 변압기, 케이블 등 상류 측 손실은 포함하지 않음
- 기동 전류, 불평형, 고조파, 보호기기 정격, 케이블 규격은 예측하지 않음

**근거**

- 축 출력과 효율로부터 모터 단자의 유효 입력 전력을 구한 뒤, 실제 역률로 피상 전력을, S=√3·VLL·I로 평형 3상 선전류를 계산함.
- `SRC-ELECTRICAL-01`: ABB Technical Note 013, pp. 1–2: 3상 교류 전력 √3·I·V·PF와 모터 축 출력을 모터 효율로 나눈 값. https://library.e.abb.com/public/a53a9daf528c44f5b75907fc5509ae3f/TechnicalNote013-PowerthroughtheVFD.pdf
- 기준 테스트: `test_motor_input_power_without_power_factor`, `test_motor_current_with_power_factor`, `electrical-three-phase-motor-load`, `test_side_outputs_left_out_elsewhere`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "electrical.three-phase-motor-load.v1",
  "inputs": {
    "shaftPower": "? W",
    "efficiency": "?",
    "powerFactor": "?  (optional)",
    "lineVoltage": "? V  (optional)"
  }
}
```

</details>
