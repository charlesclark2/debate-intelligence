"""A prompt leaves its class's route in prod only when the manifest records it (v1-e09-t16, v1-e09-t30).

The PM's ruling (2026-12-14, Q1) let `model.repair` go on the route of the call it repairs on one
condition: prod's resolved route stays exactly as it was for every prompt, its repair included. The
ruling of 2026-12-21 (v1-e09-t30, Q5) revisits it: a prompt and its repair may leave the class's route
when `config/promoted.yaml` records a route of its own for that prompt, which a promotion's golden report
measured. Every other call stays on its class's route.

"Where it belongs" is worked out here from the manifest's record, never from the rule under test. It is
compared with what the real router stack sends a call to, and what the budget guard prices it at, over
the routing file the prod profile loads. Prod's file gives no prompt a route of its own today, so every
call the repository ships is held to its class's; an invented file, prod's with a card.select route
added, shows the rest: recorded, that prompt and its repair move and nothing else does; unrecorded,
their moving is a failure.
"""

from __future__ import annotations

import asyncio
import os
import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
import yaml

from debate_core.application.errors import OutputProblem
from debate_core.application.settings import Settings, load_settings
from debate_core.application.structured_output import repair_prompt, repaired_prompt_id
from debate_core.domain.model_contracts import (
    ModelPrompt,
    ModelProvider,
    RenderedPrompt,
    ResolvedRoute,
    TaskClass,
)
from debate_core.integrations.models import RoutingPolicy, build_model_router
from debate_core.integrations.models.promotion_manifest import PROMOTION_MANIFEST_PATH, PromotionManifest
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.usage import ModelPricing
from debate_core.integrations.models.usage_router import RoutePricing
from debate_core.testing.contracts.model_router import ContractPassage
from debate_core.testing.fakes.model_router import ScriptedModelRouter

REPOSITORY_ROOT = Path(__file__).resolve().parents[5]
ANSWER = {"paragraph_id": 1, "start_offset": 0, "end_offset": 9}
PROBLEM = OutputProblem(loc=("passages",), type="missing", msg="Field required")
OWN_ROUTE: dict[str, Any] = {
    "provider": "anthropic_api",
    "model_id": "claude-sonnet-5-5",
    "max_tokens": 16384,
    "timeout_seconds": 600,
    "effort": "high",
}
"""An invented prod route for card.select; the model is one the pricing file has a price for."""


@pytest.fixture(autouse=True)
def no_inherited_settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """No DEBATE_* variable from the shell running the suite reaches prod's settings."""
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name, raising=False)
    yield


def prod_settings(tmp_path: Path, routing_file: Path | None = None) -> Settings:
    """The prod profile as it ships, with its data directory under `tmp_path` and no budget, so the
    scripted routers' invented model ids need no price (the pricer is checked on its own below). With
    `routing_file`, prod's settings over that file."""
    models: dict[str, Any] = {"budget_usd_daily": None, "budget_usd_monthly": None}
    if routing_file is not None:
        models["routing_file"] = str(routing_file)
    return load_settings(
        environment="prod",
        overrides={
            "models": models,
            "storage": {"data_dir": str(tmp_path / "data")},
        },
        env_file=tmp_path / "no.env",
    )


def every_call() -> list[tuple[TaskClass, ModelPrompt]]:
    """Each prompt file in the repository as a call, and the guard's own repair of that call."""
    registry = PromptRegistry.load(REPOSITORY_ROOT / "prompts")
    calls: list[tuple[TaskClass, ModelPrompt]] = []
    for registered in registry.prompts:
        spec = registered.spec
        call = ModelPrompt(prompt_id=spec.prompt_id, prompt_version=spec.version, variables={"need": "x"})
        repair = repair_prompt(call, RenderedPrompt(user="the request"), ContractPassage, [PROBLEM])
        calls += [(spec.task_class, call), (spec.task_class, repair)]
    return calls


CALLS = every_call()


def call_name(call: tuple[TaskClass, ModelPrompt]) -> str:
    task_class, prompt = call
    repaired = prompt.variables.get("failed_prompt")
    return f"{task_class.value}:{prompt.prompt_id}" + (f"(of {repaired})" if repaired else "")


def recorded_prompts() -> frozenset[str]:
    """The prompts the committed manifest records a route of their own for."""
    manifest = PromotionManifest.read(REPOSITORY_ROOT / PROMOTION_MANIFEST_PATH)
    return frozenset(manifest.prompt_routes)


ASKS_AGAIN = {"card.mark_again": "card.markup", "card.select_again": "card.select"}
"""Each second question, and the prompt whose request it sends again, to the model that answered it."""


def belongs(
    policy: RoutingPolicy, recorded: frozenset[str], task_class: TaskClass, prompt: ModelPrompt
) -> ResolvedRoute:
    """Where a call belongs: the own route of the prompt the manifest records, for that prompt's calls, the
    question that asks one again, and their repairs, and its class's route for every other call."""
    for asked in (repaired_prompt_id(prompt), prompt.prompt_id):
        prompt_id = ASKS_AGAIN.get(asked or "", asked)
        if prompt_id is not None and prompt_id in recorded:
            return policy.for_prompt(prompt_id).resolve(task_class)
    return policy.class_policy.resolve(task_class)


