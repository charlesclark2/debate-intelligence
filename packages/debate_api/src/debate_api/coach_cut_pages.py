"""The coach's pages of students' web cuts: the debaters, one debater's cuts, one cut, and what they all cost
(`v1-e42-t23`, `v1-e42-t28`, `v1-e42-t29`, ADR-0021 (6)).

`GET /coach/cuts` is every debater with a cut that is still kept, and their last 30 days: the cuts, how many
count toward the daily limit, and the dollars.
`GET /coach/debaters/{account}` is one debater's cuts, newest first, and `?before=2026-12-20` an older page.
The address has the account's opaque id and never the username.
`GET /coach/cuts/{job_id}` is one student's cut: who asked and when, the sentence and any link, and the card
with the article it came from, or what the student was told when there was none.
`POST /coach/cuts/{job_id}/stop` stops the cutting of the student who asked for that cut, and
`POST /coach/cuts/{job_id}/give-back` ends the stop (`v1-e42-t24`). Each answers with the cut's page.
`GET /coach/spending` is the month's spending and what is left of its limit, a row for everyone who cut this
month, and how many cards were cut on the site. Prod's page also has dev's month, or says that it can't be
read. While cutting is off, a sentence under the rows says so (`v1-e42-t38`).

**Only to look at, but for the stop.** No page here has a Copy card or a download, and no route gives anything
away. One cut's page has one form, which stops its student's cutting or gives it back, and says what that does
and does not touch. It has no field: the student is whoever asked for the cut, so no address or form names an
account, and a coach's own can't be stopped. The page says that a stop stands, and never that a student can
cut, which also needs the grant and the switch. A debater's cuts and one cut's page say where a card joins two
distant parts, and where the student took the cut off their list, and nothing where the record has no answer.
Both name each part of the card's cite that nobody could confirm (`v1-e42-t26`), and neither the value. Both
say whether the student has answered for it (`v1-e42-t27`), and one cut's own page shows what they typed.

**Who, and what is kept.** Every path under `/coach` is the coach's alone (:mod:`debate_api.access`). Each
opening is in the audit log before the page is sent, and a page that cannot be recorded is not sent: that is
:class:`~debate_core.application.cut_jobs.student_cuts.StudentCuts`'s and
:class:`~debate_core.application.cut_jobs.team_spending.TeamSpending`'s, which these pages only show. On a
function without web cutting's settings no page here exists.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Final, cast

from fastapi import Request, Response
from fastapi.responses import JSONResponse

from debate_api.cut_pages import article_facts, asked_at, state_words
from debate_api.not_found import not_found
from debate_api.state import pilot_state
from debate_core.application.budget import BUDGET_MONTH_ZONE
from debate_core.application.cut_jobs.page_words import coach_cite_gap_words, dollars
from debate_core.application.cut_jobs.record import failure_message
from debate_core.application.cut_jobs.spending_words import (
    CUTTING_IS_OFF,
    DEV_IS_UNREAD,
    cards_words,
    costs_that_add_up,
    limits_words,
    month_words,
)
from debate_core.application.cut_jobs.stops import StopNotRecorded
from debate_core.application.cut_jobs.student_cuts import StudentCut
from debate_core.application.cut_jobs.team_spending import RowKind, SpendingRow
from debate_core.application.errors import StoreError
from debate_core.application.tub.access_audit import AccessNotRecorded
from debate_core.application.tub.sessions import Session
from debate_core.domain.search_card_html import render_card_html

__all__ = [
    "debater_cuts_page",
    "debaters_page",
    "give_cutting_back",
    "spending_page",
    "stop_cutting",
    "student_cut_page",
]

_UNREACHABLE: Final = "Debaters' cuts can't be opened right now. Try again in a minute."
_SPENDING_UNREACHABLE: Final = "Spending can't be opened right now. Try again in a minute."

_NOT_STOPPED: Final = (
    "The stop could not be saved, so this student may still be able to cut. Try again in a minute."
)
_STOP_NOT_RECORDED: Final = (
    "This student's cutting is stopped, but the site's log could not record it. Press Stop cutting again."
)
_NOT_GIVEN_BACK: Final = (
    "Cutting could not be given back, so this student may still be stopped. Try again in a minute."
)

_SHARED_ROWS: Final = {RowKind.REMOVED: "Removed accounts", RowKind.COACHES: "Coaches"}


def debaters_page(request: Request) -> Response:
    """Every debater with a cut from the last 90 days, by username."""
    session, cutting = _session(request), pilot_state(request).services.cutting
    if cutting is None:
        return not_found()
    try:
        debaters = cutting.students.debaters(subject=session.subject, role=session.role)
    except (StoreError, AccessNotRecorded):
        return _unreachable(request)
    return pilot_state(request).renderer.render(
        "coach_cuts.html",
        holder=session,
        debaters=[(one, dollars(one.cost_microusd), _day(one.last_cut)) for one in debaters],
    )


def debater_cuts_page(account: str, request: Request) -> Response:
    """One debater's newest cuts, or those from before the day the address names. An account with none to
    show, a coach's among them, and an address of no day are no page."""
    session, cutting = _session(request), pilot_state(request).services.cutting
    asked = request.query_params.get("before")
    try:
        before = date.fromisoformat(asked) if asked is not None else None
    except ValueError:
        return not_found()
    if cutting is None:
        return not_found()
    try:
        page = cutting.students.page(account, subject=session.subject, role=session.role, before=before)
    except (StoreError, AccessNotRecorded):
        return _unreachable(request)
    if page is None:
        return not_found()
    return pilot_state(request).renderer.render(
        "coach_debater.html",
        holder=session,
        account=account,
        student=page.student,
        cuts=[
            (
                cut,
                _state(cut),
                asked_at(cut.asked_at),
                _cite_gap(cut),
            )
            for cut in page.cuts
        ],
        older=page.before,
    )


