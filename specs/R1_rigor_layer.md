Milestone: R1 (cross-cutting rigor layer; not a Vol I ch05 row)
Status: draft

# R1: provenance chains, units as types, symbolic re-derivations, uncertainty

## Purpose
Make every number in the package checkable by a machine, not only by a reader of PROVENANCE.md. Four parts, the
maintainer's picks 1, 2, 3 and 5 (2026-12-04): (1) a provenance record per constant with a checker that re-computes
the chain from the printed text to the value the model uses; (2) units as types at the API boundary and in the
checker (pint); (3) SymPy re-derivations of the model equations and their limits, independent of the package;
(5) the uncertainty each source states, carried into results. Twin spec in the oxidation repo; shared spec in
tcad-plan `notes/provenance_spec.md`. Serves every gate: a benchmark can only pass on traced numbers.

## Equations
- Gaussian implant profile, eq 8.9 with Dt = 0 (plummer2023icf): dose and peak, own derivation in
  `tests/derivations/implant.py::gaussian_implant`; moments by the eq 8.10-8.13 definitions (`central_moments`).
- Pearson coefficients a, b0, b1, b2 (ashworth1990 eqs 3, 4): own derivation from Pearson's equation by the moment
  recursion (`pearson_coefficients`).
- Limited-source Gaussian (ICF eq 7.15) and constant-source erfc (eq 7.26) with the predeposited dose (eq 7.27):
  PDE, boundary and dose checks (`limited_source`, `constant_source`).
- Sequential anneals add their Dt, and an annealed Gaussian implant has variance dRp^2 + 2 D t: convolution of heat
  kernels (`sequential_anneals`, `implant_after_anneal`).
- Fermi-level diffusivity, eqs 7.43-7.45, and Arrhenius, eq 7.46 (`fermi_level_diffusivity`, `arrhenius`).
- First-order propagation: sigma_y^2 = sum_i (df/dx_i sigma_i)^2 with central differences (own calculation).

## Interface
- `src/implant_diffusion/data/provenance.yaml`: records (`site`, `quantity`, `code_units`, `status`, `source`
  {key, citation, doi|isbn, page_pdf, locator}, `printed` {text|cells, units, transcribed_from}, `verified_by`,
  `uncertainty` {status: stated|not_stated|not_read|exact|design choice, ...}, optional `registry`,
  `registry_cells`, `runtime`, `dispute`, `decision`, `same_as`, `formula`). Source fields of registry-backed
  records are filled by tcad-plan `tools/provenance_sync.py`.
- `provenance.check()` -> failures by category: UNTRACED, ORPHAN, INCOMPLETE, BROKEN, UNVERIFIED, DISPUTED,
  UNCERTAINTY. `scripts/check_provenance.py [--strict] [--list] [--json]`. Scanned: module-level UPPER_CASE
  constants and dataclass defaults of the package's top-level modules; not scanned: paperstyle.py,
  interactive.py, examples.py (plotting and UI numbers), units.py, provenance.py, typed.py, uncertainty.py, and the
  `solvers/` subpackage (numerical settings, no physical constants at module level).
- `typed.py`: intrinsic_diffusivity, thermal_budget, diffusion_length, range_statistics, gaussian_profile,
  drivein_profile on pint Quantities; a bare float raises TypeError, a wrong dimension raises DimensionalityError.
- `uncertainty.intrinsic_diffusivity(species, temp_c, set, sigma_temp_c)` -> `Uncertain` (value, sigma,
  contributions, unknown inputs).

## Parameters
None new. Every existing number gets a record or fails as UNTRACED; tolerances below are design choices (D-35).
Two inline literals got a module-level name so they can carry a record: `segregation.SI_CONSUMED_FRACTION` (0.44)
and `ted_anneal.OED_S_QUOTED` (9.27); values unchanged.

## Benchmarks
| quantity | expected | tolerance | source |
| --- | --- | --- | --- |
| printed value x pint factor vs code value | equal | rel 1e-9 | own calculation (checker) |
| typed API vs float core | equal | rel 1e-14 | own calculation |
| profiles, drive-in, predep, D(r) vs SymPy derivation | equal | rel 1e-12 (erfc 1e-11) | own derivation |
| linear propagation vs Monte Carlo (200 000 draws) | equal | rel 3 % | own calculation |

## Tests
`tests/test_provenance.py` (ratchet against `tests/data/provenance_known_failures.txt`, mutation tests that the
checker catches a unit slip, a miscopied digit, a runtime conversion slip and a dropped record; the 18 audited
Gibbons cells break and nothing else in that table), `tests/test_units_typed.py`, `tests/test_derivations.py`
(SymPy only), `tests/test_derivations_vs_code.py`, `tests/test_uncertainty.py`.

## Open items
- Disputed, recorded and not changed here (proposed register entries, A2 audit and R2 report): 18 Gibbons LSS
  last-digit misreads (C-50); Table 7.4 f_I applied to the oxidation repo's AM82-based S, and the quoted S = 9.27
  against the measured AM82 Table I boron enhancement 3.14 (C-49); Si consumed fraction 0.44 vs 1/2.2 (C-51);
  ion masses labelled Gibbons but modern atomic weights (C-53).
- Untraced: local SRIM/TRIM tables (no printed page) and `damage.U_KG` (CODATA 2018 digits). Uncertainty not read
  for most numbers; many second-hand records lack a page.
