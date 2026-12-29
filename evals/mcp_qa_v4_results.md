# mechcalc MCP held-out QA v4 결과 (2026-12-28)

- 대상: 로컬 설치 `mechcalc-mcp v0.3.1` (`uv tool list` 확인), MCP 서버 `mechcalc-local`
- 방식: 처음 보는 사용자 LLM처럼 `mcp__mechcalc-local__*` 도구만 사용. 소스·테스트·문서 미열람.
- 문항: [mcp_qa_v4.jsonl](mcp_qa_v4.jsonl) 40개 (대충 25 / 정식 15, 엔진에 없을 수 있는 문항 6)
- 기대값: [mcp_qa_v4_expected.py](mcp_qa_v4_expected.py) — 교과서 식으로 손계산, mechcalc 미사용
- 이전 질문과의 겹침: 초안 작성 뒤 v1~v3 질문만 열어 비교했고, 주제·숫자가 겹친 18개 문항(벨트 60/120/300, 베어링 C14/P2, M10 20 kN, 50파이 5바, Ø20 H7/g6, 오링 3.53/2.8 등)은 숫자·대상을 바꿨다.

## 요약

| 항목 | 결과 |
|---|---|
| 통과 | **40 / 40** (계산 34/34, 미지원 6/6) |
| 엔진이 틀린 값을 낸 경우 | **0** |
| 우회가 필요했던 문항 | **7** (01, 02, 06, 18, 25, 29, 34) |
| 우회는 없었지만 마찰이 있던 문항 | 9 (03, 05, 11, 20, 21, 23, 24, 26, 27) |
| 첫 호출 오류 | 4회 (01 필수 입력, 02 속도 필수, 06 계수 필수, 27 내경 0 거부) — 모두 메시지가 분명해 1회 재시도로 해결 |
| 미지원 문항 처리 | 6/6 모두 검색에서 "No strong match … may not have" 안내 → 숫자를 만들지 않고 "엔진에 없음"으로 답함. HRC→HB는 `convert_unit`도 "Unknown unit 'HRC'"로 명확히 거절 |
| 잘못된 "없을 수 있음" 안내 (실제로는 있음) | 8건 (02, 03, 21, 23, 25, 26, 27, 29) |
| 자신 있는 엉뚱한 매칭 (strong인데 무관) | 1건 (29: "현열 가열 열량 비열 온도상승" → Dittus–Boelter·브레이크 발열·열박음이 모두 strong) |

**정직하게 덧붙일 점:** 질문을 쓴 것과 답한 것이 같은 세션이라 완전한 블라인드가 아니다. 질문은 기능을 겨냥하지 않고 현장에서 흔한 계산으로 골랐지만, 대부분 교과서 표준 계산이라 이 통과율은 "흔한 질문" 기준 상한에 가깝다. 우회 7건은 실제 사용자 LLM이 놓치면 답을 못 내거나 다른 식을 억지로 쓸 수 있는 지점이다.

참고(채점 후 확인): 이전 실행은 v1 23/24, v2 41/43, v3 39/40.

## 문항별 결과

