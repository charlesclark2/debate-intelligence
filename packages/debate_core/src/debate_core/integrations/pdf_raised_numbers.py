"""The raised numbers of a PDF: which are powers, and which nobody can tell (v1-e09-t77).

A PDF says only where a number stands and how big it is. So the rules a web page has
(:mod:`~debate_core.integrations.raised_numbers`) come first, with what a number stands after and the count
its document's notes keep, and a second set, stricter, decides what is written:

* **a power**, written "10^8", only when the document settles it (:meth:`_PdfReading._is_settled`). The rule
  was read against 38 real PDFs with 3,741 raised numbers: it writes 52 and none is a note;
* **a note**, an ordinal's ending or a unit is left alone;
* **anything else** after a number, a bracket, a symbol or a letter is left as it is, and named. A power that
  nobody can tell from a note is one of these. It costs a warning; a wrong power would cost a wrong card.
"""

from __future__ import annotations

import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import pairwise
from typing import Final

from debate_core.integrations.document_marks import Mark, MarkKind
from debate_core.integrations.pdf_runs import TextRun
from debate_core.integrations.raised_numbers import RAISED_BEFORE, After, RaisedReading, is_a_unit

__all__ = ["DocumentMark", "RaisedNumbers", "RaisedText", "read_raised_numbers"]

_LEAST_RAISED: Final = 0.12
_MOST_RAISED: Final = 0.85
"""How far above the text before it a raised number's line is, in that text's type size."""
_SMALLER: Final = 0.9
_LEAST_RAISED_IN_ONE_SIZE: Final = 0.3
_LEAST_LOWERED: Final = 0.05
_MOST_LOWERED: Final = 0.5
_ONE_BASELINE: Final = 0.1
_LONGEST_LINE: Final = 300
_ZERO_WIDTH: Final = re.compile("[\u200b-\u200d\u2060\ufeff\u00ad]")

_NOTES_IN_A_LIST: Final = re.compile(r"\d{1,4}(?:\s?[,;\u2013-]\s?\d{1,4})+,?|\d{1,4},")
"""Two notes at one place, or a range of them: "4,115" and "3-5"."""
_THOUSANDS: Final = re.compile(r"\d{1,3}(?:,\d{3})+")
_SIGNED: Final = re.compile(r"[-+\u2212\u2013]\d{1,4}")
_PLAIN: Final = re.compile(r"[0-9]{1,4}")
_GARBLED: Final = re.compile(r"[%\"!$&#]+")
"""What a formula's font may give for a raised 2 or n: its letters are drawings, and the PDF misnames them."""
_TEN_ALONE: Final = re.compile(
    "(?:^|[\\s(\\[\u00d7x*\u00b7\u22c5~\u2248<>\u2264\u2265=$\u20ac\u00a3\u201c\"\u2018'a-z])10\\Z"
)
"""Ten, and not the end of a name, a range or a fraction: "G10", "5-10" and "7/10"."""
_A_DECIMAL_ALONE: Final = re.compile("(?:^|[\\s(\\[\u00d7*\u00b7\u22c5~\u2248<>\u2264\u2265=])\\d*\\.\\d+\\Z")
_BEFORE_A_NOTE: Final = frozenset({After.WORDS, After.NOTHING, After.NOT_RAISED, After.BRACKET})
_COUNTS_UP: Final = 0.8
"""The share of a document's notes that must follow the one before, before its count says anything."""
_NEAR_THE_COUNT: Final = 5


@dataclass(frozen=True, slots=True)
class DocumentMark:
    """A mark, and which of its page's characters it stands for."""

    page: int
    """By position in the document, from 0."""
    start: int
    stop: int
    mark: Mark


@dataclass(slots=True)
class _Raised:
    """A :class:`~debate_core.integrations.raised_numbers.RaisedText` of a PDF, which marks no note."""

    page: int
    start: int
    """Where it stands in the whole document's text."""
    text: str
    is_apart: bool
    """Whether there is a space, or the end of a line, between it and what it is raised above."""
    is_out_of_place: bool
    """Whether it stands after a lowered text, or is drawn back over the text before it. Some PDFs draw a
    line's notes when the line is done, so what comes before one here is not what it is raised above."""
    line: str = ""
    following: str = ""
    is_marked: bool = False
    is_in_a_formula: bool = False
    has_a_lowered_number: bool = False


@dataclass(frozen=True, slots=True)
class RaisedText:
    """Anything raised above its line, by its page's characters."""

    start: int
    text: str
    may_be_a_note: bool
    """False for a power, and after what a formula raises: 10, a sum, a symbol, a letter, a sign, a number."""


