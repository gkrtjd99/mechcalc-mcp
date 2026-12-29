# mechcalc MCP QA v5 — results (2026-12-29)

Held-out set: `mcp_qa_v5.jsonl` (42 questions; 32 Korean, 10 English). Hand values: `mcp_qa_v5_expected.py`,
written before any tool call and before opening `evals/`, `tests/` or `src/` (only the formula family list
in `docs/formulas/README.md` was read, for coverage).

How it was run: the locally installed build, connected as the MCP server `mechcalc-local` and used through
its real tools (`search_formulas`, `describe_formula`, `calculate`, `calculate_chain`, `solve`,
`lookup_material`, `lookup_standard`, `convert_unit`) the way an LLM client would: search, pick, fill the
template with units, calculate. No engine code was imported.

Grading: **pass** = matches the hand value within ~1–2 % (or the right standard size / rounding) with no
detour; **workaround** = right answer only after a detour (second search because the right formula was not in
the top 3, manual math or unit conversion outside the tool, a dummy input to reach an output); **fail** = no
correct answer from the tools.

## Score

| | count |
|---|---|
| Pass (clean) | 32 |
| Workaround | 9 |
| Fail | 1 |
| **Correct answer reached** | **41 / 42** |
| Search: right formula not in the first top 3 | 5 (v5-07, 08, 17, 26, 42) |
| False "No strong match … may not have this calculation" notes (questions) | 10 (v5-01, 08, 10, 13, 17, 19, 20, 21, 23, 42) |
| Correct "may not have" notes on out-of-scope questions | 3 / 3 (v5-34, 35, 37) |
| Engine value errors | 0 |

Out-of-scope questions (v5-34 AWS minimum fillet size, v5-35 injection cooling time, v5-37 milling cutting
force) all came back with the "may not have" note and no forced formula: counted as pass.

## Results table

