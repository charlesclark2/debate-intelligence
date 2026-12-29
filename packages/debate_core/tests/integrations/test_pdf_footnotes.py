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
PLACES: Final = (
    "The ridge", "The town", "The river", "The hut", "The herd",
    "The road", "The bridge", "The mill", "The ford", "The wood",
)  # fmt: skip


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
            for header, place in zip(headers, PLACES, strict=False)
        )
    )


def test_a_header_with_a_changing_page_number_comes_out_on_facing_pages() -> None:
    headers = [f"{n} A Made-Up Law Review" if n % 2 == 0 else f"2026] ON HERDS {n}" for n in range(416, 422)]
    content = headed(headers)
    assert " ".join(content.paragraphs) == " ".join(line for place in PLACES[:6] for line in about(place))
    assert {kind for _, kind, _ in left_out(content)} == {"running_header"}


@pytest.mark.parametrize(("areas", "others"), [(2, 4), (3, 7)], ids=["two of six pages", "three of ten"])
def test_headings_that_count_from_page_to_page_stay(areas: int, others: int) -> None:
    headings = [f"Priority Research Area {number}" for number in range(3, 3 + areas)]
    text = " ".join(headed(["Of the Survey", *headings, *"ABCDEFGH"[: others - 1]]).paragraphs)
    assert all(heading in text for heading in headings)


def test_a_caption_at_a_pages_foot_comes_out_and_a_mention_of_a_figure_stays() -> None:
    caption = ["Figure 3. The count of the herd by year,", "with the floods of the river marked."]
    captioned = read(page([OPENING, CLOSING], caption))
    assert captioned.paragraphs == (f"{OPENING} {CLOSING}",)
    assert left_out(captioned) == [(1, "caption", sum(map(len, caption)))]
    mention = "Figure 3 shows the count of the herd by year."
    assert mention in " ".join(read(page([OPENING, CLOSING], [mention])).paragraphs)


BOXED: Final = "The box says the state killed 40 people."


@pytest.mark.parametrize(
    ("over", "size"),
    [(["1. Ridge Survey, at 12."], SMALL), ([(mark("1"), "Ridge Survey, at 12.")], BODY)]
    + [(["Figure 3. The count of the herd by year."], SMALL)],
    ids=["a note", "a note as large as the body", "a caption"],
)
def test_small_text_far_under_the_last_note_or_a_caption_stays(over: list[Text], size: float) -> None:
    noted: Text = ("The herd grew", mark("1"), " that year.")
    content = read(
        [*page([OPENING, noted]), *set_down(over, 200.0, size=size), *set_down([BOXED], 90.0, size=size)]
    )
    text = " ".join(content.paragraphs)
    assert BOXED in text
    assert "Ridge Survey" not in text and "Figure 3" not in text


def test_a_note_far_under_the_one_before_comes_out_and_a_numbered_line_no_mark_names_stays() -> None:
    noted: Text = ("The herd grew", mark("1"), " that year, and then it fell", mark("2"), " again.")
    notes = [*set_down(["1. Ridge Survey."], 300.0, size=SMALL), *set_down(["2. Id."], 200.0, size=SMALL)]
    boxed = set_down(["3. The box says the state killed 40 people."], 90.0, size=SMALL)
    text = " ".join(read([*page([OPENING, noted]), *notes, *boxed]).paragraphs)
    assert text.endswith("and then it fell again. 3. The box says the state killed 40 people.")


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


CONTENTS: Final = ["1. The Survey ............ 12", "2. The Count ............ 14"]


def noted_pages(first: int = 1) -> list[list[Drawn]]:
    return [
        page(
            [f"{PLACES[n]} was seen first.", (f"{PLACES[n]} was then drawn", mark(str(n)), " again.")],
            [f"{n}. {PLACES[n]} Survey."],
        )
        for n in range(first, first + 3)
    ]


