"""The budget guard: a call that could take a run, a day or a month past its limit is never made (v1-e05-t07).

Since v1-e05-t22 the month is also held to what it has accrued by the day: the profile's monthly
budget x d / N on day d of an N-day month in America/Chicago, under a fixed per-day backstop. Those
cases are worked by hand on the 2026 calendar: September has 30 days, October 31.

The guard's own rules are tested over a fake pricer and ledger; acceptance criterion ac3 and the
repaired-call rule are tested end to end, through the real pricer, usage log and recording router,
over a fixture pricing file. Every expected ceiling and cost is worked out by hand beside it from
the fixture's prices; none is taken from a run. No model is reached: the router at the bottom
answers from a queue.
"""

from __future__ import annotations

import asyncio
import json
import os
from collections.abc import Mapping, Sequence
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest
from pydantic import BaseModel, JsonValue

from debate_core.application.budget import (
    BudgetExceededError,
    BudgetGuard,
    BudgetLimits,
    BudgetRun,
    CalendarMonth,
    CallCeiling,
    RunSpend,
    Spend,
    UnpricedModelError,
    UnreadableUsageLog,
    month_to_date_allowance,
)
from debate_core.application.errors import ModelUnavailableError
from debate_core.application.model_errors import ValidationPolicy
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.settings import Settings, load_settings
from debate_core.application.structured_output import StructuredOutputGuard, validate_model_output
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelProvider,
    ModelResponse,
    ModelUsage,
    RerankResponse,
    RerankResult,
    TaskClass,
)
from debate_core.integrations.models.factory import build_model_router
from debate_core.integrations.models.prompt_registry import PromptRegistry, load_prompt_file
from debate_core.integrations.models.routing_policy import ModelRoute, RoutingPolicy
from debate_core.integrations.models.usage import ModelPricing, UsageLog, UsageRecord
from debate_core.integrations.models.usage_router import RoutePricing, UsageRecordingRouter
from debate_core.testing.contracts.model_router import ContractPassage
from debate_core.testing.fakes.clock_and_ids import FixedClock

pytestmark = pytest.mark.anyio

REPOSITORY_ROOT = Path(__file__).resolve().parents[4]
FIXTURES = REPOSITORY_ROOT / "tests" / "fixtures"

CHICAGO = ZoneInfo("America/Chicago")
LATE_EVENING = datetime(2026, 9, 18, 3, 30, tzinfo=UTC)
"""22:30 on 2026-09-17 in Chicago."""
THE_DAY = date(2026, 9, 17)

RUN = "run-under-test"

FIXTURE_PRICES = """\
version: 1
models:
  test.haiku:
    input_usd_per_1k_tokens: 0.001
    output_usd_per_1k_tokens: 0.005
    as_of: 2026-10-26
    source: https://pricing.example.test/bedrock
  test.embed:
    input_usd_per_1k_tokens: 0.0002
    as_of: 2026-10-26
    source: https://pricing.example.test/bedrock
  test.rerank:
    usd_per_1k_search_units: 2.0
    as_of: 2026-10-26
    source: https://pricing.example.test/bedrock
  test.unpriced:
    input_usd_per_1k_tokens: null
    output_usd_per_1k_tokens: null
    as_of: null
    source: null
"""

VALID: Mapping[str, JsonValue] = {"paragraph_id": 3, "start_offset": 0, "end_offset": 42}
INVALID: Mapping[str, JsonValue] = {"paragraph_id": "the third", "start_offset": 0, "end_offset": 42}

WARMING = ModelPrompt(
    prompt_id="example.select-passage", prompt_version="1.0.0", variables={"tag": "Warming kills"}
)
"""Its variables are `{"tag":"Warming kills"}` as compact JSON: 23 bytes."""

WARMING_CEILING = 0.000523
"""23 bytes at $0.001/1K = $0.000023, plus the route's 100 max_tokens at $0.005/1K = $0.0005."""


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture(scope="module")
def registry() -> PromptRegistry:
    committed = PromptRegistry.load(REPOSITORY_ROOT / "prompts")
    example = load_prompt_file(FIXTURES / "prompts" / "example" / "select-passage.md")
    return PromptRegistry([*committed.prompts, example])


@pytest.fixture
def pricing(tmp_path: Path) -> ModelPricing:
    path = tmp_path / "model_pricing.yaml"
    path.write_text(FIXTURE_PRICES, encoding="utf-8")
    return ModelPricing.load(path)


@pytest.fixture
def log(tmp_path: Path) -> UsageLog:
    return UsageLog(tmp_path / "usage", local_zone=CHICAGO)


def policy() -> RoutingPolicy:
    def generative(model_id: str, max_tokens: int | None) -> ModelRoute:
        return ModelRoute(
            provider=ModelProvider.BEDROCK,
            model_id=model_id,
            region="us-east-1",
            max_tokens=max_tokens,
            timeout_seconds=30,
        )

    def scoring(model_id: str) -> ModelRoute:
        return ModelRoute(
            provider=ModelProvider.BEDROCK, model_id=model_id, region="us-east-1", timeout_seconds=30
        )

    return RoutingPolicy(
        routes={
            TaskClass.HIGH_VOLUME: generative("test.haiku", 100),
            TaskClass.COMPLEX_REASONING: generative("test.unpriced", 100),
            TaskClass.DEEP_AUDIT: generative("test.haiku", None),
            TaskClass.EMBEDDINGS: scoring("test.embed"),
            TaskClass.RERANK: scoring("test.rerank"),
        }
    )


type Planned = tuple[Mapping[str, JsonValue] | None, int | None, int | None]


class MeteredRouter:
    """Answers from a queue, reporting the tokens each answer is planned with; counts what reached it."""

    def __init__(self, planned: Sequence[Planned] = ()) -> None:
        self.planned = list(planned)
        self.calls: list[str] = []

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        self.calls.append(prompt.prompt_id)
        route = policy().resolve(task_class, params)
        answer, input_tokens, output_tokens = self.planned.pop(0)
        usage = ModelUsage(input_tokens=input_tokens, output_tokens=output_tokens, latency_ms=10.0)
        output = validate_model_output(
            schema,
            None if answer is None else dict(answer),
            prompt=prompt,
            model_id=route.model_id,
            usage=usage,
        )
        return ModelResponse[schema](
            output=output,
            route=route,
            usage=usage,
            prompt_id=prompt.prompt_id,
            prompt_version=prompt.prompt_version,
            invoked_at=LATE_EVENING,
        )

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        self.calls.append("embed")
        return EmbeddingResponse(
            vectors=tuple((1.0,) for _ in texts),
            route=policy().resolve(TaskClass.EMBEDDINGS),
            usage=ModelUsage(input_tokens=len(texts), latency_ms=10.0),
            invoked_at=LATE_EVENING,
        )

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        self.calls.append("rerank")
        return RerankResponse(
            results=tuple(
                RerankResult(index=index, relevance_score=-index) for index in range(len(documents))
            ),
            route=policy().resolve(TaskClass.RERANK),
            usage=ModelUsage(latency_ms=10.0),
            invoked_at=LATE_EVENING,
        )


def metered_chain(
    delegate: ModelRouter,
    log: UsageLog,
    pricing: ModelPricing,
    limits: BudgetLimits,
    *,
    clock: FixedClock | None = None,
) -> BudgetGuard:
    """The chain build_model_router puts round a real router: guard, then recorder, then the router."""
    clock = clock or FixedClock(LATE_EVENING)
    recording = UsageRecordingRouter(delegate, log=log, pricing=pricing, run_id=RUN, clock=clock)
    return BudgetGuard(
        recording,
        limits=limits,
        pricer=RoutePricing(policy(), pricing),
        ledger=log,
        run=BudgetRun(RUN),
        clock=clock,
        local_zone=CHICAGO,
    )


def earlier_record(
    cost: float | None, *, run_id: str = "an-earlier-run", at: datetime = LATE_EVENING
) -> UsageRecord:
    return UsageRecord(
        run_id=run_id,
        prompt_id="example.select-passage",
        prompt_version="1.0.0",
        model_id="test.haiku",
        attempt=1,
        input_tokens=1,
        output_tokens=1,
        latency_ms=1.0,
        estimated_cost_usd=cost,
        recorded_at=at,
    )


# ---------------------------------------------------------------------------------------------
# Acceptance criterion ac3, and the repaired call
# ---------------------------------------------------------------------------------------------


async def test_ac3_with_a_five_cent_run_budget_spent_the_next_call_is_refused_and_reaches_no_router(
    log: UsageLog, pricing: ModelPricing
) -> None:
    # The first call's ceiling is $0.000523, under $0.05, so it is made. It reports 50,000 input
    # tokens ($0.05) and 2,000 output tokens ($0.01): $0.06 spent, over the budget.
    delegate = MeteredRouter([(VALID, 50_000, 2_000), (VALID, 1, 1)])
    guard = metered_chain(delegate, log, pricing, BudgetLimits(per_run_usd=0.05))

    await guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)
    with pytest.raises(BudgetExceededError) as raised:
        await guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)

    assert delegate.calls == ["example.select-passage"]
    error = raised.value
    assert (error.limit_name, error.limit_usd, error.model_id) == ("per-run", 0.05, "test.haiku")
    assert error.spent_usd == pytest.approx(0.06)
    assert error.ceiling_usd == pytest.approx(WARMING_CEILING)
    assert len(log.read(THE_DAY)) == 1


