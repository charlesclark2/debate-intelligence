"""A routing file may give one prompt its own route: `prompt_routes` (v1-e09-t12; the PM, 2026-12-12).

The hybrid the coach asked for cuts with `card.select` on Sonnet 5.5 (anthropic_api) and `card.markup` on
Sonnet 4.6 (Bedrock), both declaring `complex_reasoning`. A prompt route is read only where a call's route is
resolved: the router a call is sent to, and the budget guard's pricer. Every real router still resolves by
task class alone, over a policy in which the prompt's route answers. A `model.repair` call goes on the route
of the call it repairs (v1-e09-t16): card.select's repair on Sonnet 5.5, card.markup's on Sonnet 4.6.

The "real routers" are scripted fakes, each reporting a model id of its own so a test can tell which one
answered. Nothing here reaches a model, AWS or the Claude API.
"""

from __future__ import annotations

import asyncio
import json
import os
from collections.abc import Coroutine, Iterator
from pathlib import Path
from typing import Any

import pytest

from debate_core.application.budget import UnpricedModelError
from debate_core.application.errors import OutputProblem
from debate_core.application.ports.model_router import ModelRouter, RoutingConfigError
from debate_core.application.settings import ConfigurationError, Settings, load_settings
from debate_core.application.structured_output import repair_prompt
from debate_core.domain.model_contracts import Effort, ModelPrompt, ModelProvider, RenderedPrompt, TaskClass
from debate_core.integrations.models import RoutingPolicy, build_model_router
from debate_core.testing.contracts.model_router import ContractPassage
from debate_core.testing.fakes.model_router import ScriptedModelRouter

ANSWER = {"paragraph_id": 1, "start_offset": 0, "end_offset": 9}
LIVE = {"DEBATE_MODEL_MODE": "live"}
SELECT = ModelPrompt(prompt_id="card.select", prompt_version="1.1.0", variables={"tag": "Warming kills"})
MARKUP = ModelPrompt(prompt_id="card.markup", prompt_version="1.1.0", variables={"tag": "Warming kills"})
REPAIR = ModelPrompt(prompt_id="model.repair", prompt_version="1.0.0", variables={"problems": "none"})
PROBLEM = OutputProblem(loc=("passages",), type="missing", msg="Field required")


def repair_of(prompt: ModelPrompt) -> ModelPrompt:
    """The guard's own `model.repair` call for an invalid answer to `prompt` (v1-e09-t16)."""
    return repair_prompt(prompt, RenderedPrompt(user="the request"), ContractPassage, [PROBLEM])


SELECT_REPAIR = repair_of(SELECT)
MARKUP_REPAIR = repair_of(MARKUP)

DEFAULT_ROUTES = """
version: 1
routes:
  complex_reasoning:
    provider: bedrock
    model_id: provider-model-a
    region: us-east-1
    max_tokens: 4096
    timeout_seconds: 60
  high_volume:
    provider: bedrock
    model_id: provider-model-b
    region: us-east-1
    max_tokens: 1024
    timeout_seconds: 60
  embeddings:
    provider: bedrock
    model_id: provider-embedder
    region: us-east-1
    timeout_seconds: 30
"""

HYBRID = (
    DEFAULT_ROUTES
    + """prompt_routes:
  card.select:
    provider: anthropic_api
    model_id: claude-model-s
    max_tokens: 2048
    timeout_seconds: 90
    effort: medium
"""
)

CLAUDE_ROUTE = (
    "    provider: anthropic_api\n    model_id: claude-model-s\n    max_tokens: 10\n    timeout_seconds: 9\n"
)

PRICES = """
version: 1
models:
  provider-model-a:
    input_usd_per_1k_tokens: 0.003
    output_usd_per_1k_tokens: 0.015
    as_of: 2026-12-12
    source: https://example.test/pricing
"""


def run[T](coroutine: Coroutine[Any, Any, T]) -> T:
    return asyncio.run(coroutine)


