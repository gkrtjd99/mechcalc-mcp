# mechcalc MCP QA v6 — results

- Set: `mcp_qa_v6.jsonl` (48 questions: 44 in scope, 4 out of scope), hand values `mcp_qa_v6_expected.py`.
- Build: 0.3.2 (uncommitted), installed binary, used through the MCP client's own tools
  (`search_formulas`, `describe_formula`, `calculate`, `calculate_chain`, `solve`,
  `lookup_material`, `lookup_standard`), as an LLM client would. No Python client was needed.
- The question set and hand values were written before anything under `evals/`, `tests/` or
  `src/` was opened (only the formula index in `docs/formulas/README.md` was read for areas).
- Grading: **pass** = within about 1–2 % of the hand value or the right size/verdict in the first
  formula path; **workaround** = right answer only after a detour (extra search, retry after an
  error, an input made up because the formula requires it although it does not change the asked
  result, math outside the tool); **fail** = wrong or no answer.

## Score

| | v5 | v6 |
|---|---|---|
| Questions | 42 | 48 |
| Correct (pass + workaround) | 41 | **48** |
| Clean pass | 32 | **34** |
| Workaround | 9 | **14** |
| Fail | 1 | **0** |
| Search misses (right formula not in top 3) | 5 | **4** |
| False "may not have" notes | 10 | **14** |
| Engine value errors | 0 | **0** |

Out-of-scope questions (4/4) were handled correctly: no formula forced onto them, the note or an
empty result said the engine may not have the calculation.

## Hand values corrected after the run

- v6-12: hand value said 90 links (round up to even). The nearest even count is 88; the tool
  gives both 88 (centre 395.4 mm) and 90 (408.1 mm). Graded pass against either.
- v6-31: the hand α of 23.6 ppm/K was a guess; the sourced A6061-T6 value is 23.4 ppm/K, so 1.17 mm.
- v6-13: hand G 79.3 GPa; the material table gives 78.5 GPa (JIS design value) for piano wire,
  so 4.79 N/mm instead of 4.84 (1 %). Graded pass.

## Results

