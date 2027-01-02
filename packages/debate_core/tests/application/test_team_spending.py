"""The coach's page of what cuts cost: the month, a row for everyone who cut, what a debater has left today,
dev beside prod, and its words (`v1-e42-t29`).

Every account and figure is made up. Every limit is read from `WEB_CUT_CAPS`. What the store counts is
`debate_core.testing.contracts.cut_job_store`'s, and the page itself is
`packages/debate_api/tests/test_coach_spending_page.py`'s.
"""

from __future__ import annotations

import logging
from collections import Counter
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from debate_core.application.budget import CalendarMonth
from debate_core.application.cut_jobs.page_words import dollars
from debate_core.application.cut_jobs.record import UNKNOWN_COST, CutCost, CutJobEnd
from debate_core.application.cut_jobs.spending import RESERVED_MICROUSD, WEB_CUT_CAPS, CutCaps, Tally
from debate_core.application.cut_jobs.spending_words import (
    DEV_IS_UNREAD,
    cards_words,
    costs_that_add_up,
    limits_words,
    month_words,
)
from debate_core.application.cut_jobs.team_spending import (
    MonthSpending,
    RowKind,
    SpendingPage,
    SpendingRow,
    TeamSpending,
)
from debate_core.application.cut_jobs.usage import CutUsageService
from debate_core.application.errors import StoreUnavailable
from debate_core.application.ports.cut_jobs import CardsCounted
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.audit import AuditAction, AuditRecord
from debate_core.application.tub.identity import Role
from debate_core.testing.contracts.cut_job_store import a_cut_job, reserve
from debate_core.testing.fakes.cut_jobs import InMemoryCutJobStore

PROD, DEV, WHOLE = WEB_CUT_CAPS["prod"], WEB_CUT_CAPS["dev"], RESERVED_MICROUSD
NOW = datetime(2027, 1, 1, 5, 30, tzinfo=UTC)
"""11:30 PM on December 31 in Chicago, so the month is December."""
TODAY, DECEMBER = date(2026, 12, 31), CalendarMonth(2026, 12)
DAY = timedelta(days=1)
ONE, TWO, COACH = "student-one", "student-two", "the-coach"


class World:
    def __init__(self) -> None:
        self.jobs, self.dev = InMemoryCutJobStore(), InMemoryCutJobStore()
        self.records: list[AuditRecord] = []
        self.audit_fails = False
        self.asked = 0

    def record(self, record: AuditRecord) -> None:
        if self.audit_fails:
            raise StoreUnavailable("PutLogEvents", "the audit log", "told to fail")
        self.records.append(record)

    def cut(
        self,
        owner: str,
        username: str | None = None,
        *,
        back: int = 0,
        cost: CutCost | None = CutCost(100_000),  # noqa: B008 - frozen
        role: Role = Role.STUDENT,
        past_limit: bool = False,
    ) -> str:
        """A cut asked for `back` days ago; it is still running when its cost is None."""
        self.asked += 1
        at = NOW - back * DAY
        self.jobs.places.clear()
        job = a_cut_job(
            f"{self.asked:032x}",
            owner=owner,
            owner_role=role,
            username=username,
            created_at=at,
            past_limit=past_limit,
        )
        reserve(self.jobs, job)
        if cost is not None:
            self.jobs.claim(job.job_id, claim_id="c", now=at)
            assert self.jobs.finish(job, claim_id="c", end=CutJobEnd(at, cost, joins_distant_parts=False))
        return job.job_id

    def page(self, environment: str = "prod", *, dev: bool = True) -> SpendingPage:
        service = TeamSpending(
            jobs=self.jobs,
            audit=self,
            clock=lambda: NOW,
            environment=environment,
            dev=self.dev if dev else None,
        )
        return service.page(subject=COACH, role=Role.COACH)


@pytest.fixture
def world() -> World:
    return World()


# ------------------------------------------------------------------------------------------------
# The rows and the month
# ------------------------------------------------------------------------------------------------


