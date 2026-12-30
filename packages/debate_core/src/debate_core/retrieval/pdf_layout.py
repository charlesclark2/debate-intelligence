"""From a PDF's positioned lines to paragraphs: the rules that decide what is body text (v1-e04-t04).

The PDF adapter (`debate_core.integrations.pdf_extractor`) reads each page's lines, with where each
starts and its type size, in the order the page draws them. Everything after that is decided here,
without a PDF library, so every rule can be tested and broken on purpose with lines written by hand.
The rules are the PM's rulings of 2026-10-25 on the session's proposal, recorded in
`docs/session-reports/v1-e04-t04-content-extraction.md`.

## Running headers, footers and page numbers

Only the :data:`EDGE_ZONE_LINES` lines nearest the top of a page and the same number nearest its
bottom are ever candidates, by position on the page. Of those:

* a line whose exact text (whitespace collapsed) is in an edge zone on two or more pages is a
  running header or footer;
* then, the outermost line left at each end of a page is a page number when its *whole* text is a
  page-number form (a bare integer, `Page n`, `n of m`, `Page n of m`, `- n -`, or a lowercase roman
  numeral) and its number advances with the page: the same offset from the page's position in the
  file on two or more pages. `Table 2` and `Table 3` are not forms, so captions stay.

From `pdf-layout-3` (v1-e09-t53) two more come out:

* the outermost line at an end of a page, set apart from the text, that says the same on several pages but
  for the page's number in it ("416 A Synthetic Law Review", facing "2014] ON REVIVED SPECIES 417");
* a page's number alone at an edge on one page only, when other lines count the pages the same way.

Every other line stays, however short. A line that appears once is body text. Each removed line is returned
as a :class:`~debate_core.retrieval.extraction.RemovedLine`.

## Footnotes and captions at a page's foot

:mod:`~debate_core.retrieval.pdf_footnotes` says which lines are, once the running lines are gone, and which
raised marks in the body go with them. They come out before paragraphs are built, so a sentence that a note or
a page's end broke is one sentence again. A line that may be a footnote stays, and `left_out` says so.

## Joining a line that ends in a hyphen

Lines of one paragraph are joined with a space, except where a line ends in a hyphen or dash straight
after a non-space character: there they are joined with no space, the line-end character is kept or
dropped, and the join is returned as a :class:`~debate_core.retrieval.extraction.LineJoin`:

1. a soft hyphen (U+00AD) is dropped;
2. a dash, or a hyphen without a letter on both sides (`2019-|2024`), is kept;
3. between letters, the body text elsewhere decides. Both spellings, `left-right` and `leftright`,
   are counted as whole words, case-insensitively, leaving out the fragments on either side of any
   line-end break (only spellings that are not themselves broken count). The hyphenated form alone
   keeps the hyphen; the joined form alone drops it;
4. with neither or both, :mod:`~debate_core.retrieval.broken_words` asks the lines left out, a word list and
   the word's other endings, within limits, and drops the hyphen when one of them has the word joined
   (from `pdf-layout-4`, v1-e09-t95). Anything else keeps it, as UNDETERMINED.

Keeping is the answer whenever nothing can tell, because a kept hyphen loses no printed
character, and a dropped one can turn `cost-effective` into a word the author never wrote.

## Joined letters

A character that stands for "fi", "ffl" and the like becomes those letters (:func:`plain_line`) before
anything here is decided, so a word broken beside one is judged by its letters (v1-e09-t95).

## Paragraphs

A paragraph starts at a line set in a different type size, after a vertical gap larger than 1.3
times the page's median line spacing, or at a line indented by more than half its type size from
the line above. At a page break, or where a line moves up the page (the next column), the paragraph
carries on unless the line before ended a sentence, the type size changes or the new line is
indented from the one after it. Paragraph breaks move only whitespace, never a word.
"""

from __future__ import annotations

