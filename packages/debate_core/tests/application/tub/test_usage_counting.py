"""What a debater does is counted, and never holds them up (`v1-e42-t30`, ac1 and ac2).

Which page counts what is `packages/debate_api/tests/test_usage_counts.py`'s.
"""

from __future__ import annotations

import logging
import time
from collections import Counter
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime

import pytest

from debate_core.application.tub.identity import Role
from debate_core.application.tub.sessions import Session
from debate_core.application.tub.usage import CART_COUNTS_A_DAY, DebaterSeen, UsageCount
from debate_core.application.tub.usage_counting import (
    MOST_AT_ONCE,
    PAGE_WAIT,
    PAUSE,
    SIGN_IN_WAIT,
    UsageCounting,
)
from debate_core.testing.fakes.tub_usage import InMemoryUsageCounts

NOW = datetime(2026, 12, 30, 5, 59, tzinfo=UTC)
"""One minute before midnight in Chicago, so still the 29th there."""
TODAY = date(2026, 12, 29)


type Act = Callable[[UsageCounting], None]


def a_session(role: Role = Role.STUDENT) -> Session:
    return Session(
        subject="a-made-up-account",
        username="debater.one",
        role=role,
        email_second_factor=False,
        started_at=NOW,
        last_seen_at=NOW,
        revalidated_at=NOW,
        csrf_token="x",
        refresh_token="y",
    )


class World:
    def __init__(self) -> None:
        self.store, self.seconds = InMemoryUsageCounts(), 0.0
        self.counting = UsageCounting(store=self.store, clock=lambda: NOW, monotonic=lambda: self.seconds)

    def counted(self) -> dict[str, int]:
        counts = self.store.by_day.get((SUBJECT, TODAY), Counter[UsageCount]())
        return {one.value: number for one, number in counts.items()}

    def is_paused(self) -> bool:
        """Whether a count asked for now reaches the table."""
        self.store.calls.clear()
        self.counting.count(a_session(), UsageCount.COPIED)
        return self.store.calls == []


SUBJECT = a_session().subject


@pytest.fixture
def world() -> Iterator[World]:
    made = World()
    yield made
    made.store.go_on.set()


ACTIONS: list[tuple[Callable[[UsageCounting, Session], None], dict[str, int], list[str]]] = [
    (UsageCounting.signed_in, {"sign_ins": 1}, ["count_day", "signed_in", "count_month"]),
    *(
        (
            lambda counting, session, what=what, by=by: counting.count(session, what, by),
            {what.value: by},
            ["count_day", "count_month"],
        )
        for what, by in (
            (UsageCount.SEARCHES, 1),
            (UsageCount.CARDS_OPENED, 1),
            (UsageCount.ADDED_TO_CART, 1),
            (UsageCount.COPIED, 1),
            (UsageCount.DOWNLOADED, 8),
        )
    ),
]


@pytest.mark.parametrize(("act", "counts", "writes"), ACTIONS, ids=[*UsageCount])
def test_an_action_raises_its_own_count_for_the_day_and_the_month_and_a_coachs_raises_none(
    world: World,
    act: Callable[[UsageCounting, Session], None],
    counts: dict[str, int],
    writes: list[str],
) -> None:
    act(world.counting, a_session(Role.COACH))
    assert world.store.calls == []

    act(world.counting, a_session())

    assert world.counted() == counts
    [month] = world.store.by_month.values()
    assert (month.first_day, dict(month.counts)) == (TODAY, counts)
    assert world.store.calls == writes
    seen = {SUBJECT: DebaterSeen(SUBJECT, "debater.one", TODAY)} if "sign_ins" in counts else {}
    assert world.store.by_account == seen


LIMITS: list[tuple[Act, float, float]] = [
    (lambda counting: counting.count(a_session(), UsageCount.SEARCHES), PAGE_WAIT, SIGN_IN_WAIT),
    (lambda counting: counting.signed_in(a_session()), SIGN_IN_WAIT, 3 * SIGN_IN_WAIT),
]


@pytest.mark.parametrize(("act", "limit", "next_limit"), LIMITS, ids=["a-page", "a-sign-in"])
def test_a_count_that_hangs_is_waited_for_until_its_limit_and_no_longer(
    world: World, act: Act, limit: float, next_limit: float
) -> None:
    world.store.go_on.clear()
    started = time.monotonic()

    act(world.counting)

    assert limit * 0.95 <= time.monotonic() - started < next_limit


