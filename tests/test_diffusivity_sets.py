"""Milestone I3, gate V2: named diffusivity sets (specs/I3_diffusivity_sets.md, Benchmarks and Tests).

Exact constants (the I2 default), intrinsic, unless noted. Tolerance classes from specs/README.md: own-calc
D values and ratios T2 (Acceptance 2026-12-02, T-I3-1); Table 7.3 vs 7.2 gaps 0.5 percentage points (stated
in the spec); stored parameters T1 against the registry digits; refusals and the three-term rule T8.
Own-calc expected values: tcad-plan figures/src/ch02_ch03_checks.py ("diffusivity sets" block) and
figures/src/F7_diffusivity.py.
"""
import dataclasses
from math import floor, log10

import pytest

from implant_diffusion import diffusivity as dv
from implant_diffusion.diffusivity import (
    DIFFUSIVITY_SETS,
    DiffusivitySetError,
    effective_diffusivity,
    intrinsic_diffusivity,
    lumped_intrinsic,
)

SP = {"B": "boron", "P": "phosphorus", "As": "arsenic", "Sb": "antimony"}


def _t2(computed, quoted, digits):
    """Class T2: half a unit in the last quoted digit."""
    e = floor(log10(abs(quoted)))
    return abs(computed - quoted) <= 0.5 * 10 ** (e - digits + 1)


def _ratio(set_name, sp, temp_c):
    return intrinsic_diffusivity(SP[sp], temp_c, set=set_name) / intrinsic_diffusivity(SP[sp], temp_c, set="icf")


def test_set_names_and_default():
    assert sorted(DIFFUSIVITY_SETS) == ["fahey1989_suprem", "fair1981", "haddara2000", "icf"]
    assert dv.DEFAULT_DIFFUSIVITY_SET == "icf"
    assert intrinsic_diffusivity("boron", 1000.0) == intrinsic_diffusivity("boron", 1000.0, set="icf")


@pytest.mark.parametrize("sp, quoted", [("B", 1.397e-14), ("P", 1.338e-14), ("As", 1.423e-15), ("Sb", 1.822e-15)])
def test_icf_intrinsic_1000C_four_species(sp, quoted):
    assert _t2(intrinsic_diffusivity(SP[sp], 1000.0, set="icf"), quoted, 4)


@pytest.mark.parametrize("temp_c, quoted", [(800.0, 3.657e-17), (900.0, 9.209e-16), (1100.0, 1.426e-13)])
def test_icf_boron_800_900_1100C(temp_c, quoted):
    assert _t2(intrinsic_diffusivity("boron", temp_c, set="icf"), quoted, 4)


@pytest.mark.parametrize("sp, temp_c, quoted", [
    ("B", 1000.0, 1.15), ("As", 1000.0, 1.90), ("P", 1000.0, 1.00), ("Sb", 1000.0, 1.00),
    ("As", 800.0, 3.25), ("As", 900.0, 2.45), ("As", 1100.0, 1.54),
])
def test_fair_over_icf_ratios(sp, temp_c, quoted):
    assert _t2(_ratio("fair1981", sp, temp_c), quoted, 3)


@pytest.mark.parametrize("sp, quoted", [("B", 1.26), ("As", 1.36), ("P", 1.00)])
def test_fahey_over_icf_ratios(sp, quoted):
    # P uses D0 = 3.84 (D-2, C-45)
    assert _t2(_ratio("fahey1989_suprem", sp, 1000.0), quoted, 3)


@pytest.mark.parametrize("temp_c, quoted", [(900.0, 0.66), (1000.0, 0.81)])
def test_haddara_over_icf_boron(temp_c, quoted):
    assert _t2(_ratio("haddara2000", "B", temp_c), quoted, 2)


@pytest.mark.skip(reason="open T-I3-3 / D-7 / C-30: the Haddara P low-T fit range is not stated on the paper's "
                         "text pages, so the P fit is not exposed; benchmark Haddara P eq. 3 / ICF at 1000 C = 0.96")
def test_haddara_phosphorus_over_icf_1000C():
    assert _t2(_ratio("haddara2000", "P", 1000.0), 0.96, 2)


def test_haddara_phosphorus_not_exposed():
    # D-7: boron only until the P low-T range is read
    with pytest.raises(DiffusivitySetError):
        intrinsic_diffusivity("phosphorus", 900.0, set="haddara2000")


@pytest.mark.parametrize("sp, quoted_pct", [("B", 0.0), ("P", 5.2), ("As", -3.3), ("Sb", -9.1)])
def test_icf_table_7_3_sums_vs_table_7_2_documented_gaps(sp, quoted_pct):
    gap = (intrinsic_diffusivity(SP[sp], 1000.0, set="icf") / lumped_intrinsic(SP[sp], 1000.0) - 1.0) * 100.0
    assert abs(gap - quoted_pct) <= 0.5, gap


