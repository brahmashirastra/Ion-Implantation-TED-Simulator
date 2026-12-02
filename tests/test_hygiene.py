"""Milestones I1 and I2, gate V1: no parameter literal outside a registry.

Registry: the locked constants module `constants.py` (I2) for k_B and the kelvin offset of every mode, and
the module-level UPPER_CASE constants and tables of each physics module, each ledgered in PROVENANCE.md.
A parameter literal is a float literal with three or more significant digits (e.g. 273.0, 8.617e-5);
one- and two-digit literals are unit factors, grid settings and equation coefficients. The test walks
function and class bodies of src/implant_diffusion and, since I6, its subpackages (not the `_selftest`
blocks, which hold test data, and not figures.py, a plot script whose conditions PROVENANCE ledgers under
"figures.py") and module-level code outside UPPER_CASE assignments. Design choice (D-11, D-20).

Since I2 (D-12) a second test scans every statement of every module, UPPER_CASE assignments and
self-tests included: the k_B and T0 values of any constants mode may be written only in constants.py, and
the pre-I2 names `K_B_EV` and `KELVIN_OFFSET_BOOK` are gone.
"""
import ast
import re
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "src" / "implant_diffusion"

# Equation coefficients with three digits, each with its equation (not parameters; nothing to register).
EQUATION_COEFFICIENTS = {
    ("profiles.py", "0.512"): "Gibbons eq 4.6b, gamma = 2 d (0.8 - 0.256 d^2), as polynomial 2 x 0.256",
}


def _significant_digits(text):
    mantissa = re.split(r"[eE]", text)[0].replace(".", "").replace("_", "")
    return len(mantissa.strip("0"))


def _float_literals(node, source):
    for n in ast.walk(node):
        if isinstance(n, ast.Constant) and isinstance(n.value, float) and not isinstance(n.value, bool):
            text = ast.get_source_segment(source, n)
            if text is not None and _significant_digits(text) >= 3:
                yield n.lineno, text


def _is_registry_assignment(stmt):
    targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target] if isinstance(
        stmt, ast.AnnAssign) else []
    names = [t.id for t in targets if isinstance(t, ast.Name)]
    return bool(names) and all(name.isupper() for name in names)


def test_no_parameter_literals_outside_registry():
    found = []
    for path in sorted(PKG.rglob("*.py")):
        if path.name in ("figures.py", "__init__.py"):
            continue
        source = path.read_text()
        for stmt in ast.parse(source).body:
            if isinstance(stmt, ast.FunctionDef) and stmt.name == "_selftest":
                continue
            if _is_registry_assignment(stmt):
                continue
            if isinstance(stmt, ast.If) and isinstance(stmt.test, ast.Compare):  # if __name__ == "__main__"
                continue
            for lineno, text in _float_literals(stmt, source):
                if (path.name, text) not in EQUATION_COEFFICIENTS:
                    found.append(f"{path.name}:{lineno}: {text}")
    assert found == []


CONSTANTS_MODULE = "constants.py"
RETIRED_NAMES = ("K_B_EV", "KELVIN_OFFSET_BOOK")


def _mode_constant_values():
    from implant_diffusion import constants
    values = set()
    for c in constants.MODES.values():
        values.update((c.k_b_ev, c.t0_k))
    return values


def test_kb_and_kelvin_offset_only_in_constants_module():
    values = _mode_constant_values()
    found = []
    for path in sorted(PKG.rglob("*.py")):
        source = path.read_text()
        tree = ast.parse(source)
        for n in ast.walk(tree):
            if path.name != CONSTANTS_MODULE and isinstance(n, ast.Constant) and isinstance(
                    n.value, (int, float)) and not isinstance(n.value, bool) and n.value in values:
                found.append(f"{path.name}:{n.lineno}: {ast.get_source_segment(source, n)}")
            if isinstance(n, ast.Name) and n.id in RETIRED_NAMES:
                found.append(f"{path.name}:{n.lineno}: {n.id}")
            if isinstance(n, ast.alias) and n.name in RETIRED_NAMES:
                found.append(f"{path.name}: import {n.name}")
    assert found == []
