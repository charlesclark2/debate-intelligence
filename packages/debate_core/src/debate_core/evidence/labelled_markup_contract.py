"""What a model may answer to `card.markup` 2.0.0: sentences and words by number (v1-e09-t18).

`card.markup` 1.x answers with character offsets
(:class:`~debate_core.evidence.selection_contract.MarkupSuggestion`), which its models cannot count. From
2.0.0 the source is shown with a label on each sentence and a number on each word, and a span names those
(ADR-0022). :mod:`debate_core.evidence.labelled_passages` renders them and turns an answer into a
`MarkupSuggestion`, which is what every check, card and store takes; an answer of this type is never kept.

Like every model-facing schema here it has no field for evidence text (ADR-0006), and refuses one.
"""

from __future__ import annotations

from typing import Annotated, Final

from pydantic import Field

from debate_core.domain import SpanPurpose, SpanStyle
from debate_core.domain.base import DomainModel
from debate_core.evidence.selection_contract import (
    MAX_MARKUP_SPANS,
    MAX_RATIONALE_CHARACTERS,
    ModelText,
)

__all__ = ["LabelledMarkup", "LabelledSpan"]

_Number = Annotated[int, Field(ge=1)]
_FIRST_WORD: Final = (
    "For a phrase, the number shown before its first word, in first_sentence. Null starts the span at that "
    "sentence's first word."
)
_LAST_WORD: Final = (
    "For a phrase, the number shown before its last word, in last_sentence; that word is included. Null ends "
    "the span at that sentence's last word."
)


class LabelledSpan(DomainModel):
    """A run of words of one paragraph, from a word of one sentence to a word of the same or a later one."""

    paragraph: _Number = Field(description="N in the [PN.SM] label of the sentences the span is in.")
    first_sentence: _Number = Field(description="M in the [PN.SM] label of the sentence the span starts in.")
    last_sentence: _Number = Field(description="M in the [PN.SM] label of the sentence the span ends in.")
    first_word: _Number | None = Field(default=None, description=_FIRST_WORD)
    last_word: _Number | None = Field(default=None, description=_LAST_WORD)
    style: SpanStyle = Field(
        description=(
            "highlight: the words read aloud in the round; underline: the argument around and between them, "
            "not read aloud. Every highlight lies inside an underline."
        )
    )
    purpose: SpanPurpose | None = Field(
        default=None, description="What argumentative work the marked words do, when the model can say."
    )


class LabelledMarkup(DomainModel):
    """The answer to `card.markup` 2.0.0: what to underline and highlight, by label. Never the words."""

    spans: tuple[LabelledSpan, ...] = Field(
        min_length=1, max_length=MAX_MARKUP_SPANS, description="The underlines and highlights."
    )
    rationale: ModelText = Field(
        max_length=MAX_RATIONALE_CHARACTERS,
        description="Why these words carry the argument, in the model's own words, never quoted text.",
    )
