"""Set-off text on made-up pages: what the coach counts as the article is put back in its place (v1-e09-t44).

Charlie's answers of 2026-12-25 are the rule. Kept: a boxed story, a sidebar between the article's
paragraphs, an epigraph, a pull quote that says something new, a table row by row, a section heading, a
social media post shown in the article. Left out: a pull quote that repeats the article, a footnote, a
caption, and anything that is not the article (ads, sign-up forms, related links, navigation, bylines).
What could be either is not put in, and the check names it: `test_passage_check_extract.py`.

Each page is the article's own paragraphs with one block set among them, and the expected paragraphs are
written out whole by hand, so a block in the wrong place, a changed paragraph and a repeated one all fail.
"""

from __future__ import annotations

import random
import time
from datetime import UTC, datetime
from typing import Final

import pytest
from coverage import Coverage

from debate_core.integrations.html_extractor import TrafilaturaExtractor
from debate_core.integrations.page_blocks import PageTextPassageCheck, put_back
from debate_core.integrations.page_markup import parse_page
from debate_core.retrieval.fetch_types import FetchResult
from debate_core.retrieval.passage_check import TextKind

OPENING: Final = (
    "The river district voted on Tuesday to rebuild its two oldest levees, after a study found that both "
    "would fail in a flood no larger than the one the town saw nine years ago.",
    "Engineers had asked for the work since the spring, and the council put it off twice while it looked "
    "for a way to pay for the larger of the two projects without raising the water rate.",
)
CLOSING: Final = (
    "The vote was five to two, with both members from the hill wards opposed on the ground that their "
    "streets have never flooded and their residents would pay a third of the cost.",
    "Work on the north levee is expected to begin in March, once the state has reviewed the plans and the "
    "district has bought the last three parcels it needs along the bank.",
)


def paragraphs_of(*texts: str) -> str:
    return "".join(f"<p>{text}</p>" for text in texts)


def extracted(body: str) -> tuple[str, ...]:
    page = f"<!DOCTYPE html><html><head><title>Levees</title></head><body>{body}</body></html>"
    fetched = FetchResult(
        requested_url="https://site.example/levees",
        final_url="https://site.example/levees",
        elapsed_ms=1.0,
        fetched_at=datetime(2026, 12, 25, 12, 0, tzinfo=UTC),
        body=page.encode(),
        content_type="text/html; charset=utf-8",
    )
    return TrafilaturaExtractor().extract(fetched).paragraphs


def article_with(block: str) -> str:
    opening, closing = paragraphs_of(*OPENING), paragraphs_of(*CLOSING)
    return f"<main><article><h1>Levees</h1>{opening}{block}{closing}</article></main>"


STORY: Final = (
    "The water came over the wall at four in the morning, and by the time the siren sounded the lower "
    "streets were already under three feet of it.",
    "Nobody on Mill Lane was hurt, but eleven families never moved back.",
)

# The shape ar5iv gives a paper's text box: foreignObjects drawn inside an SVG picture, their paragraphs
# spans, and the box last in its own section, so the article's next paragraph is in the section after.
DRAWN_BOX: Final = (
    "<main><article><h1>Levees</h1>"
    f'<section class="ltx_paragraph"><div class="ltx_para">{paragraphs_of(*OPENING)}</div>'
    '<div class="ltx_para ltx_noindent"><span class="ltx_inline-block"><svg class="ltx_picture">'
    '<g><path d="M0 0"></path></g><g><foreignobject><span class="ltx_inline-block ltx_minipage">'
    '<span class="ltx_p"><span class="ltx_text">Story: The Night of the Flood</span></span>'
    "</span></foreignobject></g><g><foreignobject>"
    '<span class="ltx_inline-logical-block ltx_minipage">'
    f'<span class="ltx_para"><span class="ltx_p"><em>{STORY[0]}</em></span></span>'
    f'<span class="ltx_para"><span class="ltx_p">{STORY[1]}</span></span>'
    "</span></foreignobject></g></svg></span></div></section>"
    f'<section class="ltx_paragraph"><div class="ltx_para">{paragraphs_of(*CLOSING)}</div></section>'
    "</article></main>"
)