def test_a_minute_without_counts_starts_with_an_error_or_with_two_slow_ones_in_a_row(world: World) -> None:
    def slow() -> None:
        world.store.go_on.clear()
        world.counting.count(a_session(), UsageCount.SEARCHES)
        world.store.go_on.set()

    slow()
    assert not world.is_paused()
    slow()
    assert not world.is_paused(), "the two were not in a row"
    slow()
    slow()
    assert world.is_paused()
    world.seconds += PAUSE - 1
    assert world.is_paused()
    world.seconds += 1
    assert not world.is_paused()

    world.store.failing = {"count_month"}
    world.counting.count(a_session(), UsageCount.SEARCHES)
    world.store.failing = set()
    assert world.is_paused()


@pytest.mark.parametrize("lands", [True, False], ids=["it-lands", "it-fails"])
def test_a_count_that_was_given_up_on_is_never_sent_again_and_no_later_page_hears_of_it(
    world: World, lands: bool
) -> None:
    world.store.go_on.clear()
    world.counting.count(a_session(), UsageCount.SEARCHES)
    world.store.failing = set() if lands else {"count_day"}
    world.store.go_on.set()
    world.counting._threads.shutdown(wait=True)  # pyright: ignore[reportPrivateUsage]

    assert world.store.calls == (["count_day", "count_month"] if lands else ["count_day"])
    assert world.counted() == ({"searches": 1} if lands else {})
    assert world.counting._paused_until < 0, "its late failure is not the next page's"  # pyright: ignore[reportPrivateUsage]


def test_counts_that_hang_do_not_pile_up(world: World, caplog: pytest.LogCaptureFixture) -> None:
    world.store.go_on.clear()
    for _ in range(MOST_AT_ONCE):
        world.counting.connect()
    started = time.monotonic()

    for _ in range(50):
        world.counting.count(a_session(), UsageCount.SEARCHES)

    # A busy machine has taken 0.6 s for the 50, so the limit is far above that and half of 50 waits.
    assert time.monotonic() - started < 50 * PAGE_WAIT / 2, "with no thread free nothing is waited for"
    refused = "a usage count was not written: earlier ones are not over yet"
    assert [record.getMessage() for record in caplog.records] == [refused] * 50
    assert len(world.counting._threads._threads) == MOST_AT_ONCE  # pyright: ignore[reportPrivateUsage]
    world.store.go_on.set()
    world.counting._threads.shutdown(wait=True)  # pyright: ignore[reportPrivateUsage]
    assert world.store.calls == ["connect"] * MOST_AT_ONCE
    assert {record.levelno for record in caplog.records} == {logging.WARNING}
    assert SUBJECT not in caplog.text and "searches" not in caplog.text and "debater" not in caplog.text


def test_the_log_says_how_long_a_copy_of_the_functions_first_two_writes_took_and_no_more(
    world: World, caplog: pytest.LogCaptureFixture
) -> None:
    """What the runbook's check on dev reads: a cold write and a warm one."""
    caplog.set_level(logging.INFO)
    world.counting.connect()
    for _ in range(3):
        world.counting.signed_in(a_session())
    world.counting._threads.shutdown(wait=True)  # pyright: ignore[reportPrivateUsage]

    assert sorted(record.getMessage() for record in caplog.records) == [
        "the connection for the counts of use took 0 ms",
        "the first write of the counts of use took 0 ms",
        "the second write of the counts of use took 0 ms",
    ]


def test_a_cart_past_its_day_and_a_removed_accounts_session_raise_neither_the_day_nor_the_month(
    world: World,
) -> None:
    for _ in range(CART_COUNTS_A_DAY + 5):
        world.counting.count(a_session(), UsageCount.ADDED_TO_CART)
    [month] = world.store.by_month.values()
    assert world.counted() == month.counts == {"added_to_cart": 200}

    world.store.mark_removed(SUBJECT, [TODAY], until=NOW)
    world.counting.signed_in(a_session())
    assert (world.store.by_day, world.store.by_account) == ({}, {})
    assert list(world.store.by_month.values()) == [month]
