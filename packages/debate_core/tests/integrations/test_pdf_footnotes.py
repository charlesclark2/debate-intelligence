"""Footnotes and running lines of made-up PDFs come out of the text, and nothing else does (v1-e09-t53).

Each page is drawn by the small writer in `tests/fixtures/extraction/build_pdf_fixtures.py`, and the text that
must be left is written out by hand as a person reads the page. No page is a real one.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Final

import pytest
from tests.fixtures.extraction.build_pdf_fixtures import (
    LEFT_MARGIN,
    Drawn,
    DrawnLine,
    PiecedLine,
    SetOff,
    journal_article_pdf,
    pdf_bytes,
)

from debate_core.integrations.page_blocks import PageTextPassageCheck
from debate_core.integrations.pdf_extractor import PdfExtractor, PdfMetadataReader
from debate_core.retrieval.extraction import ExtractedContent

from .test_pdf_extractor import fetched

BODY: Final = 11.0
SMALL: Final = 8.0
STEP: Final = 14.0
TOP: Final = 700.0

type Text = str | tuple[str | SetOff, ...]


def mark(text: str) -> SetOff:
    return SetOff(text, up=4.0, size=6.0)


def set_down(lines: Sequence[Text], y: float, *, x: float = LEFT_MARGIN, size: float = BODY) -> list[Drawn]:
    """`lines` one under another from `y`, each drawn whole or in pieces."""
    step = STEP if size == BODY else size + 2
    return [
        DrawnLine(line, x, y - at * step, size)
        if isinstance(line, str)
        else PiecedLine(line, x, y - at * step, size)
        for at, line in enumerate(lines)
    ]


def page(body: Sequence[Text], foot: Sequence[Text] = (), *, foot_size: float = SMALL) -> list[Drawn]:
    return [*set_down(body, TOP), *set_down(foot, 130.0, size=foot_size)]


def read(*pages: Sequence[Drawn]) -> ExtractedContent:
    return PdfExtractor().extract(fetched(pdf_bytes(pages)))


def left_out(content: ExtractedContent) -> list[tuple[int, str, int]]:
    return [(one.page_number, one.kind.value, one.characters) for one in content.left_out]


OPENING: Final = "The herd was counted each spring from the ridge above the town."
CLOSING: Final = "The count has gone on ever since, and nobody has asked to end it."
PLACES: Final = ("The ridge", "The town", "The river", "The hut", "The herd", "The road")


def about(place: str) -> list[str]:
    """Three lines no other page has: a line that repeats from page to page is a running one."""
    return [f"{place} is described here.", f"{place} was drawn from the east.", f"{place} is still there."]


def test_a_footnote_in_a_sentence_that_goes_on_overleaf_leaves_one_sentence() -> None:
    note = "1. Ridge Survey, Annual Count, at 12."
    content = read(
        page([OPENING, ("The herd grew", mark("1"), " in every year that the river")], [note]),
        page(["flooded, and it shrank in the others.", CLOSING]),
    )
    assert content.paragraphs == (
        f"{OPENING} The herd grew in every year that the river flooded, "
        f"and it shrank in the others. {CLOSING}",
    )
    assert left_out(content) == [(1, "footnote", len(note))]


def test_a_note_that_runs_over_two_pages_comes_out_of_both() -> None:
    first = [
        "1. The survey was made by hand, from a hut on the",
        "ridge, by two people who had never met and",
    ]
    rest = ["who agreed on nothing but the count."]
    second = "2. Ridge Survey, at 14."
    content = read(
        page([OPENING, ("The herd grew", mark("1"), " in every year that the river")], first),
        page(["flooded, and it shrank", ("in the others.", mark("2")), CLOSING], [*rest, second]),
    )
    assert content.paragraphs == (
        f"{OPENING} The herd grew in every year that the river flooded, "
        f"and it shrank in the others. {CLOSING}",
    )
    assert left_out(content) == [
        (1, "footnote", sum(map(len, first))),
        (2, "footnote", len(rest[0]) + len(second)),
    ]


def test_two_notes_on_a_page_and_one_marked_with_an_asterisk_come_out() -> None:
    content = read(
        page(
            [OPENING, ("The herd grew", mark("*"), " and then it shrank", mark("1"), " again.", mark("2"))],
            ["* Counted at dawn.", "1. Ridge Survey, at 12.", "2. Id. at 14."],
        )
    )
    assert content.paragraphs == (f"{OPENING} The herd grew and then it shrank again.",)


def test_a_note_that_opens_with_a_raised_number_comes_out_when_it_is_set_as_large_as_the_body() -> None:
    noted = ("The herd grew", mark("1"), " that year.")
    raised = read([*page([OPENING, noted]), *set_down([(mark("1"), "Ridge Survey, at 12.")], 130.0)])
    level = read([*page([OPENING, noted]), *set_down(["1. Ridge Survey, at 12."], 130.0)])
    assert " ".join(raised.paragraphs) == f"{OPENING} The herd grew that year."
    assert " ".join(level.paragraphs) == f"{OPENING} The herd grew1 that year. 1. Ridge Survey, at 12."


AUTHORS_NOTE: Final = "* Ada Quillfeather is a professor of rivers at Northmere College."


def with_an_authors_note() -> bytes:
    title = DrawnLine("On the Counting of Herds", LEFT_MARGIN, 740.0, 16.0)
    lines: list[Text] = [("Ada Quillfeather", mark("*")), OPENING, CLOSING]
    return pdf_bytes([[title, *page(lines, [AUTHORS_NOTE])], page(about("The ridge"))])


def test_an_authors_note_on_page_one_comes_out_and_is_still_there_for_the_credentials() -> None:
    body = with_an_authors_note()
    text = " ".join(PdfExtractor().extract(fetched(body)).paragraphs)
    assert (
        text
        == f"On the Counting of Herds Ada Quillfeather {OPENING} {CLOSING} {' '.join(about('The ridge'))}"
    )
    found = PdfMetadataReader().read(
        body,
        content_type="application/pdf",
        retrieved_url="https://example.org/herds.pdf",
        retrieved_at=datetime(2026, 12, 28, tzinfo=UTC),
    )
    assert found.footnotes == (AUTHORS_NOTE,)


def headed(headers: Sequence[str]) -> ExtractedContent:
    """A page for each of `headers`, each with three lines of its own under it."""
    return read(
        *(
            [DrawnLine(header, LEFT_MARGIN, 750.0, SMALL), *page(about(place))]
            for header, place in zip(headers, PLACES, strict=True)
        )
    )


def test_a_header_with_a_changing_page_number_comes_out_on_facing_pages() -> None:
    headers = [f"{n} A Made-Up Law Review" if n % 2 == 0 else f"2026] ON HERDS {n}" for n in range(416, 422)]
    content = headed(headers)
    assert " ".join(content.paragraphs) == " ".join(line for place in PLACES for line in about(place))
    assert {kind for _, kind, _ in left_out(content)} == {"running_header"}


def test_headings_that_count_from_page_to_page_stay() -> None:
    headers = [
        "Of the Survey",
        "Priority Research Area 3",
        "Priority Research Area 4",
        "Of the Rest",
        "A",
        "B",
    ]
    text = " ".join(headed(headers).paragraphs)
    assert all(header in text for header in headers[:4])


def test_a_caption_at_a_pages_foot_comes_out_and_a_mention_of_a_figure_stays() -> None:
    caption = ["Figure 3. The count of the herd by year,", "with the floods of the river marked."]
    captioned = read(page([OPENING, CLOSING], caption))
    assert captioned.paragraphs == (f"{OPENING} {CLOSING}",)
    assert left_out(captioned) == [(1, "caption", sum(map(len, caption)))]
    mention = "Figure 3 shows the count of the herd by year."
    assert mention in " ".join(read(page([OPENING, CLOSING], [mention])).paragraphs)


NUMBERED: Final = ["1. Count the herd at dawn.", "2. Count it again at dusk.", "3. Write both down."]
QUOTED: Final = [
    "We went up in the dark, and we counted what we",
    "saw, and we did not ask who would read it.",
]


@pytest.mark.parametrize(
    "foot",
    [["and nobody has asked to end it."], NUMBERED, QUOTED],
    ids=["a short last line", "a numbered list", "a block quotation"],
)
def test_small_text_at_a_pages_foot_that_the_page_does_not_mark_stays_and_is_named_unclear(
    foot: list[str],
) -> None:
    content = read(page([OPENING, CLOSING], foot))
    assert " ".join(content.paragraphs) == " ".join([OPENING, CLOSING, *foot])
    assert left_out(content) == [(1, "may_be_a_footnote", sum(map(len, foot)))]


def test_a_quotation_or_a_list_above_the_notes_stays_when_the_notes_come_out() -> None:
    noted: Text = ("The herd grew", mark("1"), " that year, and so the rules say:")
    for kept in (QUOTED, NUMBERED):
        content = read(page([OPENING, noted], [*kept, "1. Ridge Survey, at 12."]))
        assert " ".join(content.paragraphs) == " ".join(
            [OPENING, "The herd grew that year, and so the rules say:", *kept]
        )


def test_a_list_inside_a_note_comes_out_with_the_note() -> None:
    noted: Text = ("The rule", mark("1"), " has three parts, and a second rule", mark("2"), " has none.")
    foot = [
        DrawnLine("1. The rule is to do as follows:", LEFT_MARGIN, 130.0, SMALL),
        *set_down(NUMBERED, 120.0, x=LEFT_MARGIN + 16, size=SMALL),
        DrawnLine("2. Ridge Survey, at 12.", LEFT_MARGIN, 90.0, SMALL),
    ]
    content = read([*page([OPENING, noted]), *foot])
    assert content.paragraphs == (f"{OPENING} The rule has three parts, and a second rule has none.",)


def test_contents_lines_over_an_authors_note_stay() -> None:
    contents = ["1. The Survey ............ 12", "2. The Count ............ 14"]
    first = [
        *set_down([("Ada Quillfeather", mark("*")), OPENING], TOP),
        *set_down(contents, 400.0, size=10.0),
        DrawnLine(AUTHORS_NOTE, LEFT_MARGIN, 130.0, SMALL),
    ]
    noted = [page([OPENING, ("It grew", mark(str(n)), " then.")], [f"{n}. Survey, at 1."]) for n in (1, 2, 3)]
    text = " ".join(read(first, *noted).paragraphs)
    assert all(line in text for line in contents)
    assert AUTHORS_NOTE not in text and "at 1." not in text


def test_a_tables_own_notes_stay_with_the_table() -> None:
    cells: list[Drawn] = [
        PiecedLine(parts, x, y, BODY)
        for y, rows in ((600.0, ("Year", "Herd")), (586.0, ("1990", "412")), (572.0, ("1991", "438")))
        for x, parts in ((72.0, (rows[0],)), (200.0, (rows[1], mark("a" if y == 600 else "*"))))
    ]
    own_notes = ["* Counted at dusk.", "a Without the calves."]
    content = read([*page([OPENING]), *cells, *set_down(own_notes, 550.0, size=SMALL)])
    text = " ".join(content.paragraphs)
    assert all(note in text for note in own_notes)
    assert "412*" in text and "438*" in text


def test_only_the_note_under_its_own_column_comes_out_of_two_columns() -> None:
    left: list[Text] = [
        "The left column tells",
        ("of the herd", mark("1"), " and of the"),
        "river, which rose in",
    ]
    right = ["the spring and fell in", "the summer, as rivers", "of that country will."]
    content = read(
        [
            *set_down(left, TOP),
            *set_down(["1. Survey, at 12."], 130.0, size=SMALL),
            *set_down(right, TOP, x=330.0),
        ]
    )
    assert content.paragraphs == (
        "The left column tells of the herd and of the river, which rose in the spring and fell in "
        "the summer, as rivers of that country will.",
    )


@pytest.mark.parametrize(
    "foot", [["2. Ridge Survey, at 12."], []], ids=["a note with another number", "no note on the page"]
)
def test_a_raised_number_stays_without_a_note_of_its_number_on_its_page(foot: list[str]) -> None:
    content = read(page([OPENING, ("The herd grew", mark("1"), " that year.")], foot))
    assert "The herd grew1 that year." in " ".join(content.paragraphs)


def test_endnotes_stay_where_they_are() -> None:
    noted: Text = ("The herd grew", mark("1"), " that year.")
    endnotes = ["1. Ridge Survey, at 12.", "2. Id. at 14."]
    last = [DrawnLine("Endnotes", LEFT_MARGIN, TOP, BODY), *set_down(endnotes, TOP - 20, size=SMALL)]
    text = " ".join(read(page([OPENING, noted]), last).paragraphs)
    assert text == f"{OPENING} The herd grew1 that year. Endnotes {' '.join(endnotes)}"


def test_notes_whose_marks_a_scan_lost_are_known_by_their_count() -> None:
    pages = [page(about(PLACES[n]), [f"{n}. Survey, at {n}."]) for n in (1, 2, 3)]
    expected = " ".join(line for n in (1, 2, 3) for line in about(PLACES[n]))
    assert " ".join(read(*pages).paragraphs) == expected
    assert "Survey" in " ".join(read(*pages[:2]).paragraphs)


def test_a_pdf_with_no_footnote_gives_the_same_text_and_no_new_kind_of_removal() -> None:
    content = PdfExtractor().extract(fetched(journal_article_pdf()))
    assert {kind for _, kind, _ in left_out(content)} <= {"running_header", "running_footer", "page_number"}
    plain = read(page([OPENING, CLOSING]), page(about("The ridge")))
    assert plain.paragraphs == (f"{OPENING} {CLOSING}", " ".join(about("The ridge")))
    assert plain.left_out == ()


def test_the_missing_text_check_is_silent_about_what_came_out() -> None:
    body = pdf_bytes(
        [
            page(
                [OPENING, ("The herd grew by", mark("1"), " a tenth in every year that the river")],
                [(mark("1"), "The norm is |x|", mark("2"), " here, says the survey.")],
            ),
            page(["flooded, and it shrank in the others.", CLOSING]),
        ]
    )
    text = " ".join(PdfExtractor().extract(fetched(body)).paragraphs)
    assert "survey" not in text
    check = PageTextPassageCheck().check(
        body, content_type="application/pdf", text=text, start=0, end=len(text)
    )
    assert check.missing == ()