KEPT: Final = {
    "a boxed story drawn in a picture": (DRAWN_BOX, ("Story: The Night of the Flood", *STORY)),
    "a sidebar": (
        article_with(
            f'<aside class="sidebar"><h3>The night of the flood</h3>{paragraphs_of(*STORY)}</aside>'
        ),
        ("The night of the flood", *STORY),
    ),
    # The one "Costs" the library kept is the section's. The sidebar's own story stands between the two.
    "a sidebar with the next section's heading": (
        article_with(f"<aside><h3>Costs</h3>{paragraphs_of(*STORY)}</aside><h2>Costs</h2>"),
        ("Costs", *STORY, "Costs"),
    ),
    "a table with the next section's heading": (
        article_with(
            "<table><tr><th>Costs</th></tr><tr><td>North</td><td>$4.2 million</td></tr>"
            "<tr><td>South</td><td>$9.6 million</td></tr><tr><td>Follow-up</td><td>2 years</td></tr></table>"
            "<h2>Costs</h2>"
        ),
        ("Costs", "North $4.2 million", "South $9.6 million", "Follow-up 2 years", "Costs"),
    ),
    "sentences that open like a button": (
        article_with(
            "<aside><p>Expanded coverage would save forty-five thousand lives a year, according to the "
            "study.</p></aside><blockquote class='pullquote'>Following the strike, the ministry admitted "
            "that no person had looked at the target list.</blockquote><table><tr><td>Loading docks on the "
            "river were hit first, and the grain in them burned for nine days.</td></tr></table>"
        ),
        (
            "Expanded coverage would save forty-five thousand lives a year, according to the study.",
            "Following the strike, the ministry admitted that no person had looked at the target list.",
            "Loading docks on the river were hit first, and the grain in them burned for nine days.",
        ),
    ),
    "an epigraph": (
        article_with(
            "<figure><p>\u201cA river is a promise that the hills keep to the sea.\u201d</p>"
            "<p>\u2014 Ada Quill, Notes on Water</p></figure>"
        ),
        (
            "\u201cA river is a promise that the hills keep to the sea.\u201d",
            "\u2014 Ada Quill, Notes on Water",
        ),
    ),
    "a pull quote that says something new": (
        article_with(
            '<aside class="pullquote"><blockquote>You give a river room or it takes it, and today nobody '
            "here will say so out loud.</blockquote></aside>"
        ),
        ("You give a river room or it takes it, and today nobody here will say so out loud.",),
    ),
    "a table, row by row": (
        article_with(
            "<table><thead><tr><th>Levee</th><th>Built</th><th>Cost to rebuild</th></tr></thead>"
            "<tbody><tr><td>North</td><td>1931</td><td>$4.2 million</td></tr>"
            "<tr><td>South</td><td>1938</td><td>$9.6 million</td></tr></tbody></table>"
        ),
        ("Levee Built Cost to rebuild", "North 1931 $4.2 million", "South 1938 $9.6 million"),
    ),
    "a section heading, over a photo": (
        article_with(
            "<header><h2>Who pays for the work</h2></header>"
            "<figure><img src='bank.jpg'><figcaption>The bank at Mill Lane.</figcaption></figure>"
        ),
        ("Who pays for the work",),
    ),
    "a social media post": (
        article_with(
            '<div class="embed"><blockquote class="twitter-tweet"><p>The council just voted. Five to two. '
            "Both levees get rebuilt, and the hill wards are furious.</p>"
            "&mdash; Rosa Lind (@rosalind) <a href='https://x.example/1'>December 2, 2026</a>"
            "</blockquote></div>"
        ),
        (
            "The council just voted. Five to two. Both levees get rebuilt, and the hill wards are furious.",
            "\u2014 Rosa Lind (@rosalind) December 2, 2026",
        ),
    ),
    "the lead of a list item that holds a list": (
        article_with(
            "<ul><li><strong>The north levee needs three things before March.</strong>"
            "<ul><li>State review of the plans</li><li>Three parcels along the bank</li></ul></li></ul>"
        ),
        (
            "The north levee needs three things before March.",
            "State review of the plans",
            "Three parcels along the bank",
        ),
    ),
}

