"""The model-routing policy: which model answers each task class, as data rather than code.

Application code names a :class:`~debate_core.domain.model_contracts.TaskClass` ("this is
high-volume classification") and never a model id. What a class resolves to lives in a YAML file
this module reads and validates, so upgrading a model is a configuration change rather than a
search-and-replace across the platform (architecture proposal §10, ADR-0005). A routing file looks
like this::

    version: 1
    routes:
      complex_reasoning:
        provider: bedrock
        model_id: anthropic.claude-sonnet-5-5
        inference_profile: us.anthropic.claude-sonnet-5-5
        region: us-east-1
        max_tokens: 8192
        timeout_seconds: 300
        effort: high          # optional; Converse's outputConfig.effort
        max_attempts: 3       # optional; attempts for a throttled or unavailable call

Identifiers live only in `config/model_routing.*.yaml`: the example file, which is the default
and the template, and one file per environment (`v1-e01-t09-dev-prerelease-channel`). Which one a
run reads is the `models.routing_file` setting, so :meth:`RoutingPolicy.from_settings` is how a
composition root loads it.

## Validated once, when the file loads

A key that is not a task class, a missing `model_id`, a temperature outside 0.0 to 1.0, an effort
that is not one of the five levels, a stray field, an inference profile that belongs to a different
model, a Bedrock route with no region, a sampling field or effort on a scoring route, and on a
Claude route (`claude_platform_aws`, `anthropic_api`, v1-e05-t23) an inference profile, a
temperature, an `anthropic.`-prefixed or non-Claude model id, a missing `max_tokens`, a region on
`anthropic_api` or none on `claude_platform_aws`, or a scoring class: each is refused by
:meth:`RoutingPolicy.load` with a
:class:`~debate_core.application.ports.model_router.RoutingConfigError` naming the key. A file
that cannot load cannot start anything, and the alternative is finding the typo halfway through a
run that has already spent money.

## A prompt's own route (v1-e09-t12)

`prompt_routes` gives one prompt a route of its own, which answers that prompt's calls whatever task
class it declares, while every other prompt of the class keeps the class's route::

    prompt_routes:
      card.select:
        provider: anthropic_api
        model_id: claude-sonnet-5-5
        max_tokens: 16384
        timeout_seconds: 600
        effort: medium

The coach's hybrid (the PM's ruling of 2026-12-12) selects passages on Sonnet 5.5 and marks them up and
repairs on Sonnet 4.6, all three prompts declaring `complex_reasoning`. A prompt route is checked as a
generative route and named by its key in a refusal. It is read only where a call's route is decided:
:meth:`RoutingPolicy.for_prompt` gives the policy a call of that prompt resolves under, in which the
prompt's route answers every generative class, and the model router factory builds the prompt's real
router over it, so every real router still resolves by task class alone.

A `model.repair` call goes on the route of the call it repairs when that prompt has a route of its own
(:func:`routed_prompt_id`, v1-e09-t16): card.select's repair is answered by card.select's model. Any other
repair takes `model.repair`'s own prompt route when the file gives one, else the class's.

## Resolving a call

:meth:`RoutingPolicy.resolve` merges a call's :class:`~debate_core.domain.model_contracts.ModelParams`
over its route's defaults, field by field, into the
:class:`~debate_core.domain.model_contracts.ResolvedRoute` an adapter sends and every response
reports. A class with no route is refused rather than sent to another class's model.

History: `v1-e02-t05-settings-config` wrote the first schema and loader, as
`debate_core.application.routing_config`; `v1-e05-t01-model-router-port` moved them here and added
the provider, inference profile, region, timeout and resolution; `v1-e05-t02-bedrock-adapter` added
`effort`, `max_attempts` and `dimensions`; `v1-e05-t23-claude-platform-on-aws-provider` added the two
Claude providers, so one file may route its generative classes to Claude Platform on AWS or the
first-party Claude API while embeddings and rerank stay on Bedrock.
"""

from __future__ import annotations

import re
from collections.abc import Collection
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from debate_core.application.ports.model_router import RoutingConfigError
from debate_core.application.settings import Settings
from debate_core.application.structured_output import ASKS_AGAIN, route_owner_id
from debate_core.domain.model_contracts import (
    MAX_OUTPUT_TOKENS,
    MAX_TEMPERATURE,
    MAX_TIMEOUT_SECONDS,
    MIN_TEMPERATURE,
    Effort,
    ModelParams,
    ModelPrompt,
    ModelProvider,
    ResolvedRoute,
    TaskClass,
)

