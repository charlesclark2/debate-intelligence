"""What cutting a card takes and gives back (v1-e06-t02): the request, the result, why a card is UNVERIFIED.

:meth:`~debate_core.application.card_service.CardService.cut_card` takes a :class:`CutRequest` and
returns a :class:`CutResult`: the card as saved, the evidence verifier's verdict on it, the provenance
of every model call that shaped it, and a :class:`CardFailure` for each reason it is not VERIFIED.

## Failure reasons

Every failure after the snapshot exists is a reason on a saved UNVERIFIED card, never an exception
and never a card that looks finished (architecture proposal §8, the hard failure rule). Each is one
:class:`CardFailureReason`, a stable code a program reads:

* ``MODEL_OUTPUT_INVALID``: the model's selection or markup answer, and its one repair, were refused
  by the structured-output guard.
* ``SPAN_MISMATCH``: the places the model named could not be cut from the snapshot, or the verifier
  did not reproduce the evidence at the card's offsets (``TEXT_MISMATCH``, ``SPAN_OUT_OF_RANGE``).
* ``CITATION_UNVERIFIED``: a required cite field is missing or unverified; ``fields`` names them.
* ``EVIDENCE_UNVERIFIED``: the verifier refused the card for any other reason, named in
  ``verifier_code``. After a model failure this is usually ``CARD_INCOMPLETE``: the consequence, kept
  beside its cause so the list says everything the verifier found.

A detail never quotes evidence, a tag or a model's answer: it holds prompt ids, codes, field names,
offsets and the verifier's own details, which hold none either.

## The rejection

A snapshot whose access status is not ACCESSIBLE is refused with :class:`SourceNotAccessibleError`
before any model call, and no card is made. It is reported under `debate-research fetch`'s code,
``SOURCE_NOT_ACCESSIBLE`` (`v1-e04-t06`), so a program sees one code for one failure.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import ClassVar, Protocol

from debate_core.application.article_fetch import SOURCE_NOT_ACCESSIBLE_CODE
from debate_core.application.errors import DomainError
from debate_core.application.snapshot_service import LoadedSnapshot
from debate_core.domain import AccessStatus, Card, Ulid, VerificationStatus
from debate_core.domain.card import DEFAULT_FORMAT_PROFILE
from debate_core.domain.citation import CITATION_FIELD_NAMES
from debate_core.domain.provenance import SourcedArtifactMetadata
from debate_core.evidence.card_types import CardType
from debate_core.evidence.selection_contract import (
    GeneratedCardMarkup,
    GeneratedCardSelection,
    NeedAlignment,
)
from debate_core.evidence.verification_types import ReasonCode, VerificationResult
from debate_core.retrieval.passage_check import PassageCheck

__all__ = [
    "CardFailure",
    "CardFailureReason",
    "CardSelecting",
    "CutRequest",
    "CutResult",
    "EvidenceDoesNotSupportNeed",
    "NeedShortfall",
    "SourceNotAccessibleError",
]


class CardFailureReason(StrEnum):
    """Why a cut card is UNVERIFIED. Values are stable: they are written into results and JSON output."""

    MODEL_OUTPUT_INVALID = "MODEL_OUTPUT_INVALID"
    """The model's `card.select` or `card.markup` answer was refused after its one repair."""

    SPAN_MISMATCH = "SPAN_MISMATCH"
    """The selection or markup could not be cut from the snapshot, or the verifier did not reproduce it."""

    CITATION_UNVERIFIED = "CITATION_UNVERIFIED"
    """A required cite field is missing or unverified; the failure names which."""

    EVIDENCE_UNVERIFIED = "EVIDENCE_UNVERIFIED"
    """The verifier refused the card for another reason, which ``verifier_code`` names."""


