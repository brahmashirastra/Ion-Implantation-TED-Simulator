"""
solvers/fvm.py

Graded finite-volume Crank-Nicolson diffusion solver with a backward-Euler start-up (milestone I6,
specs/I6_fvm_solver.md; Vol I ch03 sec:imp:solvers).

  Eq 2  Cell-centred finite volumes on cell widths h_i, face spacing Delta_{i+1/2} = (h_i + h_{i+1}) / 2,
        F_{i+1/2} = -D_{i+1/2} (C_{i+1} - C_i) / Delta_{i+1/2}, D_{i+1/2} the harmonic mean of the two cells
        (own derivation, Vol I ch03). Zero-flux ends make sum h_i C_i telescope-conserved.
  Eq 3  Crank-Nicolson (I - dt/2 L) C^{n+1} = (I + dt/2 L) C^n, written as
        (M - dt/2 A^{n+1}) C^{n+1} = (M + dt/2 A^n) C^n + dt/2 (b^{n+1} + b^n), M = diag(h), L = M^-1 A.
  Eq 4  Start-up: four backward-Euler steps of dt/2 replace the first two CN steps ("giles4", default,
        giles2006, C-32); two BE steps of dt/2 replace the first CN step ("rannacher2", rannacher1984);
        "none" is plain CN (kept as the guard against a start-up that does nothing).
  Eq 5  D = D(C): Picard iteration on the face diffusivities, relative tolerance 1e-8 in the max norm, at
        most 20 iterations; not converged raises PicardNotConvergedError (spec, design choice).

Boundaries as data, at the surface face (x = faces[0]); the far face is always no-flux:
  {"kind": "no_flux"} (default)
  {"kind": "constant_surface", "c_s_cm3": Cs}       surface face held at Cs (eq 7.26 form)
  {"kind": "segregation", "h_cm_s": h, "m": m, "c_oxide_cm3": C_ox}
        Robin flux out of the silicon, eq 7.49 F = h (C_b / m - C_ox), with the oxide side held fixed and the
        face value C_b eliminated through the half cell (D-20).

Units: x um, t s, D cm^2/s, C cm^-3; widths go to cm (factor 1e-4) inside the operator and the dose.
Each step solves one symmetric tridiagonal system (scipy.linalg.solve_banded, O(N)).
"""

from __future__ import annotations

import numpy as np
from scipy.linalg import solve_banded

UM_TO_CM = 1e-4
PICARD_REL_TOL = 1e-8        # spec Parameters, design choice (Vol I ch03 "New solver")
PICARD_MAX_ITER = 20         # spec Parameters, design choice
STARTUP_HALF_STEPS = {"giles4": 4, "rannacher2": 2, "none": 0}   # BE half-steps; giles2006, rannacher1984
DEFAULT_STARTUP = "giles4"   # C-32 (settled)
BC_KINDS = ("no_flux", "constant_surface", "segregation")


class PicardNotConvergedError(RuntimeError):
    """Picard iteration on D(C) did not reach the tolerance within the iteration cap."""


class Grid:
    """Cell-centred 1D grid from strictly increasing face positions in um."""

    def __init__(self, faces_um):
        f = np.asarray(faces_um, dtype=float)
        if f.ndim != 1 or f.size < 3:
            raise ValueError("a grid needs at least three faces (two cells)")
        if not np.all(np.diff(f) > 0.0):
            raise ValueError("grid faces must be strictly increasing (non-monotone grid refused)")
        self.faces_um = f
        self.widths_um = np.diff(f)
        self.centres_um = 0.5 * (f[1:] + f[:-1])
        self.n_cells = self.widths_um.size

    @classmethod
    def from_faces(cls, faces_um):
        return cls(faces_um)

    @classmethod
    def uniform(cls, x0_um, x1_um, n_cells):
        return cls(np.linspace(float(x0_um), float(x1_um), int(n_cells) + 1))

    def dose_cm2(self, c_cm3):
        """sum h_i C_i, cm^-2 (the conserved quantity of eq 2)."""
        return float(np.sum(self.widths_um * UM_TO_CM * np.asarray(c_cm3, dtype=float)))


