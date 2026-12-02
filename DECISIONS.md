# DECISIONS

Append-only log of choices. An entry is written whenever the assistant chooses between options a spec leaves open, or finds a result that differs from a source. Entries are never edited after the fact: when a register item is settled or a choice changes, a later entry supersedes the old one and names it. A change to an accepted spec is a new entry plus the spec edit, in the same commit as the code that depends on it.

A Chosen line containing "pending" means the decision is waiting on the maintainer; code must not depend on it as final.

Number entries D-1, D-2, ... in order within this repository.

## Entry template

```
## D-<n> <repo>: <title>
Context: what was being built and what forced a choice.
Options: A ... ; B ... (each with its source or "none").
Chosen: which, and the design reason (or "pending: <who decides>").
Consequence: tests, defaults and outputs that change.
Register: C-xx (or "new, proposed C-yy: <text>").
```

## Entries

## D-1 implant: Fahey P D0 value, 3.84 or 3.85
Context: drafting I3. Vol I ch03 gives the Fahey 1989 P D0 as 3.84; appB says "as Fair" (3.85, ICF Table 7.3). The Fahey 1989 Table IV page (fahey1989 p88, read by an agent) prints 3.84 for P D0.
Options: A 3.84 (Fahey print); B 3.85 (Fair/ICF).
Chosen: pending: maintainer decides. I3 lists both values as separate rows and tests the Fahey set against 3.84 only once settled.
Consequence: I3 `fahey1989_suprem` P D0 benchmark skipped, naming this entry.
Register: new, proposed C-yy: Fahey P D0 3.84 (ch03, Table IV) vs 3.85 (appB, "as Fair").


## D-2 implant: Fahey P D0 is 3.84 (supersedes D-1)
Context: D-1 left the Fahey 1989 P D0 open between 3.84 and 3.85.
Options: A 3.84 (fahey1989 Table IV print); B 3.85 (appB "as Fair").
Chosen: A. The maintainer decided on 2026-12-01: use the published value, 3.84.
Consequence: `fahey1989_suprem` P D0 = 3.84; the I3 test is enabled; 3.85 stays in `fair1981` and `icf`.
Register: C-45 (settled).

## D-3 implant: tolerance classes for rows Vol I leaves open
Context: most I1-I8 benchmark rows say TBD or "not stated".
Options: A ask per row; B one class table by row type (design choice).
Chosen: B, the classes T1-T8 of `specs/README.md` (copied from tcad-plan `notes/TOLERANCES.md`). A stated tolerance always wins. Design choice by Claude under the maintainer's delegation, 2026-12-02.
Consequence: every TBD row in I1-I8 gets a class in the spec's Acceptance section.
Register: none.

