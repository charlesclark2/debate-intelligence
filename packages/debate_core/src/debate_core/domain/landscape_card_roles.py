"""A card's role sorted by a model: the model's answer, what is saved of it, and the switch (`v1-e32-t76`).

For a card that no team labelled, a model may choose its role in the disadvantage or advantage it is counted
under. Three shapes:

* :class:`CardRoleAnswers`: what the model returns, one role per card id and how sure it is. The schema of
  `prompts/landscape/card_role.md`. It has no free text, so an answer can name nobody.
* :class:`SavedRole`: what this machine keeps. Digests of what was sent, the role and the day. Never a tag.
* :class:`CardRoleRules`: `config/landscape/card_roles.yaml`. Which prompt and model the coach's sample
  accepted, for each event apart; before that, nothing is asked and no report changes.
"""

from __future__ import annotations

from datetime import date
from enum import StrEnum
from typing import Annotated, Final, Literal, Self

from pydantic import Field, StringConstraints, model_validator

from debate_core.domain.base import DomainModel, NonEmptyText, Sha256Hex
from debate_core.domain.caselist import Event
from debate_core.domain.landscape import PositionId

__all__ = [
    "CARDS_PER_CALL",
    "AcceptedRoles",
    "AcceptedRolesByEvent",
    "CardRole",
    "CardRoleAnswer",
    "CardRoleAnswers",
    "CardRoleRules",
    "SavedRole",
    "Sureness",
]

CARDS_PER_CALL: Final = 20


class CardRole(StrEnum):
    """What the model may say a card is. The last three fill nothing."""

    UNIQUENESS = "uniqueness"
    LINK = "link"
    INTERNAL_LINK = "internal_link"
    IMPACT = "impact"
    INHERENCY = "inherency"
    SOLVENCY = "solvency"
    FRAMEWORK = "framework"
    ANSWER = "answer"
    """The other side's argument against this one."""
    REPLY = "reply"
    """The side that runs this argument defends it, and the card proves none of its parts."""
    UNCLEAR = "unclear"


class Sureness(StrEnum):
    SURE = "sure"
    LIKELY = "likely"
    GUESS = "guess"


class CardRoleAnswer(DomainModel):
    """One card's role."""

    id: Annotated[str, StringConstraints(pattern=r"^c[0-9]{1,2}$")] = Field(
        description="The card's id, as sent."
    )
    role: CardRole = Field(description="One of the roles listed for this argument.")
    sure: Sureness = Field(
        description="sure: the tag itself says it. likely: the cards beside it settle it. guess: less."
    )


class CardRoleAnswers(DomainModel):
    """The role of every card sent, once each."""

    cards: tuple[CardRoleAnswer, ...] = Field(min_length=1, max_length=CARDS_PER_CALL)


class SavedRole(DomainModel):
    """One card's answer as this machine keeps it, or that asking about it gave none."""

    topic_id: PositionId
    position_id: PositionId
    card: Sha256Hex = Field(description="The digest of what was sent of the card: its tag and what is by it.")
    about: Sha256Hex = Field(description="The digest of what was sent of the position.")
    prompt_version: NonEmptyText
    model_id: NonEmptyText
    role: CardRole | None = Field(description="None when the answer and its one retry were both refused.")
    sure: Sureness | None
    saved_on: date

    @model_validator(mode="after")
    def _sure_of_a_role(self) -> Self:
        if (self.role is None) != (self.sure is None):
            raise ValueError("a saved role says how sure it is, and a refused answer says neither")
        return self


class AcceptedRoles(DomainModel):
    """The prompt version and model whose sample the coach's picks passed."""

    prompt_version: NonEmptyText
    model_id: NonEmptyText


class AcceptedRolesByEvent(DomainModel):
    """The switch, one for each event: an event whose own cards came out under the mark stays off."""

    policy: AcceptedRoles | None = None
    ld: AcceptedRoles | None = None


class CardRoleRules(DomainModel):
    """`config/landscape/card_roles.yaml`. An empty one changes no report."""

    schema_version: Literal[1] = 1
    accepted: AcceptedRolesByEvent = AcceptedRolesByEvent()

    def accepted_for(self, event: Event | None) -> AcceptedRoles | None:
        return {Event.POLICY: self.accepted.policy, Event.LD: self.accepted.ld}.get(event) if event else None
