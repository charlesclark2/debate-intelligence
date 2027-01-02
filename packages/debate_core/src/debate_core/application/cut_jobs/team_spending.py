"""What the team's cuts cost this month, what is left, and how many cards it has cut: the coach's page of
spending (`v1-e42-t29`, the coach's decision of 2026-12-28, ADR-0021 (2), (4) and (6)).

**The month** is the team's own tally of it, so it is what the caps are asked against: what ended cuts cost,
and the whole reservation of each that is running or has not said (:mod:`~debate_core.application.cut_jobs.
spending`). What is left is the month's cap less that. Prod's page also gives dev's month and asks dev for
nothing else (:class:`~debate_core.application.ports.cut_jobs.TeamMonthReader`). When dev does not answer, or
the function was given no name for its table, the page says so and has everything else. Dev's page is dev's
alone.

**The rows.** Each day of the month so far names the accounts that asked for a cut on it, and a debater's
month is the sum of their days: the tallies `tub cutting usage` prints, for the same days. A name and a role
come from an account's newest cut, as on the list of debaters. Every account is in a row, so the rows add up
to the month: each debater in their own, all the coaches in one, and all the accounts that were removed in
another. Removing an account deletes its jobs and leaves its tallies, so nothing says whose those were, and
that row says no more than that.

**Cuts left today** is a debater's figure: the fewest whole reservations that their own two daily limits, the
team's day and the team's month still cover. It is a number also while cutting is off, so the page says when
that is so (`v1-e42-t38`). It does not say whether the coach has given the account cutting, or stopped it. The
two shared rows have none.

**The switch** is asked once, after every figure, by the read that the cut form makes. When it can't be read
the page is as it is while cutting is on.

**The count of cards** is the store's own, and never one of the tallies, which count cuts that made no card.

**What it reads.** The month, each of its days, each account's tally of each day it cut on, once each, and
one query and one job for each account; then the count of cards, on prod one item of dev's, and the switch.

**Recorded first**, as the coach's other pages are: with the coach's account, and no figure. When the record
cannot be written nothing is given.
"""

from __future__ import annotations

import logging
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from enum import Enum, auto

from debate_core.application.budget import CalendarMonth
from debate_core.application.cut_jobs.spending import (
    RESERVED_MICROUSD,
    WEB_CUT_CAPS,
    CutCaps,
    Tally,
    day_bounds,
    job_day,
)
from debate_core.application.cut_jobs.student_cuts import still_there
from debate_core.application.errors import StoreError
from debate_core.application.ports.cut_jobs import CardsCounted, SpendingCutJobs, TeamMonthReader
from debate_core.application.ports.tub import AuditSink
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.audit import AuditAction, AuditRecord
from debate_core.application.tub.identity import Role

__all__ = ["MonthSpending", "RowKind", "SpendingPage", "SpendingRow", "TeamSpending"]

logger = logging.getLogger(__name__)

_PROD, _DEV = "prod", "dev"


@dataclass(frozen=True, slots=True)
class MonthSpending:
    """One environment's month so far."""

    environment: str
    month: CalendarMonth
    spent_microusd: int
    cap_microusd: int


class RowKind(Enum):
    """Whose a row is, in the order the table has them."""

    DEBATER = auto()
    REMOVED = auto()
    """Every account that cut this month and was removed since."""
    COACHES = auto()


@dataclass(frozen=True, slots=True)
class SpendingRow:
    """One debater's month so far, or that of all the accounts of another kind. Its `repr` leaves out who."""

    kind: RowKind
    cuts: int
    """The cuts that count toward a day's limit, as `tub cutting usage` counts them."""
    cost_microusd: int
    username: str | None = field(default=None, repr=False)
    """A debater's; None when their newest cut is from before it was kept."""
    cuts_left: int | None = None
    """How many cuts a debater is sure of today; None on the shared rows."""


@dataclass(frozen=True, slots=True)
class SpendingPage:
    """All that the page shows."""

    caps: CutCaps
    """The limits of the environment the page is on."""
    months: tuple[MonthSpending, ...]
    """This environment's month, and on prod dev's after it."""
    dev_is_unread: bool
    """That this is prod's page and dev could not be read."""
    cards: CardsCounted | None
    rows: tuple[SpendingRow, ...]
    cutting_is_off: bool
    """That the coach's switch was read and is off. False also when it could not be read."""


