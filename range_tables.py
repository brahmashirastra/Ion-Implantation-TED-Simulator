"""Legacy entry point (kept until I9): the code lives in src/implant_diffusion/range_tables.py.

`python3 range_tables.py` runs the module's numbered self-test, as before milestone I1.
"""
import os
import sys

_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
if os.path.isdir(_SRC) and _SRC not in sys.path:
    sys.path.insert(0, _SRC)

from implant_diffusion.range_tables import *  # noqa: E402,F403

if __name__ == "__main__":
    from implant_diffusion.range_tables import _selftest

    _selftest()
