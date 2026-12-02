# Ion implantation, diffusion and TED in silicon (`implant-diffusion-sim`)

A Python package that computes where implanted dopant lands in silicon, what damage it leaves, how it moves during an
anneal, including transient enhanced diffusion (TED), and what the resulting junction measures electrically. It is
built from Plummer and Griffin, *Integrated Circuit Fabrication* (ICF), chapters 7 and 8, with cited sources where
those chapters stop. It is meant for students and engineers who want to see where each number comes from: every
constant is traced to a table, equation or page in `PROVENANCE.md`, models with more than one source take a named
parameter set, and the code refuses inputs outside the range its sources cover instead of extrapolating. It is the
implant part of a three-repository process and device simulation suite.

![TED inversion: the colder anneal moves boron further](docs/figures/demo_ted_inversion.gif)

*Boron, 10 keV, 5e13 cm⁻², annealed at 1000 °C and at 800 °C for times that give both the same ordinary Dt. The
implant damage drives a supersaturation of interstitials that is larger at the lower temperature, so the colder anneal
moves the boron further (ICF figure 8.35). Sets: diffusivity `icf`, TED `icf`.*

## Install

```bash
pip install "git+https://github.com/brahmashirastra/Ion-Implantation-TED-Simulator.git"
```

That is the whole install: numpy and scipy come with it. For figures add the `plot` extra, for the slider notebooks
`interactive`, for writing `structure.h5` `export`
(`pip install "implant-diffusion-sim[plot,interactive] @ git+https://github.com/brahmashirastra/Ion-Implantation-TED-Simulator.git"`).
From a checkout: `pip install -e .`, or `pip install -e ".[dev]"` for everything plus pytest and ruff.
Python 3.10 to 3.13 (numpy 2.x).

