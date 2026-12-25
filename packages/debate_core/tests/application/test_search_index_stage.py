"""The weekly run's search index stage: build when the store changed, publish when behind (`v1-e39-t09`).

The stage under test is :class:`~debate_core.application.search_index_refresh.SearchIndexRefresh`,
over the real `tub index build` and `tub index publish` services (`v1-e39-t02`) and the real
suppression list over two local files, one standing for this machine's copy and one for the
bucket's. The bucket is a directory on disk (`FsEvidenceObjectStore`) behind a switch that makes it
answer as a bucket with no session, or one that will not take a key: no network, no AWS.

Every store is synthetic: invented sentences, invented sources (`"1" * 64`), and parser versions
that are no release's (`2026.01.05-synthetic-a`; the PM's note of 2026-10-20 asks for synthetic
versions, because the real store moves to a new one on the day after this merges). Every expected
value is written by hand from the store a test builds.
"""

from __future__ import annotations

import asyncio
import gzip
import hashlib
import json
import os
import shutil
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Final

import pytest
from backports import zstd

from debate_core.application.caselist.suppression import RecordedSuppressionList
from debate_core.application.caselist_sync import SearchIndexStageReport, StageOutcome
from debate_core.application.errors import StoreCredentialsExpired, StoreUnavailable
from debate_core.application.ports.evidence_store import ObjectInfo
from debate_core.application.ports.parsed_store import (
    OPENEV_STORE,
    DocumentRecord,
    OccurrenceRecord,
    SourceEntry,
    SourceOutcome,
)
from debate_core.application.ports.suppression import ReasonCode, SuppressionAction, SuppressionEntry
from debate_core.application.search_index_build import (
    BuiltSearchIndex,
    SearchIndexBuildService,
    SearchIndexSources,
)
from debate_core.application.search_index_publish import SearchIndexPublishService
from debate_core.application.search_index_refresh import (
    GZIP_BYTES_WARNING,
    RESTORED_INDEX_MARKER,
    SEARCH_INDEX_DIRECTORY,
    SQLITE_BYTES_WARNING,
    SearchIndexRefresh,
    newest_local_index,
    size_warnings,
)
from debate_core.domain.card_occurrence import ClusterMembership
from debate_core.domain.caselist import Event, SourceFormat, SourceOrigin
from debate_core.domain.debate_files import CardCompleteness, FileImportProvenance, ParsedCard, ParsedDocument
from debate_core.domain.search_index import (
    DEFAULT_PROVENANCE_LIMIT,
    SEARCH_INDEX_MANIFEST_NAME,
    SEARCH_INDEX_POINTER_KEY,
    SEARCH_INDEX_ZSTD_NAME,
    IndexFile,
    SearchIndexManifest,
    SearchIndexPointer,
)
from debate_core.domain.style_profile import StyleMatchSource
from debate_core.evidence.fingerprints import FINGERPRINT_VERSION, card_fingerprint
from debate_core.integrations.local import FsEvidenceObjectStore
from debate_core.integrations.local.search_index import SqliteSearchIndexWriter
from debate_core.integrations.local.search_index_object import object_decoder
from debate_core.integrations.local.suppression_list import local_suppression_list_file
from debate_core.testing.fakes.caselist import InMemoryCaselistRepository
from debate_core.testing.fakes.parsed_store import InMemoryParsedStore
from debate_core.testing.search_index import format_four_of_pair, format_three_index

CASELIST: Final = "hsld26"
STORES: Final = (CASELIST, OPENEV_STORE)
"""What the run hands the stage: its configured caselists, and `openev` (PM ruling, question 3)."""

PARSER: Final = "2026.01.05-synthetic-a"
NEWER_PARSER: Final = "2026.02.05-synthetic-b"
OLDER_PARSER: Final = "2025.12.01-synthetic-0"
OTHER_FINGERPRINT: Final = "card-fingerprint-synthetic-z"
PROFILE: Final = "2026.01.01-synthetic-profile"
RELEASE: Final = "2026-ld"
NO_SESSION: Final = "the publish stage found no AWS session"

GROWN_CASELIST_TEXTS: Final = [
    "Invented growth evidence",
    "Invented trade evidence",
    "Invented tariff evidence",
]
"""The caselist store with a card added: a change the shrink guard lets through (`v1-e39-t14`)."""

TEN_CASELIST_TEXTS: Final = [
    "Invented growth evidence",
    "Invented trade evidence",
    *(f"Invented filler evidence number {number}" for number in range(8)),
]
"""The caselist store at ten cards, where one suppressed is 90% kept."""


def sha(name: str) -> str:
    return hashlib.sha256(name.encode()).hexdigest()


# ------------------------------------------------------------------------------------------------
# The store
# ------------------------------------------------------------------------------------------------


def _card(
    source: str, text: str, store: str, *, cite: str = "Okonkwo 26, Invented Journal of Growth"
) -> ParsedCard:
    camp = store == OPENEV_STORE
    return ParsedCard(
        tag="Invented growth claim",
        full_cite=cite,
        evidence_text=text,
        completeness=CardCompleteness.FULL,
        match_source=StyleMatchSource.HEURISTIC,
        confidence=0.9,
        provenance=FileImportProvenance(
            source_sha256=source,
            source_path="placeholder.docx",
            origin=SourceOrigin.OPENEV if camp else SourceOrigin.CASELIST_ARCHIVE,
            caselist=None if camp else CASELIST,
            camp="Cascade Institute" if camp else None,
            snapshot=date(2026, 9, 1),
            first_element_index=0,
            last_element_index=2,
            parser_version=PARSER,
            profile_version=PROFILE,
        ),
    )


