"""The day a page prints beside its title, and the dates it states for machines (v1-e09-t72).

Each table changes one thing about a page that prints "May 4, 2026" under its title. The first is what
verifies the day. In the others one of the rule's conditions fails, by itself, and the day must not verify:
the cite then shows a marked date, or the one it had without it. Every page is invented, and was retrieved on
October 26, 2026. The rule is the PM's ruling of 2026-12-28, and that on a label before the day v1-e09-t87's
and v1-e09-t91's. A byline's following words are v1-e09-t92's.
"""

from __future__ import annotations

from typing import Final

import pytest
from tests.fixtures.citation.printed_page import TITLE, URL, box, cite, link, page, tag, typed

from debate_core.domain.enums import CitationFieldSource, DatePrecision
from debate_core.integrations.page_metadata import PageMetadata

DAY: Final = "May 4, 2026"
PRINTED: Final = "2026-05-04"
OTHER_DAY: Final = "2026-09-14"
OTHER_ARTICLE: Final = link("Port Strike Enters Its Third Week", "/work/strike")
VERIFIED: Final = True
MARKED: Final = False
SITE_ROOT: Final = "https://www.harbornews.example"


def line(text: str) -> str:
    return f"<p>{text}</p>"


def dated(raw: bytes, url: str = URL, *, library: bool = False) -> tuple[str | None, bool]:
    """The cite's date at the precision it states, and whether it is verified."""
    citation = cite(raw, url=url, reader=PageMetadata() if library else None)
    moment = citation.published_at.value
    if moment is None:
        return None, citation.published_at.verified
    length = {DatePrecision.DAY: 10, DatePrecision.MONTH: 7, DatePrecision.YEAR: 4}
    return (
        moment.isoformat()[: length[citation.published_at_precision]],
        citation.published_at.verified,
    )


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param(page(line(DAY)), id="alone"),
        pytest.param(page(line("4 May 2026")), id="the day first"),
        pytest.param(page(line("2026-05-04")), id="year, month, day"),
        pytest.param(page(line("Monday, May 4, 2026, 10:45 AM EDT")), id="a weekday and a time"),
        pytest.param(page(line("Published on May 4th, 2026")), id="Published"),
        pytest.param(page(line("Date: 4 May 2026 | 5 min read")), id="Date, and a reading time"),
        pytest.param(page(line("By Mara Quell | May 4, 2026")), id="after its author"),
        pytest.param(page(line("May 4, 2026 by Mara Quell and Tobin Asher")), id="before its authors"),
        # A name that runs into it (v1-e09-t91)
        *(
            pytest.param(page(line(said)), id=said)
            for said in (
                f"By Mara Quell{DAY}",
                f"ByMara Quell{DAY}",
                "By Mara Quell4 May 2026",
                "By Mara Quell2026-05-04",
                f"By Mara QuellMonday, {DAY}",
                f"By Mara QuellPublished {DAY}",
                f"By Mara Quell and Tobin AsherPosted on {DAY}",
                "BY MARA QUELLMAY 4, 2026",
                f"By Mara McQuell{DAY}",
            )
        ),
        # Words after its name, after a space (v1-e09-t92)
        *(
            pytest.param(page(line(said)), id=said)
            for said in (
                f"By Mara Quell Published {DAY}",
                f"By Mara Quell Staff Writer {DAY}",
                f"By Mara Quell (Staff Writer) | {DAY}",
                f"By Mara Quell and Tobin Asher Staff Writers Published {DAY}",
                f"By Mara Dean | {DAY}",
                f"By Mara Lee Quell {DAY}",
                f"By Mara Lee Quell Published {DAY}",
                f"{DAY} By Mara Quell Staff Writer",
                f"{DAY} By Mara Quell and Tobin Asher Professor of Ports",
                f"{DAY} | By Mara Quell",
            )
        ),
        pytest.param(page(over=line(DAY)), id="above the title"),
        pytest.param(page(over=line(DAY) + line("Harbors")), id="two lines above"),
        pytest.param(page(box(DAY, "Updated May 9, 2026")), id="an update under it"),
        pytest.param(page(box(DAY, f"Posted {DAY}")), id="printed twice"),
        pytest.param(
            page(box(DAY, link("Available in Arabic (PDF)", "/work/silt-ar.pdf"))), id="over its own file"
        ),
        pytest.param(page(line(DAY), head=typed(dateCreated="2026-04-29")), id="its record was made before"),
        pytest.param(page(line(DAY), head=tag("dc.date", "5/4/2026 1:21 AM")), id="a form nobody can read"),
        pytest.param(page(line(DAY), head=tag("dc.date", "04/05/2026")), id="that form, the day first"),
        pytest.param(page(line(DAY), head=tag("citation_date", "2026/05")), id="its month for machines"),
        pytest.param(page(line(DAY), head=tag("dc.date.modified", "2026-05-09")), id="changed later"),
        # What stands on the line before it is no label
        *(
            pytest.param(page(box(before, DAY)), id=before)
            for before in (
                "Published",
                "First published",
                "Posted on:",
                "Date of publication",
                "By Mara Quell",
                "By Mara QuellStaff Writer",
                "By Mara Quell Staff Writer",
                "By Mara Quell Metro Reporter",
                "By Harbor Fisheries Council",
            )
            + ("By Harbor News Staff", "News", "Opinion / Analysis", "Harbor News")
            + ("5 min read", "Photo credit: Tobin Asher", "Share", "Volume 9, Issue 3", TITLE)
        ),
        pytest.param(
            page(box("Mara Quell, Low Water Weekly", DAY), head=tag("author", "Mara Quell")), id="an outlet"
        ),
        pytest.param(
            page(box("Essay by Mara Quell", DAY), head=tag("author", "Mara Quell")), id="Essay by its author"
        ),
        pytest.param(page(box("Mara Quell", "Port Correspondent", DAY)), id="the author's role"),
        pytest.param(page(box("Due Quell", DAY), head=tag("author", "Due Quell")), id="an odd stated name"),
        # The page shows that a name is its writer's (v1-e09-t91)
        pytest.param(page(box("Mara Quell", DAY), head=tag("author", "Mara Quell")), id="a name in a tag"),
        pytest.param(page(box("Mara Quell", DAY, "By Mara Quell")), id="a name a byline gives"),
        pytest.param(page(box(link("Mara Quell", "/authors/mara-quell"), DAY)), id="a link to her own page"),
        pytest.param(
            page(box(link("Mara Quell", "/authors/m-quell"), DAY), text="Quell saw the silt. " * 10),
            id="a link to her own page, when the text names her too",
        ),
        pytest.param(page(f'<p class="author">Mara Quell</p>{line(DAY)}'), id="a mark"),
        pytest.param(
            page(box('<i class="byline">Tobin Asher</i>', '<i itemprop="author">Mara Quell</i>', DAY)),
            id="a mark under another's",
        ),
        pytest.param(page(box('<a rel="author" href="/x">Mara Quell</a>', DAY)), id="rel=author"),
        pytest.param(page(box('<span itemprop="author">Mara Quell</span>', DAY)), id="itemprop=author"),
        pytest.param(
            page(box("Port Policy", DAY), head=tag("article:section", "Port Policy")), id="a tagged section"
        ),
        pytest.param(
            page(box("Port Policy", DAY), head=typed(articleSection=["Port Policy"])), id="a typed section"
        ),
        pytest.param(
            page(box("Port Policy", DAY), footer=f"<nav>{link('Port Policy', '/x')}</nav>"), id="a menu's"
        ),
        pytest.param(page(box(link("Port Policy", "/port-policy/"), DAY)), id="a link to its own folder"),
        pytest.param(
            page(
                box("How the port lost its boats", DAY),
                head=tag("description", "How the port lost its boats."),
            ),
            id="its description",
        ),
        pytest.param(page(box("Permit lapses", "|", "Published", DAY)), id="a label further up"),
        pytest.param(page(box("Permit lapses", f"Published {DAY}")), id="a label, and Published on its line"),
        pytest.param(page(box("Permit lapses", f"By Mara Quell | {DAY}")), id="a label over its byline"),
        pytest.param(page(line(DAY) + box("Permit lapses", DAY)), id="under the title too"),
    ],
)
def test_a_day_printed_beside_the_title_verifies(raw: bytes) -> None:
    citation = cite(raw)
    assert dated(raw) == (PRINTED, VERIFIED)
    assert citation.published_at.source is CitationFieldSource.BYLINE


