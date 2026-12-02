"""
scripts/make_figures.py

Writes the repository's figure set into docs/figures/ and, with --report, the text report that CI diffs
(gate V5, D-26). Every curve is computed by the package `implant_diffusion` through its public functions and
named parameter sets; the few printed numbers drawn as points come from `scripts/data/` files that carry their
source and status. A combination the package refuses is not plotted.

One figure per file, numbered in README order (D-28), in the style shared with the oxidation repo: the
STYLE dict below, the PALETTE, printed or measured points as DATA_MARKER, a sentence-case title, axis labels
with units, legend entries that name the parameter set as the code names it, and a grey footnote naming the
source, the sets and the computing modules. Explanation lives in the README captions, not in the figures.

The report lists per figure: its file name, title and footnote; per axes: title, labels, scales and the limits
set explicitly; per curve: point count, x and y extent and the sum of y, all to six significant digits
(values under 1e-100 as 0). PNG pixels are not compared (font rasterizers differ between platforms).

Run from a checkout:  python scripts/make_figures.py [--outdir DIR] [--report FILE] > report.txt
The report goes to stdout (and to FILE if given); progress lines go to stderr.
Needs matplotlib (pip install -e ".[plot]").
"""

from __future__ import annotations

import argparse
import csv
import logging
import math
import os
import sys
import warnings

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.ticker import NullFormatter

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_SRC = os.path.join(_ROOT, "src")
if os.path.isdir(_SRC) and _SRC not in sys.path:   # run from a checkout without an install
    sys.path.insert(0, _SRC)
# The Rannacher prototype problem (Vol I ch03 Fig F8) is defined once, in the test helpers.
sys.path.insert(0, os.path.join(_ROOT, "tests"))

from fvm_reference import D_UM2_PER_S_IN_CM2_S, F8_T, f8_box, f8_faces_um, semi_discrete_exact

from implant_diffusion.damage import (
    NSN_AS_100KEV_GIBBONS,
    NSN_P_100KEV_GIBBONS,
    amorphization_dose_cm2,
    stopping_time_s,
)
from implant_diffusion.diffusivity import DIFFUSIVITY_SETS, NI_1000C, intrinsic_diffusivity
from implant_diffusion.electrical import CT_VALID_MAX_CM3, mobility, mobility_model, sheet_resistance_ohm_sq
from implant_diffusion.electrical import junction_depth_um as junction_depth_on_grid
from implant_diffusion.extrinsic import concentration_dependent_d, diffuse_variable
from implant_diffusion.lateral import (
    hobler_sigma_x_um,
    lateral_factor,
    lateral_parameter,
    masked_implant_2d,
    resolve_sigma_x,
)
from implant_diffusion.masking import m_multiple, mask_thickness_um, transmitted_dose_cm2
from implant_diffusion.predep import erfc_predep_profile, gaussian_drivein_profile, junction_depth_um, predep_dt_cm2
from implant_diffusion.profiles import (
    Edgeworth,
    bell_shape_floor,
    beta_type_iv_floor,
    build_profile,
    classify_pearson_type,
    gaussian_profile,
)
from implant_diffusion.range_tables import (
    ASHWORTH_ANCHORS,
    LOW_ENERGY_KEV,
    TABLE_8_1_NM,
    TRIM_RUNS,
    build_implant_profile,
    build_implant_profile_edgeworth,
    build_implant_profile_joined,
    gibbons_beta,
    gibbons_moments,
    range_statistics,
)
from implant_diffusion.segregation import SEGREGATION_M, diffuse_with_moving_interface, diffuse_with_segregation
from implant_diffusion.solvers import Grid, diffuse_fvm
from implant_diffusion.ted import TED_SETS, supersaturation, tau_enhanced_s
from implant_diffusion.ted_anneal import anneal_with_ted

# ---------------------------------------------------------------- shared style (same in both process repos)
STYLE = {
    "figure.figsize": (7.0, 4.3), "figure.dpi": 110, "savefig.dpi": 160, "savefig.bbox": "tight",
    "font.family": "DejaVu Sans", "font.size": 10, "axes.titlesize": 11, "axes.titleweight": "semibold",
    "axes.titlelocation": "left", "axes.labelsize": 10, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#d9d9d9", "grid.linewidth": 0.6, "grid.alpha": 1.0,
    "legend.frameon": False, "legend.fontsize": 9, "lines.linewidth": 1.8, "lines.markersize": 5,
    "xtick.labelsize": 9, "ytick.labelsize": 9,
}
PALETTE = ["#1f5fa8", "#d1495b", "#2a9d8f", "#e9a03b", "#6c4f9e", "#5c5c5c"]   # blue, red, teal, amber, purple, grey
DATA_MARKER = dict(marker="o", linestyle="none", markerfacecolor="white", markeredgewidth=1.3)  # printed points
BLUE, RED, TEAL, AMBER, PURPLE, GREY = PALETTE
FOOT_COLOR = "#5c5c5c"
WIDE = (10.0, 4.3)        # two panels side by side
TALL = (10.0, 7.6)        # 2 x 2 panels

matplotlib.rcdefaults()
plt.rcParams.update(STYLE)
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)   # "semibold" maps to DejaVu Sans Bold

OUT = os.path.join(_ROOT, "docs", "figures")
DATA = os.path.join(_ROOT, "scripts", "data")
REPORT = []   # text lines filled by _save, one block per figure


# ---------------------------------------------------------------- helpers
def _g(v):
    """Six significant digits: the report's resolution. Magnitudes under 1e-100 print as 0."""
    v = float(v)
    return "0" if abs(v) < 1e-100 else f"{v:.6g}"


def _clean(text):
    return " ".join(str(text).split())


def _figure_report(fig, name):
    """Text summary of what a figure plots, independent of fonts and pixels."""
    out = [f"== {name}"]
    if fig._suptitle is not None:
        out.append(f"title: {_clean(fig._suptitle.get_text())}")
    for t in fig.texts:
        if t is not fig._suptitle and t.get_text().strip():
            out.append(f"text: {_clean(t.get_text())}")
    for i, ax in enumerate(fig.axes):
        out.append(f"axes {i}: title={_clean(ax.get_title(loc='left'))!r} xlabel={_clean(ax.get_xlabel())!r} "
                   f"ylabel={_clean(ax.get_ylabel())!r} xscale={ax.get_xscale()} yscale={ax.get_yscale()}")
        if not ax.get_autoscalex_on():
            out.append("  xlim: " + " ".join(_g(v) for v in ax.get_xlim()))
        if not ax.get_autoscaley_on():
            out.append("  ylim: " + " ".join(_g(v) for v in ax.get_ylim()))
        for ln in ax.get_lines():
            x = np.asarray(ln.get_xdata(), dtype=float)
            y = np.asarray(ln.get_ydata(), dtype=float)
            ok = np.isfinite(x) & np.isfinite(y)
            label = ln.get_label()
            tag = "" if label.startswith("_") else f" {_clean(label)!r}"
            if not ok.any():
                out.append(f"  line{tag} n={x.size} (no finite points)")
                continue
            yy = y[ok]
            floor = 1e-9 * float(np.abs(yy).max())   # tails below 1e-9 of the curve's peak report as 0 (D-28)
            lo, hi = (float(v) if abs(v) >= floor else 0.0 for v in (yy.min(), yy.max()))
            out.append(f"  line{tag} n={x.size} x[{_g(x[ok].min())}, {_g(x[ok].max())}] "
                       f"y[{_g(lo)}, {_g(hi)}] sum_y={_g(yy.sum())}")
        kinds = {}
        for c in ax.collections:
            kinds[type(c).__name__] = kinds.get(type(c).__name__, 0) + 1
            if type(c).__name__ == "QuadMesh":
                arr = np.asarray(c.get_array(), dtype=float)
                out.append(f"  quadmesh n={arr.size} sum={_g(arr.sum())}")
        if kinds:
            out.append("  collections: " + ", ".join(f"{k} x{v}" for k, v in sorted(kinds.items())))
        for t in ax.texts:
            if t.get_text().strip():
                out.append(f"  label: {_clean(t.get_text())}")
    return out


