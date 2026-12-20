#!/usr/bin/env python3
"""How the aggregate rebuild scales, and where its time goes (`v1-e31-t10`, Goal criterion ac1).

Modes, each printing one JSON line of counts, seconds and shares, and nothing else: never a word
of a card, a tag, a cite, a path, a school or a team.

* **`synthetic --sources N [N ...]`** builds a synthetic store of invented words for each size in a
  temporary directory and times its rebuild. Cards are passages of invented articles, drawn by
  preferential attachment so that popular cards recur and distinct bodies grow more slowly than
  sources; a drawn card is an exact copy, a copy with a word changed, a cut, a longer extent of the
  article, an abbreviated disclosure or a cite-only entry.
* **`real --data-dir DIR --caselist SLUG`** times the rebuild of a caselist's current version
  directory in an existing store, **read-only**: the aggregates it makes are rendered to a SHA-256 in
  memory and never written, and nothing else is written either. The JSON says whether that digest is
  the store's own `occurrences.jsonl`'s, which is a check that the measured rebuild is the one the
  store was built by. With `--from-state` the cards are placed from the directory's own placement
  state, as a weekly run places them: no document is read and no body signed, so the seconds are what
  a week pays whatever it adds (`v1-e31-t39`). The sources come from the index, so the per-source
  files need not be there, and reading their header lines is not timed. A state the rebuild would not
  use is refused.

* **`replay --data-dir DIR --caselist SLUG --weeks N`** (`v1-e31-t39`) places a caselist's last N weeks
  again, each from the state the one before it leaves, as weekly runs do, and every card once more with
  nothing stored; **read-only** too. A week's cards come from the directory's placement state (or the
  one at `--state`), so no document is needed, and its new bodies are signed. The seconds of a week are
  what a weekly rebuild takes but for reading its new documents; the last week's table and state must be
  byte for byte the whole placement's, and the JSON says whether they are, and whether the table is the
  store's own. `whole_seconds` is what a week took before `v1-e31-t39`, every signature given and every
  body clustered, and the new `components` phase, which that week did not have.

All time the rebuild by phase, by wrapping each step of the placer and the clusterer: reading the
documents, fingerprints, body words, `CutIndex`, MinHash, band pairs and Jaccard, the joins of copies,
the cut step, finding the components new bodies reach, naming components, linking, and writing. With
`--components` (always on in `real`) they also count the dependency components of the clusterer: the
bodies a week of new sources reaches through a band pair with Jaccard at the threshold, a confirmed
containment, or (for a short body) a body holding both its
ends, which is what an incremental placement would have to re-cluster. Each of the last `--weeks`
weeks is counted, its new bodies (those no placed source of an earlier snapshot holds) against the
bodies first seen before it, and separately the last `--new-share` of placed sources by first snapshot.
Each is counted with every too-common edge kept, and with the edges of a short body whose both-end
holders span ten or more components dropped.
"""

from __future__ import annotations

import argparse
import asyncio
import bisect
import contextlib
import functools
import hashlib
import itertools
import json
import logging
import multiprocessing
import random
import resource
import sys
import tempfile
import time
from array import array
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import debate_core.application.caselist_card_stats as card_stats
import debate_core.evidence.near_duplicates as near
import debate_core.evidence.placed_components as placed_components
from debate_core.application.caselist.evidence_listing import LocalEvidence
from debate_core.application.caselist.parse_sources import enumerate_sources, live_disclosures
from debate_core.application.caselist.parse_workers import InProcessParseRunner
from debate_core.application.caselist.suppression import RecordedSuppressionList, load_suppression_state
from debate_core.application.caselist_card_stats import CardPlacer
from debate_core.application.caselist_parse import CaselistParseService, ParsePlan
from debate_core.application.ports.parsed_store import (
    OCCURRENCES_NAME,
    DocumentRecord,
    OccurrenceRecord,
    SourceEntry,
    parse_version_directory,
)
from debate_core.application.ports.placement_state import PLACEMENT_STATE_NAME, PlacedCard, PlacementState
from debate_core.domain.caselist import SnapshotDate, SourceDocument, SourceOrigin
from debate_core.domain.debate_files import (
    CardCompleteness,
    FileImportProvenance,
    FormattingSpan,
    ParsedCard,
    ParsedDocument,
)
from debate_core.domain.style_profile import RunEmphasis, StyleMatchSource
from debate_core.evidence.abbreviated_links import default_ellipsis_markers
from debate_core.evidence.near_duplicates import NearDuplicateThresholds
from debate_core.integrations.local import FsEvidenceObjectStore
from debate_core.integrations.local.parsed_store import LocalParsedStore
from debate_core.integrations.local.placement_state_file import (
    read_placement_state_file,
    write_placement_state_file,
)
from debate_core.integrations.local.suppression_list import local_suppression_list_file

#: A short body whose both-end holders span at least this many components is too common whatever
#: happens inside them: clusters never cross components, and `too_common` needs more than eight.
SATURATED_COMPONENTS = near.MAX_CONTAINER_CLUSTERS + 2

SYNTHETIC_CASELIST = "synthcl26"
SYNTHETIC_PARSER_VERSION = "2031.01.01-synthetic-1"
SYNTHETIC_PROFILE_VERSION = "synthetic-profile-1"
SYNTHETIC_WEEKS = 12
SYNTHETIC_SEED = 20261106


# ------------------------------------------------------------------------------------------------
# Timing the phases
# ------------------------------------------------------------------------------------------------


