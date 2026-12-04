# Next (checkpoint, 2026-12-04)
Done: I1 to I9; R1 rigor layer (D-35, specs/R1_rigor_layer.md draft): data/provenance.yaml (293 records, 1095 numbers, 55 pass), checker + ratchet (700 named failures), typed.py (pint), tests/derivations/ (SymPy), uncertainty.py.
Next step: CI run of the R1 tests on 3.10 to 3.13; then read uncertainty and pages for second-hand records, removing ratchet lines as they pass.
Open these: DECISIONS.md D-35, specs/R1_rigor_layer.md, src/implant_diffusion/data/provenance.yaml, tests/data/provenance_known_failures.txt.
Waiting on the maintainer: register decisions on the proposed C-49 (OED f_I and quoted S), C-50 (18 Gibbons cells), C-51 (0.44), C-53 (ion masses); earlier items in D-13 to D-26; T-I3-3; T-I9-1.
Still open: PROVENANCE full row format; schemas/ (needs the recipe loader, D-22); SRIM/TRIM tables and U_KG untraced.
Don't redo: units.py and provenance.py are byte-identical with the oxidation repo; record sources come from tcad-plan tools/provenance_sync.py; legacy output and the V5 report were unchanged by R1.
