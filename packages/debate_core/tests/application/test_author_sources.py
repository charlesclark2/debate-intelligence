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
from debate_core.application.citation_service import (
    CitationResolution,
    CitationService,
    format_cite,
    undated_or_old_credentials,
)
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
    linked_pages: bool = True,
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
            linked_pages=linked_pages,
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


INSTITUTION_TAG: Final = (
    '<meta name="citation_author" content="Mara Quell">'
    '<meta name="citation_author_institution" content="Harbor News">'
)
IN_HER_WORDS: Final = (
    b"<html><body><h1>Mara Quell</h1><p>I am a tides editor at Harbor News.</p></body></html>"
)


@pytest.mark.parametrize(
    ("head", "pages", "linked", "quals", "origin"),
    [
        pytest.param(INSTITUTION_TAG, {}, True, "Harbor News", "region 1", id="the page's author tags"),
        pytest.param(INSTITUTION_TAG, {}, False, "Harbor News", "region 1", id="the same in a web cut"),
        pytest.param(
            "",
            {HERS: IN_HER_WORDS},
            True,
            "tides editor at Harbor News",
            f"region 1 of {HERS}",
            id="her own page",
        ),
        pytest.param(
            "", {HERS: IN_HER_WORDS}, False, "tides editor at Harbor News", None, id="her page in a web cut"
        ),
    ],
)
def test_a_credential_nothing_on_the_article_shows_is_cited_to_where_it_stands(
    tmp_path: Path, head: str, pages: dict[str, bytes], linked: bool, quals: str, origin: str | None
) -> None:
    """v1-e09-t103. Neither is ever verified. A web cut reads no linked page, so it offers nothing there."""
    answer = {"quals": [{"author": 1, "quals": quals, "regions": [1]}]}
    resolution, _ = cite(tmp_path, Fetcher(pages), article(head=head), answer, linked_pages=linked)

    credentials = resolution.citation.author_credentials
    assert (credentials.value, credentials.verified) == (quals if origin else None, False)
    if origin:
        assert credentials.raw == f"cite.choose@1.1.0: quals from {origin}"


def test_a_page_read_once_is_kept_and_not_asked_for_again(tmp_path: Path) -> None:
    fetcher = Fetcher({HERS: HER_PAGE})
    _, first = cite(tmp_path, fetcher, article())
    _, again = cite(tmp_path, fetcher, article(), may_fetch=False)

    assert (fetcher.asked, again) == ([HERS], first)


def test_with_linked_pages_off_the_authors_own_page_is_neither_asked_for_nor_read_from_the_store(
    tmp_path: Path,
) -> None:
    """v1-e42-t10. The page is saved first, by a cite that may read it."""
    cite(tmp_path, Fetcher({HERS: HER_PAGE}), article())
    fetcher = Fetcher({HERS: HER_PAGE})

    _, regions = cite(tmp_path, fetcher, article(), linked_pages=False)

    assert fetcher.asked == []
    assert "Silt rose." in regions
    assert HERS not in regions and "tides editor" not in regions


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


@pytest.mark.parametrize(
    "body",
    [
        pytest.param("<h3>Mara Quell</h3><p>More From This Expert</p>", id="a label of the page"),
        pytest.param("<p>Mara Quell: So you asked the experts at Tide College?</p>", id="what they say"),
        pytest.param("<div class='bio'><p>Mara Quell thanks the Harbor Institute.</p></div>", id="thanks"),
    ],
)
def test_words_that_are_no_role_do_not_stop_the_authors_page_from_being_read(
    tmp_path: Path, body: str
) -> None:
    fetcher = Fetcher({HERS: HER_PAGE})
    resolution, regions = cite(tmp_path, fetcher, article(body), WRITTEN)

    assert fetcher.asked == [HERS]
    assert "xpert" not in regions.split("about Mara Quell, from")[0].partition("[2]")[0]
    assert resolution.citation.author_credentials.value == "tides editor at Harbor News"


def test_a_link_on_the_name_that_leads_back_to_the_article_is_not_fetched(tmp_path: Path) -> None:
    fetcher = Fetcher()
    raw = article().replace(b"/by/mara-quell", b"/2026/silt#mara")
    cite(tmp_path, fetcher, raw, url=f"{URL}?error=no-cookies&code=7")
    assert fetcher.asked == []


