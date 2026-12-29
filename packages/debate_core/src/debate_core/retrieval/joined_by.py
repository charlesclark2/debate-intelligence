"""Where a byline's "By" ends, and where its names do (v1-e09-t87, v1-e09-t91, v1-e09-t92,
v1-e09-t94).

Pages print more on a byline than its names: "By Mara Quell Staff Writer", "By Mara Quell Monday". Some set
each part in an element of its own, and their text then runs them together: "ByMara Quell", "By Mara QuellMay
3, 2026". :class:`JoinedBy` reads each such line as one with the space, and with a bar where the names end,
"By Mara Quell | Staff Writer", as sites print it themselves. Every rule that reads lines goes by that one,
and so does an element marked as the author's (the PM's rulings of 2026-12-27 and 2026-12-28).

**After "By",** a missing space is put in when all of these hold. Many words and names begin with the same
letters.

1. **The capital shows where "By" ends.** The next letter is a capital, and "By" is not itself in capitals
   with it. "Bylaws", "Byron", "Bypass" and "ByteDance" go on in small letters, and are words of their own.
2. **What follows reads as a person's full name**, up to a comma, "and", a bar or a day. A capital alone
   proves nothing: "ByHeart" and "ByDance Ltd" name nobody.
3. **None of its words is an ordinary one**: a business's (:data:`_A_BUSINESS`), or one the page also writes
   in small letters. "ByDesign Studio" and "ByWard Market" name nobody.
4. **The page does not use the joined word as a word**: in its site's name, in its running text, or before
   another word than here ("in the ByWard").

**The names end** where a person's full name stands before the place and something known after it: a whole
day, a weekday, a label of a day ("Published", "Updated"), a role, a reading time, or the site's own name.
There is one rule and one set of lists, whether the page left a space there or not.

* **After a space, a third word is the name's own unless it is known.** Monday is on a list and Quell is on
  none, so "Mara Quell Monday" ends after Quell, and "Mara Lee Quell" is whole. "Mara Dean" and "Mara Judge"
  are whole too: no full name stands before the role.
* **Roles between writers are left out**: "Mara Quell Staff Writer and Tobin Asher Contributor" names both.
* **Without a space, a name's own beginning ends no name** (:data:`_BEGINNINGS`): "McQuell", "DeQuell" and
  "LaPike" are whole, and so is "McDean", though a dean is a role. That rule, and not the capital, tells
  "McQuell" from "QuellHarbor". "Dana DeMay 3, 2026" and "Dana DePublished" can be read both ways, since no
  surname ends so.
* In capitals with no space nothing shows the place but the next words. A whole day, a weekday and "PUBLISHED"
  or "UPDATED" end no surname, so they are read; a role or the site's name is not.

**Before the names** (the PM's rulings of 2026-12-27, `v1-e09-t94`):

* **A known role before a full name comes off**, in a line and in a mark, by the same words that end a name:
  "Staff Writer Mara Quell", "Mara Quell and Editor Tobin Asher". So does what the role is about, or whose it
  is, when that is listed: "Hong Kong Correspondent Mara Quell", "Harbor News Reporter Mara Quell".
* **A place or a subject before a role is nobody** (:func:`names_it_may_give`): "Hong Kong Correspondent",
  "Mara Quell, Port City Reporters". The list is :mod:`~debate_core.retrieval.person_names`' own.
* **An office before a name can be read two ways, and credits nobody**: "Editor Dean Quell" may be Dean Quell
  or an editor called Dean, "District Judge Mara Quell" a judge or a name of four words. "Judge Mara Quell"
  and "Ambassador Mara Quell" are credited whole, as "Dr. Mara Quell" is, since both readings are one person.
* **A name ends at its footnote's mark**, also where the next word touches it: "Mara Quell*Affiliation". When
  a full name touches the mark, "Mara Quell*Tobin Asher", nothing shows which it is.

**A line that can be read more than one way names nobody**, and :meth:`JoinedBy.other_readings` gives the
ways. Nobody is credited by it, and a different name in the metadata is not verified beside it. When two words
may have run together (:meth:`JoinedBy.runs_on`), a day on it is not read either. It is one of these:

* "By" in capitals, "BYMARA QUELL", which may be a person called Byron as well, or a "By" that is stopped
  because of what else the page says.
* A full name with a capital or a digit inside its last word and then something unknown: "Mara QuellHarbor",
  "Mara Quell5/3/2026". One or two digits before a comma, "and" or the line's end are a footnote's mark.
* A full name and then something unknown, in what reads whole as no name: "Mara Quell in Port City", "Mara
  Quell Harbor Institute", "Mara Quell (Harbor Times)", "Mara Quell @maraquell".
* A third word before known ones: "Mara Lee Quell Staff Writer" and "Mara Quell Metro Reporter" are shaped
  alike. So is one that is a surname and on a list: "Mara Lee Dean", or a site's name of one word.
* A role and then another name with no "and" between: "Staff Writer with Tobin Asher".

**Its limits.** A firm or a place in the shape of "ByMara Quell" that the page names once, with no word the
third rule knows, is read as a person. So is a name in capitals that runs into an unknown word ("MARA
QUELLHARBOR"), one that goes on in small letters ("Mara Quellstaff"), and one with an unknown third word that
looks like a surname ("Mara Quell Expires"). A number after a name counts as a footnote's mark, and a line
that ends as a desk's name does ("By Port Marsh Newsroom") as a desk's. A right name with a capital inside it,
whose beginning is on no list ("LouAnn"), is credited only when the page's metadata states it.

**A place that is on no list still goes wrong.** "By Harbor Silt Correspondent" has the shape of "By Mara
Quell Contributor", so with no name in the metadata it is credited to Harbor Silt, and verified. With another
name there, that name is kept, unverified, also when a link holds the place and the role
(:mod:`~debate_core.application.credited_authors`). Before a role for more than one, "By Mara Quell, Harbor
Silt Reporters", it is a second writer, verified too.

**So does an outlet that is on no list** and is shaped like a name, "Mara Quell, Silt Tides", in a line and in
a mark: it is a second writer, verified unless the metadata names Mara Quell alone. Then both are unverified.
A listed one comes off, "Mara Quell, Boston Globe" (:func:`names_a_body`), but after an "and" in a line it
leaves the line with nobody. One that stands before the name, "Boston Globe, Mara Quell", stays in a mark.

What a footnote's mark runs into ends at the next comma, and an unmarked name after it is taken for a place.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from typing import Final

from debate_core.retrieval.author_names import natural_order
from debate_core.retrieval.person_names import (
    ROLE,
    names_a_beat,
    names_a_body,
    names_a_desk,
    reads_as_a_person,
    reads_as_a_writer,
    states_an_office,
)
from debate_core.retrieval.stated_dates import A_TIME, WHOLE_DAY

__all__ = [
    "A_DAYS_LABEL",
    "A_DAY_AFTER_A_NAME",
    "A_DAY_BEFORE_BY",
    "A_NAMES_END",
    "A_ROLE_AFTER_A_NAME",
    "JoinedBy",
    "names_it_may_give",
    "up_to_its_footnote",
    "words_before_a_role",
]

A_NAMES_END: Final = " | "
"""What is put between a name and the words that follow it."""
_LINE_CHARS: Final = 300
_PARTICLE_CHARS: Final = 3
_WRITERS_READ: Final = 50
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
_AFTER_A_ROLE: Final = re.compile(r"\)?\s*(?:,\s*)?(?:\band\b|&)\s*", re.IGNORECASE)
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
_WHOLE_SURNAMES_TOO: Final = frozenset(("Le", "La", "Do", "Du", "Lo"))
"""Those that are a whole surname as often: "Linh Le Metro Reporter", "Ana La Cruz Reporter"."""
_THE_LAST_PART: Final = re.compile(r"(?:[^\W\d_a-z][a-z]*|[^\W\d_]+)$")
_WORD_ENDS: Final = r"(?-i:(?![a-zà-ÿ])(?!(?<=[A-Z]{2})[A-Z]))"
"""Where a word ends, or runs into the next: "Reporter", "ReporterMay", and not the start of "EDITORIAL"."""
_THE_DAY: Final = (
    rf"(?:on\s+)?(?:(?:{_A_WEEKDAY}|mon|tues?|wed|thu(?:rs)?|fri|sat|sun)\.?,?\s+)?"
    rf"(?:{WHOLE_DAY}|(?:19|20)\d\d/\d{{1,2}}/\d{{1,2}})(?!\d)"
)
_A_DAY: Final = re.compile(_THE_DAY, re.IGNORECASE)
_OF_PUBLICATION: Final = r"published|posted|released|date"
A_DAYS_LABEL: Final = (
    r"(?:(?:first|last|originally|date|publication|release)\s+)?"
    rf"(?:{_OF_PUBLICATION}|updated?|modified|revised|corrected)"
)
"""A label of a day of the page's own, whether of its publication or of a change, in any case of letters."""
A_DAY_BEFORE_BY: Final = (
    rf"(?:(?:(?:{_OF_PUBLICATION})(?:\s+(?:online|on))*\s*:?\s*)?{_THE_DAY}{A_TIME}[\s|·•,–—-]*|"
    rf"{A_DAYS_LABEL}(?:\s+on)?\s*:?\s*{_THE_DAY}{A_TIME}\s*[|·•–—-]\s*)"
)
"""The day that may stand before a byline's "By": "May 3, 2026 | By Mara Quell". After a label of a change
only with a bar, since "Updated May 9, 2026 by Mara Quell" may say who changed it."""
_ITS_DAY: Final = re.compile(rf"\W*{A_DAY_BEFORE_BY}(?=by)", re.IGNORECASE)
_A_ROLE_OF_ITS_OWN: Final = (
    r"(?:writer|reporter|editor|professor|correspondent|columnist|journalist|contributor|analyst|economist|"
    r"lecturer|researcher|producer|blogger|(?:co-?)?founder)s?"
)
_BEFORE_A_ROLE: Final = (
    r"(?:staff|senior|junior|associate|assistant|adjunct|visiting|emeritus|research|chief|lead|deputy|vice|"
    r"managing|executive|contributing|guest|special|national|foreign|international|political|legal|policy|"
    r"news|opinion|business|science|technology|health|climate|energy|environment|investigative|freelance|"
    r"general|principal|distinguished)"
)
_LETTERS_BEFORE_A_ROLE: Final = r"(?-i:[A-Z]{2,5})"
"""As in "AI Reporter". In a line in capitals they may be the surname."""


