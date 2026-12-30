"""The coach's page of how the site is used: who is on it, for which days, and that it is recorded first
(`v1-e42-t30`, ac4, ac5 and ac6). Every name and number is made up."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta

import pytest

from debate_core.application.budget import CalendarMonth
from debate_core.application.errors import StoreUnavailable
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.audit import AuditRecord
from debate_core.application.tub.identity import Role
from debate_core.application.tub.usage import UsageCount
from debate_core.application.tub.usage_page import SiteUsage, UsagePage
from debate_core.testing.fakes.tub_usage import InMemoryUsageCounts

NOW = datetime(2026, 12, 29, 18, 0, tzinfo=UTC)
TODAY = date(2026, 12, 29)
SEARCHES = UsageCount.SEARCHES


def ago(days: int) -> date:
    return TODAY - timedelta(days=days)


class Audit:
    def __init__(self) -> None:
        self.records: list[AuditRecord] = []
        self.failing = False

    def record(self, record: AuditRecord) -> None:
        if self.failing:
            raise StoreUnavailable("PutLogEvents", "a log", "told to fail")
        self.records.append(record)


@pytest.fixture
def counts() -> InMemoryUsageCounts:
    return InMemoryUsageCounts()


def page_of(counts: InMemoryUsageCounts, audit: Audit | None = None) -> UsagePage:
    service = SiteUsage(counts=counts, audit=audit or Audit(), clock=lambda: NOW)
    return service.page(subject="the-coach", role=Role.COACH)


def test_a_row_is_a_debater_of_the_last_90_days_with_the_last_30_days_counts(
    counts: InMemoryUsageCounts,
) -> None:
    for account, last in (("a", ago(0)), ("b", ago(89)), ("gone", ago(90))):
        counts.signed_in(account, {"a": "Zed", "b": "abe", "gone": "expired"}[account], last)
        counts.count_day(account, last, SEARCHES, 1)
    counts.count_day("a", ago(29), SEARCHES, 2)
    counts.count_day("a", ago(30), SEARCHES, 40)
    counts.count_day("a", ago(0), UsageCount.DOWNLOADED, 8)

    page = page_of(counts)

    assert [(row.username, row.last_sign_in, dict(row.counts)) for row in page.debaters] == [
        ("abe", ago(89), {}),
        ("Zed", ago(0), {SEARCHES: 3, UsageCount.DOWNLOADED: 8}),
    ]


def test_the_teams_months_are_newest_first_and_end_after_400_days(counts: InMemoryUsageCounts) -> None:
    """The first of November 2025 is 423 days before, and the first of December 393."""
    for day in (date(2025, 11, 30), date(2025, 12, 5), date(2026, 12, 1)):
        counts.count_month(day, SEARCHES, 1)

    assert [one.month for one in page_of(counts).months] == [
        CalendarMonth(2026, 12),
        CalendarMonth(2025, 12),
    ]


@pytest.mark.parametrize(
    ("first", "says"), [(ago(0), ago(0)), (ago(29), ago(29)), (ago(30), None), (None, None)]
)
def test_the_page_says_when_counting_started_until_it_has_30_full_days(
    counts: InMemoryUsageCounts, first: date | None, says: date | None
) -> None:
    if first is not None:
        counts.count_month(first, SEARCHES, 1)
        counts.count_day("a", TODAY, SEARCHES, 1)

    assert page_of(counts).counting_since == says


def test_the_page_of_usage_is_recorded_first_and_the_record_holds_no_count_and_no_debater(
    counts: InMemoryUsageCounts,
) -> None:
    counts.signed_in("a", "debater.one", TODAY)
    audit = Audit()

    page_of(counts, audit)

    [record] = audit.records
    assert (record.action.value, record.actor_subject) == ("usage-counts-viewed", "the-coach")
    assert (record.account_subject, record.count) == (None, None)
    audit.failing = True
    with pytest.raises(AccessNotRecorded, match="so the page was not sent"):
        page_of(counts, audit)