def test_a_day_beside_a_place_and_a_role_is_read_as_beside_a_writer() -> None:
    assert dated(page(line(f"By Hong Kong Correspondent {DAY}"))) == (PRINTED, True)


@pytest.mark.parametrize("path", ["/2026/05/silt", "/2026/silt", "/2026/may/04/silt", "/silt-may-4-2026"])
def test_an_address_that_says_the_same_leaves_it_verified(path: str) -> None:
    assert dated(page(line(DAY)), SITE_ROOT + path) == (PRINTED, VERIFIED)


@pytest.mark.parametrize(
    "raw",
    [
        # Where it stands
        pytest.param(page(after=line(DAY)), id="after the text"),
        pytest.param(page(over=line(DAY) + line("Harbors") + line("Ports")), id="three lines above"),
        pytest.param(page(line("Harbors") * 10 + line(DAY)), id="eleven lines below"),
        pytest.param(page(box(OTHER_ARTICLE, DAY)), id="under another article's title"),
        pytest.param(page(line(OTHER_ARTICLE) + line("Harbors") + line(DAY)), id="further under it"),
        pytest.param(page(box(DAY, OTHER_ARTICLE)), id="over another article's title"),
        pytest.param(page(f'<div class="related">{line(DAY)}</div>'), id="in a related box"),
        # What its line says
        pytest.param(page(line("The harbor closed on May 4, 2026")), id="in a sentence"),
        pytest.param(page(line("5/4/2026")), id="in numbers that read two ways"),
        pytest.param(page(line("May 4, 2026 – May 6, 2026")), id="two days on a line"),
        pytest.param(page(line("By the Harbor Desk in Port City | May 4, 2026")), id="with no author"),
        # Its label
        pytest.param(page(line(f"Updated {DAY}")), id="Updated"),
        pytest.param(page(box("Last updated:", DAY)), id="Updated on the line before"),
        pytest.param(page(box("Last modified", DAY)), id="Modified on the line before"),
        pytest.param(page(box("Transcript", DAY)), id="Transcript on the line before"),
        pytest.param(page(box("Event date", DAY)), id="Event on the line before"),
        pytest.param(page(box("Member since", DAY)), id="Since on the line before"),
        *(
            pytest.param(page(line(f"By Mara Quell{label} {DAY}")), id=f"{label}, run into her name")
            for label in ("Updated", "Last updated:", "Modified", "Expires", "Staff WriterUpdated")
        ),
        pytest.param(page(line(f"BY MARA QUELLUPDATED {DAY}")), id="Updated, in capitals"),
        # After her name and a space (v1-e09-t92)
        *(
            pytest.param(page(line(f"By Mara Quell {label} {DAY}")), id=f"{label}, after her name")
            for label in ("Updated", "Modified", "Staff Writer Updated", "Harbor News Updated")
        ),
        pytest.param(page(line(f"By Mara Quell, Staff Writer Updated {DAY}")), id="after a comma and a role"),
        pytest.param(page(line(f"By Mara Lee Quell Updated {DAY}")), id="Updated, after three words"),
        pytest.param(page(line(f"Updated {DAY} | By Mara Quell")), id="Updated, before By"),
        pytest.param(page(line(f"By Mara Quell Staff Writer Expires {DAY}")), id="a label after her role"),
        pytest.param(page(line(f"By Mara Quell Professor of Ports {DAY}")), id="after a role that goes on"),
        pytest.param(page(line(f"By Dana DeUpdated {DAY}")), id="Updated, after a name's beginning"),
        # Another day
        pytest.param(page(box(DAY, "May 9, 2026")), id="two days printed"),
        pytest.param(page(line(DAY), head=tag("dc.date.modified", "2026-05-04")), id="its last change"),
        # The day it was fetched, and later
        pytest.param(page(over=line("October 26, 2026")), id="today, above the title"),
        pytest.param(page(line("October 27, 2026")), id="after it was fetched"),
        # A day something else happened
        pytest.param(page(line(DAY), head=typed(**{"@type": "BusinessEvent"})), id="typed as an event"),
        pytest.param(page(line(DAY), head=tag("og:type", "event")), id="tagged as an event"),
        pytest.param(page(box("Full Committee Hearing", DAY)), id="Hearing on the line before"),
        pytest.param(page(box("Remarks to the Port Board", DAY)), id="Remarks on the line before"),
        pytest.param(page(box("Delivered in Port City", DAY)), id="Delivered on the line before"),
        pytest.param(page(box("Recorded", DAY)), id="Recorded on the line before"),
        pytest.param(
            page(line(DAY), title="Remarks on Silt in the Harbor"), id="Remarks in the title before it"
        ),
        pytest.param(page(line(f"Recorded {DAY}")), id="Recorded on its line"),
    ],
)
def test_a_day_that_may_not_be_its_publication_is_not_read(raw: bytes) -> None:
    assert dated(raw) == (None, MARKED)


