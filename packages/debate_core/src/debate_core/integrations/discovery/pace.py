"""A provider's own pace, for any adapter that needs one, and how the wrapper hears of it (v1-e07-t10).

Some providers limit how fast they may be asked, and a federated search sends every query at once,
so an adapter for such a provider queues its own requests: Crossref since v1-e07-t03, Semantic
Scholar next (v1-e07-t04). :class:`Pacer` is that queue, shared by every adapter that configures
one with its own :class:`Pace`, read from its own settings or constants.

**The pace.** `requests` per `interval_seconds`, with `burst` of them allowed back to back and no
more than `concurrency` in flight. Exactly: no more than `burst` calls start in any window of
`burst × interval_seconds / requests` seconds. With the default burst of one, starts are evenly
spaced, `interval_seconds / requests` apart, which is Crossref's pace. `burst` divides `requests`,
so no window of `interval_seconds` ever holds more than `requests` starts. The pace is read again on
every look, so :meth:`Pacer.retune` (Crossref tightening itself to the limits an answer advertises)
applies to every call still waiting. A pace may also let its second call go only when the one open has had
no answer for `overlap_after_seconds` (v1-e43-t12): a quick source is then asked one at a time, and one
slow answer does not hold the rest back.

**The turn.** Calls are released first come, first served. Each call says how long after it arrived
it is still worth sending (`within`, read again on every look, since Crossref's moves as answers
arrive). A call whose turn has not come by then is not sent at all: the adapter answers it "not
asked". Waiting in line holds no slot, so a call cancelled while it waits gives up only its turn;
a released call holds its slot until its `async with` block ends, however it ends. The :class:`Turn` then
says how many other calls were open when it was released, and how long after the last one that was, for an
adapter to say what a refused request was sent beside.

**A call asked a second time** (v1-e43-t12) joins the line at its end like any other, and is worth sending
only as long as the first time. The wrapper says when it was first asked with :func:`arrived_at`.

**The wrapper hears of it.** For every call it makes,
:class:`~debate_core.integrations.discovery.resilience.ResilientProvider` installs a
:class:`PaceListener` with :func:`listening`, a context variable, so no port changes and an adapter
that does not pace is untouched. The pacer tells that listener when the call starts waiting and how
its wait ended (:class:`TurnOutcome`). The wrapper then counts the time queued neither towards the
call's timeout nor towards its latency, and a call its pace answered "not asked" as neither a
failure nor a latency sample.

**The listener's last word** (v1-e07-t22). A call can wait seconds for its turn, and much can change
meanwhile: on 2026-11-11 Semantic Scholar answered the first of eight queued queries 429, the
breaker opened after the third, and the queries behind them were sent anyway, because each had
passed the breaker and the rate-limit hold when it joined the queue. So when a call's turn comes,
before the pacer records its start or gives it a slot, it asks the listener
(:meth:`PaceListener.turn_came`). A listener that raises refuses the call: the pacer records nothing,
so the next call in line gets its look at once, tells the listener the wait ended
:attr:`TurnOutcome.REFUSED`, and raises the listener's exception from the `async with`. The block's
body, the adapter's send, never runs. A turn taken with no listener is never refused.

**A turn deferred** (v1-e08-t32). The listener is told the call's deadline, and may answer with a time
instead: the call is not sent before then. It keeps its place at the head of the line, so no call
behind it is released first, and the pacer asks the listener again at that time, or, when the time is
past the deadline, waits until the deadline and answers it "not asked". The wrapper defers a call
whose turn comes inside a provider's first rate-limit hold, when the hold ends before the deadline,
instead of refusing it. Crossref's and Semantic Scholar's refused queries wait here for their second try
too (v1-e43-t12).

**When a call is too late to send.** An adapter usually wants a call sent only while its answer
could still come back in time. :class:`AnswerTimes` keeps the time each answer
took and gives the **reserve** to keep back for one: the median of the last
:data:`ANSWER_WINDOW` answers, clamped to at least :data:`MIN_RESERVE_SECONDS` and at most half of one
call's timeout, and :data:`DEFAULT_RESERVE_SECONDS` before any answer (:func:`answer_reserve_seconds`).
`within` is then a limit less that reserve, read again on every look. For Crossref and Semantic Scholar
the limit is the whole search's, `providers.search_deadline_seconds` (the PM's ruling of 2026-12-29 on
v1-e43-t12; until then it was one call's timeout, which stopped them asking about 5 seconds into a slow
search of 15). Congress.gov's reports keep to the call's timeout.

Every time is read from the injected
:class:`~debate_core.application.ports.providers.Clock` and every wait is the injected sleep, so a
test drives the pace on virtual time.
"""

