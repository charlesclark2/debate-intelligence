"""Dev's finished landscape report copied to prod, byte for byte, after its checks (`v1-e32-t72`).

ADR-0020 (7): until the run's home moves to prod, the weekly run publishes each landscape report in dev
alone, and prod is published by hand. This copies one caselist's week of eight files. It builds nothing,
changes nothing and accepts nothing: what the students' site shows is what dev's report says.

## Two steps, each with one environment's credentials

:class:`LandscapeCopySave` runs in dev. It reads the eight files, checks them, and saves them in a
directory beside the data directory, readable by this account alone. :class:`LandscapeCopyUpload` runs in
prod, in a process of its own. It checks again what can have changed, uploads in
:data:`~debate_core.application.landscape_run.BUNDLE_FILES`' order, so `report.md` goes last, and reads
each file back before the next one goes. Each is given one bucket, its environment's.

## What stops it

Each stop is a :class:`CopyStop` with its own message and what to do, and comes before the first write to
prod; only :attr:`CopyStop.READ_BACK_DIFFERS` can come after one. The run's lock, held, is
:class:`~debate_core.application.caselist.run_lock.RunLockHeld` as every command has it. The lock is read
again after the files, so a run that began in between never leaves a mixture of two reports.

**The scan** is the publish's own (:func:`~debate_core.application.landscape_scan.scan_bundle`), over the
stored bytes, against the disclosures the report was made from
(:func:`~debate_core.application.landscape_seeding.read_topic_disclosures`), less the acceptances the
bucket keeps.

**A removal after the report** is told by two times: when the bucket wrote the school views, and when each
removal was recorded, on the suppression list and in the removal log. The list is read as well as the log
because a removal writes it first and the log last: one killed part-way is on the list alone. The oldest of
the three school views is the time compared: a removal deletes all three, so a report made again after it
has three newer ones. A removal counts as later unless it is over
:data:`~debate_core.application.caselist.removal_residue.CLOCK_SKEW_MARGIN` earlier, and is passed over
only when its own completed record says it reached other caselists. What two times cannot show is a report
made after the removal from a working copy restored before it.

**What prod holds**: every disclosure the report was made from is a live one in prod too, in the same
week. A week not published in prod, or part of one, is a stop, because a removal in prod finds the school
views to delete by prod's own manifests. So is a disclosure prod has removed and dev has not.

## The local copy

It names schools, so it is kept for as long as the two steps take. Every ending but a dry run of the second
step that passes deletes it: the upload, a stop, a failure and an interruption. A stop of the first step
deletes one saved earlier too. A copy older than :data:`SAVED_COPY_MAX_AGE` is refused, so a removal
recorded in dev between the steps has that long to be missed, and no longer. Each step runs its own event
loop and deletes only once that loop has ended, since the bucket's client works in threads the loop waits
for: deleted inside it, a download still going would write its file again. A signal must not break that
wait, so a command gives the step the loop to run on (:class:`StepLoop`), which takes the signal. Only a
process killed outright leaves a copy; the runbook's last block deletes it.

Nothing here prints or logs a school, a team code, a path or a word of a hit: messages hold counts, dates,
file names and digests' first characters.
"""

from __future__ import annotations

import asyncio
import hashlib
import shutil
import tempfile
from collections.abc import Callable, Coroutine, Generator, Iterable, Mapping, Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from enum import StrEnum
from pathlib import Path
from typing import Any, Final, Protocol
from zoneinfo import ZoneInfo

from pydantic import ValidationError

