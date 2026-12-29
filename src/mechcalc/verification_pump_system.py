"""Verification records for the pump affinity laws, pump specific speed, the net positive
suction head available and the water-hammer surge pressure. The equations and worked examples
were checked in Hicks's handbook."""

from __future__ import annotations

from typing import Any

HICKS = "T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2nd ed., McGraw-Hill, 2006"
HICKS_ID = "SRC-HICKS-MEC-2006-01"


def _at(where: str) -> dict[str, str]:
    return {"sourceId": HICKS_ID, "locator": f"{HICKS}, {where}"}


RECORDS: dict[str, dict[str, Any]] = {
    "fluid.pump-affinity.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Affinity laws: at a speed change Q ∝ N, H ∝ N², P ∝ N³; at an impeller trim on the same pump Q ∝ D, H ∝ D², P ∝ D³; between geometrically similar pumps Q ∝ Kd³·Kn, H and NPSHr ∝ Kd²·Kn², P ∝ Kd⁵·Kn³. The book prints Kn⁵ in the power law of the general form, but its own worked example (6.9 hp and 51.8 hp) uses Kn³, which is also the physical exponent, so Kn³ is used. Reproduces the four worked cases: 1800 to 1200 rpm (2000 gpm, 88.9 ft, 51.8 hp), trim 12 to 10 in (2500 gpm, 138.8 ft, 101.2 hp), the model at 1750 rpm (250 gpm, 87.5 ft, NPSHr 2.5 ft, 6.9 hp) and the 20 in prototype at 1170 rpm (1155 gpm, 141.9 ft, 4.05 ft, 51.5 hp against the printed 1158, 142.5, 4.06 and 51.8, which the book works from Kd and Kn rounded to 1.905 and 0.335).",
        "sourceLocators": [
            _at("section 'Similarity or affinity laws for centrifugal pumps', pp. 7.16-7.17"),
            _at(
                "section 'Similarity or affinity laws in centrifugal pump selection', pp. 7.17-7.18"
            ),
        ],
        "applicability": [
            "Centrifugal pumps and fans with the same fluid and nearly constant efficiency",
            "Impeller trims of modest size on the same pump; geometrically similar pumps",
        ],
        "limitations": [
            "Viscous liquids, large trims and operating points far from the best-efficiency point reduce the accuracy",
            "The system curve is not included: the new operating point lies on it, not only on the scaled pump curve",
        ],
        "goldenTests": [
            "test_pump_affinity_speed_and_trim_book_example",
            "test_pump_affinity_geometric_similarity_book_example",
            "test_pump_affinity_units_and_errors",
        ],
    },
    "fluid.pump-specific-speed.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Specific speed Ns = N·√Q/H^0.75 and suction specific speed S = N·√Q/NPSHr^0.75 at the best-efficiency point, in the US customary units of the book (rpm, gpm, ft), with the metric form in rpm, m³/s and m and the dimensionless form ω·√Q/(g·H)^0.75. Reproduces the test-model pump of the book (3500 rpm, 500 gpm, 350 ft, NPSHr 10 ft): Ns 967 and S 13,900 against the printed 965 and 13,900.",
        "sourceLocators": [
            _at(
                "section 'Similarity or affinity laws in centrifugal pump selection', step 3, p. 7.18"
            ),
        ],
        "applicability": ["Centrifugal, mixed-flow and axial pumps at the best-efficiency point"],
        "limitations": [
            "Flow is per impeller eye and head per stage, as the user supplies them",
        ],
        "goldenTests": [
            "test_pump_specific_speed_book_example",
            "test_pump_specific_speed_metric_and_errors",
        ],
    },
    "fluid.npsh-available.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "NPSHa = (p_surface - p_vapor)/(ρ·g) + z - h_loss, the pressure on the liquid surface plus the static head (negative for a suction lift) less the suction friction head and the vapor pressure, all in head of the liquid pumped. Reproduces the book's hot-well condensate pump (2.0 inHg absolute, 10 ft above the pump, 5 ft of cold-water friction, 100 °F water at 62.0 lb/ft³ with 0.949 psia vapor pressure): friction 5.03 ft and vapor 2.204 ft as printed; the surface head is 2.28 ft, since 2.0 × 1.133 × 62.4/62.0 = 2.28 and not the printed 2.24, so NPSHa is 5.04 ft against the printed 5.01.",
        "sourceLocators": [
            _at("section 'Net positive suction head for hot-liquid pumps', p. 7.41"),
        ],
        "applicability": ["Steady suction of a liquid from an open or closed vessel"],
        "limitations": [
            "The suction head loss and the vapor pressure at the pumping temperature must be supplied",
            "Velocity head at the pump inlet and dissolved gas are not included",
        ],
        "goldenTests": [
            "test_npsh_available_hot_well_book_example",
            "test_npsh_available_lift_and_margin",
            "test_npsh_available_input_errors",
        ],
    },
    "fluid.water-hammer-surge.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Pressure wave speed in a liquid-filled elastic pipe, a = √((K/ρ)/(1 + K·D/(E·t))), the SI form of the book's a = 68.094/√(γ·(1/K + D/(E·t))); the round-trip time 2L/a and period 4L/a; and for a closure faster than 2L/a the surge Δp = ρ·a·V (the book's γ·a·V/(144·g)). Reproduces the book's oil line (52 lb/ft³, K = 250,000 psi, stainless pipe E = 29e6 psi, 1.402 in bore, 0.049 in wall, 40 ft, 40 gpm, closure 0.015 s): a = 4227 ft/s (printed 4228), 2L/a = 0.0189 s, Δp = 394 psi against the printed 393.5 psi from the velocity rounded to 8.3 ft/s; and the wave speeds of its aluminum pipe (E = 10.7e6 psi, 3654 ft/s, printed 3655) and water (K = 300,000 psi, 62.42 lb/ft³, 4145 ft/s, printed 4147) variants.",
        "sourceLocators": [
            _at(
                "section 'Pressure surge in a piping system from rapid valve closure', pp. 8.2-8.4"
            ),
            _at("section 'Piping pressure surge with different material and fluid', pp. 8.5-8.6"),
        ],
        "applicability": [
            "A single uniform liquid-filled pipe with a valve closing at its end",
            "Thin-walled elastic pipe, or a rigid pipe as the upper bound of the wave speed",
        ],
        "limitations": [
            "For a closure slower than 2L/a the Joukowsky value is an upper bound; the actual rise is lower",
            "Friction, column separation, air pockets and compound pipelines are not modelled",
        ],
        "goldenTests": [
            "test_water_hammer_oil_line_book_example",
            "test_water_hammer_material_and_fluid_variants",
            "test_water_hammer_slow_closure_and_errors",
        ],
    },
}