def _finish(fig, title, footnote):
    """Title top-left, grey footnote bottom-left, panels laid out between them."""
    fig.tight_layout(rect=(0.0, 0.045, 1.0, 0.95))
    fig.suptitle(title, x=0.01, y=0.995, ha="left", va="top", fontsize=11, fontweight="semibold")
    fig.text(0.01, 0.005, footnote, fontsize=7, color=FOOT_COLOR, ha="left", va="bottom")


def _save(fig, name):
    """Write one PNG to OUT, add its text summary to REPORT, close it."""
    REPORT.extend(_figure_report(fig, name))
    fig.savefig(os.path.join(OUT, name))
    plt.close(fig)


def _panel(ax, text):
    ax.set_title(text, fontsize=10, fontweight="normal", color="#333333")


def _e(v, digits=2):
    """Label number: 3.1e+09 written as 3.1e9."""
    text = f"{float(v):.{digits}g}"
    if "e" not in text:
        return text
    mant, exp = text.split("e")
    return f"{mant}e{int(exp)}"


def _cross(x, c, level):
    """Last x where a falling profile is still at or above a level."""
    idx = np.where(c >= level)[0]
    return float(x[idx.max()]) if idx.size else float(x[0])


def _read_csv(name):
    with open(os.path.join(DATA, name), newline="", encoding="utf-8") as fh:
        return [row for row in csv.DictReader(line for line in fh if not line.startswith("#"))]


# ---------------------------------------------------------------- 1 implant profiles
def fig01_implant_profiles():
    dose, energy = 1e15, 100.0
    x = np.linspace(0.0, 1.0, 4001)
    fig, ax = plt.subplots()
    for sp, color in zip(("antimony", "arsenic", "phosphorus", "boron"), PALETTE):
        rp, drp = range_statistics(sp, energy)
        ax.plot(x * 1e3, gaussian_profile(x, dose, rp, drp), color=color,
                label=f"{sp}: $R_p$ {rp * 1e3:.0f} nm, $\\Delta R_p$ {drp * 1e3:.0f} nm")
    ax.set_yscale("log")
    ax.set_xlim(0, 1000)
    ax.set_ylim(1e14, 1e21)
    ax.set_xlabel("Depth (nm)")
    ax.set_ylabel("Concentration (cm$^{-3}$)")
    ax.legend(loc="upper right")
    _finish(fig, "Four species implanted at 100 keV, 1e15 cm$^{-2}$: heavier ions stop shallower",
            "Source: ICF Table 8.1 (range, straggle). Range set: icf_table_8_1, Gaussian eq 8.9. "
            "Computed by range_tables.py, profiles.py.")
    _save(fig, "fig01_implant_profiles.png")


TYPE_COLORS = {"outside": "#ffffff", "I": "#dbe6f3", "VI": "#f6dde0", "IV": "#d9efec", "VII": "#d9efec"}


def fig02_pearson_plane():
    fig, (ax, bx) = plt.subplots(1, 2, figsize=WIDE, gridspec_kw={"width_ratios": [1.25, 1.0]})
    # (a) The plane as classify_pearson_type labels it, on a grid.
    gam = np.linspace(-1.5, 1.5, 601)
    bet = np.linspace(1.0, 6.6, 561)
    order = ["outside", "I", "VI", "IV"]
    idx = np.zeros((bet.size, gam.size))
    for j, b in enumerate(bet):
        for i, g in enumerate(gam):
            t = classify_pearson_type(g, b)
            t = "IV" if t == "VII" else t
            idx[j, i] = order.index(t) if t in order else 0
    ax.pcolormesh(gam, bet, idx, cmap=ListedColormap([TYPE_COLORS[k] for k in order]), vmin=-0.5, vmax=3.5,
                  shading="nearest", rasterized=True)
    g_line = np.linspace(-1.5, 1.5, 601)
    ax.plot(g_line, [beta_type_iv_floor(g) for g in g_line], color=PURPLE, lw=2.4,
            label="Type V: $\\beta$ = type IV floor (Ashworth eq 16)")
    ax.plot(g_line, 3.0 + 1.5 * g_line ** 2, color=GREY, ls="--", lw=1.2, label="Type III line")
    ax.plot(g_line, [bell_shape_floor(g) for g in g_line], color=GREY, ls=":", lw=1.2,
            label="Bell-shape floor (Ashworth eq 10)")
    ax.plot([0.0, 0.0], [bell_shape_floor(0.0), 3.0], color=AMBER, lw=3.2, solid_capstyle="butt",
            label="Type II: $\\gamma$ = 0, built above the floor")
    ax.plot([0.0, 0.0], [1.0, bell_shape_floor(0.0)], color=AMBER, lw=3.2, ls=(0, (1, 1)),
            label="Type II below the floor: refused")
    ax.plot([0.0], [3.0], color="black", marker="o", ms=5, ls="none", label="Gaussian ($\\gamma$ 0, $\\beta$ 3)")
    offsets = {("arsenic", 100.0, 0): (8, -12), ("arsenic", 100.0, 45): (-14, 10),
               ("boron", 40.0, 0): (8, -4), ("boron", 40.0, 45): (8, 2)}
    symbol = {"arsenic": "As", "boron": "B"}
    for key, a in sorted(ASHWORTH_ANCHORS.items()):
        sp, e, tilt = key
        ax.plot([a["gamma"]], [a["beta"]], color=BLUE, **DATA_MARKER, ms=6, label="_anchor")
        ax.annotate(f"{symbol[sp]} {e:.0f} keV {tilt}°", (a["gamma"], a["beta"]), xytext=offsets[key],
                    textcoords="offset points", fontsize=7.5, color=BLUE)
    ax.plot([], [], color=BLUE, **DATA_MARKER, label="Ashworth anchors (printed moments)")
    for name, (g, b) in {"I": (1.0, 2.6), "VI": (-1.24, 5.85), "IV": (0.0, 5.6), "outside": (-1.05, 1.5)}.items():
        ax.text(g, b, name if name != "outside" else "no distribution", fontsize=9, color="#333333",
                ha="center", va="center")
    ax.set_xlim(-1.5, 1.5)
    ax.set_ylim(1.0, 6.6)
    ax.set_xlabel("Skewness $\\gamma$")
    ax.set_ylabel("Kurtosis $\\beta$")
    ax.grid(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), fontsize=7.5, ncol=2, handlelength=2.2)
    _panel(ax, "(a) Pearson type selected by ($\\gamma$, $\\beta$)")

    # (b) The two types added in I4, built by build_profile (D-8 vectors) against the Gaussian.
    dose, rp, drp = 1e14, 0.80, 0.05
    x = np.linspace(0.55, 1.10, 4001)
    cg = gaussian_profile(x, dose, rp, drp)
    c2, i2 = build_profile(x, dose, rp, drp, 0.0, 2.5)
    c5, i5 = build_profile(x, dose, rp, drp, 0.5, beta_type_iv_floor(0.5))
    bx.plot(x * 1e3, cg, color=GREY, ls="--", label="Gaussian, same $R_p$, $\\Delta R_p$")
    bx.plot(x * 1e3, c2, color=AMBER, label=f"{i2['model']}: $\\gamma$ 0, $\\beta$ 2.5")
    bx.plot(x * 1e3, c5, color=PURPLE, label=f"{i5['model']}: $\\gamma$ 0.5, $\\beta$ on the curve")
    bx.set_yscale("log")
    bx.set_ylim(1e15, 2e19)
    bx.set_xlabel("Depth (nm)")
    bx.set_ylabel("Concentration (cm$^{-3}$)")
    bx.legend(loc="upper right", fontsize=7.5)
    _panel(bx, f"(b) Types II and V built, $R_p$ {rp * 1e3:.0f} nm")
    _finish(fig, "Pearson classification plane with the Type II and Type V regions",
            "Source: Ashworth, Oven and Mundin 1990 (criteria, eqs 10, 13, 16; anchor moments from its figure "
            "captions). Type II and V moments: own-construction vectors (D-8). Computed by profiles.py, "
            "range_tables.py.")
    _save(fig, "fig02_pearson_plane.png")


