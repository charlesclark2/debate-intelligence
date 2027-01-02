"""Federated ranking: one transparent score per source, and the reasons for it (v1-e08-t03).

The rank stage of a federated search (:class:`FederatedRankStage`) orders `merged_candidates` into
`ranked_candidates`. Each :class:`RankedCandidate` carries its eight features
(:mod:`debate_core.application.federated_ranking_features`), how much each contributed, the total
and a sentence a debater can read. No model is called and nothing is fetched: the order is a pure
function of what the providers returned, the query and the weight table.

## The weight table

`config/federated_ranking.yaml` (:data:`FEDERATED_RANKING_CONFIG_PATH`), loaded by
:func:`load_federated_ranking_config`. Every number that decides an order is in it: the eight
weights, BM25's `k1` and `b`, the recency half-life, the citation saturation, the value of each
source type, the providers whose own order counts as relevance and the explanation's two settings.
The table names categories of source, never an outlet, and there is no list of publishers: the only
thing that removes a result is the user's own filter. A table that is missing a key, has one it
does not know, or holds a value the ranking cannot use (a negative weight, `b` above 1, every
weight 0) is refused when it is loaded, naming the key.

## The score

`total = sum(weight[f] * value[f])` over the features whose value is known. An unknown feature
contributes 0 and is not mentioned in the explanation: "no provider said" is not "no".

Recency is unknown for every result of a search whose age does not count (:func:`recency_counts`,
v1-e08-t24): one expanded by argument and need with no `--since`, where every query was asked with
a window longer than `recency.counts_within_days` or with none. On v1-e08-t14's labelled NHI link
search, whose queries all ask five years, the half-life lifted results from last week above the ones
the coach marked relevant.

Provider relevance (v1-e08-t29) is known only where a provider the table lists under
`provider_relevance.providers` answered the search's several queries from one call (the fan-out's
`asked_together`): every `--argument`/`--need` search and daily, whose OpenAlex queries go out joined
in one relevance-sorted request. A typed one-query search, and a provider asked one query at a time,
leave it unknown for every result. On the two labelled crossed searches BM25 over the union of every
query's words scored the coach's relevant rows barely above the rest (means 0.595 against 0.536 and
0.594 against 0.576), while OpenAlex's joined order held them near its top; at the table's weight
the replay put both above provider order (0.459 to 0.779, 0.568 to 0.691) and left v1-e08-t05's
per-query search where it was (0.767).

## The order

1. The user's filters first: `source_types` (when it names any), then BM25 is scaled over what is
   left, so a filtered-out result never sets the scale.
2. Total score, highest first.
3. Ties: `published_at`, newest first, undated last; then `canonical_url`, or `url` for a source
   with no canonical form, ascending.
4. Numbered from 1. The first `max_results` are the search's `ranked_candidates`: what is shown and
   stored. The rest go on in the same order, and the same numbers, as `further_ranked`, which only
   `find`'s and `search --auto-cut`'s walk reads (v1-e43-t13).

Identical inputs and table give an identical order, whatever order the candidates came in.
The date window is not applied again here: the adapters pass it to the providers. An undated result
stays in, with its recency unknown.

## The explanation

The largest contributions, largest first, at most `explanation.max_features` of them; a tie between
two goes to the one earlier in :data:`~debate_core.application.federated_ranking_features.FEATURE_NAMES`.
Each feature has one phrase:

| Feature | Phrase |
|---|---|
| bm25 | "strong term match" at or above `strong_term_match`, "some term match" below it |
| recency | "recent (3 days)" under 60 days, "published 4 months ago" under two years, then years |
| source_type | "scholarly source", "government source", "think-tank source", "news source", "other source" |
| peer_reviewed | none: it is always unknown; the task that reads a provider's field adds one |
| open_access | "open access" |
| citations | "cited once", "cited 1,204 times" |
| provider_agreement | "found by 3 providers" |
| provider_relevance | "ranked 3rd by openalex" |

A result to which no feature contributed reads "no feature contributed to the score".

## What is stored

:func:`search_result_for` builds the :class:`~debate_core.domain.SearchResult` a search stores for a
ranked candidate once it has an Article: the rank, the total, the raw BM25 as `lexical_score`, all
eight features (an unknown one as None) and the explanation. Registering ranked candidates as
Articles, without fetching them, is v1-e08-t05's (PM ruling 2026-10-22), so this stage leaves
`results` empty.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import datetime
from pathlib import Path
from typing import Annotated, Final, Self

import yaml
from pydantic import Field, ValidationError, field_validator, model_validator

from debate_core.application.age_limit import leave_out_older
from debate_core.application.federated_dedupe import MergedCandidate
from debate_core.application.federated_ranking_features import (
    FEATURE_NAMES,
    FeatureVector,
    RecordKey,
    age_in_days,
    bm25_scores,
    citations,
    document_tokens,
    open_access,
    peer_reviewed,
    provider_agreement,
    provider_relevance,
    query_terms,
    recency,
    relevance_places,
    source_type_value,
)
from debate_core.application.federated_search_types import SearchState
from debate_core.application.ports.providers import Clock
from debate_core.application.settings import ConfigurationError
from debate_core.domain import DomainModel, NonEmptyText, SearchFilters, SearchResult, Ulid
from debate_core.domain.discovery import ProviderOutcome
from debate_core.domain.enums import SourceType
from debate_core.domain.search import SearchExpansion

__all__ = [
    "FEDERATED_RANKING_CONFIG_PATH",
    "Bm25Parameters",
    "CitationParameters",
    "ExplanationParameters",
    "FeatureWeights",
    "FederatedRankStage",
    "FederatedRankingConfig",
    "InvalidFederatedRankingConfig",
    "ProviderRelevanceParameters",
    "RankedCandidate",
    "RecencyParameters",
    "load_federated_ranking_config",
    "parse_federated_ranking_config",
    "rank_every_merged_candidate",
    "rank_merged_candidates",
    "recency_counts",
    "search_result_for",
]

FEDERATED_RANKING_CONFIG_PATH: Final = Path("config/federated_ranking.yaml")
"""The committed weight table, relative to the repository root (and to an installed build's
bundled `config/`, which `scripts/stamp_build.py` copies whole)."""


class InvalidFederatedRankingConfig(ConfigurationError):
    """The weight table could not be read, or holds a value the ranking cannot use."""


# ---------------------------------------------------------------------------------------------
# The weight table
# ---------------------------------------------------------------------------------------------


class FeatureWeights(DomainModel):
    """How much each feature counts. Any non-negative number; at least one must be above 0."""

    bm25: float = Field(ge=0)
    recency: float = Field(ge=0)
    source_type: float = Field(ge=0)
    peer_reviewed: float = Field(ge=0)
    open_access: float = Field(ge=0)
    citations: float = Field(ge=0)
    provider_agreement: float = Field(ge=0)
    provider_relevance: float = Field(ge=0)

    @model_validator(mode="after")
    def _check_something_counts(self) -> Self:
        if not any(self.weight_of(name) for name in FEATURE_NAMES):
            raise ValueError("every weight is 0, so every result would score the same")
        return self

    def weight_of(self, feature: str) -> float:
        """The weight of one of :data:`FEATURE_NAMES`."""
        weight: float = getattr(self, feature)
        return weight


class Bm25Parameters(DomainModel):
    """Okapi BM25's term-frequency saturation `k1` and length normalization `b`."""

    k1: float = Field(ge=0)
    b: float = Field(ge=0, le=1)


