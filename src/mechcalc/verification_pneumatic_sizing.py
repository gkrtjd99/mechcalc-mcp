"""Verification record for choosing a pneumatic cylinder bore from the required force."""

from __future__ import annotations

from typing import Any

SMC_SELECTION = (
    "https://ca01.smcworld.com/catalog/BEST-technical-data-en/pdf/6-2-1-m21-43-tech_en.pdf"
)

RECORDS: dict[str, dict[str, Any]] = {
    "pneumatic.bore-from-force.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Required piston area from the force, the gauge pressure and the load factor, A = F/(p·η), and the smallest standard bore whose piston face (extending) or annulus around the rod (retracting) has that area. Reproduces the three bore sizes of the SMC selection examples: 63 mm for 1000 N extending at 0.5 MPa with η 0.7, 40 mm for 30 kg retracting at 0.4 MPa with η 1, and 80 mm for 100 kg lifted retracting at 0.5 MPa with η 0.5. The load factors by purpose are those of the same guide. The bore and rod series are those of ISO 6432 and ISO 15552, taken from the standards' size tables as commonly reproduced, not opened here.",
        "sourceLocators": [
            {
                "sourceId": "SRC-SMC-CYLINDER-SELECTION-01",
                "locator": f"{SMC_SELECTION}, 'Air Cylinders Model Selection', Step 1 load factor table and Examples 1 to 3",
            },
        ],
        "applicability": [
            "Double-acting pneumatic cylinders sized for force at a known working pressure",
        ],
        "limitations": [
            "Stroke-end impact, lateral rod load, buckling and speed are not checked",
            "Standard bores and rods follow ISO 6432 and ISO 15552; a catalog series may differ",
        ],
        "goldenTests": [
            "test_bore_from_force_smc_examples",
            "test_bore_from_force_given_rod_and_load_factor",
            "test_bore_from_force_input_errors",
            "test_bore_from_force_checks_a_candidate_bore",
        ],
    },
}