def fig03_pearson_anchors():
    dose = 1e15
    order = [("arsenic", 100.0, 45), ("arsenic", 100.0, 0), ("boron", 40.0, 45), ("boron", 40.0, 0)]
    fig, axes = plt.subplots(2, 2, figsize=TALL)
    for ax, key in zip(axes.flat, order):
        a = ASHWORTH_ANCHORS[key]
        x = np.linspace(0.0, 0.20 if key[0] == "arsenic" else 0.40, 4001)
        cg = gaussian_profile(x, dose, a["Rp_um"], a["dRp_um"])
        cp, info = build_profile(x, dose, a["Rp_um"], a["dRp_um"], a["gamma"], a["beta"])
        ax.plot(x * 1e3, cp, color=BLUE, label=info["model"])
        ax.plot(x * 1e3, cg, color=GREY, ls="--", label="gaussian")
        ax.set_yscale("log")
        ax.set_xlim(0, x[-1] * 1e3)
        ax.set_ylim(1e15, 3e20)
        ax.set_xlabel("Depth (nm)")
        ax.set_ylabel("Concentration (cm$^{-3}$)")
        ax.legend(loc="upper right")
        _panel(ax, f"{key[0]} {key[1]:.0f} keV, {key[2]}° tilt: $\\gamma$ {a['gamma']:+.3f}, "
                   f"$\\beta$ {a['beta']:.3f}")
    _finish(fig, "Each Ashworth anchor built through the Pearson type its moments select",
            "Source: Ashworth, Oven and Mundin 1990 (four moments per anchor, figure captions). Dose 1e15 cm$^{-2}$. "
            "Computed by profiles.py, range_tables.py.")
    _save(fig, "fig03_pearson_anchors.png")


def fig04_three_moment_paths():
    dose = 1e15
    fig, (ax, bx) = plt.subplots(1, 2, figsize=WIDE)
    x = np.linspace(0.0, 0.45, 4001)
    rp, drp, g, _ = gibbons_moments("boron", 40.0)
    cj, _ = build_implant_profile_joined(x, "boron", 40.0, dose)
    ce, _ = build_implant_profile_edgeworth(x, "boron", 40.0, dose)
    ax.plot(x * 1e3, cj, color=BLUE, label="joined half-Gaussian")
    ax.plot(x * 1e3, ce, color=RED, label="Edgeworth")
    ax.plot(x * 1e3, gaussian_profile(x, dose, rp, drp), color=GREY, ls="--", label="gaussian (two moments)")
    ax.set_yscale("log")
    ax.set_xlim(0, 450)
    ax.set_ylim(1e16, 5e20)
    ax.set_xlabel("Depth (nm)")
    ax.set_ylabel("Concentration (cm$^{-3}$)")
    ax.legend(loc="upper right")
    _panel(ax, f"(a) Boron 40 keV, $\\gamma$ = {g:+.3f}: both constructions apply")

    xd = np.linspace(0.0, 0.75, 4001)
    for e_kev, color in ((90.0, BLUE), (100.0, TEAL)):
        c, info = build_implant_profile_edgeworth(xd, "boron", e_kev, dose)
        bx.plot(xd * 1e3, c, color=color, label=f"Edgeworth, {e_kev:.0f} keV, $\\gamma$ = {info['gamma']:+.2f}")
    refused = []
    for e_kev in (200.0,):
        g_r = gibbons_moments("boron", e_kev)[2]
        try:
            build_implant_profile_edgeworth(xd, "boron", e_kev, dose)
        except ValueError:
            refused.append(f"{e_kev:.0f} keV ($\\gamma$ = {g_r:+.2f}): refused, |$\\gamma$| > "
                           f"{Edgeworth.VALID_GAMMA:.2f}")
    bx.set_yscale("log")
    bx.set_xlim(0, 750)
    bx.set_ylim(1e16, 3e20)
    bx.set_xlabel("Depth (nm)")
    bx.set_ylabel("Concentration (cm$^{-3}$)")
    bx.legend(loc="lower right", title="\n".join(refused) if refused else None, title_fontsize=8)
    _panel(bx, "(b) Past the joined limit only the Edgeworth form remains")
    _finish(fig, "Skewed boron profiles from three Gibbons moments, and where each construction stops",
            "Source: Gibbons, Johnson and Mylroie, Projected Range Statistics (moments; section 4.3 constructions, "
            "eqs 4.7-4.11). Computed by profiles.py, range_tables.py.")
    _save(fig, "fig04_three_moment_paths.png")


