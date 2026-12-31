"""An arXiv link's cite comes from the paper's abstract page (v1-e09-t41, fix 1).

The paper, its authors and its pages are invented. The abstract pages carry the markup arXiv's carry: the
`citation_*` tags, and a submission history whose `[v1]` is a link once the paper has a later version and
plain text before. Nothing is fetched: the fetcher is a fake that answers what each test gives it.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Final

import pytest
from tests.fixtures.citation.citation_world import RETRIEVED_AT, CitationWorld

from debate_core.application.citation_service import CitationResolution, CitationService, CrossrefOutcome
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.snapshot_service import LoadedSnapshot
from debate_core.domain import AccessStatus, Article, ArticleIdentifiers, ProvenanceMode
from debate_core.domain.enums import CitationFieldSource
from debate_core.integrations.cite_pages import FileCitePages
from debate_core.integrations.page_metadata import PageMetadata
from debate_core.retrieval.fetch_types import FetchResult, RobotsDisallowed, RobotsRefusalReason
from debate_core.testing.fakes.clock_and_ids import SequentialIdGenerator

PAPER: Final = "2403.98765"
ABSTRACT: Final = f"https://arxiv.org/abs/{PAPER}"
HTML_LINK: Final = f"https://arxiv.org/html/{PAPER}v2"
JOURNAL_DOI: Final = "10.5555/jscs.2026.0012"
"""A DOI the world's Crossref answers, with another title, date and authors."""

HTML_COPY: Final = b"""<!DOCTYPE html><html><head><title>Counting Tides with Small Models</title></head>
<body><article><div class="ltx_authors"><span class="ltx_personname">Mara Quell, Tobin Asher
Harbor Institute</span></div><p>We count tides.</p></article></body></html>"""


def abstract_page(
    paper: str = PAPER,
    *,
    revised: bool = True,
    extra: str = "",
    authors: tuple[str, ...] = ("Quell, Mara", "Asher, Tobin"),
) -> bytes:
    first = f'<a href="/abs/{paper}v1">[v1]</a>' if revised else "[v1]"
    later = "<strong>[v2]</strong> Tue, 9 Sep 2025 08:00:00 UTC (91 KB)" if revised else ""
    tags = "".join(f'<meta name="citation_author" content="{name}" />' for name in authors)
    return f"""<!DOCTYPE html><html><head><title>[{paper}] Counting Tides</title>
<meta name="citation_title" content="Counting Tides with Small Models" />{tags}{extra}
<meta name="citation_online_date" content="2025/09/09" />
<meta name="citation_arxiv_id" content="{paper}" /></head><body>
<div class="submission-history"><h2>Submission history</h2> From: Mara Quell<br/>
<strong>{first}</strong> Mon, 4 Mar 2024 23:59:01 UTC (88 KB)<br/>{later}</div></body></html>""".encode()


class FakeFetcher:
    """Answers each address with the body given for it, or a refusal, and records what was asked."""

    def __init__(self, pages: Mapping[str, bytes] | None = None, *, fails: str | None = None) -> None:
        self.pages = pages or {}
        self.fails = fails
        self.asked: list[str] = []

    async def fetch_once(self, url: str) -> FetchResult:
        raise AssertionError("the page that states the cite is asked for as any page is, with its retries")

    async def fetch(self, url: str) -> FetchResult:
        self.asked.append(url)
        if self.fails == "raises":
            raise ProviderUnavailable("http", "the attempt could not run")
        if self.fails == "robots":
            return FetchResult(
                requested_url=url,
                final_url=url,
                elapsed_ms=1,
                fetched_at=RETRIEVED_AT,
                access_status=AccessStatus.ROBOTS_DISALLOWED,
                error=RobotsDisallowed(
                    url=url,
                    message="robots.txt on arxiv.org refuses this URL (disallowed)",
                    robots_url="https://arxiv.org/robots.txt",
                    reason=RobotsRefusalReason.DISALLOWED,
                ),
            )
        return FetchResult(
            requested_url=url,
            final_url=url,
            status_code=200,
            content_type="text/html; charset=utf-8",
            body=self.pages.get(url, b""),
            elapsed_ms=1,
            fetched_at=RETRIEVED_AT,
        )


