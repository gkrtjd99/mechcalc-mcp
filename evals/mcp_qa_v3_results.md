# mechcalc MCP 홀드아웃 QA v3 결과

- 날짜: 2026-12-28
- 대상: 로컬 설치 `mechcalc-mcp v0.3.0` (`uv tool list`로 확인, `mechcalc-local` 서버)
- 질문: [mcp_qa_v3.jsonl](mcp_qa_v3.jsonl) 40문항 (정식 21, 대충 19, 미지원 후보 5 포함)
- 기대값: [mcp_qa_v3_expected.py](mcp_qa_v3_expected.py)로 손계산 (mechcalc 미사용, 교과서·핸드북 식과 ISO 286 표)
- 방법: 처음 보는 서버처럼 `search_formulas` → `describe_formula`(필요할 때) → `calculate`/`calculate_chain`/`solve`, 표준 부품과 재료는 `lookup_standard`/`lookup_material`
- 소스·테스트는 읽지 않음. 이전 QA 파일은 질문을 다 쓴 뒤에만 열어 겹침을 확인했고, 겹친 13문항(위험속도 17.5 mm, 실린더 50파이 5 bar, 패드 40파이 −60 kPa, 관 15 mm 20 L/min, 축 20 mm 50 N·m, H7/g6 18–30 구간, H7/p6 30–50 구간, O링 3.53/2.8 등)은 숫자나 주제를 바꿨다.

## 요약

| 항목 | 값 |
|---|---|
| 통과 | **39 / 40 (97.5 %)** |
| 우회가 필요했던 통과 | 6 (v3-02, 05, 11, 13, 14, 33) |
| 엔진이 낸 틀린 값 | **0** |
| 실패 | 1 (v3-32 GD² → 관성모멘트: 엔진에 변환이 없음, 틀린 값은 내지 않음) |
| 미지원 후보 5문항 | 5 / 5 올바르게 처리 (모두 "강한 일치 없음" 안내, 엉뚱한 식을 억지로 쓰지 않음) |
| 마찰(통과했지만 불편) | 15 문항 |

참고용 비교(채점 뒤 확인, 세트가 달라 직접 비교는 어렵다): v1 23/24 (95.8 %), v2 41/43 (95.3 %), **v3 39/40 (97.5 %)**. 이번 세트는 이전 세트를 보지 않고 썼으므로 과적합 없는 측정에 가깝다. 값 정확도는 유지됐고, 남은 문제는 거의 모두 "식은 맞는데 거기까지 가는 길"이다.

## 문항별 결과