| id | family | tool path (formula ids) | tool result | hand value | grade | notes |
|---|---|---|---|---|---|---|
| v5-01 | pneumatic | pneumatic.bore-from-force | 63.21 mm → 80 mm | 63.2 → 80 | pass | false note (수직, 들어올림 unmatched); first call gave loadFactor + operation, clear error |
| v5-02 | pneumatic | cylinder-areas → theoretical-force ×2 | 1178 / 989.6 N | 1178 / 990 | pass | top hit was bore-from-force (strong) though the question is force from bore |
| v5-03 | pneumatic | cylinder-areas → air-consumption | 60.45 L(std)/min | 59.7 (101.3 kPa ref) | pass | 100 kPa ANR basis (+1.3 %); tool states retract area = extend area when rod is not given |
| v5-04 | pneumatic | cylinder-areas → air-consumption (cyclesPerMinute 1/min as a dummy) → required-average-flow | 224.9 L(std)/min | 222 | workaround | required-average-flow takes only standardVolume; no bore/stroke/pressure path |
| v5-05 | heating | fluid.batch-heating | 12.53 kW | 12.5 | pass | 20 % margin given as efficiency 1/1.2; no margin input |
| v5-06 | heating | fluid.batch-heating | 750 W | 750 | pass | cp of SUS304 assumed by the client: material table has no specific heat |
| v5-07 | heating | water-air-properties → sensible-cooling-airflow | 8.635 L/min | 8.64 | workaround | Korean query (냉각수 유량 발열) did not return sensible-cooling-airflow; found by an English retry. Title says "airflow" though it works for water |
| v5-08 | heating | water-air-properties → mass-flow-from-actual-volume-flow → sensible-heat-to-fluid | 12.11 kW | 12.11 | workaround | flow-heating formula not in top 3, false note; three steps for one textbook line (Q = ρ·V̇·cp·ΔT) |
| v5-09 | motor | mechanics.rotational-power | 20.19 N·m | 20.19 | pass | |
| v5-10 | motor | gearbox.kinematics + gearbox.output-from-motor | 3.333 N·m, 150 rpm | 3.33, 150 | pass | false note (모터측 unmatched) |
| v5-11 | servo chain | drive.linear-feed-speed → motion.constant-linear-acceleration-segment → ballscrew.axis-acceleration-torque | 0.2192 N·m | 0.2192 | workaround | axis torque needs linearAcceleration only; "1500 rpm in 0.2 s" needed two extra formulas. Search chain note suggested the unrelated horizontal-linear-motor friction formula |
| v5-12 | inertia | lookup_material(A6061) → solid-cylinder-inertia | 0.04294 kg·m² | 0.04294 | pass | top hit was flywheel.disc-dimensions (inverse problem), right one #2 |
| v5-13 | inertia chain | solid-cylinder-inertia, point-mass-inertia, sum-inertias, rest-to-speed-inertia-torque | 0.7009 kg·m², 7.34 N·m | 0.701, 7.34 | pass | false note although every step exists |
| v5-14 | inertia | servo.inertia-ratio | 4.167 | 4.17 | pass | |
| v5-15 | pipe chain | properties → mean-speed → Re → Colebrook → Darcy | 30.11 kPa | 30.1 | pass | five steps, all found by one search |
| v5-16 | pipe | fluid.cross-section-mean-speed (targetSpeed) | 32.57 mm | 32.57 | pass | |
| v5-17 | pipe | mean-speed → hydraulic-diameter-reynolds-kinematic | Re 384.4 | 384.4, laminar | workaround | 동점도 not matched: kinematic-viscosity Re missing from top 3, false note; no flow-regime output |
| v5-18 | pipe | fluid.pump-power | 3.495 kW | 3.50 | pass | |
| v5-19 | pipe | single-orifice-incompressible-flow | 18.30 L/min | 18.3 | workaround | head 2 m had to be turned into 19.57 kPa by hand: no head input, 'mH2O' not a unit; weak match + false note |
| v5-20 | ball screw | ballscrew.critical-speed-envelope | 3262 rpm | 3262 | pass | false note (지지간격 unmatched). λ₂ table value applied automatically |
| v5-21 | ball screw | ballscrew.life | 4938 h, 2963 km | 4938, 2963 | pass | false note (주행거리 unmatched) |
| v5-22 | bearing | bearing.basic-rating-life | 3943 h | 3943 | pass | |
| v5-23 | bearing | bearing.required-dynamic-load-rating | 35.91 kN | 35.9 | pass | false note (목표); reliabilityFactor and isoLifeModificationFactor required with no default |
| v5-24 | linear guide | linear-guide.modified-rating-life | 14815 km | 14815 | pass | |
| v5-25 | beam chain | section.rectangular-tube → beam.simply-supported-center-load | 1.058 mm | 1.058 (E 200) | pass | chain note correct; E from lookup_material |
| v5-26 | shaft | (solve) shaft.torsional-stress | 39.93 mm | 39.93 → 40 | workaround | Korean top hit was the key formula; torsional stress only via English retry; no "diameter from allowable shear" mode, solved with `solve` |
| v5-27 | key | lookup_standard(key 40 mm) → key.parallel-key-stress | 25 / 75 MPa | 25 / 75–100 | pass | bearing on h/2, stated |
| v5-28 | bolt | lookup_standard(M12, 8.8) → preloaded-tension-joint → fastener-nominal-effective-torque | 88.0 N·m | 80–88 | workaround | the given μ = 0.14 cannot be used: no torque formula from thread/head friction; nut factor K = 0.2 chosen by the client |
| v5-29 | spring | lookup_material(SWP) → spring.compression-rate | 4.944 N/mm | 4.82 (G 79) | pass | difference is G only (81 GPa sourced for d 1.6–3.2 mm) |
| v5-30 | fit | fit.iso286-fit-limits | +7…+41 µm | 7…41 | pass | |
| v5-31 | chain | chain.drive-geometry | 88.72 → 88 | 88.72 → 88/90 | pass | rounds to nearest even only; speeds reported as 0 when no speed given |
| v5-32 | vacuum | vacuum.required-holding-force → vacuum.required-area | 45.62 mm → Ø50 | 45.6 → 50 | pass | frictionCoefficient required although tangential acceleration is 0; no standard pad size step |
| v5-33 | thermal | lookup_material → structure.thermal-displacement | 0.936 mm | 0.92–0.94 | pass | top hit was shrink-fit temperature |
| v5-34 | out of scope | — | "may not have" note | note | pass | |
| v5-35 | out of scope | — | "may not have" note | note | pass | |
| v5-36 | fatigue | — | no formula | 1.40e6 cycles | fail | S–N formula is the 10³–10⁶ steel line from Sut and Se only; no S–N line from a reference point and slope (FAT class / detail category). Note was correct |
| v5-37 | out of scope | — | "may not have" note | note | pass | |
| v5-38 | motion | motion.linear-move-time-profile | 666.7 mm/s, 4.444 m/s² | 666.7, 4.44 | pass | |
| v5-39 | pressure | pressure.thin-wall-stress | 42.17 MPa | 41.7–42.2 | pass | mean-diameter form, stated |
| v5-40 | electrical | electrical.three-phase-motor-load | 11.17 A | 11.17 | pass | |
| v5-41 | ball screw | servo.brake-holding-torque | 0.520 N·m | 0.42–0.52 | pass | η in the denominator (conservative), stated |
| v5-42 | pneumatic (vague) | pneumatic.bore-from-force (0.5 MPa assumed) | min 22.4 mm → Ø25 ⇒ Ø32 enough | Ø32 enough | workaround | two Korean searches missed bore-from-force ("Ø32", "공압 실린더" read as one term 공압실린더), false notes; no mode to check a given bore |

