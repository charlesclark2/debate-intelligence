"""A PDF page's text in runs, each with its place, its type size and how far it is raised (v1-e09-t77).

pypdf hands a page's text to a visitor in runs, and hides two things a raised number needs:

* it ends a run at a change of type but not at a move of the pen, so a number raised in type of one size is
  inside the run before it. :func:`page_runs` can ask for the page with its type set again, to what it is,
  before each text drawn after a move. That ends the run there;
* it leaves out the font's own rise (the `Ts` operator), so that is followed here.

It does not say where a run ends either. That is worked out from the font, for the gaps between words
(:mod:`~debate_core.integrations.pdf_letter_widths`, v1-e09-t93).

The text is pypdf's either way. A caller compares the two, and :func:`split_runs` gives the page's own runs
back if a letter differs.
"""

from __future__ import annotations

import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from typing import Any, Final

import pypdf
from pypdf.generic import ContentStream, NameObject

from debate_core.integrations.pdf_letter_widths import LetterWidths, ShownText, Spacing

__all__ = ["DrawnBar", "TextRun", "page_runs", "split_runs"]

_SHOWS_TEXT: Final = frozenset({b"Tj", b"TJ", b"'", b'"'})
_MOVES_FIRST: Final = frozenset({b"'", b'"'})
_MOVES_THE_PEN: Final = frozenset({b"BT", b"Td", b"TD", b"Tm", b"T*"})
_MOVES: Final = frozenset({b"Td", b"TD", b"Tm", b"T*", b"Ts"})
_CONTENTS: Final = "/Contents"
_THINNEST_BOX: Final = 1.6
"""A filled box no higher than this, in points, is a drawn line."""
_SHORTEST_BAR: Final = 2.0


@dataclass(frozen=True, slots=True)
class TextRun:
    """Some of a page's text, drawn in one go."""

    text: str
    x: float
    """Where it starts, in points from the page's left edge, without the font's rise."""
    y: float
    size: float
    along: float
    """Where it starts on its own line: `x` for text that is not turned."""
    above: float
    """How far up its baseline is, measured across its line, with the font's rise."""
    direction: tuple[float, float]
    """Which way its line runs: (1, 0) for text that is not turned."""
    reach: tuple[float, float] | None = None
    """Where its first letter starts and its last one ends on its line, as `along`.

    None when the font does not say, or gives every letter one width."""

    @property
    def is_upright(self) -> bool:
        return self.runs_as((1.0, 0.0))

    def runs_as(self, direction: tuple[float, float]) -> bool:
        return math.dist(self.direction, direction) < 0.02


@dataclass(frozen=True, slots=True)
class DrawnBar:
    """A thin level line on a page."""

    left: float
    right: float
    y: float


