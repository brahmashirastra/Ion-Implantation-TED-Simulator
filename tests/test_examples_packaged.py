"""The example recipes ship inside the package (installed-wheel use, D-29) and stay identical to examples/."""
from pathlib import Path

import pytest

from implant_diffusion import examples

ROOT = Path(__file__).resolve().parent.parent


def test_packaged_examples_match_repo_examples():
    repo = sorted(p.name for p in (ROOT / "examples").glob("*.yaml"))
    assert examples.names() == repo
    for name in repo:
        assert examples.path(name).read_bytes() == (ROOT / "examples" / name).read_bytes(), name


def test_unknown_example_refused():
    with pytest.raises(ValueError, match="shipped"):
        examples.path("nonsense.yaml")
