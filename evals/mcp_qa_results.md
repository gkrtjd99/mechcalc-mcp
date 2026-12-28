# mechcalc MCP 실사용 QA 결과

- 일시: 2026-12-28
- 대상: PyPI `mechcalc-mcp` 0.2.0 (`uvx mechcalc-mcp`), 엔진 mechcalc 0.2.0 · formula pack 1.8.0
- 방식: Claude(Opus 5.5)가 MCP로 연결해 문항마다 `search_formulas`부터 시작해 도구를 스스로 고름
- 정답: `mcp_qa.jsonl`. 교과서 식을 파이썬으로 손계산한 값이며 mechcalc로 만들지 않음
- 판정: 허용 오차 안이면 통과. 입력이 빠진 문항은 가정값을 표시했는지로 판정

## 요약

| 구분 | 수 |
|---|---|
| 통과 | **21 / 24 (87.5 %)** |
| 그중 우회가 필요했던 통과 | 9 (q02, q05, q06, q07, q08, q12, q14, q22, q03 일부) |
| 실패 | 3 (q09 응력, q18, q23) |

엔진이 틀린 값을 낸 경우는 **0건**입니다. 실패 3건은 모두 공식이나 표가 없어서 생겼습니다.

## 문항별

| id | 분야 | 판정 | 부른 도구 | mechcalc 값 | 정답 | 비고 |
|---|---|---|---|---|---|---|
| q01 | 볼스크류 | ✅ | search → calculate(`ballscrew.load-torque.v2`) | 1.768 N·m | 1.7684 | |
| q02 | 볼스크류 | ✅(우회) | search → calculate(`bearing.basic-rating-life.v2`, loadFactor 1.2) | 2.963e8 rev | 2.963e8 | 볼스크류 정격수명 전용 공식이 검색에 안 나옴. 베어링 식으로 대신 계산했는데, 그 식은 loadFactor를 "ISO 281 계수가 아님"이라고 경고함. `requiredLife`·`angularSpeed`가 필수라 질문에 없는 값을 넣어야 했고, 그 값 때문에 FAIL 판정 문구가 붙음 |
| q03 | 서보 | ✅ | search → calculate(`mechanics.rest-to-speed-inertia-torque.v1`) | 0.6283 N·m | 0.6283 | 총 관성이 주어졌는데 motorRotorInertia가 필수라 0을 넣음 |
| q04 | 베어링 | ✅ | search(ko) → calculate(`bearing.basic-rating-life.v2`) | 3811 h | 3811 | 한국어 검색에서 1·2위가 미끄럼 베어링 공식, 구름 베어링 수명식은 3위. requiredLife 필수 |
| q05 | 감속기 | ✅(우회) | calculate(`gearbox.kinematics.v1`) | 5e-4 kg·m² | 5e-4 | 속도·토크·효율을 0/1 가정값으로 채워야 함 |
| q06 | 공압(대충) | ✅(우회) | search(ko) → calculate_chain(`pneumatic.cylinder-areas.v2` → `pneumatic.theoretical-force.v1`) | 981.7 N | 981.7 | 로드 지름이 필수(전진 면적과 무관)라 처음엔 `missing_input` → 0 mm 가정으로 통과. "5바"는 게이지로 가정 표시 |
| q07 | 공압·진공 | ✅(우회) | search ×2 → calculate_chain(`section.solid-round.v1` → `pneumatic.theoretical-force.v1`, −60 kPa(g)) | −75.4 N | 75.40 | 패드 이론 흡착력 공식이 없음. 공압 추력식으로 우회해서 부호가 음수로 나옴. 검색 결과는 실린더·기어 공식 |
| q08 | 유체·배관 | ✅(우회) | search ×2 → lookup_material("water") 실패 → calculate_chain(단면적 → 평균유속 → Re) | 1.886 m/s, Re 28181 | 1.886, 28180 | 물 물성값 표가 없음. 동점성계수는 모델이 교과서 값을 가정값으로 넣음. lookup_material("water")은 "Did you mean POM-H?"로 응답 |
| q09 | 보 | ❌(부분) | search → calculate_chain(`section.rectangle.v1` → `beam.simply-supported-center-load.v1`) | δ 0.02439 mm ✅ / σ 없음 | 0.02439 mm, 3.0 MPa | 처짐은 맞음. 굽힘응력 출력이 없고 일반 보 응력 공식도 없음(M = 250 N·m, Z = 83,333 mm³까지만 나옴) |
| q10 | 축 | ✅ | search(ko) → calculate(`shaft.torsional-stress.v1`) | 31.83 MPa | 31.83 | |
| q11 | 피로 | ✅ | calculate(`fatigue.mean-stress-safety.v1`) | 1.515 | 1.515 | 첫 사이클 항복 안전율 2.222도 함께 나옴 |
| q12 | 기어 | ✅(우회) | search → calculate_chain(`gear.spur-geometry.v1` → `gear.tooth-forces.v1`) | Ft 500 N, Fr 182 N | 500, 182.0 | 기하 공식이 상대 기어 잇수를 필수로 받아 가정값을 넣음. tooth-forces는 모듈·잇수를 직접 받지 않음 |
| q13 | 벨트 | ✅ | search → calculate(`belt.drive-geometry.v1`) | 885.7 mm | 885.7 | 정확식과 근사식을 둘 다 줌 |
| q14 | 체인 | ✅(우회) | search → lookup_standard(08B) → calculate(`chain.drive-geometry.v1`) | 1.079 m/s | 1.0795 | 큰 스프로킷 잇수와 축간거리가 필수라 가정값을 넣음 |
| q15 | 볼트 | ✅ | lookup_standard(metric-thread, M10) | 57.99 mm² | 57.99 | ISO 898 표값 58.0과의 교차 확인 메모가 붙어 좋음 |
| q16 | 볼트(대충, K 누락) | ✅ | search(ko) → calculate(`joint.fastener-nominal-effective-torque.v1`) | 40 N·m | 40 (K = 0.2) | K는 모델이 가정값으로 표시함. 도구는 nutFactor가 필수라는 것 말고는 일반값을 안내하지 않음 |
| q17 | 스프링 | ✅ | search → calculate(`spring.compression-rate.v1`) | 4.791 N/mm | 4.791 | 식 자체는 단순한데 등급이 review_required |
| q18 | 끼워맞춤 | ❌ | search(ko) → calculate(`fit.iso286-standard-tolerance.v1`) → search(en) | IT7 = 20.92 µm(미반올림)만 나옴 | 틈새 7~41 µm | 기본공차(g = −7 µm)와 H7/g6 한계치수 표가 없음. 미반올림 IT 값도 표값 21 µm와 다름(도구가 스스로 밝힘) |
| q19 | 단위 | ✅ | convert_unit ×3 | 6.895 MPa / 314.2 rad/s / 3.447 bar(g) | 6.895 / 314.16 / 3.447 | |
| q20 | 재질 | ✅ | lookup_material(A6061-T6, yieldStrength) | 최소 241.3·240 MPa, 대표 275.8 MPa | 240 / 276 | 최소·대표 구분과 출처 페이지가 붙어 좋음 |
| q21 | 볼스크류(대충, η 누락) | ✅ | describe → calculate_chain(`mechanics.linear-axis-forces.v2` → `ballscrew.load-torque.v2`) | 0.1734 N·m | 0.1734 (η = 0.9) | 효율·가속도·마찰은 모델이 가정값으로 표시. 도구가 먼저 묻거나 기본값을 제안하지는 않음 |
| q22 | 베어링(대충, C 누락) | ✅ | lookup_material("6204") 실패 → search → calculate(`bearing.basic-rating-life.v2`) | 41006 h | 41006 (C = 13.5 kN) | 베어링 카탈로그 표가 없음. C는 모델 기억(SKF)으로 가정값 표시. lookup_material("6204")은 "Did you mean C36000-H02…?"로 응답 |
| q23 | 압력용기 | ❌ | search(en) → search(ko) | 공식 없음 | 33.33 MPa | 얇은 원통 원주응력 pD/2t가 없음. ASME 항(term) 공식만 있음. 한국어 검색에 렌즈 초점거리 공식이 섞임 |
| q24 | 규격 | ✅ | lookup_standard(parallel-key, 30 mm) | 8 × 7 | 8 × 7 | 경계값(30 mm) 처리 규칙을 명시해 좋음 |

