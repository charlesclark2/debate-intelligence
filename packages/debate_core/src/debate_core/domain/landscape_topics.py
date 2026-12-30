"""Which topic a landscape report is on, and where an earlier topic's pages are (`v1-e39-t39`).

A report says its own topic: the `Topic` row of its table of facts, read from its first
:data:`TOPIC_ROW_BYTES` (:func:`report_topic`). A caselist's newest report is on its current topic. Every
other topic is an earlier one, and so is every topic of a past season's caselist (:func:`past_seasons`). The
newest report's pages are under its caselist, and an earlier topic's last report under
`/topics/<topic id>` below that (:func:`landscape_address`).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from itertools import dropwhile, takewhile
from typing import Final

from debate_core.domain.season import SEASON_SLUG_PATTERN

__all__ = ["TOPIC_ROW_BYTES", "landscape_address", "past_seasons", "report_topic"]

TOPIC_ROW_BYTES: Final = 8 * 1024
"""How much of a `report.md` is read for its `Topic` row: with every notice present and long, the row of a
made-up report starts at byte 2,480."""

_ABOUT_REPORT: Final = "## About this report"
"""The heading over a report's table of facts, as :mod:`debate_core.arguments.landscape.render` writes it."""
_TOPIC_ROW: Final = re.compile(r"\| Topic \| ([a-z0-9]+(?:-[a-z0-9]+)*) \|")


def report_topic(start: bytes) -> str | None:
    """The topic id in a `report.md`'s own table of facts, from the file's first bytes; `None` if unread.

    `start` may end in the middle of a character or a row. Only a line that ends inside it is read, so a row
    that is cut off names no topic, and never a shorter one. A `Topic` row in any other table is not read.
    """
    lines = start.rpartition(b"\n")[0].decode("utf-8", errors="replace").split("\n")
    if _ABOUT_REPORT not in lines:
        return None
    below = dropwhile(lambda line: not line, lines[lines.index(_ABOUT_REPORT) + 1 :])
    rows = (_TOPIC_ROW.fullmatch(line) for line in takewhile(lambda line: line.startswith("|"), below))
    return next((row[1] for row in rows if row is not None), None)


def past_seasons(caselists: Iterable[str]) -> frozenset[str]:
    """Those of `caselists` with a later season's beside them, by the same letters: `hsld26` by `hsld27`."""
    latest: dict[str, str] = {}
    seasons = sorted(slug for slug in caselists if SEASON_SLUG_PATTERN.match(slug) is not None)
    for slug in seasons:
        latest[slug[:-2]] = slug
    return frozenset(slug for slug in seasons if latest[slug[:-2]] != slug)


def landscape_address(caselist: str, topic: str | None = None) -> str:
    """Where a report's pages are: `caselist`'s newest report, or with `topic` that topic's last one."""
    return f"/landscape/{caselist}" if topic is None else f"/landscape/{caselist}/topics/{topic}"