def write_store(
    parsed: InMemoryParsedStore,
    store: str,
    texts: Sequence[str],
    *,
    version: str = PARSER,
    fingerprint: str = FINGERPRINT_VERSION,
    uncited: Collection[str] = (),
) -> None:
    """A source of one card for each of `texts` in `store`'s directory `version`, and one occurrence row each.

    A card whose text is in `uncited` has no cite, so the build leaves it out as no card (`v1-e39-t12`).

    Called again with other texts, it writes the sources it has not written and replaces the rows:
    a store's table changes, its recorded sources do not.
    """
    camp = store == OPENEV_STORE
    snapshot = RELEASE if camp else "2026-09-01"
    rows: list[OccurrenceRecord] = []
    for text in texts:
        source = sha(f"{store} {text}")
        card = _card(
            source, text, store, cite="" if text in uncited else "Okonkwo 26, Invented Journal of Growth"
        )
        entry = SourceEntry(
            caselist=store,
            snapshot=snapshot,
            source_sha256=source,
            parser_version=version,
            profile_version=PROFILE,
            fingerprint_version=FINGERPRINT_VERSION,
            source_format=SourceFormat.DOCX,
            byte_size=100,
            outcome=SourceOutcome.PARSED,
            cards=1,
        )
        document = ParsedDocument(
            source_sha256=source,
            source_path="placeholder.docx",
            parser_version=version,
            profile_version=PROFILE,
            cards=(card,),
        )
        record = DocumentRecord.from_parsed_document(
            document,
            caselist=store,
            snapshot=snapshot,
            fingerprint_version=FINGERPRINT_VERSION,
            camp="Cascade Institute" if camp else None,
        )
        if asyncio.run(parsed.read_document(store, version, source)) is None:
            asyncio.run(parsed.write_source(store, version, entry, record))
        rows.append(
            OccurrenceRecord(
                caselist=store,
                snapshot=snapshot,
                last_snapshot=snapshot,
                source_sha256=source,
                parser_version=version,
                profile_version=PROFILE,
                fingerprint_version=fingerprint,
                disclosure=None if camp else sha(f"disclosure {text}"),
                camp="Cascade Institute" if camp else None,
                first_element_index=0,
                last_element_index=2,
                exact_fingerprint=card_fingerprint(card).exact_fingerprint,
                cluster_id=sha(f"cluster {text}"),
                membership=ClusterMembership.NEAR_DUPLICATE,
                completeness=CardCompleteness.FULL,
            )
        )
    asyncio.run(parsed.write_aggregates(store, version, index=(), failures=(), occurrences=rows))


def suppression_of(source_text: str, *, store: str = CASELIST) -> SuppressionEntry:
    return SuppressionEntry(
        action=SuppressionAction.SUPPRESS,
        sha256=sha(f"{store} {source_text}"),
        recorded_at=datetime(2026, 10, 1, tzinfo=UTC),
        reason=ReasonCode.REQUESTED_BY_TEAM,
        request_id="RM-2026-09",
    )


# ------------------------------------------------------------------------------------------------
# The bucket, and the services over it
# ------------------------------------------------------------------------------------------------


class SwitchableBucket:
    """A directory standing for the bucket, which can lose its session, refuse one key, or one key's upload.

    `refuse` refuses every call naming a key that ends with it, reads included; `refuse_upload` only its
    upload, since the publish reads the current index's manifest before it uploads (`v1-e39-t14`).
    """

    def __init__(self, root: Path) -> None:
        self.inner = FsEvidenceObjectStore(root)
        self.session = True
        self.refuse: str | None = None
        self.refuse_upload: str | None = None
        self.expire_on_upload: str | None = None
        self.puts: list[str] = []

    def _check(self, key: str) -> None:
        if not self.session:
            raise StoreCredentialsExpired(hint="aws sso login --profile debate-dev-evidence")
        if self.refuse is not None and key.endswith(self.refuse):
            raise StoreUnavailable("PutObject", key, "connection reset")

    async def list_objects(self, prefix: str) -> tuple[ObjectInfo, ...]:
        self._check(prefix)
        return await self.inner.list_objects(prefix)

    async def head(self, key: str) -> ObjectInfo:
        self._check(key)
        return await self.inner.head(key)

    async def put_file(self, key: str, source: Path) -> ObjectInfo:
        self._check(key)
        if self.refuse_upload is not None and key.endswith(self.refuse_upload):
            raise StoreUnavailable("PutObject", key, "connection reset")
        if self.expire_on_upload is not None and key.endswith(self.expire_on_upload):
            raise StoreCredentialsExpired(hint="aws sso login --profile debate-dev-evidence")
        self.puts.append(key)
        return await self.inner.put_file(key, source)

    async def get_file(self, key: str, destination: Path) -> ObjectInfo:
        self._check(key)
        return await self.inner.get_file(key, destination)


class CountingBuilder(SearchIndexBuildService):
    """The real build service, counting the builds it is asked for."""

    builds: int = 0

    async def build(
        self,
        stores: Sequence[str],
        out: Path,
        *,
        provenance_limit: int = DEFAULT_PROVENANCE_LIMIT,
        sources: SearchIndexSources | None = None,
    ) -> BuiltSearchIndex:
        self.builds += 1
        return await super().build(stores, out, provenance_limit=provenance_limit, sources=sources)


