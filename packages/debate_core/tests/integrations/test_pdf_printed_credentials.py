"""A credential printed beside, under or at the foot of an author's name is read from a PDF, and given to
nobody else (v1-e09-t102). Every page, name and place is made up."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Final

import pytest
from tests.fixtures.extraction.build_pdf_fixtures import Drawn, DrawnLine, PiecedLine, SetOff, pdf_bytes

from debate_core.integrations.pdf_extractor import PdfMetadataReader
from debate_core.retrieval.printed_credentials import PrintedNames

MARA, TOBIN, INES = "Mara Quell", "Tobin Asher", "Ines Reed"
PEOPLE: Final = (MARA, TOBIN, INES)
BODY: Final = "The silt in the harbor was counted each spring."
type Line = str | tuple[str | SetOff, ...]


def up(mark: str) -> SetOff:
    return SetOff(mark, up=4.0, size=6.0)


def set_down(lines: Sequence[Line], top: float, size: float) -> list[Drawn]:
    return [
        DrawnLine(line, 72.0, top - at * (size + 3), size)
        if isinstance(line, str)
        else PiecedLine(line, 72.0, top - at * (size + 3), size)
        for at, line in enumerate(lines)
        if line
    ]


def printed(head: Sequence[Line], foot: Sequence[Line] = (), body: Sequence[Line] = ()) -> dict[str, str]:
    """What a page prints about each of the three: its `head` under the title, its text and its `foot`."""
    page = [
        DrawnLine("Counting the Silt", 72.0, 740.0, 18.0),
        *set_down(head, 700.0, 12.0),
        *set_down([BODY, *body, BODY], 480.0, 11.0),
        *set_down(foot, 150.0, 8.0),
    ]
    found = PdfMetadataReader().read(
        pdf_bytes([page]),
        content_type="application/pdf",
        retrieved_url="https://harbor.example/silt.pdf",
        retrieved_at=datetime(2026, 1, 2, tzinfo=UTC),
    )
    names = found.printed_names or PrintedNames()
    said = {name: " | ".join(names.about(name, PEOPLE)) for name in PEOPLE}
    return {name: text for name, text in said.items() if text}


@pytest.mark.parametrize(
    ("head", "foot", "expected"),
    [
        pytest.param(
            ["Mara Quell*"],
            ["* Professor of Hydrology, Harbor University. I thank Dana Pike, dean at Tide College."],
            "Professor of Hydrology, Harbor University",
            id="a star, and its note without the thanks",
        ),
        pytest.param(
            [("By Mara Quell", up("1"))],
            [(up("1"), "Fellow, Tide College, 2008-09; J.D., Harbor Law School, Class of 2014.")],
            "J.D., Harbor Law School, Class of 2014",
            id="a raised number, and a degree after a post that ended",
        ),
        pytest.param(
            [("Mara Quell", up("a"))],
            [(up("a"), "The author is a senior fellow at the Harbor Insti-"), "tute for Tides."],
            "senior fellow at the Harbor Institute for Tides",
            id="a letter, and a note over two lines",
        ),
        pytest.param(
            ["Colonel Mara Quell", "United States Army"],
            [],
            "United States Army",
            id="a service under a rank",
        ),
        pytest.param(
            ["Dr. Mara Quell", "Department of Hydrology", "Harbor University", "May 2015"],
            [],
            "Department of Hydrology, Harbor University",
            id="the lines under the name",
        ),
        pytest.param(
            ["Mara Quell", "Senior Policy Fellow, Harbor Institute"],
            [],
            "Senior Policy Fellow, Harbor Institute",
            id="a post whose first words are shaped like a name",
        ),
        pytest.param(
            ["by", "Mara Quell", "", "Submitted to the Department of Hydrology", "of Harbor University"]
            + ["in partial fulfillment of the requirements", "for the degree of Master of Arts"]
            + ["Committee:", "Dana Pike, Professor of Law"],
            [],
            "Submitted to the Department of Hydrology of Harbor University in partial fulfillment of the "
            "requirements for the degree of Master of Arts",
            id="a thesis, and not its committee",
        ),
        pytest.param(
            ["To: Dana Pike, Mayor", "From: Mara Quell, Deputy Director", "Date: May 4, 2015"],
            [],
            "Deputy Director",
            id="a memo's sender",
        ),
        pytest.param(
            ["Mara Quell", "Adviser to Dana Pike, Mayor of Port Tide"],
            [],
            "Adviser to Dana Pike",
            id="a post beside somebody, whose own post is not hers",
        ),
        pytest.param(
            ["Mara Quell", "Adviser to Vice President Dana Pike, Tide College"],
            [],
            "Adviser to Vice President Dana Pike",
            id="a post beside somebody with a title",
        ),
        pytest.param(
            ["Mara Quell", "Student of Marine Biology, Tide College"],
            [],
            "Student of Marine Biology, Tide College",
            id="a student of a subject, which is shaped like a name",
        ),
        pytest.param(
            ["Mara Quell", "The Future of Tides Institute"],
            [],
            "The Future of Tides Institute",
            id="an institution with an of in its own name",
        ),
        pytest.param(
            ["Mara Quell*"],
            ["* The author is at the Harbor University Law Library."],
            "the Harbor University Law Library",
            id="where the author is said to be",
        ),
        pytest.param(
            ["Mara Quell Research Fellow, Harbor Institute"],
            [],
            "Research Fellow, Harbor Institute",
            id="a name and a post with no mark between them",
        ),
    ],
)
def test_what_a_pdf_prints_about_its_author_is_read(
    head: list[Line], foot: list[Line], expected: str
) -> None:
    assert printed(head, foot) == {MARA: expected}


@pytest.mark.parametrize(
    ("head", "foot", "expected"),
    [
        pytest.param(
            ["Mara Quell* and Tobin Asher**"],
            ["* Fellow, Harbor Institute. ** Professor of Law, Tide College."],
            {MARA: "Fellow, Harbor Institute", TOBIN: "Professor of Law, Tide College"},
            id="two marks",
        ),
        pytest.param(
            [("Mara Quell", up("1,2"), ", Tobin Asher", up("2"), " and Ines Reed", up("3"))],
            [(up("1"), "Harbor Institute"), (up("2"), "Tide College")],
            {MARA: "Harbor Institute | Tide College", TOBIN: "Tide College"},
            id="a shared mark, and one without a note",
        ),
        pytest.param(
            [("Mara Quell", up("1"), " and Tobin Asher", up("2"))],
            ["Author affiliations. 1: Harbor Institute; 2: Tide College"],
            {MARA: "Harbor Institute", TOBIN: "Tide College"},
            id="notes in a row",
        ),
        pytest.param(
            ["Mara Quell* and Tobin Asher"],
            ["* Fellow, Harbor Institute.", "** Professor of Law, Tide College."],
            {MARA: "Fellow, Harbor Institute"},
            id="a note without a mark",
        ),
        pytest.param(
            [("Mara Quell", up("1"), ", Tobin Asher", up("2"), " and Ines Reed", up("3"))],
            [(up("1,2"), "Harbor Institute"), (up("3"), "Tide College")],
            {INES: "Tide College"},
            id="a note with two marks",
        ),
        pytest.param(
            [("Mara Quell", up("1"), " and Ines Reed", up("2"))],
            [(up("1"), "Harbor Institute"), (up("1"), "Tide College"), (up("2"), "Marsh College")],
            {INES: "Marsh College"},
            id="two notes with one mark",
        ),
        pytest.param(
            ["Mara Quell* and Ines Reed**"],
            ["* Tobin Asher, Professor of Law, Tide College.", "** Ines Reed, Fellow, Marsh College."],
            {INES: "Fellow, Marsh College"},
            id="a note that opens with another's name",
        ),
        pytest.param(
            ["Mara Quell", "Tobin Asher", "Professor of Law, Tide College"],
            [],
            {TOBIN: "Professor of Law, Tide College"},
            id="the next author's lines",
        ),
        pytest.param(
            ["Mara Quell", "Tobin Asher Professor of Law, Tide College"], [], {}, id="the next author's line"
        ),
        pytest.param(
            ["Mara Quell", "Dana Pike Professor of Law, Tide College"],
            [],
            {},
            id="the line of somebody no list of authors names",
        ),
        pytest.param(
            ["Mara Quell, Tobin Asher,", "and Ines Reed", "Harbor Institute"],
            [],
            dict.fromkeys(PEOPLE, "Harbor Institute"),
            id="one institution under one list of names",
        ),
        *(
            pytest.param(
                ["Mara Quell and Tobin Asher", line], [], dict.fromkeys((MARA, TOBIN), line), id=line
            )
            for line in ("School of Law and Tides, Harbor University", "Harbor Institute of Silt and Tides")
        ),
        *(
            pytest.param(["Mara Quell and Tobin Asher", line], [], {}, id=line)
            for line in (
                "Harbor Institute and Tide College",
                "Harbor Institute; Tide College",
                "Harbor Institute, Tide College",
                "Harbor Institute Tide College",
                "Department of Silt and School of Law, Harbor University",
            )
        ),
        pytest.param(
            ["Mara Quell and Tobin Asher", "Professor of Law, Tide College"], [], {}, id="one post for two"
        ),
        pytest.param(
            ["Fellow, Harbor Institute", "Mara Quell", "Professor of Law, Tide College", "Tobin Asher"],
            [],
            {},
            id="posts above the names",
        ),
    ],
)
def test_a_printed_credential_goes_to_the_name_it_stands_with_or_to_nobody(
    head: list[Line], foot: list[Line], expected: dict[str, str]
) -> None:
    assert printed(head, foot) == expected


@pytest.mark.parametrize(
    ("head", "foot"),
    [
        pytest.param([], ["* Quell, M., Silt (Harbor University Press, 2015)."], id="a reference"),
        pytest.param([], ["* Harbor Institute, The Silt Count (2015), at 12."], id="a footnote"),
        pytest.param([], ["* The editor of Harbor News resigned in May."], id="a sentence of news"),
        pytest.param([], ["* Fellow, with thanks to Dana Pike, dean at Tide College."], id="thanks"),
        pytest.param([], ["* E-mail: mara@harbor-institute.example"], id="an address in a note"),
        pytest.param([], ["* Director, Harbor Institute, 1998-2004."], id="a post that ended"),
        pytest.param(["mquell@harbor-university.example"], [], id="an address under the name"),
        pytest.param(["More from this expert"], [], id="a label"),
        pytest.param(["Fellows, Harbor Institute"], [], id="a heading over several people"),
        pytest.param(["Harbor University Press"], [], id="a publisher"),
        pytest.param(["", "", "", "", "Harbor Institute"], [], id="a line far under the name"),
        pytest.param([], ["* Presented at Harbor University."], id="where it was given, in a note"),
        *(
            pytest.param([line], [], id=line)
            for line in (
                "Prepared for the Harbor Institute",
                "On Behalf of the Harbor Institute",
                "Notes on the Harbor Institute",
                "Guests of the Harbor Institute",
                "Memorandum for the Secretary of Defense",
                "Statement before the Secretary of Defense",
                "Testimony of the Director",
                "Student of Dana Pike, Professor, Tide College",
                "Student of Professor Dana Law at Tide College",
                "Harbor Institute Policy Brief",
                "Harbor University Doctoral Dissertation",
                "Harbor University Digital Commons",
                "Harbor University Scholarship Archive",
                "Harbor Foundation Grant",
            )
        ),
    ],
)
def test_what_is_no_credential_of_the_author_is_read_as_none(head: list[Line], foot: list[Line]) -> None:
    assert printed(["Mara Quell*", *head], foot) == {}


def test_a_mark_that_also_stands_in_the_text_is_nobodys() -> None:
    """It may be a reference: which of the two its note belongs to, the page does not say."""
    head, foot = [("Mara Quell", up("1"))], [(up("1"), "Fellow, Harbor Institute.")]
    assert printed(head, foot, [("It rose again", up("1"), " in May.")]) == {}
    assert printed(head, foot) == {MARA: "Fellow, Harbor Institute"}
