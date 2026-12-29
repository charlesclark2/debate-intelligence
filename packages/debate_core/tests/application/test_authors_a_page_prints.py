"""Who a cite credits from what a page prints under its title (v1-e09-t72, t87, t91, t92, t94; the PM's
rulings of 2026-12-28 and 2026-12-29).

Every page is invented. A line that may verify an author is one a reader could mean nothing else by, so most
of these pages must not: the names are then used and marked, or not used at all. A line that takes the place
of an account or of a typed organization is tested where those are (`test_an_account_is_not_an_author.py`,
`test_credited_authors.py`).
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Final

import pytest
from tests.fixtures.citation.printed_page import SITE, TEXT, TITLE, box, cite, link, page, tag, typed

from debate_core.domain.enums import CitationFieldSource
from debate_core.retrieval.person_names import reads_as_a_person

QUELL: Final = ("Mara Quell",)
BOTH: Final = ("Mara Quell", "Tobin Asher")
BY: Final = "<p>By Mara Quell</p>"
OTHER_ARTICLE: Final = link("Tides Fall Again in the Lower Bay", "/2026/tides")
BOOK_REVIEWS: Final = link("Book Reviews", "/books")
VERIFIED, MARKED = True, False
NOBODY: Final = (None, False)


def credited(raw: bytes) -> tuple[tuple[str, ...] | None, bool]:
    authors = cite(raw).authors
    return authors.value, authors.verified


# The author line -------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param(page(BY), id="the metadata names nobody"),
        pytest.param(page(BY, head=tag("author", SITE)), id="it names the site"),
        pytest.param(page(BY, head=tag("author", "mquell")), id="it names a login"),
        pytest.param(
            page(BY, head=typed(author={"name": "Dana Pike"}) + tag("author", "Mara Quell")),
            id="one of its places names the same person",
        ),
        pytest.param(page("<p>By Mara Quell*</p>"), id="a footnote's mark"),
        pytest.param(page("<p>By Mara Quell | September 14, 2026</p>"), id="a date after a bar"),
        pytest.param(page(f"<p>By Mara Quell | {SITE}</p>"), id="the site after a bar"),
        pytest.param(page("<p>By Mara Quell / Staff reporter</p>"), id="a role after a slash"),
        pytest.param(page(BY + BY), id="the same line twice"),
        pytest.param(page(BY + "<p>Medically reviewed by Tobin Asher</p>"), id="a medical reviewer"),
        pytest.param(page(BY + "<p>Fact-checked by Tobin Asher</p>"), id="a fact-checker"),
        pytest.param(page(BY + "<p>Edited by Tobin Asher</p>"), id="an editor"),
        pytest.param(page(BY + "<p>Translated by Tobin Asher</p>"), id="a translator"),
        pytest.param(page(BY + "<p>Photos by Tobin Asher</p>"), id="a photographer"),
        pytest.param(page(BY + "<p>5 min read</p>" + box(OTHER_ARTICLE)), id="another article further down"),
        # "By" in an element of its own, with no space after it.
        pytest.param(page("<p><span>By</span>Mara Quell</p>"), id="By with no space"),
        pytest.param(page("<p>ByMara Quell | May 3, 2026</p>"), id="By with no space, a date after a bar"),
        pytest.param(page("<p>ByMara Quell May 3, 2026</p>"), id="By with no space, a date"),
        pytest.param(page('<p class="byline">ByMara Quell</p>'), id="By with no space, classed as a byline"),
        pytest.param(page("<p>By Mara Quell May 3, 2026</p>"), id="a date with nothing before it"),
        # The site's book reviews, outside the article's own column.
        *(
            pytest.param(page(BY, footer=f"<{tag}>{BOOK_REVIEWS}</{closing}>"), id=f"book reviews in {tag}")
            for tag, closing in (
                ("nav", "nav"),
                ("footer", "footer"),
                ("aside", "aside"),
                ("div class='related'", "div"),
            )
        ),
        pytest.param(page(BY, over=f"<div role='menu'>{BOOK_REVIEWS}</div>"), id="in a menu over the title"),
        pytest.param(page(BY, after="<nav><h2>Book Review</h2></nav>"), id="a menu's heading"),
    ],
)
def test_the_author_line_verifies_its_author(raw: bytes) -> None:
    assert credited(raw) == (QUELL, VERIFIED)


REVIEWED_BOOK: Final = (
    '<script type="application/ld+json">{"@type": "Review", "itemReviewed": {"@type": "Book", '
    '"author": {"@type": "Person", "name": "Mara Quell"}}}</script>'
)


@pytest.mark.parametrize(
    "raw",
    [
        # The metadata names somebody else.
        pytest.param(page(BY, head=tag("author", "Dana Pike")), id="another person"),
        pytest.param(
            page(BY, head=typed(author={"name": "Dana Pike"}) + tag("author", "Lena Quell")),
            id="a surname one of its places shares",
        ),
        pytest.param(page(BY, head=tag("author", "SSD")), id="letters that nothing explains"),
        pytest.param(page("<p>ByMara Quell</p>", head=tag("author", "Dana Pike")), id="By with no space"),
        # A further name stands with it.
        pytest.param(page("<p>By Mara Quell | Tobin Asher</p>"), id="a second name after a bar"),
        pytest.param(page("<p>By Mara Quell · Tobin Asher</p>"), id="a second name after a dot"),
        pytest.param(page("<p>By Mara Quell / Tobin Asher</p>"), id="a second name after a slash"),
        pytest.param(page("<p>By Mara Quell - Tobin Asher</p>"), id="a second name after a dash"),
        pytest.param(
            page("<p>By Mara Quell | May 3, 2026 | Tobin Asher</p>"), id="a second name after a date"
        ),
        pytest.param(page(BY + "<p>By Tobin Asher</p>"), id="a second line with By"),
        pytest.param(page(BY + "<p>ByTobin Asher</p>"), id="a second line, By with no space"),
        pytest.param(page(BY + "<p>Reviewed byTobin Asher</p>"), id="Reviewed by with no space"),
        pytest.param(page(BY + "<p>4 min</p><p>By Staff</p>"), id="a second line with By that names nobody"),
        pytest.param(page(BY + "<p>Tobin Asher</p>"), id="a second name alone on the next line"),
        pytest.param(page(BY + "<p>May 3, 2026</p><p>Tobin Asher</p>"), id="a second name under the date"),
        # Somebody else wrote the article.
        *(
            pytest.param(page(BY + f"<p>{said} Tobin Asher</p>"), id=said)
            for said in ("Reviewed by", "Review by", "Interview by", "As told to")
        ),
        pytest.param(page(BY + "<p>Adapted from Low Water</p>"), id="Adapted from"),
        pytest.param(page("<p>Excerpted from Low Water</p>" + BY), id="Excerpted from, above it"),
        pytest.param(page("<p>By Mara Quell | Reviewed by Tobin Asher</p>"), id="a reviewer on its line"),
        # A book review.
        pytest.param(page(BY, over="<p><a href='/books'>Book Reviews</a></p>"), id="a link to book reviews"),
        pytest.param(page(BY, over="<h2>Book Review</h2>"), id="a heading that says book review"),
        pytest.param(page(BY, head=REVIEWED_BOOK), id="a typed review of her book"),
    ],
)
def test_an_author_line_that_may_not_be_the_whole_answer_is_used_and_marked(raw: bytes) -> None:
    assert credited(raw) == (QUELL, MARKED)


@pytest.mark.parametrize(
    "under",
    [
        pytest.param(f"<div>By Mara Quell<br>{OTHER_ARTICLE}</div>", id="in one box"),
        pytest.param(f"<div>By Mara Quell</div><div>{OTHER_ARTICLE}</div>", id="on two lines"),
        pytest.param(box("By Mara Quell", "4 min", OTHER_ARTICLE), id="in one box, further down"),
        pytest.param(
            box("By " + link("Mara Quell", "/authors/mara-quell"), OTHER_ARTICLE), id="a linked name"
        ),
        pytest.param(f"<p>Authors: Mara Quell</p><h3>{link('Low Tides', '/2026/low')}</h3>", id="Authors"),
    ],
)
def test_another_articles_author_line_is_not_used_at_all(under: str) -> None:
    assert credited(page(under)) == NOBODY


@pytest.mark.parametrize(
    "name",
    ["Goldman Sachs", "Morgan Stanley", "Wells Fargo", "Johns Hopkins", "Ernst & Young", "Ernst Young"]
    + ["Xinhua Net", "Xinhua", "Lake Superior", "Another Name", "Booz Allen Hamilton", "Baker McKenzie"]
    + ["Merrill Lynch", "Charles Schwab", "Carnegie Mellon", "William & Mary", "Kyodo News", "Anadolu Ajansi"]
    + ["Thomson Reuters", "Arthur Andersen", "Eli Lilly", "Johnson & Johnson", "Lockheed Martin"],
)
def test_a_firm_a_university_or_an_agency_is_nobody(name: str) -> None:
    assert not reads_as_a_person(name)
    assert credited(page(f"<p>By {name}</p>")) == NOBODY


@pytest.mark.parametrize(
    "name", ["Morgan Stanfield", "Johns Marsh", "Ernst Quell", "Martin Lynch", "Lake Quell"]
)
def test_a_person_with_one_word_of_such_a_name_is_one(name: str) -> None:
    assert reads_as_a_person(name)


PIKE: Final = tag("author", "Dana Pike")
KEPT: Final = (("Dana Pike",), MARKED)
"""The metadata's own name, where the line may name nobody (v1-e09-t94)."""
ROLES: Final = ("Staff Writer", "staff writer", "Reporter", "Contributor", "Senior Fellow", "Dean of")