def _a_role(before: str) -> str:
    return (
        rf"(?:{_A_ROLE_OF_ITS_OWN}{_WORD_ENDS}|(?:{before}[\s-]+){{1,4}}{ROLE}{_WORD_ENDS}|"
        rf"{ROLE}\s+(?:of|at|for)\b)"
    )


_A_ROLE_IN_CAPITALS: Final = re.compile(_a_role(_BEFORE_A_ROLE), re.IGNORECASE)
_A_ROLE: Final = re.compile(_a_role(f"(?:{_BEFORE_A_ROLE}|{_LETTERS_BEFORE_A_ROLE})"), re.IGNORECASE)
"""A role by itself, such as "Reporter", or with words that go with one: "Staff Writer", "Dean of Science".
"Dean" or "Judge" alone may be the rest of a surname."""
_A_ROLE_WHOLE: Final = (
    rf"(?:{_A_ROLE_OF_ITS_OWN}{_WORD_ENDS}|(?:{_BEFORE_A_ROLE}[\s-]+){{1,4}}{ROLE}{_WORD_ENDS})"
    r"(?:\s+emerit(?:us|a|i)\b|[\s-]+in[\s-]+chief\b|[\s-]+at[\s-]+large\b)?"
)
_ROLES_BEFORE_A_NAME: Final = re.compile(
    rf"{_A_ROLE_WHOLE}(?:\s+(?:and|&)\s+{_A_ROLE_WHOLE})*\s*:?\s*", re.IGNORECASE
)
"""A role that a name may follow, "Staff Writer Mara Quell". Never one that goes on, "Professor of Law"."""
_WHOSE_WORDS: Final = re.compile(r"(?:[^\W\d_][\w.'’-]*\s+){1,4}")
"""What may stand before such a role: what it is about, or whose it is."""
_BEGINS_A_ROLE: Final = re.compile(rf"{_BEFORE_A_ROLE}\s", re.IGNORECASE)
"""How a role begins, and no name: "Senior Harbor Correspondent"."""
_TWO_WORDS: Final = re.compile(r"[^\W\d_][\w.'’-]*\s+[^\W\d_][\w.'’-]*")
_AN_OFFICE: Final = re.compile(ROLE, re.IGNORECASE)
_GOES_ON_AFTER_A_ROLE: Final = ("of", "at", "for")
_AND_BETWEEN: Final = re.compile(r"\s*(?:,\s*)?(?:\band\b|&)\s*", re.IGNORECASE)
_ANOTHER_WRITER: Final = re.compile(r"\)?\s*(?:,\s*)?(?:\b(?:and|with)\b|&)\s*", re.IGNORECASE)
_STARS: Final = "*†‡§¶\u00b9\u00b2\u00b3"
_A_STARRED_NAME: Final = re.compile(
    rf"(?P<name>[^{_STARS}]*[^\W\d_]\.?)\s*(?P<star>[{_STARS}]+)\s*(?P<note>.*)"
)
"""A name with a footnote's mark, and the words that run into the mark: "Mara Quell*Affiliation"."""
A_ROLE_AFTER_A_NAME: Final = re.compile(rf"\s*\|\s*\(?{_A_ROLE.pattern}\)?\s*\|?", re.IGNORECASE)
"""One that a bar sets off from the names before it, with the bar behind it too."""
_A_READING_TIME: Final = re.compile(
    rf"(?:reading\s+time\W*)?\d+[\s-]*min(?:ute)?s?{_WORD_ENDS}", re.IGNORECASE
)
_A_FOOTNOTE: Final = re.compile(r"\d{1,2}\s*(?:,|;|&|and\b|$)", re.IGNORECASE)
_A_DAYS_WORDS: Final = re.compile(rf"(?:{_A_WEEKDAY}|{A_DAYS_LABEL}){_WORD_ENDS}", re.IGNORECASE)
_DATE_ALONE: Final = re.compile(r"date\W*$", re.IGNORECASE)
"""The one label that is a surname as well."""
_FOR_MORE_THAN_ONE: Final = re.compile(r"(?:(?!\bof\b)[^|,;])*s\b", re.IGNORECASE)
_AND: Final = re.compile(r"\band\b|&", re.IGNORECASE)
_BEFORE_A_DAY: Final = re.compile(A_DAY_AFTER_A_NAME, re.IGNORECASE)
_SIGNS: Final = '@"“‘'
"""What may begin a word besides a letter: "@maraquell"."""
_IN_BRACKETS: Final = re.compile(r"\s*\([^)]*\)?")
_GOES_ON_TO_ANOTHER: Final = re.compile(r"(?:^\W*|\b(?:and|with|by)\s+|&\s*)(?=[^\W\d_])", re.IGNORECASE)
"""Where, after a role, another writer may be named: "Staff Writer with Tobin Asher"."""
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
        between a byline's names and the known words after them. `a_byline` says that it is one, though it has
        no "By"."""
        return self._read(text, a_byline=a_byline, both_ways=False)[0]

    def other_readings(self, text: str, *, a_byline: bool = False) -> tuple[str, ...]:
        """What `text` may say as well; nothing when nothing is unclear."""
        said = self._read(text, a_byline=a_byline, both_ways=True)
        return said if said != (self.spaced(text, a_byline=a_byline),) else ()

    def runs_on(self, text: str, *, a_byline: bool = False) -> bool:
        """Whether two words of `text`, a line with :meth:`other_readings`, may have run together, so that it
        may hide any other: a label of a day too."""
        spaced = self._with_spaces_after_by(text, both_ways=False)
        if self._with_spaces_after_by(text, both_ways=True) != spaced:
            return True
        start = self._names_begin(spaced, a_byline=a_byline)
        if start is None:
            return False
        names = self._names_first(spaced[start:])
        return any(not _is_after_a_space(names, place) for place in self._ends(names)[1])

    def names_alone(self, text: str) -> str:
        """`text`, an element marked as an author's, up to the known words after its names; nothing when they
        may go on into something unknown. What follows a comma is no part of a name."""
        if self.may_be_marked(text) or self.may_name(text):
            return ""
        its_day = _ITS_DAY.match(text)
        text = text if its_day is None else text[its_day.end() :]
        spaced = self.spaced(text, a_byline=True)
        if spaced.count(A_NAMES_END) > text.count(A_NAMES_END):
            return spaced.partition(A_NAMES_END)[0]
        return _BEFORE_A_DAY.split(spaced, maxsplit=1)[0]

    def may_be_marked(self, text: str) -> tuple[str, ...]:
        """The readings of `text`, an element marked as an author's, when nothing shows which is meant."""
        if _are_names_with_letters(text):
            return ()
        its_day = _ITS_DAY.match(text)
        text = text if its_day is None else text[its_day.end() :]
        readings = self.other_readings(text, a_byline=True)
        if readings and not self.runs_on(text, a_byline=True):
            first, _, others = text.partition(",")
            alone = self.spaced(first, a_byline=True) == first and not _begins_with_a_name(others.lstrip())
            readings = () if alone and not self.other_readings(first, a_byline=True) else readings
        if not readings:
            return ()
        start = self._names_begin(text, a_byline=True) or 0
        names = self._names_first(text[start:])
        unknown = self._ends(names)[1]
        first_alone = (names[: unknown[0]].rstrip(),) if unknown else ()
        return (*first_alone, *readings, self.spaced(text, a_byline=True))

    def may_name(self, text: str) -> tuple[tuple[str, ...], ...]:
        """The people that `text`, an element marked as an author's, may name in each way to read it, when the
        words before a role or a name leave that open (:func:`names_it_may_give`)."""
        if len(text) > _LINE_CHARS:
            return ()
        its_day = _ITS_DAY.match(text)
        text = text if its_day is None else text[its_day.end() :]
        spaced = self._with_spaces_after_by(text, both_ways=False)
        return names_it_may_give(self._names_first(spaced[self._names_begin(spaced, a_byline=True) or 0 :]))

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

    def _read(self, text: str, *, a_byline: bool, both_ways: bool) -> tuple[str, ...]:
        """`text` as it reads, or, `both_ways`, in each way it may be read."""
        if len(text) > _LINE_CHARS:
            return (text,)
        its_day = _ITS_DAY.match(text)
        if its_day is not None and text[its_day.end() - 1].isalnum():
            text = text[: its_day.end()] + A_NAMES_END + text[its_day.end() :]
        said = self._with_spaces_after_by(text, both_ways=both_ways)
        start = self._names_begin(said, a_byline=a_byline)
        if start is None:
            return (said,)
        names = self._names_first(said[start:])
        ways = self._each_way(names) if both_ways else (self._ended(names),)
        return tuple(dict.fromkeys(said[:start] + way for way in ways))

    @staticmethod
    def _names_begin(text: str, *, a_byline: bool) -> int | None:
        """Where the names of `text` begin; None when it is no byline."""
        opening = _A_LINE_WITH_NAMES.search(text)
        if opening is None or (a_byline and _begins_with_a_name(text[: opening.start()])):
            return 0 if a_byline else None
        return opening.end()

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
        name = _AFTER_A_NAME.split(self._ended(rest), maxsplit=1)[0].strip(f" {_MARKS}")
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

    # Before the name, and at a footnote's mark ------------------------------------------------------------

    def _names_first(self, rest: str) -> str:
        """`rest`, which begins with a byline's names, without the role before a name and without the words
        that run into a footnote's mark after one."""
        rest = self._without_footnotes(rest)
        place: int | None = 0
        while place is not None:
            name = self._after_a_role(rest, place)
            if name is not None and _begins_with_a_name(rest[name:]):
                rest = rest[:place] + rest[name:]
            following = _AND_BETWEEN.search(rest, max(place, 1), len(_the_names(rest)))
            place = None if following is None else following.end()
        return rest

    def _without_footnotes(self, rest: str) -> str:
        """`rest` with each name ended at its footnote's mark, and without what the mark runs into: "Mara
        Quell, Tobin Asher" for "Mara Quell*Affiliation, Tobin Asher†Institute". After such words only a name
        with a mark of its own counts, since any other may be where the first works. Known words stay, and so
        do words that may be another name."""
        listed = _the_names(rest)
        names: list[str] = []
        noted = False
        for piece in _BETWEEN_NAMES.split(listed):
            one = _A_STARRED_NAME.fullmatch(piece)
            a_name = one is not None and _is_a_full_name(one["name"])
            if one is None or not a_name or not one["note"]:
                names += [] if noted and not a_name else [piece]
                continue
            if self._is_known(one["note"], 0) or _begins_with_a_name(one["note"]):
                return rest
            noted = True
            names.append(one["name"])
        return ", ".join(names) + rest[len(listed) :] if noted else rest

    def _after_a_role(self, rest: str, place: int) -> int | None:
        """Where the words after the role at `place` begin. What the role is about or whose it is may stand
        before it: "Hong Kong Correspondent Mara Quell", "Harbor News Reporter Mara Quell"."""
        if (role := _ROLES_BEFORE_A_NAME.match(rest, place)) is not None:
            return role.end()
        whose = _WHOSE_WORDS.match(rest, place)
        for space in re.finditer(r"\s+", whose[0]) if whose is not None else ():
            words, role = (
                rest[place : place + space.start()],
                _ROLES_BEFORE_A_NAME.match(rest, place + space.end()),
            )
            the_sites = self._the_site is not None and self._the_site.fullmatch(words) is not None
            if role is not None and (the_sites or names_a_beat(words)):
                return role.end()
        return None

    # After the name ---------------------------------------------------------------------------------------

    def _ended(self, rest: str) -> str:
        """`rest`, which begins with a byline's names, with the end of the last one set off."""
        rest = self._with_the_writers_together(rest)
        end, _ = self._ends(rest)
        return rest if end is None else rest[:end].rstrip() + A_NAMES_END + rest[end:]

    def _each_way(self, rest: str) -> tuple[str, ...]:
        """Each way to read `rest`: only :meth:`_ended`'s when nothing is unclear, else first the shortest
        names, then the longest."""
        if (bracket := self._an_unknown_bracket(rest)) is not None:
            without = _IN_BRACKETS.sub(" ", rest).strip()
            return (*self._each_way(without), rest[: bracket.start()] + A_NAMES_END + rest[bracket.start() :])
        rest = self._with_the_writers_together(rest)
        end, unknown = self._ends(rest)
        said = self._ended(rest)
        if unknown:
            first = [place for place in unknown if not self._is_in_one_name(rest, unknown, place)]
            last = [
                place
                for place, following in zip(unknown, (*unknown[1:], None), strict=True)
                if following is None or following in first
            ]
            return tuple(dict.fromkeys(self._cut_at(rest, places, end) for places in (first, last)))
        if end is not None and (another := self._another_after(rest, end)) is not None:
            both = rest[:end].rstrip(" (") + " and " + rest[another:]
            known = self._known_words(rest, end)
            theirs = known is not None and not rest[known.end() : another].strip()
            last = (self._ended(rest[another:]),) if theirs else ()
            return tuple(dict.fromkeys((self._ended(both), *last, said)))
        return (said,)

    @staticmethod
    def _is_in_one_name(rest: str, unknown: Sequence[int], place: int) -> bool:
        """Whether one of the `unknown` places before `place` is in the same name."""
        return any(
            before < place and _BETWEEN_NAMES.search(rest, before, place) is None for before in unknown
        )

    @staticmethod
    def _cut_at(rest: str, unknown: Sequence[int], end: int | None) -> str:
        """`rest` with each of its names ended at its `unknown` place, and what stood after it left out."""
        text = rest if end is None else rest[:end].rstrip() + A_NAMES_END + rest[end:]
        for place in reversed(unknown):
            following = _BETWEEN_NAMES.search(rest, place, end or len(_the_names(rest)))
            a_day = _A_DAY.match(rest, place) or _A_DAYS_WORDS.match(rest, place)
            goes_on = following is not None and a_day is None
            after = text[following.start() :] if following is not None and goes_on else text[place:]
            text = text[:place].rstrip() + ("" if goes_on else A_NAMES_END) + after
        return text

    def _ends(self, rest: str) -> tuple[int | None, tuple[int, ...]]:
        """Where the names that `rest` begins with are followed by words that are known, and the places
        before that where they may go on into something that is not."""
        names = _the_names(rest)
        if self._the_site is not None and self._the_site.fullmatch(names.strip()) is not None:
            return None, ()
        places = list(_places(rest, len(names)))
        end = next((place for place in places if self._ends_a_name(rest, place, len(names))), None)
        limit = len(names) if end is None else end
        return end, tuple(
            place for place in places if place < limit and self._may_end_a_name(rest, place, end, limit)
        )

    def _ends_a_name(self, rest: str, place: int, limit: int) -> bool:
        """Whether a name ends at `place`, because what stands after it is known."""
        items = _BETWEEN_NAMES.split(rest[:place])
        if _is_after_a_space(rest, place):
            name = items[0] if _LETTERS_AFTER_A_NAME.fullmatch(items[-1].strip()) else items[-1]
            known = place + (rest[place] == "(")
            return (
                _is_a_full_name(name)
                and self._is_known(rest, known)
                and not self._may_be_a_surname(rest, place, limit)
                and not _may_say_what_a_role_is_about(rest, place)
            )
        if not reads_as_a_person(natural_order(items[0].rstrip(_MARKS))):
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
        return self._known_words(rest, place) is not None

    def _known_words(self, rest: str, place: int) -> re.Match[str] | None:
        role = _A_ROLE_IN_CAPITALS if rest[:place].isupper() else _A_ROLE
        forms = (_A_DAY, _A_DAYS_WORDS, role, _A_READING_TIME)
        if self._the_site is not None:
            forms = (*forms, self._the_site)
        return next((found for form in forms if (found := form.match(rest, place)) is not None), None)

    def _may_be_a_surname(self, rest: str, place: int, limit: int) -> bool:
        """Whether the known word after the space at `place` may be the name's own last one: a site's name of
        one word, or "Date", in what reads whole as a name."""
        if self._the_site is None or (site := self._the_site.match(rest, place)) is None:
            alone = _DATE_ALONE.match(rest, place) is not None
        else:
            alone = " " not in site[0]
        return alone and reads_as_a_person(_item_around(rest, place, limit))

    def _may_end_a_name(self, rest: str, place: int, end: int | None, limit: int) -> bool:
        """Whether a name may end at `place`, before something unknown. `end` is where the last one ends when
        known words follow it, and `limit` where they all do."""
        name = _BETWEEN_NAMES.split(rest[:place])[-1]
        if _is_after_a_space(rest, place):
            return _is_a_full_name(name) and self._goes_on_unknown(rest, place, end, limit)
        if _LETTERS_AFTER_A_NAME.fullmatch(name) or not reads_as_a_person(natural_order(name)):
            return False
        if rest[place].isdigit():
            return _A_FOOTNOTE.match(rest, place) is None
        if _is_in_capitals(rest, place):
            return self._is_known(rest, place)
        if rest[place - 1] in _STARS:
            return _begins_with_a_name(rest[place:])
        if not rest[place - 1].isalpha() or not rest[place + 1 : place + 2].isalpha():
            return False
        if not _is_a_beginning(rest[:place]) or any(form.match(rest, place) for form in _NO_SURNAMES_REST):
            return True
        following = _BETWEEN_NAMES.search(rest, place, limit)
        if following is None and end is not None and _is_after_a_space(rest, end):
            whole = _item_around(rest, place, len(_the_names(rest)))
        else:
            whole = name + rest[place : limit if following is None else following.start()]
        return self._is_known(rest, place) and not reads_as_a_person(whole)

    def _goes_on_unknown(self, rest: str, place: int, end: int | None, limit: int) -> bool:
        """Whether the word after the space at `place`, which a full name stands before, is no part of the
        name that anything shows."""
        whole = _item_around(rest, place, limit)
        if end is not None and _BETWEEN_NAMES.search(rest, place, end) is None:
            if not _is_after_a_space(rest, end):
                return not reads_as_a_person(whole)
            return not (
                (
                    _is_a_beginning(before := rest[:place].rstrip())
                    and before.split()[-1] not in _WHOLE_SURNAMES_TOO
                )
                or _LETTERS_AFTER_A_NAME.fullmatch(rest[place:end].strip())
            )
        if self._may_be_a_surname(rest, place, limit):
            return True
        a_desk = names_a_desk(whole) and rest.startswith(whole.rpartition(" ")[2], place)
        if reads_as_a_person(whole) or a_desk or _A_FOOTNOTE.match(rest, place) is not None:
            return False
        describes = states_an_office(whole) or names_a_body(whole)
        return not (describes and _stands_after_a_comma(rest, place))

    def _an_unknown_bracket(self, rest: str) -> re.Match[str] | None:
        """The bracket right after the names that `rest` begins with, when nothing in it is known."""
        names = _the_names(rest)
        bracket = _IN_BRACKETS.match(rest, len(names.rstrip()))
        if bracket is None or not _is_a_full_name(_BETWEEN_NAMES.split(names)[-1]):
            return None
        return None if self._is_known(rest, bracket.start() + bracket[0].index("(") + 1) else bracket

    def _with_the_writers_together(self, rest: str) -> str:
        """`rest` with no role between two writers: "Mara Quell and Tobin Asher Contributor" for "Mara Quell
        Staff Writer and Tobin Asher Contributor"."""
        for _ in range(_WRITERS_READ):
            end, unknown = self._ends(rest)
            if end is None or unknown or (following := self._next_writer(rest, end)) is None:
                break
            rest = rest[:end].rstrip() + " and " + rest[following:]
        return rest

    def _next_writer(self, rest: str, end: int) -> int | None:
        """Where the next writer's name begins, after an "and" right behind the known words at `end`."""
        known = self._known_words(rest, end + (rest[end] == "("))
        following = None if known is None else _AFTER_A_ROLE.match(rest, known.end())
        if following is None or not _begins_with_a_name(rest[following.end() :]):
            return None
        return following.end()

    def _another_after(self, rest: str, end: int) -> int | None:
        """Where another full name begins after the known words at `end`, when they are a role or the site's
        name: "Staff Writer with Tobin Asher", "Professor of Ports and Harbor Studies"."""
        known = self._known_words(rest, end + (rest[end] == "("))
        if known is None or known.re not in (_A_ROLE, _A_ROLE_IN_CAPITALS, self._the_site):
            return None
        limit = known.end() + len(_AFTER_THE_NAMES.split(rest[known.end() :], maxsplit=1)[0])
        for found in _GOES_ON_TO_ANOTHER.finditer(rest[known.end() : limit]):
            if _begins_with_a_name(rest[known.end() + found.end() : limit]):
                return known.end() + found.end()
        return None