async def test_both_attempts_of_a_repaired_call_count_against_the_budget(
    log: UsageLog, pricing: ModelPricing, registry: PromptRegistry
) -> None:
    # Attempt 1 (invalid): 25,000 input tokens = $0.025. Attempt 2 (the repair): 25,000 = $0.025.
    # $0.05 spent, so the next call's $0.000523 ceiling takes the run over $0.05. Counting only the
    # repair would leave $0.025 spent, and the next call would be made.
    delegate = MeteredRouter([(INVALID, 25_000, 0), (VALID, 25_000, 0), (VALID, 1, 1)])
    guard = metered_chain(delegate, log, pricing, BudgetLimits(per_run_usd=0.05))
    structured = StructuredOutputGuard(guard, registry)

    result = await structured.generate(
        TaskClass.HIGH_VOLUME, WARMING, ContractPassage, policy=ValidationPolicy(fail_closed=True)
    )
    with pytest.raises(BudgetExceededError) as raised:
        await guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)

    assert result.repair_attempted is True
    assert delegate.calls == ["example.select-passage", "model.repair"]
    assert raised.value.spent_usd == pytest.approx(0.05)


# ---------------------------------------------------------------------------------------------
# The per-day limit and the day it is read on
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("earlier_spend", "made"),
    [(1.999, True), (1.9996, False)],
    ids=["ceiling-fits", "ceiling-would-cross"],
)
async def test_per_day_budget_counts_every_run_of_the_day_and_this_calls_ceiling(
    earlier_spend: float, made: bool, log: UsageLog, pricing: ModelPricing
) -> None:
    # $1.999 + $0.000523 = $1.999523, under $2.00: made. $1.9996 + $0.000523 = $2.000123: refused.
    log.append(earlier_record(earlier_spend))
    delegate = MeteredRouter([(VALID, 1, 1)])
    guard = metered_chain(delegate, log, pricing, BudgetLimits(per_day_usd=2.0))

    if made:
        await guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)
    else:
        with pytest.raises(BudgetExceededError) as raised:
            await guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)
        assert raised.value.limit_name == "per-day"

    assert len(delegate.calls) == (1 if made else 0)


async def test_the_day_is_the_local_date_of_the_clock(log: UsageLog, pricing: ModelPricing) -> None:
    """Spend filed under 2026-09-17 counts at 22:30 that evening in Chicago, and not the next morning."""
    log.append(earlier_record(1.9999))
    delegate = MeteredRouter([(VALID, 1, 1)])

    with pytest.raises(BudgetExceededError):
        await metered_chain(delegate, log, pricing, BudgetLimits(per_day_usd=2.0)).generate_structured(
            TaskClass.HIGH_VOLUME, WARMING, ContractPassage
        )
    next_morning = FixedClock(LATE_EVENING + timedelta(hours=10))
    await metered_chain(
        delegate, log, pricing, BudgetLimits(per_day_usd=2.0), clock=next_morning
    ).generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)

    assert len(delegate.calls) == 1


# ---------------------------------------------------------------------------------------------
# The per-month limit and the month it is read in (v1-e05-t15)
# ---------------------------------------------------------------------------------------------

EARLY_IN_SEPTEMBER = datetime(2026, 9, 2, 15, 0, tzinfo=UTC)
"""10:00 on 2026-09-02 in Chicago: fifteen days before LATE_EVENING, in the same month."""

OCTOBER_LAST_EVENING = datetime(2026, 11, 1, 3, 0, tzinfo=UTC)
"""22:00 CDT on Saturday 2026-10-31 in Chicago, and already November in UTC."""

SEPTEMBER_LAST_EVENING = datetime(2026, 10, 1, 3, 0, tzinfo=UTC)
"""22:00 CDT on Wednesday 2026-09-30 in Chicago, the last day of a 30-day month; October in UTC."""


async def test_the_month_counts_every_day_of_it_and_not_only_today(
    log: UsageLog, pricing: ModelPricing
) -> None:
    # $49.9999 spent on 2 September: on the 17th, $49.9999 + $0.000523 = $50.000423 is over $50,
    # though the 17th itself has spent nothing. A day limit of $2 has room for it; the month has not.
    log.append(earlier_record(49.9999, at=EARLY_IN_SEPTEMBER))
    delegate = MeteredRouter([(VALID, 1, 1)])
    guard = metered_chain(delegate, log, pricing, BudgetLimits(per_day_usd=2.0, per_month_usd=50.0))

    with pytest.raises(BudgetExceededError) as raised:
        await guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)

    assert delegate.calls == []
    error = raised.value
    assert (error.limit_name, error.limit_usd, error.model_id) == ("per-month", 50.0, "test.haiku")
    assert error.spent_usd == pytest.approx(49.9999)
    assert error.remaining_usd == pytest.approx(0.0001)
    assert log.read(THE_DAY) == ()


async def test_the_next_month_starts_from_nothing(log: UsageLog, pricing: ModelPricing) -> None:
    log.append(earlier_record(49.9999, at=EARLY_IN_SEPTEMBER))
    delegate = MeteredRouter([(VALID, 1, 1)])
    first_of_october = FixedClock(datetime(2026, 10, 1, 15, 0, tzinfo=UTC))

    await metered_chain(
        delegate, log, pricing, BudgetLimits(per_month_usd=50.0), clock=first_of_october
    ).generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)

    assert delegate.calls == ["example.select-passage"]


@pytest.mark.parametrize("filed_in", [CHICAGO, UTC], ids=["files-named-in-chicago", "files-named-in-utc"])
async def test_the_month_turns_at_midnight_in_chicago_not_in_utc(
    filed_in: ZoneInfo, tmp_path: Path, pricing: ModelPricing
) -> None:
    """October's last evening in Chicago is November in UTC. Its spend is October's, wherever it is filed.

    A machine in UTC files it under 2026-11-01.jsonl, so the month is read from each record's
    timestamp, not from the name of its file: at 23:30 that evening the call is refused, and at
    01:30 the next morning, November in Chicago too, it is made.
    """
    log = UsageLog(tmp_path / "usage", local_zone=filed_in)
    log.append(earlier_record(49.9999, at=OCTOBER_LAST_EVENING))
    delegate = MeteredRouter([(VALID, 1, 1)])

    def guard_at(moment: datetime) -> BudgetGuard:
        return metered_chain(
            delegate, log, pricing, BudgetLimits(per_month_usd=50.0), clock=FixedClock(moment)
        )

    with pytest.raises(BudgetExceededError) as raised:
        await guard_at(OCTOBER_LAST_EVENING + timedelta(hours=1, minutes=30)).generate_structured(
            TaskClass.HIGH_VOLUME, WARMING, ContractPassage
        )
    await guard_at(OCTOBER_LAST_EVENING + timedelta(hours=3, minutes=30)).generate_structured(
        TaskClass.HIGH_VOLUME, WARMING, ContractPassage
    )

    assert raised.value.limit_name == "per-month"
    assert delegate.calls == ["example.select-passage"]


@pytest.mark.parametrize(
    ("moment", "month"),
    [
        (datetime(2026, 11, 1, 3, 0, tzinfo=UTC), CalendarMonth(2026, 10)),
        (datetime(2026, 11, 1, 6, 30, tzinfo=UTC), CalendarMonth(2026, 11)),
        (datetime(2027, 1, 1, 5, 59, tzinfo=UTC), CalendarMonth(2026, 12)),
        (datetime(2027, 1, 1, 6, 0, tzinfo=UTC), CalendarMonth(2027, 1)),
    ],
    ids=["october-evening", "november-small-hours", "new-years-eve-cst", "new-year-cst"],
)
def test_a_moment_s_month_is_its_month_in_chicago(moment: datetime, month: CalendarMonth) -> None:
    # CDT is UTC-5 until 02:00 on 2026-11-01; CST is UTC-6 after it.
    assert CalendarMonth.of(moment) == month


def test_a_month_knows_its_first_and_last_day() -> None:
    assert (CalendarMonth(2026, 2).first_day, CalendarMonth(2026, 2).last_day) == (
        date(2026, 2, 1),
        date(2026, 2, 28),
    )
    assert CalendarMonth(2026, 12).last_day == date(2026, 12, 31)
    assert CalendarMonth(2026, 9).isoformat() == "2026-09"


# ---------------------------------------------------------------------------------------------
# Fail closed: what cannot be priced is not free
# ---------------------------------------------------------------------------------------------


async def test_an_unpriced_model_is_refused_naming_it_when_a_limit_is_set(
    log: UsageLog, pricing: ModelPricing
) -> None:
    delegate = MeteredRouter([(VALID, 1, 1)])
    guard = metered_chain(delegate, log, pricing, BudgetLimits(per_day_usd=100.0))

    with pytest.raises(UnpricedModelError, match="test.unpriced") as raised:
        await guard.generate_structured(TaskClass.COMPLEX_REASONING, WARMING, ContractPassage)

    assert raised.value.model_id == "test.unpriced"
    assert delegate.calls == []


