"""
figures/make_figures.py

Generates the project's figure set from the modules. Every curve is
computed by the physics modules. None is copied from a printed plot in the
book. Presentation follows journal form: a title above the axes and a
numbered caption below carrying the conditions, their source, and
the module that computed them.

Labels inside the axes are positioned by measurement rather than by
hand. The Placer class below renders each label, measures its bounding
box, and scores candidate positions against the plotted data, the
legend, and every label already placed, then keeps the best. Labels
therefore do not collide when a curve moves, and a leader line is
drawn only when the label lands away from what it describes.

Conditions per figure, with the same sourcing discipline as the code:
  1. Gaussian implants of Sb, As, P and B at 100 keV, 1e15 cm-2; all
     moments from Table 8.1 through range_tables.py. Ion masses are
     not annotated because no mass values are printed in the chapters.
  2. The Pearson classification plane from the Ashworth criteria, with
     the four anchor implants plotted where their moments place them.
  3. Gaussian against Pearson IV at the two type IV Ashworth anchors.
  4. The gate-masking example, both transmitted doses.
  5. The well design, predeposition and drive-in.
  6. Intrinsic diffusivities from Tables 7.2 and 7.3.
  7. Extrinsic diffusion at 1000 C, the one sourced ni temperature.
  8. The TED closed forms with their printed constants.
  9. The TED temperature inversion. The implant is the documented
     stand-in (boron, 10 keV, 5e13 cm-2).
 10. The two three-moment constructions of Gibbons section 4.3, and
     the skewness at which each one runs out.
 11. Local TRIM runs: the low-energy band against Table 8.1
     extrapolated into it, and eq 11 against the two measured
     kurtoses. Conditions per run are given in range_tables.py.
 12. Caughey and Thomas mobility against doping, and the well-design
     drive-in read out as sheet resistance and junction depth.
 13. Segregation at a growing oxide interface, and the h sweep that
     brackets the one unsourced parameter.
 14. The eq 8.34 amorphization threshold against the section 8.9
     implant, and the eq 8.33 timescale separation.

Output: PNG files in this folder (figures/). Run from a clean checkout as
python3 figures/make_figures.py [--outdir DIR] [--report FILE]. The report
is a text summary of what each figure plots (data extents and sums of every
curve, titles, captions and label strings, fixed axis limits), the V5
diff target; PNG pixels depend on the platform's font rasterizer and are
not compared (D-26). Needs matplotlib (pip install -e .[plot]).
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import textwrap

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter
from matplotlib.transforms import Bbox

_SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
if os.path.isdir(_SRC) and _SRC not in sys.path:   # run from a checkout without an install
    sys.path.insert(0, _SRC)

from implant_diffusion.damage import (
    NSN_AS_100KEV_GIBBONS,
    NSN_P_100KEV_GIBBONS,
    amorphization_dose_cm2,
    stopping_time_s,
)
from implant_diffusion.diffusivity import NI_1000C, TABLE_7_2, intrinsic_diffusivity
from implant_diffusion.electrical import (
    CAUGHEY_THOMAS,
    CT_VALID_MAX_CM3,
    caughey_thomas_mobility,
    constant_mobility,
    sheet_resistance_ohm_sq,
)

# electrical finds the junction on a grid; predep's same-named helper
# is the closed form. Both are wanted here, so one is aliased.
from implant_diffusion.electrical import junction_depth_um as junction_depth_on_grid
from implant_diffusion.extrinsic import concentration_dependent_d, diffuse_variable
from implant_diffusion.masking import m_multiple, mask_thickness_um, transmitted_dose_cm2
from implant_diffusion.predep import erfc_predep_profile, gaussian_drivein_profile, junction_depth_um, predep_dt_cm2
from implant_diffusion.profiles import Edgeworth, beta_type_iv_floor, build_profile, gaussian_profile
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
from implant_diffusion.ted import supersaturation, tau_enhanced_s
from implant_diffusion.ted_anneal import anneal_with_ted

# Output folder: this script's own folder (figures/), as the flat script
# wrote next to itself before I1; main(outdir=...) writes elsewhere.
OUT = os.path.dirname(os.path.abspath(__file__))
REPORT = []   # text lines filled by _save, one block per figure

K0, K1, K2, K3 = "0.05", "0.38", "0.58", "0.75"   # grayscale line family

# Start from matplotlib's own defaults so a machine's matplotlibrc cannot
# change the figures, and pin the bundled DejaVu Sans (D-26).
matplotlib.rcdefaults()
plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["DejaVu Sans"],
    "font.size": 10.0, "axes.labelsize": 10.5, "axes.linewidth": 0.9,
    "xtick.direction": "in", "ytick.direction": "in",
    "xtick.labelsize": 9.5, "ytick.labelsize": 9.5,
    "legend.frameon": False, "savefig.dpi": 200,
    "figure.constrained_layout.use": False,
})


def _sci(v, digits=1):
    """Render 2.1e13 as 2.1x10^13 in mathtext."""
    e = int(math.floor(math.log10(abs(v))))
    return f"{v / 10.0 ** e:.{digits}f}×10$^{{{e}}}$"


def _style(ax, xlab, ylab, logy=True):
    ax.set_xlabel(xlab)
    ax.set_ylabel(ylab)
    if logy:
        ax.set_yscale("log")
    ax.grid(True, which="major", color="0.86", lw=0.7)
    ax.set_axisbelow(True)


def _wrap(fig, text, fontsize, avail_px):
    """Wrap to the available width by measuring, so one sentence sets
    correctly on both a narrow and a wide figure."""
    raw = " ".join(text.split())
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    probe = fig.text(0.0, 0.0, raw, fontsize=fontsize)
    fig.canvas.draw()
    width = probe.get_window_extent(renderer).width
    probe.remove()
    if width <= avail_px:
        return raw
    n = max(24, int(len(raw) * avail_px / width))
    for _ in range(14):
        cand = textwrap.fill(raw, width=n)
        probe = fig.text(0.0, 0.0, cand, fontsize=fontsize)
        fig.canvas.draw()
        w = probe.get_window_extent(renderer).width
        probe.remove()
        if w <= avail_px:
            return cand
        n -= 3
    return textwrap.fill(raw, width=max(20, n))


def _caption(fig, title, caption, left=0.088, right=0.982,
             wspace=0.20):
    """Set a figure in journal form: title above the axes, numbered
    caption below carrying conditions and source.

    The caption is wrapped to width by measuring, then the axes are
    sized to clear both title and caption, so neither can push into
    the data."""
    fig.subplots_adjust(left=left, right=right, top=0.90, bottom=0.22,
                        wspace=wspace)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    box = fig.get_window_extent()
    avail = (right - left) * box.width

    cap = fig.text(left, 0.018, _wrap(fig, caption, 8.6, avail),
                   ha="left", va="bottom", fontsize=8.6, color="0.20",
                   linespacing=1.5)
    fig.canvas.draw()
    cap_top = cap.get_window_extent(renderer).y1 / box.height

    head = fig.text(0.5 * (left + right), 0.968, title, ha="center",
                    va="top", fontsize=12.5, color="0.04")
    fig.canvas.draw()
    head_bot = head.get_window_extent(renderer).y0 / box.height

    fig.subplots_adjust(top=min(0.935, head_bot - 0.026),
                        bottom=max(0.10, cap_top + 0.088))

    # Panel titles and tick labels live outside the axes box, so
    # subplots_adjust alone is not enough. Tighten the margins until the
    # full drawn extent of every axes, decorations included, clears both
    # the title and the caption.
    for _ in range(8):
        fig.canvas.draw()
        high = low = 0.0
        for ax in fig.axes:
            tight = ax.get_tightbbox(renderer)
            high = max(high, tight.y1 / box.height - (head_bot - 0.014))
            low = max(low, (cap_top + 0.014) - tight.y0 / box.height)
        if high <= 0.0 and low <= 0.0:
            break
        pars = fig.subplotpars
        fig.subplots_adjust(
            top=pars.top - max(0.0, high) - 0.004,
            bottom=pars.bottom + max(0.0, low) + 0.004)


def _densify(pts, step):
    """Fill spaces between consecutive display-space points so none
    exceeds one raster cell."""
    seg = np.diff(pts, axis=0)
    length = np.hypot(seg[:, 0], seg[:, 1])
    reps = np.maximum(1, np.ceil(length / step)).astype(int)
    reps = np.minimum(reps, 400)
    out = [pts[:-1].repeat(reps, axis=0)]
    frac = np.concatenate([np.arange(r) / r for r in reps])[:, None]
    out[0] = out[0] + frac * seg.repeat(reps, axis=0)
    out.append(pts[-1:])
    return np.vstack(out)


class Placer:
    """Place labels inside an axes by measuring, not by coordinates.

    Each candidate position is scored against the plotted data, the
    legend, and every label already placed. Lowest score wins, with a
    mild pull toward sitting near whatever the label describes.
    """

    GRID = 15

    CELL = 2.0

    def __init__(self, ax, pad=7.0):
        self.ax = ax
        self.fig = ax.figure
        self.pad = pad
        self.fig.canvas.draw()
        self.renderer = self.fig.canvas.get_renderer()
        self.taken = []
        leg = ax.get_legend()
        if leg is not None:
            self.taken.append(leg.get_window_extent(self.renderer))
        self.span = ax.get_window_extent()
        self.grid = self._occupancy()

    def _occupancy(self):
        """Rasterize the plotted data to a boolean grid, about two
        display pixels per cell.

        Sampling curves as points misses the gaps between samples and
        labels slip through. A raster has no such hole."""
        nx = int(math.ceil(self.span.width / self.CELL)) + 1
        ny = int(math.ceil(self.span.height / self.CELL)) + 1
        grid = np.zeros((ny, nx), dtype=bool)
        for ln in self.ax.get_lines():
            if ln.get_gid() == "placer-leader":
                continue
            xd = np.asarray(ln.get_xdata(), dtype=float)
            yd = np.asarray(ln.get_ydata(), dtype=float)
            if xd.size == 0:
                continue
            pts = self.ax.transData.transform(
                np.column_stack([xd, yd]))
            pts = pts[np.isfinite(pts).all(axis=1)]
            if pts.shape[0] == 0:
                continue
            if pts.shape[0] > 1:
                pts = _densify(pts, self.CELL)
            ix = ((pts[:, 0] - self.span.x0) / self.CELL).astype(int)
            iy = ((pts[:, 1] - self.span.y0) / self.CELL).astype(int)
            ok = ((ix >= 0) & (ix < nx) & (iy >= 0) & (iy < ny))
            grid[iy[ok], ix[ok]] = True
        return grid

    def cells(self, bb):
        """Count occupied cells under a display-space box."""
        ny, nx = self.grid.shape
        ix0 = max(0, int((bb.x0 - self.span.x0) / self.CELL))
        ix1 = min(nx, int(math.ceil((bb.x1 - self.span.x0)
                                    / self.CELL)))
        iy0 = max(0, int((bb.y0 - self.span.y0) / self.CELL))
        iy1 = min(ny, int(math.ceil((bb.y1 - self.span.y0)
                                    / self.CELL)))
        if ix1 <= ix0 or iy1 <= iy0:
            return 0
        return int(self.grid[iy0:iy1, ix0:ix1].sum())

    def block(self, artist):
        """Reserve space held by an artist placed elsewhere."""
        self.taken.append(artist.get_window_extent(self.renderer))

    def _score(self, bb, target_disp, where):
        span = self.ax.get_window_extent()
        pen = 0.0
        if not (bb.x0 >= span.x0 + 3 and bb.x1 <= span.x1 - 3
                and bb.y0 >= span.y0 + 3 and bb.y1 <= span.y1 - 3):
            return 1e9
        if where is not None:
            inv = self.ax.transData.inverted()
            cx, cy = inv.transform(((bb.x0 + bb.x1) / 2.0,
                                    (bb.y0 + bb.y1) / 2.0))
            if not where(cx, cy):
                return 1e9
        big = Bbox.from_extents(bb.x0 - self.pad, bb.y0 - self.pad,
                                bb.x1 + self.pad, bb.y1 + self.pad)
        pen += 900.0 * float(self.cells(big))
        for other in self.taken:
            ov = Bbox.intersection(big, other)
            if ov is not None and ov.width > 0 and ov.height > 0:
                pen += 5.0e4 + ov.width * ov.height
        if target_disp is not None:
            cx, cy = (bb.x0 + bb.x1) / 2.0, (bb.y0 + bb.y1) / 2.0
            pen += 0.12 * math.hypot(cx - target_disp[0],
                                     cy - target_disp[1])
        return pen

    def place(self, text, target=None, where=None, fontsize=9.0,
              color="0.12", boxed=False, leader=True):
        """Place one label. target is in data coordinates."""
        tgt = None
        if target is not None:
            tgt = tuple(self.ax.transData.transform(target))
        bbox = (dict(facecolor="white", edgecolor="none", alpha=0.82,
                     boxstyle="round,pad=0.28") if boxed else None)
        best, best_pen, best_bb = None, None, None
        step = np.linspace(0.045, 0.955, self.GRID)
        for fy in step[::-1]:
            for fx in step:
                ha = ("left" if fx < 0.34
                      else ("right" if fx > 0.66 else "center"))
                va = ("bottom" if fy < 0.34
                      else ("top" if fy > 0.66 else "center"))
                art = self.ax.text(fx, fy, text,
                                   transform=self.ax.transAxes,
                                   ha=ha, va=va, fontsize=fontsize,
                                   color=color, bbox=bbox, zorder=6)
                bb = art.get_window_extent(self.renderer)
                pen = self._score(bb, tgt, where)
                if best_pen is None or pen < best_pen:
                    if best is not None:
                        best.remove()
                    best, best_pen, best_bb = art, pen, bb
                else:
                    art.remove()
        self.taken.append(best_bb)
        if tgt is not None and leader:
            self._leader(best_bb, tgt)
        return best

    def _leader(self, bb, tgt):
        cx = min(max(tgt[0], bb.x0), bb.x1)
        cy = min(max(tgt[1], bb.y0), bb.y1)
        if math.hypot(tgt[0] - cx, tgt[1] - cy) < 15.0:
            return
        inv = self.ax.transData.inverted()
        p0 = inv.transform((cx, cy))
        p1 = inv.transform(tgt)
        self.ax.plot([p0[0], p1[0]], [p0[1], p1[1]], color="0.48",
                     lw=0.7, zorder=2.4, solid_capstyle="butt",
                     gid="placer-leader")


def _g(v):
    """Six significant digits: the report's resolution. Magnitudes under 1e-100 (underflowing tails, whose
    last digits depend on the platform's exp) print as 0."""
    v = float(v)
    return "0" if abs(v) < 1e-100 else f"{v:.6g}"


