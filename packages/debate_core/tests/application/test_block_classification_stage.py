"""The block stage's calls and answers (`v1-e32-t66`): whole blocks to a call, judged as the per-card stage's.

A scripted router answers each card it is asked about by its tag. Every block, tag and answer is invented, and
every expected value is worked out by hand from them.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from debate_core.application.landscape_block_stage import (
    CLASSIFY_BLOCK_PROMPT_ID,
    CLASSIFY_BLOCK_VERSION,
    BlockClassificationStage,
)
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.arguments.landscape.blocks import (
    Block,
    BlockCard,
    block_calls,
    block_card_fingerprint,
    block_prompt_variables,
    document_blocks,
)
from debate_core.arguments.landscape.headings import NormalizedHeading
from debate_core.arguments.landscape.model_stage import Refusal, places_nothing, refusal_reason
from debate_core.arguments.landscape.review_queue import DEFAULT_REVIEW_THRESHOLD, needs_review
from debate_core.domain.landscape import Taxonomy
from debate_core.domain.landscape_classification import ClassificationMethod, PositionRole
from debate_core.domain.model_contracts import ModelParams, ModelPrompt, ModelResponse, TaskClass
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.model_router import ScriptedModelRouter

pytestmark = pytest.mark.anyio

REPOSITORY = Path(__file__).resolve().parents[4]
MODEL = "anthropic.claude-invented-block-model"
DOCUMENT = "e" * 64

TAXONOMY = Taxonomy.model_validate(
    {
        "topic_id": "policy-sample-topic",
        "taxonomy_version": "1.0.0",
        "event": "POLICY",
        "positions": [
            {"id": "spending-da", "label": "Spending DA", "kind": "da", "side": "neg"},
            {"id": "states-cp", "label": "States CP", "kind": "cp", "side": "neg"},
        ],
    }
)

ECHOED = "it says the federal aid to the fifty states rises every single year since the program began"
"""A tag the scripted answer's rationale repeats word for word: twelve or more consecutive words."""

# (position or None, confidence, stance, rationale) by tag
ANSWERS: Mapping[str, tuple[str | None, float, str, str]] = {
    "the states should do the plan": ("states-cp", 0.9, "reads", "the text names the states as the actor"),
    "states solve faster": ("states-cp", 0.8, "reads", "solvency for the counterplan before it"),
    "crowd out follows": ("spending-da", 0.85, "reads", "a link in the spending story"),
    "probability first": (None, 0.2, "reads", "a framing claim no heading ties to a position"),
    "recession kills": ("spending-da", 0.4, "reads", "an impact that may close the spending story"),
    ECHOED: ("states-cp", 0.9, "reads", ECHOED),
}


class AnswersByTag(ScriptedModelRouter):
    """Answers every card a `landscape.classify_block` call labels, from its tag, and keeps every call."""

    def __init__(self) -> None:
        super().__init__(model_id=MODEL)
        self.sent: list[list[dict[str, Any]]] = []

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        blocks: list[dict[str, Any]] = json.loads(str(prompt.variables["blocks"]))
        self.sent.append(blocks)
        asked = [entry for block in blocks for entry in block["cards"] if "item" in entry]
        self.enqueue(
            {
                "answers": [
                    {
                        "item": entry["item"],
                        "position_id": ANSWERS[entry["tag"]][0],
                        "confidence": ANSWERS[entry["tag"]][1],
                        "stance": ANSWERS[entry["tag"]][2],
                        "rationale": ANSWERS[entry["tag"]][3],
                    }
                    for entry in asked
                ]
            }
        )
        return await super().generate_structured(task_class, prompt, schema, params)


def card(number: int, *path: str, tag: str, counted: bool = False, left: bool = False) -> BlockCard:
    return BlockCard(
        item_id=f"{DOCUMENT}:{number * 3}",
        fingerprint=f"{number:064x}",
        path=tuple(path),
        levels=tuple(NormalizedHeading(text=heading.lower(), answer=False) for heading in path),
        tag=tag,
        counted=counted,
        left_for_review=left,
    )


# By hand: `1NC` holds the placed card 0, so it decides for cards 1 to 4 (none of their own sections holds
# a placed card), one block of five cards asking about four. A second document holds nothing placed, so its
# one card's block is the whole document.
NEG = (
    card(0, "1NC", "Spending DA", tag="spending is high now", counted=True),
    card(1, "1NC", "Off", tag="the states should do the plan", left=True),
    card(2, "1NC", "Off", tag="states solve faster", left=True),
    card(3, "1NC", "Off", tag="crowd out follows", left=True),
    card(4, "1NC", "Off", tag="probability first", left=True),
)
ALONE = (card(10, "2NC", tag="recession kills", left=True),)


@pytest.fixture
def prompts() -> PromptRegistry:
    return PromptRegistry.load(REPOSITORY / "prompts")


def blocks() -> list[Block]:
    return [*document_blocks(DOCUMENT, NEG), *document_blocks(DOCUMENT, ALONE)]