from debate_core.application.caselist.evidence_listing import LocalEvidence
from debate_core.application.caselist.landscape_state import SCAN_ACCEPTANCES_NAME, landscape_state_key
from debate_core.application.caselist.parse_sources import (
    Disclosed,
    EnumeratedSource,
    enumerate_sources,
    live_disclosures,
)
from debate_core.application.caselist.removal_residue import CLOCK_SKEW_MARGIN
from debate_core.application.caselist.run_lock import BucketWriteGuard
from debate_core.application.caselist.suppression import load_suppression_state
from debate_core.application.errors import BlobIntegrityError, DomainError, NotFound
from debate_core.application.landscape_bundle_files import SCHOOL_VIEW_FILES
from debate_core.application.landscape_page_sizes import measure_landscape_pages
from debate_core.application.landscape_restored_copy import LANDSCAPE_RUNBOOK
from debate_core.application.landscape_run import BUNDLE_FILES, report_key
from debate_core.application.landscape_scan import ScanAcceptanceLog, pending_hits, scan_bundle
from debate_core.application.landscape_seeding import read_topic_disclosures
from debate_core.application.ports.evidence_store import EvidenceObjectStore
from debate_core.application.ports.parsed_store import (
    INDEX_NAME,
    PARSED_PREFIX,
    DocumentRecord,
    ParsedStore,
    SourceOutcome,
    parse_version_directory,
    source_object_key,
)
from debate_core.application.ports.suppression import (
    RemovalLogKind,
    RemovalLogWithScopes,
    RemovalOutcome,
    SuppressionAction,
    SuppressionList,
    disclosure_digest,
)
from debate_core.application.ports.taxonomy_repository import TaxonomyRepository
from debate_core.arguments.landscape.render import ARGUES_LEAD
from debate_core.domain import Sha256Hex
from debate_core.domain.base import DomainModel, UtcDatetime
from debate_core.domain.caselist import Disclosure
from debate_core.domain.landscape_pages import PAGE_BUDGET, REPORT_FILE, SCHOOL_VIEW_FILE, PageSize

__all__ = [
    "SAVED_COPY_MAX_AGE",
    "CopiedFile",
    "CopyAction",
    "CopyStop",
    "LandscapeCopyResult",
    "LandscapeCopySave",
    "LandscapeCopyStopped",
    "LandscapeCopyUpload",
    "StepLoop",
    "saved_copy_directory",
]

SAVED_COPY_MAX_AGE: Final = timedelta(hours=2)
"""How long the second step takes a saved copy for: the two steps are one sitting."""

RUN_ZONE: Final = ZoneInfo("America/Chicago")
_WEDNESDAY: Final = 2
_RECORD_NAME: Final = "copy.json"
_WORK_PREFIX: Final = ".landscape-to-prod-"
_DIGEST_SHOWN: Final = 12


class CopyStop(StrEnum):
    """Why a copy was refused. Each value is the error code both steps' `--json` carries."""

    WEDNESDAY = "LANDSCAPE_COPY_ON_WEDNESDAY"
    FILE_MISSING = "LANDSCAPE_COPY_FILE_MISSING"
    FILE_DIGEST_DIFFERS = "LANDSCAPE_COPY_FILE_DIGEST_DIFFERS"
    NO_ARGUES_LINES = "LANDSCAPE_COPY_REPORT_HAS_NO_ARGUES_LINES"
    TOPIC_DIFFERS = "LANDSCAPE_COPY_TOPIC_DIFFERS"
    SCAN_HITS_OPEN = "LANDSCAPE_COPY_SCAN_HITS_OPEN"
    REMOVAL_AFTER_REPORT = "LANDSCAPE_COPY_REMOVAL_AFTER_REPORT"
    REMOVED_IN_PROD = "LANDSCAPE_COPY_REMOVED_IN_PROD"
    PROD_LACKS_THE_WEEK = "LANDSCAPE_COPY_PROD_LACKS_THE_WEEK"
    NO_SAVED_COPY = "LANDSCAPE_COPY_NOT_SAVED"
    SAVED_COPY_TOO_OLD = "LANDSCAPE_COPY_TOO_OLD"
    NOT_CONFIRMED = "CONFIRMATION_REQUIRED"
    READ_BACK_DIFFERS = "LANDSCAPE_COPY_READ_BACK_DIFFERS"


class LandscapeCopyStopped(DomainError):
    """The copy was refused: why, in words that name no school, team, path or hit, and what to do."""

    def __init__(self, stop: CopyStop, message: str, *, hint: str) -> None:
        super().__init__(message)
        self.stop = stop
        self.hint = hint