class PhaseClock:
    """Wraps the rebuild's steps while it is entered, and adds up each one's seconds and calls."""

    def __init__(self) -> None:
        self.seconds: Counter[str] = Counter()
        self.calls: Counter[str] = Counter()
        self._restore: list[tuple[object, str, object]] = []

    def _wrap(self, owner: object, name: str, phase: str) -> None:
        original = getattr(owner, name)
        clock = self

        if asyncio.iscoroutinefunction(original):

            @functools.wraps(original)
            async def timed_async(*args: Any, **kwargs: Any) -> Any:
                started = time.perf_counter()
                try:
                    return await original(*args, **kwargs)
                finally:
                    clock.seconds[phase] += time.perf_counter() - started
                    clock.calls[phase] += 1

            setattr(owner, name, timed_async)
        else:

            @functools.wraps(original)
            def timed(*args: Any, **kwargs: Any) -> Any:
                started = time.perf_counter()
                try:
                    return original(*args, **kwargs)
                finally:
                    clock.seconds[phase] += time.perf_counter() - started
                    clock.calls[phase] += 1

            setattr(owner, name, timed)
        self._restore.append((owner, name, original))

    def __enter__(self) -> PhaseClock:
        self._wrap(LocalParsedStore, "read_document", "read_document")
        self._wrap(LocalParsedStore, "write_aggregates", "write")
        self._wrap(LocalParsedStore, "read_placement_state", "state_read")
        self._wrap(LocalParsedStore, "write_placement_state", "state_write")
        self._wrap(DocumentRecord, "to_parsed_document", "to_parsed")
        self._wrap(CardPlacer, "add", "placer_add")
        self._wrap(CardPlacer, "placements", "placements")
        self._wrap(near.BodyWords, "__init__", "body_words")
        self._wrap(near.CutIndex, "__init__", "cut_index")
        self._wrap(near.BodyWords, "shingle_texts", "shingle_texts")
        self._wrap(near.CutIndex, "copies", "copies_pairs")
        self._wrap(near, "minhash_signature", "minhash")
        self._wrap(near, "_join_copies", "join_copies")
        self._wrap(near, "_join_cuts_to_their_one_container", "cut_step")
        self._wrap(card_stats, "place_bodies", "cluster_total")
        self._wrap(placed_components, "_components_reached", "reach")
        self._wrap(placed_components, "_components", "components")
        self._wrap(CardPlacer, "state", "state_made")
        return self

    def __exit__(self, *_: object) -> None:
        for owner, name, original in reversed(self._restore):
            setattr(owner, name, original)
        self._restore.clear()

    def phases(self, total: float, write: float) -> dict[str, float]:
        """The rebuild's seconds by phase; `order_and_rest` is what no wrapped step accounts for."""
        s = self.seconds
        clustered = sum(
            s[name]
            for name in (
                "cut_index",
                "minhash",
                "shingle_texts",
                "join_copies",
                "copies_pairs",
                "cut_step",
                "reach",
                "components",
            )
        )
        phases = {
            "read_documents": s["read_document"] + s["to_parsed"],
            "fingerprints": s["placer_add"],
            "body_words": s["body_words"],
            "cut_index": s["cut_index"],
            "minhash": s["minhash"] + s["shingle_texts"],
            "band_pairs_and_jaccard": s["cluster_total"] - clustered,
            "joins_of_copies": s["join_copies"] + s["copies_pairs"],
            "cut_step": s["cut_step"],
            "finding_what_is_reached": s["reach"],
            "components": s["components"],
            "linking": s["placements"] - s["body_words"] - s["cluster_total"],
            "writing": write,
            "state_read": s["state_read"],
            "state_made": s["state_made"],
            "state_write": s["state_write"],
        }
        phases["plan_ordering_and_rest"] = total - sum(phases.values())
        return {name: round(seconds, 2) for name, seconds in phases.items()}


@dataclass
class Captured:
    """What the components count needs from one rebuild, kept from it rather than computed again."""

    index: near.CutIndex | None = None
    state: PlacementState | None = None
    """The placement state the rebuild would have written: each body's signature, each source's cards."""

    def holders(self) -> dict[str, set[str]]:
        """Each distinct full body's fingerprint, to the sources holding it."""
        found: defaultdict[str, set[str]] = defaultdict(set)
        for sha256, cards in (self.state.sources if self.state is not None else {}).items():
            for card in cards:
                if card.completeness is CardCompleteness.FULL:
                    found[card.fingerprint].add(sha256)
        return dict(found)


@contextlib.contextmanager
def capturing(captured: Captured) -> Iterator[None]:
    """Keep the rebuild's `CutIndex`."""
    original_init = near.CutIndex.__init__

    def init(self: near.CutIndex, *args: Any, **kwargs: Any) -> None:
        original_init(self, *args, **kwargs)
        captured.index = self

    near.CutIndex.__init__ = init  # type: ignore[method-assign]
    try:
        yield
    finally:
        near.CutIndex.__init__ = original_init  # type: ignore[method-assign]


# ------------------------------------------------------------------------------------------------
# A store the rebuild reads and never writes
# ------------------------------------------------------------------------------------------------


class ReadOnlyParsedStore(LocalParsedStore):
    """Reads as the local store does. The aggregates are rendered to a digest and dropped."""

    def __init__(self, data_dir: Path, captured: Captured, *, from_state: bool) -> None:
        super().__init__(data_dir)
        self._captured = captured
        self._from_state = from_state
        self.occurrences_sha256: str | None = None
        self.rows = 0
        self.writing_seconds = 0.0
        self.state_bytes = 0
        self.state_seconds = 0.0

    async def write_source(self, *args: object, **kwargs: object) -> None:
        raise RuntimeError("the measurement writes no per-source file")

    async def read_entries(
        self, caselist: str, version: str, *, snapshot: str | None = None
    ) -> tuple[SourceEntry, ...]:
        """With `from_state`, from the index, which repeats every aggregated source's header line: so a
        copy that holds the aggregates and the state and not every per-source file can be measured."""
        if self._from_state and snapshot is None:
            index = await self.read_index(caselist, version)
            if index is not None:
                return index
        return await super().read_entries(caselist, version, snapshot=snapshot)

    async def read_document(self, caselist: str, version: str, sha256: str) -> DocumentRecord | None:
        if self._from_state:
            raise SystemExit(
                "the rebuild does not use this directory's placement state; measure without --from-state"
            )
        return await super().read_document(caselist, version, sha256)

    async def read_placement_state(self, caselist: str, version: str) -> PlacementState | None:
        """The store's own state with `from_state`; without it none, so the rebuild timed is a full one."""
        return await super().read_placement_state(caselist, version) if self._from_state else None

    async def write_placement_state(self, caselist: str, version: str, state: PlacementState) -> None:
        """Written to a temporary file outside the data directory, to measure its size, and deleted."""
        self._captured.state = state
        started = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix="placement-state-size-") as scratch:
            path = Path(scratch) / "placement-state.sqlite"
            write_placement_state_file(path, state)
            self.state_bytes = path.stat().st_size
        self.state_seconds = time.perf_counter() - started

    async def write_aggregates(
        self,
        caselist: str,
        version: str,
        *,
        index: Sequence[SourceEntry],
        failures: Sequence[SourceEntry],
        occurrences: Iterable[OccurrenceRecord],
    ) -> None:
        started = time.perf_counter()
        digest = hashlib.sha256()
        for row in occurrences:
            digest.update(f"{_render(row)}\n".encode())
            self.rows += 1
        for record in (*index, *failures):
            _render(record)
        self.occurrences_sha256 = digest.hexdigest()
        self.writing_seconds += time.perf_counter() - started