| id | 형태 | 분야 | 도구 호출(순서) | 엔진 답 | 기대값 | 판정 | 우회·마찰 |
|---|---|---|---|---|---|---|---|
| v3-01 | 정식 | 볼스크류 | search → calculate `ballscrew.load-torque.v2` | 2.653 N·m | 2.653 N·m | 통과 | — |
| v3-02 | 대충 | 볼스크류 | search ×2 → chain(`speed-envelope.v1`, `load-torque.v2`) | 333.3 mm/s, 0.2601 N·m (η 0.9 가정) | 333 mm/s, 0.260 | 통과(우회) | rpm×리드→이송속도 단순 정방향 식이 없음. `speed-envelope`에 위험속도·DN·카탈로그 한계를 가짜 큰 값으로 넣어야 했음 |
| v3-03 | 정식 | 볼스크류 | search → calculate `critical-speed-full.v1` | 3210 rpm (0.8 적용 2568) | 3210 / 2568 | 통과 | λ=4.730을 직접 넣어야 함(지지 조건 이름으로는 못 받음) |
| v3-04 | 대충 | 관성 | search(한글, 약함) → search(영문) → lookup_material → chain(`solid-cylinder-inertia`, `gearbox.kinematics`) | 1.357e-3 kg·m² | 1.357e-3 | 통과 | 한글 검색 "원판 관성모멘트 감속기"가 약한 일치뿐 |
| v3-05 | 대충 | 모션 | search → solve(실패) → search → calculate `peak-speed-from-angular-timing`(오류) → 재시도 → chain 검산 | 0.75 m/s, 7.5 m/s² | 0.75, 7.5 | 통과(우회) | 직선축용 "이동시간·가속시간→최고속도" 식이 없어 회전식(0.3 rad)으로 대신함. solve에서 입력을 참조할 수 없고, 주석은 `(assumed: …)` 형식만 받음 |
| v3-06 | 대충 | 타이밍벨트 | search → lookup_standard HTD 8M → calculate `timing-belt-geometry` | 3.52 m/s, PD 56.02 mm | 176 mm/rev, 3.52 m/s | 통과 | "1회전당 이동량" 출력이 없음(속도로 역산) |
| v3-07 | 정식 | 벨트 | calculate `belt.drive-geometry` | 1476 mm | 1476.2 | 통과 | — |
| v3-08 | 정식 | 기어 | search → calculate `lewis-bending-stress` | 77.64 MPa (Y=0.322 보간) | 77.6 | 통과 | — |
| v3-09 | 대충 | 감속기 | calculate `gearbox.output-from-motor` | 11.52 N·m, 150 rpm | 11.52, 150 | 통과 | — |
| v3-10 | 정식 | 베어링 | search → calculate `basic-rating-life.v2` | 7437 h | 7437 | 통과 | — |
| v3-11 | 정식 | 베어링 | search ×2 → describe → chain(`equivalent-dynamic-load`, `basic-rating-life`) | P 1582 N, 15,606 h | 1584 N, 15,554 h | 통과(우회) | Fa/C0로 e·X·Y를 찾아 주는 기능이 없어 LLM이 표 값(X 0.56, Y 1.82)을 직접 넣음 |
| v3-12 | 정식 | 리니어가이드 | calculate `modified-rating-life.v2`(오류) → 재시도 | 16,997 km, 11,804 h | 16,997, 11,804 | 통과 | `15 /min` 거부, `1/min`만 받음. fH·fT·fC가 필수 |
| v3-13 | 대충 | 볼트 | search → lookup_standard ×2 → calculate(비유한 오류) → chain(`preloaded-tension-joint`, `nominal-effective-torque`) | 23.78 N·m | 23.8 | 통과(우회) | 보증하중만 필요한데 예압·외력·조인트 상수가 필수. 외력 0이면 "non-finite result"라는 불친절한 오류. 70 % 곱은 LLM이 직접 |
| v3-14 | 정식 | 볼트 | search → lookup_standard M6 → calculate `pin-shear-bearing` | 62.12 MPa | 62.1 | 통과(우회) | 볼트 전단을 응력단면적으로 받는 입력이 없어 상당 지름 5.06 mm로 넣음. 하중 분담(÷4)은 LLM. 묻지 않은 bearingThickness가 필수 |
| v3-15 | 대충 | 축 | search → lookup_material S45C → chain(`torsional-stress`, `angle-of-twist`) | 28.21 MPa, 0.673° | 28.2, 0.68 | 통과 | — |
| v3-16 | 정식 | 키 | lookup_standard 45 mm → search → calculate `parallel-key-stress` | 17.01 MPa (14×9) | 17.0 | 통과 | — |
| v3-17 | 대충 | 스프링 | search(한글, 약함) → search(영문) → lookup_material(실패) → 목록 → calculate `compression-static-design` | k 3.759 N/mm, 7.83 mm, 260.1 MPa (Bergsträsser) | 3.76, 7.83, 263 (Wahl) | 통과 | 피아노선·스프링강이 재료표에 없음(G 가정). 유효권수만 알 때 총권수+끝 형식으로 바꿔야 함 |
| v3-18 | 정식 | 보 | search ×2 → lookup_material → chain(`section.rectangle`, `cantilever-end-load`) | 1.167 mm | 1.17 | 통과 | — |
| v3-19 | 대충 | 보 | lookup_material SS400 → chain(`rectangular-tube`, `simply-supported-center-load`) | 1.255 mm (E 200 GPa) | 1.22 (E 205) | 통과 | 재료표에 E가 200·206 두 값 |
| v3-20 | 정식 | 좌굴 | search → chain(`solid-round`, `euler-critical-load`) | 15.97 kN | 15.97 | 통과 | "오일러 좌굴 핀 지지"에 "강한 일치 없음, 엔진에 없을 수 있음" 안내가 붙음(오해 소지) |
| v3-21 | 정식 | 압력용기 | search → calculate `thin-wall-stress` | 30.4 / 15.2 MPa (평균지름) | 30.0 / 15.0 (내경) | 통과 | — |
| v3-22 | 대충 | 공압 | search(한글, 약함) → chain(`cylinder-areas`, `theoretical-force`×2) → convert_unit | 2262 N(230.7 kgf), 2041 N(208.1 kgf) | 같음 | 통과 | 한글 "에어 실린더 추력"이 약한 일치 + "없을 수 있음" 안내 |
| v3-23 | 정식 | 공압 | chain(`cylinder-areas`, `air-consumption.v2`) | 39.38 NL/min | 39.4 | 통과 | 기본 기준압이 100 kPa라 ANR(101.3)과 1.3 % 차이 — 직접 지정해야 함 |
| v3-24 | 대충 | 진공 | search → calculate `suction-cup-holding-force` → convert_unit | 1.877 kg | 1.88 | 통과 | 질량 출력이 없어 kgf 변환 한 번 더 |
| v3-25 | 정식 | 유체 | search ×3 → chain 6단계(물성, 단면, 유속, Re, Colebrook, Darcy) | 21.98 kPa | 22.0 | 통과 | "유량→압손" 합성 식이 없어 6단계 체인, 내경을 세 번 입력, 유로 면적에 단면 성질 식을 빌려 씀. 검색에 "없을 수 있음" 안내 |
| v3-26 | 대충 | 펌프 | search → calculate `pump-power` | 0.8156 kW | 0.817 | 통과 | — |
| v3-27 | 대충 | 끼워맞춤 | search → calculate `iso286-fit-limits` | 틈새 17 / 죔새 12 μm | 같음 | 통과 | — |
| v3-28 | 정식 | 끼워맞춤 | calculate `iso286-fit-limits` | 죔새 36~93 μm | 같음 | 통과 | — |
| v3-29 | 대충 | 재료 | lookup_material A5052 | 193 MPa 전형 / 130 MPa 최소(EN 485-2), 2.68 g/cm³ | 193 / 160(ASTM), 2.68 | 통과 | 최소값 기준 규격이 EN이라 ASTM 값과 다름(출처 명시돼 있어 문제 아님) |
| v3-30 | 정식 | 열팽창 | search → lookup_material → calculate(오류) ×2 → calculate | 0.96 mm (α 16 ppm/K) | 1.04 (α 17.3) | 통과 | 재료표는 `16 ppm/K`로 주는데 식은 단위 없는 수만 받음, 온도차도 `60 K` 거부 |
| v3-31 | 대충 | 단위변환 | convert_unit(거부) → search → calculate `absolute-from-gauge` → convert_unit | 21.32 kPa(a), 159.95 Torr | 21.3, 160 | 통과 | convert_unit 거부 메시지가 대기압을 넣을 방법(해당 식)을 알려 주지 않음 |
| v3-32 | 대충 | 단위변환 | convert_unit(거부) → search | 답 없음 | 0.1 kg·m² | **실패** | GD²→J(=GD²/4) 변환 없음. 거부 자체는 정확(틀린 값 없음) |
| v3-33 | 정식 | 다단계 | search ×3 → chain(`conveyor.drive-load`, `load-torque.v2`, `radius-kinematics`, `servo.torque-profile.v2`) | 0.5412 N·m | 0.541 | 통과(우회) | 볼스크류 축 하나로 "마찰+직선관성+스크류관성" 토크를 주는 식이 없음. 직선→각가속도 변환을 lead/2π 반지름으로 흉내냄, 시간 4개·구동반지름·속도 자리값 필요. torque-profile의 loadTorque 규약(관성 제외)과 load-torque.v2의 accelerationForce가 섞이기 쉬움 |
| v3-34 | 대충 | 다단계 | chain(`conveyor.drive-load`, `radius-kinematics`, `gearbox.kinematics`) → calculate 한 번 더 | 0.1731 N·m, 2387 rpm, 43.26 W | 0.173, 2387, 43.3 | 통과 | 효율을 어디에 넣을지 애매(컨베이어 vs 감속기), 동력은 재호출로 얻음 |
| v3-35 | 정식 | 다단계 | search → chain(`peak-speed-from-angular-timing`, `angular-acceleration-segment`, `gearbox.kinematics`, `rest-to-speed-inertia-torque`) | 25.13 rad/s², 0.0402 N·m, 3000 rpm | 같음 | 통과 | 결과에 영향 없는 `conditionsConfirmed` 필수 |
| v3-36 | 정식 | 미지원 | search | "강한 일치 없음" | 미지원이면 그렇게 말함 | 통과(미지원 처리) | — |
| v3-37 | 정식 | 미지원 | search | "강한 일치 없음" | 〃 | 통과(미지원 처리) | — |
| v3-38 | 대충 | 미지원 | search | "강한 일치 없음" | 〃 | 통과(미지원 처리) | — |
| v3-39 | 대충 | 미지원 | search → describe `sn-cycles-to-failure` | 강재 전용 식임을 확인, 알루미늄은 데이터 필요 | 〃 | 통과(미지원 처리) | 식 자체는 알루미늄 값을 넣어도 거부하지 않음(설명문에만 "steel") |
| v3-40 | 정식 | 미지원 | search | "강한 일치 없음" | 〃 | 통과(미지원 처리) | — |