@pytest.mark.parametrize(
    "label",
    [
        "Comments due",
        "Deadline",
        "Effective date",
        "When",
        "Expires",
        "Reprinted from Low Water",
        "Doors Open",
    ]
    + ["Reprinted from the Harbor Review, where a longer form of it first ran in the spring of"]
    + ["Permit lapses", "Hatch count", "Permit Lapses in Port", "By", "By Mail", "Approved by Mara Quell"]
    + ["Town Hall", "Oral Argument", "Permit Lapses", "TOWN HALL", "Mara Quell"]
    + ["By Mara QuellUpdated", "By Mara Quell | Updated", "By Mara QuellDeadline"]
    + ["By Mara QuellStaff WriterUpdated"]
    + ["Mara Quell, due", "The dredgers must send the port every form that it asks for no later than:"],
)
def test_a_day_under_a_label_that_is_not_publication_is_shown_and_marked(label: str) -> None:
    """No list holds "Permit lapses" or "Town Hall", and nothing shows whose name "Mara Quell" is."""
    for raw in (
        page(box(label, DAY)),
        page(over=box(label, DAY)),
        page(box(f"{label}", "|", DAY)),
    ):
        assert dated(raw) == (PRINTED, MARKED)


@pytest.mark.parametrize(
    "label", ["Comments due", "Deadline", "Effective date", "When", "Expires", "Permit lapses"]
)
def test_a_label_on_the_days_own_line_leaves_it_unread(label: str) -> None:
    for said in (f"{label} {DAY}", f"{label}: {DAY}", f"{label} | {DAY}"):
        assert dated(page(line(said))) == (None, MARKED)


