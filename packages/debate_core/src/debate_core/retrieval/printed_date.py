"""The day a page prints beside its article's title (v1-e09-t72).

Some pages state no publication date a machine can read, or state one in a form that reads two ways, and print
the day under the title for everybody. :func:`read_printed_day` reads that line. The PM ruled on 2026-12-28
that it may verify a date by itself, when all of these hold:

1. It stands in the page's own column, at most two lines above the title or ten below it, before the
   article's text, and belongs to no other article's entry.
2. Its line holds one whole day, the month in words or as year-month-day. Besides it there may be a weekday,
   a time, a reading time, a label such as "Published", or "By" and the authors, with a role or the site's
   name after them ("By Mara Quell Staff Writer May 4, 2026", `v1-e09-t92`). A line that may be run
   together ("By Mara QuellExpires May 9, 2026", :mod:`~debate_core.retrieval.joined_by`) states none, and
   neither does one with a label of a change before its day.
3. Neither its line nor the one before says that the day is another one (:data:`_ANOTHER_DAY`), or the day
   of a hearing or a talk (:data:`_ANOTHER_EVENT`), and the page is not typed as an event.
4. No other such day is printed there.
5. Nothing the page states as its publication disagrees, in either reading of a form that has two: a tag,
   typed data, the `<time>` element on the line itself, or a day, month or year in the page's own address.
   The day a record was made is no such statement.
6. It is not the day of the page's stated last change, unless a statement of its publication names that day
   too.
7. Above the title it is not the day the page was fetched, which some mastheads print; and nowhere is it a
   later one.

8. No line right before it is a label, unless the label is one of publication
   (:mod:`~debate_core.retrieval.day_label`, `v1-e09-t87`). A label on the day's own line that the second
   condition does not name leaves no printed day at all.

When 5 fails, the day comes back with :attr:`PrintedDay.disagrees`, and when 8 does with
:attr:`PrintedDay.held`: nothing may be verified by it. When another fails there is no printed day. The
seventh needs the day of the fetch, so :meth:`PrintedDay.may_be_its_publication` says it. What the cite then
shows is :mod:`debate_core.application.printed_dates`'s to decide, and so is one condition more: no paper's
copy on arXiv, whose HTML prints the day it was built.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Final

from debate_core.retrieval.author_line import people_on
from debate_core.retrieval.author_place import AuthorPlaces
from debate_core.retrieval.day_label import LinesBeforeADay, PageNames
from debate_core.retrieval.joined_by import (
    A_DAYS_LABEL,
    A_NAMES_END,
    A_ROLE_AFTER_A_NAME,
    words_before_a_role,
)
from debate_core.retrieval.own_column import PageLine
from debate_core.retrieval.page_tree import Element
from debate_core.retrieval.stated_dates import (
    A_TIME,
    WHOLE_DAY,
    agrees_with,
    days_written_in,
    parse_stated_date,
)

__all__ = ["DatesForMachines", "PrintedDay", "read_printed_day"]

_LINES_ABOVE: Final = 2
_LINES_BELOW: Final = 10
_LINE_CHARS: Final = 160
_TEXT_CHARS: Final = 300
_STANDFIRST_CHARS: Final = 150
_LABEL_WORDS: Final = 4

_WEEKDAY: Final = r"(?:(?:mon|tues?|wed(?:nes)?|thu(?:rs)?|fri|sat(?:ur)?|sun)(?:day)?\.?,?\s+)?"
_READING_TIME: Final = r"(?:[\s,|·•–—-]*\d+[\s-]*min(?:ute)?s?(?:\s+read)?)?"
_LABEL: Final = (
    r"(?:(?:first\s+)?(?:published|posted|released|publication\s+date|release\s+date|date\s+published|date)"
    r"(?:\s+(?:online|on))*\s*:?\s*)?"
)
_NAMES: Final = r"by\s+(?P<names>[^|·•\d]+?)"
_SET_OFF: Final = r"\s*[|·•,–—-]*\s*"
_DATE_LINES: Final = tuple(
    re.compile(form, re.IGNORECASE)
    for form in (
        rf"[\W_]*{_LABEL}{_WEEKDAY}{WHOLE_DAY}{A_TIME}{_READING_TIME}[\W_]*",
        rf"[\W_]*{_NAMES}{_SET_OFF}(?:on\s+)?{_LABEL}{_WEEKDAY}{WHOLE_DAY}{A_TIME}{_READING_TIME}[\W_]*",
        rf"[\W_]*{_LABEL}{_WEEKDAY}{WHOLE_DAY}{A_TIME}{_SET_OFF}{_NAMES}[\W_]*",
    )
)
_THE_DAY_FIRST: Final = _DATE_LINES[-1]
_LABELLED: Final = re.compile(rf"\b{A_DAYS_LABEL}(?:\s+on)?\W*$", re.IGNORECASE)
"""A label of a change at the end of what stands after "By": "Mara Quell, Staff Writer Updated"."""
_A_DAY: Final = re.compile(rf"{_WEEKDAY}{WHOLE_DAY}", re.IGNORECASE)
_ANOTHER_DAY: Final = re.compile(
    r"\b(?:updated?|modified|revised|corrected|accessed|transcript|events?|since)\b", re.IGNORECASE
)
"""A label for a day that is not the publication's."""
_ANOTHER_EVENT: Final = re.compile(r"\b(?:hearings?|remarks|delivered|recorded)\b", re.IGNORECASE)


