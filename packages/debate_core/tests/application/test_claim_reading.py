"""`search.claim`: a find's sentence read into queries, and an argument and need where one fits (v1-e08-t31).

The reader runs over a small taxonomy written here, through the real structured-output guard and the
committed prompt registry, on fake routers only: :class:`FakeModelRouter` over the committed fixture
`tests/fixtures/model_outputs/search.claim/`, keyed on every variable the prompt is sent, and
:class:`ScriptedModelRouter` for the answers it must refuse. Expected queries, ids, prompt variables and
warnings are written by hand (working agreement 6).
"""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Final

import pytest
from pydantic import ValidationError

from debate_core.application.budget import BudgetExceededError, UnpricedModelError
from debate_core.application.claim_reading import (
    CLAIM_PROMPT_ID,
    CLAIM_PROMPT_VERSION,
    ClaimReader,
    ClaimReading,
)
from debate_core.application.errors import ProviderUnavailable
from debate_core.application.federated_search import FederatedSearchService, SearchTopics
from debate_core.application.federated_search_types import ExpansionRequest, SearchRequest
from debate_core.application.query_expansion import parse_argument_taxonomy
from debate_core.application.settings import ConfigurationError
from debate_core.application.structured_output import StructuredOutputGuard
from debate_core.domain.model_contracts import ModelProvider, TaskClass
from debate_core.integrations.models.fake_router import FakeModelRouter
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.testing.fakes.clock_and_ids import FixedClock, SequentialIdGenerator
from debate_core.testing.fakes.model_router import ScriptedModelRouter
from debate_core.testing.fakes.persistence import InMemorySearchRepository
from debate_core.testing.fakes.providers import FakeSearchProvider

REPOSITORY: Final = Path(__file__).resolve().parents[4]
MODEL_OUTPUTS: Final = REPOSITORY / "tests" / "fixtures" / "model_outputs"
NOW: Final = datetime(2026, 12, 14, 12, 0, tzinfo=UTC)

TAXONOMY: Final = parse_argument_taxonomy(
    """
schema_version: 2
taxonomy_version: 0.1.0
variables:
  query: The query.
  topic: The topic.
families:
  - id: test-scenario
    label: Test scenarios
    kinds: [da]
    needs:
      - {id: uniqueness, label: Uniqueness, description: Where things stand now., aliases: [uq],
         recency_days: 14}
      - {id: link, label: Link, description: How it starts., aliases: [l], recency_days: 30}
  - id: test-framing
    label: Test framing
    kinds: [framework]
    needs:
      - {id: framework-good, label: Framework good, description: Why to use it., recency_days: any}
      - {id: answers, label: Answers, description: Why not., aliases: [at], recency_days: any}
arguments:
  - id: test-da
    label: Test DA
    kind: da
    formats: [POLICY]
    aliases: [tda]
    review: awaiting_coach_review
    templates:
      uniqueness: [{text: "{query} now"}]
      link: [{text: "{query} link"}]
  - id: test-framework
    label: Test framework
    kind: framework
    formats: [LD]
    review: awaiting_coach_review
    templates:
      framework-good: [{text: "{topic} framework good"}]
      answers: [{text: "framework critique"}]
  - id: test-ld-da
    label: Test LD DA
    kind: da
    formats: [LD]
    review: awaiting_coach_review
    templates:
      uniqueness: [{text: "{query} now"}]
      link: [{text: "{query} link"}]
topics:
  - {id: test-topic, format: POLICY, review: awaiting_coach_review, variables: {topic: preset subject}}
  - {id: test-ld-topic, format: LD, review: awaiting_coach_review, variables: {topic: ld subject}}
""",
    source="the claim reading tests' taxonomy",
)

SENTENCE: Final = "Rural clinic closures raise the cost of care"
"""The sentence the committed fixture answers, on `test-topic`."""

POLICY_ARGUMENTS: Final = (
    "- test-da: Test DA (da)\n  - uniqueness: Where things stand now.\n  - link: How it starts."
)
"""What `test-topic`, a POLICY topic, offers: its one POLICY argument, with its family's needs."""

LD_ARGUMENTS: Final = (
    "- test-framework: Test framework (framework)\n"
    "  - framework-good: Why to use it.\n"
    "  - answers: Why not.\n"
    "- test-ld-da: Test LD DA (da)\n"
    "  - uniqueness: Where things stand now.\n"
    "  - link: How it starts."
)

