"""The tub's own reading of the files that decide what the Cut a card form offers (`v1-e42-t04`).

They are committed files, shipped in the tub's image by `scripts/tub_deploy.sh`: the topics, the pinned
prompts and the routing file `config/cut_worker.toml` names, which the cut worker runs with too, and the days
each topic is debated on (`v1-e42-t36`), which the worker never reads. So the form's card types and the
company it names are the pinned ones, and no sentence about either is fixed anywhere.

They are read the first time the page needs them and kept. A function that serves only searches never reads
them, and a missing or broken file stops cutting and nothing else. What is offered is worked out again each
time, for the day it then is in Chicago, because a function can stay up past midnight.
"""

from __future__ import annotations

import logging
import threading
import tomllib
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Final

from debate_core.application.budget import budget_day
from debate_core.application.cut_jobs.choices import CutChoices
from debate_core.application.cut_jobs.topics_in_season import topics_without_dates
from debate_core.application.errors import DomainError, StoreUnavailable
from debate_core.application.query_expansion import load_argument_taxonomy
from debate_core.domain.argument_taxonomy import ArgumentTaxonomy
from debate_core.domain.landscape import TopicMap
from debate_core.domain.model_contracts import ModelProvider
from debate_core.evidence.selection_contract import CARD_MARKUP_PROMPT_ID, CARD_SELECT_PROMPT_ID
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.routing_policy import RoutingPolicy

__all__ = ["ARGUMENT_TAXONOMY_FILE", "CUT_CHOICE_FILES", "CutChoiceFiles"]

logger = logging.getLogger(__name__)

_WORKER_SETTINGS: Final = Path("config/cut_worker.toml")
ARGUMENT_TAXONOMY_FILE: Final = Path("config/argument_taxonomy.yaml")
_TOPIC_DATES: Final = Path("config/landscape/topics.yaml")
_PROMPTS: Final = Path("prompts")

CUT_CHOICE_FILES: Final = (_WORKER_SETTINGS, ARGUMENT_TAXONOMY_FILE, _TOPIC_DATES)
"""What is read besides `prompts/` and the routing file the first of these names."""

_ARTICLE_PROMPTS: Final = (CARD_SELECT_PROMPT_ID, CARD_MARKUP_PROMPT_ID)
"""The two prompts the article itself is sent with."""


@dataclass(frozen=True, slots=True)
class _Files:
    """The files as they were read."""

    taxonomy: ArgumentTaxonomy
    dates: TopicMap
    prompts: PromptRegistry
    providers: Sequence[ModelProvider]


class CutChoiceFiles:
    """`CutChoices` as they are now, by `clock`, from the files under one directory, which are read once."""

    def __init__(self, root: Path, *, clock: Callable[[], datetime]) -> None:
        self._root = root
        self._clock = clock
        self._reading = threading.Lock()
        self._read: _Files | None = None

    def __call__(self) -> CutChoices:
        """The choices; :class:`StoreUnavailable` while the files cannot be read, and then asked again."""
        with self._reading:
            try:
                if self._read is None:
                    self._read = self._files()
                files = self._read
                return CutChoices.of(
                    files.taxonomy,
                    files.prompts,
                    files.providers,
                    dates=files.dates,
                    day=budget_day(self._clock()),
                )
            except (DomainError, OSError, ValueError, KeyError) as problem:
                logger.error("web cutting's files could not be read: %s", problem)
                raise StoreUnavailable("read", str(self._root), "web cutting's files") from problem

    def _files(self) -> _Files:
        # Imported here, as it brings the landscape's rules with it and a function that serves only searches
        # never needs them.
        from debate_core.integrations.landscape.yaml_taxonomy_repository import load_topic_map

        settings = tomllib.loads((self._root / _WORKER_SETTINGS).read_text(encoding="utf-8"))
        prompts = PromptRegistry.load(self._root / _PROMPTS)
        routes = RoutingPolicy.load(self._root / settings["models"]["routing_file"])
        taxonomy = load_argument_taxonomy(self._root / ARGUMENT_TAXONOMY_FILE)
        dates = load_topic_map(self._root / _TOPIC_DATES)
        undated = topics_without_dates(taxonomy.topics, dates)
        if undated:
            logger.warning(
                "%s has no dates for %s, so the form always offers it", _TOPIC_DATES, ", ".join(undated)
            )
        return _Files(taxonomy, dates, prompts, _providers(prompts, routes))


def _providers(prompts: PromptRegistry, routes: RoutingPolicy) -> Sequence[ModelProvider]:
    return [
        routes.for_prompt(prompt_id).route_for(prompts.get(prompt_id).spec.task_class).provider
        for prompt_id in _ARTICLE_PROMPTS
    ]