@pytest.mark.parametrize(
    "said",
    ["Bylaws Quell", "Byron Quell", "Bypass Road", "Bye Quell", "ByteDance", "ByteDance Labs", "ByHeart"]
    + ["ByDesign Studio", "ByWinter Silt"],
)
def test_a_word_that_begins_with_by_is_no_byline(said: str) -> None:
    under = f"<p>{said}</p>"
    assert credited(page(under)) == NOBODY
    assert credited(page(under, head=PIKE))[0] == ("Dana Pike",)


@pytest.mark.parametrize("said", ["Bylaws Quell", "Byron Quell", "ByteDance Labs"])
def test_a_word_that_begins_with_by_holds_back_no_other_author(said: str) -> None:
    assert credited(page(f"<p>{said}</p>", head=PIKE)) == (("Dana Pike",), VERIFIED)


@pytest.mark.parametrize(
    ("said", "text"),
    [
        pytest.param("BYMARA QUELL", TEXT, id="all in capitals"),
        pytest.param("ByMara Quell", TEXT + " ByMara is a pier.", id="a word of the page's own"),
    ],
)
def test_a_line_that_may_say_by_credits_nobody_and_no_other_name_verifies(said: str, text: str) -> None:
    under = f"<p>{said}</p>"
    assert credited(page(under, text=text)) == NOBODY
    assert credited(page(under, text=text, head=PIKE)) == (("Dana Pike",), MARKED)
    assert credited(page(under, text=text, head=tag("author", "Mara Quell"))) == (QUELL, VERIFIED)


def test_a_mark_whose_name_may_hold_by_is_not_verified() -> None:
    assert credited(page('<p class="byline">BYMARA QUELL</p>'))[1] is MARKED


# A name that runs into the next words (v1-e09-t91) ------------------------------------------------------

DAY: Final = "May 3, 2026"


@pytest.mark.parametrize("by", ["By ", "By"], ids=["a space after By", "none"])
@pytest.mark.parametrize(
    "follows",
    [DAY, "3 May 2026", "2026-05-03", "2026/05/03", f"On {DAY}", "Monday", f"Mon, {DAY}", "Published"]
    + [f"Published {DAY}", "Updated May 9, 2026", "Last updated: May 9, 2026", "Staff Writer", "Reporter"]
    + ["Senior Fellow, Harbor Institute", "Dean of Science", "5 min read", "Harbor News"]
    + [f"Staff Writer{DAY}", f"*{DAY}"],
)
def test_a_byline_that_runs_into_what_is_known_names_its_writer(follows: str, by: str) -> None:
    under = f"<p>{by}Mara Quell{follows}</p>"
    assert credited(page(under)) == (QUELL, VERIFIED)
    assert credited(page(under, head=PIKE)) == (KEPT if follows.startswith(ROLES) else (QUELL, MARKED))


@pytest.mark.parametrize(
    ("under", "names"),
    [
        pytest.param(f"<p>By Mara Quell and Tobin Asher{DAY}</p>", BOTH, id="two writers"),
        pytest.param("<p>By Mara Quell, Tobin AsherStaff Writers</p>", BOTH, id="two, and their role"),
        pytest.param(f"<p>By Mara Quell, Staff Writer{DAY}</p>", QUELL, id="a role, then a day"),
        pytest.param("<p>BY MARA QUELLMAY 3, 2026</p>", ("MARA QUELL",), id="in capitals"),
        pytest.param("<p>BY MARA QUELLUPDATED MAY 9, 2026</p>", ("MARA QUELL",), id="in capitals, Updated"),
        pytest.param("<p>By MARA QUELLStaff Writer</p>", ("MARA QUELL",), id="the name in capitals"),
        pytest.param("<p>By Mara QuellReading time: 5 min</p>", QUELL, id="a reading time in words"),
        pytest.param(f"<p>By</p><p>Mara QuellPublished {DAY}</p>", QUELL, id="By on the line above"),
        pytest.param(f"<p>Authors: Mara Quell and Tobin Asher{DAY}</p>", BOTH, id="Authors"),
        pytest.param('<p class="byline">Mara QuellStaff Writer</p>', QUELL, id="a mark with no By"),
        pytest.param('<p class="byline"><a href="/x">Mara QuellReporter</a></p>', QUELL, id="a link in one"),
        pytest.param('<p><a rel="author" href="/x">Mara QuellStaff Writer</a></p>', QUELL, id="rel=author"),
        *(
            pytest.param(f"<p>By Mara {surname}{follows}</p>", (f"Mara {surname}",), id=surname + follows)
            for surname in ("McQuell", "MacAsher", "DeQuell", "LaPike", "VanAsher", "O'Quell", "McDean")
            for follows in ("", DAY, "Staff Writer")
        ),
    ],
)
def test_a_name_ends_where_the_next_words_begin(under: str, names: tuple[str, ...]) -> None:
    assert credited(page(under)) == (names, VERIFIED)
    assert credited(page(under, head=PIKE))[1] is MARKED


