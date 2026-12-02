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

