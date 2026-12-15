"""`store sync` never moves `reports/sync/`, either way, on either side (`v1-e40-t27`).

`reports/sync/` holds the weekly run's lock (`reports/sync/run-lock.json`), its state files
(`reports/sync/state/`) and the landscape's state (`reports/sync/landscape/`). Before this task the
sync planned them like any other report, so a pull copied the lock and the state files into
`<data_dir>/objects/reports/sync/`, and a later push sent those copies back over the cloud run's: the
lock blind, and the state files blind too. Now every key under `reports/sync/` is planned `skipped`,
of kind `run_lock_and_state`, as `manifests/_run-state/` is:

* a pull brings nothing under `reports/sync/` down, and a push sends nothing up;
* a key there at the destination only is skipped too, never `would_delete`;
* a push after a pull, and a push of the copies an older build's pull left, leave the bucket's lock
  and state files exactly as they were: the same bytes, entity tags and versions;
* its neighbours `reports/sync-runs/`, `reports/sync-run-details/` and every other report move as
  before, so the rule is the prefix with its slash;
* every key the code writes the run's lock and state at is one of them.

The bucket is moto's, versioned like the real ones: nothing reaches AWS. The skip kind is compared as a
string so that this module collects before it exists.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import TYPE_CHECKING, Final

import pytest

from debate_core.application.caselist.backfile_import import BACKFILE_LEDGER_KEY
from debate_core.application.caselist.landscape_state import (
    CACHE_NAME,
    SEEDED_MARKER_KEY,
    landscape_state_key,
)
from debate_core.application.caselist.run_lock import RUN_LOCK_KEY
from debate_core.application.caselist.run_state import STATE_FILES, state_key
from debate_core.application.evidence_sync import (
    EvidenceSyncService,
    SyncDirection,
    SyncJournal,
    SyncKeyspace,
    SyncPlan,
    SyncReport,
)
from debate_core.application.sync_runs import SYNC_RUN_DETAILS_KEY_PREFIX, SYNC_RUN_KEY_PREFIX
from debate_core.integrations.local import BLOB_DIRECTORY, FsEvidenceObjectStore
from debate_core.integrations.s3 import SHA256_METADATA_NAME, S3EvidenceObjectStore
from debate_core.testing.fakes.clock_and_ids import FixedClock
from debate_core.testing.fakes.suppression import empty_suppression_list

if TYPE_CHECKING:  # pragma: no cover - import for the type checker only
    from mypy_boto3_s3.client import S3Client

pytestmark = pytest.mark.anyio

RUN_LOCK_AND_STATE: Final = "run_lock_and_state"
"""`SkipKind.RUN_LOCK_AND_STATE`'s value."""

SKIPPED_AS_RUN_STATE: Final = ("skipped", RUN_LOCK_AND_STATE)

BLOB_PREFIX: Final = "raw/caselist/testcl26"
LANDSCAPE_CACHE: Final = landscape_state_key("testcl26", CACHE_NAME)
RUN_STATE_KEYS: Final = (RUN_LOCK_KEY, *(state_key(name) for name in STATE_FILES), LANDSCAPE_CACHE)
"""The lock, every state file and one landscape file: what a cloud run keeps under `reports/sync/`."""

MANIFEST: Final = "manifests/testcl26/2026-09-15.jsonl"
LANDSCAPE_REPORT: Final = "reports/testcl26/2026-09-15/landscape.json"
RUN_RECORD: Final = f"{SYNC_RUN_KEY_PREFIX}2026/20261021T110005Z.json"
RUN_DETAILS: Final = f"{SYNC_RUN_DETAILS_KEY_PREFIX}2026/20261021T110005Z.json"
NEIGHBOURS: Final = (MANIFEST, LANDSCAPE_REPORT, RUN_RECORD, RUN_DETAILS)
"""Named objects beside `reports/sync/`, two of them spelled `reports/sync-…`: these still move."""


def bucket_body(key: str, generation: int) -> bytes:
    return f'{{"key": "{key}", "written by": "the cloud run", "generation": {generation}}}\n'.encode()


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    return tmp_path / "evidence"


