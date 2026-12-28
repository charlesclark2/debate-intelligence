"""What a model may answer when it selects a card or marks one up: places, labels and reasons, no quotes.

ADR-0006 says the model selects and never authors evidence. These schemas are the part of that rule a
model sees. A card selection (`card.select`, `prompts/card/select.md`) names where the evidence is,
as paragraph numbers and offsets into the paragraph-numbered snapshot
(:mod:`debate_core.evidence.numbered_snapshot`), with a suggested tag, a rationale and a confidence.
A markup answer (`card.markup`, `prompts/card/markup.md`) names what to underline and highlight in
that selection, the same way. No field anywhere takes evidence or quoted text, and the model's
free text (the tag and the rationales) is checked by :mod:`debate_core.evidence.selection_guard`
for runs of the snapshot's own words before anything uses it.

## Offsets

A passage or a span names a paragraph by the number shown as `[PN]` in the prompt, counted from 1,
and offsets into **that paragraph's normalized text**: half-open, in Python `str` indices (code
points), 0 being the paragraph's first character.
:class:`~debate_core.evidence.numbered_snapshot.NumberedSnapshot` turns them into offsets into
the snapshot's normalized text, the unit span extraction
(`v1-e03-t03`) takes. Offsets that the schema alone can refuse (negative ones, paragraph 0) are
refused here; the rest depend on the snapshot and are the guard's.

## Strict, closed and frozen

Every model refuses keys it does not declare, at every depth (`extra="forbid"`), and is frozen. The
structured-output guard validates answers in pydantic's strict JSON mode (v1-e05-t05), so `"3"` is
not an offset either.

## Provenance

What is kept of an answer is a :class:`GeneratedCardSelection` or :class:`GeneratedCardMarkup`:
the answer, the snapshot it is about, and a
:class:`~debate_core.domain.provenance.SourcedArtifactMetadata`, the metadata
`response.metadata.with_inputs(snapshot_ids=..., retrieval_ids=...)` returns. That metadata is a
required field of a type the bare `response.metadata` is not, so neither artifact can be built or
loaded without the call's provenance and the inputs it was given (the PM's amendment of
2026-10-19, ac5).
"""

from __future__ import annotations

from enum import StrEnum
from typing import Annotated, Final, Self

from pydantic import Field, StringConstraints, model_validator

from debate_core.domain import SpanPurpose, SpanStyle
from debate_core.domain.base import DomainModel, Ulid
from debate_core.domain.provenance import SourcedArtifactMetadata

__all__ = [
    "CARD_EXTEND_PROMPT_ID",
    "CARD_MARKUP_PROMPT_ID",
    "CARD_MARK_AGAIN_PROMPT_ID",
    "CARD_SELECT_AGAIN_PROMPT_ID",
    "CARD_SELECT_PROMPT_ID",
    "MAX_MARKUP_SPANS",
    "MAX_PASSAGES",
    "MAX_RATIONALE_CHARACTERS",
    "MAX_TAG_CHARACTERS",
    "ArgumentRole",
    "CardSelection",
    "CutExtension",
    "CutPart",
    "CutPartKind",
    "CutTrim",
    "GeneratedCardMarkup",
    "GeneratedCardSelection",
    "LabelledCutExtension",
    "MarkedAgain",
    "MarkupSpan",
    "MarkupSuggestion",
    "NeedAlignment",
    "PassedPart",
    "PassedPartKind",
    "SecondAnswer",
    "SecondLook",
    "SecondSelection",
    "SelectedAgain",
    "SelectedPassage",
    "TagSuggestion",
    "TrimLook",
]

CARD_SELECT_PROMPT_ID: Final = "card.select"
"""The registered prompt that answers with a :class:`CardSelection`."""

CARD_MARKUP_PROMPT_ID: Final = "card.markup"
"""The registered prompt that answers with a :class:`MarkupSuggestion`."""

CARD_EXTEND_PROMPT_ID: Final = "card.extend"
"""The registered prompt that answers with a :class:`CutExtension` (v1-e09-t46)."""

CARD_TRIM_PROMPT_ID: Final = "card.trim"
"""The prompt that answers with a :class:`CutTrim` (v1-e09-t56)."""

CARD_SELECT_AGAIN_PROMPT_ID: Final = "card.select_again"
"""The prompt that asks `card.select`'s request once more, for one passage (v1-e09-t73)."""

CARD_MARK_AGAIN_PROMPT_ID: Final = "card.mark_again"
"""The prompt that asks `card.markup`'s request once more when its answer underlined every word of the cut
(v1-e09-t58). It answers in the schema of the `card.markup` version it carries."""

