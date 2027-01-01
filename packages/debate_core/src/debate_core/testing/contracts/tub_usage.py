"""What every store of the site's counts must do (`v1-e42-t30`).

Subclass :class:`UsageCountsContract` in a `Test...` class and give it a `counts` fixture that starts empty.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Protocol

from debate_core.application.budget import CalendarMonth
from debate_core.application.ports.tub_usage import DaysOfUse, UsageCounter, UsageEraser, UsageReader
from debate_core.application.tub.usage import DayOfUse, DebaterSeen, MonthOfUse, UsageCount

__all__ = ["DAY", "DEBATER", "OTHER_DEBATER", "UsageCounts", "UsageCountsContract"]

DEBATER, OTHER_DEBATER = "a-made-up-account", "another-made-up-account"
DAY = date(2026, 12, 29)
"""A Tuesday, two days before the month ends."""


class UsageCounts(UsageCounter, UsageReader, DaysOfUse, UsageEraser, Protocol):
    """A store that counts, reads and erases."""


class UsageCountsContract:
    def test_the_counts_of_a_day_and_of_the_teams_month_add_up(self, counts: UsageCounts) -> None:
        counts.connect()
        for account, day, by in ((DEBATER, DAY, 1), (DEBATER, DAY, 8), (OTHER_DEBATER, date(2027, 1, 1), 2)):
            assert counts.count_day(account, day, UsageCount.DOWNLOADED, by)
            counts.count_month(day, UsageCount.DOWNLOADED, by)
        assert counts.count_day(DEBATER, DAY, UsageCount.SEARCHES, 1)

        both = {UsageCount.DOWNLOADED: 9, UsageCount.SEARCHES: 1}
        others = DayOfUse(OTHER_DEBATER, date(2027, 1, 1), {UsageCount.DOWNLOADED: 2})
        assert sorted(counts.days(since=DAY), key=lambda one: one.day) == [
            DayOfUse(DEBATER, DAY, both),
            others,
        ]
        assert list(counts.days(since=DAY + timedelta(days=1))) == [others]
        assert list(counts.months()) == [
            MonthOfUse(CalendarMonth(2026, 12), DAY, {UsageCount.DOWNLOADED: 9}),
            MonthOfUse(CalendarMonth(2027, 1), date(2027, 1, 1), {UsageCount.DOWNLOADED: 2}),
        ]

    def test_a_days_count_stops_at_its_most_and_the_others_go_on(self, counts: UsageCounts) -> None:
        cart = UsageCount.ADDED_TO_CART

        assert [counts.count_day(DEBATER, DAY, cart, 1, most=2) for _ in range(3)] == [True, True, False]

        assert counts.count_day(DEBATER, DAY, UsageCount.COPIED, 1)
        assert [dict(one.counts) for one in counts.days(since=DAY)] == [{cart: 2, UsageCount.COPIED: 1}]

    def test_a_debaters_days_of_use_are_each_one_day_and_nobody_elses(self, counts: UsageCounts) -> None:
        """`v1-e42-t32` asks a debater to review the site by them."""
        for back in (0, 1, 89, 90):
            counts.count_day(DEBATER, DAY - timedelta(days=back), UsageCount.SEARCHES, 2)
            counts.count_day(DEBATER, DAY - timedelta(days=back), UsageCount.COPIED, 1)
        counts.count_day(OTHER_DEBATER, DAY - timedelta(days=5), UsageCount.SEARCHES, 1)
        since = DAY - timedelta(days=89)

        assert [counts.days_used(who, since=since) for who in (DEBATER, OTHER_DEBATER, "nobody")] == [3, 1, 0]
        counts.mark_removed(DEBATER, [DAY], until=datetime(2026, 12, 31, tzinfo=UTC))
        assert counts.days_used(DEBATER, since=since) == 2

    def test_a_removed_account_is_read_nowhere_and_nothing_counts_it_again(self, counts: UsageCounts) -> None:
        tomorrow = DAY + timedelta(days=1)
        for account in (DEBATER, OTHER_DEBATER):
            counts.count_day(account, DAY, UsageCount.SEARCHES, 1)
            counts.count_day(account, DAY - timedelta(days=1), UsageCount.SEARCHES, 1)
            counts.signed_in(account, f"{account}.name", DAY)

        for _ in range(2):
            counts.mark_removed(DEBATER, [DAY, tomorrow], until=datetime(2026, 12, 31, tzinfo=UTC))
            counts.delete_day(DEBATER, DAY - timedelta(days=1))
        assert not counts.count_day(DEBATER, DAY, UsageCount.SEARCHES, 1)
        assert not counts.count_day(DEBATER, tomorrow, UsageCount.SEARCHES, 1)
        counts.signed_in(DEBATER, "a.name", DAY)

        assert {one.account for one in counts.days(since=date(2026, 1, 1))} == {OTHER_DEBATER}
        assert list(counts.debaters()) == [DebaterSeen(OTHER_DEBATER, f"{OTHER_DEBATER}.name", DAY)]