@pytest.fixture
def versioned(s3_client: S3Client, evidence_bucket: str) -> str:
    """The bucket versioned, as dev's and prod's are, so that a write nothing should make shows up."""
    s3_client.put_bucket_versioning(Bucket=evidence_bucket, VersioningConfiguration={"Status": "Enabled"})
    return evidence_bucket


@pytest.fixture
def service(data_dir: Path, versioned: str, s3_client: S3Client) -> EvidenceSyncService:
    """Both keyspaces as the composition root builds them: `<data_dir>/objects/` and `<data_dir>/blobs/`."""
    objects = FsEvidenceObjectStore(data_dir)
    blobs = FsEvidenceObjectStore(data_dir, subdirectory=BLOB_DIRECTORY.parent)
    remote = S3EvidenceObjectStore(bucket=versioned, client=s3_client)
    return EvidenceSyncService(
        suppression=empty_suppression_list(),
        keyspaces=(
            SyncKeyspace(name="objects", local=objects, remote=remote, local_path_for=objects.path_for),
            SyncKeyspace(
                name="blobs",
                local=blobs,
                remote=remote,
                remote_prefix=BLOB_PREFIX,
                content_addressed=True,
                local_path_for=blobs.path_for,
            ),
        ),
        journal=SyncJournal.open(data_dir, environment="dev", remote=versioned),
        remote_name=versioned,
        clock=FixedClock(),
    )


def write_local(data_dir: Path, key: str, body: bytes) -> None:
    path = data_dir / "objects" / key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(body)


def put_remote(client: S3Client, bucket: str, key: str, body: bytes) -> None:
    client.put_object(
        Bucket=bucket, Key=key, Body=body, Metadata={SHA256_METADATA_NAME: hashlib.sha256(body).hexdigest()}
    )


def the_cloud_run_writes(client: S3Client, bucket: str, generation: int) -> None:
    """The lock and the state as a cloud run leaves them, at its `generation`th run."""
    for key in RUN_STATE_KEYS:
        put_remote(client, bucket, key, bucket_body(key, generation))


def bucket_under(client: S3Client, bucket: str, prefix: str) -> dict[str, tuple[bytes, str, int]]:
    """Each current object under `prefix`: its bytes, its entity tag and how many versions it has."""
    found: dict[str, tuple[bytes, str, int]] = {}
    listing = client.list_objects_v2(Bucket=bucket, Prefix=prefix)
    for stored in listing.get("Contents", []):
        key = str(stored.get("Key"))
        versions = client.list_object_versions(Bucket=bucket, Prefix=key).get("Versions", [])
        found[key] = (
            client.get_object(Bucket=bucket, Key=key)["Body"].read(),
            str(stored.get("ETag")),
            sum(1 for version in versions if version.get("Key") == key),
        )
    return found


def local_under(data_dir: Path, prefix: str) -> dict[str, bytes]:
    root = data_dir / "objects"
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted((root / prefix).rglob("*"))
        if path.is_file()
    }


async def sync(service: EvidenceSyncService, direction: SyncDirection, prefix: str = "") -> SyncReport:
    return await service.execute(await service.plan(prefix=prefix, direction=direction))


def decisions(plan: SyncPlan) -> dict[str, tuple[str, str | None]]:
    return {planned.remote_key: (planned.action.value, planned.skip_kind) for planned in plan.objects}


def moved(report: SyncReport) -> list[str]:
    return sorted(outcome.key for outcome in report.transferred)


# ------------------------------------------------------------------------------------------------
# A pull and a push plan nothing under reports/sync/, on either side
# ------------------------------------------------------------------------------------------------


async def test_a_pull_brings_nothing_under_reports_sync_down_and_its_neighbours_as_before(
    service: EvidenceSyncService, data_dir: Path, s3_client: S3Client, versioned: str
) -> None:
    the_cloud_run_writes(s3_client, versioned, generation=1)
    for key in NEIGHBOURS:
        put_remote(s3_client, versioned, key, b'{"a neighbour": true}\n')

    report = await sync(service, SyncDirection.PULL)

    assert decisions(report.plan) == {
        **dict.fromkeys(RUN_STATE_KEYS, SKIPPED_AS_RUN_STATE),
        **dict.fromkeys(NEIGHBOURS, ("new", None)),
    }
    assert moved(report) == sorted(NEIGHBOURS)
    assert not (data_dir / "objects" / "reports" / "sync").exists()