@pytest.mark.parametrize(
    ("under", "names"),
    [
        pytest.param("<p>By Mara QuellHarbor</p>", QUELL, id="a word"),
        pytest.param("<p>ByMara QuellHarbor</p>", QUELL, id="a word, By with no space"),
        pytest.param("<p>By Mara QuellExpires May 9, 2026</p>", QUELL, id="a label nothing knows"),
        pytest.param(f"<p>By Mara QuellHarbor{DAY}</p>", QUELL, id="a word and a day"),
        pytest.param("<p>By Mara Quell5/3/2026</p>", QUELL, id="a day that reads two ways"),
        pytest.param("<p>By Linh LeStaff Writer</p>", ("Linh Le",), id="a role after a name's beginning"),
        pytest.param("<p>By Dana DeMay 3, 2026</p>", ("Dana De",), id="a day after a name's beginning"),
        pytest.param(f"<p>By Dana DePublished {DAY}</p>", ("Dana De",), id="Published after one"),
        pytest.param("<p>By Dana DeMonday, May 4, 2026</p>", ("Dana De",), id="a weekday after one"),
        pytest.param("<p>By Dana DeEditor</p>", ("Dana De",), id="a role of its own after one"),
        pytest.param("<p>By Mara QuellDean</p>", QUELL, id="a role that may be half a surname"),
        pytest.param("<p>BY MARA QUELLSTAFF WRITER</p>", QUELL, id="a role in capitals"),
        pytest.param("<p>BYMARA QUELLMAY 3, 2026</p>", QUELL, id="in capitals at both ends"),
        pytest.param("<p>By</p><p>Mara QuellHarbor</p>", QUELL, id="By on the line above"),
        pytest.param("<p>By Mara QuellHarbor and Tobin Asher</p>", BOTH, id="the first of two"),
        pytest.param('<p class="byline">Mara QuellHarbor</p>', QUELL, id="a mark with no By"),
        pytest.param('<p class="byline">By Mara QuellHarbor</p>', QUELL, id="a mark"),
        pytest.param('<p><a rel="author" href="/x">Mara QuellHarbor</a></p>', QUELL, id="rel=author"),
    ],
)
def test_a_name_that_may_run_into_something_unknown_credits_nobody(
    under: str, names: tuple[str, ...]
) -> None:
    assert credited(page(under)) == NOBODY
    assert credited(page(under, head=PIKE)) == (("Dana Pike",), MARKED)
    head = "".join(tag("citation_author", name) for name in names)
    assert credited(page(under, head=head)) == (names, VERIFIED)


@pytest.mark.parametrize("name", ["Mary LouAnn Quell", "Harbor SatNews"])
def test_a_name_with_a_capital_inside_that_the_page_states_itself_stays_verified(name: str) -> None:
    raw = page(f"<p>By {name}</p>", head=tag("author", name) if name.endswith("Quell") else "", site=name)
    assert credited(raw) == (((name,), VERIFIED) if name.endswith("Quell") else NOBODY)


def test_a_byline_of_the_sites_own_name_leaves_the_metadatas_author_verified() -> None:
    raw = page("<p>By Harbor SatNews</p>", head=PIKE, site="Harbor SatNews")
    assert credited(raw) == (("Dana Pike",), VERIFIED)


def test_a_line_that_may_run_on_holds_back_the_name_that_takes_an_accounts_place() -> None:
    head = typed(author={"name": "mquell"}) + PIKE
    assert credited(page("<p>By Mara QuellHarbor</p>", head=head)) == (("Dana Pike",), MARKED)


@pytest.mark.parametrize(
    "under",
    [
        pytest.param("<p>By Mara Quell1 and Tobin Asher2</p>", id="footnotes"),
        pytest.param(
            '<p class="author">Mara QuellCentre:Port</p><p class="author">Tobin AsherCentre:Bay</p>',
            id="a mark for each that runs on",
        ),
    ],
)
def test_two_authors_the_metadata_names_stay_verified(under: str) -> None:
    head = tag("citation_author", "Mara Quell") + tag("citation_author", "Tobin Asher")
    assert credited(page(under, head=head)) == (BOTH, VERIFIED)
    assert credited(page(under)) == NOBODY


def test_what_the_cite_quotes_of_a_byline_is_what_the_page_prints() -> None:
    assert cite(page("<p>By Mara QuellStaff Writer</p>")).authors.raw == "By Mara QuellStaff Writer"


# Words after the name, after a space (v1-e09-t92) ------------------------------------------------------

MARKS: Final = (
    '<p class="byline">{}</p>',
    '<p class="byline"><a href="/x">{}</a></p>',
    '<p><a rel="author" href="/x">{}</a></p>',
    '<p itemprop="author">{}</p>',
)
FOLLOWS: Final = (
    ["Staff Writer", "staff writer", "(Staff Writer)", "Contributor", "Dean of Science", "5 min read"]
    + [f"Published {DAY}", "Updated May 9, 2026", "Modified May 9, 2026", "Posted", "Monday", SITE]
    + [f"Staff Writer {DAY}", f"{SITE} Staff", "Sunday, May 3, 2026"]
)


@pytest.mark.parametrize("follows", FOLLOWS)
def test_a_byline_with_known_words_after_the_name_names_its_writer(follows: str) -> None:
    under = f"<p>By Mara Quell {follows}</p>"
    assert credited(page(under)) == (QUELL, VERIFIED)
    assert credited(page(under, head=PIKE)) == (KEPT if follows.startswith(ROLES) else (QUELL, MARKED))


@pytest.mark.parametrize("mark", MARKS, ids=["class", "a link in one", "rel", "itemprop"])
@pytest.mark.parametrize("follows", FOLLOWS)
def test_a_mark_with_known_words_after_the_name_names_its_writer(follows: str, mark: str) -> None:
    under = mark.format(f"Mara Quell {follows}")
    assert credited(page(under)) == (QUELL, VERIFIED)
    assert credited(page(under, head=PIKE)) == (("Dana Pike",), MARKED)


@pytest.mark.parametrize(
    "before",
    [f"{DAY} ", f"{DAY} | ", f"{DAY} — ", DAY, f"Published {DAY} ", f"Posted on {DAY} ", "2026-05-03 | "]
    + [f"Sunday, {DAY} | ", f"{DAY}, 10:45 AM EDT | ", "Updated May 9, 2026 | "],
)
def test_a_day_before_by_leaves_the_line_a_byline(before: str) -> None:
    for after in ("", " Staff Writer"):
        under = f"<p>{before}By Mara Quell{after}</p>"
        assert credited(page(under)) == (QUELL, VERIFIED)
        assert credited(page(under, head=PIKE)) == (KEPT if after else (QUELL, MARKED))


def test_any_other_byline_comes_before_one_that_begins_with_its_day() -> None:
    under = f"<p>{DAY} | By Dana Pike</p><p>By Mara Quell</p>"
    assert credited(page(under)) == (QUELL, MARKED)
    assert credited(page(under.replace("Dana Pike", "Mara Quell"))) == (QUELL, VERIFIED)


def test_a_mark_with_a_day_before_by_names_its_writer() -> None:
    assert credited(page(f'<p class="byline">{DAY} | By Mara Quell</p>')) == (QUELL, VERIFIED)


@pytest.mark.parametrize("before", ["Updated May 9, 2026 ", "Reviewed May 3, 2026 ", f"Harbors, {DAY} "])
def test_a_day_that_somebody_else_may_have_worked_on_is_no_byline(before: str) -> None:
    under = f"<p>{before}by Mara Quell</p>"
    assert credited(page(under)) == NOBODY
    assert credited(page(under, head=PIKE)) == (("Dana Pike",), VERIFIED)


