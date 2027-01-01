"""The landscape pages (`v1-e39-t17`): each caselist's newest landscape report and its school view, and
each earlier topic's last one (`v1-e39-t39`).

Data-use policy 1.16 shows the newest published bundle's `report.md` and per-school view to the
team's signed-in members, students and coach alike, under the E39 gate's item 11.

| Route | What it answers |
|---|---|
| `GET /landscape` | the current topics and the earlier ones, each with its last report's snapshot |
| `GET /landscape/<caselist>` | the report's front page: its header and its contents list |
| `GET /landscape/<caselist>/report/<part>` | one `#` part, by its heading's anchor: a list of its arguments |
| `GET /landscape/<caselist>/report/<part>/<position id>` | one argument, on its part (`v1-e39-t43`) |
| `GET /landscape/<caselist>/schools` | the school view's front page: its header, its schools, its positions |
| `GET /landscape/<caselist>/schools/<school>` | one school, by its heading's anchor |
| `GET /landscape/<caselist>/schools/<school>/<team>` | one team's rounds (`v1-e32-t57`) |
| `GET /landscape/<caselist>/positions/<position id>` | one position's teams, or the first page of them |
| `GET /landscape/<caselist>/positions/<position id>/<number>` | its page 2, 3 and on (`v1-e32-t71`) |
| `GET /landscape/<caselist>/topics/<topic id>` | that topic's last report, with the seven above under it |

Every one is a `GET` behind the gate, for any session, and changes nothing. The bundles come from
:class:`~debate_core.application.tub.landscape_pages.LandscapeShelf`, which reads the bucket again
when what it holds is five minutes old, rendered by :mod:`debate_api.landscape_markdown`.

## What a page holds, and what it never does

* **The newest snapshot, or an earlier topic's last one.** A path names a caselist, or a caselist and a
  topic, and never a snapshot, so no other bundle can be asked for. A topic id is checked for its shape and
  then looked up among the topics found: it reaches no bucket key, log or message. While a topic is current,
  its `/topics/` address shows the newest report. A snapshot whose `schools.md` a removal deleted says so on
  its school view's pages, and no older view is shown in its place.
* **No search, no download and no share link** for the reports: no search over them, no download of
  them and no link that shares them. The site's header, with its Search link and cart, is the same
  as on every other signed-in page (the PM's review of 2026-10-26: gate item 11 is about the reports,
  not the site's navigation).
* **One link out**: a school view's team page, checked at render; everything else is text.

## What is audited

Each page writes one `landscape-viewed` record before it is sent, naming its kind and, but for the
list of caselists, its bundle's caselist and snapshot: never which argument, school or position. A record that
cannot be written answers 503 with no page, as a card page does. A caselist, topic, part, argument, school or
position not in the bundle asked for is a 404 and writes nothing, since nothing of a bundle was shown.

## Nothing here is logged

A topic's id, a school's anchor and a position's id are in these pages' paths. No handler logs, and nothing
here hands a path, a topic, a school or a position to anything that does: uvicorn's access log is off in
the image and the edge keeps no log. A test reads every log record these pages make, at every level.
"""

from __future__ import annotations

from datetime import date
from typing import Final, cast

from fastapi import Request
from fastapi.responses import HTMLResponse
from starlette.concurrency import run_in_threadpool

from debate_api.landscape_markdown import RenderedBundle
from debate_api.state import pilot_state
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.landscape_pages import LandscapeUnavailable
from debate_core.application.tub.sessions import Session
from debate_core.arguments.landscape.pages import position_href, report_argument_href
from debate_core.domain.landscape_pages import LandscapePage, is_position_id

__all__ = [
    "landscape_caselists",
    "landscape_position",
    "landscape_position_page",
    "landscape_report",
    "landscape_report_argument",
    "landscape_report_part",
    "landscape_school",
    "landscape_school_view",
    "landscape_team",
]

