Milestone: I9
Status: draft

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
| integration: V_bi from file doping (1e16/1e17) | 0.77384 V | TBD | own calc `figures/src/F11_pn_equilibrium.py` (Vol I ch05) |
| integration: dose through remap, provenance survives | conserved; fields present | TBD | Vol I ch05 "Cross-repository check" |
| V5: every figure script regenerates from clean checkout | diff report clean | exact | Vol I ch05 tab:build-gates V5 |

## Tests
- `tests/test_export.py::test_export_roundtrip_and_invariants` (one assertion per invariant 1-6; Vol I ch03 tab:imp:newtests)
- `tests/test_export.py::test_reader_refuses_other_major`
- `tests/test_export.py::test_sidecar_parameter_sets_and_constants_mode`
- `tests/test_export.py::test_warnings_copied_placeholder_and_ct_validity`
- `tests/test_export.py::test_gaussian_shallow_dose_shortfall_recorded`
- `tests/test_export.py::test_2d_export_is_schema_1p1`
- `tests/test_integration_handoff.py::test_abrupt_junction_file_for_vbi_0p77384` (writes the file; assertion runs in the device repo; skip until T-I9-1)
- `tests/test_figures.py::test_all_figures_regenerate` (V5)
- `tests/test_docs.py::test_readme_has_no_icf_year_and_uses_pytest` (docs checklist items 1, 3)

## Open items
- C-22 (open, decision): handoff by file only, no imports.
- C-11, C-31 (open): no solubility or active-limit clip; `net_doping` flagged `assumed_full`.
- C-13 / C-41: placeholder lateral values must carry the flag into the sidecar.
- C-09 (settled): ICF edition; README year removed (docs item 1).
- T-I9-1: tolerances for the integration V_bi and remap-dose checks are not stated in Vol I; the test sits across two repos and its owner side is not specified beyond "communicates only through the file".
- Docs checklist (Vol I ch03 sec:imp:docs items 1-10) has no numeric benchmark; acceptance is by review, not assertion.
