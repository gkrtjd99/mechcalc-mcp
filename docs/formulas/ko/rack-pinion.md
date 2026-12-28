# 랙·피니언

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../rack-pinion.md)

- [랙·피니언축 저항 토크와 운동학](#rack-piniondrivev2)

<a id="rack-piniondrivev2"></a>
### 랙·피니언축 저항 토크와 운동학 (Rack-and-pinion axis resisting torque and kinematics)

`rack-pinion.drive.v2` · 선정용 · **golden_tested** (기준 예제로 시험함)

모듈과 잇수로 피치 지름과 반경을 계산하고, 피치 반경을 토크·관성·운동학에 사용합니다.

```math
d=mz,\quad r=\frac{d}{2},\quad T_L=\frac{F_rr}{\eta},\quad \omega=\frac{v}{r}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `resistingForce` | 힘 | N | 필수 |  |
| `linearSpeed` | 속도 | m/s | 필수 |  |
| `linearAcceleration` | 가속도 | m/s² | 필수 |  |
| `module` | 길이 | m | 필수 |  |
| `pinionTeeth` | 개수 | – | 필수 |  |
| `efficiency` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `pitchDiameter` | 길이 | m |
| `pitchRadius` | 길이 | m |
| `pinionLoadTorque` | 토크 | N·m |
| `pinionAngularSpeed` | 각속도 | rad/s |
| `pinionAngularAcceleration` | 각가속도 | rad/s² |

**적용 조건**

- 표준 미터 모듈
- 관성 및 운동학 계산에는 피치원 반경을 사용함

**한계**

- 이뿌리 강도와 치면 강도는 ISO/AGMA/KHK 검토가 필요함
- 음의 부하(역구동)도 효율로 나눔. 모터 선정에는 보수적이지만 회생 토크를 과대평가하므로 회생·제동 에너지 계산에는 쓰지 않음

**근거**

- 표준 스퍼 기어 피치원 지름 d = 모듈·잇수, T = F(d/2)/η, v = ω(d/2).
- `SRC-GEAR-02`: 모듈과 잇수로 구하는 표준 기어 피치원 지름
- `SRC-MOTOR-01`: 랙앤피니언 부하 토크
- 기준 테스트: `rack-radius-regression`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "rack-pinion.drive.v2",
  "inputs": {
    "resistingForce": "? N",
    "linearSpeed": "? m/s",
    "linearAcceleration": "? m/s²",
    "module": "? mm",
    "pinionTeeth": "?",
    "efficiency": "?"
  }
}
```

</details>
