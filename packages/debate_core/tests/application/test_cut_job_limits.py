"""The deadlines, the counts and the unknown cost of a cut job (`v1-e42-t02`, ADR-0021 (1) 8 and 9).

Time is the event loop's own virtual clock, so a call that hangs for fourteen minutes costs nothing here.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable, Sequence
from datetime import timedelta
from typing import Any, cast

import pytest
from pydantic import BaseModel

from debate_core.application.article_fetch import FetchReport
from debate_core.application.budget import BudgetExceededError
from debate_core.application.card_types import CutRequest, CutResult
from debate_core.application.cite_choice import CITE_CHOOSE_PROMPT_ID
from debate_core.application.cut_jobs.limits import (
    ArticleLimitReached,
    CutTookTooLong,
    JobFetches,
    WatchedArticles,
    WatchedCitePages,
    WatchedModel,
)
from debate_core.application.cut_jobs.record import CutStage
from debate_core.application.errors import (
    DomainError,
    InvalidModelOutput,
    ModelAccessDenied,
    ModelDeclined,
    ModelRequestRejected,
    ModelSpendLimitReached,
    ModelUnavailableError,
    ProviderRateLimited,
    ProviderUnavailable,
)
from debate_core.application.find_meter import FindMeter, measuring
from debate_core.application.ports.cite_pages import CitePage, CitePageUnavailable
from debate_core.application.structured_output import REPAIR_PROMPT_ID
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
from debate_core.evidence.selection_contract import (
    CARD_MARK_AGAIN_PROMPT_ID,
    CARD_MARKUP_PROMPT_ID,
    CARD_SELECT_PROMPT_ID,
)
from debate_core.testing.fakes.clock_and_ids import FAKE_EPOCH
from debate_core.testing.virtual_time import EventLoopClock, run_in_virtual_time

PRICED = ModelUsage(input_tokens=10, output_tokens=5, latency_ms=1)


class Answer(BaseModel):
    value: int = 1


class ActingRouter:
    """A router whose every call does `act`, and counts how often it was reached."""

    def __init__(self, act: Callable[[], Awaitable[ModelUsage]]) -> None:
        self._act = act
        self.calls = 0

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        self.calls += 1
        usage = await self._act()
        return ModelResponse[OutputT].model_construct(output=schema(), usage=usage)

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        self.calls += 1
        await self._act()
        return EmbeddingResponse.model_construct()

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        self.calls += 1
        await self._act()
        return RerankResponse.model_construct()


async def answers_priced() -> ModelUsage:
    return PRICED


def raises(error: Exception) -> Callable[[], Awaitable[ModelUsage]]:
    async def act() -> ModelUsage:
        raise error

    return act


def takes(time: timedelta) -> Callable[[], Awaitable[ModelUsage]]:
    async def act() -> ModelUsage:
        await asyncio.sleep(time.total_seconds())
        return PRICED

    return act


class Watched:
    """One watched router over `act`, `elapsed` into its job."""

    def __init__(
        self, act: Callable[[], Awaitable[ModelUsage]], *, elapsed: timedelta = timedelta(0)
    ) -> None:
        self.router = ActingRouter(act)
        self.stages: list[CutStage] = []
        self.clock = EventLoopClock(FAKE_EPOCH + elapsed)
        self.model = WatchedModel(
            self.router, started_at=FAKE_EPOCH, clock=self.clock.now, report=self._report
        )

    async def _report(self, stage: CutStage) -> None:
        self.stages.append(stage)

    async def ask(
        self, prompt_id: str = CARD_SELECT_PROMPT_ID, *, repairs: str | None = None
    ) -> ModelResponse[Answer]:
        """`repairs` is the prompt this call repairs, as the structured-output guard's repair names it."""
        prompt = ModelPrompt(
            prompt_id=prompt_id if repairs is None else REPAIR_PROMPT_ID,
            prompt_version="1.0.0",
            variables={"failed_prompt": f"{repairs}@1.0.0"},
        )
        return await self.model.generate_structured(TaskClass.COMPLEX_REASONING, prompt, Answer)


# ------------------------------------------------------------------------------------------------
# Model calls
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("elapsed", "started"), [(timedelta(minutes=12), True), (timedelta(minutes=12, seconds=1), False)]
)
def test_a_cut_job_starts_no_model_call_with_under_two_minutes_left(
    elapsed: timedelta, started: bool
) -> None:
    async def ask() -> Watched:
        watched = Watched(answers_priced, elapsed=elapsed)
        if started:
            await watched.ask()
        else:
            with pytest.raises(CutTookTooLong):
                await watched.ask()
            with pytest.raises(CutTookTooLong):
                await watched.model.embed(["a"])
            with pytest.raises(CutTookTooLong):
                await watched.model.rerank("a", ["b"])
        return watched

    watched = run_in_virtual_time(ask())

    assert watched.router.calls == int(started)
    assert watched.model.out_of_time is not started
    assert not watched.model.cost_is_unknown, "a call that never started costs nothing"