__all__ = [
    "CLAUDE_PROVIDERS",
    "DEFAULT_MAX_ATTEMPTS",
    "MAX_ATTEMPTS_CEILING",
    "ROUTING_SCHEMA_VERSION",
    "ModelRoute",
    "RoutingFileFinding",
    "RoutingPolicy",
    "check_routing_file",
    "routed_prompt_id",
]

ROUTING_SCHEMA_VERSION = 1
"""Version of the routing file's own shape. Bumped only by a change that breaks existing files."""

DEFAULT_MAX_ATTEMPTS = 3
"""Attempts a call gets when its route names none, the first included (v1-e05-t02-bedrock-adapter)."""

MAX_ATTEMPTS_CEILING = 8
"""Most attempts a route may ask for. Every attempt of a throttled call is a wait, and past this the
right answer is a lower rate, not a longer queue."""

_GENERATIVE_ONLY_FIELDS = ("temperature", "max_tokens", "effort")
"""Route fields that only mean something to a call that generates output."""

_ARN_PREFIX = "arn:"

CLAUDE_PROVIDERS = frozenset({ModelProvider.CLAUDE_PLATFORM_AWS, ModelProvider.ANTHROPIC_API})
"""The providers that answer on Anthropic's own Messages API (v1-e05-t23): generative calls only, by a
bare Claude model id, with no inference profile."""

_CLAUDE_MODEL_PREFIX = "claude-"

_PROMPT_ID = re.compile(r"[a-z0-9_-]+(\.[a-z0-9_-]+)+")
"""A prompt id as the registry's files name one: lower-case words joined by dots, `card.select`."""


class ModelRoute(BaseModel):
    """What one task class routes to, and the parameters a call gets unless it overrides them.

    `temperature` and `max_tokens` are optional. A scoring class (embeddings, rerank) has neither,
    and the current Claude models reject any temperature but their default, so their routes leave
    it unset; a value is validated whenever it is present.
    """

    model_config = ConfigDict(
        extra="forbid",
        frozen=True,
        validate_default=True,
        # `model_id` is this domain's own term (architecture proposal §10), not an intrusion into
        # Pydantic's reserved `model_` namespace.
        protected_namespaces=(),
    )

    provider: ModelProvider = Field(description="Who answers calls on this route.")
    model_id: str = Field(
        min_length=1,
        description="The provider's identifier of the foundation model, e.g. a Bedrock model id.",
    )
    inference_profile: str | None = Field(
        default=None,
        min_length=1,
        description=(
            "Inference profile to call the model through: a system profile id such as "
            "`us.<model_id>`, or an application profile's ARN. Unset calls the model in-region."
        ),
    )
    region: str | None = Field(
        default=None,
        min_length=1,
        description=(
            "Region the call is sent to. Required for Bedrock and Claude Platform on AWS; refused for "
            "the first-party Claude API, which has none."
        ),
    )
    temperature: float | None = Field(
        default=None,
        ge=MIN_TEMPERATURE,
        le=MAX_TEMPERATURE,
        description="Default sampling temperature; unset sends none, so the model's default applies.",
    )
    max_tokens: int | None = Field(
        default=None, ge=1, le=MAX_OUTPUT_TOKENS, description="Default output cap for a generative call."
    )
    timeout_seconds: float = Field(
        gt=0, le=MAX_TIMEOUT_SECONDS, description="Default wall-clock limit for a call, in seconds."
    )
    effort: Effort | None = Field(
        default=None,
        description="Default effort of a generative call; unset sends none, so the model's default applies.",
    )
    max_attempts: int = Field(
        default=DEFAULT_MAX_ATTEMPTS,
        ge=1,
        le=MAX_ATTEMPTS_CEILING,
        description=(
            "Attempts a call gets when the provider throttles it or is briefly unavailable, the first "
            "included. A refused or invalid request is never retried, whatever this says."
        ),
    )
    dimensions: int | None = Field(
        default=None,
        gt=0,
        description="Length of the vectors an embeddings route asks for; unset takes the model's default.",
    )

    @model_validator(mode="after")
    def _check_route(self) -> Self:
        if self.provider is ModelProvider.FAKE:
            raise ValueError(
                "provider 'fake' cannot be routed to; offline routers are chosen by settings, not by "
                "the routing file"
            )
        if self.provider is ModelProvider.BEDROCK and self.region is None:
            raise ValueError("region is required for a bedrock route")
        if self.provider in CLAUDE_PROVIDERS:
            self._check_claude_route()
        profile = self.inference_profile
        is_system_profile = profile is not None and not profile.startswith(_ARN_PREFIX)
        if is_system_profile and not str(profile).endswith(f".{self.model_id}"):
            raise ValueError(
                f"inference_profile {profile!r} is not a profile of model_id {self.model_id!r}; "
                f"a system profile is named <geography>.{self.model_id}"
            )
        return self

    def _check_claude_route(self) -> None:
        """The rules of a route on Anthropic's own API: Claude Platform on AWS or the first-party API.

        Bedrock's spellings are refused rather than translated: an `anthropic.` id or an inference
        profile on one of these routes means the line was copied from a Bedrock route, and the call
        would fail at the provider after the run had started.
        """
        provider = self.provider.value
        if self.provider is ModelProvider.CLAUDE_PLATFORM_AWS and self.region is None:
            raise ValueError("region is required for a claude_platform_aws route")
        if self.provider is ModelProvider.ANTHROPIC_API and self.region is not None:
            raise ValueError(
                "an anthropic_api route takes no region; the first-party API has none to send to"
            )
        if self.inference_profile is not None:
            raise ValueError(f"a {provider} route takes no inference_profile; that is Bedrock's")
        if self.temperature is not None:
            raise ValueError(
                f"a {provider} route takes no temperature: the Messages API version the SDK sends refuses "
                "one on every model"
            )
        if not self.model_id.startswith(_CLAUDE_MODEL_PREFIX):
            raise ValueError(
                f"a {provider} route names a bare Claude model id such as claude-sonnet-5-5, not "
                f"{self.model_id!r}; Bedrock's ids carry an anthropic. prefix, these do not"
            )


