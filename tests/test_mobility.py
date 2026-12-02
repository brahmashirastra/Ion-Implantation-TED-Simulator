"""Milestone I8 (specs/I8_mobility.md): Caughey-Thomas (legacy default, clamped at 1e20) and Masetti as named
mobility models in electrical.py.

Tolerances: parameters against their printed digits T1; quoted own-calculation and repo numbers T2 (half a unit
in the last quoted digit; spec Acceptance sets T2 for the Masetti and CT-at-1e18 rows, T-I8-1); refusals and
warnings T8. Own-calculation reference: tcad-plan figures/src/F14_mobility.py (appB), not imported.
"""
import math
import warnings

import numpy as np
import pytest

from implant_diffusion import electrical
from implant_diffusion.electrical import (
    DEFAULT_MOBILITY_MODEL,
    MobilityError,
    MobilityWarning,
    caughey_thomas_mobility,
    mobility,
    mobility_model,
    sheet_resistance_ohm_sq,
)

# Registry rows (tcad-plan constants/constants.csv), the expected digits:
#   dev.ct.elec.*  1330, 65, 0.72, 8.5e16; dev.ct.holes.* 495, 47.7, 0.76, 6.3e16 (caughey1967 Table I, VERIFIED VR#16)
#   dev.masetti.elec_As.* 52.2, 1417, 43.4, 9.68e16, 3.43e20, 0.680, 2.00 (masetti1983 Table I, VERIFIED VR#15)
#   dev.masetti.elec_P.*  68.5, 1414, 56.1, 9.20e16, 3.41e20, 0.711, 1.98 (VERIFIED VR#15)
#   dev.masetti.holes.*   44.9, 470.5, 29.0, 2.23e17, 6.10e20, beta 2.00 (VERIFIED VR#15);
#                         alpha 0.719, p_c 9.23e16 (UNVERIFIED: blotted, inferred from 160.3; own calculation, C-07)
REG_CT = {"n": (1330.0, 65.0, 0.72, 8.5e16), "p": (495.0, 47.7, 0.76, 6.3e16)}
REG_MASETTI = {
    "arsenic": {"mu0": 52.2, "mu_max": 1417.0, "mu1": 43.4, "C_r": 9.68e16, "C_s": 3.43e20, "alpha": 0.680,
                "beta": 2.00},
    "phosphorus": {"mu0": 68.5, "mu_max": 1414.0, "mu1": 56.1, "C_r": 9.20e16, "C_s": 3.41e20, "alpha": 0.711,
                   "beta": 1.98},
    "boron": {"mu0": 44.9, "mu_max": 470.5, "mu1": 29.0, "C_r": 2.23e17, "C_s": 6.10e20, "alpha": 0.719,
              "beta": 2.00, "p_c": 9.23e16},
}


def _t2(value, quoted, n_digits):
    e = math.floor(math.log10(abs(quoted)))
    return abs(value - quoted) <= 0.5 * 10 ** (e - n_digits + 1)


def _mu(species, n, model=DEFAULT_MOBILITY_MODEL):
    return float(mobility(species, n, model=model).mu_cm2Vs)


def test_caughey_thomas_1280_476_at_1e15():
    """Repo number (C-08) and Vol I ch03 tab:imp:newtests: 1280.39 and 476.60 cm^2/Vs at 1e15 (T2)."""
    assert electrical.CAUGHEY_THOMAS == REG_CT                                      # T1
    assert _t2(_mu("n", 1e15), 1280.39, 6) and _t2(_mu("phosphorus", 1e15), 1280.39, 6)
    assert _t2(_mu("p", 1e15), 476.60, 5) and _t2(_mu("boron", 1e15), 476.60, 5)


def test_masetti_hole_160p31_at_1e18():
    """Eq 4 (hole mu_max not reduced by mu0) gives 160.31 cm^2/Vs at 1e18 (T2, own calc F14_mobility.py). B C_s is
    the print's 6.10e20, not the OCR misreading 5.10e20 (C-07)."""
    row = electrical.MASETTI_1983["boron"]
    assert dict(row) == REG_MASETTI["boron"]                                      # T1
    assert row["C_s"] != 5.10e20
    assert _t2(_mu("boron", 1e18, "masetti1983"), 160.31, 5)
    assert _t2(_mu("p", 1e18, "masetti1983"), 160.31, 5)


def test_masetti_electrons_as_p_at_1e18():
    """Eq 1 rows As and P at 1e18: 283.8 and 277.0 cm^2/Vs (T2). As C_s is 3.43e20, not 3.34e20 (C-07)."""
    for sp in ("arsenic", "phosphorus"):
        assert dict(electrical.MASETTI_1983[sp]) == REG_MASETTI[sp]                # T1
    assert electrical.MASETTI_1983["arsenic"]["C_s"] != 3.34e20
    assert _t2(_mu("arsenic", 1e18, "masetti1983"), 283.8, 4)
    assert _t2(_mu("phosphorus", 1e18, "masetti1983"), 277.0, 4)


