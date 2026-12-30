"""A cite that carries its own provenance, field by field.

Every part of a citation is a :class:`CitationField`: the value, where it was harvested from, and
whether that source counts as verification. Nothing here is ever generated from nothing. If a
publication date cannot be found, the field stays missing and the export shows the gap, because a
plausible-looking invented date is exactly the failure this platform exists to prevent
(architecture proposal §8). A model may choose among harvested values, or write quals from a bio or
byline the page states (`v1-e09-t20`); such a field's source is `model`, it is never verified, and its
`raw` names where it came from. For the same reason a date known only to its year or month is kept at
that precision (:attr:`Citation.published_at_precision`, `v1-e06-t13`), never completed to a day.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Self

from pydantic import Field, model_validator

from debate_core.domain.base import DomainModel, NonEmptyText, UtcDatetime
from debate_core.domain.enums import CitationFieldSource, DatePrecision

__all__ = [
    "CITATION_FIELD_NAMES",
    "REQUIRED_CITATION_FIELDS",
    "STATED_CITATION_FIELDS",
    "Citation",
    "CitationField",
    "DatedCredential",
    "period_start",
]

#: The fields a cite must have verified before a card can be presented as finished evidence.
#: Author credentials and the accessed date are recorded when available but never required: many
#: legitimate sources state no author qualification.
REQUIRED_CITATION_FIELDS = ("authors", "title", "publication", "published_at", "canonical_url")

#: Every cite field of a :class:`Citation`, in cite order.
CITATION_FIELD_NAMES = (
    "authors",
    "author_credentials",
    "title",
    "publication",
    "published_at",
    "canonical_url",
    "accessed_at",
)

#: The cite fields a user may state for a copy they supplied (`v1-e06-t12`), in cite order.
STATED_CITATION_FIELDS = ("authors", "title", "publication", "published_at")


def period_start(moment: datetime, precision: DatePrecision) -> datetime:
    """The first instant, in UTC, of the day, month or year `moment` falls in, by its UTC calendar."""
    at = moment.astimezone(UTC)
    if precision is DatePrecision.YEAR:
        return datetime(at.year, 1, 1, tzinfo=UTC)
    if precision is DatePrecision.MONTH:
        return datetime(at.year, at.month, 1, tzinfo=UTC)
    return datetime(at.year, at.month, at.day, tzinfo=UTC)


class CitationField[CitationValueT](DomainModel):
    """One citation value together with where it came from.

    Two invariants keep the provenance honest:

    * a field whose source is `missing` holds no value and cannot be verified;
    * a field can only be `verified` if it has a value from a source that actually verifies it —
      a `heuristic` guess (a date read out of a URL slug, say) never counts, nor does a `model` choice;
    * a `model` field names where it came from in `raw` (`v1-e09-t20`).
    """

    value: CitationValueT | None = Field(default=None, description="The harvested value, if any.")
    source: CitationFieldSource = Field(
        default=CitationFieldSource.MISSING, description="Where the value was harvested from."
    )
    verified: bool = Field(
        default=False, description="True only when the source independently confirms the value."
    )
    raw: str | None = Field(
        default=None, description="The unparsed text the value was read from, kept for auditing."
    )

    @model_validator(mode="after")
    def _check_provenance(self) -> Self:
        if self.source is CitationFieldSource.MISSING:
            if self.value is not None:
                raise ValueError("a citation field with source 'missing' cannot hold a value")
            if self.verified:
                raise ValueError("a citation field with source 'missing' cannot be verified")
        if self.verified:
            if self.value is None:
                raise ValueError("a verified citation field must have a value")
            if self.source is CitationFieldSource.HEURISTIC:
                raise ValueError(
                    "a heuristic value is a guess and cannot be marked verified; "
                    "use an explicit metadata source or leave the field unverified"
                )
            if self.source is CitationFieldSource.MODEL:
                raise ValueError("a value a model chose or wrote cannot be marked verified")
        if self.source is CitationFieldSource.MODEL and not (self.raw or "").strip():
            raise ValueError("a model's citation field names where it came from in raw")
        return self

    @property
    def is_present(self) -> bool:
        """True when a value was found, whether or not it is verified."""
        return self.value is not None


class DatedCredential(DomainModel):
    """A part of `author_credentials` that is as of a year, and not of the day it was read (`v1-e09-t52`).

    It holds what that year is, never the words a cite prints for it: a credential keeps exactly what its
    source states. It counts only while `author_credentials` still holds :attr:`credentials` word for word, so
    an edited credential is a person's own and has no year.
    """

    credentials: NonEmptyText = Field(description="The part, word for word as `author_credentials` holds it.")
    author: NonEmptyText | None = Field(
        default=None, description="Whose it is, first name first; None when it is about several authors."
    )
    bio_year: int | None = Field(
        default=None,
        ge=1000,
        le=9999,
        exclude_if=lambda year: year is None,
        description="The year the bio itself tells; None when it is the cite's publication date.",
    )
    undated: bool = Field(
        default=False,
        exclude_if=lambda undated: not undated,
        description=(
            "True when nobody can say what year it is as of: only the page's hidden data states it, and the "
            "bio the page shows says something else."
        ),
    )


class Citation(DomainModel):
    """The cite for one card, with per-field provenance.

    `authors` is a single field holding the ordered author list rather than one field per author,
    because a page's byline is harvested (and verified) as a unit.

    Resolution — harvesting these values from a snapshot's HTML and from Crossref — is the
    citation service's job (E06); this model only records the outcome and its provenance.
    """

    authors: CitationField[tuple[NonEmptyText, ...]] = Field(
        default_factory=CitationField[tuple[NonEmptyText, ...]], description="Author names, in order."
    )
    author_credentials: CitationField[str] = Field(
        default_factory=CitationField[str],
        description="Author qualification as stated on the source or in Crossref/ORCID; never inferred.",
    )
    credentials_dated: tuple[DatedCredential, ...] = Field(
        default=(),
        exclude_if=lambda dated: not dated,
        description=(
            "The parts of `author_credentials` a cite may print a year with (`v1-e09-t52`), and what that "
            "year is. Left out of the stored record when there is none, as in every older cite."
        ),
    )
    title: CitationField[str] = Field(default_factory=CitationField[str], description="Article title.")
    publication: CitationField[str] = Field(
        default_factory=CitationField[str], description="Publication, journal or issuing body."
    )
    published_at: CitationField[UtcDatetime] = Field(
        default_factory=CitationField[UtcDatetime], description="Publication date, in UTC."
    )
    published_at_precision: DatePrecision = Field(
        default=DatePrecision.DAY,
        exclude_if=lambda precision: precision is DatePrecision.DAY,
        description=(
            "How much of `published_at` its source states (`v1-e06-t13`). `year` and `month` mean the date "
            "is the first instant of that year or month and no day is known; `day`, the default, is what "
            "every cite stored before this field held, and is left out of the stored record."
        ),
    )
    canonical_url: CitationField[str] = Field(
        default_factory=CitationField[str], description="Canonical URL of the source."
    )
    accessed_at: CitationField[UtcDatetime] = Field(
        default_factory=CitationField[UtcDatetime], description="When the platform retrieved the source."
    )
    authors_are_organizations: bool = Field(
        default=False,
        description=(
            "True when `authors` names the issuing organizations rather than people: the source named no "
            "person, and a typed source named the organization."
        ),
    )

    cleared_by_student: tuple[str, ...] = Field(
        default=(),
        description=(
            "Cite fields a student's last cite edit left empty, in cite order. Re-resolving the cite keeps "
            "each as the student left it; the edit policy rewrites the list on every cite edit."
        ),
    )

    @model_validator(mode="after")
    def _check_cleared_fields(self) -> Self:
        unknown = [name for name in self.cleared_by_student if name not in CITATION_FIELD_NAMES]
        if unknown:
            raise ValueError(f"not cite fields: {', '.join(unknown)}")
        if list(self.cleared_by_student) != [n for n in CITATION_FIELD_NAMES if n in self.cleared_by_student]:
            raise ValueError("cleared fields are listed once each, in cite order")
        return self

    @model_validator(mode="after")
    def _check_date_precision(self) -> Self:
        precision, published = self.published_at_precision, self.published_at.value
        if precision is DatePrecision.DAY:
            return self
        if published is None:
            raise ValueError(f"a cite with no publication date cannot give it a {precision.value} precision")
        start = period_start(published, precision)
        if published != start:
            raise ValueError(
                f"a {precision.value}-precision published_at is the first instant of its {precision.value}, "
                f"{start.isoformat()}, not {published.isoformat()}"
            )
        return self

    @model_validator(mode="after")
    def _check_organization_authors(self) -> Self:
        if self.authors_are_organizations and not self.authors.is_present:
            raise ValueError("a cite with no authors cannot mark them as organizations")
        return self

    @property
    def unverified_fields(self) -> tuple[str, ...]:
        """Names of the required cite fields that are not verified, in cite order.

        Exports use this to mark a cite as incomplete rather than presenting it as checked.
        """
        verified_by_name: dict[str, bool] = {
            "authors": self.authors.verified,
            "title": self.title.verified,
            "publication": self.publication.verified,
            "published_at": self.published_at.verified,
            "canonical_url": self.canonical_url.verified,
        }
        return tuple(name for name in REQUIRED_CITATION_FIELDS if not verified_by_name[name])

    @property
    def is_fully_verified(self) -> bool:
        """True when every required cite field has a verified value."""
        return not self.unverified_fields
