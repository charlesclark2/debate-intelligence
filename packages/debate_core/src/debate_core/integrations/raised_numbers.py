"""Whether a raised number is a power, a note, or something nobody can tell (v1-e09-t75).

One set of rules for a web page (:mod:`~debate_core.integrations.page_formulas`) and for a PDF
(:mod:`~debate_core.integrations.pdf_raised_numbers`, v1-e09-t77). What the number stands after decides, with
the count its document's notes keep. Reading a page is the caller's: here a raised number is its text and the
line around it.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from enum import Enum, auto
from typing import Final, Protocol

__all__ = [
    "LABELS",
    "NUMBER",
    "RAISED_BEFORE",
    "SLASH",
    "After",
    "RaisedReading",
    "RaisedText",
    "is_a_unit",
    "needs_a_space_after",
]

_LONGEST_NOTE_NUMBER: Final = 4
NUMBER: Final = re.compile(r"([-+\u2212\u2013]?)(\d{1,3}(?:,\d{3})+|\d+)(\.\d+)?")
_ONE_LETTER: Final = re.compile(r"(?!o\Z)[-+\u2212]?\d*[i-zN](?:[-+\u2212]\d+)?")
"""A power such as n or t+1. The letters before i are what tables number their notes with; o is a degree."""
SLASH: Final = "/\u2044\u2215"
_A_FRACTION: Final = re.compile(rf"\d*[\u00bc-\u00be\u2150-\u215e]|\d+[{SLASH}]\d+")
"""Raised whole after a number: a power, or the rest of a mixed number."""
RAISED_BEFORE: Final = "\ufffc"
"""Stands in a line for a raised number before another."""
_ENDS_IN_A_SCRIPT: Final = re.compile(r"[\^_][-+\u2212\u2013]?[^\W_][^\s^_()]*\Z")


def needs_a_space_after(written: str, following: str) -> bool:
    """Whether what is written would run into `following`: a note's "5" after "1.05^8" is not its."""
    return _ENDS_IN_A_SCRIPT.search(written) is not None and following.isalnum()


class RaisedText(Protocol):
    """One raised text of a document, as its reader found it."""

    @property
    def text(self) -> str: ...
    @property
    def line(self) -> str:
        """What its line shows before it, with :data:`RAISED_BEFORE` for each raised text there."""
        ...

    @property
    def following(self) -> str:
        """What its line shows straight after it."""
        ...

    @property
    def is_marked(self) -> bool:
        """Whether the page says that it is a note."""
        ...

    @property
    def is_in_a_formula(self) -> bool:
        """Whether the page gives what it is in a formula's role."""
        ...

    @property
    def has_a_lowered_number(self) -> bool:
        """Whether it is the top of a fraction, with a number under it."""
        ...


class After(Enum):
    """What a raised text stands after."""

    NOTHING = auto()
    NUMBER = auto()
    TEN = auto()
    NOT_RAISED = auto()
    """A number no formula raises, so a note's is likelier: a year, a price, a day, a label."""
    SUM = auto()
    """A closing bracket around what a formula raises: a decimal, or a sum of numbers and single letters."""
    BRACKET = auto()
    SYMBOL = auto()
    """What a formula raises: a Greek letter, a closing bar, infinity."""
    LETTER = auto()
    SIGN = auto()
    WORDS = auto()


