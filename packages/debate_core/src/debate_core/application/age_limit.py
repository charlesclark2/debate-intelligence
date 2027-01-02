"""Which articles are older than the date a debater gave a find (v1-e43-t16, the PM's rulings of 2027-01-02).

`find --since DATE` asks the sources for DATE, and some send older articles anyway. Those are left out of the
ranking, before it is cut to the number a search keeps. The tool never decides that a sentence is about now,
and never moves the date.

**An article is older only when the latest day its date can mean is before DATE.** "2026" can mean December
31, and "March 2026" March 31. January 1 with no stated precision is read as the whole year, because
OpenAlex states none and a work it knows only to its year has that day. An article with no date is kept.
"""

from __future__ import annotations

import calendar
from collections.abc import Sequence
from datetime import date, datetime
from typing import TYPE_CHECKING

from debate_core.domain.enums import DatePrecision

if TYPE_CHECKING:
    from debate_core.application.federated_ranking import RankedCandidate

__all__ = ["latest_day", "leave_out_older"]


def latest_day(published_at: datetime, precision: DatePrecision | None) -> date:
    """The latest day a publication date known to `precision` can mean."""
    day = published_at.date()
    if precision is DatePrecision.YEAR or (precision is None and (day.month, day.day) == (1, 1)):
        return date(day.year, 12, 31)
    if precision is DatePrecision.MONTH:
        return day.replace(day=calendar.monthrange(day.year, day.month)[1])
    return day


def leave_out_older(
    ranked: Sequence[RankedCandidate], since: date
) -> tuple[tuple[RankedCandidate, ...], int]:
    """`ranked` without the articles older than `since`, numbered again from 1, and how many those were.

    Nothing else about an article changes, its score included."""
    kept = [entry for entry in ranked if not _is_older(entry, since)]
    return (
        tuple(entry.model_copy(update={"rank": rank}) for rank, entry in enumerate(kept, start=1)),
        len(ranked) - len(kept),
    )


def _is_older(entry: RankedCandidate, since: date) -> bool:
    published = entry.candidate.published_at
    return published is not None and latest_day(published, entry.candidate.date_precision) < since
