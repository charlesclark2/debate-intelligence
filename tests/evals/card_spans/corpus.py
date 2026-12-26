"""Reading the golden corpus and its local snapshots for the card span eval (v1-e09-t03).

The cases are `tests/fixtures/golden_cards/<case_id>/` (`v1-e09-t01`): `case.json` records the
snapshot's digests and `expected.json` the coach's card as offsets into it. The snapshots and the
cassettes stay on the operator's machine, outside the repository, which is public (the PM's amendment
of 2026-11-14 and ruling of 2026-12-02): every local folder the harness is given is refused when it
lies inside a checkout, and a snapshot is read only after its digests are checked.

Cases that share a snapshot and a research need are one card (`policy-002` and `policy-016`): the
harness cuts it once and counts it once. Their labels must be the same, or the run stops.

An earlier version of the set is read from one frozen file, `golden_sets/version-<N>/cases.json`
(:func:`read_frozen_corpus`, v1-e09-t37): what scoring reads of each case, with no evidence text and no
cite. `golden_set.py` says which files a version is.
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
    "TOOL_CUT",
    "group_cases",
    "load_text",
    "outside_checkout",
    "read_corpus",
    "read_frozen_corpus",
]

FIXTURES_DIR: Final = REPO_ROOT / "tests" / "fixtures" / "golden_cards"
CASE_NAME: Final = "case.json"
EXPECTED_NAME: Final = "expected.json"
EXPECTED_DOCX_NAME: Final = "expected.docx"
TOOL_CUT: Final = "tool-cut"
"""The `selection_origin` of a case whose selection the platform itself cut and the coach kept
(v1-e09-t37): its score may flatter the tool, so held-out selection F1 is also given without it."""
FROZEN_FORMAT: Final = "card-span-golden-cases/1"
"""The format of a frozen version's `cases.json` (v1-e09-t37)."""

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
    selection_origin: str | None = None
    """Where the selection came from when it is not the coach's own cut: :data:`TOOL_CUT`."""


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
                    selection_origin=case.get("selection_origin"),
                )
            )
        except (OSError, ValueError, KeyError, TypeError) as error:
            raise SetupError(
                f"{folder.name}: its case.json or expected.json cannot be read ({error!r})"
            ) from error
    if not cases:
        raise SetupError(f"no labelled case under {fixtures}")
    return cases


def read_frozen_corpus(path: Path) -> list[GoldenCase]:
    """The cases of a frozen version of the set, by case ID (v1-e09-t37); :class:`SetupError` for a file that
    is not one. A frozen case has no cite, and its folder does not exist: its Word files were never kept.
    From version 2 on it says when its selection is not the coach's own cut, as `case.json` does."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
        if document["format"] != FROZEN_FORMAT or not document["cases"]:
            raise ValueError(f"not a {FROZEN_FORMAT} file")
        cases = [
            GoldenCase(
                case_id=case["case_id"],
                event=case["event"],
                source_type=case["source_type"],
                research_need=case["research_need"],
                record=snapshots.SnapshotRecord.from_json(case["snapshot"]),
                coach=CoachMarks(
                    segments=_ranges(case["segments"]),
                    underline=_ranges(case["underline"]),
                    highlight=_ranges(case["highlight"]),
                ),
                cite={},
                folder=path.parent / case["case_id"],
                selection_origin=case.get("selection_origin"),
            )
            for case in document["cases"]
        ]
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SetupError(f"the frozen golden cases {path} cannot be read ({error!r})") from error
    return sorted(cases, key=lambda case: case.case_id)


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
