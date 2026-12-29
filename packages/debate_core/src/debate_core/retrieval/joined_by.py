"""A byline whose "By" has lost the space after it: "ByMara Quell" (v1-e09-t87).

Some pages set "By" in an element of its own, and their text then runs it together with the name. Such a
line is read as the same line with the space, by every rule that reads lines. Many words and names begin
with the same letters, so :class:`JoinedBy` puts the space in only when all of these hold (the PM's ruling
of 2026-12-28):

1. **The capital shows where "By" ends.** The next letter is a capital, and "By" is not itself in capitals
   with it. "Bylaws", "Byron", "Bypass" and "ByteDance" go on in small letters, and are words of their own.
2. **What follows reads as a person's full name**, up to a comma, "and", a bar or a day. A capital alone
   proves nothing: "ByHeart" and "ByDance Ltd" name nobody.
3. **None of its words is an ordinary one**: a business's (:data:`_A_BUSINESS`), or one the page also writes
   in small letters. "ByDesign Studio" and "ByWard Market" name nobody.
4. **The page does not use the joined word as a word**: in its site's name, in its running text, or before
   another word than here ("in the ByWard").

**A line that can be read both ways is no byline**, and :meth:`JoinedBy.other_reading` gives the line it may
be: one in capitals, "BYMARA QUELL", which may be a person called Byron as well, and one that is stopped
because of what else the page says. Nobody is credited by it, and a different name in the metadata is not
verified beside it.

What is left is a firm or a place in this shape that the page names once, with no word the third rule knows.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from typing import Final

from debate_core.retrieval.person_names import reads_as_a_person
from debate_core.retrieval.stated_dates import WHOLE_DAY

__all__ = ["A_DAY_AFTER_A_NAME", "JoinedBy"]

_LINE_CHARS: Final = 300
_PARTICLE_CHARS: Final = 3
_TEXT_CHARS: Final = 150
"""A longer line is running text, where a word is written as it is spelled."""
_A_BUSINESS: Final = frozenset(
    (
        "studio",
        "studios",
        "design",
        "designs",
        "market",
        "markets",
        "labs",
        "motors",
        "auto",
        "foods",
        "brands",
    )
    + ("holdings", "partners", "solutions", "systems", "services", "technologies", "technology", "software")
    + ("digital", "global", "ventures", "properties", "pharma", "health", "energy", "records", "productions")
    + ("pictures", "entertainment", "consulting", "industries", "limited")
)
_JOINED: Final = re.compile(r"(?<![\w'’&.-])(?P<by>by)(?=(?P<word>[^\W\d_][\w.'’-]*))", re.IGNORECASE)
A_DAY_AFTER_A_NAME: Final = (
    rf"[\s,]+(?:on\s+)?(?:(?:mon|tues|wednes|thurs|fri|satur|sun)day,?\s+)?(?={WHOLE_DAY})"
)
"""What stands between a name and a whole day after it, "Mara Quell on May 4, 2026", in any case of
letters."""
_AFTER_A_NAME: Final = re.compile(rf"\s*[|·•/,;(&]|\s+[-–—]\s|\s+and\s|{A_DAY_AFTER_A_NAME}", re.IGNORECASE)


class JoinedBy:
    """Which joined words of one page hold "By" and a name. `lines` are the page's own, and `site_names` the
    names it states for its site."""

    def __init__(self, lines: Sequence[str], site_names: Sequence[str] = ()) -> None:
        self._lines = lines
        self._site_names = site_names

    def spaced(self, text: str) -> str:
        """`text` with a space after each "By" that a person's name is joined to."""
        return self._with_spaces(text, both_ways=False)

    def other_reading(self, text: str) -> str | None:
        """`text` with that space where it may be meant and may not; None when nothing is unclear."""
        read = self._with_spaces(text, both_ways=True)
        return read if read != self.spaced(text) else None

    def _with_spaces(self, text: str, *, both_ways: bool) -> str:
        if len(text) > _LINE_CHARS:
            return text
        pieces: list[str] = []
        end = 0
        for match in _JOINED.finditer(text):
            if self._is_before_a_name(text, match, both_ways=both_ways):
                pieces += (text[end : match.end()], " ")
                end = match.end()
        return "".join((*pieces, text[end:]))

    def _is_before_a_name(self, text: str, match: re.Match[str], *, both_ways: bool) -> bool:
        word, rest = match["word"], text[match.end() :]
        name = _AFTER_A_NAME.split(rest, maxsplit=1)[0].strip()
        words = {one.strip(".,'’()").lower() for one in name.split()}
        if not word[0].isupper() or not reads_as_a_person(name) or words & _A_BUSINESS:
            return False
        in_capitals = match["by"][1].isupper() and not word[1:2].islower()
        if in_capitals and len(word.strip(".")) < 2:
            return False
        return both_ways or not (
            in_capitals or self._writes_small(words) or self._is_a_word(match["by"] + word, rest[len(word) :])
        )

    def _writes_small(self, words: set[str]) -> bool:
        """Whether the page also writes one of `words` in small letters, as it writes no surname. Particles
        of a name ("de la") say nothing."""
        return any(
            re.search(rf"(?<![\w'’-]){re.escape(word)}(?![\w'’-])", line)
            for word in words
            if len(word) > _PARTICLE_CHARS
            for line in self._lines
        )

    def _is_a_word(self, joined: str, after: str) -> bool:
        """Whether the page uses `joined`, which `after` follows here, as a word of its own."""
        alone = re.compile(rf"(?<!\w){re.escape(joined)}(?!\w)")
        if any(alone.search(name) for name in self._site_names):
            return True
        following = after.split()[:1]
        return any(
            len(line) > _TEXT_CHARS or line[found.end() :].split()[:1] != following
            for line in self._lines
            for found in alone.finditer(line)
        )