from __future__ import annotations

import asyncio
import statistics
from collections import deque
from collections.abc import Awaitable, Callable, Generator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import StrEnum
from types import TracebackType
from typing import Final, Protocol

from debate_core.application.ports.providers import Clock

__all__ = [
    "ANSWER_WINDOW",
    "DEFAULT_RESERVE_SECONDS",
    "MIN_RESERVE_SECONDS",
    "AnswerTimes",
    "Pace",
    "PaceListener",
    "Pacer",
    "Sleep",
    "Turn",
    "TurnOutcome",
    "answer_reserve_seconds",
    "arrived_at",
    "listening",
]

type Sleep = Callable[[float], Awaitable[None]]
"""How a pacer waits: `asyncio.sleep` in a real run, a test's virtual time in a test."""

DEFAULT_RESERVE_SECONDS: Final = 2.0
"""The reserve for an answer before the provider has answered once in this process."""

MIN_RESERVE_SECONDS: Final = 1.0
"""The least reserve, however fast the provider has answered."""

ANSWER_WINDOW: Final = 50
"""How many of the latest answer times the reserve's median is taken over."""


def answer_reserve_seconds(median_answer_seconds: float | None, timeout_seconds: float) -> float:
    """The time kept back for an answer: the median seen, at least 1 s, at most half the timeout.

    2 seconds before any answer is seen. When half the timeout is under a second, half wins.
    """
    seen = DEFAULT_RESERVE_SECONDS if median_answer_seconds is None else median_answer_seconds
    return min(max(seen, MIN_RESERVE_SECONDS), timeout_seconds / 2)


class AnswerTimes:
    """How long one provider's latest answers took, and the reserve they call for."""

    def __init__(self) -> None:
        self._seconds: deque[float] = deque(maxlen=ANSWER_WINDOW)

    def answered(self, seconds: float) -> None:
        """An answer came back `seconds` after its request was sent."""
        self._seconds.append(max(seconds, 0.0))

    def reserve_seconds(self, timeout_seconds: float) -> float:
        """:func:`answer_reserve_seconds` over the median of the answers kept."""
        median = statistics.median(self._seconds) if self._seconds else None
        return answer_reserve_seconds(median, timeout_seconds)


@dataclass(frozen=True, slots=True)
class Pace:
    """How fast one provider may be asked: `requests` per `interval_seconds`, `burst` back to back."""

    requests: int
    """Starts allowed per `interval_seconds`."""

    interval_seconds: float
    """The window `requests` is counted over."""

    burst: int = 1
    """Starts allowed back to back; one spreads them evenly. Divides `requests`."""

    concurrency: int | None = None
    """Calls allowed in flight at once; `None` for no limit beyond the rate."""

    overlap_after_seconds: float | None = None
    """How long the call last sent must have been open before another goes beside it; `None` for no wait."""

    def __post_init__(self) -> None:
        if self.requests < 1:
            raise ValueError(f"requests must be at least 1, got {self.requests}")
        if self.interval_seconds <= 0:
            raise ValueError(f"interval_seconds must be positive, got {self.interval_seconds}")
        if self.burst < 1 or self.requests % self.burst != 0:
            raise ValueError(
                f"burst must be at least 1 and divide requests, got {self.burst} of {self.requests}"
            )
        if self.concurrency is not None and self.concurrency < 1:
            raise ValueError(f"concurrency must be at least 1, got {self.concurrency}")
        if self.overlap_after_seconds is not None and self.overlap_after_seconds <= 0:
            raise ValueError(f"overlap_after_seconds must be positive, got {self.overlap_after_seconds}")

    @property
    def spacing(self) -> timedelta:
        """The time one start uses up: `interval_seconds / requests`."""
        return timedelta(seconds=self.interval_seconds / self.requests)


