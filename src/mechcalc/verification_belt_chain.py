"""Verification records for belt and chain drives: V-belts, flat belts, timing belts and roller chains.
Every locator was opened and checked; where a result is derived from a published one rather than
printed in it, the method says so."""

from __future__ import annotations

from typing import Any

HU17 = "https://eis.hu.edu.jo/ACUploads/10526/CH%2017.pdf"
NPTEL1 = "https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod13les1.pdf"
NPTEL2 = "https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod13les2.pdf"
NPTEL3 = "https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod13les3.pdf"
GCU = "https://edshare.gcu.ac.uk/3303/2/files/belt_drives_worked_examples.pdf"
GATES = "https://gates.com/content/dam/documents-library/installation-guides/BeltSizingGuide.pdf"
KHURMI = "R. S. Khurmi and J. K. Gupta, A Textbook of Machine Design, S. Chand, ch. 21 Chain Drives"


def _at(source_id: str, url: str, where: str) -> dict[str, str]:
    return {"sourceId": source_id, "locator": f"{url}, {where}"}


BELT_CAPSTAN = [
    _at("SRC-NPTEL-BELT-L1-01", NPTEL1, "p. 8, Eq. 13.1.10; p. 9, Eq. 13.1.11; p. 10, Eq. 13.1.13"),
    _at(
        "SRC-HU-SHIGLEY10-CH17-01",
        HU17,
        "p. 3, centrifugal tension, initial tension and belting equation",
    ),
]

