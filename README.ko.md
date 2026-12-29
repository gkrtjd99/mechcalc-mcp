<h1 align="center">mechcalc-mcp</h1>

<p align="center">
  <strong>기계설계 공식 262개를 Claude·ChatGPT 같은 LLM이 도구로 쓰게 해 주는 MCP 서버입니다.</strong><br>
  결과는 출처·가정값·재현 블록이 붙은 계산서로 나옵니다.
</p>

<p align="center">
  <a href="https://pypi.org/project/mechcalc-mcp/"><img src="https://img.shields.io/pypi/v/mechcalc-mcp" alt="PyPI"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.11%2B-3776AB" alt="Python 3.11+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT"></a>
  <a href="https://modelcontextprotocol.io"><img src="https://img.shields.io/badge/MCP-server-6E56CF" alt="MCP server"></a>
  <img src="https://img.shields.io/badge/formulas-262-orange" alt="공식 262개">
  <img src="https://img.shields.io/badge/runtime%20deps-mcp%20only-lightgrey" alt="의존성: mcp만">
</p>

<p align="center"><a href="README.md">English</a> · <a href="docs/formulas/ko/README.md">공식 레퍼런스</a> · <a href="docs/how-it-works.ko.md">작동 방식</a></p>

<p align="center">
  <img src="docs/assets/sheet-ko.png" width="640" alt="계산서: 주요 결과, 입력마다 구분, 확인 필요 값">
</p>

## 기능

- **공식 262개:** 볼스크류, 서보 선정, 베어링, LM 가이드, 감속기, 공압, 유체, 보, 축, 피로,
  열전달, 응력 해석, 기어, 벨트·체인, 볼트, 스프링, 끼워맞춤, 브레이크, 가공 등.
- **계산서 내보내기:** Markdown, HTML(PDF로 인쇄), CSV, JSON. 한국어·영어.
- **입력마다 구분 표시:** 제공값·가정값·규격값·기본값·연결값. 가정값은 "확인 필요"에 모입니다.
- **범위 탐색과 역산:** 한계를 넘는 지점 찾기, 목표값 역산, 2차원 격자 탐색.
- **규격·재질 표:** 나사, 키, 체인, 벨트 치수와 재질 27종의 물성. 값마다 출처가 붙습니다.
- **단위:** 같은 물리량이면 어떤 단위든, 조합 단위는 차원으로 변환. 게이지압과 절대압은 섞지
  않습니다.
- **오프라인, 결정적:** 순수 Python. 네트워크·API 키가 필요 없고, 같은 입력은 항상 같은 계산서를
  냅니다.

## 설치

