"""Verification records for the bolt tightening torque from friction coefficients (VDI 2230
form) and the S–N line of a welded detail category (EN 1993-1-9, IIW). Every locator was
opened and the equations and the reference values checked against it."""

from __future__ import annotations

from typing import Any

HS_ANHALT_VDI2230 = (
    "https://www.hs-anhalt.de/fileadmin/Dateien/FB6/personen/voigt_st/Lehrunterlagen/01_ME/"
    "04_Schraubenverbindungen_VDI_2230.pdf"
)
BOLTSCIENCE_TORQUE = "https://www.boltscience.com/pages/torque2.htm"
ISO_4762_PREVIEW = (
    "https://cdn.standards.iteh.ai/samples/34460/06335046afaf46fb8e84d91a3eda001d/ISO-4762-2004.pdf"
)
FASTENERS_EU_4762 = "https://www.fasteners.eu/standards/ISO/4762/"
ISO_4017_PREVIEW = (
    "https://cdn.standards.iteh.ai/samples/72585/1179998ddd594550a909d6e13c416f3e/ISO-4017-2022.pdf"
)
IS_1821_ISO_273 = "https://law.resource.org/pub/in/bis/S01/is.1821.1987.pdf"
EN_1993_1_9 = "https://www.phd.eng.br/wp-content/uploads/2015/12/en.1993.1.9.2005.pdf"
IIW_2008 = "https://svv.cz/files/IIW182307FatigueRecomm20121017.pdf"


def _at(source_id: str, url: str, where: str) -> dict[str, str]:
    return {"sourceId": source_id, "locator": f"{url}, {where}"}


RECORDS: dict[str, dict[str, Any]] = {
    "joint.tightening-torque-friction.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Tightening torque as the thread torque plus the head or nut bearing friction torque, M_A = F_M·(0.16·P + 0.58·d2·μG + D_Km/2·μK), with D_Km = (d_w + D_Ki)/2, as given in the first source together with its unrounded form F_M·(d2/2·(P/(π·d2) + 1.155·μG) + D_Km/2·μK); the preload from a torque is the same relation solved for F_M. With the unrounded coefficients (P/2π and d2/(2·cos 30°)) the M12 x 1.75 example of the second source is reproduced: 12.007 N·m to stretch the bolt, 32.447 N·m thread friction, 38.283 N·m bearing friction and 82.737 N·m in all at a preload of 43111 N, and back. No published example with the rounded 0.16 and 0.58 was opened; that form is checked by hand. Bearing diameters d_w are the minimum values of ISO 4762:2004 Table 1 (M3 to M12, the M14 to M36 values from the fasteners.eu table, which matches the ISO preview for M3 to M12) and ISO 4017:2022 Tables 1 to 3; clearance holes are ISO 273 as printed in IS 1821:1987.",
        "sourceLocators": [
            _at(
                "SRC-HSANHALT-VDI2230-01",
                HS_ANHALT_VDI2230,
                "section 4.1 'Anziehdrehmoment', slides 64-65 (M_G, M_R, D_Km and M_A)",
            ),
            _at(
                "SRC-BOLTSCIENCE-TORQUE-01",
                BOLTSCIENCE_TORQUE,
                "'TORQUE Example Calculation: Metric', M12 x 1.75 grade 8.8 input and output data",
            ),
            _at(
                "SRC-ISO4762-PREVIEW-01",
                ISO_4762_PREVIEW,
                "Table 1 'Dimensions', row dw min (M1,6 to M12)",
            ),
            _at(
                "SRC-FASTENERSEU-ISO4762-01",
                FASTENERS_EU_4762,
                "table 'Table according to ISO 4762', row dw min (M1,6 to M64)",
            ),
            _at(
                "SRC-ISO4017-PREVIEW-01",
                ISO_4017_PREVIEW,
                "Tables 1 and 2 (product grade A, M1,6 to M24) and Table 3 (product grade B, M16 to M36), row dw min",
            ),
            _at(
                "SRC-IS1821-ISO273-01",
                IS_1821_ISO_273,
                "clause 2 'Dimensions', table of clearance holes dh, fine, medium and coarse series (identical with ISO 273-1979)",
            ),
        ],
        "applicability": [
            "Metric 60° threads tightened by torque, with the preload in the elastic range",
            "Friction coefficients for the thread and the bearing face known or assumed for the surface and lubrication",
        ],
        "limitations": [
            "The scatter of the friction coefficients, and so of the preload at a set torque, is not included (no tightening factor αA)",
            "The bolt stress under preload and torsion, the joint stiffness and the bearing pressure are not checked",
            "Prevailing torque of locking elements is not included",
        ],
        "goldenTests": [
            "test_tightening_torque_boltscience_m12_example",
            "test_preload_from_torque_boltscience_m12_example",
            "test_tightening_torque_rounded_vdi_coefficients",
            "test_tightening_torque_bearing_diameter_from_tables",
            "test_tightening_torque_input_errors",
        ],
    },
    "fatigue.sn-detail-category.v1": {
        "status": "source_verified",
        "level": "sizing",
        "method": "Power-law S–N line through the reference stress range at the reference life, N = N_ref·(Δσ_ref/Δσ)^m, solved for the life at a stress range or for the stress range at a life. The EN 1993-1-9 curves follow its clause 7.1: m = 3 up to 5·10⁶ cycles, the constant amplitude fatigue limit Δσ_D = (2/5)^(1/3)·Δσ_C = 0.737·Δσ_C, m = 5 from 5·10⁶ to 10⁸ cycles for spectra and the cut-off Δσ_L = (5/100)^(1/5)·Δσ_D = 0.549·Δσ_D; for shear m = 5 to 10⁸ cycles and Δτ_L = 0.457·Δτ_C. The IIW curve has m = 3 to the knee at 10⁷ cycles, then m = 22 for constant and m = 5 for variable amplitude. Reproduces the FAT 71 row of IIW Table {4.3}-2 (41.5 MPa at the knee, C = 7.158·10¹¹ for m = 3, 1.236·10¹⁵ for m = 5 and 3.954·10⁴² for m = 22 to the table's rounding) and the factors 0.737, 0.549 and 0.457 of EN 1993-1-9.",
        "sourceLocators": [
            _at(
                "SRC-EN1993-1-9-01",
                EN_1993_1_9,
                "clause 7.1(2) and (3), equations for ΔσD, ΔσL and ΔτL, Figures 7.1 and 7.2 (printed pp. 14-16)",
            ),
            _at(
                "SRC-IIW-FATIGUE-2008-01",
                IIW_2008,
                "section 3.2 'Fatigue resistance of classified structural details' (S-N curve slopes and knee points) and Table {4.3}-2 'FAT data, stress at knee point of S-N curve, constants of S-N curves'",
            ),
        ],
        "applicability": [
            "Welded steel details and steel members rated by a detail category (FAT, Δσ_C) at 2·10⁶ cycles",
            "Any part whose S–N data follow a straight log–log line through a known point, with the single-slope curve",
        ],
        "limitations": [
            "The detail category, the stress range at the detail and the partial factors γFf and γMf come from the user",
            "A stress spectrum must first be reduced to an equivalent range or summed with Palmgren–Miner",
            "Lives below about 10⁴ cycles are outside the curves of both documents",
        ],
        "goldenTests": [
            "test_sn_detail_iiw_fat71_table_values",
            "test_sn_detail_en1993_fat71_limits",
            "test_sn_detail_single_slope_and_inverse",
            "test_sn_detail_en1993_segments",
            "test_sn_detail_input_errors",
        ],
    },
}
