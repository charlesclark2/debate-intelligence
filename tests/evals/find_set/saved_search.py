"""One of the test set's searches as it is kept, and its replay with no network (v1-e43-t01).

A saved search holds every source's whole answer to every query, as the search ran, and the answer each
unanswered call gave when it was asked again. The replay hands them to the search's own dedupe and ranking
stages, at the time the search was made, so an article's age never changes a score.
"""

from __future__ import annotations

import asyncio
import hashlib
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Final, Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, ValidationError
from tests.evals.find_set.private_folder import PrivateFolder
from tests.evals.find_set.stopping import Stop

from debate_core.application.federated_dedupe import DedupeStage, MergedCandidate
from debate_core.application.federated_ranking import (
    FederatedRankingConfig,
    FederatedRankStage,
    load_federated_ranking_config,
)
from debate_core.application.federated_ranking_features import bm25_scores, document_tokens, query_terms
from debate_core.application.federated_search_types import SearchRequest, SearchState
from debate_core.application.skipped_queries import SkipReason, skipped_queries
from debate_core.domain.discovery import ProviderStatus
from debate_core.domain.search import SearchFilters

__all__ = [
    "REPLAY_ID",
    "AskedAgain",
    "Rankings",
    "SavedReading",
    "SavedSearch",
    "Version",
    "calls_missing",
    "key_of",
    "load_searches",
    "ranking_config",
    "replayed",
    "search_name",
    "why_unanswered",
]

REPLAY_ID: Final = "01JF1NDSETREP1AY0000000000"
"""The id a search of the set's goes by where nothing is stored: its replay, and its calls asked again."""


class Version(StrEnum):
    """Which of a saved search's two forms is replayed."""

    COMPLETED = "completed"
    """With the answers the unanswered calls gave when asked again: the main score."""
    AS_IT_RAN = "as it ran"


def why_unanswered(status: ProviderStatus) -> SkipReason | None:
    """Why a call got no answer, or None: the application's own rule, so a call that was never sent is
    unanswered although its status is `ok`, and an answer that is partial for another reason is an answer."""
    return next((provider.skipped[0][0] for provider in skipped_queries((status,))), None)


