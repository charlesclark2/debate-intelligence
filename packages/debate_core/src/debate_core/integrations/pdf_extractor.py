"""The open-access PDF extractor: pypdf reads the lines, the layout rules decide the text (v1-e04-t04).

:class:`PdfExtractor` implements the
:class:`~debate_core.application.ports.providers.ContentExtractor` port for PDFs. pypdf reads each
page's lines with where they start and their type size; :mod:`debate_core.retrieval.pdf_layout`
removes running headers, footers, page numbers, footnotes and captions, joins lines at hyphens and builds
paragraphs, and records every removal and join on the result.

## What it refuses, before reading a word

Each is a :mod:`debate_core.retrieval.extraction` error:

| Refusal | When |
|---|---|
| `UnsupportedContentType` | the bytes are not a PDF |
| `DocumentTooLarge` | more bytes than `max_bytes`; nothing is parsed |
| `EncryptedDocument` | the file is encrypted, even when an empty password would open it |
| `TooManyPages` | more pages than `max_pages`; no page is read |
| `UnreadableDocument` | pypdf cannot parse it, a stream is cut short or expands past `max_stream_bytes` |

A refusal is an exception, never part of the text. The two size limits and pypdf's own decompression
limits (lowered here to `max_stream_bytes` per stream, for every filter) are what keep a PDF bomb
from costing more than reading a large open-access paper does. There is no OCR: a scanned PDF has
no text layer and produces no paragraphs.

## Powers and stacked fractions (`v1-e09-t77`)

A raised number is only a small run of text to pypdf, so 10 to the 8th read "108". One that is a power, by the
rules of :mod:`~debate_core.integrations.pdf_raised_numbers`, is written "10^8", with a space after it if a
letter or digit would touch it. A number that nobody can tell from a note, and a fraction stacked over a bar,
are left as they are, and :func:`read_marked_pages` gives them to the check of a card's passage, which names
them.

## Footnotes (`v1-e09-t53`)

A footnote comes out with the raised number that points at it, by the rules of
:mod:`~debate_core.retrieval.pdf_footnotes`, and so does a running line whose page number changes. `left_out`
says how much of each kind came out of each page, and where a line stayed that may be a footnote. An author's
note on the first pages is a footnote too: :class:`PdfMetadataReader` still gives it to the credentials step.

## Broken words and joined letters (`v1-e09-t95`)

A word that a line's end broke is joined when the document or a word list has it whole, within the limits of
:mod:`~debate_core.retrieval.broken_words`, and one character for "fi" is the two letters
(:mod:`~debate_core.retrieval.joined_letters`). :func:`read_marked_pages` still gives the file's own text.

## Spaces the page only shows (`v1-e09-t93`)

A space that pypdf misses, and that the gap between two words shows, is read by
:mod:`~debate_core.integrations.pdf_spaces`.

## Metadata hints

The document information dictionary's `/Title` and `/Author`, as written there, unverified. A `/Title` that is
a file's name is no title (`v1-e09-t88`). A PDF states no publication date or canonical URL that the platform
could rely on, so those stay empty.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from io import BytesIO
from typing import Final, TypedDict

import pypdf
from pypdf import PdfReader, apply_configuration
from pypdf.errors import FileNotDecryptedError, LimitReachedError

from debate_core.domain.enums import CitationFieldSource, DatePrecision
from debate_core.integrations.library_logs import silence
from debate_core.integrations.pdf_lines import page_lines
from debate_core.integrations.pdf_raised_numbers import DocumentMark, read_raised_numbers
from debate_core.integrations.pdf_runs import DrawnBar, TextRun, page_runs, split_runs
from debate_core.integrations.pdf_spaces import spaces_shown, with_spaces
from debate_core.integrations.pdf_stacked_formulas import stacked_formula_marks
from debate_core.retrieval.author_names import person_key
from debate_core.retrieval.citation_harvest import CitationCandidates, Harvested, harvest_url
from debate_core.retrieval.closing_credit import read_closing_credit
from debate_core.retrieval.content_sniffing import sniff_content_type
from debate_core.retrieval.cover_sheet import CoverSheet, read_cover_sheet
from debate_core.retrieval.extraction import (
    DocumentKind,
    DocumentTooLarge,
    EncryptedDocument,
    ExtractedContent,
    ExtractionQuality,
    RemovalReason,
    TooManyPages,
    UnreadableDocument,
    UnsupportedContentType,
    UnverifiedMetadataHints,
    document_kind,
)
from debate_core.retrieval.fetch_types import FetchResult
from debate_core.retrieval.file_properties import authors_field, is_a_file_name
from debate_core.retrieval.first_page_dates import dates_on_the_lines, states_the_year
from debate_core.retrieval.first_page_doi import PageDoi, own_lines, read_page_doi
from debate_core.retrieval.joined_letters import plain_letters
from debate_core.retrieval.pdf_layout import PdfPageText, PositionedLine, lay_out_pages, plain_line
from debate_core.retrieval.person_names import people_in_one_string
from debate_core.retrieval.printed_credentials import PrintedNames, read_printed_names
from debate_core.retrieval.report_cover import read_cover
from debate_core.retrieval.title_page_authors import read_title_page_authors, same_people

__all__ = [
    "DEFAULT_MAX_BYTES",
    "DEFAULT_MAX_PAGES",
    "DEFAULT_MAX_STREAM_BYTES",
    "LAYOUT_RULES_VERSION",
    "MarkedPage",
    "PdfExtractor",
    "PdfMetadataReader",
    "read_marked_pages",
]

silence("pypdf")

EXTRACTOR_NAME: Final = "pypdf"
LAYOUT_RULES_VERSION: Final = "pdf-layout-5"
"""Bumped whenever a rule here or in `debate_core.retrieval.pdf_layout` changes what text a PDF produces.
2 writes a power with "^" (v1-e09-t77). 3 leaves out footnotes, captions and more running lines
(v1-e09-t53). 4 joins more words broken at a line's end, and writes joined letters plainly (v1-e09-t95).
5 reads the spaces that only the gaps between words show (v1-e09-t93)."""
_RULES_IN_A_VERSION: Final = re.compile(r"(?:^|/)pdf-layout-(\d+)\b")

DEFAULT_MAX_BYTES: Final = 50 * 1024 * 1024
"""A long open-access report with figures is a few tens of megabytes; past this, nothing is parsed."""
DEFAULT_MAX_PAGES: Final = 500
DEFAULT_MAX_STREAM_BYTES: Final = 20_000_000
"""How far one stream may expand when decoded; pypdf's own default is 75 MB."""

