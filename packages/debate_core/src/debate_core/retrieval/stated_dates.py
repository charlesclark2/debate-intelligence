"""What a date, as a page writes it, says (v1-e06-t01; its own module since v1-e09-t72).

:func:`parse_stated_date` reads the forms that state one whole day and nothing else, and it alone gives a cite
a date it calls verified. The other functions compare: a page's statement in any form, "1/18/2023 1:21:08 AM"
or "2016/04", is set against a day that is known. Such a form is never read for a date.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Final
from urllib.parse import unquote, urlsplit

from debate_core.domain.enums import DatePrecision

__all__ = [
    "WHOLE_DAY",
    "StatedDate",
    "address_date",
    "agrees_with",
    "days_written_in",
    "parse_stated_date",
    "period_of",
    "says_the_period",
]


@dataclass(frozen=True, slots=True)
class StatedDate:
    """A publication date as a page states it: the instant in UTC, and the calendar day it names.

    The two differ for a time late in the day west of UTC: "2026-09-14T22:30:00-04:00" is 02:30 UTC
    on the 15th, but the page names the 14th, and the 14th is what a cite should print.
    """

    moment: datetime
    calendar_date: date


_MONTHS: Final = {
    name: number
    for number, names in enumerate(
        (
            ("january", "jan"), ("february", "feb"), ("march", "mar"), ("april", "apr"), ("may",),
            ("june", "jun"), ("july", "jul"), ("august", "aug"), ("september", "sep", "sept"),
            ("october", "oct"), ("november", "nov"), ("december", "dec"),
        ),
        start=1,
    )
    for name in names
}  # fmt: skip
_ISO_DATE: Final = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
_ISO_DATETIME: Final = re.compile(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}.*")
_SLASHED_DATE: Final = re.compile(r"(\d{4})/(\d{1,2})/(\d{1,2})")
_MONTH_DAY_YEAR: Final = re.compile(r"([A-Za-z]+)\.?\s+(\d{1,2}),?\s+(\d{4})")
_DAY_MONTH_YEAR: Final = re.compile(r"(\d{1,2})\s+([A-Za-z]+)\.?,?\s+(\d{4})")

_MONTH: Final = rf"(?P<month>{'|'.join(sorted(_MONTHS, key=len, reverse=True))})\.?"
_YEAR: Final = r"(?P<year>(?:19|20)\d\d)"
_DAY: Final = r"(?P<day>\d{1,2})(?:st|nd|rd|th)?"
_WHOLE_DAYS: Final = tuple(
    re.compile(rf"(?<![\w/-]){form}(?![\w/-])", re.IGNORECASE)
    for form in (
        rf"{_MONTH}\s+{_DAY},?\s+{_YEAR}",
        rf"{_DAY}\s+{_MONTH},?\s+{_YEAR}",
        rf"{_YEAR}-(?P<number>\d\d)-(?P<day>\d\d)(?:[T ]\d\d:\d\d[\d:.]*(?:Z|[+-]\d\d:?\d\d)?)?",
    )
)
WHOLE_DAY: Final = (
    r"(?:(?:{month})\.?\s+\d{{1,2}}(?:st|nd|rd|th)?,?\s+\d{{4}}|"
    r"\d{{1,2}}(?:st|nd|rd|th)?\s+(?:{month})\.?,?\s+\d{{4}}|(?:19|20)\d\d-\d\d-\d\d)"
).format(month="|".join(sorted(_MONTHS, key=len, reverse=True)))
"""A regular expression for one whole day in words, or as year, month and day, in any case of letters."""

_IN_NUMBERS: Final = re.compile(r"(?<!\d)(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})(?!\d)")
_RUN_TOGETHER: Final = re.compile(r"(?<!\d)((?:19|20)\d\d)(\d\d)(\d\d)(?:\d{6})?(?!\d)")
_YEAR_MONTH_DAY: Final = re.compile(r"(?<!\d)((?:19|20)\d\d)[/-](\d{1,2})[/-](\d{1,2})(?!\d)")
_YEAR_MONTH: Final = re.compile(r"(?<!\d)((?:19|20)\d\d)[/-](\d{1,2})(?!\d)")
_MONTH_YEAR: Final = re.compile(rf"\b{_MONTH},?\s+{_YEAR}\b", re.IGNORECASE)
_YEAR_ALONE: Final = re.compile(rf"(?<!\d){_YEAR}(?!\d)")
_WITH_A_ZONE: Final = re.compile(r"\d\d:\d\d.*(?:Z|[+-]\d\d:?\d\d)$", re.IGNORECASE)

_ADDRESS_DAY: Final = re.compile(
    r"(?:^|/)((?:19|20)\d\d)[/-](\d{1,2}|[a-z]{3,9})[/-](\d{1,2})(?=$|[/_-])", re.IGNORECASE
)
_ADDRESS_MONTH: Final = re.compile(r"(?:^|/)((?:19|20)\d\d)[/-](\d{1,2}|[a-z]{3,9})(?=$|/)", re.IGNORECASE)
_ADDRESS_YEAR: Final = re.compile(r"(?:^|/)((?:19|20)\d\d)(?=$|/)")


def parse_stated_date(text: str) -> StatedDate | None:
    """The date `text` states, or `None` when it states no whole date.

    Accepts an ISO 8601 date or date-time (with an offset, `Z`, or none, when only its day is kept),
    `YYYY/MM/DD`, and a month written out or abbreviated ("March 3, 2026", "Sept. 14, 2026",
    "3 March 2026"). A year or a month alone is no date: it would need a day the page never stated.
    Nor is an all-number date with the day first or the month first, which cannot be told apart.
    """
    stripped = text.strip()
    if _ISO_DATETIME.fullmatch(stripped):
        try:
            stated = datetime.fromisoformat(stripped)
        except ValueError:
            return None
        if stated.tzinfo is None:
            return _whole_day(stated.date())
        return StatedDate(stated.astimezone(UTC), stated.date())
    if match := _ISO_DATE.fullmatch(stripped) or _SLASHED_DATE.fullmatch(stripped):
        return _day(int(match[1]), int(match[2]), int(match[3]))
    if match := _MONTH_DAY_YEAR.fullmatch(stripped):
        month = _MONTHS.get(match[1].lower())
        return None if month is None else _day(int(match[3]), month, int(match[2]))
    if match := _DAY_MONTH_YEAR.fullmatch(stripped):
        month = _MONTHS.get(match[2].lower())
        return None if month is None else _day(int(match[3]), month, int(match[1]))
    return None


def _day(year: int, month: int, day: int) -> StatedDate | None:
    stated = _date(year, month, day)
    return None if stated is None else _whole_day(stated)


def _whole_day(day: date) -> StatedDate:
    return StatedDate(datetime(day.year, day.month, day.day, tzinfo=UTC), day)


def _date(year: int, month: int, day: int) -> date | None:
    try:
        return date(year, month, day)
    except ValueError:
        return None


def days_written_in(text: str) -> tuple[date, ...]:
    """The whole days `text` holds with the month in words, or as year, month and day, once each."""
    return tuple(dict.fromkeys(_days(text)))


def _days(text: str) -> Iterator[date]:
    for form in _WHOLE_DAYS:
        for match in form.finditer(text):
            parts = match.groupdict()
            month = int(parts["number"]) if "number" in parts else _MONTHS[parts["month"].lower()]
            if (day := _date(int(parts["year"]), month, int(parts["day"]))) is not None:
                yield day


def agrees_with(statement: str, day: date) -> bool | None:
    """Whether `statement`, a date in any form, may mean `day`; None when it states no date.

    A form that reads two ways, "4/8/2016", agrees with either day. One that states only a month or a year
    agrees with every day in it. A time with its zone may fall on the day beside the one its page prints.
    """
    if (stated := parse_stated_date(statement)) is not None:
        spare = timedelta(days=1 if _WITH_A_ZONE.search(statement.strip()) else 0)
        return any(abs(one - day) <= spare for one in (stated.calendar_date, stated.moment.date()))
    whole = set(days_written_in(statement))
    for match in _IN_NUMBERS.finditer(statement):
        first, second, year = int(match[1]), int(match[2]), int(match[3])
        whole |= {one for one in (_date(year, first, second), _date(year, second, first)) if one}
    for form in (_YEAR_MONTH_DAY, _RUN_TOGETHER):
        whole |= {one for m in form.finditer(statement) if (one := _date(*map(int, m.groups())))}
    if whole:
        return day in whole
    months = {(int(m[1]), int(m[2])) for m in _YEAR_MONTH.finditer(statement) if 1 <= int(m[2]) <= 12}
    months |= {(int(m["year"]), _MONTHS[m["month"].lower()]) for m in _MONTH_YEAR.finditer(statement)}
    if months:
        return (day.year, day.month) in months
    years = {int(match["year"]) for match in _YEAR_ALONE.finditer(statement)}
    return day.year in years if years else None


def period_of(statement: str) -> tuple[date, DatePrecision] | None:
    """The month or the year that is all `statement` says, at its first day; None when it says more, or
    less."""
    said = statement.strip()
    if match := _YEAR_MONTH.fullmatch(said):
        first = _date(int(match[1]), int(match[2]), 1)
    elif match := _MONTH_YEAR.fullmatch(said):
        first = date(int(match["year"]), _MONTHS[match["month"].lower()], 1)
    elif match := _YEAR_ALONE.fullmatch(said):
        return date(int(match["year"]), 1, 1), DatePrecision.YEAR
    else:
        return None
    return None if first is None else (first, DatePrecision.MONTH)


def says_the_period(text: str, first: date, precision: DatePrecision, *, in_numbers: bool = False) -> bool:
    """Whether `text` holds the month, or the year, that begins on `first`, alone or in a whole day. With
    `in_numbers`, a day in a form that reads two ways, "9.03.2023", holds either month."""
    if precision is DatePrecision.YEAR:
        return any(int(match["year"]) == first.year for match in _YEAR_ALONE.finditer(text))
    wanted = (first.year, first.month)
    return (
        any((int(match[1]), int(match[2])) == wanted for match in _YEAR_MONTH.finditer(text))
        or any(
            (int(match["year"]), _MONTHS[match["month"].lower()]) == wanted
            for match in _MONTH_YEAR.finditer(text)
        )
        or any((day.year, day.month) == wanted for day in _days(text))
        or (
            in_numbers
            and any(
                int(match[3]) == first.year and first.month in (int(match[1]), int(match[2]))
                for match in _IN_NUMBERS.finditer(text)
            )
        )
    )


def address_date(url: str) -> str | None:
    """The day, the month or the year that the path of `url` states, for :func:`agrees_with`; None when none.

    Folders ("/2026/05/04/", "/2026/may/04/", "/2026/05/", "/2026/"), a folder that begins with a whole day
    ("/2026-05-04-silt"), eight digits together, and a day in words ("/silt-may-4-2026"). A year among a
    title's words ("/the-2024-vote") is about the title, and is not read.
    """
    path = unquote(urlsplit(url).path)
    if match := _ADDRESS_DAY.search(path):
        month = _month_number(match[2])
        if month is not None and (day := _date(int(match[1]), month, int(match[3]))) is not None:
            return day.isoformat()
    if (match := _RUN_TOGETHER.search(path)) and (day := _date(*map(int, match.groups()))) is not None:
        return day.isoformat()
    if days := days_written_in(re.sub(r"[/_-]+", " ", path)):
        return days[0].isoformat()
    if match := _ADDRESS_MONTH.search(path):
        month = _month_number(match[2])
        if month is not None:
            return f"{match[1]}-{month:02d}"
    if match := _ADDRESS_YEAR.search(path):
        return match[1]
    return None


def _month_number(said: str) -> int | None:
    number = int(said) if said.isdigit() else _MONTHS.get(said.lower(), 0)
    return number if 1 <= number <= 12 else None
