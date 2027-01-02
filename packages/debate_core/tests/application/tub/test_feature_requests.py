"""What a debater may send as a feature request, and what a coach's list gives and records (`v1-e42-t31`).

Who may open which page is `packages/debate_api/tests/test_feature_requests.py`'s, and how a request is kept
is the store's own contract's. Every name and word is made up.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

import pytest

from debate_core.application.errors import StoreUnavailable
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.audit import AuditRecord
from debate_core.application.tub.feature_requests import (
    LONGEST_REQUEST,
    REQUESTS_KEPT,
    RequestNotAccepted,
    checked_words,
)
from debate_core.application.tub.identity import Role
from debate_core.application.tub.request_pages import CoachsRequests
from debate_core.testing.contracts.feature_requests import SENT_AT, a_request, sent
from debate_core.testing.fakes.feature_requests import InMemoryFeatureRequests


class World:
    def __init__(self) -> None:
        self.store, self.now = InMemoryFeatureRequests(), SENT_AT
        self.records: list[AuditRecord] = []
        self.log_is_down = False
        self.coachs = CoachsRequests(store=self.store, audit=self, clock=lambda: self.now)

    def record(self, record: AuditRecord) -> None:
        if self.log_is_down:
            raise StoreUnavailable("PutLogEvents", "a log", "told to fail")
        self.records.append(record)

    def keys(self, **asked: Any) -> list[str]:
        return [one.key for one in self.coachs.page(subject="the-coach", role=Role.COACH, **asked).requests]


@pytest.fixture
def world() -> World:
    return World()


def test_a_request_keeps_its_own_lines_and_nothing_around_or_hidden_in_them() -> None:
    assert checked_words(" \r\nA list\tof\x00 topics.\r\n\r\nBy date.\n ") == "A list of topics.\n\nBy date."
    assert len(checked_words("é" * LONGEST_REQUEST)) == LONGEST_REQUEST


@pytest.mark.parametrize(
    "typed", ["", " \r\n\t", "a" * (LONGEST_REQUEST + 1)], ids=["empty", "blank", "long"]
)
def test_nothing_and_too_much_are_not_a_request(typed: str) -> None:
    with pytest.raises(RequestNotAccepted, match="Type your request first, in up to 2,000 characters."):
        checked_words(typed)


def test_the_list_gives_fifty_at_a_time_and_says_whether_there_are_older_ones(world: World) -> None:
    keys = [a_request(number).key for number in range(101)]
    for number in range(101):
        world.store.kept[keys[number]] = a_request(number)

    first = world.coachs.page(subject="the-coach", role=Role.COACH)
    second = world.coachs.page(subject="the-coach", role=Role.COACH, before=first.older)
    third = world.coachs.page(subject="the-coach", role=Role.COACH, before=second.older)

    pages = [[one.key for one in page.requests] for page in (first, second, third)]
    assert pages == [keys[100:50:-1], keys[50:0:-1], keys[:1]]
    assert third.older is None
    del world.store.kept[keys[0]]
    assert world.coachs.page(subject="the-coach", role=Role.COACH, before=first.older).older is None


def test_a_request_past_its_year_is_never_shown_and_can_no_longer_be_acted_on(world: World) -> None:
    """The table deletes it within days, and until then the item is still there."""
    old, newer = a_request(0), a_request(1)
    sent(world.store, old)
    sent(world.store, newer)

    world.now = old.sent_at + REQUESTS_KEPT - timedelta(seconds=1)
    assert world.keys() == [newer.key, old.key]
    world.now += timedelta(seconds=1)
    assert world.keys() == [newer.key]
    assert not world.coachs.mark_done(old.key, subject="the-coach", role=Role.COACH)
    assert not world.coachs.delete(old.key, subject="the-coach", role=Role.COACH)
    assert world.store.request(old.key) == old


@pytest.mark.parametrize("act", ["page", "mark_done", "delete"])
@pytest.mark.parametrize("by", ["a-coach-while-the-log-is-down", "a-student"])
def test_nothing_is_given_or_changed_that_is_not_recorded_as_a_coachs(
    world: World, act: str, by: str
) -> None:
    one = a_request(0)
    sent(world.store, one)
    world.log_is_down = by.startswith("a-coach")
    asked = [] if act == "page" else [one.key]

    with pytest.raises(AccessNotRecorded if world.log_is_down else ValueError):
        role = Role.COACH if world.log_is_down else Role.STUDENT
        getattr(world.coachs, act)(*asked, subject="an-account", role=role)

    assert (world.store.request(one.key), world.records) == (one, [])
