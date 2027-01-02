"""What a federated search is asked, what it passes between its stages, and what it answers.

A federated search (E08) is four stages run in a fixed order over one value, :class:`SearchState`:

1. **expand** — turn the request into the queries to ask, by debate argument and need
   (:mod:`debate_core.application.query_expansion`, v1-e08-t04);
2. **fan_out** — ask every selected provider every query, concurrently, under one deadline, and
   record how each call ended (:mod:`debate_core.application.federated_search`, this task);
3. **normalize** — collapse what the providers returned into distinct sources, `merged_candidates`
   (:mod:`debate_core.application.federated_dedupe`, v1-e08-t02);
4. **rank** — order them by explainable features, `ranked_candidates`
   (:mod:`debate_core.application.federated_ranking`, v1-e08-t03).

Each stage is a :class:`SearchStage`: it takes the state and returns the next one. The stages that
belong to sibling tasks default to :class:`PassThroughStage`, which returns the state unchanged, so
the pipeline runs end to end today and a later task plugs its stage in rather than editing the
orchestration. A stage that needs to hand something new to the next one (deduplicated candidates,
say) adds a field to :class:`SearchState` with a default; the stages that do not read it are
untouched.

Stages after fan_out leave `provider_statuses` as fan_out wrote them: the search's status and its
stored record are taken from them.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from enum import StrEnum
from typing import TYPE_CHECKING, Protocol, Self, runtime_checkable

from pydantic import Field, model_validator

from debate_core.domain import (
    Article,
    DomainModel,
    NonEmptyText,
    Search,
    SearchFilters,
    SearchResult,
    SearchStatus,
    Ulid,
)
from debate_core.domain.base import ORGANIZATION_ID_FIELD, OWNER_ID_FIELD
from debate_core.domain.discovery import CandidateResult, ProviderHealth, ProviderQuery, ProviderStatus
from debate_core.domain.search import SearchExpansion

if TYPE_CHECKING:
    from debate_core.application.federated_dedupe import MergedCandidate
    from debate_core.application.federated_ranking import RankedCandidate

__all__ = [
    "ExpansionRequest",
    "PassThroughStage",
    "SearchOutcome",
    "SearchPipeline",
    "SearchRequest",
    "SearchStage",
    "SearchState",
    "StageName",
    "StagesInOrder",
]


class ExpansionRequest(DomainModel):
    """Which argument and need to expand a search's query by (`--argument`, `--need`).

    `argument` and `need` are taken as typed: the expand stage resolves them against the taxonomy,
    aliases included, and refuses one it does not know with the valid choices.
    """

    argument: NonEmptyText = Field(description="The argument's id or an alias: `politics-da`, `ptx`.")
    need: NonEmptyText = Field(description="The need's id or an alias: `link`, `uq`, `at`.")
    topic_id: NonEmptyText | None = Field(
        default=None,
        description=(
            "The search's topic, whose preset's variables fill the templates, such as {topic}; a topic only "
            "a feed file names has none, and the expansion says so (v1-e08-t13)."
        ),
    )
    variables: dict[str, NonEmptyText] = Field(
        default_factory=dict[str, NonEmptyText],
        description="Values for the templates' variables, such as topic and bill; never query.",
    )
    use_model: bool = Field(
        default=False,
        description=(
            "Also ask a model for extra queries (`--expand-llm`). Off unless asked for, and never "
            "needed: the templates' queries are asked whatever the model does."
        ),
    )

    @model_validator(mode="after")
    def _check_query_is_the_searchs(self) -> Self:
        if "query" in self.variables:
            raise ValueError("variables cannot set query: it is the search's own query")
        return self


class SearchRequest(DomainModel):
    """One federated search, as a person asked for it."""

    query: NonEmptyText = Field(description="The query text as the user entered it.")
    filters: SearchFilters = Field(
        default_factory=SearchFilters, description="Date window, source types, language and result cap."
    )
    providers: tuple[NonEmptyText, ...] | None = Field(
        default=None,
        description=(
            "The providers to ask, by settings name, in this order; None asks every enabled provider. "
            "A name settings do not enable is reported as not configured, not dropped."
        ),
    )
    providers_named: bool = Field(
        default=True,
        exclude_if=lambda named: named,
        description=(
            "Whether `providers` are names a person asked for (`search --providers`): one missing only "
            "configuration (not enabled, or enabled without its key or the email) is then a missing answer, "
            "and the search is PARTIAL. False for a list that is configuration, such as a daily preset's: "
            "such a provider is named with its cure and left out of the status (v1-e07-t15, v1-e07-t23). "
            "Left out of the JSON when True, so a request without it serializes as before."
        ),
    )
    expansion: ExpansionRequest | None = Field(
        default=None,
        description="The argument and need to expand the query by; None asks the query as typed.",
    )
    queries: tuple[NonEmptyText, ...] = Field(
        default=(),
        exclude_if=lambda queries: not queries,
        description=(
            "The queries to ask in place of `query`, in order: `find`'s reading of its sentence "
            "(v1-e08-t31), whose `query` is the sentence itself. Empty asks `query`. Never with "
            "`expansion`. Left out of the JSON when empty, so a request without them serializes as before."
        ),
    )
    topic_id: NonEmptyText | None = Field(
        default=None,
        exclude_if=lambda topic_id: topic_id is None,
        description=(
            "The debate topic the search is for (`--topic`), such as policy-2026-27-nhi; it decides which "
            "government providers are asked (v1-e07-t07). None asks none of them. Left out of the JSON "
            "when None, so a request without one serializes as before."
        ),
    )
    leave_out_older: bool = Field(
        default=False,
        exclude_if=lambda leave_out: not leave_out,
        description=(
            "Whether an article older than `filters.since` that a source sent anyway is left out of the "
            "ranking and counted: `find --since` (v1-e43-t16). Left out of the JSON when False, so a request "
            "without it serializes as before."
        ),
    )
    owner_id: Ulid | None = Field(default=None, description=OWNER_ID_FIELD)
    organization_id: Ulid | None = Field(default=None, description=ORGANIZATION_ID_FIELD)

    @model_validator(mode="after")
    def _check_providers_name_someone(self) -> Self:
        if self.providers is not None and not self.providers:
            raise ValueError("providers names at least one provider; leave it out to ask every enabled one")
        return self

    @model_validator(mode="after")
    def _check_one_way_to_the_queries(self) -> Self:
        if self.queries and self.expansion is not None:
            raise ValueError("a search asks its own queries or its expansion's, not both")
        return self

    @model_validator(mode="after")
    def _check_one_topic(self) -> Self:
        expanded = self.expansion.topic_id if self.expansion is not None else None
        if self.topic_id is not None and expanded is not None and expanded != self.topic_id:
            raise ValueError(
                f"the search's topic {self.topic_id!r} and its expansion's topic {expanded!r} differ"
            )
        return self


@dataclass(frozen=True, slots=True)
class SearchState:
    """Everything one search has worked out so far, handed from stage to stage.

    Immutable: a stage returns a new state (:meth:`evolve`) rather than changing the one it was
    given, so what a stage saw is still there to inspect after it ran.
    """

    search_id: Ulid
    """The id the search will be stored under, minted before the first stage runs."""

    request: SearchRequest
    """What was asked."""

    queries: tuple[ProviderQuery, ...]
    """What every provider will be asked. Starts as the request's own queries, or its query when it gives
    none; expand may change it."""

    expansion: SearchExpansion | None = None
    """How expand turned the request into `queries`, stored with the search; None when it did not."""

    provider_statuses: tuple[ProviderStatus, ...] = ()
    """How each call ended, query by query and provider by provider. Written by fan_out."""

    asked_together: frozenset[str] = frozenset()
    """The providers fan_out asked several of the search's queries in one call (a
    `MultiQuerySearchProvider` on a search of more than one query), by name. The rank stage reads it:
    such a provider's order is one order over the whole search (v1-e08-t29)."""

    candidates: tuple[CandidateResult, ...] = ()
    """What the providers that answered returned, in the order of `provider_statuses`."""

    merged_candidates: tuple[MergedCandidate, ...] = ()
    """`candidates` collapsed into one entry per distinct source, by the normalize stage."""

    ranked_candidates: tuple[RankedCandidate, ...] = ()
    """`merged_candidates` in rank order, each with its features and explanation, by the rank stage."""

    further_ranked: tuple[RankedCandidate, ...] = ()
    """The ranking past the request's `max_results`, numbered on from `ranked_candidates` (v1-e43-t13).
    Nothing matches these to Articles, stores them or shows them."""

    left_out_for_age: int = 0
    """How many articles the rank stage left out because the request asked it to
    (:attr:`SearchRequest.leave_out_older`)."""

    results: tuple[SearchResult, ...] = ()
    """The ranking as stored with the search: one SearchResult per ranked candidate that has an
    Article. Empty until a stage registers ranked candidates as Articles (v1-e08-t05)."""

    articles: tuple[Article, ...] = ()
    """The Article each of `results` names, in the same order: a stored one, or the discovery-only one
    the search registered (v1-e08-t05)."""

    @classmethod
    def start(cls, search_id: Ulid, request: SearchRequest) -> SearchState:
        """The state before any stage: the request's own queries, or its one query, under its own filters."""
        return cls(
            search_id=search_id,
            request=request,
            queries=tuple(
                ProviderQuery(query=query, filters=request.filters)
                for query in (request.queries or (request.query,))
            ),
        )

    def evolve(
        self,
        *,
        queries: tuple[ProviderQuery, ...] | None = None,
        expansion: SearchExpansion | None = None,
        provider_statuses: tuple[ProviderStatus, ...] | None = None,
        asked_together: frozenset[str] | None = None,
        candidates: tuple[CandidateResult, ...] | None = None,
        merged_candidates: tuple[MergedCandidate, ...] | None = None,
        ranked_candidates: tuple[RankedCandidate, ...] | None = None,
        further_ranked: tuple[RankedCandidate, ...] | None = None,
        left_out_for_age: int | None = None,
        results: tuple[SearchResult, ...] | None = None,
        articles: tuple[Article, ...] | None = None,
    ) -> SearchState:
        """A copy with the given fields replaced; `search_id` and `request` never change."""
        return dataclasses.replace(
            self,
            queries=self.queries if queries is None else queries,
            expansion=self.expansion if expansion is None else expansion,
            provider_statuses=self.provider_statuses if provider_statuses is None else provider_statuses,
            asked_together=self.asked_together if asked_together is None else asked_together,
            candidates=self.candidates if candidates is None else candidates,
            merged_candidates=self.merged_candidates if merged_candidates is None else merged_candidates,
            ranked_candidates=self.ranked_candidates if ranked_candidates is None else ranked_candidates,
            further_ranked=self.further_ranked if further_ranked is None else further_ranked,
            left_out_for_age=self.left_out_for_age if left_out_for_age is None else left_out_for_age,
            results=self.results if results is None else results,
            articles=self.articles if articles is None else articles,
        )