def test_a_cut_jobs_model_call_is_cut_off_at_minute_fourteen_and_its_cost_is_unknown() -> None:
    async def ask() -> tuple[Watched, timedelta]:
        watched = Watched(takes(timedelta(minutes=30)), elapsed=timedelta(minutes=9))
        with pytest.raises(CutTookTooLong):
            await watched.ask()
        return watched, watched.clock.now() - FAKE_EPOCH

    watched, ended = run_in_virtual_time(ask())

    assert ended == timedelta(minutes=14)
    assert watched.model.out_of_time
    assert watched.model.cost_is_unknown


def test_a_cut_jobs_second_model_call_follows_the_rule_of_its_first() -> None:
    """A repair is a second call through the same router: after a first of twelve minutes, none starts."""

    async def ask() -> Watched:
        watched = Watched(takes(timedelta(minutes=12, seconds=30)))
        await watched.ask()
        with pytest.raises(CutTookTooLong):
            await watched.ask()
        return watched

    assert run_in_virtual_time(ask()).router.calls == 1


@pytest.mark.parametrize(
    ("act", "unknown", "unavailable"),
    [
        (raises(ProviderUnavailable("bedrock", "no answer")), True, True),
        (raises(TimeoutError()), True, False),
        (raises(ValueError("not expected")), True, False),
        (raises(ProviderRateLimited("bedrock")), False, True),
        (raises(BudgetExceededError.__new__(BudgetExceededError)), False, False),
    ],
    ids=["unavailable", "timed-out", "unexpected", "throttled", "over-budget"],
)
def test_a_cut_jobs_model_call_with_no_answer_has_an_unknown_cost_unless_it_was_refused(
    act: Callable[[], Awaitable[ModelUsage]], unknown: bool, unavailable: bool
) -> None:
    async def ask() -> Watched:
        watched = Watched(act)
        with pytest.raises(Exception):  # noqa: B017, PT011 - whatever it raised passes through
            await watched.ask()
        return watched

    model = run_in_virtual_time(ask()).model

    assert model.cost_is_unknown is unknown
    assert model.unavailable is unavailable
    assert not model.out_of_time


@pytest.mark.parametrize(
    ("usage", "unknown"),
    [
        (PRICED, False),
        (ModelUsage(input_tokens=None, output_tokens=5, latency_ms=1), True),
        (ModelUsage(input_tokens=10, output_tokens=None, latency_ms=1), True),
    ],
    ids=["both-counts", "no-input-count", "no-output-count"],
)
def test_a_cut_jobs_answer_without_its_token_counts_has_an_unknown_cost(
    usage: ModelUsage, unknown: bool
) -> None:
    async def answer() -> ModelUsage:
        return usage

    async def ask() -> Watched:
        watched = Watched(answer)
        await watched.ask()
        return watched

    async def ask_refused() -> Watched:
        watched = Watched(raises(InvalidModelOutput("card.select", "1.0.0", "refused", usage=usage)))
        with pytest.raises(InvalidModelOutput):
            await watched.ask()
        return watched

    for asked in (ask, ask_refused):
        with measuring(FindMeter()) as meter:
            assert run_in_virtual_time(asked()).model.cost_is_unknown is unknown
        measured = meter.finished()
        assert measured is not None
        assert (None in measured.usd.values()) is unknown, "the find's line says so too (v1-e43-t02)"


@pytest.mark.parametrize(
    "failed",
    [
        ProviderRateLimited("bedrock"),
        ModelUnavailableError("bedrock", "a-model", "HTTP 503"),
        ModelAccessDenied("bedrock", "a-model", "no grant"),
        ModelRequestRejected("bedrock", "a-model", "ValidationException", "too long"),
    ],
    ids=["throttled", "unavailable", "denied", "rejected"],
)
def test_a_cut_job_goes_on_to_the_next_article_when_bedrock_fails_a_call(failed: Exception) -> None:
    """As before v1-e42-t14: only a failure at Anthropic ends the job (`test_cut_job_anthropic.py`)."""

    async def ask() -> Watched:
        watched = Watched(raises(failed))
        with pytest.raises(type(failed)):
            await watched.ask()
        return watched

    assert run_in_virtual_time(ask()).model.ended_by is None


