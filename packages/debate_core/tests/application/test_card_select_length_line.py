"""card.select 1.9.0: 1.4.0 with the line on length changed, for the five guided types alone (v1-e09-t61).

A recording of 1.9.0 is read as what that one line does, so any other changed word would make it say
something else. A kritik and a cut with no type must send 1.4.0's own words: the promotion gate counts a type
as guided when its text differs from the text for no type, and no held-out kritik has a score.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

import pytest
from pydantic import JsonValue

from debate_core.domain.model_contracts import ModelPrompt, RenderedPrompt
from debate_core.evidence.card_types import CardType
from debate_core.evidence.selection_contract import CARD_SELECT_PROMPT_ID
from debate_core.integrations.models.prompt_registry import PromptRegistry

REPO_ROOT: Final = Path(__file__).resolve().parents[4]
BASE: Final = "1.4.0"
LENGTH_LINE: Final = "1.9.0"
USUAL_LENGTH: Final = (
    "- A finished card usually runs to 250 to 750 words. When the source's argument is shorter than 250 "
    "words, cut the argument and do not pad it. Never cut more than the argument, and never stop partway "
    "through the warrant."
)
FINISHED: Final = {
    CardType.IMPACT: "the claim, the reasons and evidence the author gives for it, and every consequence the "
    "author draws from it.",
    **dict.fromkeys(
        (CardType.UNIQUENESS, CardType.LINK, CardType.INTERNAL_LINK, CardType.ANSWERS),
        "the claim, and the reasons and evidence the author gives for it.",
    ),
}
"""What a finished card holds, by type. The coach, 2026-12-27: consequences belong only to impact cards."""


def _length_line(card_type: CardType) -> str:
    """The line the coach approved on 2026-12-27, whole."""
    return (
        "- A card is as long as the argument it holds. Some are a single paragraph, and some run section "
        "after section. Do not pad a short argument, and do not stop a long one because it is getting long. "
        f"The card is finished when it holds {FINISHED[card_type]} If the next paragraphs carry that same "
        "argument on, the card goes on, and a short aside does not end it when the argument comes back. If "
        "they turn to another claim, take up another objection, or go into detail the claim does not need, "
        "the card ends before them. Never cut more than the argument, and never stop partway through the "
        "warrant."
    )


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    return PromptRegistry.load(REPO_ROOT / "prompts")


def _render(registry: PromptRegistry, version: str, card_type: CardType | None) -> RenderedPrompt:
    variables: dict[str, JsonValue] = {
        "research_need": "Harbor DA link: dredging cuts closes the channel to cargo",
        "numbered_snapshot": "[P1] One invented paragraph.\n\n[P2] Another invented paragraph.",
        "card_type": None if card_type is None else card_type.value,
    }
    return registry.render(
        ModelPrompt(prompt_id=CARD_SELECT_PROMPT_ID, prompt_version=version, variables=variables)
    )


@pytest.mark.parametrize("card_type", list(FINISHED))
def test_a_guided_type_is_sent_the_new_line_and_every_other_word_of_1_4_0(
    registry: PromptRegistry, card_type: CardType
) -> None:
    before, after = _render(registry, BASE, card_type), _render(registry, LENGTH_LINE, card_type)

    assert before.system is not None
    assert before.system.count(USUAL_LENGTH) == 1
    assert after.system == before.system.replace(USUAL_LENGTH, _length_line(card_type))
    assert after.user == before.user


@pytest.mark.parametrize("card_type", [None, *(one for one in CardType if one not in FINISHED)])
def test_a_kritik_and_a_cut_with_no_type_are_sent_exactly_what_1_4_0_sends(
    registry: PromptRegistry, card_type: CardType | None
) -> None:
    assert _render(registry, LENGTH_LINE, card_type) == _render(registry, BASE, card_type)
