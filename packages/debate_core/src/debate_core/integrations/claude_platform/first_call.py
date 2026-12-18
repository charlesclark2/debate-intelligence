"""The first real call on each Claude route: one structured call, its outcome, tokens and cost.

Operator-run, with the operator's own key or AWS profile, never in a test or in CI
(v1-e05-t23-claude-platform-on-aws-provider, ac8). It reads every model, provider and region from
the routing file it is given, or from `models.routing_file` when it is given none, so nothing here
names a model::

    DEBATE_ENV=dev uv run python -m debate_core.integrations.claude_platform.first_call \
        --routing-file config/candidate_routing.claude-5-5.yaml

**Each model is asked once.** Routes that call the same model on the same provider (and, on Claude
Platform on AWS, in the same region) are one target, and its row names every route it serves. Routes
to Bedrock are left out: `debate_core.integrations.bedrock.first_call` asks those.

**A prompt's own route is a route too** (v1-e09-t14). A routing file's `prompt_routes` give a prompt a
route of its own (v1-e09-t12), and its repairs go on that route (v1-e09-t16), so dev's card.select and its
repair are answered by Sonnet 5.5 on anthropic_api while every class of dev's file is on Bedrock. A row
names such a prompt and its repair: `card.select, card.select's repair (model.repair)`. The router sends a
call to a prompt's route by the prompt's id, so a target only a prompt route reaches is asked as that
prompt, at version `first-call` (:data:`FIRST_CALL_VERSION`), and the usage log records it so. Its repair
is named, not called: it goes to the same router by the rule the unit tests hold (`routed_prompt_id`).

Each call goes through the router every command builds (`build_model_router`, in live mode), so it
is priced from the pricing file beside the routing file, written to the usage log under
`storage.data_dir` and held to the budget like any other call: a model the pricing file has no entry
for is refused before it is called while a budget is set. A row prints only the outcome, and the
tokens and cost of the usage records the call wrote: never the key, never the answer. A refused or
failed call names the error the adapter translated it to, whose text names a setting, never its
value.

Settings, and so the key, are read as every command reads them. Since v1-e05-t25 dev's key lives in
the per-user file `~/.debate-research/dev.env`, which a run from any folder reads; a checkout's `.env`
or the environment can still set it (docs/runbooks/claude-api-provider.md).

The prompt wording below is a diagnostic's, not a production prompt: production prompts come only
from the prompt registry (v1-e05-t04).
"""

from __future__ import annotations

import argparse
import asyncio
import functools
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import tzinfo
from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict

from debate_core.application.errors import DomainError, ModelAccessDenied, ModelRequestRejected
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.settings import Settings, load_settings
from debate_core.application.structured_output import REPAIR_PROMPT_ID
from debate_core.domain.model_contracts import (
    ModelParams,
    ModelPrompt,
    ModelProvider,
    RenderedPrompt,
    TaskClass,
)
from debate_core.integrations.bedrock.router import BedrockModelRouter
from debate_core.integrations.claude_platform import claude_model_router
from debate_core.integrations.models.factory import RealRouterFactory, build_model_router
from debate_core.integrations.models.model_mode import ModelMode
from debate_core.integrations.models.routing_policy import CLAUDE_PROVIDERS, RoutingPolicy
from debate_core.integrations.models.usage import PRICING_FILE_NAME, UsageLog, UsageRecord

__all__ = [
    "ACCEPTED",
    "FIRST_CALL_VERSION",
    "PROBE_MAX_TOKENS",
    "Finding",
    "ProbeAnswer",
    "Served",
    "claude_targets",
    "diagnostic_routers",
    "main",
    "render_table",
    "render_totals",
    "run_first_call",
]

PROBE_MAX_TOKENS: Final = 2048
"""Output cap on every call: room for a model's thinking and one short JSON object, and no more."""

ACCEPTED: Final = "accepted"
REFUSED: Final = "refused"

FIRST_CALL_VERSION: Final = "first-call"
"""The version a probe sent as a prompt with a route of its own carries, so the usage log tells it apart."""

_PROMPT: Final = ModelPrompt(prompt_id="claude.first-call", prompt_version="1.0.0")
_USER_TEXT: Final = 'Reply with the JSON object {"colour": "blue"} and nothing else.'

type Target = tuple[ModelProvider, str, str | None]
"""A provider, a model id and a region (`None` off AWS): what one call asks."""


class ProbeAnswer(BaseModel):
    """The colour the request names."""

    model_config = ConfigDict(extra="forbid")

    colour: str