def test_every_account_that_cut_this_month_is_in_a_row_and_the_rows_add_up_to_the_teams_spending(
    world: World,
) -> None:
    """Also an account that was removed, whose jobs and name are gone and whose tallies are not."""
    world.cut(TWO, "Zephyrine.two", back=30, cost=UNKNOWN_COST)
    world.cut(TWO, "Zephyrine.two", back=31, cost=CutCost(999_999))
    world.cut(ONE, "zephyrine.one", back=3)
    world.cut(ONE, "zephyrine.one", cost=None)
    world.cut("student-three", None, back=2)
    for account in ("student-four", "student-five"):
        world.jobs.delete_job(world.cut(account, "quince.gone", back=5, cost=CutCost(40_000)))
    for account in (COACH, "another-coach"):
        world.cut(account, "a.coach", back=1, role=Role.COACH, cost=CutCost(60_000))

    page = world.page()

    assert page.rows == (
        SpendingRow(RowKind.DEBATER, 2, 100_000 + WHOLE, "zephyrine.one", cuts_left=1),
        SpendingRow(RowKind.DEBATER, 1, WHOLE, "Zephyrine.two", cuts_left=2),
        SpendingRow(RowKind.DEBATER, 1, 100_000, None, cuts_left=2),
        SpendingRow(RowKind.REMOVED, 2, 80_000),
        SpendingRow(RowKind.COACHES, 2, 120_000),
    )
    prod = page.months[0]
    assert prod == MonthSpending("prod", DECEMBER, 2 * WHOLE + 400_000, PROD.team_month_microusd)
    printed = CutUsageService(world.jobs).usage(date(2026, 12, 1), TODAY)
    assert prod.spent_microusd == sum(day.cost_microusd for day in printed)
    assert sum(row.cost_microusd for row in page.rows) == prod.spent_microusd
    assert sum(row.cuts for row in page.rows) == sum(day.cuts for day in printed)
    assert "zephyr" not in repr(page).lower()


