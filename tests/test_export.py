"""Milestone I9 (specs/I9_export.md): `structure.h5` + JSON sidecar (Vol I ch01 sec:suite:contract, invariants
1-6, Versioning; ch03 sec:imp:export).

The payload (arrays + sidecar) is built by a pure function and tested here without h5py. The tests that write
and read the HDF5 file need the optional `export` extra; they skip where h5py is not installed and run in CI,
which installs it with `.[dev]`.

Inputs are the shipped example `examples/example_b_10keV_ted.yaml` (boron 10 keV, 5e13 cm^-2, Gaussian on the
Table 8.1 moments, n substrate 1e15 cm^-3, 0-0.4 um, 801 points; D-22) and the 2D masked implant of lateral.py
with the Gibbons dR_perp (default lateral source, D-19). Tolerances: net_doping 1e-12 relative and dose 1e-3
relative are the spec's Parameters rows; round trips are exact.
"""
import json
import math
from pathlib import Path

import numpy as np
import pytest
import yaml

from implant_diffusion import constants
from implant_diffusion.diffusivity import DOPANT_TYPE, get_set
from implant_diffusion.electrical import CT_VALID_MAX_CM3, MOBILITY_SOURCES
from implant_diffusion.export import (
    DOSE_RTOL,
    NET_DOPING_RTOL,
    READER_SCHEMA_VERSION,
    STRUCTURE_SCHEMA_VERSION,
    STRUCTURE_SCHEMA_VERSION_2D,
    UNITS,
    UNITS_2D,
    ExportError,
    check_units,
    check_version,
    dataset_units_key,
    structure_payload,
)
from implant_diffusion.lateral import PLACEHOLDER_WARNING, lateral_parameter, masked_implant_2d
from implant_diffusion.range_tables import build_implant_profile, range_statistics
from implant_diffusion.ted_anneal import anneal_with_ted

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "example_b_10keV_ted.yaml"
H5_REASON = "HDF5 file tests run in CI (h5py comes with the dev extra); h5py is not installed here"


def _example():
    r = yaml.safe_load(EXAMPLE.read_text())
    g = r["conditions"]["grid"]
    x = np.linspace(float(g["x_min_um"]), float(g["x_max_um"]), int(g["points"]))
    implant, anneal = r["steps"]
    sub = r["conditions"]["substrate"]
    return r, x, implant, anneal, sub


def _res_1d(anneal_step=True):
    r, x, implant, anneal, sub = _example()
    sp, e, q = implant["species"], float(implant["energy_keV"]), float(implant["dose_cm2"])
    c, pinfo = build_implant_profile(x, sp, e, q)
    res = {"x_um": x, "species": {sp: c},
           "background": {"type": sub["type"], "concentration_cm3": float(sub["doping_cm3"])},
           "implants": {sp: dict(pinfo, dose_cm2=q)},
           "recipe": {"name": r["name"], "path": str(EXAMPLE)},
           "parameter_sets": {"diffusivity": r["parameter_sets"]["diffusivity"],
                              "mobility": r["parameter_sets"]["mobility"]},
           "git_commit": "test"}
    if anneal_step:
        rp_um, _ = range_statistics(sp, e)
        c2, tinfo = anneal_with_ted(x, c, sp, float(anneal["temp"]), float(anneal["duration"]), rp_um * 1e-4, q,
                                    vacancy_model=anneal["vacancy_model"])
        res["species"] = {sp: c2}
        res["ted"] = tinfo
    return res


def _res_2d(source="gibbons1975", dr_perp=None):
    _, y, implant, _, _ = _example()
    sp, q = implant["species"], float(implant["dose_cm2"])
    e = 50.0   # inside the Gibbons lateral table (20-150 keV, D-19)
    c1d, pinfo = build_implant_profile(y, sp, e, q)
    if dr_perp is None:
        dr_perp = lateral_parameter("gibbons1975", sp, e)["dR_perp"]
    x = np.linspace(-0.5, 0.5, 201)
    c2d, linfo = masked_implant_2d(x, c1d, dR_perp=dr_perp, source=source)
    return {"x_um": x, "y_um": y, "species": {sp: c2d}, "lateral": linfo, "git_commit": "test"}


