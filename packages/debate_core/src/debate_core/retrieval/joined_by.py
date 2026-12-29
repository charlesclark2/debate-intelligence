"""A byline that has lost a space, after "By" or after the name (v1-e09-t87, v1-e09-t91).

Some pages set "By", the name, and what follows it in elements of their own, and their text then runs them
together: "ByMara Quell", "By Mara QuellMay 3, 2026". Such a line is read as the same line with the space, by
every rule that reads lines. A capital inside a word proves nothing by itself, so :class:`JoinedBy` puts a
space in only as follows (the PM's rulings of 2026-12-28).

**After "By",** when all of these hold. Many words and names begin with the same letters.

1. **The capital shows where "By" ends.** The next letter is a capital, and "By" is not itself in capitals
   with it. "Bylaws", "Byron", "Bypass" and "ByteDance" go on in small letters, and are words of their own.
2. **What follows reads as a person's full name**, up to a comma, "and", a bar or a day. A capital alone
   proves nothing: "ByHeart" and "ByDance Ltd" name nobody.
3. **None of its words is an ordinary one**: a business's (:data:`_A_BUSINESS`), or one the page also writes
   in small letters. "ByDesign Studio" and "ByWard Market" name nobody.
4. **The page does not use the joined word as a word**: in its site's name, in its running text, or before
   another word than here ("in the ByWard").

**After the name,** when what stands before the place is a person's full name and what stands after it is
known: a whole day, a weekday, a label of a day ("Published", "Updated"), a role, a reading time, or the
site's own name. The space comes with a bar, "By Mara Quell | Staff Writer", as sites print it themselves: a
space alone would not say where the name ends.

* **A name's own beginning ends no name** (:data:`_BEGINNINGS`): "McQuell", "DeQuell" and "LaPike" are whole,
  and so is "McDean", though a dean is a role. That rule, and not the capital, tells "McQuell" from
  "QuellHarbor". "Dana DeMay 3, 2026" and "Dana DePublished" can be read both ways, since
  no surname ends so.
* In capitals nothing shows the place but the next words. A whole day, a weekday and "PUBLISHED" or "UPDATED"
  end no surname, so they are read; a role or the site's name is not.

**A line that can be read both ways names nobody**, and :meth:`JoinedBy.other_reading` gives the line it may
be. Nobody is credited by it, a day on it is not read, and a different name in the metadata is not verified
beside it. It is one of these:

* "By" in capitals, "BYMARA QUELL", which may be a person called Byron as well, or a "By" that is stopped
  because of what else the page says.
* A full name with a capital or a digit inside its last word and then something unknown: "Mara QuellHarbor",
  "Mara Quell5/3/2026". One or two digits before a comma, "and" or the line's end are a footnote's mark.

**Its limits.** A firm or a place in the shape of "ByMara Quell" that the page names once, with no word the
third rule knows, is read as a person. So is a name in capitals that runs into an unknown word ("MARA
QUELLHARBOR"), or that goes on in small letters ("Mara Quellstaff"). A right name with a capital inside it,
whose beginning is on no list ("LouAnn"), is credited only when the page's metadata states it.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from typing import Final

from debate_core.retrieval.author_names import natural_order
from debate_core.retrieval.person_names import ROLE, reads_as_a_person
from debate_core.retrieval.stated_dates import WHOLE_DAY

__all__ = ["A_DAYS_LABEL", "A_DAY_AFTER_A_NAME", "A_NAMES_END", "JoinedBy"]

A_NAMES_END: Final = " | "
"""What is put between a name and the words it ran into."""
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
_A_WEEKDAY: Final = r"(?:mon|tues|wednes|thurs|fri|satur|sun)day"
A_DAY_AFTER_A_NAME: Final = rf"[\s,]+(?:on\s+)?(?:{_A_WEEKDAY},?\s+)?(?={WHOLE_DAY})"
"""What stands between a name and a whole day after it, "Mara Quell on May 4, 2026", in any case of
letters."""
_AFTER_A_NAME: Final = re.compile(rf"\s*[|·•/,;(&]|\s+[-–—]\s|\s+and\s|{A_DAY_AFTER_A_NAME}", re.IGNORECASE)

# What a name runs into ------------------------------------------------------------------------------------

_A_LINE_WITH_NAMES: Final = re.compile(
    r"(?<![\w'’&.-])(?:by\b[\s:—–-]*(?=[^\W_])|authors?(?:\(s\))?\s*:\s*)", re.IGNORECASE
)
_NAMES_ALONE: Final = re.compile(r"\W*(?:(?:written\s+)?by|authors?(?:\(s\))?)\W*", re.IGNORECASE)
"""A line that says no more than that the next one names the authors."""
_GOES_ON: Final = re.compile(r"(?:,|\band|&)\s*$", re.IGNORECASE)
_GOES_ON_WITH: Final = re.compile(r"\s*(?:,|&|and\b)", re.IGNORECASE)
_AFTER_THE_NAMES: Final = re.compile(rf"\s*[|·•/(]|\s+[-–—]\s|{A_DAY_AFTER_A_NAME}", re.IGNORECASE)
_BETWEEN_NAMES: Final = re.compile(r"\s*(?:,\s*and\b|,|;|\band\b|&)\s*", re.IGNORECASE)
_MARKS: Final = "*†‡§¶)\u00b9\u00b2\u00b3"
_LETTERS_AFTER_A_NAME: Final = re.compile(
    r"(?:jr|sr|ii|iii|iv|ph\.?d|m\.?d|j\.?d|esq|m\.?a|m\.?s|m\.?sc|m\.?p\.?h|r\.?n)\.?", re.IGNORECASE
)
_BEGINNINGS: Final = frozenset(
    ("mc", "mac", "fitz", "o", "d", "de", "del", "della", "di", "da", "do", "dos", "du", "des", "la", "le")
    + ("las", "les", "los", "lo", "van", "von", "vander", "vanden", "der", "den", "ter", "ten", "ver", "el")
    + ("al", "abu", "abd", "ben", "bin", "ibn", "st", "san", "jo")
)
"""How names with a capital inside them begin. None of them is where a name ends."""
_THE_LAST_PART: Final = re.compile(r"(?:[^\W\d_a-z][a-z]*|[^\W\d_]+)$")
_WORD_ENDS: Final = r"(?-i:(?![a-zà-ÿ]))"
_A_DAY: Final = re.compile(
    rf"(?:on\s+)?(?:(?:{_A_WEEKDAY}|mon|tues?|wed|thu(?:rs)?|fri|sat|sun)\.?,?\s+)?"
    rf"(?:{WHOLE_DAY}|(?:19|20)\d\d/\d{{1,2}}/\d{{1,2}})(?!\d)",
    re.IGNORECASE,
)
A_DAYS_LABEL: Final = (
    r"(?:(?:first|last|originally|date|publication|release)\s+)?"
    r"(?:published|posted|released|updated?|modified|revised|corrected|date)"
)
"""A label of a day of the page's own, whether of its publication or of a change, in any case of letters."""
_A_ROLE_OF_ITS_OWN: Final = (
    r"(?:writer|reporter|editor|professor|correspondent|columnist|journalist|contributor|analyst|economist|"
    r"lecturer|researcher|producer|blogger|(?:co-?)?founder)s?"
)
_BEFORE_A_ROLE: Final = (
    r"(?:staff|senior|junior|associate|assistant|adjunct|visiting|emeritus|research|chief|lead|deputy|vice|"
    r"managing|executive|contributing|guest|special|national|foreign|international|political|legal|policy|"
    r"news|opinion|business|science|technology|health|climate|energy|environment|investigative|freelance|"
    r"general|principal|distinguished|(?-i:[A-Z]{2,5}))"
)
_A_ROLE: Final = re.compile(
    rf"(?:{_A_ROLE_OF_ITS_OWN}{_WORD_ENDS}|(?:{_BEFORE_A_ROLE}[\s-]+){{1,4}}{ROLE}{_WORD_ENDS}|"
    rf"{ROLE}\s+(?:of|at|for)\b)",
    re.IGNORECASE,
)
"""A role by itself, such as "Reporter", or with words that go with one: "Staff Writer", "Dean of Science".
"Dean" or "Judge" alone may be the rest of a surname."""
_A_READING_TIME: Final = re.compile(
    rf"(?:reading\s+time\W*)?\d+[\s-]*min(?:ute)?s?{_WORD_ENDS}", re.IGNORECASE
)
_A_FOOTNOTE: Final = re.compile(r"\d{1,2}\s*(?:,|;|&|and\b|$)", re.IGNORECASE)
_A_DAYS_WORDS: Final = re.compile(rf"(?:{_A_WEEKDAY}|{A_DAYS_LABEL}){_WORD_ENDS}", re.IGNORECASE)
_KNOWN: Final = (_A_DAY, _A_DAYS_WORDS, _A_ROLE, _A_READING_TIME)
_NO_SURNAMES_REST: Final = (
    _A_DAY,
    _A_DAYS_WORDS,
    re.compile(rf"{_A_ROLE_OF_ITS_OWN}{_WORD_ENDS}", re.IGNORECASE),
)
"""What no surname ends with, so that "Dana DePublished" may be Dana De's line."""
_AFTER_CAPITALS: Final = re.compile(
    rf"(?:(?:{_A_WEEKDAY},?\s+)?{WHOLE_DAY}|{_A_WEEKDAY}\b|"
    r"(?:published|posted|updated|modified|revised)\b)",
    re.IGNORECASE,
)
"""What ends a name in capitals though nothing but its own letters shows it."""