## Try it without installing

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/brahmashirastra/Ion-Implantation-TED-Simulator/blob/main/examples/notebooks/explore_implant.ipynb)
[![Launch Binder](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/brahmashirastra/Ion-Implantation-TED-Simulator/main?labpath=examples%2Fnotebooks%2Fexplore_implant.ipynb)
`explore_implant.ipynb`: as-implanted profiles, Pearson shapes, the implant at a mask edge.

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/brahmashirastra/Ion-Implantation-TED-Simulator/blob/main/examples/notebooks/explore_anneal.ipynb)
[![Launch Binder](https://mybinder.org/badge_logo.svg)](https://mybinder.org/v2/gh/brahmashirastra/Ion-Implantation-TED-Simulator/main?labpath=examples%2Fnotebooks%2Fexplore_anneal.ipynb)
`explore_anneal.ipynb`: diffusivity sets, TED anneals, the solver start-up, sheet resistance.

The sliders call plain functions in `implant_diffusion.interactive`, which also work without a notebook. The links
work once this branch is merged to `main`.

## Quick start

```bash
pip install "git+https://github.com/brahmashirastra/Ion-Implantation-TED-Simulator.git"
```

Add `[plot]` for figures (`pip install "implant-diffusion-sim[plot] @ git+https://github.com/brahmashirastra/Ion-Implantation-TED-Simulator.git"`),
or `[interactive]` for the notebooks. Implant boron and anneal it hot and short, then cold and long:

```python
import numpy as np
from implant_diffusion.range_tables import build_implant_profile
from implant_diffusion.ted_anneal import anneal_with_ted

x = np.linspace(0.0, 0.4, 801)                       # depth, um
c0, info = build_implant_profile(x, "boron", 10.0, 5e13)
for temp_c, time_s in ((1000.0, 10.0), (800.0, 120.0)):
    c, ted = anneal_with_ted(x, c0, "boron", temp_c, time_s, info["Rp_um"] * 1e-4, 5e13)
    deepest = x[np.nonzero(c >= 1e17)[0][-1]] * 1e3
    print(f"{temp_c:.0f} C, {time_s:.0f} s: S = {ted['S']:.0f}, C > 1e17 down to {deepest:.0f} nm")
```

```text
1000 C, 10 s: S = 629, C > 1e17 down to 135 nm
800 C, 120 s: S = 4750, C > 1e17 down to 192 nm
```

Pick a named parameter set; a set used outside its range is refused, not extrapolated:

```python
from implant_diffusion.diffusivity import intrinsic_diffusivity
from implant_diffusion.range_tables import range_statistics

for s in ("icf", "fair1981", "fahey1989_suprem", "haddara2000"):
    print(f"{s:<17} {intrinsic_diffusivity('boron', 1000.0, set=s):.3g} cm^2/s")

for call in (lambda: intrinsic_diffusivity("boron", 1100.0, set="haddara2000"),
             lambda: range_statistics("boron", 5.0)):
    try:
        call()
    except ValueError as e:
        print("refused:", e)
```

```text
icf               1.4e-14 cm^2/s
fair1981          1.6e-14 cm^2/s
fahey1989_suprem  1.77e-14 cm^2/s
haddara2000       1.13e-14 cm^2/s
refused: set 'haddara2000' covers boron from 850 to 1000 C only; 1100 C is refused (no extrapolation)
refused: boron: 5.0 keV is outside the valid range table span.
```

Check the hand-off file for the device repository, write it, and draw a figure:

```python
import numpy as np
from implant_diffusion import interactive
from implant_diffusion.export import export_structure, structure_payload
from implant_diffusion.range_tables import build_implant_profile
from implant_diffusion.ted_anneal import anneal_with_ted

x = np.linspace(0.0, 0.4, 801)
c0, info = build_implant_profile(x, "boron", 10.0, 5e13)
c, ted = anneal_with_ted(x, c0, "boron", 1000.0, 10.0, info["Rp_um"] * 1e-4, 5e13)
res = {"x_um": x, "species": {"boron": c}, "ted": ted,
       "background": {"type": "n", "concentration_cm3": 1e15},
       "implants": {"boron": dict(info, dose_cm2=5e13)},
       "parameter_sets": {"diffusivity": "icf", "mobility": "caughey_thomas1967"}}
arrays, sidecar = structure_payload(res)        # every check of the file contract; no h5py needed
print(sidecar["schema_version"], sorted(arrays))
export_structure(res, "structure")              # structure.h5 + structure.json; needs the [export] extra
interactive.ted_anneal().savefig("ted.png")     # needs the [plot] extra
```

```text
1.0 ['/fields/boron', '/fields/net_doping', '/layers/oxide_thickness', '/layers/x_original_surface', '/mesh/x']
```

## Models

Longer notes, every module with the printed numbers it reproduces, scope and known limits:
[`docs/models.md`](docs/models.md). Every named set with its source and range:
[`docs/parameter_sets.md`](docs/parameter_sets.md). All figures are made by `scripts/make_figures.py` and the GIFs by
`scripts/make_demos.py`; the footnote under each figure names the source, the sets plotted and the module that
computed them. Units: um and s in the public API, concentrations in cm⁻³, doses in cm⁻².

### Implant profiles

Gaussian profiles from ICF Table 8.1 range and straggle (eq 8.9); Pearson types I to VII by the Ashworth criteria;
skewed profiles from the three Gibbons moments (joined half-Gaussian and Edgeworth); local TRIM runs below 10 keV.

| set or builder | source | range | default? |
|---|---|---|---|
| Table 8.1 (`build_implant_profile`) | ICF Table 8.1 | B, P, As, Sb, 10-200 keV | yes |
| Gibbons moments (`build_implant_profile_gibbons`, `_joined`, `_edgeworth`) | Gibbons, Johnson and Mylroie | 10-1000 keV; skewness to 1.20 | |
| Pearson by type (`build_profile`) | Ashworth, Oven and Mundin 1990 | bell-shaped region only | |
| local TRIM runs (`trim_range_statistics`) | local SRIM-2008 runs | 0.5-100 keV, B, P, As | |

![Four species at 100 keV](docs/figures/fig01_implant_profiles.png)
*B, P, As and Sb at 100 keV, 1e15 cm⁻², from Table 8.1. Boron goes deepest and phosphorus next. Table 8.1 puts antimony slightly deeper than arsenic, the species where it disagrees most with other tables (see PROVENANCE).*

![Pearson classification plane](docs/figures/fig02_pearson_plane.png)
*Left: the skewness-kurtosis plane as `classify_pearson_type` divides it, with the Type II and Type V regions, the
bell-shape floor and the four Ashworth anchors. Right: a Type II and a Type V profile built against their Gaussian.*

![Ashworth anchors](docs/figures/fig03_pearson_anchors.png)
*Each of the four Ashworth anchor implants built through the Pearson type its moments select, against the Gaussian
of the same range and straggle.*

![Three-moment constructions](docs/figures/fig04_three_moment_paths.png)
*Boron from three Gibbons moments: both the joined half-Gaussian and the Edgeworth series apply at 40 keV; at higher
energy the Edgeworth series is refused once the skewness passes 1.20 (200 keV is not drawn).*

![Local TRIM runs](docs/figures/fig05_trim_measurements.png)
*Left: Table 8.1 extrapolated below its 10 keV floor misses the local TRIM runs. Right: the Gibbons kurtosis
expression (via Ryssel eq 11) reads 5.7 % and 7.7 % high against the two runs that measured it.*

### Masking and lateral straggle

Mask thickness and transmitted dose (ICF eqs 8.15-8.21); two-dimensional implants at a mask edge or opening as the
depth profile times an erfc lateral factor, with the lateral straggle from a named source.

| set | source | range | default? |
|---|---|---|---|
| `gibbons1975` | Gibbons sheets, lateral standard deviation (dR_perp) | 20-150 keV | yes |
| `furukawa1972` | Furukawa 1972 Table I(a) (sigma_x) | P 40-100 keV, As and B 100 keV | |
| `hobler1987` | Hobler 1987 eq 10, sigma_x(z) | 10-300 keV, coefficients second-hand (C-41) | |
| `placeholder` | none: a caller value, flagged in every output | | |

![Masking](docs/figures/fig06_masking.png)
*Left: arsenic through a gate mask sized by eq 8.16; at 80 keV 2.1e13 cm⁻² passes the mask, at 50 keV 3.1e9 cm⁻².
Right: phosphorus at 50 keV around an opaque edge, contours of C/C_peak, lateral set `gibbons1975`.*

![Lateral sources](docs/figures/fig07_lateral_sources.png)
*Phosphorus at 50 keV: the lateral cut from each source (`gibbons1975` 21.5 nm, `furukawa1972` 21.2 nm, `hobler1987`
23.5 nm at z = Rp) and the depth dependence only Hobler's fit has.*

![Masked implant under anneal](docs/figures/demo_masked_anneal_2d.gif)
*The masked phosphorus implant spreading under an inert anneal at 1000 °C (diffusivity set `icf`), computed as the
exact product of two one-dimensional finite-volume solutions.*

### Damage

Kinchin-Pease displacements (eq 8.32), the amorphization threshold (eq 8.34) and the stopping time (eq 8.33).

![Damage](docs/figures/fig08_damage.png)
*Left: the dose that amorphizes silicon at 100 keV, 3.4e15 cm⁻² for boron, 1.3e14 for phosphorus, 3.5e13 for
arsenic, against the 5e13 cm⁻² of the section 8.9 example. Right: the stopping time against the later timescales.*

### Diffusion

Intrinsic and concentration-dependent diffusivity (ICF eqs 7.43-7.46) from one named set; predeposition and drive-in;
field-enhanced diffusion; explicit and finite-volume solvers.

| set | source | range | default? |
|---|---|---|---|
| `icf` | ICF Table 7.3 | Si, B, In, As, Sb, P | yes |
| `fair1981` | Fair 1981, Tables 7.2-7.3 | B, As, Sb, P | |
| `fahey1989_suprem` | Fahey 1989, Table IV | B, As, Sb, P | |
| `haddara2000` | Haddara 2000, eq 4 | boron, 850-1000 °C | |

![Diffusivity sets](docs/figures/fig09_diffusivity_sets.png)
*Intrinsic D of boron, phosphorus, arsenic and antimony from each named set, never mixed; `haddara2000` is drawn
only over its 850-1000 °C range.*

![Predeposition and drive-in](docs/figures/fig10_predep_drivein.png)
*The ICF well-design example: an erfc predeposition, then a Gaussian drive-in to the junction.*

![Extrinsic diffusion](docs/figures/fig11_extrinsic.png)
*At 1000 °C, set `icf`: the built-in field enhancement (eq 7.41) and concentration-dependent D (eqs 7.43-7.44)
reshaping a profile.*

### Finite-volume solver

Graded-grid Crank-Nicolson with a backward-Euler start-up, conserving dose to 1e-12.

| start-up | source | default? |
|---|---|---|
| `giles4` | four backward-Euler half-steps, giles2006 (second-hand) | yes (C-32) |
| `rannacher2` | two backward-Euler half-steps, rannacher1984 (second-hand) | |
| `none` | plain Crank-Nicolson | |

![Solver start-up](docs/figures/fig12_solver_startup.png)
*A sharp box on the graded Vol I test grid: plain Crank-Nicolson rings and goes negative after a few large steps;
the backward-Euler start-ups damp it and keep second-order convergence.*

![Solver start-up demo](docs/figures/demo_solver_startup.gif)
*The same box stepped with and without the start-up, against the exact semi-discrete solution.*

### Transient enhanced diffusion

The closed forms of ICF section 8.9: steady supersaturation (eq 8.43) and transient duration (eq 8.47), and an
anneal that applies them to an implant (box model of figure 8.47, or the depth profile of figure 8.39). An externally
supplied supersaturation, for example from oxidation, is accepted as a number.

| set | source | range | default? |
|---|---|---|---|
| `icf` | ICF eqs 8.43, 8.47 | | yes (C-29) |
| `stolk1997_E311` | Stolk 1997 eq 16 | refused on evaluation: the prefactor needs Gamma = exp(S_f/k), not held | |

![TED closed forms](docs/figures/fig13_ted_closed_forms.png)
*Left: supersaturation from set `icf` with Stolk's printed model values (about 4000 at 800 °C, 400 at 1000 °C) and
his experimental range at 1000 °C as marked points, not a curve. Right: the transient lasts 180 s at 800 °C and
0.417 s at 1000 °C for phosphorus at 100 keV, 5e13 cm⁻².*

![TED inversion](docs/figures/fig14_ted_inversion.png)
*Boron 10 keV, 5e13 cm⁻²: 800 °C for 120 s carries the 1e17 cm⁻³ level deeper than 1000 °C for 10 s.*

### Segregation

Dopant exchange across a Si/SiO2 interface (ICF eqs 7.47-7.50), static or advancing; the transport velocity h is a
caller parameter, since no source here prints it.

![Segregation](docs/figures/fig15_segregation.png)
*Phosphorus piles up at an advancing interface while boron is drawn into the oxide; right, the boron lost against h.*

### Electrical readout

Junction depth and sheet resistance (ICF eqs 7.1-7.4) with mobility from a named model.

| model | source | range | default? |
|---|---|---|---|
| `caughey_thomas1967` | Caughey and Thomas 1967 eq 1, Table I | clamped at 1e20 cm⁻³ | yes |
| `masetti1983` | Masetti 1983 eqs 1, 4, Table I | warns above 1e20 cm⁻³ | |

![Electrical readout](docs/figures/fig16_electrical_readout.png)
*Left: low-field mobility from both models. Right: the well-design boron well, 867 ohm/sq with `caughey_thomas1967`
and 571 ohm/sq with `masetti1983`, against the 900 ohm/sq ICF prints.*

## Refusals and limits

- Energies outside a table: Table 8.1 below 10 or above 200 keV, a lateral source outside its energies.
- A Pearson point outside every type region or below the bell-shape floor; Edgeworth past a skewness of 1.20.
- A diffusivity set outside its stated range (`haddara2000` outside 850-1000 °C), a species a set does not have, or
  anything other than one set name (sets are never combined).
- The TED set `stolk1997_E311` on evaluation (its prefactor has no source, C-29); a supersaturation hook given
  together with an override.
- A lateral `placeholder` is run but flagged as `status: placeholder` in every output; `hobler1987` is flagged
  second-hand. Tilted implants are refused.
- Unknown mobility models, start-ups or boundary kinds; a structure file whose version, units or hash do not match.
- Not modelled: channeling tails, dose reflection at low energy, solid-solubility clipping, the boron side of the
  field effect, oxidation itself (only its supersaturation and growth rate are accepted). Each limit and the reason
  for it: [`docs/models.md`](docs/models.md#known-limits).

## Repository layout

```text
src/implant_diffusion/       the library (no printing, no plotting at import); data/examples/ holds the example recipes
src/implant_diffusion/interactive.py   plot functions for the notebooks (matplotlib imported inside them)
src/implant_diffusion/solvers/         the finite-volume solver
examples/                    YAML recipes (Fig. 8.35 pair); notebooks/explore_implant.ipynb, explore_anneal.ipynb
scripts/make_figures.py      every figure in docs/figures/ and the V5 text report
scripts/make_demos.py        the three GIFs in docs/figures/
scripts/data/                sourced numbers plotted but not computed (Stolk's printed supersaturations)
scripts/legacy/              the 13 v1 module scripts, same output as before
docs/                        models.md, parameter_sets.md, figures/
tests/                       pytest suite; tests/data/ holds the expected figure report
specs/                       one spec per milestone (I1-I9)
.binder/                     Binder setup (installs the interactive extra)
.agent/                      notes and tools for coding agents
PROVENANCE.md, DECISIONS.md, CHANGELOG.md, CITATION.cff, LICENSE
```

## Testing

```bash
pip install -e ".[dev]"
ruff check .
pytest -q
```

`pytest -q` runs every module's numbered self-test checks (one test per check), the benchmarks of each milestone
spec, the notebook and plot-function tests, and regenerates every figure. CI runs ruff and pytest on Python 3.10 to
3.13, runs the legacy scripts, regenerates every figure and diffs the figure report against
`tests/data/figures_report_expected.txt` (gate V5; pixels are not compared):

```bash
python scripts/make_figures.py --outdir /tmp/figs > /tmp/figures_report.txt
diff tests/data/figures_report_expected.txt /tmp/figures_report.txt
```

The HDF5 tests skip when h5py is missing. Each module still prints and asserts its own checks when run as a script:
`python scripts/legacy/<name>.py` (or `python -m implant_diffusion.<name>`), for example
`python scripts/legacy/diffusivity.py`. Constants have two modes: `exact` (default, CODATA 2022) and `book_examples`
(the ICF worked-example arithmetic); every run prints its mode (D-4, D-12).

## Provenance, decisions and the suite

- [`PROVENANCE.md`](PROVENANCE.md): the source of every constant, with status words; [`DECISIONS.md`](DECISIONS.md):
  every choice a source left open (append-only); [`specs/`](specs/): the milestone specs the code implements.
- The suite: an oxidation repository, this one and a device repository, planned in the suite's plan (Vol I). The
  repositories never import each other. The oxidation repository's `thermal_history.json` supplies the growth rate
  and OED supersaturation this one accepts as numbers; this one writes `structure.h5` with its JSON sidecar (grid,
  each dopant, net doping, the sets used and every warning), which the device repository reads.
- Cite with [`CITATION.cff`](CITATION.cff), and cite the physics sources below and in `PROVENANCE.md`. Licence: MIT
  ([`LICENSE`](LICENSE)).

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