def test_ct_at_1e18_and_ratio_to_masetti():
    """CT at 1e18: holes 96.5, electrons 248.3; Masetti / CT for holes 1.66 and CT -39.8 % below Masetti (T2)."""
    ct_p, ct_n = _mu("boron", 1e18), _mu("phosphorus", 1e18)
    m_p = _mu("boron", 1e18, "masetti1983")
    assert _t2(ct_p, 96.5, 3) and _t2(ct_n, 248.3, 4)
    assert _t2(m_p / ct_p, 1.66, 3)
    assert _t2((ct_p - m_p) / m_p * 100.0, -39.8, 3)


def test_masetti_low_doping_limit_mu_max():
    """Eqs 1 and 4 tend to mu_max at low N: holes 470.5, electrons the row's mu_max (T2 on the printed digits,
    evaluated at 1e10 cm^-3); N = 0 returns the limit exactly."""
    assert _t2(_mu("boron", 1e10, "masetti1983"), 470.5, 4)
    assert _t2(_mu("arsenic", 1e10, "masetti1983"), 1417.0, 4)
    assert _t2(_mu("phosphorus", 1e10, "masetti1983"), 1414.0, 4)
    for sp, mx in (("boron", 470.5), ("arsenic", 1417.0), ("phosphorus", 1414.0)):
        assert _mu(sp, 0.0, "masetti1983") == mx


def test_ct_clamp_warns_above_1e20():
    """Exact: CT above 1e20 is evaluated at 1e20 and a warning is emitted and returned (sidecar text, I9).
    Masetti has no clamp (T-I8-2, D-6) but warns at the same project validity bound (C-11, C-31)."""
    with pytest.warns(MobilityWarning, match="1e20"):
        r = mobility("p", np.array([1e19, 1e21]))
    assert r.mu_cm2Vs[1] == _mu("p", 1e20)
    assert r.warnings and "clamp" in r.warnings[0]
    with pytest.warns(MobilityWarning, match="1e20"):
        rm = mobility("boron", np.array([1e21]), model="masetti1983")
    assert rm.mu_cm2Vs[0] != _mu("boron", 1e20, "masetti1983")
    assert rm.warnings and "no clamp" in rm.warnings[0]
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        assert mobility("p", 1e20).warnings == ()
        assert mobility("boron", 1e20, model="masetti1983").warnings == ()
    mm = mobility_model("boron")
    with pytest.warns(MobilityWarning):
        mm(np.array([1e18, 5e20]))
    assert mm.warnings and "clamp" in mm.warnings[0]


def test_default_model_is_caughey_thomas():
    """Vol I ch03 decision box: the implant repo's default stays caughey_thomas1967."""
    assert DEFAULT_MOBILITY_MODEL == "caughey_thomas1967"
    assert mobility("boron", 1e18).model == "caughey_thomas1967"
    assert mobility_model("boron").model == "caughey_thomas1967"
    assert electrical.MOBILITY_MODELS == ("caughey_thomas1967", "masetti1983")


def test_model_name_in_every_result():
    """Every mobility result, model object and the legacy callable carry the model name; the self-test banner
    names it too."""
    for model in electrical.MOBILITY_MODELS:
        r = mobility("arsenic", 1e17, model=model)
        assert r.model == model and r.carrier == "n"
        mm = mobility_model("arsenic", model=model)
        assert mm.model == model
        assert model in electrical.mobility_banner(model)
    assert mobility("arsenic", 1e17, model="masetti1983").row == "arsenic"
    assert caughey_thomas_mobility("boron").model == "caughey_thomas1967"
    assert "caughey_thomas1967" in electrical.mobility_banner()


def test_mobility_refusals():
    """Unknown model; Masetti electrons without the donor species (As or P pick the row); Masetti rows exist for
    B, As, P only (no antimony or indium row is extrapolated); unknown species or carrier."""
    with pytest.raises(MobilityError, match="unknown mobility model"):
        mobility("boron", 1e18, model="arora1982")
    with pytest.raises(MobilityError, match="donor"):
        mobility("n", 1e18, model="masetti1983")
    for sp in ("antimony", "indium"):
        with pytest.raises(MobilityError, match="Masetti"):
            mobility(sp, 1e18, model="masetti1983")
    with pytest.raises(MobilityError):
        mobility("gallium", 1e18)
    with pytest.raises(TypeError):
        mobility("boron", 1e18, model=("caughey_thomas1967", "masetti1983"))


def test_named_models_in_sheet_resistance():
    """The model object plugs into eq 7.4 unchanged: CT returns the well-design 867 ohm/sq of electrical.py
    self-test 5 (regression, T2) and is identical to the legacy callable; the Masetti value is reported in
    PROVENANCE, not asserted (no second script)."""
    from implant_diffusion.predep import gaussian_drivein_profile

    cs, cb, dt = 4e17, 1e15, 3.7e-9
    xg = np.linspace(0.0, 6.0, 600001)
    c = gaussian_drivein_profile(xg, cs * math.sqrt(math.pi * dt), dt)
    rs_ct = sheet_resistance_ohm_sq(xg, c, cb, mobility_model("boron"))
    assert rs_ct == sheet_resistance_ohm_sq(xg, c, cb, caughey_thomas_mobility("boron"))
    assert _t2(rs_ct, 867.0, 3)
    rs_m = sheet_resistance_ohm_sq(xg, c, cb, mobility_model("boron", model="masetti1983"))
    assert math.isfinite(rs_m) and rs_m > 0.0
