"""Counts what a debater does, and never holds them up (`v1-e42-t30`).

A coach's own use is not counted, so it is in no debater's row and in no total.

**Each count is written before the page goes out,** because Lambda may freeze the function once it has
answered, and a write left running then may be lost. So the page waits, and only so long: at most
:data:`PAGE_WAIT` for all of its counts together, or :data:`SIGN_IN_WAIT` for a sign-in, which is often the
first thing a new copy of the function does and so may have a connection to open (the PM's ruling of
2026-12-30). Then it goes out without them.

**A write that is given up on is left alone.** It may still land. It is never sent again, which could count
twice, and whatever becomes of it reaches no page: its thread keeps every error.

**They can't pile up.** There are :data:`MOST_AT_ONCE` threads, and a count that finds them all busy is
dropped at once, with nothing queued. The store's own limits end each write within seconds.

**After an error, or two slow writes in a row, nothing is counted for a minute,** so that a table that is
down costs each debater one wait and not one on every page. One slow write alone changes nothing.

**The debater's day is written first,** and the team's month only when the day took the count. So a count past
its limit and a session of a removed account raise neither. When the second write is lost, the month is one
count lower than the days: the two can differ by a few.

The log gets a line that a count was not written, and never whose, of what, or how many. It also gets how long
the connection and the first two writes of each copy of the function took, a cold and a warm one: the
runbook's check of the limits reads those (`docs/runbooks/cut-worker.md`).
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime
from typing import Final

from debate_core.application.budget import budget_day
from debate_core.application.ports.tub_usage import UsageCounter
from debate_core.application.tub.identity import Role
from debate_core.application.tub.sessions import Session
from debate_core.application.tub.usage import CART_COUNTS_A_DAY, UsageCount

__all__ = ["MOST_AT_ONCE", "PAGE_WAIT", "PAUSE", "SIGN_IN_WAIT", "UsageCounting"]

logger = logging.getLogger(__name__)

PAGE_WAIT: Final = 0.25
SIGN_IN_WAIT: Final = 1.0
PAUSE: Final = 60.0
"""Seconds, as the two waits are."""

MOST_AT_ONCE: Final = 4

_SLOW_IN_A_ROW: Final = 2


class UsageCounting:
    """Counts for one copy of the function."""

    def __init__(
        self,
        *,
        store: UsageCounter,
        clock: Callable[[], datetime],
        monotonic: Callable[[], float] = time.monotonic,
    ) -> None:
        self._store = store
        self._clock = clock
        self._monotonic = monotonic
        self._threads = ThreadPoolExecutor(MOST_AT_ONCE, thread_name_prefix="tub-usage")
        self._free = threading.BoundedSemaphore(MOST_AT_ONCE)
        self._lock = threading.Lock()
        self._slow_in_a_row = 0
        self._paused_until = float("-inf")
        self._untimed = iter(("first", "second"))

    def connect(self) -> None:
        """Open the store's connection on a thread of its own, and wait for nothing. A failure is left for the
        first count to meet."""

        def connect() -> None:
            started = self._monotonic()
            self._store.connect()
            logger.info("the connection for the counts of use took %d ms", self._since(started))

        self._start(connect)

    def signed_in(self, session: Session) -> None:
        """Count a sign-in, and keep the username and the day."""
        self._count(session, UsageCount.SIGN_INS, 1, wait=SIGN_IN_WAIT, username=session.username)

    def count(self, session: Session, what: UsageCount, by: int = 1) -> None:
        """Add `by` to one of the session's counts."""
        self._count(session, what, by, wait=PAGE_WAIT)

    def _count(
        self, session: Session, what: UsageCount, by: int, *, wait: float, username: str | None = None
    ) -> None:
        if session.role is Role.COACH or self._monotonic() < self._paused_until:
            return
        account, day = session.subject, budget_day(self._clock())
        most = CART_COUNTS_A_DAY if what is UsageCount.ADDED_TO_CART else None

        def write() -> None:
            began = self._monotonic()
            if self._store.count_day(account, day, what, by, most=most):
                if username is not None:
                    self._store.signed_in(account, username, day)
                self._store.count_month(day, what, by)
            if which := next(self._untimed, None):
                logger.info("the %s write of the counts of use took %d ms", which, self._since(began))

        started = self._start(write)
        if started is None:
            logger.warning("a usage count was not written: earlier ones are not over yet")
            return
        try:
            problem = started.result(timeout=wait)
        except TimeoutError:
            self._was_slow()
            return
        if problem is None:
            self._slow_in_a_row = 0
        else:
            self._pause(type(problem).__name__)

    def _since(self, started: float) -> float:
        return (self._monotonic() - started) * 1000

    def _start(self, write: Callable[[], None]) -> Future[Exception | None] | None:
        """Make `write` on another thread, whose result is what went wrong; None when no thread is free."""
        if not self._free.acquire(blocking=False):
            return None
        return self._threads.submit(self._made, write)

    def _made(self, write: Callable[[], None]) -> Exception | None:
        try:
            write()
        except Exception as problem:
            return problem
        finally:
            self._free.release()
        return None

    def _was_slow(self) -> None:
        with self._lock:
            self._slow_in_a_row += 1
            again = self._slow_in_a_row >= _SLOW_IN_A_ROW
        if again:
            self._pause("two in a row were slow")
        else:
            logger.warning("a usage count was not waited for: it was slow, and may still be written")

    def _pause(self, why: str) -> None:
        with self._lock:
            self._slow_in_a_row = 0
            self._paused_until = self._monotonic() + PAUSE
        logger.warning("a usage count was not written (%s): none is for %d seconds", why, PAUSE)