class _Drawing:
    """Follows what a page draws, for what pypdf's text visitor is not told."""

    def __init__(self) -> None:
        self.runs: list[TextRun] = []
        self.bars: set[DrawnBar] = set()
        self._rise = self._shown_rise = 0.0
        self._spacing = Spacing()
        self._kept: list[tuple[float, Spacing]] = []
        self._pen: tuple[float, float] | None = None
        self._shown: list[ShownText] = []
        """What was shown since the last run ended."""
        self._has_moved = True
        self._reached = 0.0
        """Where the last run ended, as `along`."""
        self._widths = LetterWidths()

    def before(self, operator: bytes, operands: Sequence[Any], cm: Sequence[float], _tm: object) -> None:
        if operator in _SHOWS_TEXT:
            self._shown_rise = self._rise
            if operator in _MOVES_FIRST:
                self._has_moved = True
            self._shown.append(ShownText(operands[-1:], self._spacing, after_a_move=self._has_moved))
            self._has_moved = False
        elif operator in _MOVES_THE_PEN:
            self._has_moved = True
        elif operator == b"q":
            self._kept.append((self._rise, self._spacing))
        elif operator == b"Q" and self._kept:
            self._rise, self._spacing = self._kept.pop()
        elif operator in Spacing.OPERATORS:
            self._spacing = self._spacing.after(operator, operands)
        elif operator in {b"Ts", b"m", b"l", b"re"}:
            try:
                numbers = [float(operand) for operand in operands]
                if operator == b"Ts":
                    self._rise = numbers[0]
                else:
                    self._draw(operator, numbers, cm)
            except (IndexError, TypeError, ValueError):
                return  # a damaged operator draws nothing; pypdf reads on past one too

    def _draw(self, operator: bytes, numbers: Sequence[float], cm: Sequence[float]) -> None:
        to = _placed(numbers[0], numbers[1], cm)
        if operator == b"re":
            self._add_bar(to, _placed(numbers[0] + numbers[2], numbers[1] + numbers[3], cm))
        else:
            if operator == b"l" and self._pen is not None:
                self._add_bar(self._pen, to)
            self._pen = to

    def _add_bar(self, one: tuple[float, float], other: tuple[float, float]) -> None:
        if abs(one[1] - other[1]) < _THINNEST_BOX and abs(one[0] - other[0]) > _SHORTEST_BAR:
            ends = sorted((one[0], other[0]))
            self.bars.add(DrawnBar(round(ends[0], 1), round(ends[1], 1), round((one[1] + other[1]) / 2, 1)))

    def text(self, text: str, cm: Sequence[float], tm: Sequence[float], font: object, size: float) -> None:
        if not text:
            return
        shown: list[ShownText] = []
        if text != "\n":  # a line's end comes when the next text is already shown
            shown, self._shown = self._shown, []
        x, y = _placed(tm[4], tm[5], cm)
        right = (tm[0] * cm[0] + tm[1] * cm[2], tm[0] * cm[1] + tm[1] * cm[3])
        up = (tm[2] * cm[0] + tm[3] * cm[2], tm[2] * cm[1] + tm[3] * cm[3])
        length = math.hypot(*right) or 1.0
        direction = (right[0] / length, right[1] / length)
        across = (-direction[1], direction[0])
        if across[0] * up[0] + across[1] * up[1] < 0:
            across = (-across[0], -across[1])  # a page that is drawn from the top down
        along = x * direction[0] + y * direction[1]
        reach = None
        if (width := self._widths.of(shown, font, size)) is not None:
            # pypdf gives a run that follows no move the place of the one before it.
            starts = along if shown[0].after_a_move else self._reached
            reach = starts, starts + width * length
            self._reached = reach[1]
        raised_to = (x + self._shown_rise * up[0], y + self._shown_rise * up[1])
        self.runs.append(
            TextRun(
                text=text,
                x=x,
                y=y,
                size=size * math.hypot(tm[2], tm[3]) * math.hypot(cm[2], cm[3]),
                along=along,
                above=raised_to[0] * across[0] + raised_to[1] * across[1],
                direction=direction,
                reach=reach,
            )
        )


def _placed(x: float, y: float, cm: Sequence[float]) -> tuple[float, float]:
    return x * cm[0] + y * cm[2] + cm[4], x * cm[1] + y * cm[3] + cm[5]


def _drawing_of(page: pypdf.PageObject) -> _Drawing:
    drawing = _Drawing()
    page.extract_text(visitor_operand_before=drawing.before, visitor_text=drawing.text)
    return drawing


def page_runs(page: pypdf.PageObject) -> list[TextRun]:
    """The page's text in pypdf's own runs."""
    return _drawing_of(page).runs


def split_runs(page: pypdf.PageObject, own: Sequence[TextRun]) -> tuple[list[TextRun], frozenset[DrawnBar]]:
    """The page's text in runs that end at a move too, and the level lines it draws.

    `own` is :func:`page_runs` of it, given back if the text is not the same to the letter.
    """
    contents = page.get(_CONTENTS)
    if contents is None:
        return list(own), frozenset()
    stream = ContentStream(contents.get_object(), page.pdf, "bytes")
    stream.operations = list(_with_type_set_at_moves(stream.operations))
    page[NameObject(_CONTENTS)] = stream
    try:
        drawing = _drawing_of(page)
    finally:
        page[NameObject(_CONTENTS)] = contents
    same = "".join(run.text for run in drawing.runs) == "".join(run.text for run in own)
    return drawing.runs if same else list(own), frozenset(drawing.bars)


def _with_type_set_at_moves(operations: Sequence[tuple[Any, bytes]]) -> Iterator[tuple[Any, bytes]]:
    """`operations`, with the type in use set once more before each text drawn after a move."""
    in_use: Any = None
    kept: list[Any] = []
    moved = False
    for operands, operator in operations:
        if operator == b"Tf":
            in_use, moved = operands, False
        elif operator == b"q":
            kept.append(in_use)
        elif operator == b"Q" and kept:
            in_use, moved = kept.pop(), True
        elif operator in _MOVES:
            moved = True
        elif operator in _SHOWS_TEXT:
            if (moved or operator in _MOVES_FIRST) and in_use is not None:
                yield in_use, b"Tf"
            moved = False
        yield operands, operator