class RecencyParameters(DomainModel):
    """Recency without a date window: the age at which a result scores 0.5; and the longest
    expanded-query window in which age still counts (see :func:`recency_counts`)."""

    half_life_days: float = Field(gt=0)
    counts_within_days: int = Field(ge=1)


class CitationParameters(DomainModel):
    """The citation count at which the citations feature reaches 1."""

    saturation: int = Field(ge=1)


class ProviderRelevanceParameters(DomainModel):
    """The providers whose own order is a relevance order over a search they answered from one call."""

    providers: tuple[NonEmptyText, ...] = Field(
        description="Provider names, as settings name them; an empty list leaves the feature unknown."
    )


class ExplanationParameters(DomainModel):
    """How many contributions an explanation names, and what counts as a strong term match."""

    max_features: int = Field(ge=1)
    strong_term_match: float = Field(gt=0, le=1)


class FederatedRankingConfig(DomainModel):
    """The whole weight table, as `config/federated_ranking.yaml` writes it."""

    weights: FeatureWeights
    bm25: Bm25Parameters
    recency: RecencyParameters
    citations: CitationParameters
    source_type_values: dict[SourceType, Annotated[float, Field(ge=0, le=1)]]
    provider_relevance: ProviderRelevanceParameters
    explanation: ExplanationParameters

    @field_validator("source_type_values")
    @classmethod
    def _check_every_category_has_a_value(cls, values: dict[SourceType, float]) -> dict[SourceType, float]:
        missing = [source_type.value for source_type in SourceType if source_type not in values]
        if missing:
            raise ValueError(f"every source type needs a value; missing: {', '.join(missing)}")
        return values


