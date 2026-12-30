"""What the Cut a card form offers, and which company its text goes to (`v1-e42-t04`)."""

from __future__ import annotations

from collections.abc import Collection
from datetime import date

import pytest
from tests.fixtures.card.card_world import REPOSITORY_ROOT

from debate_core.application import card_selection
from debate_core.application.cut_jobs.choices import (
    CutChoices,
    TopicChoice,
    card_type_name,
    what_a_card_type_shows,
)
from debate_core.application.cut_jobs.model_company import ModelCompany
from debate_core.application.query_expansion import load_argument_taxonomy
from debate_core.domain.model_contracts import ModelProvider
from debate_core.evidence.card_types import CardType
from debate_core.integrations.landscape.yaml_taxonomy_repository import load_topic_map
from debate_core.integrations.models.prompt_registry import PromptRegistry

TAXONOMY = load_argument_taxonomy(REPOSITORY_ROOT / "config" / "argument_taxonomy.yaml")
PROMPTS = PromptRegistry.load(REPOSITORY_ROOT / "prompts")
DATES = load_topic_map(REPOSITORY_ROOT / "config" / "landscape" / "topics.yaml")


def choices_from(providers: Collection[ModelProvider], day: date = date(2026, 12, 1)) -> CutChoices:
    return CutChoices.of(TAXONOMY, PROMPTS, providers, dates=DATES, day=day)


def test_the_cut_form_offers_the_topics_in_season_by_a_name_a_student_reads() -> None:
    choices = choices_from([ModelProvider.BEDROCK], date(2026, 11, 20))

    assert choices.topics == (
        TopicChoice("policy-2026-27-nhi", "Policy: national health insurance"),
        TopicChoice("ld-2026-nov-dec-de-extinction", "LD: de-extinction"),
    )


@pytest.mark.parametrize(
    ("pinned", "offered", "not_yet"),
    [
        (None, (), tuple(CardType)),
        (
            "1.4.0",
            (
                CardType.UNIQUENESS,
                CardType.LINK,
                CardType.INTERNAL_LINK,
                CardType.IMPACT,
                CardType.ANSWERS,
            ),
            (CardType.KRITIK,),
        ),
    ],
    ids=["none-pinned", "1.4.0-pinned"],
)
def test_the_cut_form_offers_the_card_types_the_pinned_version_guides_and_no_other(
    monkeypatch: pytest.MonkeyPatch,
    pinned: str | None,
    offered: tuple[CardType, ...],
    not_yet: tuple[CardType, ...],
) -> None:
    monkeypatch.setattr(card_selection, "CARD_SELECT_TYPED_VERSION", pinned)

    choices = choices_from([ModelProvider.BEDROCK])

    assert (choices.card_types, choices.types_not_offered) == (offered, not_yet)


def test_every_card_type_has_a_name_and_a_plain_line_of_its_own() -> None:
    lines = {what_a_card_type_shows(card_type) for card_type in CardType}

    assert len(lines) == len({card_type_name(card_type) for card_type in CardType}) == len(CardType)
    assert all(line.startswith("Shows ") and line.endswith(".") for line in lines)


@pytest.mark.parametrize(
    ("providers", "company"),
    [
        ([ModelProvider.BEDROCK], ModelCompany.AMAZON),
        ([ModelProvider.CLAUDE_PLATFORM_AWS], ModelCompany.ANTHROPIC),
        ([ModelProvider.ANTHROPIC_API], ModelCompany.ANTHROPIC),
        ([ModelProvider.BEDROCK, ModelProvider.ANTHROPIC_API], ModelCompany.ANTHROPIC),
    ],
)
def test_a_web_cuts_text_goes_to_the_company_that_keeps_it_longest(
    providers: list[ModelProvider], company: ModelCompany
) -> None:
    assert choices_from(providers).sent_to is company


@pytest.mark.parametrize("providers", [[], [ModelProvider.FAKE], [ModelProvider.BEDROCK, ModelProvider.FAKE]])
def test_a_provider_no_one_has_written_words_for_is_refused_and_never_called_amazon(
    providers: list[ModelProvider],
) -> None:
    with pytest.raises(ValueError, match="no company"):
        choices_from(providers)
