"""The check that does not trust the extractor: what a passage goes past on its page (v1-e09-t44).

Each snapshot text is written out by hand, as an extractor that dropped the block would have left it, so
no test here runs the extractor. The pages are `test_html_extractor_set_off_text.py`'s.
"""

from __future__ import annotations

from typing import Final

import pytest
from tests.fixtures.extraction.expected_output import sample_bytes

from debate_core.integrations.page_blocks import PageTextPassageCheck, put_back
from debate_core.integrations.page_markup import parse_page
from debate_core.retrieval.passage_check import (
    MissingCount,
    PassageCheck,
    PassageCounts,
    TextKind,
    Uncheckable,
)

from .test_html_extractor_set_off_text import (
    CLOSING,
    COPIED,
    DOUBLES,
    DRAWN_BOX,
    LEFT_OUT,
    NAMED_ONLY,
    OPENING,
    STORY,
    TABLE_ROWS,
    TABLES,
    answers,
    article_with,
    pages_with_two,
)

KEPT_TEXT: Final = "\n\n".join((*OPENING, *CLOSING))


def checked(page: str, passage: str = KEPT_TEXT, text: str = KEPT_TEXT) -> PassageCheck:
    start = text.index(passage)
    return PageTextPassageCheck().check(
        page.encode(),
        content_type="text/html; charset=utf-8",
        text=text,
        start=start,
        end=start + len(passage),
    )


def named(check: PassageCheck) -> list[tuple[TextKind, int]]:
    assert check.uncheckable is None
    return [(stretch.kind, stretch.characters) for stretch in check.missing]


def test_a_passage_that_goes_past_a_boxed_story_names_every_piece_of_it() -> None:
    check = checked(DRAWN_BOX)
    pieces = ("Story: The Night of the Flood", *STORY)
    assert named(check) == [(TextKind.BOX, len(piece)) for piece in pieces]
    assert [stretch.opening for stretch in check.missing][0] == "Story: The Night of the Flood"
    # The words are for a person's screen: not for a log, and not for a record, which has the counts.
    assert "Flood" not in repr(check)
    assert check.counted() == PassageCounts((MissingCount(TextKind.BOX, 3, sum(map(len, pieces))),))


def test_text_outside_the_passage_is_not_named() -> None:
    assert named(checked(DRAWN_BOX, passage="\n\n".join(OPENING))) == []
    assert named(checked(DRAWN_BOX, passage="\n\n".join(CLOSING))) == []


@pytest.mark.parametrize("kind", LEFT_OUT)
def test_what_is_not_the_article_is_never_named(kind: str) -> None:
    assert named(checked(article_with(LEFT_OUT[kind]))) == []


@pytest.mark.parametrize("kind", NAMED_ONLY)
def test_what_the_extractor_would_not_decide_is_named_for_a_person_to(kind: str) -> None:
    page, called, pieces = NAMED_ONLY[kind]
    assert named(checked(page)) == [(called, piece) for piece in pieces]


def test_a_stretch_too_long_to_compare_is_not_put_in_and_its_passage_is_not_checked() -> None:
    items = answers(3000)
    page = article_with("<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>")
    whole = "\n\n".join((*OPENING, *items, *CLOSING))
    assert named(checked(page, passage=whole, text=whole)) == []
    # Without the list's first and last items, the 2,998 between them line up many ways.
    kept = (*OPENING, *items[1:-1], *CLOSING)
    assert put_back(parse_page(page), kept) == kept
    text = "\n\n".join(kept)
    into_the_list = "\n\n".join(kept[: len(OPENING) + 2])
    not_checked = PassageCheck(uncheckable=Uncheckable.PAGE_DOES_NOT_MATCH)
    assert checked(page, passage=into_the_list, text=text) == not_checked
    assert named(checked(page, passage="\n\n".join(OPENING), text=text)) == []


@pytest.mark.parametrize("between", DOUBLES)
def test_a_heading_not_put_in_beside_its_like_is_named(between: str) -> None:
    block, put_in = DOUBLES[between]
    text = "\n\n".join((*OPENING, *put_in, "Costs", *CLOSING))
    assert named(checked(article_with(block), passage=text, text=text)) == [(TextKind.HEADING, len("Costs"))]


@pytest.mark.parametrize("kind", COPIED)
def test_the_second_copy_of_a_box_is_not_named(kind: str) -> None:
    pieces = COPIED[kind][1]
    for page in pages_with_two(kind):
        text = "\n\n".join((*OPENING, *pieces, *CLOSING))
        assert named(checked(page, passage=text, text=text)) == []
        # With neither copy in the text it is missing once.
        assert [characters for _, characters in named(checked(page))] == [len(piece) for piece in pieces]


def test_a_row_two_tables_share_is_named_where_the_text_has_the_first_table_only() -> None:
    text = "\n\n".join((*OPENING, *TABLE_ROWS[0], *CLOSING))
    assert named(checked(article_with("".join(TABLES)), passage=text, text=text)) == [
        (TextKind.TABLE, len(row)) for row in TABLE_ROWS[1]
    ]


def test_a_second_copy_is_named_when_the_passage_goes_past_it_alone() -> None:
    _, apart = pages_with_two("a sidebar")
    pieces = COPIED["a sidebar"][1]
    assert [size for _, size in named(checked(apart, passage="\n\n".join(CLOSING)))] == [
        len(p) for p in pieces
    ]


def test_a_box_that_opens_as_the_next_paragraph_does_takes_no_word_from_it() -> None:
    talk = "The vote came after six hours of talk, most of it about who had known what."
    assert named(checked(article_with(f"<aside><p>{talk}</p></aside>"))) == [(TextKind.BOX, len(talk))]


def test_one_word_missing_inside_a_kept_paragraph_is_named() -> None:
    text = KEPT_TEXT.replace("have never flooded", "have flooded")
    check = checked(article_with(""), passage=text, text=text)
    assert [(stretch.kind, stretch.opening) for stretch in check.missing] == [(TextKind.WORDS, "never")]


@pytest.mark.parametrize(
    ("raw", "content_type", "reason"),
    [
        (
            f"<body><p>{OPENING[0]}</p><p>Another page, about something else.</p></body>".encode(),
            "text/html",
            Uncheckable.PAGE_DOES_NOT_MATCH,
        ),
        (
            b"<html><body><p>\xff\xfe\xff</p></body></html>",
            "text/html; charset=utf-8",
            Uncheckable.PAGE_UNREADABLE,
        ),
        (sample_bytes("journal-article.pdf"), "application/pdf", Uncheckable.NOT_A_WEB_PAGE),
        (KEPT_TEXT.encode(), "text/plain", Uncheckable.NOT_A_WEB_PAGE),
    ],
    ids=["a page with one of its paragraphs", "undecodable", "a PDF", "pasted text"],
)
def test_a_passage_that_cannot_be_compared_says_so(
    raw: bytes, content_type: str, reason: Uncheckable
) -> None:
    check = PageTextPassageCheck().check(
        raw, content_type=content_type, text=KEPT_TEXT, start=0, end=len(KEPT_TEXT)
    )
    assert check == PassageCheck(uncheckable=reason)


def test_an_article_a_script_unhides_is_read_and_a_small_hidden_part_is_not() -> None:
    long = "".join(f"<p>{text} Part {number}.</p>" for number in range(9) for text in (*OPENING, *CLOSING))
    text = long.replace("<p>", "").replace("</p>", "\n\n").strip()
    page = f"<body><div hidden>{long}</div><div hidden><p>{STORY[0]}</p></div></body>"
    assert named(checked(page, passage=text, text=text)) == []
