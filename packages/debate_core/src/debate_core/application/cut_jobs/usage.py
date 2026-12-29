"""What web cuts have cost, by day and by account: the figures `tub cutting usage` prints (`v1-e42-t03`).

It reads the tallies the reservations and settlements wrote, and never a job, so it has no sentence to
show. An account is named by its opaque id alone. A job that never said what it cost is in every figure at
its whole reservation (:mod:`~debate_core.application.cut_jobs.spending`).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from debate_core.application.cut_jobs.spending import Tally
from debate_core.application.ports.cut_jobs import CutSpendReader

__all__ = ["AccountUsage", "CutUsageService", "DayUsage"]


@dataclass(frozen=True, slots=True)
class AccountUsage:
    """One account's web cuts on one day."""

    account: str
    cuts: int
    cost_microusd: int
    at_full_price: int
    """How many of the cuts count at the whole $0.75: running, dead, or of unknown cost."""
    declined: int = 0
    """How many the AI's safety checks declined (`v1-e42-t14`): never why, or what was asked."""
    past_limit: int = 0
    """How many started past the account's own limit, by the coach's choice (`v1-e42-t18`)."""


@dataclass(frozen=True, slots=True)
class DayUsage:
    """The team's web cuts on one day, and each account's share."""

    day: date
    cuts: int
    cost_microusd: int
    at_full_price: int
    accounts: tuple[AccountUsage, ...]
    declined: int = 0
    past_limit: int = 0


class CutUsageService:
    """Reads web cutting's spend."""

    def __init__(self, tallies: CutSpendReader) -> None:
        self._tallies = tallies

    def usage(self, first: date, last: date) -> tuple[DayUsage, ...]:
        """Each day from `first` to `last` on which a cut counts or went past a limit, oldest first."""
        days = (first + timedelta(days=number) for number in range((last - first).days + 1))
        return tuple(used for used in map(self._day, days) if used is not None)

    def _day(self, day: date) -> DayUsage | None:
        team, accounts = self._tallies.team_day(day)
        if not _counts(team):
            return None
        tallies = ((account, self._tallies.account_day(account, day)) for account in sorted(accounts))
        return DayUsage(
            day=day,
            cuts=team.cuts,
            cost_microusd=team.committed_microusd,
            at_full_price=team.at_full_price,
            declined=team.declined,
            past_limit=team.past_limit,
            accounts=tuple(
                AccountUsage(
                    account,
                    tally.cuts,
                    tally.committed_microusd,
                    tally.at_full_price,
                    tally.declined,
                    tally.past_limit,
                )
                for account, tally in tallies
                if _counts(tally)
            ),
        )


def _counts(tally: Tally) -> bool:
    return tally.cuts > 0 or tally.committed_microusd > 0 or tally.past_limit > 0
