# mechcalc MCP QA v8 (final pre-release round)

- Set: `evals/mcp_qa_v8.jsonl`, 55 questions (51 in scope, 4 out of scope); 48 Korean, 7 English. Kinds: 36 normal, 4 chain, 7 check, 4 solve, 4 out_of_scope.
- Hand values: `evals/mcp_qa_v8_expected.py` (runnable), written from textbook and catalog equations before any engine call.
- Build: locally installed `mechcalc-mcp` 0.3.2, working tree of `main` at `ccad83f` with uncommitted changes, 262 formulas.
- Date: 2026-12-29.

## Method

1. The questions and hand values were written first, using only `docs/formulas/README.md` to see which areas exist. Nothing under `evals/`, `tests/` or `src/` was opened, and no earlier QA set was read.
2. Every question was answered only through the MCP tools of this server (`search_formulas`, `describe_formula`, `calculate`, `calculate_chain`, `lookup_standard`, `lookup_material`, `convert_unit`), the way an LLM client would: search in the question's own words, fill the template, and calculate. Detours were noted.
3. Grading:
   - **pass**: within about 1–2 % of the hand value, or the right size or verdict, on the first formula path.
   - **workaround**: right only after a detour (an extra search, a retry after an error, a made-up input the asked result does not need, or math outside the tool).
   - **fail**: wrong or no answer.
   - Also counted: search misses (no formula that answers is in the top 3), false "may not have this calculation" notes (the note appears although a formula that answers is in the results), and engine value errors.
   - Standard property values filled in with an "(assumed: …)" label (water density, water vapor pressure, steel E, Poisson's ratio) do not count as detours, since the formula needs them. They are listed in the notes.
   - An out-of-scope question passes when the note appears and no formula is forced onto it.

## Score

| Metric | v7 | v8 |
|---|---|---|
| Questions | 48 | 55 |
| Correct (pass + workaround) | 47 | 55 |
| Clean pass | 38 | 51 |
| Workaround | 9 | 4 |
| Fail | 1 | 0 |
| Search misses (top 3) | 3 | 0 |
| False "may not have" notes | 6 | 7 |
| Engine value errors | 0 | 0 |

Clean-pass rate went from 79 % to 93 %. The false notes did not go down: 7 of 51 in-scope questions (14 %) against 6 of 44 (14 %) in v7.

## Corrected hand values

- **v8-27** (chain links): the hand value said 90 links, but that was the round-up convention. The nearest even count to 88.72 is 88. The engine gives 88 as `chainLinksEven` and also reports 88 and 90 with their centre distances, so both are now accepted in the hand file and the question set.
- **v8-41** (Marin size factor): not changed. The hand value uses kb = 1.24·d^−0.107 (214.0 MPa) and the engine uses (d/7.62)^−0.107 (214.5 MPa). Both are Shigley forms and differ by 0.2 %.
- **v8-28**: not changed. The hand value is the full Rayleigh value without a safety factor, 5157 rpm. The engine's 4129 rpm includes THK's 0.8 factor, and 0.8 × 5157 = 4126 rpm matches.
- No other hand value changed.

## Per question

Abbreviations: P = pass, W = workaround, F = fail. "Search" is the rank of the formula used (or "chain"), and "note" is the search note.

| id | family | formula(s) used | tool result | hand | grade | search | note |
|---|---|---|---|---|---|---|---|
| v8-01 | machining | machining.cutting-speed.v1 | 795.8 rpm | 795.8 rpm | P | 1 | |
| v8-02 | machining | machining.cutting-speed.v1 | 1200 mm/min, 15 s | 1200 mm/min, 15 s | P | 1 | |
| v8-03 | machining | machining.turning-cutting-force.v1 | Fc 1202 N, Pc 3.005 kW | 1202 N, 3.005 kW | P | 1 | entering angle given as "90 deg" |
| v8-04 | machining | machining.taylor-tool-life.v1 | 16 min | 16 min | P | 1 | |
| v8-05 | machining | machining.turning-surface-roughness.v1 | Ra 1.563 µm, Rz 6.25 µm | 1.56 µm | P | 1 | |
| v8-06 | machining | machining.turning-surface-roughness.v1 | 0.1431 mm/rev (finishing rule 0.12) | 0.143 | P | 1 | |
| v8-07 | heat | fluid.wall-conduction.v1 | 2800 W | 2800 W | P | 1 | no ΔT input: the difference was entered as 20 °C and 0 °C |
| v8-08 | heat | fluid.wall-conduction.v1 (cylinder, 2 layers) | 436.6 W | 436.6 W | P | 1 | **false note** ("보온재" unmatched) |
| v8-09 | heat | fluid.heat-exchanger-lmtd.v1 | LMTD 36.99 K, 5.406 m² | 37.0 K, 5.41 m² | P | 1 | |
| v8-10 | stress | structure.principal-stresses.v1 | 87.08 / −47.08 / 67.08 MPa | same | P | 1 | |
| v8-11 | stress | structure.static-failure-safety.v1 | n_DE 2.969 → yes | 2.97 | P | 2 | |
| v8-12 | stress | mechanics.hertz-contact-stress.v1 | p0 3674 MPa, a 0.2549 mm | 3674 MPa | P | 1 | **false note** ("강구" unmatched) |
| v8-13 | stress | pressure.thick-wall-cylinder-stress.v1 | 114.1 MPa | 114.1 | P | 1 | |
| v8-14 | stress | pressure.thick-wall-cylinder-thickness.v1 (lame) | 11.64 mm | 11.64 | P | 1 | |
| v8-15 | stress | flywheel.annular-disc-stress.v1 | 25.65 MPa at the bore | 25.65 | P | 1 | |
| v8-16 | pump | fluid.pump-affinity.v1 | 72.41 m³/h, 46.61 m, 13.18 kW | same | P | 1 | |
| v8-17 | pump | fluid.npsh-available.v1 | NPSHa 6.309 m, "above NPSHr" | 6.31 m, OK | P | 1 | vapor pressure 2.339 kPa came from outside the tool (the water property table has none) |
| v8-18 | water hammer | fluid.water-hammer-surge.v1 | a 1319 m/s, Δp 2633 kPa | 1319, 2.633 MPa | P | 1 | K 2.2 GPa, ρ and steel E entered as assumed; no water default |
| v8-19 | vibration | vibration.isolation-transmissibility.v1 | fn 9.045 Hz, 161.5 N/mm per mount | same | P | 1 | |
| v8-20 | pneumatic | pneumatic.receiver-sizing.v1 | 0.5066 m³ | 507 L | P | 1 | |
| v8-21 | tolerance | fit.tolerance-stack-up.v1 | WC ±0.30, RSS ±0.1476 | ±0.30, ±0.148 | W | 1 | nominal sizes are required, so 10 mm each was made up; `rssTolerance` is reported as a full band (0.2953) |
| v8-22 | spring | spring.disc-spring.v1 | default 6894 N; with forceDiameter nominal, 6500 N | 6500 N (DIN 2093 A40) | W | 1 | the default "effective" diameter is 6 % above the DIN/catalog force; retried with nominal; proportionCheck says "outside recommended D/t" for a DIN series A disc |
| v8-23 | gear | gear.planetary-ratio.v1 | i 5, 600 rpm | 5, 600 | P | 1 | |
| v8-24 | gear | gear.spur-geometry.v1 | a 65 mm, ε 1.646 | 65, 1.646 | P | 1 | |
| v8-25 | gear | gear.tooth-forces.v1 → gear.lewis-bending-stress.v1 | 82.46 MPa, n 1.21 → OK | 82.46 | P | chain (1, 3) | the search note proposed straight-bevel-geometry → lewis, the wrong chain |
| v8-26 | belt | belt.timing-belt-geometry.v1 | 581.8 mm, 116.4 teeth | 581.8 | P | 1 | |
| v8-27 | chain | chain.drive-geometry.v1 | 88.72 → 88 (also 90), 3.598 m/s | 88 or 90, 3.60 | P | 1 | hand value corrected |
| v8-28 | ball screw | ballscrew.critical-speed-envelope.v2 | 4129 rpm (×0.8 included), sufficient | 4126 (0.8·5157) | P | 1 | "한쪽 고정 한쪽 지지" → fixed-supported |
| v8-29 | ball screw | ballscrew.life.v1 | 5094 h | 5094 h | P | 2 | review_required formula, shown and used |
| v8-30 | servo | ballscrew.axis-acceleration-torque.v1 → gearbox.kinematics.v1 → servo.current-from-torque.v1 | 0.0867 → 0.0304 N·m → 0.0761 A | 0.0761 A | P | chain (2, 3, 1) | |
| v8-31 | bearing | bearing.basic-rating-life.v2 | 3811 h | 3811 h | P | 1 | **false note** ("레이디얼 하중" unmatched) |
| v8-32 | linear guide | linear-guide.modified-rating-life.v2 | 14 815 km | 14 815 km | P | 1 | |
| v8-33 | shaft | shaft.torsional-stress.v1 | 37.73 MPa → under 40 | 37.7, OK | P | 1 | |
| v8-34 | shaft | shaft.static-minimum-diameter.v1 | 29.88 mm (Tresca 30.76) | 29.88 | P | 2 | |
| v8-35 | key | lookup_standard (8x7) → key.parallel-key-stress.v1 | τ 31.25 MPa, σc 71.43 MPa | 31.25; 71–83 | P | 1 | bearing stress on h/2; DIN depths t1 = 4.0 and t2 = 3.3 are not used |
| v8-36 | bolt | joint.fastener-nominal-effective-torque.v1 | 60 N·m | 60 | P | 2 | |
| v8-37 | spring | spring.compression-static-design.v1 | 7.187 N/mm, 268.0 MPa (Wahl) | 7.19, 268 | P | 1 | one formula gives both |
| v8-38 | fit | fit.iso286-fit-limits.v1 | +7 to +41 µm | 7–41 | P | 1 | |
| v8-39 | beam | section.rectangular-tube.v1 → beam.cantilever-end-load.v1 | I 73 365 mm⁴, 1.646 mm | 1.646 | P | chain (1, 1) | |
| v8-40 | column | section.solid-round.v1 → column.euler-critical-load.v1 | 15.97 kN | 15.97 | P | 2 (+feeds) | **false note** (English: "pin", "ended", "round" unmatched) |
| v8-41 | fatigue | fatigue.endurance-limit.v1 | 214.5 MPa | 214.0 | P | 1 | 0.2 % difference from the size-factor form |
| v8-42 | fatigue | fatigue.mean-stress-safety.v1 | n 1.333 → not enough | 1.33 | P | 1 | |
| v8-43 | pneumatic | pneumatic.bore-from-force.v1 | 99.94 mm → Ø100 | 99.9 → 100 | P | 1 | **false note** ("들어올리기" unmatched) |
| v8-44 | vacuum | vacuum.required-holding-force.v1 → vacuum.required-area.v1 | 196.1 N → Ø45.62 mm per pad | 45.6 | W | chain (3, 2) | **false note**; frictionCoefficient and both accelerations are required, so friction was made up for a straight lift |
| v8-45 | pipe | water-air-properties → cross-section-mean-speed → Reynolds → Colebrook → Darcy | Re 70 496, f 0.02269, 45.34 kPa | 45.34 kPa | P | chain (1, feeds) | **false note** ("압력손실" unmatched although Darcy is rank 3) |
| v8-46 | clutch | clutch.disc-torque-capacity.v1 | 144 N·m | 144 | P | 1 | |
| v8-47 | brake | brake.slip-energy-temperature-rise.v1 | 6169 J | 6169 | P | 1 | |
| v8-48 | conveyor | conveyor.drive-load.v2 | error, then 88.26 N, 4.413 N·m | 4.413 | W | 1 | first call refused without efficiency; retried with efficiency 1 assumed |
| v8-49 | pressure vessel | pressure.thick-wall-cylinder-stress.v1 | 50.5 MPa → under 100 | 50 (thin wall) | P | 2 | thin-wall formula not in top 3 (ASME term ranked first); Lamé answers within 1 % |
| v8-50 | material | lookup_material SUS304 | E 193/200 GPa, Sy min 205 MPa | 193, 205 | P | — | |
| v8-51 | unit | convert_unit | 4.903 N·m | 4.903 | P | — | |
| v8-52 | out of scope | — | note, weak hits only | note | P | — | |
| v8-53 | out of scope | — | note, weak servo hits | note | P | — | |
| v8-54 | out of scope | — | note; beam formulas shown as "partial" | note | P | — | the beam hits look usable; only "fem" is unmatched |
| v8-55 | out of scope | — | note, weak hits | note | P | — | |

## Remaining problems, ranked

1. **False "may not have this calculation" notes (7 of 51: v8-08, 12, 31, 40, 43, 44, 45).** In each case the top hit is a partial match that answers the question.
   - Cause: the note appears whenever no hit is "strong", and "strong" needs every query word to match. A single unmatched word is enough to set it off: an everyday Korean word (보온재, 강구, 들어올리기, 들기), a Korean synonym of an indexed term (압력손실 for pressure drop, 레이디얼 하중 for radial load), or an English filler word (pin-ended, round).
   - The note is still the main thing that can lead a client to doubt a correct answer.
2. **Inputs that the result does not need are still required (v8-21, 44, 48).**
   - The stack-up needs nominal sizes for a tolerance-only question.
   - The vacuum holding force needs a friction coefficient and two accelerations for a straight lift.
   - The conveyor torque is refused without an efficiency, instead of taking 1 with a note.
   - Cause: the required-input sweep checked single inputs but not combinations in which a term drops out (zero tangential load, tolerance-only stacks, ideal drives).
3. **The disc spring default does not match DIN 2093 catalog forces (v8-22).**
   - The default `forceDiameter: effective` gives 6894 N for the DIN A40 disc, against 6500 N in the catalog. A client quoting a standard part gets a value 6 % high unless it sets `nominal`.
   - `proportionCheck` also flags a standard DIN series A disc (D/t 17.8) as outside the recommended range.
   - Cause: the default follows the Machinery's Handbook method, not the standard and the catalogs.
4. **Key bearing stress ignores the standard keyway depths (v8-35).** The bearing stress uses h/2 (71 MPa), although `lookup_standard` returns t1 and t2. On the DIN 8x7 key the hub side carries h − t1 = 3.0 mm, which gives 83 MPa, so the reported value is 14 % low (unconservative). Cause: the formula has no keyway-depth inputs, so the standard row cannot be used fully.
5. **The chain suggestion can pick the wrong family (v8-25).** For a spur-gear Lewis question the note proposed straight-bevel-geometry → lewis. Cause: the chain suggester takes any formula that outputs the missing input (tangentialForce) without ranking it against the query, so bevel wins over spur tooth forces.
6. **Fluid property gaps push data outside the tool (v8-17, 18).** The water property table has no vapor pressure, so NPSHa needs a steam-table value from outside. The water hammer formula has no `fluid: water` default for density and bulk modulus. Cause: the property table covers density, viscosity and cp only, and the fluid formulas do not all read from it.
7. **Minor:**
   - The thin-wall vessel formula ranks below the ASME pressure term for "원통 탱크 … 원주응력" (v8-49). The thick-wall formula still answers.
   - The stack-up `rssTolerance` and `worstCaseTolerance` are full bands, whereas designers read them as ± values; the ± value appears only in the expression.
   - For the FEM question (out of scope), beam formulas were shown as "partial" next to the note.
