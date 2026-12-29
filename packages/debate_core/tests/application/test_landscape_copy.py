"""Dev's finished landscape report copied to prod, byte for byte (`v1-e32-t72`).

Two made-up buckets, held in memory, stand in for dev's and prod's. Dev's holds what a weekly run leaves
there for `synthetic26` (:mod:`debate_core.testing.landscape_run`): the manifests, the parsed store and
the report `LandscapeRunService` makes of them. Prod's holds the same manifests, as the hand publish of
the week's disclosures puts them there. Every school, team code and tournament is invented.
"""

from __future__ import annotations

import asyncio
import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Final

import pytest

from debate_core.application.caselist.evidence_listing import LocalEvidence
from debate_core.application.caselist.run_lock import BucketWriteGuard, RunLockHeld
from debate_core.application.caselist.suppression import (
    REMOVAL_LOG_KEY,
    SUPPRESSION_LIST_KEY,
    ObjectStoreAppendOnlyRecord,
    RecordedRemovalLog,
    RecordedSuppressionList,
)
from debate_core.application.errors import BlobIntegrityError, NotFound
from debate_core.application.landscape_copy import (
    SAVED_COPY_MAX_AGE,
    CopyAction,
    CopyStop,
    LandscapeCopyResult,
    LandscapeCopySave,
    LandscapeCopyStopped,
    LandscapeCopyUpload,
    saved_copy_directory,
)
from debate_core.application.landscape_run import LandscapeRunRequest, LandscapeRunService
from debate_core.application.landscape_scan import ScanAcceptance, ScanAcceptanceLog, ScanHit, hits_digest
from debate_core.application.ports.evidence_store import EvidenceObjectStore, ObjectInfo
from debate_core.application.ports.suppression import (
    ReasonCode,
    RemovalLogEntry,
    RemovalLogKind,
    RemovalOutcome,
    RemovalScopeEntry,
    SuppressionAction,
    SuppressionEntry,
    disclosure_digest,
)
from debate_core.application.settings import RunStateMode
from debate_core.domain.landscape_pages import PAGE_BUDGET
from debate_core.integrations.landscape.classification_store import LocalClassificationStore
from debate_core.integrations.landscape.yaml_taxonomy_repository import YamlTaxonomyRepository
from debate_core.integrations.local import BLOB_DIRECTORY, FsEvidenceObjectStore
from debate_core.integrations.local.parsed_store import LocalParsedStore
from debate_core.testing.fakes.suppression import empty_suppression_list
from debate_core.testing.landscape_run import (
    SOURCES,
    SYNTHETIC_RUN_CASELIST,
    SYNTHETIC_RUN_TODAY,
    SYNTHETIC_RUN_TOPIC,
    plant_synthetic_run,
)

CASELIST: Final = SYNTHETIC_RUN_CASELIST
WEEK: Final = date(2026, 9, 15)
PREFIX: Final = f"reports/landscape/{CASELIST}/2026-09-15/"
UPLOAD_ORDER: Final = (
    "positions.csv",
    "top_cards.csv",
    "impact_cards.csv",
    "trends.csv",
    "schools.csv",
    "school_rounds.csv",
    "schools.md",
    "report.md",
)
WRITTEN: Final = datetime(2026, 9, 16, 12, 0, tzinfo=UTC)
THURSDAY: Final = datetime(2026, 9, 17, 15, 0, tzinfo=UTC)
STILL_WEDNESDAY_IN_CHICAGO: Final = datetime(2026, 9, 17, 4, 59, tzinfo=UTC)
AFTER: Final = WRITTEN + timedelta(hours=3)
HIT_WORDS: Final = "Thistle Open"
"""A tournament of the caselist, planted in a tag the report quotes: the scan's hit."""
PLANTED_TAG: Final = f"At {HIT_WORDS}, new spending triggers a crowd-out"


