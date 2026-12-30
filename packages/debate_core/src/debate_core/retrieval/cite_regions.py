"""The numbered regions of a source `cite.choose` reads an author, and the quals, from (`v1-e09-t20`).

A cite's author and quals are on the page, not in its metadata: in a byline, an author bio, a sentence
that names the author ("Jane Smith is a senior fellow at ..."), or at the end of the article's text.
:func:`cite_regions` cuts those parts of a source into a few short regions, in this order:

1. each **byline**'s text, then what the caller found by rule (`found`, `v1-e09-t42`): the lines **under
   the title** and each passage **about** one author, with the author's name on it
   (:mod:`debate_core.retrieval.author_notes`), then each **bio**'s
   (:class:`~debate_core.retrieval.citation_harvest.PageText`);
2. a **mention**: about :data:`MENTION_RADIUS` characters either side of the first place the page's
   visible text names each candidate author's surname, as a whole word;
3. the **closing** paragraphs of the snapshot's text, its last :data:`EDGE_PARAGRAPHS`; for a document
   with no page (a PDF), its **opening** paragraphs first, where a paper names its authors.

Each region is at most :data:`MAX_REGION_CHARS` characters, cut at a word; a region whose text an
earlier one already holds is left out; at most :data:`MAX_REGIONS` are kept, and a region that would
take the regions past :data:`MAX_REGION_CHARACTERS` in all is left out. So one call reads about a page
of text, whatever the source's length.

The regions are what the model is shown. It answers region numbers and the names and quals it read
there; :mod:`debate_core.application.cite_choice` checks every name against its region, and every word of
the quals against what the regions they cite say about that author.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, replace
from enum import StrEnum
from typing import Final

from debate_core.retrieval.citation_harvest import PageText

__all__ = [
    "EDGE_PARAGRAPHS",
    "LINE_BREAK",
    "MAX_REGIONS",
    "MAX_REGION_CHARACTERS",
    "MAX_REGION_CHARS",
    "MENTION_RADIUS",
    "CiteRegion",
    "LinkedPage",
    "RegionKind",
    "cite_regions",
    "surname_of",
]

MAX_REGIONS: Final = 14
MAX_REGION_CHARS: Final = 1200
MAX_REGION_CHARACTERS: Final = 9000
MENTION_RADIUS: Final = 400
EDGE_PARAGRAPHS: Final = 3
LINE_BREAK: Final = " / "
"""Between two of the page's lines in an `UNDER_TITLE` region."""

_NAME_SUFFIXES: Final = frozenset({"jr", "sr", "ii", "iii", "iv", "phd", "md"})


class RegionKind(StrEnum):
    """Which part of the source a region is."""

    BYLINE = "byline"
    UNDER_TITLE = "under the title"
    ABOUT = "about"
    BIO = "bio"
    MENTION = "mention"
    OPENING = "opening"
    CLOSING = "closing"


class LinkedPage(StrEnum):
    """What a page beyond the source is, which says when a role read on it was held (`v1-e09-t52`)."""

    AUTHORS_OWN = "the author's own page"
    FULL_TEXT = "the paper's full text"


@dataclass(frozen=True, slots=True)
class CiteRegion:
    """One region: the part of the source it is, and its text, every whitespace run one space."""

    kind: RegionKind
    text: str
    about: str | None = None
    """The one author an `ABOUT` region is about, as the cite or the page names them."""
    page: str | None = None
    """The address the text was read from, when that is not the source itself."""
    linked: LinkedPage | None = None
    """What :attr:`page` is. Never shown to the model."""
    hidden: bool = False
    """Whether an `ABOUT` region is the page's JSON-LD, which no reader sees. Never shown to the model."""
    headings: tuple[tuple[str, int], ...] = ()
    """The page's headings and their ranks, for an `UNDER_TITLE` region. Never shown to the model: they tell a
    label under a name from a role (`v1-e09-t101`)."""


def surname_of(name: str) -> str | None:
    """The surname a mention is found by: the last word of "Jane Smith", the first of "Smith, Jane";
    None for a name with no word of two letters or more there."""
    before, comma, _ = name.partition(",")
    words = [word.strip(".") for word in before.split()]
    words = [word for word in words if word.lower() not in _NAME_SUFFIXES]
    if not words:
        return None
    surname = words[0] if comma and len(words) == 1 else words[-1]
    return surname if sum(character.isalpha() for character in surname) >= 2 else None


def cite_regions(
    page: PageText | None,
    paragraphs: Sequence[str],
    names: Iterable[str],
    *,
    found: Sequence[CiteRegion] = (),
) -> tuple[CiteRegion, ...]:
    """The regions of a source: see the module docstring. `page` is None for a document that is not
    HTML; `paragraphs` are the snapshot's paragraphs, in order; `names` are every candidate author's;
    `found` are the regions the caller read by rule."""
    texts = [_one_line(text) for text in paragraphs]
    visible = page.visible if page is not None else " ".join(texts)
    kept: list[CiteRegion] = []
    total = 0
    for region in _every_region(page, texts, visible, names, found):
        text = _cut(region.text, MAX_REGION_CHARS)
        if not text or (region.about is None and any(text in other.text for other in kept)):
            continue
        if total + len(text) > MAX_REGION_CHARACTERS:
            continue
        kept.append(replace(region, text=text))
        total += len(text)
        if len(kept) == MAX_REGIONS:
            break
    return tuple(kept)


def _every_region(
    page: PageText | None,
    texts: Sequence[str],
    visible: str,
    names: Iterable[str],
    found: Sequence[CiteRegion],
) -> Iterator[CiteRegion]:
    """Every region the source offers, in order, before any is cut or left out."""
    if page is not None:
        yield from (CiteRegion(RegionKind.BYLINE, _one_line(text)) for text in page.bylines)
    yield from found
    if page is not None:
        yield from (CiteRegion(RegionKind.BIO, _one_line(text)) for text in page.bios)
    surnames = dict.fromkeys(surname for name in names if (surname := surname_of(name)) is not None)
    for surname in surnames:
        if (window := _mention(visible, surname)) is not None:
            yield CiteRegion(RegionKind.MENTION, window)
    if page is None:
        yield from (CiteRegion(RegionKind.OPENING, text) for text in texts[:EDGE_PARAGRAPHS])
    yield from (CiteRegion(RegionKind.CLOSING, text) for text in texts[-EDGE_PARAGRAPHS:])


def _mention(visible: str, surname: str) -> str | None:
    """About :data:`MENTION_RADIUS` characters either side of the first whole-word `surname`, cut at words."""
    found = re.search(rf"(?<!\w){re.escape(surname)}(?!\w)", visible)
    if found is None:
        return None
    start = max(0, found.start() - MENTION_RADIUS)
    end = min(len(visible), found.end() + MENTION_RADIUS)
    if start > 0 and not visible[start - 1].isspace():
        space = visible.find(" ", start, found.start())
        start = space + 1 if space != -1 else found.start()
    if end < len(visible) and not visible[end].isspace():
        space = visible.rfind(" ", found.end(), end)
        end = space if space != -1 else found.end()
    return visible[start:end].strip()


def _cut(text: str, limit: int) -> str:
    """`text`, or as many of its first words as fit in `limit` characters."""
    if len(text) <= limit:
        return text
    space = text.rfind(" ", 0, limit + 1)
    return text[:space].rstrip() if space > 0 else text[:limit]


def _one_line(text: str) -> str:
    return " ".join(text.split())
