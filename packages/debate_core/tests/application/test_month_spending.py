"""The month so far against $400, over hand-made readers (`v1-e05-t27` ac4).

Every figure is written by hand, and the totals are added up by hand beside them. What these hold: no call is
counted twice, a part that was not read is never a zero, and the warnings come at 75% and 90%.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from datetime import UTC, date, datetime
from pathlib import Path

import pytest

from debate_core.application.budget import CalendarMonth, UnreadableUsageLog
from debate_core.application.cut_jobs.spending import Tally
from debate_core.application.errors import StoreCredentialsExpired
from debate_core.application.month_spending import (
    AwsBill,
    ModelMonth,
    MonthSpending,
    MonthSpendingService,
    Unread,
    notice_passed,
)

DEC_10 = datetime(2026, 12, 10, 18, 0, tzinfo=UTC)
"""Noon in Chicago on 10 December."""


@dataclass
class HandLog:
    directory: Path
    month: ModelMonth | None

    def model_month(self, month: CalendarMonth) -> ModelMonth:
        assert month == CalendarMonth(2026, 12)
        if self.month is None:
            raise UnreadableUsageLog(str(self.directory), "there is no such folder on this machine")
        return self.month


@dataclass
class HandTallies:
    by_day: dict[date, int]
    """Microdollars committed, by day."""
    anthropics: int = 0
    """How many of each day's are Anthropic's to bill."""

    def account_day(self, account: str, day: date) -> Tally:
        raise AssertionError("the month is the team's, whoever asked for the cuts")

    def team_day(self, day: date) -> tuple[Tally, frozenset[str]]:
        spent = self.by_day.get(day, 0)
        return (
            Tally(cuts=1, committed_microusd=spent, anthropic_microusd=self.anthropics if spent else 0),
            frozenset({"someone"}),
        )


@dataclass
class HandBill:
    answer: AwsBill
    asked: list[tuple[date, date]] = field(default_factory=lambda: [])

    def bill(self, first: date, end: date) -> AwsBill:
        self.asked.append((first, end))
        return self.answer


BILL = AwsBill(
    models_usd=70.0, hosting_tagged_usd=12.0, hosting_fargate_usd=3.0, others=(("Amazon DynamoDB", 5.0),)
)


def service(
    *,
    dev: ModelMonth | None = ModelMonth(40.0, 60.0, 0),  # noqa: B008
    prod: ModelMonth | None = ModelMonth(20.0, 0.0, 0),  # noqa: B008
    prod_folder: str = "prod",
    web_prod: Callable[[], HandTallies] = lambda: HandTallies(
        # 1 and 10 December count, 30 November and 11 December do not.
        {date(2026, 12, 1): 2_000_000, date(2026, 12, 10): 1_500_000}
        | {date(2026, 11, 30): 9_000_000, date(2026, 12, 11): 9_000_000}
    ),
    bill: Callable[[], HandBill] | None = lambda: HandBill(BILL),
    now: datetime = DEC_10,
) -> MonthSpendingService:
    return MonthSpendingService(
        logs={
            "dev": lambda: HandLog(Path("/logs/dev"), dev),
            "prod": lambda: HandLog(Path("/logs") / prod_folder, prod),
        },
        web_cuts={"dev": lambda: HandTallies({date(2026, 12, 3): 500_000}), "prod": web_prod},
        bill=bill,
        clock=lambda: now,
    )


def shares(month: MonthSpending) -> list[float]:
    return [part.share_usd for part in (*month.command_line, *month.web_cuts, month.hosting)]


def test_every_part_is_counted_once_against_its_share() -> None:
    month = service().so_far()

    assert shares(month) == [240.0, 70.0, 10.0, 30.0, 50.0]
    assert [part.read for part in month.web_cuts] == [0.5, 3.5]
    # Bedrock 40 + 20 and web cuts 0.5 + 3.5 are on the AWS bill too, so of its $70 only $6 is new.
    assert month.logged_on_aws_usd == 64.0
    assert month.billed_above_logged_usd == 6.0
    # 100 dev, 20 prod, 4 web cuts, 15 hosting, 6 above. DynamoDB's $5 is not in it.
    assert month.total_usd == 145.0
    assert month.complete
    assert month.notice_percent is None


def test_what_we_logged_counts_when_aws_has_billed_less_so_far() -> None:
    month = service(bill=lambda: HandBill(replace(BILL, models_usd=50.0))).so_far()

    assert month.billed_above_logged_usd == 0.0
    assert month.total_usd == 139.0


def test_what_anthropic_bills_for_web_cuts_hides_no_aws_charge() -> None:
    """Left in the comparison, its $3 would cover $3 AWS charged above what we logged."""
    days = {date(2026, 12, 1): 2_000_000, date(2026, 12, 10): 1_500_000}

    month = service(web_prod=lambda: HandTallies(days, anthropics=1_500_000)).so_far()

    assert [part.anthropic_usd for part in month.web_cuts] == [0.0, 3.0]
    assert month.web_cuts[1].read == 3.5, "whoever bills it, it is the web's share"
    # Bedrock 40 + 20 and web cuts 0.5 + 0.5, so $9 of AWS's $70 is new.
    assert (month.logged_on_aws_usd, month.billed_above_logged_usd) == (61.0, 9.0)
    assert month.total_usd == 148.0


def expired() -> HandTallies:
    raise StoreCredentialsExpired(hint="aws sso login --profile debate-prod-tub-accounts")


@pytest.mark.parametrize(
    ("made", "unread", "floor"),
    [
        # Without prod's log its $20 is unknown, but AWS billed it: 100 + 4 + 15 + (70 - 44).
        (service(prod=None), "there is no such folder", 145.0),
        # Without prod's web cuts: 120 + 0.5 + 15 + (70 - 60.5).
        (service(web_prod=expired), "no usable AWS credentials", 145.0),
        # Without the bill: 120 + 4.
        (service(bill=None), "--aws", 124.0),
        # Dev's log is counted once; prod's is not known to be nothing. 100 + 4 + 15 + (70 - 44).
        (service(prod_folder="dev"), "the same folder as dev's", 145.0),
        # On the first of a UTC month AWS has no whole day. 1 December in Chicago: web cuts are prod's $2.
        (
            service(now=datetime(2026, 12, 1, 18, 0, tzinfo=UTC)),
            "no whole day",
            122.0,
        ),
    ],
    ids=["a log missing", "a sign-in expired", "the bill not asked for", "one folder twice", "the first day"],
)
def test_a_part_that_was_not_read_makes_the_month_incomplete_and_is_no_zero(
    made: MonthSpendingService, unread: str, floor: float
) -> None:
    month = made.so_far()

    parts = (*month.command_line, *month.web_cuts, month.hosting)
    [why] = [part.read.reason for part in parts if isinstance(part.read, Unread)]
    assert unread in why
    assert month.parts_not_read == 1
    assert not month.complete
    assert month.total_usd == pytest.approx(floor)


def test_an_expired_sign_in_carries_the_command_that_cures_it() -> None:
    read = service(web_prod=expired).so_far().web_cuts[1].read

    assert read == Unread("no usable AWS credentials", "aws sso login --profile debate-prod-tub-accounts")


def test_a_call_with_no_known_price_makes_the_month_incomplete() -> None:
    month = service(dev=ModelMonth(40.0, 60.0, unpriced_calls=2)).so_far()

    assert (month.parts_not_read, month.unpriced_calls, month.complete) == (0, 2, False)


def test_the_bill_is_asked_for_whole_utc_days_of_the_chicago_month() -> None:
    asked: list[tuple[date, date]] = []
    # 22:00 on 31 December in Chicago, already 1 January in UTC: all of December, and none of January.
    for now in (DEC_10, datetime(2027, 1, 1, 4, 0, tzinfo=UTC)):
        service(bill=lambda: HandBill(BILL, asked), now=now).so_far()

    assert asked == [
        (date(2026, 12, 1), date(2026, 12, 10)),
        (date(2026, 12, 1), date(2027, 1, 1)),
    ]


@pytest.mark.parametrize(
    ("spent", "percent"), [(299.99, None), (300.0, 75), (359.99, 75), (360.0, 90), (450.0, 90)]
)
def test_the_warnings_come_at_75_and_90_percent(spent: float, percent: int | None) -> None:
    assert notice_passed(spent, 400.0) == percent
