"""Milestone I1 parity: no numbered check is dropped in the port, and the legacy scripts still run.

The counts below are written against the code (the `check(...)` markers in each `_selftest`, which sit at
the numbered checks of the legacy `__main__` blocks), not against the spec table; see the I1 report for
where they differ from Vol I ch03.
"""
import ast
import importlib
import inspect
import re
import subprocess
import sys
from pathlib import Path

import pytest

from implant_diffusion import SELFTEST_MODULES

REPO = Path(__file__).resolve().parents[1]

# Numbered checks per module, counted in the code at the I1 port (2026-12-02).
RECORDED_COUNTS = {
    "moments": 4,        # Test 1-4 (comments; this module prints no labels)
    "profiles": 16,      # 1, 2, 3, 3b, 4, 4b-4k, 5
    "range_tables": 23,  # 1-21, 13b, 23 (no 22 in the code)
    "diffusivity": 10,
    "solver": 3,
    "ted": 7,
    "ted_anneal": 15,
    "extrinsic": 5,
    "predep": 8,
    "damage": 10,
    "masking": 9,
    "electrical": 9,
    "segregation": 10,   # 1, 2, 3, 4a, 4b, 5-9
}


def _marker_labels(module_name):
    module = importlib.import_module(f"implant_diffusion.{module_name}")
    fn = next(n for n in ast.parse(inspect.getsource(module)).body
              if isinstance(n, ast.FunctionDef) and n.name == "_selftest")
    calls = [n for n in ast.walk(fn)
             if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "check"]
    return [c.args[0].value for c in sorted(calls, key=lambda c: c.lineno)], ast.get_source_segment(
        inspect.getsource(module), fn)


def _pytest_labels(module_name):
    test_module = importlib.import_module(f"test_{module_name}")
    prefix = f"test_{module_name}_check_"
    return [name[len(prefix):] for name, obj in vars(test_module).items()
            if name.startswith(prefix) and callable(obj)]


def test_recorded_counts_cover_every_selftest_module():
    assert sorted(RECORDED_COUNTS) == sorted(SELFTEST_MODULES)
    assert len(SELFTEST_MODULES) == 13


@pytest.mark.parametrize("module_name", SELFTEST_MODULES)
def test_check_count_matches_legacy_main(module_name):
    markers, source = _marker_labels(module_name)
    assert len(markers) == len(set(markers)), "duplicate check label"
    assert len(markers) == RECORDED_COUNTS[module_name]
    assert sorted(_pytest_labels(module_name)) == sorted(markers)
    # Where the legacy block prints numbered results "(n) ...", the markers are exactly those numbers.
    printed = set(re.findall(r'print\(f?"\((\d+[a-z]?)\)', source))
    if printed:
        assert printed == set(markers)


@pytest.mark.parametrize("module_name", SELFTEST_MODULES)
def test_legacy_scripts_still_exit_zero(module_name):
    proc = subprocess.run([sys.executable, str(REPO / "scripts" / "legacy" / f"{module_name}.py")], cwd=REPO,
                          capture_output=True, text=True, timeout=600)
    assert proc.returncode == 0, proc.stderr[-2000:]
