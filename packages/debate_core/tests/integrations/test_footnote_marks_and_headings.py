"""A footnote's mark comes out of a web article, and a heading stands on its own line (v1-e09-t21).

The PM's rulings of 2026-12-28 are the rule. A mark is a number, a letter, a symbol or a label such as
"Footnote 105", and it comes out only when the page shows that it leads to a note. Everything else stays: a
number the author wrote, a power, a year, a page or figure that is a link, a citation in words, and whatever
is unclear. Every page is made up, and every sentence is written out by hand as a reader sees it. What
`v1-e09-t75` rules for powers and unmarked numbers is in `test_formulas_and_raised_numbers.py`.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Final

import pytest

from debate_core.integrations.html_extractor import TrafilaturaExtractor
from debate_core.integrations.page_blocks import PageTextPassageCheck
from debate_core.retrieval.extraction import ExtractedContent
from debate_core.retrieval.fetch_types import FetchResult
from debate_core.retrieval.passage_check import TextKind

from .test_html_extractor_set_off_text import CLOSING, OPENING, article_with, paragraphs_of

ADDRESS: Final = "https://site.example/levees"
NOTES: Final = "".join(
    f'<li id="{name}">The act of 1911 set the first of the two rates. <a href="#back-{name}">\u21a9</a></li>'
    for name in (
        "fn3",
        "fn4",
        "fn157",
        "_ftn157",
        "footnote-105",
        "ref-7",
        "ref-9",
        "tfn-a",
        "fn-star",
        "ref-CR17",
    )
)
OTHER_PLACES: Final = '<h2 id="sec3">The rate</h2><img id="fig3" src="/m.png"><a id="page_12"></a>'
START: Final = "The district may raise the rate by law."
REST: Final = "The next year it raised the rate for both of the older wards."


def content_of(block: str, notes: str = NOTES) -> ExtractedContent:
    page = (
        f'<!DOCTYPE html><html><head><title>Levees</title><link rel="canonical" href="{ADDRESS}"></head>'
        f"<body>{article_with(block)}<footer>{OTHER_PLACES}<ol>{notes}</ol></footer></body></html>"
    )
    fetched = FetchResult(
        requested_url=ADDRESS,
        final_url=ADDRESS,
        elapsed_ms=1.0,
        fetched_at=datetime(2026, 12, 28, 12, 0, tzinfo=UTC),
        body=page.encode(),
        content_type="text/html; charset=utf-8",
    )
    return TrafilaturaExtractor().extract(fetched)


def extracted(block: str) -> tuple[str, ...]:
    return content_of(block).paragraphs


TAKEN_OUT: Final = {
    # The PM's own pages.
    "a link in a raised number": (f'{START}<sup><a href="#fn157">157</a></sup> {REST}', f"{START} {REST}"),
    "a raised number in a link": (f'{START}<a href="#fn157"><sup>157</sup></a> {REST}', f"{START} {REST}"),
    "in brackets": (f'{START}<a href="#_ftn157">[157]</a> {REST}', f"{START} {REST}"),
    "a label": (f'{START}<a href="#footnote-105">Footnote 105</a> {REST}', f"{START} {REST}"),
    "a label half hidden from sight": (
        f'{START}<a href="#footnote-105"><span class="sr-only">Footnote </span><sup>105</sup></a> {REST}',
        f"{START} {REST}",
    ),
    # Where it stands.
    "in the middle of a sentence": (
        'The older levee<sup><a href="#fn3">3</a></sup> held for nine years.',
        "The older levee held for nine years.",
    ),
    "two side by side": (
        f'{START}<sup><a href="#fn3">3</a></sup><sup><a href="#fn4">4</a></sup> {REST}',
        f"{START} {REST}",
    ),
    "two with a comma between them": (
        f'{START}<sup><a href="#fn3">3</a>,<a href="#fn4">4</a></sup> {REST}',
        f"{START} {REST}",
    ),
    "two in one pair of brackets the links are inside": (
        'The older levee held for nine years [<a href="#ref-7">7</a>, <a href="#ref-9">9</a>]. It fell then.',
        "The older levee held for nine years. It fell then.",
    ),
    "after a quotation mark": (
        'They called it \u201cthe law.\u201d<sup><a href="#fn3">3</a></sup> The vote was close.',
        "They called it \u201cthe law.\u201d The vote was close.",
    ),
    "beside a power": (
        'The cost grew by 1.05<sup>8</sup><sup><a href="#fn3">3</a></sup> over that time.',
        "The cost grew by 1.05^8 over that time.",
    ),
    "with no space after it": (f'{START}<sup><a href="#fn3">3</a></sup>{REST}', f"{START} {REST}"),
    "with a space before it": (f'{START} <a href="#fn3">3</a> {REST}', f"{START} {REST}"),
    # What it is, and how the page says so.
    "a letter": ('Both wards<sup><a href="#tfn-a">a</a></sup> paid the rate.', "Both wards paid the rate."),
    "a symbol": ('Both wards<a href="#fn-star">*</a> paid the rate.', "Both wards paid the rate."),
    "named by its class, with no link": (
        f'{START}<sup class="footnote-ref">3</sup> {REST}',
        f"{START} {REST}",
    ),
    "named by its role": (f'{START}<sup role="doc-noteref">3</sup> {REST}', f"{START} {REST}"),
    # The way back from its note leads to it, at an address that reads like a note's.
    "a mark its note leads back to": (
        f'{START}<sup id="back-fn157"><a href="#fn157">157</a></sup> {REST}',
        f"{START} {REST}",
    ),
    "a numbered reference, as Springer writes its address": (
        f'{START}<sup><a href="/levees#ref-CR17">17</a></sup> {REST}',
        f"{START} {REST}",
    ),
    "a link with the page's own address": (
        f'{START}<sup><a href="/levees#ref-7">7</a></sup> {REST}',
        f"{START} {REST}",
    ),
    "in brackets after a space, in the middle of a sentence": (
        'The older levee <a href="#ref-7">[7]</a> held for nine years.',
        "The older levee held for nine years.",
    ),
    "two raised ones with a comma and a space between them": (
        'The older levee<sup><a href="#fn3">3</a></sup>, <sup><a href="#fn4">4</a></sup> held then.',
        "The older levee held then.",
    ),
    # On the line like any other number, and touching what is before it.
    "on the line after a full stop": (f'{START}<a href="#fn157">157</a> {REST}', f"{START} {REST}"),
    "on the line after a quotation mark and after a word": (
        'They paid \u201cthe rate,\u201d<a href="#fn3">3</a> and the levee<a href="#fn4">4</a> held.',
        "They paid \u201cthe rate,\u201d and the levee held.",
    ),
}


@pytest.mark.parametrize("mark", TAKEN_OUT)
def test_extract_takes_a_notes_mark_out_and_moves_no_other_character(mark: str) -> None:
    on_page, read = TAKEN_OUT[mark]
    assert extracted(f"<p>{on_page}</p>") == (*OPENING, read, *CLOSING)


STAYS: Final = {
    "a power, the page's only raised number": (
        "The cost grew by 1.05<sup>8</sup> over that time.",
        "The cost grew by 1.05^8 over that time.",
    ),
    "a number in the author's brackets": (
        "The act has a second rate [157] that no ward has paid.",
        "The act has a second rate [157] that no ward has paid.",
    ),
    "a year that is a link": (
        'The older levee held (Quell <a href="#ref-7">2020</a>, 56) for nine years.',
        "The older levee held (Quell 2020, 56) for nine years.",
    ),
    "a citation in words": (
        'The older levee held <a href="#ref-7">(Quell 2020)</a> for nine years.',
        "The older levee held (Quell 2020) for nine years.",
    ),
    "a letter that tells two works of one year apart": (
        'The older levee held (Quell 2020a,<a href="#ref-7">b</a>) for nine years.',
        "The older levee held (Quell 2020a,b) for nine years.",
    ),
    "a figure that is a link, in a class called a reference": (
        'The older levee is in Figure <a class="ltx_ref" href="#fig3">3</a> as it was.',
        "The older levee is in Figure 3 as it was.",
    ),
    "a raised number that leads to a figure, in a class called a note": (
        'The older levee<sup class="note"><a href="#fig3">3</a></sup> held for nine years.',
        "The older levee3 held for nine years.",
    ),
    "a section": (
        'The rate is set out in section <a href="#sec3">3</a> of this report.',
        "The rate is set out in section 3 of this report.",
    ),
    "a page number": (
        'The rate is at accountability, <a href="#page_12">12</a>, as the index says.',
        "The rate is at accountability, 12, as the index says.",
    ),
    # Without it the sentence says nothing.
    "a mark that is a word of its sentence": (
        'The older rate is set out in [<a href="#ref-7">7</a>], and it was never paid.',
        "The older rate is set out in [7], and it was never paid.",
    ),
    "a mark that opens its sentence": (
        'The older levee held. <a href="#ref-7">[7]</a> gives the dates of both.',
        "The older levee held. [7] gives the dates of both.",
    ),
    "a label the author sends the reader to": (
        'The older levee held; see <a href="#fn3">note 3</a> for the dates.',
        "The older levee held; see note 3 for the dates.",
    ),
    "a number after the word that names it": (
        'The older levee held, and note <a href="#fn3">3</a> gives the dates.',
        "The older levee held, and note 3 gives the dates.",
    ),
    "in brackets with other words": (
        'The older levee held [<a href="#ref-7">7</a>, see also the annex] for years.',
        "The older levee held [7, see also the annex] for years.",
    ),
    "in brackets of its own, inside others with other words": (
        'Quell ([<a href="#ref-7">7</a>], p. 169) says that the older levee held.',
        "Quell ([7], p. 169) says that the older levee held.",
    ),
    # The author's own number or word, on the line in its sentence, whether a link or a class names it.
    "a number that is a link": (
        'The flood killed <a href="#fn3">157</a> people in the ward.',
        "The flood killed 157 people in the ward.",
    ),
    "a number before the word percent": (
        'The rate rose <a href="#fn3">30</a> percent in a year.',
        "The rate rose 30 percent in a year.",
    ),
    "a number after a currency sign": (
        'It cost $<a href="#fn3">30</a> to file a claim.',
        "It cost $30 to file a claim.",
    ),
    "a number after an opening quotation mark": (
        'They called it "<a href="#fn3">30</a> years of rain" then.',
        'They called it "30 years of rain" then.',
    ),
    "a number before the word million": (
        'It drew nearly <a href="#fn4">4</a> million people to the ward.',
        "It drew nearly 4 million people to the ward.",
    ),
    "a count of citations, in a class called one": (
        'The report has <span class="citation-count">157</span> citations in all.',
        "The report has 157 citations in all.",
    ),
    "a count of notes, in a class called one": (
        'The ward printed <span class="notes-number">400</span> notes that year.',
        "The ward printed 400 notes that year.",
    ),
    "a sum, in a class called a citation": (
        'Each farm paid <span class="cite">30</span> dollars that year.',
        "Each farm paid 30 dollars that year.",
    ),
    "the word a": ('It was <a href="#tfn-a">a</a> good year for oats.', "It was a good year for oats."),
    "the word I": ('Then <a href="#fn3">I</a> paid the rate in full.', "Then I paid the rate in full."),
    "a number after an abbreviation": (
        'The levee held until Sept. <a href="#fn3">11</a> Then the U.S. <a href="#fn4">30</a> Corps came.',
        "The levee held until Sept. 11 Then the U.S. 30 Corps came.",
    ),
    "a number that opens its sentence": (
        'The older levee fell. <a href="#fn3">157</a> people lost their homes.',
        "The older levee fell. 157 people lost their homes.",
    ),
    "a number with a sign after it that opens its sentence": (
        'The older levee held. <a href="#fn3">30</a>% of Quell was dry.',
        "The older levee held. 30% of Quell was dry.",
    ),
    # The page does not show where it goes.
    "a link to another page": (
        'The older levee held.<sup><a href="https://other.example/a#fn3">3</a></sup> It fell then.',
        "The older levee held.3 It fell then.",
    ),
    # Its note stands in the sentence, and would read as the author's own words with no number before it.
    "a mark with its note's whole text beside it": (
        'The older levee held.<sup class="footnote-ref">3</sup><span class="footnote__note">The act of 1911 '
        "set the first of the rates.</span>",
        "The older levee held.3The act of 1911 set the first of the rates.",
    ),
}


@pytest.mark.parametrize("number", STAYS)
def test_extract_leaves_what_the_page_does_not_show_to_be_a_notes_mark(number: str) -> None:
    on_page, read = STAYS[number]
    content = content_of(f"<p>{on_page}</p>")
    assert content.paragraphs == (*OPENING, read, *CLOSING)
    assert content.removed_notes == ()


@pytest.mark.parametrize("between", [" ", ", "])
def test_extract_leaves_the_authors_number_that_follows_a_notes_mark(between: str) -> None:
    sentence = (
        f'In dry years<sup><a href="#fn3">3</a></sup>{between}<a href="#fn4">30</a> wards paid the rate.'
    )
    content = content_of(f"<p>{sentence}</p>")
    assert content.paragraphs[2] == f"In dry years{between}30 wards paid the rate."
    assert len(content.removed_notes) == 1


def test_extract_changes_no_character_of_a_page_with_no_notes() -> None:
    first = (
        "The rate [157] grew by 1.05<sup>8</sup> in 1911, the 2<sup>nd</sup> of its two  years.<sup>3</sup>"
    )
    second = "<b>Both wards</b> paid * for <a href='/a'>7</a> of the 9 levees (Quell 2020)."
    content = content_of(f"<p>{first}</p><h2>Who paid</h2><p>{second}</p>", notes="")
    assert content.paragraphs == (
        *OPENING,
        "The rate [157] grew by 1.05^8 in 1911, the 2nd of its two years.3",
        "Who paid",
        "Both wards paid * for 7 of the 9 levees (Quell 2020).",
        *CLOSING,
    )
    assert content.removed_notes == ()


def test_extract_leaves_the_pages_own_list_of_notes_as_it_is() -> None:
    first = 'The act of 1911 set the first of the two rates <a href="#fn-b">[2]</a>. The second came later.'
    listed = (
        f'<p id="fn-a"><a href="#fnref-a">[1]</a> {first}</p>'
        '<p id="fn-b"><a href="#fnref-b">[2]</a> The act of 1923 set the second of the two rates.</p>'
    )
    body = f'<p>{START}<a id="fnref-a" href="#fn-a">[1]</a> {REST}<a id="fnref-b" href="#fn-b">[2]</a></p>'
    assert extracted(body + listed) == (
        *OPENING,
        f"{START} {REST}",
        "[1] The act of 1911 set the first of the two rates [2]. The second came later.",
        "[2] The act of 1923 set the second of the two rates.",
        *CLOSING,
    )


def test_extract_records_what_came_out_by_kind_and_place() -> None:
    sentence = (
        'Both wards<sup><a href="#tfn-a">a</a></sup> paid the rate [<a href="#ref-7">7</a>, '
        '<a href="#ref-9">9</a>].<a href="#footnote-105">Footnote 105</a> It rose'
        '<a href="#fn-star">*</a> then.'
    )
    content = content_of(f"<p>{sentence}</p>")
    assert content.paragraphs[2] == "Both wards paid the rate. It rose then."
    places = [(note.kind.value, note.paragraph_index, note.offset) for note in content.removed_notes]
    assert places == [
        ("letter", 2, len("Both wards")),
        ("number", 2, len("Both wards paid the rate")),
        ("number", 2, len("Both wards paid the rate")),
        ("label", 2, len("Both wards paid the rate.")),
        ("symbol", 2, len("Both wards paid the rate. It rose")),
    ]


# --------------------------------------------------------------------------------------------
# The missing-text check
# --------------------------------------------------------------------------------------------


def named(on_page: str, kept: str) -> list[tuple[TextKind, str]]:
    """What the check names of a page with `on_page` in it, of a card whose text has `kept` there."""
    text = "\n\n".join((*OPENING, kept, *CLOSING))
    page = f"{article_with(f'<p>{on_page}</p>')}<footer><ol>{NOTES}</ol></footer>"
    check = PageTextPassageCheck().check(
        page.encode(), content_type="text/html", text=text, start=0, end=len(text)
    )
    assert check.uncheckable is None
    return [(one.kind, one.opening) for one in check.missing]


@pytest.mark.parametrize(
    ("on_page", "taken_out", "older"),
    [
        (*TAKEN_OUT["a link in a raised number"], f"{START}157 {REST}"),
        (*TAKEN_OUT["a label"], f"{START}Footnote 105 {REST}"),
        # Run into a word, as an older snapshot has it.
        (*TAKEN_OUT["in the middle of a sentence"], "The older levee3 held for nine years."),
        (
            *TAKEN_OUT["two in one pair of brackets the links are inside"],
            "The older levee held for nine years [7, 9]. It fell then.",
        ),
    ],
)
def test_the_check_of_an_extract_names_no_notes_mark_whether_it_is_in_the_text_or_out(
    on_page: str, taken_out: str, older: str
) -> None:
    assert named(on_page, taken_out) == []
    assert named(on_page, older) == []


def test_the_check_of_an_extract_names_the_authors_number_that_is_a_link() -> None:
    on_page, read = STAYS["a number that is a link"]
    assert named(on_page, read) == []
    assert named(on_page, read.replace("157 ", "")) == [(TextKind.WORDS, "157")]


MANY_MARKS: Final = (
    "The wards grew oats{}, rye and fruit{}, hay and straw{}, corn and beans{}, peas and oil{}, "
    "and sold it all in town."
)


def test_the_check_of_an_extract_finds_the_few_words_between_two_notes_marks() -> None:
    names = ("fn3", "fn4", "ref-7", "ref-9", "fn157")
    numbers = [name[-1] for name in names]
    links = [f'<sup><a href="#{name}">{name[-1]}</a></sup>' for name in names]
    on_page = MANY_MARKS.format(*links)
    assert named(on_page, MANY_MARKS.format(*numbers)) == []
    assert named(on_page, MANY_MARKS.format("", "", "", "", "")) == []
    lost = MANY_MARKS.replace("hay and ", "").format(*numbers)
    assert named(on_page, lost) == [(TextKind.WORDS, "hay and")]


def test_the_check_of_an_extract_still_names_a_word_lost_beside_a_notes_mark() -> None:
    on_page, _ = TAKEN_OUT["in the middle of a sentence"]
    assert named(on_page, "The older held for nine years.") == [(TextKind.WORDS, "levee")]


# --------------------------------------------------------------------------------------------
# Headings
# --------------------------------------------------------------------------------------------

HEADING: Final = "What the data say"
SENTENCE: Final = (
    "The committee read the figures twice, and it found that the rate had not moved in nine years."
)

HEADED: Final = {
    "bold, then a line break": f"<strong>{HEADING}</strong><br>{SENTENCE}",
    "with the break inside the bold": f"<b>{HEADING}<br></b>{SENTENCE}",
    "bold by its style, in two parts": (
        f'<span style="font-weight: 700">What the</span> <b>data say</b><br><br>{SENTENCE}'
    ),
    "with a note's mark": f'<strong>{HEADING}<sup><a href="#fn3">3</a></sup></strong><br>{SENTENCE}',
    "before a sentence with a note's mark after it": (
        f'<strong>{HEADING}</strong><br>{SENTENCE}<sup><a href="#fn3">3</a></sup>'
    ),
}


@pytest.mark.parametrize("headed", HEADED)
def test_extract_puts_a_bold_heading_on_its_own_line(headed: str) -> None:
    assert extracted(f"<p>{HEADED[headed]}</p>") == (*OPENING, HEADING, SENTENCE, *CLOSING)


def test_extract_puts_a_heading_between_two_sentences_of_one_paragraph_on_its_own_line() -> None:
    mark = '<sup><a href="#fn3">3</a></sup>'
    block = f"<p>{REST}{mark}<br><br><strong>{HEADING}</strong><br>{SENTENCE}</p>"
    assert extracted(block) == (*OPENING, REST, HEADING, SENTENCE, *CLOSING)


NO_HEADING: Final = {
    "a line that is bold in part": f"<strong>What</strong> the data say<br>{SENTENCE}",
    "a bold sentence": f"<strong>The rate did not move.</strong><br>{SENTENCE}",
    "bold words with no line break": f"<strong>{HEADING}</strong> {SENTENCE}",
    "a bold line before no sentence": "<strong>The River District</strong><br>12 Mill Lane, Ellis",
    "a bold line before a bold one": f"<strong>{HEADING}<br>{SENTENCE}</strong>",
    "a bold line inside a sentence": f"They wrote that<br><strong>{HEADING}</strong><br>{SENTENCE}",
}


@pytest.mark.parametrize("line", NO_HEADING)
def test_extract_leaves_a_line_that_may_be_no_heading(line: str) -> None:
    on_page = NO_HEADING[line]
    read = " ".join(on_page.replace("<br>", " ").replace("<strong>", "").replace("</strong>", "").split())
    before = paragraphs_of(OPENING[0])
    assert read in extracted(f"{before}<p>{on_page}</p>")