def test_a_label_under_the_title_is_no_role_of_an_author_the_model_names(tmp_path: Path) -> None:
    raw = (
        b"<html><head><title>Silt</title></head><body><h1>Silt</h1><h2>Authors</h2><p>Mara Quell</p>"
        b"<h2>Advisor</h2><p>Ines Reed</p><p>Silt rose.</p></body></html>"
    )
    answer = {
        "author_names": [{"region": 1, "name": "Mara Quell"}],
        "quals": [{"author": 1, "quals": "Advisor", "regions": [1]}],
    }
    resolution, regions = cite(tmp_path, None, raw, answer)

    assert "[1] under the title: Authors / Mara Quell / Advisor / Ines Reed" in regions
    assert resolution.citation.authors.value == ("Mara Quell",)
    assert resolution.citation.author_credentials.value is None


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


# What a PDF prints with an author's name (v1-e09-t102) ------------------------------------------------------

FROM_2018: Final = ("Counting the Silt", "March 4, 2018")


def pdf(*lines: str) -> bytes:
    """A page of `lines` from its top, the first its title, and a note at its foot."""
    tops = [740.0, *(700.0 - 15 * at for at in range(len(lines)))]
    sizes = [18.0, *[11.0] * len(lines)]
    note = DrawnLine("* Hydrologist, Harbor Institute, mara@tide-college.example.", LEFT_MARGIN, 90.0, 8.0)
    drawn = [
        DrawnLine(line, LEFT_MARGIN, top, size) for line, top, size in zip(lines, tops, sizes, strict=False)
    ]
    return pdf_bytes([[*drawn, note]])


def test_a_credential_printed_in_a_pdf_is_shown_checked_and_dated_as_any_other(tmp_path: Path) -> None:
    said = {"quals": [{"author": 1, "quals": "Hydrologist, Harbor Institute", "regions": [1]}]}
    raw = pdf(*FROM_2018, "By Mara Quell*", "", "", "Silt rose.")

    resolution, shown = cite(tmp_path, None, raw, said, pdf_text="Counting the Silt\n\nSilt rose.")

    assert "about Mara Quell: Mara Quell, Hydrologist, Harbor Institute" in shown.splitlines()[0]
    assert "tide-college" not in shown
    assert "Mara Quell, Hydrologist, Harbor Institute (as of 2018)" in printed(resolution)


@pytest.mark.parametrize(
    ("credit", "written"),
    [
        pytest.param("Text by Professor Mara Quell, May 2015", "Professor", id="their own title"),
        pytest.param("Text by Mara Quell. Design by Professor Dana Pike.", None, id="another's title"),
    ],
)
def test_the_title_before_the_author_in_a_pdfs_closing_credit_is_their_post_without_a_byline(
    tmp_path: Path, credit: str, written: str | None
) -> None:
    answer = {"quals": [{"author": 1, "quals": "Professor", "regions": [1, 2]}]}
    raw = pdf("Counting the Silt", "", "Silt rose.", "", credit)

    resolution, _ = cite(tmp_path, None, raw, answer, pdf_text=f"Counting the Silt\n\nSilt rose.\n\n{credit}")

    assert resolution.citation.authors.value == ("Mara Quell",)
    assert resolution.citation.author_credentials.value == written


@pytest.mark.parametrize(
    ("region", "written"),
    [
        pytest.param("Mara Quell Tide Institute", "Tide Institute", id="in the region it cites"),
        pytest.param("Mara Quell", None, id="in no region"),
    ],
)
def test_a_line_under_a_name_that_only_the_model_found_is_that_authors_where_the_region_shows_it(
    tmp_path: Path, region: str, written: str | None
) -> None:
    answer = {
        "author_names": [{"region": 2, "name": "Mara Quell"}],
        "quals": [{"author": 1, "quals": "Tide Institute", "regions": [2]}],
    }
    raw = pdf("Counting the Silt", "Mara Quell", "Tide Institute")

    resolution, _ = cite(tmp_path, None, raw, answer, pdf_text=f"Counting the Silt\n\n{region}")

    assert resolution.citation.author_credentials.value == written