class CopyAction(StrEnum):
    SAVE = "SAVE"
    UPLOAD = "UPLOAD"
    UNCHANGED = "UNCHANGED"
    """Prod records this very digest for the key already."""


@dataclass(frozen=True, slots=True)
class CopiedFile:
    name: str
    size: int
    sha256: Sha256Hex
    action: CopyAction


@dataclass(frozen=True, slots=True)
class LandscapeCopyResult:
    """What one step did, or with `executed` false would do."""

    caselist: str
    snapshot: date
    executed: bool
    files: tuple[CopiedFile, ...]
    """In upload order: `report.md` last."""
    report_written_at: datetime
    """When dev's bucket wrote the oldest of the report's three school views."""
    weeks: int
    """The weekly snapshots whose disclosures the report was made from."""
    accepted_hits: int
    """The scan's hits, every one accepted before."""
    over_budget: tuple[PageSize, ...] = field(default=(), repr=False)
    """The pages over ADR-0019's budget, named and let through. A heading can be a school."""


type _DisclosureRow = tuple[date, Sha256Hex, Sha256Hex]
"""One disclosure without its names: its week, its source's digest and the digest of its path."""


class _SavedFile(DomainModel):
    sha256: Sha256Hex
    size: int


class _SavedCopy(DomainModel):
    """`copy.json`: what the first step found, for the second. It names nobody: a path is its digest."""

    caselist: str
    snapshot: date
    checked_at: UtcDatetime
    report_written_at: UtcDatetime
    accepted_hits: int
    files: dict[str, _SavedFile]
    disclosures: tuple[_DisclosureRow, ...]
    """Each disclosure the report was made from."""

    @property
    def weeks(self) -> set[date]:
        return {self.snapshot, *(week for week, _, _ in self.disclosures)}


def saved_copy_directory(copies_dir: Path, caselist: str, snapshot: date) -> Path:
    """Where the first step saves one caselist's week, and the second reads it."""
    return copies_dir / f"landscape-to-prod-{caselist}-{snapshot.isoformat()}"


class StepLoop(Protocol):
    """What a step runs its work on, for a process that can be told to stop (`debate_cli.bucket_lock`)."""

    def run[T](self, work: Coroutine[Any, Any, T]) -> T:
        """Run `work` on an event loop. Every thread it started has ended when this returns or raises."""
        ...

    def raise_if_stopped(self) -> None:
        """Raise the stop when the process has been told to stop."""
        ...


class _NeverStopped:
    """A plain event loop, for a step whose process takes no signal."""

    def run[T](self, work: Coroutine[Any, Any, T]) -> T:
        return asyncio.run(work)

    def raise_if_stopped(self) -> None:
        return None


_NEVER_STOPPED: Final = _NeverStopped()


