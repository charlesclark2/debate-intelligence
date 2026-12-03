"""The landscape's state in the run's bucket: restored before a report, saved after it (`v1-e40-t19`).

In bucket mode the weekly run's data directory is a working copy on a volume that ends with its task,
so the landscape's own state cannot live there as it does on the Mac (`v1-e40-t17`). The PM's ruling
of 2026-11-25 puts it in the run's bucket, under `reports/`, beside the run's state files and outside
the run-state bundle, and :class:`LandscapeBucketState` keeps it there. One set per caselist:

| Piece | Key under :data:`LANDSCAPE_STATE_PREFIX` | Restored | Saved |
|---|---|---|---|
| The classification cache | `<caselist>/classifications.jsonl` | yes | yes, by the guard below |
| The scan acceptances | `<caselist>/scan-acceptances.jsonl` | yes | yes |
| The review queue and placements listing | `<caselist>/review/<file>` | no: each run writes them | yes |

The plan-text and analytic-text caches are **not** in it: `v1-e32-t30`'s ruling keeps them out of any
bucket, so each run fills them again on its own volume (the PM's ruling, 2. (a)).

**The keys name no environment.** They are the same in dev and prod: what makes them the run's is the
bucket they are written to, which is the run's environment's (the composition root builds it from
`DEBATE_ENV`), so the state moves with the run at the promotion.

## The guards

* **Seeded once.** :data:`SEEDED_MARKER_KEY` is written last by :meth:`LandscapeBucketState.seed`, the
  operator's one command that copies the Mac's state up. A seed refuses a bucket that holds the
  marker, unless asked to replace it (:class:`LandscapeStateAlreadySeeded`). A report refuses to
  restore from a bucket without it (:class:`LandscapeStateNotSeeded`): from an empty cache it would
  place again every card the Mac's cache holds.
* **A save never loses cache entries** (:meth:`LandscapeBucketState.save`). One that would leave fewer
  than were restored is refused (:class:`LandscapeCacheWouldShrink`), unless the run moved a topic to a
  new taxonomy version: the cache then drops that topic's results under the old one, and the save says
  how many it replaced. The count is kept per topic and version, so a move's new entries never hide an
  entry another topic lost.

## What it holds, and never

The cache's lines are :class:`~debate_core.application.ports.classification_store.CachedClassification`:
the topic, the taxonomy version, the override digest, the prompt version, the item's SHA-256
fingerprint, and a result of ids, a confidence, a method, a role and a rationale quoting only the
taxonomy's aliases and the coach's override headings. The review queue and the listing hold
normalized headings and counts. None of it is evidence text, a cite, a school, a team code or a path.
Nothing here logs a key's caselist beyond its slug.

Nothing here takes the run lock: the stage runs inside a pull that holds it, and the hand path's
publish and the seed take it around these calls (`debate_cli.bucket_lock`).
"""

from __future__ import annotations

import hashlib
import json
import tempfile
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Final

from debate_core.application.errors import DomainError, NotFound
from debate_core.application.ports.classification_store import ClassificationStore
from debate_core.application.ports.evidence_store import EvidenceObjectStore, ObjectKey, validate_object_key

__all__ = [
    "CACHE_NAME",
    "LANDSCAPE_STATE_PREFIX",
    "REVIEW_DIRECTORY_NAME",
    "SCAN_ACCEPTANCES_NAME",
    "SEEDED_MARKER_KEY",
    "CacheCounts",
    "LandscapeBucketState",
    "LandscapeCacheWouldShrink",
    "LandscapeStateAlreadySeeded",
    "LandscapeStateLayout",
    "LandscapeStateNotSeeded",
    "RestoredLandscapeState",
    "SavedLandscapeState",
    "SeedPlan",
    "SeededCaselist",
    "landscape_state_key",
]

LANDSCAPE_STATE_PREFIX: Final = "reports/sync/landscape/"
"""Beside the run's state files (`reports/sync/state/`), under the prefix the run role already writes."""

SEEDED_MARKER_KEY: Final = f"{LANDSCAPE_STATE_PREFIX}seeded.json"
"""Written last by a seed: the bucket holds the landscape's state from here on."""

CACHE_NAME: Final = "classifications.jsonl"
SCAN_ACCEPTANCES_NAME: Final = "scan-acceptances.jsonl"
REVIEW_DIRECTORY_NAME: Final = "review"


def landscape_state_key(caselist: str, name: str) -> ObjectKey:
    """`reports/sync/landscape/<caselist>/<name>`. No environment in it: the bucket is the run's."""
    return validate_object_key(f"{LANDSCAPE_STATE_PREFIX}{caselist}/{name}")


@dataclass(frozen=True, slots=True)
class LandscapeStateLayout:
    """Where the data directory keeps each piece, as the landscape's own stores name them.

    The composition root builds it from the integrations' path functions, so this module names no
    adapter's directory.
    """

    cache: Callable[[str], Path]
    """A caselist's classification cache file."""
    acceptances: Callable[[str], Path]
    """A caselist's scan-acceptance log."""
    review: Callable[[str], Path]
    """A caselist's review directory: its queue and placements listing for each topic."""