def _signed_sum(arrays, sidecar):
    total = 0.0
    for f in sidecar["fields"]:
        if f["kind"] == "chemical":
            sign = 1.0 if DOPANT_TYPE[f["name"]] == "n" else -1.0
            total = total + sign * arrays[f"/fields/{f['name']}"][0]
    bg = sidecar.get("background")
    if bg:
        total = total + (1.0 if bg["type"] == "n" else -1.0) * bg["concentration_cm3"]
    return total


def _assert_invariants_1_to_4(arrays, sidecar):
    # 1: every dataset's units equal the sidecar's entry for its kind.
    for path, (_, unit) in arrays.items():
        assert unit == sidecar["units"][dataset_units_key(path)], path
    # 2: mesh strictly increasing and finite; species finite and non-negative.
    for axis in ("/mesh/x", "/mesh/y"):
        if axis in arrays:
            m = arrays[axis][0]
            assert np.all(np.isfinite(m)) and np.all(np.diff(m) > 0)
    for f in sidecar["fields"]:
        if f["kind"] == "chemical":
            c = arrays[f"/fields/{f['name']}"][0]
            assert np.all(np.isfinite(c)) and np.all(c >= 0)
    # 3: net_doping equals the signed species sum (plus background) to 1e-12 relative.
    net = arrays["/fields/net_doping"][0]
    ref = _signed_sum(arrays, sidecar)
    assert np.max(np.abs(net - ref)) <= NET_DOPING_RTOL * np.max(np.abs(ref))
    # 4: stored dose equals the integral recomputed from the arrays (1e-3 relative, spec).
    for f in sidecar["fields"]:
        if f["kind"] != "chemical":
            continue
        c = arrays[f"/fields/{f['name']}"][0]
        if sidecar["dimension"] == 1:
            q = np.trapezoid(c, arrays["/mesh/x"][0] * 1e-4)
        else:
            q = np.max(np.trapezoid(c, arrays["/mesh/y"][0] * 1e-4, axis=0))
        assert abs(sidecar["checks"]["dose_cm2"][f["name"]] / q - 1.0) <= DOSE_RTOL


def test_payload_invariants_without_h5py():
    arrays, side = structure_payload(_res_1d())
    _assert_invariants_1_to_4(arrays, side)
    assert side["schema_version"] == STRUCTURE_SCHEMA_VERSION == "1.0"
    assert side["dimension"] == 1 and side["kind"] == "structure"
    assert side["units"] == UNITS
    assert np.all(arrays["/mesh/x"][0] >= 0.0)
    assert set(arrays) >= {"/mesh/x", "/fields/boron", "/fields/net_doping", "/layers/oxide_thickness",
                           "/layers/x_original_surface"}
    net = [f for f in side["fields"] if f["name"] == "net_doping"][0]
    assert net["activation"] == "assumed_full" and net["register"] == ["C-11", "C-31"]
    json.dumps(side)   # the sidecar is plain JSON


def test_export_roundtrip_and_invariants(tmp_path):
    pytest.importorskip("h5py", reason=H5_REASON)
    import h5py

    from implant_diffusion.export import export_structure, read_structure, sidecar_sha256
    res = _res_1d()
    arrays, _ = structure_payload(res)
    h5, js = export_structure(res, tmp_path / "structure")
    assert h5 == tmp_path / "structure.h5" and js == tmp_path / "structure.json"
    out = read_structure(tmp_path / "structure")
    side = out["sidecar"]
    # 1-4 on what the file holds
    _assert_invariants_1_to_4(out["arrays"], side)
    with h5py.File(h5, "r") as f:
        assert f.attrs["schema_version"] == "1.0" and int(f.attrs["dimension"]) == 1
        assert json.loads(f.attrs["producer"])["package"] == "implant_diffusion"
        assert f["/fields/net_doping"].attrs["activation"] == "assumed_full"
        # 5: sidecar hash
        assert f.attrs["sidecar_sha256"] == sidecar_sha256(js.read_text(encoding="utf-8"))
    # 6: round trip reproduces the arrays exactly
    for path, (val, unit) in arrays.items():
        got, gunit = out["arrays"][path]
        assert gunit == unit
        assert np.array_equal(np.asarray(got), np.asarray(val)), path
    # a stale sidecar is refused
    js.write_text(js.read_text(encoding="utf-8").replace('"kind": "structure"', '"kind": "structure" '),
                  encoding="utf-8")
    with pytest.raises(ExportError, match="hash"):
        read_structure(tmp_path / "structure")


