"""Marks of notes that lead nowhere on the page come out too (v1-e09-t21, the PM's rulings of 2026-12-29).

Two kinds. A raised number with no link comes out only where the page's raised numbers rise in order from 1
and the page ends in a numbered list that has a note for each: if either fails, all of them stay. A link to a
note the page does not have comes out only when it is raised or in brackets and its address names a note.
Every page is made up, and every sentence is written out by hand as a reader sees it.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

import pytest

from debate_core.integrations.html_extractor import TrafilaturaExtractor
from debate_core.integrations.page_blocks import PageTextPassageCheck
from debate_core.integrations.page_markup import parse_page
from debate_core.integrations.page_notes import whole_notes_in_sentences
from debate_core.retrieval.extraction import ExtractedContent
from debate_core.retrieval.fetch_types import FetchResult
from debate_core.retrieval.passage_check import TextKind

from .test_html_extractor_set_off_text import CLOSING, OPENING, article_with

ADDRESS: Final = "https://site.example/book/levees.html"
ACTS: Final = ("The act of 1911.", "The act of 1923.", "The act of 1931.", "The act of 1940.")


def page_with(block: str, end: str) -> bytes:
    return (
        f"<!DOCTYPE html><html><head><title>Levees</title></head><body>{article_with(block)}"
        f"<footer>{end}</footer></body></html>"
    ).encode()


def content_of(block: str, end: str = "") -> ExtractedContent:
    fetched = FetchResult(
        requested_url=ADDRESS,
        final_url=ADDRESS,
        elapsed_ms=1.0,
        fetched_at=datetime(2027, 1, 1, 12, 0, tzinfo=UTC),
        body=page_with(block, end),
        content_type="text/html; charset=utf-8",
    )
    return TrafilaturaExtractor().extract(fetched)


def listed(count: int) -> str:
    return "<ol>" + "".join(f"<li>{act}</li>" for act in ACTS[:count]) + "</ol>"


NOTES: Final = f"<h2>Notes</h2>{listed(3)}"
ON_PAGE: Final = (
    "The ward raised the rate by law.<sup>1</sup> It fell in the dry years<sup>2</sup> and rose "
    "again.<sup>3</sup> Then it held."
)
READ: Final = "The ward raised the rate by law. It fell in the dry years and rose again. Then it held."
AS_IT_WAS: Final = (
    "The ward raised the rate by law.1 It fell in the dry years2 and rose again.3 Then it held."
)

# --------------------------------------------------------------------------------------------
# Raised numbers with no link
# --------------------------------------------------------------------------------------------

LISTS_OF_NOTES: Final = {
    "a list under a heading": NOTES,
    "a list the page calls its footnotes": f'<div class="footnotes">{listed(3)}</div>',
    "a list with a note more": f"<h2>Endnotes</h2>{listed(4)}",
    "paragraphs that open with a raised number": "<p>Notes:</p>"
    + "".join(f"<p><sup>{number}</sup> {act}</p>" for number, act in enumerate(ACTS[:3], start=1)),
    "paragraphs that open with a number in brackets, the first beside the heading": (
        f"<p><strong>Citations</strong><br>[1] {ACTS[0]}</p><p>[2] {ACTS[1]}</p><p>[3] {ACTS[2]}</p>"
    ),
}


@pytest.mark.parametrize("notes", LISTS_OF_NOTES)
def test_extract_takes_out_raised_numbers_that_count_up_to_a_list_of_notes(notes: str) -> None:
    content = content_of(f"<p>{ON_PAGE}</p>", LISTS_OF_NOTES[notes])
    assert content.paragraphs == (*OPENING, READ, *CLOSING)
    places = [(note.kind.value, note.paragraph_index, note.offset) for note in content.removed_notes]
    assert places == [
        ("number", 2, len("The ward raised the rate by law.")),
        ("number", 2, len("The ward raised the rate by law. It fell in the dry years")),
        ("number", 2, len("The ward raised the rate by law. It fell in the dry years and rose again.")),
    ]


NO_LIST_OF_NOTES: Final = {
    "no list": "",
    "too few entries": f"<h2>Notes</h2>{listed(2)}",
    "an entry with no words": f"<h2>Notes</h2><ol><li>{ACTS[0]}</li><li></li><li>{ACTS[2]}</li></ol>",
    "a list that begins at 2": f"<h2>Notes</h2>{listed(4)}".replace("<ol>", '<ol start="2">'),
    "a numbered list that is the article's own": f"<h2>What the ward did</h2>{listed(3)}",
    "a numbered list that nothing calls notes": listed(3),
    "a list of notes with no numbers": f"<h2>Notes</h2>{listed(3).replace('ol>', 'ul>')}",
    "a raised number after the list": f"{NOTES}<p>The ward paid.<sup>4</sup></p>",
}


@pytest.mark.parametrize("end", NO_LIST_OF_NOTES)
def test_extract_leaves_raised_numbers_on_a_page_with_no_note_for_each(end: str) -> None:
    content = content_of(f"<p>{ON_PAGE}</p>", NO_LIST_OF_NOTES[end])
    assert content.paragraphs == (*OPENING, AS_IT_WAS, *CLOSING)
    assert content.removed_notes == ()


def test_extract_leaves_raised_numbers_whose_list_of_notes_stands_before_them() -> None:
    content = content_of(f"{NOTES}<p>{ON_PAGE}</p>")
    assert AS_IT_WAS in content.paragraphs
    assert content.removed_notes == ()


OUT_OF_ORDER: Final = {
    "a number is skipped": ("by law.<sup>1</sup> It fell<sup>3</sup> again", "by law.1 It fell3 again"),
    "the first is 2": ("by law.<sup>2</sup> It fell<sup>3</sup> again", "by law.2 It fell3 again"),
    "two change places": (
        "by law.<sup>2</sup> It fell<sup>1</sup> again.<sup>3</sup> So",
        "by law.2 It fell1 again.3 So",
    ),
    # The second 1 may as well be a power or a unit the rules do not know.
    "a note is used twice": (
        "by law.<sup>1</sup> It fell<sup>2</sup> again.<sup>1</sup> So",
        "by law.1 It fell2 again.1 So",
    ),
    # It is a power by all that stands before it, though the count has a place for it.
    "a power stands where a number is skipped": (
        "by law.<sup>1</sup> It fell to (9+1)<sup>2</sup> bags.<sup>3</sup> So",
        "by law.1 It fell to (9+1)2 bags.3 So",
    ),
    "a link goes past a number": (
        'by law.<sup>1</sup> It fell<sup><a href="#sec3">3</a></sup> again',
        "by law.1 It fell3 again",
    ),
}


@pytest.mark.parametrize("order", OUT_OF_ORDER)
def test_extract_leaves_every_raised_number_of_a_page_where_they_do_not_rise_in_order(order: str) -> None:
    on_page, kept = OUT_OF_ORDER[order]
    content = content_of(f"<p>The ward raised it {on_page} in the dry years.</p>", NOTES)
    assert content.paragraphs == (*OPENING, f"The ward raised it {kept} in the dry years.", *CLOSING)
    assert content.removed_notes == ()


BESIDE_NOTES: Final = {
    "a power of ten": ("It cost 10<sup>6</sup> bags.", "It cost 10^6 bags."),
    "a power of ten that is the next number": ("It cost 10<sup>2</sup> bags.", "It cost 10^2 bags."),
    "a power after a symbol": ("It is \u03c3<sup>2</sup> wide.", "It is \u03c3^2 wide."),
    "a power after a letter": ("It is r<sup>2</sup> wide.", "It is r2 wide."),
    "a power after letters": ("It is E = mc<sup>2</sup> then.", "It is E = mc2 then."),
    "square metres": ("It is 90 m<sup>2</sup> wide.", "It is 90 m2 wide."),
    "square kilometres": ("It is 90 km<sup>2</sup> wide.", "It is 90 km2 wide."),
    "a rate for each square mile": ("It is 9 tons/mi<sup>2</sup> then.", "It is 9 tons/mi2 then."),
    "a power in a formula of words": (
        'It is <span role="math">cost<sup>2</sup></span> then.',
        "It is cost^2 then.",
    ),
    "an ordinal": ("It is the 2<sup>nd</sup> levee.", "It is the 2nd levee."),
    "a letter": ("It is a levee<sup>a</sup> then.", "It is a leveea then."),
}


@pytest.mark.parametrize("raised", BESIDE_NOTES)
def test_extract_leaves_what_is_no_note_on_a_page_whose_notes_come_out(raised: str) -> None:
    on_page, read = BESIDE_NOTES[raised]
    first, rest = ON_PAGE.split(" It fell")
    first_read, rest_read = READ.split(" It fell")
    content = content_of(f"<p>{first} {on_page} It fell{rest}</p>", NOTES)
    assert content.paragraphs == (*OPENING, f"{first_read} {read} It fell{rest_read}", *CLOSING)
    assert len(content.removed_notes) == 3


ON_THE_COUNT: Final = {
    "two in one mark": ("by law.<sup>1,2</sup> It fell.<sup>3</sup> So", "by law. It fell. So", 3),
    "three in one mark": ("by law.<sup>1\u20133</sup> So", "by law. So", 2),
    "after a year, where it may be a power": (
        "by law.<sup>1</sup> It fell in 1911<sup>2</sup> and rose.<sup>3</sup> So",
        "by law. It fell in 1911 and rose. So",
        3,
    ),
    "among marks that are links": (
        'by law.<sup><a href="#n1" id="m1">1</a></sup> It fell<sup>2</sup> and rose.<sup>3</sup> So',
        "by law. It fell and rose. So",
        3,
    ),
    "the word that names one": (
        "by law.<sup>1</sup> It fell, as note <sup>2</sup> says.<sup>3</sup> So",
        "by law. It fell, as note 2 says. So",
        2,
    ),
}


@pytest.mark.parametrize("mark", ON_THE_COUNT)
def test_extract_counts_every_mark_of_a_note_on_the_page(mark: str) -> None:
    on_page, read, removed = ON_THE_COUNT[mark]
    notes = NOTES.replace("<li>", '<li id="n1">', 1)
    content = content_of(f"<p>The ward raised it {on_page} it held.</p>", notes)
    assert content.paragraphs == (*OPENING, f"The ward raised it {read} it held.", *CLOSING)
    assert len(content.removed_notes) == removed


def test_extract_leaves_the_numbers_that_open_the_notes_themselves() -> None:
    notes = tuple(f"{number} {act}" for number, act in enumerate(ACTS[:3], start=1))
    raised = "".join(f"<p><sup>{note[0]}</sup>{note[1:]}</p>" for note in notes)
    main = f"<p>{ON_PAGE}</p>" + "".join(f"<p>{text}</p>" for text in CLOSING)
    content = content_of(f"{main}<h2>Notes</h2>{raised}")
    assert content.paragraphs[: 7 + len(notes)] == (*OPENING, READ, *CLOSING, "Notes", *notes, CLOSING[0])


# --------------------------------------------------------------------------------------------
# A link to a note the page does not have
# --------------------------------------------------------------------------------------------

LEADS_TO_A_NOTE: Final = {
    "raised": ('The levee held.<sup><a href="#fn88">88</a></sup> It fell then.', 1),
    "in brackets": ('The levee held.<a href="#_ftn88">[88]</a> It fell then.', 1),
    "in brackets the link is inside": ('The levee held.[<a href="#ref-88">88</a>] It fell then.', 1),
    "on the book's own page of notes": (
        'The levee held.<sup>[<a href="notes.html#note-4">4</a>]</sup> It fell then.',
        1,
    ),
    "beside one the page has": (
        'The levee held [<a href="#ref-1">1</a>, <a href="#ref-88">88</a>]. It fell then.',
        2,
    ),
}


@pytest.mark.parametrize("mark", LEADS_TO_A_NOTE)
def test_extract_takes_out_a_mark_whose_address_names_a_note_the_page_does_not_have(mark: str) -> None:
    on_page, removed = LEADS_TO_A_NOTE[mark]
    content = content_of(f"<p>{on_page}</p>", '<ol><li id="ref-1">The act of 1911.</li></ol>')
    assert content.paragraphs == (*OPENING, "The levee held. It fell then.", *CLOSING)
    assert len(content.removed_notes) == removed


def test_extract_takes_out_marks_that_count_up_through_the_notes_of_one_other_address() -> None:
    """A page that is an article's second home links each of its notes to the first."""
    first = "https://older.example/levees"
    marks = [f'<a href="{first}#_ftn{number}">[{number}]</a>' for number in (1, 2, 3)]
    named = f'<a href="{first}#_ftn9">The note on 1911</a>'
    on_page = "The levee held.{} It fell{} then.{} {} is long."
    content = content_of(f"<p>{on_page.format(*marks, named)}</p>")
    assert content.paragraphs == (
        *OPENING,
        "The levee held. It fell then. The note on 1911 is long.",
        *CLOSING,
    )
    assert len(content.removed_notes) == 3


