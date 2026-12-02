"""Pytest port of the ted.py numbered self-test (milestone I1).

One test per numbered check of the legacy `__main__` block, now `implant_diffusion.ted._selftest`;
the assertions and tolerances run unchanged inside that function (see tests/selftest_harness.py).
"""
import pytest
from selftest_harness import selftest_run

MODULE = "ted"


@pytest.fixture(scope="module")
def run():
    return selftest_run(MODULE)


def test_ted_check_1(run):
    run.assert_check_passed("1")


def test_ted_check_2(run):
    run.assert_check_passed("2")


def test_ted_check_3(run):
    run.assert_check_passed("3")


def test_ted_check_4(run):
    run.assert_check_passed("4")


def test_ted_check_5(run):
    run.assert_check_passed("5")


def test_ted_check_6(run):
    run.assert_check_passed("6")


def test_ted_check_7(run):
    run.assert_check_passed("7")