def _render(record: OccurrenceRecord | SourceEntry) -> str:
    """A line as the local store writes it."""
    return json.dumps(
        record.model_dump(mode="json"), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )


@dataclass(frozen=True)
class _Versions:
    """The parser the service is built with: its versions alone. Nothing is parsed."""

    parser_version: str
    profile_version: str

    def parse(self, *args: object, **kwargs: object) -> ParsedDocument:
        raise RuntimeError("the measurement parses nothing")


# ------------------------------------------------------------------------------------------------
# The rebuild, timed
# ------------------------------------------------------------------------------------------------


class _Paths(logging.Handler):
    """The rebuild's own line: placed from the state, or rebuilt in full and why."""

    def __init__(self) -> None:
        super().__init__(logging.INFO)
        self.lines: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        message = record.getMessage()
        if "placement state" in message or "in full" in message:
            self.lines.append(message.split(": ", 1)[1])


@contextlib.contextmanager
def rebuild_lines() -> Iterator[list[str]]:
    """The lines a rebuild logs on how it placed its cards, as it logs them."""
    paths = _Paths()
    logger = logging.getLogger("debate_core.application.caselist_parse")
    level = logger.level
    logger.addHandler(paths)
    logger.setLevel(logging.INFO)
    try:
        yield paths.lines
    finally:
        logger.removeHandler(paths)
        logger.setLevel(level)


async def service_over(
    store: LocalParsedStore, data_dir: Path, caselist: str, version: str | None, *, markers: tuple[str, ...]
) -> tuple[CaselistParseService, ParsePlan]:
    """The parse service over `store`, and the plan of a run that parses nothing."""
    names = await store.version_directories(caselist)
    if not names:
        raise SystemExit(f"no parsed version directory for {caselist}")
    chosen = version or max(names, key=parse_version_directory)
    entries = await store.read_entries(caselist, chosen)
    if not entries:
        raise SystemExit(f"{caselist}/{chosen} holds no source")
    parser_version, profile_version = Counter(
        (entry.parser_version, entry.profile_version) for entry in entries
    ).most_common(1)[0][0]
    objects = FsEvidenceObjectStore(data_dir)
    blobs = FsEvidenceObjectStore(data_dir, subdirectory=Path("blobs"))
    local = LocalEvidence(
        objects=objects, blobs=blobs, object_path_for=objects.path_for, blob_path_for=blobs.path_for
    )
    suppression = RecordedSuppressionList(local_suppression_list_file(data_dir))
    sources = await enumerate_sources(local, caselist)
    state = await load_suppression_state(suppression)
    plan = ParsePlan(
        caselist=caselist,
        version=chosen,
        new_version=False,
        superseded=None,
        parser_version=parser_version,
        profile_version=profile_version,
        snapshot=None,
        reparse=False,
        sources=sources,
        in_scope=len(sources),
        suppressed=0,
        to_parse=(),
        suppression=state,
    )
    thresholds = NearDuplicateThresholds()
    service = CaselistParseService(
        local=local,
        store=store,
        parser=_Versions(parser_version, profile_version),
        runner=InProcessParseRunner(),
        suppression=suppression,
        card_placer=lambda: CardPlacer(thresholds, markers),
        failure_rate_threshold=1.0,
        failure_rate_minimum_sources=1,
    )
    return service, plan


async def timed_rebuild(
    data_dir: Path,
    caselist: str,
    version: str | None,
    *,
    markers: tuple[str, ...],
    captured: Captured | None,
    from_state: bool = False,
) -> dict[str, Any]:
    """Rebuild `caselist`'s version directory read-only, by phase. `captured`, if given, is filled.

    With `from_state` the cards are placed from the directory's own placement state, as a weekly run
    places them, so no document is read and no body signed; `path` says whether the state was used."""
    holding = captured or Captured()
    store = ReadOnlyParsedStore(data_dir, holding, from_state=from_state)
    service, plan = await service_over(store, data_dir, caselist, version, markers=markers)
    chosen = plan.version
    clock = PhaseClock()
    with rebuild_lines() as paths, capturing(holding), clock:
        started = time.perf_counter()
        totals = await service._rebuild(plan)  # noqa: SLF001 - the rebuild alone, as a second run times it
        total = time.perf_counter() - started
    table = data_dir / "parsed" / caselist / chosen / OCCURRENCES_NAME
    stored = hashlib.sha256(table.read_bytes()).hexdigest() if table.is_file() else None
    bodies = holding.state.bodies if holding.state is not None else {}
    return {
        "caselist": caselist,
        "version": chosen,
        "sources": totals.sources,
        "parsed": totals.parsed,
        "cards": totals.cards,
        "occurrences": totals.occurrences,
        "clusters": totals.clusters,
        "path": paths,
        "distinct_full_bodies": len(bodies),
        "distinct_full_body_words": sum(len(body.words) for body in bodies.values()),
        "rebuild_seconds": round(total, 2),
        "phases_seconds": clock.phases(total, store.writing_seconds),
        "table_equals_the_stores": stored == store.occurrences_sha256 if stored is not None else None,
        "placement_state_bytes": store.state_bytes,
        "placement_state_write_seconds": round(store.state_seconds, 2),
        "_plan": plan,
    }


# ------------------------------------------------------------------------------------------------
# The dependency components
# ------------------------------------------------------------------------------------------------


class _Union:
    def __init__(self, members: Iterable[str]) -> None:
        self.parent = {member: member for member in members}

    def find(self, member: str) -> str:
        root = member
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[member] != root:
            self.parent[member], member = root, self.parent[member]
        return root

    def join(self, left: str, right: str) -> None:
        left, right = self.find(left), self.find(right)
        if left != right:
            self.parent[max(left, right)] = min(left, right)


@dataclass(frozen=True)
class DependencyEdges:
    """The clusterer's dependencies between distinct full bodies, from one rebuild's index."""

    joining: frozenset[tuple[str, str]]
    """Band pairs with Jaccard at the threshold, and confirmed containments: what clusters form along."""
    both_ends: dict[str, tuple[str, ...]]
    """For each short body, the bodies holding both its ends: what its too-common count reads."""


