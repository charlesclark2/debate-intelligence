"""Whom a PDF names as its author when no "By" line does, and whom it only mentions (v1-e09-t105).

Every page, name, title and place is made up.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from io import BytesIO
from typing import Final

import pypdf
import pytest
from tests.fixtures.extraction.build_pdf_fixtures import Drawn, DrawnLine, PiecedLine, SetOff, pdf_bytes

from debate_core.domain.enums import CitationFieldSource
from debate_core.integrations.pdf_extractor import PdfMetadataReader
from debate_core.retrieval.citation_harvest import CitationCandidates

WHO: Final = "who studied the harbor for the board"
type Line = str | tuple[str | SetOff, ...]

MARA, TOBIN, INES = "Mara Quell", "Tobin Asher", "Ines Reed"
DANA: Final = "Dana L. Pike"
"""Somebody a page names who is not its author. The initial shows a person, so that only the part the page
gives them can refuse the name."""
TITLE: Final = "Counting the Silt Again"
PROFESSOR: Final = "Professor of Hydrology, Harbor University"
BODY: Final = (
    "The silt in the harbor was counted each spring by the board and its clerks.",
    "Nobody has asked to end the count since then, and the marsh went on growing.",
)


def up(mark: str) -> SetOff:
    return SetOff(mark, up=4.0, size=6.0)


def down(lines: Sequence[Line], top: float, size: float) -> list[Drawn]:
    """`lines` under one another from `top`; an empty one leaves a gap."""
    return [
        DrawnLine(line, 72.0, top - at * (size + 3), size)
        if isinstance(line, str)
        else PiecedLine(line, 72.0, top - at * (size + 3), size)
        for at, line in enumerate(lines)
        if line
    ]


def page(
    head: Sequence[Line], foot: Sequence[Line] = (), *, title: str = TITLE, size: float = 18.0
) -> list[Drawn]:
    """A first page: its title, `head` under it, text, and the small lines at its `foot`."""
    return [
        *down([title], 740.0, size),
        *down(head, 700.0, 12.0),
        *down(BODY, 420.0, 11.0),
        *down(foot, 150.0, 8.0),
    ]


def candidates(*pages: Sequence[Drawn], info: dict[str, str] | None = None) -> CitationCandidates:
    """What the reader finds in a PDF of `pages` whose file states `info`."""
    writer = pypdf.PdfWriter(clone_from=pypdf.PdfReader(BytesIO(pdf_bytes(pages))))
    writer.add_metadata(info or {})
    raw = BytesIO()
    writer.write(raw)
    return PdfMetadataReader().read(
        raw.getvalue(),
        content_type="application/pdf",
        retrieved_url="https://harbor.example/silt.pdf",
        retrieved_at=datetime(2026, 1, 2, tzinfo=UTC),
    )


def authors(*pages: Sequence[Drawn], info: dict[str, str] | None = None) -> dict[str, CitationFieldSource]:
    """The authors the reader finds in a PDF of `pages`, and how each is known."""
    found = candidates(*pages, info=info)
    assert not found.organization_authors
    return {name: author.source for author in found.authors for name in author.value}


def guessed(*names: str) -> dict[str, CitationFieldSource]:
    return dict.fromkeys(names, CitationFieldSource.HEURISTIC)


# A "by" line that carries a sentence on ------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        pytest.param(
            ["The count of the silt in the harbor was begun", "by Dana Pike and Ines Reed,"]
            + ["who asked the board for it in the spring."],
            id="whose next line says what they did",
        ),
        pytest.param(
            [*BODY, "The second count in the marsh was begun", "by Dana Pike and Ines Reed."],
            id="in the running text",
        ),
    ],
)
def test_a_line_that_carries_on_the_sentence_above_it_is_no_byline(text: list[str]) -> None:
    assert authors([*down([TITLE], 740.0, 18.0), *down(text, 700.0, 11.0)]) == {}


@pytest.mark.parametrize(
    ("end", "size", "byline"),
    [
        pytest.param("", 18.0, ["by Mara Quell,", WHO], id="in larger type"),
        pytest.param("", 11.0, ["by Mara Quell"], id="in the text's own type"),
        pytest.param(".", 11.0, ["by Mara Quell,", WHO], id="with a full stop"),
    ],
)
def test_a_lower_case_byline_under_a_title_with_a_verb_still_names_the_author(
    end: str, size: float, byline: list[str]
) -> None:
    drawn = down([f"Why the silt was counted again{end}"], 740.0, size)
    assert authors([*drawn, *down(byline, 740.0 - size - 3, 11.0), *down(BODY, 420.0, 11.0)]) == guessed(MARA)


# The credit at the end -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("last", "expected"),
    [
        pytest.param(
            ["Text by Professor Mara Quell, version 3, May 2015"], [MARA], id="with a title and a date"
        ),
        pytest.param(
            ["Words by Senior Fellow Mara Quell and Dr Tobin Asher", "harbor.example", "2"],
            [MARA, "Dr Tobin Asher"],
            id="of two, above an address",
        ),
        pytest.param(["Design by Professor Mara Quell, May 2015"], [], id="of the design"),
        pytest.param(["By Professor Mara Quell"], [], id="of nothing named"),
        pytest.param(["Text by Mara Quell", "Text by Tobin Asher"], [], id="two credits"),
        pytest.param(["Text by Mara Quell and the clerks of the board"], [], id="with somebody unnamed"),
        pytest.param(["Text by Harbor University"], [], id="an institution"),
    ],
)
def test_the_credit_at_a_pdfs_end_names_its_author_without_a_byline(
    last: list[str], expected: list[str]
) -> None:
    assert authors(page([]), [*down(BODY, 740.0, 11.0), *down(last, 90.0, 8.0)]) == guessed(*expected)


def test_the_last_page_is_read_for_a_credit_without_a_byline_when_the_pdf_is_long() -> None:
    between = [down(BODY, 740.0, 11.0)] * 13
    assert authors(page([]), *between, down(["Text by Mara Quell"], 90.0, 8.0)) == guessed(MARA)


# A name under the title ----------------------------------------------------------------------------

COVER: Final = [TITLE, "Harbor Foundation", "Who We Are Today"]
"""A cover with its title in large type, and under it the name of a part of the report."""
EPIGRAPH: Final = [*BODY, "The clerks kept their books in the old customs house by the lower dock."]
THESIS: Final = [
    "Submitted to the Department of Hydrology of Harbor University",
    "in partial fulfillment of the requirements for the degree of",
    "Master of Arts",
    "Committee:",
    "Dana Pike",
]


@pytest.mark.parametrize(
    ("head", "foot", "expected"),
    [
        pytest.param(["by", "", MARA, "Harbor Institute"], [], [MARA], id="by on its own line"),
        pytest.param(["A Thesis Presented", "by", MARA, "", *THESIS], [], [MARA], id="a thesis"),
        pytest.param(["Mara Quell*"], [f"* {PROFESSOR}"], [MARA], id="a star and a post"),
        pytest.param(
            ["MARA QUELL*"],
            ["Copyright 2014 by Mara Quell.", "* J.D., Harbor Law School, Class of 2014."],
            [MARA],
            id="in capitals, with a degree",
        ),
        pytest.param([MARA, "Harbor Institute", "mquell@harbor.example"], [], [MARA], id="their address"),
        pytest.param(
            [MARA, "Harbor Institute"],
            [f"Quell, Mara. 2008. {TITLE}. Port Press."],
            [MARA],
            id="their surname first",
        ),
        pytest.param(
            ["Mara L. Quell, Tobin Asher,", "and Ines Reed", "Harbor University"],
            [],
            ["Mara L. Quell", TOBIN, INES],
            id="a list over two lines",
        ),
    ],
)
def test_a_name_under_the_title_that_the_page_explains_is_the_author_without_a_byline(
    head: list[Line], foot: list[Line], expected: list[str]
) -> None:
    assert authors(page(head, foot)) == guessed(*expected)


@pytest.mark.parametrize(
    ("front", "heading", "expected"),
    [
        *[
            (COVER, heading, [])
            for heading in (
                "Message from the President",
                "From the Director",
                "Board of Directors",
                "Who We Are Today",
                "About This Report",
            )
        ],
        pytest.param(COVER, TITLE, [MARA], id="the cover's title"),
        pytest.param(EPIGRAPH, TITLE, [MARA], id="after an epigraph"),
        pytest.param([], TITLE, [], id="after a cover that is a picture"),
        pytest.param(["Contents", TITLE, "Harbor Foundation"], TITLE, [], id="after a list of contents"),
        pytest.param(["Harbor Foundation", "May 2015", TITLE], TITLE, [], id="low on a page in one type"),
    ],
)
def test_a_later_pages_heading_names_an_author_only_when_it_is_the_works_title_without_a_byline(
    front: list[str], heading: str, expected: list[str]
) -> None:
    cover = [*down(front[:1], 740.0, 24.0), *down(front[1:], 600.0, 12.0)]
    first = cover if front is COVER else down(front, 740.0, 11.0)
    second = page([MARA, "President and CEO, Harbor Foundation"], title=heading)
    assert authors(first, second, down(BODY, 740.0, 11.0)) == guessed(*expected)


def test_a_cover_that_is_a_picture_leaves_what_the_file_states_without_a_byline() -> None:
    pages: tuple[list[Drawn], ...] = ([], page([MARA, PROFESSOR], title="Who We Are Today"))
    assert authors(*pages, info={"/Title": TITLE}) == {}
    assert [title.value for title in candidates(*pages, info={"/Title": TITLE}).title] == [TITLE]


def test_the_files_title_and_the_largest_type_say_which_heading_is_the_works_without_a_byline() -> None:
    pages = (down(["Harbor Papers", "May 2015"], 740.0, 24.0), page([MARA, PROFESSOR]))
    assert authors(*pages) == {}
    assert authors(*pages, info={"/Title": TITLE}) == guessed(MARA)

    after_an_epigraph = (down(EPIGRAPH, 740.0, 11.0), page([MARA, PROFESSOR]))
    assert authors(*after_an_epigraph, info={"/Title": "Harbor Papers"}) == {}
    assert authors(*after_an_epigraph, down(["The Count"], 740.0, 24.0)) == {}


def test_a_page_in_one_type_needs_a_degree_or_a_legend_of_its_authors_without_a_byline() -> None:
    def small(head: Sequence[Line]) -> dict[str, CitationFieldSource]:
        return authors(page(head, title="Counting the Silt: A Long History", size=12.0))

    marked = (MARA, up("1"), ", ", TOBIN, up("2"))
    places = "Author affiliations. 1: Harbor University; 2: The Tide Works."
    assert small([MARA, "Tide College", "MPhil Hydrology"]) == guessed(MARA)
    assert small([marked, "", places]) == guessed(MARA, TOBIN)
    assert small([MARA, PROFESSOR]) == {}


@pytest.mark.parametrize(
    "head",
    [
        pytest.param([DANA, "Harbor Institute", "Series Editor"], id="a series editor"),
        pytest.param(["EDITED BY DANA L. PIKE", "Harbor Institute"], id="edited by"),
        pytest.param(["Translated", "by", DANA, PROFESSOR], id="a translator"),
        pytest.param([DANA, "Thesis Adviser, Harbor University"], id="an adviser"),
        pytest.param([DANA, PROFESSOR, "Committee Member"], id="a committee member"),
        pytest.param([DANA, "Director, Harbor Foundation", "Sponsor"], id="a funder"),
        pytest.param(["FOR DANA L. PIKE", "Harbor Foundation"], id="whom it is for"),
        pytest.param([DANA, "Director, Harbor Foundation", "Dear Dana,"], id="a letter's recipient"),
        pytest.param([DANA, PROFESSOR, "Recipient of the 2015 Harbor Prize"], id="a prize's recipient"),
        pytest.param(["by", DANA, "Harbor Institute", "Reviewed by Mara Quell"], id="of a reviewed work"),
        pytest.param([f"— {DANA}", "Harbor Institute"], id="of a quoted work"),
        pytest.param(["by", "Harbor Institute", "Port Tide"], id="an institution"),
        pytest.param(["Coastal Futures", "Harbor Institute"], id="a heading shaped like a name"),
        pytest.param(
            ["Coastal Futures", "Secretary of State Policy and Its Limits"], id="a heading over a subtitle"
        ),
        pytest.param(["Coastal Futures", "MPhil Hydrology"], id="a heading over a course"),
        pytest.param([DANA, "Publisher, Harbor Institute"], id="a publisher"),
        pytest.param([DANA], id="nothing says who they are"),
        pytest.param([DANA, "Harbor Institute", TOBIN, "Tide College"], id="a second author below"),
        pytest.param([DANA, "Harbor Institute", TOBIN], id="a second name below, and nothing of them"),
        pytest.param([DANA, "Harbor Institute", "with the clerks of the board"], id="with somebody unnamed"),
        pytest.param(
            ["Mara L. Quell* and Tobin Asher**", "", "* Fellow, Tide College"], id="one is not explained"
        ),
    ],
)
def test_a_name_under_the_title_that_may_be_anothers_names_nobody_without_a_byline(head: list[Line]) -> None:
    assert authors(page(head)) == {}


@pytest.mark.parametrize(
    "title",
    [
        "Some Notes from",
        "A Tribute to the Harbor",
        "Harbor Institute for Tides",
        "“Silt Is the Memory of Water”",
        "The Dana Pike Lecture on Silt",
        "A Letter from Our President",
    ],
)
def test_a_title_that_may_be_about_the_name_under_it_names_nobody_without_a_byline(title: str) -> None:
    assert authors(page([DANA, PROFESSOR], title=title)) == {}


def test_a_smaller_name_under_the_author_is_a_second_one_unless_it_is_their_own_place_without_a_byline() -> (
    None
):
    first = page([DANA, "Port Tide Hydrology Institute"])
    assert authors([*first, *down([TOBIN, "Tide College"], 640.0, 8.0)]) == {}
    assert authors([*first, *down(["PORT TIDE", "HYDROLOGY INSTITUTE"], 640.0, 8.0)]) == guessed(DANA)


def test_a_guess_without_a_byline_never_replaces_another_rules_author_and_two_that_differ_name_nobody() -> (
    None
):
    under_title = page([TOBIN, "Fellow, Tide College"], ["Ines Reed kept the count."])
    credit = down(["Text by Mara Quell"], 90.0, 8.0)

    assert authors(under_title) == guessed(TOBIN)
    assert authors(under_title, credit) == {}
    assert authors(under_title, page([MARA, PROFESSOR])) == {}
    assert authors(under_title, info={"/Author": INES}).keys() == {INES}
    assert authors([*under_title, *down(["By Ines Reed"], 300.0, 11.0)]) == guessed(INES)
