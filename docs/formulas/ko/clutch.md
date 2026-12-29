# 클러치

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../clutch.md)

- [원추(콘) 클러치 전달 토크와 축방향 조작력](#clutchcone-torque-capacityv1)
- [원판(다판) 클러치 전달 토크와 조작력](#clutchdisc-torque-capacityv1)

<a id="clutchcone-torque-capacityv1"></a>
### 원추(콘) 클러치 전달 토크와 축방향 조작력 (Cone clutch torque capacity and axial actuating force)

`clutch.cone-torque-capacity.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

단일 원추(콘) 클러치나 원추 브레이크가 라이닝 최대 압력에서 전달할 수 있는 토크와 체결 상태를 유지하는 축방향 힘을 균일 마모 또는 균일 압력 가정으로 구합니다(Shigley).

```math
\text{wear: }F=\frac{\pi p_a d}{2}(D-d),\ T=\frac{\pi f p_a d}{8\sin\alpha}(D^2-d^2);\quad\text{pressure: }F=\frac{\pi p_a}{4}(D^2-d^2),\ T=\frac{\pi f p_a}{12\sin\alpha}(D^3-d^3)
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `outerDiameter` | 길이 | m | 필수 |  |
| `innerDiameter` | 길이 | m | 필수 |  |
| `coneHalfAngle` | 각도 | rad | 필수 |  |
| `frictionCoefficient` | 비율 | – | 필수 |  |
| `maximumPressure` | 응력 | Pa | 선택 |  |
| `axialForce` | 힘 | N | 선택 |  |
| `pressureModel` | 텍스트 | – | 선택; 기본값 uniform-wear | `uniform-wear`, `uniform-pressure` |
| `requiredTorque` | 토크 | N·m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `torqueCapacity` | 토크 | N·m |
| `actuatingForce` | 힘 | N |
| `coneFaceWidth` | 길이 | m |
| `requiredActuatingForce` | 힘 | N |
| `torqueSafetyFactor` | 비율 | – |
| `maximumPressureUsed` | 응력 | Pa |

**가정**

- D와 d는 원추 접촉면의 가장 큰 지름과 가장 작은 지름이고, α는 원추의 반꼭지각(접촉면과 축 사이 각)입니다. 원추 마찰면 하나를 다룹니다.
- 균일 마모(기본값, 길들여진 라이닝)는 최대 압력 maximumPressure가 작은 지름 쪽에 생기고, 균일 압력(새 라이닝)은 압력이 일정합니다. 균일 마모 쪽이 더 낮은 토크를 줍니다.
- actuatingForce는 원추가 토크를 전달하는 동안 maximumPressure로 물려 있게 하는 축방향 힘입니다. 미끄러지는 중에 원추를 밀어 넣을 때는 마찰이 접촉면 방향으로도 작용해 더 큰 힘이 필요한데, 이 체결력은 계산하지 않습니다. 원추각이 작으면 축방향 힘은 줄지만 분리가 어려워집니다.
- requiredTorque는 선택 입력입니다. 주면 그 토크에 필요한 축방향 힘과 용량 여유를 구합니다.
- maximumPressure 대신 콘을 물린 상태로 유지하는 축방향 힘 axialForce를 줄 수 있습니다. 선택한 압력 모델로 그 힘이 만드는 최대 압력을 maximumPressureUsed로 돌려주고(라이닝 허용 압력과 비교하세요), 토크도 그 압력에서 구합니다.
- 체결 시 흡수 에너지와 온도 상승은 포함하지 않으므로 brake.slip-energy-temperature-rise.v1로 확인합니다.

**적용 조건**

- 마찰 라이닝이 균일한 단일 원추 클러치 또는 원추 브레이크

**한계**

- 미끄러지는 중에 원추를 밀어 넣는 데 드는 추가 축방향 힘은 계산하지 않음
- 체결 발열은 포함하지 않음

**근거**

- 균일 마모와 균일 압력에 대한 Shigley의 원추 클러치 토크와 축방향 힘이며, 손계산 사례로 확인했습니다.
- `SRC-SHIGLEY-CH16-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_16_slides_m.pdf, 슬라이드 63-65, 식 16-44 ~ 16-49
- 기준 테스트: `test_cone_clutch_hand_worked`, `test_cone_clutch_from_axial_force`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "clutch.cone-torque-capacity.v1",
  "inputs": {
    "outerDiameter": "? mm",
    "innerDiameter": "? mm",
    "coneHalfAngle": "? rad",
    "frictionCoefficient": "?",
    "maximumPressure": "? MPa  (optional)",
    "axialForce": "? N  (optional)",
    "pressureModel": "uniform-wear  (optional; default uniform-wear)",
    "requiredTorque": "? N·m  (optional)"
  }
}
```

</details>

<a id="clutchdisc-torque-capacityv1"></a>
### 원판(다판) 클러치 전달 토크와 조작력 (Disc (plate) clutch torque capacity and actuating force)

`clutch.disc-torque-capacity.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

환형 원판 클러치·다판 클러치(또는 전면 접촉 디스크 브레이크)가 라이닝 최대 압력에서 전달할 수 있는 토크와 그때 필요한 축방향 체결력을 균일 마모 또는 균일 압력 가정으로 구합니다. 요구 토크를 주면 필요한 체결력과 마찰면 수도 구합니다.

```math
\text{wear: }F=\frac{\pi p_a d(D-d)}{2},\ R_f=\frac{D+d}{4};\quad\text{pressure: }F=\frac{\pi p_a(D^2-d^2)}{4},\ R_f=\frac{D^3-d^3}{3(D^2-d^2)};\quad T=N f F R_f
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `outerDiameter` | 길이 | m | 필수 |  |
| `innerDiameter` | 길이 | m | 필수 |  |
| `frictionCoefficient` | 비율 | – | 필수 |  |
| `maximumPressure` | 응력 | Pa | 선택 |  |
| `axialForce` | 힘 | N | 선택 |  |
| `frictionFaces` | 개수 | – | 선택; 기본값 2 |  |
| `pressureModel` | 텍스트 | – | 선택; 기본값 uniform-wear | `uniform-wear`, `uniform-pressure` |
| `requiredTorque` | 토크 | N·m | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `torqueCapacity` | 토크 | N·m |
| `actuatingForce` | 힘 | N |
| `frictionRadius` | 길이 | m |
| `torquePerFace` | 토크 | N·m |
| `requiredActuatingForce` | 힘 | N |
| `frictionFacesNeeded` | 비율 | – |
| `torqueSafetyFactor` | 비율 | – |
| `maximumPressureUsed` | 응력 | Pa |

**가정**

- 바깥지름 D, 안지름 d인 평평한 환형 마찰면입니다. 균일 마모(기본값, 길들여진 라이닝)에서는 압력이 안쪽 가장자리에서 가장 높고 maximumPressure가 그 최댓값이며, 균일 압력(새것, 강성 판)에서는 압력이 어디서나 같습니다. 균일 마모 쪽이 더 낮고 안전한 토크를 줍니다.
- 마찰면 수 N은 미끄러지는 접촉면의 수입니다. 플라이휠과 압력판 사이에 끼인 단판은 2, 구동판 n1장과 피동판 n2장으로 된 다판은 n1 + n2 − 1입니다. 체결력은 모든 마찰면에 똑같이 걸립니다.
- 라이닝 조합의 동마찰계수(건식 또는 습식)와 라이닝 허용 최대 압력을 씁니다. 균일 마모에서 D가 정해져 있으면 토크는 d = 0.577·D 부근에서 가장 큽니다.
- requiredTorque는 선택 입력입니다. 주면 그 토크에 필요한 체결력, 최대 압력에서 필요한 마찰면 수(다음 정수로 올림), 용량 여유를 함께 구합니다.
- maximumPressure 대신 축방향 조작력(체결력) axialForce를 줄 수 있습니다. 선택한 압력 모델로 그 힘이 만드는 최대 압력을 maximumPressureUsed로 돌려주고(라이닝 허용 압력과 비교하세요), 토크도 그 압력에서 구합니다. 이때 frictionFacesNeeded는 그 힘을 기준으로 셉니다.
- 체결 시 흡수 에너지와 온도 상승은 포함하지 않으므로 brake.slip-energy-temperature-rise.v1로 확인합니다. 스플라인 마찰, 마모에 따른 스프링 힘 감소, 체결 순간의 토크 피크도 포함하지 않습니다.

**적용 조건**

- 건식 또는 습식의 평평한 환형 마찰면, 단판 또는 다판
- 마찰면 형상이 같은 전면 접촉 디스크 브레이크

**한계**

- 캘리퍼 디스크 브레이크의 부분 패드는 다루지 않음
- 체결 발열, 스플라인 마찰, 마모에 따른 스프링 힘 감소는 포함하지 않음

**근거**

- 환형 마찰면에 대해 균일 마모와 균일 압력 가정으로 적분한 토크와 힘에 마찰면 수를 곱합니다. 출처의 예제 두 개(단판 자동차 클러치, 습식 다판 클러치)를 재현합니다.
- `SRC-NPTEL-IITM-MD2-CLUTCH-01`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/3_5.pdf, 6-8쪽, 균일 압력·균일 마모 토크와 힘; 10쪽, T = N·f·Fa·Rm
- `SRC-NPTEL-IITM-MD2-CLUTCH-ENERGY-01`: https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/3_6.pdf, 2-3쪽, 풀이 예제 1; 4-5쪽, 풀이 예제 2
- 기준 테스트: `test_disc_clutch_nptel_example_1`, `test_disc_clutch_nptel_example_2`, `test_disc_clutch_uniform_pressure`, `test_disc_clutch_from_axial_force`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "clutch.disc-torque-capacity.v1",
  "inputs": {
    "outerDiameter": "? mm",
    "innerDiameter": "? mm",
    "frictionCoefficient": "?",
    "maximumPressure": "? MPa  (optional)",
    "axialForce": "? N  (optional)",
    "frictionFaces": "2  (optional; default 2)",
    "pressureModel": "uniform-wear  (optional; default uniform-wear)",
    "requiredTorque": "? N·m  (optional)"
  }
}
```

</details>
