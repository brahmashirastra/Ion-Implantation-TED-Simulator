"""
extrinsic.py

Extrinsic diffusion: what changes once doping is high enough that the
dopant affects its own diffusion. Integrated Circuit Fabrication
(ICF) sections 7.9 and 7.10.

Two effects, joined in one variable-diffusivity solver.

  Built-in field. Dopant ions and their carriers separate slightly,
  setting up an electric field that drags the dopant deeper than
  diffusion alone would.

  Concentration-dependent D. Diffusion runs on charged defects, so
  more carriers means more defects means faster diffusion.

  Eq 7.40  Field-enhanced flux, F = -h D dC/dx. Valid when
                    the dopant is fully ionized.
  Eq 7.41  h = 1 + C / sqrt(C^2 + 4 ni^2). Printed without
                    derivation. Upper bound 2 far above ni.
  Section 7.10  Below ni the electron concentration pins at ni and
                goes flat, so field effects vanish. The text rounds
                    ni to about 8e18 at 1000 C; the sourced value is
                    7.14e18.
  Eq 7.42  Fick with D a function of C. The book states this
                    has to be solved numerically.
  Eqs 7.43-7.44     The concentration-dependent diffusivities, already
                    in diffusivity.py, reused here vectorized over the
                    profile.
  Eq 7.26  Constant surface source, C = Cs erfc(x/2 sqrt(Dt)).
                    The analytic target for the pinned-surface case.
  Eq 7.27  Its dose, Q = (2 Cs / sqrt(pi)) sqrt(Dt).
  Fig 7.18 Athena run, 15 min at 1000 C. Caption says doubling
                    the diffusivity with no field nearly matches the
                    with-field profile. Initial phosphorus reads off the
                    figure as 2e20 cm^-3 to 0.1 um.
  Section 7.10      Figure 7.19 conditions: Cs = 1e20 cm^-3, with D          proportional to n/ni or (n/ni)^2 giving flat tops
                    and a sharp fall at the diffusion front.

Carrier concentration. Per-node ratio uses the Table 7.3 example convention,
same as diffusivity.py: below ni it looks intrinsic, above ni it is
fully ionized. The h factor itself is smooth because eq 7.41 is
printed that way. diffusivity.carrier_ratio has the exact form if a
caller wants it.

Numerics. The scheme comes from eq 7.42 by the same construction
solver.py uses on eq 7.37, with D evaluated at half-node faces as the
mean of the two neighbouring values. Mirror ghosts match solver.py, so
at constant D this reproduces that solver step for step, which test 2
checks. The eq 7.38 stability limit is applied against the largest
diffusivity the run can reach, exact for models that rise with C, and
a runtime check confirms the bound held throughout. Derived from
sourced equations, no new constants.

One limitation, stated in the source: in figure 7.18 the field set by
high-concentration phosphorus also drags the low-concentration boron,
but no cross-species field equation is printed in these chapters.
This module handles the self-field of one species, so the figure 7.18
recreation is the phosphorus side only.
"""

from __future__ import annotations

import numpy as np

from . import constants
from .diffusivity import DOPANT_TYPE, NI_1000C, TABLE_7_3, arrhenius


def h_factor(c_cm3, ni_cm3):
    """
    Field enhancement factor h, eq 7.41.

        h = 1 + C / sqrt(C^2 + 4 ni^2)
    Runs from 1 far below ni to the eq 7.41 bound of 2 far above it.
    Scalars or arrays.
    """
    c = np.asarray(c_cm3, dtype=float)
    ni = float(ni_cm3)
    return 1.0 + c / np.sqrt(c * c + 4.0 * ni * ni)


def carrier_ratio(c_cm3, ni_cm3):
    """
    Per-node carrier ratio, Table 7.3 example convention: doping below ni
    appears intrinsic (ratio 1), doping above ni is fully ionized
    (ratio C/ni). Vectorized form of diffusivity.example_carrier_ratio.
    """
    return np.maximum(np.asarray(c_cm3, dtype=float), float(ni_cm3)) \
        / float(ni_cm3)


def _component(species, key, temp_c):
    """One Table 7.3 component at temperature. Zero if not printed."""
    pair = TABLE_7_3[species.lower()].get(key)
    return arrhenius(*pair, temp_c) if pair else 0.0


