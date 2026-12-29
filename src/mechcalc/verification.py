"""Equation-level verification records per formula id: status, sources, reference cases."""

from __future__ import annotations

import copy
from typing import Any

from . import numeric as num
from .verification_design import DESIGN_RECORDS

VERIFIED = "source_verified"
GOLDEN = "golden_tested"
REVIEW = "review_required"
ESTIMATE = "estimate_only"

_RECORDS: dict[str, dict[str, Any]] = {
    "servo.brake-holding-torque.v1": {
        "status": REVIEW,
        "level": "indicative",
        "method": "Holding-load estimate using forward drive efficiency; not a measured backdrive torque or brake qualification.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-03",
                "locator": "https://tech.thk.com/en/products/pdf/en_b15_006.pdf, printed B15-7 equations 1 and 3 distinguish driving and backdriving torque",
            },
            {
                "sourceId": "SRC-DRIVE-01",
                "locator": "https://www.yaskawa.com/delegate/getAttachment?cmd=documents&documentId=YEA-SIA-S800-32.2&documentName=YEA-SIA-S800-32.2.pdf, section 5.4.4 holding brake",
            },
        ],
        "applicability": [
            "Stationary gravity holding estimate at the explicitly specified shaft",
            "Guide resistance is a separately substantiated static resistance",
        ],
        "limitations": [
            "Forward efficiency is not reverse efficiency; the estimate does not certify backdrive torque",
            "Brake rating, wear, emergency braking, external loads and reliability require manufacturer-specific review",
        ],
        "goldenTests": [
            "test_defaults_for_gear_ratio_gravity_settling_and_vertical_move",
            "test_brake_candidate_torque_ratio",
        ],
    },
    "vacuum.required-holding-force.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Horizontal suction surface: gravity and normal acceleration act normal to the surface, and horizontal acceleration is resisted by friction.",
        "sourceLocators": [
            {
                "sourceId": "SRC-VACUUM-01",
                "locator": "https://www.schmalz.com/en-at/support/know-how/vacuum-knowledge/the-vacuum-system-and-its-components/system-design-calculation-example/theoretical-holding-force-of-a-suction-cup, load cases I and II",
            },
        ],
        "applicability": [
            "Horizontal suction surface confirmed explicitly",
            "Normal and tangential acceleration magnitudes are resolved relative to the pad",
        ],
        "limitations": [
            "Vertical or inclined surfaces need a different gravity decomposition",
            "Safety factor, friction, pad contact and load distribution must be established for the application",
        ],
        "goldenTests": [
            "vacuum.required-holding-force.acceleration",
        ],
    },
    "mechanics.rest-to-speed-inertia-torque.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Constant rest-to-speed angular acceleration and load/motor rotational inertia torque on the same axis.",
        "sourceLocators": [
            {
                "sourceId": "SRC-THK-ACCELERATION-TORQUE-01",
                "locator": "https://tech.thk.com/en/products/pdf_download.php?file=E_15_BallScrew.pdf, printed A15-63 Eq.49",
            },
            {
                "sourceId": "SRC-UTK-ROTATIONAL-POWER-01",
                "locator": "https://labs.phys.utk.edu/mbreinig/phys135core/formulas2.html, torque and angular acceleration",
            },
        ],
        "applicability": [
            "Rest to target speed at constant angular acceleration",
            "Motor and load inertias already on the same motor axis",
        ],
        "limitations": [
            "Inertial torque only; friction, external load and losses excluded",
            "Does not determine direction or drive rating",
        ],
        "goldenTests": [
            "thk-rest-to-speed-inertial-torque",
        ],
    },
    "mechanics.acceleration-end-load-power.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Resisting-load power and load-inertia power at the end of constant acceleration.",
        "sourceLocators": [
            {
                "sourceId": "SRC-THK-ACCELERATION-TORQUE-01",
                "locator": "https://tech.thk.com/en/products/pdf_download.php?file=E_15_BallScrew.pdf, printed A15-63 Eq.49",
            },
            {
                "sourceId": "SRC-UTK-ROTATIONAL-POWER-01",
                "locator": "https://labs.phys.utk.edu/mbreinig/phys135core/formulas2.html, rotational mechanical power",
            },
        ],
        "applicability": [
            "Rest-to-speed constant angular acceleration",
            "Load inertia, load torque and speed refer to the same axis",
        ],
        "limitations": [
            "Acceleration-end inertial power is not average power",
            "Motor inertia, losses and total motor rating excluded",
        ],
        "goldenTests": [
            "utk-acceleration-end-load-power",
        ],
    },
    "fluid.us-liquid-cv-unchoked-flow.v1": {
        "status": ESTIMATE,
        "level": "sizing",
        "method": "Fisher U.S. liquid Cv relation for unchoked incompressible liquid, converted to SI actual flow.",
        "sourceLocators": [
            {
                "sourceId": "SRC-FISHER-VALVE-CV-US-01",
                "locator": "https://www.emerson.com/is/content/emerson/en/final-control/flow-controls/documents/d351798x012_11.pdf, PDF p.1 liquid Eq.1",
            },
            {
                "sourceId": "SRC-NIST-CONVERSION-01",
                "locator": "https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8, US gallon and psi",
            },
        ],
        "applicability": [
            "Single-phase unchoked liquid; viscosity effects negligible",
            "U.S. Cv and specific gravity relative to 60°F water",
        ],
        "limitations": [
            "Does not decide choking, cavitation, pressure recovery or viscosity corrections",
            "Cv numeric convention depends on reference units",
        ],
        "goldenTests": [
            "fisher-us-liquid-cv-flow",
        ],
    },
    "fluid.single-orifice-incompressible-flow.v1": {
        "status": ESTIMATE,
        "level": "sizing",
        "method": "Single orifice incompressible actual flow from specified discharge coefficient and effective pressure difference.",
        "sourceLocators": [
            {
                "sourceId": "SRC-USBR-ORIFICE-FLOW-01",
                "locator": "https://www.usbr.gov/tsc/techreferences/mands/wmm/chap14_03.html, Eq.14-2b",
            },
        ],
        "applicability": [
            "Single-phase incompressible flow",
            "Discharge coefficient matches geometry, pressure taps and measurement conditions",
        ],
        "limitations": [
            "No automatic beta, approach velocity, cavitation or viscosity corrections",
            "Not a complete ISO orifice meter model",
        ],
        "goldenTests": [
            "usbr-single-orifice-flow",
            "test_orifice_flow_from_a_liquid_head",
        ],
    },
    "fluid.orifice-us-cv-reference.v1": {
        "status": ESTIMATE,
        "level": "sizing",
        "method": "U.S. Cv number from an orifice coefficient explicitly supplied for the 60°F water, 1 psi reference point.",
        "sourceLocators": [
            {
                "sourceId": "SRC-USBR-ORIFICE-FLOW-01",
                "locator": "https://www.usbr.gov/tsc/techreferences/mands/wmm/chap14_03.html, Eq.14-2b",
            },
            {
                "sourceId": "SRC-FISHER-VALVE-CV-US-01",
                "locator": "https://www.emerson.com/is/content/emerson/en/final-control/flow-controls/documents/d351798x012_11.pdf, U.S. Cv definition",
            },
            {
                "sourceId": "SRC-NIST-CONVERSION-01",
                "locator": "https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8",
            },
        ],
        "applicability": [
            "Identical orifice and taps at 60°F water and 1 psi reference, with corresponding coefficient and density supplied",
        ],
        "limitations": [
            "Not a manufacturer-certified Cv; reference coefficient is not inferred from operating coefficient",
            "No beta or approach velocity correction",
        ],
        "goldenTests": [
            "usbr-reference-us-cv",
        ],
    },
    "pressure.asme-2025-hemispherical-thickness-term.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "ASME BPVC VIII-1 2025 UG-32(e) hemispherical head internal-pressure effective-thickness term.",
        "sourceLocators": [
            {
                "sourceId": "SRC-ASME-2025-UG32-01",
                "locator": "ASME BPVC Section VIII Division 1 (2025), UG-32(e) Eq.3",
            },
        ],
        "applicability": [
            "Concave hemispherical head under internal differential pressure, same design temperature",
            "t/R <= 0.356 or P/(SE) <= 0.665; appropriate joint or ligament efficiency",
        ],
        "limitations": [
            "Only internal-pressure effective-thickness term; corrosion, manufacturing minima, openings and other loads excluded",
            "Not a complete vessel design approval",
        ],
        "goldenTests": [
            "asme-2025-hemispherical-thickness-term",
        ],
    },
    "servo.centrifugal-load-torque-affinity.v1": {
        "status": ESTIMATE,
        "level": "sizing",
        "method": "Centrifugal fluid load torque magnitude at dynamically similar speeds.",
        "sourceLocators": [
            {
                "sourceId": "SRC-DOE-CENTRIFUGAL-AFFINITY-01",
                "locator": "https://www.energy.gov/sites/prod/files/2014/04/f15/amo_motors_guidebook_web.pdf, ch.8 variable-torque centrifugal fans and pumps",
            },
        ],
        "applicability": [
            "Same fluid, geometry, load axis and torque efficiency stage",
            "Steady dynamically similar centrifugal-fan or pump load",
        ],
        "limitations": [
            "Excludes static head, fixed friction, motor losses and changing efficiency",
            "Does not infer reverse-rotation performance or device operating limits",
        ],
        "goldenTests": [
            "doe-centrifugal-torque-affinity",
        ],
    },
    "motion.constant-linear-acceleration-segment.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Signed mean linear speed and acceleration over a constant-acceleration segment.",
        "sourceLocators": [
            {
                "sourceId": "SRC-OPENSTAX-LINEAR-SEGMENT-01",
                "locator": "https://openstax.org/books/university-physics-volume-1/pages/3-4-motion-with-constant-acceleration, Eqs.3.11–3.12",
            },
        ],
        "applicability": [
            "Constant acceleration; same axis and sign convention for endpoint velocities",
            "Positive duration",
        ],
        "limitations": [
            "Signed average velocity is not average speed magnitude or total path length during reversal",
        ],
        "goldenTests": [
            "openstax-constant-linear-segment",
        ],
    },
    "pressure.asme-2025-cylindrical-hoop-term.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "ASME BPVC VIII-1 2025 UG-27(c)(1) circumferential-stress pressure term.",
        "sourceLocators": [
            {
                "sourceId": "SRC-ASME-2025-UG27-01",
                "locator": "ASME BPVC Section VIII Division 1 (2025), UG-27(c)(1)",
            },
        ],
        "applicability": [
            "Specified-temperature internal pressure in cylindrical shell",
            "t/R <= 0.5 or P/(S E) <= 0.385; appropriate longitudinal-joint or ligament efficiency",
        ],
        "limitations": [
            "Only the named stress term; other vessel sections, loads and code requirements are not evaluated",
            "Not a complete vessel design approval",
        ],
        "goldenTests": [
            "asme-2025-ug27-hoop-term",
        ],
    },
    "pressure.asme-2025-cylindrical-longitudinal-term.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "ASME BPVC VIII-1 2025 UG-27(c)(2) longitudinal-stress pressure term.",
        "sourceLocators": [
            {
                "sourceId": "SRC-ASME-2025-UG27-01",
                "locator": "ASME BPVC Section VIII Division 1 (2025), UG-27(c)(2)",
            },
        ],
        "applicability": [
            "Specified-temperature internal pressure in cylindrical shell",
            "t/R <= 0.5 or P/(S E) <= 1.25; appropriate circumferential-joint or ligament efficiency",
        ],
        "limitations": [
            "Only the named stress term; other vessel sections, loads and code requirements are not evaluated",
            "Not a complete vessel design approval",
        ],
        "goldenTests": [
            "asme-2025-ug27-longitudinal-term",
        ],
    },
    "pressure.asme-2025-spherical-or-hemispherical-term.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "ASME BPVC VIII-1 2025 UG-27(d) spherical or UG-32(e) hemispherical pressure term.",
        "sourceLocators": [
            {
                "sourceId": "SRC-ASME-2025-UG27-01",
                "locator": "ASME BPVC Section VIII Division 1 (2025), UG-27(d)",
            },
            {
                "sourceId": "SRC-ASME-2025-UG32-01",
                "locator": "ASME BPVC Section VIII Division 1 (2025), UG-32(e)",
            },
        ],
        "applicability": [
            "Spherical shell or concave hemispherical head at specified temperature",
            "t/R <= 0.356 or P/(S E) <= 0.665; hemispherical radius is inside crown radius",
        ],
        "limitations": [
            "Only the named pressure term; other vessel sections, loads and code requirements are not evaluated",
            "Not a complete vessel design approval",
        ],
        "goldenTests": [
            "asme-2025-spherical-pressure-term",
        ],
    },
    "fluid.fully-developed-laminar-constant-wall-nusselt.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Constant-wall-temperature Nusselt number for fully developed laminar circular tube flow.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-LAMINAR-CONSTANT-WALL-NU-01",
                "locator": "https://ntrs.nasa.gov/api/citations/20200001620/downloads/20200001620.pdf, printed p.6, constant wall temperature",
            },
        ],
        "applicability": [
            "Single phase, fully developed hydrodynamic and thermal flow, constant wall temperature",
            "0 < Re < 2000 and Pr > 0",
        ],
        "limitations": [
            "Caller must confirm development and boundary conditions",
            "Not the constant-heat-flux or entrance-region value",
        ],
        "goldenTests": [
            "nasa-constant-wall-laminar-nusselt",
            "test_nusselt_numbers_without_check_inputs",
        ],
    },
    "fluid.dittus-boelter-heating-nusselt.v1": {
        "status": ESTIMATE,
        "level": "sizing",
        "method": "Restricted Dittus–Boelter correlation for heating turbulent circular-pipe flow.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-DITTUS-BOELTER-01",
                "locator": "https://ntrs.nasa.gov/api/citations/20200001620/downloads/20200001620.pdf, printed p.6, heating exponent 0.4",
            },
            {
                "sourceId": "SRC-ARGONNE-DITTUS-BOELTER-01",
                "locator": "https://ntrs.nasa.gov/api/citations/19830022277/downloads/19830022277.pdf, printed p.97 Table 6.1, applicability range",
            },
        ],
        "applicability": [
            "Fully developed single-phase heating in a smooth circular tube",
            "10000 < Re < 120000, 0.7 < Pr < 100, L/D > 60, bulk properties",
        ],
        "limitations": [
            "Empirical estimate; caller confirms flow and thermal development",
            "Not valid for cooling, phase change or large fluid-property changes",
        ],
        "goldenTests": [
            "dittus-boelter-heating-example",
            "test_nusselt_numbers_without_check_inputs",
        ],
    },
    "mechanics.rectangular-solid-mass.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Uniform rectangular-solid mass from density times three-dimensional volume.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-VOLUME-01",
                "locator": "https://www.grc.nasa.gov/www/k-12/BGP/volume.html, rectangular solid volume",
            },
            {
                "sourceId": "SRC-NIST-MASS-DENSITY-01",
                "locator": "https://www.nist.gov/glossary-term/21726, mass density",
            },
        ],
        "applicability": [
            "Uniform solid rectangular prism with positive dimensions and density",
        ],
        "limitations": [
            "Holes, attachments and heterogeneous materials excluded",
        ],
        "goldenTests": [
            "nasa-nist-rectangular-solid-mass",
        ],
    },
    "mechanics.solid-conical-frustum-mass.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Uniform solid circular frustum mass from density times its geometric volume.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-VOLUME-01",
                "locator": "https://www.grc.nasa.gov/www/k-12/BGP/volume.html, conical frustum volume",
            },
            {
                "sourceId": "SRC-NIST-MASS-DENSITY-01",
                "locator": "https://www.nist.gov/glossary-term/21726, mass density",
            },
        ],
        "applicability": [
            "Uniform solid right circular frustum",
            "Positive height and density, nonnegative end radii with at least one positive",
        ],
        "limitations": [
            "Hollow shapes, openings and attachments excluded",
        ],
        "goldenTests": [
            "nasa-nist-solid-frustum-mass",
        ],
    },
    "joint.friction-slip-minimum-fasteners.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Minimum count solving NASA single-interface slip margin for equally preloaded fasteners.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-FASTENERS-5020A-01",
                "locator": "https://www.nasa.gov/wp-content/uploads/2018/01/nasa-std-5020a_w-chg_1_nasa_fastener_standards.pdf, Appendix A.10 Eq.85",
            },
        ],
        "applicability": [
            "Single friction interface, equal fasteners and central shear, no external tension",
            "User-selected friction and minimum residual preload; slip safety factor >= 1",
        ],
        "limitations": [
            "Does not assess fatigue, separation, bearing or fastener fracture",
            "Ceiling takes a ratio within a relative 1e-9 of an integer as that integer, so floating-point error in decimal inputs does not add a fastener",
        ],
        "goldenTests": [
            "nasa-single-interface-slip-count",
        ],
    },
    "joint.single-shear-minimum-fasteners.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Minimum equally loaded fastener count from single-shear ultimate strength and safety/fitting factor.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-FASTENERS-5020A-01",
                "locator": "https://www.nasa.gov/wp-content/uploads/2018/01/nasa-std-5020a_w-chg_1_nasa_fastener_standards.pdf, §4.4.1 Eqs.12–14",
            },
        ],
        "applicability": [
            "Equal load sharing and one shear plane per fastener",
            "Unfactored load, relevant actual shear area, and user-selected combined factor >= 1",
        ],
        "limitations": [
            "Does not assess eccentricity, bearing, fatigue, bending or combined tension",
            "Ceiling takes a ratio within a relative 1e-9 of an integer as that integer, so floating-point error in decimal inputs does not add a fastener",
        ],
        "goldenTests": [
            "nasa-single-shear-fastener-count",
        ],
    },
    "pressure.conical-knuckle-limiting-pressure.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Minimum of independently established cone and knuckle differential pressure limits.",
        "sourceLocators": [
            {
                "sourceId": "SRC-KTU-TORICONICAL-MAWP-01",
                "locator": "https://epubl.ktu.edu/object/elaba:16249312/16249312.pdf, PDF p.53 toriconical head allowable-pressure example",
            },
        ],
        "applicability": [
            "Input limits use the same differential pressure reference point and temperature",
            "Both limits must apply simultaneously",
        ],
        "limitations": [
            "Arithmetic selection of two supplied limits only",
            "Other vessel sections and complete code approval excluded",
        ],
        "goldenTests": [
            "ktu-two-part-pressure-minimum",
        ],
    },
    "joint.bolt-axial-tensile-allowable-load.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Selected reference strength divided by safety factor and multiplied by tensile stress area.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MISUMI-BOLT-TENSILE-01",
                "locator": "https://uk.misumi-ec.com/pdf/fa/2014/P1_2297-2298_F80_EN.pdf, Strength of Bolt, tensile load",
            },
        ],
        "applicability": [
            "User-selected relevant strength and effective tensile area; safety factor >= 1",
            "Simple axial tensile loading",
        ],
        "limitations": [
            "Does not select or approve a safety factor",
            "Fatigue, preload, bending, shear and joint failures excluded",
        ],
        "goldenTests": [
            "misumi-bolt-tensile-load",
        ],
    },
    "motion.peak-speed-from-angular-timing.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Peak speed from angular displacement and rest-to-rest trapezoidal timing.",
        "sourceLocators": [
            {
                "sourceId": "SRC-THK-ANGULAR-TIMING-01",
                "locator": "https://tech.thk.com/en/products/pdf/en_a15_008.pdf, PDF p.3, acceleration/constant/deceleration motion areas",
            },
        ],
        "applicability": [
            "Start and end at rest with constant acceleration and deceleration",
            "Settling takes place after rotation; nonnegative angle magnitude",
        ],
        "limitations": [
            "No direction or jerk-limited profile",
            "Does not check motor torque or speed limits",
        ],
        "goldenTests": [
            "thk-peak-angular-speed-from-timing",
            "test_defaults_for_gear_ratio_gravity_settling_and_vertical_move",
        ],
    },
    "mechanics.horizontal-linear-motor-guide-friction.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Guide friction from moving mass, gravity and magnetic normal attraction.",
        "sourceLocators": [
            {
                "sourceId": "SRC-SEW-SL2-GUIDE-FRICTION-01",
                "locator": "https://download.sew-eurodrive.com/download/pdf/11658215.pdf, printed p.36 §3.4.2",
            },
        ],
        "applicability": [
            "Horizontal guide, moving primary and stationary secondary",
            "Magnetic attraction adds to normal force",
        ],
        "limitations": [
            "Returns friction magnitude, direction handled separately",
            "Other resistances, acceleration and double counting excluded",
        ],
        "goldenTests": [
            "sew-horizontal-guide-friction",
            "test_defaults_for_gear_ratio_gravity_settling_and_vertical_move",
        ],
    },
    "motion.constant-angular-acceleration-segment.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Signed mean angular velocity and acceleration in a constant-angular-acceleration segment.",
        "sourceLocators": [
            {
                "sourceId": "SRC-OPENSTAX-ANGULAR-SEGMENT-01",
                "locator": "https://openstax.org/books/university-physics-volume-1/pages/10-2-rotation-with-constant-angular-acceleration, Eqs.10.9 and 10.11",
            },
        ],
        "applicability": [
            "Constant angular acceleration and fixed axis",
            "Start and end angular velocities share the same axis and sign convention",
        ],
        "limitations": [
            "Average is signed, not mean magnitude",
            "Does not infer gear ratios or validate axis mapping",
        ],
        "goldenTests": [
            "openstax-constant-angular-segment",
        ],
    },
    "fluid.constant-wall-temperature-pipe-length.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Constant-wall-temperature single-phase pipe heat-transfer equation solved for length.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MIT-HEAT-EXCHANGER-01",
                "locator": "https://web.mit.edu/16.unified/www/FALL/thermodynamics/notes/node131.html, §18.5.1 Eqs.18.24–18.27",
            },
        ],
        "applicability": [
            "Single-phase steady flow, constant wall temperature, diameter, mass flow, heat capacity and heat-transfer coefficient",
            "Inlet and outlet remain on the same side of the wall temperature, approaching but not reaching it",
        ],
        "limitations": [
            "Does not select or validate the heat-transfer coefficient",
            "Property variation, heat losses and phase change excluded",
        ],
        "goldenTests": [
            "mit-constant-wall-pipe-length",
        ],
    },
    "fluid.sensible-cooling-airflow.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Sensible energy balance and user-selected airflow factor, output at actual state.",
        "sourceLocators": [
            {
                "sourceId": "SRC-DOE-SENSIBLE-COOLING-01",
                "locator": "https://www.energy.gov/documents/doe-hdbk-1169-2003chapter-7pdf, ch.7 glovebox cooling airflow",
            },
        ],
        "applicability": [
            "Steady single-phase sensible heat balance with positive temperature rise",
            "Density and heat capacity at the actual operating state; factor >=1",
        ],
        "limitations": [
            "Latent heat, leakage and other heat sources require separate treatment",
            "Not a ventilation safety or containment approval",
        ],
        "goldenTests": [
            "doe-sensible-cooling-airflow",
            "test_coolant_flow_of_water_from_the_table",
            "test_coolant_flow_margin_defaults_to_one",
        ],
    },
    "mechanics.cycle-rms-force.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Time-weighted RMS force for three constant-force segments and zero-force dwell.",
        "sourceLocators": [
            {
                "sourceId": "SRC-THK-RMS-THRUST-01",
                "locator": "https://www.thk.com/jp/ja/products/actuator/linearmotor/technical_materials/0001/, 二乗平均推力比",
            },
        ],
        "applicability": [
            "Each segment force is constant",
            "Nonnegative times with positive total active time and cycle at least their sum",
            "Dwell force is zero",
        ],
        "limitations": [
            "Nonzero dwell force requires a separate term",
            "Force in newtons is not torque and does not establish motor rating",
        ],
        "goldenTests": [
            "thk-cycle-rms-force",
        ],
    },
    "mechanics.solid-sphere-inertia.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Uniform solid sphere mass moment of inertia through its center.",
        "sourceLocators": [
            {
                "sourceId": "SRC-OPENSTAX-SOLID-SPHERE-01",
                "locator": "https://openstax.org/books/university-physics-volume-1/pages/10-5-calculating-moments-of-inertia, uniform solid sphere I=2MR²/5",
            },
        ],
        "applicability": [
            "Uniform solid sphere, axis through its center",
            "Mass >=0 and radius >0",
        ],
        "limitations": [
            "Hollow spheres, offsets and attached parts excluded",
        ],
        "goldenTests": [
            "openstax-solid-sphere-inertia",
        ],
    },
    "mechanics.solid-conical-frustum-axial-inertia.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Uniform solid conical frustum moment of inertia about the longitudinal symmetry axis.",
        "sourceLocators": [
            {
                "sourceId": "SRC-ROCKWELL-CONICAL-FRUSTUM-01",
                "locator": "https://literature.rockwellautomation.com/idc/groups/literature/documents/at/drive-at001_-en-p.pdf#page=188, printed p.187, conical frustum inertia",
            },
        ],
        "applicability": [
            "Uniform solid right circular frustum about longitudinal symmetry axis",
            "Nonnegative end radii, at least one positive; mass >=0",
        ],
        "limitations": [
            "Hollow shapes, eccentric axes and attached parts excluded",
            "Equal radii use the solid cylinder limit",
        ],
        "goldenTests": [
            "rockwell-solid-frustum-axial-inertia",
        ],
    },
    "fluid.hydraulic-diameter-reynolds-kinematic.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Reynolds number from mean speed, hydraulic diameter and kinematic viscosity.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-REYNOLDS-01",
                "locator": "https://www.grc.nasa.gov/www/k-12/airplane/reynolds.html, Re=VL/ν, ν=μ/ρ",
            },
            {
                "sourceId": "SRC-NASA-HYDRAULIC-DIAMETER-01",
                "locator": "https://ntrs.nasa.gov/api/citations/19770006424/downloads/19770006424.pdf, printed p.49, hydraulic diameter 4A/wetted perimeter",
            },
        ],
        "applicability": [
            "Mean speed and hydraulic diameter correspond to the same flow",
            "Positive kinematic viscosity at the fluid state",
        ],
        "limitations": [
            "A hydraulic-diameter Reynolds number does not prove applicability of a specific noncircular-duct correlation",
        ],
        "goldenTests": [
            "nasa-reynolds-kinematic-hydraulic",
            "test_reynolds_number_comes_with_the_flow_regime",
        ],
    },
    "fluid.pure-substance-saturated-vapor-fraction.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Saturated vapor volume fraction from saturation vapor pressure and absolute total pressure.",
        "sourceLocators": [
            {
                "sourceId": "SRC-CDC-SATURATED-VAPOR-01",
                "locator": "https://stacks.cdc.gov/view/cdc/202029/cdc_202029_DS1.pdf, saturated vapor concentration from vapor pressure and atmospheric pressure",
            },
        ],
        "applicability": [
            "Pure substance at vapor-liquid equilibrium",
            "Ideal-gas mixture and same-state absolute pressures",
        ],
        "limitations": [
            "Not measured concentration, exposure, flammability limit, or safety approval",
            "Mixtures and nonequilibrium conditions require different treatment",
        ],
        "goldenTests": [
            "cdc-saturated-vapor-fraction",
        ],
    },
    "fluid.turbulent-circular-pipe-colebrook-darcy-factor.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Colebrook implicit Darcy friction factor, solved by monotonic bisection.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-COLEBROOK-01",
                "locator": "https://standards.nasa.gov/sites/default/files/standards/KSC/A/0/Historical/KSC-STD-Z-0017.pdf, §7.4.1 Eq.4, turbulent circular-pipe Colebrook equation",
            },
            {
                "sourceId": "SRC-COLEBROOK-RANGE-01",
                "locator": "https://pmc.ncbi.nlm.nih.gov/articles/PMC8276860/, Introduction, Reynolds-number and relative-roughness applicability",
            },
        ],
        "applicability": [
            "Steady fully developed single-phase circular-pipe turbulent flow",
            "4000 < Re < 10^8 and 0 <= relative roughness <= 0.05",
        ],
        "limitations": [
            "Darcy factor, not Fanning",
            "Transition, local losses and applicability beyond the stated limits are excluded",
        ],
        "goldenTests": [
            "colebrook-independent-residual",
        ],
    },
    "fluid.laminar-circular-pipe-darcy-factor.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Fully developed laminar circular-pipe Darcy factor f_D=64/Re_D.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-LAMINAR-DARCY-01",
                "locator": "https://ntrs.nasa.gov/api/citations/19660025317/downloads/19660025317.pdf, laminar pipe flow, Darcy-Weisbach factor",
            },
        ],
        "applicability": [
            "Steady fully developed single-phase flow in a circular pipe",
            "0 < Reynolds number based on inner diameter < 2300",
        ],
        "limitations": [
            "Darcy factor, not Fanning",
            "Transition, turbulence and local losses are excluded",
        ],
        "goldenTests": [
            "nasa-laminar-darcy-factor",
        ],
    },
    "fluid.laminar-circular-pipe-thermal-entry-length.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Laminar thermal entry-length estimate L_t/D approximately 0.05 Re Pr.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-THERMAL-ENTRY-01",
                "locator": "https://ntrs.nasa.gov/api/citations/20170005169/downloads/20170005169.pdf, Hydrodynamics and Thermal Considerations, laminar thermal entry length",
            },
        ],
        "applicability": [
            "Single-phase laminar flow in a circular pipe",
            "Re based on inner diameter, 0 < Re <= 2300; Pr > 0",
        ],
        "limitations": [
            "Approximate estimate; inlet, wall and development criteria affect actual length",
            "Not a turbulent-flow correlation",
        ],
        "goldenTests": [
            "nasa-laminar-thermal-entry",
        ],
    },
    "motion.command-pulse-frequency.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Command pulse frequency from travel speed and movement per command pulse.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MITSUBISHI-COMMAND-PULSE-01",
                "locator": "https://www.mitsubishielectric.com/dl/fa/document/manual/school_text/sh030278eng/sh030278enga.pdf, section 1.2.1, ball screw positioning, Vs=V/A",
            },
        ],
        "applicability": [
            "Nonnegative speed magnitude and positive travel per command pulse",
            "Gear ratio and electronic gearing are already incorporated in the travel per command pulse",
        ],
        "limitations": [
            "Does not determine direction, drive input frequency limits, or pulse interface compatibility",
            "Pulse count is dimensionless and length input is per single command pulse",
        ],
        "goldenTests": [
            "mitsubishi-command-pulse-frequency",
        ],
    },
    "pressure.absolute-from-gauge.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "DOE pressure-scale relation between gauge, atmospheric, and absolute pressures.",
        "sourceLocators": [
            {
                "sourceId": "SRC-DOE-PRESSURE-REFERENCE-01",
                "locator": "https://www.energy.gov/sites/default/files/2026-04/DOE-HDBK-1012-92_VOL1.pdf, HT-01 printed pp. 9–10 Figure 2 and Eq. (1-9)",
            },
        ],
        "applicability": [
            "Gauge pressure referenced to the explicitly supplied local ambient absolute pressure",
        ],
        "limitations": [
            "Does not infer ambient pressure from a standard atmosphere",
            "The output is absolute pressure, not differential pressure",
        ],
        "goldenTests": [
            "doe-gauge-absolute-pressure",
        ],
    },
    "fluid.circular-pipe-heat-transfer-coefficient.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Heat transfer coefficient from Nusselt number, thermal conductivity and pipe diameter.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-NUSSELT-TRANSFER-01",
                "locator": "https://ntrs.nasa.gov/api/citations/20100036659/downloads/20100036659.pdf?attachment=true, Partridge 2010 thesis printed p. 46 Eq. (45)–(46), h=Nu k/D",
            },
        ],
        "applicability": [
            "Nusselt number, conductivity and circular-pipe diameter refer to the same flow and conditions",
        ],
        "limitations": [
            "The supplied Nusselt correlation and its applicability are not selected or validated by this calculation",
        ],
        "goldenTests": [
            "nasa-nusselt-heat-transfer-coefficient",
        ],
    },
    "fluid.ideal-isentropic-choked-mass-flow.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "NASA ideal compressible flow mass-flow equation evaluated at sonic throat M=1.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-CHOKED-MASS-FLOW-01",
                "locator": "https://www.grc.nasa.gov/www/k-12/airplane/mflchk.html, Eq. 10 and choked M=1",
            },
        ],
        "applicability": [
            "Calorically perfect ideal gas and isentropic flow",
            "Sonic nozzle throat, positive throat area and stagnation absolute pressure and temperature",
        ],
        "limitations": [
            "No discharge coefficient or empirical valve flow coefficient",
            "Does not determine whether an arbitrary component is choked",
        ],
        "goldenTests": [
            "nasa-ideal-choked-mass-flow",
        ],
    },
    "fluid.sensible-heat-to-fluid.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "MIT steady-flow heat transfer relation with sign reversed to indicate heat gained by the fluid.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MIT-HEAT-EXCHANGER-01",
                "locator": "https://web.mit.edu/16.unified/www/FALL/thermodynamics/notes/node131.html, section 18.5 Eq. (18.26), heat transfer to wall; fluid heat is opposite sign",
            },
        ],
        "applicability": [
            "Single-phase steady flow and constant or appropriate average specific heat",
        ],
        "limitations": [
            "Excludes phase change, shaft work and kinetic and potential energy changes",
        ],
        "goldenTests": [
            "mit-heat-to-fluid-signed",
            "test_heat_to_fluid_from_volumetric_flow_and_fluid_name",
        ],
    },
    "fluid.prandtl-number.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "NASA definition of Prandtl number using dynamic viscosity, specific heat and thermal conductivity.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-PRANDTL-01",
                "locator": "https://ntrs.nasa.gov/api/citations/20200001620/downloads/20200001620.pdf, NASA/TM—2020-220473 printed p. 6 Eq. (4): Pr=mu cp/k",
            },
        ],
        "applicability": [
            "Dynamic viscosity, specific heat, and conductivity refer to the same fluid and state",
        ],
        "limitations": [
            "Requires dynamic, not kinematic, viscosity",
            "Does not choose or validate a heat-transfer correlation",
        ],
        "goldenTests": [
            "nasa-prandtl-same-state-si",
        ],
    },
    "fluid.ideal-gas-density-from-molar-mass.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "NASA ideal gas state equation, expressed using molar mass; the exact molar gas constant is numerically rounded.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-IDEAL-GAS-01",
                "locator": "https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/equation-of-state-ideal-gas-2/, Deriving an Equation: p=rho R_specific T and R_specific=R_universal/M",
            },
            {
                "sourceId": "SRC-NIST-MOLAR-GAS-CONSTANT-01",
                "locator": "https://physics.nist.gov/cgi-bin/cuu/Value?r, 2022 CODATA molar gas constant; numerical value rounded",
            },
        ],
        "applicability": [
            "Ideal-gas approximation",
            "Absolute pressure and absolute temperature",
            "Molar mass for the same mixture and state",
        ],
        "limitations": [
            "Nonideal gas behaviour is not modelled",
        ],
        "goldenTests": [
            "nasa-ideal-gas-density",
        ],
    },
    "fluid.mass-flow-from-actual-volume-flow.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "NASA mass-flow and swept-volume relations, using the same fluid state.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-VOLUME-FLOW-01",
                "locator": "https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/mass-flow-rate/, Mass Flow Rate: swept volume V=A v t and mass flow m_dot=rho A v",
            },
        ],
        "applicability": [
            "Density and actual volumetric flow refer to the same fluid state",
        ],
        "limitations": [
            "Standard volumetric flow requires conversion to actual conditions",
        ],
        "goldenTests": [
            "nasa-mass-volume-flow-forward",
        ],
    },
    "fluid.actual-volume-flow-from-mass-flow.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "NASA mass-flow and swept-volume relations, solved for actual volumetric flow.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-VOLUME-FLOW-01",
                "locator": "https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/mass-flow-rate/, Mass Flow Rate: swept volume V=A v t and mass flow m_dot=rho A v",
            },
        ],
        "applicability": [
            "Density corresponds to the target fluid state",
        ],
        "limitations": [
            "Output is actual volumetric flow, not standard flow",
        ],
        "goldenTests": [
            "nasa-mass-volume-flow-reverse",
        ],
    },
    "fluid.circular-pipe-reynolds-dynamic-viscosity.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "NASA Reynolds definition with pipe inner diameter as the characteristic length.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-REYNOLDS-01",
                "locator": "https://www.grc.nasa.gov/www/k-12/airplane/reynolds.html, Re=rho V L/mu and nu=mu/rho",
            },
        ],
        "applicability": [
            "Circular pipe inner diameter and cross-section average speed",
            "Density and dynamic viscosity at the same fluid state",
        ],
        "limitations": [
            "Input is dynamic viscosity, not kinematic viscosity",
        ],
        "goldenTests": [
            "nasa-reynolds-dynamic-viscosity",
            "test_reynolds_number_comes_with_the_flow_regime",
        ],
    },
    "fluid.water-dynamic-viscosity-0p1mpa.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "NIST reference correlation for water dynamic viscosity at 0.1 MPa, restricted to stable liquid conditions.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NIST-WATER-VISCOSITY-01",
                "locator": "https://www.nist.gov/document/jpcrd38200921ppdf, printed pp. 26–29, sections 3.2–3.3 Eq. (7), Tables 5 and 8",
            },
        ],
        "applicability": [
            "Pure water at 0.1 MPa",
            "Absolute temperature 273.16–372.75 K",
        ],
        "limitations": [
            "Not applicable to other fluids or pressures",
            "NIST reports approximately 1% expanded uncertainty (k=2) in the stable liquid range",
        ],
        "goldenTests": [
            "nist-water-viscosity-table8",
        ],
    },
    "joint.fastener-nominal-effective-torque.v1": {
        "status": ESTIMATE,
        "level": "sizing",
        "method": "Nominal effective torque estimated from nominal mean initial preload and a measured nut factor.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-FASTENER-TORQUE-01",
                "locator": "https://standards.nasa.gov/system/files/tmp/NASA-STD-5020B%20Revalidated%201-5-2026.pdf, Appendix A.2 printed p. 46 Eq. (24)",
            },
        ],
        "applicability": [
            "Explicitly specified nut factor for the actual joint",
            "Nominal mean initial preload",
        ],
        "limitations": [
            "Linear empirical approximation; inverse nominal nut factor is the mean of inverse measured factors",
            "Does not guarantee minimum preload or determine installation torque with running torque",
            "Not a fastening qualification or design approval",
        ],
        "goldenTests": [
            "nasa-effective-torque-from-nominal-preload",
        ],
    },
    "fluid.full-rectangular-duct-hydraulic-radius.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Hydraulic radius A/P and hydraulic diameter 4A/P for a full rectangular section.",
        "sourceLocators": [
            {
                "sourceId": "SRC-FHWA-HYDRAULIC-RADIUS-01",
                "locator": "https://www.fhwa.dot.gov/engineering/hydraulics/pubs/08090/hds4_608.pdf, §4.3.1 Eq. (4.4), R=A/P",
            },
            {
                "sourceId": "SRC-NASA-HYDRAULIC-DIAMETER-01",
                "locator": "https://ntrs.nasa.gov/api/citations/19770006424/downloads/19770006424.pdf, printed p. 49, section IV element data item (6)",
            },
        ],
        "applicability": [
            "Fully filled rectangular cross-section with four wetted walls",
        ],
        "limitations": [
            "Not a partially filled channel",
            "A hydraulic diameter does not by itself establish validity of any flow correlation",
        ],
        "goldenTests": [
            "fhwa-nasa-rectangle-hydraulic-radius",
        ],
    },
    "geometry.right-circular-cone-volume.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "NASA cone volume with diameter expressed as twice the radius.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-VOLUME-01",
                "locator": "https://www.grc.nasa.gov/www/k-12/BGP/volume.html, cone volume (d=2r)",
            },
        ],
        "applicability": [
            "Single right circular cone",
        ],
        "limitations": [
            "Does not include a frustum or attached parts",
        ],
        "goldenTests": [
            "nasa-cone-volume",
        ],
    },
    "geometry.concentric-cylinder-volumes.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "NASA cylinder volume; shell volume is the difference of two cylinders.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-VOLUME-01",
                "locator": "https://www.grc.nasa.gov/www/k-12/BGP/volume.html, circular cylinder volume; shell by subtraction",
            },
        ],
        "applicability": [
            "Concentric cylinders with a common length",
        ],
        "limitations": [
            "End caps, nozzles, and welds are excluded",
        ],
        "goldenTests": [
            "nasa-cylinder-shell-volumes",
        ],
    },
    "geometry.concentric-sphere-volumes.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "NASA sphere volume; shell volume is the difference of two spheres.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-VOLUME-01",
                "locator": "https://www.grc.nasa.gov/www/k-12/BGP/volume.html, sphere volume; shell by subtraction",
            },
        ],
        "applicability": [
            "Concentric spherical surfaces",
        ],
        "limitations": [
            "Openings and nozzles are excluded",
        ],
        "goldenTests": [
            "nasa-sphere-shell-volumes",
        ],
    },
    "geometry.concentric-hemisphere-volumes.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Derived as half of the NASA sphere volume and a difference of concentric surfaces.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-VOLUME-01",
                "locator": "https://www.grc.nasa.gov/www/k-12/BGP/volume.html, sphere volume; hemisphere and shell derived",
            },
        ],
        "applicability": [
            "Concentric hemispheres with a shared equatorial plane",
        ],
        "limitations": [
            "Flanges and nozzles are excluded",
        ],
        "goldenTests": [
            "nasa-hemisphere-shell-volumes",
        ],
    },
    "mechanics.hollow-cylinder-axial-inertia.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Uniform thick cylindrical shell about its longitudinal centroidal axis.",
        "sourceLocators": [
            {
                "sourceId": "SRC-UIUC-MASS-INERTIA-01",
                "locator": "https://courses.physics.illinois.edu/tam212/su2025/rem.html, Basic shapes: Cylindrical thick shell, I_C,z",
            },
        ],
        "applicability": [
            "Uniform mass distribution, coaxial cylinder",
        ],
        "limitations": [
            "The specified mass is the shell mass",
        ],
        "goldenTests": [
            "illinois-hollow-cylinder-inertia",
        ],
    },
    "mechanics.rectangular-plate-centroid-inertia.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Rectangular prism formula about the axis through the centre perpendicular to the plate.",
        "sourceLocators": [
            {
                "sourceId": "SRC-UIUC-MASS-INERTIA-01",
                "locator": "https://courses.physics.illinois.edu/tam212/su2025/rem.html, Basic shapes: Rectangular prism, I_C,z",
            },
        ],
        "applicability": [
            "Uniform rectangular plate about its centroidal normal axis",
        ],
        "limitations": [
            "Does not describe an off-centre axis",
        ],
        "goldenTests": [
            "illinois-rectangular-plate-inertia",
        ],
    },
    "mechanics.slender-rod-centroid-inertia.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Uniform slender rod about the centroidal perpendicular axis.",
        "sourceLocators": [
            {
                "sourceId": "SRC-UIUC-MASS-INERTIA-01",
                "locator": "https://courses.physics.illinois.edu/tam212/su2025/rem.html, Simplified shapes: Rod, I_C,z",
            },
        ],
        "applicability": [
            "Uniform slender rod",
        ],
        "limitations": [
            "Cross-sectional rotational inertia is neglected",
        ],
        "goldenTests": [
            "illinois-slender-rod-inertia",
        ],
    },
    "fluid.cross-section-mean-speed.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "NASA swept-volume relationship divided by time, using actual volumetric flow.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-VOLUME-FLOW-01",
                "locator": "https://www1.grc.nasa.gov/beginners-guide-to-aeronautics/mass-flow-rate/, Mass Flow Rate: swept volume V = A v t; Q = V/t",
            },
        ],
        "applicability": [
            "Actual volumetric flow at the cross-section",
            "Positive cross-section area",
        ],
        "limitations": [
            "Standard flow requires conversion to actual conditions",
            "Returns mean speed, not local peak speed",
        ],
        "goldenTests": [
            "nasa-actual-volume-flow-area",
            "test_pipe_speed_from_inner_diameter_and_back",
            "test_pipe_speed_input_errors",
        ],
    },
    "fluid.darcy-weisbach-pressure-drop.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Darcy-Weisbach straight-duct pressure drop.",
        "sourceLocators": [
            {
                "sourceId": "SRC-DOE-DARCY-01",
                "locator": "https://www1.eere.energy.gov/buildings/publications/pdfs/building_america/osti-ibacos-plug-and-play.pdf, printed p. 6, Eq. (2)",
            },
        ],
        "applicability": [
            "Constant diameter and fluid density",
            "Darcy friction factor",
        ],
        "limitations": [
            "Local fitting losses and elevation changes are excluded",
        ],
        "goldenTests": [
            "doe-darcy-straight-pipe",
        ],
    },
    "structure.axial-force-from-average-stress.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Average normal stress definition, rearranged to solve for axial force.",
        "sourceLocators": [
            {
                "sourceId": "SRC-DOE-AXIAL-STRESS-01",
                "locator": "https://www.energy.gov/sites/default/files/2026-04/DOE-HDBK-1017-93_VOL1.pdf, MS-02 printed p. 2, Eq. 2-1",
            },
        ],
        "applicability": [
            "Average normal stress over the specified transverse area",
        ],
        "limitations": [
            "Not a local peak stress or strength limit",
        ],
        "goldenTests": [
            "doe-average-stress-to-force",
        ],
    },
    "structure.fully-restrained-thermal-stress.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Linear-elastic thermal stress for an axially fully restrained member.",
        "sourceLocators": [
            {
                "sourceId": "SRC-DOE-THERMAL-STRESS-01",
                "locator": "https://www.energy.gov/sites/default/files/2026-04/DOE-HDBK-1017-93_VOL2.pdf, MS-03 printed p. 3, Eq. 3-5",
            },
        ],
        "applicability": [
            "Uniform temperature change and complete axial restraint",
            "Linear elasticity",
        ],
        "limitations": [
            "Returns magnitude, not signed stress",
            "Partial restraint and yielding are not modelled",
        ],
        "goldenTests": [
            "doe-fully-restrained-thermal-stress",
        ],
    },
    "pneumatic.isentropic-critical-pressure-ratio.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "NASA isentropic pressure relation at Mach 1, with specified heat-capacity ratio.",
        "sourceLocators": [
            {
                "sourceId": "SRC-NASA-ISENTROPIC-01",
                "locator": "https://www.grc.nasa.gov/www/k-12/airplane/isentrop.html, Eq. 6 and starred condition M=1",
            },
        ],
        "applicability": [
            "Calorically perfect ideal gas",
            "Isentropic flow; gamma > 1",
            "Throat Mach number 1 and upstream stagnation pressure",
        ],
        "limitations": [
            "Not the empirical ISO 6358 critical pressure ratio for real components",
            "Does not model shock waves, friction or heat transfer",
        ],
        "goldenTests": [
            "nasa-isentropic-mach-one",
        ],
    },
    "motion.trapezoidal-profile.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Official THK motion-condition equations and independent kinematic identities.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-01",
                "locator": "Conditions of the Ball Screw: acceleration, constant-speed, and deceleration distances",
            },
            {
                "sourceId": "SRC-MOTION-02",
                "locator": "Trapezoidal profile uses linear acceleration and deceleration",
            },
        ],
        "applicability": [
            "Point-to-point move from rest to rest",
            "Constant acceleration and constant deceleration segments",
        ],
        "limitations": [
            "Jerk is not limited",
            "Use an S-curve model when vibration or settling controls the design",
        ],
        "goldenTests": [
            "motion-profile-trapezoidal",
            "motion-profile-triangular",
        ],
    },
    "motion.signed-vertical-displacement.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Cartesian projection of the signed travel distance onto the vertical axis.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MOTOR-01",
                "locator": "Inclined-axis force model and signed travel orientation",
            },
        ],
        "applicability": [
            "The incline angle is measured from horizontal",
            "The sign of the angle follows the positive travel direction",
        ],
        "limitations": [
            "The formula does not infer whether the commanded move is upward or downward",
        ],
        "goldenTests": [
            "regen-horizontal",
            "regen-descending",
        ],
    },
    "motion.duty-cycle-plan.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Bookkeeping of the complete duty cycle: direction count, dwell count, cycle time, and cycle travel distance, plus the return-stroke policy consumed by ballscrew.equivalent-mean-load.v2.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-01",
                "locator": "Reciprocating selection examples: cycle time from reciprocations per minute and the dwell time",
            },
            {
                "sourceId": "SRC-BALLSCREW-05",
                "locator": "Average axial load uses the complete cycle travel distance",
            },
        ],
        "applicability": [
            "Repeated point-to-point duty cycles",
            "Equal forward and return motion profiles",
        ],
        "limitations": [
            "Asymmetric forward and return profiles (different speed or acceleration) need two separate profile evaluations",
            "The dwell count must reflect the machine sequence; the formula cannot infer it",
        ],
        "goldenTests": [
            "thk-bs-horizontal-highspeed",
            "thk-bs-vertical-transfer",
        ],
    },
    "motion.angular-trapezoidal-profile.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Rotational form of constant-acceleration kinematics for a rest-to-rest move.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MOTOR-01",
                "locator": "Acceleration/deceleration motion profile and acceleration torque",
            },
            {
                "sourceId": "SRC-BALLSCREW-01",
                "locator": "Acceleration, constant-speed, and deceleration segment definitions",
            },
        ],
        "applicability": [
            "Rest-to-rest rotation",
            "Constant angular acceleration and deceleration",
        ],
        "limitations": [
            "Jerk is not limited",
        ],
    },
    "motion.linear-average-speed-consistency.v2": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Checks the identity distance = declared average speed × move time. A mismatch is a failed input contract.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MOTOR-01",
                "locator": "Standard speed calculation: speed equals distance divided by time",
            },
        ],
        "applicability": [
            "The speed input is the full-stroke average speed",
        ],
        "limitations": [
            "Peak speed and impact speed require separate inputs",
        ],
        "goldenTests": [
            "motion-average-speed-consistency",
        ],
    },
    "mechanics.linear-axis-forces.v2": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Newton's second law with signed gravity, Coulomb guide resistance, and external axial load.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MOTOR-01",
                "locator": "Motor Sizing Calculations: vertical, horizontal, and incline force calculations",
            },
            {
                "sourceId": "SRC-BALLSCREW-01",
                "locator": "Ball-screw selection conditions: mass, orientation, guide friction, and axial external load",
            },
        ],
        "applicability": [
            "Rigid single-axis lumped-mass model",
            "Known direction signs",
        ],
        "limitations": [
            "Does not model velocity-dependent friction or flexible-body dynamics",
        ],
        "goldenTests": [
            "test_linear_axis_constant_speed_horizontal",
            "test_linear_axis_with_acceleration_and_incline",
            "linear-axis-force-separation",
            "test_linear_axis_forces_from_speed_and_time_on_a_vertical_axis",
        ],
    },
    "mechanics.linear-power.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Reduces instantaneous power P = F·v to the one-dimensional signed force component along the motion axis, P = F_parallel·speed.",
        "sourceLocators": [
            {
                "sourceId": "SRC-OPENSTAX-POWER-01",
                "locator": "OpenStax University Physics Volume 1, section 7.4, equation 7.12: P = F·v; scalar one-dimensional case P = F_parallel v. https://openstax.org/books/university-physics-volume-1/pages/7-4-power",
            },
        ],
        "applicability": [
            "Force is the signed component parallel to velocity, and speed is a nonnegative magnitude on the same axis",
            "Force and speed refer to the same point and instant",
        ],
        "limitations": [
            "Does not include drivetrain, motor, or transmission efficiency and losses",
            "Does not calculate motor nameplate rating, acceleration profile, duty-cycle RMS power, thermal limits, or torque-speed limits",
        ],
        "goldenTests": [
            "mechanics.linear-power.primary",
        ],
    },
    "gripper.symmetric-friction-grip-force.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Friction equilibrium requires n·μ·F_perJaw ≥ S·F_t. The total normal force is the sum of equal jaw forces, F_N,total=S·F_t/μ, and each jaw carries F_N,total/n.",
        "sourceLocators": [
            {
                "sourceId": "SRC-IPR-GRIP-01",
                "locator": "Calculation of Gripping Force: the gripping force is the arithmetic sum of individual finger forces; friction-locked handling. https://en.iprworldwide.com/calculation-of-gripping-force/",
            },
            {
                "sourceId": "SRC-SMC-MHS2-GRIP-01",
                "locator": "MHS Series catalog, printed p. 700 (PDF p. 6): n·μ·F > mg and F = a·mg/(n·μ), with F per finger. https://ca01.smcworld.com/catalog/en/rotary_airchuck/MHS2-E/7-6-3-p0695-0787-MHS_en/data/7-6-3-p0695-0787-MHS_en.pdf",
            },
        ],
        "applicability": [
            "Symmetric gripper with equal normal-force sharing among the supplied positive integer jaw count",
            "Friction-only retention; form closure and geometric interlock are excluded",
            "The supplied tangential force is the full load to resist and already accounts for relevant gravity, acceleration, and impact loads",
            "Safety factor is at least 1 and friction coefficient is positive and supplied for the actual contact pair",
        ],
        "limitations": [
            "Does not model jaw or workpiece geometry, contact pressure, finger bending, actuator force curves, or catalog force ratings",
            "Does not determine the friction coefficient; validate it for the actual surface, finish, contamination, and operating conditions",
            "Do not use this friction-only model when retention depends on form closure or unequal jaw loading",
        ],
        "goldenTests": [
            "gripper-symmetric-friction-force",
        ],
    },
    "optics.thin-lens-focal-length.v1": {
        "status": GOLDEN,
        "level": "indicative",
        "method": "Solves the thin-lens equation for signed focal length using a real-object distance and signed image distance.",
        "sourceLocators": [
            {
                "sourceId": "SRC-OPTICS-01",
                "locator": "OpenStax University Physics Volume 3, section 2.4, thin-lens equation (Eq. 2.19) and lens sign conventions (image distance and focal length). https://openstax.org/books/university-physics-volume-3/pages/2-4-thin-lenses",
            },
        ],
        "applicability": [
            "A single thin lens in the paraxial approximation",
            "Real object distance is positive; image distance is signed (real positive, virtual negative)",
            "Distances are measured from the applicable lens reference plane",
        ],
        "limitations": [
            "Does not model thick lenses, principal-plane offsets, lens assemblies, aberrations, or wavelength dependence",
            "Object distance must be positive; virtual-object cases are outside this formula's contract",
            "u + v = 0 is a singular conjugate pair and does not produce a finite focal length",
        ],
        "goldenTests": [
            "optics-thin-lens-focal-length-openstax",
        ],
    },
    "mechanics.linear-to-rotary.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "One revolution produces one travel-per-revolution distance.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MOTOR-01",
                "locator": "Speed conversion for ball-screw, belt, and rack mechanisms",
            },
        ],
        "applicability": [
            "No slip",
            "Constant travel per revolution",
        ],
        "limitations": [],
        "goldenTests": [
            "test_rotary_conversions_leave_out_acceleration_without_one",
        ],
    },
    "mechanics.point-mass-rotational-inertia.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Kinetic-energy equivalence J = m r².",
        "sourceLocators": [
            {
                "sourceId": "SRC-MOTOR-01",
                "locator": "Moment of inertia for an object in linear motion",
            },
        ],
        "applicability": [
            "Linear speed equals shaft angular speed times effective radius",
        ],
        "limitations": [],
    },
    "mechanics.solid-cylinder-inertia.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Uses the solid-cylinder mass and polar mass moment of inertia identities.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MOTOR-01",
                "locator": "Rotating-body inertia and load-inertia calculation workflow",
            },
        ],
        "applicability": [
            "Uniform solid circular cylinder",
            "Rotation about the cylinder axis",
        ],
        "limitations": [
            "Use a measured or CAD inertia for stepped, bored, keyed, or nonuniform shafts",
        ],
        "goldenTests": [
            "solid-cylinder-inertia",
        ],
    },
    "ballscrew.support-coefficients.v1": {
        "status": REVIEW,
        "level": "sizing",
        "method": "Selects caller-supplied critical-speed and buckling coefficients for the chosen mounting condition.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-02",
                "locator": "Equation 7 mounting coefficients: 3.4, 9.7, 15.1, and 21.9",
            },
            {
                "sourceId": "SRC-BALLSCREW-04",
                "locator": "Equation 5 mounting coefficients for supported conditions; the supported-supported 5.0 value is a derived policy value, not verified in the THK table",
            },
        ],
        "applicability": [
            "Fixed-free",
            "Supported-supported",
            "Fixed-supported",
            "Fixed-fixed",
        ],
        "limitations": [
            "Coefficients must be verified for the actual mounting and manufacturer",
            "The supported-supported buckling coefficient 5.0 is a derived policy value, not a confirmed THK table entry",
        ],
        "goldenTests": [
            "ballscrew-support-coefficients",
        ],
    },
    "ballscrew.critical-speed-envelope.v2": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Implements the THK simplified critical-speed equation. Fixed-fixed installations evaluate mounting spans A and B independently and use the lower result.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-02",
                "locator": "Critical Speed of the Screw Shaft, equation 7",
            },
            {
                "sourceId": "SRC-BALLSCREW-07",
                "locator": "Fixed-fixed mounting procedure: calculate spans A and B and use the lower permissible speed",
            },
        ],
        "applicability": [
            "Thread minor diameter and actual mounting-surface spans are known",
            "The selected support condition matches the installation",
        ],
        "limitations": [
            "Apply the selected model's catalog speed limit separately",
            "Do not infer the mounting span from total screw length",
        ],
        "goldenTests": [
            "ballscrew-critical-speed-envelope",
            "ballscrew-fixed-fixed-governing-span",
            "test_critical_speed_coefficient_from_support_type",
            "test_critical_speed_fixed_fixed_from_table_uses_lower_span",
            "test_critical_speed_explicit_coefficient_overrides_table",
            "test_support_tables_already_include_the_catalogue_safety_factors",
            "test_ball_screw_critical_speed_check",
        ],
    },
    "ballscrew.dn-limit.v2": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Solves the entered DN limit using the ball center-to-center diameter defined by THK.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-02",
                "locator": "DN value equation using ball center-to-center diameter D",
            },
        ],
        "applicability": [
            "The catalog provides the ball center-to-center diameter and model-specific DN limit",
        ],
        "limitations": [
            "Nominal screw diameter must not replace the ball center-to-center diameter",
        ],
        "goldenTests": [
            "ballscrew-dn-ball-center-diameter",
        ],
    },
    "ballscrew.buckling-load-envelope.v2": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Implements the THK simplified buckling equation. Fixed-fixed installations evaluate mounting spans A and B independently and use the lower result.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-04",
                "locator": "Buckling Load on the Screw Shaft, equation 5",
            },
            {
                "sourceId": "SRC-BALLSCREW-07",
                "locator": "Fixed-fixed mounting procedure: calculate spans A and B and use the lower permissible load",
            },
        ],
        "applicability": [
            "The maximum axial load is compressive",
            "Thread minor diameter and actual compression-side spans are known",
        ],
        "limitations": [
            "Check machined shaft ends and manufacturer-specific geometry separately",
        ],
        "goldenTests": [
            "ballscrew-buckling-load-envelope",
            "ballscrew-fixed-fixed-governing-span",
            "test_buckling_coefficient_from_support_type",
            "test_buckling_fixed_fixed_from_table_and_override",
            "test_support_tables_already_include_the_catalogue_safety_factors",
        ],
    },
    "ballscrew.material-allowable-load.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Implements THK equation 6 for permissible tensile-compressive screw-shaft load.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-04",
                "locator": "Permissible Tensile Compressive Load on the Screw Shaft, equation 6",
            },
        ],
        "applicability": [
            "The thread minor diameter represents the minimum load-bearing section",
        ],
        "limitations": [
            "The formula does not replace a manufacturer check for machined shaft-end stress concentrations",
        ],
        "goldenTests": [
            "ballscrew-material-load",
        ],
    },
    "mechanics.maximum-absolute-force.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Selects the largest absolute axial load among the evaluated motion segments.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-01",
                "locator": "Segmented acceleration, constant-speed, and deceleration operating conditions",
            },
        ],
        "applicability": [
            "All relevant segment loads are provided",
        ],
        "limitations": [
            "A continuous load history requires additional sampling or an analytic maximum",
        ],
        "goldenTests": [
            "linear-axis-force-separation",
        ],
    },
    "mechanics.sum-inertias.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Adds rigid-body inertias after each inertia is referred to the same shaft.",
        "sourceLocators": [
            {"sourceId": "SRC-MOTOR-01", "locator": "Motor-sizing moment-of-inertia calculation"},
            {
                "sourceId": "SRC-MOTOR-02",
                "locator": "Total load inertia used for driving-motor selection",
            },
        ],
        "applicability": [
            "All terms use the same shaft reference",
        ],
        "limitations": [
            "Do not add inertias from different shaft references without ratio conversion",
        ],
    },
    "gearbox.kinematics.v1": {
        "status": REVIEW,
        "level": "indicative",
        "method": "The source is listed, but equation-level verification is not complete for this formula.",
        "sourceLocators": [],
        "applicability": [],
        "limitations": [
            "Do not use this formula for release decisions until an equation-level review is complete.",
            "Negative (overhauling) loads are also divided by efficiency; this is conservative for motor sizing but overstates regenerative torque, so do not use it for regeneration or braking energy.",
        ],
        "goldenTests": [],
    },
    "ballscrew.load-torque.v2": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Work balance for screw lead and mechanical efficiency. Acceleration force is optional: pass accelerationForce to include it here, or leave it at 0 and add the reflected inertia torque separately.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-03",
                "locator": "Frictional torque due to an external load and separate torque required for acceleration",
            },
            {
                "sourceId": "SRC-MOTOR-01",
                "locator": "Ball-screw load torque and separate acceleration torque",
            },
        ],
        "applicability": [
            "Motor drives a screw that converts rotation to translation",
            "Efficiency is specified for the driven direction",
        ],
        "limitations": [
            "Add preload and seal torque separately when catalog data provides them",
            "Negative (overhauling) loads are also divided by efficiency; this is conservative for motor sizing but overstates regenerative torque, so do not use it for regeneration or braking energy.",
        ],
        "goldenTests": [
            "servo-no-double-count",
        ],
    },
    "ballscrew.linear-mass-inertia.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Kinetic-energy equivalence for x = lead·theta/(2π).",
        "sourceLocators": [
            {"sourceId": "SRC-MOTOR-01", "locator": "Load inertia calculation for a ball screw"},
        ],
        "applicability": [
            "Rigid transmission",
            "No slip",
        ],
        "limitations": [],
    },
    "ballscrew.equivalent-mean-load.v1": {
        "status": REVIEW,
        "level": "indicative",
        "method": "DEPRECATED. Cubic mean of the absolute segment loads with the denominator fixed to the three supplied segments.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-05",
                "locator": "Average axial load for stepwise varying loads and travel distances",
            },
        ],
        "applicability": [
            "Single-direction duty cycle where the axial load never changes sign",
        ],
        "limitations": [
            "Superseded by ballscrew.equivalent-mean-load.v2.",
            "The denominator must be the complete cycle travel. The THK reciprocating selection example (515-1K_15_BallScrew, B15-76) yields 283.4 N here against the manufacturer value of 225 N (+26%, life -50%).",
            "Sign-changing loads must be grouped by direction and this version removes the sign with abs().",
        ],
    },
    "ballscrew.equivalent-mean-load.v2": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Direction-grouped cubic mean axial load. Each sign group sums only its own segments while the denominator is always the complete cycle travel; the result is the larger of the two group means.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-05",
                "locator": "Average axial load for stepwise varying loads and travel distances",
            },
            {
                "sourceId": "SRC-BALLSCREW-01",
                "locator": "Reciprocating selection example: Fam1 and Fam2 over the six-segment cycle with denominator 2*ls",
            },
        ],
        "applicability": [
            "Ball-screw lead is constant",
            "Segments cover the complete repeated duty cycle",
            "Horizontal reciprocating cycles where the axial load changes sign",
        ],
        "limitations": [
            "Dwell segments carry no revolutions and must be excluded from the segment list",
            "returnStroke='reverse-resistance' assumes gravity is direction-independent while friction, external resistance, and inertia all reverse",
        ],
        "goldenTests": [
            "thk-bs-horizontal-highspeed",
            "thk-bs-vertical-transfer",
            "thk-kr5520a-horizontal-life",
            "thk-kr5520a-vertical-life",
        ],
    },
    "ballscrew.mean-rotation-speed.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Cycle mean screw speed Nm = 2 n ls / Ph, where one cycle is a full reciprocation.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-05",
                "locator": "Service-life time uses the mean rotational speed over the duty cycle",
            },
        ],
        "applicability": [
            "The reciprocation rate already includes dwell and acceleration time",
        ],
        "limitations": [
            "Single-direction duty cycles must not use the factor 2",
        ],
        "goldenTests": [
            "thk-bs-horizontal-highspeed",
            "thk-bs-vertical-transfer",
        ],
    },
    "ballscrew.rated-life-hours.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Converts rated life in revolutions to hours with the cycle mean rotational speed.",
        "sourceLocators": [
            {"sourceId": "SRC-BALLSCREW-05", "locator": "Lh = L10 / (60 Nm)"},
        ],
        "applicability": [
            "Nm is the cycle mean speed, not the running speed",
        ],
        "limitations": [],
        "goldenTests": [
            "thk-bs-horizontal-highspeed",
            "thk-bs-vertical-transfer",
        ],
    },
    "ballscrew.travel-life.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Converts rated life in revolutions to travel distance with the screw lead.",
        "sourceLocators": [
            {"sourceId": "SRC-BALLSCREW-05", "locator": "Ls = L10 * Ph * 1e-6 km"},
        ],
        "applicability": [
            "Constant lead",
        ],
        "limitations": [],
        "goldenTests": [
            "thk-bs-horizontal-highspeed",
            "thk-bs-vertical-transfer",
        ],
    },
    "ballscrew.preload-torque.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "THK preload reference torque Tp = 0.05 (tan beta)^-0.5 Fa0 Ph / (2 pi) with tan beta from the ball center-to-center diameter.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-03",
                "locator": "Preload torque of a fixed-point preloaded nut and the torque fluctuation table",
            },
        ],
        "applicability": [
            "Fixed-point preload (double-nut or offset-lead) ball screws",
            "Ball center-to-center diameter is known",
        ],
        "limitations": [
            "The permitted torque band comes from the catalog fluctuation table, not from this formula",
        ],
        "goldenTests": [
            "thk-bs-preload-torque",
        ],
    },
    "ballscrew.positioning-accuracy-sum.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Arithmetic sum of the lead-accuracy, attitude-change, and thermal-displacement error components as printed in the manufacturer selection example.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-01",
                "locator": "Studying the positioning accuracy: lead accuracy, axial clearance, attitude change, and thermal displacement",
            },
        ],
        "applicability": [
            "Worst-case stack of independent error terms",
        ],
        "limitations": [
            "The manufacturer uses an arithmetic sum, not a root-sum-square combination",
        ],
        "goldenTests": [
            "thk-bs-horizontal-highspeed",
        ],
    },
    "ballscrew.buckling-load-full.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Full Euler buckling form with the circular second moment of area, used as the first-principles reference for the condensed coefficient equation.",
        "sourceLocators": [
            {"sourceId": "SRC-BALLSCREW-04", "locator": "Buckling load of the screw shaft"},
            {
                "sourceId": "SRC-STRUCTURE-01",
                "locator": "Euler column buckling and second moment of area of a solid circular section",
            },
        ],
        "applicability": [
            "Solid circular section at the thread minor diameter",
            "Known end-fixity factor",
        ],
        "limitations": [
            "The condensed catalog coefficients already include the 0.5 safety ratio",
        ],
        "goldenTests": [
            "thk-kr5520a-horizontal-life",
            "physics-buckling-condensation",
        ],
    },
    "ballscrew.critical-speed-full.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Full transverse-vibration (Rayleigh) form for a uniform shaft, used as the first-principles reference for the condensed coefficient equation.",
        "sourceLocators": [
            {"sourceId": "SRC-BALLSCREW-02", "locator": "Critical speed of the screw shaft"},
            {
                "sourceId": "SRC-STRUCTURE-01",
                "locator": "Transverse natural frequency of a uniform beam",
            },
        ],
        "applicability": [
            "Solid circular section at the thread minor diameter",
            "Known mode constant lambda",
        ],
        "limitations": [
            "The condensed catalog coefficients already include the 0.8 safety ratio",
        ],
        "goldenTests": [
            "thk-kr5520a-horizontal-life",
            "physics-critical-speed-condensation",
            "test_ball_screw_critical_speed_check",
        ],
    },
    "linear-guide.moment-equivalent-load.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Converts MA/MB/MC moments to block load with the catalog moment equivalent factors and applies the manufacturer's negative-load-to-zero rule.",
        "sourceLocators": [
            {
                "sourceId": "SRC-LMG-03",
                "locator": "Moment equivalent factor K and applied-load conversion for LM Guide actuators",
            },
        ],
        "applicability": [
            "The K factors belong to the exact model number",
            "Moments are referred to the same block",
        ],
        "limitations": [
            "Does not replace a per-block rigid-body distribution when several external loads act simultaneously",
        ],
        "goldenTests": [
            "thk-kr5520a-horizontal-life",
            "thk-kr5520a-vertical-life",
        ],
    },
    "structure.thermal-displacement.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Linear thermal expansion of the screw shaft over the evaluated length.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-01",
                "locator": "Thermal displacement caused by heat generation during operation",
            },
        ],
        "applicability": [
            "Uniform temperature rise over the evaluated length",
        ],
        "limitations": [
            "A temperature gradient requires segment-wise summation",
        ],
        "goldenTests": [
            "thk-bs-horizontal-highspeed",
        ],
    },
    "structure.angular-offset-error.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Projects the table attitude change (pitching/yawing) onto the measurement offset distance.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-01",
                "locator": "Positioning error caused by attitude change during travel",
            },
        ],
        "applicability": [
            "Small rigid-body rotation about a known centre",
        ],
        "limitations": [
            "Requires the guide's measured or catalog angular error",
        ],
        "goldenTests": [
            "thk-bs-horizontal-highspeed",
        ],
    },
    "servo.torque-profile.v2": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Load torque plus or minus total inertia times angular acceleration, with time-weighted RMS torque.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MOTOR-01",
                "locator": "Torque has load and acceleration components; effective load torque for servo motors",
            },
            {
                "sourceId": "SRC-MOTOR-02",
                "locator": "Maximum torque, effective torque, and inertia checks for servomotor selection",
            },
        ],
        "applicability": [
            "Piecewise-constant torque segments",
            "Specified motor-side inertia and angular acceleration",
        ],
        "limitations": [
            "Use the manufacturer torque-speed envelope and duty derating for final release",
        ],
        "goldenTests": [
            "servo-torque-profile-rms",
        ],
    },
    "servo.cycle-rms-torque.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Square-time weighted RMS torque over the complete duty cycle: forward three segments, return three segments, and the dwell segment at the actual motor holding torque.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-01",
                "locator": "Vertical transfer selection example: effective torque over the ascending, descending, and dwell segments",
            },
            {
                "sourceId": "SRC-MOTOR-02",
                "locator": "Effective (RMS) torque over the operating cycle",
            },
        ],
        "applicability": [
            "Piecewise-constant torque segments",
            "The dwell input is the total dwell time of one complete cycle",
            "Symmetric forward and return motion times",
            "Dwell torque represents actual motor torque; an independent mechanical brake holding a load with the motor de-energized corresponds to zero motor torque",
        ],
        "limitations": [
            "Segment torques must already include the direction-dependent load torque; the formula does not derive them",
            "Motor thermal derating and torque-speed limits are checked separately",
        ],
        "goldenTests": [
            "thk-bs-vertical-transfer",
            "thk-bs-horizontal-highspeed",
        ],
    },
    "servo.regeneration-energy.v2": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Decrease in kinetic plus gravitational potential energy, multiplied by recoverable efficiency and clipped at zero.",
        "sourceLocators": [
            {
                "sourceId": "SRC-DRIVE-01",
                "locator": "Regenerative energy sizing from decelerating inertia and vertical loads",
            },
        ],
        "applicability": [
            "Signed vertical displacement is known",
            "Initial and final angular speeds are known",
        ],
        "limitations": [
            "Drive losses and bus sharing require manufacturer-specific release checks",
        ],
        "goldenTests": [
            "test_regeneration_released_energy_to_standstill",
            "test_regeneration_with_efficiency",
            "regen-horizontal",
            "regen-descending",
            "test_defaults_for_gear_ratio_gravity_settling_and_vertical_move",
        ],
    },
    "belt.pulley-drive.v2": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Tangential load torque T = F r / η and kinematics v = rω.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MOTOR-01",
                "locator": "Pulley and belt drive load-torque calculations",
            },
        ],
        "applicability": [
            "No belt slip",
            "Effective pitch radius is known",
        ],
        "limitations": [
            "Belt tooth strength and minimum engagement require separate catalog checks",
            "Negative (overhauling) loads are also divided by efficiency; this is conservative for motor sizing but overstates regenerative torque, so do not use it for regeneration or braking energy.",
        ],
        "goldenTests": [
            "servo-no-double-count",
            "test_pulley_drive_from_pitch_diameter",
            "test_pulley_drive_pitch_input_errors",
            "test_belt_and_rack_axis_speed_from_rotation_and_time",
        ],
    },
    "rack-pinion.drive.v2": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Standard spur-gear pitch diameter d = module·teeth, with T = F(d/2)/η and v = ω(d/2).",
        "sourceLocators": [
            {
                "sourceId": "SRC-GEAR-02",
                "locator": "Standard gear pitch diameter from module and number of teeth",
            },
            {"sourceId": "SRC-MOTOR-01", "locator": "Rack-and-pinion load torque"},
        ],
        "applicability": [
            "Standard metric module",
            "Pitch radius is used for inertia and kinematics",
        ],
        "limitations": [
            "Tooth-root and flank strength require ISO/AGMA/KHK checks",
            "Negative (overhauling) loads are also divided by efficiency; this is conservative for motor sizing but overstates regenerative torque, so do not use it for regeneration or braking energy.",
        ],
        "goldenTests": [
            "rack-radius-regression",
            "test_belt_and_rack_axis_speed_from_rotation_and_time",
        ],
    },
    "rotary.resisting-torque.v2": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Sums non-inertial resisting torques before the inertia torque is added by the motion profile.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MOTOR-01",
                "locator": "Load torque is separate from acceleration torque",
            },
        ],
        "applicability": [
            "Friction and external torque use the same positive direction convention",
        ],
        "limitations": [
            "Speed-dependent losses require a separate model",
        ],
        "goldenTests": [
            "rotary-no-double-count",
        ],
    },
    "conveyor.drive-load.v2": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Force balance for friction, grade resistance, external resistance, and acceleration. Load torque contains only the resisting-force component.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MOTOR-01",
                "locator": "https://qa.orientalmotor.com/motor-sizing/beltConveyor-sizing.html, horizontal and incline force, load torque and acceleration",
            },
            {
                "sourceId": "SRC-CONVEYOR-02",
                "locator": "Effective pull and conveyor service-factor workflow",
            },
        ],
        "applicability": [
            "Lumped moving mass, forward horizontal or uphill motion",
            "Known effective drive radius",
            "Coulomb resistance model",
        ],
        "limitations": [
            "Reverse travel and downhill regeneration are not modelled",
            "Belt sag, rolling-element losses, startup breakaway, and distributed dynamics require catalog or measured corrections",
        ],
        "goldenTests": [
            "test_conveyor_constant_speed_horizontal",
            "test_conveyor_with_acceleration_and_incline",
            "test_conveyor_acceleration_from_speed_and_time",
        ],
    },
    "pneumatic.cylinder-areas.v2": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Circular piston and annular return areas.",
        "sourceLocators": [
            {
                "sourceId": "SRC-PNEUMATIC-03",
                "locator": "Festo theoretical advance and return force product data",
            },
        ],
        "applicability": [
            "Single-rod circular cylinder",
        ],
        "limitations": [
            "Use manufacturer effective areas for unusual piston geometries",
        ],
        "goldenTests": [
            "festo-32mm-force",
        ],
    },
    "pneumatic.theoretical-force.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Theoretical force F = pA using gauge pressure against atmospheric exhaust.",
        "sourceLocators": [
            {
                "sourceId": "SRC-PNEUMATIC-03",
                "locator": "Festo cylinder theoretical force at 0.6 MPa",
            },
        ],
        "applicability": [
            "Gauge pressure and effective area are known",
        ],
        "limitations": [
            "Does not include friction, back pressure, or dynamic pressure loss",
        ],
        "goldenTests": [
            "festo-32mm-force",
            "test_cylinder_force_from_bore_and_rod",
        ],
    },
    "pneumatic.net-force.v2": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Drive-chamber pressure force minus back-chamber pressure force, friction, and external resisting load.",
        "sourceLocators": [
            {
                "sourceId": "SRC-PNEUMATIC-01",
                "locator": "Cylinder force balance and operating conditions",
            },
        ],
        "applicability": [
            "Chamber gauge pressures and direction-specific areas are known",
        ],
        "limitations": [
            "Friction is an input or catalog-derived estimate",
        ],
        "goldenTests": [
            "test_cylinder_force_from_bore_and_rod",
        ],
    },
    "pneumatic.air-consumption.v2": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Ideal-gas conversion of chamber swept volume to declared standard pressure and temperature.",
        "sourceLocators": [
            {
                "sourceId": "SRC-PNEUMATIC-02",
                "locator": "Air-consumption and required-flow calculation workflow",
            },
            {
                "sourceId": "SRC-PNEUMATIC-05",
                "locator": "Cylinder air-consumption example and compressor-capacity guidance",
            },
        ],
        "applicability": [
            "Isothermal ideal-gas approximation",
            "Standard-state and ambient absolute pressures are explicit",
        ],
        "limitations": [
            "Additional dead volume is divided equally between strokes and its full contents are converted at working absolute pressure",
            "Residual air, tubing initial pressure and exhaust conditions are not modelled; actual supply consumption may differ",
        ],
        "goldenTests": [
            "test_air_consumption_retract_area_defaults_to_extend_area",
            "test_air_consumption_given_retract_area_is_used",
            "test_air_consumption_from_bore_and_rod",
            "test_side_outputs_left_out_elsewhere",
        ],
    },
    "pneumatic.required-average-flow.v2": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Standard volume divided by target movement time, with an explicit sizing margin.",
        "sourceLocators": [
            {"sourceId": "SRC-PNEUMATIC-02", "locator": "Required air-flow capacity workflow"},
            {
                "sourceId": "SRC-PNEUMATIC-05",
                "locator": "Required air volume for a specified load and speed",
            },
        ],
        "applicability": [
            "Target time is supplied by the user",
        ],
        "limitations": [
            "Average flow is not the same as actual transient cylinder speed",
        ],
    },
    "pneumatic.iso6358-flow.v2": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "ISO 6358 sonic conductance C and critical pressure ratio b flow relation in SMC's engineering-unit form.",
        "sourceLocators": [
            {"sourceId": "SRC-STD-03", "locator": "ISO 6358-1 pneumatic flow-rate characteristics"},
            {
                "sourceId": "SRC-PNEUMATIC-06",
                "locator": "SMC C/b flow calculation example: 420 dm³/min (ANR)",
            },
        ],
        "applicability": [
            "Air",
            "Forward flow with upstream pressure greater than or equal to downstream pressure",
            "Upstream and downstream absolute pressure ratio",
            "Declared reference temperature",
        ],
        "limitations": [
            "Catalog C and b must match the complete flow path",
            "Reverse flow requires direction-specific C and b data or a separate model",
        ],
        "goldenTests": [
            "smc-iso6358-420-anr",
        ],
    },
    "pneumatic.flow-speed-upper-bound.v2": {
        "status": ESTIMATE,
        "level": "indicative",
        "method": "Converts standard flow to chamber flow at the declared pressure and temperature, then divides by piston area for a steady-state ideal estimate.",
        "sourceLocators": [
            {
                "sourceId": "SRC-PNEUMATIC-02",
                "locator": "Flow and pressure-drop selection; actual equipment can differ from sizing calculation",
            },
            {
                "sourceId": "SRC-PNEUMATIC-07",
                "locator": "SMC selection workflow separates mean speed, maximum speed, and stroke-end speed",
            },
        ],
        "applicability": [
            "Constant chamber pressure and temperature with inlet flow matching piston displacement",
            "Chamber gauge pressure, ambient absolute pressure, and standard-state pressure are supplied",
        ],
        "limitations": [
            "Despite legacy output names, neither a universal speed upper bound nor a move-time lower bound is established",
            "Do not use this estimate alone to accept or reject a requirement",
            "Transient gas expansion or compression, exhaust, piping, meter-out control, cushioning, and seal friction are excluded",
        ],
        "goldenTests": [
            "pneumatic-flow-speed-upper-bound",
            "test_ideal_cylinder_speed_from_bore",
            "test_side_outputs_left_out_elsewhere",
        ],
    },
    "servo.estimated-torque-envelope.v2": {
        "status": ESTIMATE,
        "level": "indicative",
        "method": "Uses rated torque below rated speed and a constant-power assumption above rated speed only when a manufacturer curve is unavailable.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MOTOR-02",
                "locator": "Motor selection checks required torque against the actual speed-torque curve",
            },
            {
                "sourceId": "SRC-MOTOR-01",
                "locator": "Required speed, load torque, acceleration torque, peak torque, and RMS torque workflow",
            },
        ],
        "applicability": [
            "Preliminary comparison only",
            "Rated, peak, rated-speed, and maximum-speed data are known",
        ],
        "limitations": [
            "The result is not a manufacturer curve",
            "Do not use it for a release or procurement decision",
        ],
        "goldenTests": [
            "test_torque_envelope_one_torque",
            "test_torque_envelope_both_torques",
            "servo-estimated-torque-envelope",
        ],
    },
    "servo.catalog-torque-envelope.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Linearly interpolates source-bound continuous and peak torque-speed curve points. It rejects extrapolation beyond the published speed range.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MOTOR-07",
                "locator": "Motorizer checks peak load, effective load, and maximum speed against the selected motor and amplifier",
            },
            {
                "sourceId": "SRC-MOTOR-08",
                "locator": "SigmaSelect compares application requirements with servo capabilities",
            },
        ],
        "applicability": [
            "Curve points belong to the exact motor, drive, voltage, and environmental condition",
            "The curve source and revision are recorded in the catalog source pack",
        ],
        "limitations": [
            "Linear interpolation does not replace manufacturer restrictions between curves",
            "Temperature, altitude, brake, and drive option derating remain separate gates",
        ],
        "goldenTests": [
            "servo-catalog-torque-linear-interpolation",
            "servo-catalog-torque-no-extrapolation",
        ],
    },
    "servo.catalog-duty-cycle.v1": {
        "status": REVIEW,
        "level": "sizing",
        "method": "Evaluates each duty segment against the source-bound torque curve. Peak utilization is exact for the entered representative points. Thermal utilization is a normalized RMS model.",
        "sourceLocators": [
            {
                "sourceId": "SRC-MOTOR-07",
                "locator": "Motorizer effective torque/load rate, peak load rate, maximum speed rate, inertia ratio, and regenerative load checks",
            },
            {
                "sourceId": "SRC-MOTOR-08",
                "locator": "SigmaSelect move-profile and servo capability comparison",
            },
        ],
        "applicability": [
            "Each segment uses a conservative representative speed and torque",
            "The manufacturer does not prescribe a different thermal-duty model",
        ],
        "limitations": [
            "A manufacturer-specific thermal model has priority",
            "Repeated overload duration and cooling transients may require additional limits",
        ],
        "goldenTests": [
            "servo-duty-cycle-curve-utilization",
        ],
    },
    "bearing.reliability-factor.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Uses the discrete ISO 281 reliability-factor table published in the NSK calculation help. Unsupported reliability values are rejected instead of interpolated.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BEARING-04",
                "locator": "Reliability factor a1 table for 90% through 99.95% reliability",
            },
        ],
        "applicability": [
            "The requested reliability is one of the published table entries",
        ],
        "limitations": [
            "Do not interpolate between table entries without an approved source",
        ],
        "goldenTests": [
            "nsk-reliability-factor-table",
        ],
    },
    "bearing.basic-rating-life.v2": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Implements the SKF-published ISO 281 basic rating life L10=(C/P)^p and constant-speed conversion L10h=10^6·L10/(60n), with p=3 for ball bearings and p=10/3 for roller bearings.",
        "sourceLocators": [
            {
                "sourceId": "SRC-SKF-ISO281-01",
                "locator": "SKF, Principles of bearing selection and application, pp. 34–35: Basic rating life equations, 90% reliability definition, C/P load basis, and p=3 (ball) or 10/3 (roller). https://cdn.skfmediahub.skf.com/api/public/0901d19680495562/pdf_preview_medium/0901d19680495562_pdf_preview_medium.pdf",
            },
        ],
        "applicability": [
            "Equivalent dynamic load and catalog dynamic load rating use the same product-specific rating basis",
            "Constant speed and a constant load magnitude/direction over the modeled interval",
            "ISO 281 L10 is represented only when the optional loadFactor is 1; a non-unity value is a separate application adjustment, not a coefficient defined by this ISO 281 equation",
        ],
        "limitations": [
            "Basic rating life is not modified life and does not establish actual service life",
            "The optional loadFactor is retained for compatibility but requires an independent application basis when non-unity",
            "Does not derive product-specific equivalent load, load spectra, lubrication/contamination corrections, speed limits, or catalog adequacy",
            "The 1.1 validation pass margin is package policy; it is not a universal ISO 281 threshold",
        ],
        "goldenTests": [
            "bearing-basic-life",
            "bearing-basic-life-10-percent-policy",
            "bearing-required-rating-round-trip",
        ],
    },
    "bearing.iso281-modified-life.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Implements Lnm=a1·aISO·L10 and blocks the result when NSK's published applicability exclusions are not explicitly cleared.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BEARING-04",
                "locator": "Modified rating life formula and conditions where modified life is not applicable",
            },
        ],
        "applicability": [
            "P ≤ C0",
            "P ≤ 0.5C",
            "Speed does not exceed the limiting speed",
            "Kinematic viscosity ratio kappa is greater than 0.1",
            "Minimum load and application conditions are verified",
        ],
        "limitations": [
            "The caller must supply aISO from an approved ISO 281 method or manufacturer calculator",
        ],
        "goldenTests": [
            "bearing-modified-life-gating",
            "bearing-modified-life",
            "test_bearing_life_factors_default_to_one",
        ],
    },
    "bearing.required-dynamic-load-rating.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Algebraic inverse of the ISO 281 basic or modified rating-life equation.",
        "sourceLocators": [
            {
                "sourceId": "SRC-SKF-ISO281-01",
                "locator": "SKF, Principles of bearing selection and application, pp. 34–35: algebraic inverse of ISO 281 L10=(C/P)^p. https://cdn.skfmediahub.skf.com/api/public/0901d19680495562/pdf_preview_medium/0901d19680495562_pdf_preview_medium.pdf",
            },
        ],
        "applicability": [
            "Life factors and equivalent dynamic load are defined on the same basis as the forward calculation",
        ],
        "limitations": [
            "Catalog limiting speed, static safety, minimum load, lubrication, and fit remain separate gates",
        ],
        "goldenTests": [
            "bearing-required-rating-round-trip",
            "test_bearing_life_factors_default_to_one",
            "test_bearing_candidate_rating_life_and_verdict",
            "test_bearing_candidate_uses_the_life_factors",
        ],
    },
    "bearing.static-safety.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Computes the ISO 76 static safety ratio s0=C0/P0 and compares it with the caller-provided design target.",
        "sourceLocators": [
            {
                "sourceId": "SRC-SKF-ISO76-01",
                "locator": "SKF, Principles of bearing selection and application, pp. 36–37: ISO 76 basic static load rating, equivalent static bearing load, s0=C0/P0, and C0≥s0P0. https://cdn.skfmediahub.skf.com/api/public/0901d19680495562/pdf_preview_medium/0901d19680495562_pdf_preview_medium.pdf",
            },
        ],
        "applicability": [
            "C0 is the catalog basic static load rating for the bearing on the selected rating basis",
            "P0 is already computed using product-specific equivalent-static-load factors and load conditions",
            "The required safety factor is selected for the application; it is not inferred by the formula",
        ],
        "limitations": [
            "Does not compute P0 from radial and axial loads or choose a required s0 for an application",
            "The warning/pass thresholds at 1.0 and 1.1 are package policy, not universal ISO 76 thresholds",
            "Does not cover contact-ellipse edge stress or detailed precision-bearing static checks",
        ],
        "goldenTests": [
            "bearing-static-safety",
            "bearing-static-safety-10-percent-policy",
        ],
    },
    "electrical.three-phase-motor-load.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Computes motor terminal real input power from shaft output and efficiency, then apparent power from true power factor and balanced three-phase line current from S=√3·VLL·I.",
        "sourceLocators": [
            {
                "sourceId": "SRC-ELECTRICAL-01",
                "locator": "ABB Technical Note 013, pp. 1–2: three-phase AC power √3·I·V·PF and motor shaft power divided by motor efficiency. https://library.e.abb.com/public/a53a9daf528c44f5b75907fc5509ae3f/TechnicalNote013-PowerthroughtheVFD.pdf",
            },
        ],
        "applicability": [
            "Balanced three-phase steady-state system with line-to-line RMS voltage",
            "Shaft output, motor efficiency, and actual power factor refer to the same operating point",
        ],
        "limitations": [
            "Does not include VFD, transformer, cable, or other upstream losses",
            "Does not predict starting current, unbalance, harmonics, protective-device ratings, or cable sizing",
        ],
        "goldenTests": [
            "test_motor_input_power_without_power_factor",
            "test_motor_current_with_power_factor",
            "electrical-three-phase-motor-load",
            "test_side_outputs_left_out_elsewhere",
        ],
    },
    "lighting.lumen-method-count.v1": {
        "status": GOLDEN,
        "level": "indicative",
        "method": "Uses the DOE lumen method to estimate average horizontal work-plane illuminance from luminaire lumens, room utilization factor, maintenance factor, and area; rounds the minimum fixture count upward and multiplies by input luminaire watts.",
        "sourceLocators": [
            {
                "sourceId": "SRC-LIGHTING-01",
                "locator": "DOE FEMP Energy Efficiency and Indoor Environmental Quality Assessment Guide, print p. 11/PDF p. 16, §2.8: lumen-method average horizontal illuminance, uniform fixture-spacing and rectangular-room assumptions, and exclusion of daylight/task lighting. https://www.energy.gov/sites/default/files/2024-05/femp-energy-efficiency-indoor-environmental-quality-assessment-guide.pdf",
            },
            {
                "sourceId": "SRC-LIGHTING-02",
                "locator": "IES definition 9.4.7: room utilization factor is work-plane luminous flux divided by luminaire-emitted flux; the note distinguishes luminaire flux from lamp flux/CU. https://ies.org/definitions/room-utilization-factor-utilance/",
            },
        ],
        "applicability": [
            "Average horizontal maintained illuminance with uniform overhead fixture spacing, rectangular room, flat ceiling, and one luminaire type",
            "Input lumens are per complete luminaire; utilization factor uses the same luminaire-flux basis and actual room reflectance/geometry data",
            "Input luminaire power is operating-point fixture input power including its driver; dimming and distribution losses are not inferred",
        ],
        "limitations": [
            "Does not calculate point illuminance, uniformity, glare, daylight/task-light contribution, emergency lighting, or photometric distributions",
            "Does not select utilization or maintenance factors from a product/room table",
            "The estimated average does not establish a lighting-code or visual-comfort compliance result",
        ],
        "goldenTests": [
            "lighting-lumen-method-count",
            "test_side_outputs_left_out_elsewhere",
        ],
    },
    "linear-guide.four-block-normal-load-distribution.v1": {
        "status": REVIEW,
        "level": "sizing",
        "method": "Rigid symmetric four-support equilibrium model for vertical load, roll moment, and pitch moment.",
        "sourceLocators": [
            {
                "sourceId": "SRC-LMG-03",
                "locator": "THK applied-load workflow distributes force and moment to individual blocks",
            },
        ],
        "applicability": [
            "Two rails and two blocks per rail are symmetric",
            "All blocks have equal vertical stiffness",
            "All reactions remain compressive",
        ],
        "limitations": [
            "Use manufacturer model-specific equivalent moment factors or a stiffness matrix for asymmetric layouts",
            "Yaw moment and horizontal load require a separate distribution model",
        ],
        "goldenTests": [
            "linear-guide-four-block-equilibrium",
        ],
    },
    "linear-guide.modified-rating-life.v2": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Implements the THK modified life equation with hardness, temperature, contact, and load factors. Uses 50 km for ball guides and 100 km for roller guides.",
        "sourceLocators": [
            {
                "sourceId": "SRC-LMG-02",
                "locator": "LM Guide nominal life equations and fH, fT, fC, fW factors",
            },
        ],
        "applicability": [
            "Calculated load is the load on the most heavily loaded block",
            "Factor values come from the selected product's current catalog",
            "THK load factor fW >= 1; correction factors fH, fT and fC are in (0, 1]",
        ],
        "limitations": [
            "Load distribution and equivalent-load calculation must be completed before this formula",
        ],
        "goldenTests": [
            "linear-guide-modified-life",
            "linear-guide-required-rating-round-trip",
            "test_guide_travel_life_without_stroke",
            "test_guide_life_hours_with_stroke",
            "test_guide_life_correction_factors_default_to_one",
            "test_guide_life_given_contact_factor_overrides_default",
            "test_guide_load_factor_has_no_default",
        ],
    },
    "linear-guide.required-dynamic-load-rating.v1": {
        "status": GOLDEN,
        "level": "sizing",
        "method": "Algebraic inverse of the THK modified LM Guide life equation.",
        "sourceLocators": [
            {
                "sourceId": "SRC-LMG-02",
                "locator": "LM Guide nominal life equations and modification factors",
            },
        ],
        "applicability": [
            "Required travel distance is derived from stroke, cycle rate, and operating life",
            "THK load factor fW >= 1; correction factors fH, fT and fC are in (0, 1]",
        ],
        "limitations": [
            "Static safety, permissible moment, accuracy, rigidity, and lubrication remain separate selection gates",
        ],
        "goldenTests": [
            "linear-guide-required-rating-round-trip",
            "test_guide_required_rating_correction_factors_default_to_one",
            "test_guide_load_factor_has_no_default",
            "test_guide_candidate_travel_life_and_verdict",
            "test_guide_candidate_uses_the_correction_factors",
        ],
    },
    "ballscrew.speed-envelope.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Takes the minimum screw-side rotational-speed limit and converts it to linear speed using screw lead.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-02",
                "locator": "Permissible rotational speed is the lower of critical-speed and DN limits",
            },
            {
                "sourceId": "SRC-MOTOR-02",
                "locator": "Motor rotational speed from feed speed, lead, and reduction ratio",
            },
        ],
        "applicability": [
            "All speed limits are referred to the correct shaft",
            "Gear ratio is motor speed divided by screw speed",
        ],
        "limitations": [
            "Catalog-specific transient overspeed allowances are not inferred",
        ],
        "goldenTests": [
            "ballscrew-speed-envelope",
            "test_defaults_for_gear_ratio_gravity_settling_and_vertical_move",
        ],
    },
    "ballscrew.allowable-axial-load-envelope.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Inverts the THK L10 ball-screw life equation and combines it with static-rating, buckling, and material limits.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-01",
                "locator": "L10 life, service-life time, and static safety-factor selection equations",
            },
            {
                "sourceId": "SRC-BALLSCREW-04",
                "locator": "Permissible buckling and tensile/compressive load of the screw shaft",
            },
            {
                "sourceId": "SRC-BALLSCREW-05",
                "locator": "Average axial load and rated-life definitions",
            },
        ],
        "applicability": [
            "Constant axial load confirmed explicitly; speed represents the duty cycle",
            "Required life uses operating time at the entered speed",
            "THK load factor fW >= 1",
        ],
        "limitations": [
            "Preload-modified life and direction-changing load require manufacturer-specific treatment",
            "Mounting error and lubrication can reduce life",
        ],
        "goldenTests": [
            "ballscrew-inverse-life-load",
        ],
    },
    "ballscrew.inverse-payload.v1": {
        "status": VERIFIED,
        "level": "sizing",
        "method": "Solves the separated load-torque and acceleration-torque equations for moving mass, then applies the axial-load limit.",
        "sourceLocators": [
            {
                "sourceId": "SRC-BALLSCREW-03",
                "locator": "Uniform-motion, acceleration, external-load, preload, and acceleration torque equations",
            },
            {
                "sourceId": "SRC-MOTOR-01",
                "locator": "Ball-screw load force, load torque, load inertia, speed, and acceleration torque",
            },
            {
                "sourceId": "SRC-MOTOR-02",
                "locator": "Peak torque and speed-torque-curve validation workflow",
            },
        ],
        "applicability": [
            "Rigid single-axis model",
            "Incline is 0 to 90 degrees in the positive uphill direction",
            "Coulomb guide resistance",
        ],
        "limitations": [
            "A manufacturer torque-speed curve is required for release-level payload limits",
            "Flexible dynamics, breakaway friction, and thermal duty derating are not included",
        ],
        "goldenTests": [
            "test_inverse_payload_constant_speed_horizontal",
            "test_inverse_payload_accelerating",
            "ballscrew-inverse-payload",
            "inverse-no-double-count",
            "test_inverse_payload_vertical_direct_drive_from_speed_and_time",
        ],
    },
}

_RECORDS.update(DESIGN_RECORDS)

FORMULA_VERIFICATION_STATUSES: dict[str, str] = {
    "VERIFIED": VERIFIED,
    "GOLDEN": GOLDEN,
    "REVIEW": REVIEW,
    "ESTIMATE": ESTIMATE,
}

_DEFAULT_RECORD: dict[str, Any] = {
    "status": REVIEW,
    "level": "indicative",
    "method": "The source is listed, but equation-level verification is not complete for this formula.",
    "sourceLocators": [],
    "applicability": [],
    "limitations": [
        "Do not use this formula for release decisions until an equation-level review is complete."
    ],
    "goldenTests": [],
}


def _record_key(formula_id: Any) -> str:
    return "" if formula_id is None else num.to_text(formula_id)


def get_formula_verification(formula_id: Any) -> dict[str, Any]:
    key = _record_key(formula_id)
    record = _RECORDS.get(key)
    # Callers receive a copy, so they cannot change the table.
    return copy.deepcopy(_DEFAULT_RECORD if record is None else record)


formula_verification_catalog: list[dict[str, Any]] = [
    {"formulaId": formula_id, **copy.deepcopy(verification)}
    for formula_id, verification in _RECORDS.items()
]