@dataclass
class MadeUpBucket:
    """A bucket in memory: each object's bytes, the digest recorded for it and when it was written."""

    objects: dict[str, tuple[bytes, str | None, datetime]] = field(
        default_factory=lambda: dict[str, tuple[bytes, str | None, datetime]]()
    )
    calls: list[tuple[str, str]] = field(default_factory=lambda: list[tuple[str, str]]())
    before: Callable[[str, str], None] = lambda call, key: None

    def write(self, key: str, body: bytes, *, at: datetime = WRITTEN) -> None:
        self.objects[key] = (body, hashlib.sha256(body).hexdigest(), at)

    async def list_objects(self, prefix: str) -> tuple[ObjectInfo, ...]:
        return tuple(
            ObjectInfo(key=key, size=len(body), last_modified=at)
            for key, (body, _, at) in sorted(self.objects.items())
            if key.startswith(prefix)
        )

    async def head(self, key: str) -> ObjectInfo:
        if key not in self.objects:
            raise NotFound("evidence object", key)
        body, recorded, _ = self.objects[key]
        return ObjectInfo(key=key, size=len(body), sha256=recorded)

    async def put_file(self, key: str, source: Path) -> ObjectInfo:
        self.before("put", key)
        self.calls.append(("put", key))
        self.write(key, source.read_bytes(), at=THURSDAY)
        return await self.head(key)

    async def get_file(self, key: str, destination: Path) -> ObjectInfo:
        self.before("get", key)
        self.calls.append(("get", key))
        recorded = await self.head(key)
        body = self.objects[key][0]
        landed = hashlib.sha256(body).hexdigest()
        if recorded.sha256 not in (None, landed):
            raise BlobIntegrityError(key, landed)
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(body)
        return ObjectInfo(key=key, size=len(body), sha256=landed)

    def files(self) -> dict[str, bytes]:
        return {
            key.removeprefix(PREFIX): body
            for key, (body, _, _) in self.objects.items()
            if key.startswith(PREFIX)
        }

    def puts(self) -> list[str]:
        return [key.removeprefix(PREFIX) for call, key in self.calls if call == "put"]


class HeldAtCheck(BucketWriteGuard):
    """Dev's guard, finding the run's lock held at the check numbered `at`."""

    def __init__(self, at: int) -> None:
        super().__init__(mode=RunStateMode.LOCAL, lock=None)
        self._until = at

    def refuse_what_holding_would_refuse(self) -> None:
        self._until -= 1
        if self._until == 0:
            raise RunLockHeld(holder=None, lease_expires_at=None)


