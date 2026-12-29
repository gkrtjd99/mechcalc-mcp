<h1 align="center">mechcalc-mcp</h1>

<p align="center">
  <strong>262 mechanical-design formulas as tools for Claude, ChatGPT and other LLMs.</strong><br>
  Results come back as calculation sheets with sources, assumptions and a replay block.
</p>

<p align="center">
  <a href="https://pypi.org/project/mechcalc-mcp/"><img src="https://img.shields.io/pypi/v/mechcalc-mcp" alt="PyPI"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/python-3.11%2B-3776AB" alt="Python 3.11+"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green" alt="License: MIT"></a>
  <a href="https://modelcontextprotocol.io"><img src="https://img.shields.io/badge/MCP-server-6E56CF" alt="MCP server"></a>
  <img src="https://img.shields.io/badge/formulas-262-orange" alt="262 formulas">
  <img src="https://img.shields.io/badge/runtime%20deps-mcp%20only-lightgrey" alt="Only dependency: mcp">
</p>

<p align="center"><a href="README.ko.md">한국어</a> · <a href="docs/formulas/README.md">Formula reference</a> · <a href="docs/how-it-works.md">How it works</a></p>

<p align="center">
  <img src="docs/assets/sheet-en.png" width="640" alt="A calculation sheet: key results, every input with its provenance, and the values to confirm">
</p>

## Features

- **262 formulas**: ball screws, servo sizing, bearings, linear guides, gearboxes, pneumatics,
  fluids, heat transfer, beams, shafts, stress analysis, fatigue, gears, belts and chains, bolts,
  springs, fits, brakes, machining and more.
- **Calculation sheets**: Markdown, HTML (prints to PDF), CSV or JSON, in English or Korean.
- **Every input labelled**: given, assumed, standard, default or linked. Assumed values are
  collected under "To confirm".
- **Sweeps and solving**: find where a limit is crossed, solve for a target, sweep a 2-D grid.
- **Standard and material tables**: threads, keys, chains, belts, and 27 materials, each value
  with its source.
- **Units**: any unit of a quantity, compound units by their dimensions. Gauge and absolute
  pressure are never mixed.
- **Offline and deterministic**: pure Python, no network calls, no API keys. The same input
  always gives the same sheet.

## Install

