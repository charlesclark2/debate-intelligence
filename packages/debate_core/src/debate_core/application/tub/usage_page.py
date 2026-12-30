"""How the site is used: the coach's page of counts (`v1-e42-t30`, the coach's words of 2026-12-28 and 29).

**The rows** are the debaters who signed in within the last 90 days, each with the last 30 days' counts, today
included. An account that was removed is not one, nor is a line past its end that the table still has. A
debater whose line could not be written at sign-in has no row until the next one, which then has every count.

**The team's months** are totals of their own and not the sum of the rows: they reach further back, they keep
what a removed account did, and one can be a few counts lower than the days, since the month is written after
the day and either write can be lost (:mod:`~debate_core.application.tub.usage_counting`).

**It makes three reads,** one for each kind of item, whatever the number of debaters.

**Recorded first,** as the coach's other pages are: with the coach's account, and no count and no other
account. When the record cannot be written nothing is given.
"""

from __future__ import annotations

import logging
from collections import Counter
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Final

from debate_core.application.budget import budget_day
from debate_core.application.errors import StoreError
from debate_core.application.ports.tub import AuditSink
from debate_core.application.ports.tub_usage import UsageReader
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.audit import AuditAction, AuditRecord
from debate_core.application.tub.identity import Role
from debate_core.application.tub.usage import MonthOfUse, UsageCount, day_ends, month_ends

__all__ = ["DAYS_SHOWN", "DebaterUse", "SiteUsage", "UsagePage"]

logger = logging.getLogger(__name__)

DAYS_SHOWN: Final = 30


@dataclass(frozen=True, slots=True)
class DebaterUse:
    """One debater's row. Its `repr` leaves out who."""

    username: str = field(repr=False)
    last_sign_in: date
    counts: Mapping[UsageCount, int]


@dataclass(frozen=True, slots=True)
class UsagePage:
    """All that the page shows."""

    debaters: tuple[DebaterUse, ...]
    """By username."""
    months: tuple[MonthOfUse, ...]
    """The team's, newest first."""
    counting_since: date | None
    """The first day anything was counted, until the page has 30 full days: that day may not be a whole one,
    so until it is no longer among them. None after that, and while nothing is counted."""


class SiteUsage:
    """Gives a coach the counts, and records each time."""

    def __init__(self, *, counts: UsageReader, audit: AuditSink, clock: Callable[[], datetime]) -> None:
        self._counts = counts
        self._audit = audit
        self._clock = clock

    def page(self, *, subject: str, role: Role) -> UsagePage:
        """The last 30 days, and the team's months."""
        now = self._clock()
        since = budget_day(now) - timedelta(days=DAYS_SHOWN - 1)
        debaters = [one for one in self._counts.debaters() if now < day_ends(one.last_sign_in)]
        days = self._counts.days(since=since)
        months = [one for one in self._counts.months() if now < month_ends(one.month)]
        used: dict[str, Counter[UsageCount]] = {}
        for day in days:
            used.setdefault(day.account, Counter()).update(day.counts)
        started = min((*(one.first_day for one in months), *(one.day for one in days)), default=None)
        page = UsagePage(
            debaters=tuple(
                DebaterUse(one.username, one.last_sign_in, used.get(one.account, Counter()))
                for one in sorted(debaters, key=lambda one: (one.username.casefold(), one.account))
            ),
            months=tuple(sorted(months, key=lambda one: one.month, reverse=True)),
            counting_since=started if started is not None and started >= since else None,
        )
        self._record(subject, role, now)
        return page

    def _record(self, subject: str, role: Role, now: datetime) -> None:
        action = AuditAction.USAGE_COUNTS_VIEWED
        try:
            self._audit.record(AuditRecord(time=now, action=action, actor_role=role, actor_subject=subject))
        except StoreError as problem:
            logger.warning("tub audit: a %s record was not written, so the page was not sent", action.value)
            raise AccessNotRecorded(action) from problem
