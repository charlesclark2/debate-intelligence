"""Where each argument's blocks are in `report.md`, read as `render.py` writes it (`v1-e39-t43`).

A report says what it knows of one argument in several sections: its row in its kind's table, its impact
cards and link chain, an aff's advantages, a counterplan's texts and planks, its overviews. The pilot shows a
part of the report as a short list and each argument on a page of its own, so :func:`split_report` gives every
block of a part one home: the list, one argument's page, or the list's closed "How this was counted".

The file is read as it is written: an argument is found by the position id in its row, its marker line or its
heading, never by its name or by where it stands. The renderer writes each of those in one shape, with the id
as code after the name, and a team's quoted words stand only in table cells and list items, where no marker is
looked for. So nothing about `report.md` changes, and a report stored before this task is cut the same way.

A report this cannot be sure of is not cut at all: :func:`split_report` gives `None`, and the pilot shows its
parts as it did. That is a report with no row that names an argument; a row with no readable id or number of
teams; one id in two rows; a bold line in an argument's place that is not a marker; or an aff with no table
under it. A section this does not know stays on the list as it is written. No block is ever dropped.

Nothing here renders or changes a token; :mod:`debate_core.arguments.landscape.pages` does both.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from typing import Final

from markdown_it.token import Token

from debate_core.arguments.landscape.page_sections import Section, blocks, plain, plain_run
from debate_core.domain.landscape_pages import is_position_id

__all__ = ["Argument", "ArgumentPiece", "CountedSection", "Kind", "PartList", "SideList", "split_report"]

IMPACTS: Final = "Most-read impacts"
FRAMEWORK: Final = "Framework cards"
LINK_CHAIN: Final = "Link chain"

_SIDES: Final = {
    "Affirmative positions": "aff",
    "Negative positions": "neg",
    "Positions either side reads": "all",
}
"""The sections whose tables list the arguments, and which teams each one's share is of."""
_IMPACT_CARDS: Final = ": impact cards"
_AFFS: Final = "Advantages by affirmative"
_KRITIKAL: Final = "Kritikal affirmatives"
_QUOTED: Final = ("Counterplan texts, alternatives and roles of the ballot", "Counterplan planks")
_OVERVIEWS: Final = "Overviews"
_UNCLASSIFIED: Final = "Unclassified"
_ARGUES: Final = "What it argues: "
_NO_CARD: Final = ("No labelled card: ", "No card found: ")
"""The roles a link chain lacks; the second once a model has sorted the unlabelled cards (`v1-e32-t76`)."""
_FRAMEWORK_ROW: Final = ["Framework"]
_SORTED_FRAMEWORK_ROW: Final = ["Framework (Sorted by AI)"]
_COUNT: Final = re.compile(r"^[0-9][0-9,]*$")
_SHARE: Final = re.compile(r"^(?:100(?:\.0+)?|[0-9]{1,2}(?:\.[0-9]+)?)%$")
_DISCLOSED: Final = re.compile(
    r"by (?P<all>[0-9,]+) teams?: [0-9,]+ aff rounds? by (?P<aff>[0-9,]+) teams?, "
    r"[0-9,]+ neg rounds? by (?P<neg>[0-9,]+) teams?"
)


@dataclass(slots=True)
class ArgumentPiece:
    """Some of an argument's blocks under one heading of its page."""

    heading: str
    tokens: list[Token] = field(default_factory=list[Token])
    notes: list[str] = field(default_factory=list[str])
    """What the argument's own line said after its name, as a sentence: `No labelled impact card.`"""