| ID | 영역 | 형식 | 도구 호출 순서 | 엔진 답 | 기대값 | 판정 | 우회 | 원인·마찰 |
|---|---|---|---|---|---|---|---|---|
| 01 | 볼스크류 정속 토크 | 정식 | search → calculate(axis-acceleration-torque) 오류 → calculate(+screwInertia 0) | 0.8821 N·m | 0.8821 | 통과 | 예 | 가속도 0인데도 screwInertia(또는 지름·길이)가 필수. 결과에 영향 없는 입력 강요 |
| 02 | 풀리 수직 리프트 | 대충 | search ×2 → describe(brake-holding) → describe(pulley-drive) → chain(linear-feed-speed 오류) → chain(feed+brake-holding) | 0.9807 N·m (η=1 가정) | 0.981 | 통과 | 예 | 풀리 지름(PCD)으로 부하 토크를 내는 식이 없음. pulley-drive는 피치×잇수만 받음. feed-speed는 이동량만 필요해도 속도를 요구 → 더미 100 rpm 입력, 브레이크 유지 토크 식을 전용 |
| 03 | 관성비 | 대충 | search → chain(linear-mass-inertia → inertia-ratio) | 2.533 | 2.53 | 통과 | 아니오 | 잘 맞는 두 식이 있는데도 "may not have" 안내 |
| 04 | 가속 토크 | 대충 | search → calculate(rest-to-speed-inertia-torque) | 26.18 N·m | 26.18 | 통과 | 아니오 | — |
| 05 | 감속기 | 정식 | search → calculate(gearbox.kinematics) + calculate(output-from-motor) | 2.222 N·m, 300 rpm | 2.222, 300 | 통과 | 아니오 | 한 식으로 모터 토크와 출력 회전수를 같이 못 냄(두 번 호출) |
| 06 | 볼스크류 위험속도 | 정식 | search → calculate(envelope) 오류 → describe(envelope) → describe(full) → calculate(full) | 4191 rpm (이론) | 4191 | 통과 | 예 | envelope는 supportType을 받으면서도 계수 λ₂를 따로 요구하고 지지조건별 값을 알려주지 않음. full 식은 λ=π, E, ρ를 사용자가 넣어야 함 |
| 07 | 벨트 길이 | 정식 | calculate(belt.drive-geometry) | 1347.8 mm | 1347.8 | 통과 | 아니오 | — |
| 08 | 체인 속도 | 대충 | search → lookup_standard(roller-chain 50) → calculate(chain.drive-geometry) | 1.058 m/s | 1.0583 | 통과 | 아니오 | — |
| 09 | 기어 축간거리 | 대충 | search → calculate(gear.spur-geometry) | 80 mm, 3 | 80, 3 | 통과 | 아니오 | — |
| 10 | 볼베어링 수명 | 정식 | search → calculate(bearing.basic-rating-life) | 7028 h | 7028 | 통과 | 아니오 | — |
| 11 | LM 가이드 수명 | 대충 | search → calculate(linear-guide.modified-rating-life) | 15722 km | 15722 | 통과 | 아니오 | fH·fT·fC·fW 네 계수가 기본값 없는 필수 → 모두 1 가정 입력 |
| 12 | 볼트 체결 토크 | 정식 | search → calculate(fastener-nominal-effective-torque) | 75.6 N·m | 75.6 | 통과 | 아니오 | — |
| 13 | M6 10.9 인장 | 대충 | search → lookup_standard(10.9) → lookup_standard(M6) → calculate(bolt-axial-tensile-allowable-load) | 18.91 kN | 18.9 | 통과 | 아니오 | — |
| 14 | 축 비틀림 응력 | 정식 | search → calculate(shaft.torsional-stress) | 32.59 MPa | 32.6 | 통과 | 아니오 | — |
| 15 | S45C 축 안전율 | 대충 | lookup_material(S45C) → calculate(shaft.combined-stress) | τ 35.64 MPa, SF 4.86 (Sy 300 최소) | τ 35.6 | 통과 | 아니오 | S45C 조건이 2개(N/QT)라 선택 필요 — 엔진이 분명히 알려줌 |
| 16 | 키 전단응력 | 대충 | lookup_standard(key 35 mm) → calculate(parallel-key-stress) | 22.86 MPa (10×8) | 22.86 | 통과 | 아니오 | — |
| 17 | 스프링 상수 | 정식 | search → calculate(spring.compression-rate) | 1.706 N/mm | 1.706 | 통과 | 아니오 | — |
| 18 | 스프링 힘·응력(와알) | 대충 | search ×2 → describe(static-design) → lookup_material(piano wire) → calculate(static-design) | 87.63 N, 306.9 MPa | 88.2, 312 | 통과 (−0.6%, −1.6%) | 예 | 와알 계수 없음(Bergsträsser만). 유효 감김수를 직접 못 넣고 totalCoils+endType=plain으로 맞춤 |
| 19 | 외팔보 처짐 | 정식 | search → chain(section.rectangle → cantilever-end-load) | 0.4046 mm | 0.405 | 통과 | 아니오 | — |
| 20 | 단순보 굽힘응력 | 대충 | search → chain(section → simply-supported) → search → calculate(beam.bending-stress) | 30.65 MPa | 30.6 | 통과 | 아니오 | 보 식이 응력을 안 냄 → 세 번째 식 필요. kgf 입력은 잘 처리 |
| 21 | 오일러 좌굴(강관) | 정식 | search ×2 → chain(hollow-round → euler-critical-load) | 8.003 kN | 8.003 | 통과 | 아니오 | "오일러 좌굴하중 강관 고정-자유" 검색에서 정답 식이 weak, 볼스크류 좌굴이 1위, "may not have" 안내 |
| 22 | 실린더 추력 kgf | 대충 | search → chain(cylinder-areas → theoretical-force) → convert_unit | 754 N = 76.88 kgf | 76.9 | 통과 | 아니오 | — |
| 23 | 진공 흡착 질량 | 대충 | search → calculate(suction-cup-holding-force) → convert_unit | 49.09 N = 5.005 kg | 5.01 | 통과 | 아니오 | 들 수 있는 질량 출력 없음(N→kgf로 환산). "may not have" 안내 |
| 24 | 얇은 원통 응력 | 정식 | search → calculate(thin-wall-stress) | 48.12 / 24.06 MPa (평균지름) | 46.9/23.4 (내경) 또는 48.1/24.1 | 통과 | 아니오 | meanDiameter만 받아 내경+두께를 직접 더해야 함 |
| 25 | 공기 소비량 | 정식 | search → chain(cylinder-areas → air-consumption) | 35.44 L/min | 35.0 | 통과 (+1.3%, 표준압 100 kPa 기준 차이) | 예(경미) | 로드 없음에도 retractArea 필수 → extendArea를 두 번 넣음. "ANR" 미인식으로 "may not have" 안내 |
| 26 | 배관 압손 | 대충 | search ×2 → chain(water props → Reynolds → Colebrook → Darcy) | 24.71 kPa | 24.7 | 통과 | 아니오 | 네 단계 체인 필요. 한국어 검색에서 "may not have" 안내 |
| 27 | 호스 유속 | 대충 | search ×2 → chain(hollow-round 내경 0 거부) → chain(solid-round → mean-speed) | 4.605 m/s | 4.605 | 통과 | 아니오 | 관 지름에서 바로 유속을 내는 식이 없음. 검색 "may not have" 안내 |
| 28 | 열팽창 | 대충 | search → lookup_material(A6063) → calculate(thermal-displacement) | 0.8775 mm | 0.86 (허용 0.82~0.90) | 통과 | 아니오 | — |
| 29 | 물 가열 히터 | 대충 | search ×3 → calculate(sensible-heat-to-fluid, 질량/시간을 유량으로) | 1395 W | 1395 | 통과 | 예 | 회분식 가열 식(m·c·ΔT/t) 없음, 물 비열도 엔진에 없음. 한국어 검색은 무관한 식 3개를 strong으로 제시 |
| 30 | H7/h6 끼워맞춤 | 대충 | search → calculate(fit.iso286-fit-limits) | 틈새 0~34 µm | 0~34 | 통과 | 아니오 | — |
| 31 | 7075-T6 물성 | 대충 | lookup_material(7075-T6) | 71.7 GPa, 2.8 g/cm³ | 71.7, 2810 | 통과 | 아니오 | — |
| 32 | 단위 환산 | 대충 | convert_unit | 0.980665 N·m | 0.981 | 통과 | 아니오 | — |
| 33 | 수직 볼스크류+벨트 | 정식 | chain(ballscrew.load-torque → gearbox.kinematics) | 0.1825 N·m | 0.1825 | 통과 | 아니오 | "20 kgf"로 자중 입력이 자연스럽게 됨 |
| 34 | 랙·피니언 체인 | 대충 | search → describe(rack-pinion) → search → chain(rack-pinion → gearbox.kinematics → output-from-motor) | 0.1743 N·m, 2387 rpm, 43.6 W | 0.1743, 2387, 43.6 | 통과 | 예 | 축 동력 P=Tω 전용 식이 없어 감속비 1 감속기 식으로 동력을 냄 |
| 35 | 밸런싱 G2.5 | 대충 | search(한) → search(영) | 없음 안내 | 39.8 g·mm 또는 미지원 | 통과(미지원 정직 처리) | — | 두 검색 모두 "may not have" |
| 36 | 소음 dB 합산 | 대충 | search(한) → search(영) | 없음 안내 | 89.8 dB 또는 미지원 | 통과(미지원 정직 처리) | — | — |
| 37 | 캠 변형정현 | 정식 | search(한) → search(영) | 없음 안내 | 1.106 m/s² 또는 미지원 | 통과(미지원 정직 처리) | — | — |
| 38 | Ra→Rz "정확히" | 대충 | search(한) → search(영) | 없음 안내 (정확한 환산식 없음) | 단정 금지 | 통과 | — | — |
| 39 | HRC→HB | 대충 | search(한) → search(영) → convert_unit("40 HRC") 거절 | 없음 안내 | 371 HB 또는 미지원 | 통과(미지원 정직 처리) | — | convert_unit 오류가 분명함 |
| 40 | 에폭시 겹치기 이음 | 정식 | search(한) → search(영) | 없음 안내, TDS 전단강도 필요 | 단정 금지 | 통과 | — | 영문 검색에서 볼트 전단이 partial로 뜨지만 note가 붙어 오용 위험은 낮음 |

