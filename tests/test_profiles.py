"""Pytest port of the profiles.py numbered self-test (milestone I1), and the milestone I4 tests.

One test per numbered check of the legacy `__main__` block, now `implant_diffusion.profiles._selftest`;
the assertions and tolerances run unchanged inside that function (see tests/selftest_harness.py).
The I4 tests at the end assert the benchmark rows of specs/I4_pearson.md.
"""
import math

import numpy as np
import pytest
from scipy.special import betaln, gammaln
from selftest_harness import selftest_run

from implant_diffusion.moments import measure_moments
from implant_diffusion.profiles import (
    PearsonII,
    PearsonV,
    beta_type_iv_floor,
    build_profile,
    classify_pearson_type,
    pearson_iv_coefficients,
)

MODULE = "profiles"


@pytest.fixture(scope="module")
def run():
    return selftest_run(MODULE)


def test_profiles_check_1(run):
    run.assert_check_passed("1")


def test_profiles_check_2(run):
    run.assert_check_passed("2")


def test_profiles_check_3(run):
    run.assert_check_passed("3")


def test_profiles_check_3b(run):
    run.assert_check_passed("3b")


def test_profiles_check_4(run):
    run.assert_check_passed("4")


def test_profiles_check_4b(run):
    run.assert_check_passed("4b")


def test_profiles_check_4c(run):
    run.assert_check_passed("4c")


def test_profiles_check_4d(run):
    run.assert_check_passed("4d")


def test_profiles_check_4e(run):
    run.assert_check_passed("4e")


def test_profiles_check_4f(run):
    run.assert_check_passed("4f")


def test_profiles_check_4g(run):
    run.assert_check_passed("4g")


def test_profiles_check_4h(run):
    run.assert_check_passed("4h")


def test_profiles_check_4i(run):
    run.assert_check_passed("4i")


def test_profiles_check_4j(run):
    run.assert_check_passed("4j")


def test_profiles_check_4k(run):
    run.assert_check_passed("4k")


def test_profiles_check_5(run):
    run.assert_check_passed("5")


# Milestone I4 (specs/I4_pearson.md): Pearson types II and V, dispatcher, classification, refusals.

DOSE = 1e14

# Own-construction vectors (spec Acceptance T-I4-1, D-8): Type II at gamma 0, beta 2.5; Type V on the
# curve beta = beta_type_iv_floor(gamma) from gamma 0.5 (and its mirror -0.5, which takes the A < 0 branch).
# Rp, sigma and grids are test placement only (design choice, D-15): each profile is buried so that its
# support or tail stays inside the grid and the surface clips nothing.
TYPE_II = dict(rp=0.40, sigma=0.05, gamma=0.0, beta=2.5, x=np.linspace(0.0, 0.8, 200001))
TYPE_V_POS = dict(rp=0.80, sigma=0.05, gamma=0.5, beta=beta_type_iv_floor(0.5), x=np.linspace(0.0, 3.0, 300001))
TYPE_V_NEG = dict(rp=2.20, sigma=0.05, gamma=-0.5, beta=beta_type_iv_floor(-0.5), x=np.linspace(0.0, 3.0, 300001))

ROUNDTRIP_REL = 1e-6   # T7, spec Acceptance T-I4-1 / D-8
ZERO_ABS = 1e-6        # same bound, absolute, where the input moment is 0 (D-15)
AREA_REL = 1e-8        # unit area, spec Acceptance T-I4-1 / D-8