STAYS: Final = {
    "a plain number": ('The levee held.<a href="#fn88">88</a> It fell.', "The levee held.88 It fell."),
    "a label": (
        'The levee held.<a href="#fn88">Footnote 88</a> It fell.',
        "The levee held.Footnote 88 It fell.",
    ),
    **{
        f"one that leads to {what}": (
            f'The levee held.<sup><a href="{address}">3</a></sup> It fell.',
            "The levee held.3 It fell.",
        )
        for what, address in {
            "a figure": "#fig3",
            "a table": "#tab3",
            "a section": "#sec3",
            "a page": "#page_3",
            "another article": "/book/the-flood.html#fn3",
            "another site's article": "https://other.example/flood#fn3",
            "another site's notes": "https://other.example/notes.html#note-3",
        }.items()
    },
    "one the sentence speaks of": (
        'The levee held, as set out in <a href="#ref-88">[88]</a> by Quell.',
        "The levee held, as set out in [88] by Quell.",
    ),
    "the first note of another article": (
        'The levee held.<sup><a href="/flood#fn1">1</a></sup> It fell.',
        "The levee held.1 It fell.",
    ),
    "a few that do not count up from 1": (
        'It held.<sup><a href="/flood#fn2">2</a></sup> It fell.<sup><a href="/flood#fn3">3</a></sup> '
        'It rose.<sup><a href="/flood#fn4">4</a></sup> So',
        "It held.2 It fell.3 It rose.4 So",
    ),
}


