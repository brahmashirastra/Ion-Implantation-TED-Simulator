"""
scripts/make_demos.py

Writes the three animated demos of the Vol I ch03 figure-and-demo plan into docs/figures/ as GIFs (matplotlib's
PillowWriter; Pillow comes with matplotlib). Every frame is computed by the package `implant_diffusion`; the
style is the one of scripts/make_figures.py.

  demo_ted_inversion.gif     boron 10 keV, 5e13 cm^-2 annealed at 1000 C and at 800 C for times that give both
                             anneals the same ordinary (intrinsic) Dt at every frame; with TED the colder anneal
                             moves the boron further (ted_anneal.py, figure 8.47 box model, sets icf).
  demo_masked_anneal_2d.gif  phosphorus 50 keV at an opaque mask edge (lateral source gibbons1975) spreading
                             under an inert anneal at 1000 C with the intrinsic icf diffusivity. Constant D and a
                             separable start make the 2D solution the product of two 1D finite-volume solutions
                             (depth and lateral), each from solvers.diffuse_fvm (own construction, D-28).
  demo_solver_startup.gif    the Vol I ch03 F8 box stepped with plain Crank-Nicolson (startup "none") and with the
                             default backward-Euler start-up ("giles4"), against the exact semi-discrete solution.

Run from a checkout:  python scripts/make_demos.py [--outdir DIR] [--frames N]
--frames N renders N frames per demo (default: the full set; the test suite uses a few).
"""

from __future__ import annotations

import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import make_figures as mf  # noqa: E402  (sets the shared style; adds src/ and tests/ to the path)
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.animation import FuncAnimation, PillowWriter  # noqa: E402

from implant_diffusion.diffusivity import intrinsic_diffusivity  # noqa: E402
from implant_diffusion.lateral import lateral_factor, lateral_parameter  # noqa: E402
from implant_diffusion.profiles import gaussian_profile  # noqa: E402
from implant_diffusion.range_tables import build_implant_profile, range_statistics  # noqa: E402
from implant_diffusion.solvers import Grid, diffuse_fvm  # noqa: E402
from implant_diffusion.ted_anneal import anneal_with_ted  # noqa: E402

OUT = mf.OUT
SIZE = (6.4, 3.8)
DPI = 85
FPS = 12
HOLD = 12            # frames the last picture is held before the loop restarts


def _write(fig, update, n_frames, name):
    frames = list(range(n_frames)) + [n_frames - 1] * min(HOLD, n_frames)
    anim = FuncAnimation(fig, update, frames=frames, blit=False)
    path = os.path.join(OUT, name)
    anim.save(path, writer=PillowWriter(fps=FPS), dpi=DPI)
    plt.close(fig)
    print(f"saved {name} ({os.path.getsize(path) / 1e3:.0f} kB, {n_frames} frames)")
    return path


def _foot(fig, text):
    fig.text(0.01, 0.01, text, fontsize=6.5, color=mf.FOOT_COLOR, ha="left", va="bottom")