@dataclass(slots=True)
class Argument:
    id: str
    label: str
    teams: int | None = None
    share: str | None = None
    """Its share of teams exactly as its row prints it: `83.3%`."""
    disclosed: int | None = None
    """The teams its share is of, when `teams` over them is the share the report prints."""
    argues: list[Token] = field(default_factory=list[Token])
    """The paragraph `What it argues: ...`."""
    pieces: list[ArgumentPiece] = field(default_factory=list[ArgumentPiece])
    row: list[Token] = field(default_factory=list[Token])
    """Its own row of its kind's table, with the table's header."""
    moved_section: Section | None = None
    """A whole section of the list that is now on this argument's page."""

    def piece(self, heading: str) -> ArgumentPiece:
        for one in self.pieces:
            if one.heading == heading:
                return one
        self.pieces.append(ArgumentPiece(heading))
        return self.pieces[-1]

    @property
    def argues_words(self) -> str:
        """What it argues, as its one sentence with no label before it."""
        return plain(self.argues[1]).removeprefix(_ARGUES) if self.argues else ""


@dataclass(slots=True)
class Kind:
    """One kind of argument on a list, most teams first, and any block of its section that is no table."""

    heading: Section | str
    """Its heading in the report; or the name of the one that arguments with no row stand under."""
    arguments: list[Argument] = field(default_factory=list[Argument])
    other: list[Token] = field(default_factory=list[Token])


@dataclass(slots=True)
class SideList:
    section: Section
    kinds: list[Kind] = field(default_factory=list[Kind])


@dataclass(slots=True)
class CountedSection:
    """A section, or what is left of one, under "How this was counted"."""

    section: Section
    """Its heading; its own body is not used."""
    inner: bool
    """Whether it stood inside the counted section before it."""
    tokens: list[Token] = field(default_factory=list[Token])


@dataclass(slots=True)
class PartList:
    """One `#` part as a list: its arguments by kind, the sections shown under them, and what was counted."""

    lead: list[Token] = field(default_factory=list[Token])
    sides: list[SideList] = field(default_factory=list[SideList])
    unlisted: list[Kind] = field(default_factory=list[Kind])
    """Arguments with a block in this part and no row in any table."""
    shown: list[Section] = field(default_factory=list[Section])
    counted: list[CountedSection] = field(default_factory=list[CountedSection])

    @property
    def arguments(self) -> list[Argument]:
        kinds = [*(kind for side in self.sides for kind in side.kinds), *self.unlisted]
        return [argument for kind in kinds for argument in kind.arguments]


type _Placing = Callable[[Argument, str, Sequence[list[Token]]], None]
"""Gives an argument the blocks under its marker: :func:`_impacts` or :func:`_quoted`."""


class _NotReadableError(Exception):
    """The report does not say safely which argument a block is of."""


def split_report(
    front: Sequence[Token], parts: Sequence[tuple[Section, Sequence[Section]]]
) -> list[PartList] | None:
    """Each part as its list, every argument holding its own blocks, or `None` to show the parts as written.

    `front` is the report's front page, which says how many teams disclosed on each side."""
    split = _Split(_disclosed(front))
    try:
        for heading, below in parts:
            split.list_arguments(heading, below)
        if not split.arguments:
            return None
        for (_, below), page in zip(parts, split.pages, strict=True):
            split.place_sections(below, page)
    except _NotReadableError:
        return None
    return split.pages


