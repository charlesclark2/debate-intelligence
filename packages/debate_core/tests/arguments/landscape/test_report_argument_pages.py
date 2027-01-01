"""A report's parts as short lists, each argument on a page of its own (`v1-e39-t43`).

What one list and one argument's page say is written here by hand (working agreement 6). That nothing is lost
is checked by comparing blocks: each paragraph, list item, heading and table row of a part's page as it was
before this task, against the new pages' own. :func:`reworded` is the whole list of what changed its words.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterator
from html.parser import HTMLParser
from pathlib import Path
from typing import Final

import pytest

from debate_core.arguments.landscape.pages import RenderedReport, render_markdown, render_report

ROOT: Final = Path(__file__).resolve().parents[5]
REPORTS: Final = Path(__file__).resolve().parents[2] / "fixtures" / "landscape_reports"
GOLDEN: Final = ROOT / "tests" / "fixtures" / "landscape" / "golden" / "report.md"
"""The synthetic caselist's report as `render.py` writes it: its own test holds the two together."""
STORED_SHAPES: Final = {
    "every-section": REPORTS / "every_section.md",
    "todays-renderer": GOLDEN,
    "empty-roles-as-rows": REPORTS / "empty_roles_as_rows_2026_10_28.md",
    "three-parts": REPORTS / "three_parts_2026_10_25.md",
}

SMALL: Final = """# Argument landscape: synthld26 through 2026-12-29

## About this report

| | |
|---|---|
| Disclosures counted | 30 rounds by 9 teams: 12 aff rounds by 6 teams, 18 neg rounds by 8 teams |

# Affirmative

## Affirmative positions

### Advantages

| Position | Rounds | Teams | Aff rounds | Neg rounds | Share of teams | First seen | New |
|---|---|---|---|---|---|---|---|
| Ferries advantage (`ferries-advantage`) | 2 | 2 | 2 | 0 | 33.3% | 2026-12-22 |  |
| Q&A \\<b\\> "bridges" (`bridges-advantage`) | 9 | 5 | 9 | 0 | 83.3% | 2026-12-22 | yes |
| Tunnels advantage (`tunnels-advantage`) | 3 | 3 | 2 | 0 | 33.3% | 2026-12-22 |  |

#### Advantages: impact cards

Advantage documents with no labelled impact: 1 of 9 (11.1%).

**Ferries advantage** (`ferries-advantage`): no labelled impact card.

**Q&A \\<b\\> "bridges"** (`bridges-advantage`)

What it argues: Old bridges fall, and \\<i\\>nobody\\</i\\> crosses.

| Rank | Teams | Tag | Cite | Scenario |
|---|---|---|---|---|
| 1 | 4 | Bridges fall by spring | Moss 26 |  |
| Framework | 2 | Count every life the same | [Reed 25](https://evil.example/x) |  |

What each impact runs through:

* Rank 1: Rust spreads (link)

Link chain:

| Role | Teams | Tag | Cite |
|---|---|---|---|
| Link | 3 | Rust spreads | Dale 26 |

No labelled card: uniqueness, internal link, impact, inherency, solvency.
"""
BRIDGES: Final = "Q&amp;A &lt;b&gt; &#34;bridges&#34;"

SMALL_LIST: Final = (
    '<section id="affirmative-positions" aria-label="Affirmative positions">\n'
    '<h2 id="advantages">Advantages</h2>\n'
    '<ul class="argument-list">\n'
    '<li><a href="/landscape/synthld26/report/affirmative/bridges-advantage">'
    f"<strong>{BRIDGES}</strong> "
    '<span class="argues">Old bridges fall, and &lt;i&gt;nobody&lt;/i&gt; crosses.</span> '
    '<span class="readers">5 of 6 teams<svg viewBox="0 0 100 1" preserveAspectRatio="none" '
    'aria-hidden="true"><path d="M0 0h83.3v1H0z"/></svg></span></a></li>\n'
    '<li><a href="/landscape/synthld26/report/affirmative/tunnels-advantage">'
    "<strong>Tunnels advantage</strong> "
    '<span class="readers">3 teams, share of teams 33.3%<svg viewBox="0 0 100 1" '
    'preserveAspectRatio="none" aria-hidden="true"><path d="M0 0h33.3v1H0z"/></svg></span></a></li>\n'
    '<li><a href="/landscape/synthld26/report/affirmative/ferries-advantage">'
    "<strong>Ferries advantage</strong> "
    '<span class="readers">2 of 6 teams<svg viewBox="0 0 100 1" preserveAspectRatio="none" '
    'aria-hidden="true"><path d="M0 0h33.3v1H0z"/></svg></span></a></li>\n'
    "</ul>\n"
    "</section>\n"
    '<details class="counted">\n<summary>How this was counted</summary>\n'
    '<h3 id="advantages-impact-cards">Advantages: impact cards</h3>\n'
    "<p>Advantage documents with no labelled impact: 1 of 9 (11.1%).</p>\n"
    "</details>\n"
)
"""Most teams first, whatever the report's order. Three of six teams is not 33.3%, so the Tunnels advantage
gives the report's two numbers and no fraction: one of its teams read it on no readable side."""

