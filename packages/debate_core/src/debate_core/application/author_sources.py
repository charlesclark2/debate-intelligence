"""What the source, and a page it links to, say about a cite's authors, as regions for `cite.choose`
(v1-e09-t42).

:class:`AuthorSources` reads one retrieved source twice at most:

1. **The source itself.** The lines under its title, and each passage about one author
   (:func:`~debate_core.retrieval.author_notes.author_notes`), for the authors its metadata names and the
   ones it shows its reader. Most missing credentials are here, in an author bio. A PDF's first footnotes are
   read with it when the snapshot leaves them out (`v1-e09-t53`): an author's note is one of them. So is what
   its first pages print with the author's name, and that is the author's alone (`v1-e09-t102`).
2. **One page it links to, only when no passage above states an author's role**, or the only one that does is
   a bio the page cuts off at its own "Read more" (`v1-e09-t52`), and no metadata states a credential. That
   page is the author's, when the source links the author's own name to it on its own site; or the paper's
   full text, when the source is a paper's abstract page. Nothing else is ever read: no search for a name,
   and no page about anyone but the authors the source publishes.

## The limits on the second read (the PM's rulings, 2026-12-25)

At most :data:`MAX_LINKED_PAGES` pages and :data:`LINKED_PAGES_SECONDS` seconds in all, each asked for once,
through :class:`~debate_core.application.ports.cite_pages.CitePages`: a saved copy first, and otherwise the
article fetcher's own robots, address, size and pacing rules. The answer must come from the same site as the
source (for a full text, as the link), and must name the author in full; only then is it used and saved. A
page that fails, is slow or is refused is left out, and the cite goes on without it.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from typing import Final

from debate_core.application.ports.cite_pages import CitePage, CitePages, CitePageUnavailable
from debate_core.application.snapshot_service import LoadedSnapshot
from debate_core.domain import Citation
from debate_core.domain.enums import CitationFieldSource
from debate_core.retrieval.author_notes import (
    MAX_NOTE_CHARS,
    AuthorNote,
    SourcePage,
    author_link,
    author_notes,
    bylined_names,
    full_text_link,
    names_in_full,
    read_page,
    states_role,
    under_the_title,
    unstated_words,
)
from debate_core.retrieval.citation_harvest import CitationCandidates, Harvested
from debate_core.retrieval.cite_regions import EDGE_PARAGRAPHS, CiteRegion, LinkedPage, RegionKind
from debate_core.retrieval.credential_dates import without_former_jobs
from debate_core.retrieval.joined_letters import plain_letters
from debate_core.retrieval.person_names import same_person
from debate_core.retrieval.printed_credentials import without_the_next_person
from debate_core.retrieval.writers_page import on_the_same_site

__all__ = [
    "LINKED_PAGES_SECONDS",
    "MAX_LINKED_PAGES",
    "AuthorSources",
    "FoundAuthors",
    "authors_without_credentials",
]

logger = logging.getLogger(__name__)

MAX_LINKED_PAGES: Final = 3
LINKED_PAGES_SECONDS: float = 15.0
MAX_AUTHORS_READ: Final = 6
"""How many people the source's passages are read for; a report may name a hundred."""
_NAMES_COMPARED: Final = 100
"""How many of a work's names are told apart; each is compared with every other."""
_NOTES_FOR_ONE: Final = 4
_NOTES_FOR_EACH: Final = 2
_BYLINE_RAW: Final = "the lines under the title"


@dataclass(frozen=True, slots=True)
class FoundAuthors:
    """What the reading adds to a choice: the candidates with the page's own byline, and the regions."""

    candidates: CitationCandidates
    regions: tuple[CiteRegion, ...]