@dataclass
class World:
    """One machine's data directory, the bucket and the stage, with every copy a test can reach."""

    root: Path
    openev_version: str = PARSER
    """The parser version whose directory the camp store is written in."""

    parsed: InMemoryParsedStore = field(default_factory=InMemoryParsedStore)
    reconciles: int = 0

    def __post_init__(self) -> None:
        self.data_dir = self.root / "data"
        self.out = self.data_dir / SEARCH_INDEX_DIRECTORY
        self.bucket = SwitchableBucket(self.root / "bucket")
        self.local = RecordedSuppressionList(local_suppression_list_file(self.data_dir))
        self.bucket_copy = RecordedSuppressionList(local_suppression_list_file(self.root / "bucket-copy"))
        self.union = RecordedSuppressionList(
            local_suppression_list_file(self.data_dir), local_suppression_list_file(self.root / "bucket-copy")
        )
        self.builder = CountingBuilder(
            parsed_store=self.parsed,
            caselists=InMemoryCaselistRepository(),
            suppression=self.local,
            writer=SqliteSearchIndexWriter(),
            parser_version=PARSER,
            event_for_caselist={CASELIST: Event.LD}.get,
            release_manifest_lines=lambda _key: (),
        )
        write_store(self.parsed, CASELIST, ["Invented growth evidence", "Invented trade evidence"])
        write_store(self.parsed, OPENEV_STORE, ["Invented camp evidence"], version=self.openev_version)

    async def _reconcile(self) -> None:
        self.reconciles += 1
        self.bucket._check("manifests/_suppression/suppression-list.jsonl")  # pyright: ignore[reportPrivateUsage]
        await self.union.reconcile()

    def stage(self, *, publishing: bool = True) -> SearchIndexRefresh:
        return SearchIndexRefresh(
            builder=self.builder,
            out=self.out,
            parser_version=PARSER,
            publisher=SearchIndexPublishService(
                object_decoder=object_decoder, bucket=self.bucket, parser_version=PARSER
            )
            if publishing
            else None,
            bucket=self.bucket if publishing else None,
            reconcile=self._reconcile if publishing else None,
            environment="dev",
        )

    def refresh(self, *, no_session: str | None = None, publishing: bool = True) -> SearchIndexStageReport:
        return asyncio.run(self.stage(publishing=publishing).refresh(STORES, no_session=no_session))

    def pointer(self) -> SearchIndexPointer | None:
        landed = self.root / "fetched-current.json"
        try:
            asyncio.run(self.bucket.inner.get_file(SEARCH_INDEX_POINTER_KEY, landed))
        except Exception:
            return None
        return SearchIndexPointer.model_validate_json(landed.read_bytes())

    def local_ids(self) -> list[str]:
        return sorted(one.name for one in self.out.iterdir()) if self.out.is_dir() else []

    def newest_id(self) -> str | None:
        newest = newest_local_index(self.out)
        return newest.index_id if newest is not None else None

    def sources(self) -> SearchIndexSources:
        return asyncio.run(self.builder.sources(STORES))


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def published_with(world: World, report: SearchIndexStageReport) -> str:
    """The index the report says is current and published, checked against the bucket's pointer."""
    assert report.counts is not None
    pointer = world.pointer()
    assert pointer is not None
    assert pointer.index_id == report.counts.index_id
    return pointer.index_id


# ------------------------------------------------------------------------------------------------
# ac1: build and publish only when the store changed
# ------------------------------------------------------------------------------------------------


def test_index_stage_builds_and_publishes_a_first_index(world: World) -> None:
    report = world.refresh()

    assert report.outcome is StageOutcome.COMPLETED
    assert report.counts is not None
    assert (report.counts.built, report.counts.published, report.counts.documents) == (True, True, 3)
    index_id = published_with(world, report)
    assert world.local_ids() == [index_id]
    assert world.bucket.puts[-1] == SEARCH_INDEX_POINTER_KEY, "the pointer is written last"
    assert f"built {index_id}" in report.reason and "published, and current.json names it" in report.reason


def test_index_stage_builds_and_publishes_nothing_when_the_store_has_not_changed(world: World) -> None:
    first = world.refresh()
    assert first.counts is not None
    puts = list(world.bucket.puts)

    again = world.refresh()

    assert again.outcome is StageOutcome.SKIPPED
    assert again.counts is not None
    assert (again.counts.built, again.counts.published) == (False, False)
    assert again.counts.index_id == first.counts.index_id
    assert f"unchanged since {first.counts.index_id}" in again.reason
    assert "which current.json names: nothing to build or publish" in again.reason
    assert world.builder.builds == 1
    assert world.bucket.puts == puts, "nothing was uploaded"


