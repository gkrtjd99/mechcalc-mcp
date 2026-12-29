"""Verification records for gears: geometry, forces, bending and contact stress, gear trains, worm and bevel gears.
Every locator was opened and checked; where a test reproduces a published worked example, the
method says so."""

from __future__ import annotations

from typing import Any

KHK_DIM = "https://khkgears.net/new/gear_knowledge/gear_technical_reference/calculation_gear_dimensions.html"
KHK_INV = (
    "https://khkgears.net/new/gear_knowledge/gear_technical_reference/involute_gear_profile.html"
)
KHK_TRAIN = "https://khkgears.net/new/gear_knowledge/gear_technical_reference/gear-trains.html"
KHK_FORCE = "https://khkgears.net/new/gear_knowledge/gear_technical_reference/gear_forces.html"
NPTEL = "https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/2_{}.pdf"
SH14 = "https://highered.mheducation.com/sites/dl/free/9814595284/1054140/Budynas_Chapter_14.pdf"


def _at(source_id: str, url: str, where: str) -> dict[str, str]:
    return {"sourceId": source_id, "locator": f"{url}, {where}"}


def _nptel(lecture: int, where: str) -> dict[str, str]:
    return _at(f"SRC-NPTEL-MD2-GEARS-L{lecture:02d}", NPTEL.format(lecture), where)


