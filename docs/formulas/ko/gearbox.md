# 감속기

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../gearbox.md)

- [감속기 속도·토크·관성 변환](#gearboxkinematicsv1)
- [감속기 비틀림 변형](#gearboxtorsional-deflectionv1)

<a id="gearboxkinematicsv1"></a>
### 감속기 속도·토크·관성 변환 (Gearbox speed, torque and inertia conversion)

`gearbox.kinematics.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
\omega_m=i\omega_L,\quad T_m=\frac{T_L}{i\eta},\quad J_{\mathrm{ref}}=\frac{J_L}{i^2}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `loadAngularSpeed` | 각속도 | rad/s | 필수 |  |
| `loadTorque` | 토크 | N·m | 필수 |  |
| `loadInertia` | 관성 모멘트 | kg·m² | 필수 |  |
| `ratio` | 비율 | – | 필수 |  |
| `efficiency` | 비율 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `motorAngularSpeed` | 각속도 | rad/s |
| `motorLoadTorque` | 토크 | N·m |
| `reflectedInertia` | 관성 모멘트 | kg·m² |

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
    "loadAngularSpeed": "? rpm",
    "loadTorque": "? N·m",
    "loadInertia": "? kg·m²",
    "ratio": "?",
    "efficiency": "?"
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
