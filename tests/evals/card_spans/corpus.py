"""Reading the golden corpus and its local snapshots for the card span eval (v1-e09-t03).

The cases are `tests/fixtures/golden_cards/<case_id>/` (`v1-e09-t01`): `case.json` records the
snapshot's digests and `expected.json` the coach's card as offsets into it. The snapshots and the
cassettes stay on the operator's machine, outside the repository, which is public (the PM's amendment
of 2026-11-14 and ruling of 2026-12-02): every local folder the harness is given is refused when it
lies inside a checkout, and a snapshot is read only after its digests are checked.

Cases that share a snapshot and a research need are one card (`policy-002` and `policy-016`): the
harness cuts it once and counts it once. Their labels must be the same, or the run stops.
"""

from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from tests.evals.card_spans.metrics import REPO_ROOT, CoachMarks, snapshots

from debate_core.evidence.snapshot_text import SnapshotText

__all__ = [
    "DEFAULT_CASSETTES",
    "DEFAULT_DETAIL",
    "DEFAULT_SNAPSHOTS",
    "FIXTURES_DIR",
    "CardGroup",
    "GoldenCase",
    "SetupError",
    "group_cases",
    "load_text",
    "outside_checkout",
    "read_corpus",
]

FIXTURES_DIR: Final = REPO_ROOT / "tests" / "fixtures" / "golden_cards"
CASE_NAME: Final = "case.json"
EXPECTED_NAME: Final = "expected.json"
EXPECTED_DOCX_NAME: Final = "expected.docx"

DEFAULT_SNAPSHOTS: Final = Path("~/.debate-intelligence/golden-snapshots")
"""Where `import_golden_card.py record` copies the snapshots (`v1-e09-t01`)."""
DEFAULT_CASSETTES: Final = Path("~/.debate-intelligence/golden-cassettes")
"""Beside the snapshots: a cassette holds the numbered text of the snapshot it was asked about."""
DEFAULT_DETAIL: Final = Path("~/.debate-intelligence/golden-eval")
"""The model's offsets, tags and rationales, and the lowest-scoring cards as DOCX, for the coach."""


class SetupError(Exception):
    """The run cannot start, or cannot go on: exit 2, before any scoring and with no report written."""


@dataclass(frozen=True)
class GoldenCase:
    """One case as the eval reads it: its stratum, need, snapshot record and the coach's marks."""

    case_id: str
    event: str
    source_type: str
    research_need: str
    record: snapshots.SnapshotRecord
    coach: CoachMarks
    cite: Mapping[str, Any]
    folder: Path


@dataclass(frozen=True)
class CardGroup:
    """The cases that are one card: one snapshot, one need, one label. Usually a single case."""

    cases: tuple[GoldenCase, ...]

    @property
    def first(self) -> GoldenCase:
        return self.cases[0]

    @property
    def case_ids(self) -> tuple[str, ...]:
        return tuple(case.case_id for case in self.cases)


def _ranges(values: Sequence[Sequence[int]]) -> tuple[tuple[int, int], ...]:
    return tuple((int(start), int(end)) for start, end in values)


def _coach(expected: Mapping[str, Any]) -> CoachMarks:
    spans = expected["spans"]
    return CoachMarks(
        segments=_ranges(expected["segments"]),
        underline=_ranges([(span["start"], span["end"]) for span in spans if span["style"] == "underline"]),
        highlight=_ranges([(span["start"], span["end"]) for span in spans if span["style"] == "highlight"]),
    )


def read_corpus(fixtures: Path) -> list[GoldenCase]:
    """Every labelled case under `fixtures`, by case ID; :class:`SetupError` for one that cannot be read."""
    cases = []
    for case_path in sorted(fixtures.glob(f"*/{CASE_NAME}")):
        folder = case_path.parent
        try:
            case = json.loads(case_path.read_text(encoding="utf-8"))
            expected = json.loads((folder / EXPECTED_NAME).read_text(encoding="utf-8"))
            cases.append(
                GoldenCase(
                    case_id=case["case_id"],
                    event=case["event"],
                    source_type=case["source_type"],
                    research_need=case["research_need"],
                    record=snapshots.SnapshotRecord.from_json(case["snapshot"]),
                    coach=_coach(expected),
                    cite=expected.get("cite") or {},
                    folder=folder,
                )
            )
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise SetupError(
                f"{folder.name}: its case.json or expected.json cannot be read ({error!r})"
            ) from error
    if not cases:
        raise SetupError(f"no labelled case under {fixtures}")
    return cases


def group_cases(cases: Sequence[GoldenCase]) -> list[CardGroup]:
    """`cases` as distinct cards, in order of each card's first case ID."""
    grouped: dict[tuple[str, str], list[GoldenCase]] = defaultdict(list)
    for case in cases:
        grouped[(case.record.normalized_text_sha256, case.research_need)].append(case)
    groups = []
    for members in grouped.values():
        ordered = tuple(sorted(members, key=lambda case: case.case_id))
        if any(case.coach != ordered[0].coach for case in ordered[1:]):
            raise SetupError(
                f"{', '.join(case.case_id for case in ordered)} share a snapshot and a research need "
                "but not their labels, so they cannot be scored as one card"
            )
        groups.append(CardGroup(ordered))
    return sorted(groups, key=lambda group: group.first.case_id)


def outside_checkout(folder: Path, what: str) -> Path:
    """`folder`, resolved, or :class:`SetupError` when it lies inside a checkout of this repository."""
    resolved = folder.expanduser().resolve()
    if not snapshots.outside_every_checkout(resolved, REPO_ROOT):
        raise SetupError(
            f"the {what} folder {resolved} is inside a checkout of the repository, which is public; "
            "it must stay outside every checkout"
        )
    return resolved


def load_text(case: GoldenCase, snapshot_folder: Path) -> SnapshotText:
    """`case`'s snapshot text from the local copy, every digest checked; :class:`SetupError` if not."""
    try:
        return snapshots.load_recorded_snapshot(snapshot_folder / case.case_id, case.record)
    except snapshots.SnapshotProblem as problem:
        raise SetupError(
            f"{case.case_id}: its snapshot copy is not usable ({problem.code.value})"
        ) from problem