def test_reader_refuses_other_major():
    for other in ("2.0", "0.9"):
        with pytest.raises(ExportError) as e:
            check_version(other, READER_SCHEMA_VERSION)
        assert other in str(e.value) and READER_SCHEMA_VERSION in str(e.value)
    with pytest.raises(ExportError, match="1.1.*1.0"):
        check_version(STRUCTURE_SCHEMA_VERSION_2D, "1.0")   # MINOR above the reader's
    check_version("1.0", READER_SCHEMA_VERSION)
    check_version("1.1", READER_SCHEMA_VERSION)
    with pytest.raises(ExportError, match="not converted"):
        check_units(dict(UNITS, x="cm"), UNITS)


def test_reader_refuses_other_major_file(tmp_path):
    pytest.importorskip("h5py", reason=H5_REASON)
    import h5py

    from implant_diffusion.export import export_structure, read_structure
    h5, _ = export_structure(_res_1d(anneal_step=False), tmp_path / "s")
    with h5py.File(h5, "r+") as f:
        f.attrs["schema_version"] = "2.0"
    with pytest.raises(ExportError) as e:
        read_structure(tmp_path / "s")
    assert "2.0" in str(e.value) and READER_SCHEMA_VERSION in str(e.value)


def test_sidecar_parameter_sets_and_constants_mode():
    _, side = structure_payload(_res_1d())
    ps = side["parameter_sets"]
    assert ps["diffusivity"] == {"name": "icf", "source": get_set("icf").source}
    assert ps["mobility"] == {"name": "caughey_thomas1967", "source": MOBILITY_SOURCES["caughey_thomas1967"]}
    assert ps["ted"]["name"] == "icf"
    assert side["ted"]["supersaturation_source"] == "icf closed form, eq 8.43"
    assert side["constants"] == {"mode": "exact", "kelvin_offset": constants.EXACT.t0_k,
                                 "kB_eV_per_K": constants.EXACT.k_b_ev}
    assert side["recipe"]["name"] == "example_b_10keV_ted"
    assert len(side["recipe"]["sha256"]) == 64
    # another named set is written by name; an unknown name is refused, not written
    res = _res_1d(anneal_step=False)
    res["parameter_sets"] = {"diffusivity": "fair1981", "mobility": "masetti1983"}
    ps = structure_payload(res)[1]["parameter_sets"]
    assert ps["diffusivity"]["name"] == "fair1981" and ps["mobility"]["name"] == "masetti1983"
    res["parameter_sets"] = {"diffusivity": "nonesuch"}
    with pytest.raises(ValueError):
        structure_payload(res)


def test_sidecar_records_constants_mode():
    res = _res_1d(anneal_step=False)
    with constants.mode("book_examples"):
        side = structure_payload(res)[1]
    assert side["constants"] == {"mode": "book_examples", "kelvin_offset": constants.BOOK_EXAMPLES.t0_k,
                                 "kB_eV_per_K": constants.BOOK_EXAMPLES.k_b_ev}
    # a result that names another mode than the active one is mixing modes: refused
    res["constants_mode"] = "book_examples"
    with pytest.raises(ExportError, match="constants mode"):
        structure_payload(res)


def test_warnings_copied_placeholder_and_ct_validity():
    # placeholder lateral value (I5): the flag reaches the sidecar warnings
    _, side = structure_payload(_res_2d(source="placeholder", dr_perp=0.08))
    assert PLACEHOLDER_WARNING in side["warnings"]
    assert side["lateral"]["status"] == "placeholder"
    # above the Caughey-Thomas validity (1e20 cm^-3): copied as a warning naming the model and register items
    _, x, implant, _, _ = _example()
    sp = implant["species"]
    c, _ = build_implant_profile(x, sp, float(implant["energy_keV"]), 1e15)
    assert c.max() > CT_VALID_MAX_CM3
    side = structure_payload({"x_um": x, "species": {sp: c}, "git_commit": "test",
                              "warnings": ["caller warning kept"]})[1]
    ct = [w for w in side["warnings"] if "caughey_thomas1967" in w]
    assert len(ct) == 1 and "1e20" in ct[0] and "C-11" in ct[0] and "C-31" in ct[0]
    assert "caller warning kept" in side["warnings"]
    # below the bound: no such warning
    side = structure_payload(_res_1d(anneal_step=False))[1]
    assert not [w for w in side["warnings"] if "caughey_thomas1967" in w]


