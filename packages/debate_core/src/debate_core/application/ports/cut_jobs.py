"""What a cut job needs of the outside: a table, a bucket and a way to start the worker (`v1-e42-t02`).

The adapters are :mod:`debate_core.integrations.cut_jobs`; tests use
:mod:`debate_core.testing.fakes.cut_jobs`, and both answer to
:mod:`debate_core.testing.contracts.cut_job_store`. Every method raises a
:class:`~debate_core.application.errors.StoreError` when the service does not answer, and none puts what
the student typed in a message.
"""

from __future__ import annotations

from datetime import datetime
from typing import Protocol

from debate_core.application.cut_jobs.record import CutJob, CutJobEnd, CutStage

__all__ = ["CutJobStore", "CutResultStore", "CutWorkerStarter"]


class CutJobStore(Protocol):
    """The job table. Each write names the state it expects, so two writers cannot both win."""

    def create(self, job: CutJob) -> bool:
        """Write a new job; False when its id is already there, and then nothing is written."""
        ...

    def read(self, job_id: str) -> CutJob | None:
        """The job as written, expired or not: :func:`~debate_core.application.cut_jobs.record.standing`
        says what it is now."""
        ...

    def claim(self, job_id: str, *, claim_id: str, now: datetime) -> CutJob | None:
        """Move a job that may be claimed to RUNNING under `claim_id`, and return it; None otherwise."""
        ...

    def record_stage(self, job_id: str, *, claim_id: str, stage: CutStage) -> None:
        """Say what the running job is doing, if `claim_id` still holds it."""
        ...

    def finish(self, job_id: str, *, claim_id: str, end: CutJobEnd) -> bool:
        """End the running job, if `claim_id` still holds it; False when it does not."""
        ...

    def fail_unstarted(self, job_id: str, *, end: CutJobEnd) -> bool:
        """End a job no worker was started for, if it is still QUEUED; False when it is not."""
        ...


class CutResultStore(Protocol):
    """The result bucket: each finished job's card, as a manifest and as a .docx."""

    def write(self, job_id: str, *, manifest: bytes, document: bytes) -> None:
        """Keep both files of one job."""
        ...

    def read_manifest(self, job_id: str) -> bytes | None:
        """The card's manifest, or None when there is none."""
        ...


class CutWorkerStarter(Protocol):
    """Starts the worker on one job, and does not wait for it."""

    def start(self, job_id: str) -> None:
        """Hand the worker the job's id and nothing else."""
        ...
