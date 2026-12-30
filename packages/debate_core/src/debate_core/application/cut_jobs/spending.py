"""What web cuts may spend: the caps, a job's reservation, how it settles, and each refusal (`v1-e42-t03`).

ADR-0021 (2) and (4). Before a job exists its whole limit, :data:`RESERVED_MICROUSD`, is reserved against
three tallies: the account's day, the team's day and the team's month. The store writes all three with the
job in one step or writes nothing (:class:`~debate_core.application.ports.cut_jobs.CutJobStore`).

**A tally** counts what is *committed*: what ended jobs cost, and the whole reservation of every job that
has not said what it cost. So a job whose worker died, and one whose cost is unknown, stay at $0.75 and
nothing has to notice them. :func:`settlement_of` is the one place that says what an end gives back.

**A card kept back** (`v1-e42-t22`). A finished card its owner can't save, because it joins two distant parts
of the article, gives its count back and no dollar. So the account's dollars alone limit how many of those it
can cut in a day.

**A cut that reached its own spending limit** (`v1-e42-t25`). One that ends with no card gives its count back
and no dollar, whoever's it is, because nobody can know how long an article is before it is cut.

**A stop after a card with a gap in its cite** (`v1-e42-t26`). The job is DONE with that card. It costs what
the stop did when it gave no card, and a declined request is still one of the day's declined cuts. It counts,
even where the stop with no card would give its count back: the person has a card.

**Whose bill it is on** (`v1-e42-t14`). A tally also keeps the part Anthropic bills, which the month's report
must not compare with the AWS bill. A job the tub said goes to Anthropic reserves all of it there, and its
end says what was: the sentence's reading stays Bedrock's.

**A cut past the account's own limits** (`v1-e42-t18`). Where :attr:`CutCaps.coach_may_go_past_own` says so,
the coach may choose one more cut past the cuts a day, the account's dollars a day and the hour's
submissions. Its reservation leaves out the account's own two conditions and nothing else, so every tally
still counts it, and the team's day and month refuse it as they refuse any other. It settles as any other
does.

**Days and months** are America/Chicago's, by the functions the budget guard uses. A job belongs to the day
and month it was submitted in, whenever it ends.

**The caps** are here and not in `config/`, because the tub's image carries no `config/`. Beside them, in
each environment, is what the command line may spend (`v1-e42-t09`): neither can see the other's ledger, so
the two are fixed parts of one environment's day and month: $30 and $239 in dev, $10 and $100 in prod.

Money is whole millionths of a dollar throughout. No message here holds a dollar figure or what was typed:
what the coach is told of their own limits is in :mod:`~debate_core.application.cut_jobs.page_words`.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime, time, timedelta
from enum import StrEnum
from types import MappingProxyType
from typing import Final

from debate_core.application.budget import BUDGET_MONTH_ZONE, CalendarMonth, budget_day
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.cut_jobs.record import (
    NO_COST,
    QUEUED_LIMIT,
    RUNNING_LIMIT,
    CutFailure,
    CutJobEnd,
    CutState,
    KeptBack,
    kept_back,
)
from debate_core.application.tub.identity import Role

__all__ = [
    "LONGEST_JOB",
    "RESERVED_MICROUSD",
    "SUBMISSIONS_AN_HOUR",
    "TALLY_LIFETIME",
    "WEB_CUT_CAPS",
    "CutCaps",
    "CutRefusal",
    "OwnLimit",
    "OwnLimits",
    "Settlement",
    "Tally",
    "day_bounds",
    "job_day",
    "job_month",
    "refusal_message",
    "reserved_at_anthropic",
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


class OwnLimit(StrEnum):
    """A limit of one account's own, which the coach may choose to go past (`v1-e42-t18`)."""

    CUTS_A_DAY = "cuts-a-day"
    DOLLARS_A_DAY = "dollars-a-day"
    REQUESTS_AN_HOUR = "requests-an-hour"