LEFT_OUT: Final = {
    "a pull quote that repeats the article, a word changed": (
        '<aside class="pullquote"><blockquote>Their streets have never flooded and their residents would '
        "pay a third of the bill.</blockquote><cite>The hill wards</cite></aside>"
    ),
    "a caption": (
        "<figure><img src='levee.jpg'><figcaption>The north levee in October, seen from the footbridge "
        "at the end of Mill Lane.</figcaption></figure>"
    ),
    "a footnote": (
        '<aside class="footnote" id="fn1"><p>The study was published in June and covers both levees and '
        "the pumping station between them.</p></aside>"
    ),
    "an advertisement": (
        '<aside class="ad-slot"><p>Harbor Bank has served river towns for ninety years. Open an account '
        "today and get two hundred dollars.</p></aside>"
    ),
    "an advertisement marked only by its label": (
        "<aside><p>Advertisement</p><p>Harbor Bank has served river towns for ninety years. Open an "
        "account today and get two hundred dollars.</p></aside>"
    ),
    "a sign-up form": (
        "<aside><h3>Get the morning letter</h3><form><p>The river news, every weekday, written for "
        "people who live beside it.</p><input name='email'><button>Sign up</button></form></aside>"
    ),
    "related links": (
        "<aside><h3>More on the levees</h3><ul><li><a href='/a'>Council delays levee vote a second "
        "time</a></li><li><a href='/b'>What the June study found under the south levee</a></li></ul></aside>"
    ),
    "a table of contents": (
        "<div><ul><li><a href='#why'>Why the levees were built where they are</a></li>"
        "<li><a href='#who'>Who pays for the work, and when they pay</a></li></ul></div>"
    ),
    "a printed report's empty page": "<div>This page intentionally left blank.</div>",
    "a byline": (
        '<div class="author-bio"><p>Dana Reyes has covered the river district and its council for the '
        "paper since the last flood.</p></div>"
    ),
}

_STORY_PIECES: Final = tuple(len(text) for text in STORY)
_FURNITURE_WITH_NO_NAME: Final = {
    "an advertisement with no label": (
        "Harbor Bank has served river towns for ninety years. Open an account today and get two hundred "
        "dollars.",
    ),
    "a request for money": ("Our reporting is free because readers like you pay for it. Please give today.",),
    "a request for tips": (
        "Do you have a tip about the levees or the people who run them? Write to our reporters.",
    ),
    "a licence": ("This article is published under a Creative Commons licence and may be shared by anyone.",),
    "a box about the author": (
        "Dana Reyes covers the river district, its council and the people who live below the levees.",
        # Nothing in this one says whose life it is but the paragraph before it.
        "She lives beside the south levee with two dogs and a boat that she has needed twice so far.",
    ),
}
NAMED_ONLY: Final = {
    # Prose, so not plainly an advertisement, in a box its page calls a promotion.
    "a box called a promotion": (
        article_with(f'<aside class="promo-box">{paragraphs_of(*STORY)}</aside>'),
        TextKind.UNCLEAR,
        _STORY_PIECES,
    ),
    # Where a page sets its strip of other stories: last in one part, with the article going on in another.
    "a box at the end of a part of the page": (
        f"<main><article><h1>Levees</h1><div>{paragraphs_of(*OPENING)}<aside>{paragraphs_of(*STORY)}</aside>"
        f"</div><div>{paragraphs_of(*CLOSING)}</div></article></main>",
        TextKind.BOX,
        _STORY_PIECES,
    ),
    "a box about the author the page links to": (
        article_with(
            '<aside><p><a rel="author" href="/dana">Dana Reyes</a> grew up beside the south levee and has '
            "walked the length of it after every flood.</p></aside>"
        ),
        TextKind.UNCLEAR,
        (
            len(
                "Dana Reyes grew up beside the south levee and has walked the length of it after every flood."
            ),
        ),
    ),
    "a box that opens like a pointer to other stories": (
        article_with(
            f"<aside><p>More from the same files shows how the list was made.</p><p>{STORY[0]}</p></aside>"
        ),
        TextKind.UNCLEAR,
        (len("More from the same files shows how the list was made."), len(STORY[0])),
    ),
    **{
        kind: (
            article_with(f"<aside>{paragraphs_of(*texts)}</aside>"),
            TextKind.UNCLEAR,
            tuple(len(text) for text in texts),
        )
        for kind, texts in _FURNITURE_WITH_NO_NAME.items()
    },
}
"""What may or may not be the article's, the kind it is named by, and each piece's length."""