@pytest.fixture(autouse=True)
def no_inherited_settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """No DEBATE_* variable from the shell running the suite reaches these settings."""
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name, raising=False)
    yield


def policy_of(text: str, tmp_path: Path) -> RoutingPolicy:
    path = tmp_path / "routing.yaml"
    path.write_text(text, encoding="utf-8")
    return RoutingPolicy.load(path)


class ProviderSpy:
    """A `RealRouterFactory` for one provider: a new scripted router for each policy it is built for."""

    def __init__(self, model_id: str) -> None:
        self.model_id = model_id
        self.built: list[tuple[RoutingPolicy, ScriptedModelRouter]] = []

    def __call__(self, policy: RoutingPolicy, *, aws_profile: str | None) -> ModelRouter:
        router = ScriptedModelRouter([ANSWER, ANSWER, ANSWER], model_id=self.model_id)
        self.built.append((policy, router))
        return router

    def prompts_answered(self) -> list[list[str]]:
        """For each router built, the prompts it answered, in order."""
        return [[call.prompt.prompt_id for call in router.calls] for _, router in self.built]


def spies() -> dict[ModelProvider, ProviderSpy]:
    return {
        ModelProvider.BEDROCK: ProviderSpy("provider-model-a"),
        ModelProvider.ANTHROPIC_API: ProviderSpy("claude-model-s"),
    }


def settings_for(
    tmp_path: Path, routing: str = HYBRID, *, prices: str | None = None, **models: object
) -> Settings:
    directory = tmp_path / "config"
    directory.mkdir(exist_ok=True)
    (directory / "model_routing.test.yaml").write_text(routing, encoding="utf-8")
    if prices is not None:
        (directory / "model_pricing.yaml").write_text(prices, encoding="utf-8")
    return load_settings(
        environment="test",
        overrides={
            "models": {
                "provider": "bedrock",
                "routing_file": str(directory / "model_routing.test.yaml"),
                "budget_usd_daily": None,
            }
            | models,
            "storage": {"data_dir": str(tmp_path / "data")},
        },
        env_file=tmp_path / "no.env",
    )


def usage_models(tmp_path: Path) -> list[tuple[str, str]]:
    return [
        (record["prompt_id"], record["model_id"])
        for path in sorted((tmp_path / "data" / "usage").glob("*.jsonl"))
        for record in map(json.loads, path.read_text(encoding="utf-8").splitlines())
    ]


# ---------------------------------------------------------------------------------------------
# The routing file
# ---------------------------------------------------------------------------------------------


def test_a_file_with_no_prompt_routes_loads_as_before(tmp_path: Path) -> None:
    policy = policy_of(DEFAULT_ROUTES, tmp_path)

    assert policy.prompt_routes == {}
    assert policy.for_prompt("card.select") == policy


def test_a_prompt_route_answers_every_generative_class_for_that_prompt_alone(tmp_path: Path) -> None:
    policy = policy_of(HYBRID, tmp_path)

    selecting = policy.for_prompt("card.select")
    assert selecting.prompt_routes == {}
    assert selecting.routed_task_classes == {TaskClass.COMPLEX_REASONING, TaskClass.HIGH_VOLUME}
    route = selecting.resolve(TaskClass.COMPLEX_REASONING)
    assert (route.provider, route.model_id, route.max_tokens, route.effort, route.timeout_seconds) == (
        ModelProvider.ANTHROPIC_API,
        "claude-model-s",
        2048,
        Effort.MEDIUM,
        90,
    )
    assert selecting.providers == {ModelProvider.ANTHROPIC_API}

    marking = policy.for_prompt("card.markup")
    assert marking.prompt_routes == {}
    assert marking.routes == policy.routes
    assert marking.resolve(TaskClass.COMPLEX_REASONING).model_id == "provider-model-a"


