"""Each golden card's cite, resolved by the platform's own `CitationService` and scored (v1-e09-t20).

Each distinct card (:class:`~tests.evals.card_spans.corpus.CardGroup`) is cited as `debate-research cut`
cites one: `CitationService.resolve` over the card's snapshot, which harvests the page's own metadata and
asks Crossref about a DOI it states. The stores are in memory, filled from the case's local snapshot copy
after its digests are checked, so nothing is written to any data directory. No card is cut and no
`card.select` or `card.markup` call is made: the cite does not depend on the card's evidence.

**Crossref, offline.** :class:`CachedDoiMetadata` answers from the local DOI cache that `cut` fills
(`~/.debate-research/dev/crossref` in dev) and never fetches: a DOI it does not hold is a failed lookup,
as when Crossref cannot be reached, so the page's own metadata stands and the report says so. A run is
then the same on any machine that holds the same cache.

**The service** comes from a factory (:data:`ServiceFactory`), so a run wires what `cut` wires: the
Crossref source, the page metadata reader (htmldate and a PDF's metadata, `v1-e09-t20`), and, for a
`--choose` run, the `cite.choose` step.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

from tests.evals.card_spans.corpus import CardGroup, GoldenCase, SetupError, load_text
from tests.evals.card_spans.metrics import snapshots
from tests.evals.cites.gold import CiteGold
from tests.evals.cites.metrics import CardScores, score_card

from debate_core.application.citation_service import CitationResolution, CitationService
from debate_core.application.cite_choice import CiteChooser
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.ports.cite_pages import CitePage, CitePages, CitePageUnavailable
from debate_core.application.ports.doi_metadata import DoiMetadataSource, DoiWork
from debate_core.application.ports.page_metadata import PageMetadataReader
from debate_core.application.ports.persistence import ArticleRepository
from debate_core.application.snapshot_service import LoadedSnapshot, SnapshotService
from debate_core.domain import AccessStatus, Article, Citation, ProvenanceMode, SourceSnapshot
from debate_core.integrations.cite_pages import FileCitePages
from debate_core.integrations.crossref_doi import DoiCache
from debate_core.retrieval.author_notes import read_page
from debate_core.testing.fakes.card_edit_log import InMemoryCardEditLog
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.persistence import InMemoryArticleRepository, InMemorySnapshotStore

__all__ = [
    "CachedDoiMetadata",
    "CiteRun",
    "SavedCitePages",
    "ServiceFactory",
    "citation_service",
    "cite_groups",
]

ServiceFactory = Callable[[ArticleRepository, SnapshotService], CitationService]
"""Builds the citation service one card is cited with, over that card's in-memory stores."""

CROSSREF: Final = "crossref"


@dataclass(frozen=True)
class CiteRun:
    """One card's cite, as the service resolved it, and its scores against the gold."""

    group: CardGroup
    split: str
    gold: CiteGold
    resolution: CitationResolution
    scores: CardScores


class CachedDoiMetadata:
    """A DOI source that answers from a local cache only: a DOI the cache lacks is a failed lookup."""

    def __init__(self, cache: DoiCache) -> None:
        self._cache = cache

    async def lookup(self, doi: str) -> DoiWork | None:
        work = self._cache.get(doi)
        if work is None:
            raise ProviderUnavailable(
                CROSSREF, f"{doi} is not in the local cache, and the eval never fetches"
            )
        return work


class SavedCitePages:
    """The cite pages saved in some folders, and which addresses a run looked for and did not find.

    The eval never fetches, so a page that `cut` would have asked for is missing here: `wanted` holds its
    address, for the operator to save. Private when the set is, so only its count goes into a report.
    """

    def __init__(self, *folders: Path) -> None:
        self._folders = [FileCitePages(folder) for folder in folders]
        self.wanted: list[str] = []

    def saved(self, url: str) -> CitePage | None:
        return next((page for folder in self._folders if (page := folder.saved(url)) is not None), None)

    async def fetch(self, url: str, *, once: bool = False) -> CitePage:
        if url not in self.wanted:
            self.wanted.append(url)
        raise CitePageUnavailable("it is not saved on this machine, and the eval never fetches")

    def keep(self, page: CitePage) -> None:
        raise AssertionError("a page the eval never fetched cannot be kept")


def citation_service(
    doi_metadata: DoiMetadataSource | None,
    page_metadata: PageMetadataReader | None = None,
    chooser: CiteChooser | None = None,
    cite_pages: CitePages | None = None,
    *,
    credentials_only: bool = False,
    linked_pages: bool = True,
) -> ServiceFactory:
    """The citation service as the container builds it: `doi_metadata` for Crossref, `page_metadata`
    for what a page's bytes state beyond its markup (htmldate, a PDF's metadata), and `chooser` for
    `cite.choose`, as dev's `models.cite_choose_version` wires it. `cite_pages` holds the saved pages that
    state a source's cite (an arXiv paper's abstract page); the eval gives them no fetcher.
    `credentials_only` and `linked_pages` are what the cut worker sets for a student's card (`v1-e42-t10`)."""

    def make(articles: ArticleRepository, snapshot_service: SnapshotService) -> CitationService:
        return CitationService(
            articles=articles,
            snapshots=snapshot_service,
            edit_log=InMemoryCardEditLog(),
            doi_metadata=doi_metadata,
            page_metadata=page_metadata,
            chooser=chooser,
            cite_pages=cite_pages,
            credentials_only=credentials_only,
            linked_pages=linked_pages,
        )

    return make


