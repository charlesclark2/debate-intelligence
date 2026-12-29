"""A power or a stacked fraction in a made-up PDF is written, or left alone and named (v1-e09-t77).

Each page is three lines by the small writer in `tests/fixtures/extraction/build_pdf_fixtures.py`. The middle
one holds the number, raised by a move of the pen or by the font's own rise, and is written out by hand as a
person reads it. The check's tests write the snapshot's text by hand too, as the older reader left it.
"""

from __future__ import annotations

from typing import Final

import pytest
from tests.fixtures.extraction.build_pdf_fixtures import (
    LEFT_MARGIN,
    Bar,
    Drawn,
    DrawnLine,
    PiecedLine,
    SetOff,
    pdf_bytes,
    width_of,
)

from debate_core.integrations.page_blocks import PageTextPassageCheck
from debate_core.integrations.pdf_extractor import PdfExtractor
from debate_core.retrieval.passage_check import PassageCheck, TextKind, Uncheckable

from .test_pdf_extractor import fetched

OPENING: Final = "The survey ran for nine years in the four towns by the river."
CLOSING: Final = "The towns have asked for another count before the next flood season."
SIZE: Final = 10.0


def line(text: str, y: float) -> DrawnLine:
    return DrawnLine(text, LEFT_MARGIN, y, SIZE)


def page_with(*parts: str | SetOff, by_rise: bool = False, turned: bool = False) -> bytes:
    middle = PiecedLine(parts, LEFT_MARGIN, 686.0, SIZE, by_rise=by_rise, turned=turned)
    return pdf_bytes([[line(OPENING, 700.0), middle, line(CLOSING, 672.0)]])


def text_of(body: bytes) -> str:
    return " ".join(PdfExtractor().extract(fetched(body)).paragraphs)


def checked(body: bytes, kept: str, passage: str | None = None) -> PassageCheck:
    passage = kept if passage is None else passage
    start = kept.index(passage)
    return PageTextPassageCheck().check(
        body, content_type="application/pdf", text=kept, start=start, end=start + len(passage)
    )


def named(check: PassageCheck) -> list[tuple[TextKind, str]]:
    return [(found.kind, found.opening) for found in check.missing]


RAISED_BY: Final = pytest.mark.parametrize("by_rise", [False, True], ids=["by a move", "by the font's rise"])

POWERS: Final = {
    "after ten": (("They counted 10", SetOff("8"), " grains."), "They counted 10^8 grains."),
    "after a decimal": (("It grew by 1.05", SetOff("8"), " in all."), "It grew by 1.05^8 in all."),
    "after a bracket": (("It grew by (1 + r)", SetOff("10"), "."), "It grew by (1 + r)^10."),
    "after a symbol": (("The norm is |x|", SetOff("2"), " here."), "The norm is |x|^2 here."),
    "with a sign": (("A dose of 3 x 10", SetOff("-6"), " grams."), "A dose of 3 x 10^-6 grams."),
    "in two pieces": (
        ("They counted 10", SetOff("1"), SetOff("6"), " grains."),
        "They counted 10^16 grains.",
    ),
    "in type of one size": (("They counted 10", SetOff("8", size=SIZE), "."), "They counted 10^8."),
    "with a letter touching it": (("They used 10", SetOff("8"), "g of it."), "They used 10^8 g of it."),
}


@RAISED_BY
@pytest.mark.parametrize("power", POWERS)
def test_a_power_in_a_pdf_is_written_and_a_card_with_the_old_text_is_named(power: str, by_rise: bool) -> None:
    parts, written = POWERS[power]
    body = page_with(*parts, by_rise=by_rise)
    assert text_of(body) == f"{OPENING} {written} {CLOSING}"

    kept = f"{OPENING} {written} {CLOSING}"
    older = f"{OPENING} {''.join(p if isinstance(p, str) else p.text for p in parts)} {CLOSING}"
    assert checked(body, kept) == PassageCheck(uncheckable=Uncheckable.NOT_A_WEB_PAGE)
    (found,) = checked(body, older).missing
    assert found.kind is TextKind.RAISED_NUMBER
    assert found.opening.endswith(str(parts[0]))


SILENT: Final = {
    "a note after a full stop": ("The count ended.", SetOff("3"), " It was right."),
    "a note after a word": ("The count", SetOff("3"), " was right."),
    "an ordinal": ("It ended on the 4", SetOff("th"), " of May."),
    "a lowered number": ("They measured CO", SetOff("2", up=-2.0), " each year."),
    "a lowered number after ten": ("They wrote 10", SetOff("2", up=-2.0), " in base two."),
    "square metres": ("They covered 1,200 m", SetOff("2"), " in all."),
}
UNCLEAR: Final = {
    "a year with a note": ("It ended in 1998", SetOff("3"), " with a flood."),
    "after a whole number": ("They tried 2", SetOff("10"), " ways."),
    "after a letter": ("The fit was R", SetOff("2"), " of 0.4."),
    "after brackets with no sum": ("It took half (45%)", SetOff("2"), " of them."),
    "a power of nought": ("The scale starts at 10", SetOff("0"), " grains."),
    "a comma in it": ("It says so (as we did)", SetOff("4,115"), " twice."),
}


