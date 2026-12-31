"""A position's summary written by a model: the model's answer, what is saved of it, and the coach's list.

`v1-e32-t70`. The report prints, above a position's table in `schools.md`, one or two sentences a model
wrote from the position's own scrubbed inputs. Three shapes:

* :class:`PositionSummaryAnswer`: what the model returns, each sentence with the ids of the inputs that say
  it. The schema of `prompts/landscape/position_summary.md`.
* :class:`SavedSummary`: what this machine keeps. The sentences, and digests: of the description, of every
  input it was written from, and of the inputs each sentence cites. Never an input's text, so nothing here
  can be searched for a removed school's words, and a removal deletes a caselist's whole file.
* :class:`SummaryRules`: `config/landscape/position_summaries.yaml`, the coach's file. Which prompt and model
  the coach's reading accepted, before which nothing is printed, and which positions get no summary.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Annotated, Final, Literal, Self

from pydantic import Field, StringConstraints, model_validator

from debate_core.domain.base import DomainModel, NonEmptyText, Sha256Hex
from debate_core.domain.landscape import PositionId, PositionKind

__all__ = [
    "MAX_SENTENCES",
    "AcceptedSummaries",
    "LeftOutKind",
    "LeftOutPosition",
    "PositionSummaryAnswer",
    "SavedSentence",
    "SavedSummary",
    "SummaryOutcome",
    "SummaryRules",
    "SummarySentence",
]

MAX_SENTENCES: Final = 2

_InputId = Annotated[str, StringConstraints(pattern=r"^i[0-9]{1,3}$")]


class SummarySentence(DomainModel):
    """One sentence of the model's answer."""

    text: NonEmptyText = Field(repr=False, description="One plain sentence of at most 30 words.")
    supports: tuple[_InputId, ...] = Field(
        min_length=1, description="The ids of the inputs that say it, the fewest that cover it."
    )


class PositionSummaryAnswer(DomainModel):
    """The summary of one position: no sentence when the inputs support none."""

    sentences: tuple[SummarySentence, ...] = Field(
        max_length=MAX_SENTENCES,
        description="What teams claim, then why they say it matters. Empty when the inputs say too little.",
    )


class SummaryOutcome(StrEnum):
    """What asking about a position came to. All but the first keep no sentence."""

    WRITTEN = "written"
    NOTHING = "nothing"
    """The model said the inputs support no sentence."""
    REFUSED = "refused"
    """The answer and its one retry both failed the checks."""
    NAME = "name"
    """The summary named a school, a team code or a tournament, when it was written or on a later run."""


class SavedSentence(DomainModel):
    text: NonEmptyText = Field(repr=False)
    cites: tuple[Sha256Hex, ...] = Field(min_length=1, description="The digest of each input that says it.")


class SavedSummary(DomainModel):
    """One position's summary as this machine keeps it, or that asking about it gave none."""

    topic_id: PositionId
    position_id: PositionId
    prompt_version: NonEmptyText
    model_id: NonEmptyText
    description: Sha256Hex = Field(description="The digest of the description it was written beside.")
    inputs: tuple[Sha256Hex, ...] = Field(description="The digest of each input it was written from.")
    outcome: SummaryOutcome
    sentences: tuple[SavedSentence, ...] = Field(default=(), max_length=MAX_SENTENCES)
    written_on: date

    @model_validator(mode="after")
    def _sentences_only_when_written(self) -> Self:
        if (self.outcome is SummaryOutcome.WRITTEN) != bool(self.sentences):
            raise ValueError(f"a summary whose outcome is {self.outcome.value} has {len(self.sentences)}")
        return self


class AcceptedSummaries(DomainModel):
    """The prompt version and model whose 20 summaries the coach read and passed."""

    prompt_version: NonEmptyText
    model_id: NonEmptyText


class LeftOutPosition(DomainModel):
    """One position that gets no summary, by its id, in every topic that has it."""

    position: PositionId
    reason: NonEmptyText


class LeftOutKind(DomainModel):
    """Every position of one kind within one topic: none gets a summary."""

    topic: PositionId
    kind: PositionKind
    reason: NonEmptyText


class SummaryRules(DomainModel):
    """The coach's file: what was accepted, and what gets no summary. An empty one prints nothing."""

    schema_version: Literal[1] = 1
    accepted: AcceptedSummaries | None = Field(
        default=None, description="None until the coach's reading passes: nothing is printed or asked."
    )
    left_out: tuple[LeftOutPosition | LeftOutKind, ...] = ()

    def leaves_out(self, topic_id: str, position_id: str, kind: PositionKind) -> bool:
        return any(
            one.position == position_id
            if isinstance(one, LeftOutPosition)
            else (one.topic, one.kind) == (topic_id, kind)
            for one in self.left_out
        )
