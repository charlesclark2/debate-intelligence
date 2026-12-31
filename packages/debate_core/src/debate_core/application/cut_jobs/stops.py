"""A coach stops one student's cutting on the site, and gives it back (`v1-e42-t24`, ADR-0021 (3)).

**What a stop is.** A record of its own for the account, which the write that starts a cut asks for in the
same step. It holds from that moment, however the cut is asked for, and no session has to be renewed first. A
cut that is running finishes. Searching and the rest of the site are not touched.

**It has no end.** Only a coach's giving back ends it, here or with `tub users cutting on --end-stop`. It is
not the grant: `tub users cutting` gives an account cutting and takes it back, and a student cuts only with
the switch on, the grant given and no stop.

**Whose.** The coach's page names a cut, and the account is the one that cut's record has. Only a student's
cut is one, so a coach's own account can't be stopped here, nor one with no cut that is still kept.

**The record.** A stop is made first and recorded second, so that an audit log that does not answer never
delays it: :class:`StopNotRecorded` says that it stands all the same. Giving cutting back is recorded first
and done second, so that nobody can cut again unrecorded. Each record names the coach's account and the
student's, by their opaque ids, and nothing else.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime

from debate_core.application.cut_jobs.record import CutJob
from debate_core.application.cut_jobs.student_cuts import students_job
from debate_core.application.errors import DomainError, StoreError
from debate_core.application.ports.cut_jobs import CoachCutStopper
from debate_core.application.ports.tub import AuditSink
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.audit import AuditAction, AuditRecord
from debate_core.application.tub.identity import Role

__all__ = ["CutStops", "StopNotRecorded"]

logger = logging.getLogger(__name__)


class StopNotRecorded(DomainError):
    """The student's cutting is stopped, and the audit log could not record it."""

    def __init__(self) -> None:
        super().__init__("the cutting was stopped, and the stop was not recorded")


class CutStops:
    """Stops the cutting of the student who asked for a cut, and gives it back."""

    def __init__(self, *, jobs: CoachCutStopper, audit: AuditSink, clock: Callable[[], datetime]) -> None:
        self._jobs = jobs
        self._audit = audit
        self._clock = clock

    def stop(self, job_id: str, *, subject: str, role: Role) -> bool:
        """Stop the student who asked for `job_id`. False, with nothing done, for an id that is no student's.

        `subject` is the coach's account. Raises :class:`StopNotRecorded` once the stop is made and its record
        is not."""
        now = self._clock()
        job = students_job(self._jobs, job_id, now)
        if job is None:
            return False
        record = _record(AuditAction.STUDENT_CUTTING_STOPPED, job, subject, role, now)
        self._jobs.stop_cutting(job.owner, at=now)
        try:
            self._audit.record(record)
        except StoreError as problem:
            logger.warning("tub audit: a stop was made and not recorded: %s", type(problem).__name__)
            raise StopNotRecorded from problem
        return True

    def give_back(self, job_id: str, *, subject: str, role: Role) -> bool:
        """End the stop of the student who asked for `job_id`. False for an id that is no student's.

        Raises :class:`~debate_core.application.tub.access_audit.AccessNotRecorded`, with the stop still
        standing, when it can't be recorded."""
        now = self._clock()
        job = students_job(self._jobs, job_id, now)
        if job is None:
            return False
        record = _record(AuditAction.STUDENT_CUTTING_GIVEN_BACK, job, subject, role, now)
        try:
            self._audit.record(record)
        except StoreError as problem:
            logger.warning("tub audit: cutting was not given back, since that was not recorded")
            raise AccessNotRecorded(record.action) from problem
        self._jobs.give_cutting_back(job.owner, at=now)
        return True


def _record(action: AuditAction, job: CutJob, subject: str, role: Role, now: datetime) -> AuditRecord:
    """Built before anything is changed: it refuses anyone but a coach."""
    return AuditRecord(
        time=now, action=action, actor_role=role, actor_subject=subject, account_subject=job.owner
    )