@pytest.mark.parametrize(
    ("said", "names"),
    [
        pytest.param("Mara Quell and Tobin Asher Staff Writers", BOTH, id="a role for two"),
        pytest.param("Mara Quell, Tobin Asher Staff Writers", BOTH, id="a role for two, a comma"),
        pytest.param("Mara Quell and Tobin Asher (Staff Writers)", BOTH, id="a role for two, in brackets"),
        pytest.param("Mara Quell Staff Writer and Tobin Asher Contributor", BOTH, id="a role each"),
        pytest.param("Mara Quell (Editor) and Tobin Asher (Reporter)", BOTH, id="a role each, in brackets"),
        pytest.param("Mara Quell Staff Writer and Tobin Asher", BOTH, id="a role for the first"),
        pytest.param("Mara Quell Staff Writer and Editor", QUELL, id="two roles for one"),
        pytest.param("MARA QUELL STAFF WRITER", ("MARA QUELL",), id="in capitals"),
        pytest.param("MARA QUELL HARBOR NEWS", ("MARA QUELL",), id="the site in capitals"),
        pytest.param("Mara J. Quell Staff Writer", ("Mara J. Quell",), id="an initial"),
        pytest.param("MARA J. QUELL REPORTER", ("MARA J. QUELL",), id="an initial, in capitals"),
        pytest.param("J. R. Quell Staff Writer", ("J. R. Quell",), id="two initials"),
        pytest.param("Mara de la Quell Staff Writer", ("Mara de la Quell",), id="small words of a name"),
        pytest.param("Mara Van Quell Staff Writer", ("Mara Van Quell",), id="a name's beginning"),
        pytest.param("Linh Le Staff Writer", ("Linh Le",), id="a name that ends as others begin"),
        pytest.param("Mara Quell Jr. Staff Writer", ("Mara Quell Jr.",), id="letters after the name"),
        pytest.param("Mara Dean Staff Writer", ("Mara Dean",), id="a surname that is a role, then one"),
        pytest.param("Mara Dean and Tobin Asher", ("Mara Dean", "Tobin Asher"), id="such a surname first"),
        pytest.param("Tobin Asher and Mara Judge", ("Tobin Asher", "Mara Judge"), id="and last"),
        pytest.param("Mara Lee Quell", ("Mara Lee Quell",), id="three words"),
        pytest.param("Mara Lee QuellStaff Writer", ("Mara Lee Quell",), id="three words, no space"),
        pytest.param("Mara Dean", ("Mara Dean",), id="Dean"),
        pytest.param("Mara Judge", ("Mara Judge",), id="Judge"),
        pytest.param("Mara Quell, District Judge", QUELL, id="an office after a comma"),
        pytest.param("Mara Quell, Port City Reporter", QUELL, id="a role with its place after a comma"),
    ],
)
def test_every_writer_of_a_line_is_credited_with_no_other_word(said: str, names: tuple[str, ...]) -> None:
    under = f"<p>By {said}</p>"
    assert credited(page(under)) == (names, VERIFIED)
    two_words_and_a_role = said.startswith(tuple(f"{names[0]} {role}" for role in (*ROLES, "STAFF WRITER")))
    alone = len(names) == 1 and len(names[0].split()) == 2 and two_words_and_a_role
    assert credited(page(under, head=PIKE)) == (KEPT if alone else (names, MARKED))


@pytest.mark.parametrize(
    "name", ["Mara Lee Quell", "Mara Dean", "Mara Judge", "Mara Quell PhD", "Mara Quell III", "Mara Dean Jr."]
)
def test_a_mark_that_reads_whole_as_a_name_stays_whole(name: str) -> None:
    assert credited(page(f'<p class="byline">{name}</p>')) == ((name,), VERIFIED)


def test_a_mark_with_a_role_for_a_surname_counts_against_another_name() -> None:
    assert credited(page('<p class="byline">Mara Dean</p>', head=PIKE))[1] == MARKED


def test_a_word_comes_off_only_after_a_full_name() -> None:
    assert credited(page('<p class="byline">Mara Contributor</p>')) == (("Mara Contributor",), VERIFIED)


@pytest.mark.parametrize(
    "said", ["Associate Dean", "Chief Judge", "District Judge", "Guest Judge", "Middle East Correspondent"]
)
def test_an_office_alone_after_by_is_nobodys_name(said: str) -> None:
    assert credited(page(f"<p>By {said}</p>")) == NOBODY


@pytest.mark.parametrize(
    ("said", "names"),
    [
        pytest.param("Mara Quell in Port City", QUELL, id="a place"),
        pytest.param("Mara Quell exclusively for readers", QUELL, id="small words"),
        pytest.param("Mara Quell (Harbor Times)", QUELL, id="another outlet in brackets"),
        pytest.param("Mara Quell Metro Reporter", QUELL, id="a role with a word nothing knows"),
        pytest.param("Mara Quell Harbor Institute", QUELL, id="an institution"),
        pytest.param("Mara Quell Harbor Institute, Port City, Port Land", QUELL, id="one and its place"),
        pytest.param(
            "Mara Quell Institute for Ports and Harbor Affairs, Port City", QUELL, id="one with an and"
        ),
        pytest.param("Mara Quell View Profile", QUELL, id="a link's text"),
        pytest.param("Mara Quell Special To Harbor News", QUELL, id="words before the site's name"),
        pytest.param("MARA QUELL HARBOR INSTITUTE", QUELL, id="in capitals"),
        pytest.param("Mara Quell Professor of Ports and Harbor Studies", QUELL, id="a role that may go on"),
        pytest.param("Mara Quell Staff Writer with Tobin Asher Contributor", QUELL, id="with another"),
        pytest.param("Mara Quell Staff Writer, Tobin Asher Contributor", BOTH, id="a role each, a comma"),
        pytest.param("Harbor Silt Correspondent Mara Quell", QUELL, id="a role after what looks like a name"),
        pytest.param("Linh Le in Port City", ("Linh Le",), id="a name that ends as others begin"),
        pytest.param("Mara Lee Dean", ("Mara Lee Dean",), id="a third word that is a role"),
        pytest.param("Mara Lee Quell Staff Writer", ("Mara Lee Quell",), id="three words, a role"),
        pytest.param("Mara Lee Quell Staff Writer", QUELL, id="three words, a role, named in two"),
        pytest.param("Mara Lee Quell Monday", ("Mara Lee Quell",), id="three words, a weekday"),
        pytest.param("Mara Quell in Port City and Tobin Asher", BOTH, id="after the first of two"),
        pytest.param("Mara Quell for Harbor News", QUELL, id="small words before the site's name"),
        pytest.param("Mara Quell @maraquell", QUELL, id="an account"),
        pytest.param("Mara Quell Photographs by Tobin Ray", QUELL, id="another's work"),
        pytest.param("Linh Le Metro Reporter", ("Linh Le",), id="a surname that begins others"),
    ],
)
def test_a_name_before_words_that_nothing_knows_credits_nobody(said: str, names: tuple[str, ...]) -> None:
    head = "".join(tag("citation_author", name) for name in names)
    for under in (f"<p>By {said}</p>", f'<p itemprop="author">{said}</p>'):
        assert credited(page(under)) == NOBODY
        assert credited(page(under, head=PIKE)) == (("Dana Pike",), MARKED)
        assert credited(page(under, head=head)) == (names, VERIFIED)


@pytest.mark.parametrize(
    ("said", "names"),
    [
        pytest.param("Mara Quell, Harbor Times", QUELL, id="an outlet nobody knows"),
        pytest.param("Mara Quell, Staff Writer, and Tobin Asher, Editor", BOTH, id="a role each, commas"),
    ],
)
def test_a_line_that_goes_on_after_a_comma_with_what_nothing_knows_credits_nobody(
    said: str, names: tuple[str, ...]
) -> None:
    under = f"<p>By {said}</p>"
    assert credited(page(under)) == NOBODY
    assert credited(page(under, head=PIKE)) == (("Dana Pike",), MARKED)
    head = "".join(tag("citation_author", name) for name in names)
    assert credited(page(under, head=head)) == (names, VERIFIED)


@pytest.mark.parametrize(
    ("said", "site", "expected"),
    [
        pytest.param("Mara Quell Silt Monitor", "Silt Monitor", (QUELL, VERIFIED), id="two words"),
        pytest.param("Mara Quell The Tidewater", "Tidewater", (QUELL, VERIFIED), id="The, and one word"),
        pytest.param("Mara Quell Tobin Asher", "Tobin Asher", (QUELL, VERIFIED), id="a person"),
        # One word may be her surname.
        pytest.param("Mara Quell Tidewater", "Tidewater", NOBODY, id="one word"),
        pytest.param("Mara Lee Pike", "Pike", NOBODY, id="one word, a surname"),
    ],
)
def test_a_name_ends_before_the_sites_name(said: str, site: str, expected: object) -> None:
    assert credited(page(f"<p>By {said}</p>", site=site)) == expected
    assert credited(page(f'<p itemprop="author">{said}</p>', site=site)) == expected


@pytest.mark.parametrize("name", ["Mara Quell", "Quell"])
def test_a_writer_whose_site_bears_her_name_keeps_it_whole(name: str) -> None:
    raw = page("<p>By Mara Quell Staff Writer</p>", head=tag("author", "Mara Quell"), site=name)
    assert credited(raw) == (QUELL, VERIFIED)


