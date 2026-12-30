"""What the site counts of each debater, and for how long (`v1-e42-t30`, the coach's decision of 2026-12-28).

Six counts for each debater and day, the same six for the team and month, and one line for each debater: the
username and the day of the last sign-in. **Numbers and days only.** Nothing here can hold a card, a search,
an article or a time of day, and the username is in the one line alone.

A day is one in Chicago, as for cuts. A count is kept until 90 days after its day began, and a team's month,
which names nobody, until 400 days after it began. So none is ever older than that, and the page leaves out
one that is past its end and that the table has not deleted yet.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from enum import StrEnum
from typing import Final

from debate_core.application.budget import CalendarMonth
from debate_core.application.cut_jobs.spending import day_bounds

__all__ = [
    "CART_COUNTS_A_DAY",
    "DAYS_KEPT",
    "MONTHS_KEPT",
    "DayOfUse",
    "DebaterSeen",
    "MonthOfUse",
    "UsageCount",
    "day_ends",
    "month_ends",
]

DAYS_KEPT: Final = timedelta(days=90)
MONTHS_KEPT: Final = timedelta(days=400)

CART_COUNTS_A_DAY: Final = 200
"""Where a debater's day of "Added to the cart" stops. It is the one count a script of the debater's own could
raise without opening a card, and 200 is 25 full carts (the PM's ruling of 2026-12-30)."""


class UsageCount(StrEnum):
    """The six, in the order the page has them."""

    SIGN_INS = "sign_ins"
    SEARCHES = "searches"
    CARDS_OPENED = "cards_opened"
    ADDED_TO_CART = "added_to_cart"
    COPIED = "copied"
    DOWNLOADED = "downloaded"


@dataclass(frozen=True, slots=True)
class DebaterSeen:
    """One debater who signed in. Its `repr` leaves out who."""

    account: str
    username: str = field(repr=False)
    last_sign_in: date


@dataclass(frozen=True, slots=True)
class DayOfUse:
    """One debater's day."""

    account: str
    day: date
    counts: Mapping[UsageCount, int] = field(default_factory=Counter[UsageCount])


@dataclass(frozen=True, slots=True)
class MonthOfUse:
    """The team's month: a total, and the first day anything was counted in it."""

    month: CalendarMonth
    first_day: date
    counts: Mapping[UsageCount, int] = field(default_factory=Counter[UsageCount])


def day_ends(day: date) -> datetime:
    """When what was counted on `day` is no longer kept."""
    return day_bounds(day + DAYS_KEPT)[0]


def month_ends(month: CalendarMonth) -> datetime:
    """When the team's `month` is no longer kept."""
    return day_bounds(month.first_day + MONTHS_KEPT)[0]