def test_the_file_s_providers_include_a_prompt_route_s(tmp_path: Path) -> None:
    """So a composition root that builds one router per provider builds the prompt route's too."""
    assert policy_of(HYBRID, tmp_path).providers == {ModelProvider.BEDROCK, ModelProvider.ANTHROPIC_API}


@pytest.mark.parametrize(
    ("prompt_route", "field", "words"),
    [
        (
            "    provider: anthropic_api\n    model_id: claude-model-s\n    timeout_seconds: 90\n",
            "prompt_routes.card.select",
            "max_tokens is required",
        ),
        (
            "    provider: bedrock\n    model_id: provider-model-a\n    region: us-east-1\n"
            "    max_tokens: 10\n    timeout_seconds: 9\n    dimensions: 256\n",
            "prompt_routes.card.select",
            "only an embeddings route returns vectors",
        ),
        (
            "    provider: anthropic_api\n    model_id: claude-model-s\n    max_tokens: 10\n"
            "    timeout_seconds: 9\n    temperature: 0.2\n",
            "prompt_routes.card.select",
            "takes no temperature",
        ),
    ],
)
def test_a_prompt_route_is_checked_as_a_generative_route_and_named_by_its_key(
    tmp_path: Path, prompt_route: str, field: str, words: str
) -> None:
    with pytest.raises(RoutingConfigError, match=words) as raised:
        policy_of(DEFAULT_ROUTES + "prompt_routes:\n  card.select:\n" + prompt_route, tmp_path)

    assert field in str(raised.value)


@pytest.mark.parametrize("prompt_id", ["card", "Card.Select", "card select", ".select", "card..select"])
def test_a_prompt_route_s_key_must_look_like_a_prompt_id(tmp_path: Path, prompt_id: str) -> None:
    route = CLAUDE_ROUTE

    with pytest.raises(RoutingConfigError, match="is not a prompt id"):
        policy_of(f"{DEFAULT_ROUTES}prompt_routes:\n  '{prompt_id}':\n{route}", tmp_path)


def test_a_prompt_route_needs_a_generative_class_to_answer(tmp_path: Path) -> None:
    scoring_only = "version: 1\nroutes:\n" + DEFAULT_ROUTES[DEFAULT_ROUTES.index("  embeddings:") :]
    route = CLAUDE_ROUTE

    with pytest.raises(RoutingConfigError, match="routes no generative task class"):
        policy_of(f"{scoring_only}prompt_routes:\n  card.select:\n{route}", tmp_path)


# ---------------------------------------------------------------------------------------------
# The router a call is sent to
# ---------------------------------------------------------------------------------------------


def test_card_select_reaches_its_prompt_route_and_markup_and_repair_the_class_route(tmp_path: Path) -> None:
    factories = spies()
    router = build_model_router(settings_for(tmp_path), environ=LIVE, real_router=dict(factories))

    for prompt in (SELECT, MARKUP, REPAIR):
        run(router.generate_structured(TaskClass.COMPLEX_REASONING, prompt, ContractPassage))

    assert factories[ModelProvider.ANTHROPIC_API].prompts_answered() == [["card.select"]]
    assert factories[ModelProvider.BEDROCK].prompts_answered() == [["card.markup", "model.repair"]]
    assert usage_models(tmp_path) == [
        ("card.select", "claude-model-s"),
        ("card.markup", "provider-model-a"),
        ("model.repair", "provider-model-a"),
    ]


def test_the_prompt_route_s_router_resolves_the_class_to_the_prompt_route(tmp_path: Path) -> None:
    """The real Claude router resolves by task class alone, so its policy must route the class there."""
    factories = spies()
    build_model_router(settings_for(tmp_path), environ=LIVE, real_router=dict(factories))

    [(policy, _)] = factories[ModelProvider.ANTHROPIC_API].built
    assert policy.resolve(TaskClass.COMPLEX_REASONING).model_id == "claude-model-s"
    [(default, _)] = factories[ModelProvider.BEDROCK].built
    assert default.resolve(TaskClass.COMPLEX_REASONING).model_id == "provider-model-a"
    assert default.prompt_routes == {}


