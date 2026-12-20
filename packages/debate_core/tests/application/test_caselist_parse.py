"""`CaselistParseService`: the incremental parse pipeline (`v1-e31-t06-parse-pipeline`).

Run over a fictional caselist imported by the real importer
(`tests/fixtures/parse_pipeline/build_parse_world.py`), whose documents are the `v1-e31-t03`
structural fixtures. Every count asserted here is the hand-written :data:`EXPECTED` of that
fixture, derived from its table without running the parser (working agreement 6).

What each test holds the service to:

* ac1: a second run parses nothing and reports every source skipped; a new snapshot parses only its
  new sources; `--reparse`, a parser bump and a profile bump each write a new version directory and
  leave the old one byte for byte.
* ac2: every record the run writes carries the six fields.
* ac3: one failing source never stops the run; it is recorded with its typed reason; the failure
  rate counts PDFs and `.doc` files on neither side; the pool survives a parse past its time limit
  and a worker that dies.
* The full-archive namespace is never enumerated, and never reaches the occurrence table.
* Nothing the run logs names a school, a team, a path or a word of a card.

Publishing (`-k publish`) and the removal criterion (ac6) have their own tests: the publish tests
below, and `caselist/test_parsed_store_removal.py`.
"""

from __future__ import annotations

import functools
import gzip
import hashlib
import inspect
import itertools
import json
import logging
import time
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final, cast

import pytest
from tests.fixtures.caselist.interruptible_bucket import ScriptedBucket
from tests.fixtures.caselist.publish_expectations import FICTIONAL_IDENTIFIERS
from tests.fixtures.parse_pipeline.build_parse_world import (
    BODIES,
    CASELIST,
    EXPECTED,
    R1_COPY_PATH,
    R1_PATH,
    R5_PATH,
    WEEKS,
    digest_of,
    import_weeks,
)

from debate_core.application import caselist_parse as caselist_parse_module
from debate_core.application.caselist.evidence_listing import LocalEvidence
from debate_core.application.caselist.manifest import full_archive_manifest_key
from debate_core.application.caselist.parse_workers import (
    InProcessParseRunner,
    LoadableJob,
    ParseJob,
    ParseResult,
    ProcessPoolParseRunner,
)
from debate_core.application.caselist.parsed_publish import ParsedStorePublisher
from debate_core.application.caselist.publish_service import SourceResult
from debate_core.application.caselist.suppression import RecordedSuppressionList
from debate_core.application.caselist_card_stats import CardPlacer, CaselistCardStatsService, ClusterPlacement
from debate_core.application.caselist_parse import CaselistParseService, ParseRunReport
from debate_core.application.errors import StoreProfileNotConfigured
from debate_core.application.ports.debate_files import DebateFileParser
from debate_core.application.ports.parsed_store import (
    AGGREGATE_NAMES,
    SourceOutcome,
    version_directory_name,
)
from debate_core.application.ports.placement_state import PLACEMENT_STATE_NAME
from debate_core.application.ports.suppression import (
    ReasonCode,
    SuppressionAction,
    SuppressionEntry,
    disclosure_digest,
)
from debate_core.domain.card_occurrence import ClusterMembership
from debate_core.domain.caselist import SnapshotDate, SourceDocument
from debate_core.domain.debate_files import ParsedDocument, ParseFailure
from debate_core.evidence.fingerprints import FINGERPRINT_VERSION
from debate_core.evidence.near_duplicates import NearDuplicateThresholds
from debate_core.evidence.placed_components import BodyPlace
from debate_core.integrations.docx_parser import DOCX_PARSER_VERSION, DebateDocxParser
from debate_core.integrations.local import FsEvidenceObjectStore
from debate_core.integrations.local.parsed_store import LocalParsedStore
from debate_core.integrations.local.suppression_list import local_suppression_list_file
from debate_core.integrations.s3 import S3EvidenceObjectStore
from debate_core.testing.fakes.caselist import build_fake_caselist_repository
from debate_core.testing.fakes.debate_files import MisbehavingDebateFileParser

if TYPE_CHECKING:  # pragma: no cover - imported for the type checker only
    from mypy_boto3_s3.client import S3Client

THROUGH_0908: Final = date(2026, 9, 8)
THROUGH_0915: Final = date(2026, 9, 15)
SIX_FIELDS: Final = (
    "caselist",
    "snapshot",
    "source_sha256",
    "parser_version",
    "profile_version",
    "fingerprint_version",
)


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


class CountingParser:
    """The real parser, counting the sources it is asked to read."""

    def __init__(
        self,
        inner: DebateFileParser | None = None,
        *,
        parser_version: str | None = None,
        profile_version: str | None = None,
    ) -> None:
        self._inner = inner or DebateDocxParser()
        self._parser_version = parser_version
        self._profile_version = profile_version
        self.parsed: list[str] = []

    @property
    def parser_version(self) -> str:
        return self._parser_version or self._inner.parser_version

    @property
    def profile_version(self) -> str:
        return self._profile_version or self._inner.profile_version

    def parse(
        self,
        content: bytes,
        source: SourceDocument,
        *,
        source_path: str,
        snapshot: SnapshotDate | None = None,
        camp: str | None = None,
    ) -> ParsedDocument | ParseFailure:
        self.parsed.append(source.sha256)
        result = self._inner.parse(content, source, source_path=source_path, snapshot=snapshot, camp=camp)
        if isinstance(result, ParsedDocument) and (self._parser_version or self._profile_version):
            return result.model_copy(
                update={
                    "parser_version": self.parser_version,
                    "profile_version": self.profile_version,
                    "cards": tuple(
                        card.model_copy(
                            update={
                                "provenance": card.provenance.model_copy(
                                    update={
                                        "parser_version": self.parser_version,
                                        "profile_version": self.profile_version,
                                    }
                                )
                            }
                        )
                        for card in result.cards
                    ),
                }
            )
        return result


@dataclass
class World:
    """A data directory holding the fictional caselist, and a service over it."""

    data_dir: Path
    zips_dir: Path

    @property
    def local(self) -> LocalEvidence:
        objects = FsEvidenceObjectStore(self.data_dir)
        blobs = FsEvidenceObjectStore(self.data_dir, subdirectory=Path("blobs"))
        return LocalEvidence(
            objects=objects, blobs=blobs, object_path_for=objects.path_for, blob_path_for=blobs.path_for
        )

    @property
    def store(self) -> LocalParsedStore:
        return LocalParsedStore(self.data_dir)

    @property
    def suppression(self) -> RecordedSuppressionList:
        return RecordedSuppressionList(local_suppression_list_file(self.data_dir))

    def service(
        self,
        parser: DebateFileParser | None = None,
        *,
        runner: Any = None,
        threshold: float = 0.5,
        minimum: int = 1,
    ) -> CaselistParseService:
        return CaselistParseService(
            local=self.local,
            store=self.store,
            parser=parser or DebateDocxParser(),
            runner=runner or InProcessParseRunner(),
            suppression=self.suppression,
            card_placer=CaselistCardStatsService(build_fake_caselist_repository()).placer,
            failure_rate_threshold=threshold,
            failure_rate_minimum_sources=minimum,
        )

    async def run(self, parser: DebateFileParser | None = None, **plan: Any) -> ParseRunReport:
        service = self.service(parser)
        return await service.run(await service.plan(CASELIST, **plan))

    def tree(self, version: str = DOCX_PARSER_VERSION) -> dict[str, bytes]:
        root = self.store.root / CASELIST / version
        return {
            path.relative_to(root).as_posix(): path.read_bytes()
            for path in sorted(root.rglob("*"))
            if path.is_file()
        }

    def lines(self, name: str, version: str = DOCX_PARSER_VERSION) -> list[dict[str, Any]]:
        path = self.store.root / CASELIST / version / name
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    async def suppress(self, sha256: str, *, path: str | None = None) -> None:
        """Append a suppression entry the way a removal on another machine leaves one here."""
        await self.suppression.append(
            [
                SuppressionEntry(
                    action=SuppressionAction.SUPPRESS,
                    sha256=sha256,
                    disclosure=disclosure_digest(CASELIST, path) if path is not None else None,
                    recorded_at=datetime(2026, 9, 30, 18, 0, tzinfo=UTC),
                    reason=ReasonCode.POLICY,
                    request_id="RM-2026-91",
                )
            ]
        )


