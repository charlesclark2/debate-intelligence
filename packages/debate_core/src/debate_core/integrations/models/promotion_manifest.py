"""The promotion manifest: `config/promoted.yaml` pins what production runs (v1-e09-t04).

For each task class the prod routing file routes, the manifest records the model it is routed to and
every prompt version a call site sends on it::

    format: 1
    task_classes:
      complex_reasoning:
        model_id: anthropic.claude-sonnet-4-6
        max_tokens: 16384
        prompts:
          card.select: 1.0.0
        golden_evaluation:
          harness: card_spans
          prompts: [card.select, card.markup]
          report: tests/evals/baselines/card_spans/<report>.json

A newer released version in `prompts/prompts.lock.json` is not promoted until this file pins it.
`PromptRegistry.get(prompt_id, PROMOTED)`
(:meth:`~debate_core.integrations.models.prompt_registry.PromptRegistry.get`) resolves through it.
The call sites keep their version constants. A unit test ties each constant to the pin here, so a
promotion changes both in one pull request, and the prompt-promotion gate on pull requests into main
compares that promotion's golden evaluation with main's (`scripts/compare_evals.py`,
`docs/runbooks/prompt-promotion.md`).

A class may pin a second version of a prompt for the cuts whose card type is known (`typed_prompts`,
v1-e09-t34), beside the version every other cut runs, and `golden_evaluation.typed_report` then names the
report that measures it::

        typed_prompts:
          card.select: 1.4.0

Both keys are optional, so `format` stays 1. A build released before them refuses a manifest that holds one,
naming the key, and reads one that holds neither as it always did.

A prompt the prod routing file gives a route of its own (`prompt_routes`, v1-e09-t12) is recorded under the
class that pins it, since that route and not the class's answers its calls and their repairs
(v1-e09-t30)::

        prompt_routes:
          card.select:
            provider: anthropic_api
            model_id: claude-sonnet-5-5
            max_tokens: 16384
            effort: high

A prompt that is released so that it can be recorded, and that no production call sends, is named in a list
beside the classes (v1-e09-t46)::

    evaluation_only: [card.extend]

It then needs no pin, and may have none. Every other released prompt must be pinned. The key is optional, as
the two above are.

`golden_evaluation.report` names the committed replay report that measures the promoted state. At a
promotion the head's manifest names the candidate and main's names the baseline.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from pydantic_core import ErrorDetails

from debate_core.application.card_selection import takes_card_type
from debate_core.domain.base import NonEmptyText
from debate_core.domain.model_contracts import Effort, ModelProvider, TaskClass
from debate_core.domain.prompt_spec import PromptId, PromptVersion
from debate_core.evidence.selection_contract import CARD_SELECT_PROMPT_ID
from debate_core.integrations.models.errors import PromptRegistryError
from debate_core.integrations.models.prompt_lock import PromptLock
from debate_core.integrations.models.routing_policy import RoutingPolicy

__all__ = [
    "MANIFEST_FORMAT",
    "PROMOTION_MANIFEST_PATH",
    "GoldenEvaluation",
    "PromotedClass",
    "PromotedPromptRoute",
    "PromotionManifest",
]

PROMOTION_MANIFEST_PATH: Final = Path("config") / "promoted.yaml"
"""Where the manifest is committed, relative to the repository root."""

MANIFEST_FORMAT: Final = 1
"""Version of the manifest's own shape."""


class GoldenEvaluation(BaseModel):
    """The golden evaluation that measures a task class's promoted state."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    harness: Literal["card_spans"]
    """The harness that wrote the report: `card_spans` is v1-e09-t03's card span evaluation."""
    prompts: tuple[PromptId, ...] = Field(min_length=1)
    """The prompts the report is keyed by."""
    report: NonEmptyText
    """The committed replay report, relative to the repository root."""
    typed_report: NonEmptyText | None = None
    """The committed replay report of the class's `typed_prompts`, cut with each golden card's type."""


class PromotedPromptRoute(BaseModel):
    """The route of its own production gives one prompt, in place of its class's (v1-e09-t30)."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    provider: ModelProvider
    """Who answers the prompt's calls. It decides the key and the data handling, so it is recorded; the
    promotion gate shows a report recorded on another provider and does not fail it."""
    model_id: NonEmptyText
    max_tokens: int | None = Field(default=None, gt=0)
    effort: Effort | None = None


class PromotedClass(BaseModel):
    """One task class as production runs it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    model_id: NonEmptyText
    """The model `config/model_routing.prod.yaml` routes the class to."""
    max_tokens: int | None = Field(default=None, gt=0)
    """The route's output cap, for the classes that generate text."""
    prompts: dict[PromptId, PromptVersion] = Field(default_factory=dict[str, str])
    """Each prompt a call site sends on this class, at the version it sends."""
    typed_prompts: dict[PromptId, PromptVersion] = Field(default_factory=dict[str, str])
    """The version of a pinned prompt a call whose card type is known sends in place of its `prompts` pin."""
    prompt_routes: dict[PromptId, PromotedPromptRoute] = Field(default_factory=dict[str, PromotedPromptRoute])
    """Each prompt of the class the prod routing file gives a route of its own, as it routes it."""
    golden_evaluation: GoldenEvaluation | None = None
    """The golden evaluation of this class, when it has one."""


