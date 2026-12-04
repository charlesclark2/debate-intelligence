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
:meth:`PromptRegistry.get(prompt_id, PROMOTED) <debate_core.integrations.models.prompt_registry.PromptRegistry.get>`
resolves through it. The call sites keep their version constants. A unit test ties each constant to
the pin here, so a promotion changes both in one pull request, and the prompt-promotion gate on pull
requests into main compares that promotion's golden evaluation with main's
(`scripts/compare_evals.py`, `docs/runbooks/prompt-promotion.md`).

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

from debate_core.domain.base import NonEmptyText
from debate_core.domain.model_contracts import TaskClass
from debate_core.domain.prompt_spec import PromptId, PromptVersion
from debate_core.integrations.models.errors import PromptRegistryError
from debate_core.integrations.models.prompt_lock import PromptLock
from debate_core.integrations.models.routing_policy import RoutingPolicy

__all__ = [
    "MANIFEST_FORMAT",
    "PROMOTION_MANIFEST_PATH",
    "GoldenEvaluation",
    "PromotedClass",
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


class PromotedClass(BaseModel):
    """One task class as production runs it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    model_id: NonEmptyText
    """The model `config/model_routing.prod.yaml` routes the class to."""
    max_tokens: int | None = Field(default=None, gt=0)
    """The route's output cap, for the classes that generate text."""
    prompts: dict[PromptId, PromptVersion] = Field(default_factory=dict[str, str])
    """Each prompt a call site sends on this class, at the version it sends."""
    golden_evaluation: GoldenEvaluation | None = None
    """The golden evaluation of this class, when it has one."""


class _ManifestDocument(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    format: Literal[1]
    task_classes: dict[TaskClass, PromotedClass]


@dataclass(frozen=True, slots=True)
class PromotionManifest:
    """The promoted model and prompt versions of each task class."""

    classes: Mapping[TaskClass, PromotedClass]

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
        del text, source
        return cls({})

    @property
    def pins(self) -> dict[str, str]:
        """Every pinned prompt and its version, across the classes."""
        return {}

    def version_of(self, prompt_id: str) -> str | None:
        """The promoted version of `prompt_id`, or None when the manifest does not pin it."""
        return None

    def consistency_problems(self, *, lock: PromptLock, routing: RoutingPolicy) -> tuple[str, ...]:
        """Every way the manifest disagrees with the prompt lock and the prod routing file."""
        del lock, routing
        return ()


def _unused(document: Any) -> None:  # pragma: no cover - skeleton
    del document
    _ = (yaml, ValidationError)