_UNAVAILABLE_HEADING: Final = "The landscape reports are not available right now"
_UNAVAILABLE: Final = "They could not be loaded. Try again in a minute."
_NOT_FOUND_HEADING: Final = "That is not in the newest report"
_NOT_FOUND: Final = "It may have been removed or renamed in this week's report, or the link may be wrong."
_NOT_IN_TOPIC_HEADING: Final = "That is not in this topic's last report"
_NOT_IN_TOPIC: Final = "It may have been removed, or the link may be wrong."


def _session(request: Request) -> Session:
    return cast(Session, request.state.holder)


def _refused(request: Request, status_code: int, heading: str, message: str) -> HTMLResponse:
    return pilot_state(request).renderer.render(
        "refused.html",
        holder=_session(request),
        status_code=status_code,
        heading=heading,
        message=message,
        landscape=True,
    )


def _asked_topic(request: Request) -> str | None:
    """The topic id in the address, or `None` at a caselist's own: each handler answers both."""
    return request.path_params.get("topic")


def _absent(request: Request) -> HTMLResponse:
    """The page for what is not in the report the address is for."""
    if _asked_topic(request) is None:
        return _refused(request, 404, _NOT_FOUND_HEADING, _NOT_FOUND)
    return _refused(request, 404, _NOT_IN_TOPIC_HEADING, _NOT_IN_TOPIC)


async def _shown(
    request: Request,
    template: str,
    page: LandscapePage,
    bundle: RenderedBundle | None,
    *,
    status_code: int = 200,
    **context: object,
) -> HTMLResponse:
    """Write the page's record, then render it; 503 with no page if the record is not written."""
    state = pilot_state(request)
    caselist: str | None = None if bundle is None else bundle.caselist
    snapshot: date | None = None if bundle is None else bundle.snapshot
    try:
        await run_in_threadpool(
            state.services.access_audit.landscape_viewed, _session(request), page, caselist, snapshot
        )
    except AccessNotRecorded:
        return _refused(request, 503, _UNAVAILABLE_HEADING, _UNAVAILABLE)
    return state.renderer.render(
        template,
        holder=_session(request),
        status_code=status_code,
        landscape=True,
        bundle=bundle,
        **context,
    )


async def _bundle(request: Request, caselist: str) -> RenderedBundle | HTMLResponse:
    """`caselist`'s newest bundle, or the last one of the topic asked for, or the page saying why not."""
    shelf, topic = pilot_state(request).services.landscape, _asked_topic(request)
    try:
        if topic is None:
            held = (await shelf.bundles()).get(caselist)
        else:
            held = await shelf.last_report(caselist, topic) if is_position_id(topic) else None
    except LandscapeUnavailable:
        return _refused(request, 503, _UNAVAILABLE_HEADING, _UNAVAILABLE)
    return _absent(request) if held is None else held.prepared


# --------------------------------------------------------------------------------------------
# Routes
# --------------------------------------------------------------------------------------------


async def landscape_caselists(request: Request) -> HTMLResponse:
    """Every topic with a report, current and earlier, by name, and its last snapshot's date."""
    services = pilot_state(request).services
    try:
        topics = await services.landscape.topics()
    except LandscapeUnavailable:
        return _refused(request, 503, _UNAVAILABLE_HEADING, _UNAVAILABLE)
    names = services.landscape_topic_names()
    return await _shown(request, "landscape.html", LandscapePage.CASELISTS, None, topics=topics, names=names)


async def landscape_report(caselist: str, request: Request) -> HTMLResponse:
    """The newest report, whole, with its contents list."""
    bundle = await _bundle(request, caselist)
    if isinstance(bundle, HTMLResponse):
        return bundle
    return await _shown(request, "landscape_report.html", LandscapePage.REPORT, bundle, report=bundle.report)


async def landscape_report_part(caselist: str, part: str, request: Request) -> HTMLResponse:
    """One `#` part of the newest report, by its heading's anchor: its arguments as a list, or, in a report
    they cannot be told apart in, the whole part."""
    bundle = await _bundle(request, caselist)
    if isinstance(bundle, HTMLResponse):
        return bundle
    shown = bundle.report.part(part)
    if shown is None:
        return _absent(request)
    return await _shown(
        request,
        "landscape_report_part.html",
        LandscapePage.REPORT_PART,
        bundle,
        report=bundle.report,
        part=shown,
    )


