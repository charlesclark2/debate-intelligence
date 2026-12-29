"""The one DOI a PDF's first page states, and whether a registered work is that PDF's (v1-e09-t88).

A first page may state its own DOI, or that of a work it cites. Two rules of the PM's (2026-12-28) tell them
apart, and both must hold:

* **It is the only one on the page**, outside the footnotes and the reference list. :func:`read_page_doi`
  takes no other. One that another word runs into ("Quell10.5555/silt") is a slip of the page's text and is
  passed over.
* **The registered work is the page's own**, by :meth:`PageDoi.is_of`: its title is the page's title, whole,
  and the surname of one of its authors stands on the page outside the title.

The page's title is a run of lines in larger type than the text, whole, or the title its cover sheet states.
"""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace
from itertools import pairwise
from typing import Final

from debate_core.retrieval.identifiers import detect_identifiers
from debate_core.retrieval.page_title import letters, without_accents
from debate_core.retrieval.pdf_layout import PositionedLine

__all__ = ["PageDoi", "own_lines", "read_page_doi"]

_OPENS_THE_REFERENCES: Final = re.compile(
    r"\W*(?:\d+\.?\s*)?(?:references(?:\s+and\s+notes)?|bibliography|works\s+cited|literature\s+cited|(?:end)?notes)\W*",
    re.IGNORECASE,
)
_RUN_INTO: Final = re.compile(r"(?<=[^\W_])(?<!doi)10\.\d{4,9}/\S*", re.IGNORECASE)
_NOTHING_BUT_A_DOI: Final = re.compile(r"(?:https?://)?(?:dx\.)?(?:doi\.org/|doi\b)|[\W\d_]", re.IGNORECASE)
_ONE_SIZE: Final = 0.05
_A_GAP: Final = 2.2


@dataclass(frozen=True, slots=True)
class _Title:
    text: str
    elsewhere: str
    """What the page says outside it."""


@dataclass(frozen=True, slots=True)
class PageDoi:
    """The one DOI a first page states."""

    doi: str
    titles: tuple[_Title, ...] = ()
    """What may be the page's title."""

    def is_of(self, title: str | None, surnames: Sequence[str]) -> bool:
        """Whether the work registered as `title` by people with `surnames` is the page's own."""
        wanted = letters(title or "")
        return bool(wanted) and any(
            letters(shown.text) == wanted and any(_names(shown.elsewhere, surname) for surname in surnames)
            for shown in self.titles
        )

    def with_the_covers_title(self, title: str | None) -> PageDoi:
        """With the title the page's cover sheet states as one more, which stands among its other words."""
        if title is None:
            return self
        everything = " ".join((self.titles[0].text, self.titles[0].elsewhere)) if self.titles else ""
        return replace(self, titles=(*self.titles, _Title(title, _without(everything, title))))


def own_lines(lines: Sequence[PositionedLine], footnotes: frozenset[int]) -> dict[int, PositionedLine]:
    """`lines`, by their places, without the `footnotes` and what is under the heading of a reference list."""
    kept: dict[int, PositionedLine] = {}
    for at, line in enumerate(lines):
        if _OPENS_THE_REFERENCES.fullmatch(line.text):
            break
        if at not in footnotes:
            kept[at] = line
    return kept


def read_page_doi(
    lines: Sequence[PositionedLine], footnotes: frozenset[int], may_be_footnotes: frozenset[int]
) -> PageDoi | None:
    """The only DOI that a first page's :func:`own_lines` state; None for none or several.

    What may be a footnote counts as one here, unless it is a DOI alone: a journal sets its own at a page's
    foot.
    """
    dois = {
        doi
        for at, line in own_lines(lines, footnotes).items()
        if at not in may_be_footnotes or _is_a_doi_alone(line.text)
        for doi in detect_identifiers(_RUN_INTO.sub(" ", line.text)).dois
    }
    return PageDoi(dois.pop(), tuple(_titles(lines))) if len(dois) == 1 else None


def _is_a_doi_alone(text: str) -> bool:
    dois = detect_identifiers(text).dois
    rest = text.casefold()
    for doi in dois:
        rest = rest.replace(doi, "")
    return bool(dois) and not _NOTHING_BUT_A_DOI.sub("", rest)


def _titles(page: Sequence[PositionedLine]) -> Iterator[_Title]:
    """Each run of lines in one size larger than the text's, and each with the run under it: a subtitle."""
    lines = [line for line in page if line.text.strip()]
    sizes: Counter[float] = Counter()
    for line in lines:
        sizes[_size(line)] += len(line.text)
    text_size = max(sizes, key=lambda size: (sizes[size], size), default=0.0)
    runs: list[list[int]] = []
    for at, line in enumerate(lines):
        if _size(line) <= text_size * (1 + _ONE_SIZE):
            continue
        above = lines[at - 1]
        goes_on = (
            bool(runs)
            and runs[-1][-1] == at - 1
            and abs(_size(above) - _size(line)) <= _ONE_SIZE * _size(line)
            and abs(above.y - line.y) <= _A_GAP * _size(line)
        )
        if goes_on:
            runs[-1].append(at)
        else:
            runs.append([at])
    with_the_next = [[*run, *below] for run, below in pairwise(runs) if below[0] == run[-1] + 1]
    # A page set in one size shows no title, and its words are kept for a cover sheet's.
    for run in (*runs, *with_the_next, []):
        yield _Title(
            " ".join(_without_marks(lines[at]) for at in run),
            " ".join(line.text for at, line in enumerate(lines) if at not in run),
        )


def _size(line: PositionedLine) -> float:
    return line.font_size if line.main_size is None else line.main_size


def _without_marks(line: PositionedLine) -> str:
    """A title's line without the raised mark of a note."""
    text = line.text
    for piece in reversed(line.raised):
        text = text[: piece.start] + text[piece.stop :]
    return text


def _names(text: str, surname: str) -> bool:
    """Whether `text` has `surname` as a name: with a capital, since "Reed" is a plant as well."""
    found = re.finditer(
        rf"(?<!\w){re.escape(without_accents(surname))}(?!\w)", without_accents(text), re.IGNORECASE
    )
    return any(not match[0].islower() for match in found)


def _without(text: str, title: str) -> str:
    """`text` without each place where it says `title`."""
    words = [re.escape(word) for word in without_accents(title).split()]
    return re.sub(r"\s+".join(words), " ", without_accents(text), flags=re.IGNORECASE) if words else text