@pytest.mark.parametrize(
    ("today", "team_day", "team_month", "left"),
    [
        (Tally(cuts=1), 0, 0, PROD.account_day_microusd // WHOLE),
        (Tally(cuts=PROD.account_day_cuts - 1), 0, 0, 1),
        (Tally(cuts=1, committed_microusd=PROD.account_day_microusd - WHOLE), 0, 0, 1),
        (Tally(cuts=1, committed_microusd=PROD.account_day_microusd - WHOLE + 1), 0, 0, 0),
        (Tally(cuts=1), PROD.team_day_microusd - WHOLE, 0, 1),
        (Tally(cuts=1), PROD.team_day_microusd - WHOLE + 1, 0, 0),
        (Tally(cuts=1), 0, PROD.team_month_microusd - WHOLE, 1),
        (Tally(cuts=1), 0, PROD.team_month_microusd - WHOLE + 1, 0),
        (Tally(cuts=1), 0, PROD.team_month_microusd + 2 * WHOLE, 0),
    ],
    ids=[
        "nothing-near",
        "their-count",
        "their-dollars-for-one",
        "their-dollars",
        "the-teams-day-for-one",
        "the-teams-day",
        "the-teams-month-for-one",
        "the-teams-month",
        "past-the-teams-month",
    ],
)
def test_cuts_left_today_is_what_the_first_limit_to_stop_a_debater_allows(
    world: World, today: Tally, team_day: int, team_month: int, left: int
) -> None:
    world.cut(ONE, "zephyrine.one")
    world.cut(TWO, "zephyrine.two", back=1)
    world.jobs.tallies[(ONE, TODAY)] = today
    world.jobs.tallies[(None, TODAY)] = Tally(cuts=1, committed_microusd=team_day)
    world.jobs.tallies[(None, DECEMBER)] = Tally(cuts=1, committed_microusd=team_month)

    first, other = world.page().rows

    assert first.cuts_left == left
    untouched = min(PROD.account_day_cuts, PROD.account_day_microusd // WHOLE)
    for cap, spent in ((PROD.team_day_microusd, team_day), (PROD.team_month_microusd, team_month)):
        untouched = max(0, min(untouched, (cap - spent) // WHOLE))
    assert other.cuts_left == untouched, "one who has not cut today has the team's limits alone"


def test_a_coachs_cut_past_the_limit_changes_what_the_team_has_left_today_and_gives_no_coach_a_figure(
    world: World,
) -> None:
    """`v1-e42-t18`: the choice is the coach's, and dev's caps are the ones that allow it."""
    world.cut(ONE, "zephyrine.one", back=1)
    for _ in range(2):
        world.cut(COACH, role=Role.COACH, cost=UNKNOWN_COST, past_limit=True)

    debater, coaches = world.page("dev").rows

    assert debater.cuts_left == (DEV.team_day_microusd - 2 * WHOLE) // WHOLE
    assert (coaches.kind, coaches.cuts, coaches.cuts_left) == (RowKind.COACHES, 2, None)


# ------------------------------------------------------------------------------------------------
# Dev beside prod
# ------------------------------------------------------------------------------------------------


def test_prods_spending_page_has_devs_month_under_devs_limit_and_devs_page_asks_for_no_other(
    world: World,
) -> None:
    world.dev.tallies[(None, DECEMBER)] = Tally(committed_microusd=1_200_000)
    world.jobs.cards = CardsCounted(42, date(2027, 1, 12))

    page = world.page()

    assert page.months == (
        MonthSpending("prod", DECEMBER, 0, PROD.team_month_microusd),
        MonthSpending("dev", DECEMBER, 1_200_000, DEV.team_month_microusd),
    )
    assert (page.caps, page.cards, page.dev_is_unread, page.rows) == (PROD, world.jobs.cards, False, ())
    assert world.dev.calls == ["team_month"]

    world.dev.calls.clear()
    own = world.page("dev")
    assert own.months == (MonthSpending("dev", DECEMBER, 0, DEV.team_month_microusd),)
    assert (own.caps, own.dev_is_unread, world.dev.calls) == (DEV, False, [])


@pytest.mark.parametrize("given", [True, False], ids=["refused-or-slow", "no-name-for-its-table"])
def test_when_dev_cannot_be_read_prods_spending_is_given_all_the_same(
    world: World, given: bool, caplog: pytest.LogCaptureFixture
) -> None:
    """The second is a deploy that came before its Terraform apply."""
    world.cut(ONE, "zephyrine.one")
    world.dev.failing = {"team_month"}

    page = world.page(dev=given)

    assert ([one.environment for one in page.months], page.dev_is_unread) == (["prod"], True)
    assert page.months[0].spent_microusd == page.rows[0].cost_microusd == 100_000
    assert world.dev.calls == (["team_month"] if given else []), "and no second try"
    assert len(caplog.records) == 1 and "told to fail" not in caplog.text


# ------------------------------------------------------------------------------------------------
# The coach's switch
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("switch", ["off", "unreadable"])
def test_the_switch_changes_no_figure_or_record_of_the_spending_page_and_an_unread_one_is_not_called_off(
    world: World, switch: str, caplog: pytest.LogCaptureFixture
) -> None:
    world.cut(ONE, "zephyrine.one")
    while_on = world.page()
    world.jobs.on = False
    world.jobs.failing = {"is_on"} if switch == "unreadable" else set()

    page = world.page()

    assert not while_on.cutting_is_off
    assert page == replace(while_on, cutting_is_off=switch == "off")
    assert world.records == [AuditRecord(NOW, AuditAction.CUT_SPENDING_VIEWED, Role.COACH, COACH)] * 2
    assert len(caplog.records) == (switch == "unreadable") and "told to fail" not in caplog.text


# ------------------------------------------------------------------------------------------------
# What is read, and that it is recorded first
# ------------------------------------------------------------------------------------------------


def test_the_spending_of_the_whole_team_and_a_full_month_reads_each_days_tally_once(world: World) -> None:
    """Seven debaters and a coach who each cut on all 31 days: the most a page can read."""
    asked: Counter[tuple[object, ...]] = Counter()
    account_day, team_day = world.jobs.account_day, world.jobs.team_day

    def one_accounts(account: str, day: date) -> Tally:
        asked[account, day] += 1
        return account_day(account, day)

    def the_teams(day: date) -> tuple[Tally, frozenset[str]]:
        asked[None, day] += 1
        return team_day(day)

    for number in range(8):
        for back in range(31):
            world.cut(f"account-{number}", role=Role.COACH if number == 7 else Role.STUDENT, back=back)
    world.jobs.account_day, world.jobs.team_day = one_accounts, the_teams  # type: ignore[method-assign]
    world.jobs.calls.clear()

    world.page()

    assert set(asked.values()) == {1} and len(asked) == 31 + 8 * 31
    assert Counter(world.jobs.calls) == {
        "team_month": 1,
        "team_day": 31,
        "account_day": 8 * 31,
        "jobs_of": 8,
        "read": 8,
        "cards_counted": 1,
        "is_on": 1,
    }
    assert len(world.jobs.calls + world.dev.calls) == 299


def test_opening_the_spending_page_is_recorded_with_no_figure_or_name_and_not_given_when_it_cannot_be(
    world: World, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    world.cut(ONE, "zephyrine.one")

    world.page()

    assert world.records == [AuditRecord(NOW, AuditAction.CUT_SPENDING_VIEWED, Role.COACH, COACH)]
    world.audit_fails = True
    with pytest.raises(AccessNotRecorded, match="so the page was not sent"):
        world.page()
    assert "zephyrine" not in caplog.text and ONE not in caplog.text


# ------------------------------------------------------------------------------------------------
# The words
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("spent", "said", "left"),
    [
        (4_100_000, "$4.10", 25_900_000),
        (4_090_001, "$4.10", 25_900_000),
        (0, "$0.00", 30_000_000),
        (30_400_000, "$30.40", 0),
    ],
    ids=["whole-cents", "rounded-up", "nothing", "past-the-limit"],
)
def test_a_months_words_have_what_is_spent_and_left_adding_up_to_the_limit(
    spent: int, said: str, left: int
) -> None:
    caps = CutCaps(1, 1, 1, 30_000_000)

    words = month_words(MonthSpending("prod", DECEMBER, spent, caps.team_month_microusd))

    assert words == f"Prod, December: {said} spent, {dollars(left)} left of $30."


@pytest.mark.parametrize("environment", ["prod", "dev"])
def test_the_spending_pages_note_has_each_limit_of_its_own_environment(environment: str) -> None:
    caps = WEB_CUT_CAPS[environment]

    def said(microusd: int) -> str:
        return dollars(microusd).removesuffix(".00")

    assert limits_words(caps) == (
        f"A debater has a daily limit and no monthly one: {caps.account_day_cuts} cuts and "
        f"{said(caps.account_day_microusd)} a day. The team's limits, {said(caps.team_day_microusd)} a day "
        f"and {said(caps.team_month_microusd)} a month, can stop a debater sooner. A cut that is still "
        f"running, or whose cost isn't known, counts at {dollars(WHOLE)}. Cuts from the command line are not "
        "included."
    )
    changed = replace(caps, account_day_cuts=9, team_day_microusd=7_250_000)
    assert "9 cuts" in limits_words(changed) and "$7.25 a day" in limits_words(changed)


def test_the_count_of_cards_is_said_with_its_day_and_before_the_first_one_that_there_is_none() -> None:
    assert cards_words(CardsCounted(42, date(2027, 1, 12))) == (
        "Cards cut on this site since January 12, 2027: 42. A joined card that a debater can't save is not "
        "counted."
    )
    assert cards_words(None) == (
        "No card has been counted on this site yet. The count starts with the first one."
    )
    assert DEV_IS_UNREAD == "Dev's figures can't be read right now."


@pytest.mark.parametrize(
    "costs",
    [(), (0, 0), (3_334, 3_333, 3_333), (104_001, 0, 750_000, 91_999), (1, 1, 1), (4_999, 14_999, 24_999, 9)],
)
def test_the_costs_in_the_rows_add_up_to_the_cent_and_none_is_a_cent_off_or_made_from_nothing(
    costs: tuple[int, ...],
) -> None:
    def cents(shown: str) -> int:
        return int(shown.removeprefix("$").replace(".", ""))

    shown = [cents(one) for one in costs_that_add_up(costs)]

    assert sum(shown) == cents(dollars(sum(costs)))
    for cost, one in zip(costs, shown, strict=True):
        assert abs(one * 10_000 - cost) < 10_000 and (one == 0 or cost > 0)
