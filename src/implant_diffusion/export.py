"""Suite structure file (milestone I9, specs/I9_export.md; Vol I ch01 sec:suite:contract, ch03 sec:imp:export).

`export_structure(res, path_stem)` writes `<stem>.h5` (arrays) and `<stem>.json` (sidecar, provenance), tied by
the sidecar's sha256 in the HDF5 root attributes. `read_structure(path_stem)` reads them back and applies the
Versioning refusals (same MAJOR, MINOR not above the reader's), the units check and the hash check. These two
files are the only coupling to the device repo (C-22); nothing here imports another suite repo.

`structure_payload(res)` builds the arrays and the sidecar as plain Python and NumPy, so everything but the HDF5
write and read runs without h5py. HDF5 needs the optional extra: `pip install -e ".[export]"` (D-25).

`res` is a mapping (units at the API: um and cm^-3):

  x_um            depth grid in um, x >= 0 from the current Si/SiO2 interface, the solver grid as it is
                  (uniform legacy, graded FVM). With y_um (2D) it is the lateral grid, mask edge at x = 0.
  y_um            optional: 2D depth grid (y >= 0). Fields are then [n_y, n_x] (masked_implant_2d), schema 1.1.
  species         {name: chemical concentration, cm^-3}; names from diffusivity.DOPANT_TYPE.
  background      optional {"type": "n"|"p", "concentration_cm3": value}: the recipe's substrate, added to
                  net_doping with its sign (donors positive).
  implants        optional {species: {"dose_cm2": Q, ...builder info}}: the recipe dose to check on export
                  (relative 1e-3, spec). A builder info with model "gaussian", Rp_um and dRp_um (range_tables /
                  profiles gaussian_profile, analytic eq 8.9 peak) checks against Q minus the Gaussian mass
                  outside the grid, and the sidecar records that expected shortfall.
  oxide_thickness_um, x_original_surface_um
                  optional /layers values from the caller (default 0, with a warning: this repo computes no oxide).
  interstitial_supersaturation
                  optional C_I/C_I* on the mesh.
  parameter_sets  optional {"diffusivity": name, "mobility": name}; defaults DEFAULT_DIFFUSIVITY_SET and
                  DEFAULT_MOBILITY_MODEL. Names are resolved by their registries; an unknown name raises.
  ted             optional anneal_with_ted info: TED set, supersaturation source and the hook provenance.
  lateral         required with y_um: the lateral_factor / masked_implant_2d info (source, keyword, status).
  thermal_history optional mapping read from the oxidation repo's thermal_history.json.
  recipe          optional {"name", "path", "sha256"}; the sha256 of an existing path is computed.
  warnings        optional list of text copied into the sidecar (mobility, h without source, refused-then-
                  overridden options, ...).
  constants_mode  optional; must equal the active constants mode (mixing modes is refused).
  git_commit      optional; otherwise read with `git rev-parse HEAD`, "unknown" if that fails.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import math
import subprocess
from pathlib import Path

import numpy as np

from . import __version__, constants
from .diffusivity import DEFAULT_DIFFUSIVITY_SET, DOPANT_TYPE, get_set
from .electrical import CT_VALID_MAX_CM3, DEFAULT_MOBILITY_MODEL, MASETTI_WARN_ABOVE_CM3, MOBILITY_SOURCES
from .ted import TED_SETS

STRUCTURE_SCHEMA_VERSION = "1.0"           # Vol I ch01 tab:suite:h5 (spec Parameters, design choice)
STRUCTURE_SCHEMA_VERSION_2D = "1.1"        # Vol I ch03 sec:imp:export (spec Parameters, design choice)
READER_SCHEMA_VERSION = STRUCTURE_SCHEMA_VERSION_2D    # highest version this reader knows
PRODUCER = {"repo": "ion-implantation-ted-simulator", "package": "implant_diffusion", "version": __version__}
UNITS = {"x": "um", "concentration": "cm^-3", "thickness": "um", "supersaturation": "1"}
UNITS_2D = dict(UNITS, y="um")
NET_DOPING_RTOL = 1e-12                    # Vol I ch01 invariant 3 (spec Parameters)
DOSE_RTOL = 1e-3                           # Vol I ch03 sec:imp:export (spec Parameters)
ACTIVATION = "assumed_full"                # Vol I ch01 tab:suite:h5; no solubility or active-limit clip
ACTIVATION_REGISTER = ("C-11", "C-31")
UM_TO_CM = 1e-4
# Mobility validity bound per model (electrical.py, D-23): CT clamps there, Masetti warns there.
MOBILITY_WARN_ABOVE_CM3 = {"caughey_thomas1967": CT_VALID_MAX_CM3, "masetti1983": MASETTI_WARN_ABOVE_CM3}
AXES_2D = {"y": "depth from the current Si/SiO2 interface, y >= 0",
           "x": "lateral position, mask edge at x = 0, mask on x < 0 (lateral.py)"}
NO_OXIDE_WARNING = ("no oxide given: /layers/oxide_thickness and /layers/x_original_surface are 0; the implant "
                    "repo computes no oxide thickness (oxidation supplies it)")


class ExportError(ValueError):
    """A structure file that would break the contract: refused rather than written or read."""


# ---------------------------------------------------------------- versions and units
def _parse(version):
    try:
        major, minor = (int(v) for v in str(version).split("."))
    except ValueError as e:
        raise ExportError(f"schema version {version!r} is not MAJOR.MINOR") from e
    return major, minor


def check_version(file_version, reader_version=READER_SCHEMA_VERSION, what="structure file"):
    """Vol I ch01 Versioning: same MAJOR and MINOR not above the reader's; otherwise refuse naming both."""
    fm, fn = _parse(file_version)
    rm, rn = _parse(reader_version)
    if fm != rm or fn > rn:
        raise ExportError(f"{what} schema {file_version} is not readable by this reader (schema {reader_version}): "
                          f"MAJOR must be {rm} and MINOR must not exceed {rn}")