def concentration_dependent_d(species, temp_c, ni_cm3, field=True,
                              scale=1.0):
    """
    Build a callable D(C) for diffuse_variable.

    The callable evaluates eq 7.43 (N-type) or eq 7.44 (P-type) at each
    node from the local carrier ratio, then multiplies by the eq 7.41
    field factor when field is true, per eq 7.40. The Arrhenius
    components are evaluated once at construction. scale multiplies the
    result uniformly; the Fig 7.18 caption's doubled-diffusivity
    comparison uses scale = 2 with field off.
    """
    sp = species.lower()
    d0 = _component(sp, "D0", temp_c)
    dm = _component(sp, "Dm", temp_c)
    dmm = _component(sp, "Dmm", temp_c)
    dp = _component(sp, "Dp", temp_c)
    n_type = DOPANT_TYPE[sp] == "n"
    ni = float(ni_cm3)

    def d_of_c(c_cm3):
        r = carrier_ratio(c_cm3, ni)
        if n_type:
            d = d0 + dm * r + dmm * r * r
        else:
            d = d0 + dp * r
        if field:
            d = d * h_factor(c_cm3, ni)
        return scale * d

    return d_of_c


def diffuse_variable(x_um, c0_cm3, d_of_c, time_s, surface_c_cm3=None,
                     d_fixed_cm2s=None, d_max_hint_cm2s=None):
    """
    Anneal a profile with D a function of the local
    concentration, solving eq 7.42 explicitly.

    d_of_c maps a concentration array to a diffusivity array in cm^2/s.
    With surface_c_cm3 given, the surface node is held at that value
    for the whole run, the constant-surface-concentration boundary of
    eq 7.26. Otherwise both ends are no-flux mirrors as in solver.py.

    d_fixed_cm2s takes an array of diffusivity on the grid instead, for
    the case where D varies with depth rather than with concentration.
    ted_anneal.py uses it for the figure 8.39 supersaturation profile.
    d_of_c is ignored when it is supplied.

    d_max_hint_cm2s supplies the stability bound directly, for a d_of_c
    that depends on depth as well as concentration and so cannot be
    probed on an arbitrary concentration array. The runtime check on
    the largest diffusivity actually seen still applies, so a hint that
    is too small is caught rather than silently accepted.

    The update applies eq 7.42 at every interior node with face
    diffusivities averaged from the two neighboring nodes. The step
    count is set so the eq 7.38 limit r = D dt / dx^2 <= 1/2 holds for
    the largest diffusivity attainable, taken over concentrations from
    zero to the largest value present, which the maximum principle
    keeps as a bound for the whole run when D increases with C. The
    largest diffusivity actually seen is tracked and checked.

    Returns (profile, info); info carries n_steps, dt_s and r_max.
    """
    x = np.asarray(x_um, dtype=float)
    c = np.asarray(c0_cm3, dtype=float).copy()
    dx_um = x[1] - x[0]
    if not np.allclose(np.diff(x), dx_um):
        raise ValueError("solver expects a uniform grid")
    dx_cm = dx_um * 1e-4

    if surface_c_cm3 is not None:
        c[0] = float(surface_c_cm3)

    fixed = None
    if d_fixed_cm2s is not None:
        fixed = np.asarray(d_fixed_cm2s, dtype=float)
        if fixed.shape != x.shape:
            raise ValueError("d_fixed_cm2s must match the grid shape")
        d_of_c = lambda _c: fixed

    # Eq 7.38 stability, against the largest D the run can reach. The
    # probe spans zero up to the largest concentration in play, which
    # contains the maximum for any model that rises with C. A fixed
    # depth profile has its maximum outright.
    if fixed is not None:
        d_max = float(fixed.max())
    elif d_max_hint_cm2s is not None:
        d_max = float(d_max_hint_cm2s)
    else:
        c_top = float(c.max())
        probe = np.linspace(0.0, c_top, 513)
        d_max = float(np.max(d_of_c(probe)))
        d_max = max(d_max, float(np.max(d_of_c(c))))
    if d_max <= 0.0:
        raise ValueError("d_of_c returned no positive diffusivity")
    dt_max = 0.5 * dx_cm ** 2 / d_max
    n_steps = max(1, int(np.ceil(time_s / dt_max)))
    dt = time_s / n_steps
    coef = dt / dx_cm ** 2

    d_seen = 0.0
    for _ in range(n_steps):
        d = d_of_c(c)
        d_seen = max(d_seen, float(d.max()))
        face = 0.5 * (d[:-1] + d[1:])
        c_new = c.copy()
        # Eq 7.42 at the interior nodes. The change at a node is the
        # difference between the flux in and the flux out. At constant D
        # the bracket collapses back to eq 7.37.
        c_new[1:-1] = c[1:-1] + coef * (
            face[:-1] * (c[:-2] - c[1:-1])
            + face[1:] * (c[2:] - c[1:-1]))
        # Mirror ghosts at both ends, same as solver.py. A surface pin,
        # if requested, overwrites the surface node afterwards.
        c_new[0] = c[0] + coef * 2.0 * face[0] * (c[1] - c[0])
        c_new[-1] = c[-1] + coef * 2.0 * face[-1] * (c[-2] - c[-1])
        if surface_c_cm3 is not None:
            c_new[0] = float(surface_c_cm3)
        c = c_new

    r_seen = d_seen * dt / dx_cm ** 2
    if r_seen > 0.5 * (1.0 + 1e-9):
        raise RuntimeError(
            "eq 7.38 limit exceeded during the run; d_of_c is not "
            "bounded by its value over the probed concentration range")
    return c, {"n_steps": n_steps, "dt_s": dt, "r_max": r_seen}


