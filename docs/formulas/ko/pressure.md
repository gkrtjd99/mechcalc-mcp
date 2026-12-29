# 압력용기

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../pressure.md)

- [게이지압과 주변압에서 절대압](#pressureabsolute-from-gaugev1)
- [ASME 2025 원통 쉘 원주응력 압력항](#pressureasme-2025-cylindrical-hoop-termv1)
- [ASME 2025 원통 쉘 길이응력 압력항](#pressureasme-2025-cylindrical-longitudinal-termv1)
- [ASME 2025 반구형 헤드 내부압력 유효 두께항](#pressureasme-2025-hemispherical-thickness-termv1)
- [ASME 2025 구형 쉘·반구형 헤드 압력항](#pressureasme-2025-spherical-or-hemispherical-termv1)
- [원뿔 및 너클 두 부위의 제한 압력 선택](#pressureconical-knuckle-limiting-pressurev1)
- [얇은 벽 압력용기 응력: 원통 원주·축방향, 구 (pD/2t)](#pressurethin-wall-stressv1)

<a id="pressureabsolute-from-gaugev1"></a>
### 게이지압과 주변압에서 절대압 (Absolute pressure from gauge and ambient pressure)

`pressure.absolute-from-gauge.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

```math
P_{\mathrm{abs}}=P_{\mathrm{gauge}}+P_{\mathrm{ambient}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `gaugePressure` | 압력 | Pa (gauge) | 필수 |  |
| `ambientAbsolutePressure` | 압력 | Pa (absolute) | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `absolutePressure` | 압력 | Pa (absolute) |

**가정**

- 게이지압은 입력한 주변 절대압을 기준으로 측정한 값입니다.
- 주변 절대압은 해당 측정 장소와 시간의 값이며 자동으로 표준 대기압을 가정하지 않습니다.
- 게이지압은 음수일 수 있지만 계산된 절대압은 0 이상이어야 합니다.

**적용 조건**

- 명시적으로 주어진 현지 주위 절대압을 기준으로 한 게이지압

**한계**

- 주위 압력을 표준 대기압으로부터 추정하지 않음
- 출력은 절대압이며 차압이 아님

**근거**

- DOE 압력 스케일상 게이지압, 대기압, 절대압 사이의 관계식.
- `SRC-DOE-PRESSURE-REFERENCE-01`: https://www.energy.gov/sites/default/files/2026-04/DOE-HDBK-1012-92_VOL1.pdf, HT-01 인쇄본 9–10쪽, 그림 2 및 식 (1-9)
- 기준 테스트: `doe-gauge-absolute-pressure`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pressure.absolute-from-gauge.v1",
  "inputs": {
    "gaugePressure": "? bar(g)",
    "ambientAbsolutePressure": "? kPa(a)"
  }
}
```

</details>

<a id="pressureasme-2025-cylindrical-hoop-termv1"></a>
### ASME 2025 원통 쉘 원주응력 압력항 (ASME 2025 cylindrical shell circumferential stress pressure term)

`pressure.asme-2025-cylindrical-hoop-term.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

ASME 2025판의 한 부위에 대한 내부 압력차 계산항입니다.

```math
P_c=\frac{SEt}{R+0.6t}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `allowableStress` | 응력 | Pa | 필수 |  |
| `jointOrLigamentEfficiency` | 비율 | – | 필수 |  |
| `insideRadius` | 길이 | m | 필수 |  |
| `effectiveThickness` | 길이 | m | 필수 |  |
| `conditionsConfirmed` | 참/거짓 | – | 선택; 기본값 false |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `pressureTerm` | 압력 | Pa (differential) |
| `conditionsCheck` | 판정 목록 | – |

**가정**

- ASME BPVC VIII-1 2025판의 내부압력에 대한 해당 부위 압력항입니다. 모든 하중 또는 전체 압력용기 설계·검사·운전 승인이 아닙니다.
- 허용응력은 해당 재질과 설계온도의 값이며 효율은 해당 이음과 개구 사이 리가먼트 효율 중 적용되는 더 작은 값입니다.
- 유효두께는 압력 저항에 사용할 두께로 부식·가공 등 적용 여유를 반영했습니다. 반경은 해당 부위의 내측 반경입니다.
- 전단, 노즐·개구, 외력, 외압, 접합부 상세, 다른 형상 및 해당 코드의 나머지 요건은 별도 검토합니다. 입력자는 적용 조건을 확인해야 합니다.
- 원통 쉘의 원주응력과 관련된 세로 이음 또는 개구 리가먼트의 효율을 사용합니다.
- conditionsConfirmed는 선택 입력이며 기본값은 false입니다. 결과는 어느 경우에도 계산되며, conditionsConfirmed가 true가 될 때까지 conditionsCheck가 다음 조건이 확인되지 않았다고 경고합니다: 형상·재질·설계 온도·유효 두께가 사용한 코드 조항의 대상이고, 그 조항의 다른 적용 조건도 충족합니다.

**적용 조건**

- 지정 온도에서 내압을 받는 원통 셸
- t/R <= 0.5 또는 P/(S E) <= 0.385; 적절한 길이 이음 효율 또는 리가먼트 효율 적용

**한계**

- 명시된 응력 항만 다루며, 다른 용기 부위, 하중, 코드 요구사항은 평가하지 않음
- 용기 설계 전체에 대한 승인이 아님

**근거**

- ASME BPVC VIII-1 2025 UG-27(c)(1) 원주 방향 응력 압력 항.
- `SRC-ASME-2025-UG27-01`: ASME BPVC Section VIII Division 1 (2025), UG-27(c)(1)
- 기준 테스트: `asme-2025-ug27-hoop-term`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pressure.asme-2025-cylindrical-hoop-term.v1",
  "inputs": {
    "allowableStress": "? MPa",
    "jointOrLigamentEfficiency": "?",
    "insideRadius": "? mm",
    "effectiveThickness": "? mm",
    "conditionsConfirmed": "false  (optional; default false)"
  }
}
```

</details>

<a id="pressureasme-2025-cylindrical-longitudinal-termv1"></a>
### ASME 2025 원통 쉘 길이응력 압력항 (ASME 2025 cylindrical shell longitudinal stress pressure term)

`pressure.asme-2025-cylindrical-longitudinal-term.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

ASME 2025판의 한 부위에 대한 내부 압력차 계산항입니다.

```math
P_l=\frac{2SEt}{R-0.4t}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `allowableStress` | 응력 | Pa | 필수 |  |
| `jointOrLigamentEfficiency` | 비율 | – | 필수 |  |
| `insideRadius` | 길이 | m | 필수 |  |
| `effectiveThickness` | 길이 | m | 필수 |  |
| `conditionsConfirmed` | 참/거짓 | – | 선택; 기본값 false |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `pressureTerm` | 압력 | Pa (differential) |
| `conditionsCheck` | 판정 목록 | – |

**가정**

- ASME BPVC VIII-1 2025판의 내부압력에 대한 해당 부위 압력항입니다. 모든 하중 또는 전체 압력용기 설계·검사·운전 승인이 아닙니다.
- 허용응력은 해당 재질과 설계온도의 값이며 효율은 해당 이음과 개구 사이 리가먼트 효율 중 적용되는 더 작은 값입니다.
- 유효두께는 압력 저항에 사용할 두께로 부식·가공 등 적용 여유를 반영했습니다. 반경은 해당 부위의 내측 반경입니다.
- 전단, 노즐·개구, 외력, 외압, 접합부 상세, 다른 형상 및 해당 코드의 나머지 요건은 별도 검토합니다. 입력자는 적용 조건을 확인해야 합니다.
- 원통 쉘의 길이응력과 관련된 원주 이음 또는 개구 리가먼트의 효율을 사용합니다. 원주응력 항도 별도 평가합니다.
- conditionsConfirmed는 선택 입력이며 기본값은 false입니다. 결과는 어느 경우에도 계산되며, conditionsConfirmed가 true가 될 때까지 conditionsCheck가 다음 조건이 확인되지 않았다고 경고합니다: 형상·재질·설계 온도·유효 두께가 사용한 코드 조항의 대상이고, 그 조항의 다른 적용 조건도 충족합니다.

**적용 조건**

- 지정 온도에서 내압을 받는 원통 셸
- t/R <= 0.5 또는 P/(S E) <= 1.25; 적절한 원주 이음 효율 또는 리가먼트 효율 적용

**한계**

- 명시된 응력 항만 다루며, 다른 용기 부위, 하중, 코드 요구사항은 평가하지 않음
- 용기 설계 전체에 대한 승인이 아님

**근거**

- ASME BPVC VIII-1 2025 UG-27(c)(2) 길이 방향 응력 압력 항.
- `SRC-ASME-2025-UG27-01`: ASME BPVC Section VIII Division 1 (2025), UG-27(c)(2)
- 기준 테스트: `asme-2025-ug27-longitudinal-term`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pressure.asme-2025-cylindrical-longitudinal-term.v1",
  "inputs": {
    "allowableStress": "? MPa",
    "jointOrLigamentEfficiency": "?",
    "insideRadius": "? mm",
    "effectiveThickness": "? mm",
    "conditionsConfirmed": "false  (optional; default false)"
  }
}
```

</details>

<a id="pressureasme-2025-hemispherical-thickness-termv1"></a>
### ASME 2025 반구형 헤드 내부압력 유효 두께항 (ASME 2025 hemispherical head internal pressure effective thickness term)

`pressure.asme-2025-hemispherical-thickness-term.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

반구형 헤드에 대한 내부압력 유효 두께의 한 항을 계산하며 전체 압력용기 적합성은 판정하지 않습니다.

```math
t=\frac{PR}{2SE-0.2P}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `internalPressureDifference` | 압력 | Pa (differential) | 필수 |  |
| `insideCrownRadius` | 길이 | m | 필수 |  |
| `allowableStress` | 응력 | Pa | 필수 |  |
| `jointOrLigamentEfficiency` | 비율 | – | 필수 |  |
| `conditionsConfirmed` | 참/거짓 | – | 선택; 기본값 false |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `effectiveThicknessTerm` | 길이 | m |
| `conditionsCheck` | 판정 목록 | – |

**가정**

- ASME BPVC VIII-1 2025판 UG-32(e)의 압력에 대해 오목한 반구형 헤드에서 내부 차압에 의한 두께 항만 계산합니다.
- R은 반구형 헤드의 내측 크라운 반경입니다. 구형 전체, 타원형·접시형 헤드와 다른 방향의 하중에 적용하지 않습니다.
- 허용응력은 설계온도와 재질에 해당하며 효율은 해당 이음 또는 개구 리가먼트 중 적용되는 작은 값입니다.
- 결과는 압력에 대한 최소 유효 두께 항입니다. 부식·마모 여유, 제조 최소두께, 기타 하중, 개구·접합·전단 및 다른 규정은 별도입니다.
- 두께 또는 압력의 조항별 적용 범위, 입력값의 의미와 판본, 해당 헤드의 조건을 확인해야 합니다. 전체 용기 설계·검사·운전의 승인을 뜻하지 않습니다.
- conditionsConfirmed는 선택 입력이며 기본값은 false입니다. 결과는 어느 경우에도 계산되며, conditionsConfirmed가 true가 될 때까지 conditionsCheck가 다음 조건이 확인되지 않았다고 경고합니다: 내압을 받는 반구형 헤드이고, 재료·허용응력·코드 판본·이음 효율·내압이 UG-32(e) 적용 대상입니다.

**적용 조건**

- 동일 설계 온도에서 오목면에 내부 차압을 받는 반구형 경판
- t/R <= 0.356 또는 P/(SE) <= 0.665; 적절한 이음 효율 또는 리가먼트 효율 적용

**한계**

- 내압 유효 두께 항만 다루며, 부식, 제작 최소 두께, 개구부, 기타 하중은 제외함
- 용기 설계 전체에 대한 승인이 아님

**근거**

- ASME BPVC VIII-1 2025 UG-32(e) 반구형 경판 내압 유효 두께 항.
- `SRC-ASME-2025-UG32-01`: ASME BPVC Section VIII Division 1 (2025), UG-32(e) 식 3
- 기준 테스트: `asme-2025-hemispherical-thickness-term`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pressure.asme-2025-hemispherical-thickness-term.v1",
  "inputs": {
    "internalPressureDifference": "? kPa(d)",
    "insideCrownRadius": "? mm",
    "allowableStress": "? MPa",
    "jointOrLigamentEfficiency": "?",
    "conditionsConfirmed": "false  (optional; default false)"
  }
}
```

</details>

<a id="pressureasme-2025-spherical-or-hemispherical-termv1"></a>
### ASME 2025 구형 쉘·반구형 헤드 압력항 (ASME 2025 spherical shell / hemispherical head pressure term)

`pressure.asme-2025-spherical-or-hemispherical-term.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

ASME 2025판의 한 부위에 대한 내부 압력차 계산항입니다.

```math
P_s=\frac{2SEt}{R+0.2t}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `allowableStress` | 응력 | Pa | 필수 |  |
| `jointOrLigamentEfficiency` | 비율 | – | 필수 |  |
| `insideRadius` | 길이 | m | 필수 |  |
| `effectiveThickness` | 길이 | m | 필수 |  |
| `componentShape` | 텍스트 | – | 필수 | `spherical_shell`, `hemispherical_head` |
| `conditionsConfirmed` | 참/거짓 | – | 선택; 기본값 false |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `pressureTerm` | 압력 | Pa (differential) |
| `conditionsCheck` | 판정 목록 | – |

**가정**

- ASME BPVC VIII-1 2025판의 내부압력에 대한 해당 부위 압력항입니다. 모든 하중 또는 전체 압력용기 설계·검사·운전 승인이 아닙니다.
- 허용응력은 해당 재질과 설계온도의 값이며 효율은 해당 이음과 개구 사이 리가먼트 효율 중 적용되는 더 작은 값입니다.
- 유효두께는 압력 저항에 사용할 두께로 부식·가공 등 적용 여유를 반영했습니다. 반경은 해당 부위의 내측 반경입니다.
- 전단, 노즐·개구, 외력, 외압, 접합부 상세, 다른 형상 및 해당 코드의 나머지 요건은 별도 검토합니다. 입력자는 적용 조건을 확인해야 합니다.
- 형상은 전체 구형 쉘 또는 압력에 대해 오목한 반구형 헤드만 지원합니다. 반구형 헤드의 반경은 내측 크라운 반경입니다.
- conditionsConfirmed는 선택 입력이며 기본값은 false입니다. 결과는 어느 경우에도 계산되며, conditionsConfirmed가 true가 될 때까지 conditionsCheck가 다음 조건이 확인되지 않았다고 경고합니다: 형상·재질·설계 온도·유효 두께가 사용한 코드 조항의 대상이고, 그 조항의 다른 적용 조건도 충족합니다.

**적용 조건**

- 지정 온도에서의 구형 셸 또는 오목면 가압 반구형 경판
- t/R <= 0.356 또는 P/(S E) <= 0.665; 반구 반경은 크라운 내반경임

**한계**

- 명시된 압력 항만 다루며, 다른 용기 부위, 하중, 코드 요구사항은 평가하지 않음
- 용기 설계 전체에 대한 승인이 아님

**근거**

- ASME BPVC VIII-1 2025 UG-27(d) 구형 또는 UG-32(e) 반구형 압력 항.
- `SRC-ASME-2025-UG27-01`: ASME BPVC Section VIII Division 1 (2025), UG-27(d)
- `SRC-ASME-2025-UG32-01`: ASME BPVC Section VIII Division 1 (2025), UG-32(e)
- 기준 테스트: `asme-2025-spherical-pressure-term`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pressure.asme-2025-spherical-or-hemispherical-term.v1",
  "inputs": {
    "allowableStress": "? MPa",
    "jointOrLigamentEfficiency": "?",
    "insideRadius": "? mm",
    "effectiveThickness": "? mm",
    "componentShape": "spherical_shell | hemispherical_head",
    "conditionsConfirmed": "false  (optional; default false)"
  }
}
```

</details>

<a id="pressureconical-knuckle-limiting-pressurev1"></a>
### 원뿔 및 너클 두 부위의 제한 압력 선택 (Limiting pressure selection for cone and knuckle sections)

`pressure.conical-knuckle-limiting-pressure.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

원뿔부와 너클부의 이미 계산된 허용 차압 중 작은 값을 선택합니다.

```math
P_{\mathrm{two\ parts}}=\min(P_{\mathrm{cone}},P_{\mathrm{knuckle}})
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `coneAllowablePressure` | 압력 | Pa (differential) | 필수 |  |
| `knuckleAllowablePressure` | 압력 | Pa (differential) | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `twoPartLimitingPressure` | 압력 | Pa (differential) |

**가정**

- 두 입력은 모두 차압이며 같은 압력 기준점과 지정 온도로 사전에 환산되어야 합니다. 이 계산은 기준점·온도가 같은지 검증하지 않습니다.
- 각 부위의 압력 한도는 별도 계산·검증된 값입니다. 입력된 두 부위의 제한만 동시에 고려합니다.
- 다른 부위, 부식·정수두, 작동 조건 및 적용 기준은 다루지 않으며 전체 용기 허용압력이나 설계 적합성 판단이 아닙니다.

**적용 조건**

- 입력 한계값은 동일한 차압 기준점과 온도를 사용함
- 두 한계값이 동시에 적용되어야 함

**한계**

- 주어진 두 한계값 중 산술적 선택만 수행함
- 다른 용기 부위 및 코드 전체 승인은 제외함

**근거**

- 독립적으로 구한 원추부와 너클부 차압 한계값 중 최솟값.
- `SRC-KTU-TORICONICAL-MAWP-01`: https://epubl.ktu.edu/object/elaba:16249312/16249312.pdf, PDF 53쪽 토리코니컬 경판 허용 압력 예제
- 기준 테스트: `ktu-two-part-pressure-minimum`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pressure.conical-knuckle-limiting-pressure.v1",
  "inputs": {
    "coneAllowablePressure": "? kPa(d)",
    "knuckleAllowablePressure": "? kPa(d)"
  }
}
```

</details>

<a id="pressurethin-wall-stressv1"></a>
### 얇은 벽 압력용기 응력: 원통 원주·축방향, 구 (pD/2t) (Thin-walled pressure vessel stresses: cylinder hoop and axial, sphere)

`pressure.thin-wall-stress.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

내압을 받는 얇은 벽 막힌 원통(원주 p·r/t, 축방향 p·r/2t)이나 구(p·r/2t)의 막응력을 구하고, 항복강도를 주면 큰 쪽 응력에 대한 항복 안전율도 냅니다.

```math
\sigma_\theta=\frac{pr}{t}=\frac{pD}{2t},\quad \sigma_z=\frac{pr}{2t}=\frac{pD}{4t},\quad \sigma_{\mathrm{sphere}}=\frac{pr}{2t}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `internalPressure` | 압력 | Pa (gauge) | 필수 |  |
| `meanDiameter` | 길이 | m | 선택 |  |
| `innerDiameter` | 길이 | m | 선택 |  |
| `wallThickness` | 길이 | m | 필수 |  |
| `shape` | 텍스트 | – | 선택; 기본값 cylinder | `cylinder`, `sphere` |
| `yieldStrength` | 응력 | Pa | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `hoopStress` | 응력 | Pa |
| `axialStress` | 응력 | Pa |
| `sphereStress` | 응력 | Pa |
| `radiusToThickness` | 비율 | – |
| `meanDiameterUsed` | 길이 | m |
| `yieldSafetyFactor` | 비율 | – |

**가정**

- 얇은 벽: 반지름이 두께보다 충분히 커서(r/t 10 이상) 벽 두께 방향 응력이 균일하고 반지름 방향 응력은 무시합니다. 확인할 수 있게 radiusToThickness를 함께 내며, 10 미만이면 두꺼운 벽(라메) 해석을 씁니다.
- meanDiameter는 벽 두께 중앙까지의 지름입니다. 안지름을 쓰면 응력이 조금 낮게 나옵니다.
- meanDiameter와 innerDiameter 중 정확히 하나를 주십시오. 내경을 주면 평균 지름은 Di + t이며 meanDiameterUsed로 돌려줍니다.
- internalPressure는 게이지 압력, 즉 바깥이 대기일 때 벽 양쪽의 압력차입니다. 외압과 좌굴은 다루지 않습니다.
- 축방향 응력은 양끝이 막혀 압력을 받는 경우입니다. 끝이 열린 배관에는 압력에 의한 축방향 응력이 없습니다.
- 막응력 추정이며 규격 계산이 아닙니다. 이음 효율, 부식 여유, ASME·EN 설계 규칙은 적용하지 않습니다(pressure.asme-2025-cylindrical-hoop-term.v1 참고).

**적용 조건**

- 내압을 받는 얇은 벽 막힌 원통과 구
- r/t 약 10 이상

**한계**

- 두꺼운 벽은 라메(Lamé) 해가 필요함
- 규격 계산이 아님: 이음 효율, 부식 여유, ASME/EN 규칙 미적용

**근거**

- 얇은 벽의 자유물체도 힘 평형: 구 p·r/2b, 막힌 원통 축방향 p·r/2b, 원주 p·r/b이며, r이 벽 두께 b보다 충분히 클 때 성립합니다.
- `SRC-MIT-311-PV-01`: https://web.mit.edu/course/3/3.11/www/modules/pv.pdf, 2-3쪽, 식 (1)-(3), 3쪽 얇은 벽 조건 r ≫ b
- 기준 테스트: `test_thin_wall_stress`, `test_thin_wall_stress_from_inner_diameter`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "pressure.thin-wall-stress.v1",
  "inputs": {
    "internalPressure": "? bar(g)",
    "meanDiameter": "? mm  (optional)",
    "innerDiameter": "? mm  (optional)",
    "wallThickness": "? mm",
    "shape": "cylinder  (optional; default cylinder)",
    "yieldStrength": "? MPa  (optional)"
  }
}
```

</details>
