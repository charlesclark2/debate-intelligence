"""An article whose PDF only shows its spaces, by where each word stands (v1-e09-t93).

The made-up PDFs draw every piece of text by itself and set its type size after its place, as macOS does.
pypdf then takes no gap for a space. Every name in them is invented.
"""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Final

import pytest
from tests.fixtures.extraction.build_pdf_fixtures import (
    LEFT_MARGIN,
    Drawn,
    DrawnLine,
    PiecedLine,
    PlacedWords,
    SetOff,
    font_with_widths,
    pdf_bytes,
)

from debate_core.integrations.pdf_extractor import PdfExtractor, PdfMetadataReader
from debate_core.integrations.pdf_passage import marks_a_card_lacks
from debate_core.retrieval.extraction import ExtractedContent
from debate_core.retrieval.fetch_types import FetchResult

URL: Final = "https://journal.example/articles/quellvar.pdf"
WHEN: Final = datetime(2026, 12, 29, 12, 0, tzinfo=UTC)
SIZE: Final = 11.0

ARTICLE: Final = (
    "The Quellvar council counted its herons each spring from the ridge above",
    "the town, and the wardens of Ostrand wrote every number in one ledger. No",
    "warden was paid for the work (Tamsin 1984), and no count was ever missed.",
    "When the river moved, the council asked whether the ledger should move too.",
)
"""273 characters with no space on their page but the ones its gaps show."""


def placed(text: str, y: float, *, gap: float = 0.25, x: float = LEFT_MARGIN) -> PlacedWords:
    """`text` with each word placed by itself, and `gap` between two of them."""
    parts: list[str | float] = []
    for word in text.split(" "):
        parts += [gap, word]
    return PlacedWords(tuple(parts[1:]), x, y, SIZE)


def article(*, top: float = 700.0) -> list[Drawn]:
    return [placed(line, top - 14 * at) for at, line in enumerate(ARTICLE)]


def read(*pages: list[Drawn], font: bytes | None = None) -> ExtractedContent:
    return PdfExtractor().extract(fetched(pdf_bytes(pages, font=font or font_with_widths())))


def fetched(body: bytes) -> FetchResult:
    return FetchResult(
        requested_url=URL,
        final_url=URL,
        elapsed_ms=1.0,
        fetched_at=WHEN,
        body=body,
        content_type="application/pdf",
    )


def test_words_that_only_their_places_set_apart_are_read_with_those_spaces_and_no_others() -> None:
    more = (
        # A word in pieces that touch, or nearly, stays one word. A wide gap in a full line is one space.
        PlacedWords(("Her", 0.04, "ons", 0.16, "k", 0.14, "ept", 1.8, "away."), LEFT_MARGIN, 600.0, SIZE),
        placed(
            "Wardens \u2013 a few of them \u2013 and J. S. Tamsin blamed the 1987 flood on a govern-", 586.0
        ),
        placed("ment that would count again.", 572.0),
        # The type changes inside a word with no move, and one space is in the file.
        PiecedLine(
            (
                "Ostr",
                SetOff("an", up=0, size=9.0),
                SetOff("d", up=0, size=SIZE, gap=0.1),
                SetOff("slept.", up=0, size=SIZE, gap=3.0),
            ),
            LEFT_MARGIN,
            558.0,
            SIZE,
        ),
        PlacedWords(("Nobody", " ", 0.25, "left."), LEFT_MARGIN, 544.0, SIZE),
    )
    ordinary = DrawnLine("The second page has its spaces, and keeps each as it is.", LEFT_MARGIN, 700.0, SIZE)

    text = read([*article(), *more], [ordinary, placed("Only this line lost its own.", 660.0)])

    assert text.paragraphs == (
        " ".join(ARTICLE),
        "Herons kept away. Wardens \u2013 a few of them \u2013 and J. S. Tamsin blamed the 1987 flood on a "
        "government that would count again. Ostrand slept. Nobody left.",
        "The second page has its spaces, and keeps each as it is. Only this line lost its own.",
    )


