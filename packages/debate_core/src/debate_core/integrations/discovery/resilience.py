"""Timeouts, a circuit breaker and a health record, the same for every discovery provider.

A federated search asks several providers at once and must not be held hostage by one of them
(architecture proposal §15). :class:`ResilientProvider` wraps an adapter and is itself a
:class:`~debate_core.application.ports.providers.SearchProvider`, so the code that fans a query out
(E08) never knows the difference. For every call it:

* **gives the adapter a fixed time** (:attr:`ResiliencePolicy.timeout_seconds`) and cancels it when
  the time is up, raising :class:`~debate_core.application.errors.ProviderTimedOut`;
* **counts consecutive failures** in a :class:`CircuitBreaker`. After
  :attr:`ResiliencePolicy.failure_threshold` of them the breaker opens and calls are refused with
  :class:`~debate_core.application.errors.ProviderCircuitOpen`, without reaching the provider, for
  :attr:`ResiliencePolicy.cooldown_seconds`. Then it half-opens: exactly one call goes through as a
  probe, and its outcome closes the breaker or opens it for another cool-down;
* **backs off after a rate limit** (v1-e07-t22). When the adapter reports
  :class:`~debate_core.application.errors.ProviderRateLimited` (a 429), no call reaches the provider
  until a hold has passed: the answer's `Retry-After` seconds when it gave them, and otherwise an
  exponential hold with jitter, :func:`rate_limit_hold_seconds`, that doubles with each 429 in a row
  from :data:`RATE_LIMIT_HOLD_BASE_SECONDS` up to :data:`RATE_LIMIT_HOLD_CAP_SECONDS`. Every 429
  counts towards the doubling, with a `Retry-After` or without; an answer resets it, and any other
  failure, a skip or a "not asked" leaves it as it is. The jitter's fraction comes from the injected
  `random_fraction`. The hold is the wrapper's, so it applies to every adapter it wraps, paced or
  not. A call the hold refuses, at its start or at its turn, is a skip (`skipped_count`), never a
  failure, and does not count as another 429;
* **checks again when a paced call's turn comes** (v1-e07-t22). A call queued on its adapter's pace
  took its breaker permit and passed the hold when it started, which can be seconds before it is
  sent. When its turn comes the pacer asks the wrapper's listener
  (:meth:`~debate_core.integrations.discovery.pace.PaceListener.turn_came`), which checks the hold
  and the breaker again. A call the hold would now refuse, or whose breaker has opened since it
  started, is refused there: the pacer releases nothing and raises the refusal from the adapter's
  `async with` turn, so its body, the send, never runs, and the adapter's `search` passes the
  refusal on unchanged. The wrapper knows the exception it raised at the turn and answers it as it
  answers a call the hold or the breaker refuses at its start: `ProviderRateLimited` or
  `ProviderCircuitOpen`, a skip, the permit released with no verdict, no latency. A call whose
  breaker opened and has half-opened since it started is admitted again, and goes as the probe if no
  probe is out;
* **lets a queued call wait out a first hold** (v1-e08-t32, the PM's ruling Q2 of 2026-12-16). On the
  coach's first find, 2026-12-14, one 429 refused every query still queued for Crossref and Semantic
  Scholar. Now a queued call whose turn comes inside a hold that followed the first 429 in a row, and
  that ends before the call stops being worth sending (its pace's deadline: the timeout less the
  answer reserve), is deferred to the hold's end, keeping its place in line, and then sent. The
  `Retry-After` is honoured. A hold after a second 429 in a row refuses at the turn as before. A call
  asked while a hold is on, not queued, is refused at its start as before;
* **asks a refused query once more, where the adapter says so** (v1-e43-t12, the PM's ruling of
  2026-12-29, which replaces "the 429'd query is never sent again" of 2026-12-16). Only Crossref's and
  Semantic Scholar's adapters do, with a `second_try_within_seconds`: how long after a query was first
  asked it may still be sent. Such an adapter queues on a
  :class:`~debate_core.integrations.discovery.pace.Pacer`. For them alone:

  * a query answered 429 joins its adapter's line again, at the end, for one second try. It is sent once
    the hold has ended, and only as long after the query was first asked as any other call; when the hold
    ends later than that, it does not join the line at all. A second try that is never sent leaves the
    first 429 as the answer; one that is sent and fails leaves its own failure. An answer to one carries
    a note naming the 429 (:func:`~debate_core.application.skipped_queries.second_try_note`). A timeout and
    every other failure are never tried again. A query a hold kept back was never sent, and still has
    both its tries;
  * a 429 counts as another in a row only when its request was sent after the 429 before it came. One to
    a request already open then may lengthen the hold, and never shortens it. An answer clears the count
    only when its request was sent after the last 429;
  * after two in a row, every call asked before the second came is refused, even once the hold has ended:
    the source is left alone for the rest of the search;
* **classifies failures** into the port's error types. An adapter is supposed to translate its own
  library's exceptions; one that leaks something else is reported as
  :class:`~debate_core.application.errors.ProviderUnavailable` naming the exception's type;
* **records health** for the CLI's status footer (:meth:`ResilientProvider.health`);
* **does not hold a provider's own pace against it** (v1-e07-t10). An adapter that queues its
  requests on a :class:`~debate_core.integrations.discovery.pace.Pacer` tells the wrapper, through
  the listener installed for each call, when a call starts waiting and how its wait ended. While a
  call is queued its timeout is suspended, and when its pace releases it the timeout is moved on by
  the time it was queued, so the timeout fails a call only for `timeout_seconds` of time it was not
  queued: a call that was sent and runs slow still times out. The latency recorded is the call's
  time less its queued time, for an answer and a failure alike. A call whose pace never sent it (its
  turn would have come after its deadline, and the adapter answered "not asked") is returned as it
  is but counted apart, in `not_asked_count`: neither a success, a failure nor a latency sample, and
  its breaker permit is released with no verdict, as a cancelled call's is. A call that asks
  several queries at once is queued while any one of them waits for its turn;
* **asks an adapter that answers several queries at once with all of them** (v1-e08-t10):
  :func:`resilient` wraps a :class:`~debate_core.application.ports.providers.MultiQuerySearchProvider`
  in :class:`ResilientMultiQueryProvider`, whose `search_each` is one guarded call for every query
  of a search: one admission by the breaker, one timeout, and one success or failure in the health
  record, however many queries it carries;
* **retries nothing else.** Otherwise one search is at most one call to the adapter. Retrying a
  non-idempotent request could do the provider's work twice; an adapter that retries an idempotent
  `GET` after a transient error does so inside its own call, under the same timeout.

Every message this module records, logs or raises has the configured credentials and contact email
removed first, in an adapter's exception and in each exception it was raised from, and the same
values are filtered out of httpx's and this package's log records
(:mod:`~debate_core.integrations.discovery.redaction`).

The breaker reads time only from the injected
:class:`~debate_core.application.ports.providers.Clock`, so every transition can be driven by hand
in a test with :class:`~debate_core.testing.fakes.clock_and_ids.FixedClock`. The timeout is the event
loop's own, because cancelling a call that is still running is the event loop's job.
"""

