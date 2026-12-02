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

## Tolerance classes (D-3)

Copied from tcad-plan `notes/TOLERANCES.md` (design choice, 2026-12-02).
A class never loosens a tolerance that Vol I or a legacy test already states: a stated tolerance always wins.

| class | applies to | test |
| --- | --- | --- |
| T1 transcription | a parameter compared with the digits printed in its source | stored value equals the printed value exactly (string or `==` on the parsed float) |
| T2 quoted digits | an own-calculation or repo number quoted to n significant digits (benchmark or regression) | `abs(computed - quoted) <= 0.5 * 10**(e - n + 1)`: half a unit in the last quoted digit. An "about X" row uses the digits of X |
| T3 printed worked example | a printed book result recomputed with the book's own constants (`book_examples` mode) | relative 2.5 % (Vol I ch05 I2); in `exact` mode the row is a separate T2 own-calculation row |
| T4 Monte Carlo | a Cpk or other MC statistic, N = 20 000, fixed `numpy.random.Generator` seed | absolute 0.03 on Cpk (ch02 baseline tolerance, applied to every Cpk row); relative 3 % on a sigma or RSS |
| T5 model vs eye-read data | a model curve against points read by eye from a printed plot (±5 Å reading) | relative 4 % per point (worst case found 3.2 %, `figures/src/massoud_pairing.py`); a "low by x-y %" row is an inequality band widened to the nearest 5 % |
| T6 identity | an exact identity evaluated in floating point (dose conservation, symmetric sums, round trips with a closed form) | relative 1e-10, or the tolerance the row states if tighter |
| T7 numerics | a convergence order or an iterative-solver identity | order within 0.2 of nominal (or the row's floor); iterative solver relative 1e-6 |
| T8 direction | a row that only states a sign, an ordering or a refusal | exact (the inequality or the exception) |

Notes
- A row that is "regression" (expected value is an earlier run of the same code) stays labelled `regression`, never `benchmark`.
- A row whose expected value is to be produced by the implementation itself (for example a rerun under a new default
  set) is reported in the module's output and in PROVENANCE, not asserted, until a second independent script agrees.
- The 2.5 % book tolerance and the 0.03 Cpk tolerance are Vol I's own; T2, T5, T6, T7 values are this design choice.

## Spec index

| milestone | file | status | open items |
| --- | --- | --- | --- |
| I1 | `I1_package_pytest.md` | implemented | 0 (resolved 2026-12-02) |
| I2 | `I2_constants_modes.md` | implemented | 0 (resolved 2026-12-02) |
| I3 | `I3_diffusivity_sets.md` | implemented | 1 (T-I3-3: Haddara P fit off, D-7/D-13) |
| I4 | `I4_pearson.md` | implemented | 0 (resolved 2026-12-02; proposed register item in D-16) |
| I5 | `I5_lateral.md` | implemented | 0 (T-I5-2 kept as a cross-check, not asserted; C-41) |
| I6 | `I6_fvm_solver.md` | implemented | 0 (resolved 2026-12-02; n=1024 table prototype-only, T-I6-1) |
| I7 | `I7_ted.md` | implemented | 0 (Stolk set named but not evaluable, C-29, D-21; recipe loader unspecified, D-22) |
| I8 | `I8_mobility.md` | implemented | 0 (resolved 2026-12-02; sidecar field in I9, D-23) |
| I9 | `I9_export.md` | implemented | 0 (resolved 2026-12-02, D-24 to D-26; V_bi and remap rows belong to the device repo, T-I9-1; docs items 5, 7 partly done) |