# Self-tests: eq 7.41 limits, agreement with solver.py at constant D,
# the eq 7.26 and 7.27 closed forms, the figure 7.18 caption claim, and
# the shape statements behind figure 7.19.
def _selftest(check=lambda label: None):
    """Legacy numbered self-test; check(label) is called as each numbered check starts."""
    print(constants.banner())  # I2: every run names its constants mode
    from .diffusivity import set_banner
    print(set_banner())  # I3: and its diffusivity set
    from scipy.special import erfc as sp_erfc

    from .solver import diffuse

    ni = NI_1000C
    tc = 1000.0

    check("1")
    # Test 1: eq 7.41 limits. h(0) = 1 exactly, h approaches but never
    # reaches the eq 7.41 bound of 2, h(ni) = 1 + 1/sqrt(5) from the
    # closed form, and h rises throughout.
    h_lo = float(h_factor(0.0, ni))
    h_hi = float(h_factor(1e22, ni))
    h_ni = float(h_factor(ni, ni))
    grid = h_factor(np.logspace(15, 22, 200), ni)
    print(f"(1) h(0) = {h_lo:.6f}, h(ni) = {h_ni:.6f} "
          f"(1 + 1/sqrt(5) = {1.0 + 5.0 ** -0.5:.6f}), "
          f"h(1e22) = {h_hi:.6f} (bound 2)")
    assert h_lo == 1.0
    assert abs(h_ni - (1.0 + 5.0 ** -0.5)) < 1e-12
    assert 1.999 < h_hi < 2.0
    assert np.all(np.diff(grid) > 0.0) and grid.max() < 2.0

    check("2")
    # Test 2: at constant D this should match solver.py exactly, since
    # the two schemes are algebraically identical there. Same buried
    # Gaussian problem. Agreement to rounding, dose conserved.
    x = np.linspace(0.0, 0.8, 1601)
    drp0, rp0, dose = 0.05, 0.40, 1e14
    c0 = dose / (np.sqrt(2.0 * np.pi) * drp0 * 1e-4) * np.exp(
        -0.5 * ((x - rp0) / drp0) ** 2)
    d_b = _component("boron", "D0", tc) + _component("boron", "Dp", tc)
    c_ref, _ = diffuse(x, c0, d_b, 600.0)
    c_var, info = diffuse_variable(x, c0, lambda c: np.full_like(
        np.asarray(c, float), d_b), 600.0)
    worst = float(np.max(np.abs(c_var - c_ref))) / float(c_ref.max())
    q_gap = abs(np.trapezoid(c_var, x) - np.trapezoid(c0, x)) \
        / np.trapezoid(c0, x)
    print(f"(2) constant-D limit: worst profile difference {worst:.1e} relative, "
          f"dose drift {q_gap:.1e}, r = {info['r_max']:.3f}")
    assert worst < 1e-8
    assert q_gap < 1e-10

    check("3")
    # Test 3: pinned surface at constant D against the printed closed
    # forms. Eq 7.26 gives Cs erfc(x / (2 sqrt(Dt))), eq 7.27 gives the
    # dose (2 Cs / sqrt(pi)) sqrt(Dt). Cs = 1e20 is
    # the figure 7.19 value; D and t are stated stand-ins.
    cs, d_c, t_c = 1e20, 2.5e-13, 900.0
    xg = np.linspace(0.0, 0.9, 901)
    c_num, _ = diffuse_variable(
        xg, np.zeros_like(xg), lambda c: np.full_like(
            np.asarray(c, float), d_c), t_c, surface_c_cm3=cs)
    diff_len_um = 2.0 * np.sqrt(d_c * t_c) * 1e4
    c_ana = cs * sp_erfc(xg / diff_len_um)
    mask = c_ana > 1e-3 * cs
    rel = float(np.max(np.abs(c_num[mask] - c_ana[mask]) / c_ana[mask]))
    q_num = np.trapezoid(c_num, xg) * 1e-4
    q_ana = 2.0 * cs * np.sqrt(d_c * t_c) / np.sqrt(np.pi)
    print(f"(3) erfc boundary: worst difference from eq 7.26 {rel:.2%} above "
          f"1e-3 Cs; dose {q_num:.4e} vs eq 7.27 {q_ana:.4e} "
          f"({abs(q_num - q_ana) / q_ana:.2%})")
    assert rel < 0.02
    assert abs(q_num - q_ana) / q_ana < 0.01

    check("4")
    # Test 4: the figure 7.18 caption claim, phosphorus side. Box of
    # 2e20 down to 0.1 um read off the figure, 15 min at 1000 C.
    #
    # With field should nearly match no-field-at-double-D, and both
    # should far outrun plain no-field, because h sits at essentially 2
    # anywhere the profile is well above ni.
    xf = np.linspace(0.0, 0.5, 501)
    box = np.where(xf <= 0.1, 2e20, 0.0)
    runs = {}
    for name, field, scale in (("field", True, 1.0),
                               ("nofield", False, 1.0),
                               ("doubled", False, 2.0)):
        dfun = concentration_dependent_d("phosphorus", tc, ni,
                                         field=field, scale=scale)
        runs[name], _ = diffuse_variable(xf, box, dfun, 900.0)
    q_in = np.trapezoid(box, xf)
    cons = max(abs(np.trapezoid(runs[k], xf) - q_in) / q_in
               for k in runs)
    x_at = {k: float(xf[np.where(runs[k] >= 1e19)[0].max()])
            for k in runs}
    h_core = float(h_factor(2e20, ni))
    spread = x_at["field"] - x_at["nofield"]
    mismatch = abs(x_at["doubled"] - x_at["field"])
    print(f"(4) Fig 7.18: h(2e20) = {h_core:.4f}; 1e19 crossings "
          f"field {x_at['field'] * 1e3:.0f} nm, doubled "
          f"{x_at['doubled'] * 1e3:.0f} nm, no field "
          f"{x_at['nofield'] * 1e3:.0f} nm; dose drift {cons:.1e}")
    assert 1.99 < h_core < 2.0
    assert cons < 1e-10
    assert spread > 0.02
    assert mismatch < 0.25 * spread

    check("5")
    # Test 5: the shape claims behind figure 7.19. Constant
    # surface source at Cs = 1e20, run three ways: D constant, D
    # proportional to n/ni, D proportional to (n/ni)^2. All three
    # normalized to the same surface diffusivity, so what is being
    # compared is shape rather than depth. Carrier concentration by the
    # Table 7.3 example convention, n = max(C, ni).
    #
    # Higher powers should flatten the top and sharpen the front, and
    # the constant-D case should stay an erfc.
    #
    # No closed form is printed for the power-law cases, so the
    # assertions state the text's comparative claims and require a
    # strong contrast against the erfc, rather than inventing a
    # flatness threshold. At half the front depth the quadratic case
    # sits near 0.7 Cs, which on the figure's four-decade log axis is
    # the flat top the text describes.
    shapes = {}
    for k in (0, 1, 2):
        dfun = (lambda kk: lambda c: d_c * (
            np.maximum(np.asarray(c, float), ni) / cs) ** kk)(k)
        shapes[k], _ = diffuse_variable(
            xg, np.zeros_like(xg), dfun, t_c, surface_c_cm3=cs)
    flat, width = {}, {}
    for k, c in shapes.items():
        x10 = float(xg[np.where(c >= 0.1 * cs)[0].max()])
        x90 = float(xg[np.where(c >= 0.9 * cs)[0].max()])
        flat[k] = float(np.interp(0.5 * x10, xg, c)) / cs
        width[k] = x10 - x90
    print(f"(5) Fig 7.19 shapes: C(x10/2)/Cs = "
          f"{flat[0]:.2f} / {flat[1]:.2f} / {flat[2]:.2f} and front "
          f"width x10 - x90 = {width[0] * 1e3:.0f} / "
          f"{width[1] * 1e3:.0f} / {width[2] * 1e3:.0f} nm "
          f"for D constant / D n / D n^2")
    assert flat[2] > flat[1] > flat[0]
    assert flat[2] - flat[0] > 0.25
    assert abs(flat[0] - float(sp_erfc(0.5 * 1.1631))) < 0.03
    assert width[0] > width[1] > width[2]
    assert width[2] < 0.5 * width[0]

    print("self-test OK: eq 7.41 limits hold, the eq 7.42 scheme "
          "matches solver.py at constant D and the printed eq 7.26 "
          "and 7.27 closed forms, and both figure claims are "
          "reproduced")


if __name__ == "__main__":
    _selftest()
