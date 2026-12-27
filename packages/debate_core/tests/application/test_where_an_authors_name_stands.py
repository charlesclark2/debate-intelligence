"""A name counts as a page's author by where it stands (v1-e09-t71; the PM's ruling of 2026-12-27).

Every page, person and address is invented. Mara Quell wrote the page; Dana Pike and Orin Vale wrote other
pages its menus and boxes list. Each page is cited by :meth:`CitationService.resolve`, as a retrieved page is,
with `cite.choose` asked, so a case shows the cite before the model's choice and all that the model is shown.
"""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Final

import pytest
from tests.fixtures.citation.citation_world import CitationWorld

from debate_core.application.citation_service import CitationService
from debate_core.application.cite_choice import CiteChooser
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain import Article, Citation
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.model_router import ScriptedModelRouter

REPOSITORY: Final = Path(__file__).resolve().parents[4]
URL: Final = "https://harbor.example/work/tides"
TITLE: Final = "Silt Rises in the Harbor"
TEXT: Final = (
    "Silt has risen in the harbor for nine years, and the port authority says that dredging it again would "
    "cost more than the ferries that depend on the channel have earned in the whole of that time."
)
CLASSED: Final = '<span class="author">{}</span>'
REL: Final = '<a rel="author" href="/people/1">{}</a>'
ITEMPROP: Final = '<span itemprop="author">{}</span>'
MARKS: Final = {"class": CLASSED, "rel": REL, "itemprop": ITEMPROP}


def page(
    under: str = "", *, above: str = "", after: str = "", title: str = TITLE, heading: str = TITLE
) -> bytes:
    """A page with `above` before its title, `under` between its title and its text, and `after` its text."""
    return (
        f"<html><head><title>{title}</title></head><body><div>{above}</div><h1>{heading}</h1>{under}"
        f"<p>{TEXT}</p><p>{TEXT}</p><p>{TEXT}</p>{after}</body></html>"
    ).encode()


def menu(mark: str, entry: str, around: str, *, short: bool = False) -> str:
    """Two other pages' titles, each with its writer; short titles are of two words."""
    titles = ("On Duty", "Low Water") if short else ("Why a River Changes Course", "What the Low Tide Leaves")
    return around.format(
        "".join(
            entry.format(title=title, name=mark.format(name))
            for title, name in zip(titles, ("Dana Pike", "Orin Vale"), strict=True)
        )
    )


NAV: Final = ('<li><a href="/e">{title}{name}</a></li>', "<nav><ul>{}</ul></nav>")
BOXES: Final = ('<div class="x7"><a href="/e">{title}</a><div>{name}</div></div>', '<div class="x6">{}</div>')
LIST: Final = ('<li><a href="/e">{title}</a> {name}</li>', "<ul>{}</ul>")


OTHERS_TITLE: Final = '<a href="/e">Why a River Changes Course</a>'
OTHERS_NAME: Final = CLASSED.format("Dana Pike")
ONE_ENTRY: Final = f"{OTHERS_TITLE} {OTHERS_NAME}"
ONE_LINK: Final = f'<a href="/e"><div>Low Water Again</div><div>{OTHERS_NAME}</div></a>'


def cited(raw: bytes) -> tuple[Citation, str]:
    """The cite of `raw` when the model chooses nothing, and all the model was shown."""
    router = ScriptedModelRouter([{}])

    async def scenario() -> Citation:
        world = CitationWorld()
        guard = StructuredOutputGuard(router, PromptRegistry.load(REPOSITORY / "prompts"))
        service = CitationService(
            articles=world.articles,
            snapshots=world.snapshots,
            edit_log=world.edit_log,
            chooser=CiteChooser(guard=guard),
        )
        article = await world.articles.save(
            Article(article_id="01JT0DE0000000000000000071", canonical_url=URL, title=URL)
        )
        snapshot = await world.add_snapshot(article, raw, URL, text=TEXT)
        return (await service.resolve(article, snapshot)).citation

    citation = asyncio.run(scenario())
    return citation, " ".join(str(value) for call in router.calls for value in call.prompt.variables.values())


# --------------------------------------------------------------------------------------------
# Other pages' writers
# --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("mark", MARKS)
@pytest.mark.parametrize(
    ("entry", "around"),
    [pytest.param(*NAV, id="nav"), pytest.param(*BOXES, id="div"), pytest.param(*LIST, id="ul")],
)
def test_a_menus_writer_is_no_author_no_candidate_and_no_excerpt(mark: str, entry: str, around: str) -> None:
    others = menu(MARKS[mark], entry, around)

    for raw in (page(after=others), page(above=others), page(after=others, heading="Another Heading Here")):
        citation, shown = cited(raw)

        assert citation.authors.value is None
        assert "Dana Pike" not in shown and "Orin Vale" not in shown


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param(page(above=menu(CLASSED, *LIST, short=True)), id="short titles just above the title"),
        pytest.param(page(after="<footer>Site by <b class='author'>Dana Pike</b></footer>"), id="a footer"),
        pytest.param(
            page(after="<div id='comments'>By <b class='author'>Dana Pike</b></div>"), id="comments"
        ),
        pytest.param(
            page(above=f"<div><div>{OTHERS_TITLE}</div>{OTHERS_NAME}</div>"), id="one entry above the title"
        ),
        pytest.param(page(after=f"<div>{ONE_ENTRY}</div>"), id="one entry after the text"),
        pytest.param(
            page(after="<div role='navigation'><b class='author'>Dana Pike</b></div>"),
            id="a menu by its role",
        ),
        pytest.param(page(after="<aside><b class='author'>Dana Pike</b></aside>"), id="a sidebar, no label"),
    ],
)
def test_a_name_from_another_part_of_the_page_is_nobodys_here(raw: bytes) -> None:
    citation, shown = cited(raw)

    assert citation.authors.value is None
    assert "Dana Pike" not in shown


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param(page(menu(CLASSED, *BOXES, short=True)), id="a menu of short titles"),
        pytest.param(page(ONE_LINK), id="a link under the title that says more than a name"),
        pytest.param(
            page(f"<ul><li><div>{OTHERS_NAME}</div>{OTHERS_TITLE}</li></ul>"), id="one item of a list"
        ),
        pytest.param(page(f"<div>{ONE_ENTRY}</div>"), id="one entry on one line"),
        pytest.param(page(f"<div>{OTHERS_NAME} {OTHERS_TITLE}</div>"), id="its writer named first"),
        pytest.param(
            page(f'<div><h4><a href="/e">Low Water</a></h4>{OTHERS_NAME}</div>'), id="a heading of two words"
        ),
    ],
)
def test_another_pages_entry_right_under_the_title_names_no_author(raw: bytes) -> None:
    """The model is still shown the first lines under the title as they stand, so the name is in them."""
    citation, shown = cited(raw)

    assert citation.authors.value is None
    assert "(byline)" not in shown and "byline:" not in shown