@dataclass(frozen=True, slots=True)
class CutCaps:
    """One environment's caps on web cuts."""

    account_day_cuts: int
    account_day_microusd: int
    team_day_microusd: int
    team_month_microusd: int
    coach_may_go_past_own: bool = False
    """Whether the coach may choose one more cut past the account's own limits (`v1-e42-t18`)."""

    def may_go_past(self, role: Role) -> bool:
        """Whether an account of `role` may choose a cut past its own limits here."""
        return self.coach_may_go_past_own and role is Role.COACH

    def day_limits_reached(self, spent: Tally) -> tuple[OwnLimit, ...]:
        """Which of the account's own daily limits would refuse the next cut of one that has `spent` this.
        None exactly when :meth:`cuts_left` is not 0."""
        return tuple(
            limit
            for limit, is_reached in (
                (OwnLimit.CUTS_A_DAY, spent.cuts >= self.account_day_cuts),
                (OwnLimit.DOLLARS_A_DAY, not spent.has_room(self.account_day_microusd)),
            )
            if is_reached
        )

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
        "dev": CutCaps(3, 1_500_000, 2_000_000, 10_000_000, coach_may_go_past_own=True),
        "prod": CutCaps(5, 1_500_000, 3_000_000, 30_000_000, coach_may_go_past_own=False),
    }
)
"""ADR-0021 (2)'s table. The team's day and month are the web's share of the environment's: $30 and
$239 in dev, $10 and $100 in prod (`v1-e05-t28`). Prod's coach may not go past the account's own limits
(`v1-e42-t18`): each such cut would come out of the $3 a day the students share there."""


class CutRefusal(StrEnum):
    """Why no job was made from a well-formed request."""

    TURNED_OFF = "turned-off"
    STOPPED = "stopped"
    """A coach stopped this account's cutting (`v1-e42-t24`), and has not given it back."""
    TOO_MANY_THIS_HOUR = "too-many-this-hour"
    ALREADY_RUNNING = "already-running"
    ACCOUNT_DAY = "account-day"
    TEAM_DAY = "team-day"
    TEAM_MONTH = "team-month"
    TEAM_BUSY = "team-busy"
    """The money is not spent, only reserved by jobs still running."""


_MESSAGES: Final = {
    CutRefusal.TURNED_OFF: "Your coach has turned off card cutting for now.",
    CutRefusal.STOPPED: (
        "Your coach has stopped card cutting for your account. You can still search. Talk to your coach."
    ),
    CutRefusal.ALREADY_RUNNING: "You already have a cut running. Wait for it to finish.",
    CutRefusal.ACCOUNT_DAY: "You've used today's cuts. You can cut again tomorrow.",
    CutRefusal.TEAM_DAY: ("The team has used its cuts for today. Ask your coach if you need a card cut."),
    CutRefusal.TEAM_MONTH: (
        "The team has used its cuts for this month. Ask your coach if you need a card cut."
    ),
    CutRefusal.TEAM_BUSY: "Other cuts are running. Try again in a few minutes.",
}


_TO_THE_COACH: Final = {
    CutRefusal.TEAM_DAY: (
        "The site's money for cutting cards is used up for today, for everyone. No cut can start until "
        "tomorrow, yours included."
    ),
    CutRefusal.TEAM_MONTH: (
        "The site's money for cutting cards is used up for this month, for everyone. No cut can start until "
        "next month, yours included."
    ),
}
"""What the coach is told instead of a sentence that says to ask the coach (`v1-e42-t18`)."""


def refusal_message(refusal: CutRefusal, now: datetime, role: Role = Role.STUDENT) -> str:
    """What an account of `role` is told. A time in it is Chicago's."""
    if role is Role.COACH and refusal in _TO_THE_COACH:
        return _TO_THE_COACH[refusal]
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
    past_limit: int = 0
    """How many cuts started past the account's own limit (`v1-e42-t18`). Counted as each starts, and no end
    gives one back: it did go past, whatever became of it."""

    def reserved(
        self, until: datetime, sent_to: ModelCompany | None = None, *, past_limit: bool = False
    ) -> Tally:
        return replace(
            self,
            cuts=self.cuts + 1,
            committed_microusd=self.committed_microusd + RESERVED_MICROUSD,
            held_microusd=self.held_microusd + RESERVED_MICROUSD,
            at_full_price=self.at_full_price + 1,
            held_until=until,
            anthropic_microusd=self.anthropic_microusd + reserved_at_anthropic(sent_to),
            past_limit=self.past_limit + int(past_limit),
        )

    def settled(self, settlement: Settlement) -> Tally:
        return replace(
            self,
            cuts=self.cuts + settlement.cuts,
            committed_microusd=self.committed_microusd + settlement.committed_microusd,
            held_microusd=self.held_microusd - RESERVED_MICROUSD,
            at_full_price=self.at_full_price + settlement.at_full_price,
            declined=self.declined + settlement.declined,
            anthropic_microusd=self.anthropic_microusd + settlement.anthropic_microusd,
        )

    def has_room(self, limit_microusd: int) -> bool:
        """Whether one more whole reservation stays within `limit_microusd`."""
        return self.committed_microusd + RESERVED_MICROUSD <= limit_microusd


