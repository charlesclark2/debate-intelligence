"""Where a golden card stands on its saved page, and every gap it leaves there (`v1-e09-t69`).

The coach's rule is that no text inside a card is ever left out. A label has a **gap** wherever the card
does not hold what the saved page has between the card's first and last words: the characters between two
of its segments. `import_golden_card.py` (`record`, `repair`, `check --snapshots`) and
`label_golden_card.py` find a card's segments by :func:`align_stretches` and its gaps by
:func:`find_gaps`, and by nothing else.

## What a gap is

:class:`GapKind`, read from the saved page itself. Every part of a gap is judged, and **in doubt it is the
author's running text**: a part this cannot place, a part of a sentence, or running text beside anything
else. A gap's size alone never decides.

* **Punctuation alone:** no letter, digit or sign that says something (`%`, `&`, a currency), such as an
  ellipsis or a paragraph break.
* **On a web page** a part is placed by lining the page's own text up with the snapshot's
  (`debate_core.integrations.page_blocks.read_page`), and must be the whole of its block.
  A *heading* is an `h1` to `h6`, or a short line set wholly in bold as a paragraph of its own.
  *Page furniture* is in a box that holds no other kept text and that the page marks as a caption, credit,
  footnote, ad, share line, footer or navigation; a related link, which is mostly link; or a short line
  boxed with its picture.
* **In a PDF** a part is placed by its lines, each the whole line. *Page furniture* is a header or footer
  (the same line at the same height on another page, whatever its numbers, or small type at a height
  where every page has small type and no page has the article's) or a footnote (small type, opening with
  its mark, down to the foot of the page). A *heading* is a short line in larger type.

Nothing here prints, logs or keeps a gap's words: a :class:`Gap` is offsets and kinds.

## The coach's approval

A gap of running text is refused unless the coach approves that one gap, in a terminal
(:func:`terminal_gap_approval`). `case.json` keeps its place, its size and the date under `approved_gaps`.
An approval counts only for a gap with that place and that size (:func:`settle_gaps`).

Owned by `v1-e09-t69-a-golden-cards-gaps-are-seen-before-it-is-a-case`.
"""

from __future__ import annotations

import bisect
import itertools
import re
import unicodedata
from collections import Counter, defaultdict
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from functools import cached_property
from io import BytesIO
from typing import Any, Final, TextIO

import golden_snapshots as snapshots
from pypdf import PdfReader

from debate_core.evidence.normalization import NORMALIZER_VERSION, normalize
from debate_core.integrations.page_blocks import Run, read_page
from debate_core.integrations.page_formulas import mark_page
from debate_core.integrations.page_markup import HtmlElement, decode_page, parse_page
from debate_core.integrations.pdf_extractor import (
    _page_lines,  # the extractor's own reading of a line's place and type size
)
from debate_core.retrieval.extraction import DocumentKind, document_kind_of
from debate_core.retrieval.passage_check import word_places, words_of
from debate_core.retrieval.pdf_layout import EDGE_ZONE_LINES, PdfPageText, PositionedLine, lay_out_pages

__all__ = [
    "MINIMUM_UNMARKED_WORDS",
    "Alignment",
    "ApproveGap",
    "Gap",
    "GapKind",
    "LabelProblem",
    "LabelRefused",
    "SavedPage",
    "SettledGaps",
    "align_stretches",
    "find_gaps",
    "gaps_of_card",
    "keep_approvals",
    "settle_gaps",
    "terminal_gap_approval",
]

#: The fewest whole words a stretch split at a cut the cutter did not mark may have. Shorter runs of
#: words recur in any long page, so a match that short says nothing about where the card's text is.
MINIMUM_UNMARKED_WORDS: Final = 4