EVERY_ARGUMENT: Final = (
    "- test-da: Test DA (da)\n"
    "  - uniqueness: Where things stand now.\n"
    "  - link: How it starts.\n" + LD_ARGUMENTS
)
"""What a topic with no preset offers: every argument, in the taxonomy's order."""

GOOD: Final[dict[str, Any]] = {
    "queries": ["clinic closures care costs", "rural hospital closing prices"],
    "argument": "test-da",
    "need": "link",
}


@pytest.fixture(scope="module")
def prompts() -> PromptRegistry:
    return PromptRegistry.load(REPOSITORY / "prompts")


def reader(prompts: PromptRegistry, *answers: Any) -> tuple[ClaimReader, ScriptedModelRouter]:
    router = ScriptedModelRouter(answers)
    return ClaimReader(TAXONOMY, guard=StructuredOutputGuard(router, prompts)), router


def read(claims: ClaimReader, sentence: str = SENTENCE, topic: str = "test-topic") -> ClaimReading:
    return asyncio.run(claims.read(sentence, topic_id=topic))


# ------------------------------------------------------------------------------------------------
# A reading the model gives
# ------------------------------------------------------------------------------------------------


def test_the_committed_fixture_reads_the_sentence_into_its_queries_argument_and_need(
    prompts: PromptRegistry,
) -> None:
    """The fixture is keyed on every variable sent, so a prompt told anything else finds no answer and the
    reading would fall open. It answers the need by its alias, `l`, which the reading gives by its id."""
    claims = ClaimReader(TAXONOMY, guard=StructuredOutputGuard(FakeModelRouter(MODEL_OUTPUTS), prompts))

    reading = read(claims)

    assert reading.queries == (
        "rural clinic closures cost of care",
        "hospital closings patients pay more",
        "rural health care prices after closures",
    )
    assert (reading.argument, reading.need, reading.warning, reading.fell_open) == (
        "test-da",
        "link",
        None,
        False,
    )
    assert reading.sentence == SENTENCE
    assert reading.model is not None
    assert (reading.model.prompt_id, reading.model.prompt_version) == (CLAIM_PROMPT_ID, CLAIM_PROMPT_VERSION)
    assert reading.model.route.task_class is TaskClass.HIGH_VOLUME
    assert reading.model.route.provider is ModelProvider.FAKE


def test_the_prompt_is_sent_the_sentence_the_topics_words_and_only_the_arguments_of_its_event(
    prompts: PromptRegistry,
) -> None:
    claims, router = reader(prompts, GOOD)

    read(claims, "  Rural clinic closures\n raise   the cost of care ")

    (call,) = router.calls
    assert (call.prompt.prompt_id, call.prompt.prompt_version, call.task_class) == (
        CLAIM_PROMPT_ID,
        CLAIM_PROMPT_VERSION,
        TaskClass.HIGH_VOLUME,
    )
    assert call.prompt.variables == {
        "sentence": SENTENCE,
        "topic": "preset subject",
        "arguments": POLICY_ARGUMENTS,
        "min_queries": 2,
        "max_queries": 4,
    }


def test_an_ld_topic_offers_its_ld_arguments_and_a_topic_with_no_preset_offers_every_argument(
    prompts: PromptRegistry,
) -> None:
    claims, router = reader(prompts, {**GOOD, "argument": "test-ld-da"}, GOOD)

    ld = read(claims, topic="test-ld-topic")
    feed_only = read(claims, topic="a-topic-only-a-feed-file-names")

    assert [call.prompt.variables["arguments"] for call in router.calls] == [LD_ARGUMENTS, EVERY_ARGUMENT]
    assert [call.prompt.variables["topic"] for call in router.calls] == [
        "ld subject",
        "a-topic-only-a-feed-file-names",
    ]
    assert (ld.argument, feed_only.argument) == ("test-ld-da", "test-da")


def test_an_argument_and_need_named_by_alias_are_given_by_their_ids(prompts: PromptRegistry) -> None:
    claims, _ = reader(prompts, {**GOOD, "argument": "TDA", "need": "uq"})

    reading = read(claims)

    assert (reading.argument, reading.need) == ("test-da", "uniqueness")


