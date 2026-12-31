"""The cut job's routes that change or follow a job, and who may use them (`v1-e42-t02`, `v1-e42-t04`).

`POST /cut` starts a job and answers `202` with its page. `GET /cut/{job_id}/status` answers with what it is
doing, for `cut.js`. `POST /cut/{job_id}/delete` takes a finished one off its student's list for good and
erases nothing (`v1-e42-t23`): the path is the one a page opened before that sends. Each is for the student
who asked for the job and nobody else: the coach's pages of students' cuts are
:mod:`debate_api.coach_cut_pages`'s, and the form for a cite's missing parts is
:mod:`debate_api.cite_form`'s. A student's pages, the card's copy and its file are
:mod:`debate_api.cut_pages`'s.

**Who, and when.** `PilotServices.cutting` is None on a function that was not given web cutting's table,
bucket and worker, which is every function until `v1-e42-t09` is applied. The gate
(:mod:`debate_api.access`) then answers every path under `/cut` as a page that does not exist, for the
coach too, and no route here runs. Otherwise they exist for the coach and for an account in the
`card-cutting` group (:func:`may_cut`), and for nobody else. The coach has a student's limits, and in dev
may choose one more cut past them (`v1-e42-t18`): the field `past_limit`, which the job service refuses from
any other session, whatever a form says.

**A refusal** says why in one sentence a student can act on: `400` for a form to correct, `429` for the
hour's submissions, `409` for the switch, a coach's stop of the account (`v1-e42-t24`), a cut already running
and the caps (`v1-e42-t03`). A coach who may
go past the limit that refused is also given `past_limit`, the words `cut.js` puts beside that choice.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Final, cast
from urllib.parse import parse_qs

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from debate_api.not_found import not_found
from debate_api.state import pilot_state
from debate_core.application.cut_jobs.choices import CutChoices
from debate_core.application.cut_jobs.page_words import own_limits_words, progress_words
from debate_core.application.cut_jobs.record import (
    MAX_LINK_CHARACTERS,
    MAX_SENTENCE_CHARACTERS,
    InvalidCutRequest,
)
from debate_core.application.cut_jobs.service import (
    CutJobService,
    CutNotStarted,
    CutRefused,
    CutRequest,
    CutStillRunning,
)
from debate_core.application.cut_jobs.spending import CutRefusal
from debate_core.application.cut_jobs.stops import CutStops
from debate_core.application.cut_jobs.student_cuts import StudentCuts
from debate_core.application.cut_jobs.team_spending import TeamSpending
from debate_core.application.errors import StoreError
from debate_core.application.tub.identity import Role
from debate_core.application.tub.sessions import Session

__all__ = ["Cutting", "cut_status", "form_fields", "may_cut", "open_cutting", "remove_cut", "start_cut"]

_FIELDS: Final = frozenset({"token", "sentence", "link", "topic", "type", "past_limit"})
_BODY_LIMIT: Final = 12 * (MAX_SENTENCE_CHARACTERS + MAX_LINK_CHARACTERS) + 1_024
"""A character is at most four bytes, and each byte at most three once it is urlencoded."""

_NOT_STARTED: Final = "The cut could not be started. Try again in a minute."
_STILL_RUNNING: Final = "This cut is still running. You can take it off your list once it finishes."
_NOT_REMOVED: Final = "The cut could not be taken off your list right now. Try again in a minute."
_NOT_READ: Final = "The cut could not be looked up right now. Try again in a minute."


@dataclass(frozen=True, slots=True)
class Cutting:
    """Web cutting, open: the job service, and who may use it."""

    jobs: CutJobService
    may_cut: Callable[[Session], bool]
    """Whether this account has been given cutting. For anyone else the routes do not exist."""
    students: StudentCuts
    """The coach's reads of every student's cuts (`v1-e42-t23`), for the pages under `/coach`."""
    stops: CutStops
    """The coach's stop of one student's cutting (`v1-e42-t24`), for the two buttons there."""
    spending: TeamSpending
    """The coach's read of what cuts cost this month (`v1-e42-t29`), for the page of it there."""
    choices: Callable[[], CutChoices]
    """What the form offers and who is sent the text; a :class:`StoreError` when its files do not read."""


