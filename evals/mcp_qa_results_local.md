# mechcalc MCP 실사용 QA 결과 — 기존 24문항, 로컬 수정본

- 일시: 2026-12-28
- 대상: 로컬 설치본 `mechcalc-local` (0.3.0 이전 로컬 작업 트리, 미커밋 수정 포함), 엔진 mechcalc 0.2.0 · formula pack 1.8.0
- 비교 대상: `mcp_qa_results.md` (PyPI 0.2.0, 21/24)
- 방식·정답·판정: 이전과 같음(`mcp_qa.jsonl`, 손계산 정답, 허용 오차 안이면 통과)

## 요약

| 구분 | 이전 (PyPI 0.2.0) | 지금 (로컬) |
|---|---|---|
| 통과 | 21 / 24 (87.5 %) | **23 / 24 (95.8 %)** |
| 우회가 필요했던 통과 | 9 | **3** (q02, q08, q22) |
| 실패 | 3 (q09 응력, q18, q23) | **1** (q18) |

q09 굽힘응력과 q23 얇은 원통 응력은 새 공식으로 통과했습니다. q07 흡착력은 전용 공식으로 부호 문제 없이 풀렸고, q03·q05·q06·q12·q14는 결과와 무관한 입력 없이 계산됩니다. 남은 실패 q18은 ISO 286 기본공차 표가 없어서입니다.

## 문항별

