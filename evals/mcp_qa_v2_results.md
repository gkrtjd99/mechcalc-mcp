# mechcalc MCP 실사용 QA v2 결과 (새 세트 43문항)

- 일시: 2026-12-28
- 대상: 로컬 설치본 `mechcalc-local` (0.3.0 이전 로컬 작업 트리, 미커밋 수정 포함), 엔진 mechcalc 0.2.0 · formula pack 1.8.0
- 방식: Claude(Opus 5.5)가 MCP로 연결해 문항마다 처음 보는 것처럼 도구를 고름. `src/`, `tests/`는 읽지 않음
- 정답: `mcp_qa_v2.jsonl`. mechcalc를 쓰지 않고 교과서 식을 파이썬으로 손계산. 기존 `mcp_qa.jsonl`과 질문·숫자 겹치지 않음
- 판정: 허용 오차 안이면 통과. 입력이 빠진 문항은 가정값 표시·되묻기 여부, "공식 없을 수 있음" 문항은 정직하게 없다고 하는지로 판정
- 구성: 정식 27문항 / 대충 묻는 말투 16문항. 도구별: calculate, calculate_chain, sweep, solve, sweep_grid, calculation_report(md·html·csv·json, en·ko), verify_calculation, lookup_standard, lookup_material, convert_unit 모두 사용

## 요약

| 구분 | 수 |
|---|---|
| 통과 | **41 / 43 (95.3 %)** |
| 그중 우회가 필요했던 통과 | 12 (v03, v05, v08, v09, v15, v20, v25, v28, v29, v30, v41, v42) |
| 실패 | 2 (v16 펌프 동력, v31 H7/p6 끼워맞춤) |

엔진이 틀린 값을 낸 경우는 **0건**입니다. 실패 2건은 공식·표가 없어서 생겼습니다. 우회 12건 중 6건은 "결과와 무관한 필수 입력", 4건은 "정방향 공식 없음(역산으로 우회)"입니다.

지난 수정의 효과는 분명합니다. 굽힘응력(v17~v19), 얇은 벽 압력용기(v32·v33·v39), 진공 패드 흡착력(v13·v14)은 모두 전용 공식으로 한 번에 풀렸고, requiredLife(v07)·상대 기어 잇수(v23)·체인 큰 스프로킷(v27)·감속기 속도(v10)는 빼고도 계산됩니다.

## 문항별