def check_units(file_units, expected=UNITS):
    """Refuse a units entry that differs from the expected one rather than converting silently."""
    for key, unit in expected.items():
        if file_units.get(key) != unit:
            raise ExportError(f"units entry {key!r} is {file_units.get(key)!r}, expected {unit!r}; "
                              "not converted silently")


def dataset_units_key(path):
    """The sidecar `units` key that a dataset's `units` attribute must equal (invariant 1)."""
    if path == "/fields/interstitial_supersaturation":
        return "supersaturation"
    if path.startswith("/fields/"):
        return "concentration"
    if path.startswith("/layers/"):
        return "thickness"
    if path in ("/mesh/x", "/mesh/y"):
        return path[-1]
    raise ExportError(f"no units entry for dataset {path!r}")


def sidecar_sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def sidecar_text(sidecar):
    return json.dumps(sidecar, indent=2, sort_keys=True) + "\n"


# ---------------------------------------------------------------- dose
def gaussian_outside_fractions(rp_um, drp_um, x_max_um):
    """Mass of the eq 8.9 Gaussian outside [0, x_max]: above the surface and beyond the grid (own derivation,
    the normal distribution's tails, 0.5 erfc(d / (sqrt(2) dRp)))."""
    s = math.sqrt(2.0) * float(drp_um)
    return 0.5 * math.erfc(float(rp_um) / s), 0.5 * math.erfc((float(x_max_um) - float(rp_um)) / s)


def _dose(c, depth_um, two_d):
    if two_d:
        return float(np.max(np.trapezoid(c, depth_um * UM_TO_CM, axis=0)))
    return float(np.trapezoid(c, depth_um * UM_TO_CM))


def _dose_check(name, dose, implant, depth_um):
    q = float(implant["dose_cm2"])
    if not q > 0.0:
        raise ExportError(f"{name}: recipe dose must be positive, got {q!r}")
    check = {"recipe_dose_cm2": q, "tolerance": DOSE_RTOL}
    expected = q
    if implant.get("model") == "gaussian":
        above, beyond = gaussian_outside_fractions(implant["Rp_um"], implant["dRp_um"], depth_um[-1])
        expected = q * (1.0 - above - beyond)
        check["shortfall"] = {"kind": "gaussian_analytic_peak", "above_surface_fraction": above,
                              "beyond_grid_fraction": beyond,
                              "note": "gaussian_profile keeps the analytic eq 8.9 peak, so the on-grid dose is "
                                      "short of Q by the Gaussian mass outside the grid"}
    check["expected_dose_cm2"] = expected
    check["relative_error"] = abs(dose / expected - 1.0)
    if check["relative_error"] > DOSE_RTOL:
        raise ExportError(f"{name}: dose check failed on export: on-grid {dose:.6g} cm^-2 against expected "
                          f"{expected:.6g} cm^-2 (relative {check['relative_error']:.3g} > {DOSE_RTOL:g})")
    return check


