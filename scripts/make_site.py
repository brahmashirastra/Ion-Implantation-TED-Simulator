"""Write site/panels.json, the settings of the live slider page (site/, published on GitHub Pages).

The page in site/ is the same in both process repos; only PAGE and GROUPS below differ. Each panel calls one
function of the package's ``interactive`` module with the control values as keyword arguments, so the page and
the notebooks in examples/notebooks/ draw the same figures. Run after building the wheel into site/wheels/:

    pip wheel . --no-deps -w site/wheels && python scripts/make_site.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
sys.path.insert(0, str(ROOT / "src"))

from implant_diffusion import interactive as ix  # noqa: E402

OX_REPO = "https://github.com/brahmashirastra/deal-grove-thermal-oxidation"
OX_DEMO = "https://brahmashirastra.github.io/deal-grove-thermal-oxidation/"
IM_REPO = "https://github.com/brahmashirastra/ion-implantation-ted-simulator"


def slider(name, label, value, lo, hi, step, unit="", kind="slider", digits=None):
    c = {"name": name, "label": label, "kind": kind, "value": value, "min": lo, "max": hi, "step": step, "unit": unit}
    if digits is not None:
        c["digits"] = digits
    return c


def select(name, label, value, options):
    return {"name": name, "label": label, "kind": "select", "value": value, "options": list(options)}


def log(name, label, value, lo_exp, hi_exp, step, unit=""):
    """A slider that moves in powers of ten; min and max are given as exponents."""
    return slider(name, label, value, 10.0 ** lo_exp, 10.0 ** hi_exp, step, unit, kind="log")


PAGE = {
    "kicker": "Ion implantation and dopant diffusion in silicon",
    "title": "Implant and anneal, live",
    "lede": ("Move a slider and the implant package redraws the figure right here in your browser. Nothing to "
             "install: the page runs the same Python code as the repository, with the same range tables, "
             "diffusivity sets and refusals when you leave the range the sources cover."),
    "module": "implant_diffusion.interactive",
    "packages": ["numpy", "scipy", "matplotlib"],
    "links": [
        {"label": "Code on GitHub", "href": IM_REPO},
        {"label": "Thermal oxidation, live", "href": OX_DEMO},
        {"label": "Thermal oxidation code", "href": OX_REPO},
    ],
    "footer": [
        "The page loads Python with Pyodide. The first visit downloads about 25 MB; later visits come from the cache.",
        "The same sliders are in examples/notebooks/explore_implant.ipynb and explore_anneal.ipynb, and every "
        "constant is traced in PROVENANCE.md.",
    ],
}

GROUPS = [
    {"title": "Implant", "text": "", "panels": [
        {"id": "profile", "fn": "implant_profile", "title": "As-implanted profile",
         "caption": ("Dopant concentration against depth for one implant, from the range tables or from three "
                     "moments, drawn against a Gaussian with the same range and straggle."),
         "controls": [
             select("species", "Species", "boron", ix.SPECIES),
             slider("energy_kev", "Energy", 40, 5, 250, 5, "keV"),
             log("dose_cm2", "Dose", 1e15, 12, 16, 0.25, "cm⁻²"),
             select("model", "Profile model", "gaussian", ix.PROFILE_MODELS),
         ]},
        {"id": "pearson", "fn": "pearson_shape", "title": "Profile shape from its moments",
         "caption": ("Skewness γ tilts the profile and kurtosis β sets how heavy its tails are. The package picks "
                     "the Pearson type the moments call for and refuses shapes below the bell-shape floor."),
         "controls": [
             slider("gamma", "Skewness γ", 0.5, -1.5, 1.5, 0.05),
             slider("beta", "Kurtosis β", 3.5, 1.0, 8.0, 0.05),
             slider("rp_nm", "Projected range Rp", 100, 20, 400, 10, "nm"),
             slider("drp_nm", "Straggle ΔRp", 40, 5, 150, 5, "nm"),
             log("dose_cm2", "Dose", 1e15, 12, 16, 0.25, "cm⁻²"),
         ]},
        {"id": "mask", "fn": "masked_implant", "title": "Implant through a mask edge",
         "caption": ("The implant in two dimensions at a mask edge. Leave the opening at zero for a single edge, "
                     "or widen it for a window in the mask."),
         "controls": [
             select("species", "Species", "phosphorus", ix.SPECIES),
             slider("energy_kev", "Energy", 50, 10, 200, 5, "keV"),
             log("dose_cm2", "Dose", 1e15, 12, 16, 0.25, "cm⁻²"),
             select("lateral_source", "Lateral straggle source", "gibbons1975", ix.LATERAL_SOURCES),
             slider("opening_nm", "Mask opening", 0, 0, 400, 10, "nm"),
             slider("z_over_rp", "Depth for Hobler (z/Rp)", 1.0, 0.2, 2.0, 0.1),
         ]},
    ]},
    {"title": "Anneal", "text": "", "panels": [
        {"id": "diffusivity", "fn": "diffusivity_sets", "title": "Diffusivity sets compared",
         "caption": ("Every named diffusivity set for one dopant from 800 to 1200 °C, with the values at the "
                     "temperature you pick. Each set is drawn only over its own range."),
         "controls": [
             select("species", "Species", "boron", ix.SPECIES),
             slider("temp_c", "Temperature", 1000, 800, 1200, 10, "°C"),
         ]},
        {"id": "ted", "fn": "ted_anneal", "title": "Transient enhanced diffusion",
         "caption": ("Implant damage makes dopants diffuse much faster early in an anneal. With the starting "
                     "values, the colder and longer anneal moves the boron further."),
         "controls": [
             select("species", "Species", "boron", ix.SPECIES),
             slider("energy_kev", "Energy", 10, 10, 200, 5, "keV"),
             log("dose_cm2", "Dose", 5e13, 12, 15, 0.1, "cm⁻²"),
             slider("temp_c", "First anneal, temperature", 800, 700, 1100, 10, "°C"),
             log("time_s", "First anneal, time", 120, 0, 4, 0.1, "s"),
             slider("compare_temp_c", "Second anneal, temperature", 1000, 700, 1100, 10, "°C"),
             log("compare_time_s", "Second anneal, time", 10, 0, 4, 0.1, "s"),
         ]},
        {"id": "solver", "fn": "solver_startup", "title": "Solver start-up",
         "caption": ("Crank-Nicolson on a sharp box with a few large steps. Without a start-up the edges ring and "
                     "go negative; the other options damp it."),
         "controls": [
             slider("n_steps", "Time steps", 4, 2, 64, 1, kind="int"),
             select("startup", "Start-up", "none", ix.STARTUPS),
             slider("d_um2_s", "Diffusivity D", 1.0, 0.1, 4.0, 0.1, "µm²/s"),
             slider("time_ms", "Time", 1.0, 0.2, 4.0, 0.1, "ms"),
         ]},
        {"id": "electrical", "fn": "electrical_readout", "title": "Electrical readout",
         "caption": ("A boron drive-in into an n-type background: junction depth and sheet resistance, with the "
                     "mobility model you pick."),
         "controls": [
             log("surface_cm3", "Surface concentration", 4e17, 16, 20, 0.1, "cm⁻³"),
             log("dt_cm2", "Diffusion length squared, Dt", 3.7e-9, -11, -7, 0.1, "cm²"),
             log("background_cm3", "Background doping", 1e15, 14, 17, 0.1, "cm⁻³"),
             select("model", "Mobility model", "caughey_thomas1967", ["caughey_thomas1967", "masetti1983"]),
         ]},
    ]},
]


def config(wheel: str) -> dict:
    return {**PAGE, "wheel": wheel, "groups": GROUPS}


def main() -> None:
    wheels = sorted((SITE / "wheels").glob("*.whl"))
    if len(wheels) != 1:
        sys.exit(f"expected one wheel in site/wheels/, found {len(wheels)}; run: pip wheel . --no-deps -w site/wheels")
    out = SITE / "panels.json"
    text = json.dumps(config(f"wheels/{wheels[0].name}"), ensure_ascii=False, indent=1)
    out.write_text(text + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)} ({sum(len(g['panels']) for g in GROUPS)} panels, wheel {wheels[0].name})")


if __name__ == "__main__":
    main()
