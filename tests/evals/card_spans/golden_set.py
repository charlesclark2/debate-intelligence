"""Which golden set a card span report was scored on: one digest, and the one definition of it.

The coach repairs golden cards (v1-e09-t37 is version 2 of the set), and a score on a repaired card is not
comparable with a score on the card before it. So each report names the set it was scored on
(`run.golden_set`), and `scripts/compare_card_span_reports.py` refuses two reports of different sets (the
PM's rulings of 2026-12-22, v1-e09-t18: Q7, and the card types after it). Nothing else in the repository
defines this digest.

**What it covers**, for each distinct card of the whole corpus, whatever split a run scores:

* the **tag** the card is cut for, read as the `research_need` in `case.json`, which is what the model is
  asked; `test_golden_set.py` fails for a case whose tag is not its need;
* the **type** the coach gave it (`card_type` in `card_types.json`), which a `card.select` version from
  1.4.0 on is told;
* the **article** (`normalized_text_sha256` of the snapshot: the text, not its address or fetch date);
* the coach's **selection** (`segments` in `expected.json`);
* the coach's **underlining** (its `underline` spans), with touching and overlapping ones as one.

**What it leaves out**: the case ID, so a card renamed is the same card; the highlighting, which is
reported and never judged; the cite and the spans' purposes; whether the coach has confirmed the type; and
how often a card appears, since two cases that are one card are scored once. The split is left out too: a
report has its own digest of it (`run.split_digest`), and the comparison refuses a difference in either.

**The sets.** `golden_sets/versions.json` lists each version's digest, its split's digest and which version
is current (v1-e09-t37, the PM's ruling Q2 A of 2026-12-22), and :data:`GOLDEN_SETS` is read from it. It is a
file so that the promotion gate, which imports nothing of the harness, reads the same list. A change to any
of the five things above, or to the split, is a new version: freeze the last one under
`golden_sets/version-<N>/` as version 1 is (`cases.json`, and its `split.json` and `card_types.json` byte for
byte; from version 2 on, a case whose selection is not the coach's own cut keeps its `selection_origin`), list
the new one, and `test_golden_set.py` fails until it is. A frozen version is never edited. A report written
before v1-e09-t18 names no set, and counts as version 1.

:func:`golden_set_files` gives the files a version is read from: this checkout's fixtures, split and card
types for the current one, the frozen folder for an earlier one. So a report is replayed and compared
against the cards it was scored on.
"""

from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

from tests.evals.card_spans.card_types import CARD_TYPES_FILE, CardType, type_of_card
from tests.evals.card_spans.corpus import FIXTURES_DIR, GoldenCase, read_corpus, read_frozen_corpus
from tests.evals.card_spans.split import SPLIT_FILE

from debate_core.evidence.selection_guard import joined_ranges

__all__ = [
    "CURRENT_VERSION",
    "GOLDEN_SETS",
    "RUN_KEY",
    "SPLIT_DIGESTS",
    "VERSIONS_FILE",
    "GoldenSetError",
    "GoldenSetFiles",
    "GoldenVersions",
    "golden_set_digest",
    "golden_set_files",
    "golden_set_files_of",
    "golden_set_name",
    "golden_set_of",
    "golden_set_version",
    "read_versions",
]

RUN_KEY: Final = "golden_set"
"""The key of a report's `run` that holds the digest of the set it was scored on."""

VERSIONS_FILE: Final = Path(__file__).resolve().parent / "golden_sets" / "versions.json"
VERSIONS_FORMAT: Final = "card-span-golden-sets/1"
_DIGEST: Final = re.compile(r"[0-9a-f]{64}")


class GoldenSetError(ValueError):
    """The versions file does not say which set is which, or names no such version."""


@dataclass(frozen=True)
class GoldenVersions:
    """What `versions.json` lists: each version's two digests, and which version is current."""

    current: int
    golden_sets: Mapping[int, str]
    split_digests: Mapping[int, str]