class LabelProblem(StrEnum):
    NO_SNAPSHOT_RECORD = "no snapshot record in case.json"
    SNAPSHOT = "the snapshot copy does not verify"
    TEAM_CARD_UNREADABLE = "the team card does not read as one card"
    NOT_FOUND = "a stretch of the card is not in the snapshot"
    BREAK_REFUSED = "a break between the card and the snapshot is too long, or holds a word"
    NOTHING_OMITTED = "an omission marker leaves nothing of the snapshot out"
    MARKUP_REFUSED = "the platform refuses the card's segments or spans"
    RUNNING_TEXT_LEFT_OUT = "the card leaves out the article's own text, and the coach has not approved it"


class LabelRefused(Exception):
    """One case could not be labelled; `detail` holds counts and positions only, never text.

    `gap_lines` are what :attr:`SettledGaps.lines` says of the case's gaps, when they are why.
    """

    def __init__(
        self,
        problem: LabelProblem,
        detail: str = "",
        *,
        also: LabelRefused | None = None,
        gap_lines: tuple[str, ...] = (),
    ) -> None:
        super().__init__(f"{problem.value}{f' ({detail})' if detail else ''}{f'; {also}' if also else ''}")
        self.problem = problem
        self.detail = detail
        self.gap_lines = gap_lines


# --------------------------------------------------------------------------------------------
# Aligning the card to the snapshot
# --------------------------------------------------------------------------------------------


@dataclass
class Alignment:
    segments: list[tuple[int, int]] = field(default_factory=list)
    to_snapshot: dict[int, int] = field(default_factory=dict)
    unmarked_cuts: int = 0
    breaks: list[snapshots.TextBreak] = field(default_factory=list)


def _align_through_breaks(snapshot_text: str, stretches: Sequence[snapshots.ComparisonView]) -> Alignment:
    """Each stretch as one passage, straight through its breaks; refused when one is not allowed.

    In the kritik set only, and there only for a card :func:`_align` refuses or would split at a cut the
    cutter did not mark, so no card that matches exactly as one passage is ever labelled through a break.
    """
    page = snapshots.comparison_view(snapshot_text)
    alignment = Alignment()
    cursor = 0
    for number, stretch in enumerate(stretches, start=1):
        try:
            found = snapshots.align_through_breaks(page, stretch, cursor)
        except snapshots.BreakRefused as refused:
            raise LabelRefused(
                LabelProblem.NOT_FOUND, f"stretch {number} of {len(stretches)}, {refused}"
            ) from refused
        over = [one for one in found.breaks if not one.accepted]
        if over:
            each = "; ".join(
                f"{one.summary()}{', which holds letters' if one.holds_letters else ''}" for one in over
            )
            raise LabelRefused(
                LabelProblem.BREAK_REFUSED,
                f"stretch {number} of {len(stretches)}, {len(over)} of {len(found.breaks)} breaks: {each}",
            )
        for index, place in enumerate(found.to_page):
            if place is not None:
                alignment.to_snapshot[stretch.positions[index]] = page.positions[place]
        assert found.to_page[0] is not None
        start, end = page.positions[found.to_page[0]], page.positions[found.page_end - 1] + 1
        if alignment.segments and start <= alignment.segments[-1][1]:
            raise LabelRefused(LabelProblem.NOTHING_OMITTED, f"after stretch {number - 1}")
        alignment.segments.append((start, end))
        alignment.breaks += found.breaks
        cursor = found.page_end
    return alignment


