"""The first search's wait after a cold start, read from the pilot function's own log (v1-e39-t32).

    uv run scripts/first_search_wait.py EVENTS_JSON

`EVENTS_JSON` is what the operator's one read of the function's log group wrote:

    aws logs filter-log-events --log-group-name debate-dev-tub-app --start-time ... --output json

The script makes no AWS call. It reads the events, groups them by log stream (one stream is one
Lambda execution environment), and splits each stream into requests at Lambda's `REPORT` lines.
SKELETON: the names below exist so the tests can be written red first; nothing is computed yet.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Any, Final

ADR_FIRST_SEARCH_SECONDS: Final = 8.0
WEEKLY_WARNING_SQLITE_BYTES: Final = 1_700_000_000

MEASURED: Final = 0
NOTHING_MEASURED: Final = 1
UNREADABLE: Final = 2


@dataclass(frozen=True, slots=True)
class LogEvent:
    stream: str
    timestamp: int
    message: str


def read_events(document: Any) -> list[LogEvent]:
    return []


def report_lines(events: list[LogEvent]) -> tuple[list[str], int]:
    return [], MEASURED


def main(argv: list[str] | None = None) -> int:
    return MEASURED


if __name__ == "__main__":
    sys.exit(main())