def test_a_sentence_no_listed_argument_fits_is_read_with_no_argument_and_no_need(
    prompts: PromptRegistry,
) -> None:
    claims, _ = reader(prompts, {"queries": GOOD["queries"], "argument": None, "need": None})

    reading = read(claims)

    assert reading.queries == ("clinic closures care costs", "rural hospital closing prices")
    assert (reading.argument, reading.need, reading.warning) == (None, None, None)


def test_four_queries_are_read_and_each_is_trimmed_to_one_spaced_line(prompts: PromptRegistry) -> None:
    claims, _ = reader(prompts, {"queries": ["  one   two ", "three four", "five six", "seven eight"]})

    assert read(claims).queries == ("one two", "three four", "five six", "seven eight")


def test_a_repaired_answer_is_read(prompts: PromptRegistry) -> None:
    claims, router = reader(prompts, {**GOOD, "queries": ["only one"]}, GOOD)

    reading = read(claims)

    assert [call.prompt.prompt_id for call in router.calls] == [CLAIM_PROMPT_ID, "model.repair"]
    assert reading.queries == tuple(GOOD["queries"])
    assert reading.model is not None and reading.model.repair_attempted is True


# ------------------------------------------------------------------------------------------------
# Failing open to the sentence alone
# ------------------------------------------------------------------------------------------------

REFUSED: Final = (
    "the model's reading did not validate after one repair; "
    "searched the sentence alone (INVALID_MODEL_OUTPUT)"
)


@pytest.mark.parametrize(
    "answer",
    [
        pytest.param({**GOOD, "queries": ["only one"]}, id="one query"),
        pytest.param({**GOOD, "queries": []}, id="no query"),
        pytest.param({**GOOD, "queries": [f"query {n}" for n in range(5)]}, id="five queries"),
        pytest.param({**GOOD, "queries": ["clinic closures", "Clinic  closures"]}, id="a query repeated"),
        pytest.param({**GOOD, "queries": ["a b c d e f g h i j k l m", "clinic"]}, id="thirteen words"),
        pytest.param({**GOOD, "queries": ["clinic\nclosures", "clinic"]}, id="two lines"),
        pytest.param({**GOOD, "queries": ["https://example.org/clinics", "clinic"]}, id="a link"),
        pytest.param({**GOOD, "queries": ["x" * 121, "clinic"]}, id="over 120 characters"),
        pytest.param({**GOOD, "need": None}, id="an argument without a need"),
        pytest.param({**GOOD, "argument": None}, id="a need without an argument"),
        pytest.param(
            {**GOOD, "argument": "test-framework", "need": "answers"}, id="an argument of another event"
        ),
        pytest.param({**GOOD, "argument": "no-such-argument"}, id="an argument not listed"),
        pytest.param({**GOOD, "need": "framework-good"}, id="a need of another family"),
        pytest.param(
            {**GOOD, "evidence": "An invented sentence standing in for quoted text."}, id="evidence"
        ),
        pytest.param({"suggestions": ["clinic closures"]}, id="free text in another shape"),
    ],
)
def test_an_answer_that_fails_validation_twice_falls_open_to_the_sentence_alone(
    prompts: PromptRegistry, answer: dict[str, Any]
) -> None:
    """Each answer is given twice, to the call and to its one repair, so both are refused."""
    claims, router = reader(prompts, answer, answer)

    reading = read(claims)

    assert len(router.calls) == 2
    assert reading.queries == (SENTENCE,)
    assert (reading.argument, reading.need, reading.model) == (None, None, None)
    assert (reading.fell_open, reading.warning) == (True, REFUSED)


@pytest.mark.parametrize(
    ("failure", "warning"),
    [
        pytest.param(
            ProviderUnavailable("bedrock", "unreachable"),
            "the model could not be asked; searched the sentence alone (PROVIDER_UNAVAILABLE)",
            id="unreachable",
        ),
        pytest.param(
            BudgetExceededError(
                limit_name="per-run", limit_usd=0.01, spent_usd=0.0, ceiling_usd=0.02, model_id="haiku"
            ),
            "the budget guard refused the reading; searched the sentence alone (BUDGET_EXCEEDED_ERROR)",
            id="over --max-cost",
        ),
        pytest.param(
            UnpricedModelError("model-without-a-price", "no price"),
            "the budget guard refused the reading; searched the sentence alone (UNPRICED_MODEL_ERROR)",
            id="unpriced",
        ),
    ],
)
def test_a_reading_the_model_cannot_give_falls_open_to_the_sentence_alone(
    prompts: PromptRegistry, failure: Exception, warning: str
) -> None:
    claims, router = reader(prompts, failure)

    reading = read(claims)

    assert len(router.calls) == 1
    assert (reading.queries, reading.argument, reading.need, reading.warning) == (
        (SENTENCE,),
        None,
        None,
        warning,
    )


