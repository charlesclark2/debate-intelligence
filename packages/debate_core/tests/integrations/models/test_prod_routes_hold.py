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

The manifest says which prompt may have a route of its own, not whose service answers it. That is ADR-0023's
(v1-e09-t50): in prod only the card prompts named in :data:`MAY_LEAVE_BEDROCK`, and their repairs, may be sent
to a provider other than Bedrock, whatever the manifest records. The last tests hold every other call there,
by name, landscape classification above all, because it sends disclosed text.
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
MAY_LEAVE_BEDROCK = (
    "card.select",
    "card.select's repair",
    "card.markup",
    "card.markup's repair",
    "card.mark_again",
    "card.mark_again's repair",
)
"""Every prod call a provider other than Bedrock may answer: ADR-0023's decision 1, and card.mark_again by the
PM's ruling of 2026-12-27. Adding a name is that record's to decide, never a test's."""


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
        real_router={
            ModelProvider.BEDROCK: spy,
            ModelProvider.ANTHROPIC_API: spy,
            ModelProvider.CLAUDE_PLATFORM_AWS: spy,
        },
    )
    asyncio.run(router.generate_structured(task_class, prompt, ContractPassage))
    return spy.answered()


def priced(settings: Settings, call: tuple[TaskClass, ModelPrompt]) -> str:
    """The model the budget guard prices `call` at over `settings`."""
    pricing = ModelPricing.load(settings.models.routing_file.parent / "model_pricing.yaml")
    policy = RoutingPolicy.from_settings(settings)
    return RoutePricing(policy, pricing).structured_ceiling(*call, None).model_id


def prod_over(
    tmp_path: Path,
    *,
    prompt_routes: dict[str, dict[str, Any]],
    routes: dict[str, dict[str, Any]] | None = None,
) -> Settings:
    """Prod's settings over an invented file: prod's, with these prompt routes and class routes in it."""
    folder = tmp_path / "routing"
    folder.mkdir()
    committed = REPOSITORY_ROOT / "config"
    document = yaml.safe_load((committed / "model_routing.prod.yaml").read_text(encoding="utf-8"))
    document["prompt_routes"] = prompt_routes
    document["routes"] |= routes or {}
    routing_file = folder / "model_routing.prod.yaml"
    routing_file.write_text(yaml.safe_dump(document), encoding="utf-8")
    shutil.copyfile(committed / "model_pricing.yaml", folder / "model_pricing.yaml")
    return prod_settings(tmp_path, routing_file)


@pytest.fixture
def prod_with_card_select_on_its_own_route(tmp_path: Path) -> Settings:
    return prod_over(tmp_path, prompt_routes={"card.select": OWN_ROUTE})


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


# ---------------------------------------------------------------------------------------------
# Which calls may leave Bedrock in prod (v1-e09-t50, ADR-0023)
# ---------------------------------------------------------------------------------------------


def evaluation_only_prompts() -> frozenset[str]:
    """The prompts the committed manifest says no production call sends."""
    return frozenset(PromotionManifest.read(REPOSITORY_ROOT / PROMOTION_MANIFEST_PATH).evaluation_only)


def off_bedrock(settings: Settings, evaluation_only: frozenset[str]) -> list[str]:
    """Each call prod sends that the real router stack over `settings` sends to another provider, by name.

    A prompt in `evaluation_only` is no prod call. card.select_again is one today: it takes card.select's
    route (`ASKS_AGAIN`), so once it is promoted a Claude route for card.select takes it off Bedrock too.
    """
    one_of_each: dict[
        str, tuple[TaskClass, ModelPrompt]
    ] = {}  # a route is the prompt's, whatever its version
    for call in CALLS:
        repaired = repaired_prompt_id(call[1])
        if (repaired or call[1].prompt_id) not in evaluation_only:
            one_of_each[f"{repaired}'s repair" if repaired else call[1].prompt_id] = call
    providers = {name: sent(settings, call)[0][1].provider for name, call in one_of_each.items()}
    return sorted(name for name, provider in providers.items() if provider is not ModelProvider.BEDROCK)


