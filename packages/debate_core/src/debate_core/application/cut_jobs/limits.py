"""The limits and stages a cut job puts around `find`'s and `cut`'s own services (ADR-0021 (1) 8 and 9).

The pipeline is the CLI's, unchanged. What a web job adds sits on three of its ports, so
:class:`~debate_core.application.batch_cut_service.BatchCutService` knows nothing of it:

* :class:`WatchedArticles` is the port that reads an article. It starts none after minute 8
  (:data:`ARTICLE_DEADLINE`), fetches at most :data:`MAX_ARTICLES_FETCHED` and lets at most
  :data:`MAX_ARTICLES_CUT` be cut (PM ruling, 2026-12-22, Q2). Before each it looks at the coach's switch,
  and starts none once cutting is off (`v1-e42-t03`). It says of each one that gave no text to cut what its
  access status was (`v1-e42-t05`).
* :class:`WatchedModel` is the model router. A call starts only with :data:`MINIMUM_CALL_TIME` left
  before minute 14 (:data:`MODEL_DEADLINE`), and is cut off then if it is still running (Q3). It is the
  outermost router, so a repair call follows the same rule as a first one.
* :class:`WatchedCitePages` reads the page that states an article's cite, an arXiv paper's abstract page
  (`v1-e42-t33`).

**A cite page takes what the articles leave.** :class:`JobFetches` is the job's one count. A page is asked for
once, before minute 8, only while fewer than :data:`MAX_ARTICLES_FETCHED` articles and pages have been asked
for, and is given up after :data:`~debate_core.application.author_sources.LINKED_PAGES_SECONDS`. An article is
counted against the other articles alone, so no page ever takes an article's place. A page not read leaves the
cite as the article states it, and the job goes on.

**A failure at Anthropic ends the job** (`v1-e42-t14`). Its article is the last one: nothing tried again a
moment later would do better, and each try may be billed. :attr:`WatchedModel.ended_by` says what the job
ends as. A declined request is not repaired either, so it leaves here as :class:`RequestDeclined`, which the
structured-output guard passes on. A failure on Bedrock costs the job one article, as before.

**A failed cite call ends nothing** (`v1-e42-t10`). The card is already marked up, and without the call it
has the cite its page states. So a `cite.choose` call or its repair that fails, is declined, is cut off or
finds no time left raises as any other, and sets none of :attr:`WatchedModel.out_of_time`,
:attr:`WatchedModel.unavailable` and :attr:`WatchedModel.ended_by`. What it may have cost still counts.

Each refusal is a :class:`~debate_core.application.errors.DomainError`, which `BatchCutService` records
against its article and walks on from; every later article is then refused as well, so the walk ends. One
exception: :class:`CutTookTooLong` during `card.mark_again` or its repair leaves the card already marked up,
and the job delivers it (v1-e09-t58).

**An article too long for what is left costs the job that article** (`v1-e42-t34`), when the job is a
sentence's: `BatchCutService` passes over one whose call the job's own limit refuses. :class:`WatchedArticles`
then starts no article once less is left than any card needs (:class:`MoneyForACard`). It asks that last, so a
job the switch, the clock or the count of articles ends still says so. Every other refusal of money ends the
walk.

**Unknown cost.** The usage log records a call when its answer arrives. A call that was cut off, that
timed out or that failed in a way nobody expected leaves nothing there and may still be billed, and an
answer without its token counts cannot be priced. :class:`WatchedModel` remembers that any of these
happened (:attr:`WatchedModel.cost_is_unknown`), and the job's cost is then unknown, never the log's sum.
"""

from __future__ import annotations

import asyncio
import logging
import re
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Final

from pydantic import BaseModel