def _align(snapshot_text: str, stretches: Sequence[snapshots.ComparisonView]) -> Alignment:
    """Find each stretch of the card in the snapshot, in order, both in comparison form.

    A stretch the snapshot does not hold whole is matched by its longest prefix of at least
    :data:`MINIMUM_UNMARKED_WORDS` words, and the rest is looked for after it: a cut the cutter did
    not mark. Whitespace is not compared, so a word count is the only measure of how much matched.
    """
    page = snapshots.comparison_view(snapshot_text)
    alignment = Alignment()
    cursor = 0
    for number, stretch in enumerate(stretches, start=1):
        done = 0
        after_unmarked_cut = False
        while done < len(stretch.text):
            remaining = stretch.text[done:]
            ends = [end - done for end in stretch.word_ends if end > done]
            # Both sides of a cut the cutter did not mark need the minimum: a short tail found
            # anywhere after the head is no evidence of where the rest of the card is. (A tail that
            # short has no usable prefix either, so it is refused below.)
            too_short = after_unmarked_cut and len(ends) < MINIMUM_UNMARKED_WORDS
            found = -1 if too_short else page.text.find(remaining, cursor)
            if found >= 0:
                taken = len(remaining)
            else:
                usable = ends[MINIMUM_UNMARKED_WORDS - 1 : -1]
                low, high, best = 0, len(usable) - 1, -1
                while low <= high:
                    middle = (low + high) // 2
                    if page.text.find(remaining[: usable[middle]], cursor) >= 0:
                        best, low = middle, middle + 1
                    else:
                        high = middle - 1
                if best < 0:
                    raise LabelRefused(
                        LabelProblem.NOT_FOUND,
                        f"stretch {number} of {len(stretches)}, "
                        f"{done} of {len(stretch.text)} characters found",
                    )
                taken = usable[best]
                found = page.text.find(remaining[:taken], cursor)
                alignment.unmarked_cuts += 1
                after_unmarked_cut = True
            for index in range(taken):
                alignment.to_snapshot[stretch.positions[done + index]] = page.positions[found + index]
            start, end = page.positions[found], page.positions[found + taken - 1] + 1
            if alignment.segments and start <= alignment.segments[-1][1]:
                # A marker with nothing of the snapshot between its two sides (inside a word): the
                # extractor would join the two into one segment, which no longer reads as the card.
                raise LabelRefused(LabelProblem.NOTHING_OMITTED, f"after stretch {number - 1}")
            alignment.segments.append((start, end))
            cursor = found + taken
            done += taken
    return alignment


def align_stretches(
    snapshot_text: str, stretches: Sequence[snapshots.ComparisonView], *, kritik: bool
) -> Alignment:
    """The exact alignment, or, in the kritik set only, the one through small breaks where it is refused.

    Outside the kritik set this is :func:`_align`, with no second attempt. In it, a stretch is never split
    at a cut the cutter did not mark (the PM's ruling Q3 A, 2026-12-24), so one that would be goes through
    its breaks too, or is refused.
    """
    if not kritik:
        return _align(snapshot_text, stretches)
    try:
        exact = _align(snapshot_text, stretches)
    except LabelRefused as refused:
        if refused.problem is not LabelProblem.NOT_FOUND:
            raise
        try:
            return _align_through_breaks(snapshot_text, stretches)
        except LabelRefused as through:
            raise LabelRefused(refused.problem, refused.detail, also=through) from refused
    if exact.unmarked_cuts:
        return _align_through_breaks(snapshot_text, stretches)
    return exact


# --------------------------------------------------------------------------------------------
# The gaps
# --------------------------------------------------------------------------------------------


class GapKind(StrEnum):
    RUNNING_TEXT = "the author's running text"
    HEADING = "a heading"
    FURNITURE = "page furniture"
    PUNCTUATION = "punctuation alone"


@dataclass(frozen=True)
class Gap:
    """One stretch of the saved page a card leaves out: offsets and kinds only, safe to print."""

    start: int
    end: int
    kinds: tuple[GapKind, ...]
    """One kind, or a heading and page furniture together. Running text is always alone."""

    @property
    def characters(self) -> int:
        return self.end - self.start

    @property
    def is_running_text(self) -> bool:
        return GapKind.RUNNING_TEXT in self.kinds

    def summary(self) -> str:
        return f"{self.characters} characters at {self.start}-{self.end}: {' and '.join(self.kinds)}"


@dataclass(frozen=True)
class SavedPage:
    """A case's saved page: the bytes as fetched, and the snapshot's text made from them."""

    raw: bytes = field(repr=False)
    content_type: str | None
    text: str = field(repr=False)