def test_embeddings_and_rerank_stay_on_the_class_routes(tmp_path: Path) -> None:
    factories = spies()
    bedrock = factories[ModelProvider.BEDROCK]

    def embedding_router(policy: RoutingPolicy, *, aws_profile: str | None) -> ModelRouter:
        router = ScriptedModelRouter([[[0.1, 0.2]]], model_id="provider-embedder")
        bedrock.built.append((policy, router))
        return router

    router = build_model_router(
        settings_for(tmp_path),
        environ=LIVE,
        real_router={
            ModelProvider.BEDROCK: embedding_router,
            ModelProvider.ANTHROPIC_API: factories[ModelProvider.ANTHROPIC_API],
        },
    )

    assert run(router.embed(["a text"])).vectors == ((0.1, 0.2),)
    assert usage_models(tmp_path) == [(None, "provider-embedder")]


def test_a_prompt_route_s_provider_with_no_router_passed_in_is_refused_before_any_is_built(
    tmp_path: Path,
) -> None:
    factories = spies()
    del factories[ModelProvider.ANTHROPIC_API]

    with pytest.raises(ConfigurationError, match="anthropic_api") as raised:
        build_model_router(settings_for(tmp_path), environ=LIVE, real_router=dict(factories))

    assert "card.select" in str(raised.value)
    assert factories[ModelProvider.BEDROCK].built == []


def test_a_file_with_no_prompt_routes_builds_one_router_per_provider_as_before(tmp_path: Path) -> None:
    factories = spies()
    build_model_router(settings_for(tmp_path, DEFAULT_ROUTES), environ=LIVE, real_router=dict(factories))

    assert [len(spy.built) for spy in factories.values()] == [1, 0]


# ---------------------------------------------------------------------------------------------
# The budget guard prices the route that answers
# ---------------------------------------------------------------------------------------------


def test_the_budget_guard_prices_a_prompt_s_own_route(tmp_path: Path) -> None:
    """claude-model-s has no price: with a limit set, card.select is refused before it is sent, while
    card.markup, on the priced class route, is answered."""
    factories = spies()
    router = build_model_router(
        settings_for(tmp_path, prices=PRICES, budget_usd_daily=5.0), environ=LIVE, real_router=dict(factories)
    )

    with pytest.raises(UnpricedModelError, match="claude-model-s"):
        run(router.generate_structured(TaskClass.COMPLEX_REASONING, SELECT, ContractPassage))
    run(router.generate_structured(TaskClass.COMPLEX_REASONING, MARKUP, ContractPassage))

    assert factories[ModelProvider.ANTHROPIC_API].prompts_answered() == [[]]
    assert factories[ModelProvider.BEDROCK].prompts_answered() == [["card.markup"]]


# ---------------------------------------------------------------------------------------------
# Recorded and replayed like any call
# ---------------------------------------------------------------------------------------------


def test_a_hybrid_recording_replays_with_no_router_and_keeps_each_answer_s_model(tmp_path: Path) -> None:
    cassettes = tmp_path / "cassettes"
    settings = settings_for(tmp_path)
    recorder = build_model_router(
        settings, mode="record", environ={}, real_router=dict(spies()), cassette_dir=cassettes
    )
    for prompt in (SELECT, MARKUP):
        run(recorder.generate_structured(TaskClass.COMPLEX_REASONING, prompt, ContractPassage))

    answered = {
        document["request"]["prompt"]["prompt_id"]: document["response"]["route"]["model_id"]
        for document in (json.loads(path.read_text(encoding="utf-8")) for path in cassettes.rglob("*.json"))
    }
    assert answered == {"card.select": "claude-model-s", "card.markup": "provider-model-a"}

    replayer = build_model_router(settings, mode="replay", environ={}, cassette_dir=cassettes)
    replayed = run(replayer.generate_structured(TaskClass.COMPLEX_REASONING, SELECT, ContractPassage))
    assert replayed.output == ContractPassage.model_validate(ANSWER)