class JoinedBy:
    """Where the bylines of one page have lost a space. `lines` are the page's own, and `site_names` the
    names it states for its site."""

    def __init__(self, lines: Sequence[str], site_names: Sequence[str] = ()) -> None:
        self._lines = lines
        self._site_names = site_names
        names = "|".join(re.escape(" ".join(name.split())) for name in site_names if name.strip())
        self._the_site = re.compile(rf"(?:the\s+)?(?:{names})(?!\w)", re.IGNORECASE) if names else None

    def spaced(self, text: str, *, a_byline: bool = False) -> str:
        """`text` with a space after each "By" that a person's name is joined to, and :data:`A_NAMES_END`
        after a name that runs into known words. `a_byline` says that it is one, though it has no "By"."""
        return self._read(text, a_byline=a_byline, both_ways=False)

    def other_reading(self, text: str, *, a_byline: bool = False) -> str | None:
        """What `text` may say as well; None when nothing is unclear."""
        read = self._read(text, a_byline=a_byline, both_ways=True)
        return read if read != self.spaced(text, a_byline=a_byline) else None

    def up_to_the_unknown(self, text: str) -> str | None:
        """`text`, a byline with or without "By", up to where its names may run into something unknown; None
        when they do not."""
        if len(text) > _LINE_CHARS:
            return None
        said = self._with_spaces_after_by(text, both_ways=False)
        opening = _A_LINE_WITH_NAMES.search(said)
        start = 0 if opening is None else opening.end()
        _, place = self._ends(said[start:])
        return None if place is None else said[: start + place]

    def go_on(self) -> list[bool]:
        """Whether each of the page's lines goes on with the names of a byline that began above it."""
        found: list[bool] = []
        above, in_a_byline = "", False
        for line in self._lines:
            listed = _GOES_ON.search(above) is not None or _GOES_ON_WITH.match(line) is not None
            goes_on = _NAMES_ALONE.fullmatch(above) is not None or (in_a_byline and listed)
            found.append(goes_on)
            above, in_a_byline = line, goes_on or _A_LINE_WITH_NAMES.search(line) is not None
        return found

    def _read(self, text: str, *, a_byline: bool, both_ways: bool) -> str:
        if len(text) > _LINE_CHARS:
            return text
        return self._names_apart(
            self._with_spaces_after_by(text, both_ways=both_ways), a_byline=a_byline, both_ways=both_ways
        )

    # After "By" -------------------------------------------------------------------------------------------

    def _with_spaces_after_by(self, text: str, *, both_ways: bool) -> str:
        pieces: list[str] = []
        end = 0
        for match in _JOINED.finditer(text):
            if self._is_before_a_name(text, match, both_ways=both_ways):
                pieces += (text[end : match.end()], " ")
                end = match.end()
        return "".join((*pieces, text[end:]))

    def _is_before_a_name(self, text: str, match: re.Match[str], *, both_ways: bool) -> bool:
        word, rest = match["word"], text[match.end() :]
        name = _AFTER_A_NAME.split(self._ended(rest, both_ways=False), maxsplit=1)[0].strip(f" {_MARKS}")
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

    # After the name ---------------------------------------------------------------------------------------

    def _names_apart(self, text: str, *, a_byline: bool, both_ways: bool) -> str:
        opening = _A_LINE_WITH_NAMES.search(text)
        if opening is None and not a_byline:
            return text
        start = 0 if opening is None else opening.end()
        return text[:start] + self._ended(text[start:], both_ways=both_ways)

    def _ended(self, rest: str, *, both_ways: bool) -> str:
        """`rest`, which begins with a byline's names, with the end of the last one set off."""
        end, unknown = self._ends(rest)
        text = rest if end is None else rest[:end] + A_NAMES_END + rest[end:]
        if not both_ways or unknown is None:
            return text
        following = _BETWEEN_NAMES.search(rest, unknown, end or len(_the_names(rest)))
        a_day = _A_DAY.match(rest, unknown) or _A_DAYS_WORDS.match(rest, unknown)
        if following is not None and a_day is None:
            return rest[:unknown] + text[following.start() :]
        return rest[:unknown] + A_NAMES_END + rest[unknown:]

    def _ends(self, rest: str) -> tuple[int | None, int | None]:
        """Where the names that `rest` begins with run into words that are known, and where, before that,
        they may run into something that is not."""
        names = _the_names(rest)
        if self._the_site is not None and self._the_site.fullmatch(names.strip()) is not None:
            return None, None
        places = list(_places_inside_words(rest, len(names)))
        end = next((place for place in places if self._ends_a_name(rest, place)), None)
        limit = end or len(names)
        unknown = (place for place in places if place < limit and self._may_end_a_name(rest, place, limit))
        return end, next(unknown, None)

    def _ends_a_name(self, rest: str, place: int) -> bool:
        """Whether a name ends at `place`, because what stands after it is known."""
        first = _BETWEEN_NAMES.split(rest[:place], maxsplit=1)[0]
        if not reads_as_a_person(natural_order(first.rstrip(_MARKS))):
            return False
        if rest[place].isdigit():
            return any(form.match(rest, place) for form in (_A_DAY, _A_READING_TIME))
        if _is_a_beginning(rest[:place]):
            return False
        if _is_in_capitals(rest, place):
            return _AFTER_CAPITALS.match(rest, place) is not None
        return self._is_known(rest, place)

    def _is_known(self, rest: str, place: int) -> bool:
        """Whether one of the things that follow a name begins at `place`."""
        return any(form.match(rest, place) for form in _KNOWN) or (
            self._the_site is not None and self._the_site.match(rest, place) is not None
        )

    def _may_end_a_name(self, rest: str, place: int, limit: int) -> bool:
        """Whether a name may end at `place`, before something unknown."""
        name = _BETWEEN_NAMES.split(rest[:place])[-1]
        if _LETTERS_AFTER_A_NAME.fullmatch(name) or not reads_as_a_person(natural_order(name)):
            return False
        if rest[place].isdigit():
            return _A_FOOTNOTE.match(rest, place) is None
        if _is_in_capitals(rest, place):
            return self._is_known(rest, place)
        if not rest[place - 1].isalpha() or not rest[place + 1 : place + 2].isalpha():
            return False
        if not _is_a_beginning(rest[:place]) or any(form.match(rest, place) for form in _NO_SURNAMES_REST):
            return True
        following = _BETWEEN_NAMES.search(rest, place, limit)
        whole = name + rest[place : limit if following is None else following.start()]
        return self._is_known(rest, place) and not reads_as_a_person(whole)


def _the_names(rest: str) -> str:
    return _AFTER_THE_NAMES.split(rest, maxsplit=1)[0]


def _places_inside_words(rest: str, limit: int) -> Iterator[int]:
    """Where a word of `rest` may be two run together: before a capital or a digit that no space precedes,
    and between any two capitals."""
    for place in range(1, min(limit + 1, len(rest))):
        before, after = rest[place - 1], rest[place]
        if after.isdigit():
            if before.isalpha() or before in f".{_MARKS}":
                yield place
        elif after.isupper() and (before.isalpha() or before in f".{_MARKS}"):
            yield place


def _is_in_capitals(rest: str, place: int) -> bool:
    """Whether capitals stand on both sides of `place`, so that nothing shows a word's beginning there. In
    "QUELLMay" the small letter after the capital does."""
    return rest[place - 1].isupper() and not (
        rest[place + 1 : place + 2].islower() and rest[place - 2 : place].isupper()
    )


def _is_a_beginning(name: str) -> bool:
    """Whether the capital after `name` stands behind a name's own beginning, "Mc" or "De"."""
    part = _THE_LAST_PART.search(name)
    return part is not None and part[0].casefold() in _BEGINNINGS
