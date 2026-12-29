"""Verification record for the linear tolerance stack-up (worst case, RSS and statistical)."""

from __future__ import annotations

from typing import Any

from .verification_machining import MH, MH_TITLE

RECORDS: dict[str, dict[str, Any]] = {
    "fit.tolerance-stack-up.v1": {
        "status": "golden_tested",
        "level": "sizing",
        "method": "Each dimension modelled by its mean μ = (Max + Min)/2 and total tolerance t = Max − Min; the assembly mean is the signed sum of the means, the worst-case tolerance the sum of the tolerances and the RSS tolerance the root sum of their squares, with limits μA ± tA/2; the statistical method sums the signed process means and takes σA = √Σσi², with limits μA ± z·σA (z = 2.5758 for 99 %). Reproduces all three of the handbook's results for the chain A = B + C + D − E − F − G: worst case 0.1588 ± 0.0134 (0.1454 to 0.1722), RSS 0.152299 to 0.165301 and statistical μA 0.159508, σA 0.001879, 0.154668 to 0.164348.",
        "sourceLocators": [
            {
                "sourceId": MH,
                "locator": f"{MH_TITLE}, 'Tolerance Analysis and Assignment', Eqs. (1) to (8), Figs. 5 and 6 and the worst-case, RSS and statistical examples, printed pp. 685-687 (PDF pp. 699-701)",
            },
        ],
        "applicability": [
            "One-dimensional chains of up to eight independent dimensions that add or subtract",
        ],
        "limitations": [
            "Geometric tolerances must be turned into equivalent ± dimensions first; angular and nonlinear chains are not covered",
            "RSS and the statistical method assume independent, centred (RSS) or normally distributed (statistical) dimensions",
        ],
        "goldenTests": [
            "test_stack_up_handbook_worst_case_and_rss",
            "test_stack_up_handbook_statistical",
            "test_stack_up_asymmetric_deviations_and_requirement",
            "test_stack_up_input_errors",
        ],
    },
}