import re
import statistics
from collections import Counter, defaultdict
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace
from itertools import pairwise
from typing import Final

from debate_core.retrieval.broken_words import DocumentWords, breaks_an_address
from debate_core.retrieval.extraction import (
    DROPPING_DECISIONS,
    JoinDecision,
    LeftOut,
    LeftOutKind,
    LineEndCharacter,
    LineJoin,
    PageEdge,
    RemovalReason,
    RemovedLine,
)
from debate_core.retrieval.joined_letters import plain_letters
from debate_core.retrieval.pdf_footnotes import NoteKind, RaisedPiece, find_footnotes

__all__ = [
    "EDGE_ZONE_LINES",
    "NoteMark",
    "PdfPageText",
    "PdfTextLayout",
    "PositionedLine",
    "lay_out_pages",
    "plain_line",
    "repeated_lines",
]

EDGE_ZONE_LINES: Final = 3
"""How many lines at each end of a page can be a running header, footer or page number."""

MINIMUM_PAGES: Final = 2
"""On how many pages a running line, or a page number's offset, must appear."""

_GAP_FACTOR: Final = 1.3
_INDENT_FACTOR: Final = 0.5
_SIZE_TOLERANCE: Final = 0.5

_JOINING_CHARACTERS: Final[dict[str, LineEndCharacter]] = {
    "-": "-",
    "\u2010": "\u2010",
    "\u00ad": "\u00ad",
    "\u2013": "\u2013",
    "\u2014": "\u2014",
}
_DASHES: Final = frozenset({"\u2013", "\u2014"})
_WORD: Final = re.compile(r"[^\W\d_]+(?:['\u2019\-\u2010\u2011][^\W\d_]+)*")
_WORD_AT_END: Final = re.compile(_WORD.pattern + r"\Z")
_SENTENCE_ENDS: Final = frozenset(".!?:")
_CLOSERS: Final = "\"')]\u201d\u2019"

_ARABIC_FORMS: Final = (
    re.compile(r"([0-9]+)"),
    re.compile(r"page\s+([0-9]+)", re.IGNORECASE),
    re.compile(r"([0-9]+)\s+of\s+[0-9]+", re.IGNORECASE),
    re.compile(r"page\s+([0-9]+)\s+of\s+[0-9]+", re.IGNORECASE),
    re.compile(r"[-\u2013]\s*([0-9]+)\s*[-\u2013]"),
)
_ROMAN_VALUES: Final = (
    (1000, "m"),
    (900, "cm"),
    (500, "d"),
    (400, "cd"),
    (100, "c"),
    (90, "xc"),
    (50, "l"),
    (40, "xl"),
    (10, "x"),
    (9, "ix"),
    (5, "v"),
    (4, "iv"),
    (1, "i"),
)


@dataclass(frozen=True, slots=True)
class PositionedLine:
    """One line of a page as the PDF draws it."""

    text: str
    x: float
    """Where the line starts, in points from the page's left edge."""
    y: float
    """Its baseline, in points from the page's bottom edge (PDF's own orientation)."""
    font_size: float
    """The type size its first text is set in, in points."""
    main_size: float | None = None
    """The size most of it is set in; None when that is `font_size`."""
    raised: tuple[RaisedPiece, ...] = ()
    """What of its text is raised, in order."""


@dataclass(frozen=True, slots=True)
class PdfPageText:
    """A page's lines in the order the page draws them, which is the order they are read in."""

    page_number: int
    """The page's position in the file, counting from 1; never the number printed on it."""
    lines: tuple[PositionedLine, ...]


