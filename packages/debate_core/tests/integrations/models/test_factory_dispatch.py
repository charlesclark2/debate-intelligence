"""`build_model_router` sends each task class to its route's provider (v1-e05-t23, ac2).

One routing file may route its generative classes to Claude Platform on AWS or the first-party Claude
API while embeddings and rerank stay on Bedrock. A composition root passes one real-router factory per
provider; the factory builds only the routers the file names, and the usage log, the budget guard, the
pricing and record and replay wrap whichever answered, as they wrap Bedrock alone.

The "real routers" are scripted fakes from `debate_core.testing`, each reporting a model id of its own
so a test can tell which provider answered. Nothing here reaches a model, AWS or the Claude API.
"""

from __future__ import annotations

import asyncio
import json
import os
from collections.abc import Coroutine, Iterator
from pathlib import Path
from typing import Any

import pytest

from debate_core.application.budget import BudgetExceededError, UnpricedModelError
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.settings import ConfigurationError, Settings, load_settings
from debate_core.domain.model_contracts import ModelPrompt, ModelProvider, TaskClass
from debate_core.integrations.models import RoutingPolicy, build_model_router
from debate_core.integrations.models.provider_dispatch import ProviderDispatchRouter
from debate_core.testing.contracts.model_router import ContractPassage
from debate_core.testing.fakes.model_router import ScriptedModelResponse, ScriptedModelRouter

PROMPT = ModelPrompt(
    prompt_id="example.select-passage", prompt_version="1.0.0", variables={"tag": "Warming kills"}
)
ANSWER = {"paragraph_id": 1, "start_offset": 0, "end_offset": 9}
LIVE = {"DEBATE_MODEL_MODE": "live"}

ROUTING = """
version: 1
routes:
  complex_reasoning:
    provider: claude_platform_aws
    model_id: claude-model-a
    region: us-west-2
    max_tokens: 4096
    timeout_seconds: 60
  high_volume:
    provider: anthropic_api
    model_id: claude-model-b
    max_tokens: 1024
    timeout_seconds: 60
  deep_audit:
    provider: bedrock
    model_id: provider-model-c
    region: us-east-1
    max_tokens: 4096
    timeout_seconds: 60
  embeddings:
    provider: bedrock
    model_id: provider-embedder
    region: us-east-1
    timeout_seconds: 30
"""

PRICES = """
version: 1
models:
  claude-model-a:
    input_usd_per_1k_tokens: 0.002
    output_usd_per_1k_tokens: 0.01
    as_of: 2026-12-11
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


class ProviderSpy:
    """A `RealRouterFactory` for one provider: records each policy and profile, builds a scripted router."""

    def __init__(self, model_id: str, *answers: ScriptedModelResponse) -> None:
        self.policies: list[RoutingPolicy] = []
        self.profiles: list[str | None] = []
        self.router = ScriptedModelRouter(answers, model_id=model_id)

    def __call__(self, policy: RoutingPolicy, *, aws_profile: str | None) -> ModelRouter:
        self.policies.append(policy)
        self.profiles.append(aws_profile)
        return self.router


def settings_for(
    tmp_path: Path, routing: str = ROUTING, *, prices: str | None = None, **models: object
) -> Settings:
    """The test profile reading `routing` and `prices` beside it; no budget unless `models` sets one."""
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


def usage_records(tmp_path: Path) -> list[dict[str, Any]]:
    """Every usage record the run wrote, in order."""
    return [
        json.loads(line)
        for path in sorted((tmp_path / "data" / "usage").glob("*.jsonl"))
        for line in path.read_text(encoding="utf-8").splitlines()
    ]


def spies() -> dict[ModelProvider, ProviderSpy]:
    return {
        ModelProvider.BEDROCK: ProviderSpy("provider-model-c", ANSWER),
        ModelProvider.CLAUDE_PLATFORM_AWS: ProviderSpy("claude-model-a", ANSWER),
        ModelProvider.ANTHROPIC_API: ProviderSpy("claude-model-b", ANSWER),
    }


# ---------------------------------------------------------------------------------------------
# Dispatch
# ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("task_class", "provider"),
    [
        (TaskClass.COMPLEX_REASONING, ModelProvider.CLAUDE_PLATFORM_AWS),
        (TaskClass.HIGH_VOLUME, ModelProvider.ANTHROPIC_API),
        (TaskClass.DEEP_AUDIT, ModelProvider.BEDROCK),
    ],
)
def test_each_task_class_reaches_its_routes_provider(
    tmp_path: Path, task_class: TaskClass, provider: ModelProvider
) -> None:
    factories = spies()
    router = build_model_router(settings_for(tmp_path), environ=LIVE, real_router=dict(factories))

    run(router.generate_structured(task_class, PROMPT, ContractPassage))

    assert {name: len(spy.router.calls) for name, spy in factories.items()} == {
        name: int(name is provider) for name in factories
    }


def test_embeddings_still_reach_bedrock(tmp_path: Path) -> None:
    factories = spies()
    factories[ModelProvider.BEDROCK].router = ScriptedModelRouter([[[0.1, 0.2]]], model_id="provider-model-c")
    router = build_model_router(settings_for(tmp_path), environ=LIVE, real_router=dict(factories))

    response = run(router.embed(["a text"]))

    assert response.vectors == ((0.1, 0.2),)
    assert [record["model_id"] for record in usage_records(tmp_path)] == ["provider-model-c"]


def test_every_provider_router_is_built_from_the_one_policy_and_profile(tmp_path: Path) -> None:
    factories = spies()
    settings = settings_for(tmp_path, aws_profile="debate-dev-bedrock")

    build_model_router(settings, environ=LIVE, real_router=dict(factories))

    policies = [spy.policies for spy in factories.values()]
    assert all(len(built) == 1 for built in policies)
    assert len({id(built[0]) for built in policies}) == 1
    assert [spy.profiles for spy in factories.values()] == [["debate-dev-bedrock"]] * 3


def test_only_the_providers_the_file_routes_to_are_built(tmp_path: Path) -> None:
    """A Bedrock-only file never builds a Claude router, so it never needs the Claude SDK."""
    bedrock_only = "version: 1\nroutes:\n" + ROUTING[ROUTING.index("  deep_audit:") :]
    factories = spies()

    build_model_router(settings_for(tmp_path, bedrock_only), environ=LIVE, real_router=dict(factories))

    assert [len(spy.policies) for spy in factories.values()] == [1, 0, 0]


def test_a_provider_the_file_routes_to_with_no_router_passed_in_is_refused_before_any_is_built(
    tmp_path: Path,
) -> None:
    factories = spies()
    del factories[ModelProvider.ANTHROPIC_API]

    with pytest.raises(ConfigurationError, match="anthropic_api") as raised:
        build_model_router(settings_for(tmp_path), environ=LIVE, real_router=dict(factories))

    assert "high_volume" in str(raised.value)
    assert raised.value.field == "models.routing_file"
    assert [len(spy.policies) for spy in factories.values()] == [0, 0]


def test_a_single_factory_is_the_bedrock_router(tmp_path: Path) -> None:
    """Every composition root that passed one factory before this task passed Bedrock's."""
    with pytest.raises(ConfigurationError, match="claude_platform_aws"):
        build_model_router(settings_for(tmp_path), environ=LIVE, real_router=spies()[ModelProvider.BEDROCK])


