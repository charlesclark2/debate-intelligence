"""Each earlier topic's last report, as a member sees it (`v1-e39-t39`).

The bundles are made up in `conftest.py`: `synthld26` is on Lanterns, and Comets and Tides came before it.
Comets has two reports, so its older one, Oldmarsh's, must never be seen. How the shelf reads and holds them
is `packages/debate_core/tests/application/tub/test_landscape_pages_shelf.py`'s.
"""

from __future__ import annotations

import json
import logging
import re
from datetime import timedelta
from typing import Any, Final

import pytest

from debate_core.arguments.landscape.pages import render_school_view
from debate_core.domain.landscape_pages import PAGE_BUDGET, PAGE_FRAME_ALLOWANCE, POSITION_PAGE_LIMIT

from .test_landscape_pages import links_in, long_headings_view, main_of

COMETS: Final = "/landscape/synthld26/topics/ld-2026-nov-dec-comets"
TIDES: Final = "/landscape/synthld26/topics/ld-2026-sep-oct-tides"
LANTERNS: Final = "/landscape/synthld26/topics/ld-2027-jan-feb-lanterns"
COMETS_LAST: Final = "reports/landscape/synthld26/2026-12-01"
ENDED: Final = (
    '<p class="notice">This topic has ended. This is the last report on it, through 2026-12-01.</p>'
)
TODAYS: Final = (
    "/landscape/synthld26",
    "/landscape/synthld26/report/affirmative",
    "/landscape/synthld26/schools",
    "/landscape/synthld26/schools/newmoor",
    "/landscape/synthld26/schools/newmoor/qx",
    "/landscape/synthld26/positions/comet-aff",
)
MANY_ROWS: Final = 3000
"""Enough rows of other schools to put a position on more than two pages."""
INTRODUCTION: Final = (
    "What teams disclosed reading on each topic, from the last weekly report on it. For the team only."
)


@pytest.fixture
def make_world(make_landscape_world: Any, landscape_store: Any) -> Any:
    def made(files: dict[str, bytes]) -> Any:
        world = make_landscape_world(landscape_objects=landscape_store(files))
        world.signed_in_student()
        return world

    return made


@pytest.fixture
def world(make_world: Any, earlier_topic_files: Any) -> Any:
    return make_world(earlier_topic_files())


def main(world: Any, path: str, status: int = 200) -> str:
    response = world.browser.get(path)
    assert response.status_code == status, (path, response.status_code)
    return main_of(response.text)


def items(html: str) -> list[str]:
    """Each list item as a reader sees it."""
    return [re.sub(r"<[^>]+>", "", item) for item in re.findall(r"<li>(.*?)</li>", html)]


def test_the_page_lists_current_and_earlier_topics_by_name_with_the_date_of_each_last_report(
    world: Any,
) -> None:
    listing = main(world, "/landscape")
    current, earlier = listing.split("<h2>Current topics</h2>")[1].split("<h2>Earlier topics</h2>")

    assert f'<p class="help">{INTRODUCTION}</p>' in listing
    assert items(current) == [
        "LD: Lanterns (synthld26), through 2026-12-22: the report, positions by school",
        "Policy: Bridges (synthpolicy26), through 2026-12-15: the report, positions by school",
    ]
    assert items(earlier) == [
        "LD: Comets (synthld26), through 2026-12-01: the report, positions by school",
        "LD: Tides (synthld26), through 2026-10-20: the report, positions by school",
    ]
    assert [href for href, _ in links_in(current)][:2] == [
        "/landscape/synthld26",
        "/landscape/synthld26/schools",
    ]
    assert [href for href, _ in links_in(earlier)] == [COMETS, f"{COMETS}/schools", TIDES, f"{TIDES}/schools"]


def test_with_no_earlier_topic_only_the_current_heading_is_shown(
    make_world: Any, earlier_topic_files: Any
) -> None:
    files = {key: text for key, text in earlier_topic_files().items() if "synthpolicy26" in key}

    assert re.findall(r"<h2>(.*?)</h2>", main(make_world(files), "/landscape")) == ["Current topics"]


def test_todays_addresses_serve_the_newest_report_and_an_earlier_topics_its_last_and_no_older_one(
    world: Any,
) -> None:
    for path in TODAYS:
        text = main(world, path)
        assert "This topic has ended" not in text and "/topics/" not in text, path
        assert "2026-12-22" in text or "Newmoor" in text, path
        earlier = main(world, path.replace("/landscape/synthld26", COMETS).replace("newmoor", "larkspur"))
        assert earlier.count(ENDED) == 1, path
        assert "Newmoor" not in earlier and "Oldmarsh" not in earlier and "2026-11-24" not in earlier, path

    assert "Invented report of 2026-12-01." in main(world, COMETS)
    assert "Invented report of 2026-10-20." in main(world, TIDES)
    main(world, f"{COMETS}/schools/oldmarsh", 404)


def test_a_current_topics_own_address_shows_the_newest_report_and_does_not_say_it_has_ended(
    world: Any,
) -> None:
    assert main(world, LANTERNS) == main(world, "/landscape/synthld26")