@dataclass(frozen=True, slots=True)
class Finding:
    """What one Claude target answered to its one call, and what the usage log recorded for it."""

    routes: tuple[str, ...]
    """Every route the target serves: task classes, then prompts with a route of their own, and their
    repairs."""
    provider: str
    model_id: str
    outcome: str
    records: tuple[UsageRecord, ...] = ()
    """The usage records the call wrote: one, or two with a repair; none when it was never billed."""

    @property
    def input_tokens(self) -> int | None:
        """The records' input tokens; `None` when there are none."""
        return None if not self.records else sum(record.input_tokens or 0 for record in self.records)

    @property
    def output_tokens(self) -> int | None:
        """The records' output tokens; `None` when there are none."""
        return None if not self.records else sum(record.output_tokens or 0 for record in self.records)

    @property
    def cost_usd(self) -> float | None:
        """The records' priced cost; `None` when there are none or any is unpriced."""
        costs = [record.estimated_cost_usd for record in self.records]
        if not costs or any(cost is None for cost in costs):
            return None
        return sum(cost for cost in costs if cost is not None)


class _KeptUsage(UsageLog):
    """The usage log, which also keeps each record this run appends, for the table."""

    def __init__(self, directory: Path, *, local_zone: tzinfo | None = None) -> None:
        super().__init__(directory, local_zone=local_zone)
        self.kept: list[UsageRecord] = []

    def append(self, record: UsageRecord) -> Path:
        path = super().append(record)
        self.kept.append(record)
        return path


def _render(_: ModelPrompt) -> RenderedPrompt:
    return RenderedPrompt(user=_USER_TEXT)


def diagnostic_routers(settings: Settings) -> dict[ModelProvider, RealRouterFactory]:
    """Every provider's router, sending this module's one prompt, with the settings' credentials.

    Bedrock's is here only because a routing file that names it needs a factory for it; no call is
    routed to it.
    """
    factories: dict[ModelProvider, RealRouterFactory] = {
        ModelProvider.BEDROCK: functools.partial(BedrockModelRouter, render_prompt=_render),
    }
    for provider in sorted(CLAUDE_PROVIDERS):
        factories[provider] = functools.partial(
            claude_model_router,
            provider=provider,
            api_key=settings.providers.anthropic_api_key,
            workspace_id=settings.models.claude_workspace_id,
            render_prompt=_render,
        )
    return factories


@dataclass(frozen=True, slots=True)
class Served:
    """One route a target serves: its name in the row, and the call that reaches it."""

    label: str
    task_class: TaskClass
    prompt: ModelPrompt


def claude_targets(policy: RoutingPolicy) -> dict[Target, list[Served]]:
    """Each Claude model the policy routes a generative class or a prompt to, with every route it serves.

    Class routes come first, in task class order, then prompt routes in prompt order, each prompt followed by
    its repair. A target is called once, with the first route it serves.
    """
    generative = [
        task_class
        for task_class in sorted(policy.routed_task_classes, key=list(TaskClass).index)
        if task_class.is_generative
    ]
    targets: dict[Target, list[Served]] = {}
    for task_class in generative:
        route = policy.resolve(task_class)
        if route.provider in CLAUDE_PROVIDERS:
            served = Served(task_class.value, task_class, _PROMPT)
            targets.setdefault((route.provider, route.model_id, route.region), []).append(served)
    for prompt_id, route in sorted(policy.prompt_routes.items()):
        if route.provider not in CLAUDE_PROVIDERS:
            continue
        # A prompt's route answers every generative class the file routes (RoutingPolicy.for_prompt), and the
        # file routes at least one: a call on the first reaches it.
        probe = ModelPrompt(prompt_id=prompt_id, prompt_version=FIRST_CALL_VERSION)
        for label in _prompt_labels(prompt_id):
            targets.setdefault((route.provider, route.model_id, route.region), []).append(
                Served(label, generative[0], probe)
            )
    return targets


def _prompt_labels(prompt_id: str) -> tuple[str, ...]:
    """A prompt route's names in a row: the prompt and its repair, or what model.repair's own route serves."""
    if prompt_id == REPAIR_PROMPT_ID:
        return (f"{REPAIR_PROMPT_ID} (each repair of a prompt without a route of its own)",)
    return (prompt_id, f"{prompt_id}'s repair ({REPAIR_PROMPT_ID})")