@pytest.mark.parametrize(
    ("line", "theirs"),
    [
        pytest.param(
            "Mara Quell, Tide Institute Dana Pike, Marsh Institute",
            ["Mara Quell, Tide Institute"],
            id="the next one's place",
        ),
        pytest.param('Mara Quell, "Harbor Institute Silt" (2015).', [], id="a work in a reference list"),
    ],
)
def test_a_line_of_a_pdfs_text_gives_its_author_only_what_is_about_them(
    tmp_path: Path, line: str, theirs: list[str]
) -> None:
    raw = pdf("Counting the Silt", "By Mara Quell", "", "", line)
    _, shown = cite(tmp_path, None, raw, pdf_text=f"Counting the Silt\n\nBy Mara Quell\n\n{line}")
    assert [said.partition(": ")[2] for said in shown.splitlines() if " about " in said] == theirs


# The year an old role is as of, and a bio cut off by its page (v1-e09-t52) -----------------------------


def dated(body: str, published: str | None = "2018-03-04", *, head: str = "", **page: Any) -> bytes:
    day = f'<meta property="article:published_time" content="{published}T08:00:00Z">' if published else ""
    return article(body, head=day + head, **page)


def printed(resolution: CitationResolution) -> str:
    return format_cite(resolution.citation, provenance_mode=resolution.provenance_mode).full_cite


HYDROLOGIST: Final = "hydrologist at Harbor Institute"
BIO: Final = f"Mara Quell is a {HYDROLOGIST}."
SAYS_SO: Final = {"quals": [{"author": 1, "quals": HYDROLOGIST, "regions": [1]}]}


@pytest.mark.parametrize(
    ("raw", "answer", "role"),
    [
        pytest.param(dated(""), WRITTEN, "Mara Quell (tides editor at Harbor News)", id="their own page"),
        pytest.param(
            dated(f"<p>Mara Quell was a {HYDROLOGIST}.</p>"),
            SAYS_SO,
            f"Mara Quell (former {HYDROLOGIST})",
            id="a past role",
        ),
        pytest.param(
            dated(f"<p>{BIO}</p><p>Bio updated May 2021</p>"),
            SAYS_SO,
            f"Mara Quell, {HYDROLOGIST} (as of 2021)",
            id="a date printed for the bio",
        ),
        pytest.param(
            dated(f"<p>{BIO} Their book Low Water came out in 2022.</p>"),
            SAYS_SO,
            f"Mara Quell, {HYDROLOGIST} (as of 2022)",
            id="a later year in the bio",
        ),
        pytest.param(
            dated(f"<p>{BIO} Their grant runs to 2031.</p>"),
            SAYS_SO,
            f"Mara Quell, {HYDROLOGIST} (as of 2018)",
            id="a year after the day of the fetch",
        ),
        pytest.param(
            dated(
                f"<p>{BIO}</p>", head='<meta property="article:modified_time" content="2023-05-06T08:00:00Z">'
            ),
            SAYS_SO,
            f"Mara Quell, {HYDROLOGIST} (as of 2018)",
            id="any other bio, whatever the page's hidden date",
        ),
        pytest.param(dated(f"<p>{BIO}</p>", None), SAYS_SO, f"Mara Quell ({HYDROLOGIST})", id="no date"),
    ],
)
def test_an_old_role_is_printed_with_the_year_it_is_as_of(
    tmp_path: Path, raw: bytes, answer: Mapping[str, Any], role: str
) -> None:
    resolution, _ = cite(tmp_path, Fetcher({HERS: HER_PAGE}), raw, answer)

    assert f"[{role}; " in printed(resolution)
    assert "as of" not in (resolution.citation.author_credentials.value or "")


def test_a_role_read_on_an_authors_own_page_has_no_year_beside_one_the_old_article_gives(
    tmp_path: Path,
) -> None:
    raw = dated("<p>Tobin Asher is a pilot at Port Authority.</p>", authors=("Mara Quell", "Tobin Asher"))
    answer = {
        "quals": [
            {"author": 1, "quals": "tides editor at Harbor News", "regions": [1, 2, 3]},
            {"author": 2, "quals": "pilot at Port Authority", "regions": [1, 2, 3]},
        ]
    }
    resolution, _ = cite(tmp_path, Fetcher({HERS: HER_PAGE}), raw, answer)

    assert (
        "(Mara Quell, tides editor at Harbor News; Tobin Asher, pilot at Port Authority (as of 2018))"
    ) in printed(resolution)