def test_a_newest_report_whose_topic_cannot_be_read_is_listed_by_its_caselist_and_nothing_is_earlier(
    make_world: Any, earlier_topic_files: Any, landscape_report_text: Any
) -> None:
    files = earlier_topic_files()
    files["reports/landscape/synthld26/2026-12-22/report.md"] = landscape_report_text(
        None, "synthld26", "2026-12-22"
    )
    listing = main(make_world(files), "/landscape")

    assert items(listing)[0] == "synthld26, through 2026-12-22: the report, positions by school"
    assert "Earlier topics" not in listing


def test_a_topic_with_no_name_is_shown_by_its_id(world: Any) -> None:
    world.landscape_names = {}

    assert items(main(world, "/landscape"))[2].startswith("ld-2026-nov-dec-comets (synthld26), through")


# --------------------------------------------------------------------------------------------
# A past season (change B)
# --------------------------------------------------------------------------------------------


def test_a_past_seasons_newest_topic_is_earlier_and_todays_address_does_not_change(
    make_world: Any, world: Any, earlier_topic_files: Any
) -> None:
    later = {
        key.replace("synthld26", "synthld27"): text.replace(b"synthld26", b"synthld27")
        for key, text in earlier_topic_files(policy="synthpolicy27").items()
        if "2026-12-22" in key
    }
    past = make_world({**earlier_topic_files(), **later})
    listing = main(past, "/landscape")
    current, earlier = listing.split("<h2>Earlier topics</h2>")

    assert "synthld27" in current and "synthld26" not in current
    assert (LANTERNS, "the report") in links_in(earlier)
    assert "This is the last report on it, through 2026-12-22." in main(past, LANTERNS)
    assert f"{LANTERNS}/report/affirmative" in main(past, LANTERNS)
    for path in TODAYS:
        assert main(past, path) == main(world, path), path


# --------------------------------------------------------------------------------------------
# Every link stays on the topic (change F), and what the pages weigh
# --------------------------------------------------------------------------------------------


def test_every_link_of_an_earlier_topic_stays_on_it_and_every_page_is_inside_the_budget(
    make_world: Any, earlier_topic_files: Any
) -> None:
    world = make_world(earlier_topic_files(rows=MANY_ROWS))
    state = world.app.state.pilot
    assets = len(state.app_script.content) + len(state.app_stylesheet.content)
    seen: dict[str, str] = {}
    waiting, out = [COMETS], set[str]()
    while waiting:
        path = waiting.pop()
        response = world.browser.get(path)
        assert response.status_code == 200, path
        seen[path] = main_of(response.text)
        weight = len(response.content) + assets
        assert weight <= (POSITION_PAGE_LIMIT if "/positions/" in path else PAGE_BUDGET), (path, weight)
        for href, _ in links_in(seen[path]):
            target = href.partition("#")[0]
            if target and not target.startswith(f"{COMETS}/") and target != COMETS:
                out.add(target)
            elif target and target not in seen and target not in waiting:
                waiting.append(target)

    assert out == {"/landscape", "https://opencaselist.com/synthld26/Larkspur/QX"}
    assert {path.removeprefix(COMETS) for path in seen} >= {
        "",
        "/report/affirmative",
        "/report/affirmative/comet-aff",
        "/report/neither-side",
        "/schools",
        "/schools/larkspur",
        "/schools/larkspur/qx",
        "/positions/comet-aff",
        "/positions/comet-aff/2",
        "/positions/comet-aff/3",
    }
    assert all(text.count(ENDED) == 1 for text in seen.values())


def test_an_earlier_report_that_cannot_be_cut_into_arguments_shows_its_part_with_its_sections(
    world: Any,
) -> None:
    """Tides' table has no number of teams: the page every report had before `v1-e39-t43`."""
    part = main(world, f"{TIDES}/report/affirmative")

    assert "<td>Comet aff (<code>comet-aff</code>)</td>" in part
    main(world, f"{TIDES}/report/affirmative/comet-aff", 404)
    assert part.count('aria-label="In this part">') == 1
    assert links_in(part.split('aria-label="In this part">')[1].split("</nav>")[0]) == [
        ("#affirmative-positions", "Affirmative positions"),
        ("#overviews", "Overviews"),
    ]


def test_the_line_that_a_topic_has_ended_fits_the_frame_every_page_is_allowed(
    make_world: Any, earlier_topic_files: Any
) -> None:
    """A split position is cut to the limit less this allowance, so an earlier topic's frame, the line and
    its longer links included, must stay inside it with the long headings `test_landscape_pages.py` uses."""
    view, topic = long_headings_view(), COMETS.rpartition("/")[2]
    world = make_world({**earlier_topic_files(), f"{COMETS_LAST}/schools.md": view.encode()})
    state = world.app.state.pilot
    assets = len(state.app_script.content) + len(state.app_stylesheet.content)
    rendered = render_school_view(view, "synthld26", topic=topic)
    school = rendered.schools[0]
    bodies = {
        "": rendered.front_body_html,
        f"/{school.path}": school.body_html,
        f"/{school.path}/{school.teams[0].path}": school.teams[0].body_html,
    }

    for below, body in bodies.items():
        response = world.browser.get(f"{COMETS}/schools{below}")
        assert ENDED in response.text and body in response.text, below
        assert len(response.content) - len(body.encode()) + assets <= PAGE_FRAME_ALLOWANCE, below


