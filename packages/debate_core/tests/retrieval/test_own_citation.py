"""A page that names no author is cited to the people its own "how to cite" line names (v1-e09-t71, part 2;
the PM's ruling of 2026-12-27). Every page, person and book is invented."""

from __future__ import annotations

from typing import Final

import pytest

from debate_core.domain.enums import CitationFieldSource
from debate_core.retrieval.citation_harvest import harvest_page

TITLE: Final = "Silt Rises in the Harbor"
TEXT: Final = "Silt has risen in the harbor for nine years, and the ferries wait. " * 4


def authors(
    line: str,
    *,
    title: str = TITLE,
    heading: str = "How to Cite This Page",
    byline: str = "",
    head: str = '<meta property="og:site_name" content="Harper Lane">',
) -> list[tuple[tuple[str, ...], CitationFieldSource]]:
    """Whom a page with `line` under `heading` at its end names, and where that was read."""
    raw = (
        f"<html><head><title>{title}</title>{head}</head><body><h1>{title}</h1>{byline}<p>{TEXT}</p><p>{TEXT}</p>"
        f"<h2>{heading}</h2><p>{line}</p></body></html>"
    )
    found = harvest_page(raw.encode(), content_type="text/html", retrieved_url="https://harbor.example/tides")
    return [(candidate.value, candidate.source) for candidate in found.authors]


@pytest.mark.parametrize(
    ("line", "people"),
    [
        pytest.param(
            "Quell, M.I., Asher, T., and de la Cruz, J.-P. (2023). Silt Rises in the Harbor. In O. Vale and "
            "D. Pike (eds.), A Book of Tides, https://harbor.example/tides, accessed .",
            ("M.I. Quell", "T. Asher", "J.-P. de la Cruz"),
            id="a chapter, with its book's editors after the title",
        ),
        pytest.param(
            "Mara Quell and Tobin Asher, “Silt Rises in the Harbor,” Harbor Review, Vol. 4 (Spring 2017).",
            ("Mara Quell", "Tobin Asher"),
            id="full names, and the title in quotes",
        ),
        pytest.param(
            "Mara Quell. 2023. Silt Rises in the Harbor", ("Mara Quell",), id="nothing after the title"
        ),
    ],
)
def test_a_pages_own_citation_names_its_authors(line: str, people: tuple[str, ...]) -> None:
    assert authors(line) == [(people, CitationFieldSource.BYLINE)]


def test_a_short_title_counts_only_when_it_is_set_off() -> None:
    assert authors("Quell, M. (2023). “Low Water,” Harbor Review.", title="Low Water") != []
    assert authors("Quell, M. (2023). Low Water: A History. Harbor Review.", title="Low Water") == []
    assert authors("Quell, M. (2023) Low Water in the Harbor.", title="Low Water") == []


@pytest.mark.parametrize(
    "line",
    [
        pytest.param("Quell, M. (2023). What the Low Tide Leaves. Harbor Review.", id="another work's title"),
        pytest.param("Quell, M. (2023). Silt Rises in the Harbor Again. Review.", id="a longer title"),
        pytest.param(
            "Quell, M. (2023). Why Silt Rises in the Harbor. Review.", id="a title that begins before"
        ),
        pytest.param(
            "Quell, M. (2023). Silt Rises in the Harbor, and boats wait.", id="a title that goes on"
        ),
        pytest.param("Port Authority (2023). Silt Rises in the Harbor.", id="an organization"),
        pytest.param(
            "Quell, M., and Harbor Institute (2023). Silt Rises in the Harbor.", id="one of two is none"
        ),
        pytest.param("Harper Lane (2023). Silt Rises in the Harbor.", id="the site, named as a person is"),
        pytest.param("Harbor Example (2023). Silt Rises in the Harbor.", id="the site's address, as a name"),
        pytest.param("Ports Weekly (2023). Silt Rises in the Harbor.", id="a weekly"),
        pytest.param("Coast Gazette (2023). Silt Rises in the Harbor.", id="a gazette"),
        pytest.param("Daily Tide (2023). Silt Rises in the Harbor.", id="a daily"),
        pytest.param("Legal Aid (2023). Silt Rises in the Harbor.", id="a body for aid"),
        pytest.param("Staff (2023). Silt Rises in the Harbor.", id="staff"),
        pytest.param("Quell, Asher (2023). Silt Rises in the Harbor.", id="perhaps two surnames"),
        pytest.param("Quell, M. et al. (2023). Silt Rises in the Harbor.", id="et al."),
        pytest.param("Quell, M. (ed.) (2023). Silt Rises in the Harbor.", id="an editor before the title"),
        pytest.param("In Quell, M. (2023). Silt Rises in the Harbor.", id="in a book"),
        pytest.param("Mara Quell Silt Rises in the Harbor.", id="nothing between a name and the title"),
        pytest.param("(2023). Silt Rises in the Harbor.", id="nobody"),
    ],
)
def test_one_doubt_refuses_the_whole_line(line: str) -> None:
    assert authors(line) == []


GOOD: Final = "Quell, M. (2023). Silt Rises in the Harbor. Harbor Review."


@pytest.mark.parametrize(
    "heading", ["References", "Works cited", "Citation", "How to cite this entry in a paper"]
)
def test_a_reference_list_is_not_the_pages_own_citation(heading: str) -> None:
    assert authors(GOOD, heading=heading) == []


def test_a_page_that_names_somebody_is_not_read_for_its_citation() -> None:
    byline = "<div class='byline'>By Orin Vale</div>"
    organization = (
        '<script type="application/ld+json">{"@type": "Article", "author": '
        '{"@type": "Organization", "name": "Tidewater Institute"}}</script>'
    )

    assert authors(GOOD, byline=byline) == [(("Orin Vale",), CitationFieldSource.BYLINE)]
    assert authors(GOOD, head='<meta name="author" content="Orin Vale">') == [
        (("Orin Vale",), CitationFieldSource.META_TAG)
    ]
    assert authors(GOOD, head=organization) == []