class Copying:
    """Both steps over the two buckets, with a clock the test sets."""

    def __init__(self, root: Path, *, tag: str | None = None) -> None:
        world = plant_synthetic_run(root, planted_tags={("neg-two", 0): tag} if tag else None)
        taxonomy = world.config_dir / "taxonomies" / f"{SYNTHETIC_RUN_TOPIC}.yaml"
        described = taxonomy.read_text(encoding="utf-8").replace(
            "kind: da,", "kind: da, description: New spending costs more than it saves,"
        )
        taxonomy.write_text(described, encoding="utf-8")
        self.world = world
        self.now = THURSDAY
        self.copies_dir = root / "beside"
        self.copies_dir.mkdir()
        self.guard = BucketWriteGuard(mode=RunStateMode.LOCAL, lock=None)
        self.page_budget = PAGE_BUDGET
        self.dev, self.prod = MadeUpBucket(), MadeUpBucket()
        for path in sorted((world.data_dir / "objects" / "manifests").rglob("*.jsonl")):
            key = path.relative_to(world.data_dir / "objects").as_posix()
            self.dev.write(key, path.read_bytes())
            self.prod.write(key, path.read_bytes())
        entries: dict[str, list[str]] = {}
        for path in sorted((world.data_dir / "parsed").rglob("*.jsonl")):
            key = path.relative_to(world.data_dir).as_posix()
            self.dev.write(key, path.read_bytes())
            if "/sha256/" in key:
                index = f"{key.split('/sha256/')[0]}/index.jsonl"
                entries.setdefault(index, []).append(path.read_text(encoding="utf-8").splitlines()[0])
        for index, lines in entries.items():
            self.dev.write(index, "".join(f"{line}\n" for line in lines).encode())

    def report(self) -> tuple[ScanHit, ...]:
        """Make the week's report as the weekly run does and put it in dev's bucket; its scan hits."""
        data_dir = self.world.data_dir
        objects = FsEvidenceObjectStore(data_dir)
        blobs = FsEvidenceObjectStore(data_dir, subdirectory=BLOB_DIRECTORY.parent)
        service = LandscapeRunService(
            taxonomies=YamlTaxonomyRepository.load(self.world.config_dir),
            config_dir=self.world.config_dir,
            parsed_store=LocalParsedStore(data_dir),
            local=LocalEvidence(
                objects=objects,
                blobs=blobs,
                object_path_for=objects.path_for,
                blob_path_for=blobs.path_for,
            ),
            suppression=empty_suppression_list(),
            classifications=LocalClassificationStore(data_dir),
            objects=objects,
            run_log=None,
            reports_dir=data_dir / "reports" / "landscape",
            acceptances=ScanAcceptanceLog(data_dir / "landscape" / "scan-acceptances"),
            today=lambda: SYNTHETIC_RUN_TODAY,
        )
        made = asyncio.run(service.run(LandscapeRunRequest(caselist=CASELIST)))
        for name in UPLOAD_ORDER:
            self.dev.write(f"{PREFIX}{name}", (made.directory / name).read_bytes())
        return made.scan.hits

    def save(self, *, execute: bool = True) -> LandscapeCopyResult:
        bucket: EvidenceObjectStore = self.dev
        return LandscapeCopySave(
            bucket=bucket,
            guard=self.guard,
            suppression=RecordedSuppressionList(ObjectStoreAppendOnlyRecord(bucket, SUPPRESSION_LIST_KEY)),
            removals=RecordedRemovalLog(ObjectStoreAppendOnlyRecord(bucket, REMOVAL_LOG_KEY)),
            taxonomies=YamlTaxonomyRepository.load(self.world.config_dir),
            parsed_store=LocalParsedStore,
            copies_dir=self.copies_dir,
            clock=lambda: self.now,
            page_budget=self.page_budget,
        ).run(CASELIST, WEEK, execute=execute)

    def upload(self, *, execute: bool = True, confirmed: bool = True) -> LandscapeCopyResult:
        bucket: EvidenceObjectStore = self.prod
        return LandscapeCopyUpload(
            bucket=bucket,
            guard=BucketWriteGuard(mode=RunStateMode.LOCAL, lock=None),
            suppression=RecordedSuppressionList(ObjectStoreAppendOnlyRecord(bucket, SUPPRESSION_LIST_KEY)),
            removals=RecordedRemovalLog(ObjectStoreAppendOnlyRecord(bucket, REMOVAL_LOG_KEY)),
            copies_dir=self.copies_dir,
            clock=lambda: self.now,
            page_budget=self.page_budget,
        ).run(CASELIST, WEEK, execute=execute, confirmed=confirmed)

    @property
    def copy(self) -> Path:
        return saved_copy_directory(self.copies_dir, CASELIST, WEEK)

    def left_beside(self) -> list[str]:
        """Whatever a step left beside the data directory, by name."""
        return sorted(path.name for path in self.copies_dir.iterdir())


@pytest.fixture
def copying(tmp_path: Path) -> Copying:
    copying = Copying(tmp_path)
    assert copying.report() == ()
    return copying


def a_removal(
    bucket: MadeUpBucket, *, at: datetime, whole: bool = True, request: str = "RM-2026-01"
) -> SuppressionEntry:
    """A removal's first record in `bucket`: a suppression, as one killed part-way leaves alone."""
    planted = SOURCES[0]
    entry = SuppressionEntry(
        action=SuppressionAction.SUPPRESS,
        sha256=hashlib.sha256(planted.name.encode()).hexdigest(),
        disclosure=None if whole else disclosure_digest(CASELIST, planted.path),
        recorded_at=at,
        reason=ReasonCode.REQUESTED_BY_TEAM,
        request_id=request,
    )
    earlier = bucket.objects[SUPPRESSION_LIST_KEY][0] if SUPPRESSION_LIST_KEY in bucket.objects else b""
    bucket.write(SUPPRESSION_LIST_KEY, earlier + f"{entry.to_line()}\n".encode())
    return entry


