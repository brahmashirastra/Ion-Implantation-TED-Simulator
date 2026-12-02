"""Milestone I2, gate V2: constants modes (specs/I2_constants_modes.md, Benchmarks and Tests).

Tolerance classes from specs/README.md: T8 for the default and the refusals, T2 (quoted digits) for the
book-vs-exact percentages (Acceptance 2026-12-02, T-I2-1).
"""
import dataclasses

import pytest

from implant_diffusion import adapters, constants
from implant_diffusion.diffusivity import intrinsic_diffusivity


def _t2(computed, quoted, digits):
    """Class T2: half a unit in the last quoted digit."""
    from math import floor, log10
    e = floor(log10(abs(quoted)))
    return abs(computed - quoted) <= 0.5 * 10 ** (e - digits + 1)


def test_default_mode_is_exact():
    # benchmark: default mode `exact` (Vol I ch01 tab:suite:modes), T8
    assert constants.DEFAULT_MODE == "exact"
    assert constants.active().mode == "exact"


def test_mode_values_match_registry_digits():
    # T1 against the spec's parameter table (registry fund.kB.eV_K.*, fund.T0.*)
    assert constants.EXACT.k_b_ev == 8.617333262e-5 and constants.EXACT.t0_k == 273.15
    assert constants.BOOK_EXAMPLES.k_b_ev == 8.617e-5 and constants.BOOK_EXAMPLES.t0_k == 273.0


def test_devsim_parity_refused_in_implant_repo():
    with pytest.raises(constants.ConstantsModeError, match="device-repo"):
        constants.resolve("devsim_parity")
    with pytest.raises(constants.ConstantsModeError):
        with constants.mode("devsim_parity"):
            pass


def test_unknown_mode_raises():
    with pytest.raises(constants.ConstantsModeError, match="unknown"):
        constants.resolve("codata2018")


def test_mixing_modes_within_one_run_refused():
    with constants.mode("book_examples"):
        with constants.mode("book_examples"):  # same mode nested is the same run
            assert constants.active().mode == "book_examples"
        with pytest.raises(constants.ConstantsModeError, match="mixing"):
            with constants.mode("exact"):
                pass
    assert constants.active().mode == "exact"


def test_constants_are_locked():
    with pytest.raises(dataclasses.FrozenInstanceError):
        constants.EXACT.k_b_ev = 8.62e-5
    with pytest.raises(TypeError):
        constants.MODES["exact"] = constants.BOOK_EXAMPLES


def test_adapters_follow_active_mode():
    assert adapters.celsius_to_kelvin(1000.0) == 1273.15
    with constants.mode("book_examples"):
        assert adapters.celsius_to_kelvin(1000.0) == 1273.0
        assert adapters.kt_ev(1000.0) == 8.617e-5 * 1273.0


def test_banner_and_sidecar_name_the_mode():
    assert constants.banner().startswith("constants mode: exact")
    with constants.mode("book_examples"):
        assert constants.sidecar_block() == {"mode": "book_examples", "k_B_eV_per_K": 8.617e-5, "T0_K": 273.0}


@pytest.mark.parametrize("temp_c, quoted_pct", [(800.0, -0.7), (1000.0, -0.5)])
def test_constants_modes_book_vs_exact(temp_c, quoted_pct):
    # benchmark: ICF boron D, book vs exact, -0.7 % at 800 C and -0.5 % at 1000 C;
    # own calc tcad-plan figures/src/ch02_ch03_checks.py; class T2 (T-I2-1)
    exact = intrinsic_diffusivity("boron", temp_c)
    with constants.mode("book_examples"):
        book = intrinsic_diffusivity("boron", temp_c)
    pct = (book / exact - 1.0) * 100.0
    assert _t2(pct, quoted_pct, 1), pct