MAX_TAG_CHARACTERS: Final = 300
"""Longest tag a model may suggest. A tag is one claim sentence; this only stops an essay."""

MAX_RATIONALE_CHARACTERS: Final = 1000
"""Longest rationale a model may give for a selection or a markup."""

MAX_PASSAGES: Final = 12
"""Most passages one selection may name. A card is one passage, or a few with cuts between them."""

MAX_MARKUP_SPANS: Final = 300
"""Most underline and highlight spans one markup answer may name.

300 since v1-e09-t13 (the PM's ruling Q3 of 2026-12-15), 100 before: a coach underlines in many
phrase-length fragments, and the densest golden card has 133 runs. A fixed limit, because a JSON schema's
`maxItems` is one; a limit relative to the card would be a guard problem, which refuses the card after
its repair. `card.markup` 1.0.0 to 1.2.0 still tell the model 100.
"""

ParagraphNumber = Annotated[int, Field(ge=1, description="The paragraph's number, N in its [PN] label.")]
"""The number a paragraph is shown with in the numbered snapshot, counted from 1."""

ParagraphOffset = Annotated[int, Field(ge=0)]
"""A character offset into one paragraph's normalized text, in code points."""

ModelText = Annotated[str, StringConstraints(min_length=1, pattern=r"\S")]
"""Free text a model writes: not empty and not only whitespace. Never stripped or otherwise changed."""


class ArgumentRole(StrEnum):
    """What a card does for the argument the research need belongs to."""

    UNIQUENESS = "uniqueness"
    """The status quo: the link or impact has not happened yet, or is about to."""

    LINK = "link"
    """The plan or the opponent's action causes the effect the argument needs."""

    INTERNAL_LINK = "internal_link"
    """One step of the chain between the link and the impact."""

    IMPACT = "impact"
    """Why the outcome at the end of the chain matters."""


class NeedAlignment(StrEnum):
    """How closely the selected evidence answers the research need it was asked for."""

    DIRECT = "direct"
    """The evidence makes the claim the need asks for."""

    PARTIAL = "partial"
    """The evidence supports part of the claim, or a narrower one."""

    TANGENTIAL = "tangential"
    """The evidence is related but does not make the claim; a weak card."""


class SelectedPassage(DomainModel):
    """One contiguous passage, from `start_offset` in `first_paragraph` to `end_offset` in `last_paragraph`.

    A passage over whole paragraphs leaves both offsets at their defaults. A passage inside one
    paragraph has `first_paragraph == last_paragraph`. Several passages make a card with cuts:
    whatever lies between them is omitted, and shown as omitted, never filled in.
    """

    first_paragraph: ParagraphNumber
    last_paragraph: ParagraphNumber
    start_offset: ParagraphOffset = Field(
        default=0,
        description="Where the passage starts, in first_paragraph's text; 0 is its first character.",
    )
    end_offset: Annotated[int, Field(ge=1)] | None = Field(
        default=None,
        description="Where the passage ends (exclusive), in last_paragraph's text; null for its end.",
    )


class TagSuggestion(DomainModel):
    """The tag a model suggests for a card: one claim sentence, what it does, and how well it fits."""

    text: ModelText = Field(
        max_length=MAX_TAG_CHARACTERS,
        description="The tag: one concise claim sentence in the model's own words, never quoted text.",
    )
    argument_role: ArgumentRole = Field(description="What the card does for the argument.")
    need_alignment: NeedAlignment = Field(description="How closely the card answers the research need.")
    confidence: float = Field(ge=0.0, le=1.0, description="The model's confidence in the tag, 0 to 1.")


class CardSelection(DomainModel):
    """The answer to `card.select`: where a card's evidence is, and a suggested tag. Never the evidence."""

    passages: tuple[SelectedPassage, ...] = Field(
        min_length=1, max_length=MAX_PASSAGES, description="The passages the card's evidence is cut from."
    )
    tag: TagSuggestion = Field(description="The suggested tag.")
    rationale: ModelText = Field(
        max_length=MAX_RATIONALE_CHARACTERS,
        description="Why this evidence answers the need, in the model's own words, never quoted text.",
    )
    confidence: float = Field(ge=0.0, le=1.0, description="The model's confidence in the selection, 0 to 1.")


class CutExtension(DomainModel):
    """The answer to `card.extend`: the first and last paragraph of the whole card. Numbers only."""

    first_paragraph: ParagraphNumber
    last_paragraph: ParagraphNumber


