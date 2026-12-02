"""Milestone I9 docs checklist (Vol I ch03 sec:imp:docs), the items with a checkable statement: 1 (README cites ICF
by catalogue data, no year; C-09), 3 (README runs the tests with pytest, not the shell loop), 10 (README points to
the oxidation repo's thermal_history.json as the coupling) and 7 (CHANGELOG.md, CITATION.cff present, no personal
name in the citation). The other items are accepted by review (specs/I9_export.md Implementation)."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")


def test_readme_has_no_icf_year_and_uses_pytest():
    for line in README.splitlines():
        if "Integrated Circuit Fabrication" in line or "Plummer" in line or "ICF" in line:
            assert not re.search(r"\b(19|20)\d\d\b", line), line
    refs = README.split("## References", 1)[1]
    first = refs.split("\n2.", 1)[0]
    assert not re.search(r"\b(19|20)\d\d\b", first)
    assert "pytest -q" in README
    assert "for f in" not in README


def test_readme_names_the_file_contract():
    assert "thermal_history.json" in README and "structure.h5" in README
    assert "share sources and constants but not code" not in README


def test_changelog_and_citation():
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert "## [Unreleased]" in changelog and "Keep a Changelog" in changelog
    for m in ("I1", "I2", "I3", "I4", "I5", "I6", "I7", "I8", "I9"):
        assert m in changelog
    cff = (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert "cff-version:" in cff
    assert 'name: "Ion-Implantation-TED-Simulator contributors"' in cff
    assert "given-names" not in cff and "family-names" not in cff
