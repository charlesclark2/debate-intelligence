"""Ranked candidates become stored results through Articles, never fetched (v1-e08-t05).

:class:`ArticleMatchingStage` over the in-memory Article repository, fed rankings built by the real
dedupe and rank code from hand-made provider records, and the whole service once with the stage in
its rank slot (:class:`StagesInOrder`). Expected Articles are written out by hand from the records.
"""

from __future__ import annotations

import asyncio
import json
from collections.abc import Coroutine, Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from debate_core.application.article_fetch import FetchReport
from debate_core.application.batch_cut_service import (
    BatchCutRequest,
    BatchCutService,
    BatchNeed,
    ReadingLimits,
    batch_candidates,
    further_candidates,
)
from debate_core.application.card_types import CutRequest, CutResult
from debate_core.application.federated_dedupe import DedupeStage, merge_candidates
from debate_core.application.federated_ranking import (
    FEDERATED_RANKING_CONFIG_PATH,
    FederatedRankStage,
    load_federated_ranking_config,
    rank_merged_candidates,
)
from debate_core.application.federated_search import FederatedSearchService
from debate_core.application.federated_search_articles import ArticleMatchingStage
from debate_core.application.federated_search_types import (
    PassThroughStage,
    SearchRequest,
    SearchState,
    StagesInOrder,
)
from debate_core.application.ports.persistence import ArticleRepository
from debate_core.domain import (
    AccessStatus,
    Article,
    ArticleIdentifiers,
    ProvenanceMode,
    SearchFilters,
    SearchResult,
    SourceSnapshot,
    SourceType,
)
from debate_core.domain.discovery import CandidateResult, DatePrecision, ProviderHealth
from debate_core.integrations.discovery import crossref as crossref_discovery
from debate_core.integrations.local import SqliteArticleRepository, SqliteDatabase
from debate_core.testing.builders import build_source_snapshot, readable_id
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.persistence import InMemoryArticleRepository, InMemorySearchRepository
from debate_core.testing.fakes.providers import FakeSearchProvider

REPOSITORY = Path(__file__).resolve().parents[4]
NOW = datetime(2026, 10, 21, 12, tzinfo=UTC)
CONFIG = load_federated_ranking_config(REPOSITORY / FEDERATED_RANKING_CONFIG_PATH)
SEARCH_ID = "0SRCH000000000000000000001"

PAPER = CandidateResult(
    provider="openalex",
    provider_record_id="W4410000001",
    title="Midterm elections and health insurance",
    url="https://doi.org/10.5555/ipr.2026.0031",
    identifiers=ArticleIdentifiers(doi="10.5555/ipr.2026.0031", openalex_id="W4410000001"),
    source_type=SourceType.SCHOLARLY,
    authors=("Ada Placeholder",),
    publication="Invented Politics Review",
    published_at=datetime(2026, 10, 2, tzinfo=UTC),
    snippet="Not stored on an Article.",
)
STORY = CandidateResult(
    provider="rss",
    title="Midterm elections tighten",
    url="https://news.example.org/2026/10/20/midterms-tighten?utm_source=feed",
    source_type=SourceType.NEWS,
    publication="The Example Courier",
    published_at=datetime(2026, 10, 20, tzinfo=UTC),
)
STORY_CANONICAL = "https://news.example.org/2026/10/20/midterms-tighten"


def run[ResultT](awaitable: Coroutine[Any, Any, ResultT]) -> ResultT:
    return asyncio.run(awaitable)


def ranked_state(*records: CandidateResult) -> SearchState:
    """The state the rank stage leaves for these records: deduplicated and ranked by the real code."""
    request = SearchRequest(query="midterm elections")
    ranked = rank_merged_candidates(
        merge_candidates(records),
        queries=("midterm elections",),
        filters=SearchFilters(),
        answered_providers=2,
        now=NOW,
        config=CONFIG,
    )
    return SearchState.start(SEARCH_ID, request).evolve(ranked_candidates=ranked)


def stage(articles: ArticleRepository) -> ArticleMatchingStage:
    return ArticleMatchingStage(articles, clock=FixedClock(NOW), ids=SequentialIdGenerator("ART"))