class PassedPartKind(StrEnum):
    """What a part a second look passes does for the claim, as `card.extend` 2.0.0 labels it."""

    ARGUMENT = "argument"
    """It adds a reason, evidence or a consequence the cut lacks."""

    SETUP = "setup"
    """What a listener needs to follow the argument."""

    ASIDE = "aside"
    """A short turn away, with argument or setup right after it."""

    REPEATS = "repeats"
    """It makes again a point the cut already proves. The card stops before it."""

    ELSEWHERE = "elsewhere"
    """A stretch about something the need does not ask about. The card stops before it."""


class PassedPart(DomainModel):
    """A run of paragraphs outside a cut and what it does, labelled before the ends are chosen."""

    first_paragraph: ParagraphNumber
    last_paragraph: ParagraphNumber
    does: PassedPartKind


class OverruledNumber(StrEnum):
    """How one of a labelled answer's two numbers disagreed with its own labels, which then set that end of
    the card (the PM's ruling of 2026-12-26, v1-e09-t56)."""

    REPEATS_OR_ELSEWHERE = "repeats_or_elsewhere"
    """It took in a part labelled as a repeat or as about something else."""

    ASIDE = "aside"
    """It ended the card on an aside."""

    NO_LABEL = "no_label"
    """It ended the card on a paragraph no part names."""

    SHORT_OF_ITS_LABELS = "short_of_its_labels"
    """It stopped before a part labelled argument or setup."""


class LabelledCutExtension(DomainModel):
    """The answer to `card.extend` from 2.0.0: the parts passed on each side of the cut, then the whole
    card's first and last paragraph (v1-e09-t56). Numbers and labels only.

    Where a number and the labels disagree, the labels set that end of the card
    (:func:`~debate_core.evidence.cut_extension.read_labels`).
    """

    before: tuple[PassedPart, ...] = Field(
        default=(), description="The parts before the cut, the nearest to it first; none when there are none."
    )
    after: tuple[PassedPart, ...] = Field(
        default=(), description="The parts after the cut, the nearest to it first; none when there are none."
    )
    first_paragraph: ParagraphNumber
    last_paragraph: ParagraphNumber


class CutPartKind(StrEnum):
    """What a part of a joined cut does for the claim, as `card.trim` labels it."""

    ARGUMENT = "argument"
    """It makes the claim, gives a reason or evidence for it, or sets out a consequence of it."""

    SETUP = "setup"
    """What a listener needs to follow the argument."""

    ASIDE = "aside"
    """A short turn away, after which the author comes back to the claim."""

    ELSEWHERE = "elsewhere"
    """A stretch about something else."""


class CutPart(DomainModel):
    """A run of a cut's paragraphs and what it does. A model labels them before it chooses the ends."""

    first_paragraph: ParagraphNumber
    last_paragraph: ParagraphNumber
    does: CutPartKind


class CutTrim(DomainModel):
    """The answer to `card.trim`: the cut's parts, then the card's first and last paragraph. No text.

    The parts are how the model works through the cut on a route with no thinking step. Nothing reads them:
    the two numbers alone say where the card starts and ends.
    """

    parts: tuple[CutPart, ...] = Field(min_length=1, description="The cut's parts, in order.")
    first_paragraph: ParagraphNumber
    last_paragraph: ParagraphNumber


class SecondLook(DomainModel):
    """What a second look at a cut was asked about, and the call that answered (v1-e09-t46).

    Kept beside the selection it may have lengthened, so the first cut is never lost. `metadata` is None
    when the answer and its repair were both unusable, and the first cut stands.
    """

    first_paragraph: ParagraphNumber
    """The first cut's first paragraph."""
    last_paragraph: ParagraphNumber
    """The first cut's last paragraph."""
    metadata: SourcedArtifactMetadata | None = None
    overruled: tuple[OverruledNumber, ...] = Field(default=(), exclude_if=lambda kinds: not kinds)
    """Why the labels, and not the answer's number, set an end of the card: one for each such end, the start
    first (v1-e09-t56)."""


class TrimLook(DomainModel):
    """What `card.trim` was asked about a joined cut, and the call that answered (v1-e09-t56).

    Kept beside the selection it may have shortened, so the whole cut is never lost. `metadata` is None when
    the answer and its repair were both unusable, one cut off at the token limit included, and the cut
    stands whole.
    """

    first_paragraph: ParagraphNumber
    """The joined cut's first paragraph."""
    last_paragraph: ParagraphNumber
    """The joined cut's last paragraph."""
    metadata: SourcedArtifactMetadata | None = None