from debate_core.application.article_fetch import FetchReport
from debate_core.application.author_sources import LINKED_PAGES_SECONDS
from debate_core.application.batch_cut_service import Cutting, NotAskedFor, Retrieving
from debate_core.application.budget import BudgetExceededError, UnpricedModelError
from debate_core.application.card_types import CutRequest, CutResult
from debate_core.application.cite_choice import CITE_CHOOSE_PROMPT_ID
from debate_core.application.cut_jobs.record import CutFailure, CutStage
from debate_core.application.errors import (
    InvalidModelOutput,
    ModelAccessDenied,
    ModelDeclined,
    ModelRequestRejected,
    ModelSpendLimitReached,
    ModelTimedOut,
    OutOfTimeError,
    ProviderError,
    ProviderRateLimited,
)
from debate_core.application.find_meter import cost_of_a_call
from debate_core.application.ports.cite_pages import CitePage, CitePages, CitePageUnavailable
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.settings import ConfigurationError
from debate_core.application.structured_output import repaired_prompt_id
from debate_core.domain import AccessStatus
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelProvider,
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
    "GaveNoText",
    "JobFetches",
    "ModelEndedTheCut",
    "MoneyForACard",
    "ReportStage",
    "RequestDeclined",
    "TooLittleLeft",
    "WatchedArticles",
    "WatchedCitePages",
    "WatchedModel",
]

logger = logging.getLogger(__name__)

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

type GaveNoText = Callable[[AccessStatus, int | None], None]
"""Is told the access status and the HTTP status, None when no page answered, of an article with no text to
cut."""

_NOT_BILLED: Final = (
    BudgetExceededError,
    UnpricedModelError,
    ProviderRateLimited,
    ModelAccessDenied,
    ModelRequestRejected,
    ConfigurationError,
)
"""A call refused before a model ran it. Anything else that ends a call without an answer may be billed."""


_ENDED_BY: Final = (
    (ModelSpendLimitReached, CutFailure.MODEL_LIMIT_REACHED),
    (ModelAccessDenied, CutFailure.MODEL_NOT_SET_UP),
    (ModelTimedOut, CutFailure.TOOK_TOO_LONG),
)
"""What a failure at Anthropic ends a job as, the first that fits. Any other is `MODEL_UNAVAILABLE`: a refused
request, a model it does not know, a rate limit and an outage are all a model that did not answer."""

_ERROR_TYPE: Final = re.compile(r"[a-z_]{1,64}")
"""What Anthropic's name for an error's kind looks like. Anything else is not written to the log."""


class CutTookTooLong(OutOfTimeError, NotAskedFor):
    """The job ran out of time: an article or a model call was not started, or a call was cut off."""

    def __init__(self, *, article_was_asked_for: bool = True) -> None:
        super().__init__("the cut took too long, so it was stopped")
        self.article_was_asked_for = article_was_asked_for


class ArticleLimitReached(NotAskedFor):
    """The job has fetched or cut as many articles as one job may."""

    def __init__(self) -> None:
        super().__init__("this cut has tried as many articles as one job may")


class CuttingTurnedOff(NotAskedFor):
    """The coach turned web cutting off while the job ran, so it starts no further article."""

    def __init__(self) -> None:
        super().__init__("web cutting has been turned off")


class ModelEndedTheCut(NotAskedFor):
    """A model call failed in a way that ends the job, so it starts no further article."""

    def __init__(self) -> None:
        super().__init__("a model call ended this cut")


class TooLittleLeft(NotAskedFor):
    """The job's own limit has less left than any card needs, so it starts no further article."""

    def __init__(self) -> None:
        super().__init__("this cut has too little left for another article")


class RequestDeclined(ProviderError):
    """The AI's safety checks declined a request of this job. It names neither the category nor the text."""

    def __init__(self) -> None:
        super().__init__(ModelProvider.ANTHROPIC_API.value, "the request was declined")


@dataclass(frozen=True, slots=True)
class MoneyForACard:
    """Whether a job's own limit has enough left for a card from one more article (`v1-e42-t34`)."""

    limit_usd: float
    least_usd: float
    """The least a card needs: no article, however short, gives one for less."""

    def is_left(self, spent_usd: float | None) -> bool:
        """True for a spend nobody can read: the budget guard then refuses the next call itself."""
        return spent_usd is None or spent_usd + self.least_usd <= self.limit_usd


