Milestone: I9
Status: implemented

# export: `structure.h5` + JSON sidecar; docs cleanup; figures regenerate

## Purpose
Write the suite structure file (schema 1.0; 2D masked output as 1.1) with its JSON sidecar, the only coupling to the device repo; finish the docs cleanup list; make every figure regenerate from a clean checkout. Serves milestone I9, gate V5 and the cross-repository integration test (Vol I ch05 tab:ms-imp, tab:build-gates, "Cross-repository check"; ch01 sec:suite:contract; ch03 sec:imp:export, sec:imp:docs, sec:imp:figs).

## Equations
1. `net_doping = sum N_D - sum N_A` + substrate background; B, In acceptors; P, As, Sb donors (repo `diffusivity.py` `DOPANT_TYPE`; Vol I ch03 sec:imp:export).
2. Dose check `Q = integral C dx` (x um, factor 1e-4 to cm).
3. Integration analytic check `V_bi = U_T ln(N_A N_D / n_i^2)` (Vol I ch05 "Cross-repository check"; computed on the device side).

## Interface
- `export_structure(res, path_stem)` writes `<stem>.h5` and `<stem>.json`; layout per Vol I ch01 tab:suite:h5: root attrs `schema_version`, `producer`, `sidecar_sha256`, `dimension`; `/mesh/x` (um, strictly increasing, x >= 0 silicon); `/fields/<species>` (chemical, cm^-3); `/fields/net_doping` (attr `activation = "assumed_full"`); `/layers/oxide_thickness`, `/layers/x_original_surface`; optional `/fields/interstitial_supersaturation`.
- Grid = solver grid (uniform legacy, graded FVM).
- Sidecar: constants mode block (I2), `parameter_sets` with diffusivity set (I3) and mobility model (I8), recipe name/path/sha256, warnings, dose checks.
- Warnings copied: concentration above mobility validity (1e20 for CT), placeholder lateral value (I5), wet-oxide extrapolation from thermal history, `h` without source, refused-then-overridden options.
- 2D: schema 1.1, fields `[n_y, n_x]`, `/mesh/y` and `/mesh/x`.
- Errors: dose check failure raises (except documented Gaussian analytic-peak shortfall, recorded in sidecar); writer refuses non-finite or negative species.

## Parameters
| symbol | value | unit | source key + locator | status |
| --- | --- | --- | --- | --- |
| schema version (1D) | 1.0 | - | Vol I ch01 tab:suite:h5 (spec) | design choice |
| schema version (2D) | 1.1 | - | Vol I ch03 sec:imp:export | design choice |
| net_doping consistency | 1e-12 | relative | Vol I ch01 invariant 3 (spec) | design choice |
| dose check on export | 1e-3 | relative | Vol I ch03 sec:imp:export (spec) | design choice |
| integration case doping | N_A 1e16, N_D 1e17 | cm^-3 | Vol I ch05 "Cross-repository check" | design choice |