from __future__ import annotations

import asyncio
import random
import statistics
from collections import deque
from collections.abc import Awaitable, Callable, Generator, Iterable, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final

from debate_core.application.errors import (
    ProviderCircuitOpen,
    ProviderError,
    ProviderRateLimited,
    ProviderTimedOut,
    ProviderUnavailable,
)
from debate_core.application.ports.providers import Clock, MultiQuerySearchProvider, SearchProvider
from debate_core.application.skipped_queries import RATE_LIMIT_HOLD_REASON, second_try_note
from debate_core.domain.discovery import BreakerState, ProviderHealth, ProviderQuery, ProviderResponse
from debate_core.integrations.discovery.pace import TurnOutcome, arrived_at, listening
from debate_core.integrations.discovery.redaction import logger, protect_logs, redact_exception_chain

__all__ = [
    "RATE_LIMIT_HOLD_BASE_SECONDS",
    "RATE_LIMIT_HOLD_CAP_SECONDS",
    "RATE_LIMIT_HOLD_JITTER",
    "BreakerPermit",
    "CircuitBreaker",
    "ResiliencePolicy",
    "ResilientMultiQueryProvider",
    "ResilientProvider",
    "rate_limit_hold_seconds",
    "resilient",
]

# The backoff's three constants are this platform's choice, made in v1-e07-t22 when the operator
# agreed, in requesting a Semantic Scholar API key on 2026-11-11, to back off exponentially. None of
# them is a limit any provider publishes.

