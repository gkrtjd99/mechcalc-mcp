"""The committed formula reference must match what the catalog generates."""

from pathlib import Path

from mechcalc import docs, engine

DOCS = Path(__file__).resolve().parent.parent / "docs" / "formulas"


def test_reference_is_current():
    pages = docs.pages()
    on_disk = {p.relative_to(DOCS).as_posix() for p in DOCS.rglob("*.md")}
    assert on_disk == set(pages), "run: uv run python -m mechcalc.docs"
    for name, text in pages.items():
        assert (DOCS / name).read_text(encoding="utf-8") == text, (
            f"{name} is stale; run: uv run python -m mechcalc.docs"
        )


def test_every_runnable_formula_is_documented():
    text = "".join(docs.pages().values())
    for formula in engine.formulas():
        if engine.is_runnable(formula):
            assert f"`{formula['id']}`" in text


def test_korean_pages_have_no_untranslated_text():
    assert docs.untranslated() == [], "add these to src/mechcalc/docs_ko.json"
