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
        return await self._delegate.generate_structured(task_class, prompt, schema, params)

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        return await self._delegate.embed(texts)

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        return await self._delegate.rerank(query, documents)
