"""The limits and stages a cut job puts around `find`'s and `cut`'s own services (ADR-0021 (1) 8 and 9).

The pipeline is the CLI's, unchanged. What a web job adds sits on two of its ports, so
:class:`~debate_core.application.batch_cut_service.BatchCutService` knows nothing of it:

* :class:`WatchedArticles` is the port that reads an article. It starts none after minute 8
  (:data:`ARTICLE_DEADLINE`), fetches at most :data:`MAX_ARTICLES_FETCHED` and lets at most
  :data:`MAX_ARTICLES_CUT` be cut (PM ruling, 2026-12-22, Q2). Before each it looks at the coach's switch,
  and starts none once cutting is off (`v1-e42-t03`).
* :class:`WatchedModel` is the model router. A call starts only with :data:`MINIMUM_CALL_TIME` left
  before minute 14 (:data:`MODEL_DEADLINE`), and is cut off then if it is still running (Q3). It is the
  outermost router, so a repair call follows the same rule as a first one.

Each refusal is a :class:`~debate_core.application.errors.DomainError`, which `BatchCutService` records
against its article and walks on from; every later article is then refused as well, so the walk ends. One
exception: :class:`CutTookTooLong` during `card.mark_again` or its repair leaves the card already marked up,
and the job delivers it (v1-e09-t58).

**Unknown cost.** The usage log records a call when its answer arrives. A call that was cut off, that
timed out or that failed in a way nobody expected leaves nothing there and may still be billed, and an
answer without its token counts cannot be priced. :class:`WatchedModel` remembers that any of these
happened (:attr:`WatchedModel.cost_is_unknown`), and the job's cost is then unknown, never the log's sum.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Sequence
from datetime import datetime, timedelta
from typing import Final

from pydantic import BaseModel

from debate_core.application.article_fetch import FetchReport
from debate_core.application.batch_cut_service import Cutting, Retrieving
from debate_core.application.budget import BudgetExceededError, UnpricedModelError
from debate_core.application.card_types import CutRequest, CutResult
from debate_core.application.cut_jobs.record import CutStage
from debate_core.application.errors import (
    DomainError,
    InvalidModelOutput,
    ModelAccessDenied,
    ModelRequestRejected,
    OutOfTimeError,
    ProviderError,
    ProviderRateLimited,
)
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.settings import ConfigurationError
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelResponse,
    ModelUsage,
    RerankResponse,
    TaskClass,
)
from debate_core.evidence.selection_contract import CARD_MARKUP_PROMPT_ID

__all__ = [
    "ARTICLE_DEADLINE",
    "MAX_ARTICLES_CUT",
    "MAX_ARTICLES_FETCHED",
    "MINIMUM_CALL_TIME",
    "MODEL_DEADLINE",
    "ArticleLimitReached",
    "CutTookTooLong",
    "CuttingTurnedOff",
    "ReportStage",
    "WatchedArticles",
    "WatchedModel",
]

ARTICLE_DEADLINE: Final = timedelta(minutes=8)
"""No article is started after this much of the job."""

MODEL_DEADLINE: Final = timedelta(minutes=14)
"""No model call runs past this much of the job: the function's timeout is minute 15."""

MINIMUM_CALL_TIME: Final = timedelta(seconds=120)
"""The least time before :data:`MODEL_DEADLINE` a model call may start with."""

MAX_ARTICLES_CUT: Final = 3
MAX_ARTICLES_FETCHED: Final = 10

type ReportStage = Callable[[CutStage], Awaitable[None]]
"""Says what the job is doing now."""

_NOT_BILLED: Final = (
    BudgetExceededError,
    UnpricedModelError,
    ProviderRateLimited,
    ModelAccessDenied,
    ModelRequestRejected,
    ConfigurationError,
)
"""A call refused before a model ran it. Anything else that ends a call without an answer may be billed."""


class CutTookTooLong(OutOfTimeError):
    """The job ran out of time: an article or a model call was not started, or a call was cut off."""

    def __init__(self) -> None:
        super().__init__("the cut took too long, so it was stopped")


class ArticleLimitReached(DomainError):
    """The job has fetched or cut as many articles as one job may."""

    def __init__(self) -> None:
        super().__init__("this cut has tried as many articles as one job may")


class CuttingTurnedOff(DomainError):
    """The coach turned web cutting off while the job ran, so it starts no further article."""

    def __init__(self) -> None:
        super().__init__("web cutting has been turned off")


