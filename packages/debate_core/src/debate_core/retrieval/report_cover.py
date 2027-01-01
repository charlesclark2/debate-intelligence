"""A report's title and authors as its first page shows them (v1-e09-t41).

A report PDF often states no title or author in its file properties, or names whoever made the file. Its
first page has them: the title in the page's largest type, and a line that starts "By". :func:`read_cover`
reads both from the page's lines (:class:`~debate_core.retrieval.pdf_layout.PositionedLine`), in the order
the page draws them. Everything it finds is a guess from how the page looks, so a cite takes it as a
heuristic, never verified.

* **Authors:** the first line that starts "By" and names people, by a web page's own rules
  (:func:`~debate_core.retrieval.author_line.people_after_by`, `v1-e09-t88`), without a date at its end. A
  line that goes on with the sentence above it names somebody the article mentions, and is passed over
  (:func:`~debate_core.retrieval.carried_on_lines.goes_on_with_by`, `v1-e09-t105`).
* **Title:** the page's largest type, when that "By" line comes after it. Large type alone is as often a
  committee's name or a cover's decoration, so with no "By" line under it, it is a title only for a file that
  states none, and only at :data:`LARGE_TYPE_POINTS` or more.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from debate_core.retrieval.author_line import people_after_by
from debate_core.retrieval.bio_sentences import sentences
from debate_core.retrieval.carried_on_lines import goes_on_with_by
from debate_core.retrieval.pdf_layout import PositionedLine

__all__ = ["LARGE_TYPE_POINTS", "ReportCover", "read_cover"]

LARGE_TYPE_POINTS: Final = 18.0
_SAME_SIZE: Final = 0.95
"""Lines within 5% of the largest size are one title: a line's size is computed, so it can differ a little."""
_MAX_TITLE_CHARACTERS: Final = 300
_ONE_TEXT: Final = 1.25
"""How far the sizes of two lines of one paragraph may differ: a line's size is that of its first words."""
_NEXT_LINE: Final = 1.7
"""How far below a line, in its type sizes, the next line of its paragraph stands."""
_RUNNING_TEXT: Final = 100
"""The characters that stand before a line in its own type when it is in the article's text, and not under a
title set as small as the text."""
_DATE_TAIL: Final = re.compile(
    r"\s*[|·•–—]?\s*\b(?:january|february|march|april|may|june|july|august|september|october|november"
    r"|december)\s+(?:\d{1,2},?\s+)?\d{4}\b.*$",
    re.IGNORECASE,
)


@dataclass(frozen=True, slots=True)
class ReportCover:
    """What a first page shows of its report's cite; empty where it shows nothing that can be trusted."""

    title: str | None = None
    authors: tuple[str, ...] = ()


def read_cover(lines: Sequence[PositionedLine], *, file_states_title: bool) -> ReportCover:
    """The title and authors the first page's `lines` show; see the module docstring."""
    by_line, authors = next(
        (
            (number, names)
            for number, line in enumerate(lines)
            if (names := _by_names(line.text)) and not _carries_on(lines, number)
        ),
        (None, ()),
    )
    largest = max((line.font_size for line in lines), default=0.0)
    large = [number for number, line in enumerate(lines) if line.font_size >= largest * _SAME_SIZE]
    title = " ".join(" ".join(lines[number].text for number in large).split())
    if len(title.split()) < 2 or len(title) > _MAX_TITLE_CHARACTERS:
        return ReportCover(authors=authors)
    over_authors = by_line is not None and large[-1] < by_line
    trusted = over_authors or (not file_states_title and largest >= LARGE_TYPE_POINTS)
    return ReportCover(title=title if trusted else None, authors=authors)


def _by_names(text: str) -> tuple[str, ...]:
    return people_after_by(_DATE_TAIL.sub("", " ".join(text.split())))


def _carries_on(lines: Sequence[PositionedLine], number: int) -> bool:
    """Whether the line at `number` goes on with the sentence of the lines above it. A title is set larger
    than the line that names its author, so a line under larger type carries nothing on."""
    line = lines[number]
    above = [one for one in lines[:number] if one.text.strip()]
    if above and not _in_one_type(above[-1], line):
        return False
    before: list[PositionedLine] = []
    under = line
    for one in reversed(above):
        if not _is_next(one, under):
            break
        before.insert(0, one)
        under = one
    said = line.text
    under = line
    for one in lines[number + 1 :]:
        if not _is_next(under, one):
            break
        said = f"{said.rstrip()} {one.text.lstrip()}"
        under = one
    in_its_type = sum(len(one.text) for one in above if _in_one_type(one, line))
    paragraph = " ".join(one.text.strip() for one in before or above[-1:])
    return goes_on_with_by(
        sentences(paragraph)[-1] if paragraph else None,
        said.lstrip(),
        in_running_text=bool(before) and in_its_type >= _RUNNING_TEXT,
    )


def _in_one_type(one: PositionedLine, other: PositionedLine) -> bool:
    sizes = (one.font_size, other.font_size)
    return max(sizes) <= _ONE_TEXT * min(sizes)


def _is_next(above: PositionedLine, line: PositionedLine) -> bool:
    """Whether `line` stands right under `above`, as the next line of one paragraph does."""
    return _in_one_type(above, line) and 0 < above.y - line.y <= _NEXT_LINE * max(
        above.font_size, line.font_size
    )
