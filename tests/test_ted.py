"""Pytest port of the ted.py numbered self-test (milestone I1).

One test per numbered check of the legacy `__main__` block, now `implant_diffusion.ted._selftest`;
the assertions and tolerances run unchanged inside that function (see tests/selftest_harness.py).
"""
import math

import pytest
from selftest_harness import selftest_run

from implant_diffusion import ted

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


# ---- Milestone I7 (specs/I7_ted.md): printed prefactors and the named TED sets ----

# Registry values (tcad-plan constants/constants.csv), carried here as the expected digits:
#   ted.icf.S_pre   = 1.22e-2  (plummer2023icf p.406, VERIFIED VR#7)
#   ted.icf.S_Ea    = 1.19 eV  (plummer2023icf p.406, VERIFIED VR#7)
#   ted.icf.tau_pre = 3.08e-15 s for 100 keV P at 5e13 (plummer2023icf p.408, spec Parameters)
#   ted.icf.tau_Ea  = 3.57 eV  (plummer2023icf p.408, VERIFIED VP1201b)
#   ted.stolk1997.E311 = 1.38 eV; ted.stolk1997.dissolution = 3.8 eV (stolk1997, VERIFIED VP1201b)
REG_S_PRE, REG_S_EA, REG_TAU_PRE, REG_TAU_EA = 1.22e-2, 1.19, 3.08e-15, 3.57
REG_E311, REG_DISSOLUTION = 1.38, 3.8
RP_P_100KEV_CM = 127e-7          # Table 8.1, 100 keV phosphorus (ted.py self-test 3 tie-in)


def _t2(value, quoted, n_digits):
    """Tolerance class T2: half a unit in the last quoted digit."""
    e = math.floor(math.log10(abs(quoted)))
    return abs(value - quoted) <= 0.5 * 10 ** (e - n_digits + 1)


def test_prefactors_1p22em2_and_3p08em15_from_registry():
    """Spec test test_prefactors_1p22e-2_and_3p08e-15_from_registry (renamed: '-' and '.' are not valid in a
    Python name, D-21). T1: the set carries the printed digits. The eq 8.43 / 8.47 closed forms evaluated from
    the section 8.9 constants reproduce them within the module's stated 1 % (self-tests 1 and 3; a stated
    tolerance wins over T2): 1.2251e-2 (a = 2.7e-8 cm; rounds to 1.23e-2, D-21) and 3.0797e-15 (T2 holds)."""
    icf = ted.TED_SETS["icf"]
    assert icf.s_prefactor_printed == REG_S_PRE
    assert icf.tau_prefactor_printed_s == REG_TAU_PRE
    assert icf.s_energy_printed_ev == REG_S_EA
    assert icf.tau_energy_printed_ev == REG_TAU_EA
    s_pre = 1.0 / (4.0 * math.pi * ted.A_CM ** 3 * ted.C_I0_CM3)
    tau_pre = 4.0 * math.pi * ted.A_CM ** 3 * RP_P_100KEV_CM * 5e13 / ted.D_I0_CM2S
    assert abs(s_pre - REG_S_PRE) / REG_S_PRE < 0.01, s_pre
    assert abs(tau_pre - REG_TAU_PRE) / REG_TAU_PRE < 0.01, tau_pre
    assert _t2(tau_pre, REG_TAU_PRE, 3), tau_pre
    assert _t2(icf.s_energy_ev, REG_S_EA, 3) and _t2(icf.tau_energy_ev, REG_TAU_EA, 3)
    # The default supersaturation is the icf set, evaluated exactly as before I7 (regression).
    for tc in (750.0, 1000.0):
        assert ted.supersaturation(tc) == ted.supersaturation(tc, set="icf")


def test_stolk_1p38_is_sensitivity_set_not_default():
    """C-29: 1.19 eV is the default, Stolk's 1.38 eV only a named sensitivity set. The Stolk eq 16 prefactor
    1/(4 pi alpha Gamma) needs Gamma = exp(S_f/k), which neither the spec nor the registry gives, so evaluating
    the set is refused rather than borrowing the ICF prefactor (never mix sources)."""
    assert ted.DEFAULT_TED_SET == "icf"
    stolk = ted.TED_SETS["stolk1997_E311"]
    assert stolk.s_energy_ev == REG_E311                      # T1
    assert stolk.s_prefactor is None
    assert stolk.source.startswith("stolk1997")
    assert ted.TED_SETS["icf"].s_energy_ev != stolk.s_energy_ev
    with pytest.raises(ted.TedSetError, match="C-29"):
        ted.supersaturation(1000.0, set="stolk1997_E311")
    with pytest.raises(ted.TedSetError, match="unknown TED set"):
        ted.supersaturation(1000.0, set="stolk")
    # Only a registered name selects a set: no object, list or mapping can combine terms of two sets.
    for bad in (stolk, ("icf", "stolk1997_E311"), ["icf"], {"s_energy_ev": 1.38}):
        with pytest.raises(TypeError):
            ted.supersaturation(1000.0, set=bad)


def test_1p38_never_combined_with_3p8():
    """C-29: Stolk's 3.8 +/- 0.2 eV is the activation of the {311} dissolution time, a different quantity;
    no TED set may pair it with an S energy (1.38 or 1.19). Each set's duration energy is E_b + E_m = 3.57."""
    assert ted.STOLK1997_DISSOLUTION_EV == REG_DISSOLUTION
    for s_energy in (REG_E311, REG_S_EA):
        with pytest.raises(ted.TedSetError, match="3.8"):
            ted.TedSet(name="mixed", source="none", s_prefactor=None, s_energy_ev=s_energy,
                       tau_energy_ev=ted.STOLK1997_DISSOLUTION_EV)
    for s in ted.TED_SETS.values():
        assert s.tau_energy_ev != ted.STOLK1997_DISSOLUTION_EV
        assert _t2(s.tau_energy_ev, REG_TAU_EA, 3)
