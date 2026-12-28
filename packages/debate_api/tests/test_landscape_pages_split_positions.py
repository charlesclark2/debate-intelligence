"""A position too long for one page, on several (`v1-e32-t71`).

The view's positions are made up here at the sizes the task names: at the limit, one byte over it, the
size of hspolicy26's heaviest on 2026-12-15 and twice that, and one school and one team too long for a
page. Every page is read as the site sends it. What the pages must hold is the position's one long page,
as `render_markdown` renders it uncut: every row once, in order.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from itertools import groupby, pairwise
from typing import Any, Final

import pytest

from debate_api.app import PRIVATE_NO_STORE
from debate_core.application.landscape_page_sizes import measure_school_view
from debate_core.arguments.landscape.pages import render_markdown
from debate_core.domain.landscape_pages import (
    PAGE_BUDGET,
    PAGE_FRAME_ALLOWANCE,
    POSITION_PAGE_LIMIT,
    LandscapePage,
)

from .test_landscape_pages import HEADROOM

BUNDLE: Final = "reports/landscape/synthpolicy26/2026-12-15"
POSITION: Final = "/landscape/synthpolicy26/positions/invented-da"
HEAVIEST_REAL: Final = 146_051
"""hspolicy26's heaviest page on 2026-12-15 with `v1-e32-t69`'s lines, its frame allowed for."""
REPORT: Final = """# Argument landscape: synthpolicy26 through 2026-12-15

# Negative

## Negative positions

| Position | Rounds |
|---|---|
| Invented DA (`invented-da`) | 9 |
"""


@dataclass(frozen=True)
class Position:
    """A made-up position's section, and the whole view that holds it."""

    rows: tuple[tuple[str, str, int], ...]
    """Each row's school, team code and rounds."""
    padding: int = 0

    @property
    def section(self) -> str:
        table = "".join(
            f"| {school} | {team} | neg | {rounds} | "
            + (
                "none"
                if " " in school
                else f"[openCaselist](https://opencaselist.com/synthpolicy26/{school}/{team})"
            )
            + " |\n"
            for school, team, rounds in self.rows
        )
        return (
            f"What it argues: The plan costs too much{'.' * self.padding}\n\n"
            f"| School | Team code | Side | Rounds | Team page |\n|---|---|---|---|---|\n{table}"
        )

    @property
    def uncut(self) -> str:
        return render_markdown(self.section, caselist="synthpolicy26", team_pages=True)

    @property
    def view(self) -> str:
        return (
            "# Positions by school: synthpolicy26 through 2026-12-15\n\n## By school\n\n### Larkspur\n\n"
            "| Team code | Side | Position | Rounds |\n|---|---|---|---|\n"
            "| AB | neg | `invented-da` | 9 |\n\n"
            "Each team's rounds, on a page of its own:\n\n"
            "- AB: [round by round](#ab), no openCaselist page\n\n"
            "#### AB\n\n- `invented-da`\n  - Imaginary Classic, R1, neg, reads\n\n"
            f"## By position\n\n### Disadvantages\n\n#### `invented-da`\n\n{self.section}\n"
            "#### `short-da`\n\n| School | Team code |\n|---|---|\n| Larkspur | AB |\n"
        )


def many_schools(teams: int) -> tuple[tuple[str, str, int], ...]:
    """Schools of one to four teams, most rounds first; one school in three has an accent and no link."""
    rows: list[tuple[str, str, int]] = []
    for school in range(teams):
        accented = school % 3 == 0
        name = f"École Imaginaire {school:04d}" if accented else f"Invented{school:04d}"
        rows += [
            (name, f"{'É' if accented else 'T'}{'ABCD'[nth]}", 2_000 - school)
            for nth in range(school % 4 + 1)
        ]
    return tuple(rows[:teams])


def of_size(sent: int) -> Position:
    """A position whose one page would send exactly `sent` bytes, its frame allowed for."""
    body = sent - PAGE_FRAME_ALLOWANCE
    more = many_schools(3_000)
    sizes = [len(row.encode()) for row in rows_of(Position(more).uncut)]
    around = len(Position(more).uncut.encode()) - sum(sizes)
    teams = next(teams for teams in range(len(sizes)) if around + sum(sizes[: teams + 1]) > body)
    position = Position(more[:teams])
    position = Position(position.rows, padding=body - len(position.uncut.encode()))
    assert len(position.uncut.encode()) + PAGE_FRAME_ALLOWANCE == sent
    return position


LONG_SCHOOL: Final = "St. Fictional's" + "'s" * 40
"""Escaped, the line that says it continues outweighs one of its rows, so a page must leave room for it."""


