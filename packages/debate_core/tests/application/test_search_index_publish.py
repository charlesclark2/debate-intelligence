"""`tub index publish` against the S3 test double: the pointer last, and nothing on a version mismatch (ac5).

The bucket is moto's, through the real `S3EvidenceObjectStore` (the `evidence_bucket` fixture in
`tests/fixtures/moto_evidence_bucket.py`), wrapped so a test can see the order of the writes and make one
fail. The index is a real one, built by `SearchIndexBuildService` from a one-card synthetic store.
Nothing here reaches AWS: moto answers botocore in-process and sockets are disabled.
"""

from __future__ import annotations

import asyncio
import gzip
import hashlib
import json
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Final

import pytest
from backports import zstd

from debate_core.application.caselist.suppression import RecordedSuppressionList
from debate_core.application.errors import NotFound, StoreUnavailable
from debate_core.application.ports.evidence_store import EvidenceObjectStore, ObjectInfo
from debate_core.application.ports.parsed_store import (
    DocumentRecord,
    OccurrenceRecord,
    SourceEntry,
    SourceOutcome,
)
from debate_core.application.ports.suppression import disclosure_digest
from debate_core.application.search_index_build import BuiltSearchIndex, SearchIndexBuildService
from debate_core.application.search_index_publish import (
    SearchIndexFilesDamaged,
    SearchIndexPublishService,
    SearchIndexVersionMismatch,
    UnreadableSearchIndexManifest,
)
from debate_core.domain.card_occurrence import ClusterMembership
from debate_core.domain.caselist import Event, SourceFormat, SourceOrigin
from debate_core.domain.debate_files import CardCompleteness, FileImportProvenance, ParsedCard, ParsedDocument
from debate_core.domain.search_index import (
    SEARCH_INDEX_CARDS_SQLITE_NAME,
    SEARCH_INDEX_CARDS_ZSTD_NAME,
    SEARCH_INDEX_MANIFEST_NAME,
    SEARCH_INDEX_POINTER_KEY,
    SEARCH_INDEX_SQLITE_NAME,
    SEARCH_INDEX_ZSTD_NAME,
    IndexFile,
    SearchIndexPointer,
)
from debate_core.domain.style_profile import StyleMatchSource
from debate_core.evidence.fingerprints import FINGERPRINT_VERSION, card_fingerprint
from debate_core.integrations.local.search_index import SqliteSearchIndexWriter
from debate_core.integrations.local.search_index_object import object_decoder
from debate_core.integrations.local.suppression_list import local_suppression_list_file
from debate_core.integrations.s3 import S3EvidenceObjectStore
from debate_core.testing.fakes.caselist import InMemoryCaselistRepository
from debate_core.testing.fakes.parsed_store import InMemoryParsedStore

if TYPE_CHECKING:  # pragma: no cover - import for the type checker only
    from mypy_boto3_s3.client import S3Client

CASELIST: Final = "hsld26"
PARSER: Final = "2026.10.18-docx-5"
PROFILE: Final = "2026.09.20-verbatim-1"
SOURCE: Final = "1" * 64