class WatchedArticles:
    """`ArticleFetch` and `CardService` as one job may use them: counted, timed and reported."""

    def __init__(
        self,
        *,
        fetching: Retrieving,
        cutting: Cutting,
        started_at: datetime,
        clock: Callable[[], datetime],
        report: ReportStage,
        cutting_is_on: Callable[[], Awaitable[bool]],
    ) -> None:
        self._fetching = fetching
        self._cutting = cutting
        self._started_at = started_at
        self._clock = clock
        self._report = report
        self._cutting_is_on = cutting_is_on
        self.fetched = 0
        self.cut = 0
        self.out_of_time = False
        self.turned_off = False
        self.last_fetch_error: str | None = None
        """The kind of the last fetch's failure, when it had one: `non_public_address`, say."""
        self.last_article_in_pdf = False
        """Whether the last page read shows its article as a PDF and holds none of it (`v1-e09-t70`)."""

    async def retrieve(self, url: str) -> FetchReport:
        elapsed = self._clock() - self._started_at
        if elapsed >= ARTICLE_DEADLINE:
            self.out_of_time = True
            raise CutTookTooLong
        if self.fetched >= MAX_ARTICLES_FETCHED or self.cut >= MAX_ARTICLES_CUT:
            raise ArticleLimitReached
        if self.turned_off or not await self._cutting_is_on():
            self.turned_off = True
            raise CuttingTurnedOff
        self.fetched += 1
        await self._report(CutStage.READING_ARTICLE)
        try:
            async with asyncio.timeout((MODEL_DEADLINE - elapsed).total_seconds()):
                report = await self._fetching.retrieve(url)
        except TimeoutError:
            self.out_of_time = True
            raise CutTookTooLong from None
        self.last_fetch_error = report.evidence.fetch_error if report.evidence is not None else None
        self.last_article_in_pdf = report.evidence is not None and report.evidence.article_in_pdf
        return report

    async def cut_card(self, request: CutRequest) -> CutResult:
        self.cut += 1
        await self._report(CutStage.CUTTING)
        return await self._cutting.cut_card(request)


class WatchedModel:
    """A :class:`ModelRouter` whose calls all end by minute 14 of the job."""

    def __init__(
        self,
        delegate: ModelRouter,
        *,
        started_at: datetime,
        clock: Callable[[], datetime],
        report: ReportStage,
    ) -> None:
        self._delegate = delegate
        self._started_at = started_at
        self._clock = clock
        self._report = report
        self._checking = False
        self.out_of_time = False
        self.cost_is_unknown = False
        self.unavailable = False
        """Whether a call failed because no model answered it."""

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        if self._checking:
            self._checking = False
            await self._report(CutStage.CUTTING)
        response = await self._timed(
            lambda: self._delegate.generate_structured(task_class, prompt, schema, params)
        )
        self._count(response.usage)
        if prompt.prompt_id == CARD_MARKUP_PROMPT_ID:
            # What follows the markup makes no model call: the cite, then the verifier.
            self._checking = True
            await self._report(CutStage.CHECKING)
        return response

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        return await self._timed(lambda: self._delegate.embed(texts))

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        return await self._timed(lambda: self._delegate.rerank(query, documents))

    async def _timed[T](self, call: Callable[[], Awaitable[T]]) -> T:
        left = self._started_at + MODEL_DEADLINE - self._clock()
        if left < MINIMUM_CALL_TIME:
            self.out_of_time = True
            raise CutTookTooLong
        limit = asyncio.timeout(left.total_seconds())
        try:
            async with limit:
                return await call()
        except InvalidModelOutput as invalid:
            self._count(invalid.usage)
            raise
        except TimeoutError:
            self.cost_is_unknown = True
            if not limit.expired():
                raise
            self.out_of_time = True
            raise CutTookTooLong from None
        except BaseException as failed:
            self.cost_is_unknown = self.cost_is_unknown or not isinstance(failed, _NOT_BILLED)
            self.unavailable = self.unavailable or isinstance(failed, ProviderError)
            raise

    def _count(self, usage: ModelUsage | None) -> None:
        """An answer with no token counts cannot be priced, and the usage log counts it as nothing."""
        if usage is None or usage.input_tokens is None or usage.output_tokens is None:
            self.cost_is_unknown = True