@dataclass(frozen=True, slots=True)
class PdfTextLayout:
    """The body text of a PDF, and the record of every line left out and every hyphen join."""

    paragraphs: tuple[str, ...]
    line_joins: tuple[LineJoin, ...]
    removed_lines: tuple[RemovedLine, ...]
    kept_characters: int
    """Characters on the body lines, before they were joined."""
    removed_characters: int
    """Characters on the removed lines."""
    left_out: tuple[LeftOut, ...] = ()
    """What came out as a footnote, a caption or a running line, and what may be one and stays, by page."""
    note_marks: tuple[NoteMark, ...] = ()
    """The raised marks that came out with their notes."""
    removed_places: tuple[tuple[int, int], ...] = ()
    """Each removed line's page number and its place among all of its page's lines, as `removed_lines`."""
    unclear_places: tuple[tuple[int, int], ...] = ()
    """Each line that stays and may be a footnote, by its page's number and its place there (v1-e09-t88)."""
    note_texts: tuple[tuple[int, str], ...] = ()
    """The paragraphs of the footnotes, and of the lines that may be some, each with its page's number."""


@dataclass(frozen=True, slots=True)
class NoteMark:
    """A raised mark taken out of a line with its note."""

    page_number: int
    line_index: int
    """The line, by its place among all of its page's."""
    start: int
    """Where the mark starts in :attr:`PositionedLine.text`, joined letters and all."""


@dataclass(frozen=True, slots=True)
class _Line:
    """A non-blank line, trimmed, with the page and the place on it that it came from."""

    page_number: int
    index: int
    text: str
    x: float
    y: float
    size: float
    main_size: float = 0.0
    raised: tuple[RaisedPiece, ...] = ()
    trimmed: int = 0
    """How many blanks its text had before it."""


def lay_out_pages(pages: Sequence[PdfPageText]) -> PdfTextLayout:
    """Remove running lines, page numbers and footnotes, then build paragraphs from what is left."""
    drawn = {(page.page_number, index): line.text for page in pages for index, line in enumerate(page.lines)}
    lines_by_page = _lines_by_page(
        [replace(page, lines=tuple(plain_line(line) for line in page.lines)) for page in pages]
    )
    removals, offsets = _repeated(lines_by_page)
    numbered, more_offsets = _numbered_running_lines(lines_by_page, removals)
    removals |= numbered
    removals |= _lone_page_numbers(lines_by_page, removals, offsets | more_offsets)

    left = [
        [line for line in page_lines if (line.page_number, line.index) not in removals]
        for page_lines in lines_by_page
    ]
    body: list[_Line] = []
    unclear: list[_Line] = []
    note_marks: list[NoteMark] = []
    for page_lines, notes in zip(left, find_footnotes(left), strict=True):
        for at, line in enumerate(page_lines):
            if (kind := notes.left_out.get(at)) is not None:
                removals[line.page_number, line.index] = RemovedLine(
                    page_number=line.page_number, edge=PageEdge.BOTTOM, reason=_REASONS[kind], text=line.text
                )
                continue
            if at in notes.unclear:
                unclear.append(line)
            pieces = notes.marks.get(at, ())
            note_marks += [
                NoteMark(
                    line.page_number,
                    line.index,
                    _place_as_drawn(drawn[line.page_number, line.index], line.trimmed + piece.start),
                )
                for piece in pieces
            ]
            text = _without(line.text, pieces)
            if text:
                body.append(replace(line, text=text))
    removed_lines = tuple(removals[key] for key in sorted(removals))

    evidence = _spellings(body)
    words = DocumentWords(
        evidence,
        _spellings(
            [line for page in lines_by_page for line in page if (line.page_number, line.index) in removals]
        ),
    )
    paragraphs: list[str] = []
    joins: list[LineJoin] = []
    for paragraph_lines in _paragraph_lines(body):
        text, paragraph_joins = _join_lines(paragraph_lines, len(paragraphs), evidence, words)
        paragraphs.append(text)
        joins += paragraph_joins
    note_texts = _note_texts(lines_by_page, removals, unclear, words)
    return PdfTextLayout(
        paragraphs=tuple(paragraphs),
        line_joins=tuple(joins),
        removed_lines=removed_lines,
        kept_characters=sum(len(line.text) for line in body),
        removed_characters=sum(len(line.text) for line in removed_lines),
        left_out=_counted(removed_lines, unclear),
        note_marks=tuple(note_marks),
        removed_places=tuple(sorted(removals)),
        unclear_places=tuple((line.page_number, line.index) for line in unclear),
        note_texts=note_texts,
    )


