"""Milestone I7 (specs/I7_ted.md): the optional caller-supplied S(t, x) hook of anneal_with_ted.

Benchmark rows: hook absent leaves the closed-form result unchanged (exact, regression); there is no default
S(t): hook mode without a callable or a file raises (exact; Vol I ch03, C-12). Interface error rows: hook
returning negative or non-finite S raises; hook and override together raise; the caller's label reaches the
provenance record. The blueprint's S_peak = 100 and tau = 300 s have no source and appear nowhere (C-12).

The hook runs through solvers.diffuse_fvm with a time-dependent D multiplier (eq 7.52 applied to the supplied
S, D-21). Tolerances of the hook-against-closed-form cross-checks are design choices (D-21).
"""
import json
import math

import numpy as np
import pytest

from implant_diffusion import solver, ted, ted_anneal
from implant_diffusion.diffusivity import intrinsic_diffusivity
from implant_diffusion.range_tables import build_implant_profile, range_statistics
from implant_diffusion.solvers import Grid, diffuse_fvm
from implant_diffusion.ted_anneal import anneal_with_ted

# ted_anneal.py self-test stand-ins (PROVENANCE "Stated values and stand-ins"): boron 10 keV, 5e13 cm^-2,
# grid 0-0.4 um, 801 points; hot 1000 C 10 s, cold 800 C 120 s.
X = np.linspace(0.0, 0.4, 801)
DOSE = 5e13


@pytest.fixture(scope="module")
def implant():
    c0, _ = build_implant_profile(X, "boron", 10.0, DOSE)
    rp_um, _ = range_statistics("boron", 10.0)
    return c0, rp_um * 1e-4


def _closed_form_reference(c0, species, temp_c, time_s, rp_cm):
    """The pre-I7 box path rebuilt from its parts: eq 8.43 S and eq 8.47 tau, eq 7.52 (frozen vacancies),
    solver.diffuse for the enhanced phase and then the intrinsic phase."""
    d_a = intrinsic_diffusivity(species, temp_c)
    s = ted.supersaturation(temp_c)
    tau = ted.tau_enhanced_s(temp_c, rp_cm, DOSE)
    d_enh = ted.defect_enhanced_diffusivity(species, d_a, s, 1.0)
    t_enh = min(time_s, tau)
    c = np.asarray(c0, dtype=float)
    if t_enh > 0.0:
        c, _ = solver.diffuse(X, c, d_enh, t_enh)
    if time_s - t_enh > 0.0:
        c, _ = solver.diffuse(X, c, d_a, time_s - t_enh)
    return c


def test_hook_absent_matches_closed_forms(implant):
    """Benchmark (exact, regression): with no hook the closed-form path is bit-for-bit what it was."""
    c0, rp_cm = implant
    for sp, tc, t in (("boron", 1000.0, 10.0), ("boron", 800.0, 120.0), ("arsenic", 1000.0, 10.0)):
        c, info = anneal_with_ted(X, c0, sp, tc, t, rp_cm, DOSE)
        c_none, _ = anneal_with_ted(X, c0, sp, tc, t, rp_cm, DOSE, supersaturation=None)
        ref = _closed_form_reference(c0, sp, tc, t, rp_cm)
        assert np.array_equal(c, ref)
        assert np.array_equal(c_none, ref)
        assert info["supersaturation_source"].startswith("icf closed form")
        assert info["ted_set"] == "icf"


def test_hook_has_no_default_numbers(implant):
    """Benchmark (exact): there is no built-in S(t). Hook mode without a callable or a file raises, a bare
    number is not a hook, and neither module carries the blueprint's S_peak = 100 or tau = 300 s."""
    c0, rp_cm = implant
    for bad in ({}, {"label": "x"}, {"callable": None, "label": "x"}, {"from_file": "", "label": "x"},
                {"callable": lambda t, x: 2.0, "from_file": "s.json", "label": "x"}):
        with pytest.raises(ValueError, match="no built-in S"):
            anneal_with_ted(X, c0, "boron", 1000.0, 10.0, rp_cm, DOSE, supersaturation=bad)
    with pytest.raises(TypeError):
        anneal_with_ted(X, c0, "boron", 1000.0, 10.0, rp_cm, DOSE, supersaturation=100.0)
    for mod in (ted, ted_anneal):
        for name in dir(mod):
            val = getattr(mod, name)
            if name.isupper() and isinstance(val, (int, float)) and not isinstance(val, bool):
                assert val not in (100.0, 300.0), f"{mod.__name__}.{name} = {val}"
        assert "s_peak" not in open(mod.__file__).read().lower()


