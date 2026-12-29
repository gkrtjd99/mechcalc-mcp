"""Verification records for the machine-design formulas (beams, sections, columns, shafts,
fatigue, vibration). Every locator was opened and checked; where a result is derived from a
published one rather than printed in it, the method says so."""

from __future__ import annotations

from typing import Any

from .verification_air_receiver import RECORDS as _AIR_RECEIVER
from .verification_balancing import RECORDS as _BALANCING
from .verification_belt_chain import RECORDS as _BELT_CHAIN
from .verification_disc_spring import RECORDS as _DISC_SPRING
from .verification_drives import RECORDS as _DRIVES
from .verification_energy import RECORDS as _ENERGY
from .verification_fastening import RECORDS as _FASTENING
from .verification_friction_drive import RECORDS as _FRICTION_DRIVE
from .verification_gear import RECORDS as _GEAR
from .verification_heat_conduction import RECORDS as _HEAT_CONDUCTION
from .verification_machining import RECORDS as _MACHINING
from .verification_motion import RECORDS as _MOTION
from .verification_planetary import RECORDS as _PLANETARY
from .verification_pneumatic_sizing import RECORDS as _PNEUMATIC_SIZING
from .verification_pump_system import RECORDS as _PUMP_SYSTEM
from .verification_spring_fit import RECORDS as _SPRING_FIT
from .verification_stress_analysis import RECORDS as _STRESS_ANALYSIS
from .verification_tables import RECORDS as _TABLES
from .verification_tightening_fatigue import RECORDS as _TIGHTENING_FATIGUE
from .verification_tolerance_stack import RECORDS as _TOLERANCE_STACK
from .verification_vibration_isolation import RECORDS as _VIBRATION_ISOLATION

AWC = "https://web-media.awc.org/wp-content/uploads/2021/12/17210710/AWC-DA6-BeamFormulas-0710.pdf"
MST = "https://web.mst.edu/jthomas/classes/2210/formulas/mst_beam_table.pdf"
AISC = "https://enme.umd.edu/~ccfu/ref/a360-16-spec-and-commentary.pdf"
SH8 = "https://highered.mheducation.com/sites/dl/free/0070668612/365766/chapter07.pdf"
HU = "https://eis.hu.edu.jo/ACUploads/10526/CH%206.pdf"
NPTEL = "https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf/1_4.pdf"
MIT = "https://ocw.mit.edu/courses/16-20-structural-mechanics-fall-2002/83f69483e98fe5da25aec1ce707d6efa_ho4a.pdf"
UW1 = "https://faculty.washington.edu/gmiller/WebMoM/MoMpdf/TorsionI.pdf"
UW2 = "https://faculty.washington.edu/gmiller/WebMoM/MoMpdf/TorsionII.pdf"
UW354 = "https://courses.washington.edu/me354a/chap10.pdf"
NASA = "https://ntrs.nasa.gov/api/citations/19690016022/downloads/19690016022.pdf"
MSU = "https://www.egr.msu.edu/classes/me451/jchoi/2014/notes/ME451_L15_Timeresp2nd.pdf"
WPI = "https://users.wpi.edu/~cfurlong/me3901/lect11/Lect11_b.pdf"
UNM = "https://www.unm.edu/~bgreen/ME360/Finite%20Element%20Truss.pdf"
ROYLANCE_PV = "https://web.mit.edu/course/3/3.11/www/modules/pv.pdf"
ROYLANCE_BEAM = "https://web.mit.edu/course/3/3.11/www/modules/bstress.pdf"
SCHMALZ_CUPS = "https://www.schmalz.com/en/support/know-how/vacuum-knowledge/the-vacuum-system-and-its-components/vacuum-suction-cups"
SCHMALZ_FORCE = "https://www.schmalz.com/en-at/support/know-how/vacuum-knowledge/the-vacuum-system-and-its-components/system-design-calculation-example/theoretical-holding-force-of-a-suction-cup"
DOE = "https://www.energy.gov/sites/prod/files/2018/02/f48/DOE%202002_STD-1020-2002.pdf"


def _at(source_id: str, url: str, where: str) -> dict[str, str]:
    return {"sourceId": source_id, "locator": f"{url}, {where}"}


BEAM_APPLIES = ["Prismatic, linear-elastic beam with small deflections", "Static load"]
BEAM_LIMITS = [
    "Shear deformation, support flexibility and self-weight are not included",
    "Real end connections are less ideal than pinned or fully fixed",
]