@pytest.mark.parametrize("kind", KEPT)
def test_extract_keeps_text_the_coach_counts_in_its_place(kind: str) -> None:
    body, block = KEPT[kind]
    assert extracted(body) == (*OPENING, *block, *CLOSING)


@pytest.mark.parametrize("kind", LEFT_OUT)
def test_extract_leaves_out_what_is_not_the_article(kind: str) -> None:
    assert extracted(article_with(LEFT_OUT[kind])) == (*OPENING, *CLOSING)


@pytest.mark.parametrize("kind", NAMED_ONLY)
def test_extract_does_not_put_in_a_block_that_may_not_be_the_article(kind: str) -> None:
    assert extracted(NAMED_ONLY[kind][0]) == (*OPENING, *CLOSING)


REPORTING: Final = (
    "A report published in March found that the systems misread one target in every five.",
    "The rules were published under the last administration and have not been changed since then.",
    "Relief is available under the statute only when the injury can be traced to the agency.",
    "The strikes were carried out with permission from the host government, the lawyers said.",
    "Medicare Advantage covers a third of those patients, but it denies one claim in every eight.",
    "Human Rights Watch reports on forty strikes that hit homes, schools or markets in a single year.",
    "Premiums are tax-deductible for employers but not for the workers who buy a plan by themselves.",
    "The same terms apply to any state that joins the treaty after it has entered into force.",
)
FURNITURE: Final = (
    "Harbor Bank has served river towns for ninety years. Open an account today and get two hundred dollars.",
    "Our reporting is free because readers like you pay for it. Please give today.",
    "Do you have a tip about the council? Write to our reporters.",
    "This story may be republished under the terms of a Creative Commons licence, with credit to the paper.",
    "Support independent river journalism. Your gift keeps this paper free for everyone who needs it.",
    "Join ten thousand readers who get the river news first. Join now and read every story for a dollar.",
    "Mill Lane Hardware has everything you need for a flood. Visit us today for ten percent off sandbags.",
    "We want to hear from you. Tell us how the flood changed your street, and we may print your answer.",
    "Copyright 2026 The River Paper. All rights reserved, and no part of this may be copied without consent.",
    "Have you been affected by the flood? Get in touch with our reporters and share your story with them.",
    "This article was first published in the autumn issue of the river quarterly and is printed here.",
    "Become a member and help us keep the lights on at the only newsroom on this side of the river.",
    "Dana Reyes is a reporter who covers water and money for the paper and lives beside the south levee.",
    "Gifts to the paper are tax-deductible, and every one of them pays for a reporter on the river.",
    "Reprinted with permission from the river quarterly, where a longer version of it ran in the autumn.",
    "Every loan is made by Harbor Bank of Mill Lane, and not all who ask will be given one. Terms apply.",
)


