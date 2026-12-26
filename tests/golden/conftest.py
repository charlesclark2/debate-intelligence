"""`--update-goldens`, and the golden case each golden DOCX test is run for (`v1-e09-t02`).

`uv run pytest tests/golden --update-goldens` rewrites, by replay, every `expected.docx` whose replay
no longer matches it (`tests/golden/golden_replay.py`), then runs the tests against what it wrote. It
writes once, in pytest's controlling process, before any test runs, so xdist's workers only read. It
refuses with a usage error, before writing anything, when `CI` is set: goldens are never rewritten in
CI (the spec's forbidden list), and the coach reviews every rewrite in the pull request
(`tests/golden/README.md`).

`--golden-fixtures` (hidden) points both the update and the tests at another corpus folder; the
update flow's own tests use it on a copy, so a broken guard writes only there.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import pytest
from tests.golden import golden_replay

_REWRITES = pytest.StashKey[list[golden_replay.Rewrite]]()


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("golden DOCX")
    group.addoption(
        "--update-goldens",
        action="store_true",
        default=False,
        help="rewrite every golden expected.docx whose replay differs (refused when CI is set)",
    )
    group.addoption("--golden-fixtures", type=Path, default=None, help=argparse.SUPPRESS)


def fixtures_dirs(config: pytest.Config) -> tuple[Path, ...]:
    chosen = config.getoption("golden_fixtures", default=None)
    if chosen is not None:
        return (Path(chosen),)
    return (golden_replay.FIXTURES_DIR, golden_replay.KRITIK_FIXTURES_DIR)


def pytest_configure(config: pytest.Config) -> None:
    if not config.getoption("update_goldens", default=False):
        return
    refusal = golden_replay.ci_refusal(os.environ)
    if refusal is not None:
        raise pytest.UsageError(refusal)
    if hasattr(config, "workerinput"):
        return
    config.stash[_REWRITES] = [
        rewrite
        for folder in fixtures_dirs(config)
        for rewrite in golden_replay.update_goldens(folder, os.environ)
    ]


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter, config: pytest.Config) -> None:
    rewrites = config.stash.get(_REWRITES, None)
    if rewrites is None:
        return
    terminalreporter.section("golden DOCX rewrites")
    if not rewrites:
        terminalreporter.write_line("no expected.docx rewritten: every replay matches")
        return
    for rewrite in rewrites:
        terminalreporter.write_line(f"rewrote {rewrite.case_id}/expected.docx")
        for difference in rewrite.found:
            terminalreporter.write_line(f"  {rewrite.case_id}: {difference}")
    terminalreporter.write_line(
        f"{len(rewrites)} expected.docx rewritten: the coach reviews each in the pull request"
    )


def pytest_generate_tests(metafunc: pytest.Metafunc) -> None:
    if "golden_case" in metafunc.fixturenames:
        cases = [
            case for folder in fixtures_dirs(metafunc.config) for case in golden_replay.golden_cases(folder)
        ]
        metafunc.parametrize("golden_case", cases, ids=[case.name for case in cases])