def test_gaussian_shallow_dose_shortfall_recorded():
    res = _res_1d(anneal_step=False)
    _, x, implant, _, _ = _example()
    sp, q = implant["species"], float(implant["dose_cm2"])
    rp, drp = range_statistics(sp, float(implant["energy_keV"]))
    above = 0.5 * math.erfc(rp / (math.sqrt(2.0) * drp))
    beyond = 0.5 * math.erfc((x[-1] - rp) / (math.sqrt(2.0) * drp))
    chk = structure_payload(res)[1]["checks"]["dose_check"][sp]
    assert chk["recipe_dose_cm2"] == q
    assert chk["shortfall"]["kind"] == "gaussian_analytic_peak"
    assert abs(chk["shortfall"]["above_surface_fraction"] / above - 1.0) <= 1e-12
    assert abs(chk["shortfall"]["beyond_grid_fraction"] - beyond) <= 1e-12 * above
    assert above > DOSE_RTOL                      # the shortfall is real on this grid (about 3 %)
    assert chk["relative_error"] <= DOSE_RTOL
    # without the analytic-peak record the same profile fails the 1e-3 check and the writer raises
    res["implants"][sp] = {"dose_cm2": q}
    with pytest.raises(ExportError, match="dose"):
        structure_payload(res)
    # a stated dose off by more than the tolerance raises too
    res = _res_1d(anneal_step=False)
    res["implants"][sp]["dose_cm2"] = q * (1.0 + 10.0 * DOSE_RTOL)
    with pytest.raises(ExportError, match="dose"):
        structure_payload(res)


def test_2d_export_is_schema_1p1():
    res = _res_2d()
    arrays, side = structure_payload(res)
    assert side["schema_version"] == STRUCTURE_SCHEMA_VERSION_2D == "1.1"
    assert side["dimension"] == 2 and side["units"] == UNITS_2D
    ny, nx = len(res["y_um"]), len(res["x_um"])
    assert arrays["/fields/boron"][0].shape == (ny, nx)
    assert arrays["/fields/net_doping"][0].shape == (ny, nx)
    assert np.array_equal(arrays["/mesh/y"][0], res["y_um"]) and np.array_equal(arrays["/mesh/x"][0], res["x_um"])
    assert side["parameter_sets"]["lateral"]["name"] == "gibbons1975"
    _assert_invariants_1_to_4(arrays, side)
    with pytest.raises(ExportError):
        check_version(side["schema_version"], "1.0")   # a 1.0 reader refuses it by the MINOR rule


def test_2d_roundtrip(tmp_path):
    pytest.importorskip("h5py", reason=H5_REASON)
    from implant_diffusion.export import export_structure, read_structure
    res = _res_2d()
    arrays, _ = structure_payload(res)
    export_structure(res, tmp_path / "masked")
    out = read_structure(tmp_path / "masked")
    for path, (val, _) in arrays.items():
        assert np.array_equal(np.asarray(out["arrays"][path][0]), np.asarray(val)), path
    with pytest.raises(ExportError):
        read_structure(tmp_path / "masked", reader_version="1.0")


def test_writer_refusals():
    base = _res_1d(anneal_step=False)
    x, c = base["x_um"], base["species"]["boron"]

    def res(**kw):
        r = {"x_um": x, "species": {"boron": c}, "git_commit": "test"}
        r.update(kw)
        return r

    bad = c.copy()
    bad[3] = np.nan
    with pytest.raises(ExportError, match="finite"):
        structure_payload(res(species={"boron": bad}))
    bad = c.copy()
    bad[3] = -1.0
    with pytest.raises(ExportError, match="negative"):
        structure_payload(res(species={"boron": bad}))
    with pytest.raises(ExportError, match="increasing"):
        structure_payload(res(x_um=x[::-1].copy()))
    with pytest.raises(ExportError, match="x >= 0"):
        structure_payload(res(x_um=x - 0.1))
    with pytest.raises(ExportError, match="unknown species"):
        structure_payload(res(species={"gallium": c}))
    with pytest.raises(ExportError, match="shape"):
        structure_payload(res(species={"boron": c[:-1]}))
    with pytest.raises(ExportError, match="background"):
        structure_payload(res(background={"type": "x", "concentration_cm3": 1.0}))
    with pytest.raises(ExportError, match="lateral"):
        structure_payload(res(y_um=x, species={"boron": np.outer(c, np.ones(3))}, x_um=np.arange(3.0)))