# --------------------------------------------------------------------------------------------
# What is gone or was never there
# --------------------------------------------------------------------------------------------


def test_a_deleted_school_view_is_said_to_be_gone_within_five_minutes_and_no_older_one_replaces_it(
    world: Any,
) -> None:
    assert "Larkspur" in main(world, f"{COMETS}/schools")
    world.landscape_objects.delete(f"{COMETS_LAST}/schools.md")
    world.clock.advance(timedelta(minutes=5))

    gone = main(world, f"{COMETS}/schools")
    assert "<h1>Positions by school are gone</h1>" in gone
    assert (
        "<p>The positions by school in this report, through 2026-12-01, have been deleted. Older weeks' "
        "positions are not shown in their place.</p>"
    ) in gone
    assert gone.count(ENDED) == 1
    for below in ("/schools/larkspur", "/schools/larkspur/qx", "/positions/comet-aff"):
        assert main(world, f"{COMETS}{below}", 404) == gone, below
    assert (
        "LD: Comets (synthld26), through 2026-12-01: the report. Its positions by school have been deleted."
    ) in items(main(world, "/landscape"))
    assert "Positions by school" not in main(world, COMETS)


@pytest.mark.parametrize(
    "path",
    [
        f"{COMETS}/schools/oldmarsh",
        f"{COMETS}/schools/larkspur/no-such-team",
        f"{COMETS}/positions/no-such-position",
        f"{COMETS}/positions/comet-aff/2",
        f"{COMETS}/report/no-such-part",
        f"{COMETS}/report/affirmative/no-such-position",
        "/landscape/synthld26/topics/planted-topic-id",
        "/landscape/synthld26/topics/Planted%20Topic%20Id",
        "/landscape/synthpolicy26/topics/ld-2026-nov-dec-comets",
        "/landscape/nocaselist26/topics/ld-2026-nov-dec-comets",
    ],
)
def test_what_an_earlier_topic_does_not_hold_is_a_404_in_its_own_words_and_writes_no_record(
    world: Any, path: str
) -> None:
    refused = main(world, path, 404)

    assert "<h1>That is not in this topic&#39;s last report</h1>" in refused
    assert "<p>It may have been removed, or the link may be wrong.</p>" in refused
    assert world.audit.records == []


def test_a_topic_id_asked_for_reaches_no_key_log_or_message(
    world: Any, caplog: pytest.LogCaptureFixture
) -> None:
    """Change E."""
    with caplog.at_level(logging.NOTSET):
        logging.getLogger().setLevel(logging.NOTSET)
        pages = [
            world.browser.get(f"/landscape/synthld26/topics/planted-topic-id{below}").text
            for below in ("", "/schools", "/positions/comet-aff")
        ]
        world.browser.get(COMETS)
        world.landscape_objects.failing = True
        world.clock.advance(timedelta(minutes=5))
        pages.append(world.browser.get(COMETS).text)
    bucket = world.landscape_objects
    logged = [f"{one.getMessage()} {vars(one)}" for one in caplog.records if not one.name.startswith("http")]

    assert not any("planted" in text for text in [*pages, *bucket.reads, *bucket.first_reads, *logged])
    assert not any("nov-dec-comets" in text for text in logged)


# --------------------------------------------------------------------------------------------
# A failed read (change A), and the audit
# --------------------------------------------------------------------------------------------


def test_topic_rows_that_cannot_be_read_stop_the_list_and_the_earlier_topics_and_nothing_else(
    world: Any,
) -> None:
    world.landscape_objects.failing_first_bytes = True

    for path in ("/landscape", COMETS, f"{COMETS}/schools"):
        assert "The landscape reports are not available right now" in main(world, path, 503)
    assert world.audit.records == []
    for path in TODAYS:
        main(world, path)


@pytest.mark.parametrize(
    ("below", "kind"),
    [
        ("", "report"),
        ("/report/affirmative", "report-part"),
        ("/report/affirmative/comet-aff", "report-argument"),
        ("/schools", "school-view"),
        ("/schools/larkspur", "school"),
        ("/schools/larkspur/qx", "team"),
        ("/positions/comet-aff", "position"),
    ],
)
def test_a_view_of_an_earlier_topic_writes_the_same_record_as_todays_with_its_own_snapshot(
    world: Any, below: str, kind: str
) -> None:
    main(world, f"{COMETS}{below}")
    main(world, f"/landscape/synthld26{below.replace('larkspur', 'newmoor')}")
    earlier, today = (json.loads(one.to_json()) for one in world.audit.records)

    assert (earlier["page"], earlier["caselist"], earlier["snapshot"]) == (kind, "synthld26", "2026-12-01")
    assert today == {**earlier, "snapshot": "2026-12-22"}
    assert "comets" not in str(earlier).lower() and "larkspur" not in str(earlier).lower()
