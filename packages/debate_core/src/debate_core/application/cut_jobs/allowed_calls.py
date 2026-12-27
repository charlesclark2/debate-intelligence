"""Which model calls of a web cut may leave Amazon Bedrock (`v1-e42-t14`, ADR-0023 amended 2026-12-26).

Three prompts, and a repair of any of them: `card.select`, `card.markup` and `card.mark_again` (the PM's
ruling of 2026-12-26). `card.mark_again` asks `card.markup`'s request once more and takes its route, so a
routing file can only name the other two. The worker refuses to start on a file that sends anything else
to Anthropic. :class:`CardPromptsOnly` is the second check, on each call, before a byte of it is sent.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Final

from pydantic import BaseModel

from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.settings import ConfigurationError
from debate_core.application.structured_output import repaired_prompt_id, route_owner_id
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelResponse,
    RerankResponse,
    TaskClass,
)
from debate_core.evidence.selection_contract import CARD_MARKUP_PROMPT_ID, CARD_SELECT_PROMPT_ID

__all__ = ["ROUTED_CARD_PROMPTS", "CardPromptsOnly"]

ROUTED_CARD_PROMPTS: Final = frozenset({CARD_SELECT_PROMPT_ID, CARD_MARKUP_PROMPT_ID})
"""The prompts whose own route may name Anthropic."""


class CardPromptsOnly:
    """A :class:`ModelRouter` that sends on a call for a card prompt, and refuses any other."""

    def __init__(self, delegate: ModelRouter) -> None:
        self._delegate = delegate

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        if (route_owner_id(prompt) or prompt.prompt_id) not in ROUTED_CARD_PROMPTS:
            raise ConfigurationError(f"a web cut may not send {_named(prompt)} to Anthropic")
        return await self._delegate.generate_structured(task_class, prompt, schema, params)

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        raise ConfigurationError("a web cut sends Anthropic no text to embed")

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        raise ConfigurationError("a web cut sends Anthropic no text to rerank")


def _named(prompt: ModelPrompt) -> str:
    repaired = repaired_prompt_id(prompt)
    return prompt.prompt_id if repaired is None else f"a repair of {repaired}"