@dataclass(frozen=True, slots=True)
class DatesForMachines:
    """What a page states of its dates outside the text a reader sees."""

    published: tuple[str, ...] = ()
    """Every statement of its publication, in any form, and the date in its address."""
    changed: tuple[str, ...] = ()
    is_an_event: bool = False


@dataclass(frozen=True, slots=True)
class PrintedDay:
    """The one day a page prints beside its title as its own."""

    day: date
    text: str
    above_the_title: bool = False
    disagrees: bool = False
    """Whether something the page states for machines is another day, month or year."""
    held: bool = False
    """Whether it stands under a label that is none of its publication ("Comments due"), wherever it
    stands."""

    def may_be_its_publication(self, fetched: date) -> bool:
        """Whether a page fetched on `fetched` may have been published on this day."""
        return self.day < fetched or (self.day == fetched and not self.above_the_title)


def read_printed_day(
    places: AuthorPlaces, times: Iterable[Element], stated: DatesForMachines, names: PageNames
) -> PrintedDay | None:
    """The day printed beside the title of the page `places` are of; None when the module's conditions leave
    none. `times` are the page's `<time>` elements, and `names` what else it states of itself."""
    if stated.is_an_event:
        return None
    found = list(_days_beside_the_title(places))
    if len({day for _, day in found}) != 1:
        return None
    lines, title = places.lines, places.title_line
    assert title is not None
    if any(_ANOTHER_EVENT.search(lines[index - 1].text) for index, _ in found if index > 0):
        return None
    first, day = found[0]
    if any(agrees_with(change, day) for change in stated.changed) and not any(
        parse_stated_date(one) is not None and agrees_with(one, day) for one in stated.published
    ):
        return None
    on_the_line = [time.get("datetime") for time in times if places.line_of(time) in {i for i, _ in found}]
    disagrees = any(agrees_with(one, day) is False for one in (*stated.published, *on_the_line))
    before = LinesBeforeADay(places, names)
    held = all(before.hold_back(index, _said_before_the_day(lines[index].text)) for index, _ in found)
    return PrintedDay(day, lines[first].quoted, first < title, disagrees, held)


def _said_before_the_day(text: str) -> str:
    match = _A_DAY.search(text)
    return text if match is None else text[: match.start()].strip(" |·•,–—-")


def _days_beside_the_title(places: AuthorPlaces) -> Iterator[tuple[int, date]]:
    """Each line near the title that states a day as the page's own, and the day."""
    lines, title = places.lines, places.title_line
    if title is None:
        return
    for index in (*range(max(0, title - _LINES_ABOVE), title), *_under(places, title)):
        day = _day_on(lines[index])
        before = lines[index - 1].text if index > 0 and index - 1 != title else ""
        labelled = len(before.split()) <= _LABEL_WORDS and _ANOTHER_DAY.search(before) is not None
        if day is not None and not labelled and not places.opens_anothers_entry(index, index, ()):
            yield index, day


def _names_its_writers(names: str) -> bool:
    """Whether `names`, which a line gives after "By" beside its day, are its writers, or what a writer's role
    is about: "Hong Kong Correspondent"."""
    writers = bool(people_on(names, a_byline=True)) or words_before_a_role(names) is not None
    return writers and _LABELLED.search(names) is None


def _under(places: AuthorPlaces, title: int) -> Sequence[int]:
    """The lines under the title, up to the article's text or another article's title."""
    under = range(title + 1, min(len(places.lines), title + 1 + _LINES_BELOW))
    long_lines = 0
    for index in under:
        line = places.lines[index]
        long_lines += len(line.text) > _STANDFIRST_CHARS
        anothers = line.leads_elsewhere and _day_on(line) is None
        if anothers or long_lines > 1 or len(line.text) > _TEXT_CHARS:
            return range(title + 1, index)
    return under


def _day_on(line: PageLine) -> date | None:
    """The day a line states with nothing else on it that the module's second condition does not allow."""
    text = line.text
    if len(text) > _LINE_CHARS or line.runs_on:
        return None
    text = A_ROLE_AFTER_A_NAME.sub(A_NAMES_END, text, count=1)
    for form, said in (*((form, text) for form in _DATE_LINES), (_THE_DAY_FIRST, line.as_printed)):
        if (match := form.fullmatch(said)) is None:
            continue
        names = match.groupdict().get("names")
        days = days_written_in(said)
        if len(days) == 1 and (names is None or _names_its_writers(names)):
            return days[0]
    return None