# ---------------------------------------------------------------- 1 TED temperature inversion at equal ordinary Dt
def demo_ted_inversion(n_frames=60):
    sp, energy, dose = "boron", 10.0, 5e13
    hot_c, cold_c, t_hot_end = 1000.0, 800.0, 10.0          # the hot anneal of the Fig. 8.35 pair (examples/)
    t_cold_end = t_hot_end * intrinsic_diffusivity(sp, hot_c) / intrinsic_diffusivity(sp, cold_c)
    x = np.linspace(0.0, 0.4, 801)
    c0, _ = build_implant_profile(x, sp, energy, dose)
    rp_cm = range_statistics(sp, energy)[0] * 1e-4
    fracs = np.linspace(0.0, 1.0, n_frames + 1)[1:] ** 2
    runs = []
    for f in fracs:
        ch, ih = anneal_with_ted(x, c0, sp, hot_c, f * t_hot_end, rp_cm, dose)
        cc, ic = anneal_with_ted(x, c0, sp, cold_c, f * t_cold_end, rp_cm, dose)
        runs.append((f, ch, ih, cc, ic))

    fig, ax = plt.subplots(figsize=SIZE)
    ax.plot(x * 1e3, c0, color=mf.GREY, ls=":", label="as implanted, B 10 keV 5e13 cm$^{-2}$")
    (l_hot,) = ax.plot([], [], color=mf.RED, label=f"{hot_c:.0f} °C")
    (l_cold,) = ax.plot([], [], color=mf.BLUE, label=f"{cold_c:.0f} °C")
    ax.set_yscale("log")
    ax.set_xlim(0, 400)
    ax.set_ylim(1e16, 1e19)
    ax.set_xlabel("Depth (nm)")
    ax.set_ylabel("Concentration (cm$^{-3}$)")
    ax.legend(loc="upper right", fontsize=8)
    info = ax.text(0.98, 0.62, "", transform=ax.transAxes, ha="right", va="top", fontsize=8,
                   bbox=dict(facecolor="white", edgecolor="#d9d9d9", boxstyle="round,pad=0.3"))
    ax.set_title("TED inversion at equal ordinary Dt")
    _foot(fig, "ICF fig 8.47 box model; sets diffusivity icf, TED icf. Computed by ted_anneal.py.")

    def update(k):
        f, ch, ih, cc, ic = runs[k]
        l_hot.set_data(x * 1e3, ch)
        l_cold.set_data(x * 1e3, cc)
        tot_h = mf._e(ih["dt_enhanced_cm2"] + ih["dt_normal_cm2"])
        tot_c = mf._e(ic["dt_enhanced_cm2"] + ic["dt_normal_cm2"])
        info.set_text(f"{hot_c:.0f} °C for {f * t_hot_end:.2f} s: total Dt {tot_h} cm$^2$\n"
                      f"{cold_c:.0f} °C for {f * t_cold_end:,.0f} s: total Dt {tot_c} cm$^2$\n"
                      f"ordinary Dt of each: {mf._e(intrinsic_diffusivity(sp, hot_c) * f * t_hot_end)} cm$^2$")
        return l_hot, l_cold, info

    update(len(runs) - 1)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return _write(fig, update, len(runs), "demo_ted_inversion.gif")


# ---------------------------------------------------------------- 2 masked implant spreading in two dimensions
def demo_masked_anneal_2d(n_frames=60):
    sp, energy, dose, temp_c, t_end = "phosphorus", 50.0, 1e15, 1000.0, 1800.0
    rp, drp = range_statistics(sp, energy)
    gy = Grid.uniform(0.0, 0.40, 200)
    gx = Grid.uniform(-0.40, 0.40, 320)
    cy0 = gaussian_profile(gy.centres_um, dose, rp, drp)
    lat = lateral_parameter("gibbons1975", sp, energy)
    fx0, linfo = lateral_factor(gx.centres_um, source="gibbons1975", **lat)
    d = intrinsic_diffusivity(sp, temp_c)
    times = t_end * (np.arange(n_frames) / max(1, n_frames - 1)) ** 2
    fields = []
    for t in times:
        if t == 0.0:
            cy, fx = cy0, fx0
        else:
            cy, _ = diffuse_fvm(gy, cy0, d, t, 40)
            fx, _ = diffuse_fvm(gx, fx0, d, t, 40)
        fields.append(np.log10(np.maximum(np.outer(cy, fx), 1e10)))

    fig, ax = plt.subplots(figsize=SIZE)
    levels = np.arange(15.0, 20.51, 0.5)
    xs, ys = gx.centres_um * 1e3, gy.centres_um * 1e3
    state = {"cf": ax.contourf(xs, ys, fields[0], levels=levels, cmap="Blues", extend="both")}
    cbar = fig.colorbar(state["cf"], ax=ax, pad=0.02)
    cbar.set_label("log$_{10}$ C (cm$^{-3}$)")
    ax.axvspan(xs[0], 0.0, ymax=0.03, color="black")
    ax.text(-390, 12, "mask (x < 0)", fontsize=8, color="black", va="top")
    ax.set_xlim(-400, 400)
    ax.set_ylim(400, 0)
    ax.set_xlabel("Lateral position x (nm)")
    ax.set_ylabel("Depth y (nm)")
    ax.grid(False)
    title = ax.set_title("")
    _foot(fig, f"P {energy:.0f} keV 1e15 cm$^{{-2}}$ (Table 8.1); lateral gibbons1975, $\\sigma_x$ "
               f"{linfo['sigma_x_um'] * 1e3:.1f} nm; D icf. Red: 1e17 cm$^{{-3}}$. lateral.py, solvers/fvm.py.")

    def update(k):
        for coll in list(ax.collections):
            if coll is state["cf"] or getattr(coll, "_demo", False):
                coll.remove()
        state["cf"] = ax.contourf(xs, ys, fields[k], levels=levels, cmap="Blues", extend="both")
        line = ax.contour(xs, ys, fields[k], levels=[17.0], colors=[mf.RED], linewidths=1.2)
        line._demo = True
        title.set_text(f"Masked implant, {temp_c:.0f} °C anneal, t = {times[k] / 60:4.1f} min")
        return ()

    update(len(fields) - 1)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return _write(fig, update, len(fields), "demo_masked_anneal_2d.gif")