@pytest.mark.parametrize("restored", [True, False], ids=["as the cloud run restores it", "its files here"])
@pytest.mark.parametrize("older", [3, 4], ids=["format 3, gzip", "format 4, zstd"])
def test_index_stage_replaces_an_older_format_index_though_no_store_changed(
    world: World, restored: bool, older: int
) -> None:
    """The first weekly run on the build that writes format 5 (`v1-e39-t35`), and before it format 4 (the
    PM's ruling Q7 of 2026-12-19): what current.json names was built from these very stores, as the
    older build published it, and is replaced. The cloud run has only its manifest, restored from the
    bucket; a Mac has the files too."""
    first = world.refresh()
    assert first.counts is not None
    built = world.out / first.counts.index_id
    sqlite = format_four_of_pair(built / "search-index.sqlite")
    if older == 3:
        sqlite = format_three_index(sqlite)
        object_name, compressed = "search-index.sqlite.gz", gzip.compress(sqlite, compresslevel=6, mtime=0)
    else:
        object_name, compressed = "search-index.sqlite.zst", zstd.compress(sqlite, level=9)
    older_sha256 = hashlib.sha256(sqlite).hexdigest()
    older_id = older_sha256[:16]
    manifest = json.loads((built / SEARCH_INDEX_MANIFEST_NAME).read_bytes())
    for key in ("zstd_level", "zstd_object", "card_file", "card_object"):
        manifest.pop(key, None)
    published = {
        "name": object_name,
        "bytes": len(compressed),
        "sha256": hashlib.sha256(compressed).hexdigest(),
    }
    manifest |= {
        "format_version": older,
        "index_id": older_id,
        "sqlite_file": {"name": "search-index.sqlite", "bytes": len(sqlite), "sha256": older_sha256},
    }
    manifest |= (
        {"gzip_level": 6, "gzip_object": published}
        if older == 3
        else {"zstd_level": 9, "zstd_object": published}
    )
    shutil.rmtree(built)
    directory = world.out / older_id
    directory.mkdir()
    files = {
        "search-index.sqlite": sqlite,
        object_name: compressed,
        SEARCH_INDEX_MANIFEST_NAME: SearchIndexManifest.model_validate(manifest).to_json_bytes(),
    }
    for name, content in files.items():
        (directory / name).write_bytes(content)
    prefix = f"reports/tub/search/{older_id}"
    pointer = SearchIndexPointer(
        format_version=older,
        index_id=older_id,
        manifest_key=f"{prefix}/{SEARCH_INDEX_MANIFEST_NAME}",
        manifest_sha256=hashlib.sha256(files[SEARCH_INDEX_MANIFEST_NAME]).hexdigest(),
        object_key=f"{prefix}/{object_name}",
        object_sha256=hashlib.sha256(compressed).hexdigest(),
        sqlite_sha256=older_sha256,
    )
    (world.root / "older-current.json").write_bytes(pointer.to_json_bytes())
    for key, path in (
        (pointer.object_key, directory / object_name),
        (pointer.manifest_key, directory / SEARCH_INDEX_MANIFEST_NAME),
        (SEARCH_INDEX_POINTER_KEY, world.root / "older-current.json"),
    ):
        asyncio.run(world.bucket.inner.put_file(key, path))
    if restored:
        for name in ("search-index.sqlite", object_name):
            (directory / name).unlink()
        (directory / RESTORED_INDEX_MARKER).write_text("invented", encoding="utf-8")

    second = world.refresh()

    assert second.outcome is StageOutcome.COMPLETED
    assert second.counts is not None
    assert (second.counts.built, second.counts.published) == (True, True)
    current = world.pointer()
    assert current is not None
    assert (current.format_version, current.index_id) == (5, second.counts.index_id)
    assert current.object_key == f"reports/tub/search/{current.index_id}/search-index.sqlite.zst"
    assert current.card_object_key == f"reports/tub/search/{current.index_id}/search-index-cards.sqlite.zst"
    assert world.refresh().outcome is StageOutcome.SKIPPED, "and the week after builds nothing"


def test_index_stage_rebuilds_and_publishes_when_a_stores_rows_changed(world: World) -> None:
    first = world.refresh()
    write_store(world.parsed, OPENEV_STORE, ["Invented camp evidence", "Invented later camp evidence"])

    second = world.refresh()

    assert second.outcome is StageOutcome.COMPLETED
    assert first.counts is not None and second.counts is not None
    assert second.counts.index_id != first.counts.index_id
    assert (second.counts.built, second.counts.published, second.counts.documents) == (True, True, 4)
    assert published_with(world, second) == second.counts.index_id
    assert world.builder.builds == 2


def test_index_stage_rebuilds_when_only_the_suppression_list_changed(world: World) -> None:
    """Nine invented cards more, so that suppressing one of ten keeps 90% and passes the shrink guard."""
    write_store(world.parsed, CASELIST, TEN_CASELIST_TEXTS)
    first = world.refresh()
    asyncio.run(world.local.append([suppression_of("Invented trade evidence")]))

    second = world.refresh()

    assert first.counts is not None and second.counts is not None
    assert (first.counts.documents, second.counts.documents) == (11, 10)
    assert second.counts.built
    assert published_with(world, second) != first.counts.index_id


def test_index_stage_rebuilds_an_index_whose_files_are_damaged_rather_than_failing_every_week(
    world: World,
) -> None:
    first = world.refresh()
    assert first.counts is not None
    world.bucket.inner = FsEvidenceObjectStore(world.root / "emptied-bucket")
    (world.out / first.counts.index_id / SEARCH_INDEX_ZSTD_NAME).write_bytes(b"not the zstd object")

    second = world.refresh()

    assert second.outcome is StageOutcome.COMPLETED
    assert second.counts is not None and second.counts.built
    assert second.counts.index_id == first.counts.index_id, "the same store gives the same bytes"
    assert published_with(world, second) == first.counts.index_id


def test_index_stage_without_a_bucket_builds_and_says_nothing_is_published(world: World) -> None:
    first = world.refresh(publishing=False)
    second = world.refresh(publishing=False)

    assert first.outcome is StageOutcome.COMPLETED
    assert "names no evidence bucket, so it is not published" in first.reason
    assert second.outcome is StageOutcome.SKIPPED
    assert world.builder.builds == 1
    assert world.bucket.puts == []
    assert world.reconciles == 0


# ------------------------------------------------------------------------------------------------
# ac5: the suppression copies, and an index built with no session
# ------------------------------------------------------------------------------------------------


def test_index_stage_reconciles_the_suppression_copies_before_it_builds(world: World) -> None:
    """A removal made on another machine is in the bucket's copy alone: the first index leaves it out."""
    asyncio.run(world.bucket_copy.append([suppression_of("Invented growth evidence")]))

    report = world.refresh()

    assert world.reconciles == 1
    assert [one.request_id for one in asyncio.run(world.local.entries())] == ["RM-2026-09"]
    assert report.counts is not None and report.counts.documents == 2
    assert report.local_copy_only is None


def test_index_stage_without_a_session_builds_from_the_local_copy_and_the_publish_pends(world: World) -> None:
    world.bucket.session = False

    report = world.refresh()

    assert report.outcome is StageOutcome.PENDING
    assert report.counts is not None and report.counts.built and not report.counts.published
    assert world.pointer() is None
    assert world.local_ids() == [report.counts.index_id]
    assert "built, publish pending, for want of an AWS login" in report.reason
    assert "`debate-research tub index publish --newest`" in report.reason
    assert report.local_copy_only is not None
    assert "built from this machine's copy of the suppression list alone" in report.reason