def _field_of(error: ValidationError) -> str:
    """The dotted key of the first problem pydantic found, as the table spells it."""
    return ".".join(str(part) for part in error.errors()[0]["loc"] if part != "[key]")


def parse_federated_ranking_config(text: str, *, source: str) -> FederatedRankingConfig:
    """Read a weight table from YAML text; `source` names it in a refusal."""
    try:
        document: object = yaml.safe_load(text)
    except yaml.YAMLError:
        raise InvalidFederatedRankingConfig(f"{source} is not valid YAML", source=source) from None
    if not isinstance(document, dict):
        raise InvalidFederatedRankingConfig(f"{source} must be a mapping of sections", source=source)
    try:
        return FederatedRankingConfig.model_validate(document)
    except ValidationError as invalid:
        field = _field_of(invalid)
        reason = invalid.errors()[0]["msg"]
        raise InvalidFederatedRankingConfig(
            f"{source}: {field}: {reason}", field=field, source=source
        ) from None


def load_federated_ranking_config(path: Path) -> FederatedRankingConfig:
    """Load the weight table at `path` (the committed one is :data:`FEDERATED_RANKING_CONFIG_PATH`)."""
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as unreadable:
        raise InvalidFederatedRankingConfig(
            f"{path} could not be read: {unreadable.strerror}", source=str(path)
        ) from None
    return parse_federated_ranking_config(text, source=str(path))


# ---------------------------------------------------------------------------------------------
# Ranked candidates
# ---------------------------------------------------------------------------------------------


class RankedCandidate(DomainModel):
    """One source in its place in a ranking, with every number that put it there."""

    candidate: MergedCandidate = Field(description="The source, as deduplication merged it.")
    rank: int = Field(ge=1, description="1-based position in the ranking.")
    total_score: float = Field(description="The sum of the contributions.")
    lexical_score: float | None = Field(
        description="Raw BM25 against the query terms, before scaling; None when the query has no terms."
    )
    features: dict[str, float | None] = Field(
        description="The eight features by name, each between 0 and 1, or None when unknown."
    )
    contributions: dict[str, float] = Field(
        description="Each feature's weight times its value; 0 for an unknown feature."
    )
    explanation: str = Field(description="The largest contributions, in words.")

    @model_validator(mode="after")
    def _check_the_eight_features_are_named(self) -> Self:
        if list(self.features) != list(FEATURE_NAMES):
            raise ValueError(f"features must name {FEATURE_NAMES} in order, not {tuple(self.features)}")
        if list(self.contributions) != list(FEATURE_NAMES):
            raise ValueError(
                f"contributions must name {FEATURE_NAMES} in order, not {tuple(self.contributions)}"
            )
        return self


def search_result_for(ranked: RankedCandidate, *, search_id: Ulid, article_id: Ulid) -> SearchResult:
    """The record a search stores for a ranked candidate, once `article_id` names its Article."""
    return SearchResult(
        search_id=search_id,
        article_id=article_id,
        rank=ranked.rank,
        total_score=ranked.total_score,
        lexical_score=ranked.lexical_score,
        source_quality_features=dict(ranked.features),
        explanation=ranked.explanation,
        providers=ranked.candidate.providers,
    )


# ---------------------------------------------------------------------------------------------
# Explanations
# ---------------------------------------------------------------------------------------------

_SOURCE_TYPE_PHRASES: Final[Mapping[SourceType, str]] = {
    SourceType.SCHOLARLY: "scholarly source",
    SourceType.GOVERNMENT: "government source",
    SourceType.THINK_TANK: "think-tank source",
    SourceType.NEWS: "news source",
    SourceType.OTHER: "other source",
}

_RECENT_DAYS: Final = 60
_MONTHS_UNTIL_DAYS: Final = 730
_DAYS_PER_MONTH: Final = 30
_DAYS_PER_YEAR: Final = 365

NOTHING_CONTRIBUTED: Final = "no feature contributed to the score"


def _recency_phrase(days: int) -> str:
    if days == 0:
        return "recent (today)"
    if days < _RECENT_DAYS:
        return f"recent ({days} day{'' if days == 1 else 's'})"
    if days < _MONTHS_UNTIL_DAYS:
        return f"published {days // _DAYS_PER_MONTH} months ago"
    return f"published {days // _DAYS_PER_YEAR} years ago"