# ---------------------------------------------------------------- sidecar blocks
def _constants_block(res):
    c = constants.active()
    named = res.get("constants_mode")
    if named is not None and named != c.mode:
        raise ExportError(f"result names constants mode {named!r} but {c.mode!r} is active: export inside the "
                          "run's own constants.mode block (mixing modes is refused)")
    return {"mode": c.mode, "kelvin_offset": c.t0_k, "kB_eV_per_K": c.k_b_ev}


def _parameter_sets(res):
    given = dict(res.get("parameter_sets") or {})
    unknown = set(given) - {"diffusivity", "mobility"}
    if unknown:
        raise ExportError(f"parameter_sets accepts diffusivity and mobility (TED and lateral come from their "
                          f"info); got {sorted(unknown)}")
    d = get_set(given.get("diffusivity", DEFAULT_DIFFUSIVITY_SET))
    m = given.get("mobility", DEFAULT_MOBILITY_MODEL)
    if m not in MOBILITY_SOURCES:
        raise ExportError(f"unknown mobility model {m!r}; accepted: {', '.join(MOBILITY_SOURCES)}")
    sets = {"diffusivity": {"name": d.name, "source": d.source},
            "mobility": {"name": m, "source": MOBILITY_SOURCES[m]}}
    return sets


def _ted_blocks(info):
    ted_set = info.get("ted_set")
    block = {"model": info.get("model"), "supersaturation_source": info.get("supersaturation_source")}
    prov = (info.get("provenance") or {}).get("supersaturation")
    if prov is not None:
        block["supersaturation"] = dict(prov)
    if ted_set is not None:
        entry = {"name": ted_set, "source": TED_SETS[ted_set].source}
    else:
        entry = {"name": "hook", "source": f"caller-supplied S(t, x): {info.get('supersaturation_label')}"}
    return entry, block


def _recipe_block(recipe):
    out = {k: recipe[k] for k in ("name", "path", "sha256") if k in recipe}
    path = recipe.get("path")
    if path is not None and Path(path).is_file():
        digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        if "sha256" in recipe and recipe["sha256"] != digest:
            raise ExportError(f"recipe sha256 given for {path} does not match the file")
        out["sha256"] = digest
        out["path"] = Path(path).name if Path(path).is_absolute() else str(path)
    return out


def _thermal_history_block(th, warnings):
    block = {k: th[k] for k in ("schema_version", "producer", "recipe") if k in th}
    if "oed_supersaturation" in th and th["oed_supersaturation"] is None:
        warnings.append(f"thermal history: oed_supersaturation is null ({th.get('oed_supersaturation_reason')})")
    warnings.extend(f"thermal history: {w}" for w in th.get("warnings", []))
    return block


def _git_commit():
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=Path(__file__).resolve().parent,
                             capture_output=True, text=True, timeout=10, check=True)
        return out.stdout.strip() or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def _fmt_bound(v):
    return f"{v:.0e}".replace("e+", "e")


# ---------------------------------------------------------------- payload
def _mesh(name, values, allow_negative):
    m = np.asarray(values, dtype=float)
    if m.ndim != 1 or m.size < 2:
        raise ExportError(f"{name} must be a 1D grid of at least two nodes")
    if not np.all(np.isfinite(m)):
        raise ExportError(f"{name} must be finite")
    if not np.all(np.diff(m) > 0.0):
        raise ExportError(f"{name} must be strictly increasing")
    if not allow_negative and m[0] < 0.0:
        raise ExportError(f"{name}: depth must be silicon side, x >= 0 from the interface (got {m[0]!r}); "
                          "an oxide above it goes in /layers")
    return m


