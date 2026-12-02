"""Pytest port of the profiles.py numbered self-test (milestone I1).

One test per numbered check of the legacy `__main__` block, now `implant_diffusion.profiles._selftest`;
the assertions and tolerances run unchanged inside that function (see tests/selftest_harness.py).
"""
import pytest
from selftest_harness import selftest_run

MODULE = "profiles"


@pytest.fixture(scope="module")
def run():
    return selftest_run(MODULE)


def test_profiles_check_1(run):
    run.assert_check_passed("1")


def test_profiles_check_2(run):
    run.assert_check_passed("2")


def test_profiles_check_3(run):
    run.assert_check_passed("3")


def test_profiles_check_3b(run):
    run.assert_check_passed("3b")


def test_profiles_check_4(run):
    run.assert_check_passed("4")


def test_profiles_check_4b(run):
    run.assert_check_passed("4b")


def test_profiles_check_4c(run):
    run.assert_check_passed("4c")


def test_profiles_check_4d(run):
    run.assert_check_passed("4d")


def test_profiles_check_4e(run):
    run.assert_check_passed("4e")


def test_profiles_check_4f(run):
    run.assert_check_passed("4f")


def test_profiles_check_4g(run):
    run.assert_check_passed("4g")


def test_profiles_check_4h(run):
    run.assert_check_passed("4h")


def test_profiles_check_4i(run):
    run.assert_check_passed("4i")


def test_profiles_check_4j(run):
    run.assert_check_passed("4j")


def test_profiles_check_4k(run):
    run.assert_check_passed("4k")


def test_profiles_check_5(run):
    run.assert_check_passed("5")