_ORDINAL_SUFFIXES: Final[Mapping[int, str]] = {1: "st", 2: "nd", 3: "rd"}
_TEENS: Final = range(11, 14)


def _ordinal(number: int) -> str:
    """`1st`, `2nd`, `3rd`, `4th`, `11th`, `12th`, `13th`, `21st`, `111th`."""
    suffix = "th" if number % 100 in _TEENS else _ORDINAL_SUFFIXES.get(number % 10, "th")
    return f"{number}{suffix}"


def _phrase(
    feature: str,
    value: float,
    candidate: MergedCandidate,
    *,
    reference: datetime,
    config: FederatedRankingConfig,
    place: tuple[str, int] | None,
) -> str:
    """The words for one feature that contributed. Only called for a known, positive contribution."""
    match feature:
        case "bm25":
            return "strong term match" if value >= config.explanation.strong_term_match else "some term match"
        case "recency":
            return _recency_phrase(age_in_days(candidate.published_at, reference) or 0)
        case "source_type":
            return _SOURCE_TYPE_PHRASES[candidate.source_type]
        case "open_access":
            return "open access"
        case "citations":
            count = candidate.citation_count or 0
            return "cited once" if count == 1 else f"cited {count:,} times"
        case "provider_agreement":
            return f"found by {len(candidate.providers)} providers"
        case "provider_relevance" if place is not None:
            provider, position = place
            return f"ranked {_ordinal(position)} by {provider}"
        case _:
            raise ValueError(f"no phrase for feature {feature!r}")


def _explanation(
    candidate: MergedCandidate,
    vector: FeatureVector,
    contributions: Mapping[str, float],
    *,
    reference: datetime,
    config: FederatedRankingConfig,
    place: tuple[str, int] | None,
) -> str:
    values = vector.as_dict()
    contributing = sorted(
        (name for name in FEATURE_NAMES if contributions[name] > 0),
        key=lambda name: (-contributions[name], FEATURE_NAMES.index(name)),
    )[: config.explanation.max_features]
    phrases = [
        _phrase(name, values[name] or 0.0, candidate, reference=reference, config=config, place=place)
        for name in contributing
    ]
    return ", ".join(phrases) if phrases else NOTHING_CONTRIBUTED


# ---------------------------------------------------------------------------------------------
# Ranking
# ---------------------------------------------------------------------------------------------


def _order_key(candidate: MergedCandidate, total: float) -> tuple[float, bool, float, str]:
    """Highest total first; then newest first, undated last; then canonical URL, or URL, ascending."""
    published = candidate.published_at
    return (
        -total,
        published is None,
        -published.timestamp() if published is not None else 0.0,
        candidate.canonical_url or candidate.url,
    )


def recency_counts(
    expansion: SearchExpansion | None, filters: SearchFilters, *, counts_within_days: int
) -> bool:
    """Whether a result's age counts in this search's ranking (v1-e08-t24).

    It does not when the request sets no `since` and every query the search expanded into was asked
    with a window longer than `counts_within_days`, or with none (any age). Those windows are the
    coach's word that evidence that old is as good as new: a link may be five years old, an impact
    any age. A person's own `since` (and `daily`'s), any query whose window is at most
    `counts_within_days` (uniqueness's year, the politics DA's 30-day templates) and a search that
    was not expanded keep recency as it was.
    """
    if filters.since is not None or expansion is None:
        return True
    return any(
        query.recency_days is not None and query.recency_days <= counts_within_days
        for query in expansion.queries
    )


def rank_merged_candidates(
    candidates: Sequence[MergedCandidate],
    *,
    queries: Sequence[str],
    filters: SearchFilters,
    answered_providers: int,
    now: datetime,
    config: FederatedRankingConfig,
    expansion: SearchExpansion | None = None,
    places: Mapping[RecordKey, int] | None = None,
) -> tuple[RankedCandidate, ...]:
    """The first `max_results` of :func:`rank_every_merged_candidate`: the ranking a search keeps."""
    return rank_every_merged_candidate(
        candidates,
        queries=queries,
        filters=filters,
        answered_providers=answered_providers,
        now=now,
        config=config,
        expansion=expansion,
        places=places,
    )[: filters.max_results]