def build(tmp_path: Path, text: str, cite: str = "Okonkwo 26") -> BuiltSearchIndex:
    """A one-document index of a card with `text` and `cite`, built the way `tub index build` builds one.
    The cite is in the card half; the text is not."""
    card = ParsedCard(
        tag="Invented growth claim",
        full_cite=cite,
        evidence_text=text,
        completeness=CardCompleteness.FULL,
        match_source=StyleMatchSource.HEURISTIC,
        confidence=0.9,
        provenance=FileImportProvenance(
            source_sha256=SOURCE,
            source_path="placeholder.docx",
            origin=SourceOrigin.CASELIST_ARCHIVE,
            caselist=CASELIST,
            snapshot=date(2026, 9, 1),
            first_element_index=0,
            last_element_index=2,
            parser_version=PARSER,
            profile_version=PROFILE,
        ),
    )
    store = InMemoryParsedStore()
    fields = {
        "caselist": CASELIST,
        "snapshot": "2026-09-01",
        "source_sha256": SOURCE,
        "parser_version": PARSER,
        "profile_version": PROFILE,
        "fingerprint_version": FINGERPRINT_VERSION,
    }
    document = ParsedDocument(
        source_sha256=SOURCE,
        source_path="placeholder.docx",
        parser_version=PARSER,
        profile_version=PROFILE,
        cards=(card,),
    )
    asyncio.run(
        store.write_source(
            CASELIST,
            PARSER,
            SourceEntry.model_validate(
                {
                    **fields,
                    "source_format": SourceFormat.DOCX,
                    "byte_size": 1,
                    "outcome": SourceOutcome.PARSED,
                    "cards": 1,
                }
            ),
            DocumentRecord.from_parsed_document(
                document,
                caselist=CASELIST,
                snapshot="2026-09-01",
                fingerprint_version=FINGERPRINT_VERSION,
                camp=None,
            ),
        )
    )
    row = OccurrenceRecord.model_validate(
        {
            **fields,
            "last_snapshot": "2026-09-08",
            "disclosure": disclosure_digest(CASELIST, "Maple Grove/QX/invented.docx"),
            "first_element_index": 0,
            "last_element_index": 2,
            "exact_fingerprint": card_fingerprint(card).exact_fingerprint,
            "cluster_id": card_fingerprint(card).exact_fingerprint,
            "membership": ClusterMembership.NEAR_DUPLICATE,
            "completeness": CardCompleteness.FULL,
        }
    )
    asyncio.run(store.write_aggregates(CASELIST, PARSER, index=(), failures=(), occurrences=(row,)))
    service = SearchIndexBuildService(
        parsed_store=store,
        caselists=InMemoryCaselistRepository(),
        suppression=RecordedSuppressionList(local_suppression_list_file(tmp_path / "data")),
        writer=SqliteSearchIndexWriter(),
        parser_version=PARSER,
        event_for_caselist={CASELIST: Event.LD}.get,
        release_manifest_lines=lambda _key: (),
    )
    return asyncio.run(service.build((CASELIST,), tmp_path / "out"))


class RecordingStore:
    """The S3 store, with every write recorded in order and, when asked, one key's write refused."""

    def __init__(self, inner: EvidenceObjectStore, *, refuse: str | None = None) -> None:
        self.inner = inner
        self.refuse = refuse
        self.puts: list[str] = []

    async def list_objects(self, prefix: str) -> tuple[ObjectInfo, ...]:
        return await self.inner.list_objects(prefix)

    async def head(self, key: str) -> ObjectInfo:
        return await self.inner.head(key)

    async def put_file(self, key: str, source: Path) -> ObjectInfo:
        if self.refuse is not None and key.endswith(self.refuse):
            raise StoreUnavailable("PutObject", key, "connection reset")
        self.puts.append(key)
        return await self.inner.put_file(key, source)

    async def get_file(self, key: str, destination: Path) -> ObjectInfo:
        return await self.inner.get_file(key, destination)


@pytest.fixture
def bucket(evidence_bucket: str, s3_client: S3Client) -> S3EvidenceObjectStore:
    return S3EvidenceObjectStore(bucket=evidence_bucket, client=s3_client)


def publisher(store: EvidenceObjectStore, *, parser_version: str = PARSER) -> SearchIndexPublishService:
    return SearchIndexPublishService(
        object_decoder=object_decoder, bucket=store, parser_version=parser_version
    )


def current_pointer(bucket: S3EvidenceObjectStore, tmp_path: Path) -> SearchIndexPointer:
    landed = tmp_path / "fetched-current.json"
    asyncio.run(bucket.get_file(SEARCH_INDEX_POINTER_KEY, landed))
    return SearchIndexPointer.model_validate_json(landed.read_bytes())


def test_search_index_publish_writes_the_object_then_the_manifest_then_the_pointer(
    tmp_path: Path, bucket: S3EvidenceObjectStore
) -> None:
    built = build(tmp_path, "Invented growth always ends badly")
    recording = RecordingStore(bucket)
    published = asyncio.run(publisher(recording).publish(built.directory))

    index_id = built.manifest.index_id
    assert recording.puts == [
        f"reports/tub/search/{index_id}/search-index.sqlite.zst",
        f"reports/tub/search/{index_id}/search-index-cards.sqlite.zst",
        f"reports/tub/search/{index_id}/manifest.json",
        "reports/tub/search/current.json",
    ]
    pointer = current_pointer(bucket, tmp_path)
    assert pointer == published.pointer
    assert pointer.index_id == index_id
    assert (
        pointer.object_sha256
        == hashlib.sha256((built.directory / SEARCH_INDEX_ZSTD_NAME).read_bytes()).hexdigest()
    )
    assert (
        pointer.manifest_sha256
        == hashlib.sha256((built.directory / SEARCH_INDEX_MANIFEST_NAME).read_bytes()).hexdigest()
    )
    assert pointer.sqlite_sha256 == built.manifest.sqlite_file.sha256
    fetched = tmp_path / "fetched.zst"
    asyncio.run(bucket.get_file(pointer.object_key, fetched))
    assert hashlib.sha256(zstd.decompress(fetched.read_bytes())).hexdigest() == pointer.sqlite_sha256
    card_object = (built.directory / SEARCH_INDEX_CARDS_ZSTD_NAME).read_bytes()
    assert (pointer.card_object_key, pointer.card_object_sha256, pointer.card_sqlite_sha256) == (
        f"reports/tub/search/{index_id}/search-index-cards.sqlite.zst",
        hashlib.sha256(card_object).hexdigest(),
        hashlib.sha256((built.directory / SEARCH_INDEX_CARDS_SQLITE_NAME).read_bytes()).hexdigest(),
    )
    fetched_cards = tmp_path / "fetched-cards.zst"
    assert pointer.card_object_key is not None
    asyncio.run(bucket.get_file(pointer.card_object_key, fetched_cards))
    assert fetched_cards.read_bytes() == card_object