def student_cut_page(job_id: str, request: Request) -> Response:
    """One student's cut. A coach's own, one past its 90 days and an id nobody has are no page."""
    session, cutting = _session(request), pilot_state(request).services.cutting
    if cutting is None:
        return not_found()
    try:
        cut = cutting.students.cut(job_id, subject=session.subject, role=session.role)
    except (StoreError, AccessNotRecorded):
        return _unreachable(request)
    if cut is None:
        return not_found()
    card = cut.card
    return pilot_state(request).renderer.render(
        "coach_cut.html",
        holder=session,
        cut=cut,
        state=_state(cut),
        asked=asked_at(cut.asked_at),
        stopped=_whole_day(cut.stopped_since) if cut.stopped_since else None,
        cite_gap=_cite_gap(cut),
        problem=failure_message(cut.failure) if cut.failure else None,
        card=card,
        card_html=render_card_html(card.runs) if card else None,
        article=article_facts(card, of_a_student=True) if card else (),
    )


def stop_cutting(job_id: str, request: Request) -> JSONResponse:
    """Refuse every new cut of the student who asked for this one, from here on. The page asked first."""
    session, cutting = _session(request), pilot_state(request).services.cutting
    if cutting is None:
        return not_found()
    try:
        stopped = cutting.stops.stop(job_id, subject=session.subject, role=session.role)
    except StopNotRecorded:
        return JSONResponse({"message": _STOP_NOT_RECORDED}, status_code=503)
    except StoreError:
        return JSONResponse({"message": _NOT_STOPPED}, status_code=503)
    return JSONResponse({"location": f"/coach/cuts/{job_id}"}) if stopped else not_found()


def give_cutting_back(job_id: str, request: Request) -> JSONResponse:
    """End the stop of the student who asked for this cut."""
    session, cutting = _session(request), pilot_state(request).services.cutting
    if cutting is None:
        return not_found()
    try:
        given_back = cutting.stops.give_back(job_id, subject=session.subject, role=session.role)
    except (StoreError, AccessNotRecorded):
        return JSONResponse({"message": _NOT_GIVEN_BACK}, status_code=503)
    return JSONResponse({"location": f"/coach/cuts/{job_id}"}) if given_back else not_found()


def spending_page(request: Request) -> Response:
    """What cuts cost this month, what is left, and how many cards were cut."""
    session, cutting = _session(request), pilot_state(request).services.cutting
    if cutting is None:
        return not_found()
    try:
        page = cutting.spending.page(subject=session.subject, role=session.role)
    except (StoreError, AccessNotRecorded):
        return _unreachable(request, "Spending and cards", _SPENDING_UNREACHABLE)
    unread = (DEV_IS_UNREAD,) if page.dev_is_unread else ()
    costs = costs_that_add_up([row.cost_microusd for row in page.rows])
    return pilot_state(request).renderer.render(
        "coach_spending.html",
        holder=session,
        lines=(*map(month_words, page.months), *unread, cards_words(page.cards)),
        rows=[
            (_row_name(row), row.cuts, cost, row.cuts_left)
            for row, cost in zip(page.rows, costs, strict=True)
        ],
        cutting_is_off=CUTTING_IS_OFF if page.cutting_is_off else None,
        limits=limits_words(page.caps),
    )


def _row_name(row: SpendingRow) -> str:
    return _SHARED_ROWS.get(row.kind) or row.username or "Username not recorded"


def _day(moment: datetime) -> str:
    """`Dec 22`, in Chicago."""
    local = moment.astimezone(BUDGET_MONTH_ZONE)
    return f"{local:%b} {local.day}"


def _whole_day(moment: datetime) -> str:
    """`December 30, 2026`, in Chicago. A stop may last past the year it was made in."""
    local = moment.astimezone(BUDGET_MONTH_ZONE)
    return f"{local:%B} {local.day}, {local.year}"


def _state(cut: StudentCut) -> str:
    return state_words(cut.state, () if cut.cite_answers else cut.cite_gaps)


def _cite_gap(cut: StudentCut) -> tuple[str, ...]:
    return coach_cite_gap_words(cut.cite_gaps, cut.cite_answers, is_joined=cut.is_joined)


def _unreachable(
    request: Request, heading: str = "What debaters cut", message: str = _UNREACHABLE
) -> Response:
    return pilot_state(request).renderer.render(
        "refused.html",
        holder=_session(request),
        status_code=503,
        heading=heading,
        message=message,
    )


def _session(request: Request) -> Session:
    return cast(Session, request.state.holder)
