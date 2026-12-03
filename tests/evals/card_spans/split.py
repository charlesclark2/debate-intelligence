"""SKELETON: the fixed dev/held-out split's API, for the red run (v1-e09-t03)."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

SPLIT_FILE: Final = Path(__file__).resolve().parent / "split.json"
SPLIT_FORMAT: Final = "card-span-split/1"
DEV: Final = "dev"
HELD_OUT: Final = "held-out"
ALL: Final = "all"
SPLITS: Final = (DEV, HELD_OUT, ALL)
DEFAULT_SPLIT: Final = DEV
SEED_PREFIX: Final = "v1-e09-t03-span-eval-harness/split/1:"


class SplitError(ValueError):
    """The split file is unreadable, or does not cover the corpus exactly."""


@dataclass(frozen=True)
class SplitCase:
    case_id: str
    event: str
    source_type: str
    snapshot: str


def assign_split(cases: Sequence[SplitCase]) -> dict[str, str]:
    return {case.case_id: DEV for case in cases}


def read_split(path: Path = SPLIT_FILE) -> dict[str, str]:
    return {}


def split_digest(path: Path = SPLIT_FILE) -> str:
    return ""


def in_split(case_split: str, chosen: str) -> bool:
    return True


def check_covers(assignments: Mapping[str, str], case_ids: Sequence[str]) -> None:
    return None