@RAISED_BY
@pytest.mark.parametrize("raised", [*SILENT, *UNCLEAR])
def test_a_note_an_ordinal_and_a_lowered_number_are_unchanged_and_only_an_unclear_number_is_named(
    raised: str, by_rise: bool
) -> None:
    parts = {**SILENT, **UNCLEAR}[raised]
    kept = f"{OPENING} {''.join(p if isinstance(p, str) else p.text for p in parts)} {CLOSING}"
    body = page_with(*parts, by_rise=by_rise)
    assert text_of(body) == kept

    check = checked(body, kept)
    assert check.uncheckable is Uncheckable.NOT_A_WEB_PAGE
    assert [(kind, opening.endswith(str(parts[0]))) for kind, opening in named(check)] == (
        [(TextKind.RAISED_NUMBER, True)] if raised in UNCLEAR else []
    )


def test_a_raised_number_with_a_gap_before_it_is_left_apart_and_named() -> None:
    body = page_with("They counted 10", SetOff("8", gap=0.8), " grains.")
    kept = f"{OPENING} They counted 10 8 grains. {CLOSING}"
    assert text_of(body) == kept
    assert [kind for kind, _ in named(checked(body, kept))] == [TextKind.RAISED_NUMBER]


def test_a_raised_number_on_a_line_that_runs_up_the_page_is_read_as_any_other() -> None:
    body = page_with("They counted 10", SetOff("8"), " grains.", turned=True)
    assert "They counted 10^8 grains." in text_of(body)


def test_a_number_that_a_note_beside_it_has_too_is_never_a_power() -> None:
    """The note may stand under its number or open the next page. On a third page it says nothing."""
    counted = PiecedLine(("They counted 10", SetOff("4"), " grains."), LEFT_MARGIN, 686.0, SIZE)
    page: list[Drawn] = [line(OPENING, 700.0), counted]
    note = line("4 The state's own count was lower.", 100.0)
    after = [line(CLOSING, 700.0)]
    for pages, is_power in (
        ([[*page, note], after], False),
        ([page, [note]], False),
        ([page, after, [note]], True),
    ):
        body = pdf_bytes(pages)
        assert ("10^4 grains" in text_of(body)) is is_power
        assert ("104 grains" in text_of(body)) is not is_power


def counting_notes(*numbers: int) -> list[Drawn]:
    """A line with each number raised after a word, down the page."""
    return [
        PiecedLine(
            (f"Town {at} was counted", SetOff(str(number)), " in May."), LEFT_MARGIN, 700.0 - 14 * at, SIZE
        )
        for at, number in enumerate(numbers, start=1)
    ]


@pytest.mark.parametrize(
    ("notes", "reads"),
    [
        ((1, 2, 4, 5), "103 grains"),
        ((1, 2, 3, 4), "10^3 grains"),
        ((1, 2, 5, 6), "103 grains"),
        ((9, 2, 31, 7), "103 grains"),
        ((21, 22, 23, 24), "10^3 grains"),
    ],
    ids=["the one missing", "the count is whole without it", "between two", "in no order", "far from them"],
)
def test_a_number_that_may_be_one_of_the_pdfs_notes_is_left_alone(notes: tuple[int, ...], reads: str) -> None:
    counted = PiecedLine(("They counted 10", SetOff("3"), " grains."), LEFT_MARGIN, 665.0, SIZE)
    drawn = counting_notes(*notes)
    body = pdf_bytes([[*drawn[:2], counted, *drawn[2:]]])
    assert reads in text_of(body)
    kinds = [kind for kind, _ in named(checked(body, text_of(body)))]
    assert kinds == ([] if "^" in reads else [TextKind.RAISED_NUMBER])


def drawn_when_its_line_is_done(text: str, number: str, after: str, y: float) -> list[Drawn]:
    """A line in two pieces, and then a number raised after the first of them, as TeX's PDFs may draw it."""
    ends = LEFT_MARGIN + width_of(text, SIZE)
    small = DrawnLine(number, ends, y + 4, 6.0)
    return [line(text, y), DrawnLine(after, ends + width_of(number, 6.0), y, SIZE), small]