@pytest.mark.parametrize("after", ["Metro Reporter", "in Port City", "(Harbor Times)"])
def test_a_mark_that_ends_with_the_name_shows_where_it_ends(after: str) -> None:
    raw = page(f"<p>By {marked('Mara Quell')} {after}</p>")
    assert credited(raw) == (QUELL, VERIFIED)


def test_an_unclear_mark_away_from_the_title_takes_no_mark_off_an_author() -> None:
    unclear = '<p itemprop="author">Tobin AsherHarbor</p>'
    head = tag("author", "Mara Quell")
    assert credited(page(unclear, head=head)) == (QUELL, MARKED)
    assert credited(page(head=head, after=unclear)) == (QUELL, VERIFIED)


def test_what_the_cite_quotes_is_what_the_page_prints_after_a_space_too() -> None:
    for line in ("By Mara Quell Staff Writer", f"{DAY} By Mara Quell"):
        assert cite(page(f"<p>{line}</p>")).authors.raw == line


# A place or a subject before a role, and a role before the name (v1-e09-t94) ----------------------------

A_BEAT_AND_A_ROLE: Final = (
    ["Hong Kong Correspondent", "Sri Lanka Correspondent", "Sierra Leone Correspondent"]
    + ["San Francisco Reporter", "Silicon Valley Editor", "Data Journalism Editor"]
    + ["Artificial Intelligence Reporter", "Nobel Laureate Economist", "Middle East Correspondent"]
    + ["Kansas City Reporter", "Orange County Reporter", "Port City Reporter", "HONG KONG CORRESPONDENT"]
    + [
        "Senior Harbor Correspondent",
        "Senior Hong Kong Correspondent",
        "Health Care Reporter",
        f"Hong Kong Correspondent {DAY}",
    ]
)
A_LINE_AND_MARKS: Final = ("<p>By {}</p>", *MARKS)


@pytest.mark.parametrize("said", A_BEAT_AND_A_ROLE)
def test_a_place_or_a_subject_before_a_role_is_nobody_and_keeps_the_writer_marked(said: str) -> None:
    for wrap in A_LINE_AND_MARKS:
        assert credited(page(wrap.format(said))) == NOBODY
        assert credited(page(wrap.format(said), head=PIKE)) == KEPT


@pytest.mark.parametrize(
    ("said", "names"),
    [
        pytest.param("Mara Quell, Port City Reporters", QUELL, id="a city"),
        pytest.param("Mara Quell, Hong Kong Correspondents", QUELL, id="a place"),
        pytest.param("Mara Quell, Artificial Intelligence Reporters", QUELL, id="a subject"),
        pytest.param("Mara Quell, Hong Kong Correspondent", QUELL, id="a role for one"),
        pytest.param("Mara Quell, Tobin Asher, Hong Kong Correspondents", BOTH, id="after two writers"),
        pytest.param("Mara Quell, Tobin Asher Staff Writers", BOTH, id="a second writer"),
    ],
)
def test_a_place_or_a_subject_after_a_comma_is_no_second_writer(said: str, names: tuple[str, ...]) -> None:
    for wrap in A_LINE_AND_MARKS:
        assert credited(page(wrap.format(said))) == (names, VERIFIED)


@pytest.mark.parametrize(
    "said",
    [
        "Ana Santa Cruz",
        "Mara San Diego",
        "Paris Quell Reporter",
        "Mara London Reporter",
        "Santa Quell Reporter",
    ]
    + ["Sierra Quell Reporter", "Mara Kong Correspondent"],
)
def test_a_person_whose_name_only_looks_like_a_place_is_credited(said: str) -> None:
    name = said.removesuffix(" Reporter").removesuffix(" Correspondent")
    assert credited(page(f"<p>By {said}</p>")) == ((name,), VERIFIED)


@pytest.mark.parametrize(
    "said", ["Harbor Silt Correspondent", "New York Reporter", "Associated Press Writer"]
)
def test_two_words_and_a_role_never_take_the_place_of_the_metadatas_name(said: str) -> None:
    assert credited(page(f"<p>By {said}</p>", head=PIKE)) == KEPT


@pytest.mark.parametrize(
    ("said", "head", "expected"),
    [
        pytest.param("Mara Quell Reporter", tag("author", "Mara Quell"), (QUELL, VERIFIED), id="one person"),
        pytest.param(
            "Mara Quell Reporter", typed(author={"name": "Dana Pike"}) + tag("author", "Mara Quell"),
            (QUELL, VERIFIED), id="one of its places names her",
        ),
        pytest.param("Mara Quell Reporter", tag("author", SITE), (QUELL, VERIFIED), id="only the site"),
        pytest.param("Mara Quell Reporter", tag("author", "mquell"), (QUELL, VERIFIED), id="only a login"),
        pytest.param("Mara Quell, Reporter", PIKE, (QUELL, MARKED), id="a comma shows a name"),
        pytest.param("Mara Quell", PIKE, (QUELL, MARKED), id="no role"),
        pytest.param("Mara Dean", PIKE, (("Mara Dean",), MARKED), id="a surname that is a role"),
        pytest.param("Mara J. Quell Reporter", PIKE, (("Mara J. Quell",), MARKED), id="an initial"),
        pytest.param(
            "Mara Quell Reporter and Tobin Asher Contributor", PIKE, (BOTH, MARKED), id="two writers"
        ),
    ],
)  # fmt: skip
def test_the_metadata_is_kept_only_beside_two_words_and_a_role(
    said: str, head: str, expected: object
) -> None:
    assert credited(page(f"<p>By {said}</p>", head=head)) == expected


def test_a_line_in_doubt_still_names_the_writer_that_one_place_of_the_metadata_names() -> None:
    head = typed(author={"name": "Dana Pike"}) + tag("author", "Mara Quell")
    under = "<p>By Mara Quell Reporter</p><p>With Tobin Ray</p>"
    assert credited(page(under, head=head)) == (QUELL, MARKED)


@pytest.mark.parametrize(
    ("said", "names"),
    [
        # A role before the name.
        pytest.param("Staff Writer Mara Quell", QUELL, id="a role"),
        pytest.param("STAFF WRITER MARA QUELL", ("MARA QUELL",), id="a role, in capitals"),
        pytest.param("Senior Reporter Mara Lee Quell", ("Mara Lee Quell",), id="a role, three words"),
        pytest.param("Professor Emerita Mara Quell", QUELL, id="a role with its rank after it"),
        pytest.param("Editor-in-Chief Mara Quell", QUELL, id="a role with an in"),
        pytest.param("Reporter Mara Quell, Lecturer", QUELL, id="a role on each side"),
        pytest.param("Harbor News Reporter Mara Quell", QUELL, id="a role with the site"),
        pytest.param("Hong Kong Correspondent Mara Quell", QUELL, id="a role with its place"),
        pytest.param("Staff Writers Mara Quell and Tobin Asher", BOTH, id="a role for two"),
        pytest.param("Reporter Mara Quell and Editor Tobin Asher", BOTH, id="a role each"),
        pytest.param(f"Staff Writer Mara Quell {DAY}", QUELL, id="a role, and a day behind"),
        # A list.
        pytest.param("Mara Quell, Tobin Asher and Linh Le", (*BOTH, "Linh Le"), id="a list of three"),
        pytest.param("Mara Quell, Tobin Asher, and Linh Le", (*BOTH, "Linh Le"), id="a comma before and"),
        pytest.param("Mara Quell, Tobin Asher", BOTH, id="a list of two"),
        pytest.param("Mara Quell, Tobin Asher, Harbor News", BOTH, id="the site behind"),
        pytest.param("Mara Quell, PhD, Tobin Asher, MD", BOTH, id="letters after each"),
        pytest.param("Mara Quell, Staff Writer", QUELL, id="a role behind"),
        pytest.param(f"Mara Quell and Tobin Asher – {DAY}", BOTH, id="a dash and a day behind"),
        # Staff is nobody.
        pytest.param("Mara Quell and Staff", QUELL, id="and Staff"),
        pytest.param("Mara Quell, Tobin Asher and Harbor News Staff", BOTH, id="and the site's staff"),
        # A footnote's star.
        pytest.param("Mara J. Quell*Affiliation", ("Mara J. Quell",), id="a star, a word"),
        pytest.param("Mara Quell* Affiliation", QUELL, id="a star, a space, a word"),
        pytest.param("Mara Quell*, Tobin Asher†", BOTH, id="a mark each"),
        pytest.param("Mara Quell*Affiliation, Tobin Asher†Institute", BOTH, id="a mark and a word each"),
    ],
)  # fmt: skip
def test_only_the_names_of_a_byline_are_credited(said: str, names: tuple[str, ...]) -> None:
    for wrap in A_LINE_AND_MARKS:
        assert credited(page(wrap.format(said))) == (names, VERIFIED)
        assert credited(page(wrap.format(said), head=PIKE))[1] is MARKED