def test_hook_and_override_together_raise(implant):
    c0, rp_cm = implant
    hook = {"callable": lambda t, x: 2.0, "label": "test constant"}
    with pytest.raises(ValueError, match="both"):
        anneal_with_ted(X, c0, "boron", 1000.0, 10.0, rp_cm, DOSE, supersaturation=hook,
                        supersaturation_override=9.27)


def test_hook_negative_or_nonfinite_s_raises(implant):
    """Spec Errors: a hook returning negative or non-finite S raises (zero too: eq 7.52's steady-state
    vacancy ratio is 1/S, and the override path already refuses S <= 0)."""
    c0, rp_cm = implant
    for value in (-1.0, 0.0, math.nan, math.inf):
        hook = {"callable": lambda t, x, v=value: np.full_like(x, v), "label": "bad"}
        with pytest.raises(ValueError, match="S"):
            anneal_with_ted(X, c0, "boron", 1000.0, 10.0, rp_cm, DOSE, supersaturation=hook)
    hook = {"callable": lambda t, x: np.ones(3), "label": "wrong shape"}
    with pytest.raises(ValueError, match="shape"):
        anneal_with_ted(X, c0, "boron", 1000.0, 10.0, rp_cm, DOSE, supersaturation=hook)


def test_hook_label_in_provenance(implant, tmp_path):
    """The caller's label is required and recorded (sidecar text for I9); a file also records its sha256."""
    c0, rp_cm = implant
    label = "constant S = 2, test input"
    _, info = anneal_with_ted(X, c0, "boron", 1000.0, 10.0, rp_cm, DOSE,
                              supersaturation={"callable": lambda t, x: 2.0, "label": label})
    prov = info["provenance"]["supersaturation"]
    assert prov["kind"] == "callable" and prov["label"] == label
    assert info["supersaturation_source"] == "hook" and info["tau_s"] is None
    with pytest.raises(ValueError, match="label"):
        anneal_with_ted(X, c0, "boron", 1000.0, 10.0, rp_cm, DOSE,
                        supersaturation={"callable": lambda t, x: 2.0})
    path = tmp_path / "s.json"
    path.write_text(json.dumps({"label": "file label", "t_s": [0.0, 10.0], "S": [2.0, 2.0]}))
    _, info_f = anneal_with_ted(X, c0, "boron", 1000.0, 10.0, rp_cm, DOSE,
                                supersaturation={"from_file": str(path)})
    prov_f = info_f["provenance"]["supersaturation"]
    assert prov_f["kind"] == "from_file" and prov_f["label"] == "file label"
    assert len(prov_f["sha256"]) == 64 and prov_f["path"] == str(path)


def test_hook_file_refuses_out_of_range_and_bad_tables(implant, tmp_path):
    """A tabulated S(t[, x]) is interpolated linearly inside its table and refused outside it (no
    extrapolation, coding contract); malformed tables are refused (D-21)."""
    c0, rp_cm = implant
    cases = {
        "short.json": {"label": "a", "t_s": [0.0, 5.0], "S": [2.0, 2.0]},          # ends before 10 s
        "late.json": {"label": "a", "t_s": [1.0, 10.0], "S": [2.0, 2.0]},          # starts after 0 s
        "order.json": {"label": "a", "t_s": [0.0, 10.0, 5.0], "S": [2.0, 2.0, 2.0]},
        "len.json": {"label": "a", "t_s": [0.0, 10.0], "S": [2.0]},
        "x.json": {"label": "a", "t_s": [0.0, 10.0], "x_um": [0.0, 0.2], "S": [[2.0, 2.0], [2.0, 2.0]]},
        "neg.json": {"label": "a", "t_s": [0.0, 10.0], "S": [2.0, -1.0]},
        "nolabel.json": {"t_s": [0.0, 10.0], "S": [2.0, 2.0]},
    }
    for name, table in cases.items():
        p = tmp_path / name
        p.write_text(json.dumps(table))
        with pytest.raises(ValueError):
            anneal_with_ted(X, c0, "boron", 1000.0, 10.0, rp_cm, DOSE, supersaturation={"from_file": str(p)})
    with pytest.raises(ValueError, match="label"):
        p = tmp_path / "ok.json"
        p.write_text(json.dumps({"label": "file", "t_s": [0.0, 10.0], "S": [2.0, 2.0]}))
        anneal_with_ted(X, c0, "boron", 1000.0, 10.0, rp_cm, DOSE,
                        supersaturation={"from_file": str(p), "label": "different"})


