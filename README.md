# Ion Implantation and TED Simulator

Python models of ion implantation, dopant diffusion, and transient
enhanced diffusion (TED) in silicon. Built from Plummer and Griffin,
*Integrated Circuit Fabrication: Science and Technology* (ICF),
chapters 7 and 8, with cited sources filling in where those chapters
stop.

## Sourcing

Every constant and equation traces to a specific equation, table or
figure in a named source. Where the model needs a value that no source
supplies, it falls back to something simpler, usually a Gaussian, and
`PROVENANCE.md` says which value is missing and why. Equations printed
by more than one source carry every printing; the single deviation from
a printed equation follows two other sources that print it the other
way.

`PROVENANCE.md` maps every number to its source, lists what is still
unsourced, and names the project boundary.

## Modules

| Module | Covers | Printed targets reproduced |
| --- | --- | --- |
| `constants.py`, `adapters.py` | Locked constants, modes `exact` (default) and `book_examples`; Celsius to kelvin and kT (I2) | Book mode reproduces the Table 7.3 example; exact mode 1.42e-15 cm2/s for As at 1000 C |
| `moments.py` | Profile moments, eqs 8.10 to 8.13 | Gaussian returns gamma 0, beta 3 exactly |
| `profiles.py` | Gaussian (eq 8.9); Pearson types I, III, IV, VI, VII (Ashworth 1990); joined half-Gaussian and Edgeworth (Gibbons) | Moment round trips for every type; Gibbons Tables 4.2 and 4.3 |
| `range_tables.py` | Table 8.1; Gibbons moments for B, P, As, Sb, silicon and silicon dioxide; SRIM cross-check; Ashworth anchors; local TRIM runs from 0.5 to 100 keV | Transcription checks; cross-source straggle gap measured; eq 11 against two measured kurtoses; arsenic straggle anomaly settled by Monte Carlo |
| `diffusivity.py` | D(T) and D(C), eqs 7.43 to 7.46, from one named set (`icf` default, `fair1981`, `fahey1989_suprem`, `haddara2000` boron overlay; I3); ni(T); charge neutrality | Table 7.3 example: 1.43e-15 and 1.66e-14 cm2/s (book_examples); ni(1000 C) to 0.8% |
| `solver.py` | Explicit Fick solver, eqs 7.35 to 7.39 | Eq 8.9 spreading law; eq 7.38 stability limit |
| `ted.py` | TED closed forms, eqs 8.36 to 8.48 | Prefactors 1.22e-2 and 3.08e-15; the temperature anomaly |
| `ted_anneal.py` | Implant plus TED anneal, fig 8.47 box or the fig 8.39 depth profile; per-species enhancement from eq 7.52; accepts an externally supplied supersaturation | Both figure 8.35 claims, inversion included; boron unchanged by eq 7.52 |
| `extrinsic.py` | Field factor (eq 7.41); variable-D solver (eq 7.42) | Fig 7.18 doubling claim; eqs 7.26 and 7.27 |
| `predep.py` | Erfc predeposition; Gaussian drive-in | Every number of the well-design example |
| `damage.py` | Kinchin-Pease (eq 8.32); the +1 model; amorphization threshold (eq 8.34) | 1000 displacements for 30 keV arsenic; 4.2e13 cm-2 amorphization dose |
| `masking.py` | Mask thickness and transmitted dose, eqs 8.15 to 8.19; screen-oxide profiles from the silicon dioxide tables | 0.107 um and 2.1e13 cm-2; bare-implant limit as the screen vanishes |
| `electrical.py` | Sheet resistance and junction depth, eqs 7.1 to 7.4; mobility as a named model, Caughey and Thomas (default, clamped at 1e20) or Masetti (I8) | 867 ohm/sq against the printed 900; uniform limit collapses onto eq 7.3 |
| `segregation.py` | Dopant loss across a Si/SiO2 interface, eqs 7.47 to 7.50; static or advancing interface | Mirror limit at h = 0 exactly; eq 7.50 ratio reached; figure 7.21 pile-up and depletion |
| `lateral.py` | Two-dimensional masked implant, separable erfc edge and opening; Gibbons lateral straggle (default), Furukawa, Hobler, flagged placeholder (I5) | Mask edge at half peak to 1e-12; Furukawa P 50 keV 21.2 nm |
| `solvers/` | Graded finite-volume Crank-Nicolson solver with backward-Euler start-up; time-dependent D multiplier (I6, I7) | Dose conserved to 1e-12; observed order 2.00; agrees with the explicit solver to 1e-6 of peak |
| `export.py` | `structure.h5` + JSON sidecar for the device repo, and its reader (I9) | The six file invariants of the suite contract; round trip exact |

## Running