SMALL_BRIDGES: Final = (
    "<p>What it argues: Old bridges fall, and &lt;i&gt;nobody&lt;/i&gt; crosses.</p>\n"
    "<p>Read by 5 of 6 teams.</p>\n"
    '<h2 id="link-chain">Link chain</h2>\n'
    "<table>\n<thead>\n<tr>\n<th>Role</th>\n<th>Teams</th>\n<th>Tag</th>\n<th>Cite</th>\n</tr>\n</thead>\n"
    "<tbody>\n<tr>\n<td>Link</td>\n<td>3</td>\n<td>Rust spreads</td>\n<td>Dale 26</td>\n</tr>\n"
    "</tbody>\n</table>\n"
    "<p>No labelled card: uniqueness, internal link, impact, inherency, solvency.</p>\n"
    '<h2 id="most-read-impacts">Most-read impacts</h2>\n'
    "<table>\n<thead>\n<tr>\n<th>Rank</th>\n<th>Teams</th>\n<th>Tag</th>\n<th>Cite</th>\n<th>Scenario</th>\n"
    "</tr>\n</thead>\n<tbody>\n<tr>\n<td>1</td>\n<td>4</td>\n<td>Bridges fall by spring</td>\n"
    "<td>Moss 26</td>\n<td></td>\n</tr>\n</tbody>\n</table>\n"
    "<p>What each impact runs through:</p>\n<ul>\n<li>Rank 1: Rust spreads (link)</li>\n</ul>\n"
    '<h2 id="framework-cards">Framework cards</h2>\n'
    "<table>\n<thead>\n<tr>\n<th>Teams</th>\n<th>Tag</th>\n<th>Cite</th>\n</tr>\n</thead>\n"
    "<tbody>\n<tr>\n<td>2</td>\n<td>Count every life the same</td>\n<td>Reed 25</td>\n</tr>\n"
    "</tbody>\n</table>\n"
    '<details class="counted">\n<summary>How this was counted</summary>\n'
    "<table>\n<thead>\n<tr>\n<th>Position</th>\n<th>Rounds</th>\n<th>Teams</th>\n<th>Aff rounds</th>\n"
    "<th>Neg rounds</th>\n<th>Share of teams</th>\n<th>First seen</th>\n<th>New</th>\n</tr>\n</thead>\n"
    "<tbody>\n<tr>\n<td>Q&amp;A &lt;b&gt; &quot;bridges&quot; (<code>bridges-advantage</code>)</td>\n"
    "<td>9</td>\n<td>5</td>\n<td>9</td>\n<td>0</td>\n<td>83.3%</td>\n<td>2026-12-22</td>\n<td>yes</td>\n"
    "</tr>\n</tbody>\n</table>\n</details>\n"
)


def _page(report: RenderedReport, position_id: str) -> str:
    found = report.argument(position_id)
    assert found is not None, position_id
    return found.body_html


def test_a_part_is_a_list_most_teams_first_and_an_arguments_page_holds_its_blocks_in_order() -> None:
    report = render_report(SMALL, "synthld26")

    assert [(part.heading, part.body_html) for part in report.parts] == [("Affirmative", SMALL_LIST)]
    assert _page(report, "bridges-advantage") == SMALL_BRIDGES
    assert "<p>No labelled impact card.</p>" in _page(report, "ferries-advantage")
    assert _page(report, "tunnels-advantage").startswith("<p>Read by 3 teams, share of teams 33.3%.</p>\n")


# --------------------------------------------------------------------------------------------
# Nothing a part's page held is lost
# --------------------------------------------------------------------------------------------

Block = tuple[str, tuple[str, ...]]
"""A heading, a paragraph, a list item, or a table's header or row, and its words, by cell for a table."""
_KINDS: Final = {**{f"h{level}": "heading" for level in range(1, 7)}, "p": "text", "li": "text", "tr": "row"}


