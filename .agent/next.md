# Next (checkpoint, 2026-12-02)
Done: I1; I2 (constants modes, D-12); I3 (diffusivity sets, D-13, D-14); I4 (Pearson II and V, D-15 to D-18); I5 (lateral.py, D-19); I6 (solvers/fvm.py, D-20).
Next step: I7 (specs/I7_ted.md, accepted; TED/OED enter diffuse_fvm as a time-dependent D multiplier).
Open these: specs/I7_ted.md, src/implant_diffusion/solvers/fvm.py, ted.py, ted_anneal.py, DECISIONS.md D-20.
Waiting on the maintainer: T-I3-3 (Haddara P low-T range; P fit stays off); registry note proposal in D-13; proposed register item in D-16 (bell-shape refusal for every type, not only II).
Don't redo: legacy output changes from I2 are listed in D-12; I4, I5, I6 changed no legacy output; Gibbons lateral rows are the 16 registry values (D-19); the FVM engine reproduces F8_rannacher.py to its printed digits (D-20).
Deferred by D-10, D-18: range_tables -> ranges.py + data/*.yaml, profiles/ subpackage; Vol I fig02 "add Types II and V regions" not done (figure work, not in the I4 spec).