def _clean(text):
    return " ".join(str(text).split())


def _figure_report(fig, name):
    """Text summary of what a figure plots, independent of fonts and pixels."""
    out = [f"== {name}"]
    for t in fig.texts:
        if t.get_text().strip():
            out.append(f"text: {_clean(t.get_text())}")
    for i, ax in enumerate(fig.axes):
        out.append(f"axes {i}: title={_clean(ax.get_title())!r} xlabel={_clean(ax.get_xlabel())!r} "
                   f"ylabel={_clean(ax.get_ylabel())!r} xscale={ax.get_xscale()} yscale={ax.get_yscale()}")
        if not ax.get_autoscalex_on():
            out.append("  xlim: " + " ".join(_g(v) for v in ax.get_xlim()))
        if not ax.get_autoscaley_on():
            out.append("  ylim: " + " ".join(_g(v) for v in ax.get_ylim()))
        for ln in ax.get_lines():
            if ln.get_gid() == "placer-leader":   # placed by measuring text: font-dependent
                continue
            x = np.asarray(ln.get_xdata(), dtype=float)
            y = np.asarray(ln.get_ydata(), dtype=float)
            ok = np.isfinite(x) & np.isfinite(y)
            if not ok.any():
                out.append(f"  line n={x.size} (no finite points)")
                continue
            out.append(f"  line n={x.size} x[{_g(x[ok].min())}, {_g(x[ok].max())}] "
                       f"y[{_g(y[ok].min())}, {_g(y[ok].max())}] sum_y={_g(y[ok].sum())}")
        kinds = {}
        for c in ax.collections:
            kinds[type(c).__name__] = kinds.get(type(c).__name__, 0) + 1
        if kinds:
            out.append("  collections: " + ", ".join(f"{k} x{v}" for k, v in sorted(kinds.items())))
        for t in ax.texts:
            if t.get_text().strip():
                out.append(f"  label: {_clean(t.get_text())}")
    return out


def _save(fig, name):
    """Write one PNG to OUT, add its text summary to REPORT, close it."""
    REPORT.extend(_figure_report(fig, name))
    fig.savefig(os.path.join(OUT, name))
    plt.close(fig)


def fig01_implant_profiles():
    """Four species at one energy. Heavier ions stop shallower."""
    dose, e = 1e15, 100.0
    x = np.linspace(0.0, 1.0, 4001)
    fig, ax = plt.subplots(figsize=(7.6, 5.2))
    peaks = {}
    for sp, shade in (("antimony", K0), ("arsenic", K1),
                      ("phosphorus", K2), ("boron", K3)):
        rp, drp = range_statistics(sp, e)
        ax.plot(x * 1e3, gaussian_profile(x, dose, rp, drp),
                color=shade, lw=1.8)
        peaks[sp] = (rp, drp,
                     dose / (math.sqrt(2 * math.pi) * drp * 1e-4))

    rp, drp, cp = peaks["phosphorus"]
    ax.axvline(rp * 1e3, color="0.55", ls="--", lw=0.9, zorder=1.5)
    lev = 0.606 * cp
    ax.annotate("", xy=((rp + drp) * 1e3, lev), xytext=(rp * 1e3, lev),
                arrowprops=dict(arrowstyle="<->", color=K0, lw=1.0))

    _style(ax, "Depth (nm)", "Doping (cm$^{-3}$)")
    ax.set_xlim(0, 1000)
    ax.set_ylim(1e14, 1e21)

    p = Placer(ax)
    for sp, shade in (("antimony", K0), ("arsenic", K1),
                      ("phosphorus", K2), ("boron", K3)):
        r, _, c = peaks[sp]
        p.place(sp.capitalize(), target=(r * 1e3, c), fontsize=9.5,
                color=shade)
    p.place("$\\Delta R_p$ = " + f"{drp * 1e3:.0f} nm, "
            "the half width\nof phosphorus at 0.606 $C_p$",
            target=((rp + 0.5 * drp) * 1e3, lev), fontsize=9.0)

    _caption(fig,
             'Implanted Profiles at 100 keV',
             'Figure 1. Gaussian profiles for antimony, arsenic, phosphorus and boron implanted at 100 keV to 1×10$^{15}$ cm$^{-2}$. Projected range and straggle interpolated from Table 8.1. Computed by profiles.py on moments from range_tables.py.')
    _save(fig, "fig01_implant_profiles.png")


