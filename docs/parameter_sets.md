# Named parameter sets

Every model that has more than one source takes a named set, selected by one string. Terms from two sets are never
combined in one run, and a set used outside the range its source covers is refused, not extrapolated. The name of the
set is printed with every self-test and recorded in the `structure.h5` sidecar. Sources are given by bibliography key; page numbers for every
value are in [`PROVENANCE.md`](../PROVENANCE.md); the choices between sets are in [`DECISIONS.md`](../DECISIONS.md).

## Range and straggle (`range_tables.py`)

| Name or builder | Source | Range | Default? |
|---|---|---|---|
| Table 8.1 (`range_statistics`, `build_implant_profile`; `icf_table_8_1` in the example recipes) | ICF Table 8.1 | B, P, As, Sb, 10-200 keV, log-log interpolation | yes |
| Gibbons moments (`build_implant_profile_gibbons`, `_joined`, `_edgeworth`) | Gibbons, Johnson and Mylroie, *Projected Range Statistics* | 10-1000 keV; joined to skewness 1.0, Edgeworth to 1.20 | |
| Ashworth anchors (`ASHWORTH_ANCHORS`) | Ashworth, Oven and Mundin 1990 (figure captions) | four implants | |
| Local TRIM runs (`trim_range_statistics`) | local SRIM-2008 runs, conditions per entry | 0.5-100 keV, B, P, As | |

## Lateral straggle (`lateral.py`, I5)

| Name | Source | Range | Default? |
|---|---|---|---|
| `gibbons1975` | Gibbons sheets, lateral standard deviation (dR_perp, D-5) | 20-150 keV | yes |
| `furukawa1972` | furukawa1972 Table I(a) (sigma_x) | P 40-100 keV, As and B 100 keV | |
| `hobler1987` | hobler1987 eq 10, sigma_x(z) | 10-300 keV; coefficients second-hand, flagged (C-41) | |
| `placeholder` | none: a caller value, carried as `status: placeholder` | | |

## Intrinsic diffusivity (`diffusivity.py`, I3)

| Name | Source | Range | Default? |
|---|---|---|---|
| `icf` | ICF Table 7.3 | Si, B, In, As, Sb, P | yes |
| `fair1981` | fair1981, Tables 7.2 and 7.3 | B, As, Sb, P | |
| `fahey1989_suprem` | fahey1989, Table IV | B, As, Sb, P | |
| `haddara2000` | haddara2000, eq 4 | boron only, 850-1000 °C | |

## Transient enhanced diffusion (`ted.py`, I7)

| Name | Source | Range | Default? |
|---|---|---|---|
| `icf` | ICF eqs 8.43 and 8.47, section 8.9 example | | yes (C-29) |
| `stolk1997_E311` | stolk1997 eq 16, p.6047 | refused on evaluation: its prefactor needs Gamma = exp(S_f/k), not held (C-29, D-21) | |

An optional caller-supplied S(t, x) hook replaces the closed form; it has no default numbers.

## Mobility (`electrical.py`, I8)

| Name | Source | Range | Default? |
|---|---|---|---|
| `caughey_thomas1967` | caughey1967 eq 1, Table I | clamped at 1e20 cm^-3 | yes |
| `masetti1983` | masetti1983 eqs 1, 4, Table I (arsenic, phosphorus, boron rows) | warns above 1e20 cm^-3 | |

## Solver start-up (`solvers/fvm.py`, I6)

| Name | Source | Default? |
|---|---|---|
| `giles4` | giles2006: four backward-Euler half-steps (second-hand) | yes (C-32) |
| `rannacher2` | rannacher1984: two backward-Euler half-steps (second-hand) | |
| `none` | plain Crank-Nicolson | |

## Constants (`constants.py`, I2)

| Name | Values | Default? |
|---|---|---|
| `exact` | CODATA 2022 k_B, Celsius + 273.15 | yes |
| `book_examples` | 8.617e-5 eV/K, Celsius + 273 (the ICF worked-example arithmetic) | |