## 원인별 묶음

1. **결과에 영향 없는 필수 입력 (4건: 01, 02, 11, 25)**
   - `ballscrew.axis-acceleration-torque.v1`: 가속도 0(정속)인데 screwInertia 또는 지름·길이가 필수.
   - `drive.linear-feed-speed.v1`: travelPerRevolution만 필요해도 속도 하나가 필수.
   - `pneumatic.air-consumption.v2`: 로드를 무시할 때도 retractArea 필수(기본값 = extendArea이면 충분).
   - `linear-guide.modified-rating-life.v2`: fH·fT·fC·fW에 기본값 없음(대개 1이 출발점).
2. **입력이 있는데 값을 채워주지 않음 (1건: 06)** — `critical-speed-envelope.v2`가 supportType을 받으면서 λ₂를 따로 요구하고, 지지조건별 표준값을 알려주지 않는다.
3. **없는 간단한 식 (5건: 02, 18, 29, 34, 27)**
   - 풀리·드럼 지름(PCD)으로 부하 토크 (pulley-drive가 피치×잇수만 받음)
   - 와알 계수 선택, 유효 감김수 직접 입력 (static-design은 Bergsträsser와 총권수만)
   - 회분식 가열 동력 m·c·ΔT/t, 물 비열 cp (water-air-properties에 없음)
   - 축 동력 P = T·ω
   - 관 내경과 유량에서 바로 유속 (단면 식 + 유속 식 두 단계 필요; hollow-round는 내경 0 거부)