JOB: Final = (
    '<script type="application/ld+json">{"@type": "NewsArticle", "author": {"@type": "Person", '
    '"name": "Mara Quell", "jobTitle": "Hydrologist", "worksFor": {"name": "Harbor Institute"}}}</script>'
)


@pytest.mark.parametrize("chooser", [True, False])
def test_the_bio_a_reader_sees_wins_over_a_job_the_hidden_data_gives_as_present(
    tmp_path: Path, chooser: bool
) -> None:
    raw = dated(f"<p>Mara Quell was a {HYDROLOGIST}.</p>", head=JOB)

    resolution, _ = cite(tmp_path, None, raw, SAYS_SO, chooser=chooser)

    credentials = resolution.citation.author_credentials
    assert "former hydrologist" in (credentials.value or "").casefold()
    assert not credentials.verified
    assert "as of" not in printed(resolution)


@pytest.mark.parametrize("chooser", [True, False])
def test_a_job_only_the_hidden_data_gives_has_no_year_when_the_page_shows_another(
    tmp_path: Path, chooser: bool
) -> None:
    raw = dated("<p>Mara Quell is an editor at Tide News.</p>", head=JOB)
    answer = {"quals": [{"author": 1, "quals": "Hydrologist", "regions": [1, 2]}]}

    resolution, _ = cite(tmp_path, None, raw, answer, chooser=chooser)

    assert "Hydrologist" in (resolution.citation.author_credentials.value or "")
    assert "as of" not in printed(resolution)
    assert [old.the_shown_bio_differs for old in undated_or_old_credentials(resolution.citation)] == [True]


HERE: Final = '<meta property="og:site_name" content="Harbor Institute">'


@pytest.mark.parametrize("chooser", [True, False])
@pytest.mark.parametrize(
    ("bio", "former"),
    [
        pytest.param(f"A former {HYDROLOGIST}, Mara Quell now writes books.", True, id="before the name"),
        pytest.param("Mara Quell left Harbor Institute, where she was hydrologist.", True, id="a job left"),
        pytest.param("Mara Quell was a scientist and hydrologist at Port College.", False, id="elsewhere"),
        pytest.param(f"Mara Quell hired a former {HYDROLOGIST}, Dana Pike.", False, id="someone else's"),
        pytest.param(f"Quell is a former {HYDROLOGIST}.", False, id="either of two authors of one surname"),
    ],
)
def test_a_present_job_in_the_hidden_data_gives_way_only_to_the_same_authors_former_one(
    tmp_path: Path, chooser: bool, bio: str, former: bool
) -> None:
    raw = dated(f"<p>{bio}</p>", head=JOB + HERE, authors=("Mara Quell", "Doran Quell"))
    answer = {"quals": [{"author": 1, "quals": "Hydrologist, Harbor Institute", "regions": [1]}]}

    resolution, regions = cite(tmp_path, None, raw, answer, chooser=chooser)

    credentials = (resolution.citation.author_credentials.value or "").casefold()
    assert ("hydrologist" in credentials.replace("former hydrologist", "")) is not former
    assert ("former" in credentials) is former
    assert not chooser or ("about Mara Quell: Mara Quell: Hydrologist" in regions) is not former


def test_a_job_that_the_authors_own_page_calls_former_is_not_read_from_its_hidden_data(
    tmp_path: Path,
) -> None:
    """The fourth rule of v1-e09-t101 that no test held (v1-e09-t102)."""
    page = f"<html><head>{JOB}</head><body><p>Mara Quell is a former {HYDROLOGIST}.</p></body></html>"

    _, regions = cite(tmp_path, Fetcher({HERS: page.encode()}), article())

    about = [line for line in regions.splitlines() if " about " in line]
    assert about == [f"[1] about Mara Quell, from {HERS}: Mara Quell is a former {HYDROLOGIST}."]