def dependency_edges(captured: Captured) -> DependencyEdges:
    bodies = captured.state.bodies if captured.state is not None else {}
    index = captured.index
    if index is None or len(index.fingerprints) != len(bodies):
        # Placed from the state, the rebuild indexed only what its new bodies reached, or nothing.
        vocabulary = captured.state.vocabulary if captured.state is not None else ()
        index = near.CutIndex(
            None,
            words=near.BodyWords.from_numbers(
                {name: body.words for name, body in bodies.items()}, vocabulary
            ),
            sizes={name: body.shingles for name, body in bodies.items()},
        )
    buckets: defaultdict[tuple[int, tuple[int, ...]], list[str]] = defaultdict(list)
    for fingerprint in index.fingerprints:
        signature = bodies[fingerprint].signature
        if signature is None:
            continue
        for band in range(near.LSH_BANDS):
            rows = tuple(signature[band * near.LSH_ROWS_PER_BAND : (band + 1) * near.LSH_ROWS_PER_BAND])
            buckets[(band, rows)].append(fingerprint)
    pairs = {
        (min(left, right), max(left, right))
        for members in buckets.values()
        for position, left in enumerate(members)
        for right in members[position + 1 :]
    }
    joining = {
        pair
        for pair in pairs
        if near.jaccard(index.sets[pair[0]], index.sets[pair[1]]) >= index.limits.jaccard
    }
    both_ends: dict[str, tuple[str, ...]] = {}
    for cut in index.fingerprints:
        for holder in index.candidates(cut):
            if index.holds(holder, cut):
                joining.add((min(cut, holder), max(cut, holder)))
        if index.size(cut) < near.SHORT_BODY_SHINGLES and index.holding_both_ends(cut):
            both_ends[cut] = tuple(index.holding_both_ends(cut))
    return DependencyEdges(frozenset(joining), both_ends)


def components(edges: DependencyEdges, members: set[str], *, bound_stock_phrases: bool) -> _Union:
    """The components of `members`; with `bound_stock_phrases`, a saturated short body's too-common
    edges dropped."""
    joined = _Union(members)
    for left, right in edges.joining:
        if left in members and right in members:
            joined.join(left, right)
    found = _Union(members)
    found.parent = dict(joined.parent)
    for cut, holders in edges.both_ends.items():
        if cut not in members:
            continue
        present = [holder for holder in holders if holder in members]
        if bound_stock_phrases and len({joined.find(holder) for holder in present}) >= SATURATED_COMPONENTS:
            continue
        for holder in present:
            found.join(cut, holder)
    return found


def reached(
    edges: DependencyEdges,
    bodies: set[str],
    new: set[str],
    *,
    bound_stock_phrases: bool,
    words: Mapping[str, int] | None = None,
) -> dict[str, Any]:
    """What an incremental placement would re-cluster for a week whose new bodies are `new`."""
    old = bodies - new
    before = components(edges, old, bound_stock_phrases=bound_stock_phrases)
    after = components(edges, bodies, bound_stock_phrases=bound_stock_phrases)
    sizes = Counter(before.find(body) for body in old)
    with_new = {after.find(body) for body in new}
    touched = {before.find(body) for body in old if after.find(body) in with_new}
    for cut, holders in edges.both_ends.items():
        if cut in old and any(holder in new for holder in holders):
            touched.add(before.find(cut))
    count = len(new) + sum(sizes[root] for root in touched)
    result: dict[str, Any] = {
        "stored_components": len(sizes),
        "largest_stored_components": [size for _, size in sizes.most_common(3)],
        "components_reached": len(touched),
        "bodies_to_recluster": count,
        "share_of_bodies_to_recluster": round(count / len(bodies), 4) if bodies else 0.0,
    }
    if words is not None:
        total = sum(words[body] for body in bodies)
        again = sum(words[body] for body in bodies if body in new or before.find(body) in touched)
        result["share_of_words_to_recluster"] = round(again / total, 4) if total else 0.0
    return result


def first_disclosed(plan: ParsePlan) -> dict[str, str]:
    """Each live source's first snapshot."""
    firsts: dict[str, str] = {}
    for source in plan.sources:
        live = live_disclosures(source, plan.suppression)
        if live:
            firsts[source.sha256] = min(disclosed.snapshot for disclosed in live)
    return firsts


def first_seen(captured: Captured, plan: ParsePlan) -> tuple[dict[str, str], dict[str, str]]:
    """Each placed source's first snapshot, and each distinct full body's: the earliest snapshot of any
    source holding it.

    Of the sources the directory places, not of every source the manifests list (`v1-e31-t39`). The
    manifests can list weeks the directory never parsed, which hold no body in it: chosen from the
    manifests, the newest week and the last 5% were both such sources on the Mac's store, and both
    counted no new body."""
    placed = captured.state.sources if captured.state is not None else {}
    sources = {sha256: first for sha256, first in first_disclosed(plan).items() if sha256 in placed}
    bodies = {body: min(sources[sha] for sha in holders) for body, holders in captured.holders().items()}
    return sources, bodies


def component_counts(captured: Captured, plan: ParsePlan, new_share: float, weeks: int) -> dict[str, Any]:
    """The edges and components, and what each of the last `weeks` weeks and the last `new_share` of the
    sources would reach: a week's new bodies against the bodies first seen before it."""
    started = time.perf_counter()
    edges = dependency_edges(captured)
    holders = captured.holders()
    sources, bodies = first_seen(captured, plan)
    words = {
        body: len(held.words) for body, held in (captured.state.bodies if captured.state else {}).items()
    }

    def counted(new_sources: int, new: set[str], among: set[str]) -> dict[str, Any]:
        return {
            "new_sources": new_sources,
            "new_bodies": len(new),
            "every_too_common_edge": reached(edges, among, new, bound_stock_phrases=False, words=words),
            "stock_phrases_bounded": reached(edges, among, new, bound_stock_phrases=True, words=words),
        }

    holding = [len(found) for found in edges.both_ends.values()]
    ordered = sorted(sources, key=lambda sha256: (sources[sha256], sha256))
    last = set(ordered[int(len(ordered) * (1 - new_share)) :])
    by_week: dict[str, Any] = {}
    for week in sorted(set(sources.values()))[-weeks:]:
        new = {body for body, first in bodies.items() if first == week}
        until = {body for body, first in bodies.items() if first <= week}
        by_week[week] = counted(sum(first == week for first in sources.values()), new, until)
    return {
        "joining_edges": len(edges.joining),
        "short_bodies_with_both_end_holders": len(holding),
        "both_end_pairs": sum(holding),
        "most_both_end_holders": max(holding, default=0),
        "sources_listed_and_not_placed": len(first_disclosed(plan)) - len(sources),
        "weeks": by_week,
        "last_share": {
            "share": new_share,
            **counted(len(last), {body for body, found in holders.items() if found <= last}, set(bodies)),
        },
        "seconds": round(time.perf_counter() - started, 2),
    }


