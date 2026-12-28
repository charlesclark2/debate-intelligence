"""Which author names a page gives are the site's accounts, and no writer's (v1-e09-t64).

Some sites put the login that posted an article where the writer's name belongs. :func:`account_in` tells one
from a person, by the PM's ruling of 2026-12-27:

1. **An account or role word is the whole name**, in any case: :data:`_WORDS`, with one of
   :data:`_BEFORE_A_WORD` before it or not ("admin", "Site Admin").
2. **Or it is written as a login is**: no space and no capital, in a script that has capitals ("mquell").
3. **But not when the page spells that login out as a person's full name**, with the same letters:
   "mara-quell" where the page says "Mara Quell". :class:`SpelledOut` holds the names that count, and the
   harvester says where they may stand. A body's name never counts, though "Harbor Tides" reads as a person's.

One word alone is never the test: "Quell", "AFP" and a name in Chinese characters are no accounts. Nor are
"Staff" and "Editor", which is how a newsroom credits an unsigned story, nor a name that typed data gives an
organization. Two limits: a pen name in lower case ("tide"), and an organization in lower case that nothing
types as one, read as logins. The card's note quotes the name, so a coach who knows it can put it back.

"Posted by", "Published by", "Submitted by" and "Uploaded by" before a name are no part of it here.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Final

from debate_core.retrieval.page_title import folded, letters
from debate_core.retrieval.person_names import reads_as_a_person

__all__ = ["SpelledOut", "account_in", "bare_body", "opening_name"]

_WORDS: Final = frozenset(
    ("admin", "administrator", "webmaster", "sysadmin", "superuser", "user", "guest", "author", "moderator")
)
_BEFORE_A_WORD: Final = frozenset(("site", "web", "blog", "wp", "super", "system"))
_AFTER_GUEST: Final = frozenset(("author", "user", "admin"))
_POSTED_BY: Final = re.compile(r"^(?:posted|published|submitted|uploaded)\s+by\b[\s:]*", re.IGNORECASE)
_LONGEST_NAME: Final = 6
"""How many words of a bio's opening are read as a name."""


@dataclass(frozen=True, slots=True)
class SpelledOut:
    """What a page offers to show that a login is a person's name."""

    names: tuple[str, ...] = ()
    """Names in full, each the whole text of an element that names the page's author."""
    bodies: frozenset[str] = field(default_factory=frozenset[str])
    """The site's, the publication's, the publisher's and any typed organization's names, by
    :func:`bare_body`: nobody's, however they read."""

    def holds(self, login: str) -> bool:
        return any(
            letters(name) == letters(login) and reads_as_a_person(name) and bare_body(name) not in self.bodies
            for name in self.names
        )


def account_in(name: str, spelled_out: SpelledOut, organizations: Iterable[str] = ()) -> str | None:
    """The account `name` gives, as the page writes it, or None when it gives no account. `organizations` are
    the names typed data gives to organizations, exactly as written."""
    stated = _POSTED_BY.sub("", name)
    if _is_a_role(stated):
        return stated
    if not _is_a_login(stated) or stated in organizations or spelled_out.holds(stated):
        return None
    return stated


def _is_a_role(name: str) -> bool:
    words = re.findall(r"[^\W_]+", folded(name))
    if len(words) == 1:
        return words[0] in _WORDS
    if len(words) != 2 or words[1] not in _WORDS:
        return False
    return words[0] in _BEFORE_A_WORD or (words[0] == "guest" and words[1] in _AFTER_GUEST)


def _is_a_login(name: str) -> bool:
    return len(name.split()) == 1 and name == name.lower() and name != name.upper()


def bare_body(name: str) -> str:
    """A body's name as it is compared: its letters and digits, a leading "the" aside."""
    return letters(re.sub(r"^\s*the\s+", "", name, flags=re.IGNORECASE))


def opening_name(text: str, login: str) -> str | None:
    """The words that open `text` with the same letters as `login`, or None: "Mara Quell" for "Mara Quell, a
    hydrologist, writes on silt" and "mara-quell"."""
    words = text.split()
    openings = (" ".join(words[:count]).rstrip(",.:;") for count in range(2, _LONGEST_NAME + 1))
    return next((opening for opening in openings if letters(opening) == letters(login)), None)