@dataclass(slots=True)
class JobFetches:
    """What one job has asked publishers for: its articles, and the pages read for their cites."""

    articles: int = 0
    cite_pages: int = 0


class WatchedArticles:
    """`ArticleFetch` and `CardService` as one job may use them: counted, timed and reported."""

    def __init__(
        self,
        *,
        fetching: Retrieving,
        cutting: Cutting,
        fetches: JobFetches,
        started_at: datetime,
        clock: Callable[[], datetime],
        report: ReportStage,
        gave_no_text: GaveNoText,
        cutting_is_on: Callable[[], Awaitable[bool]],
        model_ended_it: Callable[[], bool] = lambda: False,
        enough_is_left: Callable[[], bool] = lambda: True,
    ) -> None:
        """`enough_is_left` says whether the job's own limit has room for a card from one more article."""
        self._fetching = fetching
        self._cutting = cutting
        self._fetches = fetches
        self._started_at = started_at
        self._clock = clock
        self._report = report
        self._gave_no_text = gave_no_text
        self._cutting_is_on = cutting_is_on
        self._model_ended_it = model_ended_it
        self._enough_is_left = enough_is_left
        self.cut = 0
        self.out_of_time = False
        self.turned_off = False
        self.too_little_left = False
        self.last_fetch_error: str | None = None
        """The kind of the last fetch's failure, when it had one: `non_public_address`, say."""
        self.last_article_in_pdf = False
        """Whether the last page read shows its article as a PDF and holds none of it (`v1-e09-t70`)."""

    async def retrieve(self, url: str) -> FetchReport:
        if self._model_ended_it():
            raise ModelEndedTheCut
        elapsed = self._clock() - self._started_at
        if elapsed >= ARTICLE_DEADLINE:
            self.out_of_time = True
            raise CutTookTooLong(article_was_asked_for=False)
        if self._fetches.articles >= MAX_ARTICLES_FETCHED or self.cut >= MAX_ARTICLES_CUT:
            raise ArticleLimitReached
        if self.turned_off or not await self._cutting_is_on():
            self.turned_off = True
            raise CuttingTurnedOff
        if not self._enough_is_left():
            self.too_little_left = True
            raise TooLittleLeft
        self._fetches.articles += 1
        await self._report(CutStage.READING_ARTICLE)
        try:
            async with asyncio.timeout((MODEL_DEADLINE - elapsed).total_seconds()):
                report = await self._fetching.retrieve(url)
        except TimeoutError:
            self.out_of_time = True
            self._gave_no_text(AccessStatus.UNKNOWN, None)
            raise CutTookTooLong from None
        if report.snapshot is None:
            answered = report.evidence.status_code if report.evidence is not None else None
            self._gave_no_text(report.access_status, answered)
        self.last_fetch_error = report.evidence.fetch_error if report.evidence is not None else None
        self.last_article_in_pdf = report.evidence is not None and report.evidence.article_in_pdf
        return report

    async def cut_card(self, request: CutRequest) -> CutResult:
        self.cut += 1
        await self._report(CutStage.CUTTING)
        return await self._cutting.cut_card(request)