def test_the_dispatcher_refuses_a_policy_provider_it_holds_no_router_for() -> None:
    policy = RoutingPolicy.model_validate(
        {
            "routes": {
                "high_volume": {
                    "provider": "anthropic_api",
                    "model_id": "claude-m",
                    "max_tokens": 10,
                    "timeout_seconds": 5,
                }
            }
        }
    )

    with pytest.raises(ValueError, match="anthropic_api"):
        ProviderDispatchRouter(policy, {ModelProvider.BEDROCK: ScriptedModelRouter()})


# ---------------------------------------------------------------------------------------------
# The wrappers wrap every provider's calls alike
# ---------------------------------------------------------------------------------------------


def test_claude_calls_are_logged_and_priced_by_their_model_like_bedrock_calls(tmp_path: Path) -> None:
    """The scripted routers report zero tokens: a priced model costs $0.00, an unpriced one null."""
    router = build_model_router(
        settings_for(tmp_path, prices=PRICES), environ=LIVE, real_router=dict(spies())
    )

    run(router.generate_structured(TaskClass.COMPLEX_REASONING, PROMPT, ContractPassage))
    run(router.generate_structured(TaskClass.HIGH_VOLUME, PROMPT, ContractPassage))

    assert [
        (record["model_id"], record["prompt_id"], record["estimated_cost_usd"])
        for record in usage_records(tmp_path)
    ] == [
        ("claude-model-a", "example.select-passage", 0.0),
        ("claude-model-b", "example.select-passage", None),
    ]


def test_an_unpriced_claude_model_is_refused_by_the_budget_guard_before_it_is_called(tmp_path: Path) -> None:
    """Fail closed, as for Bedrock: with a limit set, a model with no price is not a free one."""
    factories = spies()
    router = build_model_router(
        settings_for(tmp_path, prices=PRICES, budget_usd_daily=5.0), environ=LIVE, real_router=dict(factories)
    )

    with pytest.raises(UnpricedModelError, match="claude-model-b"):
        run(router.generate_structured(TaskClass.HIGH_VOLUME, PROMPT, ContractPassage))

    assert factories[ModelProvider.ANTHROPIC_API].router.calls == []


def test_the_budget_guard_holds_a_claude_call_to_the_run_limit(tmp_path: Path) -> None:
    """claude-model-a's ceiling is 4,096 output tokens at $0.01/1K, about $0.04: over a $0.01 run limit."""
    factories = spies()
    router = build_model_router(
        settings_for(tmp_path, prices=PRICES, budget_usd_per_run=0.01),
        environ=LIVE,
        real_router=dict(factories),
    )

    with pytest.raises(BudgetExceededError):
        run(router.generate_structured(TaskClass.COMPLEX_REASONING, PROMPT, ContractPassage))

    assert factories[ModelProvider.CLAUDE_PLATFORM_AWS].router.calls == []


def test_a_claude_call_recorded_replays_with_no_router(tmp_path: Path) -> None:
    cassettes = tmp_path / "cassettes"
    settings = settings_for(tmp_path)
    recorder = build_model_router(
        settings, mode="record", environ={}, real_router=dict(spies()), cassette_dir=cassettes
    )
    recorded = run(recorder.generate_structured(TaskClass.COMPLEX_REASONING, PROMPT, ContractPassage))

    replayer = build_model_router(settings, mode="replay", environ={}, cassette_dir=cassettes)
    replayed = run(replayer.generate_structured(TaskClass.COMPLEX_REASONING, PROMPT, ContractPassage))

    assert replayed.output == recorded.output
    assert replayed.route.provider is ModelProvider.FAKE


@pytest.mark.parametrize("value", ["claude_platform_aws", "anthropic_api"])
def test_the_provider_setting_refuses_a_claude_provider_and_says_where_it_goes(
    tmp_path: Path, value: str
) -> None:
    """`models.provider` says fake or real; which real provider answers a class is its route's."""
    with pytest.raises(ConfigurationError, match=r"models\.provider") as raised:
        settings_for(tmp_path, provider=value)

    assert "provider: " + value in str(raised.value)
