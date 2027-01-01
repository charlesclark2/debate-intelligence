"""What the budget guard counts for a card call's input: a measured bound for four calls (`v1-e42-t25`).

Every text here is made up. The sizes are the measured ones: the longest golden card's requests and an
article of about 204,000 characters, by their counts alone. Every expected figure is worked out beside it
from the committed prices, $0.0033 and $0.0165 per 1,000 of Sonnet 4.6's tokens.
"""

from __future__ import annotations

import json
import logging
import math
from collections.abc import Mapping, Sequence
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
from pydantic import BaseModel, JsonValue

from debate_core.application.budget import (
    BudgetExceededError,
    BudgetGuard,
    BudgetLimits,
    BudgetRun,
    CalendarMonth,
    Spend,
)
from debate_core.application.cite_choice import CiteChoice
from debate_core.application.claim_reading import ClaimAnswer
from debate_core.application.errors import InvalidModelOutput, OutputProblem
from debate_core.application.structured_output import repair_prompt, validate_model_output
from debate_core.domain.model_contracts import (
    EmbeddingResponse,
    ModelParams,
    ModelPrompt,
    ModelProvider,
    ModelResponse,
    ModelUsage,
    RenderedPrompt,
    RerankResponse,
    TaskClass,
)
from debate_core.integrations.bedrock.router import converse_request
from debate_core.integrations.claude_platform.router import messages_request
from debate_core.integrations.models.least_for_a_card import least_for_a_card
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.routing_policy import RoutingPolicy
from debate_core.integrations.models.usage import ModelPricing
from debate_core.integrations.models.usage_router import RoutePricing
from debate_core.testing.contracts.model_router import ContractPassage
from debate_core.testing.fakes.clock_and_ids import FixedClock

pytestmark = pytest.mark.anyio

CONFIG = Path(__file__).resolve().parents[5] / "config"
NOW = datetime(2026, 12, 28, 18, 0, tzinfo=UTC)
CARD = TaskClass.COMPLEX_REASONING
SELECT, MARKUP = ("card.select", "1.1.0"), ("card.markup", "2.0.0")
SENTENCE = "The cost of the plan is the part of it that the council has not been told about. "
PROBLEM = OutputProblem(loc=("passages",), type="missing", msg="Field required")
ANSWER_USD = 16_384 * 0.0165 / 1000
INPUT_USD = 0.0033 / 1000
A_CUTS_LIMIT = 0.75
SEARCH_USD = 0.05346
"""The dearest search before a card's first call: $0.0486 of Haiku 4.5 at its price before v1-e05-t26, and
10% more."""


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


