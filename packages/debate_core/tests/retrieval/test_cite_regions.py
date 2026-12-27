"""The regions `cite.choose` reads a cite's author and quals from (v1-e09-t20).

A page's bylines and bios, a window around the first place its text names each candidate author, and
the closing paragraphs of the snapshot's text (and, with no page, its opening ones), each region short,
none repeated, and never many. Every page, name and paragraph here is invented; the expected regions
are written by hand.
"""

from __future__ import annotations

from typing import Final

import pytest

from debate_core.retrieval.citation_harvest import PageText, page_text
from debate_core.retrieval.cite_regions import (
    MAX_REGION_CHARACTERS,
    MAX_REGION_CHARS,
    MAX_REGIONS,
    MENTION_RADIUS,
    CiteRegion,
    RegionKind,
    cite_regions,
    surname_of,
)

HTML: Final = "text/html; charset=utf-8"

PAGE: Final = b"""<html><head><title>Harbor Dredging</title>
<script>var author = "Not Text";</script><style>.byline {}</style></head>
<body>
<div class="byline">By <span class="author">Mara  Quell</span> and
<span class="author">Tobin Asher</span></div>
<article><p>Silt is rising in the harbor.</p></article>
<div class="author-bio"><h3>About the author</h3><p>Mara Quell is a senior fellow at the
Tidewater Institute.</p></div>
<aside class="bio">Tobin Asher teaches hydrology.</aside>
</body></html>"""


# ------------------------------------------------------------------------------------------------
# The page's own text
# ------------------------------------------------------------------------------------------------


def test_a_page_gives_its_outermost_bylines_its_bios_and_its_visible_text() -> None:
    text = page_text(PAGE, content_type=HTML)

    assert text == PageText(
        bylines=("By Mara Quell and Tobin Asher",),
        bios=(
            "About the author Mara Quell is a senior fellow at the Tidewater Institute.",
            "Tobin Asher teaches hydrology.",
        ),
        visible=(
            "Harbor Dredging By Mara Quell and Tobin Asher Silt is rising in the harbor. About the author "
            "Mara Quell is a senior fellow at the Tidewater Institute. Tobin Asher teaches hydrology."
        ),
        holds_a_byline=True,
    )


def test_a_document_that_is_not_html_has_no_page_text() -> None:
    assert page_text(b"%PDF-1.4 invented", content_type="application/pdf") is None


def test_a_page_with_no_byline_or_bio_still_has_visible_text() -> None:
    text = page_text(b"<html><body><p>Silt.</p><p>More   silt.</p></body></html>", content_type=HTML)

    assert text == PageText(bylines=(), bios=(), visible="Silt. More silt.")


# ------------------------------------------------------------------------------------------------
# Surnames
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("name", "surname"),
    [
        ("Mara Quell", "Quell"),
        ("Quell, Mara", "Quell"),
        ("Mara de la Quell", "Quell"),
        ("Mara Quell Jr.", "Quell"),
        ("Quell", "Quell"),
        ("  ", None),
        ("J.", None),
    ],
)
def test_the_surname_a_mention_is_found_by(name: str, surname: str | None) -> None:
    assert surname_of(name) == surname


# ------------------------------------------------------------------------------------------------
# The regions
# ------------------------------------------------------------------------------------------------


def test_bylines_then_bios_then_closing_paragraphs_each_once() -> None:
    page = page_text(PAGE, content_type=HTML)
    paragraphs = [
        "Silt is rising in the harbor.",
        "Dredging costs more each year.",
        "Tobin Asher teaches hydrology.",
    ]

    regions = cite_regions(page, paragraphs, names=[])

    assert regions == (
        CiteRegion(RegionKind.BYLINE, "By Mara Quell and Tobin Asher"),
        CiteRegion(
            RegionKind.BIO, "About the author Mara Quell is a senior fellow at the Tidewater Institute."
        ),
        CiteRegion(RegionKind.BIO, "Tobin Asher teaches hydrology."),
        CiteRegion(RegionKind.CLOSING, "Silt is rising in the harbor."),
        CiteRegion(RegionKind.CLOSING, "Dredging costs more each year."),
    )


def test_a_mention_is_a_window_around_the_first_whole_word_surname() -> None:
    filler = " ".join(["word"] * 150)
    visible = f"{filler} Quellish is not it. Mara Quell is a fellow at the Tidewater Institute. {filler}"
    page = PageText(bylines=(), bios=(), visible=visible)

    (region,) = cite_regions(page, [], names=["Mara Quell"])

    at = visible.index("Quell is")
    assert region.kind is RegionKind.MENTION
    assert "Mara Quell is a fellow at the Tidewater Institute." in region.text
    assert region.text in visible
    assert len(region.text) <= 2 * MENTION_RADIUS + len("Quell")
    # Cut at words: the window starts and ends on a whole word.
    assert visible[visible.index(region.text) - 1] == " "
    assert region.text.split()[0] == "word" and region.text.split()[-1] == "word"
    assert visible.index(region.text) <= at - MENTION_RADIUS + len("word ")