## 실패·마찰 원인 묶음

### 1. 단순한 정방향·역방향 식이 빠짐 (6문항: 02, 05, 06, 32, 33, 14)
- rpm × 리드 → 이송속도, 풀리 1회전당 이동량 같은 한 줄짜리 식이 독립 식으로 없다(02, 06).
- 직선축 "이동거리·전체시간·가감속시간 → 최고속도·가속도"가 없다. 회전용만 있다(05).
- 볼스크류 축의 가속 토크(마찰 + 직선 관성 + 스크류 관성)를 한 번에 주는 식, 직선 가속도 → 스크류 각가속도(2πa/L) 변환이 없다(33).
- GD² ↔ J 변환이 없다(32). 한국·일본 모터 카탈로그에 흔하다.
- 볼트 여러 개의 전단을 응력단면적으로 받는 식이 없다. 핀 전단식에 상당 지름을 넣어야 했다(14).

### 2. 결과에 영향 없는 필수 입력 (6문항: 02, 13, 14, 33, 35, 12)
- `speed-envelope`의 위험속도·DN·카탈로그 한계, `preloaded-tension-joint`의 예압·외력·조인트 상수(보증하중만 필요할 때), `pin-shear-bearing`의 bearingThickness, `servo.torque-profile`의 네 구간 시간, `conveyor.drive-load`의 구동반지름·속도, `rest-to-speed`의 `conditionsConfirmed`.
- 자리값을 넣게 만들어 실수 여지를 키운다.

