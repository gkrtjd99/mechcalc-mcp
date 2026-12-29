# mechcalc MCP QA v7 results

- Set: `evals/mcp_qa_v7.jsonl`, 48 questions (37 Korean, 11 English), written before any code, test or earlier QA set was opened. Only the family headings of `docs/formulas/README.md` were read.
- Hand values: `evals/mcp_qa_v7_expected.py` (textbook and catalog equations, independent of the engine).
- Build: locally installed `mechcalc-mcp` 0.3.2 (commit ccad83f), used through the MCP tools as an LLM client would.
- Date: 2026-12-29.

## Method

Each question was answered with the MCP tools only (`search_formulas`, `calculate`, `calculate_chain`, `solve`, `lookup_standard`, `lookup_material`, `convert_unit`), starting from a search with the question's own words (Korean questions searched in Korean). Grades:

- pass: within about 1–2 % of the hand value, or the right size or verdict, on the first formula path the tools offered (a `solve` on the found formula counts as the first path for a "find the input" question);
- workaround: right only after a detour (extra search, retry after an error, an input the asked result does not need, or a formula not in the search results);
- fail: wrong or no answer.

Also counted: search misses (the formula that answers is not in the top 3), false "may not have this calculation" notes (the note appears while a formula in the results answers), engine value errors.

## Score

| | v6 | v7 |
|---|---|---|
| Questions | 48 | 48 |
| Correct (pass + workaround) | 48 | 47 |
| Clean pass | 34 | 38 |
| Workaround | 14 | 9 |
| Fail | 0 | 1 |
| Search misses | 4 | 3 |
| False "may not have" notes | 14 | 6 |
| Engine value errors | 0 | 0 |

Out-of-scope questions (4): all four got weak or no hits with the "may not have" note, and no formula was forced. These are counted as pass.

## Hand values

No hand value had to be corrected. Small differences that are within tolerance and explained by the source:

- v7-07 ball screw critical speed: engine 4129 rpm uses the THK coefficient 15.1, which already includes the 0.8 factor; hand 0.8 × 5157 = 4126 rpm (0.08 %).
- v7-29 Marin size factor: engine (d/7.62)^-0.107 = 0.8636, hand 1.24·d^-0.107 = 0.8617 (Shigley prints the rounded 1.24); Se 214.5 vs 214.0 MPa (0.2 %).
- v7-35 Reynolds number: engine uses NIST water properties (ν = 1.0034 mm²/s), hand used 1.004 mm²/s; 25379 vs 25363 (0.06 %).

## Per question

Search column: rank of the answering formula in the first search (top 3), "miss" when absent. Note column: the search note, if any.