# ------------------------------------------------------------------------------------------------
# The copy (ac1)
# ------------------------------------------------------------------------------------------------


def test_both_steps_end_with_the_eight_files_in_prod_and_a_second_run_uploads_nothing(
    copying: Copying,
) -> None:
    saved = copying.save()
    assert {name: (copying.copy / name).read_bytes() for name in UPLOAD_ORDER} == copying.dev.files()
    assert copying.copy.stat().st_mode & 0o077 == 0, "the school views name schools: this account's alone"
    assert saved.report_written_at == WRITTEN

    sent = copying.upload()

    assert copying.prod.files() == copying.dev.files()
    assert [(call, key) for call, key in copying.prod.calls if key.startswith(PREFIX)] == [
        (call, f"{PREFIX}{name}") for name in UPLOAD_ORDER for call in ("put", "get")
    ]
    assert {one.action for one in sent.files} == {CopyAction.UPLOAD}
    assert copying.left_beside() == []

    copying.save()
    again = copying.upload()

    assert {one.action for one in again.files} == {CopyAction.UNCHANGED}
    assert len(copying.prod.puts()) == len(UPLOAD_ORDER)
    assert copying.left_beside() == []


def test_a_dry_run_of_either_step_writes_nothing(copying: Copying) -> None:
    copying.save(execute=False)
    assert copying.left_beside() == []

    copying.save()
    planned = copying.upload(execute=False, confirmed=False)

    assert [one.name for one in planned.files if one.action is CopyAction.UPLOAD] == list(UPLOAD_ORDER)
    assert copying.prod.puts() == []
    assert copying.left_beside() == [copying.copy.name], "kept for the run that uploads"


def test_a_file_that_reads_back_differently_stops_before_report_md(copying: Copying) -> None:
    copying.save()

    def spoil(call: str, key: str) -> None:
        if (call, key) == ("get", f"{PREFIX}schools.md"):
            copying.prod.write(key, b"other bytes")

    copying.prod.before = spoil
    with pytest.raises(LandscapeCopyStopped) as stopped:
        copying.upload()

    assert stopped.value.stop is CopyStop.READ_BACK_DIFFERS
    assert copying.prod.puts() == list(UPLOAD_ORDER[:-1])
    assert copying.left_beside() == []


def test_a_page_over_the_budget_is_named_and_stops_nothing(copying: Copying) -> None:
    copying.page_budget = 1

    assert (copying.save()).over_budget
    assert (copying.upload()).over_budget
    assert copying.prod.files() == copying.dev.files()


# ------------------------------------------------------------------------------------------------
# The scan (ac2)
# ------------------------------------------------------------------------------------------------


def test_an_open_scan_hit_stops_the_copy_until_its_acceptance_is_saved(tmp_path: Path) -> None:
    copying = Copying(tmp_path, tag=PLANTED_TAG)
    hits = copying.report()

    with pytest.raises(LandscapeCopyStopped) as stopped:
        copying.save()

    said = f"{stopped.value} {stopped.value.hint}"
    assert stopped.value.stop is CopyStop.SCAN_HITS_OPEN
    assert str(stopped.value).startswith("1 scan hit")
    assert "landscape-report-from-the-cloud-run.md" in said and "step 4" in said
    assert not any(word in said for word in HIT_WORDS.split())
    assert copying.left_beside() == []

    log = ScanAcceptanceLog(tmp_path / "accepted")
    accepted = ScanAcceptance(
        caselist=CASELIST,
        snapshot=WEEK,
        accepted_on=SYNTHETIC_RUN_TODAY,
        digest=hits_digest(hits),
        hits=hits,
    )
    copying.dev.write(
        f"reports/sync/landscape/{CASELIST}/scan-acceptances.jsonl", log.record(accepted).read_bytes()
    )

    assert (copying.save()).accepted_hits == 1
    copying.upload()
    assert copying.prod.files() == copying.dev.files()


# ------------------------------------------------------------------------------------------------
# Every other stop (ac3)
# ------------------------------------------------------------------------------------------------