RATE_LIMIT_HOLD_BASE_SECONDS: Final = 2.0
"""The hold after the first 429 in a row that names no `Retry-After`.

Two seconds is at least the spacing of every pace an adapter keeps (two seconds for Semantic Scholar since
v1-e43-t12, one second on Crossref's public pool, a third of one on its polite pool), and it is counted from
the 429, not from the request. The base is kept short because every query of the search waits it out, and
because a search asked a few seconds after one 429 from a busy shared pool should be sent.
"""

RATE_LIMIT_HOLD_CAP_SECONDS: Final = 60.0
"""The longest hold the doubling reaches (the sixth 429 in a row: 2, 4, 8, 16, 32, then 60).

A minute is the breaker's default cool-down (`providers.breaker_cooldown_seconds`), the longest the
platform otherwise benches a provider, and the hold a 429 without `Retry-After` got before this
backoff. It outlasts any one search, so a longer cap would only keep a long-running process off a
provider that has recovered.
"""

RATE_LIMIT_HOLD_JITTER: Final = 0.5
"""The most a hold is lengthened by its random fraction, as a share of the doubled hold.

The hold is the doubled step lengthened by `draw × 0.5` of itself, `draw` in [0, 1), then capped:
never shorter than the step, so the backoff stated here is the least a provider is spared, and
spread by up to half, so two processes refused at the same moment (two students' searches on one
keyless pool) do not come back at the same moment. At the cap there is no spread left: a hold is
never longer than the cap.
"""


def rate_limit_hold_seconds(consecutive: int, draw: float) -> float:
    """The hold after the `consecutive`-th 429 in a row that named no `Retry-After`, for a `draw` in [0, 1).

    `min(cap, step × (1 + draw × jitter))` with `step = base × 2^(consecutive − 1)`. The doublings
    stop counting at 32, past the cap, so a long run of 429s never overflows a float.
    """
    doublings = min(max(consecutive, 1) - 1, 32)
    step = RATE_LIMIT_HOLD_BASE_SECONDS * 2**doublings
    return min(RATE_LIMIT_HOLD_CAP_SECONDS, step * (1 + draw * RATE_LIMIT_HOLD_JITTER))


@dataclass(frozen=True, slots=True)
class ResiliencePolicy:
    """How long a provider is given, and how quickly it is benched.

    Built from :class:`~debate_core.application.settings.ProviderSettings` by the registry; the
    defaults here are the settings' defaults.
    """

    timeout_seconds: float = 10.0
    """How long one call may take before it is cancelled, not counting time queued on its own pace."""

    failure_threshold: int = 3
    """Consecutive failures that open the breaker."""

    cooldown_seconds: float = 60.0
    """How long an open breaker refuses calls before it lets a probe through."""

    latency_window: int = 50
    """How many recent calls the median latency is taken over."""

    def __post_init__(self) -> None:
        if self.timeout_seconds <= 0:
            raise ValueError(f"timeout_seconds must be positive, got {self.timeout_seconds}")
        if self.failure_threshold < 1:
            raise ValueError(f"failure_threshold must be at least 1, got {self.failure_threshold}")
        if self.cooldown_seconds <= 0:
            raise ValueError(f"cooldown_seconds must be positive, got {self.cooldown_seconds}")
        if self.latency_window < 1:
            raise ValueError(f"latency_window must be at least 1, got {self.latency_window}")


@dataclass(frozen=True, slots=True)
class BreakerPermit:
    """Leave to make one call, handed out by :meth:`CircuitBreaker.admit`.

    The outcome of the call is reported back with the permit, because only the probe's outcome may
    decide a half-open breaker: a call that was admitted while the breaker was still closed and
    finishes after it opened says nothing about whether the provider has recovered.
    """

    probe: bool
    """True for the single call a half-open breaker lets through."""