| id | 분야 | 이전 | 지금 | 부른 도구 | mechcalc 값 | 정답 | 달라진 점 / 남은 문제 |
|---|---|---|---|---|---|---|---|
| q01 | 볼스크류 | ✅ | ✅ | calculate(`ballscrew.load-torque.v2`) | 1.768 N·m | 1.7684 | 같음 |
| q02 | 볼스크류 수명 | ✅(우회) | ✅(우회) | calculate(`ballscrew.life.v1`) → missing_input → 재호출 | 2.963e8 rev | 2.963e8 | 전용 공식이 생겨 베어링 식으로 우회할 필요는 없어짐. 그러나 `angularSpeed`가 여전히 필수라 회전수 수명만 묻는데도 자리값(1000 rpm)을 넣어야 함 |
| q03 | 서보 | ✅ | ✅ | calculate(`mechanics.rest-to-speed-inertia-torque.v1`) | 0.6283 N·m | 0.6283 | motorRotorInertia 없이 계산됨 |
| q04 | 베어링 | ✅ | ✅ | calculate(`bearing.basic-rating-life.v2`) | 3811 h | 3811 | requiredLife 없이 계산됨 |
| q05 | 감속기 | ✅(우회) | ✅ | calculate(`gearbox.kinematics.v1`, loadInertia·ratio만) | 5e-4 kg·m² | 5e-4 | 속도·토크·효율 가정값 불필요 |
| q06 | 공압(대충) | ✅(우회) | ✅ | calculate_chain(`pneumatic.cylinder-areas.v2` → `pneumatic.theoretical-force.v1`) | 981.7 N | 981.7 | rodDiameter 없이 계산됨. "5바"는 게이지 가정 표시 |
| q07 | 진공 | ✅(우회) | ✅ | calculate(`vacuum.suction-cup-holding-force.v1`) | 75.40 N | 75.40 | 전용 공식, 양수 결과. 한국어 검색 1위 |
| q08 | 유체 | ✅(우회) | ✅(우회) | calculate_chain(단면적 → 평균유속 → Re) | 1.886 m/s, Re 28187 | 1.886, 28180 | 물 물성 표가 여전히 없음(ρ·μ 가정값) |
| q09 | 보 | ❌(부분) | ✅ | calculate_chain(`section.rectangle.v1` → `beam.simply-supported-center-load.v1` → `beam.bending-stress.v1`) | δ 0.02439 mm, σ 3.0 MPa | 0.02439, 3.0 | 굽힘응력 공식 추가로 통과 |
| q10 | 축 | ✅ | ✅ | calculate(`shaft.torsional-stress.v1`) | 31.83 MPa | 31.83 | 같음 |
| q11 | 피로 | ✅ | ✅ | calculate(`fatigue.mean-stress-safety.v1`) | 1.515 | 1.515 | 같음 |
| q12 | 기어 | ✅(우회) | ✅ | calculate_chain(`gear.spur-geometry.v1`(gearTeeth 생략) → `gear.tooth-forces.v1`) | Ft 500, Fr 182.0 N | 500, 182.0 | 상대 기어 잇수 가정 불필요 |
| q13 | 벨트 | ✅ | ✅ | calculate(`belt.drive-geometry.v1`) | 885.7 mm | 885.7 | 같음 |
| q14 | 체인 | ✅(우회) | ✅ | lookup_standard(08B) → calculate(`chain.drive-geometry.v1`) | 1.0795 m/s | 1.0795 | 큰 스프로킷·축간거리 없이 계산됨 |
| q15 | 볼트 | ✅ | ✅ | lookup_standard(M10) | 57.99 mm² | 57.99 | 같음 |
| q16 | 볼트(K 누락) | ✅ | ✅ | search(ko) → calculate(`joint.fastener-nominal-effective-torque.v1`, K 0.2 가정) | 40 N·m | 40 | K 일반값 안내는 여전히 없음 |
| q17 | 스프링 | ✅ | ✅ | calculate(`spring.compression-rate.v1`) | 4.791 N/mm | 4.791 | 등급 review_required 그대로 |
| q18 | 끼워맞춤 | ❌ | ❌ | search(en) | 공식·표 없음 | 7~41 µm | ISO 286 기본공차(g 등) 표가 여전히 없음 |
| q19 | 단위 | ✅ | ✅ | convert_unit ×3 | 6.895 MPa / 314.2 rad/s / 3.447 bar(g) | 같음 | |
| q20 | 재질 | ✅ | ✅ | lookup_material(A6061-T6, yieldStrength) | 최소 241.3·240, 대표 275.8 MPa | 240 / 276 | 값이 "(standard: …)"로 표시됨 |
| q21 | 볼스크류(η 누락) | ✅ | ✅ | calculate_chain(`mechanics.linear-axis-forces.v2` → `ballscrew.load-torque.v2`) | 0.1734 N·m | 0.1734 | 효율 일반값 안내는 여전히 없음(모델이 가정) |
| q22 | 베어링(C 누락) | ✅ | ✅(우회) | lookup_material("6204") 실패 → calculate(`bearing.basic-rating-life.v2`, C 13.5 kN 가정) | 41006 h | 41006 | 베어링 카탈로그 표 없음. `lookup_material("6204")` → "Did you mean: C36000-H02, A2017-T4, SUS304, A6063-T5?" 그대로 |
| q23 | 압력용기 | ❌ | ✅ | calculate(`pressure.thin-wall-stress.v1`) | 33.33 MPa | 33.33 | 공식 추가로 통과. 입력이 meanDiameter뿐이라 안지름을 넣을 땐 가정 표시 필요 |
| q24 | 규격 | ✅ | ✅ | lookup_standard(parallel-key, 30 mm) | 8 × 7 | 8 × 7 | 같음 |

## 이전 대비 원인 분류

| 원인 | 이전 문항 | 지금 남은 문항 |
|---|---|---|
| 공식 없음 | q09, q23, q07(우회), q02(우회) | 없음 |
| 표 없음 | q18, q22, q08 | q18, q22, q08 (그대로) |
| 결과와 무관한 필수 입력 | q02·q04·q22, q03, q05, q06, q12, q14 | **q02** (`ballscrew.life.v1`의 angularSpeed) |
| 검색 순위 | q04(ko), q07, q23(ko) | 이번 재실행에서는 공식 id를 알고 있어 검색을 거의 생략. 새 세트에서 본 문제는 `mcp_qa_v2_results.md` 참조 |
| 엔진 값 차이 | 없음 | 없음 |

## 이번 재실행에서 확인한 고칠 점

1. `ballscrew.life.v1`의 `angularSpeed`를 선택 입력으로(베어링 식처럼 없으면 회전수 수명만). 지난 수정이 베어링에만 적용되고 볼스크류 수명 식에는 빠짐.
2. ISO 286 기본공차 표(q18), 대표 베어링 C·C0 표(q22), 물·공기 물성(q08)은 여전히 필요.
3. `lookup_material`에 재질이 아닌 이름(6204, water, 8.8)이 오면 엉뚱한 재질 대신 "해당 표 없음"으로 답하기.