| id | family | formula(s) used | tool result | hand | grade | search | note |
|---|---|---|---|---|---|---|---|
| v6-01 | gear | gear.spur-geometry | a 80 mm, da1 44 mm | 80, 44 | pass | top 1 | |
| v6-02 | gear | gear.tooth-forces | 1250 N, 455 N | 1250, 455 | pass | top 1 | |
| v6-03 | gear | gear.lewis-bending-stress | 65.07 MPa (Y 0.3415) | 65.36 (Y 0.340) | pass | top 1 | Y at z = 25 reads 0.3415, table row is 0.340 (0.4 %) |
| v6-04 | gear | gear.helical-geometry | d 62.12 mm | 62.12 | workaround | top 1 | gearTeeth required for a single-gear question; a mate was made up |
| v6-05 | gear | gear.worm-geometry-efficiency | η 0.6076 | 0.6076 | pass | top 1 | |
| v6-06 | gear | gear.train-ratio | 233.3 rpm, 15 N·m | 233.3, 15 | pass | top 2 | efficiency default 1 shown |
| v6-07 | gear | gear.spur-geometry | ε 1.635 | 1.635 | pass | top 2 | |
| v6-08 | belt | belt.drive-geometry | 1561 mm, 162.7° | 1561, 162.7 | pass | top 1 | |
| v6-09 | belt | belt.timing-belt-geometry | 156.2 teeth, 781.2 mm | 156.2 | pass | top 1 | false note (치수, 치) |
| v6-10 | belt | belt.flat-belt-tensions | 528.8 / 228.8 N | 528.8 / 228.8 | pass | top 1 | |
| v6-11 | belt | belt.pulley-size-from-speed-ratio | 483.3 mm | 483.3 | pass | top 1 | |
| v6-12 | chain | lookup_standard 08B → chain.drive-geometry | 88.72 → 88 / 90 | 88.72 | pass | top 2 | hand value corrected |
| v6-13 | spring | lookup_material SWP → spring.compression-rate | 4.791 N/mm | 4.84 (4.79 at 78.5 GPa) | pass | top 3 | |
| v6-14 | spring | spring.compression-static-design | 301.5 MPa (Wahl) | 301.5 | workaround | top 1 | shearModulus and coils required for a stress-only question (2 errors); false note (응력수정계수) |
| v6-15 | spring | spring.compression-buckling | absolutely stable, limit 83.8 mm | stable, ~84 | pass | top 1 | |
| v6-16 | spring | spring.surge-frequency | 349.3 Hz | 349.3 | pass | top 1 | |
| v6-17 | fit | fit.iso286-fit-limits | +9 / +50 µm | 9 / 50 | pass | top 1 | |
| v6-18 | fit | fit.interference-pressure | 61.8 MPa, 1165 N·m | 61.8, 1165 | pass | top 1 | false note (간섭) |
| v6-19 | fit | fit.shrink-assembly-temperature | 124.3 °C | 124.3 | workaround | top 1 | absolute joining clearance (0.02 mm) refused; ratio worked out by hand |
| v6-20 | weld | weld.fillet-direct-shear | 35.36 MPa | 35.36 | pass | top 1 | |
| v6-21 | column | section.solid-round → column.critical-load | 56.14 kN, KL/r 160 | 56.14 | pass | top 1 | false note (환봉, 양단, 핀); no chain hint with the section |
| v6-22 | column | section.rectangular-tube → column.critical-load | 26.49 kN | 26.49, SF 2.65 | workaround | top 1 + chain hint | no applied-load input, safety factor by hand |
| v6-23 | clutch | solve(maxPressure for 3 kN) → clutch.disc-torque-capacity | 144 N·m | 144 | workaround | top 1 | no clamping-force input; solved for pressure |
| v6-24 | brake | lookup_material S45C → brake.slip-energy-temperature-rise | 6169 J, 6.70 K | 6.70 | pass | top 1 | false note (세우면, 디스크) |
| v6-25 | brake | brake.short-shoe | 380.5 N | 381.0 | workaround | top 1 | contactAngle (> 0), shoeWidth, frictionAction required though they do not change the answer (2 errors) |
| v6-26 | brake | brake.band-brake | 1445 / 444.8 N | 1445 / 444.8 | workaround | top 1 | allowableLiningPressure required for tensions only |
| v6-27 | heat | fluid.dittus-boelter → fluid.circular-pipe-heat-transfer-coefficient | Nu 251.5, h 6035 | 251.5, 6035 | workaround | miss | Dittus–Boelter not in top 3 for the Korean query; tube length and temperatures required; false note (re, pr) |
| v6-28 | heat | fluid.batch-heating | 92.7 min | 92.7 | pass | top 1 | false note (물탱크) |
| v6-29 | heat | fluid.sensible-cooling-airflow | 2.48 m³/min | 2.49 | workaround | top 1 | safetyFactor required, no default of 1; false note (제어반) |
| v6-30 | heat | lookup_material A6061 → fluid.batch-heating | 560 kJ, 9.33 min | 560, 9.33 | pass | top 1 | |
| v6-31 | thermal | lookup_material A6061 → structure.thermal-displacement | 1.17 mm | 1.17 | workaround | miss | first search had no expansion formula and offered an unrelated chain (batch heating → linear motor friction) |
| v6-32 | vibration | structure.single-dof-frequency | 6.366 Hz | 6.366 | workaround | top 3 | 4 springs in parallel summed by hand; false note |
| v6-33 | vibration | section.rectangle → beam.cantilever-end-load → structure.single-dof-frequency | 6.461 Hz | 6.461 | workaround | miss | SDOF formula not surfaced; a load had to be given to get a stiffness; false note |
| v6-34 | vibration | vibration.settling-time | 0.6226 s | 0.623 | pass | top 1 | 2 % entered as 1 mm / 0.02 mm |
| v6-35 | shaft | shaft.torsional-stress + shaft.angle-of-twist | 32.59 MPa, 0.942° | 32.59, 0.942 | pass | top 1-2 | |
| v6-36 | key | lookup_standard key 30 mm → key.parallel-key-stress | 31.3 / 71.4 MPa, SF 4.2 → OK | OK | pass | top 1 | |
| v6-37 | bolt | joint.tightening-torque-friction | 58.2 N·m at μ 0.12 (assumed) | 58–72 | pass | top 2 | friction stated as assumed |
| v6-38 | bearing | bearing.basic-rating-life | 3811 h | 3811 | pass | top 1 | |
| v6-39 | ballscrew | ballscrew.critical-speed-envelope | 4129 rpm (root 17.5 assumed) → OK | OK | pass | top 1 | no operating-speed check output; false note (돌려도) |
| v6-40 | linear guide | linear-guide.modified-rating-life | 231,481 km | 231,481 | pass | top 1 | |
| v6-41 | pneumatic | pneumatic.bore-from-force (candidate 40) | insufficient → Ø50 | NG, Ø50 | pass | top 1 | false note (밀, 수) |
| v6-42 | fluid | water props → mean speed → Re → Colebrook → Darcy | 30.11 kPa | 30.11 | workaround | miss | only Darcy in top 3 for the English query; second search; one input-name retry; false note |
| v6-43 | fatigue | fatigue.mean-stress-safety | 1.333 | 1.333 | workaround | top 1 | yieldStrength required for the Goodman factor; false note (응력진폭) |
| v6-44 | power screw | screw.power-screw-torque | 46.48 N·m | 46.48 | pass | top 1 | "3 t" refused with a clear "write 3 tf" message, one retry |
| v6-45 | out of scope | — | no match | — | pass | | |
| v6-46 | out of scope | (Petroff, partial) | may-not-have note | — | pass | | |
| v6-47 | out of scope | — | may-not-have note | — | pass | | |
| v6-48 | out of scope | — | may-not-have note | — | pass | | |