@pytest.mark.parametrize("mark", STAYS)
def test_extract_leaves_a_mark_whose_address_does_not_show_a_note_of_this_article(mark: str) -> None:
    on_page, read = STAYS[mark]
    content = content_of(f"<p>{on_page}</p>")
    assert content.paragraphs == (*OPENING, read, *CLOSING)
    assert content.removed_notes == ()


# --------------------------------------------------------------------------------------------
# The missing-text check
# --------------------------------------------------------------------------------------------


def named(block: str, end: str, kept: str) -> list[tuple[TextKind, str]]:
    text = "\n\n".join((*OPENING, kept, *CLOSING))
    check = PageTextPassageCheck().check(
        page_with(block, end), content_type="text/html", text=text, start=0, end=len(text)
    )
    assert check.uncheckable is None
    return [(one.kind, one.opening) for one in check.missing]


def test_the_check_of_an_extract_names_neither_kind_of_mark_in_the_text_or_out_of_it() -> None:
    missing = 'The levee held.<sup><a href="#fn88">88</a></sup> It fell then.'
    after_a_year = ON_PAGE.replace("dry years", "dry 1911")
    for on_page, end, read, older in (
        (ON_PAGE, NOTES, READ, AS_IT_WAS),
        (after_a_year, NOTES, READ.replace("dry years", "dry 1911"), AS_IT_WAS.replace("years2", "19112")),
        (missing, "", "The levee held. It fell then.", "The levee held.88 It fell then."),
    ):
        assert named(f"<p>{on_page}</p>", end, read) == []
        assert named(f"<p>{on_page}</p>", end, older) == []