# ------------------------------------------------------------------------------------------------
# The first step, in dev
# ------------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LandscapeCopySave:
    """Check dev's published report of one caselist's week, and with `execute` save its eight files.

    Args:
        bucket: Dev's evidence bucket, only read.
        guard: Dev's run lock, only read.
        suppression: Dev's suppression list.
        removals: Dev's removal log, with the scopes beside it.
        taxonomies: `config/landscape`, for the topic the report's week is on.
        parsed_store: The parsed store over a directory, for the parts of it fetched from the bucket.
        copies_dir: The directory holding the data directory. The copy is saved beside it.
        clock: Now, in UTC.
        page_budget: The bytes a school-view page is named at.
    """

    bucket: EvidenceObjectStore
    guard: BucketWriteGuard
    suppression: SuppressionList
    removals: RemovalLogWithScopes
    taxonomies: TaxonomyRepository
    parsed_store: Callable[[Path], ParsedStore]
    copies_dir: Path
    clock: Callable[[], datetime]
    page_budget: int = PAGE_BUDGET

    def run(
        self, caselist: str, snapshot: date, *, execute: bool, loop: StepLoop = _NEVER_STOPPED
    ) -> LandscapeCopyResult:
        """The whole step, on an event loop of its own (the module docstring, "The local copy")."""
        saved_already = saved_copy_directory(self.copies_dir, caselist, snapshot)
        passed = False
        try:
            with _private_directory(self.copies_dir) as work:
                result = loop.run(self._check_and_save(caselist, snapshot, work, execute=execute))
            loop.raise_if_stopped()  # told while the work was being deleted: the saved copy goes too
            passed = True
            return result
        finally:
            if not passed:
                _delete(saved_already)

    async def _check_and_save(
        self, caselist: str, snapshot: date, work: Path, *, execute: bool
    ) -> LandscapeCopyResult:
        _refuse_wednesday(self.clock())
        self.guard.refuse_what_holding_would_refuse()
        copy = work / "copy"
        written_at = await self._school_views_written_at(caselist, snapshot)
        files = {
            name: await self._fetch(report_key(caselist, snapshot, name), copy / name)
            for name in BUNDLE_FILES
        }
        texts = _texts(copy)
        _refuse_without_argues_lines(texts)
        await _refuse_a_later_removal(
            self.suppression, self.removals, caselist=caselist, written_at=written_at, environment="dev"
        )
        disclosures = await self._disclosures(caselist, snapshot, texts[REPORT_FILE], work)
        accepted_hits = await self._refuse_open_hits(caselist, texts, disclosures, work)
        self.guard.refuse_what_holding_would_refuse()
        record = _SavedCopy(
            caselist=caselist,
            snapshot=snapshot,
            checked_at=self.clock(),
            report_written_at=written_at,
            accepted_hits=accepted_hits,
            files=files,
            disclosures=tuple(
                sorted(
                    (one.snapshot, one.source_sha256, disclosure_digest(caselist, one.source_path))
                    for one in disclosures
                )
            ),
        )
        if execute:
            (copy / _RECORD_NAME).write_text(record.model_dump_json(), encoding="utf-8")
            copy.chmod(0o700)
            target = saved_copy_directory(self.copies_dir, caselist, snapshot)
            _delete(target)
            copy.rename(target)
        return _result(
            record,
            {name: CopyAction.SAVE for name in BUNDLE_FILES},
            executed=execute,
            over_budget=_over_budget(texts, caselist, self.page_budget),
        )

    async def _school_views_written_at(self, caselist: str, snapshot: date) -> datetime:
        """When the oldest school view was written, once all eight files are known to be there."""
        week = report_key(caselist, snapshot, REPORT_FILE).removesuffix(REPORT_FILE)
        listed = {info.key: info for info in await self.bucket.list_objects(week)}
        missing = [name for name in BUNDLE_FILES if report_key(caselist, snapshot, name) not in listed]
        if missing:
            raise LandscapeCopyStopped(
                CopyStop.FILE_MISSING,
                f"dev's bucket lacks {len(missing)} of the 8 files of {caselist}'s report of {snapshot}: "
                f"{', '.join(missing)}",
                hint=(
                    "With all 8 missing, the week has no report in dev. With the school views missing, a "
                    f"removal deleted them. Publish the report in dev ({LANDSCAPE_RUNBOOK}), then start "
                    "again."
                ),
            )
        times = [listed[report_key(caselist, snapshot, name)].last_modified for name in SCHOOL_VIEW_FILES]
        return min(at or datetime.min.replace(tzinfo=UTC) for at in times)

    async def _fetch(self, key: str, destination: Path) -> _SavedFile:
        name = destination.name
        recorded = (await self.bucket.head(key)).sha256
        try:
            landed = await self.bucket.get_file(key, destination)
        except BlobIntegrityError:
            landed = None
        if recorded is None or landed is None or landed.sha256 != recorded:
            why = "has no digest recorded for it" if recorded is None else "is not the one its digest names"
            raise LandscapeCopyStopped(
                CopyStop.FILE_DIGEST_DIFFERS,
                f"dev's {name} {why}",
                hint=f"Tell the PM. Publishing the report in dev again ({LANDSCAPE_RUNBOOK}) replaces it.",
            )
        return _SavedFile(sha256=recorded, size=landed.size)

    async def _disclosures(
        self, caselist: str, snapshot: date, report: str, work: Path
    ) -> tuple[Disclosure, ...]:
        """The disclosures the report was made from, read from the bucket as the run read its own copy."""
        resolved = self.taxonomies.resolve(caselist, snapshot)
        topic = resolved.topic if resolved is not None else None
        if topic is None or _fact(report, "Topic") != topic.id:
            raise LandscapeCopyStopped(
                CopyStop.TOPIC_DIFFERS,
                f"the report's topic is not the one this checkout's topics.yaml puts {caselist} on for "
                f"{snapshot}, so the scan would look for the wrong names",
                hint="Bring the checkout up to date with dev and start again. If it is, tell the PM.",
            )
        parser_version = _fact(report, "Parser version")
        version = await self._parsed_directory(caselist, parser_version) if parser_version else None
        store = self.parsed_store(work)

        async def document(sha256: str) -> DocumentRecord | None:
            if version is None:
                return None
            key = f"{PARSED_PREFIX}/{source_object_key(caselist, version, sha256)}"
            try:
                await self.bucket.get_file(key, work / key)
            except NotFound:
                return None
            return await store.read_document(caselist, version, sha256)

        parsed: set[str] | None = None
        if version is not None:
            key = f"{PARSED_PREFIX}/{caselist}/{version}/{INDEX_NAME}"
            await self.bucket.get_file(key, work / key)
            index = await store.read_index(caselist, version) or ()
            parsed = {entry.source_sha256 for entry in index if entry.outcome is SourceOutcome.PARSED}
        return await read_topic_disclosures(
            local=LocalEvidence(objects=self.bucket, blobs=self.bucket),
            suppression=self.suppression,
            topic=topic,
            caselist=caselist,
            through=snapshot,
            topic_map=self.taxonomies.topic_map(),
            parsed=parsed,
            document=document,
        )

    async def _parsed_directory(self, caselist: str, parser_version: str) -> str | None:
        """The bucket's newest parsed directory of the report's parser version that has an index.

        None when it has none, as after a hand report by a build whose parsed store was never
        published: every source is then taken as parsed, so the scan finds as much or more.
        """
        root = f"{PARSED_PREFIX}/{caselist}/"
        names = {
            info.key.removeprefix(root).split("/")[0]
            for info in await self.bucket.list_objects(f"{root}{parser_version}")
            if info.key.endswith(f"/{INDEX_NAME}")
        }
        mine = [name for name in names if parse_version_directory(name)[0] == parser_version]
        return max(mine, key=parse_version_directory, default=None)

    async def _refuse_open_hits(
        self, caselist: str, texts: Mapping[str, str], disclosures: Sequence[Disclosure], work: Path
    ) -> int:
        """The publish's scan and its acceptances: how many hits there are, once none is open."""
        log = ScanAcceptanceLog(work / "acceptances")
        with suppress(NotFound):
            await self.bucket.get_file(
                landscape_state_key(caselist, SCAN_ACCEPTANCES_NAME), log.path(caselist)
            )
        hits = scan_bundle(texts, disclosures, school_view_files=SCHOOL_VIEW_FILES).hits
        still_open = pending_hits(hits, log.accepted(caselist))
        if still_open:
            raise LandscapeCopyStopped(
                CopyStop.SCAN_HITS_OPEN,
                f"{len(still_open)} scan hit(s) in dev's report of {caselist} have no saved acceptance",
                hint=(
                    f"Read them with {LANDSCAPE_RUNBOOK}, step 3, on your own screen. If none names a team, "
                    "publish with their digest (step 4's second block), then start again. This command "
                    "accepts none."
                ),
            )
        return len(hits)