def _note_texts(
    lines_by_page: Sequence[Sequence[_Line]],
    removals: dict[_LineKey, RemovedLine],
    unclear: Sequence[_Line],
    words: DocumentWords,
) -> tuple[tuple[int, str], ...]:
    """What the notes say, without the raised mark each opens with."""
    may_be = {(line.page_number, line.index) for line in unclear}
    texts: list[tuple[int, str]] = []
    for page_lines in lines_by_page:
        notes = [
            replace(line, text=_without(line.text, [piece for piece in line.raised[:1] if piece.start == 0]))
            for line in page_lines
            if (key := (line.page_number, line.index)) in may_be
            or (key in removals and removals[key].reason is RemovalReason.FOOTNOTE)
        ]
        evidence = _spellings(notes)
        texts += [
            (lines[0].page_number, _join_lines(lines, 0, evidence, words)[0])
            for lines in _paragraph_lines(notes)
        ]
    return tuple(texts)


def repeated_lines(pages: Sequence[PdfPageText]) -> tuple[RemovedLine, ...]:
    """The running lines and page numbers that every version of the rules has taken out.

    They are all that a snapshot made before `pdf-layout-3` lacks, so a frozen one is lined up with its PDF by
    them.
    """
    removals, _ = _repeated(_lines_by_page(pages))
    return tuple(removals[key] for key in sorted(removals))


def _lines_by_page(pages: Sequence[PdfPageText]) -> list[list[_Line]]:
    return [
        [_line(page.page_number, index, line) for index, line in enumerate(page.lines) if line.text.strip()]
        for page in pages
    ]


def _repeated(lines_by_page: Sequence[Sequence[_Line]]) -> tuple[dict[_LineKey, RemovedLine], set[int]]:
    removals = _running_lines(lines_by_page)
    numbers, offsets = _page_numbers(lines_by_page, removals)
    return removals | numbers, offsets


_REASONS: Final = {NoteKind.FOOTNOTE: RemovalReason.FOOTNOTE, NoteKind.CAPTION: RemovalReason.CAPTION}


def plain_line(line: PositionedLine) -> PositionedLine:
    """`line` with its joined letters written plainly, and what is raised in it moved along."""
    text = plain_letters(line.text)
    if text == line.text:
        return line

    def place(at: int) -> int:
        return len(plain_letters(line.text[:at]))

    raised = tuple(
        replace(piece, start=place(piece.start), stop=place(piece.stop), text=plain_letters(piece.text))
        for piece in line.raised
    )
    return replace(line, text=text, raised=raised)


def _place_as_drawn(drawn: str, at: int) -> int:
    """The place in a line's own text of the one `at` in its plain letters."""
    return next(place for place in range(len(drawn) + 1) if len(plain_letters(drawn[:place])) >= at)


def _line(page_number: int, index: int, line: PositionedLine) -> _Line:
    text = line.text.strip()
    before = len(line.text) - len(line.text.lstrip())
    raised = tuple(
        replace(piece, start=piece.start - before, stop=piece.stop - before) for piece in line.raised
    )
    size = line.font_size if line.main_size is None else line.main_size
    return _Line(page_number, index, text, line.x, line.y, line.font_size, size, raised, before)


def _without(text: str, pieces: Sequence[RaisedPiece]) -> str:
    """`text` without its notes' marks, and with one space where a mark stood between two."""
    for piece in reversed(pieces):
        before, after = text[: piece.start], text[piece.stop :]
        if before.endswith(" ") and (not after or after[0] in " .,;:!?)"):
            before = before.rstrip()
        text = before + after
    return text.strip()