@dataclass(frozen=True, slots=True)
class CardFailure:
    """One reason a cut card is UNVERIFIED: its code, a sentence for people, and what it is about."""

    reason: CardFailureReason
    detail: str
    """For people. Prompt ids, codes, field names and offsets; never evidence, a tag or a model's words."""
    fields: tuple[str, ...] = ()
    """For ``CITATION_UNVERIFIED``, and only for it: the required cite fields not verified, in cite order."""
    verifier_code: ReasonCode | None = None
    """The verifier's code, when the failure is the verifier's finding."""

    def __post_init__(self) -> None:
        if (self.reason is CardFailureReason.CITATION_UNVERIFIED) != bool(self.fields):
            raise ValueError(
                "a CITATION_UNVERIFIED failure names the cite fields it is about, and no other does"
            )
        unknown = [name for name in self.fields if name not in CITATION_FIELD_NAMES]
        if unknown:
            raise ValueError(f"not cite fields: {', '.join(unknown)}")


@dataclass(frozen=True, slots=True)
class CutRequest:
    """Cut a card for `need` from the stored snapshot `snapshot_id`, for the student `owner_id`.

    `argument` is the argument the need belongs to ("Politics DA"), when the student names one: the
    model is asked for the need within it (:attr:`research_need`). `format_profile` names the team
    profile an exporter renders the card in; the profiles themselves are `v1-e06-t03`'s. `card_type` is
    the type the card is cut for, as the debater gives it (:mod:`~debate_core.application.card_type_choice`),
    never a guess; None when no type is known (`v1-e09-t17`).
    """

    snapshot_id: Ulid
    need: str
    owner_id: Ulid
    argument: str | None = None
    format_profile: str = DEFAULT_FORMAT_PROFILE
    organization_id: Ulid | None = None
    card_type: CardType | None = None

    def __post_init__(self) -> None:
        if not self.need.strip():
            raise ValueError("a research need must say what the card is for")
        if not self.format_profile.strip():
            raise ValueError("a format profile name cannot be blank")

    @property
    def research_need(self) -> str:
        """What the model is asked for: "argument: need", or the need alone when no argument is named."""
        argument = (self.argument or "").strip()
        return f"{argument}: {self.need}" if argument else self.need


@dataclass(frozen=True, slots=True)
class NeedShortfall:
    """How a card falls short of the need it was cut for, as `card.select` answered (`v1-e09-t60`).

    A model's opinion, for a person to weigh: it changes no status and no reason.
    """

    alignment: NeedAlignment
    """PARTIAL. A card that answers its need directly has no shortfall, and a TANGENTIAL answer makes no
    card (v1-e09-t70)."""
    need: str
    """What was asked for, in the student's own words."""

    def __post_init__(self) -> None:
        if self.alignment is not NeedAlignment.PARTIAL:
            raise ValueError("only a card that answers part of its need has a shortfall")


