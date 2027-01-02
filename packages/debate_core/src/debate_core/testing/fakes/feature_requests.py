"""Debaters' feature requests in a dictionary (`v1-e42-t31`), held to
:class:`~debate_core.testing.contracts.feature_requests.FeatureRequestsContract` as the DynamoDB ones are.

Each operation can be told to fail.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from datetime import date, datetime

from debate_core.application.errors import StoreUnavailable
from debate_core.application.tub.feature_requests import FeatureRequest, RequestSent

__all__ = ["InMemoryFeatureRequests"]


class InMemoryFeatureRequests:
    """The three kinds of item, and which calls were made."""

    def __init__(self) -> None:
        self.kept: dict[str, FeatureRequest] = {}
        self.finders: set[tuple[str, str]] = set()
        """An account and a request's key."""
        self.sent: dict[tuple[str, date], set[str]] = {}
        self.marks: dict[tuple[str, date], datetime] = {}
        """A removed account's days, each until when."""
        self.calls: list[str] = []
        self.failing: set[str] = set()

    def _called(self, operation: str) -> None:
        self.calls.append(operation)
        if operation in self.failing:
            raise StoreUnavailable(operation, type(self).__name__, "told to fail")

    def send(self, request: FeatureRequest, *, day: date, most: int) -> RequestSent:
        self._called("send")
        identity, today = request.key.rpartition("-")[2], (request.account, day)
        if today in self.marks:
            return RequestSent.ACCOUNT_REMOVED
        sent = self.sent.setdefault(today, set())
        if identity in sent:
            return RequestSent.SENT
        if len(sent) >= most:
            return RequestSent.NO_MORE_TODAY
        sent.add(identity)
        self.kept[request.key] = request
        self.finders.add((request.account, request.key))
        return RequestSent.SENT

    def newest(self, limit: int, *, before: str | None = None) -> tuple[FeatureRequest, ...]:
        self._called("newest")
        keys = sorted((key for key in self.kept if before is None or key < before), reverse=True)
        return tuple(self.kept[key] for key in keys[:limit])

    def request(self, key: str) -> FeatureRequest | None:
        self._called("request")
        return self.kept.get(key)

    def mark_done(self, key: str) -> None:
        self._called("mark_done")
        if key in self.kept:
            self.kept[key] = replace(self.kept[key], is_done=True)

    def delete(self, request: FeatureRequest) -> None:
        self._called("delete")
        self.kept.pop(request.key, None)
        self.finders.discard((request.account, request.key))

    def requests_of(self, account: str) -> tuple[str, ...]:
        self._called("requests_of")
        return tuple(sorted(key for whose, key in self.finders if whose == account))

    def mark_removed(self, account: str, days: Sequence[date], *, until: datetime) -> None:
        self._called("mark_removed")
        for day in days:
            self.sent.pop((account, day), None)
            self.marks[account, day] = until

    def erase(self, account: str, key: str) -> None:
        self._called("erase")
        self.kept.pop(key, None)
        self.finders.discard((account, key))
