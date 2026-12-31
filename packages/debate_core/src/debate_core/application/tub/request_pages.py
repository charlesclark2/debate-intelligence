"""A debater sends a feature request, and a coach reads, marks and deletes them (`v1-e42-t31`).

**Who.** Only a debater sends: a coach would be writing to themselves. Only a coach reads or acts. The site's
gate keeps everyone else from the coach's pages, and an audit record can't be built for anyone else either.

**Recorded first, as the coach's other pages are.** Opening the list, marking and deleting each write a record
before anything is sent or changed, and one that can't be written stops it. A record names the coach's account
and, for one request, its random id: never whose it is or a word of it. A send is not recorded: the request
itself says who sent it and when.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from debate_core.application.budget import budget_day
from debate_core.application.errors import StoreError
from debate_core.application.ports.feature_requests import RequestSender, RequestsForTheCoach
from debate_core.application.ports.tub import AuditSink
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.audit import AuditAction, AuditRecord
from debate_core.application.tub.feature_requests import (
    REQUESTS_A_DAY,
    REQUESTS_A_PAGE,
    FeatureRequest,
    RequestSent,
    checked_words,
    is_request_key,
    request_id,
    request_key,
)
from debate_core.application.tub.identity import Role
from debate_core.application.tub.sessions import Session

__all__ = ["CoachsRequests", "RequestList", "RequestSending"]

logger = logging.getLogger(__name__)


class RequestSending:
    """Sends a debater's requests."""

    def __init__(self, *, store: RequestSender, clock: Callable[[], datetime]) -> None:
        self._store = store
        self._clock = clock

    def send(self, session: Session, *, form_token: str, typed: str) -> RequestSent:
        """Keep what the debater typed. Raises
        :class:`~debate_core.application.tub.feature_requests.RequestNotAccepted` for nothing, too much, or a
        form that is not the page's."""
        now, words = self._clock(), checked_words(typed)
        request = FeatureRequest(
            key=request_key(now, request_id(session.subject, form_token, words)),
            sent_at=now,
            account=session.subject,
            username=session.username,
            words=words,
        )
        return self._store.send(request, day=budget_day(now), most=REQUESTS_A_DAY)


@dataclass(frozen=True, slots=True)
class RequestList:
    """One page of the coach's list."""

    requests: tuple[FeatureRequest, ...] = field(repr=False)
    older: str | None
    """The key that the page of older ones starts before; None when there are none."""


class CoachsRequests:
    """Gives a coach the requests, and records each opening and each change."""

    def __init__(
        self, *, store: RequestsForTheCoach, audit: AuditSink, clock: Callable[[], datetime]
    ) -> None:
        self._store = store
        self._audit = audit
        self._clock = clock

    def page(self, *, subject: str, role: Role, before: str | None = None) -> RequestList:
        """The newest, or those from before the key `before`. One past its year is never among them."""
        now = self._clock()
        found = self._store.newest(REQUESTS_A_PAGE + 1, before=before)
        kept = tuple(one for one in found if now < one.ends)
        shown = kept[:REQUESTS_A_PAGE]
        self._record(AuditAction.FEATURE_REQUESTS_VIEWED, subject, role, now)
        return RequestList(shown, older=shown[-1].key if len(kept) > len(shown) else None)

    def mark_done(self, key: str, *, subject: str, role: Role) -> bool:
        """Mark one as done. False, with nothing recorded or changed, when there is none with that key."""
        request = self._find(key)
        if request is None:
            return False
        self._record(AuditAction.FEATURE_REQUEST_MARKED_DONE, subject, role, self._clock(), request)
        self._store.mark_done(key)
        return True

    def delete(self, key: str, *, subject: str, role: Role) -> bool:
        """Delete one, for good. False, with nothing recorded, when there is none with that key."""
        request = self._find(key)
        if request is None:
            return False
        self._record(AuditAction.FEATURE_REQUEST_DELETED, subject, role, self._clock(), request)
        self._store.delete(request)
        return True

    def _find(self, key: str) -> FeatureRequest | None:
        request = self._store.request(key) if is_request_key(key) else None
        return request if request is not None and self._clock() < request.ends else None

    def _record(
        self,
        action: AuditAction,
        subject: str,
        role: Role,
        now: datetime,
        request: FeatureRequest | None = None,
    ) -> None:
        record = AuditRecord(
            time=now,
            action=action,
            actor_role=role,
            actor_subject=subject,
            feature_request=request.key.rpartition("-")[2] if request is not None else None,
        )
        try:
            self._audit.record(record)
        except StoreError as problem:
            logger.warning("tub audit: a %s record was not written, so nothing was done", action.value)
            raise AccessNotRecorded(action) from problem