@dataclass(frozen=True, slots=True)
class CutResult:
    """A cut card as saved, the verifier's verdict on it, its model provenance, and why it is not VERIFIED.

    Constructed only consistent: the verdict is about this card and states its status, the metadata is
    the card's own, a VERIFIED result carries no reason, and an UNVERIFIED one carries at least one.
    """

    card: Card
    verification: VerificationResult
    metadata: tuple[SourcedArtifactMetadata, ...]
    """Each model call that shaped the card, in order: `card.select`, `card.extend` when the
    cut was given a second look (v1-e09-t46) or `card.trim` when a joined cut was asked about (v1-e09-t56), or
    `card.select_again` when its answer is the selection kept (v1-e09-t73),
    then `card.markup`, and `card.mark_again` when its answer is the markup kept (v1-e09-t58)."""
    reasons: tuple[CardFailure, ...]
    characters_joined: int = 0
    """How many of the snapshot's characters between the passages `card.select` chose the card quotes too,
    so that nothing between its first and last word is left out (v1-e09-t43)."""
    joined_passages_touch: bool = False
    """Whether passages were joined and no word lies between them, only a break (v1-e09-t57)."""
    joins_distant_parts: bool | None = None
    """Whether the card holds a far gap between two neighboring passages `card.select` chose, by v1-e09-t73's
    measure (:func:`~debate_core.evidence.far_passages.joins_distant_parts`); None when nobody measured. For
    a web cut's page (v1-e42-t22): the command line's own note counts :attr:`characters_joined`."""
    authors_without_credentials: tuple[str, ...] = ()
    """The cite's authors no page read for it states a credential for (v1-e09-t42). Said beside the card,
    never in its cite."""
    authors_past_the_credentials_limit: int | None = None
    """How many authors the cite has, when credentials were looked for only for the first three
    (v1-e09-t59). Said beside the card, never in its cite."""
    every_word_underlined: bool = False
    """Whether the card is delivered with every word underlined because the model, asked once more to choose,
    left none out (v1-e09-t58). Said beside the card: it changes no status and no reason."""
    need_shortfall: NeedShortfall | None = None
    """How the evidence falls short of the need, when the model that chose it said it proves only part of it
    (v1-e09-t60); None when it is direct or the card has no evidence. Said beside the
    card: it changes no status and no reason."""
    passage: PassageCheck | None = None
    """What the page shows between the evidence's first and last words that the card lacks, or why nobody
    could tell (v1-e09-t44); None when no card was checked. A warning, said beside the card: it changes no
    status, no reason, no cite and nothing in the document."""

    def __post_init__(self) -> None:
        if self.verification.card_id != self.card.card_id:
            raise ValueError(
                f"the verdict is about card {self.verification.card_id}, not {self.card.card_id}"
            )
        if self.metadata != self.card.generated_by:
            raise ValueError("a result's model metadata is the card's own generated_by")
        if self.verification.status is not self.card.verification_status:
            raise ValueError(
                f"the card's status is {self.card.verification_status}, "
                f"but its verdict says {self.verification.status}"
            )
        if self.verification.status is VerificationStatus.VERIFIED and self.reasons:
            raise ValueError("a VERIFIED card cannot carry a failure reason")
        if self.verification.status is not VerificationStatus.VERIFIED and not self.reasons:
            raise ValueError("an UNVERIFIED card must carry at least one failure reason")

    @property
    def is_verified(self) -> bool:
        """True when the card was saved VERIFIED."""
        return self.verification.is_verified

    @property
    def reason_codes(self) -> tuple[CardFailureReason, ...]:
        """The codes of :attr:`reasons`, in order, without repeats."""
        return tuple(dict.fromkeys(failure.reason for failure in self.reasons))


class EvidenceDoesNotSupportNeed(DomainError):
    """`card.select` answered that the evidence it chose is only near the need (`tangential`, v1-e09-t70).

    Raised before the evidence is underlined, and no card is made: one that verified would carry a tag its
    text does not support. The words say what to do, and hold none of the need, the tag or the article.
    """

    def __init__(self) -> None:
        super().__init__(
            "The article does not support what you asked for. Reword the need, or try another article."
        )


class SourceNotAccessibleError(DomainError):
    """A card was asked for from a snapshot whose access status is not ACCESSIBLE.

    Never for a USER_SUPPLIED snapshot, whose status is only its user's report (`v1-e06-t08`).
    Raised before any model call; no card is made. Reported under `debate-research fetch`'s
    ``SOURCE_NOT_ACCESSIBLE``, the one code for a source the platform may not cut from.
    """

    ERROR_CODE: ClassVar[str] = SOURCE_NOT_ACCESSIBLE_CODE

    def __init__(self, snapshot_id: Ulid, access_status: AccessStatus) -> None:
        self.snapshot_id = snapshot_id
        """The snapshot asked for."""
        self.access_status = access_status
        """Its recorded access status."""
        super().__init__(
            f"snapshot {snapshot_id} is {access_status.value}, not ACCESSIBLE: no card is cut from it"
        )


class CardSelecting(Protocol):
    """Where a card's evidence is and what to mark in it, as a model answers; checked, never trusted.

    :class:`~debate_core.application.card_selection.CardSelector` is the production one: every answer
    goes through the fail-closed structured-output guard. CardService still cuts what it is given
    from the snapshot and refuses what does not fit, so a selector is never the last check.
    """

    async def select(
        self, loaded: LoadedSnapshot, research_need: str, card_type: CardType | None = None
    ) -> GeneratedCardSelection:
        """Where in `loaded` the evidence for `research_need` is, with a suggested tag; `card_type` is the
        type the card is cut for, when it is known."""
        ...

    async def mark_up(
        self, loaded: LoadedSnapshot, selected: GeneratedCardSelection, research_need: str
    ) -> GeneratedCardMarkup:
        """What to underline and highlight in `selected`."""
        ...