def fig02_pearson_plane():
    """The Ashworth classification plane, anchors marked."""
    g = np.linspace(-1.5, 1.5, 601)
    g2 = g ** 2
    lower = g2 + 1.0
    line3 = 3.0 + 1.5 * g2
    floor = (39.0 * g2 + 48.0 + 6.0 * (g2 + 4.0) ** 1.5) / (32.0 - g2)

    fig, ax = plt.subplots(figsize=(7.6, 5.6))
    ax.fill_between(g, 1.0, lower, color="0.80")
    ax.fill_between(g, lower, line3, color="0.915")
    ax.fill_between(g, line3, floor, color="0.855")
    ax.fill_between(g, floor, 6.6, color="0.972")
    ax.plot(g, lower, color="0.45", lw=1.1)
    ax.plot(g, line3, color="0.32", lw=1.1, ls="--")
    ax.plot(g, floor, color="0.10", lw=1.5)
    ax.plot([0.0, 0.0], [1.0, 3.0], color="0.30", lw=2.4,
            solid_capstyle="butt")
    ax.plot([0.0], [3.0], marker="o", ms=5.5, mfc="white", mec="0.08",
            ls="none")

    marks = {"IV": dict(marker="o", mfc="0.05", mec="0.05"),
             "I": dict(marker="s", mfc="0.05", mec="0.05"),
             "VI": dict(marker="^", mfc="0.05", mec="0.05")}
    for key, a in ASHWORTH_ANCHORS.items():
        ax.plot([a["gamma"]], [a["beta"]], ms=7.5, ls="none",
                mew=1.2, **marks[a["ashworth_type"]])

    _style(ax, "Skewness $\\gamma$", "Kurtosis $\\beta$", logy=False)
    ax.set_xlim(-1.5, 1.5)
    ax.set_ylim(1.0, 6.6)

    def in_iv(gx, gy):
        return gx ** 2 < 32.0 and gy > beta_type_iv_floor(gx)

    def in_i(gx, gy):
        return gx ** 2 + 1.0 <= gy < 3.0 + 1.5 * gx ** 2

    p = Placer(ax, pad=6.0)
    p.place("Type IV",
            where=in_iv, fontsize=11.0, leader=False)
    p.place("Type I", where=in_i, fontsize=10.5, leader=False)
    p.place("Type I", where=in_i, fontsize=10.5, leader=False)
    p.place("No distribution exists\nbelow $\\beta = \\gamma^2 + 1$",
            target=(1.30, 1.55), fontsize=9.0, color="0.22")
    p.place("Type VI", target=(1.22, 0.5 * (3.0 + 1.5 * 1.22 ** 2
                                            + beta_type_iv_floor(1.22))),
            fontsize=10.0)
    p.place("Type III line,\n$\\beta = 3 + 3\\gamma^2/2$",
            target=(0.92, 3.0 + 1.5 * 0.92 ** 2), fontsize=8.6,
            color="0.24")
    p.place("Type V line, the type IV floor",
            target=(-1.10, beta_type_iv_floor(-1.10)), fontsize=8.6,
            color="0.24")
    p.place("Gaussian, $\\gamma$ = 0 and $\\beta$ = 3",
            target=(0.0, 3.0), fontsize=8.8)
    p.place("Type II, $\\gamma$ = 0 and 1 $\\leq \\beta <$ 3",
            target=(0.0, 1.9), fontsize=8.8, color="0.22")
    for key, a in sorted(ASHWORTH_ANCHORS.items()):
        p.place(f"{key[0][:2].capitalize()} {key[1]:.0f} keV, "
                f"{key[2]}°\ntype {a['ashworth_type']}",
                target=(a["gamma"], a["beta"]), fontsize=8.8,
                boxed=True)

    _caption(fig,
             'Pearson Type Classification in the $\\gamma$-$\\beta$ Plane',
             'Figure 2. Regions of the Pearson system as ordered by the classification criteria of Ashworth, Oven and Mundin, J. Phys. D 23 (1990) 870. The four anchor implants are marked at their published moments: circle type IV, square type I, triangle type VI. All four have density functions in this project and build directly; none uses the Gaussian fallback. Region boundaries evaluated by make_figures.py from the Ashworth criteria; anchor moments from range_tables.py.')
    _save(fig, "fig02_pearson_plane.png")


def fig03_pearson_anchors():
    """Each anchor through its own Pearson type, against a Gaussian."""
    dose = 1e15
    order = [("arsenic", 100.0, 45), ("arsenic", 100.0, 0),
             ("boron", 40.0, 45), ("boron", 40.0, 0)]
    xmax = {("arsenic", 100.0, 45): 0.20, ("arsenic", 100.0, 0): 0.20,
            ("boron", 40.0, 45): 0.40, ("boron", 40.0, 0): 0.40}
    names = {"IV": "Pearson IV", "I": "Pearson I", "VI": "Pearson VI"}

    fig, axes = plt.subplots(2, 2, figsize=(11.0, 8.4))
    for ax, key in zip(axes.flat, order):
        a = ASHWORTH_ANCHORS[key]
        t = a["ashworth_type"]
        x = np.linspace(0.0, xmax[key], 4001)
        cg = gaussian_profile(x, dose, a["Rp_um"], a["dRp_um"])
        cp, _ = build_profile(x, dose, a["Rp_um"], a["dRp_um"],
                              a["gamma"], a["beta"])
        ax.plot(x * 1e3, cg, color=K2, lw=1.6, ls="--")
        ax.plot(x * 1e3, cp, color=K0, lw=1.9)
        _style(ax, "Depth (nm)", "Doping (cm$^{-3}$)")
        ax.set_xlim(0, x[-1] * 1e3)
        ax.set_ylim(1e15, 3e20)
        ax.set_title(f"{key[0].capitalize()}, {key[1]:.0f} keV, "
                     f"{key[2]}° tilt  ·  {names[t]}  ·  "
                     f"$\\gamma$ = {a['gamma']:+.2f}, "
                     f"$\\beta$ = {a['beta']:.2f}", fontsize=9.8,
                     color="0.20", pad=6)

        pk = float(x[np.argmax(cp)] * 1e3)
        hi = np.where(cp >= 1e16)[0]
        deep = float(x[hi.max()] * 1e3)
        ratio = float(cp[hi.max()] / max(cg[hi.max()], 1.0))
        p = Placer(ax)
        p.place(names[t], target=(pk * 1.1, float(cp.max()) * 0.5),
                fontsize=9.2, color=K0)
        p.place("Gaussian", target=(pk * 0.42, float(np.interp(
                pk * 0.42, x * 1e3, cg))), fontsize=9.2, color="0.46")
        if ratio >= 2.0:
            p.place(f"tails part {ratio:.0f}×\nat 10$^{{16}}$",
                    target=(deep, 1e16), fontsize=8.6, boxed=True)
        p.place(f"C(0) is {cp[0] / cp.max():.0%} of peak",
                target=(x[0] * 1e3, float(cp[0])), fontsize=8.6,
                boxed=True)

    _caption(fig,
             'Each Anchor Built Through Its Own Pearson Type',
             'Figure 3. The four anchor implants, each built from its '
             'four sourced moments through the Pearson type the moments '
             'select, against the two-moment Gaussian of the same range '
             'and straggle. Types IV, I and VI all appear. Dose '
             '1\u00d710$^{15}$ cm$^{-2}$; moments from the Ashworth '
             'figure captions. Computed by profiles.py.',
             left=0.062, right=0.985, wspace=0.19)
    fig.subplots_adjust(hspace=0.34)
    _save(fig, "fig03_pearson_anchors.png")


