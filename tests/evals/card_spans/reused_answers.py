"""A recording that asks the model only what no named recording has already answered (v1-e09-t18, ruling Q5).

Two arms that differ only in `card.markup` must mark up the same cuts, and a card whose question has not
changed need not be asked again. A cassette's key is the whole call (the prompt, its version, its variables
and its schema), so an answer in another recording's folder answers this run's call exactly when it is the
same question: a golden card with a new tag or a new article has new keys, and is asked.

:class:`ReusingRouter` looks for each call in the folders it is given, in order. An answer found is copied
into this run's own folder, so the run replays from that folder alone, and costs nothing. Anything else goes
to the model behind the usual budget, unless the run says which prompts it is there to pay for (`may_ask`,
v1-e09-t46): then an unanswered call of any other prompt stops it. A refused answer is an answer: it is
reused as the refusal it was, and its repair is then looked for in the same way.
"""

from __future__ import annotations

import shutil
from collections import Counter
from collections.abc import Collection, Sequence
from pathlib import Path

from pydantic import BaseModel
from tests.evals.card_spans.corpus import SetupError

from debate_core.application.errors import InvalidModelOutput
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.structured_output import repaired_prompt_id
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelRequest,
    ModelResponse,
    RerankResponse,
    TaskClass,
)
from debate_core.integrations.models.errors import MissingFixtureError
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.record_replay import RecordReplayModelRouter

__all__ = ["ReusingRouter"]


class ReusingRouter:
    """Answers a call from the first of `sources` that recorded it, else from `inner`; see the module."""

    def __init__(
        self,
        inner: ModelRouter,
        sources: Sequence[Path],
        into: Path,
        may_ask: Collection[str] | None = None,
    ) -> None:
        self._inner = inner
        self._sources = [
            RecordReplayModelRouter(None, mode=ModelMode.REPLAY, cassette_dir=source) for source in sources
        ]
        self._into = into
        self._may_ask = may_ask
        """The prompts the model may be asked, their repairs with them; None for any."""
        self.reused: Counter[str] = Counter()
        """How many calls of each prompt a folder answered."""
        self.asked: Counter[str] = Counter()
        """How many calls of each prompt went to the model."""

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        request = ModelRequest.build(task_class, prompt, schema, params)
        for source in self._sources:
            try:
                response = await source.generate_structured(task_class, prompt, schema, params)
            except MissingFixtureError:
                continue
            except InvalidModelOutput:
                self._keep(source, request)
                raise
            self._keep(source, request)
            return response
        step = repaired_prompt_id(prompt) or prompt.prompt_id
        if self._may_ask is not None and step not in self._may_ask:
            raise SetupError(
                f"no folder answers a {step} call, and this recording asks the model for "
                f"{', '.join(sorted(self._may_ask))} alone: name the recording it goes on from with --reuse"
            )
        self.asked[prompt.prompt_id] += 1
        return await self._inner.generate_structured(task_class, prompt, schema, params)

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        return await self._inner.embed(texts)

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        return await self._inner.rerank(query, documents)

    def summary(self) -> str:
        """What was reused and what was asked, by prompt: counts only."""

        def counted(calls: Counter[str]) -> str:
            each = ", ".join(f"{prompt_id} {count}" for prompt_id, count in sorted(calls.items()))
            return f"{calls.total()} ({each})" if each else "0"

        return f"answers reused: {counted(self.reused)}; asked of the model: {counted(self.asked)}"

    def _keep(self, source: RecordReplayModelRouter, request: ModelRequest) -> None:
        self.reused[request.prompt.prompt_id] += 1
        found = source.cassettes.structured_path(request)
        kept = self._into / found.relative_to(source.cassettes.root)
        if kept.resolve() != found.resolve():
            kept.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(found, kept)