_TEN: Final = re.compile(r"(?<![\d.,])10\Z")
_YEAR_OR_PRICE: Final = re.compile(r"(?:(?<![\d.,])(?:1[5-9]|20)\d\d|[$\u20ac\u00a3]\s?[\d.,]*\d)\Z")
_MONTHS: Final = (
    r"Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|June?|July?|Aug(?:ust)?|Sept?(?:ember)?|Oct(?:ober)?|"
    r"Nov(?:ember)?|Dec(?:ember)?"
)
LABELS: Final = (
    r"(?i:fig(?:ure)?s?|tab(?:le)?s?|charts?|sec(?:tion|t)?s?|ch(?:apter|ap)?s?|pages?|pp?(?=\.))|"
    r"Parts?|Articles?|Art|Title|Volume|Vol|Nos?(?=\.)|Equations?|Eqs?|Appendix|App|Annex|Exhibit|Box|Step|Phase|"
    r"Item|Rule|Act|Amendment|Resolution|Proposition"
)
_A_DAY_OR_LABEL: Final = re.compile(
    rf"(?:\b(?:{_MONTHS}|{LABELS})(?:\.\s*|\s+)|\u00a7\s*)[\d.]*\d"
    r"(?:(?:\s*[,&\u2013-]\s*|\s+(?:and|or|to)\s+)[\d.]*\d)*\Z"
)
"""The number, or the last of several: "September 11", "Fig. 3.2", "pages 12 and 13"."""
_OF_WHOLE_NUMBERS: Final = re.compile(
    r"\d[/:\u2010\u2011\u2013-]\d+\Z|(?:[A-Z]|[^\W\d_]{2})[\u2010\u2011-]?\d+\Z"
)
"""A date, a time, a range or a name: "9/11", "10:30", "45-50", "COVID-19"."""
_SYMBOL: Final = re.compile("(?<![^\\W\\d_])[\u0370-\u03ff]\\Z|[|\u2016\u221e\u2202\u2207]\\Z")
_LETTER: Final = re.compile(r"(?<![\w'\u2019])[A-Za-z]\Z")
_SIGN: Final = re.compile("[<>=+$\u20ac\u00a3\u00b0\u2122\u00ae\u00d7\u00f7\u2248]\\Z")
_BRACKETED: Final = re.compile(r"[(\[{]([^()\[\]{}]*(?:\([^()]*\)[^()\[\]{}]*)*)[)\]}]\Z")
_DECIMAL: Final = re.compile(r"\d*\.\d+")
_HAS_A_SIGN_OF_A_SUM: Final = re.compile(r"[+*/\u2212\u2013\u00d7\u00b7\u00f7-]")
_IS_NO_SUM: Final = re.compile(
    r"[^\W\d_]{2}|[%=<>\u2264\u2265\u2248\u2260~\u00b1$\u20ac\u00a3;:]|,(?!\d{3}(?!\d))|[A-Z][\u2010\u2011-]\d"
)
"""A word, a share, a price, a list, or what a text says of a number: "(n = 45)"."""
_ONE_NUMBER: Final = re.compile(r"[-+\u2212\u2013]?\s*[\d.]+")
_WHOLE_BY_WHOLE: Final = re.compile(r"\d+(?:\s*[-\u2010-\u2015\u2212/]\s*\d+)+")
_RANGE: Final = re.compile(r"(\d*\.?\d+)\s*[-\u2010-\u2015\u2212]\s*(\d*\.?\d+)")


def _is_a_sum(inside: str) -> bool:
    """Whether what brackets hold is what a formula raises: "(0.99)", "(1 + r)", "(1 - 0.1)", "(v/c)"."""
    inside = inside.strip()
    if _DECIMAL.fullmatch(inside):
        return True
    span = _RANGE.fullmatch(inside)
    return (
        _HAS_A_SIGN_OF_A_SUM.search(inside) is not None
        and _IS_NO_SUM.search(inside) is None
        and _ONE_NUMBER.fullmatch(inside) is None
        and _WHOLE_BY_WHOLE.fullmatch(inside) is None
        and (span is None or float(span[1]) > float(span[2]))  # "1.1-1.4" is a range, and "1 - 0.1" is not
    )


def what_is_before(line: str) -> After:
    line = line.rstrip("\u00a0") if line.endswith("\u00a0") else line
    if not line.strip():
        return After.NOTHING
    if line[-1].isdigit():
        if _A_DAY_OR_LABEL.search(line):
            return After.NOT_RAISED
        if _TEN.search(line):  # "$10^9" too
            return After.TEN
        is_name = _YEAR_OR_PRICE.search(line) or _OF_WHOLE_NUMBERS.search(line)
        return After.NOT_RAISED if is_name else After.NUMBER
    if line[-1] in ")]}":
        inside = _BRACKETED.search(line)
        if line[-1] == "]" and inside is not None and inside[1].strip().isdigit():
            return After.WORDS  # "[11]" is a note
        return After.SUM if inside is not None and _is_a_sum(inside[1]) else After.BRACKET
    for pattern, kind in ((_SYMBOL, After.SYMBOL), (_LETTER, After.LETTER), (_SIGN, After.SIGN)):
        if pattern.search(line):
            return kind
    return After.WORDS


_A_UNIT: Final = re.compile(r"(?:\d\s|/\s?)m\Z")


def is_a_unit(one: RaisedText) -> bool:
    """Whether it is the 2 of "1,200 m²" or "kg/m²", which reads "m2" as "km²" reads "km2"."""
    return one.text in {"2", "3"} and _A_UNIT.search(one.line) is not None


_A_WHOLE_NUMBER: Final = re.compile(r"(?<![\d.])(?:\d{1,3}(?:,\d{3})+|\d+)\Z")
_A_DENOMINATOR: Final = re.compile(rf"\s*[{SLASH}]\s*(\d{{1,3}})(?![\d.,]*\d)")