def test_a_mention_another_region_already_holds_is_left_out() -> None:
    page = page_text(PAGE, content_type=HTML)

    regions = cite_regions(page, [], names=["Mara Quell", "Tobin Asher"])

    # Both surnames first appear in the byline. The page is short, so the window around Quell is the
    # whole visible text, which no earlier region holds; the window around Asher is that same text again.
    kinds = [region.kind for region in regions]
    assert kinds[:3] == [RegionKind.BYLINE, RegionKind.BIO, RegionKind.BIO]
    assert all(kind is RegionKind.MENTION for kind in kinds[3:])
    assert len(regions) == 4


def test_a_document_with_no_page_gives_its_opening_then_closing_paragraphs_without_overlap() -> None:
    paragraphs = [f"Paragraph {number}." for number in range(1, 9)]

    regions = cite_regions(None, paragraphs, names=[])

    assert regions == (
        *(CiteRegion(RegionKind.OPENING, f"Paragraph {number}.") for number in (1, 2, 3)),
        *(CiteRegion(RegionKind.CLOSING, f"Paragraph {number}.") for number in (6, 7, 8)),
    )


def test_a_short_document_with_no_page_gives_each_paragraph_once() -> None:
    regions = cite_regions(None, ["One.", "Two.", "Three.", "Four."], names=[])

    assert [region.text for region in regions] == ["One.", "Two.", "Three.", "Four."]
    assert [region.kind for region in regions] == [RegionKind.OPENING] * 3 + [RegionKind.CLOSING]


def test_a_document_with_no_page_finds_mentions_in_its_paragraphs() -> None:
    paragraphs = ["Intro.", *(f"Body {number}." for number in range(1, 12)), "Dr. Asher wrote this.", "End."]

    regions = cite_regions(None, paragraphs, names=["Tobin Asher"])

    assert regions[0].kind is RegionKind.MENTION
    assert "Dr. Asher wrote this." in regions[0].text


def test_a_long_region_is_cut_at_a_word_and_empty_ones_are_left_out() -> None:
    long_bio = "fellow " * 400
    page = PageText(bylines=("  ",), bios=(long_bio.strip(),), visible="")

    (region,) = cite_regions(page, [], names=[])

    assert len(region.text) <= MAX_REGION_CHARS
    assert region.text.endswith("fellow")
    assert set(region.text.split()) == {"fellow"}


def test_no_more_than_the_most_regions_are_kept() -> None:
    page = PageText(bylines=tuple(f"By Author {number}" for number in range(20)), bios=(), visible="")

    regions = cite_regions(page, [], names=[])

    assert len(regions) == MAX_REGIONS
    assert regions[-1].text == f"By Author {MAX_REGIONS - 1}"


def test_a_region_that_would_pass_the_total_is_left_out_and_a_shorter_one_after_it_kept() -> None:
    big = "x" * (MAX_REGION_CHARS - 10)
    bylines = (*(f"{letter}{big}" for letter in "abcdefg"), "By Mara Quell")
    page = PageText(bylines=bylines, bios=(), visible="")

    regions = cite_regions(page, [], names=[])

    assert [region.text[0] for region in regions] == [*"abcdefg", "B"]
    assert sum(len(region.text) for region in regions) <= MAX_REGION_CHARACTERS
    eight_big = PageText(bylines=(*bylines[:7], f"h{big}"), bios=(), visible="")
    assert [region.text[0] for region in cite_regions(eight_big, [], names=[])] == [*"abcdefg"]


def test_what_the_caller_found_follows_the_bylines_and_keeps_whom_it_is_about() -> None:
    page = PageText(bylines=("By Mara Quell",), bios=("Mara Quell is an editor.",), visible="")
    hers = CiteRegion(RegionKind.ABOUT, "Mara Quell", about="Mara Quell", page="https://harbor.example/9")

    regions = cite_regions(page, [], names=[], found=(hers,))

    # A region about someone is kept though another holds its words: only it says whom they are about.
    assert regions == (
        CiteRegion(RegionKind.BYLINE, "By Mara Quell"),
        hers,
        CiteRegion(RegionKind.BIO, "Mara Quell is an editor."),
    )