def in_boxes(texts: tuple[str, ...]) -> str:
    return article_with("".join(f"<aside><p>{text}</p></aside>" for text in texts))


def test_extract_tells_reporting_from_a_licence_a_request_and_an_author() -> None:
    assert extracted(in_boxes(REPORTING)) == (*OPENING, *REPORTING, *CLOSING)
    assert extracted(in_boxes(FURNITURE)) == (*OPENING, *CLOSING)


_SIDEBAR: Final = f"<aside><h3>The night of the flood</h3>{paragraphs_of(*STORY)}</aside>"
_TABLE: Final = (
    "<aside><h4>By levee</h4><table><tr><th>Levee</th><th>Built</th></tr><tr><td>North</td><td>1931</td></tr>"
    "<tr><td>North</td><td>1931</td></tr></table></aside>"
)
_QUOTE: Final = "You give a river room or it takes it, and today nobody here will say so out loud."
COPIED: Final = {
    "a sidebar": (_SIDEBAR, ("The night of the flood", *STORY)),
    "a table with two equal rows": (_TABLE, ("By levee", "Levee Built", "North 1931", "North 1931")),
    "a table of a few words": (
        "<table><tr><th>Levee</th><th>Built</th></tr><tr><td>North</td><td>1931</td></tr></table>",
        ("Levee Built", "North 1931"),
    ),
    "a pull quote": (f"<aside><blockquote>{_QUOTE}</blockquote></aside>", (_QUOTE,)),
    "a sidebar with a line more in one copy": (
        _SIDEBAR.replace("</aside>", "<p>Nobody asked twice.</p></aside>"),
        ("The night of the flood", *STORY, "Nobody asked twice."),
    ),
}


def pages_with_two(kind: str) -> tuple[str, str]:
    """The box twice, for phones and for wide screens: side by side, and with a paragraph between."""
    first, _ = COPIED[kind]
    second = first.replace("<p>Nobody asked twice.</p>", "")
    return (
        article_with(f'<div><div class="small">{first}</div><div class="wide">{second}</div></div>'),
        f"<main><article><h1>Levees</h1>{paragraphs_of(*OPENING)}{first}{paragraphs_of(CLOSING[0])}{second}"
        f"{paragraphs_of(CLOSING[1])}</article></main>",
    )


@pytest.mark.parametrize("kind", COPIED)
def test_extract_puts_in_one_copy_of_a_box_the_page_holds_twice(kind: str) -> None:
    for page in pages_with_two(kind):
        assert extracted(page) == (*OPENING, *COPIED[kind][1], *CLOSING)


TABLES: Final = tuple(
    "<table><tr><th>Levee and its bank</th><th>Year it was built</th></tr>"
    f"<tr><td>{side}</td><td>1931</td></tr></table>"
    for side in ("North", "South")
)
TABLE_ROWS: Final = tuple(
    ("Levee and its bank Year it was built", f"{side} 1931") for side in ("North", "South")
)


def test_extract_keeps_a_row_two_tables_share() -> None:
    assert extracted(article_with("".join(TABLES))) == (*OPENING, *TABLE_ROWS[0], *TABLE_ROWS[1], *CLOSING)


NOTICE: Final = "The pumping station will be closed to visitors until the end of the winter."
DOUBLES: Final = {
    "nothing between": ("<aside><h3>Costs</h3></aside><h2>Costs</h2>", ("Costs",)),
    "another box between": (
        f"<div><aside><h3>Costs</h3></aside><aside><p>{NOTICE}</p></aside></div><h2>Costs</h2>",
        (NOTICE, "Costs"),
    ),
    # Here the kept heading is the first box's, and the one left over stands in no box.
    "another box between, and nothing around the two": (
        f"<aside><h2>Costs</h2></aside><aside>{paragraphs_of(*STORY)}</aside><h2>Costs</h2>",
        ("Costs", *STORY),
    ),
}