async def landscape_report_argument(
    caselist: str, part: str, position_id: str, request: Request
) -> HTMLResponse:
    """One argument (`v1-e39-t43`), by its position's id, under the part that lists it and no other."""
    bundle = await _bundle(request, caselist)
    if isinstance(bundle, HTMLResponse):
        return bundle
    listed = bundle.report.part(part)
    argument = bundle.report.argument(position_id)
    if listed is None or argument is None or argument.part != listed.path:
        return _absent(request)
    view = bundle.school_view
    read_by = None if view is None else view.position(position_id)
    return await _shown(
        request,
        "landscape_argument.html",
        LandscapePage.REPORT_ARGUMENT,
        bundle,
        part=listed,
        argument=argument,
        teams_href=None if read_by is None else position_href(bundle.address, read_by.path),
    )


async def landscape_school_view(caselist: str, request: Request) -> HTMLResponse:
    """The school view's front page, or the page saying the newest bundle has none."""
    bundle = await _bundle(request, caselist)
    if isinstance(bundle, HTMLResponse):
        return bundle
    return await _shown(
        request, "landscape_school_view.html", LandscapePage.SCHOOL_VIEW, bundle, view=bundle.school_view
    )


async def landscape_school(caselist: str, school: str, request: Request) -> HTMLResponse:
    """One school's positions, by the anchor of its heading in the view."""
    bundle = await _bundle(request, caselist)
    if isinstance(bundle, HTMLResponse):
        return bundle
    view = bundle.school_view
    if view is None:
        return await _shown(
            request, "landscape_school_view.html", LandscapePage.SCHOOL, bundle, status_code=404, view=None
        )
    piece = view.school(school)
    if piece is None:
        return _absent(request)
    return await _shown(
        request,
        "landscape_piece.html",
        LandscapePage.SCHOOL,
        bundle,
        view=view,
        piece=piece,
        report_href=None,
    )


async def landscape_team(caselist: str, school: str, team: str, request: Request) -> HTMLResponse:
    """One team's rounds, by its school's anchor and its own heading's anchor in the school (`v1-e32-t57`)."""
    bundle = await _bundle(request, caselist)
    if isinstance(bundle, HTMLResponse):
        return bundle
    view = bundle.school_view
    if view is None:
        return await _shown(
            request, "landscape_school_view.html", LandscapePage.TEAM, bundle, status_code=404, view=None
        )
    found = view.school(school)
    piece = None if found is None else found.team(team)
    if found is None or piece is None:
        return _absent(request)
    return await _shown(
        request, "landscape_team.html", LandscapePage.TEAM, bundle, view=view, school=found, piece=piece
    )


async def landscape_position(caselist: str, position_id: str, request: Request) -> HTMLResponse:
    """One position's teams, by its id: the first page of them when they are on several."""
    return await _position(request, caselist, position_id, None)


async def landscape_position_page(
    caselist: str, position_id: str, number: str, request: Request
) -> HTMLResponse:
    """A long position's page 2, 3 and on (`v1-e32-t71`), by its number as its link writes it."""
    return await _position(request, caselist, position_id, number)


async def _position(request: Request, caselist: str, position_id: str, number: str | None) -> HTMLResponse:
    bundle = await _bundle(request, caselist)
    if isinstance(bundle, HTMLResponse):
        return bundle
    view = bundle.school_view
    if view is None:
        return await _shown(
            request, "landscape_school_view.html", LandscapePage.POSITION, bundle, status_code=404, view=None
        )
    piece = view.position(position_id)
    if piece is not None and number is not None:
        piece = piece.later_page(number)
    if piece is None:
        return _absent(request)
    argument = bundle.report.argument(position_id)
    return await _shown(
        request,
        "landscape_piece.html",
        LandscapePage.POSITION,
        bundle,
        view=view,
        piece=piece,
        report_href=None if argument is None else report_argument_href(bundle.address, argument),
    )