def test_index_stage_told_there_is_no_session_does_not_try_the_bucket(world: World) -> None:
    report = world.refresh(no_session=NO_SESSION)

    assert report.outcome is StageOutcome.PENDING
    assert world.reconciles == 0
    assert world.bucket.puts == []
    assert report.local_copy_only == NO_SESSION
    assert NO_SESSION in report.reason


def test_index_stage_publishes_an_index_built_without_a_session_at_the_next_run_without_a_rebuild(
    world: World,
) -> None:
    world.bucket.session = False
    pended = world.refresh()
    world.bucket.session = True

    caught_up = world.refresh()

    assert pended.counts is not None and caught_up.counts is not None
    assert caught_up.outcome is StageOutcome.COMPLETED
    assert (caught_up.counts.built, caught_up.counts.published) == (False, True)
    assert published_with(world, caught_up) == pended.counts.index_id
    assert world.builder.builds == 1
    assert f"unchanged since {pended.counts.index_id}" in caught_up.reason


def test_index_stage_rebuilds_at_the_next_run_when_reconciling_changed_the_suppression_digest(
    world: World,
) -> None:
    world.bucket.session = False
    pended = world.refresh()
    asyncio.run(world.bucket_copy.append([suppression_of("Invented camp evidence", store=OPENEV_STORE)]))
    world.bucket.session = True

    caught_up = world.refresh()

    assert pended.counts is not None and caught_up.counts is not None
    assert (caught_up.counts.built, caught_up.counts.published, caught_up.counts.documents) == (True, True, 2)
    assert caught_up.counts.index_id != pended.counts.index_id
    assert published_with(world, caught_up) == caught_up.counts.index_id
    assert world.builder.builds == 2


def test_index_stage_with_an_unreachable_bucket_builds_from_the_local_copy_and_fails_its_publish(
    world: World,
) -> None:
    first = world.refresh()
    write_store(world.parsed, CASELIST, ["Invented growth evidence"])
    world.bucket.refuse = "suppression-list.jsonl"

    report = world.refresh()

    assert first.counts is not None and report.counts is not None
    assert report.outcome is StageOutcome.FAILED
    assert isinstance(report.failure, StoreUnavailable)
    assert report.counts.built and not report.counts.published
    assert report.local_copy_only is None, "the summary's field is a login the run did not have"
    assert "alone: the bucket's copy could not be reached (StoreUnavailable)" in report.reason
    assert "not published, and current.json is as it was" in report.reason
    assert published_with(world, first) == first.counts.index_id


# ------------------------------------------------------------------------------------------------
# ac2: a failure leaves the previous pointer and the previous local index, and names it
# ------------------------------------------------------------------------------------------------


def test_index_stage_a_failed_build_leaves_the_previous_index_and_pointer_and_names_them(
    world: World,
) -> None:
    first = world.refresh()
    assert first.counts is not None
    asyncio.run(world.parsed.write_aggregates(OPENEV_STORE, PARSER, index=(), failures=(), occurrences=()))

    report = world.refresh()

    assert report.outcome is StageOutcome.FAILED
    assert type(report.failure).__name__ == "SearchIndexStoreNotReady"
    assert (
        f"the index was not built; the newest index on this machine stays {first.counts.index_id}"
        in report.reason
    )
    assert world.local_ids() == [first.counts.index_id]
    assert world.newest_id() == first.counts.index_id
    assert published_with(world, first) == first.counts.index_id


def test_index_stage_a_failed_upload_leaves_the_previous_pointer_and_names_it(world: World) -> None:
    first = world.refresh()
    assert first.counts is not None
    write_store(world.parsed, CASELIST, GROWN_CASELIST_TEXTS)
    world.bucket.refuse_upload = SEARCH_INDEX_MANIFEST_NAME

    report = world.refresh()

    assert report.outcome is StageOutcome.FAILED
    assert isinstance(report.failure, StoreUnavailable)
    assert report.counts is not None and report.counts.built and not report.counts.published
    assert f"current.json still names {first.counts.index_id}" in report.reason
    assert published_with(world, first) == first.counts.index_id
    assert report.hint is not None
    assert "`DEBATE_ENV=dev debate-research tub index publish --env dev --newest`" in report.hint
    assert f"the newest index, {report.counts.index_id}" in report.hint


def test_index_stage_a_session_that_expires_mid_publish_pends_and_leaves_the_pointer(world: World) -> None:
    first = world.refresh()
    assert first.counts is not None
    write_store(world.parsed, CASELIST, GROWN_CASELIST_TEXTS)
    world.bucket.expire_on_upload = SEARCH_INDEX_POINTER_KEY

    report = world.refresh()

    assert report.outcome is StageOutcome.PENDING
    assert f"current.json still names {first.counts.index_id}" in report.reason
    assert published_with(world, first) == first.counts.index_id


# ------------------------------------------------------------------------------------------------
# ac3: a version mismatch skips the stage with its reason
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("written", "named"),
    [
        (NEWER_PARSER, f"it was parsed by {NEWER_PARSER}, a newer parser than this build's {PARSER}"),
        (OLDER_PARSER, f"no version directory of parser {PARSER} (it was parsed by {OLDER_PARSER})"),
    ],
)
def test_index_stage_skips_a_store_parsed_by_another_parser(tmp_path: Path, written: str, named: str) -> None:
    """The camp store holds only `written`'s directory, or a newer parser's beside this build's."""
    world = World(tmp_path, openev_version=written)
    if written == NEWER_PARSER:
        write_store(world.parsed, OPENEV_STORE, ["Invented camp evidence"])

    report = world.refresh()

    assert report.outcome is StageOutcome.SKIPPED
    assert report.reason.startswith("skipped, the parsed store is not this build's version")
    assert named in report.reason
    assert world.builder.builds == 0
    assert world.bucket.puts == []
    assert world.pointer() is None


