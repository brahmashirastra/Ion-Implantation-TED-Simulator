"""Uncertainty from the sources (rigor layer R1, item 5).

Each sourced number's record in data/provenance.yaml says what its source states about its uncertainty: `stated`
(with the printed value), `not_stated` (the page image was checked and prints none) or `not_read`. Results here
carry first-order (linear) propagation of the stated ones plus any process-input sigmas the caller gives, and list
every input whose uncertainty is not stated or not read, so a result says how sure it is and what it leaves out.
A sigma of zero with a long `unknown` list is not a claim of precision.
`Uncertain` and `propagate` are the same as in the oxidation repo (no imports between suite repos).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import diffusivity, provenance
from .adapters import kt_ev

# set name -> the module-level table that holds its terms (the provenance sites)
_SET_TABLE = {"icf": "ICF_TABLE_7_3", "fair1981": "FAIR1981_TERMS", "fahey1989_suprem": "FAHEY1989_SUPREM_TERMS",
              "haddara2000": "HADDARA2000_TERMS"}


@dataclass
class Uncertain:
    value: float
    sigma: float
    units: str
    contributions: dict = field(default_factory=dict)   # input -> 1-sigma contribution to the result
    unknown: dict = field(default_factory=dict)         # input -> not_stated | not_read | untraced

    @property
    def relative(self) -> float:
        return self.sigma / abs(self.value) if self.value else float("inf")

    def summary(self) -> str:
        s = f"{self.value:.6g} +/- {self.sigma:.3g} {self.units} (1 sigma, first order)"
        if self.unknown:
            n = len(self.unknown) + len(self.contributions)
            s += f"; no published uncertainty for {len(self.unknown)} of {n} inputs ({', '.join(sorted(self.unknown))})"
        return s


def propagate(f, inputs: dict, units: str = "") -> Uncertain:
    """First-order propagation. inputs: {name: (value, sigma_absolute or None, status)}; f takes the same names."""
    nominal = {k: v[0] for k, v in inputs.items()}
    y0 = float(f(**nominal))
    var, contrib, unknown = 0.0, {}, {}
    for name, (v, sig, status) in inputs.items():
        if not sig:
            unknown[name] = status
            continue
        h = sig * 1e-3
        up, dn = dict(nominal, **{name: v + h}), dict(nominal, **{name: v - h})
        d = (float(f(**up)) - float(f(**dn))) / (2 * h)
        contrib[name] = abs(d * sig)
        var += (d * sig) ** 2
    return Uncertain(y0, var ** 0.5, units, contrib, unknown)


def intrinsic_diffusivity(species, temp_c, set=diffusivity.DEFAULT_DIFFUSIVITY_SET, sigma_temp_c=None) -> Uncertain:
    """Eq 7.45 intrinsic diffusivity (cm^2/s) with the named set's published term uncertainties and an optional
    temperature sigma (C). Each term's prefactor and activation energy is one input."""
    sp = species.lower()
    terms = diffusivity.get_set(set).components[sp]
    table = _SET_TABLE[set]
    inputs, names = {}, []
    for key, (pre, ea) in terms.items():
        for i, (suffix, v) in enumerate((("pre", pre), ("Ea", ea))):
            name = f"{key}_{suffix}"
            rel, status = provenance.relative_sigma(f"diffusivity.py#{table}/{sp}/{key}/{i}", v)
            inputs[name] = (float(v), rel * abs(v) or None, status)
        names.append(key)
    inputs["temp_c"] = (float(temp_c), sigma_temp_c, "not given")

    def f(temp_c, **p):
        kt = kt_ev(temp_c)
        return sum(p[f"{k}_pre"] * math.exp(-p[f"{k}_Ea"] / kt) for k in names)

    out = propagate(f, inputs, "cm**2/s")
    out.unknown.pop("temp_c", None)      # a process input the caller did not give is not a source gap
    return out
