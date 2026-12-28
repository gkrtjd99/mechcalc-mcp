# 완충기

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../shock.md)

- [쇼크 업소버 흡수 에너지](#shockabsorption-energyv1)

<a id="shockabsorption-energyv1"></a>
### 쇼크 업소버 흡수 에너지 (Shock absorber absorbed energy)

`shock.absorption-energy.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
E=\frac{1}{2}mv^2+Fs+s_gmgs
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `mass` | 질량 | kg | 필수 |  |
| `impactSpeed` | 속도 | m/s | 필수 |  |
| `drivingForce` | 힘 | N | 필수 |  |
| `absorberStroke` | 길이 | m | 필수 |  |
| `gravitySign` | 수 | – | 선택; 기본값 0 | `-1`, `0`, `1` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `absorbedEnergy` | 에너지 | J |
| `equivalentMass` | 질량 | kg |

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "shock.absorption-energy.v1",
  "inputs": {
    "mass": "? kg",
    "impactSpeed": "? m/s",
    "drivingForce": "? N",
    "absorberStroke": "? mm",
    "gravitySign": "0  (optional; default 0)"
  }
}
```

</details>