@dataclass(frozen=True, slots=True)
class RaisedNumbers:
    marks: tuple[DocumentMark, ...]
    """One for each raised number of the document that is a power or may be one, in reading order."""
    texts: tuple[tuple[RaisedText, ...], ...]
    """Everything raised, by page, in reading order (v1-e09-t53)."""


def read_raised_numbers(pages: Sequence[Sequence[TextRun]]) -> RaisedNumbers:
    reading = _PdfReading(pages)
    return RaisedNumbers(tuple(reading.marks()), tuple(reading.texts()))


class _PdfReading:
    def __init__(self, pages: Sequence[Sequence[TextRun]]) -> None:
        self._pages = ["".join(run.text for run in runs) for runs in pages]
        self._page_starts = [0]
        for text in self._pages:
            self._page_starts.append(self._page_starts[-1] + len(text))
        self._text = "".join(self._pages)
        self._raised = list(self._raised_texts(pages))
        self._give_each_its_line()
        self._rules = RaisedReading(self._raised)
        notes = [
            _note_numbers(one.text) if after is After.WORDS else []
            for one, after in zip(self._raised, self._rules.after, strict=True)
        ]
        self._note_before = _nearest(notes, last=True)
        self._note_after = _nearest(notes[::-1], last=False)[::-1]
        numbers = [number for note in notes for number in note]
        steps = [following in {before, before + 1, 1} for before, following in pairwise(numbers)]
        self._notes_count_up = sum(steps) >= _COUNTS_UP * len(steps)

    def marks(self) -> Iterator[DocumentMark]:
        for at, one in enumerate(self._raised):
            is_power = self._is_a_power(at, one)
            if is_power is not None:
                written = f"^{one.text}" if is_power else None
                start = one.start - self._page_starts[one.page]
                mark = Mark(MarkKind.RAISED_NUMBER, written, (), len(one.text), on_page=one.text)
                yield DocumentMark(one.page, start, start + len(one.text), mark)

    def texts(self) -> list[tuple[RaisedText, ...]]:
        found: list[list[RaisedText]] = [[] for _ in self._pages]
        for at, one in enumerate(self._raised):
            may_be_a_note = self._rules.after[at] in _BEFORE_A_NOTE and self._is_a_power(at, one) is not True
            start = one.start - self._page_starts[one.page]
            found[one.page].append(RaisedText(start, one.text, may_be_a_note))
        return [tuple(on_page) for on_page in found]

    # ----------------------------------------------------------------------------------------
    # Finding them
    # ----------------------------------------------------------------------------------------

    def _raised_texts(self, pages: Sequence[Sequence[TextRun]]) -> Iterator[_Raised]:
        position = 0
        for page, runs in enumerate(pages):
            base: TextRun | None = None
            """The last text on the line itself: what a raised one is above."""
            line_start = 0.0
            raised: tuple[_Raised, TextRun] | None = None
            is_after_a_lowered_text = False
            for run in runs:
                text = run.text.strip()
                start = position + len(run.text) - len(run.text.lstrip())
                position += len(run.text)
                if not text:
                    continue
                touches = start > 0 and not self._text[start - 1].isspace()
                if base is None or not _is_raised(run, base, line_start, touches=touches):
                    if raised is not None:
                        yield raised[0]
                        raised = None
                    is_after_a_lowered_text = base is not None and _is_lowered(run, base)
                    if not is_after_a_lowered_text:
                        goes_on = base is not None and _is_on_its_line(run, base)
                        line_start = min(line_start, run.along) if goes_on else run.along
                        base = run
                elif (
                    raised is not None
                    and touches
                    and abs(run.above - raised[1].above) < _ONE_BASELINE * base.size
                ):
                    raised[0].text += text  # "1" and "6", or "-" and "16", drawn one by one
                else:
                    if raised is not None:
                        yield raised[0]
                    is_out_of_place = is_after_a_lowered_text or run.along < base.along
                    raised = _Raised(page, start, text, not touches, is_out_of_place), run
                    is_after_a_lowered_text = False
            if raised is not None:
                yield raised[0]

    def _give_each_its_line(self) -> None:
        before: list[_Raised] = []
        for one in self._raised:
            pieces: list[str] = []
            at = max(0, one.start - _LONGEST_LINE)
            before = [earlier for earlier in before if earlier.start >= at]
            for earlier in before:
                pieces += [self._text[at : earlier.start], RAISED_BEFORE]
                at = earlier.start + len(earlier.text)
            pieces.append(self._text[at : one.start])
            line = _ZERO_WIDTH.sub("", "".join(pieces)).replace("\n", " ")
            one.line = line.rstrip() if one.is_apart else line
            stop = one.start + len(one.text)
            one.following = self._text[stop : stop + _LONGEST_LINE]
            before.append(one)

    # ----------------------------------------------------------------------------------------
    # Judging one
    # ----------------------------------------------------------------------------------------

    def _is_a_power(self, at: int, one: _Raised) -> bool | None:
        """True, or False for one to name; None for a note, and for one to leave alone."""
        after = self._rules.after[at]
        if _is_a_list_of_notes(one.text):
            return False if after in {After.TEN, After.NUMBER, After.SUM, After.SYMBOL} else None
        if _GARBLED.fullmatch(one.text) and after in {After.SUM, After.BRACKET}:
            return False
        may_be = self._rules.is_a_power(at)
        if (
            may_be is None
            and after not in {After.WORDS, After.NOTHING}
            and one.text.isdigit()
            and self._count_goes_on_without_it(at)
            and not is_a_unit(one)
        ):
            may_be = False
        if may_be is None or (
            one.is_apart and not (_PLAIN.fullmatch(one.text) or _SIGNED.fullmatch(one.text))
        ):
            return None
        return self._is_settled(at, one, after)

    def _count_goes_on_without_it(self, at: int) -> bool:
        """Whether the notes on both sides of it are one apart, so that it is not on their count."""
        before = self._note_before[at]
        return self._notes_count_up and before is not None and self._note_after[at] == before + 1

    def _is_settled(self, at: int, one: _Raised, after: After) -> bool:
        """Whether the document leaves no way for it to be a note."""
        if one.is_apart or one.is_out_of_place:
            return False
        if not (
            after in {After.SUM, After.SYMBOL}
            or (after is After.TEN and _TEN_ALONE.search(one.line))
            or (after is After.NUMBER and _A_DECIMAL_ALONE.search(one.line))
        ):
            return False
        if _SIGNED.fullmatch(one.text):
            return True
        if _PLAIN.fullmatch(one.text) is None or int(one.text) < 2 or not self._notes_count_up:
            return False
        number = int(one.text)
        if self._opens_a_line_nearby(one.page, number):
            return False
        return self._count_goes_on_without_it(at) or not self._is_near_the_count(at, number)

    def _is_near_the_count(self, at: int, number: int) -> bool:
        before, after = self._note_before[at], self._note_after[at]
        return (
            (before is not None and after is not None and before < number < after)
            or (before is not None and before < number <= before + _NEAR_THE_COUNT)
            or (after is not None and after - _NEAR_THE_COUNT <= number < after)
        )

    def _opens_a_line_nearby(self, page: int, number: int) -> bool:
        """Whether a line on its page or the next opens with the number, as a note's own text does."""
        opens = re.compile(rf"(?m)^[ \t]*{number}(?![\d,.]*\d)")
        return any(opens.search(text) for text in self._pages[page : page + 2])


