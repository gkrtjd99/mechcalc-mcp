# 조명

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../lighting.md)

- [광속법 조명 기구 수와 소비 전력](#lightinglumen-method-countv1)

<a id="lightinglumen-method-countv1"></a>
### 광속법 조명 기구 수와 소비 전력 (Luminaire count and power consumption by the lumen method)

`lighting.lumen-method-count.v1` · 참고용 · **golden_tested** (기준 예제로 시험함)

면적, 목표 평균 유지조도, 등기구 광속, 이용률과 유지율로 최소 정수 기구 수 및 연결 전력을 계산합니다.

```math
N=\left\lceil\frac{E_{\mathrm{target}}A}{\Phi_{\mathrm{luminaire}}UF\,MF}\right\rceil,\quad P=N P_{\mathrm{luminaire}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `area` | 면적 | m² | 필수 |  |
| `targetIlluminance` | 조도 | lx | 필수 |  |
| `luminaireFlux` | 광속 | lm | 필수 |  |
| `utilizationFactor` | 비율 | – | 필수 |  |
| `maintenanceFactor` | 비율 | – | 필수 |  |
| `luminairePower` | 동력 | W | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `luminaireCount` | 개수 | – |
| `connectedPower` | 동력 | W |
| `maintainedIlluminance` | 조도 | lx |

**가정**

- 목표는 작업면의 평균 유지조도이며 등기구가 균일하게 배치되고 같은 광도 특성을 갖는 광속법의 예비 추정입니다.
- 광속은 램프가 아닌 등기구 전체에서 방출되는 초기 광속이며 이용률은 이 등기구 광속에 대한 room utilization factor입니다. 램프 기준 CU를 그대로 혼용하지 않습니다.
- 이용률은 선택한 기구와 공간의 반사·배치 조건에 맞는 광도 자료에서 가져옵니다. 반사 조건에 따라 1을 넘는 이용률도 일률적으로 배제하지 않습니다.
- 유지율은 선택된 광속의 초기 값에 적용되며 이미 감가된 유지 광속을 넣을 경우 감가를 중복해서는 안 됩니다.
- 기구당 전력은 드라이버를 포함한 해당 운전 조건의 입력 전력입니다. 조광이나 배선·제어 손실은 별도로 반영해야 합니다.
- 균제도, 눈부심, 배광, 비상조명, 자연광·국부조명 및 배선·제어 손실은 평가하지 않습니다.
- luminairePower는 선택 입력입니다. 없으면 조명 기구 수와 조도를 계산하고 connectedPower는 빠집니다.

**적용 조건**

- 천장 조명기구가 균일 간격으로 배치되고, 직사각형 실내, 평평한 천장, 조명기구 한 종류인 경우의 평균 수평 유지조도
- 입력 광속은 조명기구 1대 전체 기준이며, 조명률은 같은 조명기구 광속 기준과 실제 실내 반사율·형상 데이터를 사용함
- 입력 조명기구 전력은 드라이버를 포함한 운전점 기준 기구 입력 전력이며, 조광·배전 손실은 추정하지 않음

**한계**

- 점 조도, 균제도, 눈부심, 주광·국부조명 기여분, 비상조명, 배광 분포는 계산하지 않음
- 제품·실내 표에서 조명률이나 보수율을 선정하지 않음
- 추정한 평균값만으로 조명 기준이나 시각적 쾌적성 적합 여부가 결정되지는 않음

**근거**

- DOE 광속법으로 조명기구 광속, 실내 조명률, 보수율, 면적에서 작업면 평균 수평조도를 추정하고, 최소 조명기구 수를 올림한 뒤 입력 조명기구 와트를 곱함.
- `SRC-LIGHTING-01`: DOE FEMP Energy Efficiency and Indoor Environmental Quality Assessment Guide, 인쇄본 p. 11/PDF p. 16, §2.8: 광속법 평균 수평조도, 조명기구 균일 간격 및 직사각형 실내 가정, 주광·국부조명 제외. https://www.energy.gov/sites/default/files/2024-05/femp-energy-efficiency-indoor-environmental-quality-assessment-guide.pdf
- `SRC-LIGHTING-02`: IES 정의 9.4.7: 실내 조명률은 작업면 광속을 조명기구 방출 광속으로 나눈 값이며, 주석에서 조명기구 광속과 램프 광속/CU를 구분함. https://ies.org/definitions/room-utilization-factor-utilance/
- 기준 테스트: `lighting-lumen-method-count`, `test_side_outputs_left_out_elsewhere`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "lighting.lumen-method-count.v1",
  "inputs": {
    "area": "? m²",
    "targetIlluminance": "? lx",
    "luminaireFlux": "? lm",
    "utilizationFactor": "?",
    "maintenanceFactor": "?",
    "luminairePower": "? W  (optional)"
  }
}
```

</details>