## Benchmarks
| quantity | expected | tolerance | source or own-calculation script |
| --- | --- | --- | --- |
| every dataset `units` attr equals sidecar | true | exact | Vol I ch01 invariant 1 |
| `/mesh/x` strictly increasing, finite; species finite, >= 0 | true | exact | Vol I ch01 invariant 2 |
| net_doping vs signed species sum | equal | 1e-12 relative | Vol I ch01 invariant 3 |
| stored dose vs recomputed integral | equal | 1e-3 relative | Vol I ch01 invariant 4; ch03 sec:imp:export |
| sidecar hash | matches | exact | Vol I ch01 invariant 5 |
| write-read round trip | arrays reproduced | exact | Vol I ch01 invariant 6 |
| reader with other MAJOR | refuses, names both versions | exact | Vol I ch01 "Versioning"; ch03 gate item 7 |
| integration: V_bi from file doping (1e16/1e17) | 0.77384 V | device repo (T-I9-1); skipped here, not asserted | own calc `figures/src/F11_pn_equilibrium.py` (Vol I ch05; tcad-plan registry `bench.pn.Vbi`, recomputed VR#21) |
| integration: dose through remap, provenance survives | conserved; fields present | device repo (T-I9-1); not asserted here | Vol I ch05 "Cross-repository check" |
| integration, writer side: abrupt-junction file doping (N_A 1e16, N_D 1e17) | written values equal the inputs | exact | Vol I ch05 "Cross-repository check" (Acceptance, T-I9-1) |
| integration, writer side: stored dose vs recomputed integral and closed form | equal | T6 (relative 1e-10) | Vol I ch01 invariant 4; tolerance class T6 (Acceptance) |
| V5: every figure script regenerates from clean checkout | diff report clean | exact | Vol I ch05 tab:build-gates V5 |

## Tests
- `tests/test_export.py::test_export_roundtrip_and_invariants` (one assertion per invariant 1-6; Vol I ch03 tab:imp:newtests)
- `tests/test_export.py::test_reader_refuses_other_major`
- `tests/test_export.py::test_sidecar_parameter_sets_and_constants_mode`
- `tests/test_export.py::test_warnings_copied_placeholder_and_ct_validity`
- `tests/test_export.py::test_gaussian_shallow_dose_shortfall_recorded`
- `tests/test_export.py::test_2d_export_is_schema_1p1`
- `tests/test_integration_handoff.py::test_abrupt_junction_file_for_vbi_0p77384` (writes the file and reads it back: doping exact, dose T6; HDF5, runs where h5py is installed)
- `tests/test_integration_handoff.py::test_abrupt_junction_payload_doping_and_dose` (same assertions on the in-memory payload, no h5py)
- `tests/test_integration_handoff.py::test_vbi_0p77384_from_file_doping` (skipped: T-I9-1, the assertion belongs to the device repo)
- `tests/test_export.py::test_sidecar_records_constants_mode` (listed in specs/I2_constants_modes.md)
- `tests/test_figures.py::test_all_figures_regenerate` (V5)
- `tests/test_docs.py::test_readme_has_no_icf_year_and_uses_pytest` (docs checklist items 1, 3)

## Open items
- C-22 (open, decision): handoff by file only, no imports.
- C-11, C-31 (open): no solubility or active-limit clip; `net_doping` flagged `assumed_full`.
- C-13 / C-41: placeholder lateral values must carry the flag into the sidecar.
- C-09 (settled): ICF edition; README year removed (docs item 1).
- T-I9-1: tolerances for the integration V_bi and remap-dose checks are not stated in Vol I; the test sits across two repos and its owner side is not specified beyond "communicates only through the file".
- Docs checklist (Vol I ch03 sec:imp:docs items 1-10) has no numeric benchmark; acceptance is by review, not assertion.

## Acceptance (2026-12-02)
Status set to accepted under the maintainer's delegation, 2026-12-02 (the maintainer delegated the open items; the delegate decided them as listed here). Basis: every benchmark row asserted in this repo has a source and a tolerance; the two rows that belong to the device repo say so. Stated tolerances win: net_doping consistency 1e-12 relative and the dose check on export 1e-3 relative are the Parameters rows and are used unchanged. Decision record: D-24.

- C-22: hand-off by file only, no imports between repos. This is already the suite rule (CLAUDE.md, Vol I ch01 sec:suite:contract); settled for this spec.
- C-11 / C-31: no solubility or active-limit clip. `/fields/net_doping` carries the attribute `activation = "assumed_full"`; the sidecar repeats it on the net_doping field entry with the register item names (C-11, C-31). Concentrations above the Caughey-Thomas mobility validity (1e20 cm^-3, `electrical.CT_VALID_MAX_CM3`) are copied into the sidecar warnings.
- C-13 / C-41: settled (D-5, D-19); a `placeholder` lateral source carries `status: placeholder` into the sidecar warnings.
- T-I9-1: the V_bi 0.77384 V and remap-dose assertions belong to the device repo, outside this work. On the implant side the integration test writes the abrupt-junction file (N_A 1e16, N_D 1e17 cm^-3) and asserts what the writer owns: the file's doping values exactly and the dose at T6. The V_bi check stays a skipped test whose reason names T-I9-1 and the device repo. No tolerance is invented for it.
- Docs checklist (Vol I ch03 sec:imp:docs items 1-10): accepted by review; each item is listed in the Implementation section as done or not done with the reason.
- C-09 (settled): ICF cited by catalogue data, no year in the README.

## Implementation (2026-12-02)
- Code: `src/implant_diffusion/export.py`: `structure_payload(res)` (arrays + sidecar, pure Python/NumPy, every writer check), `export_structure(res, path_stem)` (writes `<stem>.h5` and `<stem>.json`), `read_structure(path_stem, reader_version="1.1")`, `check_version`, `check_units`, `dataset_units_key`, `gaussian_outside_fractions`, `ExportError`. h5py is imported lazily inside the writer and reader; optional extra `export = ["h5py>=3.8"]`, also in `dev`, so CI (`pip install -e .[dev]`) runs the HDF5 tests.
- Decisions: D-25 (the `res` mapping, sidecar keys matched to the oxidation repo and Vol I ch01, 2D axes and dose, background, Gaussian shortfall, warnings, integration grid).
- Tests: `tests/test_export.py` (the six listed tests plus `test_sidecar_records_constants_mode`, `test_payload_invariants_without_h5py`, `test_reader_refuses_other_major_file`, `test_2d_roundtrip`, `test_writer_refusals`); `tests/test_integration_handoff.py` (payload and file tests for the abrupt junction, the V_bi skip naming T-I9-1). Without h5py, the four file tests skip with a reason saying they run in CI; everything else runs locally.
- Numbers (own calculation, this module): example recipe (boron 10 keV, 5e13 cm^-2, Gaussian, 0-0.4 um, 801 points): on-grid dose 4.8563e13 cm^-2, expected shortfall above the surface 2.8743 % (beyond the grid 7.6e-46), relative error against Q (1 - shortfall) 4.3e-6, under the 1e-3 check; abrupt junction: phosphorus 9.95e12 cm^-2 = 1e17 x 0.995 um, boron 1.005e12 cm^-2 = 1e16 x 1.005 um (T6).