The modules live in the package `implant_diffusion` (`src/implant_diffusion/`). Install and run the
tests (each numbered self-test check is one pytest test):

```
pip install -e ".[dev]"
pytest -q
```

`pytest -q` runs every module's checks, so it replaces the old
thirteen-line shell loop. The HDF5 export tests need h5py, which the
`dev` extra installs; without it they are skipped with that reason.
Each module still prints and asserts its own checks when run as a
script, and thin wrappers of the same names live in `scripts/legacy/`:

```
python scripts/legacy/diffusivity.py   # or: python -m implant_diffusion.diffusivity
```

Constants have two modes (milestone I2, `constants.py`): `exact`, the
default (CODATA 2022 k_B, Celsius + 273.15), and `book_examples`
(8.617e-5 eV/K, Celsius + 273), which the checks that reproduce a
printed worked example use. Book-mode values land about one percent
under the printed numbers because the book writes kelvin as Celsius
plus 273; those checks allow 2.5 percent. Every run prints its mode.
Details in `PROVENANCE.md` and `DECISIONS.md` (D-4, D-12).

## Figures

```
pip install -e ".[plot]"
python scripts/make_figures.py --report /tmp/figures_report.txt
```

Fourteen figures into `docs/figures/` (or `--outdir`), drawn on the source's own axes so
each can sit beside its printed counterpart. Every curve is computed by
the modules. None is copied from a printed plot. Each caption carries
its conditions, their source, and the module that produced the curves.
The report is a text summary of what every figure plots; CI regenerates
the figures from a clean checkout and diffs that report against
`tests/data/figures_report_expected.txt` (gate V5). PNG pixels are not
compared, since they depend on the platform's font rasterizer.

**What the junction measures.** Caughey and Thomas mobility against
doping, the fit behind ICF figure 7.15, and the drive-in profile it
turns into a sheet resistance of 867 ohm/sq against the printed 900.

![Electrical readout](docs/figures/fig12_electrical_readout.png)

**Where the printed tables run out.** Below 10 keV every table here
stops, and extrapolating one misses the measured runs by up to 95
percent. On the right, the only estimated quantity in the project
against the two runs that measured it.

![Local TRIM runs](docs/figures/fig11_trim_measurements.png)

**Dopant crossing into a growing oxide.** Phosphorus piles up at the
advancing interface while boron is drawn in and depletes, from one
solver and the eq 7.50 coefficients alone.

![Interface segregation](docs/figures/fig13_segregation.png)

**Four species at one energy.** Heavier ions stop shallower, with every
moment from Table 8.1.

![Implant profiles](docs/figures/fig01_implant_profiles.png)

<details>
<summary>All fourteen figures</summary>

| File | Content |
|---|---|
| `fig01_implant_profiles.png` | B, P, As, Sb at 100 keV from Table 8.1 |
| `fig02_pearson_plane.png` | Ashworth classification plane with the four anchors |
| `fig03_pearson_anchors.png` | Each anchor built as its own Pearson type |
| `fig04_masking.png` | Gate masking, both transmitted doses |
| `fig05_predep_drivein.png` | Predeposition and drive-in |
| `fig06_diffusivities.png` | Arrhenius fan, six species |
| `fig07_extrinsic.png` | Field enhancement and concentration-dependent D |
| `fig08_ted_closed_forms.png` | Supersaturation and TED duration against temperature |
| `fig09_ted_inversion.png` | The TED temperature inversion |
| `fig10_three_moment_paths.png` | Joined half-Gaussian and Edgeworth, and where each stops |
| `fig11_trim_measurements.png` | Low-energy band and the measured kurtoses |
| `fig12_electrical_readout.png` | Mobility, sheet resistance and junction depth |
| `fig13_segregation.png` | Interface pile-up, depletion, and the h sweep |
| `fig14_damage.png` | Amorphization threshold and the stopping time |

</details>

Four figures have no printed counterpart: the Pearson classification
plane, showing where the four anchor implants fall and which type each
builds as; the comparison of the two three-moment constructions, which
shows where each one runs out; the local TRIM results, which show what
extrapolating the printed tables below 10 keV costs and how the
kurtosis estimate reads against measurement; and the damage figure,
which puts the amorphization threshold and the stopping time beside
the implant they bound.

Implant panels show no channeling tails. Gaussian and Pearson curves
cannot produce one, so their absence is honest rather than a modelling
choice.

## Requirements

Python 3.10 or later and numpy 2.x, needed for `np.trapezoid`; scipy, for
the banded solve of the finite-volume solver (`solvers/fvm.py`) and as the
reference erfc of the `extrinsic.py` self-test. Optional: h5py (`.[export]`),
imported only when a structure file is written or read; matplotlib
(`.[plot]`), imported only by `scripts/make_figures.py`; pytest, ruff, PyYAML,
h5py and matplotlib (`.[dev]`).