class AuthorSources:
    """Reads what a source says about its authors; see the module docstring."""

    def __init__(self, cite_pages: CitePages | None) -> None:
        self._cite_pages = cite_pages

    async def read(
        self,
        source: LoadedSnapshot,
        url: str,
        citation: Citation,
        candidates: CitationCandidates,
        *,
        may_fetch: bool,
        line: Sequence[str] = (),
        signers: Sequence[str] = (),
    ) -> FoundAuthors:
        """The regions about the authors of `source`, which was read from `url`. `line` holds the names on its
        author line, and `signers` the people who sign it in a list, who are never offered as its authors
        (`v1-e09-t59`)."""
        text = source.normalized
        paragraphs = [" ".join(text.text[p.start : p.end].split()) for p in text.paragraphs]
        html = read_page(source.raw_bytes, content_type=source.snapshot.content_type, url=url)
        page = (
            html
            if html is not None
            else SourcePage((*filter(None, paragraphs), *_not_in(text.text, candidates.footnotes)))
        )
        cited = () if citation.authors_are_organizations else citation.authors.value or ()
        harvested = [name for candidate in candidates.authors for name in candidate.value]
        title = citation.title.value
        closing = paragraphs[-EDGE_PARAGRAPHS:]
        bylined = bylined_names(page, title, unnamed=not cited and not harvested, closing=closing)
        if signers:
            written = bylined_names(page, title, unnamed=False)
            bylined = tuple(name for name in bylined if name not in signers or name in written)
        bylined = _distinct((*bylined, *line))
        everyone = _distinct((*cited, *harvested, *bylined))
        people = everyone[:MAX_AUTHORS_READ]
        each = _NOTES_FOR_ONE if len(people) == 1 else _NOTES_FOR_EACH
        here = citation.publication.value
        for name in people:
            page = without_former_jobs(page, name, everyone, here=here)
        notes = {name: author_notes(page, name, everyone, closing=closing) for name in people}
        if html is None and candidates.printed_names is not None:
            notes = {
                name: _with_what_is_printed(name, found, candidates.printed_names.about(name, everyone))
                for name, found in notes.items()
            }
        regions = [_region(note) for name in people for note in notes[name][:each]]
        if not cited and html is not None and (lines := under_the_title(page, title)) is not None:
            regions.insert(0, CiteRegion(RegionKind.UNDER_TITLE, lines, headings=page.headings))
        if html is not None and not citation.author_credentials.is_present:
            published = _published(cited, bylined, people)
            silent = [name for name in published if not _says_what_they_do(notes.get(name, ()))]
            regions += await self._linked(html, url, silent, everyone, may_fetch=may_fetch)
        return FoundAuthors(_with_byline(candidates, cited, bylined), tuple(regions))

    async def _linked(
        self, page: SourcePage, url: str, silent: Sequence[str], everyone: Sequence[str], *, may_fetch: bool
    ) -> list[CiteRegion]:
        """What the author pages, or the full text, `page` links to say about its `silent` authors, who
        are at most :data:`MAX_LINKED_PAGES` (`_published`), so at most that many pages are asked for."""
        regions: list[CiteRegion] = []
        kind = LinkedPage.FULL_TEXT if full_text_link(page, url) is not None else LinkedPage.AUTHORS_OWN
        if self._cite_pages is None or not silent:
            return regions
        full_text = full_text_link(page, url)
        wanted: list[tuple[str, Sequence[str], str]] = []
        if full_text is not None:
            wanted.append((full_text, silent, full_text))
        else:
            for name in silent:
                address = author_link(page, name, url)
                if address is not None and all(address != other for other, _, _ in wanted):
                    wanted.append((address, (name,), url))
        try:
            async with asyncio.timeout(LINKED_PAGES_SECONDS):
                for address, names, site in wanted:
                    read = await self._page(address, names, site=site, may_fetch=may_fetch)
                    if read is None:
                        continue
                    each = _NOTES_FOR_ONE if len(names) == 1 else _NOTES_FOR_EACH
                    for name in names:
                        read = without_former_jobs(read, name, everyone)
                        notes = author_notes(read, name, everyone, their_own_page=full_text is None)
                        regions += [_region(note, page=address, linked=kind) for note in notes[:each]]
        except TimeoutError:
            _left_out("it took too long")
        return regions

    async def _page(
        self, address: str, names: Sequence[str], *, site: str, may_fetch: bool
    ) -> SourcePage | None:
        """The page at `address`, when it is on `site`'s site and names one of `names`; None otherwise."""
        assert self._cite_pages is not None
        saved = self._cite_pages.saved(address)
        if saved is not None and (read := _believed(saved, names, site)) is not None:
            return read
        if not may_fetch:
            return None
        try:
            fetched = await self._cite_pages.fetch(address, once=True)
        except CitePageUnavailable as failure:
            _left_out(failure.reason)
            return None
        read = _believed(fetched, names, site)
        if read is None:
            _left_out("it is on another site, or does not name the author in full")
            return None
        self._cite_pages.keep(fetched)
        return read


