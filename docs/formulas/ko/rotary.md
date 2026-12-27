# 회전축

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../rotary.md)

- [회전축 저항 부하 토크](#rotaryresisting-torquev2)

<a id="rotaryresisting-torquev2"></a>
### 회전축 저항 부하 토크 (Rotary axis resisting load torque)

`rotary.resisting-torque.v2` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

마찰 토크와 외부 토크를 합산합니다. 관성 가속 토크는 서보 토크 프로파일에서 별도 계산합니다.

```math
T_L=T_f+T_{\mathrm{ext}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `frictionTorque` | 토크 | N·m | 필수 |  |
| `externalTorque` | 토크 | N·m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `loadTorque` | 토크 | N·m |

**적용 조건**

- 마찰 토크와 외부 토크는 같은 양(+)의 방향 규약을 사용함

**한계**

- 속도 의존 손실은 별도 모델이 필요함

**근거**

- 운동 프로파일에서 관성 토크를 더하기 전에, 관성 외 저항 토크를 합산함.
- `SRC-MOTOR-01`: 부하 토크는 가속 토크와 별개임
- 기준 테스트: `rotary-no-double-count`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "rotary.resisting-torque.v2",
  "inputs": {
    "frictionTorque": "? N·m",
    "externalTorque": "? N·m"
  }
}
```

</details>
