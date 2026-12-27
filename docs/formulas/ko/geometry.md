# 형상

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../geometry.md)

- [동심 원통 내용적과 재료 체적](#geometryconcentric-cylinder-volumesv1)
- [동심 반구 내용적과 껍질 체적](#geometryconcentric-hemisphere-volumesv1)
- [동심 구 내용적과 껍질 체적](#geometryconcentric-sphere-volumesv1)
- [직원뿔 체적](#geometryright-circular-cone-volumev1)

<a id="geometryconcentric-cylinder-volumesv1"></a>
### 동심 원통 내용적과 재료 체적 (Concentric cylinder inner volume and material volume)

`geometry.concentric-cylinder-volumes.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

같은 길이의 동심 원통에 대해 내부 체적과 원통 껍질 체적을 계산합니다.

```math
V_i=\pi r_i^2L,\quad V_m=\pi L(r_o^2-r_i^2)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `innerRadius` | 길이 | m | 필수 |  |
| `outerRadius` | 길이 | m | 필수 |  |
| `length` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `innerVolume` | 체적 | m³ |
| `materialVolume` | 체적 | m³ |

**가정**

- 내외 원통은 동심이며 공통 길이를 가집니다.
- 끝판, 헤드, 용접부 및 노즐은 포함하지 않습니다.

**적용 조건**

- 길이가 같은 동심 원통

**한계**

- 경판(엔드 캡), 노즐, 용접부는 제외함

**근거**

- NASA 원통 체적; 셸 체적은 두 원통 체적의 차.
- `SRC-NASA-VOLUME-01`: https://www.grc.nasa.gov/www/k-12/BGP/volume.html, 원통 체적; 셸은 차감으로 구함
- 기준 테스트: `nasa-cylinder-shell-volumes`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "geometry.concentric-cylinder-volumes.v1",
  "inputs": {
    "innerRadius": "? mm",
    "outerRadius": "? mm",
    "length": "? mm"
  }
}
```

</details>

<a id="geometryconcentric-hemisphere-volumesv1"></a>
### 동심 반구 내용적과 껍질 체적 (Concentric hemisphere inner volume and shell volume)

`geometry.concentric-hemisphere-volumes.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

동심 반구의 내부와 반구형 쉘 재료 체적을 계산합니다.

```math
V_i=2\pi r_i^3/3, V_m=2\pi(r_o^3-r_i^3)/3
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `innerRadius` | 길이 | m | 필수 |  |
| `outerRadius` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `innerVolume` | 체적 | m³ |
| `materialVolume` | 체적 | m³ |

**가정**

- 내외 표면은 동심이며 내반경은 외반경 이하입니다.
- 동일한 적도 절단면의 반구이며 플랜지와 노즐은 제외합니다.

**적용 조건**

- 적도면을 공유하는 동심 반구

**한계**

- 플랜지와 노즐은 제외함

**근거**

- NASA 구 체적의 절반과 동심 면 사이 체적의 차로 유도함.
- `SRC-NASA-VOLUME-01`: https://www.grc.nasa.gov/www/k-12/BGP/volume.html, 구 체적; 반구 및 셸은 유도값
- 기준 테스트: `nasa-hemisphere-shell-volumes`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "geometry.concentric-hemisphere-volumes.v1",
  "inputs": {
    "innerRadius": "? mm",
    "outerRadius": "? mm"
  }
}
```

</details>

<a id="geometryconcentric-sphere-volumesv1"></a>
### 동심 구 내용적과 껍질 체적 (Concentric sphere inner volume and shell volume)

`geometry.concentric-sphere-volumes.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

동심 구의 내부와 구형 쉘 재료 체적을 계산합니다.

```math
V_i=4\pi r_i^3/3, V_m=4\pi(r_o^3-r_i^3)/3
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `innerRadius` | 길이 | m | 필수 |  |
| `outerRadius` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `innerVolume` | 체적 | m³ |
| `materialVolume` | 체적 | m³ |

**가정**

- 내외 표면은 동심이며 내반경은 외반경 이하입니다.
- 노즐, 개구 및 성형 편차는 제외합니다.

**적용 조건**

- 동심 구면

**한계**

- 개구부와 노즐은 제외함

**근거**

- NASA 구 체적; 셸 체적은 두 구 체적의 차.
- `SRC-NASA-VOLUME-01`: https://www.grc.nasa.gov/www/k-12/BGP/volume.html, 구 체적; 셸은 차감으로 구함
- 기준 테스트: `nasa-sphere-shell-volumes`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "geometry.concentric-sphere-volumes.v1",
  "inputs": {
    "innerRadius": "? mm",
    "outerRadius": "? mm"
  }
}
```

</details>

<a id="geometryright-circular-cone-volumev1"></a>
### 직원뿔 체적 (Right circular cone volume)

`geometry.right-circular-cone-volume.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

단일 직원뿔의 반지름과 높이로 체적을 계산합니다.

```math
V=\pi r^2h/3
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `radius` | 길이 | m | 필수 |  |
| `height` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `volume` | 체적 | m³ |

**가정**

- 반지름과 높이는 음이 아닌 길이이며 동일한 기준 단위로 변환됩니다.
- 하나의 원형 밑면과 그 중심 위 꼭짓점을 가진 직원뿔입니다.

**적용 조건**

- 단일 직원뿔

**한계**

- 원뿔대나 부착 부품은 포함하지 않음

**근거**

- 직경을 반경의 2배로 표현한 NASA 원뿔 체적.
- `SRC-NASA-VOLUME-01`: https://www.grc.nasa.gov/www/k-12/BGP/volume.html, 원뿔 체적 (d=2r)
- 기준 테스트: `nasa-cone-volume`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "geometry.right-circular-cone-volume.v1",
  "inputs": {
    "radius": "? mm",
    "height": "? mm"
  }
}
```

</details>