class TurnOutcome(StrEnum):
    """How a call's wait for its turn ended."""

    RELEASED = "released"
    """Its turn came: it may be sent now."""

    NOT_ASKED = "not_asked"
    """Its turn would have come too late, so it is never sent."""

    CANCELLED = "cancelled"
    """It was cancelled while it waited."""

    REFUSED = "refused"
    """Its turn came, and its listener refused it: it is never sent."""


class PaceListener(Protocol):
    """What a pacer tells the code that made a call (the wrapper) about that call's wait."""

    def waiting(self) -> None:
        """The call joined its pace's queue."""
        ...

    def waited(self, outcome: TurnOutcome) -> None:
        """The call left the queue, and how."""
        ...

    def turn_came(self, deadline: datetime) -> datetime | None:
        """The call's turn has come and it is about to be released: raise to refuse it, or defer it.

        `deadline` is when the call stops being worth sending. Whatever this raises is raised from the
        turn's `async with`, and nothing is sent. A time returned defers the call to then: it keeps its
        place in line and is asked again then, or, past `deadline`, is not asked (v1-e08-t32). `None`
        releases it.
        """
        ...


_LISTENER: ContextVar[PaceListener | None] = ContextVar("debate_pace_listener", default=None)
_ARRIVED: ContextVar[datetime | None] = ContextVar("debate_pace_arrived", default=None)


@contextmanager
def listening(listener: PaceListener) -> Generator[None]:
    """Every pace turn taken inside this block, in this task or one it starts, reports to `listener`."""
    token = _LISTENER.set(listener)
    try:
        yield
    finally:
        _LISTENER.reset(token)


@contextmanager
def arrived_at(moment: datetime) -> Generator[None]:
    """Every pace turn taken inside this block is worth sending for as long as if it had arrived at `moment`.

    Its place in line is still the one it takes now.
    """
    token = _ARRIVED.set(moment)
    try:
        yield
    finally:
        _ARRIVED.reset(token)


@dataclass(frozen=True, slots=True, eq=False)
class _Start:
    """One released call: when it started, and what it started beside."""

    at: datetime
    others_open: int
    seconds_since_last: float | None


