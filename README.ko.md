# mechcalc-mcp

**LLM이 근거를 대고, 범위를 탐색하고, 계산서로 넘겨줄 수 있는 기계설계 계산. MCP 서버입니다.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![MCP server](https://img.shields.io/badge/MCP-server-6E56CF)](https://modelcontextprotocol.io)
![formulas](https://img.shields.io/badge/formulas-212-orange)
![dependencies](https://img.shields.io/badge/runtime%20deps-mcp%20only-lightgrey)

[English](README.md)

채팅 모델에 볼스크류 선정을 맡기면 파이썬을 조금 짜서 숫자를 줍니다. 그 숫자는 맞을 수도
있습니다. 하지만 설계 검토에서 묻는 것은 숫자만이 아닙니다. 어떤 공식을 어떤 조건에서 썼는지,
어떤 입력이 주어진 값이고 어떤 값을 모델이 정했는지, 공식의 출처가 어디인지, 결과를 어디까지
믿을 수 있는지, 다음 주에 다시 해도 같은 답이 나오는지는 채팅 답변에 남지 않습니다.

`mechcalc`는 기계설계·공장 자동화용 공식 212개(볼스크류, 서보 선정, 베어링, LM 가이드, 감속기,
공압, 진공, 유체, 압력용기, 보, 단면, 기둥, 축, 피로, 프레임 진동, 브레이스 보강, 기어, 벨트·체인, 이송 나사, 볼트 체결, 키, 용접, 스프링,
끼워맞춤, 클러치, 브레이크, 플라이휠, 미끄럼 베어링)를 공식마다 입출력 계약을 정해 모델에 제공합니다. 그리고
채팅 답변으로는 얻을 수 없는 세 가지를 줍니다.

- **다시 계산할 수 있는 계산서.** 호출 한 번으로 공식 체인을 Markdown 계산서로 만듭니다.
  입력마다 주어진 값, 가정값, 공식 기본값, 앞 단계 결과 중 무엇인지 표시하고, 공식마다 LaTeX,
  값을 대입한 식, 적용 한계, 출처를 붙입니다. 계산서 끝의 재현 블록으로 누구나 다시 계산해서
  같은 엔진이 정확히 같은 숫자를 내는지 확인할 수 있습니다. [계산서 예시](docs/examples/calculation-sheet.md)
- **한계를 정확히 짚는 범위 탐색.** 입력 하나를 범위에 걸쳐 바꾸며 체인 전체를 점마다 다시
  계산하고, 한계를 넘는 지점을 이분법으로 찾습니다. "700에서 800 사이 어딘가"가 아니라
  "경간은 777.17 mm까지 가능"이라고 답합니다.
- **사실과 분리된 가정.** 모델이 정한 값은 `"0.9 (assumed: 일반적인 볼스크류 효율)"`처럼
  쓰고, 모든 결과와 계산서에 그 표시가 남습니다. 계산서는 이런 값을 "Assumed values"에 모아
  확인할 사람에게 보여줍니다.

Claude(Desktop, Code, claude.ai 커넥터), ChatGPT 커넥터를 비롯해 MCP를 지원하는 클라이언트라면
어디든 붙일 수 있습니다.

**목차:** [설치](#설치) · [모델이 쓰기 쉽게](#모델이-쓰기-쉽게) · [도구](#도구) · [엔진이 보장하는 것](#엔진이-보장하는-것) · [공식 레퍼런스](#공식-레퍼런스) · [레포 구조](#레포-구조) · [검증 방법](#검증-방법) · [기여하기](#기여하기)

## 설치

[uv](https://docs.astral.sh/uv/)가 필요합니다. Python 3.11 이상.

**Claude Code**

```bash
claude mcp add mechcalc -- uvx --from git+https://github.com/gkrtjd99/mechcalc-mcp mechcalc-mcp
```

**Claude Desktop** (`claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "mechcalc": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/gkrtjd99/mechcalc-mcp", "mechcalc-mcp"]
    }
  }
}
```

**ChatGPT 등 원격 클라이언트**: streamable HTTP로 띄우고 HTTPS로 노출한 뒤(리버스 프록시나
터널), `https://<host>/mcp`를 커넥터로 추가합니다.

```bash
uvx --from git+https://github.com/gkrtjd99/mechcalc-mcp mechcalc-mcp --http --host 0.0.0.0 --port 8000
```

## 모델이 쓰기 쉽게

입력은 중첩된 JSON이 아니라 엔지니어가 종이에 쓰듯 적습니다.

```json
{
  "formula_id": "ballscrew.critical-speed-envelope.v2",
  "inputs": {
    "rootDiameter": "12 mm",
    "supportSpanA": "800 mm",
    "supportType": "fixed-supported",
    "supportCoefficient": "15.1 (assumed: 카탈로그 계수)"
  }
}
```

- `search_formulas`는 검색 결과마다 **채워 넣는 템플릿**을 줍니다. 예:
  `{"rootDiameter": "? mm", "supportType": "fixed-free | supported-supported | …",
  "supportSpanB": "? mm (only when supportType = fixed-fixed)"}`. 모델은 `?`만 채우면 됩니다.
- 같은 종류의 단위라면 무엇이든 됩니다(`0.47 in`, `1500 rpm`, `6 bar(g)`). `N*m`, `kg*m^2`,
  `N/mm2`, `um`, `degC` 같은 ASCII 표기도 받습니다.
- 체인에서는 `"=screw.loadTorque"`처럼 앞 단계 출력을 입력으로 넘깁니다. 스프레드시트 참조와
  같은 방식입니다.
- 결과는 읽기 쉬운 형태(`"criticalSpeed": "2831 rpm (296.5 rad/s)"`)와 정확한 SI 값이 함께
  나옵니다.
- 호출이 틀리면 오류가 올바른 표기를 알려줍니다(`lead: could not read 'ten mm'; write it like
  '? mm'`). 모델은 다음 호출에서 바로 고칠 수 있습니다.

## 도구

| 도구 | 하는 일 |
|---|---|
| `search_formulas(query)` | 영어·한국어 키워드 검색. 공식 ID와 채워 넣는 템플릿 |
| `describe_formula(formula_id)` | 공식의 모든 정보: 입력 종류, 허용값, 조건, LaTeX, 가정, 적용 조건, 출처 |
| `calculate(formula_id, inputs)` | 공식 하나 계산 |
| `calculate_chain(steps)` | 앞 단계 출력이 다음 입력으로 이어지는 공식 최대 32개 계산. 단위는 정확히 이어짐 |
| `sweep(steps, vary, start, stop, points?, scale?, track?, checks?, format?)` | 입력 하나의 범위에 걸쳐 체인을 다시 계산하고 표로 정리. 검사마다 성립이 바뀌는 지점을 찾음. `format`은 json·markdown·csv |
| `solve(steps, vary, output, target, low, high, relation?, tolerance?, points?)` | [low, high] 안에서 출력이 목표값과 같아지는(또는 at_most / at_least 조건이 성립하기 시작하는) 입력값을 모두 찾음. 근마다 구간과 `calculation_report`에 바로 넣을 체인을 줌 |
| `sweep_grid(steps, vary_x, x_range, vary_y, y_range, track, checks?)` | 입력 두 개의 2차원 격자(최대 400점)로 체인을 다시 계산. 출력마다 표(행 y, 열 x), 검사마다 ✓/✗ 지도 |
| `calculation_report(steps, title?, format?, language?, header?)` | 재현 블록이 붙은 계산서. Markdown, HTML(PDF로 인쇄), CSV, JSON 중 선택, 영어 또는 한국어 |
| `verify_calculation(replay)` | 계산서의 재현 블록을 다시 계산해 입력과 정확한 출력이 그대로인지 확인 |
| `convert_unit(value, to_unit)` | 같은 물리량이면 어떤 단위든 변환: `"10 kgf*cm"` → `N·m`, `"20 °C"` → `K`, `"29000 ksi"` → `GPa`. 표에 없는 조합 단위는 차원으로 변환(`"1 N*m*s"` → `kg*m^2/s`). 게이지압과 절대압은 따로 다루고, rpm을 Hz로 바꾸지 않음 |
| `lookup_standard(table?, key?)` | 규격 부품 표(미터나사, 평행키, 롤러체인, 타이밍벨트, V벨트)를 출처와 함께 조회 |
| `lookup_material(name?, property?)` | 탄소강, 스테인리스, 알루미늄, 황동, 주철, 플라스틱의 E, 항복·인장강도, 밀도 등을 출처와 함께 입력 그대로 쓸 수 있는 값으로 |

리소스 `mechcalc://formulas`는 모든 공식을 한 줄씩 보여줍니다: `id | 제목 | 입력[단위] -> 출력`.

`lookup_standard("metric-thread", "M10")`은 `"1.5 mm (standard: ISO 261/262 coarse pitch, M10)"`을
돌려줍니다. 이 값을 `calculate`에 그대로 넣으면 계산서에 가정값이 아닌 규격값으로 표시됩니다.
행마다 공개 문서와 읽은 페이지·표가 출처로 붙습니다.

`lookup_material("S45C", "yieldStrength")`는 `"… MPa (standard: S45C-N minimum, …)"` 같은 값을 돌려줍니다. 값마다 데이터시트 대표값(typical)인지 규격 최솟값(minimum)인지, 조건, 출처 페이지가 붙습니다. KS/JIS와 AISI/AA 강종의 대응은 근사입니다.

### 예시: 체인과 계산서

```text
사용자:  리드 10 mm 볼스크류가 300 N 저항을 밉니다. 5:1 감속기에 Kt = 0.5 N·m/A인
         모터를 쓰면 전류는 얼마나 흐르나요? 계산서도 주세요.

Claude:  → calculation_report
           screw   ballscrew.load-torque.v2      300 N, 10 mm, "0.9 (assumed: 일반적인 볼스크류)"
           gear    gearbox.kinematics.v1         loadTorque "=screw.loadTorque", ratio 5, η 0.95
           current servo.current-from-torque.v1  torque "=gear.motorLoadTorque", Kt "0.5 N*m/A"
```

| 단계 | 결과 | 값 |
|---|---|---|
| screw | loadTorque | 0.5305 N·m |
| gear | motorLoadTorque | 0.1117 N·m |
| current | **current** | **0.2234 A** |

계산서는 이어서 `screw.efficiency = 0.9`를 가정값으로 표시하고, 감속기와 전류 공식이
`review_required` 등급이라고 알린 뒤 공식을 하나씩 풀어 씁니다.
[계산서 전체](docs/examples/calculation-sheet.md)

### 예시: 한계는 어디서 깨지나?

```text
사용자:  골지름 12 mm, 고정-지지 방식에서 위험속도를 3000 rpm 이상으로 유지하려면
         경간을 어디까지 늘릴 수 있나요?

Claude:  → sweep  vary "cs.supportSpanA" from "400 mm" to "1200 mm", 9 points,
                  check cs.criticalSpeed at_least "3000 rpm"
```

| supportSpanA [mm] | cs.criticalSpeed [rpm] | checks ok |
|---|---|---|
| 400 | 11325 | ✓ |
| 600 | 5033 | ✓ |
| 700 | 3698 | ✓ |
| 800 | 2831 | ✗ |
| 1000 | 1812 | ✗ |
| 1200 | 1258 | ✗ |

`boundaries: ["777.1744 mm"]`, `brackets: [[777.17436…, 777.17436…]]`. 격자에서 어림한 값이 아니라 엔진이 이분법으로 찾은 경계입니다.

### 예시: 역산(solve)과 2차원 격자

```text
→ solve  vary "b.loadPosition", output "b.maximumBendingMoment", target "160 N*m", 10..990 mm
  roots: 200 mm, 800 mm (근마다 구간과 계산서에 바로 쓸 steps)
→ sweep_grid  x cs.supportSpanA 400..1200 mm (5), y cs.rootDiameter 10..16 mm (4),
              check cs.criticalSpeed at_least "3000 rpm"
  map: ["✓✓✗✗✗", "✓✓✗✗✗", "✓✓✓✗✗", "✓✓✓✗✗"]   (행 y, 열 x)
```

### 예시: 계산서를 파일로 넘기기

어느 형식이든 섹션이 같습니다. 표제란(빈 서명 칸), 주요 결과, 입력 목록(제공값·가정값·규격값·
기본값·연결값), 확인 필요, 검토 메모, 공식별 계산, 참고문헌, 재현.
[템플릿과 샘플](docs/templates/README.md)

```text
calculation_report(steps, format="html", language="ko", header={"document": "CALC-Z-001"})
sweep(steps, …, format="csv")
```

```csv
section,step,item,value,unit,si_value,si_unit,provenance,note
input,screw,efficiency,0.9,,0.9,1,assumed,일반적인 볼스크류 효율
input,gear,loadTorque,0.5305,N·m,0.5305164769729844,N·m,linked,screw.loadTorque
```

모델 없이도 됩니다. `mechcalc-mcp report chain.json --format html --lang ko -o sheet.html`로
파일을 만들고, `mechcalc-mcp verify sheet.json`으로 JSON 계산서를 다시 계산합니다.

## 엔진이 보장하는 것

- **모델은 계산하지 않습니다.** 모든 숫자는 이 패키지의 공식이 계산하고, 값을 대입한 식과 중간 단계가
  함께 나옵니다.
- **단위는 값의 일부입니다.** 입력은 SI로 한 번만 환산됩니다. 게이지압과 절대압은 필요한
  정보 없이 서로 바꾸지 않습니다.
- **공식마다 한계를 밝힙니다.** 적용 조건, 한계, 출처 위치(제조사 기술자료, NASA, OpenStax,
  ASME 조항 등)와 검증 등급이 함께 나옵니다.

  | 등급 | 공식 수 | 뜻 |
  |---|---|---|
  | `source_verified` | 60 | 인용한 출처와 식을 대조함 |
  | `golden_tested` | 120 | 기준 예제로 시험함 |
  | `review_required` | 24 | 구현됨, 식 단위 검토 대기 |
  | `estimate_only` | 8 | 대략적인 선정용 추정 |

- **결정적이고 오프라인입니다.** MCP SDK 말고는 의존성이 없는 순수 Python입니다. 네트워크를
  쓰지 않고, 파일을 읽지 않고, API 키도 필요 없습니다. 같은 입력은 항상 같은 결과를 내고,
  재현 블록은 이 성질 덕분에 동작합니다.

## 공식 레퍼런스

[공식 레퍼런스(한국어판)](docs/formulas/ko/README.md)에 공식마다 무엇을 계산하는지, 식, 입력별 단위와
필수 여부(기본값, 허용값 포함), 출력, 가정, 적용 조건, 한계, 대조한 출처, `calculate`에 바로
채워 넣을 템플릿을 정리했습니다. 문서는 카탈로그에서 생성하고(`uv run python -m mechcalc.docs`),
코드와 어긋나면 테스트가 실패합니다. 영어판은 [docs/formulas](docs/formulas/README.md)에 있습니다.

| 분야 | 공식 수 | 분야 | 공식 수 |
|---|---|---|---|
| [유체·배관](docs/formulas/ko/fluid.md) | 24 | [롤러 체인](docs/formulas/ko/chain.md) | 3 |
| [일반 역학](docs/formulas/ko/mechanics.md) | 24 | [진동](docs/formulas/ko/vibration.md) | 3 |
| [볼스크류](docs/formulas/ko/ballscrew.md) | 19 | [클러치](docs/formulas/ko/clutch.md) | 2 |
| [기어](docs/formulas/ko/gear.md) | 9 | [기둥·좌굴](docs/formulas/ko/column.md) | 2 |
| [공압](docs/formulas/ko/pneumatic.md) | 9 | [플라이휠](docs/formulas/ko/flywheel.md) | 2 |
| [보](docs/formulas/ko/beam.md) | 8 | [감속기](docs/formulas/ko/gearbox.md) | 2 |
| [벨트·풀리](docs/formulas/ko/belt.md) | 8 | [키·핀](docs/formulas/ko/key.md) | 2 |
| [운동 프로파일](docs/formulas/ko/motion.md) | 8 | [미끄럼 베어링](docs/formulas/ko/plain-bearing.md) | 2 |
| [서보 모터·드라이버](docs/formulas/ko/servo.md) | 8 | [이송 나사](docs/formulas/ko/screw.md) | 2 |
| [스프링](docs/formulas/ko/spring.md) | 8 | [진공](docs/formulas/ko/vacuum.md) | 2 |
| [볼트 체결](docs/formulas/ko/joint.md) | 7 | [용접](docs/formulas/ko/weld.md) | 2 |
| [구조·진동](docs/formulas/ko/structure.md) | 7 | [브레이스 보강](docs/formulas/ko/brace.md) | 1 |
| [압력용기](docs/formulas/ko/pressure.md) | 6 | [컨베이어](docs/formulas/ko/conveyor.md) | 1 |
| [피로](docs/formulas/ko/fatigue.md) | 5 | [커플링](docs/formulas/ko/coupling.md) | 1 |
| [구름 베어링](docs/formulas/ko/bearing.md) | 5 | [전기](docs/formulas/ko/electrical.md) | 1 |
| [축 설계](docs/formulas/ko/shaft.md) | 5 | [그리퍼](docs/formulas/ko/gripper.md) | 1 |
| [브레이크](docs/formulas/ko/brake.md) | 4 | [조명](docs/formulas/ko/lighting.md) | 1 |
| [형상](docs/formulas/ko/geometry.md) | 4 | [광학](docs/formulas/ko/optics.md) | 1 |
| [단면 성질](docs/formulas/ko/section.md) | 4 | [랙·피니언](docs/formulas/ko/rack-pinion.md) | 1 |
| [끼워맞춤·공차](docs/formulas/ko/fit.md) | 3 | [회전축](docs/formulas/ko/rotary.md) | 1 |
| [LM 가이드](docs/formulas/ko/linear-guide.md) | 3 | [완충기](docs/formulas/ko/shock.md) | 1 |

기계설계 분야(보부터 진동까지)는 서로 이어져서, 채팅 답변이 보통 짐작으로 끝내는 질문에
계산으로 답합니다. 예를 들어 *"축이 멈출 때 이 문형 프레임이 흔들리나?"*:

```text
section.rectangular-tube   알루미늄 각관 130×130×4 mm        → I = 5.34×10⁶ mm⁴
beam.cantilever-end-load   2 m 기둥 2개                      → k = 276 N/mm
structure.single-dof-frequency  프레임 위 80 kg             → fn = 9.35 Hz
vibration.residual-after-pulse  150 N, 가속 0.2 s           → 잔류 진동 0.43 mm
                                (가속 0.214 s              → 거의 0)
vibration.settling-time   감쇠비 3 %(가정값), 0.05 mm까지   → 1.2 s
```

제목·요약·가정은 영어이고 한국어 제목이 함께 있으며, 검색은 영어와 한국어 단어를 모두 찾습니다. 카탈로그에는
입력 계약이 아직 완성되지 않은 공식 21개가 더 있으며, 이들은 모델에 제공하지 않습니다.

## 레포 구조

```text
mechcalc-mcp/
├── pyproject.toml          패키지 정보, `mechcalc-mcp` 실행 진입점, ruff/pytest 설정
├── uv.lock
├── docs/
│   ├── formulas/           공식 레퍼런스, 분야별 한 페이지 (자동 생성)
│   └── examples/calculation-sheet.md    calculation_report로 만든 계산서 예시
├── src/mechcalc/
│   ├── mcp_server.py       MCP 도구와 리소스, stdio/HTTP 진입점
│   ├── adapter.py          모델이 다루는 형식: "10 mm" 입력, "=step.output" 참조,
│   │                       빈칸 템플릿, ASCII 단위 표기, 읽기 쉬운 결과
│   ├── report.py           계산서, 재현 블록과 그 검증
│   ├── sheet.py, sheet.css 계산서 양식과 Markdown·HTML·CSV·JSON 출력
│   ├── sweep.py            범위 탐색, 판정 조건, 경계 이분법
│   ├── engine.py           입력 검사와 출처 기록, 단일 공식, 체인, 단위 환산
│   ├── catalog.py          키워드 검색과 한 줄짜리 공식 목록
│   ├── docs.py             카탈로그에서 docs/formulas 생성
│   ├── formulas/           공식, 분야별 모듈 하나씩: ballscrew, bearing, servo, motion,
│   │                       pneumatic, vacuum, structure, transmission, common_fluid,
│   │                       handbook_* ... (helpers.py가 모든 공식의 입력을 읽음)
│   ├── units.py            물리량 종류, 단위 표기, SI 환산
│   ├── dimensions.py       표에 없는 조합 단위를 차원으로 읽는 단위 대수
│   ├── values.py           결과 값의 타입과 표시 방식
│   ├── checks.py           통과/실패 판정 값
│   ├── registry.py         공식 등록과 조회
│   ├── verification.py     공식별 검증 상태, 출처, 적용 조건, 한계
│   ├── verification_design.py   보·단면·기둥·축·피로·진동·브레이스 공식의 검증 기록(쪽 단위 출처)
│   ├── verification_*.py   기어, 벨트·체인, 체결, 스프링·끼워맞춤, 클러치·브레이크·플라이휠·미끄럼 베어링의 검증 기록
│   └── numeric.py          예외 없는 산술과 정확한 숫자 표기
└── tests/
    ├── test_mcp_server.py  stdio로 도구 전체, 입력 해석, 단위 표기를 끝까지 확인
    ├── test_golden.py      모든 공식과 보조 함수 호출 약 10,800건 재생
    ├── test_engine.py      기본값, 조건부 입력, 허용값, 단위 접두어, 한계 처리
    ├── test_design_formulas.py  기계설계 공식의 손계산·공개 예제 대조
    ├── test_sheet.py       모든 내보내기 형식의 섹션이 같은지, 샘플이 최신인지 확인
    ├── test_units_coverage.py  같은 물리량의 모든 단위 쌍 변환, 조합 단위 변환과 거부 사유
    ├── test_*_formulas.py  기어, 벨트·체인, 체결, 스프링·끼워맞춤, 마찰 전동 공식의 같은 대조
    ├── test_docs.py        docs/formulas가 카탈로그 생성 결과와 같은지 확인
    ├── test_baseline.py    단일 계산, 체인, 검색, 단위 환산 약 4,600건 재생
    └── fixtures/           녹화한 호출(gzip JSON)
```

요청은 `MCP 클라이언트 → mcp_server.py → adapter / report / sweep → engine → formulas`
순서로 갔다가 돌아옵니다. `engine.py` 위 계층은 공학 수치를 계산하지 않습니다. 입력을
해석하고, 범위 탐색의 점을 고르고, 결과를 정리할 뿐이며 모든 값은 공식이 냅니다.

## 검증 방법

모든 공식은 먼저 기준 예제로 확인했고, 그 호출을 녹화해 두었습니다. `tests/test_golden.py`가
그중 약 10,800건(공식 전부와 단위·값·판정 보조 함수, 거부해야 하는 입력 포함)을 재생해
상대오차 1e-11 안에서 비교합니다. `tests/test_baseline.py`는 단일 계산, 체인, 검색, 단위 환산
약 4,600건을 재생하며, 입력 출처와 단계마다 값을 대입한 식까지 비교합니다. 기계설계 공식은
`tests/test_design_formulas.py`와 `tests/test_*_formulas.py`가 손계산 예제와 공개 예제(Shigley,
NPTEL, KHK, Gates 등. 공식 60개가 인쇄된 예제를 재현)를 모델이 부르는 MCP 도구 그대로 대조합니다.
출처에 인쇄된 숫자가 그 출처의 식과 어긋나면 검증 기록의 method에 적어 두었습니다.

체인 ID는 입력을 정규화한 JSON의 sha256 해시이고, 계산서의 지문(fingerprint)은 정확한 출력의
해시입니다. 그래서 다시 계산한 계산서는 그대로 일치하거나, 무엇이 바뀌었는지 드러납니다.

```bash
uv sync
uv run pytest -q        # 녹화 호출 대조 + stdio MCP 전 구간 테스트(438개)
uv run ruff check .
```

## 기여하기

이슈와 PR 모두 환영합니다. 틀린 결과, 받아들이지 않는 단위, 필요한 공식 무엇이든 좋습니다.
문제가 된 호출을 함께 적어 주세요. 새 공식에는 `verification_design.py`의 쪽 단위 출처 검증
기록과 손계산 테스트가 필요합니다. 보내기 전에 `uv run pytest -q`, `uv run ruff check .`,
`uv run python -m mechcalc.docs`를 돌려 주세요.

## 주의

설계 선정을 돕는 도구이지, 인증된 설계 도구가 아닙니다. 무언가를 만들기 전에 결과와 고른
부품의 제조사 정격을 확인하세요. `review_required`나 `estimate_only` 등급의 결과는 특히
주의해서 보세요.

## 라이선스

[MIT](LICENSE)
