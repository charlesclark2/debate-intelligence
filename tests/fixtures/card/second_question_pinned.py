"""A made-up `config/promoted.yaml`: the committed one, with `card.mark_again` pinned for prod (v1-e09-t68).

It moves the name off `evaluation_only`, pins 1.0.0 under the card class and adds it to the prompts the
named report measures: every change to that file a promotion of it makes but the report's own name.
"""

from __future__ import annotations

from pathlib import Path
from typing import Final

import yaml

from debate_core.domain.model_contracts import TaskClass
from debate_core.evidence.selection_contract import CARD_MARK_AGAIN_PROMPT_ID
from debate_core.integrations.models.promotion_manifest import PROMOTION_MANIFEST_PATH, PromotionManifest
from debate_core.integrations.models.prompt_lock import PromptLock
from debate_core.integrations.models.routing_policy import RoutingPolicy

__all__ = ["the_pinned_second_question"]

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[3]


def the_pinned_second_question() -> str:
    """The version a call site's constant takes from that manifest, which prod's files agree with."""
    document = yaml.safe_load((REPOSITORY_ROOT / PROMOTION_MANIFEST_PATH).read_text(encoding="utf-8"))
    card = document["task_classes"][TaskClass.COMPLEX_REASONING.value]
    card["prompts"][CARD_MARK_AGAIN_PROMPT_ID] = "1.0.0"
    measured = card["golden_evaluation"]["prompts"]
    card["golden_evaluation"]["prompts"] = [
        *(prompt_id for prompt_id in measured if prompt_id != CARD_MARK_AGAIN_PROMPT_ID),
        CARD_MARK_AGAIN_PROMPT_ID,
    ]
    document["evaluation_only"] = [
        prompt_id for prompt_id in document["evaluation_only"] if prompt_id != CARD_MARK_AGAIN_PROMPT_ID
    ]
    manifest = PromotionManifest.parse(yaml.safe_dump(document))
    problems = manifest.consistency_problems(
        lock=PromptLock.read(REPOSITORY_ROOT / "prompts" / "prompts.lock.json"),
        routing=RoutingPolicy.load(REPOSITORY_ROOT / "config" / "model_routing.prod.yaml"),
    )
    assert problems == ()
    version = manifest.version_of(CARD_MARK_AGAIN_PROMPT_ID)
    assert version is not None
    return version
