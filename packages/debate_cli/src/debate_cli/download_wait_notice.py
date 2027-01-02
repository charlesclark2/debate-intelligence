"""The one line a stopped command prints while it waits for a download (`v1-e32-t74`).

A cancelled download waits for its thread (:mod:`debate_core.integrations.cancelled_downloads`), which on a
dead network can take minutes. The root callback gives the container one :class:`DownloadWaitNotice` for the
command, the container gives it to every S3 store it builds, and each download still waited for after a few
seconds calls it.
"""

from __future__ import annotations

from contextlib import suppress
from typing import Final

from debate_cli.output import CliOutput

__all__ = ["STILL_WAITING", "DownloadWaitNotice"]

STILL_WAITING: Final = (
    "Stopping: waiting for a download that had already started to end, so that it leaves no file behind. "
    "On a dead network this can take several minutes."
)


class DownloadWaitNotice:
    """Writes :data:`STILL_WAITING` to stderr the first time it is called, and nothing after that."""

    def __init__(self, output: CliOutput) -> None:
        self._output = output
        self._said = False

    def __call__(self) -> None:
        if self._said:
            return
        self._said = True
        # A closed terminal window is one thing that stops a command, and its stderr is gone: Rich raises
        # SystemExit for a broken pipe. Neither may end the wait.
        with suppress(OSError, SystemExit):
            self._output.note(STILL_WAITING)