@pytest.mark.parametrize(
    ("said", "name"),
    [
        pytest.param("Editor Dean Quell", "Dean Quell", id="a role that is a first name"),
        pytest.param("District Judge Mara Quell", "Mara Quell", id="a title of two words"),
        pytest.param("Dean Mara Quell", "Mara Quell", id="an office"),
        pytest.param("Professor of Law Mara Quell", "Mara Quell", id="a role that goes on"),
        pytest.param("Mara Quell*Tobin Asher", "Mara Quell", id="a star, another name"),
    ],
)
def test_words_before_a_name_that_read_two_ways_credit_nobody(said: str, name: str) -> None:
    for wrap in A_LINE_AND_MARKS:
        under = wrap.format(said)
        assert credited(page(under)) == NOBODY
        assert credited(page(under, head=PIKE)) == KEPT
        assert credited(page(under, head=tag("author", name))) == ((name,), VERIFIED)


@pytest.mark.parametrize("name", ["Judge Mara Quell", "Ambassador Mara Quell"])
def test_a_title_stays_with_the_full_name_after_it(name: str) -> None:
    for wrap in A_LINE_AND_MARKS:
        assert credited(page(wrap.format(name))) == ((name,), VERIFIED)
        assert credited(page(wrap.format(name), head=PIKE))[1] is MARKED
        assert credited(page(wrap.format(name), head=tag("author", "Mara Quell")))[1] is VERIFIED


@pytest.mark.parametrize("outlet", ["Port City", "Hong Kong", "Harbor Institute", SITE])
def test_a_place_or_the_site_behind_a_comma_is_no_writer(outlet: str) -> None:
    for wrap in A_LINE_AND_MARKS:
        assert credited(page(wrap.format(f"Mara Quell, {outlet}"))) == (QUELL, VERIFIED)


def test_a_list_whose_last_name_is_unclear_credits_nobody() -> None:
    everybody = "".join(tag("citation_author", name) for name in (*BOTH, "Linh Le"))
    for wrap in A_LINE_AND_MARKS:
        under = wrap.format("Mara Quell, Tobin Asher and Linh Le in Port City")
        assert credited(page(under)) == NOBODY
        assert credited(page(under, head=PIKE)) == KEPT
        assert credited(page(under, head=everybody)) == ((*BOTH, "Linh Le"), VERIFIED)


def test_a_marks_second_name_keeps_the_letters_after_it() -> None:
    for wrap in MARKS:
        assert credited(page(wrap.format("Mara Quell and Tobin Asher III"))) == (
            ("Mara Quell", "Tobin Asher III"),
            VERIFIED,
        )


OUTLETS: Final = (
    ["Boston Globe", "Miami Herald", "Chicago Tribune", "Texas Tribune", "Kyiv Independent"]
    + ["Rolling Stone", "Vanity Fair", "Mother Jones", "USA Today", "Ars Technica", "Breaking Defense"]
    + ["Just Security", "Inside Higher Ed", "Associated Press", "The Boston Globe", "New York Post"]
)
SILT_TIDES: Final = ("Mara Quell", "Silt Tides")
"""An outlet that is on no list."""


@pytest.mark.parametrize("outlet", OUTLETS)
def test_an_outlet_behind_a_name_is_no_part_of_it_and_no_second_writer(outlet: str) -> None:
    for wrap in A_LINE_AND_MARKS:
        under = wrap.format(f"Mara Quell, {outlet}")
        assert credited(page(under)) == (QUELL, VERIFIED)
        assert credited(page(under, head=tag("author", "Mara Quell"))) == (QUELL, VERIFIED)
        beside_another = QUELL if wrap == A_LINE_AND_MARKS[0] else ("Dana Pike",)
        assert credited(page(under, head=PIKE)) == (beside_another, MARKED)
        assert credited(page(wrap.format(f"Mara Quell, Tobin Asher, {outlet}"))) == (BOTH, VERIFIED)


@pytest.mark.parametrize("set_off", [" | ", " / ", " - ", " – "])
def test_an_outlet_set_off_from_a_name_is_no_part_of_it(set_off: str) -> None:
    for wrap in A_LINE_AND_MARKS:
        for outlet in ("Boston Globe", "The Associated Press", SITE):
            assert credited(page(wrap.format(f"Mara Quell{set_off}{outlet}"))) == (QUELL, VERIFIED)


@pytest.mark.parametrize("wrap", ["<p>By {}</p>", '<p class="byline">By {}</p>'])
def test_an_outlet_with_a_link_of_its_own_is_no_second_writer(wrap: str) -> None:
    under = wrap.format('<a href="/m">Mara Quell</a>, <a href="/b">Boston Globe</a>')
    assert credited(page(under)) == (QUELL, VERIFIED)
    assert credited(page(under, head=tag("author", "Mara Quell"))) == (QUELL, VERIFIED)


def test_an_outlet_behind_an_and_is_no_second_writer() -> None:
    for wrap in A_LINE_AND_MARKS:
        under = wrap.format("Mara Quell and Boston Globe")
        assert credited(page(under)) == (NOBODY if wrap == A_LINE_AND_MARKS[0] else (QUELL, VERIFIED))
        assert credited(page(under, head=tag("author", "Mara Quell"))) == (QUELL, VERIFIED)


@pytest.mark.parametrize(
    "name", ["Mara Post", "Mara Sun", "Tobin Star", "Mara Ledger", "Linh Daily", "Mara Stone", "Herald Quell"]
)
def test_a_person_with_a_word_of_a_newspapers_name_is_a_second_writer(name: str) -> None:
    for wrap in A_LINE_AND_MARKS:
        assert credited(page(wrap.format(f"Mara Quell, {name}"))) == (("Mara Quell", name), VERIFIED)


@pytest.mark.parametrize("names", [BOTH, SILT_TIDES, (*BOTH, "Linh Le")])
def test_who_stands_only_behind_a_comma_is_not_confirmed_beside_metadata_that_names_the_first_alone(
    names: tuple[str, ...],
) -> None:
    for wrap in A_LINE_AND_MARKS:
        under = wrap.format(", ".join(names))
        assert credited(page(under)) == (names, VERIFIED)
        assert credited(page(under, head=tag("author", "Mara Quell"))) == (names, MARKED)
        assert credited(page(under, head=typed(author={"name": "Mara Quell"}))) == (names, MARKED)
        everybody = "".join(tag("citation_author", name) for name in names)
        assert credited(page(under, head=everybody)) == (names, VERIFIED)
        assert credited(page(under, head=tag("author", names[-1]))) == (names, VERIFIED)


def test_a_comma_is_no_doubt_beside_an_and_or_metadata_that_names_two() -> None:
    three = (*BOTH, "Linh Le")
    two_of_them = "".join(tag("citation_author", name) for name in BOTH)
    for wrap in A_LINE_AND_MARKS:
        with_an_and = wrap.format("Mara Quell, Tobin Asher, and Linh Le")
        assert credited(page(with_an_and, head=tag("author", "Mara Quell"))) == (three, VERIFIED)
        assert credited(page(wrap.format(", ".join(three)), head=two_of_them)) == (three, VERIFIED)


