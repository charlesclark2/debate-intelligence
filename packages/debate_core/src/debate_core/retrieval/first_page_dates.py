"""The dates a PDF's first page states of itself (v1-e09-t88; the PM's rulings of 2026-12-28).

A report's first page holds other dates as well: a source someone read, a meeting, an event in its text. So a
date counts only where a page puts its own, on one of these lines, and :func:`dates_on_the_lines` reads no
other:

* a line of its own: "March 2024", "(5 March 2024)";
* after a label of publication: "Date: 5 March 2024", "Published June 2021", "Issued June 2021";
* the end of the byline: "By Mara Quell  MARCH 2026";
* the end of the publisher's line: "Harbor Institute, June 2021", "Policy Brief | June 2021", "No. 2025/06
  June 2025".

The caller leaves out the footnotes and the reference list. A range of days ("4-14 March 2024") is a
meeting's, and a line that says when somebody read or downloaded the file is no line of its author's.

:func:`states_the_year` says whether the page states the year of an upload folder. A web address on the page
states nothing.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from typing import Final

from debate_core.retrieval.day_label import labels_a_publication
from debate_core.retrieval.person_names import names_a_body, names_an_institution

__all__ = ["DateOnALine", "dates_on_the_lines", "states_the_year"]

_MONTHS: Final = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)  # fmt: skip
_MONTH: Final = rf"(?P<month>{'|'.join((*_MONTHS, *map(str.upper, _MONTHS)))})"
_YEAR: Final = r"(?P<year>(?:19|20)\d\d)"
_DATE_AT_THE_END: Final = re.compile(
    rf"(?P<before>.*?)(?<![\w/.–—-])(?:(?P<day>\d{{1,2}})\s+{_MONTH},?\s+{_YEAR}"
    rf"|{_MONTH.replace('month', 'month_first')}\s+(?:(?P<day_after>\d{{1,2}})(?:,\s*|\s+))?"
    rf"{_YEAR.replace('year', 'year_after')})\W*"
)
_WEEKDAY: Final = re.compile(r"\b(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day\W*$", re.IGNORECASE)
_WHEN_READ: Final = re.compile(
    r"\b(?:accessed|retrieved|visited|viewed|downloaded|printed|checked)\b", re.IGNORECASE
)
_BYLINE: Final = re.compile(r"\W*(?:[^\W\d_]+\s+)?by\b\s*:?\s*[^\W\d_]", re.IGNORECASE)
_AN_ISSUE: Final = re.compile(r"\W*(?:(?:vol(?:ume)?|issue|no|number)\b\.?\s*\d[\d/.–-]*\W*)+", re.IGNORECASE)
_ISSUED: Final = re.compile(r"\W*(?:(?:date\s+)?issued|(?:issue\s+date|date\s+of\s+issue))\W*", re.IGNORECASE)
_BEHIND_A_BAR: Final = re.compile(r"[|\u00b7\u2022]\s*$")
_SMALL_WORDS: Final = frozenset(("a", "an", "and", "at", "de", "for", "in", "of", "on", "the", "to"))
_AN_ADDRESS: Final = re.compile(r"\b(?:https?://|www\.)\S+|\b[\w.-]+\.[a-z]{2,}/\S*", re.IGNORECASE)
_ENDS_A_SENTENCE: Final = re.compile(r"\.\s*$")


@dataclass(frozen=True, slots=True)
class DateOnALine:
    """A date a line of the page states: a month's first day, or a whole day."""

    first: date
    is_a_day: bool
    text: str


def dates_on_the_lines(lines: Iterable[str]) -> tuple[DateOnALine, ...]:
    """The dates `lines` state of their document, in order; see the module docstring."""
    found: list[DateOnALine] = []
    for line in (" ".join(line.split()) for line in lines):
        match = _DATE_AT_THE_END.fullmatch(line)
        if match is None or _WHEN_READ.search(line) or not _is_the_documents(match["before"], line):
            continue
        month = (match["month"] or match["month_first"]).capitalize()
        day = match["day"] or match["day_after"]
        year = int(match["year"] or match["year_after"])
        try:
            first = date(year, _MONTHS.index(month) + 1, int(day or 1))
        except ValueError:
            continue
        found.append(DateOnALine(first, day is not None, line[match.end("before") :]))
    return tuple(found)


def _is_the_documents(before: str, line: str) -> bool:
    before = _WEEKDAY.sub("", before)
    if not re.search(r"[^\W_]", before):
        return _ENDS_A_SENTENCE.search(line) is None
    if labels_a_publication(before) or _ISSUED.fullmatch(before) or _AN_ISSUE.fullmatch(before):
        return True
    last = before.split()[-1]
    if last.casefold() in _SMALL_WORDS or last[-1].isdigit():
        return False
    return _BYLINE.match(before) is not None or _is_a_publishers_name(before)


def _is_a_publishers_name(before: str) -> bool:
    words = [word for word in re.findall(r"[^\W\d_][\w'’.-]*", before) if word not in _SMALL_WORDS]
    in_capitals = all(word[0].isupper() for word in words)
    set_off = _BEHIND_A_BAR.search(before) is not None
    return in_capitals and (set_off or names_an_institution(before) or names_a_body(before))


def states_the_year(lines: Iterable[str], year: int) -> bool:
    """Whether one of `lines` states `year`, outside a web address and a note of when somebody read it."""
    return any(
        re.search(rf"(?<!\d){year}(?!\d)", _AN_ADDRESS.sub(" ", line)) is not None
        for line in lines
        if _WHEN_READ.search(line) is None
    )
