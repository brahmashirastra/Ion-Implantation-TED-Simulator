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

## D-15 implant: I4 round-trip tests for Types II and V, how they are placed and what "unit area" asserts
Context: I4 (specs/I4_pearson.md). The Acceptance section fixes the vectors (Type II gamma 0, beta 2.5; Type V on the curve from gamma 0.5) and the tolerances (moments relative 1e-6, T7; unit area 1e-8), per D-8. It leaves open where the profiles sit on the grid, how a zero input moment is compared under a relative bound, and what "unit area" means when every Pearson builder normalises on its own grid (which makes the grid area 1 by construction).
Options: placement A Rp 0.40 um, sigma 0.05 um as in self-tests 4 and 4b; B bury each profile so its support or tail stays inside the grid. Zero skewness A skip the comparison; B absolute 1e-6. Unit area A grid area of the normalised profile (identity, always passes); B the eq 13 / eq 16 density normalised by its closed-form area integrates to 1 on the grid to 1e-8, and the grid-normalised builder matches it point for point to 1e-8 of the peak. Extra point: also run Type V at gamma -0.5 (A < 0 branch).
Chosen: B, B, B, and the extra point. Design choice. Type II at Rp 0.40, sigma 0.05 on 0-0.8 um (200001 points); Type V at Rp 0.80 (gamma +0.5) and 2.20 (gamma -0.5), sigma 0.05, on 0-3.0 um (300001 points). Moments by `moments.measure_moments` (trapezoid), as in every existing round trip. Closed-form areas, own derivation: Type II, integral of (A^2 - y^2)^m over |y| <= A = A^(2m+1) B(1/2, m+1); Type V, with t = (y + A)/A and s = 1/t, integral = |A| Gamma(p - 1) / (p - 2)^(p - 1) for p > 2 (p = 68.98 at gamma 0.5). This checks the grid normalisation against an independent K and that nothing is lost off the grid.
Consequence: `tests/test_profiles.py::test_pearson_ii_v_moment_roundtrip` runs three cases, not skipped; observed errors 1e-14 or smaller (see the spec's Implementation section).
Register: C-14 (settled); T-I4-1 resolved by D-8.

## D-16 implant: I4 refusals in build_profile
Context: the spec's Interface lists as errors kept "deep boron |gamma| > 1.2 refused; points outside any type region refused; extrapolation outside range tables refused", and its Purpose says no type falls back to a Gaussian for want of a builder. Before I4, `build_profile` returned a named Gaussian for moments outside every type region (it refused nothing), the deep-boron refusal lived only in the three-moment builders (`build_implant_profile_edgeworth`, `build_implant_profile_joined`), and a builder whose bounded support left the grid returned a named Gaussian. Eq 13 also defines a U-shaped density for 1 < beta < 1.8 at gamma 0 (m < 0, poles at both ends), which Ashworth p.4 says describes no implant ("only the bell-shaped curves are applicable", eq 10).
Options: outside A keep the named Gaussian; B raise ValueError as the Interface says. Type II below the eq 10 floor A build eq 13 as printed; B named Gaussian; C refuse. Deep boron in the Pearson path A add a |gamma| > 1.2 gate to `build_profile`; B leave the refusal where it is. Off-grid builder failure A keep the named Gaussian; B raise.
Chosen: B, C, B, A. Design choice. "Outside" is not a type, so it is refused rather than built as anything. Type II below the floor is refused by the dispatcher and by `PearsonII` itself; the bell-shape check is applied only to Type II (new code) so that no existing type's result changes; extending it to every type is proposed below. The deep-boron refusal stays in the two three-moment builders (Vol I ch03: "refused by both"), and `test_deep_boron_refused` asserts it for the seven Gibbons boron entries 120-1000 keV; `build_profile` takes caller moments and no gate is added there. The off-grid fallback is unchanged from before I4 and still names the type and the reason.
Consequence: `build_profile` raises ValueError for "outside" moments and for Type II at beta <= 1.8. No legacy call reaches either (legacy printed output byte-identical). New tests `test_outside_any_type_region_refused`, `test_type_ii_below_bell_shape_floor_refused`.
Register: none; proposed for tcad-plan (not edited here): new C-yy "should build_profile refuse every non-bell-shaped point (Ashworth eq 10), not only Type II? Part of the Type I region above beta = gamma^2 + 1 lies below the floor (at gamma 0.6: 1.36 to 2.372) and is still built."

## D-17 implant: I4 model names
Context: the spec's benchmark row writes the new model names as "pearson_II" / "pearson_V"; the five existing builders return lower case (`pearson_i`, `pearson_iv`, `pearson_vi`, `pearson_iii`, `pearson_vii`), asserted by legacy self-tests (profiles 4d, 4g, 4h; range_tables 6). The point gamma 0, beta 3 was reported as "gaussian (fallback, moments select type Gaussian)", although after I4 nothing falls back for want of a builder and the Gaussian is Ashworth's own eq 11 member of the system.
Options: names A upper-case suffix for II and V only; B all upper case (changes legacy assertions); C lower case `pearson_ii`, `pearson_v`, with the type in `pearson_type` ("II", "V"). Gaussian point A keep the fallback wording; B model "gaussian", pearson_type "Gaussian".
Chosen: C and B. Design choice: one spelling for all seven model names; the spec's capitals are read as the type label, which `pearson_type` carries exactly. The Gaussian point still uses `gaussian_profile` (eq 8.9, analytic peak), so the profile is unchanged; only the info dict changes (the `beta_floor` key is dropped with the fallback branch).
Consequence: `tests/test_profiles.py::test_type_ii_v_have_builders_no_gaussian_fallback` asserts `pearson_ii` / `pearson_v` and `pearson_type`; `test_gaussian_point_is_named_gaussian_not_fallback`.
Register: none.

## D-18 implant: I4 status words, Type V membership in code, layout split deferred again
Context: the spec's parameter table marks the Fig. 3 moments second-hand and its Acceptance says they are verified in print in the registry (VP1201b) but second-hand here "until cited by key and page". T-I4-2 fixes the Type V membership test but not where it lives. D-10 left the `profiles/` subpackage split to the milestone that next changes profiles.py, which is this one.
Options: status A keep second-hand; B cite key and page after reading them. Membership A only in the classifier; B one function `on_type_v_curve` used by the classifier and by `PearsonV`, which refuses off-curve moments. Layout A split now; B keep `profiles.py` as one module.
Chosen: B, B, B. The pages were read in this task: ashworth1990 PDF p.4 (eq 13, Type II; eq 16, Type V, as the spec writes them) and PDF p.5 (Fig. 3 caption: data curve and initial guess, Type I, Rp 6.956e-2 um, sigma 2.583e-2 um, gamma 4.267e-1, beta 3.111; fitted Pearson Rp 6.964e-2, sigma 2.562e-2, gamma 4.325e-1, as already carried in `ASHWORTH_ANCHORS`). PROVENANCE therefore labels eqs 13, 16 and the Fig. 3 test vector `verified in print (ashworth1990 PDF p.4, p.5)`. The test vector is the caption's data/initial-guess set and is kept apart from the fitted set in `ASHWORTH_ANCHORS` (never mixed). The split is deferred again: the I4 spec names no layout change, the task is one module, and legacy stdout must stay byte-identical; it moves to the next milestone that changes profiles.py, or a milestone of its own.
Consequence: `TYPE_V_REL_TOL = 1e-9` and `on_type_v_curve` in profiles.py; classification of exact floor points unchanged (self-test 3b output identical). Spec parameter table unchanged; its Implementation section records this entry.
Register: C-14 (settled).

## D-19 implant: I5 lateral sources, Gibbons interpolation, keywords and outputs
Context: I5 (specs/I5_lateral.md). The Interface lists three sources (furukawa1972, hobler1987, placeholder), but the Acceptance (D-5) makes the Gibbons column / sqrt(2) the default lateral source; the Gibbons column is in the plan's registry for B, P, As, Sb at 20, 50, 100, 150 keV only (imp.gibbons.<ion>.<E>keV.dRperp, VERIFIED). The spec does not say how Gibbons is interpolated, whether `source` has a default, which keyword a placeholder takes, where the tilt refusal lives before a recipe schema exists, what the output object is, or how Hobler's depth dependence enters a 2D array.
Options: Gibbons A not a source of lateral.py (default only in words); B source `gibbons1975` supplying dR_perp. Interpolation A tabulated energies only; B linear; C log-log between sheet energies, as every range table here (PROVENANCE Conventions). `source` A defaults to gibbons1975; B required keyword, with `DEFAULT_LATERAL_SOURCE` naming the default for recipes. Placeholder A sigma_x only; B either keyword, converted. Tilt A wait for the recipe schema; B `tilt_deg=0.0` keyword, non-zero refused. Output A array only; B (array, info) with source, keyword, sigma_x_um, dR_perp_um, status word and warnings, as `screen_oxide_profile` returns. Hobler A depth-dependent sigma in the 2D model; B scalar sigma_x at a caller z', cross-check only.
Chosen: B, C, B, B, B, B, B. Design choice. The Gibbons table carries the sixteen registry rows; log-log interpolation inside 20-150 keV, refusal outside. Against the two P sheet values read in D-5 (40 keV 0.0250 um, 60 keV 0.0356 um, not in the registry) the interpolation gives 0.02513 and 0.03570 um (+0.5 %, +0.3 %); reported, not asserted. `source` has no default so no run picks a source silently. The placeholder warning text starts `status: placeholder` and names C-13, C-41. `lateral_distance_um` inverts eq 1 by bisection on math.erfc (no scipy in the module). Hobler coefficients are the one-reader transcription (second-hand) and Tables 3, 4, 6 are not copied.
Consequence: new `src/implant_diffusion/lateral.py`; tests `tests/test_lateral.py` (8, one skipped for T-I5-2/C-41) and two in `tests/test_masking.py`. The spec listed the Furukawa 50 keV and the decades tests as skipped; its Acceptance resolved T-I5-1 and T-I5-3 (class T2), so both run. Added `test_gibbons_default_source_values_and_range` for the default source. No legacy module changed; legacy printed output byte-identical.
Register: C-13, C-41 (settled by D-5, used as such); C-42 (SRIM lateral numbers not used). None new.

## D-20 implant: I6 FVM solver interface, time stepping, boundaries and test placement
Context: I6 (specs/I6_fvm_solver.md). The spec fixes the scheme (eqs 2-5), the start-up default (four BE half-steps, C-32), the Picard tolerance and cap, and its Acceptance fixes the TBD tolerances (T-I6-1). It leaves open: the grid object, the tridiagonal solver, how Picard enters a CN step, what "giles4" does when fewer than two steps are asked, the form of the boundary data (in particular the segregation Robin flux), where the legacy solver's new name lives, and how the subpackage is covered by the V1 hygiene test.
Options: grid A bare face array; B `Grid` from faces (centres, widths, `dose_cm2`). Solver A pure-Python Thomas loop; B `scipy.linalg.solve_banded` (scipy is a declared runtime dependency). Picard A D at the CN midpoint value; B explicit half with D(C^n), implicit half with D(C^{n+1,k}) iterated, change measured in the max norm relative to max|C^{n+1,k+1}|. giles4 with n_steps = 1 A shorten the start-up; B refuse. Segregation A an oxide box coupled as in segregation.py; B eq 7.49 flux h (C_b/m - C_ox) with C_ox held fixed and the face value C_b eliminated through the half cell, giving flux out g_b (C_0 - m C_ox), g_b = a (h/m)/(a + h/m), a = 2 D_0/h_0. Legacy name A copy the explicit code; B `solvers.diffuse_legacy` is `solver.diffuse` itself. Hygiene A leave `glob("*.py")`; B `rglob`, so `solvers/` is scanned too (a tightening).
Chosen: B for every item. Design choice. B for the solver keeps each step O(N) in LAPACK (the 4000-cell, 2000-step constant-surface test runs in about a second); the module docstring and PROVENANCE say scipy is now used outside the extrinsic self-test. Picard B is the standard theta split and reduces to eq 3 when D is constant; it raises `PicardNotConvergedError` (a RuntimeError) after 20 iterations. The boundary is a dict at the surface face; the far face is always no-flux. The fixed-oxide Robin form is the boundary only; the moving interface and oxide box stay in segregation.py. TED/OED multipliers are left to I7 as the spec says.
Consequence: new `src/implant_diffusion/solvers/` (`__init__.py`, `fvm.py`); tests `tests/test_fvm.py`, `tests/test_numerics_rannacher.py`, helper `tests/fvm_reference.py` (the F8 grid rebuilt as `F8_rannacher.py` builds it, and an exp(T L) reference by eigh of M^-1/2 A M^-1/2, assembled without package code). The spec listed the plain-CN guard, the erfc/dose and the spreading tests as skipped until T-I6-1; the Acceptance resolved T-I6-1, so they run. `test_error_table_n1024_matches_prototype` stays skipped (Acceptance: prototype only). Added `test_four_vs_two_half_step_error_ratio_fine_dt` (the ratio row had no test name), `test_grid_and_input_refusals`, `test_segregation_bc_limits`, `test_legacy_entry_point_is_solver_diffuse`, `test_prototype_grid_is_the_f8_grid`. Test inputs: solver.py self-test 1 and extrinsic.py self-test 3 stand-ins; the constant-surface domain is 0-2 um (not 0.9) so the far no-flux face stays below 1e-4 of the 1e-3 Cs level. solver.py unchanged; legacy printed output byte-identical.
Register: C-32 (settled, used as the default). None new.

## D-21 implant: I7 TED sets, the S(t, x) hook through the FVM solver, and what the hook multiplies
Context: I7 (specs/I7_ted.md). The spec keeps the ICF closed forms, names Stolk's 1.38 eV a sensitivity set, and adds a hook `supersaturation: {callable}|{from_file}` with no default numbers, D = S_user D_intrinsic (Vol I ch03, no source equation). It leaves open: how a set is selected and how "1.38 never with 3.8" is enforced; the Stolk prefactor (the spec table carries only E_311); the file format; whether the supplied S passes through eq 7.52 like the closed-form and override values; how the hook reaches the I6 solver; the label rule; and the interface names `model="box"|"depth"`, `vacancy=`, which differ from the existing keywords.
Options: sets A accept set objects; B registered names only (as D-13), `TedSet` frozen, its constructor refusing a duration energy of 3.8 eV. Stolk set A borrow the ICF prefactor 1.22e-2 with 1.38 eV; B carry E_311 = 1.38 and E_evap = 3.57 and refuse evaluation until the eq 16 prefactor 1/(4 pi alpha Gamma) has a source. Hook factor A the supplied S multiplies D_A literally for every species; B the supplied S is the interstitial supersaturation and enters eq 7.52 (f_I S + f_V C_V/C_V*, chosen vacancy model), which equals A for f_I = 1 (B, P). Solver A explicit `diffuse_variable`; B `solvers.diffuse_fvm` with a new optional `d_multiplier(t)` (explicit CN half at t_n, implicit half at t_n+1; BE half-steps at their end time) on a new `Grid.vertex(x)` (values on the legacy nodes, half cells at the ends, face spacing = node spacing, so the semi-discretization is solver.py's with mirror ends; no-flux only). File A YAML; B JSON `{label, t_s, S}` or with `x_um` and one S row per time, bilinear inside the table, refused outside it. Label A optional; B required (callable: in the mapping; file: in the file or the mapping, refused if they differ). Keywords A add `model=`/`vacancy=` aliases; B keep `depth_dependent`/`vacancy_model` (the recipe fields of Vol I tab:imp:steps use these names).
Chosen: B for every item. Design choice. Stolk's page was read in this task (stolk1997 PDF p.18, journal p.6047: eq 16 [I_e]/[I*] = 1/(4 pi alpha Gamma) exp((E_f - E_b)/kT), Gamma = exp(S_f/k); eq 17; E_b + E_m = E_evap = 3.57 eV; E_311 = 3.18 - 1.8 = 1.38 eV; S about 4000 at 800 C and 400 at 1000 C); S_f is not printed there, so `supersaturation(T, set="stolk1997_E311")` raises `TedSetError` naming C-29. B for the hook factor keeps one rule for every outside supersaturation (the oxidation override already goes through eq 7.52) and matches the Vol I equation where f_I = 1. Hook mode refuses: no source or both sources ("no built-in S(t)", C-12), a non-mapping (a constant goes in `supersaturation_override`), hook with override, hook with `depth_dependent` (the hook carries its own x dependence), S <= 0 or non-finite or of the wrong shape (zero too: the steady-state vacancy ratio is 1/S, and the override path already refuses S <= 0), time <= 0. The FVM step count is `n_steps` in the mapping, default 2000 (`HOOK_N_STEPS_DEFAULT`, numerical setting). The spec test `test_prefactors_1p22e-2_and_3p08e-15_from_registry` is named `test_prefactors_1p22em2_and_3p08em15_from_registry` ('-' and '.' are not valid in a Python name). Its tolerance is the module's stated 1 % (self-tests 1, 3), not T2: eq 8.43 with a = 2.7e-8 cm gives 1.2251e-2, which rounds to 1.23e-2; a = 5.41e-8/2 = 2.705e-8 would give 1.2184e-2, but then eq 8.47 gives 3.097e-15 instead of the printed 3.08e-15 (3.0797e-15 at 2.7e-8, T2 holds). Reported, not changed (spec Parameters: a = 2.7e-8, second-hand).
Consequence: ted.py gains `TedSet`, `TED_SETS` (`icf` default, `stolk1997_E311`), `DEFAULT_TED_SET`, `ted_set()`, `TedSetError`, the printed values `S_PREFACTOR_PRINTED`, `S_ENERGY_PRINTED_EV`, `TAU_PREFACTOR_PRINTED_S`, `TAU_ENERGY_PRINTED_EV` and the Stolk constants; `supersaturation(T, set="icf")` evaluates exactly as before. ted_anneal.py: `anneal_with_ted(..., supersaturation=None)`; closed-form info gains `supersaturation_source` and `ted_set` (profile bit-identical, asserted against a rebuild of the pre-I7 path); hook info carries `S_min`, `S_max`, `enhancement_max`, `provenance.supersaturation` {kind, label[, path, sha256]}, with tau and the phase budgets None. fvm.py: `Grid(faces, centres_um=None)`, `Grid.vertex`, `diffuse_fvm(..., d_multiplier=None)`; with no multiplier every I6 path is unchanged (I6 tests pass unchanged). Tests: three in test_ted.py, nine in test_ted_hook.py, three in test_fvm.py. Cross-check tolerances are design choices: constant hook S against solver.py 1e-4 of peak (observed 3.6e-5 B, 8.0e-5 As, the explicit reference's own step error); the figure 8.47 box handed to the hook against the closed-form box at 800 C, 120 s, n_steps 4800, 1e-3 of peak (observed 2.0e-5; 1e17 crossing 192.5 nm both); vertex grid against solver.py 1e-6 of peak (the I6 tolerance). Legacy printed output byte-identical.
Register: C-12 (no S(t) default; hook only), C-29 (1.19 default; Stolk set named, not evaluable), C-34 (cite by page), C-20 (Table 7.4 f_I). Proposed for tcad-plan (not edited here): (1) new C-yy "the hook's S enters eq 7.52 (f_I S + f_V C_V/C_V*), not D = S D_A literally; equal for B and P, differs for As and Sb; Vol I ch03 hook paragraph to say which"; (2) C-29 note "the stolk1997_E311 set needs Gamma = exp(S_f/k) for its eq 16 prefactor; S_f not printed on p.6047 (ref. 15 of the paper)"; (3) C-34 note "1.22e-2 rounds from a = 2.705e-8 (1.2184e-2), not from the example's a = 2.7e-8 (1.2251e-2), while 3.08e-15 rounds from a = 2.7e-8".

## D-22 implant: I7 gate item 6 example recipes as data, no recipe loader yet
Context: the I7 spec lists `tests/test_recipe.py::test_example_reproduces_fig_8_35_box_claims` (Vol I ch03 gate item 6: the YAML example reproduces the Fig. 8.35 box claims). Vol I ch03 prints the cold example (`recipes/example_b_10keV_ted.yaml`) and says the hot companion is a second file; no accepted spec defines `load_recipe`, `run_recipe` or the schema validator, and the recipe has no grid key. PyYAML is installed but not a declared dependency.
Options: A implement a recipe loader and runner in src now; B ship the two files as data and let the test read them and call the public functions, accepting only the fields the example uses; C skip the test. Folder A `recipes/` (Vol I text); B `examples/` (coding contract section 6, the oxidation repo's O2 layout). Grid A a test constant; B `conditions.grid` (the envelope's repository-specific conditions mapping). PyYAML A runtime dependency; B dev extra only.
Chosen: B, B, B, B. Design choice: the loader and validator belong to a spec that defines them (I9 or a recipe milestone), and C would leave gate item 6 unchecked. The files are the Vol I example as printed plus `conditions.grid` (0-0.4 um, 801 points, the ted_anneal.py self-test grid); the hot file differs only in name and the anneal step (1000 C, 10 s). Asserted: both Fig. 8.35 statements with self-tests 3 and 4 thresholds (T8), and the 1e17 crossings 135 / 192 nm as a regression on self-test 4's printed digits (T2, 0.5 nm). A lint test checks that src/ never names the example.
Consequence: new `examples/example_b_10keV_ted.yaml`, `examples/example_b_10keV_ted_hot.yaml`, `tests/test_recipe.py` (2 tests); `pyyaml` added to the `dev` extra (already installed; no runtime change).
Register: none; proposed for tcad-plan (not edited here): the recipe loader/validator (`load_recipe`, `run_recipe`, tab:suite:validation rows, `test_recipe_rejects_*`) has no milestone spec in the implant repo; Vol I says `recipes/`, the repos use `examples/`.
