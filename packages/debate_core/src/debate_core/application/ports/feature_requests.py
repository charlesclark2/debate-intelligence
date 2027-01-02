"""Where debaters' feature requests are kept (`v1-e42-t31`): a port for each of those who use them.

A debater's page sends and can read nothing. The coach's pages read and act. `tub users remove` finds an
account's requests and erases them, and never reads one.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, datetime
from typing import Protocol

from debate_core.application.tub.feature_requests import FeatureRequest, RequestSent

__all__ = ["RequestEraser", "RequestSender", "RequestsForTheCoach"]


class RequestSender(Protocol):
    def send(self, request: FeatureRequest, *, day: date, most: int) -> RequestSent:
        """Keep the request and count it toward the account's `day`, together or not at all.

        A request with an id that the day already has is not kept again. An account that has sent `most`
        that day, or that was removed, sends none."""
        ...


class RequestsForTheCoach(Protocol):
    def newest(self, limit: int, *, before: str | None = None) -> Sequence[FeatureRequest]:
        """At most `limit` requests, newest first, from before the one with the key `before`."""
        ...

    def request(self, key: str) -> FeatureRequest | None:
        """The one with this key."""
        ...

    def mark_done(self, key: str) -> None:
        """Mark it as done. Nothing for one that is gone: it never comes back."""
        ...

    def delete(self, request: FeatureRequest) -> None:
        """Delete it. Nothing for one that is already gone."""
        ...


class RequestEraser(Protocol):
    """Erases one account's requests. Each call does nothing when it was already done."""

    def requests_of(self, account: str) -> Sequence[str]:
        """The key of every request the account has, however many."""
        ...

    def mark_removed(self, account: str, days: Sequence[date], *, until: datetime) -> None:
        """Refuse the account any request on `days`, until `until`."""
        ...

    def erase(self, account: str, key: str) -> None:
        """Delete the request, and only then what finds it."""
        ...
