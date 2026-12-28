"""The date of a revised entry, as the entry states it beside its first publication (v1-e09-t82).

An encyclopedia revises its entries, and the text a card quotes is the revision's. The coach ruled on
2026-12-27 that the cite shows the revision's year. :func:`read_revision` reads one statement and nothing like
it: "First published May 20, 2003; substantive revision October 4, 2023", on one line or two, close under the
entry's title. "Updated" and "last modified" are what a news page says of a correction, and are no revision.

The first publication it states has to be the one the page's metadata states, when that states one. So another
work's line changes nothing. The revision is given as far as it is stated: a day, a month or a year.
"""

from __future__ import annotations

import re
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Final

from debate_core.domain.enums import DatePrecision

__all__ = ["Revision", "read_revision"]

_LINES_READ: Final = 10
_LINE_CHARS: Final = 200
_STATEMENT: Final = re.compile(
    r"\W*(?:first|originally) published(?: online)?:?(?: on| in)? (?P<first>[^;|()]{4,40}?)[\s.,;|()–—-]+"
    r"(?:(?:and|with|a|its|last|latest|most recent) )*substantive(?:ly)? revis(?:ion|ed):?(?: on| in)? "
    r"(?P<revised>[^;|()]{4,40}?)\W*",
    re.IGNORECASE,
)
_WEEKDAY: Final = re.compile(r"(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?,?\s+", re.IGNORECASE)
_MONTHS: Final = (
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
)  # fmt: skip
_MONTH_DAY_YEAR: Final = re.compile(r"(?P<month>[A-Za-z]{3,9})\.? (?P<day>\d{1,2}),? (?P<year>\d{4})")
_DAY_MONTH_YEAR: Final = re.compile(r"(?P<day>\d{1,2}) (?P<month>[A-Za-z]{3,9})\.?,? (?P<year>\d{4})")
_MONTH_YEAR: Final = re.compile(r"(?P<month>[A-Za-z]{3,9})\.?,? (?P<year>\d{4})")
_ISO: Final = re.compile(r"(?P<year>\d{4})-(?P<number>\d{2})-(?P<day>\d{2})")
_YEAR: Final = re.compile(r"(?P<year>\d{4})")


@dataclass(frozen=True, slots=True)
class Revision:
    """When an entry says it was revised: the first day of the period, how much is stated, and the words."""

    day: date
    precision: DatePrecision
    text: str


def read_revision(
    lines: Sequence[str], title_line: int | None, published: Collection[date]
) -> Revision | None:
    """The revision the lines under `title_line` state; None when they state none that can be trusted.
    `published` are the days the page's metadata gives as its publication."""
    if title_line is None:
        return None
    near = list(lines[title_line + 1 : title_line + 1 + _LINES_READ])
    for index, line in enumerate(near):
        for text in (line, " ".join(near[index : index + 2])):
            match = _STATEMENT.fullmatch(text) if len(text) <= _LINE_CHARS else None
            if match is None:
                continue
            first, revised = _stated(match["first"]), _stated(match["revised"])
            if first is None or revised is None or revised[0] <= first[0]:
                return None
            if published and not any(_starts(day, first[1]) == first[0] for day in published):
                return None
            return Revision(*revised, text)
    return None


def _stated(text: str) -> tuple[date, DatePrecision] | None:
    said = _WEEKDAY.sub("", " ".join(text.split()), count=1)
    for pattern, precision in (
        (_MONTH_DAY_YEAR, DatePrecision.DAY),
        (_DAY_MONTH_YEAR, DatePrecision.DAY),
        (_ISO, DatePrecision.DAY),
        (_MONTH_YEAR, DatePrecision.MONTH),
        (_YEAR, DatePrecision.YEAR),
    ):
        if (match := pattern.fullmatch(said)) is None:
            continue
        parts = match.groupdict()
        month = int(parts["number"]) if "number" in parts else _month(parts.get("month"))
        try:
            return date(int(parts["year"]), month, int(parts.get("day") or 1)), precision
        except ValueError:
            return None
    return None


def _month(name: str | None) -> int:
    """The month `name` begins; the first when none is stated, and 0, which is no month, for another word."""
    if name is None:
        return 1
    return next((n for n, month in enumerate(_MONTHS, 1) if month.startswith(name.lower())), 0)


def _starts(day: date, precision: DatePrecision) -> date:
    if precision is DatePrecision.YEAR:
        return day.replace(month=1, day=1)
    return day.replace(day=1) if precision is DatePrecision.MONTH else day