[uv](https://docs.astral.sh/uv/)와 Python 3.11 이상이 필요합니다.

**Claude Code**

```bash
claude mcp add mechcalc -- uvx mechcalc-mcp
```

**Claude Desktop** (`claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "mechcalc": {
      "command": "uvx",
      "args": ["mechcalc-mcp"]
    }
  }
}
```

uvx는 받은 패키지를 캐시합니다. 새 릴리스를 받으려면 `uvx mechcalc-mcp@latest`를 한 번 실행하고,
`main` 최신본은 `uvx --from git+https://github.com/gkrtjd99/mechcalc-mcp mechcalc-mcp`로 씁니다.

**ChatGPT 등 원격 클라이언트:** HTTP로 띄우고 HTTPS로 노출한 뒤(리버스 프록시나 터널),
`https://<host>/mcp`를 커넥터로 추가합니다.

```bash
uvx mechcalc-mcp --http --host 0.0.0.0 --port 8000
```

## 사용 예

### 공식을 이어 계산서로

```text
사용자:  리드 10 mm 볼스크류로 300 N을 밀고, 5:1 감속기에 Kt = 0.5 N·m/A 모터를 쓰면
         전류는 얼마나 흐르나요? 계산서도 주세요.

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

계산서에는 `screw.efficiency = 0.9`가 "확인 필요"에 올라가고, 아직 검토가 필요한 공식도 표시됩니다.
[계산서 전체](docs/templates/ko/sheet.md)

### 한계가 깨지는 지점 찾기

```text
사용자:  골지름 12 mm, 고정-지지에서 위험속도를 3000 rpm 이상으로 유지하려면 경간을
         어디까지 늘릴 수 있나요?

Claude:  → sweep  vary "cs.supportSpanA" from "400 mm" to "1200 mm", 9 points,
                  check cs.criticalSpeed at_least "3000 rpm"
```

| 경간 supportSpanA [mm] | 400 | 600 | 700 | 800 | 1000 | 1200 |
|---|---|---|---|---|---|---|
| 위험속도 [rpm] | 11325 | 5033 | 3698 | 2831 | 1812 | 1258 |
| ≥ 3000 rpm | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ |

경계: **777.17 mm**. 격자에서 어림한 값이 아니라 이분법으로 찾은 값입니다.

### 파일로 넘기기

```text
calculation_report(steps, format="html", language="ko", header={"document": "CALC-Z-001"})
```

어느 형식이든 섹션이 같습니다. 표제란, 주요 결과, 입력 목록, 확인 필요, 검토 메모, 공식별
계산, 참고문헌, 재현. [템플릿과 샘플](docs/templates/README.md)

모델 없이도 됩니다.

```bash
mechcalc-mcp report chain.json --format html --lang ko -o sheet.html
mechcalc-mcp verify sheet.json
```

역산, 2차원 격자, 프레임 진동 체인 같은 예시는 [작동 방식](docs/how-it-works.ko.md#추가-예시)에 있습니다.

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

입력은 엔지니어가 종이에 쓰듯 적습니다: `"12 mm"`, `"6 bar(g)"`,
`"0.9 (assumed: 일반적인 효율)"`, `"=screw.loadTorque"`. 자세한 내용은
[모델이 쓰기 쉬운 입력](docs/how-it-works.ko.md#모델이-쓰기-쉬운-입력)을 보세요.

## 공식

공식마다 적용 조건, 한계, 출처, 검증 등급이 붙습니다.

| 등급 | 공식 수 | 뜻 |
|---|---|---|
| `source_verified` | 82 | 인용한 출처와 식을 대조함 |
| `golden_tested` | 149 | 기준 예제로 시험함 |
| `review_required` | 23 | 구현됨, 식 단위 검토 대기 |
| `estimate_only` | 8 | 대략적인 선정용 추정 |

<details>
<summary>분야 44개 전체</summary>

| 분야 | 공식 수 | 분야 | 공식 수 |
|---|---|---|---|
| [유체·배관](docs/formulas/ko/fluid.md) | 34 | [형상](docs/formulas/ko/geometry.md) | 4 |
| [일반 역학](docs/formulas/ko/mechanics.md) | 28 | [감속기](docs/formulas/ko/gearbox.md) | 3 |
| [볼스크류](docs/formulas/ko/ballscrew.md) | 20 | [롤러 체인](docs/formulas/ko/chain.md) | 3 |
| [공압](docs/formulas/ko/pneumatic.md) | 11 | [진공](docs/formulas/ko/vacuum.md) | 3 |
| [기어](docs/formulas/ko/gear.md) | 10 | [플라이휠](docs/formulas/ko/flywheel.md) | 3 |
| [보](docs/formulas/ko/beam.md) | 10 | [기둥·좌굴](docs/formulas/ko/column.md) | 2 |
| [볼트 체결](docs/formulas/ko/joint.md) | 10 | [미끄럼 베어링](docs/formulas/ko/plain-bearing.md) | 2 |
| [구조·진동](docs/formulas/ko/structure.md) | 9 | [용접](docs/formulas/ko/weld.md) | 2 |
| [서보 모터·드라이버](docs/formulas/ko/servo.md) | 9 | [이송 나사](docs/formulas/ko/screw.md) | 2 |
| [스프링](docs/formulas/ko/spring.md) | 9 | [클러치](docs/formulas/ko/clutch.md) | 2 |
| [압력용기](docs/formulas/ko/pressure.md) | 9 | [키·핀](docs/formulas/ko/key.md) | 2 |
| [운동 프로파일](docs/formulas/ko/motion.md) | 9 | [광학](docs/formulas/ko/optics.md) | 1 |
| [가공](docs/formulas/ko/machining.md) | 8 | [그리퍼](docs/formulas/ko/gripper.md) | 1 |
| [벨트·풀리](docs/formulas/ko/belt.md) | 8 | [랙·피니언](docs/formulas/ko/rack-pinion.md) | 1 |
| [축 설계](docs/formulas/ko/shaft.md) | 6 | [브레이스 보강](docs/formulas/ko/brace.md) | 1 |
| [피로](docs/formulas/ko/fatigue.md) | 6 | [완충기](docs/formulas/ko/shock.md) | 1 |
| [구름 베어링](docs/formulas/ko/bearing.md) | 5 | [이송 구동](docs/formulas/ko/drive.md) | 1 |
| [끼워맞춤·공차](docs/formulas/ko/fit.md) | 5 | [전기](docs/formulas/ko/electrical.md) | 1 |
| [진동](docs/formulas/ko/vibration.md) | 5 | [조명](docs/formulas/ko/lighting.md) | 1 |
| [LM 가이드](docs/formulas/ko/linear-guide.md) | 4 | [커플링](docs/formulas/ko/coupling.md) | 1 |
| [단면 성질](docs/formulas/ko/section.md) | 4 | [컨베이어](docs/formulas/ko/conveyor.md) | 1 |
| [브레이크](docs/formulas/ko/brake.md) | 4 | [회전축](docs/formulas/ko/rotary.md) | 1 |

</details>

[공식 레퍼런스](docs/formulas/ko/README.md)([English](docs/formulas/README.md))에 공식마다 식, 입력의
단위와 기본값, 출력, 가정, 한계, 출처, 채워 넣는 템플릿이 있습니다. 코드에서 생성하며, 코드와
어긋나면 테스트가 실패합니다.

## 개발

```bash
uv sync
uv run pytest -q        # 테스트 1279개: 녹화 호출 대조, stdio MCP 전 구간
uv run ruff check .
uv run python -m mechcalc.docs   # docs/formulas와 샘플 계산서 다시 생성
```

코드 구조와 검증 방법은 [작동 방식](docs/how-it-works.ko.md#레포-구조)에 있습니다.

## 기여하기

이슈와 PR 모두 환영합니다. 틀린 결과, 받아들이지 않는 단위, 필요한 공식 무엇이든 좋습니다.
문제가 된 호출을 함께 적어 주세요. 새 공식에는 쪽 단위 출처가 붙은 검증 기록과 손계산 테스트가
필요합니다.

## 주의

설계 선정을 돕는 도구이지, 인증된 설계 도구가 아닙니다. 무언가를 만들기 전에 결과와 고른 부품의
제조사 정격을 확인하세요. `review_required`나 `estimate_only` 등급의 결과는 특히 주의해서 보세요.

## 라이선스

[MIT](LICENSE)
