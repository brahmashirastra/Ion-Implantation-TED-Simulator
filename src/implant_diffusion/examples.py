"""The example recipes shipped inside the package (copies of the files in the repository's `examples/` folder,
kept identical by tests/test_examples_packaged.py), so an installed wheel carries them too (D-29):

    from implant_diffusion import examples
    examples.names()                 # the shipped file names
    examples.path(examples.names()[0])

There is still no recipe loader in the package (D-22); reading a file needs PyYAML, which is not a dependency.
"""
from __future__ import annotations

from importlib import resources
from pathlib import Path


def _folder():
    return resources.files("implant_diffusion").joinpath("data/examples")


def names() -> list[str]:
    """File names of the shipped example recipes."""
    return sorted(p.name for p in _folder().iterdir() if p.name.endswith(".yaml"))


def path(name: str) -> Path:
    """Filesystem path of one shipped example recipe; an unknown name raises ValueError listing the shipped ones."""
    if name not in names():
        raise ValueError(f"no shipped example {name!r}; shipped: {', '.join(names())}")
    return Path(str(_folder().joinpath(name)))
