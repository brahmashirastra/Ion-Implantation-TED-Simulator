"""Milestone I6 (specs/I6_fvm_solver.md): graded finite-volume Crank-Nicolson solver.

Benchmark rows: dose conservation (1e-12 relative), agreement with the explicit solver (1e-6 of peak),
eqs 7.26-7.27 constant-surface closed forms and the eq 8.9 Gaussian spreading law (0.01 %, the explicit
solver's stated figure; spec Acceptance T-I6-1), Picard non-convergence raises. Interface error rows and the
legacy entry point follow. Inputs reuse the stand-ins of the legacy self-tests (solver.py test 1,
extrinsic.py test 3) and the F8 prototype grid (tests/fvm_reference.py).
"""
import numpy as np
import pytest
from fvm_reference import D_UM2_PER_S_IN_CM2_S, F8_T, f8_box, f8_faces_um
from scipy.special import erfc

from implant_diffusion import solver
from implant_diffusion.diffusivity import intrinsic_diffusivity
from implant_diffusion.moments import measure_moments
from implant_diffusion.solvers import Grid, PicardNotConvergedError, diffuse_fvm, diffuse_legacy

# solver.py self-test 1: buried Gaussian, boron at 1000 C (icf set, exact mode), 600 s.
RP0, DRP0, DOSE, T_ANNEAL = 0.40, 0.05, 1e14, 600.0
# extrinsic.py self-test 3: Cs 1e20 (Fig 7.19 value), D 2.5e-13 and t 900 s (stated stand-ins).
CS, D_CS, T_CS = 1e20, 2.5e-13, 900.0


def _gaussian(x):
    return DOSE / (np.sqrt(2.0 * np.pi) * DRP0 * 1e-4) * np.exp(-0.5 * ((x - RP0) / DRP0) ** 2)


def test_fvm_dose_conserved():
    """Benchmark: dose sum h_i C_i constant to 1e-12 relative on a graded grid with no-flux ends, for constant,
    cell-array and concentration-dependent (Picard) diffusivity, every start-up."""
    grid = Grid.from_faces(f8_faces_um())
    c0 = f8_box(grid.centres_um) * 1e19 + 1e15
    d0 = D_UM2_PER_S_IN_CM2_S
    cases = [d0, d0 * (1.0 + grid.centres_um ** 2), lambda c: d0 * (1.0 + c / 1e19)]
    for d in cases:
        for startup in ("giles4", "rannacher2", "none"):
            c, info = diffuse_fvm(grid, c0, d, F8_T, 64, startup=startup)
            q0, q1 = grid.dose_cm2(c0), grid.dose_cm2(c)
            assert abs(q1 - q0) / q0 <= 1e-12, (startup, q0, q1)
            assert info["dose_in_cm2"] == q0


def test_fvm_matches_explicit_constant_D():
    """Benchmark: constant D on a uniform grid, the FVM result agrees with the explicit solver to 1e-6 of peak
    (Vol I ch03 "Boundaries and coupling"). Cell centres sit on the explicit nodes."""
    dx = 0.0001
    x = np.linspace(0.0, 0.8, int(round(0.8 / dx)) + 1)
    c0 = _gaussian(x)
    d = intrinsic_diffusivity("boron", 1000.0)
    c_ex, _ = diffuse_legacy(x, c0, d, T_ANNEAL)
    grid = Grid.from_faces(np.concatenate([[x[0] - dx / 2], 0.5 * (x[1:] + x[:-1]), [x[-1] + dx / 2]]))
    assert np.allclose(grid.centres_um, x, rtol=0, atol=1e-12)
    c_fvm, _ = diffuse_fvm(grid, c0, d, T_ANNEAL, 400)
    assert np.max(np.abs(c_fvm - c_ex)) <= 1e-6 * c_ex.max()


def test_fvm_constant_surface_erfc_and_dose():
    """Benchmark: surface held at Cs, eq 7.26 C = Cs erfc(x / 2 sqrt(Dt)) to 0.01 % above 1e-3 Cs and eq 7.27
    Q = 2 Cs sqrt(Dt / pi) to 0.01 % (the explicit solver's stated figure, spec Acceptance)."""
    grid = Grid.uniform(0.0, 2.0, 4000)
    c, info = diffuse_fvm(grid, np.zeros(grid.n_cells), D_CS, T_CS, 2000,
                          bc={"kind": "constant_surface", "c_s_cm3": CS})
    assert info["bc"] == "constant_surface"
    c_ana = CS * erfc(grid.centres_um / (2.0 * np.sqrt(D_CS * T_CS) * 1e4))
    mask = c_ana > 1e-3 * CS
    rel = np.max(np.abs(c[mask] - c_ana[mask]) / c_ana[mask])
    assert rel <= 1e-4, rel
    q_ana = 2.0 * CS * np.sqrt(D_CS * T_CS / np.pi)
    assert abs(grid.dose_cm2(c) - q_ana) / q_ana <= 1e-4


