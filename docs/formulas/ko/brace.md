# 브레이스 보강

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../brace.md)

- [대각 브레이스 보강 횡강성](#bracediagonal-lateral-stiffnessv1)

<a id="bracediagonal-lateral-stiffnessv1"></a>
### 대각 브레이스 보강 횡강성 (Lateral stiffness added by a diagonal brace)

`brace.diagonal-lateral-stiffness.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

핀 접합 대각 브레이스가 직사각형 프레임 칸에 더하는 횡강성, 기존 프레임과 합친 전체 강성, 횡하중을 받을 때의 횡변위와 브레이스 축력을 계산합니다.

```math
k_{\mathrm{brace}}=n\frac{EA}{L_d}\cos^2\theta,\quad L_d=\sqrt{b^2+h^2},\quad \cos\theta=\frac{b}{L_d},\quad k=k_{\mathrm{brace}}+k_{\mathrm{frame}},\quad N=\frac{F\,k_{\mathrm{brace}}/k}{n\cos\theta}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `braceArea` | 면적 | m² | 필수 |  |
| `elasticModulus` | 응력 | Pa | 필수 |  |
| `bayWidth` | 길이 | m | 필수 |  |
| `bayHeight` | 길이 | m | 필수 |  |
| `effectiveBraces` | 개수 | – | 선택; 기본값 1 |  |
| `frameStiffness` | 직선 강성 | N/m | 선택; 기본값 0 N/m |  |
| `lateralLoad` | 힘 | N | 선택; 기본값 0 N |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `braceLength` | 길이 | m |
| `braceAngle` | 각도 | rad |
| `braceStiffness` | 직선 강성 | N/m |
| `totalStiffness` | 직선 강성 | N/m |
| `lateralDeflection` | 길이 | m |
| `braceAxialForce` | 힘 | N |

**가정**

- 흔들림 방향 평면 안에서 한 기둥 아래에서 다른 기둥 위로 이어지는 핀 접합 대각재입니다. 대각재의 축방향 늘음만 고려하고 기둥은 축방향으로 강체로 봅니다.
- effectiveBraces n은 한 방향 흔들림에 저항하는 대각재 수입니다. 가는 봉·평강·와이어로 만든 X 브레이스는 압축 대각재가 좌굴하므로 인장 대각재만 셉니다(n = 1). 압축 대각재의 좌굴을 검토한 경우(column.critical-load.v1)에만 둘 다 셉니다.
- 볼트 미끄럼, 거싯과 접합부 유연성은 포함하지 않으며 실제 강성을 크게 낮출 수 있습니다. 용접이나 예압을 준 접합부가 이 값에 가장 가깝습니다.
- frameStiffness는 브레이스가 없을 때 기둥들의 횡강성입니다(예: beam.cantilever-end-load.v1이나 beam.fixed-guided-end-load.v1의 결과). 기본값은 0입니다. 브레이스는 자기가 놓인 평면만 보강합니다.
- lateralLoad 기본값은 0입니다. 축의 관성력 m·a를 넣으면 횡변위와 브레이스 축력이 나옵니다.

**적용 조건**

- 흔들림 평면 안에 핀 접합 대각재가 있는 직사각형 칸
- 기둥이 브레이스보다 축방향으로 훨씬 강함

**한계**

- 접합부 미끄럼과 거싯 유연성은 포함하지 않음
- 압축 대각재는 좌굴을 검토한 뒤에만 셀 수 있음

**근거**

- 평면 트러스 요소 강성행렬의 수평 성분 (AE/L)·cos²θ를, 아래 끝이 핀이고 위 끝이 기둥에 수직으로 구속된 대각재에 적용했습니다. 프레임 자체의 횡강성과 병렬로 더합니다.
- `SRC-UNM-ME360-TRUSS-01`: https://www.unm.edu/~bgreen/ME360/Finite%20Element%20Truss.pdf, PDF 5쪽, 식 3.21
- 기준 테스트: `test_diagonal_brace_stiffness`, `test_braced_gantry_chain`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "brace.diagonal-lateral-stiffness.v1",
  "inputs": {
    "braceArea": "? m²",
    "elasticModulus": "? MPa",
    "bayWidth": "? mm",
    "bayHeight": "? mm",
    "effectiveBraces": "1  (optional; default 1)",
    "frameStiffness": "0 N/m  (optional; default 0 N/m)",
    "lateralLoad": "0 N  (optional; default 0 N)"
  }
}
```

</details>
