"""When a debater is asked to review the site, and what a coach's list of reviews gives and records
(`v1-e42-t32`).

The box itself is `packages/debate_api/tests/test_reviews.py`'s, and how a review is kept is the store's own
contract's. Every name and word is made up.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from threading import Barrier

import pytest

from debate_core.application.budget import budget_day
from debate_core.application.errors import StoreUnavailable
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.audit import AuditRecord
from debate_core.application.tub.identity import Role
from debate_core.application.tub.review_asking import ReviewAsking
from debate_core.application.tub.review_pages import CoachsReviews, ReviewAnswering
from debate_core.application.tub.reviews import LONGEST_REVIEW, Helped, ReviewNotAccepted
from debate_core.application.tub.sessions import Session
from debate_core.application.tub.usage import UsageCount
from debate_core.application.tub.usage_counting import PAGE_WAIT, PAUSE
from debate_core.testing.contracts.reviews import a_review, asked_and_sent
from debate_core.testing.fakes.reviews import InMemoryReviews
from debate_core.testing.fakes.tub_usage import InMemoryUsageCounts

NOON = datetime(2027, 1, 12, 18, tzinfo=UTC)
"""January 12 in Chicago."""

SESSION = Session(
    subject="a-made-up-account",
    username="debater.one",
    role=Role.STUDENT,
    email_second_factor=False,
    started_at=NOON,
    last_seen_at=NOON,
    revalidated_at=NOON,
    csrf_token="x",
    refresh_token="y",
)
MINUTE, DAY = timedelta(minutes=1), timedelta(days=1)


class World:
    def __init__(self) -> None:
        self.store, self.counts = InMemoryReviews(), InMemoryUsageCounts()
        self.now, self.seconds = NOON, 0.0
        self.asking = self.another_copy()
        self.answering = ReviewAnswering(store=self.store, clock=lambda: self.now)
        self.records: list[AuditRecord] = []
        self.log_is_down = False
        self.coachs = CoachsReviews(store=self.store, audit=self, clock=lambda: self.now)

    def another_copy(self) -> ReviewAsking:
        """Another copy of the function, which remembers nothing of the first."""
        return ReviewAsking(
            store=self.store, days=self.counts, clock=lambda: self.now, monotonic=lambda: self.seconds
        )

    def uses_the_site(self, *days: date) -> None:
        for day in days or (budget_day(self.now),):
            self.counts.count_day(SESSION.subject, day, UsageCount.SEARCHES, 1)

    def asked(self, session: Session = SESSION) -> str | None:
        """What a page gets, from this copy of the function and from a new one. They never both ask."""
        found = [copy.asks(session) for copy in (self.asking, self.another_copy())]
        assert found[1] is None
        return found[0]

    def record(self, record: AuditRecord) -> None:
        if self.log_is_down:
            raise StoreUnavailable("PutLogEvents", "a log", "told to fail")
        self.records.append(record)


@pytest.fixture
def world() -> Iterator[World]:
    made = World()
    yield made
    made.store.go_on.set()


@pytest.fixture
def ready(world: World) -> World:
    """A debater who has used the site on three days and was never asked."""
    world.uses_the_site(date(2027, 1, 2), date(2027, 1, 11), date(2027, 1, 12))
    return world


# ------------------------------------------------------------------------------------------------
# When
# ------------------------------------------------------------------------------------------------


def test_a_debater_is_asked_on_the_third_day_of_use_in_chicago_and_not_before(world: World) -> None:
    """Three uses over two days there, though the third is on a third day in UTC."""
    for now in (datetime(2027, 1, 4, 18, tzinfo=UTC), *(datetime(2027, 1, 7, 5, 59, tzinfo=UTC),) * 2):
        world.now = now
        world.uses_the_site()
        assert world.asked() is None
    world.now = datetime(2027, 1, 7, 6, 1, tzinfo=UTC)
    assert world.asked() is None, "a third day, and nothing was done on it yet"
    world.uses_the_site()
    assert world.asked() is not None


@pytest.mark.parametrize("then", ["sends", "says-not-now", "passes-it-over"])
def test_a_debater_who_was_asked_is_asked_again_after_thirty_days_and_not_before(
    ready: World, then: str
) -> None:
    """From every copy of the function, and with another session: what it goes by is in the table. The days of
    use are not looked at again."""
    asking = ready.asked()
    assert asking is not None
    ready.now += 5 * MINUTE
    if then == "sends":
        ready.answering.send(SESSION, asking=asking, helped="some")
    elif then == "says-not-now":
        ready.answering.not_now(SESSION, asking=asking)
    else:
        ready.now -= 5 * MINUTE
    ready.counts.by_day.clear()

    again = ready.now + 30 * DAY
    for now in (ready.now, ready.now + 15 * DAY, again - MINUTE):
        ready.now = now
        assert ready.asked(replace(SESSION, csrf_token="another", started_at=now)) is None
    ready.now = again
    assert ready.asked() not in (None, asking)


def test_pages_opened_at_once_ask_once(ready: World) -> None:
    """Each from a copy of its own, and each told that the debater was never asked, before any asks."""
    at_once = 4
    together, last_asked = Barrier(at_once), ready.store.last_asked

    def told_together(account: str) -> datetime | None:
        answer = last_asked(account)
        together.wait(timeout=5)
        return answer

    ready.store.last_asked = told_together
    copies = [ready.another_copy() for _ in range(at_once)]
    with ThreadPoolExecutor(at_once) as pages:
        found = [page.result() for page in [pages.submit(copy.asks, SESSION) for copy in copies]]

    assert sum(one is not None for one in found) == 1


def test_a_coach_is_never_asked_and_nothing_is_looked_up(ready: World) -> None:
    ready.counts.calls.clear()

    assert ready.asked(replace(SESSION, role=Role.COACH)) is None
    assert ready.store.calls == ready.counts.calls == []


# ------------------------------------------------------------------------------------------------
# Never in a page's way
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("broken", ["last_asked", "days_used", "ask"])
def test_a_look_that_fails_asks_nobody_and_the_next_is_a_minute_later(
    ready: World, broken: str, caplog: pytest.LogCaptureFixture
) -> None:
    ready.store.failing = ready.counts.failing = {broken}
    assert ready.asking.asks(SESSION) is None
    ready.store.failing = ready.counts.failing = set()
    ready.store.calls.clear()

    ready.seconds = PAUSE - 1
    assert ready.asking.asks(SESSION) is None
    assert ready.store.calls == [], "not looked up"
    ready.seconds = PAUSE
    assert ready.asking.asks(SESSION) is not None

    (said,) = [one.getMessage() for one in caplog.records if one.levelno >= logging.WARNING]
    assert said == "nobody was asked for a review (StoreUnavailable): nobody is for 60 seconds"


def test_a_page_goes_out_without_a_slow_look_which_then_asks_nobody(ready: World) -> None:
    ready.store.go_on.clear()
    started = time.monotonic()
    assert ready.asking.asks(SESSION) is None
    assert time.monotonic() - started < PAGE_WAIT + 0.5
    ready.store.go_on.set()

    ready.seconds = PAUSE
    assert ready.asking.asks(SESSION) is not None, "the debater was not recorded as asked"
    assert ready.store.calls == ["last_asked", "last_asked", "ask"]


def test_a_debater_who_was_just_asked_costs_the_next_pages_no_look(ready: World) -> None:
    ready.asking.asks(SESSION)
    ready.store.calls.clear()

    assert ready.asking.asks(SESSION) is None
    assert ready.store.calls == []


# ------------------------------------------------------------------------------------------------
# What is sent
# ------------------------------------------------------------------------------------------------


def test_a_review_keeps_its_answer_its_own_lines_and_who_sent_it(ready: World) -> None:
    asking = ready.asked()
    assert asking is not None

    ready.answering.send(
        SESSION, asking=asking, helped="not-at-all", typed=" A\x00 dark page.\r\n\r\nSoon.\n"
    )

    (kept,) = ready.store.kept.values()
    assert (kept.helped.words, kept.words) == ("Not at all", "A dark page.\n\nSoon.")
    assert (kept.account, kept.username, kept.sent_at) == (SESSION.subject, "debater.one", ready.now)


@pytest.mark.parametrize(
    "sent",
    [
        {"helped": ""},
        {"helped": "very"},
        {"typed": "a" * (LONGEST_REVIEW + 1)},
        {"asking": "b" * 32},
        {"asking": "not one"},
    ],
    ids=["no-answer", "no-such-answer", "too-long", "another-asking", "no-asking"],
)
def test_a_form_the_box_could_not_send_is_not_a_review(ready: World, sent: dict[str, str]) -> None:
    form = {"asking": ready.asked() or "", "helped": Helped.SOME.value, "typed": ""} | sent

    with pytest.raises(ReviewNotAccepted, match="Your review wasn't sent. Try again in a minute."):
        ready.answering.send(SESSION, **form)
    assert ready.store.kept == {}


# ------------------------------------------------------------------------------------------------
# The coach's list
# ------------------------------------------------------------------------------------------------


def test_the_list_gives_fifty_at_a_time_and_none_past_its_year(world: World) -> None:
    every = [a_review(number) for number in range(51)]
    world.store.kept = {one.key: one for one in every}
    world.now = every[0].ends - timedelta(seconds=1)

    first = world.coachs.page(subject="the-coach", role=Role.COACH)
    second = world.coachs.page(subject="the-coach", role=Role.COACH, before=first.older)
    assert [one.key for one in first.reviews + second.reviews] == [one.key for one in reversed(every)]
    assert (len(first.reviews), second.older) == (50, None)

    world.now += timedelta(seconds=1)
    page = world.coachs.page(subject="the-coach", role=Role.COACH)
    assert (page.reviews, page.older) == (first.reviews, None)
    assert not world.coachs.delete(every[0].key, subject="the-coach", role=Role.COACH)
    assert every[0].key in world.store.kept


@pytest.mark.parametrize("act", ["page", "delete"])
@pytest.mark.parametrize("by", ["a-coach-while-the-log-is-down", "a-student"])
def test_no_review_is_given_or_deleted_that_is_not_recorded_as_a_coachs(
    world: World, act: str, by: str
) -> None:
    one = asked_and_sent(world.store, a_review(1))
    world.log_is_down = by.startswith("a-coach")
    asked = [] if act == "page" else [one.key]

    with pytest.raises(AccessNotRecorded if world.log_is_down else ValueError):
        role = Role.COACH if world.log_is_down else Role.STUDENT
        getattr(world.coachs, act)(*asked, subject="an-account", role=role)

    assert (world.store.review(one.key), world.records) == (one, [])
