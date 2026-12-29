"""The cut worker's log: its own lines and no library's (`v1-e42-t02`, the PM's ruling Q12).

No log line may hold a student's sentence, their link, an article's title or a word of a card. The worker's
own lines hold a job id, a stage, a code, a token count or an exception's type. The libraries under it make
no such promise: the fetcher names hosts, httpx writes whole URLs, and a validation error quotes what it
refused. So one handler writes :data:`OWN_LOGGERS` and drops everything else, and drops the traceback a line
may carry, because a traceback ends with the exception's message.
"""

from __future__ import annotations

import logging
from typing import Final, TextIO

__all__ = ["OWN_LOGGERS", "configure_worker_logging"]

OWN_LOGGERS: Final = (
    "debate_workers",
    "debate_core.application.cut_jobs",
    "debate_core.application.budget",
)
"""The loggers, with everything under them, whose lines are written. The budget guard's one line names a
prompt, a model and two token counts (`v1-e42-t25`)."""


class _WorkerLogHandler(logging.StreamHandler[TextIO]):
    """The one handler a worker process has."""

    def filter(self, record: logging.LogRecord) -> bool:
        return any(record.name == own or record.name.startswith(f"{own}.") for own in OWN_LOGGERS)

    def format(self, record: logging.LogRecord) -> str:
        return f"{record.levelname} {record.name}: {record.getMessage()}"


def configure_worker_logging(stream: TextIO | None = None) -> None:
    """Make the root logger write only the worker's own lines, at INFO and above.

    It replaces the handlers Lambda's runtime installed, which would write every library's. Calling it
    again changes nothing.
    """
    root = logging.getLogger()
    if any(isinstance(handler, _WorkerLogHandler) for handler in root.handlers):
        return
    root.handlers[:] = [_WorkerLogHandler(stream)]
    root.setLevel(logging.INFO)
    logging.captureWarnings(True)
    # A line that cannot be formatted would otherwise be printed to stderr with its arguments.
    logging.raiseExceptions = False