RECORDS: dict[str, dict[str, Any]] = {
    "gear.spur-geometry.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Standard full-depth spur gear relations; reproduces KHK Table 4.1 (m = 3, z = 12/24) and NPTEL Lecture 4 worked example 1, solution II (m = 2.5, z = 16/40), including its contact ratio 1.607.",
        "sourceLocators": [
            _at("SRC-KHK-GTR-DIMENSIONS-01", KHK_DIM, "Section 4.1 (1), Table 4.1"),
            _at("SRC-KHK-GTR-INVOLUTE-01", KHK_INV, "Section 3.3, Eqs. (3.4) and (3.5)"),
            _nptel(3, "p. 3, Table 3.1 (standard tooth system)"),
            _nptel(4, "pp. 1-6, worked example 1, solutions I and II"),
            _nptel(2, "p. 14, Eqs. (2.13) and (2.14); pp. 12-13, Eqs. (2.6) and (2.7)"),
        ],
        "applicability": [
            "External involute spur gears, standard full-depth teeth, no profile shift",
            "Standard centre distance",
        ],
        "limitations": [
            "Profile shift, stub teeth and internal gears are not covered",
            "Contact ratio ignores tip chamfer and tip relief",
        ],
        "goldenTests": [
            "test_spur_geometry_khk_table_4_1",
            "test_spur_geometry_nptel_lecture_4_solution_2",
        ],
    },
    "gear.helical-geometry.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Normal-module helical relations; reproduces NPTEL Lecture 12 problem 2 (mn = 4, β = 30°, z = 18/72) for transverse module and pressure angle, diameters, pitches and virtual teeth, and the reference and base diameters and transverse pressure angle of KHK Table 4.9.",
        "sourceLocators": [
            _nptel(12, "p. 5, problem 2, steps 1-12; p. 6, virtual tooth counts"),
            _at("SRC-KHK-GTR-DIMENSIONS-01", KHK_DIM, "Section 4.3 (1), Table 4.9"),
        ],
        "applicability": [
            "Parallel-axis helical gears in the normal module system",
            "Standard centre distance, no profile shift",
        ],
        "limitations": [
            "Profile-shifted helical gears change the centre distance and tip diameters",
            "The overlap (face) contact ratio is not computed",
        ],
        "goldenTests": [
            "test_helical_geometry_nptel_lecture_12_problem_2",
            "test_helical_geometry_khk_table_4_9_diameters",
            "test_helical_gear_pinion_alone",
        ],
    },
    "gear.contact-ratio.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Length of the path of contact from tip and base radii, divided by the base pitch; working pressure angle from the base radii and the actual centre distance. Reproduces NPTEL Lecture 4 worked example 1, solution II (path 11.854 mm, contact ratio 1.607) and its stretched-centre-distance pressure angle of 22.21°.",
        "sourceLocators": [
            _nptel(2, "p. 14, Eqs. (2.13) and (2.14); pp. 12-13, Eqs. (2.6) and (2.7)"),
            _nptel(4, "pp. 5-6, worked example 1, solution II and part (e)"),
            _at("SRC-KHK-GTR-INVOLUTE-01", KHK_INV, "Section 3.3, Eqs. (3.4) and (3.5)"),
        ],
        "applicability": [
            "External involute spur pairs, including profile-shifted gears",
            "Any centre distance at which the pair still meshes",
        ],
        "limitations": [
            "Transverse contact ratio only; overlap ratio of helical gears is not added",
            "Tip chamfer, tip relief and undercut are not modelled",
        ],
        "goldenTests": [
            "test_contact_ratio_nptel_solution_2",
            "test_contact_ratio_stretched_centre_distance",
        ],
    },
    "gear.tooth-forces.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Pitch-point force components from the transmitted torque; reproduces NPTEL Lecture 12 problem 1 (75 kW, 740 rpm, z = 19, mn = 10 mm, β = 23°: Ft ≈ 9375 N, Fr ≈ 3706 N, Fa ≈ 3980 N, Fn ≈ 10838 N; the source rounds the pitch-line velocity to 8 m/s).",
        "sourceLocators": [
            _nptel(7, "pp. 1-2, Eqs. (7.1) to (7.5)"),
            _nptel(12, "p. 2, problem 1 solution"),
            _at("SRC-KHK-GTR-FORCES-01", KHK_FORCE, "Section 12.1"),
        ],
        "applicability": [
            "Spur and parallel-axis helical gears",
            "Steady torque, load at the pitch point",
        ],
        "limitations": [
            "Mesh friction and dynamic load are not included",
            "Force directions depend on helix hand and rotation; only magnitudes are given",
        ],
        "goldenTests": ["test_tooth_forces_nptel_helical_problem_1", "test_tooth_forces_spur"],
    },
    "gear.lewis-bending-stress.v1": {
        "status": "golden_tested",
        "level": "indicative",
        "method": "Lewis equation in SI form with the Barth and AGMA velocity factors; Lewis form factors from Shigley Table 14-2 with linear interpolation. Checked by hand-worked cases.",
        "sourceLocators": [
            _at(
                "SRC-SHIGLEY10-SI-CH14-01",
                SH14,
                "p. 730, Table 14-2; p. 731, Eqs. (14-6a) to (14-6d) and (14-8)",
            ),
            _nptel(7, "pp. 2-4, Section 7.3, Eqs. (7.6) to (7.11)"),
        ],
        "applicability": [
            "Spur gears with 20° full-depth teeth; helical gears with the virtual tooth count",
            "Preliminary sizing where life and reliability are not critical",
        ],
        "limitations": [
            "Load at the tooth tip without load sharing; fillet stress concentration ignored",
            "AGMA 2001 overload, size, load-distribution, rim and life factors not included",
        ],
        "goldenTests": [
            "test_lewis_allowable_force_without_load",
            "test_lewis_stress_with_load",
            "test_lewis_bending_by_hand",
            "test_lewis_table_interpolation",
            "test_lewis_form_factor_at_tabulated_teeth",
            "test_lewis_form_factor_between_rows_is_linear",
        ],
    },
    "gear.spur-contact-stress.v1": {
        "status": "source_verified",
        "level": "indicative",
        "method": "Hertz contact of the pitch-point radii of curvature with the AGMA elastic coefficient; reproduces Shigley Example 14-3 (steel pinion on cast-iron gear, Cp = 150 927 √Pa, σc = 511.5 MPa, load-based safety factor 1.28).",
        "sourceLocators": [
            _at(
                "SRC-SHIGLEY10-SI-CH14-01",
                SH14,
                "p. 736, Eqs. (14-11) to (14-14); pp. 736-737, Example 14-3",
            ),
        ],
        "applicability": [
            "External spur gears, contact at the pitch point",
            "Linear-elastic materials",
        ],
        "limitations": [
            "AGMA 2001 factors other than the velocity factor are not included",
            "Not exact for helical gears; sliding and lubrication effects ignored",
        ],
        "goldenTests": ["test_contact_stress_shigley_example_14_3"],
    },
    "gear.train-ratio.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Product of the stage ratios of driven to driver teeth; reproduces KHK Table 2.1 (10/24 and 12/30, overall ratio 6, 1200 to 200 rpm, output turning the same way as the input).",
        "sourceLocators": [
            _at(
                "SRC-KHK-GTR-TRAINS-01",
                KHK_TRAIN,
                "Sections 2.1 and 2.2, Eqs. (2.1), (2.3) and (2.4), Table 2.1",
            ),
        ],
        "applicability": [
            "Simple and compound trains of external spur or helical meshes",
            "Up to three stages",
        ],
        "limitations": [
            "Planetary trains are not covered",
            "Mesh efficiency is one value for every stage",
        ],
        "goldenTests": [
            "test_gear_train_khk_table_2_1",
            "test_gear_train_single_stage",
            "test_speed_outputs_are_left_out_without_a_speed",
        ],
    },
    "gear.worm-geometry-efficiency.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Worm lead, lead angle and centre distance in the axial module system, mesh efficiency with the worm driving and the self-locking friction limit; reproduces NPTEL Lecture 16 problem 1 (lead 25.12 mm, lead angle 9.09°, sliding velocity 7.82 m/s, efficiency 0.859; its printed centre distance of 79 mm is an arithmetic slip for 0.5·(50 + 128) = 89 mm) and the lead angle and centre distance of KHK Table 4.23.",
        "sourceLocators": [
            _nptel(16, "pp. 2-3, problem 1 (a) and (b); p. 7, efficiency"),
            _nptel(15, "p. 4, Eq. (15.7); p. 12, Eq. (15.21)"),
            _at(
                "SRC-KHK-GTR-DIMENSIONS-01",
                KHK_DIM,
                "Section 4.6 (1), Table 4.23; Section 4.6 (4), Eq. (4.27)",
            ),
        ],
        "applicability": [
            "Cylindrical worm and wheel with a 90° shaft angle",
            "Worm driving, steady running",
        ],
        "limitations": [
            "Bearing, seal and churning losses are not included",
            "Friction coefficient must be read from data at the sliding velocity",
        ],
        "goldenTests": [
            "test_worm_geometry_without_friction",
            "test_worm_efficiency_with_friction",
            "test_worm_nptel_lecture_16_problem_1",
            "test_worm_khk_table_4_23_and_self_locking",
            "test_worm_efficiency_from_lead_angle_only",
            "test_worm_lead_angle_with_geometry_matches_pitch_diameter_path",
            "test_speed_outputs_are_left_out_without_a_speed",
        ],
    },
    "gear.straight-bevel-geometry.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Pitch cone angles from the tooth counts and shaft angle, cone distance, virtual teeth, mean diameter and mid-face tooth forces; reproduces KHK Table 4.16 (z = 20/40, m = 3: 26.56505°, 63.43495°, R = 67.08204 mm) and NPTEL Lecture 14 problems 1 (60° shaft angle) and 2 (90°).",
        "sourceLocators": [
            _at("SRC-KHK-GTR-DIMENSIONS-01", KHK_DIM, "Section 4.4 (1), Table 4.16"),
            _nptel(
                13,
                "p. 3, Eqs. (13.1) and (13.2); p. 4, Eqs. (13.3) and (13.4); p. 8, Eqs. (13.5) to (13.10)",
            ),
            _nptel(14, "pp. 1-2, problem 1; pp. 3-4, problem 2"),
            _at("SRC-KHK-GTR-FORCES-01", KHK_FORCE, "Section 12.2"),
        ],
        "applicability": [
            "Straight bevel gears with intersecting shafts",
            "Dimensions at the outer end, forces at mid-face",
        ],
        "limitations": [
            "Gleason unequal addendum, tip and root angles are not computed",
            "Spiral bevel and hypoid gears are not covered",
        ],
        "goldenTests": [
            "test_bevel_khk_table_4_16",
            "test_bevel_nptel_problem_1_sixty_degrees",
            "test_bevel_nptel_problem_2_forces",
        ],
    },
}