def fig04_masking():
    """The masking example, showing both doses that get through."""
    q, cb = 2e15, 1e16
    rp50, drp50 = range_statistics("arsenic", 50.0)
    rp80, drp80 = range_statistics("arsenic", 80.0)
    m = m_multiple(q, drp50, cb)
    xm = mask_thickness_um(q, rp50, drp50, cb)
    qp80 = transmitted_dose_cm2(q, xm, rp80, drp80)
    qp50 = transmitted_dose_cm2(q, xm, rp50, drp50)

    x = np.linspace(0.0, 0.25, 2501)
    c50 = gaussian_profile(x, q, rp50, drp50)
    c80 = gaussian_profile(x, q, rp80, drp80)

    fig, ax = plt.subplots(figsize=(7.6, 5.2))
    ax.axvspan(xm * 1e3, 250, color="0.945", zorder=0.5)
    ax.plot(x * 1e3, c50, color=K0, lw=1.9)
    ax.plot(x * 1e3, c80, color=K2, lw=1.9)
    ax.axvline(xm * 1e3, color=K0, ls="--", lw=1.0, zorder=1.5)
    ax.axhline(cb, color="0.50", ls=":", lw=1.1, zorder=1.5)
    _style(ax, "Depth Into the Mask (nm)", "Doping (cm$^{-3}$)")
    ax.set_xlim(0, 250)
    ax.set_ylim(1e14, 1e21)

    xm_nm = xm * 1e3
    p = Placer(ax)
    p.place("50 keV\nthe design energy",
            target=(rp50 * 1e3, float(c50.max())), fontsize=9.2,
            color=K0)
    p.place("80 keV\nsame mask",
            target=(rp80 * 1e3, float(c80.max())), fontsize=9.2,
            color=K2)
    p.place(f"$x_m$ = $R_p$ + {m:.2f} $\\Delta R_p$ = {xm:.3f} µm\n"
            "(eq 8.16)", target=(xm_nm, 3e18), fontsize=9.2,
            boxed=True)
    p.place("Channel doping $C_B$ = 10$^{16}$ cm$^{-3}$",
            target=(38.0, cb), fontsize=9.0, color="0.30", boxed=True)
    p.place("Dose past the mask (eq 8.19)\n"
            f"80 keV:  {_sci(qp80)} cm$^{{-2}}$\n"
            f"50 keV:  {_sci(qp50)} cm$^{{-2}}$",
            target=(xm_nm + 34.0, float(np.interp(xm_nm + 34.0,
                    x * 1e3, c80))), fontsize=9.2, boxed=True)
    p.place("Polysilicon mask", where=lambda gx, gy: gx < xm_nm - 6,
            fontsize=9.5, color="0.42", leader=False)
    p.place("Silicon channel", where=lambda gx, gy: gx > xm_nm + 6,
            fontsize=9.5, color="0.42", leader=False)

    _caption(fig,
             'Implant Masking by a Polysilicon Gate',
             'Figure 4. Arsenic at 50 and 80 keV to 2×10$^{15}$ cm$^{-2}$ through a mask whose thickness is set by eq 8.16 for a channel doping of 1×10$^{16}$ cm$^{-3}$. Transmitted dose from eq 8.19. Worked example of eqs 8.15 to 8.19, computed by masking.py.')
    _save(fig, "fig04_masking.png")


def fig05_predep_drivein():
    """The well design: predeposition, then drive-in."""
    cs_ss, d950, t_pre = 2.5e20, 4.2e-15, 5.5
    cs_irvin, cb, dt_di = 4e17, 1e15, 3.7e-9
    q = cs_irvin * math.sqrt(math.pi * dt_di)
    xj = junction_depth_um(dt_di, cs_irvin, cb)
    dt_pre = predep_dt_cm2(q, cs_ss)

    fig, axes = plt.subplots(1, 2, figsize=(11.0, 5.0))

    xa = np.linspace(0.0, 0.02, 801)
    ca = erfc_predep_profile(xa, cs_ss, d950 * t_pre)
    axes[0].plot(xa * 1e3, ca, color=K0, lw=1.9)
    _style(axes[0], "Depth (nm)", "Doping (cm$^{-3}$)")
    axes[0].set_xlim(0, 20)
    axes[0].set_ylim(1e16, 5e20)
    axes[0].set_title("(a) Predeposition, 950 °C for 5.5 s",
                      fontsize=10.5, color="0.20", pad=7)
    p = Placer(axes[0])
    p.place("Surface at solid solubility,\n"
            "2.5×10$^{20}$ cm$^{-3}$",
            target=(0.0, float(ca[0])), fontsize=9.2)
    p.place(f"Delivered dose {_sci(q)} cm$^{{-2}}$\n"
            f"Dt = {_sci(dt_pre)} cm$^2$, only "
            f"{_sci(dt_pre / dt_di)}\nof the drive-in budget",
            target=(6.0, float(np.interp(6.0, xa * 1e3, ca))),
            fontsize=9.2, boxed=True)

    xb = np.linspace(0.0, 4.0, 2001)
    cbp = gaussian_drivein_profile(xb, q, dt_di)
    axes[1].plot(xb, cbp, color=K0, lw=1.9)
    axes[1].axhline(cb, color="0.50", ls=":", lw=1.1)
    axes[1].vlines(xj, 1e14, cb, color="0.50", ls=":", lw=1.1)
    axes[1].plot([xj], [cb], marker="o", ms=5.5, color=K0, ls="none")
    _style(axes[1], "Depth (µm)", "Doping (cm$^{-3}$)")
    axes[1].set_xlim(0, 4.0)
    axes[1].set_ylim(1e14, 1e18)
    axes[1].set_title("(b) Drive-in, Dt = 3.7×10$^{-9}$ cm$^2$, "
                      "6.8 h at 1100 °C", fontsize=10.5, color="0.20",
                      pad=7)
    p = Placer(axes[1])
    p.place("Surface falls to\n4×10$^{17}$ cm$^{-3}$",
            target=(0.0, float(cbp[0])), fontsize=9.2)
    p.place(f"Junction at $x_j$ = {xj:.2f} µm", target=(xj, cb),
            fontsize=9.2, boxed=True)
    p.place("Substrate $C_B$ = 10$^{15}$ cm$^{-3}$",
            target=(1.1, cb), fontsize=9.0, color="0.30", boxed=True)

    _caption(fig,
             'Predeposition and Drive-In of a CMOS Well',
             'Figure 5. (a) Complementary error function predeposition at 950 °C for 5.5 s with the surface held at solid solubility. (b) Gaussian drive-in at Dt = 3.7×10$^{-9}$ cm$^2$, 6.8 h at 1100 °C. Worked example of eqs 7.26 and 7.27, computed by predep.py.', left=0.062, right=0.985, wspace=0.19)
    _save(fig, "fig05_predep_drivein.png")


def fig06_diffusivities():
    """Arrhenius fan, activation energies in the legend."""
    t = np.linspace(800.0, 1200.0, 161)
    fig, ax = plt.subplots(figsize=(7.6, 5.2))
    series = (("indium", K0, "--"), ("boron", K0, "-"),
              ("phosphorus", "0.42", "-"), ("antimony", "0.62", "-"),
              ("arsenic", "0.62", "--"), ("silicon", "0.30", ":"))
    for sp, shade, ls in series:
        d = [intrinsic_diffusivity(sp, tc) for tc in t]
        name = "Silicon self" if sp == "silicon" else sp.capitalize()
        ax.plot(t, d, color=shade, lw=1.7, ls=ls,
                label=f"{name} ({TABLE_7_2[sp][1]:.2f} eV)")
    ax.axvline(1000.0, color="0.72", lw=1.0, zorder=1.4)
    _style(ax, "Temperature (°C)", "Intrinsic Diffusivity (cm$^2$/s)")
    ax.set_xlim(800, 1200)
    ax.set_ylim(1e-19, 1e-11)
    ax.legend(fontsize=8.8, loc="upper left", ncol=2,
              title="Activation energy, Table 7.2", title_fontsize=8.8,
              handlelength=2.4, columnspacing=1.4)

    span = (intrinsic_diffusivity("boron", 1200.0)
            / intrinsic_diffusivity("boron", 800.0))
    p = Placer(ax)
    p.place("1000 °C, the one temperature\nwhere $n_i$ is printed",
            target=(1000.0, 2e-17), fontsize=9.0, color="0.30",
            boxed=True)
    p.place(f"Boron alone moves through\n{span:,.0f} times its 800 °C "
            "rate\nacross this window",
            target=(1150.0, intrinsic_diffusivity("boron", 1150.0)),
            fontsize=9.0, boxed=True)

    _caption(fig,
             'Intrinsic Diffusivity Against Temperature',
             'Figure 6. Eqs 7.45 and 7.46 evaluated with the prefactors and activation energies of Tables 7.2 and 7.3. Activation energies given in the legend. Computed by diffusivity.py.')
    _save(fig, "fig06_diffusivities.png")


def _cross(x_nm, c, level):
    """Depth in nm where a falling profile last exceeds a level."""
    idx = np.where(c >= level)[0]
    return float(x_nm[idx.max()]) if idx.size else float(x_nm[0])