def _analytic_density(case, kind):
    """Eq 13 or eq 16 with K from the closed-form area (own derivation, PROVENANCE profiles.py ledger).

    Type II: integral of (A^2 - y^2)^m over |y| <= A is A^(2m+1) B(1/2, m+1).
    Type V: with t = (y + A)/A and s = 1/t, the integral of (1 + y/A)^-p exp[A(2-p)/(y+A)] over its
    support is |A| Gamma(p-1) / (p-2)^(p-1), for p > 2.
    """
    _, b0, b1, b2 = pearson_iv_coefficients(case["sigma"], case["gamma"], case["beta"])
    y = case["x"] - case["rp"]
    f = np.zeros_like(y)
    if kind == "II":
        A, m = math.sqrt(-b0 / b2), 1.0 / (2.0 * b2)
        ok = np.abs(y) < A
        log_area = (2.0 * m + 1.0) * math.log(A) + betaln(0.5, m + 1.0)
        f[ok] = np.exp(m * np.log(A ** 2 - y[ok] ** 2) - log_area)
    else:
        p, A = -1.0 / b2, b1 / (2.0 * b2)
        t = 1.0 + y / A
        ok = t > 0.0
        log_area = math.log(abs(A)) + gammaln(p - 1.0) - (p - 1.0) * math.log(p - 2.0)
        f[ok] = np.exp(-p * np.log(t[ok]) + A * (2.0 - p) / (y[ok] + A) - log_area)
    return f


@pytest.mark.parametrize("kind,case", [("II", TYPE_II), ("V", TYPE_V_POS), ("V", TYPE_V_NEG)],
                         ids=["II_g0_b2.5", "V_g+0.5", "V_g-0.5"])
def test_pearson_ii_v_moment_roundtrip(kind, case):
    """Vol I ch03 tab:imp:newtests; own construction (D-8). Moments of the built profile return the input."""
    assert classify_pearson_type(case["gamma"], case["beta"]) == kind
    builder = PearsonII if kind == "II" else PearsonV
    c = builder(case["rp"], case["sigma"], case["gamma"], case["beta"]).profile(case["x"], DOSE)
    m = measure_moments(case["x"], c)
    assert abs(m["Rp_um"] - case["rp"]) <= ROUNDTRIP_REL * case["rp"]
    assert abs(m["dRp_um"] ** 2 - case["sigma"] ** 2) <= ROUNDTRIP_REL * case["sigma"] ** 2
    if case["gamma"] == 0.0:
        assert abs(m["gamma"]) <= ZERO_ABS
    else:
        assert abs(m["gamma"] - case["gamma"]) <= ROUNDTRIP_REL * abs(case["gamma"])
    assert abs(m["beta"] - case["beta"]) <= ROUNDTRIP_REL * case["beta"]
    # Unit area: the closed-form-normalised density integrates to 1 on the grid (nothing lost off it), and
    # the grid-normalised builder (spec eq 5) agrees with it point for point.
    f = _analytic_density(case, kind)
    assert abs(np.trapezoid(f, case["x"]) - 1.0) <= AREA_REL
    assert np.max(np.abs(c * 1e-4 / DOSE - f)) <= AREA_REL * f.max()


def test_ashworth_fig3_anchor_is_type_i():
    """ashworth1990 Fig 3 caption (PDF p.5): data curve and initial guess, 100 keV As in a-Si, Type I.

    Rp 6.956e-2 um, sigma 2.583e-2 um, gamma 4.267e-1, beta 3.111 (registry imp.ashworth.fig3.*).
    """
    rp, sigma, gamma, beta = 6.956e-2, 2.583e-2, 0.4267, 3.111
    assert classify_pearson_type(gamma, beta) == "I"
    x = np.linspace(0.0, rp + 16 * sigma, 200001)
    _, info = build_profile(x, DOSE, rp, sigma, gamma, beta)
    assert info["model"] == "pearson_i" and info["pearson_type"] == "I"


@pytest.mark.parametrize("case,kind", [(TYPE_II, "II"), (TYPE_V_POS, "V"), (TYPE_V_NEG, "V")],
                         ids=["II", "V_g+0.5", "V_g-0.5"])
def test_type_ii_v_have_builders_no_gaussian_fallback(case, kind):
    """Vol I ch03 "Add types II and V": the dispatcher builds them and names the model (D-15 spelling)."""
    c, info = build_profile(case["x"], DOSE, case["rp"], case["sigma"], case["gamma"], case["beta"])
    assert info["model"] == f"pearson_{kind.lower()}"
    assert info["pearson_type"] == kind
    assert "gaussian" not in info["model"]
    builder = PearsonII if kind == "II" else PearsonV
    ref = builder(case["rp"], case["sigma"], case["gamma"], case["beta"]).profile(case["x"], DOSE)
    assert np.array_equal(c, ref)
    # Bounded support (II both sides; V on the side of -sign(gamma)): exactly zero beyond it, which a
    # Gaussian never is.
    if case["gamma"] >= 0.0:
        assert c[0] == 0.0
    if case["gamma"] <= 0.0:
        assert c[-1] == 0.0