def up_to_its_footnote(name: str) -> str:
    """`name` up to a footnote's mark after a full name: "Mara J. Quell" for "Mara J. Quell*Affiliation"."""
    one = _A_STARRED_NAME.fullmatch(name)
    return one["name"] if one is not None and _is_a_full_name(one["name"]) else name


def words_before_a_role(said: str) -> str | None:
    """The two words that `said` begins with when a role follows them and nobody else is named: "Hong Kong"
    for "Hong Kong Correspondent". They may be a person's name or what the role is about, which no list
    settles (the PM's ruling, `v1-e09-t94`). None where a comma, a bar or a bracket sets the role off, as
    after a name, and where the words are the role's own: "Senior Staff Writer"."""
    said = said.lstrip()
    words = _TWO_WORDS.match(said)
    if words is None or _A_ROLE_IN_CAPITALS.match(said) is not None:
        return None
    for place in _places(said, words.end() + 1):
        role = _A_ROLE_IN_CAPITALS if said[:place].isupper() else _A_ROLE
        if len(said[:place].split()) != 2 or said[place] == "(" or (found := role.match(said, place)) is None:
            continue
        another = _ANOTHER_WRITER.match(said, found.end())
        names_another = another is not None and _begins_with_a_name(said[another.end() :])
        return None if names_another else said[:place].rstrip()
    return None