def fig07_extrinsic():
    """Field enhancement, and what D(C) does to profile shape."""
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 5.0))

    xf = np.linspace(0.0, 0.5, 501)
    xf_nm = xf * 1e3
    box = np.where(xf <= 0.1, 2e20, 0.0)
    runs = {}
    for name, field, scale in (("With the field", True, 1.0),
                               ("No field", False, 1.0),
                               ("No field, 2×D", False, 2.0)):
        dfun = concentration_dependent_d("phosphorus", 1000.0,
                                         NI_1000C, field=field,
                                         scale=scale)
        runs[name], _ = diffuse_variable(xf, box, dfun, 900.0)
    axes[0].plot(xf_nm, box, color="0.62", ls="--", lw=1.2)
    for (name, c), shade, ls in zip(runs.items(), (K0, K3, K1),
                                    ("-", "-", "--")):
        axes[0].plot(xf_nm, c, color=shade, lw=1.9, ls=ls)
    axes[0].axhline(NI_1000C, color="0.55", ls=":", lw=1.1)
    _style(axes[0], "Depth (nm)", "Doping (cm$^{-3}$)")
    axes[0].set_xlim(0, 450)
    axes[0].set_ylim(1e17, 5e20)
    axes[0].set_title("(a) Phosphorus box, 15 min at 1000 °C",
                      fontsize=10.5, color="0.20", pad=7)

    p = Placer(axes[0])
    p.place("Initial box",
            target=(50.0, 2e20), fontsize=9.0, color="0.42")
    for (name, c), shade in zip(runs.items(), (K0, K3, K1)):
        p.place(name, target=(_cross(xf_nm, c, 1e18), 1e18),
                fontsize=9.0, color=shade)
    p.place("$n_i$ = 7.14×10$^{18}$ cm$^{-3}$ at 1000 °C;\n"
            "below this line the field switches off",
            target=(410.0, NI_1000C), fontsize=8.8, color="0.28",
            boxed=True)

    cs, ds, tc = 1e20, 2.5e-13, 900.0
    xg = np.linspace(0.0, 0.9, 451)
    xg_nm = xg * 1e3
    labels = ("Constant D", "D $\\propto$ n/n$_i$",
              "D $\\propto$ (n/n$_i$)$^2$")
    widths, curves = [], []
    for k, shade, label in zip((0, 1, 2), (K3, K1, K0), labels):
        dfun = (lambda kk: lambda c: ds * (
            np.maximum(np.asarray(c, float), NI_1000C) / cs) ** kk)(k)
        c, _ = diffuse_variable(xg, np.zeros_like(xg), dfun, tc,
                                surface_c_cm3=cs)
        axes[1].plot(xg_nm, c, color=shade, lw=1.9)
        widths.append(_cross(xg_nm, c, 0.1 * cs)
                      - _cross(xg_nm, c, 0.9 * cs))
        curves.append((label, c, shade))
    axes[1].axhline(NI_1000C, color="0.55", ls=":", lw=1.1)
    _style(axes[1], "Depth (nm)", "Doping (cm$^{-3}$)")
    axes[1].set_xlim(0, 600)
    axes[1].set_ylim(1e17, 1e21)
    axes[1].set_title("(b) Constant surface source, shapes compared",
                      fontsize=10.5, color="0.20", pad=7)

    p = Placer(axes[1])
    for label, c, shade in curves:
        p.place(label, target=(_cross(xg_nm, c, 3e18), 3e18),
                fontsize=9.0, color=shade)
    p.place("Front width from 0.9 to 0.1 $C_s$\n"
            f"{widths[0]:.0f} nm, {widths[1]:.0f} nm, "
            f"{widths[2]:.0f} nm", target=None, fontsize=8.8,
            boxed=True)

    _caption(fig,
             'Extrinsic Diffusion at 1000 °C',
             'Figure 7. (a) Phosphorus box of 2×10$^{20}$ cm$^{-3}$ to 0.1 µm diffused 15 min, with the internal field, without it, and without it at twice the diffusivity, per eqs 7.40 to 7.42. (b) Constant surface source at 1×10$^{20}$ cm$^{-3}$ with D constant, linear and quadratic in carrier concentration. Conditions from figures 7.18 and 7.19. The diffusivity scale and time in (b) are stated stand-ins. Computed by extrinsic.py.', left=0.062, right=0.985, wspace=0.19)
    _save(fig, "fig07_extrinsic.png")


def fig08_ted_closed_forms():
    """The two TED closed forms, with their printed constants."""
    t = np.linspace(650.0, 1050.0, 161)
    rp_um, _ = range_statistics("phosphorus", 100.0)
    rp_cm = rp_um * 1e-4

    fig, axes = plt.subplots(1, 2, figsize=(11.0, 5.0))

    s = np.array([supersaturation(tc) for tc in t])
    axes[0].plot(t, s, color=K0, lw=1.9)
    for tc in (750.0, 1000.0):
        axes[0].plot([tc], [supersaturation(tc)], marker="o", ms=5.5,
                     color=K0, ls="none")
    _style(axes[0], "Temperature (°C)",
           "Supersaturation $C_I$ / $C_I^*$")
    axes[0].set_xlim(650, 1050)
    axes[0].set_title("(a) Steady-state interstitial supersaturation",
                      fontsize=10.5, color="0.20", pad=7)
    p = Placer(axes[0])
    for tc in (750.0, 1000.0):
        p.place(f"{supersaturation(tc):,.0f}× at {tc:.0f} °C",
                target=(tc, supersaturation(tc)), fontsize=9.2)
    p.place("S = 1.22×10$^{-2}$ exp(+1.19 eV / kT)\n"
            "as printed at eq 8.43", target=None, fontsize=8.8,
            color="0.28", boxed=True)

    tau = np.array([tau_enhanced_s(tc, rp_cm, 5e13) for tc in t])
    axes[1].plot(t, tau, color=K0, lw=1.9)
    for tc in (800.0, 1000.0):
        axes[1].plot([tc], [tau_enhanced_s(tc, rp_cm, 5e13)],
                     marker="o", ms=5.5, color=K0, ls="none")
    _style(axes[1], "Temperature (°C)", "Duration $\\tau$ (s)")
    axes[1].set_xlim(650, 1050)
    axes[1].set_title("(b) How long the transient lasts, 100 keV P at "
                      "5×10$^{13}$ cm$^{-2}$", fontsize=10.5,
                      color="0.20", pad=7)
    p = Placer(axes[1])
    for tc, note in ((800.0, "about 3 minutes"),
                     (1000.0, "under a second")):
        tv = tau_enhanced_s(tc, rp_cm, 5e13)
        p.place(f"{tv:,.3g} s at {tc:.0f} °C\n{note}", target=(tc, tv),
                fontsize=9.2)
    p.place("$\\tau$ = 3.08×10$^{-15}$ exp(+3.57 eV / kT) s\n"
            "as printed at eq 8.47", target=None, fontsize=8.8,
            color="0.28", boxed=True)

    _caption(fig,
             'Supersaturation and Duration of the Transient',
             'Figure 8. Eqs 8.43 and 8.47 evaluated with the constants printed in section 8.9, for phosphorus at 100 keV and 5×10$^{13}$ cm$^{-2}$. Computed by ted.py.', left=0.062, right=0.985, wspace=0.19)
    _save(fig, "fig08_ted_closed_forms.png")


def fig09_ted_inversion():
    """The temperature inversion, both Dt ratios computed."""
    x = np.linspace(0.0, 0.4, 801)
    x_nm = x * 1e3
    c0, _ = build_implant_profile(x, "boron", 10.0, 5e13)
    rp_um, _ = range_statistics("boron", 10.0)
    rp_cm = rp_um * 1e-4
    c_hot, ih = anneal_with_ted(x, c0, "boron", 1000.0, 10.0, rp_cm,
                                5e13)
    c_cold, ic = anneal_with_ted(x, c0, "boron", 800.0, 120.0, rp_cm,
                                 5e13)
    r_norm = (intrinsic_diffusivity("boron", 1000.0) * 10.0) \
        / (intrinsic_diffusivity("boron", 800.0) * 120.0)
    tot_h = ih["dt_enhanced_cm2"] + ih["dt_normal_cm2"]
    tot_c = ic["dt_enhanced_cm2"] + ic["dt_normal_cm2"]

    fig, ax = plt.subplots(figsize=(7.6, 5.2))
    ax.plot(x_nm, c0, color="0.62", ls="--", lw=1.2)
    ax.plot(x_nm, c_hot, color=K0, lw=1.9)
    ax.plot(x_nm, c_cold, color=K1, lw=1.9)
    _style(ax, "Depth (nm)", "Doping (cm$^{-3}$)")
    ax.set_xlim(0, 400)
    ax.set_ylim(1e16, 1e19)

    x17h = _cross(x_nm, c_hot, 1e17)
    x17c = _cross(x_nm, c_cold, 1e17)
    p = Placer(ax)
    p.place("As implanted\nboron, 10 keV, 5×10$^{13}$ cm$^{-2}$",
            target=(float(x_nm[np.argmax(c0)]), float(c0.max())),
            fontsize=9.2, color="0.42")
    p.place("10 s at 1000 °C", target=(_cross(x_nm, c_hot, 4e17),
            4e17), fontsize=9.2, color=K0)
    p.place("120 s at 800 °C", target=(_cross(x_nm, c_cold, 4e17),
            4e17), fontsize=9.2, color=K1)
    p.place(f"At 10$^{{17}}$ cm$^{{-3}}$ the colder anneal reaches\n"
            f"{x17c:.0f} nm against {x17h:.0f} nm for the hotter one",
            target=(x17c, 1e17), fontsize=9.0, boxed=True)
    p.place(f"By ordinary diffusion the 1000 °C step should carry\n"
            f"{r_norm:.0f} times the Dt. Counting the transient, the "
            f"800 °C\nstep carries {tot_c / tot_h:.1f} times the total "
            "budget.", target=None, fontsize=9.0, boxed=True)

    _caption(fig,
             'Anneal Comparison With Transient Enhanced Diffusion',
             'Figure 9. Boron implanted at 10 keV to 5×10$^{13}$ cm$^{-2}$, a stated stand-in, annealed 10 s at 1000 °C and 120 s at 800 °C. Box model of figure 8.47; both claims of figure 8.35 reproduced. Computed by ted_anneal.py.')
    _save(fig, "fig09_ted_inversion.png")