class TeamSpending:
    """Gives a coach the month's spending, and records each time."""

    def __init__(
        self,
        *,
        jobs: SpendingCutJobs,
        audit: AuditSink,
        clock: Callable[[], datetime],
        environment: str,
        dev: TeamMonthReader | None = None,
    ) -> None:
        self._jobs = jobs
        self._audit = audit
        self._clock = clock
        self._environment = environment
        self._caps = WEB_CUT_CAPS[environment]
        self._dev = dev

    def page(self, *, subject: str, role: Role) -> SpendingPage:
        """This month so far."""
        now = self._clock()
        month = CalendarMonth.of(now)
        spent = self._jobs.team_month(month)
        rows = self._rows(month, now, spent)
        cards = self._jobs.cards_counted()
        devs = self._devs_month(month) if self._environment == _PROD else None
        own = MonthSpending(
            self._environment, month, spent.committed_microusd, self._caps.team_month_microusd
        )
        page = SpendingPage(
            caps=self._caps,
            months=(own,) if devs is None else (own, devs),
            dev_is_unread=self._environment == _PROD and devs is None,
            cards=cards,
            rows=rows,
            cutting_is_off=self._cutting_is_off(),
        )
        self._record(subject, role, now)
        return page

    def _rows(self, month: CalendarMonth, now: datetime, spent: Tally) -> tuple[SpendingRow, ...]:
        """A row for each debater by name, then one for the removed accounts and one for the coaches, where
        there are any."""
        today = job_day(now)
        cuts: dict[str, Tally] = {}
        cut_today: dict[str, Tally] = {}
        team_today = Tally()
        day = month.first_day
        while day <= today:
            team_today, accounts = self._jobs.team_day(day)
            for account in accounts:
                tally = self._jobs.account_day(account, day)
                cuts[account] = _both(cuts.get(account, Tally()), tally)
                if day == today:
                    cut_today[account] = tally
            day += timedelta(days=1)
        first, _ = day_bounds(month.first_day)
        _, until = day_bounds(today)
        found: list[tuple[str, SpendingRow]] = []
        for account, tally in cuts.items():
            _, newest = still_there(self._jobs, account, since=first, before=until)
            row = SpendingRow(RowKind.REMOVED, tally.cuts, tally.committed_microusd)
            if newest is not None and newest.owner_role is Role.COACH:
                row = replace(row, kind=RowKind.COACHES)
            elif newest is not None:
                left = self._cuts_left(cut_today.get(account, Tally()), team_today, spent)
                row = replace(row, kind=RowKind.DEBATER, username=newest.username, cuts_left=left)
            found.append((account, row))
        debaters = sorted((one for one in found if one[1].kind is RowKind.DEBATER), key=_by_username)
        shared = (
            [row for _, row in found if row.kind is kind] for kind in (RowKind.REMOVED, RowKind.COACHES)
        )
        return (*(row for _, row in debaters), *(_in_one(rows) for rows in shared if rows))

    def _cuts_left(self, own_today: Tally, team_today: Tally, team_month: Tally) -> int:
        """How many more cuts today one debater is sure of, whichever limit is the first to stop them."""
        rooms = (
            self._caps.team_day_microusd - team_today.committed_microusd,
            self._caps.team_month_microusd - team_month.committed_microusd,
        )
        teams = min(room // RESERVED_MICROUSD for room in rooms)
        return max(0, min(self._caps.cuts_left(own_today), teams))

    def _devs_month(self, month: CalendarMonth) -> MonthSpending | None:
        """Dev's month under dev's own cap, or None when it can't be read now."""
        if self._dev is None:
            logger.warning("dev's spending on cuts was not read: this function has no name for its table")
            return None
        try:
            spent = self._dev.team_month(month)
        except StoreError as problem:
            logger.warning("dev's spending on cuts was not read: %s", type(problem).__name__)
            return None
        return MonthSpending(_DEV, month, spent.committed_microusd, WEB_CUT_CAPS[_DEV].team_month_microusd)

    def _cutting_is_off(self) -> bool:
        """Whether the coach's switch is off; False when it can't be read now, which no page fails for."""
        try:
            return not self._jobs.is_on()
        except StoreError as problem:
            logger.warning("the page of spending can't say if cutting is off: %s", type(problem).__name__)
            return False

    def _record(self, subject: str, role: Role, now: datetime) -> None:
        action = AuditAction.CUT_SPENDING_VIEWED
        try:
            self._audit.record(AuditRecord(time=now, action=action, actor_role=role, actor_subject=subject))
        except StoreError as problem:
            logger.warning("tub audit: a %s record was not written, so the page was not sent", action.value)
            raise AccessNotRecorded(action) from problem


def _both(one: Tally, other: Tally) -> Tally:
    """The cuts and the dollars of two tallies, which is all a row has."""
    return Tally(
        cuts=one.cuts + other.cuts, committed_microusd=one.committed_microusd + other.committed_microusd
    )


def _in_one(rows: Sequence[SpendingRow]) -> SpendingRow:
    """Several accounts' rows, all of one kind, as one."""
    return SpendingRow(rows[0].kind, sum(row.cuts for row in rows), sum(row.cost_microusd for row in rows))


def _by_username(found: tuple[str, SpendingRow]) -> tuple[bool, str, str]:
    """As on the list of debaters: one with no username recorded comes last."""
    account, row = found
    return row.username is None, (row.username or "").casefold(), account