# ------------------------------------------------------------------------------------------------
# The last weeks placed again
# ------------------------------------------------------------------------------------------------


class ReplayStore(ReadOnlyParsedStore):
    """The store as it was when only `placed` had been placed: its index without the later sources, and
    for its placement state the file the step before wrote, at `before`. Writes the new state to `after`,
    which the step after reads."""

    def __init__(self, data_dir: Path, placed: frozenset[str], before: Path | None, after: Path) -> None:
        super().__init__(data_dir, Captured(), from_state=True)
        self._placed = placed
        self._before = before
        self._after = after

    async def read_entries(
        self, caselist: str, version: str, *, snapshot: str | None = None
    ) -> tuple[SourceEntry, ...]:
        entries = await super().read_entries(caselist, version, snapshot=snapshot)
        return tuple(entry for entry in entries if entry.source_sha256 in self._placed)

    async def read_placement_state(self, caselist: str, version: str) -> PlacementState | None:
        return None if self._before is None else read_placement_state_file(self._before)

    async def write_placement_state(self, caselist: str, version: str, state: PlacementState) -> None:
        write_placement_state_file(self._after, state)


class ReplayPlacer(CardPlacer):
    """Takes a source's cards from a placement state of every source as though from its document: spells
    each word and numbers it afresh, and signs each new body unless `signed`."""

    def __init__(self, every: PlacementState, markers: tuple[str, ...], *, signed: bool) -> None:
        super().__init__(NearDuplicateThresholds(), markers)
        self._every = every
        if signed:
            self._signatures = {
                name: body.signature for name, body in every.bodies.items() if body.signature is not None
            }

    def _again(self, numbers: Iterable[int]) -> tuple[int, ...]:
        return self._number(map(self._every.vocabulary.__getitem__, numbers))

    def add(self, card: Any) -> PlacedCard:
        anchor = card.anchor
        placed = replace(
            card,
            short_cite_key=None if card.short_cite_key is None else self._again(card.short_cite_key),
            anchor=None
            if anchor is None
            else replace(
                anchor,
                short_cite_key=self._again(anchor.short_cite_key),
                opening_words=self._again(anchor.opening_words),
                closing_words=self._again(anchor.closing_words),
            ),
        )
        new = card.completeness is CardCompleteness.FULL and card.fingerprint not in self._words
        words = array("I", self._again(self._every.bodies[card.fingerprint].words)) if new else None
        self.add_placed(placed, words)
        return placed


async def replayed(
    data_dir: Path,
    caselist: str,
    state: Path,
    until: str,
    before: Path | None,
    after: Path,
    *,
    markers: tuple[str, ...],
    signed: bool,
) -> dict[str, Any]:
    """Place every source first disclosed by the week `until`, from the state at `before` if given."""
    every = read_placement_state_file(state)
    plan = (
        await service_over(
            ReadOnlyParsedStore(data_dir, Captured(), from_state=True),
            data_dir,
            caselist,
            None,
            markers=markers,
        )
    )[1]
    firsts = {sha256: first for sha256, first in first_disclosed(plan).items() if sha256 in every.sources}
    placed = frozenset(sha256 for sha256, first in firsts.items() if first <= until)
    store = ReplayStore(data_dir, placed, before, after)
    service, plan = await service_over(store, data_dir, caselist, None, markers=markers)
    service._card_placer = lambda: ReplayPlacer(every, markers, signed=signed)  # noqa: SLF001

    async def cards_of(plan: ParsePlan, source: Any, path: str) -> Any:
        return every.sources[source.sha256]

    service._cards_of = cards_of  # type: ignore[method-assign]  # noqa: SLF001 - the documents are not read
    added = (
        frozenset(sha256 for sha256 in placed if firsts[sha256] == until) if before is not None else placed
    )
    clock, holding = PhaseClock(), Captured()
    with rebuild_lines() as paths, capturing(holding), clock:
        started = time.perf_counter()
        totals = await service._rebuild(plan, added)  # noqa: SLF001 - the rebuild alone
        total = time.perf_counter() - started
    written = read_placement_state_file(after)
    indexed = holding.index.fingerprints if holding.index is not None else []
    table = data_dir / "parsed" / caselist / plan.version / OCCURRENCES_NAME
    return {
        "until": until,
        "new_sources": len(added),
        "cards": totals.cards,
        "distinct_full_bodies": len(written.bodies),
        "bodies_clustered": len(indexed),
        "share_of_bodies_clustered": round(len(indexed) / len(written.bodies), 4) if written.bodies else 0.0,
        "bodies_signed": clock.calls["minhash"],
        "rebuild_seconds": round(total, 2),
        "phases_seconds": clock.phases(total, store.writing_seconds),
        "path": paths,
        "table_sha256": store.occurrences_sha256,
        "state_sha256": hashlib.sha256(after.read_bytes()).hexdigest(),
        "table_equals_the_stores": hashlib.sha256(table.read_bytes()).hexdigest() == store.occurrences_sha256,
        "peak_resident_bytes": _peak_resident_bytes(),
    }


def _replayed(arguments: dict[str, Any]) -> dict[str, Any]:
    return asyncio.run(replayed(**arguments))