class RoutingPolicy(BaseModel):
    """A whole routing file: every task class it routes, and how a call on each is resolved."""

    model_config = ConfigDict(extra="forbid", frozen=True, validate_default=True, protected_namespaces=())

    version: int = Field(
        default=ROUTING_SCHEMA_VERSION, ge=1, description="Schema version of this routing file."
    )
    routes: dict[TaskClass, ModelRoute] = Field(
        description="One entry per task class this file routes. Unknown keys are rejected."
    )
    prompt_routes: dict[str, ModelRoute] = Field(
        default_factory=dict,
        description=(
            "Routes of single prompts, by prompt id: each answers its prompt's calls in place of the "
            "class's route (v1-e09-t12)."
        ),
    )

    @model_validator(mode="after")
    def _check_routes(self) -> Self:
        if not self.routes:
            raise ValueError("routes must name at least one task class")
        for task_class, route in self.routes.items():
            if route.provider in CLAUDE_PROVIDERS:
                if not task_class.is_generative:
                    raise ValueError(
                        f"routes.{task_class.value}: a {task_class.value} call cannot route to "
                        f"{route.provider.value}, which answers generative calls only; route it to bedrock"
                    )
                if route.max_tokens is None:
                    raise ValueError(
                        f"routes.{task_class.value}: max_tokens is required for a {route.provider.value} "
                        "route; the Messages API refuses a call without one"
                    )
            if not task_class.is_generative:
                for name in _GENERATIVE_ONLY_FIELDS:
                    if getattr(route, name) is not None:
                        raise ValueError(
                            f"routes.{task_class.value}.{name}: a {task_class.value} call does not "
                            f"generate output, so it takes no {name}"
                        )
            if task_class is not TaskClass.EMBEDDINGS and route.dimensions is not None:
                raise ValueError(
                    f"routes.{task_class.value}.dimensions: only an embeddings route returns vectors"
                )
        if self.prompt_routes and not any(task_class.is_generative for task_class in self.routes):
            raise ValueError(
                "prompt_routes: this file routes no generative task class, so no prompt's route has a call "
                "to answer"
            )
        for prompt_id, route in self.prompt_routes.items():
            _check_prompt_route(prompt_id, route)
        return self

    @classmethod
    def load(cls, path: Path) -> Self:
        """Read and validate the routing file at `path`.

        Raises :class:`RoutingConfigError`, naming the file and, where the failure is about one
        entry, the offending key, if the file is missing, is not YAML, or does not match the schema.
        """
        source = str(path)
        try:
            text = path.read_text(encoding="utf-8")
        except FileNotFoundError as error:
            raise RoutingConfigError(f"model-routing file not found: {path}", source=source) from error
        except OSError as error:
            raise RoutingConfigError(f"could not read {path}: {error}", source=source) from error

        try:
            # safe_load, not load: a routing file is data, and nothing in it should be able to
            # construct a Python object.
            document: Any = yaml.safe_load(text)
        except yaml.YAMLError as error:
            raise RoutingConfigError(f"{path} is not valid YAML: {error}", source=source) from error

        if document is None:
            raise RoutingConfigError(f"{path} is empty", source=source)
        if not isinstance(document, dict):
            raise RoutingConfigError(
                f"{path} must contain a mapping with a `routes` key, not a {type(document).__name__}",
                source=source,
            )

        try:
            return cls.model_validate(document)
        except ValidationError as error:
            raise RoutingConfigError(
                _describe(error, path), source=source, field=_first_field(error)
            ) from error

    @classmethod
    def from_settings(cls, settings: Settings) -> Self:
        """Load the routing file the run's settings name (`models.routing_file`)."""
        return cls.load(settings.models.routing_file)

    @property
    def providers(self) -> frozenset[ModelProvider]:
        """The providers this file routes some task class or prompt to: the real routers a run needs
        (v1-e05-t23; prompt routes v1-e09-t12)."""
        return frozenset(route.provider for route in (*self.routes.values(), *self.prompt_routes.values()))

    def for_prompt(self, prompt_id: str) -> Self:
        """The policy a call of `prompt_id` is resolved under (v1-e09-t12).

        With a route of its own, that route answers every generative class this file routes, and the
        scoring classes, which no prompt calls, are left out. Without one, this policy with no prompt
        routes. Either way the result has no prompt routes, so a router built over it resolves by task
        class alone.
        """
        route = self.prompt_routes.get(prompt_id)
        if route is None:
            return self.class_policy
        routes = {task_class: route for task_class in self.routes if task_class.is_generative}
        return self.model_copy(update={"routes": routes, "prompt_routes": {}})

    @property
    def class_policy(self) -> Self:
        """This policy without its prompt routes: what a prompt with no route of its own resolves under."""
        return self.model_copy(update={"prompt_routes": {}}) if self.prompt_routes else self

    @property
    def routed_task_classes(self) -> frozenset[TaskClass]:
        """The task classes this file has a route for."""
        return frozenset(self.routes)

    @property
    def unrouted_task_classes(self) -> frozenset[TaskClass]:
        """Task classes with no route here; calling one of them fails rather than guesses."""
        return frozenset(TaskClass) - self.routed_task_classes

    def route_for(self, task_class: TaskClass) -> ModelRoute:
        """The route for `task_class`, or a failure that names the missing key.

        Never falls back to another class's model. A silent fallback would mean a cheap
        classification billed at a reasoning model's rate, or a reasoning task answered by the
        cheap model with nobody noticing until the output is wrong.
        """
        route = self.routes.get(task_class)
        if route is None:
            routed = ", ".join(sorted(member.value for member in self.routed_task_classes))
            raise RoutingConfigError(
                f"no route for task class {task_class.value!r}; this file routes {routed}",
                field=f"routes.{task_class.value}",
            )
        return route

    def standing_in(self, route: TaskClass, *, for_class: TaskClass) -> Self:
        """This policy with `route`'s model and settings answering calls of `for_class` (`v1-e32-t43`).

        How one evaluation measures a prompt on another route the file defines without changing the task
        class the prompt declares. Both must be generative classes this file routes; a failure names the
        missing or wrong key.
        """
        for one in (route, for_class):
            if not one.is_generative:
                raise RoutingConfigError(
                    f"only a generative route can stand in for another, and {one.value!r} is not one",
                    field=f"routes.{one.value}",
                )
        self.route_for(for_class)
        return self.model_copy(update={"routes": {**self.routes, for_class: self.route_for(route)}})

    def resolve(self, task_class: TaskClass, params: ModelParams | None = None) -> ResolvedRoute:
        """The route a call on `task_class` takes, with `params` merged over the route's defaults.

        A field `params` leaves unset keeps the route's value; a set field replaces it. Raises
        `ValueError` for a sampling override on a class that does not generate output, which is a
        caller's mistake rather than the file's.
        """
        overrides = params if params is not None else ModelParams()
        if not task_class.is_generative and any(
            getattr(overrides, name) is not None for name in _GENERATIVE_ONLY_FIELDS
        ):
            raise ValueError(f"a {task_class.value} call takes no temperature, max_tokens or effort")
        route = self.route_for(task_class)
        return ResolvedRoute(
            task_class=task_class,
            provider=route.provider,
            model_id=route.model_id,
            inference_profile=route.inference_profile,
            region=route.region,
            temperature=overrides.temperature if overrides.temperature is not None else route.temperature,
            max_tokens=overrides.max_tokens if overrides.max_tokens is not None else route.max_tokens,
            timeout_seconds=(
                overrides.timeout_seconds if overrides.timeout_seconds is not None else route.timeout_seconds
            ),
            effort=overrides.effort if overrides.effort is not None else route.effort,
        )


