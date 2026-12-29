# 용접

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../weld.md)

- [필릿 용접의 목두께 전단응력](#weldfillet-direct-shearv1)
- [편심 하중을 받는 필릿 용접군의 최대 전단응력](#weldfillet-group-torsionv1)

<a id="weldfillet-direct-shearv1"></a>
### 필릿 용접의 목두께 전단응력 (Fillet weld throat shear stress under a direct load)

`weld.fillet-direct-shear.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

도심을 지나는 하중을 받는 등각장 필릿 용접의 목두께, 목 단면적, 평균 전단응력을 측면·전면 하중 모두에 대해 구하고, 허용 전단응력에 대한 안전율과 필요 용접 길이를 낸다.

```math
t=0.707\,h,\quad \tau=\frac{F}{0.707\,h\,L}=\frac{1.414\,F}{h\,L},\quad n=\frac{\tau_{\mathrm{allow}}}{\tau},\quad L_{\min}=\frac{F}{0.707\,h\,\tau_{\mathrm{allow}}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `load` | 힘 | N | 선택 |  |
| `legSize` | 길이 | m | 선택 |  |
| `throatThickness` | 길이 | m | 선택 |  |
| `weldLength` | 길이 | m | 필수 |  |
| `allowableShearStress` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `throatThickness` | 길이 | m |
| `throatArea` | 면적 | m² |
| `throatShearStress` | 응력 | Pa |
| `safetyFactor` | 비율 | – |
| `minimumWeldLength` | 길이 | m |

**가정**

- 등각장 45° 필릿이며 하중은 최소 목 단면의 전단으로 전달된다고 본다. 전면 필릿에서는 목 단면의 수직응력을 무시하므로 안전측 추정이 된다.
- weldLength L은 하중을 나누는 모든 비드의 유효 길이 합이며, 하중은 용접군 도심을 지난다. 면내 편심 하중에는 weld.fillet-group-torsion.v1을 쓴다.
- allowableShearStress는 용접 목 단면의 허용 전단응력이다. 예: AISC 규정의 용접봉 0.30·Sut, 또는 항복 기준 0.577·Sy를 정한 안전율로 나눈 값.
- 시작·끝 크레이터, 피로(용접 토의 응력 집중 계수), 용접부 옆 모재 검토는 포함하지 않는다.
- allowableShearStress는 선택입니다. 없으면 목두께 전단응력만 내고 safetyFactor와 minimumWeldLength는 뺍니다.
- 각장 legSize h와 목두께 throatThickness t 중 정확히 하나만 입력한다. legSize를 주면 등각장 45° 필릿으로 보고 t = 0.707·h로 계산한다. 부등각장, 다른 각도, 도면이나 규격의 설계 목두께는 throatThickness로 직접 입력한다.
- load는 선택 입력입니다. 없으면 throatThickness와 throatArea만 계산하고, 하중이 필요한 throatShearStress, safetyFactor, minimumWeldLength는 빠집니다.

**적용 조건**

- 용접군 도심을 지나는 하중을 받는 등각장 필릿 용접

**한계**

- 피로와 모재 강도는 검토하지 않음
- 전면 필릿의 목 단면 수직응력은 무시함

**근거**

- 하중 전체를 최소 목 단면 0.707·h·L의 전단으로 본다(Shigley 식 9-3). 전면 필릿에는 안전측이다. Shigley 예제 9-1의 1차 전단응력(1280 mm²에서 19.5 MPa)을 재현한다.
- `SRC-SHIGLEY-CH9-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_9_slides_m.pdf, PDF 16-17쪽, 식 9-3
- `SRC-SHIGLEY-CH9-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_9_slides_m.pdf, PDF 25쪽, 예제 9-1 (b)
- 기준 테스트: `test_fillet_throat_without_load`, `test_fillet_stress_with_load`, `test_fillet_direct_shear_example_9_1_primary`, `test_fillet_weld_from_throat_thickness`, `test_fillet_weld_needs_exactly_one_size`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "weld.fillet-direct-shear.v1",
  "inputs": {
    "load": "? N  (optional)",
    "legSize": "? mm  (optional)",
    "throatThickness": "? mm  (optional)",
    "weldLength": "? mm",
    "allowableShearStress": "? MPa  (optional)"
  }
}
```

</details>

<a id="weldfillet-group-torsionv1"></a>
### 편심 하중을 받는 필릿 용접군의 최대 전단응력 (Fillet weld group under an eccentric in-plane load (torsion))

`weld.fillet-group-torsion.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

편심된 면내 하중을 받는 필릿 용접군(평행선 두 줄, ㄷ자, 사각 둘레, 원 둘레)의 목 단면적, 극단면 2차 모멘트, 1차 전단 V/A와 2차 전단 M·r/J로부터 최대 합성 전단응력을 구한다.

```math
A=0.707\,h\,L,\quad J=0.707\,h\,J_u,\quad \tau'=\frac{V}{A},\quad \tau''=\frac{M r}{J},\ M=V e,\quad \tau_{\max}=\max\left|\vec{\tau}\,'+\vec{\tau}\,''\right|
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `weldPattern` | 텍스트 | – | 필수 | `two-parallel`, `channel`, `box`, `circle` |
| `shearLoad` | 힘 | N | 선택 |  |
| `legSize` | 길이 | m | 필수 |  |
| `width` | 길이 | m | 필수 |  |
| `depth` | 길이 | m | `weldPattern`가 `two-parallel`, `channel`, `box` 중 하나일 때만 |  |
| `eccentricity` | 길이 | m | 선택 |  |
| `loadSide` | 텍스트 | – | 선택; 기본값 web-side | `web-side`, `open-side` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `throatArea` | 면적 | m² |
| `centroidOffset` | 길이 | m |
| `polarMoment` | 단면 2차 모멘트 | m⁴ |
| `torsionalMoment` | 토크 | N·m |
| `primaryShearStress` | 응력 | Pa |
| `maximumSecondaryShearStress` | 응력 | Pa |
| `maximumShearStress` | 응력 | Pa |

**가정**

- 각장 h가 같은 용접선을 폭 1인 선으로 보고 표준 표의 Ju를 쓴다. two-parallel은 길이 depth인 두 선이 width만큼 떨어진 것, channel은 길이 depth인 웨브와 길이 width인 플랜지 두 개, box는 width × depth 직사각형 둘레, circle은 지름이 width인 원 둘레이다.
- 하중 V는 용접면 안에서 depth 방향 선과 나란히, 용접군 도심 G로부터 수직 거리 eccentricity에 작용한다. channel에서 loadSide는 하중선이 웨브 바깥(web-side, 기본값)인지 열린 플랜지 끝 바깥(open-side)인지를 나타내며, centroidOffset은 웨브에서 G까지 거리 x̄이다.
- 1차 전단은 균일하고 2차 전단은 G로부터의 거리에 비례한다. 합성 응력은 용접 끝단이나 모서리에서 가장 크므로 그곳에서 계산한다.
- maximumShearStress를 용접 허용 전단응력과 비교한다(weld.fillet-direct-shear.v1 참조). 용접군의 면외 굽힘은 다루지 않는다.
- shearLoad와 eccentricity는 함께 생략할 수 있습니다. 없으면 용접군의 throatArea, centroidOffset, polarMoment만 계산하고, 하중이 필요한 torsionalMoment와 전단 응력은 빠집니다.

**적용 조건**

- 면내 하중을 받는 등각장 필릿 용접군

**한계**

- 탄성 선용접 모델이며 소성 재분배는 포함하지 않음
- 용접군의 면외 굽힘은 다루지 않음

**근거**

- 용접선을 폭 1인 선으로 보고 Shigley 표 9-1(경우 2, 4, 5, 6)의 목 단면적과 단위 극단면 2차 모멘트로 J = 0.707·h·Ju를 구하며, 1차 전단 V/A와 2차 전단 M·r/J를 각 용접 끝단과 모서리에서 벡터 합성한다. Shigley 예제 9-1(τmax = 43.9 MPa)을 재현한다.
- `SRC-SHIGLEY-CH9-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_9_slides_m.pdf, PDF 18쪽, 1차 전단과 2차 전단
- `SRC-SHIGLEY-CH9-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_9_slides_m.pdf, PDF 20쪽, J = 0.707·h·Ju
- `SRC-SHIGLEY-CH9-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_9_slides_m.pdf, PDF 21-22쪽, 표 9-1
- `SRC-SHIGLEY-CH9-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_9_slides_m.pdf, PDF 23-29쪽, 예제 9-1
- 기준 테스트: `test_weld_group_geometry_without_load`, `test_weld_group_stresses_with_load`, `test_weld_group_torsion_example_9_1`, `test_weld_group_symmetric_patterns_by_hand`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "weld.fillet-group-torsion.v1",
  "inputs": {
    "weldPattern": "two-parallel | channel | box | circle",
    "shearLoad": "? N  (optional)",
    "legSize": "? mm",
    "width": "? mm",
    "depth": "? mm  (only when weldPattern is one of two-parallel, channel, box)",
    "eccentricity": "? mm  (optional)",
    "loadSide": "web-side  (optional; default web-side)"
  }
}
```

</details>