def fig05_trim_measurements():
    fig, (ax, bx) = plt.subplots(1, 2, figsize=WIDE)
    colors = {"boron": BLUE, "phosphorus": RED, "arsenic": TEAL}
    for sp, color in colors.items():
        band = sorted(e for (s, e) in TRIM_RUNS if s == sp and e <= LOW_ENERGY_KEV)
        t = TABLE_8_1_NM[sp]
        es = np.array(sorted(t)[:4], dtype=float)
        for idx, key, ls, what in ((0, "Rp_um", "-", "range"), (1, "dRp_um", "--", "straggle")):
            fit = np.polyfit(np.log(es), np.log([t[int(e)][idx] for e in es]), 1)
            ratio = [np.exp(np.polyval(fit, np.log(e))) * 1e-3 / TRIM_RUNS[(sp, e)][key] for e in band]
            ax.plot(band, ratio, ls, color=color, marker="o", ms=4, label=f"{sp} {what}")
    ax.axhline(1.0, color="black", lw=0.9)
    ax.set_xscale("log")
    ax.set_xlim(0.4, 12)
    ax.set_ylim(0.25, 2.4)
    ax.set_yticks([0.3, 0.5, 0.7, 1.0, 1.5, 2.0])
    ax.set_yticklabels(["0.3", "0.5", "0.7", "1.0", "1.5", "2.0"])
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_xlabel("Energy (keV)")
    ax.set_ylabel("Table 8.1 extrapolated / TRIM measured")
    ax.legend(loc="upper left", fontsize=7.5, ncol=2)
    _panel(ax, "(a) Table 8.1 run below its 10 keV floor")

    gg = np.linspace(-1.0, 1.0, 400)
    bx.plot(gg, [gibbons_beta(g) for g in gg], color=BLUE, label="Gibbons universal kurtosis (Ryssel eq 11)")
    bx.plot(gg, [beta_type_iv_floor(g) for g in gg], color=GREY, ls="--", label="Type IV floor")
    meas = {k: v for k, v in TRIM_RUNS.items() if "beta" in v}
    for k, v in sorted(meas.items()):
        bx.plot([v["gamma"]], [v["beta"]], color=BLUE, **DATA_MARKER, ms=6, label="_m")
        bx.annotate(f"{k[0]} {k[1]:g} keV: eq 11 {gibbons_beta(v['gamma']) / v['beta'] - 1.0:+.1%}",
                    (v["gamma"], v["beta"]), xytext=(6, -12), textcoords="offset points", fontsize=8,
                    color="#333333")
    bx.plot([], [], color=BLUE, **DATA_MARKER, label="TRIM measured kurtosis")
    bx.set_xlim(-1.0, 1.0)
    bx.set_ylim(2.4, 4.6)
    bx.set_xlabel("Skewness $\\gamma$")
    bx.set_ylabel("Kurtosis $\\beta$")
    bx.legend(loc="upper center", fontsize=8)
    _panel(bx, "(b) The one estimated moment against measurement")
    _finish(fig, "Local TRIM runs: below 10 keV and the fourth moment",
            "Source: local SRIM-2008 TRIM runs (conditions in range_tables.py); ICF Table 8.1 (log-log fit to its "
            "four lowest entries); Gibbons eq via Ryssel eq 11. Computed by range_tables.py, profiles.py.")
    _save(fig, "fig05_trim_measurements.png")


# ---------------------------------------------------------------- 2 masking and the second dimension
def fig06_masking():
    fig, (ax, bx) = plt.subplots(1, 2, figsize=WIDE)
    q, cb = 2e15, 1e16
    rp50, drp50 = range_statistics("arsenic", 50.0)
    rp80, drp80 = range_statistics("arsenic", 80.0)
    m = m_multiple(q, drp50, cb)
    xm = mask_thickness_um(q, rp50, drp50, cb)
    qp80 = transmitted_dose_cm2(q, xm, rp80, drp80)
    qp50 = transmitted_dose_cm2(q, xm, rp50, drp50)
    x = np.linspace(0.0, 0.25, 2501)
    ax.axvspan(0, xm * 1e3, color="#eeeeee", zorder=0)
    ax.plot(x * 1e3, gaussian_profile(x, q, rp50, drp50), color=BLUE,
            label=f"As 50 keV: {_e(qp50)} cm$^{{-2}}$ past the mask")
    ax.plot(x * 1e3, gaussian_profile(x, q, rp80, drp80), color=RED,
            label=f"As 80 keV: {_e(qp80)} cm$^{{-2}}$ past the mask")
    ax.axvline(xm * 1e3, color="black", lw=1.0, ls="--",
               label=f"mask $x_m$ = $R_p$ + {m:.2f} $\\Delta R_p$ = {xm * 1e3:.0f} nm")
    ax.axhline(cb, color=GREY, lw=1.0, ls=":", label="channel doping 1e16 cm$^{-3}$")
    ax.set_yscale("log")
    ax.set_xlim(0, 250)
    ax.set_ylim(1e14, 1e23)
    ax.set_xlabel("Depth from the mask surface (nm)")
    ax.set_ylabel("Concentration (cm$^{-3}$)")
    ax.legend(loc="upper right", fontsize=8)
    _panel(ax, "(a) Gate mask thickness from eq 8.16, dose through it from eq 8.19")

    sp, energy = "phosphorus", 50.0
    rp, drp = range_statistics(sp, energy)
    y = np.linspace(0.0, 0.20, 401)
    xl = np.linspace(-0.12, 0.08, 401)
    lat = lateral_parameter("gibbons1975", sp, energy)
    c2d, info = masked_implant_2d(xl, gaussian_profile(y, 1e15, rp, drp), source="gibbons1975", **lat)
    rel = c2d / c2d.max()
    bx.axvspan(xl[0] * 1e3, 0.0, color="#eeeeee", zorder=0)
    levels = [1e-3, 1e-2, 1e-1, 0.5]
    cs = bx.contour(xl * 1e3, y * 1e3, rel, levels=levels, colors=[GREY, TEAL, RED, BLUE], linewidths=1.6)
    bx.clabel(cs, fmt={lv: f"{lv:g}" for lv in levels}, fontsize=7.5)
    bx.axhline(rp * 1e3, color="black", lw=0.8, ls=":")
    bx.invert_yaxis()
    bx.set_xlabel("Lateral position x (nm), mask on x < 0")
    bx.set_ylabel("Depth y (nm)")
    bx.text(-110, 190, "mask", fontsize=9, color="#333333")
    _panel(bx, f"(b) P {energy:.0f} keV at an opaque edge, C / C$_{{peak}}$, "
               f"$\\sigma_x$ {info['sigma_x_um'] * 1e3:.1f} nm")
    _finish(fig, "Masking an implant: through a polysilicon gate (1D) and around a mask edge (2D)",
            "Source: ICF eqs 8.15-8.21 and Table 8.1; lateral straggle gibbons1975 (dR_perp / sqrt 2, D-5), "
            "Furukawa 1972 erfc model. Computed by masking.py, lateral.py, range_tables.py.")
    _save(fig, "fig06_masking.png")


