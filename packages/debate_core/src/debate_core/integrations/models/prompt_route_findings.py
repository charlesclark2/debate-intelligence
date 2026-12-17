"""Each prompt a routing file gives a route of its own, and its repair's route: what doctor shows (v1-e09-t14).

Since v1-e09-t12 a routing file's `prompt_routes` give a prompt a route of its own, and since v1-e09-t16 a
`model.repair` call goes on the route of the call it repairs when that prompt has one
(:func:`~debate_core.integrations.models.routing_policy.routed_prompt_id`). `doctor --routing-file` named the
task classes a file routes, so on dev's file it never said that card.select and its repair go to Sonnet 5.5
while card.markup stays on complex_reasoning's Sonnet 4.6.

A finding is one call that takes a prompt's own route: the prompt's own calls, then its repairs, each with the
class route it takes the place of. A prompt with no route of its own takes its class's route, and so does its
repair, so neither has a finding: doctor shows a prompt's route only where it differs from its class's (the PM's
ruling of 2026-12-17, Q2). A `model.repair` route of its own is one finding with no class: a repair keeps the
class of the call it repairs, so it replaces no one class's route.

The class a prompt declares comes from the prompt registry the build carries, passed in by the caller. A prompt
it does not know still has its findings, naming no class.

Kept out of `routing_policy`, which the root test conftest reaches through settings, so that a change here
reaches only the tests that read it.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from debate_core.application.structured_output import REPAIR_PROMPT_ID
from debate_core.domain.model_contracts import TaskClass
from debate_core.integrations.models.routing_policy import ModelRoute, RoutingPolicy

__all__ = ["PromptRouteFinding", "prompt_route_findings"]


@dataclass(frozen=True, slots=True)
class PromptRouteFinding:
    """One call that takes a prompt's own route rather than its class's."""

    prompt: str
    """The prompt id the call is sent as: the routed prompt, or `model.repair` for its repair."""
    repair_of: str | None
    """For a repair, the prompt it repairs, whose route it goes on; `None` for a prompt's own calls."""
    provider: str
    model_id: str
    effort: str | None
    max_tokens: int | None
    task_class: str | None
    """The class the prompt declares; `None` when the registry does not know it, and for model.repair's own
    route, which serves the repairs of every class."""
    class_provider: str | None
    """The provider of the class route this one takes the place of; `None` when there is no such route."""
    class_model_id: str | None
    """The model of the class route this one takes the place of; `None` when there is no such route."""

    def as_json(self) -> dict[str, object]:
        """The finding as `doctor --json` reports it, under `routing_file.prompt_routes`."""
        class_route = (
            None
            if self.class_provider is None
            else {"provider": self.class_provider, "model_id": self.class_model_id}
        )
        return {
            "prompt": self.prompt,
            "repair_of": self.repair_of,
            "provider": self.provider,
            "model_id": self.model_id,
            "effort": self.effort,
            "max_tokens": self.max_tokens,
            "task_class": self.task_class,
            "class_route": class_route,
        }


def prompt_route_findings(
    policy: RoutingPolicy, prompt_classes: Mapping[str, TaskClass]
) -> tuple[PromptRouteFinding, ...]:
    """Each prompt `policy` gives a route of its own, in prompt order, each followed by its repair's.

    `prompt_classes` is the class each registered prompt declares.
    """
    findings: list[PromptRouteFinding] = []
    for prompt_id, route in sorted(policy.prompt_routes.items()):
        if prompt_id == REPAIR_PROMPT_ID:
            findings.append(_finding(prompt_id, None, route, None, policy))
            continue
        task_class = prompt_classes.get(prompt_id)
        findings.append(_finding(prompt_id, None, route, task_class, policy))
        findings.append(_finding(REPAIR_PROMPT_ID, prompt_id, route, task_class, policy))
    return tuple(findings)


def _finding(
    prompt: str, repair_of: str | None, route: ModelRoute, task_class: TaskClass | None, policy: RoutingPolicy
) -> PromptRouteFinding:
    replaced = None if task_class is None else policy.routes.get(task_class)
    return PromptRouteFinding(
        prompt=prompt,
        repair_of=repair_of,
        provider=route.provider.value,
        model_id=route.model_id,
        effort=None if route.effort is None else route.effort.value,
        max_tokens=route.max_tokens,
        task_class=None if task_class is None else task_class.value,
        class_provider=None if replaced is None else replaced.provider.value,
        class_model_id=None if replaced is None else replaced.model_id,
    )