def test_a_cut_job_says_it_is_checking_after_the_markup_and_cutting_when_it_asks_again() -> None:
    async def ask() -> list[CutStage]:
        watched = Watched(answers_priced)
        for prompt_id in (CARD_SELECT_PROMPT_ID, CARD_MARKUP_PROMPT_ID, CARD_MARKUP_PROMPT_ID):
            await watched.ask(prompt_id)
        return watched.stages

    assert run_in_virtual_time(ask()) == [CutStage.CHECKING, CutStage.CUTTING, CutStage.CHECKING]


ANTHROPIC = ModelProvider.ANTHROPIC_API.value


@pytest.mark.parametrize("repairs", [None, CITE_CHOOSE_PROMPT_ID], ids=["first-call", "its-repair"])
@pytest.mark.parametrize(
    ("act", "elapsed", "unknown"),
    [
        (raises(ModelDeclined("cite.choose", "1.1.0", "declined", usage=PRICED)), 0, False),
        (raises(ModelDeclined("cite.choose", "1.1.0", "declined")), 0, True),
        (raises(ProviderUnavailable("bedrock", "no answer")), 0, True),
        (raises(ModelSpendLimitReached(ANTHROPIC, "a-model", "billing_error", "no more")), 0, False),
        (takes(timedelta(minutes=30)), 9, True),
        (answers_priced, 13, False),
    ],
    ids=["declined", "declined-unpriced", "unavailable", "anthropic-limit", "cut-off", "no-time-left"],
)
def test_a_failed_cite_call_sets_none_of_a_cut_jobs_marks_and_its_cost_still_counts(
    repairs: str | None, act: Callable[[], Awaitable[ModelUsage]], elapsed: int, unknown: bool
) -> None:
    """v1-e42-t10. It fails all the same, so the cite falls back to what the page states."""

    async def ask() -> WatchedModel:
        watched = Watched(act, elapsed=timedelta(minutes=elapsed))
        with pytest.raises(DomainError):
            await watched.ask(CITE_CHOOSE_PROMPT_ID, repairs=repairs)
        return watched.model

    model = run_in_virtual_time(ask())

    assert (model.out_of_time, model.unavailable, model.ended_by) == (False, False, None)
    assert model.cost_is_unknown is unknown


def test_a_cut_job_says_it_is_checking_through_the_cite_call_and_cutting_at_any_call_after_it() -> None:
    """v1-e42-t10. The second article's card is asked about again, which is a passage being cut."""

    async def ask() -> list[CutStage]:
        watched = Watched(answers_priced)
        await watched.ask(CARD_MARKUP_PROMPT_ID)
        await watched.ask(CITE_CHOOSE_PROMPT_ID)
        await watched.ask(CITE_CHOOSE_PROMPT_ID, repairs=CITE_CHOOSE_PROMPT_ID)
        for prompt_id in (CARD_SELECT_PROMPT_ID, CARD_MARKUP_PROMPT_ID, CARD_MARK_AGAIN_PROMPT_ID):
            await watched.ask(prompt_id)
        await watched.ask(CITE_CHOOSE_PROMPT_ID)
        await watched.ask(CARD_SELECT_PROMPT_ID)
        return watched.stages

    checking, cutting = CutStage.CHECKING, CutStage.CUTTING
    assert run_in_virtual_time(ask()) == [checking, cutting, checking, cutting, checking, cutting]


# ------------------------------------------------------------------------------------------------
# Articles
# ------------------------------------------------------------------------------------------------


class Articles:
    """Both of `BatchCutService`'s ports, each taking `fetch_time`, watched."""

    def __init__(self, *, elapsed: timedelta = timedelta(0), fetch_time: timedelta = timedelta(0)) -> None:
        self._fetch_time = fetch_time
        self.asked: list[str] = []
        self.stages: list[CutStage] = []
        self.no_text: list[tuple[AccessStatus, int | None]] = []
        self.clock = EventLoopClock(FAKE_EPOCH + elapsed)
        self.watched = WatchedArticles(
            fetching=self,
            cutting=self,
            fetches=JobFetches(),
            started_at=FAKE_EPOCH,
            clock=self.clock.now,
            report=self._report,
            gave_no_text=lambda status, http: self.no_text.append((status, http)),
            cutting_is_on=self._on,
        )

    async def _on(self) -> bool:
        return True

    async def _report(self, stage: CutStage) -> None:
        self.stages.append(stage)

    async def retrieve(self, url: str) -> FetchReport:
        self.asked.append(url)
        await asyncio.sleep(self._fetch_time.total_seconds())
        return FetchReport.model_construct(evidence=None, access_status=AccessStatus.ERROR, snapshot=None)

    async def cut_card(self, request: CutRequest) -> CutResult:
        return cast(Any, None)