_DECODE_LIMITS: Final = (
    "zlib_maximum_output_length",
    "lzw_maximum_output_length",
    "run_length_maximum_output_length",
    "brotli_maximum_output_length",
    "jbig2_maximum_output_length",
    "array_based_stream_maximum_output_length",
)


class PdfExtractor:
    """Readable text from an open-access PDF, with every removal and hyphen join recorded."""

    def __init__(
        self,
        *,
        max_bytes: int = DEFAULT_MAX_BYTES,
        max_pages: int = DEFAULT_MAX_PAGES,
        max_stream_bytes: int = DEFAULT_MAX_STREAM_BYTES,
    ) -> None:
        self._max_bytes = max_bytes
        self._max_pages = max_pages
        self._max_stream_bytes = max_stream_bytes

    @property
    def name(self) -> str:
        return EXTRACTOR_NAME

    @property
    def version(self) -> str:
        """The layout rules' version and pypdf's, which together decide the text."""
        return f"{LAYOUT_RULES_VERSION}+pypdf-{pypdf.__version__}"

    def is_outdated(self, extractor_version: str) -> bool:
        """Whether `extractor_version` names an older version of these rules, whatever pypdf's."""
        made_under = _RULES_IN_A_VERSION.search(extractor_version)
        newest = int(LAYOUT_RULES_VERSION.removeprefix("pdf-layout-"))
        return made_under is not None and int(made_under[1]) < newest

    def extract(self, fetched: FetchResult) -> ExtractedContent:
        if document_kind(fetched) is not DocumentKind.PDF:
            raise UnsupportedContentType(fetched.content_type, sniff_content_type(fetched.body))
        if len(fetched.body) > self._max_bytes:
            raise DocumentTooLarge(len(fetched.body), self._max_bytes)
        limits = dict.fromkeys(_DECODE_LIMITS, self._max_stream_bytes)
        with apply_configuration(**limits):
            drawn, hints = self._read(fetched.body)
        numbers = read_raised_numbers([page.split for page in drawn])
        powers = _powers_by_page(numbers.marks)
        layout = lay_out_pages(
            [
                PdfPageText(
                    page_number=number + 1,
                    lines=page_lines(page.own, page.split, numbers.texts[number], powers.get(number, ())),
                )
                for number, page in enumerate(drawn)
            ]
        )
        total = layout.kept_characters + layout.removed_characters
        return ExtractedContent(
            paragraphs=layout.paragraphs,
            extractor_name=EXTRACTOR_NAME,
            extractor_version=self.version,
            metadata_hints=hints,
            quality=ExtractionQuality(
                character_count=sum(len(paragraph) for paragraph in layout.paragraphs),
                paragraph_count=len(layout.paragraphs),
                fallback_used=False,
                boilerplate_ratio=layout.removed_characters / total if total else None,
            ),
            line_joins=layout.line_joins,
            removed_lines=layout.removed_lines,
            left_out=layout.left_out,
        )

    def marked_pages(self, body: bytes, *, spaced: bool = True) -> list[MarkedPage]:
        """Each page's text as drawn, with its raised numbers and its stacked fractions marked."""
        with apply_configuration(**dict.fromkeys(_DECODE_LIMITS, self._max_stream_bytes)):
            drawn, _ = self._read(body, spaced=spaced)
        found = read_raised_numbers([page.split for page in drawn])
        layout = lay_out_pages(
            [
                PdfPageText(number + 1, page_lines(page.own, page.split, found.texts[number]))
                for number, page in enumerate(drawn)
            ]
        )
        raised: dict[int, list[DocumentMark]] = {}
        for mark in found.marks:
            raised.setdefault(mark.page, []).append(mark)
        pages: list[MarkedPage] = []
        for number, page in enumerate(drawn):
            text = "".join(run.text for run in page.split)
            starts = _line_starts(text)
            of_notes = {
                starts[one.line_index] + one.start
                for one in layout.note_marks
                if one.page_number == number + 1
            }
            formulas = stacked_formula_marks(number, page.split, page.bars)
            inside = [range(mark.start, mark.stop) for mark in formulas]
            numbers = [
                mark
                for mark in raised.get(number, ())
                if mark.start not in of_notes and not any(mark.start in part for part in inside)
            ]
            left_out = tuple(
                range(starts[index], starts[index + 1])
                for page_number, index in layout.removed_places
                if page_number == number + 1
            )
            marks = sorted((*formulas, *numbers), key=lambda mark: mark.start)
            pages.append(MarkedPage(text, tuple(marks), left_out))
        return pages

    def _read(self, body: bytes, *, spaced: bool = True) -> tuple[list[_DrawnPage], UnverifiedMetadataHints]:
        try:
            reader = PdfReader(BytesIO(body), strict=False)
            if reader.is_encrypted:
                raise EncryptedDocument()
            page_count = len(reader.pages)
            if page_count > self._max_pages:
                raise TooManyPages(page_count, self._max_pages)
            pages = _drawn_pages(reader.pages, spaced=spaced)
        except (EncryptedDocument, TooManyPages):
            raise
        except FileNotDecryptedError as error:
            raise EncryptedDocument() from error
        except LimitReachedError as error:
            raise UnreadableDocument(
                f"a stream expands past the {self._max_stream_bytes}-byte limit"
            ) from error
        except Exception as error:
            # pypdf raises its own errors and plain ones (KeyError, ValueError) on a malformed file.
            # None of them leaves usable text, and none may reach a caller as anything but a refusal.
            raise UnreadableDocument(f"pypdf could not read the PDF ({type(error).__name__})") from error
        return pages, _metadata_hints(reader)


