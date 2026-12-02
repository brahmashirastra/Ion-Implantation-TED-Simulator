"""Pytest port of the ted_anneal.py numbered self-test (milestone I1).

One test per numbered check of the legacy `__main__` block, now `implant_diffusion.ted_anneal._selftest`;
the assertions and tolerances run unchanged inside that function (see tests/selftest_harness.py).
"""
import pytest
from selftest_harness import selftest_run

MODULE = "ted_anneal"


@pytest.fixture(scope="module")
def run():
    return selftest_run(MODULE)


def test_ted_anneal_check_1(run):
    run.assert_check_passed("1")


def test_ted_anneal_check_2(run):
    run.assert_check_passed("2")


def test_ted_anneal_check_3(run):
    run.assert_check_passed("3")


def test_ted_anneal_check_4(run):
    run.assert_check_passed("4")


def test_ted_anneal_check_5(run):
    run.assert_check_passed("5")


def test_ted_anneal_check_6(run):
    run.assert_check_passed("6")


def test_ted_anneal_check_7(run):
    run.assert_check_passed("7")


def test_ted_anneal_check_8(run):
    run.assert_check_passed("8")


def test_ted_anneal_check_9(run):
    run.assert_check_passed("9")


def test_ted_anneal_check_10(run):
    run.assert_check_passed("10")


def test_ted_anneal_check_11(run):
    run.assert_check_passed("11")


def test_ted_anneal_check_12(run):
    run.assert_check_passed("12")


def test_ted_anneal_check_13(run):
    run.assert_check_passed("13")


def test_ted_anneal_check_14(run):
    run.assert_check_passed("14")


def test_ted_anneal_check_15(run):
    run.assert_check_passed("15")
