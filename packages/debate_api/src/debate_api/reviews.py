"""A debater is asked to review the site, and a coach reads what they answered (`v1-e42-t32`).

The search page asks :func:`review_asking` whether to show the box, and it is the only page that does. The
box sends its answer to `POST /review`, and *Not now* or Escape is `POST /review/not-now`. `GET /review/sent`
is the thank-you as a page. The coach's list is on `GET /coach/requests`, under the requests
(:mod:`debate_api.feature_requests`), and `POST /coach/reviews/{key}/delete` deletes one.

**Who.** A coach is never asked, so for a coach the box's three paths are not found. The list is under
`/coach`, so it is the coach's alone (:mod:`debate_api.access`), and opening it and deleting one are recorded
before they happen (:mod:`~debate_core.application.tub.review_pages`).

**Without JavaScript** the box still works (the PM's condition of 2026-12-31). Everywhere else a request that
changes something is a POST that `app.js` sends (ADR-0019 (d)), and a plain form's POST is refused at the
origin. So the box goes out with plain GET forms, which the script turns into POSTs: `GET /review` keeps an
answer and `GET /review/not-now` puts the question off. The guard is the asking's own random id. It is on one
page only, goes with that debater's account, and is good for one answer. The request must come from the site's
own page as well. The field for words is off until the script turns it on, and a GET that has one is refused,
so that a review's words are never in an address.

**When** is the server's to say, and never holds the page up
(:mod:`~debate_core.application.tub.review_asking`). A page that the browser fetched ahead asks nobody: the
debater may never look at it.

**A function that was not told it may keep reviews** asks nobody, and has none of these paths.

The words are the coach's of 2026-12-28. No review's words are in an address, a log or an audit record.
"""

from __future__ import annotations

import logging
from typing import Final, cast

from fastapi import Request, Response
from fastapi.responses import JSONResponse, RedirectResponse
from starlette.concurrency import run_in_threadpool

from debate_api.cutting import form_fields
from debate_api.not_found import not_found
from debate_api.state import ReviewServices, pilot_state
from debate_api.usage_counts import is_fetched_ahead
from debate_core.application.errors import StoreError
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.identity import Role
from debate_core.application.tub.reviews import REVIEW_NOT_SENT, ReviewNotAccepted
from debate_core.application.tub.sessions import Session

__all__ = [
    "REQUESTS_AND_REVIEWS_UNREACHABLE",
    "delete_review",
    "not_now",
    "not_now_without_script",
    "review_asking",
    "review_was_sent",
    "send_review",
    "send_review_without_script",
]

logger = logging.getLogger(__name__)

HEADING: Final = "How is this site working for you?"
THANKS: Final = "Thank you. Your coach will read this."
REQUESTS_AND_REVIEWS_UNREACHABLE: Final = (
    "The requests and reviews can't be opened right now. Try again in a minute."
)
_FIELDS: Final = frozenset({"asking", "helped", "words"})
_PLAIN_FIELDS: Final = frozenset({"asking", "helped"})
_BODY_LIMIT: Final = 32 * 1024
"""Bytes. The longest review in letters that each take twelve in a form's body is under 24,300."""


def review_asking(request: Request) -> str | None:
    """What the search page that is about to go out shows the box with, or None for no box."""
    reviews = pilot_state(request).services.reviews
    return None if reviews is None or is_fetched_ahead(request) else reviews.asking.asks(_session(request))


async def send_review(request: Request) -> JSONResponse:
    """Keep what the debater answered."""
    reviews = _for_a_debater(request)
    if reviews is None:
        return not_found()
    fields = await form_fields(request, names=_FIELDS, limit=_BODY_LIMIT) or {}
    status = await run_in_threadpool(_kept, request, reviews, fields)
    if status != 200:
        return JSONResponse({"message": REVIEW_NOT_SENT}, status_code=status)
    return JSONResponse({"message": THANKS, "sent": True})


async def not_now(request: Request) -> JSONResponse:
    """Ask again in 30 days. The box is gone already, and if this is lost the 30 days run from when it was
    shown, so nobody is told."""
    reviews = _for_a_debater(request)
    if reviews is None:
        return not_found()
    fields = await form_fields(request, names=_FIELDS, limit=_BODY_LIMIT) or {}
    await run_in_threadpool(_put_off, request, reviews, fields)
    return JSONResponse({"message": ""})


def send_review_without_script(request: Request) -> Response:
    """Keep the answer of a plain form, which has no words, and show the thank-you."""
    reviews = _for_a_debater(request)
    if reviews is None:
        return not_found()
    status = _kept(request, reviews, _plain_form(request))
    if status == 200:
        return RedirectResponse("/review/sent", status_code=303)
    return pilot_state(request).renderer.render(
        "refused.html",
        holder=_session(request),
        status_code=status,
        heading=HEADING,
        message=REVIEW_NOT_SENT,
    )


def not_now_without_script(request: Request) -> Response:
    """Ask again in 30 days, and go back to the search."""
    reviews = _for_a_debater(request)
    if reviews is None:
        return not_found()
    _put_off(request, reviews, _plain_form(request))
    return RedirectResponse("/", status_code=303)


def review_was_sent(request: Request) -> Response:
    """The thank-you, as a page."""
    if _for_a_debater(request) is None:
        return not_found()
    return pilot_state(request).renderer.render(
        "review_sent.html", holder=_session(request), heading=HEADING, thanks=THANKS
    )


def delete_review(key: str, request: Request) -> JSONResponse:
    """Delete one review, and send the coach back to the list. The page asked first."""
    session, reviews = _session(request), pilot_state(request).services.reviews
    try:
        found = reviews is not None and reviews.coachs.delete(key, subject=session.subject, role=session.role)
    except (StoreError, AccessNotRecorded):
        return JSONResponse({"message": REQUESTS_AND_REVIEWS_UNREACHABLE}, status_code=503)
    return JSONResponse({"location": "/coach/requests"}) if found else not_found()


def _plain_form(request: Request) -> dict[str, str]:
    """A plain form's fields. None of them when it has one it should not, or another site sent it."""
    sent = request.query_params
    from_here = request.headers.get("sec-fetch-site") == "same-origin"
    return dict(sent) if from_here and _PLAIN_FIELDS.issuperset(sent) else {}


def _kept(request: Request, reviews: ReviewServices, fields: dict[str, str]) -> int:
    """Keep a review, and say how that went as a status."""
    try:
        reviews.answering.send(
            _session(request),
            asking=fields.get("asking", ""),
            helped=fields.get("helped", ""),
            typed=fields.get("words", ""),
        )
    except ReviewNotAccepted:
        return 400
    except StoreError as problem:
        logger.warning("a review was not sent: %s", type(problem).__name__)
        return 503
    return 200


def _put_off(request: Request, reviews: ReviewServices, fields: dict[str, str]) -> None:
    try:
        reviews.answering.not_now(_session(request), asking=fields.get("asking", ""))
    except StoreError as problem:
        logger.warning("a Not now was not kept: %s", type(problem).__name__)


def _for_a_debater(request: Request) -> ReviewServices | None:
    """The services, or None where the box does not exist: for a coach, and before the site may keep one."""
    return pilot_state(request).services.reviews if _session(request).role is Role.STUDENT else None


def _session(request: Request) -> Session:
    return cast(Session, request.state.holder)
