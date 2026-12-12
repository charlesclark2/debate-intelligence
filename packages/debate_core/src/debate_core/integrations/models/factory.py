"""Which `ModelRouter` a run gets, decided by settings and the model mode, never by code.

A composition root (the CLI's container, an eval runner, the shared `model_router` pytest fixture)
calls :func:`build_model_router` and gets a router typed as the port. Two inputs decide which, and
each has exactly one control (v1-e05-t03-fake-replay-models, ac5):

| `models.provider` | Mode (`--model-mode`, else `DEBATE_MODEL_MODE`, else replay) | Router |
|---|---|---|
| `fake` | not read | `FakeModelRouter`, over the committed fixtures |
| `bedrock` | `replay` | `RecordReplayModelRouter` serving cassettes, holding no real router |
| `bedrock` | `record` | the same, recording the real router's calls; refused when `CI=true` |
| `bedrock` | `live` | the same, passing the real router's calls through |

The `test` profile sets `fake`; dev and prod leave the default, `bedrock`, so an unconfigured run of
either replays and reaches no model. For a real provider the routing file is loaded and validated
first (:meth:`~debate_core.integrations.models.routing_policy.RoutingPolicy.from_settings`), so a
bad file fails before any router exists.

The real router is the Bedrock adapter (`v1-e05-t02-bedrock-adapter`). This module may not import
it, because nothing in `debate_core.integrations.models` may depend on the AWS SDK, so a
composition root passes it in, bound to the prompt registry that renders its prompts
(v1-e05-t04-prompt-registry): `real_router=bedrock_router_factory(registry)`, from
`debate_core.integrations.bedrock`.
Without one, record and live fail with a configuration error naming `models.provider`. Nothing here
falls back to a real model, or from one mode to another.

## One router per provider (v1-e05-t23)

A routing file may route its generative classes to Claude Platform on AWS (`claude_platform_aws`) or
the first-party Claude API (`anthropic_api`) while embeddings and rerank stay on Bedrock. `real_router`
is then a mapping, one factory per provider; a single factory is Bedrock's, as every composition root
passed before. Only the providers the file routes to are built, so a Bedrock-only file never imports
the Claude SDK, and a provider the file names with no factory for it is refused before any router is
built. With more than one, a
:class:`~debate_core.integrations.models.provider_dispatch.ProviderDispatchRouter` sends each call to
its route's provider, inside the wrappers below, so they wrap every provider's calls alike.

## A prompt's own route (v1-e09-t12)

A routing file's `prompt_routes` give a prompt a route of its own. Its real routers are built over the
policy :meth:`~debate_core.integrations.models.routing_policy.RoutingPolicy.for_prompt` gives it, and a
:class:`~debate_core.integrations.models.provider_dispatch.PromptRouteRouter` sends that prompt's calls
to them and every other call to the class routes' routers, inside the same wrappers. The budget guard's
pricer prices the route that answers. A file with no prompt routes builds exactly what it built before.

## Usage and budgets (v1-e05-t07-usage-telemetry)

In record and live mode the real router is wrapped before the record-and-replay router holds it::

    RecordReplayModelRouter( BudgetGuard( UsageRecordingRouter( real router ) ) )

so every real call is logged to `<data_dir>/usage/YYYY-MM-DD.jsonl`, priced from the
`model_pricing.yaml` beside the routing file, and refused beforehand when it could take the run, the
day or the calendar month in America/Chicago past `models.budget_usd_per_run`,
`models.budget_usd_daily` or `models.budget_usd_monthly` (the month v1-e05-t15), or the month past
what it has accrued by the day, `models.budget_usd_monthly` x d / N (v1-e05-t22), with
`models.budget_usd_daily` the day's backstop. The guard is left out when none is set. Replay
serves cassettes and the fake answers from fixtures: neither costs anything, and neither is wrapped.

A router's calls count against the :class:`~debate_core.application.budget.BudgetRun` it is given,
which its usage records name. A command is one run (v1-e08-t17): its composition root gives every
router it builds the same run, so all their calls are held to one per-run limit. A call of this
function given no run is a run of its own.

## A route standing in for another (v1-e32-t43)

`stand_ins` maps a task class to another route of the same file that answers its calls for this run:
the policy is changed once, before the real router and the budget guard's pricer are given it, so the
calls go to that route's model and the guard prices that model's ceiling. The prompt keeps the task
class it declares. Replay and the fake read no route, so they ignore it.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

from debate_core.application.budget import BudgetGuard, BudgetLimits, BudgetRun
from debate_core.application.ports.model_router import ModelRouter
from debate_core.application.ports.providers import Clock
from debate_core.application.settings import ConfigurationError, Settings, find_repository_root
from debate_core.domain.model_contracts import ModelProvider, TaskClass
from debate_core.integrations.models.fake_router import DEFAULT_FIXTURE_DIRECTORY, FakeModelRouter
from debate_core.integrations.models.model_mode import ModelMode, resolve_model_mode
from debate_core.integrations.models.provider_dispatch import PromptRouteRouter, ProviderDispatchRouter
from debate_core.integrations.models.record_replay import (
    DEFAULT_CASSETTE_DIRECTORY,
    RecordReplayModelRouter,
    refuse_recording_in_ci,
)
from debate_core.integrations.models.routing_policy import RoutingPolicy
from debate_core.integrations.models.usage import PRICING_FILE_NAME, ModelPricing, UsageLog
from debate_core.integrations.models.usage_router import RoutePricing, UsageRecordingRouter

__all__ = ["RealRouterFactory", "RealRouters", "budget_limits", "build_model_router"]


class RealRouterFactory(Protocol):
    """Builds the real router for a validated routing policy: `bedrock_router_factory(registry)`.

    `aws_profile` is `models.aws_profile`, the profile every call the router makes is signed with
    (v1-e05-t08). It is passed here, from the settings, so that no composition root can leave it out
    and have the router signed with whatever `AWS_PROFILE` the shell holds.
    """

    def __call__(self, policy: RoutingPolicy, *, aws_profile: str | None) -> ModelRouter:
        """The router for `policy`, signed with `aws_profile`."""
        ...


type RealRouters = RealRouterFactory | Mapping[ModelProvider, RealRouterFactory]
"""What a composition root passes as `real_router`: Bedrock's factory alone, or one factory per provider."""