@pytest.mark.parametrize(
    "refused",
    [SEARCH_INDEX_ZSTD_NAME, SEARCH_INDEX_CARDS_ZSTD_NAME, SEARCH_INDEX_MANIFEST_NAME, "current.json"],
)
def test_search_index_publish_leaves_the_previous_pointer_when_a_write_fails(
    tmp_path: Path, bucket: S3EvidenceObjectStore, refused: str
) -> None:
    first = build(tmp_path / "first", "Invented growth always ends badly")
    asyncio.run(publisher(bucket).publish(first.directory))
    second = build(tmp_path / "second", "Invented trade collapses without invented tariffs")
    assert second.manifest.index_id != first.manifest.index_id

    with pytest.raises(StoreUnavailable):
        asyncio.run(publisher(RecordingStore(bucket, refuse=refused)).publish(second.directory))

    assert current_pointer(bucket, tmp_path).index_id == first.manifest.index_id


def test_search_index_publish_writes_no_pointer_to_an_empty_bucket_when_the_manifest_fails(
    tmp_path: Path, bucket: S3EvidenceObjectStore
) -> None:
    built = build(tmp_path, "Invented growth always ends badly")
    with pytest.raises(StoreUnavailable):
        asyncio.run(
            publisher(RecordingStore(bucket, refuse=SEARCH_INDEX_MANIFEST_NAME)).publish(built.directory)
        )
    with pytest.raises(NotFound):
        asyncio.run(bucket.head(SEARCH_INDEX_POINTER_KEY))


def test_search_index_publish_refuses_another_parser_version_and_uploads_nothing(
    tmp_path: Path, bucket: S3EvidenceObjectStore
) -> None:
    built = build(tmp_path, "Invented growth always ends badly")
    recording = RecordingStore(bucket)
    with pytest.raises(SearchIndexVersionMismatch) as refused:
        asyncio.run(publisher(recording, parser_version="2026.11.01-docx-6").publish(built.directory))
    assert (refused.value.field, refused.value.built, refused.value.running) == (
        "parser version",
        PARSER,
        "2026.11.01-docx-6",
    )
    assert recording.puts == []


@pytest.mark.parametrize(
    ("field", "edited"),
    [
        ("fingerprint version", {"fingerprint_version": "card-fingerprint-v3"}),
        (
            "format version",
            {
                "format_version": 3,
                "gzip_level": 6,
                "gzip_object": IndexFile(name="search-index.sqlite.gz", bytes=1, sha256="b" * 64),
                "zstd_level": None,
                "zstd_object": None,
                "card_file": None,
                "card_object": None,
            },
        ),
    ],
)
def test_search_index_publish_refuses_another_fingerprint_or_format_version(
    tmp_path: Path, bucket: S3EvidenceObjectStore, field: str, edited: dict[str, object]
) -> None:
    built = build(tmp_path, "Invented growth always ends badly")
    manifest_path = built.directory / SEARCH_INDEX_MANIFEST_NAME
    manifest_path.write_bytes(built.manifest.model_copy(update=edited).to_json_bytes())
    recording = RecordingStore(bucket)
    with pytest.raises(SearchIndexVersionMismatch) as refused:
        asyncio.run(publisher(recording).publish(built.directory))
    assert refused.value.field == field
    assert recording.puts == []


