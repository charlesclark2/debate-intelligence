"""A web cut's card, as its page shows it and Copy card copies it (`v1-e42-t04`).

The card's words are :attr:`~debate_core.domain.card.Card.evidence_text` and nothing else, cut into runs
by :func:`~debate_core.evidence.run_segmentation.lay_out_evidence`, the function the Word file is written
with. So the page, the copy and the file agree on every character and every mark. Nothing is shortened,
whatever the card's length.

The look is the team's format, `config/format_profiles/team-default.yaml`, which the cut worker renders
every web card in. The tub's image does not hold that file, so its four values are here, and a test holds
the two together.

**Where the card came from** is for the page alone (ADR-0021 (6)); neither the copy nor the file has it.
The link is the address that was fetched. The cite's own link is what the article's page says about itself,
so it is shown as text and never followed.

**What to check in the cite** is for the page alone too (the PM's ruling of 2026-12-26):
:attr:`FinishedCard.unconfirmed` names the fields the coach's Word files mark `[... unverified]`. A web
card's Word file has the cite the copy has, with no such mark (`v1-e42-t11`).

**Credentials a model wrote** (`v1-e42-t10`). :attr:`FinishedCard.model_wrote_credentials` says so for the
page alone too, by the source the stored card keeps for them.

**An author with no credentials** (`v1-e42-t10`). :attr:`FinishedCard.no_credentials` is for the page alone
too. It is worked out from the stored card, so a card cut before the page said this says it as well.

**A gap in the cite** (`v1-e42-t26`). :attr:`FinishedCard.cite_gaps` names the parts nobody could confirm.
The cite has a mark in each one's place, which the copy and the Word file have too, and no field here holds
its value. Once the person who cut the card has answered them (`v1-e42-t27`, :attr:`FinishedCard.answers`),
the cite, the title, the publication, the authors and the date here hold what they typed. This is the one
place that makes that cite, so the page, the copy and the Word file have the same one.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
from typing import Final

from debate_core.application.author_sources import authors_without_credentials
from debate_core.application.budget import BUDGET_MONTH_ZONE
from debate_core.application.citation_service import format_cite, stated_day
from debate_core.application.cite_answers import CiteAnswers, with_answers
from debate_core.application.cite_gaps import without_gaps
from debate_core.domain.card import Card
from debate_core.domain.citation import (
    CITATION_FIELD_NAMES,
    REQUIRED_CITATION_FIELDS,
    Citation,
    CitationField,
)
from debate_core.domain.enums import CitationFieldSource, DatePrecision, SpanStyle
from debate_core.domain.evidence_search import CardRun
from debate_core.domain.style_profile import RunEmphasis
from debate_core.evidence.card_length import words_read
from debate_core.evidence.manifest import SnapshotReference
from debate_core.evidence.run_segmentation import (
    EvidencePiece,
    EvidenceRun,
    InterpolationMark,
    OmissionMark,
    lay_out_evidence,
)
from debate_core.retrieval.author_notes import names_in_full
from debate_core.retrieval.person_names import same_person

__all__ = [
    "CONDENSED_HALF_POINTS",
    "HIGHLIGHT_COLOR",
    "OMISSION_MARKER",
    "READ_HALF_POINTS",
    "FinishedCard",
    "NoCredentials",
]

READ_HALF_POINTS: Final = 22
CONDENSED_HALF_POINTS: Final = 16
HIGHLIGHT_COLOR: Final = "cyan"
OMISSION_MARKER: Final = " … "
"""The team format's size for text that is read and text that is not, its highlight and its cut mark."""


class NoCredentials(StrEnum):
    """Which of a card's confirmed authors the site found no credentials for (`v1-e42-t10`)."""

    THE_AUTHOR = "the-author"
    THE_AUTHORS = "the-authors"
    SOME_AUTHORS = "some-authors"