def fig07_lateral_sources():
    sp, energy = "phosphorus", 50.0
    fig, (ax, bx) = plt.subplots(1, 2, figsize=WIDE)
    x = np.linspace(-0.12, 0.0, 601)
    sets = [("gibbons1975", lateral_parameter("gibbons1975", sp, energy), BLUE, "-"),
            ("furukawa1972", lateral_parameter("furukawa1972", sp, energy), RED, "--"),
            ("hobler1987, z/Rp = 1", lateral_parameter("hobler1987", sp, energy, z_over_rp=1.0), TEAL, "--")]
    for label, kw, color, ls in sets:
        source = label.split(",")[0]
        f, info = lateral_factor(x, source=source, **kw)
        ax.plot(x * 1e3, f, color=color, ls=ls,
                label=f"{label}: $\\sigma_x$ {info['sigma_x_um'] * 1e3:.1f} nm ({info['status']})")
    ax.set_yscale("log")
    ax.set_xlim(-120, 0)
    ax.set_ylim(1e-3, 0.6)
    ax.set_xlabel("Distance under the mask (nm)")
    ax.set_ylabel("Lateral factor C / C$_{1D}$")
    ax.legend(loc="upper left", fontsize=7.8)
    _panel(ax, "(a) Lateral cut at any depth, single edge (eq 1)")

    z = np.linspace(0.1, 3.0, 291)
    hob = []
    for zz in z:
        try:
            hob.append(hobler_sigma_x_um(sp, energy, zz) * 1e3)
        except ValueError:          # refused (sigma <= 0 or outside the fit): not plotted
            hob.append(np.nan)
    bx.plot(z, hob, color=TEAL, ls="--", label="hobler1987 $\\sigma_x$(z) (second-hand, cross-check)")
    for source, color, ls in (("gibbons1975", BLUE, "-"), ("furukawa1972", RED, "--")):
        s, _ = resolve_sigma_x(source=source, **lateral_parameter(source, sp, energy))
        bx.plot([z[0], z[-1]], [s * 1e3, s * 1e3], color=color, ls=ls, label=f"{source} (depth-independent)")
    bx.set_xlim(0, 3.0)
    bx.set_ylim(0, 30)
    bx.set_xlabel("Depth / projected range z/R$_p$")
    bx.set_ylabel("Cartesian lateral sigma $\\sigma_x$ (nm)")
    bx.legend(loc="lower center", fontsize=8)
    _panel(bx, "(b) The lateral sigma each source supplies")
    _finish(fig, "Lateral straggle sources for phosphorus at 50 keV",
            "Sources: gibbons1975 sheets (dR_perp, default, D-5); furukawa1972 Table I(a) (linear interpolation); "
            "hobler1987 eq 10 (coefficients second-hand, C-41). Computed by lateral.py.")
    _save(fig, "fig07_lateral_sources.png")


# ---------------------------------------------------------------- 3 damage
def fig08_damage():
    fig, (ax, bx) = plt.subplots(1, 2, figsize=WIDE)
    nsn = {"boron": NSN_P_100KEV_GIBBONS / 25.0, "phosphorus": NSN_P_100KEV_GIBBONS,
           "arsenic": NSN_AS_100KEV_GIBBONS}
    order = ["boron", "phosphorus", "arsenic"]
    used = 5e13
    thr = [amorphization_dose_cm2(nsn[sp]) for sp in order]
    ax.bar(range(3), thr, color=[BLUE, RED, TEAL], width=0.55, label="amorphization dose, eq 8.34")
    ax.axhline(used, color="black", ls="--", lw=1.1, label="section 8.9 example, 5e13 cm$^{-2}$")
    for k, t in enumerate(thr):
        ax.annotate(_e(t), (k, t), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=8)
    ax.set_yscale("log")
    ax.set_ylim(8e12, 2e16)
    ax.set_xticks(range(3))
    ax.set_xticklabels(order)
    ax.set_ylabel("Dose (cm$^{-2}$)")
    ax.legend(loc="upper right", fontsize=8)
    _panel(ax, "(a) Amorphization threshold at 100 keV")

    rows = []
    for sp, color in zip(order, (BLUE, RED, TEAL)):
        for k, e_kev in enumerate((10.0, 100.0, 200.0)):
            rp_um, _ = range_statistics(sp, e_kev)
            rows.append((sp, e_kev, stopping_time_s(sp, e_kev, rp_um * 1e3), color))
    for i, (sp, e_kev, t, color) in enumerate(rows):
        bx.plot([t], [i], color=color, marker="o", ls="none", label=sp if e_kev == 10.0 else "_s")
    bx.axvspan(1.0, 1e3, color="#eeeeee", zorder=0)
    bx.text(30.0, 8.6, "anneal", ha="center", fontsize=8.5, color="#333333")
    bx.axvline(1e-11, color=GREY, ls=":", lw=1.2)
    bx.text(1.5e-11, 8.6, "cascade recombination", fontsize=8.5, color="#333333")
    bx.set_xscale("log")
    bx.set_xlim(1e-14, 1e4)
    bx.set_ylim(-0.8, 9.4)
    bx.set_yticks(range(len(rows)))
    bx.set_yticklabels([f"{e:.0f} keV" for _, e, _, _ in rows], fontsize=8)
    bx.set_xlabel("Time (s)")
    bx.legend(loc="center right", fontsize=8)
    _panel(bx, "(b) Stopping time, eq 8.33, against later timescales")
    _finish(fig, "Implant damage: when a layer amorphizes, and how fast damage forms",
            "Source: ICF eqs 8.33-8.34, section 8.8 timescales; nuclear stopping from the Gibbons sheets at 100 keV "
            "(boron 1/25 of phosphorus, order stated); ranges ICF Table 8.1. Computed by damage.py.")
    _save(fig, "fig08_damage.png")


# ---------------------------------------------------------------- 4 diffusion
SET_STYLE = {"icf": (BLUE, "-"), "fair1981": (RED, "--"), "fahey1989_suprem": (TEAL, "--"),
             "haddara2000": (AMBER, "--")}


def fig09_diffusivity_sets():
    fig, axes = plt.subplots(2, 2, figsize=TALL, sharex=True)
    t = np.linspace(800.0, 1200.0, 161)
    for ax, sp in zip(axes.flat, ("boron", "phosphorus", "arsenic", "antimony")):
        for name, s in DIFFUSIVITY_SETS.items():
            if sp not in s.components:
                continue
            lo, hi = s.temp_range_c.get(sp, (t[0], t[-1]))
            tt = t[(t >= lo) & (t <= hi)]
            color, ls = SET_STYLE[name]
            ax.plot(tt, [intrinsic_diffusivity(sp, tc, set=name) for tc in tt], color=color, ls=ls,
                    label=name + (f" ({lo:.0f}-{hi:.0f} °C only)" if sp in s.temp_range_c else ""))
        ax.set_yscale("log")
        ax.set_xlim(800, 1200)
        ax.set_ylim(1e-19, 1e-11)
        ax.set_ylabel("Intrinsic D (cm$^2$/s)")
        ax.legend(loc="lower right", fontsize=8)
        _panel(ax, sp)
    for ax in axes[1]:
        ax.set_xlabel("Temperature (°C)")
    _finish(fig, "Intrinsic diffusivity from the four named sets, never mixed",
            "Sources: icf = ICF Table 7.3 (default); fair1981 = Fair 1981 Tables 7.2-7.3; fahey1989_suprem = Fahey "
            "et al. 1989 Table IV; haddara2000 = Haddara et al. 2000 eq 4 (boron). Eq 7.45, constants mode exact. "
            "Computed by diffusivity.py.")
    _save(fig, "fig09_diffusivity_sets.png")


