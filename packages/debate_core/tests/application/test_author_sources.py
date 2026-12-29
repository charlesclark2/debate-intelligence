"""A credential the article lacks is read from the one page it links to, or named as not found (v1-e09-t42).

Each cite goes through :meth:`CitationService.resolve` with a scripted model, real saved-page files and a
fake fetcher that records every address asked for. Every page, name and address is invented.
"""

from __future__ import annotations

import asyncio
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any, Final

import pytest
from tests.fixtures.citation.citation_world import RETRIEVED_AT, CitationWorld
from tests.fixtures.citation.time_limit import within
from tests.fixtures.extraction.build_pdf_fixtures import (
    LEFT_MARGIN,
    DrawnLine,
    PiecedLine,
    SetOff,
    pdf_bytes,
    with_joined_letters,
)

from debate_core.application import author_sources
from debate_core.application.author_sources import authors_without_credentials
from debate_core.application.citation_service import CitationResolution, CitationService
from debate_core.application.cite_choice import CiteChooser
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import Article, Citation, CitationField, ProvenanceMode
from debate_core.domain.enums import CitationFieldSource
from debate_core.integrations.cite_pages import FileCitePages
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.page_metadata import PageMetadata
from debate_core.retrieval.fetch_types import FetchResult, HttpStatusError
from debate_core.testing.fakes.model_router import ScriptedModelRouter

REPOSITORY: Final = Path(__file__).resolve().parents[4]
URL: Final = "https://news.harbor.example/2026/silt"
HERS: Final = "https://news.harbor.example/by/mara-quell"
HER_PAGE: Final = (
    b"<html><body><h1>Mara Quell</h1><p>Mara Quell is a tides editor at Harbor News.</p></body></html>"
)
WRITTEN: Final[dict[str, Any]] = {
    "quals": [{"author": 1, "quals": "tides editor at Harbor News", "regions": [1, 2, 3]}]
}


def article(body: str = "", authors: Sequence[str] = ("Mara Quell",), head: str = "") -> bytes:
    tags = "".join(f'<meta name="author" content="{name}">' for name in authors)
    return (
        f'<html><head><title>Silt</title>{tags}{head}</head><body><a href="/by/mara-quell">Mara Quell</a>'
        f"{body}<p>Silt rose.</p></body></html>"
    ).encode()


class Fetcher:
    """Answers `fetch_once` from `pages` (a body, or where it redirected and the body), and records it."""

    def __init__(
        self, pages: Mapping[str, bytes | tuple[str, bytes]] | None = None, *, fails: str = ""
    ) -> None:
        self.pages = pages or {}
        self.fails = fails
        self.asked: list[str] = []

    async def fetch(self, url: str) -> FetchResult:
        raise AssertionError("an author's page is asked for once, with no retry")

    async def fetch_once(self, url: str) -> FetchResult:
        self.asked.append(url)
        if self.fails == "raises":
            raise ProviderUnavailable("http", "the attempt could not run")
        if self.fails == "slow":
            await asyncio.sleep(30)
        answer = self.pages.get(url, b"")
        final, body = answer if isinstance(answer, tuple) else (url, answer)
        error = HttpStatusError(url=url, message="refused", status_code=403, attempts=1)
        return FetchResult(
            requested_url=url,
            final_url=final,
            status_code=403 if self.fails == "refused" else 200,
            content_type="text/html; charset=utf-8",
            body=body,
            elapsed_ms=1,
            fetched_at=RETRIEVED_AT,
            error=error if self.fails == "refused" else None,
        )