def one_school(teams: int) -> Position:
    """A school between two others, too long for a page of its own, one team in five on both sides, under
    words of 3,000 bytes: `v1-e32-t70` writes more there."""
    long = [(LONG_SCHOOL, f"T{team:04d}", 5) for team in range(teams) for _ in range(1 + (team % 5 == 0))]
    return Position((("Ashgrove", "AB", 9), *long, ("Larkspur", "AB", 1)), padding=3_000)


@pytest.fixture
def serving(make_landscape_world: Any, landscape_store: Any) -> Iterator[Callable[[Position], Any]]:
    """Signs a student in to a site whose newest bundle holds the position given."""
    made: list[Any] = []

    def serve(position: Position) -> Any:
        files = {f"{BUNDLE}/report.md": REPORT.encode(), f"{BUNDLE}/schools.md": position.view.encode()}
        world = make_landscape_world(landscape_objects=landscape_store(files))
        made.append(world)
        world.signed_in_student()
        return world

    yield serve
    for world in made:
        world.services.search_index.close()


def read_through(world: Any) -> dict[str, str]:
    """The position's pages by address, each reached by the link to the next one."""
    pages: dict[str, str] = {}
    path: str | None = POSITION
    while path is not None:
        assert path not in pages
        response = world.browser.get(path)
        assert response.status_code == 200, path
        pages[path] = response.text
        following = set(re.findall(r'<a href="([^"]+)" rel="next">', response.text))
        assert len(following) <= 1
        path = following.pop() if following else None
    return pages


def body_of(text: str) -> str:
    return text.split('<div class="landscape-body">\n', 1)[1].rsplit("\n</div>\n", 1)[0]


def rows_of(html: str) -> list[str]:
    return re.findall(r"<tr>\n<td>.*?</tr>\n", html, re.DOTALL)


def cell(row: str, at: int) -> str:
    return re.findall(r"<td>(.*?)</td>", row)[at]


def test_a_position_at_the_limit_keeps_its_one_page_and_one_byte_more_makes_two(serving: Any) -> None:
    assert POSITION_PAGE_LIMIT == (1 - HEADROOM) * PAGE_BUDGET == 115_200
    at, over = of_size(POSITION_PAGE_LIMIT), of_size(POSITION_PAGE_LIMIT + 1)

    kept, cut = read_through(serving(at)), read_through(serving(over))

    assert list(kept) == [POSITION]
    assert body_of(kept[POSITION]) == at.uncut
    assert "<title>invented-da · synthpolicy26 positions by school" in kept[POSITION]
    assert list(cut) == [POSITION, f"{POSITION}/2"]


@pytest.mark.parametrize(
    ("made", "count"),
    [
        (lambda: of_size(HEAVIEST_REAL), 2),
        (lambda: of_size(2 * HEAVIEST_REAL), 4),
        (lambda: one_school(1_300), 4),
    ],
    ids=["the-heaviest-real-one", "twice-the-heaviest", "a-school-too-long-for-a-page"],
)
def test_a_long_position_is_sent_in_pages_inside_the_limit_that_hold_every_row_once_and_in_order(
    serving: Any, made: Callable[[], Position], count: int
) -> None:
    position = made()
    world = serving(position)
    state = world.app.state.pilot
    assets = len(state.app_script.content) + len(state.app_stylesheet.content)

    pages = read_through(world)

    assert list(pages) == [POSITION, *(f"{POSITION}/{number}" for number in range(2, count + 1))]
    assert [row for text in pages.values() for row in rows_of(text)] == rows_of(position.uncut)

    # The run measures the bytes the site sends, page by page.
    measured = [
        page
        for page in measure_school_view(position.view, "synthpolicy26").pages
        if page.kind is LandscapePage.POSITION and page.page != "short-da"
    ]
    assert [page.page for page in measured] == [
        f"invented-da, page {number} of {count}" for number in range(1, count + 1)
    ]
    assert [page.body_bytes for page in measured] == [len(body_of(text).encode()) for text in pages.values()]
    for page, text in zip(measured, pages.values(), strict=True):
        assert len(text.encode()) + assets <= page.bytes <= POSITION_PAGE_LIMIT, page

    # A page ends between two schools, or inside one too long for a page, between two of its teams.
    schools = {name: len(list(run)) for name, run in groupby(position.rows, key=lambda row: row[0])}
    for number, (before, after) in enumerate(pairwise(pages.values()), start=1):
        last, first = rows_of(before)[-1], rows_of(after)[0]
        continued = re.findall(r"<p>(.*), continued from page (\d+)\.</p>", after)
        if cell(last, 0) != cell(first, 0):
            assert continued == []
        else:
            assert max(schools.values()) > 1_300 and cell(last, 1) != cell(first, 1)
            assert continued == [(LONG_SCHOOL.replace("'", "&#39;"), str(number))]

    # Each page says what it is; the count of teams and what the position argues are on the first.
    teams = len({row[:2] for row in position.rows})
    for number, text in enumerate(pages.values(), start=1):
        assert f"<title>invented-da, page {number} of {count} · synthpolicy26 " in text
        assert "<h1><code>invented-da</code></h1>" in text
        assert body_of(text).count(f"<p>Page {number} of {count}.") == 1
        assert text.count("<th>School</th>") == 1
        assert (f" {teams:,} teams in all.</p>" in text) is (number == 1)
        assert ("What it argues:" in text) is (number == 1)