@runtime_checkable
class SearchStage(Protocol):
    """One step of a federated search: takes the state so far and returns the next one."""

    async def run(self, state: SearchState) -> SearchState:
        """Do this stage's work and return the new state."""
        ...


class PassThroughStage:
    """The stage that changes nothing: the default for every stage a sibling task delivers."""

    async def run(self, state: SearchState) -> SearchState:
        return state

    def __repr__(self) -> str:
        return "PassThroughStage()"


class StagesInOrder:
    """Several stages run one after another in one slot of the pipeline.

    The search command's rank slot is the ranking and then the Article matching that turns the
    ranking into stored results (v1-e08-t05): two steps that belong to one stage, because matching
    reads nothing but what ranking just wrote.
    """

    def __init__(self, *stages: SearchStage) -> None:
        if not stages:
            raise ValueError("StagesInOrder runs at least one stage")
        self._stages = stages

    @property
    def stages(self) -> tuple[SearchStage, ...]:
        """The stages, in the order they run."""
        return self._stages

    def __repr__(self) -> str:
        return f"StagesInOrder({', '.join(repr(stage) for stage in self._stages)})"

    async def run(self, state: SearchState) -> SearchState:
        for stage in self._stages:
            state = await stage.run(state)
        return state


class StageName(StrEnum):
    """The four stages, in the order they run."""

    EXPAND = "expand"
    FAN_OUT = "fan_out"
    NORMALIZE = "normalize"
    RANK = "rank"