def names_it_may_give(said: str) -> tuple[tuple[str, ...], ...]:
    """The people that `said`, a byline that credits nobody, may name in each way to read it; nothing when it
    shows no sign of one. One empty way for a place or a subject before a role: "Hong Kong Correspondent"."""
    rank = _BEGINS_A_ROLE.match(said)
    words = words_before_a_role(said)
    if words is None and rank is not None:
        words = words_before_a_role(said[rank.end() :])
    if words is not None:
        if _is_a_full_name(words):
            return ()
        return ((),) if names_a_beat(words) else ((words,),)
    return () if _begins_with_a_name(said) else tuple((name,) for name in _names_after_an_office(said))


def _names_after_an_office(said: str) -> tuple[str, ...]:
    """The names `said` may give after an office, where nothing shows which of its words are the name's: "Mara
    Quell" for "Judge Mara Quell" or "Professor of Law Mara Quell", "Dean Quell" for "Editor Dean Quell"."""
    words = _BETWEEN_NAMES.split(_the_names(said), maxsplit=1)[0].split()
    goes_on = any(word in _GOES_ON_AFTER_A_ROLE for word in words)
    found: list[str] = []
    for first in (index + 1 for index, word in enumerate(words) if _is_an_office(word)):
        name = words[max(first + 2, len(words) - 2) :] if goes_on else words[first:]
        if len(name) > 1 and _is_a_full_name(
            " ".join(("Name", *name[1:]) if _is_an_office(name[0]) else name)
        ):
            found.append(" ".join(name))
    return tuple(dict.fromkeys(found))