def test_a_number_drawn_when_its_line_is_done_is_on_the_count_of_notes_and_never_a_power() -> None:
    counted = PiecedLine(("They counted 10", SetOff("3"), " grains."), LEFT_MARGIN, 672.0, SIZE)
    notes = [
        *drawn_when_its_line_is_done("The first town", "1", " was counted.", 700.0),
        *drawn_when_its_line_is_done("The next town", "2", " was counted.", 686.0),
    ]
    assert "103 grains" in text_of(pdf_bytes([[*notes, counted]])), "it goes on the count of the two notes"

    apart = drawn_when_its_line_is_done("The first town", "8", " lost 10", 700.0)
    body = pdf_bytes([[*apart, line(CLOSING, 660.0)]])
    assert "lost 108" in text_of(body)
    assert [kind for kind, _ in named(checked(body, text_of(body)))] == [TextKind.RAISED_NUMBER]


def test_only_a_raised_number_inside_the_passage_is_named_with_the_words_before_it() -> None:
    body = page_with("They counted 10", SetOff("8"), " grains.")
    older = f"{OPENING} They counted 108 grains. {CLOSING}"
    assert named(checked(body, older)) == [
        (TextKind.RAISED_NUMBER, "r nine years in the four towns by the river. They counted 10")
    ]
    assert named(checked(body, older, OPENING)) == named(checked(body, older, CLOSING)) == []
    assert checked(body, older, "They counted 108 grains.").missing != ()


FRACTION_AT: Final = LEFT_MARGIN + width_of("The share rose by ", SIZE)


def page_with_a_fraction(*, bar_width: float = 13.0, beside: bool = True) -> bytes:
    """ "The share rose by 25/48 of the old one.", the 25 over the 48."""
    after = LEFT_MARGIN + width_of("The share rose by ", SIZE) + 15
    middle: list[Drawn] = [
        *([line("The share rose by", 686.0)] if beside else []),
        DrawnLine("25", FRACTION_AT + 1, 691.0, SIZE),
        Bar(FRACTION_AT, 689.0, bar_width),
        DrawnLine("48", FRACTION_AT + 1, 680.0, SIZE),
        *([DrawnLine("of the old one.", after, 686.0, SIZE)] if beside else []),
    ]
    return pdf_bytes([[line(OPENING, 712.0), *middle, line(CLOSING, 660.0)]])


def test_a_stacked_fraction_is_left_as_it_is_and_named_with_the_words_before_it() -> None:
    body = page_with_a_fraction()
    kept = text_of(body)
    assert "^" not in kept and "/" not in kept
    assert named(checked(body, kept)) == [
        (TextKind.FORMULA, "nine years in the four towns by the river. The share rose by")
    ]
    assert checked(body, kept).uncheckable is Uncheckable.NOT_A_WEB_PAGE


@pytest.mark.parametrize(
    "body",
    [
        page_with_a_fraction(bar_width=60.0),
        page_with_a_fraction(beside=False),
        pdf_bytes(
            [
                [
                    line(OPENING, 712.0),
                    line("*", 686.0),
                    DrawnLine("Costs", LEFT_MARGIN + 12, 686.0, SIZE),
                    Bar(LEFT_MARGIN + 12, 685.0, width_of("Costs", SIZE)),
                    DrawnLine("are shared", LEFT_MARGIN + 12, 674.0, SIZE),
                    line(CLOSING, 640.0),
                ]
            ]
        ),
    ],
    ids=["a rule across the page", "a column of a table", "an underlined item of a list"],
)
def test_text_over_a_line_over_text_is_no_formula_without_the_shape_of_one(body: bytes) -> None:
    assert named(checked(body, text_of(body))) == []


def test_a_pdf_whose_text_is_not_the_snapshots_or_that_cannot_be_read_names_nothing() -> None:
    whole = PassageCheck(uncheckable=Uncheckable.NOT_A_WEB_PAGE)
    body = page_with("They counted 10", SetOff("8"), " grains.")
    other = "Another article, on another matter, that has no word of the page it is said to be cut from."
    assert checked(body, other) == whole
    assert checked(body[:200], f"{OPENING} {CLOSING}") == whole


def test_only_an_older_version_of_the_layout_rules_is_outdated() -> None:
    extractor = PdfExtractor()
    assert extractor.version.startswith("pdf-layout-2+pypdf-")
    said = {
        version: extractor.is_outdated(version)
        for version in (
            "pypdf/pdf-layout-1+pypdf-7.4.2",
            f"pypdf/{extractor.version}",
            "pypdf/pdf-layout-2+pypdf-6.21.2",
            "trafilatura/html-1+trafilatura-2.0.0",
            "user-supplied-text-1",
        )
    }
    assert [version for version, outdated in said.items() if outdated] == ["pypdf/pdf-layout-1+pypdf-7.4.2"]
