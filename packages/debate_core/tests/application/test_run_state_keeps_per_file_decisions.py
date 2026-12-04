"""A cloud run keeps its decision about each listed file with its state (`v1-e40-t41`).

A run's per-file decisions (download, already_imported, no_event_configured and the rest) were only
in its summary, which in bucket mode stays in the task's working copy and is printed to a log kept
90 days. They are now in the run's details, which go to the bucket beside the run's record and are
kept as long as it is: counts per decision, the archives by caselist, kind and date, and the OpenEv
files by their numeric ids. Never an archive's listed name, an OpenEv file's path, file name, title,
camp or inbox name, nor a note.

The summaries are built by hand, so every expected decision below is read off the summary a test
wrote (`docs/process/working-agreements.md` §6). The bucket is moto's.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

import pytest

from debate_core.application.caselist_sync import (
    ArchiveSelection,
    OpenEvSelection,
    RunSummary,
    SelectionDecision,
    StageOutcome,
    StageRecord,
    SyncStage,
)
from debate_core.application.ports.caselist_source import ArchiveKind, OpenEvFile, openev_inbox_name
from debate_core.application.ports.notifier import RecordingNotifier
from debate_core.application.sync_runs import (
    SYNC_RUN_DETAILS_KEY_PREFIX,
    BucketRunDetails,
    SyncRunMonitor,
    decisions_for_summary,
    details_for_summary,
    read_remote_runs,
    record_for_summary,
    sync_run_details_key,
    sync_run_key,
)
from debate_core.domain.caselist.values import Event
from debate_core.integrations.s3 import S3EvidenceObjectStore

if TYPE_CHECKING:  # pragma: no cover - imported for the type checker only
    from mypy_boto3_s3.client import S3Client

pytestmark = pytest.mark.anyio

STARTED: Final = datetime(2026, 11, 4, 6, 0, 0, tzinfo=UTC)
RUN_ID: Final = "20261104T060000Z"
LOGIN: Final = "aws sso login --profile debate-dev-evidence"

CAMP: Final = "Tamarack"
SCHOOL: Final = "Greenhill"
DEBATER: Final = "Okonkwo"
TEAM_CODE: Final = "GH AO"
"""Invented words planted in every listed name and path below, none of which may be saved."""

PLANTED: Final = (CAMP, SCHOOL, DEBATER, TEAM_CODE, "/openev/", ".docx", ".zip", "Solvency Advocate")


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def bucket(evidence_bucket: str, s3_client: S3Client) -> S3EvidenceObjectStore:
    return S3EvidenceObjectStore(bucket=evidence_bucket, client=s3_client)


def archive(
    caselist: str,
    kind: ArchiveKind,
    day: date | None,
    decision: SelectionDecision,
    *,
    name: str | None = None,
) -> ArchiveSelection:
    word = {ArchiveKind.WEEKLY: "weekly", ArchiveKind.FULL: "all"}.get(kind, "other")
    return ArchiveSelection(
        caselist=caselist,
        name=name or f"{caselist}-{word}-{day}.zip",
        kind=kind,
        archive_date=day,
        decision=decision,
    )


def camp_file(
    openev_id: int,
    decision: SelectionDecision,
    *,
    event: Event | None = None,
    revision_of: int | None = None,
    note: str | None = None,
    sha256: str | None = None,
) -> OpenEvSelection:
    """A listed camp file whose path, file name, title and camp all carry the planted words."""
    listed = OpenEvFile(
        openev_id=openev_id,
        path=f"/openev/2026/{CAMP}/{SCHOOL} {DEBATER} {TEAM_CODE} Solvency Advocate.docx",
        filename=f"{SCHOOL} {DEBATER} {TEAM_CODE} Solvency Advocate.docx",
        title=f"{SCHOOL} {DEBATER} Solvency Advocate",
        year=2026,
        camp=CAMP,
        tags=("policy",) if event is Event.POLICY else (),
    )
    return OpenEvSelection(
        openev_id=openev_id,
        inbox_name=openev_inbox_name(listed),
        year=2026,
        event=event,
        decision=decision,
        file=listed,
        note=note,
        revision_of=revision_of,
        download_sha256=sha256,
    )


def a_cloud_runs_listing() -> RunSummary:
    """Six archives over two caselists and five camp files, one of each kind of decision named below.

    One archive's listed name follows neither pattern and carries a school, a debater and a team
    code: it is counted under its caselist and never named.
    """
    return RunSummary(
        run_id=RUN_ID,
        started_at=STARTED,
        finished_at=STARTED + timedelta(minutes=12),
        dry_run=False,
        caselists=("hsld26", "hspolicy26"),
        stages=tuple(StageRecord(stage=stage, outcome=StageOutcome.COMPLETED) for stage in SyncStage),
        archives=(
            archive("hsld26", ArchiveKind.WEEKLY, date(2026, 9, 15), SelectionDecision.ALREADY_IMPORTED),
            archive("hsld26", ArchiveKind.WEEKLY, date(2026, 9, 8), SelectionDecision.ALREADY_IMPORTED),
            archive("hsld26", ArchiveKind.WEEKLY, date(2026, 9, 22), SelectionDecision.DOWNLOAD),
            archive(
                "hsld26", ArchiveKind.FULL, date(2026, 9, 1), SelectionDecision.FULL_ARCHIVE_ROTATION_OFF
            ),
            archive("hspolicy26", ArchiveKind.WEEKLY, date(2026, 9, 22), SelectionDecision.OVER_DAILY_BUDGET),
            archive(
                "hspolicy26",
                ArchiveKind.UNRECOGNISED,
                None,
                SelectionDecision.UNRECOGNISED_NAME,
                name=f"{SCHOOL}/{DEBATER} {TEAM_CODE} Aff.zip",
            ),
        ),
        openev=(
            camp_file(10411, SelectionDecision.NO_EVENT_CONFIGURED),
            camp_file(10007, SelectionDecision.NO_EVENT_CONFIGURED),
            camp_file(10388, SelectionDecision.NO_EVENT_CONFIGURED),
            camp_file(
                10512, SelectionDecision.DOWNLOAD, event=Event.POLICY, revision_of=10480, sha256="ab" * 32
            ),
            camp_file(
                10200,
                SelectionDecision.SAME_PATH_AS_A_REMOVED_FILE,
                event=Event.POLICY,
                note="a new id at the upstream path of a camp file that was removed; the removal covers it",
            ),
        ),
        archives_downloaded=1,
        openev_downloaded=1,
    )


THE_DECISIONS: Final = {
    "archive_counts": {
        "already_imported": 2,
        "download": 1,
        "full_archive_rotation_off": 1,
        "over_daily_budget": 1,
        "unrecognised_name": 1,
    },
    "openev_counts": {"download": 1, "no_event_configured": 3, "same_path_as_a_removed_file": 1},
    "archives": [
        {
            "caselist": "hsld26",
            "kind": "FULL",
            "decision": "full_archive_rotation_off",
            "dates": ["2026-09-01"],
        },
        {
            "caselist": "hsld26",
            "kind": "WEEKLY",
            "decision": "already_imported",
            "dates": ["2026-09-08", "2026-09-15"],
        },
        {"caselist": "hsld26", "kind": "WEEKLY", "decision": "download", "dates": ["2026-09-22"]},
        {
            "caselist": "hspolicy26",
            "kind": "UNRECOGNISED",
            "decision": "unrecognised_name",
            "dates": [],
            "undated": 1,
        },
        {
            "caselist": "hspolicy26",
            "kind": "WEEKLY",
            "decision": "over_daily_budget",
            "dates": ["2026-09-22"],
        },
    ],
    "openev": [
        {"year": 2026, "event": None, "decision": "no_event_configured", "openev_ids": [10007, 10388, 10411]},
        {
            "year": 2026,
            "event": "POLICY",
            "decision": "download",
            "openev_ids": [10512],
            "revisions": [[10512, 10480]],
        },
        {"year": 2026, "event": "POLICY", "decision": "same_path_as_a_removed_file", "openev_ids": [10200]},
    ],
}
"""What the run above decided, written out by hand from the summary: sorted by caselist, kind and
decision, and by year, event and decision; dates and ids ascending."""


def monitor(tmp_path: Path, bucket: S3EvidenceObjectStore) -> SyncRunMonitor:
    return SyncRunMonitor(
        state_dir=tmp_path / "data",
        environment="dev",
        notifier=RecordingNotifier(),
        remote=bucket,
        aws_login_command=LOGIN,
        clock=lambda: STARTED,
    )


async def returning(value: RunSummary) -> RunSummary:
    return value


async def a_cloud_run(tmp_path: Path, bucket: S3EvidenceObjectStore, summary: RunSummary) -> SyncRunMonitor:
    watching = monitor(tmp_path, bucket)
    await watching.watch(
        lambda: returning(summary),
        caselists=summary.caselists,
        mode="run",
        bucket_run=lambda: BucketRunDetails(bundle="saved"),
    )
    return watching


def details_object(s3_client: S3Client, evidence_bucket: str, run_id: str = RUN_ID) -> dict[str, Any]:
    key = sync_run_details_key(sync_run_key(run_id, STARTED))
    return json.loads(s3_client.get_object(Bucket=evidence_bucket, Key=key)["Body"].read())


# ------------------------------------------------------------------------------------------------
# A cloud run saves its decisions, and they are read back
# ------------------------------------------------------------------------------------------------


async def test_a_cloud_run_saves_its_per_file_decisions_with_its_details_in_the_bucket(
    tmp_path: Path, bucket: S3EvidenceObjectStore, s3_client: S3Client, evidence_bucket: str
) -> None:
    watching = await a_cloud_run(tmp_path, bucket, a_cloud_runs_listing())

    assert details_object(s3_client, evidence_bucket)["decisions"] == THE_DECISIONS
    local = watching.details.read()[RUN_ID]
    assert local.decisions is not None
    assert local.decisions.model_dump(mode="json") == THE_DECISIONS, (
        "the state file the run saves holds them too"
    )


async def test_caselist_runs_remote_reads_the_decisions_back_from_the_bucket(
    tmp_path: Path, bucket: S3EvidenceObjectStore
) -> None:
    await a_cloud_run(tmp_path, bucket, a_cloud_runs_listing())

    [run] = await read_remote_runs(bucket, last=5, scratch_dir=tmp_path / "scratch")

    assert run.record.run_id == RUN_ID
    assert run.details is not None and run.details.decisions is not None
    assert run.details.decisions.model_dump(mode="json") == THE_DECISIONS


async def test_a_cloud_run_that_listed_nothing_records_that_it_decided_nothing(
    tmp_path: Path, bucket: S3EvidenceObjectStore, s3_client: S3Client, evidence_bucket: str
) -> None:
    """Recorded and empty, which is not the same as not recorded."""
    nothing = RunSummary(
        run_id=RUN_ID,
        started_at=STARTED,
        finished_at=STARTED + timedelta(seconds=3),
        dry_run=False,
        caselists=("hsld26",),
        stages=tuple(StageRecord(stage=stage, outcome=StageOutcome.COMPLETED) for stage in SyncStage),
    )
    await a_cloud_run(tmp_path, bucket, nothing)

    assert details_object(s3_client, evidence_bucket)["decisions"] == {
        "archive_counts": {},
        "openev_counts": {},
        "archives": [],
        "openev": [],
    }


async def test_a_local_mode_run_writes_its_details_as_before(
    tmp_path: Path, bucket: S3EvidenceObjectStore, s3_client: S3Client, evidence_bucket: str
) -> None:
    """Outside bucket mode the summary file stays on the machine that ran it, with every decision:
    the details are byte for byte what they were, with no `decisions` key."""
    summary = a_cloud_runs_listing()
    await monitor(tmp_path, bucket).watch(lambda: returning(summary), caselists=summary.caselists, mode="run")

    assert "decisions" not in details_object(s3_client, evidence_bucket)


# ------------------------------------------------------------------------------------------------
# A run saved before this build
# ------------------------------------------------------------------------------------------------

DETAILS_BEFORE_DECISIONS: Final = {
    "schema_version": 1,
    "run_id": "20261028T060000Z",
    "stages": [],
    "failure_codes": [],
    "hint": None,
    "parse": None,
    "parsed_stores_owed": [],
    "search_index": None,
    "held_by_request": {},
    "manifests_published": 0,
    "stage_times": [],
    "data_volume": None,
    "bucket_run": {
        "held_by": None,
        "held_until": None,
        "took_over": None,
        "lock_lost": False,
        "restore": None,
        "bundle": "saved",
    },
}
"""A cloud run's details as the image before this task writes them: every key its `SyncRunDetails`
dumps, written out by hand, and no `decisions`."""


async def test_a_run_saved_before_decisions_were_kept_reads_cleanly_with_none_recorded(
    tmp_path: Path, bucket: S3EvidenceObjectStore, s3_client: S3Client, evidence_bucket: str
) -> None:
    earlier = STARTED - timedelta(days=7)
    older = RunSummary(
        run_id="20261028T060000Z",
        started_at=earlier,
        finished_at=earlier + timedelta(minutes=9),
        dry_run=False,
        caselists=("hsld26",),
        stages=tuple(StageRecord(stage=stage, outcome=StageOutcome.COMPLETED) for stage in SyncStage),
    )
    record = record_for_summary(older, environment="dev", mode="run", previous=())
    key = sync_run_key(older.run_id, earlier)
    s3_client.put_object(Bucket=evidence_bucket, Key=key, Body=record.model_dump_json().encode())
    s3_client.put_object(
        Bucket=evidence_bucket,
        Key=sync_run_details_key(key),
        Body=json.dumps(DETAILS_BEFORE_DECISIONS).encode(),
    )
    await a_cloud_run(tmp_path, bucket, a_cloud_runs_listing())

    newest, oldest = await read_remote_runs(bucket, last=5, scratch_dir=tmp_path / "scratch")

    assert (newest.record.run_id, oldest.record.run_id) == (RUN_ID, "20261028T060000Z")
    assert newest.details is not None and newest.details.decisions is not None
    assert oldest.details is not None, "the older details are read, not skipped"
    assert oldest.details.decisions is None, "and say no decisions were recorded"
    assert oldest.details.bucket_run == BucketRunDetails(bundle="saved")


# ------------------------------------------------------------------------------------------------
# Nothing saved is a path or a name
# ------------------------------------------------------------------------------------------------

_CLOSED_WORD: Final = re.compile(r"^[a-z_]+$|^[A-Z]+$")
"""A decision (`no_event_configured`), a kind (`WEEKLY`) or an event (`POLICY`)."""
_CASELIST_SLUG: Final = re.compile(r"^[a-z]+[0-9]{2}$")
_ISO_DATE: Final = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")


def strings_in(value: object) -> Iterator[str]:
    """Every string in a JSON value, keys included."""
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for key, item in value.items():  # pyright: ignore[reportUnknownVariableType]
            yield str(key)  # pyright: ignore[reportUnknownArgumentType]
            yield from strings_in(item)
    elif isinstance(value, list):
        for item in value:  # pyright: ignore[reportUnknownVariableType]
            yield from strings_in(item)


def everything_under(s3_client: S3Client, evidence_bucket: str, prefix: str) -> str:
    listed = s3_client.list_objects_v2(Bucket=evidence_bucket, Prefix=prefix).get("Contents", [])
    return "".join(
        s3_client.get_object(Bucket=evidence_bucket, Key=str(one.get("Key")))["Body"].read().decode()
        for one in listed
    )


async def test_nothing_saved_with_the_decisions_is_path_shaped_or_name_shaped(
    tmp_path: Path, bucket: S3EvidenceObjectStore, s3_client: S3Client, evidence_bucket: str
) -> None:
    """Every string under `decisions` is a closed word, a caselist slug or a date; and no planted
    word, path or extension is anywhere in what the run saved: its details object, its record and
    the details line in its state file."""
    watching = await a_cloud_run(tmp_path, bucket, a_cloud_runs_listing())

    saved = details_object(s3_client, evidence_bucket)["decisions"]
    shapes = [
        one
        for one in strings_in(saved)
        if not (_CLOSED_WORD.match(one) or _CASELIST_SLUG.match(one) or _ISO_DATE.match(one))
    ]
    assert shapes == [], f"{len(shapes)} saved string(s) of another shape"
    assert not any(("/" in one or "\\" in one or " " in one or "." in one) for one in strings_in(saved))

    written = everything_under(s3_client, evidence_bucket, "reports/") + watching.details.path.read_text(
        "utf-8"
    )
    assert SYNC_RUN_DETAILS_KEY_PREFIX in "".join(
        str(one.get("Key")) for one in s3_client.list_objects_v2(Bucket=evidence_bucket).get("Contents", [])
    ), "the premise: the details are in the bucket"
    assert [word for word in PLANTED if word in written] == []


def test_the_listing_the_run_was_given_carries_every_planted_word() -> None:
    """The premise of the check above: what the source listed names every planted word, so a run
    that saved a listed name, path, title or camp would fail it."""
    summary = a_cloud_runs_listing()
    listed = json.dumps([one.file.model_dump(mode="json") for one in summary.openev if one.file is not None])
    listed += json.dumps([one.name for one in summary.archives])
    assert [word for word in PLANTED if word not in listed] == []


# ------------------------------------------------------------------------------------------------
# What it costs
# ------------------------------------------------------------------------------------------------


def a_full_seasons_listing() -> RunSummary:
    """Three caselists of 40 weeklies and a complete archive each, and 498 camp files at
    `no_event_configured` with five-digit ids: the season's listing at its fullest."""
    archives = [
        archive(
            slug,
            ArchiveKind.WEEKLY,
            date(2026, 7, 7) + timedelta(weeks=week),
            SelectionDecision.DOWNLOAD if week == 39 else SelectionDecision.ALREADY_IMPORTED,
        )
        for slug in ("hsld26", "hspolicy26", "hspf26")
        for week in range(40)
    ] + [
        archive(slug, ArchiveKind.FULL, date(2026, 9, 1), SelectionDecision.FULL_ARCHIVE_NOT_DUE)
        for slug in ("hsld26", "hspolicy26", "hspf26")
    ]
    return RunSummary(
        run_id=RUN_ID,
        started_at=STARTED,
        finished_at=STARTED + timedelta(minutes=20),
        dry_run=False,
        caselists=("hsld26", "hspf26", "hspolicy26"),
        stages=tuple(StageRecord(stage=stage, outcome=StageOutcome.COMPLETED) for stage in SyncStage),
        archives=tuple(archives),
        openev=tuple(camp_file(10000 + 3 * n, SelectionDecision.NO_EVENT_CONFIGURED) for n in range(498)),
    )


def test_a_full_seasons_decisions_add_a_few_kilobytes_to_the_runs_details() -> None:
    """Measured at 5,520 bytes on the state file's line (`v1-e40-t41`'s report): one group of ids, not
    one object a file, which would be some 60 KB."""
    summary = a_full_seasons_listing()
    without = details_for_summary(summary)
    with_them = without.model_copy(update={"decisions": decisions_for_summary(summary)})

    added = len(with_them.model_dump_json().encode()) - len(without.model_dump_json().encode())

    assert sum(with_them.decisions.openev_counts.values()) == 498  # pyright: ignore[reportOptionalMemberAccess]
    assert 5_000 < added < 6_000