## Findings (general fixes)

| # | problem (questions) | general fix |
|---|---|---|
| 1 | False "may not have" when only context words are unmatched: 수직, 들어올림, 모터측, 지지간격, 주행거리, 목표, 동점도, 수위, 구멍, 옆으로 (10 questions) | Issue the note only when an unmatched term names a quantity or object no formula covers. Treat direction/purpose words (수직, 수평, 옆으로, 목표, 필요, 충분) as modifiers, and add Korean synonyms for quantities (지지간격 = span, 주행거리 = travel life/distance, 동점도 = kinematic viscosity, 수위/수두 = head, 구멍 = orifice, 모터측 = motor side, 냉각수 = cooling water) |
| 2 | Korean spacing variants break matching: "공압 실린더" sometimes reported as the single unmatched term 공압실린더; "Ø32" not read as a bore (v5-42) | Normalise Korean queries both ways (split and joined compound nouns) before matching; read "Ø<number>" / "<number>파이" as a diameter or bore term |
| 3 | Right formula ranked below an unrelated "strong" hit: key stress for a shaft diameter query (v5-26), flywheel sizing for a disc inertia query (v5-12), bore sizing for a force-from-bore query (v5-02), shrink-fit for plain expansion (v5-33) | Rank by the requested output: when the query names the wanted result (지름, 관성, 출력, 늘어나는 양), prefer formulas that output that quantity over formulas that take it as input |
| 4 | Inputs accept only one form of a quantity the user gives in another form: linear acceleration only (v5-11, user gives rpm and ramp time), pressure only (v5-19, user gives head), standard volume only (v5-04, user gives bore, stroke and pressure) | For each formula, accept the common alternative inputs and convert inside: motor speed + acceleration time for an axis, head (m of liquid, with density) for a pressure difference, bore/stroke/pressure for a standard volume |
| 5 | 'mH2O', 'mmH2O', 'mAq' are not units (v5-19) | Add liquid-column pressure units (m/mm H2O, mmHg) to the unit parser, as differential pressure |
| 6 | Bolt torque cannot use a given friction coefficient (v5-28) | Add a tightening-torque formula from thread and head friction (VDI 2230 / ISO 16047 form: T = F·(0.16P + 0.58·d2·μG + Dkm/2·μK)), with the nut-factor formula kept for K-based work |
| 7 | No S–N line from a reference point (v5-36) | Add a general S–N line N = N_ref·(S_ref/S)^m (with optional knee and cut-off), usable for weld detail categories (IIW FAT, EN 1993-1-9) and catalog S–N data |
| 8 | Inputs required although they do not change the result: frictionCoefficient at zero tangential acceleration (v5-32), reliabilityFactor and isoLifeModificationFactor (v5-23) | Give such inputs a stated default (1 for the life factors) or make them required only when the term they feed is non-zero |
| 9 | No specific heat for solids in the material table (v5-06) | Add specificHeat to lookup_material for the listed steels, stainless, aluminium and plastics, so heating questions on parts need no value from memory |
| 10 | Flow heating takes three steps (v5-08) and the water cooling formula is titled "airflow" (v5-07) | Let the sensible-heat formula take a volumetric flow plus fluid (water/air, properties from the table); retitle the cooling formula "coolant flow (air or liquid)" so Korean and English water queries find it |
| 11 | Check-a-given-size questions (v5-42 "is Ø32 enough?") | Let sizing formulas take an optional candidate size and return its margin (load ratio, safety factor) next to the minimum size |
| 12 | Results that need a judgement are left to the client: flow regime after Re (v5-17), even chain links rounded to nearest only (v5-31), speeds shown as 0 when no speed is given (v5-31) | Return a regime label with every Reynolds number; give both neighbouring even link counts with their centre distances; leave out outputs whose inputs were not given instead of printing 0 |

## Compared with v4

v4: 40/40 correct, 7 workarounds, 8 false notes. v5 (new, harder set with more Korean wording): 41/42 correct,
9 workarounds, 10 false notes, 1 missing formula. Engine values were right in every case where a formula
was reached; all workarounds and the false notes come from search wording and from input forms, not from
calculation errors.

One hand-calculation slip was found during grading and is recorded in the expected file: for v5-20 the
THK λ₂ coefficient already contains the 0.8 factor, so the tool's 3262 rpm is the allowable speed.
