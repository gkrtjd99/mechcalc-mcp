# How mechcalc works

[한국어](how-it-works.ko.md) · [README](../README.md)

Details behind the README: how inputs are written, what the engine guarantees, more examples, the code layout and how it was verified.

**Contents:** [Inputs a model can write](#inputs-a-model-can-write) · [Standard and material values](#standard-and-material-values) · [What the engine guarantees](#what-the-engine-guarantees) · [More examples](#more-examples) · [Repository layout](#repository-layout) · [How it was verified](#how-it-was-verified)

## Inputs a model can write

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

## Standard and material values

Resource `mechcalc://formulas` lists every formula on one line each: `id | title | inputs[unit] -> outputs`.

`lookup_standard("metric-thread", "M10")` returns `"1.5 mm (standard: ISO 261/262 coarse pitch, M10)"`;
paste it into `calculate` and the sheet lists it as a standard value, not an assumption. Each row
cites the openly accessible document and page or table it was read from.

`lookup_material("S45C", "yieldStrength")` returns values like `"… MPa (standard: S45C-N minimum, …)"`: each says whether it is a data-sheet typical or a specified minimum, its condition and the page it came from. KS/JIS and AISI/AA grades are only approximately equivalent.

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
  | `source_verified` | 77 | equation checked against its cited source |
  | `golden_tested` | 123 | tested against worked reference cases |
  | `review_required` | 22 | implemented, equation-level review pending |
  | `estimate_only` | 8 | rough sizing estimate only |

- **Deterministic and offline.** Pure Python with no dependencies apart from the MCP SDK. It
  makes no network calls, reads no files and needs no API keys. The same input always gives
  the same output, which is what makes the replay block work.

## More examples

### Solve and a 2-D grid

```text
→ solve  vary "b.loadPosition", output "b.maximumBendingMoment", target "160 N*m", 10..990 mm
  roots: 200 mm, 800 mm (each with its bracket and ready-to-report steps)
→ sweep_grid  x cs.supportSpanA 400..1200 mm (5), y cs.rootDiameter 10..16 mm (4),
              check cs.criticalSpeed at_least "3000 rpm"
  map: ["✓✓✗✗✗", "✓✓✗✗✗", "✓✓✓✗✗", "✓✓✓✗✗"]   (rows y, columns x)
```

### A frame that shakes when the axis stops

The machine-design families (beams to vibration) chain together to answer questions such as
*"will this gantry frame shake when the axis stops?"*:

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
│   ├── templates/          sheet layout spec and sample sheets in every format (generated)
│   ├── examples/calculation-sheet.md    a sheet produced by calculation_report
│   ├── assets/             README screenshots
│   └── how-it-works.md     this page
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
uv run pytest -q        # recorded calls + MCP end to end over stdio (1083 tests)
uv run ruff check .
```