def cite(
    directory: Path,
    fetcher: Fetcher | None,
    raw: bytes,
    answer: Mapping[str, Any] | None = None,
    *,
    url: str = URL,
    may_fetch: bool = True,
    chooser: bool = True,
    provenance: ProvenanceMode = ProvenanceMode.PUBLISHER_RETRIEVED,
    pdf_text: str | None = None,
) -> tuple[CitationResolution, str]:
    """The cite, and the regions the model was shown. A refused answer is repaired with the same one."""
    router = ScriptedModelRouter([answer or {}] * 2)

    async def scenario() -> CitationResolution:
        world = CitationWorld(with_crossref=False)
        guard = StructuredOutputGuard(router, PromptRegistry.load(REPOSITORY / "prompts"))
        service = CitationService(
            articles=world.articles,
            snapshots=world.snapshots,
            edit_log=world.edit_log,
            page_metadata=PageMetadata(),
            chooser=CiteChooser(guard=guard) if chooser else None,
            cite_pages=FileCitePages(directory, fetcher=fetcher),
        )
        stored = await world.articles.save(
            Article(article_id="01JT0DE0000000000000000003", canonical_url=url, title=url)
        )
        content_type = (
            "text/html; charset=utf-8" if provenance is ProvenanceMode.PUBLISHER_RETRIEVED else None
        )
        if pdf_text is None:
            loaded = await world.add_snapshot(stored, raw, url, provenance, content_type)
        else:
            loaded = await world.add_snapshot(stored, raw, url, provenance, "application/pdf", pdf_text)
        return await service.resolve(stored, loaded, may_fetch=may_fetch)

    resolution = asyncio.run(scenario())
    return resolution, str(router.calls[0].prompt.variables["regions"]) if router.calls else ""


def test_an_author_the_article_says_nothing_about_is_read_on_the_page_it_links(tmp_path: Path) -> None:
    fetcher = Fetcher({HERS: HER_PAGE})

    resolution, regions = cite(tmp_path, fetcher, article(), WRITTEN)

    credentials = resolution.citation.author_credentials
    assert fetcher.asked == [HERS]
    assert f"about Mara Quell, from {HERS}: Mara Quell is a tides editor at Harbor News." in regions
    assert credentials.value == "tides editor at Harbor News"
    assert (credentials.source, credentials.verified) == (CitationFieldSource.MODEL, False)
    assert credentials.raw == f"cite.choose@1.1.0: quals from regions 1, 2, 3 of {HERS}"
    assert resolution.authors_without_credentials == ()


def test_a_page_read_once_is_kept_and_not_asked_for_again(tmp_path: Path) -> None:
    fetcher = Fetcher({HERS: HER_PAGE})
    _, first = cite(tmp_path, fetcher, article())
    _, again = cite(tmp_path, fetcher, article(), may_fetch=False)

    assert (fetcher.asked, again) == ([HERS], first)


@pytest.mark.parametrize(
    "body",
    [
        pytest.param("<p>Mara Quell is a hydrologist at Harbor Institute.</p>", id="a bio"),
        pytest.param('<div class="byline">By Mara Quell, staff reporter</div>', id="a role after the byline"),
    ],
)
def test_nothing_is_asked_for_when_the_article_states_a_role(tmp_path: Path, body: str) -> None:
    fetcher = Fetcher({HERS: HER_PAGE})
    cite(tmp_path, fetcher, article(body))
    assert fetcher.asked == []


def test_an_institution_alone_is_not_a_full_credential_so_the_page_is_read(tmp_path: Path) -> None:
    fetcher = Fetcher({HERS: HER_PAGE})
    cite(tmp_path, fetcher, article('<div class="byline">By Mara Quell, Harbor News</div>'))
    assert fetcher.asked == [HERS]


def test_nothing_is_asked_for_without_leave_or_a_model_or_for_a_users_own_text(tmp_path: Path) -> None:
    fetcher = Fetcher({HERS: HER_PAGE})
    cite(tmp_path, fetcher, article(), may_fetch=False)
    cite(tmp_path, fetcher, article(), chooser=False)
    cite(tmp_path, fetcher, article(), provenance=ProvenanceMode.USER_SUPPLIED)
    assert fetcher.asked == []


def test_a_page_the_article_does_not_link_as_its_authors_is_never_read(tmp_path: Path) -> None:
    fetcher = Fetcher({HERS: HER_PAGE})
    links = (
        '<p><a href="/by/ines-reed">Ines Reed</a> <a href="https://bios.example/tobin">Tobin Asher</a></p>'
    )
    cite(tmp_path, fetcher, article(links, authors=("Tobin Asher",)))
    assert fetcher.asked == []