def fig10_three_moment_paths():
    """The two three-moment builders, and where each one runs out."""
    dose = 1e15
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 5.0))

    # Panel (a): both builders on one implant they can both reach.
    x = np.linspace(0.0, 0.45, 4001)
    rp, drp, g, _ = gibbons_moments("boron", 40.0)
    cj, _ = build_implant_profile_joined(x, "boron", 40.0, dose)
    ce, ie = build_implant_profile_edgeworth(x, "boron", 40.0, dose)
    cg = gaussian_profile(x, dose, rp, drp)
    axes[0].plot(x * 1e3, cg, color=K3, lw=1.6, ls="--")
    axes[0].plot(x * 1e3, cj, color=K2, lw=1.9)
    axes[0].plot(x * 1e3, ce, color=K0, lw=1.9)
    _style(axes[0], "Depth (nm)", "Doping (cm$^{-3}$)")
    axes[0].set_xlim(0, 450)
    axes[0].set_ylim(1e16, 5e20)
    axes[0].set_title(f"(a) Boron, 40 keV  ·  $\\gamma$ = {g:+.3f}",
                      fontsize=10.5, color="0.20", pad=7)
    p = Placer(axes[0])
    p.place("Gaussian\n(ignores the skew)",
            target=(rp * 1e3, float(cg.max())), fontsize=9.0,
            color="0.46")
    p.place("Joined half-Gaussian",
            target=(_cross(x * 1e3, cj, 1e18), 1e18), fontsize=9.0,
            color=K2)
    p.place("Edgeworth", target=(_cross(x * 1e3, ce, 3e17), 3e17),
            fontsize=9.0, color=K0)
    p.place("Both use the same three\nGibbons moments, nothing "
            "estimated", target=None, fontsize=8.8, boxed=True)

    # Panel (b): where the Edgeworth reaches, and where it stops. The
    # 1000 keV case is drawn as a raw density to show the failure the
    # builder refuses, since a profile is never returned there.
    xd = np.linspace(0.0, 0.75, 4001)
    reach = (("boron", 90.0, K3), ("boron", 100.0, K2))
    for sp, e_kev, shade in reach:
        c, info = build_implant_profile_edgeworth(xd, sp, e_kev, dose)
        axes[1].plot(xd * 1e3, c, color=shade, lw=1.9)
    # The refused case, drawn as a bare density to show why. A profile
    # is never returned here, so nothing is normalized.
    rp_b, drp_b, g_b, _ = gibbons_moments("boron", 200.0)
    bad = Edgeworth(rp_b, drp_b, g_b).density(xd)
    axes[1].plot(xd * 1e3, np.maximum(bad, 0.0) * (6e19 / bad.max()),
                 color="0.62", lw=1.4, ls=":")
    _style(axes[1], "Depth (nm)", "Doping (cm$^{-3}$)")
    axes[1].set_xlim(0, 750)
    axes[1].set_ylim(1e16, 3e20)
    axes[1].set_title("(b) Where it reaches, and where it stops",
                      fontsize=10.5, color="0.20", pad=7)
    p = Placer(axes[1])
    for sp, e_kev, shade in reach:
        c, info = build_implant_profile_edgeworth(xd, sp, e_kev, dose)
        p.place(f"{e_kev:.0f} keV, $\\gamma$ = {info['gamma']:+.2f}",
                target=(float(xd[np.argmax(c)]) * 1e3, float(c.max())),
                fontsize=9.0, color=shade)
    p.place(f"200 keV, $\\gamma$ = {g_b:+.2f}\ntwo peaks, refused",
            target=(float(xd[np.argmax(bad)]) * 1e3, 6e19),
            fontsize=9.0, color="0.42", boxed=True)
    p.place(f"One peak only to |$\\gamma$| = "
            f"{Edgeworth.VALID_GAMMA:.2f}. Past that the\ntruncated "
            "series grows a second maximum,\nand the builder refuses "
            "rather than return it.", target=None, fontsize=8.8,
            boxed=True)

    _caption(fig,
             'Building a Skewed Profile From Three Moments',
             'Figure 10. Both constructions of Gibbons section 4.3, '
             'built from range, straggle and skewness taken off one '
             'page with no kurtosis estimated. (a) Boron at 40 keV, '
             'where both apply, against the two-moment Gaussian. '
             '(b) Boron at 90 and 100 keV, where the skewness exceeds '
             'the joined half-Gaussian limit and only the Edgeworth '
             'form of eqs 4.7 to 4.11 remains. The 200 keV density is '
             'dotted to show the second maximum that the truncated '
             'series grows past a skewness of 1.20, beyond which '
             'building is refused. Dose 1×10$^{15}$ cm$^{-2}$. '
             'Computed by profiles.py and range_tables.py.',
             left=0.062, right=0.985, wspace=0.19)
    _save(fig, "fig10_three_moment_paths.png")


def fig11_trim_measurements():
    """What the local Monte Carlo runs decide that the tables cannot."""
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 5.0))

    # Panel (a): below the table floor. Table 8.1 is fitted on its four
    # lowest entries and run backwards, which is what a reader without
    # local runs would have to do. Plotting the ratio against the
    # measurement rather than the two curves keeps both moments and all
    # three species on one axis, and puts the failure on the y axis
    # instead of leaving it to be read off the space between lines.
    shades = {"boron": K0, "phosphorus": K2, "arsenic": K3}
    ax = axes[0]
    for sp, shade in shades.items():
        band = sorted(e for (s, e) in TRIM_RUNS
                      if s == sp and e <= LOW_ENERGY_KEV)
        t = TABLE_8_1_NM[sp]
        es = np.array(sorted(t)[:4], dtype=float)
        for idx, key, style in ((0, "Rp_um", "-"), (1, "dRp_um", "--")):
            fit = np.polyfit(np.log(es),
                             np.log([t[int(e)][idx] for e in es]), 1)
            ratio = [np.exp(np.polyval(fit, np.log(e))) * 1e-3
                     / TRIM_RUNS[(sp, e)][key] for e in band]
            ax.plot(band, ratio, style, color=shade, lw=1.7,
                    marker="o", ms=4.5)
    ax.axhline(1.0, color="0.30", lw=1.2)
    _style(ax, "Energy (keV)", "Extrapolated / measured")
    ax.set_xscale("log")
    ax.set_xlim(0.4, 12)
    ax.set_ylim(0.25, 2.4)
    ax.set_yticks([0.3, 0.5, 0.7, 1.0, 1.5, 2.0])
    ax.set_yticklabels(["0.3", "0.5", "0.7", "1.0", "1.5", "2.0"])
    ax.yaxis.set_minor_formatter(NullFormatter())
    ax.set_title("(a) Running Table 8.1 off the bottom",
                 fontsize=10.5, color="0.20", pad=7)
    p = Placer(ax)
    for sp, shade in shades.items():
        band = sorted(e for (s, e) in TRIM_RUNS
                      if s == sp and e <= LOW_ENERGY_KEV)
        t = TABLE_8_1_NM[sp]
        es = np.array(sorted(t)[:4], dtype=float)
        fit = np.polyfit(np.log(es),
                         np.log([t[int(e)][1] for e in es]), 1)
        e0 = band[0]
        p.place(sp.capitalize(),
                target=(e0, np.exp(np.polyval(fit, np.log(e0))) * 1e-3
                        / TRIM_RUNS[(sp, e0)]["dRp_um"]),
                fontsize=9.0, color=shade)
    p.place("Correct", target=(11.0, 1.0), fontsize=8.8, color="0.35")
    p.place("Solid: range.  Dashed: straggle.\nEvery point is a "
            "measured run.  The\nmiss reaches a factor of two and\n"
            "changes sign between species, so\nno correction recovers "
            "the band.", target=None, fontsize=8.8, boxed=True)

    # Panel (b): the eq 11 estimate against the runs that measured it,
    # drawn on the plane where the type criteria live so the cost of
    # the error is visible rather than stated.
    ax = axes[1]
    gg = np.linspace(-1.0, 1.0, 400)
    ax.plot(gg, [gibbons_beta(g) for g in gg], color=K0, lw=1.9)
    ax.plot(gg, [beta_type_iv_floor(g) for g in gg], color="0.55",
            lw=1.3, ls="--")
    meas = {k: v for k, v in TRIM_RUNS.items() if "beta" in v}
    for k, v in sorted(meas.items()):
        ax.plot([v["gamma"]], [v["beta"]], "o", color=K0, ms=6.0,
                zorder=4)
        ax.plot([v["gamma"]], [gibbons_beta(v["gamma"])], "s",
                color=K2, ms=5.5, zorder=4, mfc="white")
        ax.plot([v["gamma"], v["gamma"]],
                [v["beta"], gibbons_beta(v["gamma"])], color="0.55",
                lw=1.0)
    _style(ax, "Skewness $\\gamma$", "Kurtosis $\\beta$", logy=False)
    ax.set_xlim(-1.0, 1.0)
    ax.set_ylim(2.4, 4.6)
    ax.set_title("(b) The one estimated quantity, against measurement",
                 fontsize=10.5, color="0.20", pad=7)
    p = Placer(ax)
    for k, v in sorted(meas.items()):
        p.place(f"{k[0].capitalize()}, {k[1]:g} keV\n{v['beta']:.3f} "
                f"measured, eq 11 "
                f"{gibbons_beta(v['gamma']) / v['beta'] - 1.0:+.1%}",
                target=(v["gamma"], v["beta"]), fontsize=8.8, color=K0)
    p.place("Type IV floor", target=(-0.62, beta_type_iv_floor(-0.62)),
            fontsize=9.0, color="0.42")
    p.place("High at both points. At\narsenic it crosses the\nfloor "
            "the measurement sits\nunder, so a different\ntype builds.",
            target=None, fontsize=8.8, boxed=True)

    _caption(fig,
             'What Monte Carlo Settles That the Tables Cannot',
             'Figure 11. Local TRIM runs in amorphous silicon, '
             'normal incidence, Kinchin-Pease damage. (a) Runs '
             'of 10 000 ions each below 10 keV, where every printed '
             'table in this project stops, each divided into what '
             'Table 8.1 predicts there. The prediction comes from a '
             'log-log fit to its four lowest entries, run backwards. '
             'Boron straggle is overestimated by a factor of two while '
             'arsenic range is underestimated by the same, which is '
             'why the band is measured rather than extended. '
             '(b) The Gibbons universal kurtosis expression, printed '
             'as Ryssel eq 11, against the two runs that measured a '
             'fourth moment: boron at 40 keV with 50 000 ions and '
             'arsenic at 2 keV with 10 000. Open squares are the '
             'estimate, filled circles the measurement, dashed line '
             'the Ashworth type IV condition. Uncertainty on each '
             'measured kurtosis is counting statistics, about 0.05 at '
             '10 000 ions and 0.02 at 50 000, so eq 11 misses by four '
             'and ten standard errors. Computed by range_tables.py '
             'and profiles.py.',
             left=0.078, right=0.985, wspace=0.21)
    _save(fig, "fig11_trim_measurements.png")