def replay(
    data_dir: Path, caselist: str, state: Path | None, weeks: int, *, markers: tuple[str, ...]
) -> dict[str, Any]:
    """The last `weeks` weeks one after another, and everything at once, each in a process of its own.

    The state before the first of them and the whole placement are made side by side; the weeks, whose
    seconds are the point, run alone."""
    store = LocalParsedStore(data_dir)
    version = max(asyncio.run(store.version_directories(caselist)), key=parse_version_directory)
    chosen = state or data_dir / "parsed" / caselist / version / PLACEMENT_STATE_NAME
    every = read_placement_state_file(chosen)
    reader = ReadOnlyParsedStore(data_dir, Captured(), from_state=True)
    plan = asyncio.run(service_over(reader, data_dir, caselist, None, markers=markers))[1]
    dates = sorted({first for sha256, first in first_disclosed(plan).items() if sha256 in every.sources})
    if not 1 <= weeks < len(dates):
        raise SystemExit(f"the store's sources were first seen in {len(dates)} weeks: --weeks is fewer")
    del every
    with (
        tempfile.TemporaryDirectory(prefix="placement-replay-") as scratch,
        ProcessPoolExecutor(
            2, mp_context=multiprocessing.get_context("spawn"), max_tasks_per_child=1
        ) as pool,
    ):
        root = Path(scratch)
        common: dict[str, Any] = {
            "data_dir": data_dir,
            "caselist": caselist,
            "state": chosen,
            "markers": markers,
        }
        whole = pool.submit(
            _replayed,
            {**common, "until": dates[-1], "before": None, "after": root / "whole", "signed": True},
        )
        base = pool.submit(
            _replayed,
            {**common, "until": dates[-1 - weeks], "before": None, "after": root / "0", "signed": True},
        )
        results = {"whole": whole.result(), "before_the_weeks": base.result()}
        placed: list[dict[str, Any]] = []
        for number, week in enumerate(dates[-weeks:]):
            step = {
                "until": week,
                "before": root / str(number),
                "after": root / str(number + 1),
                "signed": False,
            }
            placed.append(pool.submit(_replayed, {**common, **step}).result())
    return {
        "caselist": caselist,
        "version": version,
        "weeks_seconds": [week["rebuild_seconds"] for week in placed],
        "whole_seconds": results["whole"]["rebuild_seconds"],
        "last_table_equals_the_wholes": placed[-1]["table_sha256"] == results["whole"]["table_sha256"],
        "last_state_equals_the_wholes": placed[-1]["state_sha256"] == results["whole"]["state_sha256"],
        "weeks": placed,
        **results,
    }


# ------------------------------------------------------------------------------------------------
# Synthetic stores
# ------------------------------------------------------------------------------------------------

_SYLLABLES = [
    onset + rest for onset in "bdfgklmnprstvz" for rest in ("a", "e", "i", "o", "u", "ar", "en", "ol")
]


@dataclass
class _Card:
    element: int
    text: str
    completeness: CardCompleteness
    short_cite: str