@pytest.fixture
async def world(tmp_path: Path) -> World:
    """09-01 and 09-08 imported; nothing parsed yet."""
    built = World(data_dir=tmp_path / "evidence", zips_dir=tmp_path / "zips")
    await import_weeks(built.data_dir, built.zips_dir, through=THROUGH_0908)
    return built


# ------------------------------------------------------------------------------------------------
# A first run
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_a_first_run_parses_every_source_and_reports_the_hand_derived_counts(world: World) -> None:
    expected = EXPECTED["after_0908"]
    report = await world.run()

    assert report.plan.in_scope == expected["sources"]
    assert report.attempted == expected["sources"]
    assert report.parsed == expected["parsed"]
    assert report.cards == expected["cards"]
    assert report.unsupported == expected["unsupported"]
    assert report.failed == expected["failed"]
    assert report.failure_rate == expected["failure_rate"]
    assert report.store is not None
    assert (report.store.sources, report.store.cards, report.store.occurrences) == (
        expected["sources"],
        expected["cards"],
        expected["occurrences"],
    )
    assert report.plan.version == DOCX_PARSER_VERSION
    assert report.plan.new_version
    assert report.plan.superseded is None


@pytest.mark.anyio
async def test_progress_hears_how_many_sources_are_done_after_each_one(world: World) -> None:
    """What a backfile import's progress lines count (`v1-e40-t32`): a number, never which source."""
    service = world.service()
    heard: list[int] = []

    await service.run(await service.plan(CASELIST), progress=heard.append)

    assert heard == list(range(1, EXPECTED["after_0908"]["sources"] + 1))


@pytest.mark.anyio
async def test_the_occurrence_table_has_a_row_per_card_per_disclosure_named_by_its_digest(
    world: World,
) -> None:
    """The same file under three paths over two weeks: one parse, one row per path, with its span.

    R1 is listed in both weeks, its `(1)` copy and R5 only in the second. Re-listing a path in a
    later week moves its row's `last_snapshot`; it adds no row.
    """
    await world.run()
    rows = world.lines("occurrences.jsonl")
    verbatim = [row for row in rows if row["source_sha256"] == digest_of("verbatim")]
    assert sorted((row["disclosure"], row["snapshot"], row["last_snapshot"]) for row in verbatim) == sorted(
        [
            (disclosure_digest(CASELIST, R1_PATH), "2026-09-01", "2026-09-08"),
            (disclosure_digest(CASELIST, R1_COPY_PATH), "2026-09-08", "2026-09-08"),
            (disclosure_digest(CASELIST, R5_PATH), "2026-09-08", "2026-09-08"),
        ]
    )
    assert {row["completeness"] for row in rows if row["source_sha256"] == digest_of("wiki")} == {
        "ABBREVIATED",
        "CITE_ONLY",
    }
    wiki = [row for row in rows if row["source_sha256"] == digest_of("wiki")]
    assert {(row["snapshot"], row["last_snapshot"]) for row in wiki} == {("2026-09-01", "2026-09-08")}


@pytest.mark.anyio
async def test_a_later_week_listing_the_same_disclosures_moves_their_span_and_adds_no_row(
    world: World,
) -> None:
    await world.run()
    before = {
        (row["source_sha256"], row["first_element_index"], row["disclosure"]): row["snapshot"]
        for row in world.lines("occurrences.jsonl")
    }
    await import_weeks(world.data_dir, world.zips_dir, through=THROUGH_0915, after=THROUGH_0908)

    await world.run()

    rows = world.lines("occurrences.jsonl")
    carried = [row for row in rows if row["source_sha256"] != digest_of("direct")]
    assert {(row["source_sha256"], row["first_element_index"], row["disclosure"]) for row in carried} == set(
        before
    )
    assert all(
        row["snapshot"] == before[(row["source_sha256"], row["first_element_index"], row["disclosure"])]
        for row in carried
    )
    assert {row["last_snapshot"] for row in rows} == {"2026-09-15"}


# ------------------------------------------------------------------------------------------------
# ac1: incremental
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_a_second_run_over_an_unchanged_store_parses_nothing_and_skips_every_source(
    world: World,
) -> None:
    await world.run()
    before = world.tree()
    parser = CountingParser()

    report = await world.run(parser)

    assert parser.parsed == []
    assert report.attempted == 0
    assert report.plan.skipped == EXPECTED["after_0908"]["sources"]
    assert report.parsed == 0
    assert world.tree() == before


@pytest.mark.anyio
async def test_importing_a_new_snapshot_parses_only_its_new_sources(world: World) -> None:
    await world.run()
    await import_weeks(world.data_dir, world.zips_dir, through=THROUGH_0915, after=THROUGH_0908)
    parser = CountingParser()

    report = await world.run(parser)

    expected = EXPECTED["after_0915"]
    assert parser.parsed == [digest_of("direct")]
    assert report.parsed == expected["parsed_this_run"]
    assert report.plan.skipped == expected["skipped_this_run"]
    assert report.store is not None
    assert (report.store.sources, report.store.cards, report.store.occurrences) == (
        expected["sources"],
        expected["cards"],
        expected["occurrences"],
    )


@pytest.mark.anyio
async def test_a_snapshot_run_parses_only_that_snapshots_unparsed_sources(world: World) -> None:
    service = world.service()
    await service.run(await service.plan(CASELIST, snapshot="2026-09-01"))
    parser = CountingParser()

    report = await world.run(parser, snapshot="2026-09-08")

    assert sorted(parser.parsed) == sorted(digest_of(body) for body in ("cardmirror", "doc", "broken"))
    assert report.plan.skipped == 3


