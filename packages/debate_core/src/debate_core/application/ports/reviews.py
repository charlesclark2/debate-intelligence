"""Where debaters' reviews of the site, and when each debater was asked for one, are kept (`v1-e42-t32`): a
port for each of those who use them.

The search page asks. A debater's answer is taken, and no page of theirs can read one. The coach's pages read
and delete. `tub users remove` finds an account's reviews and erases them, and never reads one.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime
from typing import Protocol

from debate_core.application.tub.reviews import SiteReview

__all__ = ["ReviewAsker", "ReviewEraser", "ReviewTaker", "ReviewsForTheCoach"]


class ReviewAsker(Protocol):
    def last_asked(self, account: str) -> datetime | None:
        """When the account was last asked, answered or said "Not now"; None when that is not kept."""
        ...

    def ask(self, account: str, asking: str, *, at: datetime) -> bool:
        """Record that the account is asked now, under the random id `asking`.

        False, and nothing recorded, when it was asked in the 30 days before, by another window too, or was
        removed. So of any number of pages at once, one may ask."""
        ...


class ReviewTaker(Protocol):
    def send(self, review: SiteReview) -> bool:
        """Keep the review, and start the account's 30 days again, together or not at all.

        True when it is kept, by this call or by an earlier one for the same asking. False when the account
        was not asked with that id last, or was removed."""
        ...

    def not_now(self, account: str, asking: str, *, at: datetime) -> None:
        """Start the account's 30 days again. Nothing for an asking that was answered or is not the last."""
        ...


class ReviewsForTheCoach(Protocol):
    def newest(self, limit: int, *, before: str | None = None) -> Sequence[SiteReview]:
        """At most `limit` reviews, newest first, from before the one with the key `before`."""
        ...

    def review(self, key: str) -> SiteReview | None:
        """The one with this key."""
        ...

    def delete(self, review: SiteReview) -> None:
        """Delete it. Nothing for one that is already gone."""
        ...


class ReviewEraser(Protocol):
    """Erases one account's reviews. Each call does nothing when it was already done."""

    def reviews_of(self, account: str) -> Sequence[str]:
        """The key of every review the account has, however many."""
        ...

    def mark_removed(self, account: str, *, until: datetime) -> None:
        """Erase the record of when the account was asked, and refuse it an asking or a review until then."""
        ...

    def erase(self, account: str, key: str) -> None:
        """Delete the review, and only then what finds it."""
        ...