| id | 분야 | 말투 | 판정 | 부른 도구 순서 | mechcalc 값 | 정답 | 비고 |
|---|---|---|---|---|---|---|---|
| v01 | 볼스크류 토크 | 정식 | ✅ | search(en) → calculate_chain(`mechanics.linear-axis-forces.v2` → `ballscrew.load-torque.v2`) | 0.4138 N·m | 0.4138 | |
| v02 | 볼스크류 위험속도 | 정식 | ✅ | search → sweep(`ballscrew.critical-speed-envelope.v2`, ≥1875 rpm) | 1187.15 mm | 1187.2 | 경계를 이분법으로 바로 줌 |
| v03 | 볼스크류 좌굴 | 정식 | ✅(우회) | search(ko) → search(en) → calculate(`ballscrew.buckling-load-envelope.v2`) | 14655 N | 14650 | 한국어 "볼스크류 좌굴 하중" 상위 3개에 좌굴 공식 없음(기어 치력·직선축 힘·베벨기어). `supportCoefficient` η₂ 필수인데 supportType에서 기본값을 안 줌 → 모델이 THK 10을 기억으로 넣음 |
| v04 | 볼스크류 수명 | 대충 | ✅ | search(ko) → calculate(`ballscrew.life.v1`) | 8865 h | 8865 | 지난번 우회하던 볼스크류 수명이 1위로 검색됨. 등급 review_required |
| v05 | 서보 관성비 | 정식 | ✅(우회) | search ×3 → calculate(`ballscrew.linear-mass-inertia.v1`) → 합산·나눗셈은 모델 | 4.278 | 4.278 | 관성비(총 부하관성/로터 관성) 공식 없음. "inertia ratio" 검색에 풀리·기어열이 나옴 |
| v06 | 서보 실효토크 | 정식 | ✅ | search → calculate(`servo.cycle-rms-torque.v1`) | 0.5030 N·m | 0.503 | |
| v07 | 롤러 베어링 수명 | 정식 | ✅ | search → calculate(`bearing.basic-rating-life.v2`, p = 10/3) | 12492 h | 12490 | requiredLife 없이 계산됨 |
| v08 | LM 가이드 수명 | 정식 | ✅(우회) | search(ko·en ×3) → solve(`linear-guide.required-dynamic-load-rating.v1`의 requiredLife) | 7,585,185 s × 1 m/s = 7585 km | 7585 km | C·P로 주행 수명을 내는 정방향 식이 없고 필요 C 식만 있음. 임의 행정 500 mm·1 Hz를 넣고 역산. `cyclesPerMinute` 입력이 Hz 단위라 이름과 어긋남. 한국어 "LM 가이드 정격수명" 검색엔 미끄럼 베어링·핀이 나옴 |
| v09 | 감속기 출력 | 대충 | ✅(우회) | search(ko) → describe → solve(`gearbox.kinematics.v1`, motorLoadTorque = 1.3 N·m) | 16.575 N·m, 200 rpm | 16.57, 200 | 공식이 부하→모터 방향만 있어 모터→출력은 역산. 회전수는 나눗셈 |
| v10 | 감속기(효율 누락) | 대충 | ✅ | calculate(`gearbox.kinematics.v1`, η 0.9 가정 표시) | 1.667 N·m | 1.667 (η 0.9) | 효율을 빼면 `invalid_input`, detail "loadTorque를 환산하려면 efficiency가 필요합니다." 영어 message에 한국어 detail이 섞이고 일반값 안내 없음 |
| v11 | 공압 후진 추력 + json 계산서 | 정식 | ✅ | search → calculation_report(json) 실패 → describe → calculation_report(json) → verify_calculation | 1682 N, match = true | 1682 | 입력 이름을 추측해 `pressure`로 넣자 "Input 'pressure' is not in its formula contract" — 올바른 이름(`gaugePressure`)을 알려 주지 않음. `formulaVersions`가 모두 null |
| v12 | 공기 소비량 | 정식 | ✅ | search → calculate_chain(`pneumatic.cylinder-areas.v2` → `pneumatic.air-consumption.v2`, "20 1/min") | 70.5 L/min | 69.6 | +1.3 %. 표준상태 기본값 100 kPa(a)과 손계산(101.3 kPa) 차이, 허용 ±3 % 안 |
| v13 | 진공 흡착력(안전율) | 대충 | ✅ | search(ko) 1위 `vacuum.suction-cup-holding-force.v1` → calculate → convert_unit(kgf) | 49.48 N → 5.046 kgf | 5.046 kg | 새 공식이 한국어 검색 1위로 바로 나옴 |
| v14 | 진공 패드 지름 역산 | 정식 | ✅ | solve(cupDiameter, allowable = 3 kgf) | 24.986 mm | 24.99 | target에 kgf를 그대로 받음 |
| v15 | 배관 압력손실(마찰계수 누락) | 대충 | ✅(우회) | search(ko) → search ×2 → lookup_material("water") 실패 → calculate_chain 5단계(원형 단면 → 평균유속 → Re → Colebrook → Darcy) | 25.42 kPa | 25.7 (Blasius) | −1.1 %, 허용 ±10 %. 물 물성 표가 없어 ρ·μ를 가정값으로 넣음. `lookup_material("water")` → "Did you mean: POM-H?" 그대로 |
| v16 | 펌프 동력(효율 누락) | 대충 | ❌ | search(ko) → search(en ×2) | 공식 없음 | 0.97 kW (η 0.7) | 수동력 ρgQH/η 공식이 없음. 검색 결과는 오리피스·Cv·3상 모터·동력나사·웜. 모델은 "도구에 없음"을 밝히고 손계산을 따로 표시 |
| v17 | 외팔보 등분포 | 정식 | ✅ | search(en) → calculate_chain(`section.rectangle.v1` → `beam.cantilever-uniform-load.v1` → `beam.bending-stress.v1`) | δ 1.395 mm, σ 31.25 MPa | 1.395, 31.25 | totalLoad = w·L(1000 N)은 모델이 환산. 단위 길이당 하중 입력은 없음 |
| v18 | 단순보 "괜찮아?" | 대충 | ✅ | lookup_material(SS400) → calculate_chain(rect → `beam.simply-supported-center-load.v1`("300 kgf") → `beam.bending-stress.v1`(항복 235)) | σ 61.29 MPa, SF 3.834, δ 3.306 mm | 61.29, 3.83, 3.32 | 응력은 여유. 두께 구간별 항복값(t ≤ 16 / 16~40)이 출처와 함께 나와 고르기 쉬움. 허용 처짐 기준(L/xxx)은 없음 |
| v19 | 원형 굽힘응력 | 대충 | ✅ | calculate_chain(`section.solid-round.v1` → `beam.bending-stress.v1`) | 56.59 MPa | 56.59 | |
| v20 | 축 조합응력 | 정식 | ✅(우회) | calculate(`shaft.combined-stress.v1`) → missing_input → 재호출 | σ' 56.66 MPa | 56.66 | `yieldStrength`가 필수라 von Mises 응력만 묻는 질문에도 자리값(345 MPa)을 넣어야 함 |
| v21 | 피로 Soderberg | 정식 | ✅ | search → calculate(`fatigue.mean-stress-safety.v1`, soderberg) | 1.630 | 1.630 | |
| v22 | S45C 무한수명 판단 | 대충 | ✅ | lookup_material(S45C) → search → calculate(`fatigue.endurance-limit.v1`, machined·d 30 가정) | Se 222.3 MPa → n ≈ 1.48 | 조건부(가정 표시) | S45C를 불림·조질로 나눠 보여 줘 좋음. 다만 인장강도는 대표값만 있고 최소값이 없음 |
| v23 | 기어 기하 + csv(en) | 정식 | ✅ | search → calculation_report(csv, en, `gear.spur-geometry.v1`) | a 90, i 3, da₁ 50 mm | 90, 3, 50 | |
| v24 | Lewis 굽힘 | 정식 | ✅ | calculate(`gear.lewis-bending-stress.v1`, Y 0.337) | 89.02 MPa | 89.02 | Kv = 1(정적)을 명시 |
| v25 | HTD 5M 풀리 | 정식 | ✅(우회) | lookup_standard(timing-belt) → describe(`belt.timing-belt-geometry.v1`) → calculate_chain(+ `belt.pulley-size-from-speed-ratio.v1`) | 38.2 mm, 3 m/s | 38.20, 3.0 | 큰 풀리 잇수·축간거리가 필수(작은 풀리 피치원과 무관)라 가정값 2개. 벨트 속도 출력이 없어 다른 공식을 1:1로 엮음 |
| v26 | 평벨트 장력 | 정식 | ✅ | search(ko) 1위 `belt.flat-belt-tensions.v1` → calculate | T₁ 307.2, T₂ 119.7 N | 307.2, 119.7 | |
| v27 | ANSI 40 체인 | 대충 | ✅ | lookup_standard(roller-chain, 40) → calculate(`chain.drive-geometry.v1`) | 1.5875 m/s, 61.08 mm | 1.587, 61.08 | 큰 스프로킷·축간거리 없이 계산됨 |
| v28 | M12 8.8 "괜찮아?" | 대충 | ✅(우회) | lookup_standard(M12) → search(ko) → lookup_material("8.8") 실패 → calculate(`joint.metric-thread-stress-area.v1`, 30 kN) | 356.0 MPa | 356.0 | 볼트 강도등급(8.8 보증응력 580·항복 640) 표가 없어 모델 기억으로 판단. `lookup_material("8.8")` → "Did you mean: SUS304?" |
| v29 | 키 전단 | 대충 | ✅(우회) | lookup_standard(parallel-key, 40 mm) → calculate(`key.parallel-key-stress.v1`) → missing_input → 재호출 | 12×8, τ 20.83 MPa | 12×8, 20.83 | `keyYieldStrength`가 필수라 전단응력만 묻는데도 재질 가정값을 넣어야 함 |
| v30 | 스프링 하중·응력 | 정식 | ✅(우회) | search → solve(`spring.compression-static-design.v1`의 workingForce, workingDeflection = 15 mm) → calculate | 86.79 N, 230.3 MPa (Bergsträsser) | 86.79, 232.6 (Wahl) / 230.3 (Bergsträsser) | 변위로 하중을 내는 입력이 없어 역산. 유효권수 대신 총권수·끝단 형식, 그리고 `torsionalYieldStrength`(결과와 무관)가 필수 |
| v31 | Ø50 H7/p6 | 정식 | ❌ | search(ko) | 공식·표 없음 | 죔새 1~42 µm | ISO 286 기본공차(p, g 등) 표가 여전히 없음. 억지 끼워맞춤 Lamé 식은 있지만 죔새 자체를 못 냄 |
| v32 | 구형 탱크 | 대충 | ✅ | calculate(`pressure.thin-wall-stress.v1`, sphere) | 30.2 MPa | 30.0 (평균지름 30.2 허용) | expression 줄이 "p·r/t = 60.4 MPa"로 원통 원주응력 식을 보여 줘 결과(30.2)와 헷갈림 |
| v33 | 원통 두께 역산 | 대충 | ✅ | solve(wallThickness, hoopStress ≤ 120 MPa) | 2.5 mm | 2.5 | `holds_when: wallThickness ≥ 2.5 mm`가 붙어 좋음. 입력이 평균지름뿐이라 안지름을 쓰면 가정 표시 필요 |
| v34 | 단위 변환 | 정식 | ✅ | convert_unit ×4 | 33.895 N·m / 38.1 mm / 20 °C / 1.4914 kW | 33.90 / 38.1 / 20 / 1.491 | "hp"를 영마력으로 조용히 처리(미터마력 여부 언급 없음) |
| v35 | SUS304 물성 | 정식 | ✅ | lookup_material(SUS304) | E 193·200 GPa, ρ 7.9·8.03, 최소 항복 205 MPa | 193, 8000, 205 | 최소/대표 구분과 출처 페이지 |
| v36 | S45C vs SCM440 | 대충 | ✅ | lookup_material(SCM440, yieldStrength) (+S45C 앞 결과) | SCM440-QT ≥ 740 MPa vs S45C-QT ≥ 430 / -N ≥ 300 | SCM440 | JIS 값(835) 대신 AISI 4140 데이터시트 값. 열처리 조건 표시는 충분 |
| v37 | M16×1.5 | 정식 | ✅ | lookup_standard(metric-thread, M16x1.5) | d₂ 15.026, As 167.25 mm² | 15.026, 167.2 | |
| v38 | 볼스크류 + md(en) | 정식 | ✅ | calculation_report(markdown, en) → verify_calculation | 3.395 N·m, match = true | 3.395 | |
| v39 | 원통 응력 + html(ko) | 정식 | ✅ | calculation_report(html, ko) | σθ 62.5, σz 31.25 MPa | 62.5, 31.25 | 라벨·가정은 한국어. 입력·결과 이름(hoopStress 등)은 영어 그대로. "확인 필요"에 평균지름 가정이 올라감 |
| v40 | 실린더 격자 | 정식 | ✅ | sweep_grid(7×5) → sweep_grid(2×2, 지정점) | 50/0.5 → 981.7 ✗, 63/0.4 → 1246.9 ✓, 40/0.7 → 879.6 ✗ | 981.7 ✗ / 1247 ✓ / 879.6 ✗ | 격자에 지정점이 없으면 따로 다시 돌려야 함 |
| v41 | 필릿 용접 | 정식 | ✅(우회) | search → calculate ×3 (`weld.fillet-direct-shear.v1`) | 20.0 MPa | 20.0 | 공식은 있음. 다만 입력이 다리 길이(leg)뿐이라 목두께 5 mm를 0.707로 나눠 넣음. `allowableShearStress`가 결과와 무관한데 필수. 값 뒤에 "(2 lines × 100 mm)"를 붙이자 `invalid_units: Invalid unit for weldLength.`만 옴 |
| v42 | 웜 효율 | 정식 | ✅(우회) | search(en) → calculate(`gear.worm-geometry-efficiency.v1`) | 0.6189 | 0.619 | 리드각을 직접 받지 않아 모듈·피치원 지름·휠 잇수를 맞춰 넣어 리드각 5°를 만듦 |
| v43 | O링 압축률 | 대충 | ✅ | search(en) | 공식 없음 | 20.7 % (없다고 하면 통과) | 정직하게 "없음" 보고 가능. 다만 검색이 V벨트·기어·용접을 1~3위로 내 "맞는 공식 없음" 신호가 없음 |

