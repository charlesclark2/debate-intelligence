"""What every store of debaters' reviews of the site must do (`v1-e42-t32`).

Subclass :class:`ReviewsContract` in a `Test...` class and give it a `store` fixture that starts empty.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Protocol

from debate_core.application.ports.reviews import ReviewAsker, ReviewEraser, ReviewsForTheCoach, ReviewTaker
from debate_core.application.tub.feature_requests import request_key
from debate_core.application.tub.reviews import Helped, SiteReview

__all__ = ["ASKED_AT", "DEBATER", "OTHER_DEBATER", "Reviews", "ReviewsContract", "a_review", "asked_and_sent"]

DEBATER, OTHER_DEBATER = "a-made-up-account", "another-made-up-account"
ASKED_AT = datetime(2026, 12, 31, 18, 5, 3, 250_000, tzinfo=UTC)
THIRTY_DAYS = timedelta(days=30)


class Reviews(ReviewAsker, ReviewTaker, ReviewsForTheCoach, ReviewEraser, Protocol):
    """A store that asks, takes, answers the coach and erases."""


def asking(number: int) -> str:
    return f"{number:032x}"


def a_review(
    number: int, *, account: str = DEBATER, sent_at: datetime | None = None, words: str = "A made-up\nidea"
) -> SiteReview:
    """The answer to the `number`th asking, a minute after the one before."""
    moment = sent_at or ASKED_AT + timedelta(minutes=number)
    return SiteReview(
        key=request_key(moment, asking(number)),
        sent_at=moment,
        account=account,
        username="debater.one" if account == DEBATER else "debater.two",
        helped=Helped.A_LITTLE,
        words=words,
    )


def asked_and_sent(store: Reviews, review: SiteReview) -> SiteReview:
    """`review`, kept as the answer to an asking of a moment before."""
    assert store.ask(review.account, review.key[-32:], at=review.sent_at)
    assert store.send(review)
    return review


class ReviewsContract:
    def test_an_account_is_asked_once_in_thirty_days_however_many_pages_ask(self, store: Reviews) -> None:
        assert store.last_asked(DEBATER) is None
        assert [store.ask(DEBATER, asking(number), at=ASKED_AT) for number in (1, 2)] == [True, False]
        assert store.last_asked(DEBATER) == ASKED_AT
        assert store.ask(OTHER_DEBATER, asking(3), at=ASKED_AT)

        almost = ASKED_AT + THIRTY_DAYS - timedelta(seconds=1)
        assert not store.ask(DEBATER, asking(4), at=almost)
        assert store.ask(DEBATER, asking(5), at=ASKED_AT + THIRTY_DAYS)

    def test_an_answer_and_a_not_now_start_the_thirty_days_again(self, store: Reviews) -> None:
        later = ASKED_AT + timedelta(days=10)
        store.ask(DEBATER, asking(1), at=ASKED_AT)
        store.ask(OTHER_DEBATER, asking(2), at=ASKED_AT)

        assert store.send(a_review(1, sent_at=later))
        store.not_now(OTHER_DEBATER, asking(2), at=later)

        for account in (DEBATER, OTHER_DEBATER):
            assert store.last_asked(account) == later
            assert not store.ask(account, asking(3), at=ASKED_AT + THIRTY_DAYS)

    def test_one_asking_is_one_review_and_nobody_sends_one_they_were_not_asked_for(
        self, store: Reviews
    ) -> None:
        store.ask(DEBATER, asking(1), at=ASKED_AT)
        assert not store.send(a_review(2)), "another asking's id"
        assert not store.send(a_review(1, account=OTHER_DEBATER)), "someone else's"

        first, again = a_review(1), a_review(1, sent_at=ASKED_AT + timedelta(hours=1), words="Changed")
        assert store.send(first) and store.send(again)
        store.not_now(DEBATER, asking(1), at=ASKED_AT + timedelta(hours=2))

        assert (list(store.newest(50)), store.reviews_of(DEBATER)) == ([first], (first.key,))
        assert store.last_asked(DEBATER) == first.sent_at

    def test_reviews_are_listed_newest_first_and_a_deleted_one_is_gone(self, store: Reviews) -> None:
        first = asked_and_sent(store, a_review(1, words=""))
        second = asked_and_sent(store, a_review(2, account=OTHER_DEBATER))
        third = asked_and_sent(store, a_review(3, sent_at=ASKED_AT + THIRTY_DAYS + timedelta(hours=1)))

        assert list(store.newest(2)) == [third, second]
        assert list(store.newest(2, before=second.key)) == [first]
        assert (store.review(second.key), store.review(a_review(4).key)) == (second, None)

        for _ in range(2):
            store.delete(first)
        assert list(store.newest(50)) == [third, second]
        assert store.reviews_of(DEBATER) == (third.key,)
        assert store.send(a_review(3)), "its asking was answered"
        assert not store.ask(DEBATER, asking(5), at=third.sent_at), "and a delete asks nobody again"

    def test_a_removed_accounts_reviews_and_asking_are_erased_and_it_is_not_asked_again(
        self, store: Reviews
    ) -> None:
        others = asked_and_sent(store, a_review(9, account=OTHER_DEBATER))
        one = asked_and_sent(store, a_review(1))

        for _ in range(2):
            store.mark_removed(DEBATER, until=ASKED_AT + timedelta(days=2))
            store.erase(DEBATER, one.key)

        assert store.last_asked(DEBATER) is None
        assert not store.ask(DEBATER, asking(2), at=ASKED_AT + timedelta(days=90))
        assert not store.send(a_review(1))
        store.not_now(DEBATER, asking(1), at=ASKED_AT)
        assert store.last_asked(DEBATER) is None
        assert (store.reviews_of(DEBATER), list(store.newest(50))) == ((), [others])