@dataclass(frozen=True, slots=True)
class MarkedPage:
    """One page's text, line ends and all, and its marks in reading order."""

    text: str
    marks: tuple[DocumentMark, ...]
    left_out: tuple[range, ...] = ()
    """The characters of the lines a snapshot made today leaves out."""


def read_marked_pages(body: bytes, *, spaced: bool = True) -> list[MarkedPage]:
    """A stored PDF's pages with their marks. It refuses what :class:`PdfExtractor` does.

    Without `spaced`, words that pypdf runs together stay so, as in a card cut before `pdf-layout-5`.
    """
    return PdfExtractor().marked_pages(body, spaced=spaced)


@dataclass(frozen=True, slots=True)
class _DrawnPage:
    own: list[TextRun]
    """In pypdf's own runs, which say where each line starts, as they did under `pdf-layout-1`."""
    split: list[TextRun]
    """The same text in runs that end at each move of the pen."""
    bars: frozenset[DrawnBar]


def _drawn_pages(pages: Iterable[pypdf.PageObject], *, spaced: bool = True) -> list[_DrawnPage]:
    """Each page, with the spaces that only its gaps show unless not `spaced`."""
    drawn: list[_DrawnPage] = []
    for page in pages:
        own = page_runs(page)
        split, bars = split_runs(page, own)
        places = spaces_shown(split) if spaced else ()
        drawn.append(_DrawnPage(with_spaces(own, places), with_spaces(split, places), bars))
    return drawn


