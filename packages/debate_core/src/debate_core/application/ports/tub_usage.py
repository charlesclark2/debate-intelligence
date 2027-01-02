"""Where the site's counts of its use are kept (`v1-e42-t30`): a port for each of those who use them.

The tub's function counts and reads, and a debater's page asks on how many days they used the site, which
says whether they may be asked to review it (`v1-e42-t32`). `tub users remove` erases, and can neither read a
count nor reach the team's months.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime
from typing import Protocol

from debate_core.application.tub.usage import DayOfUse, DebaterSeen, MonthOfUse, UsageCount

__all__ = ["DaysOfUse", "UsageCounter", "UsageEraser", "UsageReader"]


class UsageCounter(Protocol):
    """Adds to the counts. Each call is one write, made once."""

    def connect(self) -> None:
        """Open the connection the first count will use. It writes nothing."""
        ...

    def count_day(
        self, account: str, day: date, what: UsageCount, by: int, *, most: int | None = None
    ) -> bool:
        """Add `by` to the debater's day. False, and nothing added, for an account that was removed and for
        a count that has reached `most`."""
        ...

    def signed_in(self, account: str, username: str, day: date) -> None:
        """Keep the debater's username and the day; nothing for an account that was removed."""
        ...

    def count_month(self, day: date, what: UsageCount, by: int) -> None:
        """Add `by` to the team's month that `day` is in."""
        ...


class UsageReader(Protocol):
    """Reads the counts for the coach's page, one kind at a time. A removed account's mark is none of them."""

    def debaters(self) -> Sequence[DebaterSeen]:
        """Every debater kept."""
        ...

    def days(self, *, since: date) -> Sequence[DayOfUse]:
        """Every debater's days from `since` on."""
        ...

    def months(self) -> Sequence[MonthOfUse]:
        """Every month kept, oldest first."""
        ...


class DaysOfUse(Protocol):
    def days_used(self, account: str, *, since: date) -> int:
        """On how many days from `since` on the account did anything that is counted."""
        ...


class UsageEraser(Protocol):
    """Erases one account's counts. Each call does nothing when it was already done."""

    def delete_day(self, account: str, day: date) -> None:
        """Delete the account's day."""
        ...

    def mark_removed(self, account: str, days: Sequence[date], *, until: datetime) -> None:
        """Empty each of `days` and the account's line, and refuse them any count until `until`."""
        ...