async def test_the_stage_asks_whole_blocks_in_the_planned_calls_under_the_block_prompt(
    prompts: PromptRegistry,
) -> None:
    router = AnswersByTag()
    stage = BlockClassificationStage(StructuredOutputGuard(router, prompts), model_id=MODEL)
    found = blocks()

    outcome = await stage.run(found, taxonomy=TAXONOMY, caselist="hspolicy26")

    (call,) = router.calls
    assert (call.prompt.prompt_id, call.prompt.prompt_version) == (
        CLASSIFY_BLOCK_PROMPT_ID,
        CLASSIFY_BLOCK_VERSION,
    )
    assert call.prompt.variables == block_prompt_variables(TAXONOMY, block_calls(found)[0])
    assert outcome.sent_inputs == (str(call.prompt.variables["blocks"]),)
    assert (outcome.sent, outcome.calls, outcome.held_back) == (5, 1, 0)
    neg, alone = found
    assert set(outcome.results) == {
        *(block_card_fingerprint(neg, index) for index in (1, 2, 3, 4)),
        block_card_fingerprint(alone, 0),
    }
    sent_tags = [[entry.get("tag") for entry in block["cards"]] for block in router.sent[0]]
    assert sent_tags == [[one.tag for one in NEG], ["recession kills"]], "every card shown, in file order"


async def test_each_answer_is_judged_as_the_per_card_stage_judges_one(prompts: PromptRegistry) -> None:
    stage = BlockClassificationStage(StructuredOutputGuard(AnswersByTag(), prompts), model_id=MODEL)
    neg, alone = blocks()

    outcome = await stage.run([neg, alone], taxonomy=TAXONOMY, caselist="hspolicy26")

    text = outcome.results[block_card_fingerprint(neg, 1)]
    assert (text.position_id, text.role, text.confidence, text.method) == (
        "states-cp",
        PositionRole.READS,
        0.9,
        ClassificationMethod.MODEL,
    )
    assert (text.prompt_id, text.prompt_version, text.model_id) == (
        CLASSIFY_BLOCK_PROMPT_ID,
        CLASSIFY_BLOCK_VERSION,
        MODEL,
    )
    assert outcome.results[block_card_fingerprint(neg, 3)].position_id == "spending-da"


async def test_a_card_the_block_does_not_settle_goes_to_the_review_queue_never_to_a_forced_position(
    prompts: PromptRegistry,
) -> None:
    """The PM's ruling 2: 1.3.1's way of declining. A null answer places nothing (`NO_POSITION`), and an
    answer under the review threshold is queued; either way the card stays in the queue."""
    stage = BlockClassificationStage(StructuredOutputGuard(AnswersByTag(), prompts), model_id=MODEL)
    neg, alone = blocks()

    outcome = await stage.run([neg, alone], taxonomy=TAXONOMY, caselist="hspolicy26")

    declined = outcome.results[block_card_fingerprint(neg, 4)]
    assert refusal_reason(declined) is Refusal.NO_POSITION and declined.position_id is None
    unsure = outcome.results[block_card_fingerprint(alone, 0)]
    assert unsure.position_id == "spending-da" and unsure.confidence < DEFAULT_REVIEW_THRESHOLD
    assert needs_review(unsure), "queued: under the review threshold"
    assert places_nothing(declined), "queued: the matcher's unplaced result stands for the card"
    assert outcome.refused == {Refusal.NO_POSITION.value: 1}


async def test_a_rationale_repeating_a_tag_of_the_block_places_nothing(prompts: PromptRegistry) -> None:
    echoing = (
        card(20, "1NC", "Off", tag="the states should do the plan", counted=True),
        card(21, "1NC", "Off", tag=ECHOED, left=True),
    )
    stage = BlockClassificationStage(StructuredOutputGuard(AnswersByTag(), prompts), model_id=MODEL)
    (block,) = document_blocks(DOCUMENT, echoing)

    outcome = await stage.run([block], taxonomy=TAXONOMY, caselist="hspolicy26")

    assert refusal_reason(outcome.results[block_card_fingerprint(block, 1)]) is Refusal.ECHOES_EVIDENCE


async def test_a_block_asking_more_than_one_calls_cards_is_split_and_each_call_shows_it_whole(
    prompts: PromptRegistry,
) -> None:
    many = tuple(card(30 + n, "1NC", tag="crowd out follows", left=True) for n in range(23))
    router = AnswersByTag()
    stage = BlockClassificationStage(StructuredOutputGuard(router, prompts), model_id=MODEL)
    (block,) = document_blocks(DOCUMENT, many)

    outcome = await stage.run([block], taxonomy=TAXONOMY, caselist="hspolicy26")

    assert len(router.calls) == 2
    assert [len(sent[0]["cards"]) for sent in router.sent] == [23, 23]
    assert [sum("item" in entry for entry in sent[0]["cards"]) for sent in router.sent] == [20, 3]
    assert (outcome.sent, len(outcome.results)) == (23, 23)