@pytest.mark.parametrize(
    "limits",
    [BudgetLimits(per_run_usd=100.0), BudgetLimits(per_day_usd=100.0), BudgetLimits(per_month_usd=100.0)],
    ids=["run-limit-only", "day-limit-only", "month-limit-only"],
)
async def test_an_unpriced_model_is_refused_whichever_limit_alone_is_set(
    limits: BudgetLimits, log: UsageLog, pricing: ModelPricing
) -> None:
    delegate = MeteredRouter([(VALID, 1, 1)])

    with pytest.raises(UnpricedModelError, match="test.unpriced"):
        await metered_chain(delegate, log, pricing, limits).generate_structured(
            TaskClass.COMPLEX_REASONING, WARMING, ContractPassage
        )

    assert limits.enforced is True
    assert delegate.calls == []


async def test_a_route_with_no_output_cap_is_refused_when_a_limit_is_set(
    log: UsageLog, pricing: ModelPricing
) -> None:
    delegate = MeteredRouter([(VALID, 1, 1)])
    guard = metered_chain(delegate, log, pricing, BudgetLimits(per_run_usd=100.0))

    with pytest.raises(UnpricedModelError, match="max_tokens"):
        await guard.generate_structured(TaskClass.DEEP_AUDIT, WARMING, ContractPassage)

    assert delegate.calls == []


async def test_without_a_limit_the_guard_neither_prices_nor_refuses(
    log: UsageLog, pricing: ModelPricing
) -> None:
    delegate = MeteredRouter([(VALID, 1, 1)])

    await metered_chain(delegate, log, pricing, BudgetLimits()).generate_structured(
        TaskClass.COMPLEX_REASONING, WARMING, ContractPassage
    )

    assert delegate.calls == ["example.select-passage"]


async def test_a_usage_log_that_cannot_be_read_refuses_the_call(log: UsageLog, pricing: ModelPricing) -> None:
    log.append(earlier_record(0.01))
    with log.path_for(THE_DAY).open("a", encoding="utf-8") as file:
        file.write("not a record\n")
    delegate = MeteredRouter([(VALID, 1, 1)])

    with pytest.raises(UnreadableUsageLog):
        await metered_chain(delegate, log, pricing, BudgetLimits(per_day_usd=2.0)).generate_structured(
            TaskClass.HIGH_VOLUME, WARMING, ContractPassage
        )

    assert delegate.calls == []


# ---------------------------------------------------------------------------------------------
# Embeddings and rerank
# ---------------------------------------------------------------------------------------------


async def test_embed_and_rerank_are_held_to_the_budget_too(log: UsageLog, pricing: ModelPricing) -> None:
    # Embedding "abc" and "de": 5 bytes at $0.0002/1K = $0.000001, under $0.005: made.
    # Reranking 250 documents: 3 search units at $2.00/1K = $0.006, over $0.005: refused.
    delegate = MeteredRouter()
    guard = metered_chain(delegate, log, pricing, BudgetLimits(per_run_usd=0.005))

    await guard.embed(["abc", "de"])
    with pytest.raises(BudgetExceededError) as raised:
        await guard.rerank("query", [f"document {number}" for number in range(250)])

    assert delegate.calls == ["embed"]
    assert raised.value.ceiling_usd == pytest.approx(0.006)


# ---------------------------------------------------------------------------------------------
# The ceilings RoutePricing works out
# ---------------------------------------------------------------------------------------------


def test_ceiling_of_a_structured_call_is_its_output_cap_and_its_variables_bytes(
    pricing: ModelPricing,
) -> None:
    ceiling = RoutePricing(policy(), pricing).structured_ceiling(TaskClass.HIGH_VOLUME, WARMING, None)

    assert (ceiling.model_id, ceiling.usd) == ("test.haiku", pytest.approx(WARMING_CEILING))


def test_ceiling_counts_bytes_not_characters_and_a_call_s_own_output_cap(pricing: ModelPricing) -> None:
    # {"tag":"Débat"} is 15 characters and 16 UTF-8 bytes: $0.000016. A 50-token cap: $0.00025.
    prompt = ModelPrompt(
        prompt_id="example.select-passage", prompt_version="1.0.0", variables={"tag": "Débat"}
    )

    ceiling = RoutePricing(policy(), pricing).structured_ceiling(
        TaskClass.HIGH_VOLUME, prompt, ModelParams(max_tokens=50)
    )

    assert ceiling.usd == pytest.approx(0.000266)


def test_ceiling_of_an_embedding_and_a_rerank(pricing: ModelPricing) -> None:
    pricer = RoutePricing(policy(), pricing)

    assert pricer.embedding_ceiling(["abc", "dé"]).usd == pytest.approx(6 * 0.0002 / 1000)
    assert pricer.rerank_ceiling("query", ["one"] * 101).usd == pytest.approx(2 * 2.0 / 1000)


def test_ceiling_of_an_unpriced_model_says_why() -> None:
    ceiling = RoutePricing(policy(), ModelPricing({})).structured_ceiling(
        TaskClass.HIGH_VOLUME, WARMING, None
    )

    assert (ceiling.model_id, ceiling.usd) == ("test.haiku", None)
    assert ceiling.unpriced_reason is not None
    assert "model_pricing" in ceiling.unpriced_reason


# ---------------------------------------------------------------------------------------------
# The guard's own rules, over a fake pricer and ledger
# ---------------------------------------------------------------------------------------------


class FixedPricer:
    def __init__(self, usd: float | None) -> None:
        self.usd = usd

    def structured_ceiling(
        self, task_class: TaskClass, prompt: ModelPrompt, params: ModelParams | None
    ) -> CallCeiling:
        return CallCeiling(model_id="test.haiku", usd=self.usd, unpriced_reason="no price in the test")

    def embedding_ceiling(self, texts: Sequence[str]) -> CallCeiling:
        return CallCeiling(model_id="test.embed", usd=self.usd)

    def rerank_ceiling(self, query: str, documents: Sequence[str]) -> CallCeiling:
        return CallCeiling(model_id="test.rerank", usd=self.usd)


class StillLedger:
    """A ledger whose spend never moves: only the guard's own holds change what it sees."""

    def __init__(self, run_usd: float = 0.0, day_usd: float = 0.0, month_usd: float = 0.0) -> None:
        self.spend = Spend(run_usd=run_usd, day_usd=day_usd, month_usd=month_usd)
        self.asked: list[tuple[str, date, CalendarMonth]] = []

    def spent(self, run_id: str, day: date, month: CalendarMonth) -> Spend:
        self.asked.append((run_id, day, month))
        return self.spend


class GatedRouter(MeteredRouter):
    """Holds every structured call until `gate` is set, so several are in flight at once."""

    def __init__(self) -> None:
        super().__init__([(VALID, 1, 1)] * 10)
        self.gate = asyncio.Event()

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        await self.gate.wait()
        return await super().generate_structured(task_class, prompt, schema, params)


def guard_over(
    delegate: ModelRouter,
    limits: BudgetLimits,
    pricer: FixedPricer,
    ledger: StillLedger,
    *,
    moment: datetime = LATE_EVENING,
) -> BudgetGuard:
    return BudgetGuard(
        delegate,
        limits=limits,
        pricer=pricer,
        ledger=ledger,
        run=BudgetRun(RUN),
        clock=FixedClock(moment),
        local_zone=CHICAGO,
    )


async def test_calls_in_flight_hold_their_ceilings_so_a_burst_cannot_overspend() -> None:
    # Each call could cost $0.02 under a $0.05 limit: two fit ($0.04), a third would make $0.06.
    delegate = GatedRouter()
    guard = guard_over(delegate, BudgetLimits(per_run_usd=0.05), FixedPricer(0.02), StillLedger())

    calls = [
        asyncio.ensure_future(guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage))
        for _ in range(4)
    ]
    await asyncio.sleep(0)
    delegate.gate.set()
    outcomes = await asyncio.gather(*calls, return_exceptions=True)

    assert [type(outcome).__name__ for outcome in outcomes] == [
        "ModelResponse[ContractPassage]",
        "ModelResponse[ContractPassage]",
        "BudgetExceededError",
        "BudgetExceededError",
    ]
    assert len(delegate.calls) == 2


async def test_a_finished_or_failed_call_lets_go_of_its_hold() -> None:
    class FailsOnce(MeteredRouter):
        failed = False

        async def generate_structured[OutputT: BaseModel](
            self,
            task_class: TaskClass,
            prompt: ModelPrompt,
            schema: type[OutputT],
            params: ModelParams | None = None,
        ) -> ModelResponse[OutputT]:
            if not self.failed:
                self.failed = True
                raise ModelUnavailableError("test.haiku", "unreachable")
            return await super().generate_structured(task_class, prompt, schema, params)

    delegate = FailsOnce([(VALID, 1, 1)] * 3)
    guard = guard_over(delegate, BudgetLimits(per_run_usd=0.05), FixedPricer(0.04), StillLedger())

    with pytest.raises(ModelUnavailableError):
        await guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)
    for _ in range(3):
        await guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)

    assert delegate.planned == []


# ---------------------------------------------------------------------------------------------
# One run, however many guards (v1-e08-t17): every router one command builds is one budget run
# ---------------------------------------------------------------------------------------------


