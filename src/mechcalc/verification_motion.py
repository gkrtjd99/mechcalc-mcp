"""Verification records for linear-axis drive sizing: feed speed from rotation, the move-time
profile, ball screw acceleration torque, GD² and inertia, bolts in direct shear, and the
table-based e, X, Y factors of the bearing equivalent load. Every locator was opened in this
work and the equations or table rows checked against it; where a result is reduced from a more
general printed form, the method says so."""

from __future__ import annotations

from typing import Any

OM_TECH = "https://www.orientalmotor.com/products/pdfs/2018-2019/technical-reference/Technical_Reference_Overview.pdf"
OM_ACT = "https://www.orientalmotor.com/products/pdfs/2018-2019/technical-reference/Selection_Calculation_Linear_Rotary_Actuators.pdf"
GATES = (
    "https://gates.com/content/dam/documents-library/whitepapers/timing-belt-theory-white-paper.pdf"
)
KHK = "http://khkgears.us/media/1223/converting-to-linear-motion-using-rack-and-pinion.pdf"
ARXIV = "https://arxiv.org/html/2511.12615v2"
THK = "https://www.acorn-ind.co.uk/_assets/THK-Ball-Screw.pdf"
NSK = "https://www.nsk.com/content/dam/nsk/common/catalogs/ctrgPdf/precision/e3162.pdf"
KYPIPE = "https://kypipe.com/?p=9602"
MIKI = "https://www.mikipulley.co.jp/EN/Services/Tech_data/tech24.html"
S8 = "https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf"
UFL = "https://web.mae.ufl.edu/designlab/Lab%20Assignments/Fastener%20Design%20Guide.pdf"
WPI = "https://users.wpi.edu/~cfurlong/me3320/lect09-10/Lect09-10.pdf"
DODGE = "https://tanriverdirulman.com/pdf/DODGE-YATAKLI-RULMAN-KATALOGU.pdf"
NTN = "https://ntnamericas.com/wp-content/uploads/2020/12/2203E_Web.pdf"
KOYO = "https://koyo.jtekt.co.jp/en/support/catalog-download/uploads/catbs004en_b.pdf"

OM = "SRC-ORIENTAL-TECH-REF-01"


def _at(source_id: str, url: str, where: str) -> dict[str, str]:
    return {"sourceId": source_id, "locator": f"{url}, {where}"}