def fig10_predep_drivein():
    cs_ss, d950, t_pre = 2.5e20, 4.2e-15, 5.5
    cs_irvin, cb, dt_di = 4e17, 1e15, 3.7e-9
    q = cs_irvin * math.sqrt(math.pi * dt_di)
    xj = junction_depth_um(dt_di, cs_irvin, cb)
    dt_pre = predep_dt_cm2(q, cs_ss)
    fig, (ax, bx) = plt.subplots(1, 2, figsize=WIDE)
    xa = np.linspace(0.0, 0.02, 801)
    ax.plot(xa * 1e3, erfc_predep_profile(xa, cs_ss, d950 * t_pre), color=BLUE,
            label=f"erfc, $C_s$ 2.5e20, Dt {_e(d950 * t_pre)} cm$^2$")
    ax.set_yscale("log")
    ax.set_xlim(0, 20)
    ax.set_ylim(1e16, 5e20)
    ax.set_xlabel("Depth (nm)")
    ax.set_ylabel("Concentration (cm$^{-3}$)")
    ax.legend(loc="upper right", fontsize=8, title=f"dose {_e(q, 3)} cm$^{{-2}}$; Dt for it {_e(dt_pre)} cm$^2$",
              title_fontsize=8)
    _panel(ax, "(a) Predeposition, 950 °C for 5.5 s (eq 7.26)")
    xb = np.linspace(0.0, 4.0, 2001)
    bx.plot(xb, gaussian_drivein_profile(xb, q, dt_di), color=BLUE, label="Gaussian drive-in, Dt 3.7e-9 cm$^2$")
    bx.axhline(cb, color=GREY, ls=":", lw=1.0, label="substrate 1e15 cm$^{-3}$")
    bx.plot([xj], [cb], color="black", marker="o", ls="none", label=f"junction $x_j$ = {xj:.2f} µm")
    bx.set_yscale("log")
    bx.set_xlim(0, 4.0)
    bx.set_ylim(1e14, 1e18)
    bx.set_xlabel("Depth (µm)")
    bx.set_ylabel("Concentration (cm$^{-3}$)")
    bx.legend(loc="upper right", fontsize=8)
    _panel(bx, "(b) Drive-in, 6.8 h at 1100 °C (eq 7.27)")
    _finish(fig, "Predeposition and drive-in of a CMOS well",
            "Source: ICF well-design worked example, eqs 7.26-7.27. Computed by predep.py.")
    _save(fig, "fig10_predep_drivein.png")


def fig11_extrinsic():
    fig, (ax, bx) = plt.subplots(1, 2, figsize=WIDE)
    xf = np.linspace(0.0, 0.5, 501)
    box = np.where(xf <= 0.1, 2e20, 0.0)
    ax.plot(xf * 1e3, box, color=GREY, ls=":", lw=1.2, label="initial box")
    for (name, field, scale), color, ls in zip((("with the field", True, 1.0), ("no field", False, 1.0),
                                                ("no field, 2 x D", False, 2.0)), (BLUE, RED, TEAL),
                                               ("-", "-", "--")):
        dfun = concentration_dependent_d("phosphorus", 1000.0, NI_1000C, field=field, scale=scale)
        c, _ = diffuse_variable(xf, box, dfun, 900.0)
        ax.plot(xf * 1e3, c, color=color, ls=ls, label=name)
    ax.axhline(NI_1000C, color=GREY, ls="--", lw=0.9, label="$n_i$(1000 °C) 7.14e18")
    ax.set_yscale("log")
    ax.set_xlim(0, 450)
    ax.set_ylim(1e17, 5e20)
    ax.set_xlabel("Depth (nm)")
    ax.set_ylabel("Concentration (cm$^{-3}$)")
    ax.legend(loc="upper right", fontsize=8)
    _panel(ax, "(a) Phosphorus box, 15 min at 1000 °C (eqs 7.40-7.42)")
    cs, ds, tc = 1e20, 2.5e-13, 900.0
    xg = np.linspace(0.0, 0.9, 451)
    for k, color, label in zip((0, 1, 2), (TEAL, RED, BLUE),
                               ("D constant", "D $\\propto$ n/n$_i$", "D $\\propto$ (n/n$_i$)$^2$")):
        dfun = (lambda kk: lambda c: ds * (np.maximum(np.asarray(c, float), NI_1000C) / cs) ** kk)(k)
        c, _ = diffuse_variable(xg, np.zeros_like(xg), dfun, tc, surface_c_cm3=cs)
        bx.plot(xg * 1e3, c, color=color, label=label)
    bx.set_yscale("log")
    bx.set_xlim(0, 600)
    bx.set_ylim(1e17, 1e21)
    bx.set_xlabel("Depth (nm)")
    bx.set_ylabel("Concentration (cm$^{-3}$)")
    bx.legend(loc="upper right", fontsize=8)
    _panel(bx, "(b) Constant surface source, profile shape against D(C)")
    _finish(fig, "Extrinsic diffusion at 1000 °C: field enhancement and concentration-dependent D",
            "Source: ICF eqs 7.40-7.44, figures 7.18-7.19 conditions; diffusivity set icf; D scale and time in (b) "
            "are stated stand-ins. Computed by extrinsic.py.")
    _save(fig, "fig11_extrinsic.png")


STARTUP_STYLE = {"none": (RED, "-", "none (plain Crank-Nicolson)"),
                 "rannacher2": (AMBER, "--", "rannacher2 (2 backward-Euler half-steps)"),
                 "giles4": (BLUE, "-", "giles4 (4 half-steps, default)")}


