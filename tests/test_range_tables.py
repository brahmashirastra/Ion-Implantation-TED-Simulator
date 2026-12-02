"""Pytest port of the range_tables.py numbered self-test (milestone I1).

One test per numbered check of the legacy `__main__` block, now `implant_diffusion.range_tables._selftest`;
the assertions and tolerances run unchanged inside that function (see tests/selftest_harness.py).
"""
import pytest
from selftest_harness import selftest_run

MODULE = "range_tables"


@pytest.fixture(scope="module")
def run():
    return selftest_run(MODULE)


def test_range_tables_check_1(run):
    run.assert_check_passed("1")


def test_range_tables_check_2(run):
    run.assert_check_passed("2")


def test_range_tables_check_3(run):
    run.assert_check_passed("3")


def test_range_tables_check_4(run):
    run.assert_check_passed("4")


def test_range_tables_check_5(run):
    run.assert_check_passed("5")


def test_range_tables_check_6(run):
    run.assert_check_passed("6")


def test_range_tables_check_7(run):
    run.assert_check_passed("7")


def test_range_tables_check_8(run):
    run.assert_check_passed("8")


def test_range_tables_check_9(run):
    run.assert_check_passed("9")


def test_range_tables_check_10(run):
    run.assert_check_passed("10")


def test_range_tables_check_15(run):
    run.assert_check_passed("15")


def test_range_tables_check_11(run):
    run.assert_check_passed("11")


def test_range_tables_check_12(run):
    run.assert_check_passed("12")


def test_range_tables_check_13(run):
    run.assert_check_passed("13")


def test_range_tables_check_13b(run):
    run.assert_check_passed("13b")


def test_range_tables_check_19(run):
    run.assert_check_passed("19")


def test_range_tables_check_21(run):
    run.assert_check_passed("21")


def test_range_tables_check_23(run):
    run.assert_check_passed("23")


def test_range_tables_check_20(run):
    run.assert_check_passed("20")


def test_range_tables_check_14(run):
    run.assert_check_passed("14")


def test_range_tables_check_16(run):
    run.assert_check_passed("16")


def test_range_tables_check_18(run):
    run.assert_check_passed("18")


def test_range_tables_check_17(run):
    run.assert_check_passed("17")
