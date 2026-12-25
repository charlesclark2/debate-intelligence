"""A report's title and authors as its first page shows them (v1-e09-t41).

A report PDF often states no title or author in its file properties, or names whoever made the file. Its
first page has them: the title in the page's largest type, and a line that starts "By". :func:`read_cover`
reads both from the page's lines (:class:`~debate_core.retrieval.pdf_layout.PositionedLine`), in the order
the page draws them. Everything it finds is a guess from how the page looks, so a cite takes it as a
heuristic, never verified.

* **Authors:** the first line that starts "By" and goes on with a person's name. Names are split at commas,
  "and" and "&", and reading stops at the first part that is not a name (a job title, a date).
* **Title:** the page's largest type, when that "By" line comes after it. Large type alone is as often a
  committee's name or a cover's decoration, so with no "By" line under it, it is a title only for a file that
  states none, and only at :data:`LARGE_TYPE_POINTS` or more.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from debate_core.retrieval.pdf_layout import PositionedLine

__all__ = ["LARGE_TYPE_POINTS", "ReportCover", "read_cover"]

LARGE_TYPE_POINTS: Final = 18.0
_SAME_SIZE: Final = 0.95
"""Lines within 5% of the largest size are one title: a line's size is computed, so it can differ a little."""
_MAX_TITLE_CHARACTERS: Final = 300
_MAX_NAME_WORDS: Final = 5
_BY_LINE: Final = re.compile(r"\s*by:?\s+(\S.*)", re.IGNORECASE)
_SEPARATOR: Final = re.compile(r"\s*(?:,|;|\s(?:and|&)\s)\s*(?:(?:and|&)\s+)?", re.IGNORECASE)
_DATE_TAIL: Final = re.compile(
    r"\s*[|·•–—]?\s*\b(?:january|february|march|april|may|june|july|august|september|october|november"
    r"|december)\s+(?:\d{1,2},?\s+)?\d{4}\b.*$",
    re.IGNORECASE,
)
_PARTICLES: Final = frozenset(
    {
        "al",
        "bin",
        "da",
        "de",
        "del",
        "della",
        "der",
        "di",
        "dos",
        "du",
        "la",
        "le",
        "ten",
        "ter",
        "van",
        "von",
    }
)
_JOB_WORDS: Final = frozenset(
    {
        "adviser", "advisor", "analyst", "associate", "center", "centre", "chair", "correspondent", "counsel",
        "department", "director", "editor", "fellow", "institute", "office", "president", "professor",
        "program", "reporter", "researcher", "senior", "staff", "team", "university", "writer",
    }
)  # fmt: skip


@dataclass(frozen=True, slots=True)
class ReportCover:
    """What a first page shows of its report's cite; empty where it shows nothing that can be trusted."""

    title: str | None = None
    authors: tuple[str, ...] = ()


def read_cover(lines: Sequence[PositionedLine], *, file_states_title: bool) -> ReportCover:
    """The title and authors the first page's `lines` show; see the module docstring."""
    by_line, authors = next(
        ((number, names) for number, line in enumerate(lines) if (names := _by_names(line.text))), (None, ())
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
    match = _BY_LINE.fullmatch(text)
    if match is None:
        return ()
    names: list[str] = []
    for part in _SEPARATOR.split(_DATE_TAIL.sub("", match[1])):
        if not _is_name(part.strip()):
            break
        names.append(" ".join(part.split()))
    return tuple(names)


def _is_name(text: str) -> bool:
    words = text.split()
    if not 2 <= len(words) <= _MAX_NAME_WORDS or any(character.isdigit() for character in text):
        return False
    return all(word[0].isupper() or word.lower() in _PARTICLES for word in words) and not any(
        word.strip(".").lower() in _JOB_WORDS for word in words
    )