@pytest.mark.parametrize("chooser", [True, False])
@pytest.mark.parametrize(
    ("title", "bio"),
    [
        pytest.param("Director", "a former editor at Tide News", id="another job in the description"),
        pytest.param(
            "Director and editor", "a former editor at Harbor Institute", id="one of two in the title"
        ),
    ],
)
def test_only_the_job_the_bio_calls_former_is_former(
    tmp_path: Path, chooser: bool, title: str, bio: str
) -> None:
    job = (
        f'<script type="application/ld+json">{{"@type": "NewsArticle", "author": {{"@type": "Person", '
        f'"name": "Mara Quell", "jobTitle": "{title}", "affiliation": "Harbor Institute", '
        '"description": "Mara Quell is an editor at Tide News."}}</script>'
    )
    answer = {"quals": [{"author": 1, "quals": "Director, Harbor Institute", "regions": [1]}]}

    raw = dated(f"<p>Mara Quell is {bio}.</p>", head=job)
    resolution, _ = cite(tmp_path, None, raw, answer, chooser=chooser)

    credentials = resolution.citation.author_credentials.value or ""
    assert credentials.removeprefix("Mara Quell, ").startswith("Director")
    assert credentials.endswith("Harbor Institute")
    assert "former Director" not in credentials


@pytest.mark.parametrize(
    ("bio", "expected"),
    [
        (
            "Mara Quell, whose research is funded by the Harbor Foundation, is a professor at Tide College.",
            "Mara Quell is a professor at Tide College.",
        ),
        (
            "Mara Quell is grateful to Tide College, where she is a professor.",
            "Mara Quell is grateful to Tide College, where she is a professor.",
        ),
        ("Mara Quell is grateful to Dana Pike at Tide College, where she is a professor.", None),
        ("Mara Quell thanks Dana Pike, who teaches at Port College and is a dean at Tide College.", None),
    ],
)
def test_a_marked_bio_keeps_the_authors_own_post_beside_thanks(
    tmp_path: Path, bio: str, expected: str | None
) -> None:
    raw = article(f"<div class='author-bio'><p>{bio}</p></div>")
    resolution, _ = cite(tmp_path, None, raw, chooser=False)
    assert resolution.citation.author_credentials.value == expected


REVISED: Final = "<p>First published Tue May 20, 2003; substantive revision Sun Mar 4, 2018</p>"


@pytest.mark.parametrize("chooser", [True, False])
def test_a_revised_entrys_role_is_as_of_the_revision_whoever_wrote_it(tmp_path: Path, chooser: bool) -> None:
    """The model's, and the one read from the page: neither is as of the year its bio names."""
    bio = f"<div class='author-bio'><p>{BIO} Their book Low Water came out in 2022.</p></div>"
    raw = article(f"<h1>Silt</h1>{REVISED}{bio}")

    resolution, _ = cite(tmp_path, None, raw, SAYS_SO, chooser=chooser)

    source = resolution.citation.author_credentials.source
    assert (source is CitationFieldSource.MODEL) is chooser
    assert "(as of 2018)" in printed(resolution)


CUT_OFF: Final = "Mara Quell is a hydrologist who studies how silt moves through the harbor"


@pytest.mark.parametrize(
    "body",
    [
        pytest.param(f"<p>{CUT_OFF}\u2026</p>", id="an ellipsis"),
        pytest.param(f"<p>{CUT_OFF} and <a href='#more'>Read more</a></p>", id="read more, in its paragraph"),
        pytest.param(f"<p>{CUT_OFF} and</p><p><a href='#more'>Read more</a></p>", id="read more, after it"),
    ],
)
def test_a_bio_its_page_cuts_off_is_read_whole_on_the_page_it_links(tmp_path: Path, body: str) -> None:
    fetcher = Fetcher({HERS: HER_PAGE})

    resolution, regions = cite(tmp_path, fetcher, dated(body), WRITTEN)

    assert fetcher.asked == [HERS]
    assert f"about Mara Quell, from {HERS}: Mara Quell is a tides editor at Harbor News." in regions
    assert "[Mara Quell (tides editor at Harbor News); " in printed(resolution)


def test_a_cut_off_bio_keeps_what_it_says_when_the_whole_one_cannot_be_read(tmp_path: Path) -> None:
    fetcher = Fetcher(fails="refused")
    answer = {"quals": [{"author": 1, "quals": "hydrologist", "regions": [1]}]}

    resolution, _ = cite(tmp_path, fetcher, dated(f"<p>{CUT_OFF}\u2026</p>"), answer)

    assert fetcher.asked == [HERS]
    assert resolution.choice_warning is None
    assert "[Mara Quell, hydrologist (as of 2018); " in printed(resolution)
