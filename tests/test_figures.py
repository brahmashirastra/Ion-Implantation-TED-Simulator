"""Gate V5 (specs/I9_export.md; Vol I ch05 tab:build-gates): every figure script regenerates from a clean checkout.

`scripts/make_figures.py` runs in a subprocess into a temporary folder; its text report (what each figure plots:
data extents and sums of every curve, titles, captions, label strings, fixed axis limits) must equal the committed
`tests/data/figures_report_expected.txt` exactly, and every committed PNG must be regenerated. PNG pixels are not
compared: they depend on the platform's font rasterizer (D-26). The captions must name the computing module
(Vol I ch03 docs item 8). Needs matplotlib (the dev extra installs it).
"""
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = ROOT / "tests" / "data" / "figures_report_expected.txt"


def test_all_figures_regenerate(tmp_path):
    pytest.importorskip("matplotlib", reason="figure regeneration needs matplotlib (dev extra; runs in CI)")
    report = tmp_path / "report.txt"
    out = tmp_path / "figs"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "make_figures.py"), "--outdir", str(out),
                    "--report", str(report)], check=True, capture_output=True, text=True, timeout=900)
    assert report.read_text(encoding="utf-8") == EXPECTED.read_text(encoding="utf-8")
    committed = sorted(p.name for p in (ROOT / "docs" / "figures").glob("fig*.png"))
    assert len(committed) == 14
    for name in committed:
        assert (out / name).stat().st_size > 0, name


def test_every_caption_names_its_module():
    captions = [ln for ln in EXPECTED.read_text(encoding="utf-8").splitlines() if ln.startswith("text: Figure ")]
    assert len(captions) == 14
    for cap in captions:
        assert re.search(r"\b\w+\.py\b", cap), cap[:60]
