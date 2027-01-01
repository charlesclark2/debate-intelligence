"""The budget guard: no model call is made that could take a run, a day or a month past its limit.

:class:`BudgetGuard` (v1-e05-t07, the month v1-e05-t15, what the month has accrued v1-e05-t22) is a
:class:`~debate_core.application.ports.model_router.ModelRouter` in front of
another. Before every call it asks a :class:`CallPricer` for the most that call can cost, its
**ceiling**, and a :class:`SpendLedger` for what this run, this day and this month have already
spent. When
spent, plus the ceilings of calls still in flight, plus this call's ceiling is over a limit, it
raises :class:`BudgetExceededError` and the call is never made. Afterwards the call's actual cost is
in the ledger, because the router behind the guard records it there
(:class:`~debate_core.integrations.models.usage_router.UsageRecordingRouter`), so the next check
reads it.

* **Four limits, from three settings.** `per_run_usd` is one run's limit, a run (:class:`BudgetRun`) being
  one command, whatever model routers it builds: every router the command's composition root builds
  with :func:`~debate_core.integrations.models.factory.build_model_router` is given the command's one
  run (v1-e08-t17), so `search --expand-llm --auto-cut` holds its expansion's call and its cuts'
  calls to one limit. The `--max-cost` option sets it for that command. `per_day_usd` is one local
  day's, across every run on this machine: since v1-e05-t22 a fixed **backstop**, so a runaway
  command cannot spend in one day what the month has carried forward. `per_month_usd` is one calendar
  month's (v1-e05-t15), and it sets the fourth limit, the **month-to-date allowance**
  (:func:`month_to_date_allowance`): by day d of an N-day month the month may have spent
  `per_month_usd x d / N`, so what earlier days left unspent carries forward. Without a monthly limit
  nothing accrues. Any limit may be unset, and code sets none: there is no default limit. The guard
  checks them in that order, run, day, month, month-to-date, and a refusal names the first one the
  call would pass (`per-run`, `per-day`, `per-month`, `month-to-date`): on a month's last day the
  allowance is the whole month, and the month is the one named. All four are held by the same
  comparison, so a call that would land exactly on a limit is made.
* **The day is the local date** of the injected clock's time (:func:`local_day`), which also names
  the day's usage log file, so the guard and the ledger never disagree on which day a call is in.
* **The month is the calendar month in America/Chicago** (:class:`CalendarMonth`), the coach's, on
  whatever machine the call is made. A day file is named in the machine's zone, so the ledger takes
  each record's month from its own timestamp, never from the name of the file it is in. The
  allowance's day d and the month's N days are read on the same calendar (:func:`budget_day`), so
  on a machine outside Chicago the backstop's day and the allowance's can differ by a date.
* **Fail closed.** With a limit set, a call whose ceiling cannot be priced, because its model has no
  price or its route sets no output cap, is refused with :class:`UnpricedModelError` naming the
  model. It is never treated as free.
* **Parallel calls** each hold their ceiling in their run until they finish, so a burst of calls
  started together, through one of the run's routers or several, cannot all pass a check that each
  would pass alone.
* **A measured bound can be passed** (:class:`InputBound`, `v1-e42-t25`). An answer that used more input
  tokens than it is one warning in the log, :data:`PAST_ITS_BOUND_MESSAGE`. The ledger holds what the call
  really cost, so once a run has spent its limit no later call of it is made: of calls made one at a time,
  only one can take a run past its limit.

Without any limit the guard checks nothing and asks nothing; the composition root does not build it.
"""

from __future__ import annotations

import logging
import threading
import uuid
from collections.abc import Callable, Generator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import date, datetime, timedelta, tzinfo
from typing import Final, Protocol, Self
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from debate_core.application.errors import DomainError, InvalidModelOutput
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.ports.providers import Clock
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelResponse,
    ModelUsage,
    RerankResponse,
    TaskClass,
)

__all__ = [
    "BUDGET_MONTH_ZONE",
    "PAST_ITS_BOUND_MESSAGE",
    "BudgetExceededError",
    "BudgetGuard",
    "BudgetLimits",
    "BudgetRun",
    "CalendarMonth",
    "CallCeiling",
    "CallPricer",
    "InputBound",
    "RunSpend",
    "Spend",
    "SpendLedger",
    "UnpricedModelError",
    "UnreadableUsageLog",
    "budget_day",
    "local_day",
    "month_to_date_allowance",
]

