"""The journal figure style shared with the oxidation repo (src/implant_diffusion/paperstyle.py, D-30).

Importing it costs nothing; without LaTeX it falls back to matplotlib's Computer Modern, and the strings that
`text()` and `setname()` make draw in that mode; with LaTeX they are escaped for it. The LaTeX test runs only where
LaTeX and cm-super are installed (not in CI).
"""
import subprocess
import sys

import pytest

from implant_diffusion import paperstyle


def test_import_does_not_load_matplotlib():
    code = "import sys, implant_diffusion.paperstyle; print('matplotlib' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"


def test_fallback_uses_computer_modern():
    matplotlib = pytest.importorskip("matplotlib")
    assert paperstyle.apply(usetex=False) is False
    assert matplotlib.rcParams["mathtext.fontset"] == "cm"
    assert not matplotlib.rcParams["text.usetex"] and not paperstyle.usetex()


def test_fallback_strings_draw():
    pytest.importorskip("matplotlib")
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    paperstyle.apply(usetex=False)
    fig = Figure(figsize=paperstyle.figsize())
    FigureCanvasAgg(fig)
    ax = fig.add_subplot()
    ax.plot([0, 1], [0, 1], label=paperstyle.setname("massoud_1985"))
    ax.set_xlabel(paperstyle.text("a_b 5%") + r" ($\mu$m)")
    ax.legend()
    paperstyle.panel_label(ax, "a")
    fig.canvas.draw()


def test_usetex_escapes():
    if not paperstyle.latex_available():
        pytest.skip("LaTeX not installed (the fallback is tested above)")
    paperstyle.apply(usetex=True)
    try:
        assert paperstyle.text("a_b 5%") == r"a\_b 5\%"
        assert paperstyle.text(r"x_1 $x_1$ 5%") == r"x\_1 $x_1$ 5\%"
        assert paperstyle.setname("massoud_1985") == r"\texttt{massoud\_1985}"
    finally:
        paperstyle.apply(usetex=False)
