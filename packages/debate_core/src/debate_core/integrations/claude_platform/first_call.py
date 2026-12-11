"""The first real call on each Claude route: one structured call, its outcome, tokens and cost.

Operator-run, with the operator's own key or AWS profile, never in a test or in CI
(v1-e05-t23-claude-platform-on-aws-provider, ac8). It reads every model, provider and region from
the routing file it is given, or from `models.routing_file` when it is given none, so nothing here
names a model::

    DEBATE_ENV=dev uv run python -m debate_core.integrations.claude_platform.first_call \
        --routing-file config/candidate_routing.claude-5-5.yaml --env-file <checkout>/.env

**Each model is asked once.** Routes that call the same model on the same provider (and, on Claude
Platform on AWS, in the same region) are one target, and its row names every route it serves. Routes
to Bedrock are left out: `debate_core.integrations.bedrock.first_call` asks those.

Each target gets one call exactly as the adapter makes it, through the adapter, with the route's
own effort and a smaller output cap. A row prints only the outcome, the tokens the provider reports
and what the pricing file beside the routing file prices them at: never the key, never the answer.
A refused call names the error the adapter translated it to, whose text names a setting, never its
value. A model the pricing file has no entry for is `not priced`, and the call is still made: this
command runs no budget guard, so it is how a newly routed model is tried before its prices are
filled in.

`--env-file` reads the key from a `.env` other than this checkout's: a task worktree has none, and
the key is never copied into one.

The prompt wording below is a diagnostic's, not a production prompt: production prompts come only
from the prompt registry (v1-e05-t04).
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

from pydantic import BaseModel, ConfigDict

from debate_core.application.errors import DomainError, ModelAccessDenied, ModelRequestRejected
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.settings import Settings, load_settings
from debate_core.domain.model_contracts import (
    ModelParams,
    ModelPrompt,
    ModelProvider,
    RenderedPrompt,
    TaskClass,
)
from debate_core.integrations.claude_platform import claude_model_router
from debate_core.integrations.models.routing_policy import CLAUDE_PROVIDERS, RoutingPolicy
from debate_core.integrations.models.usage import PRICING_FILE_NAME, ModelPricing

__all__ = [
    "ACCEPTED",
    "PROBE_MAX_TOKENS",
    "Finding",
    "ProbeAnswer",
    "RouterBuilder",
    "main",
    "render_table",
    "render_totals",
    "run_first_call",
    "settings_router_builder",
]

PROBE_MAX_TOKENS: Final = 2048
"""Output cap on every call: room for a model's thinking and one short JSON object, and no more."""

ACCEPTED: Final = "accepted"
REFUSED: Final = "refused"

_PROMPT: Final = ModelPrompt(prompt_id="claude.first-call", prompt_version="1.0.0")
_USER_TEXT: Final = 'Reply with the JSON object {"colour": "blue"} and nothing else.'


class ProbeAnswer(BaseModel):
    """The colour the request names."""

    model_config = ConfigDict(extra="forbid")

    colour: str


@dataclass(frozen=True, slots=True)
class Finding:
    """What one Claude target answered to its one call."""

    routes: tuple[str, ...]
    """Every task class the target serves."""
    provider: str
    model_id: str
    outcome: str
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None
    """What the pricing file prices the call at; `None` when it has no entry or nothing was billed."""


type RouterBuilder = Callable[[RoutingPolicy, ModelProvider], ModelRouter]
"""Builds the router for one Claude provider of a policy: the adapter's, or a test's stand-in."""


def _render(_: ModelPrompt) -> RenderedPrompt:
    return RenderedPrompt(user=_USER_TEXT)


def settings_router_builder(settings: Settings) -> RouterBuilder:
    """The adapter's router for each provider, with the key, workspace and profile `settings` hold."""

    def build(policy: RoutingPolicy, provider: ModelProvider) -> ModelRouter:
        return claude_model_router(
            policy,
            provider=provider,
            aws_profile=settings.models.aws_profile,
            api_key=settings.providers.anthropic_api_key,
            workspace_id=settings.models.claude_workspace_id,
            render_prompt=_render,
        )

    return build


