# 단면 성질

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../section.md)

- [원형 중공(파이프) 단면 성질](#sectionhollow-roundv1)
- [직사각형 단면 성질](#sectionrectanglev1)
- [각관(사각 중공) 단면 성질](#sectionrectangular-tubev1)
- [원형 단면 성질](#sectionsolid-roundv1)

<a id="sectionhollow-roundv1"></a>
### 원형 중공(파이프) 단면 성질 (Hollow round section properties)

`section.hollow-round.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

원형관이나 중공축의 면적, 단면 2차모멘트, 단면계수, 극단면 2차모멘트, 극단면계수와 회전반경을 계산합니다.

```math
A=\frac{\pi(D^2-d^2)}{4},\quad I=\frac{\pi(D^4-d^4)}{64},\quad Z=\frac{2I}{D},\quad J=2I,\quad Z_p=\frac{2J}{D},\quad r=\sqrt{\frac{I}{A}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `outerDiameter` | 길이 | m | 필수 |  |
| `innerDiameter` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `area` | 면적 | m² |
| `secondMoment` | 단면 2차 모멘트 | m⁴ |
| `sectionModulus` | sectionModulus | m³(section) |
| `polarMoment` | 단면 2차 모멘트 | m⁴ |
| `polarSectionModulus` | sectionModulus | m³(section) |
| `radiusOfGyration` | 길이 | m |

**가정**

- 동심 구멍과 일정한 두께를 가정합니다. 배관은 호칭 치수가 아니라 실제 외경과 두께를 쓰십시오.
- innerDiameter를 0으로 두면 속이 찬 원형 단면이 되며, section.solid-round.v1과 같은 결과입니다.

**적용 조건**

- 직각 모서리와 일정한 두께의 이상화된 형상

**한계**

- 모서리 반경, 홈, 구멍은 포함하지 않음

**근거**

- 직사각형과 원의 닫힌 적분식으로 단면 2차모멘트를 구하고, 단면계수는 I를 최외단 거리로 나눈 값입니다.
- `SRC-MIT-1620-HO4A-01`: https://ocw.mit.edu/courses/16-20-structural-mechanics-fall-2002/83f69483e98fe5da25aec1ce707d6efa_ho4a.pdf, 1쪽, 직사각형·원형 단면의 단면 2차모멘트
- `SRC-UW-TORSION-01`: https://faculty.washington.edu/gmiller/WebMoM/MoMpdf/TorsionI.pdf, 14·16쪽, 중실·중공 원의 극단면 2차모멘트
- 기준 테스트: `test_round_sections`, `test_hollow_round_with_zero_bore_is_the_solid_section`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "section.hollow-round.v1",
  "inputs": {
    "outerDiameter": "? mm",
    "innerDiameter": "? mm"
  }
}
```

</details>

<a id="sectionrectanglev1"></a>
### 직사각형 단면 성질 (Solid rectangular section properties)

`section.rectangle.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

직사각형 단면의 면적, 두 도심축에 대한 단면 2차모멘트·단면계수와 최소 회전반경을 계산합니다.

```math
A=bh,\quad I=\frac{bh^3}{12},\quad Z=\frac{bh^2}{6},\quad I_{\mathrm{weak}}=\frac{hb^3}{12},\quad r_{\min}=\sqrt{\frac{I_{\min}}{A}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `width` | 길이 | m | 필수 |  |
| `height` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `area` | 면적 | m² |
| `secondMoment` | 단면 2차 모멘트 | m⁴ |
| `sectionModulus` | sectionModulus | m³(section) |
| `secondMomentWeak` | 단면 2차 모멘트 | m⁴ |
| `sectionModulusWeak` | sectionModulus | m³(section) |
| `minimumRadiusOfGyration` | 길이 | m |

**가정**

- height h는 굽힘 하중 방향의 높이입니다. secondMoment와 sectionModulus는 폭 b에 평행한 축에 대한 값입니다.
- 기둥 좌굴은 약축에 대해 일어나므로 minimumRadiusOfGyration을 쓰십시오.

**적용 조건**

- 직각 모서리와 일정한 두께의 이상화된 형상

**한계**

- 모서리 반경, 홈, 구멍은 포함하지 않음

**근거**

- 직사각형과 원의 닫힌 적분식으로 단면 2차모멘트를 구하고, 단면계수는 I를 최외단 거리로 나눈 값입니다.
- `SRC-MIT-1620-HO4A-01`: https://ocw.mit.edu/courses/16-20-structural-mechanics-fall-2002/83f69483e98fe5da25aec1ce707d6efa_ho4a.pdf, 1쪽, 직사각형·원형 단면의 단면 2차모멘트
- `SRC-UW-TORSION-01`: https://faculty.washington.edu/gmiller/WebMoM/MoMpdf/TorsionI.pdf, 14·16쪽, 중실·중공 원의 극단면 2차모멘트
- 기준 테스트: `test_rectangle_strong_and_weak_axes`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "section.rectangle.v1",
  "inputs": {
    "width": "? mm",
    "height": "? mm"
  }
}
```

</details>

<a id="sectionrectangular-tubev1"></a>
### 각관(사각 중공) 단면 성질 (Rectangular or square hollow section properties)

`section.rectangular-tube.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

두께가 일정한 직사각·정사각 각관의 면적, 두 축에 대한 단면 2차모멘트·단면계수와 최소 회전반경을 계산합니다.

```math
A=BH-(B-2t)(H-2t),\quad I=\frac{BH^3-(B-2t)(H-2t)^3}{12},\quad Z=\frac{2I}{H},\quad r_{\min}=\sqrt{\frac{I_{\min}}{A}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `outerWidth` | 길이 | m | 필수 |  |
| `outerHeight` | 길이 | m | 필수 |  |
| `wallThickness` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `area` | 면적 | m² |
| `secondMoment` | 단면 2차 모멘트 | m⁴ |
| `sectionModulus` | sectionModulus | m³(section) |
| `secondMomentWeak` | 단면 2차 모멘트 | m⁴ |
| `sectionModulusWeak` | sectionModulus | m³(section) |
| `minimumRadiusOfGyration` | 길이 | m |

**가정**

- 모서리는 직각으로 가정합니다. 압연·압출 각관은 모서리 반경 때문에 I가 몇 % 작으므로 카탈로그 값이 있으면 그 값을 쓰십시오.
- outerHeight H는 굽힘 하중 방향의 높이입니다. secondMoment는 outerWidth에 평행한 축에 대한 값입니다.
- 홈이 있는 알루미늄 압출 프로파일(T슬롯 프레임)은 각관이 아닙니다. I는 프로파일 카탈로그 값을 쓰십시오.

**적용 조건**

- 직각 모서리와 일정한 두께의 이상화된 형상

**한계**

- 모서리 반경, 홈, 구멍은 포함하지 않음

**근거**

- 바깥 직사각형의 단면 2차모멘트에서 안쪽 것을 뺀 값이며, 단면계수는 I를 바깥 높이의 절반으로 나눈 값입니다.
- `SRC-MIT-1620-HO4A-01`: https://ocw.mit.edu/courses/16-20-structural-mechanics-fall-2002/83f69483e98fe5da25aec1ce707d6efa_ho4a.pdf, 1쪽, 직사각형·원형 단면의 단면 2차모멘트
- `SRC-UW-TORSION-01`: https://faculty.washington.edu/gmiller/WebMoM/MoMpdf/TorsionI.pdf, 14·16쪽, 중실·중공 원의 극단면 2차모멘트
- 기준 테스트: `test_square_tube_130x130x4`, `test_gantry_frame_chain`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "section.rectangular-tube.v1",
  "inputs": {
    "outerWidth": "? mm",
    "outerHeight": "? mm",
    "wallThickness": "? mm"
  }
}
```

</details>

<a id="sectionsolid-roundv1"></a>
### 원형 단면 성질 (Solid round section properties)

`section.solid-round.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

환봉이나 중실축의 면적, 단면 2차모멘트, 단면계수, 극단면 2차모멘트, 극단면계수와 회전반경을 계산합니다.

```math
A=\frac{\pi d^2}{4},\quad I=\frac{\pi d^4}{64},\quad Z=\frac{\pi d^3}{32},\quad J=\frac{\pi d^4}{32},\quad Z_p=\frac{\pi d^3}{16},\quad r=\frac{d}{4}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `diameter` | 길이 | m | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `area` | 면적 | m² |
| `secondMoment` | 단면 2차 모멘트 | m⁴ |
| `sectionModulus` | sectionModulus | m³(section) |
| `polarMoment` | 단면 2차 모멘트 | m⁴ |
| `polarSectionModulus` | sectionModulus | m³(section) |
| `radiusOfGyration` | 길이 | m |

**가정**

- 굽힘에는 secondMoment와 sectionModulus를, 비틀림에는 polarMoment와 polarSectionModulus를 씁니다.
- 키홈이나 D컷은 이 값을 줄입니다. 그 위치에서는 순단면을 쓰십시오.

**적용 조건**

- 직각 모서리와 일정한 두께의 이상화된 형상

**한계**

- 모서리 반경, 홈, 구멍은 포함하지 않음

**근거**

- 직사각형과 원의 닫힌 적분식으로 단면 2차모멘트를 구하고, 단면계수는 I를 최외단 거리로 나눈 값입니다.
- `SRC-MIT-1620-HO4A-01`: https://ocw.mit.edu/courses/16-20-structural-mechanics-fall-2002/83f69483e98fe5da25aec1ce707d6efa_ho4a.pdf, 1쪽, 직사각형·원형 단면의 단면 2차모멘트
- `SRC-UW-TORSION-01`: https://faculty.washington.edu/gmiller/WebMoM/MoMpdf/TorsionI.pdf, 14·16쪽, 중실·중공 원의 극단면 2차모멘트
- 기준 테스트: `test_round_sections`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "section.solid-round.v1",
  "inputs": {
    "diameter": "? mm"
  }
}
```

</details>