class _Kept(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class SavedReading(_Kept):
    """How the model read the sentence: what `find` would have searched."""

    queries: tuple[str, ...]
    argument: str | None
    need: str | None
    prompt: str
    model_id: str


class AskedAgain(_Kept):
    """A call that got no answer in the search, and what asking it again gave."""

    place: int
    """Its place in the search's statuses."""
    tries: tuple[SkipReason | None, ...]
    """Why each further try got no answer; None for the one that did."""
    status: ProviderStatus
    """The answer, or how the last try ended."""
    at: AwareDatetime
    """When `status` came."""


class SavedSearch(_Kept):
    format: Literal["find-set-search/1"] = "find-set-search/1"
    number: int
    event: str
    topic_id: str
    sentence: str
    reading: SavedReading
    created_at: AwareDatetime
    filters: SearchFilters
    statuses: tuple[ProviderStatus, ...]
    asked_together: tuple[str, ...]
    asked_again: tuple[AskedAgain, ...]
    commit: str
    ranking_sha256: str

    def answers(self, version: Version) -> tuple[ProviderStatus, ...]:
        """How every call ended, in the search's order."""
        statuses = list(self.statuses)
        if version is Version.COMPLETED:
            for again in self.asked_again:
                statuses[again.place] = again.status
        return tuple(statuses)

    def missing(self) -> dict[str, int]:
        """The sources that still gave no answer to some query, and to how many."""
        unanswered = (one for one in self.answers(Version.COMPLETED) if why_unanswered(one) is not None)
        return dict(Counter(status.provider for status in unanswered))


def calls_missing(searches: Iterable[SavedSearch]) -> str:
    """The line that says, for each source, how many of its calls over `searches` still have no answer."""
    asked: Counter[str] = Counter()
    missing: Counter[str] = Counter()
    for saved in searches:
        asked.update(status.provider for status in saved.statuses)
        missing.update(saved.missing())
    counts = ", ".join(f"{name} {missing[name]} of {asked[name]}" for name in sorted(asked))
    return f"calls still missing: {counts or 'nothing is saved yet'}"


def search_name(number: int) -> str:
    return f"searches/{number:02d}.json"


def load_searches(folder: PrivateFolder, numbers: Sequence[int]) -> tuple[SavedSearch, ...]:
    """Every sentence's saved search. A missing or unreadable one is named by its number."""
    searches: list[SavedSearch] = []
    missing: list[str] = []
    for number in numbers:
        content = folder.read_bytes(search_name(number))
        if content is None:
            missing.append(str(number))
            continue
        try:
            searches.append(SavedSearch.model_validate_json(content))
        except ValidationError:
            raise Stop(f"the saved search of sentence {number} can't be read") from None
    if missing:
        raise Stop(f"no search is saved for sentences {', '.join(missing)}")
    return tuple(searches)


def ranking_config(repository: Path) -> tuple[FederatedRankingConfig, str]:
    """The committed ranking weights and their digest."""
    path = repository / "config" / "federated_ranking.yaml"
    return load_federated_ranking_config(path), hashlib.sha256(path.read_bytes()).hexdigest()


def key_of(candidate: MergedCandidate) -> str:
    """What names one article within the set: its canonical link, or the link as given."""
    return candidate.canonical_url or candidate.url


@dataclass(frozen=True, slots=True, repr=False)
class Rankings:
    """One saved search's articles, and their keys in each order the pool is drawn from."""

    articles: dict[str, MergedCandidate]
    today: tuple[str, ...]
    """Today's ranking, which ends at the search's twentieth: what `find` cuts from."""
    providers: tuple[str, ...]
    """The order the sources gave them in."""
    sentence: tuple[str, ...]
    """By how well each matches the sentence's own words, not the queries'."""
    firsts: tuple[str, ...]
    """Each source's own first result."""


class _At:
    def __init__(self, moment: datetime) -> None:
        self._moment = moment

    def now(self) -> datetime:
        return self._moment


async def _ranked(saved: SavedSearch, config: FederatedRankingConfig, version: Version) -> SearchState:
    statuses = saved.answers(version)
    request = SearchRequest(
        query=saved.sentence, queries=saved.reading.queries, filters=saved.filters, topic_id=saved.topic_id
    )
    state = SearchState.start(REPLAY_ID, request).evolve(
        provider_statuses=statuses,
        asked_together=frozenset(saved.asked_together),
        candidates=tuple(one for status in statuses if status.response for one in status.response.results),
    )
    state = await DedupeStage().run(state)
    return await FederatedRankStage(config, clock=_At(saved.created_at)).run(state)


def replayed(
    saved: SavedSearch, config: FederatedRankingConfig, version: Version = Version.COMPLETED
) -> Rankings:
    """`saved` through the search's own dedupe and ranking stages, asking nobody anything."""
    state = asyncio.run(_ranked(saved, config, version))
    merged = state.merged_candidates
    keys = [key_of(candidate) for candidate in merged]
    matches = bm25_scores(
        [document_tokens(candidate) for candidate in merged],
        query_terms([saved.sentence]),
        k1=config.bm25.k1,
        b=config.bm25.b,
    )
    by_match = sorted(range(len(merged)), key=lambda place: (-(matches[place] or 0.0), place))
    whose = {
        (one.provider, one.url, one.title): key_of(candidate)
        for candidate in merged
        for one in candidate.members
    }
    firsts: dict[str, str] = {}
    for status in state.provider_statuses:
        if status.response is not None and status.response.results:
            first = status.response.results[0]
            firsts.setdefault(status.provider, whose[(first.provider, first.url, first.title)])
    return Rankings(
        articles=dict(zip(keys, merged, strict=True)),
        today=tuple(key_of(ranked.candidate) for ranked in state.ranked_candidates),
        providers=tuple(keys),
        sentence=tuple(keys[place] for place in by_match),
        firsts=tuple(dict.fromkeys(firsts.values())),
    )
