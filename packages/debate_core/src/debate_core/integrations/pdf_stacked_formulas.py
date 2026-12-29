"""Fractions a PDF stacks, one part over a drawn bar and one under it (v1-e09-t77).

Its text gives the two parts in a row, "25 48", with no line between them. Nothing here writes one: it is
found so that it can be named.

Text over text beside other text is mostly a table: 38 real PDFs have 14,600 such places and ten formulas.
What tells a fraction is its bar, no wider than its parts, both in the middle of it, with text beside it at
its height. An underlined heading has nothing beside its bar, and an underlined item of a list has a bar as
wide as the item over a line that is not in the middle of it. On those PDFs the rule is never wrong. It cannot
see a formula with no bar, such as a sum with its limits.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from dataclasses import dataclass
from typing import Final

from debate_core.integrations.document_marks import Mark, MarkKind
from debate_core.integrations.pdf_raised_numbers import DocumentMark
from debate_core.integrations.pdf_runs import DrawnBar, TextRun

__all__ = ["stacked_formula_marks"]

_MOST_BARS: Final = 5_000
"""A page with more is a map or a chart."""
_WIDEST: Final = 300.0
_LETTER_WIDTH: Final = 0.5
"""A letter's width in its type size, near enough: pypdf says where a text starts and not where it ends."""
_LEAST_SPARE: Final = -0.5
_MOST_SPARE: Final = 1.0
"""How much wider the bar is than the wider of its parts, in type sizes."""
_OFF_THE_MIDDLE: Final = 0.35


@dataclass(slots=True)
class _Piece:
    """Runs of one line and one size, side by side."""

    text_at: int
    text: str
    x: float
    y: float
    size: float

    @property
    def end(self) -> float:
        return self.x + _LETTER_WIDTH * self.size * len(self.text.strip())

    @property
    def middle(self) -> float:
        return (self.x + self.end) / 2


def stacked_formula_marks(
    page: int, runs: Sequence[TextRun], bars: Collection[DrawnBar]
) -> list[DocumentMark]:
    """A mark for each stacked fraction of a page, over the part above its bar, in reading order."""
    if not bars or len(bars) > _MOST_BARS:
        return []
    pieces = _pieces(runs)
    found = {
        top.text_at: DocumentMark(
            page,
            top.text_at,
            top.text_at + len(top.text),
            Mark(MarkKind.FORMULA, None, (), len(top.text) + len(bottom.text)),
        )
        for bar in bars
        if (parts := _parts(bar, pieces)) is not None
        for top, bottom in (parts,)
    }
    return [found[start] for start in sorted(found)]


def _pieces(runs: Sequence[TextRun]) -> list[_Piece]:
    pieces: list[_Piece] = []
    position = 0
    line_goes_on = False
    for run in runs:
        text = run.text.strip()
        start = position + len(run.text) - len(run.text.lstrip())
        position += len(run.text)
        if text and run.is_upright and run.size > 0:
            last = pieces[-1] if line_goes_on else None
            if last is not None and abs(last.y - run.above) < 0.05 and abs(last.size - run.size) < 0.05:
                last.text += " " * (start - last.text_at - len(last.text)) + text
            else:
                pieces.append(_Piece(start, text, run.x, run.above, run.size))
            line_goes_on = True
        if "\n" in run.text:
            line_goes_on = False
    return pieces


def _parts(bar: DrawnBar, pieces: Sequence[_Piece]) -> tuple[_Piece, _Piece] | None:
    """What is over and under a bar that is a fraction's; None for any other."""
    if bar.right - bar.left > _WIDEST:
        return None
    within = [piece for piece in pieces if bar.left - 3 <= piece.x < bar.right]
    over = [piece for piece in within if 0 < piece.y - bar.y < piece.size]
    under = [piece for piece in within if 0.4 * piece.size < bar.y - piece.y < 1.5 * piece.size]
    if not over or not under or not any(_is_beside(bar, piece) for piece in pieces):
        return None
    middle = (bar.left + bar.right) / 2
    top = min(over, key=lambda piece: abs(piece.middle - middle))
    bottom = min(under, key=lambda piece: abs(piece.middle - middle))
    size = max(top.size, bottom.size)
    spare = bar.right - bar.left - max(piece.end - piece.x for piece in (*over, *under))
    is_centered = max(abs(top.middle - middle), abs(bottom.middle - middle)) <= _OFF_THE_MIDDLE * size
    return (top, bottom) if is_centered and _LEAST_SPARE * size <= spare <= _MOST_SPARE * size else None


def _is_beside(bar: DrawnBar, piece: _Piece) -> bool:
    at_its_height = -0.1 * piece.size < bar.y - piece.y < 0.6 * piece.size
    return at_its_height and (
        0 <= piece.x - bar.right < piece.size or -piece.size <= bar.left - piece.end < 2 * piece.size
    )