def guard_of(
    run: BudgetRun, delegate: ModelRouter, limits: BudgetLimits, pricer: FixedPricer, ledger: StillLedger
) -> BudgetGuard:
    return BudgetGuard(
        delegate,
        limits=limits,
        pricer=pricer,
        ledger=ledger,
        run=run,
        clock=FixedClock(LATE_EVENING),
        local_zone=CHICAGO,
    )


async def test_calls_in_flight_through_two_guards_of_one_budget_run_hold_against_one_limit() -> None:
    # Each call could cost $0.02 under a $0.05 limit: two fit, whichever guard they go through.
    run = BudgetRun()
    expanding, cutting = GatedRouter(), GatedRouter()
    limits, pricer, ledger = BudgetLimits(per_run_usd=0.05), FixedPricer(0.02), StillLedger()
    guards = [
        guard_of(run, expanding, limits, pricer, ledger),
        guard_of(run, cutting, limits, pricer, ledger),
    ]

    calls = [
        asyncio.ensure_future(guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage))
        for guard in guards
        for _ in range(2)
    ]
    await asyncio.sleep(0)
    expanding.gate.set()
    cutting.gate.set()
    outcomes = await asyncio.gather(*calls, return_exceptions=True)

    assert [type(outcome).__name__ for outcome in outcomes] == [
        "ModelResponse[ContractPassage]",
        "ModelResponse[ContractPassage]",
        "BudgetExceededError",
        "BudgetExceededError",
    ]
    refused = outcomes[2]
    assert isinstance(refused, BudgetExceededError)
    assert (refused.limit_name, refused.spent_usd) == ("per-run", pytest.approx(0.04))
    assert (len(expanding.calls), len(cutting.calls)) == (2, 0)


async def test_guards_of_two_budget_runs_hold_nothing_against_each_other() -> None:
    first, second = GatedRouter(), GatedRouter()
    limits, pricer, ledger = BudgetLimits(per_run_usd=0.05), FixedPricer(0.02), StillLedger()
    guards = [
        guard_of(BudgetRun(), first, limits, pricer, ledger),
        guard_of(BudgetRun(), second, limits, pricer, ledger),
    ]

    calls = [
        asyncio.ensure_future(guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage))
        for guard in guards
        for _ in range(2)
    ]
    await asyncio.sleep(0)
    first.gate.set()
    second.gate.set()
    outcomes = await asyncio.gather(*calls, return_exceptions=True)

    assert [type(outcome).__name__ for outcome in outcomes] == ["ModelResponse[ContractPassage]"] * 4


async def test_a_budget_run_lets_go_of_a_hold_through_either_guard_when_its_call_ends() -> None:
    run = BudgetRun()
    limits, pricer, ledger = BudgetLimits(per_run_usd=0.05), FixedPricer(0.04), StillLedger()
    first = guard_of(run, MeteredRouter([(VALID, 1, 1)] * 2), limits, pricer, ledger)
    second = guard_of(run, MeteredRouter([(VALID, 1, 1)] * 2), limits, pricer, ledger)

    for guard in (first, second, first, second):
        await guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)


def test_a_budget_run_is_named_by_its_id_and_a_new_one_by_a_new_id() -> None:
    assert BudgetRun("run-under-test").run_id == "run-under-test"
    assert BudgetRun().run_id != BudgetRun().run_id


async def test_a_refusal_through_a_budget_runs_second_guard_names_what_the_whole_run_spent(
    log: UsageLog, pricing: ModelPricing
) -> None:
    # The first guard's call has a $0.000523 ceiling and reports 50,000 in and 2,000 out at test.haiku's
    # prices: $0.06 spent, under $0.0605. The second guard's call, with the same ceiling, would make
    # $0.060523, so it is refused, naming the $0.06 the run spent through the first.
    run = BudgetRun(RUN)
    limits = BudgetLimits(per_run_usd=0.0605)

    def guarded(delegate: ModelRouter) -> BudgetGuard:
        recording = UsageRecordingRouter(
            delegate, log=log, pricing=pricing, run_id=run.run_id, clock=FixedClock(LATE_EVENING)
        )
        return BudgetGuard(
            recording,
            limits=limits,
            pricer=RoutePricing(policy(), pricing),
            ledger=log,
            run=run,
            clock=FixedClock(LATE_EVENING),
            local_zone=CHICAGO,
        )

    second_router = MeteredRouter([(VALID, 1, 1)])
    await guarded(MeteredRouter([(VALID, 50_000, 2_000)])).generate_structured(
        TaskClass.HIGH_VOLUME, WARMING, ContractPassage
    )
    with pytest.raises(BudgetExceededError) as raised:
        await guarded(second_router).generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)

    assert second_router.calls == []
    assert (raised.value.limit_name, raised.value.limit_usd) == ("per-run", 0.0605)
    assert raised.value.spent_usd == pytest.approx(0.06)


async def test_the_guard_asks_the_ledger_for_this_run_on_the_local_day_in_the_chicago_month() -> None:
    ledger = StillLedger()
    guard = guard_over(
        MeteredRouter([(VALID, 1, 1)]), BudgetLimits(per_run_usd=1.0), FixedPricer(0.01), ledger
    )

    await guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)

    assert ledger.asked == [(RUN, THE_DAY, CalendarMonth(2026, 9))]


async def test_spend_exactly_at_the_limit_is_allowed_and_a_cent_more_is_not() -> None:
    at_limit = guard_over(
        MeteredRouter([(VALID, 1, 1)]),
        BudgetLimits(per_run_usd=0.05),
        FixedPricer(0.01),
        StillLedger(run_usd=0.04),
    )
    over = guard_over(
        MeteredRouter([(VALID, 1, 1)]),
        BudgetLimits(per_run_usd=0.05),
        FixedPricer(0.02),
        StillLedger(run_usd=0.04),
    )

    await at_limit.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)
    with pytest.raises(BudgetExceededError):
        await over.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)


@pytest.mark.parametrize("limit", ["per-run", "per-day", "per-month"])
async def test_every_limit_lets_a_call_land_exactly_on_it_and_refuses_one_a_cent_over(limit: str) -> None:
    """The boundary rule is one rule: $0.04 spent and a $0.01 ceiling is made under $0.05, $0.02 is not.

    On the month's last day, where what it has accrued is the whole month (v1-e05-t22), so the month
    is the limit that holds and not the allowance.
    """

    def guard(ceiling_usd: float) -> BudgetGuard:
        limits = {
            "per-run": BudgetLimits(per_run_usd=0.05),
            "per-day": BudgetLimits(per_day_usd=0.05),
            "per-month": BudgetLimits(per_month_usd=0.05),
        }[limit]
        spent = {"per-run": "run_usd", "per-day": "day_usd", "per-month": "month_usd"}[limit]
        return guard_over(
            MeteredRouter([(VALID, 1, 1)]),
            limits,
            FixedPricer(ceiling_usd),
            StillLedger(**{spent: 0.04}),
            moment=SEPTEMBER_LAST_EVENING,
        )

    await guard(0.01).generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)
    with pytest.raises(BudgetExceededError) as raised:
        await guard(0.02).generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)

    assert raised.value.limit_name == limit


async def test_the_month_is_checked_when_the_run_and_the_day_have_room() -> None:
    # The run and the day have spent nothing against $1 and $2; the month has $49.995 against $50,
    # so a $0.01 ceiling is refused by the month alone.
    delegate = MeteredRouter([(VALID, 1, 1)])
    guard = guard_over(
        delegate,
        BudgetLimits(per_run_usd=1.0, per_day_usd=2.0, per_month_usd=50.0),
        FixedPricer(0.01),
        StillLedger(month_usd=49.995),
    )

    with pytest.raises(BudgetExceededError) as raised:
        await guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)

    assert (raised.value.limit_name, raised.value.limit_usd) == ("per-month", 50.0)
    assert raised.value.remaining_usd == pytest.approx(0.005)
    assert delegate.calls == []


async def test_calls_in_flight_hold_their_ceilings_against_the_month_too() -> None:
    # $49.50 spent; each call could cost $0.25: one fits ($49.75), a second lands on $50.00 and is
    # made, a third would make $50.25. (Amounts a float holds exactly, so the boundary is the rule's.)
    # On 30 September, the month's last day, so all $50 has accrued (v1-e05-t22).
    delegate = GatedRouter()
    guard = guard_over(
        delegate,
        BudgetLimits(per_month_usd=50.0),
        FixedPricer(0.25),
        StillLedger(month_usd=49.5),
        moment=SEPTEMBER_LAST_EVENING,
    )

    calls = [
        asyncio.ensure_future(guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage))
        for _ in range(3)
    ]
    await asyncio.sleep(0)
    delegate.gate.set()
    outcomes = await asyncio.gather(*calls, return_exceptions=True)

    assert [type(outcome).__name__ for outcome in outcomes] == [
        "ModelResponse[ContractPassage]",
        "ModelResponse[ContractPassage]",
        "BudgetExceededError",
    ]


@pytest.mark.parametrize("name", ["per_run_usd", "per_day_usd", "per_month_usd"])
def test_a_negative_limit_is_refused(name: str) -> None:
    with pytest.raises(ValueError, match=name):
        BudgetLimits(**{name: -1.0})


