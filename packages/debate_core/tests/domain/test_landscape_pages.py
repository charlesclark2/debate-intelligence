"""The landscape pages' rules (`v1-e39-t17`): bundle keys, the newest bundle, anchors and links.

Every expectation is written by hand. The pages' own tests, in `packages/debate_api/tests`, run the
same rules through the app over a moto bucket.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from itertools import product
from pathlib import Path

import pytest

from debate_core.application.ports.evidence_store import ObjectInfo
from debate_core.application.tub.landscape_pages import (
    PublishedBundle,
    landscape_topics,
    newest_bundles,
    published_bundles,
)
from debate_core.domain.landscape_pages import (
    REPORT_FILE,
    SCHOOL_VIEW_FILE,
    Anchors,
    BundleFile,
    LandscapeLink,
    bundle_file,
    heading_anchor,
    is_position_id,
    landscape_link,
)
from debate_core.domain.landscape_topics import TOPIC_ROW_BYTES, past_seasons, report_topic

AT = datetime(2026, 10, 21, 6, 0, tzinfo=UTC)


@pytest.mark.parametrize(
    ("key", "expected"),
    [
        (
            "reports/landscape/hspolicy26/2026-10-20/report.md",
            BundleFile("hspolicy26", date(2026, 10, 20), "report.md"),
        ),
        (
            "reports/landscape/hspolicy26/2026-10-20/schools.md",
            BundleFile("hspolicy26", date(2026, 10, 20), "schools.md"),
        ),
        ("reports/landscape/hspolicy26/2026-10-20/nested/report.md", None),
        ("reports/landscape/hspolicy26/report.md", None),
        ("reports/landscape/HSPolicy26/2026-10-20/report.md", None),
        ("reports/landscape/hspolicy26/2026-13-40/report.md", None),
        ("reports/landscape/hspolicy26/20261020/report.md", None),
        ("reports/landscape/hspolicy26/2026-10-20/", None),
        ("reports/tub/search/2026-10-20/report.md", None),
        ("xreports/landscape/hspolicy26/2026-10-20/report.md", None),
    ],
)
def test_a_bundle_file_is_read_from_its_key_or_not_at_all(key: str, expected: BundleFile | None) -> None:
    assert bundle_file(key) == expected


def info(key: str) -> ObjectInfo:
    return ObjectInfo(key=f"reports/landscape/{key}", size=10, last_modified=AT)


def test_the_newest_bundle_is_the_newest_snapshot_holding_a_report_and_its_own_school_view_only() -> None:
    listing = (
        info("hspolicy26/2026-10-13/report.md"),
        info("hspolicy26/2026-10-13/schools.md"),
        info("hspolicy26/2026-10-20/report.md"),
        info("hspolicy26/2026-10-27/schools.md"),
        info("hspolicy26/2026-10-27/positions.csv"),
        info("hsld26/2026-10-19/report.md"),
        info("hsld26/2026-10-19/schools.md"),
        info("pfapril26/2026-10-19/schools.md"),
        info("hsld26/unreadable/report.md"),
    )

    newest = newest_bundles(listing)

    assert sorted(newest) == ["hsld26", "hspolicy26"]
    # 2026-10-27 has no report.md, so its upload is not finished: 2026-10-20 is the newest bundle,
    # and 2026-10-13's school view is not shown in place of the one 2026-10-20 does not hold.
    assert newest["hspolicy26"].snapshot == date(2026, 10, 20)
    assert newest["hspolicy26"].school_view is None
    assert newest["hsld26"].school_view == info("hsld26/2026-10-19/schools.md")


@pytest.mark.parametrize(
    ("text", "anchor"),
    [
        ("Affirmative positions", "affirmative-positions"),
        (
            "Counterplan texts, alternatives and roles of the ballot",
            "counterplan-texts-alternatives-and-roles-of-the-ballot",
        ),
        ("Affirmative side: Affs", "affirmative-side-affs"),
        ("Birch-Hollow", "birch-hollow"),
        ("  St. Mary's  ", "st-marys"),
        ("Ashgrove <script>alert(3)</script>", "ashgrove-scriptalert3script"),
        ("Écoles Unies", "écoles-unies"),
        ("!!!", "section"),
    ],
)
def test_a_headings_anchor_is_githubs(text: str, anchor: str) -> None:
    assert heading_anchor(text) == anchor


def test_a_repeated_anchor_on_a_page_takes_two_then_three() -> None:
    anchors = Anchors()

    assert [anchors.add(text) for text in ("Birch Hollow", "Birch-Hollow", "birch hollow", "Oak")] == [
        "birch-hollow",
        "birch-hollow-2",
        "birch-hollow-3",
        "oak",
    ]
    assert "birch-hollow-2" in anchors and "birch-hollow-4" not in anchors


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("invented-da", True),
        ("cap-k", True),
        ("Cap-K", False),
        ("cap k", False),
        ("cap--k", False),
        ("", False),
    ],
)
def test_a_position_page_is_addressed_by_a_position_id_only(text: str, expected: bool) -> None:
    assert is_position_id(text) is expected


@pytest.mark.parametrize(
    ("href", "team_pages", "expected"),
    [
        ("#overviews", False, LandscapeLink.SAME_PAGE),
        ("#nowhere", False, None),
        ("https://opencaselist.com/hspolicy26/Ashgrove/AB", True, LandscapeLink.TEAM_PAGE),
        ("https://opencaselist.com/hspolicy26/Ashgrove/AB", False, None),
        ("https://opencaselist.com/hsld26/Ashgrove/AB", True, None),
        ("https://opencaselist.com/hspolicy26/Birch%20Hollow/CD", True, None),
        ("https://opencaselist.com/hspolicy26/Ashgrove/AB/", True, None),
        ("https://opencaselist.com/hspolicy26/Ashgrove/AB?next=x", True, None),
        ("https://opencaselist.com/hspolicy26/Ashgrove/AB#rounds", True, None),
        ("https://opencaselist.com/hspolicy26/UNKNOWN/AB", True, None),
        ("http://opencaselist.com/hspolicy26/Ashgrove/AB", True, None),
        ("https://opencaselist.com.evil.example/hspolicy26/Ashgrove/AB", True, None),
        ("https://evil.example/", True, None),
        ("/landscape/hspolicy26", True, None),
        ("javascript:alert(1)", True, None),
        ("", True, None),
    ],
)
def test_a_link_is_a_same_page_heading_a_checked_team_page_or_text(
    href: str, team_pages: bool, expected: LandscapeLink | None
) -> None:
    anchors = Anchors()
    anchors.add("Overviews")

    assert landscape_link(href, caselist="hspolicy26", anchors=anchors, team_pages=team_pages) is expected


# --------------------------------------------------------------------------------------------
# Topics (`v1-e39-t39`)
# --------------------------------------------------------------------------------------------

GOLDEN_REPORT = (
    Path(__file__).resolve().parents[4] / "tests" / "fixtures" / "landscape" / "golden" / "report.md"
)
FACTS = "# A report\n\n## About this report\n\n| | |\n|---|---|\n| Caselist | synthld26 |\n"


def test_a_reports_topic_is_read_from_the_table_of_facts_the_renderer_writes() -> None:
    assert report_topic(GOLDEN_REPORT.read_bytes()[:TOPIC_ROW_BYTES]) == "synthetic-policy-topic"


@pytest.mark.parametrize(
    "start",
    [
        pytest.param(f"{FACTS}| Topic | ld-comets |".encode(), id="cut before the row's line ends"),
        pytest.param(f"{FACTS}| Topic | ld-com".encode(), id="cut inside the id"),
        pytest.param(f"{FACTS}| Topic | ld-comets | caf\u00e9".encode()[:-1], id="cut inside a character"),
        pytest.param(f"{FACTS}\n| Topic | ld-comets |\n".encode(), id="in a second table"),
        pytest.param(
            f"{FACTS}\nWords.\n\n# Negative\n\n| Topic | ld-comets |\n".encode(), id="further down the text"
        ),
        pytest.param(b"# A report\n\n| | |\n|---|---|\n| Topic | ld-comets |\n", id="in a table above it"),
        pytest.param(f"{FACTS}| Topic | LD Comets |\n".encode(), id="not an id"),
        pytest.param(b"", id="empty"),
    ],
)
def test_a_row_that_is_cut_off_or_in_another_table_names_no_topic(start: bytes) -> None:
    assert report_topic(start) is None


def test_a_character_cut_in_half_after_the_row_does_not_lose_it() -> None:
    start = f"{FACTS}| Topic | ld-comets |\n| Coach | caf\u00e9".encode()[:-1]

    assert report_topic(start) == "ld-comets"


def test_a_past_season_is_one_with_a_later_one_of_the_same_letters() -> None:
    assert past_seasons(["hsld26", "hsld27", "hspolicy26", "openev"]) == {"hsld26"}
    assert past_seasons(["hsld25", "hsld27", "hsld26"]) == {"hsld25", "hsld26"}


def test_every_arrangement_of_four_weeks_gives_each_topics_latest_report_and_its_own_school_view() -> None:
    """Each week is empty, an unfinished upload, or a report on A, B or no readable topic, with or without its
    school view: 4,096 buckets, two topics each. An older week never stands in for a deleted school view."""
    days = [date(2026, 11, 3) + timedelta(weeks=week) for week in range(4)]
    reports = [(topic, view) for topic in ("a-topic", "b-topic", None) for view in (True, False)]
    checks = 0
    for weeks in product([None, "views alone", *reports], repeat=4):
        listing: list[ObjectInfo] = []
        stored: dict[date, tuple[str | None, bool]] = {}
        for day, week in zip(days, weeks, strict=True):
            if isinstance(week, tuple):
                stored[day] = week
                listing.append(info(f"synthld26/{day}/{REPORT_FILE}"))
            if week == "views alone" or (isinstance(week, tuple) and week[1]):
                listing.append(info(f"synthld26/{day}/{SCHOOL_VIEW_FILE}"))

        def topic_of(
            bundle: PublishedBundle, stored: dict[date, tuple[str | None, bool]] = stored
        ) -> str | None:
            return stored[bundle.snapshot][0]

        found = landscape_topics(published_bundles(tuple(listing)), topic_of)
        newest = max(stored, default=None)
        now = None if newest is None else stored[newest][0]
        assert [one.snapshot for one in found.current] == ([] if newest is None else [newest])
        for topic in ("a-topic", "b-topic"):
            last = max((day for day in stored if stored[day][0] == topic), default=None)
            got = found.find("synthld26", topic)
            checks += 1
            if last is None or now is None:
                assert got is None, weeks
                continue
            assert got is not None, weeks
            assert (got.snapshot, got.ended, got.has_school_view) == (last, topic != now, stored[last][1]), (
                weeks
            )
            view = got.published.school_view
            assert view is None or view.key == f"reports/landscape/synthld26/{last}/{SCHOOL_VIEW_FILE}", weeks
    assert checks == 8192