def _is_on_its_line(run: TextRun, base: TextRun) -> bool:
    return (
        run.runs_as(base.direction)
        and abs(run.above - base.above) < 0.01 * base.size
        and abs(run.size - base.size) < 0.01 * base.size
    )


def _is_raised(run: TextRun, base: TextRun, line_start: float, *, touches: bool) -> bool:
    if not run.runs_as(base.direction) or run.along < line_start:
        return False
    up = (run.above - base.above) / base.size if base.size else 0.0
    if not _LEAST_RAISED < up < _MOST_RAISED:
        return False
    return run.size <= _SMALLER * base.size or (
        run.size <= 1.05 * base.size and up >= _LEAST_RAISED_IN_ONE_SIZE and touches
    )


def _is_lowered(run: TextRun, base: TextRun) -> bool:
    down = (base.above - run.above) / base.size if base.size else 0.0
    return (
        run.runs_as(base.direction)
        and run.size < _SMALLER * base.size
        and _LEAST_LOWERED < down < _MOST_LOWERED
    )


def _is_a_list_of_notes(text: str) -> bool:
    return _NOTES_IN_A_LIST.fullmatch(text) is not None and _THOUSANDS.fullmatch(text) is None


def _note_numbers(text: str) -> list[int]:
    if not (_PLAIN.fullmatch(text) or _is_a_list_of_notes(text)):
        return []
    return [int(number) for number in re.findall(r"[0-9]{1,4}", text)]


def _nearest(notes: Sequence[Sequence[int]], *, last: bool) -> list[int | None]:
    """For each place, the number of the nearest note before it: the last of a list, or the first."""
    seen: int | None = None
    found: list[int | None] = []
    for note in notes:
        found.append(seen)
        if note:
            seen = note[-1] if last else note[0]
    return found