class CircuitBreaker:
    """Closed, open and half-open, driven by consecutive failures and an injected clock.

    * **Closed:** every call is admitted. A success resets the failure count; the
      `failure_threshold`-th consecutive failure opens the breaker.
    * **Open:** every call is refused until `cooldown` has passed since it opened.
    * **Half-open:** the cool-down is over. The next call is admitted as the probe and every other
      call is refused while it runs. The probe's success closes the breaker; its failure opens it for
      another full cool-down. A probe that ends without a verdict (it was cancelled) frees the slot
      for the next call.

    The open-to-half-open step happens when the state is next read, so nothing has to run on a
    timer.
    """

    def __init__(self, *, failure_threshold: int, cooldown: timedelta, clock: Clock) -> None:
        self._failure_threshold = failure_threshold
        self._cooldown = cooldown
        self._clock = clock
        self._state = BreakerState.CLOSED
        self._consecutive_failures = 0
        self._open_until: datetime | None = None
        self._probe_in_flight = False

    @property
    def state(self) -> BreakerState:
        """Where the breaker stands now; an open breaker whose cool-down has passed is half-open."""
        if (
            self._state is BreakerState.OPEN
            and self._open_until is not None
            and self._clock.now() >= self._open_until
        ):
            self._state = BreakerState.HALF_OPEN
            self._open_until = None
        return self._state

    @property
    def consecutive_failures(self) -> int:
        """Failures since the last success."""
        return self._consecutive_failures

    @property
    def open_until(self) -> datetime | None:
        """When an open breaker lets a probe through; `None` unless it is open."""
        return self._open_until if self.state is BreakerState.OPEN else None

    def admit(self, provider: str) -> BreakerPermit:
        """Leave to make one call, or :class:`ProviderCircuitOpen` if the breaker refuses it."""
        state = self.state
        if state is BreakerState.CLOSED:
            return BreakerPermit(probe=False)
        if state is BreakerState.HALF_OPEN and not self._probe_in_flight:
            self._probe_in_flight = True
            return BreakerPermit(probe=True)
        raise ProviderCircuitOpen(provider, self._open_until)

    def record_success(self, permit: BreakerPermit) -> None:
        """The admitted call returned a response."""
        if permit.probe:
            self._probe_in_flight = False
            self._close()
        elif self.state is BreakerState.CLOSED:
            self._consecutive_failures = 0

    def record_failure(self, permit: BreakerPermit) -> None:
        """The admitted call failed."""
        self._consecutive_failures += 1
        if permit.probe:
            self._probe_in_flight = False
            self._open()
        elif self.state is BreakerState.CLOSED and self._consecutive_failures >= self._failure_threshold:
            self._open()

    def release(self, permit: BreakerPermit) -> None:
        """The admitted call ended without an outcome (it was cancelled); nothing is decided."""
        if permit.probe:
            self._probe_in_flight = False

    def _open(self) -> None:
        self._state = BreakerState.OPEN
        self._open_until = self._clock.now() + self._cooldown

    def _close(self) -> None:
        self._state = BreakerState.CLOSED
        self._open_until = None
        self._consecutive_failures = 0


@dataclass(slots=True)
class _Asked:
    """One query's first or second try at the adapter."""

    at: datetime
    """When the query was first asked, for either try."""

    second_try: bool = False
    sent: bool = False
    refusal: ProviderRateLimited | None = None
    """The 429 the adapter answered it with."""