@pytest.mark.anyio
async def test_reparse_writes_a_new_version_directory_and_leaves_the_old_one_byte_for_byte(
    world: World,
) -> None:
    await world.run()
    before = world.tree()
    parser = CountingParser()

    report = await world.run(parser, reparse=True)

    newer = version_directory_name(DOCX_PARSER_VERSION, 2)
    assert report.plan.version == newer
    assert report.plan.superseded == DOCX_PARSER_VERSION
    assert len(parser.parsed) == EXPECTED["after_0908"]["sources"]
    assert world.tree() == before
    assert set(world.tree(newer)) == set(before)
    again = CountingParser()
    assert (await world.run(again)).plan.version == newer
    assert again.parsed == []


@pytest.mark.anyio
async def test_a_parser_version_bump_parses_everything_into_its_own_directory(world: World) -> None:
    await world.run()
    before = world.tree()
    bumped = CountingParser(parser_version="2026.10.01-docx-2")

    report = await world.run(bumped)

    assert report.plan.version == "2026.10.01-docx-2"
    assert len(bumped.parsed) == EXPECTED["after_0908"]["sources"]
    assert world.tree() == before
    assert {row["parser_version"] for row in world.lines("index.jsonl", "2026.10.01-docx-2")} == {
        "2026.10.01-docx-2"
    }


@pytest.mark.anyio
async def test_a_profile_bump_under_the_same_parser_reparses_into_a_new_generation(world: World) -> None:
    """The skip key includes the profile version: a new profile is a re-parse, never a skip."""
    await world.run()
    before = world.tree()
    bumped = CountingParser(profile_version="2026.10.01-verbatim-2")

    report = await world.run(bumped)

    assert report.plan.version == version_directory_name(DOCX_PARSER_VERSION, 2)
    assert len(bumped.parsed) == EXPECTED["after_0908"]["sources"]
    assert world.tree() == before
    assert {row["profile_version"] for row in world.lines("index.jsonl", report.plan.version)} == {
        "2026.10.01-verbatim-2"
    }


@pytest.mark.anyio
async def test_a_dry_run_plans_and_writes_nothing(world: World) -> None:
    service = world.service()
    plan = await service.plan(CASELIST)
    report = service.dry_run(plan)

    assert len(plan.to_parse) == EXPECTED["after_0908"]["sources"]
    assert report.attempted == 0
    assert not (world.data_dir / "parsed").exists()


# ------------------------------------------------------------------------------------------------
# The dry run says when a new version directory starts, and which it supersedes (v1-e31-t16 ac3)
# ------------------------------------------------------------------------------------------------
#
# Before v1-e31-t16 a plan said `new_version: false` and `superseded: null` for a parser version
# bump, which starts a new directory and leaves the previous parser's behind, and for the first
# parse of a caselist. Only a new generation of the same parser version was reported.


@pytest.mark.anyio
async def test_a_dry_run_for_a_parser_version_bump_names_the_directory_it_supersedes(world: World) -> None:
    await world.run()
    service = world.service(CountingParser(parser_version="2099.01.01-docx-99"))

    plan = await service.plan(CASELIST)
    service.dry_run(plan)

    assert (plan.version, plan.new_version, plan.superseded) == (
        "2099.01.01-docx-99",
        True,
        DOCX_PARSER_VERSION,
    )
    assert not (world.store.root / CASELIST / "2099.01.01-docx-99").exists()


@pytest.mark.anyio
async def test_a_parser_version_bump_supersedes_the_newest_generation_of_the_parser_before(
    world: World,
) -> None:
    await world.run()
    await world.run(reparse=True)

    plan = await world.service(CountingParser(parser_version="2099.01.01-docx-99")).plan(CASELIST)

    assert (plan.new_version, plan.superseded) == (True, version_directory_name(DOCX_PARSER_VERSION, 2))


@pytest.mark.anyio
async def test_a_first_parse_starts_a_new_directory_and_supersedes_nothing(world: World) -> None:
    plan = await world.service().plan(CASELIST)

    assert (plan.version, plan.new_version, plan.superseded) == (DOCX_PARSER_VERSION, True, None)


@pytest.mark.anyio
async def test_a_run_into_the_current_directory_is_not_new(world: World) -> None:
    await world.run()

    plan = await world.service().plan(CASELIST)

    assert (plan.version, plan.new_version, plan.superseded) == (DOCX_PARSER_VERSION, False, None)


@pytest.mark.anyio
async def test_a_directory_written_by_a_newer_build_is_never_what_a_new_directory_supersedes(
    world: World,
) -> None:
    """An older build starting its own directory supersedes the newest directory older than it."""
    await world.run()
    await world.run(CountingParser(parser_version="2099.01.01-docx-99"))

    plan = await world.service(CountingParser(parser_version="2050.01.01-docx-50")).plan(CASELIST)

    assert (plan.version, plan.new_version, plan.superseded) == (
        "2050.01.01-docx-50",
        True,
        DOCX_PARSER_VERSION,
    )


@pytest.mark.anyio
async def test_a_source_missing_from_this_machine_is_recorded_and_tried_again(world: World) -> None:
    blob = world.local.blob_path_for
    assert blob is not None
    sha = digest_of("cardmirror")
    path = blob(f"sha256/{sha[0:2]}/{sha[2:4]}/{sha}")
    held = path.read_bytes()
    path.unlink()

    first = await world.run()
    assert first.failed == {"NOT_A_ZIP": 1, "SOURCE_MISSING": 1}

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(held)
    parser = CountingParser()
    second = await world.run(parser)
    assert parser.parsed == [sha]
    assert second.parsed == 1


@pytest.mark.anyio
async def test_a_blob_that_no_longer_matches_its_name_is_never_parsed(world: World) -> None:
    blob = world.local.blob_path_for
    assert blob is not None
    sha = digest_of("verbatim")
    path = blob(f"sha256/{sha[0:2]}/{sha[2:4]}/{sha}")
    path.chmod(0o644)
    path.write_bytes(b"changed on disk")

    report = await world.run()

    assert report.failed == {"NOT_A_ZIP": 1, "SOURCE_INTEGRITY": 1}


# ------------------------------------------------------------------------------------------------
# ac2: every record
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_every_record_the_run_writes_carries_the_six_fields(world: World) -> None:
    await world.run()
    files = sorted((world.store.root / CASELIST).rglob("*.jsonl"))
    assert {path.name for path in files} >= set(AGGREGATE_NAMES)
    kinds: set[str] = set()
    for path in files:
        for line in path.read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            kinds.add(record["record"])
            assert all(record[name] for name in SIX_FIELDS), path.name
            assert record["caselist"] == CASELIST
            assert record["parser_version"] == DOCX_PARSER_VERSION
    assert kinds == {"source", "document", "occurrence"}


# ------------------------------------------------------------------------------------------------
# ac3: failures
# ------------------------------------------------------------------------------------------------


# ------------------------------------------------------------------------------------------------
# A change of fingerprint version (`v1-e31-t08`)
# ------------------------------------------------------------------------------------------------

FINGERPRINTS_BEFORE_T08: Final = "card-fingerprint-v1"

#: A 33-word card and its copy with one word misspelled (`short_cards.jsonl`, `s1-original` and
#: `s1-typo`). `card-fingerprint-v1` put them in two clusters, which is the first row of
#: `v1-e31-t06`'s short-card table; from `card-fingerprint-v2` they are one.
SENSORS: Final = (
    "Coastal councils that installed tidal sensors in 2024 reported flood warnings arriving forty "
    "minutes earlier on average, and the earlier warnings let crews close storm gates before the "
    "surge reached the harbour road."
)
SENSORS_TYPO: Final = SENSORS.replace("forty", "fourty")