def test_hook_refusals_shared_with_closed_forms(implant):
    """Species without a Table 7.4 f_I are refused in hook mode too; the figure 8.39 depth option is refused
    with a hook, which already carries its own x dependence (D-21)."""
    c0, rp_cm = implant
    hook = {"callable": lambda t, x: 2.0, "label": "test constant"}
    with pytest.raises(ValueError, match="Table 7.4"):
        anneal_with_ted(X, c0, "indium", 1000.0, 10.0, rp_cm, DOSE, supersaturation=hook)
    with pytest.raises(ValueError, match="depth"):
        anneal_with_ted(X, c0, "boron", 1000.0, 10.0, rp_cm, DOSE, supersaturation=hook, depth_dependent=True)


def test_hook_constant_s_matches_explicit_solver(implant):
    """Cross-check (design-choice tolerance 1e-4 of peak, D-21): a constant hook S over the whole anneal is
    eq 7.52 at that S for the full time; the FVM vertex grid has the same semi-discretization as solver.py, so
    the two differ only by time stepping (observed 3.6e-5 B, 8.0e-5 As: the explicit reference's own step error,
    unchanged from n_steps 500 to 8000). Identity (T6, 1e-12 of peak): the same as diffuse_fvm with the constant
    eq 7.52 diffusivity on the vertex grid. Dose conserved to 1e-12 (T6)."""
    c0, rp_cm = implant
    s_const = 50.0
    for sp in ("boron", "arsenic"):
        c, info = anneal_with_ted(X, c0, sp, 1000.0, 10.0, rp_cm, DOSE,
                                  supersaturation={"callable": lambda t, x: s_const, "label": "constant 50"})
        d_a = intrinsic_diffusivity(sp, 1000.0)
        ref, _ = solver.diffuse(X, np.asarray(c0, float), ted.defect_enhanced_diffusivity(sp, d_a, s_const), 10.0)
        assert float(np.max(np.abs(c - ref))) <= 1e-4 * float(ref.max())
        same, _ = diffuse_fvm(Grid.vertex(X), np.asarray(c0, float),
                              ted.defect_enhanced_diffusivity(sp, d_a, s_const), 10.0, info["n_steps"])
        assert float(np.max(np.abs(c - same))) <= 1e-12 * float(same.max())
        q0 = np.trapezoid(c0, X)
        assert abs(np.trapezoid(c, X) - q0) / q0 <= 1e-12
        assert info["enhancement_max"] == pytest.approx(ted.defect_enhanced_diffusivity(sp, 1.0, s_const), rel=1e-15)


def test_hook_box_reproduces_closed_form_box(implant):
    """Cross-check (design-choice tolerance 1e-3 of peak, D-21): handing the hook the figure 8.47 box itself,
    S = eq 8.43 value until the eq 8.47 tau and 1 after, reproduces the closed-form run of the 800 C, 120 s
    anneal (tau = 67 s), whose time step resolves tau. The Fig. 8.35 1e17 crossing agrees to the grid step."""
    c0, rp_cm = implant
    tc, t_total = 800.0, 120.0
    s0 = ted.supersaturation(tc)
    tau = ted.tau_enhanced_s(tc, rp_cm, DOSE)

    def box(t, x):
        return s0 if t < tau else 1.0

    c_box, _ = anneal_with_ted(X, c0, "boron", tc, t_total, rp_cm, DOSE)
    c_hook, _ = anneal_with_ted(X, c0, "boron", tc, t_total, rp_cm, DOSE,
                                supersaturation={"callable": box, "label": "fig 8.47 box via the hook",
                                                 "n_steps": 4800})
    assert float(np.max(np.abs(c_hook - c_box))) <= 1e-3 * float(c_box.max())
    x17_box = X[np.where(c_box >= 1e17)[0].max()]
    x17_hook = X[np.where(c_hook >= 1e17)[0].max()]
    assert abs(x17_hook - x17_box) <= X[1] - X[0] + 1e-15