def may_cut(session: Session) -> bool:
    """The coach, and an account the coach gave cutting. Read again with the session's other groups."""
    return session.role is Role.COACH or session.card_cutting


async def start_cut(request: Request) -> JSONResponse:
    """Start the job the form describes. The same form sent twice answers with the same job."""
    fields = await form_fields(request, names=_FIELDS, limit=_BODY_LIMIT) or {}
    session = _session(request)
    try:
        job_id = await run_in_threadpool(
            open_cutting(request).jobs.submit,
            CutRequest(
                submission_token=fields.get("token", ""),
                sentence=fields.get("sentence", ""),
                topic_id=fields.get("topic", ""),
                link=fields.get("link"),
                card_type=fields.get("type"),
                past_limit="past_limit" in fields,
            ),
            subject=session.subject,
            username=session.username,
            role=session.role,
        )
    except InvalidCutRequest as refused:
        return JSONResponse({"message": refused.reason}, status_code=400)
    except CutRefused as refused:
        too_many = refused.refusal is CutRefusal.TOO_MANY_THIS_HOUR
        own = refused.own_limits
        offered = {"past_limit": own_limits_words(own)} if own is not None and own.reached else {}
        return JSONResponse({"message": refused.message, **offered}, status_code=429 if too_many else 409)
    except (CutNotStarted, StoreError):
        return JSONResponse({"message": _NOT_STARTED}, status_code=503)
    return JSONResponse({"location": f"/cut/{job_id}"}, status_code=202)


def cut_status(request: Request, job_id: str) -> JSONResponse:
    """What the job is doing, for `cut.js`, and whether it is over. Its page has the rest.

    Someone else's job, one that left the reader's list and an id nobody has answer alike.
    """
    try:
        session = _session(request)
        job = open_cutting(request).jobs.view(job_id, subject=session.subject, role=session.role)
    except StoreError:
        return JSONResponse({"message": _NOT_READ}, status_code=503)
    if job is None:
        return not_found()
    if job.state.is_final:
        return JSONResponse({"final": True})
    return JSONResponse({"final": False, "message": progress_words(job.state, job.stage)})


def remove_cut(request: Request, job_id: str) -> JSONResponse:
    """Take the reader's own finished job off their list. Any other id answers as none does."""
    try:
        removed = open_cutting(request).jobs.remove(job_id, subject=_session(request).subject)
    except CutStillRunning:
        return JSONResponse({"message": _STILL_RUNNING}, status_code=409)
    except StoreError:
        return JSONResponse({"message": _NOT_REMOVED}, status_code=503)
    return JSONResponse({"location": "/cut?done=removed"}) if removed else not_found()


def open_cutting(request: Request) -> Cutting:
    """The open service. The gate lets no request this far while there is none."""
    cutting = pilot_state(request).services.cutting
    assert cutting is not None, "a cut route ran while cutting is closed"
    return cutting


def _session(request: Request) -> Session:
    return cast(Session, request.state.holder)


async def form_fields(request: Request, *, names: frozenset[str], limit: int) -> dict[str, str] | None:
    """The filled-in fields of a form that has `names`; None for a body its page never sends: longer than
    `limit` bytes, an unknown field, one twice."""
    body = await request.body()
    if len(body) > limit:
        return None
    try:
        sent = parse_qs(body.decode("utf-8"), max_num_fields=len(names), errors="strict")
    except ValueError:
        return None
    if not names.issuperset(sent) or any(len(values) != 1 for values in sent.values()):
        return None
    return {name: values[0] for name, values in sent.items()}