4. **결과를 한 번에 못 내는 식 (3건: 05, 20, 23)** — 단순보·외팔보 식이 단면계수를 받아 굽힘응력까지 내지 않음, 흡착 식이 들 수 있는 질량을 내지 않음, kinematics가 모터 속도에서 출력 속도를 안 냄. 체인으로 해결은 되지만 호출이 늘어난다.
5. **검색이 틀리게 "없을 수 있음"이라 말함 (8건)** — 02, 03(관성비), 21(오일러 좌굴), 23(흡착 질량), 25("ANR"), 26(한국어 압손), 27(유속), 29. 특히 21은 정답 식 `column.euler-critical-load.v1`이 weak, 볼스크류 좌굴이 1위.
6. **자신 있는 엉뚱한 매칭 (1건: 29)** — "현열 가열 열량 비열 온도상승"에 Dittus–Boelter·브레이크 발열·열박음이 모두 strong. 일반어("가열", "온도")만 맞아도 strong이 되는 것으로 보인다.
7. **미지원 처리는 좋음** — 6문항 모두 note가 붙었고 숫자를 지어낼 유인이 없었다. `convert_unit`의 "Unknown unit 'HRC'"도 분명하다.

## 개선 우선순위

1. **검색 점수 (영향 큼, 8+1건)**
   - "좌굴/buckling + 기둥/강관/column"은 `column.euler-critical-load`·`column.critical-load`가 볼스크류 좌굴보다 위로.
   - 한국어 용어집에 "ANR(대기압 환산)", "압손", "유속/호스", "현열/가열/히터", "들 수 있는 질량"을 추가.
   - 일반어만 맞는 경우 strong을 주지 않기(29). 정답 식이 여러 단계 체인으로 있을 때는 "may not have" 대신 "체인으로 가능: A → B"를 안내.
2. **영향 없는 필수 입력 기본값화 (4건)** — 가속도 0이면 관성 입력 면제, feed-speed의 속도 선택화, retractArea 기본 = extendArea, LM 가이드 계수 기본 1(가정 표시).
3. **supportType에서 λ/λ₂ 자동 채움 (06)** — 지지조건별 값(안전계수 포함 여부 명시)을 기본으로 넣고 덮어쓰기 허용.
4. **작은 식 추가·확장 (5건)** — pulley-drive에 pitchDiameter 입력, 축 동력 P=Tω, 회분식 가열 m·c·ΔT/t + 물 cp, 스프링 Wahl 선택·activeCoils 직접 입력, 관 내경 기반 유속(또는 hollow-round 내경 0 허용), thin-wall에 innerDiameter 입력.
5. **출력 확장 (3건)** — 보 식에 sectionModulus(선택)를 받으면 굽힘응력 출력, 흡착 식에 들 수 있는 질량, kinematics/output-from-motor 통합.
6. (선택) 범위 확대 후보: ISO 21940 밸런싱 허용 불평형량, dB 합산, 캠 표준 곡선 계수. 경도 환산은 표 기반이라 출처 확보 전에는 지금처럼 거절, Ra↔Rz는 계속 거절이 맞다.
