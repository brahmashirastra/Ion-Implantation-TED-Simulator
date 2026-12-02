"""Pytest port of the solver.py numbered self-test (milestone I1).

One test per numbered check of the legacy `__main__` block, now `implant_diffusion.solver._selftest`;
the assertions and tolerances run unchanged inside that function (see tests/selftest_harness.py).
"""
import pytest
from selftest_harness import selftest_run

MODULE = "solver"


@pytest.fixture(scope="module")
def run():
    return selftest_run(MODULE)


def test_solver_check_1(run):
    run.assert_check_passed("1")


def test_solver_check_2(run):
    run.assert_check_passed("2")


def test_solver_check_3(run):
    run.assert_check_passed("3")