# ------------------------------------------------------------------------------------------------
# The second step, in prod
# ------------------------------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class LandscapeCopyUpload:
    """Check the saved copy against prod, and with `execute` upload what prod does not hold already.

    Args:
        bucket: Prod's evidence bucket.
        guard: What every command that writes to prod's bucket enters first.
        suppression: Prod's suppression list.
        removals: Prod's removal log, with the scopes beside it.
        copies_dir: The directory holding the data directory, where the first step saved the copy.
        clock: Now, in UTC.
        page_budget: The bytes a school-view page is named at.
    """

    bucket: EvidenceObjectStore
    guard: BucketWriteGuard
    suppression: SuppressionList
    removals: RemovalLogWithScopes
    copies_dir: Path
    clock: Callable[[], datetime]
    page_budget: int = PAGE_BUDGET

    def run(
        self,
        caselist: str,
        snapshot: date,
        *,
        execute: bool,
        confirmed: bool,
        loop: StepLoop = _NEVER_STOPPED,
    ) -> LandscapeCopyResult:
        """The whole step, on an event loop of its own (the module docstring, "The local copy")."""
        copy = saved_copy_directory(self.copies_dir, caselist, snapshot)
        keep = False
        try:
            if execute and not confirmed:
                raise LandscapeCopyStopped(
                    CopyStop.NOT_CONFIRMED,
                    "uploading to production needs --confirm-prod beside --execute",
                    hint="The saved copy is deleted, as after every stop: start again from the first step.",
                )
            if not execute:
                self.guard.refuse_what_holding_would_refuse()
                result = loop.run(self._check(caselist, snapshot, copy, execute=False))
                keep = True
                return result
            with self.guard.held("landscape copy upload"), _private_directory(self.copies_dir) as work:
                return loop.run(self._check_and_upload(caselist, snapshot, copy, work))
        finally:
            if not keep:
                _delete(copy)

    async def _check_and_upload(
        self, caselist: str, snapshot: date, copy: Path, work: Path
    ) -> LandscapeCopyResult:
        result = await self._check(caselist, snapshot, copy, execute=True)
        await self._upload(caselist, snapshot, copy, result.files, work)
        return result

    async def _check(
        self, caselist: str, snapshot: date, copy: Path, *, execute: bool
    ) -> LandscapeCopyResult:
        """Everything that can stop the step, with nothing written."""
        now = self.clock()
        _refuse_wednesday(now)
        record = _read_saved_copy(copy, caselist, snapshot)
        if now - record.checked_at > SAVED_COPY_MAX_AGE:
            raise LandscapeCopyStopped(
                CopyStop.SAVED_COPY_TOO_OLD,
                f"the copy of {caselist} for {snapshot} was saved more than "
                f"{SAVED_COPY_MAX_AGE // timedelta(hours=1)} hours ago, and dev may have changed since",
                hint="Start again from the first step.",
            )
        texts = _texts(copy)
        _refuse_without_argues_lines(texts)
        await _refuse_a_later_removal(
            self.suppression,
            self.removals,
            caselist=caselist,
            written_at=record.report_written_at,
            environment="prod",
        )
        await self._refuse_what_prod_lacks(record)
        actions: dict[str, CopyAction] = {}
        for name in BUNDLE_FILES:
            try:
                recorded = (await self.bucket.head(report_key(caselist, snapshot, name))).sha256
            except NotFound:
                recorded = None
            actions[name] = (
                CopyAction.UNCHANGED if recorded == record.files[name].sha256 else CopyAction.UPLOAD
            )
        return _result(
            record,
            actions,
            executed=execute,
            over_budget=_over_budget(texts, caselist, self.page_budget),
        )

    async def _refuse_what_prod_lacks(self, record: _SavedCopy) -> None:
        """Every disclosure the report was made from is live in prod, in the same week."""
        caselist = record.caselist
        sources = await enumerate_sources(LocalEvidence(objects=self.bucket, blobs=self.bucket), caselist)
        state = await load_suppression_state(self.suppression)

        def rows(source: EnumeratedSource, disclosed: Iterable[Disclosed]) -> set[_DisclosureRow]:
            return {
                (one.provenance_date, source.sha256, disclosure_digest(caselist, one.path))
                for one in disclosed
            }

        named = {row for source in sources for row in rows(source, source.disclosures)}
        live = {row for source in sources for row in rows(source, live_disclosures(source, state))}
        absent = record.weeks - {week for week, _, _ in named}
        if absent:
            raise _prod_lacks(caselist, sorted(absent), f"{len(absent)} week(s)")
        lacking = [row for row in record.disclosures if row not in live]
        removed = [row for row in lacking if row in named or state.suppresses(row[1], disclosure=row[2])]
        if removed:
            raise LandscapeCopyStopped(
                CopyStop.REMOVED_IN_PROD,
                f"prod has removed {len(removed)} disclosure(s) dev's report of {caselist} was made from",
                hint=(
                    "Carry the same removal out in dev (docs/runbooks/caselist-removal.md), publish the "
                    f"report in dev again ({LANDSCAPE_RUNBOOK}), then start again."
                ),
            )
        if lacking:
            weeks = sorted({week for week, _, _ in lacking})
            raise _prod_lacks(caselist, weeks, f"{len(lacking)} disclosure(s)")

    async def _upload(
        self, caselist: str, snapshot: date, copy: Path, files: Sequence[CopiedFile], work: Path
    ) -> None:
        """Each file up, then read back, before the next: `report.md` only after the other seven."""
        for one in files:
            key = report_key(caselist, snapshot, one.name)
            if one.action is CopyAction.UPLOAD:
                await self.bucket.put_file(key, copy / one.name)
            try:
                landed = (await self.bucket.get_file(key, work / one.name)).sha256
            except BlobIntegrityError:
                landed = None
            if landed != one.sha256:
                raise LandscapeCopyStopped(
                    CopyStop.READ_BACK_DIFFERS,
                    f"prod's {one.name} read back is not the file sent ({one.sha256[:_DIGEST_SHOWN]}); no "
                    "file after it was uploaded",
                    hint=(
                        "Prod may hold some of this week's files and not the others. Start again from the "
                        "first step, which sends whatever differs. If it stops here twice, tell the PM."
                    ),
                )


