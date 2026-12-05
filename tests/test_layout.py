"""Repository layout (D-27): pyproject is the only dependency list, the legacy wrappers live in scripts/legacy,
and nothing in src/ or tests/ imports them."""
import ast
import sys
from pathlib import Path

from implant_diffusion import SELFTEST_MODULES

ROOT = Path(__file__).resolve().parents[1]


def test_no_python_files_or_requirements_at_root():
    assert sorted(p.name for p in ROOT.glob("*.py")) == []
    assert not (ROOT / "requirements.txt").exists()


def test_legacy_wrappers_moved_with_same_names():
    legacy = ROOT / "scripts" / "legacy"
    assert sorted(p.stem for p in legacy.glob("*.py")) == sorted(SELFTEST_MODULES)


def test_src_and_tests_do_not_import_legacy_wrappers():
    found = []
    for folder in ("src", "tests"):
        for path in (ROOT / folder).rglob("*.py"):
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    names = [node.module]
                found += [f"{path.name}: {n}" for n in names if n.split(".")[0] in SELFTEST_MODULES]
    assert found == []


def test_pyproject_extras():
    if sys.version_info < (3, 11):
        import pytest
        pytest.skip("tomllib needs Python 3.11")
    import tomllib
    meta = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    extras = meta["optional-dependencies"]
    assert set(extras) == {"plot", "export", "interactive", "all", "dev"}
    for name in ("plot", "export", "interactive"):
        assert set(extras[name]) <= set(extras["all"]) <= set(extras["dev"])
    # pyyaml and pint joined with the R1 rigor layer (D-35): the provenance checker and the unit-typed API
    assert {d.split(">")[0] for d in meta["dependencies"]} == {"numpy", "scipy", "pyyaml", "pint"}
