"""What every store of debaters' feature requests must do (`v1-e42-t31`).

Subclass :class:`FeatureRequestsContract` in a `Test...` class and give it a `store` fixture that starts
empty.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from typing import Protocol

from debate_core.application.ports.feature_requests import RequestEraser, RequestSender, RequestsForTheCoach
from debate_core.application.tub.feature_requests import (
    REQUESTS_A_DAY,
    FeatureRequest,
    RequestSent,
    request_key,
)

__all__ = [
    "OTHER_SENDER",
    "SENDER",
    "SENT_AT",
    "SENT_ON",
    "FeatureRequests",
    "FeatureRequestsContract",
    "a_request",
    "sent",
]

SENDER, OTHER_SENDER = "a-made-up-account", "another-made-up-account"
SENT_AT = datetime(2026, 12, 30, 18, 5, 3, 250_000, tzinfo=UTC)
SENT_ON = date(2026, 12, 30)


class FeatureRequests(RequestSender, RequestsForTheCoach, RequestEraser, Protocol):
    """A store that sends, answers the coach and erases."""


def a_request(number: int, *, account: str = SENDER, sent_at: datetime | None = None) -> FeatureRequest:
    """The `number`th made-up request, a minute after the one before."""
    moment = sent_at or SENT_AT + timedelta(minutes=number)
    return FeatureRequest(
        key=request_key(moment, f"{number:032x}"),
        sent_at=moment,
        account=account,
        username="debater.one" if account == SENDER else "debater.two",
        words=f"A made-up idea,\nnumber {number}",
    )


def sent(store: RequestSender, request: FeatureRequest, *, day: date = SENT_ON) -> RequestSent:
    return store.send(request, day=day, most=REQUESTS_A_DAY)


class FeatureRequestsContract:
    def test_requests_are_listed_newest_first_a_page_at_a_time(self, store: FeatureRequests) -> None:
        first, second, third = a_request(1), a_request(2, account=OTHER_SENDER), a_request(3)
        for one in (second, first, third):
            assert sent(store, one) is RequestSent.SENT

        assert list(store.newest(2)) == [third, second]
        assert list(store.newest(2, before=second.key)) == [first]
        assert store.request(second.key) == second
        assert store.request(a_request(4).key) is None

    def test_five_a_day_each_and_the_same_form_is_kept_once(self, store: FeatureRequests) -> None:
        pressed_again = a_request(1, sent_at=SENT_AT + timedelta(hours=1))
        for number in range(REQUESTS_A_DAY):
            assert sent(store, a_request(number)) is RequestSent.SENT
            if number:
                assert sent(store, pressed_again) is RequestSent.SENT, "with room for more, and with none"
        assert sent(store, a_request(6)) is RequestSent.NO_MORE_TODAY
        store.delete(a_request(0))
        assert sent(store, a_request(6)) is RequestSent.NO_MORE_TODAY, "a delete gives no send back"

        assert [one.key for one in store.newest(50)] == [a_request(number).key for number in (4, 3, 2, 1)]
        assert store.requests_of(SENDER) == tuple(a_request(number).key for number in (1, 2, 3, 4))
        assert sent(store, a_request(7, account=OTHER_SENDER)) is RequestSent.SENT
        assert sent(store, a_request(8), day=SENT_ON + timedelta(days=1)) is RequestSent.SENT

    def test_a_request_is_marked_and_deleted_and_nothing_brings_it_back(self, store: FeatureRequests) -> None:
        one, other = a_request(1), a_request(2)
        sent(store, one)
        sent(store, other)

        store.mark_done(one.key)
        assert list(store.newest(50)) == [other, replace(one, is_done=True)]

        for _ in range(2):
            store.delete(one)
            store.mark_done(one.key)
        assert list(store.newest(50)) == [other]
        assert store.requests_of(SENDER) == (other.key,)

    def test_a_removed_accounts_requests_are_erased_and_it_sends_no_more(
        self, store: FeatureRequests
    ) -> None:
        tomorrow, others = SENT_ON + timedelta(days=1), a_request(9, account=OTHER_SENDER)
        for one in (a_request(1), a_request(2), others):
            sent(store, one)

        for _ in range(2):
            store.mark_removed(SENDER, [SENT_ON, tomorrow], until=SENT_AT + timedelta(days=2))
            for number in (1, 2):
                store.erase(SENDER, a_request(number).key)

        for day in (SENT_ON, tomorrow):
            assert sent(store, a_request(3), day=day) is RequestSent.ACCOUNT_REMOVED
        assert (store.requests_of(SENDER), list(store.newest(50))) == ((), [others])
