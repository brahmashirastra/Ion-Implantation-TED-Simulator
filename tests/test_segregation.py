"""Pytest port of the segregation.py numbered self-test (milestone I1).

One test per numbered check of the legacy `__main__` block, now `implant_diffusion.segregation._selftest`;
the assertions and tolerances run unchanged inside that function (see tests/selftest_harness.py).
"""
import pytest
from selftest_harness import selftest_run

MODULE = "segregation"


@pytest.fixture(scope="module")
def run():
    return selftest_run(MODULE)


def test_segregation_check_1(run):
    run.assert_check_passed("1")


def test_segregation_check_2(run):
    run.assert_check_passed("2")


def test_segregation_check_3(run):
    run.assert_check_passed("3")


def test_segregation_check_4a(run):
    run.assert_check_passed("4a")


def test_segregation_check_4b(run):
    run.assert_check_passed("4b")


def test_segregation_check_5(run):
    run.assert_check_passed("5")


def test_segregation_check_6(run):
    run.assert_check_passed("6")


def test_segregation_check_7(run):
    run.assert_check_passed("7")


def test_segregation_check_8(run):
    run.assert_check_passed("8")


def test_segregation_check_9(run):
    run.assert_check_passed("9")