class ResilientProvider:
    """A discovery adapter with a timeout, a circuit breaker, a rate-limit hold and a health record.

    A :class:`~debate_core.application.ports.providers.SearchProvider` itself, under the adapter's
    name. `secrets` are the credential and contact-email values configured for discovery; none of
    them appears in anything this wrapper records, logs, raises or prints. `random_fraction` is the
    backoff's random source, a float in [0, 1) per draw; a test passes its own.
    """

    def __init__(
        self,
        inner: SearchProvider,
        policy: ResiliencePolicy,
        *,
        clock: Clock,
        secrets: Iterable[str] = (),
        random_fraction: Callable[[], float] = random.random,
    ) -> None:
        self._inner = inner
        self._name = inner.name
        self._policy = policy
        self._clock = clock
        self._secrets = tuple(value for value in secrets if value)
        protect_logs(self._secrets)
        self._breaker = CircuitBreaker(
            failure_threshold=policy.failure_threshold,
            cooldown=timedelta(seconds=policy.cooldown_seconds),
            clock=clock,
        )
        self._latencies_ms: deque[float] = deque(maxlen=policy.latency_window)
        self._success_count = 0
        self._error_count = 0
        self._skipped_count = 0
        self._not_asked_count = 0
        self._last_error: str | None = None
        self._last_error_at: datetime | None = None
        self._rate_limited_until: datetime | None = None
        self._random_fraction = random_fraction
        self._consecutive_rate_limits = 0
        """429s since the last answer: the backoff's doubling."""
        self._last_rate_limited_at: datetime | None = None
        self._asks_again = getattr(inner, "second_try_within_seconds", None) is not None

    @property
    def name(self) -> str:
        """The wrapped adapter's name, as it appears in settings."""
        return self._name

    @property
    def policy(self) -> ResiliencePolicy:
        """The timeout and breaker settings this provider runs under."""
        return self._policy

    def __repr__(self) -> str:
        return f"ResilientProvider(name={self._name!r}, state={self._breaker.state.value!r})"

    async def search(self, query: ProviderQuery) -> ProviderResponse:
        """Ask the wrapped adapter within the timeout, unless the breaker or a hold says not to: once, and
        a second time after a 429 when the adapter asks refused queries again."""
        asked = _Asked(self._clock.now())

        async def ask() -> tuple[ProviderResponse, ...]:
            return (await self._inner.search(query),)

        try:
            (response,) = await self._guarded(ask, expected=1, asked=asked)
            return response
        except ProviderRateLimited:
            if asked.refusal is None or not self._may_ask_again(asked.at):
                raise
        return await self._second_try(ask, asked.at, asked.refusal)

    async def _second_try(
        self,
        ask: Callable[[], Awaitable[Sequence[ProviderResponse]]],
        at: datetime,
        refusal: ProviderRateLimited,
    ) -> ProviderResponse:
        """Ask a query first asked `at` again, last in line. Never sent, `refusal`, its 429, stands."""
        asked = _Asked(at, second_try=True)
        try:
            with arrived_at(at):
                (response,) = await self._guarded(ask, expected=1, asked=asked)
        except ProviderError:
            if asked.sent:
                raise
            raise refusal from None
        if not asked.sent:
            raise refusal
        return response.evolve(notes=(*response.notes, second_try_note(refusal)))

    async def _guarded(
        self, ask: Callable[[], Awaitable[Sequence[ProviderResponse]]], *, expected: int, asked: _Asked
    ) -> tuple[ProviderResponse, ...]:
        """Make one call to the adapter under the hold, the breaker and the timeout; `expected` answers.

        A second try waits the hold out in its adapter's line, so it is not refused by it here, and one
        that is never sent is counted nowhere: its first try already was.
        """
        if not asked.second_try:
            self._refuse_while_rate_limited()
        try:
            permit = self._breaker.admit(self._name)
        except ProviderCircuitOpen:
            if asked.second_try:
                raise
            self._skipped_count += 1
            logger.debug("discovery provider %s skipped: circuit breaker open", self._name)
            raise

        def at_turn(deadline: datetime) -> datetime | None:
            """A paced turn has come: wait out a first hold that ends by `deadline`, or refuse it as the
            hold or the breaker would refuse a new call."""
            nonlocal permit
            held = self._hold_refusal()
            if self._left_alone(asked.at):
                raise held or ProviderRateLimited(self._name, RATE_LIMIT_HOLD_REASON)
            if held is not None:
                until = self._rate_limited_until
                if self._consecutive_rate_limits == 1 and until is not None and until < deadline:
                    return until
                raise held
            if permit.probe or self._breaker.state is BreakerState.CLOSED:
                return None
            self._breaker.release(permit)
            permit = BreakerPermit(probe=False)  # released: never released twice if admit refuses
            permit = self._breaker.admit(self._name)
            return None

        deadline = asyncio.timeout(self._policy.timeout_seconds)
        call = _CallTime(deadline, self._clock, at_turn, asked)
        try:
            async with deadline:
                with call.timing():
                    responses = tuple(await ask())
        except TimeoutError as error:
            if deadline.expired():
                failure: ProviderError = ProviderTimedOut(self._name, self._policy.timeout_seconds)
                self._fail(permit, failure, call)
                raise failure from None
            failure = self._untranslated(error)
            self._fail(permit, failure, call, cause=error)
            raise failure from error
        except ProviderError as error:
            if call.refused_with(error):
                self._skipped_at_turn(permit, error, asked)
                raise
            self._fail(permit, error, call)
            if isinstance(error, ProviderRateLimited):
                asked.refusal = error
            raise
        except Exception as error:
            failure = self._untranslated(error)
            self._fail(permit, failure, call, cause=error)
            raise failure from error
        except BaseException:
            self._breaker.release(permit)
            raise
        strangers = [response.provider for response in responses if response.provider != self._name]
        if strangers:
            failure = ProviderUnavailable(self._name, f"the adapter answered as {strangers[0]!r}")
            self._fail(permit, failure, call)
            raise failure
        if len(responses) != expected:
            failure = ProviderUnavailable(
                self._name, f"the adapter answered {len(responses)} of {expected} queries"
            )
            self._fail(permit, failure, call)
            raise failure
        if call.not_asked:
            self._not_asked(permit, asked)
        else:
            self._succeed(permit, call)
        return responses

    async def aclose(self) -> None:
        """Close the wrapped adapter's connections, when it holds any (an `aclose` of its own).

        The search command closes every provider when its search ends (v1-e08-t05); an adapter with
        nothing to close, such as a test's fake, has no `aclose` and is left as it is.
        """
        close = getattr(self._inner, "aclose", None)
        if close is not None:
            await close()

    def health(self) -> ProviderHealth:
        """This provider's record so far, redacted, for the CLI's status footer."""
        now = self._clock.now()
        state = self._breaker.state
        held = self._rate_limited_until is not None and now < self._rate_limited_until
        return ProviderHealth(
            provider=self._name,
            state=state,
            consecutive_failures=self._breaker.consecutive_failures,
            success_count=self._success_count,
            error_count=self._error_count,
            skipped_count=self._skipped_count,
            not_asked_count=self._not_asked_count,
            last_error=self._last_error,
            last_error_at=self._last_error_at,
            p50_latency_ms=statistics.median(self._latencies_ms) if self._latencies_ms else None,
            open_until=self._breaker.open_until,
            rate_limited_until=self._rate_limited_until if held else None,
        )

    def _refuse_while_rate_limited(self) -> None:
        held = self._hold_refusal()
        if held is None:
            return
        self._skipped_count += 1
        logger.debug("discovery provider %s skipped: rate-limit hold", self._name)
        raise held

    def _hold_refusal(self) -> ProviderRateLimited | None:
        """What the hold answers a call now: a refusal with the seconds left, or `None` once it has ended."""
        if self._rate_limited_until is None:
            return None
        remaining = (self._rate_limited_until - self._clock.now()).total_seconds()
        if remaining <= 0:
            self._rate_limited_until = None
            return None
        return ProviderRateLimited(self._name, RATE_LIMIT_HOLD_REASON, retry_after_seconds=remaining)

    def _may_ask_again(self, asked_at: datetime) -> bool:
        """The hold a 429 has just set ends while a query asked at `asked_at` may still be sent."""
        within: float | None = getattr(self._inner, "second_try_within_seconds", None)
        if within is None or self._left_alone(asked_at):
            return False
        held_until = self._rate_limited_until
        return held_until is None or held_until < asked_at + timedelta(seconds=within)

    def _left_alone(self, asked_at: datetime) -> bool:
        """Two 429s in a row have come since the query was asked, from a source asked its queries again."""
        last = self._last_rate_limited_at
        return (
            self._asks_again and self._consecutive_rate_limits >= 2 and last is not None and asked_at <= last
        )

    def _sent_before_the_last_429(self, call: _CallTime) -> bool:
        """The call was already open when the last 429 came, so its end says nothing about the hold. Read
        only for a source asked its queries again; every other counts as it did before v1-e43-t12."""
        last, sent_at = self._last_rate_limited_at, call.sent_at
        return self._asks_again and last is not None and sent_at is not None and sent_at < last

    def _skipped_at_turn(self, permit: BreakerPermit, refusal: ProviderError, asked: _Asked) -> None:
        """A paced call refused when its turn came: a skip, as at its start; nothing was sent."""
        self._breaker.release(permit)
        if asked.second_try:
            return
        self._skipped_count += 1
        why = "rate-limit hold" if isinstance(refusal, ProviderRateLimited) else "circuit breaker open"
        logger.debug("discovery provider %s skipped at its turn: %s", self._name, why)

    def _untranslated(self, error: BaseException) -> ProviderUnavailable:
        return ProviderUnavailable(
            self._name, f"the adapter raised {type(error).__name__}, which it should have translated"
        )

    def _succeed(self, permit: BreakerPermit, call: _CallTime) -> None:
        was = self._breaker.state
        self._breaker.record_success(permit)
        self._success_count += 1
        if not self._sent_before_the_last_429(call):
            self._consecutive_rate_limits = 0
        self._latencies_ms.append(call.latency_ms())
        if was is not BreakerState.CLOSED and self._breaker.state is BreakerState.CLOSED:
            logger.info("discovery provider %s recovered: circuit breaker closed", self._name)

    def _fail(
        self,
        permit: BreakerPermit,
        failure: ProviderError,
        call: _CallTime,
        *,
        cause: BaseException | None = None,
    ) -> None:
        redact_exception_chain(failure, self._secrets)
        if cause is not None:
            redact_exception_chain(cause, self._secrets)
        was = self._breaker.state
        self._breaker.record_failure(permit)
        self._error_count += 1
        self._latencies_ms.append(call.latency_ms())
        now = self._clock.now()
        self._last_error = str(failure)
        self._last_error_at = now
        if isinstance(failure, ProviderRateLimited):
            if self._sent_before_the_last_429(call):
                self._consecutive_rate_limits = max(self._consecutive_rate_limits, 1)
            else:
                self._consecutive_rate_limits += 1
            wait = failure.retry_after_seconds
            seconds = (
                rate_limit_hold_seconds(self._consecutive_rate_limits, self._random_fraction())
                if wait is None
                else max(wait, 0.0)
            )
            until = now + timedelta(seconds=seconds)
            if self._asks_again and self._rate_limited_until is not None:
                until = max(until, self._rate_limited_until)
            self._rate_limited_until, self._last_rate_limited_at = until, now
        logger.warning("discovery provider %s failed: %s", self._name, self._last_error)
        if was is not BreakerState.OPEN and self._breaker.state is BreakerState.OPEN:
            logger.warning(
                "discovery provider %s benched: circuit breaker open until %s",
                self._name,
                self._breaker.open_until,
            )

    def _not_asked(self, permit: BreakerPermit, asked: _Asked) -> None:
        """The adapter's own pace never sent the call: no verdict for the breaker, no latency."""
        self._breaker.release(permit)
        if asked.second_try:
            return
        self._not_asked_count += 1
        logger.debug("discovery provider %s answered not asked: its own pace never sent the call", self._name)