# ---------------------------------------------------------------- 3 solver start-up on a sharp box
def demo_solver_startup(n_frames=48):
    d = 1.0 * mf.D_UM2_PER_S_IN_CM2_S
    grid = Grid.from_faces(mf.f8_faces_um())
    c0 = mf.f8_box(grid.centres_um)
    dt = mf.F8_T / 4.0
    steps = [0] + list(range(2, n_frames + 1))[: max(0, n_frames - 1)]
    frames = []
    for k in steps:
        if k == 0:
            frames.append((0, c0, c0, c0))
            continue
        t = k * dt
        exact = mf.semi_discrete_exact(grid.faces_um, c0, d, t)
        cn, _ = diffuse_fvm(grid, c0, d, t, k, startup="none")
        be, _ = diffuse_fvm(grid, c0, d, t, k, startup="giles4")
        frames.append((k, exact, cn, be))

    xc = grid.centres_um
    fig, ax = plt.subplots(figsize=SIZE)
    (l_ex,) = ax.plot([], [], color=mf.GREY, lw=3.0, alpha=0.55, label="exact semi-discrete")
    (l_cn,) = ax.plot([], [], color=mf.RED, marker=".", ms=3, label="none (plain Crank-Nicolson)")
    (l_be,) = ax.plot([], [], color=mf.BLUE, marker=".", ms=3, label="giles4 (default start-up)")
    ax.axhline(0.0, color="black", lw=0.7)
    ax.set_xlim(-0.1, 0.1)
    ax.set_ylim(-0.15, 1.05)
    ax.set_xlabel("Position (arb.)")
    ax.set_ylabel("C / C$_0$")
    ax.legend(loc="upper right", fontsize=8)
    title = ax.set_title("")
    _foot(fig, "Vol I ch03 F8 problem: graded grid, 78 cells, D = 1, step T/4. giles2006 start-up. solvers/fvm.py.")

    def update(i):
        k, exact, cn, be = frames[i]
        l_ex.set_data(xc, exact)
        l_cn.set_data(xc, cn)
        l_be.set_data(xc, be)
        title.set_text(f"Sharp box, step {k}: min C {cn.min():+.3f} (none), {max(be.min(), 0.0):+.3f} (giles4)")
        return l_ex, l_cn, l_be

    update(len(frames) - 1)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    return _write(fig, update, len(frames), "demo_solver_startup.gif")


DEMOS = (demo_ted_inversion, demo_masked_anneal_2d, demo_solver_startup)


def main(outdir=None, frames=None):
    global OUT
    if outdir is not None:
        OUT = str(outdir)
    os.makedirs(OUT, exist_ok=True)
    paths = []
    for fn in DEMOS:
        paths.append(fn() if frames is None else fn(max(3, int(frames))))
    return paths


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Render the animated demos (GIF).")
    ap.add_argument("--outdir", default=None, help="folder for the GIFs (default: docs/figures/)")
    ap.add_argument("--frames", type=int, default=None, help="frames per demo (default: full set)")
    a = ap.parse_args()
    main(a.outdir, a.frames)
