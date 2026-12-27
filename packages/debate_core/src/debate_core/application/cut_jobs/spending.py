"""What web cuts may spend: the caps, a job's reservation, how it settles, and each refusal (`v1-e42-t03`).

ADR-0021 (2) and (4). Before a job exists its whole limit, :data:`RESERVED_MICROUSD`, is reserved against
three tallies: the account's day, the team's day and the team's month. The store writes all three with the
job in one step or writes nothing (:class:`~debate_core.application.ports.cut_jobs.CutJobStore`).

**A tally** counts what is *committed*: what ended jobs cost, and the whole reservation of every job that
has not said what it cost. So a job whose worker died, and one whose cost is unknown, stay at $0.75 and
nothing has to notice them. :func:`settlement_of` is the one place that says what an end gives back.

**Days and months** are America/Chicago's, by the functions the budget guard uses. A job belongs to the day
and month it was submitted in, whenever it ends.

**The caps** are here and not in `config/`, because the tub's image carries no `config/`. Beside them, in
each environment, is what the command line may spend (`v1-e42-t09`): neither can see the other's ledger, so
the two are fixed parts of one environment's day and month: $30 and $250 in dev, $10 and $100 in prod.

Money is whole millionths of a dollar throughout. No message holds a dollar figure or what was typed.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
from types import MappingProxyType
from typing import Final

from debate_core.application.budget import BUDGET_MONTH_ZONE, CalendarMonth, budget_day
from debate_core.application.cut_jobs.record import (
    QUEUED_LIMIT,
    RUNNING_LIMIT,
    CutJobEnd,
    CutState,
)

__all__ = [
    "LONGEST_JOB",
    "RESERVED_MICROUSD",
    "SUBMISSIONS_AN_HOUR",
    "TALLY_LIFETIME",
    "WEB_CUT_CAPS",
    "CutCaps",
    "CutRefusal",
    "Settlement",
    "Tally",
    "job_day",
    "job_month",
    "refusal_message",
    "settlement_of",
    "submission_hour",
    "team_refusal",
]

RESERVED_MICROUSD: Final = 750_000
"""A job's limit and so its reservation, $0.75: `models.budget_usd_per_run` in `config/cut_worker.toml`."""

SUBMISSIONS_AN_HOUR: Final = 6
"""How often one account may ask in one clock hour, refused or not (ADR-0021 (4))."""

LONGEST_JOB: Final = QUEUED_LIMIT + RUNNING_LIMIT
"""From a job's creation, how long it may still be waiting or running."""

TALLY_LIFETIME: Final = timedelta(days=400)
"""How long the dollars and counts are kept (ADR-0021 (5))."""


@dataclass(frozen=True, slots=True)
class CutCaps:
    """One environment's caps on web cuts."""

    account_day_cuts: int
    account_day_microusd: int
    team_day_microusd: int
    team_month_microusd: int

    def cuts_left(self, spent: Tally) -> int:
        """How many more cuts an account that has `spent` this today is sure of.

        The fewer of the cuts it has left and the whole reservations its dollars still cover, so it is 0
        exactly when the account's own caps would refuse the next one. A cut that ends costs less than it
        reserved, so the number may stay the same after one.
        """
        by_count = self.account_day_cuts - spent.cuts
        by_dollars = (self.account_day_microusd - spent.committed_microusd) // RESERVED_MICROUSD
        return max(0, min(by_count, by_dollars))


WEB_CUT_CAPS: Final[Mapping[str, CutCaps]] = MappingProxyType(
    {
        "dev": CutCaps(3, 1_500_000, 2_000_000, 10_000_000),
        "prod": CutCaps(5, 1_500_000, 3_000_000, 30_000_000),
    }
)
"""ADR-0021 (2)'s table. The team's day and month are the web's share of the environment's: $30 and
$250 in dev, $10 and $100 in prod (`v1-e05-t27`)."""


class CutRefusal(StrEnum):
    """Why no job was made from a well-formed request."""

    TURNED_OFF = "turned-off"
    TOO_MANY_THIS_HOUR = "too-many-this-hour"
    ALREADY_RUNNING = "already-running"
    ACCOUNT_DAY = "account-day"
    TEAM_DAY = "team-day"
    TEAM_MONTH = "team-month"
    TEAM_BUSY = "team-busy"
    """The money is not spent, only reserved by jobs still running."""


