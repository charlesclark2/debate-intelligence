"""In-memory stand-ins for a cut job's table, bucket and worker (`v1-e42-t02`).

The table answers to :class:`~debate_core.testing.contracts.cut_job_store.CutJobStoreContract`, as the
DynamoDB one does. Each can be told to fail its next calls, which is how a test takes a service away.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime

from debate_core.application.cut_jobs.record import CutJob, CutJobEnd, CutStage, CutState
from debate_core.application.errors import StoreUnavailable

__all__ = ["InMemoryCutJobStore", "InMemoryCutResultStore", "RecordingCutWorkerStarter"]


class _MayFail:
    """Fails each named operation for as long as `failing` holds it, and says which were called."""

    def __init__(self) -> None:
        self.failing: set[str] = set()
        self.calls: list[str] = []

    def _called(self, operation: str) -> None:
        self.calls.append(operation)
        if operation in self.failing:
            raise StoreUnavailable(operation, type(self).__name__, "told to fail")


class InMemoryCutJobStore(_MayFail):
    """The job table, in a dictionary under one lock."""

    def __init__(self) -> None:
        super().__init__()
        self.jobs: dict[str, CutJob] = {}
        self.stages: list[CutStage] = []
        """Every stage written, in order."""
        self._lock = threading.Lock()

    def create(self, job: CutJob) -> bool:
        self._called("create")
        with self._lock:
            if job.job_id in self.jobs:
                return False
            self.jobs[job.job_id] = job
            return True

    def read(self, job_id: str) -> CutJob | None:
        self._called("read")
        return self.jobs.get(job_id)

    def claim(self, job_id: str, *, claim_id: str, now: datetime) -> CutJob | None:
        self._called("claim")
        if not self._changed(
            job_id, lambda job: job.may_be_claimed(now), lambda job: job.claimed(claim_id, now)
        ):
            return None
        return self.jobs[job_id]

    def record_stage(self, job_id: str, *, claim_id: str, stage: CutStage) -> None:
        self._called("record_stage")
        if self._changed(job_id, _held_by(claim_id), lambda job: replace(job, stage=stage)):
            self.stages.append(stage)

    def finish(self, job_id: str, *, claim_id: str, end: CutJobEnd) -> bool:
        self._called("finish")
        return self._changed(job_id, _held_by(claim_id), lambda job: job.ended(end))

    def fail_unstarted(self, job_id: str, *, end: CutJobEnd) -> bool:
        self._called("fail_unstarted")
        return self._changed(job_id, lambda job: job.state is CutState.QUEUED, lambda job: job.ended(end))

    def _changed(
        self, job_id: str, allowed: Callable[[CutJob], bool], change: Callable[[CutJob], CutJob]
    ) -> bool:
        with self._lock:
            job = self.jobs.get(job_id)
            if job is None or not allowed(job):
                return False
            self.jobs[job_id] = change(job)
            return True


def _held_by(claim_id: str) -> Callable[[CutJob], bool]:
    return lambda job: job.state is CutState.RUNNING and job.claim_id == claim_id


class InMemoryCutResultStore(_MayFail):
    """The result bucket: each job's manifest and document."""

    def __init__(self) -> None:
        super().__init__()
        self.manifests: dict[str, bytes] = {}
        self.documents: dict[str, bytes] = {}

    def write(self, job_id: str, *, manifest: bytes, document: bytes) -> None:
        self._called("write")
        self.manifests[job_id] = manifest
        self.documents[job_id] = document

    def read_manifest(self, job_id: str) -> bytes | None:
        self._called("read_manifest")
        return self.manifests.get(job_id)


class RecordingCutWorkerStarter(_MayFail):
    """Remembers which jobs a worker was started for, and starts none."""

    def __init__(self) -> None:
        super().__init__()
        self.started: list[str] = []

    def start(self, job_id: str) -> None:
        self._called("start")
        self.started.append(job_id)