def structure_payload(res):
    """
    Arrays and sidecar for the structure file, with every writer-side check applied. Returns (arrays, sidecar):
    arrays maps an HDF5 path to (value, units string). Raises ExportError (or the registries' ValueError for an
    unknown set name) instead of building a file that breaks the contract.
    """
    two_d = res.get("y_um") is not None
    x = _mesh("x_um", res["x_um"], allow_negative=two_d)
    depth = _mesh("y_um", res["y_um"], allow_negative=False) if two_d else x
    shape = (depth.size, x.size) if two_d else (x.size,)
    units = UNITS_2D if two_d else UNITS
    if two_d and not res.get("lateral"):
        raise ExportError("2D output needs the lateral info of masked_implant_2d (source, keyword, status)")
    species = res.get("species") or {}
    if not species:
        raise ExportError("no species to write")

    warnings = []
    sets = _parameter_sets(res)
    mobility = sets["mobility"]["name"]
    bound = MOBILITY_WARN_ABOVE_CM3[mobility]
    arrays = {"/mesh/x": (x, units["x"])}
    if two_d:
        arrays["/mesh/y"] = (depth, units["y"])
    fields, doses, checks = [], {}, {}
    net = np.zeros(shape)
    implants = res.get("implants") or {}
    for name in sorted(species):
        if name not in DOPANT_TYPE:
            raise ExportError(f"unknown species {name!r}; accepted: {', '.join(sorted(DOPANT_TYPE))}")
        c = np.array(species[name], dtype=float)
        if c.shape != shape:
            raise ExportError(f"{name}: shape {c.shape} does not match the mesh {shape}")
        if not np.all(np.isfinite(c)):
            raise ExportError(f"{name}: concentrations must be finite")
        if np.any(c < 0.0):
            raise ExportError(f"{name}: negative concentration {float(c.min())!r} cm^-3 refused")
        arrays[f"/fields/{name}"] = (c, units["concentration"])
        fields.append({"name": name, "kind": "chemical"})
        net = net + (c if DOPANT_TYPE[name] == "n" else -c)
        doses[name] = _dose(c, depth, two_d)
        if name in implants:
            checks[name] = _dose_check(name, doses[name], implants[name], depth)
        if float(c.max()) > bound:
            warnings.append(f"{name}: concentration up to {float(c.max()):.3g} cm^-3 above {_fmt_bound(bound)} "
                            f"cm^-3, the {mobility} mobility validity bound (activation assumed full, "
                            f"{', '.join(ACTIVATION_REGISTER)})")
    extra = set(implants) - set(species)
    if extra:
        raise ExportError(f"implants given for species not written: {sorted(extra)}")

    net_entry = {"name": "net_doping", "kind": "net", "activation": ACTIVATION,
                 "register": list(ACTIVATION_REGISTER)}
    bg = res.get("background")
    background = None
    if bg:
        if bg.get("type") not in ("n", "p") or not float(bg.get("concentration_cm3", -1.0)) >= 0.0:
            raise ExportError(f"background needs type 'n' or 'p' and a concentration_cm3 >= 0, got {bg!r}")
        background = {"type": bg["type"], "concentration_cm3": float(bg["concentration_cm3"])}
        net = net + (1.0 if bg["type"] == "n" else -1.0) * background["concentration_cm3"]
    arrays["/fields/net_doping"] = (net, units["concentration"])
    fields.append(net_entry)

    if res.get("interstitial_supersaturation") is not None:
        s = np.array(res["interstitial_supersaturation"], dtype=float)
        if s.shape != shape or not np.all(np.isfinite(s)) or np.any(s <= 0.0):
            raise ExportError("interstitial_supersaturation must be finite, positive and on the mesh")
        arrays["/fields/interstitial_supersaturation"] = (s, units["supersaturation"])
        fields.append({"name": "interstitial_supersaturation", "kind": "ratio"})

    if "oxide_thickness_um" not in res and "x_original_surface_um" not in res:
        warnings.append(NO_OXIDE_WARNING)
    oxide = float(res.get("oxide_thickness_um", 0.0))
    x_orig = float(res.get("x_original_surface_um", 0.0))
    if not (math.isfinite(oxide) and oxide >= 0.0 and math.isfinite(x_orig) and x_orig <= 0.0):
        raise ExportError("oxide_thickness_um must be >= 0 and x_original_surface_um <= 0 (finite)")
    arrays["/layers/oxide_thickness"] = (np.float64(oxide), units["thickness"])
    arrays["/layers/x_original_surface"] = (np.float64(x_orig), units["thickness"])

    sidecar = {
        "schema_version": STRUCTURE_SCHEMA_VERSION_2D if two_d else STRUCTURE_SCHEMA_VERSION,
        "kind": "structure",
        "dimension": 2 if two_d else 1,
        "producer": dict(PRODUCER, git_commit=res.get("git_commit") or _git_commit()),
        "created_utc": _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "constants": _constants_block(res),
        "parameter_sets": sets,
        "units": dict(units),
        "fields": fields,
    }
    if two_d:
        sidecar["axes"] = dict(AXES_2D)
        lat = res["lateral"]
        sidecar["lateral"] = {k: lat[k] for k in ("source", "lateral_parameter", "sigma_x_um", "dR_perp_um",
                                                  "status", "geometry", "a_um") if k in lat}
        sets["lateral"] = {"name": lat["source"], "status": lat["status"]}
        warnings.extend(lat.get("warnings", []))
    if res.get("ted"):
        sets["ted"], sidecar["ted"] = _ted_blocks(res["ted"])
    if res.get("thermal_history"):
        sidecar["thermal_history"] = _thermal_history_block(res["thermal_history"], warnings)
    if res.get("recipe"):
        sidecar["recipe"] = _recipe_block(res["recipe"])
    if background:
        sidecar["background"] = background
    dose_block = dict(doses)
    if checks:
        dose_block["relative_error"] = max(ch["relative_error"] for ch in checks.values())
    sidecar["checks"] = {"dose_cm2": dose_block, "dose_kind": ("maximum over x of the depth integral" if two_d
                                                               else "trapezoid integral over the mesh"),
                         "net_doping_rtol": NET_DOPING_RTOL}
    if checks:
        sidecar["checks"]["dose_check"] = checks
    warnings.extend(str(w) for w in res.get("warnings", []))
    sidecar["warnings"] = list(dict.fromkeys(warnings))
    return arrays, sidecar