@pytest.mark.parametrize(
    "under",
    [
        pytest.param("<p>By Mara Quell and Tobin Asher</p>", id="a line with an and"),
        pytest.param('<p class="byline">Mara Quell and Tobin Asher</p>', id="a mark with an and"),
        pytest.param(
            '<p>By <a rel="author" href="/m">Mara Quell</a>, <a rel="author" href="/t">Tobin Asher</a></p>',
            id="a mark of his own",
        ),
    ],
)
def test_a_second_writer_whom_more_than_a_comma_shows_is_confirmed(under: str) -> None:
    assert credited(page(under, head=tag("author", "Mara Quell"))) == (BOTH, VERIFIED)


@pytest.mark.parametrize(
    "under",
    [
        '<p>By <a rel="author" href="/x">Harbor Silt Correspondent</a></p>',
        '<p>By <span itemprop="author">Harbor Silt Correspondent</span></p>',
        '<p class="byline">By Harbor Silt Correspondent</p>',
        '<p class="byline">By <a href="/x">Harbor Silt Correspondent</a></p>',
    ],
)
def test_a_mark_with_the_role_in_it_does_not_show_that_two_words_are_a_name(under: str) -> None:
    assert credited(page(under, head=PIKE)) == KEPT


def test_a_mark_that_holds_the_name_alone_shows_that_two_words_before_a_role_are_one() -> None:
    under = '<p>By <a rel="author" href="/m">Mara Quell</a> Contributor</p>'
    assert credited(page(under, head=PIKE)) == (QUELL, VERIFIED)
    elsewhere = '<footer><a rel="author" href="/m">Mara Quell</a></footer>'
    with_its_role = '<p>By <a rel="author" href="/m">Mara Quell Contributor</a></p>'
    assert credited(page(with_its_role, head=PIKE, footer=elsewhere)) == KEPT


def test_what_the_cite_quotes_keeps_the_role_before_the_name() -> None:
    assert cite(page("<p>By Staff Writer Mara Quell</p>")).authors.raw == "By Staff Writer Mara Quell"


# Names in links under the title -----------------------------------------------------------------------


def writer(name: str, folder: str = "authors") -> str:
    return link(name, f"/{folder}/{name.lower().replace(' ', '-')}")


ABOUT_HER: Final = "Mara Quell told the port that the harbor took on silt through the winter. " * 5


@pytest.mark.parametrize(
    ("raw", "names"),
    [
        pytest.param(page(box(writer("Mara Quell"))), QUELL, id="one writer's page"),
        pytest.param(
            page(
                box("May 2026", f"Dr {writer('Mara Quell', 'bios')} and Dr {writer('Tobin Asher', 'bios')}")
            ),
            BOTH,
            id="two, with titles",
        ),
        pytest.param(page(box("Authors", writer("Mara Quell", "people"))), QUELL, id="Authors above"),
        pytest.param(page(box(f"By {writer('Mara Quell', 'people')}")), QUELL, id="By before, any folder"),
        pytest.param(
            page(
                box(writer("Mara Quell", "people"), "Director", writer("Tobin Asher", "people"), "Fellow")
            ),
            BOTH,
            id="any folder, an office under each",
        ),
        pytest.param(
            page(
                box(writer("Mara Quell", "people"), "Deputy Director"),
                after='<div class="author-bio"><p>Mara Quell is deputy director of the port.</p></div>',
            ),
            QUELL,
            id="any folder, and a bio that names her",
        ),
    ],
)  # fmt: skip
def test_links_to_the_writers_own_pages_are_the_byline(raw: bytes, names: tuple[str, ...]) -> None:
    assert credited(raw) == (names, VERIFIED)


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param(page(over=f"<nav><ul><li>{writer('Mara Quell')}</li></ul></nav>"), id="a menu above"),
        pytest.param(page(f"<nav><ul><li>{writer('Mara Quell')}</li></ul></nav>"), id="a menu below"),
        pytest.param(page(box(writer("Mara Quell", "topics"))), id="a topic"),
        pytest.param(page(box(writer("Mara Quell", "people"))), id="a folder that may hold anybody"),
        pytest.param(page(box("May 3, 2026", writer("Mara Quell", "people"))), id="it, beside a date"),
        pytest.param(
            page(box(writer("Mara Quell", "people"), "Director"), after="<p>Mara Quell told us.</p>"),
            id="it, an office, and the article about her",
        ),
        pytest.param(
            page(box(writer("Mara Quell", "people"), "Deputy Director", writer("Tobin Asher", "people"))),
            id="it, an office under one of two",
        ),
        pytest.param(page(box(writer("Mara Quell")), text=ABOUT_HER), id="the article opens about her"),
        pytest.param(page(box(writer("Mara Quell")), title="Mara Quell Wins the Vote"), id="its title too"),
        pytest.param(page(box(link("Harbors", "/topics/harbors") + " " + writer("Mara Quell"))), id="topics"),
        pytest.param(page(box("Topics", writer("Mara Quell"))), id="a label for topics"),
        pytest.param(page(f'<div class="related">{box(writer("Mara Quell"))}</div>'), id="a related box"),
        pytest.param(page(box(OTHER_ARTICLE, writer("Mara Quell"))), id="a related story above"),
        pytest.param(page(box(writer("Mara Quell"), OTHER_ARTICLE)), id="a related story below"),
        pytest.param(page(box(f"By {writer('Mara Quell')}", OTHER_ARTICLE)), id="a related story below, By"),
        pytest.param(page(box(link("Mara Quell", "https://x.example/authors/mara-quell"))), id="elsewhere"),
        pytest.param(page(box(link("Mara Quell", "/authors/harbor-desk"))), id="somebody else's page"),
        pytest.param(page(box(link("Copy Link", "/share/copy-link"))), id="a share link"),
        pytest.param(page(box(f"{writer('Mara Quell')} and", "Tobin Asher")), id="a second, not linked"),
        pytest.param(page(box("Tobin Asher and", writer("Mara Quell"))), id="a first name with no link"),
        pytest.param(page(box(writer("Mara Quell"), "Tobin Asher")), id="a plain name on the next line"),
        pytest.param(page(box(f"Photos by {writer('Mara Quell')}")), id="a photographer"),
        pytest.param(page(box("Reviewed by", writer("Mara Quell"))), id="a reviewer, the label above"),
        pytest.param(page(box(writer("Mara Quell"), "Reviewed by Tobin Asher")), id="the author of the book"),
    ],
)  # fmt: skip
def test_no_other_link_with_a_name_is_the_byline(raw: bytes) -> None:
    assert credited(raw) == NOBODY


def test_two_universities_under_one_suffix_are_two_sites() -> None:
    linked = page(box(link("Mara Quell", "https://www.saltmarsh.ac.uk/authors/mara-quell")))

    assert cite(linked, url="https://www.harbor.ac.uk/work/silt").authors.value is None


# Co-authors --------------------------------------------------------------------------------------------

ASHER_ONLY: Final = tag("author", "Tobin Asher")