def test_a_source_no_article_has_is_registered_discovery_only_with_its_metadata() -> None:
    articles = InMemoryArticleRepository()
    state = ranked_state(STORY)

    done = run(stage(articles).run(state))

    [article] = done.articles
    assert article.model_dump(exclude={"created_at", "updated_at", "revision"}) == Article(
        article_id="0ART0000000000000000000001",
        canonical_url=STORY_CANONICAL,
        title="Midterm elections tighten",
        publication="The Example Courier",
        published_at=datetime(2026, 10, 20, tzinfo=UTC),
        source_type=SourceType.NEWS,
        access_status=AccessStatus.UNKNOWN,
        created_at=NOW,
        updated_at=NOW,
    ).model_dump(exclude={"created_at", "updated_at", "revision"})
    assert run(articles.find_by_canonical_url(STORY_CANONICAL)) == article
    [result] = done.results
    assert (result.search_id, result.article_id, result.rank) == (SEARCH_ID, article.article_id, 1)
    assert result.explanation == state.ranked_candidates[0].explanation
    assert list(result.source_quality_features) == list(state.ranked_candidates[0].features)


def test_a_stored_article_answers_its_url_as_it_stands() -> None:
    articles = InMemoryArticleRepository()
    known = Article(
        article_id="0KNWN000000000000000000001",
        canonical_url=STORY_CANONICAL,
        title="The title a fetch read",
        access_status=AccessStatus.PAYWALLED,
        created_at=NOW,
        updated_at=NOW,
    )
    stored = run(articles.save(known))

    done = run(stage(articles).run(ranked_state(STORY)))

    assert done.articles == (stored,)
    assert done.results[0].article_id == "0KNWN000000000000000000001"
    assert run(articles.get("0KNWN000000000000000000001")) == stored


def test_every_ranked_candidate_gets_one_result_in_rank_order() -> None:
    articles = InMemoryArticleRepository()
    state = ranked_state(PAPER, STORY)

    done = run(stage(articles).run(state))

    assert [result.rank for result in done.results] == [1, 2]
    assert [article.title for article in done.articles] == [
        ranked.candidate.title for ranked in state.ranked_candidates
    ]
    assert done.articles[[a.title for a in done.articles].index(PAPER.title)].identifiers == PAPER.identifiers


def test_two_candidates_naming_one_article_store_it_once() -> None:
    articles = InMemoryArticleRepository()
    state = ranked_state(STORY, PAPER)
    first, second = state.ranked_candidates
    same_url = second.model_copy(
        update={
            "candidate": second.candidate.model_copy(update={"canonical_url": first.candidate.canonical_url})
        }
    )

    done = run(stage(articles).run(state.evolve(ranked_candidates=(first, same_url))))

    assert [result.rank for result in done.results] == [1]
    assert len(done.articles) == 1


def test_a_candidate_with_no_canonical_url_stores_no_result() -> None:
    articles = InMemoryArticleRepository()
    state = ranked_state(STORY)
    [only] = state.ranked_candidates
    no_url = only.model_copy(update={"candidate": only.candidate.model_copy(update={"canonical_url": None})})

    done = run(stage(articles).run(state.evolve(ranked_candidates=(no_url,))))

    assert (done.results, done.articles) == ((), ())


def test_stages_in_order_run_one_after_another_and_need_one() -> None:
    articles = InMemoryArticleRepository()
    state = SearchState.start(SEARCH_ID, SearchRequest(query="midterm elections"))
    rank_then_match = StagesInOrder(FederatedRankStage(CONFIG, clock=FixedClock(NOW)), stage(articles))

    done = run(rank_then_match.run(state.evolve(merged_candidates=merge_candidates([STORY]))))

    assert [ranked.candidate.title for ranked in done.ranked_candidates] == ["Midterm elections tighten"]
    assert len(done.results) == 1
    with pytest.raises(ValueError, match="at least one"):
        StagesInOrder()
    assert run(StagesInOrder(PassThroughStage()).run(state)) is state


class _Providers:
    def __init__(self, *providers: FakeSearchProvider) -> None:
        self._providers = providers

    @property
    def providers(self) -> tuple[FakeSearchProvider, ...]:
        return self._providers

    @property
    def not_configured(self) -> dict[str, str]:
        return {}

    def health(self) -> tuple[ProviderHealth, ...]:
        return ()