def test_index_stage_skips_a_store_whose_rows_carry_another_fingerprint_version(world: World) -> None:
    first = world.refresh()
    assert first.counts is not None
    write_store(world.parsed, CASELIST, ["Invented growth evidence"], fingerprint=OTHER_FINGERPRINT)

    report = world.refresh()

    assert report.outcome is StageOutcome.SKIPPED
    assert OTHER_FINGERPRINT in report.reason and FINGERPRINT_VERSION in report.reason
    assert f"the newest index on this machine stays {first.counts.index_id}" in report.reason
    assert world.builder.builds == 1
    assert published_with(world, first) == first.counts.index_id


# ------------------------------------------------------------------------------------------------
# What a build left out as no card (v1-e39-t12): in the run's counts when it built, not when it kept
# ------------------------------------------------------------------------------------------------


def test_index_stage_records_what_its_build_left_out_as_no_card(world: World) -> None:
    analytic = "Invented analytic line"
    write_store(
        world.parsed,
        CASELIST,
        ["Invented growth evidence", "Invented trade evidence", analytic],
        uncited={analytic},
    )

    report = world.refresh()

    assert report.counts is not None
    assert (report.counts.built, report.counts.documents) == (True, 3)
    expected = {
        CASELIST: {"cite_only": 0, "no_cite_few_words": 1},
        OPENEV_STORE: {"cite_only": 0, "no_cite_few_words": 0},
    }
    assert report.counts.not_cards_by_store == expected
    assert report.counts.as_json()["not_cards_by_store"] == expected
    assert "1 left out as no card (0 cite only, 1 with no cite and under 25 words)" in report.reason


def test_index_stage_that_keeps_an_index_built_before_records_no_card_count(world: World) -> None:
    world.refresh()

    again = world.refresh()

    assert again.counts is not None
    assert again.counts.built is False
    assert again.counts.not_cards_by_store is None, "the count is in the build's result, not the manifest"
    assert again.counts.as_json()["not_cards_by_store"] is None
    assert "left out as no card" not in again.reason


# ------------------------------------------------------------------------------------------------
# ac6: size
# ------------------------------------------------------------------------------------------------


def test_index_stage_reports_the_sqlite_bytes_and_bytes_per_document_of_every_build(world: World) -> None:
    report = world.refresh()

    assert report.counts is not None
    newest = newest_local_index(world.out)
    assert newest is not None
    manifest = newest.manifest
    assert manifest.card_file is not None and manifest.card_object is not None
    sqlite_bytes = manifest.sqlite_file.bytes + manifest.card_file.bytes
    gzip_bytes = manifest.published_object.bytes + manifest.card_object.bytes
    # Both halves, the PM's ruling Q7 of 2026-12-21: the run record's figures are the index's, not a half's.
    assert report.counts.sqlite_bytes == sqlite_bytes
    assert report.counts.gzip_bytes == gzip_bytes
    assert report.counts.bytes_per_document == sqlite_bytes // 3
    assert f"SQLite {sqlite_bytes:,} bytes, {sqlite_bytes // 3:,} bytes a document" in report.reason
    assert f"compressed {gzip_bytes:,} bytes" in report.reason
    assert report.counts.warnings == ()


FIRST_SEARCH_LINE = (
    "quota is already raised, so past this size the concern is how long the first search waits"
)


@pytest.mark.parametrize(
    ("sqlite_bytes", "gzip_bytes", "lines"),
    [
        (SQLITE_BYTES_WARNING, GZIP_BYTES_WARNING, ()),
        (900_000_001, 411_339_470, ()),
        (1_700_000_001, GZIP_BYTES_WARNING, ()),
        (SQLITE_BYTES_WARNING + 1, GZIP_BYTES_WARNING, ("10,240 MB of ephemeral storage",)),
        (SQLITE_BYTES_WARNING, 800_000_001, (FIRST_SEARCH_LINE,)),
        (SQLITE_BYTES_WARNING + 1, GZIP_BYTES_WARNING + 1, ("ephemeral storage", FIRST_SEARCH_LINE)),
    ],
)
def test_index_stage_warns_past_each_of_adr_0019s_lines(
    world: World, sqlite_bytes: int, gzip_bytes: int, lines: tuple[str, ...]
) -> None:
    """Each line is of the two halves' bytes together: the card half holds a fifth of the SQLite bytes."""
    # The SQLite line moved from 900,000,000 to 1,700,000,000 by the PM's ruling of 2026-10-22 (v1-e39-t14),
    # and to 2,800,000,000 by the PM's ruling Q7 of 2026-12-21 and note on it (v1-e39-t35): format 5's bytes,
    # with a season index held, against the 10,240 MB v1-e39-t37 gives the function. The compressed line
    # moved from 400,000,000 to 800,000,000 by the PM's note of 2026-11-05 on ADR-0019 (c) 8, once the
    # bandwidth quota was raised (v1-e39-t36). 411,339,470 bytes is format 4's object: every run warned of it.
    world.refresh()
    newest = newest_local_index(world.out)
    assert newest is not None
    card_sqlite, card_object = sqlite_bytes // 5, gzip_bytes // 5
    manifest = newest.manifest.model_copy(
        update={
            "sqlite_file": IndexFile(
                name="search-index.sqlite", bytes=sqlite_bytes - card_sqlite, sha256="a" * 64
            ),
            "zstd_object": IndexFile(
                name="search-index.sqlite.zst", bytes=gzip_bytes - card_object, sha256="b" * 64
            ),
            "card_file": IndexFile(name="search-index-cards.sqlite", bytes=card_sqlite, sha256="c" * 64),
            "card_object": IndexFile(
                name="search-index-cards.sqlite.zst", bytes=card_object, sha256="d" * 64
            ),
        }
    )

    warnings = size_warnings(manifest)

    assert len(warnings) == len(lines)
    for warning, line in zip(warnings, lines, strict=True):
        assert "ADR-0019" in warning and line in warning
    assert (SQLITE_BYTES_WARNING, GZIP_BYTES_WARNING) == (2_800_000_000, 800_000_000)


