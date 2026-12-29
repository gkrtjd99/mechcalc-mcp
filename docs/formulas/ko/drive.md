# 이송 구동

`python -m mechcalc.docs`로 공식 카탈로그에서 생성한 문서입니다. 직접 고치지 마세요.
[전체 공식](README.md) · [English](../drive.md)

- [회전수와 직선 이송 속도 (볼스크류·벨트·랙)](#drivelinear-feed-speedv1)

<a id="drivelinear-feed-speedv1"></a>
### 회전수와 직선 이송 속도 (볼스크류·벨트·랙) (Linear feed speed from rotational speed, and the speed needed for a feed)

`drive.linear-feed-speed.v1` · 선정용 · **source_verified** (인용한 출처와 식을 대조함)

볼스크류(리드), 풀리나 피니언(π·d), 타이밍 벨트나 랙(피치 × 잇수)의 회전당 이동량, 선택적 감속을 거친 모터 회전수에서의 직선 속도, 목표 직선 속도에 필요한 축과 모터 회전수를 구한다.

```math
s_{\mathrm{rev}}=P_h=\pi d=p\,z,\quad v=\frac{n_M}{i}\,s_{\mathrm{rev}},\quad n_M=\frac{v\,i}{s_{\mathrm{rev}}}
```

| 입력 | 물리량 | 단위 | 구분 | 허용값 |
|---|---|---|---|---|
| `lead` | 길이 | m | 선택 |  |
| `pitchDiameter` | 길이 | m | 선택 |  |
| `toothPitch` | 길이 | m | 선택 |  |
| `teeth` | 개수 | – | 선택 |  |
| `motorAngularSpeed` | 각속도 | rad/s | 선택 |  |
| `linearSpeed` | 속도 | m/s | 선택 |  |
| `reductionRatio` | 비율 | – | 선택; 기본값 1 |  |

| 출력 | 물리량 | 단위 |
|---|---|---|
| `travelPerRevolution` | 길이 | m |
| `travelPerMotorRevolution` | 길이 | m |
| `feedSpeed` | 속도 | m/s |
| `driveShaftSpeed` | 각속도 | rad/s |
| `motorSpeed` | 각속도 | rad/s |

**가정**

- 리드 lead Ph(볼스크류·리드스크류), 피치원 지름 pitchDiameter d(풀리·스프로킷·피니언, 평기어 피니언이면 d = 모듈 × 잇수), 이 피치 toothPitch p와 잇수 teeth z(타이밍 벨트 풀리, 또는 p = π × 모듈인 랙의 피니언) 중 정확히 하나만 입력한다.
- motorAngularSpeed와 linearSpeed 중 하나까지만 입력하면 다른 하나를 계산한다. 둘 다 없으면 travelPerRevolution과 travelPerMotorRevolution만 구한다. reductionRatio i(모터 회전수 ÷ 구동축 회전수)는 직결 구동인 1이 기본값이다.
- 구동계는 강체이고 미끄러지지 않는다고 본다. 벨트 늘어남, 리드 오차, 백래시는 포함하지 않으며, 스크류 위험 속도와 모터 회전수 한계는 검토하지 않는다.

**적용 조건**

- 미끄럼이 없는 강성 스크류·벨트·랙 피니언 구동
- 모터와 구동축 사이의 감속비가 일정한 경우

**한계**

- 벨트 늘어남, 스크류 리드 오차, 백래시는 포함하지 않는다
- 스크류·벨트·모터의 회전수 한계는 검토하지 않는다

**근거**

- 직선 속도는 축 회전수와 회전당 이동량의 곱이다. 회전당 이동량은 스크류면 리드, 풀리나 피니언이면 π × 피치원 지름이고, 타이밍 벨트에서는 이것이 피치 × 잇수가 된다(d = p·z/π). 모터 회전수는 축 회전수 × 감속비다. 출처의 볼스크류·벨트 예제(13.6 mm/s, 192 mm/s)를 재현한다.
- `SRC-ORIENTAL-TECH-REF-01`: https://www.orientalmotor.com/products/pdfs/2018-2019/technical-reference/Technical_Reference_Overview.pdf, H-3쪽, 볼스크류와 벨트·랙 피니언 구동 기호
- `SRC-ORIENTAL-TECH-REF-01`: https://www.orientalmotor.com/products/pdfs/2018-2019/technical-reference/Technical_Reference_Overview.pdf, H-8쪽, 볼스크류 예 V = NM·PB/(60·i)
- `SRC-ORIENTAL-TECH-REF-01`: https://www.orientalmotor.com/products/pdfs/2018-2019/technical-reference/Technical_Reference_Overview.pdf, H-11쪽과 H-12쪽, 벨트 예 V = NM·π·D/(60·i)
- `SRC-GATES-TIMING-BELT-THEORY-01`: https://gates.com/content/dam/documents-library/whitepapers/timing-belt-theory-white-paper.pdf, 3쪽, 식 (1), d = p·zp/π
- `SRC-KHK-RACK-LINEAR-01`: http://khkgears.us/media/1223/converting-to-linear-motion-using-rack-and-pinion.pdf, 1쪽, 직선 이동 거리 = π × 피치원 지름
- 기준 테스트: `test_feed_speed_ball_screw_oriental_example`, `test_feed_speed_belt_oriental_example`, `test_feed_speed_inverse_and_belt_teeth`, `test_feed_speed_input_errors`, `test_travel_per_revolution_without_a_speed`, `test_travel_per_revolution_still_refuses_two_speeds`

<details><summary><code>calculate</code>에 채워 넣는 템플릿</summary>

```json
{
  "formula_id": "drive.linear-feed-speed.v1",
  "inputs": {
    "lead": "? mm  (optional)",
    "pitchDiameter": "? mm  (optional)",
    "toothPitch": "? mm  (optional)",
    "teeth": "?  (optional)",
    "motorAngularSpeed": "? rpm  (optional)",
    "linearSpeed": "? m/s  (optional)",
    "reductionRatio": "1  (optional; default 1)"
  }
}
```

</details>