class _Split:
    def __init__(self, disclosed: dict[str, int]) -> None:
        self.arguments: dict[str, Argument] = {}
        self.pages: list[PartList] = []
        self._disclosed = disclosed

    # The tables that list the arguments, first, so that a block may stand in an earlier part than its row.

    def list_arguments(self, heading: Section, below: Sequence[Section]) -> None:
        page = PartList(lead=list(heading.body))
        for section, inner in _by_section(below):
            if section.text in _SIDES:
                side = SideList(section)
                page.sides.append(side)
                side.kinds = [self._kind(one, _SIDES[section.text]) for one in inner if one.level == 3]
        self.pages.append(page)

    def _kind(self, section: Section, side: str) -> Kind:
        kind = Kind(section)
        for block in blocks(section.body):
            if block[0].type != "table_open":
                kind.other += block
                continue
            head, rows, foot = _table(block)
            names = _cells(head)
            if names[:1] != ["Position"] or "Teams" not in names:
                raise _NotReadableError
            for row in rows:
                cells = _cells(row)
                named = _named(_first_inline(row))
                teams = cells[names.index("Teams")]
                if named is None or named.rest or named.id in self.arguments or not _COUNT.match(teams):
                    raise _NotReadableError
                share = cells[names.index("Share of teams")] if "Share of teams" in names else ""
                argument = Argument(named.id, named.label, teams=int(teams.replace(",", "")))
                argument.share = share if _SHARE.match(share) else None
                argument.disclosed = _share_of(argument, self._disclosed.get(side))
                argument.row = [*head, *row, *foot]
                self.arguments[named.id] = argument
                kind.arguments.append(argument)
        kind.arguments.sort(key=lambda one: -(one.teams or 0))
        return kind

    # Every other block, to an argument, to what was counted, or left on the list.

    def place_sections(self, below: Sequence[Section], page: PartList) -> None:
        for section, inner in _by_section(below):
            if section.text in _SIDES:
                for one in inner:
                    if one.level == 4 and one.text.endswith(_IMPACT_CARDS):
                        page.counted.append(CountedSection(one, False, self._marked(one, page, _impacts)))
                    elif one.level != 3:
                        page.shown.append(one)
            elif section.text in _QUOTED:
                page.counted.append(CountedSection(section, False, self._marked(section, page, _quoted)))
                page.counted += [CountedSection(one, True, self._marked(one, page, _quoted)) for one in inner]
            elif section.text == _AFFS:
                left = list(section.body)
                for one in inner:
                    left += self._aff(one, page)
                page.counted.append(CountedSection(section, False, left))
            elif section.text == _KRITIKAL and not inner:
                self._kritikal(section, page)
            elif section.text == _OVERVIEWS and not inner:
                page.counted.append(CountedSection(section, False, self._overviews(section)))
            elif section.text == _UNCLASSIFIED:
                page.counted.append(CountedSection(section, False, list(section.body)))
                page.counted += [CountedSection(one, True, list(one.body)) for one in inner]
            else:
                page.shown += [section, *inner]

    def _argument(self, named: _Named, page: PartList, heading: str) -> Argument:
        """The argument `named` is; one that no table holds is listed under the `heading` it stands under."""
        if named.id not in self.arguments:
            kind = next((one for one in page.unlisted if one.heading == heading), None)
            if kind is None:
                kind = Kind(heading)
                page.unlisted.append(kind)
            self.arguments[named.id] = Argument(named.id, named.label)
            kind.arguments.append(self.arguments[named.id])
        return self.arguments[named.id]

    def _marked(self, section: Section, page: PartList, place: _Placing) -> list[Token]:
        """The blocks under each marker to its argument, and the blocks before the first one back."""
        before: list[Token] = []
        argument: Argument | None = None
        under: list[list[Token]] = []
        for block in blocks(section.body):
            if block[0].type == "paragraph_open" and _opens_bold(block[1]):
                named = _named(block[1])
                if named is None:
                    raise _NotReadableError
                if argument is not None:
                    place(argument, section.text, under)
                argument, under = self._argument(named, page, section.text), []
                if named.rest:
                    heading = IMPACTS if place is _impacts else section.text
                    argument.piece(heading).notes.append(named.rest)
            elif argument is None:
                before += block
            else:
                under.append(block)
        if argument is not None:
            place(argument, section.text, under)
        return before

    def _aff(self, section: Section, page: PartList) -> list[Token]:
        """An aff's blocks, its table of advantages last, to the aff; what follows them is the section's."""
        named = _named(section.heading[1])
        body = blocks(section.body)
        table = next((index for index, one in enumerate(body) if one[0].type == "table_open"), None)
        if named is None or table is None:
            raise _NotReadableError
        end = table + 1
        if end < len(body) and _words(body[end]).startswith("And "):
            end += 1
        argument = self._argument(named, page, _AFFS)
        if named.rest:
            argument.piece(_AFFS).notes.append(named.rest)
        _quoted(argument, _AFFS, body[:end])
        return [token for block in body[end:] for token in block]

    def _kritikal(self, section: Section, page: PartList) -> None:
        """The whole section to the one argument its first paragraph names."""
        body = blocks(section.body)
        codes = (
            [one.content for one in (body[0][1].children or []) if one.type == "code_inline"] if body else []
        )
        argument = self.arguments.get(codes[0]) if codes else None
        if argument is None or argument.moved_section is not None:
            page.counted.append(CountedSection(section, False, list(section.body)))
            return
        argument.moved_section = section
        argument.piece(section.text).tokens += section.body

    def _overviews(self, section: Section) -> list[Token]:
        """Each row to the argument it names; the rest of the section, and a row that names none, back."""
        left: list[Token] = []
        for block in blocks(section.body):
            if block[0].type != "table_open":
                left += block
                continue
            head, rows, foot = _table(block)
            kept: list[Token] = []
            for row in rows:
                named = _named(_first_inline(row))
                argument = self.arguments.get(named.id) if named is not None else None
                if argument is None:
                    kept += row
                else:
                    argument.piece(section.text).tokens += [*head, *row, *foot]
            if kept or not rows:
                left += [*head, *kept, *foot]
        return left


