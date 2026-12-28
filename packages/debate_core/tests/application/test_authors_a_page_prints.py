"""Who a cite credits from what a page prints under its title (v1-e09-t72; the PM's ruling of 2026-12-28).

Every page is invented. A line that may verify an author is one a reader could mean nothing else by, so most
of these pages must not: the names are then used and marked, or not used at all. A line that takes the place
of an account or of a typed organization is tested where those are (`test_an_account_is_not_an_author.py`,
`test_credited_authors.py`).
"""

from __future__ import annotations

from typing import Final

import pytest
from tests.fixtures.citation.printed_page import SITE, TEXT, TITLE, box, cite, link, page, tag, typed

from debate_core.domain.enums import CitationFieldSource
from debate_core.retrieval.person_names import reads_as_a_person

QUELL: Final = ("Mara Quell",)
BOTH: Final = ("Mara Quell", "Tobin Asher")
BY: Final = "<p>By Mara Quell</p>"
OTHER_ARTICLE: Final = link("Tides Fall Again in the Lower Bay", "/2026/tides")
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
        # A further name stands with it.
        pytest.param(page("<p>By Mara Quell | Tobin Asher</p>"), id="a second name after a bar"),
        pytest.param(page("<p>By Mara Quell · Tobin Asher</p>"), id="a second name after a dot"),
        pytest.param(page("<p>By Mara Quell / Tobin Asher</p>"), id="a second name after a slash"),
        pytest.param(page("<p>By Mara Quell - Tobin Asher</p>"), id="a second name after a dash"),
        pytest.param(
            page("<p>By Mara Quell | May 3, 2026 | Tobin Asher</p>"), id="a second name after a date"
        ),
        pytest.param(page(BY + "<p>By Tobin Asher</p>"), id="a second line with By"),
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