def _without_the_argues_lines(copying: Copying) -> None:
    text = copying.dev.files()["schools.md"].decode()
    kept = "\n".join(line for line in text.split("\n") if not line.startswith("What it argues: "))
    copying.dev.write(f"{PREFIX}schools.md", kept.encode())


def _on_another_topic(copying: Copying) -> None:
    text = copying.dev.files()["report.md"].decode()
    copying.dev.write(f"{PREFIX}report.md", text.replace(SYNTHETIC_RUN_TOPIC, "policy-other").encode())


def _recorded_as(copying: Copying, digest: str | None) -> None:
    body, _, at = copying.dev.objects[f"{PREFIX}trends.csv"]
    copying.dev.objects[f"{PREFIX}trends.csv"] = (body, digest, at)


def _a_removal_run_again_after_the_report(copying: Copying) -> None:
    """The log alone says so: its suppression is older. `report.md`, written later still, says nothing."""
    first = a_removal(copying.dev, at=WRITTEN - timedelta(days=1))
    again = RemovalLogEntry(
        kind=RemovalLogKind.REMOVAL,
        recorded_at=AFTER,
        request_id=first.request_id,
        reason=ReasonCode.REQUESTED_BY_TEAM,
        environment="dev",
        outcome=RemovalOutcome.COMPLETED,
    )
    copying.dev.write(REMOVAL_LOG_KEY, f"{again.to_line()}\n".encode())
    report = f"{PREFIX}report.md"
    copying.dev.write(report, copying.dev.objects[report][0], at=AFTER + timedelta(hours=1))


STEP_ONE: Final[dict[str, tuple[Callable[[Copying], object], CopyStop | None]]] = {
    "wednesday in chicago": (
        lambda c: setattr(c, "now", STILL_WEDNESDAY_IN_CHICAGO),
        CopyStop.WEDNESDAY,
    ),
    "the run's lock held": (lambda c: setattr(c, "guard", HeldAtCheck(1)), None),
    "a run that began while the files were read": (lambda c: setattr(c, "guard", HeldAtCheck(2)), None),
    "a file missing": (lambda c: c.dev.objects.pop(f"{PREFIX}school_rounds.csv"), CopyStop.FILE_MISSING),
    "a file with another digest": (lambda c: _recorded_as(c, "0" * 64), CopyStop.FILE_DIGEST_DIFFERS),
    "a file with no digest": (lambda c: _recorded_as(c, None), CopyStop.FILE_DIGEST_DIFFERS),
    "no argues lines": (_without_the_argues_lines, CopyStop.NO_ARGUES_LINES),
    "another topic": (_on_another_topic, CopyStop.TOPIC_DIFFERS),
    "a removal after the report": (lambda c: a_removal(c.dev, at=AFTER), CopyStop.REMOVAL_AFTER_REPORT),
    "a removal run again after the report": (
        _a_removal_run_again_after_the_report,
        CopyStop.REMOVAL_AFTER_REPORT,
    ),
}


@pytest.mark.parametrize("case", STEP_ONE)
def test_each_stop_of_the_first_step_leaves_no_copy(copying: Copying, case: str) -> None:
    copying.save()
    spoil, stop = STEP_ONE[case]
    spoil(copying)

    with pytest.raises(RunLockHeld if stop is None else LandscapeCopyStopped) as stopped:
        copying.save()

    if isinstance(stopped.value, LandscapeCopyStopped):
        assert stopped.value.stop is stop
    assert copying.left_beside() == [], "neither this one nor the copy an earlier run saved"


def _change_the_saved_file(copying: Copying) -> None:
    (copying.copy / "trends.csv").write_text("changed", encoding="utf-8")


def _drop_a_row(copying: Copying) -> None:
    """A row of the week's manifest that prod lacks, with no removal to say why."""
    key = f"manifests/{CASELIST}/2026-09-15.jsonl"
    lines = copying.prod.objects[key][0].decode().splitlines(keepends=True)
    copying.prod.write(key, "".join(line for line in lines if "neg-two" not in _name(line)).encode())


def _name(line: str) -> str:
    named = {hashlib.sha256(source.name.encode()).hexdigest(): source.name for source in SOURCES}
    return named.get(json.loads(line).get("sha256", ""), "")