def build_model_router(
    settings: Settings,
    *,
    mode: str | ModelMode | None = None,
    environ: Mapping[str, str] | None = None,
    real_router: RealRouters | None = None,
    repository_root: Path | None = None,
    fixture_dir: Path | None = None,
    cassette_dir: Path | None = None,
    clock: Clock | None = None,
    run: BudgetRun | None = None,
    pricing_file: Path | None = None,
    usage_log: UsageLog | None = None,
    stand_ins: Mapping[TaskClass, TaskClass] | None = None,
) -> ModelRouter:
    """The router `settings` and the model mode select.

    `mode` is the `--model-mode` option's value when the program has one (`None` when it was not
    given); `environ` is where `DEBATE_MODEL_MODE` and `CI` are read, the process environment by
    default. `fixture_dir` and `cassette_dir` default to the committed directories under
    `repository_root`, itself the checkout around the working directory by default. `clock` dates
    the fake's responses and the usage records, and says which day the budget is in.

    In record and live mode, `run` is the budget run the router's calls count against and its usage
    records name (a new one by default; every router built for one command is given the same one),
    `pricing_file` is `model_pricing.yaml` beside the routing file by default, and `usage_log` is
    `<data_dir>/usage` by default. `stand_ins` names, by task class, the route that answers its calls.
    `real_router` is Bedrock's factory, or a mapping of one factory per provider (v1-e05-t23).

    Raises :class:`~debate_core.application.ports.model_router.RoutingConfigError` for a bad
    routing file, :class:`~debate_core.integrations.models.errors.ModelModeError` for a bad mode,
    :class:`~debate_core.integrations.models.errors.RecordingRefusedError` for record mode in CI,
    and `ConfigurationError` when record or live has no real router to call.
    """
    if settings.models.provider is ModelProvider.FAKE:
        directory = fixture_dir or _committed(DEFAULT_FIXTURE_DIRECTORY, repository_root)
        return FakeModelRouter(directory, clock=clock)

    policy = RoutingPolicy.from_settings(settings)
    for for_class, route in (stand_ins or {}).items():
        policy = policy.standing_in(route, for_class=for_class)
    model_mode = resolve_model_mode(mode, environ=environ)
    cassettes = cassette_dir or _committed(DEFAULT_CASSETTE_DIRECTORY, repository_root)
    if model_mode is ModelMode.REPLAY:
        return RecordReplayModelRouter(None, mode=ModelMode.REPLAY, cassette_dir=cassettes)
    if model_mode is ModelMode.RECORD:
        refuse_recording_in_ci(environ)
    if real_router is None:
        raise ConfigurationError(
            f"{model_mode.value} mode needs the {settings.models.provider.value} model router passed in as "
            "real_router (debate_core.integrations.bedrock.bedrock_router_factory), and none was; replay, "
            "or set models.provider to fake",
            field="models.provider",
        )
    clock = clock or _UtcClock()
    run = run or BudgetRun()
    pricing = ModelPricing.load(pricing_file or settings.models.routing_file.parent / PRICING_FILE_NAME)
    log = usage_log or UsageLog.for_data_dir(settings.storage.data_dir)
    real: ModelRouter = UsageRecordingRouter(
        _routed(policy, real_router, aws_profile=settings.models.aws_profile, mode=model_mode),
        log=log,
        pricing=pricing,
        run_id=run.run_id,
        clock=clock,
    )
    limits = budget_limits(settings)
    if limits.enforced:
        real = BudgetGuard(
            real,
            limits=limits,
            pricer=RoutePricing(policy, pricing),
            ledger=log,
            run=run,
            clock=clock,
            local_zone=log.local_zone,
        )
    return RecordReplayModelRouter(real, mode=model_mode, cassette_dir=cassettes, environ=environ)


