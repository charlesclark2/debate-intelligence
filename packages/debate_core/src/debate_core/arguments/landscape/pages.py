"""A landscape bundle's two Markdown files as the pilot's landscape pages show them (`v1-e39-t17`).

`v1-e32-t57` moved this module here, unchanged, from `debate_api.landscape_markdown`, so that the
report's page-size check (:mod:`debate_core.application.landscape_page_sizes`) and the pilot cut and
render the same bytes from one code path (the PM's ruling of 2026-11-07, Q4). The pilot's
`render_bundle` calls :func:`render_report` and :func:`render_school_view`; nothing here reads a bucket.

`report.md` is a front page with one page per `#` part (the PM's review of 2026-10-26: one page was 92%
of the page line after a single republish), and `schools.md` a front page with one page per school
and one per position (the PM's layout ruling of 2026-10-25). Each is rendered once per bundle, by
:class:`~debate_core.application.tub.landscape_pages.LandscapeShelf`'s `prepare` (`debate_api`'s
`render_bundle`), and served from what the shelf holds until it reads the bucket again.

## How Markdown becomes HTML

markdown-it-py's CommonMark parser with its table rule, and three options set against the bundle's
text, which the pages treat as untrusted:

* `html` off: raw HTML in a bundle is shown as its text, escaped, never as markup;
* `linkify` off: a bare address in the text stays text;
* markdown-it's own link check stays on, so a `javascript:`, `vbscript:` or `file:` target is never a
  link at all.

Then every link and image is checked by :func:`~debate_core.domain.landscape_pages.landscape_link`
before rendering. A link to a heading on the same page stays a link; in the school view, a team's
openCaselist page that the team-page rule builds itself stays a link and opens like the card page's
"Open on openCaselist" (a new tab, no opener, no referrer). Every other link is its text, and every
image its alt text.

## Pages, contents and anchors

A page is cut from the token stream at top-level headings. Every heading on a page gets an `id`, as
:class:`~debate_core.domain.landscape_pages.Anchors` writes it, counting repeats on that page alone.
The report's front page holds its header (everything before the first `#` part, "About this report"
among it) and its contents list: each `#` part, linking to the part's page at its heading's anchor,
with each `##` section linking to its anchor on that page. The bundle's own `## Contents`
(`v1-e32-t20`) is left out, so there is one list (the PM's ruling). A report with no `#` part, as
before `v1-e32-t20`, is all front page. The school view's front page lists every
school, addressed by its heading's anchor, and every position under its kind, addressed by its id.

## A position on several pages

A position whose page would send more than
:data:`~debate_core.domain.landscape_pages.POSITION_PAGE_LIMIT`, its frame allowance included, is cut
into pages at or under it (`v1-e32-t71`); any other keeps its one page, byte for byte. Only its table's
rows move, in the file's order, and a row has no anchor, so nothing a link can name changes page. The
first page keeps the position's address and everything above the table; the rest are that address and
`/2`, `/3` and on. What a page says of itself and its links to its neighbors are part of its body, so the
report's page-size check weighs them.

A page ends between two schools: between two rows that name different ones, since the table is in order
of rounds and names the school in each row. A run of one school's rows too long for a page is cut
between two of its teams, and the next page then opens with the school's name. One team's rows are never
parted, however long: its page is then over the limit, and the check names it past the budget. A section
that is not some blocks and then one table, which no report writes, is left on one page.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from itertools import groupby
from typing import Final
from urllib.parse import quote

from markdown_it import MarkdownIt
from markdown_it.token import Token

from debate_core.domain.landscape_pages import (
    PAGE_FRAME_ALLOWANCE,
    POSITION_PAGE_LIMIT,
    Anchors,
    LandscapeLink,
    is_position_id,
    landscape_link,
)
from debate_core.domain.landscape_topics import landscape_address

__all__ = [
    "ContentsEntry",
    "LandscapePiece",
    "ReportPart",
    "RenderedReport",
    "RenderedSchoolView",
    "position_href",
    "render_markdown",
    "render_report",
    "render_school_view",
    "report_part_href",
    "team_href",
]

_MARKDOWN: Final = MarkdownIt("commonmark", {"html": False, "linkify": False, "typographer": False}).enable(
    "table"
)
_NEW_TAB: Final = '<span class="new-tab"> (opens in a new tab)</span>'
"""Fixed markup, the same as the card page's link out; never anything a bundle wrote."""
_CONTENTS_HEADING: Final = "Contents"
_BY_SCHOOL: Final = "By school"
_BY_POSITION: Final = "By position"
_TEAM_LEVEL: Final = 4
"""A `####` heading inside a school is one of its teams (`v1-e32-t57`)."""
_UNKINDED: Final = "Positions"
"""The kind a position is listed under when the view names none above it."""