def _beam(fig: str, slope: str | None, method: str, tests: list[str]) -> dict[str, Any]:
    locators = [_at("SRC-AWC-DA6-01", AWC, fig)]
    if slope:
        locators.append(_at("SRC-MST-BEAM-01", MST, slope))
    return {
        "status": "golden_tested",
        "level": "sizing",
        "method": method,
        "sourceLocators": locators,
        "applicability": list(BEAM_APPLIES),
        "limitations": list(BEAM_LIMITS),
        "goldenTests": tests,
    }


SECTION = {
    "status": "golden_tested",
    "level": "sizing",
    "method": "Second moments from the closed-form integrals for rectangles and circles; section moduli as I divided by the extreme-fibre distance.",
    "sourceLocators": [
        _at(
            "SRC-MIT-1620-HO4A-01", MIT, "p. 1, second moments of rectangular and circular sections"
        ),
        _at("SRC-UW-TORSION-01", UW1, "pp. 14 and 16, polar moment of solid and hollow circles"),
    ],
    "applicability": ["Idealised geometry with sharp corners and a uniform wall"],
    "limitations": ["Corner radii, slots and holes are not included"],
}

SHAFT_APPLIES = ["Round shaft, linear elastic", "Stresses at the outer surface"]

DESIGN_RECORDS: dict[str, dict[str, Any]] = {
    "beam.simply-supported-center-load.v1": _beam(
        "p. 7, Fig. 7",
        "p. 1, case 1 (end slope)",
        "Closed-form elastic beam formulas; stiffness at the load is P divided by the midspan deflection.",
        [
            "test_beam_stiffness_without_load",
            "test_beam_with_load_unchanged",
            "test_beam_moment_without_stiffness",
            "test_beam_cases",
            "test_offset_load_reduces_to_center_load_and_finds_peak_in_long_segment",
            "test_beam_bending_stress_and_safety",
            "test_beam_without_section_modulus_is_unchanged",
        ],
    ),
    "beam.simply-supported-uniform-load.v1": _beam(
        "p. 4, Fig. 1",
        "case 10 (end slope)",
        "Closed-form elastic beam formulas written with the total load W = w·L.",
        [
            "test_beam_cases",
            "test_simply_supported_beam_from_load_per_length",
            "test_uniform_beam_needs_exactly_one_load",
            "test_beam_bending_stress_and_safety",
            "test_beam_without_section_modulus_is_unchanged",
        ],
    ),
    "beam.simply-supported-offset-load.v1": _beam(
        "p. 7, Fig. 8",
        "cases 4 and 5",
        "Closed-form elastic beam formulas for a point load at any position; for a load nearer the right support the beam is mirrored.",
        [
            "test_beam_moment_without_stiffness",
            "test_offset_load_reduces_to_center_load_and_finds_peak_in_long_segment",
            "test_beam_bending_stress_and_safety",
            "test_beam_without_section_modulus_is_unchanged",
        ],
    ),
    "beam.cantilever-end-load.v1": _beam(
        "p. 10, Fig. 13",
        "case 19 (free-end slope)",
        "Closed-form elastic cantilever formulas; tip stiffness is P divided by the tip deflection.",
        [
            "test_beam_stiffness_without_load",
            "test_beam_with_load_unchanged",
            "test_beam_moment_without_stiffness",
            "test_beam_cases",
            "test_cantilever_tip_stiffness_and_slope",
            "test_gantry_frame_chain",
            "test_beam_bending_stress_and_safety",
            "test_beam_without_section_modulus_is_unchanged",
        ],
    ),
    "beam.cantilever-uniform-load.v1": _beam(
        "p. 9, Fig. 12",
        "case 28 (free-end slope)",
        "Closed-form elastic cantilever formulas written with the total load W = w·L.",
        [
            "test_beam_cases",
            "test_cantilever_from_load_per_length",
            "test_beam_bending_stress_and_safety",
            "test_beam_without_section_modulus_is_unchanged",
        ],
    ),
    "beam.fixed-fixed-center-load.v1": _beam(
        "p. 15, Fig. 24",
        None,
        "Closed-form elastic formulas for a beam fixed at both ends; stiffness is P divided by the midspan deflection.",
        [
            "test_beam_stiffness_without_load",
            "test_beam_with_load_unchanged",
            "test_beam_cases",
            "test_beam_bending_stress_and_safety",
            "test_beam_without_section_modulus_is_unchanged",
        ],
    ),
    "beam.fixed-fixed-uniform-load.v1": _beam(
        "p. 15, Fig. 23",
        None,
        "Closed-form elastic formulas for a beam fixed at both ends, written with the total load W = w·L.",
        [
            "test_beam_cases",
            "test_beam_bending_stress_and_safety",
            "test_beam_without_section_modulus_is_unchanged",
        ],
    ),
    "beam.fixed-guided-end-load.v1": {
        **_beam(
            "p. 15, Fig. 24, by symmetry",
            None,
            "Derived from the fixed-fixed centre-load case by symmetry: each half of a span 2L carrying 2P is a member of length L, fixed at one end and guided at midspan, with load P. Hence δ = 2P(2L)³/(192EI) = PL³/(12EI) and M = 2P·2L/8 = PL/2.",
            [
                "test_beam_stiffness_without_load",
                "test_beam_with_load_unchanged",
                "test_beam_cases",
                "test_beam_bending_stress_and_safety",
                "test_beam_without_section_modulus_is_unchanged",
            ],
        ),
        "applicability": [
            *BEAM_APPLIES,
            "End rotation fully prevented at the guided end (rigid crossbeam)",
        ],
    },
    "section.rectangle.v1": {**SECTION, "goldenTests": ["test_rectangle_strong_and_weak_axes"]},
    "section.rectangular-tube.v1": {
        **SECTION,
        "method": "Second moment of the outer rectangle minus the inner one; section moduli as I divided by half the outer depth.",
        "goldenTests": ["test_square_tube_130x130x4", "test_gantry_frame_chain"],
    },
    "section.solid-round.v1": {**SECTION, "goldenTests": ["test_round_sections"]},
    "section.hollow-round.v1": {
        **SECTION,
        "goldenTests": [
            "test_round_sections",
            "test_hollow_round_with_zero_bore_is_the_solid_section",
        ],
    },
    "column.euler-critical-load.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Euler elastic buckling with the effective length K·L.",
        "sourceLocators": [
            _at("SRC-AISC-360-16-01", AISC, "p. 16.1-37 (PDF p. 92), Eq. E3-4"),
            _at(
                "SRC-AISC-360-16-01",
                AISC,
                "p. 16.1-570 (PDF p. 626), Table C-A-7.1 effective length factors",
            ),
        ],
        "applicability": ["Slender, straight, centrally loaded column that buckles elastically"],
        "limitations": [
            "No safety or resistance factor is applied",
            "Overestimates the strength of short and intermediate columns",
        ],
        "goldenTests": ["test_euler_pinned_column", "test_euler_column_load_check"],
    },
    "column.critical-load.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Euler for slenderness at or above √(2π²E/Sy), Johnson's parabola below it; the two curves meet tangentially at Sy/2.",
        "sourceLocators": [
            _at("SRC-UW-ME354-01", UW354, "p. 10.6, Eqs. 10.13 and 10.14 (Johnson parabola)"),
            _at("SRC-AISC-360-16-01", AISC, "p. 16.1-37 (PDF p. 92), Eq. E3-4; Table C-A-7.1"),
        ],
        "applicability": ["Straight, centrally loaded column of a ductile material"],
        "limitations": [
            "No safety or resistance factor is applied",
            "Local buckling of thin walls is not checked",
        ],
        "goldenTests": [
            "test_euler_johnson_switches_at_transition_slenderness",
            "test_johnson_column_load_check",
        ],
    },
    "shaft.torsional-stress.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Elastic torsion of a circular section, τ = T·c/J.",
        "sourceLocators": [_at("SRC-UW-TORSION-01", UW1, "pp. 14 and 16")],
        "applicability": list(SHAFT_APPLIES),
        "limitations": ["Stress raisers are not included"],
        "goldenTests": ["test_shaft_torsion_and_twist"],
    },
    "shaft.angle-of-twist.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Elastic twist of a uniform circular shaft, φ = T·L/(J·G).",
        "sourceLocators": [_at("SRC-UW-TORSION-01", UW2, "p. 3")],
        "applicability": ["Uniform round shaft with constant torque along its length"],
        "limitations": ["Stepped shafts need a sum over the steps"],
        "goldenTests": [
            "test_shaft_torsional_stiffness_without_torque",
            "test_shaft_twist_with_torque",
            "test_shaft_torsion_and_twist",
        ],
    },
    "shaft.combined-stress.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Bending, axial and torsional stresses of a solid round shaft combined by von Mises and by maximum shear.",
        "sourceLocators": [
            _at("SRC-SHIGLEY8-CH7-01", SH8, "p. 356, Eqs. 7-5 and 7-6; p. 358, Eqs. 7-15 and 7-16")
        ],
        "applicability": list(SHAFT_APPLIES),
        "limitations": ["Static loads only", "Stress concentration is not applied"],
        "goldenTests": [
            "test_shaft_combined_stress_von_mises",
            "test_static_diameter_gives_back_the_safety_factor",
        ],
    },
    "shaft.static-minimum-diameter.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Eqs. 7-15 and 7-16 of the source solved for d with Kf = 1 and no alternating component; the maximum-shear variant replaces 3/4 T² by T².",
        "sourceLocators": [_at("SRC-SHIGLEY8-CH7-01", SH8, "p. 358, Eqs. 7-15 and 7-16")],
        "applicability": ["Solid round shaft under static bending and torque"],
        "limitations": ["Not for rotating shafts with fluctuating bending stress"],
        "goldenTests": [
            "test_static_diameter_gives_back_the_safety_factor",
            "test_static_shaft_candidate_safety_factor",
        ],
    },
    "shaft.fatigue-minimum-diameter.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Distortion-energy Goodman shaft equation solved for the diameter; reproduces the source's worked example.",
        "sourceLocators": [
            _at("SRC-SHIGLEY8-CH7-01", SH8, "p. 356, Eqs. 7-7 and 7-8; pp. 358-359, Example 7-1"),
        ],
        "applicability": ["Solid round shaft, bending and torsion, infinite life"],
        "limitations": [
            "Kf and Kfs must be rechecked once the diameter and notch geometry are known",
            "Axial load and first-cycle yielding are not included",
        ],
        "goldenTests": [
            "test_fatigue_diameter_de_goodman",
            "test_shigley_example_7_1",
            "test_fatigue_shaft_candidate_safety_factor",
        ],
    },
    "fatigue.endurance-limit.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Marin-corrected endurance limit; reliability factor from 1 − 0.08·z with an 8 % standard deviation of the endurance limit. Reproduces the source's worked example.",
        "sourceLocators": [
            _at("SRC-HU-SHIGLEY10-CH6-01", HU, "p. 4 (Se'), p. 5 (kb), p. 6 (kc)"),
            _at("SRC-NPTEL-MD2-01", NPTEL, "p. 4, surface factor table"),
            _at("SRC-SHIGLEY8-CH7-01", SH8, "pp. 358-359, Example 7-1"),
        ],
        "applicability": ["Steel parts, high-cycle fatigue, stress-life method"],
        "limitations": [
            "Coefficients differ between textbooks (for example kc for axial loading is 0.85 here, 0.70 to 0.92 elsewhere)",
            "Not for cast irons, non-ferrous alloys or welded joints",
        ],
        "goldenTests": [
            "test_marin_factors_match_published_examples",
            "test_endurance_limit_cap_reliability_and_axial",
            "test_shigley_example_7_1",
        ],
    },
    "fatigue.stress-concentration.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Kf = 1 + q(Kt − 1).",
        "sourceLocators": [_at("SRC-HU-SHIGLEY10-CH6-01", HU, "p. 7")],
        "applicability": ["Notched part with a known Kt and notch sensitivity"],
        "limitations": ["Kt and q must be read from charts for the actual geometry and material"],
        "goldenTests": ["test_kf_and_mean_stress_criteria"],
    },
    "fatigue.mean-stress-safety.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Goodman, Soderberg, Gerber and ASME-elliptic safety factors with a Langer first-cycle yield check; reproduces the source's worked example.",
        "sourceLocators": [
            _at("SRC-HU-SHIGLEY10-CH6-01", HU, "pp. 15-16"),
            _at("SRC-SHIGLEY8-CH7-01", SH8, "p. 357, Eqs. 7-9 to 7-14; pp. 358-359, Example 7-1"),
        ],
        "applicability": ["Infinite-life design with a constant mean and alternating stress"],
        "limitations": ["Load lines other than a proportional one are not modelled"],
        "goldenTests": [
            "test_kf_and_mean_stress_criteria",
            "test_shigley_example_7_1",
            "test_goodman_without_yield_strength",
        ],
    },
    "fatigue.sn-cycles-to-failure.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Straight log-log S-N line through f·Sut at 10³ cycles and Se at 10⁶ cycles; reproduces the source's worked example.",
        "sourceLocators": [
            _at("SRC-HU-SHIGLEY10-CH6-01", HU, "pp. 8-10, Eqs. for a and b and the 1045 CD example")
        ],
        "applicability": ["Steel, fully reversed stress, 10³ to 10⁶ cycles"],
        "limitations": [
            "The fraction f must be read from the source's chart for the material's strength"
        ],
        "goldenTests": [
            "test_sn_line_round_trip_and_infinite_life",
            "test_sn_example_1045_cd",
            "test_sn_cycles_refuses_aluminium",
        ],
    },
    "fatigue.sn-strength-at-life.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Straight log-log S-N line through f·Sut at 10³ cycles and Se at 10⁶ cycles; reproduces the source's worked example.",
        "sourceLocators": [
            _at("SRC-HU-SHIGLEY10-CH6-01", HU, "pp. 8-10, Eqs. for a and b and the 1045 CD example")
        ],
        "applicability": ["Steel, fully reversed stress, 10³ to 10⁶ cycles"],
        "limitations": [
            "The fraction f must be read from the source's chart for the material's strength"
        ],
        "goldenTests": [
            "test_sn_line_round_trip_and_infinite_life",
            "test_sn_example_1045_cd",
            "test_sn_line_is_steel_only",
        ],
    },
    "brace.diagonal-lateral-stiffness.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Horizontal term of the plane truss element stiffness matrix, (AE/L)·cos²θ, for a diagonal whose base is pinned and whose top is held vertically by the post; added in parallel to the frame's own sway stiffness.",
        "sourceLocators": [_at("SRC-UNM-ME360-TRUSS-01", UNM, "PDF p. 5, Eq. 3.21")],
        "applicability": [
            "Rectangular bay with a pin-ended diagonal in the plane of sway",
            "Posts much stiffer axially than the brace",
        ],
        "limitations": [
            "Connection slip and gusset flexibility are not included",
            "Compression diagonals must be checked for buckling before they are counted",
        ],
        "goldenTests": ["test_diagonal_brace_stiffness", "test_braced_gantry_chain"],
    },
    "vibration.step-force-response.v1": {
        "status": "golden_tested",
        "level": "indicative",
        "method": "Step response of a single-degree-of-freedom system: x = (F/k)(1 − cos ωt) undamped, peak overshoot e^(−ζπ/√(1−ζ²)) damped.",
        "sourceLocators": [
            _at("SRC-NASA-TM67-4-01", NASA, "Appendix A, printed p. 34 (PDF p. 38)"),
            _at("SRC-MSU-ME451-01", MSU, "slides 9 and 12 (PDF p. 3)"),
        ],
        "applicability": [
            "Frame well represented by one mass and one spring in the direction of motion"
        ],
        "limitations": ["Higher modes and controller dynamics are not modelled"],
        "goldenTests": ["test_step_force_doubles_static_deflection_without_damping"],
    },
    "vibration.residual-after-pulse.v1": {
        "status": "golden_tested",
        "level": "indicative",
        "method": "Undamped response after a rectangular force pulse: x = 2(F/k)·sin(ωT/2)·sin ω(t − T/2).",
        "sourceLocators": [_at("SRC-NASA-TM67-4-01", NASA, "printed pp. 34-35 (PDF pp. 38-39)")],
        "applicability": ["Constant-acceleration phase acting as a rectangular force pulse"],
        "limitations": [
            "Damping during the pulse is ignored",
            "The natural frequency is uncertain, so zero-residual durations are approximate",
        ],
        "goldenTests": [
            "test_pulse_timing_without_force",
            "test_pulse_amplitude_with_force",
            "test_residual_vibration_vanishes_at_whole_periods",
            "test_gantry_frame_chain",
        ],
    },
    "vibration.settling-time.v1": {
        "status": "golden_tested",
        "level": "indicative",
        "method": "Time for the exponential envelope A0·e^(−ζωn t) to fall to the tolerance; consistent with the source's 2 % and 5 % settling times.",
        "sourceLocators": [
            _at("SRC-WPI-ME3901-01", WPI, "p. 13, decay envelope and damped period"),
            _at("SRC-MSU-ME451-01", MSU, "slide 12 (PDF p. 3), settling time"),
            _at("SRC-DOE-STD-1020-01", DOE, "p. 2-16 (PDF p. 36), Table 2-2 damping values"),
        ],
        "applicability": ["Lightly damped vibration with a known or assumed damping ratio"],
        "limitations": [
            "Damping ratios in the cited table are seismic design values for metal structures, not machine-frame measurements",
        ],
        "goldenTests": ["test_settling_time"],
    },
}


