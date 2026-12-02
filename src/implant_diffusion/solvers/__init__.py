"""Diffusion solvers (milestone I6, specs/I6_fvm_solver.md).

`diffuse_legacy` is the explicit FTCS solver of `solver.py` (ICF eqs 7.37-7.38; uniform grid, mirror ends),
kept unchanged as the verification reference. `diffuse_fvm` is the graded finite-volume Crank-Nicolson solver
with the backward-Euler start-up (`fvm.py`).
"""

from ..solver import diffuse as diffuse_legacy
from .fvm import (
    BC_KINDS,
    DEFAULT_STARTUP,
    PICARD_MAX_ITER,
    PICARD_REL_TOL,
    STARTUP_HALF_STEPS,
    Grid,
    PicardNotConvergedError,
    diffuse_fvm,
)

__all__ = [
    "BC_KINDS", "DEFAULT_STARTUP", "PICARD_MAX_ITER", "PICARD_REL_TOL", "STARTUP_HALF_STEPS", "Grid",
    "PicardNotConvergedError", "diffuse_fvm", "diffuse_legacy",
]