class MarkupSpan(DomainModel):
    """Characters `[start_offset, end_offset)` of paragraph `paragraph`, underlined or highlighted.

    `style` and `purpose` are the enums a card's :class:`~debate_core.domain.CardSpan` uses, so a span
    maps onto a card without translation (`v1-e03-t07`).
    """

    paragraph: ParagraphNumber
    start_offset: ParagraphOffset = Field(description="Where the span starts, in the paragraph's text.")
    end_offset: Annotated[int, Field(ge=1)] = Field(
        description="Where the span ends (exclusive), in the paragraph's text."
    )
    style: SpanStyle = Field(
        description=(
            "highlight: the words read aloud in the round; underline: the argument around and between them, "
            "not read aloud. Every highlight lies inside an underline."
        )
    )
    purpose: SpanPurpose | None = Field(
        default=None, description="What argumentative work the marked words do, when the model can say."
    )


class MarkupSuggestion(DomainModel):
    """The answer to `card.markup`: what to underline and highlight in a selection. Never the words."""

    spans: tuple[MarkupSpan, ...] = Field(
        min_length=1, max_length=MAX_MARKUP_SPANS, description="The underlines and highlights."
    )
    rationale: ModelText = Field(
        max_length=MAX_RATIONALE_CHARACTERS,
        description="Why these words carry the argument, in the model's own words, never quoted text.",
    )


class SecondSelection(StrEnum):
    """What became of the one second answer a selection of far-apart passages is asked for (v1-e09-t73).

    The first answer stands whole for every value but :attr:`KEPT`."""

    KEPT = "kept"
    """It names one nearby passage, and is the card's selection."""
    SEVERAL_PASSAGES = "several_passages"
    """It names several passages again."""
    ELSEWHERE = "elsewhere"
    """Its passage shares no paragraph with one the first answer named."""
    HOLDS_A_FAR_GAP = "holds_a_far_gap"
    """Its passage holds all the text of a gap that caused the question."""
    SUPPORTS_LESS = "supports_less"
    """It says its evidence supports the need less than the first answer's does."""
    UNUSABLE = "unusable"
    """It and its one repair were both refused by the guard."""
    NOT_GIVEN = "not_given"
    """The budget or the provider refused the call, or a job's time ran out."""


class SelectedAgain(DomainModel):
    """The second question a selection was asked, `card.select_again`, and what became of it (v1-e09-t73)."""

    second: SecondSelection
    metadata: SourcedArtifactMetadata | None = Field(
        default=None, description="The second call's provenance when its answer is the one kept."
    )

    @model_validator(mode="after")
    def _a_kept_answer_names_its_call(self) -> Self:
        if (self.second is SecondSelection.KEPT) != (self.metadata is not None):
            raise ValueError("a second answer names its call when it is kept, and only then")
        return self


class GeneratedCardSelection(DomainModel):
    """A card selection as kept: the answer, the snapshot it selects from, and where it came from.

    `metadata` is the call's provenance with its inputs recorded, and must name exactly this
    snapshot, so a selection cannot be kept apart from the text its offsets refer to.
    """

    snapshot_id: Ulid = Field(description="The snapshot whose numbered text the selection was made in.")
    selection: CardSelection = Field(description="The model's answer, as the guard accepted it.")
    metadata: SourcedArtifactMetadata = Field(
        description="The call's provenance and the inputs it was given."
    )
    characters_joined: int = Field(
        default=0,
        ge=0,
        description="How many characters lay between the answer's passages and were taken into the cut.",
    )
    joined_passages_touch: bool = Field(
        default=False,
        exclude=True,
        description="Whether the answer's passages were joined with no word between them. Never serialized.",
    )
    joins_distant_parts: bool | None = Field(
        default=None,
        exclude=True,
        description="Whether the cut still holds a far gap between two of the answer's passages, or None "
        "when nobody measured. Never serialized.",
    )
    rationale_shortened_from: int | None = Field(
        default=None,
        gt=MAX_RATIONALE_CHARACTERS,
        exclude_if=lambda characters: characters is None,
        description="How many characters the model's rationale had before code shortened it to the limit, or "
        "None when it is kept as the model wrote it.",
    )
    second_look: SecondLook | None = Field(
        default=None,
        exclude_if=lambda look: look is None,
        description="The second look the cut was given, or None when the selector gives none.",
    )

    trim: TrimLook | None = Field(
        default=None,
        exclude_if=lambda look: look is None,
        description="The trim a joined cut was asked for, or None when none was.",
    )
    selected_again: SelectedAgain | None = Field(
        default=None,
        exclude_if=lambda again: again is None,
        description="The second question asked because the passages lay far apart, or None when none was.",
    )

    @model_validator(mode="after")
    def _metadata_names_this_selection(self) -> Self:
        _require_provenance(self.metadata, CARD_SELECT_PROMPT_ID, self.snapshot_id)
        if self.second_look is not None and self.second_look.metadata is not None:
            _require_provenance(self.second_look.metadata, CARD_EXTEND_PROMPT_ID, self.snapshot_id)
        if self.trim is not None and self.trim.metadata is not None:
            _require_provenance(self.trim.metadata, CARD_TRIM_PROMPT_ID, self.snapshot_id)
        if self.selected_again is not None and self.selected_again.metadata is not None:
            _require_provenance(self.selected_again.metadata, CARD_SELECT_AGAIN_PROMPT_ID, self.snapshot_id)
        return self