# ------------------------------------------------------------------------------------------------
# The newest local index
# ------------------------------------------------------------------------------------------------


def test_index_stage_the_newest_local_index_is_the_last_manifest_written_and_never_a_scratch_directory(
    world: World,
) -> None:
    first = world.refresh()
    write_store(world.parsed, OPENEV_STORE, ["Invented camp evidence", "Invented later camp evidence"])
    second = world.refresh()
    assert first.counts is not None and second.counts is not None
    earlier = world.out / first.counts.index_id / SEARCH_INDEX_MANIFEST_NAME
    later = world.out / second.counts.index_id / SEARCH_INDEX_MANIFEST_NAME
    os.utime(earlier, ns=(1_000_000_000, 1_000_000_000))
    os.utime(later, ns=(2_000_000_000, 2_000_000_000))
    (world.out / ".building-abandoned").mkdir()
    (world.out / "not-an-index").mkdir()

    assert world.newest_id() == second.counts.index_id
    os.utime(earlier, ns=(3_000_000_000, 3_000_000_000))
    assert world.newest_id() == first.counts.index_id


def test_index_stage_compares_with_the_digests_the_build_service_computes(world: World) -> None:
    report = world.refresh()
    newest = newest_local_index(world.out)
    assert report.counts is not None and newest is not None

    sources = world.sources()

    assert newest.manifest.stores == sources.stores
    assert newest.manifest.suppression == sources.suppression_list


def test_index_stage_a_scratch_directory_holding_a_whole_index_is_never_the_newest(world: World) -> None:
    """A build killed after it wrote its manifest and before the rename leaves a whole index in a
    dot-directory. It is never what the stage reuses or publishes."""
    first = world.refresh()
    assert first.counts is not None
    killed = world.out / ".building-killed"
    shutil.copytree(world.out / first.counts.index_id, killed)
    os.utime(killed / SEARCH_INDEX_MANIFEST_NAME, ns=(9_000_000_000_000_000_000, 9_000_000_000_000_000_000))

    newest = newest_local_index(world.out)

    assert newest is not None and newest.directory == world.out / first.counts.index_id


def test_index_stage_rebuilds_an_index_built_by_hand_with_another_provenance_limit(world: World) -> None:
    """Same stores, same suppression list, and still not the index the stage builds."""
    by_hand = asyncio.run(world.builder.build(STORES, world.out, provenance_limit=1))
    assert by_hand.manifest.provenance_limit == 1 != DEFAULT_PROVENANCE_LIMIT

    report = world.refresh()

    assert report.counts is not None and report.counts.built
    assert world.builder.builds == 2
    newest = newest_local_index(world.out)
    assert newest is not None and newest.manifest.provenance_limit == DEFAULT_PROVENANCE_LIMIT


# ------------------------------------------------------------------------------------------------
# ac8: superseded local indexes are removed after a build, and some never are (PM amendment, review)
# ------------------------------------------------------------------------------------------------


CAMP_WEEKS: Final = (
    ["Invented camp evidence", "Invented week two camp evidence"],
    ["Invented camp evidence", "Invented week two camp evidence", "Invented week three camp evidence"],
)
"""Two changes to the camp store after the first index, so three indexes are built in turn."""


def bytes_under(directory: Path) -> int:
    return sum(one.stat().st_size for one in directory.rglob("*") if one.is_file())


def three_builds(
    world: World, *, after_the_first: Callable[[], None] = lambda: None
) -> list[SearchIndexStageReport]:
    """The first index, then one after each camp week; manifests written a second apart, oldest first."""
    reports = [world.refresh()]
    after_the_first()
    for week in CAMP_WEEKS:
        write_store(world.parsed, OPENEV_STORE, week)
        reports.append(world.refresh())
    for second, report in enumerate(reports, start=1):
        assert report.counts is not None and report.counts.built
        manifest = world.out / report.counts.index_id / SEARCH_INDEX_MANIFEST_NAME
        if manifest.exists():
            os.utime(manifest, ns=(second * 1_000_000_000, second * 1_000_000_000))
    return reports


def test_index_stage_after_a_build_keeps_the_two_newest_and_removes_the_rest(world: World) -> None:
    first = world.refresh()
    assert first.counts is not None
    first_bytes = bytes_under(world.out / first.counts.index_id)
    write_store(world.parsed, OPENEV_STORE, CAMP_WEEKS[0])
    second = world.refresh()
    write_store(world.parsed, OPENEV_STORE, CAMP_WEEKS[1])

    third = world.refresh()

    assert second.counts is not None and third.counts is not None
    assert world.local_ids() == sorted([second.counts.index_id, third.counts.index_id])
    assert (third.counts.removed, third.counts.bytes_freed) == (1, first_bytes)
    assert f"removed 1 superseded index on this machine, {first_bytes:,} bytes freed" in third.reason
    assert (second.counts.removed, second.counts.bytes_freed) == (0, 0)
    assert "no superseded index to remove" in second.reason


def test_index_stage_never_removes_the_index_current_json_names(world: World) -> None:
    """Published once; the next two builds' uploads fail, so current.json, read each time, names the first."""
    first = world.refresh()
    assert first.counts is not None
    world.bucket.refuse_upload = SEARCH_INDEX_MANIFEST_NAME
    reports: list[SearchIndexStageReport] = []
    for week in CAMP_WEEKS:
        write_store(world.parsed, OPENEV_STORE, week)
        reports.append(world.refresh())
    assert [one.outcome for one in reports] == [StageOutcome.FAILED, StageOutcome.FAILED]
    report = reports[-1]

    assert report.counts is not None
    assert first.counts.index_id in world.local_ids()
    assert len(world.local_ids()) == 3
    assert (report.counts.removed, report.counts.bytes_freed) == (0, 0)
    assert published_with(world, first) == first.counts.index_id