@pytest.mark.parametrize("mark", MARKS)
def test_other_pages_writers_are_not_added_to_the_pages_own(mark: str) -> None:
    raw = page(MARKS[mark].format("Mara Quell"), after=menu(MARKS[mark], *BOXES))

    citation, shown = cited(raw)

    assert (citation.authors.value, citation.authors.verified) == (("Mara Quell",), True)
    assert "Dana Pike" not in shown


def test_the_date_beside_another_pages_writer_is_not_the_pages_date() -> None:
    dated = '<div class="byline">Dana Pike <time datetime="2020-02-03">Then</time></div>'

    assert cited(page(after=menu("{}", *LIST) + f"<nav>{dated}</nav>"))[0].published_at.value is None
    assert cited(page(dated))[0].published_at.value is not None


# --------------------------------------------------------------------------------------------
# The page's own
# --------------------------------------------------------------------------------------------

MARAS_LINE: Final = f"<div>{CLASSED.format('Mara Quell')}</div>"
SHARE: Final = "".join(
    f'<div><a href="https://facebook.com/{n}">Share this page on site {n}</a></div>' for n in range(15)
)


@pytest.mark.parametrize(
    ("raw", "verified"),
    [
        pytest.param(page(above=CLASSED.format("Mara Quell")), True, id="just above the title"),
        pytest.param(page(REL.format("Mara Quell")), True, id="a link to the author's page"),
        pytest.param(
            page(
                f"<p>{CLASSED.format('Mara Quell')}, <a href='/x'>Director of the Harbor Law Program</a></p>"
            ),
            True,
            id="beside a link to where the author works",
        ),
        pytest.param(
            page(f"<div>{ONE_ENTRY}</div><p class='byline'>By Mara Quell</p>"),
            True,
            id="under another article and its writer on one line",
        ),
        pytest.param(page(SHARE + CLASSED.format("Mara Quell")), True, id="under fifteen share buttons"),
        pytest.param(
            page("<p>Mara Quell</p>", after=f"<aside>Author {CLASSED.format('Mara Quell')}</aside>"),
            True,
            id="a labelled sidebar, and under the title",
        ),
        pytest.param(
            page(after=f"<aside>Author {CLASSED.format('Mara Quell')}</aside>"),
            False,
            id="a labelled sidebar alone",
        ),
        pytest.param(page(after=CLASSED.format("Mara Quell")), False, id="after the text"),
        pytest.param(
            page(f"<div>{OTHERS_TITLE}{MARAS_LINE}{'<p>The river has moved.</p>' * 16}</div>"),
            False,
            id="in another article's entry, with a long summary",
        ),
        pytest.param(
            page(heading=f'<a href="/tides">{TITLE}</a> {CLASSED.format("Mara Quell")}'),
            True,
            id="beside the title, which links to the page itself",
        ),
        pytest.param(
            page(CLASSED.format("Mara Quell"), heading="Another Heading Here"),
            False,
            id="a page with no title found",
        ),
    ],
)
def test_a_name_away_from_the_title_is_kept_and_never_verified(raw: bytes, verified: bool) -> None:
    citation, shown = cited(raw)

    assert (citation.authors.value, citation.authors.verified) == (("Mara Quell",), verified)
    assert "Mara Quell" in shown


@pytest.mark.parametrize("under_the_title", [True, False])
def test_co_authors_under_one_another_are_not_a_menu(under_the_title: bool) -> None:
    first, second = (REL.format(name) for name in ("Mara J. Quell", "Tobin Asher"))
    people = f"<ul><li><h4>{first}</h4></li><li><h4>{second}, hydrologist</h4></li></ul>"

    citation, _ = cited(page(people) if under_the_title else page(after=people))

    assert citation.authors.value == ("Mara J. Quell", "Tobin Asher")
    assert citation.authors.verified is under_the_title


def test_away_from_the_title_only_a_persons_name_is_kept() -> None:
    assert cited(page(after=CLASSED.format("Governance Studies Desk")))[0].authors.value is None


def test_a_page_with_a_menu_and_its_own_citation_is_cited_to_the_people_that_names() -> None:
    raw = page(
        above=menu(CLASSED, *NAV),
        after=f"<h2>How to Cite This Page</h2><p>Quell, M., and Asher, T. (2023). {TITLE}. "
        "In O. Vale (ed.), A Book of Tides.</p>",
    )

    citation, _ = cited(raw)

    assert (citation.authors.value, citation.authors.verified) == (("M. Quell", "T. Asher"), True)
