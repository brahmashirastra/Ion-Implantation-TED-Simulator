"""Rigor layer R1, item 3: the package against the independent SymPy derivations (tests/derivations/).
Tolerances are design choices (D-35): float round-off of the same closed forms, today 1e-15 to 1e-16."""
import numpy as np
import pytest
import sympy as sp
from derivations import implant as d

from implant_diffusion import diffusivity, predep, profiles

RTOL = 1e-12          # design choice (D-35)


def test_gaussian_profile_matches_derivation():
    f = sp.lambdify((d.x, d.Q, d.Rp, d.dRp), d.gaussian_implant(), "numpy")
    x_um = np.linspace(0, 0.6, 61)
    got = profiles.gaussian_profile(x_um, 1e15, 0.2, 0.05)
    # derivation in cm: x and the moments converted once, the peak Q / (sqrt(2 pi) dRp) carries cm^-3
    assert np.allclose(got, f(x_um * 1e-4, 1e15, 0.2e-4, 0.05e-4), rtol=RTOL, atol=0)


@pytest.mark.parametrize("gamma,beta", [(0.0, 3.0), (0.43, 3.23), (-0.69, 3.89), (0.5, 4.5)])
def test_pearson_coefficients_match_recursion(gamma, beta):
    s, a, b0, b1, b2 = d.pearson_coefficients()
    f = sp.lambdify((s, d.gam, d.bet), (a, b0, b1, b2), "numpy")
    assert np.allclose(profiles.pearson_iv_coefficients(0.03, gamma, beta), f(0.03, gamma, beta), rtol=RTOL,
                       atol=1e-18)


def test_drivein_and_predep_match_derivation():
    lim = sp.lambdify((d.x, d.Q, d.D, d.t), d.limited_source(), "numpy")
    con = sp.lambdify((d.x, d.Cs, d.D, d.t), d.constant_source(), "scipy")
    x_um = np.linspace(0, 1.0, 41)
    dt = 2.5e-10
    assert np.allclose(predep.gaussian_drivein_profile(x_um, 1e14, dt), lim(x_um * 1e-4, 1e14, dt, 1.0), rtol=RTOL)
    assert np.allclose(predep.erfc_predep_profile(x_um, 1e20, dt), con(x_um * 1e-4, 1e20, dt, 1.0), rtol=1e-11,
                       atol=0)
    dose = sp.lambdify((d.Cs, d.D, d.t), 2 * d.Cs * sp.sqrt(d.D * d.t) / sp.sqrt(sp.pi))
    assert predep.predep_dose_cm2(1e20, dt) == pytest.approx(dose(1e20, dt, 1.0), rel=RTOL)


@pytest.mark.parametrize("species", ["boron", "arsenic", "phosphorus", "antimony"])
def test_fermi_level_model_matches_derivation(species):
    dn, dp, (Dz, Dm, Dmm, Dp) = d.fermi_level_diffusivity()
    comp = {k: diffusivity._component(species, k, 1000.0) for k in ("D0", "Dm", "Dmm", "Dp")}
    expr = dn if diffusivity.DOPANT_TYPE[species] == "n" else dp
    f = sp.lambdify((d.r, Dz, Dm, Dmm, Dp), expr)
    for ratio in (1.0, 3.0, 14.0):
        got = diffusivity.effective_diffusivity(species, 1000.0, ratio)
        assert got == pytest.approx(f(ratio, comp["D0"], comp["Dm"], comp["Dmm"], comp["Dp"]), rel=RTOL)
    assert diffusivity.effective_diffusivity(species, 1000.0, 1.0) == pytest.approx(
        diffusivity.intrinsic_diffusivity(species, 1000.0), rel=RTOL)