def _with_what_is_printed(
    name: str, notes: Sequence[AuthorNote], printed: Sequence[str]
) -> tuple[AuthorNote, ...]:
    """A PDF's `notes` about `name`, each without the next person's line, and what is `printed` with the name
    that they do not say. A role comes before an institution."""
    kept: list[AuthorNote] = []
    for note in notes:
        text = without_the_next_person(note.text)
        kept.append(note if text == note.text else replace(note, text=text, states_role=states_role(text)))
    said = "\n".join(note.text for note in kept)
    for text in sorted(printed, key=lambda text: not states_role(text)):
        if unstated_words(text, said):
            kept.append(AuthorNote(name, f"{name}, {text}"[:MAX_NOTE_CHARS], states_role(text)))
            said += f"\n{text}"
    return tuple(kept if len(kept) == len(notes) else sorted(kept, key=lambda note: not note.states_role))


def _says_what_they_do(notes: Sequence[AuthorNote]) -> bool:
    """Whether the source itself states an author's role, in a passage it shows whole. A bio that stops at the
    page's own "Read more" is not the whole bio, so the author's page is read as well (`v1-e09-t52`)."""
    stated = [note for note in notes if note.states_role]
    return bool(stated) and not any(note.is_cut_off for note in stated)


def _not_in(text: str, footnotes: Sequence[str]) -> list[str]:
    """The footnotes `text` does not hold, by their letters and digits: an older snapshot has them all, and
    may have a joined letter where a footnote read today has its plain ones (v1-e09-t95)."""
    held = _letters(text)
    return [note for note in footnotes if _letters(note) not in held]


def _letters(text: str) -> str:
    return "".join(character for character in plain_letters(text) if character.isalnum())


def _left_out(reason: str) -> None:
    logger.info("a page about a cite's author was not used", extra={"reason": reason})


def _believed(page: CitePage, names: Sequence[str], site: str) -> SourcePage | None:
    if not on_the_same_site(page.final_url or page.url, site):
        return None
    read = read_page(page.body, content_type=page.content_type, url=page.final_url or page.url)
    if read is None:
        return None
    said = "\n".join((*read.blocks, *(name for name, _ in read.people)))
    return read if any(names_in_full(name, said) for name in names) else None


def _region(note: AuthorNote, *, page: str | None = None, linked: LinkedPage | None = None) -> CiteRegion:
    return CiteRegion(
        RegionKind.ABOUT, note.text, about=note.about, page=page, linked=linked, hidden=note.is_hidden
    )


def _distinct(names: Iterable[str]) -> tuple[str, ...]:
    """The first names of `names`, each person once."""
    kept: list[str] = []
    for name in names:
        if len(kept) == _NAMES_COMPARED:
            break
        if not any(same_person(name, other) for other in kept):
            kept.append(name)
    return tuple(kept)


def _published(cited: Sequence[str], bylined: Sequence[str], people: Sequence[str]) -> tuple[str, ...]:
    """The people the source publishes as its authors, as many as a cite gives quals for: the byline a
    reader sees before the metadata, which may name an editor."""
    shown = [name for name in people if any(same_person(name, other) for other in bylined)]
    return tuple(shown or cited)[:MAX_LINKED_PAGES]


def _with_byline(
    candidates: CitationCandidates, cited: Sequence[str], bylined: tuple[str, ...]
) -> CitationCandidates:
    """`candidates` with the page's own byline as one more, when none holds just those people."""
    listed = [tuple(cited), *(tuple(candidate.value) for candidate in candidates.authors)]
    if not bylined or any(_same_people(bylined, names) for names in listed):
        return candidates
    shown = Harvested(bylined, CitationFieldSource.BYLINE, _BYLINE_RAW)
    return replace(candidates, authors=(*candidates.authors, shown))


def _same_people(first: Sequence[str], second: Sequence[str]) -> bool:
    return len(first) == len(second) and all(
        any(same_person(name, other) for other in second) for name in first
    )


def authors_without_credentials(citation: Citation) -> tuple[str, ...]:
    """Which of the authors a cite gives quals for (its first three people) have none in it."""
    if citation.authors_are_organizations:
        return ()
    names = tuple(citation.authors.value or ())
    credentials = citation.author_credentials.value
    if credentials is not None and len(names) <= 1:
        return ()
    return tuple(
        name
        for name in names[:MAX_LINKED_PAGES]
        if credentials is None or not names_in_full(name, credentials)
    )