def test_the_refusal_names_the_model_the_limit_and_the_amounts() -> None:
    error = BudgetExceededError(
        limit_name="per-run", limit_usd=0.05, spent_usd=0.06, ceiling_usd=0.000523, model_id="test.haiku"
    )

    assert str(error) == (
        "model call to test.haiku refused: the per-run budget is $0.0500, $0.0600 is already spent or "
        "held, $0.0000 remains, and this call could cost up to $0.0005"
    )


def test_a_month_refusal_names_the_month_and_what_remains_of_it_in_counts_only() -> None:
    error = BudgetExceededError(
        limit_name="per-month", limit_usd=50.0, spent_usd=49.99, ceiling_usd=0.0205, model_id="test.haiku"
    )

    assert str(error) == (
        "model call to test.haiku refused: the per-month budget is $50.0000, $49.9900 is already spent "
        "or held, $0.0100 remains, and this call could cost up to $0.0205"
    )
    assert error.remaining_usd == pytest.approx(0.01)


def test_the_log_ledger_is_what_the_guard_reads(log: UsageLog) -> None:
    """The record format the guard's ledger reads is the recorder's: one JSON object per line."""
    log.append(earlier_record(0.25, run_id=RUN))

    assert json.loads(log.path_for(THE_DAY).read_text(encoding="utf-8"))["estimated_cost_usd"] == 0.25
    assert log.spent(RUN, THE_DAY, CalendarMonth(2026, 9)) == Spend(
        run_usd=0.25, day_usd=0.25, month_usd=0.25
    )


# ---------------------------------------------------------------------------------------------
# Where the guard sits: built by build_model_router from the settings' limits
# ---------------------------------------------------------------------------------------------

EXAMPLE_ROUTING_FILE = REPOSITORY_ROOT / "config" / "model_routing.example.yaml"


def bedrock_settings(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **models: object) -> Settings:
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name, raising=False)
    return load_settings(
        environment="test",
        overrides={
            "models": {"provider": "bedrock", "routing_file": str(EXAMPLE_ROUTING_FILE)} | models,
            "storage": {"data_dir": str(tmp_path / "data")},
        },
        env_file=tmp_path / "no.env",
    )


def factory_router(
    settings: Settings,
    delegate: ModelRouter,
    mode: str,
    tmp_path: Path,
    pricing: Path | None,
    *,
    run: BudgetRun | None = None,
) -> ModelRouter:
    def real_router(policy: RoutingPolicy, *, aws_profile: str | None) -> ModelRouter:  # noqa: ARG001
        return delegate

    # `delegate` answers for either provider: dev's card.select is on the Claude API (v1-e09-t12).
    return build_model_router(
        settings,
        mode=mode,
        environ={},
        real_router={ModelProvider.BEDROCK: real_router, ModelProvider.ANTHROPIC_API: real_router},
        cassette_dir=tmp_path / "cassettes",
        clock=FixedClock(LATE_EVENING),
        run=run,
        pricing_file=pricing,
        usage_log=UsageLog.for_data_dir(settings.storage.data_dir, local_zone=CHICAGO),
    )


@pytest.mark.parametrize("mode", ["live", "record"])
async def test_build_model_router_holds_a_real_router_to_the_settings_run_budget(
    mode: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The example routing file sends high_volume to anthropic.claude-haiku-5-5 with 2048 max_tokens,
    # priced here as test.haiku is: a ceiling of $0.000023 + $0.01024 = $0.010263, under $0.05.
    # The first call reports $0.06 (as in ac3), so the second is refused before it is made.
    pricing = tmp_path / "model_pricing.yaml"
    pricing.write_text(
        FIXTURE_PRICES + "  anthropic.claude-haiku-5-5:\n"
        "    input_usd_per_1k_tokens: 0.001\n"
        "    output_usd_per_1k_tokens: 0.005\n"
        "    as_of: 2026-10-26\n"
        "    source: https://pricing.example.test/bedrock\n",
        encoding="utf-8",
    )
    settings = bedrock_settings(tmp_path, monkeypatch, budget_usd_per_run=0.05, budget_usd_daily=None)
    delegate = MeteredRouter([(VALID, 50_000, 2_000), (VALID, 1, 1)])
    router = factory_router(settings, delegate, mode, tmp_path, pricing)

    await router.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)
    with pytest.raises(BudgetExceededError) as raised:
        await router.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)

    assert delegate.calls == ["example.select-passage"]
    assert (raised.value.limit_name, raised.value.model_id) == ("per-run", "anthropic.claude-haiku-5-5")
    assert raised.value.ceiling_usd == pytest.approx(0.010263)


@pytest.mark.parametrize("shared", [True, False], ids=["one budget run", "a budget run each"])
async def test_build_model_router_routers_given_one_budget_run_share_its_per_run_limit(
    shared: bool, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # As above: the first router's call reports $0.06 against $0.05. Given the same run, the second
    # router's call is refused before it is made; each built with a run of its own, it is made.
    pricing = tmp_path / "model_pricing.yaml"
    pricing.write_text(FIXTURE_PRICES + HAIKU_PRICED_AS_TEST_HAIKU, encoding="utf-8")
    settings = bedrock_settings(tmp_path, monkeypatch, budget_usd_per_run=0.05, budget_usd_daily=None)
    run = BudgetRun() if shared else None
    expanding = MeteredRouter([(VALID, 50_000, 2_000)])
    cutting = MeteredRouter([(VALID, 1, 1)])
    first = factory_router(settings, expanding, "live", tmp_path, pricing, run=run)
    second = factory_router(settings, cutting, "live", tmp_path, pricing, run=run)

    await first.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)
    if shared:
        with pytest.raises(BudgetExceededError) as raised:
            await second.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)
        assert raised.value.spent_usd == pytest.approx(0.06)
    else:
        await second.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)

    assert cutting.calls == ([] if shared else ["example.select-passage"])
    records = UsageLog.for_data_dir(settings.storage.data_dir, local_zone=CHICAGO).read(THE_DAY)
    run_ids = [record.run_id for record in records]
    if run is not None:
        assert run_ids == [run.run_id]
    else:
        assert len(set(run_ids)) == 2


HAIKU_PRICED_AS_TEST_HAIKU = (
    "  anthropic.claude-haiku-5-5:\n"
    "    input_usd_per_1k_tokens: 0.001\n"
    "    output_usd_per_1k_tokens: 0.005\n"
    "    as_of: 2026-10-26\n"
    "    source: https://pricing.example.test/bedrock\n"
)


async def test_build_model_router_holds_a_real_router_to_the_settings_monthly_budget(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # $49.995 spent on 2 September; the example route's ceiling is $0.010263 (as above): $50.005263
    # is over the $50 month, with no run or day limit set at all.
    pricing = tmp_path / "model_pricing.yaml"
    pricing.write_text(FIXTURE_PRICES + HAIKU_PRICED_AS_TEST_HAIKU, encoding="utf-8")
    settings = bedrock_settings(tmp_path, monkeypatch, budget_usd_daily=None, budget_usd_monthly=50.0)
    UsageLog.for_data_dir(settings.storage.data_dir, local_zone=CHICAGO).append(
        earlier_record(49.995, at=EARLY_IN_SEPTEMBER)
    )
    delegate = MeteredRouter([(VALID, 1, 1)])

    with pytest.raises(BudgetExceededError) as raised:
        await factory_router(settings, delegate, "live", tmp_path, pricing).generate_structured(
            TaskClass.HIGH_VOLUME, WARMING, ContractPassage
        )

    assert delegate.calls == []
    assert (raised.value.limit_name, raised.value.limit_usd) == ("per-month", 50.0)
    assert raised.value.remaining_usd == pytest.approx(0.005)


async def test_build_model_router_refuses_an_unpriced_model_when_only_the_monthly_budget_is_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The fixture prices have no entry for the example route's anthropic.claude-haiku-5-5.
    pricing = tmp_path / "model_pricing.yaml"
    pricing.write_text(FIXTURE_PRICES, encoding="utf-8")
    settings = bedrock_settings(tmp_path, monkeypatch, budget_usd_daily=None, budget_usd_monthly=50.0)
    delegate = MeteredRouter([(VALID, 1, 1)])

    with pytest.raises(UnpricedModelError, match="anthropic.claude-haiku-5-5"):
        await factory_router(settings, delegate, "live", tmp_path, pricing).generate_structured(
            TaskClass.HIGH_VOLUME, WARMING, ContractPassage
        )

    assert delegate.calls == []


async def test_the_test_profile_s_zero_daily_budget_refuses_a_live_call_at_the_committed_prices(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The committed pricing file, and the test profile's daily limit of $0.

    The example routing file sends high_volume to Haiku with 2048 max_tokens: a ceiling of 23 bytes at
    $0.0001/1K ($0.0000023) plus 2048 tokens at $0.0005/1K ($0.001024), $0.0010263, over $0.
    """
    settings = bedrock_settings(tmp_path, monkeypatch)
    delegate = MeteredRouter([(VALID, 1, 1)])

    assert settings.models.budget_usd_daily == 0.0
    with pytest.raises(BudgetExceededError) as raised:
        await factory_router(settings, delegate, "live", tmp_path, None).generate_structured(
            TaskClass.HIGH_VOLUME, WARMING, ContractPassage
        )
    assert delegate.calls == []
    assert (raised.value.limit_name, raised.value.model_id) == ("per-day", "anthropic.claude-haiku-5-5")
    assert raised.value.ceiling_usd == pytest.approx(0.0010263)


# ---------------------------------------------------------------------------------------------
# What a run has spent, for the auto-cut report's command_cost_usd (v1-e08-t22)
# ---------------------------------------------------------------------------------------------


async def test_the_auto_cut_command_cost_is_what_the_per_run_limit_counted_through_every_router(
    log: UsageLog, pricing: ModelPricing
) -> None:
    """Two routers of one run, as `--expand-llm`'s and the cuts' are: the second's refusal names what
    the run spent through both, and the run's spend reads the same figure afterwards."""
    log.append(earlier_record(0.25))
    first = metered_chain(MeteredRouter([(VALID, 1000, 1000)]), log, pricing, BudgetLimits(per_run_usd=0.007))
    second = metered_chain(MeteredRouter([(VALID, 100, 100)]), log, pricing, BudgetLimits(per_run_usd=0.007))
    await first.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)
    await second.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)
    with pytest.raises(BudgetExceededError) as refused:
        await second.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)

    spent = RunSpend(BudgetRun(RUN), ledger=log, clock=FixedClock(LATE_EVENING), local_zone=CHICAGO).usd()

    # 1000 tokens in at $0.001/1K and 1000 out at $0.005/1K, then 100 and 100: $0.006 and $0.0006.
    assert spent == pytest.approx(0.0066)
    assert spent == refused.value.spent_usd, "the figure the per-run limit was checked against"