@dataclass(frozen=True, slots=True, kw_only=True)
class SearchPipeline:
    """The four stages of a federated search, one per :class:`StageName`, run in that order."""

    expand: SearchStage = field(default_factory=PassThroughStage)
    fan_out: SearchStage
    normalize: SearchStage = field(default_factory=PassThroughStage)
    rank: SearchStage = field(default_factory=PassThroughStage)

    @property
    def stages(self) -> tuple[tuple[StageName, SearchStage], ...]:
        """Each stage under its name, in the order they run: expand, fan_out, normalize, rank."""
        return (
            (StageName.EXPAND, self.expand),
            (StageName.FAN_OUT, self.fan_out),
            (StageName.NORMALIZE, self.normalize),
            (StageName.RANK, self.rank),
        )


@dataclass(frozen=True, slots=True)
class SearchOutcome:
    """What a federated search produced: the stored record and what each stage left behind.

    `provider_statuses` names every call and how it ended, so the CLI can say "partial: OpenAlex
    timed out" rather than quietly showing fewer results. `provider_health` is each enabled
    provider's record just after the search, for the status footer. `ranked_candidates` is the
    ranking with its features and explanations, for the table and the JSON output; `results` is the
    part of it stored with the search, one per ranked candidate that has an Article, and `articles`
    the Article each of those names, in the same order.
    """

    search: Search
    provider_statuses: tuple[ProviderStatus, ...]
    candidates: tuple[CandidateResult, ...]
    results: tuple[SearchResult, ...]
    provider_health: tuple[ProviderHealth, ...]
    ranked_candidates: tuple[RankedCandidate, ...] = ()
    articles: tuple[Article, ...] = ()
    further_ranked: tuple[RankedCandidate, ...] = ()
    """What the search found and ranked past its `max_results`: neither stored nor shown. Only the walk of
    `find` and `search --auto-cut` reads it, to go on past articles that can't be read
    (:func:`~debate_core.application.batch_cut_service.further_candidates`, v1-e43-t13)."""
    left_out_for_age: int = 0
    """How many older articles the sources sent that the ranking left out, when the request asked for that
    (:attr:`SearchRequest.leave_out_older`). It can't count what a source didn't send (v1-e43-t16)."""
    uncounted: tuple[str, ...] = ()
    """The providers left out of the status, missing only configuration, that no person named: enabled
    but unbuilt, a key or the email missing (v1-e07-t15), or a preset's provider settings do not enable
    (v1-e07-t23). Each is still in `provider_statuses`, `not_configured`, with its cure."""
    not_enabled: tuple[str, ...] = ()
    """The selected providers settings do not enable, that the search's topic allows: each in
    `provider_statuses`, `not_configured`, with `enable it in providers.enabled` (v1-e07-t24)."""
    unbuilt: tuple[str, ...] = ()
    """The selected providers settings enable but could not build, a key or the contact email missing,
    that the search's topic allows: each in `provider_statuses`, `not_configured`, with its reason and
    cure (v1-e07-t24)."""
    asked_together: frozenset[str] = frozenset()
    """The providers fan_out asked several of the search's queries in one call, as the state names them
    (:attr:`SearchState.asked_together`): what each returned is counted once per work, not once per query
    (:func:`~debate_core.application.federated_search.results_returned`, v1-e08-t19)."""

    @property
    def status(self) -> SearchStatus:
        """COMPLETE, PARTIAL or FAILED, as stored on the search."""
        return self.search.status
