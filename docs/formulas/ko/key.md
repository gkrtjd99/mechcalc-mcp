# 키·핀

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../key.md)

- [평행 키 전단·면압 응력과 필요 길이](#keyparallel-key-stressv1)
- [핀의 단일·이중 전단과 면압](#keypin-shear-bearingv1)

<a id="keyparallel-key-stressv1"></a>
### 평행 키 전단·면압 응력과 필요 길이 (Parallel key shear and bearing stress, safety factors and minimum length)

`key.parallel-key-stress.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

축 토크로 평행키(정사각형 또는 직사각형 단면)의 전단응력과 측면 면압(압축 응력)을 구하고, 항복에 대한 안전율과 정한 설계 계수에 필요한 키 길이를 낸다.

```math
F=\frac{2T}{D},\quad \tau=\frac{F}{w l},\quad \sigma_c=\frac{F}{l\,h_c},\ h_c=\min(t_1,\,h-t_1)\ \text{or}\ h/2,\quad n_s=\frac{0.577 S_y}{\tau},\quad n_c=\frac{S_{y,c}}{\sigma_c},\quad l_{\min}=\max\!\left(\frac{F n}{0.577 S_y w},\ \frac{F n}{S_{y,c} h_c}\right)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `torque` | 토크 | N·m | 필수 |  |
| `shaftDiameter` | 길이 | m | 필수 |  |
| `keyWidth` | 길이 | m | 필수 |  |
| `keyHeight` | 길이 | m | 필수 |  |
| `keyLength` | 길이 | m | 필수 |  |
| `shaftKeywayDepth` | 길이 | m | 선택 |  |
| `hubKeywayDepth` | 길이 | m | 선택 |  |
| `keyYieldStrength` | 응력 | Pa | 선택 |  |
| `bearingYieldStrength` | 응력 | Pa | 선택; 기본값은 `keyYieldStrength`과 같음 |  |
| `designSafetyFactor` | 비율 | – | 선택; 기본값 1 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `shaftSurfaceForce` | 힘 | N |
| `keyShearStress` | 응력 | Pa |
| `bearingHeight` | 길이 | m |
| `keyBearingStress` | 응력 | Pa |
| `shearSafetyFactor` | 비율 | – |
| `bearingSafetyFactor` | 비율 | – |
| `governingSafetyFactor` | 비율 | – |
| `minimumLengthShear` | 길이 | m |
| `minimumLengthBearing` | 길이 | m |
| `minimumKeyLength` | 길이 | m |

**가정**

- 토크 전체가 키 하나를 지나며, 축 표면에서 F = 2T/D의 힘이 키 길이를 따라 고르게 분포한다고 본다. 키 두 개는 토크를 고르게 나누는 일이 드물므로 단순히 절반으로 나누지 않는다.
- 면압은 축 키홈에 묻힌 면(깊이 t1)과 그 위 허브 쪽 면(h − t1, 허브 키홈 깊이 t2 이하) 중 작은 쪽에 걸린다고 본다. 키 규격의 shaftKeywayDepth(와 hubKeywayDepth)를 lookup_standard에서 받아 넣는다. 넣지 않으면 키 높이의 절반 h/2를 쓰며, 허브 쪽이 더 얕은 경우(DIN 6885 키) 면압이 낮게 나온다. 키 모따기는 빼지 않는다. bearingYieldStrength는 기본으로 keyYieldStrength와 같으며, 허브나 축이 더 무른 재료이면 그 항복강도를 넣는다.
- 전단강도는 0.577·Sy(전단 변형 에너지설)로 잡는다. designSafetyFactor(기본값 1)로 최소 길이를 정하며, 하중에 맞게 고른다(충격을 모르면 예: 2~3).
- 키 길이는 허브 길이를 넘지 않게 하고, 대체로 1.5·D를 크게 넘지 않게 한다. 축 키홈의 응력 집중은 축에서 검토한다(fatigue.stress-concentration.v1).
- 정하중 또는 일정 토크에 적용한다. 반달키, 경사키, 머리붙이 경사키와 스플라인은 다루지 않는다.
- 강도 입력은 선택입니다. keyYieldStrength가 없으면 전단 안전율과 전단 기준 길이를 빼고, 두 강도가 모두 없으면 응력만 냅니다. governingSafetyFactor와 minimumKeyLength는 두 강도가 모두 있어야 나옵니다.

**적용 조건**

- 일정 토크를 받는 정사각형·직사각형 평행키

**한계**

- 키를 따라 응력이 균일하다고 가정함
- 피로와 키홈 응력 집중은 축에서 검토함

**근거**

- 토크에서 축 표면의 키 힘을 구하고, 키 폭에 걸친 전단과 축 키홈 깊이 t1과 그 위 부분 h − t1 중 작은 쪽의 면압을 계산한다(깊이를 주지 않으면 높이의 절반). Ssy = 0.577·Sy. Shigley 예제 7-6(설계 계수 2.80에서 키 길이 1.34 in)을 재현하며, 키홈 깊이를 준 경우는 손계산으로 확인했다.
- `SRC-SHIGLEY8-CH7-01`: https://highered.mheducation.com/sites/dl/free/0070668612/365766/chapter07.pdf, 379쪽, 정사각형·직사각형 키; 382-383쪽, 예제 7-6과 그림 7-19
- 기준 테스트: `test_key_example_7_6`, `test_key_bearing_without_depths_uses_half_height`, `test_key_bearing_uses_the_hub_side_above_the_shaft_keyway`, `test_key_bearing_from_the_hub_keyway_depth_alone`, `test_key_minimum_bearing_length_uses_the_contact_height`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "key.parallel-key-stress.v1",
  "inputs": {
    "torque": "? N·m",
    "shaftDiameter": "? mm",
    "keyWidth": "? mm",
    "keyHeight": "? mm",
    "keyLength": "? mm",
    "shaftKeywayDepth": "? mm  (optional)",
    "hubKeywayDepth": "? mm  (optional)",
    "keyYieldStrength": "? MPa  (optional)",
    "bearingYieldStrength": "? MPa  (optional; defaults to keyYieldStrength)",
    "designSafetyFactor": "1  (optional; default 1)"
  }
}
```

</details>

<a id="keypin-shear-bearingv1"></a>
### 핀의 단일·이중 전단과 면압 (Pin in single or double shear, with bearing on the eye or clevis)

`key.pin-shear-bearing.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

단일 전단 또는 이중 전단을 받는 가로핀, 클레비스 핀, 볼트의 직접 전단응력, 가장 얇은 하중 부재의 투영 면적에 대한 면압, 항복에 대한 안전율을 구한다.

```math
\tau=\frac{F}{m\,\pi d^2/4},\quad \sigma_b=\frac{F}{d\,t},\quad n_s=\frac{0.577 S_{y,\mathrm{pin}}}{\tau},\quad n_b=\frac{S_{y,b}}{\sigma_b}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `load` | 힘 | N | 필수 |  |
| `pinDiameter` | 길이 | m | 필수 |  |
| `shearPlanes` | 텍스트 | – | 필수 | `single`, `double` |
| `bearingThickness` | 길이 | m | 선택 |  |
| `pinYieldStrength` | 응력 | Pa | 선택 |  |
| `bearingYieldStrength` | 응력 | Pa | 선택; 기본값은 `pinYieldStrength`과 같음 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `shearArea` | 면적 | m² |
| `pinShearStress` | 응력 | Pa |
| `bearingStress` | 응력 | Pa |
| `shearSafetyFactor` | 비율 | – |
| `bearingSafetyFactor` | 비율 | – |
| `governingSafetyFactor` | 비율 | – |

**가정**

- 핀 단면 m개(단일 전단 m = 1, 이중 전단 m = 2)에 고르게 퍼지는 단순 직접 전단이다. 클레비스 간격이 넓을 때 중요한 핀 굽힘은 포함하지 않는다.
- bearingThickness t는 전체 하중을 면압으로 받는 총두께이다. 클레비스이면 아이 두께와 양쪽 포크판 두께 합 중 작은 값이다. 면압은 투영 면적 d·t에 대한 평균이다.
- bearingYieldStrength는 핀과 판 중 면압에 약한 쪽의 항복강도이며 기본값은 pinYieldStrength이다. 핀의 전단강도는 0.577·Sy이다.
- 전단을 받는 볼트는 원통부가 전단면에 있으면 원통부 지름을, 아니면 나사 골지름 단면적(joint.metric-thread-stress-area.v1)을 쓴다. 가장자리 찢김은 구멍을 가장자리에서 1.5·d 이상 떼어 피하며, 여기서는 검토하지 않는다.
- 여러 핀이 하중을 나누면 joint.single-shear-minimum-fasteners.v1을, 예압에 의한 마찰 체결은 joint.friction-slip-minimum-fasteners.v1을 본다.
- bearingThickness는 선택 입력이다. 없으면 핀 전단응력과 shearSafetyFactor만 돌려주고 bearingStress, bearingSafetyFactor, governingSafetyFactor는 뺀다. 같은 볼트 여러 개가 전단 하중을 나누어 받으면 joint.bolt-group-direct-shear.v1을 쓴다.
- 응력만 필요하면 pinYieldStrength는 선택 입력입니다. 없으면 shearSafetyFactor와 governingSafetyFactor가 빠지고, bearingSafetyFactor는 bearingYieldStrength를 준 경우에만 계산합니다.

**적용 조건**

- 전단을 받는 클레비스 핀, 가로핀, 다웰핀과 리머 볼트

**한계**

- 핀 굽힘과 가장자리 찢김은 검토하지 않음
- 전단면 사이의 하중 분담이 같다고 가정함

**근거**

- 전단 체결부의 볼트·리벳·핀과 같이, 하중을 받는 핀 단면의 단순 직접 전단과 투영 면적 d·t의 평균 면압을 구하며 전단강도는 0.577·Sy이다. 손계산으로 확인했다.
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 81쪽, 전단 체결부의 파손 형태
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 83쪽, 식 8-53
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 85-86쪽, 면압과 가장자리 거리
- `SRC-UFL-FASTENER-GUIDE-01`: https://web.mae.ufl.edu/designlab/Lab%20Assignments/Fastener%20Design%20Guide.pdf, 2쪽(PDF 4쪽), 단일 전단과 이중 전단
- `SRC-SHIGLEY8-CH7-01`: https://highered.mheducation.com/sites/dl/free/0070668612/365766/chapter07.pdf, 382쪽, 예제 7-6, Ssy = 0.577·Sy
- 기준 테스트: `test_pin_stresses_without_strength`, `test_pin_safety_with_strength`, `test_pin_double_shear_by_hand`, `test_pin_without_bearing_thickness`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "key.pin-shear-bearing.v1",
  "inputs": {
    "load": "? N",
    "pinDiameter": "? mm",
    "shearPlanes": "single | double",
    "bearingThickness": "? mm  (optional)",
    "pinYieldStrength": "? MPa  (optional)",
    "bearingYieldStrength": "? MPa  (optional; defaults to pinYieldStrength)"
  }
}
```

</details>