def test_search_index_publish_refuses_an_object_the_manifest_does_not_record(
    tmp_path: Path, bucket: S3EvidenceObjectStore
) -> None:
    built = build(tmp_path, "Invented growth always ends badly")
    other = build(tmp_path / "other", "Invented trade collapses without invented tariffs")
    (built.directory / SEARCH_INDEX_ZSTD_NAME).write_bytes(
        (other.directory / SEARCH_INDEX_ZSTD_NAME).read_bytes()
    )
    recording = RecordingStore(bucket)
    with pytest.raises(SearchIndexFilesDamaged):
        asyncio.run(publisher(recording).publish(built.directory))
    assert recording.puts == []


def test_search_index_publish_refuses_a_whole_object_under_another_digest_before_uploading(
    tmp_path: Path, bucket: S3EvidenceObjectStore
) -> None:
    built = build(tmp_path, "Invented growth always ends badly")
    other = built.manifest.published_object.model_copy(update={"sha256": "b" * 64})
    manifest = built.manifest.model_copy(update={"zstd_object": other})
    (built.directory / SEARCH_INDEX_MANIFEST_NAME).write_bytes(manifest.to_json_bytes())
    recording = RecordingStore(bucket)
    with pytest.raises(SearchIndexFilesDamaged, match="is not the file its manifest records"):
        asyncio.run(publisher(recording).publish(built.directory))
    assert recording.puts == []


def recorded_as(built: BuiltSearchIndex, compressed: bytes) -> None:
    """`compressed` in place of `built`'s object, its size and digest written into the manifest."""
    (built.directory / SEARCH_INDEX_ZSTD_NAME).write_bytes(compressed)
    recorded = IndexFile(
        name=SEARCH_INDEX_ZSTD_NAME, bytes=len(compressed), sha256=hashlib.sha256(compressed).hexdigest()
    )
    manifest = built.manifest.model_copy(update={"zstd_object": recorded})
    (built.directory / SEARCH_INDEX_MANIFEST_NAME).write_bytes(manifest.to_json_bytes())


@pytest.mark.parametrize("damage", ["another file of the same size", "another file of another size"])
def test_search_index_publish_refuses_an_object_that_holds_another_file(
    tmp_path: Path, bucket: S3EvidenceObjectStore, damage: str
) -> None:
    """The check the function no longer makes (the PM's ruling Q3 of 2026-12-19) is made here, before
    anything is uploaded: the object's own digest is right, and the file inside it is not the index."""
    built = build(tmp_path, "Invented growth always ends badly")
    sqlite = (built.directory / SEARCH_INDEX_SQLITE_NAME).read_bytes()
    other = sqlite[:-1] + bytes([sqlite[-1] ^ 0x01]) if "same size" in damage else sqlite + b"\x00"
    recorded_as(built, zstd.compress(other))
    recording = RecordingStore(bucket)
    with pytest.raises(SearchIndexFilesDamaged, match="does not decompress to the SQLite file"):
        asyncio.run(publisher(recording).publish(built.directory))
    assert recording.puts == []


@pytest.mark.parametrize("damage", ["followed by a byte", "cut short", "gzip"])
def test_search_index_publish_refuses_an_object_that_is_not_one_whole_zstd_frame(
    tmp_path: Path, bucket: S3EvidenceObjectStore, damage: str
) -> None:
    built = build(tmp_path, "Invented growth always ends badly")
    whole = (built.directory / SEARCH_INDEX_ZSTD_NAME).read_bytes()
    damaged = {
        "followed by a byte": whole + b"\x00",
        "cut short": whole[:-1],
        "gzip": gzip.compress((built.directory / SEARCH_INDEX_SQLITE_NAME).read_bytes(), mtime=0),
    }
    recorded_as(built, damaged[damage])
    recording = RecordingStore(bucket)
    with pytest.raises(SearchIndexFilesDamaged, match="does not decompress;"):
        asyncio.run(publisher(recording).publish(built.directory))
    assert recording.puts == []


def test_search_index_publish_refuses_a_directory_without_a_manifest(
    tmp_path: Path, bucket: S3EvidenceObjectStore
) -> None:
    built = build(tmp_path, "Invented growth always ends badly")
    (built.directory / SEARCH_INDEX_MANIFEST_NAME).write_text(
        json.dumps({"index_id": "nope"}), encoding="utf-8"
    )
    with pytest.raises(UnreadableSearchIndexManifest):
        asyncio.run(publisher(bucket).publish(built.directory))
    (built.directory / SEARCH_INDEX_MANIFEST_NAME).unlink()
    with pytest.raises(UnreadableSearchIndexManifest):
        asyncio.run(publisher(bucket).publish(built.directory))


