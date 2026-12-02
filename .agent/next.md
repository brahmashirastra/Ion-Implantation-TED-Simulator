# Next (checkpoint, 2026-12-02)
Done: I1; I2 (D-12); I3 (D-13, D-14); I4 (D-15 to D-18); I5 (D-19); I6 (D-20); I7 (TED sets, S(t, x) hook via diffuse_fvm, D-21; example recipes as data, D-22); I8 (named mobility models, D-23).
Next step: I9 (specs/I9_export.md, still draft with 6 open items: draft to accepted first; no code before the maintainer accepts it).
Open these: specs/I9_export.md, DECISIONS.md D-21 to D-23; sidecar inputs: constants.sidecar_block(), set_banner(), electrical.DEFAULT_MOBILITY_MODEL and MobilityResult.warnings, ted_anneal info["provenance"].
Waiting on the maintainer: T-I3-3; registry note in D-13; register item in D-16; three register proposals in D-21 (hook factor via eq 7.52, Stolk Gamma, 1.22e-2 rounding); recipe loader milestone (D-22).
Don't redo: I4 to I7 changed no legacy output; I8 added one banner line to electrical.py output (D-23); stolk1997_E311 is named but refused on evaluation; no S(t) default numbers anywhere.
Deferred by D-10, D-18, D-22: range_tables -> ranges.py + data/*.yaml, profiles/ subpackage; fig02 Types II/V regions; load_recipe/run_recipe.
