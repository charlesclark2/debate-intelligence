"""Debaters' reviews of the site in a dictionary (`v1-e42-t32`), held to
:class:`~debate_core.testing.contracts.reviews.ReviewsContract` as the DynamoDB ones are.

Each operation can be told to fail, or to wait until the test lets it go on.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from datetime import datetime

from debate_core.application.errors import StoreUnavailable
from debate_core.application.tub.reviews import ASKED_AGAIN_AFTER, SiteReview

__all__ = ["Asked", "InMemoryReviews"]


@dataclass(slots=True)
class Asked:
    """What is kept of an account's last asking."""

    at: datetime
    asking: str
    is_answered: bool = False


class InMemoryReviews:
    """The three kinds of item, and which calls were made."""

    def __init__(self) -> None:
        self.kept: dict[str, SiteReview] = {}
        self.finders: set[tuple[str, str]] = set()
        """An account and a review's key."""
        self.asked: dict[str, Asked] = {}
        self.marks: dict[str, datetime] = {}
        """Each removed account's, until when."""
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

    def last_asked(self, account: str) -> datetime | None:
        self._called("last_asked")
        return self.asked[account].at if account in self.asked else None

    def ask(self, account: str, asking: str, *, at: datetime) -> bool:
        self._called("ask")
        last = self.asked.get(account)
        if account in self.marks or (last is not None and at < last.at + ASKED_AGAIN_AFTER):
            return False
        self.asked[account] = Asked(at, asking)
        return True

    def send(self, review: SiteReview) -> bool:
        self._called("send")
        last = self.asked.get(review.account)
        if last is None or last.asking != review.key.rpartition("-")[2]:
            return False
        if not last.is_answered:
            last.at, last.is_answered = review.sent_at, True
            self.kept[review.key] = review
            self.finders.add((review.account, review.key))
        return True

    def not_now(self, account: str, asking: str, *, at: datetime) -> None:
        self._called("not_now")
        last = self.asked.get(account)
        if last is not None and last.asking == asking and not last.is_answered:
            last.at = at

    def newest(self, limit: int, *, before: str | None = None) -> tuple[SiteReview, ...]:
        self._called("newest")
        keys = sorted((key for key in self.kept if before is None or key < before), reverse=True)
        return tuple(self.kept[key] for key in keys[:limit])

    def review(self, key: str) -> SiteReview | None:
        self._called("review")
        return self.kept.get(key)

    def delete(self, review: SiteReview) -> None:
        self._called("delete")
        self.kept.pop(review.key, None)
        self.finders.discard((review.account, review.key))

    def reviews_of(self, account: str) -> tuple[str, ...]:
        self._called("reviews_of")
        return tuple(sorted(key for whose, key in self.finders if whose == account))

    def mark_removed(self, account: str, *, until: datetime) -> None:
        self._called("mark_removed")
        self.asked.pop(account, None)
        self.marks[account] = until

    def erase(self, account: str, key: str) -> None:
        self._called("erase")
        self.kept.pop(key, None)
        self.finders.discard((account, key))