class ArxivWorld:
    """The citation world, with its service reading cite pages through `fetcher` and a data directory."""

    def __init__(self, directory: Path, fetcher: FakeFetcher | None, *, linked_pages: bool = True) -> None:
        self.world = CitationWorld()
        self.pages = FileCitePages(directory, fetcher=fetcher)
        self.service = CitationService(
            articles=self.world.articles,
            snapshots=self.world.snapshots,
            edit_log=self.world.edit_log,
            doi_metadata=self.world.doi_client,
            page_metadata=PageMetadata(),
            cite_pages=self.pages,
            linked_pages=linked_pages,
        )
        self._ids = SequentialIdGenerator("PAPER")

    async def store(
        self,
        url: str = HTML_LINK,
        raw: bytes = HTML_COPY,
        provenance: ProvenanceMode = ProvenanceMode.PUBLISHER_RETRIEVED,
        doi: str | None = None,
    ) -> tuple[Article, LoadedSnapshot]:
        article = await self.world.articles.save(
            Article(
                article_id=self._ids.new_id(),
                canonical_url=url,
                title="Counting Tides",
                access_status=AccessStatus.ACCESSIBLE,
                identifiers=ArticleIdentifiers(doi=doi),
            )
        )
        return article, await self.world.add_snapshot(article, raw, url, provenance)

    def cite(
        self,
        url: str = HTML_LINK,
        raw: bytes = HTML_COPY,
        provenance: ProvenanceMode = ProvenanceMode.PUBLISHER_RETRIEVED,
        doi: str | None = None,
    ) -> CitationResolution:
        async def run() -> CitationResolution:
            return await self.service.resolve(*await self.store(url, raw, provenance, doi))

        return asyncio.run(run())


def stated(resolution: CitationResolution) -> tuple[object, ...]:
    cite = resolution.citation
    return cite.authors.value, cite.title.value, cite.publication.value, cite.published_at.value


FROM_THE_ABSTRACT_PAGE: Final = (
    ("Mara Quell", "Tobin Asher"),
    "Counting Tides with Small Models",
    f"arXiv:{PAPER}v2",
    datetime(2024, 3, 4, tzinfo=UTC),
)


@pytest.mark.parametrize("linked_pages", [True, False])
def test_an_html_copy_takes_its_cite_from_the_abstract_page_and_verifies_it(
    linked_pages: bool, tmp_path: Path
) -> None:
    """The page that states the cite is no linked page: an author's own is (v1-e42-t10)."""
    fetcher = FakeFetcher({f"{ABSTRACT}v2": abstract_page()})

    resolution = ArxivWorld(tmp_path, fetcher, linked_pages=linked_pages).cite()

    cite = resolution.citation
    assert stated(resolution) == FROM_THE_ABSTRACT_PAGE
    assert all(f.verified for f in (cite.authors, cite.title, cite.publication, cite.published_at))
    assert (cite.published_at.source, cite.authors.source) == (
        CitationFieldSource.BYLINE,
        CitationFieldSource.META_TAG,
    )
    assert cite.authors.raw is not None and cite.authors.raw.startswith(f"{ABSTRACT}v2: ")
    assert (cite.canonical_url.value, resolution.page_warning) == (HTML_LINK, None)


def test_a_paper_with_one_version_states_its_date_the_other_way(tmp_path: Path) -> None:
    fetcher = FakeFetcher({ABSTRACT: abstract_page(revised=False)})

    resolution = ArxivWorld(tmp_path, fetcher).cite(f"https://ar5iv.labs.arxiv.org/html/{PAPER}")

    assert stated(resolution)[2:] == (f"arXiv:{PAPER}", datetime(2024, 3, 4, tzinfo=UTC))