def test_a_call_nobody_recorded_falls_open_to_the_sentence_alone(prompts: PromptRegistry) -> None:
    """The fake router has no fixture for this sentence: what a replayed find meets with no cassette."""
    claims = ClaimReader(TAXONOMY, guard=StructuredOutputGuard(FakeModelRouter(MODEL_OUTPUTS), prompts))

    reading = read(claims, "A sentence no fixture answers")

    assert reading.queries == ("A sentence no fixture answers",)
    assert (
        reading.warning == "the model could not be asked; searched the sentence alone (MISSING_FIXTURE_ERROR)"
    )


def test_a_reader_with_no_model_falls_open_and_says_so() -> None:
    reading = read(ClaimReader(TAXONOMY, guard=None))

    assert (reading.queries, reading.warning) == (
        (SENTENCE,),
        "search.claim is not configured; searched the sentence alone",
    )


def test_a_configuration_error_is_not_a_reading_that_fell_open(prompts: PromptRegistry) -> None:
    claims, _ = reader(prompts, ConfigurationError("the routing file names no high_volume route"))

    with pytest.raises(ConfigurationError):
        read(claims)


def test_a_reading_that_fell_open_logs_why_without_the_sentence(
    prompts: PromptRegistry, caplog: pytest.LogCaptureFixture
) -> None:
    claims, _ = reader(prompts, ProviderUnavailable("bedrock", "unreachable"))

    with caplog.at_level(logging.WARNING, logger="debate_core.application.claim_reading"):
        read(claims)

    (record,) = [record for record in caplog.records if record.name.endswith("claim_reading")]
    assert record.getMessage() == "claim reading fell open to the sentence alone"
    assert record.__dict__["error_code"] == "PROVIDER_UNAVAILABLE"
    assert "clinic" not in record.getMessage()


def test_a_blank_sentence_is_not_read() -> None:
    with pytest.raises(ValueError, match="given none"):
        read(ClaimReader(TAXONOMY, guard=None), " \n ")


# ------------------------------------------------------------------------------------------------
# The search asks the reading's queries
# ------------------------------------------------------------------------------------------------


def service_over(provider: FakeSearchProvider) -> FederatedSearchService:
    class Providers:
        providers = (provider,)
        not_configured: dict[str, str] = {}  # noqa: RUF012 - read only, as the port's

        def health(self) -> tuple[()]:
            return ()

    return FederatedSearchService(
        Providers(),
        InMemorySearchRepository(),
        clock=FixedClock(NOW),
        ids=SequentialIdGenerator("FND"),
        topics=SearchTopics(known=("test-topic",)),
    )


def test_a_search_given_queries_asks_each_of_them_in_place_of_its_query_and_stores_its_query() -> None:
    provider = FakeSearchProvider("openalex")
    request = SearchRequest(query=SENTENCE, queries=tuple(GOOD["queries"]), topic_id="test-topic")

    outcome = asyncio.run(service_over(provider).search(request))

    assert [query.query for query in provider.queries] == list(GOOD["queries"])
    assert outcome.search.query == SENTENCE
    assert outcome.search.expansion is None


def test_a_search_given_no_queries_asks_its_query_and_serializes_as_before() -> None:
    provider = FakeSearchProvider("openalex")
    request = SearchRequest(query=SENTENCE)

    asyncio.run(service_over(provider).search(request))

    assert [query.query for query in provider.queries] == [SENTENCE]
    assert "queries" not in request.model_dump(mode="json")
    assert SearchRequest(query=SENTENCE, queries=("a", "b")).model_dump(mode="json")["queries"] == ["a", "b"]


def test_a_search_is_given_its_own_queries_or_an_expansion_never_both() -> None:
    with pytest.raises(ValidationError, match="not both"):
        SearchRequest(
            query=SENTENCE,
            queries=("clinic closures",),
            expansion=ExpansionRequest(argument="test-da", need="link"),
        )