def fig12_electrical_readout():
    """From a profile to what the junction measures."""
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 5.0))

    # Panel (a): the mobility model. Caughey and Thomas eq 1 is the fit
    # behind ICF figure 7.15, so plotting it reproduces that figure
    # from its own source rather than from a reading of the curve.
    ax = axes[0]
    n = np.geomspace(1e14, 1e21, 400)
    for carrier, shade, name in (("n", K0, "Electrons"),
                                 ("p", K2, "Holes")):
        mu = caughey_thomas_mobility(
            "phosphorus" if carrier == "n" else "boron", clamp=False)
        ax.plot(n, mu(n), color=shade, lw=1.9)
        mu_c = caughey_thomas_mobility(
            "phosphorus" if carrier == "n" else "boron", clamp=True)
        ax.plot(n, mu_c(n), color=shade, lw=1.9, ls=":")
    ax.axvline(CT_VALID_MAX_CM3, color="0.55", lw=1.0, ls="--")
    _style(ax, "Doping (cm$^{-3}$)", "Mobility (cm$^2$/V-s)")
    ax.set_xscale("log")
    ax.set_xlim(1e14, 1e21)
    ax.set_ylim(30, 2000)
    ax.set_title("(a) Mobility against doping", fontsize=10.5,
                 color="0.20", pad=7)
    p = Placer(ax)
    for carrier, shade, name in (("n", K0, "Electrons"),
                                 ("p", K2, "Holes")):
        mu = caughey_thomas_mobility(
            "phosphorus" if carrier == "n" else "boron", clamp=False)
        p.place(f"{name}, $\\mu_{{max}}$ = "
                f"{CAUGHEY_THOMAS[carrier][0]:.0f}",
                target=(1e15, float(mu(1e15))), fontsize=9.0,
                color=shade)
    p.place("Stated valid to 1×10$^{20}$.\nDotted: clamped there\n"
            "rather than extrapolated.",
            target=(CT_VALID_MAX_CM3, 90.0), fontsize=8.8, boxed=True)

    # Panel (b): the readout itself. The drive-in profile of the
    # well-design example, with the junction where it crosses the
    # background, and the two mobility choices carried through eq 7.4
    # to a sheet resistance that has a printed answer to miss or hit.
    ax = axes[1]
    CS, CB, DT = 4e17, 1e15, 3.7e-9
    q_well = CS * math.sqrt(math.pi * DT)
    xg = np.linspace(0.0, 6.0, 120001)
    c_well = gaussian_drivein_profile(xg, q_well, DT)
    xj = junction_depth_on_grid(xg, c_well, CB)
    rs_ct = sheet_resistance_ohm_sq(
        xg, c_well, CB, caughey_thomas_mobility("boron"))
    rs_const = sheet_resistance_ohm_sq(
        xg, c_well, CB, constant_mobility("boron"))
    ax.plot(xg, c_well, color=K0, lw=1.9)
    ax.axhline(CB, color="0.55", lw=1.0, ls="--")
    ax.axvline(xj, color="0.55", lw=1.0, ls=":")
    ax.fill_between(xg, CB, c_well, where=(c_well > CB), color="0.90",
                    zorder=0)
    _style(ax, "Depth (µm)", "Doping (cm$^{-3}$)")
    ax.set_xlim(0, 6)
    ax.set_ylim(1e14, 1e18)
    ax.set_title("(b) What the layer measures", fontsize=10.5,
                 color="0.20", pad=7)
    p = Placer(ax)
    p.place("Background 1×10$^{15}$", target=(5.2, CB), fontsize=9.0,
            color="0.42")
    p.place(f"$x_j$ = {xj:.2f} µm\n(printed 3.0)", target=(xj, 4e14),
            fontsize=9.0, color="0.42")
    p.place(f"Shaded area is the eq 7.4 integrand.\n"
            f"Caughey-Thomas gives {rs_ct:.0f} Ω/sq\n"
            f"against the printed 900; a constant\n"
            f"mobility gives {rs_const:.0f}.",
            target=None, fontsize=8.8, boxed=True)

    _caption(fig,
             'From a Doping Profile to a Measured Junction',
             'Figure 12. (a) Caughey and Thomas eq 1 with Table I, the '
             'fit to Irvin\'s resistivity data that stands behind ICF '
             'figure 7.15, evaluated rather than read off a curve. '
             'Dotted sections are clamped at the stated 1×10$^{20}$ '
             'validity bound instead of extrapolated into degenerate '
             'doping, which is one of the two limits marking this '
             'project\'s boundary. (b) The drive-in Gaussian of the '
             'well-design example, $C_s$ = 4×10$^{17}$ cm$^{-3}$, '
             '$Dt$ = 3.7×10$^{-9}$ cm$^2$, on a 1×10$^{15}$ cm$^{-3}$ '
             'background. Junction depth is the background crossing; '
             'sheet resistance is eq 7.4 integrated over the shaded '
             'region. Mobility is the whole difference between the two '
             'answers, since eq 7.4 is linear in it. Computed by '
             'electrical.py and predep.py.',
             left=0.070, right=0.985, wspace=0.21)
    _save(fig, "fig12_electrical_readout.png")


def fig13_segregation():
    """Dopant crossing into a growing oxide, both directions."""
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 5.0))

    # Panel (a): figure 7.21. One solver, one oxidation, opposite
    # signs, and the sign comes from eq 7.50 alone.
    ax = axes[0]
    xf = np.linspace(0.0, 0.30, 601)
    flat = np.full_like(xf, 1e18)
    growth = 0.0069
    ax.plot(xf * 1e3, flat / 1e18, color="0.72", lw=1.4, ls="--")
    ends = {}
    for sp, shade in (("phosphorus", K0), ("boron", K2)):
        d_sp = intrinsic_diffusivity(sp, 1000.0)
        cc, _ = diffuse_with_moving_interface(
            xf, flat, d_sp, 1800.0, sp, 1e-6,
            growth_rate_um_min=growth, t_ox0_um=0.2)
        ax.plot(xf * 1e3, cc / 1e18, color=shade, lw=1.9)
        ends[sp] = cc
    _style(ax, "Depth from interface (nm)", "C / C$_{bulk}$",
           logy=False)
    ax.set_xlim(0, 300)
    ax.set_ylim(0, 2.1)
    ax.set_title("(a) 30 min wet oxidation at 1000 °C", fontsize=10.5,
                 color="0.20", pad=7)
    p = Placer(ax)
    p.place(f"Phosphorus, m = "
            f"{SEGREGATION_M['phosphorus']:.0f}\npiles up, "
            f"{ends['phosphorus'][0] / 1e18:.2f}× bulk",
            target=(8.0, float(ends["phosphorus"][0] / 1e18)),
            fontsize=9.0, color=K0)
    p.place(f"Boron, m = {SEGREGATION_M['boron']}\ndepletes, "
            f"{ends['boron'][0] / 1e18:.2f}× bulk",
            target=(8.0, float(ends["boron"][0] / 1e18)), fontsize=9.0,
            color=K2)
    p.place("Same solver, same oxidation.\nThe sign comes from eq 7.50\n"
            "and nothing else.", target=None, fontsize=8.8, boxed=True)

    # Panel (b): h is the one unsourced quantity here, so rather than
    # pick a value the figure shows the whole range and marks where it
    # stops mattering. Both limits are printed physics: no loss at all,
    # and loss set by how fast silicon can resupply the interface.
    ax = axes[1]
    xs = np.linspace(0.0, 1.0, 501)
    c0 = gaussian_profile(xs, 1e15, 0.10, 0.05)
    d_b = intrinsic_diffusivity("boron", 1000.0)
    hs = np.geomspace(1e-12, 1e-6, 13)
    lost = []
    for h in hs:
        _, info = diffuse_with_segregation(xs, c0, d_b, 1800.0, "boron",
                                           h, t_ox_um=0.2)
        lost.append(100.0 * info["fraction_lost"])
    ax.plot(hs, lost, color=K0, lw=1.9, marker="o", ms=4.5)
    ax.axhline(max(lost), color="0.55", lw=1.0, ls="--")
    _style(ax, "Mass transport velocity h (cm/s)",
           "Dose lost to oxide (%)", logy=False)
    ax.set_xscale("log")
    ax.set_xlim(1e-12, 1e-6)
    ax.set_ylim(0, max(lost) * 1.25)
    ax.set_title("(b) The one unsourced parameter", fontsize=10.5,
                 color="0.20", pad=7)
    p = Placer(ax)
    p.place("Interface limited:\nloss tracks h", target=(3e-11, 0.3),
            fontsize=9.0, color="0.42")
    p.place(f"Diffusion limited, {max(lost):.1f}%.\nSilicon cannot "
            f"resupply\nthe interface any faster,\nso h stops "
            f"mattering.", target=(3e-7, max(lost)), fontsize=8.8,
            color="0.42")
    p.place("h appears in none of the\nsources here, so it stays a caller\n"
            "parameter and both limits are\nshown instead of one guess.",
            target=None, fontsize=8.8, boxed=True)

    _caption(fig,
             'Dose Loss Across a Growing Oxide Interface',
             'Figure 13. (a) Uniform 1×10$^{18}$ cm$^{-3}$ doping under '
             '30 min of wet oxidation at 1000 °C, interface advancing '
             'at 0.0069 µm/min, h = 1×10$^{-6}$ cm/s. Phosphorus is '
             'rejected by the oxide and piles up against the advancing '
             'interface; boron is drawn in and depletes. The shape '
             'reproduces ICF figure 7.21, and the direction follows '
             'from the eq 7.50 coefficients alone. (b) Boron implant, '
             '1×10$^{15}$ cm$^{-2}$ at $R_p$ = 0.10 µm, annealed 30 min '
             'at 1000 °C against a static interface, swept over the '
             'mass transport velocity h of eq 7.49. Neither the source '
             'nor any other source here prints h, so the model takes '
             'it as a parameter and the self-tests bracket both limits. '
             'Computed by segregation.py.',
             left=0.070, right=0.985, wspace=0.21)
    _save(fig, "fig13_segregation.png")