## Findings and general fixes

| # | problem (questions) | general fix |
|---|---|---|
| 1 | Required inputs that do not change the asked output (v6-04, 14, 25, 26, 27, 29, 43) | Make an input optional when only side outputs depend on it, and leave those outputs out (as `gear.lewis-bending-stress` already does for allowableStress): gearTeeth, shearModulus/coils for stress, shoe contactAngle/width/frictionAction when the friction arm is 0, lining pressure for tensions, Dittus–Boelter validity inputs, safetyFactor default 1, yieldStrength for the fatigue factor |
| 2 | False "may not have" notes when the top hit answers the question (14 notes: v6-09, 14, 18, 21, 24, 27, 28, 29, 32, 33, 39, 41, 42, 43) | Do not write the note when the top hit's outputs contain the quantity the query asks for; treat object/context nouns (물탱크, 제어반, 디스크, 장비, 환봉) and colloquial verbs (세우면, 돌려도, 밀 수 있어) as qualifiers; add synonyms 간섭 = interference, 응력진폭 = alternating stress, 응력수정계수 = stress correction factor, 치/치수 = teeth; keep tokens such as Re, Pr as known symbols |
| 3 | The formula that produces a required input is not surfaced (v6-27 Nu, v6-42 Re/f/speed, v6-33 stiffness → frequency) | When the top hit needs an input that another formula outputs (nusseltNumber, reynoldsNumber, darcyFrictionFactor, meanSpeed, stiffness), list that producer with the hit, or offer the chain in the note |
| 4 | Unrelated chain offered (v6-31: batch heating → linear motor friction, linked only by "mass") | Offer a chain only when its last step outputs the asked quantity and its links are physical quantities, not a shared generic name |
| 5 | No alternative input form (v6-19 absolute joining clearance, v6-23 clamping force, v6-32 several springs) | Accept the other common form: joiningClearance in mm next to the ratio, actuating force instead of maximum pressure for disc and cone clutches, springCount (parallel/series) in the SDOF frequency |
| 6 | No check mode where users ask "is it OK" (v6-22 column under 10 kN, v6-39 screw at 3000 rpm) | Add appliedLoad → safety factor and verdict to the column formulas, and operatingSpeed → margin and verdict to the critical-speed formulas, like the v5 check modes |
| 7 | Lewis form factor at z = 25 reads 0.3415 while the Shigley table row is 0.340 (v6-03, 0.4 %) | Check the Y table rows used for interpolation (25 is a printed row) |
| 8 | Expression shows float noise: "0.000023399999999999996×25×2000 = 1.1699999999999997 mm" (v6-31) | Format the substituted numbers in expressions to about 6 significant digits, as other formulas already do |

Message quality that worked well: the mass-vs-force error for "3 t" gave the right replacement
("3 tf" = 2.942e+04 N); the input-name error in a chain suggested the right name; check-mode
verdicts in pneumatic bore and key stress answered "is it enough?" directly; material and standard
lookups (SWP, S45C, A6061-T6, 08B, key 8×7) dropped straight into the formulas.
