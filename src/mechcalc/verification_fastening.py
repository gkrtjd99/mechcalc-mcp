"""Verification records for power screws, bolted-joint stiffness and preload, keys, pins and
welds. Every locator was opened and checked; where a published example is reproduced, the test
named in goldenTests uses the source's numbers."""

from __future__ import annotations

from typing import Any

S8 = "https://web.itu.edu.tr/~halit/Makel/Ch_8_slides_m.pdf"
S9 = "https://web.itu.edu.tr/~halit/Makel/Ch_9_slides_m.pdf"
HU8 = "https://eis.hu.edu.jo/acuploads/10526/CH%208.pdf"
SH7 = "https://highered.mheducation.com/sites/dl/free/0070668612/365766/chapter07.pdf"
WIKI = "https://en.wikipedia.org/wiki/Leadscrew"
ETB = "https://engineeringtoolbox.com/bolt-threads-stress-d_856.html"
UFL = "https://web.mae.ufl.edu/designlab/Lab%20Assignments/Fastener%20Design%20Guide.pdf"

SLIDES8 = "SRC-SHIGLEY-CH8-SLIDES-01"
SLIDES9 = "SRC-SHIGLEY-CH9-SLIDES-01"
NOTES8 = "SRC-HU-SHIGLEY-CH8-NOTES-01"


def _at(source_id: str, url: str, where: str) -> dict[str, str]:
    return {"sourceId": source_id, "locator": f"{url}, {where}"}