async def test_a_push_sends_nothing_under_reports_sync_up_and_its_neighbours_as_before(
    service: EvidenceSyncService, data_dir: Path, s3_client: S3Client, versioned: str
) -> None:
    for key in (*RUN_STATE_KEYS, *NEIGHBOURS):
        write_local(data_dir, key, b'{"on this machine": true}\n')

    report = await sync(service, SyncDirection.PUSH)

    assert decisions(report.plan) == {
        **dict.fromkeys(RUN_STATE_KEYS, SKIPPED_AS_RUN_STATE),
        **dict.fromkeys(NEIGHBOURS, ("new", None)),
    }
    assert moved(report) == sorted(NEIGHBOURS)
    assert bucket_under(s3_client, versioned, "reports/sync/") == {}


@pytest.mark.parametrize("direction", list(SyncDirection))
async def test_a_key_under_reports_sync_at_the_destination_only_is_skipped_not_would_delete(
    service: EvidenceSyncService,
    data_dir: Path,
    s3_client: S3Client,
    versioned: str,
    direction: SyncDirection,
) -> None:
    """Written by hand from the scene: the lock only in the bucket, a state file only on this machine,
    and a report beside them only at the destination, which stays `would_delete`."""
    destination_only = "reports/testcl26/2026-09-08/landscape.json"
    put_remote(s3_client, versioned, RUN_LOCK_KEY, bucket_body(RUN_LOCK_KEY, 1))
    write_local(data_dir, state_key(STATE_FILES[0]), b"an old copy\n")
    if direction is SyncDirection.PUSH:
        put_remote(s3_client, versioned, destination_only, b"{}")
    else:
        write_local(data_dir, destination_only, b"{}")

    report = await sync(service, direction)

    assert decisions(report.plan) == {
        RUN_LOCK_KEY: SKIPPED_AS_RUN_STATE,
        state_key(STATE_FILES[0]): SKIPPED_AS_RUN_STATE,
        destination_only: ("would_delete", None),
    }
    assert report.outcomes == ()


# ------------------------------------------------------------------------------------------------
# A push after a pull leaves the bucket's lock and state as they were (the PM's ruling)
# ------------------------------------------------------------------------------------------------


async def test_a_push_after_a_pull_leaves_the_buckets_lock_and_state_files_exactly_as_they_were(
    service: EvidenceSyncService, data_dir: Path, s3_client: S3Client, versioned: str
) -> None:
    """The scene the task was filed for: this machine pulls, the cloud run runs again, this machine
    pushes. Before `v1-e40-t27` the pull copied generation 1 and the push sent it over generation 2."""
    the_cloud_run_writes(s3_client, versioned, generation=1)
    put_remote(s3_client, versioned, MANIFEST, b'{"week": 1}\n')
    await sync(service, SyncDirection.PULL)
    the_cloud_run_writes(s3_client, versioned, generation=2)
    write_local(data_dir, LANDSCAPE_REPORT, b'{"landscape": 1}\n')
    before = bucket_under(s3_client, versioned, "reports/sync/")

    report = await sync(service, SyncDirection.PUSH)

    assert bucket_under(s3_client, versioned, "reports/sync/") == before
    assert {key: body for key, (body, _, _) in before.items()} == {
        key: bucket_body(key, 2) for key in RUN_STATE_KEYS
    }
    assert {versions for _, _, versions in before.values()} == {2}
    assert (moved(report), report.succeeded) == ([LANDSCAPE_REPORT], True)


async def test_a_push_of_the_copies_an_older_builds_pull_left_leaves_the_bucket_as_it_was(
    service: EvidenceSyncService, data_dir: Path, s3_client: S3Client, versioned: str
) -> None:
    """The copies a pull from before this task left in `objects/reports/sync/`: older bytes, every one."""
    for key in RUN_STATE_KEYS:
        write_local(data_dir, key, bucket_body(key, 1))
    the_cloud_run_writes(s3_client, versioned, generation=2)
    before = bucket_under(s3_client, versioned, "reports/sync/")

    report = await sync(service, SyncDirection.PUSH)

    assert decisions(report.plan) == dict.fromkeys(RUN_STATE_KEYS, SKIPPED_AS_RUN_STATE)
    assert (report.outcomes, report.succeeded) == ((), True)
    assert bucket_under(s3_client, versioned, "reports/sync/") == before
    assert local_under(data_dir, "reports/sync") == {key: bucket_body(key, 1) for key in RUN_STATE_KEYS}