def _powers_by_page(marks: Sequence[DocumentMark]) -> dict[int, list[DocumentMark]]:
    powers: dict[int, list[DocumentMark]] = {}
    for one in marks:
        if one.mark.written is not None:
            powers.setdefault(one.page, []).append(one)
    return powers


def _line_starts(text: str) -> list[int]:
    """Where each line of a page's text starts, and where one after the last would."""
    starts = [0]
    for line in text.split("\n"):
        starts.append(starts[-1] + len(line) + 1)
    return starts


def _page_lines(page: pypdf.PageObject) -> tuple[PositionedLine, ...]:
    """The page's lines in drawing order, with no power written: `scripts/golden_gaps.py` lines a frozen
    snapshot up with them."""
    runs = page_runs(page)
    return page_lines(runs, runs)


def _metadata_hints(reader: PdfReader) -> UnverifiedMetadataHints:
    try:
        info = reader.metadata
        title = info.title if info is not None else None
        author = info.author if info is not None else None
    except Exception:
        # A hint is optional; a damaged information dictionary costs the hint, not the text.
        return UnverifiedMetadataHints()
    return UnverifiedMetadataHints(
        title=(plain_letters(title).strip() or None) if title and not is_a_file_name(title) else None,
        authors=(plain_letters(author).strip(),) if author and author.strip() else (),
    )