# ---------------------------------------------------------------------------------------------
# A repair goes on the route of the call it repairs (v1-e09-t16)
# ---------------------------------------------------------------------------------------------


def test_a_repair_of_card_select_goes_on_card_select_s_route_and_a_markup_repair_on_the_class_route(
    tmp_path: Path,
) -> None:
    factories = spies()
    router = build_model_router(settings_for(tmp_path), environ=LIVE, real_router=dict(factories))

    for prompt in (SELECT_REPAIR, MARKUP_REPAIR):
        run(router.generate_structured(TaskClass.COMPLEX_REASONING, prompt, ContractPassage))

    assert factories[ModelProvider.ANTHROPIC_API].prompts_answered() == [["model.repair"]]
    assert factories[ModelProvider.BEDROCK].prompts_answered() == [["model.repair"]]
    assert usage_models(tmp_path) == [
        ("model.repair", "claude-model-s"),
        ("model.repair", "provider-model-a"),
    ]


def test_a_repair_of_a_prompt_with_no_route_of_its_own_takes_model_repair_s_route_when_the_file_has_one(
    tmp_path: Path,
) -> None:
    """card.select's repair still follows card.select; card.markup's, with no route of its own, takes
    model.repair's route; neither reaches the class route."""
    routing = HYBRID + (
        "  model.repair:\n    provider: anthropic_api\n    model_id: claude-model-r\n"
        "    max_tokens: 2048\n    timeout_seconds: 90\n"
    )
    factories = spies()
    router = build_model_router(settings_for(tmp_path, routing), environ=LIVE, real_router=dict(factories))

    for prompt in (SELECT_REPAIR, MARKUP_REPAIR):
        run(router.generate_structured(TaskClass.COMPLEX_REASONING, prompt, ContractPassage))

    claude = factories[ModelProvider.ANTHROPIC_API]
    answered = {
        policy.resolve(TaskClass.COMPLEX_REASONING).model_id: [
            call.prompt.prompt_id for call in scripted.calls
        ]
        for policy, scripted in claude.built
    }
    assert answered == {"claude-model-s": ["model.repair"], "claude-model-r": ["model.repair"]}
    assert factories[ModelProvider.BEDROCK].prompts_answered() == [[]]


def test_a_repair_that_does_not_say_what_it_repairs_stays_on_the_class_route(tmp_path: Path) -> None:
    factories = spies()
    router = build_model_router(settings_for(tmp_path), environ=LIVE, real_router=dict(factories))

    run(router.generate_structured(TaskClass.COMPLEX_REASONING, REPAIR, ContractPassage))

    assert factories[ModelProvider.ANTHROPIC_API].prompts_answered() == [[]]
    assert factories[ModelProvider.BEDROCK].prompts_answered() == [["model.repair"]]


def test_the_budget_guard_prices_a_card_select_repair_on_card_select_s_route(tmp_path: Path) -> None:
    """claude-model-s has no price: card.select's repair is refused before it is sent, as card.select is,
    while card.markup's repair, on the priced class route, is answered."""
    factories = spies()
    router = build_model_router(
        settings_for(tmp_path, prices=PRICES, budget_usd_daily=5.0), environ=LIVE, real_router=dict(factories)
    )

    with pytest.raises(UnpricedModelError, match="claude-model-s"):
        run(router.generate_structured(TaskClass.COMPLEX_REASONING, SELECT_REPAIR, ContractPassage))
    run(router.generate_structured(TaskClass.COMPLEX_REASONING, MARKUP_REPAIR, ContractPassage))

    assert factories[ModelProvider.ANTHROPIC_API].prompts_answered() == [[]]
    assert factories[ModelProvider.BEDROCK].prompts_answered() == [["model.repair"]]