@pytest.mark.parametrize(
    "raw",
    [
        pytest.param(
            page(box("Deadlines", DAY), footer=f"<nav>{link('Deadlines', '/deadlines')}</nav>"), id="a menu's"
        ),
        pytest.param(page(box("Port Policy", DAY)), id="a section that nothing shows to be one"),
        pytest.param(page(box("Permit lapses", DAY, DAY)), id="a label over the day printed twice"),
        pytest.param(
            page(box("Approved by Mara Quell", DAY), head=tag("author", "Mara Quell")),
            id="Approved by its author",
        ),
        pytest.param(page(box("Reprinted from Low Water", f"Published {DAY}")), id="the first print's day"),
        pytest.param(page(box("By Mara Quell", "Town Hall", DAY)), id="a label under the byline"),
        pytest.param(page(box("Town Hall", DAY), head=tag("author", "Mara Quell")), id="another's name"),
        pytest.param(page(box("Town Hall", "Harbor Institute", DAY)), id="an institution under a label"),
        pytest.param(page(box(link("Town Hall", "/events/7"), DAY)), id="a link to no writer's page"),
        pytest.param(
            page(box("Town Hall", "City Manager", DAY), text="The town met in its hall. " * 10),
            id="words the page writes small, over a role",
        ),
    ],
)
def test_a_line_that_may_be_a_label_holds_the_day_back(raw: bytes) -> None:
    assert dated(raw) == (PRINTED, MARKED)


def test_a_day_held_back_does_not_take_the_place_of_the_day_the_page_states() -> None:
    held = box("Comments due", DAY)
    assert dated(page(held, head=tag("dc.date", PRINTED))) == (PRINTED, VERIFIED)
    assert dated(page(held, head=tag("dc.date", OTHER_DAY))) == (OTHER_DAY, MARKED)


def test_the_day_it_was_fetched_verifies_under_the_title() -> None:
    assert dated(page(line("October 26, 2026"))) == ("2026-10-26", VERIFIED)


def test_a_papers_copy_on_arxiv_prints_the_day_it_was_built() -> None:
    assert dated(page(line(DAY)), "https://arxiv.org/html/2605.01234v1") == (None, MARKED)