def gaps_of_card(
    evidence_text: str, page: SavedPage, omission_markers: Iterable[str], *, kritik: bool
) -> tuple[Gap, ...]:
    """The gaps the label of a card would have. Raises :class:`LabelRefused` where no label can be made."""
    normalized = normalize(evidence_text, NORMALIZER_VERSION).text
    stretches = snapshots.team_stretches(normalized, omission_markers)
    return find_gaps(page, align_stretches(page.text, stretches, kritik=kritik).segments)


def find_gaps(page: SavedPage, segments: Sequence[Sequence[int]]) -> tuple[Gap, ...]:
    """Every gap between a label's segments, with what the saved page shows it to be."""
    reader = _PageKinds(page)
    return tuple(
        Gap(before[1], after[0], reader.kinds(before, after))
        for before, after in itertools.pairwise(segments)
    )


#: Punctuation that says something: "20%" is not "20".
_SIGNS: Final = frozenset("%\u2030\u2031&@#\u00a7")


def _is_punctuation(text: str) -> bool:
    return all(
        character.isspace()
        or (unicodedata.category(character)[0] == "P" and character not in _SIGNS)
        or unicodedata.category(character) == "Cf"
        for character in text
    )


class _PageKinds:
    """Reads the saved page once, and only when a gap holds more than punctuation."""

    def __init__(self, page: SavedPage) -> None:
        self._page = page

    def kinds(self, before: Sequence[int], after: Sequence[int]) -> tuple[GapKind, ...]:
        """What stands between the segments `before` and `after`."""
        if _is_punctuation(self._page.text[before[1] : after[0]]):
            return (GapKind.PUNCTUATION,)
        reader = self._reader
        found = set(reader.kinds(before, after)) if reader is not None else {GapKind.RUNNING_TEXT}
        found.discard(GapKind.PUNCTUATION)
        if not found or GapKind.RUNNING_TEXT in found:
            return (GapKind.RUNNING_TEXT,)
        return tuple(kind for kind in GapKind if kind in found)

    @cached_property
    def _reader(self) -> _WebPage | _Pdf | None:
        try:
            kind = document_kind_of(self._page.raw, self._page.content_type)
            if kind is DocumentKind.HTML:
                return _WebPage(self._page)
            return _Pdf(self._page) if kind is DocumentKind.PDF else None
        except Exception:  # noqa: BLE001 - a page nothing can be read from places no gap
            return None


def _ends_as_a_sentence(text: str) -> bool:
    return text.rstrip("\"')]\u201d\u2019 ")[-1:] in {".", "!", ":", ";", ",", "\u2026"}


#: The most words a line may have and be read as a heading, or a picture's credit, by its look alone.
_SHORT_LINE: Final = 12


# --------------------------------------------------------------------------------------------
# A gap on a web page
# --------------------------------------------------------------------------------------------

_HEADINGS: Final = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})
_FURNITURE_TAGS: Final = frozenset({"figcaption", "footer", "nav"})
_FURNITURE_NAME: Final = re.compile(
    r"(?:^|[\s_-])(?:caption|figcaption|credits?|foot-?notes?|end-?notes?|fn\d*|ads?|advert\w*|"
    r"sponsored|share|sharing|social|footer|nav|navigation)(?:$|[\s_-])",
    re.IGNORECASE,
)
_RELATED_NAME: Final = re.compile(
    r"(?:^|[\s_-])(?:related|recommended|read-?more|more-on|see-also)(?:$|[\s_-])", re.IGNORECASE
)
_PICTURE_NAME: Final = re.compile(r"img|image|photo|picture|figure|illustration", re.IGNORECASE)
#: Words that make a name say what a box is without, or only that it has one: `ad-free`, `has-caption`.
_NOT_THE_BOX_ITSELF: Final = re.compile(
    r"(?:^|[_-])(?:free|no|non|not|without|less|has|have|with)(?:$|[_-])", re.IGNORECASE
)
_BOLD_STYLE: Final = re.compile(r"font-weight\s*:\s*(?:bold|[6-9]00)", re.IGNORECASE)
_NO_HEADING_IN: Final = frozenset({"li", "td", "th", "dd", "dt", "blockquote", "figure"})
#: The most words a box may hold and be believed to be what its name says: some sites put a whole article
#: in a box named for what stands beside it.
_LARGEST_BOX: Final = 150


