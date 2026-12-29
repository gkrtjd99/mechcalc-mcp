# mechcalc 작동 방식

[English](how-it-works.md) · [README](../README.ko.md)

README 뒤의 자세한 내용입니다. 입력을 쓰는 법, 엔진이 보장하는 것, 추가 예시, 코드 구조, 검증 방법.

**목차:** [모델이 쓰기 쉬운 입력](#모델이-쓰기-쉬운-입력) · [규격값과 재질 값](#규격값과-재질-값) · [엔진이 보장하는 것](#엔진이-보장하는-것) · [추가 예시](#추가-예시) · [레포 구조](#레포-구조) · [검증 방법](#검증-방법)

## 모델이 쓰기 쉬운 입력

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

## 규격값과 재질 값

리소스 `mechcalc://formulas`는 모든 공식을 한 줄씩 보여줍니다: `id | 제목 | 입력[단위] -> 출력`.

`lookup_standard("metric-thread", "M10")`은 `"1.5 mm (standard: ISO 261/262 coarse pitch, M10)"`을
돌려줍니다. 이 값을 `calculate`에 그대로 넣으면 계산서에 가정값이 아닌 규격값으로 표시됩니다.
행마다 공개 문서와 읽은 페이지·표가 출처로 붙습니다.

`lookup_material("S45C", "yieldStrength")`는 `"… MPa (standard: S45C-N minimum, …)"` 같은 값을 돌려줍니다. 값마다 데이터시트 대표값(typical)인지 규격 최솟값(minimum)인지, 조건, 출처 페이지가 붙습니다. KS/JIS와 AISI/AA 강종의 대응은 근사입니다.

## 엔진이 보장하는 것

- **모델은 계산하지 않습니다.** 모든 숫자는 이 패키지의 공식이 계산하고, 값을 대입한 식과 중간 단계가
  함께 나옵니다.
- **단위는 값의 일부입니다.** 입력은 SI로 한 번만 환산됩니다. 게이지압과 절대압은 필요한
  정보 없이 서로 바꾸지 않습니다.
- **공식마다 한계를 밝힙니다.** 적용 조건, 한계, 출처 위치(제조사 기술자료, NASA, OpenStax,
  ASME 조항 등)와 검증 등급이 함께 나옵니다.

  | 등급 | 공식 수 | 뜻 |
  |---|---|---|
  | `source_verified` | 77 | 인용한 출처와 식을 대조함 |
  | `golden_tested` | 123 | 기준 예제로 시험함 |
  | `review_required` | 22 | 구현됨, 식 단위 검토 대기 |
  | `estimate_only` | 8 | 대략적인 선정용 추정 |

- **결정적이고 오프라인입니다.** MCP SDK 말고는 의존성이 없는 순수 Python입니다. 네트워크를
  쓰지 않고, 파일을 읽지 않고, API 키도 필요 없습니다. 같은 입력은 항상 같은 결과를 내고,
  재현 블록은 이 성질 덕분에 동작합니다.

## 추가 예시

### 역산(solve)과 2차원 격자

```text
→ solve  vary "b.loadPosition", output "b.maximumBendingMoment", target "160 N*m", 10..990 mm
  roots: 200 mm, 800 mm (근마다 구간과 계산서에 바로 쓸 steps)
→ sweep_grid  x cs.supportSpanA 400..1200 mm (5), y cs.rootDiameter 10..16 mm (4),
              check cs.criticalSpeed at_least "3000 rpm"
  map: ["✓✓✗✗✗", "✓✓✗✗✗", "✓✓✓✗✗", "✓✓✓✗✗"]   (행 y, 열 x)
```

### 축이 멈출 때 흔들리는 프레임

기계설계 분야(보부터 진동까지)는 서로 이어서 *"축이 멈출 때 이 문형 프레임이 흔들리나?"* 같은
질문에 답할 수 있습니다.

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
│   ├── templates/          계산서 양식 규격과 형식별 샘플 (자동 생성)
│   ├── examples/calculation-sheet.md    calculation_report로 만든 계산서 예시
│   ├── assets/             README 스크린샷
│   └── how-it-works.ko.md  이 문서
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
uv run pytest -q        # 녹화 호출 대조 + stdio MCP 전 구간 테스트(1083개)
uv run ruff check .
```
