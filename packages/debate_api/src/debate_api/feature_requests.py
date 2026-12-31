"""A debater's feature requests: the form, and the coach's list of them (`v1-e42-t31`).

`GET /feature-request` is the debater's form, `POST /feature-request` sends it, and `GET
/feature-request/sent` is what they see then. A debater has no page of what they or anyone else sent.
`GET /coach/requests` is every request that is kept, newest first, and `?before=<a request's key>` an older
page. `POST /coach/requests/{key}/done` marks one as done, and `POST /coach/requests/{key}/delete` deletes it.
A key says when a request was sent, and never whose it is.

**Who.** The form is a debater's: for a coach it is not found, since they would be writing to themselves.
The list is under `/coach`, so it is the coach's alone (:mod:`debate_api.access`), and each opening and
change is recorded before it happens (:mod:`~debate_core.application.tub.request_pages`).

**One form is one request.** Its hidden token goes into the request's id, so a second press sends nothing
more.

**A function that was not told it may keep requests** has no form, no link to one, no section on the Coach
page and none of these pages.

The words are the coach's of 2026-12-30. No request's words are in an address, a log or an audit record.
"""

from __future__ import annotations

import logging
import secrets
from typing import Final, Protocol, cast

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from debate_api.cut_pages import asked_at
from debate_api.cutting import form_fields
from debate_api.not_found import not_found
from debate_api.state import RequestServices, pilot_state
from debate_core.application.errors import StoreError
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.feature_requests import (
    LONGEST_REQUEST,
    NO_MORE_TODAY,
    NOT_SENT,
    RequestNotAccepted,
    RequestSent,
    is_request_key,
)
from debate_core.application.tub.identity import Role
from debate_core.application.tub.sessions import Session

__all__ = [
    "delete_request",
    "mark_request_done",
    "request_form",
    "request_was_sent",
    "requests_page",
    "send_request",
]

logger = logging.getLogger(__name__)

_FIELDS: Final = frozenset({"token", "request"})
_BODY_LIMIT: Final = 32 * 1024
"""Bytes. The longest request in letters that each take twelve in a form's body is under 24,300."""

_HEADING: Final = "Requests"
_UNREACHABLE: Final = "The requests can't be opened right now. Try again in a minute."


class _Change(Protocol):
    def __call__(self, key: str, *, subject: str, role: Role) -> bool: ...


def request_form(request: Request) -> Response:
    """The empty form, with a token of its own."""
    return _debaters_page(request, token=secrets.token_urlsafe(24))


def request_was_sent(request: Request) -> Response:
    """What a debater sees after sending. The form is one press of the menu away."""
    return _debaters_page(request, token=None)


async def send_request(request: Request) -> JSONResponse:
    """Keep what the debater typed, unless they have sent the day's last one."""
    session, services = _session(request), _for_a_debater(request)
    if services is None:
        return not_found()
    fields = await form_fields(request, names=_FIELDS, limit=_BODY_LIMIT) or {}
    try:
        sent = await run_in_threadpool(
            services.sending.send,
            session,
            form_token=fields.get("token", ""),
            typed=fields.get("request", ""),
        )
    except RequestNotAccepted as refused:
        return JSONResponse({"message": refused.reason}, status_code=400)
    except StoreError as problem:
        logger.warning("a feature request was not sent: %s", type(problem).__name__)
        return JSONResponse({"message": NOT_SENT}, status_code=503)
    if sent is RequestSent.NO_MORE_TODAY:
        return JSONResponse({"message": NO_MORE_TODAY}, status_code=429)
    if sent is RequestSent.ACCOUNT_REMOVED:
        return JSONResponse({"message": NOT_SENT}, status_code=403)
    return JSONResponse({"location": "/feature-request/sent"})


def requests_page(request: Request) -> Response:
    """The newest requests, or those from before the one the address names."""
    session, services = _session(request), pilot_state(request).services.requests
    before = request.query_params.get("before")
    if services is None or (before is not None and not is_request_key(before)):
        return not_found()
    renderer = pilot_state(request).renderer
    try:
        page = services.coachs.page(subject=session.subject, role=session.role, before=before)
    except (StoreError, AccessNotRecorded):
        return renderer.render(
            "refused.html", holder=session, status_code=503, heading=_HEADING, message=_UNREACHABLE
        )
    return renderer.render(
        "coach_requests.html",
        holder=session,
        requests=[(one, asked_at(one.sent_at)) for one in page.requests],
        older=page.older,
    )


def mark_request_done(key: str, request: Request) -> JSONResponse:
    """Mark one request as done."""
    services = pilot_state(request).services.requests
    return _changed(request, key, services.coachs.mark_done if services else None)


def delete_request(key: str, request: Request) -> JSONResponse:
    """Delete one request. The page asked first."""
    services = pilot_state(request).services.requests
    return _changed(request, key, services.coachs.delete if services else None)


def _changed(request: Request, key: str, change: _Change | None) -> JSONResponse:
    """Make one change, and send the coach back to the list. Not found for a request that is not there."""
    session = _session(request)
    try:
        found = change is not None and change(key, subject=session.subject, role=session.role)
    except (StoreError, AccessNotRecorded):
        return JSONResponse({"message": _UNREACHABLE}, status_code=503)
    return JSONResponse({"location": "/coach/requests"}) if found else not_found()


def _debaters_page(request: Request, *, token: str | None) -> Response:
    if _for_a_debater(request) is None:
        return not_found()
    return pilot_state(request).renderer.render(
        "feature_request.html", holder=_session(request), token=token, longest=LONGEST_REQUEST
    )


def _for_a_debater(request: Request) -> RequestServices | None:
    """The services, or None where the form does not exist: for a coach, and before the site may keep one."""
    return pilot_state(request).services.requests if _session(request).role is Role.STUDENT else None


def _session(request: Request) -> Session:
    return cast(Session, request.state.holder)