def test_fvm_gaussian_spreading():
    """Benchmark: a buried Gaussian spreads to dRp^2 + 2 D t (eq 8.9 spreading law; solver.py test 2) to 0.01 %,
    and stays symmetric."""
    grid = Grid.uniform(0.0, 0.8, 1600)
    d = intrinsic_diffusivity("boron", 1000.0)
    c, _ = diffuse_fvm(grid, _gaussian(grid.centres_um), d, T_ANNEAL, 200)
    mom = measure_moments(grid.centres_um, c)
    pred = np.sqrt(DRP0 ** 2 + 2.0 * d * T_ANNEAL * 1e8)
    assert abs(mom["dRp_um"] - pred) / pred <= 1e-4
    assert abs(mom["gamma"]) < 1e-6


def test_picard_nonconvergence_raises():
    """Interface: a Picard iteration that does not reach 1e-8 within 20 iterations raises, no silent return."""
    grid = Grid.uniform(0.0, 0.1, 50)
    c0 = 1e18 * np.exp(-((grid.centres_um - 0.05) / 0.01) ** 2)

    def jumpy(c):           # diffusivity that jumps with tiny changes of C: Picard cannot settle
        return 1e-13 * (1.5 + np.sin(1e-3 * c))

    with pytest.raises(PicardNotConvergedError, match="20"):
        diffuse_fvm(grid, c0, jumpy, 100.0, 4)
    # a smooth D(C) converges and reports its iteration count
    c, info = diffuse_fvm(grid, c0, lambda c: 1e-14 * (1.0 + c / 1e18), 100.0, 4)
    assert 1 <= info["picard_iterations_max"] <= 20


def test_grid_and_input_refusals():
    """Interface errors: non-monotone grid; legacy solver refuses a non-uniform grid; bad start-up, step count,
    boundary kind, D shape or sign."""
    with pytest.raises(ValueError, match="increasing"):
        Grid.from_faces([0.0, 0.2, 0.1, 0.3])
    with pytest.raises(ValueError, match="uniform"):
        diffuse_legacy(np.array([0.0, 0.1, 0.3, 0.4]), np.ones(4), 1e-14, 10.0)
    grid = Grid.uniform(0.0, 1.0, 10)
    c0 = np.ones(10)
    with pytest.raises(ValueError, match="startup"):
        diffuse_fvm(grid, c0, 1e-14, 10.0, 4, startup="rannacher3")
    with pytest.raises(ValueError, match="n_steps"):
        diffuse_fvm(grid, c0, 1e-14, 10.0, 1, startup="giles4")
    with pytest.raises(ValueError, match="boundary"):
        diffuse_fvm(grid, c0, 1e-14, 10.0, 4, bc={"kind": "dirichlet"})
    with pytest.raises(ValueError, match="cell"):
        diffuse_fvm(grid, c0, np.ones(9) * 1e-14, 10.0, 4)
    with pytest.raises(ValueError, match="non-negative"):
        diffuse_fvm(grid, c0, -1e-14, 10.0, 4)
    with pytest.raises(ValueError, match="shape"):
        diffuse_fvm(grid, np.ones(9), 1e-14, 10.0, 4)


def test_segregation_bc_limits():
    """Robin boundary (eq 7.49 flux h (C/m - C_ox), oxide side fixed): h = 0 is the no-flux result exactly;
    with C_ox = 0 dose leaves through the surface; a fast interface approaches the held surface m C_ox.
    Design-choice checks of the boundary as data (D-20)."""
    grid = Grid.uniform(0.0, 0.5, 250)
    c0 = 1e18 * np.exp(-((grid.centres_um - 0.05) / 0.02) ** 2)
    d = 1e-13
    c_nf, _ = diffuse_fvm(grid, c0, d, 600.0, 100)
    c_h0, _ = diffuse_fvm(grid, c0, d, 600.0, 100, bc={"kind": "segregation", "h_cm_s": 0.0, "m": 10.0,
                                                       "c_oxide_cm3": 0.0})
    assert np.array_equal(c_nf, c_h0)
    c_out, _ = diffuse_fvm(grid, c0, d, 600.0, 100, bc={"kind": "segregation", "h_cm_s": 1e-6, "m": 10.0,
                                                        "c_oxide_cm3": 0.0})
    assert grid.dose_cm2(c_out) < grid.dose_cm2(c0)
    c_fast, _ = diffuse_fvm(grid, np.zeros(250), d, 600.0, 200, bc={"kind": "segregation", "h_cm_s": 1e6,
                                                                     "m": 10.0, "c_oxide_cm3": 1e17})
    c_held, _ = diffuse_fvm(grid, np.zeros(250), d, 600.0, 200, bc={"kind": "constant_surface",
                                                                     "c_s_cm3": 1e18})
    assert np.max(np.abs(c_fast - c_held)) <= 1e-3 * 1e18


def test_legacy_entry_point_is_solver_diffuse():
    """diffuse_legacy is the explicit solver of solver.py, unchanged (verification reference)."""
    x = np.linspace(0.0, 0.8, 401)
    c0 = _gaussian(x)
    d = intrinsic_diffusivity("boron", 1000.0)
    a, ia = diffuse_legacy(x, c0, d, 60.0)
    b, ib = solver.diffuse(x, c0, d, 60.0)
    assert np.array_equal(a, b) and ia == ib