| id | family | formula(s) used | tool result | hand | grade | search | note |
|---|---|---|---|---|---|---|---|
| v7-01 | gear | gear.spur-geometry.v1 | d 80, da 84 mm | 80, 84 mm | pass | 1 | |
| v7-02 | gear | gear.lewis-bending-stress.v1 | 117.2 MPa, SF 1.28, OK | 117.2 MPa OK | pass | 1 | |
| v7-03 | belt | belt.drive-geometry.v1 | 1561 mm | 1561.0 mm | pass | 1 | |
| v7-04 | belt | solve on belt.flat-belt-tensions.v1 (power for T1 = 800 N), then calculate | P 4539 W, T2 346.1 N | 4539 W, 346.1 N | pass | 1 | |
| v7-05 | chain | lookup_standard 08B + chain.drive-geometry.v1 | 69.12 mm | 69.12 mm | pass | 1 | |
| v7-06 | chain | chain.drive-geometry.v1 | 107.47 → 108 links | 108 | pass | 2 | |
| v7-07 | ballscrew | ballscrew.critical-speed-envelope.v2 | 4129 rpm (×0.8 included) | 4126 / 5157 rpm | pass | 1 | |
| v7-08 | ballscrew | ballscrew.load-torque.v2 → gearbox.kinematics.v1 (second search) | 0.884 → 0.465 N·m | 0.884 → 0.465 N·m | workaround | miss | chain hint pointed at conveyor.drive-load.v2 |
| v7-09 | servo | servo.inertia-ratio.v1 (error: motorRotorInertia required) → gearbox.kinematics.v1 | 2.0e-4 kg·m² | 2.0e-4 | workaround | 1 | |
| v7-10 | servo | servo.cycle-rms-torque.v1 | 0.7906 N·m, OK | 0.7906 OK | pass | 1 | |
| v7-11 | bearing | bearing.basic-rating-life.v2 | 3811 h | 3811 h | pass | 2 | false note |
| v7-12 | bearing | bearing.basic-rating-life.v2 (p = 10/3, requiredLife) | 13083 h, FAIL | 13083 h NG | pass | 2 | |
| v7-13 | bearing | solve on bearing.basic-rating-life.v2 | 1.835 kN | 1.835 kN | pass | 2 | |
| v7-14 | linear-guide | bearing.static-safety.v1 (no guide-specific static check) | fs 7.5, PASS | 7.5 OK | pass | 2 | |
| v7-15 | shaft | shaft.torsional-stress.v1 | 37.73 MPa | 37.73 MPa | pass | 1 | |
| v7-16 | shaft | solve on shaft.torsional-stress.v1 (not in this search's results) | 39.93 mm | 39.93 mm | workaround | miss | |
| v7-17 | key | lookup_standard key 30 mm (8×7) + key.parallel-key-stress.v1 | bearing 71.4 MPa (h/2), shear 31.3 MPa, OK | 71.4 / 83.3 MPa OK | pass | 1 | |
| v7-18 | bolt | joint.fastener-nominal-effective-torque.v1 | 40 N·m | 40 N·m | pass | 2 | |
| v7-19 | bolt | lookup M12, 10.9; joint.preloaded-tension-joint.v1 (error: jointConstant) → solve on joint.bolt-axial-tensile-allowable-load.v1 | SF 2.33 vs proof, OK | 356 MPa, SF 2.33 OK | workaround | 1 | false note |
| v7-20 | spring | spring.compression-rate.v1 | 4.791 N/mm | 4.791 N/mm | pass | 1 | false note |
| v7-21 | spring | spring.compression-static-design.v1 (wahl) | K 1.184, 301.5 MPa, SF 1.66 | 301.5 MPa OK | pass | 2 | |
| v7-22 | fit | fit.iso286-fit-limits.v1 | clearance 7–41 µm | 7–41 µm | pass | 1 | |
| v7-23 | beam | section.rectangle.v1 → beam.simply-supported-center-load.v1 | 3.906 mm, 93.75 MPa | 3.906, 93.75 | pass | 1 | |
| v7-24 | beam | lookup_material A6061-T6 + section.rectangle.v1 → beam.cantilever-end-load.v1 | 1.792 mm | 1.792 mm | pass | 1 | |
| v7-25 | beam | solve on beam.simply-supported-uniform-load.v1 | I ≥ 520833 mm⁴ | 520833 mm⁴ | pass | 1 | |
| v7-26 | column | section.solid-round.v1 → column.euler-critical-load.v1 | 35.93 kN | 35.93 kN | pass | 1 | false note |
| v7-27 | column | section.rectangle.v1 → column.euler-critical-load.v1 (K 2) | 10.28 kN, SF 3.43, sufficient | 10.28 kN, 3.43 OK | pass | 2 | |
| v7-28 | fatigue | fatigue.mean-stress-safety.v1 | 1.538 | 1.538 | pass | 2 | |
| v7-29 | fatigue | fatigue.endurance-limit.v1 | 214.5 MPa | 214.0 MPa | pass | 1 | |
| v7-30 | pneumatic | pneumatic.theoretical-force.v1 | 981.7 N | 981.7 N | pass | 2 | |
| v7-31 | pneumatic | pneumatic.bore-from-force.v1 | min 85.3 mm → 100 | 85.3 → 100 | pass | 1 | |
| v7-32 | vacuum | vacuum.suction-cup-holding-force.v1 | 75.4 N, 7.69 kg | 75.4 N, 7.69 kg | pass | 1 | |
| v7-33 | vacuum | vacuum.suction-cup-holding-force.v1 | 98.96 N theoretical (2.52 kg after SF) < 5 kg, NG | 99.0 < 196.1 N NG | pass | 1 | |
| v7-34 | fluid | water-air-properties → cross-section-mean-speed → reynolds → colebrook → darcy (velocity, Re and properties from a second search) | 11.75 kPa | 11.75 kPa | workaround | 1 (Darcy) | |
| v7-35 | fluid | fluid.circular-pipe-reynolds-dynamic-viscosity.v1 (second search) | Re 25379, turbulent | 25363 turbulent | workaround | miss | note (formula only in feeds) |
| v7-36 | heat | none: no plane-wall conduction formula found in Korean or English | no answer | 8350 W | fail | n/a | note (correct) |
| v7-37 | heat | structure.thermal-displacement.v1 | 0.552 mm | 0.552 mm | pass | 2 | false note |
| v7-38 | brake | solve on brake.slip-energy-temperature-rise.v1 (slipTime ≤ 0.5 s) | 15.71 N·m | 15.71 N·m | pass | 1 | |
| v7-39 | clutch | clutch.disc-torque-capacity.v1 | 96 N·m | 96 N·m | pass | 1 | |
| v7-40 | conveyor | conveyor.drive-load.v2 (errors: acceleration, then efficiency required) → belt.pulley-drive.v2 | 2.452 N·m, 95.49 rpm, 24.52 W | 2.452, 95.49, 24.52 | workaround | 1 | chain hint (correct) |
| v7-41 | conveyor | same chain → gearbox.kinematics.v1 | 1910 rpm, 0.1362 N·m | 1910, 0.1362 | workaround | 1 | |
| v7-42 | pressure-vessel | solve on pressure.asme-2025-cylindrical-hoop-term.v1 (target first refused: needs MPa(d)) | 2.962 mm | 2.962 (ASME) / 2.941 (thin) | workaround | 2 | false note |
| v7-43 | material | lookup_material SUS304 | yield min 205 MPa, E 193–200 GPa | 205, 193 | pass | n/a | |
| v7-44 | unit | convert_unit | 0.980665 N·m | 0.9807 | pass | n/a | |
| v7-45 | out-of-scope | none | weak hits + note | no formula | pass | n/a | note (correct) |
| v7-46 | out-of-scope | none | weak hits + note | no formula | pass | n/a | note (correct) |
| v7-47 | out-of-scope | none | no hits | no formula | pass | n/a | |
| v7-48 | out-of-scope | none | weak hits + note | no formula | pass | n/a | note (correct) |

## Problems to fix, ranked

1. **The "may not have" note still fires when a found formula answers (6 false notes).** It appears whenever no hit is "strong", and hits lose "strong" because of words that are conditions or modifiers, not the asked quantity: end conditions (양단 핀, fixed/free), qualifiers of a known term (레이디얼 하중, 수명시간, 평균경, 강도구분, 동체, 용접효율), and verbs (heated, length change). General fix: let words that name an input's allowed values or a standard quantity count as matched (enum values such as support or end conditions, load and dimension names), and do not add the note when a top hit's outputs or inputs cover the quantity the query asks for.

2. **Required inputs that the asked output does not need (4 workarounds).** `conveyor.drive-load.v2` refuses a steady-running case without an acceleration and refuses torque without an efficiency; `servo.inertia-ratio.v1` refuses the reflected inertia without the motor rotor inertia; `joint.preloaded-tension-joint.v1` refuses a plain tension check without a joint constant. General fix: make an input optional when only some outputs use it, and leave those outputs out (as the optional-inputs pass did elsewhere), e.g. acceleration 0 by default for steady running, efficiency 1 with a note, rotor inertia only for the ratio.

3. **Output words and link inputs are not indexed well enough for multi-step questions (2 search misses, 1 extra search).** A Korean query for screw torque through a gearbox did not return `ballscrew.load-torque.v2`, and the chain hint proposed a conveyor chain; "층류/난류" did not return the Reynolds formula, whose `flowRegime` output answers it; `darcy-weisbach` has no feed for `meanSpeed`, so the velocity step needs a separate search. General fix: index output names and output values (flowRegime: laminar/turbulent) in the glossary, add feeds for every input another formula computes, and make chain hints require the query's domain noun (볼스크류, conveyor) to appear in the chain.

4. **Inverse sizing against an allowable stress needs a formula from outside the results (1 search miss).** "허용전단응력 40 MPa면 축경 최소" found only the yield-and-safety-factor sizing formulas, not the torsion stress formula that `solve` can invert. General fix: let the sizing formulas take an allowable stress directly as an alternative to yield and safety factor, or have search return the stress formula with a solve hint for "minimum/required size" queries.

5. **Coverage gaps in heat and vessel sizing (1 fail, 1 workaround).** There is no plane-wall conduction formula (Fourier, Q = kAΔT/t; thermal resistance), and no direct required-thickness output for a cylindrical shell (only the ASME pressure term, which needs a solve, and the forward thin-wall stress). General fix: add basic conduction and a thickness-from-pressure mode for shells.

6. **Review-required formulas rank above verified ones that give the same output.** `spring.compression-rate.v1` (review_required) ranks above `spring.compression-static-design.v1` (source_verified), and `gearbox.kinematics.v1` (review_required) was the only working route to a reflected inertia once `servo.inertia-ratio.v1` refused. General fix: break ranking ties in favour of verified formulas, and fix the verified one's required inputs so the review-required one is not the fallback.

7. **Pressure references in `solve` targets.** A target "1 MPa" on a differential-pressure output was refused; the message was clear and one retry fixed it. Minor; the error could suggest the corrected target string.
