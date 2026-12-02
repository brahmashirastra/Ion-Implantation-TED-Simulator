"""Locked physical constants with explicit modes (milestone I2, specs/I2_constants_modes.md).

Two modes (Vol I ch01 tab:suite:modes):

  exact          default. k_B = 8.617333262e-5 eV/K (CODATA 2022), T_K = T_C + 273.15.
  book_examples  k_B = 8.617e-5 eV/K, T_K = T_C + 273.0, the arithmetic of the ICF worked examples
                 (the Table 7.3 example writes k(1000 + 273)). Used only where a check reproduces a
                 printed example (D-4).

`devsim_parity` is a device-repo mode and is refused here. An unknown mode name raises.

A run reads its mode once: code that is not inside a `mode(...)` block uses the default; inside a block
every call sees that block's mode. Opening a block of another mode inside it is mixing modes within one
run and raises `ConstantsModeError`. The values are frozen; the mode is printed by `banner()` and written
to the export sidecar by `sidecar_block()` (I9).

Sources and status words: PROVENANCE.md, "constants.py".
"""
from __future__ import annotations

import contextlib
import contextvars
from dataclasses import dataclass
from types import MappingProxyType


@dataclass(frozen=True)
class ConstantsSet:
    """One mode's constants. Frozen: a value cannot be changed after import."""

    mode: str
    k_b_ev: float  # Boltzmann constant, eV/K
    t0_k: float    # Celsius-to-kelvin offset, K
    source: str


EXACT = ConstantsSet(
    mode="exact",
    k_b_ev=8.617333262e-5,
    t0_k=273.15,
    source="k_B codata2022 p1 (registry fund.kB.eV_K.exact); T0 Vol I ch01 tab:suite:modes (fund.T0.exact)",
)
BOOK_EXAMPLES = ConstantsSet(
    mode="book_examples",
    k_b_ev=8.617e-5,
    t0_k=273.0,
    source="k_B plummer2023icf (registry fund.kB.eV_K.book); T0 Vol I ch01 tab:suite:modes (fund.T0.book)",
)

MODES = MappingProxyType({EXACT.mode: EXACT, BOOK_EXAMPLES.mode: BOOK_EXAMPLES})
DEFAULT_MODE = EXACT.mode
REFUSED_MODES = MappingProxyType({
    "devsim_parity": "devsim_parity is a device-repo mode (Vol I ch01 tab:suite:modes); refused in the implant repo",
})


class ConstantsModeError(ValueError):
    """Unknown or refused mode name, or two modes mixed within one run."""


_ACTIVE: contextvars.ContextVar[str | None] = contextvars.ContextVar("implant_diffusion_constants_mode",
                                                                      default=None)


def resolve(name: str) -> ConstantsSet:
    """The constants of the named mode; refused and unknown names raise."""
    if name in REFUSED_MODES:
        raise ConstantsModeError(REFUSED_MODES[name])
    if name not in MODES:
        raise ConstantsModeError(f"unknown constants mode {name!r}; accepted: {', '.join(MODES)}")
    return MODES[name]


def active() -> ConstantsSet:
    """The constants of the current run: the enclosing `mode(...)` block, else the default."""
    return MODES[_ACTIVE.get() or DEFAULT_MODE]


@contextlib.contextmanager
def mode(name: str):
    """Run the enclosed code in one constants mode. Nesting another mode inside is refused."""
    chosen = resolve(name)
    current = _ACTIVE.get()
    if current is not None and current != chosen.mode:
        raise ConstantsModeError(f"constants mode {current!r} is active; mixing it with {chosen.mode!r} "
                                 "within one run is refused")
    token = _ACTIVE.set(chosen.mode)
    try:
        yield chosen
    finally:
        _ACTIVE.reset(token)


def banner() -> str:
    """One line naming the active mode and its values, printed on every run."""
    c = active()
    return f"constants mode: {c.mode} (k_B = {c.k_b_ev!r} eV/K, T_K = T_C + {c.t0_k!r})"


def sidecar_block() -> dict:
    """The `constants` block of the export sidecar (Vol I ch01 sidecar example; written by I9)."""
    c = active()
    return {"mode": c.mode, "k_B_eV_per_K": c.k_b_ev, "T0_K": c.t0_k}
