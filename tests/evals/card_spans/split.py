"""The golden corpus's fixed dev/held-out split (v1-e09-t03; the PM's ruling of 2026-12-02, item 3).

`split.json` beside this file assigns every case to `dev` or `held-out`. It was written once from
:func:`assign_split` over the 31 cases and is now fixed: a later case is added to it by hand and never
moves an existing one, and a corpus case it does not name stops the run. The held-out cases are never
used to tune a prompt, so the harness runs the dev split unless asked for `held-out` or `all`.

The rule: cases are grouped by snapshot, so a duplicate pair stays together. Within each (event,
source type) stratum the groups are sorted by `sha256(SEED_PREFIX + the group's first case id)`, and
the first `floor(groups / 3 + 0.5)` groups are held-out.
"""

from __future__ import annotations

import hashlib
import json
import math
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Final

__all__ = [
    "ALL",
    "DEFAULT_SPLIT",
    "DEV",
    "HELD_OUT",
    "SPLITS",
    "SPLIT_FILE",
    "SplitCase",
    "SplitError",
    "assign_split",
    "check_covers",
    "in_split",
    "read_split",
    "split_digest",
]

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
    """What the rule reads of a case: its stratum and the snapshot it shares with any duplicate."""

    case_id: str
    event: str
    source_type: str
    snapshot: str


def assign_split(cases: Sequence[SplitCase]) -> dict[str, str]:
    """The rule's split of `cases`: how `split.json` was written."""
    groups: dict[tuple[str, str, str], list[str]] = defaultdict(list)
    for case in cases:
        groups[(case.event, case.source_type, case.snapshot)].append(case.case_id)
    strata: dict[tuple[str, str], list[list[str]]] = defaultdict(list)
    for (event, source_type, _), members in groups.items():
        strata[(event, source_type)].append(sorted(members))
    assignments: dict[str, str] = {}
    for members_of_stratum in strata.values():
        ordered = sorted(
            members_of_stratum,
            key=lambda group: hashlib.sha256((SEED_PREFIX + group[0]).encode("utf-8")).hexdigest(),
        )
        held_out = math.floor(len(ordered) / 3 + 0.5)
        for position, group in enumerate(ordered):
            for case_id in group:
                assignments[case_id] = HELD_OUT if position < held_out else DEV
    return assignments


def read_split(path: Path = SPLIT_FILE) -> dict[str, str]:
    """`path`'s assignments, case ID to `dev` or `held-out`; :class:`SplitError` when it is not one."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise SplitError(f"the split file {path} cannot be read: {error}") from error
    cases = document.get("cases") if isinstance(document, dict) else None
    if document.get("format") != SPLIT_FORMAT or not isinstance(cases, dict):
        raise SplitError(f"the split file {path} is not a {SPLIT_FORMAT} file")
    wrong = sorted(case for case, split in cases.items() if split not in (DEV, HELD_OUT))
    if wrong:
        raise SplitError(f"the split file {path} puts {', '.join(wrong)} in no known split")
    return dict(cases)


def split_digest(path: Path = SPLIT_FILE) -> str:
    """The split file's SHA-256, recorded in every report."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def in_split(case_split: str, chosen: str) -> bool:
    """Whether a case in `case_split` is run when `chosen` (`dev`, `held-out` or `all`) is asked for."""
    return chosen == ALL or case_split == chosen


def check_covers(assignments: Mapping[str, str], case_ids: Sequence[str]) -> None:
    """Raise :class:`SplitError` unless `assignments` names exactly the corpus's cases."""
    unassigned = sorted(set(case_ids) - set(assignments))
    unknown = sorted(set(assignments) - set(case_ids))
    if unassigned:
        raise SplitError(
            f"the split file puts no split on {', '.join(unassigned)}: add each new case to it by hand"
        )
    if unknown:
        raise SplitError(f"the split file names {', '.join(unknown)}, which the corpus does not hold")
