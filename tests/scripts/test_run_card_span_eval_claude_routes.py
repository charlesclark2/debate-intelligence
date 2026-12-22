"""The card span eval runner records on the Claude candidate routes (v1-e05-t23, ac5), and on dev's routes.

Dev's routing file sends card.select to Sonnet 5.5 on the Claude API on a route of its own, and every
class to Bedrock's 4.x models (v1-e09-t12, the PM's rule of 2026-12-12).

`scripts/run_card_span_eval.py --routing-file config/candidate_routing.claude-5-5.yaml` is how
v1-e09-t12 records Sonnet 5.5. The recording router it builds is checked here with each provider's
factory replaced by a spy, so nothing is built that could call a model, and no key is needed.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path
from typing import Any

import pytest

from debate_core.application import settings as settings_module
from debate_core.application.ports.model_router import ModelRouter
from debate_core.domain.model_contracts import Effort, ModelProvider, TaskClass
from debate_core.integrations import bedrock, claude_platform
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.routing_policy import RoutingPolicy
from debate_core.testing.fakes.model_router import ScriptedModelRouter

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPT = REPO_ROOT / "scripts" / "run_card_span_eval.py"
CANDIDATE = REPO_ROOT / "config" / "candidate_routing.claude-5-5.yaml"
SONNET_5_6_CANDIDATE = REPO_ROOT / "config" / "candidate_routing.claude-5-6.yaml"


def _load() -> Any:
    spec = importlib.util.spec_from_file_location("run_card_span_eval_under_test", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


runner = _load()


class Spies:
    """Every router a provider's factory was asked for: the provider, the policy and the profile."""

    def __init__(self) -> None:
        self.built: list[tuple[ModelProvider, RoutingPolicy]] = []

    def bedrock_factory(self, registry: PromptRegistry) -> Any:
        del registry

        def build(policy: RoutingPolicy, *, aws_profile: str | None) -> ModelRouter:
            del aws_profile
            self.built.append((ModelProvider.BEDROCK, policy))
            return ScriptedModelRouter()

        return build

    def claude_router(
        self, policy: RoutingPolicy, *, provider: ModelProvider, **bound: object
    ) -> ModelRouter:
        del bound
        self.built.append((provider, policy))
        return ScriptedModelRouter()


@pytest.fixture
def spies(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> Spies:
    spies = Spies()
    monkeypatch.setattr(bedrock, "bedrock_router_factory", spies.bedrock_factory)
    monkeypatch.setattr(claude_platform, "claude_model_router", spies.claude_router)
    monkeypatch.setenv("DEBATE_STORAGE__DATA_DIR", str(tmp_path / "data"))
    # CI sets CI=true, under which record mode is refused before any router is built; the runner
    # records on a developer machine, so these tests run as one.
    monkeypatch.delenv("CI", raising=False)
    # The main checkout's .env holds the real API key; this test reads no .env at all.
    monkeypatch.setattr(settings_module, "_default_dotenv_path", lambda: None)
    return spies


def _recording_router(*options: str, cassettes: Path) -> ModelRouter:
    arguments = runner._arguments(
        [
            "--model-mode",
            "record",
            "--max-cost",
            "3",
            "--environment",
            "dev",
            "--route",
            "complex_reasoning",
            *options,
        ]
    )
    registry = PromptRegistry.load(REPO_ROOT / "prompts")
    return runner._recording_router(arguments, registry, cassettes)


def test_the_routing_file_option_records_card_cutting_on_sonnet_5_5_through_the_claude_api(
    spies: Spies, tmp_path: Path
) -> None:
    _recording_router("--routing-file", str(CANDIDATE), cassettes=tmp_path / "cassettes")

    providers = {provider for provider, _ in spies.built}
    assert providers == {ModelProvider.ANTHROPIC_API, ModelProvider.BEDROCK}
    (policy,) = {id(policy): policy for _, policy in spies.built}.values()
    assert policy.route_for(TaskClass.COMPLEX_REASONING).provider is ModelProvider.ANTHROPIC_API
    assert policy.route_for(TaskClass.COMPLEX_REASONING).model_id == "claude-sonnet-5-5"
    assert policy.route_for(TaskClass.HIGH_VOLUME).provider is ModelProvider.ANTHROPIC_API
    assert policy.route_for(TaskClass.HIGH_VOLUME).model_id == "claude-haiku-5-5"


def test_without_the_option_the_runner_records_on_devs_routes_card_selection_on_the_claude_api(
    spies: Spies, tmp_path: Path
) -> None:
    assert runner._arguments([]).routing_file == REPO_ROOT / "config" / "model_routing.dev.yaml"

    _recording_router(cassettes=tmp_path / "cassettes")

    built = dict(spies.built)
    assert set(built) == {ModelProvider.BEDROCK, ModelProvider.ANTHROPIC_API}
    assert built[ModelProvider.BEDROCK].route_for(TaskClass.COMPLEX_REASONING).model_id == (
        "anthropic.claude-sonnet-4-6"
    )
    assert built[ModelProvider.BEDROCK].prompt_routes == {}
    assert built[ModelProvider.ANTHROPIC_API].route_for(TaskClass.COMPLEX_REASONING).model_id == (
        "claude-sonnet-5-5"
    )


def test_the_sonnet_5_6_file_records_card_select_on_it_and_markup_on_sonnet_4_6(
    spies: Spies, tmp_path: Path
) -> None:
    """The router v1-e09-t36's recordings are made with: only card.select's model differs from dev's."""
    _recording_router("--routing-file", str(SONNET_5_6_CANDIDATE), cassettes=tmp_path / "cassettes")

    built = dict(spies.built)
    assert set(built) == {ModelProvider.BEDROCK, ModelProvider.ANTHROPIC_API}
    select = built[ModelProvider.ANTHROPIC_API].route_for(TaskClass.COMPLEX_REASONING)
    assert (select.model_id, select.effort) == ("claude-sonnet-5-6", Effort.HIGH)
    markup = built[ModelProvider.BEDROCK].route_for(TaskClass.COMPLEX_REASONING)
    assert (markup.model_id, markup.effort) == ("anthropic.claude-sonnet-4-6", None)