def test_classification_walk_gamma_minus_0p5():
    """profiles.py self-test 3b; Type V tolerance T-I4-2 (spec Acceptance, D-8)."""
    g = -0.5
    g2, floor = g ** 2, beta_type_iv_floor(g)
    line_iii = 3.0 + 1.5 * g2
    walk = [line_iii - 0.01, line_iii, line_iii + 0.01, floor, floor + 0.01]
    assert [classify_pearson_type(g, b) for b in walk] == ["I", "III", "VI", "V", "IV"]
    # On the curve within |b1^2 - 4 b0 b2| <= 1e-9 max(b1^2, |4 b0 b2|); off it a relative 1e-9 in beta away.
    assert classify_pearson_type(g, floor * (1.0 + 1e-12)) == "V"
    assert classify_pearson_type(g, floor * (1.0 - 1e-12)) == "V"
    assert classify_pearson_type(g, floor * (1.0 + 1e-9)) == "IV"
    assert classify_pearson_type(g, floor * (1.0 - 1e-9)) == "VI"


def test_outside_any_type_region_refused():
    """Spec Interface, errors kept: moments outside every type region are refused, not built as a Gaussian."""
    x = np.linspace(0.0, 0.8, 20001)
    with pytest.raises(ValueError):
        build_profile(x, DOSE, 0.40, 0.05, -0.5, 0.5 ** 2 + 0.5)   # beta < gamma^2 + 1
    with pytest.raises(ValueError):
        build_profile(x, DOSE, 0.40, 0.05, 0.0, 0.5)               # gamma 0, beta < 1


def test_type_ii_below_bell_shape_floor_refused():
    """Ashworth eq 10 (PDF p.4): only bell-shaped curves describe implants; Type II below 1.8 is refused (D-16)."""
    x = np.linspace(0.0, 0.8, 20001)
    assert classify_pearson_type(0.0, 1.5) == "II"
    with pytest.raises(ValueError):
        build_profile(x, DOSE, 0.40, 0.05, 0.0, 1.5)
    with pytest.raises(ValueError):
        PearsonII(0.40, 0.05, 0.0, 1.5).profile(x, DOSE)


def test_gaussian_point_is_named_gaussian_not_fallback():
    """gamma 0, beta 3 is the Gaussian member of the system (Ashworth eq 11); reported as such (D-17)."""
    x = np.linspace(0.0, 0.8, 20001)
    c, info = build_profile(x, DOSE, 0.40, 0.05, 0.0, 3.0)
    assert info["model"] == "gaussian" and info["pearson_type"] == "Gaussian"


def test_deep_boron_refused():
    """Vol I ch03 refusals; PROVENANCE Open items: the seven Gibbons boron entries past |gamma| 1.2
    (120 to 1000 keV) are refused by both three-moment builders rather than built two-peaked."""
    from implant_diffusion.profiles import Edgeworth
    from implant_diffusion.range_tables import (
        GIBBONS_LSS,
        build_implant_profile_edgeworth,
        build_implant_profile_joined,
    )
    deep = [(sp, e) for sp, tab in GIBBONS_LSS.items() for e in tab if abs(tab[e][2]) > Edgeworth.VALID_GAMMA]
    assert {sp for sp, _ in deep} == {"boron"}
    assert len(deep) == 7 and min(e for _, e in deep) == 120 and max(e for _, e in deep) == 1000
    x = np.linspace(0.0, 3.0, 30001)
    for sp, e in deep:
        with pytest.raises(ValueError):
            build_implant_profile_edgeworth(x, sp, float(e), 1e15)
        with pytest.raises(ValueError):
            build_implant_profile_joined(x, sp, float(e), 1e15)
