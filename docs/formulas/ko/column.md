# 기둥·좌굴

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../column.md)

- [기둥 좌굴 임계하중 (오일러·존슨 자동 선택)](#columncritical-loadv1)
- [오일러 좌굴 임계하중](#columneuler-critical-loadv1)

<a id="columncritical-loadv1"></a>
### 기둥 좌굴 임계하중 (오일러·존슨 자동 선택) (Column critical load, Euler or Johnson by slenderness)

`column.critical-load.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

중심 압축 기둥의 좌굴 임계하중을 계산합니다. 세장한 기둥은 오일러식, 천이 세장비보다 짧은 기둥은 존슨 포물선식을 씁니다.

```math
\frac{KL}{r}\ge\left(\frac{KL}{r}\right)_t=\sqrt{\frac{2\pi^2E}{S_y}}:\ \sigma_{\mathrm{cr}}=\frac{\pi^2E}{(KL/r)^2};\quad \text{else}\ \sigma_{\mathrm{cr}}=S_y-\frac{1}{E}\left(\frac{S_y}{2\pi}\frac{KL}{r}\right)^2;\quad P_{\mathrm{cr}}=\sigma_{\mathrm{cr}}A
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `elasticModulus` | 응력 | Pa | 필수 |  |
| `yieldStrength` | 응력 | Pa | 필수 |  |
| `area` | 면적 | m² | 필수 |  |
| `secondMoment` | 단면 2차 모멘트 | m⁴ | 필수 |  |
| `length` | 길이 | m | 필수 |  |
| `effectiveLengthFactor` | 비율 | – | 필수 |  |
| `appliedLoad` | 힘 | N | 선택 |  |
| `requiredSafetyFactor` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `criticalLoad` | 힘 | N |
| `criticalStress` | 응력 | Pa |
| `slendernessRatio` | 비율 | – |
| `transitionSlenderness` | 비율 | – |
| `governingMethod` | 텍스트 | – |
| `candidateSafetyFactor` | 비율 | – |
| `candidateVerdict` | 텍스트 | – |

**가정**

- 곧고 균일 단면이며 중심에 하중을 받는 기둥입니다. I와 area는 같은 단면의 값이고, I는 좌굴축(보통 가장 약한 축)에 대한 값입니다.
- 유효길이계수 K, 이론값(설계 권장값): 핀–핀 1.0(1.0), 고정–자유 2.0(2.1), 고정–핀 0.7(0.8), 고정–고정 0.5(0.65). 실제 끝단 구속은 이상적이지 않은 경우가 많으므로 권장값을 쓰십시오.
- 결과는 안전율이 없는 이론 임계하중입니다. 초기 굽음과 하중 편심은 실제 내력을 낮춥니다.
- 얇은 벽(박판 관, 개단면)의 국부 좌굴은 검토하지 않습니다.
- appliedLoad는 생각해 둔 하중으로 기둥을 확인할 때 쓰는 선택 입력입니다. candidateSafetyFactor = Pcr/P(임계하중에 대한 안전율)를 내고, 그 값이 requiredSafetyFactor 이상이면 candidateVerdict 'sufficient', 아니면 'insufficient'로 표시합니다. requiredSafetyFactor 기본값 1은 하중이 이론 임계하중보다 작은지만 보며 여유는 없습니다.

**적용 조건**

- 연성 재료의 곧은 중심 압축 기둥

**한계**

- 안전율이나 저항계수는 적용하지 않음
- 얇은 벽의 국부 좌굴은 검토하지 않음

**근거**

- 세장비가 √(2π²E/Sy) 이상이면 오일러식, 그보다 작으면 존슨 포물선식을 쓰며, 두 곡선은 Sy/2에서 접합니다.
- `SRC-UW-ME354-01`: https://courses.washington.edu/me354a/chap10.pdf, 10.6쪽, 식 10.13·10.14 (존슨 포물선)
- `SRC-AISC-360-16-01`: https://enme.umd.edu/~ccfu/ref/a360-16-spec-and-commentary.pdf, 16.1-37쪽 (PDF 92쪽), 식 E3-4; 표 C-A-7.1
- 기준 테스트: `test_euler_johnson_switches_at_transition_slenderness`, `test_johnson_column_load_check`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "column.critical-load.v1",
  "inputs": {
    "elasticModulus": "? MPa",
    "yieldStrength": "? MPa",
    "area": "? m²",
    "secondMoment": "? m⁴",
    "length": "? mm",
    "effectiveLengthFactor": "?",
    "appliedLoad": "? N  (optional)",
    "requiredSafetyFactor": "?  (optional)"
  }
}
```

</details>

<a id="columneuler-critical-loadv1"></a>
### 오일러 좌굴 임계하중 (Euler critical buckling load)

`column.euler-critical-load.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

곧고 중심에 하중을 받는 기둥의 탄성 좌굴 임계하중을 주어진 유효길이계수로 계산합니다.

```math
P_{\mathrm{cr}}=\frac{\pi^2EI}{(KL)^2}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `elasticModulus` | 응력 | Pa | 필수 |  |
| `secondMoment` | 단면 2차 모멘트 | m⁴ | 필수 |  |
| `length` | 길이 | m | 필수 |  |
| `effectiveLengthFactor` | 비율 | – | 필수 |  |
| `appliedLoad` | 힘 | N | 선택 |  |
| `requiredSafetyFactor` | 비율 | – | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `criticalLoad` | 힘 | N |
| `effectiveLength` | 길이 | m |
| `candidateSafetyFactor` | 비율 | – |
| `candidateVerdict` | 텍스트 | – |

**가정**

- 곧고 균일 단면이며 중심에 하중을 받는 선형 탄성 기둥입니다. I는 좌굴이 일어나는 축(보통 가장 약한 축)에 대한 값입니다.
- 유효길이계수 K, 이론값(설계 권장값): 핀–핀 1.0(1.0), 고정–자유 2.0(2.1), 고정–핀 0.7(0.8), 고정–고정 0.5(0.65). 실제 끝단 구속은 이상적이지 않은 경우가 많으므로 권장값을 쓰십시오.
- 항복 전에 좌굴하는 세장한 기둥에만 유효합니다. 짧거나 중간 길이 기둥은 존슨식으로 전환하는 column.critical-load.v1을 쓰십시오.
- 결과는 안전율이 없는 이론 좌굴하중입니다. 초기 굽음과 하중 편심은 실제 내력을 낮춥니다.
- appliedLoad는 생각해 둔 하중으로 기둥을 확인할 때 쓰는 선택 입력입니다. candidateSafetyFactor = Pcr/P(임계하중에 대한 안전율)를 내고, 그 값이 requiredSafetyFactor 이상이면 candidateVerdict 'sufficient', 아니면 'insufficient'로 표시합니다. requiredSafetyFactor 기본값 1은 하중이 이론 임계하중보다 작은지만 보며 여유는 없습니다.

**적용 조건**

- 탄성 좌굴하는 세장하고 곧은 중심 압축 기둥

**한계**

- 안전율이나 저항계수는 적용하지 않음
- 짧은 기둥과 중간 길이 기둥의 강도를 과대평가함

**근거**

- 유효길이 K·L을 쓴 오일러 탄성 좌굴입니다.
- `SRC-AISC-360-16-01`: https://enme.umd.edu/~ccfu/ref/a360-16-spec-and-commentary.pdf, 16.1-37쪽 (PDF 92쪽), 식 E3-4
- `SRC-AISC-360-16-01`: https://enme.umd.edu/~ccfu/ref/a360-16-spec-and-commentary.pdf, 16.1-570쪽 (PDF 626쪽), 표 C-A-7.1 유효길이계수
- 기준 테스트: `test_euler_pinned_column`, `test_euler_column_load_check`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "column.euler-critical-load.v1",
  "inputs": {
    "elasticModulus": "? MPa",
    "secondMoment": "? m⁴",
    "length": "? mm",
    "effectiveLengthFactor": "?",
    "appliedLoad": "? N  (optional)",
    "requiredSafetyFactor": "?  (optional)"
  }
}
```

</details>
