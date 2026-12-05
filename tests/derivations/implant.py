"""Independent symbolic derivations (rigor layer R1, item 3). Imports SymPy only, never the package.

Each function starts from stated assumptions and returns SymPy expressions; tests/test_derivations.py checks the
derivations and their limiting cases, tests/test_derivations_vs_code.py compares them with the package numerically.
"""
from __future__ import annotations

import sympy as sp

x, y = sp.symbols("x y", real=True)
Q, Rp, dRp, D, t, Cs, s1, s2 = sp.symbols("Q R_p DeltaR_p D t C_s s_1 s_2", positive=True)
gam, bet, r, kT, Ea, D0 = sp.symbols("gamma beta r kT E_a D_0", real=True)


def gaussian_implant():
    """Eq 8.9 with Dt = 0: a normal distribution of the implanted ions with mean Rp and standard deviation dRp,
    scaled to the dose Q. Returns C(x)."""
    return Q / (sp.sqrt(2 * sp.pi) * dRp) * sp.exp(-(x - Rp) ** 2 / (2 * dRp ** 2))


def central_moments(f, var=x, mean=Rp):
    """(mean, variance, skewness, kurtosis) of a density f over the real line (the eq 8.10-8.13 definitions)."""
    norm = sp.integrate(f, (var, -sp.oo, sp.oo))
    m1 = sp.simplify(sp.integrate(var * f, (var, -sp.oo, sp.oo)) / norm)
    mu = [sp.simplify(sp.integrate((var - m1) ** k * f, (var, -sp.oo, sp.oo)) / norm) for k in (2, 3, 4)]
    return m1, mu[0], sp.simplify(mu[1] / mu[0] ** sp.Rational(3, 2)), sp.simplify(mu[2] / mu[0] ** 2)


def pearson_coefficients():
    """Pearson's equation (b0 + b1 y + b2 y^2) f'(y) = (y - a) f(y), y measured from the mean, with central moments
    mu0 = 1, mu1 = 0, mu2 = s^2, mu3 = gamma s^3, mu4 = beta s^4. Multiplying by y^n and integrating by parts
    (boundary terms vanish) gives -n(b0 mu_{n-1} + b1 mu_n + b2 mu_{n+1}) - (b1 mu_n + 2 b2 mu_{n+1})
    = mu_{n+1} - a mu_n for n = 0..3; solved for (a, b0, b1, b2)."""
    a, b0, b1, b2, s = sp.symbols("a b_0 b_1 b_2 s", real=True)
    mu = [1, 0, s ** 2, gam * s ** 3, bet * s ** 4]
    eqs = []
    for n in range(4):
        below = mu[n - 1] if n >= 1 else 0
        lhs = -(n * (b0 * below + b1 * mu[n] + b2 * mu[n + 1])) - (b1 * mu[n] + 2 * b2 * mu[n + 1])
        eqs.append(sp.Eq(lhs, mu[n + 1] - a * mu[n]))
    sol = sp.solve(eqs, [a, b0, b1, b2], dict=True)[0]
    return s, sol[a], sol[b0], sol[b1], sol[b2]


def limited_source():
    """Eq 7.15: a fixed dose Q diffusing from the surface of a half-space with no flux through x = 0 (the mirror
    image of a delta source): C = Q / sqrt(pi D t) exp(-x^2 / 4 D t)."""
    return Q / sp.sqrt(sp.pi * D * t) * sp.exp(-x ** 2 / (4 * D * t))


def constant_source():
    """Eq 7.26: surface held at Cs, C(x, 0) = 0 for x > 0: C = Cs erfc(x / (2 sqrt(D t)))."""
    return Cs * sp.erfc(x / (2 * sp.sqrt(D * t)))


def heat_kernel(z, s):
    """Fundamental solution of C_t = C_xx in the variable s = D t: exp(-z^2 / 4s) / sqrt(4 pi s)."""
    return sp.exp(-z ** 2 / (4 * s)) / sp.sqrt(4 * sp.pi * s)


def sequential_anneals():
    """Two anneals with budgets s1 = D1 t1 and s2 = D2 t2 act as one with s1 + s2: the kernels convolve."""
    conv = sp.integrate(heat_kernel(x - y, s1) * heat_kernel(y, s2), (y, -sp.oo, sp.oo))
    return sp.simplify(conv), heat_kernel(x, s1 + s2)


def implant_after_anneal():
    """A Gaussian implant (dRp) annealed with budget s = D t is a Gaussian of variance dRp^2 + 2 D t (eq 8.9)."""
    conv = sp.integrate(gaussian_implant().subs(x, y) * heat_kernel(x - y, D * t), (y, -sp.oo, sp.oo))
    target = Q / (sp.sqrt(2 * sp.pi * (dRp ** 2 + 2 * D * t))) * sp.exp(-(x - Rp) ** 2 / (2 * (dRp ** 2 + 2 * D * t)))
    return sp.simplify(conv), target


def fermi_level_diffusivity():
    """Eqs 7.43 / 7.44: charged-defect terms scale with powers of the carrier ratio r = n/ni (or p/ni).
    Returns (n-type D(r), p-type D(r), symbols)."""
    Dz, Dm, Dmm, Dp = sp.symbols("D^0 D^- D^= D^+", positive=True)
    return Dz + Dm * r + Dmm * r ** 2, Dz + Dp * r, (Dz, Dm, Dmm, Dp)


def arrhenius():
    """Eq 7.46: D = D0 exp(-Ea / kT)."""
    return D0 * sp.exp(-Ea / kT)
