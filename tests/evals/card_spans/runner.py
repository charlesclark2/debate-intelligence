"""SKELETON: the eval runner, for the red run (v1-e09-t03)."""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tests.evals.card_spans.corpus import CardGroup
from tests.evals.card_spans.report import CardResult

CardSeam = Callable[[CardGroup, Any], Any]


@dataclass
class CardRun:
    group: CardGroup
    result: CardResult
    answer: Any
    card: Any
    snapshot: Any


def select_groups(groups: Sequence[CardGroup], splits: Mapping[str, str], chosen: str) -> list[CardGroup]:
    return list(groups)


async def run_groups(
    groups: Sequence[CardGroup],
    splits: Mapping[str, str],
    *,
    router: Any,
    registry: Any,
    snapshot_folder: Path,
    pricing: Any = None,
    card_seam: CardSeam | None = None,
) -> list[CardRun]:
    return []