@pytest.mark.parametrize(
    ("elapsed", "started"), [(timedelta(minutes=7, seconds=59), True), (timedelta(minutes=8), False)]
)
def test_a_cut_job_starts_no_article_from_minute_eight(elapsed: timedelta, started: bool) -> None:
    async def fetch() -> Articles:
        articles = Articles(elapsed=elapsed)
        if started:
            await articles.watched.retrieve("https://a.example")
        else:
            with pytest.raises(CutTookTooLong):
                await articles.watched.retrieve("https://a.example")
        return articles

    articles = run_in_virtual_time(fetch())

    assert len(articles.asked) == int(started)
    assert articles.watched.out_of_time is not started


def test_a_cut_jobs_fetch_is_cut_off_at_minute_fourteen() -> None:
    async def fetch() -> tuple[Articles, timedelta]:
        articles = Articles(elapsed=timedelta(minutes=5), fetch_time=timedelta(hours=1))
        with pytest.raises(CutTookTooLong):
            await articles.watched.retrieve("https://a.example")
        return articles, articles.clock.now() - FAKE_EPOCH

    articles, ended = run_in_virtual_time(fetch())

    assert ended == timedelta(minutes=14)
    assert articles.watched.out_of_time
    assert articles.no_text == [(AccessStatus.UNKNOWN, None)], "it was asked, and nobody could judge it"


def test_a_cut_job_fetches_at_most_ten_articles() -> None:
    async def fetch() -> Articles:
        articles = Articles()
        for number in range(10):
            await articles.watched.retrieve(f"https://{number}.example")
        with pytest.raises(ArticleLimitReached):
            await articles.watched.retrieve("https://eleventh.example")
        return articles

    articles = run_in_virtual_time(fetch())

    assert len(articles.asked) == 10
    assert not articles.watched.out_of_time


def test_a_cut_job_cuts_at_most_three_articles_and_fetches_none_after_them() -> None:
    async def fetch() -> Articles:
        articles = Articles()
        for number in range(3):
            await articles.watched.retrieve(f"https://{number}.example")
            await articles.watched.cut_card(cast(Any, None))
        with pytest.raises(ArticleLimitReached):
            await articles.watched.retrieve("https://fourth.example")
        return articles

    articles = run_in_virtual_time(fetch())

    assert len(articles.asked) == 3
    assert articles.stages == [CutStage.READING_ARTICLE, CutStage.CUTTING] * 3


# ------------------------------------------------------------------------------------------------
# The page that states an article's cite (`v1-e42-t33`)
# ------------------------------------------------------------------------------------------------


class SlowPages:
    """Cite pages that each take `answer_time`, and what was asked for: with one try, or with several."""

    def __init__(self, answer_time: timedelta) -> None:
        self._answer_time = answer_time
        self.tries: list[str] = []

    def saved(self, url: str) -> CitePage | None:
        return None

    async def fetch(self, url: str, *, once: bool = False) -> CitePage:
        self.tries.append("one" if once else "several")
        await asyncio.sleep(self._answer_time.total_seconds())
        return CitePage(url, "text/html", FAKE_EPOCH, b"a page")

    def keep(self, page: CitePage) -> None:
        raise AssertionError("nothing is kept here")


@pytest.mark.parametrize(
    ("elapsed", "answer_time", "read", "tries", "took"),
    [
        (timedelta(minutes=7, seconds=59), timedelta(seconds=14), True, ["one"], timedelta(seconds=14)),
        (timedelta(minutes=8), timedelta(seconds=14), False, [], timedelta(0)),
        (timedelta(minutes=1), timedelta(hours=1), False, ["one"], timedelta(seconds=15)),
    ],
    ids=["before-minute-eight", "from-minute-eight", "a-slow-page"],
)
def test_a_cut_job_asks_for_a_cite_page_once_before_minute_eight_and_waits_fifteen_seconds(
    elapsed: timedelta, answer_time: timedelta, read: bool, tries: list[str], took: timedelta
) -> None:
    async def ask() -> tuple[bool, list[str], timedelta]:
        clock, pages = EventLoopClock(FAKE_EPOCH + elapsed), SlowPages(answer_time)
        watched = WatchedCitePages(pages, fetches=JobFetches(), started_at=FAKE_EPOCH, clock=clock.now)
        began = clock.now()
        try:
            await watched.fetch("https://a.example")
        except CitePageUnavailable:
            return False, pages.tries, clock.now() - began
        return True, pages.tries, clock.now() - began

    assert run_in_virtual_time(ask()) == (read, tries, took)