@dataclass(frozen=True, slots=True)
class ContentsEntry:
    text: str
    href: str
    """`#<anchor>` on the same page, or a part's page with the section's anchor."""
    sections: tuple[ContentsEntry, ...] = ()


@dataclass(frozen=True, slots=True)
class ReportPart:
    """One `#` part of the report, on its own page."""

    heading: str
    path: str
    """The page's last path segment: the part heading's anchor."""
    body_html: str


@dataclass(frozen=True, slots=True)
class RenderedReport:
    title: str
    front_html: str
    """The report's header: what comes before its first `#` part."""
    contents: tuple[ContentsEntry, ...]
    parts: tuple[ReportPart, ...]

    def part(self, path: str) -> ReportPart | None:
        return next((one for one in self.parts if one.path == path), None)


@dataclass(frozen=True, slots=True)
class LandscapePiece:
    """One school's or one position's page: its heading, where it is, and its table."""

    heading: str
    path: str
    """The page's last path segment: the school's heading anchor, or the position's id."""
    body_html: str
    kind: str | None = None
    """A position's kind, as the view's heading names it (`Disadvantages`)."""
    teams: tuple[LandscapePiece, ...] = ()
    """A school's teams, each on a page of its own (`v1-e32-t57`): every `####` heading inside it."""
    place: str = ""
    """Which of a position's pages this is (`page 2 of 3`), when it has several (`v1-e32-t71`)."""
    later_pages: tuple[LandscapePiece, ...] = ()
    """A position's pages after this first one, each one's path its number: `2`, `3` and on."""

    def team(self, path: str) -> LandscapePiece | None:
        return next((one for one in self.teams if one.path == path), None)

    def later_page(self, path: str) -> LandscapePiece | None:
        """A position's page by its number exactly as it is written: `0`, `1`, `02` and `x` are none."""
        return next((one for one in self.later_pages if one.path == path), None)


@dataclass(frozen=True, slots=True)
class PositionKind:
    heading: str
    anchor: str
    lead_html: str
    positions: tuple[LandscapePiece, ...]
    unaddressed: tuple[str, ...] = ()
    """Headings under the kind that are no position id, listed as text with no page."""


@dataclass(frozen=True, slots=True)
class RenderedSchoolView:
    title: str
    header_html: str
    contents: tuple[ContentsEntry, ...]
    by_school_anchor: str
    by_school_lead_html: str
    schools: tuple[LandscapePiece, ...]
    by_position_anchor: str
    by_position_lead_html: str
    kinds: tuple[PositionKind, ...]
    rest_html: str = ""
    """Anything after the two sections, rendered on the front page."""
    front_body_html: str = ""
    """The front page's body, its header, its two sections' leads and lists, and `rest_html`, as one
    string (`v1-e32-t57`): what the page sends between its frame's tags, so the report's page-size check
    measures it as the pilot sends it."""

    def school(self, path: str) -> LandscapePiece | None:
        return next((one for one in self.schools if one.path == path), None)

    def team(self, school: str, team: str) -> LandscapePiece | None:
        """One team's page, by its school's path and its own."""
        found = self.school(school)
        return None if found is None else found.team(team)

    def position(self, path: str) -> LandscapePiece | None:
        return next((one for kind in self.kinds for one in kind.positions if one.path == path), None)


@dataclass(slots=True)
class _Section:
    """A top-level heading and the blocks up to the next one."""

    level: int
    text: str
    heading: list[Token]
    body: list[Token] = field(default_factory=list[Token])

    @property
    def tokens(self) -> list[Token]:
        return [*self.heading, *self.body]