def test_the_byline_a_reader_sees_decides_whose_page_is_read(tmp_path: Path) -> None:
    """The metadata names an editor, whose page is linked too: a page about nobody but the author is kept."""
    raw = article(
        '<h1>Silt</h1><p>By Mara Quell</p><a href="/by/dana-pike">Dana Pike</a>', authors=("Dana Pike",)
    )
    fetcher = Fetcher({HERS: HER_PAGE})
    cite(tmp_path, fetcher, raw)
    assert fetcher.asked == [HERS]


@pytest.mark.parametrize(
    "fetcher",
    [
        pytest.param(Fetcher(fails="raises"), id="the fetcher fails"),
        pytest.param(Fetcher({HERS: HER_PAGE}, fails="refused"), id="the site refuses"),
        pytest.param(Fetcher({HERS: HER_PAGE}, fails="slow"), id="the site is slow"),
        pytest.param(Fetcher(), id="an empty page"),
        pytest.param(
            Fetcher({HERS: ("https://login.example/quell", HER_PAGE)}), id="a redirect off the site"
        ),
        pytest.param(Fetcher({HERS: HER_PAGE.replace(b"Mara", b"Doran")}), id="a page about someone else"),
        pytest.param(None, id="no fetcher"),
    ],
)
def test_a_page_that_cannot_be_used_leaves_the_cite_going_and_names_the_author(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fetcher: Fetcher | None
) -> None:
    monkeypatch.setattr(author_sources, "LINKED_PAGES_SECONDS", 0.05)

    resolution, regions = cite(tmp_path / "pages", fetcher, article(), WRITTEN)

    assert fetcher is None or fetcher.asked == [HERS]
    assert HERS not in regions
    assert resolution.citation.authors.value == ("Mara Quell",)
    assert resolution.citation.author_credentials.value is None, "the model's quals had nothing to stand on"
    assert resolution.choice_warning is None
    assert resolution.authors_without_credentials == ("Mara Quell",)
    assert not (tmp_path / "pages").exists(), "a page that was not used is not kept"


def test_the_limits_are_the_pms() -> None:
    assert (author_sources.MAX_LINKED_PAGES, author_sources.LINKED_PAGES_SECONDS) == (3, 15.0)


def test_three_authors_pages_are_read_and_a_fourths_is_not(tmp_path: Path) -> None:
    names = ("Mara Quell", "Tobin Asher", "Ines Reed", "Doran Pike")
    links = "".join(f'<a href="/by/{index}">{name}</a>' for index, name in enumerate(names) if index)
    fetcher = Fetcher()
    cite(tmp_path, fetcher, article(links, authors=names))
    assert fetcher.asked == [HERS, "https://news.harbor.example/by/1", "https://news.harbor.example/by/2"]


ABSTRACT: Final = "https://arxiv.org/abs/2403.98765"
PAPER: Final = "https://arxiv.org/html/2403.98765v1"


def abstract_page(authors: Sequence[str]) -> bytes:
    tags = "".join(f'<meta name="citation_author" content="{name}">' for name in authors)
    return (
        f'<html><head><meta name="citation_title" content="Silt"><meta name="citation_arxiv_id" '
        f'content="2403.98765">{tags}</head><body><a href="/a/quell">Mara Quell</a>'
        '<a href="/html/2403.98765v1">HTML</a></body></html>'
    ).encode()


def test_a_papers_abstract_page_is_read_with_the_papers_own_full_text_only(tmp_path: Path) -> None:
    """Each author keeps their own affiliation, though only the first three get quals."""
    authors = ("Quell, Mara", "Asher, Tobin", "Reed, Ines", "Pike, Doran")
    text = (
        b"<html><body><p>Mara Quell</p><p>Affiliation: Harbor Institute</p><p>Tobin Asher</p><p>Ines Reed</p>"
        b"<p>Affiliation: Saltmarsh College</p><p>Doran Pike</p><p>Affiliation: Tide Bank</p></body></html>"
    )
    fetcher = Fetcher({PAPER: text})

    _, regions = cite(tmp_path, fetcher, abstract_page(authors), url=ABSTRACT)

    assert fetcher.asked == [PAPER]
    assert f"from {PAPER}: Mara Quell. Affiliation: Harbor Institute" in regions
    assert f"from {PAPER}: Ines Reed. Affiliation: Saltmarsh College" in regions
    assert "Tide Bank" not in regions


