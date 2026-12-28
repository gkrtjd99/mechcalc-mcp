# 감속기

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../gearbox.md)

- [감속기 속도·토크·관성 변환](#gearboxkinematicsv1)
- [감속기 출력 회전수·토크 (모터 쪽 값에서)](#gearboxoutput-from-motorv1)
- [감속기 비틀림 변형](#gearboxtorsional-deflectionv1)

<a id="gearboxkinematicsv1"></a>
### 감속기 속도·토크·관성 변환 (Gearbox speed, torque and inertia conversion)

`gearbox.kinematics.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
\omega_m=i\omega_L,\quad T_m=\frac{T_L}{i\eta},\quad J_{\mathrm{ref}}=\frac{J_L}{i^2}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `loadAngularSpeed` | 각속도 | rad/s | 선택 |  |
| `loadTorque` | 토크 | N·m | 선택 |  |
| `loadInertia` | 관성 모멘트 | kg·m² | 선택 |  |
| `ratio` | 비율 | – | 필수 |  |
| `efficiency` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `motorAngularSpeed` | 각속도 | rad/s |
| `motorLoadTorque` | 토크 | N·m |
| `reflectedInertia` | 관성 모멘트 | kg·m² |

**가정**

- loadAngularSpeed, loadTorque, loadInertia 중 필요한 것만 넣으면 그에 맞는 출력만 나옵니다. efficiency는 loadTorque를 넣을 때만 필요합니다.
- 이 공식은 부하 쪽 값을 모터 쪽으로 환산한다. 모터 회전수와 토크에서 출력 회전수와 토크를 구하려면 gearbox.output-from-motor.v1을 쓴다.

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.
- 음의 부하(역구동)도 효율로 나눔. 모터 선정에는 보수적이지만 회생 토크를 과대평가하므로 회생·제동 에너지 계산에는 쓰지 않음

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "gearbox.kinematics.v1",
  "inputs": {
    "loadAngularSpeed": "? rpm  (optional)",
    "loadTorque": "? N·m  (optional)",
    "loadInertia": "? kg·m²  (optional)",
    "ratio": "?",
    "efficiency": "?  (optional)"
  }
}
```

</details>

<a id="gearboxoutput-from-motorv1"></a>
### 감속기 출력 회전수·토크 (모터 쪽 값에서) (Gearbox output speed and torque from the motor side)

`gearbox.output-from-motor.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

모터 회전수와 토크, 감속비, 감속기 효율로 감속기(기어헤드)의 출력 회전수·출력 토크·출력 동력을 구한다.

```math
\omega_o=\frac{\omega_m}{i},\quad T_o=T_m\,i\,\eta,\quad P_o=T_o\,\omega_o
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `ratio` | 비율 | – | 필수 |  |
| `motorAngularSpeed` | 각속도 | rad/s | 선택 |  |
| `motorTorque` | 토크 | N·m | 선택 |  |
| `efficiency` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `outputAngularSpeed` | 각속도 | rad/s |
| `outputTorque` | 토크 | N·m |
| `outputPower` | 동력 | W |

**가정**

- ratio i는 감속비로, 모터 회전수를 출력 회전수로 나눈 값이다(i > 1이면 감속). motorAngularSpeed, motorTorque 중 하나 또는 둘 다 입력하며, 입력한 값에 해당하는 결과만 나온다. outputPower에는 둘 다 필요하다.
- efficiency는 motorTorque를 줄 때만 필요하다. 형식, 단수, 부하, 온도에 따라 달라지므로 감속기 자료에서 가져온다.
- 구동 방향의 정상 운전으로 본다. 결과는 감속기 정격으로 제한하지 않으므로 outputTorque는 정격·최대 출력 토크와, 모터 회전수는 최대 입력 회전수와 따로 비교한다.
- 부하 쪽 값을 모터 쪽으로 환산하려면(모터 회전수, 모터 토크, 환산 관성) gearbox.kinematics.v1을 쓴다.

**적용 조건**

- 모터가 감속기를 통해 구동하는 정상 운전
- 부하 조건과 감속기 형식에 맞는 효율을 알고 있음

**한계**

- 감속기의 정격·최대 토크와 최대 입력 회전수는 검토하지 않는다
- 역구동(부하가 모터를 돌리는) 조건에는 역효율이 필요하다

**근거**

- 출력 토크는 입력 토크에 감속비와 기어 효율을 곱한 값, 출력 회전수는 입력 회전수를 감속비로 나눈 값이며, 출력 동력은 두 값의 곱이다.
- `SRC-ETB-GEAR-REDUCING-01`: https://www.engineeringtoolbox.com/gear-output-torque-speed-horsepower-d_1691.html, 식 (1), (2)
- 기준 테스트: `test_gearbox_output_from_motor`, `test_gearbox_output_needs_efficiency_for_torque`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "gearbox.output-from-motor.v1",
  "inputs": {
    "ratio": "?",
    "motorAngularSpeed": "? rpm  (optional)",
    "motorTorque": "? N·m  (optional)",
    "efficiency": "?  (optional)"
  }
}
```

</details>

<a id="gearboxtorsional-deflectionv1"></a>
### 감속기 비틀림 변형 (Gearbox torsional deflection)

`gearbox.torsional-deflection.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
\theta = \frac{T}{k_t}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `torque` | 토크 | N·m | 필수 |  |
| `torsionalStiffness` | 비틀림 강성 | N·m/rad | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `angularDeflection` | 각도 | rad |

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "gearbox.torsional-deflection.v1",
  "inputs": {
    "torque": "? N·m",
    "torsionalStiffness": "? N·m/rad"
  }
}
```

</details>