class LandscapeStateNotSeeded(DomainError):
    """The bucket holds no landscape state yet, so a report restores nothing and places nothing."""

    def __init__(self) -> None:
        super().__init__(
            "the bucket holds no landscape state yet; seed it once from the Mac with "
            "`debate-research landscape state seed`"
        )


class LandscapeStateAlreadySeeded(DomainError):
    """A seed was asked of a bucket that already holds the landscape's state."""

    def __init__(self) -> None:
        super().__init__(
            "the bucket already holds landscape state; a seed would replace it. Run it with --replace "
            "only to put this machine's state in its place"
        )


class LandscapeCacheWouldShrink(DomainError):
    """A save would leave fewer cache entries than were restored, and no taxonomy move explains it."""

    def __init__(self, caselist: str, *, restored: int, saving: int, replaced: int) -> None:
        moved = f", {replaced} of them replaced by a taxonomy move" if replaced else ""
        super().__init__(
            f"{caselist}: the classification cache would go from {restored} entries to {saving}{moved}; "
            "nothing of its landscape state was saved"
        )
        self.caselist = caselist
        self.restored = restored
        self.saving = saving
        self.replaced = replaced


@dataclass(frozen=True, slots=True)
class CacheCounts:
    """A cache's entries, by topic and taxonomy version."""

    entries: int = 0
    by_version: Mapping[tuple[str, str], int] = field(default_factory=dict[tuple[str, str], int])

    def versions_of(self, topic_id: str) -> frozenset[str]:
        return frozenset(version for topic, version in self.by_version if topic == topic_id)


@dataclass(frozen=True, slots=True)
class RestoredLandscapeState:
    """What a restore put in the data directory, for the save after the report to compare with."""

    caselist: str
    cache: CacheCounts
    digests: Mapping[str, str]
    """Each restored file's SHA-256 by its name under the caselist: a save skips a file left as it was."""


@dataclass(frozen=True, slots=True)
class SavedLandscapeState:
    """What a save put in the bucket, with the guard's counts."""

    caselist: str
    cache_entries_restored: int
    cache_entries_saved: int
    cache_entries_replaced: int
    """Restored entries under a taxonomy version the run moved off: placed again under the new one."""
    taxonomy_moves: tuple[str, ...]
    """Each move as `<topic>: <old> -> <new>`, the old versions joined by `+`."""
    files_saved: int


@dataclass(frozen=True, slots=True)
class SeededCaselist:
    caselist: str
    cache_entries: int
    acceptances: int
    review_files: int


@dataclass(frozen=True, slots=True)
class SeedPlan:
    """What a seed copies up, per caselist, and whether the bucket held state already."""

    caselists: tuple[SeededCaselist, ...]
    already_seeded: bool
    written: bool = False


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