def test_index_stage_without_reading_current_json_keeps_only_the_two_newest(world: World) -> None:
    """The pointer's index is kept "when it was read": with no session it is not, and it goes."""
    first = world.refresh()
    assert first.counts is not None
    world.bucket.session = False
    reports: list[SearchIndexStageReport] = []
    for week in CAMP_WEEKS:
        write_store(world.parsed, OPENEV_STORE, week)
        reports.append(world.refresh())
    assert [one.outcome for one in reports] == [StageOutcome.PENDING, StageOutcome.PENDING]
    report = reports[-1]

    assert report.counts is not None and report.counts.removed == 1
    # With no pointer read, the two newest are kept by that rule alone: the one built, and the one before.
    assert set(world.local_ids()) == {one.counts.index_id for one in reports if one.counts is not None}
    assert first.counts.index_id not in world.local_ids()
    assert published_with(world, first) == first.counts.index_id, "the bucket's copy is not this machine's"


def test_index_stage_never_removes_a_directory_without_a_readable_manifest_or_a_dot_directory(
    world: World,
) -> None:
    def plant() -> None:
        (world.out / "not-an-index").mkdir()
        (world.out / "not-an-index" / "notes.txt").write_text("kept", encoding="utf-8")
        torn = world.out / "torn-index"
        shutil.copytree(newest_index_directory(world), torn)
        (torn / SEARCH_INDEX_MANIFEST_NAME).write_text("{", encoding="utf-8")
        shutil.copytree(newest_index_directory(world), world.out / ".building-killed")

    reports = three_builds(world, after_the_first=plant)

    newest_two = {one.counts.index_id for one in reports[1:] if one.counts is not None}
    assert set(world.local_ids()) == newest_two | {"not-an-index", "torn-index", ".building-killed"}
    assert reports[-1].counts is not None and reports[-1].counts.removed == 1, "only the first index"


def test_index_stage_that_builds_nothing_removes_nothing(world: World) -> None:
    reports = three_builds(world)
    assert reports[-1].counts is not None
    by_hand = asyncio.run(world.builder.build((CASELIST,), world.out))
    os.utime(by_hand.directory / SEARCH_INDEX_MANIFEST_NAME, ns=(500_000_000, 500_000_000))
    kept = world.local_ids()

    unchanged = world.refresh()

    assert unchanged.outcome is StageOutcome.SKIPPED
    assert unchanged.counts is not None and (unchanged.counts.removed, unchanged.counts.bytes_freed) == (0, 0)
    assert world.local_ids() == kept and len(kept) == 3


def newest_index_directory(world: World) -> Path:
    newest = newest_local_index(world.out)
    assert newest is not None
    return newest.directory


# ------------------------------------------------------------------------------------------------
# v1-e40-t04: a manifest restored from the bucket, alone (the PM's ruling 6 on the plan, 2026-10-24)
# ------------------------------------------------------------------------------------------------


def restored_alone(world: World, index_id: str) -> None:
    """What a bucket-mode run's restore leaves of a published index: its manifest, and the marker."""
    directory = world.out / index_id
    for path in directory.iterdir():
        if path.name != SEARCH_INDEX_MANIFEST_NAME:
            path.unlink()
    (directory / RESTORED_INDEX_MARKER).write_text("restored\n", encoding="utf-8")
    os.utime(directory / SEARCH_INDEX_MANIFEST_NAME)


def test_index_stage_keeps_a_restored_manifest_whose_digests_match_without_a_rebuild(world: World) -> None:
    first = world.refresh()
    assert first.counts is not None
    restored_alone(world, first.counts.index_id)
    puts = list(world.bucket.puts)

    again = world.refresh()

    assert again.outcome is StageOutcome.SKIPPED, again.reason
    assert "which current.json names: nothing to build or publish" in again.reason
    assert world.builder.builds == 1, "no gzip restored, and none needed"
    assert world.bucket.puts == puts


def test_index_stage_rebuilds_when_a_restored_manifests_digests_differ(world: World) -> None:
    first = world.refresh()
    assert first.counts is not None
    restored_alone(world, first.counts.index_id)
    write_store(world.parsed, OPENEV_STORE, ["Invented camp evidence", "Invented later camp evidence"])

    second = world.refresh()

    assert second.outcome is StageOutcome.COMPLETED, second.reason
    assert second.counts is not None and second.counts.index_id != first.counts.index_id
    assert world.builder.builds == 2
    assert published_with(world, second) == second.counts.index_id


def test_index_stage_never_publishes_from_a_restored_manifest(world: World) -> None:
    """The pointer names another index than the restored one, whose digests match: a publish would put
    a manifest up without its files, so the stage fails instead and the pointer stays."""
    first = world.refresh()
    assert first.counts is not None
    write_store(world.parsed, OPENEV_STORE, ["Invented camp evidence", "Invented later camp evidence"])
    second = world.refresh()
    assert second.counts is not None
    shutil.rmtree(world.out / second.counts.index_id)
    restored_alone(world, first.counts.index_id)
    write_store(world.parsed, OPENEV_STORE, ["Invented camp evidence"])
    puts = list(world.bucket.puts)

    refused = world.refresh()

    assert refused.outcome is StageOutcome.FAILED, refused.reason
    assert "never published" in refused.reason
    assert world.bucket.puts == puts
    pointer = world.pointer()
    assert pointer is not None and pointer.index_id == second.counts.index_id
