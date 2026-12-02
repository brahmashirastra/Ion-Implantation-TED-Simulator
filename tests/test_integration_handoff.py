"""Milestone I9, cross-repository check, implant side (specs/I9_export.md Acceptance, T-I9-1; Vol I ch05
"Cross-repository check").

The implant repo writes the abrupt-junction structure file (N_A 1e16, N_D 1e17 cm^-3, spec Parameters) and asserts
only what the writer owns: the doping values in the file exactly, and the dose at tolerance class T6 (relative
1e-10), against the integral recomputed from the arrays and against the closed form for a step on this grid. The
built-in potential (0.77384 V, own calculation `figures/src/F11_pn_equilibrium.py`, tcad-plan registry
`bench.pn.Vbi`) and the dose through the remap are the device repo's assertions; here that test is a skip naming
T-I9-1. No repo is imported: the device side reads the file.

Grid (design choice, D-25): 0-2 um, 201 nodes (h = 0.01 um); phosphorus on the nodes x <= 0.99 um, boron on
x >= 1.00 um, so the junction sits midway, at 0.995 um, and the trapezoid dose of each side is N times its length.
"""
import numpy as np
import pytest

from implant_diffusion.export import structure_payload

N_A, N_D = 1e16, 1e17                      # spec Parameters (Vol I ch05 "Cross-repository check")
T6 = 1e-10                                 # tolerance class T6 (specs/README.md)
H5_REASON = "HDF5 file tests run in CI (h5py comes with the dev extra); h5py is not installed here"


def _junction():
    x = np.linspace(0.0, 2.0, 201)
    n_side = np.arange(x.size) < 100
    xj = 0.5 * (x[99] + x[100])
    res = {"x_um": x,
           "species": {"phosphorus": np.where(n_side, N_D, 0.0), "boron": np.where(n_side, 0.0, N_A)},
           "recipe": {"name": "abrupt_junction_1e16_1e17"}, "git_commit": "test"}
    return res, x, n_side, xj


def _assert_writer_side(arrays, side, x, n_side, xj):
    p, b = arrays["/fields/phosphorus"][0], arrays["/fields/boron"][0]
    net = arrays["/fields/net_doping"][0]
    assert np.array_equal(arrays["/mesh/x"][0], x)
    assert np.all(p[n_side] == N_D) and np.all(p[~n_side] == 0.0)
    assert np.all(b[~n_side] == N_A) and np.all(b[n_side] == 0.0)
    assert np.all(net[n_side] == N_D) and np.all(net[~n_side] == -N_A)
    q = side["checks"]["dose_cm2"]
    for name, c in (("phosphorus", p), ("boron", b)):
        assert abs(q[name] / np.trapezoid(c, x * 1e-4) - 1.0) <= T6
    assert abs(q["phosphorus"] / (N_D * xj * 1e-4) - 1.0) <= T6
    assert abs(q["boron"] / (N_A * (x[-1] - xj) * 1e-4) - 1.0) <= T6
    assert [f["activation"] for f in side["fields"] if f["name"] == "net_doping"] == ["assumed_full"]


def test_abrupt_junction_payload_doping_and_dose():
    res, x, n_side, xj = _junction()
    arrays, side = structure_payload(res)
    _assert_writer_side(arrays, side, x, n_side, xj)


def test_abrupt_junction_file_for_vbi_0p77384(tmp_path):
    pytest.importorskip("h5py", reason=H5_REASON)
    from implant_diffusion.export import export_structure, read_structure
    res, x, n_side, xj = _junction()
    export_structure(res, tmp_path / "abrupt_junction")
    out = read_structure(tmp_path / "abrupt_junction")
    _assert_writer_side(out["arrays"], out["sidecar"], x, n_side, xj)


@pytest.mark.skip(reason="T-I9-1: V_bi = 0.77384 V from the file's doping and the dose through the remap are "
                         "asserted by the device repo's reader (Vol I ch05 Cross-repository check); not computed in "
                         "the implant repo")
def test_vbi_0p77384_from_file_doping():
    raise AssertionError("runs in the device repo")