class LandscapeBucketState:
    """Restore a caselist's landscape state into the data directory, and save it back to the bucket."""

    def __init__(
        self,
        *,
        bucket: EvidenceObjectStore,
        layout: LandscapeStateLayout,
        classifications: ClassificationStore,
        clock: Callable[[], datetime],
    ) -> None:
        self._bucket = bucket
        self._layout = layout
        self._classifications = classifications
        self._clock = clock

    async def is_seeded(self) -> bool:
        try:
            await self._bucket.head(SEEDED_MARKER_KEY)
        except NotFound:
            return False
        return True

    async def cache_counts(self, caselist: str) -> CacheCounts:
        entries = await self._classifications.read(caselist)
        return CacheCounts(
            entries=len(entries),
            by_version=dict(Counter((one.topic_id, one.taxonomy_version) for one in entries)),
        )

    # --------------------------------------------------------------------------------------------
    # Restore and save
    # --------------------------------------------------------------------------------------------

    async def restore(self, caselist: str) -> RestoredLandscapeState:
        """Put the bucket's cache and acceptances of `caselist` in the data directory.

        Refused, before anything is written, when the bucket was never seeded. A piece the bucket
        does not hold leaves the local file as it is: on a run's fresh volume that is no file, and
        nothing here ever deletes one.
        """
        if not await self.is_seeded():
            raise LandscapeStateNotSeeded
        digests: dict[str, str] = {}
        for name, local in self._restored_files(caselist):
            key = landscape_state_key(caselist, name)
            try:
                await self._bucket.get_file(key, local)
            except NotFound:
                if local.is_file():
                    digests[name] = _sha256(local)
                continue
            digests[name] = _sha256(local)
        return RestoredLandscapeState(
            caselist=caselist, cache=await self.cache_counts(caselist), digests=digests
        )

    async def save(self, caselist: str, restored: RestoredLandscapeState) -> SavedLandscapeState:
        """Save `caselist`'s state to the bucket, unless the cache would shrink (see the module)."""
        now = await self.cache_counts(caselist)
        moves, replaced, left = _taxonomy_moves(restored.cache, now)
        lost = sum(
            max(0, count - now.by_version.get(pair, 0))
            for pair, count in restored.cache.by_version.items()
            if pair not in left
        )
        if lost or (not moves and now.entries < restored.cache.entries):
            raise LandscapeCacheWouldShrink(
                caselist, restored=restored.cache.entries, saving=now.entries, replaced=replaced
            )
        saved = 0
        for name, local in self._saved_files(caselist):
            if restored.digests.get(name) == _sha256(local):
                continue
            await self._bucket.put_file(landscape_state_key(caselist, name), local)
            saved += 1
        return SavedLandscapeState(
            caselist=caselist,
            cache_entries_restored=restored.cache.entries,
            cache_entries_saved=now.entries,
            cache_entries_replaced=replaced,
            taxonomy_moves=moves,
            files_saved=saved,
        )

    def _restored_files(self, caselist: str) -> tuple[tuple[str, Path], ...]:
        return (
            (CACHE_NAME, self._layout.cache(caselist)),
            (SCAN_ACCEPTANCES_NAME, self._layout.acceptances(caselist)),
        )

    def _saved_files(self, caselist: str) -> list[tuple[str, Path]]:
        files = [(name, local) for name, local in self._restored_files(caselist) if local.is_file()]
        review = self._layout.review(caselist)
        if review.is_dir():
            files.extend(
                (f"{REVIEW_DIRECTORY_NAME}/{one.name}", one)
                for one in sorted(review.iterdir())
                if one.is_file() and one.suffix == ".csv"
            )
        return files

    # --------------------------------------------------------------------------------------------
    # The seed, and the coach's files
    # --------------------------------------------------------------------------------------------

    async def plan_seed(self, caselists: Sequence[str]) -> SeedPlan:
        """What :meth:`seed` would copy up: each caselist with any landscape state on this machine."""
        planned: list[SeededCaselist] = []
        for caselist in caselists:
            files = self._saved_files(caselist)
            if not files:
                continue
            acceptances = self._layout.acceptances(caselist)
            planned.append(
                SeededCaselist(
                    caselist=caselist,
                    cache_entries=(await self.cache_counts(caselist)).entries,
                    acceptances=len(acceptances.read_text(encoding="utf-8").splitlines())
                    if acceptances.is_file()
                    else 0,
                    review_files=sum(1 for name, _ in files if name.startswith(f"{REVIEW_DIRECTORY_NAME}/")),
                )
            )
        return SeedPlan(caselists=tuple(planned), already_seeded=await self.is_seeded())

    async def seed(self, caselists: Sequence[str], *, replace: bool) -> SeedPlan:
        """Copy this machine's state of `caselists` to the bucket, then write the marker.

        Refused when the bucket was seeded already, unless `replace`. The marker goes last, so a seed
        stopped part-way leaves a bucket no report restores from.
        """
        plan = await self.plan_seed(caselists)
        if plan.already_seeded and not replace:
            raise LandscapeStateAlreadySeeded
        for one in plan.caselists:
            for name, local in self._saved_files(one.caselist):
                await self._bucket.put_file(landscape_state_key(one.caselist, name), local)
        marker = {
            "schema": 1,
            "seeded_at": self._clock().isoformat(),
            "replaced": plan.already_seeded,
            "caselists": {one.caselist: one.cache_entries for one in plan.caselists},
        }
        with tempfile.TemporaryDirectory(prefix=".landscape-seed-") as scratch:
            path = Path(scratch) / "seeded.json"
            path.write_text(json.dumps(marker, sort_keys=True) + "\n", encoding="utf-8")
            await self._bucket.put_file(SEEDED_MARKER_KEY, path)
        return SeedPlan(caselists=plan.caselists, already_seeded=plan.already_seeded, written=True)

    async def fetch_review(self, caselist: str, into: Path) -> tuple[Path, ...]:
        """Copy `caselist`'s review queue and placements listing from the bucket into `into`.

        Reads only. A caselist with none saved yet copies nothing.
        """
        prefix = landscape_state_key(caselist, REVIEW_DIRECTORY_NAME) + "/"
        fetched: list[Path] = []
        for one in await self._bucket.list_objects(prefix):
            name = one.key.removeprefix(prefix)
            if "/" in name or not name.endswith(".csv"):
                continue
            destination = into / name
            await self._bucket.get_file(one.key, destination)
            fetched.append(destination)
        return tuple(fetched)


def _taxonomy_moves(
    before: CacheCounts, after: CacheCounts
) -> tuple[tuple[str, ...], int, frozenset[tuple[str, str]]]:
    """Each topic the run moved to a taxonomy version it did not hold, the entries that left with it, and
    the `(topic, version)` pairs it left: the only entries a save may drop."""
    moves: list[str] = []
    replaced = 0
    left: set[tuple[str, str]] = set()
    for topic in sorted({topic for topic, _ in before.by_version}):
        old, new = before.versions_of(topic), after.versions_of(topic)
        gone = old - new
        if not gone or not new - old:
            continue
        moves.append(f"{topic}: {'+'.join(sorted(gone))} -> {'+'.join(sorted(new - old))}")
        left.update((topic, version) for version in gone)
        replaced += sum(
            count for (t, version), count in before.by_version.items() if t == topic and version in gone
        )
    return tuple(moves), replaced, frozenset(left)