def _moment(case: GoldenCase) -> datetime:
    return datetime.fromisoformat(case.record.fetched_on).replace(tzinfo=UTC)


def _snapshot_record(case: GoldenCase, number: int) -> SourceSnapshot:
    """`case`'s snapshot as the store would hold it, with the URL its bytes were read from."""
    record = case.record
    moment = _moment(case)
    return SourceSnapshot(
        snapshot_id=SequentialIdGenerator("SNAP", start=number).new_id(),
        owner_id=None,
        organization_id=None,
        article_id=SequentialIdGenerator("ART", start=number).new_id(),
        canonical_url=record.canonical_url,
        retrieved_url=record.final_url or record.url,
        retrieved_at=moment,
        access_status=AccessStatus(record.access_status),
        provenance_mode=ProvenanceMode(record.provenance_mode),
        raw_blob_key=record.raw_sha256,
        normalized_blob_key=record.normalized_document_sha256,
        sha256=record.raw_sha256,
        normalized_text_hash=record.normalized_text_sha256,
        extractor_version=record.extractor_version,
        normalizer_version=record.normalizer_version,
        content_type=record.content_type,
        byte_size=record.raw_byte_size,
        created_at=moment,
        updated_at=moment,
    )


async def _cite(
    group: CardGroup,
    number: int,
    split: str,
    gold: CiteGold,
    *,
    snapshot_folder: Path,
    make_service: ServiceFactory,
    cite_pages: CitePages | None,
) -> CiteRun:
    case = group.first
    folder = snapshot_folder / case.case_id
    snapshot = _snapshot_record(case, number)
    articles = InMemoryArticleRepository()
    blobs = InMemorySnapshotStore()
    article = Article(
        article_id=snapshot.article_id, canonical_url=case.record.canonical_url, title=case.case_id
    )
    await articles.save(article)
    await articles.save_snapshot(snapshot)
    await blobs.put((folder / snapshots.RAW_NAME).read_bytes())
    await blobs.put((folder / snapshots.NORMALIZED_NAME).read_bytes())
    snapshot_service = SnapshotService(
        blobs=blobs, clock=FixedClock(_moment(case)), id_generator=SequentialIdGenerator("CT", start=number)
    )
    loaded = await snapshot_service.load(snapshot)
    resolution = await make_service(articles, snapshot_service).resolve(article, loaded)
    return CiteRun(
        group=group,
        split=split,
        gold=gold,
        resolution=resolution,
        scores=score_card(
            gold, resolution.citation, named_page=_named_page(resolution.citation, loaded, cite_pages)
        ),
    )


def _named_page(citation: Citation, loaded: LoadedSnapshot, cite_pages: CitePages | None) -> str:
    """The text of the pages the cite's quals name, read from their bytes: the source, unless `raw` names
    another ("quals from region 2 of https://...")."""
    _, named, addresses = (citation.author_credentials.raw or "").partition(" of http")
    if not named or cite_pages is None:
        text = [loaded.normalized.text]
        read = read_page(loaded.raw_bytes, content_type=loaded.snapshot.content_type, url="https://source/")
        pages = [read] if read is not None else []
    else:
        text = []
        saved = [cite_pages.saved(address) for address in f"http{addresses}".split(", ")]
        pages = [
            read
            for page in saved
            if page is not None
            and (read := read_page(page.body, content_type=page.content_type, url=page.url)) is not None
        ]
    for page in pages:
        text += [*page.blocks, *(f"{name} {said}" for name, said in page.people)]
    return "\n".join(text)


async def cite_groups(
    groups: Sequence[CardGroup],
    splits: Mapping[str, str],
    gold: Mapping[str, CiteGold],
    *,
    snapshot_folder: Path,
    make_service: ServiceFactory,
    cite_pages: CitePages | None = None,
) -> list[CiteRun]:
    """Cite and score every card in `groups`, one at a time, in order.

    Raises :class:`~tests.evals.card_spans.corpus.SetupError` for a snapshot that is missing or whose
    digests differ, and for a card whose first case has no gold, before any card is cited. A card's
    gold is its first case's: the gold file's own check holds every case of one card to the same gold.
    """
    for group in groups:
        load_text(group.first, snapshot_folder)
        if group.first.case_id not in gold:
            raise SetupError(f"{group.first.case_id}: no cite gold")
    return [
        await _cite(
            group,
            number,
            splits[group.first.case_id],
            gold[group.first.case_id],
            snapshot_folder=snapshot_folder,
            make_service=make_service,
            cite_pages=cite_pages,
        )
        for number, group in enumerate(groups, start=1)
    ]
