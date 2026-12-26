# mechcalc-mcp

**Deterministic mechanical-design calculations for LLMs, as an MCP server.**

Language models are good at choosing the right formula and bad at doing the arithmetic, keeping
units straight and remembering which value they made up. `mechcalc` lets the model do the
choosing while a deterministic kernel does the rest: 157 formulas for factory-automation
design (ball screws, servo sizing, bearings, linear guides, gearboxes, pneumatics, vacuum,
fluids, pressure vessels, structures), with units, provenance and limitations kept in every
result.

Works with Claude (Desktop, Code, claude.ai connectors), ChatGPT connectors, and any other MCP client.

```text
You:     A ball screw with a 10 mm lead pushes against 300 N. With a 5:1 gearbox
         and a motor with Kt = 0.5 N·m/A, what current does the motor draw?

Claude:  → calculate_chain
           screw   ballscrew.load-torque.v2     F=300 N, lead=10 mm, η=0.9 (assumed)
           gear    gearbox.kinematics.v1        loadTorque ← screw.loadTorque, i=5, η=0.95
           current servo.current-from-torque.v1 torque ← gear.motorLoadTorque, Kt=0.5 N·m/A
         Load torque 0.531 N·m, 0.112 N·m at the motor, 0.223 A.
         Screw efficiency 0.9 is an assumption; preload and seal torque are not included.
```

## What the kernel guarantees

- **No arithmetic in the model.** Every number in a result was computed by the kernel. The
  result includes the substituted expression and its intermediate steps, so you can check it.
- **Units are part of the value.** Inputs are given in any supported unit (`mm`, `rpm`,
  `kgf·cm`, `bar(g)`, `kg·m²`…) and converted to SI exactly once. Gauge and absolute pressure
  are kept apart and never converted into each other without the missing information.
- **Assumed values are marked.** A value the model assumed rather than read from the user
  carries `assumption: "<why>"`, and the result keeps the mark. Defaults the formula applied
  are listed too.
- **Each formula states its limits.** Applicability, limitations and source locators
  (manufacturer technical documents, NASA, OpenStax, ASME section references…) come with the
  result, along with a verification level:

  | status | formulas | meaning |
  |---|---|---|
  | `source_verified` | 21 | equation checked against its cited source |
  | `golden_tested` | 88 | tested against worked reference cases |
  | `review_required` | 40 | implemented, equation-level review pending |
  | `estimate_only` | 8 | rough sizing estimate only |

- **Deterministic and offline.** Pure Python with no dependencies apart from the MCP SDK. It
  makes no network calls, reads no files and needs no API keys. The same input always gives
  the same output.

## Tools

| tool | what it does |
|---|---|
| `search_formulas(query, domain?, limit?)` | keyword search (English or Korean); ids, inputs with units, outputs |
| `describe_formula(formula_id)` | full contract: allowed values, conditional inputs, LaTeX, assumptions, sources |
| `calculate(formula_id, inputs)` | evaluate one formula |
| `calculate_chain(steps)` | evaluate formulas whose outputs feed each other's inputs (up to 32 steps), units carried exactly |
| `convert_unit(kind, value, from_unit, to_unit)` | unit conversion for 17 quantity kinds |

Resource `mechcalc://formulas` lists every formula on one line each: `id | title | inputs[unit] -> outputs`.

An input looks like `{"value": 10, "unit": "mm"}`, or
`{"value": 0.9, "assumption": "typical ball screw efficiency"}`. The model may type units in
plain ASCII (`N*m`, `kg*m^2`, `N/mm2`, `um`); they are normalized before the kernel sees them.
If the kernel rejects a call, the error is returned as data and names what was wrong (for
example, the list of accepted units), so the model can fix its next call.

## Install

Requires [uv](https://docs.astral.sh/uv/). Python 3.11+.

**Claude Code**

```bash
claude mcp add mechcalc -- uvx --from git+https://github.com/<you>/mechcalc-mcp mechcalc-mcp
```

**Claude Desktop** (`claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "mechcalc": {
      "command": "uvx",
      "args": ["--from", "git+https://github.com/<you>/mechcalc-mcp", "mechcalc-mcp"]
    }
  }
}
```

**ChatGPT and other remote clients**: run the streamable HTTP transport and expose it over HTTPS
(behind a reverse proxy or a tunnel), then add `https://<host>/mcp` as a connector.

```bash
uvx --from git+https://github.com/<you>/mechcalc-mcp mechcalc-mcp --http --host 0.0.0.0 --port 8000
```

## Domains

| domain | formulas | domain | formulas |
|---|---|---|---|
| mechanics | 25 | bearing | 6 |
| fluid | 24 | linear guide | 6 |
| ball screw | 23 | pressure / vessels | 6 |
| pneumatic | 10 | geometry, joints | 8 |
| servo / motor | 10 | vacuum, belt, conveyor, gearbox, spring | 11 |
| structure | 10 | coupling, gripper, optics, rack & pinion, shock, … | 9 |
| motion profile | 9 | | |

Every formula has an English title. Summaries and assumptions are partly in Korean, which
models handle without trouble.

## How it is built

```text
src/mechcalc/
  mcp_server.py            MCP adapter: input envelope, unit spelling, compact results
  runner.py                one operation per request (search, describe, evaluate, graph, units)
  calculation_boundary.py  input conversion, snapshot and graph identities
  kernel/
    formulas/              one module per domain
    core/                  units, values, graph compiler and evaluator, port contracts
    data/                  per-formula verification records and source locators
  _js.py                   IEEE-754 number formatting rules that stored identities depend on
```

The kernel was first written in JavaScript and later ported to Python. To prove the port
exact, `tests/calc_engine/test_js_parity.py` replays about 23,000 calls recorded from the
JavaScript engine: every formula, the graph compiler and evaluator, and the boundary
functions. Results agree to 1e-11 relative. Calculation snapshots and graph ids are sha256
hashes over a canonical JSON form, so a stored calculation can be checked and recomputed later.

```bash
uv sync
uv run pytest -q        # kernel parity + MCP end-to-end over stdio
uv run ruff check .
```

## Disclaimer

This is a sizing aid, not a certified design tool. Check the results, and the
manufacturer's ratings for the parts you select, before you build anything. Pay particular
attention to results marked `review_required` or `estimate_only`.

## License

MIT
