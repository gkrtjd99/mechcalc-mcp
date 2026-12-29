"""Verification records for the table-backed formulas: ISO 286 fit limits and water and air
properties. Every locator was opened and the values were read from it; where a test checks a
table against a second source or against the standard's own formulas, the method says so."""

from __future__ import annotations

from typing import Any

IS919_1 = "https://law.resource.org/pub/in/bis/S01/is.919.1.1993.pdf"
IS919_2 = "https://law.resource.org/pub/in/bis/S01/is.919.2.1993.pdf"
NIST_WATER = (
    "https://webbook.nist.gov/cgi/fluid.cgi?Action=Load&ID=C7732185&Type=IsoBar&Digits=5"
    "&P=0.101325&THigh=99&TLow=1&TInc=1&RefState=DEF&TUnit=C&PUnit=MPa&DUnit=kg%2Fm3"
    "&HUnit=kJ%2Fkg&WUnit=m%2Fs&VisUnit=Pa*s&STUnit=N%2Fm"
)
ETB_AIR_DENSITY = "https://www.engineeringtoolbox.com/air-density-specific-weight-d_600.html"
ETB_AIR_VISCOSITY = "https://www.engineeringtoolbox.com/air-absolute-kinematic-viscosity-d_601.html"
ETB_AIR_CP = "https://www.engineeringtoolbox.com/air-specific-heat-capacity-d_705.html"

ISO286_1 = "SRC-IS919-1-ISO286-1-01"
ISO286_2 = "SRC-IS919-2-ISO286-2-01"


def _at(source_id: str, url: str, where: str) -> dict[str, str]:
    return {"sourceId": source_id, "locator": f"{url}, {where}"}


RECORDS: dict[str, dict[str, Any]] = {
    "fit.iso286-fit-limits.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Limit deviations from the tabulated ISO 286-1 standard tolerances and fundamental deviations, with the Δ rule for K, M, N up to IT8 and P, R, S up to IT7, and the clearances as differences of the limits. The tables were transcribed from the standard; tests check them against the limit-deviation tables of ISO 286-2 and against the standard's formulas for fundamental deviations.",
        "sourceLocators": [
            _at(ISO286_1, IS919_1, "p. 11 (PDF p. 16), Table 1, standard tolerances"),
            _at(ISO286_1, IS919_1, "pp. 12-13 (PDF pp. 17-18), Table 2, shafts"),
            _at(ISO286_1, IS919_1, "pp. 14-15 (PDF pp. 19-20), Table 3, holes, Δ values"),
            _at(ISO286_1, IS919_1, "p. 20 (PDF p. 25), clause A.4.2, the Δ rule"),
            _at(ISO286_1, IS919_1, "p. 21 (PDF p. 26), Table 9, formulas for cross-checks"),
            _at(ISO286_2, IS919_2, "pp. 13-16 (PDF pp. 18-21), Tables 7-10, holes JS to P"),
            _at(ISO286_2, IS919_2, "p. 30 (PDF p. 35), Table 24, shafts k"),
        ],
        "applicability": [
            "Nominal sizes up to 500 mm, grades IT5 to IT11",
            "Holes D, E, F, G, H, JS, K, M, N, P, R, S and shafts d, e, f, g, h, js, k, m, n, p, r, s",
        ],
        "limitations": [
            "Limits at 20 °C; thermal expansion and form errors are not included",
            "K above IT8 is defined only up to 3 mm, and N above IT8 is not used up to 1 mm",
        ],
        "goldenTests": [
            "test_published_fit_limits_at_50_mm",
            "test_hole_limits_match_iso_286_2",
            "test_tables_agree_with_the_iso_286_formulas",
            "test_delta_rule_matches_published_delta_values",
        ],
    },
    "fluid.water-air-properties.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Linear interpolation in tables of density, dynamic viscosity and isobaric specific heat at atmospheric pressure; the kinematic viscosity is ν = μ/ρ at the same temperature. Water is from the NIST WebBook (IAPWS-95 and the IAPWS 2008 viscosity formulation); dry air from the Engineering ToolBox tables, checked against the ideal gas law and Sutherland's law.",
        "sourceLocators": [
            _at(
                "SRC-NIST-WEBBOOK-WATER-01",
                NIST_WATER,
                "isobaric data at 0.101325 MPa, 1 to 99 °C in 1 K steps; the 0.01 °C row (same isobar) and the 100 °C row (liquid at 0.102 MPa, isotherm) were read the same way",
            ),
            _at(
                "SRC-ETB-AIR-DENSITY-01",
                ETB_AIR_DENSITY,
                "table 'Density and specific weight of air at 1 atmosphere pressure', °C rows",
            ),
            _at(
                "SRC-ETB-AIR-VISCOSITY-01",
                ETB_AIR_VISCOSITY,
                "table of air dynamic and kinematic viscosity at 1 bara, °C rows",
            ),
            _at(
                "SRC-NIST-WEBBOOK-WATER-01",
                NIST_WATER,
                "Cp column of the same rows, 0.01 to 100 °C",
            ),
            _at(
                "SRC-ETB-AIR-CP-01",
                ETB_AIR_CP,
                "table 'Specific heat of air at 1 bar', isobaric specific heat Cp in kJ/kg K, 240 to 500 K rows",
            ),
        ],
        "applicability": [
            "Liquid water at about 1 atm, 0 to 100 °C",
            "Dry air at 1 atm, -25 to 200 °C",
        ],
        "limitations": [
            "Linear interpolation between rows 1 K apart for water and 5 to 25 K apart for air; the error against the source is well under 1 %",
            "Air density scales with absolute pressure (ideal gas); humidity and other pressures are not covered",
        ],
        "goldenTests": [
            "test_water_rows_and_interpolation",
            "test_air_rows_match_ideal_gas_and_sutherland",
            "test_properties_chain_into_reynolds",
            "test_water_air_specific_heat_rows",
        ],
    },
}


def sources(formula_id: str) -> list[str]:
    """The source ids a record cites, in order and without repeats."""
    return list(dict.fromkeys(s["sourceId"] for s in RECORDS[formula_id]["sourceLocators"]))