def fig12_solver_startup():
    d = 1.0 * D_UM2_PER_S_IN_CM2_S
    grid = Grid.from_faces(f8_faces_um())
    c0 = f8_box(grid.centres_um)
    exact4 = semi_discrete_exact(grid.faces_um, c0, d, F8_T)
    fig, (ax, bx, cx) = plt.subplots(1, 3, figsize=(11.0, 4.0))
    xc = grid.centres_um
    ax.plot(xc, exact4, color=GREY, lw=3.0, alpha=0.6, label="exact semi-discrete")
    for startup, (color, ls, label) in STARTUP_STYLE.items():
        c, _ = diffuse_fvm(grid, c0, d, F8_T, 4, startup=startup)
        ax.plot(xc, c, color=color, ls=ls, marker=".", ms=3, label=startup)
    ax.set_xlim(-0.08, 0.08)
    ax.set_xticks([-0.08, -0.04, 0.0, 0.04, 0.08])
    ax.set_xlabel("Position (arb.)")
    ax.set_ylabel("C / C$_0$")
    ax.legend(loc="upper right", fontsize=7.5)
    _panel(ax, "(a) After 4 steps")

    dt = F8_T / 4.0
    ks = np.arange(2, 41)
    for startup, (color, ls, label) in STARTUP_STYLE.items():
        mins = [min(0.0, diffuse_fvm(grid, c0, d, k * dt, int(k), startup=startup)[0].min()) for k in ks]
        bx.plot(ks, mins, color=color, ls=ls, label=startup)
    bx.axhline(0.0, color="black", lw=0.8)
    bx.set_xlabel("Steps taken (fixed $\\Delta t$ = T/4)")
    bx.set_ylabel("Most negative C / C$_0$ (0 if none)")
    bx.legend(loc="lower right", fontsize=7.5)
    _panel(bx, "(b) Negative values")

    ns = np.array([4, 8, 16, 32, 64, 128, 256, 512, 1024])
    for startup, (color, ls, label) in STARTUP_STYLE.items():
        err = [np.abs(diffuse_fvm(grid, c0, d, F8_T, int(n), startup=startup)[0] - exact4).max() for n in ns]
        cx.plot(ns, err, color=color, ls=ls, marker="o", ms=3.5, label=label)
    ref = 2e-3 * (ns / 16.0) ** -2.0
    cx.plot(ns, ref, color="black", lw=0.8, ls=":", label="slope -2")
    cx.set_xscale("log")
    cx.set_yscale("log")
    cx.set_xlabel("Steps n over T")
    cx.set_ylabel("Max-norm error")
    cx.legend(loc="upper right", fontsize=7)
    _panel(cx, "(c) Time error against n")
    _finish(fig, "Finite-volume solver start-up on a sharp box: plain Crank-Nicolson rings, backward-Euler damps",
            "Problem: Vol I ch03 Fig F8 prototype (graded grid, 78 cells, D = 1, T = 0.001; tests/fvm_reference.py). "
            "Start-ups: rannacher1984 (2), giles2006 (4, default, C-32). Computed by solvers/fvm.py.")
    _save(fig, "fig12_solver_startup.png")


# ---------------------------------------------------------------- 5 transient enhanced diffusion
def fig13_ted_closed_forms():
    t = np.linspace(650.0, 1050.0, 161)
    rp_um, _ = range_statistics("phosphorus", 100.0)
    rp_cm = rp_um * 1e-4
    fig, (ax, bx) = plt.subplots(1, 2, figsize=WIDE)
    ax.plot(t, [supersaturation(tc) for tc in t], color=BLUE, label="icf: eq 8.43, 1.22e-2 exp(1.19 eV/kT)")
    stolk = _read_csv("stolk1997_supersaturation.csv")
    for row in stolk:
        tc, lo, hi = float(row["temp_c"]), float(row["s_low"]), float(row["s_high"])
        if row["kind"] == "model":
            ax.plot([tc], [lo], color=RED, **DATA_MARKER, ms=7, label="_stolk")
        else:
            ax.plot([tc, tc], [lo, hi], color=RED, lw=5, alpha=0.45, solid_capstyle="butt", label="_stolk_band")
    ax.plot([], [], color=RED, **DATA_MARKER, label="Stolk et al. 1997 model, printed (not evaluated)")
    ax.plot([], [], color=RED, lw=5, alpha=0.45, label="Stolk et al. 1997 experiments, 1000 °C range")
    ax.set_yscale("log")
    ax.set_xlim(650, 1050)
    ax.set_xlabel("Temperature (°C)")
    ax.set_ylabel("Supersaturation $C_I / C_I^*$")
    ax.legend(loc="upper right", fontsize=7.8)
    refused = "stolk1997_E311" in TED_SETS and TED_SETS["stolk1997_E311"].s_prefactor is None
    _panel(ax, "(a) Steady-state supersaturation" + (" (set stolk1997_E311 refused)" if refused else ""))
    bx.plot(t, [tau_enhanced_s(tc, rp_cm, 5e13) for tc in t], color=BLUE,
            label="icf: eq 8.47, 3.08e-15 exp(3.57 eV/kT) s")
    for tc in (800.0, 1000.0):
        tv = tau_enhanced_s(tc, rp_cm, 5e13)
        bx.plot([tc], [tv], color=BLUE, marker="o", ls="none", label="_pt")
        bx.annotate(f"{tv:.3g} s", (tc, tv), xytext=(6, 4), textcoords="offset points", fontsize=8)
    bx.set_yscale("log")
    bx.set_xlim(650, 1050)
    bx.set_xlabel("Temperature (°C)")
    bx.set_ylabel("Transient duration $\\tau$ (s)")
    bx.legend(loc="upper right", fontsize=8)
    _panel(bx, "(b) Duration, P 100 keV at 5e13 cm$^{-2}$")
    _finish(fig, "TED closed forms of ICF section 8.9, with Stolk's printed numbers as a comparison",
            "Model: TED set icf (default, C-29), ICF eqs 8.43 and 8.47. Points: stolk1997 p.6047 and its experiments, "
            "as recorded in scripts/data/stolk1997_supersaturation.csv. Computed by ted.py.")
    _save(fig, "fig13_ted_closed_forms.png")


def fig14_ted_inversion():
    x = np.linspace(0.0, 0.4, 801)
    c0, _ = build_implant_profile(x, "boron", 10.0, 5e13)
    rp_cm = range_statistics("boron", 10.0)[0] * 1e-4
    c_hot, ih = anneal_with_ted(x, c0, "boron", 1000.0, 10.0, rp_cm, 5e13)
    c_cold, ic = anneal_with_ted(x, c0, "boron", 800.0, 120.0, rp_cm, 5e13)
    fig, ax = plt.subplots()
    ax.plot(x * 1e3, c0, color=GREY, ls=":", label="as implanted: B 10 keV, 5e13 cm$^{-2}$")
    ax.plot(x * 1e3, c_hot, color=RED,
            label=f"1000 °C, 10 s: total Dt {_e(ih['dt_enhanced_cm2'] + ih['dt_normal_cm2'], 3)} cm$^2$")
    ax.plot(x * 1e3, c_cold, color=BLUE,
            label=f"800 °C, 120 s: total Dt {_e(ic['dt_enhanced_cm2'] + ic['dt_normal_cm2'], 3)} cm$^2$")
    for c, color in ((c_hot, RED), (c_cold, BLUE)):
        ax.plot([_cross(x, c, 1e17) * 1e3], [1e17], color=color, marker="o", ls="none", label="_x17")
    ax.axhline(1e17, color=GREY, lw=0.8, ls="--")
    ax.set_yscale("log")
    ax.set_xlim(0, 400)
    ax.set_ylim(1e16, 1e19)
    ax.set_xlabel("Depth (nm)")
    ax.set_ylabel("Concentration (cm$^{-3}$)")
    ax.legend(loc="upper right", fontsize=8.5)
    _finish(fig, "TED temperature inversion: the colder anneal moves boron further",
            "Source: ICF figure 8.35 claims, figure 8.47 box model; implant is the repository's stated stand-in. "
            "Sets: diffusivity icf, TED icf. Computed by ted_anneal.py.")
    _save(fig, "fig14_ted_inversion.png")


