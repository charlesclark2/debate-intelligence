"""A debater's review is taken, and a coach reads and deletes them (`v1-e42-t32`).

**Who.** Only a debater is asked and only a debater sends: the site keeps a coach from both. Only a coach
reads or deletes. The site's gate keeps everyone else from the coach's pages, and an audit record can't be
built for anyone else either.

**Recorded first, as the coach's other pages are.** Opening the list and deleting one each write a record
before anything is sent or changed, and one that can't be written stops it. A record names the coach's account
and, for one review, its random id: never whose it is, what was answered or a word of it. An asking, a review
that is sent and a "Not now" are not recorded.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from debate_core.application.errors import StoreError
from debate_core.application.ports.reviews import ReviewsForTheCoach, ReviewTaker
from debate_core.application.ports.tub import AuditSink
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.audit import AuditAction, AuditRecord
from debate_core.application.tub.feature_requests import is_request_key, plain_words, request_key
from debate_core.application.tub.identity import Role
from debate_core.application.tub.reviews import (
    LONGEST_REVIEW,
    REVIEWS_A_PAGE,
    Helped,
    ReviewNotAccepted,
    SiteReview,
    is_asking,
)
from debate_core.application.tub.sessions import Session

__all__ = ["CoachsReviews", "ReviewAnswering", "ReviewList"]

logger = logging.getLogger(__name__)


class ReviewAnswering:
    """Takes what a debater does with the box."""

    def __init__(self, *, store: ReviewTaker, clock: Callable[[], datetime]) -> None:
        self._store = store
        self._clock = clock

    def send(self, session: Session, *, asking: str, helped: str, typed: str = "") -> None:
        """Keep the review. Raises :class:`~debate_core.application.tub.reviews.ReviewNotAccepted` for no
        answer, too many words, or an asking that isn't the account's last."""
        now, words = self._clock(), plain_words(typed)
        if helped not in set(Helped) or len(words) > LONGEST_REVIEW or not is_asking(asking):
            raise ReviewNotAccepted
        review = SiteReview(
            key=request_key(now, asking),
            sent_at=now,
            account=session.subject,
            username=session.username,
            helped=Helped(helped),
            words=words,
        )
        if not self._store.send(review):
            raise ReviewNotAccepted

    def not_now(self, session: Session, *, asking: str) -> None:
        """Ask again in 30 days from now. An id that no box has changes nothing."""
        if is_asking(asking):
            self._store.not_now(session.subject, asking, at=self._clock())


@dataclass(frozen=True, slots=True)
class ReviewList:
    """One page of the coach's list."""

    reviews: tuple[SiteReview, ...] = field(repr=False)
    older: str | None
    """The key that the page of older ones starts before; None when there are none."""


class CoachsReviews:
    """Gives a coach the reviews, and records each opening and each delete."""

    def __init__(self, *, store: ReviewsForTheCoach, audit: AuditSink, clock: Callable[[], datetime]) -> None:
        self._store = store
        self._audit = audit
        self._clock = clock

    def page(self, *, subject: str, role: Role, before: str | None = None) -> ReviewList:
        """The newest, or those from before the key `before`. One past its year is never among them."""
        now = self._clock()
        found = self._store.newest(REVIEWS_A_PAGE + 1, before=before)
        kept = tuple(one for one in found if now < one.ends)
        shown = kept[:REVIEWS_A_PAGE]
        self._record(AuditAction.REVIEWS_VIEWED, subject, role, now)
        return ReviewList(shown, older=shown[-1].key if len(kept) > len(shown) else None)

    def delete(self, key: str, *, subject: str, role: Role) -> bool:
        """Delete one, for good. False, with nothing recorded, when there is none with that key."""
        review, now = self._store.review(key) if is_request_key(key) else None, self._clock()
        if review is None or now >= review.ends:
            return False
        self._record(AuditAction.REVIEW_DELETED, subject, role, now, review.key.rpartition("-")[2])
        self._store.delete(review)
        return True

    def _record(
        self, action: AuditAction, subject: str, role: Role, now: datetime, review: str | None = None
    ) -> None:
        record = AuditRecord(time=now, action=action, actor_role=role, actor_subject=subject, review=review)
        try:
            self._audit.record(record)
        except StoreError as problem:
            logger.warning("tub audit: a %s record was not written, so nothing was done", action.value)
            raise AccessNotRecorded(action) from problem
