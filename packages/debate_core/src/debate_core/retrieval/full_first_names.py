"""The full name a page gives for an author whom the cite names by initials (v1-e09-t103).

A cite may say "M. Quell" where the page's credit says "Mara Quell, professor of law at ...". The two are one
person only when the surname and **every** initial agree, and when nobody else on the page fits them:
:func:`full_names_for` returns all that do, and a caller that gets two reads neither.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from typing import Final

from debate_core.retrieval.page_title import folded
from debate_core.retrieval.person_names import name_words, reads_as_a_writer, same_person

__all__ = ["full_names_for"]

_A_WORD: Final = r"[A-ZÀ-ÖØ-Þ][\w.’'-]*"
_NO_FIRST_NAME: Final = frozenset(
    (
        "when",
        "where",
        "while",
        "what",
        "why",
        "who",
        "whom",
        "with",
        "will",
        "was",
        "may",
        "my",
        "mr",
        "mrs",
        "ms",
    )
    + (
        "meet",
        "more",
        "miss",
        "as",
        "at",
        "and",
        "an",
        "also",
        "after",
        "about",
        "by",
        "but",
        "because",
        "dear",
    )
    + (
        "dr",
        "does",
        "did",
        "editor",
        "edited",
        "follow",
        "for",
        "from",
        "he",
        "her",
        "his",
        "here",
        "if",
        "in",
    )
    + (
        "is",
        "it",
        "like",
        "professor",
        "prof",
        "read",
        "since",
        "see",
        "she",
        "so",
        "the",
        "then",
        "that",
        "this",
    )
    + ("thanks", "to", "under", "until", "view", "contact", "copyright", "credit", "on", "or", "our", "photo")
)
"""Words a sentence or a label sets before a name, with a capital."""
_BLOCKS_READ: Final = 4000


def full_names_for(name: str, blocks: Sequence[str], people: Iterable[str]) -> tuple[str, ...]:
    """Each full name in `blocks`, or among `people`, that the initials of `name` fit, each person once; none
    when `name` holds a full first name."""
    words = name_words(name)
    if len(words) < 2 or len(words[0]) != 1:
        return ()
    surname = re.escape(words[-1])
    named = re.compile(rf"(?<!\w)((?:{_A_WORD}\s+){{1,4}}){surname}(?!\w|[’'-]\w)")
    found = [
        f"{before[1].strip()} {words[-1]}"
        for block in blocks[:_BLOCKS_READ]
        if words[-1] in block
        for before in named.finditer(block)
    ]
    kept: list[str] = []
    for full in (*found, *people):
        fitting = _fitting(full, words)
        if fitting and not any(same_person(fitting, other) for other in kept):
            kept.append(fitting)
    return tuple(kept)


def _fitting(full: str, initials: Sequence[str]) -> str:
    """The end of `full` that is a name `initials` fit, with a whole first name; "" when there is none."""
    words = name_words(full)
    if not words or folded(words[-1]) != folded(initials[-1]):
        return ""
    given = [folded(word)[:1] for word in initials[:-1]]
    for start in range(len(words) - 1):
        first = words[start]
        if len(first) < 2 or folded(first) in _NO_FIRST_NAME:
            continue
        own = [folded(word)[:1] for word in words[start:-1]]
        if own[0] == given[0] and own[: len(given)] == given and reads_as_a_writer(" ".join(words[start:])):
            return " ".join(words[start:])
    return ""