class _ManifestDocument(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    format: Literal[1]
    task_classes: dict[TaskClass, PromotedClass]
    evaluation_only: frozenset[PromptId] = frozenset()


@dataclass(frozen=True, slots=True)
class PromotionManifest:
    """The promoted model and prompt versions of each task class."""

    classes: Mapping[TaskClass, PromotedClass]
    evaluation_only: frozenset[str] = frozenset()
    """The prompts released for an evaluation, which no production call sends and no class pins."""

    @classmethod
    def read(cls, path: Path) -> PromotionManifest:
        """The manifest in `path`; a `PromptRegistryError` naming it when it is not a valid one."""
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise PromptRegistryError(f"{path} could not be read: {error}", source=str(path)) from error
        return cls.parse(text, source=str(path))

    @classmethod
    def parse(cls, text: str, *, source: str = str(PROMOTION_MANIFEST_PATH)) -> PromotionManifest:
        """The manifest in `text`; a `PromptRegistryError` naming `source` when it is not a valid one."""
        try:
            document: Any = yaml.load(text, Loader=_UniqueKeyLoader)
        except yaml.YAMLError as error:
            raise PromptRegistryError(f"{source} is not valid YAML: {error}", source=source) from error
        if not isinstance(document, dict):
            raise PromptRegistryError(
                f"{source} must be a YAML mapping, not {type(document).__name__}", source=source
            )
        try:
            parsed = _ManifestDocument.model_validate(document)
        except ValidationError as error:
            problems = "; ".join(_describe(problem) for problem in error.errors())
            raise PromptRegistryError(f"{source}: {problems}", source=source) from error
        manifest = cls(dict(parsed.task_classes), parsed.evaluation_only)
        problems = manifest._shape_problems()
        if problems:
            raise PromptRegistryError(f"{source}: {'; '.join(problems)}", source=source)
        return manifest

    @property
    def pins(self) -> dict[str, str]:
        """Every pinned prompt and its version, across the classes."""
        return {
            prompt_id: version
            for promoted in self.classes.values()
            for prompt_id, version in promoted.prompts.items()
        }

    @property
    def prompt_routes(self) -> dict[str, PromotedPromptRoute]:
        """Every prompt recorded on a route of its own, across the classes."""
        return {
            prompt_id: route
            for promoted in self.classes.values()
            for prompt_id, route in promoted.prompt_routes.items()
        }

    def version_of(self, prompt_id: str) -> str | None:
        """The promoted version of `prompt_id`, or None when the manifest does not pin it."""
        return self.pins.get(prompt_id)

    def typed_version_of(self, prompt_id: str) -> str | None:
        """The promoted version of `prompt_id` for a known card type, or None when the manifest pins none."""
        for promoted in self.classes.values():
            if prompt_id in promoted.typed_prompts:
                return promoted.typed_prompts[prompt_id]
        return None

    def consistency_problems(self, *, lock: PromptLock, routing: RoutingPolicy) -> tuple[str, ...]:
        """Every way the manifest disagrees with the prompt lock and the prod routing file.

        * Each pin, typed or not, is a released version in the lock, declared for the class it is pinned
          under. A typed pin's version reads a card type.
        * Each prompt the lock holds is pinned, so a call site's prompt is never left unpromoted, or is
          named in `evaluation_only`, which names no prompt the lock does not hold.
        * The classes are exactly the ones `routing` routes, each with the model and `max_tokens` it
          routes them to.
        * The prompts recorded on a route of their own are exactly the ones `routing` gives one, each with
          the provider, model, `max_tokens` and effort it gives.
        """
        problems: list[str] = []
        for task_class, promoted in sorted(self.classes.items()):
            for prompt_id, version in sorted((*promoted.prompts.items(), *promoted.typed_prompts.items())):
                locked = lock.versions.get((prompt_id, version))
                if locked is None:
                    problems.append(
                        f"{prompt_id} {version} is pinned under {task_class.value} but is not a released "
                        "version in prompts/prompts.lock.json"
                    )
                elif locked.task_class is not task_class:
                    problems.append(
                        f"{prompt_id} {version} is pinned under {task_class.value} but its lock entry "
                        f"declares {locked.task_class.value}"
                    )
            problems.extend(
                f"{prompt_id} {version} is pinned as typed under {task_class.value} but reads no card type"
                for prompt_id, version in sorted(promoted.typed_prompts.items())
                if (prompt_id, version) in lock.versions
                and not (prompt_id == CARD_SELECT_PROMPT_ID and takes_card_type(version))
            )
        locked_ids = {prompt_id for prompt_id, _ in lock.versions}
        for prompt_id in sorted(self.evaluation_only - locked_ids):
            problems.append(
                f"{prompt_id} is listed under evaluation_only but prompts/prompts.lock.json holds no version "
                "of it"
            )
        for prompt_id in sorted(locked_ids - self.pins.keys() - self.evaluation_only):
            problems.append(
                f"{prompt_id} is released in prompts/prompts.lock.json but no class pins a version of it, "
                "and evaluation_only does not list it"
            )
        for task_class in sorted(routing.routes.keys() - self.classes.keys()):
            problems.append(f"the routing file routes {task_class.value}, which the manifest does not record")
        for task_class in sorted(self.classes.keys() - routing.routes.keys()):
            problems.append(f"the manifest records {task_class.value}, which the routing file does not route")
        for task_class in sorted(self.classes.keys() & routing.routes.keys()):
            promoted, route = self.classes[task_class], routing.routes[task_class]
            if (promoted.model_id, promoted.max_tokens) != (route.model_id, route.max_tokens):
                problems.append(
                    f"{task_class.value}: the manifest records {promoted.model_id} at max_tokens "
                    f"{promoted.max_tokens}; the routing file routes {route.model_id} at max_tokens "
                    f"{route.max_tokens}"
                )
        problems.extend(self._prompt_route_problems(routing))
        return tuple(problems)

    def _prompt_route_problems(self, routing: RoutingPolicy) -> list[str]:
        problems: list[str] = []
        recorded = self.prompt_routes
        for prompt_id in sorted(recorded.keys() | routing.prompt_routes.keys()):
            promoted, route = recorded.get(prompt_id), routing.prompt_routes.get(prompt_id)
            if promoted is None:
                problems.append(
                    f"the routing file gives {prompt_id} a route of its own, which the manifest does not "
                    "record"
                )
            elif route is None:
                problems.append(
                    f"the manifest records a route of its own for {prompt_id}, which the routing file does "
                    "not give it"
                )
            else:
                differs = [
                    f"{name} {getattr(promoted, name)}, not {getattr(route, name)}"
                    for name in PromotedPromptRoute.model_fields
                    if getattr(promoted, name) != getattr(route, name)
                ]
                if differs:
                    problems.append(
                        f"{prompt_id}'s own route: the manifest records {'; '.join(differs)} as the routing "
                        "file gives it"
                    )
        return problems

    def _shape_problems(self) -> list[str]:
        problems: list[str] = []
        pinned_under: dict[str, list[str]] = {}
        for task_class, promoted in sorted(self.classes.items()):
            for prompt_id in promoted.prompts:
                pinned_under.setdefault(prompt_id, []).append(task_class.value)
            problems.extend(
                f"{task_class.value} records a route of its own for {prompt_id}, which the class does not pin"
                for prompt_id in sorted(promoted.prompt_routes.keys() - promoted.prompts.keys())
            )
            problems.extend(
                f"{task_class.value} pins a typed version of {prompt_id}, which the class does not pin"
                for prompt_id in sorted(promoted.typed_prompts.keys() - promoted.prompts.keys())
            )
            evaluation = promoted.golden_evaluation
            typed_report = None if evaluation is None else evaluation.typed_report
            if promoted.typed_prompts and typed_report is None:
                problems.append(
                    f"{task_class.value} pins a typed version and its golden_evaluation names no typed_report"
                )
            elif typed_report is not None and not promoted.typed_prompts:
                problems.append(
                    f"{task_class.value}'s golden_evaluation names a typed_report and the class pins no "
                    "typed version"
                )
            if evaluation is not None:
                for prompt_id in evaluation.prompts:
                    if prompt_id not in promoted.prompts:
                        problems.append(
                            f"{task_class.value}'s golden evaluation names {prompt_id}, which the class "
                            "does not pin"
                        )
        for prompt_id, classes in sorted(pinned_under.items()):
            if len(classes) > 1:
                problems.append(
                    f"{prompt_id} is pinned under {' and '.join(classes)}; a prompt has one class"
                )
            if prompt_id in self.evaluation_only:
                problems.append(
                    f"{prompt_id} is pinned under {' and '.join(classes)} and listed under evaluation_only, "
                    "which names prompts production does not send"
                )
        return problems


class _UniqueKeyLoader(yaml.SafeLoader):
    """YAML's safe loader, except that a key given twice is an error: a second pin never wins silently."""


def _construct_unique_mapping(loader: yaml.SafeLoader, node: yaml.MappingNode) -> dict[Any, Any]:
    seen: set[object] = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node)  # pyright: ignore[reportUnknownMemberType]
        if key in seen:
            raise yaml.constructor.ConstructorError(
                None, None, f"the key {key!r} is given twice", key_node.start_mark
            )
        seen.add(key)
    return loader.construct_mapping(node)


_UniqueKeyLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _construct_unique_mapping)


def _describe(problem: ErrorDetails) -> str:
    """One validation problem as `where: message (got value)`, the value shown only when it is a scalar."""
    where = ".".join(str(part) for part in problem["loc"])
    value = problem.get("input")
    shown = f" (got {value!r})" if isinstance(value, str | int | float | bool) else ""
    return f"{where}: {problem['msg']}{shown}"