### 3. 입력 형식 불일치·불친절한 오류 (5문항: 05, 12, 13, 30, 31)
- `lookup_material`은 열팽창계수를 `16 ppm/K`로 주는데 `structure.thermal-displacement`는 단위 없는 수만 받는다. 온도차 `60 K`도 거부한다. "받은 값을 그대로 넣어라"는 서버 안내와 어긋난다.
- `15 /min` 거부(`1/min`만 허용). 주석은 `(assumed: …)`/`(standard: …)`만 허용하고, 다른 괄호 설명은 "알 수 없는 단위"로 보고한다.
- 외력 0을 넣으면 "The formula produced a non-finite result."만 나와 어느 입력 때문인지 알 수 없다.
- `convert_unit`이 게이지→절대압을 거부할 때 `pressure.absolute-from-gauge.v1`로 안내하지 않는다.
- 힘 입력에 `15 kg`를 넣으면 "질량 단위"라고만 하고 `kgf`를 제안하지 않는다.

### 4. 검색: 한글 질의와 "없을 수 있음" 안내의 거짓 경보 (6문항: 04, 17, 20, 22, 25, 33)
- 한글 질의("원판 관성모멘트 감속기 모터축 환산", "압축 코일스프링 스프링상수 처짐", "에어 실린더 추력 미는힘")가 약한 일치에 그쳐 영어로 다시 검색해야 했다.
- 엔진에 분명히 있는 계산(오일러 좌굴, 실린더 추력, 관로 압손)에도 "No strong match … the engine may not have this calculation"이 붙는다. 미지원 문항에서는 이 안내가 정확히 작동했지만, 지원되는 문항에서 자주 나오면 LLM이 "없다"고 잘못 답할 위험이 있다.

