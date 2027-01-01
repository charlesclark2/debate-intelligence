"""How the site is used (`v1-e42-t30`): what a page counts, the cart's request, and the coach's page.

What a count is, what is never in one, and how long a page waits for it are `debate_core`'s
(:mod:`~debate_core.application.tub.usage`, :mod:`~debate_core.application.tub.usage_counting`). Which
answer counts is each handler's: it calls :func:`count_use` once the answer is there and its access is
recorded, so a page that is refused, not found or not recorded counts nothing.

**A function that was given no table counts nothing,** and says nothing of it: the Coach page has no section,
debaters read no sentence and this page does not exist.

**The cart is the browser's,** so adding a card to it sends `POST /cart/added`: a request with no body, which
passes the same checks as every other (:mod:`debate_api.access`). One with a body is refused, so there is
nowhere to say which card. Its answer sets no cookie: it may arrive after the student has pressed *Sign out*,
and would sign the browser in again.
"""

from __future__ import annotations

from collections.abc import Mapping
from datetime import date
from typing import Final, cast

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from debate_api.not_found import not_found
from debate_api.state import pilot_state
from debate_core.application.errors import StoreError
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.sessions import Session
from debate_core.application.tub.usage import UsageCount

__all__ = ["cart_added", "count_sign_in", "count_use", "is_fetched_ahead", "usage_page"]

_HEADING: Final = "How the site is used"
_UNREACHABLE: Final = "The counts can't be opened right now. Try again in a minute."


def count_sign_in(request: Request, session: Session) -> None:
    """Count the sign-in that just made `session`."""
    usage = pilot_state(request).services.usage
    if usage is not None:
        usage.counting.signed_in(session)


def is_fetched_ahead(request: Request) -> bool:
    """Whether the browser says in a header that it fetched the page ahead: nobody may ever look at it."""
    ahead = (request.headers.get(name, "") for name in ("sec-purpose", "purpose"))
    return any("prefetch" in value.lower() for value in ahead)


def count_use(request: Request, what: UsageCount, by: int = 1) -> None:
    """Add `by` to one of the session's counts. A page that was fetched ahead is not counted."""
    usage = pilot_state(request).services.usage
    if usage is not None and not is_fetched_ahead(request):
        usage.counting.count(_session(request), what, by)


async def cart_added(request: Request) -> Response:
    """The browser put a card in its cart. Which one, the request has no place to say."""
    request.state.cookies_written = True
    if await request.body():
        return JSONResponse({"message": "This request holds nothing."}, status_code=400)
    await run_in_threadpool(count_use, request, UsageCount.ADDED_TO_CART)
    return Response(status_code=204)


def usage_page(request: Request) -> Response:
    """Each debater's last 30 days, and the team's months."""
    session, usage = _session(request), pilot_state(request).services.usage
    if usage is None:
        return not_found()
    renderer = pilot_state(request).renderer
    try:
        page = usage.page.page(subject=session.subject, role=session.role)
    except (StoreError, AccessNotRecorded):
        return renderer.render(
            "refused.html", holder=session, status_code=503, heading=_HEADING, message=_UNREACHABLE
        )
    since = page.counting_since
    return renderer.render(
        "coach_usage.html",
        holder=session,
        counting_since=f"{since:%B} {since.day}, {since.year}" if since else None,
        debaters=[(one.username, _day(one.last_sign_in), _numbers(one.counts)) for one in page.debaters],
        months=[(f"{one.month.first_day:%B %Y}", _numbers(one.counts)) for one in page.months],
    )


def _numbers(counts: Mapping[UsageCount, int]) -> list[str]:
    return [f"{counts.get(what, 0):,}" for what in UsageCount]


def _day(day: date) -> str:
    """`Dec 22`."""
    return f"{day:%b} {day.day}"


def _session(request: Request) -> Session:
    return cast(Session, request.state.holder)