class SyntheticCorpus:
    """Invented articles; cards are passages of them, drawn by preferential attachment."""

    def __init__(self, seed: int) -> None:
        self.rng = random.Random(seed)
        words: set[str] = set()
        while len(words) < 6000:
            words.add("".join(self.rng.choice(_SYLLABLES) for _ in range(self.rng.choice((2, 2, 3, 3, 4)))))
        self.words = sorted(words)
        self.cumulative = list(
            itertools.accumulate(1.0 / (rank + 1) ** 1.05 for rank in range(len(self.words)))
        )
        self.articles: list[tuple[list[str], str]] = []
        self.passages: list[tuple[int, int, int]] = []
        self.draws: list[int] = []

    def _text(self, length: int) -> list[str]:
        total = self.cumulative[-1]
        return [
            self.words[bisect.bisect_left(self.cumulative, self.rng.random() * total)] for _ in range(length)
        ]

    def _new_passage(self) -> int:
        if self.articles and self.rng.random() < 0.4:
            article = self.rng.randrange(len(self.articles))
        else:
            author = self._text(1)[0].capitalize()
            year = self.rng.choice((24, 25, 26))
            self.articles.append((self._text(self.rng.randint(400, 1600)), f"{author} {year}"))
            article = len(self.articles) - 1
        words, _ = self.articles[article]
        length = self.rng.randint(25, 60) if self.rng.random() < 0.15 else self.rng.randint(80, 700)
        length = min(length, len(words))
        start = self.rng.randint(0, len(words) - length)
        self.passages.append((article, start, length))
        return len(self.passages) - 1

    def draw(self) -> int:
        new_rate = min(0.7, 0.7 * (max(len(self.draws), 1) / 2000) ** -0.37)
        passage = (
            self.rng.choice(self.draws)
            if self.draws and self.rng.random() >= new_rate
            else self._new_passage()
        )
        self.draws.append(passage)
        return passage

    def card(self, passage: int, element: int) -> _Card:
        article, start, length = self.passages[passage]
        words, short_cite = self.articles[article]
        kept = words[start : start + length]
        roll = self.rng.random()
        if roll < 0.72:
            return _Card(element, " ".join(kept) + ".", CardCompleteness.FULL, short_cite)
        if roll < 0.80 and length > 12:
            changed = list(kept)
            changed[self.rng.randrange(6, length - 6)] = self.rng.choice(self.words)
            return _Card(element, " ".join(changed) + ".", CardCompleteness.FULL, short_cite)
        if roll < 0.88 and length > 30:
            keep = self.rng.randint(max(20, length // 5), length - 5)
            offset = self.rng.randint(0, length - keep)
            return _Card(
                element, " ".join(kept[offset : offset + keep]) + ".", CardCompleteness.FULL, short_cite
            )
        if roll < 0.92:
            first = max(0, start - self.rng.randint(0, 60))
            last = min(len(words), start + length + self.rng.randint(0, 60))
            return _Card(element, " ".join(words[first:last]) + ".", CardCompleteness.FULL, short_cite)
        if roll < 0.97:
            opening, closing = self.rng.randint(3, 8), self.rng.randint(3, 8)
            text = f"{' '.join(kept[:opening])} … {' '.join(kept[-closing:])}"
            return _Card(element, text, CardCompleteness.ABBREVIATED, short_cite)
        return _Card(element, "", CardCompleteness.CITE_ONLY, short_cite)


def _spans(text: str) -> tuple[FormattingSpan, ...]:
    """Underline and highlight stretches, about one every twelve words, as real cards carry."""
    spans: list[FormattingSpan] = []
    for number, start in enumerate(range(0, max(len(text) - 30, 0), 70)):
        spans.append(
            FormattingSpan(
                emphasis=RunEmphasis.UNDERLINE,
                start_offset=start,
                end_offset=start + 30,
                rule_id="synthetic-underline",
                match_source=StyleMatchSource.VERBATIM,
            )
        )
        if number % 2 == 0:
            spans.append(
                FormattingSpan(
                    emphasis=RunEmphasis.HIGHLIGHT,
                    highlight_color="cyan",
                    start_offset=start + 5,
                    end_offset=start + 25,
                    rule_id="synthetic-highlight",
                    match_source=StyleMatchSource.VERBATIM,
                )
            )
    return tuple(spans)


class _SyntheticParser:
    parser_version = SYNTHETIC_PARSER_VERSION
    profile_version = SYNTHETIC_PROFILE_VERSION

    def __init__(self, documents: dict[str, list[_Card]]) -> None:
        self.documents = documents

    def parse(
        self,
        content: bytes,
        source: SourceDocument,
        *,
        source_path: str,
        snapshot: SnapshotDate | None = None,
        camp: str | None = None,
    ) -> ParsedDocument:
        assert snapshot is not None
        return ParsedDocument(
            source_sha256=source.sha256,
            source_path=source_path,
            parser_version=SYNTHETIC_PARSER_VERSION,
            profile_version=SYNTHETIC_PROFILE_VERSION,
            cards=tuple(
                ParsedCard(
                    tag="An invented claim",
                    short_cite=card.short_cite,
                    full_cite=f"{card.short_cite} (Invented Author, Fictional Quarterly)",
                    evidence_text=card.text,
                    completeness=card.completeness,
                    formatting_spans=_spans(card.text),
                    match_source=StyleMatchSource.VERBATIM,
                    confidence=1.0,
                    provenance=FileImportProvenance(
                        source_sha256=source.sha256,
                        source_path=source_path,
                        origin=SourceOrigin.CASELIST_ARCHIVE,
                        caselist=SYNTHETIC_CASELIST,
                        snapshot=snapshot,
                        first_element_index=card.element,
                        last_element_index=card.element + 2,
                        parser_version=SYNTHETIC_PARSER_VERSION,
                        profile_version=SYNTHETIC_PROFILE_VERSION,
                    ),
                )
                for card in self.documents[source.sha256]
            ),
        )


def synthetic_service(
    data_dir: Path,
    sources: int,
    seed: int,
    *,
    new_share: float = 0.0,
    with_the_new_week: bool = True,
    incremental: bool = True,
) -> CaselistParseService:
    """A synthetic store of `sources` sources over twelve weeks, and the parse service over it.

    With `new_share`, the last share of the sources by number are a thirteenth week's, listed only when
    `with_the_new_week`: the week an incremental rebuild is timed on. The corpus is drawn from `seed`
    alone, so the same call in another process makes the same sources."""
    corpus = SyntheticCorpus(seed)
    documents: dict[str, list[_Card]] = {}
    manifests: defaultdict[str, list[dict[str, object]]] = defaultdict(list)
    first = date(2026, 8, 4)
    weeks = [(first + timedelta(days=7 * week)).isoformat() for week in range(SYNTHETIC_WEEKS + 1)]
    first_new = sources - round(sources * new_share)
    per_week = -(-first_new // SYNTHETIC_WEEKS)
    for number in range(sources):
        week = number // per_week if number < first_new else SYNTHETIC_WEEKS
        content = f"synthetic source {seed}-{number}".encode()
        sha = hashlib.sha256(content).hexdigest()
        blob = data_dir / "blobs" / "sha256" / sha[0:2] / sha[2:4] / sha
        blob.parent.mkdir(parents=True, exist_ok=True)
        blob.write_bytes(content)
        documents[sha] = [corpus.card(corpus.draw(), 3 * k) for k in range(corpus.rng.randint(12, 32))]
        path = f"Invented School/Team {number}/round-{number}.docx"
        listed = [(weeks[week], path)]
        if week + 1 < SYNTHETIC_WEEKS and corpus.rng.random() < 0.10:
            listed.append((weeks[week + 1], path))
        if corpus.rng.random() < 0.03:
            listed.append((weeks[week], f"Invented School/Team {number}b/copy-{number}.docx"))
        if number >= first_new and not with_the_new_week:
            continue
        for snapshot, at in listed:
            manifests[snapshot].append(
                {
                    "kind": "member",
                    "classification": "NEW",
                    "path": at,
                    "sha256": sha,
                    "byte_size": len(content),
                    "format": "DOCX",
                }
            )
    for snapshot, rows in manifests.items():
        manifest = data_dir / "objects" / "manifests" / SYNTHETIC_CASELIST / f"{snapshot}.jsonl"
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    objects = FsEvidenceObjectStore(data_dir)
    blobs = FsEvidenceObjectStore(data_dir, subdirectory=Path("blobs"))
    return CaselistParseService(
        local=LocalEvidence(
            objects=objects, blobs=blobs, object_path_for=objects.path_for, blob_path_for=blobs.path_for
        ),
        store=LocalParsedStore(data_dir),
        parser=_SyntheticParser(documents),
        runner=InProcessParseRunner(),
        suppression=RecordedSuppressionList(local_suppression_list_file(data_dir)),
        card_placer=lambda: CardPlacer(NearDuplicateThresholds(), SYNTHETIC_MARKERS),
        failure_rate_threshold=1.0,
        failure_rate_minimum_sources=1,
        incremental_rebuild=incremental,
    )


async def build_synthetic_store(data_dir: Path, sources: int, seed: int, *, aggregates: bool = False) -> None:
    """A parsed synthetic store of `sources` sources over twelve weeks; with `aggregates`, rebuilt."""
    service = synthetic_service(data_dir, sources, seed)
    if not aggregates:

        async def parse_only(plan: ParsePlan, added: frozenset[str] = frozenset()) -> None:
            return None

        service._rebuild = parse_only  # type: ignore[method-assign]  # noqa: SLF001 - the rebuild is what is timed after
    await service.run(await service.plan(SYNTHETIC_CASELIST))


async def incremental_step(
    data_dir: Path, sources: int, seed: int, new_share: float, step: str
) -> dict[str, Any]:
    """One step of the incremental measurement over a kept data directory (`v1-e31-t10`, ac3):

    * `prepare`: the store without its last week, parsed and rebuilt in full, which writes the state;
    * `week`: the last week listed, its sources parsed and the rebuild placed from the state;
    * `full`: the same store rebuilt in full, the setting off, the table compared with the week's.
    """
    if step == "prepare" and data_dir.exists() and any(data_dir.iterdir()):
        raise SystemExit("prepare wants an empty or absent data directory")
    data_dir.mkdir(parents=True, exist_ok=True)
    service = synthetic_service(
        data_dir,
        sources,
        seed,
        new_share=new_share,
        with_the_new_week=step != "prepare",
        incremental=step != "full",
    )
    timed: dict[str, float] = {}
    rebuild = service._rebuild  # noqa: SLF001 - the rebuild is what is timed

    async def timed_rebuild(plan: ParsePlan, added: frozenset[str] = frozenset()) -> Any:
        started = time.perf_counter()
        try:
            return await rebuild(plan, added)
        finally:
            timed["rebuild"] = time.perf_counter() - started

    service._rebuild = timed_rebuild  # type: ignore[method-assign]  # noqa: SLF001
    clock = PhaseClock()
    started = time.perf_counter()
    with rebuild_lines() as paths, clock:
        report = await service.run(await service.plan(SYNTHETIC_CASELIST))
    run_seconds = time.perf_counter() - started
    directory = data_dir / "parsed" / SYNTHETIC_CASELIST / SYNTHETIC_PARSER_VERSION
    table = hashlib.sha256((directory / OCCURRENCES_NAME).read_bytes()).hexdigest()
    state = directory / "placement-state.sqlite"
    noted = data_dir / "week-table.sha256"
    state_digest = hashlib.sha256(state.read_bytes()).hexdigest()
    if step == "week":
        noted.write_text(f"{table}\n{state_digest}\n")
    totals = report.store
    assert totals is not None
    result: dict[str, Any] = {
        "step": step,
        "sources": totals.sources,
        "parsed_this_run": report.parsed,
        "cards": totals.cards,
        "distinct_full_bodies_signed": clock.calls["minhash"],
        "rebuild_seconds": round(timed["rebuild"], 2),
        "run_seconds": round(run_seconds, 2),
        "phases_seconds": clock.phases(timed["rebuild"], clock.seconds["write"]),
        "path": paths,
        "state_bytes": state.stat().st_size,
        "occurrences_bytes": (directory / OCCURRENCES_NAME).stat().st_size,
    }
    if step == "full" and noted.is_file():
        result["table_equals_the_weeks"], result["state_equals_the_weeks"] = (
            one == other for one, other in zip(noted.read_text().split(), (table, state_digest), strict=True)
        )
    return result


SYNTHETIC_MARKERS = ("…",)


# ------------------------------------------------------------------------------------------------
# The command
# ------------------------------------------------------------------------------------------------


async def measure(
    data_dir: Path,
    caselist: str,
    version: str | None,
    *,
    markers: tuple[str, ...],
    with_components: bool,
    new_share: float,
    weeks: int = 4,
    from_state: bool = False,
) -> dict[str, Any]:
    captured = Captured() if with_components else None
    result = await timed_rebuild(
        data_dir, caselist, version, markers=markers, captured=captured, from_state=from_state
    )
    plan: ParsePlan = result.pop("_plan")
    if captured is not None:
        print(json.dumps({"rebuild_seconds": result["rebuild_seconds"]}), file=sys.stderr, flush=True)
        result["components"] = component_counts(captured, plan, new_share, weeks)
    result["peak_resident_bytes"] = _peak_resident_bytes()
    return result


def _peak_resident_bytes() -> int:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return peak if sys.platform == "darwin" else peak * 1024


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0] if __doc__ else None)
    modes = parser.add_subparsers(dest="mode", required=True)
    synthetic = modes.add_parser("synthetic", help="Time the rebuild of synthetic stores of the given sizes.")
    synthetic.add_argument("--sources", type=int, nargs="+", required=True)
    synthetic.add_argument("--seed", type=int, default=SYNTHETIC_SEED)
    synthetic.add_argument("--components", action="store_true", help="Count the dependency components too.")
    synthetic.add_argument("--new-share", type=float, default=0.05)
    incremental = modes.add_parser(
        "incremental", help="One step of timing an incremental rebuild over a kept synthetic store (ac3)."
    )
    incremental.add_argument("step", choices=("prepare", "week", "full"))
    incremental.add_argument("--sources", type=int, required=True)
    incremental.add_argument("--data-dir", type=Path, required=True)
    incremental.add_argument("--seed", type=int, default=SYNTHETIC_SEED)
    incremental.add_argument("--new-share", type=float, default=0.05)
    real = modes.add_parser("real", help="Time a store's rebuild read-only, and count its components.")
    real.add_argument("--data-dir", type=Path, required=True)
    real.add_argument("--caselist", required=True)
    real.add_argument("--version", default=None, help="Default: the newest version directory.")
    real.add_argument("--new-share", type=float, default=0.05)
    real.add_argument("--weeks", type=int, default=4, help="How many of the last weeks to count.")
    real.add_argument(
        "--from-state",
        action="store_true",
        help="Place from the directory's own placement state, as a weekly run does.",
    )
    again = modes.add_parser(
        "replay", help="Place a store's last weeks again, each from the state before it, read-only."
    )
    again.add_argument("--data-dir", type=Path, required=True)
    again.add_argument("--caselist", required=True)
    again.add_argument("--weeks", type=int, default=2)
    again.add_argument("--state", type=Path, default=None, help="Default: the version directory's own.")
    arguments = parser.parse_args(argv)

    if arguments.mode == "incremental":
        print(
            json.dumps(
                asyncio.run(
                    incremental_step(
                        arguments.data_dir.expanduser(),
                        arguments.sources,
                        arguments.seed,
                        arguments.new_share,
                        arguments.step,
                    )
                )
            )
        )
        return 0
    if arguments.mode == "replay":
        data_dir = arguments.data_dir.expanduser()
        markers = (
            SYNTHETIC_MARKERS if arguments.caselist == SYNTHETIC_CASELIST else default_ellipsis_markers()
        )
        result = replay(data_dir, arguments.caselist, arguments.state, arguments.weeks, markers=markers)
        print(json.dumps(result))
        return 0 if result["last_table_equals_the_wholes"] and result["last_state_equals_the_wholes"] else 1
    if arguments.mode == "real":
        data_dir = arguments.data_dir.expanduser()
        result = asyncio.run(
            measure(
                data_dir,
                arguments.caselist,
                arguments.version,
                markers=default_ellipsis_markers(),
                with_components=True,
                new_share=arguments.new_share,
                weeks=arguments.weeks,
                from_state=arguments.from_state,
            )
        )
        print(json.dumps(result))
        return 0
    for size in arguments.sources:
        with tempfile.TemporaryDirectory(prefix="rebuild-scaling-") as scratch:
            data_dir = Path(scratch)
            asyncio.run(build_synthetic_store(data_dir, size, arguments.seed))
            result = asyncio.run(
                measure(
                    data_dir,
                    SYNTHETIC_CASELIST,
                    None,
                    markers=SYNTHETIC_MARKERS,
                    with_components=arguments.components,
                    new_share=arguments.new_share,
                )
            )
        print(json.dumps({"seed": arguments.seed, **result}), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