@dataclass(frozen=True, slots=True)
class RoutingFileFinding:
    """Whether the routing file the settings name loads: what `doctor --routing-file` reports (v1-e05-t09).

    One that loads lists the task classes it routes. One that does not carries the
    :class:`RoutingConfigError` every command that reads settings would stop with: its message,
    which names the file, and the offending key, when the failure is about one entry.
    """

    routing_file: str
    """The file, as the settings name it (`models.routing_file`)."""
    loads: bool
    routes: tuple[str, ...] = ()
    """The task classes the file routes, sorted; none when it does not load."""
    field: str | None = None
    """The offending key, dotted as it appears in the file, when the failure is about one entry."""
    problem: str | None = None
    """Why it does not load, in the words of the refusal; `None` when it loads."""

    @classmethod
    def refused(cls, error: RoutingConfigError) -> Self:
        """The finding for a routing file that `error` refused."""
        return cls(
            routing_file=error.source or "(unknown)", loads=False, field=error.field, problem=str(error)
        )

    def as_json(self) -> dict[str, object]:
        """The finding as `doctor --json` reports it."""
        return {
            "routing_file": self.routing_file,
            "loads": self.loads,
            "routes": list(self.routes),
            "field": self.field,
            "problem": self.problem,
        }


def check_routing_file(path: Path) -> RoutingFileFinding:
    """Load the routing file at `path` and say whether it loads, never raising for a bad file."""
    try:
        policy = RoutingPolicy.load(path)
    except RoutingConfigError as error:
        return RoutingFileFinding.refused(error)
    return RoutingFileFinding(
        routing_file=str(path),
        loads=True,
        routes=tuple(sorted(task_class.value for task_class in policy.routed_task_classes)),
    )