def refused_off_bedrock(settings: Settings, evaluation_only: frozenset[str] | None = None) -> list[str]:
    """What `settings` sends off Bedrock and may not: each such call, then each such entry of the routing
    file, since a class's would also take a prompt written later."""
    policy = RoutingPolicy.from_settings(settings)
    prompts = evaluation_only_prompts() if evaluation_only is None else evaluation_only
    calls = [name for name in off_bedrock(settings, prompts) if name not in MAY_LEAVE_BEDROCK]
    entries = [(f"routes.{task_class.value}", route) for task_class, route in policy.routes.items()] + [
        (f"prompt_routes.{prompt_id}", route)
        for prompt_id, route in policy.prompt_routes.items()
        if prompt_id not in MAY_LEAVE_BEDROCK
    ]
    return calls + [name for name, route in entries if route.provider is not ModelProvider.BEDROCK]


def test_prod_s_own_file_sends_no_call_off_bedrock_but_the_card_prompts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The file prod runs, with a Claude API key set, as prod's per-user file may hold one."""
    monkeypatch.setenv("DEBATE_PROVIDERS__ANTHROPIC_API_KEY", "rh-K3y-4Wd9")

    refused = refused_off_bedrock(prod_settings(tmp_path))

    assert refused == [], f"prod sends these off Bedrock, which ADR-0023 does not allow: {', '.join(refused)}"


def test_the_card_prompts_and_their_repairs_are_every_call_that_may_leave_bedrock(tmp_path: Path) -> None:
    settings = prod_over(tmp_path, prompt_routes={"card.select": OWN_ROUTE, "card.markup": OWN_ROUTE})

    assert off_bedrock(settings, evaluation_only_prompts()) == sorted(MAY_LEAVE_BEDROCK)
    assert refused_off_bedrock(settings) == []


@pytest.mark.parametrize(
    ("prompt_id", "route"),
    [
        ("landscape.classify_block", OWN_ROUTE),
        (
            "landscape.classify_position",
            OWN_ROUTE | {"provider": "claude_platform_aws", "region": "us-east-1"},
        ),
        ("cite.choose", OWN_ROUTE),
    ],
)
def test_another_prompt_s_route_off_bedrock_is_refused_by_the_call_s_name(
    tmp_path: Path, prompt_id: str, route: dict[str, Any]
) -> None:
    """The first two are landscape classification, which sends disclosed text: Bedrock only (ADR-0023 (3))."""
    settings = prod_over(tmp_path, prompt_routes={"card.select": OWN_ROUTE, prompt_id: route})

    assert refused_off_bedrock(settings) == [prompt_id, f"{prompt_id}'s repair", f"prompt_routes.{prompt_id}"]


def test_a_repair_route_off_bedrock_is_refused_for_the_landscape_calls_it_would_take(tmp_path: Path) -> None:
    refused = refused_off_bedrock(prod_over(tmp_path, prompt_routes={"model.repair": OWN_ROUTE}))

    assert {"landscape.classify_block's repair", "landscape.classify_position's repair"} <= set(refused)
    assert "prompt_routes.model.repair" in refused
    assert not set(MAY_LEAVE_BEDROCK) & set(refused)


@pytest.mark.parametrize(
    ("task_class", "calls"),
    [
        (
            "high_volume",
            {
                "landscape.classify_block",
                "landscape.classify_position",
                "search.claim",
                "search.expand",
                "cite.choose",
            },
        ),
        ("complex_reasoning", set[str]()),
        ("deep_audit", set[str]()),
    ],
)
def test_a_class_route_off_bedrock_is_refused_with_each_call_it_would_take(
    tmp_path: Path, task_class: str, calls: set[str]
) -> None:
    """A class's route answers every prompt of the class, one written later too, so none may leave.
    complex_reasoning's is the card prompts' own class, and deep_audit's has no prompt yet."""
    refused = refused_off_bedrock(prod_over(tmp_path, prompt_routes={}, routes={task_class: OWN_ROUTE}))

    assert calls | {f"{call}'s repair" for call in calls} | {f"routes.{task_class}"} <= set(refused)


def test_the_second_question_about_passages_is_refused_once_it_is_promoted(
    prod_with_card_select_on_its_own_route: Settings,
) -> None:
    """No ruling lets card.select_again off Bedrock, and card.select's route takes it there."""
    refused = refused_off_bedrock(prod_with_card_select_on_its_own_route, evaluation_only=frozenset())

    assert refused == ["card.select_again", "card.select_again's repair"]
