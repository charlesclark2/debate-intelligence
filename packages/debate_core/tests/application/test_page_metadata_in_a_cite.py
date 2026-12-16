"""Candidates a page's bytes state beyond its markup reach the cite, as a last resort (v1-e09-t20).

A :class:`~debate_core.application.ports.page_metadata.PageMetadataReader` reads what the harvester
cannot: a date htmldate finds in a page, a PDF's document information and the months its first page
states. Its candidates come after the page's own, so a page that states a field keeps its value, and
they are heuristics, never verified. A month is taken only when no source states a day and Crossref
deposits no month or year. Text a user supplied is not read: nothing retrieved it.

Every page here is invented; the reader is a fake that answers what each test gives it.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Final

from tests.fixtures.citation.citation_world import RETRIEVED_AT, CitationWorld

from debate_core.application.citation_service import CitationService, resolve_citation
from debate_core.application.ports.doi_metadata import DoiDate, DoiWork
from debate_core.application.ports.page_metadata import PageMetadataReader
from debate_core.domain import Article, ProvenanceMode
from debate_core.domain.enums import CitationFieldSource, DatePrecision
from debate_core.retrieval.citation_harvest import CitationCandidates, Harvested

HEURISTIC: Final = CitationFieldSource.HEURISTIC
URL: Final = "https://tidewater.example/briefs/harbor-dredging"
JUNE: Final = Harvested(datetime(2024, 6, 1, tzinfo=UTC), HEURISTIC, "first page: June 2024")
THIRD: Final = Harvested(datetime(2024, 6, 3, tzinfo=UTC), HEURISTIC, "htmldate 1.11.0: 2024-06-03")


@dataclass
class FakeReader:
    """Answers `answer` for every page, and records what it was asked."""

    answer: CitationCandidates
    asked: list[tuple[bytes, str | None, str, datetime]] = field(
        default_factory=list[tuple[bytes, str | None, str, datetime]]
    )

    def read(
        self, raw: bytes, *, content_type: str | None, retrieved_url: str, retrieved_at: datetime
    ) -> CitationCandidates:
        self.asked.append((raw, content_type, retrieved_url, retrieved_at))
        return self.answer


def test_the_fake_is_a_page_metadata_reader() -> None:
    assert isinstance(FakeReader(CitationCandidates()), PageMetadataReader)


def resolved(candidates: CitationCandidates, work: DoiWork | None = None):  # noqa: ANN201
    return resolve_citation(
        candidates, work, provenance_mode=ProvenanceMode.PUBLISHER_RETRIEVED, accessed_at=RETRIEVED_AT
    )


def test_a_month_is_taken_at_month_precision_and_never_verified() -> None:
    citation = resolved(CitationCandidates(published_months=(JUNE,)))
    assert citation.published_at.value == datetime(2024, 6, 1, tzinfo=UTC)
    assert citation.published_at_precision is DatePrecision.MONTH
    assert (citation.published_at.source, citation.published_at.verified) == (HEURISTIC, False)
    assert citation.published_at.raw == "first page: June 2024"


def test_any_day_beats_a_month() -> None:
    citation = resolved(CitationCandidates(published_at=(THIRD,), published_months=(JUNE,)))
    assert (citation.published_at.value, citation.published_at_precision) == (
        datetime(2024, 6, 3, tzinfo=UTC),
        DatePrecision.DAY,
    )


def test_a_crossref_month_beats_a_pages_month() -> None:
    work = DoiWork(doi="10.5555/tide", dates=(DoiDate(kind="published", year=2024, month=5),))
    citation = resolved(CitationCandidates(published_months=(JUNE,)), work)
    assert citation.published_at.value == datetime(2024, 5, 1, tzinfo=UTC)
    assert citation.published_at.source is CitationFieldSource.CROSSREF


def with_reader(world: CitationWorld, reader: PageMetadataReader) -> CitationService:
    return CitationService(
        articles=world.articles, snapshots=world.snapshots, edit_log=world.edit_log, page_metadata=reader
    )


async def article(world: CitationWorld) -> Article:
    return await world.articles.save(
        Article(article_id="01JT0DE0000000000000000001", canonical_url=URL, title=URL)
    )


def test_the_readers_candidates_come_after_the_pages_own() -> None:
    async def scenario() -> None:
        world = CitationWorld(with_crossref=False)
        source = await article(world)
        raw = (
            b'<html><head><script type="application/ld+json">{"@type": "NewsArticle", '
            b'"datePublished": "2024-06-02"}</script></head><body><p>Silt.</p></body></html>'
        )
        loaded = await world.add_snapshot(source, raw, URL)
        title = Harvested("Harbor Dredging Costs", HEURISTIC, "/Title Harbor Dredging Costs")
        reader = FakeReader(CitationCandidates(title=(title,), published_at=(THIRD,)))
        citation = (await with_reader(world, reader).resolve(source, loaded)).citation
        # The page's JSON-LD states the day; the reader's htmldate day is not taken.
        assert (citation.published_at.value, citation.published_at.source) == (
            datetime(2024, 6, 2, tzinfo=UTC),
            CitationFieldSource.JSON_LD,
        )
        # The page states no title, so the reader's is the cite's, unverified.
        assert (citation.title.value, citation.title.source, citation.title.verified) == (
            "Harbor Dredging Costs",
            HEURISTIC,
            False,
        )
        assert reader.asked == [(raw, "text/html; charset=utf-8", URL, RETRIEVED_AT)]

    asyncio.run(scenario())


def test_a_pdfs_month_reaches_the_cite_through_the_reader() -> None:
    async def scenario() -> None:
        world = CitationWorld(with_crossref=False)
        source = await article(world)
        loaded = await world.add_snapshot(source, b"%PDF-1.4 invented", URL, content_type="application/pdf")
        reader = FakeReader(CitationCandidates(published_months=(JUNE,)))
        citation = (await with_reader(world, reader).resolve(source, loaded)).citation
        assert (citation.published_at.value, citation.published_at_precision) == (
            datetime(2024, 6, 1, tzinfo=UTC),
            DatePrecision.MONTH,
        )

    asyncio.run(scenario())


def test_text_a_user_supplied_is_not_read() -> None:
    async def scenario() -> None:
        world = CitationWorld(with_crossref=False)
        source = await article(world)
        loaded = await world.add_snapshot(
            source, b"Silt is rising.", URL, ProvenanceMode.USER_SUPPLIED, "text/plain"
        )
        reader = FakeReader(CitationCandidates(published_months=(JUNE,)))
        citation = (await with_reader(world, reader).resolve(source, loaded)).citation
        assert reader.asked == []
        assert citation.published_at.value is None

    asyncio.run(scenario())
