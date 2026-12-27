# 스프링

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../spring.md)

- [원통 코일 압축 스프링 상수](#springcompression-ratev1)

<a id="springcompression-ratev1"></a>
### 원통 코일 압축 스프링 상수 (Cylindrical helical compression spring rate)

`spring.compression-rate.v1` · 참고용 · **review_required** (구현됨, 식 단위 검토 대기)

```math
k=\frac{Gd^4}{8D^3N_a}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `shearModulus` | 응력 | Pa | 필수 |  |
| `wireDiameter` | 길이 | m | 필수 |  |
| `meanCoilDiameter` | 길이 | m | 필수 |  |
| `activeCoils` | 개수 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `springRate` | 직선 강성 | N/m |

**한계**

- 식 단위 검토가 끝나기 전에는 이 식을 설계 확정 판단에 사용하지 않음.

**근거**

- 출처는 기재되어 있으나, 이 식의 식 단위 검증은 완료되지 않음.

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "spring.compression-rate.v1",
  "inputs": {
    "shearModulus": "? MPa",
    "wireDiameter": "? mm",
    "meanCoilDiameter": "? mm",
    "activeCoils": "?"
  }
}
```

</details>
