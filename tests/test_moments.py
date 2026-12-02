"""Pytest port of the moments.py numbered self-test (milestone I1).

One test per numbered check of the legacy `__main__` block, now `implant_diffusion.moments._selftest`;
the assertions and tolerances run unchanged inside that function (see tests/selftest_harness.py).
"""
import pytest
from selftest_harness import selftest_run

MODULE = "moments"


@pytest.fixture(scope="module")
def run():
    return selftest_run(MODULE)


def test_moments_check_1(run):
    run.assert_check_passed("1")


def test_moments_check_2(run):
    run.assert_check_passed("2")


def test_moments_check_3(run):
    run.assert_check_passed("3")


def test_moments_check_4(run):
    run.assert_check_passed("4")