RECORDS: dict[str, dict[str, Any]] = {
    "drive.linear-feed-speed.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Linear speed as the shaft speed times the travel per revolution: the lead for a screw, π times the pitch diameter for a pulley or pinion, which is pitch times teeth for a timing belt (d = p·z/π). The motor speed is the shaft speed times the reduction ratio. Reproduces the source's ball screw and belt examples (13.6 mm/s and 192 mm/s).",
        "sourceLocators": [
            _at(OM, OM_TECH, "p. H-3, ball screw and belt or rack-and-pinion drive symbols"),
            _at(OM, OM_TECH, "p. H-8, ball screw example V = NM·PB/(60·i)"),
            _at(OM, OM_TECH, "pp. H-11 and H-12, belt example V = NM·π·D/(60·i)"),
            _at("SRC-GATES-TIMING-BELT-THEORY-01", GATES, "p. 3, Eq. (1), d = p·zp/π"),
            _at("SRC-KHK-RACK-LINEAR-01", KHK, "p. 1, linear distance = π × pitch diameter"),
        ],
        "applicability": [
            "Rigid screw, belt or rack-and-pinion drive without slip",
            "Constant reduction ratio between the motor and the drive shaft",
        ],
        "limitations": [
            "Belt stretch, screw lead error and backlash are not included",
            "Speed limits of the screw, belt or motor are not checked",
        ],
        "goldenTests": [
            "test_feed_speed_ball_screw_oriental_example",
            "test_feed_speed_belt_oriental_example",
            "test_feed_speed_inverse_and_belt_teeth",
            "test_feed_speed_input_errors",
            "test_travel_per_revolution_without_a_speed",
            "test_travel_per_revolution_still_refuses_two_speeds",
        ],
    },
    "motion.linear-move-time-profile.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Rest-to-rest trapezoid: from the move time and the acceleration and deceleration times the peak speed is L/(t − ts − (ta + td)/2), the source's V = L/(t0 − t1) when both ramps equal t1 and ts = 0, and the rates are V/ta and V/td; from the speed and acceleration limits the shortest time is L/V + V/(2a) + V/(2d), or the triangular 2·√(L/a) form when L is too short to reach V, which is the source's time equation with zero starting speed.",
        "sourceLocators": [
            _at(
                OM,
                OM_TECH,
                "p. H-5, acceleration/deceleration operation f2 = (A − f1·t1)/(t0 − t1)",
            ),
            _at(
                "SRC-ORIENTAL-ACTUATOR-SELECTION-01",
                OM_ACT,
                "p. H-28, triangular and trapezoidal drive, VRmax and positioning time T",
            ),
            _at("SRC-ARXIV-2511-12615-01", ARXIV, "§3.1, Eqs. (5) and (6), T = s/v + v/a"),
        ],
        "applicability": [
            "Start and end at rest, constant acceleration and deceleration",
            "Settling time added after the move",
        ],
        "limitations": [
            "Jerk limits (S-curves) are not applied",
            "Motor torque and speed limits are checked by separate formulas",
        ],
        "goldenTests": [
            "test_move_profile_from_timing_trapezoid",
            "test_move_profile_triangle_when_ramps_fill_the_time",
            "test_move_profile_minimum_time_trapezoid",
            "test_move_profile_minimum_time_triangle",
            "test_move_profile_input_errors",
        ],
    },
    "ballscrew.axis-acceleration-torque.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Motor torque of a direct-drive ball screw axis: load torque Fa·Ph/(2π·η) from friction and external force (THK Eq. 48, NSK Eq. 26), plus J·ω′ with ω′ = 2π·a/Ph and J = m(Ph/2π)² + Js + coupling + motor (THK Eq. 49, NSK Eq. 30; the linear-mass term is not divided by η). The screw inertia from its diameter and length is π·ρ·D⁴·L/32 (NSK Eq. 31). Reproduces THK's worked example (Tk ≈ 4.73 N·m, Tg ≈ −4.49 N·m).",
        "sourceLocators": [
            _at(
                "SRC-THK-BALLSCREW-CAT-01",
                THK,
                "pp. A15-61 and A15-63, Eqs. (45) to (49), rotational torque and torque for acceleration",
            ),
            _at(
                "SRC-THK-BALLSCREW-CAT-01",
                THK,
                "p. B15-80, worked example: T1 = 120 N·mm, J = 3.39×10⁻³ kg·m², Tk = 4730 N·mm",
            ),
            _at(
                "SRC-NSK-PRECISION-CAT-01",
                NSK,
                "pp. B63-B64, Eqs. 26 and 28 to 31, drive torque and moment of inertia of a cylinder",
            ),
        ],
        "applicability": [
            "Ball screw driven directly or through a rigid coupling",
            "Constant linear acceleration of a rigid moving mass",
        ],
        "limitations": [
            "Gear stages between motor and screw are not modelled; use a direct drive or reflect them first",
            "Support bearing and seal friction must be included in preloadTorque by the user",
        ],
        "goldenTests": [
            "test_ballscrew_axis_torque_constant_speed",
            "test_ballscrew_axis_torque_accelerating",
            "test_ballscrew_acceleration_torque_thk_example",
            "test_ballscrew_acceleration_torque_from_screw_size",
            "test_ballscrew_acceleration_torque_input_errors",
            "test_ballscrew_torque_constant_speed_needs_no_screw_inertia",
            "test_ballscrew_torque_constant_speed_keeps_given_screw_inertia",
            "test_ballscrew_torque_still_needs_screw_when_accelerating",
            "test_ballscrew_axis_torque_from_motor_speed_and_acceleration_time",
            "test_ballscrew_axis_torque_acceleration_input_errors",
        ],
    },
    "mechanics.gd2-inertia.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "J = GD²/4: GD² is the weight times the square of the diameter in the gravitational system (kgf·m²), so with the weight in kgf taken as the mass in kg and D = 2R it is four times the mass moment of inertia J = M·R² in kg·m². Reproduces the source's conversion of GD² = 1230 to 307.5 kg·m².",
        "sourceLocators": [
            _at(OM, OM_TECH, "p. H-4, formula for the relation between J and GD², J = GD²/4"),
            _at("SRC-MIKI-TECH24-01", MIKI, "SI and gravitational units of inertia, GD² = W·D²"),
            _at("SRC-KYPIPE-APPENDIX-G-01", KYPIPE, "Appendix G, G.27 solution, WR² = GD²/4"),
        ],
        "applicability": ["Catalogue GD² of motors, reducers, flywheels and rotors"],
        "limitations": ["GD² in N·m² (some older catalogues) must first be divided by g"],
        "goldenTests": ["test_gd2_to_inertia_and_back", "test_gd2_needs_exactly_one_input"],
    },
    "joint.bolt-group-direct-shear.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Equal bolts sharing a load through the group's centroid: each takes V/n (Shigley primary shear), and the average shear stress is that load over the bolt's area in the shear plane times the number of shear planes (Shigley Eq. 8-53, single and double shear); shear strength 0.577·Sy by distortion energy. Checked by hand.",
        "sourceLocators": [
            _at("SRC-SHIGLEY-CH8-SLIDES-01", S8, "PDF p. 83, Eq. 8-53, failure by shear of bolt"),
            _at("SRC-SHIGLEY-CH8-SLIDES-01", S8, "PDF p. 89, primary shear F′ = V/n"),
            _at("SRC-UFL-FASTENER-GUIDE-01", UFL, "p. 2 (PDF p. 4), single and double shear"),
            _at("SRC-WPI-ME3320-LECT09-01", WPI, "p. 13, Ssy = 0.577·Sy"),
        ],
        "applicability": [
            "Bearing-type (non-slip-critical) bolted joints in shear",
            "Load through the centroid of equal bolts",
        ],
        "limitations": [
            "Eccentric loads (secondary shear) and bearing on the plates are not checked",
            "Friction-grip joints are sized by the slip formula instead",
        ],
        "goldenTests": [
            "test_bolt_group_shear_thread_area_by_hand",
            "test_bolt_group_shear_shank_double_shear",
            "test_bolt_group_shear_input_errors",
        ],
    },
    "bearing.equivalent-dynamic-load.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "P = X·Fr + Y·Fa with X and Y entered, or, for single-row deep-groove ball bearings, e and Y interpolated linearly in the Fa/C0 table (or the f0·Fa/C0 table of ISO 281 when f0 is given), X = 1, Y = 0 for Fa/Fr ≤ e and X = 0.56 above. Reproduces NTN's worked example for a 6208 (e = 0.30, P ≈ 4.38 kN).",
        "sourceLocators": [
            _at(
                "SRC-DODGE-MOUNTED-METRIC-01",
                DODGE,
                "PDF p. 9, Table 1 'Radial/Thrust factors', Fa/C0 0.014 to 0.560",
            ),
            _at(
                "SRC-NTN-CAT2203-01",
                NTN,
                "p. B-27, deep groove ball bearing f0·Fa/C0r table, 0.172 to 6.89",
            ),
            _at(
                "SRC-NTN-CAT2203-01",
                NTN,
                "p. A-41, 6208 example with Fa = 1.8 kN, proportional interpolation, e = 0.30, Pr = 4.38 kN",
            ),
            _at("SRC-KOYO-BS004-01", KOYO, "p. B7, f0·Fa/C0r table and f0 from the bearing table"),
        ],
        "applicability": [
            "Radial loads with X and Y from the matching table",
            "Table option: single-row deep-groove ball bearings",
        ],
        "limitations": [
            "Clearance classes other than normal change e, X and Y",
            "Fa/C0 above the last table row is refused",
        ],
        "goldenTests": [
            "test_bearing_xy_from_fa_c0_table",
            "test_bearing_xy_ntn_example_with_f0",
            "test_bearing_xy_small_axial_load",
            "test_bearing_xy_table_errors",
        ],
    },
}


def source_ids(formula_id: str) -> list[str]:
    """The source ids a record cites, in order and without repeats."""
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))