def test_a_team_too_long_for_a_page_is_whole_on_its_own_page_and_the_run_names_it(serving: Any) -> None:
    long = tuple(("Birchmoor", "QQ", 5) for _ in range(700))
    position = Position((("Ashgrove", "AB", 9), *long, ("Birchmoor", "ZZ", 1)))

    pages = list(read_through(serving(position)).values())

    assert [len(rows_of(text)) for text in pages] == [1, 700, 1]
    over = measure_school_view(position.view, "synthpolicy26").over_budget
    assert [page.page for page in over] == ["invented-da, page 2 of 3"]


def test_every_link_and_anchor_of_a_report_with_a_split_position_leads_to_a_page_that_holds_it(
    serving: Any,
) -> None:
    world = serving(of_size(2 * HEAVIEST_REAL))
    found: dict[str, str] = {}
    linked = {"/landscape"}
    while waiting := {href.split("#")[0] for href in linked} - found.keys():
        for path in waiting:
            response = world.browser.get(path)
            assert response.status_code == 200, path
            found[path] = response.text
            for href in re.findall(r'<a href="([^"]*)"', response.text.split('<main id="main">', 1)[1]):
                if not href.startswith("https://opencaselist.com/"):
                    linked.add(path + href if href.startswith("#") else href)

    assert {path for path in found if "/positions/" in path} == {
        POSITION,
        f"{POSITION}/2",
        f"{POSITION}/3",
        f"{POSITION}/4",
        "/landscape/synthpolicy26/positions/short-da",
    }
    anchored = [href.split("#") for href in linked if "#" in href]
    assert len(anchored) >= 3
    for path, anchor in anchored:
        assert f'id="{anchor}"' in found[path], (path, anchor)
    # The view's list goes to the first page, and each page to the ones beside it, above and below its table.
    assert f'<li><a href="{POSITION}">' in found["/landscape/synthpolicy26/schools"]
    turns = [f'{POSITION}" rel="prev">Previous: page 1 of 4<', f'{POSITION}/3" rel="next">Next: page 3 of 4<']
    second = body_of(found[f"{POSITION}/2"])
    for part in second.split("<table>")[0], second.split("</table>")[1]:
        assert [turn in part for turn in turns] == [True, True]
    assert 'rel="prev"' not in found[POSITION] and 'rel="next"' not in found[f"{POSITION}/4"]


def test_a_page_a_position_does_not_have_is_not_found_and_writes_no_record(serving: Any) -> None:
    world = serving(of_size(HEAVIEST_REAL))
    asked = ["0", "1", "3", "02", "-2", "+2", "2.0", "%202", "2x", "page", "%EF%BC%92", "%D9%A2"]

    answers = [world.browser.get(f"{POSITION}/{number}") for number in asked]
    answers.append(world.browser.get("/landscape/synthpolicy26/positions/short-da/2"))
    answers.append(world.browser.get("/landscape/synthpolicy26/positions/no-such-da/2"))

    assert [answer.status_code for answer in answers] == [404] * 14
    assert all("That is not in the newest report" in answer.text for answer in answers)
    assert world.audit.records == []


def test_a_later_page_is_private_and_writes_the_record_its_first_page_writes_or_is_not_sent(
    serving: Any,
) -> None:
    world = serving(of_size(HEAVIEST_REAL))
    first, later = world.browser.get(POSITION), world.browser.get(f"{POSITION}/2")

    assert later.headers["cache-control"] == first.headers["cache-control"] == PRIVATE_NO_STORE
    written = [record.to_json() for record in world.audit.records]
    assert len(written) == 2 and written[0] == written[1]
    assert '"page":"position"' in written[1] and "invented" not in written[1]

    world.audit.failing = True
    refused = world.browser.get(f"{POSITION}/2")
    assert refused.status_code == 503 and "<td>" not in refused.text
