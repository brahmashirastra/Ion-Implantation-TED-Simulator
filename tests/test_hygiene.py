"""Milestone I1, gate V1: no parameter literal outside a registry.

Registry, until the I2 constants module exists: the module-level UPPER_CASE constants and tables of each
physics module, each ledgered in PROVENANCE.md. A parameter literal is a float literal with three or more
significant digits (e.g. 273.0, 8.617e-5); one- and two-digit literals are unit factors, grid settings and
equation coefficients. The test walks function and class bodies of src/implant_diffusion (not the
`_selftest` blocks, which hold test data, and not figures.py, a plot script whose conditions PROVENANCE
ledgers under "figures.py") and module-level code outside UPPER_CASE assignments. Design choice (D-11).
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
    for path in sorted(PKG.glob("*.py")):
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