class _CallTime:
    """One call's time, and how much of it was queued on the adapter's own pace.

    The :class:`~debate_core.integrations.discovery.pace.PaceListener` the wrapper installs for the
    call. The call is queued while any of its pace turns is waiting. Its timeout is suspended then
    and moved on by the queued time when the last wait ends, on the event loop's clock, which the
    timeout runs on; its latency is read from the injected clock, less the time queued.
    """

    def __init__(
        self,
        deadline: asyncio.Timeout,
        clock: Clock,
        at_turn: Callable[[datetime], datetime | None],
        asked: _Asked,
    ) -> None:
        self._asked = asked
        self.sent_at: datetime | None = None
        """When the call's pace last released it; `None` for a call with no pace."""
        self._deadline = deadline
        self._clock = clock
        self._at_turn = at_turn
        self._refusals: list[ProviderError] = []
        self._loop = asyncio.get_running_loop()
        self._started = clock.now()
        self._waiting = 0
        self._waiting_since = self._started
        self._waiting_since_loop = 0.0
        self._queued = timedelta(0)
        self._queued_loop_seconds = 0.0
        self._released = 0
        self._refused = 0
        self._first_deadline: float | None = None
        self._timing = False

    @contextmanager
    def timing(self) -> Generator[None]:
        """Listen to the call's pace turns; entered inside the call's `asyncio.timeout`."""
        self._first_deadline = self._deadline.when()
        self._timing = True
        try:
            with listening(self):
                yield
        finally:
            self._timing = False

    def waiting(self) -> None:
        self._waiting += 1
        if self._waiting == 1:
            self._waiting_since = self._clock.now()
            self._waiting_since_loop = self._loop.time()
            self._move_deadline(None)

    def turn_came(self, deadline: datetime) -> datetime | None:
        """Ask the wrapper whether the call may still be sent, or when; keep what it refused with."""
        try:
            return self._at_turn(deadline)
        except ProviderError as refusal:
            self._refusals.append(refusal)
            raise

    def refused_with(self, error: BaseException) -> bool:
        """`error` is one this call was refused with at a turn, not the adapter's own failure."""
        return any(error is refusal for refusal in self._refusals)

    def waited(self, outcome: TurnOutcome) -> None:
        if outcome is TurnOutcome.RELEASED:
            self._released += 1
            self.sent_at = self._clock.now()
            self._asked.sent = True
        elif outcome is TurnOutcome.NOT_ASKED:
            self._refused += 1
        self._waiting -= 1
        if self._waiting == 0:
            self._queued += self._clock.now() - self._waiting_since
            self._queued_loop_seconds += self._loop.time() - self._waiting_since_loop
            first = self._first_deadline
            self._move_deadline(None if first is None else first + self._queued_loop_seconds)

    @property
    def not_asked(self) -> bool:
        """Every pace turn the call took was refused: the adapter sent nothing."""
        return self._refused > 0 and self._released == 0

    def latency_ms(self) -> float:
        """The call's time so far, less the time it was queued on its pace."""
        now = self._clock.now()
        queued = self._queued + (now - self._waiting_since if self._waiting else timedelta(0))
        return max((now - self._started - queued).total_seconds() * 1000.0, 0.0)

    def _move_deadline(self, when: float | None) -> None:
        if self._timing and not self._deadline.expired():
            self._deadline.reschedule(when)


