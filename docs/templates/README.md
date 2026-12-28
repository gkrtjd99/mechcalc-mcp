# Calculation sheet templates

Every export of a calculation sheet (Markdown, HTML, CSV, JSON) follows **one structure**:
the same sections in the same order, the same column names and the same vocabulary. A
reader who knows one format can read the others, and a script that reads the CSV reads
every sheet.

Samples, all from the same three-step chain (ball screw → gearbox → motor current), generated
by the code (`uv run python -m mechcalc.docs`; a test fails if they fall behind):

| | English | Korean (`language="ko"`) |
|---|---|---|
| sheet | [md](sheet.md) · [html](sheet.html) · [csv](sheet.csv) · [json](sheet.json) | [md](ko/sheet.md) · [html](ko/sheet.html) · [csv](ko/sheet.csv) · [json](ko/sheet.json) |
| sweep | [md](sweep.md) · [csv](sweep.csv) | [md](ko/sweep.md) · [csv](ko/sweep.csv) |

How to get each one:

```text
calculation_report(steps, title, format="html", language="ko",
                   header={"project": "…", "document": "CALC-Z-001", "revision": "A"})
sweep(steps, vary, start, stop, checks=[…], format="csv")
```

```bash
mechcalc-mcp report chain.json --format html --lang ko -o sheet.html   # no model needed
mechcalc-mcp verify sheet.json                                          # recompute a JSON sheet
```

`chain.json` is the same list of steps the tools take, or `{"title", "header", "steps"}`.

## Sections, in this order

| # | section | what it holds | md / html | csv `section` | json key |
|---|---|---|---|---|---|
| 0 | Title block | title, project, document no., revision, prepared / checked / approved (left blank for signatures), date | header table | `header` | `header` |
| 1 | Key results | outputs of the last step, plus every check verdict | table | `result` | `results` |
| 2 | Input register | every input of every step, with its provenance | table | `input` | `inputs` |
| 3 | To confirm | inputs that were assumed, with the reason given | list | `confirm` | `toConfirm` |
| 4 | Review notes | failed checks; steps whose formula is `review_required` or `estimate_only` | list | `review` | `review` |
| 5 | Calculation | per step: formula, verification, equation, inputs, substitution, results, assumptions, applicability, limitations, references | one block per step | `step` rows | `steps` |
| 6 | References | every source, numbered once; steps cite them as [1], [2] | numbered list | `reference` | `references` |
| 7 | Reproduce | the replay block, graph id and fingerprint | code block | `header` (ids only) | `replay` |

A section with nothing in it is still printed, with "None.", so the numbering never shifts.

## Fixed vocabulary

**Provenance** of an input, always one of five words:

| provenance | meaning | written in a call as |
|---|---|---|
| `given` | the user stated it | `"300 N"` |
| `assumed` | the model chose it; it must be confirmed | `"0.9 (assumed: typical ball screw)"` |
| `standard` | read from a standard table | `"1.5 mm (standard: ISO 261, M10 coarse)"` |
| `default` | the formula's declared default | (left out) |
| `linked` | an earlier step's output | `"=screw.loadTorque"` |

**Verification** of a formula: `source_verified`, `golden_tested`, `review_required`,
`estimate_only`.

**Check verdict**: `PASS` or `FAIL`, followed by the limit, e.g. `PASS ≥ 3000 rpm`.

## Numbers and units

- The **display value** has 4 significant digits in the formula's display unit
  (`0.5305 N·m`). Angular speed also shows rad/s: `1500 rpm (157.1 rad/s)`.
- The **exact value** is the engine's SI number with full precision
  (`0.5305164769729844`), in `si_value` / `si_unit` (CSV) or `exact` (JSON). The sheet's
  fingerprint is a hash of these exact values.
- Units use the engine's spellings: `N·m`, `kg·m²`, `mm`, `rpm`, `N·m/A`. A dimensionless
  value has unit `1` in CSV/JSON and none on screen.

## Korean

`language="ko"` translates headings, column names, provenance words (given 제공값, assumed
가정값, standard 규격값, default 기본값, linked 연결값), verification labels and the formula
text that `docs_ko.json` covers (titles, assumptions, applicability, limitations, sources).
Input and output names, ids, numbers and units stay as they are. CSV and JSON keep the English
column names and provenance codes in both languages, so one script reads either.

## Format rules

**Markdown.** GitHub-flavoured. Equations in `$$ … $$` blocks. Table columns exactly as in
the samples. Step headings are `### 5.n Title (step id)`.

**HTML.** One self-contained file, A4, prints to PDF from any browser. The title block sits at
the top of page 1 with empty boxes for signatures. Provenance and verification are coloured
badges (assumed: amber, standard: blue, linked: green, given / default: grey;
review_required / estimate_only: red). Equations are rendered by MathJax when the file is
opened online; offline, the LaTeX source is shown instead. No other external files.

**CSV.** UTF-8 with BOM (so Excel opens Korean text correctly), comma separated, quoted per
RFC 4180, one header row. One long table with fixed columns:

| column | meaning |
|---|---|
| `section` | `header`, `result`, `input`, `confirm`, `review`, `step`, `reference` |
| `step` | step id, empty for sheet-level rows |
| `item` | input or output name, or the header field |
| `value` | display value without the unit |
| `unit` | display unit |
| `si_value` | exact SI value (numbers only) |
| `si_unit` | SI unit |
| `provenance` | for `input` rows: one of the five words above; for `step` rows: verification status |
| `note` | assumption reason, linked source (`screw.loadTorque`), check limit, formula id or reference text |

**JSON.** Schema `mechcalc.sheet.v1`. Keys as in the table above; every value is an object
`{"display": "0.5305 N·m", "exact": 0.5305164769729844, "unit": "N·m"}`. The `replay` block
is the same one `verify_calculation` accepts.

**Sweep.** Markdown: a summary of the range and the boundaries, then the grid. CSV: one row
per grid point plus one row per boundary, with a `kind` column (`point` or `boundary`),
units in the column headers (`supportSpanA [mm]`) and the check result as `PASS` / `FAIL`.

## Header fields

`title` comes from the call. `project`, `document`, `revision`, `prepared`, `checked`,
`approved` and `date` are optional; they are printed as given and left empty otherwise. They
are not part of the fingerprint, so a sheet keeps its fingerprint when it is re-dated or
signed.