class Pacer:
    """Releases calls first come, first served, at a :class:`Pace`, or tells one it was too late.

    One per adapter, so one per process in the CLI.
    """

    def __init__(self, pace: Pace, *, clock: Clock, sleep: Sleep = asyncio.sleep) -> None:
        self._pace = pace
        self._clock = clock
        self._sleep = sleep
        self._line = asyncio.Lock()
        self._open: list[_Start] = []
        self._released = asyncio.Event()
        self._starts: deque[datetime] = deque()
        self._history = pace.burst

    @property
    def pace(self) -> Pace:
        """The pace kept now."""
        return self._pace

    def retune(self, pace: Pace) -> None:
        """Keep `pace` from now on, for every call still waiting too."""
        self._pace = pace
        self._history = max(self._history, pace.burst)

    def turn(self, *, within: float | Callable[[], float]) -> Turn:
        """This call's turn: `async with pacer.turn(within=...) as sent:`, `sent` False when too late.

        `within` is how many seconds after the call arrived it may still be sent, or a function
        giving that, read on every look.
        """
        return Turn(lambda listener: self._wait(within, listener), self._finish)

    async def _wait(
        self, within: float | Callable[[], float], listener: PaceListener | None
    ) -> _Start | None:
        arrived = _ARRIVED.get() or self._clock.now()
        async with self._line:
            while True:
                now = self._clock.now()
                seconds = within() if callable(within) else within
                deadline = arrived + timedelta(seconds=seconds)
                if now >= deadline:
                    return None
                ready_at = self._ready_at(now)
                free_at = self._free_at(now)
                free = free_at is not None and now >= free_at
                if free and now >= ready_at:
                    not_before = None if listener is None else _ask(listener, deadline)
                    if not_before is not None and not_before > now:
                        await self._sleep((min(not_before, deadline) - now).total_seconds())
                        continue
                    return self._start(now)
                if free:
                    await self._sleep((min(ready_at, deadline) - now).total_seconds())
                else:
                    until = deadline if free_at is None else min(free_at, deadline)
                    await self._until_released_or((until - now).total_seconds())

    def _ready_at(self, now: datetime) -> datetime:
        """When the next call may start: `burst` starts ago plus `burst` spacings, or now."""
        burst = self._pace.burst
        if len(self._starts) < burst:
            return now
        return self._starts[-burst] + self._pace.spacing * burst

    def _free_at(self, now: datetime) -> datetime | None:
        """When a place for another call is free by time alone: now, once the call last sent has been open
        `overlap_after_seconds`, or `None` until an open call ends."""
        concurrency, overlap = self._pace.concurrency, self._pace.overlap_after_seconds
        if not self._open or concurrency is None:
            return now
        if len(self._open) >= concurrency:
            return None
        return now if overlap is None else self._open[-1].at + timedelta(seconds=overlap)

    def _start(self, now: datetime) -> _Start:
        since_last = (now - self._starts[-1]).total_seconds() if self._starts else None
        start = _Start(at=now, others_open=len(self._open), seconds_since_last=since_last)
        self._open.append(start)
        self._starts.append(now)
        while len(self._starts) > self._history:
            self._starts.popleft()
        return start

    def _finish(self, start: _Start) -> None:
        self._open.remove(start)
        released, self._released = self._released, asyncio.Event()
        released.set()

    async def _until_released_or(self, seconds: float) -> None:
        waiting = (
            asyncio.ensure_future(self._released.wait()),
            asyncio.ensure_future(self._sleep(seconds)),
        )
        try:
            await asyncio.wait(waiting, return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in waiting:
                task.cancel()


class _Refused(Exception):
    """A listener refused a call at its turn; carries what it raised, for :class:`Turn` to raise."""

    def __init__(self, refusal: Exception) -> None:
        super().__init__(str(refusal))
        self.refusal = refusal


def _ask(listener: PaceListener, deadline: datetime) -> datetime | None:
    """The listener's last word on a call whose turn has come: :class:`_Refused` if it refuses, the time
    it defers the call to, or `None`."""
    try:
        return listener.turn_came(deadline)
    except Exception as refusal:
        raise _Refused(refusal) from None


class Turn:
    """One call's turn on a :class:`Pacer`, as an async context manager that yields whether to send it."""

    def __init__(
        self,
        wait: Callable[[PaceListener | None], Awaitable[_Start | None]],
        finish: Callable[[_Start], None],
    ) -> None:
        self._wait = wait
        self._finish = finish
        self._start: _Start | None = None
        self.others_open = 0
        """How many of the pacer's other calls were open when this one was released."""
        self.seconds_since_last: float | None = None
        """How long after the call before it this one was released; `None` when it was the first."""

    async def __aenter__(self) -> bool:
        listener = _LISTENER.get()
        if listener is not None:
            listener.waiting()
        try:
            start = await self._wait(listener)
        except _Refused as refused:
            if listener is not None:
                listener.waited(TurnOutcome.REFUSED)
            raise refused.refusal from None
        except BaseException:
            if listener is not None:
                listener.waited(TurnOutcome.CANCELLED)
            raise
        if start is not None:
            self._start = start
            self.others_open, self.seconds_since_last = start.others_open, start.seconds_since_last
        if listener is not None:
            listener.waited(TurnOutcome.NOT_ASKED if start is None else TurnOutcome.RELEASED)
        return start is not None

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        if self._start is not None:
            start, self._start = self._start, None
            self._finish(start)