def render_markdown(markdown: str, *, caselist: str, team_pages: bool = False) -> str:
    """One piece of Markdown as one page's HTML, with its headings anchored and its links checked."""
    return _render(_MARKDOWN.parse(markdown), caselist=caselist, team_pages=team_pages, anchors=Anchors())


# --------------------------------------------------------------------------------------------
# The two files
# --------------------------------------------------------------------------------------------


def report_part_href(address: str, path: str) -> str:
    """Where a part of the report at `address` is: under `report/`, so no part meets `schools`."""
    return f"{address}/report/{quote(path)}"


def render_report(markdown: str, caselist: str, *, topic: str | None = None) -> RenderedReport:
    """`report.md` as its pages: the front page with its contents list, and one page per `#` part.

    Every link to another of its pages stays under the report's own address: `caselist`'s, or with `topic`
    that earlier topic's (`v1-e39-t39`)."""
    address = landscape_address(caselist, topic)
    preamble, sections = _split(_MARKDOWN.parse(markdown))
    title, sections = _title(sections)
    kept = _without_contents(sections)
    first_part = next((index for index, one in enumerate(kept) if one.level == 1), len(kept))
    front, contents = Anchors(), list[ContentsEntry]()
    for section in kept[:first_part]:
        if section.heading:
            anchor = _anchor(section, front)
            if section.level == 2:
                contents.append(ContentsEntry(section.text, f"#{anchor}"))
    front_tokens = [*preamble, *(token for section in kept[:first_part] for token in section.tokens)]
    parts: list[ReportPart] = []
    paths = Anchors()
    for heading, below in _parts(kept[first_part:]):
        path, page = paths.add(heading.text), Anchors()
        href = report_part_href(address, path)
        entries: list[ContentsEntry] = []
        for section in below:
            anchor = _anchor(section, page)
            if section.level == 2:
                entries.append(ContentsEntry(section.text, f"{href}#{anchor}"))
        contents.append(ContentsEntry(heading.text, href, tuple(entries)))
        tokens = [*heading.body, *(token for section in below for token in section.tokens)]
        parts.append(
            ReportPart(heading.text, path, _render(tokens, caselist=caselist, team_pages=False, anchors=page))
        )
    return RenderedReport(
        title=title,
        front_html=_render(front_tokens, caselist=caselist, team_pages=False, anchors=front),
        contents=tuple(contents),
        parts=tuple(parts),
    )


def _parts(sections: Sequence[_Section]) -> list[tuple[_Section, list[_Section]]]:
    """Each `#` part's heading and the sections under it, up to the next part."""
    parts: list[tuple[_Section, list[_Section]]] = []
    for section in sections:
        if section.level == 1:
            parts.append((section, []))
        elif parts:
            parts[-1][1].append(section)
    return parts


def render_school_view(markdown: str, caselist: str, *, topic: str | None = None) -> RenderedSchoolView:
    """`schools.md` as its pages: the front page, and one page per school and per position. Their links to
    each other stay under the report's own address, as :func:`render_report`'s do."""
    address = landscape_address(caselist, topic)
    preamble, sections = _split(_MARKDOWN.parse(markdown))
    in_file = _anchors_in_file(sections)
    title, sections = _title(sections)
    front = Anchors()
    by_school_at = _index_of(sections, 2, _BY_SCHOOL)
    by_position_at = _index_of(sections, 2, _BY_POSITION)
    if by_school_at is None or by_position_at is None or by_position_at < by_school_at:
        # Not the view `v1-e32-t04` writes: shown whole on its front page, with no pages under it.
        header = _render(
            [*preamble, *(token for one in sections for token in one.tokens)],
            caselist=caselist,
            team_pages=True,
            anchors=front,
        )
        return RenderedSchoolView(title, header, (), "", "", (), "", "", (), front_body_html=f"{header}\n")
    header_tokens = [*preamble, *(token for one in sections[:by_school_at] for token in one.tokens)]
    header = _render(header_tokens, caselist=caselist, team_pages=True, anchors=front)
    by_school, by_position = sections[by_school_at], sections[by_position_at]
    by_school_anchor, by_position_anchor = _anchor(by_school, front), _anchor(by_position, front)
    stray, schools = _cut_schools(sections[by_school_at + 1 : by_position_at])
    rest = sections[by_position_at + 1 :]
    kinds_end = next((index for index, one in enumerate(rest) if one.level <= 2), len(rest))
    view = RenderedSchoolView(
        title=title,
        header_html=header,
        contents=(
            ContentsEntry(by_school.text, f"#{by_school_anchor}"),
            ContentsEntry(by_position.text, f"#{by_position_anchor}"),
        ),
        by_school_anchor=by_school_anchor,
        by_school_lead_html=_render(
            [*by_school.body, *(token for one in stray for token in one.tokens)],
            caselist=caselist,
            team_pages=True,
            anchors=front,
        ),
        schools=_schools(schools, caselist, address, in_file),
        by_position_anchor=by_position_anchor,
        by_position_lead_html=_render(by_position.body, caselist=caselist, team_pages=True, anchors=front),
        kinds=_kinds(rest[:kinds_end], caselist, address, front),
        rest_html=_render(
            [token for one in rest[kinds_end:] for token in one.tokens],
            caselist=caselist,
            team_pages=True,
            anchors=front,
        ),
    )
    return dataclasses.replace(view, front_body_html=_front_body(view, address))


