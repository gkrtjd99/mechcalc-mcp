"""Verification records for the machining formulas: cutting speed and machining time, cutting
force and power (Kienzle specific cutting force and the unit-power method), Taylor tool life
and the economic cutting speed, and the theoretical turning roughness. Every locator was
opened; the worked examples were recomputed and the misprints found are named in the method."""

from __future__ import annotations

from typing import Any

MH = "SRC-MACHINERYS-HANDBOOK-32-01"
MPP = "SRC-ABELLAN-MPP-2024-01"
MH_TITLE = "Machinery's Handbook, 32nd edition (Oberg et al., Industrial Press, 2024)"
MPP_TITLE = (
    "Manufacturing Process Planning: A Practical Approach for Mechanical Engineering "
    "(Abellán-Nebot, Vila Pastor et al., Wiley, 2024)"
)


def _mh(where: str) -> dict[str, str]:
    return {"sourceId": MH, "locator": f"{MH_TITLE}, {where}"}


def _mpp(where: str) -> dict[str, str]:
    return {"sourceId": MPP, "locator": f"{MPP_TITLE}, {where}"}


RECORDS: dict[str, dict[str, Any]] = {
    "machining.cutting-speed.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Spindle speed from the cutting speed and the diameter, N = 1000·V/(π·D), and back, V = π·D·N/1000; feed rate FR = f·N (f = fz·z for a milling cutter); cutting time tc = Dist/FR; parts before a tool change Nch = T/tc. Reproduces the handbook's 549 rpm for a 4 in (101.6 mm) bar at 575 ft/min (175.3 m/min), 78.5 ft/min for a 3/4 in drill at 400 rpm, the cutting time of 0.366 min (22 s) for 105 mm at f 0.3 mm and V 300 m/min on a 100 mm diameter, and 30 parts for a 90 min tool life at 3 min a part. Two misprints in the examples are corrected: the drill example prints 24.9 m/min where π·19.05·400/1000 = 23.9 m/min (78.5 ft/min), and the cutting-time example lists rpm 700 and FR 210 mm/min, which do not follow from V 300 m/min on D 100 mm (955 rpm, 286 mm/min); its 0.366 min does.",
        "sourceLocators": [
            _mh("'Cutting Speed Formulas', printed p. 1072 (PDF p. 1086), both examples"),
            _mh(
                "'Machining Econometrics', 'Calculation of Cutting Time and Feed Rate' and 'Scheduling of Tool Changes', printed pp. 1205-1206 (PDF pp. 1219-1220), Examples 3 and 4"
            ),
            _mpp("section 14.6.4, machining time Tm = L/(fn·N) (PDF p. 446)"),
        ],
        "applicability": [
            "Turning, boring, drilling, reaming and milling at constant spindle speed",
            "Cutting time of the feed motion only, with approach and overrun included in the cut length",
        ],
        "limitations": [
            "Rapid, idle and tool change times are not included",
            "Facing at constant spindle speed changes the cutting speed along the cut; use a mean diameter",
            "Recommended cutting speeds and feeds come from tool and material tables and are inputs",
        ],
        "goldenTests": [
            "test_cutting_speed_handbook_examples",
            "test_cutting_speed_milling_feed_and_time",
            "test_cutting_speed_input_errors",
        ],
    },
    "machining.turning-cutting-force.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Kienzle specific cutting force corrected for the rake angle, kc = kc1·(1/h)^mc·(1 − γ0/100) with h in mm, the cutting force Fc = kc·ap·fn, the metal removal rate Q = Vc·ap·fn, the cutting power Pc = Vc·ap·fn·kc/(60·10³) kW and the torque Mc = Fc·d, as in the source's tables for turning. The chip thickness is taken as h = fn·sin κ; the table prints h = fn, the 90° entering-angle case. The source has no worked turning example: the test values are computed by hand from these equations.",
        "sourceLocators": [
            _mpp(
                "section 10.2.3, Table 10.4 'Cutting forces in machining' and Table 10.5 'Cutting power requirement in machining', turning rows (PDF pp. 325-326)"
            ),
        ],
        "applicability": [
            "Longitudinal turning and boring with a single-point tool",
            "Chip thickness roughly 0.05 to 1 mm, where the Kienzle fit with tabulated kc1 and mc holds",
        ],
        "limitations": [
            "kc1 and mc are inputs from a material table or a tool maker; tool wear can raise the force and power by 10 to 30 %",
            "Feed and passive force components, tool deflection and clamping torque are not checked",
        ],
        "goldenTests": [
            "test_turning_force_hand_computed",
            "test_turning_force_entering_angle_and_units",
            "test_turning_force_input_errors",
        ],
    },
    "machining.milling-cutting-force.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Engagement angle φ = 2·asin(ae/D) for a cutter centred on the work, mean chip thickness hm = sin κ·(360/π)·fz·ae/(φ·D), kc = kc1·(1/hm)^mc·(1 − γ0/100), teeth in cut zc = z·φ/360, cutting force Fc = zc·kc·(ap/sin κ)·hm, table feed Vf = z·fz·1000·Vc/(π·D), metal removal rate Q = ap·ae·Vf/1000, power Pc = ap·ae·Vf·kc/(60·10⁶) kW and torque Mc = Pc·30·10³/(π·N). Reproduces the source's face milling example (D 200 mm, 12 inserts, ap 4 mm, κ 60°, γ −1°, Vc 150 m/min, fz 0.25 mm, ae 140 mm, kc1 1500 N/mm², mc 0.25): φ 88.85°, hm 0.195 mm, kc 2280 N/mm², zc 2.96, Fc 6094 N, Vf 716.2 mm/min, Pc 15.24 kW (15.23 unrounded). For a cutter on one edge of the work (side milling) the engagement angle is acos(1 − 2·ae/D); the mean chip thickness then follows from the same expression, which is the average of fz·sin κ·sin θ over the arc in both cases.",
        "sourceLocators": [
            _mpp(
                "section 10.2.3, Tables 10.4 and 10.5, milling rows, and the face milling example with Figure 10.9 (PDF pp. 325-329)"
            ),
        ],
        "applicability": [
            "Face, shoulder and side milling with inserts of one entering angle",
            "Mean chip thickness roughly 0.05 to 1 mm",
        ],
        "limitations": [
            "kc1 and mc are inputs; tool wear and run-out are not included",
            "Fc is the mean tangential force of the teeth in cut, not the peak of one tooth; feed and radial forces are not given",
        ],
        "goldenTests": [
            "test_milling_force_book_example",
            "test_milling_force_side_milling_and_speed_units",
            "test_milling_force_input_errors",
        ],
    },
    "machining.drilling-cutting-force.v1": {
        "status": "review_required",
        "level": "indicative",
        "method": "Metal removal rate Q = Vc·Dc·fn/4, torque Mc = Pc·30·10³/(π·N) and feed force Ff ≈ 0.5·kc·(Dc/2)·fn·sin κ as in the source's drilling rows, with kc = kc1·(1/h)^mc·(1 − γ0/100). The chip thickness h = (fn/2)·sin κ (two cutting edges) is read from a table cell that is cut off on the page, and the cutting-power cell of the drilling row repeats the milling expression; the power is therefore taken as Pc = kc·Q, consistent with the drilling Q and torque of the same table (Mc = kc·Dc²·fn/8). Checked by hand only.",
        "sourceLocators": [
            _mpp("section 10.2.3, Table 10.4 and Table 10.5, drilling rows (PDF pp. 326-327)"),
        ],
        "applicability": [
            "Twist and indexable drills with two effective cutting edges drilling from solid",
        ],
        "limitations": [
            "The chisel-edge thrust of a twist drill is not included in the feed force",
            "kc1 and mc are inputs; the drilling chip-thickness relation could not be read in full in the source",
        ],
        "goldenTests": [
            "test_drilling_force_hand_computed",
            "test_drilling_force_input_errors",
        ],
    },
    "machining.unit-power-method.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Power at the cutting tool Pc = Kp·C·Q·W and at the motor Pm = Pc/E, with the metal removal rate Q = V·f·d (turning), fm·w·d (milling) or π·D²/4·f·N (drilling), and the maximum removal rate for a motor Qmax = Pm·E/(Kp·C·W) with the cutting speed or feed rate that uses it. Reproduces the handbook's turning example in SI and inch units (AISI 4130, V 107 m/min, f 0.40 mm, d 2.54 mm, Kp 1.69, C 0.94, W 1.30, E 0.80: Q 1.81 cm³/s, Pc 3.74 kW, Pm 4.677 kW; Kp 0.62, 6.72 in³/min: 5.1 hp and 6.4 hp), the face milling example for a 10 hp machine (Qmax 12.82 in³/min, fm 17.1 in/min, N 142.4 rpm, V 298.3 ft/min) and the lathe example for 7.5 kW (Qmax 2.16 cm³/s, V 90.0 m/min). The drilling removal rate is the cylinder volume per unit time (Vc·Dc·fn/4 of the second source).",
        "sourceLocators": [
            _mh(
                "'Machining Power', 'Power Constants' with Tables 2 to 5 and the three examples, printed pp. 1133-1139 (PDF pp. 1147-1153)"
            ),
            _mpp("Table 10.5, drilling metal removal rate (PDF p. 327)"),
        ],
        "applicability": [
            "Estimating the cutting and motor power of turning, milling and drilling from tabulated power constants",
            "Finding the cutting speed or feed rate that uses the full power of a machine",
        ],
        "limitations": [
            "Kp, C, W and E are inputs read from the handbook tables or measured; no table is embedded",
            "Drilling thrust and torque by the handbook's drill method are not included",
        ],
        "goldenTests": [
            "test_unit_power_turning_example_si_and_inch",
            "test_unit_power_maximum_speed_examples",
            "test_unit_power_drilling_and_errors",
        ],
    },
    "machining.taylor-tool-life.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Taylor tool life V·Tⁿ = C, with n = ln(V1/V2)/ln(T2/T1) and C = V1·T1ⁿ from two tests, and the tool life at a speed T = (C/V)^(1/n) or the speed for a life V = C/Tⁿ (T in minutes, C in m/min for a 1 min life). Reproduces the handbook's n 0.38 and C 308 m/min from 110 m/min at 15 min and 65 m/min at 60 min, and n 0.25 from 200 m/min at 45 min and 263 m/min at 15 min.",
        "sourceLocators": [
            _mh(
                "'Machining Econometrics', 'Tool Life Relationships', Taylor's equation and example, printed p. 1187 (PDF p. 1201)"
            ),
            _mh("'Machining Econometrics', Example 8, printed p. 1208 (PDF p. 1222)"),
            _mpp("section 10.2.1, Taylor's equation and typical values of n (PDF p. 314)"),
        ],
        "applicability": [
            "Tool life of a given tool, work material and feed within the range of cutting speeds tested",
        ],
        "limitations": [
            "n and C hold for one tool, work material, feed and depth of cut; extrapolating far outside the tested speeds is unreliable",
        ],
        "goldenTests": [
            "test_taylor_fit_handbook_examples",
            "test_taylor_life_and_speed_from_constants",
            "test_taylor_input_errors",
        ],
    },
    "machining.economic-cutting-speed.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Equivalent tooling-cost time TV = TRPL + 60·CE/HR, economic (minimum cost) tool life TE = TV·(1/n − 1) and speed VE = C/TE^n; tool life for maximum production Tp = TRPL·(1/n − 1) and speed Vp = C/Tp^n, which are the first source's forms and the second source's Vcc = Vr·[(n/(1 − n))·Co·Tr/(Co·tc + Ct)]^n and Vcp = Vr·[(n/(1 − n))·Tr/tc]^n. Reproduces the handbook's Example 8 (TV 4 min: TE 12 min, VE 278 m/min) and Example 11 (n 0.35, C 280, CE $6.00, TRPL 2.24 min, $50/h: TV 9.44 min, TE 17.5 min, VE 103 m/min) and the second source's minimum-cost speed of 159 m/min ($12 insert with 2 edges, 1 min change, $1.4/min, n 0.25, 20 min at 150 m/min). That source prints 303 m/min for the maximum-production speed of the same example; its own formula gives 150·(0.25/0.75·20/1)^0.25 = 241 m/min, which is used. The handbook's Example 6 prints a cost per edge of $6.80 where its formula with the table data gives $11.67; that example is not used.",
        "sourceLocators": [
            _mh(
                "'Machining Econometrics', 'Calculation of Cost of Cutting and Grinding Operations', equivalent tooling-cost time TV, printed p. 1206 (PDF p. 1220)"
            ),
            _mh(
                "'Machining Econometrics', economic tool life TE and Examples 8 and 11, printed pp. 1208-1211 (PDF pp. 1222-1225)"
            ),
            _mpp(
                "section 10.2.1, minimum production cost and maximum production rate cutting speeds and the turning example (PDF p. 315)"
            ),
        ],
        "applicability": [
            "Choosing the cutting speed of one operation for minimum cost or maximum output once the Taylor constants are known",
        ],
        "limitations": [
            "Idle, setup and loading times and the batch costs are not included",
            "The cost per edge must include the holder share and any insert failure allowance",
        ],
        "goldenTests": [
            "test_economic_speed_handbook_examples",
            "test_economic_speed_mpp_example",
            "test_economic_speed_input_errors",
        ],
    },
    "machining.turning-surface-roughness.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Theoretical roughness of a turned surface from the feed and the tool nose radius, Ra = fn²/(32·rε)·1000 and Rz = fn²/(8·rε)·1000 (µm with fn and rε in mm), the feed for a target Ra or Rz by inverting them, and the source's practical limits fn ≤ 0.5·rε for roughing and fn ≤ 0.15·√(rε·Ra) for finishing. The source has no worked example; the test values are computed by hand from these equations.",
        "sourceLocators": [
            _mpp(
                "section 10.2.2.2 'Constraints on Feed Rate', the roughing and finishing limits and the theoretical Ra and Rz, with Table 10.3 (PDF p. 317)"
            ),
        ],
        "applicability": [
            "Turning and boring with a round-nosed insert at feeds small against the nose radius",
        ],
        "limitations": [
            "Actual roughness is usually 1.5 to 3 times the theoretical value (built-up edge, vibration, tool wear)",
            "Wiper inserts and milling are not covered",
        ],
        "goldenTests": [
            "test_roughness_from_feed",
            "test_roughness_feed_for_target",
            "test_roughness_input_errors",
        ],
    },
}