def _tag(element: HtmlElement) -> str:
    tag: object = element.tag  # a comment's tag is a function
    return tag.lower() if isinstance(tag, str) else ""


def _names(element: HtmlElement) -> str:
    names = f"{element.get('class') or ''} {element.get('id') or ''}".split()
    return " ".join(name for name in names if not _NOT_THE_BOX_ITSELF.search(name))


def _with_ancestors(element: HtmlElement | None) -> Iterator[HtmlElement]:
    while element is not None:
        yield element
        element = element.getparent()


def _words_not_bold(element: HtmlElement, bold: bool = False) -> int:
    bold = (
        bold or _tag(element) in {"b", "strong"} or _BOLD_STYLE.search(element.get("style") or "") is not None
    )
    count = 0 if bold or not _tag(element) else len(words_of(element.text or ""))
    for child in element:
        count += _words_not_bold(child, bold) + (0 if bold else len(words_of(child.tail or "")))
    return count


class _WebPage:
    def __init__(self, page: SavedPage) -> None:
        tree = parse_page(decode_page(page.raw, page.content_type))
        reading = read_page(tree, page.text, mark_page(tree))
        self._text = page.text
        self._words = word_places(page.text)
        self._runs = reading.runs
        run_of = [number for number, run in enumerate(reading.runs) for _ in run.words]
        #: The run each word of the snapshot stands in, and the snapshot's words in each run.
        self._run_of = {kept: run_of[at] for at, kept in reading.matched.items()}
        self._kept_in: defaultdict[int, set[int]] = defaultdict(set)
        for kept, run in self._run_of.items():
            self._kept_in[run].add(kept)

    def kinds(self, before: Sequence[int], after: Sequence[int]) -> Iterator[GapKind]:
        start, end = before[1], after[0]
        gap = {n for n, (first, last) in enumerate(self._words) if start <= first and last <= end}
        # Every element that also holds text of the page the gap does not: no name on it is the gap's.
        shared = {
            element
            for run, kept in self._kept_in.items()
            if not kept <= gap
            for element in _with_ancestors(self._runs[run].element)
        }
        for paragraph in re.finditer(r"[^\n]+", self._text):
            first, last = max(paragraph.start(), start), min(paragraph.end(), end)
            if first >= last:
                continue
            if _is_punctuation(self._text[first:last]):
                yield GapKind.PUNCTUATION
            elif self._text[paragraph.start() : first].strip() or self._text[last : paragraph.end()].strip():
                yield GapKind.RUNNING_TEXT  # part of a paragraph the card holds the rest of
            else:
                yield self._of_paragraph(paragraph.start(), paragraph.end(), gap, shared)

    def _of_paragraph(self, start: int, end: int, gap: set[int], shared: set[HtmlElement]) -> GapKind:
        words = [n for n, (first, last) in enumerate(self._words) if start <= first and last <= end]
        runs = {self._run_of.get(word) for word in words}
        kinds: set[GapKind] = set()
        for number in runs:
            if number is None or len(self._kept_in[number]) != len(self._runs[number].words):
                return GapKind.RUNNING_TEXT  # not all of it is on the page where the snapshot has it
            if not self._kept_in[number] <= gap:
                return GapKind.RUNNING_TEXT
            kinds.add(self._of_run(self._runs[number], shared))
        return kinds.pop() if len(kinds) == 1 else GapKind.RUNNING_TEXT

    def _of_run(self, run: Run, shared: set[HtmlElement]) -> GapKind:
        own = list(itertools.takewhile(lambda element: element not in shared, _with_ancestors(run.element)))
        sentence = _ends_as_a_sentence(run.text)
        if any(_tag(element) in _HEADINGS or element.get("role") == "heading" for element in own) and not (
            sentence and len(run.words) > _SHORT_LINE
        ):
            return GapKind.HEADING
        for element in own:
            if self._words_in(element) > _LARGEST_BOX:
                break
            if _tag(element) in _FURNITURE_TAGS or _FURNITURE_NAME.search(_names(element)):
                return GapKind.FURNITURE
            if _RELATED_NAME.search(_names(element)) and 2 * run.linked_away >= len(run.text):
                return GapKind.FURNITURE
            if (
                (_tag(element) == "figure" or _PICTURE_NAME.search(_names(element)))
                and next(element.iter("img", "picture"), None) is not None
                and not sentence
                and len(run.words) <= _SHORT_LINE
            ):
                return GapKind.FURNITURE
        if not sentence and len(run.words) <= _SHORT_LINE and self._is_a_bold_line(run, own):
            return GapKind.HEADING
        return GapKind.RUNNING_TEXT

    def _words_in(self, element: HtmlElement) -> int:
        return sum(len(run.words) for run in self._runs if element in _with_ancestors(run.element))

    @staticmethod
    def _is_a_bold_line(run: Run, own: Sequence[HtmlElement]) -> bool:
        if any(_tag(element) in _NO_HEADING_IN for element in _with_ancestors(run.element)):
            return False
        block = next((element for element in own if _tag(element) in {"p", "div"}), None)
        if block is None or words_of(" ".join(str(piece) for piece in block.itertext())) != run.words:
            return False
        return _words_not_bold(block) == 0


