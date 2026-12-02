"""Run a module's legacy numbered self-test once and report each numbered check separately.

Milestone I1 (specs/I1_package_pytest.md). Each module keeps its legacy `__main__` self-test, unchanged in
content, as `_selftest(check)`; `check(label)` is called as each numbered check starts. The self-test runs
once per pytest session and module. A check passes when the run went past it without an exception; the
check in which an exception was raised re-raises it; checks after that point report that they never ran.
The assertions and tolerances therefore stay exactly as written in the module (no copy to drift).
"""
from __future__ import annotations

import importlib

import pytest

_RUNS: dict[str, SelftestRun] = {}


class SelftestRun:
    def __init__(self, module_name: str):
        self.module_name = module_name
        self.reached: list[str] = []
        self.failed_in: str | None = None
        self.exc: BaseException | None = None
        module = importlib.import_module(f"implant_diffusion.{module_name}")
        try:
            module._selftest(check=self.reached.append)
        except Exception as exc:  # recorded and re-raised by the check it belongs to
            self.failed_in = self.reached[-1] if self.reached else None
            self.exc = exc

    def assert_check_passed(self, label: str) -> None:
        if self.exc is not None and self.failed_in == label:
            raise self.exc
        if label not in self.reached:
            where = "before the first check" if self.failed_in is None else f"in check {self.failed_in}"
            pytest.fail(f"{self.module_name} check {label} never ran: the self-test stopped {where} "
                        f"with {self.exc!r}")


def selftest_run(module_name: str) -> SelftestRun:
    if module_name not in _RUNS:
        _RUNS[module_name] = SelftestRun(module_name)
    return _RUNS[module_name]