def _cell_diffusivity(d, c, n):
    dc = np.asarray(d(c) if callable(d) else d, dtype=float)
    if dc.ndim == 0:
        dc = np.full(n, float(dc))
    if dc.shape != (n,):
        raise ValueError(f"diffusivity must be a scalar or one value per cell ({n}), got shape {dc.shape}")
    if not np.all(np.isfinite(dc)) or np.any(dc < 0.0):
        raise ValueError("diffusivity must be finite and non-negative")
    return dc


def _harmonic(a, b):
    s = a + b
    out = np.zeros_like(s)
    np.divide(2.0 * a * b, s, out=out, where=s > 0.0)
    return out


def _parse_bc(bc):
    if bc is None:
        bc = {"kind": "no_flux"}
    if isinstance(bc, str):
        bc = {"kind": bc}
    kind = bc.get("kind")
    if kind not in BC_KINDS:
        raise ValueError(f"unknown boundary kind {kind!r}; accepted: {', '.join(BC_KINDS)}")
    if kind == "constant_surface" and "c_s_cm3" not in bc:
        raise ValueError("constant_surface boundary needs c_s_cm3")
    if kind == "segregation":
        missing = [k for k in ("h_cm_s", "m", "c_oxide_cm3") if k not in bc]
        if missing:
            raise ValueError(f"segregation boundary needs {', '.join(missing)}")
        if float(bc["h_cm_s"]) < 0.0 or not float(bc["m"]) > 0.0:
            raise ValueError("segregation boundary needs h_cm_s >= 0 and m > 0")
    return dict(bc)


def _operator(grid, dc, bc):
    """
    Face conductances g_{i+1/2} = D_{i+1/2} / Delta_{i+1/2} (cm/s) and the surface boundary pair
    (g_b, c_b): the surface face adds g_b (c_b - C_0) to cell 0.
    """
    h_cm = grid.widths_um * UM_TO_CM
    delta_cm = 0.5 * (h_cm[1:] + h_cm[:-1])
    g = _harmonic(dc[:-1], dc[1:]) / delta_cm
    kind = bc["kind"]
    if kind == "no_flux":
        return g, 0.0, 0.0
    a = dc[0] / (0.5 * h_cm[0])              # half-cell conductance to the surface face
    if kind == "constant_surface":
        return g, a, float(bc["c_s_cm3"])
    hm = float(bc["h_cm_s"]) / float(bc["m"])
    g_b = 0.0 if hm == 0.0 or a == 0.0 else a * hm / (a + hm)
    return g, g_b, float(bc["m"]) * float(bc["c_oxide_cm3"])


def _apply(g, g_b, c):
    """A C for the tridiagonal operator without the boundary source."""
    flux = g * (c[1:] - c[:-1])
    out = np.zeros_like(c)
    out[:-1] += flux
    out[1:] -= flux
    out[0] -= g_b * c[0]
    return out


def _solve(m_cm, g, g_b, coef, rhs):
    """Solve (M - coef A) x = rhs, A symmetric tridiagonal with the surface term on the diagonal."""
    n = m_cm.size
    diag = m_cm.copy()
    diag[:-1] += coef * g
    diag[1:] += coef * g
    diag[0] += coef * g_b
    ab = np.zeros((3, n))
    ab[0, 1:] = -coef * g
    ab[1] = diag
    ab[2, :-1] = -coef * g
    return solve_banded((1, 1), ab, rhs)