def test_a_byline_in_capitals_or_a_crowd_of_authors_does_not_stall_a_cite(tmp_path: Path) -> None:
    letters = "abcdefghijklmno"
    crowd = [f"Ana{a}{b}{c} Zed{a}{b}{c}" for a in letters for b in letters for c in letters]
    capitals = "<p>MARA QUELL STAFF WRITER FOR THE HARBOR NEWS TODAY AND ALL WEEK LONG</p>"
    # A push to dev measures coverage, which takes this past 5 seconds; a real stall runs for minutes.
    with within(20):
        cite(tmp_path, None, article(capitals))
        cite(tmp_path, None, article(authors=crowd))
        cite(tmp_path, None, article(f'<p class="byline">{"Mara Quell and " * 2000}</p>'))


def test_only_the_authors_with_no_credentials_are_named() -> None:
    def of(authors: tuple[str, ...], credentials: str | None, *, organizations: bool = False) -> Citation:
        return Citation(
            authors=CitationField(value=authors, source=CitationFieldSource.META_TAG, raw="x"),
            author_credentials=CitationField(value=credentials, source=CitationFieldSource.MODEL, raw="x")
            if credentials
            else CitationField(),
            authors_are_organizations=organizations,
        )

    two = ("Quell, Mara", "Asher, Tobin")
    assert authors_without_credentials(of(two, "Mara Quell, editor")) == ("Asher, Tobin",)
    assert authors_without_credentials(of(two[:1], "editor")) == ()
    assert authors_without_credentials(of((*two, "Reed, Ines", "Pike, Doran"), None)) == (*two, "Reed, Ines")
    assert authors_without_credentials(of(("Harbor Institute",), None, organizations=True)) == ()
    assert authors_without_credentials(Citation()) == ()


@pytest.mark.parametrize(("drawn", "stored"), [("rivers", "rivers"), ("{sh", "\ufb01sh"), ("{sh", "fish")])
def test_an_authors_note_a_pdfs_text_leaves_out_is_read_and_an_older_text_is_read_as_before(
    tmp_path: Path, drawn: str, stored: str
) -> None:
    """A text saved before v1-e09-t95 holds "fi" as one character, and is no other note for that."""
    older = f"Ada Quillfeather is a professor of {stored} at Northmere College."
    note = older.replace("\ufb01", "fi")
    body = [
        "The herd was counted each spring from the ridge.",
        "Nobody has asked to end the count since then.",
    ]
    raw = pdf_bytes(
        [
            [
                DrawnLine("On the Counting of Herds", LEFT_MARGIN, 740.0, 16.0),
                DrawnLine("By Ada Quillfeather", LEFT_MARGIN, 710.0, 11.0),
                DrawnLine(body[0], LEFT_MARGIN, 680.0, 11.0),
                PiecedLine((body[1], SetOff("1")), LEFT_MARGIN, 666.0, 11.0),
                PiecedLine(
                    (SetOff("1", up=3.0, size=5.0), older.replace(stored, drawn)), LEFT_MARGIN, 90.0, 8.0
                ),
            ]
        ]
    )
    raw = with_joined_letters(raw)
    text = "\n\n".join(["On the Counting of Herds", "By Ada Quillfeather", " ".join(body)])
    _, shown = cite(tmp_path, None, raw, pdf_text=text)
    assert [line for line in shown.splitlines() if note in line] == [f"[1] about Ada Quillfeather: {note}"]
    _, shown = cite(tmp_path, None, raw, pdf_text=f"{text}\n\n1{older}")
    assert shown.count("Ada Quillfeather is a professor of") == 1  # as the text's last paragraph
