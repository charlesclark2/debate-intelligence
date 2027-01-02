"""Counting one `find` or `search --auto-cut`: the report's `stages`, and one line in a file (v1-e43-t02).

:func:`counting` measures a command from its start to its end, and adds one line of counts to
`<data dir>/find-stages/YYYY-MM.jsonl`, by the UTC month. What a line holds, and that it holds no words, is
:class:`~debate_core.application.find_stages.FindLine`'s. `scripts/add_up_finds.py` adds many of them up. A
find that wrote a report has the same line there, as `stages`. One that found nothing, whose search failed or
that ended on an error has the line alone.

Counting never changes a find. A line that can't be written is a warning on stderr, and the command ends as it
would have. A usage error is not a find, and leaves no line. `daily --auto-cut` is not counted.
"""

from __future__ import annotations

import fcntl
import os
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path
from typing import Final

import typer

from debate_cli import package_version
from debate_cli.context import CliContext
from debate_cli.exit_codes import ExitCode
from debate_core.application.batch_cut_service import BatchReport
from debate_core.application.find_meter import FindMeter, measuring
from debate_core.application.find_stages import (
    INTERRUPTED,
    NOT_RECORDED,
    NOTHING_FOUND,
    SEARCH_FAILED,
    UNEXPECTED_ERROR,
    ArticleCounts,
    FindCommand,
    FindLine,
    count_articles,
    find_line,
)
from debate_core.application.query_expansion import UnknownExpansionChoice

__all__ = ["FIND_STAGES_DIRECTORY", "FindCount", "counting"]

FIND_STAGES_DIRECTORY: Final = "find-stages"
"""The directory of the lines, in the data directory."""


class FindCount:
    """One command being counted."""

    def __init__(self, cli: CliContext, command: FindCommand, meter: FindMeter) -> None:
        self._cli = cli
        self._command: FindCommand = command
        self._meter = meter
        self.topic: str | None = None
        """The topic's id, once the command knows it is one."""
        self.left_out_for_age: int | None = None
        """How many older articles `find` left out for its date, 0 with none; None when it was not said."""
        self.line: FindLine | None = None

    def walked(self, report: BatchReport, *, found: int, short_text_characters: int) -> object:
        """The report's `stages`: the line of a find whose walk over `found` results is over."""
        counts = count_articles(report.entries, found=found, short_text_characters=short_text_characters)
        self._end(report.stop_reason.value, counts)
        return NOT_RECORDED if self.line is None else self.line.model_dump(mode="json")

    def found_nothing(self, exit_code: ExitCode) -> None:
        """The search gave nothing to cut, for the reason `exit_code` says."""
        self._end(
            NOTHING_FOUND if exit_code is ExitCode.NO_RESULTS else SEARCH_FAILED,
            count_articles((), found=0, short_text_characters=0),
        )

    def failed(self, ending: str) -> None:
        """The command ended in a way its report can't tell. What its articles became is not recorded."""
        self._end(ending, None)

    def _end(self, ended: str, articles: ArticleCounts | None) -> None:
        try:
            self.line = find_line(
                command=self._command,
                day=self._cli.services.clock()().date(),
                topic=self.topic,
                tool=package_version(),
                ended=ended,
                articles=articles,
                measured=self._meter.finished(),
                command_usd=self._cli.services.run_spend().usd(),
                left_out_for_age=self.left_out_for_age,
            )
        except Exception:
            self.line = None

    def save(self) -> None:
        """Add the line to its month's file, or say on stderr that it could not be added."""
        try:
            if self.line is None:
                raise ValueError("no line")
            directory = self._cli.services.settings.storage.data_dir / FIND_STAGES_DIRECTORY
            _append(directory / f"{self.line.date:%Y-%m}.jsonl", self.line.model_dump_json())
        except Exception as problem:
            self._cli.output.note(
                f"Warning: this find's counts were not saved ({type(problem).__name__}). "
                "Nothing else about it changed."
            )


@contextmanager
def counting(cli: CliContext, command: FindCommand) -> Generator[FindCount]:
    """Count what runs in the block as one find, and save its line however the find ends."""
    with measuring(FindMeter()) as meter:
        count = FindCount(cli, command, meter)
        try:
            yield count
        except typer.Exit:
            count.save()
            raise
        except (typer.TyperException, UnknownExpansionChoice):
            raise
        except KeyboardInterrupt:
            count.failed(INTERRUPTED)
            count.save()
            raise
        except Exception:
            count.failed(UNEXPECTED_ERROR)
            count.save()
            raise
        else:
            count.save()


def _append(path: Path, line: str) -> None:
    """Add `line` in one write under a lock, so two finds at once never mix theirs."""
    path.parent.mkdir(parents=True, exist_ok=True)
    left = (line + "\n").encode()
    descriptor = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
    try:
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        while left:
            left = left[os.write(descriptor, left) :]
    finally:
        os.close(descriptor)
