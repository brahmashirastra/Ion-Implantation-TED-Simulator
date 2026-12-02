"""Milestone I7 (specs/I7_ted.md), Vol I ch03 gate item 6: the YAML example reproduces the Fig. 8.35 box claims.

The two shipped files in `examples/` are the Vol I ch03 example (cold anneal, 800 C 120 s) and its hot
companion (1000 C 10 s). No accepted spec defines `load_recipe` / `run_recipe` yet, so this test reads the
files with PyYAML and drives the package's public functions step by step, accepting only the fields the
example uses (D-22). The claims are the text's two statements about Fig. 8.35 (T8 direction rows, with the
thresholds of ted_anneal.py self-tests 3 and 4); the crossing depths are a regression on that self-test's
printed digits (T2).
"""
from pathlib import Path

import numpy as np
import yaml

from implant_diffusion import constants
from implant_diffusion.diffusivity import intrinsic_diffusivity
from implant_diffusion.range_tables import build_implant_profile, range_statistics
from implant_diffusion.ted_anneal import anneal_with_ted

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = {"cold": ROOT / "examples" / "example_b_10keV_ted.yaml",
            "hot": ROOT / "examples" / "example_b_10keV_ted_hot.yaml"}
ENGINE_UNITS = {"depth": "um", "time": "s", "temperature": "C", "dose": "cm^-2", "concentration": "cm^-3"}


def _run(path):
    r = yaml.safe_load(path.read_text())
    assert r["recipe_version"] == "1.0"
    assert r["units"] == ENGINE_UNITS
    assert r["parameter_sets"]["diffusivity"] == "icf" and r["parameter_sets"]["ted.closed_form"] == "icf"
    g = r["conditions"]["grid"]
    x = np.linspace(float(g["x_min_um"]), float(g["x_max_um"]), int(g["points"]))
    implant, anneal = r["steps"]
    assert implant["kind"] == "implant" and anneal["kind"] == "anneal"
    assert implant["tilt_deg"] == 0 and implant["range_set"] == "icf_table_8_1"
    assert implant["profile_model"] == "gaussian"
    assert anneal["ambient"] == "inert" and anneal["ted"] == "icf_closed_form"
    with constants.mode(r["constants_mode"]):
        c0, _ = build_implant_profile(x, implant["species"], float(implant["energy_keV"]),
                                      float(implant["dose_cm2"]))
        rp_um, _ = range_statistics(implant["species"], float(implant["energy_keV"]))
        c, info = anneal_with_ted(x, c0, implant["species"], float(anneal["temp"]), float(anneal["duration"]),
                                  rp_um * 1e-4, float(implant["dose_cm2"]),
                                  concentration_dependent=bool(anneal["extrinsic"]),
                                  vacancy_model=anneal["vacancy_model"])
        d_normal = intrinsic_diffusivity(implant["species"], float(anneal["temp"])) * float(anneal["duration"])
    x17 = float(x[np.where(c >= 1e17)[0].max()])
    return {"x17_um": x17, "dt_normal": d_normal, "dt_total": info["dt_enhanced_cm2"] + info["dt_normal_cm2"],
            "info": info}


def test_example_reproduces_fig_8_35_box_claims():
    cold, hot = _run(EXAMPLES["cold"]), _run(EXAMPLES["hot"])
    # Statement 1: on normal D alone the 1000 C anneal carries far more Dt (self-test 3: > 10x).
    assert hot["dt_normal"] > 10.0 * cold["dt_normal"]
    # Statement 2, the inversion: with TED the 800 C profile moves further (self-test 4 thresholds).
    assert cold["dt_total"] > 3.0 * hot["dt_total"]
    assert cold["x17_um"] > hot["x17_um"] + 0.03
    # Regression (T2 on ted_anneal.py self-test 4's printed "135 nm hot vs 192 nm cold").
    assert abs(hot["x17_um"] * 1e3 - 135.0) <= 0.5
    assert abs(cold["x17_um"] * 1e3 - 192.0) <= 0.5
    assert cold["info"]["model"] == "figure 8.47 box" and hot["info"]["model"] == "figure 8.47 box"


def test_example_recipe_literals_not_in_src():
    """Coding contract section 6: recipes live in data files; src/ does not name the shipped examples."""
    for path in (ROOT / "src").rglob("*.py"):
        text = path.read_text()
        assert "example_b_10keV_ted" not in text, path