### 5. 데이터 공백 (3문항: 11, 17, 39)
- 깊은홈 볼베어링의 Fa/C0 → e, X, Y 표가 없어 LLM이 기억으로 넣었다(값은 맞았지만 엔진 밖 지식).
- 스프링 선재(피아노선 SWP, 경강선 SW, SUS304-WPB)가 재료표에 없다.
- S-N 식이 강재 전용인데 입력 단계에서 막지 않는다.

## 개선 항목 (우선순위)

1. **한글 동의어 보강과 "없을 수 있음" 안내 보정** — 추력/미는힘/당기는힘, 관성모멘트/원판, 스프링상수/처짐, 압손 같은 현장 용어를 색인에 넣고, 핵심 명사가 제목과 맞으면 "없을 수 있음" 안내를 붙이지 않는다. 대충 묻는 질문의 첫 시도 성공률에 가장 크게 영향.
2. **빠진 단순 식 추가** — (a) 리드·풀리 이송속도/1회전 이동량, (b) 직선축 이동시간→최고속도 역산(회전식의 직선판), (c) 볼스크류 축 가속 토크 일체형(마찰·직선 관성·스크류 관성·효율, 2πa/L 포함), (d) GD² ↔ J.
3. **영향 없는 필수 입력을 선택으로** — speed-envelope 한계값, tension-joint의 보증하중 단독 계산, pin bearingThickness, torque-profile 시간, conditionsConfirmed.
4. **형식 일관성과 오류 문구** — 무차원 계수 입력에 `ppm/K`·`1/K`, 온도차에 `K`·`°C` 허용; `/min` 허용; `kg`를 힘에 넣으면 `kgf` 제안; non-finite 오류에 원인 입력 표시; convert_unit 게이지↔절대 거부 시 해당 식 안내.
5. **데이터 보강** — 깊은홈 볼베어링 e·X·Y 표(Fa/C0 보간), 볼트 군 전단(응력단면적·분담), 예압을 보증하중의 비율로 받는 입력, 스프링 선재 재료, S-N 식의 재료군 검사.

## 참고: 이번 세트의 성격
- 질문 40개 중 19개가 단위 섞임·값 누락·한국어 약칭이 들어간 "대충" 질문이다.
- 엔진이 계산한 숫자는 모두 손계산과 허용오차 안에서 맞았다. 차이가 난 곳(v3-17 Wahl vs Bergsträsser 1 %, v3-19 E 200 vs 205 GPa 2.5 %, v3-30 α 16 vs 17.3 ppm/K 8 %)은 모두 엔진이 근거와 함께 밝힌 보정식·재료값 차이다.
- 우회 6건은 모두 "LLM이 식 밖에서 산수나 표 값을 채워 넣은" 경우다. 사용자 LLM이 이 부분을 틀리면 엔진이 맞아도 답이 틀린다.
