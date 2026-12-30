"""The spaces that a PDF only shows, by where each word stands (v1-e09-t93).

A PDF need not hold a space: it may place each word by itself. pypdf reads a wide enough gap as one, but it
measures the gap against the type set last. A file that sets its type after its place, as macOS may write
them, can lose every space that way.

Here a gap is measured by the font's own widths. Between two pieces on one line, :data:`LEAST_SPACE` of the
type size or more is a space. No list of words is asked, and nothing is guessed: where the page shows no gap,
or the font states no widths, the text stays.

**Measured on the 38 stored PDFs.** One had lost its spaces: 14,047 are shown there and were not in the text.
The widest gap inside one of its words is 0.041, a formula's comma has 0.2, and the narrowest gap between two
words is 0.248. The other 37 lack none, so this changes no letter of them.

**What gains none,** because its gaps are not between running words:

* a line with no word, or with fewer words than figures and the like: letters set wide apart, a formula. Its
  signs and single letters are not counted, so a sentence with a formula in it is a line of words;
* a line with a gap over :data:`WIDEST_SPACE` after its first word: a row of a table, or a line with a hole
  where a formula stands;
* text in a font whose letters all have one width, as code has. It is not measured;
* a sign of a formula, with the text beside it, two single letters or digits, and the point of ".5";
* anything beside a letter of a language that is written without spaces;
* the place before a raised number, which touches what it is raised above.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterator, Sequence
from dataclasses import replace
from itertools import pairwise
from typing import Final

from debate_core.integrations.pdf_runs import TextRun

__all__ = ["LEAST_SPACE", "WIDEST_SPACE", "spaces_shown", "with_spaces"]

LEAST_SPACE: Final = 0.15
"""In parts of the type size, as is the next."""
WIDEST_SPACE: Final = 2.0
"""A line set to the full width has gaps up to 1.87 on the stored PDF."""

_LEAST_RAISED: Final = 0.12
_WORD: Final = re.compile(r"(?:(?![\U0001d400-\U0001d7ff])[^\W\d_]){2,}")
"""Two letters or more, and not a formula's italic ones."""
_SINGLE: Final = re.compile(r"[(\[{]*[^\W_][)\]},;]*")
"""One letter or digit, as in "O S T" or "(0, 1)", and not an initial's "J."."""
_STARTS_A_NUMBER: Final = re.compile(r"(?:.*[^\w.)\]])?\.")
"""A piece whose last point has no figure before it, as in "|.5|", which a formula may set as ". 5"."""
_WITHOUT_SPACES: Final = re.compile(
    r"[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef\U00020000-\U0003ffff]"
)
"""Chinese, Japanese, Thai, Lao, Burmese and Khmer."""


def spaces_shown(runs: Sequence[TextRun]) -> list[int]:
    """Where a page's text lacks a space that its places show, in order.

    `runs` are :func:`~debate_core.integrations.pdf_runs.split_runs`'s, which end where the pen moves.
    """
    places: list[int] = []
    line: list[tuple[int, TextRun]] = []
    position = 0
    for run in runs:
        if run.text.strip("\n"):
            line.append((position, run))
        position += len(run.text)
        if "\n" in run.text:
            places += _of_line(line)
            line = []
    return places + list(_of_line(line))


def with_spaces(runs: Sequence[TextRun], places: Sequence[int]) -> list[TextRun]:
    """`runs`, whichever way the page's text is cut into them, with a space at each of `places`."""
    spaced: list[TextRun] = []
    left = list(places)[::-1]
    position = 0
    for run in runs:
        pieces: list[str] = []
        at = position
        while left and left[-1] < position + len(run.text):
            pieces += [run.text[at - position : left[-1] - position], " "]
            at = left.pop()
        spaced.append(replace(run, text="".join((*pieces, run.text[at - position :]))) if pieces else run)
        position += len(run.text)
    return spaced


def _of_line(line: Sequence[tuple[int, TextRun]]) -> Iterator[int]:
    """The places of one line's spaces."""
    if not line:
        return
    text = line[0][1].text
    ends: list[int] = []
    """Where each part of the line that no gap is in ends, in its text."""
    places: list[int] = []
    for (_, before), (at, run) in pairwise(line):
        gap = _gap(before, run)
        if gap > WIDEST_SPACE and _WORD.search(text):
            return
        if gap >= LEAST_SPACE and not before.text[-1].isspace() and not run.text[0].isspace():
            ends.append(len(text))
            places.append(at)
        text += run.text
    parts = [text[start:stop].split() for start, stop in pairwise((0, *ends, len(text)))]
    longer = [
        piece for part in parts for piece in part if not (_SINGLE.fullmatch(piece) or _is_a_sign(piece))
    ]
    words = sum(_WORD.search(piece) is not None for piece in longer)
    if not words or 2 * words < len(longer):
        return
    for at, (left, right) in zip(places, pairwise(parts), strict=True):
        if _are_set_apart(left[-1], right[0]):
            yield at


def _gap(before: TextRun, run: TextRun) -> float:
    """How far `run` starts after `before` ends, in parts of the larger type size; 0 when nobody can say."""
    size = max(before.size, run.size)
    if (
        before.reach is None
        or run.reach is None
        or not size
        or not run.runs_as(before.direction)
        or run.above > before.above + _LEAST_RAISED * size
    ):
        return 0.0
    return (run.reach[0] - before.reach[1]) / size


def _are_set_apart(left: str, right: str) -> bool:
    """Whether the gap between two pieces of a line of words is a space between words."""
    if _WITHOUT_SPACES.match(left[-1]) or _WITHOUT_SPACES.match(right[0]):
        return False
    if _is_a_sign(left) or _is_a_sign(right):
        return False
    if _STARTS_A_NUMBER.fullmatch(left) and right[0].isdigit():
        return False
    return not (_SINGLE.fullmatch(left) and _SINGLE.fullmatch(right))


def _is_a_sign(piece: str) -> bool:
    """Whether a piece is a formula's sign alone. A dash is a sentence's own."""
    return all(unicodedata.category(character) == "Sm" for character in piece)
