"""The site's counts of its use in a dictionary (`v1-e42-t30`), held to
:class:`~debate_core.testing.contracts.tub_usage.UsageCountsContract` as the DynamoDB ones are.

Each operation can be told to fail, or to wait until the test lets it go on.
"""

from __future__ import annotations

import threading
from collections import Counter
from collections.abc import Sequence
from datetime import date, datetime

from debate_core.application.budget import CalendarMonth
from debate_core.application.errors import StoreUnavailable
from debate_core.application.tub.usage import DayOfUse, DebaterSeen, MonthOfUse, UsageCount

__all__ = ["InMemoryUsageCounts"]


class InMemoryUsageCounts:
    """The three kinds of item, and which calls were made."""

    def __init__(self) -> None:
        self.by_day: dict[tuple[str, date], Counter[UsageCount]] = {}
        self.by_account: dict[str, DebaterSeen] = {}
        self.by_month: dict[CalendarMonth, MonthOfUse] = {}
        self.marks: dict[tuple[str, date | None], datetime] = {}
        """A removed account's, by day, and with no day for its line. Each until when."""
        self.calls: list[str] = []
        self.failing: set[str] = set()
        self.go_on = threading.Event()
        """Cleared by a test, every call waits for it to be set."""
        self.go_on.set()

    def _called(self, operation: str) -> None:
        self.calls.append(operation)
        self.go_on.wait()
        if operation in self.failing:
            raise StoreUnavailable(operation, type(self).__name__, "told to fail")

    def connect(self) -> None:
        self._called("connect")

    def count_day(
        self, account: str, day: date, what: UsageCount, by: int, *, most: int | None = None
    ) -> bool:
        self._called("count_day")
        counts = self.by_day.get((account, day), Counter())
        if (account, day) in self.marks or (most is not None and counts[what] >= most):
            return False
        self.by_day[account, day] = counts + Counter({what: by})
        return True

    def signed_in(self, account: str, username: str, day: date) -> None:
        self._called("signed_in")
        if (account, None) not in self.marks:
            self.by_account[account] = DebaterSeen(account, username, day)

    def count_month(self, day: date, what: UsageCount, by: int) -> None:
        self._called("count_month")
        month = CalendarMonth.containing(day)
        kept = self.by_month.get(month, MonthOfUse(month, day))
        self.by_month[month] = MonthOfUse(month, kept.first_day, Counter(kept.counts) + Counter({what: by}))

    def debaters(self) -> tuple[DebaterSeen, ...]:
        self._called("debaters")
        return tuple(self.by_account.values())

    def days(self, *, since: date) -> tuple[DayOfUse, ...]:
        self._called("days")
        return tuple(
            DayOfUse(account, day, counts) for (account, day), counts in self.by_day.items() if day >= since
        )

    def days_used(self, account: str, *, since: date) -> int:
        self._called("days_used")
        return sum(whose == account and day >= since for whose, day in self.by_day)

    def months(self) -> tuple[MonthOfUse, ...]:
        self._called("months")
        return tuple(self.by_month[month] for month in sorted(self.by_month))

    def delete_day(self, account: str, day: date) -> None:
        self._called("delete_day")
        self.by_day.pop((account, day), None)
        self.marks.pop((account, day), None)

    def mark_removed(self, account: str, days: Sequence[date], *, until: datetime) -> None:
        self._called("mark_removed")
        for day in days:
            self.by_day.pop((account, day), None)
            self.marks[account, day] = until
        self.by_account.pop(account, None)
        self.marks[account, None] = until
