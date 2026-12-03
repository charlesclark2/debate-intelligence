"""Where the landscape stage sits in a weekly run, and what the run records of it (`v1-e40-t19`).

The run is the real :class:`~debate_core.application.caselist_sync.CaselistSyncService` over a fake
OpenCaselist source, as `test_caselist_sync_index_stage.py` drives it; the parse stage and the landscape
stage are stubs that answer what a test tells them. What the stage decides per caselist is
`caselist/test_landscape_stage.py`'s. Under test here: which caselists the run hands it and why it skips
the rest, that the run-state bundle is saved before it begins, that its failure is never the run's, and
what the summary, the details and the notifications make of each answer (the PM's ruling of 2026-11-25).

The archives are the invented ones of `tests/fixtures/caselist/`.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from collections.abc import Sequence
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Final

from tests.fixtures.caselist.build_synthetic_archives import (
    SNAPSHOTS,
    SYNTHETIC_CASELIST,
    build_snapshot_zips,
)

from debate_core.application.caselist.evidence_listing import LocalEvidence
from debate_core.application.caselist.import_service import CaselistImportService
from debate_core.application.caselist.openev_import_service import OpenEvImportService
from debate_core.application.caselist_sync import (
    CaselistParseStage,
    CaselistSyncService,
    LandscapeCaselistOutcome,
    LandscapeCaselistReport,
    LandscapeStage,
    LandscapeStageResult,
    ParsedCaselist,
    PublishedParsedStore,
    RunSummary,
    StageOutcome,
    SyncStage,
)
from debate_core.application.landscape_run import UnknownCaselist
from debate_core.application.ports.caselist_source import (
    ArchiveKind,
    ArchiveListing,
    CaselistInfo,
    DownloadedFile,
    OpenEvFile,
)
from debate_core.application.sync_runs import (
    LANDSCAPE_HELD_FIX,
    LANDSCAPE_HELD_TITLE,
    details_for_summary,
    notifications_for,
    record_for_summary,
)
from debate_core.domain.caselist import Event
from debate_core.integrations.local import FsEvidenceObjectStore, FsSnapshotStore, SqliteDatabase
from debate_core.integrations.local.archive_reader import read_archive
from debate_core.integrations.local.sqlite_caselist_repository import SqliteCaselistRepository
from debate_core.testing.fakes.suppression import empty_suppression_list

RUN_CLOCK: Final = datetime(2026, 9, 2, 6, 0, tzinfo=UTC)
_LIMITS: Final = {"max_archive_bytes": 64 * 1024 * 1024, "max_unpacked_bytes": 64 * 1024 * 1024}


class FakeSource:
    """OpenCaselist listing the weeklies a test names, and no camp file."""

    def __init__(self, archives: Sequence[tuple[ArchiveListing, Path]] = ()) -> None:
        self.archives = list(archives)

    async def list_caselists(self, *, archived: bool | None = None) -> list[CaselistInfo]:
        return [CaselistInfo(slug=SYNTHETIC_CASELIST)]

    async def get_caselist(self, caselist: str) -> CaselistInfo:
        return CaselistInfo(slug=caselist)

    async def list_archives(self, caselist: str) -> list[ArchiveListing]:
        return [listing for listing, _ in self.archives if listing.caselist == caselist]

    async def list_openev(self, *, year: int | None = None) -> list[OpenEvFile]:
        return []

    async def download_archive(self, archive: ArchiveListing, inbox: Path) -> DownloadedFile:
        body = next(path for listing, path in self.archives if listing.name == archive.name).read_bytes()
        destination = inbox / archive.name
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(body)
        return DownloadedFile(
            path=destination,
            sha256=hashlib.sha256(body).hexdigest(),
            byte_size=len(body),
            source_name=archive.name,
            already_present=False,
        )

    async def download_openev(self, file: OpenEvFile, inbox: Path) -> DownloadedFile:  # pragma: no cover
        raise AssertionError("no camp file is listed")


def weekly(archives: dict[date, Path], snapshot: date) -> tuple[ArchiveListing, Path]:
    name = f"{SYNTHETIC_CASELIST}-weekly-{snapshot.isoformat()}.zip"
    listing = ArchiveListing(
        caselist=SYNTHETIC_CASELIST,
        name=name,
        kind=ArchiveKind.WEEKLY,
        archive_date=snapshot,
        url=f"https://files.example.invalid/{name}",
    )
    return listing, archives[snapshot]


def local_evidence(data_dir: Path) -> LocalEvidence:
    objects = FsEvidenceObjectStore(data_dir)
    blobs = FsEvidenceObjectStore(data_dir, subdirectory=Path("blobs"))
    return LocalEvidence(
        objects=objects, blobs=blobs, object_path_for=objects.path_for, blob_path_for=blobs.path_for
    )


STALE: Final = "has not shipped"
DIGEST: Final = "e1c2367c363ef95718cddb8aa5f59a138013b410386fcb91552102cc95f60ca5"


class ParseStage:
    """A parse stage that parses each caselist to the end, or over the failure-rate threshold."""

    def __init__(self, *, over_the_threshold: bool = False) -> None:
        self.over_the_threshold = over_the_threshold

    async def parse_new_sources(self, caselist: str, *, progress: object = None) -> ParsedCaselist:
        return ParsedCaselist(
            version="2026.11.03-docx-9",
            attempted=4,
            failed=4 if self.over_the_threshold else 0,
            tried=4,
            cards=9,
            failure_rate_exceeded=self.over_the_threshold,
        )

    async def publish(self, caselist: str, version: str) -> PublishedParsedStore:  # pragma: no cover
        raise AssertionError("no publisher is wired")


class RecordingLandscape:
    """The landscape stage: records what it is handed and answers each caselist with `outcome`."""

    def __init__(
        self,
        outcome: LandscapeCaselistOutcome = LandscapeCaselistOutcome.PUBLISHED,
        *,
        raises: Exception | None = None,
        order: list[str] | None = None,
    ) -> None:
        self.outcome = outcome
        self.raises = raises
        self.order = order
        self.calls: list[tuple[str, ...]] = []

    async def regenerate(self, *, caselists: Sequence[str]) -> LandscapeStageResult:
        self.calls.append(tuple(caselists))
        if self.order is not None:
            self.order.append("landscape")
        if self.raises is not None:
            raise self.raises
        reports = tuple(self._report(one) for one in caselists)
        published = sum(1 for one in reports if one.outcome is LandscapeCaselistOutcome.PUBLISHED)
        return LandscapeStageResult(reports_written=published, caselists=reports)

    def _report(self, caselist: str) -> LandscapeCaselistReport:
        held = self.outcome is LandscapeCaselistOutcome.HELD
        failed = self.outcome is LandscapeCaselistOutcome.FAILED
        return LandscapeCaselistReport(
            caselist=caselist,
            outcome=self.outcome,
            reason=f"{caselist} 2026-09-08: {self.outcome.value} (taxonomy 1.5.1, overrides {DIGEST[:12]})",
            snapshot=date(2026, 9, 8),
            topic_id="policy-2026-27-nhi",
            taxonomy_version="1.5.1",
            overrides_digest=DIGEST,
            cards=9,
            lookups=8,
            hits=5,
            misses=3,
            cache_entries_restored=20,
            cache_entries_saved=23,
            unaccepted_hits=2 if held else 0,
            files_uploaded=0 if held or failed else 8,
            failure=UnknownCaselist("no weekly manifest of it") if failed else None,
            fetch_seconds=12.3456,
            text_caches_seconds=None if failed else 601.004,
            placement_seconds=None if failed else 88.5,
            publish_seconds=None if failed else 4.0,
            total_seconds=706.2549,
        )


def run(
    tmp_path: Path,
    *,
    landscape: LandscapeStage | None,
    no_landscape: str | None = None,
    imported: bool = True,
    parse: CaselistParseStage | None = None,
    after_publish: list[str] | None = None,
    dry_run: bool = False,
) -> RunSummary:
    data_dir = tmp_path / "evidence"
    database = SqliteDatabase.open(data_dir)
    repository = SqliteCaselistRepository(database)
    blobs = FsSnapshotStore(data_dir)
    archives = build_snapshot_zips(tmp_path / "published")
    source = FakeSource([weekly(archives, SNAPSHOTS[0].snapshot)] if imported else [])

    async def bundle_saved() -> None:
        assert after_publish is not None
        after_publish.append("bundle")

    service = CaselistSyncService(
        source=source,
        archive_importer=CaselistImportService(
            suppression=empty_suppression_list(), caselists=repository, blobs=blobs
        ),
        openev_importer=OpenEvImportService(
            suppression=empty_suppression_list(), caselists=repository, blobs=blobs
        ),
        local=local_evidence(data_dir),
        read_archive=lambda path: read_archive(path, **_LIMITS),
        event_for_caselist=lambda slug: Event.LD if slug.startswith("testcl") else None,
        inbox=data_dir / "inbox",
        state_dir=data_dir,
        suppression=empty_suppression_list(),
        parse=parse,
        landscape=landscape,
        no_landscape=no_landscape,
        after_publish=bundle_saved if after_publish is not None else None,
        clock=lambda: RUN_CLOCK,
    )
    return asyncio.run(service.run([SYNTHETIC_CASELIST], dry_run=dry_run))


def landscape_record(summary: RunSummary):  # noqa: ANN201 - the StageRecord, or a failed assertion
    record = summary.stage(SyncStage.LANDSCAPE)
    assert record is not None
    return record


# ------------------------------------------------------------------------------------------------
# No stage wired in: the reason given, never the stale one
# ------------------------------------------------------------------------------------------------


def test_with_no_stage_the_run_gives_the_reason_it_was_handed(tmp_path: Path) -> None:
    summary = run(tmp_path, landscape=None, no_landscape="the landscape stage is turned off (a setting)")

    record = landscape_record(summary)
    assert (record.outcome, record.reason) == (
        StageOutcome.SKIPPED,
        "the landscape stage is turned off (a setting)",
    )


def test_no_run_gives_the_stale_reason_of_a_service_that_has_not_shipped(tmp_path: Path) -> None:
    summary = run(tmp_path, landscape=None)

    record = landscape_record(summary)
    assert (record.outcome, record.reason) == (
        StageOutcome.SKIPPED,
        "no landscape stage is wired into this run",
    )
    assert STALE not in json.dumps(summary.as_json())
    assert STALE not in run(tmp_path / "dry", landscape=None, dry_run=True).stage(SyncStage.LANDSCAPE).reason  # type: ignore[union-attr]


def test_a_dry_run_plans_the_stage_in_words_of_what_it_does(tmp_path: Path) -> None:
    stage = RecordingLandscape()

    record = landscape_record(run(tmp_path, landscape=stage, parse=ParseStage(), dry_run=True))

    assert record.outcome is StageOutcome.PLANNED
    assert "place what the landscape cache lacks with no model" in (record.reason or "")
    assert stage.calls == []


# ------------------------------------------------------------------------------------------------
# Which caselists it is handed
# ------------------------------------------------------------------------------------------------


def test_a_caselist_with_nothing_new_is_not_handed_to_the_stage(tmp_path: Path) -> None:
    stage = RecordingLandscape()

    summary = run(tmp_path, landscape=stage, parse=ParseStage(), imported=False)

    assert stage.calls == []
    record = landscape_record(summary)
    assert (record.outcome, record.reason) == (
        StageOutcome.SKIPPED,
        f"nothing new was imported for {SYNTHETIC_CASELIST}",
    )


def test_a_caselist_parsed_to_the_end_is_reported_and_the_run_records_how(tmp_path: Path) -> None:
    stage = RecordingLandscape()

    summary = run(tmp_path, landscape=stage, parse=ParseStage())

    assert stage.calls == [(SYNTHETIC_CASELIST,)]
    record = landscape_record(summary)
    assert record.outcome is StageOutcome.COMPLETED
    assert f"(taxonomy 1.5.1, overrides {DIGEST[:12]})" in (record.reason or ""), (
        "the run prints its versions"
    )
    assert summary.reports_written == 1
    details = details_for_summary(summary)
    assert details.landscape is not None
    (one,) = details.landscape.caselists
    assert (one.caselist, one.outcome, one.taxonomy_version, one.overrides_digest) == (
        SYNTHETIC_CASELIST,
        "published",
        "1.5.1",
        DIGEST,
    )
    assert (one.lookups, one.hits, one.misses, one.cache_entries_restored, one.cache_entries_saved) == (
        8,
        5,
        3,
        20,
        23,
    )
    assert details.model_dump(mode="json")["landscape"]["caselists"][0]["snapshot"] == "2026-09-08"


def test_the_details_keep_each_phases_seconds_to_the_hundredth(tmp_path: Path) -> None:
    """The PM's ruling of 2026-12-03: a cloud week's refill is read from its details, apart from the rest."""
    summary = run(tmp_path, landscape=RecordingLandscape(), parse=ParseStage())

    details = details_for_summary(summary)

    assert details.landscape is not None
    (one,) = details.landscape.caselists
    assert (
        one.fetch_seconds,
        one.text_caches_seconds,
        one.placement_seconds,
        one.publish_seconds,
        one.total_seconds,
    ) == (12.35, 601.0, 88.5, 4.0, 706.25)
    kept = json.loads(details.model_dump_json())["landscape"]["caselists"][0]
    assert kept["text_caches_seconds"] == 601.0, "kept as a number in the run's record"


def test_a_failed_caselist_keeps_the_seconds_it_spent_and_no_phase_it_never_reached(tmp_path: Path) -> None:
    summary = run(tmp_path, landscape=RecordingLandscape(LandscapeCaselistOutcome.FAILED), parse=ParseStage())

    details = details_for_summary(summary)

    assert details.landscape is not None
    (one,) = details.landscape.caselists
    assert (one.fetch_seconds, one.total_seconds) == (12.35, 706.25)
    assert (one.text_caches_seconds, one.placement_seconds, one.publish_seconds) == (None, None, None)


def test_a_caselist_whose_parse_did_not_finish_is_skipped_saying_so(tmp_path: Path) -> None:
    stage = RecordingLandscape()

    summary = run(tmp_path, landscape=stage, parse=ParseStage(over_the_threshold=True))

    assert stage.calls == []
    assert landscape_record(summary).reason == f"{SYNTHETIC_CASELIST}'s parse did not finish in this run"


def test_with_the_parse_stage_off_the_reason_says_so(tmp_path: Path) -> None:
    stage = RecordingLandscape()

    summary = run(tmp_path, landscape=stage, parse=None)

    assert stage.calls == []
    assert landscape_record(summary).reason == (
        f"{SYNTHETIC_CASELIST}: the parse stage is turned off, so this run parsed nothing to report"
    )


def test_a_run_with_no_stage_writes_its_details_without_a_landscape_key(tmp_path: Path) -> None:
    details = details_for_summary(run(tmp_path, landscape=None))

    assert "landscape" not in json.loads(details.model_dump_json())


# ------------------------------------------------------------------------------------------------
# The pull's state first; the stage's failure never the run's
# ------------------------------------------------------------------------------------------------


def test_the_run_state_bundle_is_saved_before_the_stage_begins(tmp_path: Path) -> None:
    order: list[str] = []

    run(tmp_path, landscape=RecordingLandscape(order=order), parse=ParseStage(), after_publish=order)

    assert order == ["bundle", "landscape"]


def test_a_caselists_failure_fails_the_stage_and_not_the_run(tmp_path: Path) -> None:
    summary = run(tmp_path, landscape=RecordingLandscape(LandscapeCaselistOutcome.FAILED), parse=ParseStage())

    record = landscape_record(summary)
    assert record.outcome is StageOutcome.FAILED
    assert record.error_codes == ("UNKNOWN_CASELIST",)
    assert summary.failure_codes == ()
    assert [str(one.stage) for one in summary.stages][-2:] == ["report", "retention"], "the run went on"
    details = details_for_summary(summary)
    assert details.landscape is not None
    assert details.landscape.caselists[0].error_codes == ("UNKNOWN_CASELIST",)
    record_of_the_run = record_for_summary(summary, environment="dev", mode="run")
    (sent,) = notifications_for(record_of_the_run, details, aws_login_command="", credentials_expired=False)
    assert sent.title == "caselist pull finished with a failed stage"
    assert sent.fix_command == LANDSCAPE_HELD_FIX


def test_a_stage_that_raises_fails_itself_and_the_run_goes_on(tmp_path: Path) -> None:
    summary = run(tmp_path, landscape=RecordingLandscape(raises=OSError(28, "no room")), parse=ParseStage())

    assert landscape_record(summary).outcome is StageOutcome.FAILED
    assert summary.failure_codes == ()
    assert [str(one.stage) for one in summary.stages][-2:] == ["report", "retention"]


# ------------------------------------------------------------------------------------------------
# A held publish: in the details and the alert, as counts
# ------------------------------------------------------------------------------------------------


def test_a_held_publish_is_in_the_details_and_the_alert_with_counts_and_the_runbook(tmp_path: Path) -> None:
    summary = run(tmp_path, landscape=RecordingLandscape(LandscapeCaselistOutcome.HELD), parse=ParseStage())

    assert landscape_record(summary).outcome is StageOutcome.COMPLETED
    details = details_for_summary(summary)
    assert details.landscape is not None
    assert [(one.outcome, one.unaccepted_hits) for one in details.landscape.caselists] == [("held", 2)]
    record = record_for_summary(summary, environment="dev", mode="run")
    sent = notifications_for(record, details, aws_login_command="", credentials_expired=False)
    (held,) = [one for one in sent if one.title == LANDSCAPE_HELD_TITLE]
    assert held.message == (
        f"Run {record.run_id} (dev): {SYNTHETIC_CASELIST}'s landscape report of 2026-09-08 found 2 scan "
        "hit(s) no acceptance covers, so it was written and not published."
    )
    assert held.fix_command == "follow docs/runbooks/landscape-report-from-the-cloud-run.md"


def test_a_published_week_sends_no_alert(tmp_path: Path) -> None:
    summary = run(tmp_path, landscape=RecordingLandscape(), parse=ParseStage())

    record = record_for_summary(summary, environment="dev", mode="run")
    assert (
        notifications_for(
            record, details_for_summary(summary), aws_login_command="", credentials_expired=False
        )
        == []
    )