# --------------------------------------------------------------------------------------------
# A gap in a PDF
# --------------------------------------------------------------------------------------------

#: How many compared characters on each side say where in the PDF a gap stands.
_CONTEXT: Final = 40
#: How many of the card's own characters on each side say what size the article's type is.
_BODY_SAMPLE: Final = 400
#: Two type sizes, or two heights on a page, this close (in points) are the same.
_SAME_SIZE: Final = 0.5
_SAME_HEIGHT: Final = 2.0
_NOTE_MARK: Final = re.compile(r"\W*(?:\d{1,3}(?!\d)|[*\u2020\u2021\u00a7])")

type _LineAt = tuple[int, int]
"""A line of the PDF: the index of its page, and its own on that page."""


def _compared(text: str) -> tuple[str, list[int]]:
    """`text` as the labels are compared, with no hyphen, since a line-end one may be kept or dropped."""
    view = snapshots.comparison_view(text)
    kept = [(c, at) for c, at in zip(view.text, view.positions, strict=True) if c != "-"]
    return "".join(c for c, _ in kept), [at for _, at in kept]


class _Pdf:
    def __init__(self, page: SavedPage) -> None:
        self._text, self._positions = _compared(page.text)
        pages = [
            PdfPageText(number, _page_lines(one))
            for number, one in enumerate(PdfReader(BytesIO(page.raw), strict=False).pages, start=1)
        ]
        removed = {(line.page_number, line.text) for line in lay_out_pages(pages).removed_lines}
        #: The lines the snapshot's text was made from: the extractor leaves the others out.
        self._pages: list[list[PositionedLine]] = [
            [
                line
                for line in one.lines
                if line.text.strip() and (one.page_number, line.text.strip()) not in removed
            ]
            for one in pages
        ]
        drawn: list[str] = []
        self._line_of: list[_LineAt] = []
        for number, lines in enumerate(self._pages):
            for index, line in enumerate(lines):
                compared, _ = _compared(normalize(line.text, NORMALIZER_VERSION).text)
                drawn.append(compared)
                self._line_of += [(number, index)] * len(compared)
        self._drawn = "".join(drawn)

    def _between(self, start: int, end: int) -> tuple[int, int]:
        return bisect.bisect_left(self._positions, start), bisect.bisect_left(self._positions, end)

    def kinds(self, before: Sequence[int], after: Sequence[int]) -> Iterator[GapKind]:
        first, last = self._between(before[1], after[0])
        left, right = self._between(*before)[0], self._between(*after)[1]
        around = self._text[max(left, first - _CONTEXT) : min(right, last + _CONTEXT)]
        at = self._drawn.find(around)
        if at < 0 or self._drawn.find(around, at + 1) >= 0:
            yield GapKind.RUNNING_TEXT  # not in the PDF once, so it cannot be placed
            return
        start = at + first - max(left, first - _CONTEXT)
        end = start + last - first
        body = self._size_of_type(
            [
                *range(start - min(_BODY_SAMPLE, first - left), start),
                *range(end, end + min(_BODY_SAMPLE, right - last)),
            ]
        )
        whole: set[_LineAt] = set()
        for line, characters in itertools.groupby(range(start, end), key=self._line_of.__getitem__):
            held = list(characters)
            if self._is_on(line, held[0] - 1) or self._is_on(line, held[-1] + 1):
                rest = "".join(self._drawn[character] for character in held)
                yield GapKind.PUNCTUATION if _is_punctuation(rest) else GapKind.RUNNING_TEXT
            else:
                whole.add(line)
        for line in whole:
            yield self._of_line(line, body)

    def _is_on(self, line: _LineAt, character: int) -> bool:
        return 0 <= character < len(self._line_of) and self._line_of[character] == line

    def _size_of_type(self, characters: Iterable[int]) -> float:
        sizes = Counter(
            round(self._line(self._line_of[c]).font_size, 1)
            for c in characters
            if 0 <= c < len(self._line_of)
        )
        return sizes.most_common(1)[0][0]

    def _line(self, at: _LineAt) -> PositionedLine:
        return self._pages[at[0]][at[1]]

    def _of_line(self, at: _LineAt, body: float) -> GapKind:
        line = self._line(at)
        if _is_punctuation(line.text):
            return GapKind.PUNCTUATION
        if self._is_a_running_line(at, body) or self._is_a_footnote(at, body):
            return GapKind.FURNITURE
        letters = sum(character.isalpha() for character in line.text)
        larger = line.font_size > body + _SAME_SIZE
        if (
            larger
            and letters > 3
            and len(words_of(line.text)) <= _SHORT_LINE
            and not _ends_as_a_sentence(line.text)
        ):
            return GapKind.HEADING
        return GapKind.RUNNING_TEXT

    def _edges(self, page: int) -> tuple[list[int], list[int]]:
        """The lines nearest the top of a page and nearest its foot, the outermost first."""
        down = sorted(range(len(self._pages[page])), key=lambda index: -self._pages[page][index].y)
        return down[:EDGE_ZONE_LINES], down[::-1][:EDGE_ZONE_LINES]

    def _is_a_running_line(self, at: _LineAt, body: float) -> bool:
        """A header or a footer: at the page's edge, where other pages have theirs."""
        page, index = at
        line = self._line(at)
        for edge in (0, 1):
            here = self._edges(page)[edge]
            if index not in here:
                continue
            elsewhere = [
                self._pages[other][self._edges(other)[edge][rank]]
                for other in range(len(self._pages))
                if other != page
                for rank in range(len(self._edges(other)[edge]))
            ]
            level = [other for other in elsewhere if abs(other.y - line.y) <= _SAME_HEIGHT]
            if any(_without_numbers(other.text) == _without_numbers(line.text) for other in level):
                return True
            outward = 1 if edge == 0 else -1
            articles_type = [
                other
                for lines in self._pages
                for other in lines
                if other.font_size > body - _SAME_SIZE and (other.y - line.y) * outward >= -_SAME_HEIGHT
            ]
            small = [other for other in level if other.font_size < body - _SAME_SIZE]
            if index == here[0] and line.font_size < body - _SAME_SIZE and small and not articles_type:
                return True
        return False

    def _is_a_footnote(self, at: _LineAt, body: float) -> bool:
        """Small type that opens with a note's mark and goes on to the foot of the page."""
        page, index = at
        lines = self._pages[page]
        block: list[int] = []
        for other in sorted(range(len(lines)), key=lambda other: lines[other].y):
            if self._is_a_running_line((page, other), body):
                continue
            if lines[other].font_size >= body - _SAME_SIZE:
                break
            block.append(other)
        return index in block and _NOTE_MARK.match(lines[block[-1]].text) is not None


