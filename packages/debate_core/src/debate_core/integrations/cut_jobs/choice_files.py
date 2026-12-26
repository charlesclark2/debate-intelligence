"""The tub's own reading of the files that decide what the Cut a card form offers (`v1-e42-t04`).

They are the committed files the cut worker runs with, shipped in the tub's image by
`scripts/tub_deploy.sh`: the topics, the pinned prompts, and the routing file `config/cut_worker.toml`
names. So the form's card types and the company it names are the pinned ones, and no sentence about either
is fixed anywhere.

They are read the first time the page needs them and kept. A function that serves only searches never reads
them, and a missing or broken file stops cutting and nothing else.
"""

from __future__ import annotations

import logging
import threading
import tomllib
from collections.abc import Sequence
from pathlib import Path
from typing import Final

from debate_core.application.cut_jobs.choices import CutChoices
from debate_core.application.errors import DomainError, StoreUnavailable
from debate_core.application.query_expansion import load_argument_taxonomy
from debate_core.domain.model_contracts import ModelProvider
from debate_core.evidence.selection_contract import CARD_MARKUP_PROMPT_ID, CARD_SELECT_PROMPT_ID
from debate_core.integrations.models.prompt_registry import PromptRegistry
from debate_core.integrations.models.routing_policy import RoutingPolicy

__all__ = ["CUT_CHOICE_FILES", "CutChoiceFiles"]

logger = logging.getLogger(__name__)

_WORKER_SETTINGS: Final = Path("config/cut_worker.toml")
_TAXONOMY: Final = Path("config/argument_taxonomy.yaml")
_PROMPTS: Final = Path("prompts")

CUT_CHOICE_FILES: Final = (_WORKER_SETTINGS, _TAXONOMY)
"""What is read besides `prompts/` and the routing file the first of these names."""

_ARTICLE_PROMPTS: Final = (CARD_SELECT_PROMPT_ID, CARD_MARKUP_PROMPT_ID)
"""The two prompts the article itself is sent with."""


class CutChoiceFiles:
    """`CutChoices` from the files under one directory, read once."""

    def __init__(self, root: Path) -> None:
        self._root = root
        self._reading = threading.Lock()
        self._read: CutChoices | None = None

    def __call__(self) -> CutChoices:
        """The choices; :class:`StoreUnavailable` while the files cannot be read, and then asked again."""
        with self._reading:
            if self._read is None:
                try:
                    self._read = self._choices()
                except (DomainError, OSError, ValueError, KeyError) as problem:
                    logger.error("web cutting's files could not be read: %s", problem)
                    raise StoreUnavailable("read", str(self._root), "web cutting's files") from problem
            return self._read

    def _choices(self) -> CutChoices:
        settings = tomllib.loads((self._root / _WORKER_SETTINGS).read_text(encoding="utf-8"))
        prompts = PromptRegistry.load(self._root / _PROMPTS)
        routes = RoutingPolicy.load(self._root / settings["models"]["routing_file"])
        return CutChoices.of(
            load_argument_taxonomy(self._root / _TAXONOMY), prompts, _providers(prompts, routes)
        )


def _providers(prompts: PromptRegistry, routes: RoutingPolicy) -> Sequence[ModelProvider]:
    return [
        routes.for_prompt(prompt_id).route_for(prompts.get(prompt_id).spec.task_class).provider
        for prompt_id in _ARTICLE_PROMPTS
    ]