DESIGN_RECORDS.update(
    {
        "beam.bending-stress.v1": {
            "status": "source_verified",
            "level": "sizing",
            "method": "Flexure formula σ = M·y/I at the outer fibre, written with the elastic section modulus Z = I/c.",
            "sourceLocators": [
                _at("SRC-MIT-311-BSTRESS-01", ROYLANCE_BEAM, "p. 4, Eq. (7), σx = −My/I"),
            ],
            "applicability": [
                "Straight, linear elastic beam in bending about a principal axis",
                "Outer-fibre normal stress",
            ],
            "limitations": [
                "Shear, axial load and stress concentrations are not included",
                "Thin flanges may buckle before yielding",
            ],
            "goldenTests": ["test_bending_stress"],
        },
        "pressure.thin-wall-stress.v1": {
            "status": "source_verified",
            "level": "sizing",
            "method": "Free-body force balances on a thin wall: sphere p·r/2b, closed-cylinder axial p·r/2b and hoop p·r/b, valid when r is much larger than the wall thickness b.",
            "sourceLocators": [
                _at(
                    "SRC-MIT-311-PV-01",
                    ROYLANCE_PV,
                    "pp. 2-3, Eqs. (1)-(3), and p. 3 on the thin-wall condition r ≫ b",
                ),
            ],
            "applicability": [
                "Thin-walled closed cylinders and spheres under internal pressure",
                "r/t of about 10 or more",
            ],
            "limitations": [
                "Thick walls need the Lamé solution",
                "Not a code calculation: no joint efficiency, corrosion allowance or ASME/EN rules",
            ],
            "goldenTests": ["test_thin_wall_stress", "test_thin_wall_stress_from_inner_diameter"],
        },
        "vacuum.suction-cup-holding-force.v1": {
            "status": "source_verified",
            "level": "sizing",
            "method": "Holding force as the pressure difference times the effective suction area, F = Δp × A, for n cups; the safety factor values are those the second source gives for sizing.",
            "sourceLocators": [
                _at("SRC-SCHMALZ-SUCTION-CUPS-01", SCHMALZ_CUPS, "holding force F = Δp × A"),
                _at(
                    "SRC-VACUUM-01",
                    SCHMALZ_FORCE,
                    "safety factor S ≥ 1.5, ≥ 2.0 for critical workpieces",
                ),
            ],
            "applicability": [
                "Pull normal to a smooth, sealed surface",
                "Effective cup diameter known",
            ],
            "limitations": [
                "Shear, peeling, leakage and porous workpieces lower the force",
                "Nominal and effective cup diameters differ",
            ],
            "goldenTests": ["test_suction_cup_holding_force", "test_suction_cup_liftable_mass"],
        },
    }
)
DESIGN_RECORDS.update(_GEAR)
DESIGN_RECORDS.update(_BELT_CHAIN)
DESIGN_RECORDS.update(_FASTENING)
DESIGN_RECORDS.update(_SPRING_FIT)
DESIGN_RECORDS.update(_FRICTION_DRIVE)
DESIGN_RECORDS.update(_DRIVES)
DESIGN_RECORDS.update(_TABLES)
DESIGN_RECORDS.update(_MOTION)
DESIGN_RECORDS.update(_ENERGY)
DESIGN_RECORDS.update(_PNEUMATIC_SIZING)
DESIGN_RECORDS.update(_TIGHTENING_FATIGUE)
DESIGN_RECORDS.update(_STRESS_ANALYSIS)
DESIGN_RECORDS.update(_HEAT_CONDUCTION)
DESIGN_RECORDS.update(_PUMP_SYSTEM)
DESIGN_RECORDS.update(_VIBRATION_ISOLATION)
DESIGN_RECORDS.update(_AIR_RECEIVER)
DESIGN_RECORDS.update(_MACHINING)
DESIGN_RECORDS.update(_TOLERANCE_STACK)
DESIGN_RECORDS.update(_DISC_SPRING)
DESIGN_RECORDS.update(_PLANETARY)
DESIGN_RECORDS.update(_BALANCING)


def sources(formula_id: str) -> list[str]:
    """The source ids a formula's record cites, in order and without repeats."""
    return list(dict.fromkeys(s["sourceId"] for s in DESIGN_RECORDS[formula_id]["sourceLocators"]))