# ------------------------------------------------------------------------------------------------
# What both steps check
# ------------------------------------------------------------------------------------------------


def _refuse_wednesday(now: datetime) -> None:
    if now.astimezone(RUN_ZONE).weekday() == _WEDNESDAY:
        raise LandscapeCopyStopped(
            CopyStop.WEDNESDAY,
            "it is Wednesday in Chicago, the weekly run's day, and dev's reports are being replaced",
            hint="Copy on Thursday, after the run has recorded, or on a later day.",
        )


def _refuse_without_argues_lines(texts: Mapping[str, str]) -> None:
    if not any(line.startswith(ARGUES_LEAD) for line in texts[SCHOOL_VIEW_FILE].splitlines()):
        raise LandscapeCopyStopped(
            CopyStop.NO_ARGUES_LINES,
            f"the report has no {ARGUES_LEAD.strip()!r} line, so a build from before v1-e32-t69 made it",
            hint=(
                "Wait for the first weekly run on an image that carries v1-e32-t69, or publish the report "
                f"again with such a build ({LANDSCAPE_RUNBOOK})."
            ),
        )


async def _refuse_a_later_removal(
    suppression: SuppressionList,
    removals: RemovalLogWithScopes,
    *,
    caselist: str,
    written_at: datetime,
    environment: str,
) -> None:
    """Stop on a removal recorded in `environment` after the school views were written, or too near to say."""
    logged = await removals.entries()
    completed = [entry for entry in logged if entry.outcome is RemovalOutcome.COMPLETED]
    scopes = [scope for scope in await removals.scopes() if any(scope.joins(entry) for entry in completed)]
    records = [
        (entry.recorded_at, entry.request_id) for entry in logged if entry.kind is RemovalLogKind.REMOVAL
    ]
    records += [
        (entry.recorded_at, entry.request_id)
        for entry in await suppression.entries()
        if entry.action is SuppressionAction.SUPPRESS
    ]

    def reached_others_only(recorded_at: datetime, request_id: str | None) -> bool:
        ended = [
            scope for scope in scopes if scope.request_id == request_id and scope.recorded_at >= recorded_at
        ]
        return bool(ended) and all(caselist not in scope.caselists for scope in ended)

    later = {
        request_id
        for recorded_at, request_id in records
        if recorded_at + CLOCK_SKEW_MARGIN > written_at and not reached_others_only(recorded_at, request_id)
    }
    if later:
        raise LandscapeCopyStopped(
            CopyStop.REMOVAL_AFTER_REPORT,
            f"{len(later)} removal request(s) recorded in {environment} came after dev's report of "
            f"{caselist} was written, or within {CLOCK_SKEW_MARGIN // timedelta(minutes=1)} minutes of it",
            hint=(
                "Finish the removal in dev and in prod (docs/runbooks/caselist-removal.md), publish the "
                f"report in dev again ({LANDSCAPE_RUNBOOK}) or wait for the next weekly run's, then start "
                "again."
            ),
        )