def _front_body(view: RenderedSchoolView, address: str) -> str:
    """The school view's front page between its body's tags, byte for byte as its template wrote it
    before `v1-e32-t57` (the golden pages hold it): headings and addresses escaped as Jinja's
    autoescape and `urlencode` do."""
    out = [f"{view.header_html}\n", "\n"]
    out.append(f'<h2 id="{_text(view.by_school_anchor)}">By school</h2>\n{view.by_school_lead_html}\n')
    out.append('<ul class="landscape-index">\n')
    out += [
        f'<li><a href="{_text(address)}/schools/{_text(quote(school.path))}">'
        f"{_text(school.heading)}</a></li>\n"
        for school in view.schools
    ]
    out.append("</ul>\n")
    out.append(f'<h2 id="{_text(view.by_position_anchor)}">By position</h2>\n{view.by_position_lead_html}\n')
    for kind in view.kinds:
        out.append(f'<h3 id="{_text(kind.anchor)}">{_text(kind.heading)}</h3>\n{kind.lead_html}\n')
        out.append('<ul class="landscape-index">\n')
        out += [
            f'<li><a href="{_text(position_href(address, position.path))}"><code>'
            f"{_text(position.heading)}</code></a></li>\n"
            for position in kind.positions
        ]
        out += [f"<li>{_text(heading)}</li>\n" for heading in kind.unaddressed]
        out.append("</ul>\n")
    out.append(f"{view.rest_html}\n")
    return "".join(out)