def _counted(removed: Sequence[RemovedLine], unclear: Sequence[_Line]) -> tuple[LeftOut, ...]:
    """How many characters of each kind each page lost, or may have a footnote in, in page order."""
    characters: Counter[tuple[int, LeftOutKind]] = Counter()
    for line in removed:
        characters[line.page_number, LeftOutKind(line.reason.value)] += len(line.text)
    for line in unclear:
        characters[line.page_number, LeftOutKind.MAY_BE_A_FOOTNOTE] += len(line.text)
    order = list(LeftOutKind)
    return tuple(
        LeftOut(page_number=page, kind=kind, characters=count)
        for (page, kind), count in sorted(
            characters.items(), key=lambda one: (one[0][0], order.index(one[0][1]))
        )
    )


# --------------------------------------------------------------------------------------------
# Running headers, footers and page numbers
# --------------------------------------------------------------------------------------------

type _LineKey = tuple[int, int]
"""(page number, index on the page): one line, wherever it ends up."""


def _edge_zones(page_lines: Sequence[_Line]) -> dict[int, PageEdge]:
    """The lines in a page's edge zones, by index, each with the edge it is nearer to."""
    from_top = sorted(page_lines, key=lambda line: (-line.y, line.index))
    from_bottom = sorted(page_lines, key=lambda line: (line.y, -line.index))
    top_rank = {line.index: rank for rank, line in enumerate(from_top[:EDGE_ZONE_LINES])}
    bottom_rank = {line.index: rank for rank, line in enumerate(from_bottom[:EDGE_ZONE_LINES])}
    zones = {index: PageEdge.BOTTOM for index in bottom_rank}
    zones |= {
        index: PageEdge.TOP
        for index, rank in top_rank.items()
        if rank <= bottom_rank.get(index, EDGE_ZONE_LINES)
    }
    return zones


_RUNNING: Final = {PageEdge.TOP: RemovalReason.RUNNING_HEADER, PageEdge.BOTTOM: RemovalReason.RUNNING_FOOTER}
_A_NUMBER: Final = re.compile(r"\d+")
_LONG_WORD: Final = re.compile(r"[^\W\d_]{2,}")
_WORDS_OF_A_TITLE: Final = 3
_PART_OF_THE_PAGES: Final = 1 / 3
"""The least of a document's pages that a running line with the page's number stands on."""
_LINES_OF_A_PAGE: Final = 3
"""A page with fewer lines left has no text a running line could be told from."""
_A_LABEL: Final = re.compile(
    r"(?:fig(?:ure|\.)?|table|chart|map|box|exhibit|graph|plate|appendix|annex|chapter|part|section)\s*\d",
    re.IGNORECASE,
)


def _collapsed(text: str) -> str:
    return " ".join(text.split())


def _running_lines(lines_by_page: Sequence[Sequence[_Line]]) -> dict[_LineKey, RemovedLine]:
    pages_with: defaultdict[str, set[int]] = defaultdict(set)
    candidates: list[tuple[_Line, PageEdge]] = []
    for page_lines in lines_by_page:
        by_index = {line.index: line for line in page_lines}
        for index, edge in _edge_zones(page_lines).items():
            candidates.append((by_index[index], edge))
            pages_with[_collapsed(by_index[index].text)].add(by_index[index].page_number)
    return {
        (line.page_number, line.index): RemovedLine(
            page_number=line.page_number, edge=edge, reason=_RUNNING[edge], text=line.text
        )
        for line, edge in candidates
        if len(pages_with[_collapsed(line.text)]) >= MINIMUM_PAGES
    }