def _is_an_office(word: str) -> bool:
    return _AN_OFFICE.fullmatch(word.strip(".,")) is not None


def _the_names(rest: str) -> str:
    return _AFTER_THE_NAMES.split(rest, maxsplit=1)[0]


def _is_after_a_space(rest: str, place: int) -> bool:
    """Whether the page itself sets off what begins at `place`, with a space or a bracket."""
    return rest[place] == "(" or rest[place - 1].isspace()


def _item_around(rest: str, place: int, limit: int) -> str:
    """The whole entry of the list of names that `place` stands in, up to `limit`."""
    following = _BETWEEN_NAMES.search(rest, place, limit)
    begun = _BETWEEN_NAMES.split(rest[:place])[-1]
    return (begun + rest[place : limit if following is None else following.start()]).strip(f" {_MARKS}")


def _stands_after_a_comma(rest: str, place: int) -> bool:
    """Whether the entry that `place` stands in follows a comma and no "and"."""
    separators = _BETWEEN_NAMES.findall(rest[:place])
    return bool(separators) and _AND.search(separators[-1]) is None and ";" not in separators[-1]


def _may_say_what_a_role_is_about(rest: str, place: int) -> bool:
    """Whether the words before the role at `place` follow a comma, "Mara Quell, Port City Reporter", where
    only a role for more than one shows that they are a second writer's name."""
    return (
        _stands_after_a_comma(rest, place)
        and (role := _A_ROLE.match(rest, place)) is not None
        and _FOR_MORE_THAN_ONE.fullmatch(role[0]) is None
    )