## D-4 implant: exact constants are the default; book_examples only for printed examples
Context: C-10 (T + 273.0 and kB 8.617e-5 reproduce book examples about 1 % low against exact constants).
Options: A book values everywhere (legacy); B `exact` default (8.617333262e-5 eV/K, T + 273.15; CODATA 2022 card, codata2022 p1) with a `book_examples` mode for tests of printed worked examples.
Chosen: B (Vol I recommendation; decided under the maintainer's delegation, 2026-12-02).
Consequence: outputs print the mode; book-example tests run in `book_examples` with the 2.5 % tolerance of ch05 I2.
Register: C-10 (settled 2026-12-02).

## D-5 implant: lateral sigma convention and default source
Context: I5; C-13, C-41. Furukawa states <dX> = dR_perp/sqrt(2); which quantity Gibbons column 6 lists was unknown.
Options: A Gibbons column is a Cartesian sigma; B it is the radial dR_perp.
Chosen: B. Gibbons P in Si (40, 60, 100 keV: 0.0250, 0.0356, 0.0560 um, read from the page image) over Furukawa Table I(a) (175, 249, 393 A) = 1.429, 1.430, 1.425, i.e. sqrt(2) within 1.1 % (tcad-plan `figures/src/lateral_spread.py`). Cartesian sigma = Gibbons / sqrt(2); default source Gibbons; Hobler a named alternative after a second reading.
Consequence: lateral spreads are sqrt(2) narrower than a direct use of the Gibbons column; the blueprint's 31 nm is radial.
Register: C-13, C-41 (settled 2026-12-02).

## D-6 implant: Masetti boron alpha and p_c, and no Masetti clamp
Context: I8; the Masetti print is blotted for the boron alpha and p_c.
Options: A wait for a cleaner print; B use 0.719 and 9.23e16, inferred from the printed 160.3 cm^2/Vs, labelled `own calculation`.
Chosen: B; and no clamp on Masetti, with a warning above 1e20 cm^-3 (project validity C-11/C-31).
Consequence: Masetti rows asserted with T2; outputs name the inference.
Register: C-07.

## D-7 implant: Haddara overlay temperature bounds
Context: I3 needs refusal bounds for the Haddara overlay; Vol I does not give the P low-T range.
Options: A enable both fits with assumed bounds; B enable the boron overlay with bounds read from the paper, keep the P low-T fit off until its range is read.
Chosen: B. No range is invented.
Consequence: `haddara2000` overlay covers B only until the page is read in the I3 task.
Register: C-30.

## D-8 implant: Pearson Type II and V test vectors
Context: I4; Vol I has no Type II or V vector.
Options: A wait for a printed vector; B own round-trip vectors (Type II gamma 0, beta 2.5; Type V from gamma 0.5 on the curve) with numerical moments.
Chosen: B. Round-trip moments relative 1e-6, unit area 1e-8, Type V curve test relative 1e-9.
Consequence: I4 tests are `own calculation` round trips, not `verified in print`.
Register: C-14.

## D-9 implant: CI matrix
Context: I1 needs CI.
Options: A one version; B 3.10-3.13.
Chosen: B. Design choice.
Consequence: `.github/workflows/ci.yml`.
Register: none.

## D-10 implant: I1 layout keeps the 14 module names; checks ported through the legacy self-test
Context: I1. The spec's Interface names the Vol I ch03 module map (`range_tables.py` split into `ranges.py` + `data/*.yaml`, `profiles/` subpackage, `figures/`), while I1's benchmark is "no behaviour change" and the spec forbids new values. The legacy self-tests are linear blocks whose checks share state, so one pytest function per check needs either copying setup code into each test or another mechanism.
Options: A full Vol I module map now; B keep the 14 module names in `src/implant_diffusion/`, defer the split (task instruction for I1). For the tests: A copy each check with its setup into its own pytest function; B keep each `__main__` block, unchanged in content, as `_selftest(check)` with a `check("<n>")` marker at each numbered check, run it once per session and report one pytest function per check (`tests/selftest_harness.py`).
Chosen: B and B. Design choice. The module map split moves data out of code (range tables to YAML) and is left to the milestone that next changes each module; the marker port keeps every assertion and tolerance in one place, textually unchanged, so nothing can drift between a copy and the legacy script. Legacy stdout is byte-identical before and after the move for all 13 scripts.
Consequence: 129 test functions `test_<module>_check_<n>` (counts written against the code in `tests/test_port_parity.py`); top-level `<module>.py` wrappers run the self-test as before; `figures.OUT` defaults to `./figures` under the working directory and the top-level `figures.py` sets the repo folder. One comment corrected: electrical.py's second "Test 7" comment is check 5 (it prints "(5)").
Register: none.

## D-11 implant: the V1 hygiene test until the I2 constants module exists
Context: I1 benchmark row "no parameter literal outside a registry". No registry module exists before I2.
Options: A defer the test to I2; B define the registry for now as the module-level UPPER_CASE constants (each ledgered in PROVENANCE) and flag float literals with three or more significant digits elsewhere, outside `_selftest` and `figures.py`.
Chosen: B. Design choice. The scan found the book kelvin offset `273.0` written inline three times (diffusivity.py x2, ted.py) and the Gibbons eq 4.6b coefficient 0.512. The offset is now the named constant `KELVIN_OFFSET_BOOK = 273.0` in diffusivity.py (same value, same arithmetic; I2 replaces it with the constants modes); 0.512 is listed in the test as an equation coefficient with its equation.
Consequence: `tests/test_hygiene.py::test_no_parameter_literals_outside_registry`; no output changes.
Register: C-10 (the offset stays the book's 273 until I2).


## D-12 implant: I2 constants modes in code; which legacy checks run in book_examples; default output changes
Context: I2 (specs/I2_constants_modes.md) replaces `K_B_EV = 8.617e-5` and `KELVIN_OFFSET_BOOK = 273.0` by a locked `constants.py` with `exact` (default, D-4) and `book_examples`, and says legacy outputs that quote book values must stay reproducible. The spec leaves open how a run selects its mode, what "mixing modes within one run" means in code, and which legacy checks count as reproducing a printed example.
Options: run selection A an explicit constants argument threaded through every function; B a context block `with constants.mode(name):` (a contextvar), default `exact` outside any block, a block of another mode inside it raises. Check selection A every legacy check in `book_examples` (no output change, but the default would never be exercised by the self-tests); B only checks that compare a computed value with a number printed in the book (worked example, text value or the example's own figure reading); all other checks run in the default `exact`.
Chosen: B and B. Design choice. The context block keeps every legacy signature, reads the mode once per block and refuses mixing. Kelvin conversion and kT live in `adapters.py` (spec Interface: K only inside adapters). Checks in `book_examples`: diffusivity 2-5 (Table 7.3 example; 5 shares check 2's intrinsic value) and 10 (extrinsic example), ted 2 and 4 (section 8.9 text values), predep 3 and 5 (comparison with the example's printed figure readings). Their printed lines are byte-identical to before I2. Every self-test of a module that uses temperature (diffusivity, ted, ted_anneal, extrinsic, predep, segregation, solver) now prints `constants.banner()` first, and each book block prints it again on entry (spec: the mode is printed on every run). The I1 hygiene test gains `test_kb_and_kelvin_offset_only_in_constants_module` (k_B and T0 of any mode written only in constants.py; the retired names absent).
Consequence: default results move by the exact-vs-book offset (boron ICF D -0.7 % at 800 C, -0.5 % at 1000 C book vs exact; own calc tcad-plan figures/src/ch02_ch03_checks.py). Legacy printed lines that change (old -> new; all assertions unchanged and passing):
- diffusivity (6): `P at ratio 10: 4.1e-14` -> `4.12e-14`.
- diffusivity (8): `ni(1000 C) computed 7.074e+18 ... +0.9% off` -> `7.082e+18 ... +0.8% off`.
- solver (1): `steps = 6673 ... rel 1.6e-16` -> `steps = 6706 ... rel 3.1e-16`; (2): `dRp 64.56 nm vs ... 64.56 nm` -> `64.63 nm vs ... 64.63 nm`.
- ted (2): unchanged (book block); ted (4): unchanged (book block). No other ted line changes.
- ted_anneal (3): `1000 C 1.39e-13 vs 800 C 4.36e-15` -> `1.40e-13 vs 4.39e-15`; (4): `1000 C 1.51e-12 ... 193 nm cold` -> `1.50e-12 ... 192 nm cold`; (5): `630 beyond R_p` -> `629`; (6): `dose conserved to 1.3e-16 ... agree to 2.6e-05` -> `2.6e-16 ... 4.0e-05`; (7): `ni = 7.07e+18` -> `7.08e+18`; (10): `S = 630: boron 630x, phosphorus 630x, arsenic 253x` -> `S = 629: 629x, 629x, 252x`; (12): `253x against boron's 630x` -> `252x against 629x`; (15): `transient S of 630` -> `629`.
- extrinsic (2): `dose drift 0.0e+00` -> `3.8e-16`; (4): `field 270 nm ... dose drift 1.8e-15` -> `field 271 nm ... 1.4e-15`.
- predep (8): `takes 0.110 s` -> `0.109 s`.
- segregation (3): `balances to 1.4e-14` -> `1.3e-14`; (4b): `flat to 1.4e-04` -> `1.3e-04`; (5): `boron loses 6.45%` -> `6.49%`, `phosphorus 1.21%` -> `1.22%`; (6): `0.357%, 2.458%, 5.636%, 6.372%, 6.454%` -> `0.358%, 2.467%, 5.663%, 6.404%, 6.486%`; (7): `1.4e-06 of peak` -> `1.6e-06`; (9): `oxide 7.420e+12 ... residual 6.0e-10` -> `7.415e+12 ... 6.5e-10`, `silicon 2.765e+13 + oxide 1.146e+13 ... 2.9e-09` -> `2.764e+13 + 1.147e+13 ... 3.2e-09`.
- figures.py output (plots) now uses `exact`; the committed figure files were not regenerated in I2.
Register: C-10 (settled, D-4).

## D-13 implant: I3 set API; Haddara boron overlay intrinsic only, 850-1000 C; P low-T fit stays off
Context: I3 (specs/I3_diffusivity_sets.md). The spec names the sets and the refusals but leaves open how a call names a set, how "never mixed" is enforced, and what `effective_diffusivity` does with the Haddara overlay, whose eq. 4 is one intrinsic Arrhenius term with no charge-state split. D-7 left the P low-T fit off until its range is read.
Options: set argument A a set object the caller may build; B one registered name string only (`set="icf"` default). Haddara with a carrier ratio A treat eq. 4 as the neutral term D0 (no source for that split); B refuse any ratio other than 1. P low-T A expose with the bounds of Fig. 2 read by eye; B keep off.
Chosen: B, B, B. Design choice. Sets are frozen dataclasses with read-only tables in `diffusivity.DIFFUSIVITY_SETS`; a list, tuple, mapping or set object raises TypeError, so terms from two sets cannot be combined in a call. `haddara2000` carries boron only, stored as `Dint`, refuses outside 850-1000 C inclusive and refuses a carrier ratio other than 1. The paper's pages were read in this task (haddara2000 PDF p.3, printed p.1977: boron and phosphorus anneals at 850, 900 and 1000 C; PDF p.4, printed p.1978: eq. 4, D_B = 7.87 exp(-3.75 eV/kT), and eq. 3, D_P = 1.71e-3 exp(-2.81 eV/kT)). The text gives no temperature range for the P low-T fit (only Fig. 2's line and "Our data at 900 C"), so T-I3-3 stays open and the P fit is not exposed; the 0.96 benchmark row is a skipped test naming T-I3-3, D-7 and C-30. Every self-test that prints the constants mode now also prints `set_banner()` (`diffusivity set: icf (plummer2023icf Table 7.3 p.333)`); no numeric legacy line changes in I3. `TABLE_7_3` remains as the name of the icf table for extrinsic.py and predep.py.
Consequence: `effective_diffusivity`, `intrinsic_diffusivity` and `_component` take `set=` (default `icf`, results unchanged); unknown set, species absent from a set, out-of-range temperature and the intrinsic-only refusal raise `DiffusivitySetError`.
Register: C-05, C-27, C-21, C-30 (settled; default icf), C-45 (Fahey P D0 3.84, D-2). Proposed for tcad-plan (not edited here): registry row `diff.haddara.B.D0_Ea` note says the 850-1000 C condition was not checked on the page; the measurement temperatures 850, 900, 1000 C are printed on haddara2000 PDF p.3.

## D-14 implant: I3 status words follow the registry's current verification
Context: the I3 spec (accepted 2026-12-02) labels Fair 1981 D0 terms and energies, all Fahey 1989 B and As terms and the Haddara B energy `second-hand` because the registry rows were unverified then. The tcad-plan registry now lists each of these rows as verified-image (VP1201b, fair1981_ch7 PDF p.28 and p.30, fahey1989 PDF p.88, haddara2000 PDF p.4).
Options: A keep the spec's words; B use the registry's current status, as the task rule says (verified only where the registry says so).
Chosen: B. PROVENANCE labels those values `verified in print (registry verified-image)`; Fair P and Sb "as icf", Fahey P "D0 3.84, rest as Fair" and Fahey Sb "as Fair" have no registry rows of their own and stay `second-hand`. The spec's parameter table is unchanged; its Implementation section records this entry.
Consequence: documentation only; tests assert T1 against the registry digits either way.
Register: none.
