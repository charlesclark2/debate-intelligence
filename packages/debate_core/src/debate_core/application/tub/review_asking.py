"""Decides whether a page asks a debater to review the site, and never holds the page up (`v1-e42-t32`).

**The server decides.** What it goes by is in the table, and not in the browser, so a new browser or a new
session changes nothing. The asking is recorded in the write that decides it, before the page goes out. So two
pages at once can't both ask, and a box that was on one page is not on the next: a debater who passes it over
waits the 30 days too.

**A page waits for the answer, and only so long:** at most
:data:`~debate_core.application.tub.usage_counting.PAGE_WAIT` for all of it, as it does for a count. Then it
goes out without the box. After one look that failed or was slow, this copy of the function asks nobody for
:data:`~debate_core.application.tub.usage_counting.PAUSE` seconds, so that a table that is down costs one
wait and not one on every page.

**When it is not sure, it doesn't ask.** A page that has stopped waiting asks nobody any more. If the record
was on its way at that moment, the debater is asked again after 30 days, without having seen the box. That is
the better of the two mistakes.

Most pages look nothing up: this copy remembers until when each debater isn't asked again. The log gets a line
that nobody was asked and why, and never whose page it was.
"""

from __future__ import annotations

import logging
import secrets
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from debate_core.application.budget import budget_day
from debate_core.application.ports.reviews import ReviewAsker
from debate_core.application.ports.tub_usage import DaysOfUse
from debate_core.application.tub.identity import Role
from debate_core.application.tub.reviews import ASKED_AGAIN_AFTER, DAYS_LOOKED_AT, DAYS_OF_USE_FIRST
from debate_core.application.tub.sessions import Session
from debate_core.application.tub.usage_counting import PAGE_WAIT, PAUSE

__all__ = ["ReviewAsking"]

logger = logging.getLogger(__name__)


class ReviewAsking:
    """Asks for one copy of the function."""

    def __init__(
        self,
        *,
        store: ReviewAsker,
        days: DaysOfUse,
        clock: Callable[[], datetime],
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._store = store
        self._days = days
        self._clock = clock
        self._monotonic = monotonic
        self._thread = ThreadPoolExecutor(1, thread_name_prefix="tub-review")
        self._paused_until = float("-inf")
        self._not_before: dict[str, datetime] = {}
        """Each account's next time, which only ever moves on."""

    def asks(self, session: Session) -> str | None:
        """The id of an asking that is now recorded, for the page to show the box with; None for no box."""
        account, now = session.subject, self._clock()
        if (
            session.role is not Role.STUDENT
            or now < self._not_before.get(account, now)
            or self._monotonic() < self._paused_until
        ):
            return None
        page_is_gone = threading.Event()
        look = self._thread.submit(self._look, account, now, page_is_gone)
        try:
            return look.result(timeout=PAGE_WAIT)
        except TimeoutError:
            page_is_gone.set()
            look.cancel()
            why = "it was slow"
        except Exception as problem:
            why = type(problem).__name__
        self._paused_until = self._monotonic() + PAUSE
        logger.warning("nobody was asked for a review (%s): nobody is for %d seconds", why, PAUSE)
        return None

    def _look(self, account: str, now: datetime, page_is_gone: threading.Event) -> str | None:
        asked_at = self._store.last_asked(account)
        if asked_at is not None and now < asked_at + ASKED_AGAIN_AFTER:
            self._not_before[account] = asked_at + ASKED_AGAIN_AFTER
            return None
        if asked_at is None:
            since = budget_day(now) - timedelta(days=DAYS_LOOKED_AT - 1)
            if self._days.days_used(account, since=since) < DAYS_OF_USE_FIRST:
                return None
        if page_is_gone.is_set():
            return None
        asking = secrets.token_hex(16)
        if not self._store.ask(account, asking, at=now):
            return None
        self._not_before[account] = now + ASKED_AGAIN_AFTER
        return asking