# --------------------------------------------------------------------------------------------
# An argument's blocks, in the order they are written
# --------------------------------------------------------------------------------------------


def _quoted(argument: Argument, heading: str, under: Sequence[list[Token]]) -> None:
    """Every block but what the argument argues, under the heading of the section it stands in."""
    for block in _without_argues(argument, under):
        argument.piece(heading).tokens += block


def _impacts(argument: Argument, heading: str, under: Sequence[list[Token]]) -> None:
    """The ranked impacts, the framework cards and the link chain, each under its own heading."""
    del heading
    current = IMPACTS
    for block in _without_argues(argument, under):
        words = _words(block)
        if words == f"{LINK_CHAIN}:":
            current = LINK_CHAIN
            argument.piece(current)
            continue
        if words.startswith(_NO_CARD):
            current = LINK_CHAIN
        if current == IMPACTS and block[0].type == "table_open":
            _impact_table(argument, block)
        else:
            argument.piece(current).tokens += block


def _without_argues(argument: Argument, under: Sequence[list[Token]]) -> list[list[Token]]:
    """`under` less the line saying what the argument argues, which its page says once."""
    left: list[list[Token]] = []
    for block in under:
        if _words(block).startswith(_ARGUES):
            if not argument.argues:
                argument.argues = block
                continue
            if _words(block) == _words(argument.argues):
                continue
        left.append(block)
    return left


def _impact_table(argument: Argument, block: Sequence[Token]) -> None:
    """The ranked impacts, and apart from them the rows that hold a framework card in the rank's place."""
    head, rows, foot = _table(block)
    framework = [row for row in rows if _cells(row)[:1] in (_FRAMEWORK_ROW, _SORTED_FRAMEWORK_ROW)]
    ranked = [token for row in rows if row not in framework for token in row]
    if ranked or not framework:
        argument.piece(IMPACTS).tokens += [*head, *ranked, *foot]
    if framework:
        empty = _cells(head)[-1:] == ["Scenario"] and not any(_cells(row)[-1] for row in framework)
        last = -1 if empty else None
        # The first cell only repeats the heading, unless it says a model chose the role (`v1-e32-t76`).
        first = 0 if any(_cells(row)[:1] == _SORTED_FRAMEWORK_ROW for row in framework) else 1
        argument.piece(FRAMEWORK).tokens += [
            *_columns(head, first, last),
            *(token for row in framework for token in _columns(row, first, last)),
            *foot,
        ]


