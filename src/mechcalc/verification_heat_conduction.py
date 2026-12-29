"""Verification records for steady conduction through plane, composite and cylindrical walls,
the overall heat transmission Q = U·A·ΔT and the log-mean temperature difference of a heat
exchanger. The equations and worked examples were checked in Hicks's handbook."""

from __future__ import annotations

from typing import Any

HICKS = "T. G. Hicks, Handbook of Mechanical Engineering Calculations, 2nd ed., McGraw-Hill, 2006"
HICKS_ID = "SRC-HICKS-MEC-2006-01"


def _at(where: str) -> dict[str, str]:
    return {"sourceId": HICKS_ID, "locator": f"{HICKS}, {where}"}


RECORDS: dict[str, dict[str, Any]] = {
    "fluid.wall-conduction.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Thermal resistances in series: a film 1/(h·A) on each side, t/(k·A) per plane layer and ln(r_out/r_in)/(2π·k·L) per cylindrical layer; Q = ΔT/ΣR and each interface temperature from the running sum of Q·R. Reproduces the insulated pipe of Hicks's steam-tracing example (4 in bore, 1.5 in of insulation with k = 0.033 Btu/(h·ft·°F), outside film 4.0 Btu/(h·ft²·°F), 342 °F inside and 20 °F air): 113.6 Btu/h per foot against the printed 113 and an outside surface at 35.5 °F against the printed 35 °F, which the book rounds from its intermediate values. The plane and composite walls have no worked example in the book and are checked by hand.",
        "sourceLocators": [
            _at(
                "section 'Designing heat-transfer surfaces for external steam tracing of pipelines', pp. 11.62-11.65 (cylindrical conduction 2πk(tp - ts)/ln(do/di) equal to the outside film loss)"
            ),
            _at(
                "section 'Building or structure heat-loss determination', pp. 16.53-16.54 (HL = U·A·Δt)"
            ),
        ],
        "applicability": [
            "Steady one-dimensional conduction through up to four layers in series",
            "Plane walls of a known area and long cylinders (pipes, insulated tubes)",
        ],
        "limitations": [
            "Contact resistance between layers, fouling and radiation are not included unless taken into a film coefficient",
            "Edge and end losses, heat generation in the wall and temperature-dependent conductivity are not modelled",
        ],
        "goldenTests": [
            "test_wall_conduction_insulated_pipe_book_example",
            "test_wall_conduction_plane_and_composite_by_hand",
            "test_wall_conduction_units_and_direction",
            "test_wall_conduction_input_errors",
        ],
    },
    "fluid.overall-heat-transfer.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Heat flow through a surface from its overall coefficient, Q = U·A·ΔT. Reproduces the 29,200 Btu/h of Hicks's double-glass window example (U = 0.45 Btu/(h·ft²·°F), 928 ft², 70 °F).",
        "sourceLocators": [
            _at(
                "section 'Building or structure heat-loss determination', pp. 16.53-16.54 (HL = U·A·Δt)"
            ),
        ],
        "applicability": ["Steady heat flow with a known overall coefficient U"],
        "limitations": [
            "U must already include the films, layers and fouling of the surface",
        ],
        "goldenTests": [
            "test_overall_heat_transfer_window_book_example",
            "test_overall_heat_transfer_from_temperatures_and_errors",
        ],
    },
    "fluid.heat-exchanger-lmtd.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Log-mean temperature difference (G - L)/ln(G/L) of the greater and lesser terminal differences, taken across the same end for parallel flow and across opposite ends for counterflow, times a multipass correction factor F; area A = Q/(U·F·LMTD). Reproduces Hicks's parallel-flow oil heater (steam at 382 °F, oil 60 to 120 °F, U = 25, 1,350,000 Btu/h: LMTD 291 °F, printed rounded as 290, and 185.6 ft² against the printed 186.4 ft² from the rounded LMTD) and the counterflow example (150 and 70 °F terminal differences: 105 °F, P = 0.65, R = 0.385, and 94.5 °F with F = 0.90).",
        "sourceLocators": [
            _at(
                "section 'Shell-and-tube heat exchanger size', pp. 11.4-11.6 (Q = w·c·Δt, LMTD, A = Q/(U·LMTD))"
            ),
            _at(
                "section 'Heat-exchanger actual temperature difference', pp. 11.6-11.7 (P, R and the correction factor F)"
            ),
        ],
        "applicability": [
            "Two-stream heat exchangers with constant U and constant specific heats",
            "Single-pass parallel flow or counterflow; other arrangements with a correction factor F",
        ],
        "limitations": [
            "F for multipass and crossflow exchangers is read from a chart and must be given",
            "Partial condensation or evaporation on one side makes the LMTD inexact",
        ],
        "goldenTests": [
            "test_lmtd_parallel_flow_heater_book_example",
            "test_lmtd_counterflow_with_correction_book_example",
            "test_lmtd_input_errors",
        ],
    },
}