def test_a_power_and_a_notes_number_are_read_as_before_with_the_space_after_them() -> None:
    line = PlacedWords(
        ("They", 0.25, "saw", 0.25, "10", SetOff("8"), 0.3, "eggs", SetOff("1"), 0.3, "that", 0.25, "year."),
        LEFT_MARGIN,
        600.0,
        SIZE,
    )
    note = PlacedWords(
        ("1.", 0.25, "Ostrand", 0.25, "Ledger,", 0.25, "at", 0.25, "12."), LEFT_MARGIN, 90.0, 8.0
    )

    text = read([*article(), line, note])

    assert text.paragraphs[1:] == ("They saw 10^8 eggs that year.",)
    assert [removed.text for removed in text.removed_lines] == ["1. Ostrand Ledger, at 12."]


@pytest.mark.parametrize(
    ("drawn", "as_it_is"),
    [
        pytest.param(placed("O S T R A N D", 600.0, gap=0.4), "OSTRAND", id="letters set wide apart"),
        pytest.param(placed("H + 2 = 3 k", 600.0), "H+2=3k", id="a formula on its own line"),
        pytest.param(
            placed("It holds when 5 \u00d7 k = |. 5| (a, b) in spring.", 600.0),
            "It holds when 5\u00d7k=|.5| (a,b) in spring.",
            id="a formula in a sentence",
        ),
        pytest.param(
            PlacedWords(("North", 0.25, "ridge", 3.0, "12", 0.9, "14"), LEFT_MARGIN, 600.0, SIZE),
            "Northridge 1214",
            id="a row of a table",
        ),
        pytest.param(
            PlacedWords(
                ("See", 0.25, "https:", "//quellvar", 0.03, ".example/", "herons"), LEFT_MARGIN, 600.0, SIZE
            ),
            "See https://quellvar.example/herons",
            id="an address",
        ),
    ],
)
def test_what_is_not_running_words_gains_no_space(drawn: Drawn, as_it_is: str) -> None:
    text = read([*article(), drawn])

    assert text.paragraphs == (" ".join(ARTICLE), as_it_is)


def test_code_and_a_language_written_without_spaces_gain_none() -> None:
    line = "if herons are counted then write the ledger"
    code = read([*article(), placed(line, 600.0)], font=font_with_widths(fixed_width=True))
    # The font draws "n" and "o" as two Chinese characters.
    chinese = font_with_widths(encoding=b"<< /Differences [110 /uni6CB3 /uni6D41] >>")
    unspaced = read([*article(), placed("Ridge onon noon onno town", 600.0)], font=chinese)

    assert line.replace(" ", "") in code.text
    assert "\u6d41\u6cb3\u6d41\u6cb3\u6cb3\u6d41\u6d41\u6cb3\u6d41\u6cb3\u6cb3\u6d41" in unspaced.text


def test_a_card_cut_before_and_one_cut_now_are_both_told_of_a_number_they_lack() -> None:
    line = PlacedWords(
        ("They", 0.25, "saw", 0.25, "10", SetOff("8"), 0.3, "eggs", 0.25, "that", 0.25, "year."),
        LEFT_MARGIN,
        600.0,
        SIZE,
    )
    raw = pdf_bytes([[*article(), line]], font=font_with_widths())
    now = f"{' '.join(ARTICLE)} They saw 108 eggs that year."
    before = re.sub(r"(?<! \()(?<!\.) ", "", now)

    for text in (now, before):
        assert len(marks_a_card_lacks(raw, text=text, start=0, end=len(text))) == 1, text


def test_a_cites_title_has_the_spaces_too() -> None:
    title = PlacedWords(("Counting", 0.25, "Herons", 0.25, "in", 0.25, "Ostrand"), LEFT_MARGIN, 740.0, 20.0)
    raw = pdf_bytes([[title, *article()]], font=font_with_widths())

    found = PdfMetadataReader().read(raw, content_type=None, retrieved_url=URL, retrieved_at=WHEN)

    assert [one.value for one in found.title] == ["Counting Herons in Ostrand"]
