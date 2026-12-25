"""Author names as text: which are names, which are the same person, how one is printed (v1-e09-t41).

A page's byline holds more than names. A repository puts a "+" before each author and a "More by this
author" link after; a site lists a "View profile" link, or an account's handle. :func:`without_sign` and
:func:`is_link_text` let the harvester drop those, and :func:`is_one_full_name` lets the cite's model step
refuse a candidate that still holds one.

Two spellings of one person have one :func:`person_key`: the surname with accents and case folded, and the
first initial, so "Quell, Mara", "Mara Quell" and "M. Quell" agree. It compares the authors of one work with
each other, where two people sharing both are rare; it is no identity across works.

:func:`natural_order` turns "Quell, Mara" round for printing. What a cite stores stays as its source wrote it.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Final

__all__ = ["is_link_text", "is_one_full_name", "natural_order", "person_key", "without_sign"]

_SUFFIXES: Final = frozenset({"jr", "sr", "ii", "iii", "iv", "phd", "md"})
_SIGNS: Final = "+*†‡§¶#•·|<>«»‹›–—-_ "
_LINK_TEXT: Final = re.compile(
    r"(?:read|see|view|show|find|load) (?:more|all|full|bio|biography|profile|posts|articles)\b.*"
    r"|more (?:by|from|about|on|articles|posts|stories)\b.*"
    r"|(?:all|other|latest|recent) (?:articles|posts|stories|publications)\b.*"
    r"|(?:articles|posts|stories|publications) by\b.*"
    r"|.*\bby this author"
    r"|follow(?: (?:this|the|us|me|on|author)\b.*)?"
    r"|(?:about|contact|email|e-mail) (?:the |this )?author.*"
    r"|author(?:['’]s)? (?:bio|biography|page|profile|archive|information|website)"
    r"|(?:full )?(?:bio|biography|profile|website|email|e-mail|orcid|share)"
)
_JOINED: Final = re.compile(r"\s(?:and|&)\s|;", re.IGNORECASE)


def without_sign(name: str) -> str:
    """`name` without the marks a page puts before it: "Quell, M" for "+ Quell, M"."""
    return name.lstrip(_SIGNS)


def is_link_text(text: str) -> bool:
    """Whether `text` is what a link beside a name says ("More by this author"), not a name."""
    return _LINK_TEXT.fullmatch(" ".join(text.casefold().split())) is not None


def is_one_full_name(name: str) -> bool:
    """Whether `name` reads as one person's full name: two words or more, no sign before it, not link
    text, and not two people joined."""
    return (
        without_sign(name) == name
        and not is_link_text(name)
        and len(name.split()) >= 2
        and _JOINED.search(name) is None
    )


def _bare(word: str) -> str:
    return word.strip(" .").lower()


def natural_order(name: str) -> str:
    """ "Mara Quell" for "Quell, Mara", a suffix kept last ("Quell, Mara, Jr."); any other name as it is."""
    parts = [part.strip() for part in name.split(",")]
    if len(parts) == 2 and all(parts) and _bare(parts[1]) not in _SUFFIXES:
        return f"{parts[1]} {parts[0]}"
    if len(parts) == 3 and all(parts) and _bare(parts[2]) in _SUFFIXES:
        return f"{parts[1]} {parts[0]}, {parts[2]}"
    return name


def person_key(name: str) -> tuple[str, str]:
    """The surname, folded, and the first initial; the initial is empty for a name of one word."""
    folded = unicodedata.normalize("NFKD", natural_order(name))
    bare = "".join(c for c in folded if not unicodedata.combining(c)).casefold()
    spaced = "".join(c if c.isalnum() or c in "'’-" else " " for c in bare)
    words = [word for word in spaced.split() if word not in _SUFFIXES]
    if not words:
        return bare, ""
    return words[-1], words[0][0] if len(words) > 1 else ""