Requires [uv](https://docs.astral.sh/uv/) and Python 3.11+.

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

uvx caches the package; run `uvx mechcalc-mcp@latest` once to pick up a new release, or
use `uvx --from git+https://github.com/gkrtjd99/mechcalc-mcp mechcalc-mcp` for the current `main`.

**ChatGPT and other remote clients**: run the HTTP transport behind HTTPS (a reverse proxy or a
tunnel) and add `https://<host>/mcp` as a connector.

```bash
uvx mechcalc-mcp --http --host 0.0.0.0 --port 8000
```

## Usage

### Chain formulas into a sheet

```text
You:     A 10 mm lead ball screw pushes 300 N through a 5:1 gearbox into a motor with
         Kt = 0.5 N·m/A. What current does it draw? Give me the calculation sheet.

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

The sheet lists `screw.efficiency = 0.9` to confirm and notes which formulas still need review.
[Full sheet](docs/examples/calculation-sheet.md)

### Find where a limit fails

```text
You:     12 mm root diameter, fixed-supported. How long can the span be if the critical
         speed must stay above 3000 rpm?

Claude:  → sweep  vary "cs.supportSpanA" from "400 mm" to "1200 mm", 9 points,
                  check cs.criticalSpeed at_least "3000 rpm"
```

| supportSpanA [mm] | 400 | 600 | 700 | 800 | 1000 | 1200 |
|---|---|---|---|---|---|---|
| criticalSpeed [rpm] | 11325 | 5033 | 3698 | 2831 | 1812 | 1258 |
| ≥ 3000 rpm | ✓ | ✓ | ✓ | ✗ | ✗ | ✗ |

Boundary: **777.17 mm**, found by bisection rather than read off the grid.

### Hand over a file

```text
calculation_report(steps, format="html", language="ko", header={"document": "CALC-Z-001"})
```

Every format has the same sections: title block, key results, input register, to confirm,
review notes, one block per formula, references, replay.
[Templates and samples](docs/templates/README.md)

Without a model:

```bash
mechcalc-mcp report chain.json --format html -o sheet.html
mechcalc-mcp verify sheet.json
```

More examples (solve, 2-D grids, a frame vibration chain) are in [How it works](docs/how-it-works.md#more-examples).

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

Inputs are written the way an engineer writes them: `"12 mm"`, `"6 bar(g)"`,
`"0.9 (assumed: typical efficiency)"`, `"=screw.loadTorque"`. See
[Inputs a model can write](docs/how-it-works.md#inputs-a-model-can-write).

## Formulas

Each formula states its applicability, limitations, sources and a verification level:

| status | formulas | meaning |
|---|---|---|
| `source_verified` | 82 | equation checked against its cited source |
| `golden_tested` | 149 | tested against worked reference cases |
| `review_required` | 23 | implemented, equation-level review pending |
| `estimate_only` | 8 | rough sizing estimate only |

<details>
<summary>All 44 families</summary>

| family | formulas | family | formulas |
|---|---|---|---|
| [fluids and piping](docs/formulas/fluid.md) | 34 | [section properties](docs/formulas/section.md) | 4 |
| [general mechanics](docs/formulas/mechanics.md) | 28 | [flywheels](docs/formulas/flywheel.md) | 3 |
| [ball screws](docs/formulas/ballscrew.md) | 20 | [gearboxes](docs/formulas/gearbox.md) | 3 |
| [pneumatics](docs/formulas/pneumatic.md) | 11 | [roller chains](docs/formulas/chain.md) | 3 |
| [beams](docs/formulas/beam.md) | 10 | [vacuum](docs/formulas/vacuum.md) | 3 |
| [bolted joints](docs/formulas/joint.md) | 10 | [clutches](docs/formulas/clutch.md) | 2 |
| [gears](docs/formulas/gear.md) | 10 | [columns and buckling](docs/formulas/column.md) | 2 |
| [motion profiles](docs/formulas/motion.md) | 9 | [keys and pins](docs/formulas/key.md) | 2 |
| [pressure vessels](docs/formulas/pressure.md) | 9 | [plain bearings](docs/formulas/plain-bearing.md) | 2 |
| [servo motors and drives](docs/formulas/servo.md) | 9 | [power screws](docs/formulas/screw.md) | 2 |
| [springs](docs/formulas/spring.md) | 9 | [welds](docs/formulas/weld.md) | 2 |
| [structures and vibration](docs/formulas/structure.md) | 9 | [bracing](docs/formulas/brace.md) | 1 |
| [belts and pulleys](docs/formulas/belt.md) | 8 | [conveyors](docs/formulas/conveyor.md) | 1 |
| [machining](docs/formulas/machining.md) | 8 | [couplings](docs/formulas/coupling.md) | 1 |
| [fatigue](docs/formulas/fatigue.md) | 6 | [electrical](docs/formulas/electrical.md) | 1 |
| [shaft design](docs/formulas/shaft.md) | 6 | [feed drives](docs/formulas/drive.md) | 1 |
| [fits and tolerances](docs/formulas/fit.md) | 5 | [grippers](docs/formulas/gripper.md) | 1 |
| [rolling bearings](docs/formulas/bearing.md) | 5 | [lighting](docs/formulas/lighting.md) | 1 |
| [vibration](docs/formulas/vibration.md) | 5 | [optics](docs/formulas/optics.md) | 1 |
| [brakes](docs/formulas/brake.md) | 4 | [rack and pinion](docs/formulas/rack-pinion.md) | 1 |
| [geometry](docs/formulas/geometry.md) | 4 | [rotary shafts](docs/formulas/rotary.md) | 1 |
| [linear guides](docs/formulas/linear-guide.md) | 4 | [shock absorbers](docs/formulas/shock.md) | 1 |

</details>

The [formula reference](docs/formulas/README.md) ([한국어](docs/formulas/ko/README.md)) gives each
formula's equation, inputs with units and defaults, outputs, assumptions, limits, sources and a
fill-in template. It is generated from the code, and a test fails if it falls behind.

## Development

```bash
uv sync
uv run pytest -q        # 1279 tests: recorded calls, MCP end to end over stdio
uv run ruff check .
uv run python -m mechcalc.docs   # regenerate docs/formulas and the sample sheets
```

Code layout and how the formulas were verified: [How it works](docs/how-it-works.md#repository-layout).

## Contributing

Issues and pull requests are welcome: a wrong result, a unit that is not accepted, a formula you
need. Please include the call that went wrong. A new formula needs a verification record with
page-level sources and a hand-worked test.

## Disclaimer

This is a sizing aid, not a certified design tool. Check the results, and the manufacturer's
ratings for the parts you select, before you build anything. Take particular care with results
marked `review_required` or `estimate_only`.

## License

[MIT](LICENSE)