def marked(name: str) -> str:
    return f'<a class="author" href="/people/{name[-4:]}">{name}</a>'


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param(
            page(f"<p>By {marked('Mara Quell')} and {marked('Tobin Asher')}</p>"),
            (BOTH, VERIFIED),
            id="a mark for each",
        ),
        pytest.param(
            page("<p>By Mara Quell and Tobin Asher</p>", head=ASHER_ONLY),
            (BOTH, VERIFIED),
            id="the metadata names one",
        ),
        pytest.param(
            page(box(writer("Mara Quell"), writer("Tobin Asher")), head=ASHER_ONLY),
            (BOTH, VERIFIED),
            id="the metadata names one of two linked",
        ),
        pytest.param(
            page(f"<p>By {marked('Mara Quell')} and Tobin Asher</p>"), (BOTH, VERIFIED), id="one mark of two"
        ),
        pytest.param(
            page(f"<p>By {marked('Mara Quell')}, {marked('Tobin Asher')} and TJ</p>"),
            (BOTH, MARKED),
            id="a third that cannot be read",
        ),
        *(
            pytest.param(
                page("<p>By Mara Quell and Tobin Asher</p>" + f"<p>{said} Mara Quell</p>", head=ASHER_ONLY),
                (BOTH, MARKED),
                id=said,
            )
            for said in ("Edited by", "Translated by", "Photos by", "Medically reviewed by")
        ),
        pytest.param(
            page("<p>By Tobias Asher and Mara Quell</p>", head=ASHER_ONLY),
            (("Tobin Asher",), MARKED),
            id="a longer list that may leave the metadata's name out",
        ),
        pytest.param(
            page("".join(f'<p class="author">{name}</p><p>Co-Chair</p>' for name in BOTH)),
            (BOTH, MARKED),
            id="a commission's members",
        ),
        pytest.param(
            page(f"<p>By {marked('Mara Quell')}</p><p>Photos by {marked('Tobin Asher')}</p>"),
            (QUELL, VERIFIED),
            id="a photographer's mark",
        ),
    ],
)
def test_the_longer_list_of_authors_wins_only_when_it_is_whole(
    raw: bytes, expected: tuple[tuple[str, ...], bool]
) -> None:
    assert credited(raw) == expected


def in_two_places(first: Sequence[str], second: Sequence[str]) -> str:
    return typed(author=[{"@type": "Person", "name": name} for name in first]) + "".join(
        tag("citation_author", name) for name in second
    )


@pytest.mark.parametrize("swapped", [False, True], ids=["in this order", "the other way around"])
@pytest.mark.parametrize(
    ("first", "second", "under", "expected"),
    [
        pytest.param(QUELL, BOTH, "", (BOTH, VERIFIED), id="one names both"),
        pytest.param(["M. Quell"], BOTH, "", (BOTH, VERIFIED), id="a name spelled two ways"),
        pytest.param(["Quell, Mara"], BOTH, "", (BOTH, VERIFIED), id="a surname first"),
        pytest.param(QUELL, ["Mara Quell", "Mara Quell"], "", (QUELL, VERIFIED), id="one repeats her"),
        pytest.param(["mquell"], BOTH, "", (BOTH, VERIFIED), id="her login"),
        pytest.param(["MaraQuell"], BOTH, "", (BOTH, VERIFIED), id="her handle"),
        pytest.param(QUELL, BOTH, BY, (BOTH, MARKED), id="and her byline names her alone"),
        pytest.param(QUELL, [*BOTH, "Harbor Desk"], "", (BOTH, VERIFIED), id="a desk beside them"),
        pytest.param(QUELL, ["Mara Quell", "TJ"], "", (("Mara Quell", "TJ"), MARKED), id="no person's name"),
        *(
            pytest.param(QUELL, BOTH, f"<p>{said} Tobin Asher</p>", (BOTH, MARKED), id=said)
            for said in ("Edited by", "Medically reviewed by", "Translated by", "Photos by")
        ),
    ],
)
def test_the_longer_of_two_statements_wins_in_either_order(
    first: Sequence[str], second: Sequence[str], under: str, expected: object, swapped: bool
) -> None:
    head = in_two_places(second, first) if swapped else in_two_places(first, second)
    assert credited(page(under, head=head)) == expected


@pytest.mark.parametrize(
    ("first", "second"),
    [
        pytest.param(QUELL, ["Dana Pike"], id="one each"),
        pytest.param(QUELL, ["Dana Pike", "Tobin Asher"], id="one and two others"),
        pytest.param(BOTH, ["Mara Quell", "Dana Pike"], id="one person in both"),
        pytest.param(QUELL, ["Lena Quell", "Tobin Asher"], id="a surname in both"),
    ],
)
def test_nothing_verifies_when_neither_statement_holds_the_other(
    first: Sequence[str], second: Sequence[str]
) -> None:
    for head in (in_two_places(first, second), in_two_places(second, first)):
        assert credited(page(head=head))[1] is MARKED


def test_a_crowd_of_authors_is_compared_by_spelling() -> None:
    crowd = [f"Ana{a}{b} Zed{a}{b}" for a in "abcdefghijkl" for b in "abcdefghijkl"]
    head = in_two_places(QUELL, [*crowd, "Quell, Mara"])
    assert credited(page(head=head)) == ((*crowd, "Quell, Mara"), VERIFIED)
    assert credited(page(head=in_two_places(QUELL, crowd)))[1] is MARKED


def test_two_marks_beside_the_title_keep_the_one_the_metadata_names_from_verifying() -> None:
    marks = "".join(f'<p class="author">{name}</p>' for name in BOTH)
    assert credited(page(marks, head=typed(author={"name": "Mara Quell"}))) == (BOTH, MARKED)


# Values that were verified and wrong -------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param(
            page(
                "<p>By WAVE Newssource</p><p>May 3, 2026</p><p>By Mara Quell, Tobin Asher, WAVE</p>",
                head=typed(author={"@type": "Person", "name": "WAVE Newssource"}),
            ),
            (BOTH, MARKED),
            id="a news service's account",
        ),
        pytest.param(
            page(
                "<p>Mara Quell and Tobin Asher</p>",
                head=typed(author={"@type": "Person", "name": "Harbor staff reporter"})
                + tag("author", "Mara Quell and Tobin Asher"),
            ),
            (BOTH, VERIFIED),
            id="a role with the paper's name",
        ),
        pytest.param(
            page(
                "<p>Mara Quell</p><p>A guest post by Mara Quell</p>",
                site="Harbor Institute",
                head=typed(author={"@type": "Person", "name": "Harbor Institute"}),
            ),
            (QUELL, VERIFIED),
            id="the publisher of a guest post",
        ),
        pytest.param(
            page(head=typed(author={"@type": "Person", "name": "Harbor staff reporter"})),
            (("Harbor staff reporter",), VERIFIED),
            id="an unsigned story keeps its staff",
        ),
    ],
)
def test_an_author_that_is_no_writer_gives_way_to_the_writers_the_page_names(
    raw: bytes, expected: tuple[tuple[str, ...], bool]
) -> None:
    assert credited(raw) == expected


CHINESE: Final = typed(publisher={"@type": "Organization", "name": "港口時報"})


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param(
            page(site="", head=CHINESE, title_element=f"{TITLE} - Harbor Times",
                 footer="<footer>Copyright © 2026 Harbor Times. All rights reserved.</footer>"),
            ("Harbor Times", VERIFIED), id="its title and its copyright line are in English",
        ),
        pytest.param(page(site="Harbor Times", head=CHINESE), ("Harbor Times", VERIFIED), id="its name is"),
        pytest.param(page(site="", head=CHINESE), ("港口時報", MARKED), id="nothing is"),
        pytest.param(
            page(site="", head=CHINESE, title="港口淤泥上升", text="港" * 200),
            ("港口時報", VERIFIED), id="so is the article",
        ),
    ],
)  # fmt: skip
def test_an_english_pages_publication_is_the_one_it_states_in_english(
    raw: bytes, expected: tuple[str, bool]
) -> None:
    publication = cite(raw).publication
    assert (publication.value, publication.verified) == expected


def test_a_dash_after_the_publications_name_is_no_part_of_it() -> None:
    citation = cite(page(site="Harbor Law Review -", title=f"{TITLE} - Harbor Law Review"))

    assert citation.publication.value == "Harbor Law Review"
    assert citation.title.value == TITLE


def test_a_page_that_names_its_authors_only_under_its_title_says_where_they_were_read() -> None:
    authors = cite(page(BY)).authors
    assert (authors.source, authors.raw) == (CitationFieldSource.BYLINE, "By Mara Quell")
    assert TEXT not in str(authors.raw)