_ESCAPES: Final = {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&#34;", "'": "&#39;"}


def _text(text: str) -> str:
    """`text` escaped as Jinja's autoescape (MarkupSafe) escapes it, entity for entity."""
    return "".join(_ESCAPES.get(character, character) for character in text)


@dataclass(slots=True)
class _School:
    """A school's heading and blocks, and each of its teams: a `####` heading and what is under it."""

    section: _Section
    teams: list[tuple[_Section, list[_Section]]] = field(
        default_factory=list[tuple[_Section, list[_Section]]]
    )


def _cut_schools(sections: Sequence[_Section]) -> tuple[list[_Section], list[_School]]:
    """The sections under "By school" as schools: a heading above `####` is a school, a `####` one of the
    school's teams, and a deeper heading stays inside its team, or its school before any team
    (`v1-e32-t57`). A `####` or deeper before any school makes no page: it is returned first, for the
    front page."""
    stray: list[_Section] = []
    schools: list[_School] = []
    for section in sections:
        if section.level < _TEAM_LEVEL:
            schools.append(_School(section))
        elif not schools:
            stray.append(section)
        elif section.level == _TEAM_LEVEL:
            schools[-1].teams.append((section, []))
        elif schools[-1].teams:
            schools[-1].teams[-1][1].append(section)
        else:
            schools[-1].section.body += section.tokens
    return stray, schools


def _schools(
    schools: Sequence[_School], caselist: str, address: str, in_file: Mapping[int, str]
) -> tuple[LandscapePiece, ...]:
    paths = Anchors()
    pieces: list[LandscapePiece] = []
    for school in schools:
        path, team_paths = paths.add(school.section.text), Anchors()
        teams = tuple(
            LandscapePiece(
                heading=team.text,
                path=team_paths.add(team.text),
                body_html=_render(
                    [*team.body, *(token for one in below for token in one.tokens)],
                    caselist=caselist,
                    team_pages=True,
                    anchors=Anchors(),
                ),
            )
            for team, below in school.teams
        )
        # A link to one of this school's team headings, by its anchor in the file, goes to its page.
        team_rounds = {
            in_file[id(team)]: team_href(address, path, piece.path)
            for (team, _), piece in zip(school.teams, teams, strict=True)
        }
        pieces.append(
            LandscapePiece(
                heading=school.section.text,
                path=path,
                body_html=_render(
                    school.section.body,
                    caselist=caselist,
                    team_pages=True,
                    anchors=Anchors(),
                    team_rounds=team_rounds,
                ),
                teams=teams,
            )
        )
    return tuple(pieces)


def team_href(address: str, school: str, team: str) -> str:
    """Where a team's page is: under its school's (`v1-e32-t57`)."""
    return f"{address}/schools/{quote(school)}/{quote(team)}"


def _anchors_in_file(sections: Sequence[_Section]) -> dict[int, str]:
    """Each heading's anchor in the whole file, by the section's identity, as `render.py` links a team."""
    anchors = Anchors()
    return {id(section): anchors.add(section.text) for section in sections}


def _kinds(
    sections: Sequence[_Section], caselist: str, address: str, front: Anchors
) -> tuple[PositionKind, ...]:
    kinds: list[PositionKind] = []
    seen: set[str] = set()
    for section in sections:
        if section.level == 3:
            lead = _render(section.body, caselist=caselist, team_pages=True, anchors=front)
            kinds.append(PositionKind(section.text, _anchor(section, front), lead, ()))
            continue
        if not kinds:
            kinds.append(PositionKind(_UNKINDED, front.add(_UNKINDED), "", ()))
        kind = kinds[-1]
        if not is_position_id(section.text) or section.text in seen:
            kinds[-1] = PositionKind(
                kind.heading, kind.anchor, kind.lead_html, kind.positions, (*kind.unaddressed, section.text)
            )
            continue
        seen.add(section.text)
        piece = LandscapePiece(
            heading=section.text,
            path=section.text,
            body_html=_render(section.body, caselist=caselist, team_pages=True, anchors=Anchors()),
            kind=kind.heading,
        )
        piece = _position_pages(piece, section.body, address)
        kinds[-1] = PositionKind(kind.heading, kind.anchor, kind.lead_html, (*kind.positions, piece))
    return tuple(kinds)


# --------------------------------------------------------------------------------------------
# A position on several pages (v1-e32-t71)
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Row:
    """One row of a position's table: the school and team code its first two cells name, and its HTML."""

    school: str
    team: str
    html: str


def _position_pages(piece: LandscapePiece, tokens: Sequence[Token], address: str) -> LandscapePiece:
    """`piece`, a position's one page, or its first page with the later ones when it is past the limit.

    `tokens` are its body's, their links already checked by :func:`_render`."""
    room = POSITION_PAGE_LIMIT - PAGE_FRAME_ALLOWANCE
    tables = [index for index, token in enumerate(tokens) if token.type == "table_open"]
    if _size(piece.body_html) <= room or len(tables) != 1 or tokens[-1].type != "table_close":
        return piece
    table = tables[0]
    lead = _html(tokens[:table])
    head, rows, foot = _table(tokens[table:])
    teams = len({(row.school.casefold(), row.team) for row in rows})

    # Every page is packed as if its number and the count had as many digits as they could need.
    widest = 10 ** len(str(len(rows))) - 1
    above, below = _turns(piece, address, widest - 1, widest, teams)
    room -= _size(above + head + foot + below)
    pages = _packed(rows, first_room=room - _size(lead), room=room)
    if len(pages) == 1:
        return piece

    cut: list[LandscapePiece] = []
    for number, held in enumerate(pages, start=1):
        above, below = _turns(piece, address, number, len(pages), teams if number == 1 else None)
        if number == 1:
            above += lead
        elif held[0].school.casefold() == pages[number - 2][-1].school.casefold():
            above += _continued(held[0].school, number - 1)
        body = "".join([above, head, *(row.html for row in held), foot, below])
        place = f"page {number} of {len(pages)}"
        cut.append(dataclasses.replace(piece, path=str(number), body_html=body, place=place))
    return dataclasses.replace(cut[0], path=piece.path, later_pages=tuple(cut[1:]))


def _packed(rows: Sequence[_Row], *, first_room: int, room: int) -> list[list[_Row]]:
    """`rows` in order on as few pages as hold them, a school parted only when no page would hold it."""
    pages: list[list[_Row]] = [[]]
    left = first_room
    for _, run in groupby(rows, key=lambda row: row.school.casefold()):
        school = list(run)
        stretches = [school]
        if _rows_size(school) > (room if pages[-1] else left):
            stretches = [list(team) for _, team in groupby(school, key=lambda row: row.team)]
        for nth, stretch in enumerate(stretches):
            size = _rows_size(stretch)
            if pages[-1] and size > left:
                left = room - (_size(_continued(stretch[0].school, len(rows))) if nth else 0)
                pages.append([])
            pages[-1] += stretch
            left -= size
    return pages


def _table(tokens: Sequence[Token]) -> tuple[str, list[_Row], str]:
    """A table's HTML up to its first body row, each of those rows, and its HTML after the last."""
    opens = [index for index, token in enumerate(tokens) if token.type == "tr_open"]
    closes = [index for index, token in enumerate(tokens) if token.type == "tr_close"]
    if len(opens) == 1:
        return _html(tokens), [], ""
    rows: list[_Row] = []
    for start, end in zip(opens[1:], closes[1:], strict=True):
        row = tokens[start : end + 1]
        named = [_plain(token) for token in row if token.type == "inline"]
        rows.append(_Row(school=named[0], team="".join(named[1:2]), html=_html(row)))
    return _html(tokens[: opens[1]]), rows, _html(tokens[closes[-1] + 1 :])


def _turns(
    piece: LandscapePiece, address: str, number: int, count: int, teams: int | None
) -> tuple[str, str]:
    """Which page this is and its links to its neighbors, above its table, and the links again below it."""
    in_all = "" if teams is None else f" {teams:,} teams in all."
    links = ""
    for turn, rel, to in (("Previous", "prev", number - 1), ("Next", "next", number + 1)):
        if 1 <= to <= count:
            href = position_href(address, piece.path, to)
            links += f'<li><a href="{_text(href)}" rel="{rel}">{turn}: page {to} of {count}</a></li>\n'
    pages = f'<nav class="pages" aria-label="Pages of {_text(piece.heading)}'
    return (
        f'<p>Page {number} of {count}.{in_all}</p>\n{pages}">\n<ul>\n{links}</ul>\n</nav>\n',
        f'{pages}, below its table">\n<ul>\n{links}</ul>\n</nav>\n',
    )


def _continued(school: str, page: int) -> str:
    return f"<p>{_text(school)}, continued from page {page}.</p>\n"


def position_href(address: str, position: str, number: int = 1) -> str:
    """Where a position's page is: its own address under the report's, then its number (`v1-e32-t71`)."""
    first = f"{address}/positions/{quote(position)}"
    return first if number == 1 else f"{first}/{number}"


def _html(tokens: Sequence[Token]) -> str:
    return _MARKDOWN.renderer.render(list(tokens), _MARKDOWN.options, {})


def _size(html: str) -> int:
    return len(html.encode("utf-8"))


def _rows_size(rows: Sequence[_Row]) -> int:
    return sum(_size(row.html) for row in rows)


# --------------------------------------------------------------------------------------------
# Tokens
# --------------------------------------------------------------------------------------------


def _split(tokens: Sequence[Token]) -> tuple[list[Token], list[_Section]]:
    """The blocks before the first top-level heading, and each top-level heading with its blocks."""
    preamble: list[Token] = []
    sections: list[_Section] = []
    index = 0
    while index < len(tokens):
        token = tokens[index]
        if token.type == "heading_open" and token.level == 0:
            heading = list(tokens[index : index + 3])
            sections.append(_Section(level=int(token.tag[1]), text=_plain(heading[1]), heading=heading))
            index += 3
            continue
        (sections[-1].body if sections else preamble).append(token)
        index += 1
    return preamble, sections


def _title(sections: list[_Section]) -> tuple[str, list[_Section]]:
    """The file's `#` title, which the page's own `<h1>` shows, and the sections after it."""
    if sections and sections[0].level == 1:
        return sections[0].text, [_Section(0, "", [], sections[0].body), *sections[1:]]
    return "", sections


def _without_contents(sections: Sequence[_Section]) -> list[_Section]:
    """`sections` less the bundle's own `## Contents` and anything under it."""
    kept: list[_Section] = []
    skipping = False
    for section in sections:
        if section.level == 2 and section.text == _CONTENTS_HEADING:
            skipping = True
            continue
        if skipping and 0 < section.level <= 2:
            skipping = False
        if not skipping:
            kept.append(section)
    return kept


def _index_of(sections: Sequence[_Section], level: int, text: str) -> int | None:
    return next((index for index, one in enumerate(sections) if (one.level, one.text) == (level, text)), None)


def _anchor(section: _Section, anchors: Anchors) -> str:
    """Give `section`'s heading its anchor on the page `anchors` is for, and return it."""
    anchor = anchors.add(section.text)
    if section.heading:
        section.heading[0].attrSet("id", anchor)
    return anchor


def _plain(inline: Token) -> str:
    """A heading's words as they read: text, code and line breaks, with no markup."""
    words: list[str] = []
    for child in inline.children or []:
        if child.type in ("text", "code_inline"):
            words.append(child.content)
        elif child.type in ("softbreak", "hardbreak"):
            words.append(" ")
        elif child.type == "image":
            words.append(_plain(child))
    return "".join(words).strip()


def _render(
    tokens: Sequence[Token],
    *,
    caselist: str,
    team_pages: bool,
    anchors: Anchors,
    team_rounds: Mapping[str, str] | None = None,
) -> str:
    """`tokens` as one page's HTML: each heading not yet anchored gets its anchor, then each link is
    checked against the page's anchors, and `team_rounds`' anchors go to their teams' pages."""
    for index, token in enumerate(tokens):
        if token.type == "heading_open" and token.attrGet("id") is None:
            token.attrSet("id", anchors.add(_plain(tokens[index + 1])))
    for token in tokens:
        if token.type == "inline" and token.children:
            token.children = _checked(
                token.children,
                caselist=caselist,
                team_pages=team_pages,
                anchors=anchors,
                team_rounds=team_rounds or {},
            )
    return _html(tokens)


def _checked(
    children: Sequence[Token],
    *,
    caselist: str,
    team_pages: bool,
    anchors: Anchors,
    team_rounds: Mapping[str, str],
) -> list[Token]:
    """An inline run with each link checked: kept, sent to a team's page, opened in a new tab, or
    reduced to its text."""
    kept: list[Token] = []
    open_links: list[LandscapeLink | None] = []
    for child in children:
        if child.type == "link_open":
            href = str(child.attrGet("href") or "")
            allowed = landscape_link(
                href, caselist=caselist, anchors=anchors, team_pages=team_pages, team_rounds=team_rounds
            )
            open_links.append(allowed)
            if allowed is LandscapeLink.TEAM_ROUNDS:
                child.attrSet("href", team_rounds[href.removeprefix("#")])
            if allowed is LandscapeLink.TEAM_PAGE:
                child.attrSet("target", "_blank")
                child.attrSet("rel", "noopener noreferrer")
            if allowed is not None:
                kept.append(child)
        elif child.type == "link_close":
            allowed = open_links.pop() if open_links else None
            if allowed is LandscapeLink.TEAM_PAGE:
                kept.append(Token("html_inline", "", 0, content=_NEW_TAB))
            if allowed is not None:
                kept.append(child)
        elif child.type == "image":
            kept.append(Token("text", "", 0, content=_plain(child)))
        else:
            kept.append(child)
    return kept