class RewritingParser(CountingParser):
    """The real parser, with chosen sources' one card given a body the test wrote."""

    def __init__(self, bodies: dict[str, str]) -> None:
        super().__init__()
        self._bodies = bodies

    def parse(
        self,
        content: bytes,
        source: SourceDocument,
        *,
        source_path: str,
        snapshot: SnapshotDate | None = None,
        camp: str | None = None,
    ) -> ParsedDocument | ParseFailure:
        result = super().parse(content, source, source_path=source_path, snapshot=snapshot, camp=camp)
        if not isinstance(result, ParsedDocument) or source.sha256 not in self._bodies:
            return result
        (card,) = result.cards
        rewritten = card.model_copy(
            update={
                "evidence_text": self._bodies[source.sha256],
                "formatting_spans": (),
                "font_size_spans": (),
            }
        )
        return result.model_copy(update={"cards": (rewritten,)})


class PlacedAsCardFingerprintV1Did(CardPlacer):
    """What `card-fingerprint-v1` did with this test's cards, written out: each its own cluster.

    The two full cards differ by one word in 33, under v1's containment threshold, and the wiki
    file's abbreviated cards match neither. The real placer keeps the cards (`v1-e31-t10`), and only
    its placing is v1's.
    """

    def __init__(self) -> None:
        super().__init__(NearDuplicateThresholds(), None)

    def placements(self) -> list[ClusterPlacement]:
        self._places = {fingerprint: BodyPlace(fingerprint, fingerprint, 1) for fingerprint in self._words}
        return [
            ClusterPlacement(
                fingerprint,
                fingerprint,
                ClusterMembership.UNLINKED if position in self._anchors else ClusterMembership.NEAR_DUPLICATE,
            )
            for position, fingerprint in enumerate(self._fingerprints)
        ]


def names_a_fingerprint_or_a_cluster(value: object) -> bool:
    """Whether a record holds anything fingerprint-dependent, at any depth, besides its stamp."""
    if isinstance(value, dict):
        fields = cast("dict[str, object]", value)
        return any(
            (key != "fingerprint_version" and ("fingerprint" in key or "cluster" in key))
            or names_a_fingerprint_or_a_cluster(item)
            for key, item in fields.items()
        )
    if isinstance(value, list):
        return any(names_a_fingerprint_or_a_cluster(item) for item in cast("list[object]", value))
    return False


