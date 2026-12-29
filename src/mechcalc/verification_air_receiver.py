"""Verification record for compressed-air receiver sizing, pump-up time and supply time. The
equations and worked examples were checked in Hicks's handbook."""

from __future__ import annotations

from typing import Any

HICKS = "T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2nd ed., McGraw-Hill, 2006"
HICKS_ID = "SRC-HICKS-MEC-2006-01"


def _at(where: str) -> dict[str, str]:
    return {"sourceId": HICKS_ID, "locator": f"{HICKS}, {where}"}


RECORDS: dict[str, dict[str, Any]] = {
    "pneumatic.receiver-sizing.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Isothermal receiver balance with free air at atmospheric pressure: minimum volume V = D·(1 min)·p_i/p_d (one minute of compressor intake compressed to the discharge pressure), pump-up time t = V·(p_upper - p_lower)/(p_a·D·e), supply time t = V·(p_upper - p_lower)/(p_a·c), and the volume that supplies a demand for a given time. Reproduces the book's 800 cfm compressor at 14.7 to 120 psia (98 ft³, printed 98 and 97) and the 300 ft³ receiver pumped from 80 to 120 psia at 68 % volumetric efficiency (1.50 min, printed 1.5). Two printed results disagree with their own formulas and are not used: the supply time from 120 to 85 psia at 10 cfm prints 7.15 min with c·p_a written as 1.47, while 10 × 14.7 = 147 gives 71.4 min, which agrees with the book's own 81.5 min for a fall to 80 psia; and the second pump-up example (p. 9.26) drops the 14.7 factor, so its 13.22 min should be 0.90 min.",
        "sourceLocators": [
            _at("section 'Sizing compressed-air-system components', pp. 9.24-9.25"),
            _at("section 'Compressed-air receiver size and pump-up time', p. 9.26"),
        ],
        "applicability": [
            "Air receivers charged by a compressor and drained by tools or machines",
            "Isothermal filling and emptying (slow compared with the cooling of the tank)",
        ],
        "limitations": [
            "Leakage, air drawn during pump-up and compressor control dead band are not included",
            "The minimum-volume rule is empirical; controls and duty cycle may need a larger receiver",
        ],
        "goldenTests": [
            "test_receiver_minimum_volume_and_pump_up_book_example",
            "test_receiver_supply_time_book_example_corrected",
            "test_receiver_units_and_required_volume",
            "test_receiver_input_errors",
        ],
    },
}
