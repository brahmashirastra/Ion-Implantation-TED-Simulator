"""Milestone I6 (specs/I6_fvm_solver.md): Rannacher start-up rows on the Vol I ch03 F8 prototype problem.

Expected values: own calc tcad-plan `figures/src/F8_rannacher.py` (Vol I ch03 Fig F8, tab:imp:rannacher).
Tolerances: stated floors, or the spec Acceptance (T-I6-1 resolved: T2 on the quoted value).
"""
import numpy as np
import pytest
from fvm_reference import D_UM2_PER_S_IN_CM2_S, F8_T, f8_box, f8_faces_um, semi_discrete_exact

from implant_diffusion.solvers import Grid, diffuse_fvm

D = 1.0 * D_UM2_PER_S_IN_CM2_S


@pytest.fixture(scope="module")
def problem():
    grid = Grid.from_faces(f8_faces_um())
    c0 = f8_box(grid.centres_um)
    exact = semi_discrete_exact(grid.faces_um, c0, D, F8_T)
    return grid, c0, exact


def _run(problem, n, startup):
    grid, c0, _ = problem
    c, _ = diffuse_fvm(grid, c0, D, F8_T, n, startup=startup)
    return c


def test_prototype_grid_is_the_f8_grid(problem):
    grid, c0, _ = problem
    assert grid.n_cells == 78
    assert abs(grid.widths_um.min() - 0.002) < 1e-12
    assert int(c0.sum()) == 20


def test_box_profile_min_c_nonnegative_with_four_half_steps(problem):
    """Benchmark: min C after n = 4 with four BE half-steps >= -1e-12 (prototype 0.0000); two half-steps too."""
    assert _run(problem, 4, "giles4").min() >= -1e-12
    assert _run(problem, 4, "rannacher2").min() >= -1e-12


def test_plain_cn_goes_negative_guard(problem):
    """Benchmark: plain CN after n = 4 gives about -0.035 (prototype -0.0349); T2: -0.035 +/- 0.0005."""
    m = _run(problem, 4, "none").min()
    assert abs(m - (-0.035)) <= 0.0005


def _errors(problem, startup, ns):
    _, _, exact = problem
    return np.array([np.abs(_run(problem, n, startup) - exact).max() for n in ns])


def test_rannacher_error_order_two_on_graded_grid(problem):
    """Benchmark: observed time order with four half-steps >= 1.8 below the stiff threshold, i.e. from
    n = 8 -> 16 on (prototype 2.0); class T7 floor."""
    ns = np.array([8, 16, 32, 64, 128, 256, 512, 1024])
    err = _errors(problem, "giles4", ns)
    orders = np.diff(np.log(err)) / np.diff(np.log(1.0 / ns))
    assert np.all(orders >= 1.8), orders


def test_four_vs_two_half_step_error_ratio_fine_dt(problem):
    """Benchmark: at fine dt the four-half-step error is about 3.8 times the two-half-step error
    (prototype, n = 1024); T2: 3.8 +/- 0.05."""
    for n in (512, 1024):
        r = _errors(problem, "giles4", [n])[0] / _errors(problem, "rannacher2", [n])[0]
        assert abs(r - 3.8) <= 0.05, (n, r)


@pytest.mark.skip(reason="T-I6-1 (spec Acceptance): the n=1024 error table is reproduced by the prototype script "
                         "F8_rannacher.py only; the engine asserts the order and ratio rows")
def test_error_table_n1024_matches_prototype(problem):
    expected = {"none": 4.2e-8, "rannacher2": 1.7e-8, "giles4": 6.6e-8}
    for startup, e in expected.items():
        assert abs(_errors(problem, startup, [1024])[0] - e) <= 0.05e-8
