"""Each prompt route a routing file gives, and its repair's route: what doctor shows (v1-e09-t14).

Since v1-e09-t12 a routing file's `prompt_routes` give one prompt a route of its own, and since v1-e09-t16 a
prompt's repair goes on that route too. `doctor --routing-file` named task classes only, so on dev's file it
never said that card.select and its repair go to Sonnet 5.5. These tests read the findings doctor renders.
The expected values come from dev's committed routing file, read here as plain YAML.
Nothing here reaches a model or a network.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from debate_core.application.errors import OutputProblem
from debate_core.application.structured_output import repair_prompt
from debate_core.domain.model_contracts import ModelPrompt, RenderedPrompt, TaskClass
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.prompt_route_findings import PromptRouteFinding, prompt_route_findings
from debate_core.integrations.models.routing_policy import RoutingPolicy, routed_prompt_id
from debate_core.testing.contracts.model_router import ContractPassage

REPOSITORY_ROOT = Path(__file__).resolve().parents[5]
DEV_ROUTING_FILE = REPOSITORY_ROOT / "config" / "model_routing.dev.yaml"
PROD_ROUTING_FILE = REPOSITORY_ROOT / "config" / "model_routing.prod.yaml"
EXAMPLE_ROUTING_FILE = REPOSITORY_ROOT / "config" / "model_routing.example.yaml"
PROBLEM = OutputProblem(loc=("passages",), type="missing", msg="Field required")


def registered_classes() -> dict[str, TaskClass]:
    """Each prompt the repository ships, with the task class it declares."""
    registry = PromptRegistry.load(REPOSITORY_ROOT / "prompts")
    return {registered.spec.prompt_id: registered.spec.task_class for registered in registry.prompts}


CLASSES = registered_classes()


def dev_document() -> dict[str, Any]:
    document: dict[str, Any] = yaml.safe_load(DEV_ROUTING_FILE.read_text(encoding="utf-8"))
    return document


def routing(text: str, tmp_path: Path) -> RoutingPolicy:
    path = tmp_path / "routing.yaml"
    path.write_text(text, encoding="utf-8")
    return RoutingPolicy.load(path)


CLASS_ROUTES = """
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
    max_tokens: 2048
    timeout_seconds: 60
"""


def claude_route(model_id: str, effort: str | None = None) -> str:
    effort_line = f"    effort: {effort}\n" if effort else ""
    return (
        f"    provider: anthropic_api\n    model_id: {model_id}\n    max_tokens: 8192\n"
        f"    timeout_seconds: 300\n{effort_line}"
    )


# ------------------------------------------------------------------------------------------------
# Dev's committed file: the prompts it routes on their own, each with its repair
# ------------------------------------------------------------------------------------------------

DEV_PROMPTS = ("card.markup", "card.select", "landscape.position_summary")
"""The prompts dev routes on their own: card.select (v1-e09-t12), card.markup (v1-e09-t45) and the
summaries of positions, which stay on Claude Sonnet 4.6 on Amazon Bedrock and nothing else (v1-e32-t70)."""


def dev_row(prompt: str) -> dict[str, Any]:
    """What dev's file gives `prompt`, in place of complex_reasoning's route."""
    document = dev_document()
    own, complex_reasoning = document["prompt_routes"][prompt], document["routes"]["complex_reasoning"]
    return {
        "provider": own["provider"],
        "model_id": own["model_id"],
        "effort": own.get("effort"),
        "max_tokens": own["max_tokens"],
        "task_class": "complex_reasoning",
        "class_provider": complex_reasoning["provider"],
        "class_model_id": complex_reasoning["model_id"],
    }


def test_dev_s_file_gives_each_of_its_prompts_and_its_repair_a_route_in_place_of_complex_reasoning_s() -> (
    None
):
    found = prompt_route_findings(RoutingPolicy.load(DEV_ROUTING_FILE), CLASSES)

    assert found == tuple(
        PromptRouteFinding(prompt=asked, repair_of=repair_of, **dev_row(prompt))
        for prompt in DEV_PROMPTS
        for asked, repair_of in ((prompt, None), ("model.repair", prompt))
    )
    cards = {one.provider for one in found if "card." in f"{one.prompt} {one.repair_of}"}
    assert cards == {"anthropic_api"}
    summaries = [one for one in found if "landscape." in f"{one.prompt} {one.repair_of}"]
    assert {(one.provider, one.model_id) for one in summaries} == {("bedrock", "anthropic.claude-sonnet-4-6")}


def test_dev_s_findings_as_doctor_s_json_reports_them() -> None:
    def shared(prompt: str) -> dict[str, Any]:
        row = dev_row(prompt)
        return row | {
            "class_route": {"provider": row.pop("class_provider"), "model_id": row.pop("class_model_id")}
        }

    found = prompt_route_findings(RoutingPolicy.load(DEV_ROUTING_FILE), CLASSES)

    assert [one.as_json() for one in found] == [
        {"prompt": asked, "repair_of": repair_of, **shared(prompt)}
        for prompt in DEV_PROMPTS
        for asked, repair_of in ((prompt, None), ("model.repair", prompt))
    ]


@pytest.mark.parametrize("routing_file", [PROD_ROUTING_FILE, EXAMPLE_ROUTING_FILE], ids=["prod", "example"])
def test_a_file_with_no_prompt_route_has_no_finding(routing_file: Path) -> None:
    assert prompt_route_findings(RoutingPolicy.load(routing_file), CLASSES) == ()


# ------------------------------------------------------------------------------------------------
# What a finding names agrees with where the router sends the call
# ------------------------------------------------------------------------------------------------


def test_each_finding_names_the_model_the_router_resolves_for_its_call() -> None:
    """Every call a finding describes, sent as the guard sends it, resolves to the finding's model."""
    policy = RoutingPolicy.load(DEV_ROUTING_FILE)
    found = prompt_route_findings(policy, CLASSES)
    assert len(found) == 2 * len(policy.prompt_routes)

    for one in found:
        task_class = TaskClass(one.task_class) if one.task_class else TaskClass.COMPLEX_REASONING
        asked = one.repair_of or one.prompt
        call = ModelPrompt(prompt_id=asked, prompt_version="1.0.0", variables={"need": "x"})
        if one.repair_of is not None:
            call = repair_prompt(call, RenderedPrompt(user="the request"), ContractPassage, [PROBLEM])
        routed = routed_prompt_id(call, policy.prompt_routes.keys())
        resolved = policy.for_prompt(routed).resolve(task_class)
        assert (resolved.provider.value, resolved.model_id, resolved.effort and resolved.effort.value) == (
            one.provider,
            one.model_id,
            one.effort,
        ), one