def run_first_call(
    settings: Settings,
    *,
    real_routers: Mapping[ModelProvider, RealRouterFactory],
    environ: Mapping[str, str] | None = None,
) -> list[Finding]:
    """Call each Claude target `settings`' routing file names, once, through the live router."""
    targets = claude_targets(RoutingPolicy.from_settings(settings))
    if not targets:
        return []
    log = _KeptUsage(UsageLog.for_data_dir(settings.storage.data_dir).directory)
    router = build_model_router(
        settings, mode=ModelMode.LIVE, environ=environ, real_router=real_routers, usage_log=log
    )
    return asyncio.run(_call_each(router, targets, log))


async def _call_each(
    router: ModelRouter, targets: Mapping[Target, Sequence[Served]], log: _KeptUsage
) -> list[Finding]:
    params = ModelParams(max_tokens=PROBE_MAX_TOKENS)
    findings: list[Finding] = []
    for (provider, model_id, _region), served in targets.items():
        routes = tuple(one.label for one in served)
        before = len(log.kept)
        try:
            await router.generate_structured(served[0].task_class, served[0].prompt, ProbeAnswer, params)
        except DomainError as error:
            outcome = _outcome(error)
        else:
            outcome = ACCEPTED
        findings.append(Finding(routes, provider.value, model_id, outcome, tuple(log.kept[before:])))
    return findings


def _outcome(error: DomainError) -> str:
    """`refused` for a refusal of the request or the caller, `failed` otherwise, with the reason."""
    kind = REFUSED if isinstance(error, ModelRequestRejected | ModelAccessDenied) else "failed"
    return f"{kind} ({type(error).__name__}: {error})"


def _tokens(count: int | None) -> str:
    return "-" if count is None else str(count)


def _cost(finding: Finding) -> str:
    if not finding.records:
        return "-"
    return "not priced" if finding.cost_usd is None else f"${finding.cost_usd:.6f}"


def render_table(findings: Sequence[Finding]) -> str:
    """The findings as the Markdown table the session report records."""
    rows = [
        "| Routes | Provider | Model | Outcome | Input tokens | Output tokens | Priced cost |",
        "|---|---|---|---|---|---|---|",
    ]
    for finding in findings:
        cells = (
            ", ".join(finding.routes),
            finding.provider,
            f"`{finding.model_id}`",
            finding.outcome,
            _tokens(finding.input_tokens),
            _tokens(finding.output_tokens),
            _cost(finding),
        )
        rows.append("| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |")
    return "\n".join(rows)


def render_totals(findings: Sequence[Finding]) -> str:
    """One line on what the run cost, from its usage records: calls, tokens and the priced total."""
    records = [record for finding in findings for record in finding.records]
    accepted = sum(1 for finding in findings if finding.outcome == ACCEPTED)
    input_tokens = sum(record.input_tokens or 0 for record in records)
    output_tokens = sum(record.output_tokens or 0 for record in records)
    unpriced = sum(1 for record in records if record.estimated_cost_usd is None)
    total = sum(record.estimated_cost_usd or 0.0 for record in records)
    priced = f"${total:.6f} priced" + (f", {unpriced} not priced" if unpriced else "")
    return (
        f"{accepted} of {len(findings)} calls accepted; {len(records)} usage records, "
        f"{input_tokens} input and {output_tokens} output tokens, {priced}."
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Call each Claude target once and print the table. Exits 1 unless every call was accepted."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0] if __doc__ else None)
    parser.add_argument(
        "--routing-file", type=Path, help="The routing file to read. Default: models.routing_file"
    )
    arguments = parser.parse_args(argv)
    overrides = {"models": {"routing_file": arguments.routing_file}} if arguments.routing_file else None
    settings = load_settings(overrides=overrides)
    environment = settings.environment.value
    if settings.models.provider is ModelProvider.FAKE:
        print(f"DEBATE_ENV={environment} answers every call from the fake; run with DEBATE_ENV=dev.")
        return 1
    routing_file = settings.models.routing_file
    print(
        f"Routing file {routing_file}, priced from {routing_file.parent / PRICING_FILE_NAME}, usage "
        f"recorded under {settings.storage.data_dir} (DEBATE_ENV={environment})."
    )
    print()
    findings = run_first_call(settings, real_routers=diagnostic_routers(settings))
    if not findings:
        print(f"{routing_file} routes no generative task class and no prompt to a Claude provider.")
        return 1
    print(render_table(findings))
    print()
    print(render_totals(findings))
    return 0 if all(finding.outcome == ACCEPTED for finding in findings) else 1


if __name__ == "__main__":
    sys.exit(main())
