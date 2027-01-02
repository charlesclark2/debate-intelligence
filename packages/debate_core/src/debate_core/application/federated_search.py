"""Federated search: ask every selected discovery provider at once, and say which ones answered.

:class:`FederatedSearchService` runs a search's four stages (expand, fan_out, normalize, rank; see
:mod:`debate_core.application.federated_search_types`) and stores the result. This module owns the
fan_out stage, :class:`FanOutStage`, and the rule that turns its per-call record into the search's
status, :func:`search_status`. Query expansion, deduplication and ranking are sibling tasks
(v1-e08-t02 to t04) and default to stages that change nothing.

## Fan-out

Every selected provider is asked every query at the same time, in one :class:`asyncio.TaskGroup`,
and the whole fan-out runs under one overall deadline. A search therefore takes as long as its
slowest provider or its deadline, whichever comes first, never the sum of its providers.

**A provider that answers several queries at once is asked once** (v1-e08-t10). A
:class:`~debate_core.application.ports.providers.MultiQuerySearchProvider` gets one call with every
query of the search, however many the expansion gave, and answers each query separately; any other
provider gets one call per query. Either way the search keeps one record per query and provider, in
the same order (query by query, each provider in the selection's order), so nothing after the
fan-out can tell how a provider was asked from the records alone: the state's `asked_together` names
each provider asked several queries in one call, for the ranking (v1-e08-t29). A batched call that
fails, or is still running at the deadline, is recorded on each of its queries with the same reason.

**What a provider asked several queries at once returned is counted once per work** (v1-e08-t19). Such
a provider gives a work to every query it answered, and OpenAlex gives a work no query's words match to
every query of its request: on v1-e08-t10's saved results all 200 works went to each of 12 queries, so
a count of every query's record read 2,400. :func:`results_returned`, which the footer and the JSON's
per-provider counts read, counts a provider in `asked_together` by the distinct results its one call
returned, and any other provider by what each of its calls returned, added up, as before. Each query's
record keeps the works attributed to it, and the ranking reads the records as before.

Each provider the :class:`~debate_core.application.ports.DiscoveryProviders` port hands out is
already wrapped in its own timeout, circuit breaker and rate-limit hold
(:class:`~debate_core.integrations.discovery.resilience.ResilientProvider`), so the fan-out adds no
per-provider timeout of its own. What it adds is the deadline over all of them and the record of
how each call ended (:class:`~debate_core.domain.discovery.ProviderOutcome`):

* an answer is `ok`;
* :class:`~debate_core.application.errors.ProviderTimedOut` is `timeout`, and so is a call still
  running when the deadline passes, which is cancelled there;
* :class:`~debate_core.application.errors.ProviderCircuitOpen` is `breaker_open`: the call was
  skipped without reaching the provider;
* :class:`~debate_core.application.errors.ProviderRateLimited` is `rate_limited`;
* any other failure is `error`, including an exception a provider should have translated and did
  not, which is recorded by its type alone because its text was never redacted;
* a provider the request names that settings do not enable is `not_configured`, and so is one
  settings enable but cannot build because its key or the contact email is missing. Either way its
  reason ends with its cure (v1-e07-t23): `enable it in providers.enabled` (:data:`NOT_ENABLED_CURE`)
  for the first, and for the second the words of
  :func:`~debate_core.application.provider_credentials.missing_credential_cure`, when it has any.

**One provider never fails the search.** Nothing a provider raises leaves the fan-out: every
failure becomes that call's record, and the search goes on with the providers that answered.
Only cancellation of the search itself propagates.

## Status

:func:`search_status`: COMPLETE when every call answered in full, FAILED when none answered, and
PARTIAL otherwise. A provider that answered but marked its own answer partial (some of its feeds
failed) makes the search PARTIAL, because the search did not get everything it asked for.

**A provider missing only configuration is not counted, unless a person asked for it** (v1-e07-t15,
the PM's rulings of 2026-11-09; v1-e07-t23, the PM's of 2026-11-11). GovInfo without the api.data.gov
key is the case: no retry can get more from it, so it no longer makes every search partial. Its
calls stay in the record, `not_configured`, with its cure after its reason, and the outcome lists it
in `uncounted` (:meth:`FanOutStage.uncounted`). A search in which nothing else answered is still
FAILED. "Missing only configuration" is:

* a provider settings enable but cannot build, its key or the contact email missing;
* a daily preset's provider settings do not enable at all (`providers_named=False`): the coach's
  preset names it, and the cure is `providers.enabled`.

Two cases are counted as before:

* a provider the request names (`search --providers`): the student asked for it, so missing it is a
  missing answer, PARTIAL, with the same reason and cure. A request whose `providers` are
  configuration, a daily preset's, counts like the enabled providers instead;
* a government provider the search's topic does not list, whoever chose it: that is the topic's
  rule, not a gap in settings.

:func:`partial_providers` names the providers that did not answer in full by the same reckoning, so
it never names one the status left out, and :func:`counted_providers` the providers it counts: a
partial search's message counts and names those alone (v1-e07-t24).

## When no provider was asked

The outcome records which selected providers settings do not enable (`not_enabled`) and which they
enable but could not build (`unbuilt`), as it records `uncounted`. :func:`no_provider_advice` reads them
to choose the hint that still fits after each provider's own line (v1-e07-t24): none when every one is
unbuilt and its line names its cure, as a keyless GovInfo's or Semantic Scholar's does; no enabling
when every one is enabled; enabling only the ones not enabled beside unbuilt ones; and the hint as
before when every one is not enabled, one is off its topic, or none was selected.

## Storage

The search record (with its expansion, when the expand stage made one), every call's record (the
raw per-provider results) and the ranking, if a rank stage produced one, go through
:class:`~debate_core.application.ports.SearchRepository` after the last stage, so a search can be
reloaded by its id, audited and replayed. Times come from the injected
:class:`~debate_core.application.ports.Clock`; the deadline itself is the event loop's,
because cancelling a call that is still running is the event loop's job.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum
from typing import Final

from debate_core.application.errors import (
    ProviderCircuitOpen,
    ProviderError,
    ProviderRateLimited,
    ProviderTimedOut,
)
from debate_core.application.federated_search_types import (
    PassThroughStage,
    SearchOutcome,
    SearchPipeline,
    SearchRequest,
    SearchStage,
    SearchState,
)
from debate_core.application.ports.persistence import SearchRepository
from debate_core.application.ports.providers import (
    Clock,
    DiscoveryProviders,
    IdGenerator,
    MultiQuerySearchProvider,
    SearchProvider,
)
from debate_core.application.provider_credentials import missing_credential_cure
from debate_core.application.query_expansion import UnknownExpansionChoice
from debate_core.application.settings import TOPIC_ENABLED_PROVIDERS
from debate_core.domain import Search, SearchStatus
from debate_core.domain.discovery import (
    CandidateResult,
    ProviderOutcome,
    ProviderQuery,
    ProviderResponse,
    ProviderStatus,
)

__all__ = [
    "DEFAULT_DEADLINE_SECONDS",
    "FanOutStage",
    "FederatedSearchService",
    "NO_TOPICS",
    "NOT_ENABLED_CURE",
    "NoProviderAdvice",
    "NoProviderHint",
    "SearchTopics",
    "counted_providers",
    "no_provider_advice",
    "partial_providers",
    "results_returned",
    "search_status",
    "selected_providers",
]

DEFAULT_DEADLINE_SECONDS: Final = 15.0
"""The overall deadline when none is given: above the providers' own default timeout of 10 s, so a
provider that times out by itself is reported by its own timeout rather than cut off by this one."""

NOT_ENABLED_CURE: Final = "enable it in providers.enabled"
"""What cures a provider settings do not enable, after its reason (v1-e07-t23, the PM's words)."""


def search_status(statuses: Sequence[ProviderStatus], *, uncounted: Collection[str] = ()) -> SearchStatus:
    """COMPLETE if every counted call answered in full, FAILED if none answered, PARTIAL otherwise.

    The `not_configured` calls of a provider in `uncounted` are left out (v1-e07-t15); any other call
    of it counts. A search that made no calls at all (no provider enabled, or every one asked for is
    not configured) answered nothing, so it is FAILED.
    """
    counted = _counted(statuses, uncounted)
    answered = [status for status in counted if status.outcome is ProviderOutcome.OK]
    if not answered:
        return SearchStatus.FAILED
    if all(_in_full(status) for status in counted):
        return SearchStatus.COMPLETE
    return SearchStatus.PARTIAL


def partial_providers(
    statuses: Sequence[ProviderStatus], *, uncounted: Collection[str] = ()
) -> tuple[str, ...]:
    """The providers that did not answer in full, by name, each once, in the order they were first asked.

    Reckoned as :func:`search_status` reckons: the `not_configured` calls of a provider in `uncounted`
    are left out (v1-e07-t23), and any other call of it counts. So a COMPLETE search has none, and a
    PARTIAL one names what made it partial. The providers left out stay in `statuses`, with their
    reasons.
    """
    return tuple(
        dict.fromkeys(status.provider for status in _counted(statuses, uncounted) if not _in_full(status))
    )


def counted_providers(
    statuses: Sequence[ProviderStatus], *, uncounted: Collection[str] = ()
) -> tuple[str, ...]:
    """The providers the status counts, by name, each once, in the order first asked (v1-e07-t24).

    Every provider with a call :func:`search_status` counts, so :func:`partial_providers` names some
    of these and never another: a partial search's message says "N of M" over these alone.
    """
    return tuple(dict.fromkeys(status.provider for status in _counted(statuses, uncounted)))


class NoProviderHint(StrEnum):
    """What a search, or a digest, that asked no provider still has to say after its providers' lines
    (v1-e07-t24).

    Each selected provider's line already names its state and, for a gap in settings, its cure. The
    hint says what the lines leave out: where `providers.enabled` is, and that other providers can be
    named.
    """

    SETTINGS = "settings"
    """The hint as it was before v1-e07-t24: name enabled providers, or enable them. Every selected
    provider is not enabled, one is off its topic, or none was selected."""
    NOT_ENABLED_ONES = "not_enabled_ones"
    """Some selected providers are not enabled and the others enabled but unbuilt: enabling is the cure
    for the ones in :attr:`NoProviderAdvice.not_enabled` only."""
    NAMED_PROVIDERS = "named_providers"
    """Every selected provider is enabled but unbuilt, and a line names no cure: name other providers,
    without enabling what is enabled."""
    NONE = "none"
    """Every selected provider is enabled but unbuilt, and each line names its cure: nothing to add."""


@dataclass(frozen=True, slots=True)
class NoProviderAdvice:
    """Which hint a search, or a digest, that asked no provider gives, and the selected providers
    settings do not enable, in the order they were first asked."""

    hint: NoProviderHint
    not_enabled: tuple[str, ...] = ()


def no_provider_advice(
    statuses: Sequence[ProviderStatus], *, not_enabled: Collection[str] = (), unbuilt: Collection[str] = ()
) -> NoProviderAdvice:
    """Which hint fits a search, or a digest, that asked no provider (v1-e07-t24).

    `statuses` are its calls, each `not_configured`; `not_enabled` and `unbuilt` the outcome's
    (:attr:`~debate_core.application.federated_search_types.SearchOutcome.not_enabled`,
    :attr:`~debate_core.application.federated_search_types.SearchOutcome.unbuilt`). A selected provider
    in neither is off its topic. An unbuilt provider's line names its cure when
    :func:`~debate_core.application.provider_credentials.missing_credential_cure` has one, as
    :func:`_with_cure` writes it.
    """
    selected = tuple(dict.fromkeys(status.provider for status in statuses))
    to_enable = tuple(name for name in selected if name in not_enabled)
    others = [name for name in selected if name not in not_enabled]
    if not others or any(name not in unbuilt for name in others):
        return NoProviderAdvice(NoProviderHint.SETTINGS, to_enable)
    if to_enable:
        return NoProviderAdvice(NoProviderHint.NOT_ENABLED_ONES, to_enable)
    if all(missing_credential_cure(name) is not None for name in others):
        return NoProviderAdvice(NoProviderHint.NONE)
    return NoProviderAdvice(NoProviderHint.NAMED_PROVIDERS)


def results_returned(
    statuses: Sequence[ProviderStatus], *, asked_together: Collection[str]
) -> dict[str, int]:
    """How many results each provider returned, by name, in the order the search first asked each.

    A provider in `asked_together` answered every query of the search from one call, and gave a result
    to each query it answered: it is counted once per distinct result, however many queries it went to
    (v1-e08-t19). Any other provider is counted per call, each call's results added up, as before. Every
    provider with a call is named, one that returned nothing with 0.
    """
    returned: dict[str, int] = {}
    distinct: dict[str, set[CandidateResult]] = {name: set() for name in asked_together}
    for status in statuses:
        results = status.response.results if status.response is not None else ()
        if status.provider in distinct:
            distinct[status.provider].update(results)
            returned[status.provider] = len(distinct[status.provider])
        else:
            returned[status.provider] = returned.get(status.provider, 0) + len(results)
    return returned


def _counted(statuses: Sequence[ProviderStatus], uncounted: Collection[str]) -> list[ProviderStatus]:
    """Every call but the `not_configured` ones of a provider in `uncounted`."""
    return [
        status
        for status in statuses
        if not (status.outcome is ProviderOutcome.NOT_CONFIGURED and status.provider in uncounted)
    ]


def _in_full(status: ProviderStatus) -> bool:
    """Whether the call answered, and its answer was not itself partial."""
    return (
        status.outcome is ProviderOutcome.OK and status.response is not None and not status.response.partial
    )


@dataclass(frozen=True)
class SearchTopics:
    """The debate topics a search may name, and the government providers each one enables (v1-e07-t07).

    Built by the composition root from the taxonomy's topic presets and the feed files' `search_topics`
    and `government_providers` (`config/feeds/`). A provider in
    :data:`~debate_core.application.settings.TOPIC_ENABLED_PROVIDERS` is asked only by a search on a
    topic whose entry here lists it; every other provider is untouched by topics.
    """

    known: tuple[str, ...] = ()
    """Every topic id `--topic` accepts, in the order a refusal lists them."""

    providers: Mapping[str, frozenset[str]] = field(default_factory=dict[str, frozenset[str]])
    """For each topic that enables any, the government providers a search on it asks, by name."""

    def check(self, topic_id: str | None) -> None:
        """Refuse a topic nobody configured, listing the ones there are; a search with none passes."""
        if topic_id is not None and topic_id not in self.known:
            raise UnknownExpansionChoice("topic", topic_id, self.known)

    def allows(self, name: str, topic_id: str | None) -> bool:
        """Whether a search on `topic_id` may ask `name`: always, unless `name` is enabled per topic."""
        if name not in _TOPIC_ENABLED:
            return True
        return topic_id is not None and name in self.providers.get(topic_id, frozenset())

    def refusal(self, name: str, topic_id: str | None) -> str:
        """Why a search on `topic_id` does not ask `name`, which :meth:`allows` refused."""
        if topic_id is None:
            return f"{name}: asked only for a search on a topic that lists it, and this search names no topic"
        return f"{name}: asked only for a search on a topic that lists it, and {topic_id} does not"


_TOPIC_ENABLED: Final = frozenset(name.value for name in TOPIC_ENABLED_PROVIDERS)

NO_TOPICS: Final = SearchTopics()
"""No topic is known and no government provider is enabled by one: what a search has unless given topics."""


def selected_providers(
    request: SearchRequest,
    enabled: Iterable[str],
    *,
    not_configured: Iterable[str] = (),
    topics: SearchTopics = NO_TOPICS,
) -> tuple[str, ...]:
    """The providers a search asks, by name: the ones the request names, or every enabled one.

    In the request's order, each once. A requested name that is not enabled stays in the
    selection, so the search reports it as not configured instead of silently asking fewer; so does
    a requested government provider its topic does not list.

    Unrequested, the selection is the enabled providers, then those enabled but not configured (a
    key is missing), each reported so; and of the government providers, only those the search's
    topic lists (:class:`SearchTopics`). A search with no topic asks none of them and reports none.
    """
    if request.providers is not None:
        return tuple(dict.fromkeys(request.providers))
    return tuple(
        name for name in dict.fromkeys((*enabled, *not_configured)) if topics.allows(name, request.topic_id)
    )


class FanOutStage:
    """Asks every selected provider every query, concurrently, under one overall deadline.

    A provider that answers several queries at once is asked them in one call (see the module's
    docstring); every other provider is asked each query in a call of its own.
    """

    def __init__(
        self,
        providers: DiscoveryProviders,
        *,
        clock: Clock,
        deadline_seconds: float,
        topics: SearchTopics = NO_TOPICS,
    ) -> None:
        if deadline_seconds <= 0:
            raise ValueError(f"deadline_seconds must be positive, got {deadline_seconds}")
        self._providers = providers
        self._clock = clock
        self._deadline_seconds = deadline_seconds
        self._topics = topics

    def selection(self, request: SearchRequest) -> tuple[str, ...]:
        """The providers `request` asks, by name (:func:`selected_providers` over these providers)."""
        return selected_providers(
            request,
            (provider.name for provider in self._providers.providers),
            not_configured=self._providers.not_configured,
            topics=self._topics,
        )

    def uncounted(self, request: SearchRequest) -> tuple[str, ...]:
        """The selected providers `request`'s status leaves out, by name, in selection order.

        Those missing only configuration, when the request names no provider or its list is
        configuration (`providers_named=False`), and its topic lists them: settings enable them but
        could not build them, a key or the email missing (v1-e07-t15), or do not enable them at all,
        which only a preset's list can select (v1-e07-t23). None when a person named the providers:
        each one missing is a missing answer.
        """
        if request.providers is not None and request.providers_named:
            return ()
        built = {provider.name for provider in self._providers.providers}
        return tuple(
            name
            for name in self.selection(request)
            if name not in built and self._topics.allows(name, request.topic_id)
        )

    def not_enabled(self, request: SearchRequest) -> tuple[str, ...]:
        """The selected providers settings do not enable, that `request`'s topic allows, in selection
        order (v1-e07-t24): each recorded with :data:`NOT_ENABLED_CURE`."""
        built = {provider.name for provider in self._providers.providers}
        return tuple(
            name
            for name in self._allowed(request)
            if name not in built and name not in self._providers.not_configured
        )

    def unbuilt(self, request: SearchRequest) -> tuple[str, ...]:
        """The selected providers settings enable but could not build, a key or the contact email
        missing, that `request`'s topic allows, in selection order (v1-e07-t24)."""
        return tuple(name for name in self._allowed(request) if name in self._providers.not_configured)

    def _allowed(self, request: SearchRequest) -> tuple[str, ...]:
        """The selected providers `request`'s topic allows, in selection order."""
        return tuple(name for name in self.selection(request) if self._topics.allows(name, request.topic_id))

    @property
    def deadline_seconds(self) -> float:
        """How long the whole fan-out may take."""
        return self._deadline_seconds

    def __repr__(self) -> str:
        return f"FanOutStage(deadline_seconds={self._deadline_seconds:g})"

    async def run(self, state: SearchState) -> SearchState:
        """Record one :class:`ProviderStatus` per (query, provider), and collect what was returned."""
        enabled = {provider.name: provider for provider in self._providers.providers}
        unbuilt = self._providers.not_configured
        topic_id = state.request.topic_id
        names = self.selection(state.request)
        calls = [(query, name) for query in state.queries for name in names]
        together: set[str] = set()
        finished: dict[int, ProviderStatus] = {}
        started = self._clock.now()
        deadline = asyncio.timeout(self._deadline_seconds)
        try:
            async with deadline, asyncio.TaskGroup() as group:
                for name in names:
                    indices = [index for index, (_, called) in enumerate(calls) if called == name]
                    provider = enabled.get(name)
                    if not self._topics.allows(name, topic_id):
                        reason = self._topics.refusal(name, topic_id)
                        for index in indices:
                            finished[index] = self._not_configured(name, calls[index][0], reason)
                    elif provider is None:
                        reason = _with_cure(name, unbuilt.get(name))
                        for index in indices:
                            finished[index] = self._not_configured(name, calls[index][0], reason)
                    elif isinstance(provider, MultiQuerySearchProvider):
                        if len(indices) > 1:
                            together.add(name)
                        group.create_task(self._record_each(finished, indices, provider, calls))
                    else:
                        for index in indices:
                            group.create_task(self._record(finished, index, provider, calls[index][0]))
        except TimeoutError:
            if not deadline.expired():
                raise
        statuses = tuple(
            finished[index] if index in finished else self._cut_off(name, query, started)
            for index, (query, name) in enumerate(calls)
        )
        candidates = tuple(
            candidate
            for status in statuses
            if status.response is not None
            for candidate in status.response.results
        )
        return state.evolve(
            provider_statuses=statuses, asked_together=frozenset(together), candidates=candidates
        )

    async def _record(
        self,
        finished: dict[int, ProviderStatus],
        index: int,
        provider: SearchProvider,
        query: ProviderQuery,
    ) -> None:
        finished[index] = await self._call(provider, query)

    async def _record_each(
        self,
        finished: dict[int, ProviderStatus],
        indices: Sequence[int],
        provider: MultiQuerySearchProvider,
        calls: Sequence[tuple[ProviderQuery, str]],
    ) -> None:
        """Ask `provider` every query at `indices` in one call, and record each query's answer."""
        queries = tuple(calls[index][0] for index in indices)
        statuses = await self._ask(provider.name, queries, lambda: provider.search_each(queries))
        finished.update(zip(indices, statuses, strict=True))

    async def _call(self, provider: SearchProvider, query: ProviderQuery) -> ProviderStatus:
        """Ask one provider one query; every way it can fail becomes a status, never an exception."""

        async def one() -> tuple[ProviderResponse, ...]:
            return (await provider.search(query),)

        (status,) = await self._ask(provider.name, (query,), one)
        return status

    async def _ask(
        self,
        name: str,
        queries: Sequence[ProviderQuery],
        ask: Callable[[], Awaitable[Sequence[ProviderResponse]]],
    ) -> tuple[ProviderStatus, ...]:
        """Make one call for `queries`: one status each, and every way the call can fail on each of them."""
        started = self._clock.now()
        try:
            responses = tuple(await ask())
        except ProviderTimedOut as error:
            return self._failed_each(name, queries, ProviderOutcome.TIMEOUT, str(error), started)
        except ProviderCircuitOpen as error:
            return self._failed_each(name, queries, ProviderOutcome.BREAKER_OPEN, str(error), started)
        except ProviderRateLimited as error:
            return self._failed_each(name, queries, ProviderOutcome.RATE_LIMITED, str(error), started)
        except ProviderError as error:
            return self._failed_each(name, queries, ProviderOutcome.ERROR, str(error), started)
        except Exception as error:
            reason = f"{name}: the provider raised {type(error).__name__}, which it should have translated"
            return self._failed_each(name, queries, ProviderOutcome.ERROR, reason, started)
        strangers = [response.provider for response in responses if response.provider != name]
        if strangers:
            reason = f"{name}: the provider answered as {strangers[0]!r}"
            return self._failed_each(name, queries, ProviderOutcome.ERROR, reason, started)
        if len(responses) != len(queries):
            reason = f"{name}: the provider answered {len(responses)} of {len(queries)} queries"
            return self._failed_each(name, queries, ProviderOutcome.ERROR, reason, started)
        elapsed_ms = self._elapsed_ms(started)
        return tuple(
            ProviderStatus(
                provider=name,
                query=query,
                outcome=ProviderOutcome.OK,
                elapsed_ms=elapsed_ms,
                response=response,
            )
            for query, response in zip(queries, responses, strict=True)
        )

    def _failed_each(
        self,
        name: str,
        queries: Sequence[ProviderQuery],
        outcome: ProviderOutcome,
        error: str,
        started: datetime,
    ) -> tuple[ProviderStatus, ...]:
        return tuple(self._failed(name, query, outcome, error, started) for query in queries)

    def _failed(
        self, name: str, query: ProviderQuery, outcome: ProviderOutcome, error: str, started: datetime
    ) -> ProviderStatus:
        return ProviderStatus(
            provider=name, query=query, outcome=outcome, elapsed_ms=self._elapsed_ms(started), error=error
        )

    def _cut_off(self, name: str, query: ProviderQuery, started: datetime) -> ProviderStatus:
        """A call still running when the deadline passed: cancelled there, and reported as a timeout."""
        reason = f"{name}: no answer before the search's {self._deadline_seconds:g}s deadline"
        return self._failed(name, query, ProviderOutcome.TIMEOUT, reason, started)

    @staticmethod
    def _not_configured(name: str, query: ProviderQuery, reason: str | None = None) -> ProviderStatus:
        return ProviderStatus(
            provider=name,
            query=query,
            outcome=ProviderOutcome.NOT_CONFIGURED,
            elapsed_ms=0.0,
            error=reason or f"{name}: not enabled in settings (providers.enabled); {NOT_ENABLED_CURE}",
        )

    def _elapsed_ms(self, started: datetime) -> float:
        return max((self._clock.now() - started).total_seconds() * 1000.0, 0.0)


def _with_cure(name: str, reason: str | None) -> str | None:
    """The registry's reason for an unbuilt provider, then what cures it, when anything does.

    None for a provider settings do not enable, which the fan-out names with :data:`NOT_ENABLED_CURE`.
    """
    cure = missing_credential_cure(name)
    if reason is None or cure is None:
        return reason
    return f"{reason}; {cure}"


class FederatedSearchService:
    """Runs a federated search through its four stages and stores what it found.

    `expand`, `normalize` and `rank` are the sibling tasks' stages and default to
    :class:`~debate_core.application.federated_search_types.PassThroughStage`; fan_out is this
    module's :class:`FanOutStage` over `providers`, under `deadline_seconds`.
    """

    def __init__(
        self,
        providers: DiscoveryProviders,
        searches: SearchRepository,
        *,
        clock: Clock,
        ids: IdGenerator,
        deadline_seconds: float = DEFAULT_DEADLINE_SECONDS,
        expand: SearchStage | None = None,
        normalize: SearchStage | None = None,
        rank: SearchStage | None = None,
        topics: SearchTopics = NO_TOPICS,
    ) -> None:
        self._providers = providers
        self._searches = searches
        self._clock = clock
        self._ids = ids
        self._topics = topics
        self._fan_out = FanOutStage(providers, clock=clock, deadline_seconds=deadline_seconds, topics=topics)
        self._pipeline = SearchPipeline(
            expand=PassThroughStage() if expand is None else expand,
            fan_out=self._fan_out,
            normalize=PassThroughStage() if normalize is None else normalize,
            rank=PassThroughStage() if rank is None else rank,
        )

    @property
    def pipeline(self) -> SearchPipeline:
        """The stages this service runs, in order."""
        return self._pipeline

    async def search(self, request: SearchRequest) -> SearchOutcome:
        """Run every stage, store the search with its per-provider record and ranking, and return it.

        Never raises because a provider failed: the outcome says which providers answered, and the
        stored status is PARTIAL or FAILED accordingly.
        """
        self._topics.check(request.topic_id)
        created_at = self._clock.now()
        state = SearchState.start(self._ids.new_id(), request)
        for _, stage in self._pipeline.stages:
            state = await stage.run(state)
        uncounted = self._fan_out.uncounted(request)
        search = Search(
            search_id=state.search_id,
            owner_id=request.owner_id,
            organization_id=request.organization_id,
            query=request.query,
            filters=request.filters,
            provider_set=self._fan_out.selection(request),
            status=search_status(state.provider_statuses, uncounted=uncounted),
            expansion=state.expansion,
            created_at=created_at,
            updated_at=self._clock.now(),
        )
        stored = await self._searches.save(search)
        await self._searches.save_provider_statuses(stored.search_id, state.provider_statuses)
        await self._searches.save_results(stored.search_id, state.results)
        return SearchOutcome(
            search=stored,
            provider_statuses=state.provider_statuses,
            candidates=state.candidates,
            results=state.results,
            provider_health=self._providers.health(),
            ranked_candidates=state.ranked_candidates,
            articles=state.articles,
            further_ranked=state.further_ranked,
            left_out_for_age=state.left_out_for_age,
            uncounted=uncounted,
            asked_together=state.asked_together,
            not_enabled=self._fan_out.not_enabled(request),
            unbuilt=self._fan_out.unbuilt(request),
        )