def routed_prompt_id(prompt: ModelPrompt, prompt_routes: Collection[str]) -> str:
    """The prompt id whose route a call of `prompt` takes, given the ids that have one (v1-e09-t16).

    A call's own, except a `model.repair` call whose failed prompt has a route of its own: that prompt's,
    so a repair is answered by the model of the call it repairs. A prompt that asks another's request once
    more goes on that prompt's route in the same way (v1-e09-t58). The router a call is sent to and the
    budget guard's pricer both read it, so the route that answers is the route that is priced.
    """
    owner = route_owner_id(prompt)
    if owner is not None and owner in prompt_routes:
        return owner
    return prompt.prompt_id


def _check_prompt_route(prompt_id: str, route: ModelRoute) -> None:
    """The rules a generative class's route keeps, for a prompt's route, named by its key."""
    where = f"prompt_routes.{prompt_id}"
    if not _PROMPT_ID.fullmatch(prompt_id):
        raise ValueError(
            f"{where}: {prompt_id!r} is not a prompt id, which is words joined by dots: card.select"
        )
    if prompt_id in ASKS_AGAIN:
        raise ValueError(
            f"{where}: {prompt_id} asks {ASKS_AGAIN[prompt_id]}'s request once more, on that prompt's route; "
            "it takes none of its own"
        )
    if route.provider in CLAUDE_PROVIDERS and route.max_tokens is None:
        raise ValueError(
            f"{where}: max_tokens is required for a {route.provider.value} route; the Messages API "
            "refuses a call without one"
        )
    if route.dimensions is not None:
        raise ValueError(f"{where}.dimensions: only an embeddings route returns vectors")


def _describe(error: ValidationError, path: Path) -> str:
    """Pydantic's report, rewritten to name the key in the file rather than a Python location."""
    problems = "; ".join(f"{_dotted(detail['loc'])}: {detail['msg']}" for detail in error.errors())
    return f"{path} is not a valid model-routing file: {problems}"


def _first_field(error: ValidationError) -> str | None:
    """The first offending key, dotted, for a caller that wants to point at one line."""
    details = error.errors()
    return _dotted(details[0]["loc"]) if details else None


def _dotted(location: tuple[Any, ...]) -> str:
    """A Pydantic error location as the path through the YAML document: `routes.high_volume`.

    Pydantic appends `[key]` when the invalid thing is a mapping key rather than its value. That
    is true but not useful to someone reading an error about their YAML file, where the key *is*
    the line, so it is dropped.
    """
    parts = [str(part) for part in location if str(part) != "[key]"]
    return ".".join(parts) or "(document)"