class PdfMetadataReader:
    """A PDF's cite candidates (v1-e09-t20): the
    :class:`~debate_core.application.ports.page_metadata.PageMetadataReader` for PDFs.

    * **What a repository's cover sheet states** (:mod:`~debate_core.retrieval.cover_sheet`, `v1-e09-t88`). A
      field that its reference and another of its lines agree on has the source `byline`, so it can verify.
      Everything else here is a heuristic, and never does.
    * The title and authors the first page shows (:func:`~debate_core.retrieval.report_cover.read_cover`,
      `v1-e09-t41`), above the file's properties.
    * `/Title` and `/Author` from the document information, as written there (`raw` names the key). A
      file's properties can name its typist rather than its author, so `/Author` is a candidate only
      when the first page states its surname (the PM's ruling P7, `v1-e09-t41`). Two people in it, with "and"
      or a comma between them, are two authors (`v1-e09-t72`), each by that rule. A file's name is no title,
      and an institution after a slash is no part of a name (`v1-e09-t88`).
    * **Only when none of these names anybody** (`v1-e09-t105`): whom the line at the PDF's end credits with
      its text (:mod:`~debate_core.retrieval.closing_credit`), or whom its first pages print under the title
      (:mod:`~debate_core.retrieval.title_page_authors`), and nobody when the two name different people.
    * The dates the first page states as its own (:mod:`~debate_core.retrieval.first_page_dates`,
      `v1-e09-t88`), in reading order. Later pages are not read: a revision or a reference names other dates.
      **The day a file was made is never one**, not even as a candidate.
    * Which dates of the PDF's address are not to be its cite's: one whose year the first page does not
      state, and every one when the page gives a date of its own (`v1-e09-t88`).
    * The one DOI the first page states of itself (:mod:`~debate_core.retrieval.first_page_doi`,
      `v1-e09-t88`), for the cite service to look up.
    * The footnotes of the first pages, and what may be one there: an author's note says who the author is,
      and the article's text no longer holds it (`v1-e09-t53`).
    * The names on the first pages, each with what stands beside it, under it or in the note with its mark
      (:mod:`~debate_core.retrieval.printed_credentials`, `v1-e09-t102`).

    No date after the retrieval day is a candidate. The same size and decompression
    limits as :class:`PdfExtractor` apply; a file pypdf cannot read gives no candidate and no error.
    """

    def __init__(
        self, *, max_bytes: int = DEFAULT_MAX_BYTES, max_stream_bytes: int = DEFAULT_MAX_STREAM_BYTES
    ) -> None:
        self._max_bytes = max_bytes
        self._max_stream_bytes = max_stream_bytes

    def read(
        self, raw: bytes, *, content_type: str | None, retrieved_url: str, retrieved_at: datetime
    ) -> CitationCandidates:
        if sniff_content_type(raw) != "application/pdf" or len(raw) > self._max_bytes:
            return CitationCandidates()
        limits = dict.fromkeys(_DECODE_LIMITS, self._max_stream_bytes)
        try:
            with apply_configuration(**limits):
                reader = PdfReader(BytesIO(raw), strict=False)
                if reader.is_encrypted:
                    return CitationCandidates()
                info = reader.metadata
                title = _one_line(info.title if info is not None else None)
                author = _one_line(info.author if info is not None else None)
                first = _FirstPage.read(reader, "" if is_a_file_name(title) else title)
        except Exception:
            # pypdf raises its own errors and plain ones on a malformed file; a candidate is optional.
            return CitationCandidates()
        sheet = read_cover_sheet(first.lines)
        doi = first.doi
        if doi is not None and sheet is not None:
            doi = doi.with_the_covers_title(sheet.title)
        found = self._shown(first, "" if is_a_file_name(title) else title, author)
        if sheet is not None:
            found = _with_the_cover(found, sheet)
        if not (found.authors or found.organization_authors):
            found = replace(found, authors=first.authors_by_their_place())
        return replace(
            found,
            **first.dates(retrieved_url, retrieved_at.date()),
            footnotes=first.notes,
            printed_names=first.names if first.names != PrintedNames() else None,
            cover=sheet,
            page_doi=doi,
        )

    def _shown(self, first: _FirstPage, title: str, author: str) -> CitationCandidates:
        """The title and the authors that the page's looks and the file's properties give."""
        cover = read_cover(first.lines, file_states_title=bool(title))
        titles = [Harvested(cover.title, _HEURISTIC, f"first page: {cover.title}")] if cover.title else []
        if title and title != cover.title:
            titles.append(Harvested(title, _HEURISTIC, f"/Title {title}"))
        authors = (
            [Harvested(cover.authors, _HEURISTIC, f"first page: By {', '.join(cover.authors)}")]
            if cover.authors
            else []
        )
        people = people_in_one_string(authors_field(author), at_commas=True) if author else ()
        page = "\n".join(line.text for line in first.lines)
        named = tuple(name for name in people if _states_surname(page, name))
        if named and named != cover.authors:
            authors.append(Harvested(named, _HEURISTIC, f"/Author {author}"))
        return CitationCandidates(title=tuple(titles), authors=tuple(authors))