def test_the_auto_cut_command_cost_counts_the_runs_own_calls_on_every_day_it_ran(log: UsageLog) -> None:
    """A run past midnight in Chicago is one run: both days' calls count, another run's never do, and a
    call with no price adds nothing, as it adds nothing to what the limit counts."""
    log.append(earlier_record(0.125, run_id=RUN))
    log.append(earlier_record(0.5))
    log.append(earlier_record(0.25, run_id=RUN, at=LATE_EVENING + timedelta(hours=2)))
    log.append(earlier_record(None, run_id=RUN, at=LATE_EVENING + timedelta(hours=2)))
    after_midnight = FixedClock(LATE_EVENING + timedelta(hours=3))

    spent = RunSpend(BudgetRun(RUN), ledger=log, clock=after_midnight, local_zone=CHICAGO).usd()

    assert log.path_for(THE_DAY).is_file() and log.path_for(THE_DAY + timedelta(days=1)).is_file()
    assert spent == 0.375


def test_the_auto_cut_command_cost_asks_the_ledger_for_the_run_as_its_guards_do() -> None:
    ledger = StillLedger(run_usd=0.0123, day_usd=4.0, month_usd=40.0)

    spent = RunSpend(BudgetRun(RUN), ledger=ledger, clock=FixedClock(LATE_EVENING), local_zone=CHICAGO).usd()

    assert spent == 0.0123
    assert ledger.asked == [(RUN, THE_DAY, CalendarMonth(2026, 9))]


def test_a_usage_log_that_cannot_be_read_makes_the_auto_cut_command_cost_unknown(log: UsageLog) -> None:
    log.append(earlier_record(0.01, run_id=RUN))
    with log.path_for(THE_DAY).open("a", encoding="utf-8") as file:
        file.write("not a record\n")

    spent = RunSpend(BudgetRun(RUN), ledger=log, clock=FixedClock(LATE_EVENING), local_zone=CHICAGO).usd()

    assert spent is None


# ---------------------------------------------------------------------------------------------
# A card on each profile's card.select route fits its daily limit (v1-e09-t08; dev's route v1-e09-t12)
# ---------------------------------------------------------------------------------------------

LARGEST_GOLDEN_CARD_CALL_BYTES = 146_672
"""The largest input a card call on the golden corpus makes or could make, as the guard counts it
(one token per UTF-8 byte of the variables' compact JSON). pf-014's `card.select` carries 139,087
bytes; resent as its `model.repair`, with the rendered system prompt and the schema and no problem
listed, 146,672. Measured on 2026-12-03 over the local digest-checked snapshot copies, counts only.
Each problem a repair lists adds a short line of field names and counts."""

SONNET_4_6_OUTPUT_CEILING = 0.24576
"""complex_reasoning's 16,384 max_tokens at Sonnet 4.6's committed $0.015 per 1K output tokens."""

LARGEST_GOLDEN_CARD_CEILING = 0.685776
"""146,672 bytes at the committed $0.003 per 1K input tokens, $0.440016, plus $0.24576."""

SONNET_5_5_OUTPUT_CEILING = 0.16384
"""dev's card.select route's 16,384 max_tokens at Sonnet 5.5's committed $0.01 per 1K output tokens."""

LARGEST_GOLDEN_CARD_CEILING_ON_5_5 = 0.457184
"""146,672 bytes at Sonnet 5.5's committed $0.002 per 1K input tokens, $0.293344, plus $0.16384."""


def card_call_of(size: int) -> ModelPrompt:
    """A `card.select`-shaped prompt whose variables are `size` bytes of compact JSON.

    `{"numbered_snapshot":"` is 22 bytes, `","research_need":"` 19 and `"}` 2: 43 around the text.
    """
    return ModelPrompt(
        prompt_id="card.select",
        prompt_version="1.0.0",
        variables={"numbered_snapshot": "a" * (size - 63), "research_need": "b" * 20},
    )


def profile_settings(environment: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Settings:
    """The committed profile as it stands, routing file and limits included; only the data directory moved."""
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name, raising=False)
    return load_settings(
        environment=environment,
        overrides={"storage": {"data_dir": str(tmp_path / "data")}},
        env_file=tmp_path / "no.env",
    )


@pytest.mark.parametrize(
    ("environment", "model_id", "smallest_ceiling", "largest_ceiling", "daily_limit", "to_spare"),
    [
        (
            "dev",
            "claude-sonnet-5-5",
            SONNET_5_5_OUTPUT_CEILING + 0.000126,
            LARGEST_GOLDEN_CARD_CEILING_ON_5_5,
            8.0,
            7.542816,
        ),
        (
            "prod",
            "anthropic.claude-sonnet-4-6",
            SONNET_4_6_OUTPUT_CEILING + 0.000189,
            LARGEST_GOLDEN_CARD_CEILING,
            7.0,
            6.314224,
        ),
    ],
)
async def test_the_largest_card_call_on_each_profile_s_route_fits_its_daily_limit(
    environment: str,
    model_id: str,
    smallest_ceiling: float,
    largest_ceiling: float,
    daily_limit: float,
    to_spare: float,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """The guard's largest single reservation for a card, at the committed routes and prices.

    Admitted on a day with nothing spent, with `to_spare` left over; refused once the day has spent a
    cent more than that, so the figure is the guard's own and not only arithmetic. Prod's card.select
    goes on complex_reasoning's Sonnet 4.6; dev's on a route of its own, Sonnet 5.5 (v1-e09-t12).
    """
    settings = profile_settings(environment, tmp_path, monkeypatch)
    prompt = card_call_of(LARGEST_GOLDEN_CARD_CALL_BYTES)
    committed_pricing = ModelPricing.load(REPOSITORY_ROOT / "config" / "model_pricing.yaml")
    pricer = RoutePricing(RoutingPolicy.from_settings(settings), committed_pricing)

    variables = json.dumps(prompt.variables, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    assert len(variables.encode("utf-8")) == LARGEST_GOLDEN_CARD_CALL_BYTES
    assert settings.models.budget_usd_daily == daily_limit
    assert settings.models.budget_usd_per_run is None
    # The smallest such call, 63 bytes ($0.000126 on 5.5, $0.000189 on 4.6), reserves the output ceiling
    # and next to nothing else.
    smallest = pricer.structured_ceiling(TaskClass.COMPLEX_REASONING, card_call_of(63), None)
    assert (smallest.model_id, smallest.usd) == (model_id, pytest.approx(smallest_ceiling))
    ceiling = pricer.structured_ceiling(TaskClass.COMPLEX_REASONING, prompt, None)
    assert (ceiling.model_id, ceiling.usd) == (model_id, pytest.approx(largest_ceiling))
    assert daily_limit - largest_ceiling == pytest.approx(to_spare)

    admitted = MeteredRouter([(VALID, 1, 1)])
    await factory_router(settings, admitted, "live", tmp_path, None).generate_structured(
        TaskClass.COMPLEX_REASONING, prompt, ContractPassage
    )
    assert admitted.calls == ["card.select"]

    usage = UsageLog.for_data_dir(settings.storage.data_dir, local_zone=CHICAGO)
    usage.append(earlier_record(round(to_spare + 0.01, 6)))
    refused = MeteredRouter([(VALID, 1, 1)])
    with pytest.raises(BudgetExceededError) as raised:
        await factory_router(settings, refused, "live", tmp_path, None).generate_structured(
            TaskClass.COMPLEX_REASONING, prompt, ContractPassage
        )
    assert refused.calls == []
    assert (raised.value.limit_name, raised.value.limit_usd) == ("per-day", daily_limit)
    assert raised.value.ceiling_usd == pytest.approx(largest_ceiling)


# ---------------------------------------------------------------------------------------------
# The month-to-date allowance under the day's backstop (v1-e05-t22), on a hand-worked calendar
# ---------------------------------------------------------------------------------------------

PROFILE_LIMITS = BudgetLimits(per_day_usd=10.0, per_month_usd=100.0)
"""A whole environment's $10 a day and $100 a month (v1-e05-t22), which the worked figures below use.

A committed profile sets less, since web cuts have a share of both (v1-e42-t09)."""

OCTOBER_FIRST_MORNING = datetime(2026, 10, 1, 15, 0, tzinfo=UTC)
"""10:00 CDT on 2026-10-01: day 1 of a 31-day month."""

SEPTEMBER_FIFTEENTH_NOON = datetime(2026, 9, 15, 17, 0, tzinfo=UTC)
"""12:00 CDT on 2026-09-15: day 15 of a 30-day month, where $100 has accrued exactly $50."""

OCTOBER_TENTH_NOON = datetime(2026, 10, 10, 17, 0, tzinfo=UTC)
"""12:00 CDT on 2026-10-10: day 10 of a 31-day month, where $31 has accrued exactly $10."""

OCTOBER_TWENTY_EIGHTH_NOON = datetime(2026, 10, 28, 17, 0, tzinfo=UTC)
"""12:00 CDT on 2026-10-28: day 28 of a 31-day month."""

OCTOBER_THIRTIETH_EVENING = datetime(2026, 10, 31, 3, 0, tzinfo=UTC)
"""22:00 CDT on 2026-10-30: day 30 of a 31-day month, and already the 31st in UTC."""

ONE_CALL = ["example.select-passage"]
"""What the router behind the guard was asked, when the call was made."""


async def admitted_at(
    moment: datetime, ceiling_usd: float, ledger: StillLedger, limits: BudgetLimits = PROFILE_LIMITS
) -> list[str]:
    """The prompts the router was asked for, after one call at `moment` was let through."""
    delegate = MeteredRouter([(VALID, 1, 1)])
    guard = guard_over(delegate, limits, FixedPricer(ceiling_usd), ledger, moment=moment)
    await guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)
    return delegate.calls


async def refused_at(
    moment: datetime, ceiling_usd: float, ledger: StillLedger, limits: BudgetLimits = PROFILE_LIMITS
) -> BudgetExceededError:
    """The refusal of one call at `moment`, which never reached the router."""
    delegate = MeteredRouter([(VALID, 1, 1)])
    guard = guard_over(delegate, limits, FixedPricer(ceiling_usd), ledger, moment=moment)
    with pytest.raises(BudgetExceededError) as raised:
        await guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)
    assert delegate.calls == []
    return raised.value