def test_the_service_stores_the_matched_results_and_returns_the_ranking_and_articles() -> None:
    articles = InMemoryArticleRepository()
    searches = InMemorySearchRepository()
    clock = FixedClock(NOW)
    service = FederatedSearchService(
        _Providers(
            FakeSearchProvider("openalex", default_results=[PAPER]),
            FakeSearchProvider("rss", default_results=[STORY]),
        ),
        searches,
        clock=clock,
        ids=SequentialIdGenerator("SRCH"),
        normalize=DedupeStage(),
        rank=StagesInOrder(
            FederatedRankStage(CONFIG, clock=clock),
            ArticleMatchingStage(articles, clock=clock, ids=SequentialIdGenerator("ART")),
        ),
    )

    outcome = run(service.search(SearchRequest(query="midterm elections")))

    assert len(outcome.ranked_candidates) == 2
    assert [article.access_status for article in outcome.articles] == [AccessStatus.UNKNOWN] * 2
    assert run(searches.list_results(outcome.search.search_id)) == outcome.results
    assert [result.article_id for result in outcome.results] == [
        article.article_id for article in outcome.articles
    ]


def test_a_search_keeps_max_results_and_a_find_matches_the_next_ones_when_it_reaches_them() -> None:
    """v1-e43-t13: the results past the cap are neither stored nor shown. One the walk reaches is matched as
    a kept one is: a refusal recorded earlier is found, and a new Article has the provider's DOI."""
    articles, searches, clock = InMemoryArticleRepository(), InMemorySearchRepository(), FixedClock(NOW)
    other = STORY.model_copy(
        update={
            "provider": "google_news_rss",
            "url": "https://news.example.org/other",
            "title": "Another midterm story",
        }
    )
    matching = ArticleMatchingStage(articles, clock=clock, ids=SequentialIdGenerator("ART"))
    service = FederatedSearchService(
        _Providers(
            *(
                FakeSearchProvider(name, default_results=[found])
                for name, found in (("rss", STORY), ("google_news_rss", other), ("openalex", PAPER))
            )
        ),
        searches,
        clock=clock,
        ids=SequentialIdGenerator("SRCH"),
        normalize=DedupeStage(),
        rank=StagesInOrder(FederatedRankStage(CONFIG, clock=clock), matching),
    )

    outcome = run(service.search(SearchRequest(query="midterm", filters=SearchFilters(max_results=1))))

    [kept], further = outcome.ranked_candidates, outcome.further_ranked
    assert [kept.rank, *(ranked.rank for ranked in further)] == [1, 2, 3]
    assert [candidate.rank for candidate in batch_candidates(outcome)] == [1]
    assert run(searches.list_results(outcome.search.search_id)) == outcome.results
    assert (len(outcome.results), len(outcome.articles)) == (1, 1)
    for ranked in further:
        assert run(articles.find_by_canonical_url(ranked.candidate.canonical_url or "")) is None

    refused, new = further
    run(
        articles.save(
            Article(
                article_id="0KNWN000000000000000000001",
                canonical_url=refused.candidate.canonical_url or "",
                title="Refused earlier",
                access_status=AccessStatus.PAYWALLED,
                created_at=NOW,
                updated_at=NOW,
            )
        )
    )
    asked: list[str] = []

    class NoPage:
        async def retrieve(self, url: str) -> FetchReport:
            asked.append(url)
            return FetchReport.model_construct(
                access_status=AccessStatus.BLOCKED, reason="refused", fetched=True, snapshot=None
            )

        async def cut_card(self, request: CutRequest) -> CutResult:
            raise AssertionError("no page was read")

    report = run(
        BatchCutService(fetching=NoPage(), cutting=NoPage()).cut(
            BatchCutRequest(
                candidates=further_candidates(outcome, matching),
                wanted=1,
                need=BatchNeed(argument=None, need="a sentence", heading="a sentence"),
                owner_id="0ST0DENT000000000000000001",
                limits=ReadingLimits(articles_read=1, short_text_characters=2500),
            )
        )
    )

    assert [(entry.rank, entry.access_status, entry.fetched) for entry in report.entries] == [
        (2, AccessStatus.PAYWALLED, False),
        (3, AccessStatus.BLOCKED, True),
    ]
    assert asked == [new.candidate.url]
    registered = run(articles.find_by_canonical_url(new.candidate.canonical_url or ""))
    assert registered is not None
    assert (registered.title, registered.identifiers) == (new.candidate.title, new.candidate.identifiers)


