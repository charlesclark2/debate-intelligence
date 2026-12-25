"""A router that replays an answer already recorded and records the ones that are not (v1-e09-t41).

A cassette is keyed on what the model was shown, so a change to one page's candidates needs one new
recording. `--model-mode record` would ask every card again and bring new model noise to the cards that did
not change; this asks only for what is missing.
"""

from __future__ import annotations

from collections.abc import Sequence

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
from debate_core.integrations.models.errors import MissingFixtureError

__all__ = ["FillRouter"]


class FillRouter:
    """Answers from `replay`, and from `record` for a structured call `replay` holds no answer for."""

    def __init__(self, *, replay: ModelRouter, record: ModelRouter) -> None:
        self._replay = replay
        self._record = record
        self.recorded = 0
        """How many calls went to `record`."""

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        try:
            return await self._replay.generate_structured(task_class, prompt, schema, params)
        except MissingFixtureError:
            self.recorded += 1
        return await self._record.generate_structured(task_class, prompt, schema, params)

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        return await self._replay.embed(texts)

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        return await self._replay.rerank(query, documents)
