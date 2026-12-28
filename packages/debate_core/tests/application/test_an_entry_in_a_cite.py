"""What an encyclopedia entry says about itself, in its cite: the encyclopedia, the date of its revision, and
its heading in place of a garbled title (v1-e09-t82). Every page, person and book is invented."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

import pytest

from debate_core.application.citation_service import format_cite, resolve_citation
from debate_core.application.cite_choice import cite_offer
from debate_core.application.ports.doi_metadata import DoiDate, DoiWork
from debate_core.domain import Citation, CitationField, ProvenanceMode
from debate_core.domain.enums import CitationFieldSource
from debate_core.retrieval.citation_harvest import CitationCandidates, harvest_page

BYLINE: Final = CitationFieldSource.BYLINE
HEURISTIC: Final = CitationFieldSource.HEURISTIC
RETRIEVED: Final = ProvenanceMode.PUBLISHER_RETRIEVED
NAME: Final = "Harbor Encyclopedia of Tides"
TITLED: Final = f"Low Water ({NAME})"
META: Final = (
    '<meta name="citation_title" content="Low Water"><meta name="citation_author" content="Quell, Mara">'
    '<meta name="citation_publication_date" content="2003/05/20">'
)
HEADER: Final = f'<div id="header"><div id="site-title"><a href="../../index.html">{NAME}</a></div></div>'
FOOTER: Final = (
    f'<div id="footer"><p>The {NAME} is <a href="/info">copyright © 2026</a> by The Tide Lab</p></div>'
)
TEXT: Final = "Low water leaves the harbor dry for an hour, and the ferries wait for the flood. " * 4


def harvest(
    title: str = TITLED,
    *,
    head: str = META,
    header: str = "",
    heading: str = "<h1>Low Water</h1>",
    under: str = "",
    text: str = "",
    footer: str = "",
) -> CitationCandidates:
    raw = (
        f"<html><head><title>{title}</title>{head}</head><body>{header}{heading}{under}<p>{TEXT}</p>{text}"
        f"<p>{TEXT}</p>{footer}</body></html>"
    )
    return harvest_page(
        raw.encode(), content_type="text/html", retrieved_url="https://harbor.example/entries/low-water/"
    )


def cite(candidates: CitationCandidates, work: DoiWork | None = None) -> Citation:
    return resolve_citation(
        candidates, work, provenance_mode=RETRIEVED, accessed_at=datetime(2026, 12, 27, tzinfo=UTC)
    )


def stated[ValueT](field: CitationField[ValueT]) -> tuple[ValueT | None, CitationFieldSource, bool]:
    return field.value, field.source, field.verified


# The publication ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "places",
    [
        pytest.param({"header": HEADER}, id="the header, linked to the site's front page"),
        pytest.param({"header": f"<header><p>{NAME.upper()}</p></header>"}, id="the header, not linked"),
        pytest.param({"footer": FOOTER}, id="the copyright line, the name first"),
        pytest.param(
            {"footer": f"<footer>© 2003–2026 {NAME}. All rights reserved.</footer>"}, id="the name last"
        ),
        pytest.param({"footer": f"<p>Copyright © 2026 by the {NAME}</p>"}, id="a last line in no footer"),
    ],
)
def test_two_places_that_name_the_encyclopedia_verify_it(places: dict[str, str]) -> None:
    assert stated(cite(harvest(**places)).publication) == (NAME, BYLINE, True)


@pytest.mark.parametrize(
    ("title", "places"),
    [
        pytest.param(TITLED, {}, id="the title"),
        pytest.param("Low Water", {"header": HEADER}, id="the header"),
        pytest.param("Low Water", {"footer": FOOTER}, id="the copyright line"),
        pytest.param("Low Water", {"header": HEADER, "footer": FOOTER}, id="both, and not the title"),
        pytest.param(
            f"Low Water: A Guide ({NAME})", {"header": HEADER}, id="after more than the stated title"
        ),
    ],
)
def test_one_place_alone_names_the_encyclopedia_unverified(title: str, places: dict[str, str]) -> None:
    assert stated(cite(harvest(title, **places)).publication) == (NAME, HEURISTIC, False)


@pytest.mark.parametrize(
    "places",
    [
        pytest.param({"text": f"<p>{NAME}</p>"}, id="the text"),
        pytest.param({"text": f"<p>© 2012 {NAME}</p><p>{TEXT}</p>" * 3}, id="a notice in the text"),
        pytest.param({"footer": f"<h2>References</h2><ul><li>© 2012 {NAME}</li></ul>"}, id="the references"),
        pytest.param({"footer": f"<p>© 2012 {NAME}</p>" + "<p>Low tide</p>" * 6}, id="a line above the last"),
        pytest.param({"footer": f"<blockquote><footer>© {NAME}</footer></blockquote>"}, id="a quoted source"),
        pytest.param({"footer": f"<footer>Photo © 2012 {NAME}</footer>"}, id="a photo's credit"),
        pytest.param(
            {"footer": f"<footer>© 2026 {NAME} Trust</footer>"}, id="another name that begins with it"
        ),
        pytest.param({"footer": f"<footer><a href='/'>{NAME}</a></footer>"}, id="a footer with no copyright"),
        pytest.param({"header": f"<header><ul><li>{NAME}</li></ul></header>"}, id="the header's list"),
        pytest.param({"header": f"<header><nav><a href='/'>{NAME}</a></nav></header>"}, id="the menu"),
        pytest.param({"header": f"<header><a href='/tides/'>{NAME}</a></header>"}, id="a link to a section"),
        pytest.param(
            {"header": f"<header><a href='https://o.example/'>{NAME}</a></header>"}, id="another site"
        ),
        pytest.param(
            {"header": f"<header><a href='/'>Harbor News</a><p>{NAME}</p></header>"},
            id="beside the site's name",
        ),
        pytest.param(
            {"header": f"<header><a href='/'><img alt='Harbor News'></a><p>{NAME}</p></header>"},
            id="beside the site's logo",
        ),
        pytest.param(
            {"heading": f"<header><h1>Low Water</h1><p>{NAME}</p></header>"}, id="under the title in a header"
        ),
        pytest.param(
            {"footer": f"<footer>© 2012 {NAME}. Reprinted by permission.</footer>"}, id="a reprint's notice"
        ),
        pytest.param({"text": f"<header><a href='/'>{NAME}</a></header>"}, id="a header under the title"),
        pytest.param(
            {"header": f"<article><header>{NAME}</header></article>"}, id="another article's header"
        ),
    ],
)
def test_the_name_anywhere_else_verifies_nothing(places: dict[str, str]) -> None:
    assert stated(cite(harvest(**places)).publication) == (NAME, HEURISTIC, False)
    assert cite(harvest("Low Water", **places)).publication == CitationField[str]()


@pytest.mark.parametrize(
    ("name", "head"),
    [
        pytest.param("Opinion", META, id="a section"),
        pytest.param("Guest Essay", META, id="a kind of article"),
        pytest.param("tide", META, id="a word that tells two titles apart"),
        pytest.param("2023", META, id="a year"),
        pytest.param("Or Is It?", META, id="a question"),
        pytest.param("Mara Quell", META, id="the author"),
    ],
)
def test_words_in_brackets_that_name_no_publication_are_none(name: str, head: str) -> None:
    header = f"<header><a href='/'>{name}</a></header>"

    assert cite(harvest(f"Low Water ({name})", head=head, header=header)).publication == CitationField[str]()


def test_a_line_of_the_header_that_is_no_link_verifies_only_an_encyclopedia() -> None:
    linked, plain = "<header><a href='/'>Tide Desk</a></header>", "<header><p>Tide Desk</p></header>"

    assert stated(cite(harvest("Low Water (Tide Desk)", header=linked)).publication)[1:] == (BYLINE, True)
    assert stated(cite(harvest("Low Water (Tide Desk)", header=plain)).publication)[1:] == (HEURISTIC, False)


def test_the_title_alone_names_none_in_one_word_or_in_what_og_title_states() -> None:
    whole = META + '<meta property="og:title" content="Low Water (Harbor Tides)">'

    assert cite(harvest("Low Water (Tidepool)")).publication == CitationField[str]()
    assert cite(harvest("Low Water (Harbor Tides)", head=whole)).publication == CitationField[str]()


def test_brackets_that_belong_to_the_entrys_title_name_no_publication() -> None:
    head = META.replace("Low Water", "Low Water (Harbor Tides)")

    found = cite(harvest("Low Water (Harbor Tides)", head=head, heading="<h1>Low Water (Harbor Tides)</h1>"))

    assert found.publication == CitationField[str]()
    assert found.title.value == "Low Water (Harbor Tides)"


def test_a_publication_the_metadata_states_comes_first() -> None:
    head = f'{META}<meta property="og:site_name" content="The Tide Lab">'

    found = harvest(head=head, header=HEADER, footer=FOOTER)

    assert [candidate.value for candidate in found.publication] == ["The Tide Lab"]


# The date of a revised entry --------------------------------------------------------------------------

REVISED: Final = "<em>First published Tue May 20, 2003; substantive revision Wed Oct 4, 2023</em>"


@pytest.mark.parametrize(
    ("under", "printed"),
    [
        pytest.param(f"<div id='pubinfo'>{REVISED}</div>", "October 4, 2023", id="on one line"),
        pytest.param(
            "<p>First published: 20 May 2003</p><p>Substantive revision: 4 October 2023</p>",
            "October 4, 2023",
            id="on two lines",
        ),
        pytest.param(
            "<p>First published May 20, 2003; substantively revised October 2023</p>",
            "October 2023",
            id="a revision with no day",
        ),
    ],
)
def test_a_revised_entry_is_dated_by_its_revision(under: str, printed: str) -> None:
    found = cite(harvest(under=under))
    formatted = format_cite(found, provenance_mode=RETRIEVED)

    assert formatted.short_cite == "Quell 23"
    assert printed in formatted.full_cite
    assert (found.published_at.source, found.published_at.verified) == (BYLINE, True)


@pytest.mark.parametrize(
    ("under", "text"),
    [
        pytest.param("<p>First published Tue May 20, 2003</p>", "", id="never revised"),
        pytest.param("<p>First published May 20, 2003; updated October 4, 2023</p>", "", id="updated"),
        pytest.param(
            "<p>Updated <time datetime='2023-10-04'>October 4, 2023</time></p>", "", id="a news page"
        ),
        pytest.param("<p>Substantive revision October 4, 2023</p>", "", id="no first publication beside it"),
        pytest.param("", f"<p>{TEXT}</p>" * 9 + f"<p>{REVISED}</p>", id="far below the title"),
        pytest.param(
            REVISED.replace("May 20, 2003", "Jun 2, 1999"), "", id="another work's first publication"
        ),
        pytest.param(REVISED.replace("Oct 4, 2023", "Oct 4, 1923"), "", id="a revision before it"),
        pytest.param(f"<aside>{REVISED}</aside>", "", id="a box beside the article"),
    ],
)
def test_no_other_date_is_a_revision(under: str, text: str) -> None:
    assert cite(harvest(under=under, text=text)).published_at.value == datetime(2003, 5, 20, tzinfo=UTC)


def test_a_revision_comes_before_the_date_crossref_holds() -> None:
    work = DoiWork(doi="10.1234/tide", dates=(DoiDate(kind="published", year=2003, month=5, day=20),))

    assert cite(harvest(under=REVISED), work).published_at.value == datetime(2023, 10, 4, tzinfo=UTC)


def test_a_revision_is_the_only_date_a_model_is_offered() -> None:
    found = harvest(under=REVISED)

    offer = cite_offer(cite(found), found, ())

    assert [date.moment for date in offer.dates] == [datetime(2023, 10, 4, tzinfo=UTC)]


# A garbled title ------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("structured", "opengraph", "title"),
    [
        pytest.param(
            "The Harbor\ufffds Low Water", "The Harbor’s Low Water", "The Harbor’s Low Water", id="garbled"
        ),
        pytest.param(
            "The Harbor?s Low Water", "Low Water", "The Harbor?s Low Water", id="og:title disagrees"
        ),
        pytest.param(
            "The Harbors Low Waters", "The Harbor’s Low Water", "The Harbors Low Waters", id="a letter"
        ),
        pytest.param(
            "The Harbor?s Low Water 2", "The Harbor’s Low Water", "The Harbor?s Low Water 2", id="a digit"
        ),
    ],
)
def test_a_garbled_title_gives_way_to_the_heading(structured: str, opengraph: str, title: str) -> None:
    head = (
        f'<script type="application/ld+json">{{"@type": "Article", "headline": "{structured}"}}</script>'
        f'<meta property="og:title" content="{opengraph}">'
    )

    found = cite(harvest("Low Water", head=head, heading="<h1>The Harbor’s Low Water</h1>"))

    assert (found.title.value, found.title.verified) == (title, True)