def _step(grid, m_cm, d, c, dt, theta, bc, nonlinear):
    """One theta step (theta 1: backward Euler; theta 1/2: Crank-Nicolson). Returns (C^{n+1}, iterations)."""
    n = grid.n_cells
    g0, gb0, cb0 = _operator(grid, _cell_diffusivity(d, c, n), bc)
    explicit = m_cm * c + (1.0 - theta) * dt * _apply(g0, gb0, c)
    explicit[0] += (1.0 - theta) * dt * gb0 * cb0
    if not nonlinear:
        rhs = explicit.copy()
        rhs[0] += theta * dt * gb0 * cb0
        return _solve(m_cm, g0, gb0, theta * dt, rhs), 0
    guess = c
    for it in range(1, PICARD_MAX_ITER + 1):
        g1, gb1, cb1 = _operator(grid, _cell_diffusivity(d, guess, n), bc)
        rhs = explicit.copy()
        rhs[0] += theta * dt * gb1 * cb1
        new = _solve(m_cm, g1, gb1, theta * dt, rhs)
        scale = float(np.max(np.abs(new)))
        change = float(np.max(np.abs(new - guess)))
        guess = new
        if change <= PICARD_REL_TOL * scale:
            return new, it
    raise PicardNotConvergedError(
        f"Picard iteration on D(C) did not reach relative change {PICARD_REL_TOL:g} within "
        f"{PICARD_MAX_ITER} iterations (last relative change {change / scale if scale else change:.3g})")


def diffuse_fvm(grid, c0_cm3, d_cm2s, t_s, n_steps, startup=DEFAULT_STARTUP, bc=None):
    """
    Anneal c0 on `grid` for t_s seconds in n_steps steps of dt = t_s / n_steps.

    d_cm2s: a scalar, one value per cell, or a callable C -> per-cell D (Picard iteration, eq 5); faces take
    the harmonic mean of the two cells. startup: "giles4" (default: four BE half-steps replace the first two
    CN steps, needs n_steps >= 2), "rannacher2" (two BE half-steps replace the first CN step) or "none".
    bc: boundary at the surface face as data (module docstring); the far face is no-flux.

    Returns (C, info); info: n_steps, dt_s, startup, be_half_steps, bc, picard_iterations_max, dose_in_cm2,
    dose_out_cm2 (sum h_i C_i, cm^-2).
    """
    if not isinstance(grid, Grid):
        grid = Grid(grid)
    c = np.asarray(c0_cm3, dtype=float).copy()
    if c.shape != (grid.n_cells,):
        raise ValueError(f"c0 shape {c.shape} does not match the grid ({grid.n_cells} cells)")
    if startup not in STARTUP_HALF_STEPS:
        raise ValueError(f"unknown startup {startup!r}; accepted: {', '.join(STARTUP_HALF_STEPS)}")
    n_steps = int(n_steps)
    half_steps = STARTUP_HALF_STEPS[startup]
    replaced = half_steps // 2
    if n_steps < max(1, replaced):
        raise ValueError(f"startup {startup} replaces {replaced} CN steps; n_steps must be >= {max(1, replaced)}")
    if not float(t_s) > 0.0:
        raise ValueError("t_s must be positive")
    bc = _parse_bc(bc)
    nonlinear = callable(d_cm2s)
    _cell_diffusivity(d_cm2s, c, grid.n_cells)          # validate shape and sign before stepping
    m_cm = grid.widths_um * UM_TO_CM
    dt = float(t_s) / n_steps
    q_in = grid.dose_cm2(c)
    it_max = 0
    for _ in range(half_steps):
        c, it = _step(grid, m_cm, d_cm2s, c, 0.5 * dt, 1.0, bc, nonlinear)
        it_max = max(it_max, it)
    for _ in range(n_steps - replaced):
        c, it = _step(grid, m_cm, d_cm2s, c, dt, 0.5, bc, nonlinear)
        it_max = max(it_max, it)
    info = {"n_steps": n_steps, "dt_s": dt, "startup": startup, "be_half_steps": half_steps,
            "bc": bc["kind"], "picard_iterations_max": it_max, "dose_in_cm2": q_in,
            "dose_out_cm2": grid.dose_cm2(c)}
    return c, info