@dataclass(frozen=True, slots=True)
class FinishedCard:
    """A card and the article it was cut from. Its `repr` leaves the card's words out."""

    tag: str = field(repr=False)
    short_cite: str = field(repr=False)
    cite: str = field(repr=False)
    """The whole cite, which begins with :attr:`short_cite`."""
    runs: tuple[CardRun, ...] = field(repr=False)
    link: str = field(repr=False)
    """The article's address, as it was fetched."""
    fetched_on: date
    title: str | None = field(default=None, repr=False)
    publication: str | None = field(default=None, repr=False)
    authors: str | None = field(default=None, repr=False)
    published: str | None = None
    """The article's date, as far as its page states it."""
    words: int = 0
    """How many words of the card's body a person reads, as the command line counts them (`v1-e42-t15`)."""
    unconfirmed: tuple[str, ...] = ()
    """The cite's fields nobody confirmed, in cite order, but for its gaps: ones it shows, and ones it needs
    and lacks."""
    cite_gaps: tuple[str, ...] = ()
    """The parts nobody could confirm (`v1-e42-t26`), in cite order. The cite has a mark for each one that
    :attr:`answers` does not answer."""
    answers: CiteAnswers | None = field(default=None, repr=False)
    """What the person who cut the card answered for them (`v1-e42-t27`)."""
    model_wrote_credentials: bool = False
    """Whether `cite.choose` wrote the credentials the cite has (`v1-e42-t10`)."""
    no_credentials: NoCredentials | None = None
    """Whose credentials the page says were not found; None when it says nothing of the kind."""

    @classmethod
    def of(
        cls,
        card: Card,
        article: SnapshotReference,
        *,
        cite_gaps: tuple[str, ...] = (),
        answers: CiteAnswers | None = None,
    ) -> FinishedCard:
        """`card` as its page reads it. A gap's value is taken out here too, though the worker stores none."""
        given = answers.given if answers else ()
        citation = without_gaps(card.citation, cite_gaps)
        cite = format_cite(citation, provenance_mode=card.provenance_mode, gaps=cite_gaps, answers=given)
        citation = with_answers(citation, given)
        names = citation.authors.value
        return cls(
            tag=card.tag,
            short_cite=cite.short_cite,
            cite=cite.full_cite,
            runs=tuple(_run(piece, card.evidence_text) for piece in lay_out_evidence(card)),
            link=article.canonical_url,
            fetched_on=article.retrieved_at.astimezone(BUDGET_MONTH_ZONE).date(),
            title=citation.title.value,
            publication=citation.publication.value,
            authors=", ".join(names) if names else None,
            published=_published(citation),
            words=words_read(card.evidence_text),
            unconfirmed=tuple(name for name in _unconfirmed(citation) if name not in cite_gaps),
            cite_gaps=cite_gaps,
            answers=answers,
            model_wrote_credentials=citation.author_credentials.source is CitationFieldSource.MODEL,
            no_credentials=_no_credentials(citation),
        )

    @property
    def text(self) -> str:
        return "".join(run.text for run in self.runs)


def _run(piece: EvidencePiece, evidence: str) -> CardRun:
    match piece:
        case EvidenceRun(start=start, end=end, styles=styles):
            lit = SpanStyle.HIGHLIGHT in styles
            emphases = (RunEmphasis.UNDERLINE,) if SpanStyle.UNDERLINE in styles else ()
            return CardRun(
                evidence[start:end],
                (*emphases, RunEmphasis.HIGHLIGHT) if lit else emphases,
                (HIGHLIGHT_COLOR,) if lit else (),
                (CONDENSED_HALF_POINTS if piece.condensed else READ_HALF_POINTS,),
            )
        case OmissionMark():
            return CardRun(OMISSION_MARKER, font_sizes=(READ_HALF_POINTS,))
        case InterpolationMark(interpolation=added):
            return CardRun(added.rendered, font_sizes=(READ_HALF_POINTS,))


def _unconfirmed(citation: Citation) -> tuple[str, ...]:
    """The fields :func:`~debate_core.evidence.card_rendering.cite_marks` marks unverified in a Word file."""

    def is_named(name: str) -> bool:
        stated: CitationField[object] = getattr(citation, name)
        return not stated.verified and (stated.is_present or name in REQUIRED_CITATION_FIELDS)

    return tuple(name for name in CITATION_FIELD_NAMES if is_named(name))


def _no_credentials(citation: Citation) -> NoCredentials | None:
    """Which confirmed authors of `citation`, with any answers in it, have no credentials there. An author a
    person typed is never confirmed.

    Only the authors `cut` looks for credentials for count. None when credentials are there and nothing says
    whose they are."""
    names, credentials = citation.authors.value or (), citation.author_credentials.value
    lacking = authors_without_credentials(citation)
    if not citation.authors.verified or not lacking:
        return None
    if credentials is None:
        return NoCredentials.THE_AUTHOR if len(names) == 1 else NoCredentials.THE_AUTHORS
    named = {name for name in names if _are_given(name, credentials)}
    return NoCredentials.SOME_AUTHORS if named and not named.issuperset(lacking) else None


def _are_given(name: str, credentials: str) -> bool:
    """Whether several authors' `credentials` have `name`'s: in full anywhere, or as the name a part begins
    with, which may have an initial where the cite has the whole name."""
    return names_in_full(name, credentials) or any(
        same_person(name, part.partition(",")[0]) for part in credentials.split("; ")
    )


def _published(citation: Citation) -> str | None:
    day = stated_day(citation.published_at)
    if day is None:
        return None
    if citation.published_at_precision is DatePrecision.YEAR:
        return f"{day.year}"
    if citation.published_at_precision is DatePrecision.MONTH:
        return f"{day:%B %Y}"
    return f"{day:%B} {day.day}, {day.year}"