@pytest.mark.parametrize(
    ("raw", "path", "shown"),
    [
        pytest.param(page(line(DAY), head=tag("dc.date", "9/14/2026 1:21:08 AM")), "", PRINTED, id="refused"),
        pytest.param(page(line(DAY), head=tag("publish_date", "9/14/2026")), "", PRINTED, id="another tag"),
        pytest.param(page(line(DAY), head=tag("citation_date", "2026/03")), "", PRINTED, id="a month"),
        pytest.param(page(line(DAY), head=tag("citation_date", "2025")), "", PRINTED, id="a year"),
        pytest.param(
            page(line(f'<time datetime="{OTHER_DAY}">{DAY}</time>')), "", PRINTED, id="under its own words"
        ),
        pytest.param(page(line(DAY)), "/2026/09/silt", PRINTED, id="its address's month"),
        pytest.param(page(line(DAY)), "/2025/silt", PRINTED, id="its address's year"),
        pytest.param(page(line(DAY)), "/20260914/silt", PRINTED, id="its address's day, run together"),
        pytest.param(page(line(DAY)), "/silt-september-14-2026", PRINTED, id="its address's day, in words"),
        pytest.param(page(line(DAY)), "/2026/09/14/silt", OTHER_DAY, id="its address's day"),
        pytest.param(page(line(DAY), head=typed(datePublished=OTHER_DAY)), "", OTHER_DAY, id="typed"),
        pytest.param(
            page(line(DAY), head=tag("article:published_time", OTHER_DAY)), "", OTHER_DAY, id="tagged"
        ),
    ],
)
def test_nothing_verifies_when_two_dates_disagree(raw: bytes, path: str, shown: str) -> None:
    """The cite shows the machine's whole day where the page states one in a form that reads one way, and the
    printed day otherwise."""
    assert dated(raw, SITE_ROOT + path if path else URL) == (shown, MARKED)


@pytest.mark.parametrize(
    "stated", ["2026-05-04", "2026-05-04T22:30:00-04:00", "2026-05-05T02:30:00Z", "4 May 2026"]
)
def test_a_typed_day_that_agrees_stays_verified(stated: str) -> None:
    citation = cite(page(line(DAY), head=typed(datePublished=stated)))
    assert (citation.published_at.verified, citation.published_at.source) == (
        VERIFIED,
        CitationFieldSource.JSON_LD,
    )


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param(page(head=tag("dc.date", "2016/04")), "2016-04", id="2016/04"),
        pytest.param(page(head=tag("dc.date", "2016-04")), "2016-04", id="2016-04"),
        pytest.param(
            page(line('<time datetime="2016-04">April 2016</time>')), "2016-04", id="a time element"
        ),
        pytest.param(page(head=tag("dc.date", "4/8/2016 1:41:46 PM")), None, id="reads two ways"),
        pytest.param(
            page(head=tag("dc.date", "Thu, 06/02/2016 - 12:00")), None, id="reads two ways, a weekday"
        ),
        pytest.param(page(head=tag("dc.date", "1/18/2023 1:21:08 AM")), None, id="refused, one reading"),
        pytest.param(
            page(line(DAY), head=tag("dc.date", "1/18/2023 1:21:08 AM")),
            PRINTED,
            id="refused, and a printed day",
        ),
        pytest.param(page(line('<time datetime="2016-04-08">Then</time>')), "2016-04-08", id="a whole day"),
    ],
)
def test_the_date_library_adds_no_day_the_page_does_not_state(raw: bytes, expected: str | None) -> None:
    assert dated(raw, library=True) == (expected, MARKED)


UPLOADED: Final = '<time datetime="2019-11-05">November 5, 2019</time>'
"""A later day the date library finds outside the page's own title lines."""


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param(
            page(line("Spring 2009"), head=tag("bepress_citation_date", "2009"), footer=UPLOADED),
            "2009",
            id="a repository's year",
        ),
        pytest.param(
            page(line("Spring 2009"), head=tag("dc.date", "2009"), footer=UPLOADED), "2009", id="a year"
        ),
        pytest.param(
            page(line("August 2010"), head=tag("dc.date", "2010-08"), footer=UPLOADED),
            "2010-08",
            id="a month",
        ),
        pytest.param(
            page(head=tag("dc.date", "2009"), footer=UPLOADED), "2019-11-05", id="a year not printed"
        ),
        pytest.param(
            page(line("Copyright © 2009"), head=tag("dc.date", "2009"), footer=UPLOADED),
            "2019-11-05",
            id="a year in the copyright line alone",
        ),
    ],
)
def test_a_year_or_month_the_page_states_and_prints_is_its_date(raw: bytes, expected: str) -> None:
    assert dated(raw, library=True) == (expected, MARKED)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        pytest.param(page(), None, id="not printed"),
        pytest.param(page(line("August 2010")), "2010-08", id="printed"),
        pytest.param(page(line("Working paper, 2010")), "2010-08", id="its year printed"),
        pytest.param(page(line("8.03.2010")), "2010-08", id="printed in numbers"),
        pytest.param(page(line("Copyright © August 2010")), None, id="in the copyright line alone"),
        pytest.param(page(line("August 2011")), None, id="another year printed"),
    ],
)
def test_a_month_in_the_address_is_the_date_only_when_the_page_prints_its_year(
    raw: bytes, expected: str | None
) -> None:
    assert dated(raw, SITE_ROOT + "/2010/08/silt") == (expected, MARKED)