def _is_a_full_name(name: str) -> bool:
    """Whether `name`, which a space follows, reads as a writer's full name, and ends in no initial."""
    name = name.strip(f" {_MARKS}")
    last = name.rpartition(" ")[2].strip(".")
    return len(last) > 1 and _BEGINS_A_ROLE.match(name) is None and reads_as_a_writer(natural_order(name))


def _are_names_with_letters(text: str) -> bool:
    """Whether `text` holds full names alone, one or more with letters after it: "Mara Quell III"."""
    lettered = False
    for name in _BETWEEN_NAMES.split(text.strip()):
        before, _, last = name.rpartition(" ")
        with_letters = _LETTERS_AFTER_A_NAME.fullmatch(last) is not None
        if not (reads_as_a_writer(before) if with_letters else reads_as_a_person(name)):
            return False
        lettered = lettered or with_letters
    return lettered


def _begins_with_a_name(text: str) -> bool:
    """Whether the first two words of `text` or more read as a person's full name."""
    item = _BETWEEN_NAMES.split(_the_names(text), maxsplit=1)[0]
    words = item.split()
    return any(_is_a_full_name(" ".join(words[:count])) for count in range(2, len(words) + 1))


def _places(rest: str, limit: int) -> Iterator[int]:
    """Where a name in `rest` may end: at each word after a space, at a bracket, and inside a word that may be
    two run together, before a capital or a digit that no space precedes and between any two capitals."""
    for place in range(1, min(limit + 2, len(rest))):
        before, after = rest[place - 1], rest[place]
        if after == "(" or place > limit:
            if after == "(":
                yield place
        elif before.isspace():
            if (after.isalnum() or after in _SIGNS) and _AND.match(rest, place) is None:
                yield place
        elif after.isdigit():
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