@pytest.mark.parametrize(
    ("day", "accrued"),
    [
        (date(2026, 10, 1), pytest.approx(3.2258064516)),  # $100 x 1/31
        (date(2026, 9, 15), 50.0),  # $100 x 15/30, exactly
        (date(2026, 9, 17), pytest.approx(56.6666666667)),  # $100 x 17/30
        (date(2026, 10, 28), pytest.approx(90.3225806452)),  # $100 x 28/31
        (date(2026, 10, 30), pytest.approx(96.7741935484)),  # $100 x 30/31
        (date(2026, 9, 30), 100.0),  # $100 x 30/30, exactly
        (date(2026, 10, 31), 100.0),  # $100 x 31/31, exactly
        (date(2026, 2, 14), 50.0),  # $100 x 14/28, exactly
    ],
    ids=["oct-1", "sep-15", "sep-17", "oct-28", "oct-30", "sep-30", "oct-31", "feb-14"],
)
def test_the_allowance_is_the_month_times_the_day_over_the_days_in_the_month(
    day: date, accrued: float
) -> None:
    assert month_to_date_allowance(100.0, day) == accrued


@pytest.mark.parametrize("monthly_usd", [62.0, 60.0, 93.0, 100.0])
@pytest.mark.parametrize(
    "last_day",
    [date(2027, 2, 28), date(2028, 2, 29), date(2026, 9, 30), date(2026, 10, 31)],
    ids=["28-days", "29-days", "30-days", "31-days"],
)
def test_on_a_month_s_last_day_the_whole_month_has_accrued_exactly(
    monthly_usd: float, last_day: date
) -> None:
    """Not a cent's rounding short or over: $62 / 29 x 29 is $61.99999999999999 in floating point,
    and $62 x 29 / 29 is $62.00, so the allowance multiplies before it divides."""
    assert month_to_date_allowance(monthly_usd, last_day) == monthly_usd


async def test_on_the_first_of_a_31_day_month_the_month_may_spend_a_31st_of_itself() -> None:
    # Accrued: $100 x 1/31 = $3.2258. $3.00 spent today, the month's first: a $0.22 ceiling makes
    # $3.22 and is made; $0.23 makes $3.23, past the allowance, though the $10 backstop and the
    # $100 month have room for it.
    spent = StillLedger(day_usd=3.0, month_usd=3.0)

    assert await admitted_at(OCTOBER_FIRST_MORNING, 0.22, spent) == ONE_CALL
    error = await refused_at(OCTOBER_FIRST_MORNING, 0.23, spent)

    assert (error.limit_name, error.limit_usd) == ("month-to-date", pytest.approx(3.2258064516))
    assert (error.spent_usd, error.ceiling_usd) == (3.0, 0.23)
    assert error.remaining_usd == pytest.approx(0.2258064516)
    assert (error.accrued_usd, error.month_spent_usd, error.backstop_usd) == (
        pytest.approx(3.2258064516),
        3.0,
        10.0,
    )


async def test_mid_month_a_day_may_spend_what_earlier_days_left_unspent() -> None:
    # 17 September: $100 x 17/30 = $56.6667 accrued. Earlier days spent $34 of it and today $6: a
    # $3.50 call makes the day $9.50, nearly three days' share ($3.3333 each), and the month $43.50.
    assert await admitted_at(LATE_EVENING, 3.5, StillLedger(day_usd=6.0, month_usd=40.0)) == ONE_CALL


async def test_mid_month_the_allowance_refuses_what_the_month_and_the_backstop_would_admit() -> None:
    # 17 September: $56.6667 accrued. $55 spent, $1 of it today: a $2 call would make the month $57,
    # past the allowance, with $43 of the month and $7 of the backstop to spare.
    error = await refused_at(LATE_EVENING, 2.0, StillLedger(day_usd=1.0, month_usd=55.0))

    assert (error.limit_name, error.limit_usd) == ("month-to-date", pytest.approx(56.6666666667))
    assert error.remaining_usd == pytest.approx(1.6666666667)
    assert (error.accrued_usd, error.month_spent_usd, error.backstop_usd) == (
        pytest.approx(56.6666666667),
        55.0,
        10.0,
    )


async def test_on_the_last_day_of_a_30_day_month_the_whole_month_has_accrued() -> None:
    # 30 September (already 1 October in UTC): $100 x 30/30 = $100. $99.75 spent, $0.75 of it today:
    # a $0.25 call lands on $100.00 exactly and is made; $0.50 would make $100.25, and the month,
    # checked before the allowance, is the limit the refusal names.
    spent = StillLedger(day_usd=0.75, month_usd=99.75)

    assert await admitted_at(SEPTEMBER_LAST_EVENING, 0.25, spent) == ONE_CALL
    error = await refused_at(SEPTEMBER_LAST_EVENING, 0.5, spent)

    assert (error.limit_name, error.limit_usd, error.spent_usd) == ("per-month", 100.0, 99.75)
    assert (error.accrued_usd, error.month_spent_usd, error.backstop_usd) == (100.0, 99.75, 10.0)


async def test_on_the_last_day_of_a_31_day_month_the_whole_month_has_accrued_and_the_day_before_not() -> None:
    # 31 October: $100 x 31/31 = $100, so with $96.50 spent a $0.50 call ($97.00) is made, and with
    # $99.50 spent it lands on $100.00 exactly and is made. On the 30th only $100 x 30/31 = $96.7742
    # had accrued, and the first of them is refused.
    spent = StillLedger(day_usd=0.5, month_usd=96.5)

    assert await admitted_at(OCTOBER_LAST_EVENING, 0.5, spent) == ONE_CALL
    assert await admitted_at(OCTOBER_LAST_EVENING, 0.5, StillLedger(month_usd=99.5)) == ONE_CALL
    error = await refused_at(OCTOBER_THIRTIETH_EVENING, 0.5, spent)

    assert (error.limit_name, error.limit_usd) == ("month-to-date", pytest.approx(96.7741935484))
    assert (error.accrued_usd, error.month_spent_usd, error.backstop_usd) == (
        pytest.approx(96.7741935484),
        96.5,
        10.0,
    )


async def test_the_backstop_stops_a_day_the_carried_forward_balance_would_let_through() -> None:
    # 28 October: $100 x 28/31 = $90.3226 accrued, and $5 spent this month, all of it today: $85.32
    # carried forward. A $5 call lands the day on $10.00 exactly and is made; a $6 call would make
    # it $11, and the $10 backstop refuses it with $84.32 of the allowance unspent.
    spent = StillLedger(day_usd=5.0, month_usd=5.0)

    assert await admitted_at(OCTOBER_TWENTY_EIGHTH_NOON, 5.0, spent) == ONE_CALL
    error = await refused_at(OCTOBER_TWENTY_EIGHTH_NOON, 6.0, spent)

    assert (error.limit_name, error.limit_usd, error.spent_usd) == ("per-day", 10.0, 5.0)
    assert (error.accrued_usd, error.month_spent_usd, error.backstop_usd) == (
        pytest.approx(90.3225806452),
        5.0,
        10.0,
    )
    # Without the backstop, the allowance alone would have made it.
    assert (
        await admitted_at(OCTOBER_TWENTY_EIGHTH_NOON, 6.0, spent, BudgetLimits(per_month_usd=100.0))
        == ONE_CALL
    )


