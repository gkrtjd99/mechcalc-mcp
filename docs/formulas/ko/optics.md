# 광학

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../optics.md)

- [얇은 렌즈 초점거리](#opticsthin-lens-focal-lengthv1)

<a id="opticsthin-lens-focal-lengthv1"></a>
### 얇은 렌즈 초점거리 (Thin lens focal length)

`optics.thin-lens-focal-length.v1` · 참고용 · **golden_tested** (기준 예제로 시험함)

양의 실물거리와 부호 있는 상거리로 얇은 렌즈의 부호 있는 초점거리를 계산합니다.

```math
f=\left(\frac{1}{u}+\frac{1}{v}\right)^{-1}=\frac{uv}{u+v}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `objectDistance` | 길이 | m | 필수 |  |
| `imageDistance` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `focalLength` | 길이 | m |

**가정**

- 얇은 렌즈 및 paraxial approximation을 사용합니다.
- 실물 object distance u는 렌즈에서 물체까지의 양의 거리입니다.
- image distance v는 실상일 때 양수, 허상일 때 음수입니다.
- focal length f는 수렴 렌즈일 때 양수, 발산 렌즈일 때 음수입니다.
- 거리는 렌즈의 기준면에서 측정해야 합니다. 렌즈 두께, 주평면 위치, 렌즈 조합은 이 모델에서 계산하지 않습니다.

**적용 조건**

- 근축 근사의 단일 얇은 렌즈
- 실물체 거리는 양수, 상 거리는 부호 있음(실상 양수, 허상 음수)
- 거리는 해당 렌즈 기준면에서 측정함

**한계**

- 두꺼운 렌즈, 주평면 오프셋, 렌즈 조립체, 수차, 파장 의존성은 모델링하지 않음
- 물체 거리는 양수여야 함; 허물체(virtual object) 경우는 이 공식의 적용 범위 밖임
- u + v = 0은 특이 공액쌍이며 유한한 초점거리가 나오지 않음

**근거**

- 실물체 거리와 부호 있는 상 거리로 얇은 렌즈 방정식을 풀어 부호 있는 초점거리를 구함.
- `SRC-OPTICS-01`: OpenStax University Physics Volume 3, 2.4절, 얇은 렌즈 방정식(식 2.19)과 렌즈 부호 규약(상 거리 및 초점거리). https://openstax.org/books/university-physics-volume-3/pages/2-4-thin-lenses
- 기준 테스트: `optics-thin-lens-focal-length-openstax`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "optics.thin-lens-focal-length.v1",
  "inputs": {
    "objectDistance": "? mm",
    "imageDistance": "? mm"
  }
}
```

</details>