def test_an_abstract_page_that_names_a_journal_keeps_arxivs_values_and_asks_for_nothing(
    tmp_path: Path,
) -> None:
    journal = (
        '<meta name="citation_journal_title" content="Journal of Small Counting Systems" />'
        f'<meta name="citation_doi" content="{JOURNAL_DOI}" />'
    )
    fetcher = FakeFetcher()
    arxiv = ArxivWorld(tmp_path, fetcher)

    resolution = arxiv.cite(f"{ABSTRACT}v2", abstract_page(extra=journal), doi=JOURNAL_DOI)

    assert stated(resolution) == FROM_THE_ABSTRACT_PAGE
    assert (resolution.doi, resolution.crossref) == (None, CrossrefOutcome.NO_DOI)
    assert (fetcher.asked, arxiv.world.crossref.requests) == ([], [])


@pytest.mark.parametrize(
    ("fetcher", "why"),
    [
        pytest.param(FakeFetcher(fails="robots"), "robots.txt on arxiv.org refuses", id="refused"),
        pytest.param(FakeFetcher(fails="raises"), "could not run", id="fetcher-failed"),
        pytest.param(FakeFetcher(), "sent no page", id="empty"),
        pytest.param(
            FakeFetcher({f"{ABSTRACT}v2": abstract_page("2403.11111")}), "not the", id="other-paper"
        ),
        pytest.param(None, "not saved on this machine", id="no-fetcher"),
    ],
)
def test_an_abstract_page_that_cannot_be_read_leaves_the_cite_as_it_was_and_says_why(
    tmp_path: Path, fetcher: FakeFetcher | None, why: str
) -> None:
    arxiv = ArxivWorld(tmp_path / "pages", fetcher)
    without = CitationService(
        articles=arxiv.world.articles,
        snapshots=arxiv.world.snapshots,
        edit_log=arxiv.world.edit_log,
        page_metadata=PageMetadata(),
    )
    resolution = arxiv.cite()
    arxiv.service = without

    before = arxiv.cite()

    assert resolution.citation == before.citation
    assert resolution.page_warning is not None
    assert resolution.page_warning.startswith("arXiv's abstract page could not be read: ")
    assert why in resolution.page_warning
    assert before.page_warning is None
    assert not (tmp_path / "pages").exists(), "a page that was not believed is not saved"


def test_a_paper_cited_again_reads_the_saved_page_and_makes_no_request(tmp_path: Path) -> None:
    fetcher = FakeFetcher({f"{ABSTRACT}v2": abstract_page()})
    first = ArxivWorld(tmp_path, fetcher).cite()

    again = ArxivWorld(tmp_path, None).cite()

    assert again.citation == first.citation
    assert fetcher.asked == [f"{ABSTRACT}v2"]


def test_a_saved_page_whose_bytes_changed_is_asked_for_again(tmp_path: Path) -> None:
    fetcher = FakeFetcher({f"{ABSTRACT}v2": abstract_page()})
    ArxivWorld(tmp_path, fetcher).cite()
    (saved,) = tmp_path.iterdir()
    text = saved.read_text(encoding="utf-8")
    saved.write_text(text.replace('"sha256":"', '"sha256":"0', 1), encoding="utf-8")

    ArxivWorld(tmp_path, fetcher).cite()

    assert len(fetcher.asked) == 2


def test_re_resolving_a_stored_card_asks_for_nothing(tmp_path: Path) -> None:
    fetcher = FakeFetcher({f"{ABSTRACT}v2": abstract_page()})
    arxiv = ArxivWorld(tmp_path, fetcher)

    async def run() -> CitationResolution:
        article, source = await arxiv.store()
        card = await arxiv.world.stored_card(source, (await arxiv.service.resolve(article, source)).citation)
        for page in tmp_path.iterdir():
            page.unlink()
        return await arxiv.service.re_resolve(card)

    resolution = asyncio.run(run())

    assert fetcher.asked == [f"{ABSTRACT}v2"], "only the first cite asked"
    assert resolution.page_warning is not None


def test_text_a_user_supplied_is_cited_from_no_page(tmp_path: Path) -> None:
    fetcher = FakeFetcher({f"{ABSTRACT}v2": abstract_page()})

    resolution = ArxivWorld(tmp_path, fetcher).cite(provenance=ProvenanceMode.USER_SUPPLIED)

    assert (fetcher.asked, resolution.page_warning) == ([], None)