## 실패·우회 원인 분류

| 원인 | 문항 |
|---|---|
| 공식 없음 | q09 굽힘응력, q23 얇은 원통 응력, q07 진공 패드 흡착력(우회), q02 볼스크류 수명(우회) |
| 표 없음 | q18 ISO 286 기본공차, q22 베어링 C, q08 유체 물성 |
| 결과와 무관한 필수 입력 | q02·q04·q22 requiredLife, q03 motorRotorInertia, q05 속도·토크, q06 rodDiameter, q12 gearTeeth, q14 largeSprocketTeeth·centreDistance |
| 검색 순위 | q04(ko) 미끄럼 베어링이 먼저, q07 진공 패드 검색에 실린더·기어, q23(ko) 렌즈 공식 |
| 엔진 값 차이 | 없음 |
| 도구 선택 오류 | 없음(모델 기준) |

## 고칠 점 (중요도 순)

1. **자주 묻는 기본 응력 공식 추가.** 보 굽힘응력 σ = M/Z(안전율 포함), 얇은 원통·구 응력 pD/2t·pD/4t, 진공 패드 이론 흡착력. 지금은 "괜찮아?"류 질문과 압력용기 기본 질문에 답하지 못함.
2. **결과에 영향 없는 필수 입력을 선택 입력으로.** `requiredLife`(수명 계산), `rodDiameter`(전진 추력), `gearTeeth`(단일 기어 기하), `largeSprocketTeeth`·`centreDistance`(체인 속도), 감속기 속도·관성, `motorRotorInertia`. 가짜 가정값이 계산서와 판정(FAIL)을 오염시킴.
3. **표 추가.** ISO 286 기본공차(H/g/h/k/p 등 자주 쓰는 것), 대표 베어링(62xx/63xx C·C0), 물·공기 물성(온도별). 지금은 모델 기억에 기대야 함.
4. **누락 입력 안내.** `missing_input` 응답에 일반값과 출처를 함께 주기. 예: nutFactor 0.2(무윤활 강), 볼스크류 효율 0.9, λ₂(지지 방식별). lookup_material에 재질이 아닌 이름(water, 6204)이 들어오면 엉뚱한 재질 대신 "베어링·유체 표 없음"이라고 알려 주기.
5. **검색 순위·언어.** 한국어 검색에서 도메인이 다른 공식(렌즈, 기어 치력)이 끼지 않게 하기. 영어 결과 안의 validation 문구만 한국어로 나오는 혼용도 정리.