# ------------------------------------------------------------------------------------------------
# The prefix, with its slash
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("direction", list(SyncDirection))
@pytest.mark.parametrize("prefix", ["reports/sync/", "reports/sync/state/", "reports/sync", "reports/", ""])
async def test_no_filter_moves_anything_under_reports_sync_and_every_neighbour_still_moves(
    service: EvidenceSyncService,
    data_dir: Path,
    s3_client: S3Client,
    versioned: str,
    direction: SyncDirection,
    prefix: str,
) -> None:
    """`reports/sync` without its slash selects `reports/sync-runs/` and `reports/sync-run-details/`
    too: those move, and only what is under `reports/sync/` stays."""
    the_cloud_run_writes(s3_client, versioned, generation=2)
    for key in RUN_STATE_KEYS:
        write_local(data_dir, key, bucket_body(key, 1))
    source_neighbours = [key for key in NEIGHBOURS if key.startswith(prefix)]
    for key in source_neighbours:
        if direction is SyncDirection.PUSH:
            write_local(data_dir, key, b'{"a neighbour": true}\n')
        else:
            put_remote(s3_client, versioned, key, b'{"a neighbour": true}\n')
    before = (bucket_under(s3_client, versioned, "reports/sync/"), local_under(data_dir, "reports/sync"))

    report = await sync(service, direction, prefix=prefix)

    assert moved(report) == sorted(source_neighbours)
    assert [
        planned.remote_key
        for planned in report.plan.objects
        if planned.remote_key.startswith("reports/sync/")
    ] == [planned.remote_key for planned in report.plan.objects if planned.skip_kind == RUN_LOCK_AND_STATE]
    assert (
        bucket_under(s3_client, versioned, "reports/sync/"),
        local_under(data_dir, "reports/sync"),
    ) == before


# ------------------------------------------------------------------------------------------------
# What the dry run counts
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("direction", list(SyncDirection))
async def test_the_skipped_breakdown_counts_reports_sync_as_its_own_kind(
    service: EvidenceSyncService,
    data_dir: Path,
    s3_client: S3Client,
    versioned: str,
    direction: SyncDirection,
) -> None:
    the_cloud_run_writes(s3_client, versioned, generation=2)
    for key in RUN_STATE_KEYS[:3]:
        write_local(data_dir, key, bucket_body(key, 1))

    plan = await service.plan(direction=direction)

    assert [(reason.kind, reason.count, reason.key_prefixes) for reason in plan.skipped_reasons] == [
        (RUN_LOCK_AND_STATE, len(RUN_STATE_KEYS), ("reports/sync",))
    ]
    assert plan.counts == {
        "new": 0,
        "changed": 0,
        "skipped": len(RUN_STATE_KEYS),
        "would_delete": 0,
        "mismatched": 0,
    }


# ------------------------------------------------------------------------------------------------
# Every key the run keeps its lock and state at is one the sync leaves alone
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "key",
    [
        RUN_LOCK_KEY,
        *(state_key(name) for name in STATE_FILES),
        BACKFILE_LEDGER_KEY,
        SEEDED_MARKER_KEY,
        LANDSCAPE_CACHE,
    ],
)
@pytest.mark.parametrize("direction", list(SyncDirection))
async def test_every_key_of_the_runs_lock_and_state_is_skipped_either_way(
    service: EvidenceSyncService,
    data_dir: Path,
    s3_client: S3Client,
    versioned: str,
    direction: SyncDirection,
    key: str,
) -> None:
    """From the code's own constants, so that a new state file put under `reports/sync/` is covered, and
    one put anywhere else fails here before a push can overwrite it."""
    write_local(data_dir, key, b"this machine's copy\n")
    put_remote(s3_client, versioned, key, b"the bucket's, a different size\n")

    report = await sync(service, direction)

    assert (decisions(report.plan), report.outcomes) == ({key: SKIPPED_AS_RUN_STATE}, ())
