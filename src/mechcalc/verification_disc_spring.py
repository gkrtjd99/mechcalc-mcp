"""Verification record for the disc (Belleville) spring: force, stresses, stacking and life."""

from __future__ import annotations

from typing import Any

from .verification_machining import MH, MH_TITLE

RECORDS: dict[str, dict[str, Any]] = {
    "spring.disc-spring.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Almen-László force of one disc with the handbook's effective outside diameter, F = 4E·K4²·s/((1 − μ²)·K1·Da²)·[K4²·(h − s/2)·(h − s)·t + t³] (Eqs. 10 and 12), Da = D − 2t·(sin α + (1/6)·cos α) with α = atan(2h/(D − d)) (Eq. 9), K1 from δ = D/d (Eq. 11, with the nominal D, not Da), the stresses at points 0 to 3 (Eqs. 14 to 17, with Da), K2 and K3 (Eqs. 18 and 19), K4 for discs with contact flats (Eq. 13, with the reduced thickness t′ and h′ = H − t′), series and parallel stacking (Eqs. 1 to 3) and the fatigue life of the three groups (Eqs. 20 to 22) at the point where σmax − 0.5·σmin is larger. Reproduces Example 1 (80-41-4, h 2.2 mm, six in series, s 0.9 and 1.32 mm): α 6.4°, Da 77.78 mm, K1 0.6841, K2 1.2086, K3 1.3589, F 14396 and 20051 N (book 14390 and 20050), σ0 −1103, σ2 654 and 1032, σ3 815 and 1149 N/mm², life 1.32·10⁶ cycles. Using Da inside K1 does not reproduce it. Example 2 (Group 3 with flats, 200-102-14, t′ 13.1) is reproduced to within 0.5 % only with the nominal D in place of Da (DIN 2092 and the catalogs use D); the 'nominal' force diameter is offered for that. Eq. 17 is printed with a closing bracket before + K3·t; the example's bracket, around both terms, is used. Point 1 is printed without the minus sign that the text gives to the compressive points 0 and 1; it is reported as compressive.",
        "sourceLocators": [
            {
                "sourceId": MH,
                "locator": f"{MH_TITLE}, 'Disc Springs', 'Disc Spring Stacking' Eqs. (1) to (3), 'Disc Spring Forces and Stresses' Eqs. (4) to (19), 'Disc Spring Fatigue Life' Eqs. (20) to (25), printed pp. 345-357 (PDF pp. 359-371), Examples 1 and 2",
            },
        ],
        "applicability": [
            "Steel disc springs with D/d about 1.3 to 2.5 and h/t up to about 1.5, deflected elastically up to flat",
            "Stacks of identical discs in series, in parallel or in series of parallel sets",
        ],
        "limitations": [
            "Friction between discs in parallel and against guides is not included; it raises the loading force and lowers the unloading force",
            "Stacks with h/t above about 1.3 deflect unequally; the per-disc deflection is then not uniform",
            "The life equations fit the handbook's diagrams for 10⁴ to 2·10⁶ cycles",
        ],
        "goldenTests": [
            "test_disc_spring_handbook_example_1",
            "test_disc_spring_contact_flats_example_2",
            "test_disc_spring_stacking_and_units",
            "test_disc_spring_input_errors",
        ],
    },
}