def test_a_card_select_repair_is_recorded_as_card_select_s_route_s_answer(tmp_path: Path) -> None:
    cassettes = tmp_path / "cassettes"
    recorder = build_model_router(
        settings_for(tmp_path), mode="record", environ={}, real_router=dict(spies()), cassette_dir=cassettes
    )
    for prompt in (SELECT_REPAIR, MARKUP_REPAIR):
        run(recorder.generate_structured(TaskClass.COMPLEX_REASONING, prompt, ContractPassage))

    answered = sorted(
        (
            document["request"]["prompt"]["variables"]["failed_prompt"],
            document["response"]["route"]["model_id"],
        )
        for document in (json.loads(path.read_text(encoding="utf-8")) for path in cassettes.rglob("*.json"))
    )
    assert answered == [("card.markup@1.1.0", "provider-model-a"), ("card.select@1.1.0", "claude-model-s")]


# ---------------------------------------------------------------------------------------------
# A prompt that asks another's request once more goes on that prompt's route (v1-e09-t58)
# ---------------------------------------------------------------------------------------------

MARK_AGAIN = ModelPrompt(
    prompt_id="card.mark_again", prompt_version="1.0.0", variables={"first_system": "s", "first_user": "u"}
)
MARKUP_ROUTED = HYBRID.replace("  card.select:", "  card.markup:")


def test_the_second_question_and_its_repair_go_on_card_markup_s_route(tmp_path: Path) -> None:
    """The model that underlined every word is the one asked again, whatever the class's route is."""
    factories = spies()
    router = build_model_router(
        settings_for(tmp_path, MARKUP_ROUTED), environ=LIVE, real_router=dict(factories)
    )

    for prompt in (MARKUP, MARK_AGAIN, repair_of(MARK_AGAIN)):
        run(router.generate_structured(TaskClass.COMPLEX_REASONING, prompt, ContractPassage))

    assert {model_id for _, model_id in usage_models(tmp_path)} == {"claude-model-s"}


def test_the_question_for_one_passage_and_its_repair_go_on_card_select_s_route(tmp_path: Path) -> None:
    """v1-e09-t73: the model that chose the passages is the one asked again."""
    router = build_model_router(settings_for(tmp_path, HYBRID), environ=LIVE, real_router=dict(spies()))
    again = MARK_AGAIN.model_copy(update={"prompt_id": "card.select_again"})

    for prompt in (again, repair_of(again)):
        run(router.generate_structured(TaskClass.COMPLEX_REASONING, prompt, ContractPassage))

    assert {model_id for _, model_id in usage_models(tmp_path)} == {"claude-model-s"}


def test_the_second_question_is_on_the_class_route_when_card_markup_has_none(tmp_path: Path) -> None:
    factories = spies()
    router = build_model_router(settings_for(tmp_path), environ=LIVE, real_router=dict(factories))

    for prompt in (MARK_AGAIN, repair_of(MARK_AGAIN)):
        run(router.generate_structured(TaskClass.COMPLEX_REASONING, prompt, ContractPassage))

    assert {model_id for _, model_id in usage_models(tmp_path)} == {"provider-model-a"}


def test_the_budget_guard_prices_the_second_question_on_card_markup_s_route(tmp_path: Path) -> None:
    """claude-model-s has no price, so a call priced on the class route instead would be let through."""
    router = build_model_router(
        settings_for(tmp_path, MARKUP_ROUTED, prices=PRICES, budget_usd_daily=5.0),
        environ=LIVE,
        real_router=dict(spies()),
    )

    with pytest.raises(UnpricedModelError, match="claude-model-s"):
        run(router.generate_structured(TaskClass.COMPLEX_REASONING, MARK_AGAIN, ContractPassage))


def test_a_routing_file_cannot_send_the_second_question_to_another_model(tmp_path: Path) -> None:
    with pytest.raises(RoutingConfigError, match=r"asks card\.markup's request once more"):
        policy_of(DEFAULT_ROUTES + "prompt_routes:\n  card.mark_again:\n" + CLAUDE_ROUTE, tmp_path)