def test_contents_lines_over_an_authors_note_stay() -> None:
    first = [
        *set_down([("Ada Quillfeather", mark("*")), OPENING], TOP),
        *set_down(CONTENTS, 400.0, size=10.0),
        DrawnLine(AUTHORS_NOTE, LEFT_MARGIN, 130.0, SMALL),
    ]
    text = " ".join(read(first, *noted_pages()).paragraphs)
    assert all(line in text for line in CONTENTS)
    assert AUTHORS_NOTE not in text and "Survey." not in text


@pytest.mark.parametrize(
    ("foot", "size"),
    [(CONTENTS, SMALL), (NUMBERED, 10.0)],
    ids=["a table of contents", "a list of its own size"],
)
def test_numbered_lines_that_only_look_like_the_documents_first_notes_stay(
    foot: list[str], size: float
) -> None:
    text = " ".join(
        read(page([OPENING, CLOSING], foot, foot_size=size), *noted_pages(len(foot) + 1)).paragraphs
    )
    assert all(line in text for line in foot)
    assert "Survey." not in text


def test_a_note_whose_mark_was_not_found_comes_out_with_the_next_one() -> None:
    noted: Text = ("The herd grew, and then it shrank", mark("2"), " again.")
    content = read(page([OPENING, noted], ["1. Ridge Survey, at 12.", "2. Id. at 14."]))
    assert content.paragraphs == (f"{OPENING} The herd grew, and then it shrank again.",)


def test_a_mark_in_small_type_does_not_make_the_line_that_answers_it_a_footnote() -> None:
    of_a_table: Text = ("The count of the herd by ridge and by river", mark("1"), " in all years.")
    content = read(
        [
            *page([OPENING]),
            *set_down([of_a_table], 600.0, size=SMALL),
            *set_down([CLOSING], 500.0),
            *set_down(["1. Without the calves."], 130.0, size=SMALL),
        ],
        *noted_pages(),
    )
    assert "by river1 in all years." in " ".join(content.paragraphs)
    assert "1. Without the calves." in " ".join(content.paragraphs)


def test_a_small_line_with_body_text_under_it_stays() -> None:
    noted: Text = ("The herd grew", mark("1"), " that year.")
    content = read([*set_down([CLOSING], 80.0), *page([OPENING, noted], ["1. Ridge Survey, at 12."])])
    assert "1. Ridge Survey, at 12." in " ".join(content.paragraphs)


@pytest.mark.parametrize(
    ("note", "x", "y"),
    [
        ("1. Ridge Survey, at 12.", LEFT_MARGIN, 140.0),
        ("1. Ridge Survey, and see also", LEFT_MARGIN + 30, 140.0),
        ("1. Ridge Survey, and see also", LEFT_MARGIN, 300.0),
    ],
    ids=["the note before ended", "it is set in from the notes", "it stands far above the next note"],
)
def test_a_quotation_over_the_next_pages_notes_is_not_the_rest_of_the_note_before(
    note: str, x: float, y: float
) -> None:
    first = page([OPENING, ("The herd grew", mark("1"), " that year.")], [note])
    second = [
        *page([CLOSING, ("It shrank", mark("2"), " after that.")]),
        *set_down(QUOTED, y, x=x, size=SMALL),
        *set_down(["2. Town Survey, at 3."], 120.0, size=SMALL),
    ]
    text = " ".join(read(first, second).paragraphs)
    assert all(line in text for line in QUOTED)
    assert "Survey" not in text


type Row = tuple[tuple[str | SetOff, ...], tuple[str | SetOff, ...]]


def table(rows: Sequence[Row], y: float, *, by_column: bool = False) -> list[Drawn]:
    """Two columns of cells, drawn row by row, which reads as one line for each row, or column by column."""
    cells = [
        (at, column, PiecedLine(row[column], (72.0, 260.0)[column], y - at * STEP, BODY))
        for at, row in enumerate(rows)
        for column in (0, 1)
    ]
    return [cell for *_, cell in sorted(cells, key=lambda one: (one[1], one[0]) if by_column else one[:2])]


