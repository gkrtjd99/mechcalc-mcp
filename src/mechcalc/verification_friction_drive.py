"""Verification records for clutches, brakes, flywheels and plain bearings. Every locator was
opened and checked; where a test is derived from a published example rather than printed in it,
the method says so."""

from __future__ import annotations

from typing import Any

IITM = "https://archive.nptel.ac.in/content/storage2/courses/112106137/pdf"
IITM_BRAKE_ENERGY = f"{IITM}/3_4.pdf"
IITM_CLUTCH = f"{IITM}/3_5.pdf"
IITM_CLUTCH_ENERGY = f"{IITM}/3_6.pdf"
IITM_FLYWHEEL = f"{IITM}/3_7.pdf"
KGP_SHOE = "https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod12les1.pdf"
KGP_BAND = "https://archive.nptel.ac.in/content/storage2/courses/112105125/pdf/mod12les2.pdf"
SH16 = "https://web.itu.edu.tr/~halit/Makel/Ch_16_slides_m.pdf"
HU3 = "https://eis.hu.edu.jo/ACUploads/10526/CH%203.pdf"
KGP_JB = "https://facweb.iitkgp.ac.in/~jeevanjyoti/teaching/dome/2025/notes/journal_bearings.pdf"
OILES = "https://www.oiles.co.jp/en/files/bearing175.pdf"


def _at(source_id: str, url: str, where: str) -> dict[str, str]:
    return {"sourceId": source_id, "locator": f"{url}, {where}"}