def _page_numbers(
    lines_by_page: Sequence[Sequence[_Line]], already_removed: dict[_LineKey, RemovedLine]
) -> tuple[dict[_LineKey, RemovedLine], set[int]]:
    """The lines that are a page's number alone, and how far the printed numbers are ahead of the file's."""
    offsets: defaultdict[tuple[str, int], list[tuple[_Line, PageEdge]]] = defaultdict(list)
    for page_lines in lines_by_page:
        zones = _edge_zones(page_lines)
        left = [line for line in page_lines if (line.page_number, line.index) not in already_removed]
        if not left:
            continue
        outermost = {
            max(left, key=lambda line: (line.y, -line.index)),
            min(left, key=lambda line: (line.y, -line.index)),
        }
        for line in outermost:
            number = _page_number_form(line.text)
            if line.index in zones and number is not None:
                system, value = number
                offsets[(system, value - line.page_number)].append((line, zones[line.index]))
    advancing = {
        offset: found
        for offset, found in offsets.items()
        if len({line.page_number for line, _ in found}) >= MINIMUM_PAGES
    }
    return {
        (line.page_number, line.index): _a_page_number(line, edge)
        for found in advancing.values()
        for line, edge in found
    }, {offset for system, offset in advancing if system == "arabic"}


def _a_page_number(line: _Line, edge: PageEdge) -> RemovedLine:
    return RemovedLine(
        page_number=line.page_number, edge=edge, reason=RemovalReason.PAGE_NUMBER, text=line.text
    )


def _numbered_running_lines(
    lines_by_page: Sequence[Sequence[_Line]], already_removed: dict[_LineKey, RemovedLine]
) -> tuple[dict[_LineKey, RemovedLine], set[int]]:
    """The lines that say the same on several pages but for a number that advances with the page.

    Each is the outermost line left at its end of the page, and most are set apart from the text there. The
    lines of one numbering, facing pages' together, stand on a good part of the document's pages: headings
    that count ("Case study 3", "Case study 4") may fall on one page after another, and are the author's.
    """
    found: defaultdict[tuple[PageEdge, str, str, int], list[tuple[_Line, bool]]] = defaultdict(list)
    for page_lines in lines_by_page:
        left = [line for line in page_lines if (line.page_number, line.index) not in already_removed]
        for line, edge, is_apart in _outermost(left):
            text = _collapsed(line.text)
            if _A_LABEL.match(text):
                continue
            for number in _A_NUMBER.finditer(text):
                offset = int(number[0]) - line.page_number
                found[edge, text[: number.start()], text[number.end() :], offset].append((line, is_apart))
    removals: dict[_LineKey, RemovedLine] = {}
    offsets: set[int] = set()
    running: list[tuple[PageEdge, int, list[_Line]]] = []
    pages_of: defaultdict[int, set[int]] = defaultdict(set)
    for (edge, before, after, offset), lines in found.items():
        needed = _pages_needed(before, after)
        if needed is None or len(lines) < needed or 2 * sum(apart for _, apart in lines) <= len(lines):
            continue
        running.append((edge, offset, [line for line, _ in lines]))
        pages_of[offset] |= {line.page_number for line, _ in lines}
    for edge, offset, lines in running:
        if len(pages_of[offset]) < max(MINIMUM_PAGES + 1, _PART_OF_THE_PAGES * len(lines_by_page)):
            continue
        offsets.add(offset)
        for line in lines:
            removals[line.page_number, line.index] = RemovedLine(
                page_number=line.page_number, edge=edge, reason=_RUNNING[edge], text=line.text
            )
    return removals, offsets


def _outermost(lines: Sequence[_Line]) -> Iterator[tuple[_Line, PageEdge, bool]]:
    """The top line and the bottom one, each with whether a gap or its size sets it apart from the next."""
    if len(lines) < _LINES_OF_A_PAGE:
        return
    down = sorted(lines, key=lambda line: (-line.y, line.index))
    steps = [above.y - below.y for above, below in pairwise(down) if above.y - below.y > 1]
    usual = statistics.median(steps) if steps else 0.0
    for line, beside, edge in ((down[0], down[1], PageEdge.TOP), (down[-1], down[-2], PageEdge.BOTTOM)):
        is_apart = abs(line.y - beside.y) > _GAP_FACTOR * usual
        yield line, edge, is_apart or abs(line.main_size - beside.main_size) > _SIZE_TOLERANCE