# --------------------------------------------------------------------------------------------
# Reading tokens
# --------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class _Named:
    label: str
    id: str
    rest: str
    """What the line adds after the id, as a sentence; empty when it adds nothing."""


def _named(inline: Token) -> _Named | None:
    """A line that names an argument: its label, its id as code in brackets, and what `:` or `,` adds."""
    children = [one for one in (inline.children or []) if one.type not in ("strong_open", "strong_close")]
    at = next((index for index, one in enumerate(children) if one.type == "code_inline"), None)
    if at is None or not is_position_id(children[at].content):
        return None
    label, after = plain_run(children[:at]), plain_run(children[at + 1 :])
    if not label.endswith(" (") or not label[:-2].strip() or not after.startswith(")"):
        return None
    rest = after[1:].strip()
    if rest and rest[0] not in ":,":
        return None
    rest = rest[1:].strip().rstrip(".")
    return _Named(
        label=label[:-2].strip(),
        id=children[at].content,
        rest=f"{rest[0].upper()}{rest[1:]}." if rest else "",
    )


def _opens_bold(inline: Token) -> bool:
    return next((one.type for one in inline.children or [] if one.type != "text" or one.content), "") == (
        "strong_open"
    )


def _words(block: Sequence[Token]) -> str:
    return plain(block[1]) if block[0].type == "paragraph_open" else ""


def _by_section(below: Sequence[Section]) -> list[tuple[Section, list[Section]]]:
    """Each `##` section with the deeper ones under it; a deeper one before any stands alone."""
    found: list[tuple[Section, list[Section]]] = []
    for section in below:
        if section.level > 2 and found and found[-1][0].level == 2:
            found[-1][1].append(section)
        else:
            found.append((section, []))
    return found


def _table(block: Sequence[Token]) -> tuple[list[Token], list[list[Token]], list[Token]]:
    """A table up to its first body row, each of those rows, and the table after the last."""
    opens = [index for index, token in enumerate(block) if token.type == "tr_open"][1:]
    closes = [index for index, token in enumerate(block) if token.type == "tr_close"][1:]
    if not opens:
        return list(block), [], []
    rows = [list(block[start : end + 1]) for start, end in zip(opens, closes, strict=True)]
    return list(block[: opens[0]]), rows, list(block[closes[-1] + 1 :])


def _cells(row: Sequence[Token]) -> list[str]:
    return [plain(token) for token in row if token.type == "inline"]


def _first_inline(row: Sequence[Token]) -> Token:
    return next(token for token in row if token.type == "inline")


def _columns(row: Sequence[Token], first: int, last: int | None) -> list[Token]:
    """`row`, or a table's header, from its cell `first`, and less its last one when `last` is -1."""
    opens = [index for index, token in enumerate(row) if token.type in ("th_open", "td_open")]
    kept = opens[first:last]
    dropped = {index + step for index in opens if index not in kept for step in range(3)}
    return [token for index, token in enumerate(row) if index not in dropped]


def _disclosed(front: Sequence[Token]) -> dict[str, int]:
    """The teams that disclosed on each side, from the front page's `Disclosures counted` row."""
    words = [plain(token) for token in front if token.type == "inline"]
    for name, said in zip(words, words[1:], strict=False):
        found = _DISCLOSED.search(said) if name == "Disclosures counted" else None
        if found is not None:
            return {side: int(number.replace(",", "")) for side, number in found.groupdict().items()}
    return {}


def _share_of(argument: Argument, disclosed: int | None) -> int | None:
    """`disclosed`, when the argument's teams over them is the share its row prints, to its one decimal.

    A row counts a team that read the argument on either side and shares only those that read it on its own,
    so the two can differ, and then no "X of Y teams" would be true."""
    if argument.teams is None or argument.share is None or not disclosed:
        return None
    share = (Decimal(100 * argument.teams) / disclosed).quantize(Decimal("0.1"), ROUND_HALF_UP)
    return disclosed if f"{share}%" == argument.share else None