@pytest.mark.parametrize(
    ("published_at", "precision", "stored", "stored_precision"),
    [
        (
            datetime(2021, 1, 1, tzinfo=UTC),
            DatePrecision.YEAR,
            datetime(2021, 1, 1, tzinfo=UTC),
            DatePrecision.YEAR,
        ),
        (
            datetime(2023, 3, 1, tzinfo=UTC),
            DatePrecision.MONTH,
            datetime(2023, 3, 1, tzinfo=UTC),
            DatePrecision.MONTH,
        ),
        (
            datetime(2022, 5, 17, tzinfo=UTC),
            DatePrecision.DAY,
            datetime(2022, 5, 17, tzinfo=UTC),
            DatePrecision.DAY,
        ),
        (datetime(2022, 5, 17, tzinfo=UTC), None, datetime(2022, 5, 17, tzinfo=UTC), DatePrecision.DAY),
    ],
    ids=["year", "month", "day", "no precision"],
)
def test_a_discovery_only_article_keeps_a_year_or_a_month_date_at_its_precision_never_a_day(
    published_at: datetime,
    precision: DatePrecision | None,
    stored: datetime,
    stored_precision: DatePrecision,
) -> None:
    """A year or a month is stored with its precision (v1-e06-t13); until then v1-e07-t03 stored none."""
    crossref = PAPER.model_copy(
        update={
            "provider": "crossref",
            "provider_record_id": "10.5555/ipr.2026.0031",
            "identifiers": ArticleIdentifiers(doi="10.5555/ipr.2026.0031"),
            "published_at": published_at,
            "date_precision": precision,
        }
    )
    done = run(stage(InMemoryArticleRepository()).run(ranked_state(crossref)))

    [article] = done.articles
    assert (article.published_at, article.date_precision) == (stored, stored_precision)


# ---------------------------------------------------------------------------------------------
# A result matched by its DOI (v1-e07-t29)
# ---------------------------------------------------------------------------------------------
#
# The results are the recorded Crossref answer (`fixtures/discovery/crossref/works_query.body.json`),
# mapped by the Crossref adapter as a search maps it: five works, each at its `doi.org` URL. By hand
# from the body: the first is "Pricing carbon capture under production subsidies", DOI
# 10.5555/INVENTED.2022.0417 (stored lower case), canonical URL https://doi.org/10.5555/invented.2022.0417.
# Every test runs against the fake and against the SQLite adapter.

CROSSREF_BODY = REPOSITORY / "packages/debate_core/tests/fixtures/discovery/crossref/works_query.body.json"
CROSSREF_NOW = datetime(2026, 12, 3, tzinfo=UTC)
PRICING_DOI = "10.5555/invented.2022.0417"
PRICING_TITLE = "Pricing carbon capture under production subsidies"
PRICING_RESOLVER_URL = "https://doi.org/10.5555/invented.2022.0417"
PRICING_PUBLISHER_URL = "https://publisher.example.org/articles/2022.0417"
PRICING_MIRROR_URL = "https://repository.example.edu/handle/2022-0417"
CROSSREF_DOIS = (
    PRICING_DOI,
    "10.5555/invented.report.2021",
    "10.5555/invented.book.2023.ch4",
    "10.5555/invented.preprint.0109",
    "10.5555/invented.proc.2020.11",
)


def crossref_records() -> tuple[CandidateResult, ...]:
    items = json.loads(CROSSREF_BODY.read_text(encoding="utf-8"))["message"]["items"]
    found = (crossref_discovery.candidate_from_item(item, now=CROSSREF_NOW) for item in items)
    return tuple(candidate for candidate in found if candidate is not None)


def crossref_state() -> SearchState:
    """The rank stage's state for the recorded Crossref answer, ranked by the real code."""
    request = SearchRequest(query="carbon capture subsidies")
    ranked = rank_merged_candidates(
        merge_candidates(crossref_records()),
        queries=("carbon capture subsidies",),
        filters=SearchFilters(),
        answered_providers=1,
        now=NOW,
        config=CONFIG,
    )
    return SearchState.start(SEARCH_ID, request).evolve(ranked_candidates=ranked)


