"""Rigor layer R1, item 2: units as types. Mixed or missing units fail; equivalent units agree."""
import numpy as np
import pytest

from implant_diffusion import diffusivity, predep, profiles, range_tables
from implant_diffusion.typed import (
    diffusion_length,
    drivein_profile,
    gaussian_profile,
    intrinsic_diffusivity,
    range_statistics,
    thermal_budget,
)
from implant_diffusion.units import Q_, DimensionalityError


def test_kelvin_and_celsius_agree():
    a = intrinsic_diffusivity("boron", Q_(1000, "degC"))
    b = intrinsic_diffusivity("boron", Q_(1273.15, "K"))
    assert a.m_as("cm**2/s") == pytest.approx(b.m_as("cm**2/s"), rel=1e-12)


def test_dose_per_cm2_and_per_m2_agree():
    x = Q_(np.linspace(0, 0.4, 41), "um")
    a = gaussian_profile(x, Q_(1e15, "cm**-2"), Q_(0.1, "um"), Q_(30, "nm"))
    b = gaussian_profile(x.to("nm"), Q_(1e19, "m**-2"), Q_(100, "nm"), Q_(0.03, "um"))
    assert np.allclose(a.m_as("cm**-3"), b.m_as("cm**-3"), rtol=1e-12)


def test_typed_matches_float_core():
    x = np.linspace(0, 0.5, 51)
    assert intrinsic_diffusivity("arsenic", Q_(1000, "degC")).m_as("cm**2/s") == pytest.approx(
        diffusivity.intrinsic_diffusivity("arsenic", 1000.0), rel=1e-14)
    c = gaussian_profile(Q_(x, "um"), Q_(5e13, "cm**-2"), Q_(0.12, "um"), Q_(0.045, "um"))
    assert np.allclose(c.m_as("cm**-3"), profiles.gaussian_profile(x, 5e13, 0.12, 0.045), rtol=1e-14)
    rp, drp = range_statistics("boron", Q_(50, "keV"))
    assert (rp.m_as("um"), drp.m_as("um")) == pytest.approx(range_tables.range_statistics("boron", 50.0), rel=1e-14)
    dt = thermal_budget("boron", Q_(1000, "degC"), Q_(30, "min"))
    assert dt.m_as("cm**2") == pytest.approx(diffusivity.intrinsic_diffusivity("boron", 1000.0) * 1800.0, rel=1e-14)
    c2 = drivein_profile(Q_(x, "um"), Q_(1e14, "cm**-2"), dt)
    assert np.allclose(c2.m_as("cm**-3"), predep.gaussian_drivein_profile(x, 1e14, dt.m_as("cm**2")), rtol=1e-14)


def test_time_units_convert():
    a = thermal_budget("phosphorus", Q_(950, "degC"), Q_(1, "h"))
    b = thermal_budget("phosphorus", Q_(950, "degC"), Q_(3600, "s"))
    assert a.m_as("um**2") == pytest.approx(b.m_as("um**2"), rel=1e-14)
    assert diffusion_length(a).m_as("um") == pytest.approx(2 * np.sqrt(a.m_as("um**2")), rel=1e-12)


def test_bare_float_is_refused():
    with pytest.raises(TypeError):
        intrinsic_diffusivity("boron", 1000.0)
    with pytest.raises(TypeError):
        gaussian_profile(Q_([0.1], "um"), 1e15, Q_(0.1, "um"), Q_(0.03, "um"))


@pytest.mark.parametrize("bad", [Q_(60, "um"), Q_(1, "eV"), Q_(3, "cm**-2")])
def test_wrong_dimension_is_refused(bad):
    with pytest.raises(DimensionalityError):
        thermal_budget("boron", Q_(1000, "degC"), bad)


def test_dose_given_as_a_concentration_is_refused():
    with pytest.raises(DimensionalityError):
        gaussian_profile(Q_([0.1], "um"), Q_(1e15, "cm**-3"), Q_(0.1, "um"), Q_(0.03, "um"))