@pytest.mark.parametrize(
    ("moment", "monthly_usd", "month_spent_usd", "accrued_usd"),
    [(SEPTEMBER_FIFTEENTH_NOON, 100.0, 49.75, 50.0), (OCTOBER_TENTH_NOON, 31.0, 9.75, 10.0)],
    ids=["day-15-of-30", "day-10-of-31"],
)
async def test_a_call_landing_exactly_on_the_allowance_is_made_and_one_a_quarter_over_is_not(
    moment: datetime, monthly_usd: float, month_spent_usd: float, accrued_usd: float
) -> None:
    """$100 x 15/30 is $50.00 and $31 x 10/31 is $10.00, exactly; $0.25 more lands on it."""
    limits = BudgetLimits(per_month_usd=monthly_usd)
    spent = StillLedger(month_usd=month_spent_usd)

    assert await admitted_at(moment, 0.25, spent, limits) == ONE_CALL
    error = await refused_at(moment, 0.5, spent, limits)

    assert (error.limit_name, error.limit_usd, error.accrued_usd) == (
        "month-to-date",
        accrued_usd,
        accrued_usd,
    )
    assert (error.month_spent_usd, error.backstop_usd) == (month_spent_usd, None)


@pytest.mark.parametrize(
    ("ledger", "limit_name", "held_against"),
    [
        (StillLedger(day_usd=0.0, month_usd=49.5), "month-to-date", 50.0),
        (StillLedger(day_usd=9.5, month_usd=9.5), "per-day", 10.0),
    ],
    ids=["against-the-allowance", "against-the-backstop"],
)
async def test_calls_in_flight_hold_their_ceilings_against_the_allowance_and_the_backstop(
    ledger: StillLedger, limit_name: str, held_against: float
) -> None:
    # 15 September: $50.00 accrued. Each call could cost $0.25: with $49.50 of the month spent (or
    # $9.50 of the day's $10), two fit, the second landing exactly on the limit; a third would not.
    delegate = GatedRouter()
    guard = guard_over(delegate, PROFILE_LIMITS, FixedPricer(0.25), ledger, moment=SEPTEMBER_FIFTEENTH_NOON)

    calls = [
        asyncio.ensure_future(guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage))
        for _ in range(3)
    ]
    await asyncio.sleep(0)
    delegate.gate.set()
    outcomes = await asyncio.gather(*calls, return_exceptions=True)

    assert [type(outcome).__name__ for outcome in outcomes] == [
        "ModelResponse[ContractPassage]",
        "ModelResponse[ContractPassage]",
        "BudgetExceededError",
    ]
    refused = outcomes[2]
    assert isinstance(refused, BudgetExceededError)
    assert (refused.limit_name, refused.spent_usd) == (limit_name, held_against)
    # What the month has spent, and the two calls in flight hold.
    assert refused.month_spent_usd == ledger.spend.month_usd + 0.5


async def test_without_a_monthly_budget_nothing_accrues_and_the_refusal_says_so() -> None:
    # 17 September, a $10 backstop and no month: $80 spent this month, $9 of it today. A $1 call lands
    # the day on $10.00 and is made, though $100 a month would have accrued only $56.6667; $1.50 is not.
    backstop_only = BudgetLimits(per_day_usd=10.0)
    spent = StillLedger(day_usd=9.0, month_usd=80.0)

    assert await admitted_at(LATE_EVENING, 1.0, spent, backstop_only) == ONE_CALL
    error = await refused_at(LATE_EVENING, 1.5, spent, backstop_only)

    assert (error.limit_name, error.limit_usd) == ("per-day", 10.0)
    assert (error.accrued_usd, error.month_spent_usd, error.backstop_usd) == (None, None, 10.0)


async def test_the_allowance_is_read_on_the_chicago_calendar_whatever_the_machine_s_zone() -> None:
    """22:00 CDT on 30 September is 1 October in UTC: the backstop's day is the machine's, the
    allowance September's whole $100, not October's $3.2258."""
    ledger = StillLedger(day_usd=0.0, month_usd=99.0)
    delegate = MeteredRouter([(VALID, 1, 1)])
    guard = BudgetGuard(
        delegate,
        limits=PROFILE_LIMITS,
        pricer=FixedPricer(1.0),
        ledger=ledger,
        run=BudgetRun(RUN),
        clock=FixedClock(SEPTEMBER_LAST_EVENING),
        local_zone=UTC,
    )

    await guard.generate_structured(TaskClass.HIGH_VOLUME, WARMING, ContractPassage)

    assert delegate.calls == ONE_CALL
    assert ledger.asked == [(RUN, date(2026, 10, 1), CalendarMonth(2026, 9))]


def test_a_refusal_names_the_limit_that_held_then_the_allowance_the_month_and_the_backstop() -> None:
    allowance = BudgetExceededError(
        limit_name="month-to-date",
        limit_usd=56.666666666666664,
        spent_usd=55.0,
        ceiling_usd=2.0,
        model_id="test.haiku",
        accrued_usd=56.666666666666664,
        month_spent_usd=55.0,
        backstop_usd=10.0,
    )
    backstop = BudgetExceededError(
        limit_name="per-day",
        limit_usd=10.0,
        spent_usd=5.0,
        ceiling_usd=6.0,
        model_id="test.haiku",
        accrued_usd=90.3225806451613,
        month_spent_usd=5.0,
        backstop_usd=10.0,
    )

    assert str(allowance) == (
        "model call to test.haiku refused: the month-to-date budget is $56.6667, $55.0000 is already "
        "spent or held, $1.6667 remains, and this call could cost up to $2.0000; the month-to-date "
        "allowance is $56.6667, the month has spent or holds $55.0000, and the day's backstop is $10.0000"
    )
    assert str(backstop) == (
        "model call to test.haiku refused: the per-day budget is $10.0000, $5.0000 is already spent or "
        "held, $5.0000 remains, and this call could cost up to $6.0000; the month-to-date allowance is "
        "$90.3226, the month has spent or holds $5.0000, and the day's backstop is $10.0000"
    )


def test_a_refusal_with_no_month_or_no_backstop_says_which_is_not_set() -> None:
    no_month = BudgetExceededError(
        limit_name="per-day",
        limit_usd=10.0,
        spent_usd=9.0,
        ceiling_usd=1.5,
        model_id="test.haiku",
        backstop_usd=10.0,
    )
    no_backstop = BudgetExceededError(
        limit_name="month-to-date",
        limit_usd=50.0,
        spent_usd=49.75,
        ceiling_usd=0.5,
        model_id="test.haiku",
        accrued_usd=50.0,
        month_spent_usd=49.75,
    )

    assert str(no_month) == (
        "model call to test.haiku refused: the per-day budget is $10.0000, $9.0000 is already spent or "
        "held, $1.0000 remains, and this call could cost up to $1.5000; no monthly budget is set, so "
        "nothing accrues, and the day's backstop is $10.0000"
    )
    assert str(no_backstop) == (
        "model call to test.haiku refused: the month-to-date budget is $50.0000, $49.7500 is already "
        "spent or held, $0.2500 remains, and this call could cost up to $0.5000; the month-to-date "
        "allowance is $50.0000, the month has spent or holds $49.7500, and no daily backstop is set"
    )


async def test_build_model_router_holds_a_real_router_to_what_the_settings_month_has_accrued(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 17 September: $100 x 17/30 = $56.6667 accrued. $56.66 spent on 2 September, in the real usage
    # log; the example route's ceiling is $0.010263 (below): $56.670263 is past the allowance, with
    # $43.34 of the month and the whole $10 backstop to spare.
    pricing = tmp_path / "model_pricing.yaml"
    pricing.write_text(FIXTURE_PRICES + HAIKU_PRICED_AS_TEST_HAIKU, encoding="utf-8")
    settings = bedrock_settings(tmp_path, monkeypatch, budget_usd_daily=10.0, budget_usd_monthly=100.0)
    UsageLog.for_data_dir(settings.storage.data_dir, local_zone=CHICAGO).append(
        earlier_record(56.66, at=EARLY_IN_SEPTEMBER)
    )
    delegate = MeteredRouter([(VALID, 1, 1)])

    with pytest.raises(BudgetExceededError) as raised:
        await factory_router(settings, delegate, "live", tmp_path, pricing).generate_structured(
            TaskClass.HIGH_VOLUME, WARMING, ContractPassage
        )

    assert delegate.calls == []
    error = raised.value
    assert (error.limit_name, error.limit_usd) == ("month-to-date", pytest.approx(56.6666666667))
    assert error.ceiling_usd == pytest.approx(0.010263)
    assert (error.accrued_usd, error.month_spent_usd, error.backstop_usd) == (
        pytest.approx(56.6666666667),
        pytest.approx(56.66),
        10.0,
    )