def _may_be_a_mixed_number(one: RaisedText, plain: int) -> bool:
    """Whether "5³/4" may be five and three quarters, on a page that does not lower the 4."""
    under = _A_DENOMINATOR.match(one.following)
    return under is not None and plain < int(under[1]) and _A_WHOLE_NUMBER.search(one.line) is not None


class RaisedReading:
    """Which raised numbers are powers, which may be, and which are notes, by all of the page's.

    The unmarked notes of a page count up. A number that goes on that count is one of them, or may be. The
    marked ones say nothing here: a page that links its notes links them all.
    """

    def __init__(self, raised: Sequence[RaisedText]) -> None:
        self._raised = raised
        self.after = [what_is_before(one.line) for one in raised]
        self._numbers = [
            int(one.text)
            if one.text.isascii()
            and one.text.isdigit()
            and len(one.text) <= _LONGEST_NOTE_NUMBER
            and not one.is_marked
            and not one.has_a_lowered_number
            and not is_a_unit(one)
            else None
            for one in raised
        ]
        notes = [
            number if after is After.WORDS else None
            for number, after in zip(self._numbers, self.after, strict=True)
        ]
        self._notes = {number for number in notes if number is not None}
        self._note_before = _last_before(notes)
        self._note_after = _last_before(notes[::-1])[::-1]
        self._count_before = _counted_before(notes, self._numbers, 1)
        self._count_after = _counted_before(notes[::-1], self._numbers[::-1], -1)[::-1]
        self._counted_to = self._all_seen_from_one()

    def is_a_power(self, at: int) -> bool | None:
        """True, or False for one that may be a note; None for a note, and for one to leave alone."""
        one, after = self._raised[at], self.after[at]
        if one.is_marked:
            return None
        if one.is_in_a_formula and not one.has_a_lowered_number and NUMBER.fullmatch(one.text):
            return True
        if after in {After.WORDS, After.NOTHING}:
            return None
        if one.has_a_lowered_number:
            return None if one.line[-1].isspace() else False  # "x" and a fraction that touches it
        if is_a_unit(one):
            return None
        if NUMBER.fullmatch(one.text) is None:
            may_be = (after in {After.NUMBER, After.TEN, After.SUM} and _ONE_LETTER.fullmatch(one.text)) or (
                after not in {After.LETTER, After.SIGN} and _A_FRACTION.fullmatch(one.text)
            )
            return False if may_be else None
        plain = self._numbers[at]
        if plain is None:  # a sign, a comma or a point is in no note's number
            return after not in {After.LETTER, After.BRACKET, After.SIGN}
        if self._goes_on_the_count(at, plain) and after not in {
            After.NUMBER,
            After.TEN,
            After.NOT_RAISED,
        }:
            return None
        if after in {After.NOT_RAISED, After.BRACKET, After.SIGN, After.LETTER} or plain < 2:
            return False
        if after is After.TEN:
            return not self._is_in_the_count(at, plain)
        return not (
            self._is_in_the_count(at, plain)
            or plain in self._notes
            or plain <= self._counted_to[at] + 1
            or _may_be_a_mixed_number(one, plain)
        )

    def _goes_on_the_count(self, at: int, number: int) -> bool:
        return self._note_before[at] == number - 1 or self._note_after[at] == number + 1

    def _is_in_the_count(self, at: int, number: int) -> bool:
        """Whether it goes on the count, notes after numbers among them, or lies between two notes."""
        before, after = self._note_before[at], self._note_after[at]
        return (
            self._count_before[at] == number - 1
            or self._count_after[at] == number + 1
            or (before is not None and after is not None and before < number < after)
        )

    def _all_seen_from_one(self) -> list[int]:
        """For each raised text, how far the numbers before it count from 1 with none left out."""
        seen: set[int] = set()
        counted_to, upto = 0, list[int]()
        for number in self._numbers:
            upto.append(counted_to)
            if number is not None:
                seen.add(number)
            while counted_to + 1 in seen:
                counted_to += 1
        return upto


def _last_before(notes: Sequence[int | None]) -> list[int | None]:
    """For each place, the last note's number before it."""
    last: int | None = None
    found: list[int | None] = []
    for note in notes:
        found.append(last)
        last = note if note is not None else last
    return found


def _counted_before(
    notes: Sequence[int | None], numbers: Sequence[int | None], step: int
) -> list[int | None]:
    """As :func:`_last_before`, but the next number is on a count of notes whatever it stands after."""
    last: int | None = None
    found: list[int | None] = []
    for note, number in zip(notes, numbers, strict=True):
        found.append(last)
        if note is not None or (last is not None and number == last + step):
            last = number
    return found
