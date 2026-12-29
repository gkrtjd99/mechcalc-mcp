"""Verification record for the planetary (epicyclic) gear train speed ratio."""

from __future__ import annotations

from typing import Any

from .verification_machining import MH, MH_TITLE

RECORDS: dict[str, dict[str, Any]] = {
    "gear.planetary-ratio.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Willis' relation for a sun, planet carrier and internal ring, (ωs − ωc)/(ωr − ωc) = −k with k = Zr/Zs (simple planets) or k = Zr·Zp,sun/(Zs·Zp,ring) (compound planets), solved for the speed ratio of each arrangement with one member held, or for the third speed from two given ones. It gives the handbook's planetary ratio table forms for the internal-gear arrangements: driver sun with the internal gear fixed and the carrier following, a = 1 + C/A (Figs. 10 and 11); carrier driving the sun with the internal gear fixed, F = 1 + C/B (Fig. 12); and the compound-planet forms 1 + (x·C)/(y·A) (Figs. 7 and 8). The handbook gives no worked example for these tables; the tests are computed by hand from the relation and checked for consistency (inverse arrangements give reciprocal ratios). The coaxial condition Zr = Zs + 2·Zp and the equal-spacing condition (Zs + Zr)/n whole are the standard assembly checks for simple planets, not taken from the handbook.",
        "sourceLocators": [
            {
                "sourceId": MH,
                "locator": f"{MH_TITLE}, 'Planetary Gearing', 'Ratios of Planetary or Epicyclic Gearing', Figs. 1 to 24, printed pp. 2293-2295 (PDF pp. 2307-2309)",
            },
        ],
        "applicability": [
            "Single-stage planetary trains of a sun, planets on a carrier and an internal ring, with simple or compound (stepped) planets",
        ],
        "limitations": [
            "Trains with two external suns and no ring, and multi-stage or differential trains with two inputs at once, are only covered through the two-speed mode",
            "Torque assumes a single overall efficiency; power circulating in the train is not analysed",
        ],
        "goldenTests": [
            "test_planetary_ratios_simple",
            "test_planetary_compound_and_two_speed_mode",
            "test_planetary_assembly_checks_and_torque",
            "test_planetary_input_errors",
        ],
    },
}
