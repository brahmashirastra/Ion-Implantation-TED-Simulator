"""The notebook plot functions (src/implant_diffusion/interactive.py, D-29): each returns a matplotlib Figure, its
numbers come from the package, and a refused combination comes back as a readable figure, not a traceback."""
import ast
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from implant_diffusion import interactive as ix

pytest.importorskip("matplotlib")
from matplotlib.figure import Figure  # noqa: E402

from implant_diffusion.range_tables import build_implant_profile  # noqa: E402
from implant_diffusion.ted_anneal import anneal_with_ted  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize("name", ix.FUNCTIONS)
def test_returns_figure(name):
    fig = getattr(ix, name)()
    assert isinstance(fig, Figure) and fig.axes
    assert not hasattr(fig, "refusal"), getattr(fig, "refusal", "")


def test_implant_profile_numbers_are_the_package_numbers():
    fig = ix.implant_profile(species="boron", energy_kev=40.0, dose_cm2=1e15)
    x, c = fig.profile
    c_pkg, _ = build_implant_profile(x, "boron", 40.0, 1e15)
    assert np.array_equal(c, c_pkg)
    assert np.allclose(fig.axes[0].lines[-1].get_ydata(), c_pkg, rtol=0, atol=0)


def test_ted_anneal_default_reproduces_the_inversion():
    # The ICF figure 8.35 claim (also tests/test_recipe.py): the colder, longer anneal moves boron further.
    fig = ix.ted_anneal()
    cold, hot = fig.axes[0].lines[1].get_ydata(), fig.axes[0].lines[2].get_ydata()
    x = fig.axes[0].lines[1].get_xdata()
    assert ix._crossing(x, cold, 1e17) > ix._crossing(x, hot, 1e17)
    x_um, rp_um, _ = ix._depth_grid("boron", 10.0)
    c0, _ = build_implant_profile(x_um, "boron", 10.0, 5e13)
    c_pkg, _ = anneal_with_ted(x_um, c0, "boron", 800.0, 120.0, rp_um * 1e-4, 5e13)
    assert np.allclose(cold, c_pkg, rtol=1e-12, atol=0)


def test_electrical_readout_default_is_the_well_design_example():
    # regression: 867 ohm/sq with caughey_thomas1967 (fig16 and the electrical self-test)
    assert round(ix.electrical_readout().result["rs_ohm_sq"]) == 867
    assert ix.electrical_readout(model="masetti1983").result["model"] == "masetti1983"


def test_solver_without_startup_rings():
    assert ix.solver_startup(n_steps=4, startup="none").axes[0].lines[2].get_ydata().max() > \
        ix.solver_startup(n_steps=4, startup="giles4").axes[0].lines[2].get_ydata().max()


@pytest.mark.parametrize("call", [
    lambda: ix.implant_profile(energy_kev=5.0),                     # below Table 8.1
    lambda: ix.implant_profile(energy_kev=200.0, model="edgeworth"),  # past the Edgeworth limit
    lambda: ix.pearson_shape(gamma=0.0, beta=1.5),                   # below the bell-shape floor
    lambda: ix.masked_implant(lateral_source="placeholder"),          # no source
    lambda: ix.solver_startup(n_steps=1, startup="giles4"),           # start-up needs two steps
    lambda: ix.electrical_readout(model="constant"),
])
def test_refusals_become_figures(call):
    fig = call()
    assert isinstance(fig, Figure) and "Refused" in fig.axes[0].texts[0].get_text()
    assert fig.refusal


def test_out_of_range_sets_are_listed_not_drawn():
    fig = ix.diffusivity_sets(species="boron", temp_c=1100.0)
    assert any(r.startswith("haddara2000") for r in fig.refused)
    assert any("haddara2000" in n for n in fig.notes)


def test_second_hand_source_is_flagged():
    fig = ix.masked_implant(lateral_source="hobler1987")
    assert any("C-41" in n for n in fig.notes)


def test_style_matches_make_figures():
    sys.path.insert(0, str(ROOT / "scripts"))
    import make_figures
    assert ix.STYLE == make_figures.STYLE and ix.PALETTE == make_figures.PALETTE


def test_import_does_not_load_matplotlib():
    code = "import sys, implant_diffusion.interactive; print('matplotlib' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"


def test_only_interactive_imports_matplotlib_and_only_inside_functions():
    pkg = ROOT / "src" / "implant_diffusion"
    for path in sorted(pkg.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        top = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
        names = [a.name for n in top for a in n.names] + [n.module or "" for n in top if isinstance(n, ast.ImportFrom)]
        assert not any(m.startswith("matplotlib") for m in names), f"{path.name} imports matplotlib at module level"
        if path.name != "interactive.py":
            assert "matplotlib" not in path.read_text(encoding="utf-8"), path.name