def fig14_damage():
    """When an implant amorphizes, and how fast damage forms."""
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 5.0))

    # Panel (a): eq 8.34 as a decision boundary rather than a number.
    # Crossing it means a continuous amorphous layer forms, solid phase
    # epitaxy repairs it on anneal, and ted.py's tau then needs a
    # regrowth depth no source here prints. So the threshold marks
    # a scope wall, and the section 8.9 example sits close enough to it
    # for the margin to be worth drawing.
    #
    # Nuclear stopping is carried at 100 keV only, so the axis is
    # species rather than energy. Plotting a curve against energy would
    # need S_n(E) for every species, which is an open item.
    ax = axes[0]
    nsn = {"boron": NSN_P_100KEV_GIBBONS / 25.0,
           "phosphorus": NSN_P_100KEV_GIBBONS,
           "arsenic": NSN_AS_100KEV_GIBBONS}
    order = ["boron", "phosphorus", "arsenic"]
    used = 5e13
    for k, sp in enumerate(order):
        thr = amorphization_dose_cm2(nsn[sp])
        ax.plot([k - 0.28, k + 0.28], [thr, thr], color=K0, lw=2.6)
        ax.plot([k, k], [used, thr], color="0.72", lw=1.0, zorder=0)
        ax.plot([k], [used], "o", color=K0, ms=6.5, zorder=5)
        ax.annotate(f"{thr / used:.1f}×" if thr > used
                    else f"{thr / used:.2f}×",
                    xy=(k + 0.36, np.sqrt(thr * used)), fontsize=9.0,
                    color="0.35", ha="left", va="center",
                    bbox=dict(fc="white", ec="none", pad=1.4))
    ax.axhline(used, color="0.55", lw=1.2, ls="--")
    _style(ax, "", "Dose (cm$^{-2}$)")
    ax.set_xlim(-0.6, 2.6)
    ax.set_ylim(8e12, 2e16)
    ax.set_xticks(range(len(order)))
    ax.set_xticklabels([s.capitalize() for s in order])
    ax.set_title("(a) Eq 8.34 threshold, against one implant",
                 fontsize=10.5, color="0.20", pad=7)
    p = Placer(ax)
    p.place("Heavy bars: dose at which a continuous\n"
            "amorphous layer forms. Dashed: the\n"
            "section 8.9 example, 5×10$^{13}$ cm$^{-2}$ at\n"
            "100 keV. Arsenic is the one that crosses,\n"
            "and would need the regrowth depth no\n"
            "source here prints.",
            target=None, fontsize=8.8, boxed=True)

    # Panel (b): why damage can be treated as instantaneous. Eq 8.33
    # against the two later timescales section 8.8 quotes.
    ax = axes[1]
    times = []
    for sp in ("boron", "phosphorus", "arsenic"):
        for e_kev in (10.0, 100.0, 200.0):
            rp_um, _ = range_statistics(sp, e_kev)
            times.append(stopping_time_s(sp, e_kev, rp_um * 1e3))
    lo, hi = min(times), max(times)
    bands = [(lo, hi, K0, "Implant stops\neq 8.33"),
             (1e-11, 1e-11, K2, "Cascade\nrecombination"),
             (1.0, 1e3, K3, "Anneal")]
    x0, x1 = 1e-14, 1e4
    for k, (a, b, shade, name) in enumerate(bands):
        y = 0.60 - 0.20 * k
        if b > a:
            ax.plot([a, b], [y, y], color=shade, lw=7.0,
                    solid_capstyle="butt")
        else:
            ax.plot([a], [y], "|", color=shade, ms=22.0, mew=3.0)
        # Anchor each label so it cannot run off the axis it sits near.
        centre = np.sqrt(a * b) if b > a else a
        frac = ((np.log10(centre) - np.log10(x0))
                / (np.log10(x1) - np.log10(x0)))
        if frac < 0.28:
            ha, xpos = "left", a
        elif frac > 0.72:
            ha, xpos = "right", b
        else:
            ha, xpos = "center", centre
        ax.annotate(name, xy=(xpos, y - 0.055), fontsize=9.0,
                    color=shade, ha=ha, va="top")
    _style(ax, "Time (s)", "", logy=False)
    ax.set_xscale("log")
    ax.set_xlim(x0, x1)
    ax.set_ylim(0.0, 1.0)
    ax.set_yticks([])
    ax.set_title("(b) Why damage is treated as instantaneous",
                 fontsize=10.5, color="0.20", pad=7)
    p = Placer(ax)
    p.place("Thirteen decades between forming the\ndamage and removing "
            "it, so every module\nhere builds the implant profile\n"
            "complete, then diffuses it.", target=None, fontsize=8.8,
            boxed=True)

    _caption(fig,
             'Damage: How Much, and How Fast',
             'Figure 14. (a) Eq 8.34 solved for dose, with nuclear '
             'stopping from the Gibbons data sheets at 100 keV and the '
             'printed critical energy density 5×10$^{23}$ eV/cm$^3$. '
             'The boron bar uses a stopping power 25 times smaller, the '
             'order the source states for a light ion. Nuclear stopping '
             'is carried at one energy only, so the axis is species '
             'rather than energy. Crossing a bar means a continuous '
             'amorphous layer forms, which puts the implant outside '
             'what eq 8.46 assumes and is why the section 8.9 example '
             'is checked against it. (b) Eq 8.33 evaluated for boron, '
             'phosphorus and arsenic at 10, 100 and 200 keV with ranges '
             'from Table 8.1, against the cascade recombination and '
             'anneal timescales quoted in section 8.8. Computed by '
             'damage.py and range_tables.py.',
             left=0.070, right=0.985, wspace=0.21)
    _save(fig, "fig14_damage.png")


FIGURES = (fig01_implant_profiles, fig02_pearson_plane,
           fig03_pearson_anchors, fig04_masking,
           fig05_predep_drivein, fig06_diffusivities,
           fig07_extrinsic, fig08_ted_closed_forms,
           fig09_ted_inversion, fig10_three_moment_paths,
           fig11_trim_measurements, fig12_electrical_readout,
           fig13_segregation, fig14_damage)


def main(outdir=None, report=None):
    """Write every figure to outdir (default: this folder) and, if given, the text report to `report`."""
    global OUT
    if outdir is not None:
        OUT = str(outdir)
    os.makedirs(OUT, exist_ok=True)
    REPORT.clear()
    for fn in FIGURES:
        fn()
        print(f"saved {fn.__name__}")
    print(f"figures written to {OUT}")
    if report is not None:
        with open(report, "w", encoding="utf-8") as fh:
            fh.write("\n".join(REPORT) + "\n")
    return list(REPORT)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Regenerate every figure (V5).")
    ap.add_argument("--outdir", default=None, help="folder for the PNGs (default: figures/)")
    ap.add_argument("--report", default=None, help="write the text report here")
    a = ap.parse_args()
    main(a.outdir, a.report)