# ---------------------------------------------------------------- 6 segregation
def fig15_segregation():
    fig, (ax, bx) = plt.subplots(1, 2, figsize=WIDE)
    xf = np.linspace(0.0, 0.30, 601)
    flat = np.full_like(xf, 1e18)
    ax.plot(xf * 1e3, flat / 1e18, color=GREY, ls=":", label="initial, uniform 1e18 cm$^{-3}$")
    for sp, color in (("phosphorus", BLUE), ("boron", RED)):
        cc, _ = diffuse_with_moving_interface(xf, flat, intrinsic_diffusivity(sp, 1000.0), 1800.0, sp, 1e-6,
                                              growth_rate_um_min=0.0069, t_ox0_um=0.2)
        ax.plot(xf * 1e3, cc / 1e18, color=color, label=f"{sp}, m = {SEGREGATION_M[sp]:g}")
    ax.set_xlim(0, 300)
    ax.set_ylim(0, 2.1)
    ax.set_xlabel("Depth from the interface (nm)")
    ax.set_ylabel("C / C$_{bulk}$")
    ax.legend(loc="upper right", fontsize=8)
    _panel(ax, "(a) 30 min wet oxidation at 1000 °C, advancing interface")
    xs = np.linspace(0.0, 1.0, 501)
    c0 = gaussian_profile(xs, 1e15, 0.10, 0.05)
    d_b = intrinsic_diffusivity("boron", 1000.0)
    hs = np.geomspace(1e-12, 1e-6, 13)
    lost = [100.0 * diffuse_with_segregation(xs, c0, d_b, 1800.0, "boron", h, t_ox_um=0.2)[1]["fraction_lost"]
            for h in hs]
    bx.plot(hs, lost, color=RED, marker="o", ms=4, label="boron, static interface")
    bx.set_xscale("log")
    bx.set_xlim(1e-12, 1e-6)
    bx.set_ylim(0, max(lost) * 1.25)
    bx.set_xlabel("Mass transport velocity h (cm/s)")
    bx.set_ylabel("Dose lost to the oxide (%)")
    bx.legend(loc="upper left", fontsize=8)
    _panel(bx, "(b) Sweep over the one unsourced parameter")
    _finish(fig, "Dopant segregation at a Si/SiO2 interface: pile-up, depletion and the h sweep",
            "Source: ICF eqs 7.47-7.50, figure 7.21 shape; h is a caller parameter (no source prints it); "
            "diffusivity set icf. Computed by segregation.py.")
    _save(fig, "fig15_segregation.png")


# ---------------------------------------------------------------- 7 electrical readout
def fig16_electrical_readout():
    fig, (ax, bx) = plt.subplots(1, 2, figsize=WIDE)
    n = np.geomspace(1e14, CT_VALID_MAX_CM3, 400)
    for who, color in (("phosphorus", BLUE), ("boron", RED)):
        r = mobility(who, n, model="caughey_thomas1967")
        ax.plot(n, r.mu_cm2Vs, color=color, label=f"caughey_thomas1967, {'electrons' if r.carrier == 'n' else 'holes'}")
    for who, color in (("phosphorus", BLUE), ("arsenic", TEAL), ("boron", RED)):
        r = mobility(who, n, model="masetti1983")
        ax.plot(n, r.mu_cm2Vs, color=color, ls="--", label=f"masetti1983, {r.row} row")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1e14, 1e20)
    ax.set_ylim(30, 2000)
    ax.set_xlabel("Doping (cm$^{-3}$)")
    ax.set_ylabel("Mobility (cm$^2$/V s)")
    ax.legend(loc="lower left", fontsize=7.8)
    _panel(ax, "(a) Low-field mobility against doping")

    cs, cb, dt = 4e17, 1e15, 3.7e-9
    q_well = cs * math.sqrt(math.pi * dt)
    xg = np.linspace(0.0, 6.0, 120001)
    c_well = gaussian_drivein_profile(xg, q_well, dt)
    xj = junction_depth_on_grid(xg, c_well, cb)
    rs = {m: sheet_resistance_ohm_sq(xg, c_well, cb, mobility_model("boron", m))
          for m in ("caughey_thomas1967", "masetti1983")}
    bx.fill_between(xg, cb, c_well, where=(c_well > cb), color="#e6eef7", zorder=0)
    bx.plot(xg, c_well, color=BLUE, label=f"boron well; $x_j$ = {xj:.2f} µm")
    bx.axhline(cb, color=GREY, ls=":", lw=1.0, label="background 1e15 cm$^{-3}$")
    for m, ls in (("caughey_thomas1967", "-"), ("masetti1983", "--")):
        bx.plot([], [], color="black", ls=ls, label=f"$R_s$ {rs[m]:.0f} ohm/sq with {m}")
    bx.set_yscale("log")
    bx.set_xlim(0, 6)
    bx.set_ylim(1e14, 1e18)
    bx.set_xlabel("Depth (µm)")
    bx.set_ylabel("Concentration (cm$^{-3}$)")
    bx.legend(loc="upper right", fontsize=8, title="ICF prints 900 ohm/sq", title_fontsize=8)
    _panel(bx, "(b) Sheet resistance of the well, eq 7.4")
    _finish(fig, "Electrical readout with the caughey_thomas1967 (default) and masetti1983 mobility models",
            "Sources: Caughey and Thomas 1967 eq 1, Table I (clamped at 1e20); Masetti et al. 1983 eqs 1, 4, Table I; "
            "ICF eqs 7.1-7.4, well-design example. Computed by electrical.py, predep.py.")
    _save(fig, "fig16_electrical_readout.png")


FIGURES = (fig01_implant_profiles, fig02_pearson_plane, fig03_pearson_anchors, fig04_three_moment_paths,
           fig05_trim_measurements, fig06_masking, fig07_lateral_sources, fig08_damage, fig09_diffusivity_sets,
           fig10_predep_drivein, fig11_extrinsic, fig12_solver_startup, fig13_ted_closed_forms,
           fig14_ted_inversion, fig15_segregation, fig16_electrical_readout)


def main(outdir=None, report=None):
    """Write every figure to outdir (default: docs/figures/); return the report lines, also written to `report` if given."""
    global OUT
    if outdir is not None:
        OUT = str(outdir)
    os.makedirs(OUT, exist_ok=True)
    REPORT.clear()
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        for fn in FIGURES:
            fn()
            print(f"saved {fn.__name__}", file=sys.stderr)
    ours = [w for w in caught if "implant_diffusion" in str(w.filename) or "make_figures" in str(w.filename)]
    if ours:   # a model warning (validity bound, placeholder) in a figure is a bug in the figure
        raise RuntimeError("figure code raised package warnings: " + "; ".join(str(w.message) for w in ours))
    print(f"figures written to {OUT}", file=sys.stderr)
    if report is not None:
        with open(report, "w", encoding="utf-8") as fh:
            fh.write("\n".join(REPORT) + "\n")
    return list(REPORT)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Regenerate every figure (V5).")
    ap.add_argument("--outdir", default=None, help="folder for the PNGs (default: docs/figures/)")
    ap.add_argument("--report", default=None, help="write the text report here")
    a = ap.parse_args()
    sys.stdout.write("\n".join(main(a.outdir, a.report)) + "\n")