def _one_line(text: str | None) -> str:
    return " ".join(plain_letters(str(text)).split()) if text else ""


_PAGES_WITH_AN_AUTHORS_NOTE: Final = 3
"""A cover, or an archive's, may stand before the page with the authors' names."""
_PAGES_THAT_SHOW_THE_BODY: Final = 12
"""How many pages are read to know the body's type and the notes' count."""


class _UrlAndPageDates(TypedDict):
    published_at: tuple[Harvested[datetime], ...]
    published_months: tuple[Harvested[datetime], ...]
    unprinted_days: tuple[datetime, ...]
    unprinted_months: tuple[datetime, ...]


@dataclass(frozen=True, slots=True)
class _FirstPage:
    """A PDF's first page."""

    lines: tuple[PositionedLine, ...] = ()
    own: tuple[PositionedLine, ...] = ()
    """Its lines without its footnotes and its reference list."""
    doi: PageDoi | None = None
    notes: tuple[str, ...] = ()
    """What the feet of the first pages say in footnotes, or in lines that may be some."""
    names: PrintedNames = PrintedNames()
    """The names on the first pages, and what stands with each."""
    closing_credit: tuple[str, ...] = ()
    """Whom the PDF's last lines credit with its text."""
    under_the_title: tuple[str, ...] = ()
    """Whom the first pages print as the author, under the title."""

    @classmethod
    def read(cls, reader: PdfReader, title: str) -> _FirstPage:
        """The first page of `reader`, whose file states `title` of itself."""
        drawn = _drawn_pages(reader.pages[:_PAGES_THAT_SHOW_THE_BODY])
        if not drawn:
            return cls()
        texts = read_raised_numbers([page.split for page in drawn]).texts
        pages = [
            PdfPageText(number + 1, page_lines(page.own, page.split, texts[number]))
            for number, page in enumerate(drawn)
        ]
        layout = lay_out_pages(pages)
        removed = zip(layout.removed_places, layout.removed_lines, strict=True)
        footnotes = frozenset(
            index for (page, index), line in removed if page == 1 and line.reason is RemovalReason.FOOTNOTE
        )
        unclear = frozenset(index for page, index in layout.unclear_places if page == 1)
        lines = tuple(plain_line(line) for line in pages[0].lines)
        with_the_authors = [
            replace(page, lines=tuple(map(plain_line, page.lines)))
            for page in pages[:_PAGES_WITH_AN_AUTHORS_NOTE]
        ]
        return cls(
            lines,
            tuple(own_lines(lines, footnotes).values()),
            read_page_doi(lines, footnotes, unclear),
            tuple(text for page, text in layout.note_texts if page <= _PAGES_WITH_AN_AUTHORS_NOTE),
            read_printed_names(with_the_authors),
            read_closing_credit(
                _last_lines(reader) if len(reader.pages) > len(pages) else pages[-1].lines,
            ),
            read_title_page_authors(with_the_authors, file_title=title),
        )

    def authors_by_their_place(self) -> tuple[Harvested[tuple[str, ...]], ...]:
        """The authors whom only the place of their names shows, for a PDF that names them in no other way."""
        found = [
            Harvested(names, _HEURISTIC, f"{place}: {', '.join(names)}")
            for place, names in (
                ("closing credit", self.closing_credit),
                ("under the title", self.under_the_title),
            )
            if names
        ]
        if len(found) == 2 and not same_people(self.closing_credit, self.under_the_title):
            return ()
        return tuple(found[:1])

    def dates(self, address: str, latest: date) -> _UrlAndPageDates:
        """The dates the page states, none after `latest`, and those of its `address` that no cite takes."""
        stated = [one for one in dates_on_the_lines(line.text for line in self.own) if one.first <= latest]
        by_kind: dict[bool, list[Harvested[datetime]]] = {True: [], False: []}
        for one in stated:
            by_kind[one.is_a_day].append(
                Harvested(_midnight(one.first), _HEURISTIC, f"first page: {one.text}")
            )
        of_the_address = harvest_url(address)
        own = [line.text for line in self.own]

        def unprinted(found: Sequence[Harvested[datetime]], of_the_page: bool) -> tuple[datetime, ...]:
            same = [one.value for one in by_kind[of_the_page]]
            return tuple(
                one.value
                for one in found
                if one.value not in same and (stated or not states_the_year(own, one.value.year))
            )

        return {
            "published_at": _distinct(by_kind[True]),
            "published_months": _distinct(by_kind[False]),
            "unprinted_days": unprinted(of_the_address.published_at, True),
            "unprinted_months": unprinted(of_the_address.published_months, False),
        }