@pytest.fixture(params=["in-memory", "sqlite"])
def repository(request: pytest.FixtureRequest, tmp_path: Path) -> Iterator[ArticleRepository]:
    if request.param == "in-memory":
        yield InMemoryArticleRepository()
        return
    with SqliteDatabase.open(tmp_path) as database:
        yield SqliteArticleRepository(database)


def stored_article(
    label: str,
    canonical_url: str,
    *,
    doi: str | None = PRICING_DOI,
    hours_ago: int = 0,
    access: AccessStatus = AccessStatus.UNKNOWN,
    title: str = "A title stored before the search",
) -> Article:
    created = NOW - timedelta(hours=hours_ago)
    return Article(
        article_id=readable_id(label),
        canonical_url=canonical_url,
        title=title,
        access_status=access,
        identifiers=ArticleIdentifiers(doi=doi),
        created_at=created,
        updated_at=created,
    )


def save_with_snapshot(
    repository: ArticleRepository,
    article: Article,
    *,
    provenance: ProvenanceMode = ProvenanceMode.PUBLISHER_RETRIEVED,
    text: str = "Paragraph one of the stored text.",
) -> tuple[Article, SourceSnapshot]:
    """Store an Article with one snapshot, as a `fetch` (or text a user supplied) leaves it."""
    saved = run(repository.save(article))
    snapshot = run(
        repository.save_snapshot(
            build_source_snapshot(
                snapshot_id="1" + saved.article_id[1:],
                article_id=saved.article_id,
                owner_id=None,
                organization_id=None,
                canonical_url=saved.canonical_url,
                retrieved_at=saved.created_at,
                access_status=saved.access_status,
                provenance_mode=provenance,
                normalized_text=text,
            )
        )
    )
    return saved, snapshot


def result_for(done: SearchState, title: str) -> SearchResult:
    [rank] = [ranked.rank for ranked in done.ranked_candidates if ranked.candidate.title == title]
    [result] = [result for result in done.results if result.rank == rank]
    return result


def test_doi_a_result_whose_doi_a_fetched_article_carries_is_matched_to_it_and_nothing_is_registered(
    repository: ArticleRepository,
) -> None:
    """The coach fetched the publisher's page earlier; the search finds the work at its doi.org URL."""
    fetched, snapshot = save_with_snapshot(
        repository, stored_article("FETCHED", PRICING_PUBLISHER_URL, access=AccessStatus.ACCESSIBLE)
    )

    done = run(stage(repository).run(crossref_state()))

    pricing = result_for(done, PRICING_TITLE)
    assert pricing.article_id == fetched.article_id
    assert fetched in done.articles
    assert run(repository.find_by_canonical_url(PRICING_RESOLVER_URL)) is None
    assert run(repository.list_by_identifier("doi", PRICING_DOI)) == (fetched,)
    # Nothing about the stored Article is rewritten, and its snapshot stays its own.
    assert run(repository.get(fetched.article_id)) == fetched
    assert run(repository.list_snapshots(fetched.article_id)) == (snapshot,)
    # The other four works are registered as before, each under its own doi.org URL.
    assert len(done.results) == len(done.articles) == 5
    for doi in CROSSREF_DOIS[1:]:
        [registered] = run(repository.list_by_identifier("doi", doi))
        assert registered.canonical_url == f"https://doi.org/{doi}"
        assert registered.access_status is AccessStatus.UNKNOWN


def test_doi_the_article_holding_a_retrieval_wins_over_a_newer_one_carrying_the_doi(
    repository: ArticleRepository,
) -> None:
    fetched, _ = save_with_snapshot(
        repository,
        stored_article("FETCHED", PRICING_PUBLISHER_URL, hours_ago=2, access=AccessStatus.ACCESSIBLE),
    )
    newer = run(repository.save(stored_article("NEWER", PRICING_MIRROR_URL, hours_ago=1)))

    done = run(stage(repository).run(crossref_state()))

    assert result_for(done, PRICING_TITLE).article_id == fetched.article_id
    assert run(repository.get(newer.article_id)) == newer
    assert run(repository.find_by_canonical_url(PRICING_RESOLVER_URL)) is None