def _prod_lacks(caselist: str, weeks: Sequence[date], what: str) -> LandscapeCopyStopped:
    return LandscapeCopyStopped(
        CopyStop.PROD_LACKS_THE_WEEK,
        f"prod does not hold {what} of {caselist} that the report was made from "
        f"({', '.join(week.isoformat() for week in weeks)}), so a removal in prod could not reach its "
        "school views",
        hint=(
            "Publish those weeks' disclosures to prod first (docs/runbooks/caselist-cutover.md, "
            '"Until the promotion", steps 1, 2 and 5), then start again.'
        ),
    )


def _read_saved_copy(copy: Path, caselist: str, snapshot: date) -> _SavedCopy:
    """The first step's record, with every saved file still the one it names."""
    try:
        record = _SavedCopy.model_validate_json((copy / _RECORD_NAME).read_bytes())
    except (FileNotFoundError, NotADirectoryError, ValidationError):
        record = None
    if record is None or (record.caselist, record.snapshot) != (caselist, snapshot):
        raise LandscapeCopyStopped(
            CopyStop.NO_SAVED_COPY,
            f"no saved copy of {caselist} for {snapshot} is beside the data directory",
            hint="Run the first step in dev with --execute (`landscape copy save`), then this one.",
        )
    changed = [
        name
        for name in BUNDLE_FILES
        if name not in record.files
        or not (copy / name).is_file()
        or hashlib.sha256((copy / name).read_bytes()).hexdigest() != record.files[name].sha256
    ]
    if changed:
        raise LandscapeCopyStopped(
            CopyStop.FILE_DIGEST_DIFFERS,
            f"{len(changed)} saved file(s) are not the ones the first step checked: {', '.join(changed)}",
            hint="Start again from the first step.",
        )
    return record