async def run_first_call(
    policy: RoutingPolicy, pricing: ModelPricing, build_router: RouterBuilder
) -> list[Finding]:
    """Call each Claude target `policy` names, once, and return what each answered and cost."""
    params = ModelParams(max_tokens=PROBE_MAX_TOKENS)
    targets: dict[tuple[ModelProvider, str, str | None], list[TaskClass]] = {}
    for task_class in sorted(policy.routed_task_classes, key=list(TaskClass).index):
        if not task_class.is_generative:
            continue
        route = policy.resolve(task_class, params)
        if route.provider not in CLAUDE_PROVIDERS:
            continue
        targets.setdefault((route.provider, route.model_id, route.region), []).append(task_class)
    routers: dict[ModelProvider, ModelRouter] = {}
    findings: list[Finding] = []
    for (provider, model_id, _region), task_classes in targets.items():
        routes = tuple(task_class.value for task_class in task_classes)
        try:
            if provider not in routers:
                routers[provider] = build_router(policy, provider)
            response = await routers[provider].generate_structured(
                task_classes[0], _PROMPT, ProbeAnswer, params
            )
        except DomainError as error:
            findings.append(Finding(routes, provider.value, model_id, _outcome(error)))
            continue
        usage = response.usage
        cost = pricing.structured_cost(model_id, usage.input_tokens, usage.output_tokens)
        findings.append(
            Finding(
                routes,
                provider.value,
                model_id,
                ACCEPTED,
                usage.input_tokens,
                usage.output_tokens,
                cost,
            )
        )
    return findings


def _outcome(error: DomainError) -> str:
    """`refused` for a refusal of the request or the caller, `failed` otherwise, with the reason."""
    kind = REFUSED if isinstance(error, ModelRequestRejected | ModelAccessDenied) else "failed"
    return f"{kind} ({type(error).__name__}: {error})"


def _tokens(count: int | None) -> str:
    return "-" if count is None else str(count)


def _cost(finding: Finding) -> str:
    if finding.outcome != ACCEPTED:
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
    """One line on what the run cost: the calls accepted, the tokens billed, the priced total."""
    accepted = [finding for finding in findings if finding.outcome == ACCEPTED]
    input_tokens = sum(finding.input_tokens or 0 for finding in accepted)
    output_tokens = sum(finding.output_tokens or 0 for finding in accepted)
    unpriced = sum(1 for finding in accepted if finding.cost_usd is None)
    total = sum(finding.cost_usd or 0.0 for finding in accepted)
    priced = f"${total:.6f} priced" + (f", {unpriced} not priced" if unpriced else "")
    return (
        f"{len(accepted)} of {len(findings)} calls accepted and billed, {input_tokens} input and "
        f"{output_tokens} output tokens; {priced}."
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Call each Claude target once and print the table. Exits 1 unless every call was accepted."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0] if __doc__ else None)
    parser.add_argument(
        "--routing-file", type=Path, help="The routing file to read. Default: models.routing_file"
    )
    parser.add_argument(
        "--env-file", type=Path, help="The .env to read settings from. Default: this checkout's"
    )
    arguments = parser.parse_args(argv)
    settings = load_settings(env_file=arguments.env_file)
    routing_file: Path = arguments.routing_file or settings.models.routing_file
    policy = RoutingPolicy.load(routing_file)
    pricing = ModelPricing.load(routing_file.parent / PRICING_FILE_NAME)
    print(
        f"Routing file {routing_file}, priced from {pricing.source} "
        f"(DEBATE_ENV={settings.environment.value})."
    )
    print()
    findings = asyncio.run(run_first_call(policy, pricing, settings_router_builder(settings)))
    if not findings:
        print(f"{routing_file} routes no generative task class to a Claude provider.")
        return 1
    print(render_table(findings))
    print()
    print(render_totals(findings))
    return 0 if all(finding.outcome == ACCEPTED for finding in findings) else 1


if __name__ == "__main__":
    sys.exit(main())
