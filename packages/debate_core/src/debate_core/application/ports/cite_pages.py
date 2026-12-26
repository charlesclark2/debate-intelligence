"""Pages read only for a cite: one that states a source's cite when the source does not (v1-e09-t41), and
the page a source links to as its author's (v1-e09-t42).

An arXiv paper's HTML or PDF copy names no author or date a rule can trust, and its abstract page does.
:class:`~debate_core.application.citation_service.CitationService` reads that page through
:class:`CitePages`: a copy saved on this machine first, and a request only when there is none. So citing a
snapshot again, `cut --from-paste` and an evaluation make no request.

The page is kept beside the snapshot, never in it: a snapshot stays the bytes its publisher sent. Nothing
is quoted from it.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol, runtime_checkable

__all__ = ["CitePage", "CitePageUnavailable", "CitePages"]


@dataclass(frozen=True, slots=True)
class CitePage:
    """One page as its site sent it, and when."""

    url: str
    """The address asked for."""
    content_type: str | None
    retrieved_at: datetime
    body: bytes
    final_url: str | None = None
    """The address that answered, after any redirect; None for a copy saved before it was recorded."""

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.body).hexdigest()


class CitePageUnavailable(Exception):
    """The page could not be fetched; `reason` says why, for a person, and names no more than the host."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason)


@runtime_checkable
class CitePages(Protocol):
    """Saved cite pages, and the fetcher for one that is not saved."""

    def saved(self, url: str) -> CitePage | None:
        """The saved copy of `url`, or None. An unreadable copy counts as none. Never fetches."""
        ...

    async def fetch(self, url: str, *, once: bool = False) -> CitePage:
        """Request `url` under the rules every article fetch follows. Saves nothing. With `once`, a page
        that fails is not asked for again.

        Raises :class:`CitePageUnavailable` for a refusal, a failure, an error answer or an empty page.
        """
        ...

    def keep(self, page: CitePage) -> None:
        """Save `page`, once its reader has found it to be the page it wanted."""
        ...