## Scope

This project models what happens to dopant put into silicon by an
implanter: where it lands, what damage it leaves, how it moves during an
anneal, and what the resulting junction measures electrically.

Dopant motion under a point-defect perturbation is in scope whatever drives
the perturbation. Implant damage drives it here, and that is transient
enhanced diffusion, computed from eq 8.43. A perturbation from elsewhere is
accepted as a number: `anneal_with_ted` takes a `supersaturation_override`,
and `segregation.py` takes an oxide growth rate. Nothing here models
oxidation, and no module computes an oxide thickness.

The companion Deal-Grove project owns oxide growth and supplies those
numbers through a file, never an import: its `thermal_history.json`
(arrays `t_min`, `T_C`, `x_oxide_um` and an optional
`oed_supersaturation` block, or null with a reason) is where a caller
takes the supersaturation and the growth rate from. In the other
direction, `export_structure` writes `structure.h5` with a JSON sidecar
for the device repo: the solver grid in um, each dopant's chemical
concentration and the net doping in cm^-3 (activation assumed full: no
solubility clip), with the constants mode, the diffusivity set, the
mobility model and every warning recorded. Those files are the whole
coupling; each project runs standalone.

## Known limits

Each limit follows from what the sources print, and `PROVENANCE.md`
says what would lift it.

**Range sources disagree.** Table 8.1 is primary and carries two
moments, so a Pearson profile on it needs shape moments from the
caller, in practice the four Ashworth anchors. Gibbons prints three
moments for boron, phosphorus, arsenic and antimony from 10 to 1000
keV, so `build_implant_profile_gibbons` builds a four-moment Pearson
at any tabulated energy, taking every moment off one page rather than
blending stopping models. Straggle (the standard deviation dRp itself,
not its square, the variance) differs between the two sources by +19 to
+46 percent for boron and +63 to +133 percent for antimony
(`range_tables.py` test 10, Table 8.1 against Gibbons). Local SRIM runs
narrow which to trust without settling it; test 12 asserts only the
part that holds across species. One piece is settled: a Monte Carlo
run at arsenic 100 keV puts Table 8.1 within 4.4 percent on straggle
while Gibbons falls 17 percent short, the same direction as boron, so
Lindhard-Scharff-Schiott underestimates straggling consistently and
the apparent arsenic exception belonged to the analytic SRIM number
used as arbiter.

**Kurtosis is inferred rather than tabulated.** No source here prints
kurtosis against energy. Gibbons' universal expression, beta = 2.8 +
2.4 gamma squared, is corroborated by the anchors only over about
0.26 <= |gamma| <= 0.85, and it reads high against both TRIM runs that
measured it, boron at 40 keV by 7.7 percent and arsenic at 2 keV by
5.7. The two differ in skew sign, in mass and by three decades of
energy, so the bias belongs to the fit. Counting statistics put about
0.05 on the arsenic kurtosis and 0.02 on the boron one, so eq 11 misses
by four and ten standard errors rather than by scatter. It is large
enough to select a different Pearson type near a classification
boundary, which is what happens to the arsenic run, and small enough
that the resulting profiles differ by under 6 percent in junction
depth. TRIM writes all
four range moments under the same definitions as eqs 8.10 to 8.13, so
further runs keep replacing estimate with measurement. Two
constructions avoid it entirely, building from three moments: the
joined half-Gaussian to a skewness of 1.0 and the Edgeworth from there
to 1.20. Between them they cover 117 of the 124 tabulated entries.

**Below 10 keV the tables run out and local runs take over.** Every
printed table here stops at 10 keV, above the whole modern low-energy
implant range. Thirteen TRIM runs carry range and straggle from 0.5 keV
up to that floor for all three species. They are not a convenience:
extrapolating Table 8.1 into the band misses them by up to 95 percent,
and not even with a consistent sign between species. Two moments only,
so profiles built there are Gaussian unless the caller supplies shape.

**Table 8.1 is weakest at its own bottom row.** Each species has a run
sitting on a tabulated energy, which allows a direct comparison with no
interpolation in between. Table 8.1 averages 19.5 percent range error
against measurement at 10 keV and 2.5 percent above it, with the sign
changing between species at the floor. So the 10 keV entries deserve
caution even where they are used directly, and the degradation explains
why extrapolating past them goes so badly.

**Dose is delivered rather than implanted.** Light ions reflect off the
surface at low energy, and the runs measure it: boron loses 8.3 percent
of incident dose at 500 eV, falling smoothly to 2.8 percent by 10 keV.
Phosphorus loses under a percent, arsenic none. Nothing here models
that, so an implanted dose is treated as fully delivered.