def _pages_needed(before: str, after: str) -> int | None:
    """On how many pages a line must say the same around its number to be a running one; None for never.

    One word and a number is a label, and pages of tables count theirs with the page: "Table 3", "Table 4".
    """
    words = _LONG_WORD.findall(f"{before} {after}")
    if len(words) >= _WORDS_OF_A_TITLE:
        return MINIMUM_PAGES
    if len(words) == 1 or not any(character.isalpha() for character in before + after):
        return None
    return MINIMUM_PAGES + 1


def _lone_page_numbers(
    lines_by_page: Sequence[Sequence[_Line]], already_removed: dict[_LineKey, RemovedLine], offsets: set[int]
) -> dict[_LineKey, RemovedLine]:
    """A page's own number, alone at its edge on one page only, as on a paper's first: other lines say it."""
    removals: dict[_LineKey, RemovedLine] = {}
    for page_lines in lines_by_page:
        left = [line for line in page_lines if (line.page_number, line.index) not in already_removed]
        for line, edge, is_apart in _outermost(left):
            number = _page_number_form(line.text)
            if (
                is_apart
                and number is not None
                and number[0] == "arabic"
                and number[1] - line.page_number in offsets
            ):
                removals[line.page_number, line.index] = _a_page_number(line, edge)
    return removals


def _page_number_form(text: str) -> tuple[str, int] | None:
    """`("arabic", n)` or `("roman", n)` when the whole of `text` is a page-number form."""
    for form in _ARABIC_FORMS:
        match = form.fullmatch(text)
        if match is not None:
            return "arabic", int(match[1])
    value = _roman_value(text)
    return ("roman", value) if value is not None else None


def _roman_value(numeral: str) -> int | None:
    """The value of a lowercase roman numeral written the standard way; None for `iiii`, `vx`, `IV`."""
    value, rest = 0, numeral
    for amount, symbol in _ROMAN_VALUES:
        while rest.startswith(symbol):
            value, rest = value + amount, rest[len(symbol) :]
    return value if not rest and _roman(value) == numeral else None


def _roman(value: int) -> str:
    written = ""
    for amount, symbol in _ROMAN_VALUES:
        count, value = divmod(value, amount)
        written += symbol * count
    return written


# --------------------------------------------------------------------------------------------
# Paragraphs
# --------------------------------------------------------------------------------------------


def _paragraph_lines(body: Sequence[_Line]) -> list[list[_Line]]:
    steps = _median_line_steps(body)
    paragraphs: list[list[_Line]] = []
    for position, line in enumerate(body):
        if position == 0:
            paragraphs.append([line])
            continue
        following = body[position + 1] if position + 1 < len(body) else None
        if _starts_paragraph(body[position - 1], line, following, steps):
            paragraphs.append([line])
        else:
            paragraphs[-1].append(line)
    return paragraphs


def _median_line_steps(body: Sequence[_Line]) -> dict[int, float]:
    steps: defaultdict[int, list[float]] = defaultdict(list)
    for above, below in pairwise(body):
        if above.page_number == below.page_number and below.y < above.y:
            steps[below.page_number].append(above.y - below.y)
    return {page_number: statistics.median(found) for page_number, found in steps.items()}


def _starts_paragraph(previous: _Line, line: _Line, following: _Line | None, steps: dict[int, float]) -> bool:
    if abs(line.size - previous.size) > _SIZE_TOLERANCE:
        return True
    if line.page_number == previous.page_number and line.y < previous.y:
        gap = previous.y - line.y
        return gap > _GAP_FACTOR * steps[line.page_number] or line.x - previous.x > _INDENT_FACTOR * line.size
    # A new page, or a move up the page into the next column.
    indented = (
        following is not None
        and following.page_number == line.page_number
        and following.y < line.y
        and line.x - following.x > _INDENT_FACTOR * line.size
    )
    return indented or _ends_sentence(previous.text)