def test_doi_with_no_retrieval_the_newest_article_carrying_the_doi_answers(
    repository: ArticleRepository,
) -> None:
    """Retrieve's rule when no candidate holds a retrieval: the first, and DOI carriers list newest first."""
    older = run(repository.save(stored_article("PAST", PRICING_PUBLISHER_URL, hours_ago=2)))
    newer = run(repository.save(stored_article("NEWER", PRICING_MIRROR_URL, hours_ago=1)))

    done = run(stage(repository).run(crossref_state()))

    assert result_for(done, PRICING_TITLE).article_id == newer.article_id
    assert run(repository.list_by_identifier("doi", PRICING_DOI)) == (newer, older)


def test_doi_the_article_holding_a_retrieval_wins_over_one_an_earlier_search_registered_at_the_results_url(
    repository: ArticleRepository,
) -> None:
    """A search before this task registered the work at its doi.org URL; it was then fetched elsewhere."""
    registered = run(repository.save(stored_article("SEARCHED", PRICING_RESOLVER_URL, hours_ago=3)))
    fetched, _ = save_with_snapshot(
        repository,
        stored_article("FETCHED", PRICING_PUBLISHER_URL, hours_ago=1, access=AccessStatus.ACCESSIBLE),
    )

    done = run(stage(repository).run(crossref_state()))

    assert result_for(done, PRICING_TITLE).article_id == fetched.article_id
    assert run(repository.get(registered.article_id)) == registered
    assert run(repository.list_snapshots(registered.article_id)) == ()


def test_doi_the_article_at_the_results_own_url_answers_when_no_article_holds_a_retrieval(
    repository: ArticleRepository,
) -> None:
    own = run(repository.save(stored_article("SAME", PRICING_RESOLVER_URL, hours_ago=3)))
    run(repository.save(stored_article("NEWER", PRICING_MIRROR_URL, hours_ago=1)))

    done = run(stage(repository).run(crossref_state()))

    assert result_for(done, PRICING_TITLE).article_id == own.article_id


def test_doi_the_article_at_the_results_own_url_answers_when_both_hold_a_retrieval(
    repository: ArticleRepository,
) -> None:
    own, _ = save_with_snapshot(
        repository,
        stored_article("SAME", PRICING_RESOLVER_URL, hours_ago=3, access=AccessStatus.PAYWALLED),
    )
    save_with_snapshot(
        repository,
        stored_article("AWAY", PRICING_PUBLISHER_URL, hours_ago=1, access=AccessStatus.ACCESSIBLE),
    )

    done = run(stage(repository).run(crossref_state()))

    assert result_for(done, PRICING_TITLE).article_id == own.article_id


def test_doi_a_result_with_no_doi_is_registered_under_its_url_as_before(
    repository: ArticleRepository,
) -> None:
    carrying = run(repository.save(stored_article("CARRY", PRICING_PUBLISHER_URL)))

    done = run(stage(repository).run(ranked_state(STORY)))

    [article] = done.articles
    assert article.article_id != carrying.article_id
    assert article.canonical_url == STORY_CANONICAL
    assert run(repository.find_by_canonical_url(STORY_CANONICAL)) == article


def test_doi_a_result_whose_doi_no_article_carries_is_registered_under_its_url_with_its_doi(
    repository: ArticleRepository,
) -> None:
    other = run(repository.save(stored_article("SPARE", PRICING_PUBLISHER_URL, doi="10.5555/another.work")))

    done = run(stage(repository).run(crossref_state()))

    pricing = result_for(done, PRICING_TITLE)
    assert pricing.article_id != other.article_id
    registered = run(repository.find_by_canonical_url(PRICING_RESOLVER_URL))
    assert registered is not None
    assert (registered.article_id, registered.identifiers.doi) == (pricing.article_id, PRICING_DOI)
    assert registered.access_status is AccessStatus.UNKNOWN