class SecondAnswer(StrEnum):
    """What became of the one second answer a cut with every word underlined is asked for (v1-e09-t58)."""

    KEPT = "kept"
    """It leaves a word without underlining, and is the card's markup."""
    EVERY_WORD_AGAIN = "every_word_again"
    """It underlines every word too, so the first answer stands."""
    UNUSABLE = "unusable"
    """It and its one repair were both refused by the guard, so the first answer stands."""
    NOT_GIVEN = "not_given"
    """The budget or the provider refused the call, or a job's time ran out, so the first answer stands."""


class MarkedAgain(DomainModel):
    """The second question a markup was asked, `card.mark_again`, and what became of it (v1-e09-t58)."""

    second: SecondAnswer
    metadata: SourcedArtifactMetadata | None = Field(
        default=None, description="The second call's provenance when its answer is the one kept."
    )

    @model_validator(mode="after")
    def _a_kept_answer_names_its_call(self) -> Self:
        if (self.second is SecondAnswer.KEPT) != (self.metadata is not None):
            raise ValueError("a second answer names its call when it is kept, and only then")
        return self


class GeneratedCardMarkup(DomainModel):
    """A markup answer as kept: the spans, the snapshot they mark, and where they came from."""

    snapshot_id: Ulid = Field(description="The snapshot whose numbered text the spans point into.")
    markup: MarkupSuggestion = Field(description="The model's answer, as the guard accepted it.")
    metadata: SourcedArtifactMetadata = Field(
        description="The call's provenance and the inputs it was given."
    )
    rationale_shortened_from: int | None = Field(
        default=None,
        gt=MAX_RATIONALE_CHARACTERS,
        exclude_if=lambda characters: characters is None,
        description="How many characters the model's rationale had before code shortened it to the limit, or "
        "None when it is kept as the model wrote it.",
    )
    marked_again: MarkedAgain | None = Field(
        default=None,
        exclude_if=lambda asked: asked is None,
        description="The second question asked about the cut because the first answer underlined every word, "
        "or None when it was not asked. `metadata` stays the first call's, whose request the second carried.",
    )
    every_word_underlined: bool = Field(
        default=False,
        exclude_if=lambda full: not full,
        description="Whether the markup kept underlines every word of the cut. Only a selector that asks "
        "again measures it.",
    )
    whole_sentences_left_off: bool = Field(
        default=False,
        exclude_if=lambda left_off: not left_off,
        description="Whether growing the underlining to whole sentences would have underlined every word, so "
        "the model's own underlining was kept.",
    )

    @model_validator(mode="after")
    def _metadata_names_this_markup(self) -> Self:
        _require_provenance(self.metadata, CARD_MARKUP_PROMPT_ID, self.snapshot_id)
        if self.marked_again is not None and self.marked_again.metadata is not None:
            _require_provenance(self.marked_again.metadata, CARD_MARK_AGAIN_PROMPT_ID, self.snapshot_id)
        return self


def _require_provenance(metadata: SourcedArtifactMetadata, prompt_id: str, snapshot_id: str) -> None:
    if metadata.prompt_id != prompt_id:
        raise ValueError(f"the metadata is for prompt {metadata.prompt_id}, not {prompt_id}")
    if metadata.snapshot_ids != (snapshot_id,):
        raise ValueError(
            f"the metadata records {len(metadata.snapshot_ids)} snapshot inputs; it must record exactly "
            f"the snapshot {snapshot_id}"
        )