def english(size: int) -> str:
    """`size` bytes of made-up English, each sentence labelled as an article's are."""
    labelled = "".join(f"[P{n}.S1] {SENTENCE}" for n in range(size // len(SENTENCE) + 1))
    return labelled[:size]


def pricer(environment: str = "prod") -> RoutePricing:
    """Over the committed prices and routes. The web's cuts run on prod's in dev and prod alike."""
    policy = RoutingPolicy.load(CONFIG / f"model_routing.{environment}.yaml")
    return RoutePricing(policy, ModelPricing.load(CONFIG / "model_pricing.yaml"))


def call(of: tuple[str, str], **variables: JsonValue) -> ModelPrompt:
    return ModelPrompt(prompt_id=of[0], prompt_version=of[1], variables=variables)


def repair(of: tuple[str, str], user: str, *, version: str | None = None) -> ModelPrompt:
    """The repair the structured-output guard would send, of a call that sent `user`."""
    rendered = RenderedPrompt(system="0", user=user)
    changed = {} if version is None else {"version": version}
    return repair_prompt(call(of), rendered, ContractPassage, [PROBLEM], **changed)


def bytes_of(prompt: ModelPrompt) -> int:
    variables = json.dumps(prompt.variables, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return len(variables.encode("utf-8"))


def input_tokens(prompt: ModelPrompt, *, environment: str = "prod") -> int:
    """What the guard counts for the input, taken back out of the ceiling's dollars."""
    ceiling = pricer(environment).structured_ceiling(CARD, prompt, None)
    assert ceiling.model_id == "anthropic.claude-sonnet-4-6"
    assert ceiling.usd is not None
    return round((ceiling.usd - ANSWER_USD) / INPUT_USD)


# ---------------------------------------------------------------------------------------------
# The four measured calls, and every other
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("prompt", "hundredths"),
    [
        (call(SELECT, article=english(50_000)), 35),
        (call(MARKUP, article=english(50_000)), 65),
        (repair(SELECT, english(50_000)), 35),
        (repair(MARKUP, english(50_000)), 65),
    ],
    ids=["select", "markup", "select-repair", "markup-repair"],
)
def test_a_measured_card_call_counts_its_wording_and_a_rate_for_each_byte_of_english(
    prompt: ModelPrompt, hundredths: int
) -> None:
    """6,000 for the wording, the rate for the article, and one a byte for all that is not English."""
    rest = bytes_of(prompt) - 50_000

    assert input_tokens(prompt) == 6_000 + math.ceil(50_000 * hundredths / 100) + rest


def test_a_short_card_call_is_never_counted_below_the_prompts_own_wording() -> None:
    """The old count said 18 tokens for a request whose wording alone is about 2,200."""
    assert input_tokens(call(SELECT, article="Short.")) == 6_000 + len('{"article":"Short."}')


@pytest.mark.parametrize(
    "prompt",
    [
        call(("card.select", "1.0.0"), article=english(50_000)),
        call(("card.select", "1.1.1"), article=english(50_000)),
        call(("card.markup", "1.1.0"), article=english(50_000)),
        call(("card.mark_again", "1.0.0"), article=english(50_000)),
        call(("card.select_again", "1.1.0"), article=english(50_000)),
        repair(("card.select", "1.0.0"), english(50_000)),
        repair(("card.mark_again", "1.0.0"), english(50_000)),
        repair(SELECT, english(50_000), version="9.0.0"),
        call(("model.repair", "1.0.0"), article=english(50_000)),
        call(("model.repair", "1.0.0"), article=english(50_000), failed_prompt=["card.select@1.1.0"]),
    ],
    ids=lambda prompt: f"{prompt.prompt_id}@{prompt.prompt_version}",
)
def test_every_other_prompt_and_version_keeps_the_pricing_of_one_token_a_byte(prompt: ModelPrompt) -> None:
    ceiling = pricer().structured_ceiling(CARD, prompt, None)

    assert ceiling.usd == pytest.approx(bytes_of(prompt) * INPUT_USD + ANSWER_USD, abs=1e-12)
    assert ceiling.input_bound is None


def test_the_same_card_call_on_another_model_keeps_the_pricing_of_one_token_a_byte() -> None:
    """Dev's command line sends card.select to a Claude 5 model, whose tokens nobody measured."""
    prompt = call(SELECT, article=english(50_000))
    pricing = ModelPricing.load(CONFIG / "model_pricing.yaml")

    ceiling = pricer("dev").structured_ceiling(CARD, prompt, None)

    price = pricing.price_for(ceiling.model_id)
    rates = price.token_rates(None) if price is not None else None
    assert ceiling.model_id != "anthropic.claude-sonnet-4-6" and rates is not None
    expected = (bytes_of(prompt) * rates[0] + 16_384 * rates[1]) / 1000
    assert ceiling.usd == pytest.approx(expected, abs=1e-12)


# ---------------------------------------------------------------------------------------------
# cite.choose and search.claim: a bound no request can pass (v1-e42-t10 and t41)
# ---------------------------------------------------------------------------------------------

PROMPTS = PromptRegistry.load(CONFIG.parent / "prompts")
SHORT_CALLS: dict[str, type[BaseModel]] = {"cite.choose": CiteChoice, "search.claim": ClaimAnswer}
SHORT_VERSIONS = [
    (prompt.spec.prompt_id, prompt.spec.version)
    for prompt in PROMPTS.prompts
    if prompt.spec.prompt_id in SHORT_CALLS
]
SHORT = TaskClass.HIGH_VOLUME
SHORT_ROUTES = {
    policy.resolve(SHORT).model_id: policy
    for policy in (RoutingPolicy.load(path) for path in sorted(CONFIG.glob("*_routing*.yaml")))
} | {
    policy.resolve(SHORT).model_id: policy
    for policy in (RoutingPolicy.load(path) for path in sorted(CONFIG.glob("model_routing.*.yaml")))
}
"""Each model a committed routing file gives the two calls, and a file that gives it."""
TOOL_TOKENS = 700
"""More than Anthropic's own wording of a tool call adds to a request, which no byte of ours shows."""


def short_call(of: tuple[str, str], *, repaired: bool = False, size: int = 3_000) -> ModelPrompt:
    """A made-up request of `cite.choose` or `search.claim`, or the one repair of it with 20 problems."""
    if of[0] == "cite.choose":
        shown = {name: english(size) for name in ("url", "authors", "dates", "regions")}
        prompt = call(of, **shown, max_quals_words=30, max_authors_with_quals=3)
    else:
        shown = {"sentence": SENTENCE, "topic": "A made-up topic.", "arguments": english(size)}
        prompt = call(of, **shown, min_queries=2, max_queries=4)
    if not repaired:
        return prompt
    return repair_prompt(prompt, PROMPTS.render(prompt), SHORT_CALLS[of[0]], [PROBLEM] * 20)


def request_bytes(prompt: ModelPrompt, schema: type[BaseModel], policy: RoutingPolicy) -> int:
    """Every byte of text a provider's router sends for `prompt`: both messages, and the schema as it goes."""
    rendered, route = PROMPTS.render(prompt), policy.resolve(SHORT)
    if route.provider is ModelProvider.BEDROCK:
        answer_format = converse_request(route, rendered.user, rendered.system, schema)["toolConfig"]
    else:
        answer_format = messages_request(route, rendered.user, rendered.system, schema)["output_config"]
    sent = (rendered.system or "", rendered.user, json.dumps(answer_format, ensure_ascii=False))
    return sum(len(text.encode("utf-8")) for text in sent)


@pytest.mark.parametrize("repaired", [False, True], ids=["first-call", "its-repair"])
@pytest.mark.parametrize("model_id", SHORT_ROUTES)
@pytest.mark.parametrize("of", SHORT_VERSIONS, ids="@".join)
def test_a_short_calls_pricing_bound_covers_every_byte_of_its_request(
    of: tuple[str, str], model_id: str, repaired: bool
) -> None:
    """One token a byte, which no tokenizer passes, for the variables, and 6,000 for all the rest. A longer
    wording or schema that no longer fits in those fails here, before any call."""
    policy, pricing = SHORT_ROUTES[model_id], ModelPricing.load(CONFIG / "model_pricing.yaml")
    prompt = short_call(of, repaired=repaired)

    ceiling = RoutePricing(policy, pricing).structured_ceiling(SHORT, prompt, None)

    assert ceiling.input_bound is not None, "the wording, the system prompt and the schema are left out"
    assert ceiling.input_bound.tokens == bytes_of(prompt) + 6_000
    assert request_bytes(prompt, SHORT_CALLS[of[0]], policy) + TOOL_TOKENS <= ceiling.input_bound.tokens
    price = pricing.price_for(model_id)
    rates = price.token_rates(None) if price is not None else None
    assert ceiling.model_id == model_id and rates is not None
    expected = ((bytes_of(prompt) + 6_000) * rates[0] + 2_048 * rates[1]) / 1000
    assert ceiling.usd == pytest.approx(expected, abs=1e-12)


# ---------------------------------------------------------------------------------------------
# Text unlike what was measured
# ---------------------------------------------------------------------------------------------

UNLIKE = {
    "spanish": "El costo del plan es la parte que nadie ha explicado todavía al consejo de la ciudad. ",
    "chinese": "该计划的费用是委员会尚未被告知的部分。",
    "greek": "Το κόστος του σχεδίου είναι το μέρος που δεν έχει εξηγηθεί. ",
    "words-run-together": "Thecostoftheplanisthepartofitthat thecouncilhasnotbeentoldabout ",
    "english-joined-by-strokes": "the/cost/of/the/plan is/the/part/of/it that/the/council/has/not ",
    "english-full-of-symbols": "The cost ∑∂ of the plan ≤≥ is the part of it that the council has not. ",
    "a-table-of-numbers": "2024 | 13.7 | 88.21 | 4,019 | -3.2 | 0.004 | the | 71 | 19.5 | of | 6 ",
    "links": "https://example.org/a/very/long/address/of/a/page?with=its&own=query#and-more ",
    "letters-spaced-out": "t h e c o s t o f t h e p l a n i s t h e p a r t o f i t ",
    "code": "for(i=0;i<n;i++){a[i]=b[i]^0x5f;c[i]=(a[i]>>3)|(b[i]<<5);} ",
}


@pytest.mark.parametrize("text", UNLIKE.values(), ids=UNLIKE.keys())
def test_text_unlike_what_was_measured_keeps_the_pricing_of_one_token_a_byte(text: str) -> None:
    prompt = call(SELECT, article=text * (12_000 // len(text)))

    assert input_tokens(prompt) == 6_000 + bytes_of(prompt)


def test_only_the_piece_that_is_unlike_pays_one_token_a_byte_in_a_card_call() -> None:
    """A table in the middle of an article costs its own size, not the article's."""
    table = UNLIKE["a-table-of-numbers"] * 140
    alone, mixed = english(40_000), english(20_000) + table + english(20_000)

    more = input_tokens(call(SELECT, article=mixed)) - input_tokens(call(SELECT, article=alone))

    # The pieces that hold an end of the table may fall on either side.
    assert len(table) * 0.8 < more < len(table) + 2 * 2_000 * 0.65


def test_a_long_address_in_an_english_piece_of_a_card_call_pays_for_itself() -> None:
    address = "https://example.org/" + "a1/" * 60
    plain, linked = SENTENCE * 20, SENTENCE * 20 + address
    assert len(linked) < 2_000

    more = input_tokens(call(SELECT, article=linked)) - input_tokens(call(SELECT, article=plain))

    assert more == len(address)


# ---------------------------------------------------------------------------------------------
# The two articles the old count refused
# ---------------------------------------------------------------------------------------------


class Spent:
    """A ledger that holds one figure."""

    def __init__(self, usd: float) -> None:
        self.usd = usd

    def spent(self, run_id: str, day: date, month: CalendarMonth) -> Spend:
        return Spend(run_usd=self.usd, day_usd=self.usd, month_usd=self.usd)


class Answering:
    """Answers every call with the same thing, billed at `tokens_in`."""

    def __init__(self, tokens_in: int | None = 1000, answer: Mapping[str, JsonValue] | None = None) -> None:
        self.tokens_in = tokens_in
        self.answer = answer or {"paragraph_id": 1, "start_offset": 0, "end_offset": 9}
        self.calls = 0

    async def generate_structured[OutputT: BaseModel](
        self,
        task_class: TaskClass,
        prompt: ModelPrompt,
        schema: type[OutputT],
        params: ModelParams | None = None,
    ) -> ModelResponse[OutputT]:
        self.calls += 1
        route = RoutingPolicy.load(CONFIG / "model_routing.prod.yaml").resolve(task_class, params)
        usage = ModelUsage(input_tokens=self.tokens_in, output_tokens=100, latency_ms=1.0)
        output = validate_model_output(
            schema, dict(self.answer), prompt=prompt, model_id=route.model_id, usage=usage
        )
        return ModelResponse[schema](
            output=output,
            route=route,
            usage=usage,
            prompt_id=prompt.prompt_id,
            prompt_version=prompt.prompt_version,
            invoked_at=NOW,
        )

    async def embed(self, texts: Sequence[str]) -> EmbeddingResponse:
        raise AssertionError("a card call embeds nothing")

    async def rerank(self, query: str, documents: Sequence[str]) -> RerankResponse:
        raise AssertionError("a card call reranks nothing")


def guarding(router: Answering, *, spent: float = 0.0) -> BudgetGuard:
    return BudgetGuard(
        router,
        limits=BudgetLimits(per_run_usd=A_CUTS_LIMIT),
        pricer=pricer(),
        ledger=Spent(spent),
        run=BudgetRun("a-cut"),
        clock=FixedClock(NOW),
    )


def of_size(prompt_of: tuple[str, str], *, total: int, unlike: int, repaired: bool) -> ModelPrompt:
    """A request of `total` bytes as the guard counts them, `unlike` of them not English."""

    def made(text: int, filler: int) -> ModelPrompt:
        if repaired:
            prompt = repair(prompt_of, english(text))
            return prompt.model_copy(update={"variables": {**prompt.variables, "json_schema": "0" * filler}})
        return call(prompt_of, article=english(text), research_need="0" * filler)

    placed = total - unlike
    prompt = made(placed, unlike - (bytes_of(made(placed, 0)) - placed))
    assert bytes_of(prompt) == total
    return prompt


@pytest.mark.parametrize(
    ("total", "unlike", "repaired", "spent", "needs"),
    [
        (139_087, 5_411, False, SEARCH_USD, 0.516),
        (151_000, 11_140, True, SEARCH_USD + 0.12716, 0.669),
        (212_266, 115, False, SEARCH_USD, 0.589),
        (191_913, 5_844, True, SEARCH_USD + 0.171145, 0.749),
    ],
    ids=[
        "the-longest-golden-card",
        "the-longest-golden-cards-repair",
        "about-204000-characters",
        "about-172000-characters-repaired",
    ],
)
async def test_a_very_long_articles_card_call_fits_a_web_cuts_limit(
    total: int, unlike: int, repaired: bool, spent: float, needs: float
) -> None:
    """`spent` is the dearest search, then the first answer at what it really cost.

    The last is just under the longest whose repair still fits: a first request of 180,000 bytes, which
    really used 48,792 tokens in and 614 out, $0.1610136 and $0.010131. The guard counts 6,000 tokens for its
    repair's wording, 65,125 for 186,069 bytes of English at 0.35 and 5,844 for the rest, $0.254, then
    $0.270 of answer.
    """
    prompt = of_size(SELECT, total=total, unlike=unlike, repaired=repaired)
    ceiling = pricer().structured_ceiling(CARD, prompt, None)
    router = Answering()

    await guarding(router, spent=spent).generate_structured(CARD, prompt, ContractPassage)

    assert router.calls == 1
    assert ceiling.usd is not None and spent + ceiling.usd == pytest.approx(needs, abs=0.002)


async def test_a_204000_character_articles_repair_no_longer_fits_a_web_cuts_limit() -> None:
    """Its first answer really cost $0.17182. The guard counts 6,000 + 76,418 + 5,844 tokens for the repair,
    $0.291, and $0.270 of answer: $0.787 with the search, over $0.75 (`v1-e05-t26`)."""
    prompt = of_size(SELECT, total=224_179, unlike=5_844, repaired=True)
    spent = SEARCH_USD + 0.17182
    ceiling = pricer().structured_ceiling(CARD, prompt, None)
    router = Answering()

    with pytest.raises(BudgetExceededError):
        await guarding(router, spent=spent).generate_structured(CARD, prompt, ContractPassage)

    assert router.calls == 0
    assert ceiling.usd is not None and spent + ceiling.usd == pytest.approx(0.787, abs=0.002)


async def test_a_card_call_whose_measured_bound_does_not_fit_is_still_refused() -> None:
    router = Answering()

    with pytest.raises(BudgetExceededError):
        await guarding(router).generate_structured(
            CARD, call(SELECT, article=english(500_000)), ContractPassage
        )

    assert router.calls == 0


# ---------------------------------------------------------------------------------------------
# The sentence's reading is held with its wording (v1-e42-t41)
# ---------------------------------------------------------------------------------------------

READING = ("search.claim", "1.0.0")
WORDING_USD = 6_000 * 0.0011 / 1000
"""The wording's 6,000 tokens at Haiku 4.5's $0.0011 per 1,000: $0.0066."""


@pytest.mark.parametrize("repaired", [False, True], ids=["first-call", "its-repair"])
@pytest.mark.parametrize(
    ("left_over", "calls"),
    [(0.000001, 1), (-0.000001, 0), (0.000001 - WORDING_USD, 0)],
    ids=["the-new-figure-fits", "just-short-of-it", "only-the-old-figure-fits"],
)
async def test_a_cut_is_refused_the_reading_its_budget_has_no_room_for_with_its_wording(
    left_over: float, calls: int, repaired: bool
) -> None:
    """The old figure is the variables' bytes and the longest answer, $0.011264. With it all three went out."""
    prompt = short_call(READING, repaired=repaired)
    old_figure = bytes_of(prompt) * 0.0011 / 1000 + 2_048 * 0.0055 / 1000
    spent = A_CUTS_LIMIT - (old_figure + WORDING_USD) - left_over
    assert spent + old_figure <= A_CUTS_LIMIT
    router = Answering(answer={"queries": ["one made-up query", "another made-up query"]})
    guard = guarding(router, spent=spent)

    if calls:
        await guard.generate_structured(SHORT, prompt, ClaimAnswer)
    else:
        with pytest.raises(BudgetExceededError):
            await guard.generate_structured(SHORT, prompt, ClaimAnswer)

    assert router.calls == calls


# ---------------------------------------------------------------------------------------------
# An answer above its bound says so, in the log alone
# ---------------------------------------------------------------------------------------------

BOUND = 6_000 + math.ceil(4_000 * 0.35) + len('{"article":""}')


def warnings(caplog: pytest.LogCaptureFixture) -> list[str]:
    return [record.getMessage() for record in caplog.records if record.levelno >= logging.WARNING]


@pytest.mark.parametrize("over", [0, 1])
async def test_a_card_call_above_its_pricing_bound_warns_once_with_no_word_of_the_request(
    over: int, caplog: pytest.LogCaptureFixture
) -> None:
    prompt = call(SELECT, article=english(4_000))

    await guarding(Answering(BOUND + over)).generate_structured(CARD, prompt, ContractPassage)

    said = (
        "a model call used more input tokens than its bound: card.select@1.1.0 on "
        f"anthropic.claude-sonnet-4-6, bound {BOUND}, used {BOUND + 1}"
    )
    assert warnings(caplog) == [said] * over


async def test_an_unusable_repair_above_its_pricing_bound_names_the_card_call_it_repairs(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """The answer was billed, so it is measured too."""
    router = Answering(90_000, answer={"paragraph_id": "x"})

    with pytest.raises(InvalidModelOutput):
        await guarding(router).generate_structured(CARD, repair(SELECT, english(4_000)), ContractPassage)

    said = "".join(warnings(caplog))
    assert "model.repair@1.0.0 of card.select@1.1.0 on" in said and said.endswith("used 90000")


@pytest.mark.parametrize(
    ("prompt", "used"),
    [(call(("card.mark_again", "1.0.0"), article="Short."), 3_000), (call(SELECT, article="Short."), None)],
    ids=["a-bound-that-leaves-out-the-wording", "no-count-reported"],
)
async def test_a_call_whose_pricing_bound_says_nothing_of_its_real_count_never_warns(
    prompt: ModelPrompt, used: int | None, caplog: pytest.LogCaptureFixture
) -> None:
    """One token a byte leaves out the prompt's wording, so a short request passes it every time."""
    await guarding(Answering(used)).generate_structured(CARD, prompt, ContractPassage)

    assert warnings(caplog) == []


# ---------------------------------------------------------------------------------------------
# The least a card needs (v1-e42-t34)
# ---------------------------------------------------------------------------------------------

WEBS_ROUTES = RoutingPolicy.load(CONFIG / "model_routing.prod.yaml")
WEBS_PRICES = ModelPricing.load(CONFIG / "model_pricing.yaml")
EMPTY_CALL = (6_000 + len("{}")) * INPUT_USD + ANSWER_USD
"""What the guard holds for a card call with nothing in it: the wording's bound, and the longest answer."""


@pytest.mark.parametrize("cite_version", [None, "1.1.0"], ids=["no-credentials-asked", "credentials-asked"])
def test_the_least_a_card_needs_is_its_second_calls_hold_and_its_first_calls_least_cost(
    cite_version: str | None,
) -> None:
    """$0.2901426 for card.markup, after the 2,172 tokens of wording that card.select really uses, $0.0071676.
    The credentials' call comes third. It needs $0.0317 in all, so it never asks for more."""
    least = least_for_a_card(WEBS_ROUTES, WEBS_PRICES, cite_version=cite_version)

    assert least == pytest.approx(EMPTY_CALL + 2_172 * INPUT_USD)
    assert least == pytest.approx(0.2973102)


def test_the_least_a_card_needs_counts_the_credentials_call_where_it_is_the_dearest() -> None:
    """With Haiku's route on Sonnet and 20,000 tokens out, the third call's hold is $0.3498066, after both
    card calls' own wording, 2,172 and 2,018 tokens."""
    high = WEBS_ROUTES.routes[CARD].model_copy(update={"max_tokens": 20_000})
    dear = WEBS_ROUTES.model_copy(update={"routes": {**WEBS_ROUTES.routes, TaskClass.HIGH_VOLUME: high}})

    asked = least_for_a_card(dear, WEBS_PRICES, cite_version="1.1.0")

    assert asked == pytest.approx(6_002 * INPUT_USD + 0.33 + (2_172 + 2_018) * INPUT_USD)
    assert least_for_a_card(dear, WEBS_PRICES, cite_version=None) == pytest.approx(0.2973102)


def test_the_least_a_card_needs_is_unknown_without_a_price() -> None:
    assert least_for_a_card(WEBS_ROUTES, ModelPricing({}), cite_version=None) is None