def rank_every_merged_candidate(
    candidates: Sequence[MergedCandidate],
    *,
    queries: Sequence[str],
    filters: SearchFilters,
    answered_providers: int,
    now: datetime,
    config: FederatedRankingConfig,
    expansion: SearchExpansion | None = None,
    places: Mapping[RecordKey, int] | None = None,
) -> tuple[RankedCandidate, ...]:
    """Score, order and explain every one of `candidates`, uncapped (see the module docstring).

    `queries` is every query asked (the expanded ones too), `answered_providers` the number of
    distinct providers that answered, and `now` the time recency is measured from when the
    filters set no `until`. `expansion` is how the search was expanded, None for a typed search:
    when :func:`recency_counts` says age does not count, recency is unknown for every result.
    `places` is each record's best place in the order of a provider whose order counts as relevance
    (:func:`~debate_core.application.federated_ranking_features.relevance_places`); None, or empty,
    leaves provider relevance unknown for every result.
    """
    kept = [
        candidate
        for candidate in candidates
        if not filters.source_types or candidate.source_type in filters.source_types
    ]
    terms = query_terms(queries)
    raw_bm25 = bm25_scores(
        [document_tokens(candidate) for candidate in kept], terms, k1=config.bm25.k1, b=config.bm25.b
    )
    best = max(raw_bm25, default=0.0)
    reference = filters.until if filters.until is not None else now
    age_counts = recency_counts(expansion, filters, counts_within_days=config.recency.counts_within_days)

    scored: list[
        tuple[MergedCandidate, float, float | None, FeatureVector, dict[str, float], tuple[str, int] | None]
    ] = []
    for candidate, raw in zip(kept, raw_bm25, strict=True):
        relevance, place = provider_relevance(candidate, places or {})
        vector = FeatureVector(
            bm25=(raw / best if best > 0 else 0.0) if terms else None,
            recency=recency(
                candidate.published_at,
                reference=reference,
                since=filters.since,
                half_life_days=config.recency.half_life_days,
            )
            if age_counts
            else None,
            source_type=source_type_value(candidate.source_type, config.source_type_values),
            peer_reviewed=peer_reviewed(candidate),
            open_access=open_access(candidate),
            citations=citations(candidate, saturation=config.citations.saturation),
            provider_agreement=provider_agreement(candidate, answered=answered_providers),
            provider_relevance=relevance,
        )
        contributions = {
            name: config.weights.weight_of(name) * value if value is not None else 0.0
            for name, value in vector.as_dict().items()
        }
        total = sum(contributions[name] for name in FEATURE_NAMES)
        scored.append((candidate, total, raw if terms else None, vector, contributions, place))

    ordered = sorted(scored, key=lambda entry: _order_key(entry[0], entry[1]))
    return tuple(
        RankedCandidate(
            candidate=candidate,
            rank=position,
            total_score=total,
            lexical_score=lexical,
            features=vector.as_dict(),
            contributions=contributions,
            explanation=_explanation(
                candidate, vector, contributions, reference=reference, config=config, place=place
            ),
        )
        for position, (candidate, total, lexical, vector, contributions, place) in enumerate(ordered, start=1)
    )


class FederatedRankStage:
    """The rank stage: `merged_candidates` ordered into `ranked_candidates` and, past the request's
    `max_results`, `further_ranked`. A request that asks for it has the articles older than its `since` left
    out between the two, so they take no place (:mod:`debate_core.application.age_limit`). Nothing else is
    changed."""

    def __init__(self, config: FederatedRankingConfig, *, clock: Clock) -> None:
        self._config = config
        self._clock = clock

    def __repr__(self) -> str:
        return "FederatedRankStage()"

    async def run(self, state: SearchState) -> SearchState:
        """Rank under the request's own filters, counting the distinct providers that answered.

        A provider's places count only when the table lists it and the fan-out asked it the search's
        several queries in one call (`asked_together`)."""
        answered = {
            status.provider for status in state.provider_statuses if status.outcome is ProviderOutcome.OK
        }
        ranked = rank_every_merged_candidate(
            state.merged_candidates,
            queries=[query.query for query in state.queries],
            filters=state.request.filters,
            answered_providers=len(answered),
            now=self._clock.now(),
            config=self._config,
            expansion=state.expansion,
            places=relevance_places(
                state.provider_statuses,
                providers=set(self._config.provider_relevance.providers) & state.asked_together,
            ),
        )
        since, left_out = state.request.filters.since, 0
        if state.request.leave_out_older and since is not None:
            ranked, left_out = leave_out_older(ranked, since.date())
        kept = state.request.filters.max_results
        return state.evolve(
            ranked_candidates=ranked[:kept], further_ranked=ranked[kept:], left_out_for_age=left_out
        )