def read_versions(path: Path = VERSIONS_FILE) -> GoldenVersions:
    """`path` read strictly: versions 1 to the current one, each with two digests, no set listed twice."""
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
        if document["format"] != VERSIONS_FORMAT:
            raise ValueError(f"not a {VERSIONS_FORMAT} file")
        listed = {int(number): entry for number, entry in document["versions"].items()}
        golden_sets = {number: str(listed[number]["golden_set"]) for number in sorted(listed)}
        split_digests = {number: str(listed[number]["split_digest"]) for number in sorted(listed)}
        current = document["current"]
        if list(golden_sets) != list(range(1, len(golden_sets) + 1)) or current != len(golden_sets):
            raise ValueError("the versions are not 1 to the current one")
        if not all(_DIGEST.fullmatch(one) for one in (*golden_sets.values(), *split_digests.values())):
            raise ValueError("a digest is not a SHA-256")
        if len(set(golden_sets.values())) != len(golden_sets):
            raise ValueError("two versions have one digest")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
        raise GoldenSetError(f"the golden set versions file {path} cannot be read: {error!r}") from error
    return GoldenVersions(current, golden_sets, split_digests)


_VERSIONS: Final = read_versions()
GOLDEN_SETS: Final[Mapping[int, str]] = _VERSIONS.golden_sets
"""Each version of the committed golden set, by number, the last being the one in this checkout."""
SPLIT_DIGESTS: Final[Mapping[int, str]] = _VERSIONS.split_digests
"""Each version's split file, by number: the digest a report's run records."""
CURRENT_VERSION: Final = _VERSIONS.current
"""The version this checkout's fixtures, split and card types are."""


@dataclass(frozen=True)
class GoldenSetFiles:
    """The files one version of the set is read from; `fixtures` is None for a frozen version."""

    version: int
    fixtures: Path | None
    frozen_cases: Path | None
    split: Path
    card_types: Path

    def cases(self) -> list[GoldenCase]:
        """The version's cases, by case ID."""
        if self.frozen_cases is not None:
            return read_frozen_corpus(self.frozen_cases)
        assert self.fixtures is not None
        return read_corpus(self.fixtures)


def golden_set_files(version: int) -> GoldenSetFiles:
    """The files of `version`: this checkout's for the current one, the frozen folder for an earlier one."""
    if version not in GOLDEN_SETS:
        raise GoldenSetError(f"there is no version {version} of the golden set in {VERSIONS_FILE}")
    if version == CURRENT_VERSION:
        return GoldenSetFiles(version, FIXTURES_DIR, None, SPLIT_FILE, CARD_TYPES_FILE)
    folder = VERSIONS_FILE.parent / f"version-{version}"
    return GoldenSetFiles(
        version, None, folder / "cases.json", folder / "split.json", folder / "card_types.json"
    )


def golden_set_files_of(report: Mapping[str, Any]) -> GoldenSetFiles:
    """The files of the version `report` was scored on; :class:`GoldenSetError` when its set or its split is
    no listed version's, since nothing here could then score it again as it was scored."""
    digest = golden_set_of(report)
    version = golden_set_version(digest)
    if version is None:
        raise GoldenSetError(
            f"it was scored on {golden_set_name(digest)} of the golden set, which {VERSIONS_FILE.name} does "
            "not list"
        )
    if (report.get("run") or {}).get("split_digest") != SPLIT_DIGESTS[version]:
        raise GoldenSetError(f"it was scored on version {version} of the golden set with another split file")
    return golden_set_files(version)


def golden_set_digest(cases: Sequence[GoldenCase], types: Mapping[str, CardType]) -> str:
    """The SHA-256 of `cases` as a golden set: what the module docstring says it covers, and no text.

    `types` is the card types file read (`read_card_types`); a case it does not name is a `CardTypeError`.
    """
    cards = {
        json.dumps(
            {
                "tag": case.research_need,
                "type": type_of_card((case.case_id,), types).card_type,
                "article": case.record.normalized_text_sha256,
                "selection": joined_ranges(sorted(case.coach.segments)),
                "underline": joined_ranges(sorted(case.coach.underline)),
            },
            sort_keys=True,
        )
        for case in cases
    }
    return hashlib.sha256("\n".join(sorted(cards)).encode("utf-8")).hexdigest()


def golden_set_of(report: Mapping[str, Any]) -> str:
    """The digest of the set `report` was scored on: the one it names, or version 1's when it names none."""
    return (report.get("run") or {}).get(RUN_KEY) or GOLDEN_SETS[1]


def golden_set_version(digest: str) -> int | None:
    """The number of the listed version `digest` is, or None for a set that is not listed."""
    return next((version for version, known in GOLDEN_SETS.items() if digest == known), None)


def golden_set_name(digest: str) -> str:
    """How a message names a set: its version, or the start of a digest that is no listed version's."""
    version = golden_set_version(digest)
    return f"an unlisted set ({digest[:12]})" if version is None else f"version {version}"