@pytest.mark.parametrize("raised", ["*", "1"])
@pytest.mark.parametrize("header", [[(("Year",), ("Herd",))], []], ids=["a header row", "its title alone"])
def test_a_tables_own_notes_stay_with_the_table(header: list[Row], raised: str) -> None:
    rows: list[Row] = [
        *header,
        (("Dry", mark(raised)), ("few", mark("a"))),
        (("Wet", mark(raised)), ("438",)),
        (("The herd in all the years",), ("850",)),
    ]
    own_notes = ["a Without the calves that were born there.", f"{raised} Counted at dusk."]
    title = "The herd by weather and by ridge"
    content = read(
        [
            *set_down([OPENING, title], 640.0),
            *table(rows, 640.0 - 2 * STEP),
            *set_down(own_notes, 550.0, size=SMALL),
        ],
        *noted_pages(),
    )
    text = " ".join(content.paragraphs)
    assert all(note in text for note in own_notes)
    assert f"Dry{raised}" in text
    assert "Survey." not in text


@pytest.mark.parametrize("by_column", [False, True])
def test_a_tables_note_stays_when_a_table_above_the_text_has_the_same_symbol(by_column: bool) -> None:
    above = table([(("Dry", mark("*")), ("412",)), (("Wet", mark("*")), ("438",))], TOP, by_column=by_column)
    below = table([(("North",), ("12",)), (("South",), ("14",))], 200.0)
    content = read(
        [*above, *set_down([OPENING, CLOSING], 600.0), *below, *set_down(["* At dusk."], 160.0, size=SMALL)]
    )
    assert "* At dusk." in " ".join(content.paragraphs)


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


DEMANDS: Final = [
    "1. The state must ban the drones at once.",
    "2. The state must pay the towns back.",
    "3. The state must count the dead.",
]


def notes_at_the_end(title: str, count: int) -> list[Drawn]:
    notes = [f"{n}. Survey of {PLACES[n]}, at {n}." for n in range(1, count + 1)]
    return [DrawnLine(title, LEFT_MARGIN, TOP, BODY), *set_down(notes, TOP - 20, size=SMALL)]


@pytest.mark.parametrize("size", [SMALL, 10.0])
def test_an_authors_list_at_a_pages_foot_stays_when_the_notes_stand_at_the_end(size: float) -> None:
    noted: Text = ("The herd grew", mark("1"), " that year, and then it fell", mark("2"), " again.")
    content = read(page([OPENING, noted], DEMANDS, foot_size=size), notes_at_the_end("Endnotes", 2))
    text = " ".join(content.paragraphs)
    assert text.startswith(
        " ".join([OPENING, "The herd grew1 that year, and then it fell2 again.", *DEMANDS, "Endnotes 1."])
    )
    assert left_out(content)[0] == (1, "may_be_a_footnote", sum(map(len, DEMANDS)))
    assert {kind for _, kind, _ in left_out(content)} == {"may_be_a_footnote"}


@pytest.mark.parametrize(
    "endnotes", [["[1] Survey, at 12.", "[2] Id. at 14."], ["1", "Survey, at 12.", "2", "Id. at 14."]]
)
def test_an_authors_list_stays_however_the_endnotes_print_their_numbers(endnotes: list[str]) -> None:
    noted: Text = ("The herd grew", mark("1"), " that year, and then it fell", mark("2"), " again.")
    last = [DrawnLine("Endnotes", LEFT_MARGIN, TOP, BODY), *set_down(endnotes, TOP - 20, size=SMALL)]
    text = " ".join(read(page([OPENING, noted], DEMANDS), last).paragraphs)
    assert " ".join(["and then it fell2 again.", *DEMANDS]) in text


def seven_noted_pages(feet: dict[int, list[str]]) -> list[list[Drawn]]:
    return [
        page([f"{PLACES[n]} was seen first.", (f"{PLACES[n]} was then drawn", mark(str(n)), " again.")], foot)
        for n in range(1, 8)
        for foot in [feet.get(n, [])]
    ]


