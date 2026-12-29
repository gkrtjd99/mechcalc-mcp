# 이송 나사

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../screw.md)

- [운동용 나사 몸체·나사산 응력](#screwpower-screw-thread-stressesv1)
- [운동용 나사 올림·내림 토크와 효율](#screwpower-screw-torquev1)

<a id="screwpower-screw-thread-stressesv1"></a>
### 운동용 나사 몸체·나사산 응력 (Power screw body and thread-root stresses)

`screw.power-screw-thread-stresses.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

운동용 나사 골지름에서의 몸체 비틀림 전단응력과 축응력, 가장 큰 하중을 받는 물린 나사산의 면압과 뿌리 굽힘 응력, 나사산 뿌리에서의 폰 미세스 응력과 최대 전단응력을 구한다.

```math
\tau=\frac{16T}{\pi d_r^3},\quad \sigma_a=\mp\frac{4F}{\pi d_r^2},\quad \sigma_B=\frac{2\,sF}{\pi d_m p},\quad \sigma_b=\frac{6\,sF}{\pi d_r p},\quad \sigma'=\sqrt{\tfrac{(\sigma_b-\sigma_a)^2+\sigma_a^2+\sigma_b^2+6\tau^2}{2}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `axialLoad` | 힘 | N | 필수 |  |
| `bodyTorque` | 토크 | N·m | 필수 |  |
| `majorDiameter` | 길이 | m | 필수 |  |
| `pitch` | 길이 | m | 필수 |  |
| `firstThreadShare` | 비율 | – | 선택; 기본값 0.38 |  |
| `axialSense` | 텍스트 | – | 선택; 기본값 compression | `compression`, `tension` |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `rootDiameter` | 길이 | m |
| `meanDiameter` | 길이 | m |
| `bodyShearStress` | 응력 | Pa |
| `bodyAxialStress` | 응력 | Pa |
| `threadBearingStress` | 응력 | Pa |
| `threadRootBendingStress` | 응력 | Pa |
| `vonMisesStress` | 응력 | Pa |
| `maximumShearStress` | 응력 | Pa |

**가정**

- 나사산 높이와 뿌리 폭이 p/2인 사각나사 모델이며 dr = d − p, dm = d − p/2로 잡는다. 애크미 나사에도 무난한 추정값이 된다.
- 물린 나사산들은 하중을 고르게 나누지 않는다. 첫 나사산이 하중의 s배(기본값 0.38, 실험값)를 받으므로 너트 전체가 아니라 나사산 하나만 센다.
- bodyTorque는 너트와 구동점 사이 나사 몸체가 전달하는 토크이다. screw.power-screw-torque.v1의 올림 토크를 쓰고, 칼라가 반대쪽에 있으면 나사부 토크만 쓴다.
- axialSense는 몸체가 압축(잭, 기본값)인지 인장인지를 나타낸다. 압축과 인장성 뿌리 굽힘이 겹치는 경우가 더 가혹하다.
- 면압은 압축 크기를 양수로 나타낸다. 긴 나사의 압축 좌굴은 검토하지 않으므로 골지름으로 column.critical-load.v1을 쓴다.

**적용 조건**

- 물린 나사산이 6개 이상인 일체형 너트를 쓰는 사각·애크미 운동용 나사

**한계**

- 압축을 받는 나사의 좌굴은 검토하지 않음
- 하중 분담률 0.38은 실험 평균값임

**근거**

- 골지름에서의 몸체 비틀림과 축응력, 하중의 0.38을 받는 첫 물림 나사산의 면압과 외팔보 뿌리 굽힘을 나사산 뿌리의 3차원 응력 상태로 합성한다. Shigley 예제 8-1 (d)-(h)(σ' = 48.7 MPa, τmax = 27.3 MPa)를 재현한다.
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 21쪽, 첫 나사산의 하중 분담
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 26-29쪽, 예제 8-1 (d)-(h)
- `SRC-HU-SHIGLEY-CH8-NOTES-01`: https://eis.hu.edu.jo/acuploads/10526/CH%208.pdf, 5-6쪽, 운동용 나사의 몸체 응력과 나사산 응력
- 기준 테스트: `test_power_screw_example_8_1_stresses`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "screw.power-screw-thread-stresses.v1",
  "inputs": {
    "axialLoad": "? N",
    "bodyTorque": "? N·m",
    "majorDiameter": "? mm",
    "pitch": "? mm",
    "firstThreadShare": "0.38  (optional; default 0.38)",
    "axialSense": "compression  (optional; default compression)"
  }
}
```

</details>

<a id="screwpower-screw-torquev1"></a>
### 운동용 나사 올림·내림 토크와 효율 (Power screw raising and lowering torque, efficiency and self-locking)

`screw.power-screw-torque.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

사각·애크미·사다리꼴 운동용 나사로 축하중을 올리고 내리는 데 필요한 토크를 구한다. 스러스트 칼라 마찰을 선택적으로 포함하며, 전체 효율과 나사부만의 효율, 나사의 자립 여부도 함께 낸다.

```math
T_R=\frac{F d_m}{2}\,\frac{l+\pi f d_m\sec\alpha}{\pi d_m-f l\sec\alpha}+\frac{F f_c d_c}{2},\quad T_L=\frac{F d_m}{2}\,\frac{\pi f d_m\sec\alpha-l}{\pi d_m+f l\sec\alpha}+\frac{F f_c d_c}{2},\quad e=\frac{F l}{2\pi T_R},\quad d_m=d-\frac{p}{2},\ l=n p
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `axialLoad` | 힘 | N | 선택 |  |
| `majorDiameter` | 길이 | m | 필수 |  |
| `pitch` | 길이 | m | 필수 |  |
| `threadStarts` | 개수 | – | 선택; 기본값 1 |  |
| `threadAngle` | 각도 | rad | 선택; 기본값 0 rad |  |
| `threadFriction` | 비율 | – | 필수 |  |
| `collarFriction` | 비율 | – | 선택; 기본값 0 |  |
| `collarMeanDiameter` | 길이 | m | 선택; 기본값 0 m |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `meanDiameter` | 길이 | m |
| `rootDiameter` | 길이 | m |
| `lead` | 길이 | m |
| `leadAngle` | 각도 | rad |
| `threadRaisingTorque` | 토크 | N·m |
| `collarTorque` | 토크 | N·m |
| `raisingTorque` | 토크 | N·m |
| `threadLoweringTorque` | 토크 | N·m |
| `loweringTorque` | 토크 | N·m |
| `efficiency` | 비율 | – |
| `threadEfficiency` | 비율 | – |
| `selfLocking` | 텍스트 | – |

**가정**

- 미끄럼 마찰식 운동용 나사(사각·애크미·사다리꼴 나사)에 적용한다. 볼나사는 ballscrew.* 공식을 쓴다.
- 유효지름은 dm = d − p/2, 골지름은 d − p로 잡는다. 나사산 높이가 피치의 절반인 기본 사각·애크미 나사산에서 성립한다.
- threadAngle은 나사산 각 2α이다. 사각나사 0(기본값), 애크미 29°, ISO 미터 사다리꼴 나사 30°. 올릴 때와 내릴 때 모두 나사면 마찰이 sec α배 커진다.
- 칼라 토크 F·fc·dc/2는 스러스트 칼라를 평균 지름에 하중이 걸리는 미끄럼 와셔로 본 것이다. 칼라가 구름 스러스트 베어링으로 받쳐지면 collarFriction을 0으로 둔다.
- selfLocking은 나사부만으로 판정한다(나사부 내림 토크 > 0, 즉 f·sec α > tan λ). 칼라 마찰은 자립을 더 돕지만, 여유가 작은 나사는 진동으로 역회전할 수 있다.
- 마찰계수는 정상 미끄럼 값이며 시동 마찰은 이보다 크다. 여기서 구한 토크로 몸체와 나사산 응력을 볼 때는 screw.power-screw-thread-stresses.v1을 쓴다.
- axialLoad는 선택 입력입니다. 없으면 하중과 무관한 치수, efficiency, threadEfficiency, selfLocking을 계산하고, 하중이 필요한 올림·내림·칼라 토크는 빠집니다.

**적용 조건**

- 미끄럼 접촉 사각·애크미·사다리꼴 운동용 나사
- 정상 미끄럼 마찰, 평균 지름에 하중을 받는 스러스트 칼라

**한계**

- 시동 마찰, 윤활 상태 변화와 마모는 모델링하지 않음
- 자립 판정은 진동을 고려하지 않으며, 여유가 작은 나사는 진동으로 역회전할 수 있음

**근거**

- 나사산 한 줄을 펼친 경사면의 힘 평형으로 사각나사의 올림·내림 토크를 구하고, 나사산 각이 있으면 나사면 마찰항에 sec α를 곱하며 칼라 토크 F·fc·dc/2를 따로 더한다. Shigley 예제 8-1(TR = 26.18 N·m, TL = 9.77 N·m, e = 0.311)을 재현한다.
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 16-20쪽, 식 8-1, 8-2, 8-6, 자립 조건
- `SRC-SHIGLEY-CH8-SLIDES-01`: https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf, PDF 22-25쪽, 예제 8-1 (a)-(c)
- `SRC-HU-SHIGLEY-CH8-NOTES-01`: https://eis.hu.edu.jo/acuploads/10526/CH%208.pdf, 3-4쪽, 올림·내림 토크, 애크미 나사의 sec α, 칼라 토크
- `SRC-WIKIPEDIA-LEADSCREW-01`: https://en.wikipedia.org/wiki/Leadscrew, Mechanics 절의 Non-zero thread angle 항(sec α를 포함한 내림 토크)
- 기준 테스트: `test_power_screw_efficiency_without_load`, `test_power_screw_torque_with_load`, `test_power_screw_example_8_1_torque_and_efficiency`, `test_acme_thread_needs_more_torque_and_self_locking_flag`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "screw.power-screw-torque.v1",
  "inputs": {
    "axialLoad": "? N  (optional)",
    "majorDiameter": "? mm",
    "pitch": "? mm",
    "threadStarts": "1  (optional; default 1)",
    "threadAngle": "0 rad  (optional; default 0 rad)",
    "threadFriction": "?",
    "collarFriction": "0  (optional; default 0)",
    "collarMeanDiameter": "0 m  (optional; default 0 m)"
  }
}
```

</details>