RECORDS: dict[str, dict[str, Any]] = {
    "clutch.disc-torque-capacity.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Integrated uniform-wear and uniform-pressure torque and force for an annular face, multiplied by the number of friction faces; reproduces both worked examples of the source (single-plate automotive clutch and multi-disc wet clutch).",
        "sourceLocators": [
            _at(
                "SRC-NPTEL-IITM-MD2-CLUTCH-01",
                IITM_CLUTCH,
                "pp. 6-8, uniform-pressure and uniform-wear torque and force; p. 10, T = N·f·Fa·Rm",
            ),
            _at(
                "SRC-NPTEL-IITM-MD2-CLUTCH-ENERGY-01",
                IITM_CLUTCH_ENERGY,
                "pp. 2-3, Worked out Example 1; pp. 4-5, Worked out Example 2",
            ),
        ],
        "applicability": [
            "Flat annular dry or wet friction faces, single-plate or multi-plate",
            "Full-ring disc brakes with the same face geometry",
        ],
        "limitations": [
            "Partial pads of caliper disc brakes are not covered",
            "Engagement heat, spline friction and spring force loss with wear are not included",
        ],
        "goldenTests": [
            "test_disc_clutch_nptel_example_1",
            "test_disc_clutch_nptel_example_2",
            "test_disc_clutch_uniform_pressure",
            "test_disc_clutch_from_axial_force",
        ],
    },
    "clutch.cone-torque-capacity.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Shigley's cone clutch torque and axial force for uniform wear and uniform pressure; checked against a hand-worked case.",
        "sourceLocators": [
            _at(
                "SRC-SHIGLEY-CH16-SLIDES-01",
                SH16,
                "slides 63-65, Eqs. 16-44 to 16-49",
            ),
        ],
        "applicability": ["Single cone clutch or cone brake with a uniform friction lining"],
        "limitations": [
            "The extra axial force needed to engage the cone while slipping is not computed",
            "Engagement heat is not included",
        ],
        "goldenTests": [
            "test_cone_clutch_hand_worked",
            "test_cone_clutch_from_axial_force",
        ],
    },
    "brake.band-brake.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Capstan tension ratio e^(fθ), braking torque from the tension difference, peak lining pressure 2T1/(bD) and band thickness from the allowable tensile stress; reproduces the source's band brake design example.",
        "sourceLocators": [
            _at(
                "SRC-NPTEL-IITKGP-BAND-DISC-BRAKE-01",
                KGP_BAND,
                "p. 3, tension ratio and braking torque; pp. 9-10, Q.2 band design example",
            ),
            _at("SRC-SHIGLEY-CH16-SLIDES-01", SH16, "slides 42-43, Eqs. 16-19 to 16-22"),
        ],
        "applicability": ["Flexible band with a continuous lining on a cylindrical drum"],
        "limitations": [
            "Band-and-block brakes with separate blocks are not covered",
            "Holes for rivets or pins at the band ends are not deducted",
        ],
        "goldenTests": [
            "test_band_brake_nptel_q2",
            "test_band_brake_tensions_without_lining_pressure",
        ],
    },
    "brake.band-lever-force.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Moment balance of the lever about its fulcrum for the simple and differential band brakes, with the self-locking condition e^(fθ) ≥ a/b; checked against hand-worked cases built on the source's band example.",
        "sourceLocators": [
            _at(
                "SRC-NPTEL-IITKGP-BAND-DISC-BRAKE-01",
                KGP_BAND,
                "pp. 3-5, simple and differential band brake lever force and self-locking",
            ),
        ],
        "applicability": ["Simple and differential band brakes with a straight lever"],
        "limitations": ["Lever and pin friction are ignored"],
        "goldenTests": [
            "test_band_brake_self_locking_without_lever",
            "test_band_brake_lever_force_with_lever",
            "test_band_lever_force_arrangements",
        ],
    },
    "brake.short-shoe.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Equivalent friction coefficient for a cosine pressure distribution, lever moment balance about the hinge for both friction directions and the peak lining pressure from the normal-force integral; checked against hand-worked cases.",
        "sourceLocators": [
            _at(
                "SRC-NPTEL-IITKGP-SHOE-BRAKE-01",
                KGP_SHOE,
                "pp. 5-7, single shoe brake: pressure distribution, μ' and lever force",
            ),
            _at(
                "SRC-NPTEL-IITKGP-BAND-DISC-BRAKE-01",
                KGP_BAND,
                "pp. 8-9, Q.1 double shoe brake (μ' = 0.44 and the normal-force integral)",
            ),
        ],
        "applicability": [
            "Short rigid shoe on a straight pivoted lever (single or double block brake)"
        ],
        "limitations": [
            "Long pivoted shoes and internal expanding shoes are not covered",
            "Lining wear and drum deflection are not included",
        ],
        "goldenTests": [
            "test_short_shoe_hand_worked",
            "test_block_brake_forces_without_shoe_geometry",
        ],
    },
    "brake.slip-energy-temperature-rise.v1": {
        "status": "source_verified",
        "level": "indicative",
        "method": "Kinetic energy lost by one inertia (brake) or by two inertias brought to a common speed (clutch), and the adiabatic bulk temperature rise E/(m·c); reproduces the energy and temperature rise of Shigley's caliper brake example after converting its US units to SI.",
        "sourceLocators": [
            _at(
                "SRC-NPTEL-IITM-MD2-CLUTCH-ENERGY-01",
                IITM_CLUTCH_ENERGY,
                "pp. 1-2, slip time and energy for two inertias",
            ),
            _at("SRC-NPTEL-IITM-MD2-BRAKE-ENERGY-01", IITM_BRAKE_ENERGY, "p. 2, ΔT = E/(C·m)"),
            _at(
                "SRC-SHIGLEY-CH16-SLIDES-01",
                SH16,
                "slide 68, Eq. 16-55; slides 75-77, Example 16-5",
            ),
        ],
        "applicability": ["A single stop or engagement with a constant friction torque"],
        "limitations": [
            "Cooling between stops, flash temperature and heat partition between parts are not included",
            "Drive and load torques during slip are ignored",
        ],
        "goldenTests": [
            "test_slip_energy_shigley_example_16_5",
            "test_clutch_engagement_energy_and_slip_time",
            "test_slip_energy_without_heated_mass",
        ],
    },
    "flywheel.required-inertia.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Energy fluctuation E2 − E1 = Cs·I·ω² solved for the inertia; reproduces the source's press flywheel example.",
        "sourceLocators": [
            _at(
                "SRC-NPTEL-IITM-MD2-FLYWHEEL-01",
                IITM_FLYWHEEL,
                "pp. 2-3, coefficient of speed fluctuation and design equation; pp. 10-11, Worked out Example 1",
            ),
            _at("SRC-SHIGLEY-CH16-SLIDES-01", SH16, "slide 90, Eqs. 16-61 to 16-64"),
        ],
        "applicability": ["Cyclic loads with a small speed fluctuation about the mean speed"],
        "limitations": [
            "The energy fluctuation must be found from the torque-angle curve beforehand",
            "Motor slip and drive compliance are not modelled",
        ],
        "goldenTests": ["test_flywheel_inertia_nptel_example"],
    },
    "flywheel.disc-dimensions.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Disc inertia (π/2)·ρ·t·(ro⁴ − ri⁴) solved for the thickness, and the peak tangential stress of a uniform rotating disc evaluated at the bore (or centre). The thickness matches the source's flywheel example to its rounding (the example's density and stress lines contain arithmetic slips, so only the thickness is compared); the stress is checked by hand.",
        "sourceLocators": [
            _at(
                "SRC-NPTEL-IITM-MD2-FLYWHEEL-01",
                IITM_FLYWHEEL,
                "p. 8, inertia and mass of a disc flywheel; p. 11, disc thickness in Worked out Example 1",
            ),
            _at(
                "SRC-HU-SHIGLEY10-CH3-01",
                HU3,
                "p. 23, tangential and radial stress in rotating rings and discs",
            ),
        ],
        "applicability": ["Flat solid or annular disc of uniform thickness, linear elastic"],
        "limitations": [
            "Hub, web, spokes, holes and shrink-fit stresses are not included",
            "The stress solution assumes a thin disc (outer radius at least about ten times the thickness)",
        ],
        "goldenTests": [
            "test_flywheel_size_without_speed",
            "test_flywheel_stress_with_speed",
            "test_flywheel_disc_dimensions",
        ],
    },
    "plain-bearing.petroff-friction.v1": {
        "status": "golden_tested",
        "level": "indicative",
        "method": "Petroff's viscous shear torque for a concentric journal, the friction coefficient from T = f·W·r, and the Sommerfeld number; checked against a hand-worked case.",
        "sourceLocators": [
            _at(
                "SRC-IITKGP-JOURNAL-BEARINGS-01",
                KGP_JB,
                "pp. 17-18, Petroff's equation and the Sommerfeld number",
            ),
        ],
        "applicability": ["Lightly loaded, full hydrodynamic journal bearing"],
        "limitations": [
            "Eccentricity, minimum film thickness and oil temperature rise need the Raimondi-Boyd charts",
            "Turbulence, end leakage and grooves are not included",
        ],
        "goldenTests": ["test_petroff_hand_worked"],
    },
    "plain-bearing.pv-check.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Pressure on projected area, sliding speed for rotation, oscillation and reciprocation, and their product; reproduces the source's three radial bushing examples.",
        "sourceLocators": [
            _at(
                "SRC-OILES-PV-01",
                OILES,
                "pp. 347-348, Calculation of P / V / PV value, radial journal examples",
            ),
        ],
        "applicability": ["Dry, self-lubricating or grease-lubricated radial bushings"],
        "limitations": [
            "Edge loading and misalignment are not included",
            "Allowable P, V and PV must come from the bearing maker for the actual duty",
        ],
        "goldenTests": ["test_pv_check_oiles_examples"],
    },
}