class ResilientMultiQueryProvider(ResilientProvider):
    """A :class:`ResilientProvider` over an adapter that answers several queries at once.

    A :class:`~debate_core.application.ports.providers.MultiQuerySearchProvider` itself, so the
    fan-out asks it every query of a search in one call (v1-e08-t10). That call is guarded exactly as
    one query is: the hold, one admission by the breaker, one timeout over the whole call, and one
    success or failure in the health record. An adapter that answers a different number of queries
    than it was asked has failed, as one answering under another name has.
    """

    def __init__(
        self,
        inner: MultiQuerySearchProvider,
        policy: ResiliencePolicy,
        *,
        clock: Clock,
        secrets: Iterable[str] = (),
        random_fraction: Callable[[], float] = random.random,
    ) -> None:
        super().__init__(inner, policy, clock=clock, secrets=secrets, random_fraction=random_fraction)
        self._each = inner

    async def search_each(self, queries: Sequence[ProviderQuery]) -> tuple[ProviderResponse, ...]:
        """Ask the wrapped adapter every query in one call, under one timeout, admission and record."""
        asked = tuple(queries)

        async def ask() -> tuple[ProviderResponse, ...]:
            return await self._each.search_each(asked)

        return await self._guarded(ask, expected=len(asked), asked=_Asked(self._clock.now()))


def resilient(
    inner: SearchProvider,
    policy: ResiliencePolicy,
    *,
    clock: Clock,
    secrets: Iterable[str] = (),
    random_fraction: Callable[[], float] = random.random,
) -> ResilientProvider:
    """`inner` wrapped: in a :class:`ResilientMultiQueryProvider` when it answers several queries at once."""
    if isinstance(inner, MultiQuerySearchProvider):
        return ResilientMultiQueryProvider(
            inner, policy, clock=clock, secrets=secrets, random_fraction=random_fraction
        )
    return ResilientProvider(inner, policy, clock=clock, secrets=secrets, random_fraction=random_fraction)
