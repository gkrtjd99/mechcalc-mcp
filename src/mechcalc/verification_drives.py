"""Verification records for drive sizing from the motor or pump side: pump power, gearbox output
and the inertia ratio. Every locator was opened and the equations checked against it."""

from __future__ import annotations

from typing import Any

ETB_PUMP = "https://www.engineeringtoolbox.com/pumps-power-d_505.html"
LIBRE_WATER = "https://workforce.libretexts.org/Bookshelves/Water_Systems_Technology/Water_131%3A_Advanced_Water_Mathematics_(Alvord)/10%3A_Horsepower_and_Efficiency/10.01%3A_The_Power_of_Water"
ETB_GEAR = "https://www.engineeringtoolbox.com/gear-output-torque-speed-horsepower-d_1691.html"
MCT_INERTIA = (
    "https://www.motioncontroltips.com/how-do-i-determine-what-gear-ratio-i-need-for-servo-system/"
)


def _at(source_id: str, url: str, where: str) -> dict[str, str]:
    return {"sourceId": source_id, "locator": f"{url}, {where}"}


RECORDS: dict[str, dict[str, Any]] = {
    "fluid.pump-power.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Hydraulic power q·ρ·g·h, or q·p with the differential pressure, and shaft power as the hydraulic power over the pump efficiency; motor input as the shaft (brake) power over the motor efficiency. Reproduces the 0.027 kW of the first source's SI example and the 158 hp motor input of the second source's Example 10.1.",
        "sourceLocators": [
            _at("SRC-ETB-PUMP-POWER-01", ETB_PUMP, "Eqs. (1) and (3) and the SI example"),
            _at(
                "SRC-LIBRETEXTS-WATER-HP-01",
                LIBRE_WATER,
                "water, brake and motor horsepower; Example 10.1",
            ),
        ],
        "applicability": [
            "Steady flow of an incompressible liquid",
            "Pump and motor efficiencies at the duty point",
        ],
        "limitations": [
            "Head losses in the piping must be included in the head by the user",
            "Motor rating margins and part-load efficiency are not applied",
        ],
        "goldenTests": [
            "test_pump_power_from_head",
            "test_pump_power_from_pressure_rise",
            "test_pump_power_libretexts_example_10_1",
            "test_pump_power_input_errors",
            "test_pump_pressure_rise_in_metres_of_water",
            "test_pump_power_density_from_the_water_table",
        ],
    },
    "gearbox.output-from-motor.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Output torque as input torque times the transmission ratio and the gear efficiency, output speed as input speed over the ratio; output power is their product.",
        "sourceLocators": [
            _at("SRC-ETB-GEAR-REDUCING-01", ETB_GEAR, "Eqs. (1) and (2)"),
        ],
        "applicability": [
            "Steady running with the motor driving through the gearbox",
            "Efficiency known for the load and gearbox type",
        ],
        "limitations": [
            "Gearbox rated and peak torque and maximum input speed are not checked",
            "Overhauling (back-driven) loads need the reverse efficiency",
        ],
        "goldenTests": [
            "test_gearbox_output_from_motor",
            "test_gearbox_output_needs_efficiency_for_torque",
        ],
    },
    "servo.inertia-ratio.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "The inertia ratio is the load inertia divided by the motor inertia, with the load inertia reduced by the square of the gear ratio when a gearbox is added.",
        "sourceLocators": [
            _at(
                "SRC-MCT-INERTIA-RATIO-01",
                MCT_INERTIA,
                "sections 'Why inertia ratio is important' and 'How the gear ratio affects the inertia ratio'",
            ),
        ],
        "applicability": [
            "Rigid transmission with a constant ratio",
            "Load inertia given on the load side of the reduction",
        ],
        "limitations": [
            "The allowable ratio is set by the motor and drive manufacturer",
            "Compliance and backlash are not considered",
        ],
        "goldenTests": [
            "test_reflected_inertia_without_rotor",
            "test_inertia_ratio_with_rotor",
            "test_inertia_ratio_through_a_reduction",
            "test_inertia_ratio_direct_drive",
        ],
    },
}