def test_phosphorus_three_terms_all_sets():
    carrying = [s for s in DIFFUSIVITY_SETS.values() if "phosphorus" in s.components]
    assert {s.name for s in carrying} == {"icf", "fair1981", "fahey1989_suprem"}
    for s in carrying:
        assert sorted(s.components["phosphorus"]) == ["D0", "Dm", "Dmm"], s.name


def test_fair1981_boron_dplus_is_0p76():
    assert DIFFUSIVITY_SETS["fair1981"].components["boron"]["Dp"] == (0.76, 3.46)


def test_fahey_phosphorus_d0_is_3p84():
    # D-2 (supersedes D-1), register C-45
    assert DIFFUSIVITY_SETS["fahey1989_suprem"].components["phosphorus"]["D0"] == (3.84, 3.66)


REGISTRY_DIGITS = {  # T1: spec parameter table and tcad-plan constants registry rows diff.*
    "icf": {"boron": {"D0": (0.05, 3.5), "Dp": (0.95, 3.5)},
            "arsenic": {"D0": (0.011, 3.44), "Dm": (31.0, 4.15)},
            "phosphorus": {"D0": (3.85, 3.66), "Dm": (4.44, 4.0), "Dmm": (44.2, 4.37)},
            "antimony": {"D0": (0.214, 3.65), "Dm": (15.0, 4.08)}},
    "fair1981": {"boron": {"D0": (0.037, 3.46), "Dp": (0.76, 3.46)},
                 "arsenic": {"D0": (0.066, 3.44), "Dm": (12.0, 4.05)},
                 "phosphorus": {"D0": (3.85, 3.66), "Dm": (4.44, 4.0), "Dmm": (44.2, 4.37)},
                 "antimony": {"D0": (0.214, 3.65), "Dm": (15.0, 4.08)}},
    "fahey1989_suprem": {"boron": {"D0": (0.278, 3.40), "Dp": (0.23, 3.40)},
                         "arsenic": {"D0": (8.0, 4.05), "Dm": (12.8, 4.05)},
                         "phosphorus": {"D0": (3.84, 3.66), "Dm": (4.44, 4.0), "Dmm": (44.2, 4.37)},
                         "antimony": {"D0": (0.214, 3.65), "Dm": (15.0, 4.08)}},
    "haddara2000": {"boron": {"Dint": (7.87, 3.75)}},
}


@pytest.mark.parametrize("name", sorted(REGISTRY_DIGITS))
def test_set_values_match_registry_digits(name):
    stored = DIFFUSIVITY_SETS[name].components
    for sp, terms in REGISTRY_DIGITS[name].items():
        assert dict(stored[sp]) == terms, (name, sp)


def test_haddara_refuses_outside_850_1000C():
    for t in (850.0, 925.0, 1000.0):
        intrinsic_diffusivity("boron", t, set="haddara2000")
    for t in (849.9, 1000.1, 1100.0):
        with pytest.raises(DiffusivitySetError, match="850"):
            intrinsic_diffusivity("boron", t, set="haddara2000")


def test_haddara_is_intrinsic_only():
    # D-13: no charge-state split in the source; a carrier ratio other than 1 is refused
    assert effective_diffusivity("boron", 900.0, 1.0, set="haddara2000") == \
        intrinsic_diffusivity("boron", 900.0, set="haddara2000")
    with pytest.raises(DiffusivitySetError, match="intrinsic"):
        effective_diffusivity("boron", 900.0, 3.0, set="haddara2000")


def test_sets_never_mixed():
    # Only one registered name per call; no list, mapping or ad hoc set; sets are frozen.
    for bad in (["icf", "fair1981"], ("icf",), {"boron": "fair1981"}, DIFFUSIVITY_SETS["icf"]):
        with pytest.raises(TypeError):
            intrinsic_diffusivity("boron", 1000.0, set=bad)
    s = DIFFUSIVITY_SETS["fair1981"]
    with pytest.raises(dataclasses.FrozenInstanceError):
        s.name = "icf"
    with pytest.raises(TypeError):
        s.components["boron"]["Dp"] = (0.95, 3.5)
    with pytest.raises(TypeError):
        DIFFUSIVITY_SETS["mixed"] = s
    # the two boron sets give different answers and each names itself
    assert _ratio("fair1981", "B", 1000.0) != 1.0
    assert dv.set_banner("fair1981").startswith("diffusivity set: fair1981")


def test_unknown_set_raises():
    with pytest.raises(DiffusivitySetError, match="unknown"):
        intrinsic_diffusivity("boron", 1000.0, set="pdg2000")


def test_species_absent_from_set_raises():
    with pytest.raises(DiffusivitySetError, match="indium"):
        intrinsic_diffusivity("indium", 1000.0, set="fair1981")


def test_icf_is_the_legacy_table():
    # TABLE_7_3, still imported by extrinsic.py and predep.py, is the icf set itself
    assert dv.TABLE_7_3 is DIFFUSIVITY_SETS["icf"].components
