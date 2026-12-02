# Next (checkpoint, 2026-12-02)
Done: I1 to I9, all milestones. I9: spec accepted under delegation (D-24); export.py structure.h5 + sidecar + reader (D-25); figures/make_figures.py with V5 text report, docs checklist, CHANGELOG, CITATION (D-26).
Next step: confirm in CI that the HDF5 tests (h5py from the dev extra) and the V5 report diff pass on 3.10 to 3.13; then set specs/I9_export.md to verified.
Open these: specs/I9_export.md (Implementation: docs items 5 and 7 partly done), DECISIONS.md D-24 to D-26, tests/test_export.py, figures/make_figures.py.
Waiting on the maintainer: T-I3-3; T-I9-1 (V_bi and remap asserted in the device repo); register proposals in D-13, D-16, D-21, D-22, D-25 (2D axis naming, ch01 relative_error shape, constants keys), D-26 (docs items 2 and 9 premises).
Still open: PROVENANCE full row format (item 5); schemas/ (item 7, needs the recipe loader, D-22); figure plan of Vol I tab:imp:figs (fig02 II/V, fig04 2D, fig06 fan, fig08 Stolk, fig12 Masetti, new panels) and docs/ demos; README/PROVENANCE regeneration (V5 wording); release tag (not made).
Don't redo: legacy loop output byte-identical through I9 (electrical banner line since I8); PNG pixels are not a V5 target; the HDF5 path was smoke-tested locally only with a throwaway stand-in, never real h5py.