class _Blocks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.found: list[Block] = []
        self._kind = ""
        self._cells: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _KINDS:
            self._kind, self._cells = _KINDS[tag], [] if tag == "tr" else [""]
        elif tag in ("td", "th"):
            self._kind = "row" if tag == "td" else "header"
            self._cells.append("")
        elif tag == "code":
            self.handle_data("`")

    def handle_data(self, data: str) -> None:
        if self._kind and self._cells:
            self._cells[-1] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "code":
            self.handle_data("`")
        if tag in _KINDS and self._kind:
            self.found.append((self._kind, tuple(" ".join(cell.split()) for cell in self._cells)))
            self._kind = ""


def blocks_of(html: str) -> list[Block]:
    parser = _Blocks()
    parser.feed(html)
    return parser.found


_NAMED: Final = re.compile(
    r"(?P<label>.+) \(`(?P<id>[a-z0-9-]+)`\)(?P<rest>: no labelled impact card\.|, a mechanism of [^,]+)?"
)
"""A line or a cell that names an argument; `_Blocks` writes code between backticks."""


def old_pages(markdown: str) -> dict[str, list[Block]]:
    """Each `#` part's page before this task, as blocks: the whole part, rendered as one page."""
    parts = re.split(r"^# (.+)\n", markdown, flags=re.MULTILINE)[3:]
    return {
        heading: blocks_of(render_markdown(body, caselist="synthpolicy26"))
        for heading, body in zip(parts[::2], parts[1::2], strict=True)
    }


def reworded(block: Block) -> Iterator[Block]:
    """What `block` of an old page is on the new ones: itself, or what this task made of it."""
    kind, words = block
    named = _NAMED.fullmatch(words[0]) if kind in ("heading", "text") else None
    if words in (("Affirmative positions",), ("Negative positions",)):
        return  # The section's own label: the test of the list holds it.
    if named is not None:
        yield ("heading", (named["label"],))
        if named["rest"]:
            rest = named["rest"].lstrip(":, ").rstrip(".")
            yield ("text", (f"{rest[0].upper()}{rest[1:]}.",))
    elif words == ("Link chain:",):
        yield ("heading", ("Link chain",))
    elif kind == "row" and words[0] == "Framework":  # Its own table: no rank, and no empty scenario.
        yield (kind, words[1:-1])
    else:
        yield block


def new_pages(report: RenderedReport) -> tuple[list[Block], dict[str, list[Block]]]:
    """The lists' blocks together, and each argument's page's with its name, by id."""
    lists = [block for part in report.parts for block in blocks_of(part.body_html)]
    arguments = {
        one.path: [("heading", (one.heading,)), *blocks_of(one.body_html)]
        for part in report.parts
        for one in part.arguments
    }
    return lists, arguments


@pytest.mark.parametrize("shape", list(STORED_SHAPES))
def test_every_block_of_the_old_part_pages_is_on_a_list_or_an_arguments_page(shape: str) -> None:
    markdown = STORED_SHAPES[shape].read_text(encoding="utf-8")
    lists, arguments = new_pages(render_report(markdown, "synthpolicy26"))
    kept = Counter(lists)
    for page in arguments.values():
        kept += Counter(page)
    old = [new for page in old_pages(markdown).values() for block in page for new in reworded(block)]

    assert arguments, "the report is cut into arguments"
    assert [block for block in old if block not in kept] == []
    # An argument's name is said once however often the old page said it, and so is a split table's header.
    names = {page[0] for page in arguments.values()}
    short = {
        block: (count, kept[block])
        for block, count in Counter(old).items()
        if kept[block] < count and block not in names and block[0] != "header"
    }
    assert short == {}, "a block the old pages held twice is held once"


@pytest.mark.parametrize("shape", list(STORED_SHAPES))
def test_what_stood_under_an_arguments_name_is_on_that_arguments_own_page(shape: str) -> None:
    """Not on another's: the blocks from each marker to the next marker or heading, and each table row that
    names the argument in the positions' and the overviews' tables."""
    markdown = STORED_SHAPES[shape].read_text(encoding="utf-8")
    lists, arguments = new_pages(render_report(markdown, "synthpolicy26"))
    checked: Counter[str] = Counter()
    for page in old_pages(markdown).values():
        under, width = None, 0
        for block in page:
            kind, words = block
            named = _NAMED.fullmatch(words[0])
            if kind in ("heading", "text") and named is not None and named["id"] in arguments:
                under = named["id"]
            elif kind == "heading":
                under = None
            elif kind == "header":
                width = len(words) if words[0] == "Position" else 0
                continue
            elif kind == "row" and named is not None and len(words) == width:
                assert block in arguments[named["id"]], block
                checked["rows"] += 1
                continue
            if under is None or (block in lists and block not in arguments[under]):
                # The counts that end "Advantages by affirmative" stand under its last aff and are no aff's.
                assert under is None or "no advantage read" in words[0] or "no assigned aff" in words[0]
                continue
            assert all(new in arguments[under] for new in reworded(block)), (under, block)
            checked["blocks"] += 1

    assert checked["rows"] >= 11 and checked["blocks"] >= 25, checked