# ---------------------------------------------------------------- HDF5
def _h5py():
    try:
        import h5py
    except ImportError as e:      # pragma: no cover - depends on the environment
        raise ImportError('structure.h5 needs h5py: pip install -e ".[export]"') from e
    return h5py


def _stem(path_stem):
    p = Path(path_stem)
    return p.with_suffix("") if p.suffix in (".h5", ".json") else p


def export_structure(res, path_stem):
    """Write `<stem>.h5` and `<stem>.json` (Vol I ch01 tab:suite:h5). Returns (h5 path, json path)."""
    arrays, sidecar = structure_payload(res)
    h5py = _h5py()
    stem = _stem(path_stem)
    h5, js = stem.with_name(stem.name + ".h5"), stem.with_name(stem.name + ".json")
    text = sidecar_text(sidecar)
    js.write_text(text, encoding="utf-8")
    with h5py.File(h5, "w") as f:
        f.attrs["schema_version"] = sidecar["schema_version"]
        f.attrs["producer"] = json.dumps(sidecar["producer"], sort_keys=True)
        f.attrs["sidecar_sha256"] = sidecar_sha256(text)
        f.attrs["dimension"] = sidecar["dimension"]
        for path, (value, unit) in arrays.items():
            ds = f.create_dataset(path, data=value)
            ds.attrs["units"] = unit
        f["/fields/net_doping"].attrs["activation"] = ACTIVATION
        if "background" in sidecar:
            bg = sidecar["background"]
            f["/fields/net_doping"].attrs["background_cm3"] = (
                (1.0 if bg["type"] == "n" else -1.0) * bg["concentration_cm3"])
    return h5, js


def _attr_str(v):
    return v.decode("utf-8") if isinstance(v, bytes) else str(v)


def read_structure(path_stem, reader_version=READER_SCHEMA_VERSION, expected_units=None):
    """
    Read a structure file with the ch01 refusals: version (both files), units (against UNITS or UNITS_2D by
    dimension unless given), sidecar hash, and every dataset's units attribute against the sidecar. Returns
    {"arrays": {path: (value, units)}, "attrs": {path: dict}, "sidecar": dict}.
    """
    h5py = _h5py()
    stem = _stem(path_stem)
    h5, js = stem.with_name(stem.name + ".h5"), stem.with_name(stem.name + ".json")
    text = js.read_text(encoding="utf-8")
    sidecar = json.loads(text)
    with h5py.File(h5, "r") as f:
        check_version(_attr_str(f.attrs["schema_version"]), reader_version, "structure.h5")
        check_version(sidecar["schema_version"], reader_version, "structure.json")
        if expected_units is None:
            expected_units = UNITS_2D if int(sidecar["dimension"]) == 2 else UNITS
        check_units(sidecar["units"], expected_units)
        if _attr_str(f.attrs["sidecar_sha256"]) != sidecar_sha256(text):
            raise ExportError("sidecar hash does not match structure.h5 (stale or edited sidecar)")
        arrays, attrs = {}, {}

        def visit(name, obj):
            if isinstance(obj, h5py.Dataset):
                path = "/" + name
                unit = _attr_str(obj.attrs["units"])
                if unit != sidecar["units"][dataset_units_key(path)]:
                    raise ExportError(f"{path}: units {unit!r} differ from the sidecar's")
                arrays[path] = (obj[()], unit)
                attrs[path] = {k: obj.attrs[k] for k in obj.attrs}
        f.visititems(visit)
    return {"arrays": arrays, "attrs": attrs, "sidecar": sidecar}