**Strongly skewed profiles have no construction here.** Seven deep
boron entries exceed a skewness of 1.20, where the Edgeworth series
grows a second maximum and stops describing a single implant. Both
three-moment builders refuse there rather than return a two-peaked
profile.

**ni(T) is extrapolated.** The chapters print ni at one temperature.
The Athena manual gives the functional form but keeps its constants in
unavailable files, so the constants come from Morin and Maita, whose
fit was measured below 700 K. It reproduces the one printed value to
0.9 percent, the only check available.

**No cross-species field.** The chapters print the internal field for
one species only, so the boron side of figure 7.18 is out of scope.

**Dose is conserved unless segregation is switched on.** Every solver
here uses a no-flux surface, so dopant cannot leave the wafer.
`segregation.py` opens that boundary through eqs 7.49 and 7.50, but
its mass transport velocity h appears in none of the sources here, so
it is a caller parameter. The self-tests bracket both limits: h = 0
returns the mirror boundary exactly, and a large h pins the interface
at the printed segregation ratio.

**Mobility is fitted rather than tabulated.** Eq 7.4 needs mobility against
local doping. Caughey and Thomas supply it as a four-parameter fit to
Irvin's resistivity curves, stated good to 10 percent up to 1e20
cm-3, and the model is clamped at that bound rather than extrapolated
into degenerate doping.

**Nothing is clipped at solid solubility.** Only one solubility value
is printed here, boron at 950 C, and Trumbore gives curves rather than
numbers for boron, phosphorus and arsenic, none of them reaching the
temperatures this project anneals at. No ceiling is applied without a
source for it. The limit is not currently binding: boron at 30 keV reaches solubility
near 3e15 cm-2, one to two decades above the doses modelled here, and
the mobility bound arrives at the same place. Together they mark the
project boundary at degenerate doping. `PROVENANCE.md` tabulates the
crossing.

## References

1. J. D. Plummer and P. B. Griffin, *Integrated Circuit Fabrication:
   Science and Technology*, chapters 7 and 8. Unqualified page,
   equation and table numbers refer to this.
2. D. G. Ashworth, R. Oven and B. Mundin, "Representation of ion
   implantation profiles by Pearson frequency distribution curves,"
   *Journal of Physics D: Applied Physics* **23** (1990) 870-876.
   ICF reference [8.7]. Source of the Pearson coefficients, the type
   classification criteria, the type I, IV and VI density functions,
   and the four anchor implants.
3. J. F. Gibbons, W. S. Johnson and S. W. Mylroie, *Projected Range
   Statistics*, 2nd edition. Range, straggle and third moment against
   energy for boron, phosphorus, arsenic and antimony in silicon; the
   joined half-Gaussian construction; the universal kurtosis
   expression.
4. H. Ryssel, in H. Ryssel and H. Glawischnig, eds., *Ion
   Implantation Techniques*, Springer Series in Electrophysics vol.
   10 (1982), section 3, "Pearson Distributions," eqs 5 to 12.
   Independent printing of the Pearson IV closed form, the type IV
   kurtosis floor, and the universal kurtosis expression.
5. J. F. Ziegler, J. P. Biersack and M. D. Ziegler, *SRIM: The
   Stopping and Range of Ions in Matter*, version 7 (2008).
   Range-moment definitions matching eqs 8.10 to 8.13, plus the local
   range-table and Monte Carlo runs used for cross-checks.
6. Silvaco Athena user manual. Third printing of the Pearson
   machinery; source of the ni(T) functional form (eq 3-7) and exact
   charge neutrality (eq 3-6).
7. S. M. Sze, Y. Li and K. K. Ng, *Physics of Semiconductor Devices*,
   4th edition. Section 1.4 for context on the ni form and the
   mass-action law; appendix H for the lightly doped silicon
   mobilities and atom density.
8. F. J. Morin and J. P. Maita, *Physical Review* **96** (1954) 28.
   Constants for the ni(T) expression.
9. D. M. Caughey and R. E. Thomas, "Carrier mobilities in silicon
   empirically related to doping and field," *Proceedings of the IEEE*
   **55** (1967) 2192-2193. Doping and field dependence of mobility,
   fitted to Irvin's resistivity curves, and so the model behind ICF
   figure 7.15. Its figure captions are swapped against their own
   axes; see `PROVENANCE.md`.
10. J. C. Irvin, "Resistivity of bulk silicon and of diffused layers
    in silicon," *Bell System Technical Journal* **41** (1962)
    387-410. Not consulted here. Named because it is the data Caughey
    and Thomas fitted and the source of ICF figure 7.15.