@pytest.mark.parametrize("between", DOUBLES)
def test_extract_does_not_double_a_heading_with_no_text_of_its_box_between(between: str) -> None:
    block, there = DOUBLES[between]
    assert extracted(article_with(block)) == (*OPENING, *there, *CLOSING)


def answers(count: int) -> tuple[str, ...]:
    choose = random.Random(1)
    return tuple(choose.choice(("Yes, it is.", "No, not yet.", "Yes, in part.")) for _ in range(count))


LOOSE_TEXT: Final = {
    "two lines": ("<div>{0} <br>{1}</div>", ("{0}", "{1}")),
    "three lines": ("<div>{0} <br><br>{1}<br>{2}</div>", ("{0}", "{1}", "{2}")),
    "a quotation in the last": ("<div>{0} <br>\u201c{1}\u201d</div>", ("{0}", "\u201c{1}\u201d")),
}


@pytest.mark.parametrize("lines", LOOSE_TEXT)
def test_extract_gives_each_line_of_loose_text_once(lines: str) -> None:
    """The library keeps what follows the first line break, so what stands before it is put back alone."""
    block, kept = LOOSE_TEXT[lines]
    texts = (
        "Quell wrote both of the reports on the older levee by hand, and sent them to the ward in May.",
        "The ward read neither of them.",
        "It paid in full.",
    )
    assert extracted(article_with(block.format(*texts))) == (
        *OPENING,
        *(text.format(*texts) for text in kept),
        *CLOSING,
    )


def test_extract_keeps_what_the_page_itself_says_twice() -> None:
    boxed = "Quell wrote both of the reports on the older levee by hand in May. It paid in full."
    block = f"<aside><p>{boxed}</p></aside><p>It paid in full.</p>"
    assert extracted(article_with(block)) == (*OPENING, boxed, "It paid in full.", *CLOSING)


def test_extract_does_not_repeat_a_long_list_whose_items_are_alike() -> None:
    items = answers(900)
    listed = "".join(f"<li>{item}</li>" for item in items)
    assert extracted(article_with(f"<ul>{listed}</ul>")) == (*OPENING, *items, *CLOSING)


LONG_PAGES: Final = {
    "a table with one cell a row": (
        "<table>" + "<tr><td>One more row of the table</td></tr>" * 5000 + "</table>",
        (),
    ),
    "a figure of many paragraphs": (
        "<figure>" + "<p>One more line.</p>" * 5000 + "<img src='bank.jpg'></figure>",
        (),
    ),
    "a paragraph of dots": (f"<p>{'.' * 60_000}end</p>", ()),
    "a long class name": (f'<div class="{"a_" * 30_000}"><p>One small thing was said.</p></div>', ()),
    "a long class name around many paragraphs": (
        f'<div class="{"abc def " * 2000}">{"<p>One small thing was said.</p>" * 5000}</div>',
        (),
    ),
    "raised numbers by the thousand": (f"<p>{'It grew 1.05<sup>8</sup> times. ' * 4000}</p>", ()),
    "words that repeat, with others among them": (
        f"<p>{'yes no yes <span>perhaps</span> maybe ' * 400}</p>",
        ("yes no yes maybe " * 400,),
    ),
}


@pytest.mark.parametrize("shape", LONG_PAGES)
def test_extract_and_check_read_a_long_page_quickly(shape: str) -> None:
    # Processor time, so a busy machine does not fail it. Each took from 6 seconds to minutes. Measuring
    # coverage, as CI does on a push, makes the same work about four times as slow.
    limit = 4 if Coverage.current() is None else 20
    block, kept_there = LONG_PAGES[shape]
    page, kept = article_with(block), (*OPENING, *kept_there, *CLOSING)
    text = "\n\n".join(kept)
    started = time.process_time()
    put_back(parse_page(page), kept)
    PageTextPassageCheck().check(page.encode(), content_type="text/html", text=text, start=0, end=len(text))
    assert time.process_time() - started < limit