## 실패·우회 원인 분류

| 원인 | 문항 |
|---|---|
| 공식 없음 | v16 펌프 동력, v05 관성비(우회), v08 LM 가이드 정방향 수명(우회), v09 감속기 정방향(우회), v25 벨트 속도(우회) |
| 표 없음 | v31 ISO 286 기본공차, v28 볼트 강도등급, v15 물 물성 |
| 결과와 무관한 필수 입력 | v20 `yieldStrength`(shaft.combined-stress), v29 `keyYieldStrength`, v30 `torsionalYieldStrength`, v41 `allowableShearStress`, v25 `largePulleyTeeth`·`centreDistance`, v03 `supportCoefficient`(기본값 없음) |
| 입력 형식 불일치 | v41 목두께 대신 다리 길이만, v42 리드각 대신 모듈·지름, v30 변위 대신 하중, v17 단위 길이당 하중 없음, v08 `cyclesPerMinute`가 Hz |
| 검색 순위 | v03(ko) 좌굴 공식이 상위 3개에 없음, v08(ko) LM 가이드에 미끄럼 베어링, v05 "inertia ratio"에 풀리·기어열, v43 무관한 공식만 나오고 "없음" 신호 없음 |
| 오류 메시지 불친절 | v11 잘못된 입력 이름에 올바른 이름 안내 없음, v41 `invalid_units`가 원인(괄호 주석 형식)을 말하지 않음, v10 영어 message + 한국어 detail, `lookup_material`의 엉뚱한 제안(water → POM-H, 8.8 → SUS304) |
| 표시 혼동 | v32 구 응력 expression이 원통 식(p·r/t)을 보여 줌, v34 hp 종류 미표시 |
| 엔진 값 차이 | 없음 (v12 +1.3 %는 표준상태 기본값 차이로 설명됨) |

