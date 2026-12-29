"""A PDF page's runs as the lines the layout rules read, each with what is raised in it (v1-e09-t53).

A line's text, place and first type size are what `pdf-layout-1` read. Beside them it says the size most of it
is set in, and which of its text is raised: the marks of the notes, and the number a note opens with.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from dataclasses import replace

from debate_core.integrations.pdf_raised_numbers import DocumentMark, RaisedText
from debate_core.integrations.pdf_runs import TextRun
from debate_core.integrations.raised_numbers import needs_a_space_after
from debate_core.retrieval.pdf_footnotes import RaisedPiece
from debate_core.retrieval.pdf_layout import PositionedLine

__all__ = ["page_lines"]

_SMALLER: float = 0.9
_LEAST_RAISED: float = 0.12


def page_lines(
    own: Sequence[TextRun],
    split: Sequence[TextRun],
    raised: Sequence[RaisedText] = (),
    powers: Sequence[DocumentMark] = (),
) -> tuple[PositionedLine, ...]:
    """The page's lines in drawing order, blank ones too: one for each line of its text.

    Each of `powers` is written with a "^" before it, and a space after one that something touches.
    """
    put_in: list[tuple[int, str]] = []
    text = "".join(run.text for run in own)
    for power in powers:
        put_in.append((power.start, "^"))
        if needs_a_space_after(power.mark.written or "", text[power.stop : power.stop + 1]):
            put_in.append((power.stop, " "))
    first_runs, runs = _Runs(own), _Runs(split)
    lines: list[PositionedLine] = []
    start = 0
    left = list(raised)[::-1]
    for line in text.split("\n"):
        stop = start + len(line)
        if line.strip():
            begins = start + len(line) - len(line.lstrip())
            first = first_runs.over(begins, begins + 1)[0][2]
            of_line = runs.over(begins, stop)
            pieces: list[RaisedPiece] = []
            if (opening := _raised_opening(of_line)) is not None:
                pieces.append(RaisedPiece(opening[0] - start, opening[1] - start, text[slice(*opening)]))
            while left and left[-1].start < stop:
                one = left.pop()
                if one.start >= begins and not (pieces and one.start - start < pieces[-1].stop):
                    piece = RaisedPiece(
                        one.start - start, one.start - start + len(one.text), one.text, one.may_be_a_note
                    )
                    _add(pieces, piece, line)
            placed = PositionedLine(line, first.x, first.y, first.size, _main_size(of_line), tuple(pieces))
            signs = [(at - start, sign) for at, sign in put_in if start <= at <= stop]
            lines.append(_with(signs, placed))
        else:
            lines.append(PositionedLine(line, 0.0, 0.0, 0.0))
        start = stop + 1
    return tuple(lines)


def _with(signs: Sequence[tuple[int, str]], line: PositionedLine) -> PositionedLine:
    """`line` with each sign put in, and what is raised after it moved along."""
    for at, sign in reversed(signs):
        moved = tuple(
            replace(piece, start=piece.start + len(sign), stop=piece.stop + len(sign))
            if piece.start >= at
            else piece
            for piece in line.raised
        )
        line = replace(line, text=line.text[:at] + sign + line.text[at:], raised=moved)
    return line


class _Runs:
    """Runs by the characters they hold, asked for in order."""

    def __init__(self, runs: Sequence[TextRun]) -> None:
        self._runs: list[tuple[int, int, TextRun]] = []
        self._at = 0
        position = 0
        for run in runs:
            begins = position + len(run.text) - len(run.text.lstrip())
            ends = position + len(run.text.rstrip())
            if begins < ends:
                self._runs.append((begins, ends, run))
            position += len(run.text)

    def over(self, start: int, stop: int) -> list[tuple[int, int, TextRun]]:
        while self._at < len(self._runs) and self._runs[self._at][1] <= start:
            self._at += 1
        found: list[tuple[int, int, TextRun]] = []
        for begins, ends, run in self._runs[self._at :]:
            if begins >= stop:
                break
            found.append((max(begins, start), min(ends, stop), run))
        return found


def _main_size(runs: Sequence[tuple[int, int, TextRun]]) -> float:
    sizes: Counter[float] = Counter()
    for begins, ends, run in runs:
        sizes[round(run.size, 1)] += ends - begins
    return max(sizes, key=lambda size: (sizes[size], size))


def _raised_opening(runs: Sequence[tuple[int, int, TextRun]]) -> tuple[int, int] | None:
    """Where the small raised text a line opens with stands: a note's own number."""
    size = _main_size(runs)
    base = next(run for _, _, run in runs if round(run.size, 1) == size)
    begins, ends, first = runs[0]
    if first.size > _SMALLER * size or first.above <= base.above + _LEAST_RAISED * size:
        return None
    for after, stops, run in runs[1:]:
        if after != ends or run.size > _SMALLER * size or run.above != first.above:
            break
        ends = stops  # "1" and "2", drawn one by one
    return begins, ends


def _add(pieces: list[RaisedPiece], piece: RaisedPiece, line: str) -> None:
    """Adds a piece, to the one before it when a scan has only put a space between two digits of one."""
    before = pieces[-1] if pieces else None
    if (
        before is not None
        and before.start > 0
        and before.text.isdigit()
        and piece.text.isdigit()
        and not line[before.stop : piece.start].strip()
    ):
        pieces[-1] = RaisedPiece(
            before.start, piece.stop, before.text + piece.text, before.may_be_a_note and piece.may_be_a_note
        )
    else:
        pieces.append(piece)