class WatchedCitePages:
    """The pages that state a cite, as one job may ask for them."""

    def __init__(
        self,
        delegate: CitePages,
        *,
        fetches: JobFetches,
        started_at: datetime,
        clock: Callable[[], datetime],
    ) -> None:
        self._delegate = delegate
        self._fetches = fetches
        self._started_at = started_at
        self._clock = clock

    def saved(self, url: str) -> CitePage | None:
        return self._delegate.saved(url)

    async def fetch(self, url: str, *, once: bool = False) -> CitePage:
        """Ask for `url` once, whatever `once` says, while the job has a fetch and time left for it.

        Raises :class:`CitePageUnavailable` otherwise, as for a page that fails or is slow.
        """
        if self._fetches.articles + self._fetches.cite_pages >= MAX_ARTICLES_FETCHED:
            raise CitePageUnavailable("this cut has no fetch left for it")
        if self._clock() - self._started_at >= ARTICLE_DEADLINE:
            raise CitePageUnavailable("this cut has no time left for it")
        self._fetches.cite_pages += 1
        try:
            async with asyncio.timeout(LINKED_PAGES_SECONDS):
                return await self._delegate.fetch(url, once=True)
        except TimeoutError:
            raise CitePageUnavailable("it took too long") from None

    def keep(self, page: CitePage) -> None:
        self._delegate.keep(page)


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
        self.ended_by: CutFailure | None = None
        """What a failure at Anthropic ends the job as (`v1-e42-t14`): no other article is started."""

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        for_the_cite = CITE_CHOOSE_PROMPT_ID in (prompt.prompt_id, repaired_prompt_id(prompt))
        await self._say_the_stage(checking=for_the_cite)
        response = await self._timed(
            lambda: self._delegate.generate_structured(task_class, prompt, schema, params),
            marks_the_job=not for_the_cite,
        )
        self._count(response.usage)
        if prompt.prompt_id == CARD_MARKUP_PROMPT_ID:
            # What follows the markup is the cite, then the verifier.
            await self._say_the_stage(checking=True)
        return response

    async def _say_the_stage(self, *, checking: bool) -> None:
        """Say that the card is being checked, or a passage cut, when the page does not say so already."""
        if checking is not self._checking:
            self._checking = checking
            await self._report(CutStage.CHECKING if checking else CutStage.CUTTING)

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        return await self._timed(lambda: self._delegate.embed(texts))

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        return await self._timed(lambda: self._delegate.rerank(query, documents))

    async def _timed[T](self, call: Callable[[], Awaitable[T]], *, marks_the_job: bool = True) -> T:
        """`call`'s answer by minute 14. A failure sets the job's marks unless `marks_the_job` is false."""
        left = self._started_at + MODEL_DEADLINE - self._clock()
        if left < MINIMUM_CALL_TIME:
            self.out_of_time = self.out_of_time or marks_the_job
            raise CutTookTooLong
        limit = asyncio.timeout(left.total_seconds())
        try:
            async with limit:
                return await call()
        except ModelDeclined as declined:
            self._count(declined.usage)
            if marks_the_job:
                self.ended_by = CutFailure.MODEL_DECLINED
            raise RequestDeclined from None
        except InvalidModelOutput as invalid:
            self._count(invalid.usage)
            raise
        except TimeoutError:
            self._cost_is_not_known()
            if not limit.expired():
                raise
            self.out_of_time = self.out_of_time or marks_the_job
            raise CutTookTooLong from None
        except BaseException as failed:
            if not isinstance(failed, _NOT_BILLED):
                self._cost_is_not_known()
            if isinstance(failed, ProviderError):
                self._provider_failed(failed, marks_the_job=marks_the_job)
            raise

    def _provider_failed(self, failed: ProviderError, *, marks_the_job: bool) -> None:
        at_anthropic = failed.provider == ModelProvider.ANTHROPIC_API.value
        if marks_the_job:
            self.unavailable = True
            if at_anthropic:
                self.ended_by = next(
                    (outcome for kind, outcome in _ENDED_BY if isinstance(failed, kind)),
                    CutFailure.MODEL_UNAVAILABLE,
                )
        if at_anthropic:
            named = failed.error_type or ""
            logger.warning(
                "a call to Anthropic failed: HTTP %s, %s",
                failed.http_status or "none",
                named if _ERROR_TYPE.fullmatch(named) else "no type",
            )

    def _count(self, usage: ModelUsage | None) -> None:
        """An answer with no token counts cannot be priced, and the usage log counts it as nothing."""
        if usage is None or usage.input_tokens is None or usage.output_tokens is None:
            self._cost_is_not_known()

    def _cost_is_not_known(self) -> None:
        self.cost_is_unknown = True
        cost_of_a_call(None)