def test_each_section_is_on_the_list_or_under_how_this_was_counted_with_its_old_anchor() -> None:
    """Every link of the report's own contents list, by hand from `every_section.md`, still has a target."""
    report = render_report(STORED_SHAPES["every-section"].read_text(encoding="utf-8"), "synthpolicy26")
    seen: dict[str, list[str]] = {}
    counted: dict[str, list[str]] = {}
    for part in report.parts:
        shown, closed = part.body_html.split('<details class="counted">')
        seen[part.path] = re.findall(r'id="([^"]+)"', shown)
        counted[part.path] = re.findall(r'id="([^"]+)"', closed)

    assert seen == {
        "affirmative": ["affirmative-positions", "affs", "kritikal-affirmatives", "advantages", "theory"],
        "negative": ["negative-positions", "disadvantages", "counterplans", "kritiks", "topicality"],
        "neither-side": ["positions-either-side-reads", "theory", "new-this-week", "rising", "falling"],
    }
    assert counted == {
        "affirmative": ["advantages-impact-cards", "advantages-by-affirmative"],
        "negative": [
            "disadvantages-impact-cards",
            "counterplan-texts-alternatives-and-roles-of-the-ballot",
            "counterplan-texts",
            "kritik-alternatives",
            "roles-of-the-ballot",
            "counterplan-planks",
        ],
        "neither-side": ["overviews", "unclassified"],
    }
    targets = {f"#{one}" for ids in (*seen.values(), *counted.values()) for one in ids}
    links = [section.href for entry in report.contents for section in entry.sections]
    assert len(links) == 12 and {f"#{href.split('#')[1]}" for href in links} <= targets


def test_an_argument_with_quotes_and_no_row_of_its_own_is_listed_under_the_heading_it_stands_under() -> None:
    """The synthetic caselist quotes a Courts CP that its table of positions does not hold."""
    report = render_report(GOLDEN.read_text(encoding="utf-8"), "synthpolicy26")
    negative = report.part("negative")

    assert negative is not None
    assert (
        '<h2 id="counterplan-texts-2">Counterplan texts</h2>\n<ul class="argument-list">\n'
        '<li><a href="/landscape/synthpolicy26/report/negative/courts-cp">'
        "<strong>Courts CP</strong></a></li>\n"
        "</ul>\n"
    ) in negative.body_html
    assert "strike down a sample mandate" in _page(report, "courts-cp")


# --------------------------------------------------------------------------------------------
# A report that cannot be cut safely is shown as it was
# --------------------------------------------------------------------------------------------

_POSITIONS: Final = (
    "| Position | Rounds | Teams | Aff rounds | Neg rounds | Share of teams | First seen | New |"
)


@pytest.mark.parametrize(
    ("words", "instead"),
    [
        (_POSITIONS, "| Position | Rounds | Squads | Aff rounds | Neg rounds | Share | First seen | New |"),
        ("(`tunnels-advantage`)", "(`ferries-advantage`)"),
        ("Tunnels advantage (`tunnels-advantage`)", "Tunnels advantage"),
        ("| 3 | 3 | 2 | 0 |", "| 3 | many | 2 | 0 |"),
        ('**Q&A \\<b\\> "bridges"** (`bridges-advantage`)', "**Bridges**"),
    ],
    ids=["no-team-counts", "one-id-twice", "a-row-with-no-id", "no-number", "a-block-of-nobodys"],
)
def test_a_report_whose_arguments_cannot_be_told_apart_shows_its_parts_as_before(
    words: str, instead: str
) -> None:
    markdown = SMALL.replace(words, instead)
    assert markdown != SMALL
    report = render_report(markdown, "synthld26")
    body = markdown.split("# Affirmative\n", 1)[1]

    assert [part.body_html for part in report.parts] == [render_markdown(body, caselist="synthld26")]
    assert report.parts[0].arguments == () and not report.parts[0].is_list
    assert report.argument("bridges-advantage") is None
