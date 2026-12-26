"""The chat app checks its formula reference links against this fixture; keep it current."""

import importlib
import json
from pathlib import Path

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "formula-source-locators.json"


def test_source_locator_fixture_matches_the_formula_verification_records() -> None:
    importlib.import_module("mechcalc.kernel.formulas.index")
    registry = importlib.import_module("mechcalc.kernel.core.registry")
    data = importlib.import_module("mechcalc.kernel.data.formula_verification")
    current = {}
    for formula in registry.list_formulas():
        locators = data.get_formula_verification(formula["id"]).get("sourceLocators") or []
        if locators:
            current[formula["id"]] = [
                {"sourceId": item["sourceId"], "locator": item["locator"]} for item in locators
            ]
    assert current == json.loads(FIXTURE.read_text(encoding="utf-8"))
