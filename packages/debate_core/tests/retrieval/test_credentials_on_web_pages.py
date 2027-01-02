"""Where a web page says who its author is, outside the article's own sentences (v1-e09-t103).

Every page, name, institution and address is invented. Each shape is one that stored pages have, and each
refusal is the same shape where the post may be somebody else's.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from typing import Final

import pytest
from tests.fixtures.citation.time_limit import within

from debate_core.retrieval.author_notes import SourcePage, author_notes, bylined_names, read_page

URL: Final = "https://news.harbor.example/2026/silt"
MARA: Final = "Mara Quell"
TOBIN: Final = "Tobin Asher"
POST: Final = "Professor of Hydrology, Harbor University"


def page(*lines: str, head: str = "", people: Sequence[Mapping[str, object]] = ()) -> SourcePage:
    """A page with each of `lines` in a paragraph of its own, or as it stands when it opens with a tag."""
    body = "".join(line if line.startswith("<") else f"<p>{line}</p>" for line in lines)
    data = json.dumps([{"@type": "Person", **person} for person in people])
    script = f'<script type="application/ld+json">{data}</script>'
    markup = f"<html><head>{head}{script}</head><body>{body}</body></html>"
    read = read_page(markup.encode(), content_type="text/html; charset=utf-8", url=URL)
    assert read is not None
    return read


def said(read: SourcePage, name: str = MARA, others: Sequence[str] = (), *, own: bool = False) -> list[str]:
    return [note.text for note in author_notes(read, name, others, their_own_page=own)]


def tags(*pairs: tuple[str, str]) -> str:
    return "".join(f'<meta name="citation_{kind}" content="{content}">' for kind, content in pairs)


@pytest.mark.parametrize(
    ("lines", "expected"),
    [
        pytest.param(
            (MARA, "Department of Hydrology", "Harbor University", "Port Marsh, CA 92521"),
            "Mara Quell, Department of Hydrology, Harbor University",
            id="an institution in two lines",
        ),
        pytest.param(
            (MARA, "Professor of Hydrology", "Harbor University", "May 4, 2026"),
            "Mara Quell, Professor of Hydrology, Harbor University",
            id="a post and its institution",
        ),
        pytest.param((MARA, "Port Industry Reporter"), "Mara Quell, Port Industry Reporter", id="a beat"),
        pytest.param(
            (MARA, "Affiliation: Tide College"), "Mara Quell. Affiliation: Tide College", id="a label"
        ),
        pytest.param((MARA, "Title: Tide Lab"), "Mara Quell, Tide Lab", id="another label"),
        pytest.param(
            (MARA, "Professor of Hydrology", "<h2>Institute for Tide Policy</h2>"),
            "Mara Quell, Professor of Hydrology",
            id="up to the next heading",
        ),
        pytest.param(("(2012) Mara Quell", "Tide College"), "Mara Quell, Tide College", id="after a year"),
        pytest.param(
            (MARA, "1Department of Hydrology, Harbor University, Port Marsh", TOBIN, "2Tide College"),
            "Mara Quell, Department of Hydrology, Harbor University",
            id="numbered lines",
        ),
        pytest.param(
            ("Author Information", MARA, "Email: quell@harbor.example", "Harbor University", "U.S.A."),
            "Mara Quell, Harbor University",
            id="an encyclopedia's author block",
        ),
    ],
)
def test_the_lines_under_an_authors_name_say_who_they_are(lines: tuple[str, ...], expected: str) -> None:
    assert said(page(*lines), MARA, [TOBIN]) == [expected]


@pytest.mark.parametrize(
    "lines",
    [
        pytest.param((MARA, TOBIN, "Harbor University"), id="under the next person's name"),
        pytest.param((MARA, "<h3>Harbor University Opens a Tide Lab</h3>"), id="the next headline"),
        pytest.param(("Harbor University", MARA, "Tide College", TOBIN), id="posts printed over the names"),
        pytest.param(
            ("Dean, Harbor College", MARA, "Editor, Tide Institute", "Ines Reed"),
            id="roles printed over the names",
        ),
        pytest.param(
            (f"{MARA} and {TOBIN}", "Harbor University and Tide College"), id="two places, two names"
        ),
        pytest.param((MARA, "Photo: a class at Harbor University"), id="a caption"),
        pytest.param((MARA, "Ines Reed, Professor of Law, Harbor University"), id="a neighbor with a post"),
        pytest.param((MARA, "Ines Reed Professor of Law, Harbor University"), id="a neighbor and no comma"),
        pytest.param((MARA, "Edited by Ines Reed, Harbor University"), id="an editor"),
        pytest.param((MARA, "Harbor University Press"), id="a publisher"),
        pytest.param((MARA, "Tide College President Dana Pike Resigns"), id="a headline with a post"),
        pytest.param((MARA, "Harbor University President Ines Reed Steps Down"), id="another one"),
        pytest.param((MARA, "Tide College Professor Wins Prize"), id="a headline that names nobody"),
        pytest.param((MARA, "Harbor University Cuts Budget"), id="a headline about a place"),
        pytest.param((MARA, "University of Harbor Cuts Budget"), id="a headline, and a place with an of"),
        pytest.param((MARA, "Dana Pike Joins Harbor Institute"), id="a headline that ends with a place"),
        pytest.param((MARA, "Tide College in Crisis"), id="a headline without a verb"),
        pytest.param((MARA, "Photo: Harbor University"), id="a picture's label"),
        pytest.param((MARA, "Image: Tide College"), id="an image's label"),
        pytest.param((MARA, "Credit: Harbor University"), id="a credit's label"),
        pytest.param((MARA, "Source: Harbor Institute"), id="a source's label"),
        pytest.param((MARA, "Publisher: Harbor Institute"), id="a publisher's label"),
        pytest.param((MARA, "Funding: Harbor Institute"), id="a funder's label"),
        pytest.param(
            (MARA, "Tide College", "Tobin Asher, Ines Reed &amp; Dana Pike"), id="a list of names next"
        ),
        pytest.param(("36 Mara Quell, Silt, Harbor University, 2019",), id="a numbered note"),
        pytest.param(("Mara Quell, “Silt and Sand,” Harbor Institute, June 2025",), id="a reference's entry"),
        pytest.param(("(Photo by Mara Quell, Harbor University)",), id="a picture's credit"),
        pytest.param(("Mara Quell, Harbor University)",), id="the end of one"),
        pytest.param(("Mara Quell, the",), id="a piece of a name"),
    ],
)
def test_a_line_that_may_be_somebody_elses_is_nobodys(lines: tuple[str, ...]) -> None:
    assert said(page(*lines), MARA, [TOBIN]) == []


@pytest.mark.parametrize(
    ("line", "is_theirs"),
    [
        *(
            pytest.param(line, True, id=line)
            for line in (
                "Senior Fellow, Europe, Asia, and Arctic Program and Quell Center",
                "Department of Tide Studies and Law, George Mason University School of Public Health",
                "Research Fellow and Dana W. Pike Fellow",
                "Head of Tide Department at the Harbor Centre (HCT)",
            )
        ),
        *(
            pytest.param(line, False, id=line)
            for line in (
                # A post or a place, and words that are no part of it.
                "Tide College Professor of Law Wins Prize",
                "Tide College Names New President",
                "Tide College President to Resign",
                "Tide College President Health Policy",
                "Tide College Dean Program",
                "Tide College Dean on Trial",
                "New Dean, Tide College",
                "Tide College Research Policy",
                "Law School and Unions",
                "Tide College at Risk",
                "Tide College for Peace",
                "Harbor Institute for Sale",
                "University of Harbor Leadership",
                "Department of Health Staff",
                "Institute for Tide Studies Health Policy",
                "Photo: School of Law",
                # Something before it, which may be a picture's label or somebody's name.
                "Photo School of Law",
                "Ines University of Harbor",
                "Silt and School of Law",
                # Something after a comma.
                "Tide College President, Quitting, Blames Board",
                "Tide College Professor, 62, Wins Prize",
                "Harbor Institute, 4 Others Win Prize",
                "Tide College President, Dana Pike, MD",
                "Harbor University, Dana Pike",
                "Harbor Institute, Silt and Sand",
            )
        ),
    ],
)
def test_a_line_after_the_authors_post_adds_to_it_only_when_each_word_has_a_place(
    line: str, is_theirs: bool
) -> None:
    post = "Mara Quell, Professor of Hydrology"
    assert said(page(MARA, "Professor of Hydrology", line)) == [f"{post}, {line}" if is_theirs else post]


@pytest.mark.parametrize(
    ("head", "lines", "expected"),
    [
        pytest.param(
            tags(
                ("author", "Quell, Mara"),
                ("author_institution", "Harbor University"),
                ("author", "Asher, Tobin"),
                ("author_institution", "Tide College"),
            ),
            (),
            ["Quell, Mara: Harbor University"],
            id="each name with its own",
        ),
        pytest.param(
            tags(("author", TOBIN), ("author", MARA), ("author_institution", "Tide College")),
            (),
            [],
            id="names first, and one institution after them",
        ),
        pytest.param(
            tags(("author", MARA), ("author_institution", "Harbor University")),
            ("Mara Quell is a fellow at Tide College.",),
            ["Mara Quell is a fellow at Tide College."],
            id="the page shows another one",
        ),
        pytest.param(
            tags(("author", MARA), ("author_institution", "Harbor University")),
            ("Mara Quell University of Port Marsh",),
            ["Mara Quell, University of Port Marsh"],
            id="the name's own line shows another one",
        ),
        pytest.param(
            tags(("author", MARA), ("author_institution", "Harbor University")),
            ("Mara Quell teaches hydrology.",),
            ["Mara Quell: Harbor University", "Mara Quell teaches hydrology."],
            id="the page shows none",
        ),
    ],
)
def test_an_institution_in_the_author_tags_is_used_when_the_page_shows_no_other(
    head: str, lines: tuple[str, ...], expected: list[str]
) -> None:
    read = page("Silt is rising", *lines, head=head)
    assert said(read, MARA, [TOBIN]) == expected
    hidden = [note.text for note in author_notes(read, MARA, [TOBIN]) if note.is_hidden]
    assert hidden == [text for text in expected if ": " in text], "a hidden tag is known as one"


@pytest.mark.parametrize(
    "description",
    [
        "Harbor News is the leading editor of tide reports.",
        "We are an institute for the study of tides.",
        "News and analysis from a research institute",
    ],
)
def test_the_outlets_own_description_is_not_the_authors(description: str) -> None:
    outlet = '<script type="application/ld+json">{"@type": "Organization", "name": "Harbor News", '
    outlet += f'"description": "{"News and analysis from a research institute"}"}}</script>'
    assert said(page("Silt", head=outlet, people=[{"name": MARA, "description": description}])) == []


@pytest.mark.parametrize(
    ("lines", "expected"),
    [
        pytest.param(
            (f"<h1>{MARA}</h1>", "I am a fellow at Tide College. I study silt. Write to the editor."),
            ["I am a fellow at Tide College. I study silt."],
            id="in the first person",
        ),
        pytest.param(
            (f"<h1>{MARA}</h1>", "is a professor of law at Harbor University."),
            ["is a professor of law at Harbor University."],
            id="with the name only in the heading",
        ),
        pytest.param(
            (f"<h1>{MARA}</h1>", "<h2>Comments</h2>", "I am a student at Tide College."),
            [],
            id="a reader's words",
        ),
        pytest.param(
            (f"<h1>{MARA}</h1>", TOBIN, "I am a student at Tide College."), [], id="another's words"
        ),
        pytest.param(
            ("<h1>Our writers</h1>", "I am a student at Tide College.", MARA),
            [],
            id="a page that is not headed by the name",
        ),
        pytest.param(
            (f"<h1>{MARA}</h1>", "Silt.", "is a professor at Tide College.", "was an editor at Harbor News."),
            [],
            id="two bios without a name",
        ),
        pytest.param(
            (f"<h1>{MARA}</h1>", "I am a student and work with Dana Pike, dean of Tide College."),
            ["I am a student"],
            id="up to somebody else",
        ),
    ],
)
def test_an_author_speaks_for_themselves_only_on_their_own_page(
    lines: tuple[str, ...], expected: list[str]
) -> None:
    assert said(page(*lines), own=True) == expected


def test_a_readers_first_person_on_the_article_is_nobodys() -> None:
    assert said(page(f"<h1>{MARA}</h1>", "Silt rose.", "I am a student at Tide College.")) == []


@pytest.mark.parametrize(
    ("name", "others", "lines", "expected"),
    [
        pytest.param(
            "M. Quell",
            [],
            ("Mara Quell is a fellow at Tide College.",),
            ["Mara Quell is a fellow at Tide College."],
            id="one person fits",
        ),
        pytest.param(
            "M. Quell",
            [],
            ("This website was created by Mara Quell, Professor of Law at Tide College",),
            ["Mara Quell, Professor of Law at Tide College"],
            id="in the page's own credit",
        ),
        pytest.param(
            "M. T. Quell",
            [],
            ("Mara Tess Quell is a fellow at Tide College.",),
            ["Mara Tess Quell is a fellow at Tide College."],
            id="each initial fits",
        ),
        pytest.param(
            "M. T. Quell",
            [],
            ("Mara Quell is a fellow at Tide College.",),
            [],
            id="an initial the page does not give",
        ),
        pytest.param(
            "M. T. Quell",
            [],
            ("Mara Jane Quell is a fellow at Tide College.",),
            [],
            id="an initial that differs",
        ),
        pytest.param(
            "M. Quell",
            [],
            ("Mara Quell is a fellow at Tide College.", "Martin Quell wrote to us."),
            [],
            id="two people on the page fit",
        ),
        pytest.param(
            "M. Quell",
            ["Martin Quell"],
            ("Mara Quell is a fellow at Tide College.",),
            [],
            id="another author fits",
        ),
        pytest.param("D. Quell", [], ("Mara Quell is a fellow at Tide College.",), [], id="nobody fits"),
    ],
)
def test_a_full_first_name_is_the_initials_only_where_one_person_fits(
    name: str, others: list[str], lines: tuple[str, ...], expected: list[str]
) -> None:
    assert said(page(*lines), name, others) == expected


def test_hidden_data_about_one_of_two_people_the_initials_fit_is_neithers() -> None:
    both = [{"name": "Mara Quell", "jobTitle": "Fellow"}, {"name": "Martin Quell", "jobTitle": "Dean"}]
    assert said(page("Silt", people=both), "M. Quell") == []
    assert said(page("Silt", people=both[:1]), "M. Quell") == ["Mara Quell: Fellow"]


@pytest.mark.parametrize(
    ("lines", "expected"),
    [
        pytest.param(
            ("Mara Quell Research Fellow, Harbor Institute",),
            ["Mara Quell, Research Fellow, Harbor Institute"],
            id="a post right after the name",
        ),
        pytest.param(("Mara Quell School of Music",), [], id="a place named after somebody"),
        pytest.param(("Mara Quell Dean",), [], id="one word, which may be a surname"),
        pytest.param(("Mara Quell Fellow Ines Reed wins a prize",), [], id="a prize named after somebody"),
        pytest.param(
            ("Mara Quell Dana Pike Professor of Law, Tide College",), [], id="the next name of a list"
        ),
        pytest.param(("Mara Quell Professor of the Year Award, Tide College",), [], id="a prize with a post"),
        pytest.param(("Mara Quell Professor of the Year, Tide College",), [], id="a prize's whole name"),
        pytest.param(("Mara Quell Pike Professor of Law, Tide College",), [], id="a longer name"),
        pytest.param(("Mara Quell University of Port Marsh Names Dean",), [], id="a headline of two names"),
        pytest.param((f"{MARA}*", "*Tide College President Dana Pike Resigns"), [], id="a headline's star"),
        pytest.param(("Mara Quell Memorial Institute, Tide College",), [], id="another place named so"),
        pytest.param(
            (f"By {MARA}*", "May 4", f"*{POST}. Thanks to Ines Reed, an editor."),
            [f"Mara Quell, {POST}"],
            id="the note with the byline's star",
        ),
        pytest.param((f"By {TOBIN} &amp; {MARA}*", f"*{POST}"), [], id="one star after two names, one post"),
        pytest.param(
            (
                f"By {TOBIN} &amp; {MARA}*",
                "*J.D. Candidates, Harbor University (expected 2027). We thank Ines Reed.",
            ),
            ["Mara Quell, J.D. Candidates, Harbor University"],
            id="one star, and a post of several",
        ),
        pytest.param(
            (f"By {MARA} &amp; {TOBIN}*", "*J.D. Candidates, Harbor University"),
            ["Mara Quell, J.D. Candidates, Harbor University"],
            id="the same, for the first of the two",
        ),
        pytest.param(
            (f"By {MARA}*", f"*{POST}", "*Editor, Tide Institute"), [], id="two notes with the star"
        ),
        pytest.param(
            ("Mara Quell, Harbor UniversityFollow",),
            ["Mara Quell, Harbor University"],
            id="a button's word run on",
        ),
    ],
)
def test_a_post_on_the_names_own_line_or_at_its_star(lines: tuple[str, ...], expected: list[str]) -> None:
    assert said(page(*lines), MARA, [TOBIN]) == expected


@pytest.mark.parametrize(
    "lines",
    [
        pytest.param((f"By {MARA} and Ines Reed*", "*Professor of Law, Tide College"), id="and"),
        pytest.param((f"By {MARA} &amp; Ines Reed†", "†Professor of Law, Tide College"), id="a dagger"),
        pytest.param((f"By {MARA} with Ines Reed*", "*Research Fellow, Tide College"), id="with"),
        pytest.param((f"By {MARA} and Ines Reed*", "*Professors of Law, Tide College"), id="a shared note"),
        pytest.param((f"{MARA}*", "Ines Reed*", "*Professor of Law, Tide College"), id="two lines, one star"),
    ],
)
def test_a_star_after_somebody_the_cite_does_not_list_is_not_the_authors(lines: tuple[str, ...]) -> None:
    assert said(page(*lines)) == []


def test_an_encyclopedias_author_block_names_the_author_of_an_entry_that_names_nobody() -> None:
    block = (
        "<h1>Silt</h1>",
        "<h3>Author Information</h3>",
        MARA,
        "Email: quell@harbor.example",
        "Tide College",
    )
    assert bylined_names(page(*block), "Silt", unnamed=True) == (MARA,)
    assert bylined_names(page(*block), "Silt", unnamed=False) == ()
    assert bylined_names(page(*block[:3], "More entries"), "Silt", unnamed=True) == ()


def test_a_page_of_thousands_of_names_does_not_stall_the_reading() -> None:
    """Each name asks about the lines around it, and a star about every line of the page."""
    long = page(*[f"{MARA}*"] * 4000)
    with within(5):
        assert said(long) == []
