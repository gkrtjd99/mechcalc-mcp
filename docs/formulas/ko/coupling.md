# 커플링

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../coupling.md)

- [커플링 비틀림 변형](#couplingtorsional-deflectionv1)

<a id="couplingtorsional-deflectionv1"></a>
### 커플링 비틀림 변형 (Coupling torsional deflection)

`coupling.torsional-deflection.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
\theta_c = \frac{T}{k_c}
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
  "formula_id": "coupling.torsional-deflection.v1",
  "inputs": {
    "torque": "? N·m",
    "torsionalStiffness": "? N·m/rad"
  }
}
```

</details>
