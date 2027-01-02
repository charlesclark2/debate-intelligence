"""The line at a PDF's end that says who wrote its text (v1-e09-t105).

A leaflet or a brief may name its author only there: "Text by Professor Mara Quell, version 3, May 2015".
:func:`read_closing_credit` reads it where it says that the **text** is theirs: a "Design by" or a bare "By"
names nobody, since at a page's end that may be anybody.

A title may stand before the name. :mod:`~debate_core.retrieval.author_notes` reads it as that author's post,
and here it comes off, because a byline's reader takes "Professor Mara Quell" for no name. Nobody is named
when anything on the line is neither a name nor what may follow one.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Final

from debate_core.retrieval.author_line import people_on
from debate_core.retrieval.bio_sentences import sentences
from debate_core.retrieval.pdf_layout import PositionedLine
from debate_core.retrieval.person_names import ROLE, TITLES, reads_as_a_writer

__all__ = ["read_closing_credit"]

_LINES_READ: Final = 4
"""How many of the last lines are read: a page's number or its address may come after the credit."""
_CREDIT: Final = re.compile(r"\W*(?:text|words|story|written)\s+by\b\s*:?\s*(?P<rest>.+)", re.IGNORECASE)
_TAIL: Final = re.compile(
    r"[\s,;|(]*\b(?:v(?:ersion|\.)?\s*\d[\d.]*|(?:\d{1,2}\s+)?(?:january|february|march|april|may|june|july|"
    r"august|september|october|november|december)\s+(?:\d{1,2},?\s+)?\d{4}|(?:19|20)\d\d)\b.*$",
    re.IGNORECASE,
)
"""The version and the date of the text, which end its credit."""
_BETWEEN: Final = re.compile(r"(\s*(?:,\s*and\b|,|\band\b|&)\s*)", re.IGNORECASE)
_A_TITLES_LAST_WORD: Final = re.compile(
    rf"(?:{ROLE}|{'|'.join(sorted(TITLES - {'the'}))}|emerit(?:us|a))\.?", re.IGNORECASE
)


def read_closing_credit(lines: Sequence[PositionedLine]) -> tuple[str, ...]:
    """The authors that the last of the `lines` of a PDF's last page name; nobody when two lines do."""
    last = [line.text for line in lines if line.text.strip()][-_LINES_READ:]
    named = [names for text in last if (names := _credited(" ".join(text.split())))]
    return named[0] if len(named) == 1 else ()


def _credited(text: str) -> tuple[str, ...]:
    credit = _CREDIT.fullmatch(text)
    if credit is None:
        return ()
    listed = sentences(_TAIL.sub("", credit["rest"]))[0].rstrip(" .,;")
    return people_on("".join(_without_a_title(part) for part in _BETWEEN.split(listed)), a_byline=True)


def _without_a_title(name: str) -> str:
    """`name` without the post before it: "Mara Quell" for "Senior Fellow Mara Quell". As it is when it reads
    as a name already ("Dr. Mara Quell"), or as none."""
    words = name.split()
    if reads_as_a_writer(name):
        return name
    for last in range(len(words) - 3, -1, -1):
        rest = " ".join(words[last + 1 :])
        if _A_TITLES_LAST_WORD.fullmatch(words[last]) and reads_as_a_writer(rest):
            return rest if all(word[0].isupper() for word in words[: last + 1]) else name
    return name
