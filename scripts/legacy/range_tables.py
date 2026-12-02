"""Legacy entry point: the code lives in src/implant_diffusion/range_tables.py.

`python scripts/legacy/range_tables.py` runs the module's numbered self-test, with the same printed output as the
flat script before milestone I1 (moved here from the repository root, D-27).
"""
import os
import sys

_SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "src")
if os.path.isdir(_SRC) and _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from implant_diffusion.range_tables import *  # noqa: E402,F403

if __name__ == "__main__":
    from implant_diffusion.range_tables import _selftest

    _selftest()
