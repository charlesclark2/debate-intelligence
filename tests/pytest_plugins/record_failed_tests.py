"""Name each failing test in a file the moment it fails, for the script that may stop the run (v1-e41-t44).

pytest names its failures in the summary at the end, which a run stopped at its time limit never
reaches. `scripts/hard_stop.py` names a file in the environment variable HARD_STOP_FAILED_TESTS; this
plugin adds a line to it for each test that fails, in setup, call or teardown, and for each file that
cannot be collected, and hard_stop.py prints the lines if it stops the run. Without the variable the
plugin does nothing.

* A run starts with an empty line. It tells hard_stop.py that a pytest run is reporting, so that "no
  test had failed" is never said of a command that was not pytest, and it ends a line that an earlier
  run (`scripts/affected_tests.py --run --slow` makes two) was stopped in the middle of.
* Under pytest-xdist the controller alone writes: its workers' reports all reach it.
* The variable is taken out of the environment before a test runs or a worker starts, so a pytest run
  that a test starts cannot write its made-up failures here.
* The file stays open for the whole run, because a test's report arrives while its fixtures may still
  have replaced `open` or the working directory. A fault in writing it never fails a run.
"""

from __future__ import annotations

import contextlib
import os
from typing import TextIO

import pytest

FAILED_TESTS = "HARD_STOP_FAILED_TESTS"


class FailedTestsRecorder:
    def __init__(self, file: TextIO) -> None:
        self.file = file
        self.named: set[str] = set()
        self.write("")

    def write(self, line: str) -> None:
        with contextlib.suppress(OSError):
            self.file.write(f"{line}\n")  # line-buffered, so on disk when this returns

    def name_if_failed(self, report: pytest.TestReport | pytest.CollectReport) -> None:
        # Once, for a test whose call and teardown both fail, or a file no xdist worker can collect.
        if report.failed and report.nodeid not in self.named:
            self.named.add(report.nodeid)
            self.write(report.nodeid)

    def pytest_runtest_logreport(self, report: pytest.TestReport) -> None:
        self.name_if_failed(report)

    def pytest_collectreport(self, report: pytest.CollectReport) -> None:
        self.name_if_failed(report)

    def pytest_unconfigure(self) -> None:
        with contextlib.suppress(OSError):
            self.file.close()


def pytest_configure(config: pytest.Config) -> None:
    path = os.environ.pop(FAILED_TESTS, None)
    if path is None or hasattr(config, "workerinput"):
        return
    with contextlib.suppress(OSError):
        file = open(path, "a", encoding="utf-8", errors="backslashreplace", buffering=1)  # noqa: SIM115
        config.pluginmanager.register(FailedTestsRecorder(file), "record_failed_tests_recorder")