RECORDS: dict[str, dict[str, Any]] = {
    "belt.drive-geometry.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Exact tangent-line length and wrap angles for open and crossed belts, with the series approximation; reproduces the wrap angle and belt length of the three NPTEL sample problems.",
        "sourceLocators": [
            _at(
                "SRC-NPTEL-BELT-L1-01",
                NPTEL1,
                "pp. 4-5, Sections 13.1.3 and 13.1.4; pp. 10-11, Sample problem",
            ),
            _at("SRC-NPTEL-BELT-L2-01", NPTEL2, "pp. 6-7, Sample Problem"),
            _at("SRC-NPTEL-BELT-L3-01", NPTEL3, "pp. 7-9, Sample Problem"),
            _at(
                "SRC-HU-SHIGLEY10-CH17-01",
                HU17,
                "p. 2, contact angles and belt length for open and crossed drives",
            ),
        ],
        "applicability": ["Two pulleys in one plane, belt measured on its pitch line"],
        "limitations": ["Belt sag, idlers and tensioners are not included"],
        "goldenTests": ["test_nptel_open_belt_geometry", "test_crossed_belt_geometry"],
    },
    "belt.centre-distance-from-length.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Exact centre distance by bisection on the tangent-line length, and the closed-form handbook inverse of the series length; checked by round trip against the NPTEL V-belt sample and against the Gates equal-pulley timing belt example.",
        "sourceLocators": [
            _at("SRC-HU-SHIGLEY10-CH17-01", HU17, "p. 6, V-belt pitch length and centre distance"),
            _at(
                "SRC-GATES-BSG-01",
                GATES,
                "PDF p. 5, Step 4, centre distance for equal and unequal pulleys",
            ),
        ],
        "applicability": ["Open drive, two pulleys"],
        "limitations": ["No allowance for installation and take-up"],
        "goldenTests": [
            "test_centre_distance_round_trip",
            "test_gates_equal_pulley_centre_distance",
        ],
    },
    "belt.pulley-size-from-speed-ratio.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Velocity ratio with belt thickness and slip solved for the driven diameter; reproduces the pulley diameters of the NPTEL flat and V-belt sample problems.",
        "sourceLocators": [
            _at("SRC-NPTEL-BELT-L1-01", NPTEL1, "p. 9, Eq. 13.1.12"),
            _at("SRC-NPTEL-BELT-L2-01", NPTEL2, "pp. 6-7, Sample Problem"),
            _at("SRC-NPTEL-BELT-L3-01", NPTEL3, "pp. 7-8, Sample Problem"),
        ],
        "applicability": ["Flat and V-belt drives; timing belts with zero slip"],
        "limitations": ["Slip is a given constant; it really grows with load"],
        "goldenTests": ["test_nptel_pulley_selection", "test_pulley_slip_and_thickness"],
    },
    "belt.flat-belt-tensions.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Capstan relation with centrifugal tension, effective pull from power and speed, initial tension as the mean of the spans less centrifugal tension; reproduces the GCU flat belt Problem 1. The shaft load is the vector sum of the span tensions, derived from statics rather than printed in the sources.",
        "sourceLocators": [
            *BELT_CAPSTAN,
            _at("SRC-GCU-BELT-EX-01", GCU, "p. 1, Problem 1"),
        ],
        "applicability": ["Flat belt at the point of slip on the governing pulley"],
        "limitations": [
            "Bending stress and belt creep are not included",
            "One friction coefficient for the whole arc",
        ],
        "goldenTests": [
            "test_gcu_flat_belt_problem_1",
            "test_flat_belt_centrifugal_and_shaft_load",
        ],
    },
    "belt.v-belt-tensions.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Capstan relation with the wedge-effect friction μ/sin(β/2) and centrifugal tension; reproduces the tension ratio and total tight-side tension of GCU Problems 2 and 3.",
        "sourceLocators": [
            _at("SRC-NPTEL-BELT-L3-01", NPTEL3, "p. 5, Eq. 13.3.2"),
            *BELT_CAPSTAN,
            _at("SRC-GCU-BELT-EX-01", GCU, "pp. 1-3, Problems 2 and 3"),
        ],
        "applicability": ["V-belts in grooved sheaves at the point of slip"],
        "limitations": [
            "Catalogue power ratings and their correction factors are not included",
            "Flexural tension peaks and belt life are not included",
        ],
        "goldenTests": ["test_gcu_v_belt_problems", "test_v_belt_count_shares_power"],
    },
    "belt.flat-belt-section-from-stress.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Power capacity of a flat belt with its tight side at the allowable stress, solved for the cross-section; reproduces the belt width and section of the two NPTEL flat belt sample problems.",
        "sourceLocators": [
            _at("SRC-NPTEL-BELT-L2-01", NPTEL2, "p. 6, Eq. 13.2.2; pp. 6-8, Sample Problem"),
            _at("SRC-NPTEL-BELT-L1-01", NPTEL1, "pp. 10-11, Sample problem"),
        ],
        "applicability": ["Flat belt of uniform rectangular section"],
        "limitations": ["Bending stress and joint efficiency are not included"],
        "goldenTests": ["test_nptel_flat_belt_section"],
    },
    "belt.timing-belt-geometry.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Pitch diameter from tooth count, preliminary number of belt teeth and teeth in mesh by the Gates sizing method; reproduces both Gates sizing examples (metric AT5 and inch H pitch).",
        "sourceLocators": [
            _at("SRC-GATES-BSG-01", GATES, "PDF p. 3, Steps 3-4; PDF p. 5, Steps 4-5"),
            _at("SRC-GATES-BSG-01", GATES, "pp. 13-14, Belt Sizing Examples, Steps 3-5"),
        ],
        "applicability": ["Two-pulley synchronous belt drive"],
        "limitations": ["Belt tension, tooth shear and stiffness are not included"],
        "goldenTests": ["test_gates_timing_belt_examples", "test_timing_belt_unequal_pulleys"],
    },
    "chain.drive-geometry.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Sprocket pitch diameter from the chordal pitch, number of links for a centre distance, chain speed and the chordal speed drop; reproduces the sprocket diameters, link count, chain length and pitch-line speed of Khurmi Example 21.1 and the quoted 4 % speed variation at 11 teeth.",
        "sourceLocators": [
            _at("SRC-KHURMI-CHAIN-01", KHURMI, "p. 761, Art. 21.4"),
            _at("SRC-KHURMI-CHAIN-01", KHURMI, "p. 762, Arts. 21.5 and 21.6"),
            _at("SRC-KHURMI-CHAIN-01", KHURMI, "pp. 769-770, Art. 21.15"),
            _at("SRC-KHURMI-CHAIN-01", KHURMI, "pp. 772-774, Example 21.1"),
        ],
        "applicability": ["Roller chain on two sprockets in one plane"],
        "limitations": ["Chain sag and wear elongation are not included"],
        "goldenTests": [
            "test_khurmi_chain_example_geometry",
            "test_chordal_speed_variation",
            "test_chain_links_give_both_even_counts_with_their_centre_distances",
        ],
    },
    "chain.centre-distance-from-links.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Closed-form inverse of the link-count formula; checked by round trip against the centre distance and link count of Khurmi Example 21.1.",
        "sourceLocators": [
            _at("SRC-KHURMI-CHAIN-01", KHURMI, "p. 762, Art. 21.6"),
            _at("SRC-KHURMI-CHAIN-01", KHURMI, "pp. 772-774, Example 21.1"),
        ],
        "applicability": ["Roller chain on two sprockets in one plane"],
        "limitations": ["Gives the tight-chain distance; sag allowance is left to the designer"],
        "goldenTests": ["test_chain_centre_distance_round_trip"],
    },
    "chain.working-load-safety.v1": {
        "status": "golden_tested",
        "level": "indicative",
        "method": "Chain pull as power over chain speed, scaled by a service factor and compared with the rated load. Checked against Khurmi Example 21.1: 15 kW at 7.96 m/s gives 1884 N and a factor of 31.3; the book prints 1844 N and 32, an arithmetic slip in the source.",
        "sourceLocators": [
            _at("SRC-KHURMI-CHAIN-01", KHURMI, "p. 767, Table 21.2; p. 768, Art. 21.14"),
            _at("SRC-KHURMI-CHAIN-01", KHURMI, "p. 772, Art. 21.18, steps 8 and 9"),
            _at("SRC-KHURMI-CHAIN-01", KHURMI, "pp. 772-774, Example 21.1"),
        ],
        "applicability": ["Power transmission roller chain at steady speed"],
        "limitations": [
            "Centrifugal tension, impact at engagement and wear life are not included",
            "The rated load and service factor come from the chain maker or handbook",
        ],
        "goldenTests": [
            "test_chain_pull_without_rating",
            "test_chain_safety_with_rating",
            "test_khurmi_chain_load_and_safety",
        ],
    },
}