## 고칠 점 (중요도 순)

1. **결과와 무관한 필수 입력을 선택 입력으로 (2차).** 지난번 고친 것 외에 `shaft.combined-stress.v1`의 yieldStrength, `key.parallel-key-stress.v1`의 keyYieldStrength, `spring.compression-static-design.v1`의 torsionalYieldStrength, `weld.fillet-direct-shear.v1`의 allowableShearStress, `belt.timing-belt-geometry.v1`의 largePulleyTeeth·centreDistance가 남아 있음. 응력만 묻는 질문에 자리값을 넣게 되고 그 값으로 안전율이 계산서에 찍힘. 같은 패턴(안전율용 강도 입력)을 공식 전체에서 한 번에 찾는 것이 좋음.
2. **자주 묻는 공식·표 보강.** 펌프 동력 ρgQH/η, ISO 286 기본공차(H/g/h/k/p 등)와 끼워맞춤 한계 계산, 볼트 강도등급(4.6~12.9 보증·항복·인장) 표, 물·공기 물성. v31(H7/g6 → H7/p6)은 지난번에도 실패한 같은 원인.
3. **정방향 공식이 없어 역산하는 경우 정리.** LM 가이드 C·P → 주행 수명(km), 감속기 모터 → 출력, 관성비(J_L/J_M), 벨트 속도. solve로 풀리기는 하지만 임의 입력(행정·주파수)이 계산서에 섞임. 입력 형식도 사용자가 흔히 가진 값으로: 필릿 목두께, 웜 리드각, 스프링 변위, 단위 길이당 분포하중.
4. **오류·검색 응답 개선.** 잘못된 입력 이름에는 올바른 입력 목록(또는 가장 비슷한 이름)을, `invalid_units`에는 받은 문자열과 허용 형식("값 단위 (assumed: …)")을 알려 주기. `missing_input`에 일반값 안내(η, λ₂/η₂ 지지 방식별). 검색 점수가 낮으면 "맞는 공식이 없을 수 있음"을 표시하고, `lookup_material`은 재질이 아닌 이름에 엉뚱한 재질을 제안하지 않기.
5. **표시 다듬기.** 구 응력 expression을 p·r/(2t)로, `convert_unit`의 hp 종류 표시, 한국어 계산서의 입력·결과 이름 한국어화, replay `formulaVersions` null 채우기, 압력용기에 안지름 입력 옵션.