class MisreportingStore(RecordingStore):
    """A bucket that stores the compressed object and says it holds other bytes, as a damaged write would."""

    misreported = SEARCH_INDEX_ZSTD_NAME

    async def put_file(self, key: str, source: Path) -> ObjectInfo:
        stored = await super().put_file(key, source)
        if key.endswith(f"/{self.misreported}"):
            return ObjectInfo(key=stored.key, size=stored.size, sha256="0" * 64, version_id=stored.version_id)
        return stored


def test_search_index_publish_stops_before_the_pointer_when_the_object_lands_with_another_digest(
    tmp_path: Path, bucket: S3EvidenceObjectStore
) -> None:
    built = build(tmp_path, "Invented growth always ends badly")
    misreporting = MisreportingStore(bucket)
    with pytest.raises(SearchIndexFilesDamaged, match="landed in the bucket with another digest"):
        asyncio.run(publisher(misreporting).publish(built.directory))
    assert misreporting.puts == [f"reports/tub/search/{built.manifest.index_id}/search-index.sqlite.zst"]
    with pytest.raises(NotFound):
        asyncio.run(bucket.head(SEARCH_INDEX_POINTER_KEY))


# ------------------------------------------------------------------------------------------------
# Format 5's card half (`v1-e39-t35`): its object checked and uploaded as the search half's is
# ------------------------------------------------------------------------------------------------


def test_search_index_publish_refuses_a_card_object_the_manifest_does_not_record(
    tmp_path: Path, bucket: S3EvidenceObjectStore
) -> None:
    built = build(tmp_path, "Invented growth always ends badly")
    other = build(tmp_path / "other", "Invented growth always ends badly", cite="Adeyemi 25")
    (built.directory / SEARCH_INDEX_CARDS_ZSTD_NAME).write_bytes(
        (other.directory / SEARCH_INDEX_CARDS_ZSTD_NAME).read_bytes()
    )
    recording = RecordingStore(bucket)
    with pytest.raises(SearchIndexFilesDamaged, match="search-index-cards.sqlite.zst"):
        asyncio.run(publisher(recording).publish(built.directory))
    assert recording.puts == []


def test_search_index_publish_refuses_a_missing_card_object(
    tmp_path: Path, bucket: S3EvidenceObjectStore
) -> None:
    built = build(tmp_path, "Invented growth always ends badly")
    (built.directory / SEARCH_INDEX_CARDS_ZSTD_NAME).unlink()
    recording = RecordingStore(bucket)
    with pytest.raises(SearchIndexFilesDamaged, match="is missing"):
        asyncio.run(publisher(recording).publish(built.directory))
    assert recording.puts == []


def test_search_index_publish_refuses_a_card_object_that_holds_another_file(
    tmp_path: Path, bucket: S3EvidenceObjectStore
) -> None:
    built = build(tmp_path, "Invented growth always ends badly")
    cards = (built.directory / SEARCH_INDEX_CARDS_SQLITE_NAME).read_bytes()
    compressed = zstd.compress(cards[:-1] + bytes([cards[-1] ^ 0x01]))
    (built.directory / SEARCH_INDEX_CARDS_ZSTD_NAME).write_bytes(compressed)
    recorded = IndexFile(
        name=SEARCH_INDEX_CARDS_ZSTD_NAME,
        bytes=len(compressed),
        sha256=hashlib.sha256(compressed).hexdigest(),
    )
    manifest = built.manifest.model_copy(update={"card_object": recorded})
    (built.directory / SEARCH_INDEX_MANIFEST_NAME).write_bytes(manifest.to_json_bytes())
    recording = RecordingStore(bucket)
    with pytest.raises(SearchIndexFilesDamaged, match="does not decompress to the SQLite file"):
        asyncio.run(publisher(recording).publish(built.directory))
    assert recording.puts == []


def test_search_index_publish_stops_before_the_pointer_when_the_card_object_lands_with_another_digest(
    tmp_path: Path, bucket: S3EvidenceObjectStore
) -> None:
    built = build(tmp_path, "Invented growth always ends badly")
    misreporting = MisreportingStore(bucket)
    misreporting.misreported = SEARCH_INDEX_CARDS_ZSTD_NAME
    with pytest.raises(SearchIndexFilesDamaged, match="landed in the bucket with another digest"):
        asyncio.run(publisher(misreporting).publish(built.directory))
    assert (
        misreporting.puts[-1] == f"reports/tub/search/{built.manifest.index_id}/search-index-cards.sqlite.zst"
    )
    with pytest.raises(NotFound):
        asyncio.run(bucket.head(SEARCH_INDEX_POINTER_KEY))
