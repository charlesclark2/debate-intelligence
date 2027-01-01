"""What the coach's page of spending says (`v1-e42-t29`), in the words the coach approved on 2026-12-28.
:data:`CUTTING_IS_OFF` is later, from `v1-e42-t38`.

Every limit is read from the :class:`~debate_core.application.cut_jobs.spending.CutCaps` it is given, and no
figure is typed here. An amount spent is rounded up to a cent, as on the coach's other pages, and what is left
is the limit less that, so the two always add up to it.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Final

from debate_core.application.cut_jobs.page_words import dollars
from debate_core.application.cut_jobs.spending import RESERVED_MICROUSD, CutCaps
from debate_core.application.cut_jobs.team_spending import MonthSpending
from debate_core.application.ports.cut_jobs import CardsCounted

__all__ = [
    "CUTTING_IS_OFF",
    "DEV_IS_UNREAD",
    "cards_words",
    "costs_that_add_up",
    "limits_words",
    "month_words",
]

DEV_IS_UNREAD: Final = "Dev's figures can't be read right now."

CUTTING_IS_OFF: Final = (
    "Cutting is turned off right now, so nobody can start a cut, whatever this table says is left."
)
"""Said under the table, and only where there is one."""

_CENT: Final = 10_000
"""One cent, in millionths of a dollar."""


def month_words(spending: MonthSpending) -> str:
    """What one environment has spent this month, and what is left of its limit: never less than nothing."""
    spent = _cents(spending.spent_microusd)
    left = max(0, spending.cap_microusd // _CENT - spent)
    where = f"{spending.environment.capitalize()}, {spending.month.first_day:%B}"
    limit = _limit(spending.cap_microusd)
    return f"{where}: {dollars(spent * _CENT)} spent, {dollars(left * _CENT)} left of {limit}."


def cards_words(counted: CardsCounted | None) -> str:
    """How many cards were cut on the site, and since when; before the first one, that there is none."""
    if counted is None:
        return "No card has been counted on this site yet. The count starts with the first one."
    return (
        f"Cards cut on this site since {counted.since:%B} {counted.since.day}, {counted.since.year}: "
        f"{counted.cards}. A joined card that a debater can't save is not counted."
    )


def limits_words(caps: CutCaps) -> str:
    """What limits a debater, and what the figures count and leave out."""
    account, day, month = map(
        _limit, (caps.account_day_microusd, caps.team_day_microusd, caps.team_month_microusd)
    )
    return (
        f"A debater has a daily limit and no monthly one: {caps.account_day_cuts} cuts and {account} a day. "
        f"The team's limits, {day} a day and {month} a month, can stop a debater sooner. A cut that is still "
        f"running, or whose cost isn't known, counts at {_limit(RESERVED_MICROUSD)}. Cuts from the command "
        "line are not included."
    )


def costs_that_add_up(costs_microusd: Sequence[int]) -> tuple[str, ...]:
    """Each cost to a cent, so that together they are the month's own figure, which is rounded up once.

    Each is cut down to a cent, and the cents that are then missing go to those that lost the most. So no
    cost is a whole cent from what it was, and one of nothing stays nothing.
    """
    cents = [cost // _CENT for cost in costs_microusd]
    lost_most = sorted(range(len(cents)), key=lambda place: -(costs_microusd[place] % _CENT))
    for place in lost_most[: _cents(sum(costs_microusd)) - sum(cents)]:
        cents[place] += 1
    return tuple(dollars(cent * _CENT) for cent in cents)


def _cents(microusd: int) -> int:
    return -(-microusd // _CENT)


def _limit(microusd: int) -> str:
    """A limit: `$30` where it is whole dollars, and `$1.50` where it is not."""
    return dollars(microusd).removesuffix(".00")