def _without_numbers(text: str) -> str:
    return re.sub(r"\d+", "#", " ".join(text.split())).casefold()


# --------------------------------------------------------------------------------------------
# The coach's approval of one gap
# --------------------------------------------------------------------------------------------

#: Asked about one gap of one case; True only when the coach approves leaving that gap out.
ApproveGap = Callable[[str, Gap], bool]

GAP_QUESTION: Final = (
    "{case_id}: the card leaves out {characters} characters of the article's own text, at {start}-{end} of "
    "its saved page. Does the coach approve leaving out this one gap? Type yes to approve it: "
)


def terminal_gap_approval(stdin: TextIO, stdout: TextIO) -> ApproveGap:
    """Ask the coach about one gap, by case ID. Only `yes` approves; no terminal approves nothing."""

    def ask(case_id: str, gap: Gap) -> bool:
        if not stdin.isatty():
            return False
        stdout.write(
            GAP_QUESTION.format(case_id=case_id, characters=gap.characters, start=gap.start, end=gap.end)
        )
        stdout.flush()
        return stdin.readline().strip().lower() == "yes"

    return ask


@dataclass(frozen=True)
class SettledGaps:
    """A case's gaps with the coach's approvals: what to print, what to keep, and what is refused."""

    lines: tuple[str, ...]
    approvals: list[dict[str, Any]]
    """Every approval that counts, as `case.json` keeps it: a place, a size and a date."""
    refused: tuple[Gap, ...]


