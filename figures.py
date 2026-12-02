"""Legacy entry point (kept until I9): the code lives in src/implant_diffusion/figures.py.

`python3 figures.py` regenerates the PNGs in ./figures next to this file, as before milestone I1.
Needs matplotlib (`pip install -e .[plot]`).
"""
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = os.path.join(_HERE, "src")
if os.path.isdir(_SRC) and _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from implant_diffusion import figures as _figures  # noqa: E402
from implant_diffusion.figures import *  # noqa: E402,F403

if __name__ == "__main__":
    _figures.OUT = os.path.join(_HERE, "figures")
    _figures.main()