STEP_TWO: Final[dict[str, tuple[Callable[[Copying], object], CopyStop]]] = {
    "wednesday in chicago": (
        lambda c: setattr(c, "now", STILL_WEDNESDAY_IN_CHICAGO),
        CopyStop.WEDNESDAY,
    ),
    "nothing saved": (lambda c: c.copy.rename(c.copies_dir.parent / "elsewhere"), CopyStop.NO_SAVED_COPY),
    "a saved file changed": (_change_the_saved_file, CopyStop.FILE_DIGEST_DIFFERS),
    "saved too long ago": (
        lambda c: setattr(c, "now", THURSDAY + SAVED_COPY_MAX_AGE + timedelta(seconds=1)),
        CopyStop.SAVED_COPY_TOO_OLD,
    ),
    "a week prod lacks": (
        lambda c: c.prod.objects.pop(f"manifests/{CASELIST}/2026-09-08.jsonl"),
        CopyStop.PROD_LACKS_THE_WEEK,
    ),
    "a disclosure prod lacks": (_drop_a_row, CopyStop.PROD_LACKS_THE_WEEK),
    "a removal too near the report to tell": (
        lambda c: a_removal(c.prod, at=WRITTEN - timedelta(minutes=10)),
        CopyStop.REMOVAL_AFTER_REPORT,
    ),
    "a removal prod alone has made": (
        lambda c: a_removal(c.prod, at=WRITTEN - timedelta(days=1), whole=False),
        CopyStop.REMOVED_IN_PROD,
    ),
}


@pytest.mark.parametrize("case", STEP_TWO)
def test_each_stop_of_the_second_step_leaves_prod_as_it_was_and_no_copy(copying: Copying, case: str) -> None:
    copying.save()
    spoil, stop = STEP_TWO[case]
    spoil(copying)
    before = dict(copying.prod.objects)

    with pytest.raises(LandscapeCopyStopped) as stopped:
        copying.upload()

    assert stopped.value.stop is stop
    assert copying.prod.objects == before
    assert copying.left_beside() == []


def test_an_upload_without_the_confirmation_is_a_stop(copying: Copying) -> None:
    copying.save()

    with pytest.raises(LandscapeCopyStopped) as stopped:
        copying.upload(confirmed=False)

    assert stopped.value.stop is CopyStop.NOT_CONFIRMED
    assert copying.prod.puts() == [] and copying.left_beside() == []


def test_a_removal_before_the_report_or_from_another_caselist_stops_nothing(copying: Copying) -> None:
    """The report was made after the first; the second's own record says it reached another caselist."""
    a_removal(copying.dev, at=WRITTEN - timedelta(hours=1))
    other = a_removal(copying.dev, at=AFTER, request="RM-2026-02")
    scope = RemovalScopeEntry(
        recorded_at=AFTER + timedelta(minutes=1),
        request_id=other.request_id,
        environment="dev",
        caselists=("othercl26",),
        manifest_rewrites=(),
    )
    logged = RemovalLogEntry(
        kind=RemovalLogKind.REMOVAL,
        recorded_at=scope.recorded_at,
        request_id=other.request_id,
        reason=ReasonCode.REQUESTED_BY_TEAM,
        environment="dev",
        outcome=RemovalOutcome.COMPLETED,
    )
    copying.dev.write(REMOVAL_LOG_KEY, f"{logged.to_line()}\n".encode())
    copying.dev.write("manifests/_suppression/removal-scopes.jsonl", f"{scope.to_line()}\n".encode())

    assert (copying.save()).executed


# ------------------------------------------------------------------------------------------------
# The local copy is gone after an interruption too (ac4)
# ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("step", ["save", "upload"])
def test_an_interrupted_step_leaves_no_copy(copying: Copying, step: str) -> None:
    copying.save()

    def interrupt(call: str, key: str) -> None:
        if key == f"{PREFIX}schools.md":
            raise KeyboardInterrupt

    copying.dev.before = copying.prod.before = interrupt
    with pytest.raises(KeyboardInterrupt):
        (copying.save() if step == "save" else copying.upload())

    assert copying.left_beside() == []
    assert "report.md" not in copying.prod.files()