def settle_gaps(
    case: Mapping[str, Any], gaps: Sequence[Gap], approve: ApproveGap | None, today: date | None = None
) -> SettledGaps:
    """Hold each gap of running text to its approval in `case`, asking `approve` for one that has none.

    An approval counts for the gap with its place and its size and for no other, and one that no gap has
    any more is not kept. Without `approve` nobody is asked.
    """
    case_id = case["case_id"]
    given = {(one["start"], one["characters"]): one for one in case.get(snapshots.APPROVED_GAPS_KEY) or ()}
    lines: list[str] = []
    approvals: list[dict[str, Any]] = []
    refused: list[Gap] = []
    for gap in gaps:
        said = ""
        if gap.is_running_text:
            approval = given.get((gap.start, gap.characters))
            if approval is None and approve is not None and today is not None and approve(case_id, gap):
                approval = {
                    "start": gap.start,
                    "characters": gap.characters,
                    "approved_on": today.isoformat(),
                }
            if approval is None:
                refused.append(gap)
                said = ", not approved by the coach"
            else:
                approvals.append(approval)
                said = f", approved by the coach on {approval['approved_on']}"
        lines.append(f"gap: {case_id}: {gap.summary()}{said}")
    return SettledGaps(tuple(lines), approvals, tuple(refused))


def keep_approvals(case: dict[str, Any], approvals: list[dict[str, Any]]) -> bool:
    """Write `approvals` into `case` in place of those it has; return whether that changed it."""
    if (case.get(snapshots.APPROVED_GAPS_KEY) or []) == approvals:
        return False
    case.pop(snapshots.APPROVED_GAPS_KEY, None)
    if approvals:
        case[snapshots.APPROVED_GAPS_KEY] = approvals
    return True
