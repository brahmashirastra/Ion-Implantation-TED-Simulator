"""Pytest port of the diffusivity.py numbered self-test (milestone I1).

One test per numbered check of the legacy `__main__` block, now `implant_diffusion.diffusivity._selftest`;
the assertions and tolerances run unchanged inside that function (see tests/selftest_harness.py).
"""
import pytest
from selftest_harness import selftest_run

MODULE = "diffusivity"


@pytest.fixture(scope="module")
def run():
    return selftest_run(MODULE)


def test_diffusivity_check_1(run):
    run.assert_check_passed("1")


def test_diffusivity_check_2(run):
    run.assert_check_passed("2")


def test_diffusivity_check_3(run):
    run.assert_check_passed("3")


def test_diffusivity_check_4(run):
    run.assert_check_passed("4")


def test_diffusivity_check_5(run):
    run.assert_check_passed("5")


def test_diffusivity_check_6(run):
    run.assert_check_passed("6")


def test_diffusivity_check_7(run):
    run.assert_check_passed("7")


def test_diffusivity_check_8(run):
    run.assert_check_passed("8")


def test_diffusivity_check_9(run):
    run.assert_check_passed("9")


def test_diffusivity_check_10(run):
    run.assert_check_passed("10")


# Milestone I2 (specs/I2_constants_modes.md, Benchmarks). Book rows: class T3 (2.5 %, Vol I ch05 I2) in
# `book_examples`; the exact-mode row: class T2 (Acceptance 2026-12-02, T-I2-1).

def _components_as_1000c():
    from implant_diffusion.diffusivity import _component, intrinsic_diffusivity
    return _component("arsenic", "D0", 1000.0), _component("arsenic", "Dm", 1000.0), \
        intrinsic_diffusivity("arsenic", 1000.0)


def test_book_example_as_1000C_total_1p43e_15():
    # benchmark: plummer2023icf Table 7.3 example p.333 (registry diff.icf.example.As.1e18, verified-image)
    from implant_diffusion import constants
    with constants.mode("book_examples"):
        _, _, total = _components_as_1000c()
    assert abs(total - 1.43e-15) / 1.43e-15 < 0.025


def test_book_example_as_terms_2p67e_16_1p17e_15():
    # benchmark: Vol I ch05 row I2 (book), plummer2000vlsi; T3
    from implant_diffusion import constants
    with constants.mode("book_examples"):
        d0, dm, _ = _components_as_1000c()
    assert abs(d0 - 2.67e-16) / 2.67e-16 < 0.025
    assert abs(dm - 1.17e-15) / 1.17e-15 < 0.025


def test_book_mode_repo_result_regression_2p64e_16_1p15e_15():
    # regression (not a benchmark): repo diffusivity.py self-test 2 printed digits in book mode
    from implant_diffusion import constants
    with constants.mode("book_examples"):
        d0, dm, total = _components_as_1000c()
    assert (f"{d0:.3g}", f"{dm:.3g}", f"{total:.3g}") == ("2.64e-16", "1.15e-15", "1.41e-15")


def test_exact_mode_as_1000C_1p42e_15():
    # benchmark: own calc tcad-plan figures/src/ch02_ch03_checks.py (1.4231e-15); T2 on 1.42e-15
    _, _, total = _components_as_1000c()
    assert abs(total - 1.42e-15) <= 0.5e-17