_MESSAGES: Final = {
    CutRefusal.TURNED_OFF: "Your coach has turned off card cutting for now.",
    CutRefusal.ALREADY_RUNNING: "You already have a cut running. Wait for it to finish.",
    CutRefusal.ACCOUNT_DAY: "You've used today's cuts. You can cut again tomorrow.",
    CutRefusal.TEAM_DAY: ("The team has used its cuts for today. Ask your coach if you need a card cut."),
    CutRefusal.TEAM_MONTH: (
        "The team has used its cuts for this month. Ask your coach if you need a card cut."
    ),
    CutRefusal.TEAM_BUSY: "Other cuts are running. Try again in a few minutes.",
}


def refusal_message(refusal: CutRefusal, now: datetime) -> str:
    """What the student is told. A time in it is Chicago's."""
    if refusal is not CutRefusal.TOO_MANY_THIS_HOUR:
        return _MESSAGES[refusal]
    again = (submission_hour(now) + timedelta(hours=1)).astimezone(BUDGET_MONTH_ZONE)
    return f"You've asked for {SUBMISSIONS_AN_HOUR} cuts this hour. Try again at {again:%I:%M %p}.".replace(
        " at 0", " at "
    )


@dataclass(frozen=True, slots=True)
class Tally:
    """One account's or the team's cuts over one day or month."""

    cuts: int = 0
    committed_microusd: int = 0
    """What is spent, with :data:`RESERVED_MICROUSD` for every job that has not said what it cost."""
    held_microusd: int = 0
    """The part of it reserved by jobs that have not ended."""
    at_full_price: int = 0
    """How many cuts count at the whole reservation: running, dead, or of unknown cost."""
    held_until: datetime | None = None
    """When the newest reservation's job must be over, whether or not it said so."""
    declined: int = 0
    """How many cuts the AI's safety checks declined (`v1-e42-t14`)."""
    anthropic_microusd: int = 0
    """The part of what is committed that Anthropic bills, which is on no AWS bill (`v1-e42-t14`)."""

    def reserved(self, until: datetime) -> Tally:
        return Tally(
            cuts=self.cuts + 1,
            committed_microusd=self.committed_microusd + RESERVED_MICROUSD,
            held_microusd=self.held_microusd + RESERVED_MICROUSD,
            at_full_price=self.at_full_price + 1,
            held_until=until,
        )

    def settled(self, settlement: Settlement) -> Tally:
        return Tally(
            cuts=self.cuts + settlement.cuts,
            committed_microusd=self.committed_microusd + settlement.committed_microusd,
            held_microusd=self.held_microusd - RESERVED_MICROUSD,
            at_full_price=self.at_full_price + settlement.at_full_price,
            held_until=self.held_until,
        )

    def has_room(self, limit_microusd: int) -> bool:
        """Whether one more whole reservation stays within `limit_microusd`."""
        return self.committed_microusd + RESERVED_MICROUSD <= limit_microusd


@dataclass(frozen=True, slots=True)
class Settlement:
    """What a job's end changes in each of its three tallies. Its hold is always given up."""

    cuts: int
    committed_microusd: int
    at_full_price: int


def settlement_of(end: CutJobEnd) -> Settlement:
    """What `end` gives back of the reservation.

    An unknown cost gives back nothing. A failed job that cost nothing gives the cut back too
    (ADR-0021 (2)): it failed before any model was paid for.
    """
    if end.cost.microusd is None:
        return Settlement(cuts=0, committed_microusd=0, at_full_price=0)
    free = end.cost.microusd == 0 and end.state is CutState.FAILED
    return Settlement(
        cuts=-1 if free else 0,
        committed_microusd=end.cost.microusd - RESERVED_MICROUSD,
        at_full_price=-1,
    )


def team_refusal(tally: Tally, *, limit_microusd: int, now: datetime, used: CutRefusal) -> CutRefusal:
    """Why a full team tally refuses: `used`, or only held by jobs that may still be running."""
    running = tally.held_until is not None and now < tally.held_until
    unheld = tally.committed_microusd - tally.held_microusd
    return CutRefusal.TEAM_BUSY if running and unheld + RESERVED_MICROUSD <= limit_microusd else used


def job_day(created_at: datetime) -> date:
    """The day a job counts against: the one it was submitted on, in America/Chicago."""
    return budget_day(created_at)


def job_month(created_at: datetime) -> CalendarMonth:
    """The month a job counts against, in America/Chicago."""
    return CalendarMonth.of(created_at)


def submission_hour(now: datetime) -> datetime:
    """The clock hour `now` is in, which starts when Chicago's does."""
    return now.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