# ------------------------------------------------------------------------------------------------
# Small pieces
# ------------------------------------------------------------------------------------------------


def _texts(copy: Path) -> dict[str, str]:
    return {name: (copy / name).read_bytes().decode("utf-8") for name in BUNDLE_FILES}


def _fact(report: str, name: str) -> str | None:
    """A row of the report's own table of facts: `| Topic | ld-military-ai |`."""
    lead = f"| {name} | "
    return next(
        (
            line.removeprefix(lead).removesuffix(" |")
            for line in report.splitlines()
            if line.startswith(lead) and line.endswith(" |")
        ),
        None,
    )


def _over_budget(texts: Mapping[str, str], caselist: str, budget: int) -> tuple[PageSize, ...]:
    return measure_landscape_pages(
        texts[REPORT_FILE], texts[SCHOOL_VIEW_FILE], caselist, budget=budget
    ).over_budget


def _result(
    record: _SavedCopy,
    actions: Mapping[str, CopyAction],
    *,
    executed: bool,
    over_budget: tuple[PageSize, ...],
) -> LandscapeCopyResult:
    return LandscapeCopyResult(
        caselist=record.caselist,
        snapshot=record.snapshot,
        executed=executed,
        files=tuple(
            CopiedFile(name, record.files[name].size, record.files[name].sha256, actions[name])
            for name in BUNDLE_FILES
        ),
        report_written_at=record.report_written_at,
        weeks=len(record.weeks),
        accepted_hits=record.accepted_hits,
        over_budget=over_budget,
    )


@contextmanager
def _private_directory(parent: Path) -> Generator[Path]:
    """A directory only this account can read, gone when the block ends, however it ends."""
    parent.mkdir(parents=True, exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix=_WORK_PREFIX, dir=parent))
    try:
        yield directory
    finally:
        _delete(directory)


def _delete(directory: Path) -> None:
    if directory.exists():
        shutil.rmtree(directory)
