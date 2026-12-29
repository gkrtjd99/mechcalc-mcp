"""Verification records for springs beyond the rate, and interference fits and tolerances. Every
locator was opened and checked; where a result is derived from a published one rather than
printed in it, the method says so."""

from __future__ import annotations

from typing import Any

SH10 = "https://www.philadelphia.edu.jo/academics/mgogazeh/uploads/DESIGN%202%20CH10.pdf"
T316 = "https://highered.mheducation.com/sites/dl/free/0071311130/365764/Ch03_Section16_Press_and_Shrink_Fits.pdf"
PITT = "https://jinliuchao.github.io//files/Course_Materials/Undergraduate_Course/MEMS1029/HW02_Solution.pdf"
ETB = "https://engineeringtoolbox.com/assembly-shrink-fits-d_951.html"
MDPI = "https://www.mdpi.com/2075-1702/13/9/776"
IS919 = "https://law.resource.org/pub/in/bis/S01/is.919.1.1993.pdf"

SLIDES = "SRC-SHIGLEY9-CH10-SLIDES-01"


def _at(source_id: str, url: str, where: str) -> dict[str, str]:
    return {"sourceId": source_id, "locator": f"{url}, {where}"}


RECORDS: dict[str, dict[str, Any]] = {
    "spring.wire-strength.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Minimum tensile strength of spring wire from the log-log fit Sut = A/d^m with the SI constants of the source's table, and the allowable or yield stresses as the tabulated fractions of Sut. Reproduces the tensile strengths of the source's worked examples to within the rounding of the SI constants.",
        "sourceLocators": [
            _at(SLIDES, SH10, "PDF p. 18, Eq. 10-14 and Table 10-4"),
            _at(SLIDES, SH10, "PDF p. 21, Table 10-6"),
            _at(SLIDES, SH10, "PDF p. 54, Eq. 10-30"),
            _at(SLIDES, SH10, "PDF p. 79, Table 10-7"),
            _at(SLIDES, SH10, "PDF p. 103, Eq. 10-57"),
            _at(
                SLIDES,
                SH10,
                "PDF p. 23, Example 10-1; p. 58, Example 10-4; p. 83, Example 10-6; p. 108, Example 10-8",
            ),
        ],
        "applicability": [
            "Round spring wire of the listed materials within the tabulated diameter ranges",
            "Static allowable stresses for springs with set not removed",
        ],
        "limitations": [
            "Sut is a minimum-strength estimate; supplier certificates take precedence",
            "The allowable fractions are for static service; fatigue needs spring.compression-fatigue.v1",
        ],
        "goldenTests": ["test_wire_strength_matches_shigley_examples"],
    },
    "spring.compression-static-design.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Bergsträsser-corrected shear stress (or Wahl-corrected, Eq. 10-4, when chosen), rate from d⁴G/(8D³Na), and active coils, solid length and pitch from the end-type table. The free length defaults to the solid-safe length Ls + Fsy/k. Reproduces the source's worked example.",
        "sourceLocators": [
            _at(SLIDES, SH10, "PDF p. 6, Eqs. 10-1 and 10-2"),
            _at(SLIDES, SH10, "PDF p. 7, Eqs. 10-4, 10-5 and 10-7"),
            _at(SLIDES, SH10, "PDF p. 8, Eq. 10-9"),
            _at(SLIDES, SH10, "PDF p. 10, Table 10-1"),
            _at(SLIDES, SH10, "PDF p. 28, Eq. 10-17; p. 29, Eqs. 10-18 to 10-21"),
            _at(SLIDES, SH10, "PDF pp. 22-26, Example 10-1"),
        ],
        "applicability": [
            "Round-wire helical compression spring under static load",
            "Spring index well above 1, typically 4 to 12",
        ],
        "limitations": [
            "Buckling, surge and fatigue are checked by separate formulas",
            "The solid length is nominal; real solid height depends on end grinding and coil tolerances",
        ],
        "goldenTests": [
            "test_compression_static_shigley_example_10_1",
            "test_compression_static_wahl_factor",
            "test_compression_static_active_coils_direct",
            "test_compression_spring_stress_without_rate_inputs",
            "test_parallel_compression_springs_share_the_load",
        ],
    },
    "spring.compression-buckling.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Critical deflection from the effective slenderness αL0/D and the elastic constants C1' and C2'; absolute stability when C2'/λ² exceeds 1, written as a free-length limit. Checked by hand and against the source's free-length limit for steel in Example 10-1.",
        "sourceLocators": [
            _at(SLIDES, SH10, "PDF p. 12, Eqs. 10-10 and 10-11"),
            _at(SLIDES, SH10, "PDF p. 13, Table 10-2"),
            _at(SLIDES, SH10, "PDF p. 14, Eqs. 10-12 and 10-13"),
            _at(SLIDES, SH10, "PDF p. 26, Example 10-1 (g)"),
        ],
        "applicability": ["Round-wire helical compression spring with the tabulated end supports"],
        "limitations": [
            "The end-condition constant depends on how well the ends are ground and seated",
            "A guide rod or tube changes the behaviour and is not modelled",
        ],
        "goldenTests": ["test_buckling_limits_and_critical_deflection"],
    },
    "spring.surge-frequency.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Fundamental surge frequency of a helical spring from the wave equation, ½√(k/m) between two plates and ¼√(k/m) with one end free, with m the mass of the active coils. Reproduces the source's worked example.",
        "sourceLocators": [
            _at(SLIDES, SH10, "PDF p. 49, Eqs. 10-25 and 10-26"),
            _at(SLIDES, SH10, "PDF p. 50, Eq. 10-27"),
            _at(SLIDES, SH10, "PDF p. 62, Example 10-4 (d)"),
        ],
        "applicability": ["Helical compression or extension spring with uniform pitch"],
        "limitations": [
            "Inactive end coils and attached masses are not included",
            "The 15 to 20 times rule is guidance, not a guarantee against resonance",
        ],
        "goldenTests": [
            "test_surge_frequency_shigley_example_10_4",
            "test_speed_outputs_are_left_out_without_a_speed",
        ],
    },
    "spring.compression-fatigue.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Alternating and mean shear stresses with the Bergsträsser factor; Zimmerli's endurance components for unpeened or peened spring steel, Ssu = 0.67·Sut, and the Gerber, Goodman or Sines criterion on a radial load line. Reproduces all three safety factors of the source's worked example.",
        "sourceLocators": [
            _at(SLIDES, SH10, "PDF p. 51, Eqs. 10-28 and 10-29"),
            _at(SLIDES, SH10, "PDF p. 54, Eq. 10-30"),
            _at(SLIDES, SH10, "PDF p. 55, Eqs. 10-31 to 10-33"),
            _at(SLIDES, SH10, "PDF pp. 56-61, Example 10-4 (a) to (c)"),
        ],
        "applicability": [
            "Steel helical compression springs with wire under 10 mm",
            "Infinite life with a constant load ratio",
        ],
        "limitations": [
            "Zimmerli data do not apply to non-ferrous wire or to wire of 10 mm and over",
            "Surge, buckling and temperature effects are not included",
        ],
        "goldenTests": [
            "test_spring_fatigue_stresses_without_strength",
            "test_spring_fatigue_with_strength",
            "test_compression_fatigue_shigley_example_10_4",
            "test_parallel_springs_in_rate_fatigue_extension_and_wahl",
        ],
    },
    "spring.extension-design.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Close-wound extension spring: rate with Na = Nb + G/E, free length inside the hooks, uncorrected initial stress against the preferred range, Bergsträsser body stress, and the hook stresses in bending at A and torsion at B with their curvature factors. Reproduces the source's worked example.",
        "sourceLocators": [
            _at(SLIDES, SH10, "PDF p. 73, Eqs. 10-34 and 10-35"),
            _at(SLIDES, SH10, "PDF p. 74, Eqs. 10-36 and 10-37"),
            _at(SLIDES, SH10, "PDF p. 76, Eq. 10-38; p. 77, Eqs. 10-39 and 10-40"),
            _at(SLIDES, SH10, "PDF p. 78, Eq. 10-41; p. 79, Table 10-7"),
            _at(SLIDES, SH10, "PDF pp. 80-85, Example 10-6"),
        ],
        "applicability": ["Close-wound round-wire extension spring with full-loop machine hooks"],
        "limitations": [
            "Other hook shapes need their own stress factors",
            "Static load only; fatigue of the hooks is not checked",
        ],
        "goldenTests": [
            "test_extension_spring_rate_without_loads",
            "test_extension_spring_with_loads",
            "test_extension_spring_shigley_example_10_6",
            "test_extension_spring_without_hooks_or_strength",
        ],
    },
    "spring.torsion-design.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Helical torsion spring: inner-fibre bending stress with Ki, equivalent active turns including straight ends, rate d⁴E/(10.8·D·Na) per turn (the 10.8 includes coil friction), and the loaded coil diameter and pin clearance. Reproduces the source's worked example.",
        "sourceLocators": [
            _at(SLIDES, SH10, "PDF p. 94, Eqs. 10-43 and 10-44"),
            _at(SLIDES, SH10, "PDF p. 99, Eq. 10-48"),
            _at(SLIDES, SH10, "PDF p. 100, Eqs. 10-50 to 10-52"),
            _at(SLIDES, SH10, "PDF p. 101, Eqs. 10-53 and 10-54; p. 102, Eq. 10-55"),
            _at(SLIDES, SH10, "PDF pp. 107-111, Example 10-8"),
        ],
        "applicability": [
            "Round-wire helical torsion spring loaded in the direction that winds the coils tighter",
            "Static moment",
        ],
        "limitations": [
            "Loading that unwinds the coils changes the stress factor and the diameter change",
            "Fatigue of torsion springs is not included",
        ],
        "goldenTests": [
            "test_torsion_spring_rate_without_moment",
            "test_torsion_spring_with_moment",
            "test_torsion_spring_shigley_example_10_8",
            "test_torsion_spring_without_yield_strength",
        ],
    },
    "fit.interference-pressure.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Lamé thick-cylinder press fit for different hub and shaft materials and a solid or hollow shaft: contact pressure from the radial interference and the member constants Ko and Ki, bore stresses, and the axial force and torque that friction can hold. Reproduces the source tutorial's example and both parts of the course solution.",
        "sourceLocators": [
            _at("SRC-SHIGLEY-TUT-3-16-01", T316, "pp. 2-3, Eqs. T-1, T-2 and modified Eq. 3-56"),
            _at("SRC-SHIGLEY-TUT-3-16-01", T316, "pp. 4-6, Example T3.16.1"),
            _at(
                "SRC-PITT-MEMS1029-HW02-01",
                PITT,
                "pp. 1-2, contact pressure, hub stress and torque capacity",
            ),
            _at(
                "SRC-PITT-MEMS1029-HW02-01",
                PITT,
                "pp. 4-5, contact pressure, hub stresses and friction force",
            ),
        ],
        "applicability": [
            "Hub and shaft of equal length, linear elastic, plane stress",
            "Interference small compared with the diameter",
        ],
        "limitations": [
            "Pressure and stress rise at the hub ends when the shaft is longer than the hub; apply a stress-concentration factor there",
            "Surface smoothing, centrifugal loosening and temperature differences in service are not included",
        ],
        "goldenTests": [
            "test_interference_fit_shigley_tutorial",
            "test_interference_fit_course_solution_mixed_materials",
            "test_interference_fit_course_solution_si",
            "test_optional_target_time_and_fit_capacity",
        ],
    },
    "fit.shrink-assembly-temperature.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Linear thermal expansion: the hub bore must grow by the maximum interference plus a joining clearance, less any contraction of a cooled shaft. Reproduces the source paper's shrink-fit example; its printed equation pairs the hub coefficient with the shaft temperature, but its numbers only come out with each coefficient paired with its own part's temperature, as here.",
        "sourceLocators": [
            _at("SRC-ETB-SHRINK-FITS-01", ETB, "Eqs. 1 and 2"),
            _at("SRC-MDPI-MACHINES-13-776-01", MDPI, "Section 4.1.2, Eqs. 4 and 5"),
        ],
        "applicability": [
            "Cylindrical shrink fit assembled by heating the hub, optionally with a cooled shaft"
        ],
        "limitations": [
            "Constant expansion coefficients; over large temperature ranges use mean coefficients",
            "Tempering limits of the hub material and heat loss during transfer are not checked",
        ],
        "goldenTests": [
            "test_shrink_temperature_reproduces_mdpi_example",
            "test_shrink_fit_clearance_in_millimetres",
        ],
    },
    "fit.iso286-standard-tolerance.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Standard tolerance factor i = 0.45∛D + 0.001D (up to 500 mm) or I = 0.004D + 2.1 (500 to 3150 mm) at the geometric mean of the main size step, times the grade multiplier. Checked against the standard's own tolerance table, which rounds these values.",
        "sourceLocators": [
            _at(
                "SRC-IS919-1-ISO286-1-01",
                IS919,
                "pp. 17-18 (PDF pp. 22-23), clause A.2 and Table 4",
            ),
            _at("SRC-IS919-1-ISO286-1-01", IS919, "p. 18 (PDF p. 23), clause A.3.2.2"),
            _at(
                "SRC-IS919-1-ISO286-1-01",
                IS919,
                "p. 19 (PDF p. 24), clause A.3.3 and Tables 7 and 8",
            ),
            _at("SRC-IS919-1-ISO286-1-01", IS919, "p. 11 (PDF p. 16), Table 1"),
        ],
        "applicability": ["Nominal sizes up to 3150 mm, grades IT5 to IT18"],
        "limitations": [
            "Calculated values are not rounded; the tabulated values of ISO 286-1 are definitive",
            "IT01 to IT4 and fundamental deviations are not covered",
        ],
        "goldenTests": ["test_iso286_matches_table_1"],
    },
}
