"""Verification records for the centrifugal force of a rotating mass and the single-plane
(static) counterbalance of several masses."""

from __future__ import annotations

from typing import Any

from .verification_machining import MH, MH_TITLE

RECORDS: dict[str, dict[str, Any]] = {
    "mechanics.centrifugal-force.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Centrifugal force of a mass on a radius, F = M·v²/R = M·R·ω² = (π²/900)·M·R·n² with n in rpm (the handbook rounds π²/900 = 0.010966 to 0.01097). Reproduces the handbook's 7961.5 N for 5 kg on 120 mm at 1100 rpm (Table 6 constant 13269.1) and, in inch units, 3273.5 lb for a 20 lb rim on 9 in at 800 rpm to within 0.05 % (the handbook's constant 0.000028416 is slightly above π²/(900·g) with g = 386.09 in/s²).",
        "sourceLocators": [
            {
                "sourceId": MH,
                "locator": f"{MH_TITLE}, 'Centrifugal Force', 'Calculating Centrifugal Force' and both examples, printed p. 189 (PDF p. 203)",
            },
        ],
        "applicability": [
            "A rigid mass, or the mass of a thin rim, turning about a fixed axis at its centre-of-mass radius",
        ],
        "limitations": [
            "The hoop stress of a rotating ring or disc and the bearing loads are not given",
        ],
        "goldenTests": [
            "test_centrifugal_force_handbook_examples",
            "test_centrifugal_force_input_errors",
        ],
    },
    "mechanics.static-unbalance.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Counterbalance of several masses in one plane of rotation: MB·rB = √[(ΣM·r·cos θ)² + (ΣM·r·sin θ)²] and tan θB = (−ΣM·r·sin θ)/(−ΣM·r·cos θ), the quadrant taken from the signs (atan2), as in the handbook. Reproduces its example (10 lb at 10 in and 30°, 5 lb at 20 in and 120°, 15 lb at 15 in and 200°, counterweight on 10 in): ΣM·r·cos θ = −174.8, ΣM·r·sin θ = 59.6, MB = 18.5 lb at θB = 341°10′. The unbalance force U·ω² and the centre-of-mass offset U/M follow from F = M·R·ω².",
        "sourceLocators": [
            {
                "sourceId": MH,
                "locator": f"{MH_TITLE}, 'Balancing Rotating Parts', 'Counterbalancing Several Masses Located in a Single Plane', Eqs. (1) and (2), Fig. 4, Table 1 and the example, printed pp. 192-194 (PDF pp. 206-208)",
            },
        ],
        "applicability": [
            "Up to six point masses in one transverse plane (static, single-plane balance)",
        ],
        "limitations": [
            "Masses in several planes need two-plane (dynamic) balancing, not covered",
            "Permissible residual unbalance (balance quality grades) is not given",
        ],
        "goldenTests": [
            "test_static_unbalance_handbook_example",
            "test_static_unbalance_force_and_offset",
            "test_static_unbalance_input_errors",
        ],
    },
}