@dataclass(frozen=True, slots=True)
class OwnLimits:
    """How an account that may go past its own limits stands against them (`v1-e42-t18`)."""

    reached: tuple[OwnLimit, ...]
    today: Tally
    caps: CutCaps


@dataclass(frozen=True, slots=True)
class Settlement:
    """What a job's end changes in each of its three tallies. Its hold is always given up."""

    cuts: int
    committed_microusd: int
    at_full_price: int
    declined: int
    anthropic_microusd: int


def reserved_at_anthropic(sent_to: ModelCompany | None) -> int:
    """What part of a reservation counts as Anthropic's to bill: all of it, or none."""
    return RESERVED_MICROUSD if sent_to is ModelCompany.ANTHROPIC else 0


def settlement_of(end: CutJobEnd, sent_to: ModelCompany | None, owner_role: Role) -> Settlement:
    """What `end` gives back of the reservation of an `owner_role`'s job that was to go to `sent_to`.

    An unknown cost gives back nothing. A failed job that cost nothing gives the cut back too
    (ADR-0021 (2)): it failed before any model was paid for. A declined one was asked and answered, so it
    counts whatever it cost (the PM's ruling of 2026-12-26). A card its owner can't save because it joins two
    distant parts gives back its count alone, whatever it cost and known or not (the PM's ruling of
    2026-12-27); a card nobody measured counts. A job that failed at its own spending limit gives back its
    count alone too, for every account (the PM's ruling of 2026-12-28). One cut comes back at the most.
    """
    joined = (
        end.state is CutState.DONE
        and kept_back(end.joins_distant_parts, owner_role) is KeptBack.JOINS_DISTANT_PARTS
    )
    at_its_limit = end.state is CutState.FAILED and end.failure is CutFailure.LIMIT_REACHED
    declined = CutFailure.MODEL_DECLINED in {end.failure, end.stopped_by}
    reserved = reserved_at_anthropic(sent_to)
    bills = end.anthropic_cost or (end.cost if reserved else NO_COST)
    at_anthropic = (RESERVED_MICROUSD if bills.microusd is None else bills.microusd) - reserved
    if end.cost.microusd is None:
        return Settlement(
            cuts=-1 if joined or at_its_limit else 0,
            committed_microusd=0,
            at_full_price=0,
            declined=int(declined),
            anthropic_microusd=at_anthropic,
        )
    free = end.cost.microusd == 0 and end.state is CutState.FAILED and not declined
    return Settlement(
        cuts=-1 if free or joined or at_its_limit else 0,
        committed_microusd=end.cost.microusd - RESERVED_MICROUSD,
        at_full_price=-1,
        declined=int(declined),
        anthropic_microusd=at_anthropic,
    )


def team_refusal(tally: Tally, *, limit_microusd: int, now: datetime, used: CutRefusal) -> CutRefusal:
    """Why a full team tally refuses: `used`, or only held by jobs that may still be running."""
    running = tally.held_until is not None and now < tally.held_until
    unheld = tally.committed_microusd - tally.held_microusd
    return CutRefusal.TEAM_BUSY if running and unheld + RESERVED_MICROUSD <= limit_microusd else used


def job_day(created_at: datetime) -> date:
    """The day a job counts against: the one it was submitted on, in America/Chicago."""
    return budget_day(created_at)


def day_bounds(day: date) -> tuple[datetime, datetime]:
    """When `day` starts in America/Chicago, and when the next one does: :func:`job_day`'s other way round."""
    first, last = (
        datetime.combine(one, time.min, tzinfo=BUDGET_MONTH_ZONE).astimezone(UTC)
        for one in (day, day + timedelta(days=1))
    )
    return first, last


def job_month(created_at: datetime) -> CalendarMonth:
    """The month a job counts against, in America/Chicago."""
    return CalendarMonth.of(created_at)


def submission_hour(now: datetime) -> datetime:
    """The clock hour `now` is in, which starts when Chicago's does."""
    return now.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
