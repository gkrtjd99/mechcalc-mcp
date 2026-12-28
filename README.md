# mechcalc-mcp

**Mechanical-design calculations your LLM can cite, sweep and hand over as a calculation
sheet. An MCP server.**

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![MCP server](https://img.shields.io/badge/MCP-server-6E56CF)](https://modelcontextprotocol.io)
![formulas](https://img.shields.io/badge/formulas-212-orange)
![dependencies](https://img.shields.io/badge/runtime%20deps-mcp%20only-lightgrey)

[한국어](README.ko.md)

Ask a chat model to size a ball screw and it will write some Python and give you a number.
The number may well be right. What you don't get is what a design review asks for: which
formula and under which conditions, which inputs were given and which the model chose itself,
where the formula comes from, how far the result can be trusted, and a way to get the same
answer next week.

`mechcalc` gives the model 212 machine-design and factory-automation formulas (ball screws,
servo sizing, bearings, linear guides, gearboxes, pneumatics, vacuum, fluids, pressure vessels,
beams, sections, columns, shafts, fatigue, frame vibration, bracing, gears, belts and chains,
power screws, bolted joints, keys, welds, springs, fits, clutches, brakes, flywheels, plain bearings),
each with a declared contract, and three things a chat answer cannot provide:

- **Calculation sheets you can recompute.** One call turns a chain of formulas into a
  Markdown calculation sheet. Every input is labelled given, assumed, formula default or taken
  from an earlier step, and every formula comes with its LaTeX, substituted expression,
  limitations and sources. The sheet ends with a replay block. Anyone can recompute it and
  check that the same engine gives exactly the same numbers. [Example sheet](docs/examples/calculation-sheet.md)
- **Sweeps with exact limits.** Vary one input over a range, recompute the whole chain at
  every point, and find where a limit is crossed by bisection. You get "the span may be up to
  777.17 mm", not "somewhere between 700 and 800".
- **Assumptions kept apart from facts.** A value the model chose is written
  `"0.9 (assumed: typical ball screw efficiency)"`, and it stays marked in every result and on
  the sheet. The sheet lists those values under "Assumed values" for someone to confirm.

It works with Claude (Desktop, Code, claude.ai connectors), ChatGPT connectors and any other
MCP client.

**Contents:** [Install](#install) · [Made to be easy for a model to use](#made-to-be-easy-for-a-model-to-use) · [Tools](#tools) · [What the engine guarantees](#what-the-engine-guarantees) · [Formula reference](#formula-reference) · [Repository layout](#repository-layout) · [How it was verified](#how-it-was-verified) · [Contributing](#contributing)

## Install

Requires [uv](https://docs.astral.sh/uv/). Python 3.11+.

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

**ChatGPT and other remote clients**: run the streamable HTTP transport and expose it over HTTPS
(behind a reverse proxy or a tunnel), then add `https://<host>/mcp` as a connector.

```bash
uvx --from git+https://github.com/gkrtjd99/mechcalc-mcp mechcalc-mcp --http --host 0.0.0.0 --port 8000
```

## Made to be easy for a model to use

Inputs are written the way an engineer writes them on paper, not as nested JSON:

```json
{
  "formula_id": "ballscrew.critical-speed-envelope.v2",
  "inputs": {
    "rootDiameter": "12 mm",
    "supportSpanA": "800 mm",
    "supportType": "fixed-supported",
    "supportCoefficient": "15.1 (assumed: catalog coefficient)"
  }
}
```

- `search_formulas` returns a **fill-in template** with each hit, for example
  `{"rootDiameter": "? mm", "supportType": "fixed-free | supported-supported | …",
  "supportSpanB": "? mm (only when supportType = fixed-fixed)"}`. The model only replaces the `?`.
- Any unit of the right kind works (`0.47 in`, `1500 rpm`, `6 bar(g)`), and ASCII spellings
  such as `N*m`, `kg*m^2`, `N/mm2`, `um` and `degC` are accepted.
- In a chain, `"=screw.loadTorque"` feeds an earlier step's output into an input, like a
  spreadsheet reference.
- Results come back readable (`"criticalSpeed": "2831 rpm (296.5 rad/s)"`), with the exact SI
  values next to them.
- When a call is wrong, the error says how to write it correctly (`lead: could not read 'ten mm';
  write it like '? mm'`), so the model can fix the call on its next try.

## Tools

| tool | what it does |
|---|---|
| `search_formulas(query)` | keyword search in English or Korean; formula ids with fill-in templates |
| `describe_formula(formula_id)` | everything about a formula: input kinds, allowed values, conditions, LaTeX, assumptions, applicability, sources |
| `calculate(formula_id, inputs)` | evaluate one formula |
| `calculate_chain(steps)` | evaluate up to 32 formulas whose outputs feed later inputs; units carry through exactly |
| `sweep(steps, vary, start, stop, points?, scale?, track?, checks?, format?)` | recompute a chain over a range of one input; tabulate outputs; find where each check starts or stops holding; `format` json, markdown or csv |
| `solve(steps, vary, output, target, low, high, relation?, tolerance?, points?)` | find every value of one input in [low, high] where an output equals a target (or an at_most / at_least target starts holding); each root with its bracket and a chain ready for `calculation_report` |
| `sweep_grid(steps, vary_x, x_range, vary_y, y_range, track, checks?)` | recompute a chain on a 2-D grid of two inputs (≤ 400 points); a table per output (rows y, columns x) and a ✓/✗ map per check |
| `calculation_report(steps, title?, format?, language?, header?)` | calculation sheet with a replay block, as Markdown, HTML (prints to PDF), CSV or JSON, in English or Korean |
| `verify_calculation(replay)` | recompute a sheet's replay block; report whether inputs and exact outputs still match |
| `convert_unit(value, to_unit)` | any unit of the same quantity: `"10 kgf*cm"` → `N·m`, `"20 °C"` → `K`, `"29000 ksi"` → `GPa`; compound units by their dimensions (`"1 N*m*s"` → `kg*m^2/s`); gauge and absolute pressure kept apart, rpm never turned into Hz |
| `lookup_standard(table?, key?)` | standard-part rows with their source: metric threads, parallel keys, roller chains, timing belts, V-belts |
| `lookup_material(name?, property?)` | sourced E, yield/tensile strength, density and more for common steels, stainless, aluminium, brass, cast iron and plastics, as input-ready values |

Resource `mechcalc://formulas` lists every formula on one line each: `id | title | inputs[unit] -> outputs`.

`lookup_standard("metric-thread", "M10")` returns `"1.5 mm (standard: ISO 261/262 coarse pitch, M10)"`;
paste it into `calculate` and the sheet lists it as a standard value, not an assumption. Each row
cites the openly accessible document and page or table it was read from.

`lookup_material("S45C", "yieldStrength")` returns values like `"… MPa (standard: S45C-N minimum, …)"`: each says whether it is a data-sheet typical or a specified minimum, its condition and the page it came from. KS/JIS and AISI/AA grades are only approximately equivalent.

### Example: a chain and its sheet

```text
You:     A ball screw with a 10 mm lead pushes against 300 N. With a 5:1 gearbox
         and a motor with Kt = 0.5 N·m/A, what current does the motor draw?
         Give me the calculation sheet.

Claude:  → calculation_report
           screw   ballscrew.load-torque.v2      300 N, 10 mm, "0.9 (assumed: typical ball screw)"
           gear    gearbox.kinematics.v1         loadTorque "=screw.loadTorque", ratio 5, η 0.95
           current servo.current-from-torque.v1  torque "=gear.motorLoadTorque", Kt "0.5 N*m/A"
```

| step | result | value |
|---|---|---|
| screw | loadTorque | 0.5305 N·m |
| gear | motorLoadTorque | 0.1117 N·m |
| current | **current** | **0.2234 A** |

The sheet then lists `screw.efficiency = 0.9` under assumed values. It notes that the gearbox
and current formulas are marked `review_required`, and walks through each formula.
[Full sheet](docs/examples/calculation-sheet.md)

### Example: where does a limit fail?

```text
You:     For a 12 mm root diameter, fixed-supported, how long can the span be if the
         screw must stay above 3000 rpm critical speed?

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

`boundaries: ["777.1744 mm"]`, `brackets: [[777.17436…, 777.17436…]]`. The engine located the crossing by bisection; it was not read off the grid.

### Example: solve and a 2-D grid

```text
→ solve  vary "b.loadPosition", output "b.maximumBendingMoment", target "160 N*m", 10..990 mm
  roots: 200 mm, 800 mm (each with its bracket and ready-to-report steps)
→ sweep_grid  x cs.supportSpanA 400..1200 mm (5), y cs.rootDiameter 10..16 mm (4),
              check cs.criticalSpeed at_least "3000 rpm"
  map: ["✓✓✗✗✗", "✓✓✗✗✗", "✓✓✓✗✗", "✓✓✓✗✗"]   (rows y, columns x)
```

### Example: hand over the sheet as a file

Every sheet has the same sections in every format: title block (with empty sign-off boxes),
key results, input register (given / assumed / standard / default / linked), values to
confirm, review notes, one block per formula, references, replay.
[Templates and samples](docs/templates/README.md)

```text
calculation_report(steps, format="html", language="ko", header={"document": "CALC-Z-001"})
sweep(steps, …, format="csv")
```

```csv
section,step,item,value,unit,si_value,si_unit,provenance,note
input,screw,efficiency,0.9,,0.9,1,assumed,typical ball screw
input,gear,loadTorque,0.5305,N·m,0.5305164769729844,N·m,linked,screw.loadTorque
```

The same works without a model: `mechcalc-mcp report chain.json --format html -o sheet.html`,
and `mechcalc-mcp verify sheet.json` recomputes a JSON sheet.

## What the engine guarantees

- **The model does no arithmetic.** Every number comes from a formula in this package, along with the
  substituted expression and its intermediate steps.
- **Units are part of the value.** Inputs are converted to SI exactly once. Gauge and absolute
  pressure are never converted into each other without the information that would take.
- **Each formula states its limits.** Applicability, limitations, source locators
  (manufacturer technical documents, NASA, OpenStax, ASME section references…) and a
  verification level:

  | status | formulas | meaning |
  |---|---|---|
  | `source_verified` | 60 | equation checked against its cited source |
  | `golden_tested` | 120 | tested against worked reference cases |
  | `review_required` | 24 | implemented, equation-level review pending |
  | `estimate_only` | 8 | rough sizing estimate only |

- **Deterministic and offline.** Pure Python with no dependencies apart from the MCP SDK. It
  makes no network calls, reads no files and needs no API keys. The same input always gives
  the same output, which is what makes the replay block work.

## Formula reference

[docs/formulas](docs/formulas/README.md) documents every formula: what it computes, the
equation, each input with its unit and whether it is required (with defaults and allowed
values), the outputs, assumptions, applicability, limitations, the source it was checked
against, and a fill-in template for `calculate`. The pages are generated from the catalog
(`uv run python -m mechcalc.docs`) and a test fails if they fall behind the code.
A Korean edition is in [docs/formulas/ko](docs/formulas/ko/README.md).

| family | formulas | family | formulas |
|---|---|---|---|
| [fluids and piping](docs/formulas/fluid.md) | 24 | [roller chains](docs/formulas/chain.md) | 3 |
| [general mechanics](docs/formulas/mechanics.md) | 24 | [vibration](docs/formulas/vibration.md) | 3 |
| [ball screws](docs/formulas/ballscrew.md) | 19 | [clutches](docs/formulas/clutch.md) | 2 |
| [gears](docs/formulas/gear.md) | 9 | [columns and buckling](docs/formulas/column.md) | 2 |
| [pneumatics](docs/formulas/pneumatic.md) | 9 | [flywheels](docs/formulas/flywheel.md) | 2 |
| [beams](docs/formulas/beam.md) | 8 | [gearboxes](docs/formulas/gearbox.md) | 2 |
| [belts and pulleys](docs/formulas/belt.md) | 8 | [keys and pins](docs/formulas/key.md) | 2 |
| [motion profiles](docs/formulas/motion.md) | 8 | [plain bearings](docs/formulas/plain-bearing.md) | 2 |
| [servo motors and drives](docs/formulas/servo.md) | 8 | [power screws](docs/formulas/screw.md) | 2 |
| [springs](docs/formulas/spring.md) | 8 | [vacuum](docs/formulas/vacuum.md) | 2 |
| [bolted joints](docs/formulas/joint.md) | 7 | [welds](docs/formulas/weld.md) | 2 |
| [structures and vibration](docs/formulas/structure.md) | 7 | [bracing](docs/formulas/brace.md) | 1 |
| [pressure vessels](docs/formulas/pressure.md) | 6 | [conveyors](docs/formulas/conveyor.md) | 1 |
| [fatigue](docs/formulas/fatigue.md) | 5 | [couplings](docs/formulas/coupling.md) | 1 |
| [rolling bearings](docs/formulas/bearing.md) | 5 | [electrical](docs/formulas/electrical.md) | 1 |
| [shaft design](docs/formulas/shaft.md) | 5 | [grippers](docs/formulas/gripper.md) | 1 |
| [brakes](docs/formulas/brake.md) | 4 | [lighting](docs/formulas/lighting.md) | 1 |
| [geometry](docs/formulas/geometry.md) | 4 | [optics](docs/formulas/optics.md) | 1 |
| [section properties](docs/formulas/section.md) | 4 | [rack and pinion](docs/formulas/rack-pinion.md) | 1 |
| [fits and tolerances](docs/formulas/fit.md) | 3 | [rotary shafts](docs/formulas/rotary.md) | 1 |
| [linear guides](docs/formulas/linear-guide.md) | 3 | [shock absorbers](docs/formulas/shock.md) | 1 |

The machine-design families (beams to vibration) chain into questions a chat answer usually
only guesses at, such as *"will this gantry frame shake when the axis stops?"*:

```text
section.rectangular-tube   130×130×4 mm aluminium tube      → I = 5.34×10⁶ mm⁴
beam.cantilever-end-load   two 2 m posts                    → k = 276 N/mm
structure.single-dof-frequency  80 kg on the frame          → fn = 9.35 Hz
vibration.residual-after-pulse  150 N for a 0.2 s ramp      → 0.43 mm ringing
                                (a 0.214 s ramp            → about 0)
vibration.settling-time   3 % damping (assumed), 0.05 mm   → 1.2 s to settle
```

Titles, summaries and assumptions are in English, with Korean titles alongside; search
matches English or Korean words. The catalog holds 21 more formulas whose input contract is
not complete yet; they are not offered to the model.

## Repository layout

```text
mechcalc-mcp/
├── pyproject.toml          package metadata, `mechcalc-mcp` entry point, ruff/pytest settings
├── uv.lock
├── docs/
│   ├── formulas/           the formula reference, one page per family (generated)
│   └── examples/calculation-sheet.md    a sheet produced by calculation_report
├── src/mechcalc/
│   ├── mcp_server.py       the MCP tools and resource, stdio/HTTP entry point
│   ├── adapter.py          model-facing formats: "10 mm" inputs, "=step.output" references,
│   │                       fill-in templates, ASCII unit spellings, readable results
│   ├── report.py           calculation sheets, replay blocks and their verification
│   ├── sheet.py, sheet.css the sheet layout and its Markdown, HTML, CSV and JSON renderers
│   ├── sweep.py            parameter sweeps, checks and boundary bisection
│   ├── engine.py           input checks and provenance, one formula, chains, unit conversion
│   ├── catalog.py          keyword search and the one-line formula index
│   ├── docs.py             generates docs/formulas from the catalog
│   ├── formulas/           the formulas, one module per domain: ballscrew, bearing, servo,
│   │                       motion, pneumatic, vacuum, structure, transmission, common_fluid,
│   │                       handbook_* ... (helpers.py reads typed inputs for all of them)
│   ├── units.py            quantity kinds, unit spellings, conversion to and from SI
│   ├── dimensions.py       unit algebra for compound units the table does not list
│   ├── values.py           typed result values and how they print
│   ├── checks.py           pass/fail check values
│   ├── registry.py         formula registration and lookup
│   ├── verification.py     per-formula verification status, sources, applicability, limits
│   ├── verification_design.py   the same records for beams, sections, columns, shafts,
│   │                       fatigue, vibration and bracing, with page-level locators
│   ├── verification_*.py   records for gears, belts and chains, fastening, springs and fits,
│   │                       clutches, brakes, flywheels and plain bearings
│   └── numeric.py          total arithmetic (no exceptions) and exact number printing
└── tests/
    ├── test_mcp_server.py  end to end over stdio: every tool, input parsing, unit spellings
    ├── test_golden.py      replays ~10,800 recorded calls to every formula and helper
    ├── test_engine.py      defaults, conditional inputs, allowed values, unit prefixes, limits
    ├── test_design_formulas.py  hand-worked and published examples for the machine-design formulas
    ├── test_sheet.py       every export format has the same sections; samples are current
    ├── test_units_coverage.py  every unit converts to every other of its quantity; compound units
    ├── test_*_formulas.py  the same for gears, belt_chain, fastening, spring_fit, friction_drive
    ├── test_docs.py        docs/formulas matches what the catalog generates
    ├── test_baseline.py    replays ~4,600 recorded evaluations, chains, searches, conversions
    └── fixtures/           the recordings, gzip JSON
```

A request goes `MCP client → mcp_server.py → adapter / report / sweep → engine → formulas`
and back. The layers above `engine.py` never compute an engineering number. They parse
inputs, choose the points of a sweep and format results; every value comes from a formula.

## How it was verified

Every formula was first checked against worked reference cases, and those calls were
recorded. `tests/test_golden.py` replays about 10,800 of them (each formula and the unit,
value and check helpers, including the inputs that must be rejected) and compares results
to 1e-11 relative. `tests/test_baseline.py` replays about 4,600 full evaluations, chains,
searches and unit conversions, down to the input provenance and the substituted expression
of each step. The machine-design formulas are checked by `tests/test_design_formulas.py` and
`tests/test_*_formulas.py` against hand-worked cases and published worked examples (Shigley,
NPTEL, KHK, Gates and others: 60 formulas reproduce a printed example), through the same MCP
tools a model calls. Where a source's printed number disagrees with its own equation, the
record's method says so.

Chain ids are sha256 hashes of the canonical JSON of the inputs, and a sheet's fingerprint is
the hash of its exact outputs, so a recomputed sheet either matches or shows what changed.

```bash
uv sync
uv run pytest -q        # recorded calls + MCP end to end over stdio (438 tests)
uv run ruff check .
```

## Contributing

Issues and pull requests are welcome: a wrong result, a unit that is not accepted, a formula
you need. Please include the call that went wrong. A new formula needs a verification record
with page-level sources in `verification_design.py` and a hand-worked test; run
`uv run pytest -q`, `uv run ruff check .` and `uv run python -m mechcalc.docs` before sending it.

## Disclaimer

This is a sizing aid, not a certified design tool. Check the results, and the
manufacturer's ratings for the parts you select, before you build anything. Pay particular
attention to results marked `review_required` or `estimate_only`.

## License

[MIT](LICENSE)
