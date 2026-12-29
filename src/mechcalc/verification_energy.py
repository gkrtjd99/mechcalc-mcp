"""Verification records for the energy formulas (batch heating) and for the rotational power
formula, which had none. Every locator was opened and the equations checked against it."""

from __future__ import annotations

from typing import Any

OPENSTAX_HEAT = (
    "https://openstax.org/books/college-physics-2e/pages/14-2-temperature-change-and-heat-capacity"
)
OPENSTAX_POWER = "https://openstax.org/books/college-physics-2e/pages/7-7-power"
OPENSTAX_EFFICIENCY = (
    "https://openstax.org/books/college-physics-2e/pages/7-6-conservation-of-energy"
)
ETB_WATER_ENERGY = "https://www.engineeringtoolbox.com/energy-storage-water-d_1463.html"
OPENSTAX_ROTATION = "https://openstax.org/books/university-physics-volume-1/pages/10-8-work-and-power-for-rotational-motion"


def _at(source_id: str, url: str, where: str) -> dict[str, str]:
    return {"sourceId": source_id, "locator": f"{url}, {where}"}


RECORDS: dict[str, dict[str, Any]] = {
    "fluid.batch-heating.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Heat as mass times specific heat times temperature change, Q = m·c·ΔT; power as energy over time, P = Q/t, with the efficiency as useful output over total input, so the heater supplies Q/η. Reproduces the 62.8 kJ for the water of the first source's Example 14.1 and the 294000 kJ (81.7 kWh) of the 1000 litre tank example of the fourth source.",
        "sourceLocators": [
            _at("SRC-OPENSTAX-HEAT-CAPACITY-01", OPENSTAX_HEAT, "Eq. 14.2 and Example 14.1"),
            _at("SRC-OPENSTAX-POWER-01", OPENSTAX_POWER, "Eq. 7.69, P = W/t"),
            _at(
                "SRC-OPENSTAX-EFFICIENCY-01",
                OPENSTAX_EFFICIENCY,
                "section 'Efficiency', Eff = Wout/Ein",
            ),
            _at(
                "SRC-ETB-WATER-ENERGY-01",
                ETB_WATER_ENERGY,
                "Eq. (1) and the example for a 1000 liter water tank",
            ),
        ],
        "applicability": [
            "Sensible heating of a batch without phase change",
            "Specific heat constant over the temperature step, or its mean value",
        ],
        "limitations": [
            "Heat losses during heating are included only through the efficiency",
            "Boiling, melting and heating a sealed gas at constant volume are not covered",
        ],
        "goldenTests": [
            "test_batch_heating_openstax_example_14_1",
            "test_batch_heating_tank_from_volume_and_fluid",
            "test_batch_heating_time_from_heater_power",
            "test_batch_heating_input_errors",
        ],
    },
    "mechanics.rotational-power.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Rotational power as torque times angular velocity, P = τω, solved for whichever of power, torque and angular speed is not given. Reproduces the propeller-shaft torque of the source's Example 10.19.",
        "sourceLocators": [
            _at(
                "SRC-OPENSTAX-ROTATIONAL-POWER-01",
                OPENSTAX_ROTATION,
                "Eq. 10.31 and Example 10.19",
            ),
        ],
        "applicability": [
            "Torque and angular speed on the same shaft at the same instant",
        ],
        "limitations": [
            "Instantaneous power only; losses between the motor and the load are not included",
        ],
        "goldenTests": [
            "test_rotational_power_any_two_of_three",
            "test_rotational_power_openstax_example_10_19",
            "test_rotational_power_input_errors",
        ],
    },
}
