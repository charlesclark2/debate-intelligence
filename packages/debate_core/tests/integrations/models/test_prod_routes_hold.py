"""Prod's routes are what they were before a repair followed the call it repairs (v1-e09-t16).

The PM's ruling (2026-12-14, Q1) let `model.repair` go on the route of the call it repairs on one
condition: prod's resolved route stays exactly as it was for every prompt, its repair included, and if
the rule would move one, the rule applies to dev only. Prod's routing file gives no prompt a route of its
own, so it moves none; these tests show it for every prompt the repository ships.

"Before" is the rule up to v1-e09-t16: a call takes its own prompt id's route,
`policy.for_prompt(prompt.prompt_id)`. "After" is what the real router stack sends a call to, and what
the budget guard prices it at, over `config/model_routing.prod.yaml` as the prod profile loads it. A
prod routing file that one day gives a prompt a route of its own fails here, which is where that change
has to answer the ruling.
"""

from __future__ import annotations

import asyncio
import os
from collections.abc import Iterator
from pathlib import Path

import pytest

from debate_core.application.errors import OutputProblem
from debate_core.application.settings import Settings, load_settings
from debate_core.application.structured_output import repair_prompt
from debate_core.domain.model_contracts import (
    ModelPrompt,
    ModelProvider,
    RenderedPrompt,
    ResolvedRoute,
    TaskClass,
)
from debate_core.integrations.models import RoutingPolicy, build_model_router
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.usage import ModelPricing
from debate_core.integrations.models.usage_router import RoutePricing
from debate_core.testing.contracts.model_router import ContractPassage
from debate_core.testing.fakes.model_router import ScriptedModelRouter

REPOSITORY_ROOT = Path(__file__).resolve().parents[5]
ANSWER = {"paragraph_id": 1, "start_offset": 0, "end_offset": 9}
PROBLEM = OutputProblem(loc=("passages",), type="missing", msg="Field required")


@pytest.fixture(autouse=True)
def no_inherited_settings(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """No DEBATE_* variable from the shell running the suite reaches prod's settings."""
    for name in list(os.environ):
        if name.startswith("DEBATE_"):
            monkeypatch.delenv(name, raising=False)
    yield


def prod_settings(tmp_path: Path) -> Settings:
    """The prod profile as it ships, with its data directory under `tmp_path` and no budget, so the
    scripted routers' invented model ids need no price (the pricer is checked on its own below)."""
    return load_settings(
        environment="prod",
        overrides={
            "models": {"budget_usd_daily": None, "budget_usd_monthly": None},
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


def before(policy: RoutingPolicy, task_class: TaskClass, prompt: ModelPrompt) -> ResolvedRoute:
    """The route a call took until v1-e09-t16: its own prompt id's."""
    return policy.for_prompt(prompt.prompt_id).resolve(task_class)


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


def test_the_repository_ships_a_card_select_repair_and_prod_routes_no_prompt_of_its_own(
    tmp_path: Path,
) -> None:
    """The cases below include the one the ruling is about, and prod's file is the one they read."""
    settings = prod_settings(tmp_path)

    assert settings.models.routing_file.name == "model_routing.prod.yaml"
    assert RoutingPolicy.from_settings(settings).prompt_routes == {}
    assert "complex_reasoning:model.repair(of card.select@1.1.0)" in map(call_name, CALLS)


@pytest.mark.parametrize("call", CALLS, ids=call_name)
def test_prod_sends_every_call_and_its_repair_on_the_route_it_had_before(
    tmp_path: Path, call: tuple[TaskClass, ModelPrompt]
) -> None:
    task_class, prompt = call
    settings = prod_settings(tmp_path)
    spy = RouteSpy()
    router = build_model_router(
        settings, environ={"DEBATE_MODEL_MODE": "live"}, real_router={ModelProvider.BEDROCK: spy}
    )

    asyncio.run(router.generate_structured(task_class, prompt, ContractPassage))

    assert spy.answered() == [
        (prompt.prompt_id, before(RoutingPolicy.from_settings(settings), task_class, prompt))
    ]


@pytest.mark.parametrize("call", CALLS, ids=call_name)
def test_prod_s_budget_prices_every_call_and_its_repair_at_the_route_it_had_before(
    tmp_path: Path, call: tuple[TaskClass, ModelPrompt]
) -> None:
    task_class, prompt = call
    settings = prod_settings(tmp_path)
    policy = RoutingPolicy.from_settings(settings)
    pricing = ModelPricing.load(settings.models.routing_file.parent / "model_pricing.yaml")

    ceiling = RoutePricing(policy, pricing).structured_ceiling(task_class, prompt, None)

    assert ceiling.model_id == before(policy, task_class, prompt).model_id
