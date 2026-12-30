"""What the Cut a card form offers: topics, card types and the company that runs the AI (`v1-e42-t04`).

All three are read from committed files: the topics from `config/argument_taxonomy.yaml`, less those out of
season (:mod:`~debate_core.application.cut_jobs.topics_in_season`), the types from the pinned `card.select`
version's own text (:func:`~debate_core.application.card_selection.offered_card_types`), and the company from
the routing file. So the form follows a promotion when the tub is next deployed, with nothing here changed.

**Card types.** None are offered while no typed version is pinned, and then the form has no picker. Where
some are, a cut must name one (the PM, 2026-12-26). :func:`what_a_card_type_shows` is a plain line for a
student who does not know the debate word. Nothing here says which one to choose.
"""

from __future__ import annotations

from collections.abc import Collection
from dataclasses import dataclass
from datetime import date
from typing import Final

from debate_core.application.card_selection import offered_card_types
from debate_core.application.cut_jobs.model_company import ModelCompany, company_holding
from debate_core.application.cut_jobs.topics_in_season import topics_in_season
from debate_core.application.structured_output import PromptCatalog
from debate_core.domain.argument_taxonomy import ArgumentTaxonomy
from debate_core.domain.caselist.values import Event
from debate_core.domain.landscape import TopicMap
from debate_core.domain.model_contracts import ModelProvider
from debate_core.evidence.card_types import CardType

__all__ = ["CutChoices", "TopicChoice", "card_type_name", "event_name", "what_a_card_type_shows"]

_NAMES: Final = {
    CardType.UNIQUENESS: "Uniqueness",
    CardType.LINK: "Link",
    CardType.INTERNAL_LINK: "Internal link",
    CardType.IMPACT: "Impact",
    CardType.ANSWERS: "Answers",
    CardType.KRITIK: "Kritik",
}

_SHOWS: Final = {
    CardType.UNIQUENESS: "Shows how things are now, before anything changes.",
    CardType.LINK: "Shows that the plan or position causes the change you are arguing about.",
    CardType.INTERNAL_LINK: "Shows how that change leads to the final harm or benefit.",
    CardType.IMPACT: "Shows what the final harm or benefit is, and why it matters.",
    CardType.ANSWERS: "Shows why something the other side argues is wrong.",
    CardType.KRITIK: "Shows what is wrong with the thinking behind the other side's position.",
}

_EVENTS: Final = {"POLICY": "Policy"}
"""How an event is written for a reader, where that is not its own value."""


def event_name(event: Event) -> str:
    """`event` as a reader is shown it: `Policy`, `LD`."""
    return _EVENTS.get(event.value, event.value)


def card_type_name(card_type: CardType) -> str:
    return _NAMES[card_type]


def what_a_card_type_shows(card_type: CardType) -> str:
    """One plain sentence on what a card of this type proves."""
    return _SHOWS[card_type]


@dataclass(frozen=True, slots=True)
class TopicChoice:
    topic_id: str
    label: str


@dataclass(frozen=True, slots=True)
class CutChoices:
    """What a student may choose from, and who is sent what they typed."""

    topics: tuple[TopicChoice, ...]
    card_types: tuple[CardType, ...]
    """The types a cut may be, and must name one of; none while no typed version is pinned."""
    sent_to: ModelCompany

    @classmethod
    def of(
        cls,
        taxonomy: ArgumentTaxonomy,
        prompts: PromptCatalog,
        providers: Collection[ModelProvider],
        *,
        dates: TopicMap,
        day: date,
    ) -> CutChoices:
        """What is offered on `day`. `providers` are those the card prompts are routed to, and `dates` says
        when each topic is debated."""
        offered = offered_card_types(prompts)
        return cls(
            topics=tuple(
                TopicChoice(
                    topic.id,
                    f"{event_name(topic.format)}: {topic.variables['topic']}",
                )
                for topic in topics_in_season(taxonomy.topics, dates, day)
            ),
            card_types=tuple(card_type for card_type in CardType if card_type in offered),
            sent_to=company_holding(providers),
        )

    @property
    def types_not_offered(self) -> tuple[CardType, ...]:
        return tuple(card_type for card_type in CardType if card_type not in self.card_types)