def test_doi_never_a_doi_stated_in_stored_text_nor_a_matching_title(repository: ArticleRepository) -> None:
    """The forbidden matches: a DOI read from page text, and the title. Only the stored identifier counts."""
    same_title, _ = save_with_snapshot(
        repository,
        stored_article(
            "NAMED", PRICING_PUBLISHER_URL, doi=None, access=AccessStatus.ACCESSIBLE, title=PRICING_TITLE
        ),
        text=f"Cited as doi:{PRICING_DOI} in the references.",
    )

    done = run(stage(repository).run(crossref_state()))

    pricing = result_for(done, PRICING_TITLE)
    assert pricing.article_id != same_title.article_id
    registered = run(repository.find_by_canonical_url(PRICING_RESOLVER_URL))
    assert registered is not None and registered.article_id == pricing.article_id


def test_doi_text_a_user_supplied_is_never_moved_or_rewritten(repository: ArticleRepository) -> None:
    """A user's copy stays on its Article: a match reads the Article and writes nothing to it."""
    supplied, copy = save_with_snapshot(
        repository,
        stored_article("TYPED", PRICING_PUBLISHER_URL, hours_ago=2, access=AccessStatus.PAYWALLED),
        provenance=ProvenanceMode.USER_SUPPLIED,
    )
    fetched, snapshot = save_with_snapshot(
        repository,
        stored_article("FETCHED", PRICING_MIRROR_URL, hours_ago=3, access=AccessStatus.ACCESSIBLE),
    )

    done = run(stage(repository).run(crossref_state()))

    # The Article holding a publisher retrieval wins, though the user's is newer ...
    assert result_for(done, PRICING_TITLE).article_id == fetched.article_id
    # ... and both stay as they were stored, each with its own snapshot.
    assert run(repository.get(supplied.article_id)) == supplied
    assert run(repository.list_snapshots(supplied.article_id)) == (copy,)
    assert run(repository.get(fetched.article_id)) == fetched
    assert run(repository.list_snapshots(fetched.article_id)) == (snapshot,)
    assert run(repository.find_by_canonical_url(PRICING_RESOLVER_URL)) is None


def test_doi_matching_keeps_the_ranking_and_each_results_own_url_and_providers(
    repository: ArticleRepository,
) -> None:
    fetched, _ = save_with_snapshot(
        repository, stored_article("FETCHED", PRICING_PUBLISHER_URL, access=AccessStatus.ACCESSIBLE)
    )
    state = crossref_state()

    matched = run(stage(repository).run(state))
    unmatched = run(stage(InMemoryArticleRepository()).run(state))

    assert matched.ranked_candidates == state.ranked_candidates
    assert [
        ranked.candidate.canonical_url
        for ranked in matched.ranked_candidates
        if ranked.candidate.title == PRICING_TITLE
    ] == [PRICING_RESOLVER_URL]
    keep = {"article_id"}
    assert [result.model_dump(exclude=keep) for result in matched.results] == [
        result.model_dump(exclude=keep) for result in unmatched.results
    ]
    assert [result.rank for result in matched.results] == [1, 2, 3, 4, 5]
    assert result_for(matched, PRICING_TITLE).providers == ("crossref",)
    assert result_for(matched, PRICING_TITLE).article_id == fetched.article_id


def test_doi_the_service_stores_the_matched_result_and_returns_the_fetched_article(
    repository: ArticleRepository,
) -> None:
    fetched, _ = save_with_snapshot(
        repository, stored_article("FETCHED", PRICING_PUBLISHER_URL, access=AccessStatus.ACCESSIBLE)
    )
    searches = InMemorySearchRepository()
    clock = FixedClock(NOW)
    service = FederatedSearchService(
        _Providers(FakeSearchProvider("crossref", default_results=list(crossref_records()))),
        searches,
        clock=clock,
        ids=SequentialIdGenerator("SRCH"),
        normalize=DedupeStage(),
        rank=StagesInOrder(FederatedRankStage(CONFIG, clock=clock), stage(repository)),
    )

    outcome = run(service.search(SearchRequest(query="carbon capture subsidies")))

    assert fetched in outcome.articles
    assert fetched.access_status is AccessStatus.ACCESSIBLE
    assert run(searches.list_results(outcome.search.search_id)) == outcome.results
    assert fetched.article_id in [result.article_id for result in outcome.results]
    assert run(repository.find_by_canonical_url(PRICING_RESOLVER_URL)) is None