class RouteSpy:
    """A real-router factory: a scripted router for each policy it is built over, kept with that policy."""

    def __init__(self) -> None:
        self.built: list[tuple[RoutingPolicy, ScriptedModelRouter]] = []

    def __call__(self, policy: RoutingPolicy, *, aws_profile: str | None) -> ScriptedModelRouter:
        router = ScriptedModelRouter([ANSWER], model_id="scripted")
        self.built.append((policy, router))
        return router

    def answered(self) -> list[tuple[str, ResolvedRoute]]:
        """Each call any of its routers answered, with the route that router's policy resolves it to."""
        return [
            (call.prompt.prompt_id, policy.resolve(call.task_class, call.params))
            for policy, router in self.built
            for call in router.calls
        ]


def sent(settings: Settings, call: tuple[TaskClass, ModelPrompt]) -> list[tuple[str, ResolvedRoute]]:
    """Each route the real router stack over `settings` sends `call` to: one."""
    task_class, prompt = call
    spy = RouteSpy()
    router = build_model_router(
        settings,
        environ={"DEBATE_MODEL_MODE": "live"},
        real_router={ModelProvider.BEDROCK: spy, ModelProvider.ANTHROPIC_API: spy},
    )
    asyncio.run(router.generate_structured(task_class, prompt, ContractPassage))
    return spy.answered()


def priced(settings: Settings, call: tuple[TaskClass, ModelPrompt]) -> str:
    """The model the budget guard prices `call` at over `settings`."""
    pricing = ModelPricing.load(settings.models.routing_file.parent / "model_pricing.yaml")
    policy = RoutingPolicy.from_settings(settings)
    return RoutePricing(policy, pricing).structured_ceiling(*call, None).model_id


@pytest.fixture
def prod_with_card_select_on_its_own_route(tmp_path: Path) -> Settings:
    """Prod's settings over an invented file: prod's, with a route of its own for card.select."""
    folder = tmp_path / "routing"
    folder.mkdir()
    committed = REPOSITORY_ROOT / "config"
    document = yaml.safe_load((committed / "model_routing.prod.yaml").read_text(encoding="utf-8"))
    document["prompt_routes"] = {"card.select": OWN_ROUTE}
    routing_file = folder / "model_routing.prod.yaml"
    routing_file.write_text(yaml.safe_dump(document), encoding="utf-8")
    shutil.copyfile(committed / "model_pricing.yaml", folder / "model_pricing.yaml")
    return prod_settings(tmp_path, routing_file)


def is_card_select_s(call: tuple[TaskClass, ModelPrompt]) -> bool:
    """Whether `call` is card.select's, the question that asks its request again (v1-e09-t73), or a repair of
    either."""
    _, prompt = call
    return not {"card.select", "card.select_again"}.isdisjoint((prompt.prompt_id, repaired_prompt_id(prompt)))


def test_the_repository_ships_a_card_select_repair_and_prod_routes_only_the_prompts_the_manifest_records(
    tmp_path: Path,
) -> None:
    """The cases below include the one the ruling is about, and prod's file is the one they read."""
    settings = prod_settings(tmp_path)

    assert settings.models.routing_file.name == "model_routing.prod.yaml"
    assert RoutingPolicy.from_settings(settings).prompt_routes.keys() == recorded_prompts()
    assert "complex_reasoning:model.repair(of card.select@1.1.0)" in map(call_name, CALLS)


@pytest.mark.parametrize("call", CALLS, ids=call_name)
def test_prod_sends_every_call_and_its_repair_on_the_route_it_belongs_on(
    tmp_path: Path, call: tuple[TaskClass, ModelPrompt]
) -> None:
    task_class, prompt = call
    settings = prod_settings(tmp_path)
    policy = RoutingPolicy.from_settings(settings)

    assert sent(settings, call) == [
        (prompt.prompt_id, belongs(policy, recorded_prompts(), task_class, prompt))
    ]


@pytest.mark.parametrize("call", CALLS, ids=call_name)
def test_prod_s_budget_prices_every_call_and_its_repair_at_the_route_it_belongs_on(
    tmp_path: Path, call: tuple[TaskClass, ModelPrompt]
) -> None:
    task_class, prompt = call
    settings = prod_settings(tmp_path)
    policy = RoutingPolicy.from_settings(settings)

    assert priced(settings, call) == belongs(policy, recorded_prompts(), task_class, prompt).model_id


@pytest.mark.parametrize("call", CALLS, ids=call_name)
def test_a_recorded_prompt_and_its_repair_leave_the_class_route_and_every_other_call_stays(
    prod_with_card_select_on_its_own_route: Settings, call: tuple[TaskClass, ModelPrompt]
) -> None:
    task_class, prompt = call
    settings = prod_with_card_select_on_its_own_route
    policy = RoutingPolicy.from_settings(settings)
    route = belongs(policy, frozenset({"card.select"}), task_class, prompt)

    assert sent(settings, call) == [(prompt.prompt_id, route)]
    assert priced(settings, call) == route.model_id
    assert (route.model_id == OWN_ROUTE["model_id"]) is is_card_select_s(call)


@pytest.mark.parametrize("call", CALLS, ids=call_name)
def test_a_prompt_route_the_manifest_does_not_record_is_caught_on_that_prompt_and_its_repair(
    prod_with_card_select_on_its_own_route: Settings, call: tuple[TaskClass, ModelPrompt]
) -> None:
    """What the first two tests would say of a prod file changed without its manifest."""
    task_class, prompt = call
    settings = prod_with_card_select_on_its_own_route
    policy = RoutingPolicy.from_settings(settings)

    moved = sent(settings, call) != [(prompt.prompt_id, belongs(policy, frozenset(), task_class, prompt))]

    assert moved is is_card_select_s(call)