def _last_lines(reader: PdfReader) -> tuple[PositionedLine, ...]:
    """The lines of the PDF's last page; none when that page cannot be read, which costs only its credit."""
    try:
        return _page_lines(reader.pages[-1])
    except Exception:
        return ()


def _with_the_cover(found: CitationCandidates, sheet: CoverSheet) -> CitationCandidates:
    """`found` after what the PDF's cover sheet states, which can verify where two of its lines agree."""

    def stated[T](name: str, value: T | None, raw: str) -> tuple[Harvested[T], ...]:
        if not value:
            return ()
        source = CitationFieldSource.BYLINE if name in sheet.agreed else _HEURISTIC
        return (Harvested(value, source, f"cover sheet: {raw}"),)

    year = stated("year", datetime(sheet.year, 1, 1, tzinfo=UTC) if sheet.year else None, str(sheet.year))
    an_organizations = sheet.organization is not None
    return replace(
        found,
        title=(*stated("title", sheet.title, sheet.title or ""), *found.title),
        # What else names an author would hide the organization that the cover credits.
        authors=()
        if an_organizations
        else (*stated("authors", sheet.people, ", ".join(sheet.people)), *found.authors),
        organization_authors=stated("authors", (sheet.organization,), sheet.organization)
        if sheet.organization is not None
        else (),
        publication=stated("publication", sheet.publication, sheet.publication or ""),
        period=year[0] if year else None,
        period_precision=DatePrecision.YEAR,
    )


_HEURISTIC: Final = CitationFieldSource.HEURISTIC


def _midnight(day: date) -> datetime:
    return datetime(day.year, day.month, day.day, tzinfo=UTC)


def _states_surname(page: str, author: str) -> bool:
    """Whether `page` states the surname of a `/Author` value, as a whole word."""
    surname, _ = person_key(author)
    words = {person_key(word)[0] for word in re.findall(r"[^\W\d_][\w'’-]*", page)}
    return surname in words


def _distinct(candidates: Sequence[Harvested[datetime]]) -> tuple[Harvested[datetime], ...]:
    """`candidates` in order, each date once: the first statement of it is the one kept."""
    seen: set[datetime] = set()
    kept: list[Harvested[datetime]] = []
    for candidate in candidates:
        if candidate.value not in seen:
            seen.add(candidate.value)
            kept.append(candidate)
    return tuple(kept)