RECORDS: dict[str, dict[str, Any]] = {
    "screw.power-screw-torque.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Square-thread raising and lowering torque from the force balance on an unrolled thread, with the thread friction terms multiplied by sec α for an angled thread and a separate collar torque F·fc·dc/2; reproduces Shigley Example 8-1 (TR = 26.18 N·m, TL = 9.77 N·m, e = 0.311).",
        "sourceLocators": [
            _at(SLIDES8, S8, "PDF pp. 16-20, Eqs. 8-1, 8-2 and 8-6, self-locking condition"),
            _at(SLIDES8, S8, "PDF pp. 22-25, Example 8-1 (a)-(c)"),
            _at(NOTES8, HU8, "pp. 3-4, raising and lowering torque, Acme sec α, collar torque"),
            _at(
                "SRC-WIKIPEDIA-LEADSCREW-01",
                WIKI,
                "section Mechanics, Non-zero thread angle (lowering torque with sec α)",
            ),
        ],
        "applicability": [
            "Sliding-contact square, Acme or trapezoidal power screws",
            "Steady sliding friction and a thrust collar loaded at its mean diameter",
        ],
        "limitations": [
            "Starting friction, lubrication changes and wear are not modelled",
            "The self-locking flag ignores vibration, which can back-drive a marginal screw",
        ],
        "goldenTests": [
            "test_power_screw_efficiency_without_load",
            "test_power_screw_torque_with_load",
            "test_power_screw_example_8_1_torque_and_efficiency",
            "test_acme_thread_needs_more_torque_and_self_locking_flag",
        ],
    },
    "screw.power-screw-thread-stresses.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Body torsion and axial stress at the root diameter, bearing and cantilever root bending of the first engaged thread carrying 0.38 of the load, combined into a three-dimensional stress state at the thread root; reproduces Shigley Example 8-1 (d)-(h) (σ' = 48.7 MPa, τmax = 27.3 MPa).",
        "sourceLocators": [
            _at(SLIDES8, S8, "PDF p. 21, share of the load on the first thread"),
            _at(SLIDES8, S8, "PDF pp. 26-29, Example 8-1 (d)-(h)"),
            _at(NOTES8, HU8, "pp. 5-6, power screw body and thread stresses"),
        ],
        "applicability": [
            "Square or Acme power screw with a solid nut of six or more engaged threads"
        ],
        "limitations": [
            "Buckling of the screw in compression is not checked",
            "The 0.38 load share is an experimental average",
        ],
        "goldenTests": ["test_power_screw_example_8_1_stresses"],
    },
    "joint.metric-thread-stress-area.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Stress area as the area of a rod whose diameter is the mean of the basic pitch diameter (d − 3√3/8·p, from the 60° basic profile) and the external root diameter (d1 − H/6 = d − 17√3/24·p), which equals π/4·(d − 0.9382p)²; reproduces the tensile-stress and minor-diameter areas of Shigley Table 8-1.",
        "sourceLocators": [
            _at(SLIDES8, S8, "PDF p. 7, Fig. 8-2 basic metric profile"),
            _at(SLIDES8, S8, "PDF p. 8, Table 8-1"),
            _at(SLIDES8, S8, "PDF p. 10, definition of the tensile stress area"),
            _at(
                "SRC-ENGTOOLBOX-BOLT-STRESS-AREA-01",
                ETB,
                "section ISO 898 Bolts Tensile Stress Area, Eq. (2)",
            ),
        ],
        "applicability": ["ISO metric M-series external threads, coarse and fine pitch"],
        "limitations": [
            "Basic dimensions only, without tolerance classes",
            "MJ threads with a larger root radius have slightly different areas",
        ],
        "goldenTests": ["test_metric_stress_area_matches_table_8_1"],
    },
    "joint.bolt-member-stiffness.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Bolt as threaded and plain portions in series; members as two identical 30° frusta of one material (Shigley Eq. 8-21, which reduces to Eq. 8-22 for dw = 1.5d); joint constant from the parallel springs. The member stiffness and C reproduce Shigley Table 8-12 for a 1/2-13 steel bolt; the bolt stiffness is checked by hand.",
        "sourceLocators": [
            _at(SLIDES8, S8, "PDF pp. 42-44, procedure for fastener stiffness"),
            _at(SLIDES8, S8, "PDF pp. 47-49, Eqs. 8-19, 8-21 and 8-22"),
            _at(SLIDES8, S8, "PDF p. 60, stiffness constant C and Table 8-12"),
            _at(NOTES8, HU8, "pp. 8-10, fastener stiffness, member stiffness, joint constant"),
        ],
        "applicability": [
            "Through-bolt or cap-screw joints whose clamped members share one material",
            "Members wide enough to contain the 30° pressure cone",
        ],
        "limitations": [
            "Mixed-material grips and gaskets need the frusta added separately",
            "Thread and nut compliance are not included",
        ],
        "goldenTests": [
            "test_member_stiffness_matches_table_8_12",
            "test_bolt_stiffness_by_hand",
        ],
    },
    "joint.preloaded-tension-joint.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Bolt and members as parallel springs sharing the external load in the ratio C : (1 − C) on top of the preload, with the proof-based yield factor, the load factor and the separation factor of Shigley Eqs. 8-24 to 8-32; checked by hand.",
        "sourceLocators": [
            _at(SLIDES8, S8, "PDF p. 61, Eqs. 8-24 and 8-25"),
            _at(SLIDES8, S8, "PDF p. 68, Eqs. 8-28 to 8-30"),
            _at(SLIDES8, S8, "PDF p. 69, Eqs. 8-31 and 8-32"),
            _at(NOTES8, HU8, "pp. 10-12, external load, load factors and recommended preload"),
        ],
        "applicability": ["Statically loaded tension joints, load per bolt"],
        "limitations": [
            "Fatigue under fluctuating load is not checked",
            "Preload scatter, embedding and thermal effects are not included",
        ],
        "goldenTests": [
            "test_bolt_joint_loads_without_area_and_strength",
            "test_bolt_joint_with_area_and_strength",
            "test_preloaded_tension_joint_by_hand",
            "test_tension_joint_separation",
            "test_tension_joint_proof_load_alone",
            "test_tension_joint_preload_fraction",
            "test_tension_joint_without_external_load_is_infinite",
            "test_tension_joint_optional_input_errors",
        ],
    },
    "key.parallel-key-stress.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Key force at the shaft surface from the torque, shear across the key width and bearing on the smaller of the shaft keyway depth t1 and the part above it h − t1 (half the height when no depth is given), with Ssy = 0.577·Sy; reproduces Shigley Example 7-6 (key length 1.34 in for a design factor of 2.80), and the keyway-depth cases are checked by hand.",
        "sourceLocators": [
            _at(
                "SRC-SHIGLEY8-CH7-01",
                SH7,
                "p. 379, square and rectangular keys; pp. 382-383, Example 7-6 and Fig. 7-19",
            ),
        ],
        "applicability": ["Square or rectangular parallel keys under steady torque"],
        "limitations": [
            "Uniform stress along the key is assumed",
            "Fatigue and keyseat stress concentration are shaft checks",
        ],
        "goldenTests": [
            "test_key_example_7_6",
            "test_key_bearing_without_depths_uses_half_height",
            "test_key_bearing_uses_the_hub_side_above_the_shaft_keyway",
            "test_key_bearing_from_the_hub_keyway_depth_alone",
            "test_key_minimum_bearing_length_uses_the_contact_height",
        ],
    },
    "key.pin-shear-bearing.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Simple direct shear over the loaded pin sections and average bearing stress on the projected area d·t, as for bolts, rivets and pins in shear joints; shear strength 0.577·Sy. Checked by hand.",
        "sourceLocators": [
            _at(SLIDES8, S8, "PDF p. 81, failure modes of joints in shear"),
            _at(SLIDES8, S8, "PDF p. 83, Eq. 8-53"),
            _at(SLIDES8, S8, "PDF pp. 85-86, bearing stress and edge distance"),
            _at("SRC-UFL-FASTENER-GUIDE-01", UFL, "p. 2 (PDF p. 4), single and double shear"),
            _at("SRC-SHIGLEY8-CH7-01", SH7, "p. 382, Example 7-6, Ssy = 0.577·Sy"),
        ],
        "applicability": ["Clevis, cross and dowel pins and fitted bolts in shear"],
        "limitations": [
            "Pin bending and edge tear-out are not checked",
            "Equal load sharing between shear planes is assumed",
        ],
        "goldenTests": [
            "test_pin_stresses_without_strength",
            "test_pin_safety_with_strength",
            "test_pin_double_shear_by_hand",
            "test_pin_without_bearing_thickness",
        ],
    },
    "weld.fillet-direct-shear.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Load carried entirely as shear on the minimum throat area 0.707·h·L (Shigley Eq. 9-3), conservative for transverse fillets; reproduces the primary shear stress of Shigley Example 9-1 (19.5 MPa on 1280 mm²).",
        "sourceLocators": [
            _at(SLIDES9, S9, "PDF pp. 16-17, Eq. 9-3"),
            _at(SLIDES9, S9, "PDF p. 25, Example 9-1 (b)"),
        ],
        "applicability": ["Equal-leg fillet welds loaded through the weld group's centroid"],
        "limitations": [
            "Fatigue and base-metal strength are not checked",
            "Normal stress on the throat of transverse fillets is ignored",
        ],
        "goldenTests": [
            "test_fillet_throat_without_load",
            "test_fillet_stress_with_load",
            "test_fillet_direct_shear_example_9_1_primary",
            "test_fillet_weld_from_throat_thickness",
            "test_fillet_weld_needs_exactly_one_size",
        ],
    },
    "weld.fillet-group-torsion.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Weld lines treated as lines of unit width with the throat area and unit polar moment of Shigley Table 9-1 (cases 2, 4, 5 and 6), J = 0.707·h·Ju; primary shear V/A and secondary shear M·r/J added as vectors at each weld end or corner. Reproduces Shigley Example 9-1 (τmax = 43.9 MPa).",
        "sourceLocators": [
            _at(SLIDES9, S9, "PDF p. 18, primary and secondary shear"),
            _at(SLIDES9, S9, "PDF p. 20, J = 0.707·h·Ju"),
            _at(SLIDES9, S9, "PDF pp. 21-22, Table 9-1"),
            _at(SLIDES9, S9, "PDF pp. 23-29, Example 9-1"),
        ],
        "applicability": ["Equal-leg fillet weld groups loaded in their own plane"],
        "limitations": [
            "Elastic line-weld model; plastic redistribution is not included",
            "Out-of-plane bending of the weld group is not covered",
        ],
        "goldenTests": [
            "test_weld_group_geometry_without_load",
            "test_weld_group_stresses_with_load",
            "test_weld_group_torsion_example_9_1",
            "test_weld_group_symmetric_patterns_by_hand",
        ],
    },
}