MORE: Final = ["1. The town must be told.", "2. The mill must close.", "3. The ford must open."]


@pytest.mark.parametrize(
    ("pages", "feet", "last"),
    [
        (7, {1: DEMANDS}, []),
        (2, {1: DEMANDS}, []),
        (7, {1: DEMANDS, 3: MORE}, [notes_at_the_end("Endnotes", 7)]),
    ],
    ids=["cut off before its endnotes", "half of its pages", "with its endnotes"],
)
def test_an_authors_lists_stay_when_most_pages_that_raise_a_number_have_no_note(
    pages: int, feet: dict[int, list[str]], last: list[list[Drawn]]
) -> None:
    content = read(*seven_noted_pages(feet)[:pages], *last)
    text = " ".join(content.paragraphs)
    assert all(line in text for foot in feet.values() for line in foot)
    assert all(f"was then drawn{n} again." in text for n in range(1, pages + 1))
    assert {kind for _, kind, _ in left_out(content)} == {"may_be_a_footnote"}


def test_an_authors_list_as_large_as_the_body_stays_and_is_named_too() -> None:
    noted: Text = ("The herd grew", mark("1"), " that year.")
    raised = set_down([(mark("1"), "The state must ban the drones at once.")], 130.0)
    content = read([*page([OPENING, noted]), *raised], notes_at_the_end("Endnotes", 1))
    assert "1The state must ban the drones at once." in " ".join(content.paragraphs)
    assert left_out(content)[0] == (1, "may_be_a_footnote", 39)


def test_footnotes_come_out_of_a_paper_that_has_a_numbered_reference_list_too() -> None:
    content = read(*noted_pages(), notes_at_the_end("References", 5))
    text = " ".join(content.paragraphs)
    assert "Survey." not in text
    assert "was then drawn again." in text
    assert "References 1. Survey of The town, at 1." in text


def test_endnotes_on_the_page_the_text_ends_on_do_not_hide_an_authors_list() -> None:
    noted: Text = ("The herd grew", mark("1"), " that year.")
    closing: Text = ("The count has gone on ever since", mark("2"), " in the town.")
    endnotes = ["1. Survey of the ridge, at 12.", "2. Survey of the town, at 14."]
    text = " ".join(read(page([OPENING, noted], DEMANDS), page([closing], endnotes)).paragraphs)
    assert text == " ".join(
        [OPENING, "The herd grew1 that year.", *DEMANDS]
        + ["The count has gone on ever since2 in the town.", *endnotes]
    )


def test_a_pdf_that_raises_numbers_in_small_type_alone_is_read() -> None:
    small: Text = ("The count of the herd by ridge and by river", mark("1"), " in all years.")
    raised: Text = (mark("*"), "Ada Quillfeather is a professor.")
    first = [*page([OPENING, ("The herd grew", mark("*"), " then.")]), *set_down([small], 300.0, size=SMALL)]
    text = " ".join(read([*first, *set_down([CLOSING, raised], 200.0)], *noted_pages()).paragraphs)
    assert "by river1 in all years." in text


def test_an_authors_note_comes_out_of_a_paper_with_endnotes_and_the_list_under_it_stays() -> None:
    first = page([("Ada Quillfeather", mark("*")), OPENING, ("The herd grew", mark("1"), " then.")])
    foot = set_down([AUTHORS_NOTE, *DEMANDS], 130.0, size=SMALL)
    text = " ".join(read([*first, *foot], notes_at_the_end("Endnotes", 1)).paragraphs)
    assert AUTHORS_NOTE not in text and "Ada Quillfeather The herd" in text
    assert " ".join(["The herd grew1 then.", *DEMANDS]) in text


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
                [(mark("1"), "The river holds 10", mark("8"), " drops, says the survey.")],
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