def test_the_check_of_an_extract_still_names_a_word_lost_beside_a_mark_with_no_link() -> None:
    lacking = READ.replace("dry ", "")
    assert named(f"<p>{ON_PAGE}</p>", NOTES, lacking) == [(TextKind.WORDS, "dry")]


# --------------------------------------------------------------------------------------------
# A note's whole text in a sentence
# --------------------------------------------------------------------------------------------

WHOLE: Final = "The act of 1931 set the second of the two rates."
WHOLE_NOTES: Final[dict[str, tuple[str, list[str]]]] = {
    "straight after its number": (
        f'It held<sup class="footnote-ref">1</sup><span class="footnote-note">{WHOLE}</span> for years.',
        [WHOLE],
    ),
    "around its number, in two wrappers": (
        f'It held<span class="ltx_note"><sup>1</sup><span class="ltx_note_outer"><span class="ltx_note">'
        f"<sup>1</sup>{WHOLE}</span></span></span> for years.",
        [f"11{WHOLE}"],
    ),
    "a hidden label that is long only in the page's source": (
        'It held<sup class="footnote"><a href="#fn1"><span>Footnote\n                    </span>1</a></sup>.',
        [],
    ),
    "a note at the foot of the page": (f'<span class="footnote"><sup>1</sup>{WHOLE}</span>', []),
}


@pytest.mark.parametrize("place", WHOLE_NOTES)
def test_a_notes_whole_text_is_found_once_and_only_inside_a_sentence(place: str) -> None:
    line, notes = WHOLE_NOTES[place]
    assert whole_notes_in_sentences(parse_page(f"<html><body><p>{line}</p></body></html>")) == notes


@pytest.mark.parametrize(
    "said",
    [
        "The ward used <sup>1</sup>/2 of the water.",
        "The ward used <sup>1</sup>&frasl;2 of the water and <sup>2</sup>&frasl;3 of the land.",
        "The ward ran <sup>1</sup>H and <sup>2</sup>H tests on the water.",
    ],
)
def test_a_raised_number_that_belongs_to_what_follows_it_stays(said: str) -> None:
    read = said.replace("<sup>", "").replace("</sup>", "").replace("&frasl;", "\u2044")
    assert read in content_of(f"<p>{said}</p>", NOTES).text