@pytest.mark.anyio
async def test_a_rebuild_after_the_fingerprint_version_changed_leaves_no_old_stamp_on_a_new_cluster_id(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The store as `card-fingerprint-v1` left it, then one run under today's rules.

    Nothing is parsed again, because the skip key has no fingerprint version in it. Every record
    that carries a cluster id is rewritten under the new version. The records that still say v1 are
    the per-source ones and the index rows copied from them, which hold nothing a fingerprint
    version decides.
    """
    verbatim, cardmirror = digest_of("verbatim"), digest_of("cardmirror")
    parser = RewritingParser({verbatim: SENSORS, cardmirror: SENSORS_TYPO})

    with monkeypatch.context() as as_it_was:
        as_it_was.setattr(caselist_parse_module, "FINGERPRINT_VERSION", FINGERPRINTS_BEFORE_T08)
        v1_service = CaselistParseService(
            local=world.local,
            store=world.store,
            parser=parser,
            runner=InProcessParseRunner(),
            suppression=world.suppression,
            card_placer=PlacedAsCardFingerprintV1Did,
            failure_rate_threshold=0.5,
            failure_rate_minimum_sources=1,
        )
        await v1_service.run(await v1_service.plan(CASELIST))
    as_v1_left_it = world.tree()
    old_rows = world.lines("occurrences.jsonl")
    assert {row["fingerprint_version"] for row in old_rows} == {FINGERPRINTS_BEFORE_T08}
    old_clusters = {row["source_sha256"]: row["cluster_id"] for row in old_rows}
    assert old_clusters[verbatim] != old_clusters[cardmirror]

    assert FINGERPRINT_VERSION != FINGERPRINTS_BEFORE_T08
    report = await world.run(parser)

    assert report.attempted == 0
    assert parser.parsed.count(verbatim) == 1
    new_rows = world.lines("occurrences.jsonl")
    new_clusters = {row["source_sha256"]: row["cluster_id"] for row in new_rows}
    assert new_clusters[verbatim] == new_clusters[cardmirror]
    assert {row["exact_fingerprint"] for row in new_rows} == {row["exact_fingerprint"] for row in old_rows}

    now = world.tree()
    # The placement state is not lines of records: it is stamped as a whole, and the v1 run's, stamped
    # v1, was not used (`v1-e31-t10`).
    stored = await world.store.read_placement_state(CASELIST, DOCX_PARSER_VERSION)
    assert stored is not None and stored.fingerprint_version == FINGERPRINT_VERSION
    carrying_a_cluster_id = still_stamped_v1 = 0
    for name, content in now.items():
        if name == PLACEMENT_STATE_NAME:
            continue
        for line in content.decode("utf-8").splitlines():
            record = json.loads(line)
            if "cluster_id" in record:
                carrying_a_cluster_id += 1
                assert record["fingerprint_version"] == FINGERPRINT_VERSION, name
            if record["fingerprint_version"] == FINGERPRINTS_BEFORE_T08:
                still_stamped_v1 += 1
                assert record["record"] in {"source", "document"}, name
                assert not names_a_fingerprint_or_a_cluster(record), name
    assert carrying_a_cluster_id == len(new_rows) == len(old_rows) > 0
    assert still_stamped_v1 > 0

    per_source = {name for name in now if name not in {*AGGREGATE_NAMES, PLACEMENT_STATE_NAME}}
    assert per_source
    assert {name: now[name] for name in per_source} == {name: as_v1_left_it[name] for name in per_source}
    assert now["occurrences.jsonl"] != as_v1_left_it["occurrences.jsonl"]


@pytest.mark.anyio
async def test_one_failing_source_is_recorded_with_its_reason_and_the_run_carries_on(world: World) -> None:
    report = await world.run()

    failures = world.lines("failures.jsonl")
    assert {(row["source_sha256"], row["outcome"], row["reason"]) for row in failures} == {
        (digest_of("broken"), "FAILED", "NOT_A_ZIP"),
        (digest_of("pdf"), "UNSUPPORTED", "UNSUPPORTED_FORMAT"),
        (digest_of("doc"), "UNSUPPORTED", "UNSUPPORTED_FORMAT"),
    }
    assert {row["source_format"] for row in failures if row["outcome"] == "UNSUPPORTED"} == {"PDF", "DOC"}
    assert report.parsed == EXPECTED["after_0908"]["parsed"]


class CardMirrorNativeParser(CountingParser):
    """The real parser, handed a CardMirror `.cmir` for the source the world files as `broken`.

    The shape the first corpus parse met (`v1-e31-t09`): CardMirror's native gzip-and-JSON file,
    uploaded under a `.docx` name. The manifest says DOCX; the bytes say otherwise.
    """

    CMIR: Final = gzip.compress(b'{"format":"cardmirror-native","doc":{"type":"doc"}}', mtime=0)

    def parse(
        self,
        content: bytes,
        source: SourceDocument,
        *,
        source_path: str,
        snapshot: SnapshotDate | None = None,
        camp: str | None = None,
    ) -> ParsedDocument | ParseFailure:
        if source.sha256 == digest_of("broken"):
            content = self.CMIR
        return super().parse(content, source, source_path=source_path, snapshot=snapshot, camp=camp)


@pytest.mark.anyio
async def test_a_cardmirror_native_file_counts_as_unsupported_under_its_own_format(world: World) -> None:
    """`v1-e31-t15`: unsupported rather than failed, and named for what it is rather than DOCX."""
    report = await world.run(CardMirrorNativeParser())

    assert report.unsupported == {"CMIR": 1, "DOC": 1, "PDF": 1}
    assert report.failed == {}
    rows = {row["source_sha256"]: row for row in world.lines("failures.jsonl")}
    assert (rows[digest_of("broken")]["outcome"], rows[digest_of("broken")]["source_format"]) == (
        "UNSUPPORTED",
        "CMIR",
    )
    assert (rows[digest_of("pdf")]["source_format"], rows[digest_of("doc")]["source_format"]) == (
        "PDF",
        "DOC",
    )


@pytest.mark.anyio
async def test_unsupported_formats_count_on_neither_side_of_the_failure_rate(world: World) -> None:
    """One failure over the four sources tried that are not a PDF or a `.doc`, not three over six."""
    service = world.service(threshold=0.2)
    report = await service.run(await service.plan(CASELIST))

    assert report.failure_rate == 0.25
    assert report.exceeds_threshold

    above = world.service(threshold=0.25)
    rerun = await above.run(await above.plan(CASELIST, reparse=True))
    assert rerun.failure_rate == 0.25
    assert not rerun.exceeds_threshold


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("minimum", "judged"),
    [
        (5, False),  # four tried, one short of the minimum
        (4, True),  # exactly the minimum
        (3, True),  # a small run over the minimum still fails on the rate
    ],
)
async def test_the_failure_rate_is_judged_from_the_minimum_number_of_sources_tried_and_not_below_it(
    world: World, minimum: int, judged: bool
) -> None:
    """`v1-e34-t17` ac6: four sources tried, one failed, 25% against a 20% threshold.

    Below the minimum the rate and the failure are reported exactly as above it; only the verdict
    is withheld.
    """
    service = world.service(threshold=0.2, minimum=minimum)

    report = await service.run(await service.plan(CASELIST))

    assert (report.attempted, report.tried) == (6, 4)
    assert report.failed == {"NOT_A_ZIP": 1}
    assert report.failure_rate == 0.25
    assert report.minimum_sources == minimum
    assert report.rate_is_judged is judged
    assert report.exceeds_threshold is judged


@pytest.mark.anyio
async def test_a_run_large_enough_to_be_judged_and_under_the_threshold_does_not_exceed_it(
    world: World,
) -> None:
    service = world.service(threshold=0.25, minimum=4)

    report = await service.run(await service.plan(CASELIST))

    assert report.rate_is_judged
    assert not report.exceeds_threshold


@pytest.mark.anyio
async def test_the_minimum_number_of_sources_is_a_required_argument_and_at_least_one(world: World) -> None:
    """No default here, so that the one default is the `parse.failure_rate_minimum_sources` setting."""
    parameter = inspect.signature(CaselistParseService).parameters["failure_rate_minimum_sources"]
    assert parameter.default is inspect.Parameter.empty
    with pytest.raises(ValueError, match="at least 1"):
        world.service(minimum=0)


@pytest.mark.anyio
async def test_a_parser_that_raises_on_one_source_fails_that_source_only(world: World) -> None:
    parser = MisbehavingDebateFileParser(DebateDocxParser(), raise_on={digest_of("wiki")})

    report = await world.run(parser)

    assert report.failed == {"NOT_A_ZIP": 1, "PARSER_ERROR": 1}
    assert report.parsed == 2
    rows = {row["source_sha256"]: row for row in world.lines("failures.jsonl")}
    assert rows[digest_of("wiki")]["detail"] == "RuntimeError"


@pytest.mark.anyio
async def test_the_failure_rate_is_zero_when_nothing_was_tried(world: World) -> None:
    await world.run()
    report = await world.run()
    assert report.failure_rate == 0.0
    assert not report.exceeds_threshold


def test_the_suppression_list_is_a_required_argument_with_no_default() -> None:
    parameter = inspect.signature(CaselistParseService).parameters["suppression"]
    assert parameter.default is inspect.Parameter.empty
    assert parameter.kind is inspect.Parameter.KEYWORD_ONLY


# ------------------------------------------------------------------------------------------------
# The pool
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_the_pool_writes_exactly_what_parsing_in_process_writes(world: World, tmp_path: Path) -> None:
    await world.run()
    pooled = World(data_dir=tmp_path / "pooled", zips_dir=tmp_path / "pooled-zips")
    await import_weeks(pooled.data_dir, pooled.zips_dir, through=THROUGH_0908)
    service = pooled.service(runner=ProcessPoolParseRunner(workers=2, timeout_seconds=60))

    report = await service.run(await service.plan(CASELIST))

    assert report.workers == 2
    assert pooled.tree() == world.tree()


@pytest.mark.anyio
async def test_a_parse_past_the_time_limit_is_stopped_and_the_run_carries_on(world: World) -> None:
    """The limit counts from the worker's ready message (`v1-e31-t38`), so how long the spawned
    interpreter took to start is in no outcome here; the next two tests slow that start on purpose."""
    parser = MisbehavingDebateFileParser(DebateDocxParser(), stall={digest_of("verbatim")}, stall_seconds=60)
    service = world.service(parser, runner=ProcessPoolParseRunner(workers=2, timeout_seconds=1.5))

    report = await service.run(await service.plan(CASELIST))

    assert report.failed == {"NOT_A_ZIP": 1, "TIMEOUT": 1}
    assert report.parsed == 2
    assert report.failure_rate == 0.5


class SlowToStartParser:
    """A parser that holds up the start of every worker it is sent to, then defers to `inner`.

    A spawned worker unpickles its parser before it can run anything, so waiting in `__setstate__`
    is a worker whose interpreter is slow to start: a busy runner, a cold task. The wait is the
    scenario under test (`v1-e31-t38`), not a pause that lets a test pass. It runs only in the
    worker; the parent pickles the parser and never unpickles it.
    """

    def __init__(self, inner: DebateFileParser, *, start_seconds: float) -> None:
        self._inner = inner
        self._start_seconds = start_seconds

    def __getstate__(self) -> dict[str, Any]:
        return {"_inner": self._inner, "_start_seconds": self._start_seconds}

    def __setstate__(self, state: dict[str, Any]) -> None:
        time.sleep(state["_start_seconds"])
        self._inner = state["_inner"]
        self._start_seconds = state["_start_seconds"]

    @property
    def parser_version(self) -> str:
        return self._inner.parser_version

    @property
    def profile_version(self) -> str:
        return self._inner.profile_version

    def parse(
        self,
        content: bytes,
        source: SourceDocument,
        *,
        source_path: str,
        snapshot: SnapshotDate | None = None,
        camp: str | None = None,
    ) -> ParsedDocument | ParseFailure:
        return self._inner.parse(content, source, source_path=source_path, snapshot=snapshot, camp=camp)


#: Longer than the 1.5 s limit below, so a limit counted from the spawn would time out every source.
START_PAST_THE_TIME_LIMIT_SECONDS: Final = 2.5


@pytest.mark.anyio
async def test_a_worker_slow_to_start_counts_none_of_its_start_against_the_time_limit(world: World) -> None:
    parser = SlowToStartParser(DebateDocxParser(), start_seconds=START_PAST_THE_TIME_LIMIT_SECONDS)
    service = world.service(parser, runner=ProcessPoolParseRunner(workers=2, timeout_seconds=1.5))

    report = await service.run(await service.plan(CASELIST))

    assert report.failed == EXPECTED["after_0908"]["failed"]
    assert report.parsed == EXPECTED["after_0908"]["parsed"]


@pytest.mark.anyio
async def test_a_parse_past_the_time_limit_after_a_slow_start_still_stops_as_a_timeout(world: World) -> None:
    stalling = MisbehavingDebateFileParser(
        DebateDocxParser(), stall={digest_of("verbatim")}, stall_seconds=60
    )
    parser = SlowToStartParser(stalling, start_seconds=START_PAST_THE_TIME_LIMIT_SECONDS)
    service = world.service(parser, runner=ProcessPoolParseRunner(workers=2, timeout_seconds=1.5))

    report = await service.run(await service.plan(CASELIST))

    assert report.failed == {"NOT_A_ZIP": 1, "TIMEOUT": 1}
    assert report.parsed == 2


@pytest.mark.anyio
async def test_a_worker_that_never_reports_ready_fails_its_source_on_its_start_not_the_time_limit(
    world: World,
) -> None:
    """Every worker's start hangs. Each source fails as WORKER_CRASHED and the run finishes.

    The runner reads time only from its clock, and this one moves a day at every read, past the
    start allowance and the time limit alike, so the run spends no real time waiting on either.
    A limit counted from the spawn would call every source a TIMEOUT instead.
    """
    a_day_per_read = functools.partial(next, itertools.count(0.0, 86_400.0))
    parser = SlowToStartParser(DebateDocxParser(), start_seconds=3_600)
    runner = ProcessPoolParseRunner(workers=2, timeout_seconds=1.5, clock=a_day_per_read)
    service = world.service(parser, runner=runner)

    report = await service.run(await service.plan(CASELIST))

    assert report.failed == {"WORKER_CRASHED": EXPECTED["after_0908"]["sources"]}
    assert report.parsed == 0


@pytest.mark.anyio
async def test_each_parse_on_a_reused_worker_gets_the_whole_time_limit(world: World) -> None:
    """One worker parses every source in turn; two of them take 1 s each against a 1.5 s limit.

    Together they run past the limit, so a limit not restarted for the second would stop it.
    """
    slow = {digest_of("verbatim"), digest_of("wiki")}
    parser = MisbehavingDebateFileParser(DebateDocxParser(), stall=slow, stall_seconds=1.0)
    service = world.service(parser, runner=ProcessPoolParseRunner(workers=1, timeout_seconds=1.5))

    report = await service.run(await service.plan(CASELIST))

    assert report.failed == EXPECTED["after_0908"]["failed"]
    assert report.parsed == EXPECTED["after_0908"]["parsed"]


@pytest.mark.anyio
async def test_a_worker_that_dies_fails_its_source_and_is_replaced(world: World) -> None:
    parser = MisbehavingDebateFileParser(DebateDocxParser(), crash={digest_of("wiki")})
    service = world.service(parser, runner=ProcessPoolParseRunner(workers=1, timeout_seconds=60))

    report = await service.run(await service.plan(CASELIST))

    assert report.failed == {"NOT_A_ZIP": 1, "WORKER_CRASHED": 1}
    assert report.parsed == 2


def test_a_pool_with_nothing_to_do_starts_no_worker() -> None:
    class Unpicklable:
        """A parser no worker could be started with; the pool never tries."""

        parser_version = "x"
        profile_version = "y"

        def __reduce__(self) -> Any:
            raise AssertionError("a worker was started")

        def parse(self, *args: object, **kwargs: object) -> ParseResult:  # pragma: no cover
            raise AssertionError

    jobs: Sequence[LoadableJob] = ()
    runner = ProcessPoolParseRunner(workers=4, timeout_seconds=1)
    results: Iterator[tuple[ParseJob, ParseResult]] = runner.run(Unpicklable(), jobs)  # pyright: ignore[reportArgumentType]
    assert list(results) == []


# ------------------------------------------------------------------------------------------------
# What is enumerated
# ------------------------------------------------------------------------------------------------

FULL_ARCHIVE_KEYS: Final = (
    full_archive_manifest_key(CASELIST, date(2026, 10, 6)),
    "manifests/testcl26/full/2026-09-15.jsonl",
    "manifests/testcl26/all/2026-09-15.jsonl",
    "manifests/testcl26/archive/2026-09-15.jsonl",
    "manifests/testcl26/2026-09-15-all.jsonl",
    "manifests/testcl26/2026-09-15.full.jsonl",
)


@pytest.mark.anyio
@pytest.mark.parametrize("key", FULL_ARCHIVE_KEYS)
async def test_the_full_archive_namespace_is_neither_parsed_nor_in_the_occurrence_table(
    world: World, key: str
) -> None:
    """`v1-e34-t04` files a complete archive beside the weekly series. Its copies are not disclosures.

    The first key is t04's own, from `full_archive_manifest_key`, dated as a refresh after the weeklies;
    the other five are the shapes planted before t04 merged, kept so that a rename of its namespace is
    still caught.

        The planted manifest names a file the weeklies hold (verbatim) and one they do not (direct),
        whose blob is on this machine, as it would be after a full-archive import.
    """
    blob = world.local.blob_path_for
    assert blob is not None
    sha = digest_of("direct")
    target = blob(f"sha256/{sha[0:2]}/{sha[2:4]}/{sha}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(BODIES["direct"])
    rows = [
        {
            "kind": "member",
            "classification": "NEW",
            "path": f"Westfield/XY/full-{body}.docx",
            "sha256": digest_of(body),
            "byte_size": len(BODIES[body]),
            "format": "DOCX",
        }
        for body in ("verbatim", "direct")
    ]
    manifest = world.data_dir / "objects" / key
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    parser = CountingParser()

    report = await world.run(parser)

    assert digest_of("direct") not in parser.parsed
    assert report.plan.in_scope == EXPECTED["after_0908"]["sources"]
    assert report.store is not None
    assert report.store.occurrences == EXPECTED["after_0908"]["occurrences"]
    assert {row["snapshot"] for row in world.lines("occurrences.jsonl")} == {"2026-09-01", "2026-09-08"}


@pytest.mark.anyio
async def test_a_camp_release_is_parsed_with_its_camp_and_no_disclosure(tmp_path: Path) -> None:
    """An OpenEv release manifest, in the shape the OpenEv importer writes, read the same way."""
    world = World(data_dir=tmp_path / "evidence", zips_dir=tmp_path / "zips")
    body = (
        Path(__file__).resolve().parents[4]
        / "tests/fixtures/debate_files/structural/cardmirror-camp-file.docx"
    ).read_bytes()
    sha = hashlib.sha256(body).hexdigest()
    blob = world.data_dir / "blobs" / "sha256" / sha[0:2] / sha[2:4] / sha
    blob.parent.mkdir(parents=True)
    blob.write_bytes(body)
    row = {
        "kind": "member",
        "classification": "NEW",
        "path": "Cascade Institute/Climate Adv CP - Cascade 2026.docx",
        "sha256": sha,
        "byte_size": len(body),
        "format": "DOCX",
        "camp": "Cascade Institute",
        "imported_on": "2026-09-14",
    }
    manifest = world.data_dir / "objects" / "manifests" / "openev" / "2026-policy.jsonl"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps(row) + "\n", encoding="utf-8")
    service = world.service()

    report = await service.run(await service.plan("openev"))

    assert report.parsed == 1
    assert report.cards == 2
    occurrences = [
        json.loads(line)
        for line in (world.store.root / "openev" / DOCX_PARSER_VERSION / "occurrences.jsonl")
        .read_text()
        .splitlines()
    ]
    assert [(row["snapshot"], row["disclosure"], row["camp"]) for row in occurrences] == [
        ("2026-policy", None, "Cascade Institute")
    ] * 2
    record = await world.store.read_document("openev", DOCX_PARSER_VERSION, sha)
    assert record is not None
    document = record.to_parsed_document("camp path")
    assert {
        (card.provenance.origin, card.provenance.camp, card.provenance.caselist) for card in document.cards
    } == {("OPENEV", "Cascade Institute", None)}


@pytest.mark.anyio
async def test_a_camp_refiled_in_its_manifest_reaches_the_occurrence_rows_at_the_next_run_unparsed(
    tmp_path: Path,
) -> None:
    """`v1-e30-t32`: a metadata re-import rewrites the manifest row's camp; the next run, with nothing to
    parse, rebuilds the occurrence rows with it. No parser or fingerprint version is bumped for it."""
    world = World(data_dir=tmp_path / "evidence", zips_dir=tmp_path / "zips")
    body = (
        Path(__file__).resolve().parents[4]
        / "tests/fixtures/debate_files/structural/cardmirror-camp-file.docx"
    ).read_bytes()
    sha = hashlib.sha256(body).hexdigest()
    blob = world.data_dir / "blobs" / "sha256" / sha[0:2] / sha[2:4] / sha
    blob.parent.mkdir(parents=True)
    blob.write_bytes(body)
    row = {
        "kind": "member",
        "classification": "NEW",
        "path": "Climate Adv CP - Ridgeline Classic 2026 AB.docx",
        "sha256": sha,
        "byte_size": len(body),
        "format": "DOCX",
        "camp": "Ridgeline",
        "imported_on": "2026-09-14",
    }
    manifest = world.data_dir / "objects" / "manifests" / "openev" / "2026-policy.jsonl"
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps(row) + "\n", encoding="utf-8")
    service = world.service()
    occurrences = world.store.root / "openev" / DOCX_PARSER_VERSION / "occurrences.jsonl"
    await service.run(await service.plan("openev"))
    assert {json.loads(line)["camp"] for line in occurrences.read_text().splitlines()} == {"Ridgeline"}

    manifest.write_text(json.dumps(row | {"camp": "Ridgeline Classic"}) + "\n", encoding="utf-8")
    parser = CountingParser()
    again = world.service(parser)
    report = await again.run(await again.plan("openev"))

    assert (len(report.plan.to_parse), parser.parsed) == (0, [])
    assert [json.loads(line)["camp"] for line in occurrences.read_text().splitlines()] == [
        "Ridgeline Classic"
    ] * 2


# ------------------------------------------------------------------------------------------------
# Failures listing
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_the_failure_listing_names_each_source_by_digest_and_its_manifest_path(world: World) -> None:
    service = world.service()
    assert not (await service.failures(CASELIST)).present
    await service.run(await service.plan(CASELIST))

    listing = await service.failures(CASELIST)

    assert listing.present
    paths = {body: path for week in WEEKS[:2] for path, body in week.members}
    assert {
        (row.sha256_prefix, row.path, row.reason, row.counts_toward_failure_rate) for row in listing.rows
    } == {
        (digest_of("broken")[:12], paths["broken"], "NOT_A_ZIP", True),
        (digest_of("pdf")[:12], paths["pdf"], "UNSUPPORTED_FORMAT", False),
        (digest_of("doc")[:12], paths["doc"], "UNSUPPORTED_FORMAT", False),
    }


# ------------------------------------------------------------------------------------------------
# Logs
# ------------------------------------------------------------------------------------------------


@pytest.mark.anyio
async def test_nothing_the_run_logs_names_a_school_a_team_a_path_or_a_card(
    world: World, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG, logger="debate_core")
    report = await world.run()
    await world.service().failures(CASELIST)

    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert "caselist parse testcl26" in logged
    for identifier in FICTIONAL_IDENTIFIERS:
        assert identifier not in logged
    record = await world.store.read_document(CASELIST, DOCX_PARSER_VERSION, digest_of("verbatim"))
    assert record is not None
    for card in record.to_parsed_document("x").cards:
        assert card.evidence_text[:40] not in logged
        assert card.tag is None or card.tag not in logged
    assert repr(report.plan).count("Maple") == 0


# ------------------------------------------------------------------------------------------------
# ac4: publishing (`-k publish`)
# ------------------------------------------------------------------------------------------------


@pytest.fixture
def bucket(evidence_bucket: str, s3_client: S3Client) -> S3EvidenceObjectStore:
    return S3EvidenceObjectStore(bucket=evidence_bucket, client=s3_client)


def publisher(world: World, bucket: Any) -> ParsedStorePublisher:
    local = FsEvidenceObjectStore(world.data_dir, subdirectory=Path("parsed"))
    return ParsedStorePublisher(
        local=local,
        local_path_for=local.path_for,
        remote=bucket,
        suppression=world.suppression,
        evidence=world.local,
    )


def put_requests(s3_client: S3Client) -> list[str]:
    """Every PutObject the client makes from here on, by key, counted at botocore's event hook."""
    made: list[str] = []

    def count(params: dict[str, Any], **_: object) -> None:
        made.append(str(params["Key"]))

    s3_client.meta.events.register("before-parameter-build.s3.PutObject", count)
    return made


@pytest.mark.anyio
async def test_publish_uploads_every_object_of_the_current_version_under_its_prefix(
    world: World, bucket: S3EvidenceObjectStore, s3_client: S3Client, evidence_bucket: str
) -> None:
    await world.run()
    puts = put_requests(s3_client)

    report = await publisher(world, bucket).publish(CASELIST, DOCX_PARSER_VERSION)

    local = {f"parsed/{CASELIST}/{DOCX_PARSER_VERSION}/{name}" for name in world.tree()}
    listed = {
        str(item.get("Key")) for item in s3_client.list_objects_v2(Bucket=evidence_bucket).get("Contents", [])
    }
    assert listed == local
    assert sorted(puts) == sorted(local)
    assert report.succeeded
    assert report.count(SourceResult.UPLOADED) == len(local)
    assert puts[-4:] == sorted(puts[-4:]) and {key.rsplit("/", 1)[1] for key in puts[-4:]} == {
        *AGGREGATE_NAMES,
        PLACEMENT_STATE_NAME,
    }
    for key in local:
        head = s3_client.head_object(Bucket=evidence_bucket, Key=key, ChecksumMode="ENABLED")
        assert head["Metadata"]["sha256"] == hashlib.sha256(world.tree()[key.split("/", 3)[3]]).hexdigest()


@pytest.mark.anyio
async def test_a_publish_rerun_uploads_nothing(
    world: World, bucket: S3EvidenceObjectStore, s3_client: S3Client
) -> None:
    await world.run()
    await publisher(world, bucket).publish(CASELIST, DOCX_PARSER_VERSION)
    await world.run()
    puts = put_requests(s3_client)

    report = await publisher(world, bucket).publish(CASELIST, DOCX_PARSER_VERSION)

    assert puts == []
    assert report.count(SourceResult.UPLOADED) == 0
    assert report.count(SourceResult.SKIPPED) == len(world.tree())


@pytest.mark.anyio
async def test_publish_after_a_new_snapshot_uploads_only_the_new_source_and_the_aggregates(
    world: World, bucket: S3EvidenceObjectStore, s3_client: S3Client
) -> None:
    await world.run()
    await publisher(world, bucket).publish(CASELIST, DOCX_PARSER_VERSION)
    await import_weeks(world.data_dir, world.zips_dir, through=THROUGH_0915, after=THROUGH_0908)
    await world.run()
    puts = put_requests(s3_client)

    await publisher(world, bucket).publish(CASELIST, DOCX_PARSER_VERSION)

    # The new source's file, the two aggregates it changes and the placement state, which now holds
    # it (`v1-e31-t10`). The failures file is unchanged, because the new source parsed, so its bytes
    # match the bucket's and it is skipped.
    sha = digest_of("direct")
    prefix = f"parsed/{CASELIST}/{DOCX_PARSER_VERSION}"
    assert sorted(puts) == sorted(
        [
            f"{prefix}/sha256/{sha[0:2]}/{sha[2:4]}/{sha}.jsonl",
            f"{prefix}/index.jsonl",
            f"{prefix}/occurrences.jsonl",
            f"{prefix}/{PLACEMENT_STATE_NAME}",
        ]
    )


@pytest.mark.anyio
async def test_publish_withholds_the_aggregates_when_a_source_file_disagrees_with_the_bucket(
    world: World, bucket: S3EvidenceObjectStore, s3_client: S3Client, evidence_bucket: str
) -> None:
    await world.run()
    sha = digest_of("verbatim")
    key = f"parsed/{CASELIST}/{DOCX_PARSER_VERSION}/sha256/{sha[0:2]}/{sha[2:4]}/{sha}.jsonl"
    staged = world.data_dir / "elsewhere.jsonl"
    staged.write_text("{}\n", encoding="utf-8")
    await bucket.put_file(key, staged)
    puts = put_requests(s3_client)

    report = await publisher(world, bucket).publish(CASELIST, DOCX_PARSER_VERSION)

    assert not report.succeeded
    assert report.failed_keys == (key,)
    assert not any(put.rsplit("/", 1)[1] in AGGREGATE_NAMES for put in puts)
    assert key not in puts


@pytest.mark.anyio
async def test_publish_never_uploads_a_suppressed_sources_file(
    world: World, bucket: S3EvidenceObjectStore, s3_client: S3Client
) -> None:
    await world.run()
    await world.suppress(digest_of("pdf"))
    await world.run()
    puts = put_requests(s3_client)

    report = await publisher(world, bucket).publish(CASELIST, DOCX_PARSER_VERSION)

    sha = digest_of("pdf")
    assert not any(sha in put for put in puts)
    assert report.count(SourceResult.SUPPRESSED) == 1


@pytest.mark.anyio
async def test_publish_names_nothing_but_digests_and_versions(
    world: World,
    bucket: S3EvidenceObjectStore,
    s3_client: S3Client,
    evidence_bucket: str,
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.DEBUG, logger="debate_core")
    await world.run()
    await publisher(world, bucket).publish(CASELIST, DOCX_PARSER_VERSION)

    listed = [
        str(item.get("Key")) for item in s3_client.list_objects_v2(Bucket=evidence_bucket).get("Contents", [])
    ]
    logged = "\n".join(record.getMessage() for record in caplog.records)
    for identifier in FICTIONAL_IDENTIFIERS:
        assert all(identifier not in key for key in listed)
        assert identifier not in logged
    for key in listed:
        metadata = s3_client.head_object(Bucket=evidence_bucket, Key=key)["Metadata"]
        assert set(metadata) == {"sha256"}
    assert all(SourceOutcome.PARSED.value not in key for key in listed)


@pytest.mark.anyio
async def test_publish_stops_at_the_first_object_when_the_profile_is_not_defined(
    world: World, bucket: S3EvidenceObjectStore, s3_client: S3Client, evidence_bucket: str
) -> None:
    """Raised as an expired session is, not recorded once per object (`v1-e29-t09` ac1)."""
    await world.run()
    missing = StoreProfileNotConfigured("debate-dev-evidence-typo", setting="storage.s3.aws_profile")

    def not_defined(_: str, count: int) -> None:
        raise missing

    scripted = ScriptedBucket(bucket, not_defined)

    with pytest.raises(StoreProfileNotConfigured) as raised:
        await publisher(world, scripted).publish(CASELIST, DOCX_PARSER_VERSION)

    assert raised.value is missing, "raised, where it used to be recorded once per object"
    assert s3_client.list_objects_v2(Bucket=evidence_bucket).get("Contents", []) == []


@pytest.mark.anyio
async def test_publish_names_an_os_error_by_its_class_and_errno_and_never_its_text(
    world: World, bucket: S3EvidenceObjectStore
) -> None:
    """`v1-e29-t09` ac7: an `OSError` quotes its path, which holds a home directory and a camp's title."""
    await world.run()
    probe = "/Users/zqxprobe-home/debate-data/inbox/Zqxprobe Lantern Camp Release.docx"

    def refused_by_the_os(_: str, count: int) -> None:
        raise PermissionError(13, "Permission denied", probe)

    report = await publisher(world, ScriptedBucket(bucket, refused_by_the_os)).publish(
        CASELIST, DOCX_PARSER_VERSION
    )

    failed = [outcome for outcome in report.objects if outcome.result is SourceResult.FAILED]
    assert failed, "every upload was refused"
    assert {(outcome.error_code, outcome.error_message) for outcome in failed} == {
        ("PERMISSION_ERROR", "PermissionError (errno 13)")
    }
    assert "zqxprobe" not in repr(report).lower()