def _routed(
    policy: RoutingPolicy, real_router: RealRouters, *, aws_profile: str | None, mode: ModelMode
) -> ModelRouter:
    """The real router for `policy`: one provider's, or a dispatcher over each provider it routes to.

    Every provider the policy routes to needs a factory, checked before any is called; a factory for a
    provider the policy does not name is never called. A prompt with a route of its own gets routers of
    its own, built over the policy it resolves under (v1-e09-t12).
    """
    factories: Mapping[ModelProvider, RealRouterFactory] = (
        real_router if isinstance(real_router, Mapping) else {ModelProvider.BEDROCK: real_router}
    )
    missing = sorted(policy.providers - factories.keys())
    if missing:
        unrouted = ", ".join(
            [
                f"{task_class.value} to {route.provider.value}"
                for task_class, route in sorted(policy.routes.items())
                if route.provider in missing
            ]
            + [
                f"prompt {prompt_id} to {route.provider.value}"
                for prompt_id, route in sorted(policy.prompt_routes.items())
                if route.provider in missing
            ]
        )
        names = ", ".join(provider.value for provider in missing)
        raise ConfigurationError(
            f"{mode.value} mode routes {unrouted}, and no {names} "
            "router was passed in as real_router; route those classes to a provider this program wires, "
            "or replay",
            field="models.routing_file",
        )
    classes = _by_provider(policy.class_policy, factories, aws_profile=aws_profile)
    if not policy.prompt_routes:
        return classes
    prompts = {
        prompt_id: _by_provider(policy.for_prompt(prompt_id), factories, aws_profile=aws_profile)
        for prompt_id in sorted(policy.prompt_routes)
    }
    return PromptRouteRouter(classes, prompts)


def _by_provider(
    policy: RoutingPolicy, factories: Mapping[ModelProvider, RealRouterFactory], *, aws_profile: str | None
) -> ModelRouter:
    """One provider's router for `policy`, or a dispatcher over each provider it routes a class to."""
    routers = {
        provider: factories[provider](policy, aws_profile=aws_profile)
        for provider in sorted(policy.providers)
    }
    if len(routers) == 1:
        (only,) = routers.values()
        return only
    return ProviderDispatchRouter(policy, routers)


def budget_limits(settings: Settings) -> BudgetLimits:
    """The limits `settings` set on model spend: `models.budget_usd_per_run`, `_daily` and `_monthly`."""
    return BudgetLimits(
        per_run_usd=settings.models.budget_usd_per_run,
        per_day_usd=settings.models.budget_usd_daily,
        per_month_usd=settings.models.budget_usd_monthly,
    )


class _UtcClock:
    """Now, in UTC: the clock a record and the budget's day are read from when none is passed."""

    def now(self) -> datetime:
        return datetime.now(UTC)


def _committed(relative: Path, repository_root: Path | None) -> Path:
    """`relative` under the repository root, or a `ConfigurationError` outside a checkout."""
    root = repository_root or find_repository_root()
    if root is None:
        raise ConfigurationError(
            f"{relative} is read from a source checkout, and this run is not in one; pass its directory",
            field="models.provider",
        )
    return root / relative