# ------------------------------------------------------------------------------------------------
# Other shapes of file
# ------------------------------------------------------------------------------------------------


def test_each_prompt_route_is_followed_by_its_repair_in_prompt_order(tmp_path: Path) -> None:
    policy = routing(
        CLASS_ROUTES
        + "prompt_routes:\n"
        + "  search.claim:\n"
        + claude_route("claude-model-c")
        + "  card.select:\n"
        + claude_route("claude-model-d", "high"),
        tmp_path,
    )

    found = prompt_route_findings(policy, CLASSES)

    assert [
        (one.prompt, one.repair_of, one.model_id, one.task_class, one.class_model_id) for one in found
    ] == [
        ("card.select", None, "claude-model-d", "complex_reasoning", "provider-model-a"),
        ("model.repair", "card.select", "claude-model-d", "complex_reasoning", "provider-model-a"),
        ("search.claim", None, "claude-model-c", "high_volume", "provider-model-b"),
        ("model.repair", "search.claim", "claude-model-c", "high_volume", "provider-model-b"),
    ]
    assert [(one.effort, one.max_tokens) for one in found] == [("high", 8192)] * 2 + [(None, 8192)] * 2


def test_model_repair_s_own_route_is_one_finding_with_no_class_it_replaces(tmp_path: Path) -> None:
    """A repair keeps the class of the call it repairs, so model.repair's route replaces no one class."""
    policy = routing(
        CLASS_ROUTES + "prompt_routes:\n  model.repair:\n" + claude_route("claude-model-e"), tmp_path
    )

    found = prompt_route_findings(policy, CLASSES)

    assert found == (
        PromptRouteFinding(
            prompt="model.repair",
            repair_of=None,
            provider="anthropic_api",
            model_id="claude-model-e",
            effort=None,
            max_tokens=8192,
            task_class=None,
            class_provider=None,
            class_model_id=None,
        ),
    )


def test_a_prompt_whose_class_is_unknown_names_no_class_route(tmp_path: Path) -> None:
    """A build that carries no prompts still shows each prompt route, without the class it replaces."""
    policy = routing(
        CLASS_ROUTES + "prompt_routes:\n  card.select:\n" + claude_route("claude-model-d"), tmp_path
    )

    found = prompt_route_findings(policy, {})

    assert [(one.prompt, one.repair_of, one.model_id) for one in found] == [
        ("card.select", None, "claude-model-d"),
        ("model.repair", "card.select", "claude-model-d"),
    ]
    assert {(one.task_class, one.class_provider, one.class_model_id) for one in found} == {(None, None, None)}


def test_a_prompt_whose_class_this_file_does_not_route_names_its_class_and_no_class_route(
    tmp_path: Path,
) -> None:
    policy = routing(
        CLASS_ROUTES.split("  high_volume:")[0]
        + "prompt_routes:\n  search.claim:\n"
        + claude_route("claude-model-f"),
        tmp_path,
    )

    found = prompt_route_findings(policy, CLASSES)

    assert [(one.task_class, one.class_provider, one.class_model_id) for one in found] == [
        ("high_volume", None, None)
    ] * 2
