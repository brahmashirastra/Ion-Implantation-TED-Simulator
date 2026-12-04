"""Rigor layer R1, item 3: symbolic re-derivations and limiting cases. SymPy only; the package is not imported."""
import sympy as sp
from derivations import implant as d


def test_gaussian_implant_holds_the_dose_and_peaks_at_rp():
    c = d.gaussian_implant()
    assert sp.simplify(sp.integrate(c, (d.x, -sp.oo, sp.oo)) - d.Q) == 0
    assert sp.solve(sp.diff(c, d.x), d.x) == [d.Rp]
    assert sp.simplify(c.subs(d.x, d.Rp) - d.Q / (sp.sqrt(2 * sp.pi) * d.dRp)) == 0


def test_gaussian_moments_are_rp_drp_0_3():
    m1, var, g, b = d.central_moments(d.gaussian_implant())
    assert (sp.simplify(m1 - d.Rp), sp.simplify(var - d.dRp ** 2), g, b) == (0, 0, 0, 3)


def test_pearson_coefficients_from_the_moment_recursion():
    s, a, b0, b1, b2 = d.pearson_coefficients()
    A = 10 * d.bet - 12 * d.gam ** 2 - 18
    assert sp.simplify(a - (-d.gam * s * (d.bet + 3) / A)) == 0
    assert sp.simplify(b0 - (-(s ** 2) * (4 * d.bet - 3 * d.gam ** 2) / A)) == 0
    assert sp.simplify(b1 - a) == 0
    assert sp.simplify(b2 - (-(2 * d.bet - 3 * d.gam ** 2 - 6) / A)) == 0


def test_pearson_reduces_to_the_gaussian_at_gamma_0_beta_3():
    s, a, b0, b1, b2 = d.pearson_coefficients()
    sub = {d.gam: 0, d.bet: 3}
    # (b0) f' = y f with b0 = -s^2: f' = -y f / s^2, the Gaussian
    assert (a.subs(sub), sp.simplify(b0.subs(sub) + s ** 2), b2.subs(sub)) == (0, 0, 0)


def test_limited_source_solves_fick_and_keeps_the_dose():
    c = d.limited_source()
    assert sp.simplify(sp.diff(c, d.t) - d.D * sp.diff(c, d.x, 2)) == 0
    assert sp.diff(c, d.x).subs(d.x, 0) == 0                        # no flux through the surface
    assert sp.simplify(sp.integrate(c, (d.x, 0, sp.oo)) - d.Q) == 0


def test_constant_source_solves_fick_and_holds_the_surface():
    c = d.constant_source()
    assert sp.simplify(sp.diff(c, d.t) - d.D * sp.diff(c, d.x, 2)) == 0
    assert c.subs(d.x, 0) == d.Cs
    xp = sp.symbols("x_p", positive=True)
    assert sp.limit(c.subs(d.x, xp), d.t, 0, "+") == 0               # empty at t = 0 for x > 0
    dose = sp.simplify(sp.integrate(c, (d.x, 0, sp.oo)))
    assert sp.simplify(dose - 2 * d.Cs * sp.sqrt(d.D * d.t) / sp.sqrt(sp.pi)) == 0   # eq 7.27


def test_sequential_anneals_add_their_dt():
    conv, one = d.sequential_anneals()
    assert sp.simplify(conv - one) == 0


def test_annealed_implant_spreads_as_drp2_plus_2dt():
    conv, target = d.implant_after_anneal()
    assert sp.simplify(conv - target) == 0


def test_intrinsic_limit_is_the_sum_of_components():
    dn, dp, (Dz, Dm, Dmm, Dp) = d.fermi_level_diffusivity()
    assert dn.subs(d.r, 1) == Dz + Dm + Dmm
    assert dp.subs(d.r, 1) == Dz + Dp
    assert sp.diff(dn, d.r).subs(d.r, 0) == Dm


def test_arrhenius_slope_is_minus_ea():
    beta_ = sp.symbols("beta_T", positive=True)                       # 1/kT
    lnD = sp.log(d.arrhenius().subs(d.kT, 1 / beta_))
    assert sp.simplify(sp.diff(sp.expand_log(lnD, force=True), beta_) + d.Ea) == 0
