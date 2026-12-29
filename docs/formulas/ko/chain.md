# 롤러 체인

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../chain.md)

- [체인 링크 수에서 축간거리](#chaincentre-distance-from-linksv1)
- [롤러 체인 전동 기하: 스프로킷 피치원·링크 수·체인 속도](#chaindrive-geometryv1)
- [체인 작용 하중과 안전율](#chainworking-load-safetyv1)

<a id="chaincentre-distance-from-linksv1"></a>
### 체인 링크 수에서 축간거리 (Chain centre distance from the number of links)

`chain.centre-distance-from-links.v1` · 선정용 · **golden_tested** (기준 예제로 시험함)

두 스프로킷에 걸린 롤러 체인에서 고른 정수 링크 수에 대한 이론 축간거리를 체인 길이, 작은 스프로킷 감김각과 함께 구한다.

```math
x=\frac p4\left[K-\frac{T_1+T_2}{2}+\sqrt{\left(K-\frac{T_1+T_2}{2}\right)^2-8\left(\frac{T_2-T_1}{2\pi}\right)^2}\right]
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `chainPitch` | 길이 | m | 필수 |  |
| `smallSprocketTeeth` | 개수 | – | 필수 |  |
| `largeSprocketTeeth` | 개수 | – | 필수 |  |
| `chainLinks` | 개수 | – | 필수 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `centreDistance` | 길이 | m |
| `centreDistanceInPitches` | 비율 | – |
| `chainLength` | 길이 | m |
| `smallWrapAngle` | 각도 | rad |

**가정**

- chainLinks K는 짝수여야 한다. 홀수이면 체인을 약하게 하는 오프셋 링크가 필요하다.
- 결과는 체인을 팽팽히 당긴 상태의 거리이다. 처짐을 위해 약 2–5 mm 줄이거나 축간거리를 조정할 수 있게 한다. 보통 범위는 피치의 30–50배이다.
- 작은 스프로킷 감김각을 120° 이상으로 유지한다. 정방향 계산에는 chain.drive-geometry.v1을 쓴다.

**적용 조건**

- 한 평면 위 두 스프로킷에 걸린 롤러 체인

**한계**

- 팽팽한 상태의 거리를 주며 처짐 여유는 설계자가 정함

**근거**

- 링크 수 식의 닫힌 역식이며, Khurmi 예제 21.1의 축간거리와 링크 수로 왕복 계산해 확인했다.
- `SRC-KHURMI-CHAIN-01`: R. S. Khurmi and J. K. Gupta, A Textbook of Machine Design, S. Chand, ch. 21 Chain Drives, 762쪽, 21.6절
- `SRC-KHURMI-CHAIN-01`: R. S. Khurmi and J. K. Gupta, A Textbook of Machine Design, S. Chand, ch. 21 Chain Drives, 772-774쪽, 예제 21.1
- 기준 테스트: `test_chain_centre_distance_round_trip`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "chain.centre-distance-from-links.v1",
  "inputs": {
    "chainPitch": "? mm",
    "smallSprocketTeeth": "?",
    "largeSprocketTeeth": "?",
    "chainLinks": "?"
  }
}
```

</details>

<a id="chaindrive-geometryv1"></a>
### 롤러 체인 전동 기하: 스프로킷 피치원·링크 수·체인 속도 (Roller chain drive geometry: sprocket pitch diameters, links and chain speed)

`chain.drive-geometry.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

체인 피치와 잇수로 스프로킷 피치원 지름을 구하고, 축간거리에 대한 링크 수(와 가장 가까운 짝수), 체인 길이, 속도비, 평균 체인 속도, 작은 스프로킷의 현(다각형) 효과에 의한 속도 변동을 구한다.

```math
d=\frac{p}{\sin(180^\circ/T)},\quad K=\frac{T_1+T_2}{2}+\frac{2x}{p}+\left(\frac{T_2-T_1}{2\pi}\right)^2\frac{p}{x},\quad v=T_1\,p\,n_1,\quad \frac{v_{\max}-v_{\min}}{v_{\max}}=1-\cos\frac{180^\circ}{T_1}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `chainPitch` | 길이 | m | 필수 |  |
| `smallSprocketTeeth` | 개수 | – | 필수 |  |
| `largeSprocketTeeth` | 개수 | – | 선택 |  |
| `centreDistance` | 길이 | m | 선택 |  |
| `smallSprocketSpeed` | 각속도 | rad/s | 선택 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `smallPitchDiameter` | 길이 | m |
| `largePitchDiameter` | 길이 | m |
| `chainLinks` | 개수 | – |
| `chainLinksEven` | 개수 | – |
| `chainLength` | 길이 | m |
| `chainLinksEvenShorter` | 개수 | – |
| `centreDistanceShorter` | 길이 | m |
| `chainLinksEvenLonger` | 개수 | – |
| `centreDistanceLonger` | 길이 | m |
| `speedRatio` | 비율 | – |
| `largeSprocketSpeed` | 각속도 | rad/s |
| `chainMeanSpeed` | 속도 | m/s |
| `pitchLineSpeedMaximum` | 속도 | m/s |
| `chordalSpeedVariation` | 비율 | – |

**가정**

- chainPitch는 체인의 호칭 피치이다(예: ANSI 40 / ISO 08B는 12.7 mm, 60 / 12B는 19.05 mm). 잇수는 정수이다. 작은 스프로킷은 보통 속도에서 17잇수 이상, 고속에서 21잇수 이상을 쓴다.
- chainLinksEven은 오프셋 링크가 필요 없도록 K를 가장 가까운 짝수로 맞춘 값이다. 그 링크 수에 대한 정확한 축간거리는 chain.centre-distance-from-links.v1로 구하고, 처짐을 위해 약 2–5 mm 줄이거나 조정 여유를 둔다.
- chainMeanSpeed T1·p·n1은 평균 체인 속도이고, pitchLineSpeedMaximum π·d1·n1은 이 하나가 물리는 동안의 최대 속도이다. chain.working-load-safety.v1의 체인 장력에는 평균 속도를 쓴다.
- chordalSpeedVariation은 작은 스프로킷에서 최대 속도 대비 속도 저하율 (vmax − vmin)/vmax이다. 11잇수에서 약 4 %, 25잇수를 넘으면 1 % 미만이다.
- smallSprocketSpeed는 선택 입력입니다. 없으면 속도 결과(chainMeanSpeed, pitchLineSpeedMaximum, largeSprocketSpeed)는 빼고 보여 줍니다. 축간거리는 보통 30~50 피치입니다.
- 가장 가까운 짝수 링크 수 외에, K 바로 아래와 바로 위의 짝수 링크 수(chainLinksEvenShorter, chainLinksEvenLonger)와 각각의 체인을 팽팽히 걸었을 때 축간거리를 chain.centre-distance-from-links.v1과 같은 방식으로 함께 보여 줍니다. 맞는 쪽으로 축간거리를 옮길 수 있습니다. 두 스프로킷을 감을 수 없는 링크 수는 빼고 보여 줍니다.
- largeSprocketTeeth와 centreDistance는 선택 입력입니다. 작은 스프로킷과 체인 속도에는 둘 다 필요 없고, 속도비와 큰 스프로킷 값에는 largeSprocketTeeth가, 링크 수와 체인 길이에는 둘 다 필요합니다.

**적용 조건**

- 한 평면 위 두 스프로킷에 걸린 롤러 체인

**한계**

- 체인 처짐과 마모 늘음은 포함하지 않음

**근거**

- 현 피치로 스프로킷 피치원 지름을, 축간거리로 링크 수를 구하고 체인 속도와 현 효과 속도 저하를 계산하며, Khurmi 예제 21.1의 스프로킷 지름, 링크 수, 체인 길이, 피치원 속도와 11잇수에서의 4 % 속도 변동을 재현한다.
- `SRC-KHURMI-CHAIN-01`: R. S. Khurmi and J. K. Gupta, A Textbook of Machine Design, S. Chand, ch. 21 Chain Drives, 761쪽, 21.4절
- `SRC-KHURMI-CHAIN-01`: R. S. Khurmi and J. K. Gupta, A Textbook of Machine Design, S. Chand, ch. 21 Chain Drives, 762쪽, 21.5절과 21.6절
- `SRC-KHURMI-CHAIN-01`: R. S. Khurmi and J. K. Gupta, A Textbook of Machine Design, S. Chand, ch. 21 Chain Drives, 769-770쪽, 21.15절
- `SRC-KHURMI-CHAIN-01`: R. S. Khurmi and J. K. Gupta, A Textbook of Machine Design, S. Chand, ch. 21 Chain Drives, 772-774쪽, 예제 21.1
- 기준 테스트: `test_khurmi_chain_example_geometry`, `test_chordal_speed_variation`, `test_chain_links_give_both_even_counts_with_their_centre_distances`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "chain.drive-geometry.v1",
  "inputs": {
    "chainPitch": "? mm",
    "smallSprocketTeeth": "?",
    "largeSprocketTeeth": "?  (optional)",
    "centreDistance": "? mm  (optional)",
    "smallSprocketSpeed": "? rpm  (optional)"
  }
}
```

</details>

<a id="chainworking-load-safetyv1"></a>
### 체인 작용 하중과 안전율 (Chain working load and safety factor)

`chain.working-load-safety.v1` · 참고용 · **golden_tested** (기준 예제로 시험함)

전달 동력과 체인 속도로 체인 장력을 구해 사용 계수를 곱하고, 주어진 체인 정격(파단 또는 허용) 하중에 대한 안전율을 구한다.

```math
W=\frac{P}{v},\quad W_d=K_s\frac{P}{v},\quad n=\frac{W_B}{W_d}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `transmittedPower` | 동력 | W | 필수 |  |
| `chainSpeed` | 속도 | m/s | 필수 |  |
| `ratedLoad` | 힘 | N | 선택 |  |
| `serviceFactor` | 비율 | – | 선택; 기본값 1 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `chainPull` | 힘 | N |
| `designChainPull` | 힘 | N |
| `safetyFactor` | 비율 | – |

**가정**

- chainSpeed는 chain.drive-geometry.v1에서 구한 평균 체인 속도 T1·p·n1이다.
- ratedLoad는 체인 전체에 대한 카탈로그 정격(최소 파단 하중 또는 허용 사용 하중)이다. 다열 체인은 제조사의 다열 값을 쓰며, 이는 단열 값에 열 수를 곱한 것보다 작다.
- serviceFactor Ks(기본값 1)는 하중 충격, 윤활, 하루 운전 시간을 반영한다. Khurmi는 이를 하중·윤활·운전 시간 계수(각 0.8–1.5)의 곱으로 주므로 전체로는 약 0.8–3.4이다.
- Khurmi의 부시 롤러 체인 파단 하중 기준 최소 안전율은 스프로킷 회전수와 피치에 따라 커져서 50 rpm에서 약 7, 1000–2000 rpm에서 11–20이다. 이 표는 출처 예제처럼 serviceFactor 1로 구한 안전율과 비교하는 값이다. 체인 원심 장력, 마모 수명, 열당 카탈로그 전달 동력은 포함하지 않는다.
- ratedLoad는 선택 입력입니다. 없으면 chainPull과 designChainPull을 계산하고, 정격 하중이 필요한 safetyFactor는 빠집니다.

**적용 조건**

- 일정 속도로 운전하는 동력 전달용 롤러 체인

**한계**

- 원심 장력, 물림 충격, 마모 수명은 포함하지 않음
- 정격 하중과 사용 계수는 체인 제조사나 편람에서 가져옴

**근거**

- 체인 장력을 동력/체인 속도로 구하고 사용 계수를 곱해 정격 하중과 비교한다. Khurmi 예제 21.1로 확인했다: 15 kW, 7.96 m/s에서 1884 N, 안전율 31.3이 나오며, 책에 실린 1844 N과 32는 출처의 계산 실수이다.
- `SRC-KHURMI-CHAIN-01`: R. S. Khurmi and J. K. Gupta, A Textbook of Machine Design, S. Chand, ch. 21 Chain Drives, 767쪽, 표 21.2; 768쪽, 21.14절
- `SRC-KHURMI-CHAIN-01`: R. S. Khurmi and J. K. Gupta, A Textbook of Machine Design, S. Chand, ch. 21 Chain Drives, 772쪽, 21.18절, 단계 8과 9
- `SRC-KHURMI-CHAIN-01`: R. S. Khurmi and J. K. Gupta, A Textbook of Machine Design, S. Chand, ch. 21 Chain Drives, 772-774쪽, 예제 21.1
- 기준 테스트: `test_chain_pull_without_rating`, `test_chain_safety_with_rating`, `test_khurmi_chain_load_and_safety`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "chain.working-load-safety.v1",
  "inputs": {
    "transmittedPower": "? W",
    "chainSpeed": "? m/s",
    "ratedLoad": "? N  (optional)",
    "serviceFactor": "1  (optional; default 1)"
  }
}
```

</details>