_logger = logging.getLogger(__name__)

PAST_ITS_BOUND_MESSAGE: Final = (
    "a model call used more input tokens than its bound: %s on %s, bound %d, used %d"
)
"""The call, its model, the bound and the real count. No part of the request is in it."""


def local_day(moment: datetime, zone: tzinfo | None = None) -> date:
    """The date `moment` falls on in `zone`, this machine's local time zone when `None`.

    The one rule for which day a model call belongs to: the guard's per-day limit and the usage
    log's file name both use it.
    """
    return moment.astimezone(zone).date()


BUDGET_MONTH_ZONE: Final = ZoneInfo("America/Chicago")
"""The zone the monthly budget's calendar month is read in: the coach's, on every machine."""


@dataclass(frozen=True, slots=True, order=True)
class CalendarMonth:
    """A calendar month, as the monthly budget counts it: in :data:`BUDGET_MONTH_ZONE`."""

    year: int
    month: int

    def __post_init__(self) -> None:
        if not 1 <= self.month <= 12:
            raise ValueError(f"a month is 1 to 12; {self.month!r} is not one")

    @classmethod
    def of(cls, moment: datetime) -> Self:
        """The month `moment` falls in, in America/Chicago."""
        local = moment.astimezone(BUDGET_MONTH_ZONE)
        return cls(local.year, local.month)

    @classmethod
    def containing(cls, day: date) -> Self:
        """The month a calendar date is in."""
        return cls(day.year, day.month)

    @property
    def first_day(self) -> date:
        """Its first date."""
        return date(self.year, self.month, 1)

    @property
    def last_day(self) -> date:
        """Its last date."""
        following = date(self.year + self.month // 12, self.month % 12 + 1, 1)
        return following - timedelta(days=1)

    @property
    def days(self) -> int:
        """How many days it has."""
        return self.last_day.day

    def isoformat(self) -> str:
        """`YYYY-MM`."""
        return f"{self.year:04d}-{self.month:02d}"


@dataclass(frozen=True, slots=True)
class BudgetLimits:
    """What a run, a day and a month may spend on model calls, in USD; `None` is no limit."""

    per_run_usd: float | None = None
    """The most one run (one command) may spend."""
    per_day_usd: float | None = None
    """The most one local day may spend, across every run on this machine: the backstop (v1-e05-t22)."""
    per_month_usd: float | None = None
    """The most one calendar month (:class:`CalendarMonth`) may spend, across every run on this machine,
    and what it accrues by the day (:func:`month_to_date_allowance`)."""

    def __post_init__(self) -> None:
        for name, limit in (
            ("per_run_usd", self.per_run_usd),
            ("per_day_usd", self.per_day_usd),
            ("per_month_usd", self.per_month_usd),
        ):
            if limit is not None and limit < 0:
                raise ValueError(f"a budget limit cannot be negative; {name} is {limit!r}")

    @property
    def enforced(self) -> bool:
        """Whether any limit is set."""
        return any(limit is not None for limit in (self.per_run_usd, self.per_day_usd, self.per_month_usd))


def budget_day(moment: datetime) -> date:
    """The date `moment` falls on in America/Chicago: the day the month-to-date allowance is read on."""
    return moment.astimezone(BUDGET_MONTH_ZONE).date()


def month_to_date_allowance(monthly_usd: float, day: date) -> float:
    """What a month of `monthly_usd` has accrued by the end of `day`: `monthly_usd x d / N` (v1-e05-t22).

    `d` is `day`'s day of the month and `N` the days in its month, unrounded. It multiplies before it
    divides, so a month that divides evenly gives an exact figure ($100 x 15 / 30 is $50.00) and the
    month's last day gives the whole month.
    """
    month = CalendarMonth.containing(day)
    return monthly_usd * day.day / month.days


@dataclass(frozen=True, slots=True)
class InputBound:
    """The most input tokens a call can use, wording and all. One that was measured can be passed
    (`v1-e42-t25`); `cite.choose`'s and `search.claim`'s cannot (`v1-e42-t10` and `t41`)."""

    call: str
    """The call, by ids and versions alone: `card.select@1.1.0`, `model.repair@1.0.0 of card.select@1.1.0`."""
    tokens: int
    """The bound, which the call's ceiling is worked out from."""


@dataclass(frozen=True, slots=True)
class CallCeiling:
    """The most one call can cost, before it is made, and the model it goes to."""

    model_id: str
    """The model the call is routed to."""
    usd: float | None
    """The ceiling in USD; `None` when the call cannot be priced."""
    unpriced_reason: str | None = None
    """Why `usd` is `None`, in words for the person who has to fix it."""
    input_bound: InputBound | None = None
    """What the call's input was counted at, for a measured call, `cite.choose`, `search.claim` and their
    repairs. `None` for every other call, whose ceiling leaves out the prompt's wording, so a real count above
    it says nothing."""


@dataclass(frozen=True, slots=True)
class Spend:
    """What has been spent so far: by one run, on one day and in one month."""

    run_usd: float
    """By the run asked about, across every day it has run on."""
    day_usd: float
    """On the day asked about, by every run on this machine."""
    month_usd: float
    """In the month asked about, by every run on this machine."""


class CallPricer(Protocol):
    """Says what a call can cost at most, before it is made.

    :class:`~debate_core.integrations.models.usage_router.RoutePricing` is the implementation: the
    routing file says which model a call goes to and its output cap, and `config/model_pricing.yaml`
    what that model charges.
    """

    def structured_ceiling(
        self, task_class: TaskClass, prompt: ModelPrompt, params: ModelParams | None
    ) -> CallCeiling:
        """The ceiling of a `generate_structured` call."""
        ...

    def embedding_ceiling(self, texts: Sequence[str]) -> CallCeiling:
        """The ceiling of an `embed` call."""
        ...

    def rerank_ceiling(self, query: str, documents: Sequence[str]) -> CallCeiling:
        """The ceiling of a `rerank` call."""
        ...


class SpendLedger(Protocol):
    """What has been spent: :class:`~debate_core.integrations.models.usage.UsageLog`, the usage log."""

    def spent(self, run_id: str, day: date, month: CalendarMonth) -> Spend:
        """What run `run_id` has spent, what `day` has and what `month` has.

        Raises :class:`UnreadableUsageLog`.
        """
        ...


class BudgetExceededError(DomainError):
    """A model call was refused, before it was made, because it could take a limit past its value.

    Its message names the limit that held and its figures, then, when a monthly or daily limit is
    set, what the month has accrued, what it has spent and the day's backstop (v1-e05-t22).
    """

    def __init__(
        self,
        *,
        limit_name: str,
        limit_usd: float,
        spent_usd: float,
        ceiling_usd: float,
        model_id: str,
        accrued_usd: float | None = None,
        month_spent_usd: float | None = None,
        backstop_usd: float | None = None,
    ) -> None:
        self.limit_name = limit_name
        """`per-run`, `per-day` (the backstop), `per-month` or `month-to-date`."""
        self.limit_usd = limit_usd
        """The limit's value."""
        self.spent_usd = spent_usd
        """What was already spent or held by calls in flight, against that limit."""
        self.remaining_usd = max(0.0, limit_usd - spent_usd)
        """What is left of that limit, which this call's ceiling is more than."""
        self.ceiling_usd = ceiling_usd
        """The most the refused call could have cost."""
        self.model_id = model_id
        """The model the refused call was routed to."""
        self.accrued_usd = accrued_usd
        """What the month had accrued by the day the call was refused on; `None` with no monthly limit."""
        self.month_spent_usd = month_spent_usd
        """What the month had spent, or held in calls in flight; `None` with no monthly limit."""
        self.backstop_usd = backstop_usd
        """The day's backstop, `per_day_usd`; `None` when it is not set."""
        message = (
            f"model call to {model_id} refused: the {limit_name} budget is ${limit_usd:.4f}, "
            f"${spent_usd:.4f} is already spent or held, ${self.remaining_usd:.4f} remains, and this "
            f"call could cost up to ${ceiling_usd:.4f}"
        )
        if (accrued_usd, month_spent_usd, backstop_usd) != (None, None, None):
            message += f"; {self._month_and_backstop()}"
        super().__init__(message)

    def _month_and_backstop(self) -> str:
        """The accrued allowance, the month's spend and the backstop, in words."""
        if self.accrued_usd is None or self.month_spent_usd is None:
            month = "no monthly budget is set, so nothing accrues"
        else:
            month = (
                f"the month-to-date allowance is ${self.accrued_usd:.4f}, "
                f"the month has spent or holds ${self.month_spent_usd:.4f}"
            )
        backstop = (
            "no daily backstop is set"
            if self.backstop_usd is None
            else f"the day's backstop is ${self.backstop_usd:.4f}"
        )
        return f"{month}, and {backstop}"


class UnpricedModelError(DomainError):
    """A model call was refused because a budget limit is set and the call cannot be priced.

    Fail closed: an unpriced call is not a free one. Price the model in `config/model_pricing.yaml`,
    or run without a limit.
    """

    def __init__(self, model_id: str, reason: str | None) -> None:
        self.model_id = model_id
        """The model with no usable price."""
        self.reason = reason
        """Why the call could not be priced."""
        because = f": {reason}" if reason else ""
        super().__init__(
            f"model call to {model_id} refused: a budget limit is set and the call cannot be priced{because}"
        )


class UnreadableUsageLog(DomainError):
    """The usage log could not be read, so what has been spent is unknown, and no call is made."""

    def __init__(self, location: str, reason: str) -> None:
        self.location = location
        """The file, and the line when one line is at fault."""
        self.reason = reason
        """What is wrong with it."""
        super().__init__(f"the model usage log {location} could not be read: {reason}")


class BudgetRun:
    """One run, as the budget counts it: the id its spend is recorded under, and what its calls in flight
    hold.

    A run is one command, however many model routers it builds (v1-e08-t17). The composition root
    makes one per command and gives it to every router it builds, so each of their guards asks the
    ledger for the one run's spend, and checks and holds a call's ceiling under the run's one lock,
    against the one total its calls in flight hold. Two guards of a run hold calls to its per-run limit
    as one guard does.
    """

    def __init__(self, run_id: str | None = None) -> None:
        self.run_id: Final = run_id or uuid.uuid4().hex
        """What the run's usage records name and the ledger is asked for; a new one by default."""
        self._lock = threading.Lock()
        self._held_usd = 0.0

    @contextmanager
    def holding(self, ceiling_usd: float, refuse: Callable[[float], None]) -> Generator[None, None, None]:
        """Hold `ceiling_usd` until the call is over, however it ends, unless `refuse` raises first.

        `refuse` is given what the run's calls in flight already hold, and raises to refuse the call. It
        runs under the run's lock, with nothing awaited between it and the hold, so two calls started
        together, through one guard or two, cannot both pass a check only one of them fits.
        """
        with self._lock:
            refuse(self._held_usd)
            self._held_usd += ceiling_usd
        try:
            yield
        finally:
            with self._lock:
                self._held_usd -= ceiling_usd


class RunSpend:
    """What one :class:`BudgetRun` has spent so far, as its guards count it against `per_run_usd`.

    The run's own spend from the ledger, under the run's id (v1-e08-t22): the figure every guard of
    the run compares with the per-run limit, which `--max-cost` sets, and which counts every router
    the command built, `--expand-llm`'s among them. A call with no price adds nothing to it, as it adds
    nothing to what the limit counts. Read it once the command's calls are over: a call still in
    flight holds its ceiling in the run but is not spent yet.
    """

    def __init__(
        self, run: BudgetRun, *, ledger: SpendLedger, clock: Clock, local_zone: tzinfo | None = None
    ) -> None:
        self.run = run
        """The run whose spend this reads."""
        self._ledger = ledger
        self._clock = clock
        self._local_zone = local_zone

    def usd(self) -> float | None:
        """What the run has spent, in USD; None when the ledger cannot be read, so it is unknown."""
        now = self._clock.now()
        try:
            spend = self._ledger.spent(
                self.run.run_id, local_day(now, self._local_zone), CalendarMonth.of(now)
            )
        except UnreadableUsageLog:
            return None
        return spend.run_usd


class BudgetGuard:
    """A `ModelRouter` that refuses, before it is made, any call that could take a limit past its value."""

    def __init__(
        self,
        delegate: ModelRouter,
        *,
        limits: BudgetLimits,
        pricer: CallPricer,
        ledger: SpendLedger,
        run: BudgetRun,
        clock: Clock,
        local_zone: tzinfo | None = None,
    ) -> None:
        """Guard `delegate` with `limits`, for `run`, which every other guard of the same command shares.

        `ledger` must be the log the router behind `delegate` records into, so a finished call's
        cost is there for the next check. `local_zone` is the zone the day is read in, this
        machine's when `None`.
        """
        self._delegate = delegate
        self.limits = limits
        """The limits this guard holds calls to."""
        self.run = run
        """The run whose spend, and whose calls in flight, count against `per_run_usd`."""
        self._pricer = pricer
        self._ledger = ledger
        self._clock = clock
        self._local_zone = local_zone

    @property
    def run_id(self) -> str:
        """The id of the run whose spend counts against `per_run_usd`."""
        return self.run.run_id

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        if not self.limits.enforced:
            return await self._delegate.generate_structured(task_class, prompt, schema, params)
        ceiling = self._pricer.structured_ceiling(task_class, prompt, params)
        with self._admitted(ceiling):
            try:
                response = await self._delegate.generate_structured(task_class, prompt, schema, params)
            except InvalidModelOutput as invalid:
                _warn_when_past(ceiling, invalid.usage)
                raise
            _warn_when_past(ceiling, response.usage)
            return response

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        if not self.limits.enforced:
            return await self._delegate.embed(texts)
        with self._admitted(self._pricer.embedding_ceiling(texts)):
            return await self._delegate.embed(texts)

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        if not self.limits.enforced:
            return await self._delegate.rerank(query, documents)
        with self._admitted(self._pricer.rerank_ceiling(query, documents)):
            return await self._delegate.rerank(query, documents)

    @contextmanager
    def _admitted(self, ceiling: CallCeiling) -> Generator[None, None, None]:
        """Refuse the call, or hold its ceiling in the run until it is over, however it ends."""
        usd = ceiling.usd
        if usd is None:
            raise UnpricedModelError(ceiling.model_id, ceiling.unpriced_reason)
        with self.run.holding(
            usd, lambda held_usd: self._refuse_past_a_limit(ceiling.model_id, usd, held_usd)
        ):
            yield

    def _refuse_past_a_limit(self, model_id: str, ceiling_usd: float, held_usd: float) -> None:
        """Raise :class:`BudgetExceededError` when what is spent, plus `held_usd`, plus this call's ceiling
        is over a limit: the run's own spend for the per-run limit, every run's for the day, the month
        and what the month has accrued by today in Chicago, checked in that order."""
        now = self._clock.now()
        spend = self._ledger.spent(self.run_id, local_day(now, self._local_zone), CalendarMonth.of(now))
        monthly_usd = self.limits.per_month_usd
        accrued_usd = None if monthly_usd is None else month_to_date_allowance(monthly_usd, budget_day(now))
        for limit_name, limit_usd, spent_usd in (
            ("per-run", self.limits.per_run_usd, spend.run_usd),
            ("per-day", self.limits.per_day_usd, spend.day_usd),
            ("per-month", monthly_usd, spend.month_usd),
            ("month-to-date", accrued_usd, spend.month_usd),
        ):
            if limit_usd is not None and spent_usd + held_usd + ceiling_usd > limit_usd:
                raise BudgetExceededError(
                    limit_name=limit_name,
                    limit_usd=limit_usd,
                    spent_usd=spent_usd + held_usd,
                    ceiling_usd=ceiling_usd,
                    model_id=model_id,
                    accrued_usd=accrued_usd,
                    month_spent_usd=None if monthly_usd is None else spend.month_usd + held_usd,
                    backstop_usd=self.limits.per_day_usd,
                )


def _warn_when_past(ceiling: CallCeiling, usage: ModelUsage | None) -> None:
    """One warning when an answer, usable or not, used more input tokens than its call's bound."""
    bound = ceiling.input_bound
    if bound is None or usage is None or usage.input_tokens is None or usage.input_tokens <= bound.tokens:
        return
    _logger.warning(PAST_ITS_BOUND_MESSAGE, bound.call, ceiling.model_id, bound.tokens, usage.input_tokens)
