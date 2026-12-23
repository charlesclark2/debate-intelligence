"""The cut job's two routes: ask for a card, and see how the job is doing (`v1-e42-t02`, ADR-0021 (1)).

`POST /cut` starts a job and answers `202` with its id. `GET /cut/{job_id}/status` answers with its state,
and with why it failed or its verified card, for the student who asked for it and nobody else. The pages
that call them, and the finished card's own, are `v1-e42-t04`'s.

**Who, and when.** `PilotServices.cutting` is None on a function that was not given web cutting's table,
bucket and worker, which is every function until `v1-e42-t09` is applied. The gate
(:mod:`debate_api.access`) then answers every path under `/cut` as a page that does not exist, for the
coach too, and no route here runs. Otherwise they exist for the coach and for an account in the
`card-cutting` group (:func:`may_cut`), and for nobody else. The coach keeps a student's limits.

**A refusal** says why in one sentence a student can act on: `400` for a form to correct, `429` for the
hour's submissions, `409` for the switch, a cut already running and the caps (`v1-e42-t03`).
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
from debate_core.application.cut_jobs.record import (
    MAX_LINK_CHARACTERS,
    MAX_SENTENCE_CHARACTERS,
    InvalidCutRequest,
    failure_message,
)
from debate_core.application.cut_jobs.service import (
    CutJobService,
    CutJobView,
    CutNotStarted,
    CutRefused,
    CutRequest,
)
from debate_core.application.cut_jobs.spending import CutRefusal
from debate_core.application.errors import StoreError
from debate_core.application.tub.identity import Role
from debate_core.application.tub.sessions import Session

__all__ = ["Cutting", "cut_status", "may_cut", "start_cut"]

_FIELDS: Final = frozenset({"token", "sentence", "link", "topic", "type"})
_BODY_LIMIT: Final = 12 * (MAX_SENTENCE_CHARACTERS + MAX_LINK_CHARACTERS) + 1_024
"""A character is at most four bytes, and each byte at most three once it is urlencoded."""

_NOT_STARTED: Final = "The cut could not be started. Try again in a minute."
_NOT_READ: Final = "The cut could not be looked up right now. Try again in a minute."


@dataclass(frozen=True, slots=True)
class Cutting:
    """Web cutting, open: the job service, and who may use it."""

    jobs: CutJobService
    may_cut: Callable[[Session], bool]
    """Whether this account has been given cutting. For anyone else the routes do not exist."""


def may_cut(session: Session) -> bool:
    """The coach, and an account the coach gave cutting. Read again with the session's other groups."""
    return session.role is Role.COACH or session.card_cutting


async def start_cut(request: Request) -> JSONResponse:
    """Start the job the form describes. The same form sent twice answers with the same job."""
    fields = await _fields(request)
    session = _session(request)
    try:
        job_id = await run_in_threadpool(
            _open(request).jobs.submit,
            CutRequest(
                submission_token=fields.get("token", ""),
                sentence=fields.get("sentence", ""),
                topic_id=fields.get("topic", ""),
                link=fields.get("link"),
                card_type=fields.get("type"),
            ),
            subject=session.subject,
            role=session.role,
        )
    except InvalidCutRequest as refused:
        return JSONResponse({"message": refused.reason}, status_code=400)
    except CutRefused as refused:
        too_many = refused.refusal is CutRefusal.TOO_MANY_THIS_HOUR
        return JSONResponse({"message": refused.message}, status_code=429 if too_many else 409)
    except (CutNotStarted, StoreError):
        return JSONResponse({"message": _NOT_STARTED}, status_code=503)
    return JSONResponse({"job": job_id}, status_code=202)


def cut_status(request: Request, job_id: str) -> JSONResponse:
    """The job's state, and its card once it is done.

    Someone else's job, an expired one and an id nobody has answer alike.
    """
    try:
        job = _open(request).jobs.view(job_id, subject=_session(request).subject)
    except StoreError:
        return JSONResponse({"message": _NOT_READ}, status_code=503)
    return not_found() if job is None else JSONResponse(_as_answer(job))


def _as_answer(job: CutJobView) -> dict[str, object]:
    answer: dict[str, object] = {"job": job.job_id, "state": job.state.value, "input": job.input.value}
    if job.stage is not None:
        answer["stage"] = job.stage.value
    if job.failure is not None:
        answer["failure"] = job.failure.value
        answer["message"] = failure_message(job.failure)
    if job.card is not None:
        answer["card"] = job.card.model_dump(mode="json")
    return answer


def _open(request: Request) -> Cutting:
    """The open service. The gate lets no request this far while there is none."""
    cutting = pilot_state(request).services.cutting
    assert cutting is not None, "a cut route ran while cutting is closed"
    return cutting


def _session(request: Request) -> Session:
    return cast(Session, request.state.holder)


async def _fields(request: Request) -> dict[str, str]:
    """The form's fields; none for a body the page never sends: too long, an unknown field, one twice."""
    body = await request.body()
    if len(body) > _BODY_LIMIT:
        return {}
    try:
        sent = parse_qs(body.decode("utf-8"), max_num_fields=len(_FIELDS), errors="strict")
    except ValueError:
        return {}
    if not _FIELDS.issuperset(sent) or any(len(values) != 1 for values in sent.values()):
        return {}
    return {name: values[0] for name, values in sent.items()}
