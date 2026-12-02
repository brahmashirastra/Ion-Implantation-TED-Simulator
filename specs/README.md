# specs/

One spec per module, written and reviewed before the code. Tests are written from the spec's benchmark table. This folder holds specs only, no code.

## Required header

Every spec file starts with exactly these two lines (parsed by tcad-plan `tools/status.py`):

```
Milestone: <ID from Vol I chapter 5, e.g. I4>
Status: draft|accepted|implemented|verified
```

## The seven required parts

| Part | Content |
| --- | --- |
| Purpose | one paragraph, and which milestone and gate it serves |
| Equations | numbered, each with a citation key and the equation or table number in the source, or "own derivation" with the derivation |
| Interface | inputs, outputs, units zone, error conditions, which parameter-set names are accepted |
| Parameters | table with columns: symbol, value, unit, source key + locator, status word (`verified in print`, `second-hand`, `own calculation`, `design choice`) |
| Benchmarks | table with columns: quantity, expected, tolerance, source or own-calculation script; every row becomes an assertion |
| Tests | file names and test names that assert the benchmarks; skipped tests name their open item |
| Open items | register IDs (C-xx) touching the module and the default being used |

## Lifecycle

- draft: written by the maintainer or by the assistant on request.
- accepted: every benchmark row has a source. The assistant implements only accepted specs.
- implemented: code and tests exist and pass.
- verified: the milestone gate has passed.

A change to an accepted spec is a new `DECISIONS.md` entry plus a spec edit, in the same commit as the code that depends on it.

## Template

File name: milestone ID or module, e.g. `I4_pearson.md`.

```
Milestone: I4
Status: draft

# <module>: <one-line title>

## Purpose
## Equations
## Interface
## Parameters
| symbol | value | unit | source key + locator | status |
## Benchmarks
| quantity | expected | tolerance | source or own-calculation script |
## Tests
## Open items
```

## Spec index

| milestone | file | status | open items |
| --- | --- | --- | --- |
| I1 | `I1_package_pytest.md` | draft | 3 |
| I2 | `I2_constants_modes.md` | draft | 3 |
| I3 | `I3_diffusivity_sets.md` | draft | 9 |
| I4 | `I4_pearson.md` | draft | 4 |
| I5 | `I5_lateral.md` | draft | 7 |
| I6 | `I6_fvm_solver.md` | draft | 3 |
| I7 | `I7_ted.md` | draft | 6 |
| I8 | `I8_mobility.md` | draft | 5 |
| I9 | `I9_export.md` | draft | 6 |
