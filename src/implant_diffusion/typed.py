"""Unit-typed entry points (rigor layer R1, item 2). Same physics as the float core (profiles.py, diffusivity.py,
predep.py, range_tables.py), but every argument and result is a pint Quantity: Q_(1000, "degC") and
Q_(1273.15, "K") give the same answer, a dose in m^-2 equals the same dose in cm^-2, a bare float raises TypeError
and a length where a time belongs raises DimensionalityError instead of running.

    >>> from implant_diffusion.typed import intrinsic_diffusivity
    >>> from implant_diffusion.units import Q_
    >>> intrinsic_diffusivity("boron", Q_(1000, "degC")).to("um**2/h")
"""
from __future__ import annotations

import numpy as np

from . import diffusivity, predep, profiles, range_tables
from .units import Q_, require


def intrinsic_diffusivity(species: str, temperature, set: str = diffusivity.DEFAULT_DIFFUSIVITY_SET):
    """Eq 7.45 intrinsic diffusivity of one named set, in cm^2/s."""
    return Q_(diffusivity.intrinsic_diffusivity(species, require(temperature, "degC", "temperature"), set), "cm**2/s")


def thermal_budget(species: str, temperature, time, set: str = diffusivity.DEFAULT_DIFFUSIVITY_SET):
    """Dt of an anneal at constant temperature with the intrinsic diffusivity, in cm^2."""
    d = intrinsic_diffusivity(species, temperature, set)
    return (d * Q_(require(time, "s", "time"), "s")).to("cm**2")


def diffusion_length(dt):
    """2 sqrt(Dt), the eq 7.15 / 7.26 length scale, in um."""
    return Q_(2.0 * np.sqrt(require(dt, "cm**2", "dt")), "cm").to("um")


def range_statistics(species: str, energy):
    """(Rp, dRp) from ICF Table 8.1, interpolated log-log in energy."""
    rp, drp = range_tables.range_statistics(species, require(energy, "keV", "energy"))
    return Q_(rp, "um"), Q_(drp, "um")


def gaussian_profile(x, dose, rp, drp):
    """Two-moment Gaussian implant profile (eq 8.9 with Dt = 0), in cm^-3."""
    c = profiles.gaussian_profile(require(x, "um", "x"), require(dose, "cm**-2", "dose"), require(rp, "um", "rp"),
                                  require(drp, "um", "drp"))
    return Q_(c, "cm**-3")


def drivein_profile(x, dose, dt):
    """Eq 7.15 limited-source Gaussian after a drive-in of thermal budget dt, in cm^-3."""
    c = predep.gaussian_drivein_profile(require(x, "um", "x"), require(dose, "cm**-2", "dose"),
                                        require(dt, "cm**2", "dt"))
    return Q_(c, "cm**-3")