def _ends_sentence(text: str) -> bool:
    return text.rstrip(_CLOSERS)[-1:] in _SENTENCE_ENDS


# --------------------------------------------------------------------------------------------
# Joining lines
# --------------------------------------------------------------------------------------------


def _ends_in_join(text: str) -> bool:
    """Whether a line ends in a hyphen or dash with no space before it."""
    return len(text) >= 2 and text[-1] in _JOINING_CHARACTERS and not text[-2].isspace()


def _spelling(word: str) -> str:
    return _with_plain_hyphens(word).casefold()


def _with_plain_hyphens(word: str) -> str:
    return word.replace("\u2010", "-").replace("\u2011", "-")


def _halves(above: str, below: str) -> tuple[str, str]:
    """The word that ends the line `above`, before its hyphen, and the one that starts `below`."""
    left, right = _WORD_AT_END.search(above[:-1]), _WORD.match(below)
    return _with_plain_hyphens(left[0]) if left else "", _with_plain_hyphens(right[0]) if right else ""


def _spellings(body: Sequence[_Line]) -> Counter[str]:
    """Every whole word in the body text, case-folded, except the fragments beside a line-end break."""
    counts: Counter[str] = Counter()
    for position, line in enumerate(body):
        words = list(_WORD.finditer(line.text))
        broken_here = _ends_in_join(line.text)
        broken_above = position > 0 and _ends_in_join(body[position - 1].text)
        for number, word in enumerate(words):
            if broken_here and number == len(words) - 1 and word.end() == len(line.text) - 1:
                continue
            if broken_above and number == 0 and word.start() == 0:
                continue
            counts[_spelling(word[0])] += 1
    return counts


def _join_lines(
    lines: Sequence[_Line], paragraph_index: int, evidence: Counter[str], words: DocumentWords
) -> tuple[str, list[LineJoin]]:
    text = lines[0].text
    joins: list[LineJoin] = []
    for above, below in pairwise(lines):
        if not _ends_in_join(above.text):
            text = f"{text} {below.text}"
            continue
        character = _JOINING_CHARACTERS[above.text[-1]]
        decision, hyphenated, joined = _decide(above.text, below.text, evidence)
        if decision is JoinDecision.UNDETERMINED and not breaks_an_address(text, below.text):
            left, right = _halves(above.text, below.text)
            decision, joined = words.settle(left, right) or (decision, joined)
        kept = decision not in DROPPING_DECISIONS
        offset = len(text) - 1
        text = text[:offset] + (character if kept else "") + below.text
        joins.append(
            LineJoin(
                paragraph_index=paragraph_index,
                offset=offset,
                page_number=above.page_number,
                character=character,
                hyphen_kept=kept,
                decision=decision,
                hyphenated_form_count=hyphenated,
                joined_form_count=joined,
            )
        )
    return text, joins


def _decide(above: str, below: str, evidence: Counter[str]) -> tuple[JoinDecision, int, int]:
    """The rule for one line-end character: the decision, and the two spellings' counts."""
    character = above[-1]
    if character == "\u00ad":
        return JoinDecision.SOFT_HYPHEN, 0, 0
    left, right = _halves(above, below)
    if character in _DASHES or not left or not right:
        return JoinDecision.NOT_A_WORD_BREAK, 0, 0
    hyphenated = evidence[f"{left}-{right}".casefold()]
    joined = evidence[f"{left}{right}".casefold()]
    if hyphenated and not joined:
        return JoinDecision.HYPHENATED_FORM_IN_DOCUMENT, hyphenated, joined
    if joined and not hyphenated:
        return JoinDecision.JOINED_FORM_IN_DOCUMENT, hyphenated, joined
    return JoinDecision.UNDETERMINED, hyphenated, joined
